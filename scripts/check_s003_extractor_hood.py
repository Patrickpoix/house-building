"""核对烟罩的装配、工作灯以及两只滤盒的拆卸净空。"""

import argparse
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooking_station import HOOD, HOOD_FILTERS, HOOD_INSTALLATION_Z, hood_filter_latch
from build_s003_cooktop import scene_camera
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
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, target):
            target.collections = [HOOD]
        root.instance_collection = target.collections[0]
        bpy.context.view_layer.update()
    elif Path(bpy.path.abspath(root.instance_collection.library.filepath)).resolve() != LIBRARY / HOOD / f"{HOOD}.blend":
        raise ValueError("烟罩链接未解析到正式资产库")
    placement = root.matrix_world @ Matrix.Translation(-root.instance_collection.instance_offset)
    axes = check_filters(root.instance_collection.all_objects, placement, scene)
    check_installation(scene, root, placement)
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
