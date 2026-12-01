"""核对烟灰杯的折射材质、压纹壁厚、圆口和正式餐位承托。"""

import argparse
from math import cos, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_breakfast import GLASS, GLASS_FLUTES, GLASS_FOOT_RADIUS, GLASS_HEIGHT, GLASS_RADIUS, GLASS_REFRACTION
from build_s003_cooktop import scene_camera
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import check_seats, linked_asset_roots
from render_s003_review import main as render


def glass_body(objects, depsgraph):
    cup, = [obj for obj in objects if obj.type == "MESH"]
    material, = cup.data.materials
    nodes = material.node_tree.nodes
    shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    output = next(node for node in nodes if node.type == "OUTPUT_MATERIAL")
    if (abs(shader.inputs["IOR"].default_value - GLASS_REFRACTION) > .0001
            or shader.inputs["Transmission Weight"].default_value < .999
            or not output.inputs["Volume"].is_linked
            or output.inputs["Volume"].links[0].from_node.type != "VOLUME_ABSORPTION"):
        raise ValueError("回导缺少折射、透光或体积吸收")
    surface = tree(geometry(cup.evaluated_get(depsgraph)), cup.matrix_world)
    thickness, flute_radii, rim_radii = [], [], []
    for height in (.022, .048, .073, .0946):
        for tick in range(GLASS_FLUTES * 2):
            angle = tau * (tick + .07) / (GLASS_FLUTES * 2)
            direction = Vector((cos(angle), sin(angle), 0))
            center = Vector((0, 0, height))
            inside = surface.ray_cast(center, direction, .05)[0]
            outside = surface.ray_cast(center + .05 * direction, -direction, .05)[0]
            if inside is None or outside is None:
                raise ValueError(f"杯壁缺口，高度 {height*1000:.1f} mm，第 {tick + 1} 向")
            thickness.append((outside - inside).dot(direction))
            radius = (outside - center).length
            if height == .048:
                flute_radii.append(radius)
            if height == .0946:
                rim_radii.append(radius)
    if not .0014 <= min(thickness) <= max(thickness) <= .0043:
        raise ValueError(f"杯壁厚度超出设计范围 {min(thickness)*1000:.2f} 至 {max(thickness)*1000:.2f} mm")
    if min(flute_radii[::2]) - max(flute_radii[1::2]) < .0011:
        raise ValueError("杯身中段没有完整的竖纹起伏")
    if max(rim_radii) - min(rim_radii) > .00003 or abs(max(rim_radii) - GLASS_RADIUS) > .00012:
        raise ValueError("圆口外缘仍受压纹影响")
    up = Vector((0, 0, 1))
    bottom = surface.ray_cast(Vector((.012, .003, -.005)), up, .02)[0]
    floor = surface.ray_cast(Vector((.012, .003, .015)), -up, .015)[0]
    if bottom is None or floor is None or not .0068 < floor.z - bottom.z < .0073:
        raise ValueError("杯底凹心缺失或玻璃底厚度不符")
    print(f"{GLASS_FLUTES} 道竖纹；四个截面壁厚 {min(thickness)*1000:.2f} 至 {max(thickness)*1000:.2f} mm；圆口圆度与体积吸收通过。", flush=True)
    return surface


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--glb", type=Path)
    modes.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        glass_body(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    roots = linked_asset_roots(GLASS, args.candidate)
    if not roots:
        raise ValueError("住宅缺少烟灰杯正式库引用")
    depsgraph = bpy.context.evaluated_depsgraph_get()
    surface = glass_body(roots[0].instance_collection.all_objects, depsgraph)
    check_seats(roots, surface, GLASS_FOOT_RADIUS, depsgraph)
    if args.render:
        origin = roots[0].matrix_world.translation
        name = "dining-fluted-glass"
        scene_camera(bpy.context.scene, name, origin + Vector((.20, .44, .256)),
                     origin + Vector((-.022, .018, GLASS_HEIGHT / 2)), 64)
        sys.argv = ["blender", "--", name, "--output", str(args.render.resolve()), "--device", "CUDA",
                    "--focus-zone", "4.93", "6.30", "7.30", "8.05", "--width", "1500", "--samples", "64"]
        render()


if __name__ == "__main__":
    main()
