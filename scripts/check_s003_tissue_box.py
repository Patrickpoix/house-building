"""核对 A203 抽口与纸页，并把盒子落到起居书架的空层位。"""

import argparse
from math import pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_fixture_details import TISSUE
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_counter_stool import room_parts
from render_s003_review import main as render


UP = Vector((0, 0, 1))
SHELF_SLOT = (.451, 9.295)


def check_product(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    graph = bpy.context.evaluated_depsgraph_get()
    parts = {obj.name: tree(geometry(obj.evaluated_get(graph)), obj.matrix_world, epsilon=0.)
             for obj in bpy.context.scene.objects if obj.type == "MESH"}
    shell, = (shape for name, shape in parts.items() if "陶壳" in name)
    paper, = (shape for name, shape in parts.items() if "单张薄纸" in name)
    base, = (shape for name, shape in parts.items() if "压入底板" in name)
    pads = [shape for name, shape in parts.items() if "止滑条" in name]
    if len(pads) != 2 or any(not base.overlap(pad) for pad in pads):
        raise ValueError("独立止滑条没有各自接入底板")
    if not shell.overlap(base) or shell.overlap(paper):
        raise ValueError("底板未进入陶壳止口，或纸张穿过了抽口壁")
    for x in (-.032, -.016, 0., .016, .032):
        start = Vector((x, -.019, .069))
        lip = shell.ray_cast(start, Vector((0, 1, 0)), .027)[0]
        pulled = paper.ray_cast(Vector((x, -.008, .069)), Vector((0, 1, 0)), .016)[0]
        if lip is None or pulled is None or pulled.y - lip.y < .001:
            raise ValueError(f"抽口或纸页的侧向余量不足，采样点 {x:.3f} m")
    print("纸页从开口通过，五处留有侧向余量，底板止口与两脚接合。", flush=True)


def shelf_layout(scene, root, *, arrange):
    graph = bpy.context.evaluated_depsgraph_get()
    shelf_parts = room_parts(scene.objects["living-bookshelf"], graph)
    shelf = [tree(mesh, pose, epsilon=0.) for name, mesh, pose in shelf_parts
             if name in {"书架层板_2", "书架层板_3"}]
    if len(shelf) != 2:
        raise ValueError("起居书架缺少所选层位")
    hit, = [hit for shape in shelf
            if (hit := shape.ray_cast(Vector((*SHELF_SLOT, .85)), -UP, .14)[0]) is not None]
    if arrange:
        root.location = hit
        root.rotation_euler.z = pi / 2
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
    parts = room_parts(root, graph)
    pads = [part for part in parts if "止滑条" in part[0]]
    if len(pads) != 2:
        raise ValueError("起居实例缺少两条底部止滑垫")
    errors = []
    for _, mesh, pose in pads:
        points = [pose @ point for point in mesh[0]]
        bottom = min(point.z for point in points)
        for point in points:
            if point.z > bottom + .00006:
                continue
            seats = [shape.ray_cast(point + .005 * UP, -UP, .010)[0] for shape in shelf]
            errors.append(min((abs(point.z - seat.z) for seat in seats if seat is not None), default=float("inf")))
    if not errors or max(errors) > .00012:
        raise ValueError(f"抽纸盒未平放在书架上，偏差 {max(errors, default=0.)*1000:.3f} mm")
    shapes = [tree(mesh, pose, epsilon=0.) for _, mesh, pose in parts]
    for obj in scene.objects:
        if obj.type == "MESH" and obj.name.startswith(("书封", "书口")):
            obstacle = tree(geometry(obj.evaluated_get(graph)), obj.matrix_world, epsilon=0.)
            if any(shape.overlap(obstacle) for shape in shapes):
                raise ValueError(f"抽纸盒与立书 {obj.name} 相交")
    top = max((pose @ point).z for _, mesh, pose in parts for point in mesh[0])
    overhead, = [hit.z for shape in shelf
                 if (hit := shape.ray_cast(Vector((*SHELF_SLOT, top)), UP, .40)[0]) is not None]
    if overhead - top < .16:
        raise ValueError("抽纸盒上方的抽取净空不足")
    print(f"书架两脚最大接触误差 {max(errors)*1000:.3f} mm，纸面上方净空 {(overhead-top)*1000:.1f} mm。",
          flush=True)


def main():
    parser = argparse.ArgumentParser()
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--glb", type=Path)
    inputs.add_argument("--candidate", type=Path)
    inputs.add_argument("--former", action="store_true")
    parser.add_argument("--arrange", type=Path, help="另存已移到书架的住宅")
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        check_product(args.glb)
        return
    scene = bpy.context.scene
    root, = linked_asset_roots(TISSUE, args.candidate)
    if not args.former:
        shelf_layout(scene, root, arrange=bool(args.arrange))
    if args.arrange:
        output = args.arrange.resolve()
        if output == Path(bpy.data.filepath).resolve() or args.former:
            parser.error("请使用与输入不同的工程输出，并加载待装配的纸盒")
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    if args.render:
        views = ["living-editorial"]
        if not args.former:
            name = "living-tissue-shelf"
            scene_camera(scene, name, (1.11, 8.87, 1.10), (.43, 9.24, .82), 53)
            views.append(name)
        sys.argv = ["blender", "--", *views, "--output", str(args.render), "--prefix", "",
                    "--device", "CUDA", "--texture-limit", "1024", "--width", "1560", "--samples", "48",
                    "--focus-zone", "-0.5", "4.35", "5.90", "10.3"]
        render()


if __name__ == "__main__":
    main()
