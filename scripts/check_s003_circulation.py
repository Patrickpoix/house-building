"""从正式家具、墙面和打开的门扇复核住宅连续通行。"""

import argparse
from collections import deque
import json
from math import copysign, radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_counter_seating_and_doors import ENTRY
from build_s003_garden import PAVER
from check_s001_door_sweep import doors_and_obstacles, geometry, tree
from check_s003_counter_stool import room_parts
from study_furniture_layout import RADIUS


STEP = .025
BODY_HEIGHT = (.04, 1.86)
START = (8.675, -2.075)
TARGETS = {
    "玄关": (8.25, .62, 8.95, 1.32),
    "衣帽收纳": (8.45, 2.65, 9.25, 3.65),
    "卫浴": (5.61, .79, 6.54, 1.62),
    "家政": (5.15, 3.12, 5.97, 3.68),
    "卧室床尾": (1.25, 2.54, 3.10, 3.26),
    "起居": (1.83, 5.24, 3.50, 6.10),
    "餐区": (5.23, 5.42, 7.12, 6.21),
    "厨房工作区": (7.85, 7.01, 8.86, 8.54),
}


def occupied_rects(scene, depsgraph):
    groups, _ = doors_and_obstacles(scene, depsgraph, [])
    opened = {}
    for name, (hinge, pivot, _) in groups.items():
        parked = hinge.rotation_euler.z
        delta = copysign(radians(90), parked) - parked
        opened[name] = (hinge, pivot @ Matrix.Rotation(delta, 4, "Z") @ pivot.inverted())
    for instance in depsgraph.object_instances:
        evaluated, parent = instance.object, instance.parent
        source = evaluated.original
        if evaluated.type != "MESH" or source.hide_render or parent and parent.original.hide_render:
            continue
        pose = instance.matrix_world.copy()
        linked = opened.get(parent.original.name) if parent else None
        if linked and source.parent == linked[0]:
            pose = linked[1] @ pose
        elif source.parent and source.parent.name in opened:
            pose = opened[source.parent.name][1] @ pose
        points = [pose @ Vector(corner) for corner in evaluated.bound_box]
        low_z, high_z = min(p.z for p in points), max(p.z for p in points)
        if high_z > BODY_HEIGHT[0] and low_z < BODY_HEIGHT[1]:
            yield min(p.x for p in points), min(p.y for p in points), max(p.x for p in points), max(p.y for p in points)


def navigation_grid(rects, radius):
    x = np.arange(.20 + STEP/2, 9.80, STEP)
    y = np.arange(-3.0 + STEP/2, 9.80, STEP)
    xx, yy = np.meshgrid(x, y)
    blocked = (yy < 0) & ((xx < 7.84) | (xx > 9.51))
    # 正交连线上的任一点距端点不大于半格，以上浮半格覆盖整个线段。
    padding = radius + STEP/2
    for left, bottom, right, top in rects:
        x0, x1 = x.searchsorted((left - padding, right + padding))
        y0, y1 = y.searchsorted((bottom - padding, top + padding))
        dx = np.maximum(np.maximum(left - x[x0:x1], x[x0:x1] - right), 0)
        dy = np.maximum(np.maximum(bottom - y[y0:y1], y[y0:y1] - top), 0)
        blocked[y0:y1, x0:x1] |= dy[:, None]**2 + dx**2 < padding**2
    return x, y, blocked


def shortest_paths(x, y, blocked):
    start = tuple(int(np.argmin(abs(axis - center))) for axis, center in zip((y, x), START[::-1], strict=True))
    if blocked[start]:
        raise ValueError("入户踏道起点被占用")
    parent = {start: None}
    queue = deque([start])
    targets = TARGETS.copy()
    reached = {}
    rows, cols = blocked.shape
    while queue and targets:
        cur = queue.popleft()
        iy, ix = cur
        for name, (left, bottom, right, top) in list(targets.items()):
            if left <= x[ix] <= right and bottom <= y[iy] <= top:
                reached[name] = cur
                targets.pop(name)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            neighbor = (iy + dy, ix + dx)
            if (0 <= neighbor[0] < rows and 0 <= neighbor[1] < cols
                    and not blocked[neighbor] and neighbor not in parent):
                queue.append(neighbor)
                parent[neighbor] = cur
    routes = {}
    for name, point in reached.items():
        path = []
        while point is not None:
            path.append([round(float(x[point[1]]), 4), round(float(y[point[0]]), 4)])
            point = parent[point]
        routes[name] = path[::-1]
    return routes, list(targets)


def entrance_profile(scene, depsgraph):
    step = scene.objects["入户_宽踏步及落尘平台"]
    outline = [step.matrix_world @ Vector(vertex) for vertex in step.bound_box]
    left, right = min(point.x for point in outline), max(point.x for point in outline)
    front = min(point.y for point in outline)
    landing = tree(geometry(step.evaluated_get(depsgraph)), step.matrix_world, epsilon=0.)
    pave_group = scene.objects[PAVER].instance_collection
    front_row = sorted((obj for obj in scene.objects if obj.instance_collection == pave_group
                        and obj.matrix_world.translation.y < front),
                       key=lambda obj: -obj.matrix_world.translation.y)[:2]
    door = scene.objects[ENTRY]
    sill = [tree(mesh, pose, epsilon=0.) for name, mesh, pose in room_parts(door, depsgraph)
            if name.startswith(("入户门_外坡排水踏件", "入户门_低位保温门槛盖", "入户门_内侧收口踏件"))]
    up = Vector((0., 0., 1.))
    step_rises, sill_rises, joints = [], [], []
    for paver in front_row:
        _, mesh, pose = next(part for part in room_parts(paver, depsgraph) if part[0].startswith("步道_独立方石"))
        tile = tree(mesh, pose, epsilon=0.)
        center = [(left + right)/2, paver.matrix_world.translation.y, 0.]
        center[0] += .18 if paver.matrix_world.translation.x > center[0] else -.18
        stones = tile.ray_cast(Vector(center) + .07*up, -up, .40)[0]
        tread = landing.ray_cast(Vector((center[0], -.43, .07)), -up, .34)[0]
        plate = max((hit.z for surface in sill if
                     (hit := surface.ray_cast(Vector((center[0], door.location.y, .07)), -up, .19)[0]) is not None),
                    default=None)
        if stones is None or tread is None or plate is None:
            raise ValueError("入口实测缺少踏道、宽踏步或成品门槛承托面")
        step_rises.append(tread.z - stones.z)
        sill_rises.append(plate - tread.z)
        joints.append(front - max((pose @ point).y for point in mesh[0]))
    if len(step_rises) != 2 or min(step_rises + sill_rises) <= 0 or min(joints) < 0:
        raise ValueError("入口两侧未形成踏道、踏步至门槛的顺序落脚面")
    print(f"落尘平台宽 {right-left:.3f} m。踏道至踏步最大 {1000*max(step_rises):.1f} mm，"
          f"踏步至门槛最大 {1000*max(sill_rises):.1f} mm，露石接缝最大 {1000*max(joints):.1f} mm。",
          flush=True)
    return {"platform_width_m": round(right - left, 4), "step_rise_m": round(max(step_rises), 4),
            "sill_rise_m": round(max(sill_rises), 4), "joint_m": round(max(joints), 4)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--routes", type=Path)
    parser.add_argument("--radius", type=float, default=RADIUS)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.radius <= 0:
        parser.error("通行包络半径须大于零")
    scene = bpy.context.scene
    depsgraph = bpy.context.evaluated_depsgraph_get()
    entry = entrance_profile(scene, depsgraph)
    x, y, blocked = navigation_grid(occupied_rects(scene, depsgraph), args.radius)
    routes, missing = shortest_paths(x, y, blocked)
    for name, path in routes.items():
        print(f"{name}：从南侧踏道连续可达，路线长 {(len(path) - 1)*STEP:.2f} m。", flush=True)
    if args.routes:
        args.routes.write_text(json.dumps({"diameter_m": 2*args.radius, "step_m": STEP, "body_z_m": BODY_HEIGHT,
                                           "entrance": entry, "routes_xy_m": routes, "unreached": missing}, ensure_ascii=False),
                               encoding="utf-8")
    if missing:
        raise RuntimeError(f"直径 {2*args.radius:.2f} m 的保守包络未达：{'、'.join(missing)}")
    print(f"{len(routes)} 个目标区的保守通行包络通过，直径 {2*args.radius:.2f} m。", flush=True)


if __name__ == "__main__":
    main()
