"""核对胡椒研磨器双齿间隙、旋转与提帽补料。"""

import argparse
from math import cos, radians, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import PRESS
from build_s003_kitchen_modules import WORKTOP
from build_s003_living import LIBRARY
from build_s003_pepper_mill import ADJUST, BODY, CAP, CONE, DRIVE, REFILL, RING, SHAFT
from check_s001_door_sweep import geometry, tree
from check_s003_folding_cabinet import overlaps
from check_s003_wardrobe import bounds
from render_s003_review import main as render


UP = Vector((0, 0, 1))
CAP_TRAVEL, KNOB_LIFT, KNOB_SHIFT = 54, 10, 44


def mesh_pack(obj, depsgraph):
    return (geometry(obj.evaluated_get(depsgraph)), obj.matrix_world.copy())


def build_bvhs(parts):
    return [(name, bounds([pose @ point for point in mesh[0]]), tree(mesh, pose))
            for name, (mesh, pose) in parts.items()]


def check_clear(phase, parts, delta, static):
    for name, (mesh, pose) in parts.items():
        moved = delta @ pose
        region = bounds([moved @ point for point in mesh[0]])
        overlapping = [(label, bvh) for label, limits, bvh in static if overlaps(region, limits)]
        if not overlapping:
            continue
        moving = tree(mesh, moved)
        for label, bvh in overlapping:
            if moving.overlap(bvh):
                raise ValueError(f"{phase}，{name}与{label}相交")


def local_parts(objects, depsgraph):
    drive, refill, adjust = (objects[name] for name in (DRIVE, REFILL, ADJUST))
    groups = tuple({obj.name: mesh_pack(obj, depsgraph) for obj in axis.children if obj.type == "MESH"}
                   for axis in (drive, refill, adjust))
    stem, head, knob = groups
    fixed = {obj.name: mesh_pack(obj, depsgraph) for obj in objects if obj.type == "MESH" and obj.parent is None}
    if CAP not in head or len(head) != 2 or len(knob) != 1 or SHAFT not in stem or CONE not in stem or RING not in fixed:
        raise ValueError("缺少固定齿、活动齿、方轴、独立补料帽或调节钮")
    rotor, stator = tree(*stem[CONE]), tree(*fixed[RING])
    gaps = []
    for height in (.0069, .0113, .0161, .0208):
        for tick in range(72):
            theta = tau * tick / 72
            toward = Vector((cos(theta), sin(theta), 0))
            point = height * UP
            inner = rotor.ray_cast(point, toward, .020)[0]
            outer = stator.ray_cast(point, toward, .020)[0]
            if inner is None or outer is None or (outer - point).length <= (inner - point).length:
                raise ValueError(f"固定磨齿与磨锥径向关系失配 {height}, {tick}")
            gaps.append((outer - point).length - (inner - point).length)
    print(f"磨齿四截面各 72 向，最小径向间隙 {min(gaps)*1000:.2f} mm。", flush=True)
    return drive, fixed, groups


def verify_operations(drive, fixed, groups, space, nearby=()):
    stem, head, knob = ({name: (mesh, space @ pose) for name, (mesh, pose) in group.items()}
                        for group in groups)
    base = {name: (mesh, space @ pose) for name, (mesh, pose) in fixed.items()}
    obstacles = [*build_bvhs(base), *nearby]
    axis = space @ drive.matrix_world
    inverse = axis.inverted()
    turning = {**stem, **head, **knob}
    for degrees in range(0, 360, 5):
        angle = axis @ Matrix.Rotation(radians(degrees), 4, "Z") @ inverse
        check_clear(f"研磨轴 {degrees}°", turning, angle, obstacles)
    knob_obstacles = [*obstacles, *build_bvhs({**stem, **head})]
    for distance in range(KNOB_LIFT + 1):
        rise = axis @ Matrix.Translation((0, 0, .001 * distance)) @ inverse
        check_clear(f"旋钮上移 {distance} mm", knob, rise, knob_obstacles)
    for distance in range(0, KNOB_SHIFT + 1, 2):
        shift = axis @ Matrix.Translation((-.001 * distance, 0, .001 * KNOB_LIFT)) @ inverse
        check_clear(f"取下旋钮侧移 {distance} mm", knob, shift, knob_obstacles)
    off = {name: (mesh, shift @ pose) for name, (mesh, pose) in knob.items()}
    cap_obstacles = [*obstacles, *build_bvhs({**stem, **off})]
    for distance in range(0, CAP_TRAVEL + 1, 2):
        rise = axis @ Matrix.Translation((0, 0, .001 * distance)) @ inverse
        check_clear(f"木帽提取 {distance} mm", head, rise, cap_obstacles)
    print(f"旋转 72 个位置，调节钮移除和木帽提取 {CAP_TRAVEL} mm 均通过。", flush=True)


def room_support(depsgraph, root, fixed, space):
    mesh, local_pose = fixed[BODY]
    region = bounds([space @ local_pose @ point for point in mesh[0]])
    reach = ((region[0][0] - .05, region[0][1] + .012), region[1],
             (region[2][0] - .015, region[2][1] + .11))
    slabs, nearby = [], []
    for instance in depsgraph.object_instances:
        obj = instance.object
        owner = instance.parent.original if instance.parent else None
        if obj.type != "MESH" or owner == root:
            continue
        pose = instance.matrix_world
        limits = bounds([pose @ Vector(point) for point in obj.bound_box])
        if not overlaps(reach, limits):
            continue
        surface = tree(geometry(obj), pose)
        if owner and owner.name == WORKTOP:
            slabs.append(surface)
        nearby.append((obj.name, limits, surface))
    for tick in range(8):
        theta = tau * tick / 8
        point = space @ Vector((.0254 * cos(theta), .0254 * sin(theta), 0))
        hits = [surface.ray_cast(point + .008 * UP, -UP, .016)[0] for surface in slabs]
        if not any(hit is not None and abs(hit.z - point.z) < .00015 for hit in hits):
            raise ValueError("胡椒研磨器底圈未落在石英台面")
    print("住宅石英台八点承托通过。", flush=True)
    return nearby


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
        parts = local_parts(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        verify_operations(*parts, Matrix.Identity(4))
        return
    scene = bpy.context.scene
    root = scene.objects[PRESS]
    if args.candidate:
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, loaded):
            loaded.collections = [PRESS]
        root.instance_collection = loaded.collections[0]
    elif Path(bpy.path.abspath(root.instance_collection.library.filepath)).resolve() != LIBRARY / PRESS / f"{PRESS}.blend":
        raise ValueError("胡椒研磨器未使用正式资产库")
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    drive, fixed, groups = local_parts(root.instance_collection.all_objects, depsgraph)
    space = root.matrix_world @ Matrix.Translation(-root.instance_collection.instance_offset)
    verify_operations(drive, fixed, groups, space, room_support(depsgraph, root, fixed, space))
    if args.render:
        origin = space.translation
        name = "kitchen-pepper-mill-fitted"
        scene_camera(scene, name, origin + Vector((-.38, -.29, .24)), origin + Vector((0, -.043, .081)), 53)
        sys.argv = ["blender", "--", name, "--output", str(args.render.resolve()), "--device", "CUDA",
                    "--focus-zone", "8.25", "7.75", "10.05", "9.92", "--width", "1500", "--samples", "44"]
        render()


if __name__ == "__main__":
    main()
