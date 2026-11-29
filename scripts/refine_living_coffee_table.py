"""精修原三足茶几的弧面封边、橡木纹和装配结构。"""

import argparse
from math import cos, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_s003_bookshelf_study import white_oak_material
from build_s003_lived_in import ring_surface
from build_s003_living import room_material

ASSET = "living-coffee-table"
HEIGHT, RADIUS = 0.3935, 0.366
WOOD_TILE = 0.50


def turned(name, profile, material, sides, offset=0, band_grain=False, bottom=True, top=True):
    angles = [tau * step / sides for step in range(sides)]
    rings = [[(radius * cos(angle), radius * sin(angle), z) for angle in angles]
             for radius, z in profile]
    shape = ring_surface(name, rings, [material], caps=(bottom, top), closed_rows=not bottom and not top)
    uv = shape.data.uv_layers.active
    uv.name = "WoodUV"
    circumference = tau * max(radius for radius, _ in profile)
    for face in shape.data.polygons:
        for index in face.loop_indices:
            co = shape.data.vertices[shape.data.loops[index].vertex_index].co
            u, v = uv.data[index].uv
            if len(face.vertices) != 4:
                u, v = co.x / WOOD_TILE, co.y / WOOD_TILE
            elif band_grain:
                u, v = co.z / WOOD_TILE, u * circumference / WOOD_TILE
            else:
                u, v = u * circumference / WOOD_TILE, co.z / WOOD_TILE
            uv.data[index].uv = (u + offset, v)
    return shape


def table():
    oak, _ = white_oak_material("茶几_白橡木面板与车削腿", "WoodUV")
    shader = oak.node_tree.nodes["Principled BSDF"]
    shader.inputs["Coat Weight"].default_value = 0.11
    shader.inputs["Coat Roughness"].default_value = 0.46
    for node in oak.node_tree.nodes:
        if node.type == "NORMAL_MAP":
            node.inputs["Strength"].default_value = 0.44
    rubber = room_material("茶几_底脚防滑软木", (0.21, 0.133, 0.078), 0.75)

    # 内板与独立弯木圈同高，外边下口以小半径接连续斜面。
    core = turned("茶几_双面贴白橡木皮台芯", ((0.3520, 0.363), (0.35295, 0.3635),
                                            (0.35295, HEIGHT)), oak, 144)
    edge = turned("茶几_环向实木包边", (
        (0.353, 0.363), (0.354, 0.363), (0.357, 0.365), (0.3635, 0.374),
        (0.3656, 0.3785), (RADIUS, 0.3825), (RADIUS, 0.3878),
        (0.3653, 0.3900), (0.3635, 0.3923), (0.3606, HEIGHT), (0.353, HEIGHT),
    ), oak, 144, offset=0.41, band_grain=True, bottom=False, top=False)
    hub = turned("茶几_底面榫接承重盘", ((0.204, 0.309), (0.218, 0.309), (0.223, 0.313),
                                        (0.227, 0.321), (0.230, 0.359),
                                        (0.227, 0.363), (0.216, 0.363)), oak, 96, offset=0.19, band_grain=True)
    parts = [core, edge, hub]
    for i in range(1, 4):
        angle = tau / 4 + (i - 1) * tau / 3
        center = Vector((0.179 * cos(angle), 0.179 * sin(angle), 0))
        brim = center * 1.20
        pad = turned(f"茶几_软木止滑脚垫_{i}", ((0.0235, 0.0), (0.0250, 0.0), (0.0255, 0.001),
                                         (0.0255, 0.0032)), rubber, 48)
        pad.location = brim
        profile = (
            (0.0248, 0.0032), (0.0260, 0.007), (0.0262, 0.014), (0.0270, 0.044),
            (0.0290, 0.115), (0.0322, 0.185), (0.0358, 0.253), (0.0374, 0.294),
            (0.0388, 0.305), (0.0372, 0.309), (0.028, 0.309), (0.0268, 0.325),
            (0.0248, 0.326),
        )
        leg = turned(f"茶几_外展车削木腿_{i}", profile, oak, 64, offset=0.21 * i)
        for vertex in leg.data.vertices:
            height = min(vertex.co.z / 0.309, 1)
            position = brim.lerp(center, height)
            vertex.co.x += position.x
            vertex.co.y += position.y
        # 圆榫入盲孔 17 mm，肩部压在承重盘底面。
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.02825, depth=0.024,
                                            location=(center.x, center.y, 0.316))
        cutter = bpy.context.object
        cutter.data.materials.append(oak)
        bore = hub.modifiers.new("车削腿盲榫孔", "BOOLEAN")
        bore.operation = "DIFFERENCE"
        bore.object = cutter
        bpy.context.view_layer.objects.active = hub
        bpy.ops.object.modifier_apply(modifier=bore.name)
        bpy.data.objects.remove(cutter, do_unlink=True)
        parts.extend((leg, pad))
    return parts


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1:])
    output = args.output.resolve()
    if output.name != ASSET or output == ROOT / "assets" / ASSET:
        cli.error("请在正式资产库之外指定 living-coffee-table 输出目录")
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    collection = bpy.data.collections.new(ASSET)
    bpy.context.scene.collection.children.link(collection)
    collection.asset_mark()
    for part in table():
        bpy.context.scene.collection.objects.unlink(part)
        collection.objects.link(part)
    bpy.context.view_layer.update()
    bpy.ops.file.pack_all()
    bpy.data.libraries.write(str(output / f"{ASSET}.blend"), {collection}, fake_user=True, compress=True)
    bpy.ops.export_scene.gltf(filepath=str(output / f"{ASSET}.glb"), export_format="GLB", export_apply=True)


if __name__ == "__main__":
    main()
