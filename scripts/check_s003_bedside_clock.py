"""核对床头钟的面罩、指针与床头柜承托。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_lived_in import CLOCK
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_counter_stool import room_parts
from render_s003_review import main as render


def check_product(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    graph = bpy.context.evaluated_depsgraph_get()
    parts = {obj.name: tree(geometry(obj.evaluated_get(graph)), obj.matrix_world, epsilon=0)
             for obj in bpy.context.scene.objects if obj.type == "MESH"}
    shell = parts["床头钟_带平底的连续收肩外壳"]
    glass = parts["床头钟_独立玻璃面罩"]
    dial = parts["床头钟_表盘"]
    axle = parts["床头钟_指针共轴帽"]
    hands = [part for name, part in parts.items() if name.startswith("床头钟_独立收尖指针")]
    if len(hands) != 3 or any(not hand.overlap(axle) for hand in hands):
        raise ValueError("三针未接入配套轴帽")
    if any(hand.overlap(glass) or hand.overlap(dial) for hand in hands):
        raise ValueError("指针与面罩或表盘相交")
    for part in (glass, dial, parts["床头钟_顶端止闹键"], parts["床头钟_低位后舱盖"]):
        if not part.overlap(shell):
            raise ValueError("玻璃、表盘、止闹键或后舱盖未接入外壳")
    print("三针层独立，面罩、表盘、止闹键和后盖接入外壳。", flush=True)


def check_room(root):
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    top = [tree(mesh, world, epsilon=0) for _, mesh, world in room_parts(scene.objects["A112"], graph)]
    up = Vector((0, 0, 1))
    gaps = []
    for name, (vertices, _), world in room_parts(root, graph):
        if not name.startswith("床头钟_隐蔽止滑片"):
            continue
        point = min((world @ v for v in vertices), key=lambda v: v.z)
        hits = [surface.ray_cast(point + up * .006, -up, .012)[0] for surface in top]
        height = max((hit.z for hit in hits if hit is not None), default=None)
        if height is None:
            raise ValueError(f"{name} 下方没有床头柜承托")
        gaps.append(abs(point.z - height))
    if len(gaps) != 2 or max(gaps) > .00015:
        raise ValueError(f"底脚未落在柜面：{gaps}")
    print(f"两条脚垫最大贴合误差 {max(gaps)*1000:.3f} mm。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--glb", type=Path)
    modes.add_argument("--candidate", type=Path)
    modes.add_argument("--former", action="store_true")
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        check_product(args.glb)
        return
    root, = linked_asset_roots(CLOCK, args.candidate)
    if not args.former:
        check_room(root)
    if args.render:
        sys.argv = ["blender", "--", "bedroom-bedside-clock", "--output", str(args.render), "--prefix", "",
                    "--device", "CUDA", "--texture-limit", "2048", "--width", "1440", "--samples", "44",
                    "--focus-zone", "0", "0", "4.2", "5.64"]
        render()


if __name__ == "__main__":
    main()
