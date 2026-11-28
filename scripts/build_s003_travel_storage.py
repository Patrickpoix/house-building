"""制作带双列万向轮和伸缩拉杆的登机箱。"""

import argparse
from math import pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bedroom import BEDROOM_FLOOR, STAGES
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import rod
from build_s003_lived_in import ring_surface
from build_s003_living import cylinder, mesh_object, place_new, room_material


def carry_on():
    body = room_material('登机箱_矿蓝色微砂聚碳酸酯', (0.114, 0.185, 0.224), 0.51, 0.12)
    lips = room_material('登机箱_石墨包边', (0.038, 0.043, 0.042), 0.65)
    rubber = room_material('登机箱_炭灰轮胎与握把', (0.041, 0.043, 0.039), 0.72)
    nylon = room_material('登机箱_深灰拉链带', (0.066, 0.074, 0.077), 0.81)
    nylon_teeth = room_material('登机箱_注塑链齿', (0.137, 0.145, 0.150), 0.46)
    steel = room_material('登机箱_缎面五金', (0.48, 0.50, 0.48), 0.31, 0.77)
    mid = 0.286
    profile = (
        (0.306, 0.423, 0.048, 0.106), (0.319, 0.438, 0.048, 0.103),
        (0.331, 0.455, 0.052, 0.092), (0.344, 0.471, 0.053, 0.064),
        (0.345, 0.474, 0.051, 0.013), (0.347, 0.476, 0.051, 0.008),
        (0.353, 0.483, 0.054, 0.008), (0.355, 0.486, 0.055, 0.015),
        (0.354, 0.485, 0.056, 0.068), (0.342, 0.468, 0.056, 0.096),
        (0.327, 0.448, 0.056, 0.106), (0.301, 0.418, 0.052, 0.112),
    )
    parts = []
    for front in (True, False):
        depth_sign = -1 if front else 1
        sections = profile if front else reversed(profile)
        rings = [[(x, depth_sign * depth, mid + z)
                  for x, z, _ in rounded_rectangle(width, height, 0, radius, 15)]
                 for width, height, radius, depth in sections]
        parts.append(ring_surface('登机箱_独立前壳' if front else '登机箱_独立后壳', rings, [body],
                                  caps=(True, True)))
        for x in (-0.100, -0.050, 0.0, 0.050, 0.100):
            length = 0.278 + (0.100 - abs(x)) * 0.65
            parts.append(rounded_box('登机箱_加强壳筋', (x, depth_sign * 0.111, mid),
                                     (0.0136, 0.009, length), 0.0041, body))
    path = [(x, mid + z) for x, z, _ in rounded_rectangle(0.353, 0.484, 0, 0.053, 13)]
    path.append(path[0])
    for y, radius, material in ((-0.008, 0.00325, lips), (0.008, 0.00325, lips), (0, 0.0066, nylon)):
        parts.append(tube('登机箱_围边与闭合拉链带', [(x, y, z) for x, z in path], radius, material))
    tooth_vertices, tooth_faces = [], []
    for (xa, za), (xb, zb) in zip(path, path[1:]):
        direction = Vector((xb - xa, 0, zb - za))
        length = direction.length
        steps = max(1, round(length / 0.0044))
        tangent = direction.normalized()
        normal = Vector((tangent.z, 0, -tangent.x))
        for i in range(steps):
            center = Vector((xa, 0, za)) + (i + 0.5) / steps * direction + 0.0058 * normal
            first = len(tooth_vertices)
            tooth_vertices.extend(center + s * tangent * 0.00138 + Vector((0, u * 0.0027, 0))
                                  + v * normal * 0.00095
                                  for s, u, v in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
                                                  (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)))
            tooth_faces.extend(tuple(first + j for j in reversed(face)) for face in
                               ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                                (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)))
    teeth = mesh_object('登机箱_逐齿拉链', tooth_vertices, tooth_faces, [nylon_teeth])
    uv = teeth.data.uv_layers.new(name='逐齿UV')
    for face in teeth.data.polygons:
        for loop, coord in zip(face.loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))):
            uv.data[loop].uv = coord
    bevel = teeth.modifiers.new('链齿小倒圆', 'BEVEL')
    bevel.width, bevel.segments = 0.00038, 2
    parts.append(teeth)
    for x in (-0.098, 0.098):
        half = 1 if x > 0 else -1
        parts.extend((rounded_box('登机箱_闭合拉链滑块', (x, 0, 0.533),
                                  (0.015, 0.012, 0.0066), 0.0024, steel),
                      tube('登机箱_带孔拉片',
                           [(x, 0, 0.536), (x, 0, 0.546), (x + half * 0.005, 0, 0.552),
                            (x + half * 0.011, 0, 0.549), (x + half * 0.012, 0, 0.542),
                            (x + half * 0.008, 0, 0.535), (x, 0, 0.536)], 0.0018, steel, 12)))
    handle = [(-0.069, -0.048, 0.518), (-0.065, -0.048, 0.533), (-0.057, -0.048, 0.544),
              (-0.044, -0.048, 0.548), (0.044, -0.048, 0.548), (0.057, -0.048, 0.544),
              (0.065, -0.048, 0.533), (0.069, -0.048, 0.518)]
    parts.append(tube('登机箱_承重提把', handle, 0.0087, rubber, 20))
    parts.append(rounded_box('登机箱_收拢拉杆手柄', (0, 0.071, 0.537),
                             (0.124, 0.028, 0.016), 0.007, lips))
    parts.append(rounded_box('登机箱_拉杆释放按键', (0, 0.071, 0.5454),
                             (0.027, 0.012, 0.0027), 0.0012, steel))
    for x in (-0.050, 0.050):
        parts.append(rod('登机箱_套管内侧拉杆', (x, 0.071, 0.512), (x, 0.071, 0.534), 0.0046, steel))
    for y in (-0.072, 0.072):
        for x in (-0.128, 0.128):
            parts.extend((
                rounded_box('登机箱_万向轮肩座', (x, y, 0.047), (0.047, 0.047, 0.025), 0.009, lips),
                cylinder('登机箱_独立旋转轴套', (x, y, 0.040), 0.011, 0.024, steel, vertices=40),
                rounded_box('登机箱_双轮轮架', (x, y, 0.026), (0.013, 0.020, 0.034), 0.0055, lips),
            ))
            for side in (-1, 1):
                axle_x = x + side * 0.0103
                parts.extend((
                    rod('登机箱_独立静音轮胎', (axle_x - 0.0042, y, 0.0215),
                        (axle_x + 0.0042, y, 0.0215), 0.0215, rubber),
                    rod('登机箱_轮侧盖', (axle_x + side * 0.0036, y, 0.0215),
                        (axle_x + side * 0.0047, y, 0.0215), 0.0137, lips),
                ))
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'writing-and-floor-care/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'travel-storage/house.blend')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    floor = scene.objects[BEDROOM_FLOOR]
    level = max((floor.matrix_world @ Vector(corner)).z for corner in floor.bound_box)
    place_new('A257', carry_on(), (3.733, 2.885, level), -pi / 2 + 0.13)
    scene_camera(scene, 'bedroom-carry-on', (2.65, 2.55, 0.83), (3.733, 2.885, 0.285), 42)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
