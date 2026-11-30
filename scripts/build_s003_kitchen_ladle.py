"""制作 86 mm 深拉汤勺、抛光导流唇和椭圆冲孔不锈钢长柄。"""

from math import asin, cos, pi, sin, tau

import bpy

from build_s003_kitchen_utensil_rail import EYE_CENTER_SUFFIX
from build_s003_lived_in import ring_surface
from build_s003_living import room_material


LADLE_BOWL = "汤勺_深拉薄壁勺体"
LADLE_HANDLE = "汤勺_成形长柄_挂眼"
CENTER_X, BOWL_Z = .013, -.249


def ladle(steel):
    steel = steel.copy()
    steel.name = "汤勺_沿柄缎面不锈钢"
    for node in steel.node_tree.nodes:
        if node.type == "NORMAL_MAP":
            node.inputs["Strength"].default_value = .08
    bowl_steel = room_material("汤勺_食品接触面亮抛不锈钢", (.59, .57, .54), .235, 1)
    edge = room_material("汤勺_精抛翻边", (.65, .63, .59), .18, 1)
    thickness, radius, depth_center = .00115, .044, -.020
    inner_angle, outer_angle = asin(.04165 / radius), asin(.04265 / (radius + thickness))

    def dish_profile(sphere_radius, limit):
        return [(sphere_radius * sin(a), depth_center + sphere_radius * cos(a))
                for a in (.025 + (limit - .025) * i / 30 for i in range(31))]

    outer = dish_profile(radius + thickness, outer_angle)
    inner = dish_profile(radius, inner_angle)
    profile = [*outer, (.04296, -.0060), (.0430, -.00635), (.04283, -.00665),
               (.04250, -.00670), (.04208, -.00645), *reversed(inner)]
    columns = 128
    angles = [tau * i / columns for i in range(columns)]
    rows = [[(CENTER_X + r * cos(a), y, BOWL_Z + r * sin(a)) for a in angles] for r, y in profile]
    bowl = ring_surface(LADLE_BOWL, rows, [bowl_steel, edge], caps=(True, True))
    for face in bowl.data.polygons:
        if len(outer) - 1 <= face.index // columns < len(profile) - len(inner):
            face.material_index = 1

    # 局部沿勺背外壁弯出薄接合片，内侧仍为一整片光滑的食物接触面。
    sections = (
        (-.224, .01825, .0025, .0011), (-.223, .01795, .0039, .0015),
        (-.220, .01590, .0048, .00175), (-.217, .01315, .00485, .00175),
        (-.214, .00995, .00485, .0017), (-.211, .0085, .00485, .00175),
        (-.207, .0073, .0049, .0019), (-.201, .0052, .0051, .0022),
        (-.191, .0023, .0055, .00245), (-.180, .0007, .0062, .0027),
        (-.156, 0, .0075, .0032), (-.122, 0, .0088, .00345),
        (-.084, .0003, .0099, .0036), (-.050, .0004, .0109, .0037),
        (-.025, .0005, .0117, .0036), (-.008, .00045, .0122, .0032),
        (.002, .00045, .0123, .003), (.007, .00045, .0115, .0029),
        (.0105, .00045, .0094, .0027), (.0125, .00045, .0067, .0024),
        (.0135, .00045, .0039, .0018), (.0138, .00045, .0017, .0008),
    )
    rows = [[(CENTER_X + half_width * cos(a), center_y + half_thickness * sin(a), z)
             for a in (tau * i / 48 for i in range(48))]
            for z, center_y, half_width, half_thickness in sections]
    handle = ring_surface(LADLE_HANDLE, rows, [steel], caps=(True, True))
    uv = handle.data.uv_layers.active
    for face in handle.data.polygons:
        for loop in face.loop_indices:
            _, _, z = handle.data.vertices[handle.data.loops[loop].vertex_index].co
            uv.data[loop].uv = ((z + .224) / .195, uv.data[loop].uv.x)
    opening_rows = [[(CENTER_X + .0074 * cos(a), y, .001 + .0083 * sin(a)) for a in angles]
                    for y in (.016, -.016)]
    punch = ring_surface("汤勺_挂孔模具", opening_rows, [steel], caps=(True, True))
    cut = handle.modifiers.new("长柄椭圆冲孔", "BOOLEAN")
    cut.object = punch
    bpy.context.view_layer.objects.active = handle
    bpy.ops.object.modifier_apply(modifier=cut.name)
    bpy.data.objects.remove(punch, do_unlink=True)
    bead = handle.modifiers.new("冲孔去锐边", "BEVEL")
    bead.width = .00025
    bead.segments = 3
    bead.angle_limit = pi / 5
    center = bpy.data.objects.new(f"汤勺{EYE_CENTER_SUFFIX}", None)
    center.empty_display_type = "PLAIN_AXES"
    center.empty_display_size = .008
    bpy.context.scene.collection.objects.link(center)
    center.location = (CENTER_X, .00045, .001)
    bpy.context.view_layer.update()
    return [bowl, handle, center]
