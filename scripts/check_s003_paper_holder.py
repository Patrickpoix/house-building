"""复验换卷杆承托、纸卷取放及卫浴北墙原位。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_cooktop import scene_camera
from build_s003_kitchen_utensil_rail import collection_space
from build_s003_paper_holder import ARM, AXIS_Y, CORE, END, PAPER, ROLL, ROLL_WIDTH, WALL_X
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_entry_hooks import inspect_wall
from render_s003_review import main as render


ROD_UP = Vector((0, 0, 1))
NEARBY = {"A115", "A158"}


def inspect_paper(objects, depsgraph, surroundings=(), space=None):
    parts = {obj.name: (geometry(obj.evaluated_get(depsgraph)), obj.matrix_world.copy())
             for obj in objects if obj.type == "MESH"}

    def surface(name, displacement=(0, 0, 0)):
        mesh, pose = parts[name]
        return tree(mesh, Matrix.Translation(displacement) @ pose)

    core, arm = surface(CORE), surface(ARM)
    sleeves = {name: surface(name) for name in parts if name not in (ROLL, CORE)}
    if any(core.overlap(metal) for metal in sleeves.values()):
        raise ValueError("纸芯在静止位置与五金相交")
    gaps = []
    for x in (-.03, 0, .03):
        point = Vector((x, AXIS_Y, 0))
        paper = core.ray_cast(point, ROD_UP, .019)[0]
        rod = arm.ray_cast(point, ROD_UP, .019)[0]
        if paper is None or rod is None or not 0 < paper.z - rod.z < .00012:
            raise ValueError(f"纸芯在 X={x} 未落在横杆上")
        gaps.append((paper.z - rod.z) * 1000)
    for lift, slide in ((.004, 0), (.004, .061), (.004, .130)):
        offset = (slide, 0, lift)
        lifted_core = surface(CORE, offset)
        if any(lifted_core.overlap(metal) for metal in (arm, sleeves[END])):
            raise ValueError(f"取卷时纸芯碰撞五金，向外 {slide * 1000:.0f} mm")
        if surroundings:
            mesh, pose = parts[ROLL]
            paper = tree(mesh, space @ Matrix.Translation(offset) @ pose)
            for name, neighbor in surroundings:
                if paper.overlap(neighbor):
                    raise ValueError(f"取卷时纸面碰到 {name}，向外 {slide * 1000:.0f} mm")
    print(f"{ROLL_WIDTH * 1000:.0f} mm 纸卷三点承托，距杆 {min(gaps):.3f}–{max(gaps):.3f} mm，取卷 130 mm 通过。",
          flush=True)


def main():
    parser = argparse.ArgumentParser()
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--glb", type=Path)
    inputs.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        bpy.context.view_layer.update()
        inspect_paper(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    root, = linked_asset_roots(PAPER, args.candidate)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    space = collection_space(root)
    surroundings = [(item.parent.original.name, tree(geometry(item.object), item.matrix_world.copy()))
                    for item in depsgraph.object_instances if item.parent and item.object.type == "MESH"
                    and item.parent.original.name in NEARBY]
    inspect_paper(root.instance_collection.all_objects, depsgraph, surroundings, space)
    inspect_wall(root, depsgraph, (WALL_X - .012, WALL_X + .012), (-.011, .011), wall_name="wall_bath_north")
    if args.render:
        name = "bathroom-embossed-paper-roll"
        scene_camera(bpy.context.scene, name, space @ Vector((.43, -.80, .29)),
                     space @ Vector((-.035, -.065, -.047)), 45)
        sys.argv = ["blender", "--", name, "--output", str(args.render.resolve()), "--prefix", "",
                    "--device", "CUDA", "--focus-zone", "4.15", ".25", "6.84", "3.0",
                    "--width", "1600", "--samples", "64"]
        render()


if __name__ == "__main__":
    main()
