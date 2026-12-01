"""从 GLB 及住宅链接检查钥匙穿圈和层板承托。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_entry_details import shelf_top
from build_s003_entry_keyring import EYE_RADIUS, GRIP, KEY_AXIS, KEY_BODY, KEYS, SPLIT_RING
from build_s003_kitchen_utensil_rail import collection_space
from build_s003_storage import COAT
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_entry_cabinet import SHELF_ITEMS
from render_s003_review import main as render


DOWN = Vector((0, 0, -1))
CONTACT_TOLERANCE = .00015


def inspect_ring(objects):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    parts = {name: objects[name] for name in (SPLIT_RING, f"{KEY_BODY}_1", f"{KEY_BODY}_2", GRIP)}
    meshes = {name: geometry(obj.evaluated_get(depsgraph)) for name, obj in parts.items()}
    surfaces = {name: tree(meshes[name], obj.matrix_world) for name, obj in parts.items()}
    coil = surfaces[SPLIT_RING]
    keys = ((f"{KEY_BODY}_1",), (f"{KEY_BODY}_2", GRIP))
    section_samples = []
    for index, names in enumerate(keys, 1):
        axis = objects[f"{KEY_AXIS}_{index}"]
        if any(parts[name].parent != axis for name in names):
            raise ValueError(f"第 {index} 枚钥匙缺少可独立编辑的轴")
        if any(coil.overlap(surfaces[name]) for name in names):
            raise ValueError(f"钢圈穿入第 {index} 枚钥匙实体")
        pose = parts[names[0]].matrix_world
        normal = (pose.to_3x3() @ -DOWN).normalized()
        # 握眼中截面上检查钢圈的实体跨度，网格相交测试同时排除穿入眼缘的情况。
        radius_steps = 9
        step = EYE_RADIUS / radius_steps
        hits = 0
        for u in range(1 - radius_steps, radius_steps):
            for v in range(1 - radius_steps, radius_steps):
                if u * u + v * v >= radius_steps ** 2:
                    continue
                point = pose @ Vector((u * step, v * step, 0))
                above, normal_above, *_ = coil.ray_cast(point, normal, .006)
                below, normal_below, *_ = coil.ray_cast(point, -normal, .006)
                if above is not None and below is not None and normal_above.dot(normal) > 0 and normal_below.dot(normal) < 0:
                    hits += 1
        if hits < 6:
            raise ValueError(f"第 {index} 枚钥匙的贯通握眼未套入钢圈")
        section_samples.append(hits)
    if any(surfaces[keys[0][0]].overlap(surfaces[name]) for name in keys[1]):
        raise ValueError("两枚钥匙实体相交")
    print(f"两个握眼中截面的过圈采样点：{section_samples}。钢圈与握眼、两枚钥匙彼此无相交。", flush=True)
    return parts, meshes, ((SPLIT_RING,), *keys)


def inspect_seat(cabinet, root, parts, meshes, groups):
    space = collection_space(root)
    points = {name: [space @ obj.matrix_world @ point for point in meshes[name][0]]
              for name, obj in parts.items()}
    flat = [point for vertices in points.values() for point in vertices]
    lower = Vector(tuple(min(point[axis] for point in flat) for axis in range(3)))
    upper = Vector(tuple(max(point[axis] for point in flat) for axis in range(3)))
    seat_z = shelf_top(cabinet, "可调搁板", SHELF_ITEMS[KEYS])
    volume = {name: tree(meshes[name], space @ obj.matrix_world) for name, obj in parts.items()}
    surfaces = []
    obstacles = []
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for item in depsgraph.object_instances:
        if not item.parent or item.object.type != "MESH" or item.parent.original == root:
            continue
        box = [item.matrix_world @ Vector(corner) for corner in item.object.bound_box]
        if any(min(point[axis] for point in box) > upper[axis] + .003
               or max(point[axis] for point in box) < lower[axis] - .003 for axis in range(3)):
            continue
        shape = tree(geometry(item.object), item.matrix_world)
        if (item.parent.original == cabinet and "可调搁板" in item.object.name
                and abs(max(point.z for point in box) - seat_z) < CONTACT_TOLERANCE):
            surfaces.append(shape)
        else:
            obstacles.append((item.object.name, shape))
    for obstacle, shape in obstacles:
        if any(shape.overlap(part) for part in volume.values()):
            raise ValueError(f"钥匙串与玄关部件 {obstacle} 相交")
    if len(surfaces) != 1:
        raise ValueError(f"找到 {len(surfaces)} 个可用的随手格层板")
    gaps = []
    for group in groups:
        lowest = min((point for name in group for point in points[name]), key=lambda point: point.z)
        surface, *_ = surfaces[0].ray_cast(lowest - .003 * DOWN, DOWN, .006)
        if surface is None or abs(lowest.z - surface.z) > CONTACT_TOLERANCE:
            raise ValueError(f"{group[0]} 未由玄关层板实际承托")
        gaps.append(abs(lowest.z - surface.z) * 1000)
    print(f"钢圈与两枚钥匙落在同一随手格层板，最大贴合误差 {max(gaps):.3f} mm。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--glb", type=Path)
    inputs.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene = bpy.context.scene
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        bpy.context.view_layer.update()
        inspect_ring(bpy.context.scene.objects)
        return
    root, = linked_asset_roots(KEYS, args.candidate)
    parts, meshes, groups = inspect_ring(root.instance_collection.all_objects)
    inspect_seat(scene.objects[COAT], root, parts, meshes, groups)
    if args.render:
        name = "entry-keyring"
        position = root.matrix_world.translation
        scene_camera(scene, name, position + Vector((-.30, -.115, .14)), position + Vector((.015, 0, .008)), 91)
        sys.argv = ["blender", "--", name, "--output", str(args.render.resolve()), "--prefix", "",
                    "--device", "CUDA", "--focus-zone", "7.0", "2.3", "10", "4.3",
                    "--width", "1500", "--samples", "64"]
        render()


if __name__ == "__main__":
    main()
