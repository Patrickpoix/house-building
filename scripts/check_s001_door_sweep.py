"""检查门扇、把手与建筑及指定链接资产的网格表面相交。"""

import argparse
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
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


def tree(mesh, world, *, epsilon=0.000001):
    vertices, polygons = mesh
    return BVHTree.FromPolygons([world @ point for point in vertices], polygons, epsilon=epsilon)


def structure(obj):
    return obj.name.startswith("wall_") or (
        obj.name.startswith("opening_") and ("_jamb" in obj.name or "_rail" in obj.name))


def doors_and_obstacles(scene, depsgraph, assets):
    obstacle = [obj for obj in scene.objects if obj.type == "MESH" and
                structure(obj)]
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


def door_envelopes(groups):
    envelopes = []
    for _, pivot, parts in groups.values():
        center = pivot.translation
        points = [world @ vertex for _, (vertices, _), world in parts for vertex in vertices]
        radius2 = max((p.x - center.x) ** 2 + (p.y - center.y) ** 2 for p in points)
        envelopes.append((center, radius2, min(p.z for p in points), max(p.z for p in points)))
    return envelopes


def in_envelopes(obj, world, envelopes):
    points = [world @ Vector(corner) for corner in obj.bound_box]
    low = [min(point[i] for point in points) for i in range(3)]
    high = [max(point[i] for point in points) for i in range(3)]
    for center, radius2, bottom, top in envelopes:
        if high[2] < bottom or low[2] > top:
            continue
        dx = max(low[0] - center.x, center.x - high[0], 0)
        dy = max(low[1] - center.y, center.y - high[1], 0)
        if dx * dx + dy * dy <= radius2:
            return True
    return False


def nearby_obstacles(scene, depsgraph, groups, specified):
    envelopes = door_envelopes(groups)
    nearby = []
    labels = set()
    for obj in scene.objects:
        if obj.type != "MESH" or obj.hide_render or structure(obj) or obj.parent and obj.parent.name in groups:
            continue
        evaluated = obj.evaluated_get(depsgraph)
        if in_envelopes(evaluated, obj.matrix_world, envelopes):
            nearby.append((obj.name, tree(geometry(evaluated), obj.matrix_world)))
            labels.add(obj.name)
    for item in depsgraph.object_instances:
        if not item.is_instance or item.object.type != "MESH" or not item.parent:
            continue
        parent = item.parent.original
        if parent.hide_render or parent.name in specified or parent.name in groups:
            continue
        if in_envelopes(item.object, item.matrix_world, envelopes):
            nearby.append((f"{parent.name}/{item.object.name}", tree(geometry(item.object), item.matrix_world)))
            labels.add(parent.name)
    return nearby, labels


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets", nargs="+", default=[], help="同时检查指定资产实例的静态网格")
    parser.add_argument("--nearby", action="store_true", help="纳入所有进入门扇包围圆柱的可见装配")
    parser.add_argument("--step", type=int, default=5, help="采样间隔，单位为度")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.step <= 0 or 90 % args.step:
        parser.error("采样间隔须为 90 的正整数约数")
    scene = bpy.context.scene
    depsgraph = bpy.context.evaluated_depsgraph_get()
    groups, static = doors_and_obstacles(scene, depsgraph, args.assets)
    parked_doors = {}
    if args.nearby:
        nearby, labels = nearby_obstacles(scene, depsgraph, groups, set(args.assets))
        static.extend(nearby)
        print(f"按扫掠包围圆柱纳入 {len(labels)} 个附近装配", flush=True)
        for label, (_, _, parts) in groups.items():
            parked_doors[label] = [(f"{label}/{part}", tree(mesh, world)) for part, mesh, world in parts]
    collisions = {}
    for label, (hinge, pivot, parts) in sorted(groups.items()):
        print(f"检查 {label}，铰轴 {hinge.name}，移动网格 {len(parts)} 件", flush=True)
        parked = hinge.rotation_euler.z
        inverse = pivot.inverted()
        obstacles = [*static, *(item for other, items in parked_doors.items() if other != label for item in items)]
        for degrees in range(0, 91, args.step):
            angle = math.copysign(math.radians(degrees), parked)
            delta = pivot @ Matrix.Rotation(angle - parked, 4, "Z") @ inverse
            for part_name, mesh, world in parts:
                moving = tree(mesh, delta @ world)
                for name, collider in obstacles:
                    # 铰座叶片与同一门的轴管是预定装配，仍检查轴管与门扇及把手。
                    if any(part_name.startswith(leaf) and name.startswith(f"{label}/{pin}") for leaf, pin in HINGE_JOINTS):
                        continue
                    if moving.overlap(collider):
                        collisions.setdefault((label, part_name, name), []).append(degrees)
    if collisions:
        for (label, part, obstacle), angles in sorted(collisions.items()):
            print(f"门扇与障碍相交：{label} {part} 与 {obstacle}，角度 {angles}")
        raise AssertionError(f"在 {len(collisions)} 对网格间发现 {sum(map(len, collisions.values()))} 个相交记录")
    print(f"{len(groups)} 樘门每 {args.step}° 检查一次，检查范围内的网格表面未检出相交。")


if __name__ == "__main__":
    main()
