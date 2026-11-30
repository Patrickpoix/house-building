"""复验洗衣机在家政间的落位及门扇行程。"""

import argparse
from math import cos, degrees, radians, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_utility import (
    CABINET, DOOR_CENTER, DOOR_HINGE, DOOR_OPEN_ANGLE, DRUM_BACK, DRUM_COLUMNS,
    DRUM_FRONT, DRUM_RADIUS, DRUM_ROWS, DRUM_SHELL, LIBRARY, WASHER, drum_hole_center,
)
from check_s001_door_sweep import geometry, tree
from check_s003_wardrobe import bounds
from render_s003_review import main as render


FEET = "洗衣机_可调橡胶脚"
COUNTER = "家政柜_连续折叠台面"
SIDES = "家政柜_承重侧板"
TILES = "家政间_细灰石砖"


def verify_perforations(raw):
    drum = tree(raw, Matrix.Identity(4))
    for row in range(DRUM_ROWS):
        for column in range(DRUM_COLUMNS):
            x, y = drum_hole_center(row, column)
            depth = DRUM_FRONT + y / DRUM_ROWS * (DRUM_BACK - DRUM_FRONT)
            angle = tau * x / DRUM_COLUMNS
            normal = Vector((cos(angle), 0, sin(angle)))
            start = Vector((0, depth, DOOR_CENTER)) + normal * (DRUM_RADIUS - .007)
            if drum.ray_cast(start, normal, .014)[0] is not None:
                raise ValueError(f"滚筒第 {row + 1} 行第 {column + 1} 孔未贯通")
    print(f"A116：{DRUM_ROWS * DRUM_COLUMNS} 个冲孔均贯通", flush=True)


def inspect(scene, fixture, cabinet):
    moving, obstacles, feet, cabinet_sides, body = [], [], [], [], []
    top = None
    hinge = next(obj for obj in fixture.instance_collection.all_objects if obj.name == DOOR_HINGE)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for instance in depsgraph.object_instances:
        part = instance.object.original
        if part.type != "MESH":
            continue
        parent = instance.parent.original if instance.parent else None
        transform = instance.matrix_world.copy()
        if parent not in (fixture, cabinet):
            if not instance.is_instance and not part.name.startswith("wall_"):
                continue
            near = bounds([transform @ Vector(corner) for corner in instance.object.bound_box])
            if any(near[i][1] < fixture.location[i] - .65 or near[i][0] > fixture.location[i] + .82
                   for i in range(2)):
                continue
            obstacles.append((part.name, near, tree(geometry(instance.object), transform)))
            continue
        raw = geometry(instance.object)
        box = bounds([transform @ point for point in raw[0]])
        if parent == fixture:
            if part.parent == hinge:
                moving.append((part.name, raw, transform))
            else:
                body.append(box)
                if part.name.startswith(FEET):
                    feet.append(box)
                if part.name == DRUM_SHELL:
                    verify_perforations(raw)
            # 门封的压合与叶片绕轴销转动属于设计接触。
            if part.parent != hinge and not part.name.startswith(("洗衣机_折叠橡胶门封", "洗衣机_铰链轴销")):
                obstacles.append((part.name, box, tree(raw, transform)))
        else:
            obstacles.append((part.name, box, tree(raw, transform)))
            if part.name.startswith(COUNTER):
                top = box[2][0]
            if part.name.startswith(SIDES):
                cabinet_sides.append(box[0])
    if len(feet) != 4 or not moving or top is None or len(cabinet_sides) < 2:
        raise ValueError("家政间缺少台面、柜板、洗衣机门扇或四只调平脚")
    tile_z = max((obj.matrix_world @ Vector(corner)).z
                 for obj in scene.objects if obj.name.startswith(TILES) for corner in obj.bound_box)
    if max(abs(box[2][0] - tile_z) for box in feet) >= .0001:
        raise ValueError("四只调平脚与地砖完成面不齐")
    west, east = sorted(cabinet_sides)[:2]
    gap_left = min(box[0][0] for box in body) - west[1]
    gap_right = east[0] - max(box[0][1] for box in body)
    headroom = top - max(box[2][1] for box in body)
    if min(gap_left, gap_right, headroom) <= 0:
        raise ValueError("洗衣机机壳侵入侧板或台面")
    print(f"A116：脚底和砖面 {tile_z:.3f} m，左右净距 {gap_left:.3f}/{gap_right:.3f} m，"
          f"台下净距 {headroom:.3f} m", flush=True)

    pivot = fixture.matrix_world @ Matrix.Translation(-fixture.instance_collection.instance_offset) @ hinge.matrix_world
    inverse = pivot.inverted()
    end = round(degrees(DOOR_OPEN_ANGLE))
    for angle in range(0, end - 1, -1):
        rotate = pivot @ Matrix.Rotation(radians(angle), 4, "Z") @ inverse
        for name, raw, transform in moving:
            pose = rotate @ transform
            box = bounds([pose @ point for point in raw[0]])
            nearby = [(other, fixed) for other, limit, fixed in obstacles
                      if all(lo <= max_v and min_v <= hi for (lo, hi), (min_v, max_v) in zip(box, limit))]
            if nearby:
                posed = tree(raw, pose)
                for other, fixed in nearby:
                    if posed.overlap(fixed):
                        raise ValueError(f"{name} 在 {angle}° 与 {other} 相交")
    print(f"A116：门扇 0° 至 {end}° 每 1° 复验通过", flush=True)
    return hinge


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", type=Path, help="以候选 BLEND 替换本次进程中的洗衣机")
    parser.add_argument("--render", type=Path, help="输出住宅里闭门、开门实景")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene = bpy.context.scene
    fixture, cabinet = scene.objects[WASHER], scene.objects[CABINET]
    if args.candidate:
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, target):
            target.collections = [WASHER]
        fixture.instance_collection = target.collections[0]
        bpy.context.view_layer.update()
    elif Path(bpy.path.abspath(fixture.instance_collection.library.filepath)).resolve() != LIBRARY / WASHER / f"{WASHER}.blend":
        raise ValueError("住宅洗衣机链接未解析到正式资产库")
    hinge = inspect(scene, fixture, cabinet)
    if args.render is None:
        return
    at = fixture.location
    scene_camera(scene, "utility-washer-open-fitted", (at.x + .76, at.y + .64, 1.08),
                 (at.x + .08, at.y + .32, .49), 26)
    params = ["--output", str(args.render.resolve()), "--device", "CUDA", "--focus-zone",
              "3.85", "2.4", "6.55", "4.4", "--width", "1480", "--samples", "44"]
    sys.argv = ["blender", "--", "utility-washer-detail", *params]
    render()
    hinge.rotation_euler.z += DOOR_OPEN_ANGLE
    bpy.context.view_layer.update()
    sys.argv = ["blender", "--", "utility-washer-open-fitted", *params]
    render()


if __name__ == "__main__":
    main()
