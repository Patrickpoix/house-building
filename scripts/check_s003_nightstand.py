"""复核 A112 抽屉行程、脚垫和床头物件，可同时渲染打开姿态。"""

import argparse
from math import ceil
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_bedroom import BEDROOM_FLOOR
from check_s001_door_sweep import geometry, tree
from check_s003_wardrobe import bounds, overlap, SAMPLE_SPACING
from refine_bedroom_nightstand import DRAWER_AXIS, DRAWER_TRAVEL, NIGHTSTAND
from render_s003_review import main as render


NEARBY = {"A108", "A109", "A111", "A129", "A169", "A228", "A258", "A274", "A288"}
TABLE_OBJECTS = ("A169", "A228", "A258", "A274")


def cabinet_meshes(root, controller):
    inverse = root.matrix_world.inverted()
    moving, fixed, nearby = {}, {}, {}
    for item in bpy.context.evaluated_depsgraph_get().object_instances:
        if not item.is_instance or not item.parent or item.object.type != "MESH":
            continue
        parent = item.parent.original
        if parent != root and parent.name not in NEARBY:
            continue
        transform = inverse @ item.matrix_world
        raw = geometry(item.object)
        box = bounds([transform @ v for v in raw[0]])
        if parent != root:
            nearby.setdefault(parent.name, []).append((box, raw, transform))
            continue
        name = item.object.original.name
        if item.object.original.parent == controller:
            moving[name] = raw, transform, box
        else:
            fixed[name] = box, tree(raw, transform)
    return moving, fixed, nearby


def check_motion(moving, fixed, nearby):
    low = [min(box[i][0] for _, _, box in moving.values()) for i in range(3)]
    high = [max(box[i][1] for _, _, box in moving.values()) for i in range(3)]
    low[1] -= DRAWER_TRAVEL
    envelope = tuple(zip(low, high))
    obstacles = [(name, box, surface) for name, (box, surface) in fixed.items() if overlap(envelope, box)]
    obstacles.extend((name, box, tree(raw, transform)) for name, parts in nearby.items()
                     for box, raw, transform in parts if overlap(envelope, box))
    steps = ceil(DRAWER_TRAVEL / SAMPLE_SPACING)
    for sample in range(steps + 1):
        delta = -DRAWER_TRAVEL * sample / steps
        shift = Matrix.Translation((0, delta, 0))
        for name, (raw, transform, box) in moving.items():
            shifted = (box[0], tuple(v + delta for v in box[1]), box[2])
            potentials = [(obstacle, surface) for obstacle, limits, surface in obstacles if overlap(shifted, limits)]
            if not potentials:
                continue
            current = tree(raw, shift @ transform)
            for obstacle, surface in potentials:
                if "抽侧滑轨" in name and "导轨滚珠" in obstacle:
                    continue
                if current.overlap(surface):
                    raise ValueError(f"抽屉位移 {delta * 1000:.1f} mm：{name} 与 {obstacle} 相交")
    print(f"抽屉沿本地 −Y 移动 {DRAWER_TRAVEL * 1000:.0f} mm，{steps + 1} 个位置通过", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--open-render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene = bpy.context.scene
    root = scene.objects[NIGHTSTAND]
    if args.candidate or args.open_render:
        package = args.candidate or Path(bpy.path.abspath(root.instance_collection.library.filepath))
        with bpy.data.libraries.load(str(package.resolve()), link=False) as (_, requested):
            requested.collections = [NIGHTSTAND]
        root.instance_collection = requested.collections[0]
    bpy.context.view_layer.update()
    controller, = (obj for obj in root.instance_collection.all_objects
                   if obj.type == "EMPTY" and obj.name.startswith(DRAWER_AXIS))
    moving, fixed, nearby = cabinet_meshes(root, controller)
    check_motion(moving, fixed, nearby)
    floor = scene.objects[BEDROOM_FLOOR]
    floor_z = max((floor.matrix_world @ v.co).z for v in floor.data.vertices)
    pad_levels = [(root.matrix_world @ Vector((0, 0, box[2][0]))).z
                  for part, (box, _) in fixed.items() if "独立毡垫" in part]
    if len(pad_levels) != 4 or any(abs(pad - floor_z) > .00001 for pad in pad_levels):
        raise ValueError(f"脚垫与地板标高不一致：{pad_levels}，地板 {floor_z:.4f} m")
    top, = (box[2][1] for part, (box, _) in fixed.items() if "柜_顶板" in part)
    shelf, = (box[2][1] for part, (box, _) in fixed.items() if "柜_下层板" in part)
    print(f"四只毡垫与木地板同为 {floor_z * 1000:.2f} mm", flush=True)
    for name, level in [*((item, top) for item in TABLE_OBJECTS), ("A288", shelf)]:
        gap = min(box[2][0] for box, _, _ in nearby[name]) - level
        print(f"{name} 距承托面 {gap * 1000:+.2f} mm", flush=True)
    if args.open_render:
        controller.location.y -= DRAWER_TRAVEL
        bpy.context.view_layer.update()
        sys.argv = ["blender", "--", "nightstand-detail", "--device", "CUDA", "--width", "1480", "--samples", "40",
                    "--focus-zone", "-3", "-4", "4.6", "4.6", "--output", str(args.open_render.resolve()),
                    "--prefix", "open-"]
        render()


if __name__ == "__main__":
    main()
