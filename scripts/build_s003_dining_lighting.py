"""安装餐桌的搪瓷吊灯及餐区墙面的木框版画。"""

import argparse
from math import cos, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.geometry import interpolate_bezier

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from build_s001_whitebox import HEIGHT, WALLS
from build_s003_bedroom import STAGES
from build_s003_bookshelf_study import board, white_oak_material
from build_s003_cooking_station import satin_steel
from build_s003_cooktop import scene_camera
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, RENDERS, cylinder, mesh_object, own_collection, place_new, room_material
from build_s003_living import write_asset_package


PENDANT, PRINT = "A135", "A136"
SHELL_BOTTOM = -0.995
LENS_Z = SHELL_BOTTOM + 0.016
SHADE = "餐桌灯_连续旋压卷口搪瓷罩"
DIFFUSER = "餐桌灯_内嵌乳白扩散片"
CANOPY = "餐桌灯_贴顶搪瓷吊杯"
PRINT_SOURCE = ROOT / "references" / PRINT / "garden-woodcut.png"
VIEWS = {
    "dining-pendant-day": ((4.33, 5.35, 1.64), (6.54, 7.77, 1.36), 23),
    "dining-pendant-dusk": ((4.33, 5.35, 1.64), (6.54, 7.77, 1.36), 23),
    "dining-woodcut": ((4.35, 5.76, 1.49), (4.58, 4.09, 1.45), 49),
}


def pendant_parts():
    enamel = room_material("餐桌灯_陶红搪瓷釉", (.185, .062, .038), .34)
    glaze = enamel.node_tree.nodes["Principled BSDF"]
    glaze.inputs["Coat Weight"].default_value = .22
    glaze.inputs["Coat Roughness"].default_value = .28
    liner = room_material("餐桌灯_暖白内釉", (.77, .73, .66), .39)
    steel = satin_steel(PENDANT, keep_existing=True)
    opal = room_material("餐桌灯_哑面乳白扩散片", (.86, .84, .79), .46)
    shader = opal.node_tree.nodes["Principled BSDF"]
    shader.inputs["Emission Color"].default_value = (1, .86, .69, 1)
    shader.inputs["Emission Strength"].default_value = .65
    gasket = room_material("餐桌灯_扩散片耐热密封环", (.14, .104, .083), .57)
    cord = room_material("餐桌灯_深咖悬吊线", (.044, .029, .022), .65)
    angles = [tau * index / 160 for index in range(160)]

    def revolve(name, section, materials, *, closed=True):
        rings = [[(radius * cos(a), radius * sin(a), z) for a in angles] for radius, z in section]
        return ring_surface(name, rings, materials, caps=(not closed, not closed), closed_rows=closed)

    # 罩口先收边再回折，薄壁内面由外轮廓沿法向偏移，保住侧光下的连续反射。
    outer = [tuple(p) for p in interpolate_bezier(
        Vector((.023, .152)), Vector((.082, .152)),
        Vector((.079, .099)), Vector((.203, .008)), 56)]
    inner = []
    for index, (radius, z) in enumerate(outer):
        tang = (Vector(outer[min(index + 1, len(outer) - 1)])
                - Vector(outer[max(index - 1, 0)])).normalized()
        inner.append((radius + .00115 * tang.y, z - .00115 * tang.x))
    rolled = [(.2040, .0070), (.2045, .0057), (.2045, .0043),
              (.2040, .0028), (.2029, .0016), (.2013, .001),
              (.1996, .0013), (.1985, .0024), (.1983, .0038),
              (.1989, .0051), (.2000, .0056), (.2011, .0052),
              (.2021, .0056)]
    shell_profile = [*outer, *rolled, *reversed(inner)]
    shell = revolve(SHADE, [(radius, SHELL_BOTTOM + z) for radius, z in reversed(shell_profile)], [enamel, liner])
    for face in shell.data.polygons:
        row = face.index // len(angles)
        if row < len(inner) - 1 and min(shell_profile[-1 - row][0], shell_profile[-2 - row][0]) > .027:
            face.material_index = 1

    lens = revolve(DIFFUSER, [
        (.174, LENS_Z - .004), (.183, LENS_Z - .0038), (.188, LENS_Z - .0032),
        (.1902, LENS_Z - .0024), (.1906, LENS_Z - .0014),
        (.1906, LENS_Z - .0006), (.1892, LENS_Z + .0004), (.186, LENS_Z + .0008),
    ], [opal], closed=False)
    seal = revolve("餐桌灯_缩口压边与密封环", [
        (.1902, LENS_Z - .0024), (.1928, LENS_Z - .0024), (.1932, LENS_Z - .0019),
        (.1909, LENS_Z), (.1899, LENS_Z + .0003),
        (.1895, LENS_Z - .0003), (.1902, LENS_Z - .0013),
    ], [gasket])
    canopy = revolve(CANOPY, [
        (.007, -.024), (.064, -.024), (.068, -.0233), (.0705, -.0218), (.071, -.019),
        (.071, -.002), (.0703, 0), (.0690, 0), (.0694, -.019), (.0683, -.0217), (.007, -.0226),
    ], [enamel])
    start, end = SHELL_BOTTOM + .159, -.027
    return [
        shell, lens, seal, canopy,
        cylinder("餐桌灯_吊顶应力套", (0, 0, -.027), .0085, .013, steel, vertices=64),
        cylinder("餐桌灯_悬吊线", (0, 0, (end + start) / 2), .003, end - start, cord, vertices=24),
        revolve("餐桌灯_灯罩夹线帽", [
            (.018, SHELL_BOTTOM + .149), (.025, SHELL_BOTTOM + .149),
            (.025, SHELL_BOTTOM + .154), (.023, SHELL_BOTTOM + .157),
            (.009, SHELL_BOTTOM + .164), (.0036, SHELL_BOTTOM + .164),
            (.0029, SHELL_BOTTOM + .162), (.0029, SHELL_BOTTOM + .157),
            (.018, SHELL_BOTTOM + .152),
        ], [steel]),
    ]


def woodcut_parts():
    width, height, lip = 0.82, 0.68, 0.021
    art_width, art_height = 0.67, 0.5025
    wood, _ = white_oak_material("版画_白橡窄边", "WoodUV")
    matte = room_material("版画_无酸纸卡", (0.80, 0.734, 0.64), 0.87)
    back = room_material("版画_硬纸衬板", (0.19, 0.132, 0.085), 0.88)
    art = room_material("版画_暖色棉纸印痕", (0.82, 0.66, 0.47), 0.82)
    image_node = art.node_tree.nodes.new("ShaderNodeTexImage")
    image_node.image = bpy.data.images.load(str(PRINT_SOURCE), check_existing=True)
    image_node.image.pack()
    art.node_tree.links.new(image_node.outputs["Color"], art.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    parts = [
        board("版画_背板", (0, 0.009, 0), (width - lip, 0.012, height - lip), back, 2, 0),
        board("版画_背挂条", (0, 0.0045, 0.248), (0.24, 0.009, 0.035), wood, 0, 0),
    ]
    for side in (-1, 1):
        parts.extend((
            board("版画_衬纸侧边", (side * (width - 2 * lip + art_width) / 4, 0.020, 0),
                  ((width - 2 * lip - art_width) / 2, 0.002, art_height), matte, 2, 0),
            board("版画_衬纸上下边", (0, 0.020, side * (height - 2 * lip + art_height) / 4),
                  (width - 2 * lip, 0.002, (height - 2 * lip - art_height) / 2), matte, 0, 0),
        ))
    surface = mesh_object("版画_庭边晨色", [
        (-art_width / 2, 0.0205, -art_height / 2), (-art_width / 2, 0.0205, art_height / 2),
        (art_width / 2, 0.0205, art_height / 2), (art_width / 2, 0.0205, -art_height / 2),
    ], [(0, 1, 2, 3)], [art])
    uv = surface.data.uv_layers.new(name="纸面满幅")
    for index, point in enumerate(((0, 0), (0, 1), (1, 1), (1, 0))):
        uv.data[index].uv = point
    parts.append(surface)
    outer = [(-width / 2, -height / 2), (width / 2, -height / 2),
             (width / 2, height / 2), (-width / 2, height / 2)]
    inner = [(x - (lip if x > 0 else -lip), z - (lip if z > 0 else -lip)) for x, z in outer]
    for side in range(4):
        following = (side + 1) % 4
        outline = [outer[side], outer[following], inner[following], inner[side]]
        vertices = [(x, y, z) for y in (0.002, 0.032) for x, z in outline]
        strip = mesh_object("版画_四十五度拼角窄框", vertices, [
            (0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2),
            (2, 6, 7, 3), (3, 7, 4, 0),
        ], [wood])
        uv = strip.data.uv_layers.new(name="WoodUV")
        for loop in strip.data.loops:
            x, y, z = vertices[loop.vertex_index]
            transverse, length = (z, x) if side % 2 == 0 else (x, z)
            uv.data[loop.index].uv = ((transverse + y) * 4.1, length * 2 + 0.27 * side)
        bevel = strip.modifiers.new("天然木窄边倒角", "BEVEL")
        bevel.width = 0.0015
        bevel.segments = 3
        strip.modifiers.new("框面法线", "WEIGHTED_NORMAL")
        parts.append(strip)
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=STAGES / "garden-enclosure/house.blend")
    parser.add_argument("--output", type=Path, default=STAGES / "dining-lighting/house.blend")
    parser.add_argument("--renders", type=Path, default=RENDERS)
    parser.add_argument("--views", nargs="+", choices=VIEWS, default=list(VIEWS))
    parser.add_argument("--pendant-candidate", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.pendant_candidate:
        folder = args.pendant_candidate.resolve()
        if folder.name != PENDANT or folder.is_relative_to(LIBRARY):
            parser.error("请指定正式库之外的 A135 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        collection = own_collection(PENDANT, pendant_parts(), Vector((0, 0, 0)))
        write_asset_package(collection, folder)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error("输出工程需与输入工程分开")
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    if any(scene.objects.get(asset) for asset in (PENDANT, PRINT)):
        raise RuntimeError("输入工程已装配餐桌灯或版画")
    table = scene.objects["dining-table"]
    position = Vector((table.location.x, table.location.y, HEIGHT))
    place_new(PENDANT, pendant_parts(), position)
    _, _, wall_y, start, _, thick, openings = next(w for w in WALLS if w[0] == "utility_north")
    art_x = (start + openings[0][0]) / 2
    place_new(PRINT, woodcut_parts(), (art_x, wall_y + thick / 2, 1.46))

    source = bpy.data.lights.new("餐桌_单盏暖光", "AREA")
    source.shape = "DISK"
    source.size = 0.37
    source.energy = 27
    source.spread = 1.84
    source.color = (1, 0.70, 0.45)
    fixture = bpy.data.objects.new(source.name, source)
    scene.collection.objects.link(fixture)
    fixture.location = position + Vector((0, 0, LENS_Z - 0.008))
    fixture["fixture"] = PENDANT

    cameras = {name: scene_camera(scene, name, *view) for name, view in VIEWS.items()}
    scene.camera = cameras["dining-pendant-day"]
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)

    world_strength = scene.world.node_tree.nodes["Background"].inputs["Strength"]
    daylight = world_strength.default_value
    args.renders.mkdir(parents=True, exist_ok=True)
    for name in args.views:
        scene.camera = cameras[name]
        world_strength.default_value = daylight * 0.055 if name.endswith("-dusk") else daylight
        scene.render.filepath = str(args.renders.resolve() / f"{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
