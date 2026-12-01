"""复验窗桌 2K 木皮台面、端架与既有桌面物品承托。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_counter_seating_and_doors import STOOL, TABLE, WINDOW_TOP
from build_s003_floor_study import OPEN_AREA_FLOOR, floor_contact_height
from build_s003_kitchen_utensil_rail import collection_space
from check_s001_door_sweep import tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_counter_stool import check_room, room_parts, shapes
from check_s003_window_plant import tray_support
from render_s003_review import main as render


DIRECT_PROPS = ("A192", "A221", "A252", "A255", "A261", "A268", "A270", "A276", "A296")
UP = Vector((0, 0, 1))


def check_glb(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    parts = shapes(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get(), Matrix.Identity(4))
    surface = parts[WINDOW_TOP]
    frames = [mesh for name, mesh in parts.items() if "连续弯管端架" in name]
    ears = [mesh for name, mesh in parts.items() if "可拆连接耳" in name]
    feet = [mesh for name, mesh in parts.items() if "静音尼龙脚座" in name]
    braces = [mesh for name, mesh in parts.items() if "后侧抗侧移长撑" in name]
    if (len(frames), len(ears), len(feet), len(braces)) != (2, 2, 4, 2):
        raise ValueError("窗桌端架、连接耳、脚座或后撑数量不符")
    for frame in frames:
        if (sum(bool(frame.overlap(foot)) for foot in feet) != 2
                or sum(bool(frame.overlap(ear)) for ear in ears) != 1
                or not all(frame.overlap(brace) for brace in braces)):
            raise ValueError("弯管端架与脚座、连接耳或后撑未接合")
    if not all(ear.overlap(surface) for ear in ears):
        raise ValueError("台板连接耳未触及台板")
    print("两端架与四脚座、双后撑及台板可拆连接耳接合。", flush=True)


def check_contacts(table, depsgraph, prop_candidates=None):
    parts = room_parts(table, depsgraph)
    geometry, space = next((mesh, world) for name, mesh, world in parts if name == WINDOW_TOP)
    surface = tree(geometry, space, epsilon=0.)
    floor = bpy.context.scene.objects[OPEN_AREA_FLOOR].evaluated_get(depsgraph)
    feet = [min((world @ v for v in mesh[0]), key=lambda point: point.z)
            for name, mesh, world in parts if "静音尼龙脚座" in name]
    floor_errors = [abs(foot.z - floor_contact_height(floor, foot)) for foot in feet]
    if len(feet) != 4 or max(floor_errors) > .00025:
        raise ValueError(f"窗桌脚座贴地误差 {floor_errors}")

    errors = []
    prop_candidates = prop_candidates or {}
    for asset in DIRECT_PROPS:
        root = prop_candidates.get(asset)
        if root is None:
            root, = linked_asset_roots(asset, None)
        point = min((world @ v for _, mesh, world in room_parts(root, depsgraph) for v in mesh[0]),
                    key=lambda v: v.z)
        support = surface.ray_cast(point + UP * .016, -UP, .032)[0]
        if support is None or abs(point.z - support.z) > .00018:
            raise ValueError(f"{asset} 的承托点与窗桌台面不贴合")
        errors.append(abs(point.z - support.z))
    plant, = linked_asset_roots("A192", None)
    tray_support(plant, depsgraph)
    print(f"四脚贴地，最大误差 {max(floor_errors)*1000:.3f} mm；{len(errors)} 件台面物品贴合，"
          f"最大误差 {max(errors)*1000:.3f} mm。", flush=True)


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
    table, = linked_asset_roots(TABLE, args.candidate)
    stool, = linked_asset_roots(STOOL, None)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    check_contacts(table, depsgraph)
    check_room(stool, depsgraph, window_table=table)
    if args.render:
        sys.argv = ["blender", "--", "dining-window-counter", "dining-stool-joints",
                    "--output", str(args.render.resolve()), "--prefix", "", "--device", "CUDA",
                    "--focus-zone", "4.48", "7.6", "8.0", "9.9", "--texture-limit", "1024",
                    "--width", "1500", "--samples", "48"]
        render()


if __name__ == "__main__":
    main()
