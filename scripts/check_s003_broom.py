"""复验扫帚在回导中的植束接合及家政间地墙承托。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_broom import BRISTLES, SHAFT, WOOD_HEAD
from build_s003_cooktop import scene_camera
from build_s003_kitchen_utensil_rail import collection_space
from build_s003_table_and_cleaning import BROOM, MOP
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_counter_stool import room_parts
from check_s003_washer import TILES
from render_s003_review import main as render


UP = Vector((0., 0., 1.))
NORTH = Vector((0., 1., 0.))


def check_glb(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    depsgraph = bpy.context.evaluated_depsgraph_get()
    objects = bpy.context.scene.objects
    head, bundle = (objects[name].evaluated_get(depsgraph) for name in (WOOD_HEAD, BRISTLES))
    fibres = geometry(bundle)
    planted = tree(geometry(head), head.matrix_world).overlap(tree(fibres, bundle.matrix_world))
    for edge in (-.070, -.035, 0., .035, .070):
        if not any(abs((bundle.matrix_world @ fibres[0][fibres[1][face][0]]).x - edge) < .0175
                   for _, face in planted):
            raise ValueError(f"木刷头 X={edge:.3f} m 的植束未接合")
    print("木刷头沿宽度五段均与实际纤维接合。", flush=True)


def room_fit(root):
    scene = bpy.context.scene
    depsgraph = bpy.context.evaluated_depsgraph_get()
    parts = {name: (raw, pose) for name, raw, pose in room_parts(root, depsgraph)}
    tiles = [tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world, epsilon=0.)
             for obj in scene.objects if obj.type == "MESH" and obj.name.startswith(TILES)]
    fiber, pose = parts[BRISTLES]
    tips = [(pose @ vertex) for vertex in fiber[0] if vertex.z <= .00095]
    minimums = []
    for index in range(5):
        left = root.location.x - .120 + .048*index
        spot = min((point for point in tips if left <= point.x < left+.048), key=lambda p: p.z)
        hits = [face.ray_cast(spot + .006*UP, -UP, .012)[0] for face in tiles]
        minimums.append(spot.z - max(hit.z for hit in hits if hit is not None))
    if max(map(abs, minimums)) > .00023:
        raise ValueError(f"五段纤维末梢接地偏离 {tuple(round(value*1000, 3) for value in minimums)} mm")
    raw, pose = parts[SHAFT]
    tip = max((pose @ vertex for vertex in raw[0]), key=lambda p: p.y)
    walls = [tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world, epsilon=0.)
             for obj in scene.objects if obj.type == "MESH" and obj.name.startswith("wall_utility_north")]
    hits = [wall.ray_cast(tip - .010*NORTH, NORTH, .025)[0] for wall in walls]
    gap = min(hit.y for hit in hits if hit is not None) - tip.y
    print(f"五段最低刷丝最大台阶 {1000*max(map(abs, minimums)):.3f} mm。柄端至墙 {gap*1000:.3f} mm。", flush=True)
    if not -.00005 <= gap <= .00045:
        raise ValueError("扫帚柄未正确承靠家政北墙")
    broom = [tree(raw, pose, epsilon=0.) for raw, pose in parts.values()]
    mop = [tree(raw, pose, epsilon=0.) for _, raw, pose in room_parts(scene.objects[MOP], depsgraph)]
    if any(piece.overlap(neighbor) for piece in broom for neighbor in mop):
        raise ValueError("扫帚与相邻平板拖把相交")
    print("扫帚与拖把无网格相交。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--glb", type=Path)
    modes.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        check_glb(args.glb)
        return
    root, = linked_asset_roots(BROOM, args.candidate)
    room_fit(root)
    if args.render:
        pose = collection_space(root)
        scene_camera(bpy.context.scene, "utility-broom-bristles", pose @ Vector((.34, -.47, .22)),
                     pose @ Vector((0., 0., .055)), 58)
        sys.argv = ["blender", "--", "utility-floor-care", "utility-broom-bristles",
                    "--output", str(args.render.resolve()), "--prefix", "", "--device", "CUDA",
                    "--focus-zone", "3.75", "2.37", "6.46", "4.42", "--texture-limit", "2048",
                    "--width", "1480", "--samples", "46"]
        render()


if __name__ == "__main__":
    main()
