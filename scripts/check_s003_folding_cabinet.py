"""复验家政柜的抽屉与吊柜门，按需生成已装配的开启实景。"""

import argparse
from math import degrees, radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_utility import (
    CABINET, FLOOR_TOP, FOLDING_DOOR_ANGLE, FOLDING_DOOR_PREFIX, FOLDING_DRAWER_PREFIX,
    FOLDING_DRAWER_TRAVEL, LIBRARY,
)
from check_s001_door_sweep import geometry, tree
from check_s003_wardrobe import bounds
from render_s003_review import main as render


def overlaps(first, second):
    return all(a <= d and c <= b for (a, b), (c, d) in zip(first, second))


def check_cabinet(root):
    collection = root.instance_collection
    drawers = sorted((obj for obj in collection.all_objects if obj.name.startswith(FOLDING_DRAWER_PREFIX)),
                     key=lambda obj: obj.name)
    doors = sorted((obj for obj in collection.all_objects if obj.name.startswith(FOLDING_DOOR_PREFIX)),
                   key=lambda obj: obj.name)
    if len(drawers) != 3 or len(doors) != 3:
        raise ValueError("家政柜应含三只独立抽屉与三扇吊柜门")
    groups = {axis: [] for axis in [*drawers, *doors]}
    rest = []
    zone = ((root.location.x - .01, root.location.x + 1.79),
            (root.location.y - .02, root.location.y + 1.10),
            (root.location.z + .05, root.location.z + 2.38))
    floor = []
    counter_top = None
    for item in bpy.context.evaluated_depsgraph_get().object_instances:
        obj = item.object.original
        if obj.type != "MESH":
            continue
        parent = item.parent.original if item.parent else None
        if parent != root and not item.is_instance and not obj.name.startswith("wall_"):
            continue
        pose = item.matrix_world.copy()
        rough = bounds([pose @ Vector(corner) for corner in item.object.bound_box])
        if parent != root and not overlaps(rough, zone):
            continue
        raw = geometry(item.object)
        bbox = bounds([pose @ pt for pt in raw[0]])
        axis = obj.parent
        if parent == root:
            if obj.name.startswith("家政柜_承重侧板"):
                floor.append(bbox[2][0])
            if obj.name.startswith("家政柜_连续折叠台面"):
                counter_top = bbox[2][1]
            if axis in groups:
                groups[axis].append((obj.name, raw, pose))
                continue
        rest.append((obj.name, bbox, tree(raw, pose)))
    if len(floor) != 4 or max(abs(z - FLOOR_TOP) for z in floor) >= .0001 or counter_top is None:
        raise ValueError("落地侧板或台面标高偏离正式位置")
    print(f"A117：四侧板底 {floor[0]:.3f} m，台面 {counter_top:.4f} m", flush=True)
    transform = root.matrix_world @ Matrix.Translation(-collection.instance_offset)
    for axis, moving in groups.items():
        if not moving:
            raise ValueError(f"{axis.name} 缺少联动分件")
        fixed = list(rest)
        for other, parts in groups.items():
            if other != axis:
                fixed.extend((name, bounds([pose @ pt for pt in raw[0]]), tree(raw, pose))
                             for name, raw, pose in parts)
        pivot = transform @ axis.matrix_world
        inverse = pivot.inverted()
        sliding = axis in drawers
        unit = "mm" if sliding else "°"
        limits = (round(FOLDING_DRAWER_TRAVEL * 1000) + 1, 10) if sliding else (round(degrees(FOLDING_DOOR_ANGLE)) - 1, -2)
        poses = range(0, *limits)
        for value in poses:
            motion = Matrix.Translation((0, value / 1000, 0)) if sliding else Matrix.Rotation(radians(value), 4, "Z")
            displacement = pivot @ motion @ inverse
            for name, raw, pose in moving:
                moved = displacement @ pose
                bbox = bounds([moved @ pt for pt in raw[0]])
                near = [(label, bvh) for label, limit, bvh in fixed if overlaps(bbox, limit)]
                if near:
                    mesh = tree(raw, moved)
                    for label, bvh in near:
                        if mesh.overlap(bvh):
                            raise ValueError(f"{axis.name} {value}{unit}：{name} 与 {label} 相交")
        print(f"{axis.name}：{len(poses)} 个位置通过", flush=True)
    return drawers, doors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", type=Path, help="以候选 BLEND 替换本次进程中的家政柜")
    parser.add_argument("--render", type=Path, help="输出闭合和两处开启实景")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene = bpy.context.scene
    root = scene.objects[CABINET]
    if args.candidate:
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, target):
            target.collections = [CABINET]
        root.instance_collection = target.collections[0]
        bpy.context.view_layer.update()
    elif Path(bpy.path.abspath(root.instance_collection.library.filepath)).resolve() != LIBRARY / CABINET / f"{CABINET}.blend":
        raise ValueError("住宅家政柜链接未解析到正式资产库")
    drawers, doors = check_cabinet(root)
    if args.render is None:
        return
    scene_camera(scene, "utility-folding-drawer-open", (5.82, 3.82, 1.07), (5.55, 3.27, .54), 28)
    scene_camera(scene, "utility-folding-wall-cabinet-open", (4.50, 3.80, 1.78), (4.97, 2.84, 1.93), 33)
    params = ["--output", str(args.render.resolve()), "--device", "CUDA", "--focus-zone",
              "3.8", "2.4", "6.55", "4.4", "--width", "1480", "--samples", "44"]
    sys.argv = ["blender", "--", "utility-folding", *params]
    render()
    drawers[1].location.y += FOLDING_DRAWER_TRAVEL
    doors[1].rotation_euler.z += radians(-72)
    bpy.context.view_layer.update()
    sys.argv = ["blender", "--", "utility-folding-drawer-open", "utility-folding-wall-cabinet-open", *params]
    render()


if __name__ == "__main__":
    main()
