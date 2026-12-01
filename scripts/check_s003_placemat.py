"""检查亚麻餐垫包边、桌面承托及餐具落位。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_kitchen_utensil_rail import collection_space
from build_s003_table_setting import MAT, MAT_BODY, MAT_SEAM, MAT_SURFACE, MUG, align_mugs_to_mats, mug_foot_points
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import FOOT, PLATE, UP, check_seats, inspect_body, linked_asset_roots, mat_height, mat_surfaces
from check_s003_wardrobe import bounds
from render_s003_review import main as render


def check_hem(objects, depsgraph):
    surfaces = {obj.name: tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world)
                for obj in objects if obj.type == "MESH"}
    body, stitches = surfaces[MAT_BODY], surfaces[MAT_SEAM]
    for index in range(1, 5):
        hem = surfaces[f"餐垫_{index}边斜接折包"]
        if not hem.overlap(body) or not hem.overlap(stitches):
            raise ValueError(f"餐垫第 {index} 边的包条或锁线未接入")
    print("主体、四条斜接折包和锁线均接合。", flush=True)


def check_table(roots, depsgraph, *, mugs=None):
    if len(roots) != 4:
        raise ValueError(f"住宅应有四张餐垫，实际找到 {len(roots)} 张")
    table = bpy.context.scene.objects["dining-table"]
    part = table.instance_collection.objects["餐桌_整板桌面"]
    # 接触标高取实际三角面，避免带半径射线提前命中桌面三角形的内部边。
    table_top = tree(geometry(part.evaluated_get(depsgraph)),
                     collection_space(table) @ part.matrix_world, epsilon=0.)
    mats = mat_surfaces(depsgraph)
    errors = []
    for root in roots:
        pose = collection_space(root)
        part = root.instance_collection.objects[MAT_BODY]
        body = tree(geometry(part.evaluated_get(depsgraph)), pose @ part.matrix_world)
        for x in (-.145, 0, .145):
            for y in (-.09, 0, .09):
                point = pose @ Vector((x, y, 0))
                underside = body.ray_cast(point - .006 * UP, UP, .012)[0]
                support = table_top.ray_cast(point + .006 * UP, -UP, .012)[0]
                surface = mat_height(mats, point + MAT_SURFACE * UP)
                if underside is None or support is None or surface is None:
                    raise ValueError(f"{root.name} 缺少餐垫主体或桌面承托")
                errors.extend((abs(underside.z - support.z), abs(surface - support.z - MAT_SURFACE)))
    if max(errors) > .00015:
        raise ValueError(f"餐垫叠层贴合误差达 {max(errors)*1000:.3f} mm")
    print(f"四张餐垫各九点贴桌，主体厚度与承托的最大误差 {max(errors)*1000:.3f} mm。", flush=True)

    plates = linked_asset_roots(PLATE, None)
    if len(plates) != len(roots):
        raise ValueError("餐垫与早餐盘席位数不一致")
    plate = inspect_body(plates[0].instance_collection.all_objects, depsgraph)
    check_seats(plates, plate, FOOT, depsgraph)

    if mugs is None:
        mugs = linked_asset_roots(MUG, None)
    if not mugs:
        raise ValueError("餐桌未找到青灰釉马克杯")
    mug_errors = []
    for mug in mugs:
        for point in mug_foot_points(mug, depsgraph):
            supported = mat_height(mats, point)
            if supported is None:
                raise ValueError(f"{mug.name} 圈足落在餐垫外")
            mug_errors.append(abs(point.z - supported))
    if max(mug_errors) > .00018:
        raise ValueError(f"马克杯圈足与餐垫的最大间隙 {max(mug_errors)*1000:.3f} mm")
    check_mug_clearance(mugs, depsgraph)
    print(f"{len(mugs)} 只马克杯圈足贴合，最大误差 {max(mug_errors)*1000:.3f} mm。", flush=True)


def check_mug_clearance(mugs, depsgraph):
    tableware = {"A104", "A106", "A146", "A147", "A148", "A176", "A177"}
    parts = []
    for instance in depsgraph.object_instances:
        obj, parent = instance.object, instance.parent
        if obj.type != "MESH" or not parent or not parent.original.instance_collection:
            continue
        if parent.original.instance_collection.name not in tableware:
            continue
        world = instance.matrix_world.copy()
        limits = bounds([world @ Vector(corner) for corner in obj.bound_box])
        parts.append((parent.original, limits, tree(geometry(obj), world)))
    for owner, envelope, mesh in parts:
        if owner not in mugs:
            continue
        for other, limit, surface in parts:
            if other == owner or any(b < c or d < a for (a, b), (c, d) in zip(envelope, limit)):
                continue
            if mesh.overlap(surface):
                raise ValueError(f"{owner.name} 与 {other.name} 相交")


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--glb", type=Path)
    modes.add_argument("--candidate", type=Path)
    modes.add_argument("--baseline", action="store_true")
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        bpy.context.view_layer.update()
        check_hem(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    roots = linked_asset_roots(MAT, args.candidate)
    if args.candidate:
        align_mugs_to_mats(linked_asset_roots(MUG, None), roots)
    if not args.baseline:
        check_table(roots, bpy.context.evaluated_depsgraph_get())
    if args.render:
        sys.argv = ["blender", "--", "table-setting-detail", "--output", str(args.render.resolve()),
                    "--prefix", "", "--device", "CUDA", "--focus-zone", "4.9", "6.25", "7.5", "8.3",
                    "--width", "1500", "--samples", "48"]
        render()


if __name__ == "__main__":
    main()
