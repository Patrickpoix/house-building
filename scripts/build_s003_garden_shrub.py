"""A132 矮生溲疏的弧枝、对生叶及枝端白花。"""

from math import cos, pi, sin, tau
from random import Random

from mathutils import Vector

from build_s003_living import mesh_object, room_material


UP = Vector((0, 0, 1))
LEAF_COLOR = "叶片生长色"


def radial(angle):
    return Vector((cos(angle), sin(angle), 0))


class Surface:
    def __init__(self):
        self.points = []
        self.faces = []
        self.colors = []
        self.uvs = []

    def patch(self, points, faces, uv, colors=()):
        start = len(self.points)
        self.points.extend(points)
        self.faces.extend(tuple(start + i for i in face) for face in faces)
        self.uvs.extend(uv)
        self.colors.extend(colors)

    def object(self, name, material):
        obj = mesh_object(name, self.points, self.faces, [material])
        uv = obj.data.uv_layers.new(name="植物部位 UV")
        uv.uv.foreach_set("vector", [value for point in self.uvs for value in point])
        for face in obj.data.polygons:
            face.use_smooth = True
        if self.colors:
            layer = obj.data.color_attributes.new(name=LEAF_COLOR, type="FLOAT_COLOR", domain="POINT")
            layer.data.foreach_set("color", [value for color in self.colors for value in color])
            obj.data.color_attributes.active_color = layer
        return obj


def spray(origin, heading, reach, rise):
    def point(t):
        return origin + heading * reach * t**1.65 + UP * rise * sin(1.95 * t)
    return point


def branch(surface, point, base, tip, segments=12):
    rings = []
    sides = 6
    for index in range(segments + 1):
        t = index / segments
        tangent = (point(min(1, t + .01)) - point(max(0, t - .01))).normalized()
        u = tangent.cross(UP).normalized()
        v = tangent.cross(u)
        size = tip + (base - tip) * (1 - t)**1.35
        rings.extend(point(t) + size * (u * cos(k * tau / sides) + v * sin(k * tau / sides))
                     for k in range(sides))
    faces = [(r * sides + k, r * sides + (k + 1) % sides,
              (r + 1) * sides + (k + 1) % sides, (r + 1) * sides + k)
             for r in range(segments) for k in range(sides)]
    uv = []
    for row in range(segments):
        for side in range(sides):
            a, b = side / sides, (side + 1) / sides
            c, d = row / segments, (row + 1) / segments
            uv.extend(((a, c), (b, c), (b, d), (a, d)))
    caps = [tuple(reversed(range(sides))), tuple(range(segments*sides, (segments + 1)*sides))]
    for cap in caps:
        uv.extend((.5 + .5*cos(k*tau/sides), .5 + .5*sin(k*tau/sides)) for k in cap)
    surface.patch(rings, [*faces, *caps], uv)


def leaf(surface, origin, direction, length, width, tone):
    direction = direction.normalized()
    across = UP.cross(direction).normalized()
    normal = direction.cross(across)
    points = [origin]
    colors = [(.056*tone, .128*tone, .023*tone, 1)]
    uv = [(.5, 0.)]
    for i, t in enumerate((.13, .28, .41, .54, .67, .81, .92)):
        center = origin + direction * (length*t) - UP * (.20 * length * t**2)
        span = width * sin(pi*t)**.89 * (1.035 if i % 2 == 0 else .94)
        points.extend((center - across*span - .15*span*normal, center + .13*span*normal,
                       center + across*span - .15*span*normal))
        uv.extend(((0., t), (.5, t), (1., t)))
        colors.extend(((.045*tone, .111*tone, .017*tone, 1), (.070*tone, .149*tone, .029*tone, 1),
                       (.050*tone, .117*tone, .020*tone, 1)))
    points.append(origin + length*(direction - .20*UP))
    colors.append(colors[1])
    uv.append((.5, 1.))
    faces = [(0, 1, 2), (0, 2, 3)]
    for row in range(1, 19, 3):
        faces.extend(((row, row + 3, row + 4, row + 1), (row + 1, row + 4, row + 5, row + 2)))
    faces.extend(((19, 22, 20), (20, 22, 21)))
    surface.patch(points, faces, [uv[i] for face in faces for i in face], colors)


def bloom(surface, calyx, origin, axis, size, phase):
    u = axis.cross(Vector((0, 1, 0))).normalized()
    v = axis.cross(u)
    branch(calyx, lambda t: origin + axis*(.32*t - .10)*size, .095*size, .19*size, 2)
    for i in range(5):
        angle = phase + i*tau/5
        radial_axis = cos(angle)*u + sin(angle)*v
        tangent = axis.cross(radial_axis)
        base = origin + .14*size*radial_axis
        middle = origin + size*(.57*radial_axis + .22*axis)
        rim = origin + size*(.95*radial_axis + .47*axis)
        uv = ((.5, 0.), (0., .57), (.5, .55), (1., .57), (.14, .94), (.5, 1.), (.86, .94))
        faces = ((0, 1, 2), (0, 2, 3), (1, 4, 5, 2), (2, 5, 6, 3))
        surface.patch((base, middle - .30*size*tangent, middle - .03*size*axis, middle + .30*size*tangent,
                       rim - .15*size*tangent, rim + .08*size*radial_axis, rim + .15*size*tangent),
                      faces, [uv[index] for face in faces for index in face])


def foliage(surface, axis, point, rng, count, size):
    for k in range(count):
        t = .27 + .66*k/(count - 1)
        side = Vector((-axis.y, axis.x, 0))
        facing = axis if k % 2 else side
        for sign in (-1, 1):
            direction = sign*facing + .33*axis + rng.uniform(-.17, .81)*UP
            length = size * rng.uniform(.83, 1.17) * (1.12 - .33*t)
            leaf(surface, point(t), direction, length, .195*length, rng.uniform(.73, 1.28))


def inflorescence(stems, petals, point, heading, rng, length):
    axis = (.35*heading + UP).normalized()
    origin = point(.89)
    branch(stems, lambda t: origin + axis*length*t, .00075, .00024, 5)
    for i in range(9):
        azimuth = i*2.39996
        side = radial(azimuth)
        base = origin + axis*length*(.18 + .085*i)
        tip = base + (side*(.020 - .0016*i) + UP*.009)
        branch(stems, lambda t: base.lerp(tip, t), .00050, .00019, 3)
        size = rng.uniform(.0065, .0100) * (1 - .023*i)
        bloom(petals, stems, tip, (.55*side + .85*axis).normalized(), size, azimuth)


def garden_shrub():
    stems, greens, petals = Surface(), Surface(), Surface()
    rng = Random(132)
    for i in range(27):
        angle = i*2.39996 + rng.uniform(-.17, .17)
        heading = radial(angle)
        tier = (i % 9) / 8
        reach = rng.uniform(.23, .37) + .20*tier
        rise = rng.uniform(.36, .47) - .21*tier
        leader = spray(.045*heading, heading, reach, rise)
        branch(stems, leader, rng.uniform(.003, .005), .0008)
        foliage(greens, heading, leader, rng, 7, .062)
        for side in (-1, 1):
            twig_heading = radial(angle + side*rng.uniform(.54, 1.02))
            twig = spray(leader(rng.uniform(.46, .66)), twig_heading, rng.uniform(.105, .169), rng.uniform(.065, .129))
            branch(stems, twig, .0018, .00045, 8)
            foliage(greens, twig_heading, twig, rng, 4, .049)
            if (i + side) % 3 == 0:
                inflorescence(stems, petals, twig, twig_heading, rng, .052)
        if i % 5 != 1:
            inflorescence(stems, petals, leader, heading, rng, rng.uniform(.074, .105))
        if i % 3 == 0:
            lower_heading = radial(angle + .22)
            lower = spray(leader(.18), lower_heading, rng.uniform(.23, .31), rng.uniform(.075, .125))
            branch(stems, lower, .0027, .0004)
            foliage(greens, lower_heading, lower, rng, 7, .056)

    bark = room_material("溲疏_幼枝与花梗", (.089, .093, .034), .62)
    leaf_mat = room_material("溲疏_对生细齿叶", (.045, .111, .017), .52)
    flower_mat = room_material("溲疏_乳白花瓣", (.88, .86, .77), .63)
    shader = leaf_mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Specular IOR Level"].default_value = .29
    shader.inputs["Sheen Weight"].default_value = .07
    shader.inputs["Subsurface Weight"].default_value = .08
    color = leaf_mat.node_tree.nodes.new("ShaderNodeVertexColor")
    color.layer_name = LEAF_COLOR
    leaf_mat.node_tree.links.new(color.outputs["Color"], shader.inputs["Base Color"])
    flower_mat.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = .16
    return [stems.object("溲疏_根颈至花梗", bark), greens.object("溲疏_对生细齿叶片", leaf_mat),
            petals.object("溲疏_枝端五瓣白花", flower_mat)]
