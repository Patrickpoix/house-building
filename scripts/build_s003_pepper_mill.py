"""制作有补料仓和实体齿组的手转白橡胡椒研磨器。"""

from math import cos, sin, tau

import bpy

from build_s003_bookshelf_study import white_oak_material
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_soap import turned
from build_s003_lived_in import ring_surface
from build_s003_living import cylinder, room_material
from build_s003_reusable_openings import cut_mortise, parent_parts


BODY, CAP = "胡椒研磨器_中空白橡主体", "胡椒研磨器_导向轴套木帽"
DRIVE, REFILL, ADJUST = "胡椒研磨器_连续转动轴", "胡椒研磨器_提帽补料轴", "胡椒研磨器_可移除调节钮轴"
RING, CONE = "胡椒研磨器_固定磨齿环", "胡椒研磨器_螺旋活动磨锥"
SHAFT = "胡椒研磨器_方截面不锈钢传动轴"
NECK, TOP = .127, .167
RING_TEETH, CONE_TEETH = 18, 12


def turned_wood():
    wood, _ = white_oak_material("胡椒研磨器_轴向白橡油饰", "WoodUV")
    shader = wood.node_tree.nodes["Principled BSDF"]
    shader.inputs["Coat Weight"].default_value = .11
    shader.inputs["Coat Roughness"].default_value = .36
    next(node for node in wood.node_tree.nodes if node.type == "NORMAL_MAP").inputs["Strength"].default_value = .27
    vessel = (
        (.0180, .0022), (.0211, .0022), (.0225, .0014), (.0234, .0004),
        (.0243, 0), (.0263, 0), (.0271, .0006), (.0278, .0019), (.0283, .0045),
        (.0285, .0092), (.0285, .018), (.0281, .033), (.0273, .043), (.0259, .055),
        (.0244, .068), (.0234, .079), (.02265, .090), (.02245, .101),
        (.02265, .112), (.0236, .121), (.02406, .1237), (.02407, .1251),
        (.0239, .1260), (.0234, .1266), (.0221, NECK), (.0158, NECK),
        (.0148, .1265), (.0144, .1259), (.0144, .1220), (.0141, .1212),
        (.0136, .1201), (.0134, .1160), (.01345, .1010), (.0138, .0760),
        (.0148, .0520), (.0158, .0380), (.01685, .0270),
        (.0172, .023), (.0172, .0143), (.0178, .0131), (.0180, .009),
    )
    head = (
        (.00308, .1177), (.01075, .1177), (.0118, .1180), (.01234, .1191),
        (.01256, .1209), (.01262, .12696), (.01275, .12725), (.0136, .12755), (.0219, .12755),
        (.0233, .1281), (.0242, .1290), (.02495, .1308), (.0256, .1338),
        (.02605, .1377), (.0262, .1420), (.02597, .1470), (.02538, .15155),
        (.0244, .1547), (.0232, .15645), (.0215, .1579), (.0188, .1590),
        (.0142, .15962), (.0085, .1600), (.00345, .1600), (.00308, .1597),
    )
    parts = [turned(BODY, vessel, [wood], sides=144), turned(CAP, head, [wood], sides=144)]
    for part in parts:
        mesh = part.data
        uv = mesh.uv_layers.active
        uv.name = "WoodUV"
        for face in mesh.polygons:
            flat = (face.center.z < .007 and face.normal.z < -.40
                    or face.normal.z > .75 and (face.center.z > .154 or (part.name == BODY and face.center.z > .126)))
            for index in face.loop_indices:
                vertex = mesh.vertices[mesh.loops[index].vertex_index].co
                if flat:
                    uv.data[index].uv = (.53 + vertex.y / .16, .30 + vertex.x / .16)
                else:
                    uv.data[index].uv = (uv.data[index].uv.x, .24 + vertex.z / .34)
    return parts


def fluted(name, profile, surface, teeth, *, solid=False):
    # 截面分出缓斜进料面和短陡切面，齿槽随高度扭转。
    phases = (0, .13, .31, .62, .83, .93)
    relief = (.94, 1, .87, .24, .04, .34)
    rings = []
    for radius, z, depth, twist in profile:
        ring = []
        for index in range(teeth):
            for a, h in zip(phases, relief, strict=True):
                angle = tau * (index + a + twist) / teeth
                r = radius + depth * h
                ring.append((r * cos(angle), r * sin(angle), z))
        rings.append(ring)
    part = ring_surface(name, rings, [surface], caps=(solid, solid), closed_rows=not solid)
    bevel = part.modifiers.new("磨齿刃口倒圆", "BEVEL")
    bevel.width, bevel.segments = .00008, 2
    return part


def mechanism(steel):
    burr = room_material("胡椒研磨器_细喷砂硬化不锈钢齿", (.39, .40, .40), .31, 1)
    bushing = room_material("胡椒研磨器_深灰聚甲醛导向环", (.093, .087, .079), .44)
    stationary = fluted(RING,
                        ((.01155, .0042, 0, 0), (.01775, .0042, 0, 0), (.01788, .00465, 0, 0),
                         (.01788, .0116, 0, 0), (.01713, .0148, 0, 0), (.01713, .0223, 0, 0),
                         (.01645, .0241, 0, 0), (.01470, .0241, -.00064, .30),
                         (.01440, .0230, -.0011, .27), (.01380, .0190, -.0014, .22),
                         (.01285, .0121, -.00115, .14), (.01240, .0070, -.00099, .04),
                         (.01213, .0050, -.00035, 0)), burr, RING_TEETH)
    rotor = fluted(CONE, ((.0040, .0045, 0, 0), (.00840, .0045, 0, 0), (.00928, .00525, .00083, 0),
                         (.00955, .0069, .00094, .10), (.00895, .0113, .00122, .26),
                         (.0074, .0161, .00168, .52), (.00572, .0208, .00118, .76),
                         (.00425, .0219, .00035, .89)), burr, CONE_TEETH, solid=True)
    collar = turned("胡椒研磨器_可更换颈圈",
                    ((.01276, .1221), (.01434, .1221), (.01435, .12628),
                     (.01423, .12685), (.01290, .12685), (.01276, .12649)), [bushing])
    stem = cylinder(SHAFT, (0, 0, .0841), .002828, .1502, steel, vertices=4)
    stem.rotation_euler.z = tau / 8
    tip = cylinder("胡椒研磨器_调节钮螺纹根部", (0, 0, .16105), .00179, .0091, steel, vertices=48)
    screw_pitch = .00058
    angles = [tau * i / 42 for i in range(421)]
    thread = tube("胡椒研磨器_调节端外螺纹",
                  ((.00184 * cos(a), .00184 * sin(a), .15965 + screw_pitch * a / tau) for a in angles),
                  .00014, steel, sides=8)
    key = turned("胡椒研磨器_压入木帽方孔键套",
                 ((.0018, .1191), (.0059, .1191), (.0062, .11945), (.0062, .1257),
                  (.0059, .1261), (.0018, .1261)), [steel], solid=True, sides=64)
    bpy.ops.mesh.primitive_cube_add(size=.00414, location=(0, 0, .1226))
    cutter = bpy.context.object
    cutter.data.materials.append(steel)
    cutter.scale.z = 2.65
    cut_mortise(key, cutter)
    knob = fluted("胡椒研磨器_滚花钢质粗细调整钮",
                  ((.00160, .16625, 0, 0), (.00206, .16625, 0, 0), (.00206, .16045, 0, 0),
                   (.00212, .16018, 0, 0), (.00620, .16018, 0, 0), (.00722, .16065, .00028, 0),
                   (.00742, .1613, .00040, 0), (.00742, .1652, .00040, 0),
                   (.00728, .16622, .00020, 0), (.00675, .16676, 0, 0),
                   (.00590, TOP, 0, 0), (.00137, TOP, 0, 0)), steel, 32, solid=True)
    flange = turned("胡椒研磨器_磨座承载法兰",
                    ((.01792, .00144), (.0218, .00144), (.02216, .00165), (.02232, .00203),
                     (.02232, .0048), (.0220, .0052), (.01780, .0052), (.01780, .00413),
                     (.01791, .0039)), [steel])
    fasteners = []
    for side in (-1, 1):
        x = side * .02015
        # 螺钉头朝向底出料口，锥座压入法兰，槽面不越过木足。
        bore = turned("磨座沉头孔刀具", ((.00160, .0008), (.00160, .00145), (.00088, .00231),
                                                (.00088, .00552)), [steel], solid=True, sides=64)
        bore.location.x = x
        cut_mortise(flange, bore)
        screw = turned("胡椒研磨器_磨座一字沉头螺钉",
                       ((.00143, .00157), (.00149, .00163), (.00082, .00232),
                        (.00082, .00685)), [steel], solid=True, sides=64)
        screw.location.x = x
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0, .00149))
        slot = bpy.context.object
        slot.data.materials.append(steel)
        slot.scale = (.0032, .00050, .00063)
        slot.rotation_euler.z = tau * side / 12
        cut_mortise(screw, slot)
        fasteners.append(screw)
    for face in flange.data.polygons:
        if abs(face.center.z - .00144) < .00001 and abs(face.normal.z) > .999:
            face.use_smooth = False
    return (stationary, collar, flange, *fasteners), (rotor, stem, tip, thread), key, knob


def grinder(metal):
    body, cap = turned_wood()
    fixed, spin, key, knob = mechanism(metal)
    axes = [bpy.data.objects.new(name, None) for name in (DRIVE, REFILL, ADJUST)]
    for axis in axes:
        axis.location.z = NECK
        axis.empty_display_size = .022
        bpy.context.scene.collection.objects.link(axis)
    drive, refill, adjust = axes
    parent_parts(refill, [cap, key])
    parent_parts(adjust, [knob])
    parent_parts(drive, [refill, adjust, *spin])
    return [body, *axes, cap, key, knob, *fixed, *spin]
