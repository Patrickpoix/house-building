"""检查弯木层架的暗托、贴墙和原工作灯接口，仅在内存试装。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_kitchen_modules import FLOATING_SHELF, SHELF
from build_s003_task_light_and_notes import LIGHT
from check_s001_door_sweep import geometry, tree
from render_s003_review import main as render


def check_mounts(objects, pose, graph):
    board = objects["悬浮层架_弯木浅沿"]
    body = tree(geometry(board.evaluated_get(graph)), pose @ board.matrix_world)
    rods = [obj for obj in objects if obj.name.startswith("悬浮层架_暗托芯杆")]
    if len(rods) != 2:
        raise ValueError("需要两根暗托")
    north = Vector((0, 1, 0))
    for part in rods:
        rod = tree(geometry(part.evaluated_get(graph)), pose @ part.matrix_world)
        if body.overlap(rod):
            raise ValueError("芯杆穿过盲孔壁")
        axis = pose @ part.matrix_world.translation
        tip = rod.ray_cast(axis - .100 * north, north, .030)[0]
        end = body.ray_cast(axis, -north, .100)[0]
        if tip is None or end is None or not .0019 < (tip - end).y < .0021:
            raise ValueError("暗托盲孔深度不符")
    print("两根芯杆与孔壁无相交，端部预留 2 mm", flush=True)
    return body


def check(scene):
    shelf = scene.objects[SHELF]
    collection = shelf.instance_collection
    pose = shelf.matrix_world @ Matrix.Translation(-collection.instance_offset)
    graph = bpy.context.evaluated_depsgraph_get()
    body = check_mounts(collection.all_objects, pose, graph)
    walls = [tree(geometry(obj.evaluated_get(graph)), obj.matrix_world)
             for obj in scene.objects if obj.name.startswith("wall_north") and obj.type == "MESH"]
    gap = []
    for part in collection.all_objects:
        if part.name.startswith("悬浮层架_贴墙暗座"):
            x = part.matrix_world.translation.x
            for dx in (-.025, .025):
                point = pose @ Vector((x + dx, 0, .018))
                north = Vector((0, 1, 0))
                hits = [wall.ray_cast(point - .008 * north, north, .012)[0] for wall in walls]
                distances = [(hit - point).length for hit in hits if hit is not None]
                if not distances:
                    raise ValueError("挂座背面缺少墙体")
                gap.append(min(distances))
    light = scene.objects[LIGHT]
    base = light.matrix_world @ Matrix.Translation(-light.instance_collection.instance_offset)
    for clip in light.instance_collection.all_objects:
        if not clip.name.startswith("层板灯_层板夹片"):
            continue
        point = base @ clip.matrix_world @ Vector((0, 0, max(p[2] for p in clip.bound_box)))
        up = Vector((0, 0, 1))
        hit = body.ray_cast(point - up * .004, up, .008)[0]
        if hit is None:
            raise ValueError("灯夹超出板底")
        gap.append((hit - point).length)
    print("贴墙和灯夹偏差 mm", [round(g * 1000, 4) for g in gap], flush=True)
    if len(gap) != 6 or max(gap) > .0001:
        raise ValueError("暗座或灯夹不贴合")


def main():
    parser = argparse.ArgumentParser()
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--trial", type=Path)
    source.add_argument("--glb", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        bpy.context.view_layer.update()
        check_mounts(bpy.context.scene.objects, Matrix.Identity(4), bpy.context.evaluated_depsgraph_get())
        return
    scene = bpy.context.scene
    if args.trial:
        with bpy.data.libraries.load(str(args.trial.resolve()), link=True) as (_, target):
            target.collections = [FLOATING_SHELF]
        scene.objects[SHELF].instance_collection = target.collections[0]
        bpy.context.view_layer.update()
        check(scene)
    if args.render:
        sys.argv = ["blender", "--", "kitchen-shelf-task-light", "kitchen-in-use",
                    "--output", str(args.render), "--focus-zone", "6.65", "6.45", "10.2", "10.2",
                    "--texture-limit", "1024", "--device", "CUDA", "--width", "1440", "--samples", "44"]
        render()


if __name__ == "__main__":
    main()
