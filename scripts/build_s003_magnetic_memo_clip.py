"""制作可换纸的冰箱磁吸弹簧夹，并按实际冰箱门板定位。"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_baking_and_serving import align, rounded_outline, turned
from build_s003_bedroom import STAGES
from build_s003_cooking_station import satin_steel
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import rod
from build_s003_kitchen_storage import print_mark
from build_s003_lived_in import ring_surface
from build_s003_living import mesh_object, place_new, room_material


ASSET = 'A293'
PIN_Y, PIN_Z = -0.0136, 0.0031
PAPER_WIDTH, PAPER_TOP, PAPER_BOTTOM = 0.087, -0.0125, -0.1385
PAPER_FACE, PAPER_THICKNESS = -0.00591, 0.00019


def paper_y(x, z):
    hang = max(0, 1 - (z - PAPER_BOTTOM) / 0.093)
    return PAPER_FACE - (0.0026 + 0.0035 * (0.5 + x / PAPER_WIDTH) ** 2) * hang ** 2


def shopping_note():
    stock = room_material('票据夹_纤维象牙白卡纸', (0.78, 0.74, 0.63), 0.89)
    ink = room_material('票据夹_石青印墨', (0.088, 0.138, 0.129), 0.82)
    accent = room_material('票据夹_赭色套印', (0.32, 0.12, 0.072), 0.85)
    columns, rows = 17, 41
    vertices = []
    for row in range(rows):
        z = PAPER_BOTTOM + (PAPER_TOP - PAPER_BOTTOM) * row / (rows - 1)
        for col in range(columns):
            x = PAPER_WIDTH * (col / (columns - 1) - 0.5)
            edge = 1 - 0.008 * sin(row / (rows - 1) * pi) ** 2
            vertices.append((x * edge, paper_y(x * edge, z), z))
    faces = []
    for row in range(rows - 1):
        for col in range(columns - 1):
            index = row * columns + col
            faces.append((index, index + 1, index + columns + 1, index + columns))
    note = mesh_object('票据夹_可替换弯曲采购单', vertices, faces, [stock])
    uv = note.data.uv_layers.new(name='纸张展开UV')
    for face in note.data.polygons:
        face.use_smooth = True
        for idx in face.loop_indices:
            row, col = divmod(note.data.loops[idx].vertex_index, columns)
            uv.data[idx].uv = (col / (columns - 1), row / (rows - 1))
    solid = note.modifiers.new('纸纤维层厚度', 'SOLIDIFY')
    solid.thickness, solid.offset = PAPER_THICKNESS, -1

    labels = [('MARKET LIST', 0, -0.043, 0.0087, accent), ('SATURDAY', 0, -0.055, 0.0041, ink)]
    labels.extend((value, -0.004, -0.070 - index * 0.011, 0.0055, ink)
                  for index, value in enumerate(('01   PEARS', '02   OATS', '03   BLACK TEA', '04   YOGURT')))
    artwork = [print_mark('票据夹_采购单印刷', label, (x, z, 0), size, material)
               for label, x, z, size, material in labels]
    bpy.ops.object.select_all(action='DESELECT')
    for part in artwork:
        part.select_set(True)
    imprint = artwork[0]
    bpy.context.view_layer.objects.active = imprint
    bpy.ops.object.join()
    align([imprint], Matrix.Translation((0, PAPER_FACE, 0)) @ Matrix.Rotation(pi / 2, 4, 'X'))
    world = imprint.matrix_world.copy()
    inverse = world.inverted()
    for vertex in imprint.data.vertices:
        point = world @ vertex.co
        point.y = paper_y(point.x, point.z) - 0.00008
        vertex.co = inverse @ point
    return [note, imprint]


def clip_parts():
    metal = satin_steel(ASSET)
    enamel = room_material('票据夹_暗砖红粉末喷涂', (0.35, 0.092, 0.053), 0.39, 0.12)
    magnet = room_material('票据夹_深铁氧体磁座', (0.053, 0.063, 0.059), 0.66)
    grip = room_material('票据夹_夹口缓冲垫', (0.111, 0.085, 0.072), 0.74)

    def arm(name, points, material):
        return ring_surface(name, [[(x, y + depth, z) for x, depth in rounded_outline(w, 0.0017, 0.00072)]
                            for z, y, w in points], [material], caps=(True, True))

    parts = [rounded_box('票据夹_独立铁氧体磁座', (0, -0.00145, 0.001),
                         (0.030, 0.0029, 0.032), 0.00130, magnet),
             arm('票据夹_冲弯固定夹臂', ((-0.0185,-0.0037,0.032), (-0.016,-0.0039,0.036),
                 (-0.010,-0.0038,0.036), (0,-0.0034,0.033), (0.012,-0.0034,0.032),
                 (0.017,-0.0040,0.029)), metal),
             arm('票据夹_红色弹动压臂', ((-0.0185,-0.00745,0.032), (-0.016,-0.0076,0.036),
                 (-0.013,-0.0090,0.036), (-0.008,-0.0121,0.034), (-0.001,-0.0182,0.033),
                 (0.006,-0.0217,0.032), (0.013,-0.0231,0.032), (0.0175,-0.0226,0.029)), enamel)]
    for y, depth in ((PAPER_FACE - 0.00052, 0.00104), (PAPER_FACE + PAPER_THICKNESS + 0.00055, 0.00110)):
        parts.append(rounded_box('票据夹_纸张防滑颚垫', (0, y, -0.0159),
                                 (0.031, depth, 0.0039), 0.00035, grip))
    parts.append(rod('票据夹_贯通铰销', (-0.0188, PIN_Y, PIN_Z), (0.0188, PIN_Y, PIN_Z), 0.00120, metal))
    for side in (-1, 1):
        parts.append(rod('票据夹_铆托端帽', (side * 0.0180, PIN_Y, PIN_Z),
                         (side * 0.0195, PIN_Y, PIN_Z), 0.00180, metal))
        for y, x, material in ((-0.0045, side * 0.0101, metal), (-0.0217, side * 0.0144, enamel)):
            ear = turned('票据夹_贯通销孔耳片', ((0.00128,-0.0018),(0.0034,-0.0018),
                        (0.0041,-0.0012),(0.0041,0.0012),(0.0034,0.0018),(0.00128,0.0018)), material, hollow=True)
            ear.location = (x, PIN_Y, PIN_Z)
            ear.rotation_euler.y = pi / 2
            mount = rounded_box('票据夹_耳片折弯托脚', (x, (y + PIN_Y) / 2, PIN_Z + 0.00264),
                                 (0.0032, abs(y - PIN_Y) + 0.0008, 0.00240), 0.00102, material)
            parts.extend((ear, mount))
    spin = [(0.00106 * (index / 28 - 3.0), PIN_Y + 0.00255 * cos(tau * index / 28),
             PIN_Z + 0.00255 * sin(tau * index / 28)) for index in range(169)]
    spring = [(-0.00318, -0.0041, 0.0101), (-0.00318, -0.0073, 0.0062),
              *spin, (0.0044, -0.0175, 0.0072), (0.0055, -0.0218, 0.0110)]
    parts.append(tube('票据夹_六匝扭簧与支腿', spring, 0.00042, metal, 10))
    return [*parts, *shopping_note()]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'entry-open-organizer/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'refrigerator-memo-clip/house.blend')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    fridge = scene.objects['A171']
    panel = next(obj for obj in fridge.instance_collection.all_objects
                 if obj.name.startswith('冰箱_独立烤漆门') and obj.parent.name.startswith('冰箱_2号门'))
    bpy.context.view_layer.update()
    world = fridge.matrix_world @ panel.matrix_world
    inverse = world.inverted()
    x, z = fridge.location.x - 0.078, 1.398
    hit, point, *_ = panel.evaluated_get(bpy.context.evaluated_depsgraph_get()).ray_cast(
        inverse @ Vector((x, fridge.location.y - 0.5, z)), inverse.to_3x3() @ Vector((0, 1, 0)))
    if not hit:
        raise RuntimeError('票据夹安装点未找到冰箱上门面板')
    anchor = world @ point
    place_new(ASSET, clip_parts(), anchor)
    scene_camera(scene, 'kitchen-magnetic-memo-clip', (x + 0.31, anchor.y - 0.67, z + 0.075),
                 (x + 0.035, anchor.y - 0.003, z - 0.062), 57)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
