"""装配主卧的床头阅读灯与西窗罗马帘。"""

import argparse
from math import atan2, cos, pi, radians, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from build_a019_study import rounded_box
from build_s001_whitebox import WALLS
from build_s003_bedroom import STAGES
from build_s003_bedroom_furnishings import NIGHTSTAND
from build_s003_cooking_station import satin_steel
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import rod
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, RENDERS, cylinder, mesh_object, own_collection, place_new, room_material, textile, write_asset_package
from build_s003_reusable_openings import cut_mortise, hinge_knuckle, parent_parts


LAMP, SHADE = "A129", "A130"
LAMP_YAW = -pi / 2
LAMP_HEAD = Vector((0.06, 0.32, -0.099))
LAMP_WALL_AXIS = "阅读灯_近墙旋转轴"
LAMP_ELBOW_AXIS = "阅读灯_伸臂旋转轴"
SHADE_OVERLAP = 0.13
VIEWS = {
    "bedroom-reading-day": ((2.90, 3.65, 1.60), (1.23, 0.98, 1.25), 24),
    "bedroom-reading-corner": ((1.56, 1.82, 1.46), (0.35, 0.86, 1.16), 38),
    "bedroom-reading-dusk": ((2.90, 3.65, 1.60), (1.23, 0.98, 1.25), 24),
}


def wall_canopy(paint, metal, nylon):
    cover = rounded_box("阅读灯_可拆烟青罩壳", (0, .017, 0), (.100, .026, .146), .009, paint)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, .0065, 0))
    cutter = bpy.context.object
    cutter.dimensions = (.082, .034, .119)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    cutter.data.materials.append(paint)
    cut_mortise(cover, cutter)
    gasket = rounded_box("阅读灯_环形贴墙绝缘垫", (0, .001, 0), (.095, .002, .139), .00065, nylon)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, .001, 0))
    cutter = bpy.context.object
    cutter.dimensions = (.079, .009, .119)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    cutter.data.materials.append(nylon)
    cut_mortise(gasket, cutter)
    plate = rounded_box("阅读灯_冲压墙面安装板", (0, .004, 0), (.081, .004, .122), .0011, metal)
    inlet = cylinder("阅读灯_硬接线进线护圈", (0, .004, 0), .009, .007, nylon, vertices=48)
    inlet.rotation_euler.x = pi / 2
    for part, radius, material in ((plate, .0075, metal), (inlet, .0054, nylon)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=radius, depth=.022,
                                           location=(0, .004, 0), rotation=(pi / 2, 0, 0))
        cutter = bpy.context.object
        cutter.data.materials.append(material)
        cut_mortise(part, cutter)
    parts = [
        gasket, plate, inlet,
        rounded_box("阅读灯_内置驱动器", (.012, .011, -.015), (.042, .011, .063), .0014, nylon),
        rounded_box("阅读灯_压紧式短转接座", (0, .036, .017), (.027, .015, .040), .003, paint),
        rounded_box("阅读灯_拨钮绝缘座", (-.024, .030, -.041), (.018, .003, .024), .0024, nylon),
        rounded_box("阅读灯_短行程拨钮", (-.024, .0328, -.041), (.008, .004, .014), .0014, paint),
        cover,
    ]
    for z in (-.045, .045):
        parts.append(rod("阅读灯_安装板沉头固定帽", (0, .004, z), (0, .008, z), .0032, metal))
    return parts


def joint(name, center, incoming, paint, metal, nylon):
    x, y, z = center
    bridge = rounded_box(name + "_叉耳根座", center + incoming * .022, (.016, .013, .032), .0031, paint)
    bridge.rotation_euler.z = atan2(-incoming.x, incoming.y)
    sleeve = hinge_knuckle(name + "_中间转节", x, y, z - .0075, z + .0075, .0106, paint)
    parts = [cylinder(name + "_贯通销", center, .0027, .041, metal, vertices=32), bridge]
    for sign in (-1, 1):
        low, high = sorted((z + sign * .0088, z + sign * .0185))
        parts.append(hinge_knuckle(name + "_外叉耳", x, y, low, high, .0122, paint))
        anchor = Vector((x, y, (low + high) / 2))
        parts.append(rod(name + "_叉耳过渡肩", anchor + incoming * .007, anchor + incoming * .022, .0047, paint))
        washer = z + sign * .00815
        parts.append(hinge_knuckle(name + "_摩擦垫圈", x, y, washer - .00055, washer + .00055, .0091, nylon))
        parts.append(cylinder(name + "_低冠端帽", (x, y, z + sign * .01925), .0062, .0017, metal, vertices=36))
    return parts, sleeve


def lamp_head(paint, metal, nylon):
    opal = room_material("阅读灯_乳白扩散 PC", (.81, .78, .70), .37)
    shader = opal.node_tree.nodes["Principled BSDF"]
    shader.inputs["Emission Color"].default_value = (1, .76, .52, 1)
    shader.inputs["Emission Strength"].default_value = .46
    white = room_material("阅读灯_灯罩内白色反射涂层", (.75, .73, .67), .42)
    profile = (
        (.0138, .0528), (.024, .0523), (.036, .0495), (.047, .0439), (.0565, .0353),
        (.063, .0255), (.0666, .0152), (.0678, .0064), (.0680, .0027), (.0675, .0011),
        (.0662, .0005), (.0650, .0012), (.0645, .0026), (.0652, .0060), (.0646, .0146),
        (.0610, .0246), (.0546, .0336), (.0455, .0418), (.0352, .0473), (.0236, .0501), (.0138, .0506),
    )
    angles = [tau * i / 128 for i in range(128)]
    rings = [[LAMP_HEAD + Vector((r * cos(a), r * sin(a), z)) for a in angles] for r, z in reversed(profile)]
    shade = ring_surface("阅读灯_双色内外冲压卷边罩", rings, [paint, white], closed_rows=True)
    for face in shade.data.polygons:
        if face.index // 128 < 8:
            face.material_index = 1
    parts = [shade]
    for name, height, radius, depth, material in (
        ("灯罩锁紧颈", .060, .0139, .021, paint),
        ("锁紧颈内衬", .0494, .0142, .003, nylon),
        ("模块铝制散热底盘", .0255, .027, .0045, metal),
        ("可拆低眩光扩散片", .0060, .0610, .0045, opal),
    ):
        parts.append(cylinder("阅读灯_" + name, LAMP_HEAD + Vector((0, 0, height)), radius, depth,
                              material, vertices=96))
    # 乳白扩散片沿外圈落在压圈内的窄台阶上。
    collar = ((.0596, .00305), (.0640, .00305), (.0647, .0038), (.0651, .0062),
              (.0648, .0078), (.06115, .0078), (.06115, .00375), (.0596, .00375))
    rings = [[LAMP_HEAD + Vector((r * cos(a), r * sin(a), z)) for a in angles] for r, z in collar]
    parts.append(ring_surface("阅读灯_独立阶梯压圈", rings, [nylon], closed_rows=True))
    return parts


def lamp_parts():
    paint = room_material("阅读灯_烟青粉末涂层", (.052, .087, .072), .43)
    metal = satin_steel(LAMP)
    nylon = room_material("阅读灯_石墨色绝缘尼龙", (.035, .031, .028), .54)
    base = Vector((0, .057, .017))
    elbow = Vector((-.024, .214, .032))
    lip = LAMP_HEAD + Vector((0, 0, .068))
    first = (elbow - base).normalized()
    second = (lip - elbow).normalized()
    base_parts, base_sleeve = joint("阅读灯_墙侧转轴", base, Vector((0, -1, 0)), paint, metal, nylon)
    elbow_parts, elbow_sleeve = joint("阅读灯_双臂肘轴", elbow, -first, paint, metal, nylon)
    upper = rod("阅读灯_圆管上臂", base + first * .008, elbow - first * .019, .0077, paint)
    reach = rod("阅读灯_前伸斜臂", elbow + second * .008, lip, .0071, paint)
    outer = [elbow_sleeve, reach, *lamp_head(paint, metal, nylon)]
    axes = []
    for name, position in ((LAMP_WALL_AXIS, base), (LAMP_ELBOW_AXIS, elbow)):
        axis = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(axis)
        axis.location = position
        axis.empty_display_size = .026
        axes.append(axis)
    wall_axis, elbow_axis = axes
    parent_parts(elbow_axis, outer)
    inner = [base_sleeve, upper, *elbow_parts, elbow_axis]
    parent_parts(wall_axis, inner)
    return [*wall_canopy(paint, metal, nylon), *base_parts, wall_axis, *inner, *outer]


def shade_headrail(width, spool_positions, rail, polymer, tape):
    half = width / 2
    profile = ((.012, -.039), (.012, -.004), (.015, 0), (.060, 0), (.063, -.003),
               (.063, -.038), (.050, -.038), (.050, -.0355), (.0605, -.0355),
               (.0605, -.0030), (.0145, -.0030), (.0145, -.0365), (.022, -.0365), (.022, -.039))
    parts = [ring_surface("罗马帘_开槽铝盒", [[(x, y, z) for y, z in profile]
                           for x in (half - .0035, -half + .0035)], [rail], (True, True))]
    parts.append(rounded_box("罗马帘_可拆布面粘扣带", (0, .064, -.021), (width - .012, .002, .024), .00065, tape))
    parts.append(rod("罗马帘_联动传动轴", (-half + .038, .036, -.018),
                     (half - .038, .036, -.018), .0045, rail))
    for side in (-1, 1):
        parts.append(rounded_box("罗马帘_端盖", (side * (half - .00175), .0375, -.0195),
                                 (.0035, .051, .039), .0015, polymer))
    parts.append(rounded_box("罗马帘_低压驱动模块", (half - .075, .035, -.019),
                             (.108, .032, .027), .0023, polymer))
    for x in (-width * .42, 0, width * .42):
        parts.extend((
            rounded_box("罗马帘_贴墙支架", (x, .002, -.005), (.036, .004, .050), .0014, rail),
            rounded_box("罗马帘_支架伸臂", (x, .030, .002), (.034, .053, .004), .0014, rail),
            rounded_box("罗马帘_卡轨舌片", (x, .053, -.0015), (.021, .012, .004), .0011, polymer),
        ))
        for z in (-.021, .011):
            parts.append(rod("罗马帘_支架螺钉头", (x, .003, z), (x, .0055, z), .0026, polymer))
    for x in spool_positions:
        for offset, w, radius in ((0, .017, .0090), (-.0094, .0018, .011), (.0094, .0018, .011)):
            parts.append(rod("罗马帘_卷绳轮", (x + offset - w / 2, .036, -.018),
                             (x + offset + w / 2, .036, -.018), radius, polymer))
    return parts


def shade_parts(width):
    cloth = textile("罗马帘_浅燕麦亚麻", (.47, .402, .321))
    hem = textile("罗马帘_折边亚麻", (.445, .380, .305))
    lining = textile("罗马帘_暖色棉衬", (.60, .532, .425))
    tape = room_material("罗马帘_米白织带", (.52, .447, .358), .80)
    rope = room_material("罗马帘_象牙白编织起升绳", (.66, .59, .46), .78)
    rail = room_material("罗马帘_暖灰粉末涂层铝", (.35, .318, .276), .40, .24)
    polymer = room_material("罗马帘_暖灰工程塑料", (.29, .265, .229), .47)
    spine = room_material("罗马帘_玻纤撑杆", (.72, .67, .55), .50)
    stitches = room_material("罗马帘_同色缝线", (.50, .429, .341), .73)
    spools = (-width * .34, 0, width * .34)
    parts = shade_headrail(width, spools, rail, polymer, tape)

    # 各次回折的背谷由撑杆约束，正面弧长来自收起的连续裁片。
    contour = [
        (.065, -.009), (.065, -.033), (.063, -.128), (.063, -.268),
        (.069, -.360), (.085, -.425), (.099, -.477), (.100, -.503),
        (.095, -.520), (.082, -.524), (.069, -.517), (.062, -.495),
        (.057, -.475), (.060, -.473), (.068, -.486), (.080, -.531),
        (.085, -.556), (.081, -.568), (.067, -.574), (.056, -.567),
        (.051, -.547), (.051, -.526), (.057, -.531), (.065, -.554),
        (.070, -.591), (.065, -.614), (.052, -.621), (.044, -.616),
        (.042, -.599), (.043, -.581), (.048, -.584), (.054, -.606),
        (.049, -.634), (.043, -.647), (.038, -.650), (.037, -.660),
    ]
    columns = 100
    stride = columns + 1
    cloth_width = width - .012

    def point(depth, height, x):
        load = min(1, max(0, (-height - .07) / .56))
        sag = load ** 1.35 * cos(pi * x / cloth_width)
        return (x, depth + .005 * sag, height - .014 * sag)

    vertices = [point(depth, z, (i / columns - .5) * cloth_width)
                for depth, z in contour for i in range(stride)]
    faces = []
    for row in range(len(contour) - 1):
        for col in range(columns):
            a = row * stride + col
            faces.append((a, a + 1, a + stride + 1, a + stride))
    fabric = mesh_object("罗马帘_连续亚麻裁片", vertices, faces, [cloth, hem, lining, lining])
    uv = fabric.data.uv_layers.new(name="FabricUV")
    distance = [0.0]
    for a, b in zip(contour, contour[1:]):
        distance.append(distance[-1] + (Vector(a) - Vector(b)).length)
    for face in fabric.data.polygons:
        face.use_smooth = True
        row, col = divmod(face.index, columns)
        if col in (0, columns - 1) or row == len(contour) - 2:
            face.material_index = 1
        for index in face.loop_indices:
            r, c = divmod(fabric.data.loops[index].vertex_index, stride)
            uv.data[index].uv = (c / columns * cloth_width / .23, distance[r] / .23)
    smooth = fabric.modifiers.new("折谷与面料曲率", "SUBSURF")
    smooth.boundary_smooth = "PRESERVE_CORNERS"
    smooth.levels = smooth.render_levels = 2
    thick = fabric.modifiers.new("亚麻面布与棉衬", "SOLIDIFY")
    thick.thickness = .00165
    thick.offset = -.45
    thick.material_offset = 2
    thick.material_offset_rim = 1
    parts.append(fabric)

    cord_paths = [[(x, .045, -.018), (x, .0467, -.024), (x, .0467, -.054)] for x in spools]
    for row in (12, 21, 28, 34):
        depth, z = contour[row]
        edge = cloth_width / 2 - .024
        pocket = [point(depth - .0034, z, edge * (i / 8 - 1)) for i in range(17)]
        bottom = row == 34
        radius = .0044 if bottom else .0034
        # 套袋沿背面车合，留短端露出玻纤杆和底边配重的检修端。
        parts.append(tube("罗马帘_底边配重布袋" if bottom else "罗马帘_背面横撑布袋",
                          pocket, radius, tape, sides=16))
        for side in (-1, 1):
            parts.append(rod("罗马帘_配重端" if bottom else "罗马帘_玻纤杆端",
                             point(depth - .0034, z, side * (edge - .004)),
                             point(depth - .0034, z, side * (edge + .008)),
                             radius - .00055, rail if bottom else spine))
        for x, path in zip(spools, cord_paths):
            eye = Vector(point(depth - .0105, z + .0005, x))
            # 提升绳沿三列导环中心穿过，底端回绕并固定在配重布袋。
            points = [eye + Vector((.0048 * cos(tau * i / 24), .0048 * sin(tau * i / 24), 0))
                      for i in range(25)]
            parts.append(tube("罗马帘_背面提升导环", points, .00105, polymer, sides=8))
            parts.append(rounded_box("罗马帘_导环车缝底带", eye + Vector((0, .007, 0)),
                                     (.011, .0075, .009), .0012, tape))
            path.append(tuple(eye))
    for path in cord_paths:
        x, y, z = path[-1]
        parts.append(tube("罗马帘_独立起升绳", [*path, (x, y, z - .004), (x + .0027, y, z - .005),
                                             (x + .0033, y + .0016, z - .0028)], .00065, rope, sides=8))
    for sign in (-1, 1):
        x = sign * (cloth_width / 2 - .012)
        points = [point(y + .00115, z, x) for y, z in contour[1:-1]]
        parts.append(tube("罗马帘_侧折边压线", points, .00034, stitches, sides=6))
    return parts


def install(scene):
    _, _, axis_x, _, _, thick, openings = next(wall for wall in WALLS if wall[0] == "west")
    wall = axis_x + thick / 2
    y_min, y_max, _, head = openings[0]
    lamp_at = Vector((wall, scene.objects[NIGHTSTAND].location.y, 1.19))
    assert lamp_at.y + 0.10 < y_min
    place_new(LAMP, lamp_parts(), lamp_at, LAMP_YAW)
    place_new(SHADE, shade_parts(y_max - y_min + SHADE_OVERLAP),
              (wall, (y_min + y_max) / 2, head + 0.074), LAMP_YAW)

    light = bpy.data.lights.new("主卧_床头暖光", "AREA")
    light.shape = "DISK"
    light.size = 0.105
    light.energy = 7.0
    light.color = (1.0, 0.68, 0.41)
    light.spread = 1.65
    source = bpy.data.objects.new(light.name, light)
    scene.collection.objects.link(source)
    source.location = lamp_at + Matrix.Rotation(LAMP_YAW, 3, "Z") @ (LAMP_HEAD - Vector((0, 0, 0.005)))
    source.rotation_euler = (0, 0, 0)
    source["fixture"] = LAMP


def contemporary_daylight(scene):
    _, _, axis, _, _, thickness, openings = next(wall for wall in WALLS if wall[0] == "west")
    start, end, low, high = openings[0]
    # 将窗外漫射分量放在百叶下方的净窗洞内，给床面保留侧向光。
    daylight = bpy.data.lights.new("主卧西窗漫射日光", "AREA")
    daylight.shape = "RECTANGLE"
    daylight.size = (end - start) * .86
    daylight.size_y = (high - low) * .58
    daylight.energy = 72
    daylight.color = (1.0, .95, .90)
    daylight.spread = radians(135)
    window = bpy.data.objects.new(daylight.name, daylight)
    scene.collection.objects.link(window)
    window.location = (axis + thickness / 2 + .09, (start + end) / 2, low + (high - low) * .39)
    window.rotation_euler = (pi / 2, 0, -pi / 2)
    # 现有天空继续提供玻璃反光，窗洞漫射只负责室内受光。
    window.visible_glossy = False
    window.visible_transmission = False
    window["lighting_phase"] = "day"

    reading, = (light for light in scene.objects if light.type == "LIGHT" and light.get("fixture") == LAMP)
    reading.hide_render = True
    reading["lighting_phase"] = "dusk"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=STAGES / "kitchen-in-use/house.blend")
    parser.add_argument("--output", type=Path, default=STAGES / "bedroom-lighting/house.blend")
    parser.add_argument("--renders", type=Path, default=RENDERS)
    candidates = parser.add_mutually_exclusive_group()
    candidates.add_argument("--lamp-candidate", type=Path, help="在正式库之外独立输出 A129")
    candidates.add_argument("--shade-candidate", type=Path, help="在正式库之外独立输出 A130")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.lamp_candidate or args.shade_candidate:
        asset = LAMP if args.lamp_candidate else SHADE
        output = (args.lamp_candidate or args.shade_candidate).resolve()
        if output.name != asset or output.is_relative_to(LIBRARY):
            parser.error(f"请在正式资产库之外指定 {asset} 输出目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        west = next(wall for wall in WALLS if wall[0] == "west")
        y_min, y_max, _, _ = west[-1][0]
        parts = lamp_parts() if asset == LAMP else shade_parts(y_max - y_min + SHADE_OVERLAP)
        bpy.context.view_layer.update()
        write_asset_package(own_collection(asset, parts, (0, 0, 0)), output)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error("输出工程需与输入工程分开")
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    if any(scene.objects.get(asset) for asset in (LAMP, SHADE)):
        raise RuntimeError("输入工程已包含主卧新增资产")
    install(scene)
    cameras = {name: scene_camera(scene, name, *view) for name, view in VIEWS.items()}
    scene.camera = cameras["bedroom-reading-day"]
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)

    world_strength = scene.world.node_tree.nodes["Background"].inputs["Strength"]
    args.renders.mkdir(parents=True, exist_ok=True)
    for name, camera in cameras.items():
        scene.camera = camera
        if name.endswith("-dusk"):
            world_strength.default_value *= 0.027
        scene.render.filepath = str(args.renders.resolve() / f"{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
