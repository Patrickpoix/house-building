"""回导 GLB 后渲染几何或 PBR 检查图。"""

import argparse
from math import radians
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


VIEWS = {
    "front": (2, -4, 2),
    "rear": (-2, 4, 2.4),
    "side": (4, -0.4, 0.7),
    "top": (0, -0.01, 4),
    "bottom": (1, -2, -4),
    "underside-front": (4, -0.4, -1.55),
}


def main():
    if "--" not in sys.argv:
        raise SystemExit("用法：blender -b --python render_geometry_check.py -- 输入.glb 输出.png [--preserve-materials]")
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--preserve-materials", action="store_true")
    parser.add_argument("--view", choices=VIEWS, default="front")
    parser.add_argument("--direction", type=float, nargs=3, metavar=("X", "Y", "Z"),
                        help="从取景中心指向相机，覆盖预设视角")
    parser.add_argument("--size", type=int, default=768, help="方形图像的边长，单位为像素")
    parser.add_argument("--samples", type=int, default=24, help="Cycles 采样数")
    parser.add_argument("--focus", type=float, nargs=3, metavar=("X", "Y", "Z"),
                        help="近景取景中心，使用资产本地米制坐标")
    parser.add_argument("--ortho-scale", type=float, help="近景取景宽度，单位为米")
    parser.add_argument("--rotate-x", metavar=("对象", "角度"), nargs=2, action="append", default=[])
    parser.add_argument("--rotate-z", metavar=("对象", "角度"), nargs=2, action="append", default=[])
    parser.add_argument("--translate-x", metavar=("对象", "米"), nargs=2, action="append", default=[])
    parser.add_argument("--translate-y", metavar=("对象", "米"), nargs=2, action="append", default=[])
    parser.add_argument("--translate-z", metavar=("对象", "米"), nargs=2, action="append", default=[])
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.ortho_scale is not None and args.ortho_scale <= 0:
        parser.error("--ortho-scale 必须大于零")
    if args.size <= 0 or args.samples <= 0:
        parser.error("像素尺寸和采样数必须大于零")
    view = Vector(args.direction if args.direction is not None else VIEWS[args.view])
    if view.length_squared <= 0:
        parser.error("相机方向不能为零向量")
    source, destination = args.source, args.destination
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source.resolve()))
    for name, angle, axis in [*((name, angle, "X") for name, angle in args.rotate_x),
                              *((name, angle, "Z") for name, angle in args.rotate_z)]:
        target = bpy.context.scene.objects.get(name)
        if target is None:
            raise ValueError(f"回导场景缺少指定轴心 {name}")
        target.matrix_basis @= Matrix.Rotation(radians(float(angle)), 4, axis)
    translations = [*((name, (float(distance), 0, 0)) for name, distance in args.translate_x),
                    *((name, (0, float(distance), 0)) for name, distance in args.translate_y),
                    *((name, (0, 0, float(distance))) for name, distance in args.translate_z)]
    for name, offset in translations:
        target = bpy.context.scene.objects.get(name)
        if target is None:
            raise ValueError(f"回导场景缺少指定移动轴 {name}")
        target.matrix_basis @= Matrix.Translation(offset)
    bpy.context.view_layer.update()
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    if not meshes:
        raise RuntimeError("输入中没有网格")
    points = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
    low = Vector(tuple(min(point[i] for point in points) for i in range(3)))
    high = Vector(tuple(max(point[i] for point in points) for i in range(3)))
    center = (low + high) / 2
    extent = max(high - low)
    if extent <= 0:
        raise RuntimeError("网格包围盒无体积")
    if not args.preserve_materials:
        material = bpy.data.materials.new("geometry_preview")
        material.diffuse_color = (0.65, 0.68, 0.66, 1)
        for obj in meshes:
            obj.data.materials.clear()
            obj.data.materials.append(material)
    direction = view.normalized()
    fill_side = Vector((-direction.y, direction.x, 0)).normalized()
    for offset, power, size in ((direction * 3 + fill_side * 1.35 + Vector((0, 0, 2)), 460, 2.8),
                                (direction * 2.8 - fill_side * 1.8 + Vector((0, 0, 0.8)), 210, 3.5)):
        bpy.ops.object.light_add(type="AREA", location=center + extent * offset)
        light = bpy.context.object
        light.data.energy = power * extent * extent
        light.data.size = size * extent
        light.rotation_euler = (center - light.location).to_track_quat("-Z", "Y").to_euler()
    focus = Vector(args.focus) if args.focus is not None else center
    # 正交取景不依赖镜距。让最近的包围盒角点也落在近裁切面之后。
    nearest = max((point - focus).dot(direction) for point in points)
    bpy.ops.object.camera_add(location=focus + direction * (nearest + extent))
    camera = bpy.context.object
    camera.data.clip_start = extent * .01
    camera.rotation_euler = (focus - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = args.ortho_scale if args.ortho_scale is not None else extent * 1.8
    scene = bpy.context.scene
    scene.camera = camera
    scene.world = bpy.data.worlds.new("geometry_preview_world")
    scene.world.color = (0.3, 0.3, 0.3)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x = scene.render.resolution_y = args.size
    scene.render.resolution_percentage = 100
    destination.parent.mkdir(parents=True, exist_ok=True)
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(destination.resolve())
    bpy.ops.render.render(write_still=True)
    print(f"预览：{len(meshes)} 个网格；包围盒 {tuple(high - low)}")


if __name__ == "__main__":
    main()
