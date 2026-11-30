"""用双轨移门衣柜替换 S003 主卧储物体块。"""

import argparse
from math import cos, pi, sin
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_a019_study import rounded_box
from build_s003_bedroom import BEDROOM_FLOOR
from build_s003_bookshelf_study import board, white_oak_material
from build_s003_counter_seating_and_doors import sill_section
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import tube
from build_s003_reusable_openings import cut_mortise, parent_parts
from build_s003_living import LIBRARY, cylinder, own_collection, place_new, room_material, write_asset_package
from refine_living_bookshelf import grain, matched_veneer
from render_s003_review import setup_cycles


ASSET = "A110"
STAGES = ROOT / "stages/S003"
WIDTH = 1.730
HEIGHT = 2.245
DEPTH = 0.655
CASE_DEPTH = 0.580
CASE_CENTER = 0.042
SIDE = 0.024
DOOR_WIDTH = 0.862
DOOR_THICKNESS = 0.023
DOOR_BOTTOM, DOOR_TOP = 0.104, 2.183
DOOR_TRAVEL = 0.807
DOORS = (("左", -0.409, -0.322), ("右", 0.409, -0.274))
LOWER_SUPPORT_TOP, RUNNING_SURFACE = 0.0905, 0.0985
UPPER_GUIDE_BOTTOM, UPPER_SUPPORT_BOTTOM = 2.185, 2.1985
WHEEL_RADIUS, GUIDE_RADIUS = 0.011, 0.005
CARRIAGE_OFFSET = 0.350
VIEWS = {
    "bedroom-wardrobe": ((1.27, 3.67, 1.59), (3.28, 1.16, 1.24), 31),
    "wardrobe-detail": ((2.71, 2.74, 1.49), (3.23, 1.31, 1.12), 44),
}


def tracks(width, y, metal, *, prefix="衣柜", top=DOOR_TOP):
    # 承重凸轨在轮面下方，上轨开口朝下并捕捉竖轴导向轮。
    lower = ((-.010, LOWER_SUPPORT_TOP), (.010, LOWER_SUPPORT_TOP), (.010, .093),
             (.004, .093), (.003, .0975), (.002, RUNNING_SURFACE),
             (-.002, RUNNING_SURFACE), (-.003, .0975), (-.004, .093), (-.010, .093))
    upper = ((.008, UPPER_GUIDE_BOTTOM), (.008, UPPER_SUPPORT_BOTTOM),
             (-.008, UPPER_SUPPORT_BOTTOM), (-.008, UPPER_GUIDE_BOTTOM),
             (-.006, UPPER_GUIDE_BOTTOM), (-.006, 2.196), (.006, 2.196), (.006, UPPER_GUIDE_BOTTOM))
    result = []
    for label, section, shift in (("下轨_承重凸轨", lower, 0), ("上轨_开口导槽", upper, top - DOOR_TOP)):
        profile = [(y + dy, z + shift) for dy, z in section]
        rail = sill_section(f"{prefix}_{label}", width, profile, metal)
        rail.modifiers[0].width = .00025
        result.append(rail)
    return result


def door_carriages(prefix, x, y, leaf, steel, nylon, *, offset=CARRIAGE_OFFSET, top=DOOR_TOP):
    result = []
    wheel_z = RUNNING_SURFACE + WHEEL_RADIUS
    for sign in (-1, 1):
        center = x + sign * offset
        bpy.ops.mesh.primitive_cube_add(size=1, location=(center, y, .113))
        cutter = bpy.context.object
        cutter.dimensions = (.034, .015, .030)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        cutter.data.materials.append(leaf.active_material)
        cut_mortise(leaf, cutter)

        wheel = cylinder(prefix + "_尼龙承重轮", (center, y, wheel_z), WHEEL_RADIUS, .008, nylon)
        wheel.rotation_euler.x = pi / 2
        wheel.modifiers[0].width = .00065
        axle = cylinder(prefix + "_轮轴", (center, y, wheel_z), .0024, .0136, steel)
        axle.rotation_euler.x = pi / 2
        result.extend((wheel, axle, rounded_box(prefix + "_嵌装轮架顶座", (center, y, .1268),
                                               (.031, .014, .0024), .00045, steel)))
        for sign in (-1, 1):
            result.append(rounded_box(prefix + "_轮架轴耳", (center, y + sign * .00565, .1185),
                                      (.019, .0017, .0184), .00055, steel))

        result.extend((
            rounded_box(prefix + "_上导向轮底座", (center, y, top + .0006),
                        (.025, .010, .0016), .00035, steel),
            cylinder(prefix + "_上导向轴", (center, y, top + .005), .0020, .0095, steel),
            cylinder(prefix + "_尼龙防摆轮", (center, y, top + .00675), GUIDE_RADIUS, .0065, nylon),
        ))
    return result


def door_pull(prefix, x, y, anodized, steel):
    radius, half = .009, .148
    middle, extension = 1.14, y - .025
    points = [(x, y - DOOR_THICKNESS / 2, middle - half)]
    for k in range(13):
        angle = k * pi / 24
        points.append((x, extension + radius - radius * sin(angle), middle - half + radius - radius * cos(angle)))
    for k in range(13):
        angle = k * pi / 24
        points.append((x, extension + radius - radius * cos(angle), middle + half - radius + radius * sin(angle)))
    points.append((x, y - DOOR_THICKNESS / 2, middle + half))
    handle = tube(prefix + "_一体拉手", points, .005, anodized, sides=24)
    screws = []
    for z in (middle - half, middle + half):
        screw = cylinder(prefix + "_背面拉手紧固帽", (x, y + DOOR_THICKNESS / 2 + .0006, z), .0038, .0012, steel)
        screw.rotation_euler.x = pi / 2
        screws.append(screw)
    return [handle, *screws]


def controller_name(label):
    return f"衣柜_{label}移门_滑动轴"


def door_veneer(wood):
    with TemporaryDirectory(prefix="house-a110-veneer-") as scratch:
        directory = Path(scratch)
        face = matched_veneer(wood, directory / "wardrobe-matched-oak.png",
                              "移门衣柜_整幅顺拼白橡木皮", "移门整幅白橡 2K")
        shader = face.node_tree.nodes["Principled BSDF"]
        shader.inputs["Coat Weight"].default_value = 0.0
        normal = shader.inputs["Normal"].links[0].from_node
        normal.inputs["Strength"].default_value = .17
        color = shader.inputs["Base Color"].links[0].from_node.image
        color.pack()
        color.filepath = "//textures/wardrobe-matched-oak.png"

        node = shader.inputs["Roughness"].links[0].from_node
        width, height = node.image.size
        pixels = np.empty((width * height, 4), dtype=np.float32)
        node.image.pixels.foreach_get(pixels.ravel())
        # 大面采用同一层哑光清漆，早晚材只保留细微的粗糙度差异。
        pixels[:, :3] = .45 + .16 * pixels[:, :3]
        image = bpy.data.images.new("移门白橡清漆粗糙度 2K", width, height, alpha=False)
        image.colorspace_settings.name = "Non-Color"
        image.pixels.foreach_set(pixels.ravel())
        image.filepath_raw = str(directory / "wardrobe-lacquer-roughness.png")
        image.file_format = "PNG"
        image.save()
        image.pack()
        image.filepath = "//textures/wardrobe-lacquer-roughness.png"
        node.image = image
    return face


def wardrobe():
    wood, _ = white_oak_material("移门衣柜_白橡木皮", "WoodUV")
    face = door_veneer(wood)
    anodized = room_material("移门衣柜_暖灰阳极铝", (0.15, 0.13, 0.102), 0.4, 0.6)
    rail_metal = room_material("衣柜_挂杆拉丝镍", (0.36, 0.33, 0.28), 0.35, 0.68)
    steel = room_material("衣柜_五金镀镍钢", (0.36, 0.34, 0.30), 0.31, 0.86)
    nylon = room_material("衣柜_石墨色耐磨尼龙轮", (0.052, 0.047, 0.040), 0.43)
    rubber = room_material("衣柜_限位缓冲橡胶", (0.026, 0.023, 0.020), 0.67)
    parts = []

    def panel(name, position, size, grain=2, offset=0, material=wood):
        obj = board(name, position, size, material, grain, offset)
        parts.append(obj)
        return obj

    side_x = (WIDTH - SIDE) / 2
    inner = WIDTH - 2 * SIDE
    for side in (-1, 1):
        panel("衣柜_通高侧板", (side * side_x, -0.002, HEIGHT / 2),
              (SIDE, DEPTH + 0.012, HEIGHT), offset=0.22 * side)
    panel("衣柜_连续背板", (0, DEPTH / 2 - 0.010, HEIGHT / 2), (inner, 0.014, HEIGHT - 0.028), offset=0.4)
    panel("衣柜_顶板", (0, CASE_CENTER, HEIGHT - 0.014), (inner, CASE_DEPTH, 0.028), 0, 0.37)
    panel("衣柜_底板", (0, CASE_CENTER, 0.074), (inner, CASE_DEPTH, 0.028), 0, 0.53)
    panel("衣柜_后退踢脚", (0, -0.178, 0.032), (inner, 0.024, 0.064), 0, 0.3)
    panel("衣柜_下轨支撑裙板", (0, -0.278, (0.008 + 0.068) / 2),
          (inner, 0.024, 0.068 - 0.008), 0, 0.28)
    panel("衣柜_中隔板", (-0.094, 0.044, 1.157), (0.024, 0.538, 2.138), offset=0.56)
    left_center = (-inner / 2 - 0.106) / 2
    right_center = (inner / 2 - 0.082) / 2
    for index, z in enumerate((0.47, 0.86, 1.23, 1.58, 1.94)):
        panel("衣柜_叠放层板", (left_center, 0.048, z), (inner / 2 - 0.106, 0.526, 0.024), 0, 0.13 * index)
    bay_width = inner / 2 + 0.082
    for z in (0.338, 1.942):
        panel("衣柜_挂区隔板", (right_center, 0.048, z), (bay_width, 0.526, 0.024), 0, 0.35)
    hangbar = cylinder("衣柜_实心挂衣杆", (right_center, 0.039, 1.821), 0.014, bay_width, rail_metal)
    hangbar.rotation_euler.y = pi / 2
    parts.append(hangbar)
    for x in (right_center - bay_width / 2 + 0.009, right_center + bay_width / 2 - 0.009):
        collar = cylinder("衣柜_挂杆端座", (x, 0.039, 1.821), 0.025, 0.018, rail_metal)
        collar.rotation_euler.y = pi / 2
        parts.append(collar)

    panel("衣柜_上轨承板", (0, -0.291, 2.210), (inner, 0.100, 0.023), 0, 0.2)
    panel("衣柜_下轨承板", (0, -0.291, 0.079), (inner, 0.100, 0.023), 0, 0.2)
    for label, x, y in DOORS:
        parts.extend(tracks(inner, y, anodized))
        prefix = f"衣柜_{label}移门"
        leaf = board(f"{prefix}_面板", (x, y, (DOOR_BOTTOM + DOOR_TOP) / 2),
                     (DOOR_WIDTH, DOOR_THICKNESS, DOOR_TOP - DOOR_BOTTOM), face, 2, 0.0)
        grain(leaf, 2, 0.5, 1.8, 2.31)
        leaf.modifiers[0].width = .0010
        direction = 1 if label == "左" else -1
        moving = [leaf, *door_carriages(prefix, x, y, leaf, steel, nylon),
                  *door_pull(prefix, x - direction * .366, y, anodized, steel)]
        controller = bpy.data.objects.new(controller_name(label), None)
        bpy.context.scene.collection.objects.link(controller)
        controller.location = (x, y, DOOR_BOTTOM)
        controller.empty_display_size = .04
        parent_parts(controller, moving)
        parts.extend((controller, *moving))

        for side, end_x in ((-direction, x), (direction, x + direction * DOOR_TRAVEL)):
            edge = end_x + side * DOOR_WIDTH / 2
            stop_width = inner / 2 - side * edge
            for z in (.153, 2.126):
                parts.append(rounded_box("衣柜_导轨端部缓冲块", (edge + side * stop_width / 2, y, z),
                                         (stop_width, .014, .021), .00035, rubber))
    return parts


def render_glb_openings(render_dir, package, device):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(package))
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("衣柜回导检查")
    scene.world.color = (0.28, 0.28, 0.28)
    doors = {side: scene.objects[controller_name(side)] for side, _, _ in DOORS}
    for side, door in doors.items():
        meshes = {obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith(f"衣柜_{side}移门")}
        if door.type != "EMPTY" or not meshes or meshes != set(door.children):
            raise RuntimeError(f"GLB 移门部件未完整归入滑动轴：{side}")
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.001))
    for position, power, size in (((-2, -3.1, 3.3), 265, 2.9), ((1.9, -2, 2.5), 190, 2.5)):
        bpy.ops.object.light_add(type="AREA", location=position)
        light = bpy.context.object
        light.data.energy = power
        light.data.size = size
        light.rotation_euler = (Vector((0, 0, 1.2)) - light.location).to_track_quat("-Z", "Y").to_euler()
    camera = scene_camera(scene, "wardrobe-open", (-1.10, -4.6, 2.37), (0, 0, 1.10), 47)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 2.70
    scene.camera = camera
    setup_cycles(scene, device)
    scene.cycles.samples = 40
    scene.render.resolution_x, scene.render.resolution_y = (1080, 1200)
    for side, shift, view in ((None, 0, "wardrobe-closed-glb"),
                              ("左", DOOR_TRAVEL, "wardrobe-shelves-glb"),
                              ("右", -DOOR_TRAVEL, "wardrobe-hanging-glb")):
        if side:
            doors[side].location.x += shift
        scene.render.filepath = str(render_dir / f"{view}.png")
        bpy.ops.render.render(write_still=True)
        if side:
            doors[side].location.x -= shift

    # 将左门提离双轨，显露门底轮架和上导轮的安装关系。
    front = doors["左"]
    front.location.y -= .125
    front.location.z += .037
    scene.render.resolution_x, scene.render.resolution_y = (1400, 1040)
    for part, height, position in (("runner", .137, (.21, -.360, .088)),
                                    ("guide", 2.211, (.25, -.365, 2.286))):
        target = (-.059, -.390, height)
        bpy.ops.object.light_add(type="AREA", location=(.13, -.389, height + (.02 if part == "runner" else .11)))
        fill = bpy.context.object
        fill.data.energy, fill.data.size = (2.4, .09)
        fill.rotation_euler = (Vector(target) - fill.location).to_track_quat("-Z", "Y").to_euler()
        camera = scene_camera(scene, f"wardrobe-{part}", position, target, 46)
        camera.data.type = "ORTHO"
        camera.data.ortho_scale = .285
        scene.camera = camera
        scene.render.filepath = str(render_dir / f"wardrobe-{part}.png")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(fill, do_unlink=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=STAGES / "bedroom-bed/house.blend")
    parser.add_argument("--output", type=Path, default=STAGES / "bedroom-wardrobe/house.blend")
    parser.add_argument("--renders", type=Path, default=ROOT / "renders/S003")
    parser.add_argument("--wardrobe-candidate", type=Path, help="输出正式库之外的独立候选包")
    parser.add_argument("--review-glb", type=Path, help="复核指定 GLB 的两扇门")
    parser.add_argument("--preview-in-house", nargs=2, type=Path, metavar=("住宅", "候选包"))
    parser.add_argument("--device", choices=("CPU", "CUDA"), default="CPU")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.wardrobe_candidate:
        candidate = args.wardrobe_candidate.resolve()
        if candidate.is_relative_to(LIBRARY):
            parser.error("请在正式资产库之外输出候选")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        parts = wardrobe()
        bpy.context.view_layer.update()
        collection = own_collection(ASSET, parts, (0, 0, 0))
        write_asset_package(collection, candidate)
    if args.review_glb:
        render_dir = args.renders.resolve()
        render_dir.mkdir(parents=True, exist_ok=True)
        render_glb_openings(render_dir, args.review_glb.resolve(), args.device)
    if args.preview_in_house:
        source, package = (path.resolve() for path in args.preview_in_house)
        bpy.ops.wm.open_mainfile(filepath=str(source))
        scene = bpy.context.scene
        with bpy.data.libraries.load(str(package), link=True) as (_, target):
            target.collections = [ASSET]
        scene.objects[ASSET].instance_collection = target.collections[0]
        from render_s003_review import main as review
        sys.argv = ["blender", "--", *VIEWS, "--device", args.device, "--width", "1480", "--samples", "40",
                    "--focus-zone", "-3", "-4", "4.6", "4.6", "--output", str(args.renders.resolve()),
                    "--prefix", ""]
        review()
    if args.wardrobe_candidate or args.review_glb or args.preview_in_house:
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error("输出工程需与输入工程分开")

    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    old = scene.objects["STUDY_wardrobe"]
    origin = old.location.copy()
    origin.z = scene.objects[BEDROOM_FLOOR].data.vertices[0].co.z
    bpy.data.objects.remove(old, do_unlink=True)
    place_new(ASSET, wardrobe(), origin, -pi / 2)
    cameras = {name: scene_camera(scene, name, *view) for name, view in VIEWS.items()}
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)

    render_dir = args.renders.resolve()
    render_dir.mkdir(parents=True, exist_ok=True)
    for name, camera in cameras.items():
        scene.camera = camera
        scene.render.filepath = str(render_dir / f"{name}.png")
        bpy.ops.render.render(write_still=True)
    render_glb_openings(render_dir, LIBRARY / ASSET / f"{ASSET}.glb", args.device)


if __name__ == "__main__":
    main()
