"""复验台式微波炉的门体、操作面和住宅原位。"""

import argparse
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_kitchen_small_appliances import MICROWAVE
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots, mat_height
from check_s003_counter_stool import collection_space, room_parts
from check_s003_wardrobe import bounds, overlap
from render_s003_review import main as render


HINGE = '微波炉_门左铰轴'
OPEN_ANGLE = -96


def check(objects, placement, root=None):
    graph = bpy.context.evaluated_depsgraph_get()
    axis = objects[HINGE]
    meshes = {obj.name: (geometry(obj.evaluated_get(graph)), placement @ obj.matrix_world)
              for obj in objects if obj.type == 'MESH'}
    solids = {name: tree(mesh, pose, epsilon=0) for name, (mesh, pose) in meshes.items()}
    door_frame = solids['微波炉_一体浅框门扇']
    handle = solids['微波炉_低位短横桥形把手']
    if not door_frame.overlap(solids['微波炉_内收烟灰观察玻璃']):
        raise ValueError('烟灰玻璃未嵌进门框')
    inward = placement.to_3x3() @ Vector((0, 1, 0))
    if not handle.overlap(door_frame):
        raise ValueError('桥形把手未进入下门框')
    for x in (-.006, .123):
        start = placement @ Vector((x, -.218, .041))
        frame_hit = door_frame.ray_cast(start, inward, .05)[0]
        grip_hit = handle.ray_cast(start + .057 * inward, -inward, .057)[0]
        if frame_hit is None or grip_hit is None or (grip_hit - frame_hit).dot(inward) <= 0:
            raise ValueError('桥形把手两端须落在下门框')
    front = placement @ Vector((.052, -.235, .041))
    handle_back = handle.ray_cast(front + .046 * inward, -inward, .046)[0]
    door_front = door_frame.ray_cast(front, inward, .06)[0]
    if handle_back is None or door_front is None or (door_front - handle_back).dot(inward) < .020:
        raise ValueError('拉手中部的手指净空低于 20 mm')
    console = solids['微波炉_内收圆肩操作带']
    display = solids['微波炉_嵌入待机窗']
    display_ray = placement @ Vector((.184, -.195, .221))
    front_glass = display.ray_cast(display_ray, inward, .035)[0]
    front_console = console.ray_cast(display_ray + placement.to_3x3() @ Vector((0, 0, .017)), inward, .035)[0]
    if front_glass is None or front_console is None or not 0 <= (front_glass - front_console).dot(inward) <= .002:
        raise ValueError('待机窗没有嵌入操作带')

    moving = {obj.name for obj in axis.children if obj.type == 'MESH'}
    if not moving:
        raise ValueError('可开左铰门缺少活动部件')
    moving_parts = [(name, mesh, world, [world @ Vector(v) for v in objects[name].bound_box])
                    for name, (mesh, world) in meshes.items() if name in moving]
    fixed = [(name, bounds([world @ v for v in mesh[0]]), solids[name])
             for name, (mesh, world) in meshes.items() if name not in moving]
    pivot = placement @ axis.matrix_world
    inverse = pivot.inverted()
    turns = [pivot @ Matrix.Rotation(radians(-step), 4, 'Z') @ inverse for step in range(1 - OPEN_ANGLE)]
    if root:
        top, = linked_asset_roots('A186', None)
        surfaces = [tree(mesh, world, epsilon=0) for _, mesh, world in room_parts(top, graph)]
        feet = [min((world @ v for v in mesh[0]), key=lambda point: point.z)
                for name, (mesh, world) in meshes.items() if name.startswith('微波炉_耐温防滑脚垫')]
        heights = [mat_height(surfaces, point) for point in feet]
        if len(feet) != 4 or any(height is None for height in heights):
            raise ValueError('微波炉四脚未全部落在石英台面上')
        gaps = [abs(point.z - height) for point, height in zip(feet, heights, strict=True)]
        if max(gaps) > .00025:
            raise ValueError(f'台面承托误差：{gaps}')
        print(f'四脚贴台最大误差 {max(gaps) * 1000:.3f} mm。', flush=True)
        swept = bounds([turn @ v for turn in turns for _, _, _, corners in moving_parts for v in corners])
        for item in graph.object_instances:
            if item.object.type != 'MESH' or (item.parent and item.parent.original == root):
                continue
            world = item.matrix_world.copy()
            box = bounds([world @ Vector(v) for v in item.object.bound_box])
            if overlap(swept, box):
                owner = item.parent.name + '/' if item.parent else ''
                fixed.append((owner + item.object.name, box, tree(geometry(item.object), world, epsilon=0)))
    collisions = {}
    for step, turn in enumerate(turns):
        for name, mesh, world, corners in moving_parts:
            box = bounds([turn @ v for v in corners])
            near = [(other, solid) for other, limit, solid in fixed if overlap(box, limit)]
            if near:
                shape = tree(mesh, turn @ world, epsilon=0)
                for other, solid in near:
                    if shape.overlap(solid):
                        collisions.setdefault((name, other), []).append(-step)
    if collisions:
        for (name, other), angles in collisions.items():
            print(f'{name} / {other}：{angles}', flush=True)
        raise ValueError('微波炉左铰门行程有相交')
    print(f'玻璃、操作带和拉手通过，握持净空 {(door_front - handle_back).dot(inward)*1000:.1f} mm。'
          f'门扇从 0° 至 {OPEN_ANGLE}° 按 1° 通过。', flush=True)
    return axis


def main():
    parser = argparse.ArgumentParser()
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--glb', type=Path)
    source.add_argument('--candidate', type=Path)
    parser.add_argument('--render', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        check(bpy.context.scene.objects, Matrix.Identity(4))
        return
    root, = linked_asset_roots(MICROWAVE, args.candidate)
    axis = check(root.instance_collection.all_objects, collection_space(root), root)
    if args.render:
        params = ['--output', str(args.render), '--prefix', '', '--device', 'CUDA', '--texture-limit', '2048',
                  '--width', '1440', '--samples', '44', '--focus-zone', '7.6', '4.1', '9.95', '6.55']
        sys.argv = ['blender', '--', 'kitchen-small-appliances', *params]
        render()
        scene_camera(bpy.context.scene, 'kitchen-microwave-open', (8.21, 4.49, 1.51), (9.39, 5.10, 1.05), 43)
        axis.rotation_euler.z += radians(OPEN_ANGLE)
        bpy.context.view_layer.update()
        sys.argv = ['blender', '--', 'kitchen-microwave-open', *params]
        render()


if __name__ == '__main__':
    main()
