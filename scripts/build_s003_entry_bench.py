"""玄关换鞋凳的原板脚款和当代薄沿款。"""

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bookshelf_study import white_oak_material
from build_s003_dining import rounded_rectangle
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, own_collection, room_material, write_asset_package
from texture_a019_study import RESOLUTION, save_image


BENCH = "entry-bench"
SLIM_BENCH = "A317"
SLIM_LEG = "薄沿凳_微外展合金脚"
PAD = "换鞋凳_静音底毡"
SLIM_RAIL = "薄沿凳_内退纵撑"
CROSSBAR = "薄沿凳_端部承托横枨"
SEAT = "换鞋凳_面板"
SEAT_TOP = .470
AXIS = Vector((7.30, 2.72, 0.))
END_TILE = .48


def oak_end_grain():
    coord = np.arange(RESOLUTION, dtype=np.float32) * (END_TILE / RESOLUTION)
    x, z = coord[None, :] - .21, coord[:, None] + .12
    radius = np.hypot(x, .87*z)
    phase = radius/.0031 + .25*np.sin(47*radius) + .13*np.sin(118*x + 28*z)
    earlywood = np.exp(-(.30 - phase % 1.)**2/.021)
    rays = np.clip((np.cos(211*np.arctan2(x, z) + .35*np.sin(47*x)) - .83) / .17, 0, 1)
    pores = earlywood * np.maximum(0, np.sin(6660*x + 2120*z) * np.cos(7750*z - 3740*x))**3
    brightness = 1. + .023*np.sin(23*x + 33*z) - .072*earlywood + .031*rays - .053*pores
    colorway = (.573, .482, .394)
    material = room_material("换鞋凳_白橡横截面", colorway, .47)
    with TemporaryDirectory() as temp:
        color = save_image("EntryBench_白橡年轮_BaseColor",
                           brightness[:, :, None] * np.array(colorway, dtype=np.float32),
                           False, output=Path(temp), pack=True)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    image = nodes.new("ShaderNodeTexImage")
    image.image = color
    links.new(image.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
    return material


def sculpted_board(name, section, center_y, grain, materials, origin, offset):
    rings = [[(x, y + center_y, z) for x, y, z in rounded_rectangle(*shape, 12)]
             for shape in section]
    obj = ring_surface(name, rings, materials, caps=(True, True))
    uv = obj.data.uv_layers.active
    uv.name = "WoodUV"
    for face in obj.data.polygons:
        normal = max(range(3), key=lambda i: abs(face.normal[i]))
        across = next(i for i in range(3) if i != normal and i != grain)
        end = normal == grain
        along = next(i for i in range(3) if i not in (normal, across)) if end else grain
        face.material_index = int(end)
        for index in face.loop_indices:
            point = obj.data.vertices[obj.data.loops[index].vertex_index].co
            if end:
                uv.data[index].uv = (.50 + point[across] / END_TILE,
                                     .40 + (point[along] - (center_y if along == 1 else section[0][2])) / END_TILE)
            else:
                uv.data[index].uv = (offset[0] + point[across] / .57, offset[1] + point[along] / 1.25)
    obj.location = origin
    return obj


def bench(wood, origin):
    felt = room_material("换鞋凳_密实烟褐毡", (.124, .095, .067), .87)
    wood_parts = [wood, oak_end_grain()]
    seat_section = ((.383, 1.043, .425, .011), (.391, 1.051, .426, .014),
                    (.405, 1.073, .438, .019), (.410, 1.080, .447, .022),
                    (.410, 1.080, .463, .022), (.408, 1.078, .467, .021),
                    (.402, 1.072, SEAT_TOP, .018))
    parts = [sculpted_board(SEAT, seat_section, 0., 1, wood_parts, origin, (.45, .53))]
    for index, side in enumerate((-1, 1)):
        y = side * .440
        # 立板朝地面收窄，底面与毡片共用原支撑区。
        section = ((.321, .032, .002, .004), (.326, .035, .004, .0055),
                   (.329, .036, .025, .006), (.336, .037, .171, .006),
                   (.352, .038, .368, .006), (.355, .039, .421, .006),
                   (.351, .035, .426, .004))
        parts.append(sculpted_board("换鞋凳_收脚整木立板", section, y, 2, wood_parts, origin, (.27 + .29*index, .18)))
        for x in (-.120, .120):
            pad = ring_surface(PAD, [
                [(px + x, py + y, z) for px, py, _ in rounded_rectangle(.065, .026, z, .006, 8)]
                for z in (0., .0021)], [felt], caps=(True, True))
            pad.location = origin
            parts.append(pad)
    # 深入两块板脚的撑梁保持原有凳下可用深度。
    rail = [(.029, .880, .258, .004), (.035, .888, .261, .0055),
            (.035, .888, .331, .0055), (.029, .880, .334, .004)]
    parts.append(sculpted_board("换鞋凳_后置实木撑梁", rail, 0., 1, wood_parts,
                                origin + Vector((-.118, 0, 0)), (.12, .76)))
    bpy.context.view_layer.update()
    return parts


def thin_entry_bench():
    from refine_reading_chair import bent_rail

    origin = Vector()
    oak, _ = white_oak_material('薄沿凳_白橡开放漆', 'WoodUV')
    with bpy.data.libraries.load(str(LIBRARY / BENCH / f'{BENCH}.blend')) as (_, target):
        target.materials = ['换鞋凳_白橡横截面']
    end_grain, = target.materials
    metal = room_material('薄沿凳_温炭灰细砂合金', (.066, .060, .054), .38, .24)
    glide = room_material('薄沿凳_底部止滑毡', (.041, .038, .034), .87)
    # 下缘斜削保持坐感圆润，立面仅露窄边，坐面仍覆盖原有随身物件。
    seat = ((.363, 1.035, .442, .023), (.378, 1.050, .445, .027),
            (.401, 1.072, .453, .033), (.410, 1.080, .460, .036),
            (.410, 1.080, .465, .036), (.407, 1.077, .469, .034),
            (.402, 1.072, SEAT_TOP, .032))
    parts = [sculpted_board(SEAT, seat, 0, 1, [oak, end_grain], origin, (.45, .53))]
    for sy in (-1, 1):
        y = sy * .421
        crossbar = rounded_box(CROSSBAR, (0, y, .428),
                               (.286, .038, .031), .007, metal)
        parts.append(crossbar)
        for sx in (-1, 1):
            def point(x, along, z):
                return sx * x, sy * along, z
            foot = point(.137, .464, .003)
            spans = ((foot, point(.138, .460, .145), point(.124, .429, .325),
                      point(.118, .420, .433), (.023, .025), (.035, .030), 36),)
            parts.append(bent_rail(SLIM_LEG, spans, metal, Vector((1, 0, 0)), 0.0))
            parts.append(rounded_box(PAD, (foot[0], foot[1], .00155),
                                     (.022, .024, .0031), .0015, glide))
    for x in (-.092, .092):
        parts.append(rounded_box(SLIM_RAIL, (x, 0, .428),
                                 (.026, .852, .0295), .005, metal))
    return parts



def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", required=True, type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    directory = args.candidate.resolve()
    if directory.name != SLIM_BENCH or directory.is_relative_to(LIBRARY):
        parser.error(f"请在正式库外指定 {SLIM_BENCH} 目录")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    write_asset_package(own_collection(SLIM_BENCH, thin_entry_bench(), Vector()), directory)


if __name__ == "__main__":
    main()
