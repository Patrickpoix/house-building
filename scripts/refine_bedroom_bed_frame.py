"""保留 A108 的落位和木作分件，精修床架承托、连接及软包收边。"""

import argparse
from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_a019_study import rounded_box
from build_s003_bedroom import BED
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import rod
from build_s003_living import LIBRARY, cylinder, room_material, textile, write_asset_package


def matches(collection, prefix):
    return [obj for obj in collection.all_objects if obj.name.startswith(prefix)]


def only(collection, prefix):
    part, = matches(collection, prefix)
    return part


def extent(obj, axis, endpoint):
    return endpoint((obj.matrix_world @ Vector(point))[axis] for point in obj.bound_box)


def pad_feet(collection):
    felt = room_material("床架_石墨灰压制毡", (0.095, 0.080, 0.063), 0.82)
    thickness = 0.0025
    supports = matches(collection, "床架_床头立柱") + matches(collection, "床架_床尾短脚")
    for leg in supports:
        bottom = min(vertex.co.z for vertex in leg.data.vertices)
        sole = [vertex for vertex in leg.data.vertices if abs(vertex.co.z - bottom) < 0.0001]
        outline = [max(v.co[i] for v in sole) - min(v.co[i] for v in sole) for i in (0, 1)]
        for vertex in sole:
            vertex.co.z += thickness
        yield rounded_box("床架_四足防响毡片", (*leg.location.xy, thickness / 2),
                          (outline[0] - 0.004, outline[1] - 0.004, thickness), 0.0009, felt)


def central_support(collection, metal):
    beam = only(collection, "床架_中心托梁")
    slat = matches(collection, "床架_实木排骨条")[0]
    delta = extent(slat, 2, min) - extent(beam, 2, max)
    beam.location.z += delta
    foot = only(collection, "床架_中心落地撑")
    foot_top = max(v.co.z for v in foot.data.vertices)
    required = extent(beam, 2, min) + delta
    for vertex in foot.data.vertices:
        if abs(vertex.co.z - foot_top) < 0.0001:
            vertex.co.z = required - foot.location.z
        else:
            vertex.co.z += 0.008
    x, y = foot.location.xy
    yield cylinder("床架_中心撑可调底脚", (x, y, 0.004), 0.025, 0.008, metal, vertices=48)
    z = required
    # 折弯承托片同时承托梁尾和连接端板，保持排骨条顶面与床垫原标高。
    head = only(collection, "床架_床头下横撑")
    tail = only(collection, "床架_床尾围板")
    for boundary, tip in ((extent(head, 1, max), extent(beam, 1, min)),
                          (extent(tail, 1, min), extent(beam, 1, max))):
        direction = 1 if tip > boundary else -1
        distance = abs(tip - boundary) + 0.029
        seat_y = boundary + direction * (distance / 2 - 0.002)
        yield rounded_box("床架_中心梁承托片", (0, seat_y, z - 0.002),
                          (0.083, distance + 0.004, 0.004), 0.0009, metal)
        yield rounded_box("床架_中心梁折弯背板", (0, boundary + direction * 0.001, z + 0.017),
                          (0.083, 0.004, 0.044), 0.001, metal)
        for x in (-0.027, 0.027):
            yield rod("床架_承托片穿板紧固件", (x, boundary - direction * 0.010, z + 0.024),
                      (x, boundary + direction * 0.005, z + 0.024), 0.0048, metal)


def rail_connectors(collection, metal):
    head = only(collection, "床架_床头下横撑")
    tail = only(collection, "床架_床尾围板")
    inside = min(extent(rail, 0, min) for rail in matches(collection, "床架_长围板") if rail.location.x > 0)
    height = 0.254
    for boundary, direction in ((extent(head, 1, max), 1), (extent(tail, 1, min), -1)):
        for side in (-1, 1):
            x = inside * side
            yield rounded_box("床架_围板连接角码侧叶", (x - side * 0.001, boundary + direction * 0.025, height),
                              (0.004, 0.052, 0.042), 0.001, metal)
            yield rounded_box("床架_围板连接角码端叶", (x - side * 0.018, boundary + direction * 0.001, height),
                              (0.039, 0.004, 0.042), 0.001, metal)
            for z in (height - 0.012, height + 0.012):
                yield rod("床架_围板角码固定螺钉", (x + side * 0.010, boundary + direction * 0.032, z),
                          (x - side * 0.005, boundary + direction * 0.032, z), 0.0042, metal)
                yield rod("床架_床头床尾固定螺钉", (x - side * 0.025, boundary - direction * 0.010, z),
                          (x - side * 0.025, boundary + direction * 0.005, z), 0.0042, metal)


def panel_binding(collection):
    pad = only(collection, "床头板_软包面")
    cloth = pad.active_material
    shader = cloth.node_tree.nodes["Principled BSDF"]
    shader.inputs["Sheen Weight"].default_value = 0.19
    shader.inputs["Specular IOR Level"].default_value = 0.27
    piping = textile("床头板_同色斜裁包绳", (0.222, 0.24, 0.191))
    frame = list(rounded_rectangle(1.452, 0.386, 0, 0.037, 26))
    evaluation = pad.evaluated_get(bpy.context.evaluated_depsgraph_get())
    points = []
    for x, z, _ in frame:
        hit, point, normal, _ = evaluation.ray_cast((x, 0.15, z), (0, -1, 0))
        if not hit:
            raise RuntimeError("包绳离开软包裁片")
        points.append(point + normal * 0.0007)
    seam = tube("床头板_连续包绳", [*points, points[0]], 0.0022, piping, sides=10)
    seam.parent = pad
    yield seam


def build(source, output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(source), link=False) as (_, target):
        target.collections = [BED]
    collection = target.collections[0]
    scene = bpy.context.scene
    scene.collection.children.link(collection)
    bpy.context.view_layer.update()
    oak = only(collection, "床架_床头顶梁").active_material
    shader = oak.node_tree.nodes["Principled BSDF"]
    shader.inputs["Coat Weight"].default_value = 0.11
    shader.inputs["Coat Roughness"].default_value = 0.48
    next(node for node in oak.node_tree.nodes if node.type == "NORMAL_MAP").inputs["Strength"].default_value = 0.43
    metal = room_material("床架_石墨灰免维护镀层钢", (0.15, 0.14, 0.12), 0.43, 0.72)
    for piece in (*pad_feet(collection), *central_support(collection, metal),
                  *rail_connectors(collection, metal), *panel_binding(collection)):
        scene.collection.objects.unlink(piece)
        collection.objects.link(piece)
        piece.data.name = piece.name
    bpy.context.view_layer.update()
    write_asset_package(collection, output)


def fit(source, output, candidate):
    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene = bpy.context.scene
    bed = scene.objects[BED]
    if candidate:
        with bpy.data.libraries.load(str(candidate), link=True) as (_, target):
            target.collections = [BED]
        bed.instance_collection = target.collections[0]
    scene_camera(scene, "bedroom-bed-frame-detail", (2.81, 1.40, 1.09), (1.77, 0.31, 0.67), 49)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


def main():
    parser = argparse.ArgumentParser()
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--output", type=Path)
    action.add_argument("--fit-house", nargs=2, type=Path, metavar=("输入", "输出"))
    parser.add_argument("--source", type=Path, default=LIBRARY / BED / (BED + ".blend"))
    parser.add_argument("--candidate", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.fit_house:
        source, output = (path.resolve() for path in args.fit_house)
        if source == output:
            parser.error("输入和输出工程需分开")
        fit(source, output, args.candidate.resolve() if args.candidate else None)
        return
    output = args.output.resolve()
    if output.name != BED or output == LIBRARY / BED or args.candidate:
        parser.error("请在正式资产库之外指定 A108 输出目录")
    build(args.source.resolve(), output)


if __name__ == "__main__":
    main()
