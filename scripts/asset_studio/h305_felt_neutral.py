"""H305 neutral-exposure supplemental review. Actual felt stays untouched.

First run a small true crop, then choose exposure using its PNG and stdout.
The neutral tag and exposure are part of each no-clobber output filename.
"""
import argparse
import os
from pathlib import Path
import re
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h305_wool_dryer_ball import ID,load
from h305_felt_review import matte,dark_linen,make_light
from lookdev import studio

def measure_png(path):
    im=bpy.data.images.load(str(path),check_existing=False)
    px=np.empty(len(im.pixels),dtype=np.float32)
    im.pixels.foreach_get(px)
    w,h=im.size
    c=px.reshape(h,w,4)[int(h*.24):int(h*.76),int(w*.24):int(w*.76),:3]
    val=c@np.array([.2126,.7152,.0722],dtype=np.float32)
    stats=np.percentile(val,[10,50,80,95,99]).round(4).tolist()
    clipped=float(np.mean(np.max(c,axis=2)>=.995))*100
    bpy.data.images.remove(im)
    print(f"H305 neutral crop percentiles p10/p50/p80/p95/p99={stats}; RGB channel near clip={clipped:.3f}%",flush=True)

def review(out,fmt,view,w,spp,exp):
    tag=f"{round(abs(exp)*100):03d}"
    dest=out/f"{fmt}-felt-neutral-{view}-{w}-m{tag}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,core,fur=load(out,fmt)
    cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in (core,fur))
    floor.data.materials.clear()
    floor.data.materials.append(matte("Temporary warm charcoal",(.095,.077,.065),.93)[0])
    for o in list(sc.objects):
        if o.type=="LIGHT":bpy.data.objects.remove(o,do_unlink=True)
    sc.view_settings.view_transform="AgX"
    sc.view_settings.look="None"
    sc.view_settings.exposure=exp
    sc.view_settings.gamma=1.
    bg=sc.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value=(.24,.22,.193,1.)
    bg.inputs["Strength"].default_value=.16

    center=Vector((0,0,.0365))
    if view=="linen":
        support=dark_linen(sc)
        for src in (core,fur):
            cp=src.copy();sc.collection.objects.link(cp);cp.rotation_euler.z=1.92
            src.location+=Vector((-.039,-.026,support))
            cp.location+=Vector((.041,.025,support))
        center=Vector((0,.004,.043))
    # Keep the light incidence shallow and avoid a direct white frontal
    # reflection. Relative to the old setup: about 45% local flux, no
    # full-power fill, and around 2.5 stops lower camera exposure.
    make_light(sc,"Neutral grazing strip",(.102,-.027,.076),tuple(center),
               2.5,(.018,.094),(1.,.964,.896))
    make_light(sc,"Soft back rim only",(-.053,.114,.087),tuple(center),
               2.4,(.019,.080),(.86,.907,1.))
    make_light(sc,"Very weak indirect card",(-.118,-.056,.143),tuple(center),
               .20,(.137,.129),(1.,.973,.932))
    direction=Vector((.18,-.98,.35 if view=="macro" else .55)).normalized()
    q=(-direction).to_track_quat("-Z","Y")
    focus=center.copy()
    if view=="macro":
        # Center on compressed surface with a contrasting silhouette along
        # upper right. No depth-of-field softening in the inspection crop.
        focus+=q@Vector((.013,.020,0))
    cam.location=focus+direction*.187
    cam.rotation_euler=q.to_euler()
    cam.data.type="ORTHO"
    cam.data.ortho_scale={"loft":.101,"macro":.045,"linen":.193}[view]
    cam.data.dof.use_dof=False
    sc.render.resolution_x=w;sc.render.resolution_y=int(w*.80);sc.render.resolution_percentage=100
    sc.render.use_border=False
    sc.cycles.samples=spp
    sc.cycles.use_adaptive_sampling=True
    sc.cycles.adaptive_threshold=.003
    sc.render.image_settings.file_format="PNG"
    fd,path=tempfile.mkstemp(prefix=f".h305-neutral-{view}-",suffix=".png",dir=out)
    os.close(fd)
    tmp=Path(path)
    try:
        sc.render.filepath=str(tmp)
        bpy.ops.render.render(write_still=True)
        with tmp.open("rb") as fp:
            if fp.read(8)!=b"\x89PNG\r\n\x1a\n":raise ValueError("bad PNG")
            fp.seek(-12,2)
            if fp.read()!=b"\x00\x00\x00\x00IEND\xaeB\x60\x82":raise ValueError("incomplete PNG")
        # File staging is on the same verified local NTFS volume.
        os.link(tmp,dest)
        measure_png(tmp)
    finally:
        tmp.unlink(missing_ok=True)
    print(f"H305 neutral proof {dest}",flush=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("revision");ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("loft","macro","linen"),default="macro")
    ap.add_argument("--size",type=int,default=960);ap.add_argument("--samples",type=int,default=46)
    ap.add_argument("--exposure",type=float,default=-2.80)
    a=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256 or not -4.2<=a.exposure<=-1.55:
        raise ValueError("invalid revision, resolution, samples or exposure")
    project=a.project.resolve()
    out=project/"assets"/"Studio"/ID/a.revision
    if not (project/"DOT_TASK.md").is_file() or not (out/(ID+"."+a.format)).is_file():
        raise ValueError("pass the actual local project and an existing audited H305 revision")
    review(out,a.format,a.view,a.size,a.samples,a.exposure)

if __name__=="__main__":
    main()
