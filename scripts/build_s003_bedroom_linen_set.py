"""制作 A304 浅砾亚麻床品并在原床上试装。"""

import argparse
from math import copysign, cos, exp, hypot, pi, sin, sqrt
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_bedroom import BED, BEDDING, MATTRESS_CENTER, MATTRESS_SIZE, QUILT_MESH
from build_s003_hot_water_bottle import ASSET as BOTTLE, quilt_placement
from build_s003_kitchen_linen import cloth_shell, fabric_lockstitch, linear_samples, smoothstep
from build_s003_linen_cushion import cubic
from build_s003_living import LIBRARY, mesh_object, own_collection, room_material, write_asset_package
from check_s001_door_sweep import geometry, tree
from refine_bedroom_bedding import TOP, mattress_parts, pillow_parts
from render_s003_review import main as render
from texture_s003_plain_weave import TILE, plain_weave_materials


ASSET = "A304"
HALF = 1.048
HEAD, FOOT = .646, 2.257
COLS, ROWS, SETTLED = 76, 62, 82
HEM = .017
CORNER_RADIUS = .084
MATTRESS = "床垫_圆角承托内芯与针织外套"


def laid_cut(u, t):
    # 角部的正方形裁片映射到圆肩，内侧车线与外轮廓一起收圆。
    x = HALF * u
    y = FOOT + (HEAD - FOOT) * t
    across = max(0., abs(x) - HALF + CORNER_RADIUS)
    along = max(0., CORNER_RADIUS - min(y - HEAD, FOOT - y))
    trim_x = across * (1 - sqrt(1 - .498 * (along / CORNER_RADIUS)**2))
    trim_y = along * (1 - sqrt(1 - .498 * (across / CORNER_RADIUS)**2))
    return (x - copysign(trim_x, x) + .014 * sin(pi * t),
            y - copysign(trim_y, y - (HEAD + FOOT) / 2) + .038 * u * t*t)


def settle(mattress):
    scene = bpy.context.scene
    with bpy.data.libraries.load(str(LIBRARY / BED / f"{BED}.blend"), link=False) as (source, target):
        target.objects = [name for name in source.objects if name.startswith(("床架_床尾围板", "床架_长围板"))]
    rails = target.objects
    for rail in rails:
        scene.collection.objects.link(rail)
    points = []
    for row in range(ROWS + 1):
        t = row / ROWS
        for col in range(COLS + 1):
            u = 2 * col / COLS - 1
            x, y = laid_cut(u, t)
            turn = .040 * exp(-((t - .96 + .024 * u) / .080)**2 - ((u + .16) / .69)**4)
            points.append((x, y, TOP + .017 + turn))
    faces = []
    for row in range(ROWS):
        for col in range(COLS):
            a = row * (COLS + 1) + col
            faces.append((a, a + COLS + 1, a + COLS + 2, a + 1))
    guide = mesh_object("亚麻被_铺放模拟裁片", points, faces, [])
    grip = guide.vertex_groups.new(name="铺床时手掌定位")
    for row in range(ROWS - 4, ROWS - 1):
        for col in range(COLS // 3, 2 * COLS // 3 + 1):
            grip.add([row * (COLS + 1) + col], .27 * sin(pi * (col - COLS // 3) / (COLS // 3)), "REPLACE")
    for support in (mattress, *rails):
        support.modifiers.new("薄被贴合用支撑面碰撞", "COLLISION")
        support.collision.thickness_outer = .0035
        support.collision.cloth_friction = 20
    cloth = guide.modifiers.new("亚麻自重与铺床牵引", "CLOTH")
    cloth.settings.quality = 6
    cloth.settings.mass = .27
    cloth.settings.tension_stiffness = 36
    cloth.settings.compression_stiffness = 13
    cloth.settings.shear_stiffness = 14
    cloth.settings.bending_stiffness = .44
    cloth.settings.vertex_group_mass = grip.name
    cloth.collision_settings.distance_min = .004
    cloth.collision_settings.use_self_collision = True
    cloth.collision_settings.self_distance_min = .008
    cloth.point_cache.frame_end = SETTLED
    for frame in range(1, SETTLED + 1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
    evaluated = guide.evaluated_get(bpy.context.evaluated_depsgraph_get())
    settled = [vertex.co.copy() for vertex in evaluated.data.vertices]
    bpy.data.objects.remove(guide, do_unlink=True)
    mattress.modifiers.remove(mattress.modifiers["薄被贴合用支撑面碰撞"])
    for rail in rails:
        bpy.data.objects.remove(rail, do_unlink=True)
    scene.frame_set(1)
    return settled


def surface(points, x, s):
    column = max(0, min(COLS, (x / HALF + 1) * COLS / 2))
    row = max(0, min(ROWS, (s + FOOT) / (FOOT - HEAD) * ROWS))
    i, j = min(int(column), COLS - 1), min(int(row), ROWS - 1)

    def traverse(r):
        row_start = max(0, min(ROWS, r)) * (COLS + 1)
        p, q = points[row_start + i:row_start + i + 2]
        a = points[row_start + max(0, i - 1)]
        b = points[row_start + min(COLS, i + 2)]
        return cubic((p, p + (q - a) / 6, q - (b - p) / 6, q), column - i)

    a, p, q, b = map(traverse, (j - 1, j, j + 1, j + 2))
    return cubic((p, p + (q - a) / 6, q - (b - p) / 6, q), row - j)


def draped_panel(points, x, s):
    t = (s + FOOT) / (FOOT - HEAD)
    u = x / HALF
    x, y = laid_cut(u, t)
    # 手松开后，床头横褶保留弧形行迹。床脚外伸的余布形成两条不对称软褶。
    head_fold = .027 * exp(-((t - .896 - .025*u + .031*u*u) / .037)**2 - ((u + .11) / .75)**4)
    foot_fold = (.013 * exp(-((u + .50 - .32*t) / .102)**2 - (t / .235)**2)
                 + .009 * exp(-((u - .66 + .48*t) / .085)**2 - (t / .158)**2))
    rested = surface(points, u * HALF, s)
    rested.z += head_fold + foot_fold
    shoulder_x = MATTRESS_SIZE[0] / 2 - .047
    shoulder_y = MATTRESS_CENTER[1] + MATTRESS_SIZE[1] / 2 - .047
    dx = copysign(max(0, abs(x) - shoulder_x), x)
    dy = max(0, y - shoulder_y)
    run = hypot(dx, dy)
    if run == 0:
        return rested
    # 边料沿圆肩让出床围板，用连续放样取代自碰撞挤在一起的厚实被角。
    radius = .116
    turn = min(run / radius, 1.31)
    free = run - radius * turn
    ease = smoothstep(free / .14)
    flare = .005 * ease * sin(pi * (2.1*t + .43*u))
    outward = radius * sin(turn) + free * cos(turn) + flare
    drop = radius * (1 - cos(turn)) + free * sin(turn)
    displacement = outward - run + foot_fold * sin(turn)
    projected = Vector((x + dx/run * displacement, y + dy/run * displacement,
                        TOP + .006 - drop + (head_fold + foot_fold) * cos(turn)))
    blend = smoothstep(run / .061)
    return rested.lerp(projected, blend)


def duvet(mattress, fabric, thread):
    simulated = settle(mattress)
    print(f"亚麻裁片重力求解至 {SETTLED} 帧，生成实体裁片与边线。", flush=True)

    def cloth_point(x, s):
        position = draped_panel(simulated, x, s)
        across = (draped_panel(simulated, x + .001, s) - draped_panel(simulated, x - .001, s)).normalized()
        along = (draped_panel(simulated, x, s + .001) - draped_panel(simulated, x, s - .001)).normalized()
        normal = along.cross(across).normalized()
        edge = min(HALF - abs(x), s + FOOT, -HEAD - s)
        # 双折包口收住填充，鼓量由内芯与受压边界决定。
        fill = smoothstep((edge - HEM) / .081)
        thickness = .0022 + fill * (.0075 + .0035 * normal.z**2)
        return position + normal * thickness, position - normal * .0007, normal, across, along

    offsets = (.002, .006, .010, HEM, HEM + .006)
    xs = linear_samples(-HALF, HALF, 111, (sign * (HALF - offset) for sign in (-1, 1) for offset in offsets))
    ss = linear_samples(-FOOT, -HEAD, 95, (*(-FOOT + offset for offset in offsets), *(-HEAD - offset for offset in offsets)))
    blanket = cloth_shell(QUILT_MESH, (fabric,), cloth_point, xs, ss, TILE, lambda _x, _s: 0, "亚麻原裁片经纬")
    lines = []
    for inset in (.009, .014):
        lines.extend(("s", sign * (HALF - inset), -FOOT + inset, -HEAD - inset) for sign in (-1, 1))
        lines.extend(("x", y, -HALF + inset, HALF - inset) for y in (-FOOT + inset, -HEAD - inset))
    seam = fabric_lockstitch("亚麻被_沿四边双针锁线", thread, cloth_point, lines, .0038)
    seam.parent = blanket
    return blanket, seam


def build(output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts = list(mattress_parts())
    mattress = next(part for part in parts if part.name == MATTRESS)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="a304-weave-", dir=output.parent) as scratch:
        linen, = plain_weave_materials(Path(scratch), ASSET, "亚麻被", (
            ("浅砾砂亚麻", (.514, .466, .404), (.598, .551, .483)),
        ))
    thread = room_material("亚麻被_同色亚麻棉车线", (.484, .436, .379), .81)
    parts.extend(duvet(mattress, linen, thread))
    for part in pillow_parts():
        if part.parent is None:
            # 新枕压平底面，保留周边缝线，增加枕芯在头部承托区的饱满度。
            for vertex in part.data.vertices:
                point = vertex.co
                point.z += .021 * smoothstep((point.z - .005) / .080)
        parts.append(part)
    for part in parts:
        part.data.name = part.name
    write_asset_package(own_collection(ASSET, parts, Vector()), output)


def trial(path):
    scene = bpy.context.scene
    bedding = scene.objects[BEDDING]
    with bpy.data.libraries.load(str(path), link=True) as (_, target):
        target.collections = [ASSET]
    bedding.instance_collection = target.collections[0]
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    blanket = bedding.instance_collection.objects[QUILT_MESH]
    blanket_surface = tree(geometry(blanket.evaluated_get(graph)), bedding.matrix_world @ blanket.matrix_world)
    bed = scene.objects[BED]
    for parent, parts in ((bed, bed.instance_collection.all_objects), (bedding, (bedding.instance_collection.objects[MATTRESS],))):
        for part in parts:
            if part.type == "MESH" and blanket_surface.overlap(tree(geometry(part.evaluated_get(graph)), parent.matrix_world @ part.matrix_world)):
                raise ValueError(f"亚麻被与 {part.name} 相交")
    bottle = scene.objects[BOTTLE]
    parts = [part for part in bottle.instance_collection.all_objects if part.type == "MESH"]
    bottle.location, bottle.rotation_euler = quilt_placement(bedding, parts, bottle.location.xy, bottle.rotation_euler.z)


def main():
    parser = argparse.ArgumentParser()
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--candidate", type=Path)
    action.add_argument("--trial", type=Path)
    args, render_args = parser.parse_known_args(sys.argv[sys.argv.index("--") + 1:])
    if args.trial:
        trial(args.trial.resolve())
        if render_args:
            sys.argv[sys.argv.index("--") + 1:] = render_args
            render()
        return
    output = args.candidate.resolve()
    if output.name != ASSET or output.is_relative_to(LIBRARY) or render_args:
        parser.error(f"请指定正式库外的 {ASSET} 目录")
    build(output)


if __name__ == "__main__":
    main()
