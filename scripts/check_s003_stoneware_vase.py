"""复核 A262 的开口、陶壁与茶几贴合。"""

import argparse
from math import cos, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_desk_and_tabletop import VASE
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_counter_stool import room_parts
from render_s003_review import main as render


UP = Vector((0, 0, 1))
FOOT_RADIUS = .043


def ring_directions():
    for index in range(12):
        angle = tau * (index + .13) / 12
        yield Vector((cos(angle), sin(angle), 0.))


def check_product(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    vase, = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    surface = tree(geometry(vase.evaluated_get(bpy.context.evaluated_depsgraph_get())),
                   vase.matrix_world, epsilon=0.)
    bottom = surface.ray_cast(-.008 * UP, UP, .025)[0]
    cavity = surface.ray_cast(.24 * UP, -UP, .23)[0]
    if bottom is None or cavity is None or not .011 < cavity.z - bottom.z < .014:
        raise ValueError("须有通至瓶腹的真实开口及连续陶底")
    walls = []
    for axis in ring_directions():
        for z, radius, reach in ((.075, .08, .018), (.205, .035, .018)):
            height = z * UP
            outer = surface.ray_cast(height + radius * axis, -axis, reach)[0]
            inner = surface.ray_cast(height, axis, radius)[0]
            if inner is None or outer is None or not .0028 < (outer - inner).dot(axis) < .008:
                raise ValueError(f"标高 {z:.3f} m 的陶壁厚度异常")
            walls.append((outer - inner).length)
    print(f"瓶口沿轴可进入瓶底，陶底 {(cavity.z-bottom.z)*1000:.2f} mm，"
          f"颈、腹共二十四处壁厚 {min(walls)*1000:.2f} 至 {max(walls)*1000:.2f} mm。", flush=True)


def check_room(root):
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    (_, mesh, pose), = room_parts(root, graph)
    vessel = tree(mesh, pose, epsilon=0.)
    table = [tree(mesh, pose, epsilon=0.) for _, mesh, pose in
             room_parts(scene.objects["living-coffee-table"], graph)]
    center = root.matrix_world.translation
    gaps = []
    for axis in ring_directions():
        point = center + FOOT_RADIUS * axis
        foot = vessel.ray_cast(point - .005 * UP, UP, .010)[0]
        supports = [shape.ray_cast(point + .005 * UP, -UP, .020)[0] for shape in table]
        table_z = max((hit.z for hit in supports if hit is not None), default=None)
        if foot is None or table_z is None:
            raise ValueError("花瓶圈足未完全落在茶几承托面")
        gaps.append(foot.z - table_z)
    if max(map(abs, gaps)) > .00015:
        raise ValueError(f"花瓶圈足未贴合茶几 {gaps}")
    for component in ("A103", "A167", "A203"):
        for name, mesh, pose in room_parts(scene.objects[component], graph):
            if vessel.overlap(tree(mesh, pose, epsilon=0.)):
                raise ValueError(f"花瓶与 {component}/{name} 相交")
    print(f"花瓶圈足十二点最大接触误差 {max(map(abs, gaps))*1000:.3f} mm，与相邻陈列无相交。",
          flush=True)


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
    root, = linked_asset_roots(VASE, args.candidate)
    if not args.former:
        check_room(root)
    if args.render:
        sys.argv = ["blender", "--", "living-stoneware-vase", "--output", str(args.render), "--prefix", "",
                    "--device", "CUDA", "--texture-limit", "1024", "--width", "1400", "--samples", "44",
                    "--focus-zone", "0", "4.6", "4.1", "9.8"]
        render()


if __name__ == "__main__":
    main()
