"""保留 A112 的柜身和落位，补齐可打开的木抽屉与槽装导轨。"""

import argparse
from math import pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_a019_study import rounded_box
from build_s003_bedroom_furnishings import NIGHTSTAND
from build_s003_bookshelf_study import board
from build_s003_counter_seating_and_doors import sill_section
from build_s003_living import LIBRARY, cylinder, room_material, write_asset_package
from build_s003_reusable_openings import cut_mortise, parent_parts


DRAWER_AXIS = "床头柜_抽屉滑动轴"
DRAWER_TRAVEL = .205
DRAWER_SIDE = .1625
DRAWER_FRONT, DRAWER_BACK = -.1525, .1375
SLIDE_Z = .329


def rail(name, sign, profile, y_start, y_end, metal):
    section = [(-sign * x, z + SLIDE_Z) for x, z in profile]
    if sign > 0:
        section.reverse()
    part = sill_section(name, y_end - y_start, section, metal)
    part.rotation_euler.z = pi / 2
    part.location.y = (y_start + y_end) / 2
    part.modifiers[0].width = .00022
    return part


def drawer_slide(sign, steel, ball_steel):
    outer = ((.1610, -.0085), (.1685, -.0085), (.1685, .0085), (.1610, .0085),
             (.1610, .0073), (.1672, .0073), (.1672, -.0073), (.1610, -.0073))
    inner = ((.1581, -.0046), (.1648, -.0046), (.1648, -.0035), (.1593, -.0035),
             (.1593, .0035), (.1648, .0035), (.1648, .0046), (.1581, .0046))
    fixed = [rail("床头柜_槽装导轨_柜侧 C 轨", sign, outer, -.144, .143, steel)]
    moving = [rail("床头柜_槽装导轨_抽侧滑轨", sign, inner, -.145, .135, steel)]
    for y in (-.130, -.117, -.104, -.091, -.078):
        for dz in (-.00595, .00595):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=.00135,
                                                 location=(sign * .1640, y, SLIDE_Z + dz))
            ball = bpy.context.object
            ball.name = "床头柜_导轨滚珠"
            ball.data.materials.append(ball_steel)
            for face in ball.data.polygons:
                face.use_smooth = True
            fixed.append(ball)
    return fixed, moving


def drawer(wood):
    steel = room_material("床头柜_电镀钢导轨", (.47, .45, .41), .34, .90)
    ball_steel = room_material("床头柜_淬硬钢滚珠", (.50, .49, .47), .25, .95)
    fixed, moving = [], []
    inner_half = DRAWER_SIDE - .014
    center = (DRAWER_FRONT + DRAWER_BACK) / 2
    for label, y in (("内前板", DRAWER_FRONT + .007), ("后板", DRAWER_BACK - .007)):
        moving.append(board("床头柜_抽屉" + label, (0, y, .374), (inner_half * 2, .014, .122), wood, 0, .36))
    moving.append(board("床头柜_抽屉嵌入底板", (0, center, .314),
                        (inner_half * 2 + .008, DRAWER_BACK - DRAWER_FRONT - .020, .009), wood, 1, .22))
    for sign in (-1, 1):
        side = board("床头柜_抽屉实木侧板", (sign * (DRAWER_SIDE - .007), center, .366),
                     (.014, DRAWER_BACK - DRAWER_FRONT, .126), wood, 1, 0.23 + sign * .18)
        side.modifiers[0].width = .0009
        # 从抽侧外面铣槽，保留木板内侧及两条连续承力边。
        bpy.ops.mesh.primitive_cube_add(size=1, location=(sign * (DRAWER_SIDE + .0012), center, SLIDE_Z))
        cutter = bpy.context.object
        cutter.dimensions = (.0124, DRAWER_BACK - DRAWER_FRONT + .012, .0174)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        cutter.data.materials.append(wood)
        cut_mortise(side, cutter)
        body_rail, box_rail = drawer_slide(sign, steel, ball_steel)
        fixed.extend(body_rail)
        moving.extend((side, *box_rail))
        for y in (-.098, .082):
            part = cylinder("床头柜_滑轨内侧紧固帽", (sign * (inner_half - .0005), y, SLIDE_Z),
                            .0027, .0011, steel, vertices=24)
            part.rotation_euler.y = pi / 2
            moving.append(part)
    return fixed, moving


def refine(source, output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    with bpy.data.libraries.load(str(source)) as (_, requested):
        requested.collections = [NIGHTSTAND]
    collection = requested.collections[0]
    scene.collection.children.link(collection)
    parts = {obj.name: obj for obj in collection.all_objects}
    fascia = parts["床头柜_独立抽面"]
    width = fascia.dimensions.x
    for vertex in fascia.data.vertices:
        vertex.co.x *= .330 / width
    fascia.modifiers[0].width = .0018
    bpy.data.objects.remove(parts.pop("床头柜_抽屉缝内箱"), do_unlink=True)
    wood = fascia.active_material
    top = parts["床头柜_顶板"]
    top.modifiers[0].width = .0022
    shelf = parts["床头柜_下层板"]
    shelf_scale = .342 / shelf.dimensions.x
    for vertex in shelf.data.vertices:
        vertex.co.x *= shelf_scale
    felt = room_material("床头柜_压实浅棕毡垫", (.14, .118, .092), .80)
    feet = []
    for name, leg in parts.items():
        if "收分实木脚" not in name:
            continue
        for vertex in leg.data.vertices:
            vertex.co.z += .002
        feet.append(rounded_box("床头柜_独立毡垫", (leg.location.x, leg.location.y, .001),
                                (.030, .032, .002), .00055, felt))
    fixed, moving = drawer(wood)
    assembly = bpy.data.objects.new(DRAWER_AXIS, None)
    scene.collection.objects.link(assembly)
    assembly.empty_display_size = .034
    assembly.location = (0, DRAWER_FRONT, .366)
    moving.extend([fascia, *[obj for name, obj in parts.items() if "拉手" in name]])
    parent_parts(assembly, moving)
    for obj in [assembly, *fixed, *feet, *moving]:
        if collection not in obj.users_collection:
            for old in list(obj.users_collection):
                old.objects.unlink(obj)
            collection.objects.link(obj)
    bpy.context.view_layer.update()
    write_asset_package(collection, output)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    output = args.output.resolve()
    if output.name != NIGHTSTAND or output.is_relative_to(LIBRARY):
        parser.error("请在正式资产库之外指定 A112 候选目录")
    refine(args.source.resolve(), output)


if __name__ == "__main__":
    main()
