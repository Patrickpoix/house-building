"""复核溲疏回导材质及庭院组团的地面、步道和屏风净空。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_garden import GRASS, GRAVEL_BEDS, PAVER, SCREEN, SHRUB, SHRUB_GROUPS
from check_s001_door_sweep import geometry, tree
from check_s003_counter_stool import room_parts


def extents(mesh, pose):
    points = [pose @ point for point in mesh[0]]
    return [(min(p[i] for p in points), max(p[i] for p in points)) for i in range(3)]


def check_asset(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    if len(meshes) != 3 or any(not obj.data.uv_layers or not obj.data.materials for obj in meshes):
        raise ValueError("需要独立枝干、叶片和白花及各自 UV、PBR")
    leaves, = [obj for obj in meshes if obj.name.startswith("溲疏_对生细齿叶片")]
    colors = leaves.data.color_attributes.active_color
    if colors is None or len(colors.data) < len(leaves.data.vertices):
        raise ValueError("GLB 回导缺少叶面顶点色")
    print(f"GLB 枝、叶、花的三件网格均有 UV 与材质，保留 {len(colors.data)} 个叶色采样。", flush=True)


def check_garden():
    scene = bpy.context.scene
    depsgraph = bpy.context.evaluated_depsgraph_get()
    collection = scene.objects[SHRUB].instance_collection
    roots = [obj for obj in scene.objects if obj.instance_collection == collection]
    expected = sum(len(positions) for _, _, positions in SHRUB_GROUPS)
    if len(roots) != expected:
        raise ValueError(f"庭院溲疏数量 {len(roots)}，布局要求 {expected}")
    ground_names = [GRASS, *("庭院_" + name for name, _, _ in GRAVEL_BEDS)]
    ground = [tree(geometry(scene.objects[name].evaluated_get(depsgraph)), scene.objects[name].matrix_world,
                   epsilon=0.) for name in ground_names]
    structures = {scene.objects[key].instance_collection for key in (PAVER, SCREEN)}
    obstacles = []
    for obj in scene.objects:
        if obj.instance_collection in structures:
            obstacles.extend(room_parts(obj, depsgraph))
        elif obj.type == "MESH" and obj.name.startswith(("wall_", "入户_宽踏步")):
            obstacles.append((obj.name, geometry(obj.evaluated_get(depsgraph)), obj.matrix_world))
    collision_candidates = [(name, extents(mesh, pose), tree(mesh, pose, epsilon=0.))
                            for name, mesh, pose in obstacles]
    up = Vector((0., 0., 1.))
    burial = []
    for root in roots:
        point = root.matrix_world.translation
        path = point + .04*up
        hits = [surface.ray_cast(path, -up, .08)[0] for surface in ground]
        contact = max((hit.z for hit in hits if hit is not None), default=float("-inf"))
        depth = contact - point.z
        if not 0. <= depth <= .005:
            raise ValueError(f"{root.name} 的根颈与实际地面标高不合：{depth*1000:.2f} mm")
        burial.append(depth)
        for _, mesh, pose in room_parts(root, depsgraph):
            bounds = extents(mesh, pose)
            nearby = [(name, shape) for name, other, shape in collision_candidates
                      if all(a <= d and c <= b for (a, b), (c, d) in zip(bounds, other, strict=True))]
            if nearby:
                plant = tree(mesh, pose, epsilon=0.)
                if collisions := [name for name, shape in nearby if plant.overlap(shape)]:
                    raise ValueError(f"{root.name} 与 {collisions} 相交")
    print(f"{len(roots)} 处溲疏根颈均坐落，最大埋深 {max(burial)*1000:.2f} mm，"
          "未与实际步道、外墙、门槛和格栅相交。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--glb", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        check_asset(args.glb)
    else:
        check_garden()


if __name__ == "__main__":
    main()
