"""核对 A167 裁切纸帖与茶几承托，并复用同一机位做前后对照。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_lived_in import BOOK, BOOK_COVER_HEIGHT, BOOK_LEAF_PITCH
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_counter_stool import room_parts
from render_s003_review import main as render


UP = Vector((0, 0, 1))


def check_product(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    graph = bpy.context.evaluated_depsgraph_get()
    parts = {obj.name: tree(geometry(obj.evaluated_get(graph)), obj.matrix_world, epsilon=0.)
             for obj in bpy.context.scene.objects if obj.type == "MESH"}
    signatures = [surface for name, surface in sorted(parts.items()) if "十六叶切齐纸帖" in name]
    boards = [surface for name, surface in parts.items() if "书布翻口" in name and "圆脊" not in name]
    spine, = (surface for name, surface in parts.items() if "连续圆脊" in name)
    if len(signatures) != 12 or len(boards) != 2 or any(not spine.overlap(board) for board in boards):
        raise ValueError("装订需有十二帖、两块硬封以及连接两盖的圆脊")
    for name in ("S T I L L   R O O M S", "NOTES ON LIGHT AT HOME"):
        stamp = bpy.context.scene.objects[name]
        if abs(stamp.matrix_world.translation.z - BOOK_COVER_HEIGHT) > .00008:
            raise ValueError(f"封面箔字 {name} 离开了书布面")
    for group, surface in enumerate(signatures):
        for leaf in range(16):
            z = .00320 + (group * 16 + leaf) * BOOK_LEAF_PITCH
            face = surface.ray_cast(Vector((.091, 0., z + .00007)), Vector((-1, 0, 0)), .024)[0]
            if face is None or abs(face.x - .081) > .00002:
                raise ValueError(f"第 {group + 1} 帖第 {leaf + 1} 叶切口缺失或错位")
    print("两块硬封接入圆脊，192 叶外露裁口逐叶对齐。", flush=True)


def check_room(root):
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    parts = {name: tree(mesh, pose, epsilon=0.) for name, mesh, pose in room_parts(root, graph)}
    cover, = (shape for name, shape in parts.items() if "翻口背板" in name)
    table = [tree(mesh, pose, epsilon=0.) for _, mesh, pose in
             room_parts(scene.objects["living-coffee-table"], graph)]
    gaps = []
    for x in (-.055, .005, .070):
        for y in (-.09, 0., .09):
            point = root.matrix_world @ Vector((x, y, 0.))
            base = cover.ray_cast(point - .007 * UP, UP, .014)[0]
            support = [shape.ray_cast(point + .008 * UP, -UP, .024)[0] for shape in table]
            height = max((hit.z for hit in support if hit is not None), default=None)
            if base is None or height is None:
                raise ValueError("画册底封或茶几承托面缺失")
            gaps.append(abs(base.z - height))
    if max(gaps) > .00015:
        raise ValueError(f"画册未平放，最大高差 {max(gaps)*1000:.3f} mm")
    for asset in ("A103", "A212", "A262"):
        for name, mesh, pose in room_parts(scene.objects[asset], graph):
            nearby = tree(mesh, pose, epsilon=0.)
            if any(shape.overlap(nearby) for shape in parts.values()):
                raise ValueError(f"画册与 {asset}/{name} 相交")
    print(f"底封九点最大贴合误差 {max(gaps)*1000:.3f} mm，与邻件无相交。", flush=True)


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
    root, = linked_asset_roots(BOOK, args.candidate)
    if not args.former:
        check_room(root)
    if args.render:
        center = root.matrix_world.translation
        name = "living-coffee-table-book"
        scene_camera(bpy.context.scene, name, center + Vector((.46, -.55, .47)),
                     center + Vector((0., .017, .019)), 70)
        sys.argv = ["blender", "--", name, "--output", str(args.render), "--prefix", "", "--device", "CUDA",
                    "--texture-limit", "1024", "--width", "1400", "--samples", "44",
                    "--focus-zone", "0", "4.9", "4.25", "10.2"]
        render()


if __name__ == "__main__":
    main()
