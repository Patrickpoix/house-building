"""复验浴垫的织层关系和住宅淋浴外铺设。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_bath_mat import BACKING, DEPTH, GROUND, GROUND_TOP, MAT, PILE, RIBBED_DEPTH, RIBBED_MAT, RIBBED_WIDTH, WIDTH
from build_s003_cooktop import scene_camera
from build_s003_kitchen_utensil_rail import collection_space
from check_s003_entry_mat import check_floor
from render_s003_review import main as render


def check_layers(path, width, depth, edge):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    objects = bpy.context.scene.objects
    limits = []
    for name in (BACKING, GROUND, PILE):
        obj = objects[name]
        pts = [obj.matrix_world @ Vector(v) for v in obj.bound_box]
        limits.append(tuple((min(p[i] for p in pts), max(p[i] for p in pts)) for i in range(3)))
    back, cloth, loops = limits
    if (abs(back[2][0]) > .00002 or back[2][1] <= cloth[2][0]
            or abs(cloth[0][1] - cloth[0][0] - width) > .00005
            or abs(cloth[1][1] - cloth[1][0] - depth) > .00005
            or loops[2][0] >= GROUND_TOP or not .0108 < loops[2][1] < .0119):
        raise ValueError("止滑层、平织承托与毛圈高度超差")
    pile = objects[PILE]
    if not all(cloth[i][0] + edge < loops[i][0] < loops[i][1] < cloth[i][1] - edge for i in (0, 1)):
        raise ValueError("毛圈越过平织边")
    if len(pile.data.materials) != 2:
        raise ValueError("浴垫棉圈材质欠缺")
    print(f"棉圈最高点 {loops[2][1]*1000:.2f} mm，织层与防滑背衬搭接，织边连续。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    versions = parser.add_mutually_exclusive_group()
    versions.add_argument("--candidate", type=Path)
    versions.add_argument("--glb", type=Path)
    parser.add_argument("--ribbed", action="store_true", help="复验 A312 暖砂棉棱浴垫")
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    width, depth, edge = (RIBBED_WIDTH, RIBBED_DEPTH, .010) if args.ribbed else (WIDTH, DEPTH, .013)
    if args.glb:
        check_layers(args.glb, width, depth, edge)
        return
    expected = RIBBED_MAT if args.ribbed else MAT
    root = bpy.context.scene.objects[MAT]
    if args.candidate:
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, loaded):
            loaded.collections = [expected]
        root.instance_collection = loaded.collections[0]
    bpy.context.view_layer.update()
    if root.instance_collection.name != expected:
        raise ValueError(f"浴垫原位未链接 {expected}")
    if not args.candidate:
        path = root.instance_collection.library.filepath.replace("\\", "/")
        if path != f"//assets/{expected}/{expected}.blend":
            raise ValueError(f"浴垫原位未使用正式相对资产链接 {path}")
    check_floor(root, collection_space(root), width, depth)
    if args.render:
        scene = bpy.context.scene
        scene_camera(scene, "bathroom-cotton-hem", (5.94, .87, .41), (5.38, 1.04, .035), 48)
        sys.argv = ["blender", "--", "bathroom-cotton-mat", "bathroom-cotton-hem",
                    "--device", "CUDA", "--output", str(args.render.resolve()), "--prefix", "",
                    "--focus-zone", "4.0", ".2", "6.5", "2.8", "--texture-limit", "2048",
                    "--width", "1540", "--samples", "48"]
        render()


if __name__ == "__main__":
    main()
