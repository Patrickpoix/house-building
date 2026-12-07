"""复验玻璃量杯的实容刻度、握持开口及正式台面承托。"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_kitchen_modules import WORKTOP
from build_s003_measuring_and_fastening import JUG, JUG_BODY, JUG_FOOT_RADIUS
from build_s003_sink_basin import BASIN
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots, mat_height
from check_s003_counter_stool import collection_space, shapes
from render_s003_review import main as render


UP = Vector((0, 0, 1))
OUT = Vector((sin(.017), -cos(.017), 0))
RIGHT = Vector((1, 0, 0))


def inspect_glb(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    objects = bpy.context.scene.objects
    graph = bpy.context.evaluated_depsgraph_get()
    body = objects[JUG_BODY]
    shape = tree(geometry(body.evaluated_get(graph)), body.matrix_world)
    bottom = shape.ray_cast(.030 * UP, -UP, .04)[0].z
    marks = []
    for volume in range(50, 501, 50):
        tick = objects[f'量杯_{volume}mL刻线']
        points = [tick.matrix_world @ vert.co for vert in tick.data.vertices]
        height = (max(point.z for point in points) + min(point.z for point in points)) / 2
        marks.append((volume, height))
        for point in points:
            radial = Vector((point.x, point.y, 0)).normalized()
            surface = shape.ray_cast(point + .001 * radial, -radial, .002)[0]
            if surface is None or abs((point - surface).dot(radial)) > .00025:
                raise ValueError(f'{volume} mL 刻线脱离杯壁')

    errors = []
    for volume, height in marks:
        levels = np.linspace(bottom + .00001, height, 321)
        radii = [shape.ray_cast(z * UP, OUT, .08)[0].xy.length for z in levels]
        measured = np.trapezoid(pi * np.square(radii), levels) * 1e6
        errors.append(abs(measured - volume))
    if max(errors) > 1:
        raise ValueError(f'量杯刻度最大容积误差 {max(errors):.2f} mL')

    widths, thickness = [], []
    for z in (.050, .060, .070):
        sample = .073 * RIGHT + z * UP
        left = shape.ray_cast(sample, -RIGHT, .032)[0]
        right = shape.ray_cast(sample, RIGHT, .032)[0]
        if left is None or right is None:
            raise ValueError('玻璃握把或杯壁未形成可握持外形')
        widths.append((right - left).length)
        inner = shape.ray_cast(z * UP, OUT, .08)[0]
        outer = shape.ray_cast(z * UP + .080 * OUT, -OUT, .045)[0]
        thickness.append((outer - inner).length)
    if min(widths) < .020 or not all(.0024 < value < .0040 for value in thickness):
        raise ValueError(f'握持开口或杯壁厚度偏离设计（米），开口 {widths}，杯壁 {thickness}')
    print(f'十条实容刻线最大偏差 {max(errors):.2f} mL，三处握把水平开口最少 '
          f'{min(widths)*1000:.2f} mm，杯壁厚度 {min(thickness)*1000:.2f}–{max(thickness)*1000:.2f} mm。',
          flush=True)


def inspect_room(root):
    graph = bpy.context.evaluated_depsgraph_get()
    worktop, = linked_asset_roots(WORKTOP, None)
    basin, = linked_asset_roots(BASIN, None)
    pose = collection_space(root)
    body = shapes(root.instance_collection.all_objects, graph, pose)[JUG_BODY]
    surfaces = shapes(worktop.instance_collection.all_objects, graph, collection_space(worktop)).values()
    sink_surfaces = shapes(basin.instance_collection.all_objects, graph, collection_space(basin)).values()
    gaps = []
    for i in range(8):
        theta = tau * i / 8
        point = pose @ (JUG_FOOT_RADIUS * Vector((cos(theta), sin(theta), 0)))
        sole = body.ray_cast(point - .004 * UP, UP, .008)[0]
        height = mat_height(surfaces, point)
        if sole is None or height is None:
            raise ValueError('量杯圈足悬空')
        gaps.append(abs(sole.z - height))
    if max(gaps) > .00015 or any(body.overlap(part) for part in sink_surfaces):
        raise ValueError(f'圈足接触或水槽净空异常，最大贴台误差 {max(gaps)*1000:.3f} mm')
    print(f'量杯圈足八点贴台，最大误差 {max(gaps)*1000:.3f} mm，与水槽无相交。', flush=True)


def main():
    parser = argparse.ArgumentParser()
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--glb', type=Path)
    source.add_argument('--candidate', type=Path)
    parser.add_argument('--render', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.glb:
        inspect_glb(args.glb)
        return
    root, = linked_asset_roots(JUG, args.candidate)
    inspect_room(root)
    if args.render:
        sys.argv = ['blender', '--', 'kitchen-measuring-jug', '--output', str(args.render), '--prefix', '',
                    '--device', 'CUDA', '--width', '1320', '--samples', '44',
                    '--focus-zone', '6.7', '7.7', '9.82', '9.82']
        render()


if __name__ == '__main__':
    main()
