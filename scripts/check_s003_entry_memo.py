"""从正式回导和玄关实例核对折缘钢板、磁扣及纸张贴合。"""

import argparse
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_entry_memo import (BOARD_FACE, ENVELOPE_BODY, FLAP, HEIGHT, MAGNET, MAGNET_AXES, MEMO,
                                   PAPER_AXES, PAPER_POSES, STEEL_GAUGE, STEEL_TRAY, STOCK, WIDTH)
from build_s003_kitchen_utensil_rail import collection_space
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_entry_hooks import WALLWARD, inspect_wall
from render_s003_review import main as render


def inspect_board(objects, depsgraph):
    def surface(name):
        part = objects[name]
        return tree(geometry(part.evaluated_get(depsgraph)), part.matrix_world)

    tray = surface(STEEL_TRAY)
    thicknesses = []
    for x, z in ((0, 0), (-.209, -.136), (.209, -.136), (-.209, .136), (.209, .136)):
        point = Vector((x, BOARD_FACE, z))
        front, n_front, *_ = tray.ray_cast(point - .006 * WALLWARD, WALLWARD, .012)
        rear, n_rear, *_ = tray.ray_cast(point + .006 * WALLWARD, -WALLWARD, .012)
        if front is None or rear is None or n_front.y > -.98 or n_rear.y < .98:
            raise ValueError("钢盘平板区有开口或表面法线异常")
        gauge = rear.y - front.y
        if abs(gauge - STEEL_GAUGE) > .00005:
            raise ValueError(f"钢板厚度异常，实测 {gauge*1000:.2f} mm")
        thicknesses.append(gauge)
    gaps = []
    for number, ((x, z, angle, pin), paper_name, backing_name, paper_axis, button_axis) in enumerate(zip(
            PAPER_POSES, (STOCK, FLAP), (STOCK, ENVELOPE_BODY), PAPER_AXES, MAGNET_AXES, strict=True), 1):
        paper, back, core = surface(paper_name), surface(backing_name), surface(f"{MAGNET}_{number}")
        if objects[paper_name].parent != objects[paper_axis] or objects[f"{MAGNET}_{number}"].parent != objects[button_axis]:
            raise ValueError("纸件或磁扣缺少可单独拆卸的轴")
        placement = Matrix.Translation((x, 0, z)) @ Matrix.Rotation(radians(angle), 4, "Y")
        for dx, dz in ((0, 0), (-.002, 0), (.002, 0), (0, -.002), (0, .002)):
            point = placement @ Vector((dx, BOARD_FACE, pin + dz))
            stock = paper.ray_cast(point - .008 * WALLWARD, WALLWARD, .015)[0]
            seat = back.ray_cast(point + .004 * WALLWARD, -WALLWARD, .010)[0]
            magnet = core.ray_cast(point + .004 * WALLWARD, -WALLWARD, .010)[0]
            if any(hit is None for hit in (stock, seat, magnet)):
                raise ValueError(f"第 {number} 个磁扣的压纸路径不完整")
            gaps.extend((abs(stock.y - magnet.y), abs(seat.y - BOARD_FACE)))
    if max(gaps) > .00008:
        raise ValueError(f"磁扣、纸件和钢板有 {max(gaps)*1000:.2f} mm 缝隙或穿透")
    print(f"钢板五截面厚 {min(thicknesses)*1000:.2f}–{max(thicknesses)*1000:.2f} mm，磁扣与纸件十点最大贴合误差 {max(gaps)*1000:.2f} mm。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--glb", type=Path)
    inputs.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        inspect_board(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    board, = linked_asset_roots(MEMO, args.candidate)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    inspect_board(board.instance_collection.all_objects, depsgraph)
    inspect_wall(board, depsgraph, (-WIDTH / 2 + .004, WIDTH / 2 - .004), (-HEIGHT / 3, 0, HEIGHT / 3))
    if args.render:
        space = collection_space(board)
        name = "entry-wood-magnetic-board"
        scene_camera(bpy.context.scene, name, space @ Vector((-.27, -.96, .105)), space @ Vector((0, 0, -.055)), 51)
        sys.argv = ["blender", "--", name, "--output", str(args.render.resolve()), "--device", "CUDA",
                    "--focus-zone", "7.0", "2.80", "9.15", "4.1", "--width", "1500", "--samples", "48"]
        render()


if __name__ == "__main__":
    main()
