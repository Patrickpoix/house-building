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
ANGLES = [tau * i / 144 for i in range(144)]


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


def stapler():
    steel = satin_steel(STAPLER)
    top = room_material('订书机_砖红细砂压柄', (0.40, 0.102, 0.061), 0.43)
    base = room_material('订书机_暖炭灰底壳', (0.057, 0.049, 0.042), 0.52)
    rubber = room_material('订书机_防滑底脚', (0.028, 0.024, 0.021), 0.78)
    parts = [rounded_box('订书机_承重底座', (0, 0, 0.0073), (0.035, 0.124, 0.0105), 0.0042, base)]
    for y in (-0.044, 0.045):
        parts.append(rounded_box('订书机_横置止滑脚', (0, y, 0.0016), (0.025, 0.014, 0.0032), 0.0015, rubber))
    discharge_y = -0.048
    anvil = rounded_box('订书机_双导槽砧板', (0, discharge_y, 0.0140), (0.020, 0.020, 0.0038), 0.0017, steel)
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

    profile = [(-0.060, 0.006, 0.041, 0.004), (-0.057, 0.013, 0.043, 0.0064),
               (-0.050, 0.016, 0.0449, 0.0080), (-0.037, 0.0168, 0.0445, 0.0094),
               (-0.015, 0.0158, 0.0387, 0.0085), (0.015, 0.0148, 0.0340, 0.0079),
               (0.038, 0.0148, 0.0326, 0.0098), (0.053, 0.0142, 0.0325, 0.0096),
               (0.060, 0.0118, 0.0334, 0.0079), (0.061, 0.006, 0.0334, 0.0048)]
    cover = ring_surface('订书机_掌压弧面上盖', [[(width * cos(a), y, middle - rise * sin(a))
                          for a in ANGLES[::3]] for y, width, middle, rise in profile], [top], caps=(True, True))
    cover.modifiers.new('连续注塑收边', 'SUBSURF').levels = 2
    blade = rounded_box('订书机_冲针推片', (0, discharge_y, 0.034), (0.013, 0.00155, 0.009), 0.00045, steel)
    hinge = bpy.data.objects.new('订书机_压柄轴心', None)
    bpy.context.scene.collection.objects.link(hinge)
    hinge.location = pivot
    parent_parts(hinge, [cover, blade])
    return [*parts, *magazine, hinge, cover, blade]


def citrus_juicer():
    ceramic = room_material('榨汁器_微暖乳浊釉', (0.74, 0.674, 0.555), 0.30)
    clay = room_material('榨汁器_露胎止滑圈', (0.38, 0.286, 0.196), 0.68)
    resin = room_material('榨汁器_灰鼠尾草色聚丙烯', (0.231, 0.343, 0.257), 0.37)
    profile = [(0.030, 0.0015), (0.033, 0), (0.043, 0), (0.046, 0.003),
               (0.047, 0.009), (0.052, 0.020), (0.057, 0.034), (0.0596, 0.043),
               (0.059, 0.046), (0.0562, 0.047), (0.0545, 0.044), (0.0531, 0.034),
               (0.0479, 0.021), (0.042, 0.011), (0.033, 0.0074), (0.024, 0.0070)]
    bowl = ring_surface('榨汁器_带嘴接汁碗与平整底足',
                        [[((r + lip) * cos(a), (r + lip) * sin(a), z + 0.22 * lip)
                          for a in ANGLES
                          for lip in [0.012 * max(0, (z - 0.031) / 0.016)**2
                                      * exp(-(atan2(sin(a - pi), cos(a - pi)) / 0.24)**2)]]
                         for r, z in profile], [ceramic, clay], caps=(True, True))
    for face in bowl.data.polygons:
        face.material_index = int(0 <= face.index < 3 * len(ANGLES) or face.index == len(bowl.data.polygons) - 2)

    # 承托肩落在陶碗卷口，向下的内缘限制横向窜动。
    section = [(0.026, 0.0385), (0.041, 0.0418), (0.0496, 0.0445), (0.0527, 0.0445),
               (0.0531, 0.0461), (0.0540, 0.0468), (0.0576, 0.0468), (0.0592, 0.0490),
               (0.059, 0.0526), (0.0575, 0.0539), (0.052, 0.0539), (0.048, 0.0517),
               (0.0405, 0.0471), (0.029, 0.0445), (0.026, 0.0431)]
    tray = ring_surface('榨汁器_可拆滤盘及台阶托口',
                        [[(r * cos(a), r * sin(a), z) for a in ANGLES] for r, z in section],
                        [resin], closed_rows=True)
    for angle in ANGLES[4::12]:
        slot = rounded_box('榨汁器_落汁通槽切体', (0.0383 * cos(angle), 0.0383 * sin(angle), 0.0448),
                           (0.0122, 0.0048, 0.016), 0.0023, resin)
        slot.rotation_euler.z = angle
        bore(tray, slot)

    cone_profile = [(0.0268, 0.040, 0), (0.030, 0.0436, 0.0008), (0.029, 0.046, 0.002),
                    (0.026, 0.050, 0.0042), (0.0235, 0.057, 0.0046), (0.0207, 0.066, 0.0041),
                    (0.017, 0.075, 0.0034), (0.0125, 0.0825, 0.0029), (0.0084, 0.087, 0.0018),
                    (0.0052, 0.090, 0.0007), (0.0023, 0.0912, 0)]
    cone = ring_surface('榨汁器_八道连续压榨筋', [[(r * cos(a), r * sin(a), z)
                        for a in ANGLES for r in [radius + flare * (0.5 + 0.5 * cos(a * 8))**3]]
                       for radius, z, flare in cone_profile], [resin], caps=(True, True))
    cone.modifiers.new('注塑圆钝筋顶', 'SUBSURF').levels = 2
    lift = bpy.data.objects.new('榨汁器_滤盘总成', None)
    bpy.context.scene.collection.objects.link(lift)
    parent_parts(lift, [tray, cone])
    return [bowl, lift, tray, cone]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'serving-and-stationery/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'measuring-and-fastening/house.blend')
    parser.add_argument('--jug-candidate', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.jug_candidate:
        folder = args.jug_candidate.resolve()
        if folder.name != JUG or folder.is_relative_to(LIBRARY):
            parser.error(f'请在正式资产库之外指定 {JUG} 输出目录')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(JUG, measuring_jug(), (0, 0, 0)), folder)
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
