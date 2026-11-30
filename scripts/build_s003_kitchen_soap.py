"""制作 A128 灰绿釉补充式洗涤剂瓶及独立压泵。"""

from math import cos, sin, tau

import bpy

from build_s003_cooking_station import satin_steel
from build_s003_kitchen_everyday import tube
from build_s003_lived_in import ring_surface
from build_s003_living import room_material
from build_s003_reusable_openings import cut_mortise, parent_parts


SOAP = "A128"
SERVICE = "洗涤剂瓶_可取出补充泵总成"
PRESS = "洗涤剂瓶_按压滑轴"
STROKE = .008
OUTLET_X = .030
NECK_TOP = .1405
THREAD_PITCH = .0030


def turned(name, profile, materials, *, solid=False, x=0, sides=96):
    angles = [tau * i / sides for i in range(sides)]
    rows = [[(x + r * cos(a), r * sin(a), z) for a in angles] for r, z in profile]
    return ring_surface(name, rows, materials, caps=(solid, solid), closed_rows=not solid)


def ceramic_body(glaze, clay):
    profile = (
        (.025, .0024), (.0278, .0024), (.0287, .0018), (.0289, .0004), (.0295, 0),
        (.0322, 0), (.0331, .0006), (.0336, .0016), (.0352, .0022),
        (.0370, .0038), (.0381, .0060), (.0387, .0091), (.0390, .0140),
        (.0390, .084), (.0388, .094), (.0383, .101), (.0372, .107),
        (.0357, .1118), (.0337, .116), (.0309, .120), (.0271, .124),
        (.0228, .1273), (.0180, .1305), (.0145, .1327), (.0130, .1345),
        (.0127, .1360), (.0127, .1386), (.0123, .1391), (.0110, .1391),
        (.0107, .1385), (.0108, .1351), (.013, .1306), (.0197, .126),
        (.0255, .1215), (.0302, .116), (.0331, .1108), (.0344, .1044),
        (.035, .094), (.0350, .021), (.0347, .015), (.0338, .011),
        (.0313, .0088), (.0275, .0084),
    )
    body = turned("洗涤剂瓶_圆肩中空灰绿釉炻器", profile, [glaze, clay], solid=True, sides=144)
    for face in body.data.polygons:
        face.material_index = int(face.center.z < .0017)
    return body


def thread(name, material, radius, z, rib):
    angles = [tau * i / 72 for i in range(109)]
    path = [(radius * cos(a), radius * sin(a), z + THREAD_PITCH * a / tau)
            for a in angles]
    return tube(name, path, rib, material, 12)


def button(steel, polymer):
    # 按压面在泵轴附近最宽，末端下弯，把出液孔收在短嘴内。
    sections = (
        (-.0143, .1644, .00015, .00012), (-.0142, .1644, .0015, .0010),
        (-.014, .1644, .0026, .0018), (-.013, .1644, .0058, .0035),
        (-.011, .1645, .0087, .0046), (-.006, .1646, .0101, .0054),
        (.001, .1644, .0108, .0056), (.009, .1641, .0106, .0054),
        (.019, .1634, .0097, .0053), (.026, .1624, .0086, .0053),
        (.031, .1618, .0078, .0054), (.035, .1616, .0064, .0045),
        (.037, .1617, .0041, .0031), (.0377, .1618, .0020, .0017),
        (.0379, .1618, .0010, .0009), (.0380, .1618, .00013, .00012),
    )
    angles = [tau * i / 72 for i in range(72)]
    rows = [[(x, width * cos(a), z + depth * sin(a)) for a in angles] for x, z, width, depth in sections]
    handle = ring_surface("洗涤剂瓶_成形拉丝按压头", rows, [steel], caps=(True, True))
    bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=.00345, depth=.019,
                                         location=(OUTLET_X, 0, .155))
    cutter = bpy.context.object
    cutter.data.materials.append(steel)
    cut_mortise(handle, cutter)
    tip = turned("洗涤剂瓶_带贯通孔的齐平聚合物出液芯",
                 ((.0017, .1567), (.0031, .1567), (.00340, .157), (.00340, .1606),
                  (.0031, .1610), (.00135, .1610), (.00135, .1574)), [polymer], x=OUTLET_X, sides=72)
    stem = turned("洗涤剂瓶_金属空心导向柱",
                  ((.0028, .135), (.0048, .135), (.00525, .136), (.00525, .1598),
                   (.0048, .161), (.0028, .161)), [steel])
    return [handle, tip, stem]


def dispenser():
    steel = satin_steel(SOAP, keep_existing=True)
    for node in steel.node_tree.nodes:
        if node.type == "NORMAL_MAP":
            node.inputs["Strength"].default_value = .12
    glaze = room_material("洗涤剂瓶_均匀灰绿炻器釉", (.169, .231, .174), .253)
    shader = glaze.node_tree.nodes["Principled BSDF"]
    shader.inputs["Coat Weight"].default_value = .28
    shader.inputs["Coat Roughness"].default_value = .22
    clay = room_material("洗涤剂瓶_底足无釉胎土", (.465, .409, .326), .61)
    polymer = room_material("洗涤剂瓶_深灰聚合物泵芯", (.073, .084, .077), .46)
    silicone = room_material("洗涤剂瓶_压缩密封圈", (.053, .060, .056), .64)
    hose = room_material("洗涤剂瓶_自然色聚乙烯吸管", (.59, .63, .54), .35)
    body = ceramic_body(glaze, clay)
    adapter = turned("洗涤剂瓶_粘接旋口套",
                     ((.01435, .1328), (.0148, .1328), (.0155, .1333), (.0155, .1400),
                      (.01495, NECK_TOP), (.0109, NECK_TOP), (.0109, .1391), (.01272, .1391),
                      (.01272, .1360), (.01306, .1345)), [polymer])
    external_thread = thread("洗涤剂瓶_旋口外螺纹", polymer, .01552, .1348, .00054)
    collar = turned("洗涤剂瓶_开口薄壁拉丝泵盖",
                    ((.0169, .1319), (.0177, .1319), (.0180, .1323), (.0180, .1437),
                     (.0176, .1450), (.0166, .1458), (.0060, .1458), (.0058, .14545),
                     (.0058, .14425), (.0103, .1435), (.0162, .1424), (.0162, .1321)), [steel])
    liner = thread("洗涤剂瓶_泵盖内螺纹", polymer, .01615, .1363, .00050)
    seal = turned("洗涤剂瓶_瓶口压紧封圈",
                  ((.0103, NECK_TOP), (.0152, NECK_TOP), (.01555, .1409), (.01555, .1421),
                   (.0152, .14245), (.0103, .14245)), [silicone])
    pump = turned("洗涤剂瓶_替换式泵筒",
                  ((.0022, .107), (.00465, .107), (.0052, .109), (.0073, .112),
                   (.0084, .115), (.0084, .1417), (.0077, .1434), (.0056, .1443),
                   (.0056, .1270), (.0037, .1250), (.0022, .1125)), [polymer])
    # 管底斜切给液体留入口，内外壁在两端闭合。
    rows = ((.0065, .014, .0030, .35), (.0061, .027, .0030, 0),
            (.0037, .052, .0030, 0), (.0011, .082, .0030, 0), (0, .111, .0030, 0))
    inner = [(x, z, r - .00065, cut) for x, z, r, cut in reversed(rows)]
    angles = [tau * i / 40 for i in range(40)]
    rings = [[(x + radius * cos(a), radius * sin(a), z + cut * radius * cos(a))
              for a in angles] for x, z, radius, cut in (*rows, *inner)]
    dip = ring_surface("洗涤剂瓶_斜切中空吸管", rings, [hose], closed_rows=True)
    press_parts = button(steel, polymer)
    press = bpy.data.objects.new(PRESS, None)
    service = bpy.data.objects.new(SERVICE, None)
    for axis in (press, service):
        axis.empty_display_size = .022
        bpy.context.scene.collection.objects.link(axis)
    parent_parts(press, press_parts)
    service_parts = [collar, liner, seal, pump, dip, press]
    parent_parts(service, service_parts)
    return [body, adapter, external_thread, service, *service_parts, *press_parts]
