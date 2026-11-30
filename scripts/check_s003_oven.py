"""复验独立烤箱和餐厨安装位的下翻门、托板和净空。"""

import argparse
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooking_station import CASE, OVEN, OVEN_SHELF_Z
from build_s003_cooktop import scene_camera
from build_s003_entry_details import shelf_top
from build_s003_living import LIBRARY
from build_s003_oven import OVEN_HINGE, oven_bay
from check_s001_door_sweep import geometry, tree
from check_s003_wardrobe import bounds
from render_s003_review import main as render


END = 88


def intersects(first, second):
    return all(lo <= upper and hi >= lower for (lo, hi), (lower, upper) in zip(first, second, strict=True))


def check(parts, transform, root=None):
    hinge = parts[OVEN_HINGE]
    depsgraph = bpy.context.evaluated_depsgraph_get()
    members = [obj for obj in parts if obj.type == "MESH"]
    moving, obstacles, feet, face_edges = [], [], [], None
    for obj in members:
        shape = obj.evaluated_get(depsgraph)
        mesh = geometry(shape)
        world = transform @ obj.matrix_world
        limit = bounds([world @ vertex for vertex in mesh[0]])
        if obj.parent == hinge:
            moving.append((obj.name, mesh, world, [world @ Vector(corner) for corner in shape.bound_box]))
        else:
            obstacles.append((obj.name, limit, tree(mesh, world)))
        if obj.name.startswith("烤箱_承重底轨"):
            feet.append(limit[2][0])
        if obj.name == "烤箱_整面钢化门玻璃":
            face_edges = limit[1]
    if not moving or len(feet) != 2 or face_edges is None:
        raise ValueError("烤箱缺少活动门件或两条承重轨")
    pivot = transform @ hinge.matrix_world
    inverse = pivot.inverted()
    poses = [pivot @ Matrix.Rotation(radians(angle), 4, "X") @ inverse for angle in range(END + 1)]
    swept = bounds([pose @ corner for pose in poses for _, _, _, corners in moving for corner in corners])
    if root is not None:
        cabinet = bpy.context.scene.objects[CASE]
        shelf = shelf_top(cabinet, "烤箱耐重托板", OVEN_SHELF_Z)
        low, high = oven_bay(cabinet, root.location.y)
        side_gaps = face_edges[0] - low, high - face_edges[1]
        if any(abs(z - shelf) > .00015 for z in feet):
            raise ValueError(f"承重轨与烤箱托板接缝不实：{[z - shelf for z in feet]}")
        for item in depsgraph.object_instances:
            if item.object.type != "MESH" or item.parent and item.parent.original == root:
                continue
            world = item.matrix_world.copy()
            limit = bounds([world @ Vector(corner) for corner in item.object.bound_box])
            if intersects(swept, limit):
                owner = item.parent.name + "/" if item.parent else ""
                obstacles.append((owner + item.object.name, limit, tree(geometry(item.object), world)))
        print(f"两条承重轨在 {shelf * 1000:.1f} mm 处与烤箱托板齐平", flush=True)
        print(f"门玻璃对齐柜侧板，横向净距 {side_gaps[0] * 1000:.1f}/{side_gaps[1] * 1000:.1f} mm", flush=True)
    collisions = {}
    for angle, pose in enumerate(poses):
        for name, mesh, world, corners in moving:
            limit = bounds([pose @ corner for corner in corners])
            near = [(other, fixed) for other, box, fixed in obstacles if intersects(limit, box)]
            if near:
                moving_tree = tree(mesh, pose @ world)
                for other, fixed in near:
                    if moving_tree.overlap(fixed):
                        collisions.setdefault((name, other), []).append(angle)
    for (part, other), samples in collisions.items():
        print(f"{part} 与 {other} 相交：{samples}", flush=True)
    if collisions:
        raise ValueError(f"烤箱门检出 {len(collisions)} 对相交网格")
    if root is not None and min(side_gaps) <= 0:
        raise ValueError("门玻璃边缘超出柜舱内侧")
    print(f"烤箱下翻门从 0° 到 {END}° 每 1° 检查通过", flush=True)
    return hinge


def main():
    parser = argparse.ArgumentParser()
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--glb", type=Path, help="检查独立 GLB 中的门扇")
    source.add_argument("--candidate", type=Path, help="链接候选 BLEND 检查住宅落位")
    parser.add_argument("--render", type=Path, help="渲染住宅的门扇闭合与开启状态")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        check(bpy.context.scene.objects, Matrix.Identity(4))
        return
    scene = bpy.context.scene
    root = scene.objects[OVEN]
    if args.candidate:
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, loaded):
            loaded.collections = [OVEN]
        root.instance_collection = loaded.collections[0]
        bpy.context.view_layer.update()
    elif Path(bpy.path.abspath(root.instance_collection.library.filepath)).resolve() != LIBRARY / OVEN / f"{OVEN}.blend":
        raise ValueError("烤箱链接未解析到正式资产库")
    placement = root.matrix_world @ Matrix.Translation(-root.instance_collection.instance_offset)
    hinge = check(root.instance_collection.all_objects, placement, root)
    if not args.render:
        return
    params = ["--output", str(args.render.resolve()), "--device", "CUDA", "--focus-zone",
              "6.9", "6.7", "10", "9.85", "--width", "1440", "--samples", "44"]
    scene_camera(scene, "kitchen-oven-closed", (8.04, 7.68, 1.36), (9.12, 8.07, .58), 34)
    scene_camera(scene, "kitchen-oven-open", (8.11, 7.62, 1.19), (9.09, 8.08, .46), 35)
    sys.argv = ["blender", "--", "kitchen-oven-closed", *params]
    render()
    hinge.rotation_euler.x += radians(END)
    bpy.context.view_layer.update()
    sys.argv = ["blender", "--", "kitchen-oven-open", *params]
    render()


if __name__ == "__main__":
    main()
