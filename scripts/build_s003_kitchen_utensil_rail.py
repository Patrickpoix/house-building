"""制作墙装不锈钢空心厨具杆、暗装座和可独立滑动的弯钩。"""

from math import cos, pi, sin, tau

import bpy
from mathutils import Matrix, Vector

from build_a019_study import rounded_box
from build_s003_bookshelf_study import drill
from build_s003_dining import rounded_rectangle
from build_s003_kitchen_everyday import tube
from build_s003_lived_in import ring_surface
from build_s003_living import cylinder, room_material
from check_s001_door_sweep import geometry, tree


BAR = "厨具挂杆_薄壁拉丝圆管"
END = "厨具挂杆_压入端塞"
HOOK = "厨具挂杆_整根成形挂钩"
EYE_CENTER_SUFFIX = "_挂孔中心"
BASE = "厨具挂杆_双孔暗装底板"
ARM = "厨具挂杆_独立套筒支臂"
COVER = "厨具挂杆_暗扣拉丝面盖"
COLLAR = "厨具挂杆_独立圆管夹套"
RAIL_RADIUS, WIRE_RADIUS = .009, .00245
RAIL_Y = -.056
HOOK_Y = -.088
HOOK_X = (-.217, -.005, .216)
WALL_OFFSETS = (-.275, .275)
LOWER_BEND_Z = -.041
ASSEMBLY_CLEARANCE = .00004


def axial(name, profile, steel, *, caps=False, center_y=RAIL_Y, center_z=0):
    angles = [tau * i / 80 for i in range(80)]
    rows = [[(x, center_y + r * cos(a), center_z + r * sin(a)) for a in angles]
            for x, r in profile]
    part = ring_surface(name, rows, [steel], caps=(caps, caps), closed_rows=not caps)
    # 拉丝贴图沿 U，长管沿轴向连续展开。
    uv = part.data.uv_layers.active
    for face in part.data.polygons:
        if len(face.vertices) != 4:
            continue
        for index in face.loop_indices:
            x = part.data.vertices[part.data.loops[index].vertex_index].co.x
            uv.data[index].uv = (x / .32 + .5, uv.data[index].uv.x)
    return part


def utensil_rail(steel):
    steel = steel.copy()
    steel.name = "厨具挂杆_缎面拉丝不锈钢"
    for node in steel.node_tree.nodes:
        if node.type == "NORMAL_MAP":
            node.inputs["Strength"].default_value = .12
    polish = room_material("厨具挂杆_精抛端塞与挂钩圆钢", (.59, .58, .54), .24, 1)
    backing = room_material("厨具挂杆_暗装钢底板", (.26, .28, .27), .39, .9)
    outer = RAIL_RADIUS
    inner = outer - .0011
    rail = axial(BAR, ((-.300, inner), (-.301, inner + .00020), (-.301, outer - .00018),
                       (-.30075, outer), (.30075, outer), (.301, outer - .00018),
                       (.301, inner + .00020), (.300, inner)), steel)
    parts = [rail]
    for side in (-1, 1):
        profile = ((.293, inner - .00020), (.2998, inner + .00004), (.30095, inner + .00004),
                   (.30115, outer - .00035),
                   (.30155, outer), (.30240, outer), (.30288, outer - .0005), (.303, outer - .001))
        arrange = profile if side == 1 else reversed(profile)
        parts.append(axial(END, [(side * x, r) for x, r in arrange], polish, caps=True))
    for x in WALL_OFFSETS:
        plate = rounded_box(BASE, (x, -.0020, 0), (.034, .004, .052), .0015, backing)
        drill(plate, [((x, -.002, z), .00275, .010) for z in (-.0175, .0175)],
              (pi / 2, 0, 0), backing, sides=40)
        parts.append(plate)
        for z in (-.0175, .0175):
            screw = cylinder("厨具挂杆_底板沉入式紧固件", (x, -.0007, z), .00263, .008, polish,
                             vertices=48)
            screw.rotation_euler.x = pi / 2
            screw.data.name = screw.name
            parts.append(screw)
        # 后部敞开，罩内余量容纳底板及两只紧固件。
        cover_profile = ((-.0105, .0346, .0526, .0030), (-.00075, .0346, .0526, .0030),
                         (-.00075, .0376, .0566, .0050), (-.00125, .038, .057, .0053),
                         (-.0108, .038, .057, .0053), (-.0126, .0376, .0566, .0051),
                         (-.013, .0366, .0556, .0046))
        cover_rows = [[(x + u, y, v) for u, v, y in rounded_rectangle(w, h, depth, radius, 16)]
                      for depth, w, h, radius in cover_profile]
        parts.append(ring_surface(COVER, cover_rows, [steel], caps=(True, True)))
        arm = cylinder(ARM, (x, -.0285, 0), .0083, .034, steel, vertices=64)
        arm.rotation_euler.x = pi / 2
        arm.data.name = arm.name
        parts.append(arm)
        collar = axial(COLLAR,
                       [(x + d, r) for d, r in ((-.0095, outer + .00008), (-.0095, .011),
                                               (-.0087, .0118), (.0087, .0118),
                                               (.0095, .011), (.0095, outer + .00008))], steel)
        parts.append(collar)
    for index, x in enumerate(HOOK_X, start=1):
        arc_radius = outer + WIRE_RADIUS
        upper = [(x, RAIL_Y + arc_radius * cos(a), arc_radius * sin(a))
                 for a in (-pi / 18 + (pi + pi / 18) * i / 42 for i in range(43))]
        lower_radius = RAIL_Y - arc_radius - HOOK_Y
        lower = [(x, HOOK_Y + lower_radius * cos(a), LOWER_BEND_Z - lower_radius * sin(a))
                 for a in (1.88 * i / 34 for i in range(35))]
        # 最后半圈开放一侧供厨具挂眼穿入，圆钢转弯处连续。
        hook = tube(f"{HOOK}_{index}", [*upper, *lower], WIRE_RADIUS, polish, 24)
        parts.append(hook)
    # 打包前提交两组支臂和暗钉的旋转变换。
    bpy.context.view_layer.update()
    return parts


def collection_space(root):
    return root.matrix_world @ Matrix.Translation(-root.instance_collection.instance_offset)


def hang_utensils(rail, utensils):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    space = collection_space(rail)
    down = (space.to_3x3() @ Vector((0, 0, -1))).normalized()
    lower_radius = RAIL_Y - RAIL_RADIUS - WIRE_RADIUS - HOOK_Y
    for index, (utensil, x) in enumerate(zip(utensils, HOOK_X, strict=True), start=1):
        eye, = (obj for obj in utensil.instance_collection.all_objects if obj.name.endswith("_挂眼"))
        hook = rail.instance_collection.all_objects[f"{HOOK}_{index}"]
        hook_shape = geometry(hook.evaluated_get(depsgraph))
        eye_shape = geometry(eye.evaluated_get(depsgraph))
        eye_matrix = collection_space(utensil) @ eye.matrix_world
        # 用挂眼的开口对准弯钩，沿重力方向落到首个接触点。
        marker = next((obj for obj in utensil.instance_collection.all_objects
                       if obj.name.endswith(EYE_CENTER_SUFFIX)), None)
        if marker is not None:
            eye_center = collection_space(utensil) @ marker.matrix_world.translation
        else:
            center = sum((Vector(p) for p in eye.bound_box), Vector()) / len(eye.bound_box)
            eye_center = eye_matrix @ center
        bend = space @ Vector((x, HOOK_Y, LOWER_BEND_Z - lower_radius))
        delta = bend - eye_center
        eye_surface = tree(eye_shape, Matrix.Translation(delta) @ eye_matrix)
        hook_to_world = space @ hook.matrix_world
        hook_surface = tree(hook_shape, hook_to_world)
        drops = [hit[3] for point in hook_shape[0]
                 if (hit := eye_surface.ray_cast(hook_to_world @ point, -down, .018))[0] is not None]
        if not drops or min(drops) < .001 or hook_surface.overlap(eye_surface):
            raise ValueError(f"{utensil.name} 挂眼未套入弯钩")
        # 采样顶点给出落距上界，连续三角面可能更早相遇。
        low, high = 0.0, min(drops)
        while high - low > ASSEMBLY_CLEARANCE:
            mid = (low + high) / 2
            trial = tree(eye_shape, Matrix.Translation(delta + down * mid) @ eye_matrix)
            if hook_surface.overlap(trial):
                high = mid
            else:
                low = mid
        shift = delta + down * (low - ASSEMBLY_CLEARANCE)
        utensil.matrix_world = Matrix.Translation(shift) @ utensil.matrix_world
    bpy.context.view_layer.update()
