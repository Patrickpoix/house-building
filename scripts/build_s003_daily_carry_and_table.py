"""制作手机和圆头西餐刀。"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bedroom import STAGES
from build_s003_cooking_station import satin_steel
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_home_essentials import top_of
from build_s003_laundry_and_desk import bore
from build_s003_lived_in import ring_surface
from build_s003_living import cylinder, place_new, room_material


def phone():
    frame = room_material('手机_深铜灰阳极边框', (0.215, 0.185, 0.153), 0.39, 0.72)
    back = room_material('手机_灰褐雾面背盖', (0.28, 0.247, 0.212), 0.44, 0.12)
    glass = room_material('手机_熄屏玻璃', (0.026, 0.030, 0.036), 0.19, 0.16)
    sapphire = room_material('手机_镜组蓝黑镀膜', (0.033, 0.052, 0.083), 0.16, 0.25)
    seal = room_material('手机_黑色边封和接口内衬', (0.046, 0.041, 0.038), 0.61)
    diode = room_material('手机_漫射闪光灯罩', (0.83, 0.79, 0.61), 0.36)
    rim = ((0.072, 0.147, 0.011, 0.0010), (0.073, 0.148, 0.0115, 0.0018),
           (0.073, 0.148, 0.0115, 0.0080), (0.072, 0.147, 0.0112, 0.0091),
           (0.0695, 0.1445, 0.0097, 0.0091), (0.0695, 0.1445, 0.0097, 0.0007),
           (0.0704, 0.1454, 0.0101, 0.0000), (0.0717, 0.1467, 0.0109, 0.0000))
    edge = ring_surface('手机_连续金属边框', [tuple(rounded_rectangle(w, d, z, r, 15))
                       for w, d, r, z in rim], [frame], closed_rows=True)
    bore(edge, rounded_box('手机充电口切体', (0, -0.074, 0.0048), (0.0100, 0.006, 0.0035),
                          0.0014, seal))
    parts = [
        edge,
        rounded_box('手机_独立防眩显示玻璃', (0, 0, 0.0010), (0.0697, 0.1447, 0.0014), 0.00065, glass),
        rounded_box('手机_独立雾面背盖', (0, 0, 0.0088), (0.0700, 0.145, 0.0023), 0.0011, back),
        rounded_box('手机_接口独立舌片', (0, -0.0717, 0.0048), (0.0061, 0.0036, 0.0009), 0.00035, seal),
        rounded_box('手机_右侧电源键', (0.03655, 0.021, 0.005), (0.0023, 0.014, 0.0036), 0.0011, frame),
        rounded_box('手机_左侧音量键', (-0.03655, 0.029, 0.005), (0.0023, 0.025, 0.0036), 0.0011, frame),
        rounded_box('手机_椭圆双镜座', (-0.0187, 0.046, 0.01025), (0.023, 0.039, 0.0039), 0.0019, frame),
    ]
    for y in (0.0552, 0.0366):
        parts.extend((cylinder('手机_抬高的镜片护圈', (-0.0187, y, 0.01250), 0.0081, 0.0030, frame, vertices=64),
                      cylinder('手机_沉入的镜组玻璃', (-0.0187, y, 0.01403), 0.0066, 0.0009, sapphire, vertices=64),
                      cylinder('手机_内部光学镜片反光面', (-0.0187, y, 0.01444), 0.0035, 0.00046, sapphire, vertices=48)))
    parts.append(cylinder('手机_闪光灯扩散片', (-0.0028, 0.053, 0.0101), 0.0033, 0.0014, diode, vertices=48))
    return parts


def table_knife():
    steel = satin_steel('A259')
    craft = room_material('餐刀_浅棕卡其压制手柄', (0.29, 0.196, 0.121), 0.52)
    rivet = room_material('餐刀_光面固定铆钉', (0.52, 0.51, 0.48), 0.29, 0.83)
    profile = ((-0.108, 0.005, 0.0030, 0.0055), (-0.104, 0.0081, 0.0053, 0.0053),
               (-0.096, 0.0092, 0.0062, 0.0062), (-0.068, 0.0093, 0.0062, 0.0062),
               (-0.040, 0.0082, 0.0055, 0.0062), (-0.017, 0.0068, 0.0045, 0.0068),
               (-0.011, 0.0065, 0.0039, 0.0070))
    angles = [tau * i / 64 for i in range(64)]
    handle = ring_surface('餐刀_连续椭圆握柄',
                          [[(w * cos(a), y, z - h * sin(a)) for a in angles] for y, w, h, z in profile],
                          [craft], caps=(True, True))
    # 分片沿刀身长度展开，微齿直接保存在刃口几何中。
    contours = [(-0.014, -0.0055, 0.0065), (-0.008, -0.0065, 0.0072),
                (0.004, -0.0085, 0.0078), (0.021, -0.009, 0.0080)]
    for index in range(24):
        start = 0.023 + 0.0024 * index
        contours.extend(((start, -0.0089, 0.0081), (start + 0.0006, -0.0084, 0.0081),
                         (start + 0.0018, -0.0089, 0.0081)))
    contours.extend(((0.086, -0.0085, 0.0080), (0.094, -0.0074, 0.0075),
                     (0.100, -0.0052, 0.0060), (0.104, -0.0026, 0.0034), (0.1055, 0.0, 0.0008)))
    sections = []
    for y, left, right in contours:
        shoulder = left + min(0.0010, (right - left) * 0.30)
        sections.append(((left, y, 0.0072), (shoulder, y, 0.0081), (right, y, 0.0081),
                         (right, y, 0.0059), (shoulder, y, 0.0059)))
    blade = ring_surface('餐刀_薄片圆头与微齿刃', sections, [steel], caps=(True, True))
    for face in blade.data.polygons:
        face.use_smooth = False
        for loop in face.loop_indices:
            point = blade.data.vertices[blade.data.loops[loop].vertex_index].co
            blade.data.uv_layers.active.data[loop].uv = ((point.x + 0.012) / 0.024, (point.y + 0.015) / 0.125)
    bevel = blade.modifiers.new('背缘和圆头轻倒角', 'BEVEL')
    bevel.width, bevel.segments = 0.00015, 3
    parts = [handle, blade]
    for y, z in ((-0.088, 0.0123), (-0.052, 0.0120)):
        parts.append(cylinder('餐刀_手柄圆铆钉', (0, y, z), 0.0017, 0.0010, rivet, vertices=32))
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'travel-storage/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'daily-carry-and-table/house.blend')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    nightstand = scene.objects['A112']
    bedside = max(top_of(nightstand, part) for part in nightstand.instance_collection.all_objects
                  if part.type == 'MESH')
    mat_level = scene.objects['A146.002'].location.z
    # 杯底移到刀尖外侧，仍完整落在同一张餐垫上。
    glass = scene.objects['A147']
    glass.location.x, glass.location.y = 5.758, 7.55
    place_new('A258', phone(), (0.588, 0.591, bedside), 0.08)
    scene_camera(scene, 'bedroom-bedside-phone', (0.91, 0.89, bedside + 0.32),
                 (0.576, 0.62, bedside + 0.008), 52)
    place_new('A259', table_knife(), (5.685, 7.651, mat_level), pi)
    scene_camera(scene, 'dining-rounded-table-knife', (5.96, 7.82, mat_level + 0.29),
                 (5.675, 7.648, mat_level + 0.012), 55)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
