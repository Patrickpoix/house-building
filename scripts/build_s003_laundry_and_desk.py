"""制作弹簧晾衣夹和双键无线鼠标。"""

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
from build_s003_home_essentials import top_of
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import rod
from build_s003_lived_in import ring_surface
from build_s003_living import cylinder, mesh_object, place_new, room_material


def clothespin():
    shell = room_material('晾衣夹_灰绿色注塑', (0.154, 0.266, 0.237), 0.60)
    steel = room_material('晾衣夹_镀锌弹簧钢', (0.48, 0.51, 0.48), 0.34, 0.84)
    # 夹口外沿、织物接触齿和中央的弹簧窝共用一条注塑剖面。
    outline = (
        (-0.039, 0.013), (-0.038, 0.018), (-0.032, 0.021), (-0.017, 0.019),
        (0.002, 0.020), (0.022, 0.024), (0.037, 0.025), (0.040, 0.022),
        (0.038, 0.017), (0.030, 0.018), (0.017, 0.017), (0.007, 0.016),
        (0.003, 0.018), (-0.003, 0.0176), (-0.008, 0.014), (-0.016, 0.013),
        (-0.019, 0.01225), (-0.023, 0.013), (-0.027, 0.01225), (-0.031, 0.013),
        (-0.035, 0.01225),
    )
    parts = []
    for upper in (True, False):
        profile = [(y, z + 0.00055) for y, z in outline]
        if not upper:
            profile = [(y, 0.02555 - z) for y, z in reversed(profile)]
        width = 0.0063
        count = len(profile)
        vertices = [(x, y, z) for x in (-width, width) for y, z in profile]
        faces = [tuple(range(count)), tuple(reversed(range(count, 2 * count)))]
        for i in range(count):
            next_index = (i + 1) % count
            faces.append((next_index, i, i + count, next_index + count))
        jaw = mesh_object('晾衣夹_上夹臂' if upper else '晾衣夹_下夹臂', vertices, faces, [shell])
        uv = jaw.data.uv_layers.new(name='注塑表面')
        for face in jaw.data.polygons:
            for loop in face.loop_indices:
                x, y, z = vertices[jaw.data.loops[loop].vertex_index]
                u = (x + width) / (2 * width) if abs(face.normal.x) < 0.5 else z / 0.026
                uv.data[loop].uv = (u, (y + 0.039) / 0.079)
        bevel = jaw.modifiers.new('模具分边倒圆', 'BEVEL')
        bevel.width, bevel.segments = 0.00060, 4
        jaw.modifiers.new('夹臂表面法线', 'WEIGHTED_NORMAL')
        parts.append(jaw)
        for y in (0.023, 0.027, 0.031, 0.035):
            z = 0.024 + 0.001 * (y - 0.022) / 0.015 + 0.00055
            if not upper:
                z = 0.02555 - z
            grip = rounded_box('晾衣夹_指腹防滑筋', (0, y, z + (0.00040 if upper else -0.00040)),
                               (0.0108, 0.00125, 0.0010), 0.00043, shell)
            parts.append(grip)
    radius = 0.0038
    coils = []
    for index in range(117):
        progress = index / 116
        angle = tau * 4.5 * progress
        coils.append((-0.0038 + 0.0076 * progress,
                      -0.0004 + radius * sin(angle), 0.01255 + radius * cos(angle)))
    parts.append(tube('晾衣夹_连续扭簧与入槽簧脚',
                      [(-0.0045, 0.018, 0.0178), (-0.0038, 0.008, 0.0168),
                       *coils, (0.0038, 0.008, 0.0083), (0.0045, 0.018, 0.0073)],
                      0.00069, steel, 12))
    # 夹子侧放，两个夹臂的平面能同时着地。
    resting = Matrix.Translation((-0.012775, 0, 0.0063)) @ Matrix.Rotation(pi / 2, 4, 'Y')
    bpy.context.view_layer.update()
    for part in parts:
        part.matrix_world = resting @ part.matrix_world
    return parts


def bore(piece, cutter):
    bpy.context.view_layer.objects.active = piece
    modifier = piece.modifiers.new('实切装配凹口', 'BOOLEAN')
    modifier.operation, modifier.object = 'DIFFERENCE', cutter
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def mouse():
    upper = room_material('鼠标_石苔色细砂外壳', (0.135, 0.196, 0.173), 0.48)
    base = room_material('鼠标_炭灰色底壳', (0.032, 0.041, 0.039), 0.58)
    foot = room_material('鼠标_石墨色滑脚', (0.063, 0.066, 0.065), 0.29)
    rubber = room_material('鼠标_滚轮软胶', (0.049, 0.058, 0.051), 0.73)
    lens = room_material('鼠标_深色光学窗', (0.051, 0.100, 0.095), 0.18, 0.22)
    angles = [tau * i / 96 for i in range(96)]

    def shell_rings(profile):
        rings = []
        for scale, height, dome in profile:
            ring = []
            for angle in angles:
                along = sin(angle)
                x = scale * cos(angle) * (0.032 + 0.0037 * along)
                y = 0.0575 * scale * along + (1 - scale) * 0.013
                z = height + 0.0070 * dome * along
                ring.append((x, y, z))
            rings.append(ring)
        return rings

    bottom = ring_surface('鼠标_分体底壳', shell_rings(
        ((0.92, 0.0017, 0), (0.968, 0.0033, 0), (0.988, 0.0062, 0), (0.985, 0.0087, 0))),
        [base], caps=(True, True))
    lid = ring_surface('鼠标_连续掌托与两侧按键面', shell_rings(
        ((0.981, 0.0091, 0), (1, 0.012, 0.04), (0.985, 0.016, 0.25),
         (0.932, 0.0216, 0.46), (0.83, 0.026, 0.68), (0.68, 0.031, 0.70),
         (0.48, 0.0348, 0.60), (0.28, 0.0372, 0.43), (0.13, 0.0383, 0.23),
         (0.027, 0.0387, 0.06))), [upper], caps=(True, True))
    bore(lid, rounded_box('滚轮凹口切体', (0, -0.031, 0.025), (0.0125, 0.0214, 0.034),
                          0.0032, base))
    bore(lid, rounded_box('双键前沿分线切体', (0, -0.053, 0.025), (0.00095, 0.025, 0.033),
                          0.00042, base))
    bore(bottom, cylinder('光学窗凹口切体', (0, -0.004, 0.002), 0.0061, 0.006, foot, vertices=40))
    parts = [
        bottom, lid,
        rounded_box('鼠标_内嵌滚轮框底', (0, -0.031, 0.011), (0.0123, 0.0212, 0.003), 0.001, base),
        rod('鼠标_独立橡胶滚轮', (-0.0046, -0.031, 0.0213), (0.0046, -0.031, 0.0213), 0.0091, rubber),
        cylinder('鼠标_凹入的光学窗', (0, -0.004, 0.0050), 0.0038, 0.0014, lens, vertices=40),
        rounded_box('鼠标_电池舱背盖', (0, 0.024, 0.0013), (0.032, 0.030, 0.0014), 0.006, base),
        rounded_box('鼠标_关机滑键', (0.012, -0.013, 0.0018), (0.004, 0.008, 0.0021), 0.0008, rubber),
    ]
    for y, width in ((-0.039, 0.029), (0.043, 0.028)):
        parts.append(rounded_box('鼠标_耐磨滑脚', (0, y, 0.00105),
                                 (width, 0.0088, 0.0021), 0.00103, foot))
    for index in range(32):
        angle = tau * index / 32
        y, z = -0.031 + 0.0090 * cos(angle), 0.0213 + 0.0090 * sin(angle)
        parts.append(rod('鼠标_滚轮防滑横纹', (-0.0038, y, z), (0.0038, y, z), 0.00032, rubber))
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'pantry-and-window-desk/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'laundry-and-desk/house.blend')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    folding = scene.objects['A117']
    folding_top = top_of(folding, folding.instance_collection.all_objects['家政柜_连续折叠台面'])
    desk = scene.objects['A183']
    desk_top = max(top_of(desk, part) for part in desk.instance_collection.all_objects if part.type == 'MESH')
    place_new('A253', clothespin(), (4.68, 2.94, folding_top), -0.32)
    scene_camera(scene, 'utility-clothespin', (4.83, 3.14, folding_top + 0.105),
                 (4.68, 2.94, folding_top + 0.008), 57)
    place_new('A254', mouse(), (6.155, 9.521, desk_top), 0.14)
    scene_camera(scene, 'dining-window-mouse', (6.30, 9.23, desk_top + 0.19),
                 (6.155, 9.521, desk_top + 0.026), 54)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
