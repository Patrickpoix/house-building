"""制作 A305 暖石墨环架床头柜，在原柜位试装。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_a019_study import rounded_box
from build_s003_bedroom import BEDROOM_FLOOR
from build_s003_bedroom_furnishings import NIGHTSTAND, STAND_DEPTH, STAND_HEIGHT, STAND_WIDTH
from build_s003_bedroom_linen_set import trial as fit_linen
from build_s003_bookshelf_study import board, white_oak_material
from build_s003_dining import rounded_rectangle
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, own_collection, room_material, write_asset_package
from build_s003_quartz_surface import library_quartz_finish, project_quartz_uv
from build_s003_reusable_openings import parent_parts
from check_s003_nightstand import TABLE_OBJECTS, cabinet_meshes, check_motion
from refine_bedroom_nightstand import DRAWER_AXIS, DRAWER_TRAVEL
from render_s003_review import main as render


ASSET = "A305"
SHELF_HEIGHT = .148
FRAME_HEIGHT = STAND_HEIGHT - .019
FRAME_X = .178
PAD_HEIGHT = .003
PAD = "环架床头柜_独立毡垫"
TOP = "环架床头柜_矿物顶板"
SHELF = "环架床头柜_白橡下层板"


def top_slab():
    # 石面下缘向内退，边线与环架外角在三分之四视角互相呼应。
    profile = ((.012, .011, STAND_HEIGHT - .020), (.004, .015, STAND_HEIGHT - .016),
               (0., .017, STAND_HEIGHT - .011), (0., .017, STAND_HEIGHT - .002),
               (.002, .016, STAND_HEIGHT))
    rings = [list(rounded_rectangle(STAND_WIDTH - 2*inset, STAND_DEPTH - 2*inset, z, radius, 18))
             for inset, radius, z in profile]
    slab = ring_surface(TOP, rings, [library_quartz_finish()], caps=(True, True))
    project_quartz_uv(slab)
    return slab


def side_frame(side, metal, felt):
    x = side * FRAME_X
    height = FRAME_HEIGHT - PAD_HEIGHT
    depth = .324
    center_z = (PAD_HEIGHT + FRAME_HEIGHT) / 2
    # 闭合侧架只有一条连续围边，前后短毡垫避开圆角的腾空部分。
    rings = []
    for face, inset in ((-.010, .002), (-.008, 0.), (.008, 0.), (.010, .002),
                        (.010, .023), (.008, .025), (-.008, .025), (-.010, .023)):
        points = rounded_rectangle(depth - 2*inset, height - 2*inset, 0., .044 - inset, 16)
        rings.append([(x + face, y, z + center_z) for y, z, _ in points])
    yield ring_surface("环架床头柜_连续铝侧架", rings, [metal], closed_rows=True)
    for y in (-.090, .090):
        yield rounded_box(PAD, (x, y, PAD_HEIGHT / 2), (.018, .045, PAD_HEIGHT), .001, felt)


def drawer(wood, lacquer):
    controller = bpy.data.objects.new(DRAWER_AXIS, None)
    bpy.context.scene.collection.objects.link(controller)
    sides = [board("环架床头柜_抽屉侧板", (side * .142, -.006, .382), (.012, .269, .106), wood, 1, .17)
             for side in (-1, 1)]
    moving = [
        *sides,
        board("环架床头柜_嵌槽薄抽底", (0., -.006, .334), (.278, .268, .010), wood, 1, .25),
        board("环架床头柜_抽屉后板", (0., .125, .383), (.273, .012, .103), wood, 0, .32),
        board("环架床头柜_内抽前板", (0., -.128, .381), (.273, .018, .104), wood, 0, .05),
        rounded_box("环架床头柜_浅泥灰抽面", (0., -.159, .386), (.330, .024, .136), .006, lacquer),
        rounded_box("环架床头柜_抽面内返握边", (0., -.145, .323), (.242, .020, .020), .004, lacquer),
    ]
    parent_parts(controller, moving)
    return controller, *moving


def build(output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    wood, _ = white_oak_material("环架床头柜_自然白橡", "WoodUV")
    lacquer = room_material("环架床头柜_浅泥灰哑光涂层", (.343, .309, .267), .42)
    metal = room_material("环架床头柜_暖石墨压铸铝", (.084, .073, .061), .38, .46)
    felt = room_material("环架床头柜_同色毡垫", (.053, .048, .040), .84)
    parts = [
        top_slab(),
        board(SHELF, (0., .006, SHELF_HEIGHT - .009), (.342, .306, .018), wood, 0, .33),
        board("环架床头柜_抽屉藏背", (0., .145, .385), (.323, .014, .162), lacquer, 0, .0),
        rounded_box("环架床头柜_抽座内退底板", (0., .011, .321), (.335, .287, .011), .002, lacquer),
    ]
    for side in (-1, 1):
        parts.extend(side_frame(side, metal, felt))
        parts.append(rounded_box("环架床头柜_内置抽匣侧壁", (side * .159, .005, .389), (.015, .299, .166), .002, lacquer))
        parts.append(rounded_box("环架床头柜_抽侧承托滑条", (side * .149, -.005, .327), (.024, .242, .003), .0007, metal))
        # 抽屉伸出后，后端仍夹在上下滑条之间，避免箱体向前翻。
        parts.append(rounded_box("环架床头柜_抽侧上限位", (side * .149, -.005, .438), (.024, .242, .003), .0007, metal))
    parts.extend(drawer(wood, lacquer))
    write_asset_package(own_collection(ASSET, parts, Vector()), output)


def trial(path, opened):
    root = bpy.context.scene.objects[NIGHTSTAND]
    with bpy.data.libraries.load(str(path), link=not opened) as (_, target):
        target.collections = [ASSET]
    root.instance_collection = target.collections[0]
    bpy.context.view_layer.update()
    controller = root.instance_collection.objects[DRAWER_AXIS]
    moving, fixed, nearby = cabinet_meshes(root, controller)
    check_motion(moving, fixed, nearby)
    floor = bpy.context.scene.objects[BEDROOM_FLOOR]
    floor_z = max((floor.matrix_world @ v.co).z for v in floor.data.vertices)
    pads = [(root.matrix_world @ Vector((0., 0., box[2][0]))).z - floor_z
            for name, (box, _) in fixed.items() if name.startswith(PAD)]
    if len(pads) != 4 or max(map(abs, pads)) > .00001:
        raise ValueError(f"四只毡垫应落在木地板上，实测差 {pads}")
    print(f"四只毡垫最大落地误差 {max(map(abs, pads)) * 1000:.3f} mm", flush=True)
    for name, support in [*((item, TOP) for item in TABLE_OBJECTS), ("A288", SHELF)]:
        gap = min(box[2][0] for box, _, _ in nearby[name]) - fixed[support][0][2][1]
        if abs(gap) > .002:
            raise ValueError(f"{name} 距承托面 {gap * 1000:+.2f} mm")
        print(f"{name} 距承托面 {gap * 1000:+.2f} mm", flush=True)
    if opened:
        controller.location.y -= DRAWER_TRAVEL
        bpy.context.view_layer.update()


def main():
    parser = argparse.ArgumentParser()
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--candidate", type=Path)
    action.add_argument("--trial", type=Path)
    parser.add_argument("--open", action="store_true")
    parser.add_argument("--linen", type=Path, help="同时试装 A304 亚麻床品")
    args, render_args = parser.parse_known_args(sys.argv[sys.argv.index("--") + 1:])
    if args.trial:
        if args.linen:
            fit_linen(args.linen.resolve())
        trial(args.trial.resolve(), args.open)
        if render_args:
            sys.argv[sys.argv.index("--") + 1:] = render_args
            render()
        return
    output = args.candidate.resolve()
    if output.name != ASSET or output.is_relative_to(LIBRARY) or args.open or args.linen or render_args:
        parser.error(f"请指定正式库外的 {ASSET} 目录")
    build(output)


if __name__ == "__main__":
    main()
