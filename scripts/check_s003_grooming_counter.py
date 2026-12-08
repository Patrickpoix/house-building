"""复验当代卫浴台盆的小物承托和近邻净空。"""

from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_bathroom_vanity import ASSET, BASIN
from build_s003_grooming_and_ventilation import CLIPPER, COMB, WIDE_COMB
from check_s001_door_sweep import geometry, tree
from check_s003_counter_stool import room_parts
from check_s003_wardrobe import bounds, overlap
from render_s003_review import main as render


UP = Vector((0, 0, 1))


def verify(scene):
    comb = scene.objects[COMB]
    collection = comb.instance_collection
    if collection.name != WIDE_COMB or not collection.library.filepath.startswith("//"):
        raise ValueError(f"{WIDE_COMB} 须从正式库相对链接")
    graph = bpy.context.evaluated_depsgraph_get()
    (data, pose), = ((data, pose) for name, data, pose in room_parts(scene.objects[ASSET], graph) if name == BASIN)
    surface = tree(data, pose)
    for root in (comb, scene.objects[CLIPPER]):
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


if __name__ == "__main__":
    verify(bpy.context.scene)
    if "--" in sys.argv and sys.argv[sys.argv.index("--") + 1:]:
        render()
