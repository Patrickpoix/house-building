"""制作可换头硅胶烘焙刷，并在备料台上复核支点和刷毛间隙。"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_baking_and_serving import rounded_outline
from build_s003_bedroom import STAGES
from build_s003_bookshelf_study import white_oak_material
from build_s003_brewing_and_care import countertop_z
from build_s003_cooktop import scene_camera
from build_s003_laundry_and_desk import bore
from build_s003_lived_in import ring_surface
from build_s003_living import cylinder, place_new, room_material


ASSET = 'A295'


def cross_sections(profiles):
    return [[(x, y, z + offset) for x, offset in reversed(rounded_outline(width, depth, radius))]
            for y, width, depth, z, radius in profiles]


def pastry_brush():
    wood, _ = white_oak_material('烘焙刷_白橡油蜡木柄', '分面UV')
    clay = room_material('烘焙刷_烧陶红模压硅胶', (0.29, 0.071, 0.038), 0.48)
    grip = room_material('烘焙刷_深红硅胶支脚', (0.24, 0.049, 0.029), 0.57)
    gasket = room_material('烘焙刷_拉丝不锈钢挡箍', (0.49, 0.50, 0.46), 0.39, 0.90)

    sections = ((-0.108, 0.009, 0.006, 0.0080), (-0.106, 0.014, 0.010, 0.0074),
                (-0.101, 0.018, 0.013, 0.0071), (-0.081, 0.022, 0.015, 0.0075),
                (-0.065, 0.021, 0.014, 0.0072), (-0.047, 0.019, 0.013, 0.0070),
                (-0.020, 0.015, 0.011, 0.0086), (-0.002, 0.013, 0.010, 0.0108),
                (0.009, 0.014, 0.011, 0.0128), (0.015, 0.012, 0.009, 0.0140),
                (0.028, 0.011, 0.008, 0.0140))
    handle = ring_surface('烘焙刷_连续白橡握柄与插舌',
                          cross_sections((y, w, d, z, d * 0.46) for y, w, d, z in sections),
                          [wood], caps=(True, True))
    for loop in handle.data.loops:
        _, y, _ = handle.data.vertices[loop.vertex_index].co
        handle.data.uv_layers.active.data[loop.index].uv.y = 0.5 + y / 0.32
    cutter = cylinder('刷柄挂眼模具', (0, -0.094, 0.009), 0.0040, 0.040, wood, vertices=48)
    bore(handle, cutter)
    rim = handle.modifiers.new('挂眼及握柄触边', 'BEVEL')
    rim.width, rim.segments, rim.angle_limit = 0.00040, 3, 0.45

    collar_profile = ((0.0105, 0.0146, 0.0119, 0.0136, 0.0017), (0.0105, 0.0179, 0.0141, 0.0136, 0.0022),
                      (0.0111, 0.0186, 0.0150, 0.0136, 0.0023), (0.0159, 0.0186, 0.0150, 0.0136, 0.0023),
                      (0.0165, 0.0180, 0.0142, 0.0136, 0.0022), (0.0165, 0.0146, 0.0119, 0.0136, 0.0017))
    collar = ring_surface('烘焙刷_可拆刷头挡箍', cross_sections(collar_profile), [gasket], closed_rows=True)
    # 同一曲面从盲孔底部翻过孔口，延伸到刷座外壁，保留真实的插舌空间。
    head_profile = ((0.0300, 0.0119, 0.0096, 0.0140, 0.0017), (0.0296, 0.0128, 0.0103, 0.0140, 0.0020),
                    (0.0180, 0.0128, 0.0103, 0.0140, 0.0020), (0.0165, 0.0142, 0.0111, 0.0140, 0.0019),
                    (0.0165, 0.0180, 0.0140, 0.0140, 0.0021), (0.0174, 0.0202, 0.0150, 0.0140, 0.0028),
                    (0.0225, 0.0237, 0.0154, 0.0140, 0.0034), (0.0300, 0.0406, 0.0154, 0.0140, 0.0038),
                    (0.0380, 0.0435, 0.0154, 0.0140, 0.0038), (0.0450, 0.0435, 0.0154, 0.0140, 0.0038),
                    (0.0495, 0.0428, 0.0149, 0.0140, 0.0037), (0.0508, 0.0410, 0.0137, 0.0140, 0.0033))
    head = ring_surface('烘焙刷_弧肩硅胶刷座', cross_sections(head_profile), [clay], caps=(True, True))
    # 支脚和握柄一起离开刷毛，使未用完的油或蛋液不沾台面。
    rest = rounded_box('烘焙刷_抬高刷毛的止滑脚', (0, 0.030, 0.0039),
                       (0.021, 0.009, 0.0078), 0.0023, grip)

    angles = [tau * index / 16 for index in range(16)]
    bristles = []
    for row in range(-1, 2):
        for column in range(-5, 6):
            x = 0.00355 * column
            base_z = 0.0142 + 0.00365 * row
            tip_y = 0.088 - 0.0040 * (column / 5) ** 2 - 0.0023 * abs(row)
            rings = []
            for t, rx, rz in ((0.0, 0.00147, 0.00135), (0.18, 0.00143, 0.00130),
                              (0.43, 0.00134, 0.00117), (0.70, 0.00113, 0.00096),
                              (0.91, 0.00079, 0.00067), (0.98, 0.00054, 0.00048),
                              (1.0, 0.00023, 0.00022)):
                center_z = base_z + (0.00085 * sin(column * 1.7 + row) - 0.0014) * t ** 2
                center_x = x * (1 + 0.097 * t ** 1.7)
                y = 0.045 + (tip_y - 0.045) * t
                rings.append([(center_x + rx * cos(a), y, center_z - rz * sin(a)) for a in angles])
            bristles.append(ring_surface('烘焙刷_独立渐细刷毛', rings, [clay], caps=(True, True)))
    return [handle, collar, head, rest, *bristles]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'kitchen-wall-cabinet/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'kitchen-pastry-brush/house.blend')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    x, y = 9.43, 8.814
    z = countertop_z(scene.objects['A186'], x, y)
    place_new(ASSET, pastry_brush(), (x, y, z), pi / 2)
    scene_camera(scene, 'kitchen-pastry-brush', (9.075, 8.77, 1.23), (x, y, z + 0.003), 64)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
