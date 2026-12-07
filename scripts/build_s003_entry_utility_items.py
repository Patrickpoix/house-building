"""制作折叠伞、家政水桶、除尘掸和隔热手套，验收日常使用尺度。"""

import argparse
from math import cos, exp, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import interpolate_bezier

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bedroom import STAGES
from build_s003_cooking_station import satin_steel
from build_s003_cooktop import scene_camera
from build_s003_duster import DUSTER, microfiber_duster
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import lathe, rod
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, RENDERS, cylinder, mesh_object, own_collection, place_new, room_material, write_asset_package
from build_s003_oven_mitt import MITT, oven_mitt
from build_s003_utility import FLOOR_TOP
from texture_s003_plain_weave import TILE, plain_weave_materials


UMBRELLA, BUCKET = 'A216', 'A217'
UMBRELLA_TIE = '折叠伞_叠搭式细织束带'
UMBRELLA_LOOP = '折叠伞_随凳面下垂的扁织手环'
UMBRELLA_GRIP = '折叠伞_短椭圆软触握柄'
UMBRELLA_PANEL = '折叠伞_顺向收束的伞片'
TIE_HEIGHT = .116
SHELL_TILE = .26 * TILE
WEBBING_TILE = .58 * TILE
BUCKET_LOCATION = (4.230, 3.700, FLOOR_TOP)
BUCKET_VIEW = ((5.02, 3.46, .91), (*BUCKET_LOCATION[:2], .17), 50)


def folded_point(radius, angle, height):
    # 平放的伞束由凳面和收纳带约束，下面的折片压得更平。
    y = radius * sin(angle)
    if y < -.0204:
        y = -.0204 + .24 * (y + .0204)
    return radius * cos(angle), y, height


def wrist_webbing(material):
    segments = (
        ((.008, -.010, .003), (.014, -.014, -.006), (.025, -.0204, -.027), (.040, -.0208, -.024)),
        ((.040, -.0208, -.024), (.051, -.0208, -.021), (.049, -.0202, -.012), (.039, -.0192, -.008)),
        ((.039, -.0192, -.008), (.027, -.019, -.004), (.021, -.008, -.002), (.009, -.004, .003)),
    )
    points = [point for segment in segments
              for point in interpolate_bezier(*(Vector(v) for v in segment), 15)[:-1]]
    points.append(Vector(segments[-1][-1]))
    up = Vector((0, 1, 0))
    detail = [tau * i / 12 for i in range(12)]
    rings = []
    for i, point in enumerate(points):
        tangent = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        across = tangent.cross(up).normalized()
        rings.append([point + .0022 * cos(a) * across + .00055 * sin(a) * up for a in detail])
    loop = ring_surface(UMBRELLA_LOOP, rings, [material], caps=(True, True))
    for uv in loop.data.uv_layers.active.data:
        uv.uv.x *= .010 / WEBBING_TILE
        uv.uv.y *= .127 / WEBBING_TILE
    return loop


def folded_umbrella(folder=None):
    nylon, braid = plain_weave_materials(folder or LIBRARY / UMBRELLA, UMBRELLA, '折叠伞', (
        ('深石油蓝致密伞布', (.066, .122, .163), (.073, .132, .174)),
        ('深蓝灰平纹织带', (.048, .068, .088), (.053, .076, .098)),
    ), map_label='致密纤维')
    for material, strength, specular in ((nylon, .23, .18), (braid, .34, .15)):
        nodes = material.node_tree.nodes
        nodes['Normal Map'].inputs['Strength'].default_value = strength
        shader = nodes['Principled BSDF']
        shader.inputs['Sheen Weight'].default_value = .025
        shader.inputs['Specular IOR Level'].default_value = specular
    grip = room_material('折叠伞_暗炭灰包胶', (.032, .043, .041), .50)
    bezel = room_material('折叠伞_烟黑树脂键圈', (.060, .074, .073), .40)
    parts = [rod('折叠伞_闭合中心轴', (0, 0, .028), (0, 0, .259), .0105, bezel),
             cylinder('折叠伞_低矮端帽', (0, 0, .260), .0125, .008, grip)]
    handle_profile = ((.015, 0), (.0172, .0018), (.0182, .004), (.0184, .009),
                      (.0181, .019), (.0171, .037), (.0168, .047), (.0172, .052),
                      (.017, .055), (.015, .057))
    angles = [tau * i / 64 for i in range(64)]
    rings = [[(r * cos(a), 1.04 * r * sin(a) - .00225, z) for a in angles] for r, z in handle_profile]
    parts.append(ring_surface(UMBRELLA_GRIP, rings, [grip], caps=(True, True)))
    parts.append(rounded_box('折叠伞_椭圆释放键座', (.0160, -.0015, .039), (.0040, .0100, .0170), .0019, bezel))
    parts.append(rounded_box('折叠伞_包胶释放键', (.0177, -.0015, .039), (.0023, .0068, .0134), .0010, grip))
    for gore in range(8):
        rows, cols = 61, 15
        vertices, faces = [], []
        for row in range(rows):
            t = row / (rows - 1)
            for col in range(cols):
                u = col / (cols - 1)
                a = tau * gore / 8 + .49 * t + .43 * t ** 2 + .89 * u
                cuff = .058 + .012 * (1 - u)**1.6 + .002 * (gore % 2)
                height = cuff + (.259 - cuff) * t
                clamped = exp(-((height - TIE_HEIGHT) / .021)**2)
                fullness = .0060 * sin(pi * t)**.76 - .0027 * clamped
                edge = (.0012 * (1 - u)**2 + .0012 * sin(pi * u)**2) * (1 - .75 * clamped)
                radius = .017 + fullness + edge - .0050 * t**9
                vertices.append(folded_point(radius, a, height))
                if row and col:
                    i = row * cols + col
                    faces.append((i - cols - 1, i - cols, i, i - 1))
        panel = mesh_object(UMBRELLA_PANEL, vertices, faces, [nylon])
        uv = panel.data.uv_layers.new(name='伞布同裁向展开')
        for face in panel.data.polygons:
            face.use_smooth = True
            for loop in face.loop_indices:
                row, col = divmod(panel.data.loops[loop].vertex_index, cols)
                uv.data[loop].uv = (.024 * col / (cols - 1) / SHELL_TILE,
                                    .199 * row / (rows - 1) / SHELL_TILE)
        panel.modifiers.new('伞布实体厚度', 'SOLIDIFY').thickness = .00020
        parts.append(panel)
    belt = ((.0189, .1075), (.02045, .1075), (.021, .1245), (.0197, .1245))
    rings = [[folded_point(r, a, z) for a in angles] for r, z in belt]
    tie = ring_surface(UMBRELLA_TIE, rings, [braid], closed_rows=True)
    for uv in tie.data.uv_layers.active.data:
        uv.uv.x *= .128 / WEBBING_TILE
        uv.uv.y *= .035 / WEBBING_TILE
    tab = []
    for i in range(27):
        a = -.67 + 1.04 * i / 26
        curve = .00055 * (i / 26)**4
        for z in (.1083, .1237):
            tab.append(folded_point(.02071 + .00055 * (z - .1083) / .0154 + curve, a, z))
    hem = mesh_object('折叠伞_束带叠口与提角', tab,
                      [(i, i + 2, i + 3, i + 1) for i in range(0, len(tab) - 2, 2)], [braid])
    uv = hem.data.uv_layers.new(name='束带提角展开')
    for face in hem.data.polygons:
        face.use_smooth = True
        for loop in face.loop_indices:
            row, col = divmod(hem.data.loops[loop].vertex_index, 2)
            uv.data[loop].uv = (.022 * row / 26 / WEBBING_TILE, .0154 * col / WEBBING_TILE)
    hem.modifiers.new('织带厚度', 'SOLIDIFY').thickness = .00065
    parts.extend((tie, hem, wrist_webbing(braid)))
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


def settle_at_origin(parts):
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = [obj.evaluated_get(depsgraph) for obj in parts]
    low = min((obj.matrix_world @ Vector(c)).z for obj in evaluated for c in obj.bound_box)
    for obj in parts:
        obj.location.z -= low
    bpy.context.view_layer.update()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'bathroom-daily/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'entry-utility-items/house.blend')
    parser.add_argument('--build-only', action='store_true')
    parser.add_argument('--reposition-bucket', action='store_true', help='更新已装配住宅的水桶落位')
    candidates = parser.add_mutually_exclusive_group()
    candidates.add_argument('--mitt-candidate', type=Path)
    candidates.add_argument('--duster-candidate', type=Path)
    candidates.add_argument('--umbrella-candidate', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    for asset, build, candidate in ((MITT, oven_mitt, args.mitt_candidate),
                                    (DUSTER, microfiber_duster, args.duster_candidate),
                                    (UMBRELLA, folded_umbrella, args.umbrella_candidate)):
        if candidate is None:
            continue
        folder = candidate.resolve()
        if folder.name != asset or folder.is_relative_to(LIBRARY):
            parser.error(f"请指定正式资产库之外的 {asset} 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        parts = build(folder) if asset == UMBRELLA else build()
        settle_at_origin(parts)
        write_asset_package(own_collection(asset, parts, Vector((0., 0., 0.))), folder)
        return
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
            settle_at_origin(parts)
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
