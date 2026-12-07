"""制作独立的 A301 横向餐吊灯，并复用 A135 吊点试装。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_dining_lighting import PENDANT
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, cylinder, own_collection, room_material, write_asset_package
from refine_living_sofa_upholstery import outline
from render_s003_review import main as render


ASSET = "A301"
CANOPY = "餐吊灯_天花同色窄吊盘"
DIFFUSER = "餐吊灯_下照缎面乳白扩散条"
DROP = -1.155
EMITTER_WIDTH = .925
EMITTER_DEPTH = .049


def layers(name, sections, material):
    rings = [outline(width, depth, radius, z) for width, depth, radius, z in sections]
    return ring_surface(name, rings, [material], caps=(True, True))


def build(output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    anodized = room_material("餐吊灯_深砂锡色铝", (.123, .099, .078), .385, .65)
    ivory = room_material("餐吊灯_暖白粉末漆", (.72, .683, .611), .52)
    optic = room_material("餐吊灯_乳白微棱镜面板", (.83, .799, .738), .32)
    cord = room_material("餐吊灯_深暖灰细吊线", (.034, .029, .025), .58)
    housing = layers("餐吊灯_两端收圆宽缘型材", [
        (.948, .052, .025, DROP + .014), (.952, .054, .026, DROP + .002),
        (.963, .061, .028, DROP), (1.025, .088, .042, DROP + .003),
        (1.049, .109, .052, DROP + .010), (1.050, .110, .054, DROP + .014),
        (1.035, .101, .048, DROP + .021), (1.005, .082, .039, DROP + .031),
        (.960, .064, .031, DROP + .037), (.922, .051, .024, DROP + .039),
    ], anodized)
    lens = layers(DIFFUSER, [
        (EMITTER_WIDTH, EMITTER_DEPTH, .024, DROP + .004), (.931, .050, .0247, DROP + .006),
        (.932, .051, .025, DROP + .011),
    ], optic)
    canopy = layers(CANOPY, [
        (.741, .073, .033, -.020), (.748, .081, .038, -.017),
        (.753, .085, .041, -.011), (.753, .085, .041, -.001),
        (.751, .083, .040, 0),
    ], ivory)
    parts = [housing, lens, canopy]
    for x in (-.318, .318):
        from_top = -.030
        to_body = DROP + .052
        parts.extend((
            cylinder("餐吊灯_吊盘夹线孔套", (x, 0, -.023), .006, .012, ivory, vertices=56),
            cylinder("餐吊灯_细吊线", (x, 0, (from_top + to_body) / 2),
                     .00175, from_top - to_body + .006, cord, vertices=32),
            cylinder("餐吊灯_灯体应力套", (x, 0, DROP + .046), .0055, .017, anodized, vertices=56),
        ))
    write_asset_package(own_collection(ASSET, parts, (0, 0, 0)), output)


def trial(package, dusk):
    scene = bpy.context.scene
    original = scene.objects[PENDANT]
    table = scene.objects["dining-table"]
    with bpy.data.libraries.load(str(package), link=not dusk) as (_, target):
        target.collections = [ASSET]
    original.instance_collection = target.collections[0]
    original.rotation_euler.z = table.rotation_euler.z
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    ceiling = scene.objects["ceiling_hidden_for_inspection"].evaluated_get(graph)
    canopy = original.instance_collection.objects[CANOPY]
    canopy_top = max((original.matrix_world @ canopy.matrix_world @ Vector(point)).z for point in canopy.bound_box)
    ceiling_face = min((ceiling.matrix_world @ Vector(point)).z for point in ceiling.bound_box)
    ceiling_gap = abs(canopy_top - ceiling_face)
    if ceiling_gap > .0005 or (original.location.xy - table.location.xy).length > .001:
        raise ValueError(f"餐吊灯未贴顶或未对齐餐桌，贴顶误差 {ceiling_gap*1000:.2f} mm")
    deck = max((table.matrix_world @ part.matrix_world @ Vector(corner)).z
               for part in table.instance_collection.all_objects if part.type == "MESH" for corner in part.bound_box)
    headroom = original.location.z + DROP - deck
    if not .75 <= headroom <= 1.20:
        raise ValueError(f"餐吊灯与桌面高差 {headroom:.3f} m")
    fixture, = (obj for obj in scene.objects if obj.type == "LIGHT" and obj.get("fixture") == PENDANT)
    fixture.data.shape = "RECTANGLE"
    fixture.data.size = EMITTER_WIDTH
    fixture.data.size_y = EMITTER_DEPTH
    fixture.data.energy = 27
    fixture.data.spread = 1.84
    fixture.data.use_temperature = True
    fixture.data.temperature = 3000
    fixture.data.color = (1, 1, 1)
    fixture.location = original.matrix_world @ Vector((0, 0, DROP - .004))
    fixture.rotation_euler.z = original.rotation_euler.z
    if dusk:
        scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value *= .055
        lens = original.instance_collection.objects[DIFFUSER]
        shader = lens.active_material.node_tree.nodes["Principled BSDF"]
        shader.inputs["Emission Color"].default_value = (1, .72, .48, 1)
        shader.inputs["Emission Strength"].default_value = 2.4
    print(f"A301 吊盘贴顶误差 {ceiling_gap*1000:.3f} mm，灯体底面至桌面 {headroom*1000:.1f} mm。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--candidate", type=Path)
    group.add_argument("--trial", type=Path)
    parser.add_argument("--dusk", action="store_true")
    args, render_args = parser.parse_known_args(sys.argv[sys.argv.index("--") + 1:])
    if args.trial:
        trial(args.trial.resolve(), args.dusk)
        if render_args:
            sys.argv[sys.argv.index("--") + 1:] = render_args
            render()
        return
    output = args.candidate.resolve()
    if output.name != ASSET or output.is_relative_to(LIBRARY) or args.dusk or render_args:
        parser.error(f"请指定正式库外的 {ASSET} 目录")
    build(output)


if __name__ == "__main__":
    main()
