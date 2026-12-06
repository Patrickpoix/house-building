"""核对遥控器的按键、嵌件和茶几落位，并使用现有住宅机位。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_kitchen_storage import REMOTE
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_counter_stool import room_parts
from render_s003_review import main as render


UP = Vector((0, 0, 1))
FORWARD = Vector((0, 1, 0))
HOUSING = "遥控器_收腰阳极铝握壳"


def check_product(source):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source.resolve()))
    graph = bpy.context.evaluated_depsgraph_get()
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    surfaces = {obj.name: tree(geometry(obj.evaluated_get(graph)), obj.matrix_world, epsilon=0.) for obj in meshes}
    shell = surfaces[HOUSING]
    panel = surfaces["遥控器_内嵌控制面板"]
    lid = surfaces["遥控器_齐平阳极铝电池盖"]
    lens = surfaces["遥控器_窄条嵌入式红外窗"]
    button_names = ("遥控器_独立胶键", "遥控器_双端连体摇键", "遥控器_独立确认键", "遥控器_四向环形导航键")
    buttons = [part for name, part in surfaces.items() if name.startswith(button_names)]
    if not shell.overlap(panel) or len(buttons) != 11 or any(not panel.overlap(key) for key in buttons):
        raise ValueError("控制面板或按键未与承座接合")
    for x in (-.008, 0., .008):
        light_path = Vector((x, .10, .0074))
        window = lens.ray_cast(light_path, -FORWARD, .02)[0]
        lip = shell.ray_cast(light_path + .003 * UP, -FORWARD, .02)[0]
        if window is None or lip is None or not 0. <= lip.y - window.y <= .001:
            raise ValueError("红外窗未嵌入端部轮廓")
        underside = Vector((x, -.04, -.005))
        cover = lid.ray_cast(underside, UP, .01)[0]
        if cover is None or not 0. <= cover.z <= .00025:
            raise ValueError("电池盖没有贴齐底壳")
    gaps = []
    for mark in (obj for obj in meshes if "印刷" in obj.name or "丝印" in obj.name):
        for v in mark.data.vertices:
            point = mark.matrix_world @ v.co
            seats = [key.ray_cast(point + .001 * UP, -UP, .00115)[0] for key in buttons]
            seat_z = max((seat.z for seat in seats if seat is not None), default=None)
            if seat_z is None or abs(point.z - seat_z) > .00013:
                raise ValueError(f"{mark.name} 的字形超出按键平面")
            gaps.append(abs(point.z - seat_z))
    print(f"十一处按键接入面板，盖板和红外窗通过。丝印最大离面 {max(gaps)*1000:.3f} mm。", flush=True)


def check_room(root):
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    parts = {name: tree(mesh, pose, epsilon=0.) for name, mesh, pose in room_parts(root, graph)}
    table = [tree(mesh, pose, epsilon=0.) for _, mesh, pose in
             room_parts(scene.objects["living-coffee-table"], graph)]
    gaps = []
    for x in (-.008, 0., .008):
        for y in (-.076, .020, .065):
            sample = root.matrix_world @ Vector((x, y, 0.))
            base = parts[HOUSING].ray_cast(sample - .005 * UP, UP, .01)[0]
            hits = [part.ray_cast(sample + .004 * UP, -UP, .009)[0] for part in table]
            top = max((hit.z for hit in hits if hit is not None), default=None)
            if base is None or top is None:
                raise ValueError("遥控器底壳或茶几承托缺失")
            gaps.append(base.z - top)
    if max(map(abs, gaps)) > .00015:
        raise ValueError(f"遥控器九点台面相对标高（mm）：{[round(gap*1000, 3) for gap in gaps]}")
    for item in ("A103", "A167", "A262"):
        for name, mesh, pose in room_parts(scene.objects[item], graph):
            nearby = tree(mesh, pose, epsilon=0.)
            if any(part.overlap(nearby) for part in parts.values()):
                raise ValueError(f"遥控器与 {item}/{name} 相交")
    print(f"台面九点最大贴合误差 {max(map(abs, gaps))*1000:.3f} mm，与邻件无相交。", flush=True)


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
    root, = linked_asset_roots(REMOTE, args.candidate)
    if not args.former:
        check_room(root)
    if args.render:
        sys.argv = ["blender", "--", "living-remote-control", "--output", str(args.render), "--prefix", "",
                    "--device", "CUDA", "--texture-limit", "1024", "--width", "1400", "--samples", "44",
                    "--focus-zone", "0", "4.9", "4.25", "10.2"]
        render()


if __name__ == "__main__":
    main()
