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
from build_s003_oven import OVEN_WIDTH, oven, oven_bay
from build_s003_living import (
    LIBRARY, RENDERS, area_light, cylinder, own_collection, place_new, publish_asset, room_material, write_asset_package,
)
import texture_a019_study as textures


HOOD, OVEN, CASE = "A120", "A121", "A122"
SLIM_HOOD = "A320"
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


def hood(width, depth, duct_height, *, slim=False):
    # 五金与餐厨小件也调用本文件的不锈钢材质入口。
    from build_s003_kitchen_everyday import tube
    from build_s003_lived_in import ring_surface

    if slim:
        steel = room_material("薄沿烟罩_温锡半哑金属", (.155, .144, .132), .4, .48)
        chimney_surface = room_material("薄沿烟罩_暖灰矿物涂层", (.624, .605, .570), .55)
    else:
        steel = satin_steel(HOOD, keep_existing=True)
        for node in steel.node_tree.nodes:
            if node.type == "NORMAL_MAP":
                node.inputs["Strength"].default_value = .10
        chimney_surface = steel
    inner = room_material("烟罩_缎面不锈钢滤盒", (.57, .58, .57), .32, .97)
    charcoal = room_material("烟罩_炭灰灯槽与退扣", (.048, .057, .052), .38)
    etch_color = (.43, .404, .354) if slim else (.069, .074, .068)
    etch_name = "薄沿烟罩_暖灰蚀刻标识" if slim else "烟罩_深灰蚀刻标识"
    etch = room_material(etch_name, etch_color, .62, .3)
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
    body_name = "薄沿烟罩_斜收前檐与连续折边" if slim else "烟罩_连续薄板折边主壳"
    body = hood_shell(body_name, profile, steel)
    if slim:
        # 只收薄前部，保留后方滤盒净空和法兰承托。
        for vertex in body.data.vertices:
            reach = max(0, min(1, (-.085 - vertex.co.y) / (depth / 2 - .085)))
            height = min(1, max(0, (vertex.co.z - .012) / .068))
            vertex.co.z -= .043 * reach**2 * height
        body.data.update()
    hood_brush(body)
    parts = [body]
    if slim:
        # 背板向后跨过主壳安装间隙，压在墙面上，折边藏在壳内。
        wall = depth / 2 + .004
        parts.extend((
            rounded_box("薄沿烟罩_靠墙安装背板", (0, wall - .0012, .050), (.384, .0024, .054), .0004, steel),
            rounded_box("薄沿烟罩_背板承重折边", (0, wall - .010, .075), (.384, .020, .003), .0005, steel),
        ))
    top = .105 + duct_height
    if slim:
        rear, front = depth / 2 + .003, duct - .098
        casing_span, center = rear - front, (rear + front) / 2
        seam = top - .414
        casings = (("薄沿烟罩_下段折弯烟道罩", .213, casing_span, .089, seam),
                   ("薄沿烟罩_上段伸缩烟道罩", .207, casing_span - .006, seam - .024, top))
        corner, inner_corner = .006, .0048
    else:
        center, seam = duct, top - .440
        casings = (("烟罩_下层烟道罩", .267, .267, .089, seam),
                   ("烟罩_可伸缩上罩", .259, .259, seam - .032, top))
        corner, inner_corner = .005, .004
    for name, casing_width, span, low, high in casings:
        shell = hood_shell(name, (
            (casing_width, span, low, corner, center),
            (casing_width, span, high, corner, center),
            (casing_width - .0024, span - .0024, high, inner_corner, center),
            (casing_width - .0024, span - .0024, low, inner_corner, center),
        ), chimney_surface)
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
    control_dz = -.011 if slim else 0
    for index, x in enumerate((.100, .137, .174, .211)):
        if index == 0:
            points = [(x + .0044 * cos(a), control_y, .047 + control_dz + .0044 * sin(a)) for a in angles[31:-5]]
            parts.append(tube("烟罩_电源蚀刻弧", points, .00036, etch, 10))
            parts.append(tube("烟罩_电源蚀刻短线", [(x, control_y, .049 + control_dz),
                              (x, control_y, .053 + control_dz)], .00036, etch, 10))
        else:
            for bar in range(index):
                offset = .003 * (bar - (index - 1) / 2)
                parts.append(tube("烟罩_风速蚀刻短线", [(x + offset, control_y, .044 + control_dz),
                                  (x + offset, control_y, .050 + control_dz)], .0004, etch, 10))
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


def center_installed_oven(scene):
    oven_root = scene.objects[OVEN]
    left, right = oven_bay(scene.objects[CASE], oven_root.location.y)
    center = (left + right) / 2
    print(f"A121 对齐至两块柜侧板中点，沿 Y 调整 {(center - oven_root.location.y) * 1000:.1f} mm")
    oven_root.location.y = center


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
    place_new(OVEN, oven(oven_width, satin_steel(OVEN, keep_existing=True)), Vector((oven_x, y, OVEN_SHELF_Z - 0.003)), -pi / 2)
    center_installed_oven(scene)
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
    candidates = parser.add_mutually_exclusive_group()
    candidates.add_argument("--hood-candidate", type=Path, help="独立输出正式库之外的排烟罩候选")
    candidates.add_argument("--slim-hood-candidate", type=Path, help="独立输出正式库之外的薄沿烟罩候选")
    candidates.add_argument("--oven-candidate", type=Path, help="独立输出正式库之外的烤箱候选")
    candidates.add_argument("--center-installed-oven", action="store_true", help="重新对齐现有厨房的烤箱柜舱")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    candidate = args.hood_candidate or args.slim_hood_candidate or args.oven_candidate
    if candidate:
        asset = OVEN if args.oven_candidate else SLIM_HOOD if args.slim_hood_candidate else HOOD
        target = candidate.resolve()
        if target.name != asset or target.is_relative_to(LIBRARY):
            parser.error(f"请在正式资产库之外指定 {asset} 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if asset == OVEN:
            parts = oven(OVEN_WIDTH, satin_steel(OVEN, keep_existing=True))
        else:
            parts = hood(HOOD_WIDTH, HOOD_DEPTH, HOOD_TOP_Z - HOOD_INSTALLATION_Z - .105,
                         slim=asset == SLIM_HOOD)
        write_asset_package(own_collection(asset, parts, (0, 0, 0)), target)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if args.center_installed_oven:
        bpy.ops.wm.open_mainfile(filepath=str(source))
        bpy.context.preferences.filepaths.save_version = 0
        center_installed_oven(bpy.context.scene)
        output.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
        return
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
