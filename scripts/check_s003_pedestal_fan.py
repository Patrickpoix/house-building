"""核对落地扇的前后护栅、扇叶及主卧落地。"""

import argparse
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_bedroom import BEDROOM_FLOOR
from build_s003_floor_study import floor_contact_height
from build_s003_grooming_and_ventilation import FAN
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_counter_stool import room_parts
from render_s003_review import main as render


def check_head(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    graph = bpy.context.evaluated_depsgraph_get()
    parts = {obj.name: tree(geometry(obj.evaluated_get(graph)), obj.matrix_world, epsilon=0)
             for obj in bpy.context.scene.objects if obj.type == "MESH"}
    blade_axis = parts["落地扇_五叶内轴"]
    blades = [part for name, part in parts.items() if name.startswith("落地扇_有厚度的压弯导流扇叶")]
    if len(blades) != 5 or any(not blade.overlap(blade_axis) for blade in blades):
        raise ValueError("五片扇叶没有全部接入内轴")
    for side, support in (("前", "前置雾灰圆心"), ("后", "连续收肩电机壳")):
        guard = parts[f"落地扇_{side}罩导风护栅"]
        surround = parts[f"落地扇_{side}罩浅环壳"]
        if not guard.overlap(surround) or not guard.overlap(parts[f"落地扇_{support}"]):
            raise ValueError(f"{side}罩的栅条未接入外圈或中央支撑")
        if any(guard.overlap(blade) or surround.overlap(blade) for blade in blades):
            raise ValueError(f"{side}罩与扇叶相交")
    stem = parts["落地扇_可分段上立柱"]
    neck = parts["落地扇_短背转颈"]
    if (not stem.overlap(neck) or not neck.overlap(parts["落地扇_连续收肩电机壳"])
            or any(part.overlap(parts["落地扇_后罩导风护栅"]) for part in (stem, neck))):
        raise ValueError("立柱必须在后护栅外接入电机壳")
    print("五叶接入轴毂，前后栅均接入外圈及中央支撑，扇叶与护罩分离。", flush=True)


def check_floor(root, scene):
    graph = bpy.context.evaluated_depsgraph_get()
    floor = scene.objects[BEDROOM_FLOOR].evaluated_get(graph)
    errors = []
    for name, (vertices, _), world in room_parts(root, graph):
        if not name.startswith(("落地扇_盘下防滑脚", "落地扇_收于底座背面的电源线")):
            continue
        bottom = min((world @ point for point in vertices), key=lambda point: point.z)
        errors.append(bottom.z - floor_contact_height(floor, bottom))
    if len(errors) != 5 or max(map(abs, errors)) > .0004:
        raise ValueError(f"底脚或收卷线与地面不贴合：{errors}")
    print(f"四脚与收卷线最大接地误差 {max(map(abs, errors))*1000:.3f} mm。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--glb", type=Path)
    modes.add_argument("--candidate", type=Path)
    modes.add_argument("--former", action="store_true")
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        check_head(args.glb)
        return
    root, = linked_asset_roots(FAN, args.candidate)
    if not args.former:
        check_floor(root, bpy.context.scene)
    if args.render:
        sys.argv = ["blender", "--", "bedroom-pedestal-fan", "--output", str(args.render), "--prefix", "",
                    "--device", "CUDA", "--texture-limit", "2048", "--width", "1420", "--samples", "44",
                    "--focus-zone", "0", "0", "4.2", "5.64"]
        render()


if __name__ == "__main__":
    main()
