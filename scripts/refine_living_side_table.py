"""精修原木边几的实木边缘、收分桌腿和桌面固定结构。"""

import argparse
from math import pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_a019_study import rounded_box
from build_s003_bookshelf_study import board
from build_s003_cooktop import scene_camera
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, cylinder, room_material, write_asset_package
from refine_living_sofa_upholstery import outline
from refine_living_table_lamp import set_fixture_light

ASSET = "living-side-table"
REVIEW_VIEW = "living-side-table-review"
TOP = 0.540
TOP_BOTTOM = 0.512
WOOD_TILE = 0.50


def top_profile(oak):
    sections = (
        (0.220, 0.009, TOP_BOTTOM), (0.225, 0.010, 0.513),
        (0.235, 0.017, 0.5195), (0.239, 0.019, 0.524),
        (0.240, 0.020, 0.527), (0.240, 0.020, 0.536),
        (0.239, 0.019, 0.5385), (0.237, 0.017, TOP),
    )
    top = ring_surface("边几_手感圆边白橡桌面",
                       [outline(2 * half, 2 * half, radius, z) for half, radius, z in sections],
                       [oak], caps=(True, True))
    uv = top.data.uv_layers.active
    uv.name = "WoodUV"
    for face in top.data.polygons:
        for index in face.loop_indices:
            point = top.data.vertices[top.data.loops[index].vertex_index].co
            if abs(face.normal.z) > 0.7:
                coordinates = (point.x, point.y)
            else:
                run = point.y if abs(face.normal.x) >= abs(face.normal.y) else point.x
                coordinates = (2 * (point.z - TOP_BOTTOM) + 0.19, run)
            uv.data[index].uv = (0.50 + coordinates[0] / WOOD_TILE, 0.50 + coordinates[1] / WOOD_TILE)
    return top


def refine(collection):
    original = {obj.name: obj for obj in collection.objects}
    old_top = original["STUDY_side_table_top"]
    oak = old_top.active_material
    oak.name = "边几_天然白橡缎面油"
    shader = oak.node_tree.nodes["Principled BSDF"]
    shader.inputs["Coat Weight"].default_value = 0.09
    shader.inputs["Coat Roughness"].default_value = 0.46
    next(node for node in oak.node_tree.nodes if node.type == "NORMAL_MAP").inputs["Strength"].default_value = 0.42
    glide = room_material("边几_防滑毛毡脚垫", (0.098, 0.074, 0.057), 0.78)
    steel = room_material("边几_桌面镀镍连接片", (0.32, 0.29, 0.23), 0.35, 0.76)
    parts = [top_profile(oak)]
    bpy.data.objects.remove(old_top, do_unlink=True)

    for name, obj in original.items():
        if name.startswith("STUDY_side_table_leg_"):
            x, y, _ = obj.location
            for vertex in obj.data.vertices:
                if vertex.co.z < 0:
                    vertex.co.x = vertex.co.x * 0.71 + x * 0.020
                    vertex.co.y = vertex.co.y * 0.71 + y * 0.020
                    vertex.co.z += 0.003
            obj.name = "边几_四向轻收分白橡腿"
            obj.modifiers[0].width = 0.0025
            pad = rounded_box("边几_可换毡垫", (1.020 * x, 1.020 * y, 0.0015),
                              (0.026, 0.026, 0.003), 0.0012, glide)
            parts.append(pad)
            # 角木同时接触两根围板的内面，桌面用分体金属片固定。
            sx, sy = (1 if x > 0 else -1), (1 if y > 0 else -1)
            corner = board("边几_角部防侧摆木撑", (sx * 0.1705, sy * 0.1705, 0.492),
                           (0.066, 0.018, 0.040), oak, 0, 0.23)
            corner.rotation_euler.z = -sx * sy * pi / 4
            parts.append(corner)
            washer = rounded_box("边几_内侧桌面固定片", (sx * 0.152, sy * 0.158, 0.5085),
                                 (0.029, 0.018, 0.007), 0.0015, steel)
            parts.extend((washer, cylinder("边几_连接片螺钉头", (sx * 0.151, sy * 0.157, 0.5045),
                                           0.0036, 0.0023, steel, vertices=24)))
        elif name.startswith("STUDY_side_table_apron_"):
            # 留上缘承托面，减小围板下口厚重感。
            for vertex in obj.data.vertices:
                if vertex.co.z < 0:
                    vertex.co.z += 0.019
            obj.name = "边几_独立切料围板"
            obj.modifiers[0].width = 0.0017

    for obj in parts:
        bpy.context.scene.collection.objects.unlink(obj)
        collection.objects.link(obj)
    for obj in collection.objects:
        obj.data.name = obj.name


def fit_house(source, output):
    if source == output:
        raise ValueError("输出工程需与输入工程分开")
    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene = bpy.context.scene
    table = scene.objects[ASSET]
    lamp = scene.objects["living-table-lamp"]
    floor = scene.objects["STUDY_起居餐厨木地板"]
    inverse = floor.matrix_world.inverted()
    down = inverse.to_3x3() @ Vector((0, 0, -1))
    hit, point, _, _ = floor.ray_cast(inverse @ (table.location + Vector((0, 0, 0.05))), down)
    if not hit:
        raise ValueError("边几落位点下没有木地板")
    table.location.z = (floor.matrix_world @ point).z
    lamp.location.z = table.location.z + TOP
    bpy.context.view_layer.update()
    set_fixture_light(scene)
    cord = scene.objects["台灯电线"]
    points = cord.data.splines[0].bezier_points
    side = table.matrix_world.translation
    plug = scene.objects["台灯插头"]
    socket = plug.matrix_world @ Vector((plug.dimensions.x / 2, 0, 0))
    # 线缆沿后侧离开桌沿，下垂至后腿内侧后接回原墙插。
    route = [lamp.matrix_world @ Vector((-0.063, 0.024, 0.014))]
    tabletop_run = TOP + cord.data.bevel_depth + 0.001
    route.extend(side + Vector(co) for co in (
        (-0.108, 0.035, tabletop_run), (-0.188, 0.102, tabletop_run),
        (-0.256, 0.144, tabletop_run), (-0.275, 0.161, 0.516),
        (-0.265, 0.190, 0.408), (-0.237, 0.202, 0.174),
        (-0.240, 0.202, 0.046), (-0.281, 0.200, 0.010),
        (-0.341, 0.188, cord.data.bevel_depth),
        (-0.410, 0.146, cord.data.bevel_depth),
    ))
    route.extend((Vector((socket.x + 0.065, socket.y + 0.025, 0.018)),
                  Vector((socket.x + 0.025, socket.y, 0.065)),
                  Vector((socket.x + 0.010, socket.y, socket.z - 0.027)), socket))
    points.add(max(0, len(route) - len(points)))
    for point, position in zip(points, route, strict=True):
        point.co = position
        point.handle_left_type = point.handle_right_type = "AUTO"
    bpy.context.view_layer.update()
    for index, point in enumerate(points):
        left, right = point.handle_left.copy(), point.handle_right.copy()
        for handle, neighbor in ((left, route[max(0, index - 1)]), (right, route[min(index + 1, len(route) - 1)])):
            # 约束高度切线，保留水平弧度并避免曲线低于桌面或地板。
            low, high = sorted((point.co.z, neighbor.z))
            handle.z = max(low, min(high, handle.z))
        point.handle_left_type = point.handle_right_type = "FREE"
        point.handle_left, point.handle_right = left, right
    if not scene.objects.get(REVIEW_VIEW):
        scene_camera(scene, REVIEW_VIEW, (1.98, 7.05, 1.04), (0.87, 8.16, 0.44), 46)
    print(f"边几脚垫标高 {table.location.z * 1000:.1f} mm，台灯底标高 {lamp.location.z * 1000:.1f} mm", flush=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--source", type=Path, default=LIBRARY / ASSET / f"{ASSET}.blend")
    targets = cli.add_mutually_exclusive_group(required=True)
    targets.add_argument("--output", type=Path)
    targets.add_argument("--fit-house", type=Path, nargs=2, metavar=("输入", "输出"))
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.fit_house:
        fit_house(*(path.resolve() for path in args.fit_house))
        return
    output = args.output.resolve()
    if output.name != ASSET or output in {LIBRARY / ASSET, args.source.resolve().parent}:
        cli.error("请在源资产库之外指定 living-side-table 输出目录")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(args.source.resolve()), link=False) as (_, request):
        request.collections = [ASSET]
    collection = request.collections[0]
    bpy.context.scene.collection.children.link(collection)
    refine(collection)
    bpy.context.view_layer.update()
    write_asset_package(collection, output)


if __name__ == "__main__":
    main()
