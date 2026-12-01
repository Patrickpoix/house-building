"""核对 A221 壶嘴通道、握管接合和窗桌安装。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_watering_can import BODY, GRIP, SPOUT, WALL, spout_centers, spout_path
from check_s001_door_sweep import tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_counter_stool import room_parts, shapes
from check_s003_window_plant import watering_can_clearance
from check_s003_window_table import check_contacts
from render_s003_review import main as render


def check_glb(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    parts = shapes(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get(), Matrix.Identity(4))
    body, grip, spout = (parts[name] for name in (BODY, GRIP, SPOUT))
    joints = grip.overlap(body)
    grip_mesh = bpy.context.scene.objects[GRIP]
    joint_heights = [sum((grip_mesh.matrix_world @ grip_mesh.data.vertices[i].co).z
                         for i in grip_mesh.data.polygons[face].vertices)
                     / len(grip_mesh.data.polygons[face].vertices) for face, _ in joints]
    if not joint_heights or min(joint_heights) > .074 or max(joint_heights) < .135:
        raise ValueError("握管的上下两端未同时接入壶身")
    if not spout.overlap(body):
        raise ValueError("长嘴根部没有接入壶身")

    centers = spout_centers()
    start = centers[0] - (centers[1] - centers[0]).normalized() * .017
    end = centers[-1] + (centers[-1] - centers[-2]).normalized() * .005
    for a, b in zip([start, *centers], [*centers, end], strict=True):
        if any(surface.ray_cast(a, b - a, (b - a).length)[0] is not None for surface in (body, spout)):
            raise ValueError("弯嘴中心通道被封闭")

    side = Vector((0, 1, 0))
    for index in (10, 24, 38, 45):
        offset = spout_path(centers)[index] * .001
        origin = centers[index] + offset
        inner = spout.ray_cast(origin, side, .025)[0]
        outer = spout.ray_cast(origin + .025 * side, -side, .025)[0]
        if inner is None or outer is None or abs((outer - inner).length - WALL) > .00007:
            raise ValueError("长嘴的钢壁厚度不连续")
    print("壶嘴由壶内贯通至出水端，四处壁厚及握管两端接合通过。", flush=True)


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

    can, = linked_asset_roots("A221", args.candidate)
    plant, = linked_asset_roots("A192", None)
    table, = linked_asset_roots("A183", None)
    fridge, = linked_asset_roots("A171", None)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    check_contacts(table, depsgraph, {"A221": can})
    watering_can_clearance(plant, depsgraph)
    can_parts = [tree(mesh, pose, epsilon=0.) for _, mesh, pose in room_parts(can, depsgraph)]
    fridge_parts = [tree(mesh, pose, epsilon=0.) for _, mesh, pose in room_parts(fridge, depsgraph)]
    if not can_parts or not fridge_parts or any(a.overlap(b) for a in can_parts for b in fridge_parts):
        raise ValueError("水壶与相邻冰箱缺件或相交")
    print("窗桌承托及水壶与相邻豆瓣绿、冰箱净空通过。", flush=True)
    if args.render:
        sys.argv = ["blender", "--", "dining-watering-can", "--output", str(args.render.resolve()),
                    "--prefix", "", "--device", "CUDA", "--focus-zone", "4.48", "7.6", "8.0", "9.9",
                    "--texture-limit", "1024", "--width", "1500", "--samples", "48"]
        render()


if __name__ == "__main__":
    main()
