"""从家政阶段接续通高家政柜和玄关衣帽柜。"""

import argparse
from math import pi
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from build_s001_whitebox import WALLS
from build_a019_study import rounded_box
from build_s003_bedroom import STAGES
from build_s003_bookshelf_study import board, drill, white_oak_material
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import rod
from build_s003_living import (
    LIBRARY, RENDERS, area_light, cylinder, own_collection, place_new, room_material, write_asset_package,
)
from build_s003_lived_in import ring_surface
from build_s003_reusable_openings import cut_mortise, hinge_knuckle, parent_parts
from build_s003_utility import FLOOR_TOP
from build_s003_wardrobe import DOOR_BOTTOM, DOOR_TOP, LOWER_SUPPORT_TOP, UPPER_SUPPORT_BOTTOM, door_carriages, tracks
from refine_living_bookshelf import grain, matched_veneer


UTILITY = "A118"
COAT = "A119"
COAT_SIZE = 1.724, .541, 2.290
COAT_DOORS = (("衣帽区左", -92), ("衣帽区右", 92), ("鞋区", -92), ("上柜", -92))
COAT_SHOE_LEVELS = (.310, .550)
SIDE = 0.022
PLINTH = 0.086
SHELF = 0.021
UTILITY_SIZE = 1.180, .598, 2.320
UTILITY_DOOR_TOP = 2.261
UTILITY_DOORS = (("层板区", -.277, -.318), ("长柄区", .277, -.273))
UTILITY_TRAVEL = .554
UTILITY_DOOR_WIDTH, UTILITY_DOOR_THICKNESS = .568, .022
SHELF_ROW_ORIGIN = .232
SHELF_PITCH = .032
VIEWS = {
    "utility-storage": ((5.54, 3.87, 1.52), (6.54, 3.21, 1.12), 19),
    "entry-storage": ((7.97, 1.40, 1.55), (9.34, 3.07, 1.23), 24),
    "entry-key-shelf": ((8.45, 3.48, 1.43), (9.47, 3.46, 1.28), 39),
}


def utility_axis(label):
    return f"家政高柜_{label}移门滑动轴"


def coat_axis(label):
    return f"玄关衣帽柜_{label}偏置转轴"


def coat_pivots(label, leaf, edge, handed, front, bottom, top, surface, steel):
    x = edge + handed * .009
    y = front + .006
    axis = bpy.data.objects.new(coat_axis(label), None)
    axis.location = (x, y, (bottom + top) / 2)
    axis.empty_display_size = .035
    bpy.context.scene.collection.objects.link(axis)
    moving, fixed = [], []
    for direction, z in ((-1, bottom), (1, top)):
        # 转轴靠近门前缘，偏置刀铰从门顶、门底入槽，门面无外露页片。
        seat_z = z - direction * .0012
        moving.append(hinge_knuckle("玄关衣帽柜_嵌入轴衬", x, y, seat_z - .0016, seat_z + .0016,
                                    .0056, steel))
        drill(leaf, [((x, y, z - direction * .0025), .0057, .008)], (0, 0, 0), surface)
        flange_z = z + direction * .0034
        arm = rounded_box("玄关衣帽柜_偏置刀铰固定叶", (x, y + .032, flange_z),
                          (.014, .076, .0032), .0007, steel)
        pin = cylinder("玄关衣帽柜_刀铰轴芯", (x, y, z + direction * .0002), .0027, .0083, steel, vertices=32)
        fixed.extend((arm, pin))
        for shift in (.049, .062):
            fixed.append(cylinder("玄关衣帽柜_刀铰沉头固定件", (x, y + shift, flange_z - direction * .0015),
                                  .0027, .0011, steel, vertices=24))
    return axis, moving, fixed


def shoe_liner(x, z, width, material):
    depth = .401
    bends = ((.011, 0, .019), (.004, .0012, .022), (.001, .005, .024), (0, .0125, .024),
             (.001, .015, .023), (.003, .015, .022), (.004, .0125, .021), (.005, .006, .020),
             (.008, .003, .018), (.013, .0013, .017))
    contours = [list(rounded_rectangle(width - inset * 2, depth - inset * 2, rise, radius, 14))
                for inset, rise, radius in bends]
    liner = ring_surface("玄关衣帽柜_可拆冲压搪瓷鞋盘", contours, [material], caps=(True, True))
    liner.location = (x, -.002, z)
    return liner


def utility_sliding_doors(parts, panel, width, paint, steel, metal):
    nylon = room_material("家政高柜_石墨色尼龙轮", (.045, .051, .046), .42)
    lower = LOWER_SUPPORT_TOP
    upper = UPPER_SUPPORT_BOTTOM + UTILITY_DOOR_TOP - DOOR_TOP
    panel("下轨承板", (0, -.289, lower - .011), (width, .086, .022), grain=0)
    panel("上轨承板", (0, -.289, (upper + 2.298) / 2), (width, .086, 2.298 - upper), grain=0)
    for label, x, y in UTILITY_DOORS:
        parts.extend(tracks(width, y, metal, prefix="家政高柜", top=UTILITY_DOOR_TOP))
        prefix = f"家政高柜_{label}移门"
        leaf = panel(f"{label}移门_面板", (x, y, (DOOR_BOTTOM + UTILITY_DOOR_TOP) / 2),
                     (UTILITY_DOOR_WIDTH, UTILITY_DOOR_THICKNESS, UTILITY_DOOR_TOP - DOOR_BOTTOM), paint)
        leaf.modifiers[0].width = .0012
        grip = x + (-.225 if x < 0 else .225)
        front = y - UTILITY_DOOR_THICKNESS / 2
        # 盲槽和齐平沉杯使后轨的门能完整通过前门。
        cut_mortise(leaf, rounded_box(f"{prefix}_扣手刀具", (grip, front + .002, 1.055),
                                     (.031, .025, .139), .007, paint))
        cup = rounded_box(f"{prefix}_冲压扣手杯", (grip, front + .007, 1.055),
                          (.032, .014, .140), .006, metal)
        cut_mortise(cup, rounded_box(f"{prefix}_杯内刀具", (grip, front + .003, 1.055),
                                    (.025, .015, .128), .005, metal))
        parts.append(cup)
        rollers = door_carriages(prefix, x, y, leaf, steel, nylon, offset=.225, top=UTILITY_DOOR_TOP)
        axis = bpy.data.objects.new(utility_axis(label), None)
        axis.location = (x, y, DOOR_BOTTOM)
        axis.empty_display_size = .04
        bpy.context.scene.collection.objects.link(axis)
        parts.extend((parent_parts(axis, [leaf, cup, *rollers]), *rollers))
        for end in (-1, 1):
            edge = abs(x) + UTILITY_DOOR_WIDTH / 2
            stop = width / 2 - edge
            for z in (.154, 2.223):
                parts.append(rounded_box("家政高柜_导轨端部缓冲块", (end * (edge + stop / 2), y, z),
                                         (stop, .014, .020), .0003, nylon))


def cabinet(prefix, width, depth, height, is_coat):
    oak, _ = white_oak_material(f"{prefix}_白橡木皮", "WoodUV")
    paint = room_material(f"{prefix}_苔灰涂层", (0.225, 0.258, 0.220), 0.47)
    backing = room_material(f"{prefix}_后背米灰", (0.52, 0.498, 0.439), 0.66)
    metal = room_material(f"{prefix}_深锡五金", (0.154, 0.163, 0.139), 0.31, 0.72)
    parts = []
    local_front = -depth / 2
    inside_depth = depth - 0.044
    full_width = width - 2 * SIDE

    def panel(name, pos, size, mat=oak, grain=2):
        obj = board(f"{prefix}_{name}", pos, size, mat, grain, sum(pos) * 0.28)
        parts.append(obj)
        return obj

    face_extension = 0 if is_coat else .033
    case_sides = [panel("通高侧板", (sign * (width - SIDE) / 2, -face_extension / 2, height / 2),
                        (SIDE, depth + face_extension, height)) for sign in (-1, 1)]
    panel("后侧封板", (0, depth / 2 - 0.008, height / 2), (full_width, 0.016, height - 0.021), backing)
    panel_inset = 0 if is_coat else .033
    top_front = local_front - face_extension
    top_back = inside_depth / 2
    panel("顶板", (0, (top_front + top_back) / 2, height - SIDE / 2),
          (full_width, top_back - top_front, SIDE), grain=0)
    panel("底板", (0, panel_inset / 2, PLINTH + SHELF / 2), (full_width, inside_depth - panel_inset, SHELF), grain=0)
    panel("内缩踢脚", (0, local_front + 0.076, PLINTH / 2), (full_width, 0.022, PLINTH), paint, 0)
    split = -0.17 if is_coat else 0
    partition_top, partition_bottom = height - SIDE, PLINTH + SHELF
    partition_front = local_front if is_coat else -inside_depth / 2 + panel_inset
    partition = panel("内隔板", (split, (partition_front + top_back) / 2, (partition_bottom + partition_top) / 2),
                      (SIDE, top_back - partition_front, partition_top - partition_bottom), grain=2)

    left_edge, right_edge = -full_width / 2, full_width / 2
    left_span = (left_edge, split - SIDE / 2)
    right_span = (split + SIDE / 2, right_edge)

    def shelf(span, z):
        lo, hi = span
        front = .033 if is_coat else .047
        length = depth - front - 0.020
        clearance = 0 if is_coat else .005
        panel("可调搁板", ((lo + hi) / 2, local_front + front + length / 2, z),
              (hi - lo - clearance, length, SHELF), oak, 0)

    def coat_door(span, bottom, top, opens_left, mat, label):
        lo, hi = span
        thickness = 0.022
        mid_height = (bottom + top) / 2
        door_y = local_front - thickness / 2 - 0.002
        leaf = panel(f"{label}门板", ((lo + hi) / 2, door_y, mid_height),
                     (hi - lo - 0.004, thickness, top - bottom - 0.004), mat)
        if mat != paint:
            grain(leaf, 2, .31, 1.42, 2.25)
        handed = 1 if opens_left else -1
        edge = lo + .002 if opens_left else hi - .002
        axis, moving, fixed = coat_pivots(label, leaf, edge, handed, door_y - thickness / 2,
                                         bottom + .002, top - .002, mat, steel)
        grip_x = hi - 0.041 if opens_left else lo + 0.041
        grip_z = min(max(1.040, bottom + 0.105), top - 0.105)
        face_y = door_y - thickness / 2
        grip = tube(f"{prefix}_{label}一体弯管拉手", [(grip_x, face_y + inset, grip_z + z)
                    for z, inset in ((-.059, 0), (-.059, -.010), (-.054, -.014), (-.043, -.014),
                                     (.043, -.014), (.054, -.014), (.059, -.010), (.059, 0))],
                    .0045, metal, 24)
        parts.extend((parent_parts(axis, [leaf, grip, *moving]), grip, *moving, *fixed))

    if is_coat:
        steel = room_material(f"{prefix}_拉丝浅锡轴套", (.44, .41, .35), .32, .85)
        with TemporaryDirectory(prefix="house-a119-veneer-") as scratch:
            face = matched_veneer(oak, Path(scratch) / "entry-matched-oak.png", f"{prefix}_通高顺拼白橡",
                                  "玄关门面整幅白橡 2K")
            for node in face.node_tree.nodes:
                if node.type == "TEX_IMAGE":
                    node.image.pack()
        for z in (*COAT_SHOE_LEVELS, .78, 1.102, 1.78, 2.01):
            shelf(left_span, z)
        enamel = room_material(f"{prefix}_鞋盘苔灰搪瓷", (.15, .179, .149), .32)
        for z in (PLINTH + SHELF, *(level + SHELF / 2 for level in COAT_SHOE_LEVELS)):
            parts.append(shoe_liner(sum(left_span) / 2, z, left_span[1] - left_span[0] - .054, enamel))
        for z in (0.33, 1.925):
            shelf(right_span, z)
        c = (right_span[0] + right_span[1]) / 2
        rod_length = right_span[1] - right_span[0] - .012
        rail = cylinder(f"{prefix}_挂衣杆", (c, 0.022, 1.813), 0.0125, rod_length, metal, vertices=64)
        rail.rotation_euler.y = pi / 2
        parts.append(rail)
        for x in (right_span[0] + .006, right_span[1] - .006):
            socket = cylinder(f"{prefix}_挂杆独立承插件", (x, .022, 1.813), .021, .012, steel, vertices=48)
            socket.rotation_euler.y = pi / 2
            parts.append(socket)
        middle = sum(right_span) / 2
        coat_door((right_span[0], middle), PLINTH + 0.024, height - .025, True, face, "衣帽区左")
        coat_door((middle, right_span[1]), PLINTH + 0.024, height - .025, False, face, "衣帽区右")
        coat_door(left_span, PLINTH + 0.024, 0.789, True, paint, "鞋区")
        coat_door(left_span, 1.785, height - 0.025, True, paint, "上柜")
        panel("随手格木饰背板", ((left_span[0] + left_span[1]) / 2, depth / 2 - 0.022, 1.287),
              (left_span[1] - left_span[0], 0.012, 0.990))
    else:
        steel = room_material(f"{prefix}_镀锌装配件", (0.49, 0.51, 0.50), 0.30, 1.0)
        cleat_y = depth / 2 - .026
        panel("防倾承力木梁", (0, cleat_y, height - .054), (full_width, .020, .064), grain=0)
        for x in (-width * .30, width * .30):
            for z in (height - .038, height - .068):
                head = cylinder("家政高柜_防倾穿墙螺栓头", (x, cleat_y - .010, z), .006, .003, steel)
                head.rotation_euler.x = pi / 2
                parts.append(head)
        rows = (local_front + .076, depth / 2 - .070)
        nominal_levels = ((.410, .720, 1.010, 1.280, 1.550, 1.880), (1.910,))
        shelf_drop = SHELF / 2 + .00245
        for span, boards, nominal in zip((left_span, right_span),
                                         ((case_sides[0], partition), (partition, case_sides[1])),
                                         nominal_levels, strict=True):
            pins = [SHELF_ROW_ORIGIN + round((z - shelf_drop - SHELF_ROW_ORIGIN) / SHELF_PITCH) * SHELF_PITCH
                    for z in nominal]
            for z in pins:
                shelf(span, z + shelf_drop)
            first, last = (round((z - SHELF_ROW_ORIGIN) / SHELF_PITCH) for z in (pins[0], pins[-1]))
            shelf_levels = [SHELF_ROW_ORIGIN + n * SHELF_PITCH for n in range(first - 3, last + 4)]
            for side_panel, x, inward in zip(boards, span, (1, -1), strict=True):
                drill(side_panel, [((x - inward * .0035, y, z), .0026, .014)
                                  for z in shelf_levels for y in rows], (0, pi / 2, 0), oak)
                for y in rows:
                    for z in pins:
                        parts.append(rod("家政高柜_层板承重销", (x - inward * .0075, y, z),
                                         (x + inward * .012, y, z), .00245, steel))
        panel("清洁长柄夹安装板", ((right_span[0] + right_span[1]) / 2, depth / 2 - 0.029, 1.48),
              (right_span[1] - right_span[0] - 0.054, 0.018, 0.057), metal, 0)
        rubber = room_material(f"{prefix}_握持弹性包胶", (0.13, 0.15, 0.14), .66)
        for x in (right_span[0] + 0.15, right_span[1] - 0.15):
            panel("清洁长柄夹固定座", (x, depth / 2 - .043, 1.48), (.063, .018, .038), metal)
            for side in (-1, 1):
                points = [(x + side * spread, depth / 2 - offset, 1.48)
                          for spread, offset in ((.019, .047), (.025, .054), (.023, .068),
                                                 (.018, .079), (.021, .091))]
                parts.append(tube("家政高柜_开口弹性夹爪", points, .004, steel, 16))
                parts.append(tube("家政高柜_夹爪压垫", points[-3:], .006, rubber, 16))
        utility_sliding_doors(parts, panel, full_width, paint, steel, metal)
    return parts


def add_storage(source, output):
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    walls = {name: (fixed, thickness) for name, _, fixed, _, _, thickness, _ in WALLS}
    utility_east = walls["bath_east"][0] - walls["bath_east"][1] / 2
    coat_east = walls["east"][0] - walls["east"][1] / 2
    for asset, prefix, placeholder, wall_x, width, depth, height, floor in (
        (UTILITY, "家政高柜", "STUDY_utility_storage", utility_east, *UTILITY_SIZE, FLOOR_TOP),
        (COAT, "玄关衣帽柜", "STUDY_entry_storage", coat_east, *COAT_SIZE, 0.0),
    ):
        old = scene.objects[placeholder]
        center = old.location.y
        if asset == UTILITY:
            center = (walls["bath_north"][0] + walls["utility_north"][0]) / 2
        bpy.data.objects.remove(old, do_unlink=True)
        place_new(asset, cabinet(prefix, width, depth, height, asset == COAT),
                  Vector((wall_x - depth / 2 - 0.008, center, floor)), -pi / 2)

    linen = room_material("玄关_乳白磨砂导光", (0.89, 0.83, 0.69), 0.68)
    shade_shader = linen.node_tree.nodes.get("Principled BSDF")
    shade_shader.inputs["Emission Color"].default_value = (1.0, 0.78, 0.55, 1.0)
    shade_shader.inputs["Emission Strength"].default_value = 1.8
    metal = room_material("玄关_吸顶灯暖锡", (0.46, 0.42, 0.34), 0.46, 0.37)
    for x, y, watts in ((8.58, 1.18, 43), (8.52, 3.10, 40)):
        cylinder("玄关_吸顶灯安装座", (x, y, 2.970), 0.132, 0.055, metal)
        cylinder("玄关_吸顶灯乳白罩", (x, y, 2.943), 0.122, 0.020, linen)
        area_light("玄关_暖白吸顶灯", (x, y, 2.925), (x, y, 0), watts, 0.36, (1.0, 0.88, 0.76))

    for name, view in VIEWS.items():
        scene_camera(scene, name, *view)
    scene.camera = scene.objects["entry-storage"]
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


def render_glb(asset, render_dir):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(LIBRARY / asset / f"{asset}.glb"))
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("储物柜回导照明")
    scene.world.color = (0.27, 0.27, 0.27)
    # 回导检查中移开封闭门板及拉手，显露层板、隔板和挂杆。
    for obj in scene.objects:
        if any(f"_{part}" in obj.name for part in ("层板区", "长柄区", "衣帽区", "鞋区", "上柜")):
            obj.hide_render = True
    area_light("储物柜回导主光", (1.3, -3.6, 3.0), (0, 0, 1.23), 240, 2.55, (1.0, 0.97, 0.93))
    area_light("储物柜回导侧光", (-2.8, -0.5, 2.0), (0, 0, 1.20), 110, 1.8, (1, 1, 1))
    camera = scene_camera(scene, "storage-cutaway", (2.10, -4.2, 2.55), (0, 0, 1.15), 45)
    camera.data.type, camera.data.ortho_scale = "ORTHO", 2.64
    scene.camera = camera
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = (900, 1060)
    name = "utility-storage-glb" if asset == UTILITY else "entry-storage-glb"
    scene.render.filepath = str(render_dir / f"{name}.png")
    bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=STAGES / "utility-folding/house.blend")
    parser.add_argument("--output", type=Path, default=STAGES / "utility-and-entry-storage/house.blend")
    parser.add_argument("--renders", type=Path, default=RENDERS)
    parser.add_argument("--candidate", type=Path, help="在正式库之外独立输出 A118 或 A119")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.candidate:
        output = args.candidate.resolve()
        assets = {UTILITY: ("家政高柜", UTILITY_SIZE, False), COAT: ("玄关衣帽柜", COAT_SIZE, True)}
        if output.name not in assets or output.is_relative_to(LIBRARY):
            parser.error("请在正式资产库之外指定 A118 或 A119 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        prefix, size, is_coat = assets[output.name]
        parts = cabinet(prefix, *size, is_coat)
        bpy.context.view_layer.update()
        write_asset_package(own_collection(output.name, parts, (0, 0, 0)), output)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error("输出工程需与输入工程分开")
    add_storage(source, output)
    scene = bpy.context.scene
    args.renders.mkdir(parents=True, exist_ok=True)
    for name in VIEWS:
        scene.camera = scene.objects[name]
        scene.render.filepath = str(args.renders.resolve() / f"{name}.png")
        bpy.ops.render.render(write_still=True)
    for asset in (UTILITY, COAT):
        render_glb(asset, args.renders.resolve())


if __name__ == "__main__":
    main()
