"""按 S003 卫浴现有净空安装地排连体坐便器。"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_a019_study import rounded_box
from build_s001_whitebox import WALLS
from build_s003_bedroom import STAGES
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import rod
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, area_light, cylinder, mesh_object, own_collection, place_new, room_material, write_asset_package
from build_s003_reusable_openings import cut_mortise, parent_parts
import texture_a019_study as textures


ASSET = "A115"
SEAT_PIVOT, SEAT_Z = .130, .456
LID_PIVOT, LID_Z = .160, .490
LID_ANGLE = -pi * (96 / 180)
SEAT_AXIS, LID_AXIS = "坐便器_座圈缓降转轴", "坐便器_盖板缓降转轴"


def oval(rings, name, material, caps):
    # 前半圈平缓展开，后半圈收窄与水箱台座接合。
    steps = 80
    vertices = []
    for w, d, y, z in rings:
        for i in range(steps):
            angle = tau * i / steps
            side = sin(angle)
            vertices.append((cos(angle) * w / 2 * (1 - 0.105 * side), y + side * d / 2, z))
    faces = [tuple(reversed(range(steps)))] if caps else []
    for row in range(len(rings) - 1):
        for i in range(steps):
            a, b = row * steps + i, row * steps + (i + 1) % steps
            faces.append((a, b, b + steps, a + steps))
    if caps:
        faces.append(tuple(range(len(vertices) - steps, len(vertices))))
    obj = mesh_object(name, vertices, faces, [material])
    uv = obj.data.uv_layers.new(name="PorcelainUV")
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices) == 4
        axis = max(range(3), key=lambda k: abs(face.normal[k]))
        u, v = (j for j in range(3) if j != axis)
        for loop in face.loop_indices:
            point = vertices[obj.data.loops[loop].vertex_index]
            uv.data[loop].uv = (point[u] / 0.65 + 0.5, point[v] / 0.65 + 0.5)
    return obj


def ceramic():
    porcelain = room_material("坐便器_暖白釉陶瓷", (0.82, 0.82, 0.78), 0.255)
    maps = {}
    for channel in ("BaseColor", "Metallic", "Normal", "Roughness"):
        path = LIBRARY / ASSET / "textures" / f"porcelain_{channel}.png"
        image = bpy.data.images.load(str(path), check_existing=True)
        image.colorspace_settings.name = "sRGB" if channel == "BaseColor" else "Non-Color"
        image.pack()
        maps[channel] = image
    textures.connect_maps(porcelain, maps)
    return porcelain


def tank_profile(name, sections, gloss):
    return ring_surface(name, [list(rounded_rectangle(width, depth, height, radius, 24))
                               for width, depth, height, radius in sections], [gloss], (True, True))


def cistern(body, gloss, fittings, buffer):
    tank = tank_profile("坐便器_烧制水箱与裙体", (
        (.251, .159, .000, .031), (.269, .158, .013, .033),
        (.279, .164, .223, .043), (.301, .174, .330, .046),
        (.326, .173, .405, .044), (.349, .170, .482, .042),
        (.368, .168, .618, .033), (.371, .169, .710, .024),
        (.365, .165, .723, .023),
    ), gloss)
    tank.location.y = .260
    bpy.context.view_layer.update()
    union = body.modifiers.new("连体陶瓷裙与水箱烧接", "BOOLEAN")
    union.operation = "UNION"
    union.object = tank
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.modifier_apply(modifier=union.name)
    bpy.data.objects.remove(tank, do_unlink=True)
    bevel = body.modifiers.new("连体过渡圆角", "BEVEL")
    bevel.width, bevel.segments = .010, 5
    bevel.angle_limit = .53
    # 水箱上缘连续，内腔由可拆盖件封合。
    recess = rounded_box("坐便器_水箱内腔刀具", (0, .260, .623), (.329, .129, .249), .017, gloss)
    bpy.context.view_layer.objects.active = recess
    bpy.ops.object.modifier_apply(modifier=recess.modifiers[0].name)
    cut_mortise(body, recess)
    lid = tank_profile("坐便器_独立水箱检修盖", (
        (.340, .145, .714, .020), (.365, .164, .724, .023),
        (.370, .169, .733, .024), (.358, .160, .744, .023),
    ), gloss)
    lid.location.y = .260
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=.020, depth=.038, location=(0, .260, .737))
    cutter = bpy.context.object
    cutter.data.materials.append(gloss)
    cut_mortise(lid, cutter)
    rim = ((.0155, .739), (.0197, .739), (.021, .744), (.0205, .747),
           (.0156, .747), (.0154, .744))
    angles = [tau * i / 80 for i in range(80)]
    circles = [[(r * cos(a), .260 + r * sin(a), z) for a in angles] for r, z in rim]
    trim = ring_surface("坐便器_双量冲水按键座圈", circles, [fittings], closed_rows=True)
    buttons = [cylinder("坐便器_按键底部隔离垫", (0, .260, .743), .016, .003, buffer, vertices=64)]
    for sign in (-1, 1):
        shell = [(.015 * cos(a), .260 + .015 * sin(a)) for a in
                 (tau * i / 80 for i in range(80)) if sign * cos(a) >= .035]
        buttons.append(ring_surface("坐便器_半圆双量按键",
                                    [[(x, y, z) for x, y in shell] for z in (.744, .748)],
                                    [fittings], (True, True)))
    return [lid, trim, *buttons]


def seat_hardware(seat, lid, fittings, buffer, seat_mat):
    axes = []
    for name, pivot, height, part in ((SEAT_AXIS, SEAT_PIVOT, SEAT_Z, seat),
                                      (LID_AXIS, LID_PIVOT, LID_Z, lid)):
        axis = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(axis)
        axis.location = (0, pivot, height)
        axis.empty_display_size = .022
        parent_parts(axis, [part])
        axes.append(axis)
    parts = [*axes]
    for side in (-1, 1):
        x = side * .102
        parts.extend((
            rounded_box("坐便器_顶装铰座", (x, SEAT_PIVOT + .007, .423),
                        (.039, .059, .012), .0045, fittings),
            rounded_box("坐便器_缓降阻尼器座", (x, LID_PIVOT + .009, .454),
                        (.031, .028, .068), .0055, seat_mat),
            rod("坐便器_盖板阻尼销", (x - .017, LID_PIVOT, LID_Z),
                (x + .017, LID_PIVOT, LID_Z), .006, fittings),
            rod("坐便器_座圈阻尼销", (x - .018, SEAT_PIVOT, SEAT_Z),
                (x + .018, SEAT_PIVOT, SEAT_Z), .006, fittings),
        ))
        for axis, name, anchor, spindle in (
            (axes[0], "座圈轴臂", (x, .092, .435), (x, SEAT_PIVOT, SEAT_Z)),
            (axes[1], "盖板轴臂", (x, .111, .461), (x, LID_PIVOT, LID_Z)),
        ):
            arm = rod("坐便器_" + name, anchor, spindle, .0042, seat_mat)
            parent_parts(axis, [arm])
            parts.append(arm)
        for y, x_scale in ((-.209, .88), (-.030, 1.39)):
            pad = rounded_box("坐便器_座圈受压脚垫", (x * x_scale, y, .4185),
                              (.024, .027, .0030), .00125, buffer)
            parent_parts(axes[0], [pad])
            parts.append(pad)
    return parts


def toilet():
    gloss = ceramic()
    seat_mat = room_material("坐便器_暖白座盖", (0.83, 0.815, 0.776), 0.33)
    fittings = room_material("坐便器_镀铬按键与铰轴", (0.50, 0.49, 0.465), 0.24, 0.76)
    buffer = room_material("坐便器_灰白缓冲垫", (0.42, 0.42, 0.39), 0.63)
    water = room_material("坐便器_盆底清水", (.92, .97, .955), .038)
    water_shader = water.node_tree.nodes["Principled BSDF"]
    water_shader.inputs["IOR"].default_value = 1.333
    water_shader.inputs["Transmission Weight"].default_value = 1
    body = oval((
        (0.301, 0.538, 0.073, 0.000), (0.310, 0.542, 0.069, 0.009),
        (0.312, 0.546, 0.064, 0.085), (0.321, 0.552, 0.050, 0.175),
        (0.344, 0.568, 0.024, 0.256), (0.380, 0.591, -0.001, 0.337),
        (0.389, 0.576, -0.019, 0.382), (0.383, 0.567, -0.019, 0.408),
        (0.367, 0.548, -0.020, 0.417), (0.305, 0.457, -0.043, 0.417),
        (0.286, 0.431, -0.047, 0.407), (0.259, 0.389, -0.050, 0.369),
        (0.223, 0.331, -0.046, 0.310), (0.172, 0.251, -0.020, 0.253),
        (0.133, 0.176, 0.009, 0.213), (0.109, 0.136, 0.024, 0.184),
    ), "坐便器_连体陶瓷壳与盆腔", gloss, caps=True)
    seat_rings = (
        (0.357, 0.441, -0.088, 0.419), (0.371, 0.455, -0.088, 0.427),
        (0.371, 0.455, -0.088, 0.443), (0.361, 0.445, -0.088, 0.451),
        (0.285, 0.375, -0.071, 0.451), (0.270, 0.361, -0.071, 0.443),
        (0.270, 0.361, -0.071, 0.426), (0.282, 0.373, -0.071, 0.419),
    )
    seat = oval((*seat_rings, seat_rings[0]), "坐便器_独立座圈", seat_mat, caps=False)
    # 关闭姿态保留独立铰轴原点，在复验中可直接转开盖板。
    lid = oval((
        (0.356, 0.470, -0.074 - LID_PIVOT, 0.452 - LID_Z),
        (0.370, 0.484, -0.074 - LID_PIVOT, 0.455 - LID_Z),
        (0.367, 0.480, -0.074 - LID_PIVOT, 0.469 - LID_Z),
        (0.349, 0.458, -0.074 - LID_PIVOT, 0.477 - LID_Z),
    ), "坐便器_铰接上盖", seat_mat, caps=True)
    lid.location = (0, LID_PIVOT, LID_Z)
    wet = oval(((.136, .186, .012, .219), (.143, .194, .012, .220)),
               "坐便器_静态清水面", water, caps=True)
    tank_parts = cistern(body, gloss, fittings, buffer)
    route = [(0, .049, .195), (0, .077, .151), (0, .106, .142),
             (0, .137, .158), (0, .175, .175), (0, .206, .150),
             (0, .224, .100), (0, .224, -.015)]
    trap = tube("坐便器_连续虹吸排水孔刀具", route, .028, gloss, sides=36)
    cut_mortise(body, trap)
    return [body, seat, lid, wet, *tank_parts, *seat_hardware(seat, lid, fittings, buffer, seat_mat)]


def render_glb(render_dir):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(LIBRARY / ASSET / f"{ASSET}.glb"))
    lid = bpy.context.scene.objects[LID_AXIS]
    # GLB 回导采用四元数，必须在实际生效的旋转模式下转动盖板。
    lid.rotation_mode = "XYZ"
    lid.rotation_euler.x += LID_ANGLE
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("坐便器回导照明")
    scene.world.color = (0.21, 0.21, 0.21)
    floor = room_material("坐便器回导地面", (0.22, 0.23, 0.24), 0.65)
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.001))
    bpy.context.object.data.materials.append(floor)
    area_light("坐便器回导主光", (-0.8, -1.6, 2.0), (0, 0, 0.46), 158, 1.55, (1, 1, 1))
    area_light("坐便器回导轮廓光", (1.5, 0.89, 1.6), (0, 0, 0.40), 100, 1.28, (1, 1, 1))
    scene.camera = scene_camera(scene, "toilet-open-glb", (0.84, -1.47, 1.49), (0, 0, 0.45), 53)
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = 1.15
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 31
    scene.cycles.use_denoising = True
    scene.render.resolution_x = scene.render.resolution_y = 850
    scene.render.filepath = str(render_dir / "bathroom-toilet-glb-open.png")
    bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=STAGES / "bathroom-shower/house.blend")
    parser.add_argument("--output", type=Path, default=STAGES / "bathroom-toilet/house.blend")
    parser.add_argument("--renders", type=Path, default=ROOT / "renders/S003")
    parser.add_argument("--candidate", type=Path, help="在正式库之外独立输出 A115")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.candidate:
        output = args.candidate.resolve()
        if output.name != ASSET or output.is_relative_to(LIBRARY):
            parser.error("请在正式资产库之外指定 A115 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        parts = toilet()
        bpy.context.view_layer.update()
        write_asset_package(own_collection(ASSET, parts, (0, 0, 0)), output)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error("输出工程需与输入工程分开")

    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    previous = scene.objects["STUDY_toilet"]
    center = previous.location.x
    bpy.data.objects.remove(previous, do_unlink=True)
    north = next(w for w in WALLS if w[0] == "bath_north")
    north_face = north[2] - north[5] / 2
    floor = next(obj for obj in scene.objects if obj.name.startswith("卫浴_砂岩地砖"))
    tile_z = max((floor.matrix_world @ vertex.co).z for vertex in floor.data.vertices)
    place_new(ASSET, toilet(), (center, north_face - 0.365, tile_z))
    views = {
        "bathroom-complete": ((6.88, 1.23, 1.62), (4.91, 1.27, 1.03), 19),
        "bathroom-toilet": ((6.65, 1.32, 1.53), (5.38, 2.08, 0.71), 25),
        "bathroom-toilet-detail": ((6.48, 1.36, 1.18), (5.64, 2.10, 0.43), 41),
    }
    cameras = {name: scene_camera(scene, name, *cam) for name, cam in views.items()}
    scene.camera = cameras["bathroom-complete"]
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    render_dir = args.renders.resolve()
    render_dir.mkdir(parents=True, exist_ok=True)
    for name, camera in cameras.items():
        scene.camera = camera
        scene.render.filepath = str(render_dir / f"{name}.png")
        bpy.ops.render.render(write_still=True)
    render_glb(render_dir)


if __name__ == "__main__":
    main()
