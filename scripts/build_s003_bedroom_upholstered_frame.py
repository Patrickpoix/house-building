"""制作独立软包床架，在原卧室核对新旧床品的承托与净空。"""

import argparse
from math import pi
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_a019_study import rounded_box
from build_s003_bedroom import BED, BEDDING, BEDROOM_FLOOR
from build_s003_bedroom_furnishings import CURTAIN, NIGHTSTAND
from build_s003_bedroom_linen_set import MATTRESS, trial as fit_linen
from build_s003_bedroom_low_nightstand import trial as fit_nightstand
from build_s003_kitchen_everyday import tube
from build_s003_living import LIBRARY, mesh_object, own_collection, room_material, write_asset_package
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import UP
from check_s003_counter_stool import room_parts
from refine_living_sofa_upholstery import cover, outline
from refine_reading_chair import interpolate_foam_profile
from render_s003_review import main as render
from texture_s003_plain_weave import TILE, plain_weave_materials


ASSET = "A307"
RAIL = "软包床_低位连续围边"
HEAD = "软包床_一体浅翼床头"
GLIDE = "软包床_宽脚掌保护垫"
SLAT = "床架_实木排骨条"
BEAM = "床架_中心托梁"
SEAT = "软包床_中心梁承托片"


def perimeter(cloth, thread):
    # 外侧滚圆、内侧直落，床垫底标高高于围边，方便铺床及更换床笠。
    profiles = (
        (.177, 1.563, 2.035, .083), (.180, 1.599, 2.071, .091),
        (.188, 1.625, 2.095, .096), (.207, 1.640, 2.111, .100),
        (.235, 1.645, 2.117, .103), (.263, 1.644, 2.116, .103),
        (.286, 1.638, 2.110, .101), (.304, 1.622, 2.094, .095),
        (.313, 1.602, 2.074, .085), (.316, 1.574, 2.046, .071),
        (.313, 1.545, 2.017, .045), (.302, 1.525, 1.992, .035),
        (.210, 1.509, 1.978, .028), (.181, 1.520, 1.984, .030),
    )
    shift = Vector((0, 1.057, 0))
    loops = [[point + shift for point in outline(w, d, r, z)] for z, w, d, r in profiles]
    count = len(loops[0])
    faces = []
    for row in range(len(loops)):
        a, b = row * count, ((row + 1) % len(loops)) * count
        for j in range(count):
            following = (j + 1) % count
            faces.append((a + j, a + following, b + following, b + j))
    shell = mesh_object(RAIL, [point for ring in loops for point in ring], faces, [cloth])
    uv = shell.data.uv_layers.new(name="裁片实际经纬")
    seam = loops[2]
    along = [0.0]
    for a, b in zip(seam, seam[1:] + seam[:1]):
        along.append(along[-1] + (b - a).length)
    across = [[0.0] * count]
    for a, b in zip(loops, loops[1:] + loops[:1]):
        across.append([s + (end - start).length for s, start, end in zip(across[-1], a, b)])
    for face in shell.data.polygons:
        row, j = divmod(face.index, count)
        k = (j + 1) % count
        face.use_smooth = True
        coords = ((along[j], across[row][j]), (along[j + 1], across[row][k]),
                  (along[j + 1], across[row + 1][k]), (along[j], across[row + 1][j]))
        for index, (u, v) in zip(face.loop_indices, coords):
            uv.data[index].uv = (u / TILE, v / TILE)
    return shell, tube("软包床_围边底侧拼缝", seam + seam[:1], .0011, thread, sides=8)


def headboard(cloth, thread):
    profile = (
        (-.032, 1.446, .434, .082), (-.031, 1.537, .480, .093),
        (-.025, 1.603, .517, .099), (-.012, 1.632, .537, .102),
        (.005, 1.640, .547, .105), (.022, 1.630, .543, .105),
        (.038, 1.598, .529, .104), (.051, 1.551, .508, .101),
        (.060, 1.436, .478, .097), (.065, 1.223, .417, .087),
    )

    def shape(point):
        x, y, z = point
        shoulder = (x / .82)**2
        # 顶部略后倾，左右两端轻微回抱。底边从床垫后方进入承重横架。
        return Vector((x * (1 + .026*y), y + .021*shoulder, z + .016*shoulder + .049*y))

    return cover(HEAD, interpolate_foam_profile(profile), 18, (0, .002, .566), -pi / 2,
                 cloth, thread, shape=shape, tile=TILE, follow_crown=True)


def structure(steel, rubber):
    with bpy.data.libraries.load(str(LIBRARY / BED / f"{BED}.blend"), link=False) as (source, target):
        prefixes = (SLAT, "床架_排骨条承台", BEAM, "床架_中心落地撑", "床架_中心撑可调底脚")
        target.objects = [name for name in source.objects if name.startswith(prefixes)]
    for obj in target.objects:
        bpy.context.scene.collection.objects.link(obj)
        yield obj

    for y in (.22, 1.90):
        yield rounded_box("软包床_内藏横向底架", (0, y, .195), (1.574, .052, .047), .0035, steel)
        for x in (-.578, .578):
            yield rounded_box("软包床_内收承重脚", (x, y, .094), (.064, .057, .179), .006, steel)
            yield rounded_box(GLIDE, (x, y, .004), (.061, .054, .008), .002, rubber)
    for side in (-1, 1):
        x = side * .763
        yield rounded_box("软包床_承台角钢", (x, 1.059, .268), (.030, 1.95, .035), .002, steel)
        yield rounded_box("软包床_床头入架托片", (side * .501, .039, .301), (.090, .049, .183), .003, steel)
    yield rounded_box("软包床_床头横梁", (0, .035, .247), (1.553, .045, .082), .004, steel)
    yield rounded_box("软包床_床尾横梁", (0, 2.076, .247), (1.534, .046, .082), .004, steel)
    for y in (.077, 2.051):
        yield rounded_box(SEAT, (0, y, .2365), (.085, .082, .006), .0015, steel)


def build(output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="a307-weave-", dir=output.parent) as scratch:
        cloth, = plain_weave_materials(Path(scratch), ASSET, "软包床", (
            ("烟砂灰精纺斜纹", (.335, .300, .270), (.394, .355, .314)),
        ), twill=True, map_label="精纺斜纹")
    thread = room_material("软包床_烟砂灰车线", (.254, .222, .196), .85)
    steel = room_material("软包床_石墨粉末涂层", (.093, .082, .070), .64, .08)
    rubber = room_material("软包床_止滑脚垫", (.064, .056, .048), .81)
    parts = [*perimeter(cloth, thread), *headboard(cloth, thread), *structure(steel, rubber)]
    for part in parts:
        if not part.name.startswith(SLAT):
            part.data.name = part.name
    write_asset_package(own_collection(ASSET, parts, Vector()), output)


def mesh_trees(root, graph):
    return {name: tree(mesh, pose, epsilon=0) for name, mesh, pose in room_parts(root, graph)}


def check_room():
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    bed, linen = (scene.objects[name] for name in (BED, BEDDING))
    parts, linen_parts = mesh_trees(bed, graph), mesh_trees(linen, graph)
    mattress, = [mesh for name, mesh in linen_parts.items() if name.startswith(MATTRESS)]
    floor = scene.objects[BEDROOM_FLOOR]
    ground = tree(geometry(floor.evaluated_get(graph)), floor.matrix_world)
    supports = []
    for name, mesh in parts.items():
        if not name.startswith(SLAT):
            continue
        # 排骨条逐条取局部中心，向上测量床垫底和床板顶的标高。
        obj = bed.instance_collection.objects[name]
        center = bed.matrix_world @ obj.location
        top = mesh.ray_cast(center + .06*UP, -UP, .08)[0]
        bottom = mattress.ray_cast(center - .012*UP, UP, .08)[0]
        if top is None or bottom is None:
            raise ValueError(f"{name} 未承托床垫")
        supports.append(abs(top.z - bottom.z))
    if not supports or max(supports) > .0003:
        raise ValueError(f"床垫与排骨条标高差 {max(supports, default=0)*1000:.3f} mm")
    for seat, crossbar in zip(
        (parts[SEAT], parts[SEAT + ".001"]),
        (parts["软包床_床头横梁"], parts["软包床_床尾横梁"]),
    ):
        if not seat.overlap(parts[BEAM]) or not seat.overlap(crossbar):
            raise ValueError("中心托梁端部与横架未接合")
    feet = []
    for name, mesh in parts.items():
        if not name.startswith((GLIDE, "床架_中心撑可调底脚")):
            continue
        obj = bed.instance_collection.objects[name]
        center = bed.matrix_world @ obj.location
        sole = mesh.ray_cast(center - .05*UP, UP, .10)[0]
        height = ground.ray_cast(center + .10*UP, -UP, .20)[0]
        if sole is None or height is None:
            raise ValueError(f"{name} 未落地")
        feet.append(abs(sole.z - height.z))
    if len(feet) != 5 or max(feet) > .0002:
        raise ValueError(f"落地五点误差 {feet}")
    for name in (RAIL, HEAD):
        if any(parts[name].overlap(mesh) for mesh in linen_parts.values()):
            collided = [piece for piece, mesh in linen_parts.items() if parts[name].overlap(mesh)]
            raise ValueError(f"{name} 与 {collided} 相交")
    for neighbor in (CURTAIN, NIGHTSTAND):
        other = mesh_trees(scene.objects[neighbor], graph)
        if any(parts[name].overlap(mesh) for name in (RAIL, HEAD) for mesh in other.values()):
            raise ValueError(f"床与 {neighbor} 相交")
    print(f"{len(supports)} 条排骨床板最大贴合误差 {max(supports)*1000:.3f} mm，"
          f"五脚最大落地误差 {max(feet)*1000:.3f} mm。床罩与床侧物件无相交。", flush=True)


def trial(path, linen=None, nightstand=None):
    with bpy.data.libraries.load(str(path), link=True) as (_, target):
        target.collections = [ASSET]
    bpy.context.scene.objects[BED].instance_collection = target.collections[0]
    if nightstand:
        fit_nightstand(nightstand, False)
    bpy.context.view_layer.update()
    check_room()
    if linen:
        fit_linen(linen)
        bpy.context.view_layer.update()
        check_room()


def main():
    parser = argparse.ArgumentParser()
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--candidate", type=Path)
    action.add_argument("--trial", type=Path)
    parser.add_argument("--linen", type=Path)
    parser.add_argument("--nightstand", type=Path)
    args, render_args = parser.parse_known_args(sys.argv[sys.argv.index("--") + 1:])
    if args.candidate:
        output = args.candidate.resolve()
        if output.name != ASSET or output.is_relative_to(LIBRARY) or args.linen or args.nightstand or render_args:
            parser.error(f"请在正式资产库之外指定 {ASSET} 输出目录")
        build(output)
        return
    trial(args.trial.resolve(), args.linen.resolve() if args.linen else None,
          args.nightstand.resolve() if args.nightstand else None)
    if render_args:
        sys.argv[sys.argv.index("--") + 1:] = render_args
        render()


if __name__ == "__main__":
    main()
