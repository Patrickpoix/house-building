"""H326 dark-stage review-only hero and filament photographs of the audited r01.
Existing modeled finishes and geometry are used without adjustments or resaving.
"""
import argparse
import os
from pathlib import Path
import re
import sys
import tempfile

import bpy
from mathutils import Matrix

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h326_radial_interdental_brush import ID,load
from lookdev import orient,studio

FRAMING={
    "hero":((.098,-.038,.109),(.006,-.001,.0058),.093),
    "filaments":((.061,-.0295,.043),(.000,-.02745,.00634),.0253),
}

def review(out,fmt,view,px,spp):
    dest=out/f"{fmt}-review-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=load(out,fmt)
    cam=studio(sc)
    plane=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values()
               and o.data.materials and o.data.materials[0].name.startswith("Temporary - matte gray"))
    q=plane.data.materials[0].node_tree.nodes["Principled BSDF"]
    q.inputs["Base Color"].default_value=(.029,.025,.023,1.)
    q.inputs["Roughness"].default_value=.91
    q.inputs["Specular IOR Level"].default_value=.18
    plane.location.z=.00062 if view=="hero" else -.0035
    cap=next(o for n,o in obs.items() if "perforated dual" in n)
    bottom=min((cap.matrix_world @ p.co).z for p in cap.data.vertices)
    cap.matrix_world=Matrix.Translation((.022,.029,-bottom+.00073))@cap.matrix_world
    if view=="filaments":
        cap.hide_render=True
    sc.view_settings.view_transform="AgX"
    sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-2.17 if view=="hero" else -2.28
    bg=sc.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value=(.224,.244,.256,1.)
    bg.inputs["Strength"].default_value=.085
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.083,-.038,.091) if view=="hero" else (-.051,-.042,.052)
            o.data.energy=3.15 if view=="hero" else 1.18
            o.data.size=.063;o.data.size_y=.031;o.data.color=(1.,.935,.852)
        elif o.location.y>0:
            o.location=(-.036,.055,.046) if view=="hero" else (-.049,-.011,.017)
            o.data.energy=1.55 if view=="hero" else .69
            o.data.size=.062;o.data.size_y=.012;o.data.color=(.857,.929,1.)
        else:
            o.location=(.103,-.019,.053) if view=="hero" else (.075,-.034,.045)
            o.data.energy=.32 if view=="hero" else .21
            o.data.size=.111;o.data.size_y=.053;o.data.color=(.977,.958,.924)
        orient(o,(0.,-.02745,.00634) if view=="filaments" else (.005,-.003,.006))
    pos,aim,scale=FRAMING[view]
    cam.location=pos;orient(cam,aim);cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.dof.use_dof=False
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*(.84 if view=="hero" else .63))
    sc.cycles.samples=spp
    sc.cycles.adaptive_threshold=.0035
    if view=="filaments":
        # Avoid treating fine isolated bristle pixels as light noise.
        sc.cycles.use_denoising=False
        if hasattr(sc.cycles,"filter_width"):
            sc.cycles.filter_width=1.05
    sc.cycles.max_bounces=10;sc.cycles.transmission_bounces=6
    fd,path=tempfile.mkstemp(prefix=".H326-review-",suffix=".png",dir=out);os.close(fd)
    tmp=Path(path)
    try:
        sc.render.filepath=str(tmp);bpy.ops.render.render(write_still=True)
        with tmp.open("rb") as f:
            if f.read(8)!=b"\x89PNG\r\n\x1a\n":raise ValueError("invalid supplemental PNG")
            f.seek(-12,2)
            if f.read()!=b"\x00\x00\x00\x00IEND\xaeB\x60\x82":raise ValueError("incomplete supplemental PNG")
        os.link(tmp,dest)
    finally:
        tmp.unlink(missing_ok=True)
    print(f"H326 supplemental review {dest}",flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("revision")
    p.add_argument("--project",required=True,type=Path);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","filaments"),required=True)
    p.add_argument("--size",type=int,default=1536);p.add_argument("--samples",type=int,default=96)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("bad revision, resolution or samples")
    root=a.project.resolve();out=root/"assets"/"Studio"/ID/a.revision
    if not (root/"DOT_TASK.md").is_file() or not (out/(ID+"."+a.format)).is_file():
        p.error("pass actual project and already built local H326 revision")
    review(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
