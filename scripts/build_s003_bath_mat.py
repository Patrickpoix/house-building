"""以真实棉圈、折边织带和防滑薄底制作两款浴垫。"""

from bisect import bisect_right
from math import cos, pi, radians, sin, tau

from mathutils import Vector
import numpy as np

from build_s003_dining import rounded_rectangle
from build_s003_entry_mat import loop_mesh, yarn_normal
from build_s003_kitchen_linen import fabric_lockstitch
from build_s003_lived_in import ring_surface
from build_s003_living import room_material, textile


MAT = "A193"
RIBBED_MAT = "A312"
WIDTH, DEPTH = .610, .428
RIBBED_WIDTH, RIBBED_DEPTH = .680, .435
PILE = "浴垫_贯入棉底的毛圈"
GROUND = "浴垫_锁边棉织底"
BACKING = "浴垫_弹性止滑背衬"
GROUND_TOP = .0054


def bath_layout(variants):
    pitch_x, pitch_y = .00420, .00293
    half_x, half_y = WIDTH / 2 - .019, DEPTH / 2 - .019
    radius = .016
    nx, ny = int(half_x / pitch_x), int(half_y / pitch_y)
    for row in range(-ny, ny + 1):
        y = row * pitch_y
        for col in range(-nx, nx + 1):
            x = (col + .23 * (-1) ** row) * pitch_x + .00037 * sin(col * 1.73 - row * 1.15)
            corner_x = max(0., abs(x) - half_x + radius)
            corner_y = max(0., abs(y) - half_y + radius)
            if corner_x**2 + corner_y**2 <= radius**2:
                # 两套送纱张力在不同针排交错，颜色差保留在棉束范围内。
                variant = (row * 5 + col * 3 + (row // 7) * 2 + col // 9) % variants
                yield x, y, variant, int((2 * row + 3 * col + col // 5) % 7 < 2)


def bath_yarns(asset, finish, palette):
    image = yarn_normal(f"{asset}_棉圈细纱捻向_NormalGL", intensity=4.8)
    materials = []
    for i, color in enumerate(palette, 1):
        mat = room_material(f"浴垫_{finish}毛圈棉_{i}", color, .84)
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes["Principled BSDF"]
        shader.inputs["Sheen Weight"].default_value = .23
        shader.inputs["Sheen Tint"].default_value = (*color, 1.)
        shader.inputs["Specular IOR Level"].default_value = .18
        texture = nodes.new("ShaderNodeTexImage")
        texture.image = image
        normal = nodes.new("ShaderNodeNormalMap")
        normal.inputs["Strength"].default_value = .58
        links.new(texture.outputs["Color"], normal.inputs["Color"])
        links.new(normal.outputs["Normal"], shader.inputs["Normal"])
        materials.append(mat)
    return materials


def cotton_section(yaw, width, crown, lean, *, rows=13, radial=8):
    axis, side = Vector((cos(yaw), sin(yaw), 0.)), Vector((-sin(yaw), cos(yaw), 0.))
    centers = []
    for row in range(rows):
        t = pi * row / (rows - 1) - pi / 2
        arch = cos(t)**.79
        center = width * sin(t) * axis + lean * arch * side
        center.z = .00360 + crown * arch
        centers.append(center)
    vertices, coords, faces = [], [], []
    for row, center in enumerate(centers):
        tangent = (centers[min(rows - 1, row + 1)] - centers[max(0, row - 1)]).normalized()
        cross = (side - side.dot(tangent)*tangent).normalized()
        normal = tangent.cross(cross)
        for col in range(radial):
            angle = tau * col / radial
            yarn = .00070 + .00007 * cos(3*angle + row*.59)
            vertices.append(center + yarn * (cos(angle)*cross + .96*sin(angle)*normal))
            coords.append((row, col))
            if row < rows - 1:
                a, b = row * radial + col, row * radial + (col + 1) % radial
                faces.append((a, b, b + radial, a + radial))
    faces.extend((tuple(reversed(range(radial))), tuple(range((rows - 1)*radial, rows*radial))))
    return np.asarray(vertices), coords, faces, radial, rows


def bath_loops():
    tensions = ((-31, 1.48, 5.80, -.62), (11, 1.59, 6.94, .84), (40, 1.35, 6.42, .55),
                (-7, 1.65, 6.68, -.25), (21, 1.48, 6.12, -.94), (-43, 1.26, 6.58, .78))
    variants = [cotton_section(radians(angle), width*.001, crown*.001, lean*.001)
                for angle, width, crown, lean in tensions]
    materials = bath_yarns(MAT, "烟青", ((.157, .237, .185), (.172, .254, .200)))
    return loop_mesh(PILE, variants, bath_layout(len(variants)), materials)


def edge_sections(name, profile, material, *, fabric=False, size=(WIDTH, DEPTH)):
    width, depth = size
    rings = [list(rounded_rectangle(width - 2*inset, depth - 2*inset, z, radius, 18))
             for inset, z, radius in profile]
    part = ring_surface(name, rings, [material], caps=(True, True))
    if fabric:
        uv = part.data.uv_layers.active
        for loop in part.data.loops:
            x, y, _ = part.data.vertices[loop.vertex_index].co
            uv.data[loop.index].uv = (x / .125, y / .125)
    return part


def cotton_mat():
    backing = room_material("浴垫_哑光止滑乳胶", (.103, .148, .115), .86)
    ground = textile("浴垫_烟青平织双道收边", (.195, .283, .229))
    bottom = edge_sections(BACKING, ((.010, 0., .023), (.007, .0007, .025), (.007, .0025, .025),
                                     (.010, .0031, .023)), backing)
    # 外圈双道织边仅微微隆起，锁边和中部棉织底保持连续。
    cloth = edge_sections(GROUND, ((.007, .0024, .025), (.002, .0027, .031), (0., .0043, .031),
                                   (.0007, .0054, .031), (.004, .0061, .030), (.006, .0059, .028),
                                   (.010, .0057, .025), (.012, .0061, .024), (.014, .0058, .021),
                                   (.018, GROUND_TOP, .018)), ground, fabric=True)
    return [bottom, cloth, bath_loops()]


def ribbed_layout(yarn_count, rib_rows):
    pitch_x, pitch_y = .00435, .00305
    half_x, half_y = RIBBED_WIDTH / 2 - .013, RIBBED_DEPTH / 2 - .015
    radius = .023
    nx, ny = int(half_x / pitch_x), int(half_y / pitch_y)
    for row in range(-ny, ny + 1):
        y = row * pitch_y
        # 从矮圈逐级抬高形成织脊，避免在毛圈下面额外叠加形体。
        rib_row = row % rib_rows
        for col in range(-nx, nx + 1):
            x = (col + .25 * (-1) ** row) * pitch_x
            corner_x = max(0., abs(x) - half_x + radius)
            corner_y = max(0., abs(y) - half_y + radius)
            if corner_x**2 + corner_y**2 <= radius**2:
                yarn = (col * 5 + row * 3 + col // 9) % yarn_count
                yield x, y, rib_row * yarn_count + yarn, int(rib_row in (0, 1, rib_rows - 1))


def ribbed_hem(inset, z, radius, thread):
    points = [Vector(point) for point in rounded_rectangle(
        RIBBED_WIDTH - 2 * inset, RIBBED_DEPTH - 2 * inset, z, radius, 18)]
    points.append(points[0])
    arc = [0.]
    for start, end in zip(points, points[1:]):
        arc.append(arc[-1] + (end - start).length)
    up = Vector((0, 0, 1))

    def seam_surface(_, distance):
        i = bisect_right(arc, distance) - 1
        length = arc[i + 1] - arc[i]
        point = points[i].lerp(points[i + 1], (distance - arc[i]) / length)
        tangent = (points[i + 1] - points[i]) / length
        return point, None, up, tangent.cross(up), tangent

    return fabric_lockstitch("浴垫_棉线压缝", thread, seam_surface, (("s", 0., 0., arc[-1]),), .0034)


def ribbed_mat():
    size = (RIBBED_WIDTH, RIBBED_DEPTH)
    backing = room_material("浴垫_浅岩灰止滑背衬", (.168, .140, .115), .88)
    ground = textile("浴垫_暖砂细折边棉织底", (.337, .275, .213))
    thread = room_material("浴垫_同色哑光棉线", (.290, .222, .161), .88)
    bottom = edge_sections(BACKING, ((.008, 0., .028), (.007, .00055, .029),
                                     (.007, .0024, .029), (.009, .003, .027)), backing, size=size)
    cloth = edge_sections(GROUND, ((.007, .0024, .030), (.002, .0027, .033),
                                   (0., .0040, .035), (.001, .0052, .034),
                                   (.004, .0058, .032), (.006, .0055, .030),
                                   (.009, .0059, .027), (.013, GROUND_TOP, .024)),
                          ground, fabric=True, size=size)
    yarns = ((-24, 1.61, -.32), (-6, 1.66, .26), (21, 1.59, .42), (36, 1.48, -.33))
    crowns = (.00360, .00425, .00670, .00730, .00690, .00460)
    variants = [cotton_section(radians(angle), width*.001, crown, lean*.001, rows=9, radial=6)
                for crown in crowns for angle, width, lean in yarns]
    materials = bath_yarns(RIBBED_MAT, "暖砂", ((.392, .321, .242), (.342, .273, .204)))
    layout = ribbed_layout(len(yarns), len(crowns))
    seams = [ribbed_hem(*section, thread) for section in ((.004, .0058, .032), (.009, .0059, .027))]
    return [bottom, cloth, loop_mesh(PILE, variants, layout, materials), *seams]
