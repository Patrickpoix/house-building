"""Review-only H367 dry cloth color, pile and seams under a dark raking stage.

The two checked r01 mesh files and existing 1280 images are never changed.
Only new contrast PNGs are added at the requested resolution. Stage and
view rotation are unapplied and never saved, and no asset material changes.
"""
import argparse,os,re,sys,tempfile
from pathlib import Path
import bpy
from mathutils import Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h367_reusable_makeup_remover_round import load,MID,ID
from lookdev import studio,orient

VIEWS={
 "hero":dict(P=(-.057,-.093,.129),A=(0.,0.,.002),S=.102,R=.88,E=-3.17,
     KEY=(-.076,-.071,.040,1.36,.067,.036),RIM=(.047,.073,.041,.52,.071,.019),FILL=(.079,-.078,.081,.165,.115,.070)),
 "seam":dict(P=(.046,-.090,.027),A=(.014,-.032,.00265),S=.039,R=.82,E=-3.24,
     KEY=(-.048,-.069,.033,.52,.035,.014),RIM=(.028,.046,.029,.25,.038,.012),FILL=(.054,-.046,.053,.061,.067,.031)),
 "back":dict(P=(-.074,-.095,.117),A=(0.,0.,.002),S=.107,R=.85,E=-3.08,
     KEY=(-.069,-.067,.046,1.47,.064,.034),RIM=(.041,.072,.047,.59,.071,.020),FILL=(.077,-.082,.086,.19,.109,.064)),
}

def params_parser(args):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("revision");p.add_argument("--project",type=Path,required=True)
    p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=tuple(VIEWS),default="hero")
    p.add_argument("--size",type=int,default=1600);p.add_argument("--samples",type=int,default=80)
    z=p.parse_args(args)
    if not re.fullmatch(r"r[0-9]{2,3}",z.revision) or not 640<=z.size<=4096 or not 16<=z.samples<=256:
        p.error("invalid revision or review image quality")
    root=z.project.resolve()
    if not (root/"DOT_TASK.md").is_file():p.error("use the actual local project")
    z.folder=root/"assets"/"Studio"/ID/z.revision
    return z

def review(a):
    pin=a.folder/f"{ID}.{a.format}"
    out=a.folder/f"{a.format}-contrast-{a.view}-{a.size}.png"
    if out.exists():raise FileExistsError(out)
    if not pin.is_file():raise FileNotFoundError(pin)
    sc,ob=load(a.folder,a.format)
    if len(ob)!=6:raise ValueError("contrast-only review expects the original six audited mesh groups")
    cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in ob.values())
    if a.view=="back":
        m=Matrix.Translation((0.,0.,2.*MID))@Matrix.Rotation(3.141592653589793,4,"X")
        for o in ob.values():o.matrix_world=m@o.matrix_world
        bpy.context.view_layer.update()
    z=min(float((o.matrix_world@v.co)[2]) for o in ob.values() for v in o.data.vertices)
    floor.location.z=z-.00016
    q=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    q.inputs["Base Color"].default_value=(.060,.050,.043,1.)
    q.inputs["Roughness"].default_value=.925
    q.inputs["Specular IOR Level"].default_value=.125
    D=VIEWS[a.view];A=D["A"]
    groups={}
    for l in sc.objects:
        if l.type=="LIGHT":
            tag="KEY" if l.location.x<0 else ("RIM" if l.location.y>0 else "FILL")
            if tag in groups:raise ValueError(f"unexpected duplicate temporary light {tag}")
            groups[tag]=l
    if set(groups)!={"KEY","RIM","FILL"}:raise ValueError("wrong three-light studio")
    for tag,l in groups.items():
        x,y,z,W,w,h=D[tag];l.location=tuple(v+c for v,c in zip(A,(x,y,z)))
        l.data.energy=W;l.data.size=w;l.data.size_y=h
        l.data.color={"KEY":(1.,.918,.844),"RIM":(.865,.928,1.),"FILL":(1.,.972,.926)}[tag]
        orient(l,A)
    b=sc.world.node_tree.nodes["Background"]
    b.inputs["Color"].default_value=(.222,.198,.179,1.);b.inputs["Strength"].default_value=.112
    sc.view_settings.view_transform="AgX"
    sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=D["E"]
    cam.location=D["P"];orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=D["S"]
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*D["R"])
    sc.cycles.samples=a.samples;sc.cycles.adaptive_threshold=.006
    fd,tmp=tempfile.mkstemp(prefix=".h367-contrast-",suffix=".png",dir=a.folder)
    os.close(fd)
    f=Path(tmp)
    try:
        sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)
        if f.stat().st_size<4096:raise RuntimeError("supplementary render not written")
        os.link(f,out)  # atomic no-clobber; the temporary and final are on the same local volume
    finally:f.unlink(missing_ok=True)
    print(f"H367 contrast-only supplemental {out}",flush=True)

if __name__=="__main__":review(params_parser(sys.argv[sys.argv.index("--")+1:]))
