"""北侧台上式钢盆的压型、夹具与分件下水。"""

from math import cos, hypot, pi, sin, sqrt, tau

import bpy

from build_a019_study import rounded_box
from build_s003_cooking_station import satin_steel
from build_s003_dining import rounded_rectangle
from build_s003_lived_in import ring_surface
from build_s003_living import cylinder, mesh_object, room_material
from build_s003_reusable_openings import parent_parts


BASIN = "A123"
DRAIN_Y = .076
OPENING_WIDTH, OPENING_DEPTH, OPENING_RADIUS = .622, .376, .046
BASIN_OUTLET_BOTTOM = -.243
BASKET_AXIS = "水槽_独立提篮轴"
BASKET_LIFT = .090
BASKET_SECTORS = 12
OUTLET_BORE_RADIUS = .0185
WORKTOP_THICKNESS = .060


def rounded_radius(width, depth, radius, angle):
    dx, dy = abs(cos(angle)), abs(sin(angle))
    half_x, half_y = width / 2, depth / 2
    x, y = half_x - radius, half_y - radius
    if dy * half_x <= y * dx:
        return half_x / dx
    if dx * half_y <= x * dy:
        return half_y / dy
    projection = x * dx + y * dy
    return projection + sqrt(radius * radius - (x * dy - y * dx) ** 2)


def pressed_bowl(steel):
    # 同一放射网格贯通直边、圆角和下水，保持拉深高光连续。
    angles = [tau * i / 240 for i in range(240)]
    profile = [
        (.660, .410, .069, .0012), (.663, .413, .0705, .0021), (.664, .414, .071, .0032),
        (.662, .412, .070, .0049), (.658, .408, .068, .006), (.624, .374, .056, .006),
        (.615, .365, .054, .0059), (.609, .359, .053, .0049), (.605, .355, .052, .0025),
        (.603, .353, .052, -.0010), (.601, .351, .052, -.008),
        (.594, .344, .053, -.049), (.575, .325, .057, -.150),
    ]
    direction = [(cos(angle), sin(angle)) for angle in angles]

    def outline(width, depth, radius):
        radii = [rounded_radius(width, depth, radius, angle) for angle in angles]
        return [(r * x, r * y) for (x, y), r in zip(direction, radii, strict=True)]

    def floor_height(x, y):
        return -.192 + .029 * (hypot(x, y - DRAIN_Y) - .052)

    rings = [[(x, y, z) for x, y in outline(width, depth, radius)] for width, depth, radius, z in profile]
    perimeter = outline(.525, .275, .047)
    for index in range(1, 19):
        angle = pi / 2 * index / 18
        inset = .025 * (1 - cos(angle))
        section = outline(.575 - 2 * inset, .325 - 2 * inset, .057 - .40 * inset)
        rings.append([(x, y, -.150 + (floor_height(u, v) + .150) * sin(angle))
                      for (x, y), (u, v) in zip(section, perimeter, strict=True)])
    for index in range(1, 19):
        t = index / 18
        section = [(x * (1 - t) + .052 * t * dx, y * (1 - t) + (DRAIN_Y + .052 * dy) * t)
                   for (x, y), (dx, dy) in zip(perimeter, direction, strict=True)]
        rings.append([(x, y, floor_height(x, y)) for x, y in section])
    for radius, z in ((.048, -.1932), (.045, -.1955), (.0438, -.198), (.0438, -.2055)):
        rings.append([(radius * x, DRAIN_Y + radius * y, z) for x, y in direction])
    bowl = ring_surface("水槽_连续深拉不锈钢盆", rings, [steel])
    uv = bowl.data.uv_layers.active
    for loop in bowl.data.loops:
        x, y, z = bowl.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = (.5 + x / .56, .5 + (y + .34 * z) / .30)
    wall = bowl.modifiers.new("1 mm 拉深不锈钢板", "SOLIDIFY")
    wall.thickness = .001
    wall.use_even_offset = True
    return bowl


def drain_ring(name, profile, material):
    angles = [tau * i / 96 for i in range(96)]
    rings = [[(radius * cos(angle), DRAIN_Y + radius * sin(angle), z) for angle in angles]
             for radius, z in profile]
    return ring_surface(name, rings, [material], closed_rows=True)


def punched_basket(steel):
    # 每 30° 一组冲孔，折边与漏孔共用一张薄板。
    columns = BASKET_SECTORS * 6
    offsets = (0, .16, .28, .50, .72, .84)
    angles = [tau * (sector + offset) / BASKET_SECTORS for sector in range(BASKET_SECTORS) for offset in offsets]
    profile = ((.0032, -.213), (.008, -.213), (.013, -.2126), (.018, -.2126), (.023, -.2117),
               (.028, -.2107), (.032, -.2097), (.0345, -.2075), (.0358, -.2000), (.0364, -.1976),
               (.0383, -.1976), (.0387, -.1971), (.0382, -.1962), (.0368, -.1962))
    vertices = [(radius * cos(angle), DRAIN_Y + radius * sin(angle), z)
                for radius, z in profile for angle in angles]
    faces = []
    for row in range(len(profile) - 1):
        for column in range(columns):
            if row in {2, 5, 7} and column % 6 in {2, 3}:
                continue
            a = row * columns + column
            b = row * columns + (column + 1) % columns
            faces.append((b, a, a + columns, b + columns))
    basket = mesh_object("水槽_三圈冲孔不锈钢提篮", vertices, faces, [steel])
    uv = basket.data.uv_layers.new(name="钢板UV")
    for face in basket.data.polygons:
        face.use_smooth = True
        for loop_index in face.loop_indices:
            x, y, z = basket.data.vertices[basket.data.loops[loop_index].vertex_index].co
            uv.data[loop_index].uv = (.5 + x / .102, .5 + (y - DRAIN_Y + (z + .2) * .25) / .077)
    sheet = basket.modifiers.new("冲孔薄板", "SOLIDIFY")
    sheet.thickness = .00065
    edge = basket.modifiers.new("孔缘去毛刺", "BEVEL")
    edge.width, edge.segments = .00011, 2
    return basket


def waste_assembly(steel, seal, outlet):
    collar = drain_ring("水槽_台阶压边落水口",
                        ((.049, -.1920), (.0483, -.1908), (.0466, -.1905), (.042, -.1917),
                         (.0403, -.1953), (.0392, -.19835), (.0373, -.19835), (.0371, -.1988), (.0371, -.206),
                         (.0423, -.206), (.0434, -.200), (.046, -.196)), steel)
    neck = drain_ring("水槽_开口尾管及锁紧肩",
                      ((OUTLET_BORE_RADIUS, BASIN_OUTLET_BOTTOM), (.0215, BASIN_OUTLET_BOTTOM), (.0215, -.225),
                       (.024, -.2235), (.030, -.222), (.0345, -.217), (.0395, -.216), (.0395, -.2048),
                       (.0373, -.2048), (.0364, -.214), (.0295, -.216), (OUTLET_BORE_RADIUS, -.223)), outlet)
    gasket = drain_ring("水槽_钢盆背面环形密封垫",
                        ((.037, -.211), (.0451, -.211), (.0473, -.2075), (.0461, -.2040),
                         (.0438, -.2040), (.037, -.2075)), seal)
    handle = [cylinder("水槽_提篮空心旋钮圆帽", (0, DRAIN_Y, -.1917), .0073, .0031, steel, vertices=56),
              cylinder("水槽_独立提篮拉杆", (0, DRAIN_Y, -.2018), .0036, .019, steel, vertices=40)]
    moving = [punched_basket(steel), *handle]
    pivot = bpy.data.objects.new(BASKET_AXIS, None)
    bpy.context.scene.collection.objects.link(pivot)
    pivot.location = (0, DRAIN_Y, -.211)
    pivot.empty_display_size = .013
    return [collar, gasket, neck, parent_parts(pivot, moving), *moving]


def mounting_clips(steel):
    mounts = []
    # 卡爪从开孔内侧伸向台面底面，螺杆留在盆壁外。
    for side in (-1, 1):
        y = side * (OPENING_DEPTH / 2 - .016)
        for x in (-.213, .213):
            shoe = rounded_box("水槽_钢盆外壁点焊夹座", (x, y + side * .0059, -.047),
                               (.023, .011, .014), .0013, steel)
            shoe.rotation_euler.x = -side * .08
            mounts.extend([
                shoe,
                rounded_box("水槽_台面折边压爪", (x, y + side * .017, -WORKTOP_THICKNESS - .0025),
                            (.021, .036, .005), .001, steel),
                cylinder("水槽_调平夹座螺柱", (x, y + side * .0094, -.066), .0032, .032, steel, vertices=32),
            ])
    return mounts


def rim_seal(material):
    section = ((.643, .393, .063, .0000), (.650, .400, .065, .0000), (.652, .402, .066, .0010),
               (.650, .400, .065, .0045), (.645, .395, .0635, .00515), (.642, .392, .0625, .0042))
    rings = [list(rounded_rectangle(w, d, z, radius, 30)) for w, d, radius, z in section]
    return ring_surface("水槽_卷边下连续密封带", rings, [material], closed_rows=True)


def sink():
    steel = satin_steel(BASIN, keep_existing=True)
    seal = room_material("水槽_黑色丁腈密封垫", (.027, .029, .027), .68)
    outlet = room_material("水槽_深灰尾管接头", (.145, .156, .152), .53, .17)
    return [pressed_bowl(steel), rim_seal(seal), *waste_assembly(steel, seal, outlet), *mounting_clips(steel)]
