"""制作带实容刻度的量杯、订书机和带滤筋的手动榨汁器。"""

import argparse
from math import atan2, cos, exp, pi, sin, tau
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bedroom import STAGES
from build_s003_cooking_station import satin_steel
from build_s003_cooktop import scene_camera
from build_s003_home_essentials import top_of
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import rod
from build_s003_kitchen_storage import print_mark
from build_s003_laundry_and_desk import bore
from build_s003_lived_in import ring_surface
from build_s003_living import cylinder, place_new, room_material
from build_s003_reusable_openings import parent_parts


JUG, STAPLER, JUICER = 'A269', 'A270', 'A271'
ANGLES = [tau * i / 144 for i in range(144)]


def measuring_jug():
    glass = room_material('量杯_硼硅玻璃', (0.963, 0.987, 0.975), 0.066)
    bsdf = glass.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Transmission Weight'].default_value = 1.0
    bsdf.inputs['IOR'].default_value = 1.473
    ink = room_material('量杯_陶红烧结釉标', (0.43, 0.063, 0.034), 0.42)
    outside = [(0.035, 0.0017), (0.040, 0.0017), (0.042, 0), (0.046, 0),
               (0.049, 0.0025), (0.050, 0.006), (0.0505, 0.014), (0.052, 0.032),
               (0.054, 0.055), (0.0562, 0.081), (0.0584, 0.103),
               (0.0605, 0.112), (0.0604, 0.114), (0.0595, 0.115)]
    inside = [(0.0454, 0.009), (0.0470, 0.014), (0.0486, 0.032), (0.0506, 0.055),
              (0.0528, 0.081), (0.0550, 0.103), (0.0565, 0.1115), (0.0570, 0.114)]
    outline = [*outside, *reversed(inside), (0.0422, 0.0079), (0.030, 0.0075)]
    rings = []
    for radius, z in outline:
        rim = max(0, (z - 0.091) / 0.024)**2
        rings.append([
            ((radius + lip) * cos(angle), (radius + lip) * sin(angle), z + lip * 0.23)
            for angle in ANGLES
            for lip in [0.014 * rim * exp(-(atan2(sin(angle - pi), cos(angle - pi)) / 0.20)**2)]
        ])
    vessel = ring_surface('量杯_整体玻璃胎与一体注嘴', rings, [glass], caps=(True, True))
    # 使把手两端融入外壁，避免内部重叠面产生额外折射界线。
    handle = tube('量杯_熔接实心把手',
                  [(0.052 + 0.0408 * sin(t), 0, 0.062 + 0.0355 * cos(t))
                   for t in np.linspace(0.10, pi + 0.052, 49)], 0.0066, glass, 32)
    bpy.context.view_layer.objects.active = vessel
    union = vessel.modifiers.new('杯胎与把手熔接', 'BOOLEAN')
    union.operation, union.object = 'UNION', handle
    bpy.ops.object.modifier_apply(modifier=union.name)
    bpy.data.objects.remove(handle, do_unlink=True)

    # 刻度按内胆横截面的积分定位，并用杯壁曲面承接印刷字和线。
    sample_z = np.linspace(0.0075, 0.103, 12001)
    inner_z = [0.0075, 0.0079, *(z for _, z in inside)]
    inner_r = [0.030, 0.0422, *(r for r, _ in inside)]
    cross_section = pi * np.interp(sample_z, inner_z, inner_r)**2
    volume_ml = np.r_[0, np.cumsum((cross_section[1:] + cross_section[:-1]) / 2 * np.diff(sample_z))] * 1e6
    wall_z, wall_r = zip(*[(z, r) for r, z in outside[4:]])
    graduations = range(50, 501, 50)
    heights = np.interp(graduations, volume_ml, sample_z)
    marks = [vessel]
    for volume, height in zip(graduations, heights):
        major = volume % 100 == 0
        mark = rounded_box(f'量杯_{volume}mL刻线', (0.001, 0, height),
                           (0.009 if major else 0.0047, 0.00018, 0.00064), 0.000075, ink)
        marks.append(mark)
        if major:
            label = print_mark(f'量杯_{volume}mL数字', str(volume), (0, 0, 0), 0.0104, ink)
            for vert in label.data.vertices:
                vert.co = (vert.co.x + 0.0133, 0, vert.co.y + height)
            marks.append(label)
    unit = print_mark('量杯_毫升单位', 'mL', (0, 0, 0), 0.0082, ink)
    for vert in unit.data.vertices:
        vert.co = (vert.co.x + 0.012, 0, vert.co.y + heights[-1] + 0.010)
    marks.append(unit)
    bpy.context.view_layer.update()
    for graphic in marks[1:]:
        origin = graphic.location.copy()
        for vert in graphic.data.vertices:
            x, depth, height = vert.co + origin
            radius = float(np.interp(height, wall_z, wall_r)) + 0.00009 - depth
            angle = x / radius
            vert.co = (radius * sin(angle), -radius * cos(angle), height)
        graphic.location = (0, 0, 0)
    return marks


def stapler():
    steel = satin_steel(STAPLER)
    top = room_material('订书机_砖红细砂压柄', (0.40, 0.102, 0.061), 0.43)
    base = room_material('订书机_暖炭灰底壳', (0.057, 0.049, 0.042), 0.52)
    rubber = room_material('订书机_防滑底脚', (0.028, 0.024, 0.021), 0.78)
    parts = [rounded_box('订书机_承重底座', (0, 0, 0.0073), (0.035, 0.124, 0.0105), 0.0042, base)]
    for y in (-0.044, 0.045):
        parts.append(rounded_box('订书机_横置止滑脚', (0, y, 0.0016), (0.025, 0.014, 0.0032), 0.0015, rubber))
    discharge_y = -0.048
    anvil = rounded_box('订书机_双导槽砧板', (0, discharge_y, 0.0140), (0.020, 0.020, 0.0038), 0.0017, steel)
    for x in (-0.0046, 0.0046):
        cutter = rounded_box('订书机_弯脚槽切体', (x, discharge_y, 0.0162), (0.0051, 0.0020, 0.0036), 0.00085, steel)
        bore(anvil, cutter)
    parts.append(anvil)
    pivot = (0, 0.044, 0.022)
    for x in (-0.013, 0.013):
        parts.append(rounded_box('订书机_后铰支耳', (x, 0.044, 0.0178), (0.0053, 0.021, 0.023), 0.0023, base))
    parts.append(rod('订书机_贯穿铰销', (-0.0165, *pivot[1:]), (0.0165, *pivot[1:]), 0.0029, steel))
    floor = rounded_box('订书机_弹匣底导板', (0, -0.0061, 0.0230), (0.024, 0.099, 0.0028), 0.0010, steel)
    bore(floor, rounded_box('订书机_出针槽切体', (0, discharge_y, 0.0230),
                            (0.0136, 0.00175, 0.006), 0.00055, steel))
    magazine = [floor]
    for x in (-0.0102, 0.0102):
        magazine.append(rounded_box('订书机_折边导轨', (x, -0.0075, 0.0272), (0.0020, 0.097, 0.0087), 0.00075, steel))
    magazine.append(rounded_box('订书机_推针滑块', (0, -0.009, 0.0278), (0.0136, 0.009, 0.0078), 0.0016, base))
    spring = [(0.0022 * cos(t), -0.006 + 0.045 * t / (11 * tau), 0.0270 + 0.0022 * sin(t))
              for t in np.linspace(0, 11 * tau, 177)]
    magazine.append(tube('订书机_推针丝簧', spring, 0.00047, steel, 12))
    for y in np.linspace(discharge_y, -0.015, 32):
        magazine.append(tube('订书机_成排订针', [(-0.006, y, 0.024), (-0.006, y, 0.030),
                                                (0.006, y, 0.030), (0.006, y, 0.024)], 0.00036, steel, 8))

    profile = [(-0.060, 0.006, 0.041, 0.004), (-0.057, 0.013, 0.043, 0.0064),
               (-0.050, 0.016, 0.0449, 0.0080), (-0.037, 0.0168, 0.0445, 0.0094),
               (-0.015, 0.0158, 0.0387, 0.0085), (0.015, 0.0148, 0.0340, 0.0079),
               (0.038, 0.0148, 0.0326, 0.0098), (0.053, 0.0142, 0.0325, 0.0096),
               (0.060, 0.0118, 0.0334, 0.0079), (0.061, 0.006, 0.0334, 0.0048)]
    cover = ring_surface('订书机_掌压弧面上盖', [[(width * cos(a), y, middle - rise * sin(a))
                          for a in ANGLES[::3]] for y, width, middle, rise in profile], [top], caps=(True, True))
    cover.modifiers.new('连续注塑收边', 'SUBSURF').levels = 2
    blade = rounded_box('订书机_冲针推片', (0, discharge_y, 0.034), (0.013, 0.00155, 0.009), 0.00045, steel)
    hinge = bpy.data.objects.new('订书机_压柄轴心', None)
    bpy.context.scene.collection.objects.link(hinge)
    hinge.location = pivot
    parent_parts(hinge, [cover, blade])
    return [*parts, *magazine, hinge, cover, blade]


def citrus_juicer():
    ceramic = room_material('榨汁器_微暖乳浊釉', (0.74, 0.674, 0.555), 0.30)
    clay = room_material('榨汁器_露胎止滑圈', (0.38, 0.286, 0.196), 0.68)
    resin = room_material('榨汁器_灰鼠尾草色聚丙烯', (0.231, 0.343, 0.257), 0.37)
    profile = [(0.030, 0.0015), (0.033, 0), (0.043, 0), (0.046, 0.003),
               (0.047, 0.009), (0.052, 0.020), (0.057, 0.034), (0.0596, 0.043),
               (0.059, 0.046), (0.0562, 0.047), (0.0545, 0.044), (0.0531, 0.034),
               (0.0479, 0.021), (0.042, 0.011), (0.033, 0.0074), (0.024, 0.0070)]
    bowl = ring_surface('榨汁器_带嘴接汁碗与平整底足',
                        [[((r + lip) * cos(a), (r + lip) * sin(a), z + 0.22 * lip)
                          for a in ANGLES
                          for lip in [0.012 * max(0, (z - 0.031) / 0.016)**2
                                      * exp(-(atan2(sin(a - pi), cos(a - pi)) / 0.24)**2)]]
                         for r, z in profile], [ceramic, clay], caps=(True, True))
    for face in bowl.data.polygons:
        face.material_index = int(0 <= face.index < 3 * len(ANGLES) or face.index == len(bowl.data.polygons) - 2)

    # 承托肩落在陶碗卷口，向下的内缘限制横向窜动。
    section = [(0.026, 0.0385), (0.041, 0.0418), (0.0496, 0.0445), (0.0527, 0.0445),
               (0.0531, 0.0461), (0.0540, 0.0468), (0.0576, 0.0468), (0.0592, 0.0490),
               (0.059, 0.0526), (0.0575, 0.0539), (0.052, 0.0539), (0.048, 0.0517),
               (0.0405, 0.0471), (0.029, 0.0445), (0.026, 0.0431)]
    tray = ring_surface('榨汁器_可拆滤盘及台阶托口',
                        [[(r * cos(a), r * sin(a), z) for a in ANGLES] for r, z in section],
                        [resin], closed_rows=True)
    for angle in ANGLES[4::12]:
        slot = rounded_box('榨汁器_落汁通槽切体', (0.0383 * cos(angle), 0.0383 * sin(angle), 0.0448),
                           (0.0122, 0.0048, 0.016), 0.0023, resin)
        slot.rotation_euler.z = angle
        bore(tray, slot)

    cone_profile = [(0.0268, 0.040, 0), (0.030, 0.0436, 0.0008), (0.029, 0.046, 0.002),
                    (0.026, 0.050, 0.0042), (0.0235, 0.057, 0.0046), (0.0207, 0.066, 0.0041),
                    (0.017, 0.075, 0.0034), (0.0125, 0.0825, 0.0029), (0.0084, 0.087, 0.0018),
                    (0.0052, 0.090, 0.0007), (0.0023, 0.0912, 0)]
    cone = ring_surface('榨汁器_八道连续压榨筋', [[(r * cos(a), r * sin(a), z)
                        for a in ANGLES for r in [radius + flare * (0.5 + 0.5 * cos(a * 8))**3]]
                       for radius, z, flare in cone_profile], [resin], caps=(True, True))
    cone.modifiers.new('注塑圆钝筋顶', 'SUBSURF').levels = 2
    lift = bpy.data.objects.new('榨汁器_滤盘总成', None)
    bpy.context.scene.collection.objects.link(lift)
    parent_parts(lift, [tray, cone])
    return [bowl, lift, tray, cone]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'serving-and-stationery/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'measuring-and-fastening/house.blend')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    kitchen, desk = (scene.objects[name] for name in ('A186', 'A183'))
    kitchen_z, desk_z = (max(top_of(item, part) for part in item.instance_collection.all_objects
                             if part.type == 'MESH') for item in (kitchen, desk))
    placements = (
        (JUG, measuring_jug, (8.093, 9.178, kitchen_z), -0.10, 'kitchen-measuring-jug',
         (8.075, 8.775, 1.19), (8.101, 9.176, kitchen_z + 0.057), 66),
        (STAPLER, stapler, (6.613, 9.469, desk_z), 0.03, 'dining-window-stapler',
         (6.82, 9.22, 1.093), (6.602, 9.474, desk_z + 0.028), 75),
        (JUICER, citrus_juicer, (9.50, 8.438, kitchen_z), -0.23, 'kitchen-citrus-juicer',
         (9.04, 8.40, 1.21), (9.498, 8.438, kitchen_z + 0.042), 66),
    )
    for asset, build, center, rotation, camera, eye, aim, lens in placements:
        place_new(asset, build(), center, rotation)
        scene_camera(scene, camera, eye, aim, lens)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
