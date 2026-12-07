"""复核压柄打开、纸张入口和餐区窗桌承托。"""

import argparse
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_measuring_and_fastening import STAPLER, STAPLER_CAP, STAPLER_FEET, STAPLER_PIVOT
from check_s003_breakfast_plate import linked_asset_roots, mat_height
from check_s003_counter_stool import collection_space, shapes
from render_s003_review import main as render


UP = Vector((0, 0, 1))


def inspect_glb(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    objects = bpy.context.scene.objects
    parts = shapes(objects, bpy.context.evaluated_depsgraph_get(), Matrix.Identity(4))
    base, anvil, magazine = (parts[name] for name in ('订书机_承重底座', '订书机_双导槽砧板', '订书机_弹匣底导板'))
    blade = parts['订书机_冲针推片']
    if not parts[STAPLER_CAP].overlap(blade):
        raise ValueError('冲针推片没有接入压柄')
    gaps = []
    for x in (-.0076, 0, .0076):
        point = Vector((x, -.049, .018))
        low = anvil.ray_cast(point, -UP, .010)[0]
        high = magazine.ray_cast(point, UP, .010)[0]
        if low is None or high is None:
            raise ValueError('纸张入口处未找到对应砧板及弹匣')
        gaps.append(high.z - low.z)
    if min(gaps) < .003:
        raise ValueError('订书机纸张入口净空不足')

    pivot = objects[STAPLER_PIVOT]
    rest = pivot.matrix_basis.copy()
    for degrees in range(0, -56, -5):
        pivot.matrix_basis = rest @ Matrix.Rotation(radians(degrees), 4, 'X')
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        cover = shapes([objects[STAPLER_CAP]], graph, Matrix.Identity(4))[STAPLER_CAP]
        if any(cover.overlap(part) for part in (anvil, base)):
            raise ValueError(f'压柄开启至 {degrees}° 时碰到砧板或底座')
    print(f'纸张入口三点最小净空 {min(gaps)*1000:.2f} mm，压柄可开启 55°。', flush=True)


def inspect_room(root):
    graph = bpy.context.evaluated_depsgraph_get()
    desk, = linked_asset_roots('A183', None)
    pose = collection_space(root)
    parts = shapes(root.instance_collection.all_objects, graph, pose)
    feet = [bound for name, bound in parts.items() if name.startswith(STAPLER_FEET)]
    if len(feet) != 2:
        raise ValueError('窗桌的订书机应有两条止滑脚')
    surfaces = shapes(desk.instance_collection.all_objects, graph, collection_space(desk)).values()
    gaps = []
    for x in (-.008, 0, .008):
        for y in (-.044, .045):
            point = pose @ Vector((x, y, 0))
            foot, = [hit for part in feet if (hit := part.ray_cast(point - .004 * UP, UP, .008)[0]) is not None]
            height = mat_height(surfaces, point)
            if height is None:
                raise ValueError('订书机止滑脚未落于窗桌台面')
            gaps.append(abs(foot.z - height))
    if max(gaps) > .00015:
        raise ValueError(f'订书机止滑脚最大贴台误差 {max(gaps)*1000:.3f} mm')
    print(f'订书机两条止滑脚六点贴台，最大误差 {max(gaps)*1000:.3f} mm。', flush=True)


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
    root, = linked_asset_roots(STAPLER, args.candidate)
    inspect_room(root)
    if args.render:
        sys.argv = ['blender', '--', 'dining-window-stapler', '--output', str(args.render), '--prefix', '',
                    '--device', 'CUDA', '--width', '1320', '--samples', '44',
                    '--focus-zone', '5.40', '8.80', '7.24', '9.89']
        render()


if __name__ == '__main__':
    main()
