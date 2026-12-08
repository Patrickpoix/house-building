"""制作可独立复用的薄缘圆角盥洗镜，并在住宅原位试装。"""

import argparse
from functools import partial
from math import pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_a019_study import rounded_box
from build_s001_whitebox import WALLS
from build_s003_bathroom_vanity import ASSET as VANITY
from build_s003_dining import rounded_rectangle
from build_s003_entry_mirror import pane
from build_s003_fixture_details import DRYER
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, link_asset, own_collection, room_material, write_asset_package
from check_s001_door_sweep import tree
from check_s003_counter_stool import room_parts
from render_s003_review import main as render


ASSET = 'A311'
FRAME = '圆角浴室镜_暖锡铝边'
GLASS = '圆角浴室镜_五毫米低铁玻璃'
RAIL = '圆角浴室镜_上部暗挂轨'
PAD = '圆角浴室镜_下部靠墙止动垫'
WIDTH, HEIGHT, RADIUS = .704, .828, .142
FRONT, GAUGE = -.035, .005
CORNER_STEPS = 42
DRYER_X = 4.76


def build():
    metal = room_material('圆角浴室镜_暖锡细砂阳极氧化铝', (.22, .195, .169), .34, .88)
    glass = room_material('圆角浴室镜_低铁抛光玻璃', (.996, .999, .994), .006)
    glass_shader = glass.node_tree.nodes['Principled BSDF']
    glass_shader.inputs['Transmission Weight'].default_value = 1
    glass_shader.inputs['IOR'].default_value = 1.52
    silver = room_material('圆角浴室镜_防变色背银', (.953, .946, .916), .013, 1)
    paint = room_material('圆角浴室镜_防潮背涂', (.055, .060, .056), .54)
    seal = room_material('圆角浴室镜_暖灰玻璃承托胶', (.115, .103, .091), .64)
    rear = FRONT + GAUGE

    # 窄铝边包住磨圆玻璃，背面向墙面收进。
    contour = ((FRONT + .0006, .0012), (FRONT + .0010, 0), (-.026, 0),
               (-.011, .006), (-.010, .010), (-.020, .013),
               (rear + .002, .007), (FRONT + .0015, .0046))
    rings = [[(x, y, z) for x, z, y in reversed(list(rounded_rectangle(
              WIDTH - 2 * inset, HEIGHT - 2 * inset, depth, RADIUS - inset, CORNER_STEPS)))]
             for depth, inset in contour]
    frame = ring_surface(FRAME, rings, [metal], closed_rows=True)
    glass_width, glass_height, glass_radius = WIDTH - .010, HEIGHT - .010, RADIUS - .005
    panel = partial(pane, corner_steps=CORNER_STEPS)
    return [
        frame,
        panel(GLASS, glass_width, glass_height,
             ((FRONT, .0005, glass_radius - .0005), (FRONT + .00045, 0, glass_radius),
              (rear - .00045, 0, glass_radius), (rear, .0005, glass_radius - .0005)), glass),
        panel('圆角浴室镜_银反射层', glass_width - .002, glass_height - .002,
             ((rear + .00002, 0, glass_radius - .001), (rear + .00010, 0, glass_radius - .001)), silver),
        panel('圆角浴室镜_防潮整幅背涂', glass_width - .002, glass_height - .002,
             ((rear + .00012, 0, glass_radius - .001), (rear + .00040, 0, glass_radius - .001)), paint),
        panel('圆角浴室镜_内收铝背板', WIDTH - .040, HEIGHT - .040,
             ((-.024, 0, RADIUS - .020), (-.020, 0, RADIUS - .020)), metal),
        rounded_box(RAIL, (0, -.006, .232), (.445, .030, .024), .003, metal),
        *(rounded_box(PAD, (x, -.010, -.255), (.051, .020, .025), .003, seal)
          for x in (-.180, .180)),
    ]


def wall_faces(scene):
    wall = next(item for item in WALLS if item[0] == 'bedroom_east')
    tile_face = max(obj.location.x + obj.dimensions.x / 2 for obj in scene.objects
                    if obj.name.startswith('卫浴_西墙薄釉砖') and obj.location.x > wall[2])
    return wall[2] + wall[5] / 2, tile_face


def north_wall_face():
    _, _, axis, _, _, thickness, _ = next(wall for wall in WALLS if wall[0] == 'bath_north')
    return axis - thickness / 2


def install(scene, package):
    frame = scene.objects['卫浴_圆角镜框']
    for name in (frame.name, '卫浴_镜面'):
        original = scene.objects[name]
        original.hide_render = True
        original.hide_set(True)
    _, tile_face = wall_faces(scene)
    # 北墙挂位离开镜边，站在台盆右侧仍能取用。
    dryer = scene.objects[DRYER]
    dryer.location.x = DRYER_X
    dryer.location.y = north_wall_face()
    dryer.rotation_euler.z = 0
    return link_asset(ASSET, package, (tile_face, frame.location.y, frame.location.z), pi / 2)


def check(scene, root):
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    parts = room_parts(root, graph)
    wall, tiles = wall_faces(scene)
    mounts = [abs(min((pose @ point).x for point in data[0]) - (wall if name == RAIL else tiles))
              for name, data, pose in parts if name == RAIL or name.startswith(PAD)]
    if len(mounts) != 3 or max(mounts) > .00025:
        raise ValueError(f'暗挂轨或双止动垫未落在安装面 {mounts}')
    mirror_surfaces = [tree(data, pose) for _, data, pose in parts]
    dryer_parts = room_parts(scene.objects[DRYER], graph)
    dryer_mount = [max((pose @ point).y for point in data[0]) for name, data, pose in dryer_parts
                   if name == '吹风机_壁托固定背板']
    if len(dryer_mount) != 1 or abs(dryer_mount[0] - north_wall_face()) > .00025:
        raise ValueError(f'吹风机固定背板未贴合北墙 {dryer_mount}')
    dryer_surfaces = [tree(data, pose) for _, data, pose in dryer_parts]
    obstacles = mirror_surfaces + [tree(data, pose) for _, data, pose in room_parts(scene.objects[VANITY], graph)]
    if any(obstacle.overlap(dryer) for obstacle in obstacles for dryer in dryer_surfaces):
        raise ValueError('吹风机与盥洗镜或柜体发生相交')
    print(f'暗挂轨与双垫最大贴墙误差 {max(mounts) * 1000:.3f} mm。'
          f'吹风机北墙背板贴合误差 {abs(dryer_mount[0] - north_wall_face()) * 1000:.3f} mm，'
          '与镜组及台盆柜无相交。', flush=True)


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--candidate', type=Path)
    modes.add_argument('--trial', type=Path)
    modes.add_argument('--check', action='store_true')
    args, render_args = parser.parse_known_args(sys.argv[sys.argv.index('--') + 1:])
    if args.candidate:
        folder = args.candidate.resolve()
        if folder.name != ASSET or folder.is_relative_to(LIBRARY) or render_args:
            parser.error('请指定正式库之外的 A311 候选目录')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(ASSET, build(), Vector()), folder)
        return
    scene = bpy.context.scene
    root = install(scene, args.trial.resolve()) if args.trial else scene.objects[ASSET]
    if args.check:
        source = root.instance_collection.library.filepath.replace('\\', '/')
        if source != f'//assets/{ASSET}/{ASSET}.blend':
            raise ValueError(f'{ASSET} 未使用正式库相对链接 {source}')
    check(scene, root)
    if render_args:
        sys.argv[sys.argv.index('--') + 1:] = render_args
        render()


if __name__ == '__main__':
    main()
