"""H305 supplemental wool review: actual exported felt, only a new stage.

Use scene names loft, macro and linen. The presentation rig, a temporary
linen swatch and optional duplicate instance never enter either asset file.
"""
import argparse
from math import cos, pi, sin
import os
from pathlib import Path
import re
import sys
import tempfile

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h305_wool_dryer_ball import ID,load
from lookdev import orient,studio

def matte(name, color, roughness):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1.)
    m.use_nodes=True
    p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=m.diffuse_color
    p.inputs["Roughness"].default_value=roughness
    p.inputs["Specular IOR Level"].default_value=.27
    return m,p

def dark_linen(sc):
    # A physical folded presentation swatch with three connected layers.
    # The prop is a temporary object, and its broad flat top supports both
    # display instances. It is not one of the project deliverables.
    rows=[]
    def run(a,b,z,steps):
        rows.extend((a+(b-a)*i/steps,z) for i in range(steps))
    r=.00213
    run(-.075,.071,.00136,45)
    for k in range(14):
        a=-pi/2+pi*k/14.
        rows.append((.071+r*cos(a),.00136+r+r*sin(a)))
    run(.071,-.071,.00136+2*r,45)
    for k in range(14):
        a=-pi/2+pi*k/14.
        rows.append((-.071-r*cos(a),.00136+3*r+r*sin(a)))
    run(-.071,.075,.00136+4*r,45)
    rows.append((.075,.00136+4*r))
    v=[];nv=51
    for rr,(y,z) in enumerate(rows):
        for j in range(nv):
            t=2*j/(nv-1)-1.
            x=t*(.102+.00072*sin(160*y+rr/90))
            ruffle=max(0.,(abs(t)-.84)/.16)*.00035*sin(rr*.145+1.2*t)
            v.append((x,y,z+ruffle))
    f=[(i*nv+j,i*nv+j+1,(i+1)*nv+j+1,(i+1)*nv+j)
       for i in range(len(rows)-1) for j in range(nv-1)]
    me=bpy.data.meshes.new("Temporary folded swatch surface")
    me.from_pydata(v,[],f);me.update()
    ob=bpy.data.objects.new("Temporary graphite linen fold",me)
    sc.collection.objects.link(ob)
    for p in me.polygons:p.use_smooth=True
    solid=ob.modifiers.new("Real swatch thickness","SOLIDIFY")
    solid.thickness=.00185;solid.offset=0.0
    m,p=matte("Temporary charcoal warm linen",(.066,.058,.052),.87)
    p.inputs["Sheen Weight"].default_value=.20
    nt=m.node_tree
    tc=nt.nodes.new("ShaderNodeTexCoord")
    noise=nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value=430
    noise.inputs["Detail"].default_value=2.0
    nt.links.new(tc.outputs["Generated"],noise.inputs["Vector"])
    bump=nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value=.29
    bump.inputs["Distance"].default_value=.00013
    nt.links.new(noise.outputs["Fac"],bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"],p.inputs["Normal"])
    me.materials.append(m)
    return .00136+4*r+.00185/2

def make_light(sc,name,loc,aim,power,dims,tint):
    la=bpy.data.lights.new(name,"AREA")
    la.energy=power;la.shape="RECTANGLE";la.size=dims[0];la.size_y=dims[1];la.color=tint
    ob=bpy.data.objects.new(name,la);sc.collection.objects.link(ob)
    ob.location=loc;orient(ob,aim)

def build_review(out,fmt,view,size,spp):
    dest=out/f"{fmt}-felt-{view}-{size}.png"
    if dest.exists():
        raise FileExistsError(dest)
    sc,core,hair=load(out,fmt)
    cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in (core,hair))
    floor.data.materials.clear()
    floor.data.materials.append(matte("Temporary warm smoked-taupe stage",(.105,.079,.059),.89)[0])
    for o in list(sc.objects):
        if o.type=="LIGHT": bpy.data.objects.remove(o,do_unlink=True)
    bg=sc.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value=(.22,.191,.170,1)
    bg.inputs["Strength"].default_value=.23
    sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-.30
    center=Vector((0,0,.0365))
    if view=="linen":
        top=dark_linen(sc)
        for src in (core,hair):
            cp=src.copy();sc.collection.objects.link(cp);cp.rotation_euler.z=2.23
            src.location+=Vector((-.039,-.026,top))
            cp.location+=Vector((.041,.025,top))
        center=Vector((0,.004,.041))
    aim=tuple(center)
    # Close warm raking key shows the relief of short fibers; the cooler
    # rear strip separates the actual wool fuzz from the espresso background.
    make_light(sc,"Raking warm key",(.091,-.111,.108),aim,3.8,(.024,.046),(1.,.905,.817))
    make_light(sc,"Rear contour strip",(-.061,.102,.105),aim,5.3,(.018,.084),(.83,.89,1.))
    make_light(sc,"Large subdued front",(-.124,-.084,.128),aim,1.28,(.124,.104),(1.,.956,.911))
    make_light(sc,"Low sidelight",(.101,.018,.060),aim,1.1,(.015,.099),(.96,.926,.892))
    direction=Vector((.53,-.90,.36 if view=="macro" else .51)).normalized()
    q=(-direction).to_track_quat("-Z","Y")
    focus=center.copy()
    if view=="macro":
        # Crop the living surface to an upper-right arc. The silhouette
        # remains visible alongside the in-focus packed-wool field.
        focus+=q @ Vector((.016,.016,0))
    cam.location=focus+direction*.185
    cam.rotation_euler=q.to_euler()
    cam.data.type="ORTHO"
    cam.data.ortho_scale={"loft":.101,"macro":.044,"linen":.194}[view]
    cam.data.dof.use_dof=False
    sc.render.resolution_x=size;sc.render.resolution_y=int(size*.80)
    sc.render.resolution_percentage=100
    sc.render.use_border=False
    sc.cycles.samples=spp
    sc.cycles.use_adaptive_sampling=True
    sc.cycles.adaptive_threshold=.0025
    sc.render.image_settings.file_format="PNG"
    fd,name=tempfile.mkstemp(prefix=f".h305-felt-{view}-",suffix=".png",dir=out)
    os.close(fd)
    tmp=Path(name)
    try:
        sc.render.filepath=str(tmp)
        bpy.ops.render.render(write_still=True)
        with tmp.open("rb") as fp:
            if fp.read(8)!=b"\x89PNG\r\n\x1a\n": raise ValueError("bad PNG signature")
            fp.seek(-12,2)
            if fp.read()!=b"\x00\x00\x00\x00IEND\xaeB\x60\x82": raise ValueError("incomplete PNG")
        os.link(tmp,dest)
    finally:
        tmp.unlink(missing_ok=True)
    print(f"H305 felt studio supplemental {dest}",flush=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("loft","macro","linen"),default="loft")
    ap.add_argument("--size",type=int,default=1536)
    ap.add_argument("--samples",type=int,default=80)
    a=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        raise ValueError("invalid revision size or samples")
    project=a.project.resolve()
    if not (project/"DOT_TASK.md").is_file():
        raise ValueError("pass the local house-building project")
    out=project/"assets"/"Studio"/ID/a.revision
    if not (out/(ID+"."+a.format)).is_file():
        raise ValueError("expected existing audited H305 deliverable")
    build_review(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":
    main()
