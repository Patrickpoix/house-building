"""制作卫浴称重、厨房磨刀和玄关收伞的首款资产。"""

import argparse
from math import pi, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import recess, rounded_box
from build_s003_bedroom import STAGES
from build_s003_cooking_station import satin_steel
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_home_essentials import top_of
from build_s003_kitchen_props import rod
from build_s003_kitchen_storage import print_mark
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, RENDERS, cylinder, own_collection, place_new, room_material, write_asset_package


SCALE, SHARPENER, UMBRELLA_STAND = 'A247', 'A248', 'A249'
CONTEMPORARY_SCALE = 'A310'
SCALE_GLASS = '石白秤_钢化玻璃'
SCALE_FOOT = '石白秤_触地弹性脚垫'
STAND_LOOP = '伞架_闭合椭圆导向框'
STAND_SPINE = '伞架_后掠成型单柱'
STAND_BASE = '伞架_低轮廓配重钢底'
STAND_TRAY = '伞架_可提起的暖石色接水盘'
STAND_FOOT = '伞架_底圈下止滑脚'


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


def contemporary_scale():
    glass = room_material('石白秤_低铁玻璃', (.985, .993, .987), .071)
    glass_shader = glass.node_tree.nodes['Principled BSDF']
    glass_shader.inputs['Transmission Weight'].default_value = 1.0
    glass_shader.inputs['IOR'].default_value = 1.51
    backing = room_material('石白秤_暖白玻璃背涂', (.76, .735, .685), .43)
    case = room_material('石白秤_暖石墨细砂下壳', (.14, .132, .117), .47)
    elastomer = room_material('石白秤_炭灰弹性体', (.036, .033, .029), .77)
    display = room_material('石白秤_烟灰显示窗', (.021, .022, .022), .28)
    glyph = room_material('石白秤_暖白液晶字符', (.69, .76, .76), .43)
    glyph_shader = glyph.node_tree.nodes['Principled BSDF']
    glyph_shader.inputs['Emission Color'].default_value = (.69, .76, .76, 1)
    glyph_shader.inputs['Emission Strength'].default_value = .32

    # 玻璃在下壳外挑，细窄抛光边下接收进的负斜面。
    glass_profile = (
        (.2980, .2760, .0192, .0220), (.2991, .2771, .01942, .02255),
        (.3000, .2780, .0201, .0230), (.3000, .2780, .0258, .0230),
        (.2991, .2771, .02648, .02255), (.2980, .2760, .0267, .0220),
    )
    case_profile = (
        (.266, .244, .0048, .021), (.272, .250, .0056, .022),
        (.281, .259, .0085, .024), (.289, .267, .0130, .026),
        (.291, .269, .0168, .026), (.289, .267, .0188, .025),
    )
    back_profile = ((.296, .274, .01885, .021), (.296, .274, .01903, .021))
    display_profile = ((.073, .028, .01904, .0045), (.073, .028, .01912, .0045))
    parts = [ring_surface(name, [list(rounded_rectangle(*row, 24)) for row in profile],
                          [material], caps=(True, True))
             for name, profile, material in (
                 (SCALE_GLASS, glass_profile, glass),
                 ('石白秤_退坡注塑下壳', case_profile, case),
                 ('石白秤_玻璃背涂', back_profile, backing),
             )]
    window = ring_surface('石白秤_下沉显示窗', [list(rounded_rectangle(*row, 16)) for row in display_profile],
                          [display], caps=(True, True))
    window.location.y = .092
    housing = parts[1]
    recess(housing, (0, -.025, .0035), (.086, .054, .006), .003)
    # 电池仓切面属于同一次注塑，去掉切体加入的空材质槽。
    housing.data.materials.clear()
    housing.data.materials.append(case)
    parts.extend((
        window,
        print_mark('石白秤_质量显示', '0.0', (-.005, .093, .01916), .0155, glyph),
        print_mark('石白秤_质量单位', 'kg', (.018, .090, .01916), .0053, glyph),
        rounded_box('石白秤_内嵌电池盖', (0, -.025, .0057), (.084, .052, .0011), .00045, case),
        rounded_box('石白秤_推盖指槽', (0, -.043, .00510), (.022, .004, .00065), .00031, elastomer),
    ))
    for x in (-.104, .104):
        for y in (-.097, .097):
            parts.append(cylinder(SCALE_FOOT, (x, y, .0028), .015, .0056, elastomer, vertices=64))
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
    metal = room_material('伞架_暖墨褐粉末涂层钢', (.091, .073, .056), .51)
    stone = room_material('伞架_暖石色细釉炻器', (.38, .346, .281), .32)
    rubber = room_material('伞架_暖石墨止滑胶', (.063, .057, .049), .78)
    top = ((.234, .170, .466, .051), (.237, .173, .4635, .0525), (.243, .179, .463, .0555),
           (.250, .186, .4655, .059), (.252, .188, .469, .060), (.252, .188, .475, .060),
           (.249, .185, .4788, .0585), (.244, .180, .4805, .056), (.239, .175, .4800, .0535),
           (.235, .171, .4775, .0515), (.234, .170, .473, .051))
    plinth = ((.232, .176, .004, .049), (.243, .185, .004, .053), (.250, .191, .006, .056),
              (.252, .191, .0095, .057), (.251, .190, .013, .0565), (.247, .186, .016, .055),
              (.239, .181, .017, .0525))
    # 后柱的截面和中心逐段收放，正面留空，湿伞从两侧通风。
    back = ((.082, .019, .0135, -.072), (.086, .019, .020, -.073), (.081, .016, .037, -.0735),
            (.072, .0135, .075, -.074), (.061, .0105, .140, -.0755), (.055, .0095, .245, -.078),
            (.054, .0095, .338, -.0805), (.056, .0098, .408, -.083), (.059, .0102, .446, -.085),
            (.064, .0100, .465, -.0878), (.068, .0088, .473, -.0892))
    basin = ((.189, .110, .017, .041), (.201, .120, .017, .046), (.208, .126, .0185, .049),
             (.214, .130, .023, .051), (.220, .136, .037, .054), (.222, .138, .044, .055),
             (.221, .137, .048, .0545), (.217, .133, .050, .0525), (.211, .127, .0495, .0495),
             (.207, .123, .0468, .0475), (.202, .118, .038, .045), (.195, .111, .029, .0415),
             (.186, .102, .026, .037), (.176, .092, .0255, .033))
    parts = [
        ring_surface(STAND_LOOP, [list(rounded_rectangle(*p, 24)) for p in top], [metal], closed_rows=True),
        ring_surface(STAND_BASE, [list(rounded_rectangle(*p, 24)) for p in plinth], [metal], caps=(True, True)),
        ring_surface(STAND_SPINE, [[(x, y + shift, z) for x, y, z in rounded_rectangle(w, d, h, .0039, 12)]
                                  for w, d, h, shift in back], [metal], caps=(True, True)),
        ring_surface(STAND_TRAY, [[(x, y + .011, z) for x, y, z in rounded_rectangle(*p, 24)]
                                  for p in basin], [stone], caps=(True, True)),
    ]
    for side in (-1, 1):
        for y in (-0.046, 0.046):
            parts.append(cylinder(STAND_FOOT, (side * .086, y, .003), .010, .006, rubber, vertices=36))
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'household-climate/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'small-daily-fixtures/house.blend')
    parser.add_argument('--build-only', action='store_true')
    candidates = parser.add_mutually_exclusive_group()
    candidates.add_argument('--stand-candidate', type=Path)
    candidates.add_argument('--scale-candidate', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.stand_candidate or args.scale_candidate:
        asset, build = ((UMBRELLA_STAND, umbrella_stand) if args.stand_candidate
                        else (CONTEMPORARY_SCALE, contemporary_scale))
        folder = (args.stand_candidate or args.scale_candidate).resolve()
        if folder.name != asset or folder.is_relative_to(LIBRARY):
            parser.error(f'请指定正式资产库之外的 {asset} 候选目录')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(asset, build(), Vector((0, 0, 0))), folder)
        return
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
