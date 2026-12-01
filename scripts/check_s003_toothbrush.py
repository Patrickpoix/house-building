"""从 GLB 与卫浴实景核对植毛孔、丝端和台面承托。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_kitchen_utensil_rail import collection_space
from build_s003_toothbrush import (ANCHORS, BODY, BRUSH, FIBER_GRID, FILAMENTS, GRIP, ROOT_LEVEL,
                                   TUFT_CENTERS)
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_vanity import verify_counter_seat
from render_s003_review import main as render


UP = Vector((0, 0, 1))


def inspect_brush(objects, depsgraph):
    def surface(name):
        obj = objects[name]
        return tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world)

    core, grip, roots, nylon = (surface(name) for name in (BODY, GRIP, ANCHORS, FILAMENTS))
    if core.overlap(roots) or core.overlap(nylon):
        raise ValueError("植毛根片或刷丝与注塑刷头相交")
    tested = 0
    for x, y, _ in TUFT_CENTERS:
        floor = core.ray_cast(Vector((x, y, .015)), -UP, .008)[0]
        root = roots.ray_cast(Vector((x, y, .015)), -UP, .008)[0]
        if floor is None or root is None or abs(floor.z - ROOT_LEVEL) > .000025 or root.z - floor.z < .0004:
            raise ValueError("缺少真实植毛盲孔或埋入的热熔根片")
        for dx, dy in FIBER_GRID:
            needle = Vector((x + dx, y + dy, ROOT_LEVEL + .000012))
            tip = nylon.ray_cast(needle, UP, .001)[0]
            if tip is None or not floor.z < tip.z < root.z:
                raise ValueError("刷丝未锚入热熔根片")
            tested += 1
    ridges = []
    for y in (-.054, -.031, .001, .011):
        x = .00024
        point = Vector((x, y, .014))
        top = grip.ray_cast(point, -UP, .009)[0]
        underside = grip.ray_cast(Vector((x, y, .006)), UP, .008)[0]
        substrate = core.ray_cast(point, -UP, .009)[0]
        if top is None or underside is None or substrate is None:
            raise ValueError(f"TPE 握片或嵌槽在 Y={y} 缺少连续面")
        clearance = underside.z - substrate.z
        if not .000010 < clearance < .000070 or not .00082 < top.z - substrate.z < .0012:
            raise ValueError(f"TPE 握片在 Y={y} 的槽底间距为 {clearance * 1000:.3f} mm")
        ridges.append((top.z - substrate.z) * 1000)
    print(f"{len(TUFT_CENTERS)} 处植毛盲孔及热熔根片、{tested} 根丝的根部逐一回读。"
          f"握片高于槽底 {min(ridges):.2f}–{max(ridges):.2f} mm。", flush=True)
    return core


def main():
    parser = argparse.ArgumentParser()
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--glb", type=Path)
    inputs.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        bpy.context.view_layer.update()
        inspect_brush(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    scene = bpy.context.scene
    root, = linked_asset_roots(BRUSH, args.candidate)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    core = inspect_brush(root.instance_collection.all_objects, depsgraph)
    space = collection_space(root)
    verify_counter_seat(scene, root, core, tuple((0, y) for y in (-.068, -.060, .010, .016)), depsgraph)
    if args.render:
        name = "bathroom-soft-toothbrush"
        scene_camera(scene, name, space @ Vector((.24, -.24, .34)), space @ Vector((-.035, 0, .006)), 62)
        sys.argv = ["blender", "--", name, "--output", str(args.render.resolve()), "--prefix", "",
                    "--device", "CUDA", "--focus-zone", "3.5", ".4", "6.8", "3.0",
                    "--width", "1500", "--samples", "64"]
        render()


if __name__ == "__main__":
    main()
