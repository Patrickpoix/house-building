"""制作隐藏墙座、开放换卷杆及连续卷绕的双层纸。"""

from math import cos, pi, sin, tau
from pathlib import Path
from tempfile import TemporaryDirectory

import bmesh
import bpy
import numpy as np
from mathutils import Vector

from build_a019_study import rounded_box
from build_s003_bookshelf_study import drill
from build_s003_dining import rounded_rectangle
from build_s003_kitchen_everyday import tube
from build_s003_lived_in import ring_surface
from build_s003_living import room_material
from build_s003_reusable_openings import cut_mortise, parent_parts
from build_s003_sink_tap import turning
from texture_a019_study import RESOLUTION, save_image


PAPER = "A159"
ROLL, CORE = "卷纸_连续双层压花纸卷与垂尾", "卷纸_螺旋复合牛皮纸内芯"
ROLL_AXIS = "卷纸_换卷取放轴"
ARM, END = "卷纸架_一体弯制换卷杆", "卷纸架_防脱车削端钮"
PLATE, COVER, LOCK = "卷纸架_双孔隐藏钢座", "卷纸架_底壳与翻边", "卷纸架_埋入式内六角紧定螺钉"
WALL_X, AXIS_Y, ARM_RADIUS, ARM_END = -.077, -.084, .008, .0689
CORE_INNER, CORE_OUTER, ROLL_WIDTH = .021, .02248, .105
ROLL_Z = ARM_RADIUS - CORE_INNER + .000045
TURNS, SUBDIVISIONS, PAPER_PITCH, PAPER_THICKNESS = 100, 120, .000313, .000276
TAIL_DROP, TEXTURE_TILE = .052, .034


def paper_finish(output):
    coords = np.arange(RESOLUTION, dtype=np.float32) * (10 / RESOLUTION)
    y = coords[:, None]
    row = np.floor(y).astype(int)
    x = coords[None, :] + .5 * (row % 2)
    x, y = x % 1 - .5, y % 1 - .5
    radius = (x / .16) ** 2 + (y / .21) ** 2
    # 压花轮压入纸幅的浅凹窝与隆起边缘。细层表现压纹下的无向纤维。
    relief = .000038 * np.exp(-((radius - .76) / .45) ** 2) - .000095 * np.exp(-2.6 * radius)
    for ax, ay in ((12, 26), (16, -21), (29, 13), (31, -17)):
        relief += .0000023 * np.cos(tau * (ax * x + ay * y))
    spacing = TEXTURE_TILE / RESOLUTION
    dx = (np.roll(relief, -1, 1) - np.roll(relief, 1, 1)) / (2 * spacing)
    dy = (np.roll(relief, -1, 0) - np.roll(relief, 1, 0)) / (2 * spacing)
    normal = np.stack((-dx, -dy, np.ones_like(dx)), axis=-1)
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    paper = room_material("卷纸_本白纤维浅压点", (.88, .843, .769), .82)
    tree = paper.node_tree
    shader = tree.nodes["Principled BSDF"]
    shader.inputs["Specular IOR Level"].default_value = .19
    bump = tree.nodes.new("ShaderNodeNormalMap")
    bump.inputs["Strength"].default_value = .64
    image = tree.nodes.new("ShaderNodeTexImage")
    image.image = save_image(f"{PAPER}_fibres_Normal", .5 + .5 * normal, True, output=output, pack=True)
    tree.links.new(image.outputs["Color"], bump.inputs["Color"])
    tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return paper


def wound_paper(paper, edge):
    half = ROLL_WIDTH / 2
    chamfer = .000034
    lo, hi = -PAPER_THICKNESS / 2, PAPER_THICKNESS / 2
    section = ((-half + chamfer, hi), (half - chamfer, hi), (half, hi - chamfer), (half, lo + chamfer),
               (half - chamfer, lo), (-half + chamfer, lo), (-half, lo + chamfer), (-half, hi - chamfer))
    rings, travel = [], [0.0]
    prior = None
    total = TURNS * SUBDIVISIONS
    for step in range(total + 1):
        wind = step / SUBDIVISIONS
        theta = pi + tau * (step % SUBDIVISIONS) / SUBDIVISIONS
        r = CORE_OUTER + PAPER_THICKNESS / 2 + PAPER_PITCH * wind
        y, z = cos(theta), sin(theta)
        center = Vector((AXIS_Y + r * y, ROLL_Z + r * z))
        if prior is not None:
            travel.append(travel[-1] + (center - prior).length)
        prior = center
        rings.append([(x, center.x + inset * y, center.y + inset * z) for x, inset in section])
    for step in range(1, 25):
        drop = TAIL_DROP * step / 24
        fraction = drop / TAIL_DROP
        flare = .0023 * fraction ** 2
        travel.append(travel[-1] + drop - TAIL_DROP * (step - 1) / 24)
        rings.append([(x, prior.x - inset - flare - .0025 * (2 * x / ROLL_WIDTH) ** 2 * fraction ** 2,
                       prior.y - drop + .0017 * (2 * x / ROLL_WIDTH) * fraction ** 2)
                      for x, inset in section])
    roll = ring_surface(ROLL, rings, [paper, edge], caps=(True, True))
    uv = roll.data.uv_layers.active
    for face in roll.data.polygons:
        side = face.index % len(section)
        face.material_index = int(len(face.vertices) != 4 or side not in (0, 4))
        face.use_smooth = len(face.vertices) == 4
        for idx in face.loop_indices:
            row, col = divmod(roll.data.loops[idx].vertex_index, len(section))
            uv.data[idx].uv = (section[col][0] / TEXTURE_TILE, travel[row] / TEXTURE_TILE)
    mesh = bmesh.new()
    mesh.from_mesh(roll.data)
    bmesh.ops.recalc_face_normals(mesh, faces=list(mesh.faces))
    mesh.to_mesh(roll.data)
    mesh.free()
    return roll


def holder_hardware(metal):
    hidden = room_material("卷纸架_隐藏不锈钢紧固件", (.41, .39, .35), .42, 1)
    plate = rounded_box(PLATE, (WALL_X, -.003, 0), (.036, .006, .048), .0018, hidden)
    shell = ((-.00015, .0432, .0562, .0052), (-.00055, .0440, .0570, .0056),
             (-.0119, .0440, .0570, .0056), (-.0135, .0434, .0564, .0053),
             (-.0146, .0419, .0549, .0045), (-.0150, .0404, .0534, .0037),
             (-.0150, .0157, .0157, .0078), (-.0118, .0157, .0157, .0078),
             (-.0118, .0366, .0486, .0023), (-.00015, .0366, .0486, .0023))
    cover = ring_surface(COVER, [[(WALL_X + x, y, z) for x, z, y in rounded_rectangle(w, h, y, r, 16)]
                                 for y, w, h, r in shell], [metal], closed_rows=True)
    drill(plate, [((WALL_X, -.003, z), .00235, .011) for z in (-.014, .014)], (pi / 2, 0, 0), hidden, sides=56)
    drill(cover, [((WALL_X, -.0141, 0), .00815, .0060)], (pi / 2, 0, 0), metal, sides=64)
    lock_y = -.0045
    drill(cover, [((WALL_X, lock_y, -.027), .00181, .009)], (0, 0, 0), metal, sides=44)
    plate.name, plate.data.name = PLATE, PLATE
    screw = turning(LOCK, ((.00150, -.02815), (.00160, -.02795), (.00160, -.02482), (.00117, -.02418),
                           (.00109, -.02405)), hidden, origin=(WALL_X, lock_y, 0), sides=52, solid=True)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=.00092, depth=.0018,
                                       location=(WALL_X, lock_y, -.02812))
    cutter = bpy.context.object
    cutter.data.materials.append(hidden)
    cut_mortise(screw, cutter)
    bend = .021
    path = [(WALL_X, -.0133, 0), (WALL_X, AXIS_Y + bend, 0)]
    for i in range(1, 33):
        angle = pi * i / 64
        path.append((WALL_X + bend * (1 - cos(angle)), AXIS_Y + bend * (1 - sin(angle)), 0))
    path.append((ARM_END, AXIS_Y, 0))
    arm = tube(ARM, path, ARM_RADIUS, metal, sides=64, brush_tile=tau * ARM_RADIUS)
    # 端钮从开口端压接，止口外径小于纸芯内径，换卷时向上托起即可抽出。
    tip = turning(END, ((.00807, .0690), (.00807, .0648), (.00879, .0648), (.0096, .06535),
                        (.00975, .0663), (.00975, .0701), (.00931, .0711), (.00875, .07145)),
                  metal, origin=(0, AXIS_Y, 0), axis="X", sides=80, solid=True)
    return [plate, cover, screw, arm, tip]


def paper_holder(metal):
    with TemporaryDirectory(prefix="house-paper-pbr-") as directory:
        paper = paper_finish(Path(directory))
    edge = room_material("卷纸_本白纤维裁口", (.835, .80, .725), .83)
    kraft = room_material("卷纸_浅棕牛皮纸芯", (.45, .315, .185), .86)
    half = ROLL_WIDTH / 2
    profile = ((CORE_INNER + .00007, -half), (CORE_OUTER - .00007, -half),
               (CORE_OUTER, -half + .00018), (CORE_OUTER, half - .00018),
               (CORE_OUTER - .00007, half), (CORE_INNER + .00007, half),
               (CORE_INNER, half - .00018), (CORE_INNER, -half + .00018))
    core = turning(CORE, profile, kraft, origin=(0, AXIS_Y, ROLL_Z), axis="X", sides=120)
    roll = wound_paper(paper, edge)
    axis = bpy.data.objects.new(ROLL_AXIS, None)
    bpy.context.scene.collection.objects.link(axis)
    axis.location = (0, AXIS_Y, ROLL_Z)
    parent_parts(axis, (roll, core))
    return [axis, roll, core, *holder_hardware(metal)]
