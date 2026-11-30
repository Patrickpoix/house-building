"""制作带连续搪瓷内胆、可卸滑架和三层玻璃门的嵌入式烤箱。"""

from math import cos, pi, radians, sin, tau

import bmesh
import bpy
from mathutils import Matrix, Vector

from build_a019_study import rounded_box
from build_s003_dining import rounded_rectangle
from build_s003_living import cylinder, room_material


OVEN_HINGE = "烤箱_门下铰"
OVEN_WIDTH = .5905


def oven_bay(cabinet, center_y):
    collection = cabinet.instance_collection
    transform = cabinet.matrix_world @ Matrix.Translation(-collection.instance_offset)
    partitions = []
    for piece in collection.all_objects:
        if not piece.name.startswith("东柜_分舱侧板"):
            continue
        world = transform @ piece.matrix_world
        coordinates = [(world @ Vector(corner)).y for corner in piece.bound_box]
        partitions.append((min(coordinates), max(coordinates)))
    return (max(high for _, high in partitions if high < center_y),
            min(low for low, _ in partitions if low > center_y))


def section(name, profile, center, material, *, solid_pan=False):
    from build_s003_lived_in import ring_surface

    rows = [[(x, -axis, z + center) for x, z, axis in rounded_rectangle(w, h, -y, corner, 14)]
            for w, h, y, corner in profile]
    mesh = ring_surface(name, rows, [material], caps=(solid_pan, solid_pan), closed_rows=not solid_pan)
    surface = bmesh.new()
    try:
        surface.from_mesh(mesh.data)
        bmesh.ops.recalc_face_normals(surface, faces=surface.faces[:])
        surface.to_mesh(mesh.data)
    finally:
        surface.free()
    if not solid_pan:
        normals = mesh.modifiers.new("薄板截面的平面法线", "WEIGHTED_NORMAL")
        normals.weight = 65
    return mesh


def readout(name, text, x, z, size, material):
    from build_s003_kitchen_storage import print_mark

    obj = print_mark(name, text, (x, -.2624, z), size, material)
    obj.rotation_euler.x = pi / 2
    return obj


def hinge_sleeve(name, x, width, material):
    from build_s003_lived_in import ring_surface

    angles = [tau * index / 48 for index in range(48)]
    ring = ((.008, x - width / 2), (.008, x + width / 2),
            (.00525, x + width / 2), (.00525, x - width / 2))
    rows = [[(axis, -.258 + radius * cos(angle), .054 + radius * sin(angle)) for angle in angles]
            for radius, axis in ring]
    return ring_surface(name, rows, [material], closed_rows=True)


def oven(width, steel):
    from build_s003_kitchen_everyday import tube
    from build_s003_kitchen_props import rod
    from build_s003_reusable_openings import parent_parts
    from refine_living_bookshelf import grain

    dark = room_material("烤箱_磷化钢板", (.055, .058, .057), .39, .60)
    enamel = room_material("烤箱_石墨搪瓷", (.047, .055, .058), .32)
    enamel.node_tree.nodes.get("Principled BSDF").inputs["Coat Weight"].default_value = .26
    frit = room_material("烤箱_黑色陶瓷熔釉", (.012, .014, .017), .21)
    seal = room_material("烤箱_石墨色密封条", (.023, .026, .027), .59)
    wire = room_material("烤箱_抛光铬钢", (.67, .68, .69), .23, .98)
    tint = room_material("烤箱_烟灰门玻璃", (.57, .60, .59), .055)
    clear = room_material("烤箱_低铁耐热玻璃", (.94, .96, .95), .044)
    for material in (tint, clear):
        shader = material.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Transmission Weight"].default_value = 1
        shader.inputs["IOR"].default_value = 1.48
    glyph = room_material("烤箱_控制区暖白图文", (.64, .74, .71), .34)
    display = room_material("烤箱_暖白点阵显示", (.60, .78, .74), .34)
    shader = display.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Emission Color"].default_value = (.70, .86, .82, 1)
    shader.inputs["Emission Strength"].default_value = 1.5
    parts = []

    def panel(name, location, size, material, radius=.002):
        obj = rounded_box(f"烤箱_{name}", location, size, radius, material)
        parts.append(obj)
        return obj

    for side in (-1, 1):
        panel("折边外壳侧板", (side * .2725, .030, .288), (.008, .509, .540), dark)
        panel("承重底轨", (side * .232, .035, .009), (.031, .477, .012), dark)
    panel("隔热顶板", (0, .030, .551), (.553, .509, .012), dark)
    panel("折边底板", (0, .030, .021), (.553, .503, .014), dark)
    panel("可拆检修后罩", (0, .281, .288), (.548, .018, .533), dark)
    liner = (
        (.429, .335, .218, .038), (.456, .356, .209, .040), (.474, .376, .192, .040),
        (.480, .384, .177, .034), (.480, .384, -.210, .028), (.487, .390, -.224, .026),
        (.498, .402, -.229, .024), (.520, .421, -.229, .024), (.520, .421, -.2273, .024),
        (.499, .403, -.2273, .024), (.489, .392, -.223, .027), (.483, .387, -.210, .029),
        (.483, .387, .178, .035), (.477, .379, .193, .041), (.459, .359, .210, .041),
        (.432, .338, .2198, .039),
    )
    parts.append(section("烤箱_一体深拉搪瓷内胆", liner, .262, enamel, solid_pan=True))
    rim = ((width - .008, .460, -.226, .012), (width - .008, .460, -.231, .012),
           (.518, .420, -.231, .024), (.518, .420, -.226, .024))
    parts.append(section("烤箱_内胆固定法兰", rim, .262, dark))
    gasket = ((.520, .397, -.2308, .025), (.520, .397, -.233, .025),
              (.513, .382, -.2359, .022), (.505, .373, -.2359, .018),
              (.501, .369, -.233, .017), (.501, .369, -.2308, .017))
    parts.append(section("烤箱_连续耐热门封", gasket, .262, seal))
    panel("控制台背梁", (0, -.244, .519), (width, .027, .104), dark, .0035)
    panel("齐平黑玻璃控制面", (0, -.259, .520), (width - .002, .006, .098), frit, .0018)
    panel("时钟面板", (0, -.2618, .521), (.122, .001, .035), frit, .001)
    parts.append(readout("烤箱_时钟", "12:00", 0, .521, .016, display))
    for x, title in ((-.155, "MODE"), (.155, "TEMP")):
        dial = cylinder("烤箱_拉丝旋环", (x, -.273, .520), .023, .024, steel, vertices=64)
        dial.rotation_euler.x = pi / 2
        face = cylinder("烤箱_旋环隔热面", (x, -.285, .520), .0195, .003, seal, vertices=64)
        face.rotation_euler.x = pi / 2
        parts.extend((dial, face, readout(f"烤箱_{title}丝印", title, x, .483, .0062, glyph)))
        panel("旋钮定位短线", (x, -.287, .534), (.0013, .00065, .0055), glyph, .00025)

    for side in (-1, 1):
        for y in (-.163, .157):
            parts.append(tube("烤箱_竖向支架", [(side * .241, y, .113), (side * .228, y, .123),
                              (side * .228, y, .403), (side * .241, y, .412)], .003, wire))
        for z in (.138, .194, .250, .306, .362):
            parts.append(tube("烤箱_五档钩挂滑架", [(side * .228, -.163, z), (side * .217, -.162, z),
                              (side * .215, -.153, z), (side * .215, .148, z),
                              (side * .220, .156, z), (side * .228, .157, z)], .0026, wire))
    rack_z = .2558
    path = ((-.216, -.173), (.213, -.173), (.216, -.170), (.216, .168), (.213, .171),
            (-.213, .171), (-.216, .168), (-.216, -.170), (-.213, -.173))
    parts.append(tube("烤箱_可取烤架周框", [(x, y, rack_z) for x, y in path], .0032, wire, 16))
    for index in range(17):
        x = (index - 8) * .0235
        parts.append(rod("烤箱_点焊烤架钢丝", (x, -.173, rack_z), (x, .171, rack_z), .0018, wire))
    grille = ((.226, .204, .215, .027), (.226, .204, .197, .027),
              (.172, .148, .195, .021), (.172, .148, .215, .021))
    parts.append(section("烤箱_对流罩冲压开口", grille, .282, enamel))
    for index in range(11):
        panel("对流片", ((index - 5) * .015, .199, .282), (.0045, .012, .153), enamel, .0013)
    for angle in map(radians, range(0, 360, 45)):
        blade = panel("对流风轮", (.036 * cos(angle), .211, .282 + .036 * sin(angle)),
                      (.049, .004, .011), wire, .0015)
        blade.rotation_euler.y = -angle + .27
    hub = cylinder("烤箱_对流风轮轴帽", (0, .212, .282), .014, .007, wire, vertices=48)
    hub.rotation_euler.x = pi / 2
    parts.append(hub)
    panel("石英照明罩", (.151, .135, .450), (.078, .052, .006), clear)
    panel("照明反射座", (.151, .135, .454), (.078, .052, .006), wire)
    toe = panel("下沿钢制回风框", (0, -.245, .0225), (width, .021, .025), steel)
    grain(toe, 2, .21, .62, .20)
    for side in (-1, 1):
        panel("下铰安装座", (side * .263, -.232, .054), (.010, .041, .026), dark)
        parts.append(hinge_sleeve("烤箱_固定铜衬外耳", side * .263, .010, wire))

    start = len(parts)
    center, height = .258, .413
    for label, y, deep, outer, material in (
            ("外层玻璃背印黑釉", -.2683, .0010, width - .003, frit),
            ("门框钢制内层", -.2480, .0100, .512, dark)):
        rings = ((outer, height - .004, y + deep / 2, .008), (outer, height - .004, y - deep / 2, .008),
                 (.461, .272, y - deep / 2, .021), (.461, .272, y + deep / 2, .021))
        parts.append(section(f"烤箱_{label}", rings, center, material))
    panel("整面钢化门玻璃", (0, -.2715, center), (width, .0053, height), tint, .0023)
    panel("中间隔热玻璃", (0, -.2590, center), (.480, .0038, .289), clear, .0017)
    panel("可拆内层耐热玻璃", (0, -.23855, center), (.511, .0044, .385), clear)
    for side in (-1, 1):
        panel("把手隔热垫座", (side * .198, -.278, .417), (.040, .008, .025), seal)
        panel("把手铸造端座", (side * .198, -.293, .417), (.033, .025, .022), steel, .0045)
        panel("下翻冲压铰臂", (side * .247, -.247, .074), (.012, .022, .028), dark)
        parts.append(hinge_sleeve("烤箱_活动轴耳", side * .247, .012, wire))
        parts.append(rod("烤箱_门轴销", (side * .236, -.258, .054),
                         (side * .270, -.258, .054), .005, wire))
    handle = panel("拉丝防烫横把", (0, -.305, .417), (width - .090, .022, .023), steel, .006)
    grain(handle, 2, .31, .62, .20)
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, -.258, .054))
    hinge = bpy.context.object
    hinge.name = OVEN_HINGE
    parts.append(parent_parts(hinge, parts[start:]))
    return parts
