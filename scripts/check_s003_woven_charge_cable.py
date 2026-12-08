"""核对 A306 双端接合、卷身净空和床头柜承托。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_bedroom_furnishings import NIGHTSTAND
from build_s003_brewing_and_care import CABLE, WOVEN_CABLE
from check_s001_door_sweep import tree
from check_s003_breakfast_plate import mat_height
from check_s003_counter_stool import room_parts, shapes
from render_s003_review import main as render


WIRE = "充电线_一米连续编织线身"
GRIP = "充电线_握持护套"
TAIL = "充电线_柔性防折应力尾"
SHELL = "充电线_USB-C空心接头"


def connections(parts):
    wire = parts[WIRE]
    for name in (TAIL, SHELL, GRIP):
        if sum(label.startswith(name) for label in parts) != 2:
            raise ValueError(f"应有两只{name}")
    for name, shell in parts.items():
        if not name.startswith(SHELL):
            continue
        suffix = name[len(SHELL):]
        grip, tail = parts[GRIP + suffix], parts[TAIL + suffix]
        if not wire.overlap(tail) or not tail.overlap(grip) or not grip.overlap(shell):
            raise ValueError(f"{name} 的护套或线身未接合")
        if wire.overlap(shell):
            raise ValueError(f"{name} 与线卷相交")
    print("两端防折尾接入护套，两个插头均与线卷无相交。", flush=True)


def check_room(path):
    scene = bpy.context.scene
    root = scene.objects[CABLE]
    with bpy.data.libraries.load(str(path), link=True) as (_, target):
        target.collections = [WOVEN_CABLE]
    root.instance_collection = target.collections[0]
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    parts = list(room_parts(root, graph))
    surfaces = {name: tree(mesh, pose, epsilon=0) for name, mesh, pose in parts}
    connections(surfaces)
    tabletop = [tree(mesh, pose, epsilon=0) for _, mesh, pose in room_parts(scene.objects[NIGHTSTAND], graph)]
    gaps = []
    for name, (points, _), pose in parts:
        if name != WIRE and not name.startswith(GRIP):
            continue
        placed = [pose @ point for point in points]
        low = min(point.z for point in placed)
        for point in placed:
            if point.z > low + .00003:
                continue
            height = mat_height(tabletop, point)
            if height is None:
                raise ValueError(f"{name} 落在床头柜边外")
            gaps.append(abs(point.z - height))
    if not gaps or max(gaps) > .0002:
        raise ValueError("柜面与线身或握持护套的贴合误差超过 0.2 mm")
    for neighbor in ("A169", "A228", "A258"):
        adjacent = [tree(mesh, pose, epsilon=0) for _, mesh, pose in room_parts(scene.objects[neighbor], graph)]
        if any(part.overlap(other) for part in surfaces.values() for other in adjacent):
            raise ValueError(f"线材与床头物件 {neighbor} 相交")
    print(f"柜面承托经过 {len(gaps)} 个低位点，最大误差 {max(gaps) * 1000:.3f} mm。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--glb", type=Path)
    action.add_argument("--trial", type=Path)
    args, render_args = parser.parse_known_args(sys.argv[sys.argv.index("--") + 1:])
    if args.glb:
        if render_args:
            parser.error("住宅渲染参数只用于 --trial")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        connections(shapes(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get(), Matrix.Identity(4)))
        return
    check_room(args.trial.resolve())
    if render_args:
        sys.argv[sys.argv.index("--") + 1:] = render_args
        render()


if __name__ == "__main__":
    main()
