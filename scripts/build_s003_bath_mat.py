"""以真实棉圈、折边织带和哑光防滑薄底制作 A193。"""

from math import cos, pi, radians, sin, tau

from mathutils import Vector
import numpy as np

from build_s003_dining import rounded_rectangle
from build_s003_entry_mat import loop_mesh, yarn_normal
from build_s003_lived_in import ring_surface
from build_s003_living import room_material, textile


MAT = "A193"
WIDTH, DEPTH = .610, .428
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


def bath_yarns():
    image = yarn_normal("A193_棉圈细纱捻向_NormalGL", intensity=4.8)
    palette = ((.157, .237, .185), (.172, .254, .200))
    materials = []
    for i, color in enumerate(palette, 1):
        mat = room_material(f"浴垫_烟青毛圈棉_{i}", color, .84)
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


def cotton_section(yaw, width, crown, lean):
    rows, radial = 13, 8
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
    return loop_mesh(PILE, variants, bath_layout(len(variants)), bath_yarns())


def edge_sections(name, profile, material, *, fabric=False):
    rings = [list(rounded_rectangle(WIDTH - 2*inset, DEPTH - 2*inset, z, radius, 18))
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
