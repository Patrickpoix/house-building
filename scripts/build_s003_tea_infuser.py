"""制作杯口滤茶篮与翻面接滴盖，在餐桌验证尺寸和接触。"""

import argparse
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_baking_and_serving import turned
from build_s003_bedroom import STAGES
from build_s003_brewing_and_care import countertop_z
from build_s003_cooking_station import satin_steel
from build_s003_cooktop import scene_camera
from build_s003_kitchen_modules import perforated_shell
from build_s003_living import place_new, room_material


ASSET = 'A291'
SECTORS = 64
ROWS = 19
DRIP_SURFACE_Z = 0.0042
RIM_SEAT_Z = 0.070


def tea_infuser():
    steel = satin_steel(ASSET)
    polished = room_material('滤茶篮_亮面卷口不锈钢', (0.57, 0.57, 0.54), 0.23, 1)
    silicone = room_material('滤茶篮_石蓝耐热硅胶', (0.091, 0.170, 0.190), 0.62)
    lid_finish = room_material('滤茶篮_雾蓝哑面盖盘', (0.090, 0.159, 0.176), 0.34)

    profile = [(0.0245 + 0.0090 * (step / ROWS) ** 0.74,
                DRIP_SURFACE_Z + 0.0644 * step / ROWS) for step in range(ROWS + 1)]
    basket = perforated_shell(steel, profile, name='滤茶篮_连续微孔冲压内胆', sectors=SECTORS,
                              hole_radius=(0.235, 0.19), thickness=0.00045, bevel_width=0.000035,
                              stagger=0.20)
    flange = turned('滤茶篮_卷口与杯沿承托圈', ((0.03335, 0.0674), (0.03405, 0.0674),
                    (0.0345, 0.0694), (0.0359, RIM_SEAT_Z), (0.0444, RIM_SEAT_Z),
                    (0.0468, 0.0702), (0.0475, 0.0708), (0.0475, 0.0718),
                    (0.0467, 0.0725), (0.0352, 0.0725), (0.0338, 0.0721),
                    (0.0329, 0.0710), (0.0329, 0.0683)), polished, hollow=True)
    lid = turned('滤茶篮_翻面作接滴盘的独立盖', ((0.008, 0.0018), (0.029, 0.0015),
                 (0.035, 0.0012), (0.036, 0.0003), (0.037, 0), (0.039, 0),
                 (0.040, 0.0005), (0.0405, 0.0017), (0.047, 0.0024), (0.0501, 0.0037),
                 (0.0513, 0.0056), (0.0517, 0.0085), (0.0511, 0.0094), (0.0495, 0.0094),
                 (0.0484, 0.0088), (0.0482, 0.0069), (0.0478, 0.0058), (0.0445, DRIP_SURFACE_Z),
                 (0.022, DRIP_SURFACE_Z), (0.008, DRIP_SURFACE_Z)), lid_finish)

    parts = [basket, flange, lid]
    for side in (-1, 1):
        support = rounded_box('滤茶篮_金属承托耳', (side * 0.0495, 0, 0.07125),
                              (0.018, 0.022, 0.00245), 0.0011, polished)
        grip = rounded_box('滤茶篮_硅胶隔热指垫', (side * 0.057, 0, 0.0716),
                           (0.015, 0.0195, 0.0041), 0.00175, silicone)
        parts.extend((support, grip))
        for x in (0.0553, 0.0576, 0.0599):
            parts.append(rounded_box('滤茶篮_防滑指垫凸筋', (side * x, 0, 0.07345),
                                     (0.00070, 0.0115, 0.00072), 0.00032, silicone))
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'quilt-hot-water-bottle/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'dining-tea-infuser/house.blend')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    xy = (6.455, 7.400)
    z = countertop_z(scene.objects['dining-table'], *xy)
    place_new(ASSET, tea_infuser(), (*xy, z), 0.24)
    scene_camera(scene, 'dining-tea-infuser', (6.245, 7.02, 1.035), (6.479, 7.439, z + 0.036), 58)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
