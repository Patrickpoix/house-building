"""复验洗涤海绵的层间接触、石英台面与沥水架净空。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_household_essentials import LAYER_SPONGE, SPONGE
from check_s001_door_sweep import geometry, tree
from check_s003_kitchen_rack import UP, bounds, counter_geometry
from render_s003_review import main as render


def check(root):
    graph = bpy.context.evaluated_depsgraph_get()
    collection = root.instance_collection
    placement = root.matrix_world @ Matrix.Translation(-collection.instance_offset)
    points, layers = [], []
    for part in collection.all_objects:
        if part.type == "MESH":
            mesh = geometry(part.evaluated_get(graph))
            pose = placement @ part.matrix_world
            points.extend(pose @ p for p in mesh[0])
            layers.append(tree(mesh, pose))
    counter, obstacles, _ = counter_geometry(root, bounds(points), graph)
    for name, _, shape in obstacles:
        if any(layer.overlap(shape) for layer in layers):
            raise ValueError(f"海绵与 {name} 相交")
    errors = []
    for x in (-.045, 0, .045):
        for y in (-.022, 0, .022):
            point = placement @ Vector((x, y, 0))
            top = counter.ray_cast(point + UP*.005, -UP, .010)[0]
            spans = []
            for layer in layers:
                low = layer.ray_cast(point - UP*.01, UP, .06)[0]
                high = layer.ray_cast(point + UP*.05, -UP, .06)[0]
                spans.append((low.z, high.z))
            for low, high in sorted(spans):
                errors.append(abs(low - top.z))
                top.z = high
    print("接触采样", len(errors), "最大偏差 mm", 1000*max(errors), flush=True)
    if max(errors) > .0001:
        raise ValueError("层间或台面贴合不良")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--trial", type=Path, required=True)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    root = bpy.context.scene.objects[SPONGE]
    if args.render:
        params = ["kitchen-sponge-detail", "--output", str(args.render), "--focus-zone",
                  "7.65", "8.65", "9.4", "10.35", "--width", "1440", "--samples", "48",
                  "--texture-limit", "2048", "--device", "CUDA"]
        sys.argv = ["blender", "--", *params, "--prefix", "before-"]
        render()
    with bpy.data.libraries.load(str(args.trial.resolve()), link=True) as (_, target):
        target.collections = [LAYER_SPONGE]
    root.instance_collection = target.collections[0]
    bpy.context.view_layer.update()
    check(root)
    if args.render:
        sys.argv = ["blender", "--", *params, "--prefix", "after-"]
        render()


if __name__ == "__main__":
    main()
