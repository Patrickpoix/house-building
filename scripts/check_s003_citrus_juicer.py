"""检查压汁器的通槽、可提瓷件与实际台面承托。"""

import argparse
from math import cos, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_kitchen_modules import WORKTOP
from build_s003_measuring_and_fastening import (DRAIN_STARTS, DRAIN_WIDTH, FILTER_ANGLES, JUICER,
                                               JUICER_BOWL, JUICER_FILTER, JUICER_FOOT, JUICER_SEAT)
from check_s003_breakfast_plate import linked_asset_roots, mat_height
from check_s003_counter_stool import collection_space, shapes
from render_s003_review import main as render


UP = Vector((0, 0, 1))


def inspect_glb(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    objects = bpy.context.scene.objects
    graph = bpy.context.evaluated_depsgraph_get()
    parts = shapes(objects, graph, Matrix.Identity(4))
    tray, bowl = parts[JUICER_FILTER], parts[JUICER_BOWL]
    for start in DRAIN_STARTS:
        angle = tau * (start + DRAIN_WIDTH / 2) / len(FILTER_ANGLES)
        for offset in (-.018, 0, .018):
            point = .037 * Vector((cos(angle + offset), sin(angle + offset), 0))
            if tray.ray_cast(point + .060 * UP, -UP, .040)[0] is not None:
                raise ValueError(f'第 {start} 列滤槽没有形成有效通路')
            if bowl.ray_cast(point + .029 * UP, -UP, .026)[0] is None:
                raise ValueError('落汁槽下方未通向接汁碗')
    gaps = []
    for angle in (0, .8, 1.6, 2.4, 3.9, 4.7, 5.5):
        point = JUICER_SEAT * Vector((cos(angle), sin(angle), 0))
        seat = bowl.ray_cast(point + .051 * UP, -UP, .022)[0]
        filter_base = tray.ray_cast(point + .026 * UP, UP, .017)[0]
        if seat is None or filter_base is None:
            raise ValueError('瓷件和接汁碗的承托肩未对齐')
        gaps.append(filter_base.z - seat.z)
    if max(map(abs, gaps)) > .00035:
        raise ValueError(f'滤件承插间距异常（米） {gaps}')
    for height in (.001, .006, .014, .024):
        lift = shapes([objects[JUICER_FILTER]], graph, Matrix.Translation(height * UP))[JUICER_FILTER]
        if lift.overlap(bowl):
            raise ValueError(f'滤件上提 {height*1000:.0f} mm 时碰到接汁碗')
    nose = Vector((-.061, 0, .054))
    if tray.ray_cast(nose, -UP, .026)[0] or bowl.ray_cast(nose, -UP, .026)[0] is None:
        raise ValueError('滤盘挡住导流嘴或导流嘴未延伸出碗口')
    print(f'{len(DRAIN_STARTS)} 道滤槽贯通，瓷件七点最大承插误差 {max(map(abs, gaps))*1000:.3f} mm，'
          '上提四段与导流嘴通过。', flush=True)


def inspect_room(root):
    graph = bpy.context.evaluated_depsgraph_get()
    worktop, = linked_asset_roots(WORKTOP, None)
    pose = collection_space(root)
    bowl = shapes(root.instance_collection.all_objects, graph, pose)[JUICER_BOWL]
    surfaces = shapes(worktop.instance_collection.all_objects, graph, collection_space(worktop)).values()
    gaps = []
    for i in range(8):
        theta = tau * i / 8
        point = pose @ (JUICER_FOOT * Vector((cos(theta), sin(theta), 0)))
        sole = bowl.ray_cast(point - .004 * UP, UP, .008)[0]
        height = mat_height(surfaces, point)
        if sole is None or height is None:
            raise ValueError('接汁碗圈足悬空')
        gaps.append(abs(sole.z - height))
    if max(gaps) > .00015:
        raise ValueError(f'接汁碗最大贴台误差 {max(gaps)*1000:.3f} mm')
    print(f'接汁碗圈足八点贴台，最大误差 {max(gaps)*1000:.3f} mm。', flush=True)


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--glb', type=Path)
    mode.add_argument('--candidate', type=Path)
    parser.add_argument('--render', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.glb:
        inspect_glb(args.glb)
        return
    root, = linked_asset_roots(JUICER, args.candidate)
    inspect_room(root)
    if args.render:
        sys.argv = ['blender', '--', 'kitchen-citrus-juicer', '--output', str(args.render), '--prefix', '',
                    '--device', 'CUDA', '--width', '1320', '--samples', '44',
                    '--focus-zone', '8.88', '7.88', '9.82', '8.95']
        render()


if __name__ == '__main__':
    main()
