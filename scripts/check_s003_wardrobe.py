"""从实际住宅集合实例核对 A110 两扇门的行程、承托及落位。"""

import argparse
from math import ceil
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_wardrobe import ASSET, BEDROOM_FLOOR, DOORS, DOOR_TRAVEL, controller_name
from check_s001_door_sweep import geometry, tree


CONTACT_TOLERANCE = .000008
SAMPLE_SPACING = .010
NEIGHBORS = {"A108", "A109", "A111", "A112"}


def bounds(points):
    return tuple((min(p[i] for p in points), max(p[i] for p in points)) for i in range(3))


def installed_parts(root):
    inverse = root.matrix_world.inverted()
    cabinet, neighbors = {}, {}
    for item in bpy.context.evaluated_depsgraph_get().object_instances:
        if not item.is_instance or not item.parent or item.object.type != "MESH":
            continue
        parent = item.parent.original
        if parent == root:
            raw = geometry(item.object)
            local = inverse @ item.matrix_world
            cabinet[item.object.original.name] = (raw, local, bounds([local @ v for v in raw[0]]))
        elif parent.name in NEIGHBORS:
            vertices, _ = geometry(item.object)
            neighbors.setdefault(parent.name, []).extend(item.matrix_world @ v for v in vertices)
    return cabinet, neighbors


def overlap(a, b):
    return all(lo <= hi2 + CONTACT_TOLERANCE and lo2 <= hi + CONTACT_TOLERANCE
               for (lo, hi), (lo2, hi2) in zip(a, b))


def part_names(group, token, expected):
    names = [name for name in group if token in name]
    if len(names) != expected:
        raise ValueError(f"{token} 应有 {expected} 件，实测 {len(names)} 件")
    return names


def nearby_rail(fixed, token, y):
    return next((name, surface, box) for name, (surface, box) in fixed.items()
                if token in name and box[1][0] < y < box[1][1])


def check_travel(label, x, y, meshes, group, fixed, *, travel=DOOR_TRAVEL):
    leaf, = part_names(group, "_面板", 1)
    lower, _, track = nearby_rail(fixed, "_承重凸轨", y)
    _, upper, _ = nearby_rail(fixed, "_开口导槽", y)
    wheel_gaps = [meshes[name][2][2][0] - track[2][1]
                  for name in part_names(group, "_尼龙承重轮", 2)]
    if any(abs(gap) > CONTACT_TOLERANCE for gap in wheel_gaps):
        raise ValueError(f"{label} 门的轮面未贴合承重轨：{wheel_gaps}")
    guide_gaps = []
    for name in part_names(group, "_尼龙防摆轮", 2):
        box = meshes[name][2]
        center = Vector(tuple((low + high) / 2 for low, high in box))
        for sign in (-1, 1):
            _, _, _, distance = upper.ray_cast(center, Vector((0, sign, 0)), .030)
            if distance is None:
                raise ValueError(f"{name} 未进入上导槽")
            guide_gaps.append(distance - (box[1][1] - box[1][0]) / 2)
    if min(guide_gaps) <= CONTACT_TOLERANCE:
        raise ValueError(f"{label} 门的防摆轮未留侧隙：{guide_gaps}")

    steps = ceil(travel / SAMPLE_SPACING)
    for sample in range(steps + 1):
        shift = (1 if x < 0 else -1) * travel * sample / steps
        motion = Matrix.Translation((shift, 0, 0))
        for name in group:
            raw, local, box = meshes[name]
            shifted = ((box[0][0] + shift, box[0][1] + shift), box[1], box[2])
            potential = [(obj, surface) for obj, (surface, other) in fixed.items() if overlap(shifted, other)]
            if not potential:
                continue
            shape = tree(raw, motion @ local)
            for obj, surface in potential:
                if obj == lower and "_尼龙承重轮" in name:
                    continue
                if "端部缓冲块" in obj and name == leaf and sample in {0, steps}:
                    continue
                if shape.overlap(surface):
                    raise ValueError(f"{label} 门位移 {shift * 1000:.1f} mm：{name} 与 {obj} 相交")
    clearance = meshes[leaf][2][2][0] - track[2][1]
    print(f"{label}门 {steps + 1} 个位置，门板距轨冠 {clearance * 1000:.2f} mm，"
          f"防摆轮最小侧隙 {min(guide_gaps) * 1000:.2f} mm，轮面贴轨", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene = bpy.context.scene
    root = scene.objects[ASSET]
    if args.candidate:
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, requested):
            requested.collections = [ASSET]
        root.instance_collection = requested.collections[0]
    bpy.context.view_layer.update()
    groups = {label: [obj.name for obj in root.instance_collection.all_objects
                      if obj.type == "MESH" and obj.parent and obj.parent.name == controller_name(label)]
              for label, _, _ in DOORS}
    moving = {name for group in groups.values() for name in group}
    meshes, neighbors = installed_parts(root)
    fixed = {name: (tree(raw, local), box) for name, (raw, local, box) in meshes.items() if name not in moving}
    for label, x, y in DOORS:
        check_travel(label, x, y, meshes, groups[label], fixed)
    clearance = min(meshes[name][2][1][0] for name in groups["右"]) - max(meshes[name][2][1][1] for name in groups["左"])
    if clearance <= CONTACT_TOLERANCE:
        raise ValueError(f"两扇移门的深度包围重叠：{clearance}")
    print(f"两扇门全行程最小轴向净距 {clearance * 1000:.2f} mm", flush=True)

    cabinet = bounds([root.matrix_world @ local @ v for raw, local, _ in meshes.values() for v in raw[0]])
    floor = scene.objects[BEDROOM_FLOOR]
    floor_z = max((floor.matrix_world @ vertex.co).z for vertex in floor.data.vertices)
    if abs(cabinet[2][0] - floor_z) > CONTACT_TOLERANCE:
        raise ValueError("衣柜底与主卧木地板标高不一致")
    print(f"柜底与地板标高 {floor_z * 1000:.2f} mm，资产库 {root.instance_collection.library.filepath}", flush=True)
    for name, vertices in sorted(neighbors.items()):
        adjacent = [p.x for p in vertices if cabinet[1][0] < p.y < cabinet[1][1] and p.x < cabinet[0][1]]
        if adjacent:
            separation = cabinet[0][0] - max(adjacent)
            print(f"柜前至 {name} 在柜宽内的轴向投影净距 {separation * 1000:.1f} mm", flush=True)


if __name__ == "__main__":
    main()
