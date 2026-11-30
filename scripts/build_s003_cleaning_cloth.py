"""以一张连续的蜂巢棉裁片制作折放家政清洁布。"""

from functools import partial
from math import cos, exp, pi, sin, tau
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
from mathutils import Matrix, Vector
import numpy as np

from build_s003_kitchen_everyday import tube
from build_s003_cooktop import scene_camera
from build_s003_living import mesh_object, room_material
from build_s003_utility import CABINET
from refine_bedroom_bedding import boundary
from texture_a019_study import RESOLUTION, save_image


BODY, STITCH = "清洁布_一体蜂巢棉裁片", "清洁布_连续包缝棉线"
WORKTOP = "家政柜_连续折叠台面"
CLEANING_VIEW = "utility-cleaning-cloth"
CLEANING_SPOT = (.557, .225)
SIZE, THICKNESS = .300, .00165
HEM, CELL, FOLD = .0058, .00315, .143
RADIUS, CONTACT = .0023, .00015
TILE = CELL * 10


def fabric_frame(x, s):
    # 以裁片弧长定位折脊，受压的上层逐渐落到下层，布面两端保留错边。
    start = SIZE / 4 + .033 * x
    base = CONTACT + THICKNESS / 2
    if s <= FOLD:
        return Vector((x, start + s - FOLD, base)), Vector((0, 0, 1))
    turn = s - FOLD
    if turn < pi * RADIUS:
        angle = turn / RADIUS
        return (Vector((x, start + RADIUS * sin(angle), base + RADIUS * (1 - cos(angle)))),
                Vector((0, -sin(angle), cos(angle))))
    run = turn - pi * RADIUS
    resting = THICKNESS + .00023
    relaxed = (2 * RADIUS - resting) * exp(-(run / .027)**2)
    # 离开下层的短布边失去支承，包缝收拢使两角稍微上翻。
    lip = max(0, (s - SIZE + .016) / .016)
    curl = .00085 + .00080 * (2 * x / SIZE)**4
    gap = resting + relaxed + curl * lip**2
    # 取两层间距的导数，使回折段法线随接触收敛。
    slope = -2 * run / .027**2 * relaxed + 2 * curl * lip / .016
    return (Vector((x, start - run, base + gap)), Vector((0, -slope, -1)).normalized())


def half_thickness(x, s):
    edge = min(SIZE / 2 - abs(x), s, SIZE - s)
    return THICKNESS / 2 - .00048 * max(0, 1 - edge / HEM)**2


def cotton_materials(folder):
    pack = partial(save_image, output=folder, pack=True)
    repeat = np.arange(RESOLUTION, dtype=np.float32) / RESOLUTION * (TILE / CELL)
    wall = ((1 + np.cos(tau * repeat)) * .5)**2.6
    cross = np.maximum(wall[:, None], wall[None, :])
    thread = 6 * repeat
    yarn = np.floor(thread + .5).astype(np.int32)
    crest = np.sqrt(np.maximum(0, 1 - ((thread - yarn) / .495)**2))
    wave = np.cos(pi * thread)
    parity = 1 - 2 * (yarn % 2)
    warp = crest[None, :] * (.000102 + .000041 * parity[None, :] * wave[:, None])
    weft = crest[:, None] * (.000102 - .000041 * parity[:, None] * wave[None, :])
    interlace = np.maximum(warp, weft)
    height = .000235 * cross + interlace
    step = 2 * TILE / RESOLUTION
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) / step
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) / step
    normal = np.stack((-dx, -dy, np.ones_like(height)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    dye = np.asarray((.245, .362, .337), dtype=np.float32)
    brightness = .89 + .066 * cross + .074 * interlace / .000143
    maps = (
        ("Base Color", pack("A143_蜂巢棉_BaseColor", brightness[:, :, None] * dye, False)),
        ("Roughness", pack("A143_蜂巢棉_Roughness", .84 - .07 * cross, True)),
        ("Normal", pack("A143_蜂巢棉_Normal", .5 + .5 * normal, True)),
    )
    cotton = room_material("清洁布_水青蜂巢棉", tuple(dye), .82)
    nodes, links = cotton.node_tree.nodes, cotton.node_tree.links
    shader = nodes["Principled BSDF"]
    shader.inputs["Sheen Weight"].default_value = .22
    shader.inputs["Specular IOR Level"].default_value = .24
    for socket, image in maps:
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = image
        value = tex.outputs["Color"]
        if socket == "Normal":
            tangent = nodes.new("ShaderNodeNormalMap")
            tangent.inputs["Strength"].default_value = .63
            links.new(value, tangent.inputs["Color"])
            value = tangent.outputs["Normal"]
        links.new(value, shader.inputs[socket])
    hem = room_material("清洁布_压实针织边", (.225, .329, .312), .83)
    thread = room_material("清洁布_包缝棉线", (.209, .305, .292), .84)
    return cotton, hem, thread


def cut_body(cotton, hem):
    xs = sorted({SIZE * (i / 60 - .5) for i in range(61)} | {-SIZE / 2 + HEM, SIZE / 2 - HEM})
    fold_end = FOLD + pi * RADIUS
    ss = sorted({round(i * SIZE / 70, 8) for i in range(71)}
                | {round(FOLD + i / 18 * (fold_end - FOLD), 8) for i in range(19)}
                | {HEM, SIZE - HEM})
    cloth, lining, uv = [], [], []
    for s in ss:
        for x in xs:
            point, normal = fabric_frame(x, s)
            thickness = half_thickness(x, s)
            cloth.append(point + normal * thickness)
            lining.append(point - normal * thickness)
            uv.append(((x + SIZE / 2) / TILE, s / TILE))
    columns, rows = len(xs), len(ss)
    count = len(cloth)
    quads, materials = [], []
    for row in range(rows - 1):
        for column in range(columns - 1):
            first = row * columns + column
            quad = (first, first + 1, first + 1 + columns, first + columns)
            quads.extend((quad, tuple(i + count for i in reversed(quad))))
            middle_x = (xs[column] + xs[column + 1]) / 2
            length = (ss[row] + ss[row + 1]) / 2
            edge = min(SIZE / 2 - abs(middle_x), length, SIZE - length)
            materials.extend((int(edge < HEM),) * 2)
    perimeter = boundary(columns, rows)
    for first, following in zip(perimeter, perimeter[1:] + perimeter[:1], strict=True):
        quads.append((following, first, first + count, following + count))
        materials.append(1)
    body = mesh_object(BODY, cloth + lining, quads, [cotton, hem])
    fabric_uv = body.data.uv_layers.new(name="方巾原裁片")
    for face, slot in zip(body.data.polygons, materials, strict=True):
        face.material_index = slot
        face.use_smooth = True
        for loop in face.loop_indices:
            index = body.data.loops[loop].vertex_index
            fabric_uv.data[loop].uv = uv[index % count]
    return body


def overlock(thread):
    half = SIZE / 2
    pitch = .0023
    steps = round(SIZE / pitch)
    strips = []
    for vertical, sign in ((False, -1), (True, 1), (False, 1), (True, -1)):
        path = []
        for index in range(steps):
            for advance, inset, lift in ((.12, .0017, 1), (.37, -.00004, .61),
                                         (.59, -.00007, 0), (.76, .00028, -.70),
                                         (.87, .0017, -1), (.97, .0011, 0)):
                along = min(SIZE - .00015, SIZE * (index + advance) / steps)
                x, s = (sign * (half - inset), along) if vertical else (
                    along - half, inset if sign < 0 else SIZE - inset)
                p, normal = fabric_frame(x, s)
                p += normal * (half_thickness(x, s) + .00009) * lift
                path.append(p)
        strips.append(tube(STITCH, path, .00010, thread, sides=5))
    bpy.ops.object.select_all(action="DESELECT")
    for part in strips:
        part.select_set(True)
    bpy.context.view_layer.objects.active = strips[0]
    bpy.ops.object.join()
    return strips[0]


def cleaning_cloth():
    with TemporaryDirectory(prefix="house-cleaning-cotton-pbr-") as folder:
        fabric, edge, thread = cotton_materials(Path(folder))
    return [cut_body(fabric, edge), overlock(thread)]


def worktop_pose(scene):
    cabinet = scene.objects[CABINET]
    collection = cabinet.instance_collection
    worktop = collection.all_objects[WORKTOP]
    pose = cabinet.matrix_world @ Matrix.Translation(-collection.instance_offset)
    slab = pose @ worktop.matrix_world
    top = max((slab @ Vector(corner)).z for corner in worktop.bound_box)
    point = pose @ Vector((*CLEANING_SPOT, 0))
    point.z = top
    return worktop, slab, Matrix.Translation(point)


def cleaning_view(scene, center):
    position = center + Vector((.31, .37, .25))
    target = center + Vector((0, 0, .002))
    camera = scene.objects.get(CLEANING_VIEW)
    if camera is None:
        return scene_camera(scene, CLEANING_VIEW, position, target, 50)
    camera.location = position
    camera.rotation_euler = (target - position).to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = 50
    return camera
