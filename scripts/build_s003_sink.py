"""以连续金属盆、独立龙头及完整开孔重建北侧洗涤台。"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from build_s003_bedroom import STAGES
from build_s003_bookshelf_study import board
from build_s003_cooking_station import satin_steel
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_living import LIBRARY, RENDERS, cylinder, mesh_object, own_collection, place_new, room_material, write_asset_package
from build_s003_sink_basin import BASIN, BASIN_OUTLET_BOTTOM, OPENING_DEPTH, OPENING_RADIUS, OPENING_WIDTH, sink


TAP = "A124"
VIEWS = {
    "kitchen-washing": ((7.19, 7.40, 1.56), (8.31, 9.48, 1.17), 31),
    "kitchen-sink-detail": ((7.31, 8.74, 1.62), (8.00, 9.48, 0.91), 38),
}


def faucet():
    metal = satin_steel(TAP)
    dark = room_material("龙头_起泡器网芯", (0.060, 0.065, 0.064), 0.47, 0.48)
    radius, shoulder = 0.096, 0.237
    path = [(0, 0.065), (0, shoulder)]
    path += [(-radius + radius * cos(pi * i / 52), shoulder + radius * sin(pi * i / 52))
             for i in range(1, 53)]
    path.append((-2 * radius, 0.214))
    steps = 32
    centers = [Vector((0, y, z)) for y, z in path]
    vertices = []
    lengths = [0.0]
    for row, center in enumerate(centers):
        if row:
            lengths.append(lengths[-1] + (center - centers[row - 1]).length)
        tangent = centers[min(row + 1, len(centers) - 1)] - centers[max(row - 1, 0)]
        axis = tangent.normalized().cross(Vector((1, 0, 0)))
        for i in range(steps):
            a = tau * i / steps
            vertices.append(center + 0.0125 * (axis * cos(a) + Vector((sin(a), 0, 0))))
    faces = [tuple(range(steps))]
    for row in range(len(path) - 1):
        for i in range(steps):
            a, b = row * steps + i, row * steps + (i + 1) % steps
            faces.append((b, a, a + steps, b + steps))
    faces.append(tuple(reversed(range(len(vertices) - steps, len(vertices)))))
    spout = mesh_object("龙头_连续高弯出水管", vertices, faces, [metal])
    uv = spout.data.uv_layers.new(name="SpoutUV")
    for face in spout.data.polygons:
        face.use_smooth = len(face.vertices) == 4
        for index in face.loop_indices:
            row, side = divmod(spout.data.loops[index].vertex_index, steps)
            if face.use_smooth:
                column = 1.0 if side == 0 and max(v % steps for v in face.vertices) == steps - 1 else side / steps
                uv.data[index].uv = (column, lengths[row] / lengths[-1])
            else:
                angle = tau * side / steps
                uv.data[index].uv = (0.5 + 0.5 * cos(angle), 0.5 + 0.5 * sin(angle))
    valve = cylinder("龙头_侧面阀座", (0.027, 0, 0.055), 0.019, 0.024, metal)
    valve.rotation_euler.y = pi / 2
    return [
        spout,
        cylinder("龙头_台面密封套", (0, 0, 0.003), 0.031, 0.006, dark),
        cylinder("龙头_底座", (0, 0, 0.009), 0.029, 0.012, metal),
        cylinder("龙头_混水阀主体", (0, 0, 0.053), 0.023, 0.084, metal),
        valve,
        cylinder("龙头_拨杆", (0.038, 0, 0.076), 0.006, 0.054, metal),
        cylinder("龙头_可拆起泡套", (0, -2 * radius, 0.214), 0.0133, 0.015, metal),
        cylinder("龙头_起泡器网面", (0, -2 * radius, 0.207), 0.010, 0.001, dark),
    ]


def replace_counter(scene):
    sections = [obj for obj in scene.objects if obj.name.startswith("北侧操作台_")]
    vertices = [obj.matrix_world @ Vector(point) for obj in sections for point in obj.bound_box]
    lo = Vector(min(point[i] for point in vertices) for i in range(3))
    hi = Vector(max(point[i] for point in vertices) for i in range(3))
    old_base = scene.objects["龙头底座"]
    origin = Vector((old_base.location.x, scene.objects["水槽内底"].location.y, hi.z))
    clear_height = origin.z + BASIN_OUTLET_BOTTOM - 0.025
    for divider in scene.objects:
        if divider.name.startswith("北柜_隔板") and abs(divider.location.x - origin.x) < OPENING_WIDTH / 2:
            base = divider.location.z - divider.dimensions.z / 2
            divider.dimensions.z = clear_height - base
            divider.location.z = (clear_height + base) / 2
    material = sections[0].active_material
    worktop = board("餐厨_北侧一体开孔台面", (lo + hi) / 2, hi - lo, material, 0, 0)
    steps = 16
    side = 4 * steps
    cut_points = [(x + origin.x, y + origin.y, z)
                  for z in (lo.z - 0.03, hi.z + 0.03)
                  for x, y, z in rounded_rectangle(OPENING_WIDTH, OPENING_DEPTH, z, OPENING_RADIUS, steps)]
    cut_faces = [tuple(reversed(range(side))), tuple(range(side, 2 * side))]
    for i in range(side):
        next_i = (i + 1) % side
        cut_faces.append((i, next_i, next_i + side, i + side))
    cutter = mesh_object("北台开孔加工体", cut_points, cut_faces, [])
    boolean = worktop.modifiers.new("水槽圆角安装孔", "BOOLEAN")
    boolean.object = cutter
    bpy.context.view_layer.objects.active = worktop
    bpy.ops.object.modifier_apply(modifier=boolean.name)
    bpy.data.objects.remove(cutter, do_unlink=True)
    for obj in list(scene.objects):
        if obj in sections or obj.name.startswith(("水槽压边_", "水槽内底", "水槽滤盖", "盆壁_", "龙头底座", "龙头弯管")):
            bpy.data.objects.remove(obj, do_unlink=True)
    return origin, Vector((origin.x, origin.y + OPENING_DEPTH / 2 + 0.063, origin.z))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=STAGES / "cooking-station/house.blend")
    parser.add_argument("--output", type=Path, default=STAGES / "washing-station/house.blend")
    parser.add_argument("--renders", type=Path, default=RENDERS)
    parser.add_argument("--basin-candidate", type=Path, help="独立输出正式库之外的台上钢盆候选")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.basin_candidate:
        target = args.basin_candidate.resolve()
        if target.name != BASIN or target.is_relative_to(LIBRARY):
            parser.error(f"请在正式资产库之外指定 {BASIN} 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(BASIN, sink(), (0, 0, 0)), target)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error("输出工程需与输入工程分开")
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    basin_at, tap_at = replace_counter(scene)
    place_new(BASIN, sink(), basin_at)
    place_new(TAP, faucet(), tap_at)
    for name, view in VIEWS.items():
        scene_camera(scene, name, *view)
    scene.camera = scene.objects["kitchen-washing"]
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    args.renders.mkdir(parents=True, exist_ok=True)
    for name in VIEWS:
        scene.camera = scene.objects[name]
        scene.render.filepath = str(args.renders.resolve() / f"{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
