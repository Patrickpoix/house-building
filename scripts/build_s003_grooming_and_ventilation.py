"""补齐浴室梳洗、简便备餐和室内循环送风的常用首款。"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import interpolate_bezier

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bedroom import BEDROOM_FLOOR, STAGES
from build_s003_brewing_and_care import merge_meshes
from build_s003_cooking_station import satin_steel
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_home_essentials import top_of
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import lathe, rod
from build_s003_kitchen_storage import print_mark
from build_s003_lived_in import ring_surface
from build_s003_reusable_openings import cut_mortise
from build_s003_living import LIBRARY, RENDERS, cylinder, mesh_object, own_collection, place_new, room_material, write_asset_package


SHAMPOO, COMB, CLIPPER, PEELER, OPENER, FAN = ('A237', 'A238', 'A239', 'A240', 'A241', 'A242')
WIDE_COMB, SLIM_CLIPPER, PUMP_BOTTLE = 'A314', 'A315', 'A316'
PUMP_BODY = '洗护瓶_连续收肩的中空吹塑壳'
FAN_HEAD_Z = .905


def shampoo_bottle():
    body = room_material('洗发瓶_茶褐半透吹塑瓶身', (0.238, 0.109, 0.047), 0.37)
    body.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 0.14
    cap = room_material('洗发瓶_炭绿翻盖', (0.061, 0.098, 0.081), 0.50)
    paper = room_material('洗发瓶_米白耐水标签', (0.69, 0.65, 0.52), 0.62)
    ink = room_material('洗发瓶_深绿丝网印墨', (0.079, 0.145, 0.106), 0.65)
    profile = ((0.063, 0.043, 0.000, 0.015), (0.073, 0.047, 0.004, 0.018),
               (0.077, 0.050, 0.012, 0.017), (0.077, 0.050, 0.129, 0.017),
               (0.070, 0.046, 0.147, 0.016), (0.043, 0.037, 0.157, 0.015),
               (0.032, 0.032, 0.168, 0.014), (0.031, 0.031, 0.177, 0.014),
               (0.025, 0.025, 0.177, 0.011), (0.025, 0.025, 0.162, 0.011),
               (0.071, 0.044, 0.126, 0.015), (0.071, 0.044, 0.017, 0.015),
               (0.064, 0.041, 0.006, 0.014))
    parts = [ring_surface('洗发瓶_有内壁和螺口的连续瓶体', [list(rounded_rectangle(*p, 20)) for p in profile],
                          [body], caps=(True, True)),
             cylinder('洗发瓶_独立盖座', (0, 0, 0.176), 0.0188, 0.015, cap, vertices=80),
             cylinder('洗发瓶_单手翻起的盖顶', (0, 0, 0.187), 0.0190, 0.0070, cap, vertices=80),
             rod('洗发瓶_盖后活铰', (-0.010, 0.0170, 0.183), (0.010, 0.0170, 0.183), 0.0025, cap),
             rounded_box('洗发瓶_拇指掀起边', (0, -0.0185, 0.185), (0.017, 0.006, 0.0046), 0.002, cap),
             rounded_box('洗发瓶_高纸纹防水标签', (0, -0.0250, 0.074), (0.037, 0.0008, 0.060), 0.00035, paper)]
    for i, width in enumerate((0.022, 0.013, 0.018)):
        parts.append(rounded_box('洗发瓶_标签印刷横线', (0, -0.0255, 0.080 - i * 0.005),
                                 (width, 0.00024, 0.0014), 0.00010, ink))
    return parts


def pump_bottle():
    shell = room_material('洗护瓶_烟琥珀透光共聚酯', (.58, .405, .265), .15)
    surface = shell.node_tree.nodes['Principled BSDF']
    surface.inputs['Transmission Weight'].default_value = .94
    surface.inputs['IOR'].default_value = 1.54
    gel = room_material('洗护瓶_浅琥珀液体', (.76, .63, .43), .07)
    surface = gel.node_tree.nodes['Principled BSDF']
    surface.inputs['Transmission Weight'].default_value = .94
    surface.inputs['IOR'].default_value = 1.36
    graphite = room_material('洗护瓶_炭褐半哑聚丙烯', (.040, .036, .030), .31)
    liner = room_material('洗护瓶_半透吸液管', (.60, .55, .46), .26)
    liner.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = .62

    # 宽幅平面接平顺肩线，底部内凹留出平整承托环。
    exterior = (
        (.058, .036, .0028, .011), (.062, .040, 0, .012), (.064, .042, 0, .0125), (.066, .044, 0, .013),
        (.071, .049, .003, .014), (.074, .052, .008, .015), (.074, .052, .015, .015),
        (.074, .052, .028, .015), (.073, .051, .101, .015), (.072, .050, .131, .015),
        (.070, .049, .141, .015), (.064, .046, .150, .016), (.052, .040, .157, .017),
        (.036, .033, .162, .0156), (.029, .029, .166, .0143),
        (.028, .028, .169, .0139), (.028, .028, .177, .0139), (.0277, .0277, .178, .0137),
    )
    interior = (
        (.0244, .0244, .178, .012), (.024, .024, .176, .0119), (.024, .024, .167, .0119),
        (.029, .030, .163, .0141), (.034, .031, .160, .0147),
        (.050, .038, .155, .016), (.061, .043, .148, .015), (.067, .046, .140, .014),
        (.069, .047, .130, .014), (.070, .048, .100, .014), (.071, .049, .027, .014),
        (.071, .049, .016, .014), (.069, .047, .009, .013), (.062, .041, .006, .011),
        (.054, .036, .006, .010),
    )
    bottle = ring_surface(PUMP_BODY, [list(rounded_rectangle(*row, 18)) for row in exterior + interior],
                          [shell], caps=(True, True))
    shoulder = bottle.modifiers.new('连续肩线', 'SUBSURF')
    shoulder.levels = shoulder.render_levels = 1
    # 液面按标签的 300 mL 留出灌装余量。
    fill_profile = ((.061, .040, .0064, .011), (.068, .046, .0096, .013), (.070, .048, .016, .0135),
                    (.070, .048, .034, .0135), (.069, .047, .0865, .0135), (.068, .046, .103, .0135),
                    (.065, .043, .1024, .012))
    liquid = ring_surface('洗护瓶_独立洗发液与液面',
                          [list(rounded_rectangle(*row, 18)) for row in fill_profile], [gel], caps=(True, True))

    collar_profile = ((.016, .1655), (.017, .1662), (.0171, .1770), (.0163, .1793),
                      (.0135, .1801), (.0067, .1801), (.0063, .1793), (.0063, .173),
                      (.0135, .173), (.0147, .170), (.0147, .1655))
    collar_rings = [list(rounded_rectangle(2 * radius, 2 * radius, z, radius - .00003, 22))
                    for radius, z in collar_profile]
    collar = ring_surface('洗护瓶_矮肩补充装旋圈', collar_rings, [graphite], closed_rows=True)
    stem = cylinder('洗护瓶_独立按压柱', (0, 0, .1858), .0057, .019, graphite, vertices=64)
    head_profile = ((-.032, .009, .191, .1957), (-.0308, .012, .190, .197),
                    (-.027, .014, .1898, .1977), (-.019, .017, .1902, .1995),
                    (-.008, .0245, .1912, .2018), (0, .0295, .1916, .2027),
                    (.008, .030, .1920, .2029), (.0127, .026, .1924, .2025),
                    (.015, .018, .1935, .2018), (.0159, .006, .1946, .2009))
    head_rings = [[(x, y, z + (low + high) / 2)
                   for x, z, y in reversed(list(rounded_rectangle(width, high - low, y,
                                                               (high - low) * .40, 10)))]
                  for y, width, low, high in head_profile]
    head = ring_surface('洗护瓶_低位前伸按泵', head_rings, [graphite], caps=(True, True))
    nozzle = cylinder('洗护瓶_泵口刀具', (0, -.0271, .188), .00165, .007, graphite, vertices=40)
    cut_mortise(head, nozzle)
    pipe = rod('洗护瓶_微斜吸液管', (.006, .002, .012), (0, 0, .172), .00175, liner)

    label = room_material('洗护瓶_石米哑光防水贴膜', (.68, .60, .49), .54)
    ink = room_material('洗护瓶_深褐耐水油墨', (.042, .025, .015), .46)
    bpy.context.view_layer.update()
    front = BVHTree.FromObject(bottle, bpy.context.evaluated_depsgraph_get())

    def front_y(x, z):
        hit, _, _, _ = front.ray_cast((x, -.060, z), (0, 1, 0), .052)
        if hit is None:
            raise ValueError('洗护标签超出瓶身')
        return hit.y

    width, height = .044, .066
    nx, nz = 12, 18
    points = []
    for j in range(nz + 1):
        z = .039 + height * j / nz
        for i in range(nx + 1):
            x = width * (i / nx - .5)
            points.append((x, front_y(x, z) - .00011, z))
    faces = []
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    film = mesh_object('洗护瓶_随形石米标签', points, faces, [label])
    uv = film.data.uv_layers.new(name='标签展开UV')
    for loop in film.data.loops:
        row, col = divmod(loop.vertex_index, nx + 1)
        uv.data[loop.index].uv = (col / nx, row / nz)
    marks = []
    for text, z, size in (('01', .088, .019), ('DAILY SHAMPOO', .069, .0048),
                          ('CEDAR + OAT', .061, .0048), ('300 mL', .047, .0047)):
        text_mesh = print_mark('洗护瓶_油墨 ' + text, text, (0, 0, z), size, ink)
        text_mesh.rotation_euler.x = pi / 2
        for vertex in text_mesh.data.vertices:
            x, local_y, _ = vertex.co
            vertex.co.z = -front_y(x, z + local_y) + .00017
        marks.append(text_mesh)
    return [bottle, liquid, collar, stem, head, pipe, film, *marks]



def comb():
    acetate = room_material('随身梳_蜂蜜色低透醋酸纤维', (0.26, 0.115, 0.048), 0.38)
    acetate.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 0.20
    spine_sections = ((-0.0855, 0.011, 0.0033, 0.0025), (-0.083, 0.011, 0.009, 0.0060),
                      (-0.078, 0.011, 0.012, 0.0070), (0.047, 0.011, 0.012, 0.0070),
                      (0.057, 0.009, 0.016, 0.0070), (0.072, 0.006, 0.021, 0.0070),
                      (0.082, 0.006, 0.018, 0.0068), (0.0855, 0.006, 0.0055, 0.0040))
    spine = [[(x, y + center, z + 0.0035) for y, z, x in rounded_rectangle(w, h, length, h * 0.43, 7)]
             for length, center, w, h in spine_sections]
    parts = [ring_surface('随身梳_连续梳背与加宽指托', spine, [acetate], caps=(True, True))]
    for index in range(29):
        x = -0.079 + index * 0.0048
        center = abs((x + 0.0115) / 0.0675)
        length = 0.0275 - 0.004 * center ** 4
        sections = ((0.0037, 0.0054, 0.008), (0.0034, 0.0047, 0.001),
                    (0.0027, 0.0031, -length / 2), (0.0019, 0.0024, -length + 0.0014),
                    (0.0011, 0.0016, -length))
        rings = [[(x + dx, y, dz + 0.0035) for dx, dz, y in rounded_rectangle(w, h, depth, min(w, h) * 0.43, 5)]
                 for w, h, depth in sections]
        parts.append(ring_surface('随身梳_抛光渐细梳齿', rings, [acetate], caps=(True, True)))
    return parts


def wide_comb():
    acetate = room_material('宽齿梳_透烟褐色醋酸纤维', (.059, .037, .024), .28)
    shader = acetate.node_tree.nodes['Principled BSDF']
    shader.inputs['IOR'].default_value = 1.47
    shader.inputs['Transmission Weight'].default_value = .16
    shader.inputs['Coat Weight'].default_value = .12
    outline = [Vector((-.080, .001))]

    def cubic(handle_in, handle_out, end, samples):
        outline.extend(interpolate_bezier(outline[-1], Vector(handle_in), Vector(handle_out),
                                          Vector(end), samples)[1:])

    # 梳齿和梳背同切一块板料。齿根圆弧给头发留出滑动和清洁空间。
    for index in range(16):
        x = -.070 + index * .00645
        reach = -.027 + .004 * ((index - 7.5) / 7.5) ** 2
        cubic((x - .0031, .001), (x - .0026, -.001), (x - .0024, -.005), 9)
        cubic((x - .0021, -.010), (x - .0016, reach + .005), (x - .0014, reach + .0016), 9)
        cubic((x - .0013, reach - .0004), (x + .0015, reach - .0005),
              (x + .0017, reach + .0015), 9)
        cubic((x + .0020, reach + .008), (x + .0023, -.009), (x + .0024, -.005), 9)
        cubic((x + .0026, -.001), (x + .0029, .001), (x + .00325, .001), 9)

    cubic((.037, .001), (.047, -.005), (.065, -.007), 15)
    cubic((.078, -.008), (.086, -.005), (.086, .005), 15)
    cubic((.086, .015), (.079, .019), (.064, .019), 15)
    cubic((.043, .019), (.035, .012), (.014, .012), 17)
    cubic((-.015, .012), (-.052, .013), (-.073, .014), 24)
    cubic((-.090, .015), (-.091, .001), (-.080, .001), 19)

    part = ring_surface('宽齿梳_一体裁切梳齿和拇指握区',
                        [[(x, y, z) for x, y in outline[:-1]] for z in (0, .006)],
                        [acetate], caps=(True, True))
    polish = part.modifiers.new('双面抛光圆边', 'BEVEL')
    polish.width = .0007
    polish.segments = 5
    polish.limit_method = 'ANGLE'
    polish.use_clamp_overlap = False
    normals = part.modifiers.new('板面法线', 'WEIGHTED_NORMAL')
    normals.keep_sharp = True
    return [part]


def position_wide_comb(scene):
    # 新梳从盆沿移到台面北角，给牙刷和盆口留出净空。
    offset = Vector((.12, .13, 0))
    scene.objects[COMB].location += offset
    scene.objects['bathroom-comb'].location += offset


def nail_clipper():
    metal = satin_steel(CLIPPER)
    seam = room_material('指甲剪_暗钢轴套', (0.12, 0.132, 0.12), 0.57, 0.70)
    spring = ((-0.026, 0.0009, 0.006), (-0.018, 0.0012, 0.0076),
                (0.005, 0.0020, 0.0082), (0.018, 0.0057, 0.0088), (0.025, 0.0076, 0.009))
    parts = []
    for upper in (False, True):
        rings = []
        for index, (y, z, width) in enumerate(spring):
            height = (0.003, 0.0042, 0.0095, 0.0108, 0.0112)[index] if upper else z
            outline = list(rounded_rectangle(width * 2, 0.0018, y, 0.0008, 8))
            rings.append([(x, y, height + depth) for x, depth, y in reversed(outline)])
        parts.append(ring_surface('指甲剪_上簧片弧刃' if upper else '指甲剪_下簧片弧刃', rings, [metal], caps=(True, True)))
    parts.extend((cylinder('指甲剪_前轴', (0, 0.019, 0.0085), 0.00275, 0.0138, seam, vertices=48),
                  rounded_box('指甲剪_翻转压柄', (0, -0.006, 0.0142), (0.014, 0.047, 0.0035), 0.0016, metal),
                  rod('指甲剪_后端固定销', (-0.006, -0.023, 0.002), (0.006, -0.023, 0.002), 0.0015, seam)))
    for i in range(7):
        parts.append(rounded_box('指甲剪_指腹防滑压纹', (0, -0.019 + 0.0021 * i, 0.0160),
                                 (0.0086, 0.00065, 0.00065), 0.00030, seam))
    return parts


def stamped_strip(name, sections, materials):
    rings = []
    corner_steps = 9
    curved_edge = any(bow for _, _, _, _, bow in sections)
    for y, width, low, high, bow in sections:
        radius = min(width * .28, (high - low) * .44)
        corners = list(rounded_rectangle(width, high - low, 0, radius, corner_steps))
        section = []
        for index, (x, z, _) in enumerate(corners):
            section.append((x, z))
            # 宽刃内收发生在两条长边上，直跨两个角会把刃线拉平。
            if curved_edge and index in (corner_steps - 1, 3 * corner_steps - 1):
                end_x = corners[index + 1][0]
                section.extend((x + (end_x - x) * t / 16, z) for t in range(1, 16))
        rings.append([(x, y + bow * (2 * x / width) ** 2, z + (low + high) / 2)
                      for x, z in reversed(section)])
    part = ring_surface(name, rings, materials, caps=(True, not curved_edge))
    if curved_edge:
        first_edge = (len(rings) - 3) * len(rings[0])
        for face in list(part.data.polygons)[first_edge:-1]:
            face.material_index = 1
        mesh = bmesh.new()
        mesh.from_mesh(part.data)
        mesh.verts.ensure_lookup_table()
        rim = [mesh.verts[index] for index in range(len(mesh.verts) - len(rings[-1]), len(mesh.verts))]
        bottom = sorted((vert for vert in rim if vert.co.z < (low + high) / 2), key=lambda vert: vert.co.x)
        top = sorted((vert for vert in rim if vert.co.z > (low + high) / 2), key=lambda vert: vert.co.x)
        # 逐横截面封住弯刃，避免非平面大面把内凹边三角化成折线。
        for a, b, c, d in zip(bottom, top, top[1:], bottom[1:]):
            mesh.faces.new((a, b, c, d)).material_index = 1
        mesh.to_mesh(part.data)
        mesh.free()
        part.data.update()
    # 拉丝沿簧片纵向，窄截面需要真实尺度的细纹。
    uv = part.data.uv_layers.active
    for face in part.data.polygons:
        for index in face.loop_indices:
            x, y, z = part.data.vertices[part.data.loops[index].vertex_index].co
            cross = z if abs(face.normal.x) > .70 else x
            uv.data[index].uv = (y / .024, cross / .004)
    return part


def slim_clipper():
    steel = satin_steel(CLIPPER, keep_existing=True)
    polish = room_material('指甲剪_窄幅精磨刃面', (.58, .57, .55), .19, 1.0)
    pin = room_material('指甲剪_钝化轴销', (.46, .45, .43), .24, 1.0)
    lower = (
        (-.0290, .0070, .0005, .0017, .0000), (-.0277, .0091, .0001, .0014, 0),
        (-.0240, .0105, 0, .00135, 0), (-.0150, .0113, 0, .00135, 0),
        (-.0020, .0115, .0002, .00155, 0), (.0130, .0123, .0006, .00195, 0),
        (.0210, .0139, .0011, .00245, .00015), (.0248, .0142, .00155, .0030, .00055),
        (.0264, .0141, .0024, .0043, .0011), (.0273, .0138, .00335, .00485, .00145),
        (.0280, .0132, .00445, .0051, .00155), (.02815, .0129, .00493, .00508, .00155),
    )
    upper = (
        (-.0288, .0070, .0016, .0028, 0), (-.0275, .0091, .0014, .0027, 0),
        (-.0230, .0106, .00135, .00275, 0), (-.0150, .0113, .0017, .00305, 0),
        (-.0020, .0115, .0030, .00435, 0), (.0130, .0121, .0054, .00675, 0),
        (.0210, .0138, .00665, .0080, .00015), (.0248, .0142, .00685, .0082, .00055),
        (.0264, .0141, .00665, .00810, .0011), (.0273, .0138, .00638, .0076, .00145),
        (.0280, .0132, .00629, .00693, .00155), (.02815, .0129, .00627, .00643, .00155),
    )
    # 尾部冲裁线连续转入长边，拇指从尾端滑上时没有平切棱角。
    tail = []
    for index in range(12):
        angle = (index + 1) * pi / 72
        y = -.0275 + .0058 * (1 - cos(angle))
        t = (y + .0275) / .0029
        tail.append((y, .0116 * sin(angle), .00583 - .00038 * t, .00690, 0))
    lever_profile = (
        *tail, (-.0244, .0103, .00545, .00690, 0), (-.0200, .0120, .00530, .00695, 0),
        (-.0110, .0132, .00570, .00735, 0), (.0010, .0128, .00655, .00820, 0),
        (.0120, .0122, .00800, .00965, 0), (.0170, .0118, .00838, .00992, 0),
        (.0206, .0115, .00822, .00978, 0), (.0222, .0110, .00810, .00959, 0),
        (.0232, .0090, .00818, .00945, 0),
    )
    lever = stamped_strip('指甲剪_收弧冲压拇指柄', lever_profile, [steel])
    cut_mortise(lever, rounded_box('指甲剪_前销穿口刀具', (0, .0197, .0091),
                                 (.0046, .0056, .009), .0007, steel))
    rim = lever.modifiers.new('冲孔和外缘光边', 'BEVEL')
    rim.width = .00012
    rim.segments = 3
    rim.limit_method = 'ANGLE'
    upper_arm = stamped_strip('指甲剪_上簧与内收弧刃', upper, [steel, polish])
    lower_arm = stamped_strip('指甲剪_下簧与内收弧刃', lower, [steel, polish])
    for arm in (upper_arm, lower_arm):
        bore = cylinder('指甲剪_轴销孔刀具', (0, .0197, .005), .00182, .013, steel, vertices=56)
        cut_mortise(arm, bore)
    shaft = cylinder('指甲剪_前方定位轴销', (0, .0197, .0059), .00176, .0100, pin, vertices=56)
    head = cylinder('指甲剪_翻柄保留肩', (0, .0197, .01043), .00250, .00075, pin, vertices=56)
    shoulder = cylinder('指甲剪_翻柄支承肩', (0, .0197, .00813), .00245, .00052, pin, vertices=56)
    tail_rivet = cylinder('指甲剪_尾部铆接点', (0, -.0247, .00151), .00137, .003, pin, vertices=48)
    return [lower_arm, upper_arm, lever, shaft, head, shoulder, tail_rivet]



def peeler():
    metal = satin_steel(PEELER)
    green = room_material('削皮器_灰绿色包胶手柄', (0.088, 0.19, 0.144), 0.54)
    alloy = room_material('削皮器_刃口镜面钢', (0.49, 0.51, 0.47), 0.22, 0.91)
    parts = [rounded_box('削皮器_防滑椭圆手柄', (0, -0.036, 0.010), (0.024, 0.096, 0.020), 0.009, green)]
    for side in (-1, 1):
        points = [(0, 0.001, 0.013), (side * 0.012, 0.016, 0.014), (side * 0.022, 0.031, 0.014),
                  (side * 0.025, 0.049, 0.016), (side * 0.022, 0.053, 0.016)]
        parts.append(tube('削皮器_Y形金属叉臂', points, 0.0031, metal, 16))
    pivot_y, pivot_z = 0.051, 0.016
    for side in (-1, 1):
        parts.append(rod('削皮器_切刃端部独立枢轴销', (side * 0.020, pivot_y, pivot_z),
                         (side * 0.024, pivot_y, pivot_z), 0.0017, metal))
        parts.append(rounded_box('削皮器_长形切刃与贯通出皮口', (0, pivot_y + side * 0.0043, pivot_z),
                                 (0.042, 0.0032, 0.0010), 0.00044, alloy))
        parts.append(rounded_box('削皮器_枢轴端桥', (side * 0.0202, pivot_y, pivot_z),
                                 (0.0032, 0.012, 0.0016), 0.00070, metal))
    return parts


def can_opener():
    steel = satin_steel(OPENER)
    polymer = room_material('开罐器_砂岩绿包胶', (0.13, 0.246, 0.18), 0.51)
    knob = room_material('开罐器_青黑旋钮', (0.055, 0.082, 0.067), 0.58)
    parts = []
    for side in (-1, 1):
        lever = rounded_box('开罐器_长臂钢芯', (side * 0.011, -0.024, 0.011), (0.015, 0.124, 0.008), 0.0037, steel)
        lever.rotation_euler.z = side * -0.15
        grip = rounded_box('开罐器_两条防滑握套', (side * 0.018, -0.051, 0.011), (0.021, 0.088, 0.022), 0.010, polymer)
        grip.rotation_euler.z = side * -0.15
        shoulder = rounded_box('开罐器_钢臂接轴肩', (side * 0.011, 0.033, 0.011), (0.027, 0.022, 0.006), 0.0028, steel)
        parts.extend((lever, grip, shoulder))
    parts.extend((cylinder('开罐器_合臂轴承', (0, 0.033, 0.013), 0.0085, 0.014, steel, vertices=64),
                  cylinder('开罐器_倾斜切割轮', (0.013, 0.050, 0.009), 0.0082, 0.0030, steel, vertices=64),
                  cylinder('开罐器_带齿牵引轮', (-0.001, 0.050, 0.005), 0.0078, 0.005, steel, vertices=64),
                  rod('开罐器_旋钮通轴', (-0.006, 0.046, 0.014), (-0.006, 0.046, 0.030), 0.0037, steel),
                  rounded_box('开罐器_大圆角双翼旋钮', (-0.006, 0.046, 0.030), (0.036, 0.013, 0.011), 0.0052, knob)))
    for i in range(24):
        a = tau * i / 24
        tooth = rounded_box('开罐器_牵引轮防滑齿', (-0.001 + 0.0078 * cos(a), 0.050 + 0.0078 * sin(a), 0.005),
                            (0.0016, 0.0011, 0.0044), 0.00046, steel)
        tooth.rotation_euler.z = a
        parts.append(tooth)
    return parts


def fan_head_profile(name, profile, material, *, closed=False):
    angles = [-tau * index / 144 for index in range(144)]
    rings = [[(radius * cos(a), depth, FAN_HEAD_Z + radius * sin(a)) for a in angles]
             for radius, depth in profile]
    return ring_surface(name, rings, [material], caps=(not closed, not closed), closed_rows=closed)


def pedestal_fan():
    chalk = room_material('落地扇_暖白细砂ABS', (.69, .65, .56), .39)
    mineral = room_material('落地扇_雾灰褐注塑护栅', (.32, .303, .264), .42)
    blade = room_material('落地扇_微透烟灰扇叶', (.27, .26, .228), .34)
    blade.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = .22
    foot = room_material('落地扇_深灰褐止滑橡胶', (.047, .042, .035), .74)
    cord_material = room_material('落地扇_暖灰柔性电缆', (.25, .228, .19), .58)
    head_z = FAN_HEAD_Z

    lower = ((.141, .004), (.152, .004), (.160, .006), (.166, .012), (.166, .016), (.162, .018))
    upper = ((.160, .0174), (.1665, .0183), (.169, .020), (.1688, .023), (.162, .026),
             (.147, .030), (.128, .033), (.102, .035), (.026, .035), (.023, .036))
    lower_pole = ((.019, .034), (.023, .036), (.023, .059), (.020, .13), (.0178, .55),
                  (.0177, .594), (.0171, .595))
    upper_pole = ((.0168, .5959, .029), (.0175, .597, .029), (.0174, .640, .029),
                  (.0170, .663, .033), (.0166, .684, .042), (.0162, .707, .054),
                  (.0159, .732, .065), (.0157, .760, .071), (.0155, .795, .073),
                  (.0150, .829, .073), (.0120, .835, .073))
    angles = [tau * index / 88 for index in range(88)]
    stem = ring_surface('落地扇_可分段上立柱',
                        [[(radius * cos(a), offset + radius * sin(a), z) for a in angles]
                         for radius, z, offset in upper_pole], [chalk], caps=(True, True))
    fixed = lathe('落地扇_收分下立柱', chalk, lower_pole, .034, .595)
    fixed.location.y = .029
    parts = [
        lathe('落地扇_沉底配重盘', mineral, lower, .004, .018),
        lathe('落地扇_薄盘暖白上壳', chalk, upper, .0174, .036),
        fixed, stem,
        cylinder('落地扇_内接立柱套口', (0, .029, .595), .0156, .048, chalk, vertices=72),
        rounded_box('落地扇_短背转颈', (0, .084, .845), (.034, .060, .048), .015, chalk),
        fan_head_profile('落地扇_连续收肩电机壳', ((.043, .037), (.047, .043), (.046, .058),
                         (.041, .070), (.040, .117), (.037, .129), (.032, .132)), chalk),
        fan_head_profile('落地扇_前置雾灰圆心', ((.027, -.061), (.033, -.059), (.035, -.056),
                         (.034, -.046), (.031, -.043)), mineral),
        rod('落地扇_五叶内轴', (0, -.036, head_z), (0, .044, head_z), .026, mineral),
    ]
    for direction in (-1, 1):
        offsets = ((.176, .018), (.179, .017), (.181, .019), (.182, .023),
                   (.182, .033), (.180, .036), (.176, .035), (.175, .031))
        profile = [(radius, direction * depth) for radius, depth in offsets]
        if direction < 0:
            profile.reverse()
        side = '前' if direction < 0 else '后'
        parts.append(fan_head_profile('落地扇_' + side + '罩浅环壳', profile, chalk, closed=True))
    for index in range(4):
        angle = tau * (index + .5) / 4
        parts.append(cylinder('落地扇_盘下防滑脚', (.132 * cos(angle), .132 * sin(angle), .0025),
                              .012, .005, foot, vertices=40))
    parts.append(fan_head_profile('落地扇_前后罩分件环',
                 [(.1748, -.020), (.1798, -.020), (.1798, .020), (.1748, .020)], mineral, closed=True))

    # 前后护栅沿同一方向轻弯，保留透气层次，同时减少正面交叉纹。
    for sign in (-1, 1):
        slats = []
        inner = .033 if sign < 0 else .044
        section = tuple(rounded_rectangle(.00145, .0038, 0, .00042, 3))[::-1]
        for index in range(104):
            angle = tau * index / 104
            rings = []
            for row in range(11):
                t = row / 10
                r = inner + (.178 - inner) * t
                a = angle + .23 * (1 - t) ** 1.4
                depth = sign * ((.048 if sign < 0 else .043) - (.021 if sign < 0 else .017) * t ** 1.9)
                rings.append([(r * cos(a + u / r), depth + v, head_z + r * sin(a + u / r))
                              for u, v, _ in section])
            slats.append(ring_surface('落地扇_注塑栅条', rings, [mineral], caps=(True, True)))
        side = '前' if sign < 0 else '后'
        parts.append(merge_meshes('落地扇_' + side + '罩导风护栅', slats))
    for index in range(5):
        vertices, faces = [], []
        for row in range(21):
            t = row / 20
            radius = .024 + .141 * t
            for col in range(13):
                u = col / 12 - 0.5
                a = tau * index / 5 + t * .47 + u * (.13 + .51 * sin(pi * t) ** .67)
                y = -.009 - .039 * u * sin(pi * t) - .006 * cos(pi * u) * sin(pi * t)
                vertices.append((radius * cos(a), y, head_z + radius * sin(a)))
                if row and col:
                    j = row * 13 + col
                    faces.append((j - 14, j - 13, j, j - 1))
        panel = mesh_object('落地扇_有厚度的压弯导流扇叶', vertices, faces, [blade])
        uv = panel.data.uv_layers.new(name='扇叶UV')
        for face in panel.data.polygons:
            face.use_smooth = True
            for loop in face.loop_indices:
                row, col = divmod(panel.data.loops[loop].vertex_index, 13)
                uv.data[loop].uv = (col / 12, row / 20)
        panel.modifiers.new('注塑叶片厚度', 'SOLIDIFY').thickness = 0.0021
        parts.append(panel)
    for x in (-.022, .022):
        parts.append(rounded_box('落地扇_底座低位触键', (x, -.084, .0354),
                                 (.029, .013, .0030), .0013, mineral))
    for i in range(4):
        parts.append(cylinder('落地扇_底座休眠透光点', ((i - 1.5) * .006, -.065, .0352),
                              .0008, .0011, mineral, vertices=24))
    cord = [(.012, .159, .010), (.017, .175, .005), (.019, .193, .0028)]
    for i in range(181):
        t = i / 180
        a = pi - 4 * tau * t
        radius = 0.055 - 0.030 * t
        cord.append((0.075 + radius * cos(a), 0.192 + radius * sin(a), 0.0028))
    cord.extend(((0.069, 0.192, 0.0032), (0.064, 0.201, 0.0062)))
    parts.append(tube('落地扇_收于底座背面的电源线', cord, 0.0026, cord_material, 12))
    parts.append(rounded_box('落地扇_两脚插头包胶外壳', (0.064, 0.207, 0.007), (0.027, 0.020, 0.014), 0.005, cord_material))
    prongs = room_material('落地扇_镀镍插片', (0.46, 0.48, 0.42), 0.35, 0.84)
    for x in (-0.0062, 0.0062):
        parts.append(rounded_box('落地扇_插头金属片', (0.064 + x, 0.209, 0.019),
                                 (0.0018, 0.0058, 0.012), 0.00055, prongs))
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'preparation-and-maintenance/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'grooming-and-ventilation/house.blend')
    parser.add_argument('--build-only', action='store_true')
    candidates = parser.add_mutually_exclusive_group()
    candidate_builds = {
        'fan': (FAN, pedestal_fan),
        'comb': (WIDE_COMB, wide_comb),
        'clipper': (SLIM_CLIPPER, slim_clipper),
        'bottle': (PUMP_BOTTLE, pump_bottle),
    }
    for name in candidate_builds:
        candidates.add_argument(f'--{name}-candidate', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    for name, (asset, build) in candidate_builds.items():
        directory = getattr(args, f'{name}_candidate')
        if directory is None:
            continue
        directory = directory.resolve()
        if directory.name != asset or directory.is_relative_to(LIBRARY):
            parser.error(f'请在正式库之外指定 {asset} 目录')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(asset, build(), (0, 0, 0)), directory)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    shelf = scene.objects['A215']
    tray_z = top_of(shelf, shelf.instance_collection.all_objects['淋浴架_排水托条'])
    basin_z = scene.objects['A156'].location.z
    cabinet = scene.objects['A186']
    counter_top = max(top_of(cabinet, part) for part in cabinet.instance_collection.all_objects if part.type == 'MESH')
    floor = scene.objects[BEDROOM_FLOOR]
    floor_top = max((floor.matrix_world @ Vector(corner)).z for corner in floor.bound_box)
    positions = (
        (SHAMPOO, shampoo_bottle, (4.53, 0.30, tray_z), pi,
         'bathroom-shampoo-bottle', (4.86, 0.94, 1.38), (4.58, 0.29, 1.13), 55),
        (COMB, comb, (4.34, 2.18, basin_z), -0.16,
         'bathroom-comb', (4.61, 2.05, 1.21), (4.34, 2.18, basin_z), 64),
        (CLIPPER, nail_clipper, (4.51, 1.558, basin_z), -0.36,
         'bathroom-nail-clipper', (4.76, 1.64, 1.10), (4.51, 1.558, basin_z + 0.005), 88),
        (PEELER, peeler, (9.19, 8.69, counter_top), 0.14,
         'kitchen-vegetable-peeler', (8.76, 8.64, 1.28), (9.19, 8.69, counter_top), 72),
        (OPENER, can_opener, (9.28, 9.12, counter_top), 0.58,
         'kitchen-manual-can-opener', (8.93, 9.09, 1.28), (9.28, 9.12, counter_top), 70),
        (FAN, pedestal_fan, (2.84, 3.36, floor_top), 0.20,
         'bedroom-pedestal-fan', (2.27, 2.01, 1.26), (2.84, 3.36, 0.63), 29),
    )
    for asset, build, center, rotation, name, eye, aim, lens in positions:
        place_new(asset, build(), center, rotation)
        scene_camera(scene, name, eye, aim, lens)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    if not args.build_only:
        for _, _, _, _, name, _, _, _ in positions:
            scene.camera = scene.objects[name]
            scene.render.filepath = str(RENDERS / f'{name}.png')
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
