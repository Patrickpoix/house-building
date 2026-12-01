"""制作 A144 炻器调味罐及可整件提起的密封木盖。"""

import bpy

from build_s003_bookshelf_study import white_oak_material
from build_s003_kitchen_soap import turned
from build_s003_living import room_material
from build_s003_reusable_openings import parent_parts


JAR_BODY = "调味罐_连体炻器与无釉足圈"
LID_AXIS = "调味罐_可提起木盖总成"
LID_WOOD = "调味罐_实木车制带槽盖"
GASKET = "调味罐_两道硅胶密封唇"
RIM_HEIGHT = .0903
THROAT = .0398


def glazed_body():
    glaze = room_material("调味罐_暖灰蘑菇色釉", (.45, .394, .320), .247)
    shader = glaze.node_tree.nodes["Principled BSDF"]
    shader.inputs["IOR"].default_value = 1.49
    shader.inputs["Coat Weight"].default_value = .23
    shader.inputs["Coat Roughness"].default_value = .20
    biscuit = room_material("调味罐_精磨无釉炻器足圈", (.43, .340, .257), .63)
    contour = (
        (.0260, .0031), (.0345, .0031), (.0364, .0028), (.0372, .0019),
        (.0374, .0006), (.0379, 0), (.0414, 0), (.0420, .0004),
        (.0424, .0014), (.0431, .0024), (.0452, .0037), (.0471, .0059),
        (.04845, .0090), (.0493, .0132), (.04948, .0195), (.0496, .0410),
        (.04950, .0560), (.0490, .0670), (.0484, .0730), (.0473, .0790),
        (.0465, .0828), (.0462, .0867), (.0461, .0889), (.04574, .08985),
        (.04504, RIM_HEIGHT), (.0428, RIM_HEIGHT), (.04065, RIM_HEIGHT),
        (.04008, .08994), (THROAT, .0893), (THROAT, .0840), (THROAT, .0794),
        (.0400, .0770), (.0414, .0732), (.0428, .0680), (.0438, .0610),
        (.0443, .0520), (.0445, .0300), (.04445, .0210), (.0439, .0160),
        (.0430, .0128), (.04145, .0106), (.0390, .0093), (.0360, .0089), (.0300, .0087),
    )
    jar = turned(JAR_BODY, contour, [glaze, biscuit], solid=True, sides=144)
    for face in jar.data.polygons:
        face.material_index = int(face.center.z < .00265)
    return jar


def wooden_lid():
    oak, _ = white_oak_material("调味罐_食品级油饰白橡实木", "WoodUV")
    nodes = oak.node_tree.nodes
    next(node for node in nodes if node.type == "NORMAL_MAP").inputs["Strength"].default_value = .24
    profile = (
        (.00183, .0830), (.03788, .0830), (.03863, .08345), (.03880, .0842),
        (.03880, .0846), (.03763, .08490), (.03758, .08525), (.03758, .08832),
        (.03860, .08880), (.03875, .08910), (.03922, .09000), (.0401, .09040),
        (.04520, .09040), (.04628, .09065), (.04748, .09129), (.04802, .0924),
        (.04822, .09355), (.04808, .0948), (.04770, .0961), (.0468, .09735),
        (.04555, .09848), (.0437, .09945), (.0409, .10036), (.0360, .10102),
        (.0290, .10152), (.0170, .10187), (.0054, .1020), (.00183, .1020),
    )
    lid = turned(LID_WOOD, profile, [oak], sides=144)
    mesh = lid.data
    uv = mesh.uv_layers.active
    uv.name = "WoodUV"
    for face in mesh.polygons:
        for i in face.loop_indices:
            x, y, z = mesh.vertices[mesh.loops[i].vertex_index].co
            # 木盖由一整块板车削，倒角沿用同一组长纹。
            uv.data[i].uv = (.54 + (x + (z - .092) * .64) / .26, .42 + (y + (z - .092) * .48) / .24)
    return lid


def spice_jar(metal):
    jar = glazed_body()
    lid = wooden_lid()
    seal = room_material("调味罐_暖灰食品接触硅胶", (.177, .156, .136), .55)
    gasket = turned(GASKET,
                    ((.03752, .08513), (.03820, .08498), (.03868, .08520),
                     (.03952, .08563), (.03969, .08592), (.03957, .08614), (.03844, .08624),
                     (.03835, .08672), (.03964, .08719), (.03971, .08744), (.03960, .08774),
                     (.03870, .08791), (.03839, .08816), (.03752, .08847)), [seal], sides=144)
    knob_profile = (
        (.00164, .0987), (.00200, .0992), (.00200, .1017), (.00415, .10193),
        (.00538, .10207), (.00558, .10255), (.00538, .1031), (.00505, .10364),
        (.00518, .10415), (.0061, .10485), (.0076, .10534), (.0090, .10589),
        (.01012, .10682), (.01062, .10806), (.01063, .10908), (.01020, .11015),
        (.00955, .1110), (.00828, .11165), (.00645, .11193), (.0030, .1120),
    )
    knob = turned("调味罐_拉丝钢薄蘑菇提钮", knob_profile, [metal], solid=True)
    screw = turned("调味罐_木盖内侧平头扣件",
                   ((.0012, .08265), (.0027, .08265), (.0031, .08286), (.0031, .083),
                    (.0028, .08326), (.00172, .08350), (.00172, .1004), (.0012, .1004)),
                   [metal], solid=True)
    for face in knob.data.polygons:
        if abs(face.normal.z) < .55:
            continue
        for index in face.loop_indices:
            x, y, _ = knob.data.vertices[knob.data.loops[index].vertex_index].co
            knob.data.uv_layers.active.data[index].uv = (.50 + x / .032, .51 + y / .032)
    controller = bpy.data.objects.new(LID_AXIS, None)
    controller.location.z = RIM_HEIGHT
    controller.empty_display_size = .025
    bpy.context.scene.collection.objects.link(controller)
    bpy.context.view_layer.update()
    attached = [lid, gasket, knob, screw]
    parent_parts(controller, attached)
    return [jar, controller, *attached]
