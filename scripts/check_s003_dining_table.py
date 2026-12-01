"""检查白橡餐桌边缘接合、四脚落位与四席空间。"""

import argparse
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_dining import CHAIR, TABLE, TABLETOP, align_table
from build_s003_floor_study import OPEN_AREA_FLOOR, floor_contact_height
from build_s003_kitchen_utensil_rail import collection_space
from build_s003_table_setting import MAT
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_dining_chair import check_room
from check_s003_placemat import check_table
from render_s003_review import main as render


def check_assembly(objects, depsgraph):
    parts = {obj.name: tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world)
             for obj in objects if obj.type == "MESH"}
    slab = parts[TABLETOP]
    if not parts["餐桌_叠层实木挡边"].overlap(slab):
        raise ValueError("白橡封边与桌面未接合")
    legs = [shape for name, shape in parts.items() if name.startswith("餐桌_顺纹渐收木脚")]
    pads = [shape for name, shape in parts.items() if name.startswith("餐桌_耐压毡脚")]
    rails = [shape for name, shape in parts.items() if "围板" in name]
    if len(legs) != 4 or len(pads) != 4 or len(rails) != 4:
        raise ValueError("餐桌须有四个脚、四件围板和四片脚垫")
    for leg in legs:
        if (not leg.overlap(slab) or sum(bool(leg.overlap(pad)) for pad in pads) != 1
                or sum(bool(leg.overlap(rail)) for rail in rails) != 2):
            raise ValueError("餐桌脚、毡片、围板或台面未接合")
    print("四脚与毡垫、长短围板及台面接合，木封边与台芯相接。", flush=True)


def check_feet(table, depsgraph):
    floor = bpy.context.scene.objects[OPEN_AREA_FLOOR].evaluated_get(depsgraph)
    pose = collection_space(table)
    errors = []
    for pad in table.instance_collection.all_objects:
        if not pad.name.startswith("餐桌_耐压毡脚"):
            continue
        transform = pose @ pad.matrix_world
        points = [transform @ vertex for vertex in geometry(pad.evaluated_get(depsgraph))[0]]
        lowest = min(points, key=lambda p: p.z)
        errors.append(abs(lowest.z - floor_contact_height(floor, lowest)))
    if len(errors) != 4 or max(errors) > .00025:
        raise ValueError(f"餐桌脚数量或落位异常，实测误差 {[round(error * 1000, 3) for error in errors]} mm")
    print(f"四只餐桌脚均贴地，最大误差 {max(errors)*1000:.3f} mm。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--glb", type=Path)
    mode.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        check_assembly(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    table, = linked_asset_roots(TABLE, args.candidate)
    if args.candidate:
        align_table(table)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    check_feet(table, depsgraph)
    check_room(linked_asset_roots(CHAIR, None), depsgraph)
    check_table(linked_asset_roots(MAT, None), depsgraph)
    if args.render:
        sys.argv = ["blender", "--", "dining-seating", "table-setting-detail",
                    "--output", str(args.render.resolve()), "--prefix", "", "--device", "CUDA",
                    "--focus-zone", "3.4", "5.2", "9.9", "9.9",
                    "--texture-limit", "1024", "--width", "1500", "--samples", "48"]
        render()


if __name__ == "__main__":
    main()
