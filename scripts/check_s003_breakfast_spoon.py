"""核对茶匙一体钢坯、匙腔和四处餐位落座。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_breakfast import SPOON
from build_s003_cooktop import scene_camera
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import UP, linked_asset_roots, mat_height, mat_surfaces
from render_s003_review import main as render


CONTACTS = (-.057, .0445)
SECTION_X = .00012


def spoon_body(objects, depsgraph):
    part, = [obj for obj in objects if obj.type == "MESH"]
    shape = tree(geometry(part.evaluated_get(depsgraph)), part.matrix_world)

    def upper(x, y):
        return shape.ray_cast(Vector((x, y, .025)), -UP, .03)[0]

    depths = []
    for y in (-.050, -.028, -.010, 0, .008, .016, .026, .0445, .052, .062):
        top = upper(SECTION_X, y)
        bottom = shape.ray_cast(Vector((SECTION_X, y, -.006)), UP, .030)[0]
        if top is None or bottom is None or not .0008 <= top.z - bottom.z <= .0032:
            raise ValueError(f"钢坯在 Y={y*1000:.1f} mm 处断开或厚度失配")
        depths.append(top.z - bottom.z)
    center = upper(SECTION_X, .0445)
    sides = [upper(x, .0445) for x in (-.0165, .0165)]
    if any(side is None or side.z - center.z < .006 for side in sides):
        raise ValueError("匙腔没有足够的双侧曲率")
    seats = [shape.ray_cast(Vector((SECTION_X, y, -.006)), UP, .009)[0] for y in CONTACTS]
    if any(seat is None or abs(seat.z) > .000025 for seat in seats):
        raise ValueError(f"握柄或匙背底面未落在资产零面，测得 {seats}")
    print(f"钢坯十处连续厚度 {min(depths)*1000:.2f} 至 {max(depths)*1000:.2f} mm，匙腔和两处承托面通过。", flush=True)
    return seats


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
        spoon_body(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    roots = linked_asset_roots(SPOON, args.candidate)
    if len(roots) != 4:
        raise ValueError(f"住宅应有四处钢匙引用，实际为 {len(roots)}")
    depsgraph = bpy.context.evaluated_depsgraph_get()
    contacts = spoon_body(roots[0].instance_collection.all_objects, depsgraph)
    mats = mat_surfaces(depsgraph)
    gaps = []
    for root in roots:
        pose = root.matrix_world @ Matrix.Translation(-root.instance_collection.instance_offset)
        for local in contacts:
            ground = pose @ local
            height = mat_height(mats, ground)
            if height is None or abs(ground.z - height) > .00016:
                raise ValueError(f"{root.name} 握柄或匙背未落在餐垫上")
            gaps.append(abs(ground.z - height))
    print(f"四个餐位各两处承托通过，最大误差 {max(gaps)*1000:.2f} mm。", flush=True)
    if args.render:
        origin = min(roots, key=lambda root: root.location.x + root.location.y).matrix_world.translation
        name = "dining-teaspoon"
        scene_camera(bpy.context.scene, name, origin + Vector((-.23, -.23, .30)),
                     origin + Vector((.044, .005, .009)), 63)
        sys.argv = ["blender", "--", name, "--output", str(args.render.resolve()), "--device", "CUDA",
                    "--focus-zone", "4.93", "6.30", "7.30", "8.05", "--width", "1500", "--samples", "48"]
        render()


if __name__ == "__main__":
    main()
