"""从正式双格式核对皂印深度、导水坡度和台面承托。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_kitchen_utensil_rail import collection_space
from build_s003_soap_dish import BAR, BAR_TOP, DISH, FOOT_DEPTH, FOOT_WIDTH, RIB_CROWN, RIB_X, SOAP, STAMP_MARKS
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_vanity import UP, verify_counter_seat
from render_s003_review import main as render


def inspect_dish(objects, depsgraph):
    def surface(name):
        obj = objects[name]
        return tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world)

    dish, bar = surface(DISH), surface(BAR)
    if dish.overlap(bar):
        raise ValueError("皂块侵入皂座导水筋或瓷壁")
    gaps, marks, slopes = [], [], []
    for center in RIB_X:
        for fraction, y in ((-.52, -.0102), (.04, .00112), (.49, .0108)):
            x = center + fraction * RIB_CROWN
            tip = dish.ray_cast(Vector((x, y, .018)), -UP, .015)[0]
            sole = bar.ray_cast(Vector((x, y, .004)), UP, .018)[0]
            if tip is None or sole is None or not .000008 < sole.z - tip.z < .00008:
                raise ValueError(f"皂块在 X={x}、Y={y} 的落座异常，筋顶 {tip}，皂底 {sole}")
            gaps.append((sole.z - tip.z) * 1000)
    for a, b in zip(RIB_X[:-1], RIB_X[1:], strict=True):
        x = (a + b) / 2
        path = [dish.ray_cast(Vector((x, y, .018)), -UP, .015)[0] for y in (-.020, -.012, -.004, .004, .012, .020)]
        if any(hit is None for hit in path):
            raise ValueError("皂座导水道缺少完整瓷底")
        for high, low in zip(path[:-1], path[1:], strict=True):
            if high.z - low.z < .00012:
                raise ValueError("导水槽欠坡或中途积水")
        slopes.append((path[0].z - path[-1].z) * 1000)
    for (x, y), *_ in STAMP_MARKS:
        stamp = bar.ray_cast(Vector((x, y, .044)), -UP, .016)[0]
        if stamp is None or not .00028 < BAR_TOP - stamp.z < .00040:
            raise ValueError("皂面水纹缺少实切压印")
        marks.append((BAR_TOP - stamp.z) * 1000)
    print(f"六个测站每槽落差 {min(slopes):.2f}–{max(slopes):.2f} mm。"
          f"皂块九点距筋顶 {min(gaps):.3f}–{max(gaps):.3f} mm，皂印深 {max(marks):.2f} mm。", flush=True)
    return dish


def main():
    parser = argparse.ArgumentParser()
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--glb", type=Path)
    inputs.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        bpy.context.view_layer.update()
        inspect_dish(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    scene = bpy.context.scene
    root, = linked_asset_roots(SOAP, args.candidate)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    dish = inspect_dish(root.instance_collection.all_objects, depsgraph)
    samples = ((-.020, -FOOT_DEPTH/2 + .00055), (.020, -FOOT_DEPTH/2 + .00055),
               (-.020, FOOT_DEPTH/2 - .00055), (.020, FOOT_DEPTH/2 - .00055),
               (-FOOT_WIDTH/2 + .00055, -.007), (-FOOT_WIDTH/2 + .00055, .007),
               (FOOT_WIDTH/2 - .00055, -.007), (FOOT_WIDTH/2 - .00055, .007))
    verify_counter_seat(scene, root, dish, samples, depsgraph)
    if args.render:
        space = collection_space(root)
        name = "bathroom-glazed-soap-dish"
        scene_camera(scene, name, space @ Vector((.13, -.23, .20)), space @ Vector((-.025, .005, .010)), 55)
        sys.argv = ["blender", "--", name, "--output", str(args.render.resolve()), "--prefix", "",
                    "--device", "CUDA", "--focus-zone", "3.5", ".4", "6.8", "3.0",
                    "--width", "1500", "--samples", "64"]
        render()


if __name__ == "__main__":
    main()
