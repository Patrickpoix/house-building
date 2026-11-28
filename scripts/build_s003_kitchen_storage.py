"""制作可拆厨房剪、玻璃保鲜盒和起居遥控器的首款资产。"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bedroom import STAGES
from build_s003_cooking_station import satin_steel
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_lived_in import ring_surface
from build_s003_living import RENDERS, cylinder, place_new, room_material


SCISSORS, CONTAINER, REMOTE = 'A210', 'A211', 'A212'


def kitchen_scissors():
    steel = satin_steel(SCISSORS)
    edge = room_material('厨房剪_精磨刃线', (0.61, 0.60, 0.567), 0.21, 0.92)
    nylon = room_material('厨房剪_陶黑纤维尼龙', (0.027, 0.046, 0.038), 0.39)
    rubber = room_material('厨房剪_松柏绿握圈内衬', (0.092, 0.192, 0.150), 0.65)
    parts = []
    for side, width, height, z in ((-1, 0.015, 0.021, 0.006), (1, 0.017, 0.029, 0.0103)):
        hinge = bpy.data.objects.new(f'厨房剪_剪片铰轴_{side:+d}', None)
        bpy.context.scene.collection.objects.link(hinge)
        rings = []
        for y, left, right, thickness in ((-0.041, -0.020, -0.009, 0.002), (-0.023, -0.017, 0.000, 0.0026),
                                          (-0.010, -0.010, 0.008, 0.003), (0, -0.008, 0.010, 0.003),
                                          (0.019, -0.011, 0.008, 0.0029), (0.055, -0.013, 0.003, 0.0026),
                                          (0.078, -0.010, -0.002, 0.0020), (0.095, -0.006, -0.004, 0.0012),
                                          (0.097, -0.0053, -0.0046, 0.0006)):
            bevel = min(0.003, (right - left) * 0.56)
            points = [(left, y, z - thickness / 2), (right, y, z - thickness / 2),
                      (right - bevel, y, z + thickness / 2), (left, y, z + thickness / 2)]
            points = [(x * side, y, pz) for x, y, pz in points]
            rings.append(points if side == -1 else points[::-1])
        blade = ring_surface('厨房剪_剪片与独立刃面', rings, [steel, edge], caps=(True, True))
        for face in blade.data.polygons:
            face.use_smooth = False
            if face.index < 32 and face.index % 4 == 1:
                face.material_index = 1
        loops = []
        for i in range(72):
            angle = tau * i / 72
            loops.append([(side * (0.022 + (width + 0.0049 * cos(a)) * cos(angle)),
                           -0.060 + (height + 0.0052 * cos(a)) * sin(angle),
                           0.006 - 0.006 * sin(a)) for a in (tau * k / 18 for k in range(18))])
        if side < 0:
            loops.reverse()
        grip = ring_surface('厨房剪_闭合人体工学指圈', loops, [nylon, rubber], closed_rows=True)
        for face in grip.data.polygons:
            face.material_index = int(5 <= face.index % 18 <= 11)
        neck = rounded_box('厨房剪_指圈承力接头', (side * 0.016, -0.031, 0.0065), (0.013, 0.029, 0.010), 0.004, nylon)
        neck.rotation_euler.z = side * -0.36
        for obj in (blade, grip, neck):
            obj.parent = hinge
        hinge.rotation_euler.z = side * 0.112
        parts.extend((hinge, blade, grip, neck))
    parts.extend((
        cylinder('厨房剪_双剪片连接轴', (0, 0, 0.0082), 0.0050, 0.008, steel),
        cylinder('厨房剪_低圆沉头销', (0, 0, 0.0127), 0.0061, 0.0021, edge),
        rounded_box('厨房剪_销头槽线', (0, 0, 0.01377), (0.0075, 0.00075, 0.00015), 0.00005, nylon),
    ))
    return parts


def food_container():
    glass = room_material('保鲜盒_透亮硼硅玻璃', (0.91, 0.97, 0.94), 0.092)
    bsdf = glass.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Transmission Weight'].default_value = 0.94
    bsdf.inputs['IOR'].default_value = 1.47
    lid = room_material('保鲜盒_炭青聚丙烯盖', (0.12, 0.211, 0.181), 0.43)
    gasket = room_material('保鲜盒_茶白硅胶密封唇', (0.54, 0.62, 0.54), 0.55)
    profile = ((0.173, 0.114, 0.000, 0.015), (0.183, 0.124, 0.004, 0.018),
               (0.191, 0.132, 0.014, 0.019), (0.201, 0.142, 0.053, 0.021),
               (0.205, 0.146, 0.057, 0.023), (0.204, 0.145, 0.060, 0.023),
               (0.193, 0.134, 0.060, 0.019), (0.190, 0.131, 0.055, 0.018),
               (0.181, 0.122, 0.017, 0.016), (0.173, 0.114, 0.009, 0.014))
    vessel = ring_surface('保鲜盒_含完整内腔与圆口的厚玻璃',
                          [list(rounded_rectangle(*row, 16)) for row in profile], [glass], caps=(True, True))
    rim_profile = ((0.190, 0.133, 0.0575, 0.018), (0.198, 0.141, 0.0575, 0.021),
                   (0.198, 0.141, 0.0620, 0.021), (0.190, 0.133, 0.0620, 0.018))
    seal = ring_surface('保鲜盒_可取出的硅胶密封圈', [list(rounded_rectangle(*r, 16)) for r in rim_profile],
                        [gasket], closed_rows=True)
    parts = [vessel, seal, rounded_box('保鲜盒_独立盒盖', (0, 0, 0.0655), (0.210, 0.151, 0.010), 0.0047, lid),
             rounded_box('保鲜盒_盖中央浅内纹', (0, 0, 0.0704), (0.165, 0.106, 0.0018), 0.0008, lid)]
    for side in (-1, 1):
        for position, angle in (((0, side * 0.074, 0.060), 0), ((side * 0.1035, 0, 0.060), pi / 2)):
            latch = rounded_box('保鲜盒_活动扣翼', position, (0.054, 0.010, 0.023), 0.0039, lid)
            latch.rotation_euler.z = angle
            parts.append(latch)
            lip = rounded_box('保鲜盒_扣翼下沿止滑', (position[0], position[1], 0.0485), (0.045, 0.013, 0.0035), 0.0015, lid)
            lip.rotation_euler.z = angle
            parts.append(lip)
    return parts


def print_mark(name, label, position, size, material):
    font = bpy.data.curves.new(name, 'FONT')
    font.body, font.size, font.align_x, font.align_y = label, size, 'CENTER', 'CENTER'
    obj = bpy.data.objects.new(name, font)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = position
    obj.data.materials.append(material)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target='MESH')
    uv = obj.data.uv_layers.new(name='印刷UV')
    for loop in obj.data.loops:
        uv.data[loop.index].uv = (Vector(obj.data.vertices[loop.vertex_index].co).xy / size)
    return obj


def remote_control():
    shell = room_material('遥控器_消光墨绿壳', (0.035, 0.062, 0.055), 0.51)
    edge = room_material('遥控器_底壳细砂面', (0.017, 0.027, 0.024), 0.58)
    keys = room_material('遥控器_柔触胶键', (0.074, 0.103, 0.092), 0.67)
    white = room_material('遥控器_暖灰印刷', (0.66, 0.72, 0.65), 0.73)
    signal = room_material('遥控器_暗红红外窗', (0.069, 0.014, 0.018), 0.17)
    power = room_material('遥控器_朱砂色待机键', (0.32, 0.072, 0.044), 0.59)
    parts = [rounded_box('遥控器_下盖与握持弧', (0, 0, 0.005), (0.044, 0.176, 0.010), 0.0048, edge),
             rounded_box('遥控器_上下壳分缝', (0, 0, 0.0092), (0.044, 0.176, 0.001), 0.00048, keys),
             rounded_box('遥控器_上盖面板', (0, 0, 0.013), (0.044, 0.176, 0.0076), 0.0035, shell),
             rounded_box('遥控器_独立换电池盖', (0, -0.040, 0.0010), (0.033, 0.066, 0.002), 0.0009, shell),
             rounded_box('遥控器_红外透镜', (0, 0.087, 0.0104), (0.029, 0.0045, 0.010), 0.002, signal)]
    pad_y = 0.027
    pad = ((0.016, 0.0166), (0.0162, 0.0185), (0.0150, 0.0201), (0.0086, 0.0201),
           (0.0080, 0.0186), (0.0080, 0.0166))
    rings = [[(r * cos(tau * i / 64), pad_y + r * sin(tau * i / 64), z) for i in range(64)] for r, z in pad]
    parts.append(ring_surface('遥控器_四向环形导航键', rings, [keys], closed_rows=True))
    parts.append(cylinder('遥控器_独立确认键', (0, pad_y, 0.0186), 0.0066, 0.0035, edge))
    parts.append(print_mark('遥控器_确认印刷', 'OK', (0, pad_y, 0.02038), 0.0049, white))
    for angle in (0, pi / 2, pi, 3 * pi / 2):
        glyph = print_mark('遥控器_导航印刷', '^', (0.0118 * sin(angle), pad_y + 0.0118 * cos(angle), 0.02017), 0.0049, white)
        glyph.rotation_euler.z = -angle
        parts.append(glyph)
    for x, y, key, mat in ((-0.012, 0.069, 'I', power), (0.012, 0.069, 'IN', keys),
                            (-0.012, -0.002, '<', keys), (0.012, -0.002, 'HOME', keys),
                            (-0.012, -0.019, '+', keys), (0.012, -0.019, 'CH', keys),
                            (-0.012, -0.036, '-', keys), (0.012, -0.036, 'M', keys),
                            (-0.012, -0.061, '1', keys), (0, -0.061, '2', keys), (0.012, -0.061, '3', keys)):
        parts.append(rounded_box('遥控器_低行程胶键', (x, y, 0.0179), (0.0101, 0.010, 0.0042), 0.002, mat))
        parts.append(print_mark('遥控器_胶键标识', key, (x, y, 0.02004), 0.0032 if len(key) > 2 else 0.0052, white))
    for y in (-0.022, -0.026, -0.030):
        parts.append(rounded_box('遥控器_电池盖推拉棱', (0, y, 0.00045), (0.012, 0.001, 0.0009), 0.00035, keys))
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'entry-daypack/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'kitchen-storage/house.blend')
    parser.add_argument('--build-only', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    counter = scene.objects['A123'].location.z
    table = scene.objects['living-coffee-table']
    table_z = max((table.matrix_world @ obj.matrix_world @ Vector(corner)).z
                  for obj in table.instance_collection.all_objects if obj.type == 'MESH' for corner in obj.bound_box)
    positions = (
        (SCISSORS, kitchen_scissors, (9.22, 8.40, counter), -0.54, 'kitchen-scissors', (8.84, 8.30, 1.25), 61),
        (CONTAINER, food_container, (9.31, 5.991, counter), -0.13, 'kitchen-food-container', (8.93, 5.77, 1.27), 63),
        (REMOTE, remote_control, (2.278, 6.77, table_z), 0.17, 'living-remote-control', (2.60, 6.59, 0.83), 59),
    )
    for asset, build, center, angle, name, eye, lens in positions:
        place_new(asset, build(), center, angle)
        scene_camera(scene, name, eye, center, lens)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    if not args.build_only:
        for _, _, _, _, name, _, _ in positions:
            scene.camera = scene.objects[name]
            scene.render.filepath = str(RENDERS / f'{name}.png')
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
