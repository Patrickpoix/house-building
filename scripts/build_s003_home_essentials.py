"""制作安全、养护、供电和起居设备的独立首款。"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bedroom import OPEN_AREA_FLOOR, STAGES
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import lathe, rod
from build_s003_lived_in import ring_surface
from build_s003_living import RENDERS, cylinder, place_new, room_material, textile


ALARM, CAN, STRIP, ROUTER, TORCH, SPEAKER = ('A220', 'A221', 'A222', 'A223', 'A224', 'A225')


def smoke_alarm():
    shell = room_material('烟感_哑光米白阻燃塑料', (0.69, 0.694, 0.648), 0.51)
    shadow = room_material('烟感_消光内网', (0.087, 0.102, 0.092), 0.63)
    lamp = room_material('烟感_茶红色指示窗', (0.36, 0.064, 0.045), 0.29)
    parts = [cylinder('烟感_顶装卡扣座', (0, 0, -0.005), 0.053, 0.010, shell, vertices=96),
             cylinder('烟感_黑色传感腔内壁', (0, 0, -0.019), 0.047, 0.022, shadow, vertices=96),
             cylinder('烟感_下层扩散壳', (0, 0, -0.035), 0.054, 0.015, shell, narrow=0.057, vertices=96),
             cylinder('烟感_中央测试静音键', (0, 0, -0.043), 0.0175, 0.004, shell, vertices=64),
             cylinder('烟感_脉冲指示透镜', (0.021, 0, -0.042), 0.0024, 0.0013, lamp, vertices=28)]
    for i in range(36):
        a = tau * i / 36
        post = rounded_box('烟感_环形进气格栅支齿', (0.052 * cos(a), 0.052 * sin(a), -0.0187),
                           (0.009, 0.0045, 0.025), 0.0017, shell)
        post.rotation_euler.z = a
        parts.append(post)
    return parts


def indoor_watering_can():
    glaze = room_material('浇水壶_烧雾蓝涂层', (0.105, 0.285, 0.323), 0.37, 0.23)
    lip = room_material('浇水壶_原色不锈钢壶嘴口', (0.49, 0.50, 0.49), 0.32, 0.88)
    profile = ((0.063, 0.0), (0.078, 0.002), (0.088, 0.007), (0.095, 0.021), (0.103, 0.057),
               (0.104, 0.112), (0.100, 0.134), (0.089, 0.149), (0.060, 0.157), (0.037, 0.158),
               (0.034, 0.155), (0.035, 0.152), (0.059, 0.151), (0.084, 0.142), (0.095, 0.132),
               (0.098, 0.112), (0.097, 0.054), (0.090, 0.022), (0.079, 0.011), (0.064, 0.007))
    body = lathe('浇水壶_有敞口和压圆底的储水腔', glaze, profile, 0, 0.007)
    for vertex in body.data.vertices:
        vertex.co.y *= 0.84
    # 壶嘴的内外壁共用一组轴向截面，因此出口有实际厚度。
    centers = ((0.094, 0.043, 0.012), (0.120, 0.055, 0.011), (0.150, 0.078, 0.0095),
               (0.183, 0.107, 0.0080), (0.220, 0.136, 0.0064), (0.254, 0.158, 0.0056), (0.273, 0.164, 0.006))
    # 源水腔须与壶嘴贯通，切口直径小于安装端外壁。
    opening = rod('浇水壶_通水孔刀体', (0.080, 0, 0.037), (0.114, 0, 0.052), 0.0104, glaze)
    passage = body.modifiers.new('壶嘴通水孔', 'BOOLEAN')
    passage.operation, passage.object = 'DIFFERENCE', opening
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.modifier_apply(modifier=passage.name)
    bpy.data.objects.remove(opening, do_unlink=True)
    outer, inner = [], []
    for i, (x, z, radius) in enumerate(centers):
        start, end = centers[max(i - 1, 0)], centers[min(i + 1, len(centers) - 1)]
        axis = Vector((end[0] - start[0], 0, end[1] - start[1])).normalized()
        y_axis = Vector((0, 1, 0))
        near_axis = axis.cross(y_axis)
        center = Vector((x, 0, z))
        for sleeved, r in ((outer, radius), (inner, radius - 0.0011)):
            sleeved.append([center + r * (y_axis * cos(a) + near_axis * sin(a)) for a in (tau * k / 40 for k in range(40))])
    spout = ring_surface('浇水壶_敞口长嘴与内壁', [*outer, *inner[::-1]], [glaze, lip], closed_rows=True)
    for face in spout.data.polygons:
        face.material_index = int(5 <= face.index // 40 <= 8)
    # 把手以两个真实焊接座控制弧线端点。
    grip = []
    for i in range(49):
        t = i / 48
        grip.append((-0.047 - 0.041 * t - 0.087 * sin(pi * t), 0, 0.150 - 0.092 * t + 0.039 * sin(pi * t)))
    return [body, spout, tube('浇水壶_上搁手柄与下承力焊点', grip, 0.0075, glaze, 24)]


def power_strip():
    shell = room_material('插排_暖白绝缘外壳', (0.68, 0.69, 0.62), 0.47)
    dark = room_material('插排_内槽与隔缝', (0.058, 0.073, 0.068), 0.55)
    rocker = room_material('插排_朱砂总电源键', (0.33, 0.066, 0.043), 0.46)
    metal = room_material('插排_插头镀镍触针', (0.47, 0.47, 0.40), 0.37, 0.88)
    face = rounded_box('插排_带真实插孔的上面板', (0, 0, 0.021), (0.242, 0.058, 0.014), 0.006, shell)
    parts = [face, rounded_box('插排_下壳', (0, 0, 0.0075), (0.241, 0.0575, 0.015), 0.0063, shell),
             rounded_box('插排_一圈装配缝', (0, 0, 0.0142), (0.242, 0.058, 0.0009), 0.0004, dark),
             rounded_box('插排_开关埋入罩', (0.093, 0, 0.027), (0.023, 0.026, 0.005), 0.002, dark),
             rounded_box('插排_总电源双位跷板', (0.093, 0, 0.032), (0.019, 0.022, 0.006), 0.002, rocker)]
    for center in (-0.078, -0.022, 0.034):
        for dx, y, rotation in ((-0.0085, 0.012, 0), (0.0085, 0.012, 0), (0, -0.002, 0),
                                (-0.010, -0.013, 0.48), (0.010, -0.013, -0.48)):
            cutter = rounded_box('插孔刀体', (center + dx, y, 0.028), (0.0030, 0.0085, 0.013), 0.0006, dark)
            cutter.rotation_euler.z = rotation
            mod = face.modifiers.new('插孔凹槽', 'BOOLEAN')
            mod.operation, mod.object = 'DIFFERENCE', cutter
            bpy.context.view_layer.objects.active = face
            bpy.ops.object.modifier_apply(modifier=mod.name)
            bpy.data.objects.remove(cutter, do_unlink=True)
            floor = rounded_box('插排_孔底遮蔽片', (center + dx, y, 0.0218), (0.0027, 0.0080, 0.0015), 0.0005, dark)
            floor.rotation_euler.z = rotation
            parts.append(floor)
    parts.append(rod('插排_穿壳防折尾套', (-0.136, 0, 0.013), (-0.117, 0, 0.013), 0.0065, dark))
    cord = [(-0.132, 0, 0.013), (-0.155, 0, 0.009), (-0.176, -0.014, 0.003)]
    for i in range(241):
        t = i / 240
        a = -pi / 2 - 3.4 * tau * t
        radius = 0.069 - 0.029 * t
        cord.append((-0.204 + radius * cos(a), 0.055 + radius * sin(a), 0.003))
    cord.extend(((-0.196, 0.059, 0.005), (-0.191, 0.078, 0.011)))
    parts.extend((tube('插排_落地盘绕电源线', cord, 0.0030, dark),
                  rounded_box('插排_三脚插头外壳', (-0.191, 0.090, 0.010), (0.033, 0.032, 0.020), 0.005, shell)))
    for x, y, angle in ((-0.200, 0.087, 0.49), (-0.182, 0.087, -0.49), (-0.191, 0.097, 0)):
        pin = rounded_box('插排_三脚插头金属片', (x, y, 0.024), (0.0018, 0.0058, 0.011), 0.00045, metal)
        pin.rotation_euler.z = angle
        parts.append(pin)
    return parts


def home_router():
    shell = room_material('路由器_矿灰细砂外壳', (0.195, 0.220, 0.216), 0.50)
    vent = room_material('路由器_暗灰内部和防滑脚', (0.037, 0.050, 0.048), 0.68)
    metal = room_material('路由器_端口镀镍接点', (0.44, 0.46, 0.41), 0.39, 0.74)
    signal = room_material('路由器_细绿指示窗', (0.21, 0.52, 0.29), 0.27)
    parts = [rounded_box('路由器_下壳盆体', (0, 0, 0.012), (0.183, 0.118, 0.018), 0.006, shell),
             rounded_box('路由器_内部散热座', (0, -0.004, 0.023), (0.170, 0.102, 0.015), 0.005, vent),
             rounded_box('路由器_顶部圆弧上盖', (0, 0, 0.035), (0.185, 0.119, 0.008), 0.0039, shell)]
    for x in (-0.063, 0.063):
        for y in (-0.043, 0.043):
            parts.append(cylinder('路由器_四个止滑脚', (x, y, 0.002), 0.008, 0.004, vent))
    for x in (-0.086, 0.086):
        for y in (-0.042, -0.031, -0.020, -0.009, 0.002, 0.013, 0.024, 0.035, 0.046):
            parts.append(rounded_box('路由器_侧面散热齿', (x, y, 0.025), (0.011, 0.006, 0.017), 0.002, shell))
    for x in (-0.071, 0.071):
        parts.append(rod('路由器_天线后壁阻尼轴座', (x, 0.048, 0.021), (x, 0.066, 0.021), 0.008, vent))
        antenna = rounded_box('路由器_独立扁平天线', (x * 1.07, 0.072, 0.081), (0.014, 0.008, 0.126), 0.0039, shell)
        antenna.rotation_euler.y = 0.080 * (1 if x > 0 else -1)
        parts.append(antenna)
    for x in (-0.022, -0.002, 0.018, 0.038):
        for s in (-1, 1):
            parts.extend((rounded_box('路由器_水晶头接口横框', (x, 0.054, 0.026 + s * 0.005), (0.018, 0.013, 0.002), 0.0007, metal),
                          rounded_box('路由器_水晶头接口侧框', (x + s * 0.0085, 0.054, 0.026), (0.0018, 0.013, 0.010), 0.0007, metal)))
        for offset in (-0.005, -0.003, -0.001, 0.001, 0.003, 0.005):
            parts.append(rounded_box('路由器_网口弹片接点', (x + offset, 0.056, 0.022), (0.00065, 0.0058, 0.0013), 0.00027, metal))
    for x in (-0.029, -0.017, -0.005, 0.007):
        parts.append(rounded_box('路由器_前沿状态指示窗', (x, -0.059, 0.025), (0.005, 0.002, 0.0021), 0.0009, signal))
    return parts


def flashlight():
    body = room_material('手电_灰黑阳极铝', (0.055, 0.076, 0.078), 0.41, 0.74)
    ring = room_material('手电_香槟色阳极铝前环', (0.47, 0.355, 0.204), 0.36, 0.83)
    reflector = room_material('手电_内芯反射铝', (0.65, 0.66, 0.60), 0.23, 0.91)
    rubber = room_material('手电_按键胶帽', (0.038, 0.049, 0.049), 0.7)
    lens = room_material('手电_前端透光片', (0.83, 0.94, 0.95), 0.10)
    lens.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 0.97
    diode = room_material('手电_暖白发光晶片', (0.82, 0.61, 0.24), 0.38)
    profile = ((0.016, 0), (0.018, 0.003), (0.0175, 0.021), (0.015, 0.025), (0.015, 0.099),
               (0.019, 0.111), (0.022, 0.119), (0.023, 0.130), (0.022, 0.144),
               (0.0197, 0.144), (0.0195, 0.133), (0.016, 0.120), (0.006, 0.114))
    crown = ((0.0217, 0.140), (0.023, 0.141), (0.023, 0.1478), (0.0220, 0.1485),
             (0.0194, 0.1485), (0.0190, 0.1474), (0.0194, 0.144), (0.0217, 0.144))
    cone = ((0.0035, 0.119), (0.0194, 0.142), (0.0198, 0.142), (0.0196, 0.140),
            (0.0157, 0.136), (0.0110, 0.131), (0.0072, 0.124), (0.0030, 0.120))
    rings = lambda rows: [[(r * cos(tau * i / 96), r * sin(tau * i / 96), z) for i in range(96)] for r, z in rows]
    parts = [lathe('手电_带灯腔收腰机筒', body, profile, 0, 0.114),
             ring_surface('手电_贯通香槟色压圈', rings(crown), [ring], closed_rows=True),
             cylinder('手电_压入式前端透光片', (0, 0, 0.1466), 0.0196, 0.0016, lens, vertices=96),
             ring_surface('手电_内凹同轴反光杯', rings(cone), [reflector], closed_rows=True),
             rounded_box('手电_中心暖白晶片', (0, 0, 0.120), (0.0047, 0.0047, 0.0012), 0.0005, diode),
             cylinder('手电_末端防水按钮', (0, 0, -0.0002), 0.011, 0.004, rubber, vertices=48)]
    for i in range(36):
        a = tau * i / 36
        parts.append(rod('手电_握持区纵向滚花', (0.0145 * cos(a), 0.0145 * sin(a), 0.030),
                         (0.0145 * cos(a), 0.0145 * sin(a), 0.093), 0.00115, body))
    transform = Matrix.Translation((0, 0.072, 0.023)) @ Matrix.Rotation(pi / 2, 4, 'X')
    bpy.context.view_layer.update()
    for obj in parts:
        obj.matrix_world = transform @ obj.matrix_world
    return parts


def wireless_speaker():
    case = room_material('无线音箱_苔灰粉末铝', (0.11, 0.203, 0.170), 0.53, 0.34)
    cloth = textile('无线音箱_深石色防尘编织网布', (0.041, 0.062, 0.060))
    rubber = room_material('无线音箱_防震脚垫与背部橡胶', (0.045, 0.060, 0.054), 0.69)
    steel = room_material('无线音箱_插口镀镍边', (0.42, 0.44, 0.42), 0.26, 0.87)
    parts = [rounded_box('无线音箱_圆角封闭外壳', (0, 0, 0.055), (0.176, 0.090, 0.105), 0.020, case),
             rounded_box('无线音箱_前端织物面罩', (0, -0.043, 0.055), (0.166, 0.018, 0.094), 0.008, cloth),
             rounded_box('无线音箱_底部独立防滑脚带', (0, 0, 0.003), (0.139, 0.058, 0.006), 0.0027, rubber)]
    for x in (-0.043, 0.0, 0.043):
        parts.append(rounded_box('无线音箱_顶部触感胶键', (x, 0.005, 0.1075), (0.016, 0.013, 0.004), 0.0018, rubber))
    parts.append(rod('无线音箱_背部独立无源辐射器', (0.024, 0.043, 0.055), (0.024, 0.050, 0.055), 0.030, rubber))
    parts.append(rounded_box('无线音箱_USB插口暗底', (-0.050, 0.045, 0.035), (0.011, 0.004, 0.006), 0.0016, rubber))
    for s in (-1, 1):
        parts.append(rounded_box('无线音箱_USB插口横缘', (-0.050, 0.047, 0.035 + s * 0.0026), (0.011, 0.007, 0.001), 0.00045, steel))
        parts.append(rounded_box('无线音箱_USB插口侧缘', (-0.050 + s * 0.0048, 0.047, 0.035), (0.0014, 0.007, 0.005), 0.00045, steel))
    return parts


def top_of(parent, obj):
    return max((parent.matrix_world @ obj.matrix_world @ Vector(corner)).z for corner in obj.bound_box)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'entry-utility-items/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'home-essentials/house.blend')
    parser.add_argument('--build-only', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    bookshelf = scene.objects['living-bookshelf']
    window_table = scene.objects['A183']
    floor = scene.objects[OPEN_AREA_FLOOR]
    floor_top = max((floor.matrix_world @ Vector(corner)).z for corner in floor.bound_box)
    plant_top = top_of(window_table, window_table.instance_collection.all_objects['窗桌_整块圆边白橡台板'])
    lower = top_of(bookshelf, bookshelf.instance_collection.all_objects['书架层板_1'])
    upper = top_of(bookshelf, bookshelf.instance_collection.all_objects['书架层板_3'])
    positions = (
        (ALARM, smoke_alarm, (6.87, 4.48, 3.0), 0, 'entry-smoke-alarm', (7.20, 4.08, 2.36), (6.87, 4.48, 2.96), 58),
        (CAN, indoor_watering_can, (6.36, 9.557, plant_top), 0.42, 'dining-watering-can', (6.36, 8.85, 1.29), (6.42, 9.55, 1.00), 57),
        (STRIP, power_strip, (0.48, 8.26, floor_top), 0, 'living-power-strip', (0.50, 8.47, 0.51), (0.41, 8.31, 0.021), 45),
        (ROUTER, home_router, (0.395, 9.22, lower), pi / 2, 'living-router', (0.94, 9.03, 0.63), (0.40, 9.22, 0.46), 57),
        (TORCH, flashlight, (9.44, 3.65, scene.objects['A152'].location.z), -0.78, 'entry-flashlight', (8.94, 3.46, 1.02), (9.45, 3.65, 0.82), 63),
        (SPEAKER, wireless_speaker, (0.411, 8.88, upper), pi / 2, 'living-wireless-speaker', (0.99, 8.88, 1.32), (0.41, 8.88, 1.15), 58),
    )
    for asset, build, center, rotation, name, eye, aim, lens in positions:
        place_new(asset, build(), center, rotation)
        scene_camera(scene, name, eye, aim, lens)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    if not args.build_only:
        for _, _, _, _, name, _, _, _ in positions:
            scene.camera = scene.objects[name]
            scene.render.filepath = str(RENDERS / f'{name}.png')
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
