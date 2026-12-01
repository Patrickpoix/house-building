"""复验藤篮回导接合和玄关凳下落位。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_kitchen_utensil_rail import collection_space
from build_s003_woven_basket import ASSET, BASE, BINDING, BORDER, CORE, REED, SLEEVE, STITCH, UPRIGHT
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_wardrobe import bounds
from render_s003_review import main as render


UP = Vector((0, 0, 1))


def surfaces(objects, depsgraph, pose=None):
    parts = {}
    points = []
    for obj in objects:
        if obj.type != "MESH":
            continue
        mesh = geometry(obj.evaluated_get(depsgraph))
        transform = obj.matrix_world if pose is None else pose @ obj.matrix_world
        points.extend(transform @ point for point in mesh[0])
        parts[obj.name] = tree(mesh, transform)
    return parts, points


def check_joinery(parts):
    def family(name):
        return [mesh for key, mesh in parts.items() if key.partition(".")[0] == name]

    base, sleeve = parts[BASE], parts[SLEEVE]
    stakes, rim, core = family(UPRIGHT), family(BORDER), family(CORE)
    ties, stitches = family(BINDING), family(STITCH)
    if not all((stakes, rim, core, ties, stitches)):
        raise ValueError("藤篮缺少可编辑的编织或皮握把零件")
    for sign in (-1, 1):
        for along in (-.070, 0, .070):
            hit = base.ray_cast(Vector((along, sign * .038, .30)), -UP, .30)[0]
            if hit is None or abs(hit.z - .009) > .0002:
                raise ValueError("篮口下的底板承放面不连续")
    if any(not base.overlap(stake) for stake in stakes):
        raise ValueError("竖骨有底脚未接入底板")
    if any(not any(strand.overlap(stake) for stake in stakes) for strand in rim):
        raise ValueError("口沿编边未扣入竖骨")
    if any(not all(tie.overlap(handle) for handle in core) or
           not any(tie.overlap(strand) for strand in rim) for tie in ties):
        raise ValueError("篮口缠结未同时接入双箍把和编边")
    if any(not sleeve.overlap(stitch) for stitch in stitches):
        raise ValueError("握把有针脚浮在皮面上方")
    center = Vector((0, 0, .267))
    if sleeve.ray_cast(center + .020 * UP, -UP, .030)[0] is None:
        raise ValueError("握把顶部的皮层不连续")
    # 从篮外侧沿长轴测量围篾，偶数圈绕到竖骨外，奇数圈绕到内侧。
    positions = []
    for reed, height in zip(family(REED), (.0103 + row * .00462 for row in range(len(family(REED)))), strict=True):
        hit = reed.ray_cast(Vector((.25, 0, height)), Vector((-1, 0, 0)), .25)[0]
        if hit is None:
            raise ValueError("长轴围篾的截面缺失")
        positions.append(hit.x - (.115 + height / .151 * .042))
    if not positions or any(displacement * (-1) ** row < .001 for row, displacement in enumerate(positions)):
        raise ValueError("围篾未交替穿绕长轴竖骨")
    print(f"{len(stakes)} 根竖骨接入底板，{len(positions)} 道围篾正反交织，"
          f"{len(ties)} 组把脚缠结及 {len(stitches)} 个针脚接合。", flush=True)


def check_entry(root, depsgraph):
    pose = collection_space(root)
    parts, points = surfaces(root.instance_collection.all_objects, depsgraph, pose)
    envelope = bounds(points)
    ground = {}
    probes = [pose @ Vector((x, y, 0)) for x in (-.065, 0, .065) for y in (-.034, 0, .034)]
    top = max(points, key=lambda point: point.z)
    bench_gap = None
    for inst in depsgraph.object_instances:
        if inst.object.type != "MESH" or (inst.parent and inst.parent.original == root):
            continue
        obj, transform = inst.object, inst.matrix_world.copy()
        limits = bounds([transform @ Vector(point) for point in obj.bound_box])
        if any(hi < a or lo > b for (lo, hi), (a, b) in zip(envelope[:2], limits[:2])):
            continue
        low, high = limits[2]
        if high < envelope[2][0] - .006 or low > top.z + .4:
            continue
        other = tree(geometry(obj), transform)
        if obj.original.name == "换鞋凳_面板":
            hit = other.ray_cast(top, UP, .4)[0]
            if hit is not None:
                bench_gap = hit.z - top.z
        if high <= envelope[2][0] + .001:
            for index, point in enumerate(probes):
                hit = other.ray_cast(point + .006 * UP, -UP, .012)[0]
                if hit is not None:
                    ground[index] = max(ground.get(index, hit.z), hit.z)
        elif low < top.z and any(part.overlap(other) for part in parts.values()):
            raise ValueError(f"藤篮与玄关的 {obj.original.name} 相交")
    if len(ground) != len(probes):
        raise ValueError("藤篮底面下缺少成品地板")
    gaps = []
    for index, point in enumerate(probes):
        hit = parts[BASE].ray_cast(point - .004 * UP, UP, .010)[0]
        if hit is None:
            raise ValueError("藤篮底板没有覆盖接地采样点")
        gaps.append(abs(hit.z - ground[index]))
    if max(gaps) > .00025 or bench_gap is None or bench_gap <= 0:
        raise ValueError(f"藤篮凳下落位异常，地板误差 {max(gaps):.6f} m，凳底净空 {bench_gap}")
    print(f"底板 {len(probes)} 点贴地，最大误差 {max(gaps)*1000:.3f} mm，"
          f"提把顶距凳底 {bench_gap*1000:.1f} mm，与邻件无相交。", flush=True)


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
        parts, _ = surfaces(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        check_joinery(parts)
        return
    root, = linked_asset_roots(ASSET, args.candidate)
    if not args.baseline:
        check_entry(root, bpy.context.evaluated_depsgraph_get())
    if args.render:
        sys.argv = ["blender", "--", "entry-woven-basket", "--output", str(args.render.resolve()),
                    "--prefix", "", "--device", "CUDA", "--focus-zone", "6.7", "2.0", "9.1", "3.9",
                    "--width", "1500", "--samples", "48"]
        render()


if __name__ == "__main__":
    main()
