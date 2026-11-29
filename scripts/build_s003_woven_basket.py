"""制作正反交织的椭圆藤篮。"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_s003_bedroom import STAGES
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import tube
from build_s003_lived_in import ring_surface
from build_s003_living import place_new, room_material


def basket():
    wicker = tuple(room_material(f'藤篮_原色篾条_{i + 1}', color, rough) for i, (color, rough) in enumerate(
        (((0.40, 0.244, 0.113), 0.63), ((0.34, 0.191, 0.074), 0.68), ((0.46, 0.290, 0.143), 0.58))))
    wood = room_material('藤篮_薄木底板', (0.36, 0.224, 0.107), 0.67)
    leather = room_material('藤篮_把手包边褐皮', (0.164, 0.085, 0.046), 0.72)
    post_count = 48

    def outline(angle, height, shift=0):
        flare = height / 0.151
        length = 0.115 + flare * 0.042 + shift
        width = 0.076 + flare * 0.028 + shift
        return (length * cos(angle), width * sin(angle), height)

    base_rings = [[(a * cos(tau * i / 96), b * sin(tau * i / 96), z) for i in range(96)]
                  for a, b, z in ((0.104, 0.068, 0), (0.111, 0.073, 0.003),
                                  (0.111, 0.073, 0.007), (0.109, 0.071, 0.009))]
    parts = [ring_surface('藤篮_压入式含圆角底板', base_rings, [wood], caps=(True, True))]
    ring_steps = post_count * 6
    angles = [tau * (i + 0.5) / ring_steps for i in range(ring_steps + 1)]
    for index in range(post_count):
        angle = tau * index / post_count
        strand = [outline(angle, height, shift) for height, shift in
                  ((0.004, -0.006), (0.008, -0.003), (0.015, 0), (0.049, 0),
                   (0.093, 0), (0.131, 0), (0.148, 0), (0.152, -0.001))]
        parts.append(tube('藤篮_底到口连续竖骨', strand, 0.00176, wicker[index % len(wicker)], 10))
    # 相邻两圈反向包绕同一根竖骨，交会处保留真实孔隙。
    for row in range(30):
        height = 0.0103 + row * 0.00462
        strand = [outline(angle, height + 0.00036 * sin(angle * 3 + row * 0.5),
                          0.00316 * cos(post_count * angle / 2 + row * pi)) for angle in angles]
        parts.append(tube('藤篮_交错围篾', strand, 0.00146, wicker[row % len(wicker)], 10))
    for height, offset, thickness in ((0.0078, -0.0017, 0.0025), (0.148, 0.001, 0.0030),
                                       (0.1527, 0, 0.0035), (0.1558, -0.002, 0.0023)):
        ring = [outline(angle, height, offset) for angle in angles]
        parts.append(tube('藤篮_加厚篮口与底围', ring, thickness, wicker[1], 12))
    for y in (-0.0046, 0.0046):
        handle = [(0.151 * cos(pi * i / 60), y, 0.145 + 0.118 * sin(pi * i / 60))
                  for i in range(61)]
        parts.append(tube('藤篮_双根弯曲箍把', handle, 0.0041, wicker[0], 14))
    handwrap = [(0.151 * cos(pi * i / 60), 0, 0.145 + 0.118 * sin(pi * i / 60))
                for i in range(24, 37)]
    parts.append(tube('藤篮_圆心包皮提握', handwrap, 0.0095, leather, 16))
    for side in (-1, 1):
        for level in (0.132, 0.139, 0.146, 0.153):
            tie = [(side * (0.1505 + 0.0082 * cos(tau * i / 40)),
                    0.0115 * sin(tau * i / 40), level + i * 0.000045) for i in range(44)]
            parts.append(tube('藤篮_包住把脚和沿口的缠结', tie, 0.00141, wicker[1], 10))
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'daily-carry-and-table/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'woven-basket/house.blend')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    place_new('A260', basket(), (7.325, 2.925, 0), pi / 2 + 0.02)
    scene_camera(scene, 'entry-woven-basket', (8.03, 2.64, 0.47), (7.325, 2.925, 0.145), 53)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
