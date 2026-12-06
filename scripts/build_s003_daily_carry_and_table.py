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
from build_s003_living import LIBRARY, cylinder, own_collection, place_new, room_material, write_asset_package


PHONE = 'A258'


def phone():
    frame = room_material('手机_暖石墨细砂金属框', (.082, .093, .079), .37, .83)
    back = room_material('手机_松烟灰雾面玻璃', (.082, .106, .092), .37)
    bevel = room_material('手机_边缘与镜环缎磨金属', (.24, .265, .234), .27, .85)
    glass = room_material('手机_熄屏玻璃', (.008, .011, .014), .15)
    sapphire = room_material('手机_微弧镜头盖玻璃', (.94, .96, .98), .115)
    cover_shader = sapphire.node_tree.nodes.get('Principled BSDF')
    cover_shader.inputs['Transmission Weight'].default_value = 1
    cover_shader.inputs['IOR'].default_value = 1.52
    optics = room_material('手机_墨蓝镜头镀膜', (.006, .018, .030), .205, .18)
    seal = room_material('手机_石墨色孔壁', (.017, .021, .018), .54)
    diode = room_material('手机_淡象牙闪光灯罩', (.63, .605, .49), .37)

    def panel(name, profile, material, *, center=(0, 0), closed=False):
        rings = [[(x + center[0], y + center[1], z) for x, y, _ in rounded_rectangle(w, d, z, r, 24)]
                 for w, d, z, r in profile]
        return ring_surface(name, rings, [material], caps=(not closed, not closed), closed_rows=closed)

    rim = ((.0710, .1460, .00020, .0093), (.0725, .1475, .00050, .0100),
           (.0730, .1480, .00115, .0103), (.0730, .1480, .00615, .0103),
           (.0725, .1475, .00680, .0100), (.0712, .1462, .00708, .0094),
           (.0693, .1443, .00708, .0085), (.0693, .1443, .00080, .0085),
           (.0704, .1454, .00020, .0090))
    edge = panel('手机_连续薄金属边框', rim, frame, closed=True)
    bore(edge, rounded_box('手机充电口切体', (0, -.074, .0037), (.0094, .006, .0033), .00135, seal))
    # 端边的直面延续到开孔，不能把孔壁法线插值到整条端边。
    for face in edge.data.polygons:
        if abs(face.normal.y) > .99999:
            face.use_smooth = False
    parts = [
        edge,
        panel('手机_贴边熄屏玻璃', ((.0705, .1455, 0, .0090), (.0710, .1460, .00032, .0093),
                                (.0700, .1450, .00134, .0089)), glass),
        panel('手机_连续雾面背盖', ((.0708, .1458, .00602, .0091), (.0711, .1461, .00699, .0093),
                                (.0707, .1457, .00740, .0091), (.0692, .1442, .00768, .0086)), back),
        rounded_box('手机_接口独立舌片', (0, -.0714, .0037), (.0057, .0036, .0008), .00029, seal),
        rounded_box('手机_接口内壁底座', (0, -.0697, .0037), (.0091, .0016, .0031), .00055, seal),
        rounded_box('手机_右侧电源键', (.03654, .018, .004), (.0015, .013, .0021), .00066, frame),
        rounded_box('手机_左侧音量键', (-.03654, .027, .004), (.0015, .020, .0021), .00066, frame),
    ]
    camera_y = .054
    seat = panel('手机_同色短横双镜岛', ((.0456, .0181, .00747, .0080), (.0449, .0175, .00808, .0079),
                                      (.0442, .0170, .00935, .0078), (.0433, .0160, .00978, .0076)),
                 back, center=(-.0047, camera_y))
    parts.append(seat)
    angles = [step * tau / 64 for step in range(64)]
    for x, radius in ((-.0180, .00638), (-.0018, .00572)):
        bore(seat, cylinder('手机镜孔切体', (x, camera_y, .0098), radius * .88, .008, seal, vertices=64))
        for name, profile, material, closed in (
            ('手机_独立护镜环', ((.95, .00922), (1, .00979), (.96, .01061),
                           (.87, .01072), (.83, .01053), (.83, .00922)), bevel, True),
            ('手机_内退微弧盖玻璃', ((.845, .01010), (.855, .01033), (.83, .01041),
                                 (.65, .01047), (.40, .01050), (.12, .01051)), sapphire, False),
            ('手机_镜内弧面物镜', ((.57, .00954), (.60, .00973), (.48, .00990),
                                (.30, .00997), (.09, .010)), optics, False),
        ):
            rows = [[(x + radius * r * cos(a), camera_y + radius * r * sin(a), z) for a in angles]
                    for r, z in profile]
            parts.append(ring_surface(name, rows, [material], caps=(not closed, not closed), closed_rows=closed))
        parts.append(cylinder('手机_光阑黑底', (x, camera_y, .00938), radius * .843, .0005, seal, vertices=64))
    flash_x = .0126
    bore(seat, cylinder('闪光灯开孔切体', (flash_x, camera_y, .00972), .00244, .005, seal, vertices=40))
    parts.append(cylinder('手机_内嵌闪光灯扩散片', (flash_x, camera_y, .00939), .00257, .00068, diode, vertices=48))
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
    parser.add_argument('--phone-candidate', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.phone_candidate:
        folder = args.phone_candidate.resolve()
        if folder.name != PHONE or folder.is_relative_to(LIBRARY):
            parser.error(f'请指定正式库外的 {PHONE} 候选目录')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(PHONE, phone(), (0, 0, 0)), folder)
        return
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
    place_new(PHONE, phone(), (0.588, 0.591, bedside), 0.08)
    scene_camera(scene, 'bedroom-bedside-phone', (0.91, 0.89, bedside + 0.32),
                 (0.576, 0.62, bedside + 0.008), 52)
    place_new('A259', table_knife(), (5.685, 7.651, mat_level), pi)
    scene_camera(scene, 'dining-rounded-table-knife', (5.96, 7.82, mat_level + 0.29),
                 (5.675, 7.648, mat_level + 0.012), 55)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
