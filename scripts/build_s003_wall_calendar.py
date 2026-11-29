"""制作住宅入口侧墙的挂历，保留纸页、孔位与挂件。"""

import argparse
from calendar import Calendar
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s001_whitebox import WALLS
from build_s003_baking_and_serving import align
from build_s003_bedroom import STAGES
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_storage import print_mark
from build_s003_living import cylinder, mesh_object, place_new, room_material


ASSET = 'A289'
WIDTH, HEIGHT = 0.240, 0.318
BINDING_PITCH = 0.012
BINDING_CENTERS = [BINDING_PITCH * index for index in range(-9, 10)]
PAGE_FACE = -0.0058
PRINT_FACE = PAGE_FACE - 0.00006
YEAR, MONTH = 2027, 1


def surface(name, vertices, faces, material):
    obj = mesh_object(name, vertices, faces, [material])
    uv = obj.data.uv_layers.new(name='纸面UV')
    for loop in obj.data.loops:
        x, _, z = vertices[loop.vertex_index]
        uv.data[loop.index].uv = (0.5 + x / WIDTH, z / HEIGHT)
    return obj


def page_curl(x, z):
    return 0.0018 * max(0.0, x / (WIDTH / 2) + 0.22) ** 2 * max(0.0, 1 - z / 0.085) ** 2


def page(name, z_offset, face_y, thickness, material, top=HEIGHT):
    half_hole = 0.00175
    cuts = [-WIDTH / 2, *(x + side * half_hole for x in BINDING_CENTERS for side in (-1, 1)), WIDTH / 2]
    levels = (*(index * 0.005 for index in range(18)), 0.095, 0.155, 0.240, 0.292, 0.304, 0.310, top)
    vertices, faces = [], []
    for z in levels:
        for x in cuts:
            vertices.append((x, face_y - page_curl(x, z), z + z_offset))
    cols = len(cuts)
    holes_row = levels.index(0.304)
    for row in range(len(levels) - 1):
        for col in range(cols - 1):
            if row == holes_row and col % 2 == 1:
                continue
            first = row * cols + col
            faces.append((first, first + 1, first + cols + 1, first + cols))
    obj = surface(name, vertices, faces, material)
    shell = obj.modifiers.new('纸张与冲孔边厚度', 'SOLIDIFY')
    shell.thickness, shell.offset = thickness, -1
    return obj


def illustrated_hills(materials):
    # 套色版画沿地形轮廓叠印，线条从同一坐标系生成。
    left, right, low, high = -0.102, 0.102, 0.162, 0.248
    panels = [surface('挂历_版画本白底', [(left, PRINT_FACE, low), (right, PRINT_FACE, low),
                                         (right, PRINT_FACE, high), (left, PRINT_FACE, high)], [(0, 1, 2, 3)], materials[0])]
    points = 48
    for index, (base, amplitude, slope, color) in enumerate(((0.205, 0.013, -0.018, materials[1]),
              (0.190, 0.010, 0.022, materials[2]), (0.174, 0.0065, -0.012, materials[3]))):
        depth = PRINT_FACE - (index + 1) * 0.000012
        ridge = []
        for step in range(points + 1):
            s = step / points
            height = base + slope * (s - 0.5) + amplitude * (0.64 * sin(tau * s + index) + 0.36 * sin(2 * tau * s + index))
            ridge.append((left + s * (right - left), depth, height))
        vertices = [(left, depth, low), (right, depth, low), *reversed(ridge)]
        panels.append(surface('挂历_山脊套色', vertices, [tuple(range(len(vertices)))], color))
    sun = [(-0.047 + 0.0115 * cos(tau * i / 64), PRINT_FACE - 0.000014,
            0.229 + 0.0115 * sin(tau * i / 64)) for i in range(64)]
    panels.append(surface('挂历_朱砂色日轮', sun, [tuple(range(len(sun)))], materials[4]))
    return panels


def calendar_print(ink, accent):
    lettering = [print_mark('挂历_月份', 'JANUARY', (-0.052, 0.270, 0), 0.027, ink),
                 print_mark('挂历_年与月份索引', f'{YEAR} / {MONTH:02d}', (0.076, 0.270, 0), 0.011, accent)]
    column_step = 0.0284
    for column, weekday in enumerate(('MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN')):
        lettering.append(print_mark('挂历_星期', weekday, ((column - 3) * column_step, 0.140, 0),
                                    0.0088, accent if column >= 5 else ink))
    for row, week in enumerate(Calendar().monthdayscalendar(YEAR, MONTH)):
        for column, day in enumerate(week):
            if day:
                lettering.append(print_mark('挂历_日号', str(day), ((column - 3) * column_step, 0.118 - 0.0164 * row, 0),
                                            0.0106, accent if column >= 5 else ink))
    # 文字合并为单独印版，整张日历可换页，印刷保持矢量轮廓。
    bpy.ops.object.select_all(action='DESELECT')
    for obj in lettering:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = lettering[0]
    bpy.ops.object.join()
    align([lettering[0]], Matrix.Translation((0, PRINT_FACE, 0)) @ Matrix.Rotation(pi / 2, 4, 'X'))
    artwork = lettering[0]
    transform = artwork.matrix_world.copy()
    inverse = transform.inverted()
    for vertex in artwork.data.vertices:
        world = transform @ vertex.co
        world.y = PRINT_FACE - page_curl(world.x, world.z)
        vertex.co = inverse @ world
    artwork.name = '挂历_矢量印版'
    return artwork


def calendar_parts():
    kraft = room_material('挂历_高密牛皮背卡', (0.37, 0.283, 0.191), 0.86)
    paper = room_material('挂历_暖调无涂布纸', (0.76, 0.712, 0.604), 0.89)
    ink = room_material('挂历_炭灰油墨', (0.055, 0.079, 0.071), 0.85)
    accent = room_material('挂历_赭红油墨', (0.32, 0.117, 0.067), 0.84)
    metal = room_material('挂历_半哑黑钢丝', (0.059, 0.077, 0.072), 0.36, 0.78)
    colors = [room_material(f'挂历_版画色{index}', color, 0.89) for index, color in enumerate(
              ((0.61, 0.66, 0.54), (0.34, 0.43, 0.35), (0.20, 0.30, 0.25), (0.083, 0.175, 0.133)))]
    parts = [page('挂历_冲孔牛皮背卡', 0, -0.002, 0.0018, kraft, top=HEIGHT - 0.0005)]
    for index in range(11):
        parts.append(page('挂历_可翻页纸张', 0.00013 * sin(index), -0.00222 - 0.00030 * index, 0.00024, paper))
    parts.extend((page('挂历_一月印刷首页', 0, PAGE_FACE, 0.00029, paper), calendar_print(ink, accent)))
    parts.extend(illustrated_hills([*colors, accent]))
    radius = 0.0082
    wire_z = 0.3139
    for x in BINDING_CENTERS:
        points = [(x + 0.00115 * (j / 36 - 0.5), -0.0066 + radius * cos(tau * j / 36),
                   wire_z + radius * sin(tau * j / 36)) for j in range(37)]
        parts.append(tube('挂历_穿孔线圈', points, 0.00061, metal, sides=8))
    hook = [(-0.024, -0.0067, 0.3220), (-0.014, -0.0067, 0.3252), (-0.004, -0.0067, 0.332),
            (-0.0015, -0.0067, 0.334), (0.0015, -0.0067, 0.334), (0.004, -0.0067, 0.332),
            (0.014, -0.0067, 0.3252), (0.024, -0.0067, 0.3220)]
    parts.append(tube('挂历_独立钢丝挂耳', hook, 0.00079, metal, sides=12))
    # 纸背留出线圈空间，钉尾与墙面齐平，帽在挂耳外侧。
    align(parts, Matrix.Translation((0, -0.0025, 0)))
    shank = cylinder('挂历_挂钉杆', (0, -0.00525, 0.3323), 0.00105, 0.0105, metal, vertices=24)
    head = cylinder('挂历_挂钉帽', (0, -0.01075, 0.3323), 0.00255, 0.0014, metal, vertices=32)
    for part in (shank, head):
        part.rotation_euler.x = pi / 2
        parts.append(part)
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'bedside-sleep-mask/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'entry-wall-calendar/house.blend')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    _, _, wall, _, _, thickness, _ = next(spec for spec in WALLS if spec[0] == 'bath_east')
    east_face = wall + thickness / 2
    place_new(ASSET, calendar_parts(), (east_face, 2.15, 1.29), pi / 2)
    scene_camera(scene, 'entry-wall-calendar', (8.01, 1.99, 1.53), (east_face, 2.15, 1.455), 50)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
