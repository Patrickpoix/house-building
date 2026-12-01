"""复验 A135 的罩口装配、住宅安装与餐桌照明。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_dining_lighting import CANOPY, DIFFUSER, PENDANT, SHADE
from build_s003_kitchen_utensil_rail import collection_space
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from render_s003_review import main as render


SEAL = "餐桌灯_缩口压边与密封环"


def check_shade(objects, depsgraph):
    parts = {obj.name: tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world)
             for obj in objects if obj.type == "MESH"}
    if parts[DIFFUSER].overlap(parts[SHADE]):
        raise ValueError("扩散片与搪瓷罩相交")
    for first, second in ((DIFFUSER, SEAL), (SEAL, SHADE), (SHADE, "餐桌灯_灯罩夹线帽"),
                          ("餐桌灯_灯罩夹线帽", "餐桌灯_悬吊线")):
        if not parts[first].overlap(parts[second]):
            raise ValueError(f"{first} 与 {second} 未接合")
    print("罩口、压边、扩散片、夹线帽与吊线接合通过。", flush=True)


def check_room(scene, root, depsgraph):
    pose = collection_space(root)
    parts = root.instance_collection.all_objects
    canopy = parts[CANOPY]
    ceiling = scene.objects["ceiling_hidden_for_inspection"].evaluated_get(depsgraph)
    canopy_points = [pose @ canopy.matrix_world @ vertex for vertex in geometry(canopy)[0]]
    ceiling_z = min((ceiling.matrix_world @ Vector(corner)).z for corner in ceiling.bound_box)
    top = max(point.z for point in canopy_points)
    center = pose.translation
    table = scene.objects["dining-table"].matrix_world.translation
    fixture = next(obj for obj in scene.objects if obj.type == "LIGHT" and obj.get("fixture") == PENDANT)
    lens = parts[DIFFUSER]
    lens_points = [pose @ lens.matrix_world @ vertex for vertex in geometry(lens)[0]]
    lens_z = min(point.z for point in lens_points)
    lens_radius = max((point.xy - center.xy).length for point in lens_points)
    ceiling_gap = abs(top - ceiling_z)
    light_gap = lens_z - fixture.matrix_world.translation.z
    if ceiling_gap > .0005 or (center.xy - table.xy).length > .001:
        raise ValueError("吊杯未贴顶，或罩体未对准餐桌")
    if ((center.xy - fixture.matrix_world.translation.xy).length > .001
            or not 0 < light_gap < .015 or fixture.data.size / 2 > lens_radius):
        raise ValueError("实际光源未对准扩散面")
    print(f"吊杯贴顶误差 {ceiling_gap*1000:.3f} mm，光源距扩散面 {light_gap*1000:.1f} mm。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--glb", type=Path)
    mode.add_argument("--candidate", type=Path)
    mode.add_argument("--baseline", action="store_true")
    parser.add_argument("--render", type=Path)
    parser.add_argument("--phase", nargs="+", choices=("day", "dusk"), default=("day", "dusk"))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        check_shade(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    roots = linked_asset_roots(PENDANT, args.candidate)
    if len(roots) != 1:
        raise ValueError(f"住宅应装配一盏 A135，实际为 {len(roots)} 盏")
    scene = bpy.context.scene
    if not args.baseline:
        check_room(scene, roots[0], bpy.context.evaluated_depsgraph_get())
    if args.render:
        daylight = scene.world.node_tree.nodes["Background"].inputs["Strength"]
        strength = daylight.default_value
        for phase in args.phase:
            daylight.default_value = strength * (.055 if phase == "dusk" else 1)
            sys.argv = ["blender", "--", f"dining-pendant-{phase}", "--output", str(args.render.resolve()),
                        "--prefix", "", "--device", "CUDA", "--focus-zone", "3.5", "5.2", "9.9", "9.9",
                        "--texture-limit", "1024", "--width", "1500", "--samples", "48"]
            render()


if __name__ == "__main__":
    main()
