"""模拟单层围裙挂放，再沿裁片的实际曲面加入贴袋、包缝和织带。"""

import argparse
from math import cos, pi, sin
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s001_whitebox import WALLS
from build_s003_kitchen_linen import cloth_shell, fabric_lockstitch, linear_samples, smoothstep
from build_s003_linen_cushion import cubic
from build_s003_living import LIBRARY, mesh_object, own_collection, room_material, write_asset_package
from texture_s003_plain_weave import TILE, plain_weave_materials


APRON = "A031"
BODY = "围裙_重力垂放的连续裁片"
POCKET = "围裙_中央双格贴袋"
NECK = "围裙_绕挂钩的颈带"
TIE = "围裙_松挂腰带"
INSTALL_ORIGIN = (9.753, 8.86, .978)
INSTALL_ANGLE = -pi / 2
HOOK_NAME = "东墙_围裙挂钩"
HOOK_WORLD = (9.765, INSTALL_ORIGIN[1], 2.076)
HOOK_BASE_RADIUS, HOOK_END_RADIUS, HOOK_LENGTH = .010, .013, .069
HOOK_CENTER = Vector((0, HOOK_WORLD[0] - INSTALL_ORIGIN[0], HOOK_WORLD[2] - INSTALL_ORIGIN[2]))
HOOK_TAPER = (HOOK_END_RADIUS - HOOK_BASE_RADIUS) / HOOK_LENGTH
HOOK_BAND_OFFSET = -.0045
HOOK_BAND_RADIUS = (HOOK_BASE_RADIUS + HOOK_END_RADIUS) / 2 - HOOK_BAND_OFFSET * HOOK_TAPER
_, _, east_wall, _, _, east_thickness, _ = next(wall for wall in WALLS if wall[0] == "east")
WALL_DEPTH = east_wall - east_thickness / 2 - INSTALL_ORIGIN[0]
HALF_WIDTH, HEIGHT, WAIST = .350, .850, .480
COLUMNS, ROWS, SETTLED_FRAME = 46, 58, 100


def flat_width(z):
    upper = max(0, (z - WAIST) / (HEIGHT - WAIST))
    return HALF_WIDTH - .015 * min(z / WAIST, 1) - .188 * (1 - (1 - upper)**1.84)


def hanging_grid():
    scene = bpy.context.scene
    old_frame = scene.frame_current
    points = []
    for j in range(ROWS + 1):
        v = j / ROWS
        for i in range(COLUMNS + 1):
            u = 2 * i / COLUMNS - 1
            points.append((flat_width(HEIGHT * v) * u, -.012 * u + .010 * sin(pi * u) * sin(pi * v), HEIGHT * v))
    cells = []
    for j in range(ROWS):
        for i in range(COLUMNS):
            a = j * (COLUMNS + 1) + i
            cells.append((a, a + 1, a + COLUMNS + 2, a + COLUMNS + 1))
    guide = mesh_object("围裙_模拟裁片", points, cells, [])
    guide.shape_key_add(name="平铺裁片")
    pull = guide.shape_key_add(name="颈带两端移向挂钩")
    pins = guide.vertex_groups.new(name="颈带缝接区")
    for j in range(ROWS - 2, ROWS + 1):
        for i in (0, 1, 2, COLUMNS - 2, COLUMNS - 1, COLUMNS):
            edge = min(i, COLUMNS - i)
            index = j * (COLUMNS + 1) + i
            pins.add([index], (1, .78, .40)[ROWS - j] * (1, .89, .53)[edge], "REPLACE")
            side = 1 if i < COLUMNS / 2 else -1
            pull.data[index].co += Vector((side * .036, .009 - side * .009, side * .010))
    pull.value = 0
    pull.keyframe_insert(data_path="value", frame=1)
    pull.value = 1
    pull.keyframe_insert(data_path="value", frame=21)

    # 留出实体布层、双折边和碰撞包络的厚度。
    y = WALL_DEPTH - .006
    wall = mesh_object("围裙_墙面碰撞代理", [(-1.5, y, -1), (1.5, y, -1), (1.5, y, 2), (-1.5, y, 2)],
                       [(0, 1, 2, 3)], [])
    wall.modifiers.new("墙面", "COLLISION")
    wall.collision.thickness_outer = .003
    cloth = guide.modifiers.new("颈带收紧与布料自重", "CLOTH")
    cloth.settings.quality = 7
    cloth.settings.mass = .22
    cloth.settings.tension_stiffness = 35
    cloth.settings.compression_stiffness = 13
    cloth.settings.shear_stiffness = 12
    cloth.settings.bending_stiffness = .24
    cloth.settings.vertex_group_mass = pins.name
    cloth.collision_settings.distance_min = .002
    cloth.collision_settings.use_self_collision = True
    cloth.collision_settings.self_distance_min = .002
    cloth.point_cache.frame_end = SETTLED_FRAME
    try:
        for frame in range(1, SETTLED_FRAME + 1):
            scene.frame_set(frame)
            bpy.context.view_layer.update()
        evaluated = guide.evaluated_get(bpy.context.evaluated_depsgraph_get())
        return [vertex.co.copy() for vertex in evaluated.data.vertices]
    finally:
        bpy.data.objects.remove(guide, do_unlink=True)
        bpy.data.objects.remove(wall, do_unlink=True)
        scene.frame_set(old_frame)


def interpolate(points, x, s):
    col = max(0, min(COLUMNS, (x / HALF_WIDTH + 1) * COLUMNS / 2))
    row = max(0, min(ROWS, (1 - s / HEIGHT) * ROWS))
    i, j = min(int(col), COLUMNS - 1), min(int(row), ROWS - 1)
    u, v = col - i, row - j

    def interpolate_row(r):
        base = min(max(r, 0), ROWS) * (COLUMNS + 1)
        a, b = points[base + i:base + i + 2]
        before = points[base + max(i - 1, 0)]
        after = points[base + min(i + 2, COLUMNS)]
        return cubic((a, a + (b - before) / 6, b - (after - a) / 6, b), u)

    a, b = interpolate_row(j), interpolate_row(j + 1)
    before, after = interpolate_row(j - 1), interpolate_row(j + 2)
    return cubic((a, a + (b - before) / 6, b - (after - a) / 6, b), v)


def shell_point(surface, thickness):
    def point(x, s):
        center = surface(x, s)
        across = (surface(x + .0003, s) - surface(x - .0003, s)).normalized()
        length = (surface(x, s + .0003) - surface(x, s - .0003)).normalized()
        normal = length.cross(across).normalized()
        half = thickness(x, s) / 2
        return center + normal * half, center - normal * half, normal, across, length
    return point


def fabric_panels(grid, linen, thread):
    def body_center(x, s):
        return interpolate(grid, x, s)

    def body_edge(x, s):
        return min(HALF_WIDTH - abs(x), s, HEIGHT - s)

    body_surface = shell_point(body_center, lambda x, s: .0010 + .0018 * (1 - smoothstep(body_edge(x, s) / .010)))
    x_samples = linear_samples(-HALF_WIDTH, HALF_WIDTH, 96, [-.344, -.339, .339, .344])
    s_samples = linear_samples(0, HEIGHT, 120, [.005, .012, .840, .845])
    body = cloth_shell(BODY, [linen], body_surface, x_samples, s_samples, TILE,
                       lambda x, s: 0, "沿平铺亚麻经纬")
    total = len(x_samples) * len(s_samples)
    uv = body.data.uv_layers.active
    for face in body.data.polygons:
        if not face.use_smooth:
            continue
        for index in face.loop_indices:
            row, col = divmod(body.data.loops[index].vertex_index % total, len(x_samples))
            s = s_samples[row]
            uv.data[index].uv = ((HALF_WIDTH + x_samples[col] * flat_width(HEIGHT - s) / HALF_WIDTH) / TILE, s / TILE)

    edge_stitches = fabric_lockstitch("围裙_双折边锁线", thread, body_surface,
                                    [("s", side * .342, .008, .842) for side in (-1, 1)] +
                                    [("x", s, -.342, .342) for s in (.008, .842)], .0031)
    pocket_width, pocket_top, pocket_bottom = .222, .389, .598

    def pocket_center(x, s):
        x = max(-pocket_width, min(pocket_width, x))
        s = max(pocket_top, min(pocket_bottom, s))
        body_front, _, normal, *_ = body_surface(x, s)
        v = (s - pocket_top) / (pocket_bottom - pocket_top)
        u = abs(x / pocket_width)
        opening = .011 * sin(pi * u)**.75 * (1 - v)**2.7
        return body_front + normal * (.00065 + opening)

    def pocket_thickness(x, s):
        return .00095 + .0015 * (1 - smoothstep((s - pocket_top) / .010))

    pocket_surface = shell_point(pocket_center, pocket_thickness)
    xs = linear_samples(-pocket_width, pocket_width, 64, [-.216, 0, .216])
    ss = linear_samples(pocket_top, pocket_bottom, 35, [.395, .400, .591])
    pocket = cloth_shell(POCKET, [linen], pocket_surface, xs, ss, TILE, lambda x, s: 0, "贴袋独立裁片经纬")
    pocket_stitches = fabric_lockstitch("围裙_袋边及中间分仓线", thread, pocket_surface,
                                      [("s", x, .395, .592) for x in (-.216, 0, .216)] +
                                      [("x", s, -.216, .216) for s in (.395, .592)], .0031)
    return [body, edge_stitches, pocket, pocket_stitches], body_surface


def strap(name, band, controls, twist):
    path = []
    steps = 36
    for segment in controls:
        path.extend(cubic(segment, i / steps) for i in range(steps))
    path.append(controls[-1][-1])
    length = [0.0]
    for a, b in zip(path, path[1:]):
        length.append(length[-1] + (b - a).length)

    stations = {s: row for row, s in enumerate(length)}

    def surface(x, s):
        row = stations[s]
        center = path[row]
        tangent = (path[min(row + 1, len(path) - 1)] - path[max(0, row - 1)]).normalized()
        width = Vector((tangent.z, 0, -tangent.x)).normalized()
        angle = twist(row / (len(path) - 1))
        face = tangent.cross(width)
        across = width * cos(angle) + face * sin(angle)
        normal = tangent.cross(across)
        point = center + across * x
        return point + .00072 * normal, point - .00072 * normal, normal, across, tangent

    # 放样按实际弧长铺 UV，织带转向时经纱仍沿着拉力。
    return cloth_shell(name, [band], surface, (-.013, -.012, 0, .012, .013), length, TILE,
                       lambda x, s: 0, "织带沿长度展开")


def ribbons(body_surface, band):
    left, right = [body_surface(side * .344, .009)[0] for side in (-1, 1)]
    # 颈带顶段平趴在挂钩上，再逐渐转回胸片方向。
    crest = HOOK_CENTER + Vector((0, HOOK_BAND_OFFSET, HOOK_BAND_RADIUS + .00097))
    neck = strap(NECK, band, (
        (left, left + Vector((.018, -.004, .068)), crest + Vector((-.053, 0, 0)), crest),
        (crest, crest + Vector((.052, 0, 0)), right + Vector((-.015, -.007, .075)), right),
    ), lambda t: -(pi / 2 + HOOK_TAPER) * sin(pi * t)**4)
    ties = []
    for side in (-1, 1):
        anchor = body_surface(side * .344, HEIGHT - WAIST + side * .012)[0]
        tail = anchor + Vector((side * .052, -.064, .008 + side * .018 - anchor.z))
        route = (anchor, anchor + Vector((side * .050, -.016, -.041)),
                 tail + Vector((side * .013, .023, .183)), tail)
        ties.append(strap(TIE, band, (route,), lambda t: side * (.14 + .59 * t) * sin(pi * t)))
    return [neck, *ties]


def apron():
    grid = hanging_grid()
    with TemporaryDirectory(prefix="house-apron-weave-") as directory:
        linen, band = plain_weave_materials(Path(directory), APRON, "围裙", (
            ("燕麦亚麻棉", (.509, .430, .319), (.567, .490, .375)),
            ("橄榄色颈带与腰带", (.161, .183, .091), (.194, .211, .115)),
        ))
    thread = room_material("围裙_浅麦锁线", (.435, .359, .251), .84)
    pieces, body_surface = fabric_panels(grid, linen, thread)
    return [*pieces, *ribbons(body_surface, band)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", type=Path, required=True, help="在正式库以外输出门挂围裙候选")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    folder = args.candidate.resolve()
    if folder.name != APRON or folder.is_relative_to(LIBRARY):
        parser.error(f"请在正式资产库之外指定 {APRON} 候选目录")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    write_asset_package(own_collection(APRON, apron(), (0, 0, 0)), folder)


if __name__ == "__main__":
    main()
