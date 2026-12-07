"""制作 A299 独立炭灰阅读灯，并在 A245 原位验收与试装。"""

import argparse
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_a019_study import rounded_box
from build_s003_floor_study import OPEN_AREA_FLOOR, floor_contact_height
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, cylinder, own_collection, room_material, write_asset_package
from check_s001_door_sweep import geometry, tree
from check_s003_counter_stool import room_parts
from refine_living_floor_lamp import LAMP, LIGHT_NAME, power_inlet
from refine_living_sofa_upholstery import outline
from render_s003_review import main as render


ASSET = "A299"
AXIS = "阅读灯_灯头俯仰轴"
PADS = "阅读灯_防滑垫"
LENS = "阅读灯_微棱镜扩散片"
HEAD_HEIGHT = 1.276
HEAD_PIVOT = Vector((-.023, 0, 0))
HEAD_REACH = .025
LENS_CENTER = Vector((-.132 - HEAD_REACH, 0, .001))


def loft(name, sections, material, *, caps=(True, True)):
    rings = [[point + Vector((x, y, 0)) for point in outline(width, depth, radius, z)]
             for width, depth, radius, z, x, y in sections]
    return ring_surface(name, rings, [material], caps=caps)


def build(output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    charcoal = room_material("阅读灯_炭灰细粉末涂层", (.062, .056, .049), .44)
    collar = room_material("阅读灯_烟灰缎面阳极铝", (.16, .149, .131), .35, .82)
    rubber = room_material("阅读灯_深灰防滑弹性体", (.032, .028, .025), .72)
    diffuser = room_material("阅读灯_乳白聚碳酸酯", (.81, .765, .68), .33)
    diffuser.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = .12

    base_y = .029
    base = loft("阅读灯_低矮圆角配重底座", [
        (.252, .254, .032, .003, 0, base_y), (.269, .268, .039, .009, 0, base_y),
        (.270, .270, .040, .011, 0, base_y), (.270, .270, .040, .022, 0, base_y),
        (.267, .268, .039, .025, 0, base_y), (.259, .260, .035, .028, 0, base_y),
    ], charcoal)
    parts = [base, *power_inlet(base)]
    for x in (-.093, .093):
        for y in (base_y - .086, base_y + .086):
            parts.append(cylinder(PADS, (x, y, .0022), .013, .0044, rubber, vertices=56))
    parts.append(loft("阅读灯_微收分铝柱", [
        (.027, .021, .007, .024, 0, 0), (.027, .021, .007, .033, 0, 0),
        (.020, .018, .0064, .18, 0, 0), (.018, .016, .0064, HEAD_HEIGHT - .055, 0, 0),
        (.018, .016, .0064, HEAD_HEIGHT - .020, 0, 0),
    ], charcoal))
    pan = bpy.data.objects.new("阅读灯_水平转轴", None)
    bpy.context.collection.objects.link(pan)
    pan.location.z = HEAD_HEIGHT
    pan.rotation_euler.z = radians(130)
    pan.empty_display_size = .035
    neck = loft("阅读灯_立柱分体轴座", [
        (.021, .019, .007, -.021, 0, 0), (.021, .019, .007, -.017, 0, 0),
        (.020, .018, .007, -.010, 0, 0),
        (.023, .046, .008, -.006, 0, 0), (.025, .046, .008, .007, 0, 0),
        (.021, .044, .008, .010, 0, 0),
    ], charcoal)
    neck.parent = pan
    joints = []
    for sign in (-1, 1):
        cheek = rounded_box("阅读灯_轴叉侧耳", (-.013, sign * .021, 0), (.038, .006, .019), .0026, charcoal)
        cap = cylinder("阅读灯_齐平缎面轴帽", (-.023, sign * .0242, 0), .0062, .0012, collar, vertices=60)
        cap.rotation_euler.x = radians(90)
        cheek.parent = cap.parent = pan
        joints.extend((cheek, cap))

    axis = bpy.data.objects.new(AXIS, None)
    bpy.context.collection.objects.link(axis)
    axis.parent = pan
    axis.location = HEAD_PIVOT
    axis.rotation_euler.y = radians(36)
    axis.empty_display_type = "SINGLE_ARROW"
    axis.empty_display_size = .045
    # 截面由内顶向下收至遮光唇，再转过外壳圆角，扩散片独立坐在遮光唇内。
    head = loft("阅读灯_流线遮光铝壳", [
        (.168, .034, .016, .007, -.132, 0), (.170, .035, .017, .001, -.132, 0),
        (.173, .038, .018, -.003, -.132, 0), (.235, .052, .024, -.003, -.103, 0),
        (.243, .062, .029, .001, -.104, 0), (.244, .064, .031, .007, -.104, 0),
        (.238, .061, .030, .013, -.105, 0), (.222, .051, .024, .017, -.106, 0),
    ], charcoal)
    lens = loft(LENS, [
        (.166, .032, .015, .001, -.132, 0), (.169, .034, .016, .0022, -.132, 0),
        (.169, .034, .016, .004, -.132, 0),
    ], diffuser)
    button = cylinder("阅读灯_低凸顶置调光键", (-.061, 0, .017), .0058, .0026, collar, vertices=60)
    for part in (head, lens, button):
        part.location.x -= HEAD_REACH
        part.parent = axis
    knuckle = cylinder("阅读灯_灯头同色转节", (0, 0, .001), .012, .033, charcoal, vertices=72)
    knuckle.rotation_euler.x = radians(90)
    knuckle.parent = axis
    collection = own_collection(ASSET, [*parts, pan, neck, *joints, axis, knuckle, head, lens, button], (0, 0, 0))
    write_asset_package(collection, output)


def trial(package, lit):
    scene = bpy.context.scene
    lamp = scene.objects[LAMP]
    with bpy.data.libraries.load(str(package), link=not lit) as (_, target):
        target.collections = [ASSET]
    lamp.instance_collection = target.collections[0]
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    floor = scene.objects[OPEN_AREA_FLOOR].evaluated_get(depsgraph)
    parts = room_parts(lamp, depsgraph)
    feet = [min((world @ point for point in mesh[0]), key=lambda point: point.z)
            for name, mesh, world in parts if name.startswith(PADS)]
    gaps = [point.z - floor_contact_height(floor, point) for point in feet]
    if len(gaps) != 4 or max(map(abs, gaps)) > .00025:
        raise ValueError(f"A299 四只脚垫贴地误差 {gaps}")

    lamp_meshes = {name: tree(mesh, world, epsilon=0) for name, mesh, world in parts}
    chair_meshes = room_parts(scene.objects["reading-chair"], depsgraph)
    wall = scene.objects["wall_north.001"]
    wall_mesh = (wall.name, geometry(wall.evaluated_get(depsgraph)), wall.matrix_world)
    for name, mesh, world in [*chair_meshes, wall_mesh]:
        obstacle = tree(mesh, world, epsilon=0)
        collided = [part for part, shape in lamp_meshes.items() if shape.overlap(obstacle)]
        if collided:
            raise ValueError(f"{name} 与 {collided} 相交")
    print(f"A299 四脚最大贴地误差 {max(map(abs, gaps))*1000:.3f} mm，与阅读椅及北墙无相交。", flush=True)

    old_light = scene.objects[LIGHT_NAME]
    old_light.hide_render = True
    if not lit:
        return
    lens = lamp.instance_collection.objects[LENS]
    shader = lens.active_material.node_tree.nodes["Principled BSDF"]
    shader.inputs["Emission Color"].default_value = (1, .72, .48, 1)
    shader.inputs["Emission Strength"].default_value = 3
    lens_axis = lamp.instance_collection.objects[AXIS].matrix_world
    pose = lamp.matrix_world @ lens_axis
    for obj in scene.objects:
        if obj.type == "LIGHT":
            obj.hide_render = True
    for node in scene.world.node_tree.nodes:
        if node.type == "BACKGROUND":
            node.inputs["Strength"].default_value = .025
    data = bpy.data.lights.new("阅读灯_暖白定向光", "AREA")
    data.shape = "RECTANGLE"
    data.size = .161
    data.size_y = .030
    data.energy = 4.4
    data.spread = radians(78)
    data.use_temperature = True
    data.temperature = 3000
    source = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(source)
    source.matrix_world = pose
    source.location = pose @ (LENS_CENTER + Vector((0, 0, -.006)))


def main():
    parser = argparse.ArgumentParser()
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--candidate", type=Path)
    actions.add_argument("--trial", type=Path)
    parser.add_argument("--lit", action="store_true")
    args, render_args = parser.parse_known_args(sys.argv[sys.argv.index("--") + 1:])
    if args.candidate:
        output = args.candidate.resolve()
        if output.name != ASSET or output.is_relative_to(LIBRARY) or render_args or args.lit:
            parser.error(f"请指定正式库外的 {ASSET} 目录")
        build(output)
        return
    trial(args.trial.resolve(), args.lit)
    if render_args:
        sys.argv[sys.argv.index("--") + 1:] = render_args
        render()


if __name__ == "__main__":
    main()
