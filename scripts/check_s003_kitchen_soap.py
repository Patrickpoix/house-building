"""复验补充瓶的出液孔、石英台接触及两级泵轴行程。"""

import argparse
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_kitchen_modules import NORTH_TOP, WORKTOP
from build_s003_kitchen_soap import NECK_TOP, OUTLET_X, PRESS, SERVICE, SOAP, STROKE, THREAD_PITCH
from build_s003_living import LIBRARY
from check_s001_door_sweep import geometry, tree
from check_s003_oven import intersects
from check_s003_wardrobe import bounds
from render_s003_review import main as render


UP = Vector((0, 0, 1))
REMOVAL = .140
CONTACT = .00020


def stationary(parts):
    return [(name, bounds([pose @ v for v in mesh[0]]), tree(mesh, pose))
            for name, mesh, pose in parts]


def verify_motion(moving, obstacles, delta, label):
    for name, mesh, pose in moving:
        moved = delta @ pose
        box = bounds([moved @ v for v in mesh[0]])
        nearby = [(other, form) for other, limits, form in obstacles if intersects(box, limits)]
        if nearby:
            shape = tree(mesh, moved)
            for other, form in nearby:
                if shape.overlap(form):
                    raise ValueError(f"{label}：{name} 与 {other} 相交")


def room_parts(root, depsgraph, region):
    top, nearby = None, []
    for item in depsgraph.object_instances:
        obj = item.object
        owner = item.parent.original.name if item.parent else None
        if obj.type != "MESH" or owner == root.name:
            continue
        pose = item.matrix_world.copy()
        if owner == WORKTOP and obj.original.name == NORTH_TOP:
            top = tree(geometry(obj), pose)
            continue
        box = bounds([pose @ Vector(v) for v in obj.bound_box])
        if intersects(region, box):
            nearby.append((obj.name, box, tree(geometry(obj), pose)))
    if top is None:
        raise ValueError("缺少正式北侧石英台面")
    return top, nearby


def check(objects, placement, root=None):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    press, service = objects[PRESS], objects[SERVICE]
    parts = {obj: (obj.name, geometry(obj.evaluated_get(depsgraph)), obj.matrix_world.copy())
             for obj in objects if obj.type == "MESH"}
    pressed = [part for obj, part in parts.items() if obj.parent == press]
    cartridge = [part for obj, part in parts.items() if obj.parent == service]
    fixed = [part for obj, part in parts.items() if obj.parent is None]
    if not all((pressed, cartridge, fixed)) or press.parent != service:
        raise ValueError("两级泵轴丢失分件或父子关系")
    surfaces = {name: tree(mesh, pose) for name, mesh, pose in parts.values()}
    bottle = "洗涤剂瓶_圆肩中空灰绿釉炻器"
    handle = surfaces["洗涤剂瓶_成形拉丝按压头"]
    outlet = surfaces["洗涤剂瓶_带贯通孔的齐平聚合物出液芯"]
    ray = Vector((OUTLET_X, 0, .154))
    if outlet.ray_cast(ray, UP, .008)[0] is not None or handle.ray_cast(ray, UP, .010)[0] is not None:
        raise ValueError("出液孔没有穿过出液芯或被金属按压头遮挡")
    if outlet.ray_cast(ray + .0025 * Vector((0, 1, 0)), UP, .009)[0] is None:
        raise ValueError("出液孔周围缺少独立的聚合物管壁")
    open_neck = surfaces[bottle].ray_cast(Vector((0, 0, NECK_TOP + .002)), -UP, .145)[0]
    if open_neck is None or not .006 < open_neck.z < .012:
        raise ValueError("中空瓶颈未贯通至容器底腔")

    press_obstacles = stationary([*fixed, *cartridge])
    service_obstacles = stationary(fixed)
    assembly = [*pressed, *cartridge]
    for mm in range(round(STROKE * 1000) + 1):
        verify_motion(pressed, press_obstacles, Matrix.Translation(-mm / 1000 * UP), f"压泵 {mm} mm")
    unscrew_angle = 540
    for degrees in range(5, unscrew_angle + 1, 5):
        rise = degrees / 360 * THREAD_PITCH
        pose = Matrix.Translation(rise * UP) @ Matrix.Rotation(radians(degrees), 4, "Z")
        verify_motion(assembly, service_obstacles, pose, f"泵盖松开 {degrees}°")
    rotation = Matrix.Rotation(radians(unscrew_angle), 4, "Z")
    first_rise = unscrew_angle / 360 * THREAD_PITCH
    removals = [first_rise, *(mm / 1000 for mm in range(6, round(REMOVAL * 1000) + 1, 2))]
    for rise in removals:
        pose = Matrix.Translation(rise * UP) @ rotation
        verify_motion(assembly, service_obstacles, pose, f"取泵 {rise*1000:g} mm")
    if root is not None:
        center = placement.translation
        region = bounds([center + Vector((x, y, z)) for x in (-.04, .04) for y in (-.04, .04)
                         for z in (0, .170 + REMOVAL)])
        worktop, nearby = room_parts(root, depsgraph, region)
        for x, y in ((.031, 0), (-.031, 0), (0, .031), (0, -.031)):
            point = Vector((x, y, 0))
            foot = surfaces[bottle].ray_cast(point - .004 * UP, UP, .008)[0]
            top = worktop.ray_cast(placement @ point + .004 * UP, -UP, .008)[0]
            if foot is None or top is None or (placement @ foot - top).length > CONTACT:
                raise ValueError("未上釉圈足与石英台面未贴合")
        verify_motion(list(parts.values()), nearby, placement, "住宅闭合")
        for rise in removals:
            verify_motion(assembly, nearby, placement @ Matrix.Translation(rise * UP) @ rotation,
                          f"住宅取泵 {rise*1000:g} mm")
        print(f"未上釉圈足四点贴合 Z={center.z:.3f} m 石英台面。", flush=True)
    print(f"独立出液芯、{STROKE*1000:g} mm 按压、{unscrew_angle}° 旋松及 "
          f"{REMOVAL*1000:g} mm 取泵采样通过。", flush=True)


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
    root = scene.objects[SOAP]
    if args.candidate:
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, linked):
            linked.collections = [SOAP]
        root.instance_collection = linked.collections[0]
    elif Path(bpy.path.abspath(root.instance_collection.library.filepath)).resolve() != LIBRARY / SOAP / f"{SOAP}.blend":
        raise ValueError("洗涤剂瓶未使用正式资产库")
    bpy.context.view_layer.update()
    placement = root.matrix_world @ Matrix.Translation(-root.instance_collection.instance_offset)
    check(root.instance_collection.all_objects, placement, root)
    if args.render:
        name = "kitchen-soap-fitted"
        center = placement.translation
        scene_camera(scene, name, center + Vector((.17, -.60, .315)), center + Vector((.065, 0, .077)), 57)
        sys.argv = ["blender", "--", name, "--output", str(args.render.resolve()), "--device", "CUDA",
                    "--focus-zone", "6.98", "8.17", "9.62", "9.98", "--width", "1440", "--samples", "44"]
        render()


if __name__ == "__main__":
    main()
