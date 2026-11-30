"""精修 A191 的冲压背盘、旋扣罩和薄型 LED 装配。"""

import argparse
from math import cos, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_a019_study import rounded_box
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_small_appliances import (
    CEILING_LIGHT, CEILING_LIGHT_SOURCES, remove_ceiling_light_placeholders,
)
from build_s003_living import LIBRARY, cylinder, own_collection, room_material, write_asset_package
from refine_living_table_lamp import circular_profile


DIFFUSER = "吸顶灯_旋扣乳白聚碳酸酯罩"
LENS_BOTTOM = -0.049
LIGHT_DISK = 0.209
EMITTER_Z = -0.013
LOCK_ANGLES = tuple(tau * (index / 3 + 0.045) for index in range(3))


def housing():
    pale = room_material("吸顶灯_暖白微砂喷粉铝", (0.71, 0.692, 0.637), 0.42)
    alloy = room_material("吸顶灯_精压反光白铝", (0.78, 0.768, 0.723), 0.33, 0.09)
    rubber = room_material("吸顶灯_挡光石墨硅胶圈", (0.075, 0.072, 0.063), 0.81)
    lens = room_material("吸顶灯_中性乳白扩散PC", (0.79, 0.77, 0.71), 0.36)
    shader = lens.node_tree.nodes["Principled BSDF"]
    shader.inputs["Transmission Weight"].default_value = 0.59
    shader.inputs["IOR"].default_value = 1.56
    shader.inputs["Subsurface Weight"].default_value = 0.09
    shader.inputs["Subsurface Scale"].default_value = 0.0011

    # 背盘圆心留真正的引线孔。前缘、后腔和旋转扣环为可编辑分件。
    back = circular_profile("吸顶灯_带进线孔冲压背盘",
                            ((0.127, -0.015), (0.1295, -0.011), (0.1295, -0.004), (0.128, -0.0012),
                             (0.126, 0), (0.011, 0), (0.0105, -0.0008), (0.0105, -0.0021),
                             (0.012, -0.0025), (0.1245, -0.0025), (0.1265, -0.006), (0.125, -0.015)),
                            [alloy], closed=True)
    for a in LOCK_ANGLES:
        cutter = cylinder("安装通孔切体", (0.064 * cos(a), 0.064 * sin(a), -0.001), 0.00215,
                          0.012, alloy, vertices=32)
        bpy.context.view_layer.objects.active = back
        bore = back.modifiers.new("安装通孔", "BOOLEAN")
        bore.operation, bore.object = "DIFFERENCE", cutter
        bpy.ops.object.modifier_apply(modifier=bore.name)
        bpy.data.objects.remove(cutter, do_unlink=True)
    # 保持冲压背盘的大片平面法线一致，孔壁与翻边仍可平滑反射。
    for face in back.data.polygons:
        face.use_smooth = abs(face.normal.z) < 0.999
    yield back
    yield circular_profile("吸顶灯_哑光铝装饰环",
                           ((0.1205, -0.043), (0.1318, -0.041), (0.1368, -0.036),
                            (0.1407, -0.029), (0.1407, -0.024), (0.1393, -0.018), (0.135, -0.012),
                            (0.131, -0.007), (0.1287, -0.007), (0.1287, -0.016),
                            (0.1360, -0.025), (0.1353, -0.031), (0.1308, -0.035), (0.1208, -0.037)),
                           [pale], closed=True)
    yield circular_profile("吸顶灯_扩散罩遮光胶圈",
                           ((0.1191, -0.040), (0.122, -0.0398), (0.1232, -0.0382),
                            (0.1218, -0.037), (0.1191, -0.0374)), [rubber], closed=True)
    yield circular_profile("吸顶灯_进线橡胶护圈",
                           ((0.010, -0.0043), (0.012, -0.0043), (0.0128, -0.0033),
                            (0.0121, -0.0008), (0.009, -0.001), (0.009, -0.003)),
                           [rubber], closed=True)
    cover = circular_profile(DIFFUSER,
                             ((0.0015, LENS_BOTTOM), (0.045, -0.0487), (0.086, -0.0476), (0.108, -0.0457),
                              (0.117, -0.042), (0.1201, -0.039), (0.1205, -0.034), (0.1197, -0.0315),
                              (0.1179, -0.032), (0.1182, -0.0345), (0.1176, -0.0378), (0.115, -0.0401),
                              (0.1076, -0.043), (0.0855, -0.045), (0.044, -0.0461), (0.0015, -0.0464)),
                             [lens])
    cover.visible_shadow = False
    yield cover
    for index, a in enumerate(LOCK_ANGLES, 1):
        direction = Vector((cos(a), sin(a), 0))
        catch = rounded_box(f"吸顶灯_随罩注塑卡舌_{index}", direction * 0.120 + Vector((0, 0, -0.0308)),
                            (0.008, 0.013, 0.0092), 0.0006, lens)
        catch.rotation_euler.z = a
        catch.parent = cover
        catch.visible_shadow = False
        yield catch


def components():
    board = room_material("吸顶灯_白色铝基板阻焊油", (0.72, 0.745, 0.66), 0.53)
    ceramic = room_material("吸顶灯_暖黄LED封装", (0.81, 0.63, 0.24), 0.26)
    mount = room_material("吸顶灯_冲制锁片与紧固件", (0.47, 0.48, 0.44), 0.35, 0.9)
    plastic = room_material("吸顶灯_象牙白驱动壳", (0.67, 0.643, 0.574), 0.48)
    cable = room_material("吸顶灯_阻燃灰电源护套", (0.080, 0.078, 0.068), 0.59)
    yield circular_profile("吸顶灯_双列环形LED铝基板",
                           ((0.075, -0.0056), (0.116, -0.0056), (0.116, -0.0025), (0.075, -0.0025)),
                           [board], closed=True)
    yield rounded_box("吸顶灯_盒式恒流驱动器", (0, 0.027, -0.011),
                      (0.063, 0.030, 0.016), 0.003, plastic)
    yield rounded_box("吸顶灯_驱动器接线端子盖", (0.022, 0.010, -0.013),
                      (0.015, 0.009, 0.012), 0.0015, plastic)
    yield tube("吸顶灯_护圈至驱动器的绝缘引线",
               [(0, 0, -0.001), (0, 0, -0.009), (0.002, 0.003, -0.013),
                (0.008, 0.007, -0.014), (0.016, 0.008, -0.014)], 0.002, cable, 20)
    for index, theta in enumerate(LOCK_ANGLES, 1):
        direction = Vector((cos(theta), sin(theta), 0))
        post = rounded_box(f"吸顶灯_锁片底托_{index}", direction * 0.124 + Vector((0, 0, -0.0165)),
                           (0.012, 0.023, 0.016), 0.0016, plastic)
        post.rotation_euler.z = theta
        yield post
        clip = rounded_box(f"吸顶灯_旋扣锁片_{index}", direction * 0.122 + Vector((0, 0, -0.024)),
                           (0.013, 0.025, 0.0043), 0.0011, mount)
        clip.rotation_euler.z = theta
        yield clip
        x, y, _ = direction * 0.064
        yield cylinder(f"吸顶灯_安装螺钉孔内段_{index}", (x, y, -0.0015), 0.00195, 0.003, mount, vertices=24)
        yield cylinder(f"吸顶灯_背盘安装沉头_{index}", (x, y, -0.0035), 0.0044, 0.003,
                       mount, vertices=24)
    for radius, count in ((0.087, 15), (0.105, 21)):
        for index in range(count):
            a = tau * (index + 0.25) / count
            chip = rounded_box("吸顶灯_暖白LED发光单元", (radius * cos(a), radius * sin(a), -0.0065),
                               (0.0034, 0.0046, 0.0018), 0.00045, ceramic)
            chip.rotation_euler.z = a
            yield chip


def build(output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts = [*housing(), *components()]
    for part in parts:
        part.data.name = part.name
    bpy.context.view_layer.update()
    write_asset_package(own_collection(CEILING_LIGHT, parts, (0, 0, 0)), output)


def fit(source, output, candidate):
    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene = bpy.context.scene
    fixtures = [obj for obj in scene.objects if obj.instance_collection
                and obj.instance_collection.name == CEILING_LIGHT]
    if not fixtures:
        raise ValueError("住宅缺少 A191 灯体")
    housings = None
    if candidate:
        with bpy.data.libraries.load(str(candidate), link=True) as (_, target):
            target.collections = [CEILING_LIGHT]
        housings = target.collections[0]
    sources = [obj for obj in scene.objects if obj.type == "LIGHT" and obj.name.startswith(CEILING_LIGHT_SOURCES)]
    for fixture in fixtures:
        if housings:
            fixture.instance_collection = housings
        paired = [obj for obj in sources if (obj.location.xy - fixture.location.xy).length < 0.001]
        if len(paired) != 1:
            raise ValueError(f"{fixture.name} 未找到唯一的同轴光源")
        light = paired[0]
        light.data.shape = "DISK"
        light.data.size = LIGHT_DISK
        light.location.z = fixture.location.z + EMITTER_Z
    remove_ceiling_light_placeholders(scene)
    scene_camera(scene, "bathroom-flush-light-review", (4.62, 1.10, 2.39), (4.88, 1.87, 2.92), 43)
    scene_camera(scene, "entry-flush-light-review", (8.75, 0.58, 2.36), (8.58, 1.18, 2.92), 42)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--output", type=Path)
    group.add_argument("--fit-house", type=Path, nargs=2, metavar=("输入", "输出"))
    parser.add_argument("--candidate", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.fit_house:
        source, output = (path.resolve() for path in args.fit_house)
        if source == output:
            parser.error("输入和输出工程需分开")
        fit(source, output, args.candidate.resolve() if args.candidate else None)
        return
    output = args.output.resolve()
    if output.name != CEILING_LIGHT or output == LIBRARY / CEILING_LIGHT or args.candidate:
        parser.error("请在正式资产库之外指定 A191 输出目录")
    build(output)


if __name__ == "__main__":
    main()
