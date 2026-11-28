"""制作家用急救收纳、衣物护理、温湿度与便携供电资产。"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bedroom import BEDROOM_FLOOR, STAGES
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_home_essentials import top_of
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import rod
from build_s003_kitchen_storage import print_mark
from build_s003_lived_in import ring_surface
from build_s003_living import RENDERS, cylinder, place_new, room_material, textile


KIT, BIN, METER, CHARGER, STEP, ROLLER = ('A226', 'A227', 'A228', 'A229', 'A230', 'A231')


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


def linen_bin():
    fabric = textile('衣物箱_麦饼色亚麻面布', (0.37, 0.279, 0.161))
    tape = textile('衣物箱_胡桃棕顶沿织带', (0.246, 0.159, 0.092))
    lining = textile('衣物箱_浅砂棉质内衬', (0.55, 0.47, 0.34))
    profile = ((0.339, 0.286, 0.000, 0.021), (0.350, 0.300, 0.009, 0.026),
               (0.353, 0.303, 0.100, 0.026), (0.350, 0.305, 0.211, 0.025),
               (0.346, 0.300, 0.219, 0.023), (0.336, 0.290, 0.219, 0.019),
               (0.331, 0.283, 0.204, 0.017), (0.332, 0.281, 0.019, 0.014))
    rings = [list(rounded_rectangle(*row, 16)) for row in profile]
    for row in rings[1:4]:
        for i, (x, y, z) in enumerate(row):
            row[i] = (x * (1 + 0.004 * sin(x * 225 + z * 12)), y * (1 + 0.008 * cos(x * 39 + z * 7)), z)
    body = ring_surface('衣物箱_裁片软包壳与浅色内衬', rings, [fabric, tape, lining], caps=(True, True))
    for face in body.data.polygons:
        row = face.index // 64
        face.material_index = 2 if row >= 5 else 1 if row == 4 else 0
    lid = rounded_box('衣物箱_独立包棉上盖', (0, 0, 0.226), (0.363, 0.318, 0.023), 0.010, fabric)
    band = list(rounded_rectangle(0.359, 0.314, 0.216, 0.025, 15))
    parts = [body, lid, tube('衣物箱_上盖周缘车缝滚带', [*band, band[0]], 0.0024, tape, 12)]
    for side in (-1, 1):
        y = side * 0.151
        parts.append(tube('衣物箱_可穿手前后织带把', [(-0.063, y, 0.151), (-0.046, y * 1.05, 0.139),
                          (0, y * 1.13, 0.131), (0.046, y * 1.05, 0.139), (0.063, y, 0.151)], 0.0060, tape, 14))
    return parts


def humidity_meter():
    shell = room_material('温湿度计_雾沙ABS', (0.68, 0.67, 0.58), 0.49)
    mount = room_material('温湿度计_包胶脚和面屏框', (0.072, 0.092, 0.066), 0.53)
    screen = room_material('温湿度计_浅灰绿反射液晶', (0.37, 0.50, 0.39), 0.45)
    ink = room_material('温湿度计_石墨色计量笔画', (0.026, 0.041, 0.028), 0.68)
    parts = [rounded_box('温湿度计_圆角双壳', (0, 0, 0.049), (0.094, 0.024, 0.094), 0.009, shell),
             rounded_box('温湿度计_屏框', (0, -0.0115, 0.051), (0.079, 0.004, 0.067), 0.002, mount),
             rounded_box('温湿度计_独立反射液晶面屏', (0, -0.0137, 0.051), (0.070, 0.002, 0.055), 0.0009, screen),
             rounded_box('温湿度计_后侧电池舱盖', (0, 0.012, 0.030), (0.053, 0.004, 0.037), 0.0019, shell),
             rounded_box('温湿度计_后侧折返支脚', (0, 0.018, 0.0035), (0.060, 0.042, 0.007), 0.003, mount)]
    for name, caption, size, z in (('温度', '22.4 C', 0.016, 0.064), ('湿度', '48 %', 0.017, 0.038)):
        mark = print_mark(f'温湿度计_{name}笔画', caption, (0, -0.01475, z), size, ink)
        mark.rotation_euler.x = pi / 2
        parts.append(mark)
    for x in (-0.024, -0.012, 0, 0.012, 0.024):
        parts.append(rounded_box('温湿度计_背盖热湿交换孔', (x, 0.0121, 0.071), (0.0022, 0.0012, 0.012), 0.0005, mount))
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
    shell = room_material('踏凳_棉白压纹平台', (0.59, 0.61, 0.52), 0.51)
    grip = room_material('踏凳_青灰止滑条', (0.086, 0.153, 0.132), 0.67)
    metal = room_material('踏凳_石墨粉末框架与耳板', (0.058, 0.084, 0.076), 0.45, 0.42)
    pin = room_material('踏凳_镀镍活动轴', (0.45, 0.46, 0.40), 0.39, 0.76)
    top = rounded_box('踏凳_贯通提手的承重面', (0, 0, 0.279), (0.351, 0.260, 0.030), 0.011, shell)
    cutter = rounded_box('踏凳_提手开孔刀体', (0, 0.088, 0.279), (0.072, 0.021, 0.050), 0.009, grip)
    mod = top.modifiers.new('踏凳一体提手孔', 'BOOLEAN')
    mod.operation, mod.object = 'DIFFERENCE', cutter
    bpy.context.view_layer.objects.active = top
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)
    parts = [top]
    for i in range(7):
        y = -0.083 + i * 0.020
        parts.append(rounded_box('踏凳_嵌入式脚踏止滑条', (0, y, 0.2945), (0.302, 0.0080, 0.0027), 0.0013, grip))
    for y in (-0.143, 0.143):
        for x in (-0.141, 0.141):
            parts.append(rod('踏凳_四根外张承重管', (x, y, 0.014), (x * 0.91, y * 0.45, 0.269), 0.0112, metal))
            parts.append(cylinder('踏凳_四只止滑脚套', (x, y, 0.010), 0.015, 0.020, grip, vertices=36))
        parts.append(rod('踏凳_前后侧横向防摆撑杆', (-0.138, y * 0.76, 0.132), (0.138, y * 0.76, 0.132), 0.0070, metal))
        parts.append(rod('踏凳_顶面下折叠主铰轴', (-0.146, y * 0.45, 0.260), (0.146, y * 0.45, 0.260), 0.0054, pin))
    for x in (-0.128, 0.128):
        parts.append(rod('踏凳_低位止开限位撑片', (x, -0.093, 0.160), (x, 0.093, 0.160), 0.005, metal))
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
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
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
