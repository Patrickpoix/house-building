"""制作正反交织的椭圆藤篮。"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_s003_bedroom import STAGES
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import tube
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, own_collection, place_new, room_material, write_asset_package
from texture_a019_study import RESOLUTION, save_image


ASSET = 'A260'
REED_REPEAT = .52
BASE = '藤篮_压入式含圆角底板'
UPRIGHT = '藤篮_底到口连续竖骨'
REED = '藤篮_压紧交错围篾'
BORDER = '藤篮_三股篮口编边'
CORE = '藤篮_双根弯曲箍把'
SLEEVE = '藤篮_包住双根把心的皮片'
STITCH = '藤篮_皮握把鞍缝'
BINDING = '藤篮_包住把脚和沿口的缠结'


def clean_reed():
    rng = np.random.default_rng(260)
    # 宜用沿篾条走向的长纤维，纤维由细到粗叠合，与局部照明无关。
    lines = rng.normal(0, 1, (RESOLUTION, 1)).astype(np.float32)
    narrow = (lines + .52 * np.roll(lines, 1, axis=0) + .52 * np.roll(lines, -1, axis=0)) / 2.04
    broad = sum(np.roll(lines, shift, axis=0) for shift in range(-9, 10)) / 19
    axial = np.linspace(0, tau, RESOLUTION, endpoint=False)[None, :]
    height = np.clip(.65 * narrow + 1.1 * broad, -2, 2) * (.81 + .19 * np.cos(axial))
    diffuse = (1 + .10 * height)[:, :, None] * np.array((.405, .261, .135), dtype=np.float32)
    dv, du = np.gradient(height)
    normal = np.stack((-.10 * du, -.56 * dv, np.ones_like(height)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    with TemporaryDirectory(prefix='house-rattan-fibers-') as folder:
        color = save_image('A260_新藤纵向纤维_色', diffuse, False, output=Path(folder), pack=True)
        roughness = save_image('A260_新藤纵向纤维_粗糙度', .63 - .055 * height,
                               True, output=Path(folder), pack=True)
        normal_image = save_image('A260_新藤纵向纤维_法线', .5 + .5 * normal,
                                 True, output=Path(folder), pack=True)
    reed = room_material('藤篮_洁净原色纵向细纤维', (.405, .261, .135), .63)
    nodes, links = reed.node_tree.nodes, reed.node_tree.links
    shader = nodes['Principled BSDF']
    shader.inputs['Specular IOR Level'].default_value = .28
    bump = nodes.new('ShaderNodeNormalMap')
    bump.inputs['Strength'].default_value = .63
    for image, target in ((color, shader.inputs['Base Color']), (roughness, shader.inputs['Roughness']),
                          (normal_image, bump.inputs['Color'])):
        texture = nodes.new('ShaderNodeTexImage')
        texture.image = image
        links.new(texture.outputs['Color'], target)
    links.new(bump.outputs['Normal'], shader.inputs['Normal'])
    return reed


def handle_wrap(leather, thread):
    def point(p, radial, across):
        return ((.151 + radial) * cos(p), across, .145 + (.118 + radial) * sin(p))

    start, end = pi * .404, pi * .596
    radius, core_spacing = .00430, .0046
    section = [(radius * cos(pi * i / 16), core_spacing + radius * sin(pi * i / 16)) for i in range(17)]
    # 皮片沿两根圆藤的外轮廓成形，凹接线藏在握把内弧中央。
    section += [(-radius, .00078), (-radius + .00045, .00025),
                (-radius + .00045, -.00025), (-radius, -.00078)]
    section += [(radius * cos(pi * (1 + i / 16)), -core_spacing + radius * sin(pi * (1 + i / 16)))
                for i in range(17)]
    rings = [[point(start + (end - start) * i / 36, r, y) for r, y in section] for i in range(37)]
    wrap = ring_surface(SLEEVE, rings, [leather])
    shell = wrap.modifiers.new('植鞣皮片厚度', 'SOLIDIFY')
    shell.thickness, shell.offset = .0009, 1
    stitches = []
    for i in range(16):
        p = start + (end - start) * (i + .5) / 16
        # 鞍缝两针分列于皮片闭合线两侧，靠内侧避开掌心凸边。
        lead = (end - start) / 64
        stitches.append(tube(STITCH, (point(p - lead, -radius - .00078, .00145),
                            point(p, -radius - .00103, 0), point(p + lead, -radius - .00078, -.00145)),
                            .00022, thread, 8))
    return [wrap, *stitches]


def basket():
    wicker = clean_reed()
    wood = room_material('藤篮_薄木底板', (0.36, 0.224, 0.107), 0.67)
    leather = room_material('藤篮_把手植鞣皮', (.183, .093, .047), .62)
    thread = room_material('藤篮_亚麻鞍缝线', (.261, .133, .069), .76)
    post_count = 48

    def outline(angle, height, shift=0):
        flare = height / 0.151
        length = 0.115 + flare * 0.042 + shift
        width = 0.076 + flare * 0.028 + shift
        return (length * cos(angle), width * sin(angle), height)

    base_rings = [[(a * cos(tau * i / 96), b * sin(tau * i / 96), z) for i in range(96)]
                  for a, b, z in ((0.104, 0.068, 0), (0.111, 0.073, 0.003),
                                  (0.111, 0.073, 0.007), (0.109, 0.071, 0.009))]
    parts = [ring_surface(BASE, base_rings, [wood], caps=(True, True))]
    ring_steps = post_count * 6
    angles = [tau * (i + 0.5) / ring_steps for i in range(ring_steps + 1)]
    for index in range(post_count):
        angle = tau * index / post_count
        strand = [outline(angle, height, shift) for height, shift in
                  ((0.004, -0.006), (0.008, -0.003), (0.015, 0), (0.049, 0),
                   (0.093, 0), (0.131, 0), (0.148, 0), (0.152, -0.001))]
        parts.append(tube(UPRIGHT, strand, .00176, wicker, 10, brush_tile=REED_REPEAT))
    # 相邻两圈反向包绕同一根竖骨，交会处保留真实孔隙。
    for row in range(30):
        height = 0.0103 + row * 0.00462
        strand = [outline(angle, height,
                          .00373 * cos(post_count * angle / 2 + row * pi)) for angle in angles]
        parts.append(tube(REED, strand, .00203, wicker, 12, brush_tile=REED_REPEAT))
    for height, offset, thickness in ((.0078, -.0017, .0025), (.1498, -.0012, .0027)):
        ring = [outline(angle, height, offset) for angle in angles]
        parts.append(tube('藤篮_底围及篮口承托芯', ring, thickness, wicker, 12, brush_tile=REED_REPEAT))
    for strand in range(3):
        # 三根篾绕承托芯轮流翻过篮口，藏住竖骨端部。
        braid = [outline(angle, .153 + .0027 * sin(24*angle + strand*tau/3),
                         -.0012 + .0027 * cos(24*angle + strand*tau/3)) for angle in angles]
        parts.append(tube(BORDER, braid, .00162, wicker, 12, brush_tile=REED_REPEAT))
    for y in (-0.0046, 0.0046):
        angles_handle = [-.13 + (pi + .26) * i / 68 for i in range(69)]
        handle = [(.151 * cos(angle), y, .145 + .118 * sin(angle)) for angle in angles_handle]
        parts.append(tube(CORE, handle, .0041, wicker, 14, brush_tile=REED_REPEAT))
    parts.extend(handle_wrap(leather, thread))
    for side in (-1, 1):
        tie = [(side * (.151 + .0072 * cos(tau * i / 40)),
                .0098 * sin(tau * i / 40), .132 + .024 * i / 160) for i in range(161)]
        parts.append(tube(BINDING, tie, .00141, wicker, 10, brush_tile=REED_REPEAT))
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'daily-carry-and-table/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'woven-basket/house.blend')
    parser.add_argument('--candidate', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.candidate:
        folder = args.candidate.resolve()
        if folder.name != ASSET or folder.is_relative_to(LIBRARY):
            parser.error(f'请在正式资产库之外指定 {ASSET} 候选目录')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(ASSET, basket(), (0, 0, 0)), folder)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    place_new(ASSET, basket(), (7.325, 2.925, 0), pi / 2 + 0.02)
    scene_camera(scene, 'entry-woven-basket', (8.03, 2.64, 0.47), (7.325, 2.925, 0.145), 53)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
