"""复验高弯龙头出水、回转及穿台安装。"""

import argparse
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_kitchen_modules import NORTH_TOP, WORKTOP
from build_s003_living import LIBRARY
from build_s003_sink_basin import BASIN, DRAIN_Y, WORKTOP_THICKNESS
from build_s003_sink_tap import LEVER, LEVER_ANGLE, MOUNT_HOLE_RADIUS, OUTLET_Z, SPOUT_REACH, SWIVEL, SWIVEL_ANGLE, TAP
from check_s001_door_sweep import geometry, tree
from check_s003_oven import intersects
from check_s003_wardrobe import bounds
from render_s003_review import main as render


UP = Vector((0, 0, 1))
DOWN = -UP


def installed_transform(root):
    return root.matrix_world @ Matrix.Translation(-root.instance_collection.instance_offset)


def check_aerator(objects, depsgraph):
    core = objects["龙头_蜂窝起泡器贯通网芯"]
    bvh = tree(geometry(core.evaluated_get(depsgraph)), core.matrix_world)
    for x, y in ((0, 0), (.00212, 0), (-.00212, 0), (.00106, .00184), (-.00106, -.00184)):
        start = Vector((x, y - SPOUT_REACH, OUTLET_Z - .001))
        if bvh.ray_cast(start, UP, .009)[0] is not None:
            raise ValueError("蜂窝起泡器未能贯通")


def check_controls(objects, placement, room, basin):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    check_aerator(objects, depsgraph)
    swivel, lever = objects[SWIVEL], objects[LEVER]
    fixed, moving = [], {swivel: [], lever: []}
    for obj in objects:
        if obj.type != "MESH":
            continue
        mesh = geometry(obj.evaluated_get(depsgraph))
        pose = placement @ obj.matrix_world
        limit = bounds([pose @ loc for loc in mesh[0]])
        if obj.parent in moving:
            moving[obj.parent].append((obj.name, mesh, pose))
        else:
            fixed.append((obj.name, limit, tree(mesh, pose)))
    for controller, direction, end in ((swivel, "Z", SWIVEL_ANGLE), (lever, "X", LEVER_ANGLE)):
        pivot = placement @ controller.matrix_world
        inverse = pivot.inverted()
        others = [*fixed, *room]
        for axis, parts in moving.items():
            if axis != controller:
                others.extend((name, bounds([pose @ loc for loc in mesh[0]]), tree(mesh, pose))
                              for name, mesh, pose in parts)
        if not moving[controller]:
            raise ValueError(f"{controller.name} 没有联动分件")
        for step in range(-end, end + 1):
            rotation = pivot @ Matrix.Rotation(radians(step), 4, direction) @ inverse
            for name, mesh, pose in moving[controller]:
                world = rotation @ pose
                size = bounds([world @ loc for loc in mesh[0]])
                nearby = [(part_name, bvh) for part_name, limit, bvh in others if intersects(size, limit)]
                if nearby:
                    moving_tree = tree(mesh, world)
                    for part_name, bvh in nearby:
                        if moving_tree.overlap(bvh):
                            raise ValueError(f"{controller.name} {step}°：{name} 与 {part_name} 相交")
            if basin and controller == swivel:
                outlet = rotation @ placement @ Vector((0, -SPOUT_REACH, OUTLET_Z))
                inside = basin[0].ray_cast(outlet, DOWN, .45)[0] is not None
                if not inside and (outlet.xy - basin[1].xy).length > .043:
                    raise ValueError(f"回转到 {step}° 时，出水投影离开钢盆")
        print(f"{controller.name}：−{end}° 至 {end}° 逐度通过", flush=True)
    return swivel, lever, fixed


def kitchen_geometry(scene, tap, placement):
    extent = (.26, .25, -.13, .38)
    region = bounds([placement @ Vector((x, y, z)) for x in (-extent[0], extent[0])
                     for y in (-extent[1], extent[1] / 2) for z in extent[2:]])
    room, top, basin = [], None, None
    for item in bpy.context.evaluated_depsgraph_get().object_instances:
        owner = item.parent.original if item.parent else None
        if item.object.type != "MESH" or owner == tap:
            continue
        obj = item.object.original
        world = item.matrix_world.copy()
        limit = bounds([world @ Vector(v) for v in item.object.bound_box])
        if not intersects(region, limit):
            continue
        bvh = tree(geometry(item.object), world)
        room.append((obj.name, limit, bvh))
        if owner == scene.objects[WORKTOP] and obj.name == NORTH_TOP:
            top = bvh
        if owner == scene.objects[BASIN] and obj.name == "水槽_连续深拉不锈钢盆":
            basin = bvh, installed_transform(owner) @ Vector((0, DRAIN_Y, 0))
    if top is None or basin is None:
        raise ValueError("找不到正式北台或钢盆")
    return room, top, basin


def check_deck(top, placement, fixed):
    height = placement.translation.z
    for x, y in ((0, 0), (.0165, 0), (0, .0165), (-.0165, 0), (0, -.0165)):
        start = placement @ Vector((x, y, .006))
        if top.ray_cast(start, DOWN, WORKTOP_THICKNESS + .012)[0] is not None:
            raise ValueError("龙头安装套未穿过石英台面通孔")
    for name, at, direction, contact in (
            ("龙头_台面橡胶压圈", .006, DOWN, height),
            ("龙头_石英台下承压胶垫", -WORKTOP_THICKNESS - .006, UP, height - WORKTOP_THICKNESS)):
        limit = next(box for obj, box, _ in fixed if obj == name)
        z = limit[2][0] if direction == DOWN else limit[2][1]
        start = placement @ Vector((MOUNT_HOLE_RADIUS + .003, 0, at))
        hit = top.ray_cast(start, direction, .012)[0]
        if hit is None or max(abs(hit.z - z), abs(hit.z - contact)) > .00015:
            raise ValueError(f"{name} 未贴实台面")
    print(f"Ø{MOUNT_HOLE_RADIUS * 2000:.0f} mm 穿台孔通畅，台上与台下密封垫均贴合", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--glb", type=Path)
    parser.add_argument("--tap-candidate", type=Path)
    parser.add_argument("--top-candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        check_controls(bpy.context.scene.objects, Matrix.Identity(4), [], None)
        return
    scene = bpy.context.scene
    for asset, candidate in ((TAP, args.tap_candidate), (WORKTOP, args.top_candidate)):
        root = scene.objects[asset]
        if candidate:
            with bpy.data.libraries.load(str(candidate.resolve()), link=True) as (_, loaded):
                loaded.collections = [asset]
            root.instance_collection = loaded.collections[0]
        elif Path(bpy.path.abspath(root.instance_collection.library.filepath)).resolve() != LIBRARY / asset / f"{asset}.blend":
            raise ValueError(f"{asset} 未指向正式资产库")
    bpy.context.view_layer.update()
    tap = scene.objects[TAP]
    placement = installed_transform(tap)
    room, top, basin = kitchen_geometry(scene, tap, placement)
    swivel, lever, fixed = check_controls(tap.instance_collection.all_objects, placement, room, basin)
    check_deck(top, placement, fixed)
    if args.render:
        scene_camera(scene, "kitchen-tap-fitted", (7.61, 8.91, 1.38), (7.98, 9.59, 1.106), 46)
        scene_camera(scene, "kitchen-tap-turned", (7.61, 8.91, 1.38), (7.98, 9.59, 1.106), 46)
        params = ["--output", str(args.render.resolve()), "--device", "CUDA", "--focus-zone",
                  "6.9", "8.26", "9.1", "9.82", "--width", "1440", "--samples", "44"]
        sys.argv = ["blender", "--", "kitchen-tap-fitted", *params]
        render()
        swivel.rotation_euler.z += radians(45)
        lever.rotation_euler.x += radians(-26)
        bpy.context.view_layer.update()
        sys.argv = ["blender", "--", "kitchen-tap-turned", *params]
        render()


if __name__ == "__main__":
    main()
