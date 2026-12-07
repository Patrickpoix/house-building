"""复验铝烤盘的冲压薄壁、冷却架焊接和住宅套放。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_baking_and_serving import RACK, SHEET, SHEET_FLOOR
from build_s003_kitchen_modules import WORKTOP
from check_s001_door_sweep import tree
from check_s003_breakfast_plate import linked_asset_roots, mat_height
from check_s003_counter_stool import collection_space, room_parts, shapes
from render_s003_review import main as render


UP = Vector((0, 0, 1))
FEET = '冷却架_短跨压弯底脚'
PAN = '烤盘_一体拉深盘身与连续回卷边'


def check_sheet(solid):
    for x, y in ((0, 0), (-.102, -.058), (-.102, .058), (.102, -.058), (.102, .058)):
        origin = Vector((x, y, 0))
        bottom = solid.ray_cast(origin - .006 * UP, UP, .014)[0]
        inside = solid.ray_cast(origin + .006 * UP, -UP, .014)[0]
        if bottom is None or inside is None or abs(inside.z - SHEET_FLOOR) > .00005:
            raise ValueError('烤盘内底承托标高不符')
        if not .001 <= inside.z - bottom.z <= .0012:
            raise ValueError('轧制铝板底厚不符')
    print('盘底五点实厚约 1.1 mm，内底标高 3.2 mm。', flush=True)


def check_rack(parts):
    rim = parts['冷却架_连续弯制边框']
    cross = [solid for name, solid in parts.items() if name.startswith('冷却架_横向承托丝')]
    longitudinal = [solid for name, solid in parts.items() if name.startswith('冷却架_纵向工作面钢丝')]
    feet = [solid for name, solid in parts.items() if name.startswith(FEET)]
    if len(feet) != 6 or not cross or not longitudinal:
        raise ValueError('冷却架钢丝或六只独立脚缺失')
    for solid in (*cross, *longitudinal):
        if not rim.overlap(solid):
            raise ValueError('网丝未接入外围钢圈')
    for upper in longitudinal:
        if any(not upper.overlap(lower) for lower in cross):
            raise ValueError('冷却架上下层网丝间有脱焊')
    for index, foot in enumerate(feet, start=1):
        anchors = sum(bool(foot.overlap(wire)) for wire in longitudinal)
        if anchors != 2:
            raise ValueError(f'第 {index} 只短跨脚接入 {anchors} 根工作面钢丝')
    print('两层网丝及外圈接合，六只短跨脚各接两根工作面钢丝。', flush=True)


def check_room(sheet, rack):
    graph = bpy.context.evaluated_depsgraph_get()
    pan_mesh, pan_pose = next((mesh, pose) for name, mesh, pose in room_parts(sheet, graph) if name == PAN)
    pan = tree(pan_mesh, pan_pose, epsilon=0)
    bottom_space = collection_space(sheet)
    top, = linked_asset_roots(WORKTOP, None)
    surfaces = [tree(mesh, pose, epsilon=0) for _, mesh, pose in room_parts(top, graph)]
    for x, y in ((-.1455, 0), (.1455, 0), (0, -.1055), (0, .1055)):
        sample = bottom_space @ Vector((x, y, 0))
        bottom = pan.ray_cast(sample - .004 * UP, UP, .008)[0]
        height = mat_height(surfaces, sample)
        if bottom is None or height is None or abs(bottom.z - height) > .00015:
            raise ValueError('烤盘周边四处承托未贴合石英台面')
    rack_parts = room_parts(rack, graph)
    feet = [min((pose @ v for v in mesh[0]), key=lambda p: p.z)
            for name, mesh, pose in rack_parts if name.startswith(FEET)]
    heights = [mat_height([pan], point) for point in feet]
    if len(feet) != 6 or any(height is None for height in heights):
        raise ValueError('冷却架的脚未落在盘内')
    error = max(abs(point.z - height) for point, height in zip(feet, heights, strict=True))
    if error > .00015:
        raise ValueError(f'冷却架贴底误差 {error*1000:.3f} mm')
    for name, mesh, pose in rack_parts:
        if not name.startswith(FEET) and tree(mesh, pose, epsilon=0).overlap(pan):
            raise ValueError(f'{name} 与盘壁相交')
    print(f'烤盘周边四处贴台，冷却架六脚贴盘最大误差 {error*1000:.3f} mm，网架与盘壁无相交。', flush=True)


def main():
    parser = argparse.ArgumentParser()
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--glb', type=Path)
    source.add_argument('--sheet-candidate', type=Path)
    parser.add_argument('--rack-candidate', type=Path)
    parser.add_argument('--render', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        parts = shapes(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get(), Matrix.Identity(4))
        if PAN in parts:
            check_sheet(parts[PAN])
        else:
            check_rack(parts)
        return
    sheet, = linked_asset_roots(SHEET, args.sheet_candidate)
    rack, = linked_asset_roots(RACK, args.rack_candidate)
    check_room(sheet, rack)
    if args.render:
        sys.argv = ['blender', '--', 'kitchen-baking-sheet-and-rack', '--output', str(args.render), '--prefix', '',
                    '--device', 'CUDA', '--texture-limit', '2048', '--width', '1440', '--samples', '44',
                    '--focus-zone', '7.6', '4.1', '9.95', '6.55']
        render()


if __name__ == '__main__':
    main()
