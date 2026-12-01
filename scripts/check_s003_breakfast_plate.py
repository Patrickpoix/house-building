"""核对早餐盘的瓷胎厚度及四个正式餐位的承托。"""

import argparse
from math import cos, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_breakfast import PLATE, PLATE_FOOT_INNER, PLATE_FOOT_OUTER, PLATE_HEIGHT, PLATE_RADIUS
from build_s003_living import LIBRARY
from check_s001_door_sweep import geometry, tree
from render_s003_review import main as render


UP = Vector((0, 0, 1))
FOOT = (PLATE_FOOT_INNER + PLATE_FOOT_OUTER) / 2
MAT = "A107"
SECTION = Vector((cos(.31), sin(.31), 0))


def inspect_body(objects, depsgraph):
    part, = [obj for obj in objects if obj.type == "MESH"]
    shape = tree(geometry(part.evaluated_get(depsgraph)), part.matrix_world)
    thickness = []
    for step in range(7):
        radius = step * PLATE_RADIUS * .15
        point = radius * SECTION
        top = shape.ray_cast(point + .04 * UP, -UP, .05)[0]
        bottom = shape.ray_cast(point - .01 * UP, UP, .05)[0]
        if top is None or bottom is None or top.z - bottom.z < .003:
            raise ValueError(f"瓷胎截面过薄或开口，半径 {radius*1000:.1f} mm，内面 {top}，底面 {bottom}")
        thickness.append(top.z - bottom.z)
    for radius, expected in ((FOOT, 0), (FOOT - .010, .00465), (FOOT + .010, .00588)):
        seat = shape.ray_cast(radius * SECTION - .01 * UP, UP, .04)[0]
        if seat is None or abs(seat.z - expected) > .00015:
            raise ValueError(f"圈足与盘背支承不符，半径 {radius*1000:.1f} mm")
    print(f"连续瓷胎七处截面最薄 {min(thickness)*1000:.2f} mm，圈足低于两侧盘背。", flush=True)
    return shape


def mat_surfaces(depsgraph):
    surfaces = []
    for instance in depsgraph.object_instances:
        if instance.object.type != "MESH" or instance.parent is None:
            continue
        parent = instance.parent.original
        if parent.instance_collection and parent.instance_collection.name == MAT:
            surfaces.append(tree(geometry(instance.object), instance.matrix_world))
    return surfaces


def mat_height(surfaces, point):
    hits = [surface.ray_cast(point + .008 * UP, -UP, .016)[0] for surface in surfaces]
    return max((hit.z for hit in hits if hit is not None), default=None)


def check_seats(roots, shape, radius, depsgraph):
    mats = mat_surfaces(depsgraph)
    for root in roots:
        pose = root.matrix_world @ Matrix.Translation(-root.instance_collection.instance_offset)
        gaps = []
        for tick in range(12):
            theta = tau * tick / 12
            local = Vector((radius * cos(theta), radius * sin(theta), 0))
            sole = shape.ray_cast(local - .01 * UP, UP, .02)[0]
            if sole is None or abs(sole.z) > .00002:
                raise ValueError(f"{root.name} 圈足未落在资产零面")
            ground = pose @ sole
            contact = mat_height(mats, ground)
            if contact is None or abs(ground.z - contact) > .00016:
                raise ValueError(f"{root.name} 在第 {tick + 1} 点未与餐垫贴合，接触标高 {contact}")
            gaps.append(ground.z - contact)
        print(f"{root.name} 圈足十二点最大接触误差 {max(map(abs, gaps))*1000:.2f} mm。", flush=True)


def linked_asset_roots(asset, candidate):
    formal = LIBRARY / asset / f"{asset}.blend"
    roots = [obj for obj in bpy.context.scene.objects if obj.instance_collection
             and obj.instance_collection.library
             and Path(bpy.path.abspath(obj.instance_collection.library.filepath)).resolve() == formal]
    if candidate and roots:
        with bpy.data.libraries.load(str(candidate.resolve()), link=True) as (_, loaded):
            loaded.collections = [asset]
        for root in roots:
            root.instance_collection = loaded.collections[0]
    bpy.context.view_layer.update()
    return roots


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--glb", type=Path)
    modes.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        inspect_body(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    roots = linked_asset_roots(PLATE, args.candidate)
    if len(roots) != 4:
        raise ValueError(f"正式住宅需要四处早餐盘引用，实际为 {len(roots)}")
    depsgraph = bpy.context.evaluated_depsgraph_get()
    plate = inspect_body(roots[0].instance_collection.all_objects, depsgraph)
    check_seats(roots, plate, FOOT, depsgraph)
    if args.render:
        from build_s003_cooktop import scene_camera

        origin = min(roots, key=lambda root: root.location.x + root.location.y).matrix_world.translation
        name = "dining-breakfast-plate"
        scene_camera(bpy.context.scene, name, origin + Vector((-.37, -.57, .33)),
                     origin + Vector((.03, .03, PLATE_HEIGHT / 2)), 62)
        sys.argv = ["blender", "--", name, "--output", str(args.render.resolve()), "--device", "CUDA",
                    "--focus-zone", "4.93", "6.30", "7.30", "8.05", "--width", "1500", "--samples", "48"]
        render()


if __name__ == "__main__":
    main()
