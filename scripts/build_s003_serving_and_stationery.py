"""补齐盛饭、厨房擦拭和胶带裁切的首款资产。"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bedroom import STAGES
from build_s003_bookshelf_study import board, white_oak_material
from build_s003_cooktop import scene_camera
from build_s003_home_essentials import top_of
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import rod
from build_s003_laundry_and_desk import bore
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, cylinder, mesh_object, own_collection, place_new, room_material, write_asset_package
import texture_a019_study as textures


PADDLE, PAPER_TOWEL, TAPE_DISPENSER = 'A266', 'A267', 'A268'


def rice_paddle():
    resin = room_material('饭勺_奶白防粘聚丙烯', (0.78, 0.721, 0.62), 0.49)
    profile = ((-0.102, 0.005, 0.0050, 0.003), (-0.098, 0.010, 0.0050, 0.0048),
               (-0.086, 0.0115, 0.0052, 0.0051), (-0.057, 0.0101, 0.0058, 0.0053),
               (-0.031, 0.0085, 0.0073, 0.0046), (-0.008, 0.0103, 0.0085, 0.0035),
               (0.008, 0.0157, 0.0079, 0.0024), (0.024, 0.0231, 0.0068, 0.0021),
               (0.044, 0.0288, 0.0076, 0.0020), (0.064, 0.0313, 0.0096, 0.0018),
               (0.080, 0.029, 0.0120, 0.0016), (0.094, 0.020, 0.0155, 0.0013),
               (0.100, 0.0095, 0.0174, 0.0010), (0.102, 0.0025, 0.0178, 0.0006))
    angles = [tau * i / 96 for i in range(96)]
    rings = []
    for y, half_width, mid, thickness in profile:
        scoop = np.interp(y, (-0.01, 0.018, 0.05, 0.09, 0.102), (0, 0.002, 0.0058, 0.005, 0))
        rings.append([(half_width * cos(a), y, mid + scoop * cos(a)**2 - thickness * sin(a)) for a in angles])
    body = ring_surface('饭勺_椭圆浅凹勺口和连续握柄', rings, [resin], caps=(True, True))
    smooth = body.modifiers.new('平滑注塑转折', 'SUBSURF')
    smooth.levels = smooth.render_levels = 2
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.modifier_apply(modifier=smooth.name)
    bore(body, cylinder('饭勺_尾端挂孔切体', (0, -0.087, 0.006), 0.0033, 0.020, resin, vertices=48))
    bpy.context.view_layer.update()
    xy = np.asarray(profile)
    vertices, faces = [], []
    for row, y in enumerate(np.linspace(0.026, 0.088, 14)):
        half_width = np.interp(y, xy[:, 0], xy[:, 1])
        for column in range(-5, 6):
            x = (column + 0.5 * (row % 2)) * 0.0046
            if abs(x) > half_width * 0.84:
                continue
            hit, point, _, _ = body.ray_cast(Vector((x, y, 0.055)), Vector((0, 0, -1)))
            if not hit:
                raise RuntimeError('饭勺防粘点超出实际勺面')
            z = point.z - 0.00048
            first = len(vertices)
            points = (*[(0.00076 * cos(a), 0.00076 * sin(a), 0) for a in angles[::8]],
                      *[(0.00042 * cos(a), 0.00042 * sin(a), 0.0012) for a in angles[::8]])
            vertices.extend((x + dx, y + dy, z + dz) for dx, dy, dz in points)
            for i in range(12):
                a, b = first + i, first + (i + 1) % 12
                faces.append((a, b, b + 12, a + 12))
            faces.extend((tuple(reversed(range(first, first + 12))), tuple(range(first + 12, first + 24))))
    dots = mesh_object('饭勺_模压防粘凸点', vertices, faces, [resin])
    uv = dots.data.uv_layers.new(name='模压勺面')
    for loop in dots.data.loops:
        x, y, _ = vertices[loop.vertex_index]
        uv.data[loop.index].uv = (0.5 + x / 0.07, y / 0.102)
    # 微小脚垫让锅边使用时湿勺面可以架离台面。
    foot = rounded_box('饭勺_台面隔离支脚', (0, -0.035, 0.0025), (0.014, 0.012, 0.005), 0.0015, resin)
    return [body, dots, foot]


ROLL_BASE = .016
ROLL_TOP = .250
ROLL_RADIUS = .0614
CORE_INNER = .0215


def kitchen_paper_material(folder):
    paper = room_material('擦手纸_暖白细点压花纸', (.86, .837, .779), .78)
    n = textures.RESOLUTION
    coord = np.linspace(0, 1, n, endpoint=False, dtype=np.float32)
    u, v = coord[None, :] * 50, coord[:, None] * 30
    # 每 7.8 mm 一组交错细点，压花起伏限于纸材厚度。
    centered = ((u % 1) - .5)**2 + ((v % 1) - .5)**2
    offset = (((u + .5) % 1) - .5)**2 + (((v + .5) % 1) - .5)**2
    embossed = np.exp(-26 * centered) + np.exp(-26 * offset)
    dy, dx = np.gradient(embossed)
    normal = np.stack((.5 + dx * .96, .5 + dy * 1.58, np.ones_like(embossed)), axis=-1)
    pattern = textures.save_image('paper-emboss_Normal', normal, True, output=folder, pack=True)
    graph = paper.node_tree
    image = graph.nodes.new('ShaderNodeTexImage')
    image.image = pattern
    bump = graph.nodes.new('ShaderNodeNormalMap')
    bump.inputs['Strength'].default_value = .49
    graph.links.new(image.outputs['Color'], bump.inputs['Color'])
    graph.links.new(bump.outputs['Normal'], graph.nodes['Principled BSDF'].inputs['Normal'])
    return paper


def paper_tail(paper):
    detach = pi * 1.28
    radial = Vector((cos(detach), sin(detach)))
    tangent = Vector((-sin(detach), cos(detach)))
    # 起始端压进下层纸卷，露出的边从切线方向自然张开。
    wrap = []
    for step in range(26):
        t = step / 26
        angle = detach - .64 * (1 - t)
        radius = .06115 + .00040 * t*t*(3 - 2*t)
        wrap.append(Vector((radius * cos(angle), radius * sin(angle))))
    peel = [radial * (.06155 + .017*t**2 - .003*t**7) + tangent * (.041*t)
            for t in np.linspace(0, 1, 30)]
    path = [*wrap, *peel]
    distances = [0]
    for prev, point in zip(path, path[1:]):
        distances.append(distances[-1] + (point - prev).length)
    vertices = []
    height_rows = np.linspace(0, 1, 22)
    for v in height_rows:
        for i, point in enumerate(path):
            free = max(0, (i - len(wrap)) / (len(peel) - 1))
            offset = free**2 * (.0025 * (2*v - 1)**2)
            x, y = point + radial * offset
            z = ROLL_BASE + .0012 + v * (ROLL_TOP - ROLL_BASE - .0024) - free**2 * v * .0018
            vertices.append((x, y, z))
    count = len(path)
    faces = [(i, i+1, i+1+count, i+count) for i in range(count * (len(height_rows) - 1)) if i % count < count - 1]
    tail = mesh_object('擦手纸_连续卷出的柔弧纸端', vertices, faces, [paper])
    uv = tail.data.uv_layers.new(name='尾纸')
    for face in tail.data.polygons:
        face.use_smooth = True
        for loop_id in face.loop_indices:
            row, col = divmod(tail.data.loops[loop_id].vertex_index, count)
            uv.data[loop_id].uv = (distances[col] / (tau * ROLL_RADIUS) + (detach - .64) / tau, height_rows[row])
    tail.modifiers.new('纸端薄边', 'SOLIDIFY').thickness = .00028
    return tail


def kitchen_roll(folder=None):
    paper = kitchen_paper_material(folder or LIBRARY / PAPER_TOWEL)
    edge = room_material('擦手纸_层叠纸纤维断面', (.88, .852, .790), .88)
    kraft = room_material('擦手纸_原色牛皮纸芯', (.52, .395, .260), .86)
    oak, _ = white_oak_material('擦手纸架_浅油饰橡木', 'WoodUV')
    steel = room_material('擦手纸架_缎面暖灰不锈钢', (.53, .47, .38), .37, .92)
    pads = room_material('擦手纸架_内缩暖灰止滑底', (.06, .051, .042), .72)
    angles = [tau * i / 128 for i in range(128)]

    def rings(section):
        return [[(r * cos(angle), r * sin(angle), z) for angle in angles] for r, z in section]

    shoulder = ((.0237, ROLL_BASE), (.0598, ROLL_BASE), (.0612, ROLL_BASE + .0007),
                (ROLL_RADIUS, ROLL_BASE + .0018), (ROLL_RADIUS, ROLL_TOP - .0015), (.0611, ROLL_TOP - .0004),
                (.0604, ROLL_TOP))
    # 压缩纸层每约 .28 mm 出现一条细环，切面起伏仅微米级。
    layers = [(r, ROLL_TOP - .00007 * (i % 2)) for i, r in enumerate(np.linspace(.0601, .0238, 259))]
    section = (*shoulder, *layers)
    roll = ring_surface('擦手纸_细层纸卷', rings(section), [edge, paper], closed_rows=True)
    for face in roll.data.polygons:
        row = face.index // len(angles)
        if row == 3:
            face.material_index = 1
            for loop_id in face.loop_indices:
                uv = roll.data.uv_layers.active.data[loop_id].uv
                uv.y = float(roll.data.loops[loop_id].vertex_index // len(angles) == 4)
        elif row >= len(shoulder):
            face.use_smooth = False
    core = ring_surface('擦手纸_独立牛皮纸贯通芯', rings(((CORE_INNER, ROLL_BASE), (.0238, ROLL_BASE),
                        (.0238, ROLL_TOP), (CORE_INNER, ROLL_TOP))), [kraft], closed_rows=True)
    base_profile = ((.055, .0024), (.062, .0024), (.067, .0031), (.071, .0054),
                    (.072, .008), (.072, .0118), (.0710, .0140), (.068, .0156), (.064, ROLL_BASE))
    base = ring_surface('擦手纸架_收肩实木浅座', rings(base_profile), [oak], caps=(True, True))
    uv = base.data.uv_layers.active
    uv.name = 'WoodUV'
    for face in base.data.polygons:
        for loop_id in face.loop_indices:
            x, y, z = base.data.vertices[base.data.loops[loop_id].vertex_index].co
            across = y if len(face.vertices) > 4 else y + z
            uv.data[loop_id].uv = (.39 + across / .31, .68 + x / .31)
    sole = cylinder('擦手纸架_内缩整圈止滑底', (0, 0, .0015), .062, .003, pads, vertices=96)
    spindle = cylinder('擦手纸架_内置留隙立杆', (0, 0, .134), .010, .240, oak, vertices=96)
    spindle.data.uv_layers.active.name = 'WoodUV'
    # 提环两端伸入压套，外宽通过纸芯，换卷时直接向上提。
    loop_path = [(.0129 * cos(a), 0, .2645 + .015 * sin(a))
                 for a in np.linspace(-pi/2 + .18, 3*pi/2 - .18, 96)]
    grip = tube('擦手纸架_圆弧金属提环', loop_path, .0027, steel, 24)
    sleeve = cylinder('擦手纸架_立杆顶端压入基座', (0, 0, .251), .0053, .009, steel, vertices=56)
    return [roll, core, paper_tail(paper), base, sole, spindle, grip, sleeve]


def tape_dispenser():
    wood, _ = white_oak_material('胶带座_白橡原木', 'WoodUV')
    metal = room_material('胶带座_冲压锯齿钢', (0.50, 0.47, 0.43), 0.36, 0.88)
    pads = room_material('胶带座_灰褐防滑底', (0.075, 0.066, 0.047), 0.78)
    kraft = room_material('胶带座_再生卷芯', (0.48, 0.326, 0.186), 0.79)
    film = room_material('胶带座_蜂蜜色透明胶层', (0.84, 0.57, 0.257), 0.24)
    film.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 0.34
    parts = [board('胶带座_加重橡木底台', (0, 0, 0.010), (0.055, 0.148, 0.0155), wood, 1, 0.3),
             rounded_box('胶带座_止滑底垫', (0, 0, 0.0015), (0.051, 0.141, 0.003), 0.0012, pads)]
    for x in (-0.021, 0.021):
        side = board('胶带座_双侧带轴孔承重耳板', (x, 0.019, 0.033), (0.010, 0.082, 0.040), wood, 1, x * 8)
        hole = rod('胶带座_侧翼轴孔切体', (x - 0.01, 0.023, 0.041), (x + 0.01, 0.023, 0.041), 0.0054, metal)
        bore(side, hole)
        parts.append(side)
    parts.extend((rod('胶带座_可脱卸贯通钢轴', (-0.025, 0.023, 0.041), (0.025, 0.023, 0.041), 0.0048, metal),
                  rod('胶带座_纸芯承转轮轴', (-0.012, 0.023, 0.041), (0.012, 0.023, 0.041), 0.011, pads)))
    sections = ((-0.011, 0.0107), (-0.012, 0.0249), (-0.011, 0.0260), (0.011, 0.0260),
                (0.012, 0.0249), (0.011, 0.0107))
    angles = [tau * i / 96 for i in range(96)]
    reel = ring_surface('胶带座_贯通纸芯与多层胶带卷',
                        [[(x, 0.023 + r * cos(a), 0.041 + r * sin(a)) for a in angles] for x, r in sections],
                        [kraft, film], closed_rows=True)
    for face in reel.data.polygons:
        face.material_index = int(1 <= face.index // len(angles) <= 3)
    parts.extend((reel, board('胶带座_前方承刀鼻架', (0, -0.056, 0.026),
                              (0.033, 0.025, 0.027), wood, 0, 0.5),
                  rounded_box('胶带座_钢刃承板', (0, -0.061, 0.0410),
                              (0.033, 0.0110, 0.0014), 0.00042, metal)))
    tooth_edge = [(x, -0.066 - (0.0018 if i % 2 else 0), 0.0417)
                  for i, x in enumerate(np.linspace(-0.015, 0.015, 25))]
    cutter = mesh_object('胶带座_真实短锯齿', [(-0.015, -0.059, 0.0417), *tooth_edge, (0.015, -0.059, 0.0417)],
                         [tuple(range(len(tooth_edge) + 2))], [metal])
    uv = cutter.data.uv_layers.new(name='冲压刃')
    for loop in cutter.data.loops:
        x, y, _ = cutter.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = (0.5 + x / 0.031, (y + 0.068) / 0.01)
    cutter.modifiers.new('薄钢板厚度', 'SOLIDIFY').thickness = 0.0007
    tail = rounded_box('胶带座_卷面至刃前的引头', (0, -0.014, 0.0539), (0.0216, 0.093, 0.00042),
                       0.00015, film)
    tail.rotation_euler.x = 0.26
    return [*parts, cutter, tail]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'reading-and-hydration/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'serving-and-stationery/house.blend')
    parser.add_argument('--paper-roll-candidate', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.paper_roll_candidate:
        folder = args.paper_roll_candidate.resolve()
        if folder.name != PAPER_TOWEL or folder.is_relative_to(LIBRARY):
            parser.error(f'请在正式资产库之外指定 {PAPER_TOWEL} 输出目录')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(PAPER_TOWEL, kitchen_roll(folder), (0, 0, 0)), folder)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    worktop, desk = (scene.objects[name] for name in ('A186', 'A183'))
    worktop_z, desk_z = (max(top_of(item, part) for part in item.instance_collection.all_objects
                           if part.type == 'MESH') for item in (worktop, desk))
    positions = (
        (PADDLE, rice_paddle, (9.170, 6.938, worktop_z), 0.21, 'kitchen-rice-paddle',
         (8.73, 6.75, 1.24), (9.18, 6.95, worktop_z + 0.018), 71),
        (PAPER_TOWEL, kitchen_roll, (7.252, 9.683, worktop_z), 0.4, 'kitchen-paper-towel',
         (6.91, 9.17, 1.23), (7.252, 9.68, worktop_z + 0.14), 50),
        (TAPE_DISPENSER, tape_dispenser, (6.615, 9.655, desk_z), -0.10, 'dining-tape-dispenser',
         (6.82, 9.31, 1.09), (6.615, 9.65, desk_z + 0.032), 76),
    )
    for asset, build, center, rotation, camera, eye, aim, lens in positions:
        place_new(asset, build(), center, rotation)
        scene_camera(scene, camera, eye, aim, lens)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
