"""复核微纤除尘掸的植绒与家政台承托。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_duster import COLLAR, DUSTER, HANDLE, PILE, SLEEVE
from build_s003_kitchen_utensil_rail import collection_space
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_counter_stool import room_parts
from check_s003_wardrobe import bounds
from render_s003_review import main as render


UP = Vector((0., 0., 1.))
WORKTOP = "家政柜_连续折叠台面"


def check_yarns(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    bpy.context.view_layer.update()
    meshes = {obj.name: (geometry(obj), obj.matrix_world.copy())
              for obj in bpy.context.scene.objects if obj.type == "MESH"}
    sleeve = tree(*meshes[SLEEVE], epsilon=0.)
    pile = tree(*meshes[PILE], epsilon=0.)
    collar = tree(*meshes[COLLAR], epsilon=0.)
    if not sleeve.overlap(collar) or not sleeve.overlap(pile):
        raise ValueError("针织套与收口或植绒根部未接合")
    for y in (-.016, .037, .091, .131):
        for axis in (UP, Vector((1, 0, 0)), Vector((-1, 0, 0))):
            edge = axis.cross(Vector((0., 1., 0.)))
            raised = []
            for offset_y in (-.0030, -.0015, 0., .0015, .0030):
                for offset in (-.0025, 0., .0025):
                    point = Vector((0., y + offset_y, .030)) + .070*axis + offset*edge
                    base = sleeve.ray_cast(point, -axis, .075)[0]
                    fiber = pile.ray_cast(point, -axis, .075)[0]
                    if base is not None and fiber is not None:
                        raised.append((fiber - base).dot(axis))
            if sum(distance > .004 for distance in raised) < 6:
                raise ValueError(f"绒层未覆盖针织套 Y={y:.3f} m，取样方向 {axis[:]}")
    print("束口与针织套接合，顶部与双侧四段均具独立绒层。", flush=True)


def check_top(root):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    cabinet = bpy.context.scene.objects["A117"]
    parts = room_parts(root, depsgraph)
    top, = [tree(raw, pose, epsilon=0.) for name, raw, pose in room_parts(cabinet, depsgraph)
            if name == WORKTOP]
    world_parts = {name: [pose @ vertex for vertex in raw[0]] for name, raw, pose in parts}
    for name in (HANDLE, PILE):
        points = world_parts[name]
        lowest = min(point.z for point in points)
        contact = [point for point in points if point.z <= lowest + .00024]
        gaps = []
        for point in contact:
            hit = top.ray_cast(point + .008*UP, -UP, .016)[0]
            if hit is None:
                raise ValueError(f"{name} 底部落在台板外")
            gaps.append(point.z - hit.z)
        if max(map(abs, gaps)) > .00038:
            raise ValueError(f"{name} 与家政台的间隙 {min(gaps)*1000:.3f} 至 {max(gaps)*1000:.3f} mm")
        print(f"{name}，{len(gaps)} 个低位点距台面 {min(gaps)*1000:.3f} 至 {max(gaps)*1000:.3f} mm。", flush=True)
    envelope = bounds([point for points in world_parts.values() for point in points])
    surfaces = [tree(raw, pose, epsilon=0.) for _, raw, pose in parts]
    for item in depsgraph.object_instances:
        obj = item.object
        if obj.type != "MESH" or obj.original.name == WORKTOP or (item.parent and item.parent.original == root):
            continue
        pose = item.matrix_world.copy()
        limit = bounds([pose @ Vector(point) for point in obj.bound_box])
        if any(hi < low or lo > high for (lo, hi), (low, high) in zip(envelope, limit)):
            continue
        surface = tree(geometry(obj), pose, epsilon=0.)
        if any(part.overlap(surface) for part in surfaces):
            raise ValueError(f"除尘掸与 {obj.original.name} 相交")
    print("除尘掸与邻件网格无相交。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--glb", type=Path)
    modes.add_argument("--candidate", type=Path)
    modes.add_argument("--baseline", action="store_true")
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        check_yarns(args.glb)
        return
    root, = linked_asset_roots(DUSTER, args.candidate)
    if not args.baseline:
        check_top(root)
    if args.render:
        pose = collection_space(root)
        scene = bpy.context.scene
        eye = scene.objects["utility-duster"].location
        scene_camera(scene, "utility-duster-yarn", eye, pose @ Vector((0., .056, .031)), 93)
        sys.argv = ["blender", "--", "utility-duster", "utility-duster-yarn",
                    "--output", str(args.render.resolve()), "--prefix", "", "--device", "CUDA",
                    "--focus-zone", "3.68", "2.36", "6.35", "4.35",
                    "--texture-limit", "2048", "--width", "1480", "--samples", "44"]
        render()


if __name__ == "__main__":
    main()
