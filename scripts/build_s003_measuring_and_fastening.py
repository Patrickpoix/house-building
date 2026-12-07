"""制作带实容刻度的量杯、订书机和带滤筋的手动榨汁器。"""

import argparse
from math import atan2, cos, exp, pi, sin, tau
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bedroom import STAGES
from build_s003_cooking_station import satin_steel
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_home_essentials import top_of
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import rod
from build_s003_kitchen_storage import print_mark
from build_s003_laundry_and_desk import bore
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, cylinder, own_collection, place_new, room_material, write_asset_package
from build_s003_reusable_openings import parent_parts


JUG, STAPLER, JUICER = 'A269', 'A270', 'A271'
JUG_BODY = '量杯_短注嘴杯胎与连续玻璃握把'
JUG_FOOT_RADIUS = .049
STAPLER_CAP = '订书机_弧面薄壁压柄'
STAPLER_PIVOT = '订书机_压柄轴心'
STAPLER_FEET = '订书机_横置止滑脚'
ANGLES = [tau * i / 144 for i in range(144)]
JUICER_BOWL = '柑橘榨汁器_暖白瓷接汁碗与导流嘴'
JUICER_FILTER = '柑橘榨汁器_六瓣青瓷可提滤件'
JUICER_LIFT = '柑橘榨汁器_滤件提取轴'
JUICER_FOOT = .045
JUICER_SEAT = .050
FILTER_ANGLES = [tau * i / 120 for i in range(120)]
DRAIN_STARTS = range(4, len(FILTER_ANGLES), 12)
DRAIN_WIDTH = 3


def fuse_jug_handle(vessel, upper, lower):
    # 以杯壁上的两处开口接放样握把，倒圆后玻璃内外都只有一层边界。
    mesh = bmesh.new()
    mesh.from_mesh(vessel.data)
    mesh.verts.ensure_lookup_table()
    mesh.faces.ensure_lookup_table()
    uv = mesh.loops.layers.uv.active
    count = len(ANGLES)
    half, rise = 4, 3
    outline = [*((x, rise) for x in range(-half, half + 1)),
               *((half, z) for z in range(rise - 1, -rise, -1)),
               *((x, -rise) for x in range(half, -half - 1, -1)),
               *((-half, z) for z in range(-rise + 1, rise))]
    inlet = [mesh.verts[(upper + row) * count + col % count] for col, row in outline]
    outlet = [mesh.verts[(lower - row) * count + col % count] for col, row in outline]
    cut_faces = [mesh.faces[row * count + col % count] for center in (upper, lower)
                 for row in range(center - rise, center + rise) for col in range(-half, half)]
    start = mesh.verts[upper * count].co.copy()
    end = mesh.verts[lower * count].co.copy()
    bmesh.ops.delete(mesh, geom=cut_faces, context='FACES')

    centers = [(start.x, start.z), (.062, .0856), (.069, .0846), (.078, .0825), (.087, .078),
               (.094, .0705), (.0965, .060), (.094, .050), (.087, .042),
               (.078, .0375), (.069, .0354), (.063, .0352), (end.x, end.z)]
    sections = [(.0071, .0067), (.0060, .0055), (.0056, .0049), (.0057, .0047),
                (.0061, .0049), (.0063, .0050), (.0060, .0049), (.0056, .0047),
                (.0054, .0047), (.0057, .0052), (.0068, .0064)]
    rings = [inlet]
    for i, ((x, z), (width, depth)) in enumerate(zip(centers[1:-1], sections), 1):
        tangent = (Vector(centers[i + 1]) - Vector(centers[i - 1])).normalized()
        ring = []
        for col, row in outline:
            angle = atan2(row / rise, col / half)
            offset = depth * sin(angle)
            ring.append(mesh.verts.new((x - tangent.y * offset, width * cos(angle),
                                        z + tangent.x * offset)))
        rings.append(ring)
    rings.append(outlet)
    columns = len(outline)
    for i, (start_ring, end_ring) in enumerate(zip(rings, rings[1:])):
        for j in range(columns):
            next_col = (j + 1) % columns
            face = mesh.faces.new((start_ring[j], start_ring[next_col], end_ring[next_col], end_ring[j]))
            face.smooth = True
            for loop, (u, v) in zip(face.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))):
                loop[uv].uv = (u / columns, v / (len(rings) - 1))
    bmesh.ops.recalc_face_normals(mesh, faces=list(mesh.faces))
    if any(not edge.is_manifold for edge in mesh.edges):
        raise ValueError('握把放样与杯壁未形成封闭玻璃外壳')
    mesh.to_mesh(vessel.data)
    mesh.free()
    subdivision = vessel.modifiers.new('玻璃杯胎与握把连续圆边', 'SUBSURF')
    subdivision.levels = subdivision.render_levels = 2


def measuring_jug():
    glass = room_material('量杯_澄清硼硅玻璃', (0.995, 0.997, 0.996), 0.032)
    bsdf = glass.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Transmission Weight'].default_value = 1.0
    bsdf.inputs['IOR'].default_value = 1.473
    ink = room_material('量杯_灰橄榄烧结釉标', (0.085, 0.115, 0.096), 0.43)
    outside = [(.026, .0017), (.043, .0017), (.0458, .0002), (.047, 0), (JUG_FOOT_RADIUS, 0),
               (.0512, 0), (.0532, .0009), (.0552, .0029), (.0564, .0068),
               (.0571, .012), (.0575, .022), (.0574, .028), (.0573, .031), (.0572, .0335),
               (.0571, .036), (.0570, .0387), (.0569, .0415), (.0567, .044),
               (.0561, .058), (.0552, .071), (.0548, .078), (.0547, .081), (.0546, .0835),
               (.0545, .086), (.0545, .0887), (.0545, .0915), (.0546, .094),
               (.0554, .100), (.0563, .103), (.0565, .1045), (.0559, .1053), (.0549, .1053)]
    inside = [(.025, .0059), (.045, .0059), (.050, .0066), (.0526, .0084),
              (.0538, .0120), (.0545, .022), (.0544, .035), (.0533, .057),
              (.0521, .077), (.0515, .092), (.0525, .100), (.0537, .1036), (.0541, .1048)]
    outline = [*outside, *reversed(inside)]
    rings = []
    for radius, z in outline:
        rim = max(0, (z - .078) / (.1053 - .078))**2
        rings.append([
            ((radius + lip) * cos(angle), (radius + lip) * sin(angle), z + lip * .13)
            for angle in ANGLES
            for lip in [.0108 * rim * exp(-(atan2(sin(angle - pi), cos(angle - pi)) / .255)**2)]
        ])
    vessel = ring_surface(JUG_BODY, rings, [glass], caps=(True, True))
    wall_heights = [z for _, z in outside]
    fuse_jug_handle(vessel, wall_heights.index(.086), wall_heights.index(.036))

    # 按细分后的实际内腔定位刻度，釉标也投到同一版实际外壁。
    graph = bpy.context.evaluated_depsgraph_get()
    surface = BVHTree.FromObject(vessel, graph)
    bottom = surface.ray_cast((0, 0, .030), (0, 0, -1))[0].z
    sample_z = np.linspace(bottom + .00001, .077, 1201)
    cross_section = pi * np.array([surface.ray_cast((0, 0, z), (0, -1, 0))[0].xy.length
                                  for z in sample_z])**2
    volume_ml = np.r_[0, np.cumsum((cross_section[1:] + cross_section[:-1]) / 2 * np.diff(sample_z))] * 1e6
    if volume_ml[-1] < 500:
        raise ValueError('500 mL 刻度进入不对称注嘴区域')
    graduations = range(50, 501, 50)
    heights = np.interp(graduations, volume_ml, sample_z)
    marks = [vessel]
    for volume, height in zip(graduations, heights):
        major = volume % 100 == 0
        mark = rounded_box(f'量杯_{volume}mL刻线', (-.004, 0, height),
                           (.0076 if major else .0036, .00012, .00048), .00005, ink)
        mark.name = f'量杯_{volume}mL刻线'
        marks.append(mark)
        if major:
            label = print_mark(f'量杯_{volume}mL数字', str(volume), (0, 0, 0), .0070, ink)
            for vert in label.data.vertices:
                vert.co = (vert.co.x + .0078, 0, vert.co.y + height)
            marks.append(label)
    unit = print_mark('量杯_毫升单位', 'mL', (0, 0, 0), .0056, ink)
    for vert in unit.data.vertices:
        vert.co = (vert.co.x + .0073, 0, vert.co.y + heights[-1] + .009)
    marks.append(unit)
    bpy.context.view_layer.update()
    for graphic in marks[1:]:
        origin = graphic.location.copy()
        for vert in graphic.data.vertices:
            x, depth, height = vert.co + origin
            angle = x / .056
            radial = Vector((sin(angle), -cos(angle), 0))
            point = surface.ray_cast(.090 * radial + Vector((0, 0, height)), -radial)[0]
            vert.co = point + (.00012 - depth) * radial
        graphic.location = (0, 0, 0)
    return marks


def stapler_cover(material):
    # 先沿内顶与翻边走一周，再返回外顶，压柄下方保留弹匣空间。
    section = [(.019, .079, .0419, .007), (.024, .096, .0418, .008),
               (.027, .106, .0406, .008), (.0284, .111, .038, .0085),
               (.0291, .112, .0330, .0087), (.0300, .114, .0310, .009),
               (.0320, .116, .0310, .0097), (.0345, .118, .0328, .0105),
               (.0350, .1185, .0370, .0108), (.0346, .1180, .0408, .011),
               (.0318, .1150, .0440, .0115), (.0262, .1088, .0454, .012),
               (.0203, .0980, .0457, .0094)]
    rings = []
    for width, depth, height, corner in section:
        rings.append([(x, y - .001, z - .026 * y - .0013 * (x / .018)**2)
                      for x, y, z in rounded_rectangle(width, depth, height, corner, 12)])
    cover = ring_surface(STAPLER_CAP, rings, [material], caps=(True, True))
    cover.modifiers.new('细圆角连续压铸面', 'SUBSURF').levels = 2
    return cover


def stapler():
    plate = satin_steel(STAPLER)
    steel = room_material('订书机_窄边缎面不锈钢', (.43, .432, .40), .35, .93)
    top = room_material('订书机_深苔灰细纹涂层', (.195, .239, .194), .36)
    base = room_material('订书机_深橄榄灰底座', (.059, .077, .061), .42)
    rubber = room_material('订书机_防滑底脚', (0.028, 0.024, 0.021), 0.78)
    parts = [rounded_box('订书机_承重底座', (0, 0, 0.0073), (0.035, 0.124, 0.0105), 0.0042, base)]
    for y in (-0.044, 0.045):
        parts.append(rounded_box(STAPLER_FEET, (0, y, 0.0016), (0.025, 0.014, 0.0032), 0.0015, rubber))
    discharge_y = -0.048
    anvil = rounded_box('订书机_双导槽砧板', (0, discharge_y, 0.0140), (0.020, 0.020, 0.0038), 0.0017, plate)
    for x in (-0.0046, 0.0046):
        cutter = rounded_box('订书机_弯脚槽切体', (x, discharge_y, 0.0162), (0.0051, 0.0020, 0.0036), 0.00085, steel)
        bore(anvil, cutter)
    parts.append(anvil)
    pivot = (0, 0.044, 0.022)
    for x in (-0.013, 0.013):
        parts.append(rounded_box('订书机_后铰支耳', (x, 0.044, 0.0178), (0.0053, 0.021, 0.023), 0.0023, base))
    parts.append(rod('订书机_贯穿铰销', (-0.0165, *pivot[1:]), (0.0165, *pivot[1:]), 0.0029, steel))
    floor = rounded_box('订书机_弹匣底导板', (0, -0.0061, 0.0230), (0.024, 0.099, 0.0028), 0.0010, steel)
    bore(floor, rounded_box('订书机_出针槽切体', (0, discharge_y, 0.0230),
                            (0.0136, 0.00175, 0.006), 0.00055, steel))
    magazine = [floor]
    for x in (-0.0102, 0.0102):
        magazine.append(rounded_box('订书机_折边导轨', (x, -0.0075, 0.0272), (0.0020, 0.097, 0.0087), 0.00075, steel))
    magazine.append(rounded_box('订书机_推针滑块', (0, -0.009, 0.0278), (0.0136, 0.009, 0.0078), 0.0016, base))
    spring = [(0.0022 * cos(t), -0.006 + 0.045 * t / (11 * tau), 0.0270 + 0.0022 * sin(t))
              for t in np.linspace(0, 11 * tau, 177)]
    magazine.append(tube('订书机_推针丝簧', spring, 0.00047, steel, 12))
    for y in np.linspace(discharge_y, -0.015, 32):
        magazine.append(tube('订书机_成排订针', [(-0.006, y, 0.024), (-0.006, y, 0.030),
                                                (0.006, y, 0.030), (0.006, y, 0.024)], 0.00036, steel, 8))

    cover = stapler_cover(top)
    blade = rounded_box('订书机_冲针推片', (0, discharge_y, 0.0375), (0.013, 0.00155, 0.016), 0.00045, steel)
    hinge = bpy.data.objects.new(STAPLER_PIVOT, None)
    bpy.context.scene.collection.objects.link(hinge)
    hinge.location = pivot
    parent_parts(hinge, [cover, blade])
    return [*parts, *magazine, hinge, cover, blade]


def filter_drains(filter_piece, inner_bottom, outer_top):
    # 上下两段同角度的孔口直接缝合，釉面和槽壁共用连续拓扑。
    mesh = bmesh.new()
    mesh.from_mesh(filter_piece.data)
    vertices, faces = list(mesh.verts), list(mesh.faces)
    uv = mesh.loops.layers.uv.active
    count = len(FILTER_ANGLES)
    for start in DRAIN_STARTS:
        columns = range(start, start + DRAIN_WIDTH + 1)
        bottom = [*[vertices[inner_bottom * count + c] for c in columns],
                  *[vertices[(inner_bottom + 1) * count + c] for c in reversed(columns)]]
        top = [*[vertices[(outer_top + 1) * count + c] for c in columns],
               *[vertices[outer_top * count + c] for c in reversed(columns)]]
        cut = [faces[row * count + c] for row in (inner_bottom, outer_top)
               for c in range(start, start + DRAIN_WIDTH)]
        bmesh.ops.delete(mesh, geom=cut, context='FACES')
        for i, corner in enumerate(bottom):
            j = (i + 1) % len(bottom)
            face = mesh.faces.new((corner, bottom[j], top[j], top[i]))
            face.smooth = True
            for loop, coords in zip(face.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                loop[uv].uv = coords
    bmesh.ops.recalc_face_normals(mesh, faces=list(mesh.faces))
    if any(not edge.is_manifold for edge in mesh.edges):
        raise ValueError('滤孔与瓷件未形成连续封闭壁')
    mesh.to_mesh(filter_piece.data)
    mesh.free()


def citrus_juicer():
    ceramic = room_material('榨汁器_暖白高温釉', (.78, .718, .622), .25)
    clay = room_material('榨汁器_哑光瓷胎足', (.63, .553, .449), .54)
    celadon = room_material('榨汁器_低饱和青瓷釉', (.375, .478, .416), .235)
    profile = [(.030, .0016), (.040, .0016), (.043, .0006), (.044, 0),
               (JUICER_FOOT, 0), (.0465, 0), (.048, .0012), (.050, .0036), (.0514, .008),
               (.0527, .015), (.0543, .024), (.0563, .032), (.0582, .0395),
               (.0585, .042), (.058, .0436), (.0568, .0445), (.0558, .0444),
               (.0550, .0433), (.0547, .0417), (.0541, .0393), (.0532, .0381),
               (.0518, .0378), (JUICER_SEAT, .0378), (.0483, .0378), (.0472, .0373),
               (.0463, .0359), (.0460, .0324), (.0449, .021), (.0426, .014),
               (.039, .009), (.033, .0068), (.024, .0064)]
    bowl_rings = []
    for r, z in profile:
        lip_scale = max(0, (z - .025) / (.0445 - .025))**2
        ring = []
        for a in ANGLES:
            nose = exp(-(atan2(sin(a - pi), cos(a - pi)) / .26)**2)
            radius = r + .0115 * lip_scale * nose
            ring.append((radius * cos(a), radius * sin(a), z - .0038 * lip_scale * nose))
        bowl_rings.append(ring)
    bowl = ring_surface(JUICER_BOWL, bowl_rings, [ceramic, clay], caps=(True, True))
    for face in bowl.data.polygons:
        face.material_index = int(face.index < 6 * len(ANGLES) or face.index == len(bowl.data.polygons) - 2)

    # 一个压制青瓷件含短瓣压头、漏汁槽和对称的两处拇指缘。
    section = [(.008, .0315, 0), (.029, .0315, 0), (.032, .0319, 0), (.043, .0336, 0),
               (.045, .0350, 0), (.047, .0374, 0), (.0485, .0378, 0), (JUICER_SEAT, .0378, 0),
               (.0515, .0378, 0), (.0527, .0382, 0), (.0532, .040, 0),
               (.0534, .0437, 0), (.0533, .0455, 0), (.0528, .0474, 0),
               (.0515, .0490, 0), (.0495, .0490, 0), (.047, .0465, 0),
               (.0445, .0427, 0), (.043, .0411, 0), (.032, .0395, 0),
               (.030, .040, .0005), (.028, .042, .002), (.026, .046, .0038),
               (.024, .051, .0046), (.021, .057, .0049), (.0175, .063, .0047),
               (.0137, .068, .0040), (.0095, .072, .0026), (.0057, .0746, .0012),
               (.0030, .0754, .0003), (.0016, .0756, 0)]
    rings = []
    for radius, z, flare in section:
        ring = []
        for angle in FILTER_ANGLES:
            rim = max(0, (radius - .042) / .012) * max(0, min(1, (z - .041) / .005))
            grasp = .0135 * rim * max(0, min(1, (z - .0455) / .0035))**1.5 * exp(-(cos(angle) / .31)**2)
            notch = .003 * rim * exp(-(atan2(sin(angle - pi), cos(angle - pi)) / .25)**2)
            rib = flare * ((1 + cos(angle * 6)) / 2)**1.7
            r = radius + grasp - notch + rib
            ring.append((r * cos(angle), r * sin(angle), z + .15 * grasp))
        rings.append(ring)
    tray = ring_surface(JUICER_FILTER, rings, [celadon], caps=(True, True))
    filter_drains(tray, section.index((.032, .0319, 0)), section.index((.043, .0411, 0)))
    rounded = tray.modifiers.new('薄釉圆角与连续凸瓣', 'SUBSURF')
    rounded.levels = rounded.render_levels = 2
    lift = bpy.data.objects.new(JUICER_LIFT, None)
    bpy.context.scene.collection.objects.link(lift)
    parent_parts(lift, [tray])
    return [bowl, lift, tray]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'serving-and-stationery/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'measuring-and-fastening/house.blend')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--jug-candidate', type=Path)
    mode.add_argument('--juicer-candidate', type=Path)
    mode.add_argument('--stapler-candidate', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    for asset, build, destination in ((JUG, measuring_jug, args.jug_candidate),
                                      (JUICER, citrus_juicer, args.juicer_candidate),
                                      (STAPLER, stapler, args.stapler_candidate)):
        if destination is None:
            continue
        folder = destination.resolve()
        if folder.name != asset or folder.is_relative_to(LIBRARY):
            parser.error(f'请在正式资产库之外指定 {asset} 输出目录')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(asset, build(), (0, 0, 0)), folder)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    kitchen, desk = (scene.objects[name] for name in ('A186', 'A183'))
    kitchen_z, desk_z = (max(top_of(item, part) for part in item.instance_collection.all_objects
                             if part.type == 'MESH') for item in (kitchen, desk))
    placements = (
        (JUG, measuring_jug, (8.093, 9.178, kitchen_z), -0.10, 'kitchen-measuring-jug',
         (8.075, 8.775, 1.19), (8.101, 9.176, kitchen_z + 0.057), 66),
        (STAPLER, stapler, (6.613, 9.469, desk_z), 0.03, 'dining-window-stapler',
         (6.82, 9.22, 1.093), (6.602, 9.474, desk_z + 0.028), 75),
        (JUICER, citrus_juicer, (9.50, 8.438, kitchen_z), -0.23, 'kitchen-citrus-juicer',
         (9.04, 8.40, 1.21), (9.498, 8.438, kitchen_z + 0.042), 66),
    )
    for asset, build, center, rotation, camera, eye, aim, lens in placements:
        place_new(asset, build(), center, rotation)
        scene_camera(scene, camera, eye, aim, lens)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
