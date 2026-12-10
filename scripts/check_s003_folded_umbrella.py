"""复验三折伞的收束、提带接合及换鞋凳原位。"""

import argparse
from math import cos, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_entry_utility_items import UMBRELLA, UMBRELLA_GRIP, UMBRELLA_LOOP, UMBRELLA_PANEL, UMBRELLA_TIE
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_entry_tote import check_support
from render_s003_review import main as render


def check_fold(objects, depsgraph):
    raw = {obj.name: (obj, geometry(obj.evaluated_get(depsgraph))) for obj in objects if obj.type == 'MESH'}
    meshes = {name: tree(mesh, obj.matrix_world) for name, (obj, mesh) in raw.items()}
    points = {name: [obj.matrix_world @ vertex for vertex in mesh[0]] for name, (obj, mesh) in raw.items()}
    panels = [name for name in raw if name.startswith(UMBRELLA_PANEL)]
    if len(panels) != 8:
        raise ValueError(f'闭合伞布应有八片，实有 {len(panels)} 片')
    tab = '折叠伞_束带叠口与提角'
    if not meshes[UMBRELLA_TIE].overlap(meshes[tab]):
        raise ValueError('束带提角未搭接主带')
    joined = sum(bool(meshes[UMBRELLA_TIE].overlap(meshes[name])) for name in panels)
    if joined != len(panels):
        raise ValueError(f'束带只压住 {joined} 片伞布')

    grip = points[UMBRELLA_GRIP]
    handle_end = max(point.y for point in grip)
    loop = points[UMBRELLA_LOOP]
    anchors = [point for point in loop if point.y < handle_end - .001]
    if not anchors or max(point.z for point in anchors) - min(point.z for point in anchors) < .005:
        raise ValueError('提带没有分别进入握柄底端的两个锚点')
    if not meshes[UMBRELLA_GRIP].overlap(meshes[UMBRELLA_LOOP]):
        raise ValueError('手环未穿入握柄端面')

    rod = points['折叠伞_闭合中心轴']
    strap = points[UMBRELLA_TIE]
    y = (min(p.y for p in strap) + max(p.y for p in strap)) / 2
    z = (min(p.z for p in rod) + max(p.z for p in rod)) / 2
    center = Vector((0, y, z))
    separations = []
    for index in range(32):
        angle = tau * (index + .5) / 32
        direction = Vector((cos(angle), 0, sin(angle)))
        start = center + .04 * direction
        belt = meshes[UMBRELLA_TIE].ray_cast(start, -direction, .04)[3]
        weaves = [meshes[name].ray_cast(start, -direction, .04)[3] for name in panels]
        if belt is None or all(hit is None for hit in weaves):
            raise ValueError(f'束带第 {index + 1} 处缺少{"织带" if belt is None else "折片"}截面')
        separations.append((min(hit for hit in weaves if hit is not None) - belt) * 1000)
    # 软薄伞布在织带下可以轻微压入，外表贯穿厚度才构成浮边。
    if min(separations) < -.28 or max(separations) > 1.7:
        raise ValueError(f'束带相对布面的径向差为 {min(separations):.2f} 至 {max(separations):.2f} mm')
    print(f'束带压住八片，叠口与两端手环接合，束带与布面径向差 {min(separations):.2f} 至 {max(separations):.2f} mm。', flush=True)

    panel = min(panels, key=lambda name: min(point.z for point in points[name]))
    supports = [(name, min(points[name], key=lambda point: point.z)) for name in (panel, UMBRELLA_GRIP)]
    return supports


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--glb', type=Path)
    modes.add_argument('--candidate', type=Path)
    parser.add_argument('--render', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        bpy.context.view_layer.update()
        check_fold(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    root, = linked_asset_roots(UMBRELLA, args.candidate)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    supports = check_fold(root.instance_collection.all_objects, depsgraph)
    for name, point in supports:
        check_support(root, depsgraph, name, name, [point.x], [point.y], point.z)
    if args.render:
        sys.argv = ['blender', '--', 'entry-folded-umbrella', '--output', str(args.render.resolve()),
                    '--prefix', '', '--device', 'CUDA', '--focus-zone', '6.8', '2.04', '8.18', '3.39',
                    '--width', '1320', '--samples', '44']
        render()


if __name__ == '__main__':
    main()
