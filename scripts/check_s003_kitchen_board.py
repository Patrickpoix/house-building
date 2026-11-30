"""检查白橡砧板两端握位、台面支承及木柄刀落位。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import KNIFE
from build_s003_kitchen_modules import WORKTOP
from build_s003_kitchen_props import BOARD
from build_s003_living import LIBRARY
from check_s001_door_sweep import geometry, tree
from render_s003_review import main as render


UP = Vector((0, 0, 1))
CONTACT_TOLERANCE = .00015


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene = bpy.context.scene
    board, knife, top = (scene.objects[asset] for asset in (BOARD, KNIFE, WORKTOP))
    if args.candidate:
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, loaded):
            loaded.collections = [BOARD]
        board.instance_collection = loaded.collections[0]
    elif Path(bpy.path.abspath(board.instance_collection.library.filepath)).resolve() != LIBRARY / BOARD / f"{BOARD}.blend":
        raise ValueError("砧板未使用正式资产库")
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
    tables, grips = [], []
    for item in depsgraph.object_instances:
        owner = item.parent.original if item.parent else None
        if item.object.type != "MESH":
            continue
        if owner == top:
            tables.append(tree(geometry(item.object), item.matrix_world.copy()))
        elif owner == knife and item.object.original.name.startswith("厨刀_橡木柄片"):
            points = [item.matrix_world @ Vector(v) for v in item.object.bound_box]
            grips.append(sum(points, Vector()) / 8)
            grips[-1].z = min(point.z for point in points)
    for x in (-.12, .12):
        for y in (-.08, .08):
            there = pose @ Vector((x, y, 0))
            hit = surface.ray_cast(there - .004 * UP, UP, .009)[0]
            supported = [point for part in tables if (point := part.ray_cast(there + .004 * UP, -UP, .009)[0]) is not None]
            if hit is None or len(supported) != 1 or (supported[0] - hit).length > CONTACT_TOLERANCE:
                raise ValueError("砧板底面未贴合石英台面")
    point = min(grips, key=lambda p: p.z)
    hit = surface.ray_cast(point + .005 * UP, -UP, .010)[0]
    if hit is None or abs(hit.z - point.z) > CONTACT_TOLERANCE:
        raise ValueError("下刀柄与砧板工作面未贴合")
    print(f"左右握位：{sizes[0]*1000:.1f}/{sizes[1]*1000:.1f} mm。台面四点与 Z={hit.z:.3f} m 刀柄贴合。",
          flush=True)
    if args.render:
        center = pose.translation
        name = "kitchen-board-fitted"
        scene_camera(scene, name, center + Vector((-.66, -.52, .43)), center + Vector((0, 0, .011)), 60)
        sys.argv = ["blender", "--", name, "--output", str(args.render.resolve()), "--device", "CUDA",
                    "--focus-zone", "8.3", "7.5", "9.85", "9.45", "--width", "1440", "--samples", "44"]
        render()


if __name__ == "__main__":
    main()
