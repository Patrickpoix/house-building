"""制作独立单门厨用吊柜，保留层板、挂轨与可旋转柜门。"""

import argparse
from math import pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_baking_and_serving import turned
from build_s003_bedroom import STAGES
from build_s003_bookshelf_study import board, white_oak_material
from build_s003_cooktop import scene_camera
from build_s003_kitchen_props import rod
from build_s003_living import LIBRARY, place_new, room_material
import texture_a019_study as pbr


ASSET = 'A294'
WIDTH, DEPTH, HEIGHT = 0.520, 0.308, 0.650
BOARD = 0.018
PIVOT_X, PIVOT_Y = -WIDTH / 2 - 0.0043, -DEPTH - 0.023


def lacquer_material():
    color = (0.23, 0.263, 0.204)
    finish = room_material('厨用吊柜_石榄绿细砂烤漆', color, 0.45)
    pbr.OUTPUT = LIBRARY / ASSET
    maps = pbr.create_maps('olive-lacquer', color, 0.0, 0.45, 0.037, 294)
    pbr.connect_maps(finish, maps)
    for image in maps.values():
        image.filepath = str(pbr.OUTPUT / 'textures' / bpy.path.basename(image.filepath))
        image.pack()
    return finish


def cabinet_parts():
    lacquer = lacquer_material()
    oak, _ = white_oak_material('厨用吊柜_柜内白橡木皮', 'WoodUV')
    brass = room_material('厨用吊柜_黄铜氧化五金', (0.42, 0.30, 0.16), 0.36, 0.83)
    black = room_material('厨用吊柜_发黑挂轨钢件', (0.080, 0.093, 0.087), 0.45, 0.82)
    silicone = room_material('厨用吊柜_静音硅胶止点', (0.47, 0.49, 0.43), 0.68)
    half = WIDTH / 2
    inner = WIDTH - 2 * BOARD
    y_mid = -(DEPTH + 0.014) / 2

    parts = [board('厨用吊柜_通高承重侧板', (side * (half - BOARD / 2), y_mid, HEIGHT / 2),
                   (BOARD, DEPTH - 0.014, HEIGHT), oak, 2, side * 0.17) for side in (-1, 1)]
    for z in (BOARD / 2, HEIGHT - BOARD / 2):
        parts.append(board('厨用吊柜_柜顶与封底', (0, y_mid, z), (inner, DEPTH - 0.014, BOARD), oak, 0, z))
    parts.append(board('厨用吊柜_嵌入式木饰背板', (0, -0.023, HEIGHT / 2),
                       (inner + 0.008, 0.0115, HEIGHT - 0.027), oak, 2, 0.19))
    parts.extend((rounded_box('厨用吊柜_墙装挂轨背板', (0, -0.00175, HEIGHT - 0.058),
                              (0.483, 0.0035, 0.031), 0.0013, black),
                  rounded_box('厨用吊柜_承重挂轨前唇', (0, -0.0067, HEIGHT - 0.047),
                              (0.478, 0.0115, 0.007), 0.0018, black)))
    for x in (-0.185, 0.185):
        parts.append(rounded_box('厨用吊柜_后挂臂承托块', (x, -0.015, HEIGHT - 0.050),
                                 (0.038, 0.015, 0.045), 0.002, black))
        parts.append(rounded_box('厨用吊柜_底部贴墙调平块', (x, -0.007, 0.026),
                                 (0.028, 0.014, 0.034), 0.0018, black))

    for z in (0.227, 0.432):
        parts.append(board('厨用吊柜_独立白橡可调层板', (0, -0.1635, z),
                           (inner - 0.0025, 0.269, 0.016), oak, 0, z * 0.7))
        for side in (-1, 1):
            for y in (-0.264, -0.063):
                parts.append(rod('厨用吊柜_可调层板金属托销', (side * (half - 0.015), y, z - 0.0105),
                                 (side * (half - 0.027), y, z - 0.0105), 0.0025, brass))
    for z in (0.052, HEIGHT - 0.052):
        parts.append(rounded_box('厨用吊柜_闭合缓冲点', (half - BOARD / 2, -DEPTH - 0.0012, z),
                                 (0.010, 0.0024, 0.010), 0.0011, silicone))

    pivot = bpy.data.objects.new('厨用吊柜_柜门垂直转轴', None)
    bpy.context.scene.collection.objects.link(pivot)
    pivot.location = (PIVOT_X, PIVOT_Y, 0)
    moving = [rounded_box('厨用吊柜_石榄色独立门板', (0.001, -DEPTH - 0.0119, HEIGHT / 2),
                          (WIDTH - 0.006, 0.0194, HEIGHT - 0.006), 0.0025, lacquer)]
    for x in (0.156, 0.221):
        moving.append(rounded_box('厨用吊柜_拉手桥脚', (x, -DEPTH - 0.0298, 0.051),
                                  (0.009, 0.018, 0.010), 0.0026, brass))
    moving.append(rounded_box('厨用吊柜_圆角黄铜桥拉手', (0.1885, -DEPTH - 0.039, 0.051),
                              (0.086, 0.010, 0.011), 0.0043, brass))

    # 柜侧叶片、门侧叶片和销轴分件，铰桶交错，转轴位于门侧板外。
    for z in (0.112, HEIGHT - 0.112):
        parts.append(rounded_box('厨用吊柜_固定合页叶片', (PIVOT_X + 0.003, PIVOT_Y + 0.020, z),
                                 (0.003, 0.036, 0.041), 0.001, brass))
        moving.append(rounded_box('厨用吊柜_活动合页叶片', (PIVOT_X + 0.015, PIVOT_Y + 0.0005, z),
                                  (0.032, 0.0022, 0.037), 0.001, brass))
        parts.append(rod('厨用吊柜_贯通合页轴', (PIVOT_X, PIVOT_Y, z - 0.023),
                         (PIVOT_X, PIVOT_Y, z + 0.023), 0.0015, black))
        for segment in range(-2, 3):
            low = z + segment * 0.0084 - 0.00395
            high = low + 0.0079
            barrel = turned('厨用吊柜_交错合页筒', ((0.00162, low), (0.0035, low), (0.0038, low + 0.0004),
                            (0.0038, high - 0.0004), (0.0035, high), (0.00162, high)), brass, hollow=True)
            barrel.location = (PIVOT_X, PIVOT_Y, 0)
            (moving if segment % 2 else parts).append(barrel)

    bpy.context.view_layer.update()
    for obj in moving:
        transform = obj.matrix_world.copy()
        obj.parent = pivot
        obj.matrix_world = transform
    return [*parts, pivot, *moving]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'refrigerator-memo-clip/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'kitchen-wall-cabinet/house.blend')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    wall = scene.objects['wall_east.003']
    bpy.context.view_layer.update()
    wall_x = min((wall.matrix_world @ Vector(point)).x for point in wall.bound_box)
    anchor = (wall_x, 8.712, 1.632)
    place_new(ASSET, cabinet_parts(), anchor, -pi / 2)
    apron = scene.objects['A031']
    hook = scene.objects['东墙_围裙挂钩']
    # 挂点移入柜体与转角层板之间的墙段，围裙系带仍有自然垂放空间。
    hook.location.y += 9.25 - apron.location.y
    apron.location.y = 9.25
    scene_camera(scene, 'kitchen-wall-cabinet', (7.69, 8.55, 1.76), (9.59, 8.89, 1.68), 38)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
