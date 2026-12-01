"""制作可分离针织套的热水袋，在主卧薄被验证平放接触。"""

import argparse
from math import atan, cos, exp, pi, radians, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_s003_baking_and_serving import align, turned
from build_s003_bedroom import BEDDING, QUILT_MESH, STAGES
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import tube
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, own_collection, place_new, room_material, write_asset_package
import texture_a019_study as pbr


ASSET = 'A290'
LENGTH, HALF_THICKNESS = 0.291, 0.0265
STITCHES = 64
STITCH_WIDTH_MM, COURSE_HEIGHT_MM = 3.1, 2.4
TILE_U, TILE_V = STITCHES * STITCH_WIDTH_MM / 1000, STITCHES * COURSE_HEIGHT_MM / 1000
ANGLES = [tau * i / 128 for i in range(128)]
# 剖面记录沿袋底向袋口的长度、半宽、半厚和截面圆滑程度。
SECTION = ((0, 0.055, 0.004, 0.88), (0.003, 0.066, 0.009, 0.76), (0.009, 0.077, 0.015, 0.68),
           (0.020, 0.085, 0.021, 0.62), (0.037, 0.089, 0.024, 0.59), (0.058, 0.091, 0.0262, 0.57),
           (0.087, 0.0908, 0.0265, 0.58), (0.116, 0.0907, 0.0258, 0.57),
           (0.146, 0.0902, 0.0248, 0.57), (0.175, 0.0897, 0.0235, 0.58),
           (0.198, 0.0876, 0.0218, 0.60), (0.215, 0.081, 0.0196, 0.64),
           (0.229, 0.069, 0.0168, 0.71), (0.240, 0.050, 0.0145, 0.81),
           (0.247, 0.034, 0.0137, 0.89), (0.253, 0.0278, 0.0142, 0.95))


def knit_material(output):
    oat = (0.62, 0.553, 0.438)
    knit = room_material('热水袋_燕麦棉毛平针织物', oat, 0.83)
    size = pbr.RESOLUTION
    # 整根纱连续绕成针圈，针脚交会处以高低区分前后行。
    path = np.array(((-.50, .12, .09), (-.34, .11, .10), (-.21, .23, .14), (-.26, .48, .28),
                     (-.33, .79, .39), (-.23, 1.03, .34), (0., 1.13, .25), (.23, 1.03, .34),
                     (.33, .79, .39), (.26, .48, .28), (.21, .23, .14), (.34, .11, .10), (.50, .12, .09)))
    path *= np.array((STITCH_WIDTH_MM, COURSE_HEIGHT_MM, 1.))
    shift = (STITCH_WIDTH_MM, 0, 0)
    previous = np.vstack((path[-2] - shift, path[:-2]))
    following = np.vstack((path[2:], path[1] + shift))
    curve = []
    for a, b, c, d in zip(previous, path[:-1], path[1:], following):
        for t in (0., .25, .5, .75):
            curve.append(b + .5 * ((-a + c) * t + (2*a - 5*b + 4*c - d) * t**2
                                    + (-a + 3*b - 3*c + d) * t**3))
    curve.append(path[-1])
    texels = size // STITCHES
    cell = np.arange(texels, dtype=np.float32) / texels
    x = (cell[None, :] - .5) * STITCH_WIDTH_MM
    y = cell[:, None] * COURSE_HEIGHT_MM
    height = np.full((texels, texels), .13, dtype=np.float32)
    radius = .43
    for row in (-1, 0, 1):
        for column in (-1, 0, 1):
            stitch_x, stitch_y = x - STITCH_WIDTH_MM * column, y - COURSE_HEIGHT_MM * row
            for start, end in zip(curve, curve[1:]):
                dx, dy, dz = end - start
                offset_x, offset_y = stitch_x - start[0], stitch_y - start[1]
                t = np.clip((offset_x * dx + offset_y * dy) / (dx*dx + dy*dy), 0, 1)
                distance_sq = (offset_x - t * dx)**2 + (offset_y - t * dy)**2
                cap = np.sqrt(np.maximum(0, radius**2 - distance_sq))
                surface = np.where(distance_sq < radius**2, start[2] + t * dz + cap, 0.)
                height = np.maximum(height, surface)
    height = np.tile(height, (STITCHES, STITCHES))
    rng = np.random.default_rng(290)
    fibers = rng.standard_normal((size, size), dtype=np.float32)
    fibers = (fibers + np.roll(fibers, 1, axis=0) + np.roll(fibers, 2, axis=0)) / 3
    relief = height + .029 * fibers
    knitted_color = (.83 + .23 * relief)[:, :, None] * np.asarray(oat, dtype=np.float32)
    physical = .00054 * relief
    dx = (np.roll(physical, -1, 1) - np.roll(physical, 1, 1)) / (2 * TILE_U / size)
    dy = (np.roll(physical, -1, 0) - np.roll(physical, 1, 0)) / (2 * TILE_V / size)
    tangent_normal = np.stack((-dx, -dy, np.ones_like(dx)), axis=-1)
    tangent_normal /= np.linalg.norm(tangent_normal, axis=-1, keepdims=True)
    maps = {channel: pbr.save_image(f'knit_{channel}', image, channel != 'BaseColor', output=output, pack=True)
            for channel, image in (('BaseColor', knitted_color), ('Roughness', 0.85 - 0.07 * relief),
                                   ('Metallic', np.zeros_like(relief)), ('Normal', 0.5 + 0.5 * tangent_normal))}
    pbr.connect_maps(knit, maps)
    nodes = knit.node_tree.nodes
    next(node for node in nodes if node.type == 'NORMAL_MAP').inputs['Strength'].default_value = .73
    shader = nodes['Principled BSDF']
    shader.inputs['Sheen Weight'].default_value = 0.23
    shader.inputs['Specular IOR Level'].default_value = 0.29
    return knit


def cover_cross_section(height, width, depth, exponent, *, cloth=False):
    points = []
    for angle in ANGLES:
        c, s = cos(angle), sin(angle)
        x = width * np.copysign(abs(c) ** exponent, c)
        y = depth * np.copysign(abs(s) ** exponent, s)
        # 平放后水向下方和袋腹扩散，织物在颈肩处向束口收量。
        body = exp(-((height - .106) / .094)**4)
        y += .0034 * body * max(0, -s)**2 * (x / .091 - .32)
        cushion_limit = HALF_THICKNESS - .0021 + .0014 * min(1, (x / .065)**2)
        y = min(y, cushion_limit)
        if cloth and s < 0:
            shoulder = exp(-((height - .213) / .028)**2)
            fold = (exp(-((x + .029 + .37 * (.213 - height)) / .012)**2)
                    - .70 * exp(-((x + .015 + .37 * (.213 - height)) / .014)**2))
            y -= .0038 * shoulder * fold * s**2
        points.append((x + .002 * body, y, height))
    return points


def body_sections():
    samples = np.asarray(SECTION)
    heights = samples[:, 0]
    values = samples[:, 1:]
    slopes = np.gradient(values, heights, axis=0)
    for index, (a, b) in enumerate(zip(heights, heights[1:])):
        span = b - a
        steps = max(3, int(span / .003))
        for step in range(steps):
            t = step / steps
            shape = ((2*t**3 - 3*t**2 + 1) * values[index] + (t**3 - 2*t**2 + t) * span * slopes[index]
                     + (-2*t**3 + 3*t**2) * values[index + 1] + (t**3 - t**2) * span * slopes[index + 1])
            yield a + t * span, *shape
    yield SECTION[-1]


def fabric_uv(obj, rings, profile=None):
    width = len(rings[0])
    lengths = [[0.0, *np.cumsum([np.linalg.norm(np.subtract(a, b))
                                for a, b in zip(ring, ring[1:] + ring[:1])])] for ring in rings]
    for face in obj.data.polygons:
        front = face.index % width >= width // 2
        for loop_id in face.loop_indices:
            vertex = obj.data.loops[loop_id].vertex_index
            row, column = divmod(vertex, width)
            uv = obj.data.uv_layers.active.data[loop_id].uv
            x, y, height = rings[row][column]
            if len(face.vertices) == width:
                uv[:] = (x / TILE_U, y / TILE_V)
            else:
                arc = lengths[row][-1] if column == 0 and uv.x > .999 else lengths[row][column]
                if profile is None:
                    # 针柱沿袋长，两片织物从各自中央向侧缝量弧长。
                    mid = 3 * width // 4 if front else width // 4
                    u, v = arc - lengths[row][mid], height
                else:
                    u = arc
                    v = profile[-1] if row == 0 and uv.y > .999 else profile[row]
                uv[:] = (u / TILE_U, v / TILE_V)


def bottle_parts(output):
    knit = knit_material(output)
    seal = room_material('热水袋_赤褐橡胶胎与封口', (0.20, 0.082, 0.052), 0.68)
    cap_mat = room_material('热水袋_哑棕止滑旋塞', (0.105, 0.090, 0.076), 0.44)
    sections = tuple(body_sections())
    rings = [cover_cross_section(*measurements, cloth=True) for measurements in sections]
    outer = ring_surface('热水袋_可分离针织袋套', rings, [knit], caps=(True, False))
    fabric_uv(outer, rings)
    cover_shell = outer.modifiers.new('织物实厚', 'SOLIDIFY')
    cover_shell.thickness, cover_shell.offset = 0.0015, -1

    core_rings = [cover_cross_section(.003 + h * .991, width - .0021, d - .0035, n)
                  for h, width, d, n in sections]
    cavity_rings = [cover_cross_section(.006 + h * .972, width - .005, max(.002, d - .0065), n)
                    for h, width, d, n in reversed(sections)]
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
    start = Vector((*position, 0))
    up = Vector((0, 0, 1))

    def surface_height(point):
        hit, _, _, _ = tree.ray_cast(point + .8 * up, -up, .8)
        if hit is None:
            raise ValueError('热水袋超出被面的可支撑区域')
        return hit.z

    yaw = Matrix.Rotation(angle, 3, 'Z')
    samples = [(x, y) for x in (-.042, 0., .042) for y in (-.083, -.048, -.013)]
    heights = [surface_height(start + yaw @ Vector((x, y, 0))) for x, y in samples]
    sx, sy, _ = np.linalg.lstsq([(x, y, 1.) for x, y in samples], heights, rcond=None)[0]
    max_tilt = radians(5)
    rotation = Euler((max(-max_tilt, min(max_tilt, atan(sy))),
                      max(-max_tilt, min(max_tilt, -atan(sx))), angle), 'XYZ')
    matrix = rotation.to_matrix()
    requires = []
    for part in parts:
        evaluated = part.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        for vertex in mesh.vertices:
            point = start + matrix @ (part.matrix_world @ vertex.co)
            if point.z < .025:
                requires.append(surface_height(point) - point.z)
        evaluated.to_mesh_clear()
    seat = max(requires) + .00005
    contacts = sum(seat - needed < .001 for needed in requires)
    print(f'被面承托：最低净空 {(seat - max(requires)) * 1000:.3f} mm，{contacts} 个下部顶点距被面不足 1 mm。')
    return (*position, seat), rotation


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'entry-wall-calendar/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'quilt-hot-water-bottle/house.blend')
    parser.add_argument('--candidate', type=Path, help='在正式库外生成热水袋候选')
    parser.add_argument('--fit-existing', action='store_true', help='保留住宅内既有热水袋的平面位置和镜头')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    folder = args.candidate.resolve() if args.candidate else None
    if folder:
        if folder.name != ASSET or folder.is_relative_to(LIBRARY):
            parser.error(f'请在正式资产库之外指定 {ASSET} 候选目录')
    if folder and not args.fit_existing:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(ASSET, bottle_parts(folder), (0, 0, 0)), folder)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    bedding = scene.objects[BEDDING]
    if args.fit_existing:
        bottle = scene.objects[ASSET]
        if folder:
            with bpy.data.libraries.load(str(folder / f'{ASSET}.blend'), link=True) as (_, loaded):
                loaded.collections = [ASSET]
            bottle.instance_collection = loaded.collections[0]
        bpy.context.view_layer.update()
        parts = [part for part in bottle.instance_collection.all_objects if part.type == 'MESH']
        origin, rotation = quilt_placement(bedding, parts, bottle.location.xy, bottle.rotation_euler.z)
        bottle.location, bottle.rotation_euler = origin, rotation
    else:
        position = (bedding.matrix_world @ Vector((-0.39, 1.43, 0))).xy
        parts = bottle_parts(LIBRARY / ASSET)
        angle = bedding.rotation_euler.z + 0.39
        origin, rotation = quilt_placement(bedding, parts, position, angle)
        place_new(ASSET, parts, origin, angle)
        scene.objects[ASSET].rotation_euler = rotation
        x, y, z = origin
        scene_camera(scene, 'bedroom-knit-hot-water-bottle', (x + 0.40, y + 0.57, z + 0.48), (x, y, z + 0.015), 57)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    print('热水袋落位', tuple(round(axis, 6) for axis in origin))


if __name__ == '__main__':
    main()
