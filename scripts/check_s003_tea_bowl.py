"""复核 A103 的口沿、圈足和住宅茶几承托。"""

import argparse
from math import cos, sin, tau
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_counter_stool import room_parts
from render_s003_review import main as render


ASSET = "A103"
UP = Vector((0, 0, 1))
FOOT_RADIUS = .046


def check_profile(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    bowl, = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    evaluated = bowl.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    topology = bmesh.new()
    try:
        topology.from_mesh(mesh)
        # GLB 在 UV 和材质边界按顶点拆分，重连坐标重合点后检查实际表面。
        bmesh.ops.remove_doubles(topology, verts=list(topology.verts), dist=.000001)
        if any(not edge.is_manifold for edge in topology.edges):
            raise ValueError("回导陶胎有实际断开的边")
    finally:
        topology.free()
        evaluated.to_mesh_clear()

    surface = tree(geometry(evaluated), evaluated.matrix_world, epsilon=0.)
    bottom = surface.ray_cast(-.015 * UP, UP, .04)[0]
    inside = surface.ray_cast(.12 * UP, -UP, .12)[0]
    if bottom is None or inside is None or abs(bottom.z - .007) > .0002 or inside.z - bottom.z < .009:
        raise ValueError("圈足内底失去悬空或碗心陶胎过薄")
    lip, sole = [], []
    for tick in range(12):
        angle = tau * (tick + .13) / 12
        axis = Vector((cos(angle), sin(angle), 0.))
        section = .085 * UP
        outer = surface.ray_cast(section + .13 * axis, -axis, .03)[0]
        inner = surface.ray_cast(section + .09 * axis, axis, .03)[0]
        foot = surface.ray_cast(FOOT_RADIUS * axis - .010 * UP, UP, .02)[0]
        if outer is None or inner is None or foot is None:
            raise ValueError(f"圈足或口沿在第 {tick + 1} 点断开")
        lip.append((outer - inner).length)
        sole.append(abs(foot.z))
    if min(lip) < .004 or max(lip) > .0065 or max(sole) > .00005:
        raise ValueError(f"口沿厚度或圈足标高异常 {lip} / {sole}")
    print(f"十二处口沿厚 {1000*min(lip):.2f} 至 {1000*max(lip):.2f} mm，"
          f"圈足相对零面最大偏差 {1000*max(sole):.3f} mm。", flush=True)


def check_room(bowl, *, former=False):
    scene = bpy.context.scene
    depsgraph = bpy.context.evaluated_depsgraph_get()
    parts = [tree(mesh, pose, epsilon=0.) for _, mesh, pose in room_parts(bowl, depsgraph)]
    table = [tree(mesh, pose, epsilon=0.) for _, mesh, pose in room_parts(scene.objects["living-coffee-table"], depsgraph)]
    center = bowl.matrix_world.translation
    if not former:
        vessel, = parts
        gaps = []
        for i in range(12):
            angle = tau * (i + .13) / 12
            point = center + FOOT_RADIUS * Vector((cos(angle), sin(angle), 0))
            sole = vessel.ray_cast(point - .008 * UP, UP, .016)[0]
            supports = [shape.ray_cast(point + .005 * UP, -UP, .025)[0] for shape in table]
            height = max((hit.z for hit in supports if hit is not None), default=None)
            if sole is None or height is None:
                raise ValueError("茶几承托面缺失")
            gaps.append(sole.z - height)
        if max(map(abs, gaps)) > .00025:
            raise ValueError(f"陶碗圈足与茶几未贴合 {gaps}")
        for asset in ("A167", "A203", "A262"):
            for part, mesh, pose in room_parts(scene.objects[asset], depsgraph):
                if vessel.overlap(tree(mesh, pose, epsilon=0.)):
                    raise ValueError(f"陶碗与 {asset}/{part} 相交")
        print(f"茶几圈足十二点最大接触误差 {1000*max(map(abs, gaps)):.3f} mm。", flush=True)
    return center


def main():
    parser = argparse.ArgumentParser()
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--glb", type=Path)
    inputs.add_argument("--candidate", type=Path)
    inputs.add_argument("--former", action="store_true")
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        check_profile(args.glb)
        return
    bowl, = linked_asset_roots(ASSET, args.candidate)
    center = check_room(bowl, former=args.former)
    if args.render:
        name = "living-ceramic-bowl"
        scene_camera(bpy.context.scene, name, center + Vector((.67, -.58, .38)),
                     center + Vector((-.01, .02, .038)), 62)
        sys.argv = ["blender", "--", name, "--output", str(args.render), "--prefix", "",
                    "--device", "CUDA", "--texture-limit", "1024", "--width", "1400",
                    "--samples", "44", "--focus-zone", "0", "4.9", "4.25", "10.2"]
        render()


if __name__ == "__main__":
    main()
