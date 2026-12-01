"""从 GLB 与住宅实例核对手记裁口、闭合带和层板承托。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_entry_details import JOURNAL_SHELF_Y, shelf_top
from build_s003_entry_journal import (LEAF_BOTTOM, LEAF_CALIPER, LEAF_PITCH, LEAVES_PER_SIGNATURE,
                                      NOTEBOOK, SIGNATURES)
from build_s003_kitchen_utensil_rail import collection_space
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from render_s003_review import main as render


DOWN = Vector((0, 0, -1))
LEFT = Vector((-1, 0, 0))


def inspect_journal(objects):
    depsgraph = bpy.context.evaluated_depsgraph_get()

    def surface(name):
        obj = objects[name]
        return tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world)

    hit_leaves = 0
    for index in range(SIGNATURES):
        signature = surface(f"旅行手记_十叶锁线纸帖_{index + 1:02d}")
        for leaf in range(LEAVES_PER_SIGNATURE):
            bottom = LEAF_BOTTOM + (index * LEAVES_PER_SIGNATURE + leaf) * LEAF_PITCH
            contact = signature.ray_cast(Vector((.078, 0, bottom + LEAF_CALIPER / 2)), LEFT, .012)[0]
            gap = signature.ray_cast(Vector((.078, 0, bottom + (LEAF_PITCH + LEAF_CALIPER) / 2)), LEFT, .012)[0]
            if contact is None or gap is not None:
                raise ValueError(f"第 {index+1} 帖第 {leaf+1} 叶的裁口或分层异常")
            hit_leaves += 1
    cover = surface("旅行手记_前盖包布灰板")
    elastic = surface("旅行手记_穿背板弹力闭合带")
    values = []
    for y in (-.090, -.045, 0, .045, .090):
        board_top = cover.ray_cast(Vector((.0525, y, .032)), DOWN, .020)[0]
        band_bottom = elastic.ray_cast(Vector((.0525, y, .018)), -DOWN, .020)[0]
        if board_top is None or band_bottom is None:
            raise ValueError("弹力带未覆盖前盖")
        values.append((band_bottom.z - board_top.z) * 1000)
    if min(values) < -.04 or max(values) > .08:
        raise ValueError(f"弹力带前盖距离为 {min(values):.3f} 至 {max(values):.3f} mm")
    title = objects["旅记封面标题"]
    title_center = title.matrix_world.translation
    board_at_title, *_ = cover.ray_cast(title_center - .004 * DOWN, DOWN, .008)
    if board_at_title is None or not 0 <= title_center.z - board_at_title.z < .00012:
        raise ValueError("压箔文字没有贴在封面上")
    spine = surface("旅行手记_连续圆脊与回翻布口")
    if any(spine.overlap(surface(f"旅行手记_锁线织带{end}")) for end in ("上口", "下口")):
        raise ValueError("锁线织带从圆脊包布穿出")
    print(f"{hit_leaves} 叶独立裁口与纸缝通过。弹力带五点距前盖 {min(values):.3f}–{max(values):.3f} mm。", flush=True)


def inspect_shelf(scene, root, space):
    case = scene.objects["living-bookshelf"]
    expected = shelf_top(case, "书架层板_", root.location.z)
    if abs(space.translation.z - expected) > .00015:
        raise ValueError("旅行手记零面与书架层板标高不符")
    depsgraph = bpy.context.evaluated_depsgraph_get()
    book_meshes = [part for part in root.instance_collection.all_objects if part.type == "MESH"]
    points = [space @ part.matrix_world @ Vector(corner) for part in book_meshes for corner in part.bound_box]
    low = [min(point[i] for point in points) for i in range(3)]
    high = [max(point[i] for point in points) for i in range(3)]
    book = [tree(geometry(part.evaluated_get(depsgraph)), space @ part.matrix_world) for part in book_meshes]
    surfaces = []
    for item in depsgraph.object_instances:
        if item.object.type != "MESH" or (item.parent and item.parent.original == root):
            continue
        corners = [item.matrix_world @ Vector(corner) for corner in item.object.bound_box]
        if any(min(point[i] for point in corners) > high[i] + .00015 or
               max(point[i] for point in corners) < low[i] - .00015 for i in range(3)):
            continue
        shape = tree(geometry(item.object), item.matrix_world)
        is_shelf = (item.parent and item.parent.original == case and item.object.name.startswith("书架层板_")
                    and abs(max(point.z for point in corners) - expected) <= .00015)
        if is_shelf:
            surfaces.append(shape)
        elif any(part.overlap(shape) for part in book):
            raise ValueError(f"旅行手记与邻近物件 {item.object.name} 相交")
    if len(surfaces) != 1:
        raise ValueError(f"书架中找到 {len(surfaces)} 块对应层板")
    contacts = []
    for x, y in ((0, 0), (-.060, -.092), (.070, -.092), (-.060, .092), (.070, .092)):
        point = space @ Vector((x, y, 0))
        hit, *_ = surfaces[0].ray_cast(point - .004 * DOWN, DOWN, .008)
        if hit is None:
            raise ValueError("旅行手记边角越过层板承托范围")
        contacts.append(abs(hit.z - point.z) * 1000)
    if max(contacts) > .15:
        raise ValueError(f"书底五点最大贴合误差 {max(contacts):.3f} mm")
    print(f"书架 Z={expected*1000:.2f} mm 层板上，书底五点最大贴合误差 {max(contacts):.3f} mm。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--glb", type=Path)
    inputs.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        bpy.context.view_layer.update()
        inspect_journal(bpy.context.scene.objects)
        return
    scene = bpy.context.scene
    root, = linked_asset_roots(NOTEBOOK, args.candidate)
    if args.candidate:
        root.location.y = JOURNAL_SHELF_Y
        bpy.context.view_layer.update()
    inspect_journal(root.instance_collection.all_objects)
    space = collection_space(root)
    inspect_shelf(scene, root, space)
    if args.render:
        name = "living-travel-journal"
        scene_camera(scene, name, space @ Vector((.75, -.25, .19)), space @ Vector((-.015, 0, .035)), 63)
        sys.argv = ["blender", "--", name, "--output", str(args.render.resolve()), "--prefix", "",
                    "--device", "CUDA", "--focus-zone", ".03", "7.1", "3", "9.90",
                    "--width", "1500", "--samples", "56"]
        render()


if __name__ == "__main__":
    main()
