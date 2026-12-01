"""加工扁钢开口圈和两枚各有贯通握眼的玄关钥匙。"""

from math import cos, radians, sin, tau
import bpy
from mathutils import Matrix, Vector

from build_a019_study import rounded_box
from build_s003_baking_and_serving import align
from build_s003_bookshelf_study import drill
from build_s003_dining import rounded_rectangle
from build_s003_lived_in import ring_surface
from build_s003_living import mesh_object, room_material
from build_s003_reusable_openings import cut_mortise, parent_parts


KEYS = "A152"
SPLIT_RING = "钥匙串_两层扁截面弹簧钢圈"
KEY_BODY = "钥匙串_镍银通芯钥匙"
KEY_AXIS = "钥匙串_钥匙装配轴"
GRIP = "钥匙串_通芯包胶握片"
EYE_RADIUS = .0045
COIL_RADIUS = .01535
COIL_ROLL = radians(-10.5)


def flat_coil(steel):
    turns, steps = 2 * tau - .24, 350
    rings = []
    for index in range(steps + 1):
        t = turns * index / steps
        angle = t + radians(146)
        end = min(1, min(t, turns - t) / .20)
        eased = end * end * (3 - 2 * end)
        center_z = .00102 * t / tau
        width = .00235 * (.72 + .28 * eased)
        gauge = .00089 * (.52 + .48 * eased)
        section = list(rounded_rectangle(width, gauge, 0, .00017, 5))
        rings.append([((COIL_RADIUS + u) * cos(angle), (COIL_RADIUS + u) * sin(angle), center_z + z)
                      for u, z, _ in reversed(section)])
    return ring_surface(SPLIT_RING, rings, [steel], caps=(True, True))


def blank(name, outline, thickness, finish, bore, edge_width):
    count = len(outline)
    vertices = [(x, y, z) for z in (-thickness / 2, thickness / 2) for x, y in outline]
    faces = [tuple(reversed(range(count))), tuple(range(count, 2 * count))]
    faces.extend((i, (i + 1) % count, (i + 1) % count + count, i + count) for i in range(count))
    part = mesh_object(name, vertices, faces, [finish])
    uv = part.data.uv_layers.new(name="沿钥匙长轴UV")
    for face in part.data.polygons:
        for loop in face.loop_indices:
            vertex = part.data.loops[loop].vertex_index
            x, y, z = vertices[vertex]
            if face.index < 2:
                uv.data[loop].uv = (x / .064 + .25, y / .049 + .235 + .43 * face.index)
            else:
                side = face.index - 2
                end = vertex % count == (side + 1) % count
                u = (side + end) / count
                uv.data[loop].uv = (.035 + .93 * u, .91 + .055 * (z / thickness + .5))
    drill(part, [((0, 0, 0), bore, thickness + .004)], (0, 0, 0), finish, sides=96)
    edge = part.modifiers.new("钥匙胚抛圆", "BEVEL")
    edge.width, edge.segments = edge_width, 4
    part.modifiers.new("保留压制平面", "WEIGHTED_NORMAL")
    return part


def bow(half_length, half_width):
    return [(half_length * cos(a), half_width * sin(a)) for a in
            (radians(31) + radians(298) * index / 48 for index in range(49))]


def key_bodies(nickel, polymer):
    keys = []
    profiles = (
        ((.0126, -.00433), (.0372, -.00433), (.0427, -.0024), (.0430, .00148), (.0405, .00305),
         (.0350, .00305), (.0327, .0013), (.0288, .0013), (.0262, .00380), (.0218, .00380),
         (.0205, .0021), (.0172, .0021), (.0160, .00433), (.0126, .00433)),
        ((.0116, -.0040), (.0350, -.0040), (.0394, -.0021), (.0394, .0012), (.0375, .00365),
         (.0326, .00365), (.0307, .0013), (.0270, .0013), (.0250, .00365), (.0116, .00365)),
    )
    for index, profile in enumerate(profiles, 1):
        shoulders = bow(.0106, .0093) if index == 1 else bow(.0080, .0068)
        radius = EYE_RADIUS if index == 1 else .00470
        body = blank(f"{KEY_BODY}_{index}", [*shoulders, *profile], .00195, nickel, radius, .00024)
        for sign, y in ((1, -.00185), (-1, -.00138)):
            cutter = rounded_box("钥匙串_纵向浅槽刀具", (.029, y, sign * .00105),
                                 (.0288, .00118, .00090), .00031, nickel)
            cut_mortise(body, cutter)
        parts = [body]
        if index == 2:
            face = [(.0111 * cos(a), .0090 * sin(a)) for a in (tau * i / 80 for i in range(80))]
            parts.append(blank(GRIP, face, .00335, polymer, EYE_RADIUS, .00064))
        keys.append(parts)
    return keys


def rest(parts, pose):
    align(parts, pose)
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    z = min((part.matrix_world @ vertex.co).z for part in parts
            for vertex in part.evaluated_get(depsgraph).data.vertices)
    align(parts, Matrix.Translation((0, 0, -z)))


def keyring():
    steel = room_material("钥匙串_缎抛弹簧不锈钢", (.58, .55, .50), .24, 1)
    nickel = room_material("钥匙串_精抛镍银压制胚", (.68, .654, .60), .27, 1)
    polymer = room_material("钥匙串_苔绿注塑包胶", (.057, .125, .086), .39)
    coil = flat_coil(steel)
    rest([coil], Matrix.Rotation(COIL_ROLL, 4, "Y"))
    parts = [coil]
    # 两组姿态同时满足握眼套入双圈和钥匙自然落在同一个支承面。
    poses = ((-35, -12, -37, 0), (35, 13, 32, 8))
    for index, ((polar, yaw, roll, pitch), key) in enumerate(zip(poses, key_bodies(nickel, polymer), strict=True), 1):
        angle = radians(polar)
        eye = Vector((COIL_RADIUS * cos(angle), COIL_RADIUS * sin(angle), 0))
        pose = (Matrix.Translation(eye) @ Matrix.Rotation(radians(yaw), 4, "Z")
                @ Matrix.Rotation(radians(roll), 4, "X") @ Matrix.Rotation(radians(pitch), 4, "Y"))
        rest(key, pose)
        axis = bpy.data.objects.new(f"{KEY_AXIS}_{index}", None)
        axis.empty_display_size = .008
        bpy.context.scene.collection.objects.link(axis)
        axis.matrix_world = key[0].matrix_world.copy()
        parent_parts(axis, key)
        parts.extend((*key, axis))
    bpy.context.view_layer.update()
    return parts
