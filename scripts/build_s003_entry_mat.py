"""加工薄型包沿入户垫及贯入背衬的短环绒。"""

from math import cos, pi, radians, sin, tau

import bpy
import numpy as np

from build_s003_dining import rounded_rectangle
from build_s003_lived_in import ring_surface
from build_s003_living import mesh_object, room_material


MAT = "A153"
WIDTH, DEPTH = .740, .450
RUBBER = "入户垫_模压防滑底与薄斜边"
PRIMARY = "入户垫_簇绒承托背衬"
LOOPS = "入户垫_连续穿背衬环绒"
PILE_X, PILE_Y = .351, .206
BACKING_HEIGHT = .00425


def rim(name, profile, material):
    rings = [list(rounded_rectangle(WIDTH - 2 * inset, DEPTH - 2 * inset, z, radius, 12))
             for inset, z, radius in profile]
    return ring_surface(name, rings, [material], caps=(True, True))


def loop_section(skew, crown, lean):
    # 针床交错排针，铺绒轮将相邻绒圈向两侧压低。
    arch = ((-1.60, 3.50, 0), (-1.64, 4.57, 0), (-1.62, 6.18, pi / 7),
            (-1.03, 7.18, pi / 3), (0, 7.60, pi / 2),
            (1.03, 7.18, 2 * pi / 3), (1.62, 6.18, 6 * pi / 7),
            (1.64, 4.57, pi), (1.60, 3.50, pi))
    radial = 6
    positions, unwrap = [], []
    for row, (x, z, tangent) in enumerate(arch):
        for col in range(radial):
            angle = tau * col / radial
            gauge = (.87 + .07 * cos(3 * angle + row * .51)) * cos(angle)
            cross = (.99 + .07 * cos(3 * angle + row * .51)) * sin(angle)
            offset = x - gauge * cos(tangent)
            raised = max(0, (z - 4) / 3.6)
            positions.append(((offset * cos(skew) - cross * sin(skew)) * .001,
                              (offset * sin(skew) + cross * cos(skew) + lean * raised) * .001,
                              (z + crown * raised + gauge * sin(tangent)) * .001))
            unwrap.append((row, col))
    sides = []
    for row in range(len(arch) - 1):
        for col in range(radial):
            a, b = row * radial + col, row * radial + (col + 1) % radial
            sides.append((a, a + radial, b + radial, b))
    sides.append(tuple(range(radial)))
    sides.append(tuple(reversed(range(len(positions) - radial, len(positions)))))
    return np.asarray(positions), unwrap, tuple(sides), radial, len(arch)


def loop_mesh(name, variants, layout, materials):
    _, unwrap, topology, radial, stations = variants[0]
    vertices, faces, colorways = [], [], []
    for x, y, variant, yarn in layout:
        offsets = variants[variant][0]
        start = len(vertices)
        vertices.extend((offsets + (x, y, 0)).tolist())
        faces.extend(tuple(start + k for k in face) for face in topology)
        colorways.append(yarn)
    pile = mesh_object(name, vertices, faces, materials)
    polygon_palette = np.repeat(np.asarray(colorways, dtype=np.int32), len(topology))
    pile.data.polygons.foreach_set("material_index", polygon_palette)
    smoothed = np.ones(len(topology), dtype=np.bool_)
    smoothed[-2:] = False
    pile.data.polygons.foreach_set("use_smooth", np.tile(smoothed, len(colorways)))
    # 一簇单独展开，不用投影贴图抹平绒圈的竖直截面。
    uv = pile.data.uv_layers.new(name="绒圈柱面UV")
    texture = []
    for polygon, face in enumerate(topology):
        crossing = polygon < len(topology) - 2 and polygon % radial == radial - 1
        for vertex in face:
            row, col = unwrap[vertex]
            if crossing and col == 0:
                col = radial
            if polygon >= len(topology) - 2:
                texture.extend((.5 + .12 * cos(tau * col / radial), .5 + .12 * sin(tau * col / radial)))
            else:
                texture.extend((row / (stations - 1), col / radial))
    uv.data.foreach_set("uv", np.tile(np.asarray(texture, dtype=np.float32), len(colorways)))
    print(f"{name}：{len(colorways)} 簇独立成环。", flush=True)
    return pile


def doormat_layout(variant_count):
    pitch_x, pitch_y = .00525, .00378
    rows = int(PILE_Y / pitch_y) * 2 + 1
    columns = int(PILE_X / pitch_x) * 2 + 1
    for row in range(rows):
        y = (row - rows // 2) * pitch_y
        for col in range(columns):
            x = (col - columns // 2 + .25 * (-1) ** row) * pitch_x
            if (max(0, abs(x) - PILE_X + .010) ** 2 + max(0, abs(y) - PILE_Y + .010) ** 2) > .010 ** 2:
                continue
            edge_stripe = .277 < abs(x) < .299 or .314 < abs(x) < .322
            yarn = 2 + (row + col * 3) % 2 if edge_stripe else (row + 2 * col) % 3 == 1
            yield x, y, (row + 3 * col) % variant_count, yarn


def tuft_field(materials):
    variants = [loop_section(radians(angle), height, lean)
                for angle, height, lean in ((-19, -.29, -.52), (13, .12, .72), (4, .30, -.38), (26, -.10, .14))]
    return loop_mesh(LOOPS, variants, doormat_layout(len(variants)), materials)


def yarn_normal(name="A153_三股纱捻向_NormalGL", intensity=1.):
    size = 2048
    axis = np.arange(size, dtype=np.float32) * (tau / size)
    u, v = axis[np.newaxis, :], axis[:, np.newaxis]
    bundle = np.sin(3 * v - 4 * u)
    filaments = np.sin(24 * v - 31 * u) + .54 * np.sin(35 * v - 48 * u)
    height = bundle + .13 * filaments
    dy, dx = np.gradient(height)
    pixels = np.ones((size, size, 4), dtype=np.float32)
    normals = np.stack((-dx * (10 * intensity), -dy * (14 * intensity), np.ones_like(dx)), axis=-1)
    normals /= np.linalg.norm(normals, axis=-1, keepdims=True)
    pixels[:, :, :3] = .5 + .5 * normals
    image = bpy.data.images.new(name, width=size, height=size, alpha=False)
    image.colorspace_settings.name = "Non-Color"
    image.pixels.foreach_set(pixels.ravel())
    image.pack()
    return image


def doormat():
    rubber = room_material("入户垫_深褐哑光弹性体", (.037, .031, .024), .79)
    primary = room_material("入户垫_棕麻色背衬", (.087, .063, .042), .92)
    colors = ((.196, .133, .077), (.227, .163, .105), (.101, .086, .067), (.126, .107, .082))
    image = yarn_normal()
    yarns = []
    for index, color in enumerate(colors, 1):
        yarn = room_material(f"入户垫_原液染色纱_{index}", color, .82)
        nodes, links = yarn.node_tree.nodes, yarn.node_tree.links
        shader = nodes["Principled BSDF"]
        shader.inputs["Specular IOR Level"].default_value = .28
        texture = nodes.new("ShaderNodeTexImage")
        texture.image = image
        normal = nodes.new("ShaderNodeNormalMap")
        normal.inputs["Strength"].default_value = .63
        links.new(texture.outputs["Color"], normal.inputs["Color"])
        links.new(normal.outputs["Normal"], shader.inputs["Normal"])
        yarns.append(yarn)
    edge = rim(RUBBER, ((.0012, 0, .014), (0, .0008, .014), (0, .0016, .014),
                       (.0012, .0023, .013), (.0090, .00355, .011), (.0110, .00355, .010),
                       (.0145, .00260, .010)), rubber)
    backing = rim(PRIMARY, ((.0155, .00260, .010), (.0147, .00278, .010),
                           (.0147, BACKING_HEIGHT, .010)), primary)
    return [edge, backing, tuft_field(yarns)]
