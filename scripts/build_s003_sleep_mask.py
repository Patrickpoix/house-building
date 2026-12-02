"""制作安放于床头柜内的遮光眼罩，可独立链接和追加。"""

import argparse
from bisect import bisect_right
from math import atan2, cos, exp, pi, sin, sqrt, tau
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import interpolate_bezier

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_baking_and_serving import align, rounded_outline
from build_s003_bedroom import STAGES
from build_s003_cooktop import scene_camera
from build_s003_home_essentials import top_of
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, mesh_object, own_collection, place_new, room_material, write_asset_package
from texture_s003_plain_weave import TILE, plain_weave_materials


ASSET = 'A288'
STRAP_WIDTH = 0.018
STRAP_HALF_THICKNESS = 0.00060
STRAP_EDGE_RADIUS = 0.00024
FACE_TILE = TILE * .72
BINDING_TILE = TILE * .64
STRAP_TILE = TILE * .74


def sampled_path(segments, points_per_segment):
    points = []
    for p0, h0, h1, p1 in segments:
        points.extend(interpolate_bezier(Vector(p0), Vector(h0), Vector(h1), Vector(p1), points_per_segment)[:-1])
    return [*points, Vector(segments[-1][-1])]


def mask_outline():
    side = sampled_path((
        ((0, 0.039), (0.025, 0.039), (0.044, 0.048), (0.070, 0.046)),
        ((0.070, 0.046), (0.088, 0.045), (0.100, 0.035), (0.104, 0.018)),
        ((0.104, 0.018), (0.109, 0.002), (0.105, -0.014), (0.096, -0.027)),
        ((0.096, -0.027), (0.088, -0.040), (0.074, -0.047), (0.056, -0.047)),
        ((0.056, -0.047), (0.034, -0.047), (0.020, -0.046), (0.013, -0.036)),
        ((0.013, -0.036), (0.009, -0.031), (0.008, -0.025), (0, -0.025)),
    ), 21)
    return list(reversed([*side, *(Vector((-p.x, p.y)) for p in side[-2:0:-1])]))


def padded_point(outline_point, draft, face, edges):
    x, y = outline_point * draft
    rim = 0.008 + 0.0019 * (abs(x) / 0.105) ** 2 + 0.00045 * sin(46 * x - 29 * y)
    if face == 0:
        return Vector((x, y, rim))
    starts, tangents, lengths = edges
    sample = (x, y) - starts
    projection = np.clip(np.einsum('ij,ij->i', sample, tangents) / lengths, 0., 1.)
    deltas = sample - tangents*projection[:, None]
    distance = sqrt(float(np.min(np.einsum('ij,ij->i', deltas, deltas))))
    # 夹棉的厚度沿实际裁片外缘收薄，鼻口的凹线不延伸到两片中央。
    loft = 1 - exp(-(distance / .0105)**1.35)
    if face > 0:
        crown = 0.0099 + 0.0061 * exp(-((abs(x) - 0.047) / 0.033) ** 2 - ((y + .002) / 0.041) ** 2)
        # 两端回缝牵住罩布，夹层填料在贴近边带处渐薄。
        pull = exp(-((abs(x) - .085) / .020)**2 - ((y - .009) / .011)**2)
        z = rim + loft * (crown - .00115*pull)
    else:
        cheek = exp(-((abs(x) - 0.048) / 0.046) ** 2 - ((y + 0.011) / 0.036) ** 2)
        z = rim - loft * (0.0063 + 0.0046 * cheek)
    return Vector((x, y, z))


def seam_piping(outline, lift, material, edges):
    points = [padded_point(p, 1, 0, edges) + Vector((0, 0, lift)) for p in outline]
    perimeter = [0.0]
    for a, b in zip(points, points[1:] + points[:1]):
        perimeter.append(perimeter[-1] + (b - a).length)
    rings = []
    for i, p in enumerate(points):
        tangent = (points[(i + 1) % len(points)] - points[i - 1]).normalized()
        outward = tangent.cross(Vector((0, 0, 1))).normalized()
        # 先沿切向绕边，再构造包绳截面，鼻梁凹口也保持连续。
        rings.append([p + 0.00134 * (outward * cos(tau * j / 12) + Vector((0, 0, -sin(tau * j / 12))))
                      for j in range(12)])
    pipe = ring_surface('眼罩_连续织物滚边', rings, [material], closed_rows=True)
    for loop in pipe.data.loops:
        uv = pipe.data.uv_layers.active.data[loop.index].uv
        row = len(points) if uv.y > 0.9999 else loop.vertex_index // 12
        uv.x *= tau * .00134 / BINDING_TILE
        uv.y = perimeter[row] / BINDING_TILE
    return pipe


def top_stitches(outline, shell, material):
    up = Vector((0., 0., 1.))
    path = []
    for i, point in enumerate(outline):
        tangent = (outline[(i + 1) % len(outline)] - outline[i - 1]).normalized()
        path.append(point + .00235 * Vector((-tangent.y, tangent.x)))
    path.append(path[0])
    arc = [0.0]
    for a, b in zip(path, path[1:]):
        arc.append(arc[-1] + (b - a).length)

    surface = BVHTree.FromPolygons([vertex.co for vertex in shell.data.vertices],
                                   [face.vertices[:] for face in shell.data.polygons])

    def on_cloth(distance):
        i = bisect_right(arc, distance) - 1
        x, y = path[i].lerp(path[i + 1], (distance - arc[i]) / (arc[i + 1] - arc[i]))
        hit, _, _, _ = surface.ray_cast(Vector((x, y, .05)), -up, .05)
        if hit is None:
            raise ValueError(f'眼罩针路找不到面布，弧长 {distance:.4f} m')
        return hit

    vertices, faces = [], []
    stitches = round(arc[-1] / 0.00205)
    for index in range(stitches):
        d = arc[-1] * (index + 0.10) / stitches
        first, last = on_cloth(d), on_cloth(d + 0.00124)
        cross = (last - first).cross(up).normalized()
        offset = len(vertices)
        middle = on_cloth(d + .00062)
        for center, height, radius in ((first, -.00005, .000064), (middle, .000095, .000091),
                                       (last, -.00005, .000064)):
            for j in range(6):
                angle = tau * j / 6
                vertices.append(center + radius*cos(angle)*cross + (height + radius*sin(angle))*up)
        for row in range(2):
            start = offset + row * 6
            for col in range(6):
                nxt = (col + 1) % 6
                faces.append((start + col, start + nxt, start + 6 + nxt, start + 6 + col))
        faces.extend((tuple(offset + i for i in reversed(range(6))),
                      tuple(offset + i for i in range(12, 18))))
    part = mesh_object('眼罩_间断面缝走线', vertices, faces, [material])
    uv = part.data.uv_layers.new(name='车线UV')
    for loop in part.data.loops:
        x, y, _ = vertices[loop.vertex_index]
        uv.data[loop.index].uv = (0.5 + x / 0.21, 0.5 + y / 0.095)
    return part


def ribbon(path, material):
    half_width = STRAP_WIDTH / 2
    half_thickness = STRAP_HALF_THICKNESS
    edge = STRAP_EDGE_RADIUS
    profile = ((-half_width + edge, half_thickness), (half_width - edge, half_thickness),
               (half_width, half_thickness - edge), (half_width, -half_thickness + edge),
               (half_width - edge, -half_thickness), (-half_width + edge, -half_thickness),
               (-half_width, -half_thickness + edge), (-half_width, half_thickness - edge))
    track = [0.0]
    for a, b in zip(path, path[1:]):
        track.append(track[-1] + (b - a).length)
    texture_u = [0.0]
    for a, b in zip(profile, profile[1:] + profile[:1]):
        texture_u.append(texture_u[-1] + Vector((b[0] - a[0], b[1] - a[1])).length / STRAP_TILE)
    rings = []
    for point, cross, up in path_frames(path):
        rings.append([point + cross * u + up * h for u, h in profile])
    band = ring_surface('眼罩_连续弹力带与回穿段', rings, [material], caps=(True, True))
    columns = len(profile)
    sides = (len(path) - 1) * columns
    for face in band.data.polygons:
        for loop in face.loop_indices:
            row, col = divmod(band.data.loops[loop].vertex_index, columns)
            u, v = texture_u[col], track[row] / STRAP_TILE
            if face.index >= sides:
                u, v = profile[col][0] / STRAP_TILE + .5, v + profile[col][1] / STRAP_TILE
            elif face.index % columns == columns - 1 and col == 0:
                u = texture_u[-1]
            band.data.uv_layers.active.data[loop].uv = (u, v)
    return band


def path_frames(path):
    cross = Vector((1, 0, 0))
    for i, point in enumerate(path):
        tangent = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        # 回折时保留截面的左右方向，厚度方向沿弯折翻转。
        projected = tangent.cross(Vector((0, 0, 1)))
        if projected.length > 0.001:
            cross = projected.normalized() if i == 0 or projected.dot(cross) > 0 else -projected.normalized()
        yield point, cross, cross.cross(tangent)


def elastic_strap(material, engineering_plastic, end_height):
    path = sampled_path((
        ((-0.101, 0.012, end_height), (-0.116, 0.024, 0.009), (-0.116, 0.051, 0.004), (-0.101, 0.074, 0.0022)),
        ((-0.101, 0.074, 0.0022), (-0.083, 0.104, 0.0012), (-0.062, 0.119, 0.0012), (-0.036, 0.119, 0.0012)),
        ((-0.036, 0.119, 0.0012), (-0.013, 0.119, 0.0012), (0.012, 0.112, 0.0012), (0.034, 0.111, 0.0018)),
        ((0.034, 0.111, 0.0018), (0.060, 0.109, 0.0018), (0.081, 0.105, 0.0022), (0.095, 0.086, 0.0042)),
        ((0.095, 0.086, 0.0042), (0.108, 0.067, 0.0046), (0.120, 0.039, 0.011), (0.101, 0.011, end_height)),
    ), 27)
    slider_index = 107
    axis = path[slider_index + 1] - path[slider_index - 1]
    axis.z = 0
    axis.normalize()
    origin = path[slider_index].copy()
    side = Vector((axis.y, -axis.x, 0))
    for index in range(slider_index - 6, slider_index + 7):
        p = path[index]
        near = (p - origin).dot(axis)
        p.z += exp(-(near / 0.009) ** 4) * (origin.z - 0.00325 - p.z)
        p.z += 0.00555 * exp(-(near / 0.0029) ** 2)
    # 末端绕右侧的织带连接折返。回带在外横档下方并行，尾部固定在中档下。
    tip = path[-1].copy()
    tangent = (tip - path[-2]).normalized()
    tangent.z = 0
    tangent.normalize()
    radius = 0.00084
    up = Vector((0, 0, radius))
    turn = [tip + tangent * (radius * sin(pi * j / 12)) + up * (1 - cos(pi * j / 12))
            for j in range(1, 13)]
    returned = []
    for index in range(len(path) - 2, slider_index - 1, -1):
        p = path[index].copy()
        along = max(0.0, (p - origin).dot(axis))
        p.z -= 0.00555 * exp(-(along / 0.0029) ** 2)
        p.z += 2 * radius - 0.0011 * exp(-(along / 0.009) ** 4)
        returned.append(p)
    band = ribbon([*path, *turn, *returned], material)
    profile = ((0.0245, 0.0145, 0.0033, -0.00105), (0.0250, 0.0150, 0.0035, 0.00010),
               (0.0240, 0.0142, 0.0033, 0.00130), (0.0200, 0.0102, 0.0019, 0.00130),
               (0.0193, 0.0095, 0.00175, 0.00060), (0.0193, 0.0095, 0.00175, -0.00085),
               (0.0200, 0.0102, 0.0019, -0.00120))
    buckle = ring_surface('眼罩_双孔调节扣外框', [[(x, y, z) for x, y in rounded_outline(w, d, r)]
                                               for w, d, r, z in profile], [engineering_plastic], closed_rows=True)
    divider = rounded_box('眼罩_调节扣穿带中档', (0, 0, 0.0002), (0.021, 0.0029, 0.0022),
                          0.00082, engineering_plastic)
    origin += side * 0.00015
    align([buckle, divider], Matrix.Translation(origin) @ Matrix.Rotation(atan2(-axis.x, axis.y), 4, 'Z'))
    return [band, buckle, divider]


def sleep_mask():
    with TemporaryDirectory(prefix='house-sleep-mask-weave-') as source:
        front, bound = plain_weave_materials(Path(source), ASSET + '_斜纹', '眼罩', (
            ('墨蓝细织罩布', (.052, .079, .123), (.046, .067, .101)),
            ('深蓝斜裁滚边', (.030, .044, .072), (.026, .039, .063)),
        ), twill=True)
        inside, elastic = plain_weave_materials(Path(source), ASSET + '_平织', '眼罩', (
            ('贴面靛灰棉衬', (.066, .082, .118), (.056, .071, .109)),
            ('石炭色弹力织带', (.032, .036, .044), (.026, .030, .037)),
        ))
    plastic = room_material('眼罩_消光尼龙调节扣', (0.025, 0.029, 0.031), 0.49)
    thread = room_material('眼罩_蓝灰涤棉线', (0.077, 0.108, 0.154), 0.82)
    for mat, sheen, tint in ((front, .14, (.20, .27, .38)), (inside, .20, (.23, .30, .42)),
                             (bound, .11, (.16, .21, .31)), (elastic, .10, (.13, .15, .19))):
        shader = mat.node_tree.nodes['Principled BSDF']
        shader.inputs['Sheen Weight'].default_value = sheen
        shader.inputs['Sheen Tint'].default_value = (*tint, 1.)
        shader.inputs['Specular IOR Level'].default_value = 0.32
    outline = mask_outline()
    starts = np.asarray([point[:] for point in outline])
    tangents = np.roll(starts, -1, axis=0) - starts
    edges = starts, tangents, np.einsum('ij,ij->i', tangents, tangents)
    draft = (0.045, 0.12, 0.23, 0.35, 0.47, 0.59, 0.70, 0.79, 0.87, 0.925, 0.962, 0.987)
    back = [[padded_point(p, length, -1, edges) for p in outline] for length in draft]
    padding = [[padded_point(p, 1, 0, edges) for p in outline]]
    outside = [[padded_point(p, length, 1, edges) for p in outline] for length in reversed(draft)]
    lift = -min(p.z for row in back for p in row)
    rings = [[p + Vector((0, 0, lift)) for p in row] for row in [*back, *padding, *outside]]
    shell = ring_surface('眼罩_双层夹棉罩片', rings, [inside, front], caps=(True, True))
    for polygon in shell.data.polygons:
        polygon.use_smooth = True
        polygon.material_index = int(polygon.index // len(outline) >= len(back) and polygon.index != len(shell.data.polygons) - 2)
        for loop in polygon.loop_indices:
            x, y, _ = shell.data.vertices[shell.data.loops[loop].vertex_index].co
            shell.data.uv_layers.active.data[loop].uv = (x / FACE_TILE, y / FACE_TILE)
    tabs = []
    for side in (-1, 1):
        foot = rounded_box('眼罩_织带回缝加固片', (side * 0.098, 0.009, 0.006 + lift),
                           (0.018, 0.0212, 0.0024), 0.0011, bound)
        foot.rotation_euler.z = side * 0.09
        tabs.append(foot)
    return [shell, seam_piping(outline, lift, bound, edges), top_stitches(outline, shell, thread), *tabs,
            *elastic_strap(elastic, plastic, 0.0066 + lift)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'household-tools/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'bedside-sleep-mask/house.blend')
    parser.add_argument('--candidate', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.candidate:
        folder = args.candidate.resolve()
        if folder.name != ASSET or folder.is_relative_to(LIBRARY):
            parser.error(f'请指定正式资产库之外的 {ASSET} 候选目录')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(ASSET, sleep_mask(), Vector((0., 0., 0.))), folder)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    nightstand = scene.objects['A112']
    z = top_of(nightstand, nightstand.instance_collection.all_objects['床头柜_下层板'])
    place_new(ASSET, sleep_mask(), (0.459, 0.777, z), -3.04)
    scene_camera(scene, 'bedroom-ink-sleep-mask', (0.548, 1.167, z + 0.117), (0.459, 0.749, z + 0.015), 47)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
