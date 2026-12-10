"""为玄关与起居安装可独立复用的日用品。"""

import argparse
from math import acos, cos, pi, radians, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.geometry import interpolate_bezier

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from build_s001_whitebox import WALLS
from build_s003_bedroom import STAGES
from build_s003_bookshelf_study import board, drill, white_oak_material
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_entry_journal import NOTEBOOK, travel_journal
from build_s003_entry_keyring import KEYS, keyring
from build_s003_entry_mat import MAT, doormat
from build_s003_entry_memo import MEMO, message_board
from build_s003_entry_mirror import MIRROR, mirror
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, RENDERS, cylinder, own_collection, place_new, room_material, write_asset_package
from build_s003_reusable_openings import cut_mortise
from build_s003_sink_tap import turning

HOOKS = "A150"
SLIM_HOOKS = "A318"
JOURNAL_SHELF_Y = 9.24
HOOK_X = (-.167, 0, .167)
RECEIVER_X = (-.208, .208)
RAIL_DEPTH = .020
HOOK_BASE_Z = .006
CAST_HOOK = "玄关挂钩_一体铸造黄铜钩"
OAK_RAIL = "玄关挂钩_实木背板"
METAL_RAIL = "玄关挂钩_弧端金属背轨"
METAL_HOOK = "玄关挂钩_渐细弯钩"
RECEIVER = "玄关挂钩_暗装钢挂片"
RECEIVER_FASTENERS = ((-.0104, .0090), (.0104, -.0090))
HANGING_POSES = {
    "A164": ((HOOK_X[0] - .008, -.078, .01061), radians(5)),
    "A204": ((HOOK_X[2], -.083, -.00869), 0),
}
# 钢挂架承托点沿用挂位中心，按回导后衣架钩和皮环的接触面校准高度。
SLIM_HANGING_HEIGHTS = {"A164": -.0175, "A204": .00575}
VIEWS = {
    "entry-arrival-interior": ((8.66, 0.64, 1.59), (7.84, 2.90, 1.10), 22),
    "entry-bench-and-hooks": ((8.87, 2.07, 1.44), (7.23, 2.92, 1.04), 29),
    "entry-drop-zone": ((8.66, 3.10, 1.19), (9.57, 3.47, 0.89), 46),
    "entry-bookshelf-journal": ((1.02, 9.02, 1.58), (0.39, 9.30, 1.435), 57),
    "entry-doormat": ((8.55, 1.70, 0.76), (8.70, 0.55, 0.08), 37),
}


def cast_entry_hook(index, x, brass):
    stations = (
        ((-.0239, HOOK_BASE_Z), (-.042, .006), (-.043, -.038), (-.063, -.038)),
        ((-.063, -.038), (-.083, -.038), (-.081, -.016), (-.077, -.002)),
        ((-.077, -.002), (-.076, .0015), (-.0744, .005), (-.074, .009)),
    )
    centers = [point for segment in stations for point in interpolate_bezier(
        *(Vector((x, y, z)) for y, z in segment), 22)[:-1]]
    centers.append(Vector((x, *stations[-1][-1])))
    angles = [tau * segment / 48 for segment in range(48)]
    rows = []
    for row, center in enumerate(centers):
        tangent = (centers[min(row + 1, len(centers) - 1)] - centers[max(row - 1, 0)]).normalized()
        flare = max(0, 1 - row / 20) ** 2
        tip = max(0, (row - 43) / 20)
        radius = .0056 + .0027 * flare + .0016 * sin(pi * tip / 2) ** 2
        normal = Vector((0, tangent.z, -tangent.y))
        rows.append([center + radius * (Vector((cos(a), 0, 0)) + normal * sin(a)) for a in angles])
    center = centers[-1]
    for step in range(1, 13):
        angle = pi * step / 26
        rows.append([center + .004 * sin(angle) * tangent + .0072 * cos(angle) *
                     (Vector((cos(a), 0, 0)) + normal * sin(a)) for a in angles])
    return ring_surface(f"{CAST_HOOK}_{index}", rows, [brass], caps=(True, True))


def entry_receiver(index, x, steel):
    part = cylinder(f"{RECEIVER}_{index}", (x, -.00115, 0), .018, .0023, steel, vertices=80)
    part.rotation_euler.x = pi / 2
    part.modifiers.clear()
    part.data.name = part.name
    head, neck = .0052, .0025
    opening_angle = acos(neck / head)
    outline = [(head * cos(a), -.007 + head * sin(a)) for a in
               (pi - opening_angle + (pi + 2 * opening_angle) * i / 48 for i in range(49))]
    outline.extend((neck * cos(a), .007 + neck * sin(a)) for a in (pi * i / 20 for i in range(21)))
    cutter = ring_surface("玄关挂片_钥匙孔刀具", [[(x + u, y, z) for u, z in outline] for y in (.002, -.004)],
                          [steel], caps=(True, True))
    cutters = [cutter]
    fasteners = []
    for number, (u, z) in enumerate(RECEIVER_FASTENERS, 1):
        center = x + u
        recess = cylinder("玄关挂片_沉头孔刀具", (center, -.0015, z), .00335, .0040, steel,
                          narrow=.0014, vertices=48)
        recess.rotation_euler.x = pi / 2
        recess.modifiers.clear()
        cutters.append(recess)
        screw = turning(f"玄关挂钩_钢挂片沉头螺钉_{index}_{number}", (
            (.0001, .00008), (.00285, .00008), (.00302, .00032), (.00154, .00220),
            (.00118, .00221), (.00118, .0105), (.0001, .0112)), steel, sides=56)
        screw.location = (center, 0, z)
        screw.rotation_euler.x = pi / 2
        bpy.ops.mesh.primitive_cube_add(size=1, location=(center, 0, z))
        slot = bpy.context.object
        slot.data.materials.append(steel)
        slot.scale = (.0064, .00105, .00065)
        slot.rotation_euler.y = (number - 1.5) * .44
        cut_mortise(screw, slot)
        fasteners.append(screw)
    for cutter in cutters:
        cut_mortise(part, cutter)
    edge = part.modifiers.new("冲切收边", "BEVEL")
    edge.width, edge.segments = .00015, 3
    part.modifiers.new("钢片平面法线", "WEIGHTED_NORMAL")
    return [part, *fasteners]


def entry_hooks():
    wood, _ = white_oak_material("玄关挂钩_白橡哑光清漆", "WoodUV")
    brass = room_material("玄关挂钩_缎面实心黄铜", (.58, .32, .119), .29, 1)
    steel = room_material("玄关挂钩_暗装镀镍钢", (.46, .47, .46), .32, 1)
    backing = board(OAK_RAIL, (0, -RAIL_DEPTH / 2, 0), (.525, RAIL_DEPTH, .081), wood, 0, .27)
    edge = backing.modifiers[0]
    edge.width, edge.segments = .003, 6
    holes = [((x, -.0002, 0), .0182, .0044) for x in RECEIVER_X]
    holes.extend(((x, -.019, HOOK_BASE_Z), .0051, .010) for x in HOOK_X)
    drill(backing, holes, (pi / 2, 0, 0), wood, sides=80)
    # 深腔只容纳墙钉头，挂片外缘与两枚沉头钉落在浅台阶上。
    drill(backing, [((x, -.004, -.0009), .0127, .009) for x in RECEIVER_X], (pi / 2, 0, 0), wood, sides=80)
    parts = [backing]
    for index, x in enumerate(RECEIVER_X, 1):
        parts.extend(entry_receiver(index, x, steel))
    for index, x in enumerate(HOOK_X, 1):
        base = turning(f"玄关挂钩_车削黄铜圆座_{index}", (
            (.0020, -.0058), (.0049, -.0058), (.0049, 0), (.0134, 0), (.0148, .00035),
            (.0152, .0010), (.0152, .0031), (.0147, .0040), (.0135, .0046), (.0020, .0046)), brass)
        base.location = (x, -RAIL_DEPTH, HOOK_BASE_Z)
        base.rotation_euler.x = pi / 2
        parts.extend((base, cast_entry_hook(index, x, brass)))
    bpy.context.view_layer.update()
    return parts


def slim_entry_hook(number, x, metal):
    # 宽根部过渡到适合衣架钩和皮环的窄槽，前端抬高以防滑脱。
    spans = (
        ((-.012, .010), (-.033, .010), (-.044, -.031), (-.064, -.031), (.016, .008), (.011, .006)),
        ((-.064, -.031), (-.085, -.031), (-.085, -.007), (-.078, .010), (.011, .006), (.009, .005)),
        ((-.078, .010), (-.077, .0124), (-.0755, .014), (-.075, .0148), (.009, .005), (.004, .0022)),
    )
    rows = []
    along_rail = Vector((1, 0, 0))
    for start, lead, tail, end, first, last in spans:
        start, lead, tail, end = (Vector((x, y, z)) for y, z in (start, lead, tail, end))
        centers = interpolate_bezier(start, lead, tail, end, 25)
        for station in range(1 if rows else 0, len(centers)):
            last_station = len(centers) - 1
            progress = station / last_station
            before = centers[max(station - 1, 0)]
            after = centers[min(station + 1, last_station)]
            toward_tip = (after - before).normalized()
            normal = toward_tip.cross(along_rail)
            width, thickness = Vector(first).lerp(Vector(last), progress)
            outline = rounded_rectangle(width, thickness, 0., thickness * .36, 7)
            rows.append([centers[station] + u * along_rail + v * normal for u, v, _ in outline])
    return ring_surface(f"{METAL_HOOK}_{number}", rows, [metal], caps=(True, True))


def slim_entry_hooks():
    powder = room_material("玄关挂钩_温石墨细砂涂层", (.069, .061, .054), .43, .21)
    enamel = room_material("玄关挂钩_暖锡半哑触面", (.092, .081, .071), .37, .22)
    steel = room_material("玄关挂钩_暗装镀镍钢", (.46, .47, .46), .32, 1)
    profile = ((.468, .044, 0., .020), (.478, .049, -.003, .022),
               (.480, .050, -.011, .023), (.476, .046, -.015, .022))
    rings = [[(x, y, z) for x, z, _ in rounded_rectangle(width, height, 0., radius, 16)]
             for width, height, y, radius in profile]
    rail = ring_surface(METAL_RAIL, rings, [powder], caps=(True, True))
    uv = rail.data.uv_layers.active
    for polygon in rail.data.polygons:
        if len(polygon.vertices) > 4:
            for loop in polygon.loop_indices:
                x, _, z = rail.data.vertices[rail.data.loops[loop].vertex_index].co
                uv.data[loop].uv = (.5 + x / .50, .5 + z / .055)
    mount = (pi / 2, 0, 0)
    drill(rail, [((x, -.0002, 0), .0182, .0044) for x in RECEIVER_X], mount, powder, sides=80)
    drill(rail, [((x, -.004, -.0009), .0127, .009) for x in RECEIVER_X], mount, powder, sides=80)
    parts = [rail]
    for number, x in enumerate(RECEIVER_X, 1):
        parts.extend(entry_receiver(number, x, steel))
    parts.extend(slim_entry_hook(number, x, enamel) for number, x in enumerate(HOOK_X, 1))
    return parts


def hanging_pose(rail, asset):
    offset, angle = HANGING_POSES[asset]
    point = Vector(offset)
    if rail.instance_collection and rail.instance_collection.name == SLIM_HOOKS:
        point.z += SLIM_HANGING_HEIGHTS[asset]
    return rail.matrix_world @ point, rail.matrix_world.to_euler().z + angle


def seat_hanging_objects(scene):
    rail = scene.objects[HOOKS]
    for asset in HANGING_POSES:
        item = scene.objects[asset]
        item.location, item.rotation_euler.z = hanging_pose(rail, asset)
    bpy.context.view_layer.update()


def shelf_top(instance, name, target_z):
    candidates = (part for part in instance.instance_collection.objects if name in part.name)
    levels = (max((instance.matrix_world @ part.matrix_world @ Vector(corner)).z for corner in part.bound_box)
              for part in candidates)
    return min(levels, key=lambda z: abs(z - target_z))


def contemporary_drop_zone(scene):
    from build_s003_entry_tote import TOTE
    from build_s003_entry_utility_items import UMBRELLA
    from build_s003_open_organizer import ASSET as ORGANIZER
    from build_s003_reading_and_hydration import BOTTLE
    from build_s003_storage import COAT

    cabinet = scene.objects[COAT]
    space = cabinet.matrix_world
    front = space.to_euler().z
    upper = shelf_top(cabinet, "可调搁板", 1.113)
    lower = shelf_top(cabinet, "可调搁板", .790)
    # 帆布袋和收纳盒分列上层，折叠伞横放在下层前沿，水瓶放在随手格后角。
    for asset, x, y, z, angle in (
        (TOTE, -.635, .041, upper, 0.),
        (ORGANIZER, -.318, -.0265, upper, 0.),
        (UMBRELLA, -.467, -.184, lower, pi / 2),
        (BOTTLE, -.689, .130, lower, -.16),
    ):
        obj = scene.objects[asset]
        collection = obj.instance_collection
        bottom = min((part.matrix_world @ Vector(corner)).z for part in collection.all_objects
                     if part.type == "MESH" for corner in part.bound_box)
        obj.location = space @ Vector((x, y, z - space.translation.z - bottom + collection.instance_offset.z))
        obj.rotation_euler.z = front + angle
    bpy.context.view_layer.update()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=STAGES / "breakfast/house.blend")
    parser.add_argument("--output", type=Path, default=STAGES / "entry-details/house.blend")
    parser.add_argument("--renders", type=Path, default=RENDERS)
    parser.add_argument("--views", nargs="+", choices=VIEWS, default=list(VIEWS))
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--hooks-candidate", type=Path, help="在正式库以外输出玄关三位挂钩候选")
    modes.add_argument("--slim-hooks-candidate", type=Path, help="在正式库以外输出弧端金属挂钩候选")
    modes.add_argument("--memo-candidate", type=Path, help="在正式库以外输出玄关磁吸留言板候选")
    modes.add_argument("--keyring-candidate", type=Path, help="在正式库以外输出玄关钥匙串候选")
    modes.add_argument("--mat-candidate", type=Path, help="在正式库以外输出玄关低绒垫候选")
    modes.add_argument("--journal-candidate", type=Path, help="在正式库以外输出布封手记候选")
    modes.add_argument("--mirror-candidate", type=Path, help="在正式库以外输出玄关挂镜候选")
    modes.add_argument("--reposition-journal", action="store_true", help="给旅行手记留出与相邻书本的净空")
    modes.add_argument("--reposition-hanging", action="store_true", help="更新正式玄关挂放位置")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    candidates = ((HOOKS, entry_hooks, args.hooks_candidate), (SLIM_HOOKS, slim_entry_hooks, args.slim_hooks_candidate),
                  (MEMO, message_board, args.memo_candidate),
                  (KEYS, keyring, args.keyring_candidate), (MAT, doormat, args.mat_candidate),
                  (NOTEBOOK, travel_journal, args.journal_candidate), (MIRROR, mirror, args.mirror_candidate))
    for asset, make, folder in candidates:
        if folder is None:
            continue
        directory = folder.resolve()
        if directory.name != asset or directory.is_relative_to(LIBRARY):
            parser.error(f"请在正式资产库之外指定 {asset} 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(asset, make(), (0, 0, 0)), directory)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output and not (args.reposition_hanging or args.reposition_journal):
        parser.error("输出工程需与输入工程分开")
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    if args.reposition_hanging or args.reposition_journal:
        if args.reposition_hanging:
            seat_hanging_objects(scene)
        else:
            scene.objects[NOTEBOOK].location.y = JOURNAL_SHELF_Y
        output.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
        return
    _, _, wall, _, _, thick, _ = next(spec for spec in WALLS if spec[0] == "bath_east")
    entry_face = wall + thick / 2
    place_new(HOOKS, entry_hooks(), (entry_face, 2.77, 1.37), pi / 2)
    place_new(MEMO, message_board(), (entry_face, 3.56, 1.46), pi / 2)
    _, _, _, _, _, _, south = next(spec for spec in WALLS if spec[0] == "south")
    left, right, _, _ = next(opening for opening in south if opening[2] == 0)
    place_new(MAT, doormat(), ((left + right) / 2, 0.553, 0))
    place_new(MIRROR, mirror(), (entry_face, 2.78, 1.99), pi / 2)
    cabinet = scene.objects["A119"]
    place_new(KEYS, keyring(), (9.53, 3.45, shelf_top(cabinet, "可调搁板", 0.79)), radians(-14))
    shelf = scene.objects["living-bookshelf"]
    place_new(NOTEBOOK, travel_journal(), (0.414, JOURNAL_SHELF_Y, shelf_top(shelf, "书架层板_", 1.43)), radians(-13))
    for name, view in VIEWS.items():
        scene_camera(scene, name, *view)
    scene.camera = scene.objects["entry-bench-and-hooks"]
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    args.renders.mkdir(parents=True, exist_ok=True)
    for name in args.views:
        scene.camera = scene.objects[name]
        scene.render.filepath = str(args.renders.resolve() / f"{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
