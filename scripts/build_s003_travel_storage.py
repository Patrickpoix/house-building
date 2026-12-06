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
from build_s003_living import LIBRARY, cylinder, mesh_object, own_collection, place_new, room_material, write_asset_package


CASE = 'A257'


def shell_half(front, center, material):
    face = ((.344, .467, .054, .092), (.333, .453, .054, .101), (.315, .431, .052, .109),
            (.290, .405, .052, .113), (.251, .355, .045, .1158), (.212, .302, .040, .11712),
            (.173, .247, .033, .11775), (.132, .191, .029, .11806), (.092, .133, .022, .11817),
            (.054, .079, .015, .11821), (.025, .037, .007, .11822), (.007, .010, .002, .11822))
    throat = ((.345, .474, .052, .012), (.347, .476, .052, .008),
              (.353, .483, .054, .008), (.355, .486, .055, .015), (.354, .484, .056, .061))
    thickness = .00235
    inner = [(w * .985, h * .989, r * .987, depth - thickness) for w, h, r, depth in reversed(face)]
    sign = -1 if front else 1
    rings = [[(x, sign * depth, center + z) for x, z, _ in rounded_rectangle(width, height, 0, radius, 20)]
             for width, height, radius, depth in (*inner, *throat, *face)]
    if not front:
        rings.reverse()
    return ring_surface('登机箱_连续曲面前壳' if front else '登机箱_连续曲面后壳',
                        rings, [material], caps=(True, True))


def carry_on():
    body = room_material('登机箱_淤蓝缎面聚碳酸酯', (.094, .156, .169), .42)
    lips = room_material('登机箱_矿灰包边', (.054, .071, .071), .59)
    rubber = room_material('登机箱_炭灰轮胎与握把', (.036, .046, .044), .67)
    nylon = room_material('登机箱_深灰拉链带', (.048, .060, .061), .81)
    nylon_teeth = room_material('登机箱_注塑链齿', (.076, .091, .092), .47)
    steel = room_material('登机箱_缎面五金', (0.48, 0.50, 0.48), 0.31, 0.77)
    pull = room_material('登机箱_低亮灰铝拉片', (.20, .244, .246), .42, .69)
    mid = 0.286
    parts = [shell_half(True, mid, body), shell_half(False, mid, body)]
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
                                  (0.015, 0.012, 0.0066), 0.0024, pull),
                      tube('登机箱_带孔拉片',
                           [(x, 0, .536), (x + half * .004, -.009, .537),
                            (x + half * .013, -.017, .536), (x + half * .018, -.013, .536),
                            (x + half * .015, -.006, .536), (x + half * .006, 0, .536),
                            (x, 0, .536)], .00155, pull, 12)))
    handle = [(-0.069, -0.048, 0.518), (-0.065, -0.048, 0.533), (-0.057, -0.048, 0.544),
              (-0.044, -0.048, 0.548), (0.044, -0.048, 0.548), (0.057, -0.048, 0.544),
              (0.065, -0.048, 0.533), (0.069, -0.048, 0.518)]
    parts.append(tube('登机箱_承重提把', handle, 0.0087, rubber, 20))
    side_grip = [(.166, -.059, .216), (.178, -.059, .219), (.189, -.059, .232),
                 (.192, -.059, .250), (.192, -.059, .319), (.189, -.059, .337),
                 (.178, -.059, .350), (.166, -.059, .353)]
    parts.append(tube('登机箱_贴壳侧向提把', side_grip, .0072, rubber, 20))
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
    parser.add_argument('--case-candidate', type=Path, help='在正式库外输出登机箱候选')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.case_candidate:
        directory = args.case_candidate.resolve()
        if directory.name != CASE or directory.is_relative_to(LIBRARY):
            parser.error(f'请在正式库之外指定 {CASE} 目录')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(CASE, carry_on(), (0, 0, 0)), directory)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    floor = scene.objects[BEDROOM_FLOOR]
    level = max((floor.matrix_world @ Vector(corner)).z for corner in floor.bound_box)
    place_new(CASE, carry_on(), (3.733, 2.885, level), -pi / 2 + 0.13)
    scene_camera(scene, 'bedroom-carry-on', (2.65, 2.55, 0.83), (3.733, 2.885, 0.285), 42)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
