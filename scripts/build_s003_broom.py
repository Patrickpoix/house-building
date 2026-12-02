"""制作白橡扫帚及由植束和地面承托决定轮廓的坦皮科纤维。"""

from math import cos, pi, sin, sqrt, tau

from mathutils import Vector

from build_s003_bookshelf_study import board, white_oak_material
from build_s003_kitchen_props import rod
from build_s003_living import mesh_object, room_material


BRISTLES = "扫帚_三排植束坦皮科纤维"
WOOD_HEAD = "扫帚_圆头木底座"
SHAFT = "扫帚_长木圆柄"


def fibre_materials():
    colors = ((.339, .229, .114), (.406, .292, .148), (.475, .356, .203),
              (.544, .428, .259), (.454, .324, .161))
    materials = []
    for index, color in enumerate(colors, 1):
        material = room_material(f"扫帚_坦皮科天然纤维{index}", color, .79)
        shader = material.node_tree.nodes["Principled BSDF"]
        shader.inputs["Specular IOR Level"].default_value = .29
        shader.inputs["Sheen Weight"].default_value = .14
        materials.append(material)
    return materials


def fibre_bed():
    vertices, faces, uv_coordinates, slots = [], [], [], []
    sections, sides = 8, 5
    fibres_per_tuft = 77
    golden_angle = pi * (3 - sqrt(5))

    def strand(root, tip, flex, radius, shade):
        start = len(vertices)
        for section in range(sections):
            t = section / (sections - 1)
            center = root.lerp(tip, t) + flex * (1 - t) * t**2
            width = radius * (1 - .39*t)
            for i in range(sides):
                angle = tau*i/sides
                vertices.append((center.x + width*cos(angle), center.y + width*sin(angle), center.z))
        for section in range(sections - 1):
            row = start + section*sides
            for i in range(sides):
                j = (i + 1) % sides
                faces.append((row+i, row+sides+i, row+sides+j, row+j))
                uv_coordinates.extend(((i/sides, section/(sections-1)),
                                       (i/sides, (section+1)/(sections-1)),
                                       ((i+1)/sides, (section+1)/(sections-1)),
                                       ((i+1)/sides, section/(sections-1))))
                slots.append(shade)
        for row, indices in ((start, range(sides)), (start + (sections-1)*sides, reversed(range(sides)))):
            indices = tuple(indices)
            faces.append(tuple(row+i for i in indices))
            uv_coordinates.extend((.5 + .47*cos(tau*i/sides), .5 + .47*sin(tau*i/sides)) for i in indices)
            slots.append(shade)

    for lane, count in enumerate((15, 16, 15)):
        y = (lane-1)*.0100
        for tuft in range(count):
            x = (tuft - (count-1)/2)*.01265
            for hair in range(fibres_per_tuft):
                angle = hair*golden_angle + .63*tuft + .72*lane
                disk = sqrt((hair + .5)/fibres_per_tuft)
                side, across = disk*cos(angle), disk*sin(angle)
                # 同一束的根部受植孔收拢，纤维离开木座后向外舒展，最外侧在地面微弯。
                root = Vector((x + .00255*side, y + .0027*across, .0607))
                trim = .00047*(1 + sin(hair*1.74 + tuft*.82 + lane*1.2))
                spread = .0092 - .0023*(abs(x)/.095)**4
                tip = Vector((1.175*x + spread*side, 1.70*y + .0058*across, trim))
                flex = Vector((.012*x/.10 + .018*side, .014*(lane-1) + .008*across, 0.))
                radius = .000113 + .000039*(.5 + .5*cos(hair*2.11 + tuft*.73))
                shade = (hair*7 + tuft*3 + lane) % 5
                strand(root, tip, flex, radius, shade)
    mesh = mesh_object(BRISTLES, vertices, faces, fibre_materials())
    uv = mesh.data.uv_layers.new(name="纤维轴向UV")
    uv.data.foreach_set("uv", [axis for uv_pair in uv_coordinates for axis in uv_pair])
    for face, slot in zip(mesh.data.polygons, slots, strict=True):
        face.material_index = slot
        face.use_smooth = len(face.vertices) == 4
    return mesh


def broom():
    oak, _ = white_oak_material("扫帚_油封白橡刷头及柄", "WoodUV")
    sleeve = room_material("扫帚_深苔接头", (.13, .17, .125), .66, .23)
    head = board(WOOD_HEAD, (0, 0, .071), (.231, .047, .028), oak, 0, .26)
    head.modifiers[0].width = .012
    shaft = rod(SHAFT, (0, 0, .081), (0, .109, 1.324), .013, oak)
    shaft.data.uv_layers.active.name = "WoodUV"
    connector = rod("扫帚_木座承力接头", (0, 0, .076), (0, .008, .168), .018, sleeve)
    return [head, shaft, connector, fibre_bed()]
