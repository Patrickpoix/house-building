"""制作连续注塑柄、包胶握片和逐丝圆头的紧凑软毛牙刷。"""

from math import copysign, cos, pi, sin, sqrt, tau

import bpy
import numpy as np

from build_s003_bookshelf_study import drill
from build_s003_lived_in import ring_surface
from build_s003_living import mesh_object, room_material
from build_s003_reusable_openings import cut_mortise


BRUSH = "A156"
BODY, GRIP, FILAMENTS = "牙刷_一体注塑柄颈与刷头", "牙刷_二次包胶握片", "牙刷_圆头尼龙丝"
ANCHORS = "牙刷_植毛热熔根片"
# 沿柄轴依次为位置、半宽、底面、顶面，单位为米。
MOLD = np.array((
    (-.0821, .000024, .00388, .00392), (-.08202, .00105, .00328, .00452),
    (-.0818, .0022, .0023, .0059),
    (-.0804, .0043, .0010, .0071), (-.077, .00540, .00027, .00815),
    (-.070, .0060, 0, .0091), (-.058, .00625, 0, .00955),
    (-.043, .00609, .00025, .00985), (-.024, .00547, .0006, .00995),
    (-.006, .00582, .0008, .01025), (.008, .00560, 0, .01005),
    (.019, .00478, 0, .0092), (.030, .00365, .00145, .0082),
    (.042, .00323, .00305, .00805), (.049, .00405, .0047, .01005),
    (.054, .00575, .0058, .01185), (.059, .0064, .00595, .01224),
    (.067, .00620, .00605, .01229), (.073, .00567, .00623, .01228),
    (.0768, .00468, .00665, .01195), (.0788, .00330, .00730, .01135),
    (.0797, .0016, .00805, .01060), (.07994, .00065, .00888, .00976),
    (.0800, .000024, .00930, .00934),
))
SECTION_POWER = .63
TUFT_RADIUS = .000788
ROOT_LEVEL = .01015
FILAMENT_RADIUS = .000053
GRID_STEP = .000127
TUFT_CENTERS = tuple((x, y, color) for y, row, color in (
    (.0548, (-.00155, .00155), 0), (.0576, (-.00302, 0, .00302), 0),
    (.0604, (-.00329, 0, .00329), 0), (.0632, (-.00329, 0, .00329), 0),
    (.0660, (-.00315, 0, .00315), 0), (.0688, (-.00298, 0, .00298), 0),
    (.0716, (-.00280, 0, .00280), 1), (.0744, (-.00143, .00143), 1),
) for x in row)
FIBER_GRID = tuple((GRID_STEP * (q + r / 2), GRID_STEP * sqrt(3) / 2 * r)
                   for q in range(-5, 6) for r in range(-5, 6) if abs(q + r) <= 5)


def section(y):
    index = int(np.clip(np.searchsorted(MOLD[:, 0], y, side="right") - 1, 0, len(MOLD) - 2))
    a, b = MOLD[index:index + 2]
    d = b[0] - a[0]
    rate = (b[1:] - a[1:]) / d
    tangents = []
    for other_index, anchor in ((index - 1, a), (index + 2, b)):
        if 0 <= other_index < len(MOLD):
            other = MOLD[other_index]
            slope = (anchor[1:] - other[1:]) / (anchor[0] - other[0])
            tangent = np.zeros_like(rate)
            np.divide(2 * rate * slope, rate + slope, out=tangent, where=rate * slope > 0)
        else:
            tangent = rate
        tangents.append(tangent)
    t = (y - a[0]) / d
    return a[1:] + (b[1:] - a[1:]) * t * t * (3 - 2 * t) + d * t * (1 - t) * (
        (1 - t) * tangents[0] - t * tangents[1])


def top_at(x, profile):
    width, bottom, top = profile
    return (top + bottom) / 2 + (top - bottom) / 2 * (1 - (abs(x) / width) ** (2 / SECTION_POWER)) ** (SECTION_POWER / 2)


def molded_core(material):
    rings = []
    for y in np.unique(np.concatenate((MOLD[:, 0], np.linspace(MOLD[0, 0], MOLD[-1, 0], 181)))):
        w, bottom, top = section(y)
        row = []
        for i in range(48):
            a = tau * i / 48
            x = -w * copysign(abs(cos(a)) ** SECTION_POWER, cos(a))
            z = (bottom + top) / 2 + (top - bottom) / 2 * copysign(abs(sin(a)) ** SECTION_POWER, sin(a))
            row.append((x, y, z))
        rings.append(row)
    core = ring_surface(BODY, rings, [material], caps=(True, True))
    holes = [((x, y, ROOT_LEVEL + .0016), TUFT_RADIUS, .0032) for x, y, _ in TUFT_CENTERS]
    drill(core, holes, (0, 0, 0), material, sides=24)
    return core


def overmold(material, *, tool=False):
    rings = []
    start, end = -.070, .018
    clearance = .000035 if tool else 0
    for y in np.linspace(start - clearance, end + clearance, 257):
        base = section(float(y))
        blend = sqrt(max(.001, 1 - (max(start + .005 - y, y - end + .005, 0) / (.005 + clearance)) ** 2))
        half = max(.00005, blend * (.00245 + .00084 * (1 + cos(pi * (y - .001) / .067)) / 2))
        half += clearance
        bulge = .00027 * max(0, 1 - ((y - .002) / .018) ** 4) * (max(0, cos(tau * (y - .001) / .0037)) ** 3)
        row = []
        for i in range(28):
            a = tau * i / 28
            x = -half * cos(a)
            arch = sin(a)
            level = top_at(x, base)
            top = (.00130 if tool else .00023) + bulge
            bottom = .00063 + clearance
            z = level + (top if arch >= 0 else bottom) * arch
            row.append((x, float(y), z))
        rings.append(row)
    return ring_surface(GRIP if not tool else "牙刷_包胶嵌槽刀具", rings, [material], caps=(True, True))


def nylon_bristles(materials):
    vertices, faces, indices = [], [], []
    sides, rings = 6, 5
    circle = tuple((cos(tau * i / sides), sin(tau * i / sides)) for i in range(sides))
    for x, y, color in TUFT_CENTERS:
        for dx, dy in FIBER_GRID:
            peak = .02062 + .00040 * (abs(x + dx) / .004) ** 2 + .00016 * ((y + dy - .064) / .011) ** 2
            tilt_x = .00012 * x / .0033 + dx * .28
            tilt_y = .00012 * (y - .064) / .010 + dy * .28
            start = len(vertices)
            for level, offset, radius in (
                    (ROOT_LEVEL + .000025, 0, FILAMENT_RADIUS), (.0156, .48, FILAMENT_RADIUS),
                    (peak - .000060, 1, FILAMENT_RADIUS * .95),
                    (peak - .000021, 1, FILAMENT_RADIUS * .70), (peak, 1, FILAMENT_RADIUS * .18)):
                vertices.extend((x + dx + tilt_x * offset + u * radius, y + dy + tilt_y * offset + v * radius, level)
                                for u, v in circle)
            faces.append(tuple(start + j for j in reversed(range(sides))))
            for layer in range(rings - 1):
                for edge in range(sides):
                    a, b = start + layer * sides + edge, start + layer * sides + (edge + 1) % sides
                    faces.append((a, b, b + sides, a + sides))
            faces.append(tuple(start + (rings - 1) * sides + j for j in range(sides)))
            indices.extend([color] * (2 + sides * (rings - 1)))
    part = mesh_object(FILAMENTS, vertices, faces, materials)
    uv = part.data.uv_layers.new(name="尼龙丝展开")
    for face, color in zip(part.data.polygons, indices, strict=True):
        face.material_index = color
        face.use_smooth = len(face.vertices) == 4
        for index in face.loop_indices:
            vertex = part.data.loops[index].vertex_index % (rings * sides)
            layer, column = divmod(vertex, sides)
            if len(face.vertices) == 4:
                corner = (column if column else sides * int(
                    any(part.data.loops[k].vertex_index % sides == sides - 1 for k in face.loop_indices)))
                uv.data[index].uv = (corner / sides, layer / (rings - 1))
            else:
                u, v = circle[column]
                uv.data[index].uv = (.5 + .5 * u, .5 + .5 * v)
    return part


def fused_anchors(material):
    station = ((.000738, ROOT_LEVEL + .000010), (.000768, ROOT_LEVEL + .00009),
               (.000767, ROOT_LEVEL + .00046), (.000735, ROOT_LEVEL + .00051))
    vertices, faces = [], []
    sides = 24
    for x, y, _ in TUFT_CENTERS:
        start = len(vertices)
        vertices.extend((x + r * cos(tau * i / sides), y + r * sin(tau * i / sides), z)
                        for r, z in station for i in range(sides))
        faces.append(tuple(range(start + sides - 1, start - 1, -1)))
        for ring in range(len(station) - 1):
            for i in range(sides):
                a, b = start + ring * sides + i, start + ring * sides + (i + 1) % sides
                faces.append((a, b, b + sides, a + sides))
        end = start + (len(station) - 1) * sides
        faces.append(tuple(range(end, end + sides)))
    part = mesh_object(ANCHORS, vertices, faces, [material])
    uv = part.data.uv_layers.new(name="热熔底片平面UV")
    for face in part.data.polygons:
        face.use_smooth = len(face.vertices) == 4
        for idx in face.loop_indices:
            x, y, _ = vertices[part.data.loops[idx].vertex_index]
            uv.data[idx].uv = (.5 + x / .016, (y - .05) / .030)
    return part


def toothbrush():
    plastic = room_material("牙刷_雾蓝聚丙烯", (.105, .246, .267), .30)
    rubber = room_material("牙刷_深青细哑TPE", (.026, .078, .079), .58)
    bristles = [room_material("牙刷_半透本白尼龙", (.80, .82, .75), .29),
                room_material("牙刷_雾青尼龙尖端束", (.35, .59, .54), .30)]
    for material in bristles:
        shader = material.node_tree.nodes["Principled BSDF"]
        shader.inputs["IOR"].default_value = 1.53
        shader.inputs["Transmission Weight"].default_value = .21
    body = molded_core(plastic)
    grip = overmold(rubber)
    cut_mortise(body, overmold(plastic, tool=True))
    bpy.context.view_layer.update()
    return [body, grip, nylon_bristles(bristles), fused_anchors(bristles[0])]
