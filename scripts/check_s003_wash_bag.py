"""核对洗衣网袋的包边、闭合链和家政台原位。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_brewing_and_care import WASH_BAG
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_counter_stool import room_parts
from check_s003_duster import WORKTOP
from check_s003_wardrobe import bounds
from render_s003_review import main as render


BOTTOM = "洗衣袋_下片透水网"
UP = Vector((0, 0, 1))


def check_product(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    graph = bpy.context.evaluated_depsgraph_get()
    parts = {obj.name: tree(geometry(obj.evaluated_get(graph)), obj.matrix_world, epsilon=0.)
             for obj in bpy.context.scene.objects if obj.type == "MESH"}
    rim = parts["洗衣袋_薄织带对折包边"]
    zipper = parts["洗衣袋_闭合螺旋链"]
    slider = parts["洗衣袋_独立拉链滑块"]
    pull = parts["洗衣袋_柔性短拉片"]
    guard = parts["洗衣袋_闭合端织物护袋"]
    for name, piece, support in (
        ("下网", parts[BOTTOM], rim), ("上网", parts["洗衣袋_上片透水网"], rim),
        ("链", zipper, rim), ("拉头", slider, zipper), ("拉片", pull, slider),
        ("拉片护袋", guard, pull), ("护袋织片", guard, rim),
    ):
        if not piece.overlap(support):
            raise ValueError(f"洗衣袋的{name}没有接入相邻部件")
    print("上下网均进入包边，闭合链、拉头、拉片和护袋连续接合。", flush=True)


def check_room(root):
    graph = bpy.context.evaluated_depsgraph_get()
    parts = room_parts(root, graph)
    cabinet = bpy.context.scene.objects["A117"]
    top, = (tree(raw, pose, epsilon=0.) for name, raw, pose in room_parts(cabinet, graph) if name == WORKTOP)
    (lower_mesh, lower_pose), = ((raw, pose) for name, raw, pose in parts if name == BOTTOM)
    points = [(point, lower_pose @ point) for point in lower_mesh[0]]
    heights = []
    for x in (-.039, 0., .039):
        for y in (-.039, 0., .039):
            _, vertex = min((row for row in points if abs(row[0].x - x) < .006 and abs(row[0].y - y) < .006),
                            key=lambda row: row[1].z)
            hit = top.ray_cast(vertex + .007 * UP, -UP, .014)[0]
            if hit is None:
                raise ValueError("网袋下片有采样点落在台面外")
            heights.append(vertex.z - hit.z)
    if min(heights) < -.00015 or max(heights) > .00030:
        raise ValueError(f"网袋九处下片距台面（mm）：{[round(gap * 1000, 3) for gap in heights]}")
    surfaces = [tree(raw, pose, epsilon=0.) for _, raw, pose in parts]
    envelope = bounds([pose @ point for _, raw, pose in parts for point in raw[0]])
    for item in graph.object_instances:
        obj = item.object
        if obj.type != "MESH" or obj.original.name == WORKTOP or (item.parent and item.parent.original == root):
            continue
        pose = item.matrix_world.copy()
        limit = bounds([pose @ Vector(point) for point in obj.bound_box])
        if any(hi < low or lo > high for (lo, hi), (low, high) in zip(envelope, limit)):
            continue
        near = tree(geometry(obj), pose, epsilon=0.)
        if any(surface.overlap(near) for surface in surfaces):
            raise ValueError(f"网袋与 {obj.original.name} 相交")
    print(f"下片九处距台面 {min(heights)*1000:.3f} 至 {max(heights)*1000:.3f} mm，与邻件无相交。",
          flush=True)


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--glb", type=Path)
    modes.add_argument("--candidate", type=Path)
    modes.add_argument("--former", action="store_true")
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        check_product(args.glb)
        return
    root, = linked_asset_roots(WASH_BAG, args.candidate)
    if not args.former:
        check_room(root)
    if args.render:
        sys.argv = ["blender", "--", "utility-washing-mesh", "--output", str(args.render), "--prefix", "",
                    "--device", "CUDA", "--texture-limit", "2048", "--width", "1440", "--samples", "44",
                    "--focus-zone", "3.68", "2.36", "6.35", "4.35"]
        render()


if __name__ == "__main__":
    main()
