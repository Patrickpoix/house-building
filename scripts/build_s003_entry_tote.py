"""玄关帆布袋的落座形态，沿用正式资产轴心。"""

import argparse
from bisect import bisect_right
from math import acos, asin, atan2, copysign, cos, exp, pi, sin, tau
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_kitchen_linen import cloth_shell, fabric_lockstitch, smoothstep
from build_s003_linen_cushion import cubic
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, own_collection, room_material, write_asset_package
from texture_s003_plain_weave import TILE, plain_weave_materials


TOTE = "A030"
BODY = "帆布袋_加固底和双折口"
POCKET = "帆布袋_开口贴袋"
HANDLE = "帆布袋_松垂织带"
BASE, HEIGHT = .003, .400
HALF_WIDTH, HALF_DEPTH, CORNER = .177, .058, .48
POCKET_HALF, POCKET_HEIGHT, POCKET_TOP = .093, .147, .252
HEM_ROWS = (.387, .396)
UP = Vector((0, 0, 1))


def wall(angle, z):
    c, s = cos(angle), sin(angle)
    x = HALF_WIDTH * copysign(abs(c)**CORNER, c)
    y = HALF_DEPTH * copysign(abs(s)**CORNER, s)
    ends = smoothstep((abs(x) - .062) / .110)
    upper = smoothstep((z - .216) / (HEIGHT - .216))
    # 折边能撑开角部，空袋中段则在两侧缝位之间自然闭合。
    y *= 1 - upper * (1 - ends) * (.53 if s < 0 else .39)
    z -= upper * (1 - ends) * (.027 + .018 * x if s < 0 else .014 - .036 * x)
    # 加固底上方的斜褶源自侧腹收拢，曲率在贴底和袋口处消失。
    lower = smoothstep((z - BASE) / .044) * (1 - smoothstep((z - .124) / .158))
    for origin, slope, depth in ((-.132, .36, .011), (.136, -.34, .008)):
        offset = (x - origin - slope * (z - .066)) / .027
        y += lower * s * depth * (exp(-offset**2) - .9 * exp(-((offset - .92) / .64)**2))
    inset = .003 * (1 - smoothstep((z - BASE) / .025))
    return Vector((x - inset * c, y - inset * s, z))


def panel(x, z, side=-1):
    return wall(side * acos(copysign((abs(x) / HALF_WIDTH)**(1 / CORNER), x)), z)


def outer_panel_y(x, height, side):
    z = height
    for _ in range(6):
        point = panel(x, z, side)
        z += height - point.z
    return point.y


def body(canvas, lining):
    # 等宽裁片过角时仍按弧长铺 UV，袋底单独平铺。
    offset = -asin(.32)
    angles = [offset + tau * i / 192 for i in range(193)]
    neutral = [wall(angle, .035) for angle in angles]
    arc = [0.0]
    for a, b in zip(neutral, neutral[1:]):
        arc.append(arc[-1] + (b - a).length)
    profile = [(BASE, -.0025, 0), (BASE + .0014, 0, 0), (.012, 0, 0),
               *[(.020 + .005 * i, 0, 0) for i in range(73)],
               (HEM_ROWS[0], .00035, 0), (HEM_ROWS[1], .00048, 0), (HEIGHT, -.0003, 0),
               (.399, -.0019, 0), (.396, -.0025, 0), (.386, -.0024, 0),
               *[(.380 - .006 * i, -.0019, 1) for i in range(59)], (.021, -.0045, 1), (.011, -.008, 1)]
    rings = [[wall(angle, z) + delta * Vector((cos(angle), sin(angle), 0)) for angle in angles[:-1]]
             for z, delta, _ in profile]
    shell = ring_surface(BODY, rings, [canvas, lining], (True, True))
    columns = len(angles) - 1
    uv = shell.data.uv_layers.active
    for face in shell.data.polygons:
        wall_face = len(face.vertices) == 4
        face.material_index = profile[face.index // columns + 1][2] if wall_face else int(face.index == len(shell.data.polygons) - 1)
        for index in face.loop_indices:
            row, col = divmod(shell.data.loops[index].vertex_index, columns)
            if wall_face:
                wrap = face.index % columns == columns - 1 and col == 0
                u, v = arc[columns if wrap else col], profile[row][0]
            else:
                u, v, _ = rings[row][col]
            uv.data[index].uv = (u / TILE, v / TILE)

    first = next(i for i, (z, _, _) in enumerate(profile) if z == HEM_ROWS[0])
    contours = {}
    for fraction in (.22, .79):
        contour = [a.lerp(b, fraction) for a, b in zip(rings[first], rings[first + 1], strict=True)]
        contour.append(contour[0])
        length = [0.0]
        for a, b in zip(contour, contour[1:]):
            length.append(length[-1] + (b - a).length)
        contours[fraction] = contour, length

    def hem(distance, fraction):
        # 沿求值后的实际袋口等距车缝，避开角部参数变化造成的针距拉长。
        contour, length = contours[fraction]
        column = min(columns - 1, bisect_right(length, distance) - 1)
        t = (distance - length[column]) / (length[column + 1] - length[column])
        point = contour[column].lerp(contour[column + 1], t)
        along = (contour[column + 1] - contour[column]).normalized()
        normal = along.cross(UP).normalized()
        return point, None, normal, along, UP

    return shell, hem, [("x", fraction, 0, length[-1]) for fraction, (_, length) in contours.items()]


def pocket_point(x, s):
    point = panel(x, POCKET_TOP - s)
    openness = (1 - smoothstep(s / POCKET_HEIGHT)) * cos(pi * x / (2 * POCKET_HALF))**2
    point.y -= .00042 + .012 * openness
    point.z -= .005 * openness
    return point


def pocket(canvas, thread):
    def surface(x, s):
        center = pocket_point(x, s)
        across = (pocket_point(x + .0001, s) - pocket_point(x - .0001, s)).normalized()
        length = (pocket_point(x, s + .0001) - pocket_point(x, s - .0001)).normalized()
        normal = length.cross(across).normalized()
        fold = .00085 * (1 - smoothstep((s - .006) / .003))
        return center + (.00078 + fold) * normal, center - .00076 * normal, normal, across, length

    xs = [POCKET_HALF * (i / 24 - 1) for i in range(49)]
    ss = sorted({.002, .006, .009, *(POCKET_HEIGHT * i / 38 for i in range(39))})
    patch = cloth_shell(POCKET, [canvas], surface, xs, ss, TILE, lambda *_: 0, "贴袋裁片")
    width = POCKET_HALF - .004
    lines = [("x", s, -width, width) for s in (.006, POCKET_HEIGHT - .004)]
    lines += [("s", x, .008, POCKET_HEIGHT - .004) for x in (-width, width)]
    seam = fabric_lockstitch("帆布袋_贴袋锁线", thread, surface, lines, .0031)
    return patch, seam


def handle(side, webbing, thread):
    outward = Vector((0, side, 0))
    samples = 32
    def attached(x, z):
        return panel(x, z, side) + .00078 * outward

    x_left, x_right = -.109, .106
    z_left, z_right = .349 + side * .004, .351 - side * .003
    shoulder_left, shoulder_right = attached(x_left, z_left), attached(x_right, z_right)
    rise = UP + .22 * outward
    low = Vector((.006 + side * .018, side * .088, .169 + side * .022))
    left_turn = Vector((-.101, side * .090, .316 + side * .006))
    right_turn = Vector((.101, side * .091, .314 - side * .005))
    across_low = Vector((.074, side * -.006, .009 * side))
    # 车缝段承接向上的原裁片方向，自由段越过缝头后沿重力折回。
    routes = (
        (shoulder_left, shoulder_left + .048 * rise, left_turn + .062 * UP, left_turn),
        (left_turn, left_turn - .078 * UP, low - across_low, low),
        (low, low + across_low, right_turn - .073 * UP, right_turn),
        (right_turn, right_turn + .064 * UP, shoulder_right + .047 * rise, shoulder_right),
    )
    left = [attached(x_left, z_left - .045 * (1 - i / 16)) for i in range(16)]
    right = [attached(x_right, z_right - .044 * i / 16) for i in range(17)]
    points = left + [cubic(route, i / samples) for route in routes for i in range(samples)] + right
    length = [0.0]
    for a, b in zip(points, points[1:]):
        length.append(length[-1] + (b - a).length)
    tangents = [(b - a).normalized() for a, b in zip([points[0], *points[:-1]], [*points[1:], points[-1]], strict=True)]
    axes = [outward.cross(tangents[0]).normalized()]
    for previous, tangent in zip(tangents, tangents[1:]):
        axes.append(previous.rotation_difference(tangent) @ axes[-1])
    target = outward.cross(tangents[-1]).normalized()
    roll = atan2(tangents[-1].dot(axes[-1].cross(target)), axes[-1].dot(target))

    def surface(x, s):
        i = min(len(points) - 2, bisect_right(length, s) - 1)
        t = (s - length[i]) / (length[i + 1] - length[i])
        tangent = tangents[i].lerp(tangents[i + 1], t).normalized()
        across = axes[i].lerp(axes[i + 1], t).normalized()
        # 最小旋转标架避免织带转弯时翻面，只有自由段承担两缝头之间的扭转。
        twist = roll * smoothstep((s - length[20]) / (length[-21] - length[20]))
        across = Quaternion(tangent, twist) @ across
        normal = tangent.cross(across).normalized()
        center = points[i].lerp(points[i + 1], t) + x * across
        # 车缝处织带按袋壁贴合，布背只进入外层，内棉衬维持连续。
        at_ends = min(s - length[16], length[-17] - s)
        normal_distance = side * (center.y - outer_panel_y(center.x, center.z, side))
        blend = 1 - smoothstep(at_ends / .012)
        center += (.00055 - normal_distance) * blend * outward
        return center + .00118 * normal, center - .00118 * normal, normal, across, tangent

    band = cloth_shell(HANDLE, [webbing], surface, (-.013, -.0124, 0, .0124, .013), length,
                       TILE, lambda *_: 0, "棉织带顺经弧长")
    seams = [("x", s, -.0105, .0105) for s in (.006, .017, .034, length[-1] - .034,
                                                length[-1] - .017, length[-1] - .006)]
    stitches = fabric_lockstitch("帆布袋_提带横向回针", thread, surface, seams, .0029)
    return band, stitches


def tote():
    with TemporaryDirectory(prefix="house-tote-weave-") as folder:
        canvas, lining, webbing = plain_weave_materials(Path(folder), TOTE, "帆布袋", (
            ("暖棉帆布", (.517, .447, .348), (.554, .480, .379)),
            ("内侧棉布", (.469, .398, .304), (.517, .439, .340)),
            ("橄榄棉织带", (.158, .176, .089), (.186, .204, .106)),
        ))
    thread = room_material("帆布袋_暖灰棉线", (.417, .356, .271), .83)
    band_thread = room_material("帆布袋_橄榄缝线", (.196, .207, .116), .86)
    shell, hem, hem_lines = body(canvas, lining)
    seams = fabric_lockstitch("帆布袋_双折口车线", thread, hem, hem_lines, .0032)
    return [shell, seams, *pocket(canvas, thread), *handle(-1, webbing, band_thread), *handle(1, webbing, band_thread)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    folder = args.candidate.resolve()
    if folder.name != TOTE or folder.is_relative_to(LIBRARY):
        parser.error(f"请在正式资产库之外指定 {TOTE} 候选目录")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    write_asset_package(own_collection(TOTE, tote(), (0, 0, 0)), folder)


if __name__ == "__main__":
    main()
