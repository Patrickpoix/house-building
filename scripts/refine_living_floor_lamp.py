"""保留 A245 底座及安装轴心，精修弯管、亚麻罩与供电装配。"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.geometry import interpolate_bezier

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_a019_study import rounded_box
from build_s003_cooktop import scene_camera
from build_s003_household_climate import LAMP
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import rod
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, cylinder, room_material, write_asset_package
from refine_living_sofa_upholstery import outline, woven_upholstery
from refine_living_table_lamp import SECTIONS, circular_profile


SHADE_X = -0.247
BULB_Z = 1.374
CORD_RADIUS = 0.0024
POWER_PORT = Vector((0, 0.164, 0.018))
LIGHT_NAME = "阅读落地灯_2700K"


def metalwork(bronze):
    sh = bronze.node_tree.nodes["Principled BSDF"]
    sh.inputs["Metallic"].default_value = 1
    sh.inputs["Roughness"].default_value = 0.33
    sh.inputs["Anisotropic"].default_value = 0.36
    yield cylinder("落地灯_底座锁紧压肩", (0, 0, 0.073), 0.021, 0.009, bronze, vertices=80)
    yield cylinder("落地灯_直立钢管", (0, 0, 0.629), 0.0101, 1.110, bronze, vertices=64)
    yield cylinder("落地灯_接头内衬套管", (0, 0, 1.186), 0.0096, 0.046, bronze, vertices=64)
    yield cylinder("落地灯_下段接头领圈", (0, 0, 1.180), 0.0117, 0.015, bronze, vertices=64)
    shoulder, long_radius, end_radius = 1.385, 0.142, 0.027
    upper = shoulder + long_radius
    neck = [(0, 0, 1.188)]
    for i in range(49):
        a = pi * i / 96
        neck.append((-long_radius * (1 - cos(a)), 0, shoulder + long_radius * sin(a)))
    for i in range(49):
        a = pi * i / 96
        neck.append((SHADE_X + end_radius * (1 - sin(a)), 0, upper - end_radius * (1 - cos(a))))
    neck.append((SHADE_X, 0, 1.458))
    yield tube("落地灯_连续双弧弯管", neck, 0.0101, bronze, 64)
    yield cylinder("落地灯_灯头锁紧螺套", (SHADE_X, 0, 1.473), 0.0142, 0.022, bronze, vertices=72)


def shade_and_bulb(output):
    fabric, binding = woven_upholstery(output, "落地灯_天然细亚麻", (0.60, 0.50, 0.37), (0.52, 0.43, 0.32))
    sh = fabric.node_tree.nodes["Principled BSDF"]
    sh.inputs["Transmission Weight"].default_value = 0.32
    next(node for node in fabric.node_tree.nodes if node.type == "NORMAL_MAP").inputs["Strength"].default_value = 0.26
    liner = room_material("落地灯_乳白扩散衬片", (0.78, 0.725, 0.627), 0.54)
    liner.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.54
    frame = room_material("落地灯_乳白搪漆骨架", (0.64, 0.585, 0.48), 0.37)
    socket = room_material("落地灯_象牙白耐热灯座", (0.55, 0.50, 0.41), 0.34)
    glass = room_material("落地灯_乳白A60扩散球泡", (0.9, 0.865, 0.78), 0.27)
    glass.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.07
    seam = tau * 0.51
    profile = ((0.1704, 1.258), (0.1696, 1.264), (0.0906, 1.501), (0.0894, 1.5064),
               (0.0877, 1.5064), (0.0888, 1.501), (0.1680, 1.264), (0.1688, 1.258))
    cloth = circular_profile("落地灯_斜裁亚麻和内衬", profile, [fabric, liner], closed=True, seam_angle=seam)
    for face in cloth.data.polygons:
        face.material_index = int(3 <= face.index // SECTIONS <= 6)
    parts = [cloth]
    for label, radius, height in (("上", 0.0888, 1.506), ("下", 0.1704, 1.259)):
        roll = [(radius + 0.0015 * cos(tau * i / 16), height + 0.0017 * sin(tau * i / 16)) for i in range(16)]
        parts.append(circular_profile(f"落地灯_{label}口棉带卷边", roll, [binding], closed=True))
    parts.append(rod("落地灯_背向亚麻搭缝", (0.1702 * cos(seam), 0.1702 * sin(seam), 1.260),
                     (0.0898 * cos(seam), 0.0898 * sin(seam), 1.505), 0.0008, binding))
    parts.extend((
        cylinder("落地灯_灯座固定环", (0, 0, 1.476), 0.024, 0.008, frame, vertices=72),
        cylinder("落地灯_E27耐热灯座", (0, 0, 1.448), 0.0195, 0.053, socket, vertices=72),
        cylinder("落地灯_灯座下压环", (0, 0, 1.424), 0.022, 0.008, socket, vertices=64),
    ))
    for i in range(3):
        a = tau * (i / 3 + 0.08)
        parts.append(rod(f"落地灯_焊接辐条_{i + 1}", (0.022 * cos(a), 0.022 * sin(a), 1.476),
                         (0.0886 * cos(a), 0.0886 * sin(a), 1.5054), 0.00145, frame))
    bulb = circular_profile("落地灯_可换A60乳白灯泡",
                            ((0.003, 1.342), (0.012, 1.344), (0.021, 1.350), (0.027, 1.360),
                             (0.030, BULB_Z), (0.029, 1.386), (0.0255, 1.397), (0.019, 1.407),
                             (0.0131, 1.418), (0.0128, 1.426)), [glass])
    bulb.visible_shadow = False
    for part in (*parts, bulb):
        part.location.x += SHADE_X
        yield part


def power_inlet(base):
    shell = room_material("落地灯_进线插座黑色工程塑料", (0.048, 0.043, 0.037), 0.57)
    contact = room_material("落地灯_镀镍进线触点", (0.51, 0.50, 0.46), 0.34, 1)
    section = ((0.023, 0.015, 0.0036, -0.010), (0.024, 0.016, 0.0040, -0.003),
               (0.023, 0.015, 0.0038, 0), (0.021, 0.013, 0.0033, 0.001),
               (0.017, 0.010, 0.0034, 0.001), (0.016, 0.009, 0.0033, 0),
               (0.016, 0.009, 0.0033, -0.007), (0.021, 0.013, 0.0033, -0.007))
    profiles = [[POWER_PORT + Vector((p.x, depth, -p.y)) for p in outline(w, h, r, 0)]
                for w, h, r, depth in section]
    # 只切开陶瓷里的背腔。塑料件直接用闭合的外沿和内壁构成。
    pocket = rounded_box("进线接口切体", POWER_PORT, (0.0165, 0.016, 0.010), 0.0032, shell)
    bpy.context.view_layer.objects.active = base
    cut = base.modifiers.new("插头插入进线座的净空", "BOOLEAN")
    cut.operation, cut.object = "DIFFERENCE", pocket
    bpy.ops.object.modifier_apply(modifier=cut.name)
    bpy.data.objects.remove(pocket, do_unlink=True)
    yield ring_surface("落地灯_底座凹入式进线接口", profiles, [shell], closed_rows=True)
    yield rounded_box("落地灯_触点绝缘底", POWER_PORT - Vector((0, 0.007, 0)),
                      (0.017, 0.002, 0.010), 0.0008, shell)
    for x in (-0.004, 0.004):
        inner = POWER_PORT + Vector((x, -0.0068, 0))
        yield rod("落地灯_进线双触点", inner, inner + Vector((0, 0.0062, 0)), 0.0011, contact)


def build(source, output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(source), link=False) as (_, target):
        target.collections = [LAMP]
    collection = target.collections[0]
    bpy.context.scene.collection.children.link(collection)
    base = collection.objects["落地灯_重心压低的釉石底座"]
    foot = collection.objects["落地灯_防滑毡底"]
    bronze = collection.objects["落地灯_立管和弯颈"].active_material
    stone = base.active_material.node_tree.nodes["Principled BSDF"]
    stone.inputs["Roughness"].default_value = 0.32
    stone.inputs["Coat Weight"].default_value = 0.22
    stone.inputs["Coat Roughness"].default_value = 0.36
    for part in collection.objects[:]:
        if part not in (base, foot):
            bpy.data.objects.remove(part, do_unlink=True)
    parts = [*metalwork(bronze), *shade_and_bulb(output), *power_inlet(base)]
    for part in parts:
        for owner in list(part.users_collection):
            owner.objects.unlink(part)
        collection.objects.link(part)
        part.data.name = part.name
    bpy.context.view_layer.update()
    write_asset_package(collection, output)


def fit_power(scene, lamp):
    wall_name = "wall_north.001"
    wall = scene.objects[wall_name]
    floor = scene.objects["STUDY_起居餐厨木地板"]
    floor_top = max((floor.matrix_world @ Vector(p)).z for p in floor.bound_box)
    wall_face = min((wall.matrix_world @ Vector(p)).y for p in wall.bound_box)
    port = lamp.matrix_world @ POWER_PORT
    plug_x = port.x - 0.10
    plug_z = floor_top + 0.282
    shell = room_material("阅读灯_电源线与插头哑光橡胶", (0.043, 0.037, 0.028), 0.58)
    plate = room_material("阅读灯_墙插暖灰面板", (0.66, 0.624, 0.557), 0.35)
    rounded_box("阅读灯北墙插座", (plug_x, wall_face - 0.005, plug_z), (0.086, 0.012, 0.086), 0.004, plate)
    rounded_box("阅读灯墙插头", (plug_x, wall_face - 0.024, plug_z), (0.035, 0.029, 0.043), 0.006, shell)
    across = lamp.matrix_world.to_3x3() @ Vector((0, 1, 0))
    coupling = rounded_box("阅读灯可拔端接头", port + across * 0.0095,
                           (0.021, 0.019, 0.014), 0.004, shell)
    coupling.rotation_euler.z = lamp.rotation_euler.z
    nose = rounded_box("阅读灯端接头插入舌", port - across * 0.002,
                       (0.0154, 0.007, 0.0084), 0.0025, shell)
    nose.rotation_euler.z = lamp.rotation_euler.z
    start = port + across * 0.0185
    low = floor_top + CORD_RADIUS + 0.00025
    near_wall = wall_face - 0.041
    bends = (
        (start, start + Vector((0.007, 0.021, 0)), Vector((port.x + 0.026, port.y + 0.043, low)),
         Vector((port.x + 0.013, port.y + 0.062, low))),
        (Vector((port.x + 0.013, port.y + 0.062, low)), Vector((port.x - 0.002, port.y + 0.084, low)),
         Vector((plug_x, near_wall - 0.048, low)), Vector((plug_x, near_wall - 0.025, low))),
        (Vector((plug_x, near_wall - 0.025, low)), Vector((plug_x, near_wall - 0.010, low)),
         Vector((plug_x, near_wall - 0.003, low + 0.018)), Vector((plug_x, near_wall, low + 0.038))),
        (Vector((plug_x, near_wall, low + 0.038)), Vector((plug_x, near_wall + 0.010, low + 0.067)),
         Vector((plug_x, near_wall + 0.014, plug_z - 0.048)), Vector((plug_x, wall_face - 0.032, plug_z - 0.020))),
    )
    path = [p for segment in bends for p in interpolate_bezier(*segment, 32)[:-1]]
    tube("阅读灯电源线", [*path, bends[-1][-1]], CORD_RADIUS, shell, 24)


def fit_house(source, output, candidate):
    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene = bpy.context.scene
    lamp = scene.objects[LAMP]
    # 给阅读椅后腿腾出底座半径，保留灯具朝向和落地高度。
    lamp.location.x -= 0.105
    bpy.context.view_layer.update()
    if candidate:
        with bpy.data.libraries.load(str(candidate), link=True) as (_, target):
            target.collections = [LAMP]
        lamp.instance_collection = target.collections[0]
    fit_power(scene, lamp)
    data = bpy.data.lights.new(LIGHT_NAME, "POINT")
    data.energy = 7.5
    data.shadow_soft_size = 0.028
    data.use_temperature = True
    data.temperature = 2700
    light = bpy.data.objects.new(LIGHT_NAME, data)
    scene.collection.objects.link(light)
    light.location = lamp.matrix_world @ Vector((SHADE_X, 0, BULB_Z))
    scene_camera(scene, "living-floor-lamp-fixture", (1.58, 8.20, 1.32), (2.47, 9.47, 1.36), 54)
    scene_camera(scene, "living-floor-lamp-power", (1.73, 8.95, 0.57), (2.56, 9.60, 0.19), 50)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=LIBRARY / LAMP / f"{LAMP}.blend")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--output", type=Path)
    group.add_argument("--fit-house", type=Path, nargs=2, metavar=("输入", "输出"))
    parser.add_argument("--candidate", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.fit_house:
        source, output = (path.resolve() for path in args.fit_house)
        if source == output:
            parser.error("住宅输入和输出需分开")
        fit_house(source, output, args.candidate.resolve() if args.candidate else None)
        return
    output = args.output.resolve()
    if output.name != LAMP or output in {LIBRARY / LAMP, args.source.resolve().parent} or args.candidate:
        parser.error("请在源资产库之外指定 A245 输出目录")
    output.mkdir(parents=True, exist_ok=True)
    build(args.source.resolve(), output)


if __name__ == "__main__":
    main()
