"""核对 A225 回导后的网罩承托与起居书架原位。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_home_essentials import SPEAKER
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_counter_stool import room_parts
from render_s003_review import main as render


UP = Vector((0, 0, 1))


def check_product(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    graph = bpy.context.evaluated_depsgraph_get()
    shapes = {obj.name: tree(geometry(obj.evaluated_get(graph)), obj.matrix_world, epsilon=0.)
              for obj in bpy.context.scene.objects if obj.type == "MESH"}
    shell, = (shape for name, shape in shapes.items() if "连续收边外壳" in name)
    grille, = (shape for name, shape in shapes.items() if "翻边声学织物" in name)
    gasket, = (shape for name, shape in shapes.items() if "弹性密封圈" in name)
    foot, = (shape for name, shape in shapes.items() if "底部独立防滑脚带" in name)
    if shell.overlap(grille) or not shell.overlap(gasket) or not grille.overlap(gasket):
        raise ValueError("面罩外缘须独立于外壳，后缘通过密封圈承托")
    if not shell.overlap(foot):
        raise ValueError("防滑脚带未接入机身")
    surround, = (shape for name, shape in shapes.items() if "凹座内的弹性折环" in name)
    membrane, = (shape for name, shape in shapes.items() if "无源振膜" in name)
    socket, = (shape for name, shape in shapes.items() if "USB-C 镀镍套口" in name)
    rearward = Vector((0, -1, 0))
    seat = shell.ray_cast(Vector((-.051, .051, .034)), rearward, .014)[0]
    socket_face = socket.ray_cast(Vector((-.051, .051, .03575)), rearward, .014)[0]
    if not surround.overlap(membrane) or not shell.overlap(surround):
        raise ValueError("后部振膜、折环与机壳未接合")
    if seat is None or socket_face is None or not seat.y < socket_face.y < .045:
        raise ValueError("USB-C 套口未装入后壳凹槽")
    print("面罩周围留缝，前后承托和脚带接合，USB-C 套口低于背板。", flush=True)


def check_room(root):
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    _, foot, pose = next(part for part in room_parts(root, graph) if "底部独立防滑脚带" in part[0])
    _, board, board_pose = next(part for part in room_parts(scene.objects["living-bookshelf"], graph)
                                if part[0] == "书架层板_3")
    floor = tree(board, board_pose, epsilon=0.)
    points = [pose @ point for point in foot[0]]
    bottom = min(point.z for point in points)
    support = [floor.ray_cast(point + .006 * UP, -UP, .012)[0]
               for point in points if point.z < bottom + .00002]
    if not support or any(hit is None for hit in support):
        raise ValueError("至少一个脚带采样点已离开层板")
    error = max(abs(hit.z - bottom) for hit in support)
    if error > .00015:
        raise ValueError(f"音箱脚带相对层板偏差 {error*1000:.3f} mm")
    print(f"书架原位脚带接触误差 {error*1000:.3f} mm。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--glb", type=Path)
    inputs.add_argument("--candidate", type=Path)
    inputs.add_argument("--former", action="store_true")
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        check_product(args.glb)
        return
    root, = linked_asset_roots(SPEAKER, args.candidate)
    if not args.former:
        check_room(root)
    if args.render:
        sys.argv = ["blender", "--", "living-wireless-speaker", "--output", str(args.render), "--prefix", "",
                    "--device", "CUDA", "--texture-limit", "1024", "--width", "1400", "--samples", "44",
                    "--focus-zone", "-0.5", "4.35", "5.90", "10.3"]
        render()


if __name__ == "__main__":
    main()
