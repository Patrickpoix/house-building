"""替换 S003 淋浴占位，安装低抬高底盘、固定玻璃及雨淋花洒。"""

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
from build_s003_bookshelf_study import board
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import rod
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, area_light, cylinder, mesh_object, own_collection, place_new, room_material, write_asset_package
import texture_a019_study as textures


ASSET = "A114"
WIDTH, DEPTH = 0.986, 1.024
RAISED_EDGE = 0.071
GLASS_X = 0.464
GLASS_BOTTOM, GLASS_HEIGHT, GLASS_THICKNESS = RAISED_EDGE + .008, 1.980, .008
GLASS_CENTER_Y, GLASS_LENGTH = -.024, .945


def tray(material):
    profile = (
        (.078, .078, .000, .0389),
        (.089, .089, .000, .0444),
        (WIDTH - 0.012, DEPTH - 0.012, 0.000, 0.015),
        (WIDTH, DEPTH, 0.007, 0.017),
        (WIDTH, DEPTH, RAISED_EDGE - 0.006, 0.017),
        (WIDTH - 0.012, DEPTH - 0.012, RAISED_EDGE, 0.014),
        (WIDTH - 0.061, DEPTH - 0.061, RAISED_EDGE, 0.019),
        (WIDTH - .073, DEPTH - .073, RAISED_EDGE - .002, .035),
        (WIDTH - .115, DEPTH - .115, RAISED_EDGE - .006, .064),
        (.730, .758, .061, .122),
        (.540, .559, .057, .146),
        (.370, .384, .054, .124),
        (.220, .230, .050, .076),
        (.133, .133, .0455, .026),
        (0.116, 0.116, 0.043, 0.008),
        (0.103, 0.103, 0.036, 0.006),
        (0.101, 0.101, 0.031, 0.006),
        (.093, .093, .027, .012),
        (.082, .082, .020, .038),
        (.078, .078, .016, .0389),
    )
    steps = 24
    ring_size = 4 * steps
    vertices = [p for row in profile for p in rounded_rectangle(*row, steps)]
    faces = []
    for row in range(len(profile)):
        for i in range(ring_size):
            a, b = row * ring_size + i, row * ring_size + (i + 1) % ring_size
            faces.append((a, b, (b + ring_size) % len(vertices), (a + ring_size) % len(vertices)))
    obj = mesh_object("淋浴_连续坡面底盘", vertices, faces, [material])
    uv = obj.data.uv_layers.new(name="TrayUV")
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices) == 4
        axis = max(range(3), key=lambda k: abs(face.normal[k]))
        u, v = (k for k in range(3) if k != axis)
        for loop in face.loop_indices:
            co = vertices[obj.data.loops[loop].vertex_index]
            uv.data[loop].uv = (co[u] / WIDTH + 0.5, co[v] / DEPTH + 0.5)
    return obj


def tray_material():
    bowl = room_material("淋浴_浅砂防滑矿物树脂", (0.68, 0.663, 0.618), 0.57)
    maps = {}
    for channel in ("BaseColor", "Metallic", "Normal", "Roughness"):
        path = LIBRARY / ASSET / "textures" / f"shower-tray_{channel}.png"
        image = bpy.data.images.load(str(path), check_existing=True)
        image.colorspace_settings.name = "sRGB" if channel == "BaseColor" else "Non-Color"
        image.pack()
        maps[channel] = image
    textures.connect_maps(bowl, maps)
    return bowl


def shower_drain(steel, seal):
    angles = [tau * i / 72 for i in range(72)]
    profile = ((.0365, .002), (.0403, .002), (.0403, .017),
               (.0396, .022), (.0363, .022), (.0354, .020), (.0354, .003))
    sections = [[(r * cos(a), r * sin(a), z) for a in angles] for r, z in profile]
    parts = [ring_surface("淋浴_开放式排水接套", sections, [seal], closed_rows=True)]
    for side in (-1, 1):
        parts.extend((
            rounded_box("淋浴_可提起地漏盖长框", (side * .046, 0, .037), (.010, .101, .008), .0014, steel),
            rounded_box("淋浴_可提起地漏盖短框", (0, side * .046, .037), (.082, .010, .008), .0014, steel),
            rounded_box("淋浴_盖下承托", (side * .036, 0, .033), (.006, .094, .005), .001, steel),
        ))
    for i in range(-4, 5):
        parts.append(rounded_box("淋浴_排水盖倒圆栅片", (0, i * .0095, .037),
                                 (.088, .0045, .008), .0012, steel))
    return parts


def screen(steel, dark, seal):
    glass = room_material("淋浴_钢化净玻璃", (0.975, 0.99, 0.98), 0.045)
    shader = glass.node_tree.nodes["Principled BSDF"]
    shader.inputs["Transmission Weight"].default_value = 1.0
    shader.inputs["Roughness"].default_value = .017
    shader.inputs["IOR"].default_value = 1.50
    top = GLASS_BOTTOM + GLASS_HEIGHT
    parts = [
        rounded_box("淋浴_固定钢化玻璃", (GLASS_X, GLASS_CENTER_Y, (GLASS_BOTTOM + top) / 2),
                    (GLASS_THICKNESS, GLASS_LENGTH, GLASS_HEIGHT), .0008, glass),
        rounded_box("淋浴_玻璃底部连续透灰密封条", (GLASS_X, GLASS_CENTER_Y, RAISED_EDGE + .004),
                    (.010, GLASS_LENGTH, .008), .001, seal),
    ]
    for y in (-.382, .339):
        parts.append(rounded_box("淋浴_玻璃承重夹底座", (GLASS_X, y, RAISED_EDGE + .0025),
                                 (.034, .059, .005), .0017, steel))
        for side in (-1, 1):
            parts.extend((
                rounded_box("淋浴_底夹弹性衬垫", (GLASS_X + side * .00475, y, GLASS_BOTTOM + .009),
                            (.0015, .045, .021), .00065, dark),
                rounded_box("淋浴_玻璃底部双片夹座", (GLASS_X + side * .00925, y, GLASS_BOTTOM + .008),
                            (.0075, .050, .024), .002, steel),
            ))
        for offset in (-.0215, .0215):
            parts.append(rod("淋浴_底座朝外侧沉头螺钉", (GLASS_X + .012, y + offset, RAISED_EDGE + .0044),
                             (GLASS_X + .012, y + offset, RAISED_EDGE + .0052), .0022, steel))

    brace_y, brace_z = -.318, top + .008
    west = -WIDTH / 2
    parts.extend((
        rod("淋浴_固定屏横向稳定杆", (west + .013, brace_y, brace_z),
            (GLASS_X - .014, brace_y, brace_z), .009, steel),
        rounded_box("淋浴_稳定杆可拆墙座", (west + .006, brace_y, brace_z),
                    (.012, .045, .046), .0036, steel),
        rod("淋浴_稳定杆锁紧套", (west + .007, brace_y, brace_z),
            (west + .045, brace_y, brace_z), .011, steel),
        rounded_box("淋浴_玻璃顶夹跨梁", (GLASS_X, brace_y, top + .008),
                    (.034, .041, .012), .0024, steel),
        rounded_box("淋浴_玻璃顶边隔离垫", (GLASS_X, brace_y, top + .001),
                    (.008, .034, .002), .00075, dark),
    ))
    for side in (-1, 1):
        parts.extend((
            rounded_box("淋浴_顶夹弹性衬垫", (GLASS_X + side * .00475, brace_y, top - .008),
                        (.0015, .033, .020), .00065, dark),
            rounded_box("淋浴_顶夹独立颊板", (GLASS_X + side * .01025, brace_y, top - .005),
                        (.0095, .041, .026), .002, steel),
        ))
    return parts


def rainfall(steel, dark):
    y, valve_z = -.159, 1.052
    rear, head_x = -WIDTH / 2, -0.153
    pressure_x = rear + .062
    parts = [rod("淋浴_双端恒温阀体", (pressure_x, y - .095, valve_z), (pressure_x, y + .095, valve_z),
                 .029, steel)]
    for side in (-1, 1):
        feed = y + side * .075
        end = y + side * .095
        parts.extend((
            rod("淋浴_冷热水独立法兰", (rear, feed, valve_z), (rear + .015, feed, valve_z), .031, steel),
            rod("淋浴_冷热水离墙接头", (rear + .012, feed, valve_z), (pressure_x - .012, feed, valve_z), .014, steel),
            rod("淋浴_联接锁母", (rear + .036, feed, valve_z), (rear + .052, feed, valve_z), .019, steel),
            rod("淋浴_控制旋钮接缝", (pressure_x, end, valve_z), (pressure_x, end + side * .002, valve_z), .027, dark),
            rod("淋浴_双端控制旋钮", (pressure_x, end + side * .002, valve_z),
                (pressure_x, end + side * .019, valve_z), .028, steel),
            rounded_box("淋浴_旋钮触觉短拨柄", (pressure_x + .028, end + side * .011, valve_z + .010),
                        (.021, .011, .008), .0029, steel),
        ))
    parts.extend((
        rod("淋浴_中段贴墙盖", (rear, y, 1.740), (rear + .014, y, 1.740), .025, steel),
        rod("淋浴_中段支承", (rear + .014, y, 1.740), (pressure_x, y, 1.740), .012, steel),
        rod("淋浴_中段抱箍", (pressure_x, y, 1.728), (pressure_x, y, 1.752), .013, steel),
        rod("淋浴_竖管底端连接帽", (pressure_x, y, valve_z + .025),
            (pressure_x, y, valve_z + .049), .014, steel),
    ))
    z_top, radius = 2.145, .028
    path = [(pressure_x, y, valve_z + .046), (pressure_x, y, z_top - radius)]
    path.extend((pressure_x + radius - radius * cos(a), y, z_top - radius + radius * sin(a))
                for a in (pi * i / 32 for i in range(1, 17)))
    path.append((head_x - radius, y, z_top))
    path.extend((head_x - radius + radius * sin(a), y, z_top - radius + radius * cos(a))
                for a in (pi * i / 32 for i in range(1, 17)))
    parts.append(tube("淋浴_连续圆弯出水立管", path, .0105, steel, sides=48))
    parts.append(rod("淋浴_顶喷球头紧固套", (head_x, y, 2.113), (head_x, y, 2.127), .015, steel))
    head_z = 2.100
    angles = [tau * i / 96 for i in range(96)]
    profile = ((.110, .000), (.115, .001), (.118, .004), (.118, .009),
               (.1155, .012), (.106, .014), (.076, .016), (.039, .017),
               (.015, .017), (.015, .009), (.109, .009))
    circles = [[(head_x + r * cos(a), y + r * sin(a), head_z + z) for a in angles] for r, z in profile]
    parts.extend((
        ring_surface("淋浴_双层卷边顶喷壳", circles, [steel], closed_rows=True),
        cylinder("淋浴_独立低光喷嘴底盘", (head_x, y, head_z + .004), .111, .006, steel, vertices=96),
    ))
    for u in range(-4, 5):
        for v in range(-4, 5):
            if u * u + v * v <= 19:
                parts.append(cylinder("淋浴_雨淋硅胶喷嘴", (head_x + u * .022, y + v * .022, head_z - .0016),
                                      .0028, .0053, dark, vertices=16))
    return parts


def shower_parts():
    steel = room_material("淋浴_低光拉丝不锈钢", (.41, .407, .392), .265, .91)
    dark = room_material("淋浴_石墨色弹性衬垫和喷嘴", (.065, .070, .069), .51)
    seal = room_material("淋浴_透灰密封接套", (.28, .294, .276), .44)
    seal.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = .21
    return [tray(tray_material()), *shower_drain(steel, dark), *screen(steel, dark, seal), *rainfall(steel, dark)]


def wet_wall(west, south, north, center_x, center_y, window):
    original = bpy.data.materials["卫浴_墙砖釉色2"]
    alternating = bpy.data.materials["卫浴_墙砖釉色3"]
    column_w = (north - south) / 12
    for level in range(8, 12):
        z = (level + 0.5) * 0.195
        for col in range(6):
            end_y = min(south + (col + 1) * column_w, center_y + DEPTH / 2)
            start_y = south + col * column_w
            if end_y > start_y + 0.002:
                board("淋浴_西壁上沿釉砖", (west + 0.0045, (start_y + end_y) / 2, z),
                      (0.009, end_y - start_y - 0.0019, 0.1931), (original, alternating)[(col + level) % 2], 2, 0)
    east = center_x + WIDTH / 2
    # 窗台以下整墙铺砖，窗台之上每块砖停在实测窗洞左边。
    for level in range(12):
        z0, z1 = level * 0.195, (level + 1) * 0.195
        end = east if z1 <= window[2] else min(east, window[0] - 0.002)
        for col in range(6):
            x0, x1 = west + col * 0.185, min(west + (col + 1) * 0.185, end)
            if x1 > x0 + 0.002:
                board("淋浴_南壁釉砖", ((x0 + x1) / 2, south + 0.0045, (z0 + z1) / 2),
                      (x1 - x0 - 0.0019, 0.009, 0.1931), (original, alternating)[(col + level) % 2], 2, 0)


def render_glb(render_dir):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(LIBRARY / ASSET / f"{ASSET}.glb"))
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("淋浴回导中性世界")
    scene.world.color = (0.25, 0.25, 0.25)
    floor = room_material("淋浴回导地面", (0.23, 0.245, 0.25), 0.62)
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.002))
    bpy.context.object.data.materials.append(floor)
    area_light("淋浴回导主光", (-1.2, 2.2, 2.9), (0, 0, 1.0), 180, 2.0, (1, 1, 1))
    area_light("淋浴回导玻璃边光", (2.0, -0.9, 2.46), (0, 0, 1.0), 115, 1.4, (1, 1, 1))
    scene.camera = scene_camera(scene, "shower-glb", (2.6, 3.5, 2.76), (0, 0, 1.03), 49)
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = 2.75
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = (850, 980)
    scene.render.filepath = str(render_dir / "bathroom-shower-glb.png")
    bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=STAGES / "bathroom-vanity/house.blend")
    parser.add_argument("--output", type=Path, default=STAGES / "bathroom-shower/house.blend")
    parser.add_argument("--renders", type=Path, default=ROOT / "renders/S003")
    parser.add_argument("--candidate", type=Path, help="在正式库之外独立输出 A114")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.candidate:
        output = args.candidate.resolve()
        if output.name != ASSET or output.is_relative_to(LIBRARY):
            parser.error("请在正式资产库之外指定 A114 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        parts = shower_parts()
        bpy.context.view_layer.update()
        write_asset_package(own_collection(ASSET, parts, (0, 0, 0)), output)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error("输出工程需与输入工程分开")

    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    walls = {row[0]: row for row in WALLS}
    west = walls["bedroom_east"][2] + walls["bedroom_east"][5] / 2
    south = walls["south"][2] + walls["south"][5] / 2
    north = walls["bath_north"][2] - walls["bath_north"][5] / 2
    window = next(opening for opening in walls["south"][-1] if 4 < opening[0] < 6)
    for name in ("STUDY_shower_tray", "STUDY_shower_screen"):
        bpy.data.objects.remove(scene.objects[name], do_unlink=True)
    floor = next(obj for obj in scene.objects if obj.name.startswith("卫浴_砂岩地砖"))
    tile_z = max((floor.matrix_world @ vertex.co).z for vertex in floor.data.vertices)
    x = west + 0.009 + WIDTH / 2
    y = south + 0.009 + DEPTH / 2
    wet_wall(west, south, north, x, y, window)
    place_new(ASSET, shower_parts(), (x, y, tile_z))
    views = {
        "bathroom-shower": ((6.48, 1.40, 1.51), (4.63, 0.72, 1.10), 21),
        "shower-base-detail": ((4.96, 1.46, 1.16), (4.56, 0.74, 0.060), 34),
    }
    cameras = {name: scene_camera(scene, name, *cam) for name, cam in views.items()}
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
