"""从住宅链接实例复验上下抽屉行程、柜体贴墙及台面物件。"""

import argparse
from math import ceil
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_bathroom_vanity import ASSET, BASIN, DRAWER_TRAVEL, LOWER_DRAWER, TOP, UPPER_DRAWER
from build_s003_kitchen_utensil_rail import collection_space
from check_s001_door_sweep import geometry, tree
from check_s003_wardrobe import bounds, overlap
from render_s003_review import main as render


DRAWERS = (UPPER_DRAWER, LOWER_DRAWER)
STEP = .010
UP = Vector((0, 0, 1))


def verify_counter_seat(scene, root, support, samples, depsgraph):
    vanity = scene.objects[ASSET]
    top = vanity.instance_collection.all_objects[BASIN]
    top_shape = tree(geometry(top.evaluated_get(depsgraph)), collection_space(vanity) @ top.matrix_world)
    placement = collection_space(root)
    gaps = []
    for x, y in samples:
        point = support.ray_cast(Vector((x, y, -.002)), UP, .003)[0]
        if point is None or abs(point.z) > .00004:
            raise ValueError(f"{root.name} 在 X={x}、Y={y} 未落在设计零面")
        world = placement @ point
        hit = top_shape.ray_cast(world + .004 * UP, -UP, .010)[0]
        if hit is None or abs(hit.z - world.z) > .00012:
            raise ValueError(f"{root.name} 未落在台盆实测平面")
        gaps.append(abs(hit.z - world.z) * 1000)
    parts = tuple(obj for obj in root.instance_collection.all_objects if obj.type == "MESH")
    shapes = [tree(geometry(obj.evaluated_get(depsgraph)), placement @ obj.matrix_world) for obj in parts]
    ranges = bounds([placement @ obj.matrix_world @ Vector(corner) for obj in parts for corner in obj.bound_box])
    for instance in depsgraph.object_instances:
        item = instance.object
        if item.type != "MESH" or item.original == top or (instance.parent and instance.parent.original == root):
            continue
        corners = [instance.matrix_world @ Vector(corner) for corner in item.bound_box]
        if overlap(ranges, bounds(corners)):
            nearby = tree(geometry(item), instance.matrix_world)
            if any(shape.overlap(nearby) for shape in shapes):
                raise ValueError(f"{root.name} 与相邻物品 {item.name} 相交")
    print(f"{root.name} 台盆承托 {len(samples)} 点最大贴合误差 {max(gaps):.3f} mm，邻近物品未见相交。", flush=True)


def shifted(box, travel):
    return box[0], (box[1][0] + travel, box[1][1] + travel), box[2]


def placed_geometry(root):
    inverse = root.matrix_world.inverted()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    moving = {name: [] for name in DRAWERS}
    cabinet = []
    nearby = []
    for instance in depsgraph.object_instances:
        item = instance.object
        if item.type != "MESH":
            continue
        parent = instance.parent.original if instance.parent else None
        local = inverse @ instance.matrix_world
        name = item.original.name
        if parent == root:
            raw = geometry(item)
            box = bounds([local @ point for point in raw[0]])
            controller = item.original.parent
            if controller and controller.name in moving:
                moving[controller.name].append((name, raw, local, box))
            else:
                cabinet.append((name, box, tree(raw, local)))
        else:
            name = parent.name if parent else name
            nearby.append((name, bounds([local @ Vector(point) for point in item.bound_box])))
    if any(not parts for parts in moving.values()):
        raise ValueError("正式浴室柜缺少抽屉滑动轴或分件")
    moving_boxes = [shifted(box, offset) for parts in moving.values() for _, _, _, box in parts
                    for offset in (0, -DRAWER_TRAVEL)]
    scan = tuple((min(box[i][0] for box in moving_boxes), max(box[i][1] for box in moving_boxes))
                 for i in range(3))

    # 实例遍历结束后再进行几何筛查时重新取得求值网格。
    obstacles = []
    for instance in depsgraph.object_instances:
        item = instance.object
        parent = instance.parent.original if instance.parent else None
        if item.type != "MESH" or parent == root:
            continue
        local = inverse @ instance.matrix_world
        box = bounds([local @ Vector(point) for point in item.bound_box])
        if overlap(scan, box):
            raw = geometry(item)
            name = f"{parent.name}/{item.original.name}" if parent else item.original.name
            obstacles.append((name, bounds([local @ point for point in raw[0]]), tree(raw, local)))
    return moving, cabinet, obstacles, nearby


def verify_drawers(moving, fixed):
    steps = ceil(DRAWER_TRAVEL / STEP)
    for name, parts in moving.items():
        other, = (group for axis, group in moving.items() if axis != name)
        for other_travel in (0, -DRAWER_TRAVEL):
            other_move = Matrix.Translation((0, other_travel, 0))
            rest = fixed + [(label, shifted(box, other_travel), tree(raw, other_move @ local))
                            for label, raw, local, box in other]
            for sample in range(steps + 1):
                travel = -DRAWER_TRAVEL * sample / steps
                pose = Matrix.Translation((0, travel, 0))
                for part, raw, local, box in parts:
                    limits = shifted(box, travel)
                    near = [(label, mesh) for label, other_box, mesh in rest if overlap(limits, other_box)]
                    if near:
                        current = tree(raw, pose @ local)
                        for label, mesh in near:
                            if current.overlap(mesh):
                                raise ValueError(f"{name} 行程 {travel * 1000:.1f} mm：{part} 与 {label} 相交")
    return steps + 1


def verify(scene, *, require_relative=True):
    root = scene.objects[ASSET]
    collection = root.instance_collection
    if not collection or not collection.library or (require_relative and not collection.library.filepath.startswith("//")):
        raise ValueError("浴室柜应使用正式相对链接")
    moving, cabinet, obstacles, nearby = placed_geometry(root)
    samples = verify_drawers(moving, cabinet + obstacles)

    basin, = (box for name, box, _ in cabinet if name == BASIN)
    hanger, = (box for name, box, _ in cabinet if name == "浴室柜_挂件墙侧钢轨")
    tile_faces = [box[1][0] for name, box in nearby if name.startswith("卫浴_西墙薄釉砖")
                  and all(box[i][0] < hanger[i][1] and box[i][1] > hanger[i][0] for i in (0, 2))]
    if not tile_faces or max(abs(hanger[1][1] - face) for face in tile_faces) > .00105:
        raise ValueError("浴室柜挂轨未贴合现有西墙砖面")
    item_boxes = {}
    for name, box in nearby:
        if name.startswith("A") and name[1:].isdigit():
            item_boxes.setdefault(name, []).append(box)
    table_items = {}
    for name, boxes in item_boxes.items():
        # 承托属于完整物件。牙刷底足接触台面，刷毛本身应高于台面。
        item = tuple((min(box[i][0] for box in boxes), max(box[i][1] for box in boxes)) for i in range(3))
        if (TOP - .002 < item[2][0] < TOP + .020
                and all(item[i][0] >= basin[i][0] and item[i][1] <= basin[i][1] for i in (0, 1))):
            table_items[name] = item[2][0]
    if not table_items or any(abs(top - TOP) > .0001 for top in table_items.values()):
        raise ValueError(f"台面物件接触异常：{table_items}")
    print(f"{collection.name}：上下抽各 {samples} 个位置，另一抽屉分别关闭与全开。"
          f"核对 {len(obstacles)} 个近邻网格，台面物件 {', '.join(sorted(table_items))}，挂轨贴墙。")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--house", type=Path)
    parser.add_argument("--trial", type=Path)
    args, render_args = parser.parse_known_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.house:
        bpy.ops.wm.open_mainfile(filepath=str(args.house.resolve()))
    scene = bpy.context.scene
    if args.trial:
        package = args.trial.resolve()
        with bpy.data.libraries.load(str(package), link=True) as (_, target):
            target.collections = [package.stem]
        scene.objects[ASSET].instance_collection = target.collections[0]
        bpy.context.view_layer.update()
    verify(scene, require_relative=not args.trial)
    if render_args:
        sys.argv[sys.argv.index("--") + 1:] = render_args
        render()


if __name__ == "__main__":
    main()
