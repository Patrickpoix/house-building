"""检查玄关高柜的偏置门轴及随手格承托，按需渲染住宅。"""

import argparse
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_entry_details import shelf_top
from build_s003_storage import COAT, COAT_DOORS, LIBRARY, coat_axis
from check_s001_door_sweep import geometry, nearby_obstacles, tree
from render_s003_review import main as render


SHELF_ITEMS = {"A152": .79, "A224": .79, "A229": .79, "A292": 1.113}


def check_cabinet(scene, root):
    collection = root.instance_collection
    transform = root.matrix_world @ Matrix.Translation(-collection.instance_offset)
    axes = {label: collection.all_objects[coat_axis(label)] for label, _ in COAT_DOORS}
    labels = {axis: label for label, axis in axes.items()}
    groups = {label: (axis, transform @ axis.matrix_world, []) for label, axis in axes.items()}
    depsgraph = bpy.context.evaluated_depsgraph_get()
    fixed = []
    floor = []
    item_bottoms = {}
    for item in depsgraph.object_instances:
        if not item.parent or item.object.type != "MESH":
            continue
        owner = item.parent.original
        if owner.name in SHELF_ITEMS:
            vertices, _ = geometry(item.object)
            base = min((item.matrix_world @ vertex).z for vertex in vertices)
            item_bottoms[owner.name] = min(base, item_bottoms.get(owner.name, base))
        if owner != root:
            continue
        obj = item.object.original
        raw, pose = geometry(item.object), item.matrix_world.copy()
        if obj.name.startswith("玄关衣帽柜_通高侧板"):
            floor.append(min((pose @ point).z for point in raw[0]))
        if obj.parent in labels:
            groups[labels[obj.parent]][2].append((obj.name, raw, pose))
        else:
            fixed.append((obj.name, tree(raw, pose)))
    if len(floor) != 2 or max(abs(z - root.location.z) for z in floor) > .0001:
        raise ValueError(f"玄关柜两侧落地点偏离装配零面：{floor}")
    for asset, reference in SHELF_ITEMS.items():
        z = shelf_top(root, "可调搁板", reference)
        gap = item_bottoms[asset] - z
        if abs(gap) > .001:
            raise ValueError(f"{asset} 底面距随手格层板 {gap * 1000:.2f} mm")
        print(f"{asset} 底面距随手格层板 {gap * 1000:.2f} mm", flush=True)

    nearby, _ = nearby_obstacles(scene, depsgraph, groups, {COAT})
    fixed.extend(nearby)
    closed = {label: [(name, tree(raw, pose)) for name, raw, pose in parts]
              for label, (_, _, parts) in groups.items()}
    collisions = {}
    for label, angle in COAT_DOORS:
        _, pivot, moving = groups[label]
        if not moving:
            raise ValueError(f"{label} 缺少活动分件")
        inverse = pivot.inverted()
        obstacles = [*fixed, *(part for other, parked in closed.items() if other != label for part in parked)]
        for sample in range(0, angle + (1 if angle > 0 else -1), 1 if angle > 0 else -1):
            delta = pivot @ Matrix.Rotation(radians(sample), 4, "Z") @ inverse
            for name, raw, pose in moving:
                shape = tree(raw, delta @ pose)
                for obstacle, stationary in obstacles:
                    if shape.overlap(stationary):
                        collisions.setdefault((label, name, obstacle), []).append(sample)
        print(f"{label}门已逐度检查 0° 至 {angle}°", flush=True)
    for (label, name, obstacle), samples in collisions.items():
        print(f"{label}：{name} 与 {obstacle} 相交于 {samples}", flush=True)
    if collisions:
        raise ValueError(f"玄关柜检出 {len(collisions)} 对相交网格")
    return axes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", type=Path, help="本次复验改用候选 BLEND")
    parser.add_argument("--render", type=Path, help="输出同机位闭合和开门实景")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene = bpy.context.scene
    root = scene.objects[COAT]
    if args.candidate:
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, target):
            target.collections = [COAT]
        root.instance_collection = target.collections[0]
        bpy.context.view_layer.update()
    elif Path(bpy.path.abspath(root.instance_collection.library.filepath)).resolve() != LIBRARY / COAT / f"{COAT}.blend":
        raise ValueError("玄关柜链接未解析到正式资产库")
    axes = check_cabinet(scene, root)
    if args.render is None:
        return
    params = ["--output", str(args.render.resolve()), "--device", "CUDA", "--focus-zone",
              "6.9", ".2", "10", "4.9", "--width", "1500", "--samples", "44"]
    views = (("entry-storage", (), None),
             ("entry-storage-coats-open", COAT_DOORS[:2], ((7.82, 2.43, 1.47), (9.55, 2.82, 1.21), 24)),
             ("entry-storage-shoes-open", COAT_DOORS[2:3], ((8.40, 3.81, .91), (9.49, 3.64, .51), 30)))
    for name, doors, camera in views:
        if camera:
            scene_camera(scene, name, *camera)
        for label, angle in doors:
            axes[label].rotation_euler.z += radians(angle)
        bpy.context.view_layer.update()
        sys.argv = ["blender", "--", name, *params]
        render()
        for label, angle in doors:
            axes[label].rotation_euler.z -= radians(angle)


if __name__ == "__main__":
    main()
