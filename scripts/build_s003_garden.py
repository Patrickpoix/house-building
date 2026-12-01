"""完成庭边书屋的屋盖、入户步道及窗外庭院。"""

import argparse
from math import atan2, cos, hypot, radians, sin, tau
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from build_a019_study import rounded_box
from build_s001_openings import coat_glazing
from build_s001_whitebox import HEIGHT, WALLS
from build_s003_bedroom import STAGES
from build_s003_bookshelf_study import board, white_oak_material
from build_s003_cooktop import scene_camera
from build_s003_garden_shrub import garden_shrub
from build_s003_living import LIBRARY, RENDERS, mesh_object, place_new, room_material
from build_s003_lived_in import own_collection, write_asset_package
from render_s003_review import EXTERIOR_EXPOSURE_OFFSETS


TREE, SHRUB, PAVER, SCREEN = "A131", "A132", "A133", "A134"
GRADE = -0.20
PAVER_WIDTH, PAVER_LENGTH = 0.72, 0.57
SCREEN_WIDTH, SCREEN_HEIGHT = 1.80, 1.62
GABLE_MESH = "屋盖_封闭两侧山墙"
GABLE_INSIDE_SETBACK = 0.005
CEILING = "ceiling_hidden_for_inspection"
CEILING_EDGE_SETBACK = 0.010
SOFFIT = "屋盖_檐底木饰面"
GRASS = "庭院_草地"
LAWN_EDGE = "庭院_草地边缘立体叶片"
GRAVEL_BEDS = (
    ("南入口", (6.84, 10.21), (-5.95, 0.01)),
    ("西侧碎石温庭", (-2.17, 0.01), (3.70, 9.96)),
    ("北侧碎石庭", (-1.97, 10.00), (9.97, 12.42)),
    ("东侧碎石边", (10, 11.32), (2.07, 9.92)),
)
SHRUB_GROUPS = (
    ("北窗碎石", False, ((2.7, 11.92, 25, .68), (3.46, 11.69, 141, .80), (4.1, 12.07, 81, .73),
                        (6.81, 11.76, 88, .74), (7.55, 11.70, 201, .85), (8.33, 11.78, -35, .57),
                        (9.67, 11.68, 52, .74))),
    ("西窗碎石", False, ((-1.33, 4.51, 24, .72), (-1.85, 5.04, 99, .79),
                        (-1.30, 7.79, -43, .64), (-1.79, 8.22, 60, .81))),
    ("南入口", False, ((6.36, -1.38, 70, .61), (6.75, -1.93, -48, .78),
                       (9.91, -1.70, 25, .75), (10.36, -1.19, 117, .64), (10.98, 6.67, 51, .66))),
    ("西侧庭缘", True, ((-6.92, 1.20, 23, 1.30), (-7.70, 1.80, 61, 1.55), (-7.19, 2.73, 108, 1.28),
                        (-7.30, 6.97, 51, 1.24), (-8.27, 7.52, 84, 1.62), (-7.48, 8.37, 130, 1.48))),
    ("北侧庭缘", True, ((-2.73, 14.10, 44, 1.49), (-1.74, 14.46, 88, 1.20),
                        (2.21, 15.28, 68, 1.58), (3.18, 15.91, -20, 1.38),
                        (7.73, 15.39, 65, 1.62), (8.88, 15.97, 22, 1.18), (9.77, 15.40, 138, 1.22))),
    ("南侧庭缘", True, ((-1.86, -5.37, 149, 1.10), (-.91, -5.92, 59, 1.41),
                        (2.97, -7.28, 74, 1.27), (4.05, -7.61, 54, 1.48), (4.93, -7.09, 73, 1.22))),
)
MEADOW = LIBRARY / "environments/meadow_2/meadow_2_4k.hdr"
ROOF_WIDTH = 10.84
EAVES_Z = HEIGHT + 0.19
EAVES_Y = {"south": -0.54, "north": 10.47}
FASCIA_DEPTH = 0.042
VIEWS = {
    "garden-arrival": ((15.1, -11.9, 3.14), (5.88, 3.25, 1.30), 33),
    "garden-northwest": ((-10.8, 16.7, 3.55), (3.95, 7.00, 1.49), 31),
    "garden-from-kitchen": ((6.97, 8.01, 1.59), (8.03, 9.83, 1.32), 32),
    "garden-from-reading-chair": ((3.34, 6.16, 1.55), (1.28, 8.62, 1.23), 25),
}


def image_material(label, asset, normal_strength):
    mat = room_material(label, (0.45, 0.45, 0.45), 0.62)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes["Principled BSDF"]
    for suffix, channel in (("diff", "Base Color"), ("rough", "Roughness"), ("nor_gl", "Normal")):
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(LIBRARY / "materials" / asset / f"{asset}_{suffix}_2k.jpg"),
                                         check_existing=True)
        tex.image.colorspace_settings.name = "sRGB" if suffix == "diff" else "Non-Color"
        if suffix == "nor_gl":
            normal = nodes.new("ShaderNodeNormalMap")
            normal.inputs["Strength"].default_value = normal_strength
            links.new(tex.outputs["Color"], normal.inputs["Color"])
            links.new(normal.outputs["Normal"], shader.inputs[channel])
        else:
            links.new(tex.outputs["Color"], shader.inputs[channel])
    return mat


def material_ground(name, points, material, period):
    ground = mesh_object(name, points, [(0, 1, 2, 3)], [material])
    uv = ground.data.uv_layers.new(name="MeterUV")
    for index, point in enumerate(points):
        uv.data[index].uv = (point[0] / period, point[1] / period)
    return ground


def rectangle_ground(name, x, y, height, material, period):
    return material_ground(name, [(x[0], y[0], height), (x[1], y[0], height),
                                  (x[1], y[1], height), (x[0], y[1], height)],
                           material, period)


def ground(site):
    grass = image_material("庭院草地_实拍", "grass_ground", 0.48)
    gravel = image_material("庭院碎石落叶_实拍", "leaf_scattered_gravel", 0.76)
    site.objects["ground"].hide_render = True
    site.objects["ground"].hide_viewport = True
    shader = grass.node_tree.nodes["Principled BSDF"]
    color = shader.inputs["Base Color"].links[0].from_socket
    tint = grass.node_tree.nodes.new("ShaderNodeMixRGB")
    tint.blend_type = "MULTIPLY"
    tint.inputs[0].default_value = 1
    tint.inputs[2].default_value = (0.55, 0.70, 0.39, 1)
    grass.node_tree.links.new(color, tint.inputs[1])
    grass.node_tree.links.new(tint.outputs["Color"], shader.inputs["Base Color"])
    rectangle_ground(GRASS, (-150, 150), (-150, 150), GRADE, grass, 1.76)
    for name, x, y in GRAVEL_BEDS:
        rectangle_ground("庭院_" + name, x, y, GRADE + 0.004, gravel, 1.80)


def bed_distance(x, y, bounds):
    (left, right), (low, high) = bounds
    return hypot(max(left - x, x - right, 0), max(low - y, y - high, 0))


def lawn_edge(scene):
    if GRASS not in scene.objects or LAWN_EDGE in scene.objects:
        raise ValueError("草地边缘精修需要已铺草地且未重复装配")
    rng = Random(317)
    vertices, faces, colors = [], [], []
    borders = [(x, y) for _, x, y in GRAVEL_BEDS]
    footprint = ((0, 10), (0, 10))
    spacing, width = .075, 2.20
    xmin = min(x[0] for x, _ in borders) - width
    xmax = max(x[1] for x, _ in borders) + width
    ymin = min(y[0] for _, y in borders) - width
    ymax = max(y[1] for _, y in borders) + width
    # 沿硬质铺面形成连续短草带，向外围平顺过渡到实拍草面。
    for col in range(round((xmax - xmin) / spacing)):
        for row in range(round((ymax - ymin) / spacing)):
            x, y = xmin + spacing * (col + rng.random()), ymin + spacing * (row + rng.random())
            distance = min(bed_distance(x, y, bounds) for bounds in borders)
            if distance < .026 or bed_distance(x, y, footprint) < .075:
                continue
            transition = 1.35 + .45 * sin(x * .68 + y * .94) + .33 * cos(x * 1.1 - y * .57)
            fade = max(0., min(1., (transition - distance) / .91))
            if rng.random() >= fade:
                continue
            tuft = rng.uniform(.031, .069) * (.57 + .43 * fade)
            phase = rng.random()
            for leaf in range(5):
                azimuth = (leaf + phase + .35 * rng.random()) * tau / 5
                dx, dy = cos(azimuth), sin(azimuth)
                height = tuft * rng.uniform(.59, 1.25)
                spread = min(distance - .006, height * rng.uniform(.38, .76))
                width_leaf = rng.uniform(.0009, .0018)
                green = rng.uniform(.84, 1.08)
                index = len(vertices)
                for t in (0, .28, .60, .85, 1.):
                    reach = .004 + spread * t**1.6
                    z = GRADE - .003 + height * sin(1.92 * t)
                    px, py = x + dx * reach, y + dy * reach
                    half = width_leaf * (1 - t)**.6 * (0.78 + .35 * sin(3.14 * t))
                    across = (-dy * half, dx * half)
                    ridge = half * .26
                    shade = (green * (.095 + .059 * t), green * (.143 + .078 * t), green * (.050 + .040 * t), 1.)
                    if t == 1.:
                        vertices.append((px, py, z))
                        colors.append(shade)
                    else:
                        vertices.extend(((px - across[0], py - across[1], z), (px, py, z + ridge),
                                         (px + across[0], py + across[1], z)))
                        colors.extend((shade,) * 3)
                for row in range(index, index + 9, 3):
                    faces.extend(((row, row + 3, row + 4, row + 1), (row + 1, row + 4, row + 5, row + 2)))
                faces.extend(((index + 9, index + 12, index + 10), (index + 10, index + 12, index + 11)))
    for name, (left, right), (low, high) in GRAVEL_BEDS:
        if any(left <= x <= right and low <= y <= high for x, y, _ in vertices):
            raise ValueError(f"草叶伸入{name}碎石边界")
    leaves = room_material("庭院草叶_根部至叶尖", (.11, .18, .07), .56)
    nodes, links = leaves.node_tree.nodes, leaves.node_tree.links
    shader = nodes["Principled BSDF"]
    shader.inputs["Specular IOR Level"].default_value = .20
    tint = nodes.new("ShaderNodeVertexColor")
    tint.layer_name = "叶片生长色"
    links.new(tint.outputs["Color"], shader.inputs["Base Color"])
    translucent = nodes.new("ShaderNodeBsdfTranslucent")
    links.new(tint.outputs["Color"], translucent.inputs["Color"])
    thin = nodes.new("ShaderNodeMixShader")
    thin.inputs[0].default_value = .14
    links.new(shader.outputs[0], thin.inputs[1])
    links.new(translucent.outputs[0], thin.inputs[2])
    links.new(thin.outputs[0], nodes["Material Output"].inputs["Surface"])
    edge = mesh_object(LAWN_EDGE, vertices, faces, [leaves])
    color_attribute = edge.data.color_attributes.new(name=tint.layer_name, type="FLOAT_COLOR", domain="POINT")
    color_attribute.data.foreach_set("color", [value for color in colors for value in color])
    for face in edge.data.polygons:
        face.use_smooth = True


def gable_inside_faces():
    west, east = (wall for wall in WALLS if wall[0] in {"west", "east"})
    return west[2] + west[5] / 2, east[2] - east[5] / 2


def separate_gable_inner_faces(gable):
    west, east = gable_inside_faces()
    # 山墙封口向下进入外墙，内面退入墙身以消除共面阴影。
    offsets = {round(west, 5): -GABLE_INSIDE_SETBACK, round(east, 5): GABLE_INSIDE_SETBACK}
    for vertex in gable.data.vertices:
        vertex.co.x += offsets.get(round(vertex.co.x, 5), 0)
    gable.data.update()


def soffits(wood):
    for side, edge in EAVES_Y.items():
        wall = next(wall for wall in WALLS if wall[0] == side)
        center, depth = wall[2], wall[5]
        direction = 1 if center > edge else -1
        fascia = edge + direction * (FASCIA_DEPTH / 2 - 0.010)
        exterior_wall = center - direction * (depth / 2 - 0.010)
        board(SOFFIT, (5, (fascia + exterior_wall) / 2, EAVES_Z - 0.072),
              (ROOF_WIDTH, abs(exterior_wall - fascia), 0.040), wood, 0, 0.13)


def close_soffits(scene):
    existing = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith(SOFFIT)]
    if len(existing) != len(EAVES_Y):
        raise RuntimeError("输入工程的南北檐底板不齐")
    wood = existing[0].active_material
    for obj in existing:
        bpy.data.objects.remove(obj, do_unlink=True)
    soffits(wood)
    inset_ceiling(scene)


def inset_ceiling(scene):
    ceiling = scene.objects[CEILING]
    world = ceiling.matrix_world
    local = world.inverted()
    limits = {
        limit: (axis, wall[2] + direction * (wall[5] / 2 - CEILING_EDGE_SETBACK))
        for limit, axis, direction in (("west", 0, -1), ("east", 0, 1),
                                        ("south", 1, -1), ("north", 1, 1))
        for wall in WALLS if wall[0] == limit
    }
    # 将吊顶边藏入外墙，保留室内下表面及灯具原安装标高。
    for vertex in ceiling.data.vertices:
        point = world @ vertex.co
        for low, high in (("west", "east"), ("south", "north")):
            axis, minimum = limits[low]
            _, maximum = limits[high]
            point[axis] = min(max(point[axis], minimum), maximum)
        vertex.co = local @ point
    ceiling.data.update()


def roof():
    dark = room_material("屋盖_炭灰立边金属", (0.079, 0.092, 0.090), 0.44, 0.52)
    rib = room_material("屋盖_扣缝细边", (0.062, 0.071, 0.069), 0.38, 0.56)
    cedar, _ = white_oak_material("檐底_浅色木板", "WoodUV")
    wall = next(obj.active_material for obj in bpy.context.scene.objects if obj.name.startswith("wall_north"))
    ridge, ridge_y = HEIGHT + 1.08, 4.78
    eaves = EAVES_Z
    width = ROOF_WIDTH
    for side, edge_y in EAVES_Y.items():
        wall_y = next(wall[2] for wall in WALLS if wall[0] == side)
        length = hypot(ridge_y - edge_y, ridge - eaves)
        slope = atan2(ridge - eaves, ridge_y - edge_y)
        mid_y = (ridge_y + edge_y) / 2
        mid_z = (ridge + eaves) / 2
        cover = rounded_box("屋盖_双向排水金属坡面", (5, mid_y, mid_z), (width, length + 0.04, 0.035),
                            0.007, dark)
        cover.rotation_euler.x = slope
        for index in range(26):
            x = 5 - width / 2 + 0.12 + index * (width - 0.24) / 25
            seam = rounded_box("屋盖_直立锁边", (x, mid_y - 0.014 * sin(slope), mid_z + 0.027),
                               (0.018, length - 0.018, 0.029), 0.004, rib)
            seam.rotation_euler.x = slope
        rounded_box("屋盖_檐口包边", (5, edge_y, eaves - 0.034), (width + 0.02, FASCIA_DEPTH, 0.16), 0.006, rib)
        wall_top = eaves + (ridge - eaves) * abs((wall_y - edge_y) / (ridge_y - edge_y))
        board("屋盖_檐下墙体封口", (5, wall_y, (HEIGHT + wall_top) / 2),
              (9.60, 0.20, wall_top - HEIGHT), wall, 0, 0)
        for x in (-0.43, 10.43):
            fascia = rounded_box("屋盖_山墙斜封檐板", (x, mid_y, mid_z - 0.053),
                                 (0.049, length + 0.02, 0.124), 0.008, dark)
            fascia.rotation_euler.x = slope
    soffits(cedar)
    inset_ceiling(bpy.context.scene)
    rounded_box("屋盖_屋脊扣帽", (5, ridge_y, ridge + 0.023), (width + 0.035, 0.094, 0.038), 0.010, rib)
    profile = [(0, HEIGHT - 0.025), (10, HEIGHT - 0.025),
               (10, eaves + (ridge - eaves) * 0.47 / (10.47 - ridge_y)),
               (ridge_y, ridge - 0.017), (0, eaves + (ridge - eaves) * 0.54 / (ridge_y + 0.54))]
    west, east = gable_inside_faces()
    vertices = [(x, y, z) for x in (-0.002, west, east, 10.002) for y, z in profile]
    faces = []
    for start in (0, 10):
        faces.extend((tuple(reversed(range(start, start + 5))), tuple(range(start + 5, start + 10))))
        for index in range(5):
            a, b = start + index, start + (index + 1) % 5
            faces.append((a, b, b + 5, a + 5))
    separate_gable_inner_faces(mesh_object(GABLE_MESH, vertices, faces, [wall]))
    for x in (-0.014, 10.014):
        board("屋盖_山墙滴水线", (x, 5, HEIGHT + 0.004), (0.032, 10.006, 0.040), rib, 1, 0)


def exterior_trim():
    wood, _ = white_oak_material("入口_浅烟木竖向饰面", "WoodUV")
    stone = image_material("外墙_水泥勒脚", "concrete_floor_worn_001", 0.48)
    trim = room_material("入口_灰褐包边", (0.122, 0.104, 0.083), 0.44, 0.35)
    entry = next(wall for wall in WALLS if wall[0] == "south")
    left, right, _, high = next(opening for opening in entry[-1] if opening[2] == 0)
    segments = ((7.24, left, 0.035), (left, right, high), (right, 9.65, 0.035))
    for start, end, low in segments:
        total = end - start
        count = round(total / 0.135)
        pitch = total / count
        for index in range(count):
            x = start + pitch * (index + 0.5)
            board("入口_可换木板", (x, -0.019, (low + 2.95) / 2),
                  (pitch - 0.005, 0.035, 2.95 - low), wood, 2, x * 0.66)
    board("入口_木饰面上收边", (8.445, -0.025, 2.951), (2.43, 0.044, 0.028), trim, 0, 0)
    for start, end, y in ((0, left, -0.012), (right, 10, -0.012), (0, 10, 10.012)):
        board("外墙_横向防溅勒脚", ((start + end) / 2, y, -0.068),
              (end - start, 0.034, 0.267), stone, 0, 0.43)
    for x in (-0.012, 10.012):
        board("外墙_山墙防溅勒脚", (x, 5, -0.068), (0.034, 10, 0.267), stone, 1, 0.24)


def link_copy(asset, location, angle=0, scale=1):
    obj = asset.copy()
    obj.location = location
    obj.rotation_euler.z = angle
    obj.scale = (scale,) * 3
    bpy.context.scene.collection.objects.link(obj)
    return obj


def refine_shrubs(scene, candidate):
    base = scene.objects[SHRUB]
    existing = base.instance_collection
    for obj in list(scene.objects):
        if obj != base and obj.instance_collection == existing:
            bpy.data.objects.remove(obj, do_unlink=True)
    if candidate:
        with bpy.data.libraries.load(str(candidate.resolve()), link=True, relative=True) as (src, dst):
            if SHRUB not in src.collections:
                raise RuntimeError("候选溲疏缺少可链接集合")
            dst.collections = [SHRUB]
        base.instance_collection = dst.collections[0]

    for group, backdrop, placements in SHRUB_GROUPS:
        for index, (x, y, angle, scale) in enumerate(placements, 1):
            gravel = any(bed_distance(x, y, (xs, ys)) == 0 for _, xs, ys in GRAVEL_BEDS)
            origin = (x, y, GRADE + (.004 if gravel else 0.) - .003)
            if (group, index) == (SHRUB_GROUPS[0][0], 1):
                plant = base
                plant.location = origin
                plant.rotation_euler.z = radians(angle)
                plant.scale = (scale,) * 3
            else:
                plant = link_copy(base, origin, radians(angle), scale)
                plant.name = f"庭院_白花_{group}_{index:02}"
            plant["garden_backdrop"] = backdrop


def meadow_view(world):
    nodes, links = world.node_tree.nodes, world.node_tree.links
    output = nodes["World Output"].inputs["Surface"]
    daylight = output.links[0].from_socket
    photo = nodes.new("ShaderNodeTexEnvironment")
    photo.label = "庭院远景 · Meadow 2"
    photo.image = bpy.data.images.load(str(MEADOW), check_existing=True)
    photo.image.pack()
    sky_direction = nodes.new("ShaderNodeVectorRotate")
    sky_direction.rotation_type = "Z_AXIS"
    sky_direction.inputs["Angle"].default_value = radians(177)
    links.new(nodes.new("ShaderNodeTexCoord").outputs["Generated"], sky_direction.inputs["Vector"])
    links.new(sky_direction.outputs["Vector"], photo.inputs["Vector"])
    visible = nodes.new("ShaderNodeBackground")
    visible.inputs["Strength"].default_value = 1.25
    links.new(photo.outputs["Color"], visible.inputs["Color"])

    # 相机和穿过玻璃的直视光线读取庭院远景，原日光继续负责室内外照明。
    ray = nodes.new("ShaderNodeLightPath")
    primary = nodes.new("ShaderNodeMath")
    primary.operation = "LESS_THAN"
    primary.inputs[1].default_value = .5
    links.new(ray.outputs["Diffuse Depth"], primary.inputs[0])
    through_glass = nodes.new("ShaderNodeMath")
    through_glass.operation = "MULTIPLY"
    links.new(primary.outputs[0], through_glass.inputs[0])
    links.new(ray.outputs["Is Transmission Ray"], through_glass.inputs[1])
    photo_factor = nodes.new("ShaderNodeMath")
    photo_factor.operation = "MAXIMUM"
    links.new(ray.outputs["Is Camera Ray"], photo_factor.inputs[0])
    links.new(through_glass.outputs[0], photo_factor.inputs[1])
    view_mix = nodes.new("ShaderNodeMixShader")
    view_mix.label = "庭院远景与住宅日光"
    links.new(photo_factor.outputs[0], view_mix.inputs[0])
    links.new(daylight, view_mix.inputs[1])
    links.new(visible.outputs[0], view_mix.inputs[2])
    links.new(view_mix.outputs[0], output)


def grade_to_meadow(ground):
    nodes, links = ground.active_material.node_tree.nodes, ground.active_material.node_tree.links
    grass = nodes["Principled BSDF"]
    grass.inputs["Specular IOR Level"].default_value = .12
    tint = grass.inputs["Base Color"].links[0].from_node
    tint.inputs[2].default_value = (.20, .46, .31, 1)
    output = nodes["Material Output"].inputs["Surface"]
    near_grade = output.links[0].from_socket
    point = nodes.new("ShaderNodeNewGeometry")
    distance = nodes.new("ShaderNodeVectorMath")
    distance.operation = "DISTANCE"
    distance.inputs[1].default_value = (5, 5, GRADE)
    links.new(point.outputs["Position"], distance.inputs[0])
    falloff = nodes.new("ShaderNodeMapRange")
    falloff.interpolation_type = "SMOOTHERSTEP"
    falloff.inputs["From Min"].default_value = 12
    falloff.inputs["From Max"].default_value = 21
    links.new(distance.outputs["Value"], falloff.inputs["Value"])
    mix = nodes.new("ShaderNodeMixShader")
    mix.label = "草地接入远景"
    links.new(falloff.outputs["Result"], mix.inputs[0])
    links.new(near_grade, mix.inputs[1])
    links.new(nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], output)


def garden_backdrop(scene):
    if scene.objects.get("庭院_西侧林缘_01"):
        raise RuntimeError("输入工程已布置庭院远景")
    meadow_view(scene.world)
    grade_to_meadow(scene.objects[GRASS])
    for direction, positions in (
        ("西侧林缘", (
            (SHRUB, -7.0, -1.10, 23, 1.41), (SHRUB, -6.3, .40, 61, .94),
            (TREE, -9.3, 1.9, 110, .92), (SHRUB, -7.0, 2.6, 11, 1.27),
            (SHRUB, -7.75, 4.27, 107, 1.31), (SHRUB, -6.31, 5.37, 51, .75),
            (SHRUB, -8.2, 7.40, 84, 1.72), (SHRUB, -7.14, 8.92, 130, 1.46),
            (SHRUB, -8.4, 10.70, 78, 1.25),
        )),
        ("北侧林缘", (
            (SHRUB, -2.7, 14.2, 44, 1.65), (SHRUB, -.82, 14.66, 88, 1.08),
            (SHRUB, 1.55, 15.2, 68, 1.66), (TREE, 1.05, 16.6, 34, .90),
            (SHRUB, 3.07, 16.0, -20, 1.43), (SHRUB, 4.4, 15.6, 48, 1.13),
            (SHRUB, 7.70, 15.9, 65, 1.57), (SHRUB, 9.18, 15.25, 22, 1.21),
        )),
        ("南窗外", (
            (SHRUB, -1.97, -5.33, 149, 1.06), (SHRUB, -.7, -6.14, 59, 1.35),
            (SHRUB, 1.04, -5.72, 29, 1.64), (SHRUB, 2.78, -6.84, 74, 1.27),
            (SHRUB, 4.58, -7.68, 54, 1.48), (SHRUB, 5.8, -7.00, 74, .83),
        )),
    ):
        for index, (asset, x, y, angle, scale) in enumerate(positions, 1):
            plant = link_copy(scene.objects[asset], (x, y, GRADE), radians(angle), scale)
            plant.name = f"庭院_{direction}_{index:02}"
            plant["garden_backdrop"] = True


def plants(asset, source, slug, positions):
    if source:
        path = source / slug / f"{slug}_2k.gltf"
        bpy.ops.import_scene.gltf(filepath=str(path))
        objects = list(bpy.context.selected_objects)
        if not objects or any(obj.type != "MESH" for obj in objects):
            raise RuntimeError(f"无法读取绿植网格：{path}")
        low = min((obj.matrix_world @ Vector(corner)).z for obj in objects for corner in obj.bound_box)
        for obj in objects:
            obj.location.z -= low
        place_new(asset, objects, positions[0][0], positions[0][1])
    else:
        with bpy.data.libraries.load(str(LIBRARY / asset / f"{asset}.blend"), link=True, relative=True) as (src, dst):
            if asset not in src.collections:
                raise RuntimeError(f"{asset} 缺少可链接集合")
            dst.collections = [asset]
        base = bpy.data.objects.new(asset, None)
        base.instance_type = "COLLECTION"
        base.instance_collection = dst.collections[0]
        base.location, base.rotation_euler.z = positions[0][:2]
        bpy.context.scene.collection.objects.link(base)
    base = bpy.context.scene.objects[asset]
    base.scale = (positions[0][2],) * 3
    for location, angle, scale in positions[1:]:
        link_copy(base, location, angle, scale)


def paths():
    stone = image_material("步道_细磨浅灰板", "concrete_floor_worn_001", 0.58)
    # 以已建门洞中心对齐最高一块踏步，其余板面略低以露出接缝。
    entry_wall = next(wall for wall in WALLS if wall[0] == "south")
    left, right, _, _ = next(opening for opening in entry_wall[-1] if opening[2] == 0)
    step_center = (left + right) / 2
    tile = board("步道_独立方石", (0, 0, 0.028), (PAVER_WIDTH, PAVER_LENGTH, 0.056), stone, 1, 0.09)
    tile.modifiers[0].width = 0.012
    # 板底沉入碎石表面 1 mm，板角受承托。
    bed_z = GRADE + 0.003
    place_new(PAVER, [tile], (step_center - PAVER_WIDTH / 2 - 0.008, -1.19, bed_z))
    paver = bpy.context.scene.objects[PAVER]
    for row in range(8):
        y = -1.19 - row * (PAVER_LENGTH + 0.022)
        for side in (-1, 1):
            if row or side > 0:
                link_copy(paver, (step_center + side * (PAVER_WIDTH / 2 + 0.008), y, bed_z))
    for i in range(16):
        link_copy(paver, (-1.5 + i * 0.74, 10.72, bed_z))
    threshold = board("入户_宽踏步及落尘平台", (step_center, -0.434, -0.101),
                      (1.42, 0.868, 0.176), stone, 0, 0.38)
    threshold.modifiers[0].width = 0.011


def privacy_screen():
    wood, _ = white_oak_material("庭院屏风_浅木竖条", "WoodUV")
    steel = room_material("庭院屏风_下端锚固套", (0.115, 0.106, 0.091), 0.50, 0.54)
    width, height = SCREEN_WIDTH, SCREEN_HEIGHT
    parts = []
    for x in (-width / 2 + 0.039, width / 2 - 0.039):
        parts.extend((board("庭院屏风_立柱", (x, 0, height / 2 + 0.025), (0.078, 0.081, height - 0.025), wood, 2, x),
                      board("庭院屏风_立柱底套", (x, 0, 0.036), (0.09, 0.09, 0.072), steel, 2, 0)))
    for z in (0.19, 1.43):
        parts.append(board("庭院屏风_背面横撑", (0, 0.010, z), (width - 0.146, 0.046, 0.067), wood, 0, z))
    for i in range(21):
        x = (width - 0.206) * (i / 20 - 0.5)
        parts.append(board("庭院屏风_通风竖条", (x, -0.029, 0.844), (0.051, 0.040, 1.46), wood, 2, i * 0.11))
    place_new(SCREEN, parts, (6.1, 12.36, GRADE))
    screen = bpy.context.scene.objects[SCREEN]
    for x in (7.94, 9.78):
        link_copy(screen, (x, 12.36, GRADE))
    for y in (4.5, 6.34, 8.18):
        link_copy(screen, (12.15, y, GRADE), -radians(90))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=STAGES / "bedroom-lighting/house.blend")
    parser.add_argument("--output", type=Path, default=STAGES / "garden-enclosure/house.blend")
    parser.add_argument("--plant-source", type=Path)
    parser.add_argument("--renders", type=Path, default=RENDERS)
    parser.add_argument("--views", nargs="+", choices=VIEWS, default=list(VIEWS))
    repair = parser.add_mutually_exclusive_group()
    repair.add_argument("--repair-gable", action="store_true", help="修复已建工程中的共面山墙，另存工程")
    repair.add_argument("--clear-glazing", action="store_true", help="为已建住宅的普通窗配置低反射清玻璃")
    repair.add_argument("--close-soffits", action="store_true", help="补齐檐底搭接并修复吊顶外沿共面")
    repair.add_argument("--meadow-backdrop", action="store_true", help="在已建工程中装配庭院林缘与照片远景")
    repair.add_argument("--lawn-edge", action="store_true", help="在已建庭院的草地边缘补立体叶片")
    repair.add_argument("--shrub-candidate", type=Path, help="输出独立的矮生溲疏候选")
    repair.add_argument("--refine-shrubs", action="store_true", help="将庭院白花调成弧枝灌丛组团")
    parser.add_argument("--shrub-library", type=Path, help="临时住宅使用库外 A132 BLEND")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.shrub_candidate:
        folder = args.shrub_candidate.resolve()
        if folder.name != SHRUB or folder.is_relative_to(LIBRARY):
            parser.error(f"请指定正式库外的 {SHRUB} 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        collection = own_collection(SHRUB, garden_shrub(), (0, 0, 0))
        write_asset_package(collection, folder)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error("输出工程需与输入工程分开")
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    if args.shrub_library and not args.refine_shrubs:
        parser.error("指定库外灌丛时需同时使用 --refine-shrubs")
    if args.repair_gable or args.clear_glazing or args.close_soffits or args.meadow_backdrop or args.lawn_edge or args.refine_shrubs:
        if args.repair_gable:
            gable = scene.objects.get(GABLE_MESH)
            if not gable or gable.type != "MESH":
                raise RuntimeError(f"输入工程缺少 {GABLE_MESH}")
            separate_gable_inner_faces(gable)
        elif args.clear_glazing:
            coat_glazing(bpy.data.materials["opening_glass"])
        elif args.close_soffits:
            close_soffits(scene)
        elif args.lawn_edge:
            lawn_edge(scene)
        elif args.refine_shrubs:
            refine_shrubs(scene, args.shrub_library)
        else:
            garden_backdrop(scene)
        output.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
        return
    if any(scene.objects.get(asset) for asset in (TREE, SHRUB, PAVER, SCREEN)):
        raise RuntimeError("输入工程已布置庭院")
    ground(scene)
    lawn_edge(scene)
    roof()
    exterior_trim()
    paths()
    privacy_screen()
    plants(TREE, args.plant_source, "tree_small_02", (
        ((-3.40, 6.80, GRADE), 0.91, 0.94), ((5.58, 13.48, GRADE), -1.43, 1.0),
        ((-3.19, 0.96, GRADE), 1.90, 0.86), ((-3.30, 14.48, GRADE), 0.55, 1.12),
        ((14.65, 7.75, GRADE), -0.71, 0.96), ((1.01, -4.96, GRADE), 1.27, 0.91),
    ))
    plants(SHRUB, args.plant_source, "shrub_01", (
        ((-1.55, 4.51, GRADE + 0.006), 0.18, 0.63), ((-1.60, 7.98, GRADE + 0.006), 1.9, 0.60),
        ((3.20, 11.64, GRADE + 0.006), 2.27, 0.58), ((7.19, 11.63, GRADE + 0.006), 0.14, 0.66),
        ((9.72, 11.57, GRADE + 0.006), 1.94, 0.55), ((10.96, 6.67, GRADE + 0.006), 0.88, 0.54),
        ((-1.04, -1.13, GRADE), -0.12, 0.74), ((6.62, -1.11, GRADE), 2.13, 0.56),
        ((9.99, -0.98, GRADE + 0.006), -0.89, 0.52),
    ))
    garden_backdrop(scene)
    if not args.plant_source:
        refine_shrubs(scene, None)
    for name, view in VIEWS.items():
        scene_camera(scene, name, *view)
    scene.camera = scene.objects["garden-from-reading-chair"]
    bpy.ops.file.pack_all()
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)

    args.renders.mkdir(parents=True, exist_ok=True)
    exposure = scene.view_settings.exposure
    for name in args.views:
        scene.camera = scene.objects[name]
        scene.view_settings.exposure = exposure + EXTERIOR_EXPOSURE_OFFSETS.get(name, 0.0)
        scene.render.filepath = str(args.renders.resolve() / f"{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
