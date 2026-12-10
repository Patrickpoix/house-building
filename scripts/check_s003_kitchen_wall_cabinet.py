"""复验暖灰吊柜的内扣把手和原位门扇净空。"""

import argparse
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_kitchen_wall_cabinet import ASSET, DEPTH, HEIGHT, PROFILE_CABINET, RECESSED_X, WIDTH
from build_s003_living import LIBRARY
from check_s001_door_sweep import geometry, nearby_obstacles, tree
from render_s003_review import main as render


DOOR = "暖灰吊柜_白橡芯哑光独立门板"
PULL = "暖灰吊柜_内扣暖锡下沿"
PIVOT = "厨用吊柜_柜门垂直转轴"


def check(objects, placement, scene=None):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    door, pull = objects[DOOR], objects[PULL]
    raw = {obj: geometry(obj.evaluated_get(depsgraph)) for obj in (door, pull)}
    local_pull = tree(raw[pull], pull.matrix_world)
    local_door = tree(raw[door], door.matrix_world)
    if not local_pull.overlap(local_door):
        raise ValueError("暖锡拉手没有接入门板")
    grip = []
    for x in (-WIDTH * .35, 0, WIDTH * .35):
        start = Vector((x, -DEPTH, .012))
        _, _, _, depth = local_pull.ray_cast(start, Vector((0, -1, 0)), .05)
        if depth is None or depth < .014:
            raise ValueError(f"把手下沿无法伸入手指：{x:.3f}, {depth}")
        grip.append(depth)
    skins = []
    forward = Vector((0, 1, 0))
    for z in (.112, HEIGHT - .112):
        face, _, _, _ = local_door.ray_cast(Vector((RECESSED_X, -DEPTH - .040, z)), forward, .060)
        if face is None:
            raise ValueError("暗铰盲槽穿透饰面")
        pocket, _, _, _ = local_door.ray_cast(face + forward * .0001, forward, .010)
        if pocket is None or pocket.y - face.y < .0025:
            raise ValueError("暗铰盲槽前方覆材不足")
        skins.append(pocket.y - face.y)

    pivot = placement @ objects[PIVOT].matrix_world
    inverse = pivot.inverted()
    moving = [(obj.name, raw[obj], placement @ obj.matrix_world) for obj in (door, pull)]
    fixed = [(obj.name, tree(geometry(obj.evaluated_get(depsgraph)), placement @ obj.matrix_world))
             for obj in objects if obj.type == "MESH"
             and obj.name.startswith(("厨用吊柜_通高承重侧板", "厨用吊柜_柜顶与封底",
                                      "厨用吊柜_独立白橡可调层板", "暖灰吊柜_暗铰偏置固定臂",
                                      "暖灰吊柜_暗铰固定座", "暖灰吊柜_暗铰贯通轴"))]
    if scene:
        nearby, _ = nearby_obstacles(scene, depsgraph, {PIVOT: (objects[PIVOT], pivot, moving)}, {ASSET})
        fixed.extend(nearby)
        wall = scene.objects["wall_east.003"]
        wall_x = min((wall.matrix_world @ Vector(p)).x for p in wall.bound_box)
        mounts = [obj for obj in objects if obj.name.startswith(("厨用吊柜_墙装挂轨背板", "厨用吊柜_底部贴墙调平块"))]
        gaps = [wall_x - max((placement @ obj.matrix_world @ Vector(p)).x for p in obj.bound_box)
                for obj in mounts]
        if len(gaps) != 3 or max(map(abs, gaps)) > .0005:
            raise ValueError(f"挂轨与底部调平块没有同时贴墙：{gaps}")
        print(f"挂轨及调平块最大贴墙误差 {max(map(abs, gaps)) * 1000:.3f} mm", flush=True)
    for angle in range(106):
        delta = pivot @ Matrix.Rotation(radians(-angle), 4, "Z") @ inverse
        for name, mesh, world in moving:
            posed = delta @ world
            if scene and max((posed @ point).x for point in mesh[0]) > wall_x + .0001:
                raise ValueError(f"{name} 在 {angle}° 进入东墙")
            bvh = tree(mesh, posed)
            for obstacle, stationary in fixed:
                if bvh.overlap(stationary):
                    raise ValueError(f"{name} 在 {angle}° 和 {obstacle} 相交")
    print(f"三处内扣净深至少 {min(grip) * 1000:.2f} mm，盲槽前覆材至少 {min(skins) * 1000:.2f} mm，"
          "门扇 0–105° 每度无相交", flush=True)


def main():
    parser = argparse.ArgumentParser()
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument("--glb", type=Path)
    sources.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        check(bpy.context.scene.objects, Matrix.Identity(4))
        return
    scene = bpy.context.scene
    root = scene.objects[ASSET]
    if args.candidate:
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, target):
            target.collections = [PROFILE_CABINET]
        root.instance_collection = target.collections[0]
        bpy.context.view_layer.update()
    collection = root.instance_collection
    if not args.candidate:
        source = Path(bpy.path.abspath(collection.library.filepath)).resolve()
        if source != LIBRARY / PROFILE_CABINET / f"{PROFILE_CABINET}.blend":
            raise ValueError("住宅吊柜并未链接正式暖灰款")
    check(collection.all_objects, root.matrix_world @ Matrix.Translation(-collection.instance_offset), scene)
    if args.render:
        sys.argv = ["blender", "--", "kitchen-wall-cabinet", "kitchen-in-use", "--output", str(args.render),
                    "--focus-zone", "6.65", "6.45", "10.2", "10.2", "--texture-limit", "1024",
                    "--device", "CUDA", "--width", "1440", "--samples", "44"]
        render()


if __name__ == "__main__":
    main()
