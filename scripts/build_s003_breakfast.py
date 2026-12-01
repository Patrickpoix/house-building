"""按餐桌和餐垫的实际支撑面装配早餐器皿。"""

import argparse
from math import copysign, cos, radians, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from build_a103_bowl_study import ceramic_vessel, material as ceramic_material
from build_s003_bedroom import STAGES
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_soap import turned
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, RENDERS, own_collection, place_new, room_material, write_asset_package
from build_s003_table_setting import place_repeated
import texture_a019_study as maps

PITCHER, PLATE, GLASS, SPOON = "A104", "A146", "A147", "A148"
PLATE_RADIUS, PLATE_HEIGHT = .1045, .0282
PLATE_FOOT_INNER, PLATE_FOOT_OUTER = .0566, .0614
GLASS_RADIUS, GLASS_HEIGHT = .0383, .097
GLASS_FOOT_RADIUS = .027
GLASS_FLUTES, GLASS_REFRACTION = 24, 1.51
VIEWS = {
    "dining-breakfast": ((4.75, 5.91, 1.55), (6.20, 7.58, 0.91), 32),
    "dining-ceramics": ((5.71, 6.59, 1.22), (6.02, 7.36, 0.84), 58),
}


def glaze(asset, title, color, roughness):
    maps.OUTPUT = LIBRARY / asset
    mat = ceramic_material(title, color, roughness, int(asset[1:]))
    for node in mat.node_tree.nodes:
        if node.type == "TEX_IMAGE":
            node.image.filepath = str(maps.OUTPUT / "textures" / bpy.path.basename(node.image.filepath))
            node.image.pack()
    return mat


def pitcher():
    cream = glaze(PITCHER, "手捏水壶_暖白细斑釉", (0.75, 0.675, 0.52), 0.31)
    clay = room_material("手捏水壶_无釉细陶足", (0.46, 0.35, 0.25), 0.71)
    profile = [(0.033, 0.003), (0.040, 0), (0.046, 0), (0.049, 0.004), (0.052, 0.011),
               (0.060, 0.028), (0.066, 0.054), (0.067, 0.078), (0.064, 0.103),
               (0.055, 0.127), (0.045, 0.147), (0.044, 0.159), (0.046, 0.171),
               (0.045, 0.175), (0.042, 0.176), (0.040, 0.173), (0.040, 0.160),
               (0.040, 0.148), (0.050, 0.126), (0.059, 0.103), (0.062, 0.078),
               (0.061, 0.057), (0.055, 0.034), (0.045, 0.017), (0.035, 0.013), (0.019, 0.013)]
    shell = ceramic_vessel(cream, clay, profile, name="水壶_捏嘴陶胎和连续壶腔", underside_z=0.003,
                           inner_floor_z=0.013, foot_height=0.007, planar_inner_row=24,
                           uv_size=(0.22, 0.14), uv_repeats=2)
    for vertex in shell.data.vertices:
        x, y, z = vertex.co
        length = (x * x + y * y) ** 0.5
        if length == 0:
            continue
        lobe = (max(0, -x / length) ** 18) * max(0, (z - 0.132) / 0.044) ** 1.6
        vertex.co.x -= 0.026 * lobe
        vertex.co.y *= 1 - 0.33 * lobe
        vertex.co.z += 0.005 * lobe
    # 使用一条连续握把，两个端点都进入壶壁。
    nodes = [(0.053, 0, 0.129), (0.066, 0, 0.138), (0.083, 0, 0.139), (0.103, 0, 0.128),
             (0.114, 0, 0.111), (0.116, 0, 0.092), (0.111, 0, 0.073),
             (0.098, 0, 0.059), (0.081, 0, 0.053), (0.061, 0, 0.050)]
    handle = tube("水壶_贯通D形陶握把", nodes, 0.0085, cream, sides=20)
    bevel = handle.modifiers.new("手压陶柄转角细化", "SUBSURF")
    bevel.levels = 2
    return [shell, handle]


def plate():
    surface = room_material("早餐盘_麦青半亮烧成釉", (.414, .492, .421), .258)
    shader = surface.node_tree.nodes["Principled BSDF"]
    shader.inputs["IOR"].default_value = 1.49
    shader.inputs["Coat Weight"].default_value = .19
    shader.inputs["Coat Roughness"].default_value = .206
    clay = room_material("早餐盘_无釉精磨承托足", (.53, .438, .341), .61)
    # 浅盘背仍有釉。仅承托环及贴着窑具的两侧低倒角露出胎土。
    profile = (
        (.024, .00465), (.040, .00465), (.050, .00465), (.053, .00453),
        (.0546, .00415), (.05552, .00335), (.05565, .00225), (.05585, .00106),
        (.05614, .00040), (PLATE_FOOT_INNER, 0), (PLATE_FOOT_OUTER, 0),
        (.0620, .00026), (.06243, .0010), (.06266, .00239), (.06315, .00408),
        (.064, .0050), (.066, .00548), (.069, .00588), (.073, .00650),
        (.077, .00758), (.081, .00908), (.085, .01096), (.089, .01318),
        (.093, .01579), (.0966, .01849), (.09964, .02110), (.10221, .02336),
        (.10350, .02466), (.10418, .02568), (PLATE_RADIUS, .02642),
        (.10439, .02716), (.10408, .02768), (.10358, .02804), (.10292, PLATE_HEIGHT),
        (.10220, .02805), (.10157, .02770), (.10065, .02685), (.09860, .02495),
        (.09512, .02199), (.09138, .01923), (.08722, .01662), (.08304, .01449),
        (.07885, .01288), (.07475, .01174), (.07075, .01102), (.06630, .01059),
        (.0600, .01040), (.0530, .01038), (.0400, .01038), (.0240, .01038),
    )
    part = turned("早餐盘_连续釉面压制瓷胎", profile, [surface, clay], solid=True, sides=192)
    for face in part.data.polygons:
        if face.center.z < .00109:
            face.material_index = 1
    return [part]


def fluted_glass():
    from io_scene_gltf2.blender.com.material_helpers import create_settings_group, get_gltf_node_name

    glass = room_material("压纹水杯_轻烟灰吸收玻璃", (1, 1, 1), .057)
    nodes = glass.node_tree.nodes
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Transmission Weight"].default_value = 1
    bsdf.inputs["IOR"].default_value = GLASS_REFRACTION
    absorption = nodes.new("ShaderNodeVolumeAbsorption")
    absorption.inputs["Color"].default_value = (.42, .48, .51, 1)
    absorption.inputs["Density"].default_value = 36
    absorption.location = (0, -425)
    output = next(node for node in nodes if node.type == "OUTPUT_MATERIAL")
    glass.node_tree.links.new(absorption.outputs["Volume"], output.inputs["Volume"])
    export = nodes.new("ShaderNodeGroup")
    export.node_tree = create_settings_group(get_gltf_node_name())
    export.inputs["Thickness"].default_value = .004
    export.location = (0, -650)

    # 起伏只施加在模压外表面，两端渐退至平足和火抛光圆口。
    profile = (
        (.014, .00145, 0), (.0218, .00145, 0), (.0237, .00125, 0),
        (.0246, .00044, 0), (.0255, 0, 0), (.0287, 0, 0), (.0295, .00021, 0),
        (.03065, .00090, 0), (.03155, .00215, .00013), (.03228, .00385, .00042),
        (.0328, .0060, .00076), (.03329, .0087, .00102), (.03372, .0132, .00119),
        (.03417, .0195, .00127), (.03472, .0300, .00131), (.03543, .0460, .00134),
        (.03633, .0630, .00134), (.03722, .0770, .00125), (.03764, .0845, .00103),
        (.03792, .0880, .00064), (.03808, .0900, .00029), (.03816, .0917, .00008),
        (.03822, .09310, 0), (GLASS_RADIUS, .09445, 0), (.03818, .09555, 0),
        (.03780, .09630, 0), (.03710, .09683, 0), (.03635, GLASS_HEIGHT, 0),
        (.03559, .09685, 0), (.03496, .09636, 0), (.03460, .09570, 0), (.03451, .09450, 0),
        (.03445, .0915, 0), (.03421, .085, 0), (.03382, .078, 0), (.03300, .063, 0),
        (.0321, .046, 0), (.03128, .029, 0), (.03048, .01662, 0), (.02993, .01321, 0),
        (.02893, .01103, 0), (.02740, .00953, 0), (.02527, .00877, 0),
        (.0225, .00850, 0), (.014, .00850, 0),
    )
    angles = [tau * i / (16 * GLASS_FLUTES) for i in range(16 * GLASS_FLUTES)]
    directions = [(cos(angle), sin(angle), ((1 + cos(GLASS_FLUTES * angle)) / 2) ** 1.65) for angle in angles]
    rows = [[((radius - depth * (1 - rib)) * x, (radius - depth * (1 - rib)) * y, z)
             for x, y, rib in directions] for radius, z, depth in profile]
    return [ring_surface("玻璃杯_渐收竖纹与光口杯体", rows, [glass], caps=(True, True))]


def teaspoon():
    metal = room_material("茶匙_食品接触亮抛不锈钢", (.63, .625, .613), .205, 1)
    # 每道横截面同时经过握柄或匙腔的正背面，匙颈沿用同一片钢坯。
    sections = (
        (-.06935, .00176, .00014, .00009, 0), (-.06903, .00176, .00215, .00068, 0),
        (-.0684, .00173, .00410, .00102, .00011), (-.0674, .00164, .00573, .00122, .00012),
        (-.0657, .00156, .00702, .00136, .00013), (-.063, .00151, .00753, .00145, .00015),
        (-.057, .00149, .00763, .00149, .00017), (-.050, .00149, .00749, .00149, .00019),
        (-.041, .00174, .00711, .00146, .00019), (-.032, .00218, .00654, .00140, .00018),
        (-.022, .00303, .00581, .00133, .00016), (-.013, .00431, .00508, .00120, .00013),
        (-.005, .00574, .00458, .00108, .00012), (.001, .00680, .00441, .00096, .00016),
        (.007, .00759, .00452, .00086, .00021), (.012, .00780, .00508, .00075, .00036),
        (.0155, .00752, .00596, .00068, .00063), (.018, .00699, .00716, .00063, .00124),
        (.0205, .00620, .00880, .00058, .00212), (.023, .00521, .01081, .00055, .00332),
        (.026, .00400, .01301, .00053, .00468), (.029, .00293, .01487, .00052, .00596),
        (.033, .00180, .01677, .00052, .00720), (.037, .00098, .01802, .00053, .00810),
        (.041, .00057, .01849, .00055, .00873), (.0434, .00055, .01856, .00055, .00899),
        (.0445, .00055, .01856, .00055, .00906), (.0456, .00056, .01853, .00055, .00910),
        (.048, .00083, .01821, .00053, .00914), (.052, .00146, .01742, .00052, .00873),
        (.056, .00253, .01606, .00051, .00777), (.0595, .00380, .01445, .00050, .00657),
        (.0625, .00520, .01247, .00049, .00516), (.065, .00670, .01014, .00047, .00365),
        (.067, .00803, .00756, .00045, .00248), (.0683, .00900, .00520, .00042, .00160),
        (.069, .00955, .00305, .00037, .00105), (.06935, .00993, .00115, .00024, .00056),
        (.06945, .01016, .00016, .00010, 0),
    )
    # 横截面按 +Y 排列，反向绕行让整个钢坯的外法线一致。
    angles = [-tau * index / 96 for index in range(96)]
    across = [(cos(a), copysign(abs(sin(a)) ** .72, sin(a))) for a in angles]
    rows = [[(w * x, y, z + rise * abs(x)**2.2 + gauge * side) for x, side in across]
            for y, z, w, gauge, rise in sections]
    spoon = ring_surface("茶匙_连体冲压抛光钢坯", rows, [metal], caps=(True, True))
    polish = spoon.modifiers.new("圆顺匙尖和柄尾", "SUBSURF")
    polish.levels = polish.render_levels = 1
    return [spoon]


def table_mats(scene):
    mats = [obj for obj in scene.objects if obj.instance_collection and obj.instance_collection.name == "A107"]
    source = mats[0].instance_collection.objects[0]
    textile_top = max(face.center.z for face in source.data.polygons if face.normal.z > 0.99 and len(face.vertices) > 4)
    return sorted(mats, key=lambda obj: (obj.location.y, obj.location.x)), textile_top


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=STAGES / "kitchen-everyday/house.blend")
    parser.add_argument("--output", type=Path, default=STAGES / "breakfast/house.blend")
    parser.add_argument("--renders", type=Path, default=RENDERS)
    parser.add_argument("--views", nargs="+", choices=VIEWS, default=list(VIEWS))
    candidates = parser.add_mutually_exclusive_group()
    candidates.add_argument("--plate-candidate", type=Path, help="在正式库以外输出早餐盘候选")
    candidates.add_argument("--glass-candidate", type=Path, help="在正式库以外输出压纹玻璃杯候选")
    candidates.add_argument("--spoon-candidate", type=Path, help="在正式库以外输出不锈钢茶匙候选")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    options = ((PLATE, plate, args.plate_candidate), (GLASS, fluted_glass, args.glass_candidate),
               (SPOON, teaspoon, args.spoon_candidate))
    candidate = next((option for option in options if option[2] is not None), None)
    if candidate:
        asset, make, folder = candidate
        directory = folder.resolve()
        if directory.name != asset or directory.is_relative_to(LIBRARY):
            parser.error(f"请在正式资产库之外指定 {asset} 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(asset, make(), (0, 0, 0)), directory)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error("输出工程需与输入工程分开")
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    mat_objects, height = table_mats(scene)
    table = scene.objects["dining-table"]
    center = Vector((table.location.x, table.location.y, mat_objects[0].location.z))
    place_new(PITCHER, pitcher(), center + Vector((-0.179, 0.018, 0)), radians(-12))
    plates, teaspoons = [], []
    for mat in mat_objects:
        sign = 1 if mat.location.y > center.y else -1
        plates.append((mat.location + Vector((-0.044, sign * 0.021, height)), mat.rotation_euler.z))
        teaspoons.append((mat.location + Vector((-0.169, sign * 0.013, height)), radians(sign * 6)))
    place_repeated(PLATE, plate(), plates)
    place_repeated(SPOON, teaspoon(), teaspoons)
    place_new(GLASS, fluted_glass(), mat_objects[2].location + Vector((0.106, -0.062, height)))
    for name, view in VIEWS.items():
        scene_camera(scene, name, *view)
    scene.camera = scene.objects["dining-breakfast"]
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    args.renders.mkdir(parents=True, exist_ok=True)
    for name in args.views:
        scene.camera = scene.objects[name]
        scene.render.filepath = str(args.renders.resolve() / f"{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
