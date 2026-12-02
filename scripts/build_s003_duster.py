"""制作密植雪尼尔除尘掸，保留可脱卸织套和家政台上的受压形态。"""

from math import cos, pi, sin, tau

from mathutils import Vector

from build_a019_study import rounded_box
from build_s003_entry_mat import yarn_normal
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_linen import smoothstep
from build_s003_kitchen_props import rod
from build_s003_lived_in import ring_surface
from build_s003_living import mesh_object, room_material, textile


DUSTER = "A218"
SLEEVE = "除尘掸_可脱卸针织套"
PILE = "除尘掸_倾伏雪尼尔簇"
HANDLE = "除尘掸_雾绿弹性握柄"
COLLAR = "除尘掸_双折织套束口"
BASE = .0016
START, END = -.046, .155
TURNS, BANDS = 27, 54


def sleeve_point(t, angle):
    # 两端收口是织套包住芯板的效果，靠手柄处保留可拆的束口。
    breadth = (.61 + .39*smoothstep(t / .19)) * (1 - .84*smoothstep((t - .82) / .18))
    center_z = .0296 + .0018*sin(pi*t)
    return Vector((.0201*breadth*cos(angle), START + (END - START)*t,
                   center_z - .0125*breadth*sin(angle)))


def yarn_materials():
    image = yarn_normal("A218_雪尼尔短纤纱_NormalGL", intensity=1.45)
    colors = ((.257, .346, .388), (.273, .365, .411), (.295, .385, .425),
              (.316, .403, .444))
    result = []
    for i, color in enumerate(colors, 1):
        mat = room_material(f"除尘掸_雾蓝灰雪尼尔染纱{i}", color, .88)
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes["Principled BSDF"]
        shader.inputs["Sheen Weight"].default_value = .20
        shader.inputs["Sheen Tint"].default_value = (*(1.16*c for c in color), 1.)
        shader.inputs["Specular IOR Level"].default_value = .18
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = image
        normal = nodes.new("ShaderNodeNormalMap")
        normal.inputs["Strength"].default_value = .52
        links.new(tex.outputs["Color"], normal.inputs["Color"])
        links.new(normal.outputs["Normal"], shader.inputs["Normal"])
        result.append(mat)
    return result


def tuft_paths(t, angle, lane):
    root = sleeve_point(t, angle)
    normal = Vector((cos(angle), .41*smoothstep((t - .80) / .20), -1.25*sin(angle))).normalized()
    tangent = Vector((-sin(angle), 0., -cos(angle)))
    train = (-1, .38, 1, -.45)[lane]
    length = (.0154 + .0038*sin(pi*t)) * (1 - .15*smoothstep((t - .89) / .11))
    length *= (1.03, .91, 1.10, .96)[lane]
    axial = Vector((0., .0039 + .0031*train, 0.))
    # 接触面的绒束向侧面让开，侧面与上层保持蓬松的圆头与朝向变化。
    contact = max(0., (-normal.z - .40) / .60)
    squeeze = min(root.z - BASE - .0017, length) if contact else length
    length += contact * (squeeze - length)
    side = (1 if cos(angle) >= 0 else -1) * .0072 * contact
    centers = []
    for step in (0., .23, .49, .74, .88, .96, 1.):
        point = (root + normal*(step*length - .0011) +
                 (tangent*(.003*train) + axial + Vector((side, 0., -.0029 - .00075*contact)))*step**2)
        point.z = max(point.z, BASE + .0011)
        centers.append(point)
    return centers


def yarn_mesh():
    materials = yarn_materials()
    vertices, faces, ids, coords = [], [], [], []

    def add_yarn(centers, profile, group, columns):
        offset = len(vertices)
        for row, (center, radius) in enumerate(zip(centers, profile, strict=True)):
            axis = (centers[min(row + 1, len(centers) - 1)] - centers[max(row - 1, 0)]).normalized()
            cross = axis.cross(Vector((0., 1., 0.))).normalized()
            other = axis.cross(cross)
            for col in range(columns):
                angle = col * tau / columns
                width = radius * (1 + .075*cos(3*angle + .45*row))
                point = center + width*(cos(angle)*cross + sin(angle)*other)
                point.z += max(0., BASE + .00004 + radius*1.075 - center.z)
                vertices.append(point)
            if row == len(centers) - 1:
                break
            for col in range(columns):
                k = (col + 1) % columns
                ids.append(group)
                first = offset + row * columns
                faces.append((first + col, first + k, first + columns + k, first + columns + col))
                phase, next_phase = col / columns, (col + 1) / columns
                length, next_length = row / 3, (row + 1) / 3
                coords.extend(((length, phase), (length, next_phase),
                               (next_length, next_phase), (next_length, phase)))
        # 两端闭合，根部在衬布内，末梢以短圆冠收住。
        for row, order in ((0, reversed(range(columns))), (len(centers) - 1, range(columns))):
            cap = tuple(order)
            first = offset + row * columns
            faces.append(tuple(first + col for col in cap))
            ids.append(group)
            coords.extend((.5 + .12*cos(col*tau/columns), .5 + .12*sin(col*tau/columns)) for col in cap)

    for row in range(BANDS):
        t = (row + .53) / BANDS
        count = round(TURNS * (.64 + .36*sin(pi*t)**.75))
        for column in range(count):
            angle = tau * (column + .5*(row % 2)) / count
            angle += .052*sin(.71*row + 1.38*column)
            lane = (5*row + 3*column + (row + column)//4) % len(materials)
            route = tuft_paths(t, angle, lane)
            profile = (.00082, .00139, .00165, .00161, .00149, .00115, .00048)
            add_yarn(route, profile, lane, 9)
            # 短绒围绕股线错开，末梢顺着纱束轻倒，近看能读出纤维。
            for segment in range(2, 6):
                axis = (route[segment] - route[segment-1]).normalized()
                side = axis.cross(Vector((0., 1., 0.))).normalized()
                across = axis.cross(side)
                for filament in range(4):
                    swirl = 1.46*filament + 1.84*segment + .77*lane
                    direction = cos(swirl)*side + sin(swirl)*across
                    section = .19 + .24*filament
                    core = route[segment-1].lerp(route[segment], section)
                    radius = profile[segment-1]*(1 - section) + profile[segment]*section
                    base = core + .91*radius*direction
                    length = .00061 + .00034*(.5 + .5*sin(5.7*swirl))
                    tip = base + length*direction + .00032*axis
                    add_yarn((base, base.lerp(tip, .54) - .00009*axis, tip),
                             (.000049, .000037, .000016), lane, 4)
    obj = mesh_object(PILE, vertices, faces, materials)
    uv = obj.data.uv_layers.new(name="雪尼尔经向微纤维")
    for face, slot in zip(obj.data.polygons, ids, strict=True):
        face.material_index = slot
        face.use_smooth = len(face.vertices) == 4
    uv.data.foreach_set("uv", [value for point in coords for value in point])
    return obj


def microfiber_duster():
    handle = room_material("除尘掸_雾灰绿软触面", (.077, .166, .153), .66)
    stem = room_material("除尘掸_深雾绿骨架", (.068, .118, .113), .47)
    fabric = textile("除尘掸_蓝灰针织底布", (.194, .267, .307))
    trim = textile("除尘掸_束口松紧织带", (.143, .201, .229))
    grip = rounded_box(HANDLE, (0., -.151, BASE + .0125), (.026, .146, .025), .011, handle)
    rod_head = rod("除尘掸_内芯连接杆", (0., -.086, .019), (0., -.040, .029), .0059, stem)
    strap = tube("除尘掸_尾端弹性挂环",
                [(0., -.218, .013), (-.007, -.228, .012), (-.008, -.234, .012), (-.005, -.238, .012),
                 (0., -.240, .012), (.005, -.238, .012), (.008, -.234, .012),
                 (.007, -.228, .012), (0., -.218, .013)], .0018, stem, 14)
    loops = [tau*j/40 for j in range(40)]
    sleeve = ring_surface(SLEEVE, [[sleeve_point(i/48, angle) for angle in loops] for i in range(49)],
                          [fabric], caps=(True, True))
    cuff = [sleeve_point(.006, angle) for angle in loops]
    collar = tube(COLLAR, [*cuff, cuff[0]], .00155, trim, 10)
    return [grip, rod_head, strap, sleeve, collar, yarn_mesh()]
