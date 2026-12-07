"""制作独立的细粒石英茶几，沿用原位桌面高度。"""

import argparse
from math import copysign, cos, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.geometry import interpolate_bezier

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_a019_study import rounded_box
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, own_collection, room_material, write_asset_package
from build_s003_quartz_surface import project_quartz_uv
from check_s001_door_sweep import tree
from check_s003_coffee_table_book import check_room as check_book_support
from check_s003_counter_stool import room_parts
from check_s003_remote_control import check_room as check_remote_support
from check_s003_stoneware_vase import check_room as check_vase_support
from check_s003_tea_bowl import check_room as check_bowl_support
from refine_living_coffee_table import ASSET as ORIGINAL, HEIGHT
from render_s003_review import main as render


ASSET = "A300"
TOP = "茶几_薄边细粒石英桌面"
PAD = "茶几_内藏静音脚垫"
TOP_BOTTOM = HEIGHT - .026
RUNNER_TOP = TOP_BOTTOM - .012
UP = Vector((0, 0, 1))


def quartz_slab():
    quartz_source = LIBRARY / "A186" / "A186.blend"
    with bpy.data.libraries.load(str(quartz_source), link=False) as (available, target):
        target.materials = [name for name in available.materials if name.startswith("石英石_暖象牙基质")]
    material, = target.materials
    angles = [tau * step / 160 for step in range(160)]
    shape = []
    for angle in angles:
        x, y = cos(angle), sin(angle)
        # 主轴两头采用不同收分，使近端更柔和，后端保留陈列面积。
        full = 1 + .044 * x - .021 * y
        shape.append((.384 * copysign(abs(x)**.84, x) * full, .340 * copysign(abs(y)**.84, y) * full))
    profiles = ((.961, TOP_BOTTOM), (.973, TOP_BOTTOM), (.983, TOP_BOTTOM + .003),
                (.996, TOP_BOTTOM + .009), (1, TOP_BOTTOM + .014), (1, HEIGHT - .004),
                (.998, HEIGHT - .0015), (.994, HEIGHT))
    rings = [[(x * scale, y * scale, z) for x, y in shape] for scale, z in profiles]
    slab = ring_surface(TOP, rings, [material], caps=(True, True))
    project_quartz_uv(slab)
    return slab


def runner(x, metal, rubber):
    floor, wide, shoulder = .0025, .165, .113
    nodes = (
        (Vector((x, -wide, floor)), Vector((x, -wide + .005, .068)),
         Vector((x, -.153, RUNNER_TOP - .083)), Vector((x, -.143, RUNNER_TOP - .024))),
        (Vector((x, -.143, RUNNER_TOP - .024)), Vector((x, -.140, RUNNER_TOP - .004)),
         Vector((x, -.128, RUNNER_TOP - .003)), Vector((x, -shoulder, RUNNER_TOP - .003))),
    )
    half = [point for segment in nodes for point in interpolate_bezier(*segment, 22)[:-1]]
    half.append(nodes[-1][-1])
    path = [*half, *(Vector((point.x, -point.y, point.z)) for point in reversed(half))]
    rings = []
    for i, point in enumerate(path):
        direction = (path[min(i + 1, len(path) - 1)] - path[max(0, i - 1)]).normalized()
        normal = Vector((0, direction.z, -direction.y)) * .003
        edge = Vector((.027 - .005 * point.z / RUNNER_TOP, 0, 0))
        rings.append([point - edge - normal, point + edge - normal, point + edge + normal, point - edge + normal])
    frame = ring_surface("茶几_连续折弯钢板桥架", rings, [metal], caps=(True, True))
    for face in frame.data.polygons:
        face.use_smooth = False
    bevel = frame.modifiers.new("折板外沿小倒圆", "BEVEL")
    bevel.width = .00115
    bevel.segments = 4
    bevel.limit_method = "ANGLE"
    frame.modifiers.new("板面法线", "WEIGHTED_NORMAL")
    pads = [rounded_box(PAD, (x, sign * wide, .002), (.046, .017, .004), .0014, rubber)
            for sign in (-1, 1)]
    return [frame, *pads]


def build(output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    metal = room_material("茶几_雾烟褐钢板", (.091, .066, .052), .405)
    rubber = room_material("茶几_深灰静音橡胶", (.034, .031, .028), .76)
    parts = [quartz_slab()]
    for x in (-.207, .207):
        parts.extend(runner(x, metal, rubber))
        parts.append(rounded_box("茶几_隐藏承托夹板", (x, 0, (TOP_BOTTOM + RUNNER_TOP) / 2),
                                 (.076, .228, TOP_BOTTOM - RUNNER_TOP + .001), .003, metal))
    write_asset_package(own_collection(ASSET, parts, (0, 0, 0)), output)


def trial(package):
    scene = bpy.context.scene
    table = scene.objects[ORIGINAL]
    with bpy.data.libraries.load(str(package), link=True) as (_, target):
        target.collections = [ASSET]
    table.instance_collection = target.collections[0]
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    rug = [tree(mesh, pose, epsilon=0) for _, mesh, pose in room_parts(scene.objects["living-rug"], graph)]
    gaps = []
    for name, _, world in room_parts(table, graph):
        if name.startswith(PAD):
            foot = world.translation - .002 * UP
            hits = [shape.ray_cast(foot + .015 * UP, -UP, .03)[0] for shape in rug]
            z = max(hit.z for hit in hits if hit is not None)
            gaps.append(foot.z - z)
    # 短绒受压后保持原桌高，脚垫需接触毯面且压量小于绒高。
    if len(gaps) != 4 or min(gaps) < -.003 or max(gaps) > .00025:
        raise ValueError(f"四脚与地毯高差 {[round(gap*1000, 3) for gap in gaps]} mm")
    print(f"A300 四脚相对毯面高差 {[round(gap*1000, 3) for gap in gaps]} mm。", flush=True)
    for asset, check in (("A103", check_bowl_support), ("A167", check_book_support),
                         ("A212", check_remote_support), ("A262", check_vase_support)):
        check(scene.objects[asset])


def main():
    parser = argparse.ArgumentParser()
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--candidate", type=Path)
    actions.add_argument("--trial", type=Path)
    args, render_args = parser.parse_known_args(sys.argv[sys.argv.index("--") + 1:])
    if args.trial:
        trial(args.trial.resolve())
        if render_args:
            sys.argv[sys.argv.index("--") + 1:] = render_args
            render()
        return
    output = args.candidate.resolve()
    if output.name != ASSET or output.is_relative_to(LIBRARY) or render_args:
        parser.error(f"请指定正式库外的 {ASSET} 目录")
    build(output)


if __name__ == "__main__":
    main()
