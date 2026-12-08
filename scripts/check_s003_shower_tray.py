"""复验淋浴托盘与按压洗护瓶的回导和装配。"""

import argparse
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_bathroom_daily import SHELF, SHOWER_TRAY, TRAY_BODY, TRAY_PADS, TRAY_WATER_SLOTS, seat_shampoo
from build_s003_grooming_and_ventilation import PUMP_BODY, PUMP_BOTTLE, SHAMPOO
from check_s001_door_sweep import geometry, tree
from check_s003_counter_stool import room_parts
from render_s003_review import main as render


DOWN = Vector((0, 0, -1))


def check_slots(source):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source.resolve()))
    graph = bpy.context.evaluated_depsgraph_get()
    meshes = {obj.name: tree(geometry(obj.evaluated_get(graph)), obj.matrix_world)
              for obj in bpy.context.scene.objects if obj.type == 'MESH'}
    tray = meshes[TRAY_BODY]
    for x, y in TRAY_WATER_SLOTS:
        for offset in (-.016, 0, .016):
            start = (x + offset, y, .010)
            if any(mesh.ray_cast(start, DOWN, .040)[0] is not None for mesh in meshes.values()):
                raise ValueError(f'托盘通槽或挂件阻挡排水 {(x + offset, y)}')
    hit = tray.ray_cast((0, -.066, .010), DOWN, .025)[0]
    underside = tray.ray_cast((0, -.066, -.015), -DOWN, .025)[0]
    if hit is None or underside is None or abs(hit.z - underside.z - .0032) > .00015:
        raise ValueError('托盘中间承托面厚度异常')
    print(f'{len(TRAY_WATER_SLOTS)} 条贯通排水，托底厚度 {(hit.z - underside.z) * 1000:.2f} mm。', flush=True)


def check_bottle(source):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source.resolve()))
    objects = bpy.context.scene.objects
    graph = bpy.context.evaluated_depsgraph_get()
    body = objects[PUMP_BODY]
    shell = tree(geometry(body.evaluated_get(graph)), body.matrix_world)
    outside = shell.ray_cast((0, -.040, .09), (0, 1, 0), .025)[0]
    inside = shell.ray_cast((0, 0, .09), (0, -1, 0), .040)[0]
    if outside is None or inside is None or not .0009 < inside.y - outside.y < .0019:
        raise ValueError('洗护瓶正面内外壁的厚度异常')
    head = objects['洗护瓶_低位前伸按泵']
    pump = tree(geometry(head.evaluated_get(graph)), head.matrix_world)
    opening, shoulder = [pump.ray_cast((x, -.0271, .185), -DOWN, .014)[0] for x in (0, .003)]
    if opening is None or shoulder is None or opening.z - shoulder.z < .001:
        raise ValueError('按泵出液口未形成有效凹孔')

    film = objects['洗护瓶_随形石米标签']
    edges = [film.matrix_world @ Vector(corner) for corner in film.bound_box]
    for mark in (obj for obj in objects if obj.name.startswith('洗护瓶_油墨 ')):
        for point in (mark.matrix_world @ vertex.co for vertex in mark.data.vertices):
            if any(not min(edge[axis] for edge in edges) < point[axis] < max(edge[axis] for edge in edges)
                   for axis in (0, 2)):
                raise ValueError(f'{mark.name} 超出标签的内容区')

    mesh = bmesh.new()
    mesh.from_mesh(objects['洗护瓶_独立洗发液与液面'].data)
    milliliters = mesh.calc_volume() * 1_000_000
    mesh.free()
    print(f'瓶体前壁 {(inside.y - outside.y) * 1000:.2f} mm，出液凹孔 {(opening.z - shoulder.z) * 1000:.2f} mm，'
          f'模型液体体积 {milliliters:.1f} mL，印字均位于标签内。', flush=True)
    if abs(milliliters - 300) > 3:
        raise ValueError('液面和标注容量不符')


def check_room(scene):
    root = scene.objects[SHELF]
    graph = bpy.context.evaluated_depsgraph_get()
    parts = room_parts(root, graph)
    tile = scene.objects['淋浴_南壁釉砖']
    tile_face = max((tile.matrix_world @ Vector(corner)).y for corner in tile.bound_box)
    gaps = [abs(min((pose @ point).y for point in data[0]) - tile_face)
            for name, data, pose in parts if name.startswith(TRAY_PADS)]
    if len(gaps) != 2 or max(gaps) > .00025:
        raise ValueError(f'托盘两只壁垫未贴到南墙 {gaps}')

    (data, pose), = ((data, pose) for name, data, pose in parts if name == TRAY_BODY)
    surface = tree(data, pose)
    bottle = scene.objects[SHAMPOO]
    bottle_points = [world @ vertex for _, raw, world in room_parts(bottle, graph) for vertex in raw[0]]
    wall_clearance = min(point.y for point in bottle_points) - tile_face
    if wall_clearance <= 0:
        raise ValueError('洗护瓶触及南墙')
    base_z = min(point.z for point in bottle_points)
    footprint = [point for point in bottle_points if point.z < base_z + .001]
    support = []
    for point in footprint:
        hit = surface.ray_cast(point - .001 * DOWN, DOWN, .008)[0]
        if hit is None:
            continue
        if hit.z > point.z + .00015:
            raise ValueError('托面穿过洗护瓶底')
        if abs(hit.z - base_z) < .00015:
            support.append(hit)
    if (not support or any(min(point[axis] for point in support) >= bottle.location[axis]
                          or max(point[axis] for point in support) <= bottle.location[axis] for axis in (0, 1))):
        raise ValueError('瓶底的承托没有跨过中心')
    print(f'两只壁垫最大误差 {max(gaps) * 1000:.3f} mm，托面有 {len(support)} 个瓶底接触采样，'
          f'离南墙最小 {wall_clearance * 1000:.1f} mm。', flush=True)


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--glb', type=Path)
    modes.add_argument('--bottle-glb', type=Path)
    modes.add_argument('--candidate', type=Path)
    modes.add_argument('--bottle-candidate', type=Path)
    args, render_args = parser.parse_known_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.glb:
        check_slots(args.glb)
        return
    if args.bottle_glb:
        check_bottle(args.bottle_glb)
        return
    scene = bpy.context.scene
    root = scene.objects[SHELF]
    bottle = scene.objects[SHAMPOO]
    if args.candidate or args.bottle_candidate:
        instance, asset, source = ((root, SHOWER_TRAY, args.candidate) if args.candidate
                                   else (bottle, PUMP_BOTTLE, args.bottle_candidate))
        with bpy.data.libraries.load(str(source.resolve()), link=True) as (_, loaded):
            loaded.collections = [asset]
        instance.instance_collection = loaded.collections[0]
        seat_shampoo(root, bottle)
        bpy.context.view_layer.update()
    if root.instance_collection.name != SHOWER_TRAY:
        raise ValueError(f'淋浴架原位未链接 {SHOWER_TRAY}')
    check_room(scene)
    if render_args:
        sys.argv[sys.argv.index('--') + 1:] = render_args
        render()


if __name__ == '__main__':
    main()
