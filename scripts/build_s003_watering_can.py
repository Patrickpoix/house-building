"""A221 深拉钢壶、连通壶嘴和后握把。"""

from math import cos, sin, tau

import bpy
from mathutils import Vector
from mathutils.geometry import interpolate_bezier

from build_s003_kitchen_everyday import tube
from build_s003_lived_in import ring_surface
from build_s003_living import room_material


BODY = "浇水壶_薄壁深拉钢壶身"
SPOUT = "浇水壶_顺弯渐收钢管"
GRIP = "浇水壶_圆椭握管"
WALL = .0012
SPOUT_CURVE = ((.091, .042), (.129, .047), (.214, .144), (.272, .163))


def bezier(spans):
    points = []
    for start, lead, tail, end, count in spans:
        segment = interpolate_bezier(Vector(start), Vector(lead), Vector(tail), Vector(end), count)
        points.extend(segment[1:] if points else segment)
    return points


def formed_body(enamel):
    # 壶底、侧壁和顶部收肩共用一条截面，内壁按实际钢板厚度取偏置。
    exterior = bezier((
        ((.065, 0), (.079, 0), (.087, .001), (.093, .012), 14),
        ((.093, .012), (.103, .030), (.104, .073), (.104, .107), 23),
        ((.104, .107), (.104, .130), (.098, .140), (.083, .148), 20),
        ((.083, .148), (.070, .155), (.054, .158), (.039, .158), 20),
    ))
    inside = []
    for index, point in enumerate(exterior):
        ahead = exterior[min(index + 1, len(exterior) - 1)]
        previous = exterior[max(0, index - 1)]
        slope = (ahead - previous).normalized()
        inside.append(point + WALL * Vector((-slope.y, slope.x)))
    lip = ((.0380, .1590), (.0368, .1591), (.0360, .1585),
           (.0359, .1577), (.0366, .1570), (.0378, .1568))
    angles = [tau * index / 96 for index in range(96)]
    rings = [[(radius * cos(angle), .834 * radius * sin(angle), z) for angle in angles]
             for radius, z in [*exterior, *lip, *reversed(inside)]]
    return ring_surface(BODY, rings, [enamel], caps=(True, True))


def spout_centers():
    return bezier(((*((x, 0, z) for x, z in SPOUT_CURVE), 48),))


def spout_path(centers):
    normals = []
    for index in range(len(centers)):
        before = centers[max(0, index - 1)]
        after = centers[min(len(centers) - 1, index + 1)]
        tangent = (after - before).normalized()
        normals.append(Vector((-tangent.z, 0, tangent.x)))
    return normals


def open_spout(centers, enamel, steel):
    angles = [tau * index / 64 for index in range(64)]
    normals = spout_path(centers)
    y = Vector((0, 1, 0))
    outside, inside = [], []
    for index, (origin, normal) in enumerate(zip(centers, normals, strict=True)):
        t = index / (len(centers) - 1)
        radius = .00565 + .0077 * (1 - t)**1.65
        section = [y * cos(angle) + normal * sin(angle) for angle in angles]
        outside.append([origin + radius * vertex for vertex in section])
        inside.append([origin + (radius - WALL) * vertex for vertex in section])
    # 只有薄薄的端面露出不锈钢，外管与壶身同色。
    spout = ring_surface(SPOUT, [*outside, *reversed(inside)], [enamel, steel], closed_rows=True)
    first_inside = len(outside) - 1
    for face in spout.data.polygons:
        face.material_index = int(first_inside <= face.index // len(angles) <= first_inside + 2)
    return spout


def indoor_watering_can():
    enamel = room_material("浇水壶_深雾蓝烘漆钢", (.054, .131, .151), .39)
    shader = enamel.node_tree.nodes["Principled BSDF"]
    shader.inputs["Coat Weight"].default_value = .21
    shader.inputs["Coat Roughness"].default_value = .31
    steel = room_material("浇水壶_喷嘴切口不锈钢", (.56, .56, .52), .34, 1)
    body = formed_body(enamel)
    centers = spout_centers()

    # 钢壶嘴从壶侧下部取水，内腔沿中心线贯通至管口。
    start = centers[0] - (centers[1] - centers[0]).normalized() * .018
    cutter = tube("壶身连通孔刀体", [start, *centers[:15]], .0109, enamel, sides=64)
    passage = body.modifiers.new("壶身与定向长嘴连通孔", "BOOLEAN")
    passage.operation, passage.object = "DIFFERENCE", cutter
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.modifier_apply(modifier=passage.name)
    bpy.data.objects.remove(cutter, do_unlink=True)

    handle_curve = bezier((
        ((-.054, 0, .146), (-.094, 0, .161), (-.137, 0, .169), (-.151, 0, .144), 22),
        ((-.151, 0, .144), (-.166, 0, .118), (-.128, 0, .079), (-.099, 0, .059), 25),
    ))
    handle = tube(GRIP, handle_curve, .0075, enamel, sides=32)
    return [body, open_spout(centers, enamel, steel), handle]
