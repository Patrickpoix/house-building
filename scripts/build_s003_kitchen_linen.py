"""制作沿石英台边悬垂的亚麻棉台布与双折锁线。"""

from functools import partial
from math import cos, exp, pi, sin, sqrt, tau
from pathlib import Path
from tempfile import TemporaryDirectory

from mathutils import Vector
import numpy as np

from build_s003_living import mesh_object, room_material
from refine_bedroom_bedding import boundary
from texture_a019_study import RESOLUTION, save_image


LINEN_BODY = "台沿搭布_平织裁片与双折边"
LINEN_SEAM = "台沿搭布_锁式棉线"
SIZE_X, REAR_LENGTH, DROP_LENGTH = .235, .177, .156
TOP_OFFSET, FABRIC, HEM = .0119, .00072, .0088
BEND_RADIUS = .0029
STRIPES = ((.0854, .0867), (.091, .095))
YARN_PITCH, THREADS = .00070, 48
TILE = YARN_PITCH * THREADS


def linear_samples(low, high, count, extra):
    return sorted({round(low + (high - low) * i / count, 7) for i in range(count + 1)}
                  | {round(x, 7) for x in extra})


def smoothstep(value):
    t = max(0.0, min(1.0, value))
    return t*t*(3 - 2*t)


def drape(x, s):
    thickness_offset = .5 * FABRIC + .00011
    top = TOP_OFFSET + thickness_offset
    if s < 0:
        return Vector((x, -s, top))
    bend = min(s / BEND_RADIUS, pi / 2)
    free = max(0.0, s - BEND_RADIUS * pi / 2)
    y = -BEND_RADIUS * sin(bend)
    z = top - BEND_RADIUS * (1 - cos(bend)) - free
    # 顺垂长度逐渐释放台边固定的横向纤维，两道起伏由等长横截面导出。
    u = x / SIZE_X
    response = 1 - exp(-(free / .096)**2)
    amplitudes = (.0068, .0021)
    frequencies = (1.68 * tau, 2.57 * tau)
    phases = (.42, -1.21)
    folds = zip(amplitudes, frequencies, phases, strict=True)
    y -= response * (.0101 + sum(a * cos(w * u + p) for a, w, p in folds))
    projection = 0.0
    for step in range(8):
        at = u * (step + .5) / 8
        slope = response * sum(a * w * sin(w * at + p) / SIZE_X
                               for a, w, p in zip(amplitudes, frequencies, phases, strict=True))
        projection += sqrt(1 - slope*slope) / 8
    return Vector((x * projection, y, z + .0006 * response))


def cloth_point(x, s):
    point = drape(x, s)
    delta = .00008
    cross = (drape(x + delta, s) - drape(x - delta, s)).normalized()
    length = (drape(x, s + delta) - drape(x, s - delta)).normalized()
    normal = length.cross(cross).normalized()
    edge = min(SIZE_X / 2 - abs(x), REAR_LENGTH + s, DROP_LENGTH - s)
    # 两次翻折的厚度留在外侧，受台面承托的反面仍平贴。
    doubled = .00092 * (1 - smoothstep((edge - HEM + .0016) / .0016))
    doubled *= .63 + .37 * smoothstep(edge / .0013)
    outer = point + normal * (.5 * FABRIC + doubled)
    inner = point - normal * (.5 * FABRIC)
    return outer, inner, normal, cross, length


def linen_body(fabric, stripe):
    half = SIZE_X / 2
    bands = [side * x for side in (-1, 1) for span in STRIPES for x in span]
    xs = linear_samples(-half, half, 68,
                        [*bands, *(side * (half - offset) for side in (-1, 1)
                                   for offset in (.0007, .0016, HEM - .0016, HEM, HEM + .001))])
    ss = linear_samples(-REAR_LENGTH, DROP_LENGTH, 100,
                        [*(BEND_RADIUS * pi / 2 * i / 12 for i in range(13)),
                         *(-REAR_LENGTH + t for t in (.0007, .0016, HEM - .0016, HEM)),
                         *(DROP_LENGTH - t for t in (.0007, .0016, HEM - .0016, HEM))])

    def dye(x, _):
        return int(any(low <= abs(x) < high for low, high in STRIPES))

    return cloth_shell(LINEN_BODY, (fabric, stripe), cloth_point, xs, ss, TILE, dye, "亚麻原裁片尺寸")


def cloth_shell(name, materials, point, xs, ss, tile, material_at, uv_name, *, edge_material=0):
    half = (xs[-1] - xs[0]) / 2
    front, back, uvs = [], [], []
    for s in ss:
        for x in xs:
            outer, inner, *_ = point(x, s)
            front.append(outer)
            back.append(inner)
            uvs.append(((x + half) / tile, (s - ss[0]) / tile))
    columns, rows = len(xs), len(ss)
    count = len(front)
    faces, slots = [], []
    for row in range(rows - 1):
        for column in range(columns - 1):
            a = row * columns + column
            face = (a, a + columns, a + columns + 1, a + 1)
            faces.extend((face, tuple(i + count for i in reversed(face))))
            material = material_at((xs[column] + xs[column + 1]) / 2, (ss[row] + ss[row + 1]) / 2)
            slots.extend((material, material))
    perimeter = boundary(columns, rows)
    edge_uv = []
    travelled = 0.0
    for first, second in zip(perimeter, [*perimeter[1:], perimeter[0]], strict=True):
        faces.append((first, second, second + count, first + count))
        slots.append(edge_material)
        following = travelled + (front[second] - front[first]).length
        edge_uv.append(((travelled / tile, 0), (following / tile, 0),
                        (following / tile, (front[second] - back[second]).length / tile),
                        (travelled / tile, (front[first] - back[first]).length / tile)))
        travelled = following
    cloth = mesh_object(name, [*front, *back], faces, materials)
    uv = cloth.data.uv_layers.new(name=uv_name)
    face_count = 2 * (rows - 1) * (columns - 1)
    for face, material in zip(cloth.data.polygons, slots, strict=True):
        face.material_index = material
        face.use_smooth = face.index < face_count
        coordinates = ([uvs[cloth.data.loops[i].vertex_index % count] for i in face.loop_indices]
                       if face.use_smooth else edge_uv[face.index - face_count])
        for i, texcoord in zip(face.loop_indices, coordinates, strict=True):
            uv.data[i].uv = texcoord
    return cloth


def linen_seam(material):
    half = SIZE_X / 2
    pitch, inner = .00305, HEM - .0012
    lines = (
        *(("s", side * (half - inner), -REAR_LENGTH + inner, DROP_LENGTH - inner) for side in (-1, 1)),
        *(("x", end, -half + inner, half - inner) for end in (-REAR_LENGTH + inner, DROP_LENGTH - inner)),
    )
    return fabric_lockstitch(LINEN_SEAM, material, cloth_point, lines, pitch)


def fabric_lockstitch(name, material, fabric_point, lines, pitch):
    vertices, faces, uvs = [], [], []
    for axis, fixed, low, high in lines:
        steps = int((high - low) / pitch)
        for i in range(steps):
            first = len(vertices)
            middle = low + (high - low) * (i + .5) / steps
            for lead, lift, radius in ((-.00105, -.00003, .000077), (0, .00017, .000125),
                                       (.00105, -.00003, .000077)):
                x, s = (fixed, middle + lead) if axis == "s" else (middle + lead, fixed)
                point, _, normal, cross, length = fabric_point(x, s)
                side = cross if axis == "s" else -length
                for j in range(6):
                    angle = tau * j / 6
                    vertices.append(point + normal * (lift + radius * sin(angle)) + side * (radius * cos(angle)))
                    uvs.append((j / 6, .5 + lead / pitch))
            for j in range(6):
                k = (j + 1) % 6
                faces.extend(((first + j, first + k, first + k + 6, first + j + 6),
                              (first + j + 6, first + k + 6, first + k + 12, first + j + 12)))
            faces.extend((tuple(first + j for j in range(5, -1, -1)),
                          tuple(first + j for j in range(12, 18))))
    seam = mesh_object(name, vertices, faces, [material])
    uv = seam.data.uv_layers.new(name="锁线展开")
    for face in seam.data.polygons:
        face.use_smooth = len(face.vertices) == 4
        for i in face.loop_indices:
            uv.data[i].uv = uvs[seam.data.loops[i].vertex_index]
    return seam


def woven_materials(output):
    pack = partial(save_image, output=output, pack=True)

    coordinate = np.arange(RESOLUTION, dtype=np.float32) * THREADS / RESOLUTION
    yarn = np.floor(coordinate + .5).astype(np.int32)
    across = (coordinate - yarn) / .493
    # 两向纱线每隔一个交点换层，圆截面和遮蔽都来自同一个平织表面。
    crest = np.sqrt(np.maximum(0, 1 - across**2))
    parity = 1 - 2 * (yarn % 2)
    curve = np.cos(pi * coordinate)
    warp = crest[None, :] * (.000104 + .000044 * parity[None, :] * curve[:, None])
    weft = crest[:, None] * (.000104 - .000044 * parity[:, None] * curve[None, :])
    height = np.maximum(warp, weft).astype(np.float32)
    brightness = .63 + .38 * np.clip(height / .000148, 0, 1)
    step = 2 * TILE / RESOLUTION
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) / step
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) / step
    normal = np.stack((-dx, -dy, np.ones_like(height)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    maps = {
        "Roughness": pack("A142_亚麻棉_Roughness", .77 + .10 * (1 - brightness), True),
        "Normal": pack("A142_亚麻棉_Normal", .5 + .5 * normal, True),
    }
    result = []
    for name, warp_color, weft_color in (
        ("原色亚麻棉", (.56, .463, .352), (.612, .526, .431)),
        ("蓝灰染纱", (.078, .141, .145), (.106, .176, .183)),
    ):
        mat = room_material(f"台沿搭布_{name}", warp_color, .77)
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes["Principled BSDF"]
        shader.inputs["Sheen Weight"].default_value = .16
        shader.inputs["Specular IOR Level"].default_value = .28
        dye = np.where((warp > weft)[:, :, None], np.asarray(warp_color, dtype=np.float32),
                       np.asarray(weft_color, dtype=np.float32))
        color = pack(f"A142_{name}_BaseColor", brightness[:, :, None] * dye, False)
        for socket, image in {"Base Color": color, **maps}.items():
            node = nodes.new("ShaderNodeTexImage")
            node.image = image
            value = node.outputs["Color"]
            if socket == "Normal":
                bump = nodes.new("ShaderNodeNormalMap")
                bump.inputs["Strength"].default_value = .72
                links.new(value, bump.inputs["Color"])
                value = bump.outputs["Normal"]
            links.new(value, shader.inputs[socket])
        result.append(mat)
    return result


def countertop_towel():
    with TemporaryDirectory(prefix="house-counter-linen-pbr-") as source:
        fabric, stripe = woven_materials(Path(source))
    thread = room_material("台沿搭布_米灰棉质锁线", (.438, .354, .273), .79)
    return [linen_body(fabric, stripe), linen_seam(thread)]
