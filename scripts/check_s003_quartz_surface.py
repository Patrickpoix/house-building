"""复核石英转角的台面连续性、承托和相关厨房部件。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_kitchen_modules import EAST_TOP, NORTH_TOP, WORKTOP
from build_s003_quartz_surface import JOINT, SEAM
from build_s003_sink_basin import BASIN, WORKTOP_THICKNESS
from build_s003_sink_tap import TAP
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_east_cabinet import CASE, DISHWASHER, check_cabinet, check_dishwasher
from check_s003_sink import check_installation
from check_s003_sink_tap import check_controls, check_deck, installed_transform, kitchen_geometry
from check_s003_wardrobe import bounds
from render_s003_review import main as render


UP = Vector((0., 0., 1.))
TOLERANCE = .00015


def check_corner(root):
    parts, sides = {}, []
    for item in bpy.context.evaluated_depsgraph_get().object_instances:
        if item.object.type != "MESH":
            continue
        name = item.object.original.name
        owner = item.parent.original if item.parent else None
        world = item.matrix_world.copy()
        if owner == root:
            mesh = geometry(item.object)
            parts[name] = bounds([world @ vertex for vertex in mesh[0]]), tree(mesh, world, epsilon=0.)
        elif name.startswith(("北柜_隔板", "东柜_分舱侧板")):
            sides.append(bounds([world @ Vector(vertex) for vertex in item.object.bound_box]))
    (north, north_bvh), (east, east_bvh), (seam, seam_bvh) = (parts[name] for name in (NORTH_TOP, EAST_TOP, SEAM))
    gap = east[0][0] - north[0][1]
    top = north[2][1]
    if (abs(gap - JOINT) > TOLERANCE or abs(north[1][1] - east[1][1]) > TOLERANCE
            or abs(top - east[2][1]) > TOLERANCE or abs(north[2][0] - east[2][0]) > TOLERANCE
            or abs(top - north[2][0] - WORKTOP_THICKNESS) > TOLERANCE):
        raise ValueError("转角台板的分缝、后缘、顶面或板厚超差")
    center = (east[0][0] + north[0][1]) / 2
    for fraction in (.06, .30, .50, .70, .94):
        y = north[1][0] + fraction * (north[1][1] - north[1][0])
        for surface, delta, z in ((north_bvh, -.011, top), (seam_bvh, 0., seam[2][1]), (east_bvh, .011, top)):
            hit = surface.ray_cast(Vector((center + delta, y, top + .005)), -UP, .012)[0]
            if hit is None or abs(hit.z - z) > TOLERANCE:
                raise ValueError(f"台面拼缝在 Y={y:.4f} m 处断开或不齐")
    for board, surface, direction in ((north, north_bvh, -1), (east, east_bvh, 1)):
        for side in sides:
            x, y = ((max(a[0], b[0]) + min(a[1], b[1])) / 2 for a, b in zip(board[:2], side[:2]))
            if (direction * (x - center) < 0 or abs(x - center) > .50
                    or not all(max(a[0], b[0]) < min(a[1], b[1]) for a, b in zip(board[:2], side[:2]))):
                continue
            hit = surface.ray_cast(Vector((x, y, side[2][1] - .004)), UP, .009)[0]
            if hit is not None and abs(hit.z - side[2][1]) < TOLERANCE:
                break
        else:
            raise ValueError("转角靠柜的板底无齐平承托")
    print(f"转角几何缝 {gap*1000:.2f} mm，树脂低于台面 {(top-seam[2][1])*1000:.2f} mm，两板就近落柜。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    versions = parser.add_mutually_exclusive_group()
    versions.add_argument("--baseline", action="store_true")
    versions.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene = bpy.context.scene
    worktop, = linked_asset_roots(WORKTOP, args.candidate)
    if not args.baseline:
        check_corner(worktop)
        check_installation(scene.objects[BASIN])
        tap = scene.objects[TAP]
        placement = installed_transform(tap)
        room, top, basin = kitchen_geometry(scene, tap, placement)
        _, _, fixed = check_controls(tap.instance_collection.all_objects, placement, room, basin)
        check_deck(top, placement, fixed)
        cabinet = scene.objects[CASE]
        _, _, _, parts = check_cabinet(cabinet.instance_collection.all_objects, cabinet)
        check_dishwasher(scene.objects[DISHWASHER], parts)
    if args.render:
        scene_camera(scene, "kitchen-quartz-corner", (8.28, 8.42, 1.56), (9.13, 9.45, .94), 42)
        sys.argv = ["blender", "--", "kitchen-quartz-corner", "kitchen-quartz-and-sink",
                    "--output", str(args.render.resolve()), "--prefix", "", "--device", "CUDA",
                    "--focus-zone", "7.0", "6.8", "9.81", "9.82", "--texture-limit", "2048",
                    "--width", "1550", "--samples", "50"]
        render()


if __name__ == "__main__":
    main()
