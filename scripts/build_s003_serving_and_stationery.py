"""补齐盛饭、厨房擦拭和胶带裁切的首款资产。"""

import argparse
from math import cos, sin, tau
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
from build_s003_kitchen_props import lathe, rod
from build_s003_laundry_and_desk import bore
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, cylinder, mesh_object, place_new, room_material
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


def kitchen_roll():
    paper = room_material('擦手纸_自然白压纹纸', (0.82, 0.78, 0.68), 0.78)
    textures.OUTPUT = LIBRARY / PAPER_TOWEL
    n = textures.RESOLUTION
    coord = np.linspace(0, tau, n, endpoint=False, dtype=np.float32)
    u, v = coord[None, :] * 25, coord[:, None] * 29
    embossed = 0.25 * np.cos(u + v) + 0.25 * np.cos(u - v)
    dy, dx = np.gradient(embossed)
    normal = np.stack((0.5 + dx * 1.8, 0.5 + dy * 1.8, np.ones_like(embossed)), axis=-1)
    pattern = textures.save_image('paper-emboss_Normal', normal, True)
    pattern.filepath = str(textures.OUTPUT / 'textures/paper-emboss_Normal.png')
    pattern.pack()
    graph = paper.node_tree
    image = graph.nodes.new('ShaderNodeTexImage')
    image.image = pattern
    bump = graph.nodes.new('ShaderNodeNormalMap')
    bump.inputs['Strength'].default_value = 0.48
    graph.links.new(image.outputs['Color'], bump.inputs['Color'])
    graph.links.new(bump.outputs['Normal'], graph.nodes['Principled BSDF'].inputs['Normal'])
    edge = room_material('擦手纸_露层纤维切边', (0.87, 0.83, 0.737), 0.83)
    core = room_material('擦手纸_牛皮纸内芯', (0.42, 0.30, 0.178), 0.87)
    dark = room_material('擦手纸_墨绿色立架', (0.085, 0.117, 0.082), 0.48, 0.31)
    pads = room_material('擦手纸_底座止滑硅胶', (0.045, 0.043, 0.035), 0.73)
    angles = [tau * i / 128 for i in range(128)]
    section = ((0.0235, 0.019), (0.060, 0.019), (0.0614, 0.021), (0.0614, 0.252),
               (0.060, 0.254), (0.0238, 0.254), (0.0235, 0.252))
    roll = ring_surface('擦手纸_层叠卷边和贯通内芯',
                        [[(r * cos(a), r * sin(a), h) for a in angles] for r, h in section],
                        [paper, edge, core], closed_rows=True)
    for p in roll.data.polygons:
        row = p.index // len(angles)
        p.material_index = 2 if row == len(section) - 1 else (0 if row == 2 else 1)
    loose = []
    for height in (0.021, 0.248, 0.252):
        loose.append([(0.0615 * cos(a), 0.0615 * sin(a), height) for a in angles[:27]] +
                     [(0.013, 0.060, height), (0.003, 0.064, height), (-0.009, 0.074, height),
                      (-0.019, 0.085, height)])
    outer = [(x, y, z) for row in loose for x, y, z in row]
    ncols = len(loose[0])
    tail = mesh_object('擦手纸_外层起撕尾纸', outer,
                       [(i, i+1, i+1+ncols, i+ncols) for i in range(2*ncols) if i % ncols < ncols - 1],
                       [paper])
    uv = tail.data.uv_layers.new(name='尾纸')
    for loop in tail.data.loops:
        col = loop.vertex_index % ncols
        uv.data[loop.index].uv = (col / 112, (outer[loop.vertex_index][2] - 0.021) / 0.231)
    thick = tail.modifiers.new('尾纸真实厚度', 'SOLIDIFY')
    thick.thickness = 0.00038
    base = cylinder('擦手纸_加重金属底座', (0, 0, 0.0105), 0.073, 0.0175, dark, vertices=96)
    sole = cylinder('擦手纸_防滑底片', (0, 0, 0.002), 0.067, 0.004, pads, vertices=96)
    spindle = cylinder('擦手纸_穿入纸芯的直立杆', (0, 0, 0.146), 0.012, 0.254, dark, vertices=64)
    cap = cylinder('擦手纸_独立顶端握钮', (0, 0, 0.273), 0.019, 0.016, dark, vertices=64)
    return [roll, tail, base, sole, spindle, cap]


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
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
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
