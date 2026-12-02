"""沿床垫支撑面精修 A109 的薄被、枕套和床垫车边。"""

import argparse
from math import copysign, cos, exp, hypot, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_bedroom import (
    BEDDING, MATTRESS_CENTER, MATTRESS_RADIUS, MATTRESS_SIZE, PILLOW_PLACEMENTS, QUILT_MESH, pillow,
)
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_hot_water_bottle import ASSET as BOTTLE, quilt_placement
from build_s003_kitchen_everyday import tube
from build_s003_living import LIBRARY, mesh_object, own_collection, room_material, textile, upholstered, write_asset_package


TOP = MATTRESS_CENTER[2] + MATTRESS_SIZE[2] / 2
QUILT_WIDTH, QUILT_LENGTH = 1.964, 1.498
QUILT_HEAD = 0.747
QUILT_FOOT = QUILT_HEAD + QUILT_LENGTH
HALF_WIDTH = QUILT_WIDTH / 2
CHANNELS = 7


def closed_tape(name, perimeter, radius, material):
    # 首尾实际相接，隐藏的两个端盖用于封闭导出的截面。
    return tube(name, [*perimeter, perimeter[0]], radius, material, sides=10)


def mattress_parts():
    tick = textile("床垫_象牙白棉质针织套", (0.69, 0.656, 0.582))
    tape = textile("床垫_同色棉织滚条", (0.60, 0.556, 0.478))
    mattress = upholstered("床垫_圆角承托内芯与针织外套", MATTRESS_CENTER,
                           MATTRESS_SIZE, tick, MATTRESS_RADIUS, repeats=(4, 5))
    # 车边沿圆角垫壳的截面，保留 192 mm 内芯厚度和原排骨条接触面。
    for label, z in (("上围边", 0.451), ("下围边", 0.386)):
        outline = list(rounded_rectangle(MATTRESS_SIZE[0], MATTRESS_SIZE[1],
                                         z - MATTRESS_CENTER[2], MATTRESS_RADIUS, 20))
        welt = closed_tape(f"床垫_{label}滚条", outline, 0.0026, tape)
        welt.parent = mattress
        yield welt
    yield mattress


def pillow_parts():
    cotton = textile("睡枕_暖白高支平纹棉", (0.82, 0.775, 0.673))
    thread = textile("睡枕_枕套收口棉线", (0.69, 0.634, 0.545))
    for label, (x, y, angle) in zip(("左", "右"), PILLOW_PLACEMENTS):
        cover = pillow(cotton, (x, y, TOP + 0.0165), angle)
        cover.name = f"睡枕_{label}填充枕与枕套"
        row = int((len(cover.data.vertices) / 2) ** 0.5)
        # 底层按支撑面压平。上层向四条共缝收束，内芯顶部保留饱满度。
        for vertex in cover.data.vertices:
            point = vertex.co
            u, v = abs(point.x) / 0.31, abs(point.y) / 0.221
            taper = min(1.0, max(0.0, (point.z - 0.008) / 0.062))
            if point.z > 0.0:
                point.z = 0.0022 + 0.083 * taper + 0.003 * taper * (u - v)
            else:
                point.z = max(-0.017, (point.z + 0.008) * 0.90 - 0.0022)
        edge = boundary(row, row)
        seam = closed_tape(f"睡枕_{label}双层合缝", [cover.data.vertices[i].co.xy.to_3d() for i in edge],
                           0.00175, thread)
        seam.parent = cover
        yield cover
        yield seam


def boundary(columns, rows):
    return ([*range(columns - 1)]
            + [j * columns + columns - 1 for j in range(rows - 1)]
            + [(rows - 1) * columns + i for i in range(columns - 1, 0, -1)]
            + [j * columns for j in range(rows - 1, 0, -1)])


def samples(low, high, compartments):
    # 对实际收针段多留两条环线，面中保留连续的填充曲面。
    span = (high - low) / compartments
    offsets = (0.0, 0.002, 0.005, 0.011, 0.022, 0.037)
    divisions = [*offsets, *(span * i / 16 for i in range(1, 16)),
                 *(span - offset for offset in offsets[1:])]
    return sorted({round(low + span * cell + d, 7) for cell in range(compartments) for d in divisions}
                  | {round(high, 7)})


def sewn_relief(value, low, high, compartments):
    pitch = (high - low) / compartments
    distance = abs((value - low) - round((value - low) / pitch) * pitch)
    return 1 - exp(-distance / 0.032)


def drape(x, y):
    # 平面裁片绕垫芯圆肩转下，余量沿重力下垂。角点按同一条斜向力线处理。
    support_side = MATTRESS_SIZE[0] / 2 - 0.046
    support_foot = MATTRESS_CENTER[1] + MATTRESS_SIZE[1] / 2 - 0.046
    dx = copysign(max(0.0, abs(x) - support_side), x)
    dy = max(0.0, y - support_foot)
    distance = hypot(dx, dy)
    if distance == 0:
        return Vector((x, y, TOP + 0.0008)), Vector((0, 0, 1))
    radius = 0.074
    turn = min(distance / radius, 1.02)
    drop = distance - radius * turn
    outward = radius * sin(turn) + drop * cos(turn)
    down = radius * (1 - cos(turn)) + drop * sin(turn)
    nx, ny = dx / distance, dy / distance
    return (Vector((x + nx * (outward - distance), y + ny * (outward - distance), TOP + 0.0008 - down)),
            Vector((nx * sin(turn), ny * sin(turn), cos(turn))))


def quilt_surface(x, y):
    # 四角略收，布纹和线迹始终来自同一张裁片。
    u = 1 - (HALF_WIDTH - abs(x)) / 0.045
    v = 1 - min(y - QUILT_HEAD, QUILT_FOOT - y) / 0.045
    curl = max(0.0, u) ** 2 * max(0.0, v) ** 2
    across = x / HALF_WIDTH
    length = (y - QUILT_HEAD) / QUILT_LENGTH
    px = x - copysign(.021 * curl, x) + .013 * sin(pi * length) * (1 - .48 * across**2)
    pull = .039 * across * (1 - .58 * length)
    py = y + pull - copysign(0.020 * curl, y - (QUILT_HEAD + QUILT_FOOT) / 2)
    base, normal = drape(px, py)
    hem = min(y - QUILT_HEAD, QUILT_FOOT - y)
    fill = sewn_relief(x, -HALF_WIDTH, HALF_WIDTH, CHANNELS) * (1 - exp(-hem / .033))
    # 被头拉回后多余的裁片向右逐渐放松，折面在左侧悬垂前消散。
    fold_center = .085 + .067 * across + .030 * across**2
    fold_offset = length - fold_center
    fold_width = .026 if fold_offset > 0 else .080
    lift = .037 * exp(-(fold_offset / fold_width)**2 - ((across + .22) / .53)**4)
    side = max(0., (abs(across) - .78) / .22)
    foot = max(0., (length - .83) / .17)
    edge_ease = (.006 * side**2 * sin(2*pi * (2.6 * length + .17 * across))
                 + .008 * foot**2 * sin(pi * (3.7 * across + .35)))
    base += normal * (lift + edge_ease)
    # 纵向连续锁线固定薄棉胎，包边处收薄，床面保持宽而浅的布面起伏。
    loft = .0079 + .0032 * exp(-((across - .24) / .58)**2 - ((length - .32) / .37)**2)
    return base + normal * (.0033 + loft * fill), base + normal * .0007, normal


def quilting_thread(material):
    pitch = 0.0045
    vertices, faces, uvs = [], [], []
    grain = Vector((1, 0, 0))
    for index in range(1, CHANNELS):
        x = -HALF_WIDTH + QUILT_WIDTH * index / CHANNELS
        for stitch in range(1, int(QUILT_LENGTH / pitch)):
            center = QUILT_HEAD + stitch * pitch
            first = len(vertices)
            for lead, lift, width in ((-0.00145, -0.00006, 0.00007),
                                      (0, 0.00034, 0.00022), (0.00145, -0.00006, 0.00007)):
                position, _, normal = quilt_surface(x, center + lead)
                side = (grain - normal * grain.dot(normal)).normalized()
                vertices.extend((position - side * width + normal * lift,
                                 position + side * width + normal * lift,
                                 position + normal * (lift + width)))
                uvs.extend(((lead / pitch + 0.5, 0), (lead / pitch + 0.5, 0.5), (lead / pitch + 0.5, 1)))
            faces.extend(((first, first + 1, first + 2), (first + 8, first + 7, first + 6)))
            for ring in (first, first + 3):
                for side in range(3):
                    a, b = ring + side, ring + (side + 1) % 3
                    faces.append((b, a, a + 3, b + 3))
    thread = mesh_object("薄被_纵向贯穿锁式线迹", vertices, faces, [material])
    uv = thread.data.uv_layers.new(name="线迹位置")
    for loop in thread.data.loops:
        uv.data[loop.index].uv = uvs[loop.vertex_index]
    return thread


def quilt_parts():
    canvas = textile("薄被_鼠尾草绿平纹棉", (0.205, 0.263, 0.188))
    lining = textile("薄被_浅苔绿亲肤棉里", (0.288, 0.332, 0.235))
    edge_cloth = textile("薄被_同色折边细棉织带", (0.177, 0.221, 0.153))
    thread = room_material("薄被_同色哑光线迹", (0.181, 0.229, 0.156), 0.72)
    for fabric in (canvas, lining):
        shader = fabric.node_tree.nodes["Principled BSDF"]
        shader.inputs["Sheen Weight"].default_value = 0.20
        shader.inputs["Specular IOR Level"].default_value = 0.29
        fabric.node_tree.nodes["Normal Map"].inputs["Strength"].default_value = 0.59
    columns = samples(-HALF_WIDTH, HALF_WIDTH, CHANNELS)
    rows = sorted(set(samples(QUILT_HEAD, QUILT_FOOT, 1)) |
                  {round(QUILT_HEAD + QUILT_LENGTH * step / 128, 7) for step in range(129)})
    width, height = len(columns), len(rows)
    panel_size = width * height
    vertices, uvs, upper, lower = [], [], [], []
    for y in rows:
        for x in columns:
            face, lining_point, _ = quilt_surface(x, y)
            upper.append(face)
            lower.append(lining_point)
            uvs.append(((x + HALF_WIDTH) / 0.23, (y - QUILT_HEAD) / 0.23))
    vertices.extend(upper)
    vertices.extend(lower)
    faces = []
    for j in range(height - 1):
        for i in range(width - 1):
            a = j * width + i
            faces.append((a, a + 1, a + width + 1, a + width))
    top_count = len(faces)
    faces.extend(tuple(index + panel_size for index in reversed(face)) for face in faces[:top_count])
    outline = boundary(width, height)
    for a, b in zip(outline, outline[1:] + outline[:1]):
        faces.append((b, a, a + panel_size, b + panel_size))
    quilt = mesh_object(QUILT_MESH, vertices, faces, [canvas, lining, edge_cloth])
    uv = quilt.data.uv_layers.new(name="薄被裁片")
    for face in quilt.data.polygons:
        face.material_index = min(2, face.index // top_count)
        face.use_smooth = True
        for loop in face.loop_indices:
            uv.data[loop].uv = uvs[quilt.data.loops[loop].vertex_index % panel_size]
    trim = closed_tape("薄被_连续折包边", [(upper[i] + lower[i]) * 0.5 for i in outline], 0.0023, edge_cloth)
    stitches = quilting_thread(thread)
    trim.parent = stitches.parent = quilt
    yield quilt
    yield trim
    yield stitches


def fit(source, output, candidate):
    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene = bpy.context.scene
    bedding = scene.objects[BEDDING]
    if candidate:
        with bpy.data.libraries.load(str(candidate), link=True) as (_, loaded):
            loaded.collections = [BEDDING]
        bedding.instance_collection = loaded.collections[0]
    bottle = scene.objects[BOTTLE]
    bpy.context.view_layer.update()
    parts = [part for part in bottle.instance_collection.all_objects if part.type == "MESH"]
    bottle.location, bottle.rotation_euler = quilt_placement(
        bedding, parts, bottle.location.xy, bottle.rotation_euler.z
    )
    scene_camera(scene, "bedroom-bedding-detail", (2.58, 2.65, 1.41), (1.47, 1.34, 0.52), 39)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--fit-house", type=Path, nargs=2, metavar=("输入", "输出"))
    parser.add_argument("--candidate", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.fit_house:
        source, output = (path.resolve() for path in args.fit_house)
        if source == output:
            parser.error("输入和输出工程需分开")
        fit(source, output, args.candidate.resolve() if args.candidate else None)
        return
    output = args.output.resolve()
    if output.name != BEDDING or output == LIBRARY / BEDDING or args.candidate:
        parser.error("请在正式资产库之外指定 A109 输出目录")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts = [*mattress_parts(), *pillow_parts(), *quilt_parts()]
    for part in parts:
        part.data.name = part.name
    bpy.context.view_layer.update()
    write_asset_package(own_collection(BEDDING, parts, (0, 0, 0)), output)


if __name__ == "__main__":
    main()
