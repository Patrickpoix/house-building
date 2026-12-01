"""复验毛毡鞋的鞋床、外底和玄关落位。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_kitchen_utensil_rail import collection_space
from build_s003_lived_in import SLIPPERS
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_wardrobe import bounds
from render_s003_review import main as render


UP = Vector((0, 0, 1))
SOLE, BED, VAMP, TREAD = "成型防滑外底", "独立压实鞋床", "整毡鞋面和低后跟", "双斜坡防滑纹"


def check_shoes(objects, depsgraph):
    meshes = {obj.name: obj for obj in objects if obj.type == "MESH"}
    for side in ("左鞋_", "右鞋_"):
        sole, bed, upper = [tree(geometry(meshes[side + part].evaluated_get(depsgraph)), Matrix.Identity(4))
                            for part in (SOLE, BED, VAMP)]
        if not sole.overlap(upper) or not sole.overlap(bed):
            raise ValueError(f"{side}的外底与鞋面或鞋床分离")
        clearances = []
        # 后跟弧端的横截面较窄，沿中央测到该处，宽处另测左右两侧。
        stations = ((-.112, .016), (-.089, .018), (-.045, .018), (.010, .018),
                    (.057, .018), (.101, .018), (.120, .010))
        for y, width in stations:
            for x in (-width, 0, width):
                ray = Vector((x, y, .091))
                foot = bed.ray_cast(ray, -UP, .090)[0]
                rubber = sole.ray_cast(ray, -UP, .090)[0]
                if foot is None or rubber is None:
                    raise ValueError(f"{side}的鞋床覆盖不全，采样点 ({x}, {y})")
                clearances.append(foot.z - rubber.z)
        if min(clearances) < .0015:
            raise ValueError(f"{side}的外底突入鞋床")
        if upper.ray_cast(Vector((0, .069, .091)), -UP, .090)[0] is not None:
            raise ValueError(f"{side}的开口被毡面遮堵")
        print(f"{side[:-1]}鞋床高出外底至少 {1000 * min(clearances):.2f} mm，开口无遮挡。", flush=True)


def check_entry(root, depsgraph):
    pose = collection_space(root)
    shoes = []
    all_points = []
    soles = {"左鞋": [], "右鞋": []}
    for obj in root.instance_collection.all_objects:
        if obj.type != "MESH":
            continue
        mesh = geometry(obj.evaluated_get(depsgraph))
        transform = pose @ obj.matrix_world
        points = [transform @ point for point in mesh[0]]
        all_points.extend(points)
        shoes.append((obj.name, tree(mesh, transform)))
        if TREAD in obj.name:
            soles[obj.name[:2]].extend(points)
    if any(not points for points in soles.values()):
        raise ValueError("鞋底缺少接地的橡胶底纹")
    limit = bounds(all_points)
    contacts = {side: min(points, key=lambda point: point.z) for side, points in soles.items()}
    ground = {}
    for inst in depsgraph.object_instances:
        if inst.object.type != "MESH" or (inst.parent and inst.parent.original == root):
            continue
        transform = inst.matrix_world.copy()
        box = bounds([transform @ Vector(point) for point in inst.object.bound_box])
        if any(hi < a or lo > b for (lo, hi), (a, b) in zip(limit[:2], box[:2])):
            continue
        lo, hi = box[2]
        if hi < limit[2][0] - .004 or lo > limit[2][1]:
            continue
        other = tree(geometry(inst.object), transform)
        for side, point in contacts.items():
            top = other.ray_cast(point + .004 * UP, -UP, .008)[0]
            if top is not None:
                ground[side] = max(ground.get(side, top.z), top.z)
        if hi > limit[2][0] + .001 and any(mesh.overlap(other) for _, mesh in shoes):
            raise ValueError(f"毛毡鞋与玄关的 {inst.object.name} 相交")
    for side, point in contacts.items():
        if side not in ground or abs(point.z - ground[side]) > .0003:
            raise ValueError(f"{side}橡胶底纹未贴合玄关地面，鞋底 {point.z:.5f} m，地面 {ground.get(side)}")
        print(f"{side}橡胶底纹落地误差 {1000 * abs(point.z - ground[side]):.3f} mm。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--glb", type=Path)
    inputs.add_argument("--candidate", type=Path)
    inputs.add_argument("--baseline", action="store_true")
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        bpy.context.view_layer.update()
        check_shoes(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    root, = linked_asset_roots(SLIPPERS, args.candidate)
    if not args.baseline:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        check_shoes(root.instance_collection.all_objects, depsgraph)
        check_entry(root, depsgraph)
    if args.render:
        sys.argv = ["blender", "--", "entry-felt-slippers", "--output", str(args.render.resolve()),
                    "--prefix", "", "--device", "CUDA", "--focus-zone", "6.7", "2.0", "9.1", "3.9",
                    "--width", "1500", "--samples", "48"]
        render()


if __name__ == "__main__":
    main()
