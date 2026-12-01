"""检查炻器足圈、内腔及调味罐木盖的提取行程。"""

import argparse
from math import cos, hypot, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import JAR
from build_s003_kitchen_modules import WORKTOP
from build_s003_living import LIBRARY
from build_s003_spice_jar import GASKET, JAR_BODY, LID_AXIS, LID_WOOD, RIM_HEIGHT, THROAT
from check_s001_door_sweep import geometry, tree
from check_s003_folding_cabinet import overlaps
from check_s003_wardrobe import bounds
from render_s003_review import main as render


UP = Vector((0, 0, 1))
TRAVEL_MM, FOOT_RADIUS = 80, .0396
RADIAL = [Vector((cos(tau * i / 8), sin(tau * i / 8), 0)) for i in range(8)]


def jar_parts(objects, depsgraph):
    axis, part = objects[LID_AXIS], objects[JAR_BODY]
    raw = geometry(part.evaluated_get(depsgraph))
    body = tree(raw, part.matrix_world)
    lid = {obj.name: (geometry(obj.evaluated_get(depsgraph)), obj.matrix_world.copy())
           for obj in axis.children if obj.type == "MESH"}
    if len(lid) != 4:
        raise ValueError("独立盖总成应含木盖、提钮、硅胶密封与扣件")
    inner = body.ray_cast(.11 * UP, -UP, .12)[0]
    underside = body.ray_cast(-.01 * UP, UP, .02)[0]
    if inner is None or underside is None or not .005 < inner.z - underside.z < .0065:
        raise ValueError("炻器内底厚度失配")
    wood = tree(*lid[LID_WOOD])
    distances, throat = [], []
    for outward in RADIAL:
        spot = .043 * outward + RIM_HEIGHT * UP
        lip = body.ray_cast(spot + .003 * UP, -UP, .007)[0]
        shoulder = wood.ray_cast(spot - .003 * UP, UP, .007)[0]
        neck = body.ray_cast(.0874 * UP, outward, .05)[0]
        foot = body.ray_cast(FOOT_RADIUS * outward - .003 * UP, UP, .01)[0]
        if any(point is None for point in (lip, shoulder, neck, foot)):
            raise ValueError("罐口、木盖挡肩或无釉足圈不连续")
        if abs(foot.z) > .00003 or abs(neck.xy.length - THROAT) > .00006:
            raise ValueError("足圈或密封罐口尺度失配")
        distances.append(shoulder.z - lip.z)
        throat.append(neck.xy.length)
    seal = max(hypot(point.x, point.y) for point in lid[GASKET][0][0])
    gap = min(throat) - seal
    if not all(0 < value < .0002 for value in distances) or not 0 < gap < .00018:
        raise ValueError(f"密封唇或木盖落座失配 {gap} {distances}")
    print(f"罐口 Ø{2*THROAT*1000:.1f} mm，盖肩最大间隙 {max(distances)*1000:.2f} mm，"
          f"硅胶唇最小径向间隙 {gap*1000:.2f} mm。", flush=True)
    return axis, (raw, part.matrix_world.copy()), lid


def sweep(body, lid, space, nearby=()):
    body_tree = tree(body[0], space @ body[1])
    for distance in range(0, TRAVEL_MM + 1, 2):
        lift = Matrix.Translation(space.to_3x3() @ (.001 * distance * UP))
        for name, (mesh, local) in lid.items():
            pose = lift @ space @ local
            part = tree(mesh, pose)
            if part.overlap(body_tree):
                raise ValueError(f"{distance} mm 时{name}与炻器罐口相交")
            extent = bounds([pose @ item for item in mesh[0]])
            for label, volume, surface in nearby:
                if overlaps(extent, volume) and part.overlap(surface):
                    raise ValueError(f"{distance} mm 时{name}与{label}相交")
    print(f"提盖 0–{TRAVEL_MM} mm 每 2 mm 检查通过。", flush=True)


def verify_room(depsgraph, root, body, lid, space):
    extent = bounds([space @ pose @ point for mesh, pose in lid.values() for point in mesh[0]])
    window = [extent[0], extent[1], (space.translation.z - .03, extent[2][1] + TRAVEL_MM * .001)]
    slabs, nearby = [], []
    for instance in depsgraph.object_instances:
        obj = instance.object
        parent = instance.parent.original if instance.parent else None
        if obj.type != "MESH" or parent == root:
            continue
        pose = instance.matrix_world
        region = bounds([pose @ Vector(point) for point in obj.bound_box])
        if not overlaps(region, window):
            continue
        surface = tree(geometry(obj), pose)
        nearby.append((obj.name, region, surface))
        if parent and parent.name == WORKTOP:
            slabs.append(surface)
    rests = []
    for outward in RADIAL:
        foot = space @ (FOOT_RADIUS * outward)
        hits = [surface.ray_cast(foot + .012 * UP, -UP, .03)[0] for surface in slabs]
        contact = max((point.z for point in hits if point is not None), default=None)
        if contact is None or not -.00003 < foot.z - contact < .00018:
            raise ValueError(f"调味罐足圈未落在石英台面 {tuple(foot)}，台面标高 {contact}")
        rests.append(foot.z - contact)
    print(f"石英台面八点承托，最大间隙 {max(rests)*1000:.2f} mm。", flush=True)
    sweep(body, lid, space, nearby)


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
        _, body, lid = jar_parts(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        sweep(body, lid, Matrix.Identity(4))
        return
    scene = bpy.context.scene
    root = scene.objects[JAR]
    if args.candidate:
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, loaded):
            loaded.collections = [JAR]
        root.instance_collection = loaded.collections[0]
    elif Path(bpy.path.abspath(root.instance_collection.library.filepath)).resolve() != LIBRARY / JAR / f"{JAR}.blend":
        raise ValueError("调味罐未使用正式资产库")
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    axis, body, lid = jar_parts(root.instance_collection.all_objects, depsgraph)
    space = root.matrix_world @ Matrix.Translation(-root.instance_collection.instance_offset)
    verify_room(depsgraph, root, body, lid, space)
    if args.render:
        origin = root.matrix_world.translation
        closed, raised = "kitchen-spice-jar-fitted", "kitchen-spice-jar-lift"
        scene_camera(scene, closed, origin + Vector((-.34, -.26, .25)), origin + Vector((0, .037, .078)), 53)
        scene_camera(scene, raised, origin + Vector((-.40, -.22, .25)), origin + Vector((0, .028, .097)), 53)
        options = ["--output", str(args.render.resolve()), "--device", "CUDA", "--focus-zone",
                   "8.25", "7.75", "10.05", "9.92", "--width", "1500", "--samples", "44"]
        sys.argv = ["blender", "--", closed, *options]
        render()
        axis.location.z += TRAVEL_MM / 1000
        bpy.context.view_layer.update()
        sys.argv = ["blender", "--", raised, *options]
        render()


if __name__ == "__main__":
    main()
