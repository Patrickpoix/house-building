"""从正式回导与卫浴链接实例核对棉巾绕杆及暗装。"""

import argparse
from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_hand_towel import CLOTH, GRUB, MOUNT_X, RAIL, RAIL_Y, SETBACK, TOWEL, WALL_BASE, WALL_CAP
from build_s003_kitchen_utensil_rail import collection_space
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_entry_hooks import WALLWARD, inspect_wall
from render_s003_review import main as render


def inspect_towel(objects, depsgraph):
    def surface(obj):
        return tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world)

    rail = surface(objects[RAIL])
    cloth = surface(objects[CLOTH])
    if rail.overlap(cloth):
        raise ValueError("棉巾中间的折弯内面侵入了承托杆")
    wraps, separation = [], []
    for x in (-.1773, -.0817, .0096, .0918, .1734):
        origin = Vector((x, RAIL_Y, 0))
        for a in (13, 38, 67, 91, 114, 141, 167):
            angle = a * pi / 180
            radial = Vector((0, cos(angle), sin(angle)))
            metal = rail.ray_cast(origin, radial, .015)[0]
            fabric = cloth.ray_cast(origin, radial, .017)[0]
            if metal is None or fabric is None or not .000010 < (fabric - metal).dot(radial) < .00011:
                raise ValueError(f"挂巾在横杆 X={x}、角度 {a}° 未形成贴近承托")
            wraps.append((fabric - metal).dot(radial) * 1000)
        for z in (-.0213, -.0845, -.1701):
            rear = cloth.ray_cast(Vector((x, -.042, z)), -WALLWARD, .050)[0]
            front = cloth.ray_cast(Vector((x, -.143, z)), WALLWARD, .054)[0]
            if rear is None or front is None or rear.y - front.y < .014:
                raise ValueError("布片前后两层相贴或塌进后层")
            separation.append((rear.y - front.y) * 1000)
    bases = sorted((o for o in objects if o.name.startswith(WALL_BASE)), key=lambda o: o.matrix_world.translation.x)
    covers = sorted((o for o in objects if o.name.startswith(WALL_CAP)), key=lambda o: o.matrix_world.translation.x)
    screws = [surface(o) for o in objects if o.name.startswith(GRUB)]
    if len(bases) != 2 or len(covers) != 2 or len(screws) != 2:
        raise ValueError("缺少墙装底座、外盖或底部紧定螺钉")
    up = Vector((0, 0, 1))
    for side, base, cover in zip((-1, 1), bases, covers, strict=True):
        x = side * MOUNT_X
        foot, sleeve = surface(base), surface(cover)
        if foot.overlap(sleeve) or foot.overlap(rail) or sleeve.overlap(rail):
            raise ValueError("墙座、盖或承托杆在套合区域互相侵入")
        for offset in (-.006, .006):
            seat = foot.ray_cast(Vector((x, .004, offset)), -WALLWARD, .010)[0]
            if seat is None or abs(seat.y) > .000012:
                raise ValueError("圆形墙座背面超出贴墙零点")
        near = Vector((x + .00042, SETBACK, -.0155))
        spindle = next((hit for lock in screws if (hit := lock.ray_cast(near, up, .004)[0]) is not None), None)
        bar_hit = rail.ray_cast(near, up, .007)[0]
        if spindle is None or bar_hit is None or not spindle.z < bar_hit.z:
            raise ValueError("底部紧定螺钉未伸入杆端的套合区域")
    print(f"绕杆 {len(wraps)} 点，内巾面距离杆 {min(wraps):.3f}–{max(wraps):.3f} mm。"
          f"两层自由下垂区外表面最小间距 {min(separation):.1f} mm，两组隐藏墙座及紧定螺钉通过。", flush=True)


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
        inspect_towel(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    root, = linked_asset_roots(TOWEL, args.candidate)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    inspect_towel(root.instance_collection.all_objects, depsgraph)
    inspect_wall(root, depsgraph, (-MOUNT_X, MOUNT_X), (-.006, .006), wall_name="wall_bath_north")
    if args.render:
        space = collection_space(root)
        name = "bathroom-terry-towel"
        scene_camera(bpy.context.scene, name, space @ Vector((-.61, -1.04, .085)),
                     space @ Vector((0, -.065, -.153)), 51)
        sys.argv = ["blender", "--", name, "--output", str(args.render.resolve()), "--prefix", "",
                    "--device", "CUDA", "--focus-zone", "4.15", ".25", "6.84", "3.0",
                    "--width", "1600", "--samples", "64"]
        render()


if __name__ == "__main__":
    main()
