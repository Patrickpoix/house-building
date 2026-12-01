"""把餐厨新资产安装到已验收的 S003 工程并输出对应室内镜头。"""

import argparse
from math import cos, pi, sin
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_s003_bookshelf_study import board, white_oak_material
from build_s003_floor_study import OPEN_AREA_FLOOR, floor_contact_height
from build_s003_living import LIBRARY, own_collection, place_new, room_material, write_asset_package


HOUSE = ROOT / "house.blend"
RENDERS = ROOT / "renders/S003"
CHAIR = "dining-chair"
VIEWS = {
    "tray": ("dining-serving-tray", (7.72, 8.27, 1.61), (8.62, 9.45, 0.99), 56),
    "table": ("dining-table", (4.65, 5.50, 1.55), (6.12, 7.40, 0.85), 28),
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


def table(wood):
    objects = [board("餐桌_整板桌面", (0, 0, 0.735), (1.72, 0.88, 0.04), wood, 0, 0.25)]
    objects[0].modifiers[0].width = 0.012
    objects[0].modifiers[0].segments = 5
    for x in (-0.75, 0.75):
        for y in (-0.33, 0.33):
            leg = board("餐桌_木脚", (x, y, 0.358), (0.063, 0.063, 0.716), wood, 2, x * 0.36 + y)
            for vertex in leg.data.vertices:
                if vertex.co.z < 0:
                    vertex.co.x *= 0.69
                    vertex.co.y *= 0.69
                    vertex.co.x += 0.013 if x > 0 else -0.013
                    vertex.co.y += 0.013 if y > 0 else -0.013
            objects.append(leg)
    for y in (-0.33, 0.33):
        objects.append(board("餐桌_长围板", (0, y, 0.667), (1.453, 0.027, 0.098), wood, 0, 0.53))
    for x in (-0.75, 0.75):
        objects.append(board("餐桌_短围板", (x, 0, 0.667), (0.027, 0.615, 0.098), wood, 1, 0.13))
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("item", choices=VIEWS, nargs="?")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--chair-candidate", type=Path)
    modes.add_argument("--fit-chairs", nargs=2, type=Path, metavar=("输入", "输出"))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.chair_candidate:
        folder = args.chair_candidate.resolve()
        if args.item or folder.name != CHAIR or folder.is_relative_to(LIBRARY):
            parser.error("请单独指定正式库外的 dining-chair 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        oak, _ = white_oak_material("餐椅_白橡木", "WoodUV")
        write_asset_package(own_collection(CHAIR, chair(oak), (0, 0, 0)), folder)
        return
    if args.fit_chairs:
        from check_s003_breakfast_plate import linked_asset_roots

        source, output = (path.resolve() for path in args.fit_chairs)
        if args.item or source == output:
            parser.error("请单独指定餐椅落位，且输出工程须与输入分开")
        bpy.ops.wm.open_mainfile(filepath=str(source))
        align_chairs(linked_asset_roots(CHAIR, None))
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
            position = Vector((6.05, 7.40, 0))
            bpy.context.view_layer.update()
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
