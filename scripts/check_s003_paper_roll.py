"""核对厨房纸卷的换卷净空、起撕边及实际台面承托。"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_kitchen_modules import WORKTOP
from build_s003_serving_and_stationery import CORE_INNER, PAPER_TOWEL, ROLL_BASE, ROLL_RADIUS, ROLL_TOP
from check_s001_door_sweep import geometry
from check_s003_breakfast_plate import linked_asset_roots, mat_height
from check_s003_counter_stool import collection_space, shapes
from render_s003_review import main as render


UP = Vector((0, 0, 1))
BODY = '擦手纸_细层纸卷'
CORE = '擦手纸_独立牛皮纸贯通芯'
TAIL = '擦手纸_连续卷出的柔弧纸端'
BASE = '擦手纸架_收肩实木浅座'
SOLE = '擦手纸架_内缩整圈止滑底'
SPINDLE = '擦手纸架_内置留隙立杆'
GRIP = '擦手纸架_圆弧金属提环'
SLEEVE = '擦手纸架_立杆顶端压入基座'


def inspect_glb(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    parts = shapes(scene.objects, graph, Matrix.Identity(4))
    for left, right in ((GRIP, SLEEVE), (SPINDLE, SLEEVE), (BASE, SPINDLE), (BASE, SOLE),
                        (BODY, CORE), (BODY, TAIL)):
        if not parts[left].overlap(parts[right]):
            raise ValueError(f'{left} 和 {right} 未接合')
    projection = []
    for name in (SPINDLE, GRIP, SLEEVE):
        obj = scene.objects[name].evaluated_get(graph)
        coords, _ = geometry(obj)
        projection.extend((obj.matrix_world @ pos).xy.length for pos in coords)
    clearance = CORE_INNER - max(projection)
    if clearance < .003:
        raise ValueError(f'上提换卷净空只有 {clearance*1000:.2f} mm')
    for step in range(8):
        angle = tau * step / 8
        radial = Vector((cos(angle), sin(angle), 0))
        cut = parts[BODY].ray_cast(.037 * radial + (ROLL_TOP + .002) * UP, -UP, .004)[0]
        seat = parts[BASE].ray_cast(.047 * radial + (ROLL_BASE + .002) * UP, -UP, .004)[0]
        if cut is None or seat is None or abs(seat.z - ROLL_BASE) > .00010:
            raise ValueError('细层纸卷的上缘或木底座承托不完整')
    angle = pi * 1.28
    tangent = Vector((-sin(angle), cos(angle), 0))
    radial = Vector((cos(angle), sin(angle), 0))
    sample = ROLL_RADIUS * radial + .034 * tangent + .13 * UP
    tail = parts[TAIL].ray_cast(sample + .040 * radial, -radial, .047)[0]
    if tail is None or tail.xy.length - ROLL_RADIUS < .006:
        raise ValueError('纸端未能从卷面张开形成抓持余量')
    print(f'侧提环与座接合，纸芯竖提净空 {clearance*1000:.2f} mm，纸端离卷 {1000*(tail.xy.length - ROLL_RADIUS):.2f} mm。', flush=True)


def inspect_room(root):
    graph = bpy.context.evaluated_depsgraph_get()
    worktop, = linked_asset_roots(WORKTOP, None)
    pose = collection_space(root)
    foot = shapes(root.instance_collection.all_objects, graph, pose)[SOLE]
    surfaces = list(shapes(worktop.instance_collection.all_objects, graph, collection_space(worktop)).values())
    gaps = []
    for x, y in ((0, 0), (-.042, 0), (.042, 0), (0, -.042), (0, .042)):
        point = pose @ Vector((x, y, 0))
        bottom = foot.ray_cast(point - .004 * UP, UP, .008)[0]
        counter = mat_height(surfaces, point)
        if bottom is None or counter is None:
            raise ValueError('止滑底没有贴合厨房台面')
        gaps.append(abs(bottom.z - counter))
    if max(gaps) > .00015:
        raise ValueError(f'纸卷架止滑底最大贴台误差 {max(gaps)*1000:.3f} mm')
    print(f'纸卷架止滑底五点贴台，最大误差 {max(gaps)*1000:.3f} mm。', flush=True)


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
    root, = linked_asset_roots(PAPER_TOWEL, args.candidate)
    inspect_room(root)
    if args.render:
        sys.argv = ['blender', '--', 'kitchen-paper-towel', '--output', str(args.render), '--prefix', '',
                    '--device', 'CUDA', '--texture-limit', '2048', '--width', '1440', '--samples', '44',
                    '--focus-zone', '6.85', '8.9', '8.35', '9.95']
        render()


if __name__ == '__main__':
    main()
