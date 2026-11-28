"""制作卫浴称重、厨房磨刀和玄关收伞的首款资产。"""

import argparse
from math import pi, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bedroom import STAGES
from build_s003_cooking_station import satin_steel
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_home_essentials import top_of
from build_s003_kitchen_props import rod
from build_s003_kitchen_storage import print_mark
from build_s003_lived_in import ring_surface
from build_s003_living import RENDERS, cylinder, place_new, room_material


SCALE, SHARPENER, UMBRELLA_STAND = 'A247', 'A248', 'A249'


def bathroom_scale():
    glass = room_material('体重秤_雾青钢化玻璃和背涂', (0.205, 0.292, 0.272), 0.24)
    shader = glass.node_tree.nodes['Principled BSDF']
    shader.inputs['Coat Weight'].default_value = 0.43
    shader.inputs['Coat Roughness'].default_value = 0.18
    case = room_material('体重秤_注塑下壳', (0.14, 0.165, 0.150), 0.53)
    rubber = room_material('体重秤_炭灰防滑胶', (0.044, 0.055, 0.050), 0.78)
    display = room_material('体重秤_液晶窗口', (0.047, 0.081, 0.065), 0.27)
    ink = room_material('体重秤_灰白分度与字符', (0.63, 0.68, 0.57), 0.61)
    parts = [
        rounded_box('体重秤_磨边承重玻璃板', (0, 0, 0.0240), (0.295, 0.285, 0.006), 0.0027, glass),
        rounded_box('体重秤_传感器承托下壳', (0, 0, 0.015), (0.282, 0.270, 0.012), 0.0055, case),
        rounded_box('体重秤_黑底圆角液晶窗', (0, 0.094, 0.0272), (0.081, 0.036, 0.0007), 0.00032, display),
        print_mark('体重秤_液晶读数', '0.0', (-0.006, 0.093, 0.02758), 0.020, ink),
        print_mark('体重秤_质量单位', 'kg', (0.023, 0.090, 0.02758), 0.008, ink),
        rounded_box('体重秤_独立电池仓盖', (0, -0.018, 0.0078), (0.075, 0.052, 0.0032), 0.0015, case),
        rounded_box('体重秤_电池盖防滑推扣', (0, -0.038, 0.0055), (0.019, 0.0053, 0.0017), 0.0008, rubber),
    ]
    for x in (-0.106, 0.106):
        for y in (-0.101, 0.101):
            parts.extend((
                cylinder('体重秤_独立浮动荷重脚座', (x, y, 0.0082), 0.022, 0.0084, case, vertices=56),
                cylinder('体重秤_接地橡胶圆脚', (x, y, 0.003), 0.0175, 0.006, rubber, vertices=56),
            ))
        for y in (-0.057, -0.051, 0.044, 0.050):
            parts.append(rounded_box('体重秤_脚位细印线', (x * 0.77, y, 0.0271),
                                     (0.031, 0.00085, 0.00025), 0.00010, ink))
    return parts


def knife_sharpener():
    body = room_material('磨刀器_苔灰模压壳', (0.107, 0.184, 0.147), 0.51)
    grip = room_material('磨刀器_细砂握把包胶', (0.052, 0.090, 0.071), 0.72)
    steel = satin_steel(SHARPENER)
    ceramic = room_material('磨刀器_精磨氧化铝', (0.69, 0.64, 0.532), 0.42)
    ink = room_material('磨刀器_暖灰丝印', (0.70, 0.67, 0.55), 0.63)
    deck = rounded_box('磨刀器_双槽冲压不锈钢饰板', (0.048, 0, 0.041),
                       (0.092, 0.050, 0.013), 0.004, steel)
    carrier = rounded_box('磨刀器_刀槽树脂承托体', (0.044, 0, 0.021),
                          (0.104, 0.052, 0.040), 0.009, body)
    parts = [deck, carrier, rounded_box('磨刀器_底座防滑垫', (0, 0, 0.0027),
                                        (0.199, 0.060, 0.0054), 0.0025, grip)]
    arch = ((-0.091, 0.0145, 0.028, 0.019), (-0.086, 0.036, 0.032, 0.024),
            (-0.078, 0.050, 0.036, 0.024), (-0.062, 0.054, 0.037, 0.020),
            (-0.030, 0.054, 0.038, 0.020), (-0.018, 0.048, 0.037, 0.023),
            (-0.008, 0.031, 0.030, 0.024))
    rings = [[(x, y, z + dz) for y, dz, _ in rounded_rectangle(w, h, 0, min(w, h) * 0.43, 10)]
             for x, z, w, h in arch]
    parts.append(ring_surface('磨刀器_抬高防夹手握桥', rings, [body], caps=(True, True)))
    parts.append(rounded_box('磨刀器_独立防滑指腹片', (-0.047, 0, 0.062),
                             (0.042, 0.031, 0.006), 0.0027, grip))
    for x, mark, abrasive in ((0.025, 'I', steel), (0.066, 'II', ceramic)):
        cutter = rounded_box('磨槽切体', (x, 0, 0.042), (0.0175, 0.059, 0.035), 0.0035, body)
        for part in (deck, carrier):
            bpy.context.view_layer.objects.active = part
            modifier = part.modifiers.new('真实开放磨槽', 'BOOLEAN')
            modifier.operation, modifier.object = 'DIFFERENCE', cutter
            bpy.ops.object.modifier_apply(modifier=modifier.name)
        bpy.data.objects.remove(cutter, do_unlink=True)
        parts.extend((
            rod('磨刀器_交错磨削芯', (x - 0.006, -0.0055, 0.037), (x + 0.002, -0.0055, 0.025), 0.0024, abrasive),
            rod('磨刀器_交错磨削芯', (x + 0.006, 0.0055, 0.037), (x - 0.002, 0.0055, 0.025), 0.0024, abrasive),
            print_mark('磨刀器_粗细工位标识', mark, (x + 0.013, -0.0175, 0.0476), 0.0074, ink),
        ))
    return parts


def umbrella_stand():
    metal = room_material('伞架_焦茶色粉末涂层钢', (0.165, 0.107, 0.077), 0.48, 0.11)
    stone = room_material('伞架_盐釉接水陶盘', (0.260, 0.205, 0.145), 0.37)
    rubber = room_material('伞架_防滑软脚', (0.065, 0.060, 0.049), 0.74)
    top = ((0.252, 0.189, 0.464, 0.044), (0.252, 0.189, 0.477, 0.044),
           (0.247, 0.184, 0.481, 0.042), (0.238, 0.175, 0.481, 0.038),
           (0.235, 0.172, 0.478, 0.036), (0.235, 0.172, 0.464, 0.036))
    base = ((0.200, 0.140, 0.006, 0.022), (0.218, 0.158, 0.011, 0.024),
            (0.235, 0.175, 0.021, 0.030), (0.239, 0.179, 0.044, 0.031),
            (0.236, 0.176, 0.049, 0.029), (0.218, 0.158, 0.049, 0.025),
            (0.213, 0.153, 0.044, 0.024), (0.204, 0.144, 0.023, 0.020),
            (0.192, 0.132, 0.019, 0.017))
    lower_frame = ((0.248, 0.185, 0.004, 0.035), (0.250, 0.190, 0.010, 0.036),
                   (0.250, 0.190, 0.034, 0.036), (0.242, 0.181, 0.034, 0.032),
                   (0.242, 0.181, 0.010, 0.032), (0.197, 0.137, 0.006, 0.021),
                   (0.197, 0.137, 0.004, 0.021))
    parts = [
        ring_surface('伞架_有厚度的卷口防刮框', [list(rounded_rectangle(*p, 18)) for p in top],
                     [metal], closed_rows=True),
        ring_surface('伞架_焊接下圈与托盘承托边', [list(rounded_rectangle(*p, 18)) for p in lower_frame],
                     [metal], closed_rows=True),
        ring_surface('伞架_独立连续接水陶盘', [list(rounded_rectangle(*p, 18)) for p in base],
                     [stone], caps=(True, True)),
    ]
    # 焊点分布在圆角框的直边上，四角留出清理空间。
    for side in (-1, 1):
        for x in (-0.075, -0.045, -0.015, 0.015, 0.045, 0.075):
            parts.append(rod('伞架_前后通风立杆', (x, side * 0.0925, 0.028),
                             (x * 1.07, side * 0.091, 0.472), 0.0030, metal))
        for y in (-0.047, -0.016, 0.016, 0.047):
            parts.append(rod('伞架_两侧通风立杆', (side * 0.123, y, 0.028),
                             (side * 0.122, y * 1.07, 0.472), 0.0030, metal))
        for y in (-0.046, 0.046):
            parts.append(cylinder('伞架_底圈下止滑脚', (side * 0.109, y, 0.003),
                                  0.010, 0.006, rubber, vertices=36))
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'household-climate/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'small-daily-fixtures/house.blend')
    parser.add_argument('--build-only', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    cabinet = scene.objects['A186']
    counter_top = max(top_of(cabinet, part) for part in cabinet.instance_collection.all_objects if part.type == 'MESH')
    bath_floor = max((obj.matrix_world @ Vector(corner)).z
                     for obj in scene.objects if obj.name.startswith('卫浴_砂岩地砖')
                     for corner in obj.bound_box)
    positions = (
        (SCALE, bathroom_scale, (4.86, 2.165, bath_floor), pi / 2,
         'bathroom-personal-scale', (5.50, 1.67, 0.80), (4.85, 2.17, 0.035), 46),
        (SHARPENER, knife_sharpener, (9.58, 9.226, counter_top), 0.04,
         'kitchen-knife-sharpener', (9.05, 9.02, 1.29), (9.58, 9.226, 0.967), 58),
        (UMBRELLA_STAND, umbrella_stand, (9.515, 0.428, 0), 0,
         'entry-umbrella-stand', (8.59, 1.10, 0.93), (9.50, 0.43, 0.27), 47),
    )
    for asset, build, center, rotation, camera, eye, aim, lens in positions:
        place_new(asset, build(), center, rotation)
        scene_camera(scene, camera, eye, aim, lens)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    if not args.build_only:
        for _, _, _, _, name, _, _, _ in positions:
            scene.camera = scene.objects[name]
            scene.render.filepath = str(RENDERS / f'{name}.png')
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
