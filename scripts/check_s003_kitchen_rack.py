"""核对沥水架的接水坡面、两级承托和钢篮竖直取出空间。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_kitchen_drain_rack import FEET, PADS, RACK, RACK_LIFT, SADDLES, SEAT_TOP, TRAY
from build_s003_kitchen_modules import NORTH_TOP, WORKTOP
from build_s003_living import LIBRARY
from build_s003_sink_basin import BASIN
from check_s001_door_sweep import geometry, tree
from check_s003_oven import intersects
from check_s003_wardrobe import bounds
from render_s003_review import main as render


UP = Vector((0, 0, 1))
LIFT_MM = 80
CONTACT = .00020
SERVING_TRAY = "dining-serving-tray"


def counter_geometry(root, region, depsgraph):
    obstacles, neighbors = [], {BASIN: [], SERVING_TRAY: []}
    counter = None
    for item in depsgraph.object_instances:
        obj = item.object
        owner = item.parent.original.name if item.parent else None
        if obj.type != "MESH" or owner == root.name:
            continue
        world = item.matrix_world.copy()
        box = bounds([world @ Vector(v) for v in obj.bound_box])
        if owner == WORKTOP and obj.original.name == NORTH_TOP:
            counter = tree(geometry(obj), world)
            continue
        if owner in neighbors:
            neighbors[owner].append(box[0])
        if intersects(region, box):
            obstacles.append((obj.name, box, tree(geometry(obj), world)))
    if counter is None:
        raise ValueError("缺少正式北侧石英台面")
    return counter, obstacles, neighbors


def room_geometry(root, region, depsgraph):
    counter, obstacles, neighbors = counter_geometry(root, region, depsgraph)
    west, east = region[0]
    gaps = (west - max(high for _, high in neighbors[BASIN]),
            min(low for low, _ in neighbors[SERVING_TRAY]) - east)
    if min(gaps) <= 0:
        raise ValueError("沥水架与水槽或木托盘的东西向包围重叠")
    print(f"水槽、木托盘东西向余量：{gaps[0]*1000:.1f}/{gaps[1]*1000:.1f} mm", flush=True)
    return counter, obstacles


def check(objects, placement, root=None):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    axis = objects[RACK_LIFT]
    parts = {obj.name: (obj, geometry(obj.evaluated_get(depsgraph)), obj.matrix_world.copy())
             for obj in objects if obj.type == "MESH"}
    feet = [obj for name, (obj, _, _) in parts.items() if name.startswith(FEET)]
    pads = [(world.translation, tree(mesh, world)) for name, (_, mesh, world) in parts.items()
            if name.startswith(PADS)]
    saddles = [tree(mesh, world) for name, (_, mesh, world) in parts.items() if name.startswith(SADDLES)]
    if (len(feet), len(pads), len(saddles)) != (4, 4, 2):
        raise ValueError("接水盘支脚、缓冲垫或钢托脚数量不符")
    _, mesh, world = parts[TRAY]
    tray = tree(mesh, world)
    low, high, lip, rim = (tray.ray_cast(Vector((x, y, .040)), -UP, .050)[0]
                           for x, y in ((-.12, 0), (.12, 0), (-.151, -.072), (-.151, 0)))
    if any(p is None for p in (low, high, lip, rim)) or high.z - low.z < .007 or rim.z - lip.z < .003:
        raise ValueError("托盘缺少连续斜底或低倾倒唇")
    for center, pad in pads:
        contact = Vector((center.x, center.y, SEAT_TOP))
        start = contact - .003 * UP
        seat = pad.ray_cast(contact + .003 * UP, -UP, .006)[0]
        steel = [point for bvh in saddles if (point := bvh.ray_cast(start, UP, .006)[0]) is not None]
        if seat is None or len(steel) != 1 or (steel[0] - seat).length > CONTACT:
            raise ValueError("钢托脚未接触缓冲垫")

    fixed, moving, footprint = [], [], []
    for name, (obj, mesh, local) in parts.items():
        world = placement @ local
        points = [world @ v for v in mesh[0]]
        footprint.extend(points)
        if obj.parent == axis:
            moving.append((name, mesh, world, bounds(points)))
        else:
            fixed.append((name, bounds(points), tree(mesh, world)))
    if not moving:
        raise ValueError("回导后无随钢篮轴移动的网格")
    obstacles = []
    if root is not None:
        region = bounds([*footprint, *(point + LIFT_MM / 1000 * UP for point in footprint)])
        counter, obstacles = room_geometry(root, region, depsgraph)
        for foot in feet:
            _, mesh, local = parts[foot.name]
            world = placement @ local
            point = world.translation
            bottom = tree(mesh, world).ray_cast(point - .010 * UP, UP, .010)[0]
            worktop = counter.ray_cast(point + .003 * UP, -UP, .012)[0]
            if bottom is None or worktop is None or (bottom - worktop).length > CONTACT:
                raise ValueError("托盘支脚未贴合北侧石英台")
        for name, box, bvh in fixed:
            for other, limits, near in obstacles:
                if intersects(box, limits) and bvh.overlap(near):
                    raise ValueError(f"{name} 与 {other} 相交")
    for height in range(0, LIFT_MM + 1, 2):
        dz = height / 1000
        shift = Matrix.Translation(dz * UP)
        stationary = [*fixed, *obstacles] if height else obstacles
        for name, mesh, world, box in moving:
            limit = (*box[:2], tuple(z + dz for z in box[2]))
            nearby = [(other, bvh) for other, limits, bvh in stationary if intersects(limit, limits)]
            if nearby:
                candidate = tree(mesh, shift @ world)
                for other, bvh in nearby:
                    if candidate.overlap(bvh):
                        raise ValueError(f"取篮 {height} mm：{name} 与 {other} 相交")
    print(f"坡面落差 {(high.z-low.z)*1000:.1f} mm，倾倒唇降低 {(rim.z-lip.z)*1000:.1f} mm。"
          f"四点钢托脚接触与 {LIFT_MM} mm 取篮扫掠通过。", flush=True)
    return axis


def main():
    parser = argparse.ArgumentParser()
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument("--glb", type=Path)
    sources.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        check(bpy.context.scene.objects, Matrix.Identity(4))
        return
    scene = bpy.context.scene
    root = scene.objects[RACK]
    if args.candidate:
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, linked):
            linked.collections = [RACK]
        root.instance_collection = linked.collections[0]
    elif Path(bpy.path.abspath(root.instance_collection.library.filepath)).resolve() != LIBRARY / RACK / f"{RACK}.blend":
        raise ValueError("沥水架未使用正式资产库")
    bpy.context.view_layer.update()
    placement = root.matrix_world @ Matrix.Translation(-root.instance_collection.instance_offset)
    axis = check(root.instance_collection.all_objects, placement, root)
    if args.render:
        center = placement.translation
        eye = center + Vector((-.20, -.67, .48))
        target = center + Vector((-.053, 0, .061))
        views = ("kitchen-rack-fitted", "kitchen-rack-lifted")
        for name in views:
            scene_camera(scene, name, eye, target, 50)
        params = ["--output", str(args.render.resolve()), "--device", "CUDA", "--focus-zone",
                  "7.25", "8.25", "9.76", "9.88", "--width", "1440", "--samples", "44"]
        for name in views:
            sys.argv = ["blender", "--", name, *params]
            render()
            if name == views[0]:
                axis.location.z += LIFT_MM / 1000
                bpy.context.view_layer.update()


if __name__ == "__main__":
    main()
