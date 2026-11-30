"""不锈钢弯丝碟架及可取下的聚合物接水盘。"""

from math import cos, sin, tau

import bpy
from mathutils import Vector

from build_s003_cooking_station import satin_steel
from build_s003_dining import rounded_rectangle
from build_s003_kitchen_everyday import tube
from build_s003_lived_in import ring_surface
from build_s003_living import cylinder, room_material
from build_s003_reusable_openings import parent_parts


RACK = "A127"
RACK_LIFT = "沥水架_可取下钢丝篮"
TRAY = "沥水架_连续注塑斜底接水盘"
FEET = "沥水架_托盘防滑脚"
PADS = "沥水架_钢篮定位缓冲垫"
SADDLES = "沥水架_两端落座一体钢托脚"
TRAY_WIDTH, TRAY_DEPTH = .306, .238
SUPPORT_X, SUPPORT_Y, SEAT_TOP = .112, .075, .024


def tray_floor(x):
    return .010 + .010 * (x / TRAY_WIDTH + .5)


def drip_tray(material):
    # 槽面向左侧集水，左前缘形成可倾倒的低唇。
    profile = ((.294, .226, .006, .013, 0, 0), (.302, .234, .006, .015, 0, 0),
               (TRAY_WIDTH, TRAY_DEPTH, .009, .017, 0, 0), (TRAY_WIDTH, TRAY_DEPTH, .025, .017, 0, 1),
               (.303, .235, .028, .016, 0, 1), (.296, .228, .028, .015, 0, 1),
               (.292, .224, .025, .014, 0, 1), (.288, .220, .003, .013, 1, 0),
               (.278, .210, 0, .012, 1, 0))
    rings = []
    corner_steps = 18
    for w, d, z, corner, slope, lip in profile:
        outline = list(rounded_rectangle(w, d, z, corner, corner_steps))
        split = corner_steps * 2
        first, last = outline[split - 1][1], outline[split][1]
        outline[split:split] = [(-w / 2, first + (last - first) * t, z)
                                for t in (.55, .73, .81, .89, .95)]
        rings.append([(x, y, z + slope * tray_floor(x)
                       - lip * .006 * max(0, 1 - abs(y + .072) / .027) * max(0, 1 - (x + w / 2) / .013))
                      for x, y, _ in outline])
    return ring_surface(TRAY, rings, [material], caps=(True, True))


def bent_wire(name, points, radius, material):
    centers = [Vector(point) for point in points]
    path = [centers[0]]
    for start, corner, end in zip(centers[:-2], centers[1:-1], centers[2:], strict=True):
        setback = min(.010, (corner - start).length * .35, (end - corner).length * .35)
        enter = corner + (start - corner).normalized() * setback
        leave = corner + (end - corner).normalized() * setback
        path.extend((1 - t) ** 2 * enter + 2 * t * (1 - t) * corner + t * t * leave
                    for t in (i / 12 for i in range(13)))
    path.append(centers[-1])
    return tube(name, path, radius, material, 16)


def perimeter(steel):
    centers = [Vector(point) for point in rounded_rectangle(.276, .184, .040, .019, 16)]
    rings = []
    for i, point in enumerate(centers):
        tangent = (centers[(i + 1) % len(centers)] - centers[i - 1]).normalized()
        outward = Vector((tangent.y, -tangent.x, 0))
        rings.append([point + .003 * (outward * cos(a) - Vector((0, 0, sin(a))))
                      for a in (tau * j / 20 for j in range(20))])
    return ring_surface("沥水架_一体闭合弯钢外框", rings, [steel], closed_rows=True)


def draining_rack():
    steel = satin_steel(RACK, keep_existing=True)
    for node in steel.node_tree.nodes:
        if node.type == "NORMAL_MAP":
            node.inputs["Strength"].default_value = .14
    resin = room_material("沥水架_石墨色注塑接水盘", (.056, .064, .061), .42)
    rubber = room_material("沥水架_低反射硅胶止滑件", (.026, .033, .031), .65)
    fixed = [drip_tray(resin)]
    parts = [perimeter(steel)]
    for x in (-SUPPORT_X, SUPPORT_X):
        for y in (-SUPPORT_Y, SUPPORT_Y):
            floor = tray_floor(x)
            foot = cylinder(FEET, (x, y, .003), .0115, .006, rubber, vertices=48)
            pad = cylinder(PADS, (x, y, (floor + SEAT_TOP) / 2), .0072, SEAT_TOP - floor,
                           rubber, vertices=48)
            for part in (foot, pad):
                part.data.name = part.name
                fixed.append(part)
        parts.append(bent_wire(SADDLES, ((x, -.094, .040), (x, -.084, SEAT_TOP + .0026),
                              (x, .084, SEAT_TOP + .0026), (x, .094, .040)), .0026, steel))
    for y in (-.081, -.033, .033, .081):
        parts.append(tube("沥水架_承重钢横梁", [(-.136, y, .039), (.136, y, .039)], .0027, steel, 18))
    for i in range(11):
        x = (i - 5) * .024
        parts.append(tube("沥水架_承碟钢丝", [(x, -.090, .043), (x, .090, .043)], .002, steel, 16))
    for i in range(6):
        x = (i - 2.5) * .040
        points = ((x - .004, -.080, .039), (x, -.063, .072), (x + .015, -.034, .1112),
                  (x + .015, .034, .1112), (x + .007, .063, .072), (x + .003, .080, .039))
        parts.append(bent_wire("沥水架_整根圆角折弯分碟钢丝", points, .00265, steel))
    axis = bpy.data.objects.new(RACK_LIFT, None)
    axis.empty_display_size = .023
    bpy.context.scene.collection.objects.link(axis)
    return [*fixed, parent_parts(axis, parts), *parts]
