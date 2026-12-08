"""制作 S003 卫浴的一体陶瓷台盆、浴室柜和盥洗区饰面。"""

import argparse
from math import ceil, cos, pi, radians, sin, tau
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_a019_study import rounded_box
from build_s001_whitebox import WALLS
from build_s003_bedroom import STAGES
from build_s003_bookshelf_study import board, white_oak_material
from build_s003_counter_seating_and_doors import sill_section
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import rod
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, area_light, cylinder, mesh_object, own_collection, place_new, room_material, write_asset_package
from build_s003_reusable_openings import cut_mortise, parent_parts


ASSET, CONTEMPORARY = "A113", "A308"
BASIN = "浴室柜_一体陶瓷台盆"
WIDTH, DEPTH = 0.880, 0.522
TOP, BOTTOM = 0.868, 0.222
DRAIN_Y = 0.018
UPPER_DRAWER = "浴室柜_上抽滑动轴"
LOWER_DRAWER = "浴室柜_下抽滑动轴"
DRAWER_TRAVEL = .225


def basin(white, *, slim=False):
    # 台面、卷边、斜盆壁、盆底和下水孔为连续网格。
    profile = (
        (0.874, 0.516, TOP - 0.049, 0.016, 0.000),
        (WIDTH, DEPTH, TOP - 0.039, 0.020, 0.000),
        (WIDTH, DEPTH, TOP - 0.010, 0.020, 0.000),
        (0.864, 0.506, TOP, 0.015, 0.000),
        (0.575, 0.334, TOP, 0.073, -0.035),
        (0.554, 0.313, TOP - 0.010, 0.068, -0.035),
        (0.528, 0.286, TOP - 0.041, 0.064, -0.032),
        (0.470, 0.238, TOP - 0.099, 0.063, -0.018),
        (0.405, 0.188, TOP - 0.120, 0.057, -0.008),
        (0.170, 0.116, TOP - 0.122, 0.050, 0.005),
        (0.058, 0.058, TOP - 0.130, 0.0288, DRAIN_Y),
        (0.054, 0.054, TOP - 0.141, 0.0268, DRAIN_Y),
    )
    if slim:
        profile = (
            (.851, .496, TOP - .027, .024, 0),
            (WIDTH, DEPTH, TOP - .016, .030, 0),
            (WIDTH, DEPTH, TOP - .006, .030, 0),
            (.869, .511, TOP, .026, 0),
            *profile[4:],
        )
    steps, size = 15, 60
    vertices = [(x, y + shift, z) for w, d, height, radius, shift in profile
                for x, y, z in rounded_rectangle(w, d, height, radius, steps)]
    faces = []
    for row in range(len(profile) - 1):
        for index in range(size):
            a, b = size * row + index, size * row + (index + 1) % size
            faces.append((a, b, b + size, a + size))
    top = mesh_object(BASIN, vertices, faces, [white])
    uv = top.data.uv_layers.new(name="CeramicUV")
    for face in top.data.polygons:
        face.use_smooth = True
        normal_axis = max(range(3), key=lambda axis: abs(face.normal[axis]))
        u, v = (axis for axis in range(3) if axis != normal_axis)
        for loop in face.loop_indices:
            point = vertices[top.data.loops[loop].vertex_index]
            uv.data[loop].uv = (point[u] / WIDTH + 0.5, point[v] / DEPTH + 0.5)
    thickness = top.modifiers.new("陶瓷烧制厚度", "SOLIDIFY")
    thickness.thickness = 0.010
    return top


def faucet(metal, dark):
    path = [(0.181, TOP + 0.012), (0.181, 1.015)]
    path.extend((0.126 + 0.055 * cos(angle), 1.015 + 0.055 * sin(angle))
                for angle in [pi * i / 30 for i in range(1, 16)])
    path.append((0.009, 1.070))
    path.extend((0.009 - 0.029 * sin(angle), 1.041 + 0.029 * cos(angle))
                for angle in [pi * i / 22 for i in range(1, 12)])
    steps = 24
    centers = [Vector((0, y, z)) for y, z in path]
    vertices = []
    for i, center in enumerate(centers):
        tangent = centers[min(i + 1, len(centers) - 1)] - centers[max(i - 1, 0)]
        axis = tangent.normalized().cross(Vector((1, 0, 0)))
        for j in range(steps):
            angle = tau * j / steps
            vertices.append(center + 0.0108 * (axis * cos(angle) + Vector((sin(angle), 0, 0))))
    faces = [tuple(range(steps))]
    for i in range(len(centers) - 1):
        for j in range(steps):
            a, b = i * steps + j, i * steps + (j + 1) % steps
            faces.append((b, a, a + steps, b + steps))
    faces.append(tuple(reversed(range(len(vertices) - steps, len(vertices)))))
    spout = mesh_object("浴室柜_连续弧形龙头", vertices, faces, [metal])
    uv = spout.data.uv_layers.new(name="MetalUV")
    for face in spout.data.polygons:
        face.use_smooth = len(face.vertices) == 4
        for loop in face.loop_indices:
            row, side = divmod(spout.data.loops[loop].vertex_index, steps)
            uv.data[loop].uv = (side / steps, row / (len(centers) - 1))
    lever = cylinder("浴室柜_龙头把手根部", (0.027, 0.181, 0.942), 0.015, 0.034, metal)
    lever.rotation_euler.y = pi / 2
    return [spout, lever,
            cylinder("浴室柜_龙头基座", (0, 0.181, TOP + 0.016), 0.031, 0.033, metal),
            cylinder("浴室柜_握柄", (0.045, 0.181, 0.960), 0.006, 0.040, metal),
            cylinder("浴室柜_起泡器", (0, -0.020, 1.039), 0.0084, 0.005, dark)]


def drainage(metal, seal, polymer):
    lip_z = TOP - .130
    angles = [tau * i / 96 for i in range(96)]
    profile = ((.0306, lip_z + .0006), (.0315, lip_z + .00005), (.0304, lip_z - .0020),
               (.0266, lip_z - .0040), (.0263, lip_z - .017), (.0214, lip_z - .017),
               (.0214, lip_z - .004), (.0235, lip_z + .0006))
    rings = [[(r * cos(a), DRAIN_Y + r * sin(a), z) for a in angles] for r, z in profile]
    parts = [ring_surface("浴室柜_开放式下水法兰", rings, [metal], closed_rows=True)]
    for i in range(6):
        a = tau * i / 6
        bridge = rounded_box("浴室柜_下水盖径向支撑", (.019 * cos(a), DRAIN_Y + .019 * sin(a), lip_z - .006),
                             (.009, .0033, .0035), .0008, metal)
        bridge.rotation_euler.z = a
        parts.append(bridge)
    parts.append(cylinder("浴室柜_开放式排水盖", (0, DRAIN_Y, lip_z - .001), .0174, .0054,
                          metal, vertices=96))
    parts.append(cylinder("浴室柜_盆底反锁螺母", (0, DRAIN_Y, .709), .033, .010,
                          polymer, vertices=12))
    parts.append(cylinder("浴室柜_盆底密封圈", (0, DRAIN_Y, .716), .030, .005,
                          seal, vertices=64))
    # 排水先沿上抽中央净空向后，再进入靠背的短瓶式存水弯。
    route = [(0, DRAIN_Y, .705), (0, DRAIN_Y, .695)]
    route.extend((0, DRAIN_Y + .030 - .030 * cos(a), .695 - .030 * sin(a))
                 for a in (pi * i / 24 for i in range(1, 13)))
    route.append((0, .183, .665))
    parts.append(tube("浴室柜_贴背排水弯管", route, .016, polymer, sides=36))
    for name, z, radius, height, material, vertices in (
        ("存水弯顶端锁环", .650, .033, .012, polymer, 48),
        ("短瓶式存水弯", .609, .029, .076, polymer, 64),
        ("旋拆清洁底杯", .565, .030, .018, polymer, 48),
        ("底杯密封圈", .576, .027, .003, seal, 64),
    ):
        parts.append(cylinder("浴室柜_" + name, (0, .183, z), radius, height, material, vertices=vertices))
    parts.extend((
        rod("浴室柜_后墙排水套管", (0, .187, .608), (0, .261, .608), .016, polymer),
        rod("浴室柜_后墙排水盖圈", (0, .253, .608), (0, .261, .608), .028, polymer),
    ))
    return parts


def undermount_guide(sign, height, steel, slipper):
    cross = (
        (.340, -.002), (.381, -.002), (.381, .013), (.340, .013),
        (.340, .011), (.378, .011), (.378, 0), (.340, 0),
    )
    carriage = (
        (.322, .002), (.374, .002), (.374, .0085), (.362, .0085),
        (.362, .0061), (.371, .0061), (.371, .0044), (.322, .0044),
    )
    parts = []
    for label, profile, y0, y1 in (("柜侧导轨", cross, -.201, .214), ("抽侧滑轨", carriage, -.195, .199)):
        section = [(-sign * x, height + z) for x, z in profile]
        if sign > 0:
            section.reverse()
        guide = sill_section("浴室柜_下托式" + label, y1 - y0, section, steel)
        guide.rotation_euler.z = pi / 2
        guide.location.y = (y0 + y1) / 2
        guide.modifiers[0].width = .00032
        parts.append(guide)
    stop = rounded_box("浴室柜_抽侧释放卡扣", (sign * .328, -.172, height + .016),
                       (.016, .033, .010), .0018, slipper)
    return [parts[0]], [parts[1], stop]


def contemporary_front(front_z, satin):
    # 抽面上缘斜退形成握持缺口，正面和柜侧保持同一连续色面。
    low, crown = front_z - .126, front_z + .137
    section = ((-.252, low), (-.224, low), (-.224, crown),
               (-.232, crown), (-.235, crown - .011), (-.251, crown - .027))
    points = [(x, y, z) for x in (-.416, .416) for y, z in section]
    count = len(section)
    faces = [tuple(reversed(range(count))), tuple(range(count, count * 2))]
    for index in range(count):
        next_index = (index + 1) % count
        faces.append((index, next_index, next_index + count, index + count))
    front = mesh_object("浴室柜_斜口无外拉手抽面", points, faces, [satin])
    uv = front.data.uv_layers.new(name="抽面实际尺寸")
    distance = [0.0]
    for a, b in zip(section, section[1:] + section[:1]):
        distance.append(distance[-1] + (Vector(a) - Vector(b)).length)
    for face in front.data.polygons:
        for offset, loop in enumerate(face.loop_indices):
            x, y, z = points[front.data.loops[loop].vertex_index]
            index = face.index - 2
            if index >= 0:
                uv.data[loop].uv = (x, distance[index + (offset in (1, 2))])
            else:
                uv.data[loop].uv = (y, z)
    easing = front.modifiers.new("漆面封边", "BEVEL")
    easing.width = .0024
    easing.segments = 4
    easing.harden_normals = True
    front.modifiers.new("板面法线", "WEIGHTED_NORMAL")
    bridge_z = front_z - .033
    connectors = [rounded_box("浴室柜_抽面短托", (x, -.214, bridge_z),
                              (.041, .025, .025), .0014, satin) for x in (-.309, .309)]
    return [front, *connectors]


def vanity_drawer(upper, oak, metal, polymer, front_z, satin=None):
    axis_name = UPPER_DRAWER if upper else LOWER_DRAWER
    axis = bpy.data.objects.new(axis_name, None)
    bpy.context.scene.collection.objects.link(axis)
    base = .552 if upper else .259
    axis.location = (0, -.220, base)
    axis.empty_display_size = .034
    tray_depth, tray_center = .405, .0065
    half = .382
    side_wall_height = .094 if upper else .157
    floor = board("浴室柜_抽底防潮夹板", (0, tray_center, base + .016),
                  (2 * half - .019, tray_depth - .022, .010), oak, 1, base)
    if upper:
        # 后侧开槽从抽底一直通到抽背，抽出时槽口避开固定管件。
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, .077, base + .016))
        cutter = bpy.context.object
        cutter.dimensions = (.182, .299, .052)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        cutter.data.materials.append(oak)
        cut_mortise(floor, cutter)
    if satin:
        facades = contemporary_front(front_z, satin)
    else:
        front = board("浴室柜_横纹抽屉面", (0, -.235, front_z), (.822, .024, .276), oak, 0, front_z)
        front.modifiers[0].width = .00165
        handle_z = front_z + .086
        facades = [
            front, rounded_box("浴室柜_缎面拉手", (0, -.265, handle_z), (.188, .010, .014), .0021, metal),
            *(rounded_box("浴室柜_拉手短接脚", (sign * .071, -.255, handle_z),
                          (.015, .017, .010), .0017, metal) for sign in (-1, 1)),
        ]
    moving = [floor, *facades,
              board("浴室柜_抽屉内前板", (0, -.202, base + side_wall_height / 2 + .014),
                    (.728, .013, side_wall_height), oak, 0, base)]
    fixed = []
    for sign in (-1, 1):
        moving.append(board("浴室柜_抽屉侧壁", (sign * (half - .0075), tray_center, base + side_wall_height / 2 + .014),
                            (.015, tray_depth, side_wall_height), oak, 1, base))
        cabinet_track, drawer_track = undermount_guide(sign, base - .009, metal, polymer)
        fixed.extend(cabinet_track)
        moving.extend(drawer_track)
        fixed.append(board("浴室柜_导轨固定托条", (sign * .392, .006, base - .003),
                           (.022, .413, .018), oak, 1, base))
        moving.append(board("浴室柜_抽底滑轨接条", (sign * .329, .002, base + .0027),
                            (.018, .389, .017), oak, 1, base))
    if upper:
        notch_edge, back_span = .091, .202
        wing_width = half - .014 - notch_edge
        for sign in (-1, 1):
            moving.extend((
                board("浴室柜_上抽后翼", (sign * (notch_edge + wing_width / 2), back_span, base + .059),
                      (wing_width, .014, .093), oak, 0, .62),
                board("浴室柜_管槽夹板侧封", (sign * (notch_edge + .006), .065, base + .059),
                      (.012, .279, .093), oak, 1, .54),
            ))
        moving.append(board("浴室柜_管槽前封", (0, -.078, base + .059), (.206, .012, .093), oak, 0, .68))
    else:
        moving.append(board("浴室柜_下抽后板", (0, .201, base + .091),
                            (.734, .014, .154), oak, 0, .34))
    parent_parts(axis, moving)
    return [axis, *moving, *fixed]


def vanity(*, contemporary=False):
    oak, _ = white_oak_material("浴室柜_防潮白橡木皮", "WoodUV")
    white = room_material("浴室柜_暖白烧釉陶瓷", (.79, .78, .737), .201)
    metal = room_material("浴室柜_缎面不锈钢", (.44, .435, .415), .277, .93)
    dark = room_material("浴室柜_密封橡胶", (.055, .051, .044), .62)
    polymer = room_material("浴室柜_密封接管暖白聚丙烯", (.63, .61, .555), .39)
    satin = None
    if contemporary:
        satin = room_material("浴室柜_暖石灰缎面烤漆", (.302, .267, .232), .38)
        shader = satin.node_tree.nodes["Principled BSDF"]
        shader.inputs["Coat Weight"].default_value = .16
        shader.inputs["Coat Roughness"].default_value = .43
        white.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .29
    parts = [basin(white, slim=contemporary), *faucet(metal, dark),
             *drainage(metal, dark, polymer),
             board("浴室柜_底板", (0, .008, BOTTOM + .010), (.847, .460, .020), satin or oak, 0, .32),
             board("浴室柜_柜背横撑", (0, .245, .433), (.806, .023, .081), oak, 0, .22),
             board("浴室柜_连续背墙挂板", (0, .252, .758), (.726, .020, .106), oak, 0, .33),
             rounded_box("浴室柜_挂件墙侧钢轨", (0, .259, .767), (.725, .006, .039), .00085, metal),
             *vanity_drawer(False, oak, metal, polymer, .375, satin),
             *vanity_drawer(True, oak, metal, polymer, .660, satin)]
    for side in (-1, 1):
        parts.extend((
            (rounded_box("浴室柜_缎面外侧板", (side * .421, .014, .529), (.034, .471, .615), .0058, satin)
             if contemporary else
             board("浴室柜_承重侧板", (side * .412, .014, .520), (.024, .471, .594), oak, 2, side * .29)),
            rounded_box("浴室柜_内部可调挂件", (side * .375, .234, .764),
                        (.047, .039, .038), .0022, metal),
        ))
    if contemporary:
        cutback = room_material("浴室柜_台面退缝", (.127, .105, .089), .5)
        # 台面沿三边坐在内收支承条上，正面露出一条窄阴缝。
        parts.extend(rounded_box("浴室柜_瓷板承台", (side * .421, .011, .839),
                                 (.022, .460, .018), .003, cutback) for side in (-1, 1))
        parts.append(rounded_box("浴室柜_台面退缝横档", (0, -.224, .816),
                                 (.822, .021, .032), .0024, cutback))
    return parts


def bathroom_surfaces(bounds):
    x0, y0, x1, y1 = bounds
    rng = Random(113)
    grout = room_material("卫浴_地砖细缝", (0.33, 0.305, 0.270), 0.90)
    board("卫浴_铺砖底层", ((x0 + x1) / 2, (y0 + y1) / 2, 0.003), (x1-x0, y1-y0, 0.005), grout, 0, 0)
    tiles = [room_material(f"卫浴_砂岩哑光砖{i+1}", (g, g * 0.932, g * 0.83), 0.63)
             for i, g in enumerate((0.48, 0.49, 0.50, 0.512, 0.526))]
    step = 0.45
    for column in range(ceil((x1 - x0) / step)):
        a, b = x0 + column * step, min(x1, x0 + (column + 1) * step)
        for row in range(ceil((y1 - y0) / step)):
            c, d = y0 + row * step, min(y1, y0 + (row + 1) * step)
            board("卫浴_砂岩地砖", ((a + b) / 2, (c + d) / 2, 0.0055),
                  (b - a - 0.0025, d - c - 0.0025, 0.009), rng.choice(tiles), 0, 0)

    wall_tiles = [room_material(f"卫浴_墙砖釉色{i+1}", (g * 0.90, g, g * 0.95), 0.42)
                  for i, g in enumerate((0.56, 0.57, 0.582, 0.592))]
    rows, columns = 8, 12
    tile_h, tile_w = 1.560 / rows, (y1 - y0) / columns
    for row in range(rows):
        for column in range(columns):
            board("卫浴_西墙薄釉砖", (x0 + 0.0045, y0 + (column + 0.5) * tile_w, (row + 0.5) * tile_h),
                  (0.009, tile_w - 0.0019, tile_h - 0.0019), rng.choice(wall_tiles), 2, 0)


def room_fixtures(west, center):
    frame = room_material("卫浴_镜框深锡灰", (0.15, 0.14, 0.128), 0.44, 0.56)
    glass = room_material("卫浴_银镜", (0.91, 0.92, 0.92), 0.025, 1.0)
    rounded_box("卫浴_圆角镜框", (west + 0.024, center, 1.549), (0.036, 0.716, 0.806), 0.015, frame)
    rounded_box("卫浴_镜面", (west + 0.042, center, 1.549), (0.006, 0.689, 0.779), 0.003, glass)
    light_body = room_material("卫浴_灯壳", (0.71, 0.70, 0.66), 0.48)
    diffuser = room_material("卫浴_暖白灯罩", (0.92, 0.87, 0.79), 0.38)
    shader = diffuser.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Emission Color"].default_value = (1, 0.87, 0.73, 1)
    shader.inputs["Emission Strength"].default_value = 2.0
    board("卫浴_镜前灯座", (west + 0.037, center, 2.016), (0.074, 0.61, 0.046), light_body, 1, 0)
    board("卫浴_镜前灯罩", (west + 0.075, center, 2.016), (0.006, 0.568, 0.028), diffuser, 1, 0)
    area_light("卫浴_镜前灯", (west + 0.084, center, 2.016), (west + 0.72, center, 1.10), 22, 0.49, (1, 0.89, 0.76))
    for x, y in ((west + 0.82, 1.87), (west + 1.91, 0.93)):
        cylinder("卫浴_吸顶灯边圈", (x, y, 2.970), 0.086, 0.052, light_body)
        cylinder("卫浴_吸顶灯罩", (x, y, 2.942), 0.078, 0.007, diffuser)
        area_light("卫浴_吸顶灯", (x, y, 2.932), (x, y, 0), 54, 0.36, (1, 0.91, 0.81))


def contemporary_bathroom_lighting(scene):
    walls = {wall[0]: wall for wall in WALLS}
    _, _, axis, _, _, thickness, openings = walls["south"]
    west, east = walls["bedroom_east"][2], walls["bath_east"][2]
    left, right, sill, head = next(opening for opening in openings if west < opening[0] < opening[1] < east)
    window_data = bpy.data.lights.new("卫浴南窗漫射日光", "AREA")
    window_data.shape = "RECTANGLE"
    window_data.size = (right - left) * .82
    window_data.size_y = (head - sill) * .78
    window_data.color = (1.0, .96, .90)
    window_data.energy = 62
    window_data.spread = radians(138)
    window = bpy.data.objects.new(window_data.name, window_data)
    scene.collection.objects.link(window)
    window.location = ((left + right) / 2, axis + thickness / 2 + .035, (sill + head) / 2)
    window.rotation_euler.x = radians(71)
    window.visible_glossy = False
    window.visible_transmission = False
    window["lighting_phase"] = "day"

    mirror = scene.objects["卫浴_镜前灯"]
    mirror.data.energy = 30
    mirror.data.color = (1, .79, .60)
    overhead = sorted((light for light in scene.objects if light.type == "LIGHT"
                       and light.name.startswith("卫浴_吸顶灯")), key=lambda light: light.location.y)
    for light, energy in zip(overhead, (12, 17), strict=True):
        light.data.energy = energy
    for light in (mirror, *overhead):
        light.hide_render = True
        light["lighting_phase"] = "dusk"

    diffuser = scene.objects["卫浴_镜前灯罩"].active_material
    diffuser.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0
    diffuser["dusk_emission"] = 1.6


def render_glb(render_dir):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(LIBRARY / ASSET / f"{ASSET}.glb"))
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("盥洗柜回导照明")
    scene.world.color = (0.28, 0.28, 0.28)
    area_light("回导主光", (-1.1, -1.9, 2.6), (0, 0, 0.67), 185, 1.9, (1, 1, 1))
    area_light("回导填光", (1.3, 0.75, 2.2), (0, 0, 0.82), 105, 1.7, (1, 1, 1))
    scene.camera = scene_camera(scene, "vanity-glb", (1.10, -2.10, 2.35), (0, 0, 0.68), 54)
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = 1.44
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 28
    scene.cycles.use_denoising = True
    scene.render.resolution_x = scene.render.resolution_y = 900
    scene.render.filepath = str(render_dir / "bathroom-vanity-glb.png")
    bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=STAGES / "bedroom-furnishings/house.blend")
    parser.add_argument("--output", type=Path, default=STAGES / "bathroom-vanity/house.blend")
    parser.add_argument("--renders", type=Path, default=ROOT / "renders/S003")
    candidate = parser.add_mutually_exclusive_group()
    candidate.add_argument("--candidate", type=Path, help="在正式库之外独立输出 A113")
    candidate.add_argument("--contemporary-candidate", type=Path, help="在正式库之外独立输出 A308")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.candidate or args.contemporary_candidate:
        asset = CONTEMPORARY if args.contemporary_candidate else ASSET
        output = (args.contemporary_candidate or args.candidate).resolve()
        if output.name != asset or output.is_relative_to(LIBRARY):
            parser.error(f"请在正式资产库之外指定 {asset} 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        parts = vanity(contemporary=bool(args.contemporary_candidate))
        bpy.context.view_layer.update()
        write_asset_package(own_collection(asset, parts, (0, 0, 0)), output)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error("输出工程需与输入工程分开")
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    old = scene.objects["STUDY_vanity"]
    center = old.location.y
    walls = {row[0]: row for row in WALLS}
    west = walls["bedroom_east"][2] + walls["bedroom_east"][5] / 2
    south = walls["south"][2] + walls["south"][5] / 2
    east = walls["bath_east"][2] - walls["bath_east"][5] / 2
    north = walls["bath_north"][2] - walls["bath_north"][5] / 2
    for placeholder in (old, scene.objects["STUDY_basin"]):
        bpy.data.objects.remove(placeholder, do_unlink=True)
    bathroom_surfaces((west, south, east, north))
    place_new(ASSET, vanity(), (west + DEPTH / 2 + 0.009, center, 0.010), pi / 2)
    room_fixtures(west, center)
    views = {
        "bathroom-vanity": ((6.55, 1.16, 1.61), (4.30, 1.87, 1.12), 27),
        "bathroom-vanity-detail": ((5.38, 1.35, 1.46), (4.37, 1.96, 0.85), 43),
    }
    cameras = {name: scene_camera(scene, name, *view) for name, view in views.items()}
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    render_dir = args.renders.resolve()
    render_dir.mkdir(parents=True, exist_ok=True)
    for name, camera in cameras.items():
        scene.camera = camera
        scene.render.filepath = str(render_dir / f"{name}.png")
        bpy.ops.render.render(write_still=True)
    render_glb(render_dir)


if __name__ == "__main__":
    main()
