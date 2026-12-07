"""制作家用急救收纳、衣物护理、温湿度与便携供电资产。"""

import argparse
from math import copysign, cos, pi, radians, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import interpolate_bezier

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bedroom import BEDROOM_FLOOR, STAGES
from build_s003_bookshelf_study import white_oak_material
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_entry_bench import END_TILE, oak_end_grain
from build_s003_home_essentials import top_of
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import rod
from build_s003_kitchen_storage import print_mark
from build_s003_laundry_and_desk import bore
from build_s003_linen_bin import linen_bin
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, RENDERS, cylinder, mesh_object, own_collection, place_new, room_material, write_asset_package


KIT, BIN, METER, CHARGER, STEP, ROLLER = ('A226', 'A227', 'A228', 'A229', 'A230', 'A231')
STEP_TOP = '踏凳_白橡实木踏面与贯通提孔'
STEP_FRAME = '踏凳_连续弯折承重侧架'
STEP_FOOT = '踏凳_薄片止滑脚'
STEP_STEP_HEIGHT = .296
STEP_HANDLE_Y = .073
STEP_GROOVE_ROWS = (-.060, -.044, -.028)
METER_TILT = radians(-9)
METER_VENTS = (-.0075, -.0025, .0025, .0075)


def first_aid_case():
    shell = room_material('急救箱_米灰防撞外壳', (0.66, 0.67, 0.57), 0.46)
    latch = room_material('急救箱_橄榄绿可开前扣', (0.10, 0.23, 0.15), 0.52)
    seal = room_material('急救箱_深色合盖密封', (0.039, 0.061, 0.049), 0.66)
    ink = room_material('急救箱_白色图形', (0.71, 0.77, 0.66), 0.65)
    profile = ((0.244, 0.154, 0.002, 0.016), (0.258, 0.170, 0.012, 0.019),
               (0.260, 0.172, 0.068, 0.021), (0.255, 0.169, 0.070, 0.019),
               (0.246, 0.158, 0.070, 0.014), (0.245, 0.157, 0.057, 0.014),
               (0.241, 0.153, 0.011, 0.014))
    body = ring_surface('急救箱_空腔压铸箱体', [list(rounded_rectangle(*row, 14)) for row in profile],
                        [shell], caps=(True, True))
    parts = [body,
             rounded_box('急救箱_可翻上盖', (0, 0, 0.083), (0.262, 0.174, 0.028), 0.012, shell),
             rounded_box('急救箱_绿底识别牌', (0, 0.008, 0.0972), (0.043, 0.043, 0.0012), 0.00058, latch),
             rounded_box('急救箱_十字横画', (0, 0.008, 0.09791), (0.026, 0.0078, 0.00024), 0.00010, ink),
             rounded_box('急救箱_十字竖画', (0, 0.008, 0.09803), (0.0078, 0.026, 0.00024), 0.00010, ink)]
    for x in (-0.078, 0.078):
        parts.extend((rod('急救箱_独立背铰轴', (x - 0.021, 0.085, 0.070), (x + 0.021, 0.085, 0.070), 0.0047, latch),
                      rounded_box('急救箱_前扣底座', (x, -0.086, 0.059), (0.032, 0.008, 0.026), 0.0032, seal),
                      rounded_box('急救箱_翻折前扣', (x, -0.091, 0.068), (0.026, 0.008, 0.026), 0.0034, latch)))
        for y in (-0.055, 0.055):
            parts.append(cylinder('急救箱_四只一体止滑脚', (x, y, 0.002), 0.008, 0.004, seal))
    grip = [(-0.037, -0.084, 0.043), (-0.038, -0.103, 0.038), (-0.028, -0.112, 0.037),
            (0.029, -0.112, 0.037), (0.038, -0.103, 0.038), (0.037, -0.084, 0.043)]
    parts.append(tube('急救箱_独立提柄', grip, 0.0052, latch, 22))
    return parts


def meter_readout(ink, depth):
    segments = (
        ((0, 1), (1, 1)), ((1, 1), (1, .5)), ((1, .5), (1, 0)),
        ((0, 0), (1, 0)), ((0, .5), (0, 0)), ((0, 1), (0, .5)), ((0, .5), (1, .5)),
    )
    digit_segments = {'2': (0, 1, 6, 4, 3), '4': (5, 6, 1, 2), '8': tuple(range(7))}
    vertices, faces = [], []
    readout = (('22.4', -.028, .034, .0052, .0116), ('48', .0085, .034, .0062, .0116))
    for number, x, z, width, height in readout:
        for digit in number:
            if digit == '.':
                n = len(vertices)
                vertices.extend((x + u * .0012, depth, z + v * .0012)
                                for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)))
                faces.append(tuple(range(n, n + 4)))
                x += .0029
                continue
            for index in digit_segments[digit]:
                first, last = segments[index]
                a = Vector((x + first[0] * width, z + first[1] * height))
                b = Vector((x + last[0] * width, z + last[1] * height))
                direction = (b - a).normalized()
                cross = Vector((-direction.y, direction.x)) * .00042
                ends = a + direction * .00072, b - direction * .00072
                n = len(vertices)
                outline = (a + direction * .00024, ends[0] - cross, ends[1] - cross,
                           b - direction * .00024, ends[1] + cross, ends[0] + cross)
                vertices.extend((point.x, depth, point.y) for point in outline)
                faces.append(tuple(range(n, n + len(outline))))
            x += width + .0021
    display = mesh_object('温湿度计_液晶分段数字', vertices, faces, [ink])
    uv = display.data.uv_layers.new(name='液晶平面UV')
    for loop in display.data.loops:
        x, _, z = vertices[loop.vertex_index]
        uv.data[loop.index].uv = (x / .071 + .5, z / .051)
    return display


def humidity_meter():
    shell = room_material('温湿度计_石灰白细砂外壳', (.69, .668, .605), .45)
    rear = room_material('温湿度计_浅暖灰背壳', (.365, .352, .315), .54)
    foot = room_material('温湿度计_暖灰防滑胶', (.125, .118, .104), .77)
    screen = room_material('温湿度计_暖灰反射液晶', (.288, .315, .280), .29)
    ink = room_material('温湿度计_石墨液晶', (.019, .024, .018), .46)
    profile = ((.079, .065, .0065, .0027), (.082, .068, .008, .0007),
               (.082, .068, .008, -.0039), (.0807, .0667, .0074, -.0057),
               (.0720, .0545, .0046, -.0057), (.0705, .0530, .0038, -.0047),
               (.0705, .0530, .0038, .0004), (.077, .063, .006, .0027))
    face_center = .036
    rings = [[(x, depth, face_center + z) for x, z, _ in rounded_rectangle(w, h, 0, radius, 18)]
             for w, h, radius, depth in profile]
    bezel = ring_surface('温湿度计_窄边贯通前壳', rings, [shell], closed_rows=True)
    back_profile = ((.075, .061, .0057, .0058), (.078, .064, .0064, .005),
                    (.079, .065, .0065, .0033), (.079, .065, .0065, .0016))
    back_rings = [[(x, depth, face_center + z) for x, z, _ in rounded_rectangle(w, h, 0, radius, 18)]
                  for w, h, radius, depth in back_profile]
    backing = ring_surface('温湿度计_后壳带贯通进气槽', back_rings, [rear], caps=(True, True))
    for x in METER_VENTS:
        cutter = rounded_box('进气槽切体', (x, .004, .054), (.0015, .016, .008), .00065, rear)
        bore(backing, cutter)
    display = rounded_box('温湿度计_内嵌反射屏', (0, -.00355, face_center), (.072, .003, .0545), .0015, screen)
    cover = rounded_box('温湿度计_薄电池盖', (-.026, .00585, .028), (.022, .00125, .022), .00059, rear)
    depth = -.005075
    parts = [bezel, backing, display, cover, meter_readout(ink, depth)]
    for label, x, z, size in (('°C', -.0003, .0365, .0055), ('%', .027, .0365, .0055),
                               ('TEMP', -.0158, .024, .004), ('RH', .0173, .024, .004)):
        mark = print_mark(f'温湿度计_{label}标记', label, (x, depth, z), size, ink)
        mark.rotation_euler.x = pi / 2
        parts.append(mark)
    tilt = Matrix.Rotation(METER_TILT, 4, 'X')
    bpy.context.view_layer.update()
    for part in parts:
        part.matrix_world = tilt @ part.matrix_world

    lower, upper = Vector((0, .030, .0043)), Vector((0, .0113, .030))
    stand = rounded_box('温湿度计_背藏折撑', (lower + upper) / 2,
                        (.028, .0042, (upper - lower).length + .004), .0016, rear)
    stand.rotation_euler = (upper - lower).to_track_quat('Z', 'Y').to_euler()
    parts.append(stand)
    parts.append(rounded_box('温湿度计_折撑止滑片', (0, .0308, .00145), (.024, .006, .0029), .0012, foot))
    for x in (-.026, .026):
        parts.append(rounded_box('温湿度计_前沿止滑片', (x, .0001, .00145), (.013, .0065, .0029), .00115, foot))
    return parts


def usb_charger():
    case = room_material('充电器_浅硅灰磨砂外壳', (0.66, 0.70, 0.66), 0.51)
    dark = room_material('充电器_接口深色衬', (0.053, 0.080, 0.071), 0.52)
    nickel = room_material('充电器_拉丝镀镍插脚', (0.45, 0.46, 0.41), 0.34, 0.88)
    identifier = room_material('充电器_接口青色舌片', (0.080, 0.24, 0.22), 0.54)
    parts = [rounded_box('充电器_一体式壳体', (0, 0, 0.017), (0.043, 0.058, 0.034), 0.007, case),
             rounded_box('充电器_独立输出端小面板', (0, -0.0285, 0.017), (0.040, 0.003, 0.031), 0.0014, case)]
    for x in (-0.0063, 0.0063):
        parts.append(rounded_box('充电器_两片可折收金属插脚', (x, 0.0395, 0.016), (0.0022, 0.021, 0.0062), 0.0008, nickel))
    for z in (0.010, 0.0225):
        rim = ((0.010, 0.0045, 0.030), (0.010, 0.0045, 0.032),
               (0.0079, 0.0026, 0.032), (0.0079, 0.0026, 0.030))
        rings = [[(x, -depth, y + z) for x, y, depth in rounded_rectangle(w, h, depth0, min(w, h) * 0.38, 10)]
                 for w, h, depth0 in rim]
        parts.append(ring_surface('充电器_实体接口环及插槽', rings, [nickel], closed_rows=True))
        parts.append(rounded_box('充电器_端口暗底', (0, -0.030, z), (0.0078, 0.0009, 0.0025), 0.00035, dark))
        parts.append(rounded_box('充电器_端口舌片', (0, -0.0314, z), (0.0041, 0.0020, 0.00075), 0.00028, identifier))
    return parts


def step_stool():
    wood, _ = white_oak_material('踏凳_浅油饰白橡', 'WoodUV')
    end_grain = oak_end_grain()
    end_grain.name = '踏凳_浅油白橡横截面'
    metal = room_material('踏凳_苔灰粉末涂层铝', (.119, .154, .113), .50)
    grip = room_material('踏凳_深苔灰防滑胶', (.067, .081, .061), .77)
    outside = ((.317, .224, .264, .034), (.328, .235, .2655, .039), (.344, .252, .271, .047),
               (.350, .259, .278, .050), (.351, .260, .286, .051), (.348, .257, .2915, .0495),
               (.3435, .2526, .2955, .047),
               (.341, .250, STEP_STEP_HEIGHT, .046))
    opening = ((.106, .040, STEP_STEP_HEIGHT, .0185), (.1048, .0388, .2958, .018),
               (.102, .036, .2948, .0165),
               (.098, .032, .2920, .0145), (.096, .030, .2875, .0135),
               (.096, .030, .2725, .0135), (.101, .035, .266, .016), (.108, .042, .264, .0195))
    rings = [list(rounded_rectangle(*s, 18)) for s in outside]
    rings.extend([(x, y + STEP_HANDLE_Y, z) for x, y, z in rounded_rectangle(*s, 18)] for s in opening)
    top = ring_surface(STEP_TOP, rings, [wood, end_grain], closed_rows=True)
    # 把三条止滑浅槽铣进木面，面纹沿整块踏面贯通。
    for y in STEP_GROOVE_ROWS:
        cutter = rounded_box('止滑浅槽刀体', (0, y, .2973), (.225, .0036, .0050), .00155, wood)
        bore(top, cutter)
    uv = top.data.uv_layers.active
    uv.name = 'WoodUV'
    for face in top.data.polygons:
        n = face.normal
        face.use_smooth = abs(n.z) < .999
        end = abs(n.x) > .78
        face.material_index = int(end)
        across = 1 if abs(n.z) > .50 else 2
        for index in face.loop_indices:
            point = top.data.vertices[top.data.loops[index].vertex_index].co
            if end:
                uv.data[index].uv = (.47 + point.y / END_TILE, .61 + (point.z - .28) / END_TILE)
            else:
                uv.data[index].uv = (.47 + point[across] / .57, .61 + point.x / 1.25)
    parts = [top]
    # 两个侧架从外张脚端弯过踏面底部，横枨藏在木面投影内。
    controls = ((-.143, .006), (-.143, .087), (-.099, .269), (-.069, .271),
                (-.027, .274), (.027, .274), (.069, .271),
                (.099, .269), (.143, .087), (.143, .006))
    guide = [Vector((0, y, z)) for y, z in controls]
    path = [point for start in (0, 3, 6) for point in interpolate_bezier(*guide[start:start + 4], 23)[:-1]]
    path.append(guide[-1])
    around = [tau * i / 32 for i in range(32)]
    for side in (-1, 1):
        axis = Vector((side, 0, 0))
        profiles = []
        for index, point in enumerate(path):
            tangent = (path[min(index + 1, len(path) - 1)] - path[max(0, index - 1)]).normalized()
            across = tangent.cross(axis)
            center = point + (.140 - .015 * point.z / STEP_STEP_HEIGHT) * axis
            profiles.append([center + .014 * copysign(abs(cos(a))**.64, cos(a)) * axis
                             + .010 * copysign(abs(sin(a))**.64, sin(a)) * across for a in around])
        parts.append(ring_surface(STEP_FRAME, profiles, [metal], caps=(True, True)))
        for y in (-.143, .143):
            parts.append(rounded_box(STEP_FOOT, (side * .140, y, .004), (.031, .028, .008), .003, grip))
    for y in (-.081, .081):
        parts.append(rod('踏凳_木面下的横向系梁', (-.132, y, .252), (.132, y, .252), .008, metal))
    return parts


def lint_roller():
    shell = room_material('粘毛器_枯蓝色塑柄', (0.107, 0.252, 0.288), 0.52)
    sticky = room_material('粘毛器_暖白粘纸卷', (0.73, 0.71, 0.63), 0.56)
    seam = room_material('粘毛器_卷纸薄撕线', (0.46, 0.43, 0.35), 0.62)
    hub = room_material('粘毛器_深青色旋转轴套', (0.075, 0.128, 0.129), 0.61)
    parts = [rod('粘毛器_可更换粘纸卷', (-0.055, 0.039, 0.0265), (0.055, 0.039, 0.0265), 0.0265, sticky),
             rod('粘毛器_纸芯中轴', (-0.060, 0.039, 0.0265), (0.060, 0.039, 0.0265), 0.011, hub),
             tube('粘毛器_偏置承托杆', [(0, -0.032, 0.014), (0.027, -0.013, 0.021),
                  (0.056, 0.002, 0.0265), (0.062, 0.025, 0.0265), (0.060, 0.039, 0.0265)], 0.0049, hub, 16),
             rounded_box('粘毛器_注塑握把', (0, -0.070, 0.014), (0.028, 0.087, 0.027), 0.011, shell)]
    for phase in (0.25, 0.83, 1.41):
        line = [(-0.045 + 0.09 * i / 28, 0.039 + 0.0265 * cos(phase + 0.90 * i / 28),
                 0.0265 + 0.0265 * sin(phase + 0.90 * i / 28)) for i in range(29)]
        parts.append(tube('粘毛器_斜向易撕纸接缝', line, 0.00022, seam, 8))
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'home-essentials/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'storage-and-care/house.blend')
    parser.add_argument('--build-only', action='store_true')
    candidates = parser.add_mutually_exclusive_group()
    candidates.add_argument("--linen-bin-candidate", type=Path)
    candidates.add_argument("--meter-candidate", type=Path)
    candidates.add_argument("--step-candidate", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    for asset, build, target in ((METER, humidity_meter, args.meter_candidate), (BIN, linen_bin, args.linen_bin_candidate),
                                 (STEP, step_stool, args.step_candidate)):
        if target is None:
            continue
        folder = target.resolve()
        if folder.name != asset or folder.is_relative_to(LIBRARY):
            parser.error(f"请指定正式库外的 {asset} 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(asset, build(), (0, 0, 0)), folder)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    cabinet = scene.objects['A117']
    shelves = cabinet.instance_collection.all_objects
    floor = scene.objects[BEDROOM_FLOOR]
    floor_top = max((floor.matrix_world @ Vector(corner)).z for corner in floor.bound_box)
    nightstand = scene.objects['A112']
    bedside_top = max(top_of(nightstand, obj) for obj in nightstand.instance_collection.all_objects if obj.type == 'MESH')
    positions = (
        (KIT, first_aid_case, (5.02, 2.87, top_of(cabinet, shelves['家政柜_开放分隔层板'])), pi,
         'utility-first-aid-case', (5.10, 3.60, 0.96), (5.02, 2.87, 0.60), 58),
        (BIN, linen_bin, (5.02, 2.87, top_of(cabinet, shelves['家政柜_底板'])), pi,
         'utility-linen-bin', (5.22, 3.63, 0.69), (5.02, 2.88, 0.25), 55),
        (METER, humidity_meter, (0.43, 0.56, bedside_top), pi / 2,
         'bedroom-humidity-meter', (0.99, 0.68, 0.81), (0.43, 0.56, 0.54), 76),
        (CHARGER, usb_charger, (9.51, 3.27, scene.objects['A152'].location.z), -pi / 2,
         'entry-usb-charger', (9.19, 3.30, 0.97), (9.51, 3.27, 0.81), 78),
        (STEP, step_stool, (3.40, 2.42, floor_top), -0.15,
         'bedroom-step-stool', (2.62, 3.01, 0.92), (3.40, 2.42, 0.16), 49),
        (ROLLER, lint_roller, (4.38, 2.813, top_of(cabinet, shelves['家政柜_连续折叠台面'])), 0.22,
         'utility-lint-roller', (4.76, 3.18, 1.36), (4.38, 2.82, 0.96), 54),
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
