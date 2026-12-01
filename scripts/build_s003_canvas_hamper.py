"""家政间帆布篓：承托底、悬垂篓壁、翻口和松垂的棉织带。"""

from bisect import bisect_right
from math import copysign, cos, exp, pi, sin, tau
from pathlib import Path
from tempfile import TemporaryDirectory

from mathutils import Vector

from build_s003_kitchen_linen import fabric_lockstitch, smoothstep
from build_s003_lived_in import ring_surface
from build_s003_living import room_material
from texture_s003_plain_weave import TILE, plain_weave_materials


HAMPER = "A160"
BODY = "衣物篓_帆布篓身与连续棉衬"
HANDLE = "衣物篓_垂落棉织带"
HEIGHT = .421
SIDES = 192
UP = Vector((0, 0, 1))


def signed_power(value, exponent):
    return copysign(abs(value)**exponent, value)


def outline(angle, width, depth):
    return Vector((width * signed_power(cos(angle), .64), depth * signed_power(sin(angle), .64), 0))


def wall(angle, z):
    fraction = min(1, z / HEIGHT)
    # 底板撑开下缘，篓口夹层撑开上缘，缺少承托的篓壁在两者之间松垂。
    foot = smoothstep(z / .034)
    base = outline(angle, .151 + .013 * foot + .021 * fraction,
                   .142 + .010 * foot + .021 * fraction)
    outward = Vector((cos(angle), sin(angle), 0))
    tension = sin(pi * fraction)
    panel = -.012 * sin(2 * angle + .32)**2 + .008 * cos(3 * angle - .53)
    for origin, lean, depth in ((1.15, .30, -.011), (2.05, -.29, -.008),
                               (3.93, .32, -.010), (5.16, -.15, -.006)):
        direction = angle - origin - lean * (1 - fraction)
        groove = exp(-((direction + pi) % tau - pi)**2 / (.085 + .17 * (1 - fraction))**2)
        panel += depth * groove
    # 承托底约束帆布下缘，离开底边后，受压的余量转为相邻的窄褶与鼓起。
    for origin, lean, depth in ((4.06, .55, .012), (5.25, -.44, .017), (.61, .31, .009)):
        offset = (angle - origin - lean * fraction + pi) % tau - pi
        compression = exp(-((fraction - .28) / .19)**2) * tension
        panel += depth * compression * (exp(-(offset / .22)**2) - 1.6 * exp(-((offset - .15) / .12)**2))
    rim_sag = (.005 + .006 * sin(angle)**4 + .003 * sin(angle + .4)) * smoothstep((fraction - .76) / .24)
    return base + outward * (tension * panel) + UP * (z - rim_sag)


def guide():
    # 以周长展开平织布，圆角处的纱距与正面一致。
    samples = [tau * i / (4 * SIDES) for i in range(4 * SIDES + 1)]
    points = [outline(angle, .185, .173) for angle in samples]
    arc = [0.0]
    for a, b in zip(points, points[1:]):
        arc.append(arc[-1] + (b - a).length)

    def angle_at(distance):
        distance %= arc[-1]
        i = bisect_right(arc, distance) - 1
        weight = (distance - arc[i]) / (arc[i + 1] - arc[i])
        return samples[i] + weight * (samples[i + 1] - samples[i])

    return arc[-1], angle_at


def cloth_wall(materials, circumference, angle_at):
    # 翻边在篓口处包住夹层，棉衬在内侧延续到整片承重底。
    profile = [(0, 0, 0), (.003, .002, 0), (.011, .001, 0),
               *[(.021 + .0121 * i, 0, 0) for i in range(30)],
               (.379, 0, 0), (.385, .0018, 2), (.391, .0020, 2),
               (.414, .0020, 2), (.418, .0009, 2), (.421, -.0015, 2),
               (.420, -.0044, 2), (.416, -.0069, 2), (.389, -.0064, 2),
               (.385, -.0056, 1), *[(.375 - .0120 * i, -.0044, 1) for i in range(30)],
               (.018, -.0051, 1), (.015, -.009, 1)]
    angles = [angle_at(circumference * i / SIDES) for i in range(SIDES)]
    rings = [[wall(angle, z) + offset * Vector((cos(angle), sin(angle), 0)) for angle in angles]
             for z, offset, _ in profile]
    body = ring_surface(BODY, rings, materials, (True, True))
    uv = body.data.uv_layers.active
    for face in body.data.polygons:
        if len(face.vertices) != 4:
            face.material_index = int(face.index == len(body.data.polygons) - 1)
        else:
            face.material_index = profile[face.index // SIDES + 1][2]
        for loop in face.loop_indices:
            index = body.data.loops[loop].vertex_index
            row, col = divmod(index, SIDES)
            if len(face.vertices) == 4:
                if face.index % SIDES == SIDES - 1 and col == 0:
                    col = SIDES
                uv.data[loop].uv = (circumference * col / (SIDES * TILE), profile[row][0] / TILE)
            else:
                x, y, _ = rings[row][col]
                uv.data[loop].uv = (x / TILE, y / TILE)
    return body


def webbing(side, band, thread):
    center = pi / 2 if side > 0 else 3 * pi / 2
    left = wall(center + side * .23, .359)
    right = wall(center - side * .22, .355)
    return woven_handle(HANDLE, "衣物篓_织带两端的横向回针", left, right, side, band, thread,
                        reach=.041, sag=.063)


def woven_handle(name, seam, left, right, side, band, thread, *, reach, sag):
    samples = 65
    centers = []
    for i in range(samples):
        t = i / (samples - 1)
        s = sin(pi * t)
        # 提带两端落在缝接片上，中段因自重垂下并弯离篓壁。
        point = left.lerp(right, (1 - cos(pi * t)) / 2)
        point += Vector((0, side * (.0010 + reach * s**2), -sag * s))
        centers.append(point)
    rings = []
    frames = []
    sides = 16
    for i, point in enumerate(centers):
        t = i / (samples - 1)
        tangent = (centers[min(i + 1, samples - 1)] - centers[max(i - 1, 0)]).normalized()
        across = tangent.cross(Vector((0, side, 0))).normalized()
        outward = tangent.cross(across).normalized()
        angle = .36 * sin(pi * t) * sin(tau * t)
        cross_section = across * cos(angle) + outward * sin(angle)
        normal = outward * cos(angle) - across * sin(angle)
        frames.append((cross_section, -normal, tangent))
        rings.append([point + .0115 * signed_power(cos(phi), .58) * cross_section
                      + .00115 * signed_power(sin(phi), .58) * normal
                      for phi in (tau * j / sides for j in range(sides))])
    grip = ring_surface(name, rings, [band], (True, True))
    arclength = [0.0]
    for a, b in zip(centers, centers[1:]):
        arclength.append(arclength[-1] + (b - a).length)
    uv = grip.data.uv_layers.active
    for face in grip.data.polygons:
        if len(face.vertices) != 4:
            continue
        for loop in face.loop_indices:
            u, _ = uv.data[loop].uv
            row = grip.data.loops[loop].vertex_index // sides
            uv.data[loop].uv = (u * .049 / TILE, arclength[row] / TILE)
    def stitched_end(x, distance):
        row = bisect_right(arclength, distance) - 1
        t = (distance - arclength[row]) / (arclength[row + 1] - arclength[row])
        cross, normal, tangent = (a.lerp(b, t).normalized() for a, b in zip(frames[row], frames[row + 1]))
        point = centers[row].lerp(centers[row + 1], t) + x * cross + .00115 * normal
        return point, distance, normal, cross, tangent

    length = arclength[-1]
    stitch = fabric_lockstitch(seam, thread, stitched_end,
                               [("x", offset, -.0086, .0086)
                                for offset in (.003, .009, length - .009, length - .003)], .0027)
    return grip, stitch


def hamper():
    with TemporaryDirectory(prefix="house-canvas-weave-") as directory:
        canvas, lining, band = plain_weave_materials(Path(directory), HAMPER, "衣物篓", (
            ("天然棉帆布", (.515, .438, .337), (.571, .495, .390)),
            ("浅米棉衬", (.613, .542, .431), (.669, .600, .493)),
            ("灰褐织带", (.301, .264, .211), (.344, .301, .245)),
        ))
    thread = room_material("衣物篓_暖灰棉缝线", (.345, .297, .224), .82)
    circumference, angle_at = guide()
    body = cloth_wall([canvas, lining, band], circumference, angle_at)

    def stitch_surface(distance, z):
        angle = angle_at(distance)
        normal = Vector((cos(angle), sin(angle), 0))
        tangent = (wall(angle_at(distance + .001), z) - wall(angle_at(distance - .001), z)).normalized()
        point = wall(angle, z) + (.0020 if z > .38 else 0) * normal
        return point, z, normal, tangent, UP

    seams = fabric_lockstitch("衣物篓_翻口及底边的平车缝", thread, stitch_surface,
                              [("x", z, 0, circumference) for z in (.023, .390, .412)], .0034)
    return [body, seams, *webbing(1, band, thread), *webbing(-1, band, thread)]
