"""制作独立的洗漱、卫浴与家政日用资产，并用 S003 复核尺度。"""

import argparse
from math import pi, radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from build_s001_whitebox import WALLS
from build_s003_bathroom_vanity import TOP
from build_s003_bedroom import STAGES
from build_s003_canvas_hamper import HAMPER, hamper
from build_s003_cooking_station import satin_steel
from build_s003_cooktop import scene_camera
from build_s003_hand_towel import TOWEL, hand_towel
from build_s003_living import LIBRARY, RENDERS, own_collection, place_new, write_asset_package
from build_s003_paper_holder import PAPER, paper_holder
from build_s003_soap_dish import SOAP, soap_bar
from build_s003_toothbrush import BRUSH, toothbrush
from build_s003_utility import FLOOR_TOP
VIEWS = {
    "bathroom-wash-items": ((5.19, 1.59, 1.26), (4.31, 1.95, 0.89), 39),
    "bathroom-drying-items": ((5.48, 1.43, 1.48), (6.58, 2.39, 1.08), 29),
    "utility-laundry-hamper": ((6.13, 3.53, 1.04), (6.07, 2.82, 0.25), 38),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=STAGES / "entry-details/house.blend")
    parser.add_argument("--output", type=Path, default=STAGES / "bathroom-basics/house.blend")
    parser.add_argument("--renders", type=Path, default=RENDERS)
    parser.add_argument("--views", nargs="+", choices=VIEWS, default=list(VIEWS))
    parser.add_argument("--build-only", action="store_true")
    candidates = parser.add_mutually_exclusive_group()
    candidates.add_argument("--brush-candidate", type=Path, help="在正式库以外输出软毛牙刷候选")
    candidates.add_argument("--soap-candidate", type=Path, help="在正式库以外输出香皂与皂座候选")
    candidates.add_argument("--towel-candidate", type=Path, help="在正式库以外输出棉巾与横杆候选")
    candidates.add_argument("--paper-candidate", type=Path, help="在正式库以外输出开放卷纸架候选")
    candidates.add_argument("--hamper-candidate", type=Path, help="在正式库以外输出帆布衣物篓候选")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    choices = ((BRUSH, toothbrush, args.brush_candidate), (SOAP, soap_bar, args.soap_candidate),
               (TOWEL, hand_towel, args.towel_candidate), (PAPER, paper_holder, args.paper_candidate),
               (HAMPER, hamper, args.hamper_candidate))
    for asset, make, folder in choices:
        if folder is None:
            continue
        directory = folder.resolve()
        if directory.name != asset or directory.is_relative_to(LIBRARY):
            parser.error(f"请在正式资产库之外指定 {asset} 候选目录")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        parts = make(satin_steel(TOWEL, keep_existing=True)) if asset in (TOWEL, PAPER) else make()
        write_asset_package(own_collection(asset, parts, (0, 0, 0)), directory)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error("输出工程需与输入工程分开")
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    vanity = scene.objects["A113"]
    place_new(BRUSH, toothbrush(), vanity.matrix_world @ Vector((0.363, 0.005, TOP)), radians(13))
    place_new(SOAP, soap_bar(), vanity.matrix_world @ Vector((-0.351, 0.103, TOP)), pi / 2)
    _, _, wall, _, _, thickness, _ = next(row for row in WALLS if row[0] == "bath_north")
    north = wall - thickness / 2
    metal = satin_steel(TOWEL, keep_existing=True)
    place_new(TOWEL, hand_towel(metal), (6.52, north, 1.49))
    # 卷纸架与浴巾挂杆共用表面规格，GLB 分别打包。
    place_new(PAPER, paper_holder(metal), (6.32, north, 0.84))
    place_new(HAMPER, hamper(), (6.074, 2.81, FLOOR_TOP), radians(-6))
    for name, view in VIEWS.items():
        scene_camera(scene, name, *view)
    scene.camera = scene.objects["bathroom-wash-items"]
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    if args.build_only:
        return
    args.renders.mkdir(parents=True, exist_ok=True)
    for name in args.views:
        scene.camera = scene.objects[name]
        scene.render.filepath = str(args.renders.resolve() / f"{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
