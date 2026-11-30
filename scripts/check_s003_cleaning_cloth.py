"""核对蜂巢棉裁片的两层厚度、缝边及家政台接触。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cleaning_cloth import BODY, CLEANING_VIEW, STITCH, THICKNESS, cleaning_view, worktop_pose
from build_s003_kitchen_everyday import RAG
from build_s003_living import LIBRARY
from check_s001_door_sweep import geometry, tree
from check_s003_folding_cabinet import overlaps
from check_s003_wardrobe import bounds
from render_s003_review import main as render


UP = Vector((0, 0, 1))
SAMPLE_POINTS = [(x, y) for x in (-.10, 0, .10) for y in (-.038, 0, .041)]


def local_cloth(objects, depsgraph):
    body = objects[BODY].evaluated_get(depsgraph)
    stitch = objects[STITCH].evaluated_get(depsgraph)
    raw = geometry(body)
    seam_raw = geometry(stitch)
    shell = tree(raw, body.matrix_world)
    if not shell.overlap(tree(seam_raw, stitch.matrix_world)):
        raise ValueError("包缝棉线未穿入裁片边缘")
    gaps = []
    for x, y in SAMPLE_POINTS:
        point = Vector((x, y, -.002))
        hits = []
        for _ in range(5):
            hit = shell.ray_cast(point, UP, .025)[0]
            if hit is None:
                break
            hits.append(hit.z)
            point = hit + .000018 * UP
        if len(hits) != 4:
            raise ValueError(f"折叠裁片的两层表面不完整 {(x, y)} {hits}")
        bottom, first, second, top = hits
        if any(abs(depth - THICKNESS) > .00008 for depth in (first - bottom, top - second)):
            raise ValueError(f"蜂巢棉厚度失配 {(x, y)} {hits}")
        if not 0 < second - first < .002:
            raise ValueError(f"双层接触关系失配 {(x, y)} {hits}")
        gaps.append(second - first)
    print(f"九处检出两层各 {THICKNESS*1000:.2f} mm，层间间隙 {min(gaps)*1000:.2f}–{max(gaps)*1000:.2f} mm。",
          flush=True)
    return [(raw, body.matrix_world.copy()), (seam_raw, stitch.matrix_world.copy())]


def room_contact(root, slab, slab_pose, parts, depsgraph):
    space = root.matrix_world @ Matrix.Translation(-root.instance_collection.instance_offset)
    world_parts = [(raw, space @ pose) for raw, pose in parts]
    shell, stitch = [tree(raw, pose) for raw, pose in world_parts]
    support = tree(geometry(slab.evaluated_get(depsgraph)), slab_pose)
    if shell.overlap(support) or stitch.overlap(support):
        raise ValueError("清洁布或包边线穿入家政台面")
    distances = []
    for x, y in SAMPLE_POINTS:
        point = space @ Vector((x, y, -.003))
        foot = shell.ray_cast(point, UP, .01)[0]
        table = support.ray_cast(point + .008 * UP, -UP, .012)[0]
        if foot is None or table is None or not 0 <= foot.z - table.z < .0004:
            raise ValueError(f"家政台下层裁片承托失配 {(x, y)}")
        distances.append(foot.z - table.z)
    occupied = bounds([pose @ point for raw, pose in world_parts for point in raw[0]])
    region = [(low - .05, high + .05) for low, high in occupied]
    near = 0
    for instance in depsgraph.object_instances:
        obj = instance.object
        if obj.type != "MESH" or obj.original == slab or (instance.parent and instance.parent.original == root):
            continue
        pose = instance.matrix_world
        if not overlaps(bounds([pose @ Vector(point) for point in obj.bound_box]), region):
            continue
        near += 1
        other = tree(geometry(obj), pose)
        if shell.overlap(other) or stitch.overlap(other):
            raise ValueError(f"清洁布与附近物件相交：{obj.name}")
    print(f"家政台九点承托最大间隙 {max(distances)*1000:.2f} mm，{near} 件邻近网格通过精确相交检查。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--glb", type=Path)
    modes.add_argument("--candidate", type=Path)
    modes.add_argument("--fit-output", type=Path, help="保存指向正式库的住宅摆位")
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        local_cloth(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    scene = bpy.context.scene
    root = scene.objects[RAG]
    slab, slab_pose, placement = worktop_pose(scene)
    if args.candidate:
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, loaded):
            loaded.collections = [RAG]
        root.instance_collection = loaded.collections[0]
    elif Path(bpy.path.abspath(root.instance_collection.library.filepath)).resolve() != LIBRARY / RAG / f"{RAG}.blend":
        raise ValueError("家政清洁布未使用正式资产库")
    if args.candidate or args.fit_output:
        root.matrix_world = placement
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    parts = local_cloth(root.instance_collection.all_objects, depsgraph)
    room_contact(root, slab, slab_pose, parts, depsgraph)
    cleaning_view(scene, root.matrix_world.translation)
    if args.fit_output:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(args.fit_output.resolve()), relative_remap=True, compress=True)
    if args.render:
        sys.argv = ["blender", "--", CLEANING_VIEW, "--output", str(args.render.resolve()), "--device", "CUDA",
                    "--focus-zone", "3.85", "2.4", "5.95", "4.25", "--width", "1480", "--samples", "44"]
        render()


if __name__ == "__main__":
    main()
