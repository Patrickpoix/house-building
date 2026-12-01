"""从独立回导及窗桌原位复核豆瓣绿叶、茎和托碟承托。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_kitchen_utensil_rail import collection_space
from build_s003_window_plant import PLANT
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from render_s003_review import main as render


LEAF_NAMES = ("豆瓣绿_匙形肉质叶", "豆瓣绿_正在展开的梢叶")
STEM_NAMES = ("豆瓣绿_独立青褐主茎", "豆瓣绿_渐细短叶柄")
TRAY = "豆瓣绿_有接水凹槽的分体托碟"


def inspect_leaves(objects, depsgraph):
    surfaces = {obj.name: tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world)
                for obj in objects if obj.type == "MESH" and obj.name.startswith(LEAF_NAMES + STEM_NAMES)}
    stems = {name: part for name, part in surfaces.items() if name.startswith(STEM_NAMES)}
    leaves = [(name, part) for name, part in surfaces.items() if name.startswith(LEAF_NAMES)]
    unattached = [name for name, leaf in leaves if not any(leaf.overlap(stem) for stem in stems.values())]
    pairs = [(left, right) for i, (left, leaf) in enumerate(leaves) for right, neighbor in leaves[i + 1:]
             if leaf.overlap(neighbor)]
    if unattached or pairs:
        raise ValueError(f"悬空叶片 {unattached}，相交的叶对 {pairs}")
    print(f"{len(leaves)} 片叶均接入渐细叶柄或梢茎，叶片间无相交。", flush=True)


def tray_support(root, depsgraph):
    tray, = [obj for obj in root.instance_collection.all_objects if obj.name.startswith(TRAY)]
    space = collection_space(root)
    tray_mesh = tree(geometry(tray.evaluated_get(depsgraph)), space @ tray.matrix_world)
    tables = [tree(geometry(inst.object), inst.matrix_world.copy()) for inst in depsgraph.object_instances
              if inst.parent and inst.parent.original.name == "A183" and inst.object.name.startswith("窗桌_整块圆边白橡台板")]
    table, = tables
    up = Vector((0, 0, 1))
    gaps = []
    for x, y in ((0, 0), (.038, 0), (-.038, 0), (0, .038), (0, -.038)):
        level = space @ Vector((x, y, 0))
        foot = tray_mesh.ray_cast(level - .010*up, up, .03)[0]
        top = table.ray_cast(level + .010*up, -up, .03)[0]
        if foot is None or top is None or abs(foot.z - top.z) > .00018:
            raise ValueError("豆瓣绿托碟与窗桌未贴合")
        gaps.append(abs(foot.z - top.z))
    print(f"托碟五点贴窗桌，最大误差 {1000 * max(gaps):.3f} mm。", flush=True)


def watering_can_clearance(root, depsgraph):
    surfaces = {root.name: [], "A221": []}
    for inst in depsgraph.object_instances:
        if inst.parent and inst.object.type == "MESH" and inst.parent.original.name in surfaces:
            surfaces[inst.parent.original.name].append(
                (inst.object.name, tree(geometry(inst.object), inst.matrix_world.copy())))
    plant, can = surfaces[root.name], surfaces["A221"]
    if not plant or not can:
        raise ValueError("窗桌盆栽或水壶缺少实际装配网格")
    if collisions := [(leaf, part) for leaf, plant_mesh in plant for part, can_mesh in can
                      if plant_mesh.overlap(can_mesh)]:
        raise ValueError(f"豆瓣绿与相邻水壶相交：{collisions}")
    print("豆瓣绿与相邻浇水壶的网格无相交。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--glb", type=Path)
    modes.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        bpy.context.view_layer.update()
        inspect_leaves(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    root, = linked_asset_roots(PLANT, args.candidate)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    inspect_leaves(root.instance_collection.all_objects, depsgraph)
    tray_support(root, depsgraph)
    watering_can_clearance(root, depsgraph)
    if args.render:
        sys.argv = ["blender", "--", "dining-window-plant", "--output", str(args.render.resolve()), "--prefix", "",
                    "--device", "CUDA", "--focus-zone", "4", "6.7", "10", "10", "--width", "1600", "--samples", "64"]
        render()


if __name__ == "__main__":
    main()
