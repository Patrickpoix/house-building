"""复验水壶连续陶胎、握把开口、捏嘴和餐桌承托。"""

import argparse
from math import cos, sin, tau
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_breakfast import PITCHER
from build_s003_breakfast_pitcher import FOOT
from build_s003_cooktop import scene_camera
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import UP, linked_asset_roots, mat_height
from check_s003_folding_cabinet import overlaps
from check_s003_wardrobe import bounds
from render_s003_review import main as render


def inspect_pitcher(objects, depsgraph):
    shell, = [obj for obj in objects if obj.type == "MESH"]
    evaluated = shell.evaluated_get(depsgraph)
    bm = bmesh.new()
    try:
        # GLB 在 UV 岛和釉面边界写出同坐标的不同索引。
        bm.from_mesh(evaluated.data)
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.000002)
        if any(not edge.is_manifold or not edge.is_contiguous for edge in bm.edges) or bm.calc_volume(signed=True) <= 0:
            raise ValueError("陶胎或接柄边环开口，或存在反向壁面")
    finally:
        bm.free()
    mesh = geometry(evaluated)
    shape = tree(mesh, shell.matrix_world)
    thickness = []
    normal = Vector((-.17, .985, 0)).normalized()
    for height in (.032, .071, .110, .145, .166):
        center = height * UP
        inner = shape.ray_cast(center, normal, .09)[0]
        outer = shape.ray_cast(center + .09 * normal, -normal, .09)[0]
        if inner is None or outer is None or not .0038 < (outer - inner).dot(normal) < .011:
            raise ValueError(f"Z={height*1000:.0f} mm 处陶胎厚度失配")
        thickness.append((outer - inner).dot(normal))
    along_y = Vector((0, -1, 0))
    if shape.ray_cast(Vector((.084, .035, .093)), along_y, .070)[0] is not None:
        raise ValueError("握把内孔受遮挡")
    for x, z in ((.060, .135), (.074, .054)):
        if shape.ray_cast(Vector((x, .03, z)), along_y, .06)[0] is None:
            raise ValueError("缺少一侧陶柄接合")
    spout = shape.ray_cast(Vector((-.065, .00045, .21)), -UP, .04)[0]
    cavity = shape.ray_cast(Vector((.004, .005, .20)), -UP, .21)[0]
    if spout is None or spout.z < .174 or cavity is None or not .012 < cavity.z < .016:
        raise ValueError("捏嘴不连续或壶腔阻塞")
    print(f"一体陶胎拓扑闭合，五处壁厚 {min(thickness)*1000:.2f}–{max(thickness)*1000:.2f} mm，柄孔及捏嘴通过。", flush=True)
    return shape, mesh, shell.matrix_world.copy()


def verify_room(root, shape, mesh, local, depsgraph):
    table = bpy.context.scene.objects["dining-table"]
    pose = root.matrix_world @ Matrix.Translation(-root.instance_collection.instance_offset)
    limits = bounds([pose @ local @ point for point in mesh[0]])
    kettle = tree(mesh, pose @ local)
    table_surfaces = []
    for instance in depsgraph.object_instances:
        obj = instance.object
        parent = instance.parent.original if instance.parent else None
        if parent == root or obj.type != "MESH":
            continue
        world = instance.matrix_world
        if parent == table:
            table_surfaces.append(tree(geometry(obj), world))
        elif overlaps(limits, bounds([world @ Vector(point) for point in obj.bound_box])):
            if kettle.overlap(tree(geometry(obj), world)):
                raise ValueError(f"壶身与 {obj.name} 相交")
    gaps = []
    for index in range(12):
        angle = tau * (index + .19) / 12
        foot = Vector((FOOT * cos(angle), FOOT * sin(angle), -.006))
        sole = shape.ray_cast(foot, UP, .015)[0]
        if sole is None:
            raise ValueError("承托环不连续")
        point = pose @ sole
        height = mat_height(table_surfaces, point)
        if height is None or abs(point.z - height) > .00018:
            raise ValueError("壶底承托环未贴合餐桌")
        gaps.append(abs(point.z - height))
    print(f"餐桌十二点承托最大误差 {max(gaps)*1000:.2f} mm，邻近物件无相交。", flush=True)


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
        inspect_pitcher(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    root, = linked_asset_roots(PITCHER, args.candidate)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    shape, mesh, local = inspect_pitcher(root.instance_collection.all_objects, depsgraph)
    verify_room(root, shape, mesh, local, depsgraph)
    if args.render:
        origin = root.matrix_world.translation
        name = "dining-stoneware-pitcher"
        scene_camera(bpy.context.scene, name, origin + Vector((.22, -.46, .31)),
                     origin + Vector((0, .005, .088)), 58)
        sys.argv = ["blender", "--", name, "--output", str(args.render.resolve()), "--device", "CUDA",
                    "--focus-zone", "4.93", "6.30", "7.30", "8.05", "--width", "1500", "--samples", "48"]
        render()


if __name__ == "__main__":
    main()
