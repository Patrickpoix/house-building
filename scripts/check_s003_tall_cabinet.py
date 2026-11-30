"""复验家政高柜在住宅内的双轨移门及落位，按需渲染实景。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_storage import FLOOR_TOP, LIBRARY, UTILITY, UTILITY_DOORS, UTILITY_TRAVEL, utility_axis
from check_s001_door_sweep import geometry, tree
from check_s003_wardrobe import bounds, check_travel, overlap
from render_s003_review import main as render


def check_cabinet(root):
    collection = root.instance_collection
    axes = {label: collection.all_objects[utility_axis(label)] for label, _, _ in UTILITY_DOORS}
    groups = {label: [] for label in axes}
    labels = {axis: label for label, axis in axes.items()}
    local = Matrix.Translation(collection.instance_offset) @ root.matrix_world.inverted()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    meshes, floor = {}, []
    for item in depsgraph.object_instances:
        if not item.parent or item.parent.original != root or item.object.type != "MESH":
            continue
        obj = item.object.original
        pose = local @ item.matrix_world
        raw = geometry(item.object)
        limit = bounds([pose @ point for point in raw[0]])
        meshes[obj.name] = raw, pose, limit
        if obj.name.startswith("家政高柜_通高侧板"):
            floor.append(min((item.matrix_world @ point).z for point in raw[0]))
        if obj.parent in labels:
            groups[labels[obj.parent]].append(obj.name)
    if len(floor) != 2 or max(abs(z - FLOOR_TOP) for z in floor) > .0001:
        raise ValueError(f"家政高柜侧板底与地面不齐：{floor}")
    moving = {name for group in groups.values() for name in group}
    fixed = {name: (tree(raw, pose), limit) for name, (raw, pose, limit) in meshes.items() if name not in moving}
    cabinet = bounds([pose @ point for raw, pose, _ in meshes.values() for point in raw[0]])
    for item in depsgraph.object_instances:
        if item.object.type != "MESH":
            continue
        owner = item.parent.original if item.parent else item.object.original
        if owner == root or owner.hide_render:
            continue
        pose = local @ item.matrix_world
        limit = bounds([pose @ Vector(corner) for corner in item.object.bound_box])
        if overlap(cabinet, limit):
            label = f"{owner.name}/{item.object.original.name}" if item.is_instance else owner.name
            fixed[label] = tree(geometry(item.object), pose), limit
    for label, x, y in UTILITY_DOORS:
        check_travel(label, x, y, meshes, groups[label], fixed, travel=UTILITY_TRAVEL)

    front, back = (groups[label] for label, _, _ in UTILITY_DOORS)
    clearance = min(meshes[name][2][1][0] for name in back) - max(meshes[name][2][1][1] for name in front)
    if clearance <= 0:
        raise ValueError(f"两扇门的深度包围重叠：{clearance}")
    print(f"A118：侧板底 {floor[0]:.3f} m，两门轴向净距 {clearance * 1000:.2f} mm", flush=True)
    return axes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", type=Path, help="本次复验改用候选 BLEND")
    parser.add_argument("--render", type=Path, help="输出正式布光下的闭合和开门图")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene = bpy.context.scene
    root = scene.objects[UTILITY]
    if args.candidate:
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, target):
            target.collections = [UTILITY]
        root.instance_collection = target.collections[0]
        bpy.context.view_layer.update()
    elif Path(bpy.path.abspath(root.instance_collection.library.filepath)).resolve() != LIBRARY / UTILITY / f"{UTILITY}.blend":
        raise ValueError("住宅家政高柜链接未解析到正式资产库")
    axes = check_cabinet(root)
    if args.render is None:
        return
    params = ["--output", str(args.render.resolve()), "--device", "CUDA", "--focus-zone",
              "3.8", "2.4", "6.95", "4.4", "--width", "1480", "--samples", "44"]
    camera_name = "utility-tall-cabinet"
    scene_camera(scene, camera_name, (4.44, 3.46, 1.47), (6.56, 3.24, 1.18), 21)
    for view, motion in (("closed", None), ("shelves", UTILITY_DOORS[0]), ("handles", UTILITY_DOORS[1])):
        name = f"{camera_name}-{view}"
        if view == "handles":
            scene_camera(scene, name, (5.47, 3.58, 1.53), (6.75, 2.96, 1.43), 34)
        else:
            bpy.data.objects[camera_name].name = name
        if motion:
            label, x, _ = motion
            sign = 1 if x < 0 else -1
            axes[label].location.x += sign * UTILITY_TRAVEL
        bpy.context.view_layer.update()
        sys.argv = ["blender", "--", name, *params]
        render()
        if motion:
            axes[label].location.x -= sign * UTILITY_TRAVEL
        if view != "handles":
            bpy.data.objects[name].name = camera_name


if __name__ == "__main__":
    main()
