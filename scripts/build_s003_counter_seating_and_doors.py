"""发布窗边高桌、高脚椅、入户门及共用的湿区门。"""

import argparse
from math import copysign, cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bedroom import STAGES
from build_s003_bookshelf_study import board, white_oak_material
from build_s003_cooktop import scene_camera
from build_s003_kitchen_props import rod
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, RENDERS, cylinder, mesh_object, own_collection, place_new, room_material
from build_s003_living import write_asset_package
from build_s003_reusable_openings import DOOR, cut_mortise, hinge_knuckle, hinged_door, parent_parts
from build_s003_reusable_openings import rectangle, return_lever, selected_opening, wood_board

STOOL, TABLE, ENTRY, WET = "A182", "A183", "A184", "A185"
TABLE_POS = (5.94, 9.565, 0.002)
STOOL_POS = (5.97, 9.415, 0.002)
TABLE_WIDTH, TABLE_DEPTH, TABLE_HEIGHT = 1.49, 0.454, 0.904
SEAT_HEIGHT = 0.633
VIEWS = {
    "dining-window-counter": ((7.35, 8.23, 1.47), (5.97, 9.51, 0.62), 31),
    "dining-stool-joints": ((6.61, 8.56, 0.91), (5.99, 9.38, 0.58), 37),
    "entry-door-exterior": ((10.18, -2.72, 1.47), (8.69, 0.05, 1.13), 36),
    "entry-door-interior": ((8.56, 2.49, 1.47), (8.67, 0.15, 1.10), 26),
    "bathroom-wet-door": ((8.41, 1.73, 1.49), (7.24, 0.95, 1.15), 24),
}


def furniture():
    oak, _ = white_oak_material("窗边高桌_自然油白橡", "WoodUV")
    powder = room_material("窗边家具_灰绿细纹粉末涂层", (0.115, 0.154, 0.136), 0.43, 0.16)
    rubber = room_material("窗边家具_深灰防滑脚套", (0.043, 0.048, 0.040), 0.8)
    fastener = room_material("窗边家具_磷化钢五金", (0.09, 0.093, 0.083), 0.33, 0.68)
    return oak, powder, rubber, fastener


def window_table(materials):
    oak, powder, rubber, fastener = materials
    slab = board("窗桌_整块圆边白橡台板", (0, 0, TABLE_HEIGHT - 0.020),
                 (TABLE_WIDTH, TABLE_DEPTH, 0.040), oak, 0, 0.37)
    slab.modifiers[0].width, slab.modifiers[0].segments = 0.013, 6
    parts = [slab]
    for x in (-0.664, 0.664):
        for y in (-0.165, 0.165):
            parts.append(rounded_box("窗桌_焊接矩管腿", (x, y, 0.432), (0.034, 0.034, 0.852), 0.003, powder))
            parts.append(rounded_box("窗桌_包底静音尼龙脚座", (x, y, 0.005), (0.037, 0.037, 0.010), 0.002, rubber))
        for z in (0.203, 0.841):
            parts.append(rounded_box("窗桌_端框连撑", (x, 0, z), (0.028, 0.327, 0.025), 0.002, powder))
        parts.append(rounded_box("窗桌_台面下可拆连接耳", (x, -0.059, 0.858),
                                 (0.083, 0.072, 0.014), 0.004, powder))
        for side in (-1, 1):
            parts.append(cylinder("窗桌_固定台板螺钉", (x + side * 0.028, -0.059, 0.850), 0.006, 0.005, fastener, vertices=24))
    for z in (0.228, 0.841):
        parts.append(rounded_box("窗桌_后侧抗侧移长撑", (0, 0.165, z), (1.322, 0.030, 0.026), 0.003, powder))
    return parts


def bent_wood(name, rings, oak, grain_axis):
    part = ring_surface(name, rings, [oak], (True, True))
    uv = part.data.uv_layers.active
    uv.name = "WoodUV"
    for face in part.data.polygons:
        normal_axis = max(range(3), key=lambda axis: abs(face.normal[axis]))
        axes = [axis for axis in range(3) if axis != normal_axis]
        grain = grain_axis if grain_axis in axes else axes[-1]
        cross = next(axis for axis in axes if axis != grain)
        for index in face.loop_indices:
            point = part.data.vertices[part.data.loops[index].vertex_index].co
            uv.data[index].uv = (point[cross] * 2, point[grain] * 2)
    return part


def counter_stool(materials):
    oak, powder, rubber, fastener = materials
    parts = []
    feet_y, knees_y = (-0.215, 0.207), (-0.150, 0.132)
    for side in (-1, 1):
        for y, upper_y in zip(feet_y, knees_y):
            foot = (side * 0.197, y, 0.012)
            knee = (side * 0.164, upper_y, 0.603)
            parts.extend((rod("高脚椅_外撇粉末喷涂钢腿", foot, knee, 0.012, powder),
                          cylinder("高脚椅_四只橡胶脚垫", (foot[0], foot[1], 0.008), 0.0135, 0.016, rubber, vertices=32)))
        parts.append(rod("高脚椅_两侧承重横撑", (side * 0.181, -0.186, 0.284),
                         (side * 0.181, 0.168, 0.284), 0.009, powder))
        parts.append(rod("高脚椅_外露弯背立杆", (side * 0.164, -0.15, 0.589),
                         (side * 0.154, -0.214, 0.872), 0.010, powder))
        for y in (-0.111, 0.107):
            parts.append(cylinder("高脚椅_座面底部修配螺钉", (side * 0.144, y, 0.599), 0.006, 0.005, fastener, vertices=24))
    for y, z in ((0.178, 0.244), (-0.19, 0.253), (-0.149, 0.594), (0.132, 0.594)):
        half = 0.181 if z < 0.3 else 0.161
        parts.append(rod("高脚椅_前脚踏及座下撑管", (-half, y, z), (half, y, z), 0.010, powder))
    outline = []
    for factor, z in ((0.12, 0.601), (0.93, 0.600), (1.00, 0.608), (1.00, SEAT_HEIGHT),
                      (0.93, SEAT_HEIGHT + 0.003), (0.52, SEAT_HEIGHT - 0.009), (0.13, SEAT_HEIGHT - 0.014)):
        outline.append([
            (0.195 * factor * copysign(abs(cos(tau * i / 64)) ** 0.55, cos(tau * i / 64)),
             0.178 * factor * copysign(abs(sin(tau * i / 64)) ** 0.55, sin(tau * i / 64)), z)
            for i in range(64)
        ])
    parts.append(bent_wood("高脚椅_浅碟压弯白橡座面", outline, oak, 0))
    back = []
    for x, scale in ((-0.178, 0.68), (-0.174, 0.92), (-0.162, 1), (-0.13, 1.02),
                     (-0.065, 1.04), (0, 1.04), (0.065, 1.04), (0.13, 1.02),
                     (0.162, 1), (0.174, 0.92), (0.178, 0.68)):
        y = -0.187 - 0.027 * (x / 0.178) ** 2
        back.append([(x, y + dy * scale - dz * 0.17, 0.822 + dz * scale)
                     for dy, dz in ((0.006, -0.064), (0.010, -0.059), (0.010, 0.053), (0.005, 0.063),
                                    (-0.004, 0.064), (-0.010, 0.058), (-0.010, -0.058), (-0.004, -0.064))])
    parts.append(bent_wood("高脚椅_双向弧形白橡靠板", back, oak, 0))
    return parts


def hinge(name, position):
    pivot = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(pivot)
    pivot.location = position
    return pivot


def lever_set(prefix, x, center_y, half_thickness, z, material):
    parts = []
    for side in (-1, 1):
        y = center_y + side * half_thickness
        backplate = rounded_box(prefix + "_执手背座", (x, y, z), (0.041, 0.011, 0.106), 0.008, material)
        stem = rod(prefix + "_执手转轴", (x, y, z + 0.020), (x, y + side * 0.037, z + 0.020), 0.010, material)
        handle = rounded_box(prefix + "_圆边横执手", (x - 0.048, y + side * 0.038, z + 0.020),
                             (0.120, 0.019, 0.016), 0.007, material)
        parts.extend((backplate, stem, handle))
    return parts


def door_frame(prefix, width, height, depth, bottom, finish, seal, stop_y=0.011, stop_depth=0.015):
    fit = width - 0.008
    frame = rectangle(prefix + "_三维主框", (0, 0, height / 2), fit, height - 0.009, depth, 0.033, finish)
    bottom_rail = frame[-2]
    bottom_rail.scale.z = bottom / 0.033
    bottom_rail.location.z = bottom / 2
    stop_w, stop_h = fit - 0.058, height - 0.033 - bottom
    stops = rectangle(prefix + "_连续弹性止口", (0, stop_y, bottom + stop_h / 2),
                      stop_w, stop_h, stop_depth, 0.009, seal)
    stops[-2].location.z += 0.002
    return [*frame, *stops]


def sill_section(name, width, profile, material):
    vertices = [(x, y, z) for x in (-width / 2, width / 2) for y, z in profile]
    count = len(profile)
    faces = [tuple(reversed(range(count))), tuple(range(count, 2 * count))]
    for a in range(count):
        b = (a + 1) % count
        faces.append((a, b, b + count, a + count))
    obj = mesh_object(name, vertices, faces, [material])
    uv = obj.data.uv_layers.new(name="SillUV")
    distance = [0.0]
    for previous, current in zip(profile, [*profile[1:], profile[0]]):
        distance.append(distance[-1] + (Vector(current) - Vector(previous)).length)
    for face in obj.data.polygons:
        for loop in face.loop_indices:
            index = obj.data.loops[loop].vertex_index
            x, y, z = vertices[index]
            row = index % count or (count if face.index == count + 1 else 0)
            uv.data[loop].uv = (y, z) if face.index < 2 else (x, distance[row])
    bevel = obj.modifiers.new("踏边倒圆", "BEVEL")
    bevel.width, bevel.segments = 0.0006, 3
    obj.modifiers.new("挤型平面法线", "WEIGHTED_NORMAL")
    return obj


def entrance_sill(width, metal, gasket):
    threshold = (
        ((-0.0915, 0.0), (-0.018, 0.0), (-0.018, 0.009), (-0.027, 0.015),
         (-0.075, 0.0065), (-0.0915, 0.005)),
        ((-0.019, 0.0), (0.038, 0.0), (0.038, 0.009), (0.028, 0.0169),
         (-0.014, 0.0169), (-0.020, 0.012)),
        ((0.034, 0.0), (0.0915, 0.0), (0.0915, 0.0065), (0.046, 0.011), (0.034, 0.011)),
    )
    for profile, label, mat in zip(threshold, ("外坡排水踏件", "低位保温门槛盖", "内侧收口踏件"),
                                  (metal, gasket, metal), strict=True):
        yield sill_section("入户门_" + label, width, profile, mat)
    for y in (-0.061, -0.051, -0.041):
        z = 0.015 + (y + 0.027) * (0.015 - 0.0065) / (0.075 - 0.027)
        yield rounded_box("入户门_排水坡防滑棱", (0, y, z + 0.0004),
                          (width - 0.010, 0.0028, 0.0014), 0.00055, metal)


def entrance_hinge(axis_x, axis_y, frame_x, z, left, metal):
    radius, half_height, half_center = 0.009, 0.0455, 0.014
    fixed = [rounded_box("入户门_承重框侧翼板", (frame_x - 0.0003, axis_y + 0.025, z),
                         (0.0031, 0.025, 0.079), 0.0007, metal)]
    for sign in (-1, 1):
        low, high = sorted((z + sign * (half_center + 0.0007), z + sign * half_height))
        fixed.extend((
            hinge_knuckle("入户门_上下框侧承重铰节", axis_x, axis_y, low, high, radius, metal),
            rounded_box("入户门_框侧铰节延伸翼", (frame_x - 0.0003, axis_y + 0.0107, (low + high) / 2),
                        (0.0031, 0.011, high - low - 0.002), 0.00065, metal),
        ))
    fixed.extend((
        cylinder("入户门_三点通长铰销", (axis_x, axis_y, z), 0.0027, 2 * half_height + 0.001,
                 metal, vertices=36),
        cylinder("入户门_轴端封帽", (axis_x, axis_y, z + half_height + 0.00075),
                 0.0051, 0.0015, metal, vertices=36),
    ))
    moving = [
        hinge_knuckle("入户门_门扇中间铰节", axis_x, axis_y, z - half_center, z + half_center,
                      radius, metal),
        rounded_box("入户门_嵌入扇面铰页", (left + 0.023, 0.0425, z),
                    (0.047, 0.010, 0.026), 0.0012, metal),
    ]
    for offset in (-0.0075, 0.0075):
        moving.append(rod("入户门_铰页沉头固定件", (left + 0.024, 0.0468, z + offset),
                          (left + 0.024, 0.0477, z + offset), 0.0033, metal))
    return fixed, moving


def entrance_door(width, height):
    oak, _ = white_oak_material("入户门_户外油封白橡", "WoodUV")
    coating = room_material("入户门_灰绿喷涂框及实心背板", (0.12, 0.178, 0.155), 0.37, 0.15)
    gasket = room_material("入户门_碳灰EPDM止风密封", (0.036, 0.039, 0.036), 0.82)
    metal = room_material("入户门_深暖灰不锈锁具", (0.227, 0.191, 0.139), 0.33, 0.72)
    sill_metal = room_material("入户门_丝面阳极铝门槛", (0.20, 0.198, 0.180), 0.39, 0.78)
    parts = door_frame("入户门", width, height, 0.183, 0.014, coating, gasket, stop_y=-0.0335, stop_depth=0.009)
    old_sill = parts.pop(2)
    bpy.data.objects.remove(old_sill, do_unlink=True)
    parts.extend(entrance_sill(width - 0.008, sill_metal, gasket))
    core_w, core_h, center_z = width - 0.083, height - 0.063, (height - 0.063) / 2 + 0.018
    left = -core_w / 2
    axis_y = 0.052
    axis_x = left - 0.003
    frame_x = -(width - 0.008) / 2 + 0.033
    pivot = hinge("入户门_内开铰轴", (axis_x, axis_y, 0))
    moving = [rounded_box("入户门_保温压合门扇", (0, 0.014, center_z),
                          (core_w, 0.051, core_h), 0.003, coating)]
    # 户外侧窄槽由独立板件保留，能看见门扇侧缘和板缝深度。
    for side in (-1, 1):
        moving.append(wood_board("入户门_户外白橡周边梃", (side * (core_w / 2 - 0.034), -0.019, center_z),
                                 (0.068, 0.018, core_h), oak, 2))
    clear = core_w - 0.136
    for i in range(9):
        x = clear * ((i + 0.5) / 9 - 0.5)
        moving.append(wood_board("入户门_竖向白橡通长板", (x, -0.018, center_z),
                                 (clear / 9 - 0.0026, 0.019, core_h - 0.003), oak, 2))
    latch_x = core_w / 2 - 0.071
    for side, y in ((-1, -0.028), (1, 0.0395)):
        moving.extend(return_lever("入户门", latch_x, y, 1.041, side, metal, gasket))
        cover = cylinder("入户门_锁芯围座", (latch_x, y + side * 0.004, 0.935),
                         0.017, 0.008, metal, vertices=40)
        cover.rotation_euler.x = pi / 2
        plug = cylinder("入户门_分体锁芯", (latch_x, y + side * 0.0085, 0.935),
                        0.0098, 0.004, sill_metal, vertices=40)
        plug.rotation_euler.x = pi / 2
        cut_mortise(plug, rounded_box("入户门_钥匙入口", (latch_x, y + side * 0.011, 0.935),
                                      (0.0036, 0.009, 0.0112), 0.0007, gasket))
        moving.extend((cover, plug))
    for z in (0.28, 1.09, 1.90):
        cut_mortise(parts[0], cylinder("入户门_承重铰节让位", (axis_x, axis_y, z),
                                      0.0102, 0.096, coating, vertices=48))
        stationary, turning = entrance_hinge(axis_x, axis_y, frame_x, z, left, metal)
        parts.extend(stationary)
        moving.extend(turning)
    moving.append(rounded_box("入户门_门扇底部双唇密封基座", (0, 0.006, 0.0194),
                               (core_w - 0.008, 0.031, 0.004), 0.0015, gasket))
    for y in (-0.005, 0.011):
        lip = ((y - 0.002, 0.0194), (y - 0.0003, 0.01725),
               (y + 0.001, 0.01725), (y + 0.0027, 0.0195))
        moving.append(sill_section("入户门_EPDM弹性扫唇", core_w - 0.012, lip, gasket))
    moving.append(rounded_box("入户门_锁舌边板", (core_w / 2, 0.009, 1.03), (0.003, 0.035, 0.214), 0.001, metal))
    return [*parts, parent_parts(pivot, moving), *moving]


def wet_door(width, height):
    enamel = room_material("湿区门_米灰聚酯粉末涂层", (0.55, 0.54, 0.47), 0.37, 0.14)
    gasket = room_material("湿区门_深灰密封条", (0.098, 0.108, 0.092), 0.75)
    steel = room_material("湿区门_缎面不锈钢执手", (0.35, 0.34, 0.30), 0.32, 0.75)
    panel = room_material("湿区门_苔灰哑光防潮复合板", (0.24, 0.30, 0.264), 0.51)
    glass = room_material("湿区门_透光磨砂夹胶玻璃", (0.85, 0.91, 0.865), 0.40)
    glass.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.86
    parts = door_frame("湿区门", width, height, 0.121, 0.013, enamel, gasket)
    leaf_w, leaf_h = width - 0.082, height - 0.060
    z0, y0, lip = 0.019, -0.020, 0.049
    pivot = hinge("湿区门_外开铰轴", (-leaf_w / 2 - 0.002, -0.046, 0))
    moving = rectangle("湿区门_四边铝合金扇框", (0, y0, z0 + leaf_h / 2),
                       leaf_w, leaf_h, 0.037, lip, enamel)
    opening_w = leaf_w - 2 * lip
    cross_z = 0.895
    moving.append(rounded_box("湿区门_水平分隔中挺", (0, y0, cross_z), (opening_w, 0.040, 0.048), 0.0024, enamel))
    low, high = (z0 + lip, cross_z - 0.023), (cross_z + 0.023, z0 + leaf_h - lip)
    for (lo, hi), material, label in ((low, panel, "下段防踢实板"), (high, glass, "上段磨砂玻璃")):
        middle = (lo + hi) / 2
        for side in (-1, 1):
            moving.extend(rectangle("湿区门_压条胶边", (0, y0 + side * 0.009, middle),
                                    opening_w + 0.002, hi - lo, 0.007, 0.009, gasket))
        moving.append(rounded_box("湿区门_" + label, (0, y0, middle),
                                  (opening_w - 0.009, 0.010, hi - lo - 0.006), 0.0018, material))
    latch_x = (leaf_w - lip) / 2
    moving.extend(lever_set("湿区门", latch_x, y0, 0.020, 0.995, steel))
    for z in (0.263, 1.108, 1.872):
        parts.append(cylinder("湿区门_三点防潮铰管", (-leaf_w / 2 - 0.002, -0.046, z), 0.0075, 0.077, steel, vertices=28))
        moving.append(rounded_box("湿区门_铰管连接片", (-leaf_w / 2 + 0.021, -0.040, z),
                                  (0.040, 0.005, 0.061), 0.002, steel))
    parent_parts(pivot, moving)
    pivot.rotation_euler.z = -pi / 2
    return [*parts, pivot, *moving]


def clear_opening(scene, prefix):
    old = [obj for obj in scene.objects if obj.name.startswith(prefix + "_")]
    if not old:
        raise ValueError(f"未找到待替换洞口 {prefix}")
    for obj in old:
        bpy.data.objects.remove(obj, do_unlink=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=STAGES / "table-and-cleaning/house.blend")
    parser.add_argument("--output", type=Path, default=STAGES / "counter-seating-and-doors/house.blend")
    parser.add_argument("--build-only", action="store_true")
    parser.add_argument("--door-candidates", type=Path, help="独立输出卧室门与入户门候选")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.door_candidates:
        output = args.door_candidates.resolve()
        if output == LIBRARY:
            parser.error("请在正式资产库之外输出候选")
        for asset, builder, wall, opening in (
            (DOOR, hinged_door, "bedroom_north", 0),
            (ENTRY, entrance_door, "south", 2),
        ):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            _, width, height = selected_opening(wall, opening)
            parts = builder(width, height)
            bpy.context.view_layer.update()
            collection = own_collection(asset, parts, (0, 0, 0))
            write_asset_package(collection, output / asset)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error("输出工程需与输入工程分开")
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    materials = furniture()
    place_new(TABLE, window_table(materials), TABLE_POS)
    place_new(STOOL, counter_stool(materials), STOOL_POS)
    for prefix in ("opening_south_2", "opening_bath_east_0", "opening_utility_north_0"):
        clear_opening(scene, prefix)
    origin, width, height = selected_opening("south", 2)
    place_new(ENTRY, entrance_door(width, height), origin)
    origin, width, height = selected_opening("bath_east", 0)
    place_new(WET, wet_door(width, height), origin, pi / 2)
    utility_origin, utility_width, utility_height = selected_opening("utility_north", 0)
    if abs(utility_width - width) > 0.0001 or abs(utility_height - height) > 0.0001:
        raise ValueError("湿区门使用同一资产的两个洞口需要相同净尺寸")
    source_instance = scene.objects[WET]
    utility = bpy.data.objects.new(f"{WET}_家政门", None)
    utility.instance_type = "COLLECTION"
    utility.instance_collection = source_instance.instance_collection
    utility.matrix_world = Matrix.Translation(utility_origin) @ Matrix.Rotation(pi, 4, "Z")
    scene.collection.objects.link(utility)
    for name, view in VIEWS.items():
        scene_camera(scene, name, *view)
    scene.camera = scene.objects["dining-window-counter"]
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
