"""制作按动圆珠笔与长柄簸箕。"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bedroom import STAGES
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_home_essentials import top_of
from build_s003_kitchen_props import rod
from build_s003_lived_in import ring_surface
from build_s003_living import cylinder, mesh_object, place_new, room_material
from build_s003_utility import FLOOR_TOP


def ballpoint_pen():
    lacquer = room_material('圆珠笔_赭红哑光漆', (0.30, 0.077, 0.045), 0.41, 0.18)
    metal = room_material('圆珠笔_喷砂笔头与回位钮', (0.47, 0.43, 0.36), 0.28, 0.83)
    grip = room_material('圆珠笔_深石墨防滑握套', (0.051, 0.045, 0.039), 0.64)
    ink = room_material('圆珠笔_球珠', (0.075, 0.077, 0.079), 0.22, 0.64)
    angles = [tau * index / 48 for index in range(48)]

    def turned(name, profile, material, hollow=False):
        rings = [[(r * cos(angle), r * sin(angle), z) for angle in angles] for r, z in profile]
        return ring_surface(name, rings, [material], caps=(not hollow, not hollow), closed_rows=hollow)

    parts = [
        turned('圆珠笔_笔头与笔芯通孔', ((0.00080, 0.002), (0.00110, 0.002), (0.0028, 0.006),
                (0.00455, 0.0148), (0.00445, 0.018), (0.0010, 0.018), (0.00080, 0.009)), metal, True),
        turned('圆珠笔_独立笔芯和球珠', ((0.00024, 0.000), (0.00054, 0.0005), (0.00069, 0.0015),
                (0.00069, 0.006), (0.00064, 0.008)), ink),
        turned('圆珠笔_包胶握区', ((0.0045, 0.0146), (0.0051, 0.018), (0.0054, 0.022),
                (0.00525, 0.043), (0.00530, 0.054), (0.0049, 0.056)), grip),
        turned('圆珠笔_主笔杆', ((0.00455, 0.0558), (0.0051, 0.056), (0.00540, 0.058),
                (0.00540, 0.130), (0.00525, 0.135), (0.00405, 0.137)), lacquer),
        turned('圆珠笔_按动复位钮', ((0.00372, 0.1358), (0.0039, 0.1372),
                (0.0039, 0.145), (0.0036, 0.146)), metal),
    ]
    for z in (0.024, 0.0275, 0.0310, 0.0345):
        parts.append(turned('圆珠笔_握套止滑圆筋',
                            ((0.00515, z - 0.0004), (0.00538, z - 0.00015),
                             (0.00540, z + 0.00015), (0.00512, z + 0.0004)), grip, True))
    clip = ((0.084, 0.00525, 0.0010), (0.088, 0.0064, 0.00130), (0.097, 0.0081, 0.00155),
            (0.117, 0.00805, 0.00155), (0.127, 0.0079, 0.00155), (0.133, 0.0062, 0.00145),
            (0.1355, 0.00445, 0.00135))
    parts.append(ring_surface('圆珠笔_独立弹簧片笔夹',
                 [((-w, r - 0.0005, z), (w, r - 0.0005, z),
                   (w, r + 0.0005, z), (-w, r + 0.0005, z)) for z, r, w in clip],
                 [metal], caps=(True, True)))
    bevel = parts[-1].modifiers.new('冲片边缘倒圆', 'BEVEL')
    bevel.width, bevel.segments = 0.00028, 4
    bpy.context.view_layer.update()
    contact = Matrix.Translation((0, 0.073, 0.0054)) @ Matrix.Rotation(pi / 2, 4, 'X')
    for part in parts:
        part.matrix_world = contact @ part.matrix_world
    return parts


def dustpan():
    shell = room_material('簸箕_亚麻灰注塑', (0.29, 0.285, 0.247), 0.57)
    seal = room_material('簸箕_炭灰随地密封唇', (0.055, 0.054, 0.048), 0.72)
    aluminum = room_material('簸箕_粉末涂层铝杆', (0.20, 0.23, 0.207), 0.43, 0.56)
    steel = room_material('簸箕_铆接销', (0.53, 0.51, 0.46), 0.38, 0.76)
    bottom = tuple(rounded_rectangle(0.258, 0.206, 0, 0.024, 12))
    body = ring_surface('簸箕_斜坡簸底',
                        [[(x, y, 0.002 + (y + 0.103) / 0.206 * 0.012 + skin)
                          for x, y, _ in bottom] for skin in (0, 0.004)], [shell], caps=(True, True))
    # U 形挡边沿集尘方向升高，正面整幅留空。
    wall_path = (
        (-0.110, -0.091, 0.011), (-0.122, -0.081, 0.021), (-0.127, -0.059, 0.036),
        (-0.127, 0.066, 0.072), (-0.121, 0.084, 0.079), (-0.108, 0.094, 0.082),
        (0.108, 0.094, 0.082), (0.121, 0.084, 0.079), (0.127, 0.066, 0.072),
        (0.127, -0.059, 0.036), (0.122, -0.081, 0.021), (0.110, -0.091, 0.011),
    )
    wall_rings = []
    for i, (x, y, top) in enumerate(wall_path):
        last = wall_path[max(0, i - 1)]
        after = wall_path[min(i + 1, len(wall_path) - 1)]
        dx, dy = after[0] - last[0], after[1] - last[1]
        length = (dx * dx + dy * dy) ** 0.5
        across_x, across_y = 0.0019 * dy / length, -0.0019 * dx / length
        low = 0.0034 + (y + 0.103) / 0.206 * 0.012
        wall_rings.append(((x + across_x, y + across_y, low), (x - across_x, y - across_y, low),
                           (x - across_x, y - across_y, top), (x + across_x, y + across_y, top)))
    wall = ring_surface('簸箕_两侧与后部连续挡边', wall_rings, [shell], caps=(True, True))
    for part in (body, wall):
        bevel = part.modifiers.new('模具圆边', 'BEVEL')
        bevel.width, bevel.segments = 0.0010, 3
        part.modifiers.new('注塑边缘法线', 'WEIGHTED_NORMAL')
    parts = [
        body, wall,
        rounded_box('簸箕_贴地软胶前唇', (0, -0.104, 0.0026), (0.224, 0.0135, 0.0052), 0.00235, seal),
        rounded_box('簸箕_底部后跟', (0, 0.071, 0.007), (0.172, 0.034, 0.014), 0.0045, shell),
        rounded_box('簸箕_后向承托座', (0, 0.075, 0.047), (0.058, 0.033, 0.070), 0.009, shell),
        rod('簸箕_横向铆钉', (-0.032, 0.074, 0.066), (0.032, 0.074, 0.066), 0.0052, steel),
        rod('簸箕_立式长柄', (0, 0.075, 0.053), (0, 0.093, 0.790), 0.011, aluminum),
        rod('簸箕_闭口手柄外套', (0, 0.090, 0.691), (0, 0.093, 0.796), 0.0145, seal),
    ]
    for x in (-0.105, 0.105):
        parts.append(cylinder('簸箕_两侧后脚', (x, 0.066, 0.0062), 0.011, 0.0124, seal, vertices=32))
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'laundry-and-desk/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'writing-and-floor-care/house.blend')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    desk = scene.objects['A183']
    desk_top = max(top_of(desk, part) for part in desk.instance_collection.all_objects if part.type == 'MESH')
    place_new('A255', ballpoint_pen(), (5.916, 9.392, desk_top), pi / 2 - 0.11)
    scene_camera(scene, 'dining-window-ballpoint', (5.90, 9.165, desk_top + 0.165),
                 (5.916, 9.392, desk_top + 0.008), 53)
    place_new('A256', dustpan(), (4.748, 3.582, FLOOR_TOP), 0.06)
    scene_camera(scene, 'utility-long-handled-dustpan', (5.45, 3.45, FLOOR_TOP + 0.96),
                 (4.748, 3.582, FLOOR_TOP + 0.33), 34)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
