"""检查手机的薄框、短横镜座、接口和床头柜原位。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_daily_carry_and_table import PHONE
from check_s001_door_sweep import tree
from check_s003_breakfast_plate import linked_asset_roots, mat_height
from check_s003_counter_stool import room_parts, shapes
from render_s003_review import main as render


def check_glb(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    parts = shapes(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get(), Matrix.Identity(4))
    frame = parts['手机_连续薄金属边框']
    back = parts['手机_连续雾面背盖']
    screen = parts['手机_贴边熄屏玻璃']
    island = parts['手机_同色短横双镜岛']
    if not (frame.overlap(back) and frame.overlap(screen) and back.overlap(island)):
        raise ValueError('薄框、前后玻璃或镜座未接合')
    guards = [part for name, part in parts.items() if name.startswith('手机_独立护镜环')]
    covers = [part for name, part in parts.items() if name.startswith('手机_内退微弧盖玻璃')]
    if len(guards) != 2 or len(covers) != 2:
        raise ValueError('应有两套独立护镜环和盖玻璃')
    for guard in guards:
        if not guard.overlap(island) or sum(bool(guard.overlap(cover)) for cover in covers) != 1:
            raise ValueError('镜片盖、护镜环与镜座未逐套接合')
    if not island.overlap(parts['手机_内嵌闪光灯扩散片']):
        raise ValueError('闪光灯罩未接入镜座')

    inward = Vector((0, 1, 0))
    port = Vector((0, -.080, .0037))
    if frame.ray_cast(port, inward, .010)[0] is not None:
        raise ValueError('充电口未贯通金属边框')
    if frame.ray_cast(port + Vector((.008, 0, 0)), inward, .010)[0] is None:
        raise ValueError('充电口旁缺少边框')
    tongue = parts['手机_接口独立舌片']
    if not tongue.overlap(parts['手机_接口内壁底座']):
        raise ValueError('接口舌片无承座')
    print('前后玻璃、短横镜座、两组盖片和充电口通过。', flush=True)


def check_room(root):
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    parts = {name: (mesh, pose) for name, mesh, pose in room_parts(root, graph)}
    top = [tree(mesh, pose, epsilon=0) for _, mesh, pose in room_parts(scene.objects['A112'], graph)]
    glass_mesh, pose = parts['手机_贴边熄屏玻璃']
    floor_of_glass = tree(glass_mesh, pose, epsilon=0)
    up = Vector((0, 0, 1))
    gaps = []
    for x, y in ((0, 0), (-.025, -.061), (-.025, .061), (.025, -.061), (.025, .061)):
        point = pose @ Vector((x, y, 0))
        hit = floor_of_glass.ray_cast(point - .005 * up, up, .010)[0]
        height = mat_height(top, point)
        if hit is None or height is None:
            raise ValueError('手机承托面在采样点中断')
        gaps.append(abs(hit.z - height))
    if max(gaps) > .00015:
        raise ValueError(f'床头柜贴合误差：{gaps}')
    phone = [tree(mesh, pose, epsilon=0) for mesh, pose in parts.values()]
    for asset in ('A169', 'A228', 'A274'):
        nearby = [tree(mesh, pose, epsilon=0) for _, mesh, pose in room_parts(scene.objects[asset], graph)]
        if any(part.overlap(other) for part in phone for other in nearby):
            raise ValueError(f'手机与 {asset} 相交')
    print(f'屏面五点最大贴合误差 {max(gaps)*1000:.3f} mm，床头钟、温湿度计和线材均无相交。', flush=True)


def main():
    parser = argparse.ArgumentParser()
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--glb', type=Path)
    source.add_argument('--candidate', type=Path)
    parser.add_argument('--render', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.glb:
        check_glb(args.glb)
        return
    root, = linked_asset_roots(PHONE, args.candidate)
    check_room(root)
    if args.render:
        sys.argv = ['blender', '--', 'bedroom-bedside-clock', 'bedroom-bedside-phone', '--output', str(args.render),
                    '--prefix', '', '--device', 'CUDA', '--texture-limit', '2048', '--width', '1440',
                    '--samples', '44', '--focus-zone', '0', '0', '4.2', '5.64']
        render()


if __name__ == '__main__':
    main()
