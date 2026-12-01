"""复验两门冰箱的回导、实际落地及安装后的打开行程。"""

import argparse
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_floor_study import OPEN_AREA_FLOOR, floor_contact_height
from build_s003_kitchen_utensil_rail import collection_space
from build_s003_magnetic_memo_clip import ASSET as MEMO
from build_s003_refrigerator import DOOR, FRIDGE, FRONT_Y
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_counter_stool import room_parts
from render_s003_review import main as render


def door_parts(objects, depsgraph, space):
    doors = {}
    for number in (1, 2):
        hinge, = [obj for obj in objects if obj.name.startswith(f"冰箱_{number}号门左铰轴")]
        pivot = space @ hinge.matrix_world
        moving = [(obj.name, geometry(obj.evaluated_get(depsgraph)), space @ obj.matrix_world)
                  for obj in hinge.children if obj.type == "MESH"]
        if len(moving) < 7 or sum(name.startswith(DOOR) for name, _, _ in moving) != 1:
            raise ValueError(f"{number} 号铰轴下缺少门板、握槽或门封部件")
        doors[number] = hinge, pivot, moving
    return doors


def rotation(pivot, angle):
    return pivot @ Matrix.Rotation(radians(-angle), 4, "Z") @ pivot.inverted()


def panel_hit(parts, point, forward):
    _, mesh, pose = next(part for part in parts if part[0].startswith(DOOR))
    return tree(mesh, pose, epsilon=0.).ray_cast(point - .020*forward, forward, .040)[0]


def check_glb(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    objects = bpy.context.scene.objects
    depsgraph = bpy.context.evaluated_depsgraph_get()
    doors = door_parts(objects, depsgraph, Matrix.Identity(4))
    front = Vector((0., 1., 0.))
    for number, (_, _, parts) in doors.items():
        z, recessed = (.35, .604) if number == 1 else (1.40, .635)
        face = panel_hit(parts, Vector((0., FRONT_Y, z)), front)
        grip = panel_hit(parts, Vector((0., FRONT_Y, recessed)), front)
        if face is None or abs(face.y - FRONT_Y) > .00012 or (grip is not None and grip.y - face.y < .018):
            raise ValueError(f"{number} 号门面或凹握开口异常")
    for name, count in (("冰箱_落地调平脚", 4), ("冰箱_冷藏室一体成型内胆", 1),
                        ("冰箱_冷冻室一体成型内胆", 1), ("冰箱_钢化玻璃食物层板", 3),
                        ("冰箱_门内透明瓶罐盒", 3)):
        if sum(obj.name.startswith(name) for obj in objects) != count:
            raise ValueError(f"回导分件缺少 {name}")
    print("GLB 保留双门轴、门面与凹握、两件成型内胆、三块层板、三只门盒和四只脚。", flush=True)


def check_room(fridge, clip):
    scene = bpy.context.scene
    depsgraph = bpy.context.evaluated_depsgraph_get()
    space = collection_space(fridge)
    doors = door_parts(fridge.instance_collection.all_objects, depsgraph, space)
    fridge_meshes = room_parts(fridge, depsgraph)
    floor = scene.objects[OPEN_AREA_FLOOR].evaluated_get(depsgraph)
    feet = [min((pose @ v for v in mesh[0]), key=lambda p: p.z)
            for name, mesh, pose in fridge_meshes if name.startswith("冰箱_落地调平脚")]
    gaps = [point.z - floor_contact_height(floor, point) for point in feet]
    if len(gaps) != 4 or max(map(abs, gaps)) > .00025:
        raise ValueError(f"冰箱四脚未与正式地板贴合：{gaps}")
    normal = (space.to_3x3() @ Vector((0., 1., 0.))).normalized()
    clip_origin = clip.matrix_world.translation
    contact = panel_hit(doors[2][2], clip_origin, normal)
    if contact is None or (contact - clip_origin).length > .00025:
        raise ValueError("票据夹安装原点与冷藏门烤漆面未贴合")

    door_names = {part[0] for _, _, parts in doors.values() for part in parts}
    cabinet = [(name, tree(mesh, pose, epsilon=0.)) for name, mesh, pose in fridge_meshes
               if name not in door_names]
    neighbors = []
    for name in ("A183", "A182", "A221", "A192", "reading-chair"):
        for asset in linked_asset_roots(name, None):
            neighbors.extend((f"{asset.name}/{label}", tree(mesh, pose, epsilon=0.))
                             for label, mesh, pose in room_parts(asset, depsgraph))
    for obj in scene.objects:
        if obj.type == "MESH" and obj.name.startswith("wall_"):
            neighbors.append((obj.name, tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world, epsilon=0.)))

    memo_parts = room_parts(clip, depsgraph)
    collisions = {}
    for number, (_, pivot, parts) in doors.items():
        other = ([(name, tree(mesh, pose, epsilon=0.)) for name, mesh, pose in doors[3-number][2]]
                 + cabinet + neighbors)
        if number == 2:
            moving = parts + memo_parts
        else:
            moving = parts
            other.extend((name, tree(mesh, pose, epsilon=0.)) for name, mesh, pose in memo_parts)
        for angle in range(91):
            transform = rotation(pivot, angle)
            for name, mesh, pose in moving:
                surface = tree(mesh, transform @ pose, epsilon=0.)
                for obstacle, shape in other:
                    # 弹性磁封在闭合位置由内胆口压紧。
                    if (angle <= 2 and name.startswith("冰箱_磁封")
                            and obstacle.startswith(("冰箱_折边保温侧板", "冰箱_隔温横板",
                                                     "冰箱_冷藏室一体成型内胆", "冰箱_冷冻室一体成型内胆"))):
                        continue
                    if surface.overlap(shape):
                        collisions.setdefault((number, name, obstacle), []).append(angle)
    if collisions:
        details = "\n".join(f"{door} 号门 {angles[0]}–{angles[-1]}°：{part} 与 {obstacle}"
                            for (door, part, obstacle), angles in collisions.items())
        raise ValueError(f"冰箱门行程干涉\n{details}")
    print(f"四脚最大误差 {max(map(abs, gaps))*1000:.3f} mm，磁夹面贴合；两门分别在 0–90° 每 1° 无干涉。",
          flush=True)


def open_view(fridge, clip, scene):
    source = bpy.path.abspath(fridge.instance_collection.library.filepath)
    with bpy.data.libraries.load(source, link=False) as (_, loaded):
        loaded.collections = [FRIDGE]
    fridge.instance_collection = loaded.collections[0]
    bpy.context.view_layer.update()
    space = collection_space(fridge)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    hinge, pivot, _ = door_parts(fridge.instance_collection.all_objects, depsgraph, space)[2]
    hinge.rotation_euler.z = radians(-82)
    clip.matrix_world = rotation(pivot, 82) @ clip.matrix_world

    light_data = bpy.data.lights.new("冷藏内顶灯通电", "AREA")
    light_data.energy = 2.2
    light_data.use_temperature = True
    light_data.temperature = 4000
    light_data.shape, light_data.size, light_data.size_y = "RECTANGLE", .235, .052
    light = bpy.data.objects.new(light_data.name, light_data)
    scene.collection.objects.link(light)
    light.matrix_world = space @ Matrix.Translation(Vector((0., .089, 1.708)))
    view = "kitchen-refrigerator-open"
    scene_camera(scene, view, space @ Vector((1.48, -1.66, 1.52)),
                 space @ Vector((-.22, -.22, 1.05)), 32)
    return view


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--glb", type=Path)
    modes.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        check_glb(args.glb)
        return
    fridge, = linked_asset_roots(FRIDGE, args.candidate)
    clip, = linked_asset_roots(MEMO, None)
    check_room(fridge, clip)
    if args.render:
        view = open_view(fridge, clip, bpy.context.scene) if args.open else "kitchen-refrigerator"
        sys.argv = ["blender", "--", view, "--output", str(args.render.resolve()), "--prefix", "",
                    "--device", "CUDA", "--focus-zone", ".20", "7.10", "7.2", "9.85",
                    "--texture-limit", "1024", "--width", "1500", "--samples", "48"]
        render()


if __name__ == "__main__":
    main()
