"""制作 A302 薄弧软包餐椅，并在四席原位试装。"""

import argparse
from math import pi
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_bookshelf_study import board
from build_s003_dining import CHAIR, align_chairs
from build_s003_dining_linear_pendant import trial as fit_pendant
from build_s003_living import LIBRARY, own_collection, room_material, write_asset_package
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_dining_chair import PAD, check_room
from refine_living_sofa_upholstery import cover
from refine_reading_chair import bent_rail, interpolate_foam_profile
from render_s003_review import main as render
from texture_s003_plain_weave import TILE, plain_weave_materials


ASSET = "A302"
SEAT = "弧背餐椅_滚弧坐面"
BACK = "弧背餐椅_浅翼腰背"
PAN = "弧背餐椅_成型座盘"


def seat_shape(point):
    x, y, z = point
    return Vector((x * (1 - .17 * max(0, y / .208)), y,
                   z - .012 * max(0, -y / .212)**3 + .012 * (x / .232)**2))


def back_shape(point):
    x, y, z = point
    wing = (x / .228)**2
    return Vector((x, y - .043 * wing, z - .021 * wing + .012 * (y / .125) * wing))


def upholstery(cloth, thread):
    seat = (
        (0, .342, .322, .043), (.005, .412, .378, .061), (.014, .449, .410, .076),
        (.022, .462, .424, .082), (.032, .461, .423, .084), (.041, .442, .402, .087),
        (.049, .390, .352, .086), (.053, .278, .261, .066), (.054, .075, .073, .024),
    )
    back = (
        (-.015, .075, .049, .018), (-.014, .202, .109, .039), (-.013, .330, .157, .055),
        (-.011, .412, .184, .067), (-.006, .453, .198, .073), (.001, .456, .200, .074),
        (.007, .447, .195, .071), (.014, .410, .178, .069), (.018, .316, .146, .060),
        (.020, .186, .096, .044), (.021, .061, .043, .015),
    )
    yield from cover(SEAT, interpolate_foam_profile(seat), 6, (0, -.014, .407), 0,
                     cloth, thread, shape=seat_shape, tile=TILE, follow_crown=True)
    yield from cover(BACK, interpolate_foam_profile(back), 15, (0, .194, .681), pi / 2 - .158,
                     cloth, thread, shape=back_shape, tile=TILE, follow_crown=True)


def frame(steel, glide):
    shank, rail = (.018, .022), (.021, .028)
    for sign, side in ((-1, "左"), (1, "右")):
        def point(x, y, z):
            return sign*x, y, z

        front = point(.209, -.197, .003)
        rear = point(.214, .225, .003)
        front_spans = (
            (front, point(.203, -.184, .122), point(.193, -.166, .237),
             point(.187, -.159, .350), shank, rail, 22),
            (point(.187, -.159, .350), point(.186, -.157, .382), point(.185, -.142, .406),
             point(.184, -.109, .409), rail, rail, 18),
            (point(.184, -.109, .409), point(.182, -.043, .415), point(.180, .074, .407),
             point(.178, .166, .400), rail, rail, 20),
        )
        rear_spans = (
            (rear, point(.202, .207, .105), point(.187, .181, .262),
             point(.178, .166, .400), shank, rail, 22),
            # 背柱在坐面上方转入包套背侧，避免金属露在肩背接触面。
            (point(.178, .166, .400), point(.174, .159, .459), point(.172, .198, .525),
             point(.173, .212, .578), rail, (.020, .023), 22),
            (point(.173, .212, .578), point(.174, .224, .623), point(.176, .228, .673),
             point(.177, .227, .694), (.020, .023), (.018, .018), 18),
        )
        yield bent_rail(f"弧背餐椅_{side}前脚连弯座轨", front_spans, steel, Vector((1, 0, 0)), 0)
        yield bent_rail(f"弧背餐椅_{side}后脚连背柱", rear_spans, steel, Vector((1, 0, 0)), 0)
        for x, y, _ in (front, rear):
            pad = board(PAD, (x, y, .00165), (.017, .020, .0033), glide, 2, 0)
            pad.modifiers[0].width = .0012
            yield pad
    for name, y, z in (("前横撑", -.110, .407), ("后横撑", .153, .399)):
        brace = board(f"弧背餐椅_{name}", (0, y, z), (.367, .028, .020), steel, 0, 0)
        brace.modifiers[0].width = .003
        yield brace


def build(output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="a302-weave-", dir=output.parent) as scratch:
        cloth, = plain_weave_materials(Path(scratch), ASSET, "弧背餐椅", (
            ("暖砾灰双染精纺", (.371, .337, .297), (.429, .393, .350)),
        ))
    thread = room_material("弧背餐椅_内退暖灰包缝", (.305, .277, .250), .82)
    steel = room_material("弧背餐椅_暖石墨粉末涂钢", (.052, .047, .041), .38, .08)
    glide = room_material("弧背餐椅_软质静音脚垫", (.034, .029, .024), .82)
    pan = board(PAN, (0, -.016, .410), (.390, .350, .016), steel, 0, 0)
    pan.modifiers[0].width = .007
    objects = [pan, *upholstery(cloth, thread), *frame(steel, glide)]
    write_asset_package(own_collection(ASSET, objects, Vector()), output)


def check_product(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    graph = bpy.context.evaluated_depsgraph_get()
    parts = {part.name: tree(geometry(part.evaluated_get(graph)), part.matrix_world)
             for part in bpy.context.scene.objects if part.type == "MESH"}
    for first, second in ((SEAT, PAN), (SEAT, SEAT + "_同色滚边"), (BACK, BACK + "_同色滚边"),
                          (PAN, "弧背餐椅_前横撑"), (PAN, "弧背餐椅_后横撑")):
        if not parts[first].overlap(parts[second]):
            raise ValueError(f"{first} 未贴合 {second}")
    for side in ("左", "右"):
        post = parts[f"弧背餐椅_{side}后脚连背柱"]
        rail = parts[f"弧背餐椅_{side}前脚连弯座轨"]
        if not post.overlap(parts[BACK]) or not post.overlap(rail):
            raise ValueError(f"{side}侧承架未闭合或靠背悬离")
        x = -.176 if side == "左" else .176
        for z in (.59, .62, .65, .68):
            front = Vector((x, -.26, z))
            direction = Vector((0, 1, 0))
            fabric = parts[BACK].ray_cast(front, direction, .60)[0]
            steel = post.ray_cast(front, direction, .60)[0]
            if fabric is None or steel is None or fabric.y >= steel.y:
                raise ValueError(f"{side}侧背柱穿出人体接触面，检查标高 {z:.2f} m")
    print("双侧承架和靠背、坐面和两条承托路线均接合，两个裁片均贴合滚边。", flush=True)


def trial(path):
    roots = linked_asset_roots(CHAIR, None)
    with bpy.data.libraries.load(str(path), link=True) as (_, target):
        target.collections = [ASSET]
    for chair in roots:
        chair.instance_collection = target.collections[0]
    bpy.context.view_layer.update()
    align_chairs(roots)
    check_room(roots, bpy.context.evaluated_depsgraph_get())


def main():
    parser = argparse.ArgumentParser()
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--candidate", type=Path)
    action.add_argument("--glb", type=Path)
    action.add_argument("--trial", type=Path)
    parser.add_argument("--pendant", type=Path)
    args, render_args = parser.parse_known_args(sys.argv[sys.argv.index("--") + 1:])
    if args.trial:
        trial(args.trial.resolve())
        if args.pendant:
            fit_pendant(args.pendant.resolve(), False)
        if render_args:
            sys.argv[sys.argv.index("--") + 1:] = render_args
            render()
    elif args.glb:
        check_product(args.glb.resolve())
    else:
        output = args.candidate.resolve()
        if output.name != ASSET or output.is_relative_to(LIBRARY) or args.pendant or render_args:
            parser.error(f"请指定正式库外的 {ASSET} 目录")
        build(output)


if __name__ == "__main__":
    main()
