"""Cirrus T04, a lightweight quilted vest with a full-zip high neck."""
from pathlib import Path
import bpy
import sys

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from baffles import ripstop,garment,pocket
from fastener import zipper
from worsted import plain

ASSET="Cirrus-T04"
ROOT=PROJECT/"assets"/"Studio"/ASSET


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    piping=plain("Grosgrain",(.011,.026,.031),.524)
    lining=plain("Saffron lining",(.503,.145,.029),.526)
    dye=ripstop(out)
    garment(dye,lining,piping)
    for side in (-1,1):
        pocket(side,dye,piping,piping)
    zipper(piping)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_texcoords=True,export_normals=True,export_tangents=True,
                              export_materials="EXPORT",export_image_format="AUTO")
    print("BUILT",ASSET,flush=True)


if __name__=="__main__":
    tag=sys.argv[sys.argv.index("--")+1]
    assert tag.startswith("r") and tag[1:].isdigit()
    assert (PROJECT/"scripts"/"texture_a019_study.py").is_file()
    ROOT.mkdir(exist_ok=True,parents=True)
    marker=ROOT/".gitignore"
    if not marker.exists():
        with marker.open("x",encoding="ascii") as guard:
            guard.write("*\n")
    if marker.read_text(encoding="ascii").strip()!="*":
        raise ValueError("Expected local-only asset namespace")
    output=ROOT/tag
    output.mkdir(parents=True,exist_ok=False)
    build(output)
