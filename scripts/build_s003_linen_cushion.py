"""按四角缝合裁片和填充受力制作陶红亚麻靠垫。"""

from math import exp, pi, sin
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
from mathutils import Matrix, Vector

from build_s003_kitchen_everyday import tube
from build_s003_living import mesh_object, room_material
from check_s001_door_sweep import geometry, tree
from texture_s003_plain_weave import TILE, plain_weave_materials


CUSHION = "A168"
COVER = "靠垫_陶红亚麻前后裁片"
PIPING = "靠垫_亚麻细滚边"
DRAFT = (
    ((-.218, -.010, .018), (-.092, -.016, -.004), (.085, -.019, -.007), (.214, -.011, .022)),
    ((.214, -.011, .022), (.196, .028, .149), (.193, .072, .249), (.209, .113, .390)),
    ((-.212, .107, .404), (-.078, .111, .367), (.095, .101, .375), (.209, .113, .390)),
    ((-.218, -.010, .018), (-.187, .027, .154), (-.196, .075, .280), (-.212, .107, .404)),
)
SEAT, BACK = "坐垫_左", "背垫_左"
CONTACT_GAP = .00035


def cubic(points, t):
    a, b, c, d = points
    return (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t ** 2 * c + t ** 3 * d


def cushion():
    with TemporaryDirectory(prefix="house-cushion-weave-") as directory:
        fabric, = plain_weave_materials(Path(directory), CUSHION, "靠垫", (
            ("陶红平织亚麻", (.430, .187, .130), (.485, .220, .155)),
        ))
    welt = room_material("靠垫_同色亚麻包芯", (.163, .048, .026), .86)
    bottom, right, top, left = tuple(tuple(Vector(c) for c in side) for side in DRAFT)
    count = 72
    rows = [[None] * (count + 1) for _ in range(count + 1)]
    vertices, faces, parameters = [], [], []
    seam = []
    for side in (-1, 1):
        for j in range(count + 1):
            v = j / count
            for i in range(count + 1):
                u = i / count
                edge = i in (0, count) or j in (0, count)
                if side > 0 and edge:
                    continue
                # 四道缝边按裁片坐标放样，边界顶点由两张裁片共用。
                point = ((1 - v) * cubic(bottom, u) + v * cubic(top, u) +
                         (1 - u) * cubic(left, v) + u * cubic(right, v) -
                         ((1 - v) * ((1 - u) * bottom[0] + u * bottom[-1]) +
                          v * ((1 - u) * top[0] + u * top[-1])))
                corner = exp(-(min(u, 1 - u) + min(v, 1 - v)) / .025)
                point.x += (.0055 if u < .5 else -.0055) * corner
                point.z += (.0049 if v < .5 else -.0049) * corner
                if not edge:
                    spread = sin(pi * u) ** .77 * sin(pi * v) ** .67
                    fill = (.080 if side < 0 else .066) * (1.15 - .29 * v + .069 * (u - .5))
                    # 底部受压，填料向前面转移。靠背侧的上肩受力后略扁。
                    pressed = .014 * exp(-((u - .53) / .29) ** 2 - ((v - .66) / .30) ** 2) if side > 0 else 0
                    fold = 0.0
                    for anchor, slant, depth, decay in ((.24, .32, .031, .19), (.68, -.25, .025, .21),
                                                        (.84, -.29, .011, .13)):
                        lateral = (u - anchor - slant * v) / (.024 + .040 * v)
                        fold += depth * (exp(-lateral * lateral) - .63 * exp(-((lateral - 1.55) / 1.2) ** 2)) * exp(-v / decay)
                    top_fold = .016 * exp(-((u - .79 - .28 * (1 - v)) / .046) ** 2 - ((1 - v) / .22) ** 2)
                    point.y += side * spread * (fill - pressed) - spread * (fold + top_fold) * (1 if side < 0 else .5)
                    point.z -= .008 * spread * exp(-((v - .18) / .22) ** 2)
                rows[j][i] = len(vertices)
                vertices.append(point)
                parameters.append((u, v))
        if side < 0:
            seam = [*rows[0][:-1], *(row[-1] for row in rows[:-1]), *rows[-1][:0:-1],
                    *(row[0] for row in rows[:0:-1])]
        for j in range(count):
            for i in range(count):
                a, b = rows[j][i:i + 2]
                d, c = rows[j + 1][i:i + 2]
                faces.append((a, b, c, d) if side < 0 else (a, d, c, b))
    shell = mesh_object(COVER, vertices, faces, [fabric])
    uv = shell.data.uv_layers.new(name="裁片和经纬按米展开")
    for face in shell.data.polygons:
        face.use_smooth = True
        orientation = 1 if face.index < count ** 2 else -1
        for idx in face.loop_indices:
            u, v = parameters[shell.data.loops[idx].vertex_index]
            uv.data[idx].uv = (orientation * u * .438 / TILE, v * .416 / TILE)
    pipe = tube(PIPING, [vertices[i] for i in [*seam, seam[0]]], .00136, welt, sides=10)
    return [shell, pipe]


def sofa_contact(root, *, settle=False):
    from build_s003_kitchen_utensil_rail import collection_space

    depsgraph = bpy.context.evaluated_depsgraph_get()
    space = collection_space(root)
    local = space.inverted()
    sofa = bpy.context.scene.objects["living-sofa"]
    supports = {}
    for instance in depsgraph.object_instances:
        if instance.parent and instance.parent.original == sofa and instance.object.name in {SEAT, BACK}:
            supports[instance.object.name] = tree(geometry(instance.object), local @ instance.matrix_world)
    if set(supports) != {SEAT, BACK}:
        raise ValueError("找不到靠垫所需的左侧坐垫和靠背")
    pieces = [(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world.copy())
              for obj in root.instance_collection.all_objects if obj.type == "MESH"]
    points = [pose @ p for (coords, _), pose in pieces for p in coords]
    low = [p for p in points if p.z < .055]
    rear = [p for p in points if p.z > .065 and p.y > .06]

    def clearances(dy, dz):
        down, backward = Vector((0, 0, -1)), Vector((0, 1, 0))
        seat = [(p.z + dz - hit.z) for p in low
                if (hit := supports[SEAT].ray_cast(Vector((p.x, p.y + dy, .09)), down, .17)[0]) is not None]
        back = [(hit.y - p.y - dy) for p in rear
                if (hit := supports[BACK].ray_cast(Vector((p.x, -.06, p.z + dz)), backward, .40)[0]) is not None]
        if not seat or not back:
            raise ValueError("裁片无法与沙发两个承托面形成接触")
        return seat, back

    dy = dz = 0.0
    if settle:
        for _ in range(3):
            seat, back = clearances(dy, dz)
            dz += CONTACT_GAP - min(seat)
            dy += min(back) - CONTACT_GAP
    seat, back = clearances(dy, dz)
    if min(seat) < 0 or min(back) < 0 or max(min(seat), min(back)) > .00085:
        raise ValueError(f"靠垫离坐面 {min(seat)*1000:.2f} mm，离靠背 {min(back)*1000:.2f} mm")
    shift = Vector((0, dy, dz))
    for mesh, pose in pieces:
        part = tree(mesh, Matrix.Translation(shift) @ pose)
        if any(part.overlap(support) for support in supports.values()):
            raise ValueError("靠垫裁片或缝边与沙发表面穿插")
    print(f"靠垫与坐面最小间隔 {min(seat)*1000:.2f} mm，与靠背最小间隔 {min(back)*1000:.2f} mm。"
          f"小于 2 mm 的采样点分别为 {sum(g < .002 for g in seat)} 和 {sum(g < .002 for g in back)}。", flush=True)
    if settle:
        root.location += space.to_3x3() @ shift
        bpy.context.view_layer.update()
        print(f"靠垫沿本地 +Y 调整 {dy*1000:.1f} mm、竖向调整 {dz*1000:.1f} mm。", flush=True)
