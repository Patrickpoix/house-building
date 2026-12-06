"""制作备餐、表面清洁、卫浴疏通和壁挂影音的独立资产。"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s001_whitebox import WALLS
from build_s003_bedroom import STAGES
from build_s003_cooking_station import satin_steel
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_home_essentials import top_of
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import lathe, rod
from build_s003_laundry_and_desk import bore
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, RENDERS, cylinder, mesh_object, own_collection, place_new, room_material, write_asset_package
from texture_s003_plain_weave import TILE, plain_weave_materials


WHISK, GRATER, SPRAY, PLUNGER, TV = ('A232', 'A233', 'A234', 'A235', 'A236')


def whisk():
    steel = satin_steel(WHISK)
    rubber = room_material('打蛋器_炭绿耐洗握把', (0.070, 0.111, 0.086), 0.52)
    tail = room_material('打蛋器_黑色端塞', (0.035, 0.051, 0.041), 0.57)
    parts = [rounded_box('打蛋器_椭圆止滑柄', (0, -0.083, 0.0135), (0.025, 0.114, 0.027), 0.012, rubber),
             rod('打蛋器_钢丝压接套', (0, -0.039, 0.019), (0, -0.011, 0.021), 0.010, steel),
             tube('打蛋器_尾端挂眼', [(-0.006, -0.138, 0.017), (-0.007, -0.153, 0.015),
                  (0, -0.158, 0.014), (0.007, -0.153, 0.015), (0.006, -0.138, 0.017)], 0.0015, steel),
             rounded_box('打蛋器_尾部端塞', (0, -0.135, 0.018), (0.020, 0.013, 0.021), 0.006, tail)]
    for index in range(8):
        angle = pi * index / 8
        length = 0.140 - 0.013 * abs(sin(angle)) - 0.0014 * index
        width = 0.0315 - 0.008 * abs(sin(angle))
        points = []
        for sample in range(73):
            t = sample * pi / 72
            along = sin(t)
            cross = cos(t) * (0.006 + width * along ** 0.96)
            points.append((cross * cos(angle), -0.016 + length * along,
                           0.021 + 0.005 * along + cross * sin(angle)))
        parts.append(tube('打蛋器_回弯弹簧钢丝', points, 0.00115, steel, 12))
    return parts


def grater():
    steel = satin_steel(GRATER)
    rubber = room_material('擦丝器_石墨隔滑包边', (0.065, 0.087, 0.074), 0.67)
    grip = room_material('擦丝器_暖米色耐洗握套', (0.60, 0.514, 0.364), 0.49)
    panels = []
    sides = 16
    for angle, columns, rows, hole_u, hole_v, lip in (
        (0, 5, 8, 0.25, 0.24, 0.0025), (pi, 7, 11, 0.20, 0.20, 0.0014),
        (pi / 2, 2, 6, 0.34, 0.13, 0.0017), (3 * pi / 2, 5, 10, 0.19, 0.19, 0.0013),
    ):
        broad = angle in (0, pi)
        lower_w, upper_w, lower_d, upper_d = (0.118, 0.085, 0.072, 0.055) if broad else (0.072, 0.055, 0.118, 0.085)
        vertices, faces, uv_points = [], [], []
        for row in range(rows):
            for col in range(columns):
                x0, y0 = col + 0.5, row + 0.5
                shift = 0.10 * (-1 if row % 2 else 1)
                index = len(vertices)
                for ring in range(4):
                    for i in range(sides):
                        a = pi / 4 + tau * i / sides
                        x, y = cos(a), sin(a)
                        if ring in (0, 3):
                            norm = max(abs(x), abs(y))
                            u, v = (x0 + 0.5 * x / norm) / columns, (y0 + 0.5 * y / norm) / rows
                            rise = 0
                        else:
                            u, v = (x0 + shift + hole_u * x) / columns, (y0 + hole_v * y) / rows
                            rise = lip * max(0, y) ** 2
                        w, d = (1 - v) * lower_w + v * upper_w, (1 - v) * lower_d + v * upper_d
                        lateral = (u - 0.5) * w
                        depth = -d / 2 - rise + (0.0007 if ring in (2, 3) else 0)
                        vertices.append((lateral * cos(angle) - depth * sin(angle),
                                         lateral * sin(angle) + depth * cos(angle), 0.010 + 0.172 * v))
                        uv_points.append((u, v * 1.5))
                for ring in range(3):
                    for i in range(sides):
                        a, b = index + ring * sides + i, index + ring * sides + (i + 1) % sides
                        faces.append((a, b, b + sides, a + sides))
        panel = mesh_object('擦丝器_拉深冲孔刃面', vertices, faces, [steel])
        uv = panel.data.uv_layers.new(name='钢板尺度')
        for face in panel.data.polygons:
            for loop in face.loop_indices:
                uv.data[loop].uv = uv_points[panel.data.loops[loop].vertex_index]
        panels.append(panel)
    for z, width, depth in ((0.005, 0.122, 0.076), (0.183, 0.090, 0.059)):
        points = list(rounded_rectangle(width, depth, z, 0.003, 12))
        panels.append(tube('擦丝器_卷边护圈', [*points, points[0]], 0.0048,
                           rubber if z < 0.01 else steel, 16))
    for x in (-1, 1):
        for y in (-1, 1):
            panels.append(rod('擦丝器_四面板折接边', (x * 0.059, y * 0.036, 0.008),
                              (x * 0.0425, y * 0.0275, 0.182), 0.0015, steel))
    panels.extend((tube('擦丝器_贯通上提手', [(-0.036, 0, 0.182), (-0.035, 0, 0.211),
                        (-0.025, 0, 0.223), (0.025, 0, 0.223), (0.035, 0, 0.211), (0.036, 0, 0.182)],
                        0.0049, steel, 18),
                   rounded_box('擦丝器_绝热软套', (0, 0, 0.223), (0.060, 0.021, 0.017), 0.007, grip)))
    return panels


def cleaning_spray():
    bottle = room_material('喷瓶_青灰本色HDPE', (0.25, 0.383, 0.338), 0.49)
    head = room_material('喷瓶_米色喷头罩壳', (0.60, 0.603, 0.490), 0.47)
    dark = room_material('喷瓶_橄榄按压件和喷口', (0.085, 0.179, 0.122), 0.52)
    label = room_material('喷瓶_温白哑面可写标签', (0.69, 0.68, 0.55), 0.7)
    profile = ((0.069, 0.056, 0, 0.018), (0.081, 0.064, 0.004, 0.018),
               (0.087, 0.069, 0.013, 0.019), (0.085, 0.069, 0.050, 0.019),
               (0.078, 0.064, 0.111, 0.019), (0.056, 0.048, 0.153, 0.019),
               (0.028, 0.028, 0.173, 0.013), (0.025, 0.025, 0.189, 0.012),
               (0.019, 0.019, 0.189, 0.009), (0.019, 0.019, 0.175, 0.009),
               (0.075, 0.059, 0.107, 0.017), (0.080, 0.062, 0.014, 0.017))
    container = ring_surface('喷瓶_吹塑瓶体和旋口', [list(rounded_rectangle(*p, 20)) for p in profile],
                             [bottle], caps=(True, True))
    trigger = tube('喷瓶_弯曲可独立压杆', [(0, -0.035, 0.212), (0, -0.032, 0.200),
                   (0, -0.037, 0.185), (0, -0.046, 0.170)], 0.006, dark, 20)
    for vertex in trigger.data.vertices:
        vertex.co.x *= 1.45
    parts = [container, cylinder('喷瓶_细密防滑旋盖', (0, 0, 0.188), 0.0168, 0.020, head, vertices=80),
             rounded_box('喷瓶_独立弧背泵体外罩', (0, -0.006, 0.215), (0.040, 0.076, 0.034), 0.014, head),
             rounded_box('喷瓶_可转前喷嘴', (0, -0.048, 0.216), (0.024, 0.014, 0.023), 0.0045, dark),
             rod('喷瓶_前喷嘴的中心小孔', (0, -0.053, 0.216), (0, -0.055, 0.216), 0.00145, head),
             rounded_box('喷瓶_前纸标', (0, -0.033, 0.072), (0.038, 0.0014, 0.045), 0.00065, label),
             trigger]
    for i in range(32):
        a = tau * i / 32
        rib = rounded_box('喷瓶_旋盖指腹止滑筋', (0.0165 * cos(a), 0.0165 * sin(a), 0.188),
                          (0.00155, 0.0013, 0.014), 0.00055, head)
        rib.rotation_euler.z = a
        parts.append(rib)
    return parts


def plunger():
    cup = room_material('皮搋_赤陶色柔韧橡胶', (0.24, 0.079, 0.055), 0.63)
    stem = room_material('皮搋_雾白玻纤柄', (0.61, 0.61, 0.525), 0.44)
    grip = room_material('皮搋_暖灰硅胶握套', (0.10, 0.120, 0.108), 0.64)
    profile = ((0.068, 0.000), (0.071, 0.001), (0.072, 0.005), (0.069, 0.010), (0.062, 0.016),
               (0.058, 0.034), (0.050, 0.052), (0.037, 0.066), (0.025, 0.072), (0.020, 0.077),
               (0.019, 0.094), (0.014, 0.094), (0.013, 0.073), (0.020, 0.068), (0.029, 0.064),
               (0.045, 0.051), (0.054, 0.034), (0.059, 0.015), (0.064, 0.008), (0.064, 0.003), (0.064, 0))
    rings = [[(r * cos(tau * i / 96), r * sin(tau * i / 96), z) for i in range(96)] for r, z in profile]
    return [ring_surface('皮搋_一体弹性碗和密封唇', rings, [cup], closed_rows=True),
            cylinder('皮搋_锁入胶座的玻纤杆', (0, 0, 0.236), 0.0120, 0.333, stem, vertices=64),
            rounded_box('皮搋_柄尾椭圆软握把', (0, 0, 0.393), (0.032, 0.029, 0.091), 0.014, grip)]


def television(output=LIBRARY / TV):
    rim = room_material('电视_暖石墨阳极铝框', (.108, .113, .091), .39, .88)
    back = room_material('电视_磨砂深灰后罩', (.023, .028, .024), .59)
    socket = room_material('电视_接口内黑色树脂', (0.013, 0.017, 0.018), 0.68)
    glass = room_material('电视_关机中性低反射玻璃', (.011, .013, .014), .205)
    glazing = glass.node_tree.nodes["Principled BSDF"]
    glazing.inputs['IOR'].default_value = 1.47
    glazing.inputs['Specular IOR Level'].default_value = .35
    light = room_material('电视_暗陶红待机点', (.28, .051, .025), .39)
    cloth, = plain_weave_materials(output, TV, '电视扬声器', [
        ('炭苔声学织布', (.041, .044, .036), (.063, .062, .049)),
    ], map_label='声学织布')

    forward = Matrix.Rotation(pi / 2, 4, 'X')
    # 浅框截面连续包边，仅在玻璃和织布前形成一道窄缝。
    rows = ((.9560, .5550, .0398, .0048), (.9610, .5600, .0413, .0063),
            (.9620, .5610, .0432, .0068), (.9620, .5610, .0526, .0068),
            (.9601, .5591, .0542, .0060), (.9490, .5480, .0542, .0035),
            (.9472, .5462, .0525, .0026), (.9472, .5462, .0492, .0026),
            (.9520, .5510, .0398, .0041))
    frame = ring_surface('电视_环形阳极铝薄框',
                         [[forward @ Vector(point) for point in rounded_rectangle(*row, 18)] for row in rows],
                         [rim], closed_rows=True)
    panel = rounded_box('电视_独立低反射屏幕', (0, -.0516, .0087), (.9464, .0035, .5288), .00135, glass)
    speaker = rounded_box('电视_底边内嵌织物声学罩', (0, -.0515, -.2641), (.9460, .0031, .0161), .0012, cloth)
    speaker_uv = speaker.data.uv_layers.active
    for loop in speaker.data.loops:
        point = speaker.data.vertices[loop.vertex_index].co
        speaker_uv.data[loop.index].uv = (point.x / TILE, point.z / TILE)
    core = rounded_box('电视_玻璃与网布共用承板', (0, -.0457, 0), (.9484, .0116, .5474), .0030, back)
    housing_sections = ((.656, .305, .0133, .013), (.685, .319, .0146, .017),
                        (.715, .336, .0205, .022), (.737, .344, .0310, .024),
                        (.747, .346, .0433, .024))
    housing = ring_surface('电视_薄楔背部电源舱',
                           [[forward @ Vector(point) + Vector((0, 0, -.060))
                             for point in rounded_rectangle(*row, 18)] for row in housing_sections],
                           [back], caps=(True, True))
    indicator = rounded_box('电视_下沿细小待机点', (.435, -.0530, -.2642), (.0038, .0009, .0010), .00035, light)
    parts = [frame, panel, speaker, core, housing, indicator]
    for x in (-0.10, 0.10):
        parts.append(rounded_box('电视_背部壁挂导轨', (x, -.0145, -.032), (.039, .017, .252), .0058, rim))
        for z in (-0.10, 0.10):
            parts.append(rod('电视_壁挂四点垫圈', (x, -0.023, z), (x, -0.010, z), 0.008, socket))
    parts.append(rounded_box('电视_背部壁装板', (0, -0.005, -0.031), (0.303, 0.010, 0.127), 0.004, rim))
    for x in (-.308, -.282, -.256):
        # 插口朝下，接线可从机身后腔引出，装墙后仍有操作方向。
        recess = rounded_box('电视_HDMI沉口', (x, -.0283, -.2284), (.0171, .0064, .015), .00135, back)
        bpy.context.view_layer.update()
        bore(housing, recess)
        socket_rows = ((.0160, .0055, -.2317, .0011), (.0162, .0057, -.2313, .0012),
                       (.0162, .0057, -.2240, .0012), (.0174, .0066, -.2228, .0013),
                       (.0174, .0066, -.2219, .0013), (.0139, .0042, -.2219, .00086),
                       (.0139, .0042, -.2315, .00086), (.0142, .0044, -.2317, .00090))
        sleeve = ring_surface('电视_HDMI接口金属壳',
                              [[(px + x, py - .0283, z) for px, py, z in rounded_rectangle(*row, 8)]
                               for row in socket_rows], [rim], closed_rows=True)
        tongue = rounded_box('电视_HDMI绝缘舌', (x, -.0280, -.2276), (.0118, .00080, .0066), .00028, socket)
        parts.extend((sleeve, tongue))
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'storage-and-care/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'preparation-and-maintenance/house.blend')
    parser.add_argument('--build-only', action='store_true')
    parser.add_argument('--tv-candidate', type=Path, help='在正式库外输出壁挂电视候选')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.tv_candidate:
        directory = args.tv_candidate.resolve()
        if directory.name != TV or directory.is_relative_to(LIBRARY):
            parser.error(f'请在正式库之外指定 {TV} 目录')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(TV, television(directory), (0, 0, 0)), directory)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    folding_table = scene.objects['A117']
    folding_top = top_of(folding_table, folding_table.instance_collection.all_objects['家政柜_连续折叠台面'])
    tile = next(obj for obj in scene.objects if obj.name.startswith('卫浴_砂岩地砖'))
    tile_top = max((tile.matrix_world @ Vector(point)).z for point in tile.bound_box)
    wall = next(wall for wall in WALLS if wall[0] == 'bedroom_north')
    wall_face = wall[2] + wall[5] / 2
    cabinet = scene.objects['A186']
    counter_top = max(top_of(cabinet, part) for part in cabinet.instance_collection.all_objects if part.type == 'MESH')
    positions = (
        (WHISK, whisk, (9.20, 9.44, counter_top), -0.90,
         'kitchen-balloon-whisk', (8.94, 8.89, 1.28), (9.20, 9.44, 0.96), 69),
        (GRATER, grater, (9.62, 9.62, counter_top), -pi / 4,
         'kitchen-box-grater', (9.10, 9.13, 1.39), (9.62, 9.62, 1.06), 65),
        (SPRAY, cleaning_spray, (4.84, 2.772, folding_top), pi,
         'utility-trigger-spray', (4.89, 3.48, 1.38), (4.84, 2.772, folding_top + 0.11), 66),
        (PLUNGER, plunger, (6.56, 2.24, tile_top), 0,
         'bathroom-plunger', (6.25, 1.62, 0.73), (6.56, 2.24, 0.22), 47),
        (TV, television, (2.98, wall_face, 1.18), pi,
         'living-television', (2.72, 5.77, 1.53), (2.98, 4.11, 1.17), 38),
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
