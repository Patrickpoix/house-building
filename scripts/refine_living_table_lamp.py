"""保留起居台灯的陶瓷底座，重作布罩、灯座和内部装配。"""

import argparse
from math import cos, sin, tau
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_kitchen_props import rod
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, ROOT, cylinder, own_collection, room_material
from refine_living_sofa_upholstery import woven_upholstery


ASSET = "living-table-lamp"
SOURCE = ROOT / "stages/S003/table-lamp-study/house-table-lamp-study.blend"
SOURCE_BODY = "STUDY_table_lamp_original"
BODY_TOP = 0.288
LIGHT_HEIGHT = 0.424
SECTIONS = 144
REVIEW_CAMERA = "living-table-lamp-review"


def original_base(source):
    with bpy.data.libraries.load(str(source), link=False) as (available, target):
        if SOURCE_BODY not in available.objects:
            raise ValueError("源工程缺少已定米制尺寸的台灯")
        target.objects = [SOURCE_BODY]
    obj = target.objects[0]
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    coordinates = obj.matrix_world.copy()
    bounds = [coordinates @ Vector(corner) for corner in obj.bound_box]
    for axis in range(3):
        bottom = min(point[axis] for point in bounds)
        top = max(point[axis] for point in bounds)
        coordinates[axis][3] -= (bottom + top) / 2 if axis < 2 else bottom
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    bmesh.ops.transform(mesh, matrix=coordinates, verts=list(mesh.verts))
    bmesh.ops.bisect_plane(mesh, geom=[*mesh.verts, *mesh.edges, *mesh.faces], dist=0.000001,
                           plane_co=(0, 0, BODY_TOP), plane_no=(0, 0, 1), clear_outer=True)
    mesh.to_mesh(obj.data)
    mesh.free()
    obj.location = (0, 0, 0)
    obj.rotation_euler = (0, 0, 0)
    obj.scale = (1, 1, 1)
    obj.name = "台灯_浅麦釉纵棱陶瓷底座"
    mat = obj.active_material
    mat.name = "台灯_半哑光暖白烧成釉"
    shader = next(node for node in mat.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    for name, value in (("Metallic", 0.0), ("Roughness", 0.32), ("Coat Weight", 0.18), ("Coat Roughness", 0.29)):
        socket = shader.inputs[name]
        for connection in list(socket.links):
            mat.node_tree.links.remove(connection)
        socket.default_value = value
    for node in mat.node_tree.nodes:
        if node.type == "NORMAL_MAP":
            node.inputs["Strength"].default_value = 0.34
    for node in list(mat.node_tree.nodes):
        if node.type in {"TEX_IMAGE", "SEPARATE_COLOR", "SEPRGB"} and not any(s.links for s in node.outputs):
            mat.node_tree.nodes.remove(node)
    return obj


def circular_profile(name, profile, materials, closed=False, seam_angle=0.0):
    angles = [seam_angle + tau * i / SECTIONS for i in range(SECTIONS)]
    rings = [[(r * cos(angle), r * sin(angle), z) for angle in angles] for r, z in profile]
    obj = ring_surface(name, rings, materials, closed_rows=closed, caps=(not closed, not closed))
    uv = obj.data.uv_layers.active
    for face in obj.data.polygons:
        if len(face.vertices) != 4:
            continue
        for loop in face.loop_indices:
            row = obj.data.loops[loop].vertex_index // SECTIONS
            u = uv.data[loop].uv.x
            radius, z = profile[row]
            uv.data[loop].uv = (u * tau * radius / 0.30, (z - profile[0][1]) / 0.30)
    return obj


def shade(fabric, tape, liner):
    # 开口两侧由布、背衬及包绕钢圈组成，纵缝留在面向墙的一侧。
    profile = ((0.1498, 0.3095), (0.1486, 0.319), (0.1210, 0.509), (0.1199, 0.5185),
               (0.1176, 0.5185), (0.1184, 0.509), (0.1461, 0.319), (0.1475, 0.3095))
    cloth = circular_profile("台灯_斜裁亚麻罩与独立内衬面", profile, [fabric, liner], closed=True, seam_angle=tau * 0.42)
    for face in cloth.data.polygons:
        if 3 <= face.index // SECTIONS <= 6:
            face.material_index = 1
    yield cloth
    for label, r, z in (("下", 0.1484, 0.3101), ("上", 0.1187, 0.5184)):
        section = [(r + 0.00215 * cos(tau * i / 12), z + 0.0016 * sin(tau * i / 12)) for i in range(12)]
        yield circular_profile(f"台灯_{label}口棉带包边", section, [tape], closed=True)
    seam_angle = tau * 0.42
    yield rod("台灯_灯罩背缝卷边", (0.1488 * cos(seam_angle), 0.1488 * sin(seam_angle), 0.3110),
              (0.1196 * cos(seam_angle), 0.1196 * sin(seam_angle), 0.5184), 0.0012, tape)


def fittings():
    brass = room_material("台灯_细拉丝黄铜", (0.382, 0.245, 0.103), 0.31, 0.82)
    enamel = room_material("台灯_灯罩骨架米白搪漆", (0.65, 0.61, 0.51), 0.42)
    socket = room_material("台灯_耐热象牙白灯座", (0.53, 0.50, 0.43), 0.36)
    globe = room_material("台灯_乳白灯泡扩散罩", (0.91, 0.87, 0.78), 0.29)
    globe.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.09
    yield cylinder("台灯_灯身收口黄铜压盘", (0, 0, 0.289), 0.0270, 0.007, brass, vertices=80)
    yield cylinder("台灯_灯座黄铜立管", (0, 0, 0.320), 0.0105, 0.062, brass, vertices=64)
    yield cylinder("台灯_E27耐热灯座", (0, 0, 0.370), 0.0195, 0.052, socket, vertices=64)
    yield cylinder("台灯_灯罩箍圈下托", (0, 0, 0.356), 0.0265, 0.007, socket, vertices=64)
    yield cylinder("台灯_上压环与螺纹盖", (0, 0, 0.366), 0.0245, 0.006, brass, vertices=64)
    wire = ((0.024, 0.357), (0.134, 0.357), (0.147, 0.311))
    for i in range(3):
        angle = tau * (i / 3 + 0.10)
        points = [Vector((r * cos(angle), r * sin(angle), z)) for r, z in wire]
        yield rod(f"台灯_罩内水平撑杆_{i + 1}", points[0], points[1], 0.00165, enamel)
        yield rod(f"台灯_罩内外缘斜撑_{i + 1}", points[1], points[2], 0.00165, enamel)
    bulb = circular_profile("台灯_可换A60乳白灯泡", (
        (0.0130, 0.391), (0.0185, 0.396), (0.0232, 0.404), (0.0287, 0.414),
        (0.0300, LIGHT_HEIGHT), (0.0287, 0.433), (0.0252, 0.441), (0.0193, 0.447),
        (0.0107, 0.451), (0.0033, 0.4523),
    ), [globe])
    bulb.visible_shadow = False
    yield bulb
    yield rod("台灯_线缆护套", (-0.051, 0.019, 0.014), (-0.063, 0.024, 0.014), 0.006, socket)


def set_fixture_light(scene):
    instance = scene.objects[ASSET]
    fixture = scene.objects["台灯_2700K"]
    fixture.location = instance.matrix_world @ Vector((0, 0, LIGHT_HEIGHT))
    fixture.data.shadow_soft_size = 0.026
    if REVIEW_CAMERA not in scene.objects:
        scene_camera(scene, REVIEW_CAMERA, (2.01, 7.06, 1.29), (0.87, 8.16, 0.82), 47)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=SOURCE)
    targets = parser.add_mutually_exclusive_group(required=True)
    targets.add_argument("--output", type=Path)
    targets.add_argument("--fit-light-in-house", type=Path, nargs=2, metavar=("输入", "输出"))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.fit_light_in_house:
        source, output = (path.resolve() for path in args.fit_light_in_house)
        if source == output:
            parser.error("输出工程需与输入工程分开")
        bpy.ops.wm.open_mainfile(filepath=str(source))
        set_fixture_light(bpy.context.scene)
        bpy.context.preferences.filepaths.save_version = 0
        output.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if output.name != ASSET or output == LIBRARY / ASSET:
        parser.error("请在原资产包之外指定 living-table-lamp 输出目录")
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    base = original_base(source)
    fabric, tape = woven_upholstery(output, "米白亚麻灯罩", (0.52, 0.433, 0.306), (0.44, 0.364, 0.26))
    fabric.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.31
    liner = room_material("台灯_透光象牙白背衬", (0.74, 0.68, 0.56), 0.47)
    liner.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.62
    parts = [base, *shade(fabric, tape, liner), *fittings()]
    for part in parts:
        part.data.name = part.name
    bpy.context.view_layer.update()
    collection = own_collection(ASSET, parts, (0, 0, 0))
    collection.asset_mark()
    bpy.ops.file.pack_all()
    bpy.data.libraries.write(str(output / f"{ASSET}.blend"), {collection}, fake_user=True, compress=True)
    bpy.ops.export_scene.gltf(filepath=str(output / f"{ASSET}.glb"), export_format="GLB", export_apply=True)


if __name__ == "__main__":
    main()
