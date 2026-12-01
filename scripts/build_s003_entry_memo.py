"""制造斜接白橡框、薄钢托盘与可取下的磁吸纸件。"""

from math import pi, radians

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import interpolate_bezier

from build_a019_study import rounded_box
from build_s003_baking_and_serving import align, turned
from build_s003_bookshelf_study import white_oak_material
from build_s003_dining import rounded_rectangle
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_storage import print_mark
from build_s003_lived_in import ring_surface
from build_s003_living import mesh_object, room_material
from build_s003_reusable_openings import cut_mortise, parent_parts


MEMO = "A151"
WIDTH, HEIGHT = .461, .322
RIM = .0155
BOARD_FACE = -.0158
STEEL_GAUGE = .00075
NOTE_GAUGE = .00031
ENVELOPE_GAUGE = .00070
STEEL_TRAY = "留言板_粉末喷涂折缘钢盘"
MAGNET = "留言板_嵌入磁芯"
STOCK = "留言板_计划卡_压纤无涂布纸"
ENVELOPE_BODY = "留言板_信封_压平纸壳"
FLAP = "留言板_信封_折压封口"
PAPER_POSES = ((-.089, .001, -5, .048), (.070, -.035, 9, .028))
PAPER_AXES = ("留言板_计划卡纸件轴", "留言板_信封纸件轴")
MAGNET_AXES = ("留言板_计划卡磁扣轴", "留言板_信封磁扣轴")


def mitred_frame(wood):
    section = ((0, 0), (-.0208, 0), (-.022, .0011), (-.022, RIM - .00065),
               (-.02135, RIM), (-.0161, RIM), (-.0161, .0082), (0, .0082))
    return mitred_wood_frame("留言板", WIDTH, HEIGHT, section, wood)


def mitred_wood_frame(name, width, height, section, wood):
    parts = []
    for index, label in enumerate(("顶", "右", "底", "左")):
        span, other = (height, width) if index % 2 else (width, height)
        part = ring_surface(f"{name}_白橡斜接{label}框", [
            [(side * (span / 2 - inset), y, -inset) for y, inset in section]
            for side in (-1, 1)], [wood], caps=(True, True))
        uv = part.data.uv_layers.active
        uv.name = "WoodUV"
        for face in part.data.polygons:
            face.use_smooth = False
            for idx in face.loop_indices:
                point = part.data.vertices[part.data.loops[idx].vertex_index].co
                cross_grain = (point.z if abs(face.normal.y) > .5 else point.y)
                uv.data[idx].uv = (cross_grain * 2 + .12 * index, point.x * 2 + .23 * index)
        edge = part.modifiers.new("漆前封边倒圆", "BEVEL")
        edge.width, edge.segments = .00038, 4
        part.modifiers.new("顺平四段实木", "WEIGHTED_NORMAL")
        part.matrix_world = Matrix.Rotation(index * pi / 2, 4, "Y") @ Matrix.Translation((0, 0, other / 2))
        parts.append(part)
    return parts


def folded_tray(coating):
    w, h = WIDTH - .018, HEIGHT - .018
    section = ((w - .006, h - .006, BOARD_FACE, .004), (w - .0025, h - .0025, BOARD_FACE + .00055, .0045),
               (w - .00050, h - .00050, -.0139, .005), (w, h, -.0124, .0055), (w, h, -.0079, .0055),
               (w - 2 * STEEL_GAUGE, h - 2 * STEEL_GAUGE, -.0079, .00475),
               (w - 2 * STEEL_GAUGE, h - 2 * STEEL_GAUGE, -.0124, .00475),
               (w - .0035, h - .0035, -.0139, .0042),
               (w - .006, h - .006, BOARD_FACE + STEEL_GAUGE, .004))
    return ring_surface(STEEL_TRAY, [[(x, y, z) for x, z, y in reversed(list(rounded_rectangle(*stations, 12)))]
                                    for stations in section], [coating], caps=(True, True))


def sheet(name, vertices, faces, material, gauge, *, curved=False):
    obj = mesh_object(name, vertices, faces, [material])
    uv = obj.data.uv_layers.new(name="纸张展开UV")
    for face in obj.data.polygons:
        face.use_smooth = curved
        for idx in face.loop_indices:
            x, _, z = vertices[obj.data.loops[idx].vertex_index]
            uv.data[idx].uv = (x * 6 + .5, z * 6 + .5)
    layer = obj.modifiers.new("纸纤维实体厚度", "SOLIDIFY")
    layer.thickness, layer.offset = gauge, -1
    layer.use_quality_normals = True
    if curved:
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=layer.name)
        contour = bmesh.new()
        try:
            contour.from_mesh(obj.data)
            # 纸的切口保留锐边，卡纸主面仍连续弯曲。
            for edge in contour.edges:
                if edge.is_manifold and edge.calc_face_angle() > radians(35):
                    edge.smooth = False
            contour.to_mesh(obj.data)
        finally:
            contour.free()
    return obj


def note_face(x, z):
    free = max(0, (.030 - z) / .095)
    return BOARD_FACE - NOTE_GAUGE - .0033 * free ** 2 * (.31 + .69 * (.5 + x / .114) ** 2)


def note_parts(paper, ink, accent):
    columns, rows = 13, 24
    vertices = []
    for row in range(rows):
        z = .138 * (row / (rows - 1) - .5)
        for col in range(columns):
            x = .114 * (col / (columns - 1) - .5)
            vertices.append((x, note_face(x, z), z))
    faces = [(i, i + 1, i + 1 + columns, i + columns) for i in range((rows - 1) * columns)
             if i % columns != columns - 1]
    note = sheet(STOCK, vertices, faces, paper, NOTE_GAUGE, curved=True)
    marks = (("THIS WEEK", .021, .010, accent), ("THU   Dinner", .001, .0064, ink),
             ("SAT   Flowers", -.015, .0064, ink), ("SUN   Long walk", -.031, .0064, ink))
    artwork = [print_mark("留言板_计划卡套色印刷", label, (0, z, 0), size, color)
               for label, z, size, color in marks]
    bpy.ops.object.select_all(action="DESELECT")
    for part in artwork:
        part.select_set(True)
    imprint = artwork[0]
    bpy.context.view_layer.objects.active = imprint
    bpy.ops.object.join()
    align([imprint], Matrix.Rotation(pi / 2, 4, "X"))
    world = imprint.matrix_world.copy()
    inverse = world.inverted()
    for vertex in imprint.data.vertices:
        point = world @ vertex.co
        point.y = note_face(point.x, point.z) - .000055
        vertex.co = inverse @ point
    return [note, imprint]


def envelope_parts(paper, fold):
    w, h = .142 / 2, .091 / 2
    base = rounded_box(ENVELOPE_BODY, (0, BOARD_FACE - .00016, 0),
                       (2 * w, .00032, 2 * h), .00014, paper)
    layers = (
        ("留言板_信封_下折片", ((-w, -h), (w, -h), (w, -.010), (.034, -.017), (-.034, -.017), (-w, -.010)), .00050),
        ("留言板_信封_左折片", ((-w, -h + .002), (-.019, -.002), (-w, h - .002)), .00044),
        ("留言板_信封_右折片", ((.019, -.002), (w, -h + .002), (w, h - .002)), .00044),
        (FLAP, ((-.016, -.014), (.016, -.014), (w - .002, h - .001), (-w + .002, h - .001)), ENVELOPE_GAUGE),
    )
    return [base, *(sheet(name, [(x, BOARD_FACE - depth, z) for x, z in contour],
                          [tuple(range(len(contour)))], fold if name == FLAP else paper, .00018)
                    for name, contour, depth in layers)]


def magnetic_button(index, z, paper_depth, polymer, ferrite):
    base = BOARD_FACE - paper_depth
    magnet = turned(f"{MAGNET}_{index}", ((.0049, 0), (.0052, .00024), (.0052, .00165), (.0049, .00185)), ferrite)
    cap = turned(f"留言板_橄榄绿色注塑扣壳_{index}", ((.00527, .00070), (.0068, .00070),
                 (.0071, .0010), (.00725, .00375), (.0069, .0048), (.00625, .00508),
                 (.00012, .00510), (.00012, .00187), (.00527, .00187)), polymer, hollow=True)
    align([magnet, cap], Matrix.Translation((0, base, z)) @ Matrix.Rotation(pi / 2, 4, "X"))
    return [magnet, cap]


def back_hangers(metal):
    arch = (((-.0068, -.0074, .086), (-.0068, -.006, .090), (-.0071, -.0037, .095), (-.0071, -.0037, .099)),
            ((-.0071, -.0037, .099), (-.0071, -.0037, .1104), (.0071, -.0037, .1104), (.0071, -.0037, .099)),
            ((.0071, -.0037, .099), (.0071, -.0037, .095), (.0068, -.006, .090), (.0068, -.0074, .086)))
    parts = []
    for x in (-.145, .145):
        base = rounded_box("留言板_背部压接钢耳座", (x, -.0067, .089), (.020, .0017, .014), .00050, metal)
        eye = [point for segment in arch for point in interpolate_bezier(
            *(Vector((x + u, y, z)) for u, y, z in segment), 16)[:-1]]
        end_x, end_y, end_z = arch[-1][-1]
        eye.append(Vector((x + end_x, end_y, end_z)))
        screw = turned("留言板_背部钢耳固定螺钉", ((.00158, 0), (.0020, .0003), (.00202, .0007),
                       (.0011, .0019), (.00108, .00595), (.00044, .0067)), metal)
        screw.location, screw.rotation_euler.x = (x, -.0055, .0888), pi / 2
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, -.00545, .0888))
        slot = bpy.context.object
        slot.data.materials.append(metal)
        slot.scale = (.0041, .00066, .00048)
        slot.rotation_euler.y = .24
        cut_mortise(screw, slot)
        parts.extend((base, screw, tube("留言板_可挂墙钉的钢丝耳", eye, .0011, metal, sides=20)))
    return parts


def removable(name, point, parts):
    axis = bpy.data.objects.new(name, None)
    axis.location = point
    axis.empty_display_size = .010
    bpy.context.scene.collection.objects.link(axis)
    return parent_parts(axis, parts)


def message_board():
    wood, _ = white_oak_material("留言板_斜接白橡哑漆", "WoodUV")
    coating = room_material("留言板_细哑绿灰色粉末涂层", (.176, .208, .178), .43)
    backer = room_material("留言板_高密木纤维背衬", (.275, .184, .111), .75)
    nickel = room_material("留言板_镀镍钢暗装挂件", (.48, .48, .45), .35, 1)
    white = room_material("留言板_计划卡暖白纸浆", (.79, .759, .674), .86)
    envelope = room_material("留言板_亚麻色无涂布信封", (.65, .541, .397), .84)
    crease = room_material("留言板_折压后信封纸面", (.679, .567, .418), .84)
    ink = room_material("留言板_石墨绿印墨", (.053, .081, .063), .79)
    accent = room_material("留言板_赭红标题印墨", (.35, .107, .064), .76)
    polymer = room_material("留言板_磁扣半哑橄榄绿", (.068, .129, .087), .38)
    ferrite = room_material("留言板_石墨灰烧结磁芯", (.046, .058, .049), .62)
    parts = [*mitred_frame(wood), folded_tray(coating),
             rounded_box("留言板_连续压接木纤维背衬", (0, -.011, 0), (.437, .0082, .298), .00060, backer),
             *back_hangers(nickel)]
    paper_parts = (note_parts(white, ink, accent), envelope_parts(envelope, crease))
    for index, ((x, z, angle, pin_z), pieces, depth) in enumerate(zip(
            PAPER_POSES, paper_parts, (NOTE_GAUGE, ENVELOPE_GAUGE), strict=True), 1):
        transform = Matrix.Translation((x, 0, z)) @ Matrix.Rotation(radians(angle), 4, "Y")
        button = magnetic_button(index, pin_z, depth, polymer, ferrite)
        align([*pieces, *button], transform)
        paper_axis = removable(PAPER_AXES[index - 1], transform @ Vector((0, BOARD_FACE, 0)), pieces)
        button_axis = removable(MAGNET_AXES[index - 1], transform @ Vector((0, BOARD_FACE - depth, pin_z)), button)
        parts.extend((*pieces, *button, paper_axis, button_axis))
    bpy.context.view_layer.update()
    return parts
