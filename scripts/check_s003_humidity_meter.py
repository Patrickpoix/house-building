"""核对温湿度计的液晶面、进气槽、后撑和床头柜原位。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_storage_and_care import METER, METER_TILT, METER_VENTS
from check_s001_door_sweep import tree
from check_s003_breakfast_plate import linked_asset_roots, mat_height
from check_s003_counter_stool import room_parts, shapes
from render_s003_review import main as render


def check_glb(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    scene = bpy.context.scene
    parts = shapes(scene.objects, bpy.context.evaluated_depsgraph_get(), Matrix.Identity(4))
    front = parts['温湿度计_窄边贯通前壳']
    display = parts['温湿度计_内嵌反射屏']
    back = parts['温湿度计_后壳带贯通进气槽']
    stand = parts['温湿度计_背藏折撑']
    if not (front.overlap(display) and front.overlap(back) and back.overlap(stand)):
        raise ValueError('屏、双壳或后撑未接合')
    cover = parts['温湿度计_薄电池盖']
    if not back.overlap(cover) or stand.overlap(cover):
        raise ValueError('电池盖未装到背壳或被后撑挡住')
    front_feet = [part for name, part in parts.items() if name.startswith('温湿度计_前沿止滑片')]
    if len(front_feet) != 2 or not all(front.overlap(foot) or back.overlap(foot) for foot in front_feet):
        raise ValueError('前沿止滑片未接入壳体')
    if not stand.overlap(parts['温湿度计_折撑止滑片']):
        raise ValueError('折撑止滑片未接入后撑')

    tilt = Matrix.Rotation(METER_TILT, 4, 'X')
    inward = tilt.to_3x3() @ Vector((0, -1, 0))
    for x in METER_VENTS:
        if back.ray_cast(tilt @ Vector((x, .010, .054)), inward, .009)[0] is not None:
            raise ValueError(f'进气槽 {x:g} m 未穿透背壳')
    if back.ray_cast(tilt @ Vector((.014, .010, .054)), inward, .009)[0] is None:
        raise ValueError('进气槽旁应保留实体背壳')
    print('内嵌面屏、双壳、三处止滑片、后撑及四个贯通槽通过。', flush=True)


def check_room(root):
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    parts = room_parts(root, graph)
    top = [tree(mesh, pose, epsilon=0) for _, mesh, pose in room_parts(scene.objects['A112'], graph)]
    contact = []
    for name, (vertices, _), pose in parts:
        if '止滑片' not in name:
            continue
        point = min((pose @ vertex for vertex in vertices), key=lambda v: v.z)
        height = mat_height(top, point)
        if height is None:
            raise ValueError(f'{name} 下无床头柜承托')
        contact.append(abs(point.z - height))
    if len(contact) != 3 or max(contact) > .00015:
        raise ValueError(f'三点承托误差：{contact}')
    meter = [tree(mesh, pose, epsilon=0) for _, mesh, pose in parts]
    for asset in ('A169', 'A258', 'A274'):
        adjacent = [tree(mesh, pose, epsilon=0) for _, mesh, pose in room_parts(scene.objects[asset], graph)]
        if any(part.overlap(other) for part in meter for other in adjacent):
            raise ValueError(f'温湿度计与 {asset} 相交')
    print(f'三点最大贴合误差 {max(contact)*1000:.3f} mm，床头钟、手机和线材均无相交。', flush=True)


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
    root, = linked_asset_roots(METER, args.candidate)
    check_room(root)
    if args.render:
        sys.argv = ['blender', '--', 'bedroom-bedside-clock', 'bedroom-humidity-meter', '--output', str(args.render),
                    '--prefix', '', '--device', 'CUDA', '--texture-limit', '2048', '--width', '1440',
                    '--samples', '44', '--focus-zone', '0', '0', '4.2', '5.64']
        render()


if __name__ == '__main__':
    main()
