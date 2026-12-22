"""H027 • Ochre Fold, original fabric-faced wall acoustic panel visual asset.

First-party arrangement references, not geometric copies:
https://abstracta.se/product/abstracta-x-verk/
https://www.acousticalsurfaces.com/fabric_panel/fabric-wrapped-wall-panels.html

Original mitred ash frame, detachable quilted textile, dense fiber look core,
back scrim and a concealed two-piece mount. No tested acoustical, mounting,
flammability, allergen or material-health performance is claimed.
"""
import argparse
import json
import math
from pathlib import Path
import random
import re
import struct
import sys
import tempfile

import bpy
import bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,finish_edges,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat,material_beech,ray,rounded
from h003_mailbox import coat_rect
from h004_house_number import circle,punch,upright
from h005_raincoat_valet import sweep

ID="H027"
REFS=("https://abstracta.se/product/abstracta-x-verk/",
      "https://www.acousticalsurfaces.com/fabric_panel/fabric-wrapped-wall-panels.html")
X=345.
Z=572.
C=Z/2.
FACE=("Tensioned_woven_front_cover","One_piece_sewn_welt","Three_stitched_contour_rows")
CORE=("Removable_fibrous_core","Coarse_core_surface_fiber_flecks")
FRAME=("L_mitred_ash_upright","R_mitred_ash_upright","Lower_mitred_ash_rail","Upper_mitred_ash_rail")
EXPECTED=16

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"]);p.add_argument("revision")
    p.add_argument("--project-root",required=True,type=Path);p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail","exploded"],default="hero")
    p.add_argument("--device",choices=["OPTIX","CPU"],default="OPTIX")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        p.error("revision rNN/rNNN; size 320–3000; samples 4–256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():p.error("expected project checkout")
    a.asset=root/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        p.error("output must remain in local asset folder")
    return a

def part(c,n,vfu,m,ed=0.):
    o=solid(n,*vfu,m,c,(0.,0.))
    if ed:finish_edges(o,ed,.50)
    return o

def front(c,n,p,y0,y1,m,ed=0.):
    return part(c,n,upright(blank(p,flat(-y1),flat(-y0))),m,ed)

def textile(out):
    n=2048;rng=np.random.default_rng(276135)
    q=np.arange(n,dtype=np.float32)/n
    x,y=q[None,:],q[:,None]
    cloud=lattice(rng,83,n);fine=lattice(rng,187,n)
    u=(.5+.5*np.cos(math.tau*(213*x+.14*np.sin(math.tau*113*y))))**4
    v=(.5+.5*np.cos(math.tau*(199*y+.11*np.sin(math.tau*97*x))))**4
    w=.5+.5*np.cos(math.tau*(106.*x+96.*y))
    relief=.31*u*(.55+.39*w)+.32*v*(.57+.36*(1.-w))+.074*cloud+.04*fine
    diff=np.array((.598,.325,.241),dtype=np.float32)*(1.+(.085*cloud+.065*fine+.188*(relief-.245))[...,None])
    dx=(np.roll(relief,-1,axis=1)-np.roll(relief,1,axis=1))*.71
    dy=(np.roll(relief,-1,axis=0)-np.roll(relief,1,axis=0))*.71
    cn=np.sqrt(1.+dx*dx+dy*dy)
    norm=np.stack((.5-.5*dx/cn,.5+.5*dy/cn,.5+.5/cn),axis=-1)
    rough=.72+.102*(relief-.226)+.034*cloud
    m,bs=mat("Sanded rose • warm open-weave acoustic upholstery",.734,(.354,.154,.095))
    bs.inputs["Sheen Weight"].default_value=.14
    nt=m.node_tree;images={}
    with tempfile.TemporaryDirectory(prefix="_h027",dir=out) as tmp:
        for n0,im in (("BaseColor",diff),("Roughness",np.broadcast_to(rough[...,None],norm.shape)),("Normal",norm)):
            p=Path(tmp)/("H027_Textile_"+n0+".png");png(p,im)
            im=bpy.data.images.load(str(p),check_existing=False);im.name="H027 Textile "+n0
            if n0!="BaseColor":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+p.name
            tex=nt.nodes.new("ShaderNodeTexImage");tex.image=im;images[n0]=tex
    nt.links.new(images["BaseColor"].outputs["Color"],bs.inputs["Base Color"])
    sep=nt.nodes.new("ShaderNodeSeparateColor");nt.links.new(images["Roughness"].outputs["Color"],sep.inputs[0])
    nt.links.new(sep.outputs["Green"],bs.inputs["Roughness"])
    nm=nt.nodes.new("ShaderNodeNormalMap");nm.uv_map="UVMap";nm.inputs["Strength"].default_value=.67
    nt.links.new(images["Normal"].outputs["Color"],nm.inputs["Color"]);nt.links.new(nm.outputs[0],bs.inputs["Normal"])
    return m

def rail(c,n,i,m):
    r=((.0,5.8),(1.05,4.65),(16.61,4.65),(18.4,6.41),(18.4,50.96),
       (17.72,54.7),(15.42,56.21),(2.02,56.42),(.39,55.23),(0.,52.4))
    L=C if i<2 else X
    v,f,u=blank(r,lambda q,y:-(L-q-.16),lambda q,y:L-q-.16)
    transforms=(lambda q,y,t:(-X+q,y,C+t),lambda q,y,t:(X-q,y,C+t),
                lambda q,y,t:(t,y,q),lambda q,y,t:(t,y,Z-q))
    pos=[transforms[i](*a) for a in v]
    uv=[[(v[j][0]/89.+v[j][1]/142.+.18*i,v[j][2]/490.+.201*i) for j in face] for face in f]
    return part(c,n,(pos,f,uv),m,.56)

def surface(x,z):
    z0=(z-C)/(C-17.2);x0=x/(X-17.2)
    a=max(0.,(1.-abs(x0)**2)*(1.-abs(z0)**2))
    waves=.36*math.sin(.031*z+.011*x)+.33*math.cos(.017*z-.017*x)
    return 51.1+4.62*a+waves*a

def soft_front(c,m):
    # Tessellated double skin, rounded slipped-in face. Every top vertex has a measured Y.
    edge=rounded(-X+17.5,X-17.5,17.5,Z-17.5,9.8)
    RING=[]
    for a,b in zip(edge,edge[1:]+edge[:1]):
        n=max(1,int(math.ceil(math.dist(a,b)/13.0)))
        RING.extend((a[0]+(b[0]-a[0])*j/n,a[1]+(b[1]-a[1])*j/n) for j in range(n))
    N=len(RING);steps=29;k=N*steps+1
    v=[];f=[]
    for outer in (False,True):
        v.append((0.,surface(0.,C) if outer else 46.6,C))
        for i in range(1,steps+1):
            t=i/steps
            for xx,zz in RING:
                x=xx*t;z=C+(zz-C)*t
                v.append((x,surface(x,z) if outer else 46.6,z))
    for b in (0,k):
        for i in range(N):
            j=(i+1)%N;f.append((b,b+1+i,b+1+j))
        for p in range(steps-1):
            b0=b+1+p*N
            for i in range(N):
                j=(i+1)%N;f.append((b0+i,b0+j,b0+N+j,b0+N+i))
    a=1+(steps-1)*N
    for i in range(N):
        j=(i+1)%N;f.append((a+i,a+j,a+j+k,a+i+k))
    uv=[[(.5+v[i][0]/455.,.5+v[i][2]/463.) for i in p] for p in f]
    s=part(c,FACE[0],(v,f,uv),m)
    for p in s.data.polygons:p.use_smooth=True
    return s

def dotted(c,n,seams,m,core=False):
    v=[];f=[];uv=[]
    for ox,oz,ang,length,width,amp in seams:
        p=[]
        for i in range(6):
            t=i/5.
            x=ox+(t-.5)*length*math.cos(ang)
            z=oz+(t-.5)*length*math.sin(ang)
            y=(49.05+amp*math.sin(math.pi*t)) if core else (surface(x,z)+amp*math.sin(math.pi*t))
            p.append((x,y,z))
        k=len(v);n0=6
        for x,y,z in p:
            v.extend((x+width*math.cos(a)*(-math.sin(ang)),y+width*math.sin(a),
                       z+width*math.cos(a)*math.cos(ang)) for j in range(n0) for a in (math.tau*j/n0,))
        loc=[tuple(k+i for i in range(n0-1,-1,-1)),tuple(k+5*n0+i for i in range(n0))]
        for a in range(5):
            b=k+a*n0
            for j in range(n0):
                h=(j+1)%n0;loc.append((b+j,b+h,b+h+n0,b+j+n0))
        f.extend(loc);uv.extend([[(v[i][0]/649.,v[i][2]/572.) for i in p] for p in loc])
    o=part(c,n,(v,f,uv),m)
    for i in o.data.polygons:i.use_smooth=len(i.vertices)==4
    return o

def welt(c,m):
    ring=rounded(-X+19.17,X-19.17,19.20,Z-19.2,9.5)
    v=[];f=[];u=[];N=len(ring);R=18
    for i,(x,z) in enumerate(ring):
        a,b=ring[i-1],ring[(i+1)%N]
        wx,wz=b[0]-a[0],b[1]-a[1];d=math.hypot(wx,wz)
        for j in range(R):
            a=math.tau*j/R
            v.append((x-1.15*math.cos(a)*wz/d,51.14+1.19*math.sin(a),z+1.15*math.cos(a)*wx/d))
    for i in range(N):
        h=(i+1)%N
        for j in range(R):
            k=(j+1)%R;f.append((i*R+j,i*R+k,h*R+k,h*R+j))
            u.append(((i/N,j/R),(i/N,(j+1)/R),((i+1)/N,(j+1)/R),((i+1)/N,j/R)))
    return part(c,FACE[1],(v,f,u),m)

def yz(c,n,p,x0,x1,m,ed=0.):
    v,f,u=blank(p,flat(x0),flat(x1))
    return part(c,n,([(d,y,z) for y,z,d in v],f,u),m,ed)

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True);ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H027 Ochre Fold • upholstered wall absorber visual",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Hardwood frame with textile and visually fibrous inner pad, back scrim and wall clips. No acoustical, strength or fire-rated use."
    f=collection("01 Mitred wooden surround and rear body",c)
    fill=collection("02 Separate visual acoustic-core layers",c)
    face=collection("03 Shaped textile, sewn edging and decorative stitches",c)
    back=collection("04 Concealed short cleat rails",c)
    cloth=textile(cfg.out)
    wood=material_beech(cfg.out);wood.name="Honey ash look • oiled surround"
    for i in bpy.data.images:
        if i.name.startswith("H002 Beech"):i.name=i.name.replace("H002 Beech","H027 Ash-look")
    dusk,_=mat("Auburn seam cord • fabric edging",.744,(.223,.105,.060))
    thread,_=mat("Clay flax • raised tonal stitches",.76,(.385,.191,.130))
    heap,_=mat("Taupe gray • compressed textile fill",.796,(.238,.204,.160))
    thin,_=mat("Grayed tweed • visible fiber ends",.818,(.302,.274,.211))
    graphite,_=mat("Dark coffee • back lining and bumper",.755,(.104,.082,.060))
    steel,_=mat("Warm graphite • concealed cleat metal",.396,(.263,.222,.172),.64)
    for i,n in enumerate(FRAME):rail(f,n,i,wood)
    front(f,"Rear_open_weave_scrim_witness",rounded(-X+16.8,X-16.8,16.8,Z-16.8,8.5),8.20,10.05,graphite,.43)
    front(fill,CORE[0],rounded(-X+18.4,X-18.4,18.4,Z-18.4,8.6),11.45,49.14,heap,1.01)
    rng=random.Random(27991)
    fibers=[]
    for i in range(490):
        x=-321.+642.*(i%35+rng.random())/35.;z=23.+526.*(i//35+rng.random())/14.
        fibers.append((x,z,rng.uniform(0.,math.tau),rng.uniform(2.1,7.2),rng.uniform(.21,.43),rng.uniform(.55,1.50)))
    dotted(fill,CORE[1],fibers,thin,True)
    soft_front(face,cloth);welt(face,dusk)
    seams=[]
    for k in range(3):
        for j in range(124):
            x=-308.+5.*j;z=188.+17.3*k+22.*math.sin((x+49.)/177.)
            th=math.atan(.124*math.cos((x+49.)/177.))
            seams.append((x,z,th,3.93,.42,(.51 if k==1 else .39)))
    dotted(face,FACE[2],seams,thread)
    yz(back,"Wall_lower_mating_cleat",[(1.1,455.),(1.1,484.1),(4.12,484.1),(9.58,475.4),
             (9.58,470.8),(6.68,470.8),(3.93,475.1),(3.93,455.)],-173,173,steel,.30)
    yz(back,"Panel_upper_return_cleat",[(4.65,479.1),(8.32,479.1),(12.81,473.4),
          (12.81,492.0),(15.82,492.0),(15.82,469.5),(12.6,469.5)],-167.,167.,steel,.28)
    for x,tag in ((-144.,"L"),(144.,"R")):
        front(back,tag+"_concealed_mount_screw",circle(x,463.3,3.12,48),-.22,2.41,steel,.21)
        front(back,tag+"_wall_pad",rounded(x-10.,x+10.,59.,81.,5.4),3.1,9.5,graphite,.50)
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(cfg.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(cfg.out/(ID+".glb")),export_format="GLB",
                             export_extras=True,export_materials="EXPORT",export_image_format="AUTO")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def bnd(o,i,fn):return 1000.*fn((o.matrix_world@v.co)[i] for v in o.data.vertices)

def verify(fmt):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} parts, expected {EXPECTED}")
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and fmt=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);v=bm.calc_volume(signed=True)
            if bad or v<=0 or any(f.calc_area()<1.e-14 for f in bm.faces) or not o.data.uv_layers:
                raise ValueError(f"{n}: open={bad}, volume={v}")
            rows.append((n,raw,bad,round(v,11)))
        finally:bm.free()
    fabric=obs[FACE[0]];core=obs[CORE[0]];back=obs["Rear_open_weave_scrim_witness"]
    layer=[]
    for x,z in ((0.,C),(-202.,318.),(194.,116.),(-165.,482.)):
        top=ray(fabric,(x,69.,z),(0,-1,0)).y
        close(top,surface(x,z),.23,"true sculpted woven face")
        d=ray(core,(x,65.,z),(0,-1,0)).y
        close(d,49.14,.085,"genuine inner core")
        q=ray(back,(x,15.,z),(0,-1,0)).y
        close(q,10.05,.085,"separate rear scrim")
        if not 2.1<top-d<8.0:raise ValueError("front fabric face does not precede core")
        layer.append([round(top,3),round(d,3),round(q,3)])
    lo=[min(bnd(o,i,min) for o in obs.values()) for i in range(3)]
    hi=[max(bnd(o,i,max) for o in obs.values()) for i in range(3)]
    close(hi[0]-lo[0],2*X,.3,"wood surround width")
    close(hi[2]-lo[2],Z,.3,"wood surround height")
    return {"format":fmt,"passed":True,"parts":rows,"bounds_mm":[lo,hi],"front_core_scrim_samples_mm":layer,
            "scope":"Display geometry only, no acoustical or load claims"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        ims=[i for i in bpy.data.images if i.name.startswith(("H027 Textile ","H027 Ash-look "))]
        if len(ims)!=6 or any(not i.packed_file or tuple(i.size)!=(2048,2048) for i in ims):
            raise ValueError("six packed 2K wood/weave map sources expected")
        d["packed_maps"]=len(ims)
    else:
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));k,j=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or j!=b"JSON":raise ValueError("GLB header")
            data=json.loads(f.read(k))
        ims=data.get("images",[])
        if len(data.get("meshes",[]))!=EXPECTED or len(ims)<6 or any("bufferView" not in i for i in ims):
            raise ValueError("separate geometry and six embedded map images expected")
        d["embedded_maps"]=len(ims)
    print("H027 QA "+json.dumps(d),flush=True)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    if a.view=="exploded":
        for n in FACE:
            o=sc.objects[n];o.location.x+=.261;o.location.y+=.130;o.location.z-=.026
        for n in CORE:
            o=sc.objects[n];o.location.x-=.177;o.location.y+=.092;o.location.z+=.016
        bpy.context.view_layer.update()
    c=collection("Photo only • deep clay interior wall",sc.collection)
    charcoal,_=mat("Photo only • rich cocoa mineral wall",.849,(.091,.062,.045))
    coat_rect(c,"Photo wall",-1575.,1575.,-54.,-1.,-878.,1519.,charcoal,r=11.8,ed=1.2)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(v.type=="OPTIX" for v in p.devices):raise RuntimeError("OptiX unavailable")
        for v in p.devices:v.use=v.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(.70 if a.view=="exploded" else .83))
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.62
    sc.world=bpy.data.worlds.new("Photo only • sparse neutral bounce");sc.world.use_nodes=True
    q=sc.world.node_tree.nodes["Background"];q.inputs["Color"].default_value=(.420,.45,.463,1.)
    q.inputs["Strength"].default_value=.31
    for pos,power,sz,col in (((-.508,.565,.794),86.,.395,(1.,.921,.838)),
                              ((.592,.578,.662),49.,.512,(1.,.970,.917)),
                              ((.391,.44,.114),23.,.375,(.885,.932,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(.00,.05,.288))
    if a.view=="hero":pos,focus,scale=(.396,1.29,.701),(0.,.049,.289),.876
    elif a.view=="exploded":pos,focus,scale=(.301,1.671,.778),(.028,.076,.285),1.342
    else:pos,focus,scale=(.519,.915,.518),(.215,.054,.231),.390
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.001;aim(cam,focus)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
