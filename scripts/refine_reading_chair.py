"""重作阅读椅的弯木承架、承托和可拆盒式软垫。"""

import argparse
from math import cos, copysign, pi, radians, sin, tan, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_bookshelf_study import board, white_oak_material
from build_s003_cooktop import scene_camera
from build_s003_floor_study import OPEN_AREA_FLOOR, floor_contact_height
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, own_collection, room_material
from check_s001_door_sweep import tree
from check_s003_counter_stool import room_parts
from refine_living_sofa_upholstery import cover, woven_upholstery


ASSET = "reading-chair"
SEAT_BASE = 0.246
BACK_CENTER = (0, 0.232, 0.584)
BACK_RAKE = 0.255
FRONT_FOOT_Y = -0.348
STRAP_THICKNESS = 0.0038
STRAP_WIDTH = 0.050
STRAP_STATIONS = ((-0.25, -0.125, 0, 0.125, 0.25), (-0.240, -0.118, 0.004, 0.126, 0.237))


def bent_rail(name, spans, material, side_vector, offset):
    sections = []
    for start, lead, tail, end, start_size, end_size, steps in spans:
        start, lead, tail, end = map(Vector, (start, lead, tail, end))
        for index in range(0 if not sections else 1, steps + 1):
            t = index / steps
            s = 1 - t
            point = start * s**3 + lead * (3 * s*s*t) + tail * (3 * s*t*t) + end * t**3
            tangent = ((lead - start) * s*s + (tail - lead) * (2*s*t) + (end - tail) * t*t).normalized()
            across = (side_vector - tangent * side_vector.dot(tangent)).normalized()
            out = tangent.cross(across)
            width, depth = Vector(start_size).lerp(Vector(end_size), t)
            ring = []
            for angle in (tau * i / 32 for i in range(32)):
                x, y = cos(angle), sin(angle)
                ring.append(point + across * (width * copysign(abs(x)**0.74, x) / 2)
                            + out * (depth * copysign(abs(y)**0.74, y) / 2))
            if not sections:
                for vertex in ring:
                    vertex.z = point.z
            sections.append((point, width, depth, ring))
    rail = ring_surface(name, [ring for _, _, _, ring in sections], [material], caps=(True, True))
    uv = rail.data.uv_layers.active
    uv.name = "WoodUV"
    distances = [0.0]
    for a, b in zip(sections, sections[1:]):
        distances.append(distances[-1] + (b[0] - a[0]).length)
    for face in rail.data.polygons:
        for loop in face.loop_indices:
            u, _ = uv.data[loop].uv
            row, col = divmod(rail.data.loops[loop].vertex_index, 32)
            point, w, d, ring = sections[row]
            if len(face.vertices) == 4:
                uv.data[loop].uv = (offset + u * pi * (w + d) / 1.0, distances[row] / 0.50)
            else:
                end_grain = ring[col] - point
                uv.data[loop].uv = (offset + end_grain.dot(side_vector) / 0.50,
                                    end_grain.length * sin(tau * col / 32) / 0.50)
    return rail


def wooden_frame(oak, glide):
    for sign, side in ((-1, "左"), (1, "右")):
        def pos(x, y, z):
            return sign * x, y, z

        arm = (
            (pos(0.354, FRONT_FOOT_Y, 0.003), pos(0.352, -0.346, 0.144), pos(0.350, -0.344, 0.340),
             pos(0.348, -0.344, 0.458), (0.034, 0.040), (0.050, 0.046), 22),
            (pos(0.348, -0.344, 0.458), pos(0.347, -0.344, 0.505), pos(0.347, -0.322, 0.527),
             pos(0.347, -0.271, 0.540), (0.050, 0.046), (0.057, 0.045), 24),
            (pos(0.347, -0.271, 0.540), pos(0.347, -0.140, 0.574), pos(0.346, 0.145, 0.595),
             pos(0.341, 0.324, 0.606), (0.057, 0.045), (0.048, 0.039), 26),
        )
        post = (
            (pos(0.354, 0.351, 0.003), pos(0.349, 0.329, 0.111), pos(0.345, 0.291, 0.160),
             pos(0.344, 0.284, 0.229), (0.035, 0.039), (0.045, 0.050), 18),
            (pos(0.344, 0.284, 0.229), pos(0.342, 0.268, 0.386), pos(0.340, 0.304, 0.528),
             pos(0.340, 0.333, 0.616), (0.045, 0.050), (0.054, 0.052), 25),
            (pos(0.340, 0.333, 0.616), pos(0.340, 0.344, 0.649), pos(0.339, 0.356, 0.703),
             pos(0.339, 0.360, 0.723), (0.054, 0.052), (0.052, 0.049), 11),
            (pos(0.339, 0.360, 0.723), pos(0.339, 0.362, 0.730), pos(0.339, 0.362, 0.736),
             pos(0.339, 0.362, 0.738), (0.052, 0.049), (0.044, 0.041), 7),
        )
        yield bent_rail(side + "蒸汽弯木扶手与前腿", arm, oak, Vector((1, 0, 0)), 0.13 * sign)
        yield bent_rail(side + "渐收后腿与背柱", post, oak, Vector((1, 0, 0)), 0.31 * sign)
        yield board(side + "榫接座框纵梁", pos(0.329, -0.030, SEAT_BASE - 0.031),
                    (0.041, 0.633, 0.062), oak, 1, 0.67 * sign)
        for location, y in (("前", FRONT_FOOT_Y), ("后", 0.351)):
            yield board(side + location + "脚尼龙滑垫", pos(0.354, y, 0.0015),
                        (0.032, 0.035, 0.003), glide, 0, 0)
    for label, y in (("前", -0.328), ("后", 0.278)):
        yield board(label + "榫接座框横梁", (0, y, SEAT_BASE - 0.032),
                    (0.684, 0.042, 0.064), oak, 0, y)

    # 背板承托面跟随靠垫的后倾角，每片独立榫入两侧背柱。
    for index, z in enumerate((0.417, 0.515, 0.613, 0.706), 1):
        y = BACK_CENTER[1] + (z - BACK_CENTER[2]) * tan(BACK_RAKE) + 0.074
        slat = board(f"背部承托横板_{index}", (0, y, z), (0.687, 0.031, 0.041), oak, 0, z)
        slat.rotation_euler.x = -BACK_RAKE
        slat.modifiers[0].width = 0.0045
        slat.modifiers[0].segments = 5
        yield slat


def support(webbing):
    high = SEAT_BASE - STRAP_THICKNESS / 2
    low = high - STRAP_THICKNESS - 0.0001
    half_width = STRAP_WIDTH / 2
    half_depth = STRAP_THICKNESS / 2
    for axis, end_points in enumerate(((-0.336, 0.288), (-0.331, 0.331))):
        for index, station in enumerate(STRAP_STATIONS[axis]):
            path = [(end_points[0], low)]
            for crossing, along in enumerate(STRAP_STATIONS[1 - axis]):
                z = high if (axis + index + crossing) % 2 == 0 else low
                path.extend(((along - half_width - 0.003, z), (along + half_width + 0.003, z)))
            path.append((end_points[1], low))
            # 两个方向在每个交点轮流上下，端部伸入座框内侧。
            across = -1 if axis == 0 else 1
            chamfer = 0.0005
            section = ((-half_width, -half_depth + chamfer), (-half_width + chamfer, -half_depth),
                       (half_width - chamfer, -half_depth), (half_width, -half_depth + chamfer),
                       (half_width, half_depth - chamfer), (half_width - chamfer, half_depth),
                       (-half_width + chamfer, half_depth), (-half_width, half_depth - chamfer))
            rings = []
            for along, z in path:
                rings.append([(station + across * width, along, z + depth) if axis == 0 else
                              (along, station + across * width, z + depth) for width, depth in section])
            strap = ring_surface(f"座底弹性织带_{axis}_{index + 1}", rings, [webbing], caps=(True, True))
            uv = strap.data.uv_layers.active
            for face in strap.data.polygons:
                for loop in face.loop_indices:
                    row, col = divmod(strap.data.loops[loop].vertex_index, len(section))
                    uv.data[loop].uv = (section[col][0] / 0.30 + index / 7, path[row][0] / 0.30)
            yield strap


def cushions(fabric, thread):
    seat = (
        (0.000, 0.597, 0.544, 0.041), (0.012, 0.631, 0.595, 0.048),
        (0.030, 0.640, 0.608, 0.048), (0.063, 0.640, 0.604, 0.048),
        (0.116, 0.632, 0.593, 0.046), (0.139, 0.611, 0.567, 0.048),
        (0.152, 0.565, 0.507, 0.044), (0.163, 0.431, 0.389, 0.043),
        (0.167, 0.332, 0.286, 0.039), (0.169, 0.204, 0.163, 0.029), (0.170, 0.096, 0.067, 0.018),
    )
    back = (
        (-0.057, 0.524, 0.332, 0.044), (-0.052, 0.579, 0.375, 0.051),
        (-0.042, 0.615, 0.389, 0.055), (-0.023, 0.632, 0.398, 0.058),
        (0.018, 0.636, 0.395, 0.058), (0.039, 0.622, 0.378, 0.056),
        (0.053, 0.593, 0.348, 0.052), (0.066, 0.528, 0.286, 0.047),
        (0.070, 0.454, 0.245, 0.045), (0.073, 0.359, 0.191, 0.044),
        (0.075, 0.249, 0.131, 0.032), (0.076, 0.110, 0.062, 0.018),
    )
    for name, profile, seam, position, tilt in (
        ("座垫_可拆盒式包套", seat, 5, (0, -0.042, SEAT_BASE), 0),
        ("靠垫_可拆盒式包套", back, 4, BACK_CENTER, pi / 2 - BACK_RAKE),
    ):
        yield from cover(name, interpolate_foam_profile(profile), seam * 3, position, tilt, fabric, thread)


def interpolate_foam_profile(profile):
    # 闭合前片逐渐变平，避免泡棉表面浮出与裁片接缝无关的环状折线。
    points = [Vector(section) for section in profile]
    spans = [b - a for a, b in zip(points, points[1:])]
    tangents = [spans[0]]
    for left, right in zip(spans, spans[1:]):
        tangents.append(Vector(tuple(2 * a * b / (a + b) if a * b > 0 else 0 for a, b in zip(left, right))))
    tangents.append(Vector((0, *spans[-1][1:])))
    for i, (start, end) in enumerate(zip(points, points[1:])):
        for t in (0, 1 / 3, 2 / 3):
            yield (start * (2*t**3 - 3*t*t + 1) + tangents[i] * (t**3 - 2*t*t + t)
                   + end * (3*t*t - 2*t**3) + tangents[i + 1] * (t**3 - t*t))
    yield points[-1]


def compose_living(scene, chair, floor):
    chair.location.x, chair.location.y = 2.88, 8.65
    chair.rotation_euler.z = radians(-17)
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    parts = room_parts(chair, depsgraph)
    pads = [part for part in parts if part[0].endswith("脚尼龙滑垫")]
    if len(pads) != 4:
        raise ValueError(f"应有四只阅读椅滑垫，实际 {len(pads)}")
    rug = [tree(mesh, pose) for _, mesh, pose in room_parts(scene.objects["living-rug"], depsgraph)]
    floor = floor.evaluated_get(depsgraph)
    up = Vector((0, 0, 1))
    for name, mesh, pose in pads:
        points = [pose @ point for point in mesh[0]]
        bottom = min(point.z for point in points)
        for point in points:
            if point.z > bottom + .00005:
                continue
            if (abs(floor_contact_height(floor, point) - point.z) > .0001
                    or any(layer.ray_cast(point + .03 * up, -up, .06)[0] is not None for layer in rug)):
                raise ValueError(f"{name} 未平放在地毯之外的木地板上")
        print(f"{name} 接触标高 {bottom*1000:.3f} mm", flush=True)

    chair_shapes = [tree(mesh, pose) for _, mesh, pose in parts]
    for asset in ("A245", "living-bookshelf", "living-coffee-table", "living-sofa"):
        for name, mesh, pose in room_parts(scene.objects[asset], depsgraph):
            neighbor = tree(mesh, pose)
            if any(shape.overlap(neighbor) for shape in chair_shapes):
                raise ValueError(f"阅读椅与 {asset}/{name} 相交")

    name = "living-editorial"
    camera = scene.objects.get(name)
    if camera is None:
        camera = scene_camera(scene, name, (4.67, 5.23, 1.27), (1.60, 7.46, 1.27), 26)
    # 相机水平，移轴给地毯和椅脚留出边缘。
    camera.data.shift_x, camera.data.shift_y = .025, -.067


def seat_on_floor(source, output, *, compose=False):
    if source == output:
        raise ValueError("输出工程需与输入工程分开")
    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene = bpy.context.scene
    chair, floor = scene.objects[ASSET], scene.objects[OPEN_AREA_FLOOR]
    point = chair.matrix_world.translation
    chair.location.z += floor_contact_height(floor, point) - point.z
    if compose:
        compose_living(scene, chair, floor)
    bpy.context.preferences.filepaths.save_version = 0
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


def main():
    parser = argparse.ArgumentParser()
    targets = parser.add_mutually_exclusive_group(required=True)
    targets.add_argument("--output", type=Path)
    targets.add_argument("--seat-in-house", type=Path, nargs=2, metavar=("输入", "输出"))
    targets.add_argument("--compose-living", type=Path, nargs=2, metavar=("输入", "输出"))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    residence = args.compose_living or args.seat_in_house
    if residence:
        seat_on_floor(*(path.resolve() for path in residence), compose=args.compose_living is not None)
        return
    output = args.output.resolve()
    if output.name != ASSET or output == LIBRARY / ASSET:
        parser.error("请在正式资产库之外指定 reading-chair 输出目录")
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    oak, _ = white_oak_material("阅读椅_哑光油白橡木", "WoodUV")
    shader = oak.node_tree.nodes["Principled BSDF"]
    shader.inputs["Coat Weight"].default_value = 0.10
    shader.inputs["Coat Roughness"].default_value = 0.49
    for node in oak.node_tree.nodes:
        if node.type == "NORMAL_MAP":
            node.inputs["Strength"].default_value = 0.40
    glide = room_material("阅读椅_深褐尼龙滑垫", (0.095, 0.071, 0.052), 0.76)
    webbing = room_material("阅读椅_亚麻灰承托带", (0.228, 0.190, 0.141), 0.8)
    fabric, thread = woven_upholstery(output, "暖灰亚麻", (0.43, 0.365, 0.290), (0.350, 0.287, 0.220))
    parts = [*wooden_frame(oak, glide), *support(webbing), *cushions(fabric, thread)]
    for part in parts:
        if part.type == "MESH":
            part.data.name = part.name
    bpy.context.view_layer.update()
    collection = own_collection(ASSET, parts, (0, 0, 0))
    collection.asset_mark()
    bpy.ops.file.pack_all()
    bpy.data.libraries.write(str(output / f"{ASSET}.blend"), {collection}, fake_user=True, compress=True)
    bpy.ops.export_scene.gltf(filepath=str(output / f"{ASSET}.glb"), export_format="GLB", export_apply=True)


if __name__ == "__main__":
    main()
