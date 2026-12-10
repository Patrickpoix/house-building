"""从正式回导和玄关链接实例复验帆布袋。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_entry_bench import BENCH, SEAT
from build_s003_entry_tote import BASE, BODY, HANDLE, HEIGHT, POCKET, TOTE, UP
from build_s003_kitchen_utensil_rail import collection_space
from build_s003_storage import COAT
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_wardrobe import bounds
from render_s003_review import main as render


def check_fabric(objects, depsgraph):
    parts = {obj.name: (obj, geometry(obj.evaluated_get(depsgraph))) for obj in objects if obj.type == "MESH"}
    shell_obj, raw_shell = parts[BODY]
    shell = tree(raw_shell, shell_obj.matrix_world)
    lining = shell.ray_cast(Vector((0, 0, HEIGHT + .020)), -UP, HEIGHT + .020)[0]
    if lining is None or not BASE < lining.z < .020:
        raise ValueError("袋口中央未贯通至内衬底")
    patch, mesh = parts[POCKET]
    if not shell.overlap(tree(mesh, patch.matrix_world)):
        raise ValueError("贴袋未缝入袋身")
    for name in (HANDLE, HANDLE + ".001"):
        obj, raw = parts[name]
        vertices, faces = raw
        joins = shell.overlap(tree(raw, obj.matrix_world))
        if {vertices[faces[index][0]].x > 0 for _, index in joins} != {False, True}:
            raise ValueError(f"{name} 有端头未接入外层帆布")
        points = [obj.matrix_world @ vertex for vertex in vertices]
        side = 1 if sum(point.y for point in points) > 0 else -1
        inward = Vector((0, side, 0))
        for point in points:
            face = shell.ray_cast(Vector((point.x, 0, point.z)), inward, .130)[0]
            if face is not None and side * (point.y - face.y) < -.0004:
                raise ValueError(f"{name} 穿入内棉衬 {point[:]}，内面 {face.y:.5f} m")
    print("中央开口贯通至棉衬底，贴袋和两个提带的四端接入帆布，织带未穿过内衬。", flush=True)


def check_support(root, depsgraph, body_name, label, xs, ys, base):
    pose = collection_space(root)
    bag = []
    points = []
    for part in root.instance_collection.all_objects:
        if part.type == "MESH":
            raw = geometry(part.evaluated_get(depsgraph))
            transform = pose @ part.matrix_world
            points.extend(transform @ point for point in raw[0])
            bag.append((part.name, tree(raw, transform)))
    shell = dict(bag)[body_name]
    envelope = bounds(points)
    supports = {BENCH: (SEAT, "换鞋凳"), COAT: ("可调搁板", "随手格")}
    support = None
    probe = pose @ Vector((xs[0], ys[0], base))
    for inst in depsgraph.object_instances:
        if inst.object.type != "MESH" or (inst.parent and inst.parent.original == root):
            continue
        obj = inst.object
        matrix = inst.matrix_world.copy()
        limit = bounds([matrix @ Vector(point) for point in obj.bound_box])
        owner = inst.parent.original.name if inst.parent else None
        if owner in supports and supports[owner][0] in obj.original.name and abs(limit[2][1] - probe.z) < .008:
            surface = tree(geometry(obj), matrix)
            if surface.ray_cast(probe + .008 * UP, -UP, .016)[0] is not None:
                support, support_owner = surface, owner
                continue
        if any(hi < a or lo > b for (lo, hi), (a, b) in zip(envelope, limit)):
            continue
        other = tree(geometry(obj), matrix)
        if hits := [name for name, mesh in bag if mesh.overlap(other)]:
            raise ValueError(f"{obj.name} 与{label}分件 {hits} 相交")
    if support is None:
        raise ValueError(f"正式玄关没有找到{label}高度对应的承托面")
    support_label = supports[support_owner][1]
    gaps = []
    for x in xs:
        for y in ys:
            at = pose @ Vector((x, y, base))
            bottom = shell.ray_cast(at - .008 * UP, UP, .016)[0]
            top = support.ray_cast(at + .008 * UP, -UP, .016)[0]
            if bottom is None or top is None:
                raise ValueError(f"{label}底部未落入{support_label}的承托面")
            gaps.append(bottom.z - top.z)
    if max(map(abs, gaps)) > .0002:
        raise ValueError(f"{support_label}与{label}底部的最大间隙为 {max(map(abs, gaps)) * 1000:.3f} mm")
    print(f"{label}底部 {len(gaps)} 点贴{support_label}，最大误差 {max(map(abs, gaps)) * 1000:.3f} mm，与邻件无相交。", flush=True)
    return support_owner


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
        check_fabric(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    root, = linked_asset_roots(TOTE, args.candidate)
    if not args.baseline:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        check_fabric(root.instance_collection.all_objects, depsgraph)
        check_support(root, depsgraph, BODY, "帆布袋", (-.120, 0.0, .120), (-.028, 0.0, .028), BASE)
    if args.render:
        pose = collection_space(root)
        scene = bpy.context.scene
        name = "entry-canvas-tote"
        scene_camera(scene, name, pose @ Vector((-.65, -1.31, .61)), pose @ Vector((0, 0, .267)), 51)
        sys.argv = ["blender", "--", name, "--output", str(args.render.resolve()), "--prefix", "",
                    "--device", "CUDA", "--focus-zone", "6.7", "2.0", "9.1", "3.9", "--width", "1500", "--samples", "48"]
        render()


if __name__ == "__main__":
    main()
