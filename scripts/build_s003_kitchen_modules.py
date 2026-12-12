"""发布一体开孔石英台面、壁挂层架和穿孔洗滤篮。"""

import argparse
from math import asin, atan2, cos, dist, hypot, pi, sin, sqrt, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bedroom import STAGES
from build_s003_bookshelf_study import board, drill, white_oak_material
from build_s003_cooking_station import satin_steel
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import lathe
from build_s003_lived_in import ring_surface
from build_s003_living import (
    LIBRARY, RENDERS, cylinder, mesh_object, own_collection, place_new, publish_asset, room_material,
    write_asset_package,
)
from build_s003_quartz_surface import SEAM, fit_corner
from build_s003_sink_tap import TAP, drill_tap_hole

WORKTOP, SHELF, COLANDER = "A186", "A187", "A188"
FINE_COLANDER = "A352"
FLOATING_SHELF = "A354"
COLANDER_RADIUS, COLANDER_FLOOR, COLANDER_LIP = .122, .015, .104
COLANDER_EDGE_T = 1.42
PUNCH_COLUMNS, PUNCH_ROWS, PUNCH_BORDER = 36, 9, 6
NORTH_TOP = "餐厨_北侧一体开孔台面"
EAST_TOP = "餐厨_东侧台面"
VIEWS = {
    "kitchen-quartz-and-sink": ((7.19, 8.64, 1.52), (8.04, 9.47, 0.95), 37),
    "kitchen-open-shelf": ((8.47, 8.34, 1.78), (9.27, 9.68, 2.06), 39),
    "kitchen-colander": ((8.77, 7.65, 1.46), (9.39, 7.43, 1.02), 45),
}


def publish_worktop(scene):
    north, east = (scene.objects[name] for name in (NORTH_TOP, EAST_TOP))
    points = [part.matrix_world @ Vector(p) for part in (north, east) for p in part.bound_box]
    low = Vector(min(p[i] for p in points) for i in range(3))
    high = Vector(max(p[i] for p in points) for i in range(3))
    origin = Vector((*((low + high) / 2)[:2], low.z))
    seam = fit_corner(north, east)
    publish_asset(WORKTOP, [north, east, seam], origin)


def wall_shelf():
    oak, _ = white_oak_material("餐厨层架_油封白橡", "WoodUV")
    enamel = room_material("餐厨层架_深苔色粉末涂层", (0.13, 0.165, 0.143), 0.47, 0.15)
    screw_mat = room_material("餐厨层架_磷化螺钉", (0.092, 0.089, 0.081), 0.45, 0.61)
    panel = board("壁挂层架_实木层板", (0, -0.126, 0.018), (1.020, 0.246, 0.038), oak, 0, 0.27)
    panel.modifiers[0].width = 0.0035
    parts = [panel]
    for x in (-0.353, 0.353):
        parts.append(rounded_box("壁挂层架_长圆背板", (x, -0.005, -0.058), (0.052, 0.010, 0.162), 0.004, enamel))
        parts.append(rounded_box("壁挂层架_板下承托角钢", (x, -0.108, -0.009), (0.038, 0.207, 0.019), 0.003, enamel))
        brace = rounded_box("壁挂层架_斜向传力撑", (x, -0.086, -0.065), (0.020, 0.191, 0.017), 0.003, enamel)
        brace.rotation_euler.x = -0.65
        parts.append(brace)
        for z in (-0.097, 0.005):
            screw = cylinder("壁挂层架_墙装五金", (x, -0.010, z), 0.006, 0.004, screw_mat, vertices=24)
            screw.rotation_euler.x = pi / 2
            parts.append(screw)
    return parts


def floating_shelf():
    oak, _ = white_oak_material("悬浮层架_弯覆白橡", "分面UV")
    steel = room_material("悬浮层架_喷砂钢", (.25, .235, .22), .41, .81)
    # 两个前角用大圆弧绕回侧面，背边保持平直，避开原有层板灯。
    def outline(inset, z):
        points = [(-.510 + inset, -.003 - inset, z)]
        for side in (-1, 1):
            for i in range(41):
                angle = (i / 40 + (1 if side > 0 else 0)) * pi / 2
                points.append((side * .426 - (.084 - inset) * cos(angle),
                               -.165 - (.084 - inset) * sin(angle), z))
        points.append((.510 - inset, -.003 - inset, z))
        return points

    section = ((.004, -.001), (.002, -.00046), (.00054, .001), (0, .003),
               (0, .042), (.00027, .043), (.001, .04373), (.002, .044),
               (.005, .044), (.006, .04373), (.00673, .043), (.007, .042),
               (.007, .039), (.00759, .03759), (.009, .037))
    rings = [outline(*pair) for pair in section]
    plank = ring_surface("悬浮层架_弯木浅沿", rings, [oak], caps=(True, True))
    mesh = plank.data
    uv = mesh.uv_layers.active.data
    # 弯边按累计弧长展开，让木纹在转角处连续。
    lengths = [0.]
    for a, b in zip(rings[3], rings[3][1:]):
        lengths.append(lengths[-1] + dist(a, b))
    for face in mesh.polygons:
        for index in face.loop_indices:
            vertex = mesh.loops[index].vertex_index
            x, y, z = mesh.vertices[vertex].co
            if len(face.vertices) != 4:
                coords = (.5 + y/.57, .5 + x/1.25)
            elif face.index % len(lengths) == len(lengths) - 1:
                coords = (.27 + z/.57, .5 + x/1.25)
            else:
                row, col = divmod(vertex, len(lengths))
                coords = (.27 + (z if row < 8 else .088 - z)/.57, lengths[col]/1.25)
            uv[index].uv = coords
    parts = [plank]
    bores = []
    for x in (-.34, .34):
        plate = rounded_box("悬浮层架_贴墙暗座", (x, -.0015, .018), (.112, .003, .031), .00065, steel)
        drill(plate, [((x + dx, -.0015, .018), .0028, .009) for dx in (-.041, .041)],
              (pi/2, 0, 0), steel)
        rod = cylinder("悬浮层架_暗托芯杆", (x, -.0865, .018), .006, .167, steel, vertices=64)
        rod.rotation_euler.x = pi/2
        bores.append(((x, -.084, .018), .00615, .176))
        parts.extend([plate, rod])
    drill(plank, bores, (pi/2, 0, 0), oak, sides=64)
    return parts


def edit_worktop_package(scene, destination, *, refinish_corner):
    root = scene.objects[WORKTOP]
    instance = root.instance_collection
    source = Path(bpy.path.abspath(instance.library.filepath))
    with bpy.data.libraries.load(str(source), link=False) as (_, loaded):
        loaded.collections = [WORKTOP]
    worktop = loaded.collections[0]
    scene.collection.children.link(worktop)
    bpy.context.view_layer.update()
    north = worktop.objects[NORTH_TOP]
    if refinish_corner:
        old_seam = worktop.objects.get(SEAM)
        if old_seam is not None:
            bpy.data.objects.remove(old_seam, do_unlink=True)
        seam = fit_corner(north, worktop.objects[EAST_TOP])
        worktop.objects.link(seam)
        scene.collection.objects.unlink(seam)
    else:
        local = root.matrix_world @ Matrix.Translation(-instance.instance_offset)
        mounting_center = local.inverted() @ scene.objects[TAP].matrix_world.translation
        drill_tap_hole(north, mounting_center)
    write_asset_package(worktop, destination)


def perforated_shell(steel, radius_z, *, name, sectors, hole_radius, thickness, bevel_width, stagger=0.28):
    vertices, faces, uv_points = [], [], []
    # 每区块的四边中点和四角共用顶点，开孔后整体加厚。
    border = ((0, 0), (0.5, 0), (1, 0), (1, 0.5), (1, 1), (0.5, 1), (0, 1), (0, 0.5))
    edge_vertices = {}

    def vertex(i, j):
        row = min(int(j), len(radius_z) - 2)
        a, b = radius_z[row:row + 2]
        k = j - row
        radius, z = a[0] + k * (b[0] - a[0]), a[1] + k * (b[1] - a[1])
        angle = (i + stagger * sin(j * pi / 2)) * tau / sectors
        vertices.append((radius * cos(angle), radius * sin(angle), z))
        uv_points.append((i / sectors, j / (len(radius_z) - 1)))
        return len(vertices) - 1

    for j in range(len(radius_z) - 1):
        for i in range(sectors):
            edge = []
            for u, v in border:
                key = ((i + u) % sectors, j + v)
                if key not in edge_vertices:
                    edge_vertices[key] = vertex(*key)
                edge.append(edge_vertices[key])
            hole = [vertex(i + 0.5 + (u - 0.5) * hole_radius[0] / sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2),
                           j + 0.5 + (v - 0.5) * hole_radius[1] / sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2))
                    for u, v in border]
            for k in range(len(edge)):
                nxt = (k + 1) % len(edge)
                faces.append((edge[k], edge[nxt], hole[nxt], hole[k]))
    bottom = [edge_vertices[(i * 0.5, 0)] for i in range(2 * sectors)]
    faces.append(tuple(reversed(bottom)))
    shell = mesh_object(name, vertices, faces, [steel])
    uv = shell.data.uv_layers.new(name="拉丝方向UV")
    for face in shell.data.polygons:
        face.use_smooth = len(face.vertices) == 4
        coordinates = [uv_points[i] for i in face.vertices]
        seam = max(u for u, _ in coordinates) - min(u for u, _ in coordinates) > 0.5
        for index, (u, v) in zip(face.loop_indices, coordinates):
            if face.use_smooth:
                uv.data[index].uv = (u + int(seam and u < 0.15), v)
            else:
                x, y, _ = vertices[shell.data.loops[index].vertex_index]
                uv.data[index].uv = (x * 5 + 0.5, y * 5 + 0.5)
    solid = shell.modifiers.new("冲孔贯穿钢板", "SOLIDIFY")
    solid.thickness = thickness
    bevel = shell.modifiers.new("冲口软化边缘", "BEVEL")
    bevel.width, bevel.segments = bevel_width, 2
    return shell


def colander():
    steel = satin_steel(COLANDER)
    profile = [(0.038, 0.014), (0.057, 0.018), (0.075, 0.025), (0.091, 0.037),
               (0.103, 0.052), (0.112, 0.070), (0.118, 0.090), (0.120, 0.104)]
    parts = [perforated_shell(steel, profile, name="洗滤篮_连续冲孔不锈钢碗身", sectors=30,
                             hole_radius=(0.37, 0.21), thickness=0.0015, bevel_width=0.0004)]
    bpy.ops.mesh.primitive_torus_add(major_segments=96, minor_segments=12, location=(0, 0, 0.105),
                                    major_radius=0.120, minor_radius=0.0035)
    rim = bpy.context.object
    rim.name = "洗滤篮_防割钢板卷边"
    rim.data.materials.append(steel)
    for face in rim.data.polygons:
        face.use_smooth = True
    parts.append(rim)
    parts.append(lathe("洗滤篮_落地焊接圈足", steel, [(0.053, 0.009), (0.054, 0.002), (0.053, 0.0),
                       (0.049, 0.0), (0.048, 0.002), (0.051, 0.012), (0.043, 0.019)], 0.009, 0.019))
    for side in (-1, 1):
        shape = [(side * x, y, z) for x, y, z in ((0.116, -0.023, 0.095), (0.130, -0.022, 0.101),
                 (0.150, -0.019, 0.100), (0.160, -0.009, 0.097), (0.161, 0.009, 0.097),
                 (0.150, 0.019, 0.100), (0.131, 0.022, 0.101), (0.116, 0.023, 0.095))]
        handle = tube("洗滤篮_抓握钢丝耳", shape, 0.0037, steel, sides=12)
        handle.modifiers.new("钢丝对称收角", "SUBSURF").levels = 2
        parts.append(handle)
    return parts


def colander_profile():
    radial = COLANDER_RADIUS / sin(COLANDER_EDGE_T)
    vertical = (COLANDER_LIP - COLANDER_FLOOR) / (1 - cos(COLANDER_EDGE_T))
    start = asin(.029 / radial)
    rise = (COLANDER_EDGE_T - .085 - start) / PUNCH_ROWS
    return radial, vertical, start, rise


def fine_colander():
    steel = satin_steel(COLANDER, keep_existing=True)
    for node in steel.node_tree.nodes:
        if node.type == "NORMAL_MAP":
            node.inputs["Strength"].default_value = .08
    finish = room_material("细孔滤篮_握耳与卷缘缎面钢", (.63, .62, .595), .27, .94)
    parts = [punched_bowl(steel)]
    bpy.ops.mesh.primitive_torus_add(major_segments=PUNCH_COLUMNS * PUNCH_BORDER, minor_segments=20,
                                    location=(0, 0, COLANDER_LIP), major_radius=COLANDER_RADIUS, minor_radius=.002)
    rim = bpy.context.object
    rim.name = "细孔滤篮_连续抛光卷缘"
    rim.data.name = rim.name
    rim.data.materials.append(finish)
    for face in rim.data.polygons:
        face.use_smooth = True
    parts.append(rim)

    # 三处弧形脚从碗底腾空排水，握耳由圆边钢带连续折弯。
    for side in (-1, 1):
        sections = []
        for index in range(65):
            angle = pi * index / 64
            center = Vector((side * (.116 + .042 * sin(angle)), .032 * cos(angle), .094 + .012 * sin(angle)))
            tangent = Vector((side * .042 * cos(angle), -.032 * sin(angle), .012 * cos(angle))).normalized()
            across = tangent.cross(Vector((0, 0, 1))).normalized()
            up = across.cross(tangent)
            sections.append([center + u * across + v * up
                             for u, v, _ in rounded_rectangle(.008, .0028, 0, .0012, 6)])
        parts.append(ring_surface("细孔滤篮_圆边钢带握耳", sections, [finish], caps=(True, True)))
    # 弧脚的焊口收进前两圈孔之间的实心带，外展下缘保留原支撑跨度。
    foot_section = ((.055, .002), (.053, 0), (.049, 0), (.047, .002), (.044, .011),
                    (.042, .020), (.042, .0215), (.044, .0222), (.045, .019), (.048, .012))
    for direction in range(3):
        center = tau * direction / 3
        sections = []
        for index in range(37):
            along = index / 36 - .5
            angles = [center + along * (1.04 + .18 * z / .026) for _, z in foot_section]
            sections.append([(radius * cos(angle), radius * sin(angle), z)
                             for (radius, z), angle in zip(foot_section, angles, strict=True)])
        part = ring_surface("细孔滤篮_开敞三点弧脚", sections, [finish], caps=(True, True))
        bevel = part.modifiers.new("弧脚触点细圆边", "BEVEL")
        bevel.width, bevel.segments = .00045, 3
        parts.append(part)
    return parts


def punched_bowl(steel):
    radial, vertical, start_t, step_t = colander_profile()
    sectors, rows, edge_samples = PUNCH_COLUMNS, PUNCH_ROWS, PUNCH_BORDER
    edge_t = COLANDER_EDGE_T
    step_theta = tau / sectors
    columns = sectors * edge_samples
    side = [index / edge_samples - .5 for index in range(edge_samples)]
    border = ([(u, -.5) for u in side] + [(.5, v) for v in side]
              + [(-u, .5) for u in side] + [(-.5, -v) for v in side])
    vertices, faces, params = [], [], []

    def vertex(theta, t):
        radius = radial * sin(t)
        vertices.append((radius * cos(theta), radius * sin(theta), COLANDER_FLOOR + vertical * (1 - cos(t))))
        params.append((theta, t))
        return len(vertices) - 1

    grid = {}
    for row in range(rows):
        t = start_t + (row + .5) * step_t
        width = radial * sin(t) * step_theta
        rise = hypot(radial * cos(t), vertical * sin(t)) * step_t
        punch = min(.0032, .32 * width, .32 * rise)
        for sector in range(sectors):
            outline, hole = [], []
            for u, v in border:
                column = (sector * edge_samples + round((u + .5) * edge_samples)) % columns
                level = row * edge_samples + round((v + .5) * edge_samples)
                theta = column * tau / columns + step_theta * level / (2 * edge_samples)
                level_t = start_t + level * step_t / edge_samples
                key = column, level
                if key not in grid:
                    grid[key] = vertex(theta, level_t)
                outline.append(grid[key])
                angle = atan2(v * rise, u * width)
                hole_theta = (sector + .5 + (row + .5) / 2 + punch * cos(angle) / width) * step_theta
                hole_t = t + step_t * punch * sin(angle) / rise
                hole.append(vertex(hole_theta, hole_t))
            for k, outer in enumerate(outline):
                nxt = (k + 1) % len(outline)
                faces.append((outer, outline[nxt], hole[nxt], hole[k]))

    # 盆底向最低处的排水孔收拢。光滑口沿与冲孔区共边。
    def extend(previous, levels, phase, *, below=False):
        for t in levels:
            ring = [vertex(tau * col / columns + phase, t) for col in range(columns)]
            for col, a in enumerate(previous):
                nxt = (col + 1) % columns
                quad = a, previous[nxt], ring[nxt], ring[col]
                faces.append(tuple(reversed(quad)) if below else quad)
            previous = ring
        return previous

    extend([grid[column, 0] for column in range(columns)],
           [*(start_t * factor for factor in (.8, .6, .4, .2)), asin(.0022 / radial)],
           0, below=True)
    extend([grid[column, rows * edge_samples] for column in range(columns)],
           [edge_t - .085 * factor for factor in (.75, .5, .25, 0)], rows * step_theta / 2)

    # 分配内外两面连续法线，孔内切面独立平滑，避免倒角法线扩散至整片钢板。
    outward = [Vector((vertical * sin(t) * cos(theta), vertical * sin(t) * sin(theta),
                       -radial * cos(t))).normalized() for theta, t in params]
    thickness = .00115
    count = len(vertices)
    skin_faces = len(faces)
    inside = [Vector(point) - thickness * normal for point, normal in zip(vertices, outward, strict=True)]
    boundary = set()
    for face in faces:
        for edge in zip(face, (*face[1:], face[0]), strict=True):
            reverse = edge[::-1]
            if reverse in boundary:
                boundary.remove(reverse)
            else:
                boundary.add(edge)
    faces.extend(tuple(index + count for index in reversed(face)) for face in faces[:skin_faces])
    faces.extend((b, a, a + count, b + count) for a, b in sorted(boundary))
    sharp = {tuple(sorted(edge)) for a, b in boundary for edge in ((a, b), (a + count, b + count))}
    bowl = mesh_object("细孔滤篮_连续拉深盆壁", [*vertices, *inside], faces, [steel])
    for edge in bowl.data.edges:
        edge.use_edge_sharp = edge.key in sharp
    uv = bowl.data.uv_layers.new(name="顺弧拉丝UV")
    normals = []
    for face in bowl.data.polygons:
        face.use_smooth = True
        angles = [params[index % count][0] % tau for index in face.vertices]
        seam = max(angles) - min(angles) > pi
        for loop_index in face.loop_indices:
            index = bowl.data.loops[loop_index].vertex_index
            theta, t = params[index % count]
            u = theta % tau
            if seam and u < pi:
                u += tau
            if face.index >= 2 * skin_faces:
                # 孔壁 UV 有独立的板厚方向，回导可重建有效切线。
                uv.data[loop_index].uv = (int(index % count == face.vertices[0] % count),
                                          .5 + .05 * (index >= count))
                normals.append((0, 0, 0))
            else:
                uv.data[loop_index].uv = (u / tau, t / edge_t)
                normal = outward[index % count]
                normals.append(-normal if index >= count else normal)
    bowl.data.normals_split_custom_set(normals)
    return bowl


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=STAGES / "counter-seating-and-doors/house.blend")
    parser.add_argument("--output", type=Path, default=STAGES / "kitchen-modules/house.blend")
    parser.add_argument("--build-only", action="store_true")
    candidates = parser.add_mutually_exclusive_group()
    candidates.add_argument("--tap-hole-candidate", type=Path, help="按已装配的龙头中心在石英台面加工穿台孔")
    candidates.add_argument("--surface-candidate", type=Path, help="保留开孔，精修转角拼接、边口和石英饰面")
    candidates.add_argument("--fine-colander-candidate", type=Path, help="独立输出细孔钢带耳洗滤篮")
    candidates.add_argument("--floating-shelf-candidate", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    for folder, asset, builder in ((args.fine_colander_candidate, FINE_COLANDER, fine_colander),
                                   (args.floating_shelf_candidate, FLOATING_SHELF, floating_shelf)):
        if folder is None:
            continue
        target = folder.resolve()
        if target.name != asset or target.is_relative_to(LIBRARY):
            parser.error(f"请在正式资产库之外指定 {asset} 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(asset, builder(), (0, 0, 0)), target)
        return
    source, output = args.source.resolve(), args.output.resolve()
    candidate = args.surface_candidate or args.tap_hole_candidate
    if candidate:
        target = candidate.resolve()
        if target.name != WORKTOP or target.is_relative_to(LIBRARY):
            parser.error(f"请在正式资产库之外指定 {WORKTOP} 候选目录")
        bpy.ops.wm.open_mainfile(filepath=str(source))
        edit_worktop_package(bpy.context.scene, target, refinish_corner=bool(args.surface_candidate))
        return
    if source == output:
        parser.error("输出工程需与输入工程分开")
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    countertop_z = scene.objects["A123"].location.z
    publish_worktop(scene)
    place_new(SHELF, wall_shelf(), (9.19, 9.8, 2.063))
    place_new(COLANDER, colander(), (9.39, 7.53, countertop_z), -pi / 7)
    for name, view in VIEWS.items():
        scene_camera(scene, name, *view)
    scene.camera = scene.objects["kitchen-quartz-and-sink"]
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    if args.build_only:
        return
    for name in VIEWS:
        scene.camera = scene.objects[name]
        scene.render.filepath = str(RENDERS / f"{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
