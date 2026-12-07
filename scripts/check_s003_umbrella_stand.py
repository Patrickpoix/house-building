"""检查落地伞架接合、接水盘取放与玄关原位。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_small_daily_fixtures import STAND_BASE, STAND_FOOT, STAND_LOOP, STAND_SPINE, STAND_TRAY, UMBRELLA_STAND
from check_s001_door_sweep import geometry, structure, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_counter_stool import room_parts
from render_s003_review import main as render


UP = Vector((0, 0, 1))


def check_stand(parts):
    parts = {name: (mesh, pose) for name, mesh, pose in parts}
    meshes = {name: tree(mesh, pose) for name, (mesh, pose) in parts.items()}
    base, post, loop, tray = (meshes[name] for name in (STAND_BASE, STAND_SPINE, STAND_LOOP, STAND_TRAY))
    if not (post.overlap(base) and post.overlap(loop)):
        raise ValueError('承重柱未接合导向框或配重座')
    feet = [shape for name, shape in meshes.items() if name.startswith(STAND_FOOT)]
    if len(feet) != 4 or any(not foot.overlap(base) for foot in feet):
        raise ValueError('底部未接入四只止滑脚')

    for x in (-.070, 0, .070):
        point = Vector((x, 0, .50))
        if loop.ray_cast(point, -UP, .45)[0] is not None:
            raise ValueError('顶部收纳口不贯通')
        wet = tray.ray_cast(point, -UP, .50)[0]
        if wet is None or not .025 < wet.z < .027:
            raise ValueError(f'底盘接水点不在连续底面 {wet}')
        near = Vector((x, .011, .017))
        shelf = base.ray_cast(near + .005 * UP, -UP, .010)[0]
        lower = tray.ray_cast(near - .005 * UP, UP, .010)[0]
        if shelf is None or lower is None or abs(shelf.z - lower.z) > .0001:
            raise ValueError('接水盘在低台上悬空')

    mesh, pose = parts[STAND_TRAY]
    offsets = [Vector((0, 0, i * .005)) for i in range(1, 11)]
    offsets.extend(Vector((0, i * .01, .050)) for i in range(1, 23))
    for offset in offsets:
        pickup = tree(mesh, Matrix.Translation(offset) @ pose)
        if any(pickup.overlap(bound) for bound in (base, post, loop)):
            raise ValueError(f'接水盘取放在 {offset[:]} 处受阻')
    print('导向框及底座接合单柱，接水底面连续，三点承托贴合，托盘可前向提取。', flush=True)


def check_entry(root, depsgraph):
    placed = room_parts(root, depsgraph)
    scene = bpy.context.scene
    floor = []
    walls = []
    x, y, _ = root.matrix_world.translation
    for obj in scene.objects:
        if obj.type != 'MESH' or obj.hide_render:
            continue
        corners = [obj.matrix_world @ Vector(v) for v in obj.bound_box]
        if not (min(v.x for v in corners) <= x + .15 and max(v.x for v in corners) >= x - .15
                and min(v.y for v in corners) <= y + .12 and max(v.y for v in corners) >= y - .12):
            continue
        if max(v.z for v in corners) < .005:
            floor.append(tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world))
        elif structure(obj):
            walls.append(tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world))
    gaps = []
    for name, mesh, pose in placed:
        shape = tree(mesh, pose)
        if any(shape.overlap(wall) for wall in walls):
            raise ValueError(f'{name} 与玄关墙体相交')
        if name.startswith(STAND_FOOT):
            foot = pose.translation.copy()
            foot.z = min((pose @ p).z for p in mesh[0])
            levels = [shape.ray_cast(foot + .008 * UP, -UP, .016)[0] for shape in floor]
            ground = max((level.z for level in levels if level is not None), default=float('-inf'))
            gaps.append(abs(foot.z - ground))
    if len(gaps) != 4 or max(gaps) > .0002:
        raise ValueError(f'玄关四脚承托误差 {gaps}')
    print(f'四脚贴地最大误差 {max(gaps) * 1000:.3f} mm，伞架与邻墙无相交。', flush=True)


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--glb', type=Path)
    modes.add_argument('--candidate', type=Path)
    modes.add_argument('--baseline', action='store_true')
    parser.add_argument('--render', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        check_stand((o.name, geometry(o.evaluated_get(depsgraph)), o.matrix_world)
                    for o in bpy.context.scene.objects if o.type == 'MESH')
        return
    root, = linked_asset_roots(UMBRELLA_STAND, args.candidate)
    if not args.baseline:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        check_stand((o.name, geometry(o.evaluated_get(depsgraph)), o.matrix_world)
                    for o in root.instance_collection.all_objects if o.type == 'MESH')
        check_entry(root, depsgraph)
    if args.render:
        sys.argv = ['blender', '--', 'entry-umbrella-stand', '--output', str(args.render.resolve()), '--prefix', '',
                    '--device', 'CUDA', '--width', '1320', '--samples', '40', '--focus-zone', '8.0', '-.04', '9.9', '1.68']
        render()


if __name__ == '__main__':
    main()
