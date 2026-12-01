"""复核 A227 提盖、提带及家政底格的实际承托。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_linen_bin import BODY, HANDLE, LID, RIM
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_counter_stool import room_parts, shapes
from render_s003_review import main as render


UP = Vector((0, 0, 1))


def check_glb(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    depsgraph = bpy.context.evaluated_depsgraph_get()
    parts = shapes(bpy.context.scene.objects, depsgraph, Matrix.Identity(4))
    body, lid = parts[BODY], parts[LID]
    cavity = body.ray_cast(Vector((0, 0, .256)), -UP, .26)[0]
    if cavity is None or not .008 < cavity.z < .010:
        raise ValueError("移开箱盖后缺少连续棉衬底")
    for x, y in ((.173, 0.), (-.173, 0.), (0., .148), (0., -.148)):
        point = Vector((x, y, RIM))
        rim = body.ray_cast(point + .004*UP, -UP, .008)[0]
        seat = lid.ray_cast(point - .004*UP, UP, .008)[0]
        if rim is None or seat is None or abs(rim.z - seat.z) > .00015:
            raise ValueError("盖内壁的落座面与箱口不合")
    grips = [obj for obj in bpy.context.scene.objects if obj.name.startswith(HANDLE)]
    if len(grips) != 2:
        raise ValueError("衣物箱需要两条独立提带")
    for grip in grips:
        mesh = geometry(grip.evaluated_get(depsgraph))
        joins = body.overlap(parts[grip.name])
        sides = {mesh[0][mesh[1][index][0]].x > 0 for _, index in joins}
        if len(sides) != 2:
            raise ValueError("织带两端未同时接纳入箱面")
    print("盖内壁四面落座，空箱棉衬和提带四端接合通过。", flush=True)


def check_room(root, cabinet, depsgraph):
    props = room_parts(root, depsgraph)
    shell, = [tree(mesh, pose, epsilon=0.) for name, mesh, pose in props if name.startswith(BODY)]
    cabinet_parts = room_parts(cabinet, depsgraph)
    board, = [tree(mesh, pose, epsilon=0.) for name, mesh, pose in cabinet_parts if name == "家政柜_底板"]
    gaps = []
    for x in (-.10, 0., .10):
        for y in (-.075, 0., .075):
            point = root.matrix_world @ Vector((x, y, 0))
            bottom = shell.ray_cast(point - .006*UP, UP, .012)[0]
            top = board.ray_cast(point + .006*UP, -UP, .012)[0]
            if bottom is None or top is None:
                raise ValueError("箱底或原家政柜底板缺少承托面")
            gaps.append(abs(bottom.z - top.z))
    if max(gaps) > .0002:
        raise ValueError(f"箱底与层板最大承托差 {max(gaps)*1000:.3f} mm")
    blockers = [(name, tree(mesh, pose, epsilon=0.)) for name, mesh, pose in cabinet_parts
                if name != "家政柜_底板"]
    for name, mesh, pose in props:
        component = tree(mesh, pose, epsilon=0.)
        if collisions := [part for part, surface in blockers if component.overlap(surface)]:
            raise ValueError(f"{name} 与底格邻件 {collisions} 相交")
    print(f"底格承托九点最大误差 {max(gaps)*1000:.3f} mm，周围柜板无相交。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--glb", type=Path)
    modes.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        check_glb(args.glb)
        return
    root, = linked_asset_roots("A227", args.candidate)
    cabinet, = linked_asset_roots("A117", None)
    check_room(root, cabinet, bpy.context.evaluated_depsgraph_get())
    if args.render:
        view = "utility-linen-bin"
        bpy.context.scene.objects[view].data.lens = 49
        sys.argv = ["blender", "--", view, "--output", str(args.render.resolve()),
                    "--prefix", "", "--device", "CUDA", "--focus-zone", "3.67", "2.32", "6.2", "4.7",
                    "--texture-limit", "1024", "--width", "1450", "--samples", "42"]
        render()


if __name__ == "__main__":
    main()
