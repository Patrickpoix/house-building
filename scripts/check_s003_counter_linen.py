"""核对台沿布成品厚度、缝边和住宅石英台承托。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import TOWEL
from build_s003_kitchen_linen import FABRIC, HEM, LINEN_BODY, LINEN_SEAM, SIZE_X, TOP_OFFSET
from build_s003_kitchen_modules import NORTH_TOP
from build_s003_living import LIBRARY
from check_s001_door_sweep import geometry, tree
from render_s003_review import main as render


WORKTOP = "A186"
UP, FRONT = Vector((0, 0, 1)), Vector((0, -1, 0))


def linen_shape(objects, depsgraph):
    cloth, seam = objects[LINEN_BODY], objects[LINEN_SEAM]
    body = tree(geometry(cloth.evaluated_get(depsgraph)), cloth.matrix_world)
    values = []
    for x in (0, -SIZE_X / 2 + .55 * HEM, SIZE_X / 2 - .55 * HEM):
        position = Vector((x, .085, TOP_OFFSET))
        top = body.ray_cast(position + .008 * UP, -UP, .012)[0]
        bottom = body.ray_cast(position - .008 * UP, UP, .012)[0]
        if top is None or bottom is None:
            raise ValueError("裁片或双折边不连续")
        values.append(top.z - bottom.z)
    thread = tree(geometry(seam.evaluated_get(depsgraph)), seam.matrix_world)
    if abs(values[0] - FABRIC) > .00007 or not all(.0014 < d < .00185 for d in values[1:]):
        raise ValueError(f"台沿布双折厚度不符 {values}")
    if not body.overlap(thread):
        raise ValueError("锁式缝线未穿入折边")
    print(f"布身厚 {values[0]*1000:.2f} mm，两侧双折边 {values[1]*1000:.2f}/{values[2]*1000:.2f} mm。",
          flush=True)


def room_contacts(scene, root, depsgraph):
    cloth = root.instance_collection.all_objects[LINEN_BODY]
    cloth_matrix = root.matrix_world @ Matrix.Translation(-root.instance_collection.instance_offset) @ cloth.matrix_world
    cloth_surface = tree(geometry(cloth.evaluated_get(depsgraph)), cloth_matrix)
    counter = scene.objects[WORKTOP]
    part = counter.instance_collection.all_objects[NORTH_TOP]
    slab_matrix = counter.matrix_world @ Matrix.Translation(-counter.instance_collection.instance_offset) @ part.matrix_world
    stone = tree(geometry(part.evaluated_get(depsgraph)), slab_matrix)
    center = cloth_matrix @ Vector((0, 0, TOP_OFFSET))
    if cloth_surface.overlap(stone):
        raise ValueError("台沿布穿入石英台")
    distances = []
    for x in (-.088, 0, .088):
        for y in (.025, .075, .125):
            spot = center + Vector((x, y, 0))
            support = stone.ray_cast(spot + .006 * UP, -UP, .012)[0]
            underside = cloth_surface.ray_cast(spot - .006 * UP, UP, .012)[0]
            if support is None or underside is None or not -.00005 < underside.z - support.z < .00045:
                raise ValueError(f"台面承托间隙不符 {tuple(spot)}")
            distances.append(underside.z - support.z)
        drop = center + Vector((x, .008, -.018))
        back = cloth_surface.ray_cast(drop, FRONT, .026)[0]
        edge = stone.ray_cast(drop + .035 * FRONT, -FRONT, .035)[0]
        if back is None or edge is None or not 0 < edge.y - back.y < .008:
            raise ValueError("布料绕台沿的垂面接触关系失配")
    print(f"台面九点承托，最大间隙 {max(distances)*1000:.2f} mm。三处折转垂面无穿插。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument("--glb", type=Path)
    sources.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        linen_shape(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    scene = bpy.context.scene
    towel = scene.objects[TOWEL]
    if args.candidate:
        with bpy.data.libraries.load(str(args.candidate.resolve()), link=True) as (_, loaded):
            loaded.collections = [TOWEL]
        towel.instance_collection = loaded.collections[0]
    elif Path(bpy.path.abspath(towel.instance_collection.library.filepath)).resolve() != LIBRARY / TOWEL / f"{TOWEL}.blend":
        raise ValueError("台沿搭布未使用正式资产库")
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    linen_shape(towel.instance_collection.all_objects, depsgraph)
    room_contacts(scene, towel, depsgraph)
    if args.render:
        name = "kitchen-counter-linen-fitted"
        center = towel.matrix_world.translation
        scene_camera(scene, name, center + Vector((-.44, -.41, .39)), center + Vector((0, .045, -.028)), 57)
        sys.argv = ["blender", "--", name, "--output", str(args.render.resolve()), "--device", "CUDA",
                    "--focus-zone", "6.7", "8.2", "8.8", "9.92", "--width", "1500", "--samples", "44"]
        render()


if __name__ == "__main__":
    main()
