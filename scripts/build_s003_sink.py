"""以连续金属盆、独立龙头及完整开孔重建北侧洗涤台。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from build_s003_bedroom import STAGES
from build_s003_bookshelf_study import board
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_living import LIBRARY, RENDERS, mesh_object, own_collection, place_new, write_asset_package
from build_s003_sink_basin import BASIN, BASIN_OUTLET_BOTTOM, OPENING_DEPTH, OPENING_RADIUS, OPENING_WIDTH, sink
from build_s003_sink_tap import TAP, drill_tap_hole, faucet


VIEWS = {
    "kitchen-washing": ((7.19, 7.40, 1.56), (8.31, 9.48, 1.17), 31),
    "kitchen-sink-detail": ((7.31, 8.74, 1.62), (8.00, 9.48, 0.91), 38),
}


def replace_counter(scene):
    sections = [obj for obj in scene.objects if obj.name.startswith("北侧操作台_")]
    vertices = [obj.matrix_world @ Vector(point) for obj in sections for point in obj.bound_box]
    lo = Vector(min(point[i] for point in vertices) for i in range(3))
    hi = Vector(max(point[i] for point in vertices) for i in range(3))
    old_base = scene.objects["龙头底座"]
    origin = Vector((old_base.location.x, scene.objects["水槽内底"].location.y, hi.z))
    clear_height = origin.z + BASIN_OUTLET_BOTTOM - 0.025
    for divider in scene.objects:
        if divider.name.startswith("北柜_隔板") and abs(divider.location.x - origin.x) < OPENING_WIDTH / 2:
            base = divider.location.z - divider.dimensions.z / 2
            divider.dimensions.z = clear_height - base
            divider.location.z = (clear_height + base) / 2
    material = sections[0].active_material
    worktop = board("餐厨_北侧一体开孔台面", (lo + hi) / 2, hi - lo, material, 0, 0)
    steps = 16
    side = 4 * steps
    cut_points = [(x + origin.x, y + origin.y, z)
                  for z in (lo.z - 0.03, hi.z + 0.03)
                  for x, y, z in rounded_rectangle(OPENING_WIDTH, OPENING_DEPTH, z, OPENING_RADIUS, steps)]
    cut_faces = [tuple(reversed(range(side))), tuple(range(side, 2 * side))]
    for i in range(side):
        next_i = (i + 1) % side
        cut_faces.append((i, next_i, next_i + side, i + side))
    cutter = mesh_object("北台开孔加工体", cut_points, cut_faces, [])
    boolean = worktop.modifiers.new("水槽圆角安装孔", "BOOLEAN")
    boolean.object = cutter
    bpy.context.view_layer.objects.active = worktop
    bpy.ops.object.modifier_apply(modifier=boolean.name)
    bpy.data.objects.remove(cutter, do_unlink=True)
    for obj in list(scene.objects):
        if obj in sections or obj.name.startswith(("水槽压边_", "水槽内底", "水槽滤盖", "盆壁_", "龙头底座", "龙头弯管")):
            bpy.data.objects.remove(obj, do_unlink=True)
    tap_at = Vector((origin.x, origin.y + OPENING_DEPTH / 2 + 0.063, origin.z))
    drill_tap_hole(worktop, tap_at)
    return origin, tap_at


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=STAGES / "cooking-station/house.blend")
    parser.add_argument("--output", type=Path, default=STAGES / "washing-station/house.blend")
    parser.add_argument("--renders", type=Path, default=RENDERS)
    candidates = parser.add_mutually_exclusive_group()
    candidates.add_argument("--basin-candidate", type=Path, help="独立输出正式库之外的台上钢盆候选")
    candidates.add_argument("--tap-candidate", type=Path, help="独立输出正式库之外的龙头候选")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    candidate = args.basin_candidate or args.tap_candidate
    if candidate:
        asset, build = (BASIN, sink) if args.basin_candidate else (TAP, faucet)
        target = candidate.resolve()
        if target.name != asset or target.is_relative_to(LIBRARY):
            parser.error(f"请在正式资产库之外指定 {asset} 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(asset, build(), (0, 0, 0)), target)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error("输出工程需与输入工程分开")
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    basin_at, tap_at = replace_counter(scene)
    place_new(BASIN, sink(), basin_at)
    place_new(TAP, faucet(), tap_at)
    for name, view in VIEWS.items():
        scene_camera(scene, name, *view)
    scene.camera = scene.objects["kitchen-washing"]
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    args.renders.mkdir(parents=True, exist_ok=True)
    for name in VIEWS:
        scene.camera = scene.objects[name]
        scene.render.filepath = str(args.renders.resolve() / f"{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
