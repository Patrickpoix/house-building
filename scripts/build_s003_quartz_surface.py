"""转角石英台面的接缝、边口与实尺度矿粒饰面。"""

from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import bpy
from mathutils import Vector

from build_s003_living import LIBRARY, mesh_object, room_material
from texture_a019_study import RESOLUTION, save_image


TILE = .37
JOINT = .0014
SEAM = "石英转角_配色压缝"


def library_quartz_finish():
    source = LIBRARY / "A186" / "A186.blend"
    with bpy.data.libraries.load(str(source), link=False) as (available, target):
        target.materials = [name for name in available.materials if name.startswith("石英石_暖象牙基质")]
    finish, = target.materials
    return finish


def quartz_finish():
    rng = np.random.default_rng(186)
    size = RESOLUTION
    noise = rng.random((size, size), dtype=np.float32)
    ground = sum(np.roll(noise, shift, axis=axis) for axis in (0, 1) for shift in (-4, 4)) * .25
    seed = np.clip((noise - .9948) * 210, 0, 1)
    sand = np.maximum.reduce([seed, .76*np.roll(seed, 1, axis=0), .65*np.roll(seed, -1, axis=0),
                              .79*np.roll(seed, 1, axis=1), .45*np.roll(seed, (-1, 1), axis=(0, 1))])
    seed = np.clip((rng.random((size, size), dtype=np.float32) - .9928) * 170, 0, 1)
    crystal = np.maximum.reduce([seed, .72*np.roll(seed, -2, axis=0), .62*np.roll(seed, -1, axis=1),
                                 .90*np.roll(seed, -1, axis=0), .54*np.roll(seed, (1, -1), axis=(0, 1))])
    fine = 1 + .09*(ground - .5) + .019*(noise - .5)
    base = np.array([.738, .705, .639], dtype=np.float32)
    color = (fine[:, :, None] * base - sand[:, :, None] * np.array([.139, .157, .167], dtype=np.float32)
             + crystal[:, :, None] * np.array([.097, .105, .118], dtype=np.float32))
    rough = .318 + (ground - .5)*.037 + .042*sand - .070*crystal
    height = (crystal - .33*sand + .13*ground) * .000012
    dy, dx = np.gradient(height, TILE / size)
    normal = np.stack((-dx, -dy, np.ones_like(height)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)

    material = room_material("石英石_暖象牙基质与细粒石英", (.738, .705, .639), .318)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes["Principled BSDF"]
    with TemporaryDirectory() as temp:
        for socket, name, pixels in (("Base Color", "BaseColor", color), ("Roughness", "Roughness", rough),
                                     ("Normal", "Normal", .5 + .5 * normal)):
            texture = nodes.new("ShaderNodeTexImage")
            texture.image = save_image("A186_MilledQuartz_" + name, pixels, socket != "Base Color",
                                       output=Path(temp), pack=True)
            value = texture.outputs["Color"]
            if socket == "Normal":
                mapping = nodes.new("ShaderNodeNormalMap")
                links.new(value, mapping.inputs["Color"])
                value = mapping.outputs["Normal"]
            links.new(value, shader.inputs[socket])
    return material


def surface_limits(obj, axis):
    positions = [(obj.matrix_world @ vertex.co)[axis] for vertex in obj.data.vertices]
    return min(positions), max(positions)


def move_end(obj, axis, edge, target):
    direction = Vector((float(axis == 0), float(axis == 1), 0.))
    delta = obj.matrix_world.inverted().to_3x3() @ ((target - edge) * direction)
    for vertex in obj.data.vertices:
        if abs((obj.matrix_world @ vertex.co)[axis] - edge) < .00001:
            vertex.co += delta
    obj.data.update()


def project_quartz_uv(obj):
    uv = obj.data.uv_layers.active or obj.data.uv_layers.new(name="石英统一实尺UV")
    for face in obj.data.polygons:
        normal_axis = max(range(3), key=lambda i: abs(face.normal[i]))
        u, v = [i for i in range(3) if i != normal_axis]
        for index in face.loop_indices:
            point = obj.matrix_world @ obj.data.vertices[obj.data.loops[index].vertex_index].co
            uv.data[index].uv = (point[u] / TILE, point[v] / TILE)


def mill_surface(obj, material, joint_x):
    obj.data.materials.clear()
    obj.data.materials.append(material)
    project_quartz_uv(obj)
    edge_faces = {}
    for face in obj.data.polygons:
        for key in face.edge_keys:
            edge_faces.setdefault(key, []).append(face.normal)
    bevel = next(modifier for modifier in obj.modifiers if modifier.type == "BEVEL")
    bevel.width, bevel.segments, bevel.limit_method = .0022, 5, "WEIGHT"
    weights = obj.data.attributes.get("bevel_weight_edge")
    if weights is None:
        weights = obj.data.attributes.new("bevel_weight_edge", "FLOAT", "EDGE")
    for edge in obj.data.edges:
        planes = edge_faces.get(edge.key, ())
        if len(planes) != 2 or planes[0].dot(planes[1]) > .78:
            continue
        points = [obj.matrix_world @ obj.data.vertices[index].co for index in edge.vertices]
        seam = max(abs(point.x - joint_x) for point in points) < .00002
        weights.data[edge.index].value = .17 if seam else 1.


def fit_corner(north, east):
    _, north_end = surface_limits(north, 0)
    east_start, _ = surface_limits(east, 0)
    front, rear = surface_limits(north, 1)
    _, east_end = surface_limits(east, 1)
    move_end(north, 0, north_end, east_start - JOINT)
    move_end(east, 1, east_end, rear)
    finish = quartz_finish()
    mill_surface(north, finish, east_start - JOINT)
    mill_surface(east, finish, east_start)

    bottom, top = surface_limits(north, 2)
    # 胶缝接住两件石板的切边，表面略低于抛光石面。
    x = (east_start - JOINT - .00010, east_start + .00010)
    y = (front + .00045, rear - .00045)
    z = (bottom + .001, top - .00040)
    vertices = [(px, py, pz) for pz in z for py in y for px in x]
    faces = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    resin = room_material("石英转角_暖灰配色树脂", (.62, .578, .505), .39)
    seam = mesh_object(SEAM, vertices, faces, [resin])
    project_quartz_uv(seam)
    return seam
