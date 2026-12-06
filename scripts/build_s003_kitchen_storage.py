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
from build_s003_living import LIBRARY, RENDERS, cylinder, own_collection, place_new, room_material, write_asset_package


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


def remote_case(name, rows, material, tapered=False):
    rings = []
    for width, depth, height, radius in rows:
        outline = rounded_rectangle(width, depth, height, radius, 18)
        # 发射端略宽，掌根端收窄，面板沿用同一条外轮廓。
        rings.append([(x * (0.96 + 0.08 * y / depth) if tapered else x, y, z) for x, y, z in outline])
    return ring_surface(name, rings, [material], caps=(True, True))


def remote_recess(panel, cutter):
    bpy.context.view_layer.update()
    cut = panel.modifiers.new('嵌件沉位', 'BOOLEAN')
    cut.object = cutter
    bpy.context.view_layer.objects.active = panel
    bpy.ops.object.modifier_apply(modifier=cut.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def remote_control():
    metal = room_material('遥控器_雾橄榄阳极铝', (.19, .214, .159), .38, .88)
    panel = room_material('遥控器_墨绿磨砂面板', (.019, .028, .024), .51)
    keys = room_material('遥控器_深灰低行程胶键', (.052, .066, .058), .57)
    white = room_material('遥控器_暖灰印刷', (.59, .63, .57), .71)
    signal = room_material('遥控器_烟黑红外窗', (.015, .009, .010), .24)
    power = room_material('遥控器_低饱和陶红待机键', (.13, .040, .028), .56)
    base = remote_case('遥控器_收腰阳极铝握壳', (
        (.0315, .1640, 0., .0073), (.0337, .1670, .0007, .0080),
        (.0385, .1728, .0031, .0094), (.0418, .1764, .0072, .0104),
        (.0422, .1770, .0097, .0105), (.0418, .1766, .0110, .0103),
        (.0404, .1752, .01180, .0099)), metal, tapered=True)
    top = remote_case('遥控器_内嵌控制面板', (
        (.0390, .1736, .01140, .0092), (.0394, .1742, .01186, .0093),
        (.0389, .1737, .01232, .0091), (.0378, .1726, .01255, .0087)), panel, tapered=True)
    recess = remote_case('遥控器_电池盖沉位切形', (
        (.0268, .0658, -.001, .0049), (.0268, .0658, .0029, .0049)), metal)
    recess.location.y = -.037
    remote_recess(base, recess)
    lid = remote_case('遥控器_齐平阳极铝电池盖', (
        (.0260, .0650, .00014, .0045), (.0264, .0654, .00049, .0047),
        (.0264, .0654, .0030, .0047)), metal)
    lid.location.y = -.037
    recess = rounded_box('遥控器_红外窗切口', (0., .0870, .0074), (.0220, .0090, .0039), .0009, signal)
    remote_recess(base, recess)
    lens = rounded_box('遥控器_窄条嵌入式红外窗', (0., .0850, .0074), (.0216, .0065, .0035), .00075, signal)
    parts = [base, top, lid, lens]
    pad_y = 0.027
    pad = ((.0140, .01236), (.0142, .01302), (.0138, .0140), (.0075, .0140),
           (.0071, .01340), (.0071, .01236))
    rings = [[(r * cos(tau * i / 64), pad_y + r * sin(tau * i / 64), z) for i in range(64)] for r, z in pad]
    parts.append(ring_surface('遥控器_四向环形导航键', rings, [keys], closed_rows=True))
    parts.append(cylinder('遥控器_独立确认键', (0, pad_y, .01306), .0062, .00152, panel, vertices=56))
    parts.append(print_mark('遥控器_确认印刷', 'OK', (0, pad_y, .01384), .0038, white))
    for angle in (0, pi / 2, pi, 3 * pi / 2):
        glyph = print_mark('遥控器_导航印刷', '^', (.0106 * sin(angle), pad_y + .0106 * cos(angle), .01402),
                           .0039, white)
        glyph.rotation_euler.z = -angle
        parts.append(glyph)
    for x, y, key, mat in ((-.0105, .067, 'I', power), (.0105, .067, 'INPUT', keys),
                            (-.0105, -.003, '<', keys), (.0105, -.003, 'HOME', keys),
                            (-.0109, -.067, '<<', keys), (0., -.067, '>||', keys), (.0109, -.067, '>>', keys)):
        parts.append(rounded_box('遥控器_独立胶键', (x, y, .01312), (.0088, .0072, .00156), .00067, mat))
        parts.append(print_mark('遥控器_耐磨丝印', key, (x, y, .01392), .0028 if len(key) > 2 else .0036, white))
    for x, label in ((-.0097, 'VOL'), (.0097, 'CH')):
        parts.append(rounded_box('遥控器_双端连体摇键', (x, -.031, .01318), (.0088, .024, .00174), .00068, keys))
        for dy, mark, size in ((.0074, '+', .0040), (0., label, .00265), (-.0074, '-', .0040)):
            parts.append(print_mark('遥控器_摇键丝印', mark, (x, -.031 + dy, .01407), size, white))
    bpy.context.view_layer.update()
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'entry-daypack/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'kitchen-storage/house.blend')
    parser.add_argument('--build-only', action='store_true')
    parser.add_argument('--remote-candidate', type=Path, help='在正式库外输出遥控器候选')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if args.remote_candidate:
        directory = args.remote_candidate.resolve()
        if directory.name != REMOTE or directory.is_relative_to(LIBRARY):
            parser.error(f'请在正式库之外指定 {REMOTE} 目录')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(REMOTE, remote_control(), (0, 0, 0)), directory)
        return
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
