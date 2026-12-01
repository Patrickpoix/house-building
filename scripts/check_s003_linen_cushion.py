"""复开靠垫与沙发，核对承托并复用原起居机位。"""

import argparse
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_linen_cushion import CUSHION, sofa_contact
from check_s003_breakfast_plate import linked_asset_roots
from render_s003_review import main as render


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--settle", action="store_true", help="以实际坐垫与靠背调整住宅实例")
    parser.add_argument("--write", action="store_true", help="把通过复核的落位写回正式工程")
    parser.add_argument("--render", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.write and (args.candidate or not args.settle):
        parser.error("写回仅用于正式资产，且需要重新落位")
    root, = linked_asset_roots(CUSHION, args.candidate)
    sofa_contact(root, settle=args.settle)
    if args.write:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath, relative_remap=True, compress=True)
    if args.render:
        sys.argv = ["blender", "--", "living-book-and-cushion", "--output", str(args.render.resolve()), "--prefix", "",
                    "--device", "CUDA", "--focus-zone", "0", "4", "4.9", "10", "--width", "1550", "--samples", "48"]
        render()


if __name__ == "__main__":
    main()
