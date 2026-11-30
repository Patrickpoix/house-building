"""用原餐厨尺寸装配排烟罩、烤箱及分舱地柜。"""

import argparse
from math import cos, pi, radians, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from build_a019_study import rounded_box
from build_s001_whitebox import WALLS
from build_s003_bedroom import STAGES
from build_s003_bookshelf_study import board, white_oak_material
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_living import (
    LIBRARY, RENDERS, area_light, cylinder, own_collection, place_new, publish_asset, room_material, write_asset_package,
)
import texture_a019_study as textures


HOOD, OVEN, CASE = "A120", "A121", "A122"
VIEWS = {
    "kitchen-cooking-station": ((7.28, 7.10, 1.56), (9.41, 8.14, 1.31), 26),
    "kitchen-cooking-detail": ((8.24, 7.42, 1.43), (9.39, 8.04, 0.99), 35),
}
OVEN_SHELF_Z = 0.250
HOOD_WIDTH, HOOD_DEPTH = .704, .512
HOOD_INSTALLATION_Z, HOOD_TOP_Z = 1.675, 2.967
HOOD_DUCT_Y = .109
HOOD_FILTERS = ("烟罩_左滤盒拆卸轴", "烟罩_右滤盒拆卸轴")
HOOD_FILTER_REAR_AXIS = .229


def hood_filter_latch(filter_axis):
    return filter_axis.replace("拆卸轴", "旋扣轴")


def satin_steel(asset, *, keep_existing=False):
    steel = room_material(f"{asset}_拉丝不锈钢", (0.53, 0.52, 0.49), 0.33, 0.86)
    textures.OUTPUT = LIBRARY / asset
    if keep_existing:
        maps = {kind: bpy.data.images.load(str(textures.OUTPUT / "textures" / f"satin-steel_{kind}.png"))
                for kind in ("BaseColor", "Roughness", "Metallic", "Normal")}
        for kind, image in maps.items():
            image.colorspace_settings.name = "sRGB" if kind == "BaseColor" else "Non-Color"
    else:
        maps = textures.create_maps("satin-steel", (0.53, 0.52, 0.49), 0.86, 0.33, 0.033, int(asset[1:]))
    textures.connect_maps(steel, maps)
    for image in maps.values():
        image.filepath = str(textures.OUTPUT / "textures" / bpy.path.basename(image.filepath))
        image.pack()
    return steel


def hood_shell(name, profile, surface):
    from build_s003_lived_in import ring_surface

    rings = [[(x, y + center_y, z) for x, y, z in rounded_rectangle(width, depth, z, corner, 16)]
             for width, depth, z, corner, center_y in profile]
    return ring_surface(name, rings, [surface], closed_rows=True)


def hood_brush(part, *, chimney=False):
    mesh = part.data
    uv = mesh.uv_layers.active
    # 原 2K 拉丝贴图的条纹沿 U 延伸。套筒绕展开周长连续贴图。
    if chimney:
        columns = len(mesh.vertices) // 4
        positions = [item.co for item in mesh.vertices[:columns]]
        distances = [0.0]
        for left, right in zip(positions, [*positions[1:], positions[0]], strict=True):
            distances.append(distances[-1] + (right - left).length)
    for face in mesh.polygons:
        for loop_index in face.loop_indices:
            index = mesh.loops[loop_index].vertex_index
            x, y, z = mesh.vertices[index].co
            if chimney:
                col = index % columns
                if col == 0 and face.index % columns == columns - 1:
                    col = columns
                u, v = distances[col] / .72, z / .24
            elif abs(face.normal.z) > .65:
                u, v = x / .75, y / .22
            elif abs(face.normal.x) > abs(face.normal.y):
                u, v = y / .75, z / .22
            else:
                u, v = x / .75, z / .22
            uv.data[loop_index].uv = (u, v)
    normals = part.modifiers.new("折弯板件的平面与圆角法线", "WEIGHTED_NORMAL")
    normals.mode = "FACE_AREA_WITH_ANGLE"
    normals.weight = 65


def hood_filter(name, center, material, handle_material):
    from build_s003_counter_seating_and_doors import sill_section
    from build_s003_lived_in import ring_surface
    from build_s003_reusable_openings import parent_parts

    width, depth, y = .304, .372, .044
    foil = (width, depth, .0025, .005, y)
    inner = (width - .017, depth - .016, .0025, .004, y)
    frame = hood_shell("烟罩_滤盒冲压边框", (foil, (width, depth, .030, .005, y),
                       (inner[0], inner[1], .030, inner[3], y), inner), material)
    frame.location.x = center
    parts = [frame]
    blade = ((-.014, .008), (-.004, .008), (.003, .018), (.011, .018), (.011, .0168),
             (.0036, .0168), (-.0034, .0068), (-.014, .0068))
    for index in range(11):
        baffle = sill_section("烟罩_折弯导油叶片", width - .014, blade, material)
        baffle.location = (center, y + (index - 5) * .030, 0)
        baffle.modifiers[0].width = .00032
        parts.append(baffle)
    counterblade = ((-.013, .024), (-.008, .024), (-.001, .029), (.012, .029),
                    (.012, .0277), (-.0015, .0277), (-.0084, .0227), (-.013, .0227))
    for index in range(10):
        baffle = sill_section("烟罩_错层挡油叶片", width - .014, counterblade, material)
        baffle.location = (center, y + (index - 4.5) * .030, 0)
        baffle.modifiers[0].width = .00032
        parts.append(baffle)
    fixed = []
    for sign in (-1, 1):
        x = center + sign * .092
        parts.append(rounded_box("烟罩_滤盒后插片", (x, .228, .014),
                                 (.022, .034, .0026), .00055, material))
        receiver = sill_section("烟罩_后插片卷边插座", .027,
                                ((.232, .010), (.253, .010), (.253, .0074), (.258, .0074),
                                 (.258, .024), (.236, .024), (.236, .0225), (.256, .0225),
                                 (.256, .01255), (.232, .01255)), material)
        receiver.location.x = x
        receiver.modifiers[0].width = .00025
        fixed.append(receiver)
    angles = [tau * index / 32 for index in range(32)]
    bearing = ((.011, .0028), (.0115, .004), (.0115, .0158), (.0103, .017),
               (.0038, .017), (.0038, .0028))
    rings = [[(center + radius * cos(angle), -.128 + radius * sin(angle), z) for angle in angles]
             for radius, z in bearing]
    parts.append(ring_surface("烟罩_前旋扣空心轴座", rings, [material], closed_rows=True))
    parts.append(rounded_box("烟罩_旋扣安装横片", (center, -.140, .010),
                             (.036, .011, .002), .0004, material))
    knob = cylinder("烟罩_旋扣杆", (center, -.128, .008), .0036, .018, handle_material, vertices=32)
    handle = rounded_box("烟罩_滤盒旋扣柄", (center, -.128, .0004),
                         (.028, .011, .0064), .0026, handle_material)
    tongue = rounded_box("烟罩_滤盒锁舌", (center, -.140, .0178), (.012, .033, .0016), .0005, material)
    latch = bpy.data.objects.new(hood_filter_latch(name), None)
    latch.location = (center, -.128, .008)
    latch.empty_display_size = .014
    bpy.context.scene.collection.objects.link(latch)
    parent_parts(latch, (knob, handle, tongue))
    strike = sill_section("烟罩_前旋扣承托片", .024,
                          ((-.176, .0074), (-.161, .0074), (-.161, .0148), (-.149, .0148),
                           (-.149, .0167), (-.163, .0167), (-.163, .009), (-.176, .009)), material)
    strike.location.x = center
    strike.modifiers[0].width = .00025
    fixed.append(strike)
    axis = bpy.data.objects.new(name, None)
    axis.location = (center, HOOD_FILTER_REAR_AXIS, .014)
    axis.empty_display_size = .035
    bpy.context.scene.collection.objects.link(axis)
    return [parent_parts(axis, [*parts, latch]), *parts, latch, knob, handle, tongue, *fixed]


def hood(width, depth, duct_height):
    # 五金与餐厨小件也调用本文件的不锈钢材质入口。
    from build_s003_kitchen_everyday import tube
    from build_s003_lived_in import ring_surface

    steel = satin_steel(HOOD, keep_existing=True)
    for node in steel.node_tree.nodes:
        if node.type == "NORMAL_MAP":
            node.inputs["Strength"].default_value = .10
    inner = room_material("烟罩_缎面不锈钢滤盒", (.57, .58, .57), .32, .97)
    charcoal = room_material("烟罩_炭灰灯槽与退扣", (.048, .057, .052), .38)
    etch = room_material("烟罩_深灰蚀刻标识", (.069, .074, .068), .62, .3)
    opal = room_material("烟罩_磨砂工作灯", (.89, .86, .77), .37)
    shader = opal.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Emission Color"].default_value = (1, .86, .70, 1)
    shader.inputs["Emission Strength"].default_value = 2.6
    duct = HOOD_DUCT_Y
    # 外壳折边围住开放吸气腔，上部在圆形排气接头四周收口。
    profile = (
        (width - .060, .384, .006, .008, .0445), (width - .010, depth - .010, .006, .009, 0),
        (width, depth, .011, .011, 0), (width, depth, .084, .011, 0),
        (width - .010, depth - .010, .089, .009, 0), (.18, .18, .089, .085, duct),
        (.18, .18, .0876, .085, duct), (width - .011, depth - .011, .0876, .008, 0),
        (width - .0028, depth - .0028, .0835, .010, 0), (width - .0028, depth - .0028, .011, .010, 0),
        (width - .011, depth - .011, .0074, .008, 0), (width - .060, .384, .0074, .008, .0445),
    )
    body = hood_shell("烟罩_连续薄板折边主壳", profile, steel)
    hood_brush(body)
    parts = [body]
    top = .105 + duct_height
    seam = top - .440
    for name, outer, low, high in (("下层烟道罩", .267, .089, seam),
                                    ("可伸缩上罩", .259, seam - .032, top)):
        shell = hood_shell(f"烟罩_{name}", ((outer, outer, low, .005, duct), (outer, outer, high, .005, duct),
                           (outer - .0024, outer - .0024, high, .004, duct),
                           (outer - .0024, outer - .0024, low, .004, duct)), steel)
        hood_brush(shell, chimney=True)
        parts.append(shell)
    angles = [tau * index / 96 for index in range(96)]
    for name, profile, material in (
            ("直径150排气法兰", ((.101, .089), (.101, .091), (.077, .091), (.077, .142),
                               (.0752, .142), (.0752, .091), (.074, .089)), inner),
            ("烟道内衬", ((.0748, .140), (.0748, top), (.0735, top), (.0735, .140)), inner),
            ("吸气喇叭口", ((.099, .042), (.087, .044), (.073, .057), (.066, .083),
                           (.0675, .089), (.0691, .089), (.0677, .083), (.0745, .058),
                           (.088, .0455), (.099, .0435)), inner)):
        rings = [[(radius * cos(angle), duct + radius * sin(angle), z) for angle in angles]
                 for radius, z in profile]
        parts.append(ring_surface(f"烟罩_{name}", rings, [material], closed_rows=True))
    lamp_y = -depth / 2 + .052
    parts.append(rounded_box("烟罩_前条灯铝槽", (0, lamp_y, .0067),
                             (width - .120, .024, .008), .003, charcoal))
    parts.append(rounded_box("烟罩_独立乳白导光条", (0, lamp_y, .0024),
                             (width - .134, .016, .0048), .0015, opal))
    parts.append(rounded_box("烟罩_滤盒中梁", (0, .044, .011), (.022, .376, .014), .0015, inner))
    for name, side in zip(HOOD_FILTERS, (-1, 1), strict=True):
        parts.extend(hood_filter(name, side * .164, inner, charcoal))
    control_y = -depth / 2 - .00045
    for index, x in enumerate((.100, .137, .174, .211)):
        if index == 0:
            points = [(x + .0044 * cos(a), control_y, .047 + .0044 * sin(a)) for a in angles[31:-5]]
            parts.append(tube("烟罩_电源蚀刻弧", points, .00036, etch, 10))
            parts.append(tube("烟罩_电源蚀刻短线", [(x, control_y, .049), (x, control_y, .053)], .00036, etch, 10))
        else:
            for bar in range(index):
                offset = .003 * (bar - (index - 1) / 2)
                parts.append(tube("烟罩_风速蚀刻短线", [(x + offset, control_y, .044),
                                  (x + offset, control_y, .050)], .0004, etch, 10))
    return parts


def oven(width):
    steel = satin_steel(OVEN)
    dark = room_material("烤箱_亚光深碳钢", (0.071, 0.074, 0.069), 0.37, 0.44)
    vitreous = room_material("烤箱_内胆深灰搪瓷", (0.099, 0.103, 0.101), 0.35)
    window = room_material("烤箱_双面耐热观察窗", (0.49, 0.51, 0.51), 0.14)
    shader = window.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Transmission Weight"].default_value = 0.68
    shader.inputs["IOR"].default_value = 1.47
    joint = room_material("烤箱_密封垫和后部缝", (0.037, 0.039, 0.037), 0.61)
    parts = []

    def panel(name, location, size, mat, radius=0.004):
        part = rounded_box(f"烤箱_{name}", location, size, radius, mat)
        parts.append(part)
        return part

    depth = 0.541
    inner_w = width - 0.102
    for side in (-1, 1):
        panel("侧壳", (side * (width - 0.041) / 2, 0.043, 0.289), (0.036, depth - 0.047, 0.537), dark)
        panel("搪瓷腔侧板", (side * inner_w / 2, 0.007, 0.259), (0.014, 0.414, 0.392), vitreous)
    panel("底壳", (0, 0.040, 0.021), (width - 0.015, depth - 0.048, 0.036), dark)
    panel("内胆烘烤底板", (0, 0.007, 0.065), (inner_w, 0.415, 0.017), vitreous)
    panel("内胆上壁", (0, 0.007, 0.452), (inner_w, 0.415, 0.020), vitreous)
    panel("内胆后壁", (0, 0.214, 0.256), (inner_w, 0.018, 0.392), vitreous)
    panel("隔热后罩", (0, 0.269, 0.287), (width - 0.022, 0.027, 0.529), dark)
    panel("上隔热盖", (0, 0.037, 0.539), (width - 0.018, depth - 0.038, 0.022), dark)
    panel("底部通风饰条", (0, -0.249, 0.025), (width, 0.024, 0.031), steel)
    panel("控制饰板", (0, -0.246, 0.519), (width, 0.029, 0.104), dark, 0.009)
    panel("时钟显示玻璃", (0, -0.263, 0.522), (0.141, 0.007, 0.038), window, 0.002)
    for x in (-0.183, 0.183):
        knob = cylinder("烤箱_控温旋钮", (x, -0.271, 0.520), 0.025, 0.024, steel)
        knob.rotation_euler.x = pi / 2
        parts.append(knob)
        panel("旋钮指示线", (x, -0.284, 0.537), (0.0022, 0.002, 0.008), dark, 0.0005)
    for side in (-1, 1):
        for z in (0.146, 0.246, 0.348):
            panel("烤架滑道", (side * (inner_w / 2 - 0.015), 0.003, z), (0.022, 0.385, 0.014), vitreous)
    for i in range(12):
        panel("搁架金属条", ((i - 5.5) * (inner_w - 0.067) / 11, 0.017, 0.253),
              (0.005, 0.402, 0.006), steel, 0.002)
    for y in (-0.184, 0.218):
        panel("搁架边框", (0, y, 0.253), (inner_w - 0.051, 0.009, 0.009), steel, 0.003)
    fan = cylinder("烤箱_可见风机后罩", (0, 0.194, 0.268), 0.118, 0.019, dark, vertices=64)
    fan.rotation_euler.x = pi / 2
    parts.append(fan)
    for item in range(7):
        panel("风机罩导流槽", (0, 0.183, 0.224 + item * 0.014), (0.123, 0.004, 0.003), joint, 0.001)

    # 玻璃嵌在独立框的实际开口中，视线可进入烘烤腔。
    door_parts = []
    start_door = len(parts)
    panel("上门框", (0, -0.255, 0.422), (width, 0.031, 0.086), dark, 0.007)
    panel("下门框", (0, -0.255, 0.086), (width, 0.031, 0.085), dark, 0.007)
    for side in (-1, 1):
        panel("门框立边", (side * (width - 0.052) / 2, -0.255, 0.252), (0.052, 0.031, 0.258), dark)
        panel("把手端座", (side * (width / 2 - 0.103), -0.274, 0.417), (0.036, 0.055, 0.028), steel)
    panel("防烫横拉手", (0, -0.303, 0.417), (width - 0.096, 0.026, 0.024), steel, 0.006)
    panel("内外中空玻璃", (0, -0.252, 0.253), (width - 0.099, 0.007, 0.261), window)
    door_parts.extend(parts[start_door:])
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, -0.258, 0.054))
    hinge = bpy.context.object
    hinge.name = "烤箱_门下铰"
    bpy.context.view_layer.update()
    for part in door_parts:
        world = part.matrix_world.copy()
        part.parent = hinge
        part.matrix_world = world
    parts.append(hinge)
    return parts


def cabinet_bays(scene, east_doors, oven_door, top_z, wall_face):
    old_case = scene.objects["餐厨_东侧柜箱"]
    back_x = min(old_case.location.x + old_case.dimensions.x / 2, wall_face - 0.004)
    cabinet_face = old_case.location.x - old_case.dimensions.x / 2
    depth = back_x - cabinet_face
    step = (east_doors[-1].location.y - east_doors[0].location.y) / (len(east_doors) - 1)
    floor, top = 0.090, top_z - 0.060
    paint = east_doors[0].active_material
    oak, _ = white_oak_material("餐厨地柜_白橡内装", "WoodUV")
    bronze = bpy.data.materials["五金_深青铜"]
    center_x = (cabinet_face + back_x) / 2
    parts = []

    def panel(name, pos, dimensions, material, grain=2):
        obj = board(name, pos, dimensions, material, grain, pos[1] * 0.18)
        parts.append(obj)
        return obj

    for index, door in enumerate(east_doors):
        y = door.location.y
        if index == 0:
            panel("东柜_起侧封板", (center_x, y - step / 2 + 0.008, (floor + top) / 2),
                  (depth, 0.016, top - floor), oak)
        panel("东柜_分舱侧板", (center_x, y + step / 2 - 0.008, (floor + top) / 2),
              (depth, 0.016, top - floor), oak)
        panel("东柜_独立可拆背板", (back_x - 0.009, y, (floor + top) / 2),
              (0.017, step - 0.016, top - floor), oak)
        panel("东柜_底舱承板", (center_x, y, floor + 0.012), (depth, step - 0.023, 0.022), oak, 1)
        if door == oven_door:
            panel("东柜_烤箱耐重托板", (center_x, y, OVEN_SHELF_Z - 0.014),
                  (depth - 0.025, step - 0.030, 0.028), oak, 1)
            panel("东柜_烤箱下收纳面", (door.location.x, y, 0.171),
                  (0.022, step - 0.006, 0.142), paint, 1)
        elif index in (1, 4):
            for z in (0.223, 0.483, 0.743):
                drawer_width, drawer_depth = step - 0.076, depth - 0.075
                drawer_x = cabinet_face + drawer_depth / 2 + 0.009
                panel("东柜_深抽面板", (door.location.x, y, z), (0.022, step - 0.006, 0.253), paint, 1)
                panel("东柜_深抽拉手", (door.location.x - 0.025, y, z + 0.051),
                      (0.028, 0.132, 0.017), bronze, 1)
                panel("东柜_深抽承重底", (drawer_x, y, z - 0.092), (drawer_depth, drawer_width, 0.014), oak, 1)
                panel("东柜_深抽后沿", (drawer_x + drawer_depth / 2 - 0.007, y, z - 0.016),
                      (0.014, drawer_width, 0.146), oak, 1)
                for sign in (-1, 1):
                    panel("东柜_深抽侧帮", (drawer_x, y + sign * (drawer_width / 2 - 0.007), z - 0.016),
                          (drawer_depth, 0.014, 0.146), oak, 0)
                    panel("东柜_深抽侧轨", (drawer_x, y + sign * (drawer_width / 2 + 0.005), z - 0.062),
                          (drawer_depth - 0.040, 0.013, 0.023), bronze, 0)
        else:
            panel("东柜_齐平门板", door.location, door.dimensions, paint)
            panel("东柜_小门把手", (door.location.x - 0.025, y, 0.815), (0.028, 0.125, 0.017), bronze, 1)
            panel("东柜_活动搁板", (center_x + 0.015, y, 0.460),
                  (depth - 0.050, step - 0.030, 0.021), oak, 1)
    origin = old_case.location.copy()
    origin.z = 0.0
    for obsolete in [old_case, *east_doors, *(o for o in scene.objects if o.name.startswith("餐厨_东侧拉手"))]:
        bpy.data.objects.remove(obsolete, do_unlink=True)
    publish_asset(CASE, parts, origin)


def build(source, output):
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    east = next(row for row in WALLS if row[0] == "east")
    wall_face = east[2] - east[5] / 2
    window_end = max(end for _, end, _, _ in east[-1])
    doors = sorted((o for o in scene.objects if o.name.startswith("餐厨_东侧门板")), key=lambda o: o.location.y)
    door = next(o for o in doors if o.location.y - o.dimensions.y / 2 > window_end + 0.06)
    y = door.location.y
    oven_width = door.dimensions.y - 0.016
    oven_x = door.location.x + 0.256
    counter = scene.objects["餐厨_东侧台面"]
    top = max((counter.matrix_world @ Vector(p)).z for p in counter.bound_box)
    cabinet_bays(scene, doors, door, top, wall_face)

    scene.objects["A105"].location.y = y
    scene.objects["A019"].location.y = 6.93
    apron = scene.objects["A031"]
    apron_move = 9.02 - apron.location.y
    apron.location.y += apron_move
    scene.objects["东墙_围裙挂钩"].location.y += apron_move
    place_new(OVEN, oven(oven_width), Vector((oven_x, y, OVEN_SHELF_Z - 0.003)), -pi / 2)
    hood_z, hood_depth, hood_width = HOOD_INSTALLATION_Z, HOOD_DEPTH, HOOD_WIDTH
    hood_x = wall_face - hood_depth / 2 - 0.004
    place_new(HOOD, hood(hood_width, hood_depth, HOOD_TOP_Z - hood_z - .105),
              Vector((hood_x, y, hood_z)), -pi / 2)
    backsplash = room_material("餐厨_清水暖灰背板", (0.49, 0.45, 0.394), 0.48)
    board("餐厨_排烟工位防溅板", (wall_face - 0.005, y, (hood_z + top) / 2),
          (0.010, hood_width + 0.108, hood_z - top), backsplash, 2, 0)
    area_light("餐厨_烟罩工作照明", (hood_x - hood_depth / 2 + 0.052, y, hood_z - 0.011),
               (9.38, y, top), 19, 0.64, (1.0, 0.86, 0.72))

    for name, view in VIEWS.items():
        scene_camera(scene, name, *view)
    scene.camera = scene.objects["kitchen-cooking-station"]
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


def render_export(asset, render_dir):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(LIBRARY / asset / f"{asset}.glb"))
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("餐厨工位回导照明")
    scene.world.color = (0.28, 0.28, 0.28)
    if asset == OVEN:
        hinge = next(obj for obj in scene.objects if obj.name.startswith("烤箱_门下铰"))
        hinge.rotation_mode = "XYZ"
        hinge.rotation_euler.x = radians(85)
        location, target, lens, extent = (1.10, -2.35, 1.26), (0, -0.16, 0.26), 57, 0.96
    elif asset == HOOD:
        location, target, lens, extent = (0.68, -1.18, -0.73), (0, 0.03, 0.18), 48, 1.41
    else:
        for obj in scene.objects:
            if obj.name.startswith(("东柜_深抽面板", "东柜_深抽拉手", "东柜_齐平门板", "东柜_小门把手")):
                obj.hide_render = True
        location, target, lens, extent = (-5.2, -2.8, 2.6), (0, 0, 0.40), 48, 5.5
    area_light("回导主光", (-2.8, -3.1, 2.8), target, 200, 3.0, (1.0, 0.97, 0.92))
    area_light("回导检视补光", (1.3, -1.3, -1.1), target, 65, 1.8, (0.91, 0.95, 1.0))
    scene.camera = scene_camera(scene, f"kitchen-{asset}-review", location, target, lens)
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = extent
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = (1200, 780)
    scene.render.filepath = str(render_dir / f"kitchen-{asset.lower()}-glb.png")
    bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=STAGES / "utility-and-entry-storage/house.blend")
    parser.add_argument("--output", type=Path, default=STAGES / "cooking-station/house.blend")
    parser.add_argument("--renders", type=Path, default=RENDERS)
    parser.add_argument("--hood-candidate", type=Path, help="独立输出正式库之外的排烟罩候选")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.hood_candidate:
        target = args.hood_candidate.resolve()
        if target.name != HOOD or target.is_relative_to(LIBRARY):
            parser.error("请在正式资产库之外指定 A120 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        parts = hood(HOOD_WIDTH, HOOD_DEPTH, HOOD_TOP_Z - HOOD_INSTALLATION_Z - .105)
        write_asset_package(own_collection(HOOD, parts, (0, 0, 0)), target)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error("输出工程需与输入工程分开")
    build(source, output)
    scene = bpy.context.scene
    args.renders.mkdir(parents=True, exist_ok=True)
    for name in VIEWS:
        scene.camera = scene.objects[name]
        scene.render.filepath = str(args.renders.resolve() / f"{name}.png")
        bpy.ops.render.render(write_still=True)
    for asset in (HOOD, OVEN, CASE):
        render_export(asset, args.renders.resolve())


if __name__ == "__main__":
    main()
