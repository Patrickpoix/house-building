"""核对衣柜踏凳的提握通口、四脚及滑门净空。"""

import argparse
from math import ceil
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_storage_and_care import (
    BEDROOM_FLOOR, STEP, STEP_FOOT, STEP_FRAME, STEP_GROOVE_ROWS, STEP_HANDLE_Y, STEP_STEP_HEIGHT, STEP_TOP,
)
from build_s003_wardrobe import ASSET as WARDROBE, DOORS, DOOR_TRAVEL, controller_name
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_counter_stool import floor_contact_height, room_parts
from check_s003_wardrobe import SAMPLE_SPACING, bounds
from render_s003_review import main as render


UP = Vector((0, 0, 1))


def check_step(parts):
    meshes = {name: tree(raw, pose) for name, raw, pose in parts}
    step = meshes[STEP_TOP]
    frames = [mesh for name, mesh in meshes.items() if name.startswith(STEP_FRAME)]
    feet = [mesh for name, mesh in meshes.items() if name.startswith(STEP_FOOT)]
    ties = [mesh for name, mesh in meshes.items() if name.startswith('踏凳_木面下的横向系梁')]
    if len(frames) != 2 or len(ties) != 2 or len(feet) != 4:
        raise ValueError('踏凳应由两侧架、两横枨和四底脚承托')
    if any(not (frame.overlap(step) and all(frame.overlap(tie) for tie in ties)) for frame in frames):
        raise ValueError('侧架未接合踏面或横枨')
    if any(sum(bool(frame.overlap(foot)) for frame in frames) != 1 for foot in feet):
        raise ValueError('四个止滑脚未分别接合侧架')

    for x in (-.035, 0, .035):
        hit = step.ray_cast(Vector((x, STEP_HANDLE_Y, .32)), -UP, .07)[0]
        if hit is not None:
            raise ValueError('手指提孔未贯通')
    depths = []
    for y in STEP_GROOVE_ROWS:
        hit = step.ray_cast(Vector((0, y, .32)), -UP, .07)[0]
        if hit is None or not .0009 < STEP_STEP_HEIGHT - hit.z < .0014:
            raise ValueError(f'止滑浅槽未切入实木面 {hit}')
        depths.append(STEP_STEP_HEIGHT - hit.z)
    print(f'提孔三点贯通，三道浅槽最小深度 {min(depths) * 1000:.2f} mm，侧架、横枨和四脚接合。', flush=True)


def check_bedroom(root, depsgraph):
    scene = bpy.context.scene
    floor = scene.objects[BEDROOM_FLOOR].evaluated_get(depsgraph)
    parts = room_parts(root, depsgraph)
    feet = [min((world @ v for v in mesh[0]), key=lambda p: p.z)
            for name, mesh, world in parts if name.startswith(STEP_FOOT)]
    gaps = [abs(point.z - floor_contact_height(floor, point)) for point in feet]
    if len(gaps) != 4 or max(gaps) > .0002:
        raise ValueError(f'踏凳四脚未落木地板，误差 {gaps}')

    cabinet, = linked_asset_roots(WARDROBE, None)
    inverse = cabinet.matrix_world.inverted()
    distance = {controller_name(label): DOOR_TRAVEL if x < 0 else -DOOR_TRAVEL for label, x, _ in DOORS}
    moving = {o.name: distance[o.parent.name] for o in cabinet.instance_collection.all_objects
              if o.parent and o.parent.name in distance}
    if not moving:
        raise ValueError('正式衣柜缺少可测的移门')
    stool_shapes = [tree(mesh, inverse @ pose) for _, mesh, pose in parts]
    tread = bounds([inverse @ pose @ v for _, mesh, pose in parts for v in mesh[0]])
    separations = []
    for name, mesh, pose in room_parts(cabinet, depsgraph):
        local = inverse @ pose
        if name not in moving:
            fixed = tree(mesh, local)
            if any(part.overlap(fixed) for part in stool_shapes):
                raise ValueError(f'踏凳与衣柜的 {name} 相交')
            continue
        travel = moving[name]
        x, y, z = bounds([local @ vertex for vertex in mesh[0]])
        sweep = ((x[0] + min(0, travel), x[1] + max(0, travel)), y, z)
        separation = max(max(lo - other_hi, other_lo - hi) for (lo, hi), (other_lo, other_hi) in zip(tread, sweep))
        separations.append(separation)
        if separation > 0:
            continue
        count = ceil(abs(travel) / SAMPLE_SPACING)
        for index in range(count + 1):
            shift = travel * index / count
            leaf = tree(mesh, Matrix.Translation((shift, 0, 0)) @ local)
            if any(part.overlap(leaf) for part in stool_shapes):
                raise ValueError(f'踏凳挡住 {name} 的 {shift * 1000:.1f} mm 行程')
    print(f'四脚最大贴地误差 {max(gaps) * 1000:.3f} mm，踏凳与衣柜固定件及移门全程无相交。', flush=True)
    if min(separations) > 0:
        print(f'移门全程可证明的轮廓净距至少 {min(separations) * 1000:.1f} mm。', flush=True)


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--glb', type=Path)
    modes.add_argument('--candidate', type=Path)
    parser.add_argument('--render', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        check_step((o.name, geometry(o.evaluated_get(depsgraph)), o.matrix_world)
                   for o in bpy.context.scene.objects if o.type == 'MESH')
        return
    root, = linked_asset_roots(STEP, args.candidate)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    check_step((o.name, geometry(o.evaluated_get(depsgraph)), o.matrix_world)
               for o in root.instance_collection.all_objects if o.type == 'MESH')
    check_bedroom(root, depsgraph)
    if args.render:
        sys.argv = ['blender', '--', 'bedroom-step-stool', '--output', str(args.render.resolve()), '--prefix', '',
                    '--device', 'CUDA', '--width', '1320', '--samples', '40', '--focus-zone', '2.35', '1.65', '4.1', '3.55']
        render()


if __name__ == '__main__':
    main()
