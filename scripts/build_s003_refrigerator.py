"""A171 双门组合冰箱的折边门板、热成型内胆与分区储物件。"""

import bpy

from build_a019_study import rounded_box
from build_s003_cooking_station import satin_steel
from build_s003_dining import rounded_rectangle
from build_s003_lived_in import ring_surface
from build_s003_living import cylinder, room_material


FRIDGE = "A171"
DOOR = "冰箱_独立烤漆门"
FRONT_Y = -.299
DOORS = ((1, .046, .570), (2, .623, 1.174))


def compartment(name, center, height, liner):
    profile = ((.517, height-.026, .268, .035), (.523, height, .245, .034),
               (.523, height, -.219, .021), (.515, height-.008, -.224, .020),
               (.510, height-.013, -.218, .019), (.510, height-.013, .241, .030),
               (.500, height-.023, .264, .032))
    rings = [[(x, depth, z + center) for x, z, depth in rounded_rectangle(w, h, y, radius, 14)]
             for w, h, y, radius in profile]
    return ring_surface("冰箱_" + name, rings, [liner], caps=(True, True))


def storage_tray(name, y, z, width, depth, height, plastic, trim):
    profile = ((width-.017, depth-.014, 0., .017), (width-.007, depth-.005, .006, .019),
               (width, depth, height-.010, .023), (width, depth, height, .023),
               (width-.009, depth-.009, height, .019), (width-.009, depth-.009, height-.011, .019),
               (width-.016, depth-.016, .010, .016), (width-.024, depth-.021, .008, .013))
    rings = [[(x, dy + y, dz + z) for x, dy, dz in rounded_rectangle(w, d, where, radius, 12)]
             for w, d, where, radius in profile]
    tray = ring_surface("冰箱_" + name, rings, [plastic, trim], caps=(True, True))
    for face in tray.data.polygons:
        face.material_index = int(2 <= face.index // len(rings[0]) <= 4)
    return tray


def door_skin(panel, number, bottom, height, enamel, recess):
    center = bottom + height/2
    face = panel(DOOR, (0, FRONT_Y + .033, center), (.611, .066, height), enamel, .006)
    # 门边折回的握槽从分缝打开，脸部烤漆仍保留同一磁吸平面。
    z = bottom + height - .012 if number == 1 else bottom + .012
    die = rounded_box("握槽临时刀体", (.037, -.298, z), (.470, .054, .036), .006, recess)
    bpy.context.view_layer.objects.active = face
    for modifier in list(face.modifiers):
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    cut = face.modifiers.new("分缝开口及收手面", "BOOLEAN")
    cut.operation = "DIFFERENCE"
    cut.object = die
    bpy.ops.object.modifier_apply(modifier=cut.name)
    bpy.data.objects.remove(die, do_unlink=True)
    bevel = face.modifiers.new("开口折边高光", "BEVEL")
    bevel.width = .0014
    bevel.segments = 3
    bevel.angle_limit = .36
    face.modifiers.new("门板平面法线", "WEIGHTED_NORMAL")
    insert = panel("冰箱_门缝凹握背衬", (.037, -.270, z), (.457, .005, .023), recess, .0022)
    return face, insert


def refrigerator():
    enamel = room_material("冰箱_低光泽牡蛎白烤漆钢", (.65, .632, .594), .33)
    enamel.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = .19
    plastic = room_material("冰箱_象牙白热成型内胆和托轨", (.79, .80, .756), .36)
    rubber = room_material("冰箱_软灰磁封与脚鞋", (.173, .178, .165), .68)
    recess = room_material("冰箱_炭灰门缝握槽", (.069, .072, .068), .47)
    acrylic = room_material("冰箱_淡青透光储物盒", (.78, .93, .91), .20)
    acrylic_shader = acrylic.node_tree.nodes["Principled BSDF"]
    acrylic_shader.inputs["IOR"].default_value = 1.49
    acrylic_shader.inputs["Transmission Weight"].default_value = .84
    steel = satin_steel(FRIDGE, keep_existing=True)
    parts = []

    def panel(name, xyz, size, material, radius=.004):
        part = rounded_box(name, xyz, size, radius, material)
        parts.append(part)
        return part

    for x in (-.285, .285):
        panel("冰箱_折边保温侧板", (x, .045, .920), (.045, .549, 1.758), enamel, .005)
    panel("冰箱_背部金属机壳", (0., .293, .920), (.529, .052, 1.752), enamel, .004)
    for z in (.059, .622, 1.777):
        panel("冰箱_隔温横板", (0., .044, z), (.538, .545, .046), enamel)
    panel("冰箱_凹入式下裙板", (0., -.204, .041), (.526, .032, .026), recess, .004)
    parts.extend((compartment("冷冻室一体成型内胆", .341, .505, plastic),
                  compartment("冷藏室一体成型内胆", 1.192, 1.078, plastic)))
    panel("冰箱_内胆上沿盖边", (0., -.203, 1.741), (.529, .041, .030), plastic, .0026)
    for z in (.927, 1.229, 1.522):
        panel("冰箱_钢化玻璃食物层板", (0., .071, z), (.498, .350, .006), acrylic, .002)
        for y in (-.103, .239):
            panel("冰箱_分体承托及护边", (0., y, z), (.508, .014, .012), plastic, .0024)
    for z, height in ((.112, .204), (.350, .208), (.663, .181)):
        parts.append(storage_tray("抽拉储物盒及折缘", .060, z, .477, .344, height, acrylic, plastic))
        for x in (-.240, .240):
            panel("冰箱_内胆抽屉承托筋", (x, .060, z+.003), (.026, .344, .014), plastic, .002)
    for x in (-.226, .226):
        for y in (-.166, .232):
            parts.append(cylinder("冰箱_落地调平脚", (x, y, .018), .023, .036, rubber))
    panel("冰箱_冷藏顶灯扩散片", (0., .089, 1.719), (.276, .094, .008), plastic, .004)

    for number, bottom, height in DOORS:
        hinge = bpy.data.objects.new(f"冰箱_{number}号门左铰轴", None)
        bpy.context.scene.collection.objects.link(hinge)
        hinge.location = (-.3035, -.265, bottom)
        parts.append(hinge)
        moving = list(door_skin(panel, number, bottom, height, enamel, recess))
        center = bottom + height/2
        moving.append(panel("冰箱_门背成型塑壳", (0., -.235, center), (.504, .017, height-.100), plastic))
        for x in (-.269, .269):
            moving.append(panel("冰箱_磁封竖边", (x, -.2325, center), (.010, .009, height-.042), rubber, .0024))
        for z in (bottom+.020, bottom+height-.020):
            moving.append(panel("冰箱_磁封横边", (0., -.2325, z), (.538, .009, .010), rubber, .0024))
        if number == 2:
            for offset, guard in ((.156, .094), (.466, .075), (.773, .075)):
                tray = storage_tray("门内透明瓶罐盒", -.183, bottom+offset, .466, .092, guard, acrylic, plastic)
                moving.append(tray)
                parts.append(tray)
        accent_z = (bottom + height - .030) if number == 1 else (bottom + .030)
        moving.append(panel("冰箱_握槽内侧薄钢饰片", (.037, -.2732, accent_z), (.442, .0018, .006), steel, .0006))
        bpy.context.view_layer.update()
        for part in moving:
            matrix = part.matrix_world.copy()
            part.parent = hinge
            part.matrix_world = matrix
    return parts
