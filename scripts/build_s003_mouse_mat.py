"""制作织面防滑鼠标垫，使用窗桌已有鼠标核对接触与移动余量。"""

import argparse
from bisect import bisect_right
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_s003_baking_and_serving import rounded_outline
from build_s003_bedroom import STAGES
from build_s003_brewing_and_care import countertop_z
from build_s003_cooktop import scene_camera
from build_s003_lived_in import ring_surface
from build_s003_living import mesh_object, place_new, room_material, textile


ASSET = 'A296'
WIDTH, DEPTH, RADIUS = 0.205, 0.238, 0.014
TOP = 0.0035
THREAD_INSET = 0.0021


def layer(name, material, sections):
    rings = [[(x, y, z) for x, y in rounded_outline(WIDTH + 2 * inset, DEPTH + 2 * inset, RADIUS + inset)]
             for inset, z in sections]
    part = ring_surface(name, rings, [material], caps=(True, True))
    for loop in part.data.loops:
        x, y, _ = part.data.vertices[loop.vertex_index].co
        part.data.uv_layers.active.data[loop.index].uv = (0.5 + x / 0.16, 0.5 + y / 0.16)
    return part


def binding_stitches(material):
    outline = [Vector((x, y, TOP + 0.00015)) for x, y in
               rounded_outline(WIDTH - 2 * THREAD_INSET, DEPTH - 2 * THREAD_INSET, RADIUS - THREAD_INSET)]
    outline.append(outline[0])
    arc = [0.0]
    for first, last in zip(outline, outline[1:]):
        arc.append(arc[-1] + (last - first).length)

    def at(distance):
        segment = bisect_right(arc, distance) - 1
        return outline[segment].lerp(outline[segment + 1], (distance - arc[segment]) / (arc[segment + 1] - arc[segment]))

    vertices, faces = [], []
    count = round(arc[-1] / 0.00205)
    for i in range(count):
        start = (i + 0.12) * arc[-1] / count
        first, last = at(start), at(start + 0.00130)
        right = (last - first).cross(Vector((0, 0, 1))).normalized() * 0.00014
        faces.append(tuple(range(len(vertices), len(vertices) + 4)))
        vertices.extend((first + right, last + right, last - right, first - right))
    result = mesh_object('鼠标垫_连续外圈短针车线', vertices, faces, [material])
    uv = result.data.uv_layers.new(name='车线UV')
    for loop in result.data.loops:
        x, y, _ = vertices[loop.vertex_index]
        uv.data[loop.index].uv = (0.5 + x / WIDTH, 0.5 + y / DEPTH)
    return result


def mouse_mat():
    fabric = textile('鼠标垫_松针绿平织表布', (0.092, 0.151, 0.123))
    rubber = room_material('鼠标垫_石墨防滑弹性底', (0.035, 0.039, 0.035), 0.77)
    thread = room_material('鼠标垫_浅苔色包边涤纶线', (0.218, 0.272, 0.194), 0.74)
    bottom = layer('鼠标垫_防滑橡胶底片', rubber, ((-0.0015, 0), (-0.0006, 0.00042),
                   (-0.0004, 0.00150), (0, 0.00233)))
    top = layer('鼠标垫_圆角平织面层', fabric, ((0, 0.00233), (0, 0.00282),
                (-0.00030, 0.00327), (-0.00087, TOP)))
    return [bottom, top, binding_stitches(thread)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'kitchen-pastry-brush/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'dining-mouse-mat/house.blend')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    x, y = 6.186, 9.513
    z = countertop_z(scene.objects['A183'], x, y)
    place_new(ASSET, mouse_mat(), (x, y, z))
    mouse = scene.objects['A254']
    mouse.location.x = x
    mouse.location.z = z + TOP
    scene_camera(scene, 'dining-window-mouse-mat', (6.33, 9.112, 1.32), (x, y, z + 0.015), 53)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
