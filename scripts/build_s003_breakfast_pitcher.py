"""构造一体陶胎、捏嘴和与壶壁共拓扑的 D 形握把。"""

from itertools import pairwise
from math import atan2, cos, dist, sin, tau

from mathutils import Vector

from build_s003_living import mesh_object, room_material


COLUMNS = 144
PATCH_ARC = 4
FOOT = .043
UPPER_SOCKET = (.120, .12625, .13250, .13875, .145)
LOWER_SOCKET = (.044, .049, .054, .059, .064)


def pitcher():
    glaze = room_material("水壶_暖白半亮炻器釉", (.69, .616, .492), .253)
    shader = glaze.node_tree.nodes["Principled BSDF"]
    shader.inputs["IOR"].default_value = 1.49
    shader.inputs["Coat Weight"].default_value = .22
    shader.inputs["Coat Roughness"].default_value = .203
    clay = room_material("水壶_精磨无釉承托圈", (.53, .435, .334), .63)
    body = (
        (.027, .0032), (.035, .0032), (.038, .00285), (.0396, .00165),
        (.0403, .00054), (.0410, 0), (.0450, 0), (.0458, .00052),
        (.0465, .00170), (.0476, .00317), (.0498, .00623), (.05255, .0118),
        (.05570, .0205), (.0589, .0321),
        *zip((.0617, .0630, .0641, .0650, .06565), LOWER_SOCKET, strict=True),
        (.06635, .072), (.0665, .080), (.06606, .0890), (.06465, .0980),
        (.06204, .1075), (.05881, .1141),
        *zip((.05585, .05240, .04945, .04689, .04526), UPPER_SOCKET, strict=True),
        (.04455, .1504), (.04443, .1558), (.04482, .1622), (.04537, .1683),
        (.04554, .1722), (.04519, .17414), (.04428, .17524), (.04313, .17562),
        (.04194, .17542), (.0410, .17480), (.04037, .17350), (.04023, .17195),
        (.04019, .1690), (.03984, .1630), (.03903, .1562), (.0391, .1474),
        (.0408, .1390), (.0447, .1300), (.0505, .1190), (.05555, .1070),
        (.05946, .094), (.06109, .080), (.0604, .0660), (.0583, .0530),
        (.0548, .039), (.0505, .0260), (.0471, .0203), (.0423, .0167),
        (.0378, .0146), (.0329, .01368), (.0270, .01342),
    )
    sockets = [next(i for i, (_, z) in enumerate(body) if z == opening[0])
               for opening in (UPPER_SOCKET, LOWER_SOCKET)]
    socket_rows = len(UPPER_SOCKET) - 1
    angles = [tau * col / COLUMNS for col in range(COLUMNS)]
    vertices = []
    for radius, z in body:
        band = max(0, min(1, (z - .132) / .04362))
        for angle in angles:
            reach = max(0, -cos(angle)) ** 17 * band ** 1.67
            vertices.append((radius * cos(angle) - .0247 * reach,
                             radius * sin(angle) * (1 - .24 * reach), z + .00455 * reach))

    faces, uvs = [], []

    def add(face, uv):
        faces.append(tuple(face))
        uvs.append(tuple(uv))

    def vertex(row, col):
        return row * COLUMNS + col % COLUMNS

    arc = [0.0]
    for first, last in pairwise(body):
        arc.append(arc[-1] + dist(first, last))
    pitch = .70 / COLUMNS
    for row in range(len(body) - 1):
        lo, hi = [.045 + .91 * arc[index] / arc[-1] for index in (row, row + 1)]
        for col in range(COLUMNS):
            if (col < PATCH_ARC or col >= COLUMNS - PATCH_ARC) and any(
                    first <= row < first + socket_rows for first in sockets):
                continue
            left, right = .03 + pitch * col, .03 + pitch * (col + 1)
            add((vertex(row, col), vertex(row, col + 1), vertex(row + 1, col + 1), vertex(row + 1, col)),
                ((left, lo), (right, lo), (right, hi), (left, hi)))

    for row, direction, height in ((0, -1, .12), (len(body) - 1, 1, .38)):
        cap = [vertex(row, col * direction) for col in range(COLUMNS)]
        add(cap, [(.85 + 2 * vertices[i][0], height + 2 * vertices[i][1]) for i in cap])

    # 两端开口逆向对应，截面从壶壁的四边形环过渡到握把椭圆。
    outline = [(col, 0) for col in range(-PATCH_ARC, PATCH_ARC)]
    outline.extend((PATCH_ARC, row) for row in range(socket_rows))
    outline.extend((col, socket_rows) for col in range(PATCH_ARC, -PATCH_ARC, -1))
    outline.extend((-PATCH_ARC, row) for row in range(socket_rows, 0, -1))
    phase = [atan2(2 * row / socket_rows - 1, col / PATCH_ARC) for col, row in outline]
    centers = (
        (.0495, .1340, .0100, .0105), (.0590, .1366, .0096, .0097),
        (.0670, .1371, .0094, .00880), (.0750, .1367, .0091, .0083),
        (.0862, .1341, .0088, .00825), (.0969, .1286, .00865, .0082),
        (.10565, .1201, .0086, .0082), (.11208, .1099, .0086, .00815),
        (.11525, .0982, .00865, .00815), (.1152, .0864, .0087, .0081),
        (.1119, .0752, .00875, .0081), (.1054, .0658, .00885, .0081),
        (.0963, .0588, .00895, .00802), (.0856, .0546, .0094, .0082),
        (.0761, .0537, .0097, .00875), (.0706, .0536, .0100, .00925),
        (.0641, .0540, .0112, .0102),
    )
    handle = [[vertex(sockets[0] + row, col) for col, row in outline]]
    across = Vector((0, 1, 0))
    for before, current, after in zip(centers, centers[1:], centers[2:]):
        x, z, width, depth = current
        tangent = Vector((after[0] - before[0], 0, after[1] - before[1])).normalized()
        outward = tangent.cross(across)
        handle.append(list(range(len(vertices), len(vertices) + len(phase))))
        vertices.extend(Vector((x, 0, z)) + width * cos(a) * across + depth * sin(a) * outward for a in phase)
    handle.append([vertex(sockets[1] + socket_rows - row, col) for col, row in outline])
    around = len(phase)
    for row, (first, last) in enumerate(pairwise(handle)):
        lo, hi = [.53 + .44 * index / (len(handle) - 1) for index in (row, row + 1)]
        for col in range(around):
            next_col = (col + 1) % around
            left, right = [.77 + .21 * index / around for index in (col, col + 1)]
            add((first[col], first[next_col], last[next_col], last[col]),
                ((left, lo), (right, lo), (right, hi), (left, hi)))

    used = sorted({vertex_index for face in faces for vertex_index in face})
    indices = {old: new for new, old in enumerate(used)}
    shell = mesh_object("暖白水壶_连续陶胎与握把", [vertices[index] for index in used],
                        [[indices[index] for index in face] for face in faces], [glaze, clay])
    uv = shell.data.uv_layers.new(name="陶胎与握把 UV")
    for face, coords in zip(shell.data.polygons, uvs, strict=True):
        face.use_smooth = True
        face.material_index = int(face.center.z < .00082)
        for index, coordinate in zip(face.loop_indices, coords, strict=True):
            uv.data[index].uv = coordinate
    polish = shell.modifiers.new("陶壁与柄脚圆顺过渡", "SUBSURF")
    polish.levels = polish.render_levels = 2
    joint = shell.vertex_groups.new(name="两个柄脚局部圆顺")
    joint_centers = (Vector((.051, 0, .133)), Vector((.066, 0, .054)))
    for vertex in shell.data.vertices:
        distance = min((vertex.co - center).length for center in joint_centers)
        weight = max(0, min(1, (.027 - distance) / .014))
        if weight and vertex.co.x > .043:
            joint.add([vertex.index], weight, "REPLACE")
    blend = shell.modifiers.new("湿接柄脚过渡", "SMOOTH")
    blend.vertex_group = joint.name
    blend.factor, blend.iterations = .62, 6
    return [shell]
