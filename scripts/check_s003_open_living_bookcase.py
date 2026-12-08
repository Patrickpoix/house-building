"""复验 A309 双抽、层板承托、四脚和住宅固定点。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_floor_study import OPEN_AREA_FLOOR, floor_contact_height
from build_s003_open_living_bookcase import ASSET, DRAWER, FOOT, ORIGINAL, RAIL_HEIGHTS, SHELF, TRAVEL, WALL_RAIL, trial
from check_s001_door_sweep import geometry, tree
from check_s003_counter_stool import room_parts
from check_s003_wardrobe import bounds, overlap


UP = Vector((0, 0, 1))


def check_drawers(glb):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb.resolve()))
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    axes = [obj for obj in scene.objects if obj.name.startswith(DRAWER)]
    if len(axes) != 2:
        raise ValueError("正式回导应有两只独立抽箱")
    moving = {axis: [] for axis in axes}
    fixed, rails = [], []
    graph = bpy.context.evaluated_depsgraph_get()
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        raw, pose = geometry(obj.evaluated_get(graph)), obj.matrix_world.copy()
        box = bounds([pose @ point for point in raw[0]])
        if obj.parent in moving:
            moving[obj.parent].append((obj.name, raw, pose, box))
        elif obj.name.startswith("开架_底柜承轨"):
            rails.append(box)
        else:
            fixed.append((obj.name, tree(raw, pose), box))
    for axis, parts in moving.items():
        guides = [box for name, _, _, box in parts if name.startswith("开架_抽箱移动滑条")]
        if len(guides) != 2:
            raise ValueError(f"{axis.name} 缺少两侧滑条")
        for box in guides:
            rail, = (item for item in rails if item[1][0] <= box[1][0] and item[1][1] >= box[1][1])
            if rail[0][1] - (box[0][0] + TRAVEL) < .025:
                raise ValueError("抽屉到达限位前滑条已失去承轨")
        for sample in range(21):
            travel = TRAVEL * sample / 20
            shift = Matrix.Translation((travel, 0, 0))
            for name, raw, pose, box in parts:
                sweep = ((box[0][0] + travel, box[0][1] + travel), *box[1:])
                nearby = [(label, shape) for label, shape, target in fixed if overlap(sweep, target)]
                if nearby:
                    moved = tree(raw, shift @ pose)
                    for label, shape in nearby:
                        if moved.overlap(shape):
                            raise ValueError(f"{axis.name} 在 {travel * 1000:.0f} mm：{name} 与 {label} 相交")
    print("双抽 BLEND 轴已随 GLB 回导。各按 10 mm 检查行程，完全拉开后仍保持承轨接合。", flush=True)


def check_mount(scene, parts, origins, graph):
    across = Vector((1, 0, 0))
    rails = [tree(raw, pose) for name, raw, pose in parts if name.startswith(WALL_RAIL)]
    walls = [tree(geometry(obj.evaluated_get(graph)), obj.matrix_world)
             for obj in scene.objects if obj.type == "MESH" and obj.name.startswith("wall_west")]
    error = 0.0
    for z in RAIL_HEIGHTS:
        anchors = [obj for obj in scene.objects if obj.name.startswith("书架安装_墙侧垫块")
                   and abs((origins @ obj.location).z - z) < .0001]
        if len(anchors) != 2:
            raise ValueError(f"{z:.3f} m 横梁没有两个墙侧固定点")
        for anchor in anchors:
            points = [anchor.matrix_world @ Vector(corner) for corner in anchor.bound_box]
            far, near = min(point.x for point in points), max(point.x for point in points)
            start = anchor.location + Vector((0, .012, 0))
            for surfaces, direction, face in ((walls, -across, far), (rails, across, near)):
                hits = [shape.ray_cast(start, direction, .08)[0] for shape in surfaces]
                if not any(hit is not None for hit in hits):
                    raise ValueError("防倾横梁垫块未接入实际墙体或柜架")
                error = max(error, min(abs(hit.x - face) for hit in hits if hit is not None))
    if error > .0002:
        raise ValueError(f"防倾横梁垫块最大贴合误差 {error * 1000:.3f} mm")
    return error


def check_room(shelf):
    scene = bpy.context.scene
    if shelf.instance_collection.name != ASSET:
        raise ValueError("住宅原位没有装入 A309")
    graph = bpy.context.evaluated_depsgraph_get()
    parts = list(room_parts(shelf, graph))
    floor = scene.objects[OPEN_AREA_FLOOR]
    foot_points = [min((pose @ vertex for vertex in raw[0]), key=lambda p: p.z)
                   for name, raw, pose in parts if name.startswith(FOOT)]
    gaps = [abs(point.z - floor_contact_height(floor, point)) for point in foot_points]
    if len(gaps) != 4 or max(gaps) > .000075:
        raise ValueError(f"A309 四脚贴地复验失败：{gaps}")
    shelves = [tree(raw, pose) for name, raw, pose in parts if name.startswith(SHELF)]
    origins = shelf.matrix_world.inverted()
    records = []
    for obj in scene.objects:
        if not obj.instance_collection or obj == shelf:
            continue
        x, y, z = origins @ obj.matrix_world.translation
        if -.14 < x < .155 and abs(y) < .535 and .400 < z < 1.45:
            records.append((obj.name, list(room_parts(obj, graph))))
    for obj in scene.collection.children["S003 陈设"].objects:
        if obj.name.startswith("书封"):
            records.append((obj.name, [(obj.name, geometry(obj.evaluated_get(graph)), obj.matrix_world)]))
    if not records:
        raise ValueError("书架原位陈列未载入")
    worst = 0.0
    for name, meshes in records:
        points = [pose @ point for _, raw, pose in meshes for point in raw[0]]
        bottom = min(point.z for point in points)
        contact = [point for point in points if point.z < bottom + .00002]
        for point in contact[::max(1, len(contact) // 12)]:
            hits = [layer.ray_cast(point + .005 * UP, -UP, .012)[0] for layer in shelves]
            if not any(hit is not None for hit in hits):
                raise ValueError(f"{name} 探测点落在层板之外")
            gap = min(abs(hit.z - point.z) for hit in hits if hit is not None)
            if gap > .00025:
                raise ValueError(f"{name} 与层板高差 {gap * 1000:.3f} mm")
            worst = max(worst, gap)
    mount = check_mount(scene, parts, origins, graph)
    print(f"A309 四脚最大误差 {max(gaps) * 1000:.3f} mm，{len(records)} 件陈设的最大承托误差"
          f" {worst * 1000:.3f} mm，四点墙挂误差不超过 {mount * 1000:.3f} mm。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--glb", type=Path)
    mode.add_argument("--trial", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        check_drawers(args.glb)
    else:
        check_room(trial(args.trial) if args.trial else bpy.context.scene.objects[ORIGINAL])


if __name__ == "__main__":
    main()
