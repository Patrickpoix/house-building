"""制作餐桌陶杯、车线餐垫，并接续 S003 餐厨工程。"""

import argparse
from itertools import pairwise
from math import atan2, cos, hypot, sin, tau
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import bpy
from mathutils import Vector
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_a103_bowl_study import ceramic_vessel, packed_glaze
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_living import LIBRARY, mesh_object, own_collection, place_new, room_material, write_asset_package
from texture_a019_study import RESOLUTION, save_image


MUG = "A106"
MAT = "A107"
MAT_WIDTH, MAT_DEPTH = .420, .300
MAT_SURFACE = .0036
HEM_STITCH_OFFSET, HEM_STITCH_HEIGHT = .011, .00408
MAT_BODY = "餐垫_双层亚麻主体"
MAT_SEAM = "餐垫_四边锁线"
MAT_HEM_WIDTH = .0138
MUG_BODY = "马克杯_带圈足的空心杯身"
MUG_LOWER_SOCKET = (.017, .021, .025, .029, .033)
MUG_UPPER_SOCKET = (.069, .073, .077, .081, .085)
MUG_PROFILE = (
    (0.026, 0.0035), (0.030, 0.0035), (0.031, 0.002), (0.032, 0),
    (0.035, 0), (0.036, 0.0011), (0.036, 0.004), (0.038, 0.006),
    (0.040, 0.012), *zip((.041, .04175, .04247, .04318, .04376), MUG_LOWER_SOCKET, strict=True),
    (0.045, 0.042), (0.046, 0.065),
    *zip((.04590, .04563, .04530, .04508, .045), MUG_UPPER_SOCKET, strict=True),
    (0.045, 0.092), (0.0445, 0.094), (0.0435, 0.095),
    (0.0418, 0.095), (0.0405, 0.094), (0.040, 0.092), (0.040, 0.085),
    (0.041, 0.064), (0.040, 0.047), (0.038, 0.032), (0.035, 0.023),
    (0.030, 0.016), (0.024, 0.0145), (0.012, 0.014),
)
VIEWS = {
    "dining-table-setting": ((4.24, 5.73, 1.54), (6.13, 7.64, 0.73), 29),
    "table-setting-detail": ((6.96, 6.77, 1.36), (6.45, 7.25, 0.77), 44),
}


def mug_glaze():
    glaze = packed_glaze(LIBRARY / MUG, "青灰石陶釉")
    nodes = glaze.node_tree.nodes
    shader = nodes["Principled BSDF"]
    shader.inputs["Coat Weight"].default_value = .16
    shader.inputs["Coat Roughness"].default_value = .23
    # 釉内矿物颗粒以圆形色晕呈现，尺寸小于半毫米，保持表面平滑。
    rng = np.random.default_rng(106)
    pigment = np.zeros((RESOLUTION, RESOLUTION), dtype=np.float32)
    offsets = np.arange(-8, 9)
    for row, col in rng.integers(0, RESOLUTION, size=(770, 2)):
        size = rng.uniform(1.15, 2.65)
        x = (offsets[None, :] - rng.uniform(-.5, .5)) / size
        y = (offsets[:, None] - rng.uniform(-.5, .5)) / (size * rng.uniform(.77, 1.23))
        spot = rng.uniform(.16, .35) * np.exp(-.5 * (x*x + y*y))
        patch = np.ix_((row + offsets) % RESOLUTION, (col + offsets) % RESOLUTION)
        pigment[patch] = np.maximum(pigment[patch], spot)
    phase = np.linspace(0, tau, RESOLUTION, endpoint=False, dtype=np.float32)
    flow = .016 * np.cos(2 * phase[:, None] + .25 * np.sin(phase[None, :]))
    color = (1 + flow - pigment)[:, :, None] * np.array((.33, .42, .39), dtype=np.float32)
    roughness = .283 + .26 * flow + .025 * pigment
    with TemporaryDirectory(prefix="house-mug-glaze-") as folder:
        output = Path(folder)
        nodes["PBR_BaseColor"].image = save_image("A106_青灰矿物釉_BaseColor", color, False, output=output, pack=True)
        nodes["PBR_Roughness"].image = save_image("A106_青灰矿物釉_Roughness", roughness, True, output=output, pack=True)
    return glaze


def mug():
    glaze = mug_glaze()
    clay = room_material("露胎圈足", (0.36, 0.26, 0.18), 0.65)
    source = ceramic_vessel(
        glaze, clay, MUG_PROFILE, name=MUG_BODY, underside_z=0.0035,
        inner_floor_z=0.014, foot_height=0.004, planar_inner_row=len(MUG_PROFILE) - 3,
        uv_size=(0.12, 0.125), uv_repeats=2,
    )
    mesh = source.data
    sides = (len(mesh.vertices) - 2) // len(MUG_PROFILE)
    half_columns = 4
    height = len(MUG_UPPER_SOCKET) - 1
    upper, lower = [next(i for i, (_, z) in enumerate(MUG_PROFILE) if z == socket[0])
                    for socket in (MUG_UPPER_SOCKET, MUG_LOWER_SOCKET)]
    vertices = [v.co.copy() for v in mesh.vertices]
    polygons, uv_faces, indices = [], [], []
    for face in mesh.polygons:
        row, col = divmod(face.index - sides, sides)
        if ((col < half_columns or col >= sides - half_columns)
                and (upper <= row < upper + height or lower <= row < lower + height)):
            continue
        polygons.append(tuple(face.vertices))
        uv_faces.append([tuple(mesh.uv_layers.active.data[index].uv) for index in face.loop_indices])
        indices.append(face.material_index)

    # 两个柄脚沿杯壁开环，与截面放样共用顶点，保持釉面高光连续。
    outline = [(col, 0) for col in range(-half_columns, half_columns)]
    outline.extend((half_columns, row) for row in range(height))
    outline.extend((col, height) for col in range(half_columns, -half_columns, -1))
    outline.extend((-half_columns, row) for row in range(height, 0, -1))
    angles = [atan2(2 * row / height - 1, col / half_columns) for col, row in outline]
    centers = (
        (.0453, .077, .009, .008), (.0505, .0776, .0076, .0071),
        (.0564, .0768, .0068, .0066), (.0634, .0740, .0062, .0064),
        (.0688, .0692, .0058, .0063), (.0722, .0630, .0057, .0063),
        (.0732, .0555, .0056, .0062), (.0724, .0477, .0056, .0061),
        (.0692, .0406, .0057, .0061), (.0641, .0346, .0059, .0062),
        (.0577, .0299, .0063, .0064), (.0519, .0267, .0067, .0067),
        (.0472, .0256, .0074, .0073), (.0425, .025, .0084, .008),
    )
    handle = [[1 + (upper + row) * sides + col % sides for col, row in outline]]
    across = Vector((0, 1, 0))
    lengths = [0.0]
    for before, current, after in zip(centers, centers[1:], centers[2:]):
        x, z, width, depth = current
        normal = Vector((after[0] - before[0], 0, after[1] - before[1])).normalized().cross(across)
        handle.append(list(range(len(vertices), len(vertices) + len(angles))))
        vertices.extend(Vector((x, 0, z)) + width * cos(a) * across + depth * sin(a) * normal for a in angles)
        lengths.append(lengths[-1] + hypot(x - before[0], z - before[1]))
    handle.append([1 + (lower + height - row) * sides + col % sides for col, row in outline])
    lengths.append(lengths[-1] + hypot(centers[-1][0] - centers[-2][0], centers[-1][1] - centers[-2][1]))
    for row, (first, last) in enumerate(pairwise(handle)):
        lo, hi = (lengths[index] / .125 for index in (row, row + 1))
        for col in range(len(angles)):
            following = (col + 1) % len(angles)
            left, right = (0.29 * index / len(angles) for index in (col, col + 1))
            polygons.append((first[col], first[following], last[following], last[col]))
            uv_faces.append(((left, lo), (right, lo), (right, hi), (left, hi)))
            indices.append(0)

    bpy.data.objects.remove(source, do_unlink=True)
    used = sorted({index for face in polygons for index in face})
    remap = {old: new for new, old in enumerate(used)}
    cup = mesh_object(MUG_BODY, [vertices[index] for index in used],
                      [tuple(remap[index] for index in face) for face in polygons], [glaze, clay])
    uv = cup.data.uv_layers.new(name="陶胎釉面与柄脚 UV")
    for face, coords, slot in zip(cup.data.polygons, uv_faces, indices, strict=True):
        face.use_smooth = True
        face.material_index = slot
        for loop, coord in zip(face.loop_indices, coords, strict=True):
            uv.data[loop].uv = coord
    smooth = cup.modifiers.new("烧成曲面", "SUBSURF")
    smooth.levels = smooth.render_levels = 2
    heel = cup.vertex_groups.new(name="上下柄脚")
    joints = (Vector((.046, 0, .077)), Vector((.043, 0, .025)))
    for vertex in cup.data.vertices:
        distance = min((vertex.co - joint).length for joint in joints)
        if vertex.co.x > .042 and distance < .016:
            heel.add([vertex.index], min(1, (.016 - distance) / .009), "REPLACE")
    roundover = cup.modifiers.new("湿接柄脚圆顺", "SMOOTH")
    roundover.vertex_group = heel.name
    roundover.factor, roundover.iterations = .58, 5
    bpy.context.view_layer.update()
    evaluated = cup.evaluated_get(bpy.context.evaluated_depsgraph_get())
    cup.location.z -= min(vertex.co.z for vertex in evaluated.data.vertices)
    bpy.context.view_layer.update()
    return [cup]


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
    modes.add_argument("--mug-candidate", type=Path)
    modes.add_argument("--fit-mat-cups", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    candidate = args.mat_candidate or args.mug_candidate
    if candidate:
        asset, build = (MAT, placemat) if args.mat_candidate else (MUG, mug)
        folder = candidate.resolve()
        if folder.name != asset or folder.is_relative_to(LIBRARY):
            parser.error(f"请在正式资产库之外指定 {asset} 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(asset, build(), (0, 0, 0)), folder)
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
