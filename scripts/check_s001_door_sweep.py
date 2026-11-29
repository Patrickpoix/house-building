"""检查门扇、把手与建筑及指定链接资产的网格表面相交。"""

import argparse
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s001_whitebox import WALLS

EXPECTED_DOORS = sum(low == 0 for *_, openings in WALLS for _, _, low, _ in openings)
HINGE_SUFFIXES = ("_门扇铰轴", "_内开铰轴", "_外开铰轴")
HINGE_JOINTS = (
    ("室内门_铰座叶片", "室内门_三点可见铰接轴管"),
    ("入户门_铰链门扇页", "入户门_室内三点重载铰管"),
    ("湿区门_铰管连接片", "湿区门_三点防潮铰管"),
)


def geometry(evaluated):
    mesh = evaluated.to_mesh()
    try:
        vertices = [vertex.co.copy() for vertex in mesh.vertices]
        polygons = [tuple(p.vertices) for p in mesh.polygons]
        return vertices, polygons
    finally:
        evaluated.to_mesh_clear()


def tree(mesh, world):
    vertices, polygons = mesh
    return BVHTree.FromPolygons([world @ point for point in vertices], polygons, epsilon=0.000001)


def doors_and_obstacles(scene, depsgraph, assets):
    obstacle = [obj for obj in scene.objects if obj.type == "MESH" and
                (obj.name.startswith("wall_") or (
                    obj.name.startswith("opening_") and ("_jamb" in obj.name or "_rail" in obj.name)))]
    static = [(obj.name, tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world)) for obj in obstacle]
    door_groups = {hinge.name: (hinge, hinge.matrix_world.copy(),
                   [(obj.name, geometry(obj.evaluated_get(depsgraph)), obj.matrix_world.copy()) for obj in hinge.children])
                   for hinge in scene.objects
                   if hinge.name.startswith("opening_") and hinge.name.endswith("_hinge")}
    linked = {}
    for root in scene.objects:
        collection = root.instance_collection
        if collection is None:
            continue
        controllers = [obj for obj in collection.all_objects
                       if obj.type == "EMPTY" and obj.name.endswith(HINGE_SUFFIXES)]
        if controllers:
            hinge, = controllers
            pivot = root.matrix_world @ Matrix.Translation(-collection.instance_offset) @ hinge.matrix_world
            linked[root.name] = hinge
            door_groups[root.name] = (hinge, pivot, [])

    found = set()
    for item in depsgraph.object_instances:
        if not item.is_instance or item.object.type != "MESH" or not item.parent:
            continue
        name = item.parent.original.name
        if name in linked and item.object.original.parent == linked[name]:
            # 实例遍历结束后求值对象可能失效，先复制网格与变换。
            door_groups[name][2].append((item.object.name, geometry(item.object), item.matrix_world.copy()))
        elif name in linked or name in assets:
            found.add(name)
            static.append((f"{name}/{item.object.name}", tree(geometry(item.object), item.matrix_world)))
    if missing := set(assets) - found:
        raise ValueError(f"资产无评估网格：{', '.join(sorted(missing))}")
    if len(door_groups) != EXPECTED_DOORS or any(not parts for _, _, parts in door_groups.values()):
        raise ValueError(f"已识别 {len(door_groups)} 樘门，平面有 {EXPECTED_DOORS} 樘。逐樘确认门扇网格。")
    return door_groups, static


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets", nargs="+", default=[], help="同时检查指定资产实例的静态网格")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene = bpy.context.scene
    depsgraph = bpy.context.evaluated_depsgraph_get()
    groups, static = doors_and_obstacles(scene, depsgraph, args.assets)
    collisions = {}
    for label, (hinge, pivot, parts) in sorted(groups.items()):
        print(f"检查 {label}，铰轴 {hinge.name}，移动网格 {len(parts)} 件", flush=True)
        parked = hinge.rotation_euler.z
        inverse = pivot.inverted()
        for degrees in range(0, 91, 5):
            angle = math.copysign(math.radians(degrees), parked)
            delta = pivot @ Matrix.Rotation(angle - parked, 4, "Z") @ inverse
            for part_name, mesh, world in parts:
                moving = tree(mesh, delta @ world)
                for name, collider in static:
                    # 铰座叶片与同一门的轴管是预定装配，仍检查轴管与门扇及把手。
                    if any(part_name.startswith(leaf) and name.startswith(f"{label}/{pin}") for leaf, pin in HINGE_JOINTS):
                        continue
                    if moving.overlap(collider):
                        collisions.setdefault((label, part_name, name), []).append(degrees)
    if collisions:
        for (label, part, obstacle), angles in sorted(collisions.items()):
            print(f"门扇与障碍相交：{label} {part} 与 {obstacle}，角度 {angles}")
        raise AssertionError(f"在 {len(collisions)} 对网格间发现 {sum(map(len, collisions.values()))} 个相交记录")
    print(f"{len(groups)} 樘门每 5° 检查一次，与墙体、框体及 {len(args.assets)} 个指定资产的网格表面未检出相交。")


if __name__ == "__main__":
    main()
