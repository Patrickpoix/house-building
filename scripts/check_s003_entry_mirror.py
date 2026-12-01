"""从 GLB 和换鞋区实景核对挂镜的玻璃、背银和上墙安装。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_entry_mirror import (BACK, BRIDGE, DOWEL, GLASS, GLASS_GAUGE, HANG_RAIL, MIRROR,
                                     PAD, PAD_X, PAD_Z, PANEL, PIN_Z, POST_INSIDE, SCREW, SCREW_X, SILVER,
                                     WALL_RAIL)
from build_s003_kitchen_utensil_rail import collection_space
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_entry_hooks import WALLWARD, inspect_wall
from render_s003_review import main as render


def inspect_mount(objects):
    depsgraph = bpy.context.evaluated_depsgraph_get()

    def make_tree(obj, offset=0):
        return tree(geometry(obj.evaluated_get(depsgraph)),
                    Matrix.Translation((0, 0, offset)) @ obj.matrix_world)

    wall, hanger, bridge, panel, glass = (make_tree(objects[name])
                                         for name in (WALL_RAIL, HANG_RAIL, BRIDGE, PANEL, GLASS))
    if wall.overlap(hanger) or not wall.overlap(make_tree(objects[HANG_RAIL], -.0002)):
        raise ValueError("暗挂轨预置位置相交，或下移后未抵达承托面")
    gaps = []
    for x in (-.12, 0, .12):
        origin = Vector((x, -.0065, .260))
        up = Vector((0, 0, 1))
        wall_top = wall.ray_cast(origin + .019 * up, -up, .010)[0]
        hanger_bottom = hanger.ray_cast(origin, up, .025)[0]
        if wall_top is None or hanger_bottom is None:
            raise ValueError("安装轨斜面未覆盖承托区")
        gaps.append(hanger_bottom.z - wall_top.z)
    if not all(.00008 < gap < .00012 for gap in gaps):
        raise ValueError(f"承托斜面的落座间隔异常 {gaps}")
    if panel.overlap(bridge) or panel.overlap(glass):
        raise ValueError("挂镜背板侵入横梁或镜片")
    for side, label in ((1, "右"), (-1, "左")):
        stile = make_tree(objects[f"玄关挂镜_白橡斜接{label}框"])
        if panel.overlap(stile) or glass.overlap(stile):
            raise ValueError(f"{label}框嵌槽侵入背板或镜片")
        for z in PIN_Z:
            axis = Vector((side, 0, 0))
            start = Vector((side * POST_INSIDE, -.015, z))
            pin = min((obj for obj in objects if obj.name.startswith(DOWEL)),
                      key=lambda obj: (obj.matrix_world.translation - start).length_squared)
            if (pin.matrix_world.translation - start).length > .0001:
                raise ValueError("横梁与侧框之间缺少同轴盲榫")
            for host, direction in ((stile, axis), (bridge, -axis)):
                bottom = host.ray_cast(start, direction, .012)[0]
                tip = make_tree(pin).ray_cast(start + direction * .009, -direction, .004)[0]
                if bottom is None or tip is None or not .006 < (tip - start).length < (bottom - start).length:
                    raise ValueError("盲榫未跨入两处盲孔或顶穿孔底")
        for z in (-PAD_Z, PAD_Z):
            start = Vector((side * PAD_X, .001, z))
            pad = min((obj for obj in objects if obj.name.startswith(PAD)),
                      key=lambda obj: (obj.matrix_world.translation - start).length_squared)
            face = make_tree(pad).ray_cast(start, -WALLWARD, .005)[0]
            recess = stile.ray_cast(start, -WALLWARD, .005)[0]
            if face is None or recess is None or abs(face.y) > .00002 or not -.00185 < recess.y < -.00175:
                raise ValueError("贴墙缓冲垫与竖框沉槽位置不一致")
    screws = [obj for obj in objects if obj.name.startswith(SCREW)]
    if len(screws) != len(SCREW_X):
        raise ValueError("镜背承重轨的沉头螺钉数量异常")
    for screw in screws:
        surface = make_tree(screw)
        screw_min = min((screw.matrix_world @ Vector(corner)).y for corner in screw.bound_box)
        if not -.018 < screw_min < -.013 or surface.overlap(glass) or surface.overlap(hanger):
            raise ValueError(f"{screw.name} 未进入横梁，或干涉承重轨/镜片")
    print(f"暗轨三点垂直落座间隔 {min(gaps) * 1000:.2f}–{max(gaps) * 1000:.2f} mm，"
          "下移 0.20 mm 后斜面相交。四组横梁盲榫、沉头钉及贴墙垫通过。", flush=True)


def inspect_layers(objects):
    depsgraph = bpy.context.evaluated_depsgraph_get()

    def surface(name):
        obj = objects[name]
        return tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world)

    glass, silver, backing = (surface(name) for name in (GLASS, SILVER, BACK))
    thicknesses = []
    gaps = []
    for x, z in ((0, 0), (-.14, -.29), (.14, -.29), (-.14, .29), (.14, .29)):
        front = Vector((x, -.05, z))
        rear = Vector((x, -.018, z))
        glass_front, outward, *_ = glass.ray_cast(front, WALLWARD, .040)
        glass_rear, inward, *_ = glass.ray_cast(rear, -WALLWARD, .040)
        silver_front = silver.ray_cast(front, WALLWARD, .040)[0]
        backing_front = backing.ray_cast(front, WALLWARD, .040)[0]
        if any(hit is None for hit in (glass_front, glass_rear, silver_front, backing_front)):
            raise ValueError("浮法玻璃、银层或背漆未覆盖镜片有效区域")
        gauge = glass_rear.y - glass_front.y
        if abs(gauge - GLASS_GAUGE) > .00003 or outward.y > -.999 or inward.y < .999:
            raise ValueError("玻璃存在厚度或镜面平整度偏差")
        if not glass_rear.y < silver_front.y < backing_front.y:
            raise ValueError("面玻璃、反射层与背涂层的顺序异常")
        thicknesses.append(gauge * 1000)
        gaps.append((silver_front.y - glass_rear.y) * 1000)
    shader = objects[GLASS].active_material.node_tree.nodes["Principled BSDF"]
    if shader.inputs["Transmission Weight"].default_value < .99:
        raise ValueError("回读的玻璃缺少透射")
    print(f"玻璃五处实测 {min(thicknesses):.2f}–{max(thicknesses):.2f} mm，"
          f"透射面至背银面的最大分层间隔 {max(gaps):.3f} mm。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--glb", type=Path)
    inputs.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        bpy.context.view_layer.update()
        inspect_layers(bpy.context.scene.objects)
        inspect_mount(bpy.context.scene.objects)
        return
    mirror, = linked_asset_roots(MIRROR, args.candidate)
    inspect_layers(mirror.instance_collection.all_objects)
    inspect_mount(mirror.instance_collection.all_objects)
    inspect_wall(mirror, bpy.context.evaluated_depsgraph_get(), (-PAD_X, PAD_X), (-PAD_Z, PAD_Z))
    if args.render:
        space = collection_space(mirror)
        name = "entry-oak-mirror"
        scene_camera(bpy.context.scene, name, space @ Vector((.50, -1.58, -.28)), space @ Vector((-.08, 0, -.12)), 37)
        sys.argv = ["blender", "--", name, "--output", str(args.render.resolve()), "--prefix", "",
                    "--device", "CUDA", "--focus-zone", "6.8", ".25", "10", "4.7",
                    "--width", "1550", "--samples", "64"]
        render()


if __name__ == "__main__":
    main()
