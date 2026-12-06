"""核对登机箱外壳、两处提把及主卧落地。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_bedroom import BEDROOM_FLOOR
from build_s003_floor_study import floor_contact_height
from build_s003_travel_storage import CASE
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_counter_stool import room_parts
from render_s003_review import main as render


def check_product(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    graph = bpy.context.evaluated_depsgraph_get()
    meshes = [obj.evaluated_get(graph) for obj in bpy.context.scene.objects if obj.type == "MESH"]
    parts = {obj.name: tree(geometry(obj), obj.matrix_world, epsilon=0) for obj in meshes}
    front = parts["登机箱_连续曲面前壳"]
    back = parts["登机箱_连续曲面后壳"]
    for name in ("登机箱_承重提把", "登机箱_贴壳侧向提把"):
        if not front.overlap(parts[name]):
            raise ValueError(f"{name} 未与前壳接合")
    origin, direction = Vector((.22, -.059, .285)), Vector((-1, 0, 0))
    grip = parts["登机箱_贴壳侧向提把"].ray_cast(origin, direction, .09)[0]
    skin = front.ray_cast(origin, direction, .09)[0]
    if grip is None or skin is None or grip.x - skin.x < .021:
        raise ValueError("侧提把缺少手指净空")
    shoulders = [piece for name, piece in parts.items() if name.startswith("登机箱_万向轮肩座")]
    if len(shoulders) != 4 or any(not (shoulder.overlap(front) or shoulder.overlap(back))
                                   for shoulder in shoulders):
        raise ValueError("轮座未接入壳体")
    check_wheel_caps(meshes)
    print("两处提把、四组轮座和八片同轴轮侧盖均已核对。", flush=True)


def check_wheel_caps(meshes):
    def bounds(prefix):
        for obj in meshes:
            if obj.name.startswith(prefix):
                points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
                yield tuple((min(p[axis] for p in points), max(p[axis] for p in points)) for axis in range(3))

    def center(box):
        return Vector(tuple((low + high) / 2 for low, high in box))

    tires = list(bounds("登机箱_独立静音轮胎"))
    caps = list(bounds("登机箱_轮侧盖"))
    if len(tires) != 8 or len(caps) != 8:
        raise ValueError("登机箱缺少独立轮胎或轮侧盖")
    for cap in caps:
        tire = min(tires, key=lambda box: (center(box) - center(cap)).length_squared)
        tires.remove(tire)
        axle_overlap = min(tire[0][1], cap[0][1]) - max(tire[0][0], cap[0][0])
        if not 0 < axle_overlap < cap[0][1] - cap[0][0]:
            raise ValueError(f"轮侧盖未沿轮轴嵌入轮胎边面：{cap}")
        for axis in (1, 2):
            centered = abs(sum(tire[axis]) - sum(cap[axis])) < .0001
            fits_radius = tire[axis][0] < cap[axis][0] < cap[axis][1] < tire[axis][1]
            if not centered or not fits_radius:
                raise ValueError(f"轮侧盖与轮胎不同轴：{cap}")


def check_room(root, scene):
    graph = bpy.context.evaluated_depsgraph_get()
    floor = scene.objects[BEDROOM_FLOOR].evaluated_get(graph)
    parts = room_parts(root, graph)
    gaps = []
    for name, (vertices, _), world in parts:
        if name.startswith("登机箱_独立静音轮胎"):
            low = min((world @ point for point in vertices), key=lambda point: point.z)
            gaps.append(abs(low.z - floor_contact_height(floor, low)))
    if len(gaps) != 8 or max(gaps) > .0004:
        raise ValueError(f"双胎落地高差：{gaps}")
    shapes = [tree(mesh, world, epsilon=0) for _, mesh, world in parts]
    for asset in ("A110", "A242"):
        for name, mesh, world in room_parts(scene.objects[asset], graph):
            other = tree(mesh, world, epsilon=0)
            if any(shape.overlap(other) for shape in shapes):
                raise ValueError(f"登机箱与 {asset}/{name} 相交")
    print(f"八轮最大接地误差 {max(gaps)*1000:.3f} mm，与相邻衣柜和落地扇无相交。", flush=True)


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
    root, = linked_asset_roots(CASE, args.candidate)
    if not args.former:
        check_room(root, bpy.context.scene)
    if args.render:
        sys.argv = ["blender", "--", "bedroom-carry-on", "--output", str(args.render), "--prefix", "",
                    "--device", "CUDA", "--texture-limit", "2048", "--width", "1420", "--samples", "44",
                    "--focus-zone", "0", "0", "4.2", "5.64"]
        render()


if __name__ == "__main__":
    main()
