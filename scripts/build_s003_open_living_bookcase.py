"""制作带双抽底柜和开敞上层的当代起居书架。"""

import argparse
from math import pi
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_a019_study import rounded_box
from build_s003_bookshelf_study import board, drill, white_oak_material
from build_s003_living import LIBRARY, own_collection, room_material, write_asset_package
from build_s003_reusable_openings import parent_parts
from refine_living_bookshelf import ASSET as ORIGINAL, CLEAT_HOLES, CLEATS, REAR


ASSET = "A309"
SHELF_TOPS = (.409, .749, 1.089, 1.429)
SHELF = "开架_白橡托盘"
FOOT = "开架_独立静音脚垫"
DRAWER = "开架_抽屉滑动轴"
WALL_RAIL = "开架_可锚固防倾横梁"
RAIL_HEIGHTS = (.185, SHELF_TOPS[-1] - .046)
TRAVEL = .200
DRAWER_CENTER = .2595


def drawer(side, oak, lacquer, metal):
    y = side * DRAWER_CENTER
    axis = bpy.data.objects.new(DRAWER, None)
    bpy.context.scene.collection.objects.link(axis)
    axis.location.y = y
    parts = [
        rounded_box("开架_暖石色指扣抽面", (.143, y, .220), (.024, .515, .302), .0028, lacquer),
        board("开架_抽箱独立底板", (-.004, y, .103), (.248, .458, .012), oak, 1, side * .36),
        board("开架_抽箱后板", (-.123, y, .164), (.014, .475, .136), oak, 1, side * .63),
        board("开架_抽面内衬", (.121, y, .164), (.024, .475, .136), oak, 1, side * .47),
    ]
    for edge in (-1, 1):
        offset = y + edge * .232
        parts.append(board("开架_抽箱侧板", (-.002, offset, .164), (.244, .015, .136), oak, 0, edge * .48))
        parts.append(rounded_box("开架_抽箱移动滑条", (-.005, offset, .091), (.231, .012, .013), .0017, metal))
    parent_parts(axis, parts)
    return [axis, *parts]


def build(output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    oak, _ = white_oak_material("开架_清漆白橡木皮", "WoodUV")
    lacquer = room_material("开架_石灰米缎面漆", (.425, .379, .323), .36)
    metal = room_material("开架_暖石墨粉末涂层铝", (.133, .116, .095), .43, .24)
    rubber = room_material("开架_静音暖灰橡胶", (.061, .056, .050), .72)
    parts = []
    for index, top in enumerate(SHELF_TOPS):
        shelf = board(SHELF, (.003, 0, top - .010), (.302, 1.071, .020), oak, 1, index * .31)
        shelf.modifiers[0].width = .0027
        parts.append(shelf)
        for side in (-1, 1):
            parts.append(rounded_box("开架_内收侧托梁", (.000, side * .537, top - .027),
                                     (.269, .028, .018), .0025, metal))
        if index:
            parts.append(rounded_box("开架_层板下箱形加强梁", (-.078, 0, top - .027),
                                     (.025, 1.068, .017), .0026, metal))
    for side in (-1, 1):
        y = side * .548
        for x, dimensions in ((-.126, (.034, .032)), (.122, (.027, .021))):
            floor, crown = .004, SHELF_TOPS[-1] - .008
            parts.append(rounded_box("开架_流线铝立梁", (x, y, (floor + crown) / 2),
                                     (*dimensions, crown - floor), .006, metal))
            parts.append(rounded_box(FOOT, (x, y, .0023),
                                     (dimensions[0] - .002, dimensions[1] - .002, .0046), .0013, rubber))
        parts.append(board("开架_底柜侧板", (-.004, side * .527, .234), (.284, .017, .306), lacquer, 2, 0))
        parts.append(rounded_box("开架_底柜托座", (-.009, side * .531, .065),
                                 (.266, .031, .015), .0021, metal))
        parts.extend(drawer(side, oak, lacquer, metal))
        for edge in (-1, 1):
            parts.append(rounded_box("开架_底柜承轨", (-.006, side * DRAWER_CENTER + edge * .232, .082),
                                     (.234, .013, .007), .0013, metal))
    parts.extend((
        board("开架_底柜底面", (-.008, 0, .072), (.268, 1.070, .013), lacquer, 1, 0),
        board("开架_底柜中隔", (-.009, 0, .234), (.274, .017, .306), lacquer, 2, 0),
        board("开架_底柜后板", (-.142, 0, .235), (.015, 1.042, .306), lacquer, 1, 0),
    ))
    for z, (_, _, face) in zip(RAIL_HEIGHTS, CLEATS):
        thickness = face - REAR
        mid = (REAR + face) / 2
        rail = rounded_box(WALL_RAIL, (mid, 0, z), (thickness, 1.110, .024), .0016, metal)
        drill(rail, [((mid, y, z), .0032, thickness + .006) for y in CLEAT_HOLES], (0, pi / 2, 0), metal)
        parts.append(rail)
        for side in (-1, 1):
            parts.append(rounded_box("开架_横梁端部焊接座", (-.144, side * .548, z),
                                     (.026, .025, .021), .0024, metal))
    write_asset_package(own_collection(ASSET, parts, (0, 0, 0)), output)


def trial(package):
    scene = bpy.context.scene
    shelf = scene.objects[ORIGINAL]
    with bpy.data.libraries.load(str(package.resolve()), link=True) as (_, target):
        target.collections = [ASSET]
    shelf.instance_collection = target.collections[0]

    # 两根新横梁沿用原墙垫深度和紧固件，只改变孔位标高。
    for obj in scene.objects:
        if not obj.name.startswith("书架安装_"):
            continue
        local = shelf.matrix_world.inverted() @ obj.location
        height = RAIL_HEIGHTS[0] if local.z < SHELF_TOPS[0] else RAIL_HEIGHTS[1]
        obj.location.z = shelf.location.z + height
    bpy.context.view_layer.update()
    return shelf


def main():
    parser = argparse.ArgumentParser()
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--candidate", type=Path)
    target.add_argument("--trial", type=Path)
    args, render_args = parser.parse_known_args(sys.argv[sys.argv.index("--") + 1:])
    if args.trial:
        trial(args.trial)
        if render_args:
            from render_s003_review import main as render
            sys.argv[sys.argv.index("--") + 1:] = render_args
            render()
        return
    output = args.candidate.resolve()
    if output.name != ASSET or output.is_relative_to(LIBRARY) or render_args:
        parser.error(f"请在正式资产库之外指定 {ASSET} 候选目录")
    build(output)


if __name__ == "__main__":
    main()
