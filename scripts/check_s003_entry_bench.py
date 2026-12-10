"""复核两款换鞋凳的支撑连接、地面接触和随身物品承托。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_entry_bench import BENCH, CROSSBAR, PAD, SEAT, SEAT_TOP, SLIM_BENCH, SLIM_LEG, SLIM_RAIL
from build_s003_cooktop import scene_camera
from build_s003_entry_tote import BASE as TOTE_BASE, BODY as TOTE_BODY, TOTE
from build_s003_entry_utility_items import UMBRELLA
from build_s003_kitchen_utensil_rail import collection_space
from build_s003_open_organizer import ASSET as ORGANIZER
from build_s003_reading_and_hydration import BOTTLE, BOTTLE_FOOT
from build_s003_storage import COAT
from build_s003_woven_basket import ASSET as BASKET
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_counter_stool import room_parts, shapes
from check_s003_daypack import ASSET as DAYPACK, BODY as PACK_BODY
from check_s003_entry_tote import check_support
from check_s003_woven_basket import check_entry as check_basket
from render_s003_review import main as render


UP = Vector((0., 0., 1.))
LEG = "换鞋凳_收脚整木立板"
RAIL = "换鞋凳_后置实木撑梁"


def check_glb(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    parts = shapes(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get(), Matrix.Identity(4))
    pads = [part for name, part in parts.items() if name.startswith(PAD)]
    seat = parts[SEAT]
    if len(pads) != 4:
        raise ValueError("换鞋凳缺少底毡")
    if SLIM_LEG in parts:
        legs = [part for name, part in parts.items() if name.startswith(SLIM_LEG)]
        crossbars = [part for name, part in parts.items() if name.startswith(CROSSBAR)]
        rails = [part for name, part in parts.items() if name.startswith(SLIM_RAIL)]
        if (len(legs), len(crossbars), len(rails)) != (4, 2, 2):
            raise ValueError("薄沿凳支撑分件不完整")
        if any(sum(bool(leg.overlap(pad)) for pad in pads) != 1 for leg in legs):
            raise ValueError("薄沿凳每只脚须接入一片独立底毡")
        if any(not bar.overlap(seat) or sum(bool(bar.overlap(leg)) for leg in legs) != 2
               or not all(bar.overlap(rail) for rail in rails) for bar in crossbars):
            raise ValueError("薄沿凳端横枨须连接坐板、两只脚和双纵撑")
    else:
        legs = [part for name, part in parts.items() if name.startswith(LEG)]
        if len(legs) != 2 or any(not (leg.overlap(seat) and leg.overlap(parts[RAIL])) for leg in legs):
            raise ValueError("两侧立板均需与凳面及撑梁接合")
        if any(sum(bool(leg.overlap(pad)) for pad in pads) != 2 for leg in legs):
            raise ValueError("每块立板底面应压住两片独立底毡")
    for x in (-.16, 0., .16):
        for y in (-.46, 0., .46):
            hit = seat.ray_cast(Vector((x, y, SEAT_TOP + .01)), -UP, .02)[0]
            if hit is None or abs(hit.z - SEAT_TOP) > .00005:
                raise ValueError("凳面九点须维持原承托高度")
    print("回导凳面九点标高、支撑框架及四片底毡接合通过。", flush=True)


def check_room(root, *, drop_zone=False):
    assets = {name: linked_asset_roots(name, None)[0] for name in (TOTE, DAYPACK, BASKET, UMBRELLA, BOTTLE)}
    depsgraph = bpy.context.evaluated_depsgraph_get()
    bench_parts = room_parts(root, depsgraph)
    feet = []
    for name, mesh, pose in bench_parts:
        if name.startswith(PAD):
            coords = [pose @ point for point in mesh[0]]
            middle = sum(coords, Vector()) / len(coords)
            middle.z = min(point.z for point in coords)
            feet.append(middle)
    ground = [tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world, epsilon=0.)
              for obj in bpy.context.scene.objects if obj.type == "MESH" and not obj.hide_render
              and max((obj.matrix_world @ Vector(corner)).z for corner in obj.bound_box) < .004]
    gaps = []
    for point in feet:
        hits = [shape.ray_cast(point + .004*UP, -UP, .010)[0] for shape in ground]
        level = max((point.z for point in hits if point is not None), default=float("-inf"))
        gaps.append(abs(point.z - level))
    if len(gaps) != 4 or max(gaps) > .00025:
        raise ValueError(f"玄关凳脚标高误差为 {gaps}")
    print(f"四片底毡贴地最大误差 {1000*max(gaps):.3f} mm。", flush=True)
    tote_support = check_support(assets[TOTE], depsgraph, TOTE_BODY, "帆布袋",
                                 (-.120, 0., .120), (-.028, 0., .028), TOTE_BASE)
    pack_support = check_support(assets[DAYPACK], depsgraph, PACK_BODY, "双肩包",
                                 (-.080, 0., .080), (-.030, 0., .030), 0.)
    check_basket(assets[BASKET], depsgraph)

    def check_lowest(item, label):
        name, point = min(((name, pose @ point) for name, mesh, pose in room_parts(item, depsgraph)
                           for point in mesh[0]), key=lambda entry: entry[1].z)
        local = collection_space(item).inverted() @ point
        return check_support(item, depsgraph, name, label, [local.x], [local.y], local.z)

    umbrella_support = check_lowest(assets[UMBRELLA], "折叠伞")
    bottle_support = check_support(assets[BOTTLE], depsgraph, BOTTLE_FOOT, "保温水瓶",
                                   (-.023, .023), (-.023, .023), 0)
    if not drop_zone:
        return
    tray_support = check_lowest(bpy.context.scene.objects[ORGANIZER], "敞口收纳盒")
    if {tote_support, umbrella_support, bottle_support, tray_support} != {COAT} or pack_support != BENCH:
        raise ValueError("玄关布置须在随手格收纳随身物件，并将双肩包留在凳的一端")
    axis = collection_space(root).inverted()
    seat, seat_pose = next((mesh, pose) for name, mesh, pose in bench_parts if name == SEAT)
    top = [axis @ (seat_pose @ point) for point in seat[0]]
    level = max(point.z for point in top)
    top_y = [point.y for point in top if abs(point.z - level) < .00001]
    pack_y = [(axis @ (pose @ point)).y for _, mesh, pose in room_parts(assets[DAYPACK], depsgraph)
              for point in mesh[0]]
    clear = max(max(top_y) - max(pack_y), min(pack_y) - min(top_y))
    if clear < .60:
        raise ValueError(f"换鞋坐面的连续留空只有 {clear*1000:.1f} mm")
    print(f"四件随身物件进入随手格，换鞋凳连续可坐长度 {clear*1000:.1f} mm。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--glb", type=Path)
    modes.add_argument("--candidate", type=Path)
    modes.add_argument("--baseline", action="store_true")
    parser.add_argument("--drop-zone", action="store_true")
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        check_glb(args.glb)
        return
    bench = bpy.context.scene.objects[BENCH]
    if args.candidate:
        asset = args.candidate.stem
        if asset not in (BENCH, SLIM_BENCH):
            parser.error("换鞋凳候选需使用对应资产编号")
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, target):
            target.collections = [asset]
        bench.instance_collection = target.collections[0]
        bpy.context.view_layer.update()
    if not args.baseline:
        check_room(bench, drop_zone=args.drop_zone)
    if args.render:
        scene = bpy.context.scene
        scene_camera(scene, "entry-bench-floor-fit", (8.82, 1.80, .81), (7.39, 2.69, .31), 32)
        sys.argv = ["blender", "--", "entry-bench-and-hooks", "entry-bench-floor-fit",
                    "--output", str(args.render.resolve()),
                    "--prefix", "", "--device", "CUDA", "--focus-zone", "6.85", "1.2", "9.55", "3.55",
                    "--texture-limit", "1024", "--width", "1550", "--samples", "48"]
        render()


if __name__ == "__main__":
    main()
