"""按内置生图参考制作带独立叶柄、陶盆和托碟的室内豆瓣绿。"""

import argparse
from math import cos, radians, sin, tau
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a103_bowl_study import packed_glaze
from build_s003_bedroom import STAGES
from build_s003_cooktop import scene_camera
from build_s003_kitchen_props import lathe
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, RENDERS, mesh_object, own_collection, place_new, room_material, write_asset_package
import texture_a019_study as maps

PLANT = "A192"
VIEWS = {
    "dining-window-plant": ((6.47, 8.70, 1.36), (5.48, 9.56, 1.06), 52),
}


def leaf_materials(output):
    size = maps.RESOLUTION
    u = np.linspace(-1, 1, size, dtype=np.float32)[None, :]
    v = np.linspace(0, 1, size, dtype=np.float32)[:, None]
    across = np.abs(u)
    # 侧脉由基部向叶缘拱行，靠近叶缘逐渐融入蜡质层。
    fan = v - .31 * across - .10 * across**2 + .023 * np.sin(8 * v + 3 * u)
    limits = np.clip((.92 - across) / .38, 0, 1) * np.clip((.81 - v) / .45, 0, 1)
    veins = np.exp(-(np.sin(tau * 3.4 * fan) / .083)**2) * limits
    midrib = np.exp(-(u / (.032 - .019 * v))**2) * (1 - v)**.8
    cells = sum(np.cos(tau * (a * u + b * v)) for a, b in ((51, 79), (79, -34), (41, -85))) / 3
    pigmentation = .93 + .10 * (1 - across) + .090 * v + .055 * np.cos(5.7 * v - 2.2 * u)
    relief = .000055 * midrib + .000017 * veins + .0000028 * cells
    dv, du = np.gradient(relief, .081 / size, .064 / size)
    norm = np.stack((-du, -dv, np.ones_like(du)), axis=-1)
    norm /= np.linalg.norm(norm, axis=-1, keepdims=True)
    normal_image = maps.save_image(f"{PLANT}_叶片_Normal", .5 + .5 * norm, True, output=output, pack=True)

    variants = []
    for label, color, roughness, scale in (
        ("成熟蜡质叶面", (.166, .294, .081), .315, 1.0),
        ("新叶叶面", (.259, .391, .135), .365, .74),
        ("叶背", (.228, .346, .133), .51, .52),
    ):
        mat = room_material("豆瓣绿_" + label, color, roughness, 0)
        tree = mat.node_tree
        shader = tree.nodes["Principled BSDF"]
        shader.inputs["Specular IOR Level"].default_value = .29
        shader.inputs["IOR"].default_value = 1.43
        shader.inputs["Subsurface Weight"].default_value = .095
        shader.inputs["Subsurface Scale"].default_value = .0018
        shader.inputs["Subsurface Radius"].default_value = (.57, 1.0, .29)
        shader.inputs["Coat Weight"].default_value = .16 if scale == 1 else .065
        shader.inputs["Coat Roughness"].default_value = .34
        tint = np.asarray(color, dtype=np.float32)
        pigment = pigmentation[:, :, None] * tint + (.072 * midrib + .025 * veins)[:, :, None] * (.74, .82, .24)
        data_maps = {
            "Base Color": pigment,
            "Roughness": np.clip(roughness + .055 * across + .029 * veins + .013 * cells, 0, 1),
        }
        images = {socket: maps.save_image(f"{PLANT}_{label}_{socket.replace(' ', '')}", data,
                                         socket != "Base Color", output=output, pack=True)
                  for socket, data in data_maps.items()}
        for socket, texture in {**images, "Normal": normal_image}.items():
            image = tree.nodes.new("ShaderNodeTexImage")
            image.image = texture
            value = image.outputs["Color"]
            if socket == "Normal":
                normal = tree.nodes.new("ShaderNodeNormalMap")
                normal.inputs["Strength"].default_value = scale * .66
                tree.links.new(value, normal.inputs["Color"])
                value = normal.outputs["Normal"]
            tree.links.new(value, shader.inputs[socket])
        variants.append(mat)
    return variants


def stem(name, points, radius, material, tip_ratio=.29):
    points = [points[0], points[0].lerp(points[1], 0.10), *points[1:-1],
              points[-2].lerp(points[-1], 0.90), points[-1]]
    rings = []
    axis = Vector((0, 1, 0)) if abs((points[-1] - points[0]).normalized().y) < .75 else Vector((1, 0, 0))
    for i, point in enumerate(points):
        ratio = i / (len(points) - 1)
        cut = radius * (1 - ratio * (1 - tip_ratio))
        tangent = (points[min(i + 1, len(points) - 1)] - points[max(0, i - 1)]).normalized()
        lateral = tangent.cross(axis).normalized()
        vertical = tangent.cross(lateral)
        rings.append([point + cut * (lateral * cos(tau * j / 16) + vertical * sin(tau * j / 16))
                      for j in range(16)])
    result = ring_surface(name, rings, [material], (True, True))
    result.modifiers.new("幼茎轮廓细化", "SUBSURF").levels = 2
    return result


def blade(name, start, along, width, length, curl, twist, top, underside):
    lateral = Vector((-along.y, along.x, 0)).normalized()
    upwards = along.cross(lateral).normalized()
    rows, cols = 39, 19
    grids = rows * cols
    vertices, faces = [], []
    for side in (1, -1):
        for row in range(rows):
            t = .002 + .996 * row / (rows - 1)
            outline = sin(np.pi * t)**.46 * (.48 + .91 * t)
            rotation = twist * (.45 + .62 * t)
            cross = lateral * cos(rotation) + upwards * sin(rotation)
            normal = upwards * cos(rotation) - lateral * sin(rotation)
            center = start + along * (length * t) + upwards * (curl * t**1.83)
            for col in range(cols):
                u = 2 * col / (cols - 1) - 1
                width_at = width * outline * (1 + .075 * u * sin(np.pi * t))
                cupping = (.0034 + .12 * width_at) * u*u * outline
                # 叶片截面由中央肉质层向圆钝叶缘渐薄，叶脉与实体曲面连续。
                half = .00019 + .00113 * (1 - u*u)**.74 * sin(np.pi * t)**.65
                rib = .00055 * sin(np.pi * t)**.68 * max(0, 1 - 7 * abs(u))
                offset = cupping + side * half - rib * (.35 if side > 0 else 1.0)
                vertices.append(center + cross * (width_at * u) + normal * offset)
    for side, offset in ((1, 0), (-1, grids)):
        for row in range(rows - 1):
            for col in range(cols - 1):
                a = offset + row * cols + col
                quad = a, a + cols, a + cols + 1, a + 1
                faces.append(quad if side > 0 else tuple(reversed(quad)))
    boundary = [*range(cols), *(row * cols + cols - 1 for row in range(1, rows)),
                *(grids - offset for offset in range(2, cols + 1)),
                *(row * cols for row in range(rows - 2, 0, -1))]
    for a, b in zip(boundary, boundary[1:] + boundary[:1], strict=True):
        faces.append((a, b, b + grids, a + grids))
    leaf = mesh_object(name, vertices, faces, [top, underside])
    uv = leaf.data.uv_layers.new(name="叶面与叶背顺脉")
    top_faces = (rows - 1) * (cols - 1)
    for face in leaf.data.polygons:
        face.material_index = int(face.index >= top_faces)
        face.use_smooth = True
        for index in face.loop_indices:
            row, col = divmod(leaf.data.loops[index].vertex_index % grids, cols)
            uv.data[index].uv = (col / (cols - 1), row / (rows - 1))
    return leaf


def soil():
    dirt = room_material("豆瓣绿_湿泥炭和树皮细粒", (0.054, 0.037, 0.022), 0.87)
    fiber = room_material("豆瓣绿_盆土纤维和树皮", (0.080, 0.052, 0.031), 0.85)
    gravel = room_material("豆瓣绿_盆土珍珠岩小粒", (0.345, 0.31, 0.255), 0.89)
    rng = np.random.default_rng(92)
    rings = [[(r * cos(tau * i / 64), r * sin(tau * i / 64), 0.095 + rng.uniform(-0.002, 0.0015))
              for i in range(64)] for r in (0.006, 0.014, 0.024, 0.034, 0.044, 0.053, 0.061)]
    rings.reverse()
    top = ring_surface("豆瓣绿_不规则栽培基质", rings, [dirt, fiber], (False, True))
    for face in top.data.polygons:
        face.use_smooth = True
    vertices, faces = [], []
    for i in range(58):
        angle = rng.uniform(0, tau)
        radius = rng.uniform(0.010, 0.057)
        x, y = radius * cos(angle), radius * sin(angle)
        extent = rng.uniform(0.00065, 0.0019)
        n = len(vertices)
        vertices.extend(((x + extent, y, 0.096), (x, y + extent, 0.096), (x - extent, y, 0.095),
                         (x, y - extent, 0.096), (x + 0.3 * extent, y, 0.096 + extent), (x, y, 0.093)))
        for j in range(4):
            k = (j + 1) % 4
            faces.extend(((n + j, n + k, n + 4), (n + k, n + j, n + 5)))
    grit = mesh_object("豆瓣绿_盆土独立珍珠岩和碎皮", vertices, faces, [gravel, fiber])
    uv = grit.data.uv_layers.new(name="颗粒UV")
    for face in grit.data.polygons:
        face.material_index = int(face.index // 8 % 4 != 0)
        face.use_smooth = True
        for index, point in zip(face.loop_indices, ((0, 0), (1, 0), (0.5, 1))):
            uv.data[index].uv = point
    return [top, grit]


def plant():
    ceramic = packed_glaze(LIBRARY / PLANT, "豆瓣绿_细沙砖红陶釉")
    green = room_material("豆瓣绿_青褐茎", (.081, .099, .032), .56)
    petiole = room_material("豆瓣绿_暗暖叶柄", (.089, .077, .027), .58)
    with TemporaryDirectory(prefix="house-window-plant-pbr-") as workspace:
        mature, young, underside = leaf_materials(Path(workspace))
    pot = lathe("豆瓣绿_连续内外陶盆及卷沿", ceramic, [(0.045, 0.009), (0.054, 0.009), (0.059, 0.014),
                (0.061, 0.022), (0.062, 0.088), (0.063, 0.096), (0.066, 0.100), (0.067, 0.105),
                (0.065, 0.109), (0.060, 0.109), (0.058, 0.105), (0.059, 0.099), (0.056, 0.034),
                (0.054, 0.024), (0.046, 0.019), (0.038, 0.018)], 0.009, 0.018)
    tray = lathe("豆瓣绿_有接水凹槽的分体托碟", ceramic, [(0.046, 0), (0.060, 0), (0.065, 0.002), (0.068, 0.009),
                  (0.068, 0.014), (0.066, 0.017), (0.063, 0.015), (0.061, 0.009), (0.055, 0.009), (0.044, 0.009)], 0, 0.009)
    parts = [pot, tray, *soil()]
    layout = (
        (((-0.010, -0.009, 0.091), (-0.014, 0.007, 0.133), (-0.028, 0.016, 0.177), (-0.032, 0.023, 0.215), (-0.042, 0.027, 0.241)),
         ((1, 196, 0.15, 0.069, 0.035, -0.014, 0.12), (1, 119, 0.31, 0.049, 0.023, -0.004, -0.48),
          (2, 293, 0.13, 0.074, 0.033, -0.010, -0.24),
          (2, 97, 0.25, 0.072, 0.032, -0.006, 0.24), (3, 61, 0.74, 0.065, 0.029, -0.008, 0.36),
          (4, 133, 0.69, 0.060, 0.025, -0.007, -0.17))),
        (((0.014, 0.009, 0.092), (0.025, 0.019, 0.130), (0.041, 0.020, 0.163), (0.056, 0.015, 0.191), (0.052, 0.024, 0.217)),
         ((1, 58, 0.23, 0.062, 0.028, -0.012, 0.13), (1, 353, 0.01, 0.051, 0.024, -0.006, -0.18),
          (2, 310, 0.20, 0.073, 0.032, -0.016, -0.24), (3, 138, 0.25, 0.069, 0.031, -0.011, 0.29),
          (4, 39, 0.63, 0.056, 0.024, -0.010, 0.28))),
        (((0.004, -0.020, 0.093), (0.009, -0.028, 0.118), (0.018, -0.044, 0.145), (0.023, -0.054, 0.171), (0.030, -0.051, 0.191)),
         ((1, 199, 0.14, 0.057, 0.025, -0.008, -0.24), (1, 311, 0.23, 0.049, 0.022, -0.006, .45),
          (2, 266, 0.20, 0.070, 0.034, -0.018, 0.23),
          (2, 148, 0.26, 0.061, 0.027, -0.008, 0.22), (3, 352, 0.73, 0.059, 0.026, -0.008, -0.15),
          (4, 223, 0.55, 0.045, 0.019, -0.010, 0.14))),
    )
    for index, (branch, leaves) in enumerate(layout):
        points = [Vector(point) for point in branch]
        parts.append(stem("豆瓣绿_独立青褐主茎", points, (.0048, .0045, .0038)[index], green))
        for order, (node, degrees, slope, length, width, curl, twist) in enumerate(leaves):
            angle = radians(degrees)
            along = Vector((cos(angle), sin(angle), slope * 1.33)).normalized()
            # 单叶互生，同一截面附近的叶柄连接点沿茎轴错开。
            root = points[node].lerp(points[node - 1], .20 if order % 2 else .075)
            reach = .012 + .06 * length
            tip = root + along * reach + Vector((0, 0, .0045))
            neck = root.lerp(tip, .61) + Vector((0, 0, .0015))
            parts.append(stem("豆瓣绿_渐细短叶柄", [root, neck, tip + along * .0017], .00162, petiole, .61))
            parts.append(blade("豆瓣绿_匙形肉质叶", tip, along, width, length, curl, twist, mature, underside))
        for degrees, pitch, width, length, tilt, setback in (
                ((15, .46, .0098, .026, .29, .28), (218, .87, .0123, .029, -.34, .025)),
                ((280, .73, .014, .040, -.27, .025),),
                ((119, .51, .013, .034, .39, .32), (335, .73, .0084, .023, -.50, .025)))[index]:
            angle = radians(degrees)
            along = Vector((cos(angle), sin(angle), pitch * 1.6)).normalized()
            # 尚未展开的相邻叶占不同节位，基部沿着末段生长而非共用一个起点。
            bud = points[-1].lerp(points[-2], setback)
            parts.append(blade("豆瓣绿_正在展开的梢叶", bud, along,
                               width, length, -.0045, tilt, young, underside))
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=STAGES / "small-appliances/house.blend")
    parser.add_argument("--output", type=Path, default=STAGES / "window-plant/house.blend")
    parser.add_argument("--build-only", action="store_true")
    parser.add_argument("--plant-candidate", type=Path, help="在正式库以外输出豆瓣绿候选")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.plant_candidate:
        directory = args.plant_candidate.resolve()
        if directory.name != PLANT or directory.is_relative_to(LIBRARY):
            parser.error(f"请在正式资产库之外指定 {PLANT} 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(PLANT, plant(), (0, 0, 0)), directory)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error("输出工程需与输入工程分开")
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    table = scene.objects["A183"]
    top = table.instance_collection.objects["窗桌_整块圆边白橡台板"]
    support_z = max((table.matrix_world @ top.matrix_world @ Vector(p)).z for p in top.bound_box)
    place_new(PLANT, plant(), (table.location.x - 0.44, table.location.y + 0.077, support_z), radians(-16))
    for name, view in VIEWS.items():
        scene_camera(scene, name, *view)
    scene.camera = scene.objects["dining-window-plant"]
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    if args.build_only:
        return
    scene.render.filepath = str(RENDERS / "dining-window-plant.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
