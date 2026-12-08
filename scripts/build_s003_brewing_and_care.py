"""制作法压壶、透水洗衣网袋与米制双头充电线。"""

import argparse
from math import atan2, cos, exp, pi, sin, sqrt, tau
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import interpolate_bezier
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bedroom import STAGES
from build_s003_bookshelf_study import white_oak_material
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import lathe, rod
from build_s003_laundry_and_desk import bore
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, cylinder, own_collection, place_new, room_material, write_asset_package
from build_s003_reusable_openings import parent_parts
import texture_a019_study as pbr
from texture_s003_plain_weave import TILE, plain_weave_materials


PRESS, WASH_BAG, CABLE = 'A272', 'A273', 'A274'
WOVEN_CABLE = 'A306'
CABLE_RADIUS = .00172


def merge_meshes(name, parts):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    parts[0].name = name
    return parts[0]


def french_press():
    glass = room_material('法压壶_耐热玻璃', (0.969, 0.984, 0.980), 0.058)
    shader = glass.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Transmission Weight'].default_value = 1.0
    shader.inputs['IOR'].default_value = 1.473
    steel = room_material('法压壶_不锈钢滤网与柱塞', (0.53, 0.56, 0.57), 0.31, 0.91)
    frame = room_material('法压壶_墨绿粉末涂层', (0.057, 0.092, 0.071), 0.44, 0.22)
    rubber = room_material('法压壶_止滑底环', (0.039, 0.035, 0.031), 0.74)
    oak, _ = white_oak_material('法压壶_油蜡白橡压钮')
    angles = [tau * i / 128 for i in range(128)]
    section = [(0.026, 0.007), (0.036, 0.007), (0.0392, 0.010),
               (0.0402, 0.017), (0.0401, 0.115), (0.0412, 0.125),
               (0.0414, 0.1285), (0.0402, 0.1292), (0.0382, 0.1278),
               (0.0378, 0.1235), (0.0374, 0.100), (0.0374, 0.022),
               (0.035, 0.016), (0.029, 0.014)]
    glass_body = ring_surface('法压壶_连续玻璃壶壁与尖流嘴',
                              [[((r + lip) * cos(a), (r + lip) * sin(a), z + 0.20 * lip)
                                for a in angles
                                for lip in [0.010 * max(0, (z - 0.110) / 0.0192)**2
                                            * exp(-(atan2(sin(a - pi), cos(a - pi)) / 0.24)**2)]]
                               for r, z in section], [glass], caps=(True, True))
    cradle = lathe('法压壶_外壳承托底座', frame,
                   [(0.030, 0.002), (0.0408, 0.002), (0.043, 0.005), (0.043, 0.017),
                    (0.0425, 0.0195), (0.0405, 0.0195), (0.0405, 0.010),
                    (0.037, 0.0067), (0.026, 0.0067)], 0.002, 0.0067)
    sole = cylinder('法压壶_止滑橡胶底环', (0, 0, 0.0011), 0.0392, 0.0022, rubber, vertices=96)
    band = ring_surface('法压壶_环抱杯身的承重箍',
                        [[(r * cos(a), r * sin(a), z) for a in angles] for r, z in
                         [(0.0398, 0.106), (0.0428, 0.1056), (0.044, 0.107), (0.044, 0.113),
                          (0.0429, 0.1146), (0.040, 0.1145)]], [frame], closed_rows=True)
    supports = []
    for azimuth in (0, tau / 3, 2 * tau / 3):
        bar = rounded_box('法压壶_连接上箍与底盘立柱', (0.042 * cos(azimuth), 0.042 * sin(azimuth), 0.061),
                          (0.0044, 0.012, 0.102), 0.0018, frame)
        bar.rotation_euler.z = azimuth
        supports.append(bar)
    handle = tube('法压壶_隔热弧形握把',
                  [(0.042 + 0.0325 * sin(t), 0, 0.064 + 0.045 * cos(t))
                   for t in np.linspace(0, pi, 49)], 0.0064, frame, 24)
    lid = lathe('法压壶_可提起的旋盖', frame,
                [(0.029, 0.1205), (0.0371, 0.121), (0.0371, 0.127), (0.0433, 0.128),
                 (0.0434, 0.132), (0.041, 0.135), (0.026, 0.137), (0.009, 0.1375)], 0.1205, 0.1375)
    bore(lid, cylinder('法压壶_导杆孔切体', (0, 0, 0.131), 0.00325, 0.03, frame, vertices=48))
    stem = rod('法压壶_独立压杆', (0, 0, 0.0245), (0, 0, 0.143), 0.00275, steel)
    knob = cylinder('法压壶_白橡压钮', (0, 0, 0.148), 0.0138, 0.012, oak, vertices=64)
    filter_z, filter_radius = 0.029, 0.0369
    outer = ring_surface('法压壶_裙簧滤盘边框',
                         [[((r + 0.00036 * cos(56 * a)) * cos(a), (r + 0.00036 * cos(56 * a)) * sin(a), z)
                           for a in [tau * i / 448 for i in range(448)]] for r, z in
                          [(0.0325, 0.026), (0.035, 0.0255), (filter_radius, 0.027),
                           (filter_radius, 0.032), (0.0344, 0.0327), (0.0325, 0.031)]], [steel], closed_rows=True)
    wires = []
    for v in np.linspace(-0.0328, 0.0328, 49):
        reach = sqrt(0.0336**2 - v**2)
        wires.extend((tube('法压壶_横丝', [(-reach, v, filter_z), (reach, v, filter_z)], 0.00022, steel, 8),
                      tube('法压壶_竖丝', [(v, -reach, filter_z + 0.00024), (v, reach, filter_z + 0.00024)],
                           0.00022, steel, 8)))
    screen = merge_meshes('法压壶_双向真孔滤网', wires)
    braces = [rod('法压壶_滤盘十字托架', (-0.0332, 0, filter_z - 0.0015), (0.0332, 0, filter_z - 0.0015),
                  0.0015, steel),
              rod('法压壶_滤盘十字托架', (0, -0.0332, filter_z - 0.0015), (0, 0.0332, filter_z - 0.0015),
                  0.0015, steel)]
    moving = [lid, stem, knob, outer, screen, *braces]
    assembly = bpy.data.objects.new('法压壶_盖与滤压总成', None)
    bpy.context.scene.collection.objects.link(assembly)
    parent_parts(assembly, moving)
    return [glass_body, cradle, sole, band, *supports, handle, assembly, *moving]


def laundry_bag(output=LIBRARY / WASH_BAG):
    mesh = room_material('洗衣袋_暖灰透水聚酯纱', (.48, .461, .415), .71)
    seam, = plain_weave_materials(output, WASH_BAG, '洗衣袋', [
        ('石灰织带', (.372, .354, .306), (.410, .392, .342)),
    ], map_label='聚酯织带')
    chain = room_material('洗衣袋_青灰闭口链', (.145, .177, .155), .55)
    clip = room_material('洗衣袋_低光同色拉头', (.195, .204, .174), .37, .65)
    yarn_radius, interlace = .00024, .00021

    def fabric(u, v, upper):
        x = .108 * u * sqrt(1 - .27 * v**4) + .002 * v
        y = .112 * v * sqrt(1 - .23 * u**4)
        edge = max(abs(u), abs(v))
        low = .00044 + .0010 * edge**3
        if not upper:
            return Vector((x, y, low))
        medial = u - .26 + .24 * v
        ridge = .0081 * exp(-(medial / .24)**2)
        return_fold = .0046 * exp(-((u + .53 - .14 * v) / .23)**2)
        # 闭合处收紧，抬高集中在没有压在台面的两道回折。
        relief = (1 - u*u) * (1 - v*v) * (.0017 + (ridge + return_fold) * (.72 + .28 * v))
        return Vector((x, y, low + .00065 + relief))

    spacing = np.linspace(-1, 1, 93)
    panels = []
    for upper in (False, True):
        threads = []
        for order, k in enumerate(spacing):
            for swapped in (False, True):
                samples = []
                for stitch, t in enumerate(spacing):
                    position = fabric(t, k, upper) if swapped else fabric(k, t, upper)
                    position.z += interlace * (1 if (stitch + order + swapped) % 2 else -1)
                    samples.append(position)
                threads.append(tube('洗衣袋_真实经纬丝', samples, yarn_radius, mesh, 6))
        panels.append(merge_meshes('洗衣袋_上片透水网' if upper else '洗衣袋_下片透水网', threads))
    outline = ([(t, -1.) for t in spacing] + [(1., t) for t in spacing[1:]]
               + [(t, 1.) for t in spacing[-2::-1]] + [(-1., t) for t in spacing[-2:0:-1]])
    outline.reverse()
    # 薄织带同时包住上下两层，外侧折返形成一条平整的边。
    sections = ((.948, True, .00053), (.993, True, .00057), (1.008, True, -.00002),
                (1.009, False, .00004), (.994, False, -.00049), (.956, False, -.00048))
    rings = [[fabric(u * scale, v * scale, upper) + Vector((0, 0, z)) for u, v in outline]
             for scale, upper, z in sections]
    binding = ring_surface('洗衣袋_薄织带对折包边', rings, [seam], closed_rows=True)
    distance = [0.]
    for index, point in enumerate(rings[1]):
        distance.append(distance[-1] + (point - rings[1][(index + 1) % len(outline)]).length)
    for loop, uv in zip(binding.data.loops, binding.data.uv_layers.active.data):
        row, index = divmod(loop.vertex_index, len(outline))
        distance_index = len(outline) if index == 0 and uv.uv.x > .5 else index
        uv.uv = (distance[distance_index] / TILE, row * .002 / TILE)

    teeth = []
    for t in np.linspace(-.83, .83, 82):
        point = fabric(t, -1, True)
        teeth.append(rounded_box('洗衣袋_低位螺旋齿', point + Vector((0, -.0007, .00076)),
                                 (.00175, .0024, .00125), .00045, chain))
    tooth_strip = merge_meshes('洗衣袋_闭合螺旋链', teeth)
    end = fabric(.79, -1, True)
    slider = rounded_box('洗衣袋_独立拉链滑块', end + Vector((0, -.0007, .00165)),
                         (.009, .0051, .0024), .0011, clip)
    pull = rounded_box('洗衣袋_柔性短拉片', end + Vector((.007, -.0011, .0022)),
                       (.014, .0037, .0017), .00078, chain)
    guard = rounded_box('洗衣袋_闭合端织物护袋', end + Vector((.0115, .00060, .00228)),
                        (.016, .0074, .0037), .00135, seam)
    for polygon in guard.data.polygons:
        axis = max(range(3), key=lambda i: abs(polygon.normal[i]))
        u, v = [(1, 2), (0, 2), (0, 1)][axis]
        for loop in polygon.loop_indices:
            coord = guard.data.vertices[guard.data.loops[loop].vertex_index].co
            guard.data.uv_layers.active.data[loop].uv = (coord[u] / TILE, coord[v] / TILE)
    return [*panels, binding, tooth_strip, slider, pull, guard]


def braided_material():
    material = room_material('充电线_麦灰菱形编织纤维', (0.427, 0.385, 0.313), 0.67)
    size = pbr.RESOLUTION
    row = np.arange(size, dtype=np.float32) / size
    across = row[None, :]
    along = row[:, None]
    over = (0.5 + 0.5 * np.sin(tau * (13 * across + 14 * along)))**2
    under = (0.5 + 0.5 * np.sin(tau * (13 * across - 14 * along)))**2
    relief = 0.50 * np.maximum(over, under) + 0.10 * np.minimum(over, under)
    dy, dx = np.gradient(relief)
    tangent = np.stack((-dx * 8.5, -dy * 8.5, np.ones_like(relief)), axis=-1)
    normal = 0.5 + 0.5 * (tangent / np.linalg.norm(tangent, axis=-1, keepdims=True))
    pbr.OUTPUT = LIBRARY / CABLE
    image = pbr.save_image('braided-jacket_Normal', normal, True)
    image.filepath = str(pbr.OUTPUT / 'textures/braided-jacket_Normal.png')
    image.pack()
    graph = material.node_tree
    source = graph.nodes.new('ShaderNodeTexImage')
    source.image = image
    bump = graph.nodes.new('ShaderNodeNormalMap')
    bump.inputs['Strength'].default_value = 0.62
    graph.links.new(source.outputs['Color'], bump.inputs['Color'])
    graph.links.new(bump.outputs['Normal'], graph.nodes['Principled BSDF'].inputs['Normal'])
    return material


def cable_path(inner_control, inner_tip):
    spiral = []
    for t in np.linspace(0, 1, 701):
        r, angle = 0.054 - 0.016 * t, tau * 3.16 * t
        spiral.append(Vector((r * cos(angle), 0.90 * r * sin(angle), 0.00172)))
    incoming = interpolate_bezier(Vector((0.060, -0.025, 0.0032)), Vector((0.055, -0.013, 0.00172)),
                                  Vector((0.0546, -0.006, 0.00172)), spiral[0], 25)
    outgoing = interpolate_bezier(spiral[-1], Vector((0.010, 0.035, 0.00172)),
                                  Vector(inner_control), Vector(inner_tip), 33)
    route = [*incoming[:-1], *spiral, *outgoing[1:]]
    projected = sum((b.xy - a.xy).length for a, b in zip(route, route[1:]))
    scale = 1.0 / projected
    return [Vector((p.x * scale, p.y * scale, p.z)) for p in route]


def cable_connectors(path):
    jacket = room_material('充电线_低反光暖灰护套', (0.43, 0.396, 0.345), 0.48)
    shell = room_material('充电线_镀镍接口金属', (0.56, 0.58, 0.60), 0.29, 0.92)
    tongue = room_material('充电线_深灰绝缘芯', (0.06, 0.063, 0.064), 0.59)
    for end, near in ((path[0], path[4]), (path[-1], path[-5])):
        outward = (end - near).xy.normalized()
        rotation = atan2(-outward.x, outward.y)
        anchor = Matrix.Translation(end) @ Matrix.Rotation(rotation, 4, 'Z')
        grip = rounded_box('充电线_握持护套', (0, 0.0083, 0), (0.0114, 0.0178, 0.0064), 0.0027, jacket)
        strain = rounded_box('充电线_柔性防折应力尾', (0, 0.0008, 0), (0.0055, 0.0089, 0.0045),
                             0.0021, jacket)
        plug = rounded_box('充电线_USB-C空心接头', (0, 0.0197, 0), (0.0085, 0.0075, 0.00265),
                           0.00122, shell)
        bore(plug, rounded_box('充电线_接口空腔切体', (0, 0.0222, 0), (0.0071, 0.0074, 0.00168),
                               0.00077, shell))
        center = rounded_box('充电线_接头绝缘舌片', (0, 0.0193, 0), (0.0061, 0.0043, 0.00066), 0.00023, tongue)
        bpy.context.view_layer.update()
        for item in (grip, strain, plug, center):
            item.matrix_world = anchor @ item.matrix_world
            yield item


def charging_cable():
    path = cable_path((-.010, .033, .00172), (-.019, .024, .0032))
    wire = tube('充电线_一米连续编织线身', path, CABLE_RADIUS, braided_material(), 18)
    for loop in wire.data.uv_layers.active.data:
        loop.uv.y *= 32
    return [wire, *cable_connectors(path)]


def woven_sleeve(output):
    # 两组纱线沿反向螺旋交错，交点前后交替换层。贴图一个周长为一块实尺度方砖。
    yarns = 20
    tile = tau * CABLE_RADIUS
    phase = np.arange(pbr.RESOLUTION, dtype=np.float32) * yarns / pbr.RESOLUTION
    along, around = phase[None, :], phase[:, None]
    forward, backward = around + along, around - along
    first_lane = np.floor(forward + .5)
    second_lane = np.floor(backward + .5)
    rise = (1 - 2 * (first_lane % 2)) * np.cos(pi * backward)
    first = np.sqrt(np.maximum(0, 1 - ((forward - first_lane) / .49)**2)) * (.000071 + .000030 * rise)
    reverse = (1 - 2 * (second_lane % 2)) * np.cos(pi * forward)
    second = np.sqrt(np.maximum(0, 1 - ((backward - second_lane) / .49)**2)) * (.000071 - .000030 * reverse)
    height = np.maximum(first, second)
    density = height / .000101
    step = 2 * tile / pbr.RESOLUTION
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) / step
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) / step
    normal = np.stack((-dx, -dy, np.ones_like(height)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)

    base = (.54, .50, .43)
    color = np.where((first > second)[:, :, None], base, (.585, .543, .477))
    color *= (.63 + .37 * density)[:, :, None]
    mat = room_material('充电线_暖雾灰编织纱套', base, .73)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes['Principled BSDF']
    shader.inputs['Sheen Weight'].default_value = .15
    for socket, label, pixels in (('Base Color', 'BaseColor', color), ('Roughness', 'Roughness', .82 - .09 * density),
                                  ('Normal', 'Normal', .5 + .5 * normal)):
        node = nodes.new('ShaderNodeTexImage')
        node.image = pbr.save_image(f'{WOVEN_CABLE}_WovenSleeve_{label}', pixels, socket != 'Base Color',
                                    output=output, pack=True)
        value = node.outputs['Color']
        if socket == 'Normal':
            mapping = nodes.new('ShaderNodeNormalMap')
            links.new(value, mapping.inputs['Color'])
            value = mapping.outputs['Normal']
        links.new(value, shader.inputs[socket])
    return mat


def build_woven_cable(output):
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='a306-weave-', dir=output.parent) as scratch:
        braid = woven_sleeve(Path(scratch))
    # 内端向卷心收拢，将插头与第三圈之间留出取用净空。
    path = cable_path((.003, .027, .00172), (-.005, .016, .0032))
    wire = tube('充电线_一米连续编织线身', path, CABLE_RADIUS, braid, 24, brush_tile=tau * CABLE_RADIUS)
    write_asset_package(own_collection(WOVEN_CABLE, [wire, *cable_connectors(path)], Vector()), output)


def countertop_z(instance, x, y):
    heights = []
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for part in instance.instance_collection.all_objects:
        if part.type != 'MESH':
            continue
        world = instance.matrix_world @ part.matrix_world
        local = world.inverted()
        hit, point, _, _ = part.evaluated_get(depsgraph).ray_cast(local @ Vector((x, y, 1.25)),
                                                                 local.to_3x3() @ Vector((0, 0, -1)))
        if hit:
            heights.append((world @ point).z)
    return max(heights)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'measuring-and-fastening/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'brewing-and-care/house.blend')
    candidate = parser.add_mutually_exclusive_group()
    candidate.add_argument('--wash-bag-candidate', type=Path, help='在正式库外输出洗衣袋候选')
    candidate.add_argument('--woven-cable-candidate', type=Path, help='在正式库外输出暖雾灰编织线候选')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.woven_cable_candidate:
        directory = args.woven_cable_candidate.resolve()
        if directory.name != WOVEN_CABLE or directory.is_relative_to(LIBRARY):
            parser.error(f'请在正式资产库之外指定 {WOVEN_CABLE} 目录')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        build_woven_cable(directory)
        return
    if args.wash_bag_candidate:
        directory = args.wash_bag_candidate.resolve()
        if directory.name != WASH_BAG or directory.is_relative_to(LIBRARY):
            parser.error(f'请在正式库之外指定 {WASH_BAG} 目录')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(WASH_BAG, laundry_bag(directory), (0, 0, 0)), directory)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    placements = (
        (PRESS, french_press, 'dining-serving-tray', (8.886, 9.519), 0.33, 'kitchen-french-press',
         (8.58, 9.03, 1.23), 62, 0.075),
        (WASH_BAG, laundry_bag, 'A117', (4.189, 3.029), -0.05, 'utility-washing-mesh',
         (4.44, 3.43, 1.24), 58, 0.018),
        (CABLE, charging_cable, 'A112', (0.360, 0.695), 0.15, 'bedroom-braided-cable',
         (0.31, 0.833, 0.715), 56, 0.01),
    )
    for asset, build, support, xy, turn, camera, eye, lens, lift in placements:
        z = countertop_z(scene.objects[support], *xy)
        place_new(asset, build(), (*xy, z), turn)
        scene_camera(scene, camera, eye, (*xy, z + lift), lens)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
