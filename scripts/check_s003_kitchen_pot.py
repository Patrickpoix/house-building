"""复验奶锅盖口、蒸汽孔、灶面承托及竖直取盖空间。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import ASSET as COOKTOP, GLASS_Z, ZONE_CENTER_Y, ZONE_CENTERS, scene_camera
from build_s003_kitchen_props import POT, POT_LID, POT_VENT
from build_s003_living import LIBRARY
from check_s001_door_sweep import geometry, tree
from check_s003_oven import intersects
from check_s003_wardrobe import bounds
from render_s003_review import main as render


LIFT = .086
CONTACT_TOLERANCE = .00015
UP = Vector((0, 0, 1))


def check_pot(objects, placement, obstacles):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    axis = objects[POT_LID]
    parts = {obj.name: (geometry(obj.evaluated_get(depsgraph)), obj.matrix_world.copy())
             for obj in objects if obj.type == "MESH"}
    vessel = tree(*parts["奶锅_拉深钢锅与外翻倒液口"])
    lid = tree(*parts["奶锅_扣合式卷压盖圈"])
    glass = tree(*parts["奶锅_3.4毫米弧面钢化玻璃"])
    vent = tree(*parts["奶锅_贯通式蒸汽孔包边"])
    saddle = tree(*parts["奶锅_双铆承重鞍座"])
    wall_ray = Vector((1, 0, 0))
    for y in (-.014, 0, .014):
        start = Vector((.07, y, .071))
        inside = vessel.ray_cast(start, wall_ray, .025)[0]
        mount = saddle.ray_cast(start, wall_ray, .025)[0]
        if inside is None or mount is None or mount.x <= inside.x:
            raise ValueError("鞍座进入锅腔或离开锅壁")
    for x, y in ((.087, 0), (-.087, 0), (0, .087), (0, -.087)):
        start = Vector((x, y, axis.location.z))
        rim_hit = vessel.ray_cast(start + .001 * UP, -UP, .003)[0]
        lid_hit = lid.ray_cast(start - .001 * UP, UP, .003)[0]
        if rim_hit is None or lid_hit is None or (rim_hit - lid_hit).length > CONTACT_TOLERANCE:
            raise ValueError("盖圈承托面未贴合锅口")
    start = Vector((*POT_VENT, .128))
    if any(bvh.ray_cast(start, -UP, .030)[0] is not None for bvh in (glass, vent)):
        raise ValueError("玻璃盖的蒸汽通道不贯通")
    top = glass.ray_cast(Vector((.032, .018, .140)), -UP, .045)[0]
    bottom = glass.ray_cast(top - .00005 * UP, -UP, .012)[0] if top is not None else None
    if bottom is None or not .0032 <= (top - bottom).length <= .0036:
        raise ValueError("玻璃盖板未保留实心双面及设计厚度")
    fixed = []
    moving = []
    for obj in objects:
        if obj.name not in parts:
            continue
        mesh, local = parts[obj.name]
        world = placement @ local
        if obj.parent == axis:
            moving.append((obj.name, mesh, world))
        else:
            fixed.append((obj.name, bounds([world @ v for v in mesh[0]]), tree(mesh, world)))
    if not moving:
        raise ValueError("玻璃盖总成没有随轴移动的部件")
    for step in range(2, round(LIFT * 1000) + 1, 2):
        shift = Matrix.Translation(UP * (step / 1000))
        for name, mesh, world in moving:
            pose = shift @ world
            limit = bounds([pose @ v for v in mesh[0]])
            nearby = [(other, bvh) for other, box, bvh in (*fixed, *obstacles) if intersects(limit, box)]
            if nearby:
                candidate = tree(mesh, pose)
                for other, bvh in nearby:
                    if candidate.overlap(bvh):
                        raise ValueError(f"取盖 {step} mm：{name} 与 {other} 相交")
    print(f"锅口四点承托、玻璃厚度、蒸汽通孔及 {LIFT * 1000:.0f} mm 取盖行程通过", flush=True)
    return axis


def room_geometry(scene, pot, placement):
    stove = scene.objects[COOKTOP]
    heat_center = stove.matrix_world @ Vector((ZONE_CENTERS[0], ZONE_CENTER_Y, GLASS_Z))
    if (heat_center - placement.translation).length > CONTACT_TOLERANCE:
        raise ValueError("锅底未对齐左灶中心")
    region = bounds([placement @ Vector((x, y, z)) for x in (-.105, .240) for y in (-.108, .108)
                     for z in (0, .155 + LIFT)])
    obstacles, plate = [], None
    for item in bpy.context.evaluated_depsgraph_get().object_instances:
        obj = item.object
        owner = item.parent.original if item.parent else None
        if obj.type != "MESH" or owner == pot:
            continue
        world = item.matrix_world.copy()
        box = bounds([world @ Vector(v) for v in obj.bound_box])
        if owner == stove and obj.original.name == "双灶_微晶面板":
            plate = tree(geometry(obj), world)
        elif intersects(region, box):
            obstacles.append((obj.name, box, tree(geometry(obj), world)))
    if plate is None:
        raise ValueError("正式双灶缺少微晶面板")
    base = pot.instance_collection.all_objects["奶锅_冲击焊复合导磁平底"]
    floor = tree(geometry(base.evaluated_get(bpy.context.evaluated_depsgraph_get())), placement @ base.matrix_world)
    for x, y in ((.060, 0), (-.060, 0), (0, .060), (0, -.060)):
        point = placement @ Vector((x, y, 0))
        floor_hit = floor.ray_cast(point - .002 * UP, UP, .004)[0]
        cook_hit = plate.ray_cast(point + .002 * UP, -UP, .004)[0]
        if floor_hit is None or cook_hit is None or (floor_hit - cook_hit).length > CONTACT_TOLERANCE:
            raise ValueError("导磁平底未贴合微晶面板")
    print(f"锅底贴合 Z={heat_center.z:.3f} m 台面，轴心对齐左灶", flush=True)
    return obstacles


def main():
    parser = argparse.ArgumentParser()
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--glb", type=Path)
    source.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        check_pot(bpy.context.scene.objects, Matrix.Identity(4), [])
        return
    scene = bpy.context.scene
    pot = scene.objects[POT]
    if args.candidate:
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, loaded):
            loaded.collections = [POT]
        pot.instance_collection = loaded.collections[0]
    elif Path(bpy.path.abspath(pot.instance_collection.library.filepath)).resolve() != LIBRARY / POT / f"{POT}.blend":
        raise ValueError("奶锅未使用正式资产库")
    bpy.context.view_layer.update()
    placement = pot.matrix_world @ Matrix.Translation(-pot.instance_collection.instance_offset)
    axis = check_pot(pot.instance_collection.all_objects, placement, room_geometry(scene, pot, placement))
    if args.render:
        center = placement.translation
        eye = center + Vector((-.70, -.62, .49))
        target = center + Vector((-.007, -.010, .102))
        for name in ("kitchen-pot-fitted", "kitchen-pot-lifted"):
            scene_camera(scene, name, eye, target, 67)
        params = ["--output", str(args.render.resolve()), "--device", "CUDA", "--focus-zone",
                  "8.35", "7.18", "9.85", "9.18", "--width", "1440", "--samples", "44"]
        sys.argv = ["blender", "--", "kitchen-pot-fitted", *params]
        render()
        axis.location.z += LIFT
        bpy.context.view_layer.update()
        sys.argv = ["blender", "--", "kitchen-pot-lifted", *params]
        render()


if __name__ == "__main__":
    main()
