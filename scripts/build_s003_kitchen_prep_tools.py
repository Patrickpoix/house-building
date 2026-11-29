"""制作灌装漏斗、切面刮板及台式计时器，装入厨房检查。"""

import argparse
from math import atan, cos, pi, sin, tan
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_baking_and_serving import ANGLES, align, rounded_outline, turned
from build_s003_bedroom import STAGES
from build_s003_brewing_and_care import countertop_z
from build_s003_cooking_station import satin_steel
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_storage import print_mark
from build_s003_lived_in import ring_surface
from build_s003_living import cylinder, mesh_object, place_new, publish_asset, room_material


FUNNEL, SCRAPER, TIMER = 'A282', 'A283', 'A284'
FUNNEL_HEIGHT = 0.112


def funnel():
    satin = satin_steel(FUNNEL)
    polish = room_material('漏斗_亮面卷口及点焊提耳', (0.62, 0.64, 0.63), 0.24, 0.96)
    profile = [
        (0.0088, 0.0000), (0.0093, 0.0005), (0.0094, 0.0011), (0.0107, 0.0400),
        (0.0116, 0.0450), (0.0142, 0.0490), (0.0520, 0.0990), (0.0573, 0.1075),
        (0.0591, 0.1081), (0.0603, 0.1085), (0.0611, 0.1097), (0.0610, 0.1109),
        (0.0601, 0.1119), (0.0589, FUNNEL_HEIGHT), (0.0578, 0.1114), (0.0571, 0.1098),
        (0.0561, 0.1077), (0.05135, 0.09915), (0.0135, 0.04945), (0.01075, 0.0454),
        (0.00995, 0.0400), (0.00865, 0.0011), (0.0085, 0.0004),
    ]
    body = turned('漏斗_贯通拉深钢壁与回卷口', profile, satin, hollow=True)
    body.data.materials.append(polish)
    for face in body.data.polygons:
        if 8 <= face.index // len(ANGLES) <= 15:
            face.material_index = 1
    # 注液时由嘴外侧的两根浅筋撑出空气回路，管内仍保持完整通径。
    ribs = []
    for side in (-1, 1):
        ribs.append(tube('漏斗_瓶口排气间隔筋', [(side * x, 0, z) for x, z in
                         ((0.00945, 0.006), (0.01045, 0.010), (0.0111, 0.026),
                          (0.01135, 0.036), (0.0108, 0.043))], 0.00085, polish, 16))
    handle_angles = [1.67 * step / 24 for step in range(-24, 25)]
    handle = tube('漏斗_双点焊钢丝挂耳',
                  [(0.055 + 0.033 * cos(a), 0.014 * sin(a), 0.1045 - 0.0065 * cos(a))
                   for a in handle_angles], 0.00205, polish, 24)
    return [body, handle, *ribs]


def scraper():
    brushed = satin_steel(SCRAPER)
    honed = room_material('刮板_精磨刃带', (0.61, 0.63, 0.62), 0.26, 0.98)
    rubber = room_material('刮板_烟绿包胶', (0.115, 0.183, 0.155), 0.59)
    core = room_material('刮板_深绿硬端盖', (0.044, 0.077, 0.059), 0.47)
    ink = room_material('刮板_哑光氧化刻度', (0.040, 0.046, 0.041), 0.74)
    slope = 0.115
    profile = (
        (0.1480, 0.1011, 0.0026, 0.0000, -0.0001),
        (0.1490, 0.1018, 0.0028, 0.0004, 0.0001),
        (0.1490, 0.0974, 0.0030, 0.0010, 0.0021),
        (0.1480, 0.0961, 0.0030, 0.0013, 0.0028),
    )
    steel = ring_surface('刮板_一体钢片与收薄工作边',
                         [[(x, y + shift, level + slope * (y + shift + 0.051))
                           for x, y in rounded_outline(width, depth, radius)]
                          for width, depth, radius, level, shift in profile],
                         [brushed, honed], caps=(True, True))
    for face in steel.data.polygons:
        if len(face.vertices) == 4:
            face.material_index = 1
        for loop in face.loop_indices:
            x, y, _ = steel.data.vertices[steel.data.loops[loop].vertex_index].co
            steel.data.uv_layers.active.data[loop].uv = (0.5 + y / 0.105, 0.5 + x / 0.153)

    grip_sections = (
        (-0.076, 0.0082, 0.0075), (-0.0748, 0.0108, 0.0098), (-0.072, 0.0123, 0.0116),
        (-0.068, 0.0138, 0.0126), (-0.060, 0.0145, 0.0130), (-0.042, 0.0155, 0.0131),
        (0.042, 0.0155, 0.0131), (0.060, 0.0145, 0.0130), (0.068, 0.0138, 0.0126),
        (0.072, 0.0123, 0.0116), (0.0748, 0.0108, 0.0098), (0.076, 0.0082, 0.0075),
    )
    grip = ring_surface('刮板_椭圆包胶握柄和硬端盖',
                        [[(x, 0.0475 + w * cos(a), 0.0131 + h * sin(a)) for a in ANGLES[::4]]
                         for x, w, h in grip_sections], [rubber, core], caps=(True, True))
    for face in grip.data.polygons:
        if len(face.vertices) != 4 or face.index // len(ANGLES[::4]) in {0, 1, 9, 10}:
            face.material_index = 1

    # 每条刻线与钢片共面，起点及节距按真实毫米确定。
    marks = []
    for millimeters in range(0, 131, 5):
        x = (millimeters - 65) / 1000
        major = millimeters % 10 == 0
        length = 0.0055 if major else 0.0028
        marks.append(rounded_box('刮板_5毫米刻线', (x, -0.0385 + length / 2, 0),
                                 (0.00032, length, 0.00005), 0.00002, ink))
        if major:
            marks.append(print_mark('刮板_厘米数字', str(millimeters // 10), (x, -0.0286, 0), 0.0040, ink))
    marks.append(print_mark('刮板_厘米单位', 'cm', (0.063, -0.0205, 0), 0.0036, ink))
    align(marks, Matrix.Translation((0, 0, 0.00134 + slope * 0.051)) @ Matrix.Rotation(atan(slope), 4, 'X'))
    return [steel, grip, *marks]


def lcd_segments(material):
    # 反射式液晶的七段电极。保留倾斜端点并按实际显示间距布置。
    active = {'1': 'bc', '2': 'abdeg', '4': 'bcfg', '5': 'acdfg'}
    bars = {'a': (0, 0.0055), 'g': (0, 0), 'd': (0, -0.0055),
            'b': (0.00255, 0.00275), 'c': (0.00255, -0.00275),
            'f': (-0.00255, 0.00275), 'e': (-0.00255, -0.00275)}
    outline = [(-0.0024, 0), (-0.0019, -0.00049), (0.0019, -0.00049),
               (0.0024, 0), (0.0019, 0.00049), (-0.0019, 0.00049)]
    vertices, faces = [], []
    for digit, origin in zip('1245', (-0.0150, -0.0063, 0.0063, 0.0150)):
        for bar in active[digit]:
            x, y = bars[bar]
            vertical = bar in 'bcef'
            faces.append(tuple(range(len(vertices), len(vertices) + len(outline))))
            for u, v in outline:
                if vertical:
                    u, v = -v, u
                vertices.append((origin + x + u + 0.09 * (y + v), 0.010 + y + v, 0.00167))
    digits = mesh_object('计时器_LCD七段黑电极', vertices, faces, [material])
    uv = digits.data.uv_layers.new(name='电极UV')
    for loop in digits.data.loops:
        x, y, _ = vertices[loop.vertex_index]
        uv.data[loop.index].uv = (0.5 + x / 0.042, y / 0.030)
    return [digits, *(cylinder('计时器_LCD分隔点', (0, y, 0.00166), 0.00064, 0.00005, material, vertices=16)
                     for y in (0.0076, 0.0124))]


def timer():
    abs_green = room_material('计时器_鼠尾草绿ABS', (0.205, 0.293, 0.244), 0.48)
    bottom = room_material('计时器_深石墨底盖', (0.044, 0.058, 0.052), 0.55)
    keypad = room_material('计时器_暖灰硅胶键', (0.56, 0.53, 0.46), 0.61)
    action = room_material('计时器_泥红启动键', (0.33, 0.095, 0.059), 0.56)
    dark = room_material('计时器_深色印字与显示边', (0.025, 0.037, 0.028), 0.56)
    bright = room_material('计时器_启动键浅色印字', (0.79, 0.74, 0.63), 0.63)
    lcd = room_material('计时器_漫反射浅橄榄偏光层', (0.40, 0.47, 0.34), 0.34)
    frame = room_material('计时器_显示窗密封边框', (0.082, 0.112, 0.095), 0.29)
    rubber = room_material('计时器_防滑软脚', (0.018, 0.024, 0.021), 0.79)
    tilt = atan(0.40)
    crown_z = 0.0250
    # 壳体前侧低、后侧高。外缘最后三圈随面板坡度连续收边。
    tiers = ((0.069, 0.054, 0.008, 0.0050, 0), (0.073, 0.057, 0.009, 0.0066, 0),
             (0.074, 0.058, 0.0095, crown_z - 0.0034, 1),
             (0.073, 0.057, 0.0094, crown_z - 0.0013, 1),
             (0.070, 0.054, 0.008, crown_z, 1))
    shell = ring_surface('计时器_楔形上壳', [[(x, y, z + pitched * tan(tilt) * y)
                         for x, y in rounded_outline(w, d, r)] for w, d, r, z, pitched in tiers],
                         [abs_green], caps=(True, True))
    feet = [cylinder('计时器_防滑脚', (x, y, 0.00145), 0.0040, 0.0029, rubber, vertices=32)
            for x in (-0.026, 0.026) for y in (-0.017, 0.017)]
    base = rounded_box('计时器_分缝下壳', (0, 0, 0.0042), (0.0720, 0.0562, 0.0046), 0.0019, bottom)
    cover = rounded_box('计时器_独立滑动电池盖', (-0.009, 0.002, 0.0021),
                        (0.034, 0.029, 0.0012), 0.00055, frame)
    relief = [rounded_box('计时器_电池盖止滑筋', (-0.009, y, 0.00142),
                          (0.012, 0.00065, 0.00025), 0.00010, bottom) for y in (0.009, 0.011, 0.013)]
    screws = [cylinder('计时器_底壳螺钉', (x, 0.018, 0.00185), 0.00145, 0.00075, frame, vertices=24)
              for x in (-0.019, 0.019)]
    panel = [rounded_box('计时器_嵌合显示框', (0, 0.010, 0.00055), (0.054, 0.026, 0.0022), 0.0010, frame),
             rounded_box('计时器_LCD显示面', (0, 0.010, 0.00124), (0.048, 0.021, 0.0008), 0.00032, lcd),
             *lcd_segments(dark)]
    for x, label, width, color, lettering in ((-0.023, 'MIN', 0.0125, keypad, dark),
              (-0.008, 'SEC', 0.0125, keypad, dark), (0.014, 'START', 0.022, action, bright)):
        panel.append(rounded_box('计时器_独立胶键', (x, -0.016, 0.00155), (width, 0.010, 0.0036), 0.0017, color))
        panel.append(print_mark('计时器_键面指示', label, (x, -0.016, 0.00338), 0.0032, lettering))
    align(panel, Matrix.Translation((0, 0, crown_z)) @ Matrix.Rotation(tilt, 4, 'X'))
    return [shell, base, cover, *feet, *relief, *screws, *panel]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'baking-and-serving/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'kitchen-prep-tools/house.blend')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    worktop = scene.objects['A186']
    xy = (7.608, 9.716)
    z = countertop_z(worktop, *xy)
    instance = publish_asset(FUNNEL, funnel(), (0, 0, 0), 0, (*xy, z + FUNNEL_HEIGHT))
    instance.rotation_euler = (pi, 0, -0.55)
    scene_camera(scene, 'kitchen-filling-funnel', (7.71, 9.17, 1.25), (*xy, z + 0.048), 63)
    for asset, build, xy, angle, name, eye, lens, lift in (
        (SCRAPER, scraper, (9.257, 6.243), 0.19, 'kitchen-bench-scraper', (8.94, 6.07, 1.22), 51, 0.009),
        (TIMER, timer, (9.674, 7.579), -pi / 2, 'kitchen-counter-timer', (9.52, 7.14, 1.30), 86, 0.018),
    ):
        z = countertop_z(worktop, *xy)
        place_new(asset, build(), (*xy, z), angle)
        scene_camera(scene, name, eye, (*xy, z + lift), lens)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
