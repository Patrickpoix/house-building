"""制作独立单门厨用吊柜，保留层板、挂轨与可旋转柜门。"""

import argparse
from math import dist, pi
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_baking_and_serving import turned
from build_s003_bedroom import STAGES
from build_s003_bookshelf_study import board, white_oak_material
from build_s003_cooktop import scene_camera
from build_s003_kitchen_props import rod
from build_s003_living import LIBRARY, own_collection, place_new, room_material, write_asset_package
import texture_a019_study as pbr


ASSET = 'A294'
PROFILE_CABINET = 'A321'
WIDTH, DEPTH, HEIGHT = 0.520, 0.308, 0.650
BOARD = 0.018
PIVOT_X, PIVOT_Y = -WIDTH / 2 - 0.0043, -DEPTH - 0.023
RECESSED_X, RECESSED_Y = -WIDTH / 2 + .011, -DEPTH - .014


def prep_storage(scene):
    from build_s003_baking_and_serving import PIN
    from build_s003_kitchen_modules import COLANDER
    from build_s003_measuring_and_fastening import JUG

    cabinet = scene.objects[ASSET]
    collection = cabinet.instance_collection
    placement = cabinet.matrix_world @ Matrix.Translation(-collection.instance_offset)
    base = min((obj for obj in collection.all_objects if obj.name.startswith("厨用吊柜_柜顶与封底")),
               key=lambda obj: obj.location.z)
    shelf = min((obj for obj in collection.all_objects if obj.name.startswith("厨用吊柜_独立白橡可调层板")),
                key=lambda obj: obj.location.z)
    for asset, board, center_x, center_y in ((COLANDER, base, .005, -.157), (PIN, shelf, -.002, -.235),
                                             (JUG, shelf, .067, -.108)):
        item = scene.objects[asset]
        contents = item.instance_collection
        offset = contents.instance_offset
        points = [obj.matrix_world @ Vector(corner) - offset for obj in contents.all_objects
                  if obj.type == "MESH" for corner in obj.bound_box]
        low = Vector(min(point[axis] for point in points) for axis in range(3))
        high = Vector(max(point[axis] for point in points) for axis in range(3))
        surface = max((board.matrix_world @ Vector(corner)).z for corner in board.bound_box)
        item.matrix_world = placement @ Matrix.Translation((center_x - (low.x + high.x) / 2,
                                                             center_y - (low.y + high.y) / 2, surface - low.z))
    bpy.context.view_layer.update()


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


def concealed_pull(y_front, bottom, width):
    metal = room_material('暖灰吊柜_暖锡阳极氧化铝', (.169, .151, .128), .37, .78)
    # 下翻唇后的凹面向下开口，手指能从柜底接近。
    section = (
        (-.005, 0), (-.001, .007), (-.0005, .032), (.016, .032),
        (.018, .028), (.018, .021), (.006, .017), (.003, .012), (0, 0),
    )
    count = len(section)
    vertices = [(x, y_front + y, bottom + z) for x in (-width / 2, width / 2) for y, z in section]
    faces = [tuple(range(count)), tuple(reversed(range(count, 2 * count)))]
    for start in range(count):
        end = (start + 1) % count
        faces.append((start, start + count, end + count, end))
    name = '暖灰吊柜_内扣暖锡下沿'
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    uv = mesh.uv_layers.new(name='AluminumUV')
    perimeter = [0.0]
    for left, right in zip(section, (*section[1:], section[0]), strict=True):
        perimeter.append(perimeter[-1] + dist(left, right))
    for face in mesh.polygons:
        for loop in face.loop_indices:
            index = mesh.loops[loop].vertex_index
            sample = index % count
            if face.index < 2:
                uv.data[loop].uv = (section[sample][0] / .05, section[sample][1] / .05)
            else:
                distance = perimeter[count] if sample == 0 and face.index == count + 1 else perimeter[sample]
                uv.data[loop].uv = ((vertices[index][0] + width / 2) / .05, distance / .05)
    part = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(part)
    mesh.materials.append(metal)
    bevel = part.modifiers.new('铝口触感圆边', 'BEVEL')
    bevel.width = .00065
    bevel.segments = 4
    part.modifiers.new('型材平面法线', 'WEIGHTED_NORMAL')
    return part


def recessed_hinges(door, fixed, moving):
    metal = room_material('暖灰吊柜_暗铰缎面镍', (.37, .365, .345), .32, .91)
    x, y = RECESSED_X, RECESSED_Y
    for z in (.112, HEIGHT - .112):
        # 口袋从门背和侧边铣入，面板正面保留连续饰面。
        slot = rounded_box('暗铰铣槽刀具', (x - .003, y + .010, z),
                           (.032, .030, .050), .001, metal)
        bore = door.modifiers.new('暗铰背面盲槽', 'BOOLEAN')
        bore.operation = 'DIFFERENCE'
        bore.object = slot
        bpy.context.view_layer.objects.active = door
        bpy.ops.object.modifier_apply(modifier=bore.name)
        bpy.data.objects.remove(slot, do_unlink=True)
        fixed.extend((
            rounded_box('暖灰吊柜_暗铰固定座', (-WIDTH / 2 + BOARD + .0012, -DEPTH + .030, z),
                        (.0024, .054, .044), .001, metal),
            rounded_box('暖灰吊柜_暗铰偏置固定臂', (x + .0025, y + .020, z),
                        (.009, .040, .012), .0014, metal),
            rod('暖灰吊柜_暗铰贯通轴', (x, y, z - .020), (x, y, z + .020), .00155, metal),
        ))
        for low, high, owner in ((z - .007, z + .007, fixed),
                                 (z - .019, z - .008, moving),
                                 (z + .008, z + .019, moving)):
            shell = turned('暖灰吊柜_暗铰分段轴套', (
                (.00165, low), (.0038, low), (.0038, high), (.00165, high),
            ), metal, hollow=True)
            shell.location = (x, y, 0)
            owner.append(shell)
        for dz in (-.0135, .0135):
            moving.append(rounded_box('暖灰吊柜_暗铰门侧嵌臂', (x + .010, y + .001, z + dz),
                                      (.024, .006, .007), .0010, metal))


def cabinet_parts(*, profile=False):
    lacquer = (room_material('暖灰吊柜_细哑矿物色烤漆', (.385, .343, .294), .46)
               if profile else lacquer_material())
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
    if profile:
        # 外侧与底面统一包边，开门后仍能读到白橡木内胆。
        for part, axis, sign in zip(parts, (0, 0, 2, 2), (-1, 1, -1, 1), strict=True):
            part.data.materials.append(lacquer)
            for face in part.data.polygons:
                if face.normal[axis] * sign > .5 or face.normal.y < -.5:
                    face.material_index = 1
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
    hinge_x, hinge_y = (RECESSED_X, RECESSED_Y) if profile else (PIVOT_X, PIVOT_Y)
    pivot.location = (hinge_x, hinge_y, 0)
    door_y, door_depth = -DEPTH - .0119, .0194
    if profile:
        bottom, low, high = .003, .033, HEIGHT - .003
        moving = [
            rounded_box('暖灰吊柜_白橡芯哑光独立门板', (.001, door_y, (low + high) / 2),
                        (WIDTH - .006, door_depth, high - low), .002, lacquer),
            concealed_pull(door_y - door_depth / 2, bottom, WIDTH - .006),
        ]
        moving[1].location.x = .001
        recessed_hinges(moving[0], parts, moving)
    else:
        moving = [rounded_box('厨用吊柜_石榄色独立门板', (.001, door_y, HEIGHT / 2),
                              (WIDTH - .006, door_depth, HEIGHT - .006), .0025, lacquer)]
        for x in (.156, .221):
            moving.append(rounded_box('厨用吊柜_拉手桥脚', (x, -DEPTH - .0298, .051),
                                      (.009, .018, .010), .0026, brass))
        moving.append(rounded_box('厨用吊柜_圆角黄铜桥拉手', (.1885, -DEPTH - .039, .051),
                                  (.086, .010, .011), .0043, brass))
        # 原款合页的外露叶片、交错铰桶和贯通销保持原位。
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
    parser.add_argument('--profile-candidate', type=Path, help='独立导出库外暖灰吊柜候选')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.profile_candidate:
        target = args.profile_candidate.resolve()
        if target.name != PROFILE_CABINET or target.is_relative_to(LIBRARY):
            parser.error(f'请在正式资产库之外指定 {PROFILE_CABINET} 候选目录')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(PROFILE_CABINET, cabinet_parts(profile=True), (0, 0, 0)), target)
        return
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
