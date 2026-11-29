"""升级起居地毯的篮织面层、翻包边和独立防滑毡垫。"""

import argparse
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_s003_dining import rounded_rectangle
from build_s003_kitchen_everyday import tube
from build_s003_lived_in import ring_surface
from build_s003_living import room_material, textile

ASSET = "living-rug"
# 延用现有茶几和地板接触尺寸。毡垫厚 5 mm，织物含包边厚 15 mm。
WIDTH, LENGTH, TOP = 2.110, 2.630, 0.020
PAD = 0.005
CORNERS = 12
# 纹理未给出物理幅宽，按图中股线计数和地毯束纱粗细确定。
WEAVE_TILE = 0.20


def woven_wool(source):
    material = room_material("地毯_原色羊毛篮织", (0.53, 0.49, 0.45), 0.68)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes["Principled BSDF"]
    shader.inputs["Sheen Weight"].default_value = 0.28
    shader.inputs["Sheen Roughness"].default_value = 0.72
    shader.inputs["Specular IOR Level"].default_value = 0.26
    for channel, suffix in (("Base Color", "Color"), ("Roughness", "Roughness"), ("Normal", "NormalGL")):
        image = bpy.data.images.load(str(source / f"Carpet014_2K-JPG_{suffix}.jpg"), check_existing=True)
        image.colorspace_settings.name = "sRGB" if channel == "Base Color" else "Non-Color"
        texture = nodes.new("ShaderNodeTexImage")
        texture.image = image
        signal = texture.outputs["Color"]
        if channel == "Normal":
            normal = nodes.new("ShaderNodeNormalMap")
            normal.inputs["Strength"].default_value = 0.55
            links.new(signal, normal.inputs["Color"])
            signal = normal.outputs[0]
        links.new(signal, shader.inputs[channel])
    return material


def rug_layer(name, profile, materials):
    rings = [list(rounded_rectangle(WIDTH - 2 * inset, LENGTH - 2 * inset, z, radius, CORNERS))
             for inset, z, radius in profile]
    return ring_surface(name, rings, materials, caps=(True, True)), len(rings[0])


def rug(source):
    wool = woven_wool(source)
    binding = textile("地毯_浅烟褐斜纹包边", (0.307, 0.256, 0.213))
    backing = textile("地毯_背面棉经布", (0.33, 0.294, 0.248))
    felt = textile("地毯_淡褐防滑毡垫", (0.20, 0.169, 0.138))
    # 下口翻到背面，织物边缘由连续包边夹住。
    cover, columns = rug_layer("羊毛平织毯与连续翻包边", (
        (0.0190, PAD, 0.013),
        (0.0065, 0.0052, 0.012),
        (0.0019, 0.0075, 0.013),
        (0.0000, 0.0110, 0.015),
        (0.0002, 0.0150, 0.015),
        (0.0028, 0.0181, 0.014),
        (0.0066, 0.0192, 0.012),
        (0.0170, 0.0192, 0.010),
        (0.0200, 0.0186, 0.009),
        (0.0235, TOP, 0.009),
    ), [binding, wool, backing])
    polygons = cover.data.polygons
    for face in polygons:
        if face.index == len(polygons) - 2:
            face.material_index = 2
        elif face.index >= 8 * columns:
            face.material_index = 1
    uv = cover.data.uv_layers.active
    for face in polygons:
        for loop in face.loop_indices:
            if face.material_index == 0:
                # 斜纹包边沿周长展开，保持经纱方向沿毯缘。
                u, v = uv.data[loop].uv
                uv.data[loop].uv = (u * 2 * (WIDTH + LENGTH) / 0.30, v * 0.12)
            else:
                vertex = cover.data.vertices[cover.data.loops[loop].vertex_index].co
                repeats = WEAVE_TILE if face.material_index == 1 else 0.30
                uv.data[loop].uv = (vertex.x / repeats, vertex.y / repeats)
    pad, _ = rug_layer("独立内缩防滑毡垫", (
        (0.043, 0.000, 0.014),
        (0.040, 0.001, 0.015),
        (0.040, 0.004, 0.015),
        (0.043, PAD, 0.014),
    ), [felt])
    for face in pad.data.polygons:
        for loop in face.loop_indices:
            vertex = pad.data.vertices[pad.data.loops[loop].vertex_index].co
            pad.data.uv_layers.active.data[loop].uv = (vertex.x / 0.30, vertex.y / 0.30)
    thread = room_material("地毯_同色包边收口线", (0.218, 0.182, 0.147), 0.82)
    inset = 0.014
    edge = list(rounded_rectangle(WIDTH - 2 * inset, LENGTH - 2 * inset, 0.01918, 0.011, CORNERS))
    # 线芯半埋入包边，收口留在远离转角的直边中部。
    join = (edge[CORNERS - 1][0] + edge[CORNERS][0]) / 2, edge[CORNERS][1], 0.01918
    closure = tube("包边折口的棉线绳芯", [join, *edge[CORNERS:], *edge[:CORNERS], join], 0.00046, thread, sides=8)
    return cover, pad, closure


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--textures", type=Path, default=ROOT / "assets/materials/carpet014")
    cli.add_argument("--output", type=Path, required=True, help="独立输出目录，目录名为 living-rug")
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1:])
    output = args.output.resolve()
    if output.name != ASSET or output == ROOT / "assets" / ASSET:
        cli.error("请指定正式资产库之外的 living-rug 输出目录")
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    collection = bpy.data.collections.new(ASSET)
    bpy.context.scene.collection.children.link(collection)
    collection.asset_mark()
    for obj in rug(args.textures.resolve()):
        bpy.context.scene.collection.objects.unlink(obj)
        collection.objects.link(obj)
    bpy.context.view_layer.update()
    bpy.ops.file.pack_all()
    bpy.data.libraries.write(str(output / f"{ASSET}.blend"), {collection}, fake_user=True, compress=True)
    bpy.ops.export_scene.gltf(filepath=str(output / f"{ASSET}.glb"), export_format="GLB", export_apply=True)


if __name__ == "__main__":
    main()
