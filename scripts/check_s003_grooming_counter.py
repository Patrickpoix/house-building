"""复验台盆小物的承托、净空及指甲剪的回导刃口。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_bathroom_vanity import ASSET, BASIN
from build_s003_grooming_and_ventilation import CLIPPER, COMB, SLIM_CLIPPER, WIDE_COMB
from check_s001_door_sweep import geometry, tree
from check_s003_counter_stool import room_parts
from check_s003_wardrobe import bounds, overlap
from render_s003_review import main as render


UP = Vector((0, 0, 1))


def verify_jaws(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    graph = bpy.context.evaluated_depsgraph_get()
    blades = [bpy.context.scene.objects[f"指甲剪_{side}簧与内收弧刃"] for side in ("下", "上")]
    lower, upper = (tree(geometry(part.evaluated_get(graph)), part.matrix_world) for part in blades)
    x_samples = (0, -.005, .005)
    fronts, gaps = [], []
    for x in x_samples:
        edges = [blade.ray_cast((x, .036, z), (0, -1, 0), .010)[0]
                 for blade, z in ((lower, .0050), (upper, .00635))]
        if any(edge is None for edge in edges):
            raise ValueError(f"刃口截面断开，距中心 {x * 1000:.1f} mm")
        y = min(edge.y for edge in edges) - .00015
        inner_faces = [blade.ray_cast((x, y, .0056), direction, .003)[0]
                       for blade, direction in ((lower, -UP), (upper, UP))]
        if any(face is None for face in inner_faces):
            raise ValueError(f"无法量取刃口张开量，距中心 {x * 1000:.1f} mm")
        fronts.append([edge.y for edge in edges])
        gaps.append(inner_faces[1].z - inner_faces[0].z)
    depths = [(row[index] - fronts[0][index]) * 1000 for row in fronts[1:] for index in (0, 1)]
    if not all(.85 < depth < 1.02 for depth in depths) or not all(.0010 < gap < .00165 for gap in gaps):
        raise ValueError(f"刃线弧深或张口超出设计值 {depths}, {gaps}")
    print(f"上下刃两侧内弧深 {min(depths):.2f}–{max(depths):.2f} mm，"
          f"三处张口 {min(gaps) * 1000:.2f}–{max(gaps) * 1000:.2f} mm。", flush=True)


def verify(scene):
    graph = bpy.context.evaluated_depsgraph_get()
    (data, pose), = ((data, pose) for name, data, pose in room_parts(scene.objects[ASSET], graph) if name == BASIN)
    surface = tree(data, pose)
    for original, replacement in ((COMB, WIDE_COMB), (CLIPPER, SLIM_CLIPPER)):
        root = scene.objects[original]
        collection = root.instance_collection
        if collection.name != replacement or not collection.library.filepath.startswith("//"):
            raise ValueError(f"{replacement} 须从正式库相对链接")
        parts = room_parts(root, graph)
        vertices = [pose @ point for _, raw, pose in parts for point in raw[0]]
        base = min(point.z for point in vertices)
        gaps = []
        for point in (point for point in vertices if point.z < base + .001):
            hit = surface.ray_cast(point + .002 * UP, -UP, .004)[0]
            if hit is None or hit.z - point.z > .00015:
                raise ValueError(f"{root.instance_collection.name} 的底部越过台盆承托区")
            gaps.append(point.z - hit.z)
        if min(gaps) > .00010:
            raise ValueError(f"{root.instance_collection.name} 离开台面")

        limit = bounds(vertices)
        shapes = [tree(raw, pose) for _, raw, pose in parts]
        for instance in graph.object_instances:
            obj = instance.object
            if obj.type != "MESH" or obj.original.name == BASIN or (instance.parent and instance.parent.original == root):
                continue
            box = bounds([instance.matrix_world @ Vector(point) for point in obj.bound_box])
            if overlap(limit, box):
                neighbor = tree(geometry(obj), instance.matrix_world)
                if any(shape.overlap(neighbor) for shape in shapes):
                    raise ValueError(f"{root.instance_collection.name} 与 {obj.name} 相交")
        print(f"{root.instance_collection.name} 检查 {len(gaps)} 个底部点，"
              f"最低间隙 {min(gaps) * 1000:+.3f} mm，邻件无相交。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--glb", type=Path)
    options = sys.argv.index("--") + 1 if "--" in sys.argv else len(sys.argv)
    args, render_args = parser.parse_known_args(sys.argv[options:])
    if args.glb:
        verify_jaws(args.glb)
        return
    verify(bpy.context.scene)
    if render_args:
        sys.argv[options:] = render_args
        render()


if __name__ == "__main__":
    main()
