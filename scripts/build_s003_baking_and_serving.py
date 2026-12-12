"""制作烘焙、研磨和开瓶器具，装入住宅核对尺度。"""

import argparse
from math import atan2, cos, dist, pi, radians, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bedroom import STAGES
from build_s003_bookshelf_study import white_oak_material
from build_s003_brewing_and_care import countertop_z
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import rod
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, cylinder, own_collection, place_new, room_material, write_asset_package
import texture_a019_study as pbr


PIN, MORTAR, OPENER = 'A277', 'A278', 'A279'
SHEET, RACK = 'A280', 'A281'
TAPERED_PIN = 'A353'
ANGLES = [tau * i / 128 for i in range(128)]
SHEET_FLOOR = 0.0032


def turned(name, section, material, hollow=False):
    rings = [[(radius * cos(a), radius * sin(a), height) for a in ANGLES]
             for radius, height in section]
    return ring_surface(name, rings, [material], caps=(not hollow, not hollow), closed_rows=hollow)


def align(parts, transform):
    bpy.context.view_layer.update()
    for part in parts:
        part.matrix_world = transform @ part.matrix_world


def rolling_pin():
    wood, _ = white_oak_material('擀面杖_食品级油蜡白橡', '分面UV')
    steel = room_material('擀面杖_镀锌通轴', (0.49, 0.51, 0.49), 0.33, 1.0)
    sleeve = room_material('擀面杖_深绿耐磨衬套', (0.11, 0.18, 0.14), 0.49)
    roller = turned('擀面杖_可转动的全木滚筒', [(0.0077, -0.137), (0.0260, -0.137),
                    (0.0285, -0.136), (0.0297, -0.134), (0.030, -0.131), (0.030, 0.131),
                    (0.0297, 0.134), (0.0285, 0.136), (0.026, 0.137), (0.0077, 0.137)], wood, hollow=True)
    # 纵向木纹按实际轴长映射。端面采用独立平面投影。
    for loop in roller.data.loops:
        x, y, z = roller.data.vertices[loop.vertex_index].co
        uv = roller.data.uv_layers.active.data[loop.index].uv
        uv.y = 0.5 + z / 0.48
        face_row = loop.index // (len(ANGLES) * 4)
        if face_row in {0, 8}:
            uv.x, uv.y = 0.5 + x / 0.12, 0.73 + y / 0.12
    axle = cylinder('擀面杖_贯通钢轴', (0, 0, 0), 0.0067, 0.401, steel, vertices=48)
    handles = []
    for side in (-1, 1):
        washer = turned('擀面杖_轴端防粉尘衬套', [(0.0069, -0.004), (0.014, -0.004),
                        (0.014, 0.002), (0.0072, 0.002)], sleeve, hollow=True)
        washer.location.z = side * 0.140
        if side < 0:
            washer.rotation_euler.x = pi
        grip = turned('擀面杖_曲线木握柄', [(0.0105, 0), (0.0119, 0.003), (0.0132, 0.011),
                      (0.0180, 0.030), (0.0198, 0.054), (0.0185, 0.067), (0.0151, 0.072),
                      (0.0115, 0.073)], wood)
        grip.location.z = side * 0.142
        if side < 0:
            grip.rotation_euler.x = pi
        handles.extend((washer, grip))
    align([roller, axle, *handles], Matrix.Translation((0, 0, 0.030)) @ Matrix.Rotation(pi / 2, 4, 'Y'))
    return [roller, axle, *handles]


def tapered_pin():
    from build_s003_entry_bench import BENCH, END_TILE

    oak, _ = white_oak_material('法式擀面杖_顺纹白橡', '分面UV')
    with bpy.data.libraries.load(str(LIBRARY / BENCH / f'{BENCH}.blend')) as (_, target):
        target.materials = ['换鞋凳_白橡横截面']
    end, = target.materials
    end.name = '法式擀面杖_端面年轮'
    # 中段保持等径，两端以相切曲线过渡到掌下，最后 2 mm 卷圆。
    half = []
    for i in range(41):
        t = i / 40
        half.append((.023 - .007 * t*t*(3 - 2*t), .125 + .093*t))
    for i in range(1, 13):
        a = pi*i/24
        half.append((.014 + .002*cos(a), .218 + .002*sin(a)))
    profile = [(r, -z) for r, z in reversed(half)] + half
    pin = turned('法式擀面杖_整木双收梢', profile, oak)
    pin.data.materials.append(end)
    uv = pin.data.uv_layers.active.data
    for face in pin.data.polygons:
        cap = len(face.vertices) > 4
        face.material_index = int(cap)
        for i in face.loop_indices:
            x, y, z = pin.data.vertices[pin.data.loops[i].vertex_index].co
            if cap:
                uv[i].uv = (.5 + x/END_TILE, .4 + y/END_TILE)
            else:
                uv[i].uv = (uv[i].uv.x, .5 + z/.48)
    align([pin], Matrix.Translation((0, 0, .023)) @ Matrix.Rotation(pi/2, 4, 'Y'))
    return [pin]


def granite_material():
    color = (0.22, 0.215, 0.202)
    material = room_material('研钵_暗灰花岗岩', color, 0.66)
    pbr.OUTPUT = LIBRARY / MORTAR
    size = pbr.RESOLUTION
    rng = np.random.default_rng(278)
    # 用不同矿粒大小和亮度保留石英、长石与暗色矿物的观感。
    fine = rng.random((size, size), dtype=np.float32) - 0.5
    particles = np.zeros_like(fine)
    for factor, weight in ((4, 0.20), (9, 0.45), (15, 0.20)):
        seeds = rng.random((size // factor, size // factor), dtype=np.float32)
        coordinate = np.arange(size, dtype=np.float32) * (len(seeds) / size)
        left = coordinate.astype(np.int32)
        right = (left + 1) % len(seeds)
        blend = ((1 - np.cos(pi * (coordinate - left))) / 2).astype(np.float32)
        horizontal = seeds[:, left] * (1 - blend) + seeds[:, right] * blend
        field = horizontal[left, :] * (1 - blend[:, None]) + horizontal[right, :] * blend[:, None]
        particles += weight * (field - 0.5)
    crystals = np.clip(particles - 0.12, 0, 0.10)
    surface = particles + 0.055 * fine
    colors = np.asarray(color, dtype=np.float32)[None, None, :] * (1 + surface[:, :, None] * 2.2)
    colors += (0.8 * crystals[:, :, None]) * np.array((0.76, 0.72, 0.65), dtype=np.float32)
    rough = np.clip(0.66 + 0.25 * surface - crystals, 0.54, 0.76)
    dy, dx = np.gradient(surface)
    normal = np.stack((0.5 - 0.82 * dx, 0.5 - 0.82 * dy, np.ones_like(dx)), axis=-1)
    maps = {channel: pbr.save_image(f'granite_{channel}', pixels, channel != 'BaseColor')
            for channel, pixels in (('BaseColor', colors), ('Roughness', rough), ('Normal', normal),
                                    ('Metallic', np.zeros_like(rough)))}
    pbr.connect_maps(material, maps)
    for image in maps.values():
        image.filepath = str(pbr.OUTPUT / 'textures' / bpy.path.basename(image.filepath))
        image.pack()
    return material


def mortar_and_pestle():
    stone = granite_material()
    bowl_profile = [(0.024, 0.002), (0.0415, 0.002), (0.043, 0), (0.0475, 0), (0.050, 0.0030),
                    (0.051, 0.008), (0.059, 0.017), (0.0665, 0.040), (0.069, 0.060),
                    (0.070, 0.0745), (0.0695, 0.078), (0.0675, 0.080), (0.062, 0.080),
                    (0.0595, 0.077), (0.0585, 0.062), (0.054, 0.0445), (0.045, 0.029),
                    (0.033, 0.0205), (0.018, 0.0168), (0.006, 0.016)]
    bowl = turned('研钵_厚壁石胎与连贯钵腔', bowl_profile, stone)
    pestle = turned('研钵_独立弧头石质研杵', [(0.005, 0), (0.0105, 0.0022), (0.014, 0.006),
                    (0.016, 0.013), (0.0153, 0.022), (0.0134, 0.035), (0.010, 0.059),
                    (0.0094, 0.082), (0.0118, 0.112), (0.0105, 0.126), (0.008, 0.129)], stone)
    # 钵壁与翻圆口沿按剖面弧长展开，钵底和研杵端面使用平面 UV。
    distance = [0.0, *np.cumsum([dist(a, b) for a, b in zip(bowl_profile, bowl_profile[1:])])]
    for facet in bowl.data.polygons:
        for loop_id in facet.loop_indices:
            loop = bowl.data.loops[loop_id]
            x, y, _ = bowl.data.vertices[loop.vertex_index].co
            uv = bowl.data.uv_layers.active.data[loop_id].uv
            if len(facet.vertices) != 4 or facet.index // len(ANGLES) >= 17:
                uv.x, uv.y = 0.56 + x / 0.44, 0.71 + y / 0.44
            else:
                uv.y = 0.08 + distance[loop.vertex_index // len(ANGLES)] / 0.44
    for facet in pestle.data.polygons:
        for loop_id in facet.loop_indices:
            loop = pestle.data.loops[loop_id]
            x, y, z = pestle.data.vertices[loop.vertex_index].co
            uv = pestle.data.uv_layers.active.data[loop_id].uv
            if len(facet.vertices) == 4:
                uv.x, uv.y = 0.30 + uv.x * 0.20, 0.31 + z / 0.44
            else:
                uv.x, uv.y = 0.64 + x / 0.44, 0.28 + y / 0.44
    # 按研杵整段剖面和钵腔半径检查静置姿态，留出 0.14 mm 接触公差。
    lean = radians(39)
    heading = Vector((0.645, 0.49, 0)).normalized()
    resting_axis = heading * sin(lean) + Vector((0, 0, cos(lean)))
    pestle.location = heading * 0.0022 + Vector((0, 0, 0.02142))
    pestle.rotation_euler = resting_axis.to_track_quat('Z', 'Y').to_euler()
    return [bowl, pestle]


def winged_opener():
    alloy = room_material('开瓶器_暖银压铸锌合金', (0.55, 0.52, 0.47), 0.28, 0.93)
    steel = room_material('开瓶器_抛光螺杆与传动销', (0.65, 0.68, 0.67), 0.24, 0.97)
    liner = room_material('开瓶器_深绿软质防滑包胶', (0.050, 0.095, 0.076), 0.52)
    collar = turned('开瓶器_瓶颈定心座', [(0.017, 0.004), (0.022, 0.004), (0.0245, 0.007),
                    (0.0245, 0.014), (0.022, 0.018), (0.0185, 0.018), (0.017, 0.014)], alloy, hollow=True)
    gasket = turned('开瓶器_瓶口保护圈', [(0.016, 0.0010), (0.0215, 0.0010), (0.0225, 0.0030),
                    (0.0225, 0.005), (0.017, 0.006)], liner, hollow=True)
    crown = turned('开瓶器_齿杆上导套', [(0.0061, 0.104), (0.014, 0.104), (0.016, 0.108),
                   (0.016, 0.116), (0.013, 0.120), (0.0061, 0.120)], alloy, hollow=True)
    crown.scale.y = 0.84
    shaft = cylinder('开瓶器_传动杆芯', (0, 0, 0.112), 0.0034, 0.106, steel, vertices=40)
    ferrule = cylinder('开瓶器_螺旋与齿杆连接套', (0, 0, 0.063), 0.0058, 0.007, steel, vertices=48)
    thread = tube('开瓶器_中空取塞螺旋', [(0.0051 * cos(a), 0.0051 * sin(a), 0.022 + 0.041 * u)
                  for u in np.linspace(0, 1, 170) for a in [tau * 4.2 * u]], 0.00137, steel, 12)
    tip = rod('开瓶器_旋入尖端', (0.0051, -0.0024, 0.0185), (0.0051, 0.001, 0.023), 0.00105, steel)
    knob = ring_surface('开瓶器_椭圆穿孔旋柄', [[(0.021 * cos(a), y, 0.163 + 0.016 * sin(a))
                        for a in ANGLES] for y in (-0.007, 0.007)] +
                        [[(0.014 * cos(a), y, 0.163 + 0.0095 * sin(a)) for a in ANGLES]
                         for y in (0.007, -0.007)], [liner], closed_rows=True)
    neck = rounded_box('开瓶器_旋柄底座', (0, 0, 0.151), (0.018, 0.015, 0.017), 0.004, liner)
    parts = [collar, gasket, crown, shaft, ferrule, thread, tip, knob, neck]
    for z in np.linspace(0.080, 0.143, 13):
        parts.append(cylinder('开瓶器_齿杆环齿', (0, 0, z), 0.0054, 0.0018, steel, narrow=0.0045, vertices=36))
    pivot_height = 0.105
    for side in (-1, 1):
        parts.append(tube('开瓶器_贯通侧壁支柱', [(side * x, 0, z) for x, z in
                          ((0.018, 0.015), (0.020, 0.023), (0.020, 0.064),
                           (0.0185, 0.091), (0.0155, 0.108))], 0.0043, alloy, 24))
        arm = ring_surface('开瓶器_合拢的铸造翼柄',
                           [[(side * x + w * cos(a), d * sin(a), h) for a in ANGLES]
                            for x, w, d, h in ((0.029, 0.003, 0.004, 0.027), (0.030, 0.006, 0.006, 0.032),
                                               (0.032, 0.007, 0.0075, 0.046), (0.032, 0.008, 0.007, 0.066),
                                               (0.029, 0.006, 0.006, 0.087), (0.020, 0.008, 0.007, 0.103),
                                               (0.016, 0.009, 0.007, 0.109), (0.014, 0.006, 0.005, 0.115))],
                           [alloy], caps=(True, True))
        axle = cylinder('开瓶器_铆接翼柄横销', (side * 0.017, 0, pivot_height), 0.0042, 0.018, steel)
        axle.rotation_euler.x = pi / 2
        teeth = []
        for offset in (-0.0105, -0.00525, 0, 0.00525):
            inset = 0.0058 + 30 * offset ** 2
            teeth.append(rounded_box('开瓶器_翼柄内侧啮合齿', (side * (inset + 0.0033), 0, pivot_height + offset),
                                     (0.0078, 0.008, 0.0025), 0.00055, alloy))
        parts.extend((arm, axle, *teeth))
    # 收纳姿态以瓶口圈和旋柄背面承托。自由放置的模型以台面为 Z 零点。
    tilt = atan2(0.0245 - 0.007, 0.179 - 0.014)
    align(parts, Matrix.Translation((0, 0, 0.0237)) @ Matrix.Rotation(pi / 2 + tilt, 4, 'X'))
    bpy.context.view_layer.update()
    floor = min((part.matrix_world @ vertex.co).z for part in parts for vertex in part.data.vertices)
    for part in parts:
        part.location.z -= floor
    return parts


def rounded_outline(width, depth, radius):
    return [(sx * (width / 2 - radius) + radius * cos(angle),
             sy * (depth / 2 - radius) + radius * sin(angle))
            for corner, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1)))
            for angle in np.linspace(corner * pi / 2, (corner + 1) * pi / 2, 18)]


def baking_sheet(output=None):
    # 新轧铝以浅银灰宽高光表现，统一盘底、拉深壁和连续回卷边的表面。
    aluminum = (0.76, 0.745, 0.714)
    metal = room_material('烤盘_缎面自然轧铝', aluminum, .50, 1.0)
    pbr.OUTPUT = output or LIBRARY / SHEET
    maps = pbr.create_maps('rolled-aluminum', aluminum, 1.0, .50, .021, int(SHEET[1:]))
    pbr.connect_maps(metal, maps)
    for image in maps.values():
        image.filepath = str(pbr.OUTPUT / 'textures' / bpy.path.basename(image.filepath))
        image.pack()
    # 从盘底到卷边再返回内底，保留连续的冲压铝壁、圆角与翻卷断面。
    sections = (
        (0.272, 0.192, 0.014, 0.0021), (0.280, 0.200, 0.015, 0.0018),
        (0.286, 0.206, 0.016, 0.0002), (0.290, 0.210, 0.016, 0),
        (0.292, 0.212, 0.0165, 0), (0.296, 0.216, 0.017, 0.0007),
        (0.300, 0.220, 0.018, 0.0029), (0.303, 0.223, 0.018, 0.0062),
        (0.308, 0.228, 0.020, 0.019), (0.311, 0.231, 0.021, 0.0225),
        (0.319, 0.239, 0.022, 0.0242), (0.326, 0.246, 0.023, 0.0248),
        (0.329, 0.249, 0.023, 0.0265), (0.328, 0.248, 0.023, 0.0282),
        (0.324, 0.244, 0.022, 0.0290), (0.315, 0.235, 0.021, 0.0284),
        (0.308, 0.228, 0.020, 0.0262), (0.304, 0.224, 0.019, 0.0230),
        (0.300, 0.220, 0.017, 0.0083), (0.298, 0.218, 0.0165, 0.0055),
        (0.294, 0.214, 0.016, SHEET_FLOOR), (0.289, 0.209, 0.0155, SHEET_FLOOR),
    )
    rings = [[(x, y, z) for x, y in rounded_outline(width, depth, radius)]
             for width, depth, radius, z in sections]
    pan = ring_surface('烤盘_一体拉深盘身与连续回卷边', rings, [metal], caps=(True, True))
    for loop in pan.data.loops:
        x, y, _ = pan.data.vertices[loop.vertex_index].co
        pan.data.uv_layers.active.data[loop.index].uv = (0.5 + x / 0.34, 0.5 + y / 0.26)
    return [pan]


def cooling_rack():
    steel = room_material('冷却架_缎面不锈钢丝', (.63, .62, .59), .37, .99)
    outline = rounded_outline(0.286, 0.205, 0.014)
    perimeter = []
    for index, (x, y) in enumerate(outline):
        previous = Vector(outline[index - 1])
        following = Vector(outline[(index + 1) % len(outline)])
        tangent = (following - previous).normalized()
        perimeter.append([(x + .00185 * tangent.y * cos(a), y - .00185 * tangent.x * cos(a),
                           .0185 + .00185 * sin(a)) for a in ANGLES[::8]])
    rim = ring_surface('冷却架_连续弯制边框', perimeter, [steel], closed_rows=True)
    # 相交的钢丝分为上下两层，搭接约 0.3 mm，保留可透光的网孔。
    cross = [rod('冷却架_横向承托丝', (-0.142, y, 0.0172), (0.142, y, 0.0172), 0.00127, steel)
             for y in np.linspace(-0.087, 0.087, 12)]
    longitudinal = np.linspace(-0.127, 0.127, 17)
    cross.extend(rod('冷却架_纵向工作面钢丝', (x, -0.1015, 0.0195), (x, 0.1015, 0.0195), 0.0013, steel)
                 for x in longitudinal)
    # 短压弯脚直接接入两道工作面钢丝，去掉遮挡网孔的通长斜撑。
    feet = []
    foot_profile = ((0, .0187), (.06, .0164), (.16, .011), (.28, .0041),
                    (.36, .0020), (.43, .0018), (.57, .0018), (.64, .0020),
                    (.72, .0041), (.84, .011), (.94, .0164), (1, .0187))
    for start in (2, 7, 12):
        left, right = longitudinal[start], longitudinal[start + 2]
        for y in (-.063, .063):
            feet.append(tube('冷却架_短跨压弯底脚', [(left + span * (right - left), y, z)
                              for span, z in foot_profile], .0018, steel, 24))
    return [rim, *cross, *feet]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'task-light-and-notes/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'baking-and-serving/house.blend')
    candidate = parser.add_mutually_exclusive_group()
    candidate.add_argument('--sheet-candidate', type=Path)
    candidate.add_argument('--rack-candidate', type=Path)
    candidate.add_argument('--pin-candidate', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    for asset, folder in ((SHEET, args.sheet_candidate), (RACK, args.rack_candidate),
                          (TAPERED_PIN, args.pin_candidate)):
        if folder is None:
            continue
        folder = folder.resolve()
        if folder.name != asset or folder.is_relative_to(LIBRARY):
            parser.error(f'请指定正式库外的 {asset} 候选目录')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if asset == SHEET:
            parts = baking_sheet(folder)
        elif asset == RACK:
            parts = cooling_rack()
        else:
            parts = tapered_pin()
        write_asset_package(own_collection(asset, parts, (0, 0, 0)), folder)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    for asset, builder, xy, angle, camera, eye, lens, lift in (
        (PIN, rolling_pin, (8.579, 9.157), 0.08, 'kitchen-rolling-pin', (8.45, 8.68, 1.32), 45, 0.022),
        (MORTAR, mortar_and_pestle, (8.61, 9.726), -0.45, 'kitchen-stone-mortar', (8.56, 9.26, 1.29), 64, 0.065),
        (OPENER, winged_opener, (9.400, 9.394), -0.31, 'kitchen-winged-corkscrew', (9.02, 9.17, 1.27), 59, 0.020),
    ):
        height = countertop_z(scene.objects['A186'], *xy)
        place_new(asset, builder(), (*xy, height), angle)
        aim = (xy[0] + 0.089 * sin(angle), xy[1] - 0.089 * cos(angle)) if asset == OPENER else xy
        scene_camera(scene, camera, eye, (*aim, height + lift), lens)
    xy = (9.522, 5.437)
    height = countertop_z(scene.objects['A186'], *xy)
    place_new(SHEET, baking_sheet(), (*xy, height))
    place_new(RACK, cooling_rack(), (*xy, height + SHEET_FLOOR))
    scene_camera(scene, 'kitchen-baking-sheet-and-rack', (9.02, 5.27, 1.455), (*xy, height + 0.016), 52)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
