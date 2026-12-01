"""把餐厨新资产安装到已验收的 S003 工程并输出对应室内镜头。"""

import argparse
from math import cos, dist, pi, sin
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_s003_bookshelf_study import board, white_oak_material
from build_s003_floor_study import OPEN_AREA_FLOOR, floor_contact_height
from build_s003_living import LIBRARY, mesh_object, own_collection, place_new, room_material, write_asset_package


HOUSE = ROOT / "house.blend"
RENDERS = ROOT / "renders/S003"
CHAIR = "dining-chair"
TABLE = "dining-table"
TABLETOP = "餐桌_整板桌面"
TABLETOP_HEIGHT = .753
VIEWS = {
    "tray": ("dining-serving-tray", (7.72, 8.27, 1.61), (8.62, 9.45, 0.99), 56),
    "table": (TABLE, (4.65, 5.50, 1.55), (6.12, 7.40, 0.85), 28),
    "chair": (CHAIR, (7.40, 6.03, 1.25), (6.19, 7.07, 0.59), 38),
}


def rounded_rectangle(width, depth, z, radius, corner_steps):
    for corner, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        cx, cy = sx * (width / 2 - radius), sy * (depth / 2 - radius)
        for step in range(corner_steps):
            angle = (corner + step / (corner_steps - 1)) * pi / 2
            yield (cx + radius * cos(angle), cy + radius * sin(angle), z)


def tray(wood):
    profile = (
        (0.368, 0.248, 0.000, 0.029),
        (0.380, 0.260, 0.007, 0.035),
        (0.380, 0.260, 0.032, 0.035),
        (0.376, 0.256, 0.034, 0.033),
        (0.362, 0.242, 0.034, 0.028),
        (0.358, 0.238, 0.031, 0.026),
        (0.340, 0.220, 0.010, 0.019),
        (0.333, 0.213, 0.007, 0.018),
    )
    corner_steps = 9
    ring_size = 4 * corner_steps
    vertices = [point for ring in profile for point in rounded_rectangle(*ring, corner_steps)]
    faces = [tuple(reversed(range(ring_size)))]
    for ring in range(len(profile) - 1):
        for i in range(ring_size):
            a = ring_size * ring + i
            b = ring_size * ring + (i + 1) % ring_size
            faces.append((a, b, b + ring_size, a + ring_size))
    faces.append(tuple(range(len(vertices) - ring_size, len(vertices))))
    mesh = bpy.data.meshes.new("托盘_圆角整木")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    uv = mesh.uv_layers.new(name="WoodUV")
    for face in mesh.polygons:
        # 托盘内外底面使用连续横纹，立边沿圆角过渡。
        normal_axis = max(range(3), key=lambda axis: abs(face.normal[axis]))
        u, v = (axis for axis in range(3) if axis != normal_axis)
        for loop_id in face.loop_indices:
            point = mesh.vertices[mesh.loops[loop_id].vertex_index].co
            uv.data[loop_id].uv = (0.19 + point[u] / 0.5, 0.41 + point[v] / 0.5)
        face.use_smooth = len(face.vertices) == 4
    obj = bpy.data.objects.new("白橡木有沿托盘", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(wood)
    return obj


def tabletop(wood):
    from itertools import pairwise
    from build_s003_lived_in import ring_surface

    # 连续木皮沿长边展开，五幅顺纹各取不同区段。四周叠层白橡承担碰触处的圆角。
    cuts = (-.259, -.086, .088, .269)
    outlines = []
    for z in (.720, TABLETOP_HEIGHT):
        perimeter = list(rounded_rectangle(1.689, .849, z, .018, 13))
        extracted = []
        for first, last in pairwise([*perimeter, perimeter[0]]):
            extracted.append(first)
            span = last[1] - first[1]
            for y in cuts if span > 0 else reversed(cuts):
                if min(first[1], last[1]) < y < max(first[1], last[1]):
                    x = first[0] + (last[0] - first[0]) * (y - first[1]) / span
                    extracted.append((x, y, z))
        outlines.append(extracted)
    count = len(outlines[0])
    vertices = [*outlines[0], *outlines[1]]
    faces, bands = [], []
    for index in range(count):
        following = (index + 1) % count
        faces.append((index, following, count + following, count + index))
        bands.append(None)
    for start, order in ((0, -1), (count, 1)):
        for band, (low, high) in enumerate(pairwise((-.425, *cuts, .425))):
            cap = [start + index for index, (_, y, _) in enumerate(outlines[0]) if low <= y <= high]
            faces.append(tuple(cap[::order]))
            bands.append(band)
    slab = mesh_object(TABLETOP, vertices, faces, [wood])
    uv = slab.data.uv_layers.new(name="WoodUV")
    across = (.10, .37, .66, .24, .79)
    along = (.06, .38, .14, .62, .87)
    for face, band in zip(slab.data.polygons, bands, strict=True):
        for loop in face.loop_indices:
            x, y, z = vertices[slab.data.loops[loop].vertex_index]
            uv.data[loop].uv = ((y + z) / .58, x / 1.36) if band is None else (
                across[band] + (y - (-.425, *cuts)[band]) / .57, along[band] + x / 1.64)

    section = (
        (1.688, .848, .7199, .0175), (1.701, .861, .7196, .024),
        (1.707, .867, .7202, .027), (1.714, .874, .7228, .0305),
        (1.718, .878, .7274, .0325), (1.720, .880, .731, .0335),
        (1.720, .880, .747, .0335), (1.719, .879, .750, .033),
        (1.716, .876, .7522, .0315), (1.711, .871, .753, .029),
        (1.688, .848, .75295, .0175),
    )
    rings = [list(rounded_rectangle(*profile, 20)) for profile in section]
    edge = ring_surface("餐桌_叠层实木挡边", rings, [wood], closed_rows=True)
    uv = edge.data.uv_layers.active
    uv.name = "WoodUV"
    path = [0.]
    for first, last in pairwise([*rings[5], rings[5][0]]):
        path.append(path[-1] + dist(first, last))
    columns = len(rings[0])
    for face in edge.data.polygons:
        # 相邻面沿环向共用累计长度，短边与长边都保持沿边木纹。
        for loop in face.loop_indices:
            row, col = divmod(edge.data.loops[loop].vertex_index, columns)
            if col == 0 and face.index % columns == columns - 1:
                col = columns
            uv.data[loop].uv = (.36 + (section[row][2] - .720) / .37, path[col] / 1.66)
    return [slab, edge]


def table(wood):
    from refine_reading_chair import bent_rail

    objects = tabletop(wood)
    felt = room_material("餐桌_米褐耐压毡脚", (.153, .116, .080), .85)
    for sign_x in (-1, 1):
        x = sign_x * .75
        for sign_y in (-1, 1):
            y = sign_y * .33
            floor_x, floor_y = x + sign_x * .013, y + sign_y * .012
            span = (((floor_x, floor_y, .0020), (floor_x, floor_y, .197),
                     (x, y, .526), (x, y, .722), (.041, .042), (.062, .061), 30),)
            phase = sign_x * .23 + sign_y * .14
            objects.append(bent_rail("餐桌_顺纹渐收木脚", span, wood, Vector((1, 0, 0)), phase))
            pad = board("餐桌_耐压毡脚", (floor_x, floor_y, .00115), (.037, .038, .0023), felt, 2, 0)
            pad.modifiers[0].width = .00045
            objects.append(pad)
    for y in (-.33, .33):
        objects.append(board("餐桌_长围板", (0, y, .688), (1.453, .027, .068), wood, 0, .53 + y))
    for x in (-.75, .75):
        objects.append(board("餐桌_短围板", (x, 0, .688), (.027, .615, .068), wood, 1, .19 + x))
    return objects


def chair_covers(fabric, thread, tile):
    from refine_living_sofa_upholstery import cover
    from refine_reading_chair import interpolate_foam_profile

    def seat_shape(point):
        x, y, z = point
        # 后缘缩进背柱，前端泡棉向下包住承托板边缘。
        rear = max(0, y / .207)
        front = max(0, -y / .207)
        return Vector((x * (1 - .064 * rear), y, z - .006 * front**4 + .003 * rear))

    def back_shape(point):
        x, y, z = point
        shoulder = (abs(x) / .208)**2
        # 靠背两侧向前承托肩胛，顶边朝背柱缓和收低。
        return Vector((x, y - .007 * shoulder, z + .012 * shoulder))

    seat = (
        (.000, .378, .375, .038), (.007, .407, .398, .039),
        (.017, .426, .410, .043), (.029, .428, .409, .045),
        (.043, .418, .394, .048), (.053, .383, .359, .048),
        (.060, .295, .278, .043), (.063, .175, .154, .033),
        (.064, .084, .072, .019),
    )
    back = (
        (-.0200, .071, .031, .011), (-.0197, .165, .066, .021),
        (-.0190, .261, .104, .025), (-.0178, .347, .130, .027), (-.016, .394, .155, .027),
        (-.009, .414, .170, .030), (.004, .416, .177, .034),
        (.017, .403, .170, .035), (.028, .369, .153, .033),
        (.035, .278, .122, .028), (.037, .167, .087, .022),
        (.038, .068, .051, .014),
    )
    for name, profile, seam, location, tilt, shape in (
        ("餐椅_薄棉瀑布边座包", seat, 2, (0, -.012, .403), 0, seat_shape),
        ("餐椅_曲面腰背包套", back, 6, (0, .192, .709), pi / 2 - .165, back_shape),
    ):
        yield from cover(name, interpolate_foam_profile(profile), seam * 3, location, tilt,
                         fabric, thread, shape=shape, tile=tile, follow_crown=True)


def chair(wood):
    # 其他家电脚本也会独立调用本模块的圆角轮廓。
    from refine_reading_chair import bent_rail
    from texture_s003_plain_weave import TILE, plain_weave_materials

    with TemporaryDirectory(prefix="house-dining-upholstery-") as temporary:
        cloth, = plain_weave_materials(Path(temporary), CHAIR, "餐椅", (
            ("浅燕麦双染亚麻", (.320, .283, .219), (.368, .326, .261)),
        ))
    thread = room_material("餐椅_同色亚麻包芯", (.289, .247, .190), .83)
    objects = list(chair_covers(cloth, thread, TILE))
    glide = room_material("餐椅_深棕软毡脚垫", (.092, .069, .047), .86)
    for side in (-1, 1):
        x = side * .195
        front = (((side * .201, -.188, .0016), (side * .200, -.182, .116), (x, -.169, .272),
                  (x, -.169, .405), (.027, .027), (.042, .043), 25),)
        rear = (
            ((side * .201, .147, .0016), (side * .201, .152, .134), (x, .166, .280),
             (x, .173, .405), (.029, .032), (.044, .044), 26),
            ((x, .173, .405), (x, .179, .512), (x, .191, .658),
             (x, .212, .800), (.044, .044), (.037, .044), 26),
            ((x, .212, .800), (x, .2125, .803), (x, .2125, .807),
             (x, .2125, .8074), (.037, .044), (.028, .034), 7),
        )
        for name, spans, phase in (("餐椅_渐收前脚", front, .37), ("餐椅_连续后脚与背柱", rear, .24)):
            objects.append(bent_rail(name, spans, wood, Vector((1, 0, 0)), side * phase))
            (foot_x, foot_y, _), *_, (width, depth), _, _ = spans[0]
            pad = board("餐椅_地板保护毡片", (foot_x, foot_y, .00085),
                        (width - .002, depth - .002, .0017), glide, 2, 0)
            pad.modifiers[0].width = .00045
            objects.append(pad)
        objects.append(board("餐椅_侧座框", (x, 0.003, 0.383), (0.039, 0.354, 0.042), wood, 1, side * 0.14))
    for label, y, z, size in (("前座梁", -.169, .383, (.393, .040, .042)),
                              ("后座梁", .173, .383, (.393, .040, .042)),
                              ("背包承托横梁", .198, .640, (.392, .036, .029))):
        objects.append(board("餐椅_" + label, (0, y, z), size, wood, 0, y))
    pan = board("餐椅_座包底部承托板", (0, -.006, .401), (.385, .375, .009), wood, 0, .62)
    pan.modifiers[0].width = .004
    objects.append(pan)
    return objects


def install_chairs(asset, wood):
    placements = (
        (5.60, 6.72, pi), (6.50, 6.72, pi),
        (5.60, 8.08, 0), (6.50, 8.08, 0),
    )
    x, y, angle = placements[0]
    scene = bpy.context.scene
    floor = scene.objects[OPEN_AREA_FLOOR]
    place_new(asset, chair(wood), Vector((x, y, floor_contact_height(floor, (x, y, 0)))), angle)
    first = scene.objects[asset]
    for x, y, angle in placements[1:]:
        instance = first.copy()
        scene.collection.objects.link(instance)
        instance.location = (x, y, floor_contact_height(floor, (x, y, 0)))
        instance.rotation_euler.z = angle


def align_chairs(roots):
    if len(roots) != 4:
        raise ValueError(f"需要已装配四把餐椅，实际找到 {len(roots)} 把")
    floor = bpy.context.scene.objects[OPEN_AREA_FLOOR]
    for chair in roots:
        point = chair.matrix_world.translation
        chair.location.z += floor_contact_height(floor, point) - point.z
    bpy.context.view_layer.update()


def align_table(root):
    point = root.matrix_world.translation
    floor = bpy.context.scene.objects[OPEN_AREA_FLOOR]
    root.location.z += floor_contact_height(floor, point) - point.z
    bpy.context.view_layer.update()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("item", choices=VIEWS, nargs="?")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--chair-candidate", type=Path)
    modes.add_argument("--table-candidate", type=Path)
    modes.add_argument("--fit-chairs", nargs=2, type=Path, metavar=("输入", "输出"))
    modes.add_argument("--fit-table", nargs=2, type=Path, metavar=("输入", "输出"))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    candidate = args.chair_candidate or args.table_candidate
    if candidate:
        asset, build, name = (CHAIR, chair, "餐椅") if args.chair_candidate else (TABLE, table, "餐桌")
        folder = candidate.resolve()
        if args.item or folder.name != asset or folder.is_relative_to(LIBRARY):
            parser.error(f"请单独指定正式库外的 {asset} 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        oak, _ = white_oak_material(f"{name}_白橡木", "WoodUV")
        write_asset_package(own_collection(asset, build(oak), (0, 0, 0)), folder)
        return
    fit = args.fit_chairs or args.fit_table
    if fit:
        from check_s003_breakfast_plate import linked_asset_roots

        source, output = (path.resolve() for path in fit)
        if args.item or source == output:
            parser.error("请单独指定家具落位，且输出工程须与输入分开")
        bpy.ops.wm.open_mainfile(filepath=str(source))
        if args.fit_chairs:
            align_chairs(linked_asset_roots(CHAIR, None))
        else:
            root, = linked_asset_roots(TABLE, None)
            align_table(root)
        bpy.context.preferences.filepaths.save_version = 0
        output.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
        return
    item = args.item
    if item is None:
        parser.error("请选择餐厨视图或指定餐椅候选路径")
    bpy.ops.wm.open_mainfile(filepath=str(HOUSE))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    asset, viewpoint, target, lens = VIEWS[item]
    if asset not in scene.objects:
        wood, _ = white_oak_material("餐厨家具_白橡木")
        if item == "tray":
            place_new(asset, [tray(wood)], Vector((8.62, 9.45, 0.94)), pi / 15)
        elif item == "table":
            for obj in list(scene.objects):
                if obj.name == "STUDY_dining_top" or obj.name.startswith("STUDY_table_leg"):
                    bpy.data.objects.remove(obj, do_unlink=True)
            bpy.context.view_layer.update()
            position = Vector((6.05, 7.40, 0))
            position.z = floor_contact_height(scene.objects[OPEN_AREA_FLOOR], position)
            place_new(asset, table(wood), position)
        else:
            install_chairs(asset, wood)
    camera_name = f"kitchen-{item}"
    camera = scene.objects.get(camera_name)
    if camera is None:
        data = bpy.data.cameras.new(camera_name)
        camera = bpy.data.objects.new(camera_name, data)
        scene.collection.objects.link(camera)
    camera.location = viewpoint
    camera.rotation_euler = (Vector(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = lens
    bpy.context.view_layer.update()
    bpy.ops.wm.save_mainfile(compress=True)

    scene.camera = camera
    scene.render.filepath = str(RENDERS / f"{camera_name}.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
