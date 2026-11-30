"""检查白橡砧板两端握位、台面支承及木柄刀落位。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import KNIFE, KNIFE_CORE, KNIFE_GRIP, KNIFE_PINS, seat_kitchen_knife
from build_s003_kitchen_modules import WORKTOP
from build_s003_kitchen_props import BOARD
from build_s003_living import LIBRARY
from check_s001_door_sweep import geometry, tree
from render_s003_review import main as render


UP = Vector((0, 0, 1))
CONTACT_TOLERANCE = .00015
PIN_NAME = "厨刀_贯通齐平铆钉"


def knife_joinery(parts, depsgraph):
    members = {obj.name: tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world)
               for obj in parts if obj.type == "MESH"}
    core = members[KNIFE_CORE]
    upper = members[KNIFE_GRIP + "_上"]
    lower = members[KNIFE_GRIP + "_下"]
    pins = [bvh for name, bvh in members.items() if name.startswith(PIN_NAME)]
    if len(pins) != len(KNIFE_PINS):
        raise ValueError("厨刀的贯通铆钉缺失")
    for x in (-.130, -.106, -.079, -.061, -.037):
        mid = Vector((x, .001, .006))
        lo = core.ray_cast(mid, -UP, .008)[0]
        hi = core.ray_cast(mid, UP, .008)[0]
        bottom = lower.ray_cast(mid, -UP, .008)[0]
        top = upper.ray_cast(mid, UP, .008)[0]
        if any(point is None for point in (lo, hi, bottom, top)) or max((bottom - lo).length,
                                                                     (top - hi).length) > CONTACT_TOLERANCE:
            raise ValueError("全长钢芯与双面白橡柄片间存在缝隙")
    for x, y in KNIFE_PINS:
        start = Vector((x, y, -.002))
        if any(part.ray_cast(start, UP, .016)[0] is not None for part in (core, upper, lower)):
            raise ValueError("铆钉孔未贯穿钢芯和柄片")
        hits = [point for pin in pins if (point := pin.ray_cast(start, UP, .016)[0]) is not None]
        if len(hits) != 1 or abs(hits[0].z) > CONTACT_TOLERANCE:
            raise ValueError("铆钉缺失或未与柄片下表面齐平")
        hits = [point for pin in pins if (point := pin.ray_cast(start + .016 * UP, -UP, .016)[0]) is not None]
        if len(hits) != 1 or abs(hits[0].z - .012) > CONTACT_TOLERANCE:
            raise ValueError("铆钉未与柄片上表面齐平")
    print("全长钢芯、上下柄片及三处齐平贯通铆接复验通过。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", type=Path)
    knife_sources = parser.add_mutually_exclusive_group()
    knife_sources.add_argument("--knife-candidate", type=Path)
    knife_sources.add_argument("--knife-glb", type=Path)
    parser.add_argument("--seat-knife", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.knife_glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.knife_glb.resolve()))
        knife_joinery(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    scene = bpy.context.scene
    board, knife, top = (scene.objects[asset] for asset in (BOARD, KNIFE, WORKTOP))
    if args.candidate:
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, loaded):
            loaded.collections = [BOARD]
        board.instance_collection = loaded.collections[0]
    elif Path(bpy.path.abspath(board.instance_collection.library.filepath)).resolve() != LIBRARY / BOARD / f"{BOARD}.blend":
        raise ValueError("砧板未使用正式资产库")
    if args.knife_candidate:
        with bpy.data.libraries.load(str(args.knife_candidate.resolve()), link=True) as (_, loaded):
            loaded.collections = [KNIFE]
        knife.instance_collection = loaded.collections[0]
    elif Path(bpy.path.abspath(knife.instance_collection.library.filepath)).resolve() != LIBRARY / KNIFE / f"{KNIFE}.blend":
        raise ValueError("厨刀未使用正式资产库")
    if args.knife_candidate or args.seat_knife:
        seat_kitchen_knife(knife, board)
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    pose = board.matrix_world @ Matrix.Translation(-board.instance_collection.instance_offset)
    slab, = (obj for obj in board.instance_collection.all_objects if obj.type == "MESH")
    shape = geometry(slab.evaluated_get(depsgraph))
    local = tree(shape, slab.matrix_world)
    surface = tree(shape, pose @ slab.matrix_world)
    sizes = []
    for side in (-1, 1):
        edge = max(side * point[0] for point in slab.bound_box)
        start = Vector((side * (edge + .010), 0, .006))
        hit = local.ray_cast(start, Vector((-side, 0, 0)), .045)[0]
        if hit is None or edge - abs(hit.x) < .017:
            raise ValueError(f"砧板 {side:+d} 侧握位净深不足 17 mm")
        sizes.append(edge - abs(hit.x))
    tables, knife_low = [], {}
    for item in depsgraph.object_instances:
        owner = item.parent.original if item.parent else None
        if item.object.type != "MESH":
            continue
        if owner == top:
            tables.append(tree(geometry(item.object), item.matrix_world.copy()))
        elif owner == knife:
            name = item.object.original.name
            if name == KNIFE_CORE or name.startswith(KNIFE_GRIP):
                points, _ = geometry(item.object)
                knife_low[name] = min((item.matrix_world @ point for point in points), key=lambda p: p.z)
    for x in (-.12, .12):
        for y in (-.08, .08):
            there = pose @ Vector((x, y, 0))
            hit = surface.ray_cast(there - .004 * UP, UP, .009)[0]
            supported = [point for part in tables if (point := part.ray_cast(there + .004 * UP, -UP, .009)[0]) is not None]
            if hit is None or len(supported) != 1 or (supported[0] - hit).length > CONTACT_TOLERANCE:
                raise ValueError("砧板底面未贴合石英台面")
    print(f"左右握位 {sizes[0]*1000:.1f}/{sizes[1]*1000:.1f} mm，板底四点贴合台面。", flush=True)
    grip = min((point for name, point in knife_low.items() if name.startswith(KNIFE_GRIP)), key=lambda p: p.z)
    contacts = [grip]
    if KNIFE_CORE in knife_low:
        contacts.append(knife_low[KNIFE_CORE])
        knife_joinery(knife.instance_collection.all_objects, depsgraph)
    for point in contacts:
        hit = surface.ray_cast(point + .005 * UP, -UP, .010)[0]
        if hit is None or abs(hit.z - point.z) > CONTACT_TOLERANCE:
            raise ValueError("砧板未贴合下刀柄或刀身支点")
    print(f"厨刀 {len(contacts)} 个支点贴合 Z={hit.z:.3f} m 砧板面。", flush=True)
    if args.output:
        if not args.seat_knife or args.candidate or args.knife_candidate:
            parser.error("只有正式资产的重定位才可保存住宅工程")
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()), relative_remap=True, compress=True)
    if args.render:
        center = pose.translation
        name = "kitchen-board-fitted"
        scene_camera(scene, name, center + Vector((-.66, -.52, .43)), center + Vector((0, 0, .011)), 60)
        sys.argv = ["blender", "--", name, "--output", str(args.render.resolve()), "--device", "CUDA",
                    "--focus-zone", "8.3", "7.5", "9.85", "9.45", "--width", "1440", "--samples", "44"]
        render()


if __name__ == "__main__":
    main()
