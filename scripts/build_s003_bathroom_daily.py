"""按盥洗台与淋浴间实尺制作牙膏、剃须刀和排水搁架。"""

import argparse
from math import copysign, cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bedroom import STAGES
from build_s003_cooking_station import satin_steel
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_kitchen_props import rod
from build_s003_kitchen_storage import print_mark
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, RENDERS, cylinder, own_collection, place_new, room_material, write_asset_package
from build_s003_reusable_openings import cut_mortise


PASTE, RAZOR, SHELF = 'A213', 'A214', 'A215'
SHOWER_TRAY = 'A313'
TRAY_BODY = '淋浴托盘_折弯排水壳'
TRAY_PADS = '淋浴托盘_双片贴墙密封垫'
TRAY_WATER_SLOTS = tuple((x, y) for x in (-.099, -.033, .033, .099) for y in (-.088, -.049))


def toothpaste():
    film = room_material('牙膏_雾蓝复合软管', (0.22, 0.44, 0.45), 0.43)
    cuff = room_material('牙膏_骨白旋盖', (0.70, 0.74, 0.67), 0.49)
    ink = room_material('牙膏_深海绿油墨', (0.039, 0.117, 0.117), 0.64)
    bright = room_material('牙膏_灰米印刷', (0.79, 0.81, 0.69), 0.55)
    profile = ((-0.076, 0.019, 0.0015, 0.006), (-0.070, 0.020, 0.0021, 0.006),
               (-0.061, 0.021, 0.006, 0.008), (-0.050, 0.022, 0.010, 0.011),
               (-0.034, 0.0225, 0.0132, 0.0132), (-0.019, 0.023, 0.014, 0.014),
               (0.000, 0.023, 0.014, 0.014), (0.023, 0.0225, 0.0135, 0.014),
               (0.042, 0.020, 0.0125, 0.015), (0.052, 0.013, 0.011, 0.016),
               (0.055, 0.0085, 0.0078, 0.017))
    rings = []
    for y, width, height, center in profile:
        squareness = 0.69 if y < 0.029 else 0.90
        rings.append([(width * copysign(abs(cos(a)) ** squareness, cos(a)), y,
                       center - height * copysign(abs(sin(a)) ** squareness, sin(a)))
                      for a in (tau * i / 56 for i in range(56))])
    body = ring_surface('牙膏_尾缝压扁的复合膜软管', rings, [film], caps=(True, True))
    body.modifiers.new('软管连续鼓形', 'SUBSURF').levels = 2
    parts = [body, rounded_box('牙膏_热压尾缝', (0, -0.0735, 0.006), (0.039, 0.0055, 0.0034), 0.001, film),
             rod('牙膏_独立细颈', (0, 0.052, 0.017), (0, 0.064, 0.017), 0.0085, cuff),
             rod('牙膏_可旋纹盖', (0, 0.055, 0.017), (0, 0.077, 0.017), 0.0138, cuff)]
    for i in range(36):
        a = tau * i / 36
        x, z = 0.0134 * cos(a), 0.017 + 0.0134 * sin(a)
        parts.append(rod('牙膏_旋盖直纹', (x, 0.058, z), (x, 0.074, z), 0.00065, cuff))
    marks = [print_mark('牙膏_名称', 'MINT', (0, -0.008, 0), 0.010, bright),
             print_mark('牙膏_净重', '90 g', (0, 0.006, 0), 0.0055, ink),
             print_mark('牙膏_印刷细条', '___', (0, 0.016, 0), 0.0082, bright)]
    bpy.context.view_layer.update()
    surface = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
    for mark in marks:
        for vertex in mark.data.vertices:
            x, y, _ = mark.matrix_world @ vertex.co
            hit, _, _, _ = surface.ray_cast((x, y, 0.04), (0, 0, -1), 0.04)
            if hit is None:
                raise ValueError('牙膏印刷超出管身')
            vertex.co.z = hit.z + 0.00008
    parts.extend(marks)
    return parts


def cartridge_razor():
    steel = satin_steel(RAZOR)
    shell = room_material('剃须刀_雾青抗滑聚丙烯', (0.088, 0.224, 0.203), 0.43)
    rubber = room_material('剃须刀_深灰绿包胶', (0.041, 0.073, 0.064), 0.68)
    soap = room_material('剃须刀_青白润滑条', (0.44, 0.65, 0.53), 0.49)
    dark = room_material('剃须刀_刀匣深色框架', (0.029, 0.041, 0.037), 0.42)
    profile = ((-0.080, 0.004, 0.003, 0.006), (-0.077, 0.009, 0.005, 0.0054),
               (-0.065, 0.010, 0.0057, 0.0057), (-0.037, 0.0095, 0.0059, 0.0063),
               (-0.008, 0.0080, 0.0054, 0.0073), (0.020, 0.0067, 0.0046, 0.0095),
               (0.039, 0.0069, 0.0038, 0.0111), (0.050, 0.0095, 0.0034, 0.0105),
               (0.057, 0.0117, 0.0033, 0.0096))
    rings = [[(width * cos(a), y, center - height * sin(a)) for a in (tau * k / 40 for k in range(40))]
             for y, width, height, center in profile]
    handle = ring_surface('剃须刀_偏置颈部与流线握柄', rings, [shell, rubber], caps=(True, True))
    for face in handle.data.polygons:
        row, col = divmod(face.index, 40)
        face.material_index = int(1 <= row <= 4 and 23 <= col <= 36)
    handle.modifiers.new('握柄曲面', 'SUBSURF').levels = 2
    parts = [handle,
             rod('剃须刀_刀匣独立枢轴', (-0.014, 0.056, 0.0090), (0.014, 0.056, 0.0090), 0.0025, steel),
             rounded_box('剃须刀_刀匣底骨架', (0, 0.063, 0.004), (0.043, 0.017, 0.008), 0.003, dark),
             rounded_box('剃须刀_前导梳', (0, 0.0563, 0.009), (0.040, 0.0034, 0.003), 0.001, rubber),
             rounded_box('剃须刀_后沿润滑带', (0, 0.0703, 0.0093), (0.040, 0.0036, 0.0029), 0.001, soap)]
    for x in (-0.0205, 0.0205):
        parts.append(rounded_box('剃须刀_刀匣侧边防护', (x, 0.063, 0.0087), (0.003, 0.016, 0.005), 0.0014, shell))
    for i in range(5):
        y = 0.0595 + i * 0.0019
        blade = rounded_box('剃须刀_单层平刃', (0, y, 0.0091), (0.037, 0.0011, 0.00085), 0.00022, steel)
        blade.rotation_euler.x = -0.26
        parts.append(blade)
    for i in range(8):
        y = -0.060 + i * 0.005
        parts.append(rounded_box('剃须刀_握持短条', (0, y, 0.01155), (0.011, 0.0013, 0.0014), 0.0006, rubber))
    return parts


def shower_rack():
    metal = satin_steel(SHELF)
    shadow = room_material('淋浴架_安装垫', (0.042, 0.055, 0.053), 0.64)
    parts = []
    for x in (-0.117, 0.117):
        parts.extend((rounded_box('淋浴架_贴墙密封垫', (x, -0.0018, 0.002), (0.042, 0.0036, 0.065), 0.0016, shadow),
                      rounded_box('淋浴架_两点螺固背板', (x, -0.0065, 0.002), (0.042, 0.010, 0.065), 0.004, metal)))
        for z in (-0.018, 0.022):
            parts.append(rod('淋浴架_沉头固定件', (x, -0.011, z), (x, -0.013, z), 0.0032, metal))
        # 两支臂与下层栅条相接，前沿的护栏比托面高 24 毫米。
        parts.append(rounded_box('淋浴架_承托折边臂', (x, -0.062, -0.013), (0.017, 0.105, 0.012), 0.004, metal))
    for z, w, d, radius in ((-0.006, 0.305, 0.114, 0.018), (0.018, 0.309, 0.117, 0.020)):
        profile = ((w - 0.002, d - 0.002, z - 0.003), (w, d, z - 0.0018), (w, d, z + 0.0018),
                   (w - 0.002, d - 0.002, z + 0.003), (w - 0.010, d - 0.010, z + 0.003),
                   (w - 0.012, d - 0.012, z + 0.0018), (w - 0.012, d - 0.012, z - 0.0018),
                   (w - 0.010, d - 0.010, z - 0.003))
        rings = [[(x, y - 0.067, pz) for x, y, pz in rounded_rectangle(a, b, height, radius, 18)]
                 for a, b, height in profile]
        parts.append(ring_surface('淋浴架_圆角围栏', rings, [metal], closed_rows=True))
    for y in (-0.103, -0.091, -0.079, -0.067, -0.055, -0.043, -0.031):
        parts.append(rounded_box('淋浴架_排水托条', (0, y, -0.006), (0.296, 0.006, 0.006), 0.0015, metal))
    for x in (-0.131, 0.131):
        for y in (-0.115, -0.020):
            parts.append(cylinder('淋浴架_护栏立柱', (x, y, 0.006), 0.0031, 0.027, metal))
    return parts


def shower_tray():
    graphite = room_material('淋浴托盘_温石墨细砂涂铝', (.082, .074, .065), .42)
    gasket = room_material('淋浴托盘_灰褐硅胶', (.075, .067, .059), .69)
    steel = room_material('淋浴托盘_隐藏缎面不锈钢', (.34, .33, .30), .34, .85)
    # 水平承托面沿用原 1.042 m 标高，卷口下方留出隐入式承壁空间。
    profile = ((.282, .089, -.0062, .015), (.293, .101, -.0062, .019),
               (.304, .111, -.0004, .022), (.310, .117, .0170, .024),
               (.309, .116, .0191, .0235), (.306, .113, .0198, .0215),
               (.303, .110, .0181, .0208), (.299, .106, .0030, .0200),
               (.293, .101, -.0012, .0185), (.282, .089, -.0030, .0150))
    rings = [[(x, y - .066, z) for x, y, z in rounded_rectangle(w, d, h, radius, 20)]
             for w, d, h, radius in profile]
    body = ring_surface(TRAY_BODY, rings, [graphite], caps=(True, True))
    for x, y in TRAY_WATER_SLOTS:
        cutter_rings = [[(x + u, y + v, z) for u, v, z in rounded_rectangle(.047, .0065, height, .0032, 12)]
                        for height in (-.012, .006)]
        cutter = ring_surface('淋浴托盘_通槽刀具', cutter_rings, [graphite], caps=(True, True))
        cut_mortise(body, cutter)
    lip = body.modifiers.new('排水槽窄倒圆', 'BEVEL')
    lip.width = .00045
    lip.segments = 3
    lip.limit_method = 'ANGLE'
    body.modifiers.new('大面积底面保持平整', 'WEIGHTED_NORMAL')
    parts = [body]
    for x in (-.106, .106):
        parts.extend((rounded_box(TRAY_PADS, (x, -.001, -.007), (.041, .002, .031), .0007, gasket),
                      rounded_box('淋浴托盘_内退墙挂座', (x, -.0065, -.007), (.038, .010, .028), .003, graphite),
                      rounded_box('淋浴托盘_下藏承托舌', (x, -.024, -.009), (.029, .032, .006), .0015, steel)))
    return parts


def seat_shampoo(shelf, bottle):
    # 让瓶底退出前沿圆弧，同时保留原有侧向留白。
    bottle.location.y = shelf.location.y + .083


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'kitchen-storage/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'bathroom-daily/house.blend')
    parser.add_argument('--build-only', action='store_true')
    parser.add_argument('--tray-candidate', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.tray_candidate:
        folder = args.tray_candidate.resolve()
        if folder.name != SHOWER_TRAY or folder.is_relative_to(LIBRARY):
            parser.error(f'请在正式库之外指定 {SHOWER_TRAY} 候选目录')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(SHOWER_TRAY, shower_tray(), Vector()), folder)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    brush = scene.objects['A156']
    soap = scene.objects['A157']
    tile = scene.objects['淋浴_南壁釉砖']
    tile_y = max((tile.matrix_world @ Vector(point)).y for point in tile.bound_box)
    positions = (
        (PASTE, toothpaste, (brush.location.x - 0.078, 2.299, brush.location.z), -0.23,
         'bathroom-toothpaste', (4.77, 2.10, 1.22), (4.29, 2.30, 0.89), 66),
        (RAZOR, cartridge_razor, (4.40, 1.598, soap.location.z), 0.34,
         'bathroom-razor', (4.81, 1.44, 1.27), (4.38, 1.61, 0.89), 64),
        (SHELF, shower_rack, (4.59, tile_y, 1.045), pi,
         'bathroom-shower-rack', (4.78, 0.86, 1.40), (4.59, 0.27, 1.045), 56),
    )
    for asset, build, center, rotation, name, eye, aim, lens in positions:
        place_new(asset, build(), center, rotation)
        scene_camera(scene, name, eye, aim, lens)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    if not args.build_only:
        for _, _, _, _, name, _, _, _ in positions:
            scene.camera = scene.objects[name]
            scene.render.filepath = str(RENDERS / f'{name}.png')
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
