"""回导检查袖口和绗缝，在正式备料台复验落位。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_kitchen_modules import EAST_TOP
from build_s003_kitchen_utensil_rail import collection_space
from build_s003_oven_mitt import CUFF, MITT, PANEL, QUILT, SEAM, TAB
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_wardrobe import bounds
from render_s003_review import main as render


UP = Vector((0., 0., 1.))
GAP_TOLERANCE = .00045


def check_cuff(objects):
    meshes = {obj.name: tree(geometry(obj), obj.matrix_world) for obj in objects if obj.type == "MESH"}
    shell = meshes[PANEL]
    gaps = []
    for x in (-.035, 0., .035):
        lower = shell.ray_cast(Vector((x, CUFF + .002, .012)), -UP, .016)[0]
        upper = shell.ray_cast(Vector((x, CUFF + .002, .012)), UP, .028)[0]
        if lower is None or upper is None:
            raise ValueError(f"袖口缺少上下棉衬，X={x:.3f} m")
        start = Vector((x, CUFF - .009, (lower.z + upper.z) / 2))
        if shell.ray_cast(start, Vector((0, 1, 0)), .012)[0] is not None:
            raise ValueError(f"袖口内腔在入口闭合，X={x:.3f} m")
        gaps.append(upper.z - lower.z)
    if min(gaps) < .007 or not .013 < gaps[1] < .024:
        raise ValueError(f"袖口内高超差 {gaps}")
    if not meshes[SEAM].overlap(meshes[TAB]) or not shell.overlap(meshes[QUILT]):
        raise ValueError("侧缝挂带或绗缝锁线离开裁片")
    print(f"袖口三点通入内腔，中心净高 {gaps[1]*1000:.2f} mm，挂耳和绗线与接缝或裁片搭接。", flush=True)


def check_counter(root):
    pose = collection_space(root)
    surfaces = []
    all_points = []
    body_points = []
    for part in root.instance_collection.all_objects:
        if part.type != "MESH":
            continue
        raw = geometry(part)
        matrix = pose @ part.matrix_world
        points = [matrix @ point for point in raw[0]]
        surfaces.append(tree(raw, matrix, epsilon=0.))
        all_points.extend(points)
        if part.name == PANEL:
            body_points = points
    envelope = bounds(all_points)
    countertop = None
    for item in bpy.context.evaluated_depsgraph_get().object_instances:
        obj = item.object
        if obj.type != "MESH" or (item.parent and item.parent.original == root):
            continue
        matrix = item.matrix_world.copy()
        if obj.original.name == EAST_TOP:
            countertop = tree(geometry(obj), matrix, epsilon=0.)
            continue
        limit = bounds([matrix @ Vector(point) for point in obj.bound_box])
        if any(hi < low or lo > high for (lo, hi), (low, high) in zip(envelope, limit)):
            continue
        other = tree(geometry(obj), matrix, epsilon=0.)
        if any(surface.overlap(other) for surface in surfaces):
            raise ValueError(f"隔热手套与 {obj.original.name} 相交")
    if countertop is None:
        raise ValueError("住宅缺少东侧石英台板")
    # 用下裁片正处在平压区的网格采样，排除自然翘起的指尖和收边。
    lowest = min(point.z for point in body_points)
    contact = [point for point in body_points if point.z <= lowest + .00024]
    if len(contact) < 12:
        raise ValueError("下裁片的贴台区域过少")
    gaps = []
    for point in contact:
        hit = countertop.ray_cast(point + .008*UP, -UP, .023)[0]
        if hit is None:
            raise ValueError("下裁片的支承面落到石英台板之外")
        gaps.append(point.z - hit.z)
    if max(map(abs, gaps)) > GAP_TOLERANCE:
        raise ValueError(f"下裁片与台板间隙为 {min(gaps)*1000:.3f} 至 {max(gaps)*1000:.3f} mm")
    print(f"下裁片 {len(gaps)} 个采样点与东台板间隙 {min(gaps)*1000:.3f} 至 {max(gaps)*1000:.3f} mm，与邻件网格无相交。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    versions = parser.add_mutually_exclusive_group()
    versions.add_argument("--glb", type=Path)
    versions.add_argument("--candidate", type=Path)
    versions.add_argument("--baseline", action="store_true")
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        bpy.context.view_layer.update()
        check_cuff(bpy.context.scene.objects)
        return
    root, = linked_asset_roots(MITT, args.candidate)
    if not args.baseline:
        check_counter(root)
    if args.render:
        scene = bpy.context.scene
        pose = collection_space(root)
        scene_camera(scene, "kitchen-oven-mitt-cuff", pose @ Vector((.17, -.64, .26)),
                     pose @ Vector((0, -.067, .022)), 55)
        sys.argv = ["blender", "--", "kitchen-oven-mitt", "kitchen-oven-mitt-cuff",
                    "--output", str(args.render.resolve()), "--prefix", "", "--device", "CUDA",
                    "--focus-zone", "7.0", "7.0", "9.85", "9.82", "--texture-limit", "2048",
                    "--width", "1480", "--samples", "42"]
        render()


if __name__ == "__main__":
    main()
