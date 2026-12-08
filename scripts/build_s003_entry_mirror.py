"""制造斜接实木、背银浮法玻璃和暗挂件组成的玄关镜。"""

from math import pi

import bpy

from build_a019_study import rounded_box
from build_s003_bookshelf_study import board, drill, white_oak_material
from build_s003_dining import rounded_rectangle
from build_s003_entry_memo import mitred_wood_frame
from build_s003_lived_in import ring_surface
from build_s003_living import cylinder, room_material
from build_s003_reusable_openings import cut_mortise
from build_s003_sink_tap import turning


MIRROR = "A155"
WIDTH, HEIGHT = .394, .758
GLASS_W, GLASS_H = .3592, .7232
GLASS_FACE, GLASS_GAUGE = -.0284, .004
GLASS = "玄关挂镜_4毫米低铁浮法玻璃"
SILVER = "玄关挂镜_连续背银面"
BACK = "玄关挂镜_背漆保护层"
PANEL = "玄关挂镜_可拆防潮背板"
WALL_RAIL, HANG_RAIL = "玄关挂镜_铝合金墙轨", "玄关挂镜_铝合金镜背承重挂轨"
BRIDGE = "玄关挂镜_挂轨白橡内横梁"
DOWEL = "玄关挂镜_内横梁盲榫"
SCREW = "玄关挂镜_挂轨沉头紧固件"
PAD = "玄关挂镜_深色贴墙缓冲垫"
PAD_X, PAD_Z = .192, .322
POST_INSIDE = WIDTH / 2 - .0098
PIN_Z = (.258, .289)
SCREW_X, SCREW_Z = (-.109, -.036, .036, .109), .2842


def pane(name, width, height, profile, material, *, corner_steps=12):
    rows = [[(x, y, z) for x, z, y in reversed(list(
             rounded_rectangle(width - 2 * setback, height - 2 * setback, front, radius, corner_steps)))]
            for front, setback, radius in profile]
    part = ring_surface(name, rows, [material], caps=(True, True))
    uv = part.data.uv_layers.active
    for face in part.data.polygons:
        for loop in face.loop_indices:
            x, y, z = part.data.vertices[part.data.loops[loop].vertex_index].co
            uv.data[loop].uv = (.5 + (x + .1 * y) / width, .5 + (z + .1 * y) / height)
    return part


def glazing():
    glass = room_material("玄关挂镜_低铁玻璃抛光面", (.996, .999, .994), .006)
    shader = glass.node_tree.nodes["Principled BSDF"]
    shader.inputs["Transmission Weight"].default_value = 1
    shader.inputs["IOR"].default_value = 1.52
    silver = room_material("玄关挂镜_均匀背银", (.955, .952, .930), .012, 1)
    paint = room_material("玄关挂镜_背面防护涂层", (.049, .070, .061), .59)
    gasket = room_material("玄关挂镜_弹性隔离条", (.028, .026, .023), .68)
    substrate = room_material("玄关挂镜_黑棕硬质背板", (.058, .039, .028), .88)
    clips = room_material("玄关挂镜_压板钢卡", (.27, .26, .24), .39, 1)
    back = GLASS_FACE + GLASS_GAUGE
    parts = [pane(GLASS, GLASS_W, GLASS_H,
                  ((GLASS_FACE, .00046, .0022), (GLASS_FACE + .00042, 0, .0026),
                   (back - .00040, 0, .0026), (back, .00046, .0022)), glass),
             pane(SILVER, GLASS_W - .0018, GLASS_H - .0018, ((back + .000012, 0, .0019),
                   (back + .00009, 0, .0019)), silver),
             pane(BACK, GLASS_W - .0018, GLASS_H - .0018, ((back + .00011, 0, .0019),
                   (back + .00032, 0, .0019)), paint),
             pane(PANEL, WIDTH - .021, HEIGHT - .021,
                  ((-.0203, .00015, .004), (-.02015, 0, .00415), (-.01823, 0, .00415),
                   (-.01808, .00015, .004)), substrate)]
    for x in (-1, 1):
        for z in (-1, 1):
            parts.append(rounded_box("玄关挂镜_镜边弹性承托垫", (x * .147, -.02217, z * .3565),
                                     (.045, .00376, .0088), .00042, gasket))
        for z in (-.245, 0, .155):
            parts.append(rounded_box("玄关挂镜_背板压卡", (x * .1865, -.01797, z),
                                     (.011, .00030, .009), .00011, clips))
    return parts


def mount(wood, stiles):
    metal = room_material("玄关挂镜_暗挂阳极铝", (.46, .45, .41), .33, 1)
    steel = room_material("玄关挂镜_发黑紧固件", (.12, .115, .10), .42, 1)
    rubber = room_material("玄关挂镜_贴墙弹性垫", (.028, .026, .023), .68)
    sections = ((WALL_RAIL, ((-.003, .249), (0, .249), (0, .279), (-.003, .279),
                             (-.009, .273), (-.009, .269), (-.003, .269))),
                (HANG_RAIL, ((-.0099, .270), (-.0099, .2722), (-.0037, .27840),
                             (-.0037, .288), (-.012, .288), (-.012, .270))))
    bridge = board(BRIDGE, (0, -.015, .273), (2 * (POST_INSIDE - .0001), .006, .046), wood, 0, .24)
    bridge.modifiers[0].width = .00055
    parts = [bridge]
    # 盲榫跨过装配缝，横梁的载荷传入两根竖框。
    for side, stile in zip((1, -1), stiles):
        drill(stile, [((side * (POST_INSIDE + .003), -.015, z), .00204, .0098) for z in PIN_Z],
              (0, pi / 2, 0), wood, sides=32)
        drill(stile, [((side * PAD_X, .0004, z * PAD_Z), .00380, .0044) for z in (-1, 1)],
              (pi / 2, 0, 0), wood, sides=40)
        for z in PIN_Z:
            dowel = cylinder(DOWEL, (side * POST_INSIDE, -.015, z), .00198, .014, wood, vertices=32)
            dowel.rotation_euler.y = pi / 2
            parts.append(dowel)
        for z in (-1, 1):
            pad = cylinder(PAD, (side * PAD_X, -.00088, z * PAD_Z), .00372, .00176, rubber, vertices=48)
            pad.rotation_euler.x = pi / 2
            parts.append(pad)
    drill(bridge, [((side * (POST_INSIDE - .003), -.015, z), .00204, .0098)
                   for side in (-1, 1) for z in PIN_Z], (0, pi / 2, 0), wood, sides=32)
    drill(bridge, [((x, -.0129, SCREW_Z), .00145, .0078) for x in SCREW_X],
          (pi / 2, 0, 0), wood, sides=32)
    for name, profile in sections:
        rail = ring_surface(name, [[(x, y, z) for y, z in profile] for x in (-.132, .132)],
                            [metal], caps=(True, True))
        if name == WALL_RAIL:
            drill(rail, [((x, -.0015, .259), .00235, .006) for x in (-.10, 0, .10)],
                  (pi / 2, 0, 0), metal, sides=40)
        else:
            for x in SCREW_X:
                opening = turning("镜轨沉头刀具", ((.0029, -.001), (.0029, .00023),
                                  (.00166, .00168), (.00166, .009)), metal, sides=48, solid=True)
                screw = turning(SCREW, ((.00276, .00012), (.00282, .00028),
                                (.00158, .00174), (.00158, .0089), (.00012, .0101)), steel, sides=48, solid=True)
                for part in (opening, screw):
                    part.location = (x, -.0037, SCREW_Z)
                    part.rotation_euler.x = pi / 2
                cut_mortise(rail, opening)
                slot = rounded_box("沉头紧固件一字槽刀具", (x, -.00380, SCREW_Z),
                                   (.0043, .00084, .00064), .00010, steel)
                cut_mortise(screw, slot)
                parts.append(screw)
        for face in rail.data.polygons:
            face.use_smooth = False
        parts.append(rail)
    return parts


def mirror():
    wood, _ = white_oak_material("玄关挂镜_白橡哑光硬蜡油", "WoodUV")
    section = ((0, 0), (-.0318, 0), (-.0336, .00145), (-.0336, .0155),
               (-.03260, .0171), (-.02870, .01925), (-.02862, .0169),
               (-.0204, .0169), (-.0204, .0098), (0, .0098))
    frame = mitred_wood_frame("玄关挂镜", WIDTH, HEIGHT, section, wood)
    bpy.context.view_layer.update()
    parts = [*frame, *glazing(), *mount(wood, frame[1::2])]
    bpy.context.view_layer.update()
    return parts
