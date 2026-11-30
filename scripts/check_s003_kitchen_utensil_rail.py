"""核对厨具挂杆薄壁、挂眼承托和正式厨房墙面接触。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import LADLE, RAIL, STRAINER, TURNER
from build_s003_kitchen_ladle import BOWL_Z, CENTER_X, LADLE_BOWL, LADLE_HANDLE
from build_s003_kitchen_strainer import (BASKET_Z, CENTER_X as STRAINER_X, PITCH, STRAINER_HANDLE,
                                        STRAINER_RIM, WEAVE_PARTS, WIRE_RADIUS, WIRE_ROWS)
from build_s003_kitchen_turner import (CENTER_X as TURNER_X, PIN_HEIGHTS, TURNER_CORE, TURNER_GRIP,
                                      TURNER_PIN, TURNER_SLOTS)
from build_s003_kitchen_utensil_rail import (ARM, BAR, BASE, COLLAR, COVER, EYE_CENTER_SUFFIX, HOOK,
                                            HOOK_X, RAIL_RADIUS, RAIL_Y, collection_space, hang_utensils)
from build_s003_living import LIBRARY
from check_s001_door_sweep import geometry, tree
from render_s003_review import main as render


UP, BACK = Vector((0, 0, 1)), Vector((0, 1, 0))
CONTACT_TOLERANCE = .00035


def rail_structure(objects, depsgraph):
    support_parts = {prefix: [tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world)
                              for obj in objects if obj.name.startswith(prefix)]
                     for prefix in (ARM, COVER, COLLAR)}
    for arm in support_parts[ARM]:
        if any(sum(bool(arm.overlap(part)) for part in support_parts[prefix]) != 1
               for prefix in (COVER, COLLAR)):
            raise ValueError("支臂未同时接合暗装面盖和圆管夹套")
    if any(len(parts) != 2 for parts in support_parts.values()):
        raise ValueError("左右两套墙座的部件不完整")
    bar = objects[BAR]
    tube = tree(geometry(bar.evaluated_get(depsgraph)), bar.matrix_world)
    for index, x in enumerate(HOOK_X, start=1):
        center = Vector((x, RAIL_Y, 0))
        inner = tube.ray_cast(center, UP, RAIL_RADIUS)[0]
        outside = tube.ray_cast(center + .018 * UP, -UP, .018)[0]
        if inner is None or outside is None or abs(outside.z - inner.z - .0011) > CONTACT_TOLERANCE:
            raise ValueError("横杆缺少 1.1 mm 管壁")
        hook = objects[f"{HOOK}_{index}"]
        surface = tree(geometry(hook.evaluated_get(depsgraph)), hook.matrix_world)
        contact = surface.ray_cast(center, UP, .017)[0]
        if contact is None or abs(contact.z - outside.z) > CONTACT_TOLERANCE:
            raise ValueError(f"X={x:.3f} 的挂钩未贴合杆顶")
    print("两座支臂接合、1.1 mm 管壁与三处杆顶挂钩接触通过。", flush=True)


def wall_contacts(scene, rail, depsgraph):
    pose = collection_space(rail)
    targets = []
    for part in rail.instance_collection.all_objects:
        if not part.name.startswith(BASE):
            continue
        local = pose @ part.matrix_world
        x, rear, _ = (max(point[i] for point in part.bound_box) for i in range(3))
        for u in (-x / 2, x / 2):
            targets.append(local @ Vector((u, rear, 0)))
    if len(targets) != 4:
        raise ValueError("两个墙座接触区不完整")
    surfaces = []
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        bounds = [obj.matrix_world @ Vector(point) for point in obj.bound_box]
        lower, upper = min(p.y for p in bounds), max(p.y for p in bounds)
        if not any(lower - .015 <= p.y <= upper + .015
                   and min(q.x for q in bounds) <= p.x <= max(q.x for q in bounds)
                   and min(q.z for q in bounds) <= p.z <= max(q.z for q in bounds) for p in targets):
            continue
        surfaces.append((obj.name, tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world)))
    for point in targets:
        hits = [(hit[3] - .015, name) for name, surface in surfaces
                if (hit := surface.ray_cast(point - .015 * BACK, BACK, .030))[0] is not None]
        if not hits or abs(min(hits)[0]) > CONTACT_TOLERANCE:
            raise ValueError(f"墙座背面失配，接触点 {tuple(point)}，近邻表面 {hits}")
        print(f"墙座贴合 {min(hits)[1]}，偏差 {min(hits)[0]*1000:.2f} mm。", flush=True)


def ladle_structure(objects, depsgraph):
    bowl_part, handle_part = objects[LADLE_BOWL], objects[LADLE_HANDLE]
    marker, = (obj for obj in objects if obj.name.endswith(EYE_CENTER_SUFFIX))
    bowl = tree(geometry(bowl_part.evaluated_get(depsgraph)), bowl_part.matrix_world)
    handle = tree(geometry(handle_part.evaluated_get(depsgraph)), handle_part.matrix_world)
    center = marker.matrix_world.translation
    if handle.ray_cast(center - .02 * BACK, BACK, .04)[0] is not None:
        raise ValueError("汤勺椭圆冲孔不贯通")
    base = Vector((CENTER_X, -.036, BOWL_Z))
    inner = bowl.ray_cast(base, BACK, .075)[0]
    outer = bowl.ray_cast(base + .075 * BACK, -BACK, .075)[0]
    if inner is None or outer is None or abs(outer.y - inner.y - .00115) > CONTACT_TOLERANCE:
        raise ValueError("汤勺中心薄壁厚度不符")
    for z in (-.223, -.220, -.217, -.214):
        start = Vector((CENTER_X, -.032, z))
        front = bowl.ray_cast(start, BACK, .060)[0]
        back = bowl.ray_cast(start + .060 * BACK, -BACK, .060)[0]
        neck = handle.ray_cast(start, BACK, .060)[0]
        if front is None or back is None or neck is None or not front.y < neck.y < back.y:
            raise ValueError(f"勺柄在 Z={z:.3f} 未接合勺背，或已伸入勺内")
    print("椭圆挂孔贯通，勺体中心壁厚 1.15 mm，四处柄脚接合藏于勺背。", flush=True)


def utensil_contacts(rail, utensils, depsgraph):
    objects = rail.instance_collection.all_objects
    pose = collection_space(rail)
    neighbors = []
    for index, utensil in enumerate(utensils, start=1):
        hook = objects[f"{HOOK}_{index}"]
        hook_shape = geometry(hook.evaluated_get(depsgraph))
        hook_matrix = pose @ hook.matrix_world
        hook_surface = tree(hook_shape, hook_matrix)
        surfaces = []
        for part in utensil.instance_collection.all_objects:
            if part.type != "MESH":
                continue
            surface = tree(geometry(part.evaluated_get(depsgraph)), collection_space(utensil) @ part.matrix_world)
            if hook_surface.overlap(surface):
                raise ValueError(f"{utensil.name} / {part.name} 与挂钩穿插")
            if part.name.endswith("_挂眼"):
                clearance = [hit[3] for point in hook_shape[0]
                             if (hit := surface.ray_cast(hook_matrix @ point, UP, .018))[0] is not None]
                if not clearance or min(clearance) > CONTACT_TOLERANCE:
                    raise ValueError(f"{utensil.name} 挂眼未受到承托")
                print(f"{utensil.name} 挂眼承托偏差 {min(clearance)*1000:.2f} mm。", flush=True)
            surfaces.append(surface)
        if any(a.overlap(b) for a in surfaces for b in neighbors):
            raise ValueError(f"{utensil.name} 与相邻厨具穿插")
        neighbors.extend(surfaces)


def turner_structure(objects, depsgraph):
    def object_surface(obj):
        return tree(geometry(obj.evaluated_get(depsgraph)), obj.matrix_world)

    core = object_surface(objects[TURNER_CORE])
    grips = [object_surface(part) for part in objects if part.name.startswith(TURNER_GRIP)]
    pins = [object_surface(part) for part in objects if part.name.startswith(TURNER_PIN)]
    if len(grips) != 2 or len(pins) != len(PIN_HEIGHTS):
        raise ValueError("锅铲柄片或贯通铆钉缺件")
    for x, z, length in TURNER_SLOTS:
        for dz in (-.4 * length, 0, .4 * length):
            if core.ray_cast(Vector((TURNER_X + x, -.015, z + dz)), BACK, .048)[0] is not None:
                raise ValueError("锅铲排液槽不贯通")
        if core.ray_cast(Vector((TURNER_X + x + .005, -.015, z)), BACK, .048)[0] is None:
            raise ValueError("锅铲排液槽侧面的实钢缺失")
    for z in PIN_HEIGHTS:
        for side in (-1, 1):
            start = Vector((TURNER_X, side * .016, z))
            ends = [point for pin in pins if (point := pin.ray_cast(start, -side * BACK, .016)[0]) is not None]
            edge = min((point for grip in grips if (point := grip.ray_cast(
                        start + Vector((.0032, 0, 0)), -side * BACK, .016)[0]) is not None),
                       key=lambda p: abs(p.y - start.y), default=None)
            if len(ends) != 1 or edge is None or abs(ends[0].y - edge.y) > CONTACT_TOLERANCE:
                raise ValueError("锅铲铆钉未与白橡柄片齐平")
    print("三条排液槽贯通，两只贯穿铆钉与白橡柄片齐平。", flush=True)


def strainer_structure(objects, depsgraph):
    rim = objects[STRAINER_RIM]
    rim_surface = tree(geometry(rim.evaluated_get(depsgraph)), rim.matrix_world)
    center = Vector((STRAINER_X, 0, BASKET_Z))
    surfaces = []
    for axis, name in enumerate(WEAVE_PARTS):
        wires = objects[name]
        shape = geometry(wires.evaluated_get(depsgraph))
        surface = tree(shape, wires.matrix_world)
        ends = set()
        for face, _ in surface.overlap(rim_surface):
            vertices = [wires.matrix_world @ shape[0][i] for i in shape[1][face]]
            spot = sum(vertices, Vector()) / len(vertices) - center
            along, station = (spot.x, spot.z) if axis == 0 else (spot.z, spot.x)
            ends.add((round(station / PITCH), along > 0))
        if ends != {(row, side) for row in WIRE_ROWS for side in (False, True)}:
            raise ValueError(f"{name} 的端头未全部锁入卷边")
        surfaces.append(surface)
    crossings = 0
    for x in WIRE_ROWS:
        for z in WIRE_ROWS:
            if x*x + z*z > 16**2:
                continue
            # 略离开剖分边，避免回导浮点舍入使反向射线漏过共边。
            start = center + Vector((x * PITCH + .000013, 0, z * PITCH + .000019))
            intervals = []
            for surface in surfaces:
                first = surface.ray_cast(start, BACK, .040)[0]
                last = surface.ray_cast(start + .040 * BACK, -BACK, .040)[0]
                if first is None or last is None:
                    raise ValueError(f"网丝交点 ({x}, {z}) 缺丝")
                intervals.append((first.y, last.y))
            a, b = intervals
            separation = (sum(a) - sum(b)) / 2 * (-1 if (x + z) % 2 else 1)
            contact = min(a[1], b[1]) - max(a[0], b[0])
            if not .00043 < separation < 2 * WIRE_RADIUS or contact < -.000035:
                raise ValueError(f"网丝交点 ({x}, {z}) 未扣合，轴距 {separation*1000:.3f} mm，"
                                 f"截面接触量 {contact*1000:.3f} mm")
            crossings += 1
    handle = objects[STRAINER_HANDLE]
    shape = geometry(handle.evaluated_get(depsgraph))
    handle_surface = tree(shape, handle.matrix_world)
    sides = {sum((handle.matrix_world @ shape[0][i]).x for i in shape[1][face])
             / len(shape[1][face]) > STRAINER_X for face, _ in handle_surface.overlap(rim_surface)}
    if sides != {False, True}:
        raise ValueError("双杆柄缺少左右接合")
    print(f"两组各 {len(WIRE_ROWS)} 根网丝全部锁边，{crossings} 个交点交替扣合，双杆接合通过。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument("--glb", type=Path)
    sources.add_argument("--ladle-glb", type=Path)
    sources.add_argument("--turner-glb", type=Path)
    sources.add_argument("--strainer-glb", type=Path)
    sources.add_argument("--candidate", type=Path)
    sources.add_argument("--ladle-candidate", type=Path)
    sources.add_argument("--turner-candidate", type=Path)
    sources.add_argument("--strainer-candidate", type=Path)
    parser.add_argument("--seat-utensils", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    glb_checks = ((args.glb, rail_structure), (args.ladle_glb, ladle_structure),
                  (args.turner_glb, turner_structure), (args.strainer_glb, strainer_structure))
    glb = next((item for item in glb_checks if item[0]), None)
    if glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        source, check = glb
        bpy.ops.import_scene.gltf(filepath=str(source.resolve()))
        check(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    candidates = ((RAIL, args.candidate), (LADLE, args.ladle_candidate),
                  (TURNER, args.turner_candidate), (STRAINER, args.strainer_candidate))
    target, candidate = next(((asset, path) for asset, path in candidates if path), (None, None))
    if args.output and (candidate or not args.seat_utensils):
        parser.error("只有重新落位的正式挂杆才可保存住宅工程")
    scene = bpy.context.scene
    rail = scene.objects[RAIL]
    utensils = [scene.objects[name] for name in (LADLE, TURNER, STRAINER)]
    if candidate:
        root = scene.objects[target]
        with bpy.data.libraries.load(str(candidate.resolve()), link=True) as (_, loaded):
            loaded.collections = [root.name]
        root.instance_collection = loaded.collections[0]
    if not args.candidate and Path(bpy.path.abspath(rail.instance_collection.library.filepath)).resolve() != LIBRARY / RAIL / f"{RAIL}.blend":
        raise ValueError("挂杆未使用正式资产库")
    bpy.context.view_layer.update()
    if candidate or args.seat_utensils:
        hang_utensils(rail, utensils)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    rail_structure(rail.instance_collection.all_objects, depsgraph)
    utensil_checks = ((LADLE_BOWL, ladle_structure), (TURNER_CORE, turner_structure),
                      (STRAINER_RIM, strainer_structure))
    for root, (part, check) in zip(utensils, utensil_checks, strict=True):
        objects = root.instance_collection.all_objects
        if part in objects:
            check(objects, depsgraph)
    wall_contacts(scene, rail, depsgraph)
    utensil_contacts(rail, utensils, depsgraph)
    if args.output:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()), relative_remap=True, compress=True)
    if args.render:
        cx, cy, cz = rail.matrix_world.translation
        name = "kitchen-utensil-rail-fitted"
        scene_camera(scene, name, (cx - .84, cy - 1.17, cz - .093), (cx, cy - .055, cz - .135), 56)
        sys.argv = ["blender", "--", name, "--output", str(args.render.resolve()), "--device", "CUDA",
                    "--focus-zone", "8.1", "8.2", "10.2", "9.95", "--width", "1500", "--samples", "44"]
        render()


if __name__ == "__main__":
    main()
