"""台上高弯混水龙头及其石英台面安装孔。"""

from math import cos, hypot, pi, sin, sqrt, tau

import bpy
from mathutils import Vector

from build_a019_study import rounded_box
from build_s003_bookshelf_study import drill
from build_s003_cooking_station import satin_steel
from build_s003_kitchen_everyday import tube
from build_s003_lived_in import ring_surface
from build_s003_living import cylinder, room_material
from build_s003_reusable_openings import parent_parts
from build_s003_sink_basin import WORKTOP_THICKNESS


TAP = "A124"
SWIVEL = "龙头_弯管回转轴"
LEVER = "龙头_混水拨杆轴"
SPOUT_REACH = .192
OUTLET_Z = .205
MOUNT_HOLE_RADIUS = .0175
SWIVEL_ANGLE = 60
LEVER_ANGLE = 32


def turning(name, profile, material, *, origin=(0, 0, 0), axis="Z", sides=80, hex_outer=False, solid=False):
    angles = [tau * i / sides for i in range(sides)]
    x, y, z = origin
    if axis == "X":
        rings = [[(x + height, y + radius * cos(a), z + radius * sin(a)) for a in angles]
                 for radius, height in profile]
    else:
        rings = []
        for radius, height in profile:
            radii = ([radius * cos(pi / 6) / cos(a % (pi / 3) - pi / 6) for a in angles]
                     if hex_outer and radius > .020 else [radius] * sides)
            rings.append([(x + r * cos(a), y + r * sin(a), z + height) for r, a in zip(radii, angles, strict=True)])
    return ring_surface(name, rings, [material], caps=(solid, solid), closed_rows=not solid)


def hollow_spout(metal):
    radius, spring = SPOUT_REACH / 2, .237
    path = [(0, .120, 0), (0, .125, 0), (0, spring, 0)]
    path.extend((-radius + radius * cos(a), spring + radius * sin(a), a)
                for a in (pi * i / 80 for i in range(1, 81)))
    path.extend([(-SPOUT_REACH, .227, pi), (-SPOUT_REACH, .225, pi)])
    centers = [Vector((0, y, z)) for y, z, _ in path]
    laterals = [Vector((0, cos(a), sin(a))) for _, _, a in path]
    distances = [0.0]
    for a, b in zip(centers[:-1], centers[1:], strict=True):
        distances.append(distances[-1] + (a - b).length)
    indices = [*range(len(path)), *range(len(path) - 1, -1, -1)]
    sides = 48
    angles = [tau * i / sides for i in range(sides)]
    rings = []
    for row, index in enumerate(indices):
        radius = .0125 if row < len(path) else .0111
        rings.append([centers[index] + radius * (Vector((cos(a), 0, 0)) + laterals[index] * sin(a))
                      for a in angles])
    spout = ring_surface("龙头_一体弯制空心出水管", rings, [metal], closed_rows=True)
    uv = spout.data.uv_layers.active
    for face in spout.data.polygons:
        for loop_index in face.loop_indices:
            row, column = divmod(spout.data.loops[loop_index].vertex_index, sides)
            if column == 0 and face.index % sides == sides - 1:
                column = sides
            uv.data[loop_index].uv = (distances[indices[row]] / .23, column / sides * 2.55)
    return spout


def aerator(metal, polymer, gasket):
    y = -SPOUT_REACH
    body = turning("龙头_卷边可拆起泡器壳",
                   ((.0104, OUTLET_Z), (.0128, OUTLET_Z), (.01365, .2064), (.01365, .2228),
                    (.0130, .2256), (.0127, .2264), (.01252, .2264), (.01252, .2247),
                    (.0110, .2247), (.0104, .2226)), metal, origin=(0, y, 0))
    seal = turning("龙头_起泡器上密封圈", ((.0100, .223), (.0110, .223), (.0110, .226), (.0100, .226)),
                   gasket, origin=(0, y, 0))
    core_z = OUTLET_Z + .0041
    insert = cylinder("龙头_蜂窝起泡器贯通网芯", (0, y, core_z), .0104, .0033, polymer, vertices=72)
    step = .00212
    holes = []
    for row in range(-5, 6):
        dy = step * sqrt(3) / 2 * row
        for col in range(-5, 6):
            dx = step * (col + (row % 2) / 2)
            if hypot(dx, dy) <= .0088:
                holes.append(((dx, y + dy, core_z), .00098, .008))
    drill(insert, holes, (0, 0, pi / 6), polymer, sides=6)
    return [body, seal, insert]


def deck_mount(metal, gasket):
    under = -WORKTOP_THICKNESS
    tail = under - .017
    sleeve = turning("龙头_穿台中空安装套",
                     ((.0128, tail), (.0145, tail), (.0156, tail + .0013), (.0156, .0062),
                      (.0128, .0062)), metal)
    thread_start = tail + .003
    pitch, turns = .0019, 8
    thread = tube("龙头_安装套末端螺旋牙",
                  [(.0158 * cos(tau * i / 24), .0158 * sin(tau * i / 24), thread_start + pitch * i / 24)
                   for i in range(24 * turns + 1)], .00052, metal, 8)
    washer = turning("龙头_石英台下承压胶垫",
                     ((.0165, under - .002), (.0255, under - .002), (.0264, under - .0014), (.0264, under),
                      (.0165, under)), gasket)
    nut = turning("龙头_六角背锁螺母",
                  ((.0163, under - .011), (.0219, under - .011), (.0233, under - .010), (.0233, under - .003),
                   (.0223, under - .002), (.0163, under - .002)), metal, sides=72, hex_outer=True)
    necks = [turning("龙头_冷热进水短接头",
                     ((.0032, tail - .012), (.0048, tail - .012), (.0055, tail - .010), (.0055, tail + .004),
                      (.0032, tail + .004)), metal, origin=(x, 0, 0), sides=48)
              for x in (-.0064, .0064)]
    return [sleeve, thread, washer, nut, *necks]


def controlled_axis(name, origin, moving):
    axis = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(axis)
    axis.location = origin
    axis.empty_display_size = .018
    return [parent_parts(axis, moving), *moving]


def faucet():
    steel = satin_steel(TAP, keep_existing=True)
    seal = room_material("龙头_薄型三元乙丙密封圈", (.035, .041, .037), .65)
    polymer = room_material("龙头_中灰蜂窝工程塑料", (.15, .17, .162), .46)
    base = turning("龙头_台面橡胶压圈",
                   ((.0171, 0), (.0289, 0), (.0298, .0005), (.0298, .0015), (.0171, .0015)), seal)
    body = turning("龙头_一体车削混水阀壳",
                   ((.0159, .0015), (.0287, .0015), (.0296, .0027), (.0296, .0062), (.0289, .0075),
                    (.0251, .0094), (.0233, .012), (.0233, .1023), (.0226, .1055), (.0209, .1070),
                    (.0157, .1070), (.0157, .094), (.0159, .092)), steel)
    cartridge = turning("龙头_侧插陶瓷阀的锁环",
                        ((.0060, .0156), (.0166, .0156), (.0176, .0165), (.0176, .0328),
                         (.0161, .0344), (.0057, .0344)), steel, origin=(0, 0, .058), axis="X")
    lever_hub = turning("龙头_独立混水把手转帽",
                        ((.0053, .0357), (.0158, .0357), (.0166, .0371), (.0166, .0445),
                         (.0146, .0460), (.0048, .0460)), steel, origin=(0, 0, .058), axis="X")
    handle = rounded_box("龙头_精铸拇指长柄", (.045, -.0004, .083),
                         (.012, .016, .054), .0041, steel)
    stem = cylinder("龙头_混水拨杆内轴", (.0395, 0, .058), .0047, .014, steel, vertices=52)
    stem.rotation_euler.y = pi / 2
    swivel = turning("龙头_弯管上回转套",
                     ((.01225, .093), (.01465, .093), (.01495, .095), (.01495, .1075),
                      (.0170, .109), (.0170, .1171), (.0159, .1197), (.01265, .121), (.01225, .118)), steel)
    ring = turning("龙头_回转座内侧密封", ((.01515, .101), (.01562, .101), (.01562, .1031), (.01515, .1031)), seal)
    pipe = [swivel, hollow_spout(steel), *aerator(steel, polymer, seal)]
    return [base, body, cartridge, ring, *deck_mount(steel, seal),
            *controlled_axis(SWIVEL, (0, 0, .104), pipe),
            *controlled_axis(LEVER, (.0348, 0, .058), [lever_hub, stem, handle])]


def drill_tap_hole(worktop, tap_at):
    center = Vector(tap_at) - Vector((0, 0, WORKTOP_THICKNESS / 2))
    drill(worktop, [(center, MOUNT_HOLE_RADIUS, WORKTOP_THICKNESS + .022)],
          (0, 0, 0), worktop.active_material, sides=96)
