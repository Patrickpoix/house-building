"""核对烟罩的装配、工作灯以及两只滤盒的拆卸净空。"""

import argparse
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooking_station import HOOD, HOOD_FILTERS, HOOD_INSTALLATION_Z, HOOD_TOP_Z, SLIM_HOOD, hood_filter_latch
from build_s003_cooktop import scene_camera
from build_s003_kitchen_wall_cabinet import ASSET as WALL_CABINET
from build_s003_living import LIBRARY
from check_s001_door_sweep import geometry, nearby_obstacles, tree
from render_s003_review import main as render


def filter_poses():
    identity = Matrix.Identity(4)
    unlatched = Matrix.Rotation(radians(90), 4, "Z")
    for angle in range(0, 91, 5):
        yield f"旋扣 {angle}°", identity, Matrix.Rotation(radians(angle), 4, "Z")
    for angle in range(1, 13):
        yield f"滤盒下翻 {angle}°", Matrix.Rotation(radians(angle), 4, "X"), unlatched
    tilt = Matrix.Rotation(radians(12), 4, "X")
    for step in range(1, 21):
        yield f"退出后插片 {step} mm", Matrix.Translation((0, -step / 1000, 0)) @ tilt, unlatched
    for step in range(1, 21):
        drop = Matrix.Translation((0, -.020, -.003 * step))
        yield f"滤盒取下 {3 * step} mm", drop @ tilt, unlatched


def check_filters(objects, placement, scene=None):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    axes = [objects[name] for name in HOOD_FILTERS]
    latches = {axis: objects[hood_filter_latch(axis.name)] for axis in axes}
    moving = {axis: [] for axis in axes}
    fixed = []
    for obj in objects:
        if obj.type != "MESH":
            continue
        parent = obj.parent
        assembly = parent.parent if parent in latches.values() else parent
        raw = geometry(obj.evaluated_get(depsgraph))
        world = placement @ obj.matrix_world
        if assembly in moving:
            moving[assembly].append((obj.name, raw, world, parent != assembly))
        else:
            fixed.append((obj.name, tree(raw, world)))
    if scene:
        groups = {axis.name: (axis, placement @ axis.matrix_world, [part[:3] for part in parts])
                  for axis, parts in moving.items()}
        obstacles, _ = nearby_obstacles(scene, depsgraph, groups, {HOOD})
        fixed.extend(obstacles)
    parked = {axis: [(name, tree(raw, world)) for name, raw, world, _ in parts]
              for axis, parts in moving.items()}
    for axis, parts in moving.items():
        pivot = placement @ axis.matrix_world
        latch = placement @ latches[axis].matrix_world
        inverse, latch_inverse = pivot.inverted(), latch.inverted()
        obstacles = [*fixed, *(part for other, meshes in parked.items() if other != axis for part in meshes)]
        collisions = {}
        for label, motion, twist in filter_poses():
            delta = pivot @ motion @ inverse
            latch_delta = delta @ latch @ twist @ latch_inverse
            for name, raw, world, on_latch in parts:
                mesh = tree(raw, (latch_delta if on_latch else delta) @ world)
                for obstacle, stationary in obstacles:
                    if mesh.overlap(stationary):
                        collisions.setdefault((name, obstacle), []).append(label)
        for (part, obstacle), labels in collisions.items():
            print(f"{axis.name}：{part} 与 {obstacle} 相交于 {labels}", flush=True)
        if collisions:
            raise ValueError(f"{axis.name} 检出 {len(collisions)} 对相交网格")
        print(f"{axis.name}：{len(parts)} 个活动网格，旋扣释放、下翻、退片、取下均通过", flush=True)
    return axes


def check_installation(scene, root, placement):
    lens = root.instance_collection.all_objects["烟罩_独立乳白导光条"]
    light = scene.objects["餐厨_烟罩工作照明"]
    lens_world = placement @ lens.matrix_world.translation
    offset = light.matrix_world.translation - lens_world
    if offset.xy.length > .001 or not -.020 < offset.z < 0:
        raise ValueError(f"工作照明没有对齐导光条：{tuple(offset)}")
    if abs(placement.translation.z - HOOD_INSTALLATION_Z) > .001:
        raise ValueError("烟罩装配原点标高偏离设定")
    print(f"烟罩导光条标高 {lens_world.z:.4f} m，工作光在其下方 {-offset.z * 1000:.1f} mm",
          flush=True)


def check_slim_mount(scene, root, placement):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    parts = root.instance_collection.all_objects
    plate = parts["薄沿烟罩_靠墙安装背板"]
    fit = placement @ plate.matrix_world
    back = max(point[1] for point in plate.bound_box)
    walls = [tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world)
             for obj in scene.objects if obj.type == "MESH" and obj.name.startswith("wall_east")]
    gaps = []
    for x in (-.16, 0, .16):
        point = fit @ Vector((x, back, 0))
        origin = point - Vector((.008, 0, 0))
        hits = [wall.ray_cast(origin, Vector((1, 0, 0)), .016)[0] for wall in walls]
        distances = [hit.x - point.x for hit in hits if hit is not None]
        if not distances:
            raise ValueError("烟罩背板探线未抵达东墙")
        gaps.append(min(distances))
    if max(map(abs, gaps)) > .0005:
        raise ValueError(f"烟罩背板未贴墙：{gaps}")
    upper = parts["薄沿烟罩_上段伸缩烟道罩"]
    top = max((placement @ upper.matrix_world @ Vector(point)).z for point in upper.bound_box)
    if abs(top - HOOD_TOP_Z) > .0005:
        raise ValueError(f"上段烟道罩未达到原穿顶标高：{top:.4f} m")
    hood_meshes = [(obj.name, tree(geometry(obj.evaluated_get(depsgraph)), placement @ obj.matrix_world))
                   for obj in parts if obj.type == "MESH"]
    cabinet = scene.objects[WALL_CABINET]
    for item in depsgraph.object_instances:
        if not item.is_instance or not item.parent or item.parent.original != cabinet or item.object.type != "MESH":
            continue
        mesh = tree(geometry(item.object), item.matrix_world)
        for name, hood_mesh in hood_meshes:
            if hood_mesh.overlap(mesh):
                raise ValueError(f"{name} 与邻柜 {item.object.name} 相交")
    print(f"安装背板三点最大贴墙误差 {max(map(abs, gaps)) * 1000:.3f} mm，"
          f"烟道顶标高 {top:.4f} m，邻柜无相交", flush=True)


def main():
    parser = argparse.ArgumentParser()
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--candidate", type=Path, help="以链接候选在根工程复验")
    source.add_argument("--glb", type=Path, help="从独立 GLB 回导后复验")
    parser.add_argument("--render", type=Path, help="渲染住宅安装及滤盒拆下后的吸气腔")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        check_filters(bpy.context.scene.objects, Matrix.Identity(4))
        return
    scene = bpy.context.scene
    root = scene.objects[HOOD]
    if args.candidate:
        asset = args.candidate.stem
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, target):
            target.collections = [asset]
        root.instance_collection = target.collections[0]
        bpy.context.view_layer.update()
    else:
        asset = Path(root.instance_collection.library.filepath).stem
        actual = Path(bpy.path.abspath(root.instance_collection.library.filepath)).resolve()
        if asset not in {HOOD, SLIM_HOOD} or actual != LIBRARY / asset / f"{asset}.blend":
            raise ValueError("烟罩链接未解析到正式资产库")
    placement = root.matrix_world @ Matrix.Translation(-root.instance_collection.instance_offset)
    axes = check_filters(root.instance_collection.all_objects, placement, scene)
    check_installation(scene, root, placement)
    if asset == SLIM_HOOD:
        check_slim_mount(scene, root, placement)
    if not args.render:
        return
    params = ["--output", str(args.render.resolve()), "--device", "CUDA", "--focus-zone",
              "6.7", "6.65", "10", "9.85", "--width", "1440", "--samples", "44"]
    scene_camera(scene, "kitchen-extractor-underside", (8.38, 7.76, 1.32), (9.46, 8.01, 1.73), 30)
    sys.argv = ["blender", "--", "kitchen-cooking-station", *params]
    render()
    for part in axes[0].children_recursive:
        part.hide_render = True
    bpy.context.view_layer.update()
    sys.argv = ["blender", "--", "kitchen-extractor-underside", *params]
    render()


if __name__ == "__main__":
    main()
