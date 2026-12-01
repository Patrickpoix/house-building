"""核对衣物篓回导后的提带接合、家政地砖承托和周边净空。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_canvas_hamper import BODY, HAMPER, HANDLE, UP
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_washer import TILES
from render_s003_review import main as render


def handle_attachments(objects, depsgraph):
    body, = [obj for obj in objects if obj.type == "MESH" and obj.name.startswith(BODY)]
    shell = tree(geometry(body.evaluated_get(depsgraph)), body.matrix_world)
    handles = [obj for obj in objects if obj.type == "MESH" and obj.name.startswith(HANDLE)]
    if len(handles) != 2:
        raise ValueError("帆布篓应有两条可独立编辑的织带")
    for grip in handles:
        vertices, faces = geometry(grip.evaluated_get(depsgraph))
        joins = shell.overlap(tree((vertices, faces), grip.matrix_world))
        sides = {vertices[faces[index][0]].x > 0 for _, index in joins}
        if len(sides) != 2:
            raise ValueError(f"{grip.name} 有未落在篓壁上的织带端头")
    lip = shell.ray_cast(Vector((0, 0, .46)), -UP, .48)[0]
    if lip is None or not .012 < lip.z < .022:
        raise ValueError("空篓的中央应露出棉衬底面")
    print("两条织带的四端均与篓壁接合，篓口贯通至棉衬底。", flush=True)


def room_fit(root, depsgraph):
    shell = None
    floors = []
    pieces = []
    neighbors = []
    for inst in depsgraph.object_instances:
        if inst.object.type != "MESH":
            continue
        name = inst.object.original.name
        parent = inst.parent.original if inst.parent else None
        if parent == root:
            part = tree(geometry(inst.object), inst.matrix_world.copy())
            pieces.append((name, part))
            if name.startswith(BODY):
                shell = part
        elif name.startswith(TILES):
            floors.append(tree(geometry(inst.object), inst.matrix_world.copy()))
        elif parent and parent.name in {"A116", "A117", "A118", "A246"}:
            neighbors.append((name, tree(geometry(inst.object), inst.matrix_world.copy())))
    if shell is None or not floors or not neighbors:
        raise ValueError("家政间缺少帆布篓、地砖或相邻家具")
    if intersections := [(piece, name) for piece, mesh in pieces for name, part in neighbors if mesh.overlap(part)]:
        raise ValueError(f"衣物篓与附近柜体或家电相交：{intersections}")
    gaps = []
    for x in (-.080, 0, .080):
        for y in (-.076, 0, .076):
            foot = root.matrix_world @ Vector((x, y, 0))
            bag = shell.ray_cast(foot - .008 * UP, UP, .018)[0]
            tile = [floor.ray_cast(foot + .008 * UP, -UP, .018)[0] for floor in floors]
            tile = [hit for hit in tile if hit is not None]
            if bag is None or not tile:
                raise ValueError(f"衣物篓在 ({x:.3f}, {y:.3f}) m 处未命中篓底或地砖")
            gaps.append(abs(bag.z - max(hit.z for hit in tile)))
    if max(gaps) > .0002:
        raise ValueError(f"衣物篓未贴地，最大离地 {1000 * max(gaps):.3f} mm")
    print(f"篓底九点贴家政地砖，最大误差 {1000 * max(gaps):.3f} mm。篓体和提带与邻柜和家电无相交。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--glb", type=Path)
    modes.add_argument("--candidate", type=Path)
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        bpy.context.view_layer.update()
        handle_attachments(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    root, = linked_asset_roots(HAMPER, args.candidate)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    handle_attachments(root.instance_collection.all_objects, depsgraph)
    room_fit(root, depsgraph)
    if args.render:
        sys.argv = ["blender", "--", "utility-laundry-hamper", "--output", str(args.render.resolve()),
                    "--prefix", "", "--device", "CUDA", "--focus-zone", "3.85", "2.4", "6.55", "4.4",
                    "--width", "1500", "--samples", "48"]
        render()


if __name__ == "__main__":
    main()
