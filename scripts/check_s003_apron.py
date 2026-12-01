"""复核门挂围裙的裁片、挂钩承托和餐厨原位。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_apron import APRON, BODY, HOOK_BAND_OFFSET, HOOK_CENTER, HOOK_NAME, NECK, POCKET, TIE
from build_s003_cooktop import scene_camera
from build_s003_kitchen_utensil_rail import collection_space
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_wardrobe import bounds
from render_s003_review import main as render


UP = Vector((0, 0, 1))


def inspect_parts(parts, depsgraph):
    surfaces = {obj.name: tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world)
                for obj in parts if obj.type == "MESH"}
    body = surfaces[BODY]
    for name in (NECK, POCKET, TIE, TIE + ".001"):
        if not body.overlap(surfaces[name]):
            raise ValueError(f"{name} 未缝入围裙裁片")
    print("颈带、两条腰带和贴袋均接入连续亚麻裁片。", flush=True)
    return surfaces[NECK]


def check_support(root, neck, depsgraph):
    peg = bpy.context.scene.objects[HOOK_NAME]
    space = collection_space(root)
    raw = geometry(peg.evaluated_get(depsgraph))
    hook = tree(raw, space.inverted() @ peg.matrix_world)
    gaps = []
    for across in (-.008, 0, .008):
        axis = HOOK_CENTER + Vector((0, HOOK_BAND_OFFSET + across, 0))
        top = hook.ray_cast(axis + .027 * UP, -UP, .040)[0]
        sling = neck.ray_cast(axis - .024 * UP, UP, .052)[0]
        if top is None or sling is None:
            raise ValueError("颈带未覆盖原挂钩的承托线")
        gaps.append(sling.z - top.z)
    if min(gaps) < -.00015 or max(gaps) > .0010:
        raise ValueError(f"颈带与挂钩上表面的间距为 {1000 * min(gaps):.3f}–{1000 * max(gaps):.3f} mm")
    if hook.overlap(neck):
        raise ValueError("颈带与挂钩侧面相交")
    print(f"颈带与挂钩三处贴合误差为 {1000 * max(map(abs, gaps)):.3f} mm。", flush=True)
    return peg


def check_clearance(root, peg, depsgraph):
    pose = collection_space(root)
    apron = []
    points = []
    for part in root.instance_collection.all_objects:
        if part.type != "MESH":
            continue
        mesh = geometry(part.evaluated_get(depsgraph))
        transform = pose @ part.matrix_world
        points.extend(transform @ point for point in mesh[0])
        apron.append((part.name, tree(mesh, transform)))
    envelope = bounds(points)
    for inst in depsgraph.object_instances:
        if inst.object.type != "MESH" or (inst.parent and inst.parent.original == root):
            continue
        if inst.object.original == peg:
            continue
        transform = inst.matrix_world.copy()
        limit = bounds([transform @ Vector(point) for point in inst.object.bound_box])
        if any(hi < other_low or lo > other_high for (lo, hi), (other_low, other_high) in zip(envelope, limit)):
            continue
        other = tree(geometry(inst.object), transform)
        if pieces := [name for name, part in apron if part.overlap(other)]:
            raise ValueError(f"围裙 {pieces} 与 {inst.object.name} 相交")
    print("围裙与餐厨原位相邻求值网格无相交。", flush=True)


def room_render(root, folder, detail):
    pose = collection_space(root)
    scene = bpy.context.scene
    views = {"kitchen-hanging-apron": ((.61, -1.87, .76), (0, -.035, .56), 39)}
    if detail:
        views["kitchen-apron-pocket"] = ((.36, -.83, .70), (0, -.026, .54), 78)
    for name, (location, target, lens) in views.items():
        scene_camera(scene, name, pose @ Vector(location), pose @ Vector(target), lens)
    sys.argv = ["blender", "--", *views, "--output", str(folder.resolve()), "--prefix", "", "--device", "CUDA",
                "--focus-zone", "7.4", "7.7", "10", "10", "--width", "1520", "--samples", "48"]
    render()


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--glb", type=Path)
    modes.add_argument("--candidate", type=Path)
    modes.add_argument("--baseline", action="store_true", help="旧包只渲染同机位用于对照")
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        bpy.context.view_layer.update()
        inspect_parts(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    root, = linked_asset_roots(APRON, args.candidate)
    if not args.baseline:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        neck = inspect_parts(root.instance_collection.all_objects, depsgraph)
        peg = check_support(root, neck, depsgraph)
        check_clearance(root, peg, depsgraph)
    if args.render:
        room_render(root, args.render, detail=not args.baseline)


if __name__ == "__main__":
    main()
