"""精修东侧分舱地柜的转角、独立抽箱及烤箱上方通风格栅。"""

import argparse
from math import pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_a019_study import rounded_box
from build_s003_bookshelf_study import board
from build_s003_cooking_station import CASE, OVEN, OVEN_SHELF_Z
from build_s003_counter_seating_and_doors import sill_section
from build_s003_living import LIBRARY, cylinder, room_material, write_asset_package
from build_s003_reusable_openings import hinge_knuckle, parent_parts


DRAWER_AXIS = "东柜_深抽滑动轴"
DOOR_AXIS = "东柜_平开门轴"
DRAWER_TRAVEL = .410
DOOR_TRAVEL = 94
FRONT_SHIFT = -.013


def volume(obj):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return tuple((min(p[i] for p in points), max(p[i] for p in points)) for i in range(3))


def ventilation(collection, stove, material):
    blank = next(obj for obj in collection.objects if obj.name.startswith("东柜_烤箱下收纳面"))
    side_panels = [volume(obj) for obj in collection.objects if obj.name.startswith("东柜_分舱侧板")]
    center = blank.location.y
    lo = max(box[1][1] for box in side_panels if box[1][1] < center)
    hi = min(box[1][0] for box in side_panels if box[1][0] > center)
    above = max(volume(obj)[2][1] for obj in stove.objects if obj.type == "MESH") + OVEN_SHELF_Z - .003
    top = max(box[2][1] for box in side_panels) - .001
    bottom = above + .004
    x, y = blank.location.x + .009, (lo + hi) / 2
    width, height = hi - lo - .003, top - bottom
    lip = .006
    if height < .026:
        raise ValueError("烤箱上方没有容纳通风格栅的空间")
    parts = [
        rounded_box("东柜_通风框上边", (x, y, top - lip / 2), (.019, width, lip), .0012, material),
        rounded_box("东柜_通风框下边", (x, y, bottom + lip / 2), (.019, width, lip), .0012, material),
    ]
    for sign in (-1, 1):
        parts.append(rounded_box("东柜_通风框折边端头", (x, y + sign * (width - .012) / 2, (top + bottom) / 2),
                                 (.022, .012, height - 2 * lip), .0011, material))
    for z in (bottom + lip, (bottom + top) / 2, top - lip):
        vane = rounded_box("东柜_通风格栅折斜叶片", (x + .002, y, z),
                           (.024, width - .022, .002), .00055, material)
        vane.rotation_euler.y = -.47
        parts.append(vane)
    return parts


def bridge_pull(template, front):
    _, y, z = template.location
    width = template.dimensions.y
    material = template.active_material
    x = volume(front)[0][0]
    parts = [rounded_box("东柜_深青铜桥式握杆", (x - .027, y, z), (.011, width, .016), .0022, material)]
    for sign in (-1, 1):
        parts.append(rounded_box("东柜_深青铜握杆支脚", (x - .0115, y + sign * (width / 2 - .011), z),
                                 (.023, .013, .013), .0017, material))
    bpy.data.objects.remove(template, do_unlink=True)
    return parts


def improve_drawer(index, front, old, metal):
    x, y, z = front.location
    moving = [obj for obj in old if abs(obj.location.y - y) < .290 and abs(obj.location.z - z) < .098]
    slides = [obj for obj in moving if obj.name.startswith("东柜_深抽侧轨")]
    sides = [obj for obj in moving if obj.name.startswith("东柜_深抽侧帮")]
    lower = next(obj for obj in moving if obj.name.startswith("东柜_深抽承重底"))
    grip = next(obj for obj in moving if obj.name.startswith("东柜_深抽拉手"))
    if len(slides) != 2 or len(sides) != 2:
        raise ValueError(f"第 {index} 只地柜抽屉缺少两侧结构")
    for slide in slides:
        moving.remove(slide)
        bpy.data.objects.remove(slide, do_unlink=True)
    moving.remove(grip)
    moving.extend(bridge_pull(grip, front))
    bounds = [volume(obj) for obj in sides]
    depth, width = sides[0].dimensions.x, lower.dimensions.y
    front_x = min(box[0][0] for box in bounds)
    bottom = volume(lower)[2][1]
    moving.append(rounded_box("东柜_独立抽箱内前板", (front_x + .008, y, bottom + .068),
                              (.016, width, .138), .00085, lower.active_material))
    for side in (-1, 1):
        outer = front.location.x + front.dimensions.x / 2
        front_clip = (front_x + outer) / 2
        moving.append(rounded_box("东柜_内藏前片挂码", (front_clip, y + side * (width / 2 - .038), z),
                                  (front_x - outer + .008, .034, .052), .0015, metal))
    fixed = []
    for sign in (-1, 1):
        outside = max(abs(edge - y) for box in bounds for edge in box[1])
        section_z = bottom + .028
        for target, label, length, points in (
                (fixed, "柜侧固定折轨", depth + .013,
                 ((.013, -.009), (.029, -.009), (.029, .010), (.013, .010),
                  (.013, .0082), (.027, .0082), (.027, -.0072), (.013, -.0072))),
                (moving, "抽侧滚珠滑芯", depth - .011,
                 ((.000, -.0047), (.018, -.0047), (.018, -.0028), (.002, -.0028),
                  (.002, .0058), (.000, .0058)))):
            profile = [(y + sign * (outside + dy), section_z + dz) for dy, dz in points]
            if sign < 0:
                profile.reverse()
            rail = sill_section(f"东柜_{label}", length, profile, metal)
            rail.location.x = lower.location.x
            rail.modifiers[0].width = .00027
            target.append(rail)
            if target is fixed:
                fixed.append(rounded_box("东柜_下轨柜侧压座",
                                         (rail.location.x, y + sign * (outside + .030), section_z),
                                         (length - .032, .005, .021), .0005, metal))
    axis = bpy.data.objects.new(f"{DRAWER_AXIS}_{index:02}", None)
    bpy.context.scene.collection.objects.link(axis)
    axis.location = (x, y, z)
    axis.empty_display_size = .045
    return [*fixed, parent_parts(axis, moving), *moving]


def fixed_hinge_leaf(x, y, z, anchor, material):
    # 轴端为窄舌，入木一端展开至侧板或盲板的安装座。
    narrow_lo, narrow_hi = y - .0055, y + .0055
    wide_lo, wide_hi = min(narrow_lo, anchor - .006), max(narrow_hi, anchor + .006)
    profile = ((x - .006, narrow_lo), (x + .025, narrow_lo), (x + .039, wide_lo), (x + .062, wide_lo),
               (x + .062, wide_hi), (x + .039, wide_hi), (x + .025, narrow_hi), (x - .006, narrow_hi))
    plate = sill_section("东柜_入木刀铰固定叶", .0015, profile, material)
    plate.rotation_euler = (0, -pi / 2, -pi / 2)
    plate.location.z = z
    plate.modifiers[0].width = .00021
    return plate


def improve_door(index, door, grip, metal, side, jamb):
    face = volume(door)
    x = face[0][0] - .0005
    y = door.location.y + side * (door.dimensions.y / 2 - .004)
    grip.location.y -= side * .126
    axis = bpy.data.objects.new(f"{DOOR_AXIS}_{index:02}", None)
    bpy.context.scene.collection.objects.link(axis)
    axis.location = (x, y, door.location.z)
    axis.empty_display_size = .038
    axis["开启方向"] = -side
    moving, fixed = [door, *bridge_pull(grip, door)], []
    for outward, height in zip((-1, 1), face[2], strict=True):
        leave = .0006
        moving_leaf = height + outward * (leave + .00065)
        fixed_leaf = height + outward * (.0021 + leave)
        moving.append(rounded_box("东柜_门端刀铰叶", (x + .013, y - side * .010, moving_leaf),
                                  (.0185, .029, .0013), .00029, metal))
        fixed.append(fixed_hinge_leaf(x, y, fixed_leaf, jamb, metal))
        low, high = sorted((height + outward * .0006, height + outward * .0019))
        moving.append(hinge_knuckle("东柜_门端轴套", x, y, low, high, .00425, metal))
        pin = height + outward * .0019
        fixed.append(cylinder("东柜_柜侧刀铰销", (x, y, pin), .00265, .0022, metal, vertices=32))
    return [*fixed, parent_parts(axis, moving), *moving]


def blind_corner(cabinet, access, fixed_panel, handle):
    # 洗碗机贴在端舱外，端舱通过南侧相邻门取物。
    fixed_panel.name = "东柜_转角固定盲板"
    bpy.data.objects.remove(handle, do_unlink=True)
    between = next(obj for obj in cabinet.objects if obj.name.startswith("东柜_分舱侧板")
                   and access.location.y < obj.location.y < fixed_panel.location.y)
    outer = [obj for obj in cabinet.objects if obj.name.startswith("东柜_分舱侧板")]
    south = max((volume(obj)[1][1] for obj in outer if obj.location.y < access.location.y))
    north = min((volume(obj)[1][0] for obj in outer if obj.location.y > fixed_panel.location.y))
    back = min(volume(obj)[0][0] for obj in cabinet.objects if obj.name.startswith("东柜_独立可拆背板"))
    divider = volume(between)
    oak = between.active_material
    parts, levels = [], []
    for prefix, label in (("东柜_底舱承板", "东柜_转角承重连底"), ("东柜_活动搁板", "东柜_转角通舱搁板")):
        panels = [min((obj for obj in cabinet.objects if obj.name.startswith(prefix)),
                      key=lambda obj: abs(obj.location.y - door.location.y)) for door in (access, fixed_panel)]
        if len(set(panels)) != 2 or any(abs(obj.location.y - door.location.y) > .010
                                       for obj, door in zip(panels, (access, fixed_panel), strict=True)):
            raise ValueError(f"转角两侧缺少对齐的{prefix}")
        boxes = [volume(obj) for obj in panels]
        front = min(box[0][0] for box in boxes)
        z = panels[0].location.z
        parts.append(board(label, ((front + back) / 2, (south + north) / 2, z),
                           (back - front, north - south - .001, panels[0].dimensions.z), oak, 1, .27))
        levels.append(boxes[0][2])
        for obj in panels:
            bpy.data.objects.remove(obj, do_unlink=True)
    brace_depth = .095
    for lower, upper in ((levels[0][1], levels[1][0]), (levels[1][1], divider[2][1])):
        parts.append(board("东柜_转角背侧承重立档",
                           (back - brace_depth / 2, between.location.y, (lower + upper) / 2),
                           (brace_depth, between.dimensions.y, upper - lower), oak, 2, .28))
    bpy.data.objects.remove(between, do_unlink=True)
    for side, limit in ((1, south), (-1, north)):
        for level in levels:
            parts.append(board("东柜_转角橡木承板托条", ((front + back) / 2, limit + side * .009, level[0] - .009),
                               (back - front - .042, .018, .018), oak, 0, .24))
    x_front = volume(fixed_panel)[0][1]
    width = north - divider[1][1]
    hinge_y = divider[1][1] + .010
    joint_faces = volume(access)[2]
    for z, reference in zip((.145, .841), joint_faces, strict=True):
        parts.append(board("东柜_盲板内侧连接横梁", (x_front + .020, north - width / 2, z),
                           (.040, width, .024), oak, 1, .23))
        mount_low = min(z, reference - .004)
        mount_high = max(z, reference + .004)
        parts.append(board("东柜_盲板刀铰安装座", (x_front + .021, hinge_y, (mount_low + mount_high) / 2),
                           (.042, .020, mount_high - mount_low), oak, 2, .28))
    return parts, hinge_y


def load_collection(path, name):
    with bpy.data.libraries.load(str(path.resolve()), link=False) as (_, loaded):
        loaded.collections = [name]
    collection = loaded.collections[0]
    bpy.context.scene.collection.children.link(collection)
    return collection


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=LIBRARY / CASE / f"{CASE}.blend")
    parser.add_argument("--oven", type=Path, default=LIBRARY / OVEN / f"{OVEN}.blend")
    parser.add_argument("--candidate", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    target = args.candidate.resolve()
    if target.name != CASE or target.is_relative_to(LIBRARY):
        parser.error(f"请在正式库之外指定 {CASE} 候选目录")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cabinet = load_collection(args.source, CASE)
    if any(obj.name.startswith(DOOR_AXIS) for obj in cabinet.objects):
        parser.error("来源需要是精修前的 A122 集合")
    oven = load_collection(args.oven, OVEN)
    bpy.context.view_layer.update()
    steel = room_material("东柜_拉丝锌镀层导轨", (.52, .55, .55), .31, .92)
    louvre = room_material("东柜_深灰细纹烤漆通风框", (.059, .067, .063), .41, .32)
    face_parts = ("东柜_齐平门板", "东柜_小门把手", "东柜_深抽面板", "东柜_深抽拉手", "东柜_烤箱下收纳面")
    for obj in cabinet.objects:
        if obj.name.startswith(face_parts):
            obj.location.x += FRONT_SHIFT
    bpy.context.view_layer.update()
    parts = ventilation(cabinet, oven, louvre)
    old = [obj.name for obj in cabinet.objects if obj.name.startswith("东柜_深抽")]
    fronts = sorted((cabinet.objects[name] for name in old if name.startswith("东柜_深抽面板")),
                    key=lambda obj: (obj.location.y, obj.location.z))
    for index, front in enumerate(fronts, 1):
        parts.extend(improve_drawer(index, front, [cabinet.objects[name] for name in old if name in cabinet.objects],
                                    steel))
    doors = sorted((obj for obj in cabinet.objects if obj.name.startswith("东柜_齐平门板")),
                   key=lambda obj: obj.location.y)
    grips = [obj for obj in cabinet.objects if obj.name.startswith("东柜_小门把手")]
    corner = doors[-1]
    handle = min(grips, key=lambda obj: abs(obj.location.y - corner.location.y))
    grips.remove(handle)
    corner_parts, corner_jamb = blind_corner(cabinet, doors[-2], corner, handle)
    parts.extend(corner_parts)
    jambs = [obj.location.y for obj in cabinet.objects if obj.name.startswith(("东柜_起侧封板", "东柜_分舱侧板"))]
    for index, door in enumerate(doors[:-1], 1):
        grip = min(grips, key=lambda obj: abs(obj.location.y - door.location.y))
        grips.remove(grip)
        side = -1 if index in (1, 3) else 1
        edge = door.location.y + side * door.dimensions.y / 2
        jamb = corner_jamb if door == doors[-2] else min(jambs, key=lambda center: abs(center - edge))
        parts.extend(improve_door(index, door, grip, steel, side, jamb))
    for obj in parts:
        if obj.name in cabinet.objects:
            continue
        cabinet.objects.link(obj)
        for collection in list(obj.users_collection):
            if collection != cabinet:
                collection.objects.unlink(obj)
    write_asset_package(cabinet, target)


if __name__ == "__main__":
    main()
