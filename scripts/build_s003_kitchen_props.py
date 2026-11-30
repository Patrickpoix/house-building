"""布置北侧洗涤台及东侧双灶的日常炊具。"""

import argparse
from bisect import bisect_right
from math import cos, dist, pi, radians, sin, sqrt, tau
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from build_a019_study import rounded_box
from build_a103_bowl_study import ceramic_vessel
from build_s003_bedroom import STAGES
from build_s003_bookshelf_study import drill, white_oak_material
from build_s003_cooking_station import satin_steel
from build_s003_cooktop import GLASS_Z, ZONE_CENTER_Y, ZONE_CENTERS, scene_camera
from build_s003_living import LIBRARY, RENDERS, cylinder, own_collection, place_new, room_material, write_asset_package


POT, BOARD, SOAP = "A125", "A126", "A128"
POT_LID = "奶锅_可提起玻璃盖总成"
POT_VENT = (-.041, .026)
VIEWS = {
    "kitchen-in-use": ((7.03, 6.91, 1.60), (9.12, 8.82, 1.18), 25),
    "kitchen-pot-prep": ((8.44, 7.45, 1.56), (9.41, 8.09, 1.02), 51),
    "kitchen-washing-props": ((7.11, 8.47, 1.62), (8.03, 9.48, 1.01), 34),
}


def lathe(name, surface, contour, bottom, inside):
    return ceramic_vessel(surface, surface, contour, name=name, underside_z=bottom,
                          inner_floor_z=inside, foot_height=0, planar_inner_row=len(contour) - 2,
                          uv_size=(0.25, 0.15), uv_repeats=2)


def rod(name, first, last, radius, metal):
    start, end = Vector(first), Vector(last)
    direction = end - start
    obj = cylinder(name, (start + end) / 2, radius, direction.length, metal, vertices=24)
    obj.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    return obj


def saucepan():
    from build_s003_lived_in import ring_surface
    from build_s003_reusable_openings import parent_parts

    steel = satin_steel(POT, keep_existing=True)
    for node in steel.node_tree.nodes:
        if node.type == "NORMAL_MAP":
            node.inputs["Strength"].default_value = .16
    polished = room_material("奶锅_精抛卷边与铆钉", (.63, .61, .57), .20, 1)
    phenolic = room_material("奶锅_深褐耐热酚醛", (.066, .047, .030), .33)
    glass = room_material("奶锅_无色钢化玻璃", (.991, .996, .994), .024)
    shader = glass.node_tree.nodes["Principled BSDF"]
    shader.inputs["Transmission Weight"].default_value = 1
    shader.inputs["IOR"].default_value = 1.47
    seal = room_material("奶锅_盖钮隔热密封垫", (.069, .062, .049), .59)

    angles = [tau * i / 144 for i in range(144)]

    def revolve(name, profile, material, *, radial_center=(0, 0), solid=False):
        x, y = radial_center
        rings = [[(x + radius * cos(a), y + radius * sin(a), z) for a in angles] for radius, z in profile]
        return ring_surface(name, rings, [material], caps=(solid, solid), closed_rows=not solid)

    # 平底承接冲击焊复合底，薄壁经锅口外翻，再连续回到内底。
    contour = (
        (.063, .005), (.069, .005), (.073, .0056), (.0766, .0078), (.0793, .0114),
        (.0808, .017), (.0818, .029), (.0834, .053), (.0853, .081), (.0864, .094),
        (.0870, .0967), (.0886, .0984), (.0897, .0996), (.090, .1008), (.0895, .1021),
        (.0884, .1028), (.086, .1028), (.0848, .1024), (.0844, .1013), (.0844, .098),
        (.0838, .094), (.0828, .081), (.0810, .053), (.0794, .030), (.0781, .022),
        (.0762, .017), (.0734, .0136), (.0691, .0109), (.063, .0096), (.051, .0094),
    )
    body = revolve("奶锅_拉深钢锅与外翻倒液口", contour, steel, solid=True)
    lengths = [0.0]
    for first, second in zip(contour[:-1], contour[1:], strict=True):
        lengths.append(lengths[-1] + dist(first, second))
    mesh, columns = body.data, len(angles)
    uv = mesh.uv_layers.active
    for face in mesh.polygons:
        planar = abs(face.normal.z) > .92 and face.center.z < .015
        for index in face.loop_indices:
            vertex = mesh.loops[index].vertex_index
            if planar:
                x, y, _ = mesh.vertices[vertex].co
                uv.data[index].uv = (.5 + x / .205, .5 + y / .205)
            else:
                uv.data[index].uv = (uv.data[index].uv.x, lengths[vertex // columns] / .16)
    base = revolve("奶锅_冲击焊复合导磁平底", ((.065, 0), (.071, 0), (.0736, .00035),
                   (.0752, .0017), (.0759, .0034), (.0759, .0067), (.0735, .0075),
                   (.0705, .0062), (.064, .0062)), polished, solid=True)

    # 椭圆截面随握位变宽，上表面浅降，尾端回收截面。
    grip_profile = ((.104, .078, .0090, .0068), (.108, .079, .0105, .0073), (.119, .080, .0118, .0086),
                    (.145, .080, .0127, .0091), (.177, .080, .0135, .0097), (.203, .082, .0140, .0100),
                    (.214, .083, .0137, .0096), (.221, .083, .0110, .0073), (.2243, .083, .005, .0035),
                    (.225, .083, .0012, .0010))
    grip_rings = [[(x, width * cos(a), z + height * sin(a)) for a in angles[::3]]
                  for x, z, width, height in grip_profile]
    grip = ring_surface("奶锅_成型酚醛隔热握柄", grip_rings, [phenolic], caps=(True, True))
    socket_profile = ((.087, .071, .0175, .0128), (.093, .073, .015, .0113),
                      (.101, .076, .0108, .0086), (.108, .078, .009, .0064))
    socket_rings = [[(x, width * cos(a), z + height * sin(a)) for a in angles[::3]]
                    for x, z, width, height in socket_profile]
    # 鞍座顺着外锅壁合模。内壁仅露出铆钉头，金属鞍座留在锅外。
    contact_ring = []
    for a in angles[::3]:
        y, z = .017 * cos(a), .071 + .0124 * sin(a)
        low, high = next((first, second) for first, second in zip(contour[:-1], contour[1:], strict=True)
                         if first[1] <= z <= second[1])
        radius = low[0] + (z - low[1]) / (high[1] - low[1]) * (high[0] - low[0])
        contact_ring.append((sqrt(radius * radius - y * y) - .0006, y, z))
    socket_rings.insert(0, contact_ring)
    socket = ring_surface("奶锅_双铆承重鞍座", socket_rings, [polished], caps=(True, True))
    rivets = []
    for y in (-.0105, .0105):
        stud = revolve("奶锅_双面封头实心铆钉", ((.002, -.0028), (.0037, -.0025), (.0046, -.0015),
                       (.0046, -.0003), (.0029, .0000), (.0029, .0067), (.0035, .0072),
                       (.0032, .0081)), polished, solid=True)
        stud.rotation_euler.y = pi / 2
        stud.location = (.0810, y, .071)
        rivets.append(stud)

    # 倒扣定位边在锅口内侧，水平钢圈承托带留在锅口顶面。
    band = revolve("奶锅_扣合式卷压盖圈", ((.0799, .0975), (.0818, .0975), (.0820, .0984),
                   (.0820, .1011), (.0859, .1028), (.0883, .1028), (.0894, .1035), (.0894, .1054),
                   (.0880, .1072), (.0854, .1088), (.0823, .1093), (.0802, .1088),
                   (.0800, .1072), (.0824, .1068), (.0846, .1066), (.0810, .1044)), polished)
    dome = revolve("奶锅_3.4毫米弧面钢化玻璃", ((.0035, .1170), (.014, .1169), (.029, .1159),
                   (.043, .1144), (.056, .1124), (.068, .1100), (.079, .1068), (.0832, .1054),
                   (.0841, .1062), (.0837, .1078), (.0798, .1101), (.068, .1134), (.056, .1158),
                   (.043, .1178), (.029, .1193), (.014, .1203), (.0035, .1204)), glass)
    drill(dome, [((*POT_VENT, .115), .0026, .018)], (0, 0, 0), glass, sides=40)
    vent = revolve("奶锅_贯通式蒸汽孔包边", ((.00135, .1118), (.00270, .1118), (.00330, .1123),
                   (.00318, .1131), (.00254, .1134), (.00254, .1169), (.00315, .1174),
                   (.00320, .1179), (.00269, .1183), (.00135, .1183)), polished, radial_center=POT_VENT)
    washer = revolve("奶锅_盖钮隔热垫", ((.0036, .1204), (.0133, .1204), (.0140, .1210),
                     (.0135, .1225), (.0036, .1225)), seal)
    knob = revolve("奶锅_防滑腰形盖钮", ((.010, .1225), (.0125, .1231), (.0130, .1254),
                   (.0121, .1290), (.0125, .1330), (.0163, .1394), (.0180, .1432),
                   (.0178, .1460), (.0162, .1475), (.014, .148)), phenolic, solid=True)
    screw = revolve("奶锅_盖钮贯穿固定件", ((.0042, .114), (.0057, .1145), (.0059, .1155),
                    (.0057, .117), (.00315, .117), (.00315, .1302), (.0027, .131)), polished, solid=True)
    lid = [band, dome, vent, washer, knob, screw]
    axis = bpy.data.objects.new(POT_LID, None)
    axis.location.z = .1028
    axis.empty_display_size = .02
    bpy.context.scene.collection.objects.link(axis)
    return [body, base, socket, grip, *rivets, parent_parts(axis, lid), *lid]


def cutting_board():
    from build_s003_dining import rounded_rectangle
    from build_s003_lived_in import ring_surface
    from build_s003_reusable_openings import cut_mortise

    oak, _ = white_oak_material("砧板_食品级油饰白橡实木", "WoodUV")
    accent = oak.copy()
    accent.name = "砧板_整厚深色白橡拼条"
    shader = accent.node_tree.nodes["Principled BSDF"]
    tint = bpy.data.images.load(str(LIBRARY / BOARD / "textures/dark-oak_BaseColor.png"), check_existing=True)
    shader.inputs["Base Color"].links[0].from_node.image = tint
    tint.pack()
    end_grain = room_material("砧板_油饰横截年轮", (.32, .24, .17), .43)
    nodes = end_grain.node_tree
    rings_map = nodes.nodes.new("ShaderNodeTexImage")
    rings_map.image = bpy.data.images.load(str(LIBRARY / BOARD / "textures/end-grain_BaseColor.png"), check_existing=True)
    rings_map.image.pack()
    nodes.links.new(rings_map.outputs["Color"], nodes.nodes["Principled BSDF"].inputs["Base Color"])

    width, depth, height, corner = .322, .218, .026, .010
    profile = ((.0032, 0), (.0015, .0004), (.00045, .0014), (0, .0031),
               (0, height - .0031), (.00045, height - .0014), (.0015, height - .0004), (.0032, height))
    rings = [list(rounded_rectangle(width - 2 * inset, depth - 2 * inset, z, corner - inset, 12))
             for inset, z in profile]
    slab = ring_surface("砧板_七条长纹实木连续胶合", rings, [oak, accent, end_grain], caps=(True, True))
    for side in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=1,
                                             location=(side * .170, 0, -.002))
        cutter = bpy.context.object
        cutter.scale = (.032, .053, .015)
        cutter.data.materials.append(oak)
        cut_mortise(slab, cutter)

    # 同一实木条的木纹在上、下工作面连续，深色拼条贯穿板厚。
    junctions = (-.073, -.034, .006, .041, .070, .080)
    edges = (-depth / 2, *junctions, depth / 2)
    grain_offsets = (.23, .55, .11, .64, .38, .69, .16)
    mesh = slab.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    for y in junctions:
        bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], dist=.000001,
                              plane_co=(0, y, 0), plane_no=(0, 1, 0))
    bm.normal_update()
    # 把刀口与凹腔的法线分开，避免布尔边缘在亮光下形成齿纹。
    for edge in bm.edges:
        if edge.is_manifold and edge.calc_face_angle() > radians(32):
            edge.smooth = False
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    uv = mesh.uv_layers.active
    uv.name = "WoodUV"
    for face in mesh.polygons:
        stave = bisect_right(junctions, face.center.y)
        face.use_smooth = abs(face.normal.z) < .9995
        end = abs(face.normal.x) > .65 or (abs(face.center.x) > .137 and abs(face.center.y) < .054
                                           and .001 < face.center.z < .0135)
        face.material_index = 2 if end else int(stave == 5)
        for index in face.loop_indices:
            x, y, z = mesh.vertices[mesh.loops[index].vertex_index].co
            if end:
                fraction = (y - edges[stave]) / (edges[stave + 1] - edges[stave])
                u = .10 + .19 * ((stave + 2 * int(x < 0)) % 4) + .13 * fraction
                v = (.10 if stave == 5 else .60) + .29 * z / height
            else:
                u, v = (y + z) / .45 + grain_offsets[stave], .50 + x / .53
            uv.data[index].uv = (u, v)
    return [slab]


def soap_dispenser():
    steel = satin_steel(SOAP)
    glaze = room_material("洗涤剂瓶_灰绿釉", (0.20, 0.26, 0.18), 0.33)
    polymer = room_material("洗涤剂瓶_压泵密封芯", (0.055, 0.064, 0.051), 0.5)
    contour = (
        (0.026, 0.002), (0.030, 0.000), (0.035, 0.000), (0.038, 0.003),
        (0.039, 0.009), (0.039, 0.104), (0.037, 0.115), (0.028, 0.125),
        (0.018, 0.131), (0.016, 0.139), (0.013, 0.139), (0.012, 0.131),
        (0.014, 0.119), (0.031, 0.106), (0.034, 0.020), (0.027, 0.010),
    )
    return [
        lathe("洗涤剂瓶_连续陶瓷瓶体", glaze, contour, 0.002, 0.010),
        cylinder("洗涤剂瓶_旋口金属盖", (0, 0, 0.138), 0.018, 0.016, steel),
        cylinder("洗涤剂瓶_按压柱", (0, 0, 0.153), 0.0055, 0.020, steel),
        rounded_box("洗涤剂瓶_手按泵嘴", (0.013, 0, 0.165), (0.052, 0.019, 0.010), 0.004, steel),
        cylinder("洗涤剂瓶_出液孔芯", (0.034, 0, 0.159), 0.0032, 0.003, polymer),
    ]


def main():
    from build_s003_kitchen_drain_rack import RACK, draining_rack

    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=STAGES / "washing-station/house.blend")
    parser.add_argument("--output", type=Path, default=STAGES / "kitchen-in-use/house.blend")
    parser.add_argument("--renders", type=Path, default=RENDERS)
    candidates = parser.add_mutually_exclusive_group()
    candidates.add_argument("--pot-candidate", type=Path, help="在正式库之外输出奶锅候选")
    candidates.add_argument("--board-candidate", type=Path, help="在正式库之外输出砧板候选")
    candidates.add_argument("--rack-candidate", type=Path, help="在正式库之外输出沥水架候选")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    for candidate, asset, build in (
        (args.pot_candidate, POT, saucepan),
        (args.board_candidate, BOARD, cutting_board),
        (args.rack_candidate, RACK, draining_rack),
    ):
        if candidate is None:
            continue
        target = candidate.resolve()
        if target.name != asset or target.is_relative_to(LIBRARY):
            parser.error(f"请在正式资产库之外指定 {asset} 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(asset, build(), (0, 0, 0)), target)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error("输出工程需与输入工程分开")
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    cooktop = scene.objects["A105"]
    pot_center = cooktop.matrix_world @ Vector((ZONE_CENTERS[0], ZONE_CENTER_Y, GLASS_Z))
    place_new(POT, saucepan(), pot_center, radians(-38))
    north_top = scene.objects["A123"].location.z
    place_new(BOARD, cutting_board(), Vector((9.40, 8.65, north_top)), radians(9))
    place_new(RACK, draining_rack(), Vector((8.54, 9.52, north_top)), radians(-2))
    place_new(SOAP, soap_dispenser(), Vector((7.48, 9.69, north_top)), radians(-58))
    tray = scene.objects["dining-serving-tray"]
    tray.location.x = 8.89
    tray.location.y = 9.49
    tray.rotation_euler.z = pi / 2
    for name, view in VIEWS.items():
        scene_camera(scene, name, *view)
    scene.camera = scene.objects["kitchen-in-use"]
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    args.renders.mkdir(parents=True, exist_ok=True)
    for name in VIEWS:
        scene.camera = scene.objects[name]
        scene.render.filepath = str(args.renders.resolve() / f"{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
