"""从实际回导和床头柜搁板复验眼罩的接合与承托。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_kitchen_utensil_rail import collection_space
from build_s003_sleep_mask import ASSET
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_counter_stool import room_parts
from render_s003_review import main as render


SHELL = "眼罩_双层夹棉罩片"
BAND = "眼罩_连续弹力带与回穿段"
UP = Vector((0., 0., 1.))


def check_connections(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    bpy.context.view_layer.update()
    parts = {obj.name: tree(geometry(obj), obj.matrix_world, epsilon=0.)
             for obj in bpy.context.scene.objects if obj.type == "MESH"}
    shell, band = parts[SHELL], parts[BAND]
    tabs = [part for name, part in parts.items() if name.startswith("眼罩_织带回缝加固片")]
    if len(tabs) != 2 or not all(tab.overlap(shell) and tab.overlap(band) for tab in tabs):
        raise ValueError("两侧织带没有同时缝入罩片和加固片")
    for name in ("眼罩_连续织物滚边", "眼罩_间断面缝走线"):
        if not shell.overlap(parts[name]):
            raise ValueError(f"{name} 未接入罩片")
    print("滚边、面缝及两端弹力带接合。", flush=True)


def check_shelf(root):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    sideboard = bpy.context.scene.objects["A112"]
    board, = [tree(raw, pose, epsilon=0.) for name, raw, pose in room_parts(sideboard, depsgraph)
              if name == "床头柜_下层板"]
    limits = {}
    for name, raw, pose in room_parts(root, depsgraph):
        points = [pose @ vertex for vertex in raw[0]]
        lowest = min(point.z for point in points)
        gaps = []
        for point in points:
            if point.z > lowest + .00012:
                continue
            surface = board.ray_cast(point + .026*UP, -UP, .063)[0]
            if surface is None:
                raise ValueError(f"{name} 低点落在床头柜下层板外")
            gaps.append(point.z - surface.z)
        limits[name] = min(gaps)
    if abs(limits[SHELL]) > .00019 or min(limits.values()) < -.00015:
        raise ValueError(f"罩片与层板接触不良 {limits}")
    print(f"罩片距床头柜下层板 {limits[SHELL]*1000:.3f} mm，弹力带净空 {limits[BAND]*1000:.3f} mm。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--glb", type=Path)
    modes.add_argument("--candidate", type=Path)
    modes.add_argument("--baseline", action="store_true")
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        check_connections(args.glb)
        return
    root, = linked_asset_roots(ASSET, args.candidate)
    if not args.baseline:
        check_shelf(root)
    if args.render:
        pose = collection_space(root)
        scene_camera(bpy.context.scene, "bedroom-sleep-mask-weave", pose @ Vector((-.13, -.41, .159)),
                     pose @ Vector((.010, -.016, .013)), 57)
        sys.argv = ["blender", "--", "bedroom-ink-sleep-mask", "bedroom-sleep-mask-weave",
                    "--output", str(args.render.resolve()), "--prefix", "", "--device", "CUDA",
                    "--focus-zone", ".20", ".48", "3.55", "2.8", "--texture-limit", "2048",
                    "--width", "1460", "--samples", "46"]
        render()


if __name__ == "__main__":
    main()
