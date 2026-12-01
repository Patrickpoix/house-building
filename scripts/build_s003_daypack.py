"""制作 16 L 帆布日用双肩包，按玄关换鞋凳校验尺寸与接触。"""

import argparse
from math import ceil, cos, exp, hypot, pi, sin, tau
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bedroom import STAGES
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import rod
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, RENDERS, mesh_object, own_collection, place_new, room_material, write_asset_package
from texture_s003_plain_weave import TILE, plain_weave_materials


ASSET = "A209"
VIEW = "entry-daypack"
DUCK_TILE, WEBBING_TILE = .60 * TILE, .86 * TILE


def daypack_fabric():
    with TemporaryDirectory(prefix="house-daypack-weave-") as folder:
        canvas, webbing = plain_weave_materials(Path(folder), ASSET, "双肩包", (
            ("蜡浸棉帆布", (.343, .197, .074), (.379, .227, .097)),
            ("橄榄密织带", (.091, .103, .058), (.111, .122, .076)),
        ))
    nodes = canvas.node_tree.nodes
    shader = nodes["Principled BSDF"]
    shader.inputs["Coat Weight"].default_value = .17
    shader.inputs["Coat Roughness"].default_value = .52
    shader.inputs["Sheen Weight"].default_value = .075
    nodes.get("Normal Map").inputs["Strength"].default_value = .39
    return canvas, webbing


def panel_outline(width, z0, z1, lower, upper):
    corners = ((width - lower, z0 + lower, lower, -pi / 2),
               (width - upper, z1 - upper, upper, 0),
               (-width + upper, z1 - upper, upper, pi / 2),
               (-width + lower, z0 + lower, lower, pi))
    arc = [(x + radius * cos(angle + i * pi / 20), z + radius * sin(angle + i * pi / 20))
           for x, z, radius, angle in corners for i in range(11)]
    profile = []
    for (xa, za), (xb, zb) in zip(arc, arc[1:] + arc[:1]):
        count = max(1, ceil(hypot(xb - xa, zb - za) / 0.010))
        profile.extend((xa + (xb - xa) * i / count, za + (zb - za) * i / count) for i in range(count))
    return profile


def cloth_panel(name, outline, stations, center_z, cloth, depth):
    rings = []
    for magnitude, y in stations:
        ring = []
        for x, z in outline:
            x *= magnitude
            z = center_z + magnitude * (z - center_z)
            # 前片重量由底边和拉链侧围承托，松量向着两个底角折回。
            lower_fold = exp(-((z - center_z + .080) / .096)**2)
            side_fold = exp(-((x + .087 - .30 * z) / .027)**2)
            opposite = exp(-((x - .093 + .24 * z) / .029)**2)
            stretched = exp(-((x - .012) / .096)**2 - ((z - center_z - .036) / .118)**2)
            hang = .98 * lower_fold * side_fold + .72 * lower_fold * opposite - .42 * stretched
            y_offset = depth * hang * min(1, max(0, -y / .054))
            ring.append((x, y + y_offset, z))
        rings.append(ring)
    part = ring_surface(name, rings, [cloth], caps=(True, True))
    columns = len(outline)
    uv = part.data.uv_layers.active
    arclength = [0.0]
    for first, second in zip(outline, outline[1:] + outline[:1]):
        arclength.append(arclength[-1] + hypot(second[0] - first[0], second[1] - first[1]))
    for face in part.data.polygons:
        face.use_smooth = True
        panel_face = abs(face.normal.y) > 0.63
        for loop in face.loop_indices:
            index = part.data.loops[loop].vertex_index
            row, col = divmod(index, columns)
            x, y, z = rings[row][col]
            if panel_face:
                uv.data[loop].uv = (x / DUCK_TILE, z / DUCK_TILE)
            else:
                seam_col = columns if col == 0 and face.index % columns == columns - 1 else col
                uv.data[loop].uv = (arclength[seam_col] / DUCK_TILE, y / DUCK_TILE)
    return part, rings


def zipper(name, path, binding, teeth):
    track = tube(f"{name}_包边底带", path, 0.0031, binding, 12)
    verts, faces = [], []
    lengths = [0.0]
    for a, b in zip(path, path[1:]):
        lengths.append(lengths[-1] + (Vector(b) - Vector(a)).length)
    scale_webbing_uv(track, tau * .0031, lengths[-1])
    distance = 0.002
    for a, b, start, stop in zip(path, path[1:], lengths, lengths[1:]):
        direction = (Vector(b) - Vector(a)).normalized()
        across = Vector((-direction.z, 0, direction.x))
        while distance < stop:
            center = Vector(a) + (distance - start) * direction
            index = len(verts)
            for y in (-0.00365, -0.0022):
                for along, side in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    verts.append(center + 0.00078 * along * direction + 0.0021 * side * across + Vector((0, y, 0)))
            faces.extend(tuple(index + i for i in face) for face in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                                                                     (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)))
            distance += 0.0028
    part = mesh_object(f"{name}_啮合齿", verts, faces, [teeth])
    uv = part.data.uv_layers.new(name="拉链UV")
    for loop in part.data.loops:
        co = verts[loop.vertex_index]
        uv.data[loop.index].uv = (co.x / 0.30, co.z / 0.44)
    return [track, part]


def zip_pull(name, x, y, z, material):
    tab = [(x - 0.006, y, z - 0.020), (x + 0.006, y, z - 0.020), (x + 0.0043, y + 0.002, z - 0.003),
           (x - 0.0043, y + 0.002, z - 0.003), (x - 0.006, y, z - 0.020)]
    return [rounded_box(f"{name}_滑块", (x, y + 0.003, z), (0.010, 0.007, 0.007), 0.0014, material),
            tube(f"{name}_中空拉片", tab, 0.00155, material)]


def shoulder_strap(sign, fabric, binding, hardware):
    def center(t):
        return sign * (0.047 + 0.055 * t ** 1.4), 0.068 + 0.062 * sin(pi * t) ** 0.93, 0.392 - 0.355 * t

    buckle_at = .87
    rings = []
    seams = [[], []]
    for i in range(41):
        t = buckle_at * i / 40
        x, y, z = center(t)
        fill = sin(pi * i / 40) ** 0.78
        width = 0.014 + 0.009 * fill
        thickness = 0.0019 + 0.006 * fill
        rings.append([(x + width * cos(a), y - thickness * sin(a), z) for a in (tau * k / 32 for k in range(32))])
        for side, seam in zip((-1, 1), seams):
            seam.append((x + 0.78 * side * width, y + 0.64 * thickness, z))
    strap = ring_surface("双肩包_独立软垫肩带", rings, [fabric], caps=(True, True))
    scale_webbing_uv(strap, .115, .33)
    parts = [strap,
             *(tube("双肩包_肩带压线", seam, 0.00065, binding, 8) for seam in seams)]
    x, y, strap_end = center(buckle_at)
    z = strap_end - .010
    frame = [(x - .016, y, z - .010), (x + .016, y, z - .010), (x + .016, y, z + .010),
             (x - .016, y, z + .010), (x - .016, y, z - .010)]
    # 底角织带由背片内穿出，绕过调节框中杆再自然回垂。
    path = ((x + sign * .015, .070, .024), (x + sign * .013, .079, .032),
            (x + sign * .008, .087, .043), (x + sign * .004, y - .004, z - .016),
            (x, y - .004, z - .004), (x, y - .003, z + .001), (x, y, z + .003),
            (x, y + .003, z + .001), (x, y + .004, z - .004),
            (x, y + .006, z - .018), (x + sign * .002, y + .004, z - .034))
    angles = [tau * k / 24 for k in range(24)]
    web_rings = []
    for i, point in enumerate(path):
        center_point = Vector(point)
        tangent = Vector(path[min(i + 1, len(path) - 1)]) - Vector(path[max(i - 1, 0)])
        normal = Vector((0, tangent.z, -tangent.y)).normalized()
        web_rings.append([center_point + Vector((.012 * cos(angle), 0, 0)) + .001 * sin(angle) * normal
                          for angle in angles])
    lower_webbing = ring_surface("双肩包_底角回穿织带", web_rings, [fabric], caps=(True, True))
    length = sum((Vector(b) - Vector(a)).length for a, b in zip(path, path[1:]))
    scale_webbing_uv(lower_webbing, .049, length)
    parts.extend([tube("双肩包_肩带日字调节框", frame, 0.0020, hardware),
                  rod("双肩包_肩带调节横杠", (x - 0.016, y, z), (x + 0.016, y, z), 0.002, hardware),
                  lower_webbing])
    return parts


def scale_webbing_uv(part, circumference, length):
    for coord in part.data.uv_layers.active.data:
        coord.uv = (coord.uv.x * circumference / WEBBING_TILE, coord.uv.y * length / WEBBING_TILE)


def daypack():
    canvas, webbing = daypack_fabric()
    thread = room_material("双肩包_同色棕褐车缝线", (0.20, 0.107, 0.040), 0.78)
    dark = room_material("双肩包_枪灰拉链与金属框", (0.106, 0.111, 0.088), 0.53, 0.62)
    outline = panel_outline(0.14, 0, 0.420, 0.023, 0.102)
    panels = ((0.12, 0.077), (0.56, 0.077), (0.84, 0.075), (0.97, 0.066), (1.00, 0.047),
              (1.00, -0.048), (0.975, -0.064), (0.912, -0.073), (0.73, -0.081), (0.48, -0.084),
              (0.23, -0.0848), (0.077, -0.085), (0.013, -0.0851))
    body, rings = cloth_panel("双肩包_有受力起伏的前后及侧片", outline, panels, 0.210, canvas, 0.012)
    parts = [body]
    for border in (rings[3], rings[6]):
        parts.append(tube("双肩包_连续细滚边", [*border, border[0]], 0.00115, thread, 10))
    main_zip = [(x, y - 0.0022, z) for x, y, z in rings[7] if z > 0.164]
    parts.extend(zipper("双肩包_主舱双向拉链", main_zip, webbing, dark))
    crown = max(point[2] for point in main_zip)
    for center in (-0.010, 0.010):
        x, y, z = min((point for point in main_zip if point[2] > crown - .005), key=lambda point: abs(point[0] - center))
        parts.extend(zip_pull("双肩包_主舱拉片", x, y - .0050, z, dark))
    pocket = panel_outline(0.110, 0.033, 0.175, 0.018, 0.017)
    pouch, pocket_rings = cloth_panel("双肩包_前侧浅袋与上沿", pocket,
                                     ((.98, -.065), (1, -.078), (.96, -.087), (.83, -.093),
                                      (.50, -.0953), (.17, -.096), (.015, -.0961)),
                                     0.104, canvas, 0.0048)
    parts.append(pouch)
    border = pocket_rings[2]
    parts.append(tube("双肩包_前袋缝边", [*border, border[0]], 0.0010, thread, 8))
    bpy.context.view_layer.update()
    surface = BVHTree.FromObject(pouch, bpy.context.evaluated_depsgraph_get())
    pocket_zip = []
    for i in range(45):
        t = i / 22 - 1
        start = Vector((.089 * t, -.135, .151 - .0018 * (1 - t * t)))
        surface_point, _, _, _ = surface.ray_cast(start, Vector((0, 1, 0)), .08)
        if surface_point is None:
            raise ValueError("前袋拉链超出实际裁片")
        pocket_zip.append(surface_point - Vector((0, .0022, 0)))
    parts.extend(zipper("双肩包_前袋横链", pocket_zip, webbing, dark))
    x, y, z = pocket_zip[4]
    parts.extend(zip_pull("双肩包_前袋拉片", x, y - .0050, z, dark))
    for sign in (-1, 1):
        parts.extend(shoulder_strap(sign, webbing, thread, dark))
    handle_rings = []
    for i in range(37):
        p = pi * i / 36
        handle_rings.append([((0.058 + 0.0023 * cos(a)) * cos(p), 0.044 + 0.013 * sin(a),
                             0.402 + (0.070 + 0.0023 * cos(a)) * sin(p)) for a in (tau * k / 24 for k in range(24))])
    handle = ring_surface("双肩包_车缝织带提手", handle_rings, [webbing], caps=(True, True))
    scale_webbing_uv(handle, .056, .208)
    parts.append(handle)
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=STAGES / "cooking-tools/house.blend")
    parser.add_argument("--output", type=Path, default=STAGES / "entry-daypack/house.blend")
    parser.add_argument("--build-only", action="store_true")
    parser.add_argument("--candidate", type=Path, help="在正式库外生成双肩包候选")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.candidate:
        folder = args.candidate.resolve()
        if folder.name != ASSET or folder.is_relative_to(LIBRARY):
            parser.error(f"请在正式资产库之外指定 {ASSET} 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(ASSET, daypack(), (0, 0, 0)), folder)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error("输出工程需与输入工程分开")
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    bench = scene.objects["entry-bench"]
    top = max((bench.matrix_world @ obj.matrix_world @ Vector(corner)).z
              for obj in bench.instance_collection.all_objects if obj.type == "MESH" for corner in obj.bound_box)
    place_new(ASSET, daypack(), (7.25, 2.39, top), pi / 2)
    scene.camera = scene_camera(scene, VIEW, (8.18, 2.06, 1.20), (7.26, 2.39, top + 0.215), 49)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    if not args.build_only:
        scene.render.filepath = str(RENDERS / f"{VIEW}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
