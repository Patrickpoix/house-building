"""检查双槽烤面包机的槽口、承托及相邻家电净空。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_baking_and_serving import RACK, SHEET
from build_s003_cooktop import scene_camera
from build_s003_kitchen_modules import WORKTOP
from build_s003_kitchen_small_appliances import MICROWAVE, TOASTER
from check_s001_door_sweep import tree
from check_s003_breakfast_plate import linked_asset_roots, mat_height
from check_s003_counter_microwave import check as microwave_clearance
from check_s003_counter_stool import collection_space, room_parts, shapes
from render_s003_review import main as render


FEET = '面包机_四只橡胶脚垫'


def check_glb(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    scene = bpy.context.scene
    parts = shapes(scene.objects, bpy.context.evaluated_depsgraph_get(), Matrix.Identity(4))
    crown = parts['面包机_薄缎面双槽冠板']
    body = parts['面包机_连续收肩涂钢机壳']
    base = parts['面包机_内缩隔热底座']
    if not crown.overlap(body) or not body.overlap(base):
        raise ValueError('冠板、涂钢壳或隔热底座未接入')
    feet = [shape for name, shape in parts.items() if name.startswith(FEET)]
    if len(feet) != 4 or any(not foot.overlap(base) for foot in feet):
        raise ValueError('四只脚垫未逐只接入隔热底座')
    down = Vector((0, 0, -1))
    for x in (-.088, 0, .088):
        if crown.ray_cast(Vector((x, 0, .181)), down, .022)[0] is None:
            raise ValueError('两条面包槽中间的承重冠板中断')
        for y in (-.037, .037):
            if any(part.ray_cast(Vector((x, y, .181)), down, .085)[0] is not None for part in (crown, body)):
                raise ValueError('面包槽的后部、中央或前部被外壳遮挡')
    inward = Vector((-1, 0, 0))
    lip = body.ray_cast(Vector((.18, 0, .101)), inward, .06)[0]
    rim = body.ray_cast(Vector((.18, .020, .101)), inward, .06)[0]
    if lip is None or rim is None or rim.x - lip.x < .009:
        raise ValueError('拨杆槽口深度不足')
    if not parts['面包机_弹臂轴'].overlap(parts['面包机_隔热宽扁拨柄']):
        raise ValueError('拨柄脱离弹臂轴')
    if not body.overlap(parts['面包机_同轴火候旋钮']):
        raise ValueError('火候旋钮脱离机身')
    print('双槽三处通至承托区，冠板、拨柄、旋钮和四脚均通过。', flush=True)


def check_room(root):
    graph = bpy.context.evaluated_depsgraph_get()
    members = room_parts(root, graph)
    counter, = linked_asset_roots(WORKTOP, None)
    top = [tree(mesh, pose, epsilon=0) for _, mesh, pose in room_parts(counter, graph)]
    feet = [min((pose @ v for v in mesh[0]), key=lambda p: p.z)
            for name, mesh, pose in members if name.startswith(FEET)]
    heights = [mat_height(top, p) for p in feet]
    if len(feet) != 4 or any(height is None for height in heights):
        raise ValueError('烤面包机的四脚未全部位于台面')
    error = max(abs(p.z - height) for p, height in zip(feet, heights, strict=True))
    if error > .00025:
        raise ValueError(f'烤面包机脚垫最大贴台误差 {error*1000:.3f} mm')
    toaster = [tree(mesh, pose, epsilon=0) for _, mesh, pose in members]
    for asset in (MICROWAVE, SHEET, RACK):
        neighbor, = linked_asset_roots(asset, None)
        other = [tree(mesh, pose, epsilon=0) for _, mesh, pose in room_parts(neighbor, graph)]
        if any(part.overlap(shape) for part in toaster for shape in other):
            raise ValueError(f'烤面包机与 {asset} 相交')
    print(f'四脚最大贴合误差 {error*1000:.3f} mm，与微波炉、烤盘和冷却架无相交。', flush=True)
    microwave, = linked_asset_roots(MICROWAVE, None)
    microwave_clearance(microwave.instance_collection.all_objects, collection_space(microwave), microwave)


def main():
    parser = argparse.ArgumentParser()
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--glb', type=Path)
    source.add_argument('--candidate', type=Path)
    parser.add_argument('--render', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.glb:
        check_glb(args.glb)
        return
    root, = linked_asset_roots(TOASTER, args.candidate)
    check_room(root)
    if args.render:
        scene_camera(bpy.context.scene, 'kitchen-two-slot-toaster', (8.82, 5.96, 1.49), (9.49, 5.67, 1.02), 49)
        sys.argv = ['blender', '--', 'kitchen-small-appliances', 'kitchen-two-slot-toaster', '--output',
                    str(args.render), '--prefix', '', '--device', 'CUDA', '--texture-limit', '2048', '--width',
                    '1440', '--samples', '44', '--focus-zone', '7.6', '4.1', '9.95', '6.55']
        render()


if __name__ == '__main__':
    main()
