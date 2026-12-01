"""制作棉毛圈挂巾、双折锁线和嵌套墙装弯杆。"""

from functools import partial
from math import cos, exp, pi, sin, tau
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import bpy
from mathutils import Vector

from build_s003_bookshelf_study import drill
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_linen import cloth_shell, fabric_lockstitch, linear_samples, smoothstep
from build_s003_living import room_material
from build_s003_reusable_openings import cut_mortise
from build_s003_sink_tap import turning
from texture_a019_study import RESOLUTION, save_image


TOWEL = "A158"
CLOTH, RAIL = "挂巾_棉毛圈与多臂横带裁片", "挂巾_折弯不锈钢承托杆"
WALL_CAP, WALL_BASE = "挂巾_弯杆外旋盖", "挂巾_墙装隐蔽底座"
GRUB = "挂巾_底部内六角紧定螺钉"
WIDTH, BACK, FRONT, HEM = .395, .205, .301, .0075
RAIL_Y, RAIL_RADIUS, HALF_THICKNESS = -.091, .01055, .00150
BEND = RAIL_RADIUS + HALF_THICKNESS + .000045
ARC = pi * BEND
LENGTH = BACK + ARC + FRONT
MOUNT_X, ELBOW = .230, .027
SETBACK = -.014
TILE = .0192
WOVEN = ((.014, .0165), (.0200, .0345), (.0377, .0405))


def hanging_path(x, s):
    if BACK <= s <= BACK + ARC:
        angle = (s - BACK) / BEND
        return Vector((x, RAIL_Y + BEND * cos(angle), BEND * sin(angle)))
    front = s > BACK
    edge = FRONT if front else BACK
    drop = s - BACK - ARC if front else BACK - s
    side = -1 if front else 1
    u = x / WIDTH
    release = 1 - exp(-(drop / .134) ** 2)
    wave = (.0068 * cos(tau * (1.56 * u + .17 * side)) +
            .0026 * cos(tau * (2.73 * u - .12 * side)))
    base = .0064 if front else .0031
    y = RAIL_Y + side * (BEND + release * (base + wave))
    z = -drop + release * (.0016 * cos(tau * (u - .09 * side)) + .00092 * u)
    return Vector((x * (1 - .006 * release) + .0011 * release * side * (drop / edge), y, z))


def cloth_point(x, s):
    point = hanging_path(x, s)
    d = .00008
    cross = (hanging_path(x + d, s) - hanging_path(x - d, s)).normalized()
    along = (hanging_path(x, s + d) - hanging_path(x, s - d)).normalized()
    normal = along.cross(cross).normalized()
    edge = min(WIDTH / 2 - abs(x), s, LENGTH - s)
    seam = .00057 * (1 - smoothstep((edge - HEM + .00135) / .00135))
    fold = .00068 * (1 - smoothstep(edge / .00125))
    pressed = .00058 if dye(x, s) == 1 else 0
    return (point + normal * (HALF_THICKNESS + seam - fold - pressed),
            point - normal * (HALF_THICKNESS - .36 * fold - pressed), normal, cross, along)


def dye(x, s):
    distance = min(s, LENGTH - s)
    if WIDTH / 2 - abs(x) < HEM or distance < HEM:
        return 2
    return int(any(low <= distance < high for low, high in WOVEN))


def terry_finish(output):
    packed = partial(save_image, output=output, pack=True)
    steps = np.arange(RESOLUTION, dtype=np.float32) * (16 / RESOLUTION)
    v = steps[:, None]
    pitch = 2 * TILE / 16
    u = steps[None, :]
    warp = np.cos(pi * (3 * u + .5)) ** 8
    weft = np.cos(pi * (4 * v + .5)) ** 8
    over = (np.floor(3 * u).astype(int) + np.floor(4 * v).astype(int)) % 2
    weave = .00015 * np.maximum(warp * (.55 + .45 * over), weft * (1 - .45 * over))
    pile = weave.copy()
    # 相邻经路向相反方向靠拢。圆冠的两脚进入地组织，股纱在冠顶连续通过。
    for phase in (0, 1):
        sign = 1 - 2 * phase
        x = (u + .5 * phase) % 1 - .5
        y = (v - phase + 1) % 2 - 1
        lean = .16 + .073 * np.sin(tau * (np.floor(u + .5 * phase) + .5) / 4)
        for angle in np.linspace(0, pi, 37):
            crown = sin(angle)
            cx = sign * (lean * crown + .052 * cos(angle))
            cy = .29 * cos(angle) + sign * .20 * crown
            yarn_radius = .138 + .012 * cos(11 * angle)
            distance = ((x - cx) ** 2 + (y - cy) ** 2) / yarn_radius ** 2
            height = .00054 * crown + pitch * yarn_radius * np.sqrt(np.maximum(1 - distance, 0))
            pile = np.maximum(pile, np.where(distance < 1, height, 0))

    def maps_finish(tag, heights, color, normal_strength):
        height = heights.astype(np.float32)
        step = 2 * TILE / RESOLUTION
        dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) / step
        dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) / step
        direction = np.stack((-dx, -dy, np.ones_like(height)), axis=-1)
        direction /= np.linalg.norm(direction, axis=-1, keepdims=True)
        lift = height / float(np.max(height))
        tint = np.asarray(color, dtype=np.float32) * (.88 + .12 * lift[:, :, None])
        mat = room_material(tag, color, .83)
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes["Principled BSDF"]
        shader.inputs["Sheen Weight"].default_value = .26
        shader.inputs["Specular IOR Level"].default_value = .24
        normal = nodes.new("ShaderNodeNormalMap")
        normal.inputs["Strength"].default_value = normal_strength
        for label, socket, data, noncolor in (
                ("BaseColor", shader.inputs["Base Color"], tint, False),
                ("Roughness", shader.inputs["Roughness"], (.89 - .11 * lift), True),
                ("Normal", normal.inputs["Color"], .5 + .5 * direction, True)):
            tex = nodes.new("ShaderNodeTexImage")
            tex.image = packed(f"{TOWEL}_{tag}_{label}", data, noncolor)
            links.new(tex.outputs["Color"], socket)
        links.new(normal.outputs["Normal"], shader.inputs["Normal"])
        return mat

    return (
        maps_finish("麦灰棉毛圈", pile, (.50, .427, .314), .62),
        maps_finish("浅橄榄平织棉带", weave, (.285, .318, .225), .45),
        maps_finish("麦灰压实折边", weave, (.445, .378, .275), .36),
    )


def terry_panel(materials):
    half = WIDTH / 2
    xs = linear_samples(-half, half, 64,
                        [side * (half - d) for side in (-1, 1) for d in (.00125, HEM - .00135, HEM)])
    bands = (0, .00125, HEM - .00135, HEM, *(end for pair in WOVEN for end in pair))
    ss = linear_samples(0, LENGTH, 120,
                        [*bands, *(LENGTH - v for v in bands), *(BACK + ARC * i / 48 for i in range(49))])
    panel = cloth_shell(CLOTH, materials, cloth_point, xs, ss, TILE, dye, "挂巾同尺度经纬", edge_material=2)
    inner = HEM - .00117
    lines = (
        *(("s", side * (half - inner), inner, LENGTH - inner) for side in (-1, 1)),
        *(("x", end, -half + inner, half - inner) for end in (inner, LENGTH - inner)),
    )
    cotton = room_material("挂巾_原色双折棉线", (.44, .373, .282), .81)
    seam = fabric_lockstitch("挂巾_四边双折锁线", cotton, cloth_point, lines, .00285)
    return panel, seam


def wall_assembly(metal):
    mount = room_material("挂巾_隐藏拉丝钢底座", (.39, .37, .33), .44, 1)
    points = [(-MOUNT_X, -.0123, 0), (-MOUNT_X, RAIL_Y + ELBOW, 0)]
    for i in range(1, 31):
        angle = pi * i / 60
        points.append((-MOUNT_X + ELBOW * (1 - cos(angle)), RAIL_Y + ELBOW * (1 - sin(angle)), 0))
    points.extend(((0, RAIL_Y, 0), (MOUNT_X - ELBOW, RAIL_Y, 0)))
    for i in range(1, 31):
        angle = pi * i / 60
        points.append((MOUNT_X - ELBOW * (1 - sin(angle)), RAIL_Y + ELBOW * (1 - cos(angle)), 0))
    points.append((MOUNT_X, -.0123, 0))
    parts = [tube(RAIL, points, RAIL_RADIUS, metal, sides=64, brush_tile=tau * RAIL_RADIUS)]
    plate_shape = ((.00025, 0), (.0137, 0), (.0142, .00040), (.0142, .00382),
                   (.0138, .00425), (.01162, .00425), (.01162, .01485),
                   (.01074, .01485), (.01074, .0059), (.00025, .0059))
    collar_shape = ((.01177, .00436), (.01362, .00436), (.01450, .00482),
                    (.01465, .00555), (.01442, .0074), (.01330, .0099),
                    (.01243, .0138), (.01204, .0185), (.01187, .0194),
                    (.01069, .0194), (.01069, .0151), (.01177, .0151))
    for side in (-1, 1):
        x = side * MOUNT_X
        for name, shape, material in ((WALL_BASE, plate_shape, mount), (WALL_CAP, collar_shape, metal)):
            part = turning(name, shape, material, sides=80)
            part.location = (x, 0, 0)
            part.rotation_euler.x = pi / 2
            if name == WALL_BASE:
                drill(part, [((x + dx, -.0036, 0), .00215, .0084) for dx in (-.0074, .0074)],
                      (pi / 2, 0, 0), mount, sides=40)
            hole = .00140 if name == WALL_BASE else .00166
            drill(part, [((x, SETBACK, -.0121), hole, .0049)], (0, 0, 0), material, sides=36)
            parts.append(part)
        lock = turning(GRUB, ((.00149, -.01230), (.00153, -.01216), (.00153, -.01107),
                              (.00118, -.01063), (.00092, -.01059)), mount,
                       origin=(x, SETBACK, 0), sides=52, solid=True)
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=.00088, depth=.0014,
                                           location=(x, SETBACK, -.01239))
        cutter = bpy.context.object
        cutter.data.materials.append(mount)
        cut_mortise(lock, cutter)
        parts.append(lock)
    return parts


def hand_towel(metal):
    with TemporaryDirectory(prefix="house-terry-pbr-") as folder:
        materials = terry_finish(Path(folder))
    parts = [*terry_panel(materials), *wall_assembly(metal)]
    bpy.context.view_layer.update()
    return parts
