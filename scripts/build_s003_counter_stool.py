"""白橡压弯座背与焊接钢管高脚椅。"""

from itertools import pairwise
from math import copysign, cos, sin, tau

from mathutils import Vector

from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import rod
from build_s003_lived_in import ring_surface
from build_s003_living import cylinder, room_material


SEAT = "高脚椅_浅碟压弯白橡座面"
BACK = "高脚椅_双向弧形白橡靠板"
PLY_THICKNESS = .010
ROUNDOVER = .0011


def pressed_shell(name, surface, outline, materials, uv_offset):
    count = 80
    boundary = [Vector(outline(tau * index / count)) for index in range(count)]

    def frame(point):
        u, v = point
        origin = Vector(surface(u, v))
        du = Vector(surface(u + .0001, v)) - Vector(surface(u - .0001, v))
        dv = Vector(surface(u, v + .0001)) - Vector(surface(u, v - .0001))
        return origin, du.cross(dv).normalized()

    # 厚度沿压弯面法线转移。外缘圆角内保留连续的交错胶合层。
    outside = []
    for index, point in enumerate(boundary):
        origin, normal = frame(point)
        left = Vector(surface(*boundary[index - 1]))
        right = Vector(surface(*boundary[(index + 1) % count]))
        outside.append((origin, normal, (right - left).cross(normal).normalized()))

    rings, uv_rings = [], []
    half = PLY_THICKNESS / 2

    def skin(scale, side):
        row = [point * scale for point in boundary]
        rings.append([origin + side * half * normal for origin, normal in map(frame, row)])
        uv_rings.append(row)

    steps = (.055, .15, .28, .43, .57, .70, .81, .89, .95)
    for scale in steps:
        skin(scale, -1)
    first_edge_row = len(rings) - 1
    edge_heights = {}
    for height, inset in (
        (-half, ROUNDOVER), (-.00467, .00032), (-.0039, 0), (-.0025, 0),
        (-.0012, 0), (0, 0), (.0012, 0), (.0025, 0), (.0039, 0),
        (.00467, .00032), (half, ROUNDOVER),
    ):
        edge_heights[len(rings)] = height
        rings.append([origin + height * normal - inset * lateral
                      for origin, normal, lateral in outside])
        uv_rings.append(boundary)
    for scale in reversed(steps):
        skin(scale, 1)

    obj = ring_surface(name, rings, materials, caps=(True, True))
    uv = obj.data.uv_layers.active
    uv.name = "WoodUV"
    edge_materials = (0, 0, 1, 2, 1, 2, 1, 2, 1, 0, 0, 0)
    perimeter = [0.]
    for left, right in pairwise([*outside, outside[0]]):
        perimeter.append(perimeter[-1] + (right[0] - left[0]).length)
    for face in obj.data.polygons:
        edge = face.index // count - first_edge_row
        if len(face.vertices) == 4 and 0 <= edge < len(edge_materials):
            face.material_index = edge_materials[edge]
        face.use_smooth = True
        for loop_index in face.loop_indices:
            row, column = divmod(obj.data.loops[loop_index].vertex_index, count)
            if face.use_smooth and 1 <= edge < len(edge_materials) - 1:
                if column == 0 and face.index % count == count - 1:
                    column = count
                height = edge_heights[row]
                uv.data[loop_index].uv = (uv_offset + height / .49, perimeter[column] / .72)
            else:
                u, v = uv_rings[row][column]
                uv.data[loop_index].uv = (uv_offset + v / .49, .24 + u / .72)
    return obj


def superellipse(angle, width, depth, exponent):
    x, v = cos(angle), sin(angle)
    return width * copysign(abs(x) ** exponent, x), depth * copysign(abs(v) ** exponent, v)


def seat_surface(x, y):
    support = .011 * (x / .195) ** 2
    rear = .010 * max(0, -y / .171) ** 2
    front = .018 * max(0, (y - .083) / .097) ** 2
    return x, y, .622 + support + rear - front


def seat_outline(angle):
    x, y = superellipse(angle, .193, .178, .63)
    return x * (.973 + .045 * y / .178), y


def back_surface(x, down):
    wrap = .028 * (x / .181) ** 2
    return x, -.175 - wrap + .212 * down + .003 * (down / .064) ** 2, .823 - down


def back_outline(angle):
    x, down = superellipse(angle, .176, .062, .57)
    return x * (1 - .075 * down / .062), down + .008 * (x / .176) ** 2


def leg_center(side, front, z):
    if front:
        t = (z - .012) / .605
        return Vector((side * (.197 - .043 * t - .013 * t**5), .207 - .079 * t, z))
    # 后腿在座下缓转，钢管连续延伸为靠背支柱。
    t = (z - .012) / .840
    x = side * (.197 - .054 * t)
    sweep = min(1, max(0, (z - .59) / .17))
    blend = sweep**2 * (3 - 2 * sweep)
    front_y = -.215 + .160 * t - .150 * t**4
    back_y = back_surface(x, .823 - z)[1] - .019
    y = front_y + (back_y - front_y) * blend
    return Vector((x, y, z))


def counter_stool(materials):
    oak, _, rubber, _ = materials
    powder = room_material("高脚椅_丝光鼠尾草粉末涂层", (.094, .121, .106), .49)
    core = room_material("高脚椅_浅桦胶合层", (.432, .304, .177), .53)
    cross_ply = room_material("高脚椅_桦木横纹胶合层", (.365, .244, .131), .57)
    shells = (oak, core, cross_ply)
    parts = [pressed_shell(SEAT, seat_surface, seat_outline, shells, .42),
             pressed_shell(BACK, back_surface, back_outline, shells, .12)]
    for side in (-1, 1):
        for front in (False, True):
            foot = leg_center(side, front, .012)
            end_z = .615 if front else .856
            centers = [leg_center(side, front, .008 + (end_z - .008) * step / 32)
                       for step in range(33)]
            label = "前腿" if front else "连续后腿与靠背立杆"
            parts.append(tube("高脚椅_焊接钢管_" + label, centers, .012, powder, sides=24))
            parts.append(cylinder("高脚椅_静音底脚", (foot.x, foot.y, .0065),
                                  .0136, .013, rubber, vertices=32))
        parts.append(rod("高脚椅_两侧承重横撑", leg_center(side, False, .272),
                         leg_center(side, True, .272), .008, powder))
        for z in (.812, .848):
            post = leg_center(side, False, z)
            x = side * .145
            _, back_y, _ = back_surface(x, .823 - z)
            # 靠板用背装承座固定，正面保留完整木皮。
            parts.append(rod("高脚椅_靠板背装承座", post, (x, back_y - .002, z),
                             .008, powder))
    for front, z in ((True, .243), (False, .272)):
        name = "高脚椅_前脚踏" if front else "高脚椅_后横撑"
        parts.append(rod(name, leg_center(-1, front, z), leg_center(1, front, z),
                         .010 if front else .008, powder))
    for front, y in ((False, -.122), (True, .122)):
        start = leg_center(-1, front, .590)
        end = leg_center(1, front, .590)
        parts.append(rod("高脚椅_座下焊接横梁", start, end, .009, powder))
        for side in (-1, 1):
            x = side * .130
            _, _, surface_z = seat_surface(x, y)
            mount_bottom = Vector((x, start.y, .594))
            mount_top = Vector((x, y, surface_z - .004))
            parts.append(rod("高脚椅_座壳承座", mount_bottom, mount_top, .012, powder))
    return parts
