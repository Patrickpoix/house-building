"""制作玄关毛毡鞋、起居精装书和靠垫、主卧床头钟的可复用首款。"""

import argparse
from math import copysign, cos, pi, radians, sin, sqrt, tau
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_a019_study import rounded_box
from build_s003_bedroom import STAGES
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_kitchen_everyday import tube
from build_s003_linen_cushion import CUSHION, cushion, sofa_contact
from build_s003_living import LIBRARY, RENDERS, cylinder, mesh_object, own_collection, place_new, room_material, write_asset_package
from texture_a019_study import RESOLUTION, save_image
from texture_s003_plain_weave import TILE, plain_weave_materials

SLIPPERS, BOOK, CLOCK = ("A166", "A167", "A169")
VIEWS = {
    "entry-felt-slippers": ((8.32, 2.12, 0.72), (7.51, 2.61, 0.17), 39),
    "living-book-and-cushion": ((2.55, 5.12, 1.39), (1.52, 6.26, 0.47), 29),
    "bedroom-bedside-clock": ((2.1, 1.31, 1.20), (0.71, 0.78, 0.56), 51),
}


FELT_TILE = .064


def felt_materials():
    rng = np.random.default_rng(166)
    surface = np.zeros((RESOLUTION, RESOLUTION), dtype=np.float32)
    # 平铺内不同走向的纤维同样稠密，保留压毡本色的细微色差。
    for dy, dx in ((1, 0), (0, 1), (1, 1), (-1, 1), (1, 2), (2, -1)):
        grain = rng.standard_normal(surface.shape, dtype=np.float32)
        for i in range(-4, 5):
            surface += (5 - abs(i)) / 25 * np.roll(grain, (i * dy, i * dx), (0, 1))
    relief = .000021 * np.tanh(surface)
    spacing = 2 * FELT_TILE / RESOLUTION
    dx = (np.roll(relief, -1, 1) - np.roll(relief, 1, 1)) / spacing
    dy = (np.roll(relief, -1, 0) - np.roll(relief, 1, 0)) / spacing
    normal = np.stack((-dx, -dy, np.ones_like(dx)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    palette = (("暖栗外毡", (.296, .169, .087), .18), ("燕麦内毡", (.494, .397, .288), .17))
    with TemporaryDirectory(prefix="house-felted-wool-") as folder:
        output = Path(folder)
        normal_image = save_image("A166_压毡纤维_Normal", normal * .5 + .5, True, output=output, pack=True)
        materials = []
        for label, color, sheen in palette:
            variation = 1 + .093 * np.tanh(surface)
            pixels = variation[..., None] * np.array(color, dtype=np.float32)
            image = save_image(f"A166_{label}_BaseColor", pixels, False, output=output, pack=True)
            mat = room_material(f"室内鞋_{label}", color, .87)
            nodes, links = mat.node_tree.nodes, mat.node_tree.links
            shader = nodes["Principled BSDF"]
            shader.inputs["Sheen Weight"].default_value = sheen
            shader.inputs["Sheen Roughness"].default_value = .65
            shader.inputs["Specular IOR Level"].default_value = .15
            texture = nodes.new("ShaderNodeTexImage")
            texture.image = image
            links.new(texture.outputs["Color"], shader.inputs["Base Color"])
            texture = nodes.new("ShaderNodeTexImage")
            texture.image = normal_image
            bump = nodes.new("ShaderNodeNormalMap")
            bump.inputs["Strength"].default_value = .51
            links.new(texture.outputs["Color"], bump.inputs["Color"])
            links.new(bump.outputs["Normal"], shader.inputs["Normal"])
            materials.append(mat)
    return materials


def ring_surface(name, rings, materials, caps=(False, False), closed_rows=False):
    columns = len(rings[0])
    vertices = [tuple(point) for row in rings for point in row]
    faces = []
    rows = len(rings) if closed_rows else len(rings) - 1
    for row in range(rows):
        for col in range(columns):
            a = row * columns + col
            b = row * columns + (col + 1) % columns
            faces.append((a, b, (b + columns) % len(vertices), (a + columns) % len(vertices)))
    if caps[0]:
        faces.append(tuple(reversed(range(columns))))
    if caps[1]:
        faces.append(tuple(range(len(vertices) - columns, len(vertices))))
    part = mesh_object(name, vertices, faces, materials)
    uv = part.data.uv_layers.new(name="分面UV")
    for face in part.data.polygons:
        face.use_smooth = len(face.vertices) == 4
        for loop in face.loop_indices:
            index = part.data.loops[loop].vertex_index
            row, col = divmod(index, columns)
            u = col / columns
            if len(face.vertices) == 4 and face.index % columns == columns - 1 and col == 0:
                u = 1
            v = row / rows
            if closed_rows and face.index // columns == rows - 1 and row == 0:
                v = 1
            if len(face.vertices) != 4:
                x, y, _ = vertices[index]
                u, v = 0.5 + x * 5, 0.5 + y * 3
            uv.data[loop].uv = (u, v)
    return part


def slippers():
    felt, lining = felt_materials()
    rubber = room_material("室内鞋_石墨防滑橡胶", (0.061, 0.055, 0.049), 0.84)
    angles = [tau * i / 128 for i in range(128)]

    def sole_outline(angle):
        forward = -cos(angle)
        x = sin(angle) * (0.052 - 0.008 * forward - 0.004 * forward ** 2)
        x += 0.007 * (1 - forward) / 2
        return x, 0.136 * forward

    def toe_lift(y):
        return 0.009 * max(0, (-y - 0.084) / 0.052) ** 2

    parts = []
    for side in (-1, 1):
        name = "左" if side == -1 else "右"
        transform = Matrix.Translation((side * 0.064, side * 0.008, 0)) @ Matrix.Rotation(side * 0.055, 4, "Z")
        sole_rings = [[(side * x * width, y * width, z + toe_lift(y * width))
                       for x, y in map(sole_outline, angles)]
                      for width, z in ((.956, .0015), (.993, .0035), (1, .0065), (.977, .0114),
                                       (.9, .0114), (.81, .0114), (.69, .0114), (.52, .0114), (.29, .0114), (.08, .0114))]
        vamp, lining_start = shoe_upper(angles, side, sole_outline, toe_lift)
        # 镜像后反转环的绕序，保持鞋面法线朝外。
        if side < 0:
            sole_rings = [list(reversed(ring)) for ring in sole_rings]
        sole = ring_surface(f"{name}鞋_成型防滑外底", sole_rings, [rubber], (True, True))
        upper = ring_surface(f"{name}鞋_整毡鞋面和低后跟", vamp, [felt, lining], closed_rows=True)
        for face in upper.data.polygons:
            face.material_index = int(face.index // len(angles) >= lining_start)
        felt_uv(upper, vamp, 18)
        fuzz = wool_nap(f"{name}鞋_压毡表层短纤维", upper, felt, seed=166 + side)
        # 脚底浅槽和圆起的后跟床沿接住脚跟，外周延伸至内毡。
        bed_rings = [[Vector((x * scale, (y - .0021 * (max(y, 0) / .133)**4) * scale,
                              z + toe_lift(y * scale)
                              + curve * (.0028 * (abs(x) / .052)**2 + .0019 * (max(y, 0) / .136)**4)))
                      for x, y, _ in sole_rings[3]]
                     for scale, z, curve in ((.93, .0107, 0), (.984, .0131, .5), (.980, .0154, 1),
                                             (.906, .0158, 1), (.78, .0155, .8), (.61, .0150, .4),
                                             (.43, .0148, .1), (.23, .0148, 0), (.08, .0148, 0))]
        footbed = ring_surface(f"{name}鞋_独立压实鞋床", bed_rings, [lining], (True, True))
        felt_uv(footbed, bed_rings, 2, planar=True)
        treads = []
        for row in range(10):
            y = -0.104 + row * 0.022
            fraction = y / 0.136
            width = sqrt(1 - fraction ** 2) * (0.052 - 0.008 * fraction - 0.004 * fraction ** 2)
            center = 0.007 * (1 - fraction) / 2
            for half in (-1, 1):
                tread = rounded_box(f"{name}鞋_双斜坡防滑纹", (side * (center + half * width * 0.47), y,
                                                                   toe_lift(y) + 0.00115),
                                    (width * 0.72, 0.007, 0.0023), 0.001, rubber)
                tread.rotation_euler.z = radians(16) * half * side
                treads.append(tread)
        bpy.context.view_layer.update()
        shoe = [sole, upper, footbed, fuzz, *treads]
        for part in shoe:
            part.matrix_world = transform @ part.matrix_world
        parts.extend(shoe)
    return parts


def shoe_upper(angles, side, sole_outline, toe_lift):
    outer, inner = [], []
    for row in range(29):
        travel = row / 28
        outer_ring, inner_ring = [], []
        for angle in angles:
            nose = (1 + cos(angle)) / 2
            ox, oy = sole_outline(angle)
            hx = .003 + .040 * sin(angle) * (1 + .055 * sin(angle))
            hy = .054 - .074 * cos(angle)
            hz = .019 + .046 * nose**3.5
            sweep = sqrt(1 - travel * travel)
            x = hx + (ox - hx) * sweep
            y = oy + (hy - oy) * travel**1.25
            z = (.01035 + toe_lift(oy)) * (1 - travel) + hz * travel
            # 鞋楦撑满脚趾与脚背，后段在低口处渐薄并释放脚跟。
            z += .022 * nose**1.85 * sin(pi * travel)**1.25
            point = Vector((side * x, y, z))
            normal = Vector((side * sin(angle), -cos(angle), .25 + nose * travel)).normalized()
            thickness = .00315 + .00135 * nose
            outer_ring.append(point)
            inner_ring.append(point - thickness * normal)
        outer.append(outer_ring)
        inner.append(inner_ring)
    rolled = []
    for angle in (pi / 4, pi / 2, 3 * pi / 4):
        rolled.append([a.lerp(b, (1 - cos(angle)) / 2) + Vector((0, 0, .00095 * sin(angle)))
                       for a, b in zip(outer[-1], inner[-1], strict=True)])
    rings = outer + rolled + inner[::-1]
    return ([ring[::-1] for ring in rings] if side < 0 else rings), len(outer) + len(rolled) - 1


def felt_uv(part, rings, guide, *, planar=False):
    columns = len(rings[0])
    outline = rings[guide]
    around = [0.0]
    for a, b in zip(outline, [*outline[1:], outline[0]], strict=True):
        around.append(around[-1] + (b - a).length)
    along = [[0.0] * columns]
    for a, b in zip(rings, rings[1:]):
        along.append([value + (q - p).length for p, q, value in zip(a, b, along[-1], strict=True)])
    uv = part.data.uv_layers.active
    for face in part.data.polygons:
        for i in face.loop_indices:
            row, col = divmod(part.data.loops[i].vertex_index, columns)
            if planar:
                u, v, _ = rings[row][col]
            else:
                wrap = face.index % columns == columns - 1 and col == 0
                u, v = around[columns if wrap else col], along[row][col]
                if face.index // columns == len(rings) - 1 and row == 0:
                    v = along[-1][col] + (rings[row][col] - rings[-1][col]).length
            uv.data[i].uv = (u / FELT_TILE, v / FELT_TILE)


def wool_nap(name, upper, material, *, seed):
    mesh = upper.data
    mesh.calc_loop_triangles()
    skin = [tri for tri in mesh.loop_triangles if mesh.polygons[tri.polygon_index].material_index == 0]
    area = np.cumsum([tri.area for tri in skin])
    # 短纤维只在外毡露头。表面绝大部分的微观密度仍由 2K 法线表达。
    count = round(area[-1] * 770_000)
    rng = np.random.default_rng(seed)
    samples = rng.random((count, 6))
    faces, vertices, texture_coordinates = [], [], []
    source_uv = mesh.uv_layers.active.data
    for triangle, sampled in zip(np.searchsorted(area, samples[:, 0] * area[-1]), samples, strict=True):
        _, u, v, direction, size, lift = sampled.tolist()
        tri = skin[triangle]
        root = sqrt(u)
        weights = (1 - root, root * (1 - v), root * v)
        corners = [mesh.vertices[i] for i in tri.vertices]
        origin = sum((weight * corner.co for weight, corner in zip(weights, corners, strict=True)), Vector((0, 0, 0)))
        normal = sum((weight * corner.normal for weight, corner in zip(weights, corners, strict=True)), Vector((0, 0, 0))).normalized()
        tangent = normal.orthogonal().normalized()
        tangent = cos(tau * direction) * tangent + sin(tau * direction) * normal.cross(tangent)
        length = .00029 + .00068 * size
        across = tangent.cross(normal) * (.000016 + .000009 * lift)
        begin = origin - .00005 * normal
        middle = origin + length * (.47 * tangent + (.15 + .21 * lift) * normal)
        end = origin + length * (tangent + (.09 + .17 * lift) * normal)
        start = len(vertices)
        vertices.extend((begin - across, begin + across, middle + .68 * across, middle - .68 * across, end))
        faces.extend(((start, start + 1, start + 2, start + 3), (start + 3, start + 2, start + 4)))
        color_uv = sum((weight * source_uv[loop].uv for weight, loop in zip(weights, tri.loops, strict=True)), Vector((0, 0)))
        epsilon = length / FELT_TILE
        texture_coordinates.extend(color_uv + Vector((x * epsilon, y * epsilon))
                                   for x, y in ((0, 0), (.08, 0), (.07, .47), (.01, .47), (.04, 1)))
    fuzz = mesh_object(name, vertices, faces, [material])
    tex = fuzz.data.uv_layers.new(name="外毡纤维染色")
    for loop in fuzz.data.loops:
        tex.data[loop.index].uv = texture_coordinates[loop.vertex_index]
    return fuzz


BOOK_COVER_HEIGHT = .0363
BOOK_LEAF_PITCH = .000156
BOOK_GUTTER = -.0743
BOOK_BACK_CURVE = .0128


def book_case(cloth):
    parts = []
    for name, base in (("背板", 0.), ("封面", BOOK_COVER_HEIGHT - .00345)):
        profile = ((.0009, 0.), (.00028, .00022), (0., .00078), (0., .00266),
                   (.00029, .00319), (.00083, .00345))
        rows = [[(x + .006, y, z) for x, y, z in rounded_rectangle(.163 - 2*inset, .240 - 2*inset,
                                                                  base + height, .0044 - inset, 14)]
                for inset, height in profile]
        board = ring_surface(f"精装画册_书布翻口{name}", rows, [cloth], caps=(True, True))
        uv = board.data.uv_layers.active
        for face in board.data.polygons:
            for index in face.loop_indices:
                x, y, z = board.data.vertices[board.data.loops[index].vertex_index].co
                uv.data[index].uv = ((x + abs(face.normal.x) * (z - base)) / TILE,
                                     (y + abs(face.normal.y) * (z - base)) / TILE)
        parts.append(board)
    angles = [pi * step / 48 for step in range(49)]
    outline = [(rx, rz, a) for rx, rz, span in ((.0173, .01655, reversed(angles)), (.0163, .01555, angles))
               for a in span]
    # 圆脊沿两盖内侧收口，布套把封板与纸帖包在同一书脊中。
    rings = [[(-.0732 - rx * sin(a), y, .01815 + rz * cos(a)) for rx, rz, a in outline]
             for y in (-.1185, -.1166, .1166, .1185)]
    spine = ring_surface("精装画册_连续圆脊与书布翻口", rings, [cloth], caps=(True, True))
    uv = spine.data.uv_layers.active
    for loop in spine.data.loops:
        ray = outline[loop.vertex_index % len(outline)][2]
        y = spine.data.vertices[loop.vertex_index].co.y
        uv.data[loop.index].uv = ((-ray * .017 - .0732) / TILE, y / TILE)
    parts.append(spine)
    return parts


def book_signatures(paper, folded):
    parts = []
    for signature in range(12):
        vertices, faces = [], []
        for leaf in range(16):
            index = signature * 16 + leaf
            z = .00320 + index * BOOK_LEAF_PITCH
            gutter = BOOK_GUTTER - BOOK_BACK_CURVE * sin(pi * (index + .5) / 192)
            outline = list(rounded_rectangle(.081 - gutter, .227, 0, .00125, 4))
            start, n = len(vertices), len(outline)
            for height in (z, z + .000148):
                vertices.extend((x + (.081 + gutter) / 2, y, height) for x, y, _ in outline)
            faces.append(tuple(reversed(range(start, start + n))))
            for edge in range(n):
                a, b = start + edge, start + (edge + 1) % n
                faces.append((a, b, b + n, a + n))
            faces.append(tuple(range(start + n, start + 2*n)))
        part = mesh_object(f"精装画册_十六叶切齐纸帖_{signature + 1:02d}", vertices, faces, [paper, folded])
        uv = part.data.uv_layers.new(name="纸帖裁口")
        for polygon in part.data.polygons:
            axis = max(range(3), key=lambda i: abs(polygon.normal[i]))
            if axis != 2 and polygon.index < len(faces) // 16:
                polygon.material_index = 1
            u, v = (i for i in range(3) if i != axis)
            for position in polygon.loop_indices:
                point = vertices[part.data.loops[position].vertex_index]
                uv.data[position].uv = (point[u] / .24, point[v] / .24)
        parts.append(part)
    return parts


def book_headbands(material):
    parts = []
    for sign, name in ((-1, "下口"), (1, "上口")):
        points = []
        for index in range(49):
            t = index / 48
            points.append((BOOK_GUTTER + .00014 - BOOK_BACK_CURVE * sin(pi * t),
                           sign * .11368, .00385 + .02885 * t))
        parts.append(tube(f"精装画册_暖白织脊带{name}", points, .00057, material, sides=10))
    return parts


def book_cover_art(foil):
    parts = []
    z = BOOK_COVER_HEIGHT + .000022
    for title, y, size, spacing in (("S T I L L   R O O M S", .054, .0088, 1.06),
                                    ("NOTES ON LIGHT AT HOME", .038, .0043, 1.12)):
        font = bpy.data.curves.new(title, "FONT")
        font.body, font.size, font.align_x, font.space_character = title, size, "CENTER", spacing
        font.materials.append(foil)
        stamp = bpy.data.objects.new(title, font)
        bpy.context.collection.objects.link(stamp)
        stamp.location = (.006, y, z)
        bpy.context.view_layer.update()
        mesh = bpy.data.meshes.new_from_object(stamp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(stamp, do_unlink=True)
        bpy.data.curves.remove(font)
        glyphs = bpy.data.objects.new(title, mesh)
        bpy.context.collection.objects.link(glyphs)
        glyphs.location = (.006, y, z)
        parts.append(glyphs)
    for index in range(5):
        y = -.056 + index * .0088
        line = [(x, y + (.016 + .001 * index) * sin(2.15 * (x + .048) / .098), z)
                for x in np.linspace(-.048 + .003 * index, .049 + .002 * index, 40)]
        parts.append(tube("精装画册_浅金日光线", line, .00013, foil, sides=8))
    bpy.context.view_layer.update()
    return parts


def hardback():
    with TemporaryDirectory(prefix="house-book-cloth-") as folder:
        cloth, = plain_weave_materials(Path(folder), BOOK, "精装画册_书布",
                                       (("灰松绿", (.082, .144, .126), (.108, .178, .154)),),
                                       map_label="书布平织")
    paper = room_material("精装画册_细纹暖白纸", (.77, .728, .600), .89)
    folded = room_material("精装画册_书帖裁切间隙", (.59, .543, .449), .91)
    binding = room_material("精装画册_棉线织脊带", (.40, .323, .215), .78)
    foil = room_material("精装画册_柔金烫箔", (.46, .317, .132), .40, .69)
    return [*book_case(cloth), *book_signatures(paper, folded), *book_headbands(binding), *book_cover_art(foil)]


def alarm_clock():
    shell = room_material("床头钟_雾青粉末涂层", (.177, .261, .246), .47, .10)
    back = room_material("床头钟_深青灰后盖", (.104, .164, .154), .53)
    white = room_material("床头钟_暖象牙哑光面盘", (.848, .829, .756), .69)
    ink = room_material("床头钟_深石墨油墨", (.036, .044, .038), .64)
    minute_ink = room_material("床头钟_细分钟灰墨", (.199, .224, .207), .70)
    copper = room_material("床头钟_柔铜扫秒针", (.45, .199, .093), .39, .47)
    foot = room_material("床头钟_硅胶止滑片", (.057, .077, .066), .70)
    clear = room_material("床头钟_低反射透明面罩", (.995, .997, .996), .052)
    optics = clear.node_tree.nodes["Principled BSDF"]
    optics.inputs["Transmission Weight"].default_value = 1
    optics.inputs["IOR"].default_value = 1.49
    center_z = .054
    directions = [(cos(tau * index / 144), sin(tau * index / 144)) for index in range(144)]
    # 浅鼓壳沿深度收肩，底端的平面直接承重，正面保留圆形内座。
    profiles = ((.043, .041, .028), (.050, .047, .025), (.054, .051, .020),
                (.056, .054, .012), (.056, .054, -.010), (.054, .052, -.021),
                (.0513, .0508, -.0265), (.0497, .0492, -.0271))
    rings = []
    for rx, rz, depth in profiles:
        ring = []
        for x, z in directions:
            height = center_z + rz * copysign(abs(z) ** .84, z)
            rise = height - .0017
            bottom = .0017 + (rise + sqrt(rise * rise + .0019 ** 2)) / 2
            ring.append((rx * copysign(abs(x) ** .84, x), depth, bottom))
        rings.append(ring)
    for radius, depth in ((.0476, -.026), (.0467, -.0241), (.0465, -.0209),
                          (.0447, -.0200), (.0447, -.0138), (.0460, -.0128)):
        rings.append([(radius * x, depth, center_z + radius * z) for x, z in directions])
    housing = ring_surface("床头钟_带平底的连续收肩外壳", rings, [shell], caps=(True, True))
    parts = [cylinder("床头钟_表盘", (0, 0, .0145), .0456, .0022, white, vertices=120),
             cylinder("床头钟_独立玻璃面罩", (0, 0, .0226), .0471, .0019, clear, vertices=144),
             cylinder("床头钟_指针共轴帽", (0, 0, .0177), .00265, .0042, ink, vertices=64)]
    for i in range(60):
        angle = tau * i / 60
        length = .0062 if i % 15 == 0 else .0042 if i % 5 == 0 else .00135
        width = .00125 if i % 5 == 0 else .00044
        radius = .04175 - length / 2
        marker = rounded_box("床头钟_印刷分度", (radius * sin(angle), radius * cos(angle), .01562),
                             (width, length, .00008), .000035, minute_ink if i % 5 else ink)
        marker.rotation_euler.z = -angle
        parts.append(marker)
    for angle, length, width, z, material in ((305, .0300, .0032, .0167, ink),
                                               (56, .0400, .00195, .0177, ink),
                                               (185, .0430, .00075, .0188, copper)):
        spin = radians(angle)
        rotation = Matrix.Rotation(-spin, 3, "Z")
        stations = ((-.13, .62), (-.11, .96), (.10, 1.), (.61, .82), (.855, .65), (.87, .40))
        rings = [[rotation @ Vector((x, t * length, z - v)) for x, v, _ in
                  rounded_rectangle(width * taper, .00046, 0., .00014, 4)] for t, taper in stations]
        parts.append(ring_surface("床头钟_独立收尖指针", rings, [material], caps=(True, True)))
    turn = Matrix.Translation((0, 0, center_z)) @ Matrix.Rotation(pi / 2, 4, "X")
    bpy.context.view_layer.update()
    for part in parts:
        part.matrix_world = turn @ part.matrix_world
    parts += [housing,
              rounded_box("床头钟_低位后舱盖", (0, .0273, .044), (.058, .0031, .042), .0015, back),
              rounded_box("床头钟_顶端止闹键", (0, .005, .1087), (.022, .0094, .0048), .0023, back)]
    for x in (-.0125, .0125):
        parts.append(rounded_box("床头钟_隐蔽止滑片", (x, .000, .0023), (.011, .034, .0046), .0014, foot))
    return parts


def top_z(instance):
    return max((instance.matrix_world @ part.matrix_world @ Vector(point)).z
               for part in instance.instance_collection.objects if part.type == "MESH"
               for point in part.bound_box)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=STAGES / "household-essentials/house.blend")
    parser.add_argument("--output", type=Path, default=STAGES / "lived-in/house.blend")
    parser.add_argument("--renders", type=Path, default=RENDERS)
    parser.add_argument("--views", nargs="+", choices=VIEWS, default=list(VIEWS))
    parser.add_argument("--build-only", action="store_true")
    candidates = parser.add_mutually_exclusive_group()
    candidates.add_argument("--cushion-candidate", type=Path, help="在正式库以外输出亚麻靠垫候选")
    candidates.add_argument("--slipper-candidate", type=Path, help="在正式库以外输出毛毡室内鞋候选")
    candidates.add_argument("--book-candidate", type=Path, help="在正式库以外输出布封精装画册候选")
    candidates.add_argument("--clock-candidate", type=Path, help="在正式库以外输出主卧床头钟候选")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    candidate = next(((asset, build, output) for asset, build, output in
                      ((CUSHION, cushion, args.cushion_candidate), (SLIPPERS, slippers, args.slipper_candidate),
                       (BOOK, hardback, args.book_candidate), (CLOCK, alarm_clock, args.clock_candidate)) if output), None)
    if candidate:
        asset, build, output = candidate
        directory = output.resolve()
        if directory.name != asset or directory.is_relative_to(LIBRARY):
            parser.error(f"请在正式资产库之外指定 {asset} 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(asset, build(), (0, 0, 0)), directory)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error("输出工程需与输入工程分开")
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    place_new(SLIPPERS, slippers(), (7.62, 2.61, 0.0), radians(72))
    table = scene.objects["living-coffee-table"]
    scene.objects["A103"].location.y += 0.050
    place_new(BOOK, hardback(), (2.145, 6.505, top_z(table)), radians(-20))
    sofa = scene.objects["living-sofa"]
    place_new(CUSHION, cushion(), sofa.matrix_world @ Vector((-0.64, -0.075, 0.449)), pi / 2 + radians(9))
    sofa_contact(scene.objects[CUSHION], settle=True)
    cabinet = scene.objects["A112"]
    place_new(CLOCK, alarm_clock(), (cabinet.location.x + 0.05, cabinet.location.y + 0.04, top_z(cabinet)), radians(105))
    for name, view in VIEWS.items():
        scene_camera(scene, name, *view)
    scene.camera = scene.objects["living-book-and-cushion"]
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    if args.build_only:
        return
    args.renders.mkdir(parents=True, exist_ok=True)
    for name in args.views:
        scene.camera = scene.objects[name]
        scene.render.filepath = str(args.renders.resolve() / f"{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
