"""制作带可移动隔片的敞口收纳盒，验证玄关层板上的抽取净空。"""

import argparse
from math import pi
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_baking_and_serving import rounded_outline
from build_s003_bedroom import STAGES
from build_s003_cooktop import scene_camera
from build_s003_entry_details import shelf_top
from build_s003_laundry_and_desk import bore
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, place_new, room_material
import texture_a019_study as pbr


ASSET = 'A292'
INNER_FLOOR = 0.006
DIVIDERS_X = (-0.046, 0.035, 0.078)
GRIP_X, GRIP_Z = -0.022, 0.075


def molded_polypropylene():
    color = np.array((0.44, 0.463, 0.412), dtype=np.float32)
    material = room_material('敞口收纳盒_苔灰再生聚丙烯细砂面', color, 0.63)
    size = pbr.RESOLUTION
    rng = np.random.default_rng(292)
    fine = rng.normal(0, 1, (size, size)).astype(np.float32)
    fine = (fine + np.roll(fine, 1, axis=1) + np.roll(fine, 1, axis=0)) / 3
    flakes = np.where(rng.random((size, size)) < 0.0012, rng.uniform(0.14, 0.36, (size, size)), 0).astype(np.float32)
    flakes = np.maximum.reduce([flakes, 0.72 * np.roll(flakes, 1, 0), 0.68 * np.roll(flakes, 1, 1)])
    shade = (1 + fine * 0.028 - flakes).clip(0.67, 1.06)
    dy, dx = np.gradient(fine * 0.105 + flakes * 0.38)
    normal = np.stack((-dx, -dy, np.ones_like(dx)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    pbr.OUTPUT = LIBRARY / ASSET
    maps = {channel: pbr.save_image(f'molded-pp_{channel}', values, channel != 'BaseColor')
            for channel, values in (('BaseColor', color * shade[:, :, None]),
                                   ('Roughness', (0.63 + fine * 0.021).clip(0.54, 0.72)),
                                   ('Metallic', np.zeros_like(fine)),
                                   ('Normal', 0.5 + 0.5 * normal))}
    pbr.connect_maps(material, maps)
    for image in maps.values():
        image.filepath = str(pbr.OUTPUT / 'textures' / bpy.path.basename(image.filepath))
        image.pack()
    return material


def open_organizer():
    plastic = molded_polypropylene()
    divider_mat = room_material('敞口收纳盒_浅石灰隔片', (0.555, 0.557, 0.513), 0.57)
    foot_mat = room_material('敞口收纳盒_止滑弹性条', (0.24, 0.253, 0.216), 0.78)
    # 从底部外沿绕过卷口回到内底，整件保留连续内外壁与约 3 mm 的壁厚。
    profile = ((0.201, 0.261, 0.014, 0.0024), (0.212, 0.272, 0.018, 0.0027),
               (0.222, 0.280, 0.022, 0.0043), (0.2260, 0.285, 0.024, 0.0095),
               (0.229, 0.289, 0.026, 0.023), (0.236, 0.298, 0.028, 0.065),
               (0.241, 0.305, 0.029, 0.096), (0.247, 0.312, 0.031, 0.100),
               (0.248, 0.313, 0.031, 0.104), (0.244, 0.309, 0.030, 0.107),
               (0.237, 0.301, 0.027, 0.106), (0.235, 0.299, 0.026, 0.101),
               (0.230, 0.292, 0.025, 0.065), (0.223, 0.2825, 0.023, 0.023),
               (0.220, 0.279, 0.021, 0.011), (0.215, 0.273, 0.018, 0.007),
               (0.205, 0.263, 0.014, INNER_FLOOR))
    body = ring_surface('敞口收纳盒_卷边内外壁与内腔', [[(x, y, z) for x, y in rounded_outline(w, d, r)]
                        for w, d, r, z in profile], [plastic], caps=(True, True))
    uv = body.data.uv_layers.active
    for face in body.data.polygons:
        for idx in face.loop_indices:
            x, y, z = body.data.vertices[body.data.loops[idx].vertex_index].co
            if len(face.vertices) == 4:
                uv.data[idx].uv = (uv.data[idx].uv.x * 13, z / 0.062 + uv.data[idx].uv.y * 0.13)
            else:
                uv.data[idx].uv = (0.5 + x / 0.083, 0.5 + y / 0.083)

    for side in (-1, 1):
        cutter = rounded_box('敞口收纳盒_取握孔切体', (GRIP_X, side * 0.147, GRIP_Z),
                             (0.094, 0.033, 0.023), 0.0108, plastic)
        bore(body, cutter)
    # 握孔切面会拆开长边平面，保持其面法线以免切口附近出现三角形暗斑。
    for face in body.data.polygons:
        if 0.014 < face.center.z < 0.097 and max(abs(face.normal.x), abs(face.normal.y)) > 0.994:
            face.use_smooth = False
    bevel = body.modifiers.new('握孔触边倒圆', 'BEVEL')
    bevel.width, bevel.segments = 0.00065, 3
    bevel.angle_limit = 0.31

    parts = [body]
    for x in (-0.077, 0.077):
        parts.append(rounded_box('敞口收纳盒_长条止滑脚', (x, 0, 0.00145),
                                 (0.015, 0.204, 0.0029), 0.00125, foot_mat))

    divider_profile = ((0.0021, 0.258, INNER_FLOOR), (0.0035, 0.261, 0.0075),
                       (0.0035, 0.273, 0.015), (0.0035, 0.281, 0.0635), (0.0024, 0.279, 0.065))
    divider = ring_surface('敞口收纳盒_可换挡隔片', [[(x, y, z) for x, y in rounded_outline(w, d, 0.00095)]
                           for w, d, z in divider_profile], [divider_mat], caps=(True, True))
    divider.location.x = DIVIDERS_X[1]
    parts.append(divider)
    for x in DIVIDERS_X:
        for side in (-1, 1):
            for flank in (-1, 1):
                guide = rounded_box('敞口收纳盒_内壁定位导筋', (x + flank * 0.0044, side * 0.1365, 0.034),
                                    (0.0038, 0.012, 0.051), 0.0018, plastic)
                guide.rotation_euler.x = -side * 0.105
                parts.append(guide)
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'dining-tea-infuser/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'entry-open-organizer/house.blend')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    shelf = scene.objects['A119']
    x, y = 9.495, 3.432
    z = shelf_top(shelf, '可调搁板', 1.113)
    place_new(ASSET, open_organizer(), (x, y, z), -pi / 2)
    scene_camera(scene, 'entry-open-organizer', (8.72, 3.13, 1.51), (x, y, z + 0.020), 54)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
