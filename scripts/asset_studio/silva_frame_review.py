"""Supplemental whole-silhouette review of published Silva-B12 candidate r02.

Uses the fixed original stem camera orientation, with the same padded frame
derived from both actual deliverable meshes. Existing image names never change.
"""
from pathlib import Path
import os
import re
import sys
import tempfile

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import load, studio

ASSET = "Silva-B12"
P0 = Vector((.148,-.601,.371))
T0 = Vector((.022,-.010,.194))
Q = (T0-P0).to_track_quat("-Z", "Y")
RIGHT = Q @ Vector((1.,0.,0.))
UP = Q @ Vector((0.,1.,0.))
MARGIN = .085

def world_vertices(scene):
    dg = bpy.context.evaluated_depsgraph_get()
    for obj in scene.objects:
        if obj.type!="MESH" or obj.hide_render:
            continue
        evaluated = obj.evaluated_get(dg)
        mat = evaluated.matrix_world
        for v in evaluated.data.vertices:
            yield mat @ v.co

def main(revision, mode, size="1920", samples="88"):
    if not re.fullmatch(r"r[0-9]{2,3}",revision) or mode not in {"blend","glb"}:
        raise ValueError("expected rNN and blend|glb")
    w, spp = int(size), int(samples)
    if not (320 <= w <= 4096 and 1 <= spp <= 256):
        raise ValueError("unsupported size or sample count")
    h = w*3//4
    project = Path.cwd()
    out = project/"assets"/"Studio"/ASSET/revision
    dest = out/f"{mode}-stem-safe-{w}.png"
    if dest.exists():
        raise FileExistsError(dest)
    if not (project/"DOT_TASK.md").is_file() or not all((out/f"{ASSET}.{t}").is_file() for t in ("blend","glb")):
        raise ValueError("run from the actual house-building project, with both existing deliverables")

    # Load the other format first; no mutation or write to either file.
    projections = []
    other = "glb" if mode=="blend" else "blend"
    for fmt in (other,mode):
        sc = load(out,ASSET,fmt)
        bpy.context.view_layer.update()
        model_points = list(world_vertices(sc))
        if not model_points:
            raise ValueError(f"no renderable {fmt} mesh points")
        projections.extend((RIGHT.dot(v),UP.dot(v)) for v in model_points)
    xlo,xhi = min(x for x,y in projections),max(x for x,y in projections)
    ylo,yhi = min(y for x,y in projections),max(y for x,y in projections)
    fill = 1.0-2.0*MARGIN
    scale = max((xhi-xlo)/fill,(yhi-ylo)*(w/h)/fill)
    centre_shift = RIGHT*((xhi+xlo)*.5-RIGHT.dot(T0)) + UP*((yhi+ylo)*.5-UP.dot(T0))

    cam = studio(sc)
    cam.location = P0+centre_shift
    cam.rotation_euler = Q.to_euler()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = scale
    cam.data.clip_start = .001
    sc.render.resolution_x,sc.render.resolution_y = w,h
    sc.render.pixel_aspect_x = sc.render.pixel_aspect_y = 1.0
    sc.render.use_border = False
    sc.cycles.samples = spp
    bpy.context.view_layer.update()
    ndc = [world_to_camera_view(sc,cam,p) for p in model_points]
    bounds = min(v.x for v in ndc),max(v.x for v in ndc),min(v.y for v in ndc),max(v.y for v in ndc)
    if min(v.z for v in ndc) <= cam.data.clip_start or min(bounds[0],bounds[2])<MARGIN-.002 or max(bounds[1],bounds[3])>1.0-MARGIN+.002:
        raise ValueError(f"camera still clips or under-pads the rendered model: {bounds}")
    print(f"SILVA whole frame {mode} {bounds}, ortho={scale:.6f}, paired margin={MARGIN}",flush=True)

    # Keep a half-written temporary render off the named review file. An
    # NTFS same-volume hard link makes the final publication atomic/no-clobber.
    fd,temp_name=tempfile.mkstemp(prefix=f".silva-{mode}-stem-safe-",suffix=".png",dir=out)
    os.close(fd)
    temp_path=Path(temp_name)
    try:
        sc.render.filepath=str(temp_path)
        bpy.ops.render.render(write_still=True)
        with temp_path.open("rb") as fp:
            if fp.read(8)!=b"\x89PNG\r\n\x1a\n":
                raise ValueError("invalid PNG signature")
            fp.seek(-12,2)
            if fp.read()!=b"\x00\x00\x00\x00IEND\xaeB\x60\x82":
                raise ValueError("incomplete PNG")
        os.link(temp_path,dest)
    finally:
        temp_path.unlink(missing_ok=True)
    print(f"SILVA safe PNG {dest}",flush=True)

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
