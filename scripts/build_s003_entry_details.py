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

from build_a019_study import rounded_box
from build_s001_whitebox import WALLS
from build_s003_bedroom import STAGES
from build_s003_bookshelf_study import board, drill, white_oak_material
from build_s003_cooktop import scene_camera
from build_s003_cooking_station import satin_steel
from build_s003_kitchen_everyday import tube
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, RENDERS, cylinder, mesh_object, own_collection, place_new, room_material, textile, upholstered, write_asset_package
from build_s003_reusable_openings import cut_mortise
from build_s003_sink_tap import turning

HOOKS, MEMO, KEYS, MAT, NOTEBOOK, MIRROR = (f"A{i}" for i in range(150, 156))
HOOK_X = (-.167, 0, .167)
RECEIVER_X = (-.208, .208)
RAIL_DEPTH = .020
HOOK_BASE_Z = .006
CAST_HOOK = "玄关挂钩_一体铸造黄铜钩"
OAK_RAIL = "玄关挂钩_实木背板"
RECEIVER = "玄关挂钩_暗装钢挂片"
RECEIVER_FASTENERS = ((-.0104, .0090), (.0104, -.0090))
HANGING_POSES = {
    "A164": ((HOOK_X[0] - .008, -.078, .01061), radians(5)),
    "A204": ((HOOK_X[2], -.083, -.00869), 0),
}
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


def hanging_pose(rail, asset):
    offset, angle = HANGING_POSES[asset]
    return rail.matrix_world @ Vector(offset), rail.matrix_world.to_euler().z + angle


def seat_hanging_objects(scene):
    rail = scene.objects[HOOKS]
    for asset in HANGING_POSES:
        item = scene.objects[asset]
        item.location, item.rotation_euler.z = hanging_pose(rail, asset)
    bpy.context.view_layer.update()


def message_board():
    wood, _ = white_oak_material("留言板_橡木窄框", "WoodUV")
    magnetic = room_material("留言板_暖灰哑光磁吸钢板", (0.23, 0.22, 0.19), 0.57, 0.33)
    paper = room_material("留言板_本色卡纸", (0.68, 0.57, 0.42), 0.83)
    envelope = room_material("留言板_浅色折口信封", (0.79, 0.74, 0.61), 0.82)
    pin = room_material("留言板_松针绿磁扣", (0.14, 0.21, 0.17), 0.42)
    parts = [board("留言板_漆面与钢背板", (0, -0.007, 0), (0.431, 0.014, 0.292), magnetic, 0, 0.12)]
    for sign in (-1, 1):
        parts.extend((
            board("留言板_侧框", (sign * 0.223, -0.011, 0), (0.015, 0.022, 0.322), wood, 2, 0),
            board("留言板_横框", (0, -0.011, sign * 0.153), (0.431, 0.022, 0.016), wood, 0, 0.19),
        ))
    for x, z, w, h, angle, material in ((-0.089, -0.005, 0.118, 0.146, -5, paper),
                                      (0.059, -0.026, 0.153, 0.094, 9, envelope)):
        note = rounded_box("留言板_随手夹存纸件", (x, -0.015, z), (w, 0.002, h), 0.0007, material)
        note.rotation_euler.y = radians(angle)
        pin_head = cylinder("留言板_夹纸磁扣", (x, -0.018, z + h * 0.33), 0.005, 0.008, pin)
        pin_head.rotation_euler.x = pi / 2
        parts.extend((note, pin_head))
    return parts


def keyring():
    nickel = satin_steel(KEYS)
    bow = room_material("钥匙_深绿护片", (0.067, 0.14, 0.12), 0.43)
    ring = tube("钥匙串_双圈卷制钢环", [(0.016 * cos(t), 0.016 * sin(t), 0.0012 + 0.0022 * t / (2 * tau))
               for t in (2 * tau * i / 100 for i in range(101))], 0.0009, nickel)
    parts = [ring]
    outline = [(-0.011, -0.0046), (0.024, -0.0046), (0.030, -0.0024), (0.026, 0.0031),
               (0.021, 0.0031), (0.019, 0.0014), (0.017, 0.0014), (0.015, 0.0048),
               (0.011, 0.0048), (0.009, 0.0025), (0.006, 0.0048), (-0.011, 0.0048)]
    for angle, height in ((-18, 0.001), (45, 0.004)):
        def rotate(x, y):
            return (0.023 + x * cos(radians(angle)) - y * sin(radians(angle)),
                    0.004 + x * sin(radians(angle)) + y * cos(radians(angle)))

        points = [(*rotate(x, y), height + z) for z in (0, 0.0016) for x, y in outline]
        size = len(outline)
        faces = [tuple(reversed(range(size))), tuple(range(size, 2 * size))]
        faces.extend((i, (i + 1) % size, (i + 1) % size + size, i + size) for i in range(size))
        blade = mesh_object("钥匙_带细台阶的胚片", points, faces, [nickel])
        uv = blade.data.uv_layers.new(name="钥匙金属UV")
        for loop in blade.data.loops:
            x, y = outline[loop.vertex_index % size]
            uv.data[loop.index].uv = ((x + 0.011) / 0.041, (y + 0.0046) / 0.0094)
        edge = blade.modifiers.new("胚片边缘倒圆", "BEVEL")
        edge.width = 0.00055
        edge.segments = 3
        center = rotate(-0.014, 0)
        eye = tube("钥匙_握片贯通眼", [(center[0] + 0.007 * cos(t), center[1] + 0.007 * sin(t), height + 0.002)
                   for t in (tau * i / 36 for i in range(37))], 0.002, bow)
        parts.extend((blade, eye))
    return parts

def doormat():
    center = textile("玄关落尘垫_苔褐粗织", (0.22, 0.19, 0.13))
    edge = textile("玄关落尘垫_深褐包缝", (0.095, 0.076, 0.052))
    backing = upholstered("玄关落尘垫_平织包边底", (0, 0, 0.004), (0.74, 0.45, 0.008), edge, 0.003, repeats=(3, 2))
    pile = upholstered("玄关落尘垫_中心短绒", (0, 0, 0.0075), (0.706, 0.416, 0.006),
                      center, 0.002, repeats=(5, 4))
    for material in (center, edge):
        for node in material.node_tree.nodes:
            if node.type == "NORMAL_MAP":
                node.inputs["Strength"].default_value = 0.68
    return [backing, pile]


def travel_journal():
    cover = textile("旅行手记_松针绿书布", (0.113, 0.205, 0.163))
    paper = room_material("旅行手记_暖白压页", (0.81, 0.75, 0.61), 0.82)
    fold = textile("旅行手记_棉线束边", (0.47, 0.36, 0.22))
    parts = [rounded_box("旅行手记_连续圆书脊", (-0.071, 0, 0.012), (0.019, 0.214, 0.024), 0.008, cover)]
    for z in (0.0015, 0.022):
        parts.append(rounded_box("旅行手记_硬纸布封", (0, 0, z), (0.156, 0.218, 0.003), 0.0012, cover))
    for row in range(12):
        z = 0.0037 + row * 0.00151
        seed_angle = 0.18 * sin(row * 1.83)
        section = rounded_box("旅行手记_分帖纸芯", (0.001, 0, z), (0.147, 0.208, 0.00164), 0.0004, paper)
        section.rotation_euler.z = radians(seed_angle)
        parts.append(section)
    parts.append(rounded_box("旅行手记_闭合橡筋带", (0.054, 0, 0.024), (0.009, 0.218, 0.0019), 0.0008, fold))
    return parts


def mirror():
    wood, _ = white_oak_material("玄关镜_白橡边与挂背", "WoodUV")
    silver = room_material("玄关镜_银膜镜面", (0.92, 0.95, 0.94), 0.025, 1)
    frame = board("玄关镜_连续楔形木框", (0, -0.016, 0), (0.394, 0.032, 0.758), wood, 2, 0.20)
    frame.modifiers[0].width = 0.014
    face = rounded_box("玄关镜_带边磨砂收口的镜片", (0, -0.032, 0), (0.365, 0.003, 0.727), 0.0013, silver)
    return [frame, face]


def shelf_top(instance, name, target_z):
    candidates = (part for part in instance.instance_collection.objects if name in part.name)
    levels = (max((instance.matrix_world @ part.matrix_world @ Vector(corner)).z for corner in part.bound_box)
              for part in candidates)
    return min(levels, key=lambda z: abs(z - target_z))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=STAGES / "breakfast/house.blend")
    parser.add_argument("--output", type=Path, default=STAGES / "entry-details/house.blend")
    parser.add_argument("--renders", type=Path, default=RENDERS)
    parser.add_argument("--views", nargs="+", choices=VIEWS, default=list(VIEWS))
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--hooks-candidate", type=Path, help="在正式库以外输出玄关三位挂钩候选")
    modes.add_argument("--reposition-hanging", action="store_true", help="更新正式玄关挂放位置")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.hooks_candidate:
        directory = args.hooks_candidate.resolve()
        if directory.name != HOOKS or directory.is_relative_to(LIBRARY):
            parser.error(f"请在正式资产库之外指定 {HOOKS} 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(HOOKS, entry_hooks(), (0, 0, 0)), directory)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output and not args.reposition_hanging:
        parser.error("输出工程需与输入工程分开")
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    if args.reposition_hanging:
        seat_hanging_objects(scene)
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
    place_new(NOTEBOOK, travel_journal(), (0.414, 9.33, shelf_top(shelf, "书架层板_", 1.43)), radians(-13))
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
