"""按住宅真实地面和门底网格检查入户垫落位。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_counter_seating_and_doors import ENTRY
from build_s003_entry_mat import DEPTH, MAT, WIDTH
from build_s003_kitchen_utensil_rail import collection_space
from check_s003_breakfast_plate import linked_asset_roots
from render_s003_review import main as render


DOWN = Vector((0, 0, -1))


def check_floor(root, space, width=WIDTH, depth=DEPTH):
    points = [space @ Vector((u * width, v * depth, 0)) for u in (-.43, 0, .43) for v in (-.43, 0, .43)]
    hits = {}
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for item in depsgraph.object_instances:
        if item.object.type != "MESH" or (item.parent and item.parent.original == root):
            continue
        world = item.matrix_world
        corners = [world @ Vector(corner) for corner in item.object.bound_box]
        low = [min(point[axis] for point in corners) for axis in range(3)]
        high = [max(point[axis] for point in corners) for axis in range(3)]
        for index, base in enumerate(points):
            if not (low[0] <= base.x <= high[0] and low[1] <= base.y <= high[1] and
                    low[2] <= base.z + .035 and high[2] >= base.z - .040):
                continue
            # 仅对采样线附近的求值网格建局部射线索引。
            inverse = world.inverted()
            start = inverse @ (base - .035 * DOWN)
            ray = inverse.to_3x3() @ (.075 * DOWN)
            found, local, normal, _ = item.object.ray_cast(start, ray.normalized(), distance=ray.length)
            if found:
                level = (world @ local).z
                if index not in hits or level > hits[index][0]:
                    up = (inverse.to_3x3().transposed() @ normal).normalized()
                    hits[index] = (level, up, item.object.name)
    if len(hits) != len(points) or any(normal.z < .95 for _, normal, _ in hits.values()):
        raise ValueError(f"{root.name} 底部九点未全部命中平坦承托面")
    gaps = [(points[index].z - z) * 1000 for index, (z, _, _) in hits.items()]
    floors = {name for _, _, name in hits.values()}
    if max(map(abs, gaps)) > .2:
        raise ValueError(f"底面与 {', '.join(sorted(floors))} 的九点间隙为 {min(gaps):.2f}–{max(gaps):.2f} mm")
    print(f"承托面 {', '.join(sorted(floors))}。九点最大贴合误差 {max(map(abs, gaps)):.3f} mm。", flush=True)


def check_door(scene, root, space):
    top = max((space @ part.matrix_world @ Vector(corner)).z for part in root.instance_collection.all_objects
              if part.type == "MESH" for corner in part.bound_box)
    door = scene.objects[ENTRY]
    door_space = collection_space(door)
    axes = [obj for obj in door.instance_collection.all_objects if obj.name.endswith("_内开铰轴")]
    axis, = axes
    upright = (door_space @ axis.matrix_world).to_3x3().col[2].normalized()
    if upright.z < .999999:
        raise ValueError("入户门转轴倾斜，需按活动网格检查扫掠")
    bottom = min((door_space @ part.matrix_world @ Vector(corner)).z for part in axis.children
                 if part.type == "MESH" for corner in part.bound_box)
    # 门扇各点绕竖轴运动时高度恒定，用最低扫唇和最高绒顶核对全行程。
    gap = bottom - top
    if gap < .002:
        raise ValueError(f"入户门全行程的保守净空为 {gap * 1000:.2f} mm")
    print(f"活动件最低处 {bottom*1000:.2f} mm，绒顶 {top*1000:.2f} mm。入户门全行程保守净空 {gap*1000:.2f} mm。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene = bpy.context.scene
    root, = linked_asset_roots(MAT, args.candidate)
    space = collection_space(root)
    check_floor(root, space)
    check_door(scene, root, space)
    if args.render:
        name = "entry-doormat-fitted"
        scene_camera(scene, name, space @ Vector((-.44, 1.10, .81)), space @ Vector((0, -.08, .15)), 37)
        sys.argv = ["blender", "--", name, "--output", str(args.render.resolve()), "--prefix", "",
                    "--device", "CUDA", "--focus-zone", "7.0", ".1", "10", "2.5",
                    "--width", "1500", "--samples", "54"]
        render()


if __name__ == "__main__":
    main()
