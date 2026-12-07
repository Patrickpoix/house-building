"""制作弹簧夹板、窄口陶瓶和架空隔热锅垫。"""

import argparse
from math import cos, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_a103_bowl_study import ceramic_vessel
from build_s003_bedroom import STAGES
from build_s003_bookshelf_study import board, white_oak_material
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_home_essentials import top_of
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import rod
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, cylinder, own_collection, place_new, room_material, write_asset_package
from build_s003_reusable_openings import parent_parts
import texture_a019_study as textures


CLIPBOARD, VASE, TRIVET = 'A261', 'A262', 'A263'
TRIVET_HEIGHT = 0.025
TRIVET_DECK = '锅垫_圆角实木开孔面板'
TRIVET_FOOT = '锅垫_耐热止滑脚'
TRIVET_SLOTS = ((-.078, .133), (-.030, .164), (.030, .164), (.078, .133))
VASE_UV_LENGTH = .62


def clipboard():
    face = room_material('夹板_灰绿哑光覆面', (0.115, 0.17, 0.148), 0.62)
    edge = room_material('夹板_露芯高密度纤维切边', (0.28, 0.176, 0.098), 0.71)
    spring = room_material('夹板_冲压亚光弹簧钢', (0.470, 0.48, 0.462), 0.36, 0.87)
    grip = room_material('夹板_软质防滑夹口', (0.047, 0.047, 0.041), 0.69)
    sections = ((0.228, 0.319, 0, 0.009), (0.230, 0.321, 0.001, 0.010),
                (0.230, 0.321, 0.004, 0.010), (0.228, 0.319, 0.005, 0.009))
    panel = ring_surface('夹板_双面覆层与露芯板边',
                         [tuple(rounded_rectangle(*dims, 16)) for dims in sections],
                         [edge, face], caps=(True, True))
    for polygon in panel.data.polygons:
        if len(polygon.vertices) > 4:
            polygon.material_index = 1
            polygon.use_smooth = False

    base = rounded_box('夹板_弹簧背座', (0, 0.127, 0.006), (0.097, 0.039, 0.002), 0.00085, spring)
    parts = [panel, base, rod('夹板_通长铰销', (-0.046, 0.131, 0.012),
                              (0.046, 0.131, 0.012), 0.00145, spring)]
    for side in (-1, 1):
        x = side * 0.037
        parts.extend((rounded_box('夹板_折边承轴座', (side * 0.043, 0.131, 0.010),
                                  (0.0048, 0.0086, 0.008), 0.0011, spring),
                      cylinder('夹板_压铆头', (x, 0.141, 0.0073), 0.0027, 0.0013, spring, vertices=32),
                      cylinder('夹板_背面平铆帽', (x, 0.141, 0.00045), 0.0028, 0.0009, spring, vertices=32)))
        turns = [(side * (0.027 + 0.00115 * i / 20), 0.131 + 0.0028 * cos(tau * i / 20),
                  0.012 + 0.0028 * sin(tau * i / 20)) for i in range(101)]
        turns.insert(0, (side * 0.027, 0.142, 0.0072))
        turns.append((side * 0.035, 0.138, 0.0167))
        parts.append(tube('夹板_双端反压扭簧', turns, 0.00048, spring, 10))

    # 折板低于拇指按压端，夹口两块软垫接触板面。
    profile = ((0.1082, 0.0065), (0.114, 0.009), (0.122, 0.014), (0.132, 0.0176),
               (0.140, 0.0183), (0.146, 0.0168), (0.146, 0.0153), (0.1395, 0.0167),
               (0.1315, 0.0160), (0.121, 0.0124), (0.1133, 0.0075), (0.1082, 0.0056))
    press = ring_surface('夹板_冲压翻边压杆',
                         [[(x, y, z) for y, z in reversed(profile)] for x in (-0.039, 0.039)],
                         [spring], caps=(True, True))
    for polygon in press.data.polygons:
        polygon.use_smooth = False
    bevel = press.modifiers.new('冲压外缘圆角', 'BEVEL')
    bevel.width, bevel.segments = 0.0004, 3
    moving = [press]
    for x in (-0.028, 0.028):
        moving.append(rounded_box('夹板_护纸软垫', (x, 0.112, 0.00675),
                                  (0.016, 0.013, 0.0035), 0.0012, grip))
    for x in (-0.019, 0.019):
        barrel = [[(x + offset, 0.131 + radius * cos(tau * i / 32),
                    0.012 + radius * sin(tau * i / 32)) for i in range(32)]
                  for offset, radius in ((-0.003, 0.0031), (0.003, 0.0031),
                                         (0.003, 0.00155), (-0.003, 0.00155))]
        moving.extend((ring_surface('夹板_贯通轴环', barrel, [spring], closed_rows=True),
                       rounded_box('夹板_轴环折起的连接耳', (x, 0.131, 0.0156),
                                   (0.006, 0.004, 0.0033), 0.00045, spring)))
    hinge = bpy.data.objects.new('夹板_抬夹轴心', None)
    bpy.context.scene.collection.objects.link(hinge)
    hinge.location = (0, 0.131, 0.012)
    parts.extend((parent_parts(hinge, moving), *moving))
    return parts


def vase_glaze(output):
    n = textures.RESOLUTION
    u = np.linspace(0, tau, n, endpoint=False, dtype=np.float32)[None, :]
    v = np.arange(n, dtype=np.float32)[:, None] / n
    rng = np.random.default_rng(262)
    grain = rng.standard_normal((n, n), dtype=np.float32)
    micro = (grain + np.roll(grain, 1, axis=0) + np.roll(grain, 1, axis=1)) / 3
    # 釉层在接近口线处变薄，腹部下缘较厚。环向只留下微弱的流釉差异。
    thin = np.exp(-((v - .466 - .004 * np.sin(2 * u)) / .049)**2)
    pool = np.exp(-((v - .142 + .004 * np.sin(3 * u + .7)) / .073)**2)
    tint = .055 * thin - .13 * pool + .020 * np.sin(2 * u + v * tau)
    color = np.array([.094, .181, .169], dtype=np.float32) * (1 + tint[..., None])
    color += (.021 * thin)[..., None] * np.array([1, .72, .29], dtype=np.float32)
    color *= 1 + .007 * micro[..., None]
    rough = np.clip(.376 + .055 * thin - .034 * pool + .006 * micro, .32, .46)
    dy, dx = np.gradient(micro)
    normal = np.stack((.5 - .075 * dx, .5 - .075 * dy, np.ones_like(micro)), axis=-1)
    maps = {key: textures.save_image(f'mineral-glaze_{key}', pixels, key != 'BaseColor', output=output, pack=True)
            for key, pixels in (('BaseColor', color), ('Roughness', rough),
                                ('Metallic', np.zeros_like(rough)), ('Normal', normal))}
    glaze = room_material('花瓶_深青灰半哑矿物釉', (.094, .181, .169), .376)
    textures.connect_maps(glaze, maps)
    glaze.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .38
    return glaze


def vase(output=LIBRARY / VASE):
    clay = room_material('花瓶_暖灰露胎圈足', (.31, .231, .162), .72)
    # 圈足外沿藏在腹部下缘，轮廓由下腹圆弧连续收至口线。
    contour = ((0.034, 0.005), (0.039, 0.005), (0.041, 0.002), (0.041, 0.000),
               (0.045, 0.000), (0.0465, 0.001), (0.047, 0.005), (0.054, 0.014),
               (0.062, 0.024), (0.070, 0.042), (0.0730, 0.060), (0.0730, 0.073),
               (0.070, 0.092), (0.064, 0.110), (0.055, 0.126), (0.044, 0.140),
               (0.033, 0.153), (0.0254, 0.167), (0.0231, 0.183), (0.0238, 0.198),
               (0.0253, 0.205), (0.0267, 0.208), (0.0265, 0.2101), (0.0256, 0.2115),
               (0.0242, 0.212), (0.0228, 0.2115), (0.0217, 0.2100), (0.0214, 0.207),
               (0.0204, 0.201), (0.0182, 0.183), (0.0200, 0.167), (0.0276, 0.152),
               (0.0385, 0.138), (0.050, 0.125), (0.0587, 0.109), (0.0648, 0.092),
               (0.0673, 0.072), (0.0668, 0.061), (0.0634, 0.044), (0.055, 0.029),
               (0.045, 0.021), (0.034, 0.018), (0.024, 0.017))
    vessel = ceramic_vessel(vase_glaze(output), clay, contour, name='花瓶_连续肩颈与内外釉陶胎',
                            underside_z=.005, inner_floor_z=.017, foot_height=.0048, round_section=True,
                            planar_inner_row=len(contour) - 3, uv_size=(.18, VASE_UV_LENGTH), uv_repeats=1)
    return [vessel]


def trivet():
    oak, _ = white_oak_material('锅垫_油饰白橡实木', 'WoodUV')
    rubber = room_material('锅垫_暖炭色耐热止滑脚', (.050, .045, .037), .69)
    deck = ring_surface(TRIVET_DECK,
                        [list(rounded_rectangle(.222, .204, z, .032, 21)) for z in (.012, TRIVET_HEIGHT)],
                        [oak], caps=(True, True))
    # 四槽错开锅底主要承托面。孔口与外圈从同一块实木铣成，木纹连续。
    for y, length in TRIVET_SLOTS:
        tool = ring_surface('锅垫_贯穿铣槽刀体',
                            [[(x, y + offset, z) for x, offset, z in rounded_rectangle(length, .018, h, .0088, 15)]
                             for h in (.005, .035)], [oak], caps=(True, True))
        cut = deck.modifiers.new('长圆铣槽', 'BOOLEAN')
        cut.operation, cut.object = 'DIFFERENCE', tool
        bpy.context.view_layer.objects.active = deck
        bpy.ops.object.modifier_apply(modifier=cut.name)
        bpy.data.objects.remove(tool, do_unlink=True)
    deck.data.update()
    uv = deck.data.uv_layers.active
    uv.name = 'WoodUV'
    for face in deck.data.polygons:
        face.use_smooth = abs(face.normal.z) < .1
        for loop_id in face.loop_indices:
            x, y, z = deck.data.vertices[deck.data.loops[loop_id].vertex_index].co
            # 面纹沿长轴，立边改用板厚方向，避免铣槽侧壁压缩纹理。
            across = y if abs(face.normal.z) > .5 else y + (z - .012)
            uv.data[loop_id].uv = (.52 + across / .42, .50 + x / .42)
    edge = deck.modifiers.new('外圈与槽口圆滑握边', 'BEVEL')
    edge.width, edge.segments, edge.angle_limit = .0022, 5, .5
    deck.modifiers.new('台面平整法线', 'WEIGHTED_NORMAL')
    parts = [deck]
    for y in (-.060, .060):
        rail = board('锅垫_内缩架空木轨', (0, y, .0083), (.178, .019, .010), oak, 0, .47 + y)
        rail.modifiers[0].width = .0018
        parts.append(rail)
        for x in (-.071, .071):
            parts.append(cylinder(TRIVET_FOOT, (x, y, .0019), .0075, .0038, rubber, vertices=48))
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'woven-basket/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'desk-and-tabletop/house.blend')
    candidate = parser.add_mutually_exclusive_group()
    candidate.add_argument('--vase-candidate', type=Path, help='在正式资产库之外生成窄口花瓶候选')
    candidate.add_argument('--trivet-candidate', type=Path, help='在正式资产库之外生成白橡隔热垫候选')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.vase_candidate or args.trivet_candidate:
        asset, folder = (VASE, args.vase_candidate) if args.vase_candidate else (TRIVET, args.trivet_candidate)
        directory = folder.resolve()
        if directory.name != asset or directory.is_relative_to(LIBRARY):
            parser.error(f'请在正式资产库之外指定 {asset} 输出目录')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        parts = vase(directory) if asset == VASE else trivet()
        write_asset_package(own_collection(asset, parts, (0, 0, 0)), directory)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    desk, table, countertop = (scene.objects[name] for name in ('A183', 'living-coffee-table', 'A186'))
    desk_z, table_z, counter_z = (max(top_of(item, part) for part in item.instance_collection.all_objects
                                      if part.type == 'MESH') for item in (desk, table, countertop))
    watering_can = scene.objects['A221']
    watering_can.location.x, watering_can.location.y = 5.325, 9.587
    watering_can.rotation_euler.z = -2.05
    can_camera = scene.objects['dining-watering-can']
    can_camera.location = (5.54, 9.17, 1.24)
    can_camera.rotation_euler = (Vector((5.29, 9.54, 0.997)) - can_camera.location).to_track_quat('-Z', 'Y').to_euler()
    can_camera.data.lens = 44
    pot = scene.objects['A250']
    x, y = pot.location.xy
    pot.location.z = counter_z + TRIVET_HEIGHT
    positions = (
        (CLIPBOARD, clipboard, (6.428, 9.566, desk_z), -0.075, 'dining-window-clipboard',
         (6.61, 9.13, 1.30), (6.42, 9.57, desk_z + 0.009), 51),
        (VASE, vase, (1.909, 6.914, table_z), 0.62, 'living-stoneware-vase',
         (1.54, 7.27, 0.83), (1.92, 6.91, table_z + 0.10), 56),
        (TRIVET, trivet, (x, y, counter_z), 0.03, 'kitchen-oak-trivet',
         (7.03, 8.91, 1.20), (x, y, counter_z + 0.052), 57),
    )
    for asset, build, center, rotation, name, eye, aim, lens in positions:
        place_new(asset, build(), center, rotation)
        scene_camera(scene, name, eye, aim, lens)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
