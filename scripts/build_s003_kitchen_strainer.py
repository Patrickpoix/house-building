"""制作压边浅筐、实际交织钢网和双杆连续弯柄。"""

from math import ceil, cos, floor, hypot, pi, sin, tau

import bpy

from build_s003_kitchen_everyday import tube
from build_s003_kitchen_utensil_rail import EYE_CENTER_SUFFIX
from build_s003_lived_in import ring_surface
from build_s003_living import room_material

STRAINER_RIM = "漏勺_不锈钢卷压边"
STRAINER_HANDLE = "漏勺_成形双线柄_挂眼"
WEAVE_PARTS = ("漏勺_交织经丝", "漏勺_交织纬丝")
CENTER_X, BASKET_Z = .013, -.236
PITCH, WIRE_RADIUS, BASKET_RADIUS = .003, .00029, .0528
WIRE_ROWS = range(-17, 18)


def strainer(steel):
    steel = steel.copy()
    steel.name = "漏勺_轴向细拉丝双杆"
    for node in steel.node_tree.nodes:
        if node.type == "NORMAL_MAP":
            node.inputs["Strength"].default_value = .065
    mesh_steel = room_material("漏勺_洁净拉制网丝与抛光卷边", (.58, .56, .52), .245, 1)
    angles = [tau * i / 144 for i in range(144)]
    # 网丝端头进入上下折边之间，外侧闭合承压。
    cross_section = ((.0502, .0120), (.0525, .01156), (.0538, .01155), (.05465, .01180),
                     (.0550, .01245), (.0550, .01445), (.0547, .01505), (.0539, .0154),
                     (.0514, .01515), (.0500, .0148), (.0497, .01432), (.05025, .01390),
                     (.05245, .01393), (.05245, .01272), (.0503, .01258))
    rim_rings = [[(CENTER_X + r * cos(a), y, BASKET_Z + r * sin(a)) for a in angles]
                 for r, y in reversed(cross_section)]
    rim = ring_surface(STRAINER_RIM, rim_rings, [mesh_steel], closed_rows=True)

    meshes = []
    for axis, name in enumerate(WEAVE_PARTS):
        wires = []
        for row in WIRE_ROWS:
            offset = row * PITCH
            half_span = (BASKET_RADIUS**2 - offset**2) ** .5
            sample = PITCH / 4
            positions = [-half_span, *(sample * i for i in range(ceil(-half_span / sample),
                                                                 floor(half_span / sample) + 1)), half_span]
            phase = -1 if (row + axis) % 2 else 1
            points = []
            for distance in positions:
                radius = hypot(distance, offset)
                base = .01335 + .0105 * (1 - (radius / BASKET_RADIUS)**2)
                crimp = .000278 * phase * cos(pi * distance / PITCH)
                x, z = (distance, offset) if axis == 0 else (offset, distance)
                points.append((CENTER_X + x, base + crimp, BASKET_Z + z))
            wires.append(tube(name, points, WIRE_RADIUS, mesh_steel, 8))
        bpy.ops.object.select_all(action="DESELECT")
        for wire in wires:
            wire.select_set(True)
        bpy.context.view_layer.objects.active = wires[0]
        bpy.ops.object.join()
        meshes.append(wires[0])

    legs = ((.0071, .0147, -.1855), (.00725, .0153, -.178),
            (.0077, .0132, -.162), (.0084, .0078, -.144), (.00865, .0035, -.124),
            (.0086, .0017, -.107), (.0082, .0012, -.085), (.0079, .0011, -.060),
            (.00805, .0011, -.032), (.0084, .0011, -.014), (.00875, .0011, -.005))
    terminal = [(CENTER_X - .0088 * cos(a), .0011, .012 * sin(a))
                for a in (pi * i / 48 for i in range(49))]
    path = [(CENTER_X - x, y, z) for x, y, z in legs]
    path.extend(terminal)
    path.extend((CENTER_X + x, y, z) for x, y, z in reversed(legs))
    handle = tube(STRAINER_HANDLE, path, .0021, steel, 24)
    uv = handle.data.uv_layers.active
    for loop in handle.data.loops:
        x, y, z = handle.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = ((z + .19) / .25, .5 + (x - CENTER_X + y) / .035)
    marker = bpy.data.objects.new(f"漏勺{EYE_CENTER_SUFFIX}", None)
    marker.empty_display_size = .008
    bpy.context.scene.collection.objects.link(marker)
    marker.location = (CENTER_X, .0011, .0035)
    bpy.context.view_layer.update()
    return [rim, handle, *meshes, marker]
