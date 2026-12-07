"""核对搪瓷炖锅盖口、双耳净空和白橡锅垫承托。"""

import argparse
from math import cos, radians, sin
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_desk_and_tabletop import TRIVET
from build_s003_pantry_and_window_desk import (
    BRAISER, BRAISER_BASE, BRAISER_BODY, BRAISER_FOOT_RADIUS, BRAISER_KNOB,
    BRAISER_LID, BRAISER_LIFT, BRAISER_SEAT_RADIUS, EAR_CENTER,
)
from build_s003_sink_basin import BASIN
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots, mat_height
from check_s003_counter_stool import collection_space, shapes
from render_s003_review import main as render


UP = Vector((0, 0, 1))


def inspect_glb(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    parts = shapes(scene.objects, graph, Matrix.Identity(4))
    body, lid, knob, base = (parts[name] for name in (BRAISER_BODY, BRAISER_LID, BRAISER_KNOB, BRAISER_BASE))
    if not lid.overlap(knob) or not base.overlap(body):
        raise ValueError('盖钮或平磨锅底未接入对应基体')
    gaps = []
    for degree in range(0, 360, 45):
        angle = radians(degree)
        point = BRAISER_SEAT_RADIUS * Vector((cos(angle), sin(angle), 0))
        rim = body.ray_cast(point + .091 * UP, -UP, .007)[0]
        contact = lid.ray_cast(point + .084 * UP, UP, .010)[0]
        if rim is None or contact is None:
            raise ValueError(f'{degree}° 锅口承托面不连续')
        gaps.append(contact.z - rim.z)
    if not 0 <= min(gaps) <= max(gaps) <= .00050 or body.overlap(lid):
        raise ValueError(f'锅盖静置时锅口间隙不符，实测 {gaps}')
    for side in (-1, 1):
        # 整根试线贯穿握孔，锅内到侧壁的射线应先碰到连续内壁。
        for across in (-.010, 0, .010):
            hole = Vector((side * (EAR_CENTER + .009), across, .096))
            if body.ray_cast(hole, -UP, .036)[0] is not None:
                raise ValueError('宽弧锅耳握孔被遮挡')
        cavity = body.ray_cast(Vector((0, 0, .074)), Vector((side, 0, 0)), .125)[0]
        if cavity is None or abs(cavity.x) < .112:
            raise ValueError('锅耳根部进入锅腔')
    lift = scene.objects[BRAISER_LIFT]
    if {child.name for child in lift.children} != {BRAISER_LID, BRAISER_KNOB}:
        raise ValueError('揭盖轴需同时控制盖与盖钮')
    lid_object = scene.objects[BRAISER_LID].evaluated_get(graph)
    lid_mesh, pose = geometry(lid_object), lid_object.matrix_world.copy()
    for distance in (.001, .004, .012, .045):
        raised = tree(lid_mesh, Matrix.Translation(distance * UP) @ pose)
        if body.overlap(raised):
            raise ValueError(f'锅盖上提 {distance*1000:g} mm 时碰到锅口')
    print(f'八点锅盖静置间隙 {min(gaps)*1000:.2f}–{max(gaps)*1000:.2f} mm，双耳贯通，独立揭盖通过。', flush=True)


def inspect_room(root):
    graph = bpy.context.evaluated_depsgraph_get()
    trivet, = linked_asset_roots(TRIVET, None)
    sink, = linked_asset_roots(BASIN, None)
    placement = collection_space(root)
    parts = shapes(root.instance_collection.all_objects, graph, placement)
    base = parts[BRAISER_BASE]
    boards = list(shapes(trivet.instance_collection.all_objects, graph, collection_space(trivet)).values())
    sink_parts = shapes(sink.instance_collection.all_objects, graph, collection_space(sink)).values()
    gaps = []
    for x, y in ((0, 0), (-.064, 0), (.064, 0), (-.050, -.060), (.050, -.060), (-.050, .060), (.050, .060)):
        if Vector((x, y)).length >= BRAISER_FOOT_RADIUS:
            raise ValueError('测试点超出锅底')
        sample = placement @ Vector((x, y, 0))
        contact = base.ray_cast(sample - .005 * UP, UP, .012)[0]
        seat = mat_height(boards, sample)
        if contact is None or seat is None:
            raise ValueError('锅底采样点没有隔热垫承托')
        gaps.append(abs(contact.z - seat))
    if max(gaps) > .00015 or any(part.overlap(neighbor) for part in parts.values() for neighbor in sink_parts):
        raise ValueError('锅底没有贴合隔热垫，或锅体触碰水槽')
    print(f'白橡隔热垫七点最大贴合误差 {max(gaps)*1000:.3f} mm，与邻近水槽无相交。', flush=True)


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
    root, = linked_asset_roots(BRAISER, args.candidate)
    inspect_room(root)
    if args.render:
        sys.argv = ['blender', '--', 'kitchen-enamel-braiser', '--output', str(args.render), '--prefix', '',
                    '--device', 'CUDA', '--texture-limit', '2048', '--width', '1440', '--samples', '44',
                    '--focus-zone', '6.85', '8.9', '8.35', '9.95']
        render()


if __name__ == '__main__':
    main()
