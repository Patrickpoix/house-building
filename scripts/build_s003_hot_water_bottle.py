"""制作可分离针织套的热水袋，在主卧薄被验证平放接触。"""

import argparse
from math import cos, exp, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_s003_baking_and_serving import align, turned
from build_s003_bedroom import BEDDING, QUILT_MESH, STAGES
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import tube
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, place_new, room_material
import texture_a019_study as pbr


ASSET = 'A290'
LENGTH, HALF_THICKNESS = 0.291, 0.0265
TILE_M = 0.096
ANGLES = [tau * i / 128 for i in range(128)]
# 剖面记录沿袋底向袋口的长度、半宽、半厚和截面圆滑程度。
SECTION = ((0, 0.055, 0.004, 0.88), (0.003, 0.066, 0.009, 0.76), (0.009, 0.077, 0.015, 0.68),
           (0.020, 0.085, 0.021, 0.62), (0.037, 0.089, 0.024, 0.59), (0.058, 0.091, 0.0262, 0.57),
           (0.087, 0.0908, 0.0265, 0.58), (0.116, 0.0907, 0.0258, 0.57),
           (0.146, 0.0902, 0.0248, 0.57), (0.175, 0.0897, 0.0235, 0.58),
           (0.198, 0.0876, 0.0218, 0.60), (0.215, 0.081, 0.0196, 0.64),
           (0.229, 0.069, 0.0168, 0.71), (0.240, 0.050, 0.0145, 0.81),
           (0.247, 0.034, 0.0137, 0.89), (0.253, 0.0278, 0.0142, 0.95))


def knit_material():
    oat = (0.62, 0.553, 0.438)
    knit = room_material('热水袋_燕麦棉毛平针织物', oat, 0.83)
    size = pbr.RESOLUTION
    cell = np.arange(size, dtype=np.float32) * (64 / size)
    x = (cell[None, :] % 1) - 0.5
    y = cell[:, None] % 1
    # 以圆线截面表现两股针圈，并叠入同尺度的纱线起伏。
    legs = 0.095 + 0.22 * sin(pi * 0.38) * y
    leg_distance = np.abs(np.abs(x) - legs)
    loops = np.sqrt(np.maximum(0, 1 - (leg_distance / 0.133) ** 2))
    connectors = np.exp(-((y - 0.86 + 0.55 * (x / 0.34) ** 2) / 0.105) ** 2)
    connectors *= np.exp(-(x / 0.30) ** 6)
    rng = np.random.default_rng(290)
    fibers = rng.standard_normal((size, size), dtype=np.float32)
    fibers = (fibers + np.roll(fibers, 1, axis=0) + np.roll(fibers, 2, axis=0)) / 3
    relief = np.maximum(0.76 * loops, 0.61 * connectors) + 0.045 * fibers
    knitted_color = (0.82 + 0.22 * relief)[:, :, None] * np.asarray(oat, dtype=np.float32)
    dy, dx = np.gradient(relief)
    tangent_normal = np.stack((-dx * 3.2, -dy * 3.2, np.ones_like(dx)), axis=-1)
    tangent_normal /= np.linalg.norm(tangent_normal, axis=-1, keepdims=True)
    pbr.OUTPUT = LIBRARY / ASSET
    maps = {channel: pbr.save_image(f'knit_{channel}', image, channel != 'BaseColor')
            for channel, image in (('BaseColor', knitted_color), ('Roughness', 0.85 - 0.07 * relief),
                                   ('Metallic', np.zeros_like(relief)), ('Normal', 0.5 + 0.5 * tangent_normal))}
    pbr.connect_maps(knit, maps)
    nodes = knit.node_tree.nodes
    next(node for node in nodes if node.type == 'NORMAL_MAP').inputs['Strength'].default_value = 0.57
    shader = nodes['Principled BSDF']
    shader.inputs['Sheen Weight'].default_value = 0.23
    shader.inputs['Specular IOR Level'].default_value = 0.29
    for image in maps.values():
        image.filepath = str(pbr.OUTPUT / 'textures' / bpy.path.basename(image.filepath))
        image.pack()
    return knit


def cover_cross_section(height, width, depth, exponent):
    points = []
    for angle in ANGLES:
        c, s = cos(angle), sin(angle)
        x = width * np.copysign(abs(c) ** exponent, c)
        y = depth * np.copysign(abs(s) ** exponent, s)
        # 平放后贴住支撑面，底面在受压区形成约 45 mm 宽接触带。
        cushion_limit = HALF_THICKNESS - 0.0023 * exp(-((height - 0.085) / 0.045) ** 4)
        y = min(y, cushion_limit)
        y *= 1 - 0.027 * sin(36 * height + 19 * x) * abs(c) ** 4
        points.append((x, y, height))
    return points


def fabric_uv(obj, rings, profile=None):
    width = len(rings[0])
    lengths = [[0.0, *np.cumsum([np.linalg.norm(np.subtract(a, b))
                                for a, b in zip(ring, ring[1:] + ring[:1])])] for ring in rings]
    for face in obj.data.polygons:
        for loop_id in face.loop_indices:
            vertex = obj.data.loops[loop_id].vertex_index
            row, column = divmod(vertex, width)
            uv = obj.data.uv_layers.active.data[loop_id].uv
            x, y, height = rings[row][column]
            if len(face.vertices) == width:
                uv[:] = (x / TILE_M, y / TILE_M)
            else:
                u = lengths[row][-1] if column == 0 and uv.x > 0.999 else lengths[row][column]
                v = profile[-1] if profile is not None and row == 0 and uv.y > 0.999 else height if profile is None else profile[row]
                uv[:] = (u / TILE_M, v / TILE_M)


def bottle_parts():
    knit = knit_material()
    seal = room_material('热水袋_赤褐橡胶胎与封口', (0.20, 0.082, 0.052), 0.68)
    cap_mat = room_material('热水袋_哑棕止滑旋塞', (0.105, 0.090, 0.076), 0.44)
    rings = [cover_cross_section(*measurements) for measurements in SECTION]
    outer = ring_surface('热水袋_可分离针织袋套', rings, [knit], caps=(True, False))
    fabric_uv(outer, rings)
    cover_shell = outer.modifiers.new('织物实厚', 'SOLIDIFY')
    cover_shell.thickness, cover_shell.offset = 0.0015, -1

    core_rings = [cover_cross_section(0.003 + h * 0.991, width - 0.0021, d - 0.0028, n)
                  for h, width, d, n in SECTION]
    cavity_rings = [cover_cross_section(0.006 + h * 0.972, width - 0.005, max(0.002, d - 0.0058), n)
                    for h, width, d, n in reversed(SECTION)]
    neck_transition = [[(r * cos(a), r * sin(a), z) for a in ANGLES]
                       for r, z in ((0.0125, 0.2548), (0.0109, 0.2548), (0.0105, 0.2524))]
    core = ring_surface('热水袋_独立橡胶内袋及内腔', [*core_rings, *neck_transition, *cavity_rings],
                        [seal], caps=(True, True))
    seam = tube('热水袋_侧边回缝', [*(row[64] for row in reversed(rings[1:])),
                (-0.054, 0, 0.001), (-0.034, 0, 0.0003), (0, 0, 0.0004), (0.034, 0, 0.0003),
                (0.054, 0, 0.001), *(row[0] for row in rings[1:])], 0.0011, knit, sides=10)
    collar_profile = ((0.0274, 0.0141, 0.2510), (0.0285, 0.0157, 0.2555),
                      (0.0280, 0.0162, 0.2640), (0.0283, 0.0170, 0.2720),
                      (0.0274, 0.0169, 0.2800), (0.0267, 0.0162, 0.2810),
                      (0.0237, 0.0142, 0.2804), (0.0229, 0.0135, 0.2760),
                      (0.0249, 0.0123, 0.2532))
    collar_rings = [[((w + 0.00058 * cos(32 * a)) * cos(a), (d + 0.00046 * cos(32 * a)) * sin(a), z)
                     for a in ANGLES] for w, d, z in collar_profile]
    collar = ring_surface('热水袋_罗纹织口', collar_rings, [knit], closed_rows=True)
    cuff_path = [0.0, *np.cumsum([np.linalg.norm(np.subtract(a, b))
                                for a, b in zip(collar_profile, collar_profile[1:] + collar_profile[:1])])]
    fabric_uv(collar, collar_rings, cuff_path)
    neck = turned('热水袋_实际贯通注水口', [(0.0108, 0.252), (0.0123, 0.252), (0.0127, 0.276),
                   (0.0131, 0.280), (0.0147, 0.2819), (0.0114, 0.2819), (0.0106, 0.279)], seal, hollow=True)
    stopper = turned('热水袋_旋塞与密封肩', [(0.0098, 0.266), (0.0112, 0.268), (0.0114, 0.279),
                     (0.0133, 0.281), (0.0173, 0.282), (0.0182, 0.283), (0.0182, 0.289),
                     (0.0172, 0.2905), (0.0143, LENGTH)], cap_mat)
    for vertex in stopper.data.vertices:
        x, y, z = vertex.co
        if 0.2828 < z < 0.2895:
            radius = (x * x + y * y) ** 0.5
            wave = 0.00052 * (1 if vertex.index % 2 == 0 else -1)
            vertex.co.x *= 1 + wave / radius
            vertex.co.y *= 1 + wave / radius
    parts = [outer, core, seam, collar, neck, stopper]
    lowest = max(point[1] for row in rings for point in row)
    align(parts, Matrix.Translation((0, -LENGTH / 2, lowest)) @ Matrix.Rotation(-pi / 2, 4, 'X'))
    return parts


def quilt_placement(anchor, parts, position, angle):
    quilt = anchor.instance_collection.all_objects[QUILT_MESH]
    graph = bpy.context.evaluated_depsgraph_get()
    blanket = quilt.evaluated_get(graph)
    mesh = blanket.to_mesh()
    matrix = anchor.matrix_world @ blanket.matrix_world
    tree = BVHTree.FromPolygons([matrix @ point.co for point in mesh.vertices], [face.vertices[:] for face in mesh.polygons])
    blanket.to_mesh_clear()
    rotation = Matrix.Rotation(angle, 4, 'Z')
    start = Vector((*position, 0))
    requires = []
    for part in parts:
        evaluated = part.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        for vertex in mesh.vertices:
            point = start + rotation @ (part.matrix_world @ vertex.co)
            if point.z > 0.025:
                continue
            hit, _, _, _ = tree.ray_cast(point + Vector((0, 0, 0.8)), Vector((0, 0, -1)), 0.8)
            if hit is None:
                raise ValueError('热水袋超出被面的可支撑区域')
            requires.append(hit.z - point.z)
        evaluated.to_mesh_clear()
    return (*position, max(requires) + 0.00005)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'entry-wall-calendar/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'quilt-hot-water-bottle/house.blend')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    bedding = scene.objects[BEDDING]
    position = (bedding.matrix_world @ Vector((-0.39, 1.43, 0))).xy
    parts = bottle_parts()
    angle = bedding.rotation_euler.z + 0.39
    origin = quilt_placement(bedding, parts, position, angle)
    place_new(ASSET, parts, origin, angle)
    x, y, z = origin
    scene_camera(scene, 'bedroom-knit-hot-water-bottle', (x + 0.40, y + 0.57, z + 0.48), (x, y, z + 0.015), 57)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    print('热水袋落位', tuple(round(axis, 6) for axis in origin))


if __name__ == '__main__':
    main()
