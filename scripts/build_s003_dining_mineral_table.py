"""制作 A303 双翼矿物面餐桌，复用原桌位置与台面标高。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_a019_study import rounded_box
from build_s003_dining import CHAIR, TABLE, TABLETOP, TABLETOP_HEIGHT, align_table
from build_s003_dining_arc_chair import trial as fit_chairs
from build_s003_dining_linear_pendant import trial as fit_pendant
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, own_collection, room_material, write_asset_package
from build_s003_quartz_surface import library_quartz_finish, project_quartz_uv
from build_s003_table_setting import MAT
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_dining_chair import check_room
from check_s003_dining_table import check_feet
from check_s003_placemat import check_table
from refine_living_sofa_upholstery import outline
from refine_reading_chair import bent_rail
from render_s003_review import main as render


ASSET = "A303"
UNDERSIDE = TABLETOP_HEIGHT - .026
PAD = "餐桌_耐压毡脚"
BEAM = "双翼餐桌_桌下中央抗弯梁"


def slab():
    # 下缘退坡，边面从正视只露一条窄石线，上沿保留四席餐垫的承托面积。
    profile = (
        (1.650, .810, .057, UNDERSIDE), (1.667, .827, .065, UNDERSIDE + .003),
        (1.700, .860, .078, UNDERSIDE + .010), (1.716, .876, .085, UNDERSIDE + .015),
        (1.720, .880, .087, UNDERSIDE + .019), (1.720, .880, .087, TABLETOP_HEIGHT - .003),
        (1.717, .877, .086, TABLETOP_HEIGHT - .001), (1.713, .873, .084, TABLETOP_HEIGHT),
    )
    part = ring_surface(TABLETOP, [outline(w, d, r, z) for w, d, r, z in profile],
                        [library_quartz_finish()], caps=(True, True))
    project_quartz_uv(part)
    return part


def supports(metal, glide):
    for sign_x, side in ((-1, "左"), (1, "右")):
        cap_x = sign_x * .617
        shoe = rounded_box(f"双翼餐桌_{side}端肩座", (cap_x, 0, UNDERSIDE - .013),
                           (.106, .279, .030), .013, metal)
        yield shoe
        for sign_y, flank in ((-1, "前"), (1, "后")):
            def point(x, y, z):
                return sign_x * x, sign_y * y, z

            foot = point(.700, .290, .003)
            spans = (
                (foot, point(.686, .257, .171), point(.662, .229, .323),
                 point(.648, .199, .485), (.041, .023), (.061, .033), 32),
                (point(.648, .199, .485), point(.638, .178, .598), point(.623, .127, .652),
                 point(.618, .090, UNDERSIDE - .012), (.061, .033), (.074, .049), 20),
            )
            yield bent_rail(f"双翼餐桌_{side}{flank}渐厚弧脚", spans, metal, Vector((1, 0, 0)), 0)
            yield rounded_box(PAD, (foot[0], foot[1], .00165), (.039, .022, .0033), .0015, glide)
    yield rounded_box(BEAM, (0, 0, UNDERSIDE - .017), (1.248, .070, .032), .005, metal)


def build(output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    metal = room_material("双翼餐桌_雾岩灰压铸合金", (.113, .103, .091), .42, .22)
    glide = room_material("双翼餐桌_烟灰压实毡", (.046, .041, .037), .88)
    write_asset_package(own_collection(ASSET, [slab(), *supports(metal, glide)], Vector()), output)


def check_product(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    graph = bpy.context.evaluated_depsgraph_get()
    parts = {part.name: tree(geometry(part.evaluated_get(graph)), part.matrix_world)
             for part in bpy.context.scene.objects if part.type == "MESH"}
    for side in ("左", "右"):
        shoe = parts[f"双翼餐桌_{side}端肩座"]
        if not shoe.overlap(parts[TABLETOP]) or not shoe.overlap(parts[BEAM]):
            raise ValueError(f"{side}端肩座未接入桌面和抗弯梁")
        for flank in ("前", "后"):
            if not shoe.overlap(parts[f"双翼餐桌_{side}{flank}渐厚弧脚"]):
                raise ValueError(f"{side}{flank}弧脚未接入端肩座")
    print("四翼、双肩座、抗弯梁和台面均接合。", flush=True)


def trial(path, chair, light):
    table, = linked_asset_roots(TABLE, None)
    with bpy.data.libraries.load(str(path), link=True) as (_, target):
        target.collections = [ASSET]
    table.instance_collection = target.collections[0]
    bpy.context.view_layer.update()
    align_table(table)
    graph = bpy.context.evaluated_depsgraph_get()
    check_feet(table, graph)
    check_table(linked_asset_roots(MAT, None), graph)
    if chair:
        fit_chairs(chair.resolve())
    else:
        check_room(linked_asset_roots(CHAIR, None), graph)
    if light:
        fit_pendant(light.resolve(), False)


def main():
    parser = argparse.ArgumentParser()
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--candidate", type=Path)
    action.add_argument("--glb", type=Path)
    action.add_argument("--trial", type=Path)
    parser.add_argument("--chair", type=Path)
    parser.add_argument("--pendant", type=Path)
    args, render_args = parser.parse_known_args(sys.argv[sys.argv.index("--") + 1:])
    if args.trial:
        trial(args.trial.resolve(), args.chair, args.pendant)
        if render_args:
            sys.argv[sys.argv.index("--") + 1:] = render_args
            render()
    elif args.glb:
        check_product(args.glb.resolve())
    else:
        output = args.candidate.resolve()
        if output.name != ASSET or output.is_relative_to(LIBRARY) or args.chair or args.pendant or render_args:
            parser.error(f"请指定正式库外的 {ASSET} 目录")
        build(output)


if __name__ == "__main__":
    main()
