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
from build_s003_living import LIBRARY, cylinder, place_new, room_material
from build_s003_reusable_openings import parent_parts
import texture_a019_study as textures


CLIPBOARD, VASE, TRIVET = 'A261', 'A262', 'A263'
TRIVET_HEIGHT = 0.025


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


def vase_glaze():
    textures.OUTPUT = LIBRARY / VASE
    n = textures.RESOLUTION
    u = np.linspace(0, tau, n, endpoint=False, dtype=np.float32)[None, :]
    v = np.linspace(0, tau, n, endpoint=False, dtype=np.float32)[:, None]
    rng = np.random.default_rng(262)
    grain = rng.standard_normal((n, n), dtype=np.float32)
    freckles = (rng.random((n, n), dtype=np.float32) < 0.00065).astype(np.float32)
    freckles = np.maximum(freckles, 0.6 * np.roll(freckles, 1, axis=0))
    # 环向周期与 UV 接缝对齐，宽缓的色差表现釉料聚散。
    pooling = (0.09 * np.sin(2 * u + 3 * v) + 0.058 * np.sin(5 * u - 7 * v)
               + 0.026 * np.sin(46 * v + 0.55 * np.sin(3 * u)) + 0.012 * grain)
    color = np.array([0.105, 0.224, 0.221], dtype=np.float32) * (1 + pooling[..., None])
    color *= 1 - 0.55 * freckles[..., None]
    rough = np.clip(0.329 + 0.27 * pooling + 0.07 * freckles, 0.27, 0.44)
    dy, dx = np.gradient(pooling)
    normal = np.stack((0.5 - dx * 0.36, 0.5 - dy * 0.36, np.ones_like(pooling)), axis=-1)
    maps = {key: textures.save_image(f'mineral-glaze_{key}', pixels, key != 'BaseColor')
            for key, pixels in (('BaseColor', color), ('Roughness', rough),
                                ('Metallic', np.zeros_like(rough)), ('Normal', normal))}
    for image in maps.values():
        image.filepath = str(textures.OUTPUT / 'textures' / bpy.path.basename(image.filepath))
        image.pack()
    glaze = room_material('花瓶_蓝灰矿物釉', (0.105, 0.224, 0.221), 0.329)
    textures.connect_maps(glaze, maps)
    return glaze


def vase():
    clay = room_material('花瓶_露胎圈足', (0.38, 0.245, 0.158), 0.73)
    # 从凹入外底绕过圈足、厚口沿与内腹，再闭合于实际内底。
    contour = ((0.034, 0.005), (0.039, 0.005), (0.041, 0.002), (0.041, 0.000),
               (0.046, 0.000), (0.047, 0.002), (0.048, 0.009), (0.055, 0.016),
               (0.065, 0.030), (0.071, 0.047), (0.073, 0.067), (0.072, 0.087),
               (0.067, 0.109), (0.057, 0.128), (0.042, 0.145), (0.030, 0.157),
               (0.026, 0.170), (0.026, 0.189), (0.028, 0.202), (0.030, 0.206),
               (0.030, 0.210), (0.0275, 0.212), (0.0247, 0.2118), (0.0230, 0.209),
               (0.0220, 0.202), (0.0205, 0.188), (0.0206, 0.172), (0.024, 0.156),
               (0.038, 0.140), (0.053, 0.124), (0.062, 0.105), (0.0665, 0.085),
               (0.067, 0.068), (0.064, 0.049), (0.057, 0.034), (0.047, 0.022),
               (0.035, 0.018), (0.024, 0.017))
    vessel = ceramic_vessel(vase_glaze(), clay, contour, name='花瓶_连续厚壁陶胎和露胎圈足',
                            underside_z=0.005, inner_floor_z=0.017, foot_height=0.007,
                            planar_inner_row=len(contour) - 3, uv_size=(0.18, 0.44), uv_repeats=1)
    return [vessel]


def trivet():
    oak, _ = white_oak_material('锅垫_耐热白橡木条', 'WoodUV')
    rubber = room_material('锅垫_暗棕耐热止滑脚', (0.076, 0.055, 0.034), 0.73)
    steel = room_material('锅垫_沉头固定销', (0.31, 0.29, 0.25), 0.43, 0.85)
    parts = []
    for i in range(7):
        slat = board('锅垫_倒圆顶木条', (0, (i - 3) * 0.030, 0.0188),
                     (0.222, 0.024, 0.0124), oak, 0, i * 0.137)
        slat.modifiers[0].width = 0.0023
        parts.append(slat)
    for x in (-0.077, 0.077):
        rail = board('锅垫_横撑承托木轨', (x, 0, 0.0077), (0.019, 0.195, 0.010),
                     oak, 1, 0.41 + x)
        parts.append(rail)
        for y in (-0.076, 0.076):
            parts.extend((cylinder('锅垫_薄止滑脚', (x, y, 0.0025), 0.0085, 0.005,
                                   rubber, vertices=48),
                          cylinder('锅垫_嵌入木轨的轴销', (x, y * 0.6, 0.0029), 0.0027, 0.001,
                                   steel, vertices=32)))
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'woven-basket/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'desk-and-tabletop/house.blend')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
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
