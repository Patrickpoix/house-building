"""在原白橡书架上精修层板、板边、木皮及固定构造。"""

import argparse
from math import pi
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_s003_bookshelf_study import board
from build_s003_kitchen_props import rod
from build_s003_living import room_material, write_asset_package

ASSET = "living-bookshelf"
LIBRARY = ROOT / "assets"
SIDE_INSIDE = 0.557
BACK_FACE = -0.153
REAR = -0.165
PIN_X = (-0.103, 0.103)
PIN_PITCH = 0.032
BOARD_TILE = 0.5
BACK_TILE = 1.8
CLEATS = ((0.032, 0.056, BACK_FACE), (2.0495, 0.065, BACK_FACE + 0.010))
CLEAT_HOLES = (-0.36, 0.36)


def finish(material):
    material.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0.08
    next(node for node in material.node_tree.nodes if node.type == "NORMAL_MAP").inputs["Strength"].default_value = 0.36
    return material


def matched_veneer(wood, color_path, material_name, image_name):
    scans = LIBRARY / "materials/oak_veneer_01"
    scan = bpy.data.images.load(str(scans / "oak_veneer_01_diff_4k.jpg"))
    scan.scale(2048, 2048)
    pixels = np.empty(2048 * 2048 * 4, dtype=np.float32).reshape(-1, 4)
    scan.pixels.foreach_get(pixels.ravel())

    material = finish(wood.copy())
    material.name = material_name
    for channel, filename in (("Base Color", ""), ("Roughness", "rough"), ("Normal", "nor_gl")):
        link = material.node_tree.nodes["Principled BSDF"].inputs[channel].links[0]
        node = link.from_node if channel != "Normal" else link.from_node.inputs["Color"].links[0].from_node
        if filename:
            node.image = bpy.data.images.load(str(scans / f"oak_veneer_01_{filename}_2k.jpg"))
            node.image.colorspace_settings.name = "Non-Color"
            continue
        original = node.image
        sample = np.empty(np.prod(original.size) * 4, dtype=np.float32)
        original.pixels.foreach_get(sample)
        match = sample.reshape(-1, 4)[::19, :3].mean(axis=0)
        # 大幅木皮延续原白橡色相，压低厚重的早晚材反差。
        pixels[:, :3] = np.clip(match + (pixels[:, :3] - pixels[::19, :3].mean(axis=0)) * 0.57, 0, 1)
        image = bpy.data.images.new(image_name, 2048, 2048, alpha=False)
        image.pixels.foreach_set(pixels.ravel())
        image.file_format = "PNG"
        image.filepath_raw = str(color_path)
        image.save()
        node.image = bpy.data.images.load(image.filepath_raw)
        bpy.data.images.remove(image)
    bpy.data.images.remove(scan)
    return material


def grain(obj, axis, offset, tile=BOARD_TILE, length_tile=None):
    uv = obj.data.uv_layers.active
    for polygon in obj.data.polygons:
        normal = max(range(3), key=lambda index: abs(polygon.normal[index]))
        axes = [index for index in range(3) if index != normal]
        along = axis if axis in axes else axes[-1]
        across = next(index for index in axes if index != along)
        for index in polygon.loop_indices:
            point = obj.data.vertices[obj.data.loops[index].vertex_index].co + obj.location
            uv.data[index].uv = (point[across] / tile + offset, point[along] / (length_tile or tile))


def drill(obj, holes, rotation, material):
    cutters = []
    for center, radius, depth in holes:
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=radius, depth=depth,
                                            location=center, rotation=rotation)
        cutter = bpy.context.object
        cutter.data.materials.append(material)
        cutters.append(cutter)
    bpy.ops.object.select_all(action="DESELECT")
    for cutter in cutters:
        cutter.select_set(True)
    bpy.context.view_layer.objects.active = cutters[0]
    bpy.ops.object.join()
    cutter = bpy.context.object
    bore = obj.modifiers.new("装配盲孔与沉孔", "BOOLEAN")
    bore.operation, bore.object = "DIFFERENCE", cutter
    obj.modifiers.move(len(obj.modifiers) - 1, 0)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=bore.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def assemble(collection, output):
    original = {obj.name: obj for obj in collection.objects}
    oak = finish(original["书架侧板_0"].active_material)
    oak.name = "书架_缎面白橡木皮"
    back = original["书架背板"]
    back.data.materials[0] = matched_veneer(oak, output / "matched-back-color.png",
                                           "书架_连续径切白橡背皮", "书架背板白橡 2K")
    # 背板嵌在上下固定横梁之间，保留原来朝向书本的一面。
    back.scale.x = 2 / 3
    back.location.x = BACK_FACE - 0.004
    back.scale.z = (2.017 - 0.060) / 2.1
    back.location.z = (2.017 + 0.060) / 2
    grain(back, 2, 0.5, BACK_TILE, 2.16)
    back.modifiers[0].width = 0.0006
    steel = room_material("书架_哑光镍承托件", (0.34, 0.31, 0.26), 0.33, 0.86)
    polymer = room_material("书架_柔性尼龙滑垫", (0.092, 0.073, 0.058), 0.69)
    for name, obj in original.items():
        if name.startswith("书架层板托销"):
            bpy.data.objects.remove(obj, do_unlink=True)

    parts = []
    bearing_levels = []
    for index in range(7):
        shelf = original[f"书架层板_{index}"]
        top = shelf.location.z + 0.009
        if index in (0, 6):
            grain(shelf, 1, 0.29 + index * 0.26)
            continue
        underside = top - 0.018
        # 白橡实木前缘兼作抗挠肋。台面标高与旧书架一致。
        for vertex in shelf.data.vertices:
            if vertex.co.x > 0:
                vertex.co.x -= 0.025
            if index != 3:
                vertex.co.y *= (SIDE_INSIDE - 0.001) / SIDE_INSIDE
        shelf.modifiers[0].width = 0.00055
        grain(shelf, 1, 0.29 + index * 0.26)
        edge = board("书架_实木承重前缘", (0.15245, 0, top - 0.014),
                     (0.0251, 2 * (SIDE_INSIDE - 0.001), 0.028), oak, 1, 0.29 + index * 0.26)
        edge.modifiers[0].width = 0.00125
        parts.append(edge)
        if index == 3:
            # 中层贴合立板，作为与上下横梁配合的固定层。
            continue
        bearing_levels.append(underside - 0.004)
        for sign in (-1, 1):
            for x in PIN_X:
                parts.append(rod("书架_插入盲孔的承托销", (x, sign * 0.550, underside - 0.004),
                                 (x, sign * 0.565, underside - 0.004), 0.00245, steel))
                parts.append(board("书架_层板平承托翼", (x, sign * 0.5515, underside - 0.002),
                                   (0.014, 0.011, 0.004), steel, 0, 0))
                parts[-1].modifiers[0].width = 0.0007

    for index, sign in enumerate((-1, 1)):
        side = original[f"书架侧板_{index}"]
        for vertex in side.data.vertices:
            if vertex.co.z < 0:
                vertex.co.z += 0.0025
        side.data.update()
        grain(side, 2, 0.20 + index * 0.33)
        drill(side, [((x, sign * (SIDE_INSIDE + 0.0035), z + PIN_PITCH * step), 0.00255, 0.011)
                     for z in bearing_levels for x in PIN_X for step in (-1, 0, 1)],
              (pi / 2, 0, 0), oak)
        for x in (-0.106, 0.107):
            parts.append(board("书架_尼龙滑垫", (x, side.location.y, 0.00125),
                               (0.039, 0.017, 0.0025), polymer, 0, 0))
            parts[-1].modifiers[0].width = 0.0006

    plinth = original["书架底座前板"]
    plinth.location.z += 0.00125
    plinth.scale.z = 0.95
    for z, height, front in CLEATS:
        cleat = board("书架_墙端固定横梁", ((REAR + front) / 2, 0, z),
                      (front - REAR, 2 * SIDE_INSIDE, height), oak, 1, z * 0.23)
        drill(cleat, [((-0.149, y, z), 0.0035, 0.042) for y in CLEAT_HOLES],
              (0, pi / 2, 0), oak)
        cleat.modifiers[0].width = 0.0008
        parts.append(cleat)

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
    case = scene.objects[ASSET]
    if scene.objects.get("书架安装_墙侧垫块"):
        raise ValueError("输入工程已经固定了书架")
    shelf_tops = [max((shelf.matrix_world @ Vector(corner)).z for corner in shelf.bound_box)
                  for shelf in case.instance_collection.objects if shelf.name.startswith("书架层板_")]
    origin = case.matrix_world.translation.copy()
    floor = scene.objects["STUDY_起居餐厨木地板"]
    start = floor.matrix_world.inverted() @ (origin + Vector((0, 0, 0.05)))
    hit, point, _, _ = floor.ray_cast(start, Vector((0, 0, -1)))
    if not hit:
        raise ValueError("书架下方没有木地板")
    lift = (floor.matrix_world @ point).z - origin.z
    case.location.z += lift
    display_books = scene.collection.children.get("S003 陈设")
    if display_books:
        for part in display_books.objects:
            part.location.z += lift
    for part in scene.objects:
        collection = part.instance_collection
        x, y, _ = part.matrix_world.translation - origin
        if part == case or not collection or not (BACK_FACE < x < 0.165 and abs(y) < SIDE_INSIDE):
            continue
        bottom = min((part.matrix_world @ (obj.matrix_world @ Vector(corner) - collection.instance_offset)).z
                     for obj in collection.all_objects if obj.type == "MESH" for corner in obj.bound_box)
        if min(abs(bottom - (origin.z + top)) for top in shelf_tops) <= 0.003:
            part.location.z += lift
            print(f"随层板对齐：{part.name}，上移 {lift * 1000:.2f} mm", flush=True)
    bpy.context.view_layer.update()
    steel = room_material("书架安装_沉头黑镍", (0.13, 0.12, 0.10), 0.32, 0.80)
    spacer = room_material("书架安装_玻纤隔距块", (0.105, 0.089, 0.072), 0.69)
    west_walls = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith("wall_west")]
    for z, _, front in CLEATS:
        for y in CLEAT_HOLES:
            back = case.matrix_world @ Vector((REAR, y, z))
            wall_hits = []
            for wall in west_walls:
                inverse = wall.matrix_world.inverted()
                direction = inverse.to_3x3() @ Vector((-1, 0, 0))
                hit, local, _, _ = wall.ray_cast(inverse @ back, direction, distance=0.10)
                if hit:
                    wall_hits.append((wall.matrix_world @ local).x)
            if not wall_hits:
                raise ValueError("书架固定孔未对到西侧实墙")
            face = max(wall_hits)
            gap = back.x - face
            pad = board("书架安装_墙侧垫块", (face + gap / 2, back.y, back.z),
                        (gap, 0.045, 0.037), spacer, 2, 0)
            pad.modifiers[0].width = 0.0007
            hole = case.matrix_world @ Vector((front, y, z))
            rod("书架安装_墙体固定螺钉", (face - 0.030, back.y, back.z), hole, 0.0026, steel)
            rod("书架安装_螺钉压片", hole, hole + Vector((0.0014, 0, 0)), 0.0053, steel)
            print(f"书架固定点距墙 {gap * 1000:.2f} mm，螺钉进入墙体 30 mm", flush=True)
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
    if output.name != ASSET or output == LIBRARY / ASSET or output == args.source.resolve().parent:
        cli.error("请在源资产库之外指定 living-bookshelf 输出目录")
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(args.source.resolve()), link=False) as (_, requested):
        requested.collections = [ASSET]
    collection = requested.collections[0]
    bpy.context.scene.collection.children.link(collection)
    assemble(collection, output)
    bpy.context.view_layer.update()
    write_asset_package(collection, output)


if __name__ == "__main__":
    main()
