"""在独立输出目录内升级起居沙发的连续包套与织物。"""

import argparse
from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_s003_kitchen_everyday import tube
from build_s003_living import mesh_object, room_material

ASSET = "living-sofa"
MODERN = "A297"
FABRIC = ROOT / "assets/materials/terlenka"
# 采用素材页的实际扫描宽度，每种裁片均按米制展开。
TILE = 0.30
CORNERS = 10
STRAIGHTS = 18
DECK_HEIGHT = 0.327


def woven_upholstery(output, name, color, thread_color):
    fabric = room_material(name + "双股织面", color, 0.65)
    nodes, links = fabric.node_tree.nodes, fabric.node_tree.links
    shader = nodes["Principled BSDF"]
    shader.inputs["Sheen Weight"].default_value = 0.17
    shader.inputs["Sheen Roughness"].default_value = 0.62
    shader.inputs["Specular IOR Level"].default_value = 0.33

    scan = bpy.data.images.load(str(FABRIC / "terlenka_diff_2k.jpg"), check_existing=True)
    width, height = scan.size
    pixels = np.empty(width * height * 4, dtype=np.float32)
    scan.pixels.foreach_get(pixels)
    pixels = pixels.reshape(-1, 4)
    luminance = pixels[:, :3] @ np.array((0.2126, 0.7152, 0.0722), dtype=np.float32)
    yarn = np.clip((luminance / np.median(luminance) - 1) * 0.92 + 1, 0.77, 1.23)
    pixels[:, :3] = yarn[:, None] * color
    pixels[:, 3] = 1.0
    image = bpy.data.images.new(f"Terlenka_{name}_2K", width, height, alpha=False, float_buffer=True)
    image.pixels.foreach_set(pixels.ravel())
    image.file_format = "PNG"
    image.filepath_raw = str(output / "woven-basecolor.png")
    image.save()
    base = bpy.data.images.load(image.filepath_raw)
    bpy.data.images.remove(image)
    bpy.data.images.remove(scan)
    albedo = nodes.new("ShaderNodeTexImage")
    albedo.image = base
    links.new(albedo.outputs["Color"], shader.inputs["Base Color"])
    for filename, socket_name in (("terlenka_rough_2k.jpg", "Roughness"), ("terlenka_nor_gl_2k.jpg", "Normal")):
        texture = nodes.new("ShaderNodeTexImage")
        texture.image = bpy.data.images.load(str(FABRIC / filename), check_existing=True)
        texture.image.colorspace_settings.name = "Non-Color"
        socket = texture.outputs["Color"]
        if socket_name == "Normal":
            normal = nodes.new("ShaderNodeNormalMap")
            normal.inputs["Strength"].default_value = 0.56
            links.new(socket, normal.inputs["Color"])
            socket = normal.outputs["Normal"]
        links.new(socket, shader.inputs[socket_name])
    return fabric, room_material(name + "包边棉线", thread_color, 0.8)


def outline(width, depth, radius, z):
    x, y = width / 2, depth / 2
    centers = ((x - radius, y - radius), (radius - x, y - radius),
               (radius - x, radius - y), (x - radius, radius - y))
    points = []
    for corner, (cx, cy) in enumerate(centers):
        for i in range(CORNERS + 1):
            angle = (corner + i / CORNERS) * pi / 2
            points.append(Vector((cx + radius * cos(angle), cy + radius * sin(angle), z)))
        nx, ny = centers[(corner + 1) % 4]
        straight = Vector((nx - cx, ny - cy, 0))
        end = points[-1]
        points.extend(end + straight * (i / STRAIGHTS) for i in range(1, STRAIGHTS))
    return points


def panel_uv(rings, rows, seam_row):
    # 从平缓的裁片中心向缝线展开，边缘垂落的部分保留表面弧长。
    radial = [Vector((point.x, point.y)).normalized() for point in rings[seam_row]]
    start = rings[rows[0]]
    uv = {rows[0]: [Vector((point.x, point.y)) for point in start]}
    for before, after in zip(rows, rows[1:]):
        uv[after] = [coord + (b - a).length * direction for coord, a, b, direction in
                     zip(uv[before], rings[before], rings[after], radial, strict=True)]
    return uv


def cover(name, profile, seam_row, location, tilt, fabric, thread, *, shape=None, tile=TILE, follow_crown=False):
    rings = [outline(w, d, radius, z) for z, w, d, radius in profile]
    if shape is not None:
        rings = [[shape(point) for point in ring] for ring in rings]
    count = len(rings[0])
    vertices = [point for ring in rings for point in ring]
    faces = [tuple(reversed(range(count)))]
    for i in range(len(rings) - 1):
        for j in range(count):
            a, b = i * count + j, i * count + (j + 1) % count
            faces.append((a, b, b + count, a + count))
    faces.append(tuple(range(len(vertices) - count, len(vertices))))
    shell = mesh_object(name, vertices, faces, [fabric])
    cloth_uv = shell.data.uv_layers.new(name="米制裁片")
    seam = rings[seam_row]
    along = [0.0]
    for start, end in zip(seam, seam[1:] + seam[:1]):
        along.append(along[-1] + (end - start).length)
    if follow_crown:
        lower_uv = panel_uv(rings, range(seam_row + 1), seam_row)
        upper_uv = panel_uv(rings, range(len(rings) - 1, seam_row - 1, -1), seam_row)
    for polygon in shell.data.polygons:
        polygon.use_smooth = len(polygon.vertices) == 4
        for loop_index in polygon.loop_indices:
            index = shell.data.loops[loop_index].vertex_index
            edge = index % count
            point = vertices[index]
            # 幅宽与包边走向独立展开，侧带接头移至背边。
            row = (polygon.index - 1) // count
            if follow_crown:
                panel = lower_uv if row < seam_row else upper_uv
                u, v = panel[index // count][edge]
            elif len(polygon.vertices) == 4 and 2 <= row < seam_row:
                u = along[-1] if edge == 0 and polygon.index % count == 0 else along[edge]
                v = point.z
            else:
                u, v = point.x, point.y
            cloth_uv.data[loop_index].uv = (u / tile, v / tile)
    # 圆绳的接头在后侧，端部重合处位于包套背面。
    join = CORNERS + STRAIGHTS // 2
    path = seam[join:] + seam[:join]
    welt = tube(name + "_同色滚边", path + path[:1], 0.00118, thread, sides=8)
    for obj in (shell, welt):
        obj.location = location
        obj.rotation_euler.x = tilt
    return shell, welt


def cushions(fabric, thread, *, modern=False):
    # 自下而上是底片、盒边、滚边和有薄棉包覆的上片。
    seat = (
        (0.000, 0.786, 0.564, 0.052),
        (0.008, 0.866, 0.647, 0.054),
        (0.027, 0.906, 0.676, 0.060),
        (0.050, 0.918, 0.691, 0.061),
        (0.076, 0.916, 0.689, 0.060),
        (0.095, 0.901, 0.670, 0.058),
        (0.105, 0.869, 0.629, 0.056),
        (0.115, 0.782, 0.545, 0.055),
        (0.121, 0.586, 0.405, 0.057),
        (0.123, 0.352, 0.227, 0.057),
    )
    back = (
        (-0.082, 0.809, 0.346, 0.052),
        (-0.069, 0.880, 0.412, 0.055),
        (-0.047, 0.911, 0.434, 0.062),
        (-0.015, 0.917, 0.442, 0.065),
        (0.021, 0.912, 0.438, 0.066),
        (0.045, 0.895, 0.418, 0.064),
        (0.064, 0.841, 0.376, 0.068),
        (0.078, 0.720, 0.305, 0.069),
        (0.083, 0.535, 0.210, 0.069),
        (0.085, 0.310, 0.102, 0.042),
    )
    arm = (
        (0.000, 0.131, 0.717, 0.045),
        (0.018, 0.162, 0.753, 0.048),
        (0.048, 0.178, 0.777, 0.050),
        (0.146, 0.178, 0.779, 0.051),
        (0.238, 0.177, 0.775, 0.054),
        (0.280, 0.169, 0.758, 0.054),
        (0.302, 0.151, 0.722, 0.053),
        (0.315, 0.119, 0.667, 0.047),
        (0.325, 0.076, 0.567, 0.031),
        (0.327, 0.030, 0.427, 0.013),
    )
    back_height = .646
    if modern:
        back_height = .625
        back = [(z, w, d * .94, r) for z, w, d, r in back]
        arm_profile = []
        for z, width, depth, radius in arm:
            tapered = width - .026 * (z / .327) ** 2
            arm_profile.append((z * .84, tapered, depth, min(radius, tapered * .44)))
        arm = arm_profile
    for sign, side in ((-1, "左"), (1, "右")):
        yield from cover("坐垫_" + side, seat, 5, (sign * .462, -.105, DECK_HEIGHT), 0, fabric, thread)
        yield from cover("背垫_" + side, back, 5, (sign * .462, .223, back_height), pi / 2 - .18, fabric, thread)
        yield from cover("扶手_" + side, arm, 6, (sign * 1.008, -.032, .300), 0, fabric, thread)


def set_vertical_envelope(obj, bottom, top):
    # 在装配坐标系压低背框、抬高底围，同时保留坐高与四脚着地。
    points = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
    low, high = min(point.z for point in points), max(point.z for point in points)
    inverse = obj.matrix_world.inverted()
    for vertex, point in zip(obj.data.vertices, points, strict=True):
        point.z = bottom + (point.z - low) / (high - low) * (top - bottom)
        vertex.co = inverse @ point
    obj.data.update()


def refinish_fixed_cover(obj, fabric):
    # 固定外壳按实际轴向展开，与可拆套共用同一种布。
    for face in obj.data.polygons:
        normal_axis = max(range(3), key=lambda axis: abs(face.normal[axis]))
        u, v = [axis for axis in range(3) if axis != normal_axis]
        if (face.normal[normal_axis] < 0) != (normal_axis == 1):
            u, v = v, u
        for index in face.loop_indices:
            co = obj.data.vertices[obj.data.loops[index].vertex_index].co
            obj.data.uv_layers.active.data[index].uv = (co[u] / TILE, co[v] / TILE)
    obj.data.materials[0] = fabric


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--source", type=Path, default=ROOT / "assets/living-sofa/living-sofa.blend")
    cli.add_argument("--output", required=True, type=Path, help="独立输出目录")
    cli.add_argument("--modern", action="store_true", help=f"以原沙发为底，建立独立的新款 {MODERN}")
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1:])
    output = args.output.resolve()
    asset = MODERN if args.modern else ASSET
    if output.name != asset or output.is_relative_to(ROOT / "assets") or output == args.source.resolve().parent:
        cli.error(f"请指定正式库之外的 {asset} 输出目录")
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(args.source.resolve())) as (available, loaded):
        if ASSET not in available.collections:
            cli.error("源工程缺少沙发集合")
        loaded.collections = [ASSET]
    collection = loaded.collections[0]
    bpy.context.scene.collection.children.link(collection)
    collection.name = asset
    existing_shapes = ("坐垫", "背垫", "扶手")
    for obj in list(collection.objects):
        if obj.name.startswith(existing_shapes):
            bpy.data.objects.remove(obj, do_unlink=True)
    if args.modern:
        fabric, thread = woven_upholstery(output, "砾石暖灰", (.36, .316, .271), (.264, .235, .204))
        foot_finish = room_material("沙发_炭灰微砂粉末涂层", (.081, .079, .077), .44, .55)
    else:
        fabric, thread = woven_upholstery(output, "橄榄灰", (.153, .177, .112), (.105, .122, .077))
    bpy.context.view_layer.update()
    for obj in collection.objects:
        if obj.name.startswith("软包底座"):
            if args.modern:
                set_vertical_envelope(obj, .179, DECK_HEIGHT)
            else:
                top = max(vertex.co.z for vertex in obj.data.vertices)
                for vertex in obj.data.vertices:
                    if vertex.co.z == top:
                        vertex.co.z = DECK_HEIGHT - obj.location.z
                obj.data.update()
            refinish_fixed_cover(obj, fabric)
        elif obj.name.startswith("连续背框"):
            if args.modern:
                set_vertical_envelope(obj, .1734, .772)
            refinish_fixed_cover(obj, fabric)
        elif args.modern and obj.name.startswith("收分木脚"):
            set_vertical_envelope(obj, 0, .199)
            # 保持螺接位置，缩细为薄壁金属脚的截面。
            for vertex in obj.data.vertices:
                vertex.co.x *= .48
                vertex.co.y *= .48
            obj.data.update()
            obj.modifiers["触边倒圆"].width *= .48
            obj.data.materials[0] = foot_finish
            obj.name = obj.name.replace("收分木脚", "收分承重脚")
    for part in cushions(fabric, thread, modern=args.modern):
        bpy.context.scene.collection.objects.unlink(part)
        collection.objects.link(part)
    bpy.context.view_layer.update()
    bpy.ops.file.pack_all()
    bpy.data.libraries.write(str(output / f"{asset}.blend"), {collection}, fake_user=True, compress=True)
    bpy.ops.export_scene.gltf(filepath=str(output / f"{asset}.glb"), export_format="GLB", export_apply=True)


if __name__ == "__main__":
    main()
