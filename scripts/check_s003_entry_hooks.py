"""复验玄关挂钩装配孔、贴墙位置及衣架与鞋拔的实际承托。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_entry_details import (
    CAST_HOOK, HOOKS, HOOK_X, METAL_HOOK, METAL_RAIL, OAK_RAIL, RECEIVER, RECEIVER_X,
    SLIM_HOOKS, seat_hanging_objects,
)
from build_s003_kitchen_utensil_rail import collection_space
from check_s001_door_sweep import geometry, tree
from check_s003_folding_cabinet import overlaps
from check_s003_wardrobe import bounds
from render_s003_review import main as render


WALLWARD = Vector((0, 1, 0))
SEAT_DROP = .0004
HANGING_CONTACTS = (("A164", 1, "独立弯曲挂钩"), ("A204", 3, "贯通悬挂皮环"))


def inspect_hardware(objects, depsgraph):
    def surface(name):
        part = objects[name]
        return tree(geometry(part.evaluated_get(depsgraph)), part.matrix_world)

    slim = METAL_RAIL in objects
    backing = surface(METAL_RAIL if slim else OAK_RAIL)
    hook = METAL_HOOK if slim else CAST_HOOK
    for number, x in enumerate(RECEIVER_X, 1):
        plate = surface(f"{RECEIVER}_{number}")
        for u, z in ((0, -.007), (.0046, -.007), (0, .006), (.0022, .006)):
            start = Vector((x + u, .004, z))
            if plate.ray_cast(start, -WALLWARD, .010)[0] is not None:
                raise ValueError(f"第 {number} 个挂片钥匙孔的开口受阻")
            chamber = backing.ray_cast(start, -WALLWARD, .025)[0]
            if chamber is None or not -.009 < chamber.y < -.007:
                raise ValueError(f"第 {number} 个挂片的墙钉头腔体深度失配")
        lip = plate.ray_cast(Vector((x + .0046, .004, .006)), -WALLWARD, .010)[0]
        if lip is None or abs(lip.y) > .00018:
            raise ValueError(f"第 {number} 个挂片缺少限位肩或未与背板齐平")
    for number, x in enumerate(HOOK_X, 1):
        cast = surface(f"{hook}_{number}")
        for y in (-.032, -.050, -.066, -.077):
            touch = cast.ray_cast(Vector((x, y, .024)), Vector((0, 0, -1)), .090)[0]
            if touch is None:
                raise ValueError(f"第 {number} 只挂钩的连续承重路径缺失")
    print("三只挂钩和两组暗装钢挂片通过，钥匙孔贯通至凹腔。", flush=True)


def inspect_wall(rail, depsgraph, across=(-.244, -.105, 0, .105, .244), heights=(-.024, .024),
                 *, wall_name="wall_bath_east"):
    space = collection_space(rail)
    direction = (space.to_3x3() @ WALLWARD).normalized()
    wall_parts = [obj for obj in bpy.context.scene.objects if obj.type == "MESH" and wall_name in obj.name]
    walls = [tree(geometry(part.evaluated_get(depsgraph)), part.matrix_world) for part in wall_parts]
    gaps = []
    for x in across:
        for z in heights:
            contact = space @ Vector((x, 0, z))
            hits = [wall.ray_cast(contact - .006 * direction, direction, .012)[0] for wall in walls]
            gap = min(((hit - contact).dot(direction) for hit in hits if hit is not None), default=None)
            if gap is None or abs(gap) > .0003:
                raise ValueError(f"背板在 {x:.3f}, {z:.3f} 处未贴墙，间距 {gap}")
            gaps.append(abs(gap))
    print(f"背板 {len(gaps)} 点贴墙最大误差 {max(gaps)*1000:.2f} mm。", flush=True)


def inspect_hanging(rail, depsgraph):
    hook = METAL_HOOK if rail.instance_collection.name == SLIM_HOOKS else CAST_HOOK
    instances = [(inst.parent.original if inst.parent else None, inst.object.original, inst.matrix_world.copy())
                 for inst in depsgraph.object_instances if inst.object.type == "MESH"]
    support_parts = {obj.name: tree(geometry(obj.evaluated_get(depsgraph)), world)
                     for parent, obj, world in instances if parent == rail}
    for asset, number, marker in HANGING_CONTACTS:
        item = bpy.context.scene.objects[asset]
        parts = [(obj.evaluated_get(depsgraph), world) for parent, obj, world in instances if parent == item]
        contact, = [obj for obj, _ in parts if marker in obj.name]
        item_zone = bounds([world @ Vector(p) for obj, world in parts for p in obj.bound_box])
        neighbors = []
        for parent, obj, world in instances:
            if parent != item:
                part = obj.evaluated_get(depsgraph)
                if overlaps(item_zone, bounds([world @ Vector(p) for p in part.bound_box])):
                    neighbors.append((part.name, tree(geometry(part), world)))
        for obj, world in parts:
            shape = geometry(obj)
            surface = tree(shape, world)
            hit = next((name for name, neighbor in neighbors if surface.overlap(neighbor)), None)
            if hit:
                raise ValueError(f"{asset} 的 {obj.name} 与 {hit} 相交")
            if obj == contact:
                support = support_parts[f"{hook}_{number}"]
                lowered = tree(shape, Matrix.Translation((0, 0, -SEAT_DROP)) @ world)
                if not support.overlap(lowered):
                    raise ValueError(f"{asset} 的 {obj.name} 没有落在第 {number} 钩上")
        print(f"{item.instance_collection.name} 的承托间隙小于 {SEAT_DROP*1000:.1f} mm，挂放位置无相交。",
              flush=True)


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
        inspect_hardware(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    scene = bpy.context.scene
    rail = scene.objects[HOOKS]
    if args.candidate:
        asset = args.candidate.stem
        if asset not in (HOOKS, SLIM_HOOKS):
            parser.error("挂钩候选需使用对应资产编号")
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, loaded):
            loaded.collections = [asset]
        rail.instance_collection = loaded.collections[0]
        bpy.context.view_layer.update()
        seat_hanging_objects(scene)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    inspect_hardware(rail.instance_collection.all_objects, depsgraph)
    if rail.instance_collection.name == SLIM_HOOKS:
        inspect_wall(rail, depsgraph, across=(-.216, -.105, 0, .105, .216), heights=(-.013, .013))
    else:
        inspect_wall(rail, depsgraph)
    inspect_hanging(rail, depsgraph)
    if args.render:
        space = collection_space(rail)
        name = "entry-slim-hooks" if rail.instance_collection.name == SLIM_HOOKS else "entry-cast-brass-hooks"
        scene_camera(scene, name, space @ Vector((-.40, -1.15, .23)), space @ Vector((0, -.035, -.098)), 50)
        sys.argv = ["blender", "--", name, "--output", str(args.render.resolve()), "--device", "CUDA",
                    "--focus-zone", "7.0", "2.0", "9.15", "3.55", "--width", "1500", "--samples", "48"]
        render()


if __name__ == "__main__":
    main()
