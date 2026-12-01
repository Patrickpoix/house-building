"""制作布面精装手记的纸帖、圆脊和弹力闭合带。"""

from math import cos, pi, sin, sqrt

import bpy
from mathutils import Vector

from build_s003_dining import rounded_rectangle
from build_s003_kitchen_everyday import tube
from build_s003_lived_in import ring_surface
from build_s003_living import mesh_object, room_material, textile


NOTEBOOK = "A154"
COVER_D = .218
BOARD_LEFT, BOARD_RIGHT = -.0678, .078
BOARD_W = BOARD_RIGHT - BOARD_LEFT
BOARD_X = (BOARD_RIGHT + BOARD_LEFT) / 2
FRONT_TOP = .02335
LEAF_BOTTOM, LEAF_PITCH, LEAF_CALIPER = .00315, .000144, .000136
LEAVES_PER_SIGNATURE, SIGNATURES = 10, 12
PAPER_DEPTH = .2086
PAPER_BLOCK = LEAVES_PER_SIGNATURE * SIGNATURES * LEAF_PITCH
CASE_FIBER_TILE = .095
SPINE_X, SPINE_Z = -.0651, .01160
SPINE_R_X, SPINE_R_Z, SPINE_CLOTH = .0157, .01027, .00080


def hard_board(name, z, cloth):
    profile = ((.00070, 0), (.00026, .00016), (.00003, .00052), (0, .00092),
               (0, .00175), (.00005, .00217), (.00034, .00257), (.00075, .00272))
    rows = [[(x + BOARD_X, y, h) for x, y, h in
             rounded_rectangle(BOARD_W - 2 * setback, COVER_D - 2 * setback, z + height, .0046 - setback, 12)]
            for setback, height in profile]
    part = ring_surface(name, rows, [cloth], caps=(True, True))
    uv = part.data.uv_layers.active
    for polygon in part.data.polygons:
        for loop in polygon.loop_indices:
            x, y, local_z = part.data.vertices[part.data.loops[loop].vertex_index].co
            # 板面用同一经纬方向，翻口处的展开沿板厚继续。
            if abs(polygon.normal.x) > .7:
                x += local_z - z
            elif abs(polygon.normal.y) > .7:
                y += local_z - z
            uv.data[loop].uv = (x / CASE_FIBER_TILE, y / CASE_FIBER_TILE)
    return part


def rounded_spine(cloth):
    profiles = []
    for inset in (0, SPINE_CLOTH):
        pts = []
        for step in range(37):
            a = pi * step / 36
            pts.append((SPINE_X - (SPINE_R_X - inset) * sin(a), SPINE_Z + (SPINE_R_Z - inset) * cos(a)))
        profiles.append(pts)
    section = profiles[0] + list(reversed(profiles[1]))
    rows = [[(x, y, z) for x, z in section] for y in (-.1086, -.1058, -.033, .033, .1058, .1086)]
    part = ring_surface("旅行手记_连续圆脊与回翻布口", rows, [cloth], caps=(True, True))
    uv = part.data.uv_layers.active
    for polygon in part.data.polygons:
        for loop in polygon.loop_indices:
            u, _ = uv.data[loop].uv
            y = part.data.vertices[part.data.loops[loop].vertex_index].co.y
            uv.data[loop].uv = (u * .073 / CASE_FIBER_TILE, y / CASE_FIBER_TILE)
    return part


def spine_round(z):
    fraction = min(1, max(0, (z - LEAF_BOTTOM) / PAPER_BLOCK))
    return .00565 * sin(pi * fraction)


def signature(index, paper, cut_edge):
    vertices, faces = [], []
    for leaf in range(LEAVES_PER_SIGNATURE):
        z = LEAF_BOTTOM + (index * LEAVES_PER_SIGNATURE + leaf) * LEAF_PITCH
        # 折帖在书脊一侧呈规则弧形，三个外露裁切面保持平直。
        spine_setback = .00055 * ((2 * leaf / (LEAVES_PER_SIGNATURE - 1) - 1) ** 2)
        rounded = spine_round(z + LEAF_CALIPER / 2)
        width = .1460 - spine_setback + rounded
        outline = list(rounded_rectangle(width, PAPER_DEPTH, 0, .00325, 6))
        size, start = len(outline), len(vertices)
        for rise in (0, LEAF_CALIPER):
            shift = (spine_setback - rounded) / 2 - .0005
            vertices.extend((x + shift, y, z + rise) for x, y, _ in outline)
        faces.append(tuple(reversed(range(start, start + size))))
        for n in range(size):
            a, b = start + n, start + (n + 1) % size
            faces.append((a, b, b + size, a + size))
        faces.append(tuple(range(start + size, start + 2 * size)))
    part = mesh_object(f"旅行手记_十叶锁线纸帖_{index + 1:02d}", vertices, faces, [paper, cut_edge])
    uv = part.data.uv_layers.new(name="纸张与裁口UV")
    faces_per_leaf = len(faces) // LEAVES_PER_SIGNATURE
    for polygon in part.data.polygons:
        axis = max(range(3), key=lambda i: abs(polygon.normal[i]))
        # 外露裁口每帖首叶略深，纹路来自分帖与切纸断面。
        if axis != 2 and polygon.index < faces_per_leaf:
            polygon.material_index = 1
        u, v = (i for i in range(3) if i != axis)
        for loop in polygon.loop_indices:
            point = vertices[part.data.loops[loop].vertex_index]
            uv.data[loop].uv = (.5 + point[u] / .24, .5 + point[v] / .24)
    return part


def headbands(woven):
    radius = .00065
    parts = []
    for sign, name in ((-1, "下口"), (1, "上口")):
        path = []
        for index in range(37):
            z = LEAF_BOTTOM + .00074 + (PAPER_BLOCK - .00148) * index / 36
            # 在圆脊曲率收紧的上下端，织带随纸帖向内收并给布套留出净空。
            extent = min(1, (abs(z - SPINE_Z) + radius) / (SPINE_R_Z - SPINE_CLOTH))
            inner_limit = SPINE_X - (SPINE_R_X - SPINE_CLOTH) * sqrt(1 - extent ** 2)
            x = max(-.07222 - spine_round(z), inner_limit + radius + .00012)
            path.append((x, sign * (PAPER_DEPTH / 2 + .00035), z))
        parts.append(tube(f"旅行手记_锁线织带{name}", path, radius, woven, sides=10))
    return parts


def wrap_elastic(cloth):
    # 两头穿到背板内侧固定，张力沿封面和上下口走行。
    route = ((-.094, .003), (-.104, .003), (-.1087, .00236), (-.10965, .0038),
             (-.10975, .0217), (-.10925, .0232), (-.1077, .0240), (-.103, .02381),
             (.103, .02381), (.1077, .0240), (.10925, .0232), (.10975, .0217),
             (.10965, .0038), (.1087, .00236), (.104, .003), (.094, .003))
    section = list(rounded_rectangle(.0084, .00080, 0, .00019, 5))
    rows = []
    for index, (y, z) in enumerate(route):
        a = Vector(route[max(0, index - 1)])
        b = Vector(route[min(len(route) - 1, index + 1)])
        tangent = (b - a).normalized()
        rows.append([(.0525 + x, y - height * tangent.y, z + height * tangent.x)
                     for x, height, _ in reversed(section)])
    part = ring_surface("旅行手记_穿背板弹力闭合带", rows, [cloth], caps=(True, True))
    cumulative = [0.0]
    for a, b in zip(route, route[1:]):
        cumulative.append(cumulative[-1] + (Vector(b) - Vector(a)).length)
    uv = part.data.uv_layers.active
    for polygon in part.data.polygons:
        if len(polygon.vertices) != 4:
            continue
        for loop in polygon.loop_indices:
            u, _ = uv.data[loop].uv
            row = part.data.loops[loop].vertex_index // len(section)
            uv.data[loop].uv = (u * .20, cumulative[row] / .055)
    return part


def cover_mark(foil):
    origin = (-.010, .044, FRONT_TOP + .00003)
    name = "旅记封面标题"
    data = bpy.data.curves.new(name, "FONT")
    data.body, data.size, data.align_x = "COAST & RIDGE", .0091, "CENTER"
    data.space_character = 1.22
    data.materials.append(foil)
    glyphs = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(glyphs)
    bpy.context.view_layer.update()
    evaluated = glyphs.evaluated_get(bpy.context.evaluated_depsgraph_get())
    text = bpy.data.meshes.new_from_object(evaluated)
    bpy.data.objects.remove(glyphs, do_unlink=True)
    bpy.data.curves.remove(data)
    title = bpy.data.objects.new(name, text)
    title.location = (origin[0], .0155, origin[2])
    bpy.context.scene.collection.objects.link(title)
    uv = text.uv_layers.new(name="箔印UV")
    for loop in text.loops:
        point = text.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = (.5 + point.x / .15, .1 + point.y / .02)
    parts = [title]
    x, y, z = origin
    outlines = [[(x + .0080 * cos(i * pi / 36), y + .0080 * sin(i * pi / 36), z) for i in range(73)],
                [(x - .0055, y - .0016, z), (x - .002, y + .0028, z), (x + .0008, y - .00040, z),
                 (x + .0024, y + .0015, z), (x + .0055, y - .0016, z)]]
    for index, path in enumerate(outlines, 1):
        parts.append(tube(f"旅行手记_压箔线画_{index}", path, .000085, foil, sides=6))
    return parts


def travel_journal():
    cloth = textile("旅行手记_密织松针绿书布", (.039, .090, .065))
    band = textile("旅行手记_苔绿包覆弹力经带", (.068, .092, .066))
    for mat in (cloth, band):
        mat.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = 0
    paper = room_material("旅行手记_本白哑面纸", (.75, .686, .535), .88)
    cut_edge = room_material("旅行手记_外露折帖首叶裁口", (.61, .546, .419), .91)
    paper_fold = room_material("旅行手记_暖白环衬", (.64, .576, .439), .87)
    woven = textile("旅行手记_麻金锁线织带", (.225, .158, .083))
    woven.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = 0
    foil = room_material("旅行手记_浅金压箔", (.64, .49, .25), .41, .68)
    parts = [hard_board("旅行手记_后盖包布灰板", 0, cloth),
             hard_board("旅行手记_前盖包布灰板", FRONT_TOP - .00272, cloth), rounded_spine(cloth)]
    for name, z in (("后环衬", .00270), ("前环衬", .02039)):
        rows = [list(rounded_rectangle(.1433, .2095, z + h, .0028, 10)) for h in (0, .00037)]
        parts.append(ring_surface(f"旅行手记_{name}", rows, [paper_fold], caps=(True, True)))
    parts.extend(signature(index, paper, cut_edge) for index in range(SIGNATURES))
    parts.extend(headbands(woven))
    parts.extend((*cover_mark(foil), wrap_elastic(band)))
    bpy.context.view_layer.update()
    return parts
