"""保留 A111 挂墙位置，重制沿中心线挂接的双幅波浪帘。"""

import argparse
from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_a019_study import rounded_box
from build_s003_bedroom_furnishings import CLOTH_BOTTOM, CLOTH_TOP, CURTAIN, PANEL_WIDTH, RAIL_HEIGHT
from build_s003_kitchen_everyday import tube
from build_s003_living import LIBRARY, cylinder, mesh_object, room_material, write_asset_package


HOOKS = 8
HOOK_MARGIN = 0.026
WAVE_RATE = pi * (HOOKS - 1) / (1 - 2 * HOOK_MARGIN)
STACK_AT_HEADING = 0.405
HEADING_AMPLITUDE = 0.046
FABRIC_REPEAT = 0.23
CLOTH_THICKNESS = 0.00085
HALF_WIDTH = 0.020
TRACK_TOP = RAIL_HEIGHT + 0.0145
TRACK_BOTTOM = RAIL_HEIGHT - 0.0145
LIP_TOP = TRACK_BOTTOM + 0.0026
HEADING_TAPE = 0.064
BOTTOM_HEM = 0.071
SIDE_HEM = 0.018
TEXTILE_HEIGHT = CLOTH_TOP - CLOTH_BOTTOM


def wave_phase(u):
    return WAVE_RATE * (u - HOOK_MARGIN)


def cumulative_length(width, amplitude, segments):
    points = [Vector((width * i / segments, amplitude * sin(wave_phase(i / segments))))
              for i in range(segments + 1)]
    lengths = [0.0]
    for start, end in zip(points, points[1:]):
        lengths.append(lengths[-1] + (end - start).length)
    return lengths


def section(width, cut_length):
    # 每一横截面沿用同一裁片长度，褶底展开时相应减小褶深。
    low, high = 0.0, HEADING_AMPLITUDE
    for _ in range(18):
        amplitude = (low + high) / 2
        length = cumulative_length(width, amplitude, 112)[-1]
        if length < cut_length:
            low = amplitude
        else:
            high = amplitude
    return (low + high) / 2


def fabric_grid(name, rows, columns, coordinates, material, side, thickness, reverse=False):
    vertices, uvs = zip(*(coordinates(u, v) for v in rows for u in columns))
    stride = len(columns)
    faces = []
    for row in range(len(rows) - 1):
        for column in range(stride - 1):
            k = row * stride + column
            quad = (k, k + 1, k + stride + 1, k + stride)
            faces.append(quad if (side > 0) != reverse else quad[::-1])
    obj = mesh_object(name, vertices, faces, [material])
    uv = obj.data.uv_layers.new(name="FabricUV")
    for face in obj.data.polygons:
        face.use_smooth = True
        for loop in face.loop_indices:
            uv.data[loop].uv = uvs[obj.data.loops[loop].vertex_index]
    solid = obj.modifiers.new("裁片厚度", "SOLIDIFY")
    solid.thickness = thickness
    solid.offset = 0.0
    return obj


def track_part(old):
    length = old.dimensions.x
    width = HALF_WIDTH
    wall = 0.0024
    slot = 0.0029
    profile = [
        (-width, TRACK_BOTTOM), (-slot, TRACK_BOTTOM), (-slot, LIP_TOP),
        (-width + wall, LIP_TOP), (-width + wall, TRACK_TOP - wall),
        (width - wall, TRACK_TOP - wall), (width - wall, LIP_TOP), (slot, LIP_TOP),
        (slot, TRACK_BOTTOM), (width, TRACK_BOTTOM), (width, TRACK_TOP), (-width, TRACK_TOP),
    ]
    vertices = [(x, y, z) for x in (-length / 2, length / 2) for y, z in profile]
    count = len(profile)
    faces = [tuple(reversed(range(count))), tuple(range(count, 2 * count))]
    for a in range(count):
        b = (a + 1) % count
        faces.append((a, b, b + count, a + count))
    track = mesh_object("窗帘_开槽铝挤型导轨", vertices, faces, [old.active_material])
    uv = track.data.uv_layers.new(name="TrackUV")
    for face in track.data.polygons:
        a, b = (vertices[index] for index in face.vertices[:2])
        profile_axis = 1 if abs(a[1] - b[1]) > abs(a[2] - b[2]) else 2
        for loop in face.loop_indices:
            x, y, z = vertices[track.data.loops[loop].vertex_index]
            point = (x, y, z - RAIL_HEIGHT)
            uv.data[loop].uv = ((y, z - RAIL_HEIGHT) if face.index < 2 else (x, point[profile_axis]))
    bevel = track.modifiers.new("挤型边缘", "BEVEL")
    bevel.width = 0.00065
    bevel.segments = 3
    track.modifiers.new("挤型面法线", "WEIGHTED_NORMAL")
    return track


def panel_parts(old, side, tape, thread, polymer, wire):
    cloth = old.active_material
    center = (min(v.co.x for v in old.data.vertices) + max(v.co.x for v in old.data.vertices)) / 2
    cut_length = cumulative_length(STACK_AT_HEADING, HEADING_AMPLITUDE, 112)[-1]
    uv_reference = cumulative_length(STACK_AT_HEADING, HEADING_AMPLITUDE, 168)
    columns = [i / 168 for i in range(169)]
    rows = sorted({*(j / 64 for j in range(65)), HEADING_TAPE / TEXTILE_HEIGHT,
                   1 - BOTTOM_HEM / TEXTILE_HEIGHT})
    profiles = {}

    def geometry(u, v, rear=0.0):
        if v not in profiles:
            spread = v * v * (3 - 2 * v)
            width = STACK_AT_HEADING + (PANEL_WIDTH - STACK_AT_HEADING) * spread
            profiles[v] = width, section(width, cut_length)
        width, amplitude = profiles[v]
        phase = wave_phase(u)
        x = center + side * width * (u - 0.5)
        y = amplitude * sin(phase)
        z = CLOTH_TOP - TEXTILE_HEIGHT * v
        slope = amplitude * WAVE_RATE * cos(phase) / (side * width)
        rear_normal = Vector((slope, -1, 0)).normalized()
        return Vector((x, y, z)) + rear * rear_normal

    def coordinates(u, v, rear=0.0):
        index = min(int(u * 168), 167)
        fraction = u * 168 - index
        along = uv_reference[index] * (1 - fraction) + uv_reference[index + 1] * fraction
        return geometry(u, v, rear), (along / FABRIC_REPEAT, v * TEXTILE_HEIGHT / FABRIC_REPEAT)

    panel = fabric_grid("窗帘_连续经纬面", rows, columns, coordinates, cloth, side, CLOTH_THICKNESS)
    yield panel
    top = HEADING_TAPE / TEXTILE_HEIGHT
    bottom = 1 - BOTTOM_HEM / TEXTILE_HEIGHT
    edge = SIDE_HEM / cut_length
    for label, rs, cs, depth, material in (
        ("背面织带", (0.002, top), columns, 0.0014, tape),
        ("底摆内折", tuple(v for v in rows if v >= bottom), columns, 0.00105, cloth),
        ("左双折边", rows, (0.0, edge / 2, edge), 0.00094, cloth),
        ("右双折边", rows, (1 - edge, 1 - edge / 2, 1.0), 0.00094, cloth),
    ):
        fold = fabric_grid("窗帘_" + label, rs, cs, lambda u, v: coordinates(u, v, depth),
                           material, side, CLOTH_THICKNESS, reverse=True)
        fold.parent = panel
        yield fold
    for name, path in (
        ("底摆车线", [(u, bottom + 0.0016) for u in columns]),
        ("左侧车线", [(edge * 0.76, v) for v in rows]),
        ("右侧车线", [(1 - edge * 0.76, v) for v in rows]),
    ):
        seam = tube("窗帘_" + name, [geometry(u, v, -0.00048) for u, v in path],
                    0.00019, thread, sides=6)
        seam.parent = panel
        yield seam

    for index in range(HOOKS):
        u = HOOK_MARGIN + (1 - 2 * HOOK_MARGIN) * index / (HOOKS - 1)
        x = geometry(u, 0).x
        yield rounded_box("窗帘_尼龙滑座", (x, 0, LIP_TOP + 0.002),
                          (0.0105, 0.013, 0.004), 0.001, polymer)
        stem_bottom = TRACK_BOTTOM - 0.007
        yield cylinder("窗帘_滑座下轴", (x, 0, (LIP_TOP + stem_bottom) / 2),
                       0.00165, LIP_TOP - stem_bottom + 0.002, polymer, vertices=20)
        v = 0.0108
        base = geometry(u, v)
        normal = geometry(u, v, 1.0) - base
        points = [Vector((x, 0, stem_bottom + 0.001)),
                  geometry(u, 0, 0.006) + Vector((0, 0, 0.008)),
                  base + 0.0065 * normal + Vector((0, 0, 0.011)),
                  base + 0.0065 * normal - Vector((0, 0, 0.010)),
                  base + 0.0058 * normal - Vector((0, 0, 0.013)),
                  base + 0.0033 * normal - Vector((0, 0, 0.013)),
                  base + 0.0033 * normal + Vector((0, 0, 0.003))]
        yield tube("窗帘_可拆穿带挂钩", points, 0.0008, wire, sides=10)
        span = 0.0056 / cut_length
        pocket_columns = [u + span * i / 4 for i in range(-4, 5)]
        pocket_rows = (v - 0.008 / TEXTILE_HEIGHT, v + 0.009 / TEXTILE_HEIGHT)

        def pocket_surface(p, height):
            depth = 0.0017 + 0.0033 * cos(pi * (p - u) / (span * 2))
            return coordinates(p, height, depth)

        pocket = fabric_grid("窗帘_织带开口针袋", pocket_rows, pocket_columns, pocket_surface,
                             tape, side, 0.00055, reverse=True)
        pocket.parent = panel
        yield pocket


def build(source, output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(source)) as (_, target):
        target.collections = [CURTAIN]
    collection, = target.collections
    scene = bpy.context.scene
    scene.collection.children.link(collection)
    bpy.context.view_layer.update()
    old_track, = (obj for obj in collection.objects if obj.name == "窗帘_滑轨")
    panels = sorted((obj for obj in collection.objects if obj.name.startswith("窗帘_垂褶布面")),
                    key=lambda obj: min(v.co.x for v in obj.data.vertices))
    left, right = panels
    cloth = left.active_material
    cloth.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = 0.16
    tape = room_material("窗帘_同色聚酯织带", (0.35, 0.302, 0.238), 0.77)
    thread = room_material("窗帘_同色锁式车线", (0.36, 0.313, 0.249), 0.75)
    polymer = room_material("窗帘_烟灰低摩擦尼龙", (0.25, 0.235, 0.203), 0.49)
    wire = room_material("窗帘_浅烟色不锈钢挂钩", (0.31, 0.29, 0.25), 0.36, 0.76)
    pieces = [track_part(old_track), *panel_parts(left, -1, tape, thread, polymer, wire),
              *panel_parts(right, 1, tape, thread, polymer, wire)]
    for obj in pieces:
        scene.collection.objects.unlink(obj)
        collection.objects.link(obj)
    for obj in list(collection.objects):
        if obj == old_track or obj in panels or obj.name.startswith(("窗帘_挂片", "窗帘_滑块")):
            bpy.data.objects.remove(obj, do_unlink=True)
    bpy.context.view_layer.update()
    write_asset_package(collection, output)


def fit(source, output, candidate):
    bpy.ops.wm.open_mainfile(filepath=str(source))
    if candidate:
        with bpy.data.libraries.load(str(candidate), link=True) as (_, target):
            target.collections = [CURTAIN]
        bpy.context.scene.objects[CURTAIN].instance_collection = target.collections[0]
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


def main():
    parser = argparse.ArgumentParser()
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--output", type=Path)
    action.add_argument("--fit-house", nargs=2, type=Path, metavar=("输入", "输出"))
    parser.add_argument("--source", type=Path, default=LIBRARY / CURTAIN / f"{CURTAIN}.blend")
    parser.add_argument("--candidate", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.fit_house:
        source, output = (path.resolve() for path in args.fit_house)
        if source == output:
            parser.error("输入和输出工程需分开")
        fit(source, output, args.candidate.resolve() if args.candidate else None)
    else:
        output = args.output.resolve()
        if output.name != CURTAIN or output == LIBRARY / CURTAIN or args.candidate:
            parser.error("请在正式资产库之外指定 A111 输出目录")
        build(args.source.resolve(), output)


if __name__ == "__main__":
    main()
