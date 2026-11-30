"""复验厨房钢盆的开孔、密封、压爪与提篮。"""

import argparse
from math import cos, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_kitchen_modules import WORKTOP
from build_s003_living import LIBRARY
from build_s003_sink_basin import BASIN, BASKET_AXIS, BASKET_LIFT, BASKET_SECTORS, DRAIN_Y, OUTLET_BORE_RADIUS
from check_s001_door_sweep import geometry, tree
from check_s003_oven import intersects
from check_s003_wardrobe import bounds
from render_s003_review import main as render


UP = Vector((0, 0, 1))


def check_drain(parts):
    basket = parts[BASKET_AXIS]
    depsgraph = bpy.context.evaluated_depsgraph_get()
    own, fixed = [], []
    for obj in parts:
        if obj.type != "MESH":
            continue
        mesh = geometry(obj.evaluated_get(depsgraph))
        if obj.parent == basket:
            own.append((obj.name, mesh, obj.matrix_world.copy()))
        else:
            fixed.append((obj.name, tree(mesh, obj.matrix_world)))
    if len(own) != 3:
        raise ValueError("提篮、拉杆和圆帽应共同挂在独立轴下")
    closed = [bvh for _, bvh in fixed] + [tree(mesh, world) for _, mesh, world in own]
    radius = OUTLET_BORE_RADIUS * .84
    for index in range(BASKET_SECTORS):
        angle = tau * (index + .5) / BASKET_SECTORS
        start = Vector((radius * cos(angle), DRAIN_Y + radius * sin(angle), -.15))
        if any(bvh.ray_cast(start, -UP, .10)[0] is not None for bvh in closed):
            raise ValueError(f"第 {index + 1} 条提篮冲孔至尾管的垂直验收线受阻")
    for mm in range(0, round(BASKET_LIFT * 1000) + 1, 5):
        slide = Matrix.Translation((0, 0, mm / 1000))
        for name, mesh, world in own:
            bvh = tree(mesh, slide @ world)
            for label, obstacle in fixed:
                if bvh.overlap(obstacle):
                    raise ValueError(f"提篮高度 {mm} mm：{name} 与 {label} 相交")
    print(f"{BASKET_SECTORS} 条提篮至尾管的验收线通畅，提篮可竖直取出 {BASKET_LIFT * 1000:.0f} mm", flush=True)
    return basket


def check_installation(root):
    scene = bpy.context.scene
    worktop = scene.objects[WORKTOP]
    mounting, obstacles, slabs = [], [], []
    area = bounds([root.matrix_world @ Vector((x, y, z))
                   for x in (-.38, .38) for y in (-.23, .23) for z in (-.28, .012)])
    for item in bpy.context.evaluated_depsgraph_get().object_instances:
        if item.object.type != "MESH":
            continue
        world = item.matrix_world.copy()
        box = bounds([world @ Vector(corner) for corner in item.object.bound_box])
        if not intersects(box, area):
            continue
        owner = item.parent.original if item.parent else None
        name = item.object.original.name
        record = name, box, tree(geometry(item.object), world)
        (mounting if owner == root else obstacles).append(record)
        if owner == worktop:
            slabs.append(record)
    gasket = "水槽_卷边下连续密封带"
    pads = "水槽_台面折边压爪"
    contact_tolerance = .00015
    for name, box, bvh in mounting:
        for other, bounds_other, bvh_other in obstacles:
            if not intersects(box, bounds_other) or not bvh.overlap(bvh_other):
                continue
            if any(bvh_other == slab[2] for slab in slabs):
                if (name == gasket and box[2][0] >= bounds_other[2][1] - contact_tolerance
                        or name.startswith(pads) and box[2][1] <= bounds_other[2][0] + contact_tolerance):
                    continue
            raise ValueError(f"安装后 {name} 与 {other} 相交")
    seal = next(box for name, box, _ in mounting if name == gasket)
    clamps = [box for name, box, _ in mounting if name.startswith(pads)]
    if len(clamps) != 4:
        raise ValueError("台上式水槽应有四个台下压点")
    for box in clamps:
        x = sum(box[0]) / 2
        side = -1 if sum(box[1]) / 2 < root.location.y else 1
        y = (box[1][0] if side < 0 else box[1][1]) - side * .004
        point = Vector((x, y, box[2][1] - .002))
        hits = [hit for _, _, bvh in slabs if (hit := bvh.ray_cast(point, UP, .004)[0]) is not None]
        if len(hits) != 1 or abs(hits[0].z - box[2][1]) > contact_tolerance:
            raise ValueError(f"台面压爪没有贴实，测点 {tuple(point)}")
        seal_y = (seal[1][0] if side < 0 else seal[1][1]) - side * .0025
        above = Vector((x, seal_y, seal[2][0] + .006))
        hits = [hit for _, _, bvh in slabs if (hit := bvh.ray_cast(above, -UP, .008)[0]) is not None]
        if len(hits) != 1 or abs(hits[0].z - seal[2][0]) > contact_tolerance:
            raise ValueError(f"密封带标高与台面不符，测点 {tuple(above)}")
    print("盆体与台面开孔无相交，连续密封带与四只台下压爪落位通过", flush=True)


def main():
    parser = argparse.ArgumentParser()
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--glb", type=Path)
    source.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        check_drain(bpy.context.scene.objects)
        return
    scene = bpy.context.scene
    root = scene.objects[BASIN]
    if args.candidate:
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, loaded):
            loaded.collections = [BASIN]
        root.instance_collection = loaded.collections[0]
        bpy.context.view_layer.update()
    elif Path(bpy.path.abspath(root.instance_collection.library.filepath)).resolve() != LIBRARY / BASIN / f"{BASIN}.blend":
        raise ValueError("钢盆链接未解析到正式资产库")
    basket = check_drain(root.instance_collection.all_objects)
    check_installation(root)
    if args.render:
        scene_camera(scene, "kitchen-sink-basket-lift", (7.79, 8.97, 1.52), (7.99, 9.51, .87), 49)
        params = ["--output", str(args.render.resolve()), "--device", "CUDA", "--focus-zone",
                  "6.9", "8.26", "9.1", "9.82", "--width", "1440", "--samples", "44"]
        sys.argv = ["blender", "--", "kitchen-sink-detail", *params]
        render()
        basket.location.z += BASKET_LIFT
        bpy.context.view_layer.update()
        sys.argv = ["blender", "--", "kitchen-sink-basket-lift", *params]
        render()


if __name__ == "__main__":
    main()
