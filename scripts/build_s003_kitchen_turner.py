"""制作白橡夹柄、连续钢芯和三孔弹性铲片。"""

from math import pi

import bpy

from build_s003_bookshelf_study import drill, white_oak_material
from build_s003_dining import rounded_rectangle
from build_s003_kitchen_utensil_rail import EYE_CENTER_SUFFIX
from build_s003_lived_in import ring_surface
from build_s003_living import cylinder, room_material

TURNER_CORE = "锅铲_冲制铲片与通芯_挂眼"
TURNER_GRIP = "锅铲_白橡分片柄"
TURNER_PIN = "锅铲_齐平贯通铆钉"
CENTER_X = .013
TURNER_SLOTS = ((-.0205, -.242, .036), (0, -.240, .043), (.0205, -.242, .036))
PIN_HEIGHTS = (-.113, -.051)


def turner(steel):
    steel = steel.copy()
    steel.name = "锅铲_沿柄拉丝弹簧钢"
    for node in steel.node_tree.nodes:
        if node.type == "NORMAL_MAP":
            node.inputs["Strength"].default_value = .085
    edge = room_material("锅铲_精磨工作边与铆钉", (.62, .60, .55), .245, 1)
    wood, _ = white_oak_material("锅铲_油饰实木白橡", "WoodUV")
    grip = ((-.150, .0140), (-.145, .0165), (-.137, .0190), (-.123, .0208),
            (-.104, .0210), (-.086, .0206), (-.069, .0201), (-.052, .0204),
            (-.038, .0215), (-.026, .0223), (-.021, .0216))
    panel = (
        (-.284, .0580, .0113, .00032), (-.2836, .0640, .0114, .00046),
        (-.2825, .0695, .0117, .00075), (-.280, .0750, .0119, .00125),
        (-.276, .0770, .0120, .00165), (-.269, .0770, .0120, .00165),
        (-.252, .0756, .0120, .00165), (-.234, .0732, .0120, .00165),
        (-.219, .0700, .0120, .00165), (-.211, .0656, .0120, .00165),
        (-.205, .0564, .0120, .00165), (-.200, .0450, .0120, .00165),
        (-.195, .0320, .0116, .00175), (-.190, .0216, .0106, .00202),
        (-.184, .0152, .0085, .00225), (-.178, .0120, .0060, .00235),
        (-.169, .0105, .0025, .00242), (-.160, .0117, .0003, .00243),
    )
    tip = ((-.014, .020, 0, .0024), (-.006, .023, 0, .0024), (.001, .024, 0, .0024),
           (.006, .0223, 0, .0024), (.010, .0184, 0, .00235),
           (.0126, .0125, 0, .00225), (.014, .0048, 0, .0018))
    sections = [*panel, *((z, width, 0, .0024) for z, width in grip), *tip]
    steps = 5
    rings = [[(CENTER_X + x, cy + y, z)
              for x, y, z in rounded_rectangle(width, depth, z, min(.00026, depth * .36), steps)]
             for z, width, cy, depth in sections]
    core = ring_surface(TURNER_CORE, rings, [steel, edge], caps=(True, True))
    for face in core.data.polygons:
        if face.index < 4 * steps * 3 or face.index == len(core.data.polygons) - 2:
            face.material_index = 1
    cutters = []
    for x, z, length in TURNER_SLOTS:
        slot = [[(CENTER_X + x + u, y, z + v)
                 for u, v, y in rounded_rectangle(.0078, length, depth, .00382, 16)]
                for depth in (.025, .000)]
        cutters.append(ring_surface("锅铲_胶囊槽模具", slot, [steel], caps=(True, True)))
    bpy.ops.object.select_all(action="DESELECT")
    for cutter in cutters:
        cutter.select_set(True)
    bpy.context.view_layer.objects.active = cutters[0]
    bpy.ops.object.join()
    cutter = cutters[0]
    boolean = core.modifiers.new("三条排液贯通槽", "BOOLEAN")
    boolean.object = cutter
    bpy.context.view_layer.objects.active = core
    bpy.ops.object.modifier_apply(modifier=boolean.name)
    bpy.data.objects.remove(cutter, do_unlink=True)
    pin_holes = [((CENTER_X, 0, z), .00255, .030) for z in PIN_HEIGHTS]
    drill(core, [*pin_holes, ((CENTER_X, 0, 0), .0073, .028)], (pi / 2, 0, 0), steel, sides=64)
    # 槽周平板保持平面法线，避免穿孔三角化把槽壁高光带进工作面。
    for face in core.data.polygons:
        if -.276 < face.center.z < -.200 and abs(face.normal.y) > .98:
            face.use_smooth = False
    bevel = core.modifiers.new("机加工孔口去锐", "BEVEL")
    bevel.width = .00016
    bevel.segments = 3
    bevel.angle_limit = pi / 4
    uv = core.data.uv_layers.active
    for loop in core.data.loops:
        x, y, z = core.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = ((z + .284) / .25, .5 + (x - CENTER_X + y * .35) / .095)

    outline = [(side * width / 2, z) for side in (-1, 1)
               for z, width in (grip if side == -1 else reversed(grip))]
    scales = []
    for side in (-1, 1):
        profiles = ((.0012, 0), (.0026, 0), (.0053, .045), (.0078, .15), (.0088, .38))
        profile = profiles if side == 1 else reversed(profiles)
        wood_rings = [[(CENTER_X + x * (1 - inset), side * y, z + (-.084 - z) * inset * .22)
                       for x, z in outline] for y, inset in profile]
        scale = ring_surface(TURNER_GRIP + ("_背" if side == 1 else "_正"), wood_rings, [wood],
                             caps=(True, True))
        drill(scale, pin_holes, (pi / 2, 0, 0), wood, sides=64)
        uv = scale.data.uv_layers.active
        uv.name = "WoodUV"
        for loop in scale.data.loops:
            x, y, z = scale.data.vertices[loop.vertex_index].co
            uv.data[loop.index].uv = (.37 + (x - CENTER_X + .4 * y) / .12, .49 + (z + .083) / .25)
        scales.append(scale)
    pins = [cylinder(TURNER_PIN, (CENTER_X, 0, z), .00255, .0176, edge, vertices=64)
            for z in PIN_HEIGHTS]
    for pin in pins:
        pin.rotation_euler.x = pi / 2
        pin.data.name = pin.name
        pin.modifiers["触边倒圆"].width = .00013
    marker = bpy.data.objects.new(f"锅铲{EYE_CENTER_SUFFIX}", None)
    marker.empty_display_size = .008
    bpy.context.scene.collection.objects.link(marker)
    marker.location.x = CENTER_X
    bpy.context.view_layer.update()
    return [core, *scales, *pins, marker]
