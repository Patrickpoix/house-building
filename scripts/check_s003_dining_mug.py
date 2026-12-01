"""复验青灰釉杯的连续胎体、杯口和餐桌落位。"""

import argparse
from math import cos, sin, tau
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_table_setting import MAT, MUG, MUG_BODY
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_placemat import check_table
from render_s003_review import main as render


def check_body(obj, depsgraph):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    try:
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.000001)
        if (any(not edge.is_manifold for edge in bm.edges) or not bm.faces
                or len(bm.verts) - len(bm.edges) + len(bm.faces) != 0 or bm.calc_volume(signed=True) <= 0):
            raise ValueError("杯身、圈足和贯通握把未形成一体陶胎")
    finally:
        bm.free()
    surface = tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world)
    through_grip = surface.ray_cast(Vector((.056, -.020, .051)), Vector((0, 1, 0)), .040)[0]
    if through_grip is not None:
        raise ValueError("杯柄内孔封死")
    radii = []
    for z in (.025, .050, .077, .092):
        for index in range(16):
            angle = tau * index / 16
            hit = surface.ray_cast(Vector((0, 0, z)), Vector((cos(angle), sin(angle), 0)), .046)[0]
            if hit is None:
                raise ValueError("杯壁有开口或内腔异常")
            radii.append(hit.xy.length)
    if min(radii) < .033 or max(radii) > .043:
        raise ValueError("柄脚侵入内壁，或杯口内径偏离原设计")
    print(f"连续陶胎与贯通握把通过，内壁 64 点半径 {min(radii)*1000:.2f}–{max(radii)*1000:.2f} mm。",
          flush=True)


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--glb", type=Path)
    mode.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        check_body(bpy.context.scene.objects[MUG_BODY], bpy.context.evaluated_depsgraph_get())
        return
    mugs = linked_asset_roots(MUG, args.candidate)
    mats = linked_asset_roots(MAT, None)
    check_table(mats, bpy.context.evaluated_depsgraph_get(), mugs=mugs)
    if args.render:
        sys.argv = ["blender", "--", "table-setting-detail", "--output", str(args.render.resolve()),
                    "--prefix", "", "--device", "CUDA", "--focus-zone", "4.9", "6.25", "7.5", "8.3",
                    "--width", "1500", "--samples", "48"]
        render()


if __name__ == "__main__":
    main()
