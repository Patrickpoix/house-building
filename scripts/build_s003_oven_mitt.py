"""用夹棉双裁片、贯通手腔和真实斜绗线制作 A219。"""

from math import cos, pi, sin, sqrt
from pathlib import Path
from tempfile import TemporaryDirectory

from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt, intersect_point_line

from build_s003_kitchen_everyday import tube
from build_s003_kitchen_linen import fabric_lockstitch, smoothstep
from build_s003_lived_in import ring_surface
from build_s003_living import mesh_object, room_material, textile
from texture_s003_plain_weave import TILE, plain_weave_materials


MITT = "A219"
PANEL = "隔热手套_夹棉内外裁片"
SEAM = "隔热手套_连续折边与开口包绳"
QUILT = "隔热手套_双向绗缝锁线"
TAB = "隔热手套_棉带挂耳"
CUFF = -.151
EDGE_STEPS = 10
MOUTH_STEPS = 44
DIAGONAL = sqrt(.5)
QUILT_PITCH = .0215
FIRST_QUILT = CUFF + .020


def cutting_outline():
    points = [Vector(p) for p in
              ((-.052, CUFF), (.052, CUFF), (.055, -.125), (.053, -.103), (.053, -.082),
               (.063, -.062), (.103, -.047), (.118, -.023), (.110, -.004), (.089, .001),
               (.064, -.007), (.056, -.000), (.061, .045), (.054, .099), (.036, .136),
               (.005, .155), (-.025, .155), (-.050, .137), (-.062, .105), (-.064, .048),
               (-.060, -.011), (-.059, -.070), (-.055, -.115))]
    result = []
    for i, b in enumerate(points):
        a, c, d = (points[j % len(points)] for j in (i - 1, i + 1, i + 2))
        count = MOUTH_STEPS if i == 0 else EDGE_STEPS
        for sample in range(count):
            t = sample / count
            point = (b.lerp(c, t) if i == 0 else
                     .5 * (2*b + (-a+c)*t + (2*a-5*b+4*c-d)*t*t + (-a+3*b-3*c+d)*t*t*t))
            result.append(point)
    return result


def panel_levels(point, hem):
    x, y = point
    distances = []
    for a, b in hem:
        hit, t = intersect_point_line(point, a, b)
        distances.append((point - (a if t < 0 else b if t > 1 else hit)).length)
    swell = smoothstep(min(distances) / .044)**.64
    # 下片被台面压平，上片的弧度留给夹棉、手腔和绗线收紧。
    center = .0136 + .0014*sin(24*y) + .0011*sin(33*x + 7*y)
    cuff_release = smoothstep((-.112 - y) / .039)
    seam_a = (DIAGONAL*(x + y) + .004) / QUILT_PITCH
    seam_b = (DIAGONAL*(x - y) - .007) / QUILT_PITCH
    loft = abs(sin(pi*seam_a)*sin(pi*seam_b))**.70
    quilting = smoothstep((y - FIRST_QUILT) / .018)
    top = center + .0019 + swell * (.0190 + .00145*loft*quilting)
    bottom = (center - .0014)*(1 - swell) + swell*.0006
    # 袖口在两条侧缝之间自然塌低，保持连续弧面及衣料厚度。
    across = x / .052
    bow = max(0., 1 - across**2)
    cuff_top = center + .0019 + bow*(.0082 + .0026*across)
    cuff_bottom = center - .0014 - .0090*bow
    top = top*(1 - cuff_release) + cuff_top*cuff_release
    bottom = bottom*(1 - cuff_release) + cuff_bottom*cuff_release
    thickness = .00105 + .0034*swell*(1 - .84*cuff_release)
    return top, bottom, top - thickness, bottom + thickness


def panels(outline, outer, lining):
    seeds = [Vector((i*.0029 + (j % 2)*.00145, j*.00272 + .0009))
             for i in range(-23, 43) for j in range(-55, 59)]
    indexes = list(range(len(outline)))
    points, _, triangles, origins, _, _ = delaunay_2d_cdt(outline + seeds, [], [indexes], 1, 1e-8)
    hem_points = outline[MOUTH_STEPS:] + outline[:1]
    hem = list(zip(hem_points, hem_points[1:]))
    outline_index = {original: i for i, group in enumerate(origins) for original in group if original < len(outline)}
    active = sorted({i for triangle in triangles for i in triangle})
    count = len(active)
    levels = [panel_levels(points[i], hem) for i in active]
    local = {original: i for i, original in enumerate(active)}
    vertices = [(*points[i], levels[row][layer]) for layer in range(4) for row, i in enumerate(active)]
    faces, slots = [], []
    for layer in range(4):
        reverse = layer in (1, 2)
        for triangle in triangles:
            face = tuple(local[i] + layer*count for i in triangle)
            faces.append(face[::-1] if reverse else face)
            slots.append(int(layer >= 2))
    for edge in indexes:
        u = local[outline_index[edge]]
        v = local[outline_index[(edge + 1) % len(indexes)]]
        for layer, offset, slot in ((0, 2, 0), (3, 1, 1)):
            faces.append((v + layer*count, u + layer*count, u + offset*count, v + offset*count))
            slots.append(slot)
    body = mesh_object(PANEL, vertices, faces, [outer, lining])
    uv = body.data.uv_layers.new(name="斜纹裁片UV")
    for face, slot in zip(body.data.polygons, slots, strict=True):
        face.material_index = slot
        face.use_smooth = True
        for i in face.loop_indices:
            x, y, _ = vertices[body.data.loops[i].vertex_index]
            uv.data[i].uv = (x / TILE, y / TILE)
    rim = [local[outline_index[i]] for i in indexes]
    outer_top = BVHTree.FromPolygons(vertices[:count], faces[:len(triangles)], all_triangles=True)
    return body, rim, vertices, count, outer_top


def quilt_lines(outline):
    rotated = [(DIAGONAL*(p.x + p.y), DIAGONAL*(p.y - p.x)) for p in outline]
    outline_edges = list(zip(rotated, rotated[1:] + rotated[:1]))
    for axis, fixed, offset in (("s", 0, -.004), ("x", 1, -.007)):
        for i in range(-11, 12):
            value = offset + i * QUILT_PITCH
            crossings = []
            for a, b in outline_edges:
                if min(a[fixed], b[fixed]) <= value < max(a[fixed], b[fixed]):
                    t = (value - a[fixed]) / (b[fixed] - a[fixed])
                    other = 1 - fixed
                    crossings.append(a[other] + t*(b[other] - a[other]))
            crossings.sort()
            for low, high in zip(crossings[::2], crossings[1::2], strict=True):
                start = max(low + .0038, FIRST_QUILT / DIAGONAL - value)
                stop = high - .0038
                if stop - start > .0074:
                    yield axis, value, start, stop


def quilt(outline, surface):
    thread = room_material("隔热手套_同色棉锁线", (.342, .136, .061), .91)
    down = Vector((0., 0., -1.))
    cross = Vector((DIAGONAL, DIAGONAL, 0.))

    def fabric_point(u, v):
        x, y = DIAGONAL*(u-v), DIAGONAL*(u+v)
        point, normal, _, _ = surface.ray_cast(Vector((x, y, .09)), down)
        along = (cross - cross.dot(normal)*normal).normalized()
        return point, None, normal, along, normal.cross(along)

    return fabric_lockstitch(QUILT, thread, fabric_point, quilt_lines(outline), .0031)


def hanging_loop(binding, side):
    def join(y):
        for a, b in zip(side, side[1:]):
            if a.y >= y >= b.y:
                point = a.lerp(b, (y - a.y) / (b.y - a.y))
                point.x += .001
                return tuple(point)
        raise ValueError("挂带接点未落入袖口侧缝")

    route = [join(-.129), (-.060, -.131, .009), (-.069, -.135, .0042),
             (-.075, -.141, .0016), (-.076, -.147, .0011), (-.074, -.152, .0011),
             (-.069, -.154, .0011), (-.064, -.153, .0016), (-.060, -.150, .0032),
             (-.056, -.145, .008), join(-.141)]
    rings = []
    for i, loc in enumerate(route):
        before, after = Vector(route[max(i - 1, 0)]), Vector(route[min(i + 1, len(route) - 1)])
        along = after - before
        cross = Vector((along.y, -along.x, 0.)).normalized()
        rings.append([Vector(loc) + x*cross + Vector((0., 0., z))
                      for x, z in ((-.0031, -.00055), (.0031, -.00055), (.0031, .00055), (-.0031, .00055))])
    return ring_surface(TAB, rings, [binding], caps=(True, True))


def oven_mitt():
    with TemporaryDirectory(prefix="house-mitt-cotton-") as source:
        outer, = plain_weave_materials(Path(source), MITT + "_斜纹", "隔热手套", (
            ("焦糖染纱", (.359, .160, .072), (.305, .123, .052)),
        ), twill=True)
        lining, = plain_weave_materials(Path(source), MITT + "_平织", "隔热手套", (
            ("泥灰内衬", (.244, .165, .115), (.209, .137, .094)),
        ))
    binding = textile("隔热手套_同色棉斜裁边带", (.292, .124, .053))
    for fabric, tint in ((outer, (.49, .27, .15)), (lining, (.38, .28, .20)),
                         (binding, (.45, .24, .13))):
        shader = fabric.node_tree.nodes["Principled BSDF"]
        shader.inputs["Sheen Weight"].default_value = .10
        shader.inputs["Sheen Tint"].default_value = (*tint, 1.)
    outline = cutting_outline()
    body, rim, vertices, count, surface = panels(outline, outer, lining)
    edge = [(Vector(vertices[i]) + Vector(vertices[i+count]))*.5
            for i in rim[MOUTH_STEPS:] + rim[:1]]
    mouth = rim[:MOUTH_STEPS+1]
    cuff = [(Vector(vertices[i]) + Vector(vertices[i+2*count]))*.5 for i in mouth]
    cuff += [(Vector(vertices[i+count]) + Vector(vertices[i+3*count]))*.5 for i in reversed(mouth)]
    bindings = [tube(SEAM, edge, .0017, binding, 10),
                tube("隔热手套_椭圆袖口收边", [*cuff, cuff[0]], .00145, binding, 10)]
    return [body, *bindings, quilt(outline, surface), hanging_loop(binding, edge)]
