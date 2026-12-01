"""制作压模皂块和带整体导水筋的浅釉瓷皂座。"""

from math import cos, pi, sqrt

import bpy

from build_a019_study import rounded_box
from build_s003_dining import rounded_rectangle
from build_s003_lived_in import ring_surface
from build_s003_living import mesh_object, room_material
from build_s003_reusable_openings import cut_mortise


SOAP = "A157"
DISH, BAR = "皂座_一体瓷胎及导水筋", "皂块_圆边压印植物皂"
RIB_X = (-.019, 0, .019)
RIB_TOP = .0123
RIB_CROWN = .00024
BAR_BOTTOM = RIB_TOP + .00002
BAR_TOP = .038
FOOT_WIDTH, FOOT_DEPTH = .074, .047
STAMP_MARKS = (((-.0049, .0014), .011, .51), ((.0049, .0014), .011, -.51),
               ((0, -.0036), .010, 0))


def contour_point(u, v, width, depth, radius):
    x, y = u * width / 2, v * depth / 2
    mag = max(abs(u), abs(v))
    if mag <= .74:
        return x, y
    bx, by = abs(x) / mag, abs(y) / mag
    cx, cy = width / 2 - radius, depth / 2 - radius
    if bx <= cx or by <= cy:
        return x, y
    b = 2 * (bx * cx + by * cy)
    a = bx * bx + by * by
    c = cx * cx + cy * cy - radius * radius
    corner = (b + sqrt(max(0, b * b - 4 * a * c))) / (2 * a)
    t = (mag - .74) / .26
    scale = 1 + (corner - 1) * t * t * (3 - 2 * t)
    return x * scale, y * scale


def basin_floor(x, y):
    base = .00668 - .021 * y
    transverse = min(abs(x - center) for center in RIB_X)
    across = .5 + .5 * cos(pi * min(1, max(0, transverse - RIB_CROWN) / .00335))
    along = .5 + .5 * cos(pi * min(1, max(0, abs(y) - .016) / .0075))
    return base + (RIB_TOP - base) * across * along


def soap_tray(glaze, porcelain):
    resolution, rows = 101, 65
    w, h, radius = .0795, .0530, .0097
    # 平冠与相邻槽面共用网格，避免由放样分辨率决定支承高度。
    shoulders = [2 * (x + side * RIB_CROWN) / w for x in RIB_X for side in (-1, 1)]
    transverse = [-1 + 2 * col / (resolution - 1) for col in range(resolution)]
    transverse = sorted([*shoulders, *(u for u in transverse if min(abs(u - k) for k in shoulders) > .008)])
    columns = len(transverse)
    levels = [(u, -1 + 2 * row / (rows - 1)) for row in range(rows) for u in transverse]
    edge = [*range(columns - 1), *range(columns - 1, columns * (rows - 1), columns),
            *range(columns * rows - 1, columns * (rows - 1), -1),
            *range(columns * (rows - 1), 0, -columns)]
    profile = (
        (.065, .038, .0022, .010), (.0698, .0428, .0022, .0107),
        (.0708, .0438, .0017, .0112), (.0712, .0442, .00032, .0114),
        (.0719, .0449, 0, .0117), (FOOT_WIDTH, FOOT_DEPTH, 0, .0127),
        (.0749, .0479, .00040, .0131), (.0758, .0488, .00265, .0134),
        (.0804, .0532, .00305, .0136), (.0863, .0595, .00420, .0134),
        (.0908, .0638, .00602, .0131), (.0925, .0655, .00836, .0129),
        (.093, .066, .0108, .0127), (.0928, .0658, .0124, .0125),
        (.0917, .0647, .01342, .0122), (.0903, .0633, .01377, .0118),
        (.0888, .0618, .01342, .0113), (.0880, .0610, .0128, .0110),
        (.0874, .0604, .01140, .0108), (.0861, .0591, .00999, .0105),
        (.0845, .0575, .00853, .0102), (.0826, .0556, .00767, .0100),
        (.0809, .0543, .00694, .0099), (.0801, .05355, .00672, .0098),
    )
    parts = [(x, y, basin_floor(x, y)) for u, v in levels
             for x, y in (contour_point(u, v, w, h, radius),)]
    faces = [(row * columns + col, row * columns + col + 1, (row + 1) * columns + col + 1,
              (row + 1) * columns + col)
             for row in range(rows - 1) for col in range(columns - 1)]
    material_ids = [0] * len(faces)
    last = edge
    for index, (w, h, z, radius) in reversed(tuple(enumerate(profile))):
        current = list(range(len(parts), len(parts) + len(edge)))
        for i in edge:
            x, y = contour_point(*levels[i], w, h, radius)
            # 坡度渐隐于壁部，导水筋只延伸至内缘。
            drop = -.021 * y * min(1, max(0, (index - 17) / 5))
            parts.append((x, y, z + drop))
        for i, a in enumerate(current):
            next_i = (i + 1) % len(edge)
            faces.append((a, current[next_i], last[next_i], last[i]))
            material_ids.append(int(1 <= index <= 7))
        last = current
    faces.append(tuple(reversed(last)))
    material_ids.append(0)
    result = mesh_object(DISH, parts, faces, [glaze, porcelain])
    uv = result.data.uv_layers.new(name="瓷胎展面UV")
    for face, material in zip(result.data.polygons, material_ids, strict=True):
        face.material_index = material
        face.use_smooth = len(face.vertices) == 4
        for index in face.loop_indices:
            x, y, z = parts[result.data.loops[index].vertex_index]
            uv.data[index].uv = (.5 + (x + .22 * z) / .096, .5 + (y + .31 * z) / .071)
    return result


def pressed_soap(material):
    shape = (
        (.0526, .0342, BAR_BOTTOM, .0057), (.0564, .0384, BAR_BOTTOM, .0068),
        (.0592, .0410, .01282, .0071), (.0617, .0432, .01428, .0078),
        (.0635, .0442, .0162, .0083), (.0647, .0448, .0194, .0087),
        (.0650, .0450, .0234, .0089), (.06485, .04488, .0299, .0088),
        (.064, .0441, .0335, .0084), (.0622, .0425, .03585, .0081),
        (.0594, .0398, .03722, .0078), (.0560, .0365, .0378, .0071),
        (.0510, .0325, BAR_TOP, .0062),
    )
    bar = ring_surface(BAR, [list(rounded_rectangle(*profile, 24)) for profile in shape],
                       [material], caps=(True, True))
    for (x, y), length, angle in STAMP_MARKS:
        die = rounded_box("原创水纹皂印刀具", (x, y, BAR_TOP + .00062),
                          (length, .00130, .00192), .00029, material)
        die.rotation_euler.z = angle
        cut_mortise(bar, die)
    return bar


def soap_bar():
    glaze = room_material("皂座_青松色半亮高温瓷釉", (.17, .30, .245), .255)
    coat = glaze.node_tree.nodes["Principled BSDF"]
    coat.inputs["Coat Weight"].default_value = .28
    coat.inputs["Coat Roughness"].default_value = .16
    biscuit = room_material("皂座_无釉瓷胎足圈", (.58, .53, .42), .69)
    soap = room_material("皂块_燕麦白压模植物皂", (.79, .73, .58), .48)
    wax = soap.node_tree.nodes["Principled BSDF"]
    wax.inputs["Subsurface Weight"].default_value = .095
    wax.inputs["Subsurface Scale"].default_value = .003
    parts = [soap_tray(glaze, biscuit), pressed_soap(soap)]
    bpy.context.view_layer.update()
    return parts
