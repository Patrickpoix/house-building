"""复验北窗高脚椅的胶合壳、承座和住宅落位。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_counter_seating_and_doors import STOOL, TABLE
from build_s003_counter_stool import BACK, PLY_THICKNESS, SEAT
from build_s003_dining import CHAIR
from build_s003_floor_study import OPEN_AREA_FLOOR, floor_contact_height
from build_s003_kitchen_utensil_rail import collection_space
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from render_s003_review import main as render


def shapes(parts, depsgraph, pose):
    return {part.name: tree(geometry(part.evaluated_get(depsgraph)), pose @ part.matrix_world)
            for part in parts if part.type == "MESH"}


def prefixed(parts, prefix):
    return [shape for name, shape in parts.items() if name.startswith("高脚椅_" + prefix)]


def check_glb(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    parts = shapes(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get(), Matrix.Identity(4))
    for key, axis, points in (
        (SEAT, Vector((0, 0, 1)), ((0, 0, .622), (.130, -.115, .631), (-.130, .115, .626))),
        (BACK, Vector((0, 1, 0)), ((0, -.175, .823), (.115, -.188, .849), (-.115, -.188, .799))),
    ):
        shell = parts[key]
        for coords in points:
            sample = Vector(coords)
            a = shell.ray_cast(sample + axis * .03, -axis, .06)[0]
            b = shell.ray_cast(sample - axis * .03, axis, .06)[0]
            if a is None or b is None or not PLY_THICKNESS - .00015 <= (a - b).length <= PLY_THICKNESS + .001:
                raise ValueError(f"{key} 的压弯壳厚不符，采样点 {coords}")

    front = prefixed(parts, "焊接钢管_前腿")
    rear = prefixed(parts, "焊接钢管_连续后腿")
    feet = prefixed(parts, "静音底脚")
    if len(front) != 2 or len(rear) != 2 or len(feet) != 4:
        raise ValueError("应有两前腿、两连续后腿和四只脚垫")
    for leg in [*front, *rear]:
        if sum(bool(leg.overlap(foot)) for foot in feet) != 1:
            raise ValueError("钢腿与脚垫未各自接合")
    for mounts, shell, rails in (
        (prefixed(parts, "座壳承座"), parts[SEAT], prefixed(parts, "座下焊接横梁")),
        (prefixed(parts, "靠板背装承座"), parts[BACK], rear),
    ):
        if len(mounts) != 4 or any(not mount.overlap(shell) or not any(mount.overlap(rail) for rail in rails)
                                  for mount in mounts):
            raise ValueError("座壳或靠板未由四点承座接入钢架")
    if any(post.overlap(parts[BACK]) for post in rear):
        raise ValueError("后腿钢管直接穿入靠板")
    footrest, = prefixed(parts, "前脚踏")
    if not all(footrest.overlap(leg) for leg in front):
        raise ValueError("前脚踏两端未接入前腿")
    print("座背六处壳厚、两组四点承座、两侧脚踏接合与四脚垫回导通过。", flush=True)


def room_parts(root, depsgraph):
    pose = collection_space(root)
    return [
        (obj.name, geometry(obj.evaluated_get(depsgraph)), pose @ obj.matrix_world)
        for obj in root.instance_collection.all_objects if obj.type == "MESH"
    ]


def check_room(stool, depsgraph, *, window_table=None):
    pose = collection_space(stool)
    parts = room_parts(stool, depsgraph)
    floor = bpy.context.scene.objects[OPEN_AREA_FLOOR].evaluated_get(depsgraph)
    pads = [min((world @ v for v in geom[0]), key=lambda point: point.z)
            for name, geom, world in parts if name.startswith("高脚椅_静音底脚")]
    errors = [abs(point.z - floor_contact_height(floor, point)) for point in pads]
    if len(errors) != 4 or max(errors) > .00025:
        raise ValueError(f"四只高脚椅脚垫贴地误差 {errors}")
    if window_table is None:
        window_table, = linked_asset_roots(TABLE, None)
    nearby = [window_table, *linked_asset_roots(CHAIR, None)]
    obstacles = [(root, shapes(root.instance_collection.all_objects, depsgraph, collection_space(root)))
                 for root in nearby]
    # 取零位至向后拉 250 mm 的连续操作区间，沿当前椅子轴心移动。
    pull_axis = -(pose.to_3x3() @ Vector((0, 1, 0))).normalized()
    for step in range(26):
        distance = step * .01
        translation = Matrix.Translation(pull_axis * distance)
        moving = [tree(geom, translation @ world) for _, geom, world in parts]
        for obstacle, stationary in obstacles:
            if any(mesh.overlap(other) for mesh in moving for other in stationary.values()):
                raise ValueError(f"高脚椅后拉 {distance*1000:.0f} mm 时与 {obstacle.name} 相交")
    print(f"高脚椅四脚贴地，误差最大 {max(errors)*1000:.3f} mm；25 cm 拉椅行程与窗桌和餐椅无相交。",
          flush=True)


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--glb", type=Path)
    modes.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        check_glb(args.glb)
        return
    stool, = linked_asset_roots(STOOL, args.candidate)
    check_room(stool, bpy.context.evaluated_depsgraph_get())
    if args.render:
        sys.argv = ["blender", "--", "dining-window-counter", "dining-stool-joints",
                    "--output", str(args.render.resolve()), "--prefix", "", "--device", "CUDA",
                    "--focus-zone", "4.48", "7.6", "8.0", "9.9", "--texture-limit", "1024",
                    "--width", "1500", "--samples", "48"]
        render()


if __name__ == "__main__":
    main()
