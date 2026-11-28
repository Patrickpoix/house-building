"""补齐浴室梳洗、简便备餐和室内循环送风的常用首款。"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bedroom import BEDROOM_FLOOR, STAGES
from build_s003_cooking_station import satin_steel
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_home_essentials import top_of
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import lathe, rod
from build_s003_lived_in import ring_surface
from build_s003_living import RENDERS, cylinder, mesh_object, place_new, room_material


SHAMPOO, COMB, CLIPPER, PEELER, OPENER, FAN = ('A237', 'A238', 'A239', 'A240', 'A241', 'A242')


def shampoo_bottle():
    body = room_material('洗发瓶_茶褐半透吹塑瓶身', (0.238, 0.109, 0.047), 0.37)
    body.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 0.14
    cap = room_material('洗发瓶_炭绿翻盖', (0.061, 0.098, 0.081), 0.50)
    paper = room_material('洗发瓶_米白耐水标签', (0.69, 0.65, 0.52), 0.62)
    ink = room_material('洗发瓶_深绿丝网印墨', (0.079, 0.145, 0.106), 0.65)
    profile = ((0.063, 0.043, 0.000, 0.015), (0.073, 0.047, 0.004, 0.018),
               (0.077, 0.050, 0.012, 0.017), (0.077, 0.050, 0.129, 0.017),
               (0.070, 0.046, 0.147, 0.016), (0.043, 0.037, 0.157, 0.015),
               (0.032, 0.032, 0.168, 0.014), (0.031, 0.031, 0.177, 0.014),
               (0.025, 0.025, 0.177, 0.011), (0.025, 0.025, 0.162, 0.011),
               (0.071, 0.044, 0.126, 0.015), (0.071, 0.044, 0.017, 0.015),
               (0.064, 0.041, 0.006, 0.014))
    parts = [ring_surface('洗发瓶_有内壁和螺口的连续瓶体', [list(rounded_rectangle(*p, 20)) for p in profile],
                          [body], caps=(True, True)),
             cylinder('洗发瓶_独立盖座', (0, 0, 0.176), 0.0188, 0.015, cap, vertices=80),
             cylinder('洗发瓶_单手翻起的盖顶', (0, 0, 0.187), 0.0190, 0.0070, cap, vertices=80),
             rod('洗发瓶_盖后活铰', (-0.010, 0.0170, 0.183), (0.010, 0.0170, 0.183), 0.0025, cap),
             rounded_box('洗发瓶_拇指掀起边', (0, -0.0185, 0.185), (0.017, 0.006, 0.0046), 0.002, cap),
             rounded_box('洗发瓶_高纸纹防水标签', (0, -0.0250, 0.074), (0.037, 0.0008, 0.060), 0.00035, paper)]
    for i, width in enumerate((0.022, 0.013, 0.018)):
        parts.append(rounded_box('洗发瓶_标签印刷横线', (0, -0.0255, 0.080 - i * 0.005),
                                 (width, 0.00024, 0.0014), 0.00010, ink))
    return parts


def comb():
    acetate = room_material('随身梳_蜂蜜色低透醋酸纤维', (0.26, 0.115, 0.048), 0.38)
    acetate.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 0.20
    spine_sections = ((-0.0855, 0.011, 0.0033, 0.0025), (-0.083, 0.011, 0.009, 0.0060),
                      (-0.078, 0.011, 0.012, 0.0070), (0.047, 0.011, 0.012, 0.0070),
                      (0.057, 0.009, 0.016, 0.0070), (0.072, 0.006, 0.021, 0.0070),
                      (0.082, 0.006, 0.018, 0.0068), (0.0855, 0.006, 0.0055, 0.0040))
    spine = [[(x, y + center, z + 0.0035) for y, z, x in rounded_rectangle(w, h, length, h * 0.43, 7)]
             for length, center, w, h in spine_sections]
    parts = [ring_surface('随身梳_连续梳背与加宽指托', spine, [acetate], caps=(True, True))]
    for index in range(29):
        x = -0.079 + index * 0.0048
        center = abs((x + 0.0115) / 0.0675)
        length = 0.0275 - 0.004 * center ** 4
        sections = ((0.0037, 0.0054, 0.008), (0.0034, 0.0047, 0.001),
                    (0.0027, 0.0031, -length / 2), (0.0019, 0.0024, -length + 0.0014),
                    (0.0011, 0.0016, -length))
        rings = [[(x + dx, y, dz + 0.0035) for dx, dz, y in rounded_rectangle(w, h, depth, min(w, h) * 0.43, 5)]
                 for w, h, depth in sections]
        parts.append(ring_surface('随身梳_抛光渐细梳齿', rings, [acetate], caps=(True, True)))
    return parts


def nail_clipper():
    metal = satin_steel(CLIPPER)
    seam = room_material('指甲剪_暗钢轴套', (0.12, 0.132, 0.12), 0.57, 0.70)
    spring = ((-0.026, 0.0009, 0.006), (-0.018, 0.0012, 0.0076),
                (0.005, 0.0020, 0.0082), (0.018, 0.0057, 0.0088), (0.025, 0.0076, 0.009))
    parts = []
    for upper in (False, True):
        rings = []
        for index, (y, z, width) in enumerate(spring):
            height = (0.003, 0.0042, 0.0095, 0.0108, 0.0112)[index] if upper else z
            outline = list(rounded_rectangle(width * 2, 0.0018, y, 0.0008, 8))
            rings.append([(x, y, height + depth) for x, depth, y in reversed(outline)])
        parts.append(ring_surface('指甲剪_上簧片弧刃' if upper else '指甲剪_下簧片弧刃', rings, [metal], caps=(True, True)))
    parts.extend((cylinder('指甲剪_前轴', (0, 0.019, 0.0085), 0.00275, 0.0138, seam, vertices=48),
                  rounded_box('指甲剪_翻转压柄', (0, -0.006, 0.0142), (0.014, 0.047, 0.0035), 0.0016, metal),
                  rod('指甲剪_后端固定销', (-0.006, -0.023, 0.002), (0.006, -0.023, 0.002), 0.0015, seam)))
    for i in range(7):
        parts.append(rounded_box('指甲剪_指腹防滑压纹', (0, -0.019 + 0.0021 * i, 0.0160),
                                 (0.0086, 0.00065, 0.00065), 0.00030, seam))
    return parts


def peeler():
    metal = satin_steel(PEELER)
    green = room_material('削皮器_灰绿色包胶手柄', (0.088, 0.19, 0.144), 0.54)
    alloy = room_material('削皮器_刃口镜面钢', (0.49, 0.51, 0.47), 0.22, 0.91)
    parts = [rounded_box('削皮器_防滑椭圆手柄', (0, -0.036, 0.010), (0.024, 0.096, 0.020), 0.009, green)]
    for side in (-1, 1):
        points = [(0, 0.001, 0.013), (side * 0.012, 0.016, 0.014), (side * 0.022, 0.031, 0.014),
                  (side * 0.025, 0.049, 0.016), (side * 0.022, 0.053, 0.016)]
        parts.append(tube('削皮器_Y形金属叉臂', points, 0.0031, metal, 16))
    pivot_y, pivot_z = 0.051, 0.016
    for side in (-1, 1):
        parts.append(rod('削皮器_切刃端部独立枢轴销', (side * 0.020, pivot_y, pivot_z),
                         (side * 0.024, pivot_y, pivot_z), 0.0017, metal))
        parts.append(rounded_box('削皮器_长形切刃与贯通出皮口', (0, pivot_y + side * 0.0043, pivot_z),
                                 (0.042, 0.0032, 0.0010), 0.00044, alloy))
        parts.append(rounded_box('削皮器_枢轴端桥', (side * 0.0202, pivot_y, pivot_z),
                                 (0.0032, 0.012, 0.0016), 0.00070, metal))
    return parts


def can_opener():
    steel = satin_steel(OPENER)
    polymer = room_material('开罐器_砂岩绿包胶', (0.13, 0.246, 0.18), 0.51)
    knob = room_material('开罐器_青黑旋钮', (0.055, 0.082, 0.067), 0.58)
    parts = []
    for side in (-1, 1):
        lever = rounded_box('开罐器_长臂钢芯', (side * 0.011, -0.024, 0.011), (0.015, 0.124, 0.008), 0.0037, steel)
        lever.rotation_euler.z = side * -0.15
        grip = rounded_box('开罐器_两条防滑握套', (side * 0.018, -0.051, 0.011), (0.021, 0.088, 0.022), 0.010, polymer)
        grip.rotation_euler.z = side * -0.15
        shoulder = rounded_box('开罐器_钢臂接轴肩', (side * 0.011, 0.033, 0.011), (0.027, 0.022, 0.006), 0.0028, steel)
        parts.extend((lever, grip, shoulder))
    parts.extend((cylinder('开罐器_合臂轴承', (0, 0.033, 0.013), 0.0085, 0.014, steel, vertices=64),
                  cylinder('开罐器_倾斜切割轮', (0.013, 0.050, 0.009), 0.0082, 0.0030, steel, vertices=64),
                  cylinder('开罐器_带齿牵引轮', (-0.001, 0.050, 0.005), 0.0078, 0.005, steel, vertices=64),
                  rod('开罐器_旋钮通轴', (-0.006, 0.046, 0.014), (-0.006, 0.046, 0.030), 0.0037, steel),
                  rounded_box('开罐器_大圆角双翼旋钮', (-0.006, 0.046, 0.030), (0.036, 0.013, 0.011), 0.0052, knob)))
    for i in range(24):
        a = tau * i / 24
        tooth = rounded_box('开罐器_牵引轮防滑齿', (-0.001 + 0.0078 * cos(a), 0.050 + 0.0078 * sin(a), 0.005),
                            (0.0016, 0.0011, 0.0044), 0.00046, steel)
        tooth.rotation_euler.z = a
        parts.append(tooth)
    return parts


def pedestal_fan():
    ceramic = room_material('落地扇_骨白哑光ABS', (0.62, 0.626, 0.552), 0.47)
    powder = room_material('落地扇_灰绿粉末钢护网', (0.132, 0.204, 0.168), 0.49, 0.40)
    blade = room_material('落地扇_烟青色半透扇叶', (0.20, 0.32, 0.27), 0.43)
    blade.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 0.17
    rubber = room_material('落地扇_异材热缩止滑脚', (0.044, 0.060, 0.050), 0.72)
    head_z = 1.029
    base_curve = ((0.131, 0.004), (0.162, 0.004), (0.175, 0.009), (0.179, 0.016),
                  (0.177, 0.023), (0.154, 0.033), (0.100, 0.039), (0.042, 0.041), (0.023, 0.046))
    parts = [lathe('落地扇_加重压圆底盘', ceramic, base_curve, 0.004, 0.046),
             cylinder('落地扇_固定外立管', (0, 0, 0.32), 0.0220, 0.570, ceramic, vertices=80),
             cylinder('落地扇_高度锁定套圈', (0, 0, 0.607), 0.0250, 0.037, powder, vertices=64),
             cylinder('落地扇_内伸缩管', (0, 0, 0.771), 0.0165, 0.323, powder, vertices=72),
             rounded_box('落地扇_弧侧仰俯支座', (0, 0.009, 0.937), (0.057, 0.068, 0.087), 0.019, ceramic),
             rod('落地扇_俯仰两侧锁轴', (-0.033, 0.012, 0.950), (0.033, 0.012, 0.950), 0.0120, powder),
             rod('落地扇_收腰回转电机舱', (0, 0.011, head_z), (0, 0.101, head_z), 0.062, ceramic),
             rod('落地扇_罩外环形中心盖', (0, -0.086, head_z), (0, -0.079, head_z), 0.034, ceramic),
             rod('落地扇_扇叶内中轴', (0, -0.046, head_z), (0, 0.018, head_z), 0.025, powder)]
    rim = [(0.2040, -0.025), (0.208, -0.021), (0.208, 0.021), (0.2040, 0.025),
           (0.2030, 0.021), (0.2030, -0.021)]
    parts.append(ring_surface('落地扇_闭合防护外周压圈',
                             [[(r * cos(tau * i / 144), y, head_z + r * sin(tau * i / 144))
                               for i in range(143, -1, -1)] for r, y in rim], [powder], closed_rows=True))
    for angle in (pi / 4, 3 * pi / 4, 5 * pi / 4, 7 * pi / 4):
        parts.append(cylinder('落地扇_盘下防滑脚', (0.138 * cos(angle), 0.138 * sin(angle), 0.0025),
                              0.015, 0.005, rubber, vertices=40))
    for sign in (-1, 1):
        for radius in (0.050, 0.082, 0.116, 0.154, 0.185, 0.205):
            y = sign * (0.083 - 0.059 * (radius / 0.205) ** 2)
            path = [(radius * cos(tau * i / 128), y, head_z + radius * sin(tau * i / 128)) for i in range(129)]
            parts.append(tube('落地扇_同心钢丝护环', path, 0.0015 if radius < 0.205 else 0.0030, powder, 10))
        for index in range(58):
            angle = tau * index / 58
            points = []
            for i in range(19):
                r = 0.033 + 0.172 * i / 18
                a = angle + 0.26 * (1 - i / 18)
                y = sign * (0.083 - 0.059 * (r / 0.205) ** 2)
                points.append((r * cos(a), y, head_z + r * sin(a)))
            parts.append(tube('落地扇_旋纹栅丝', points, 0.0010, powder, 8))
    for z in (head_z - 0.205, head_z + 0.205):
        parts.append(rounded_box('落地扇_前后网罩防脱锁扣', (0, 0, z), (0.018, 0.056, 0.013), 0.004, ceramic))
    for index in range(5):
        vertices, faces = [], []
        for row in range(21):
            t = row / 20
            radius = 0.022 + 0.160 * t
            for col in range(13):
                u = col / 12 - 0.5
                a = tau * index / 5 + t * 0.75 + u * (0.12 + 0.52 * sin(pi * t) ** 0.67)
                y = -0.013 - 0.022 * u * sin(pi * t) - 0.004 * cos(pi * u) * sin(pi * t)
                vertices.append((radius * cos(a), y, head_z + radius * sin(a)))
                if row and col:
                    j = row * 13 + col
                    faces.append((j - 14, j - 13, j, j - 1))
        panel = mesh_object('落地扇_有厚度的压弯导流扇叶', vertices, faces, [blade])
        uv = panel.data.uv_layers.new(name='扇叶UV')
        for face in panel.data.polygons:
            face.use_smooth = True
            for loop in face.loop_indices:
                row, col = divmod(panel.data.loops[loop].vertex_index, 13)
                uv.data[loop].uv = (col / 12, row / 20)
        panel.modifiers.new('注塑叶片厚度', 'SOLIDIFY').thickness = 0.0021
        parts.append(panel)
    for i in range(4):
        parts.append(rounded_box('落地扇_低位独立档位键', ((i - 1.5) * 0.023, -0.109, 0.035),
                                 (0.016, 0.023, 0.006), 0.0028, powder))
    cord = [(0.012, 0.154, 0.012), (0.019, 0.179, 0.005), (0.019, 0.193, 0.0028)]
    for i in range(181):
        t = i / 180
        a = pi - 4 * tau * t
        radius = 0.055 - 0.030 * t
        cord.append((0.075 + radius * cos(a), 0.192 + radius * sin(a), 0.0028))
    cord.extend(((0.069, 0.192, 0.0032), (0.064, 0.201, 0.0062)))
    parts.append(tube('落地扇_收于底座背面的电源线', cord, 0.0026, rubber, 12))
    parts.append(rounded_box('落地扇_两脚插头包胶外壳', (0.064, 0.207, 0.007), (0.027, 0.020, 0.014), 0.005, rubber))
    prongs = room_material('落地扇_镀镍插片', (0.46, 0.48, 0.42), 0.35, 0.84)
    for x in (-0.0062, 0.0062):
        parts.append(rounded_box('落地扇_插头金属片', (0.064 + x, 0.209, 0.019),
                                 (0.0018, 0.0058, 0.012), 0.00055, prongs))
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'preparation-and-maintenance/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'grooming-and-ventilation/house.blend')
    parser.add_argument('--build-only', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    shelf = scene.objects['A215']
    tray_z = top_of(shelf, shelf.instance_collection.all_objects['淋浴架_排水托条'])
    basin_z = scene.objects['A156'].location.z
    cabinet = scene.objects['A186']
    counter_top = max(top_of(cabinet, part) for part in cabinet.instance_collection.all_objects if part.type == 'MESH')
    floor = scene.objects[BEDROOM_FLOOR]
    floor_top = max((floor.matrix_world @ Vector(corner)).z for corner in floor.bound_box)
    positions = (
        (SHAMPOO, shampoo_bottle, (4.53, 0.30, tray_z), pi,
         'bathroom-shampoo-bottle', (4.86, 0.94, 1.38), (4.58, 0.29, 1.13), 55),
        (COMB, comb, (4.34, 2.18, basin_z), -0.16,
         'bathroom-comb', (4.61, 2.05, 1.21), (4.34, 2.18, basin_z), 64),
        (CLIPPER, nail_clipper, (4.51, 1.558, basin_z), -0.36,
         'bathroom-nail-clipper', (4.76, 1.64, 1.10), (4.51, 1.558, basin_z + 0.005), 88),
        (PEELER, peeler, (9.19, 8.69, counter_top), 0.14,
         'kitchen-vegetable-peeler', (8.76, 8.64, 1.28), (9.19, 8.69, counter_top), 72),
        (OPENER, can_opener, (9.28, 9.12, counter_top), 0.58,
         'kitchen-manual-can-opener', (8.93, 9.09, 1.28), (9.28, 9.12, counter_top), 70),
        (FAN, pedestal_fan, (2.84, 3.36, floor_top), 0.20,
         'bedroom-pedestal-fan', (2.27, 2.01, 1.26), (2.84, 3.36, 0.63), 29),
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
