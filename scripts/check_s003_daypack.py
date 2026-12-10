"""核对双肩包的车缝部位与换鞋凳承托。"""

import argparse
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_daypack import ASSET, VIEW
from check_s001_door_sweep import geometry, tree
from check_s003_breakfast_plate import linked_asset_roots
from check_s003_entry_tote import check_support
from render_s003_review import main as render


BODY = "双肩包_有受力起伏的前后及侧片"
POUCH = "双肩包_前侧浅袋与上沿"
HANDLE = "双肩包_车缝织带提手"


def check_seams(objects, depsgraph):
    raw = {obj.name: (obj, geometry(obj.evaluated_get(depsgraph))) for obj in objects if obj.type == "MESH"}
    meshes = {name: tree(mesh, obj.matrix_world) for name, (obj, mesh) in raw.items()}
    for part, shell in (("双肩包_主舱双向拉链_包边底带", BODY),
                        ("双肩包_前袋横链_包边底带", POUCH), (POUCH, BODY), (HANDLE, BODY)):
        if not meshes[part].overlap(meshes[shell]):
            raise ValueError(f"{part} 脱离 {shell}")
    points, faces = raw[HANDLE][1]
    joins = meshes[BODY].overlap(meshes[HANDLE])
    if {points[faces[i][0]].x > 0 for _, i in joins} != {False, True}:
        raise ValueError("提手未在两端都缝入顶部侧片")
    for suffix in ("", ".001"):
        lower = meshes["双肩包_底角回穿织带" + suffix]
        upper = meshes["双肩包_独立软垫肩带" + suffix]
        adjuster = meshes["双肩包_肩带日字调节框" + suffix]
        bar = meshes["双肩包_肩带调节横杠" + suffix]
        for label, band, buckle in (("底角织带", lower, bar), ("肩垫", upper, adjuster)):
            if not band.overlap(meshes[BODY]):
                raise ValueError(f"{label}{suffix} 未接入背片")
            if not band.overlap(buckle):
                raise ValueError(f"{label}{suffix} 未落在调节框承托面")
    print("两条拉链底带有裁片承托，前袋与提手接入包身，左右肩带均接合包身和调节框。", flush=True)


def main():
    parser = argparse.ArgumentParser()
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--glb", type=Path)
    inputs.add_argument("--candidate", type=Path)
    inputs.add_argument("--baseline", action="store_true")
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.glb.resolve()))
        bpy.context.view_layer.update()
        check_seams(bpy.context.scene.objects, bpy.context.evaluated_depsgraph_get())
        return
    root, = linked_asset_roots(ASSET, args.candidate)
    if not args.baseline:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        check_seams(root.instance_collection.all_objects, depsgraph)
        check_support(root, depsgraph, BODY, "双肩包", (-.080, 0, .080), (-.030, 0, .030), 0)
    if args.render:
        sys.argv = ["blender", "--", VIEW, "--output", str(args.render.resolve()), "--prefix", "",
                    "--device", "CUDA", "--focus-zone", "6.7", "2.0", "9.1", "3.9", "--width", "1500", "--samples", "48"]
        render()


if __name__ == "__main__":
    main()
