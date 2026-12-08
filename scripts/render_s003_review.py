"""从组装后的住宅文件渲染各房间和整屋尺度检查图。"""

import argparse
from hashlib import sha256
from pathlib import Path
import sys

import bpy
from mathutils import Vector


DEFAULT_VIEWS = (
    "garden-arrival", "living", "dining-window-counter", "kitchen-in-use",
    "bedroom-bed", "bathroom-complete", "utility-folding", "entry-arrival-interior", "house-plan",
)
EXTERIOR_EXPOSURE_OFFSETS = dict.fromkeys(("garden-arrival", "garden-northwest", "entry-door-exterior"), -1.75)


def share_packed_images():
    # 各资产仍各自打包贴图，整屋渲染进程只加载一份相同像素和解释设置。
    canonical = {}
    shared = 0
    for image in bpy.data.images:
        if (not image.users or image.source != "FILE" or len(image.packed_files) != 1
                or image.is_dirty or image.use_multiview):
            continue
        appearance = (sha256(image.packed_file.data).digest(), image.colorspace_settings.name,
                      image.alpha_mode, image.use_view_as_render, image.use_half_precision)
        if appearance in canonical:
            image.user_remap(canonical[appearance])
            shared += 1
        else:
            canonical[appearance] = image
    print(f"渲染贴图：{len(canonical)} 份独立内容，共用 {shared} 份重复引用", flush=True)


def focus_asset_instances(scene, zone):
    # 局部验收保留住宅硬装和照明，跳过与取景区没有交集的资产实例。
    west, south, east, north = zone
    excluded = 0
    for obj in scene.objects:
        collection = obj.instance_collection
        if obj.hide_render or obj.get("garden_backdrop") or not collection or not collection.library:
            continue
        points = [obj.matrix_world @ (part.matrix_world @ Vector(corner) - collection.instance_offset)
                  for part in collection.all_objects if part.type in {"MESH", "CURVE"}
                  for corner in part.bound_box]
        if points and (min(p.x for p in points) > east or max(p.x for p in points) < west
                       or min(p.y for p in points) > north or max(p.y for p in points) < south):
            obj.hide_render = True
            excluded += 1
    print(f"局部渲染排除取景区外的资产实例：{excluded}", flush=True)


def setup_cycles(scene, device):
    scene.render.engine = "CYCLES"
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.device = "CPU"
    if device == "CUDA":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "CUDA"
        devices = prefs.get_devices_for_type("CUDA")
        if not any(item.type == "CUDA" for item in devices):
            raise RuntimeError("未发现可用 CUDA 设备，改用 --device CPU 重跑")
        for item in devices:
            item.use = item.type == "CUDA"
        scene.cycles.device = "GPU"


def plan_view(scene, camera):
    # 只改变本次渲染的遮挡，场景文件继续保留完整屋面和室内吊顶。
    for item in scene.objects:
        if item.name.startswith(("屋盖_", "ceiling_hidden_for_inspection")):
            item.hide_render = True
        if item.instance_collection and item.instance_collection.name in {"A191", "A199", "A201"}:
            item.hide_render = True
    camera.location = Vector((5, 5, 18))
    camera.rotation_euler = (0, 0, 0)
    camera.data.clip_start = 0.1
    camera.data.ortho_scale = 11.6
    return camera


def dusk_lighting(scene):
    twilight = .18
    for node in scene.world.node_tree.nodes:
        if node.type == "BACKGROUND":
            node.inputs["Strength"].default_value *= twilight
        elif node.type == "TEX_SKY":
            # 黄昏保留天空余光，取消正午太阳投出的硬边光斑。
            node.sun_disc = False
    for light in (obj for obj in scene.objects if obj.type == "LIGHT"):
        phase = light.get("lighting_phase")
        if phase == "day":
            light.data.energy *= twilight
        elif phase == "dusk":
            light.hide_render = False
    for material in bpy.data.materials:
        emission = material.get("dusk_emission")
        if emission is not None:
            shader = material.node_tree.nodes["Principled BSDF"]
            shader.inputs["Emission Strength"].default_value = emission


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("views", nargs="*", default=DEFAULT_VIEWS)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "renders/S003")
    parser.add_argument("--prefix", default="review-", help="输出图像文件名的前缀")
    parser.add_argument("--device", choices=("CPU", "CUDA"), default="CPU")
    parser.add_argument("--width", type=int, default=1600)
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--dusk", action="store_true", help="压低窗外光并切换带时段标记的室内灯")
    parser.add_argument("--texture-limit", choices=("512", "1024", "2048", "4096"),
                        help="仅限制本次渲染加载的贴图尺寸，适用于整屋外景")
    parser.add_argument("--focus-zone", type=float, nargs=4, metavar=("西", "南", "东", "北"),
                        help="局部验收取景区，单位为米")
    parser.add_argument("--substitute", nargs=2, action="append", default=[], metavar=("原位对象", "独立 BLEND"),
                        help="在本次住宅渲染中试装独立新款")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene = bpy.context.scene
    cameras = {view: scene.objects.get("camera_plan" if view == "house-plan" else view)
               for view in args.views}
    invalid = [name for name, camera in cameras.items() if camera is None or camera.type != "CAMERA"]
    if invalid:
        parser.error("工程中找不到对应相机：" + "、".join(invalid))
    for name, path in args.substitute:
        root = scene.objects.get(name)
        if root is None or root.instance_collection is None:
            parser.error(f"工程中找不到可试装的资产实例 {name}")
        package = Path(path).resolve()
        with bpy.data.libraries.load(str(package), link=True) as (available, target):
            if package.stem not in available.collections:
                parser.error(f"{package} 缺少集合 {package.stem}")
            target.collections = [package.stem]
        root.instance_collection = target.collections[0]
    if args.dusk:
        dusk_lighting(scene)
    bpy.context.view_layer.update()
    if args.focus_zone:
        west, south, east, north = args.focus_zone
        if west >= east or south >= north or "house-plan" in cameras:
            parser.error("局部取景区需为有效的矩形，并使用房间相机")
        focus_asset_instances(scene, args.focus_zone)
    share_packed_images()
    setup_cycles(scene, args.device)
    if args.texture_limit:
        scene.render.use_simplify = True
        scene.cycles.texture_limit_render = args.texture_limit
    scene.cycles.samples = args.samples
    scene.cycles.adaptive_threshold = 0.045
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.use_persistent_data = True
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    baseline_exposure = scene.view_settings.exposure
    for view in args.views:
        if view == "house-plan":
            continue
        scene.camera = cameras[view]
        scene.view_settings.exposure = baseline_exposure + EXTERIOR_EXPOSURE_OFFSETS.get(view, 0.0)
        scene.render.resolution_x, scene.render.resolution_y = args.width, round(args.width * 0.72)
        scene.render.filepath = str(output / f"{args.prefix}{view}.png")
        bpy.ops.render.render(write_still=True)
    if "house-plan" in cameras:
        scene.camera = plan_view(scene, cameras["house-plan"])
        scene.view_settings.exposure = baseline_exposure
        scene.render.resolution_x = scene.render.resolution_y = args.width
        scene.render.filepath = str(output / f"{args.prefix}house-plan.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
