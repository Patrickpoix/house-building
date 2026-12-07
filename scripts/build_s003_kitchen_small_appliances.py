"""制作独立的微波炉、双槽烤面包机和安装式吸顶灯。"""

import argparse
from math import pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s001_whitebox import HEIGHT
from build_s003_bedroom import STAGES
from build_s003_cooking_station import satin_steel
from build_s003_cooktop import scene_camera
from build_s003_counter_seating_and_doors import hinge
from build_s003_dining import rounded_rectangle
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import lathe, rod
from build_s003_kitchen_storage import print_mark
from build_s003_laundry_and_desk import bore
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, RENDERS, cylinder, mesh_object, own_collection, place_new, room_material, write_asset_package
from build_s003_reusable_openings import parent_parts, rectangle
from build_s003_table_setting import place_repeated

MICROWAVE, TOASTER, CEILING_LIGHT = "A189", "A190", "A191"
CEILING_LIGHT_SOURCES = ("卫浴_吸顶灯", "家政间_吸顶灯", "玄关_暖白吸顶灯")
CEILING_LIGHT_PLACEHOLDERS = ("卫浴_吸顶灯边圈", "卫浴_吸顶灯罩", "家政间_吸顶灯灯座",
                              "家政间_吸顶灯灯罩", "玄关_吸顶灯安装座", "玄关_吸顶灯乳白罩")
VIEWS = {
    "kitchen-small-appliances": ((8.24, 5.66, 1.54), (9.33, 5.37, 1.04), 36),
    "bathroom-ceiling-light": ((6.58, 1.31, 1.67), (5.58, 1.40, 2.98), 33),
}


def microwave_screen(material):
    x_range, z_range, y = (-0.204, 0.112), (0.052, 0.254), -0.159
    vertices, faces = [], []
    for axis, steps in ((0, 125), (2, 84)):
        anchor = x_range if axis == 0 else z_range
        for i in range(1, steps):
            center = anchor[0] + i * (anchor[1] - anchor[0]) / steps
            narrow = (center - 0.00024, center + 0.00024)
            xs, zs = (narrow, z_range) if axis == 0 else (x_range, narrow)
            depth = y - axis * 0.00010
            first = len(vertices)
            vertices.extend(((xs[0], depth, zs[0]), (xs[1], depth, zs[0]),
                             (xs[1], depth, zs[1]), (xs[0], depth, zs[1])))
            faces.append(tuple(range(first, first + 4)))
    screen = mesh_object("微波炉_门内屏蔽网", vertices, faces, [material])
    uv = screen.data.uv_layers.new(name="屏蔽网UV")
    for loop in screen.data.loops:
        x, _, z = vertices[loop.vertex_index]
        uv.data[loop.index].uv = ((x - x_range[0]) / (x_range[1] - x_range[0]),
                                  (z - z_range[0]) / (z_range[1] - z_range[0]))
    return screen


def face_loft(name, x, z, sections, material, *, solid=False):
    rings = [[(x + u, depth, z + v) for u, v, _ in rounded_rectangle(w, h, 0, radius, 18)]
             for w, h, radius, depth in sections]
    return ring_surface(name, rings, [material], caps=(solid, solid), closed_rows=not solid)


def microwave():
    finish = room_material("微波炉_玄武灰细砂钢板", (.077, .074, .064), .46, .16)
    interior = room_material("微波炉_暖灰易清洁内胆", (0.40, 0.41, 0.37), 0.42, 0.11)
    charcoal = room_material("微波炉_暖煤灰面框和密封件", (.042, .040, .035), .42)
    metal = room_material("微波炉_暗银缎面拉手与旋钮", (.19, .181, .159), .32, .78)
    glass = room_material("微波炉_中性烟灰观察玻璃", (.027, .029, .028), .12)
    glass.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = .45
    plate = room_material("微波炉_旋转盘钠钙玻璃", (0.80, 0.89, 0.83), 0.14)
    plate.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 1.0
    steel = satin_steel(MICROWAVE, keep_existing=True)
    panel_light = room_material("微波炉_暖灰丝印", (.47, .455, .409), .57)
    wrap_sections = ((.460, .269, .011, .164), (.464, .273, .013, .159),
                     (.464, .273, .013, -.135), (.460, .269, .011, -.145),
                     (.450, .259, .008, -.145), (.460, .269, .010, -.132),
                     (.460, .269, .010, .153), (.453, .262, .008, .164))
    wrap = face_loft("微波炉_连续圆肩外壳", 0, .154, wrap_sections, finish)
    for index in range(7):
        tool = rounded_box("侧面排风槽刀具", (.232, .074, .190 + index * .0065),
                           (.014, .071, .0028), .00125, charcoal)
        bore(wrap, tool)
    for face in wrap.data.polygons:
        if abs(face.normal.x) > .99999:
            face.use_smooth = False
    shell = [wrap, rounded_box("微波炉_独立嵌入背盖", (0, .163, .154), (.458, .024, .267), .006, finish)]
    shell.extend(rectangle("微波炉_五面连续加热舱", (-0.034, -0.003, 0.154), 0.349, 0.237, 0.287, 0.009, interior))
    shell.append(rounded_box("微波炉_内胆背面", (-0.034, 0.135, 0.154), (0.339, 0.014, 0.227), 0.008, interior))
    shell.append(rounded_box("微波炉_磁控管侧舱围护", (0.174, 0.011, 0.149), (0.097, 0.302, 0.247), 0.009, charcoal))
    shell.extend(rectangle("微波炉_内腔前止口", (-0.036, -0.139, 0.152), 0.377, 0.262, 0.013, 0.022, charcoal))
    shell.append(cylinder("微波炉_三角传动轴盖", (-0.034, -0.007, 0.050), 0.026, 0.019, charcoal, vertices=36))
    gl = lathe("微波炉_独立凸边玻璃转盘", plate, [(0.087, 0.060), (0.112, 0.060), (0.117, 0.063),
                 (0.117, 0.068), (0.112, 0.072), (0.109, 0.070), (0.103, 0.066), (0.077, 0.066)], 0.060, 0.066)
    gl.location = (-0.034, -0.007, 0)
    shell.append(gl)
    for x in (-0.188, 0.183):
        for y in (-0.108, 0.128):
            shell.append(cylinder("微波炉_耐温防滑脚垫", (x, y, 0.011), 0.013, 0.022, charcoal, vertices=24))
    # 操作带在外壳圆肩内收尾，前盖与门面齐平，侧面不再有向外凸出的立棱。
    console_sections = ((.087, .259, .008, -.133), (.091, .268, .011, -.143),
                        (.091, .268, .011, -.156), (.089, .268, .010, -.174),
                        (.086, .265, .009, -.178), (.082, .261, .007, -.180))
    console = face_loft("微波炉_内收圆肩操作带", .184, .154, console_sections, charcoal, solid=True)
    bore(console, rounded_box("待机窗切体", (.184, -.182, .221), (.060, .014, .025), .003, charcoal))
    shell.extend((console, rounded_box("微波炉_嵌入待机窗", (.184, -.1755, .221), (.059, .006, .024), .002, glass)))
    dial = rod("微波炉_单枚旋按式编码盘", (.184, -.178, .107), (.184, -.195, .107), .0235, metal)
    shell.append(dial)
    shell.append(rounded_box("微波炉_旋钮细索引", (.184, -.1952, .124), (.0013, .0006, .006),
                             .00025, panel_light))
    standby = rod("微波炉_平置取消键", (.184, -.1785, .161), (.184, -.182, .161), .0088, metal)
    shell.append(standby)
    for label, z in (("START", .066), ("STOP", .146)):
        mark = print_mark(f"微波炉_{label}丝印", label, (.184, -.18004, z), .006, panel_light)
        mark.rotation_euler.x = pi / 2
        shell.append(mark)
    pivot = hinge("微波炉_门左铰轴", (-0.225, -0.166, 0))
    edge_sections = ((.362, .263, .009, -.149), (.366, .269, .011, -.154),
                     (.366, .269, .011, -.177), (.362, .265, .009, -.181),
                     (.325, .209, .0075, -.181), (.322, .206, .006, -.177),
                     (.318, .202, .005, -.155), (.322, .206, .007, -.149))
    closing = [face_loft("微波炉_一体浅框门扇", -.046, .153, edge_sections, charcoal)]
    closing.append(rounded_box("微波炉_内收烟灰观察玻璃", (-.046, -.173, .153), (.325, .007, .209), .003, glass))
    closing.append(microwave_screen(charcoal))
    closing.extend(rectangle("微波炉_内门屏蔽层止口", (-0.057, -0.154, 0.153), 0.290, 0.214, 0.006, 0.013, steel))
    grab = [(x, y, .041) for x, y in ((-.006, -.172), (-.004, -.187), (.003, -.202),
                                     (.013, -.211), (.103, -.211), (.113, -.203),
                                     (.121, -.187), (.123, -.172))]
    closing.append(tube("微波炉_低位短横桥形把手", grab, .0077, metal, 20))
    return [*shell, parent_parts(pivot, closing), *closing]


def toaster():
    enamel = room_material("面包机_灰米色细砂涂钢", (.385, .346, .270), .43, .17)
    polymer = room_material("面包机_暖炭隔热底座", (.041, .039, .032), .49)
    trim = room_material("面包机_暖银缎面金属", (.39, .358, .293), .33, .85)
    heating = room_material("面包机_镍铬发热丝冷态", (0.24, 0.179, 0.135), 0.47, 0.70)
    steel = satin_steel(TOASTER, keep_existing=True)
    # 底部缩进、侧面最宽处和上肩分别放样，薄冠板沿外壳切线落座。
    shell_profile = ((.282, .150, .022, .029), (.294, .159, .027, .034),
                     (.300, .167, .039, .037), (.303, .171, .062, .039),
                     (.303, .171, .111, .039), (.300, .168, .132, .038),
                     (.294, .162, .146, .036), (.285, .154, .157, .033),
                     (.277, .147, .162, .030), (.272, .142, .164, .028))
    body = ring_surface("面包机_连续收肩涂钢机壳",
                        [list(rounded_rectangle(*section, 24)) for section in shell_profile],
                        [enamel], caps=(True, True))
    smooth_shell = body.copy()
    smooth_shell.data = body.data.copy()
    bpy.context.collection.objects.link(smooth_shell)
    crown_profile = ((.269, .139, .162, .026), (.271, .141, .164, .027),
                      (.276, .146, .1655, .029), (.276, .146, .168, .029),
                      (.272, .142, .171, .027))
    cap = ring_surface("面包机_薄缎面双槽冠板",
                       [list(rounded_rectangle(*section, 24)) for section in crown_profile],
                       [trim], caps=(True, True))
    base = rounded_box("面包机_内缩隔热底座", (0, 0, .0155), (.284, .153, .016), .007, polymer)
    parts = [base, body, cap]
    for y in (-0.037, 0.037):
        cutter = rounded_box("面包槽加工体", (0, y, 0.137), (0.244, 0.039, 0.103), 0.007, polymer)
        bpy.context.view_layer.objects.active = cutter
        bpy.ops.object.modifier_apply(modifier=cutter.modifiers[0].name)
        for section in (body, cap):
            cut = section.modifiers.new("加工真实贯通槽口", "BOOLEAN")
            cut.object = cutter
            bpy.context.view_layer.objects.active = section
            bpy.ops.object.modifier_apply(modifier=cut.name)
        bpy.data.objects.remove(cutter, do_unlink=True)
        for nudge in (-0.017, 0.017):
            parts.append(rounded_box("面包机_独立槽内反射钢片", (0, y + nudge, 0.126), (0.234, 0.004, 0.071), 0.0018, steel))
            for z in (0.108, 0.121, 0.134, 0.146):
                parts.append(rod("面包机_槽内发热丝", (-0.108, y + nudge * 0.85, z),
                                 (0.108, y + nudge * 0.85, z), 0.0009, heating))
        for x in (-0.087, -0.043, 0, 0.043, 0.087):
            parts.append(rod("面包机_升降承托杆", (x, y - 0.015, 0.092), (x, y + 0.015, 0.092), 0.0017, steel))
    bore(body, rounded_box("升降拨杆槽刀具", (.150, 0, .113), (.023, .012, .064), .004, polymer))
    parts.append(rounded_box("面包机_内凹滑槽背衬", (.139, 0, .113), (.004, .014, .066), .002, polymer))
    parts.append(rod("面包机_弹臂轴", (.137, 0, .136), (.169, 0, .136), .0035, trim))
    parts.append(rounded_box("面包机_隔热宽扁拨柄", (.170, 0, .136), (.019, .048, .011), .005, polymer))
    bore(body, rounded_box("集屑盘面凹口刀具", (.146, 0, .038), (.019, .106, .010), .0028, polymer))
    # 开口切碎的外壳面沿用冲压面的原法线，切壁独立着色，保持反光连续。
    normals = body.modifiers.new("冲压面连续法线", 'DATA_TRANSFER')
    normals.object = smooth_shell
    normals.use_loop_data = True
    normals.data_types_loops = {'CUSTOM_NORMAL'}
    normals.loop_mapping = 'POLYINTERP_NEAREST'
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.modifier_apply(modifier=normals.name)
    original_surface = smooth_shell.data
    bpy.data.objects.remove(smooth_shell, do_unlink=True)
    bpy.data.meshes.remove(original_surface)
    continuous = [normal.vector.copy() for normal in body.data.corner_normals]
    for face in body.data.polygons:
        if face.material_index:
            for loop in face.loop_indices:
                continuous[loop] = face.normal
    body.data.normals_split_custom_set(continuous)
    parts.append(rounded_box("面包机_可抽拉集屑盘面", (.142, 0, .038), (.012, .103, .008), .0024, trim))
    dial = cylinder("面包机_同轴火候旋钮", (.155, 0, .060), .0135, .016, trim, vertices=48)
    dial.rotation_euler.y = pi / 2
    parts.append(dial)
    parts.append(rounded_box("面包机_旋钮索引", (.163, 0, .068), (.0006, .0012, .004), .00022, polymer))
    for x in (-0.113, 0.113):
        for y in (-0.057, 0.057):
            parts.append(cylinder("面包机_四只橡胶脚垫", (x, y, 0.0047), 0.011, 0.0094, polymer, vertices=24))
    return parts


def ceiling_light():
    rim = room_material("吸顶灯_哑光陶白铝圈", (0.72, 0.705, 0.645), 0.40, 0.09)
    lens = room_material("吸顶灯_奶白蛋白扩散罩", (0.84, 0.78, 0.65), 0.27)
    shader = lens.node_tree.nodes["Principled BSDF"]
    shader.inputs["Emission Color"].default_value = (1, 0.87, 0.67, 1)
    shader.inputs["Emission Strength"].default_value = 1.35
    back = cylinder("吸顶灯_背部安装罐", (0, 0, -0.007), 0.128, 0.014, rim, vertices=72)
    bezel = lathe("吸顶灯_旋扣边框", rim, [(0.113, -0.044), (0.133, -0.043), (0.141, -0.034),
                  (0.141, -0.023), (0.138, -0.015), (0.125, -0.005), (0.118, -0.005), (0.117, -0.034)], -0.044, -0.034)
    cover = lathe("吸顶灯_前侧连续弧形漫射罩", lens, [(0.041, -0.049), (0.100, -0.047),
                  (0.118, -0.043), (0.121, -0.038), (0.119, -0.036), (0.109, -0.035)], -0.049, -0.035)
    return [back, bezel, cover]


def remove_ceiling_light_placeholders(scene):
    for obj in list(scene.objects):
        if obj.type == "MESH" and obj.name.startswith(CEILING_LIGHT_PLACEHOLDERS):
            bpy.data.objects.remove(obj, do_unlink=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=STAGES / "kitchen-modules/house.blend")
    parser.add_argument("--output", type=Path, default=STAGES / "small-appliances/house.blend")
    parser.add_argument("--build-only", action="store_true")
    candidate = parser.add_mutually_exclusive_group()
    candidate.add_argument("--microwave-candidate", type=Path)
    candidate.add_argument("--toaster-candidate", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.microwave_candidate or args.toaster_candidate:
        asset, build, folder = ((MICROWAVE, microwave, args.microwave_candidate) if args.microwave_candidate
                                else (TOASTER, toaster, args.toaster_candidate))
        folder = folder.resolve()
        if folder.name != asset or folder.is_relative_to(LIBRARY):
            parser.error(f"请指定正式库外的 {asset} 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(asset, build(), (0, 0, 0)), folder)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error("输出工程需与输入工程分开")
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    top = scene.objects["A123"].location.z
    place_new(MICROWAVE, microwave(), (9.46, 5.05, top), -pi / 2)
    place_new(TOASTER, toaster(), (9.55, 5.69, top), pi)
    lights = [obj for obj in scene.objects if obj.type == "LIGHT" and obj.name.startswith(CEILING_LIGHT_SOURCES)]
    if not lights:
        raise ValueError("未找到现有吸顶灯的光源位置")
    placements = [(Vector((light.location.x, light.location.y, HEIGHT)), 0) for light in lights]
    remove_ceiling_light_placeholders(scene)
    place_repeated(CEILING_LIGHT, ceiling_light(), placements)
    for name, view in VIEWS.items():
        scene_camera(scene, name, *view)
    scene.camera = scene.objects["kitchen-small-appliances"]
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    if args.build_only:
        return
    for name in VIEWS:
        scene.camera = scene.objects[name]
        scene.render.filepath = str(RENDERS / f"{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
