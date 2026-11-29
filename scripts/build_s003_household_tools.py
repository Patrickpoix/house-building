"""制作家政维护首款，并在折叠台及家政门上复核使用尺度。"""

import argparse
from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_baking_and_serving import ANGLES, align, rounded_outline
from build_s003_bedroom import STAGES
from build_s003_cooktop import scene_camera
from build_s003_home_essentials import top_of
from build_s003_kitchen_storage import print_mark
from build_s003_laundry_and_desk import bore
from build_s003_lived_in import ring_surface
from build_s003_living import cylinder, mesh_object, place_new, room_material


TAPE, DRIVER, STOP = 'A285', 'A286', 'A287'
HOOK_Y = -0.119
EXIT_Y = -0.025
TAPE_WIDTH = 0.013
STOP_SLOPE = 0.24


def profiled_part(name, rings, materials, axis):
    part = ring_surface(name, rings, materials, caps=(True, True))
    u, v = [index for index in range(3) if index != axis]
    for face in list(part.data.polygons)[-2:]:
        for index in face.loop_indices:
            point = part.data.vertices[part.data.loops[index].vertex_index].co
            part.data.uv_layers.active.data[index].uv = (0.5 + point[u] * 6, 0.5 + point[v] * 6)
    return part


def tape_height(x, y):
    return 0.0064 + 0.028 * (y - HOOK_Y) + 0.00135 * (2 * x / TAPE_WIDTH) ** 2


def tape_measure():
    shell = room_material('卷尺_耐冲击陶土红ABS', (0.42, 0.138, 0.076), 0.46)
    rubber = room_material('卷尺_深灰弹性包边', (0.040, 0.048, 0.045), 0.71)
    blade = room_material('卷尺_柔黄烤漆弹簧钢', (0.76, 0.58, 0.21), 0.39, 0.12)
    steel = room_material('卷尺_不锈钢尺钩与夹簧', (0.51, 0.54, 0.54), 0.32, 0.97)
    ink = room_material('卷尺_黑色刻印', (0.033, 0.028, 0.021), 0.63)
    badge = room_material('卷尺_暖白铭牌', (0.75, 0.69, 0.56), 0.53)

    def casing(name, spec, material):
        return profiled_part(name, [[(x, y, height + 0.0325) for y, height in rounded_outline(w, h, r)]
                                    for x, w, h, r in spec], [material], 0)

    band = casing('卷尺_缓冲中圈', ((-0.013, 0.062, 0.063, 0.017), (-0.0116, 0.066, 0.065, 0.018),
                                  (0.0116, 0.066, 0.065, 0.018), (0.013, 0.062, 0.063, 0.017)), rubber)
    opening = rounded_box('卷尺_尺口切体', (0, -0.031, 0.0095), (0.0165, 0.024, 0.0068), 0.0012, rubber)
    bore(band, opening)
    front = casing('卷尺_圆角铭牌侧壳', ((0.0105, 0.060, 0.061, 0.017), (0.014, 0.061, 0.061, 0.017),
                                          (0.0160, 0.058, 0.057, 0.016)), shell)
    back = casing('卷尺_圆角背壳', ((-0.0160, 0.058, 0.057, 0.016), (-0.014, 0.061, 0.061, 0.017),
                                    (-0.0105, 0.060, 0.061, 0.017)), shell)
    badge_disc = cylinder('卷尺_圆形平嵌标牌', (0.0161, 0.001, 0.033), 0.019, 0.00055, rubber, vertices=64)
    badge_disc.rotation_euler.y = pi / 2
    caption = print_mark('卷尺_三米标牌', '3 m', (0, 0, 0), 0.0095, badge)
    align([caption], Matrix.Translation((0.0164, 0.001, 0.0325)) @ Matrix.Rotation(pi / 2, 4, 'Y')
          @ Matrix.Rotation(pi / 2, 4, 'Z'))
    lock = rounded_box('卷尺_可独立选择的推止键', (0, -0.0295, 0.035), (0.015, 0.010, 0.022), 0.0026, shell)
    knurls = [rounded_box('卷尺_推键防滑筋', (0, -0.0342, z), (0.0105, 0.0018, 0.0012), 0.00055, rubber)
              for z in (0.0315, 0.0355, 0.0395)]
    clip = rounded_box('卷尺_弹簧腰夹', (-0.020, 0.004, 0.030), (0.0014, 0.015, 0.033), 0.0006, steel)
    clip.rotation_euler.y = 0.13
    clip_top = rounded_box('卷尺_腰夹折弯固定段', (-0.018, 0.004, 0.045), (0.0055, 0.015, 0.005), 0.001, steel)
    clip_screw = cylinder('卷尺_腰夹铆点', (-0.021, 0.004, 0.045), 0.0026, 0.0010, steel, vertices=24)
    clip_screw.rotation_euler.y = -pi / 2

    cross = [-TAPE_WIDTH / 2 + TAPE_WIDTH * i / 24 for i in range(25)]
    rings = [[(x, y, tape_height(x, y) + layer) for x, layer in
              [*((x, 0) for x in cross), *((x, -0.00027) for x in reversed(cross))]]
             for y in (HOOK_Y, -0.110, -0.086, -0.062, -0.038, EXIT_Y)]
    strip = profiled_part('卷尺_弧拱钢尺带', rings, [blade], 1)
    # 尺钩内侧为读数零点。刻线贴合弧形尺带，长度按毫米、半厘米和厘米区分。
    vertices, faces = [], []
    for step in range(1, 88):
        y = HOOK_Y + step * 0.001
        for side in (-1, 1):
            edge = side * 0.0060
            inner = edge - side * (0.0030 if step % 10 == 0 else 0.0022 if step % 5 == 0 else 0.00135)
            start, end = sorted((edge, inner))
            face = [(x, v, tape_height(x, v) + 0.000055) for x, v in
                    ((start, y - 0.00008), (end, y - 0.00008), (end, y + 0.00008), (start, y + 0.00008))]
            faces.append(tuple(range(len(vertices), len(vertices) + 4)))
            vertices.extend(face)
    markings = mesh_object('卷尺_双边公制毫米刻线', vertices, faces, [ink])
    uv = markings.data.uv_layers.new(name='刻线UV')
    for loop in markings.data.loops:
        x, y, _ = vertices[loop.vertex_index]
        uv.data[loop.index].uv = (x / TAPE_WIDTH + 0.5, (y - HOOK_Y) / (EXIT_Y - HOOK_Y))
    digits = [print_mark('卷尺_厘米数字', str(i), (0, HOOK_Y + i * 0.01, tape_height(0, HOOK_Y + i * 0.01) + 0.00030),
                         0.0036, ink) for i in range(1, 9)]
    hook = rounded_box('卷尺_滑动零位尺钩', (0, HOOK_Y - 0.00055, 0.0036), (0.017, 0.0011, 0.0072), 0.00050, steel)
    tang = rounded_box('卷尺_尺钩铆接舌', (0, HOOK_Y + 0.0035, 0.00715), (0.0095, 0.0085, 0.00135), 0.00055, steel)
    pins = [cylinder('卷尺_滑钩铆钉', (0, y, 0.0080), 0.0011, 0.00058, steel, vertices=24)
            for y in (HOOK_Y + 0.0026, HOOK_Y + 0.0057)]
    return [band, front, back, badge_disc, caption, lock, *knurls, clip, clip_top, clip_screw,
            strip, markings, *digits, hook, tang, *pins]


def screwdriver():
    tpe = room_material('螺丝批_黛绿弹性握面', (0.073, 0.185, 0.163), 0.62)
    nylon = room_material('螺丝批_注塑硬核', (0.046, 0.052, 0.047), 0.46)
    brass = room_material('螺丝批_护套色环', (0.59, 0.31, 0.109), 0.51)
    steel = room_material('螺丝批_铬钒钢杆', (0.52, 0.55, 0.55), 0.25, 0.96)
    tip = room_material('螺丝批_氧化十字批头', (0.18, 0.19, 0.17), 0.36, 0.90)
    cream = room_material('螺丝批_型号移印', (0.72, 0.70, 0.62), 0.66)
    profile = ((-0.1025, 0.0090, 0.0010), (-0.1012, 0.0130, 0.0016), (-0.0970, 0.0170, 0.0019),
               (-0.0890, 0.0179, 0.0011), (-0.0770, 0.0173, 0.0015), (-0.0670, 0.0182, 0.00165),
               (-0.0560, 0.0178, 0.00175), (-0.0460, 0.0160, 0.00160), (-0.0360, 0.0134, 0.00125),
               (-0.0270, 0.0110, 0.00095), (-0.0180, 0.0107, 0.00075), (-0.0130, 0.0097, 0.0005),
               (-0.0090, 0.0081, 0.00015), (-0.0040, 0.0075, 0), (-0.0010, 0.0069, 0))
    angles = ANGLES[::2]
    grip = profiled_part('螺丝批_双料防滚花瓣握柄', [[(x, (r + lobe * cos(3 * a)) * cos(a),
                                                           (r + lobe * cos(3 * a)) * sin(a))
                                                          for a in angles] for x, r, lobe in profile],
                         [tpe, nylon, brass], 0)
    for face in grip.data.polygons:
        row, col = divmod(face.index, len(angles))
        if row in (0, 1, 2, 12) or len(face.vertices) != 4 or cos(3 * angles[col]) < -0.50:
            face.material_index = 1
        if row == 13:
            face.material_index = 2
    shaft_outline = ((0.000, 0.0030, 0), (0.090, 0.0030, 0), (0.094, 0.0030, 0.00138),
                     (0.097, 0.00262, 0.00155), (0.1018, 0.00163, 0.00128), (0.1025, 0.00142, 0.0011))
    # 四槽随轴向收窄，端头断面保持 PH2 的实体十字轮廓。
    rod_rings = []
    for x, radius, groove in shaft_outline:
        row = []
        for angle in angles:
            r = radius - groove * abs(sin(2 * angle)) ** 1.25
            row.append((x, r * cos(angle), r * sin(angle)))
        rod_rings.append(row)
    shaft = profiled_part('螺丝批_连贯钢杆与十字端头', rod_rings, [steel, tip], 0)
    for face in shaft.data.polygons:
        if face.index >= 2 * len(angles) and face.index != len(shaft.data.polygons) - 2:
            face.material_index = 1
    label = print_mark('螺丝批_端盖规格', 'PH2', (0, 0, 0), 0.0052, cream)
    align([label], Matrix.Translation((-0.10255, 0, 0)) @ Matrix.Rotation(-pi / 2, 4, 'Y'))
    parts = [grip, shaft, label]
    # 取后握柄和批头各自的最低点求落台姿态，避免出现悬空的尖端。
    lo, hi = 0.0, 0.15
    for _ in range(24):
        tilt = (lo + hi) / 2
        turn = Matrix.Rotation(tilt, 4, 'Y')
        heel = min((turn @ v.co).z for v in grip.data.vertices)
        point = min((turn @ v.co).z for v in shaft.data.vertices)
        if heel < point:
            lo = tilt
        else:
            hi = tilt
    tilt = (lo + hi) / 2
    turn = Matrix.Rotation(tilt, 4, 'Y')
    ground = min((turn @ v.co).z for part in (grip, shaft) for v in part.data.vertices)
    align(parts, Matrix.Translation((0, 0, -ground)) @ turn)
    return parts


def door_wedge():
    body = room_material('门挡_深赤陶橡胶', (0.275, 0.091, 0.056), 0.75)
    tread = room_material('门挡_纹槽内侧', (0.18, 0.059, 0.041), 0.83)
    # 底面连续，坡顶先起坡，再在末端回收。分段压纹与主体同一橡胶。
    sections = ((-0.060, 0.028, 0.0025), (-0.058, 0.031, 0.0030), (-0.050, 0.035, 0.0049),
                (-0.026, 0.036, 0.0107), (0.002, 0.036, 0.0174), (0.028, 0.036, 0.0236),
                (0.047, 0.036, 0.0282), (0.057, 0.035, 0.0276), (0.060, 0.031, 0.0258))
    core = profiled_part('门挡_橡胶楔体', [[(x, y, h + z / 2)
                                        for x, h in reversed(rounded_outline(w, z, min(z * 0.22, 0.002)))]
                                       for y, w, z in sections], [body], 1)
    ridges = []
    for i in range(8):
        y = 0.005 + i * 0.0052
        width = 0.0305 - 0.004 * (i / 7) ** 2
        z = 0.01692 + STOP_SLOPE * y
        ribs = rounded_box('门挡_横向薄止滑筋', (0, y, z + 0.00072), (width, 0.00185, 0.00170), 0.00080, body)
        ribs.rotation_euler.x = 0.2355
        ridges.append(ribs)
    # 两条细浅槽只切背面，便于用指尖提走门挡。
    for x in (-0.008, 0.008):
        bore(core, rounded_box('门挡_背部取握凹槽切体', (x, 0.0605, 0.015),
                               (0.004, 0.005, 0.011), 0.0015, tread))
    return [core, *ridges]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'kitchen-prep-tools/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'household-tools/house.blend')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    folding = scene.objects['A117']
    z = top_of(folding, folding.instance_collection.all_objects['家政柜_连续折叠台面'])
    place_new(TAPE, tape_measure(), (5.048, 2.775, z), 0.16)
    place_new(DRIVER, screwdriver(), (5.342, 2.701, z), -0.11)
    scene_camera(scene, 'utility-tape-measure', (5.335, 2.686, 1.213), (5.050, 2.724, z + 0.026), 63)
    scene_camera(scene, 'utility-phillips-screwdriver', (5.245, 2.520, 1.195), (5.335, 2.702, z + 0.012), 44)
    door = scene.objects['A185_家政门']
    leaf = door.instance_collection.all_objects['湿区门_四边铝合金扇框_横边']
    points = [door.matrix_world @ leaf.matrix_world @ Vector(p) for p in leaf.bound_box]
    outside_x = max(p.x for p in points)
    free_end_y = max(p.y for p in points)
    y = free_end_y - 0.145
    floor = scene.objects['STUDY_起居餐厨木地板']
    local = floor.matrix_world.inverted()
    mesh = floor.evaluated_get(bpy.context.evaluated_depsgraph_get())
    hit, point, *_ = mesh.ray_cast(local @ Vector((outside_x + 0.03, y, 0.017)),
                                  local.to_3x3() @ Vector((0, 0, -1)))
    if not hit:
        raise RuntimeError('家政门边找不到地面')
    floor_z = (floor.matrix_world @ point).z
    # 厚端朝走廊，薄端伸到门底，橡胶坡顶在门外侧铝框处承托。
    contact_y = (min(p.z for p in points) - floor_z - 0.01692) / STOP_SLOPE
    x = outside_x - contact_y
    place_new(STOP, door_wedge(), (x, y, floor_z), -pi / 2)
    scene_camera(scene, 'utility-rubber-doorstop', (x + 0.39, y + 0.30, floor_z + 0.27), (x, y, floor_z + 0.020), 56)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
