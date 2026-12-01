"""制作餐桌陶杯、车线餐垫，并接续 S003 餐厨工程。"""

import argparse
from math import cos, hypot, pi, sin
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_a103_bowl_study import ceramic_vessel, material as glaze_material
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_living import LIBRARY, mesh_object, own_collection, place_new, room_material, write_asset_package
import texture_a019_study as textures


MUG = "A106"
MAT = "A107"
MAT_WIDTH, MAT_DEPTH = .420, .300
MAT_SURFACE = .0036
HEM_STITCH_OFFSET, HEM_STITCH_HEIGHT = .011, .00408
MAT_BODY = "餐垫_双层亚麻主体"
MAT_SEAM = "餐垫_四边锁线"
MAT_HEM_WIDTH = .0138
MUG_BODY = "马克杯_带圈足的空心杯身"
MUG_PROFILE = (
    (0.026, 0.0035), (0.030, 0.0035), (0.031, 0.002), (0.032, 0),
    (0.035, 0), (0.036, 0.0011), (0.036, 0.004), (0.038, 0.006),
    (0.040, 0.012), (0.042, 0.023), (0.045, 0.042), (0.046, 0.065),
    (0.045, 0.083), (0.045, 0.092), (0.0445, 0.094), (0.0435, 0.095),
    (0.0418, 0.095), (0.0405, 0.094), (0.040, 0.092), (0.040, 0.085),
    (0.041, 0.064), (0.040, 0.047), (0.038, 0.032), (0.035, 0.023),
    (0.030, 0.016), (0.024, 0.0145), (0.012, 0.014),
)
VIEWS = {
    "dining-table-setting": ((4.24, 5.73, 1.54), (6.13, 7.64, 0.73), 29),
    "table-setting-detail": ((6.96, 6.77, 1.36), (6.45, 7.25, 0.77), 44),
}


def mug():
    textures.OUTPUT = LIBRARY / MUG
    glaze = glaze_material("青灰石陶釉", (0.33, 0.42, 0.39), 0.27, 106)
    for node in glaze.node_tree.nodes:
        if node.type == "TEX_IMAGE":
            node.image.filepath = str(textures.OUTPUT / "textures" / bpy.path.basename(node.image.filepath))
            node.image.pack()
    clay = room_material("露胎圈足", (0.36, 0.26, 0.18), 0.65)
    cup = ceramic_vessel(
        glaze, clay, MUG_PROFILE, name=MUG_BODY, underside_z=0.0035,
        inner_floor_z=0.014, foot_height=0.004, planar_inner_row=24,
        uv_size=(0.12, 0.125), uv_repeats=2,
    )

    # 两端埋入厚壁，保留干净的内杯壁和贯通握孔。
    steps, sides = 48, 20
    vertices = []
    for step in range(steps + 1):
        angle = (step / steps - 0.5) * pi
        x = 0.038 + 0.003 * sin(angle) + 0.033 * cos(angle)
        z = 0.052 + 0.029 * sin(angle)
        tangent = Vector((0.003 * cos(angle) - 0.033 * sin(angle), 0, 0.029 * cos(angle)))
        normal = tangent.cross(Vector((0, 1, 0))).normalized()
        for side in range(sides):
            cross = 2 * pi * side / sides
            offset = normal * (0.007 * cos(cross)) + Vector((0, 0.0058 * sin(cross), 0))
            vertices.append(Vector((x, 0, z)) + offset)

    faces = [tuple(range(sides))]
    for step in range(steps):
        for side in range(sides):
            a = step * sides + side
            b = step * sides + (side + 1) % sides
            faces.append((b, a, a + sides, b + sides))
    faces.append(tuple(reversed(range(steps * sides, len(vertices)))))
    handle = mesh_object("马克杯_椭圆截面单柄", vertices, faces, [glaze])
    uv = handle.data.uv_layers.new(name="ceramic_uv")
    for face in handle.data.polygons:
        is_side = len(face.vertices) == 4
        face.use_smooth = is_side
        segment = (face.index - 1) % sides
        for loop in face.loop_indices:
            vertex = handle.data.loops[loop].vertex_index
            row, side = divmod(vertex, sides)
            if is_side:
                if segment == sides - 1 and side == 0:
                    side = sides
                uv.data[loop].uv = (side / sides, row / steps)
            else:
                angle = 2 * pi * side / sides
                uv.data[loop].uv = (0.5 + 0.15 * cos(angle), 0.5 + 0.15 * sin(angle))
    # 细分会抬高圈足，以评估网格的实际接触面作为资产原点。
    bpy.context.view_layer.update()
    evaluated = cup.evaluated_get(bpy.context.evaluated_depsgraph_get())
    bottom = min(vertex.co.z for vertex in evaluated.data.vertices)
    cup.location.z -= bottom
    handle.location.z -= bottom
    return [cup, handle]


def mat_body(linen, tile):
    from build_s003_lived_in import ring_surface

    profile = ((.398, .278, 0, .004), (.402, .282, .0008, .005),
               (.402, .282, .0027, .005), (.399, .279, MAT_SURFACE, .005))
    rings = [list(rounded_rectangle(*section, 12)) for section in profile]
    obj = ring_surface(MAT_BODY, rings, [linen], caps=(True, True))
    uv = obj.data.uv_layers.active
    for face in obj.data.polygons:
        for loop in face.loop_indices:
            x, y, _ = obj.data.vertices[obj.data.loops[loop].vertex_index].co
            uv.data[loop].uv = (x / tile, y / tile)
    return obj


def mat_binding(linen, tile):
    from build_s003_lived_in import ring_surface

    # 四条包边在转角斜接。每条由桌面侧连续折返到上层压线处。
    section = ((.0130, .00035), (.0034, .00010), (.0012, .00018), (.0003, .00074),
               (0, .00148), (.00014, .00237), (.0011, .00330), (.0027, .00390),
               (.0060, .00416), (HEM_STITCH_OFFSET, HEM_STITCH_HEIGHT), (.0130, .00385),
               (MAT_HEM_WIDTH, .00348), (.0122, .00290), (.0034, .00269), (.0020, .00151),
               (.0034, .00083), (.0122, .00078))
    distance = [0.]
    for a, b in zip(section, (*section[1:], section[0])):
        distance.append(distance[-1] + hypot(b[0] - a[0], b[1] - a[1]))
    sides = ((0, -1, MAT_DEPTH, MAT_WIDTH), (1, 0, MAT_WIDTH, MAT_DEPTH),
             (0, 1, MAT_DEPTH, MAT_WIDTH), (-1, 0, MAT_WIDTH, MAT_DEPTH))
    for index, (x, y, width, length) in enumerate(sides, 1):
        outer, direction = Vector((x, y, 0)), Vector((y, -x, 0))
        rings = [[outer * (width / 2 - inset) + direction * ((length / 2 - inset - .00012) * (step / 12 - 1))
                  + Vector((0, 0, z)) for inset, z in section] for step in range(25)]
        obj = ring_surface(f"餐垫_{index}边斜接折包", rings, [linen], caps=(True, True))
        uv = obj.data.uv_layers.active
        for face in obj.data.polygons:
            for loop in face.loop_indices:
                vertex_index = obj.data.loops[loop].vertex_index
                vertex = obj.data.vertices[vertex_index].co
                column = vertex_index % len(section)
                if len(face.vertices) == 4:
                    if column == 0 and face.index % len(section) == len(section) - 1:
                        column = len(section)
                    u, v = vertex.dot(direction), distance[column]
                else:
                    u, v = vertex.dot(outer), vertex.z
                uv.data[loop].uv = (u / tile, v / tile)
        yield obj


def placemat():
    from build_s003_kitchen_linen import fabric_lockstitch
    from texture_s003_plain_weave import TILE, plain_weave_materials

    with TemporaryDirectory(prefix="house-placemat-weave-") as temp:
        linen, binding = plain_weave_materials(Path(temp), MAT, "餐垫", (
            ("亚麻原色主体", (.48, .380, .269), (.529, .434, .332)),
            ("剪裁斜接包条", (.437, .343, .240), (.479, .383, .282)),
        ))
    thread = room_material("餐垫_同色缝线", (.383, .296, .205), .82)
    up, x_dir, y_dir = Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 1, 0))

    def stitch_point(x, y):
        point = Vector((x, y, HEM_STITCH_HEIGHT))
        return point, point, up, x_dir, y_dir

    w, d = MAT_WIDTH / 2 - HEM_STITCH_OFFSET, MAT_DEPTH / 2 - HEM_STITCH_OFFSET
    lines = (("x", -d, -w, w), ("x", d, -w, w), ("s", -w, -d, d), ("s", w, -d, d))
    stitches = fabric_lockstitch(MAT_SEAM, thread, stitch_point, lines, .0031)
    return [mat_body(linen, TILE), *mat_binding(binding, TILE), stitches]


def place_repeated(asset, objects, positions):
    origin, angle = positions[0]
    place_new(asset, objects, origin, angle)
    scene = bpy.context.scene
    original = scene.objects[asset]
    for position, angle in positions[1:]:
        instance = original.copy()
        scene.collection.objects.link(instance)
        instance.location = position
        instance.rotation_euler.z = angle


def mug_foot_points(mug, depsgraph):
    from build_s003_kitchen_utensil_rail import collection_space

    obj = mug.instance_collection.objects[MUG_BODY].evaluated_get(depsgraph)
    pose = collection_space(mug) @ obj.matrix_world
    mesh = obj.to_mesh()
    try:
        points = [pose @ vertex.co for vertex in mesh.vertices]
    finally:
        obj.to_mesh_clear()
    low = min(point.z for point in points)
    return [point for point in points if point.z <= low + .00008]


def align_mugs_to_mats(mugs, mats):
    from build_s003_kitchen_utensil_rail import collection_space

    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for mug in mugs:
        mat = min(mats, key=lambda obj: (obj.location.xy - mug.location.xy).length_squared)
        pose = collection_space(mat)
        inverse = pose.inverted()
        footprint = [inverse @ point for point in mug_foot_points(mug, depsgraph)]
        inset = MAT_HEM_WIDTH + .002
        offset = Vector((0, 0, 0))
        for axis, half in enumerate((MAT_WIDTH / 2 - inset, MAT_DEPTH / 2 - inset)):
            minimum = min(point[axis] for point in footprint)
            maximum = max(point[axis] for point in footprint)
            offset[axis] = max(-half - minimum, 0) + min(half - maximum, 0)
        shift = pose.to_3x3() @ offset
        mug.location += shift
        if shift.length > .00001:
            print(f"{mug.name} 按圈足边界平移 {shift.x*1000:.2f}, {shift.y*1000:.2f} mm。", flush=True)
    bpy.context.view_layer.update()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=ROOT / "stages/S003/dining-seating/house.blend")
    parser.add_argument("--output", type=Path, default=ROOT / "stages/S003/table-setting/house.blend")
    parser.add_argument("--renders", type=Path, default=ROOT / "renders/S003")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--mat-candidate", type=Path)
    modes.add_argument("--fit-mat-cups", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.mat_candidate:
        folder = args.mat_candidate.resolve()
        if folder.name != MAT or folder.is_relative_to(LIBRARY):
            parser.error("请在正式资产库之外指定 A107 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(MAT, placemat(), (0, 0, 0)), folder)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error("输出工程需与输入工程分开")

    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    if args.fit_mat_cups:
        from check_s003_breakfast_plate import linked_asset_roots

        mats, mugs = linked_asset_roots(MAT, None), linked_asset_roots(MUG, None)
        if len(mats) != 4 or not mugs:
            raise ValueError("餐垫和马克杯须安装在正式餐桌")
        align_mugs_to_mats(mugs, mats)
        output.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
        return
    if not scene.objects.get("dining-chair") or scene.objects.get(MUG) or scene.objects.get(MAT):
        raise RuntimeError("输入工程须含正式餐椅，且餐桌新资产尚未安装")
    table = scene.objects["dining-table"]
    top = table.instance_collection.objects["餐桌_整板桌面"]
    table_top = max((table.matrix_world @ top.matrix_world @ Vector(corner)).z for corner in top.bound_box)
    mat = placemat()
    mats, mugs = [], []
    for row in (-1, 1):
        for col in (-1, 1):
            center = table.location + Vector((col * 0.45, row * 0.225, 0))
            center.z = table_top
            mats.append((center, row * col * 0.013))
            if row == -1 or col == 1:
                cups = center + Vector((0.085, -row * 0.056, MAT_SURFACE))
                mugs.append((cups, row * 0.27 + col * 0.23))
    place_repeated(MAT, mat, mats)
    place_repeated(MUG, mug(), mugs)
    cameras = {name: scene_camera(scene, name, *view) for name, view in VIEWS.items()}
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)

    render_dir = args.renders.resolve()
    render_dir.mkdir(parents=True, exist_ok=True)
    for name, camera in cameras.items():
        scene.camera = camera
        scene.render.filepath = str(render_dir / f"{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
