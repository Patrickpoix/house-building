"""检查壁挂电视屏框进深、影音接口和原墙面落位。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_kitchen_utensil_rail import collection_space
from build_s003_preparation_and_maintenance import TV
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_counter_stool import room_parts
from render_s003_review import main as render


BACKWARD = Vector((0, 1, 0))
UP = Vector((0, 0, 1))
FRAME = "电视_环形阳极铝薄框"
PLATE = "电视_背部壁装板"


def check_product(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    graph = bpy.context.evaluated_depsgraph_get()
    parts = {obj.name: tree(geometry(obj.evaluated_get(graph)), obj.matrix_world, epsilon=0.)
             for obj in bpy.context.scene.objects if obj.type == "MESH"}
    frame, support = parts[FRAME], parts["电视_玻璃与网布共用承板"]
    screen, cloth = parts["电视_独立低反射屏幕"], parts["电视_底边内嵌织物声学罩"]
    if any(not piece.overlap(support) for piece in (frame, screen, cloth)):
        raise ValueError("屏幕、薄框或声学罩未接入共用承板")
    for face, coords in ((screen, (0., -.10, .03)), (cloth, (0., -.10, -.2641))):
        sample = Vector(coords)
        inner = face.ray_cast(sample, BACKWARD, .09)[0]
        rim = frame.ray_cast(Vector((.477, sample.y, sample.z)), BACKWARD, .09)[0]
        if inner is None or rim is None or not .0004 <= inner.y - rim.y <= .0018:
            raise ValueError("前面板没有收进外框")
    rears = [part for name, part in parts.items() if name.startswith("电视_背部壁挂导轨")]
    housing = parts["电视_薄楔背部电源舱"]
    if len(rears) != 2 or any(not rail.overlap(parts[PLATE]) or not rail.overlap(housing) for rail in rears):
        raise ValueError("背罩、挂轨与壁板未接合")
    ports = [part for name, part in parts.items() if name.startswith("电视_HDMI接口金属壳")]
    if len(ports) != 3:
        raise ValueError("应有三处向下接线口")
    for x in (-.308, -.282, -.256):
        sample = Vector((x, -.0296, -.251))
        depth = housing.ray_cast(sample, UP, .048)[0]
        if depth is None or depth.z < -.227 or any(port.ray_cast(sample, UP, .040)[0] for port in ports):
            raise ValueError(f"接口 X={x:.3f} m 底部开口受阻")
    print("外框内嵌屏和织布、双壁挂轨及三个向下插口通过。", flush=True)


def check_room(root):
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    pose = collection_space(root)
    ray = pose.to_3x3() @ BACKWARD
    plate, = (tree(raw, world, epsilon=0.) for name, raw, world in room_parts(root, graph) if name == PLATE)
    walls = [tree(geometry(obj.evaluated_get(graph)), obj.matrix_world, epsilon=0.)
             for obj in scene.objects if obj.type == "MESH" and obj.name.startswith("wall_bedroom_north")]
    gaps = []
    for x_wall, x_plate in ((-.167, -.12), (.167, .12)):
        for height in (-.075, .015):
            wall_start = pose @ Vector((x_wall, -.006, height))
            pad_start = pose @ Vector((x_plate, .004, height))
            hits = [wall.ray_cast(wall_start, ray, .024)[0] for wall in walls]
            skin = min((hit for hit in hits if hit is not None), key=lambda hit: (hit - wall_start).length,
                       default=None)
            pad = plate.ray_cast(pad_start, -ray, .012)[0]
            if skin is None or pad is None:
                raise ValueError("电视背板或原安装墙面缺失")
            gaps.append((skin - pad).dot(ray))
    if max(map(abs, gaps)) > .0010:
        raise ValueError(f"电视壁板四点离墙值（mm）：{[round(gap * 1000, 3) for gap in gaps]}")
    print(f"四处壁挂面最大偏差 {max(map(abs, gaps))*1000:.3f} mm。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--glb", type=Path)
    modes.add_argument("--candidate", type=Path)
    modes.add_argument("--former", action="store_true")
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        check_product(args.glb)
        return
    root, = linked_asset_roots(TV, args.candidate)
    if not args.former:
        check_room(root)
    if args.render:
        sys.argv = ["blender", "--", "living-television", "--output", str(args.render), "--prefix", "",
                    "--device", "CUDA", "--texture-limit", "2048", "--width", "1440", "--samples", "44",
                    "--focus-zone", "0", "3.88", "4.25", "10.2"]
        render()


if __name__ == "__main__":
    main()
