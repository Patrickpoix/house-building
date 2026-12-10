"""复验手指开口、旋盖与玄关凳面。"""

import argparse
from math import cos, sin, sqrt
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_reading_and_hydration import (
    BENCH, BOTTLE, BOTTLE_AXIS, BOTTLE_BODY, BOTTLE_FOOT, BOTTLE_HANDLE, BOTTLE_HANDLE_ANGLE, BOTTLE_LID, settle_bottle,
)
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_entry_tote import check_support
from render_s003_review import main as render


UP = Vector((0, 0, 1))


def check_bottle(objects, depsgraph):
    parts = {obj.name: (obj, geometry(obj.evaluated_get(depsgraph))) for obj in objects if obj.type == 'MESH'}
    meshes = {name: tree(mesh, obj.matrix_world) for name, (obj, mesh) in parts.items()}
    shell = meshes[BOTTLE_BODY]
    lid = meshes[BOTTLE_LID]
    handle = meshes[BOTTLE_HANDLE]
    axis = objects[BOTTLE_AXIS]
    if parts[BOTTLE_LID][0].parent != axis or parts[BOTTLE_HANDLE][0].parent != axis:
        raise ValueError('旋盖与提环未共用装配轴')
    if shell.overlap(lid) or not shell.overlap(meshes[BOTTLE_FOOT]):
        raise ValueError('旋盖外壳与瓶口相交，或底圈脱离瓶体')

    span = Vector((cos(BOTTLE_HANDLE_ANGLE), sin(BOTTLE_HANDLE_ANGLE), 0))
    obj, (vertices, faces) = parts[BOTTLE_HANDLE]
    joins = lid.overlap(handle)
    if {span.dot(obj.matrix_world @ vertices[faces[index][0]]) > 0 for _, index in joins} != {True, False}:
        raise ValueError('提环未从两侧接合旋盖')
    clearances = []
    for x in (-.01, 0, .01):
        point = x * span + .250 * UP
        arch = handle.ray_cast(point, UP, .020)[0]
        top = lid.ray_cast(point, -UP, .020)[0]
        if arch is None or top is None:
            raise ValueError('提环开口缺少连续上下边界')
        clearances.append(arch.z - top.z)
    if min(clearances) < .014:
        raise ValueError('双足提环的指孔净高不足 14 mm')

    opening = shell.ray_cast(.240 * UP, -UP, .240)[0]
    if opening is None or not .014 < opening.z < .020:
        raise ValueError('不锈钢内胆开口未贯通到瓶底')
    pose = Matrix.Translation(.048 * UP)
    for obj, mesh in parts.values():
        if obj.parent == axis and shell.overlap(tree(mesh, pose @ obj.matrix_world)):
            raise ValueError(f'掀离的 {obj.name} 未清空瓶口')
    print(f'提环两端接合，三处最小指孔 {min(clearances) * 1000:.2f} mm，旋盖分离后瓶口贯通内底。', flush=True)


def main():
    parser = argparse.ArgumentParser()
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument('--glb', type=Path)
    inputs.add_argument('--candidate', type=Path)
    parser.add_argument('--render', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        bpy.context.view_layer.update()
        check_bottle(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    root, = linked_asset_roots(BOTTLE, args.candidate)
    if args.candidate:
        settle_bottle(bpy.context.scene.objects[BENCH], root)
        bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    check_bottle(root.instance_collection.all_objects, depsgraph)
    corner = .0325 / sqrt(2)
    check_support(root, depsgraph, BOTTLE_FOOT, '保温水瓶', (-corner, corner), (-corner, corner), 0)
    if args.render:
        sys.argv = ['blender', '--', 'entry-insulated-bottle', '--output', str(args.render.resolve()), '--prefix', '',
                    '--device', 'CUDA', '--width', '1320', '--samples', '36', '--focus-zone', '7.02', '1.25', '9.8', '3.7']
        render()


if __name__ == '__main__':
    main()
