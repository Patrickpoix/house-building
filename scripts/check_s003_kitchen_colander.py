"""复验细孔滤篮回导、吊柜承托及取放。"""

import argparse
from math import cos, hypot, radians, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_baking_and_serving import PIN, TAPERED_PIN
from build_s003_measuring_and_fastening import JUG
from build_s003_kitchen_modules import (
    COLANDER, COLANDER_FLOOR, FINE_COLANDER, PUNCH_COLUMNS, PUNCH_ROWS, colander_profile,
)
from build_s003_kitchen_wall_cabinet import ASSET, prep_storage
from check_s001_door_sweep import geometry, tree
from check_s003_kitchen_wall_cabinet import PIVOT, check as check_cabinet
from render_s003_review import main as render


def parts(collection, depsgraph):
    return [(obj.name, geometry(obj.evaluated_get(depsgraph)), obj.matrix_world.copy())
            for obj in collection if obj.type == "MESH"]


def named_parts(meshes, prefix):
    return [item for item in meshes if item[0].startswith(prefix)]


def check_bowl():
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    meshes = parts(bpy.context.scene.objects, depsgraph)
    (_, data, pose), = named_parts(meshes, "细孔滤篮_连续拉深盆壁")
    bowl = tree(data, pose)
    handles = named_parts(meshes, "细孔滤篮_圆边钢带握耳")
    feet = named_parts(meshes, "细孔滤篮_开敞三点弧脚")
    rim = named_parts(meshes, "细孔滤篮_连续抛光卷缘")
    if (len(handles), len(feet), len(rim)) != (2, 3, 1):
        raise ValueError("滤篮回导缺少握耳、弧脚或卷缘")
    fittings = [(name, tree(mesh, matrix)) for name, mesh, matrix in (*handles, *feet, *rim)]
    for name, shape in fittings:
        if not bowl.overlap(shape):
            raise ValueError(f"{name} 与盆壁脱开")
    # 检查靠近孔缘的净截面，避免焊脚只遮住半孔时中心线仍通过。
    def aperture(label, point, normal, tangent, radius):
        across = normal.cross(tangent)
        for i in range(13):
            angle = tau * i / 12
            sample = point.copy()
            if i:
                sample += .9 * radius * (cos(angle) * tangent + sin(angle) * across)
            for name, shape in [("盆壁", bowl), *fittings]:
                if shape.ray_cast(sample - .003 * normal, normal, .007)[0] is not None:
                    raise ValueError(f"{name} 遮住{label}，采样 {i}")

    radial, vertical, start, rise = colander_profile()
    for row in range(PUNCH_ROWS):
        t = start + (row + .5) * rise
        for column in range(PUNCH_COLUMNS):
            theta = tau * (column + .5 + (row + .5) / 2) / PUNCH_COLUMNS
            point = Vector((radial * sin(t) * cos(theta), radial * sin(t) * sin(theta),
                            COLANDER_FLOOR + vertical * (1 - cos(t))))
            normal = Vector((vertical * sin(t) * cos(theta), vertical * sin(t) * sin(theta),
                             -radial * cos(t))).normalized()
            width = radial * sin(t) * tau / PUNCH_COLUMNS
            height = hypot(radial * cos(t), vertical * sin(t)) * rise
            aperture(f"第 {row + 1} 圈第 {column + 1} 孔", point, normal,
                     Vector((-sin(theta), cos(theta), 0)), min(.0032, .32 * width, .32 * height))
    aperture("中心孔", Vector((0, 0, COLANDER_FLOOR)), Vector((0, 0, -1)), Vector((1, 0, 0)), .0022)
    print(f"{PUNCH_ROWS * PUNCH_COLUMNS} 个侧孔及盆底中心孔贯通，卷缘、两耳和三只弧脚均接合", flush=True)


def check_storage(scene, container, basket):
    collection = container.instance_collection
    placement = container.matrix_world @ Matrix.Translation(-collection.instance_offset)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    check_cabinet(collection.all_objects, placement, scene)
    cabinet_meshes = parts(collection.all_objects, depsgraph)
    base = min(named_parts(cabinet_meshes, "厨用吊柜_柜顶与封底"), key=lambda part: part[2].translation.z)
    base_tree = tree(base[1], placement @ base[2])
    asset_pose = basket.matrix_world @ Matrix.Translation(-basket.instance_collection.instance_offset)
    basket_meshes = parts(basket.instance_collection.all_objects, depsgraph)
    floor_points = []
    for _, mesh, pose in named_parts(basket_meshes, "细孔滤篮_开敞三点弧脚"):
        points = [asset_pose @ pose @ point for point in mesh[0]]
        low = min(point.z for point in points)
        floor_points.extend(point for point in points if point.z <= low + .00001)
    down = Vector((0, 0, -1))
    vertical = .01 * down
    contacts = [base_tree.ray_cast(point - vertical, down, .02)[3] for point in floor_points]
    if not contacts or any(value is None or abs(value - .01) > .0001 for value in contacts):
        raise ValueError("滤篮三只弧脚与柜底贴合不良")
    print(f"柜底 {len(contacts)} 个贴合采样，最大误差 {1000 * max(abs(value - .01) for value in contacts):.3f} mm",
          flush=True)

    collection.all_objects[PIVOT].rotation_euler.z = radians(-92)
    bpy.context.view_layer.update()
    cabinet_meshes = parts(collection.all_objects, bpy.context.evaluated_depsgraph_get())
    fixed = [(name, tree(mesh, placement @ pose)) for name, mesh, pose in cabinet_meshes]
    out = placement.to_3x3() @ Vector((0, -1, 0))
    clearance = Vector((0, 0, .006))
    for step in range(73):
        slide = .005 * step * out + clearance
        for name, mesh, pose in basket_meshes:
            moving = tree(mesh, Matrix.Translation(slide) @ asset_pose @ pose)
            for obstacle, stationary in fixed:
                if moving.overlap(stationary):
                    raise ValueError(f"滤篮取放 {5 * step} mm 时，{name} 与 {obstacle} 相交")
    print("门开 92°，抬升 6 mm 后抽离 360 mm，按 5 mm 采样无柜件相交", flush=True)


def check_pin(scene):
    cabinet = scene.objects[ASSET]
    depsgraph = bpy.context.evaluated_depsgraph_get()

    def placed(item):
        collection = item.instance_collection
        transform = item.matrix_world @ Matrix.Translation(-collection.instance_offset)
        for name, mesh, pose in parts(collection.all_objects, depsgraph):
            yield name, mesh, transform @ pose

    (_, mesh, pose), = placed(scene.objects[PIN])
    obstacles = [(name, tree(data, matrix)) for item in (cabinet, scene.objects[JUG])
                 for name, data, matrix in placed(item)]
    boards = [obj for name, obj in obstacles if name.startswith("厨用吊柜_独立白橡可调层板")]
    down = Vector((0, 0, -1))
    roller = tree(mesh, pose)
    for i in range(-5, 6):
        point = scene.objects[PIN].matrix_world @ Vector((i * .025, 0, .003))
        underside = roller.ray_cast(point - .006 * Vector((0, 0, 1)), -down, .004)[0]
        if underside is None or not any((hit := board.ray_cast(point, down, .004))[0] is not None
                                        and (hit[0] - underside).length < .00005 for board in boards):
            raise ValueError("滚压面未贴合层板")
    out = cabinet.matrix_world.to_3x3() @ Vector((0, -1, 0))
    for step in range(61):
        moving = tree(mesh, Matrix.Translation(.005 * step * out + Vector((0, 0, .006))) @ pose)
        for name, obstacle in obstacles:
            if moving.overlap(obstacle):
                raise ValueError(f"擀面杖移出 {5 * step} mm 时碰到 {name}")
    print("擀面杖 250 mm 滚压面下方 11 点有层板，抬起 6 mm 后抽出 300 mm 无柜件或量杯相交")


def main():
    parser = argparse.ArgumentParser()
    files = parser.add_mutually_exclusive_group(required=True)
    files.add_argument("--glb", type=Path)
    files.add_argument("--trial", type=Path)
    parser.add_argument("--pin", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        check_bowl()
        return
    scene = bpy.context.scene
    basket = scene.objects[COLANDER]
    with bpy.data.libraries.load(str(args.trial.resolve()), link=True) as (_, target):
        target.collections = [FINE_COLANDER]
    basket.instance_collection = target.collections[0]
    if args.pin:
        with bpy.data.libraries.load(str(args.pin.resolve()), link=True) as (_, target):
            target.collections = [TAPERED_PIN]
        scene.objects[PIN].instance_collection = target.collections[0]
    bpy.context.view_layer.update()
    prep_storage(scene)
    check_storage(scene, scene.objects[ASSET], basket)
    if args.pin:
        check_pin(scene)
    if args.render:
        scene_camera(scene, "kitchen-prep-storage-open", (8.46, 8.18, 1.83), (9.58, 8.69, 1.95), 31)
        params = ["--output", str(args.render), "--focus-zone", "6.65", "6.45", "10.2", "10.2",
                  "--texture-limit", "1024", "--device", "CUDA", "--width", "1440", "--samples", "44"]
        sys.argv = ["blender", "--", "kitchen-prep-storage-open", *params]
        render()
        scene.objects[ASSET].instance_collection.all_objects[PIVOT].rotation_euler.z = 0
        bpy.context.view_layer.update()
        sys.argv = ["blender", "--", "kitchen-in-use", *params]
        render()


if __name__ == "__main__":
    main()
