"""复验东侧地柜的活动部件及与洗碗机相邻的转角。"""

import argparse
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_dishwasher import ASSET as DISHWASHER, LOWER_RACK_TRAVEL
from check_s001_door_sweep import geometry, tree
from check_s003_oven import intersects
from check_s003_wardrobe import bounds
from refine_s003_east_cabinet import CASE, DOOR_AXIS, DOOR_TRAVEL, DRAWER_AXIS, DRAWER_TRAVEL, LIBRARY
from render_s003_review import main as render


def pose_in_house(root):
    return root.matrix_world @ Matrix.Translation(-root.instance_collection.instance_offset)


def samples(parts, axis, placement, values, motion):
    pivot = placement @ axis.matrix_world
    inverse = pivot.inverted()
    poses = [(value, pivot @ motion(value) @ inverse) for value in values]
    reach = bounds([pose @ point for _, pose in poses for _, _, _, corners in parts for point in corners])
    return poses, reach


def check_motion(axis, unit, moving, obstacles, poses, reach):
    fixed = [(name, box, tree(mesh, world)) for name, mesh, world, corners in obstacles
             if intersects(box := bounds(corners), reach)]
    for value, pose in poses:
        for name, mesh, world, corners in moving:
            limit = bounds([pose @ point for point in corners])
            near = [(other, bvh) for other, box, bvh in fixed if intersects(limit, box)]
            if near:
                moved = tree(mesh, pose @ world)
                for other, bvh in near:
                    if moved.overlap(bvh):
                        raise ValueError(f"{axis.name} {value}{unit}：{name} 与 {other} 相交")
    print(f"{axis.name}：{len(poses)} 个位置通过", flush=True)


def part(item):
    world = item.matrix_world.copy()
    return (item.object.original.name, geometry(item.object), world,
            [world @ Vector(corner) for corner in item.object.bound_box])


def check_cabinet(objects, root):
    doors = sorted((obj for obj in objects if obj.name.startswith(DOOR_AXIS)), key=lambda obj: obj.name)
    drawers = sorted((obj for obj in objects if obj.name.startswith(DRAWER_AXIS)), key=lambda obj: obj.name)
    if len(doors) != 4 or len(drawers) != 6:
        raise ValueError("地柜应有四个门轴和六个抽屉滑轴")
    groups = {axis: [] for axis in [*doors, *drawers]}
    fixed = []
    placement = pose_in_house(root) if root else Matrix.Identity(4)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for item in depsgraph.object_instances:
        if item.object.type != "MESH" or (root and (not item.parent or item.parent.original != root)):
            continue
        member = item.object.original
        (groups[member.parent] if member.parent in groups else fixed).append(part(item))
    # 用门板和轴的相对位置求开启方向，使 GLB 回导与 BLEND 使用同一规则。
    directions = {}
    for axis in doors:
        panel = next(child for child in axis.children if child.name.startswith("东柜_齐平门板"))
        directions[axis] = -1 if (axis.matrix_world.inverted() @ panel.matrix_world.translation).y < 0 else 1
    motions = {}
    for axis, moving in groups.items():
        if not moving:
            raise ValueError(f"{axis.name} 缺少联动分件")
        if axis in directions:
            unit = "°"
            values = range(0, DOOR_TRAVEL + 1, 2)
            poses, reach = samples(moving, axis, placement, values,
                                  lambda value: Matrix.Rotation(radians(value * directions[axis]), 4, "Z"))
        else:
            unit = "mm"
            values = range(0, round(DRAWER_TRAVEL * 1000) + 1, 10)
            poses, reach = samples(moving, axis, placement, values, lambda value: Matrix.Translation((-value / 1000, 0, 0)))
        motions[axis] = (unit, poses, reach)
    neighbors = []
    if root:
        for item in depsgraph.object_instances:
            if item.object.type != "MESH" or (item.parent and item.parent.original == root):
                continue
            world = item.matrix_world.copy()
            box = bounds([world @ Vector(corner) for corner in item.object.bound_box])
            if any(intersects(box, reach) for _, _, reach in motions.values()):
                neighbors.append(part(item))
    for axis, (unit, poses, reach) in motions.items():
        parked = [shape for other, parts in groups.items() if other != axis for shape in parts]
        check_motion(axis, unit, groups[axis], [*fixed, *parked, *neighbors], poses, reach)
    return doors, drawers, directions, [*fixed, *(shape for parts in groups.values() for shape in parts)]


def check_dishwasher(root, cabinet):
    objects = root.instance_collection.all_objects
    door = objects["洗碗机_门下翻轴"]
    basket = objects["洗碗机_下篮伸出轴"]
    moving = {door: [], basket: []}
    for item in bpy.context.evaluated_depsgraph_get().object_instances:
        if item.object.type == "MESH" and item.parent and item.parent.original == root:
            axis = item.object.original.parent
            if axis in moving:
                moving[axis].append(part(item))
    if not all(moving.values()):
        raise ValueError("洗碗机缺少开启部件")
    placement = pose_in_house(root)
    poses, reach = samples(moving[door], door, placement, range(91),
                           lambda value: Matrix.Rotation(radians(value), 4, "X"))
    check_motion(door, "°", moving[door], cabinet, poses, reach)
    travel_mm = round(LOWER_RACK_TRAVEL * 1000)
    poses, reach = samples(moving[basket], basket, placement, range(0, travel_mm + 1, 5),
                           lambda value: Matrix.Translation((0, -value / 1000, 0)))
    check_motion(basket, "mm", moving[basket], cabinet, poses, reach)
    return door, basket


def render_room(scene, doors, drawers, directions, dishwasher, destination):
    scene_camera(scene, "kitchen-east-cabinet-closed", (8.02, 6.41, 1.55), (9.32, 7.99, .70), 25)
    scene_camera(scene, "kitchen-east-turn-open", (8.22, 8.31, 1.30), (9.15, 9.06, .47), 29)
    scene_camera(scene, "kitchen-east-drawer-open", (8.04, 7.86, 1.37), (9.11, 7.44, .50), 38)
    scene_camera(scene, "kitchen-east-dishwasher-clear", (7.87, 7.75, 1.44), (8.70, 8.98, .48), 34)
    params = ["--output", str(destination.resolve()), "--device", "CUDA", "--focus-zone",
              "6.8", "4.58", "10", "9.85", "--width", "1440", "--samples", "44"]
    sys.argv = ["blender", "--", "kitchen-east-cabinet-closed", *params]
    render()
    doors[-1].rotation_euler.z += radians(directions[doors[-1]] * DOOR_TRAVEL)
    drawers[-2].location.x -= DRAWER_TRAVEL
    bpy.context.view_layer.update()
    sys.argv = ["blender", "--", "kitchen-east-turn-open", "kitchen-east-drawer-open", *params]
    render()
    doors[-1].rotation_euler.z -= radians(directions[doors[-1]] * DOOR_TRAVEL)
    drawers[-2].location.x += DRAWER_TRAVEL
    door, basket = dishwasher
    door.rotation_euler.x += radians(90)
    basket.location.y -= LOWER_RACK_TRAVEL
    bpy.context.view_layer.update()
    sys.argv = ["blender", "--", "kitchen-east-dishwasher-clear", *params]
    render()


def main():
    parser = argparse.ArgumentParser()
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--glb", type=Path, help="检查独立 GLB 的活动部件")
    source.add_argument("--candidate", type=Path, help="用候选 BLEND 临时替换住宅中的地柜")
    parser.add_argument("--render", type=Path, help="渲染住宅闭合与开启实景")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        check_cabinet(bpy.context.scene.objects, None)
        return
    scene = bpy.context.scene
    root = scene.objects[CASE]
    if args.candidate:
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, target):
            target.collections = [CASE]
        root.instance_collection = target.collections[0]
        bpy.context.view_layer.update()
    elif Path(bpy.path.abspath(root.instance_collection.library.filepath)).resolve() != LIBRARY / CASE / f"{CASE}.blend":
        raise ValueError("住宅东侧地柜链接未指向正式资产库")
    doors, drawers, directions, cabinet = check_cabinet(root.instance_collection.all_objects, root)
    dishwasher = check_dishwasher(scene.objects[DISHWASHER], cabinet)
    if args.render:
        render_room(scene, doors, drawers, directions, dishwasher, args.render)


if __name__ == "__main__":
    main()
