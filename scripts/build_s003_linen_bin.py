"""A227 带包布夹层、棉里和可提盖的衣物箱。"""

from math import cos, pi, sin
from pathlib import Path
from tempfile import TemporaryDirectory

from mathutils import Vector

from build_s003_canvas_hamper import woven_handle
from build_s003_dining import rounded_rectangle
from build_s003_kitchen_linen import fabric_lockstitch
from build_s003_lived_in import ring_surface
from build_s003_living import room_material
from texture_s003_plain_weave import TILE, plain_weave_materials


BODY = "衣物箱_包布箱身与整片棉衬"
LID = "衣物箱_可提的内凹包布盖"
HANDLE = "衣物箱_双端回缝织带"
WIDTH, DEPTH, RIM = .351, .301, .228


def edge_path(width, depth, z, radius):
    points = [Vector(point) for point in rounded_rectangle(width, depth, z, radius, 10)]
    result = []
    for i, (a, b) in enumerate(zip(points, points[1:] + points[:1])):
        result.append(a)
        if (i + 1) % 10 == 0:
            result.extend(a.lerp(b, j / 24) for j in range(1, 24))
    return result


def panel_y(x, width, z):
    t = z / RIM
    mid = max(0., 1 - (x / (.5*width - .013))**2)**2
    # 内板承托中部，织物在夹底附近向内收成一条低缓弧。
    return mid * (0.0026*sin(pi*t)**2 - .0017*sin(pi*min(1, t*4))**2)


def box_path(width, depth, z, radius):
    points = edge_path(width, depth, z, radius)
    for point in points:
        x, y, _ = point
        if abs(y) > depth/2 - .00001:
            point.y += (1 if y > 0 else -1)*panel_y(x, width, z)
        if abs(x) > width/2 - .00001:
            point.x += (1 if x > 0 else -1)*.66*panel_y(y, depth, z)
    return points


def upholstered_shell(name, profile, materials, contour):
    rings = [contour(width, depth, z, radius) for width, depth, z, radius, _ in profile]
    obj = ring_surface(name, rings, materials, caps=(True, True))
    columns = len(rings[0])
    uv = obj.data.uv_layers.active
    perimeter = []
    heights = [0.0]
    for a, b in zip(rings, rings[1:]):
        heights.append(heights[-1] + (b[0] - a[0]).length)
    for ring in rings:
        length = [0.0]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            length.append(length[-1] + (b-a).length)
        perimeter.append(length)
    wall_faces = (len(rings)-1)*columns
    for face in obj.data.polygons:
        row = min(face.index // columns + 1, len(rings)-1)
        face.material_index = profile[row][4] if face.index >= wall_faces else profile[row-1][4]
        if face.index == wall_faces:
            face.material_index = profile[0][4]
        for index in face.loop_indices:
            section, col = divmod(obj.data.loops[index].vertex_index, columns)
            x, y, _ = rings[section][col]
            if face.index >= wall_faces:
                uv.data[index].uv = (x / TILE, y / TILE)
            else:
                if face.index % columns == columns-1 and col == 0:
                    col = columns
                uv.data[index].uv = (perimeter[section][col] / TILE, heights[section] / TILE)
    return obj


def linen_bin():
    with TemporaryDirectory(prefix="house-linen-bin-pbr-") as directory:
        cloth, folded, lining = plain_weave_materials(Path(directory), "A227", "衣物箱", (
            ("原麻面布", (.49, .404, .302), (.566, .476, .358)),
            ("烟褐织带", (.277, .228, .162), (.335, .278, .200)),
            ("浅米细棉里", (.617, .558, .459), (.648, .589, .478)),
        ))
    thread = room_material("衣物箱_浅棕锁线", (.400, .309, .215), .83)
    profile = [(.332, .282, 0., .014, 0), (.343, .293, .001, .016, 0),
               (.348, .298, .005, .018, 0),
               *[(WIDTH, DEPTH, z, .018, 0) for z in (.012, .025, .046, .067, .090, .116,
                                                      .136, .153, .172, .191, .204, .213)],
               (.351, .301, .216, .018, 1), (.351, .301, .225, .018, 1),
               (.349, .299, RIM, .017, 1), (.341, .291, RIM, .014, 1),
               (.339, .289, .225, .013, 2), (.339, .289, .217, .013, 2),
               *[(.339, .289, z, .013, 2) for z in (.205, .18, .155, .130, .104, .078, .05, .027)],
               (.333, .283, .010, .012, 2), (.325, .275, .009, .011, 2)]
    body = upholstered_shell(BODY, profile, [cloth, folded, lining], box_path)
    cap = ((.339, .289, RIM, .016, 2), (.352, .303, RIM, .018, 2),
           (.356, .307, .225, .019, 2), (.356, .307, .212, .020, 2),
           (.358, .309, .209, .020, 1), (.362, .314, .210, .022, 1),
           (.363, .315, .214, .022, 1), (.363, .315, .217, .022, 0),
           (.362, .314, .231, .022, 0), (.360, .312, .234, .021, 0),
           (.355, .307, .237, .019, 0), (.345, .297, .2375, .017, 0))
    lid = upholstered_shell(LID, cap, [cloth, folded, lining], edge_path)

    parts = [body, lid]
    for side in (-1, 1):
        height = .150
        ends = [Vector((x, side * (DEPTH/2 + panel_y(x, WIDTH, height) - .00045), height))
                for x in (-.071, .071)]
        parts.extend(woven_handle(HANDLE, "衣物箱_织带双道回针", *ends, side, folded, thread,
                                  reach=.021, sag=.024))

        def cut_edge(x, z):
            normal = Vector((0, side, 0))
            point = Vector((x, side * (DEPTH/2 + panel_y(x, WIDTH, z)), z))
            return point, z, normal, Vector((1, 0, 0)), Vector((0, 0, 1))

        parts.append(fabric_lockstitch("衣物箱_裁片底边和拐角车线", thread, cut_edge,
                                       [("x", .015, -.146, .146),
                                        *(("s", x, .019, .211) for x in (-.150, .150))], .0032))
    return parts
