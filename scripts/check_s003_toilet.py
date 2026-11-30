"""复验正式住宅里的坐便器落位，或检查 GLB 座盖行程。"""

import argparse
from math import degrees, radians
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s001_whitebox import WALLS
from build_s003_bathroom_toilet import ASSET, LID_ANGLE, LID_AXIS, SEAT_AXIS
from build_s003_cooktop import scene_camera
from check_s001_door_sweep import geometry, tree
from check_s003_wardrobe import bounds
from render_s003_review import main as render


SHELL = "坐便器_连体陶瓷壳与盆腔"
SEAT_OPEN = -91


def sweep(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    objects = bpy.context.scene.objects
    lid, seat = objects[LID_AXIS], objects[SEAT_AXIS]
    lid.rotation_mode = seat.rotation_mode = "XYZ"
    for active, other, angle, other_angle in (
        (lid, seat, round(degrees(LID_ANGLE)), 0),
        (seat, lid, SEAT_OPEN, LID_ANGLE),
    ):
        other.rotation_euler.x = other_angle
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        fixed = [(obj.name, tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world))
                 for obj in (objects[SHELL], *other.children)]
        for step in range(-1, angle - 1, -1):
            active.rotation_euler.x = radians(step)
            bpy.context.view_layer.update()
            for child in active.children:
                moving = tree(geometry(child.evaluated_get(depsgraph)), child.matrix_world)
                for name, mesh in fixed:
                    if moving.overlap(mesh):
                        raise ValueError(f"{child.name} 在 {step}° 与 {name} 相交")
        active.rotation_euler.x = 0
        print(f"{active.name}：-1° 至 {angle}° 每 1° 复验通过")


def room(output):
    scene = bpy.context.scene
    fixture = scene.objects[ASSET]
    collection = fixture.instance_collection
    if not collection.library.filepath.startswith("//"):
        raise ValueError("坐便器没有使用正式的相对路径资产")
    parts = list(collection.all_objects)
    shell = next(part for part in parts if part.name.startswith(SHELL))
    mesh = bmesh.new()
    mesh.from_mesh(shell.data)
    bad_edges = sum(not edge.is_manifold for edge in mesh.edges)
    volume = mesh.calc_volume(signed=True)
    mesh.free()
    if bad_edges or volume <= 0:
        raise ValueError(f"陶瓷壳拓扑异常，非流形边 {bad_edges}，有向体积 {volume}")
    xyz = bounds([fixture.matrix_world @ (part.matrix_world @ Vector(point) - collection.instance_offset)
                  for part in parts if part.type == "MESH" for point in part.bound_box])
    floor = next(item for item in scene.objects if item.name.startswith("卫浴_砂岩地砖"))
    floor_z = max((floor.matrix_world @ vertex.co).z for vertex in floor.data.vertices)
    wall = next(row for row in WALLS if row[0] == "bath_north")
    rear_gap = wall[2] - wall[5] / 2 - xyz[1][1]
    print(f"A115：底部 {xyz[2][0]:.4f} m，砖面 {floor_z:.4f} m，后墙净距 {rear_gap:.4f} m", flush=True)
    if abs(xyz[2][0] - floor_z) >= .0001 or abs(rear_gap - .018) >= .0001:
        raise ValueError("坐便器底部或后缘偏离 A115 原安装位置")
    if output is None:
        return
    at = fixture.location
    scene_camera(scene, "bathroom-toilet-open-fitted", (at.x + .82, at.y - .92, 1.25),
                 (at.x, at.y - .060, .54), 33)
    params = ["--output", str(output.resolve()), "--device", "CUDA", "--focus-zone",
              "3.25", "-1", "8", "3.0", "--width", "1480", "--samples", "40"]
    sys.argv = ["blender", "--", "bathroom-toilet-detail", *params]
    render()
    for name, rotation in ((LID_AXIS, LID_ANGLE), (SEAT_AXIS, radians(SEAT_OPEN))):
        axis = next(obj for obj in parts if obj.name.startswith(name))
        axis.rotation_euler.x += rotation
    bpy.context.view_layer.update()
    sys.argv = ["blender", "--", "bathroom-toilet-open-fitted", *params]
    render()


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--glb", type=Path, help="回导 GLB 并检查行程")
    mode.add_argument("--render", type=Path, help="检查住宅落位并渲染闭盖、开盖实景")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        sweep(args.glb)
    else:
        room(args.render)


if __name__ == "__main__":
    main()
