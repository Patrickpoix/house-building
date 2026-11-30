"""制作折叠伞、家政水桶、除尘掸和隔热手套，验收日常使用尺度。"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt, intersect_point_line

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bedroom import STAGES
from build_s003_cooking_station import satin_steel
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import lathe, rod
from build_s003_lived_in import ring_surface
from build_s003_living import RENDERS, cylinder, mesh_object, place_new, room_material, textile
from build_s003_utility import FLOOR_TOP


UMBRELLA, BUCKET, DUSTER, MITT = 'A216', 'A217', 'A218', 'A219'
BUCKET_LOCATION = (4.230, 3.700, FLOOR_TOP)
BUCKET_VIEW = ((5.02, 3.46, .91), (*BUCKET_LOCATION[:2], .17), 50)


def folded_umbrella():
    nylon = textile('折叠伞_暗靛色防撕织布', (0.035, 0.058, 0.101))
    braid = textile('折叠伞_蓝灰织带', (0.029, 0.044, 0.066))
    grip = room_material('折叠伞_炭灰手柄', (0.039, 0.052, 0.053), 0.55)
    snap = room_material('折叠伞_消光按扣', (0.12, 0.14, 0.15), 0.37, 0.54)
    parts = [rod('折叠伞_闭合状态中心轴', (0, 0, 0.027), (0, 0, 0.251), 0.011, snap),
             cylinder('折叠伞_顶帽和包头', (0, 0, 0.260), 0.0125, 0.010, grip)]
    handle_profile = ((0.0164, 0.0), (0.0175, 0.003), (0.0171, 0.008), (0.0155, 0.020),
                      (0.0157, 0.039), (0.0174, 0.053), (0.0165, 0.058))
    rings = [[(r * cos(a), r * sin(a), z) for a in (tau * i / 48 for i in range(48))] for r, z in handle_profile]
    parts.append(ring_surface('折叠伞_内收式软触握柄', rings, [grip], caps=(True, True)))
    parts.append(rod('折叠伞_释放键环', (0.014, 0, 0.041), (0.0165, 0, 0.041), 0.0065, snap))
    parts.append(rod('折叠伞_凹陷释放键', (0.0155, 0, 0.041), (0.0167, 0, 0.041), 0.0055, grip))
    for gore in range(8):
        rows, cols = 49, 13
        vertices, faces = [], []
        for row in range(rows):
            t = row / (rows - 1)
            for col in range(cols):
                u = col / (cols - 1)
                a = tau * gore / 8 + 3.1 * t + 0.89 * u + 0.055 * sin(tau * t + gore) * sin(pi * u)
                end = 0.058 + 0.020 * (1 - u) ** 1.5 + 0.006 * ((gore % 4) / 3)
                height = end + (0.258 - end) * t
                radius = (0.0182 + 0.0052 * sin(pi * t) ** 0.7 + 0.0024 * (1 - u) ** 1.7
                          + 0.0007 * sin(28 * t + gore) * sin(pi * u) - 0.0050 * t ** 9)
                vertices.append((radius * cos(a), radius * sin(a), height))
                if row and col:
                    i = row * cols + col
                    faces.append((i - cols - 1, i - cols, i, i - 1))
        panel = mesh_object('折叠伞_受束带约束的伞布折片', vertices, faces, [nylon])
        uv = panel.data.uv_layers.new(name='防撕布纹UV')
        for face in panel.data.polygons:
            face.use_smooth = True
            for loop in face.loop_indices:
                row, col = divmod(panel.data.loops[loop].vertex_index, cols)
                uv.data[loop].uv = (col * 0.023 / (cols - 1), row * 0.20 / (rows - 1))
        panel.modifiers.new('伞布实体厚度', 'SOLIDIFY').thickness = 0.00048
        parts.append(panel)
    belt = ((0.0240, 0.110), (0.0254, 0.110), (0.0254, 0.125), (0.0240, 0.125))
    rings = [[(r * cos(a), r * sin(a), z) for a in (tau * i / 64 for i in range(64))] for r, z in belt]
    parts.append(ring_surface('折叠伞_环向束带', rings, [braid], closed_rows=True))
    parts.append(rod('折叠伞_束带金属按扣', (0.024, 0, 0.118), (0.027, 0, 0.118), 0.0054, snap))
    parts.append(tube('折叠伞_闭合手绳', [(0.011, 0.009, 0.003), (0.017, 0.009, -0.002),
                       (0.028, 0.011, -0.015), (0.042, 0.008, -0.022), (0.048, 0.003, -0.021),
                       (0.044, -0.003, -0.015), (0.029, -0.006, -0.005), (0.013, 0.004, 0.004)], 0.0018, braid, 14))
    # 收纳时平放，同一套坐标也用于 GLB 落地原点。
    transform = Matrix.Translation((0, 0.123, 0.025825)) @ Matrix.Rotation(pi / 2, 4, 'X')
    bpy.context.view_layer.update()
    for obj in parts:
        obj.matrix_world = transform @ obj.matrix_world
    return parts


def utility_bucket():
    plastic = room_material('水桶_低光岩蓝注塑聚丙烯', (0.12, 0.247, 0.258), 0.47)
    dark = room_material('水桶_承重提手握套', (0.055, 0.088, 0.083), 0.59)
    wire = satin_steel(BUCKET)
    profile = ((0.099, 0.000), (0.105, 0.002), (0.111, 0.006), (0.114, 0.024), (0.122, 0.083),
               (0.131, 0.153), (0.140, 0.239), (0.143, 0.246), (0.150, 0.248), (0.151, 0.257),
               (0.146, 0.262), (0.140, 0.262), (0.137, 0.254), (0.134, 0.218), (0.126, 0.152),
               (0.115, 0.074), (0.108, 0.022), (0.103, 0.010), (0.093, 0.009))
    body = lathe('水桶_有壁厚的锥筒与翻边', plastic, profile, 0, 0.009)
    for vertex in body.data.vertices:
        x, y, z = vertex.co
        if z > 0.226 and y < -0.08:
            lip = max(0, 1 - abs(x) / 0.072) ** 1.7 * (z - 0.226) / 0.036
            vertex.co.y -= 0.018 * lip
            vertex.co.z += 0.006 * lip
    parts = [body]
    for side in (-1, 1):
        parts.append(rounded_box('水桶_桶肩加强铰耳', (side * 0.141, 0, 0.228), (0.025, 0.034, 0.046), 0.007, plastic))
        parts.append(rod('水桶_提梁侧轴销', (side * 0.140, 0, 0.233), (side * 0.158, 0, 0.233), 0.006, wire))
    points = [(0.154 * cos(a), 0.157 * sin(a), 0.232 - 0.027 * sin(a)) for a in (pi * i / 52 for i in range(53))]
    parts.append(tube('水桶_放倒的钢丝提梁', points, 0.00265, wire, 20))
    grip_arc = [(0.154 * cos(a), 0.157 * sin(a), 0.232 - 0.027 * sin(a))
                for a in (pi / 2 + (i / 20 - 0.5) * 0.51 for i in range(21))]
    parts.append(tube('水桶_独立提梁握套', grip_arc, 0.0072, dark, 20))
    return parts


def microfiber_duster():
    handle = room_material('除尘掸_雾灰绿磨砂手柄', (0.102, 0.225, 0.208), 0.51)
    core = room_material('除尘掸_深灰植绒芯', (0.17, 0.197, 0.198), 0.75)
    colors = [(0.23, 0.305, 0.338), (0.33, 0.411, 0.425), (0.435, 0.481, 0.480)]
    fibers = [room_material(f'除尘掸_低亮度超细纤维{i}', color, 0.84) for i, color in enumerate(colors)]
    parts = [rounded_box('除尘掸_独立握柄', (0, -0.151, 0.017), (0.026, 0.146, 0.025), 0.011, handle),
             rod('除尘掸_换头连接杆', (0, -0.083, 0.019), (0, -0.041, 0.031), 0.0055, handle),
             rod('除尘掸_内衬支芯', (0, -0.053, 0.032), (0, 0.156, 0.036), 0.010, core)]
    parts.append(tube('除尘掸_尾端挂环', [(0, -0.218, 0.014), (-0.008, -0.230, 0.013),
                       (-0.007, -0.238, 0.014), (0.005, -0.237, 0.014), (0.009, -0.228, 0.013), (0, -0.219, 0.014)],
                      0.0019, handle))
    rng = Random(218)
    vertices, faces = [], []
    sides = 5
    for _ in range(2200):
        t, angle = rng.random(), rng.random() * tau
        axial = (0.68 + 0.34 * sin(pi * t) - 0.28 * t ** 6)
        length = (0.020 + rng.random() * 0.015) * axial
        sway = rng.uniform(-0.010, 0.011)
        base = Vector((0.006 * cos(angle), -0.049 + 0.205 * t, 0.033 + 0.006 * sin(angle)))
        along = Vector((cos(angle), 0, sin(angle)))
        around = Vector((-sin(angle), 0, cos(angle)))
        offset = len(vertices)
        for section, radius in ((0, 0.00037), (0.50, 0.00028), (1, 0.000075)):
            center = base + section * length * along + Vector((0, section ** 2 * sway, -0.0035 * section ** 2))
            for side in range(sides):
                a = tau * side / sides
                point = center + radius * (around * cos(a) + Vector((0, sin(a), 0)))
                vertices.append((point.x, point.y, max(0, point.z)))
        for row in range(2):
            for side in range(sides):
                a = offset + row * sides + side
                b = offset + row * sides + (side + 1) % sides
                faces.append((a, b, b + sides, a + sides))
    pile = mesh_object('除尘掸_弯曲超细纤维簇', vertices, faces, fibers)
    uv = pile.data.uv_layers.new(name='纤维UV')
    for face in pile.data.polygons:
        face.material_index = (face.index // (2 * sides)) % len(fibers)
        face.use_smooth = True
        for index in face.loop_indices:
            row, side = divmod(pile.data.loops[index].vertex_index % (3 * sides), sides)
            uv.data[index].uv = (side / sides, row / 2)
    parts.append(pile)
    return parts


def oven_mitt():
    canvas = textile('隔热手套_琥珀色棉麻', (0.38, 0.171, 0.075))
    binding = textile('隔热手套_牛皮纸色包边', (0.47, 0.337, 0.174))
    inner = textile('隔热手套_内里深色缝口', (0.20, 0.104, 0.056))
    control = [(-0.053, -0.116), (0.049, -0.116), (0.056, -0.102), (0.067, -0.079),
               (0.107, -0.057), (0.119, -0.032), (0.105, -0.012), (0.077, -0.019),
               (0.055, -0.024), (0.058, 0.034), (0.051, 0.098), (0.025, 0.129),
               (-0.011, 0.139), (-0.043, 0.123), (-0.056, 0.087), (-0.060, 0.019), (-0.056, -0.066)]
    outline = []
    points = [Vector(p) for p in control]
    for i in range(len(points)):
        a, b, c, d = (points[j % len(points)] for j in (i - 1, i, i + 1, i + 2))
        for j in range(7):
            t = j / 7
            point = 0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2
                           + (-a + 3 * b - 3 * c + d) * t ** 3)
            outline.append(Vector((point.x, point.y + 0.018)))
    # 拇指凹口用受约束的裁片三角剖分，避免同心收缩在凹角造成交叠。
    interior = [Vector((x * 0.007 + 0.0003, y * 0.007)) for x in range(-9, 18) for y in range(-14, 23)]
    loops = list(range(len(outline)))
    points, _, triangles, origins, _, _ = delaunay_2d_cdt(outline + interior, [], [loops], 1, 1e-7)
    boundary = list(zip(outline, outline[1:] + outline[:1]))
    vertices, upper, lower, cuff_side = [], {}, {}, {}
    for i in sorted({index for face in triangles for index in face}):
        point = points[i]
        distance = float('inf')
        for first, second in boundary:
            on_line, factor = intersect_point_line(point, first, second)
            target = first if factor < 0 else second if factor > 1 else on_line
            distance = min(distance, (point - target).length)
        swell = sin(min(distance / 0.047, 1) * pi / 2) ** 0.72
        quilting = 0.0010 * (cos((point.x + point.y) * 210) + cos((point.x - point.y) * 210))
        for index in origins[i]:
            if index < len(outline):
                cuff_side[index] = i
        upper[i] = len(vertices)
        vertices.append((point.x, point.y, 0.0236 + swell * (0.0214 + quilting)))
        lower[i] = len(vertices)
        vertices.append((point.x, point.y, 0.0224 - swell * 0.0184))
    faces = [tuple(upper[i] for i in face) for face in triangles]
    faces.extend(tuple(lower[i] for i in reversed(face)) for face in triangles)
    sides = [cuff_side[i] for i in loops]
    faces.extend((lower[a], lower[b], upper[b], upper[a]) for a, b in zip(sides, sides[1:] + sides[:1]))
    body = mesh_object('隔热手套_带贴合拇指凹口的夹棉裁片', vertices, faces, [canvas])
    uv = body.data.uv_layers.new(name='棉麻裁片UV')
    for face in body.data.polygons:
        face.use_smooth = True
        for loop in face.loop_indices:
            x, y, _ = vertices[body.data.loops[loop].vertex_index]
            uv.data[loop].uv = (0.5 + x / 0.25, 0.5 + y / 0.29)
    seam = [(point.x, point.y, 0.023) for point in outline]
    parts = [body, tube('隔热手套_两裁片车缝包边', [*seam, seam[0]], 0.0016, binding, 10)]
    cuff_profile = ((-0.091, 0.054, 0.015), (-0.106, 0.054, 0.014), (-0.135, 0.053, 0.012),
                    (-0.147, 0.054, 0.011), (-0.151, 0.052, 0.010), (-0.151, 0.048, 0.0070),
                    (-0.146, 0.048, 0.0070), (-0.112, 0.049, 0.011), (-0.092, 0.050, 0.012))
    rings = [[(w * cos(a), y + 0.0015 * sin(a) * cos(a), 0.023 - h * sin(a))
              for a in (tau * k / 64 for k in range(64))] for y, w, h in cuff_profile]
    cuff = ring_surface('隔热手套_贯通袖筒与翻卷口', rings[::-1], [canvas, binding, inner], closed_rows=True)
    for face in cuff.data.polygons:
        row = face.index // 64
        face.material_index = 2 if row <= 2 else 1 if row <= 4 else 0
    parts.append(cuff)
    y = -0.128
    parts.append(tube('隔热手套_侧边环形挂耳', [(-0.047, y + 0.003, 0.019), (-0.064, y - 0.001, 0.012),
                      (-0.072, y - 0.012, 0.004), (-0.062, y - 0.019, 0.004), (-0.048, y - 0.015, 0.012),
                      (-0.043, y, 0.019)], 0.0021, binding, 10))
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'bathroom-daily/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'entry-utility-items/house.blend')
    parser.add_argument('--build-only', action='store_true')
    parser.add_argument('--reposition-bucket', action='store_true', help='更新已装配住宅的水桶落位')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source, output = args.source.resolve(), args.output.resolve()
    if source == output and not args.reposition_bucket:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    if args.reposition_bucket:
        scene.objects[BUCKET].location = BUCKET_LOCATION
        camera = scene.objects['utility-bucket']
        eye, aim, lens = BUCKET_VIEW
        camera.location = eye
        camera.rotation_euler = (Vector(aim) - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera.data.lens = lens
        output.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
        return
    bench = scene.objects['entry-bench']
    bench_top = max((bench.matrix_world @ obj.matrix_world @ Vector(corner)).z
                    for obj in bench.instance_collection.all_objects if obj.type == 'MESH' for corner in obj.bound_box)
    positions = (
        (UMBRELLA, folded_umbrella, (7.43, 2.746, bench_top), 0.05,
         'entry-folded-umbrella', (7.96, 2.51, 0.90), (7.36, 2.76, 0.50), 62),
        (BUCKET, utility_bucket, BUCKET_LOCATION, -0.45, 'utility-bucket', *BUCKET_VIEW),
        (DUSTER, microfiber_duster, (4.83, 3.026, scene.objects['A165'].location.z), -pi / 2,
         'utility-duster', (4.93, 3.57, 1.38), (4.81, 3.03, 0.94), 49),
        (MITT, oven_mitt, (9.43, 9.00, scene.objects['A123'].location.z), -1.15,
         'kitchen-oven-mitt', (8.86, 8.78, 1.42), (9.43, 8.99, 0.96), 61),
    )
    for asset, build, center, rotation, name, eye, aim, lens in positions:
        parts = build()
        if asset in {UMBRELLA, DUSTER, MITT}:
            bpy.context.view_layer.update()
            depsgraph = bpy.context.evaluated_depsgraph_get()
            evaluated = [obj.evaluated_get(depsgraph) for obj in parts]
            low = min((obj.matrix_world @ Vector(c)).z for obj in evaluated for c in obj.bound_box)
            for obj in parts:
                obj.location.z -= low
        place_new(asset, parts, center, rotation)
        scene_camera(scene, name, eye, aim, lens)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    if not args.build_only:
        for _, _, _, _, name, _, _, _ in positions:
            scene.camera = scene.objects[name]
            scene.render.filepath = str(RENDERS / f'{name}.png')
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
