"""从回导和住宅四把链接实例复验白橡软包餐椅。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_dining import CHAIR, align_chairs
from build_s003_floor_study import OPEN_AREA_FLOOR
from build_s003_kitchen_utensil_rail import collection_space
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_wardrobe import bounds
from render_s003_review import main as render


UP = Vector((0, 0, 1))
SEAT = "餐椅_薄棉瀑布边座包"
BACK = "餐椅_曲面腰背包套"
PAD = "餐椅_地板保护毡片"
POST = "餐椅_连续后脚与背柱"


def check_support(objects, depsgraph):
    parts = {obj.name: tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world)
             for obj in objects if obj.type == "MESH"}
    for shell, support in ((SEAT, "餐椅_座包底部承托板"), (BACK, "餐椅_背包承托横梁")):
        if not parts[shell].overlap(parts[support]):
            raise ValueError(f"{shell} 悬离承托")
        if not parts[shell].overlap(parts[shell + "_同色滚边"]):
            raise ValueError(f"{shell} 滚边悬离包套")
    post_names = [name for name in parts if name.partition(".")[0] == POST]
    if len(post_names) != 2 or any(not parts[BACK].overlap(parts[name]) for name in post_names):
        raise ValueError("靠背包套未接入两侧背柱")
    print("前后软包均接触各自承托与滚边，两侧背柱均接入。", flush=True)


def check_room(roots, depsgraph):
    if len(roots) != 4:
        raise ValueError(f"正式餐区应装配四把椅子，实际找到 {len(roots)} 把")
    floor = bpy.context.scene.objects[OPEN_AREA_FLOOR].evaluated_get(depsgraph)
    floor_tree = tree(geometry(floor), floor.matrix_world)
    neighbors = []
    for instance in depsgraph.object_instances:
        obj, parent = instance.object, instance.parent
        if obj.type != "MESH" or not parent or parent.original.name != "dining-table":
            continue
        matrix = instance.matrix_world.copy()
        envelope = bounds([matrix @ Vector(point) for point in obj.bound_box])
        neighbors.append((obj.name, envelope, tree(geometry(obj), matrix)))
    if not neighbors:
        raise ValueError("餐区找不到正式桌面与桌脚网格")
    gaps = []
    for root in roots:
        pose = collection_space(root)
        feet = 0
        for part in root.instance_collection.all_objects:
            if part.type != "MESH":
                continue
            source = geometry(part.evaluated_get(depsgraph))
            transform = pose @ part.matrix_world
            points = [transform @ vertex for vertex in source[0]]
            if part.name.partition(".")[0] == PAD:
                feet += 1
                point = min(points, key=lambda co: co.z)
                hit = floor_tree.ray_cast(point + .010 * UP, -UP, .020)[0]
                if hit is None:
                    raise ValueError(f"{root.name} 脚垫没有落在成品木地板")
                gaps.append(abs(hit.z - point.z))
            chair_bounds = bounds(points)
            for label, envelope, obstacle in neighbors:
                if any(b < c or d < a for (a, b), (c, d) in zip(chair_bounds, envelope)):
                    continue
                if obstacle.overlap(tree(source, transform)):
                    raise ValueError(f"{root.name} 的 {part.name} 与餐桌的 {label} 相交")
        if feet != 4:
            raise ValueError(f"{root.name} 缺少独立脚垫")
    if max(gaps) > .00025:
        raise ValueError(f"椅脚悬空或穿地，最大误差 {max(gaps)*1000:.3f} mm")
    print(f"四把餐椅的 {len(gaps)} 个脚垫均贴地，最大误差 {max(gaps)*1000:.3f} mm，与餐桌无相交。",
          flush=True)


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--glb", type=Path)
    modes.add_argument("--candidate", type=Path)
    modes.add_argument("--baseline", action="store_true")
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        bpy.context.view_layer.update()
        check_support(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    roots = linked_asset_roots(CHAIR, args.candidate)
    if args.candidate:
        align_chairs(roots)
    if not args.baseline:
        check_room(roots, bpy.context.evaluated_depsgraph_get())
    if args.render:
        sys.argv = ["blender", "--", "dining-chair-detail", "dining-seating", "--output", str(args.render.resolve()),
                    "--prefix", "", "--device", "CUDA", "--focus-zone", "3.4", "5.2", "9.9", "9.9",
                    "--texture-limit", "1024", "--width", "1500", "--samples", "48"]
        render()


if __name__ == "__main__":
    main()
