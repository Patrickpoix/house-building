"""H023 • Bracken, original wooden Venetian blind.

First-party form/feature references:
https://www.hunterdouglas.com/window-treatments/blinds/wood-blinds
https://www.ikea.com/gb/en/p/vecklarfly-venetian-blind-dark-brown-bamboo-30641261/
https://content.blinds-2go.co.uk/wooden-blinds/24258/metropolitan-classic-oak-and-buff.html

Editable hardwood louvers, three packed 2K PBR maps, sewn ladder tapes and
a pair of separate decorative tilt tails. Model geometry only, not operating,
child-safety, load or installation instructions.
"""
import argparse
import json
import math
from pathlib import Path
import re
import struct
import sys
import tempfile

import bpy
import bmesh
import numpy as np
from mathutils import Matrix,Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,finish_edges,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat,rounded,ray
from h003_mailbox import coat_rect
from h004_house_number import punch
from h005_raincoat_valet import sweep
from h009_city_stroller import pipe

ID="H023"
REFS=("https://www.hunterdouglas.com/window-treatments/blinds/wood-blinds",
      "https://www.ikea.com/gb/en/p/vecklarfly-venetian-blind-dark-brown-bamboo-30641261/",
      "https://content.blinds-2go.co.uk/wooden-blinds/24258/metropolitan-classic-oak-and-buff.html")
N=24
PITCH=36.9
LOW=35.5
HALF=424.
depth=24.65
BASE=22.
OPEN=5.
CLOSED=63.
S=("Left","Right")
TAPES=tuple(f"{s}_{k}_ladder_tape" for s in S for k in ("Front","Back"))
RUNGS=tuple(f"{s}_24_support_rungs" for s in S)
BLADES=tuple(f"Slat_{i+1:02d}_quarter_sawn" for i in range(N))
EXPECTED=47

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"]);p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True)
    p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail","open","closed"],default="hero")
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

def zc(i):return LOW+PITCH*i

def part(c,n,vfu,m,ed=0.):
    o=solid(n,*vfu,m,c,(0.,0.))
    if ed:finish_edges(o,ed,.52)
    return o

def paint_wood(out):
    """Satin smoked walnut with tamed macrograin and aligned micro-pores."""
    n=2048;rng=np.random.default_rng(231774)
    u=np.arange(n,dtype=np.float32)/n
    U,V=u[None,:],u[:,None]
    d=lattice(rng,51,n);f=lattice(rng,168,n)
    straight=U+.0027*np.sin(math.tau*V)+.0013*np.sin(3.*math.tau*V)+.0018*d
    wide=(.5+.5*np.sin(math.tau*(32.*straight+.33*np.sin(9.0*math.tau*straight))))**3
    filament=(.5+.5*np.sin(math.tau*(139.*straight+.17*np.sin(5.0*math.tau*straight))))**8
    drift=.031*d+.013*f-.075*wide-.060*filament
    walnut=np.array((.637,.454,.291),dtype=np.float32)
    col=walnut*(1.+drift[...,None])
    h=.13*d+.05*f-.38*wide-.16*filament
    dx=(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1))*.22
    dy=(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))*.22
    nrm=np.sqrt(1.+dx*dx+dy*dy)
    norm=np.stack((.5-.5*dx/nrm,.5+.5*dy/nrm,.5+.5/nrm),axis=-1)
    rough=.434+.029*d+.031*wide+.026*filament
    m,bs=mat("Smoked walnut • oiled directional fiber",.436,(.340,.203,.106))
    nt=m.node_tree;images={}
    with tempfile.TemporaryDirectory(dir=out,prefix="_h023") as tmp:
        for name,data in (("BaseColor",col),("Roughness",np.broadcast_to(rough[...,None],norm.shape)),("Normal",norm)):
            path=Path(tmp)/("H023_Walnut_"+name+".png");png(path,data)
            im=bpy.data.images.load(str(path),check_existing=False);im.name="H023 Walnut "+name
            if name!="BaseColor":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+path.name
            tex=nt.nodes.new("ShaderNodeTexImage");tex.image=im;images[name]=tex
    nt.links.new(images["BaseColor"].outputs["Color"],bs.inputs["Base Color"])
    s=nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(images["Roughness"].outputs["Color"],s.inputs[0]);nt.links.new(s.outputs["Green"],bs.inputs["Roughness"])
    nn=nt.nodes.new("ShaderNodeNormalMap");nn.uv_map="UVMap"
    nt.links.new(images["Normal"].outputs["Color"],nn.inputs["Color"]);nt.links.new(nn.outputs[0],bs.inputs["Normal"])
    return m

def dz(y):return 1.28*(1.-(y/depth)**2)

def tilt_yz(y,z,i,deg):
    a=math.radians(deg);co,si=math.cos(a),math.sin(a)
    return y*co-z*si,zc(i)+y*si+z*co

def blade(c,i,m):
    n=24
    # Rounded tangential edge built into every louver, with convex top and bottom.
    se=[]
    for yi in range(n+1):
        y=-depth+.56+(2.*depth-1.12)*yi/n
        se.append((y,dz(y)-1.62))
    se.extend((depth-.56+.56*math.sin(math.pi*j/8.),-.04-1.58*math.cos(math.pi*j/8.)) for j in range(1,8))
    for yi in range(n,-1,-1):
        y=-depth+.56+(2.*depth-1.12)*yi/n
        se.append((y,dz(y)+1.62))
    se.extend((-depth+.56-.56*math.sin(math.pi*j/8.),-.04+1.58*math.cos(math.pi*j/8.)) for j in range(1,8))
    fs=[];v=[];R=len(se)
    for x,q in ((-HALF,.973),(-HALF+.87,1.),(HALF-.87,1.),(HALF,.973)):
        v.extend((x,Y,Z) for y,z in se for Y,Z in [tilt_yz(y*q,z*q,i,BASE)])
    for k in range(3):
        for j in range(R):
            t=(j+1)%R;d=k*R
            fs.append((d+j,d+t,d+t+R,d+j+R))
    fs.extend((tuple(range(R-1,-1,-1)),tuple(range(3*R,4*R))))
    uv=[]
    for f in fs:
        uv.append([(i*.289+se[i0%R][0]/131.+.54,(v[i0][0]+HALF)/860.+.153*i)
                   for i0 in f])
    o=part(c,BLADES[i],(v,fs,uv),m)
    for p in o.data.polygons:p.use_smooth=p.index<len(o.data.polygons)-2
    return o

def xz(c,n,points,y0,y1,m,ed=0.):
    # Face board with UV rotation so its wood grain follows the long dimension.
    v,f,u=blank(points,flat(-y1),flat(-y0))
    return part(c,n,([(x,-d,z) for x,z,d in v],f,[[((v[i][1]-900.)/107.+.24,v[i][0]/850.)
                        for i in p] for p in f]),m,ed)

def roundbox(c,n,x0,x1,y0,y1,z0,z1,r,m,ed=0.):
    v,f,u=blank(rounded(x0,x1,y0,y1,r),flat(z0),flat(z1))
    return part(c,n,(v,f,[[(v[i][1]/114.+.25,v[i][0]/850.+.1) for i in p] for p in f]),m,ed)

def ladder(c,s,x,deg,m):
    def side(sg):
        p=[tilt_yz(sg*25.78,-1.58,i,deg) for i in range(N)]
        zlo=p[0][1];zhi=p[-1][1]
        return [(0.,10.37),(sg*8.2,(zlo+10.37)*.5)]+p+[(sg*16.2,(zhi+915.7)*.5),(sg*15.2,915.7)]
    for sg,n in ((-1.,"Front"),(1.,"Back")):
        p=side(sg)
        rings=[[(x+u,y+v,z) for u,v in rounded(-10.8,10.8,-.64,.64,.41)] for y,z in p]
        sweep(f"{s}_{n}_ladder_tape",rings,c,m,False)
    vert=[];faces=[];uv=[]
    for i in range(N):
        v,f,u=blank(rounded(x-7.35,x+7.35,-25.74,25.74,3.17),
                    lambda x,y:dz(y)-2.62,lambda x,y:dz(y)-1.63)
        k=len(vert);vert.extend((a,Y,Z) for a,y,z in v for Y,Z in [tilt_yz(y,z,i,deg)])
        faces.extend(tuple(i0+k for i0 in p) for p in f);uv.extend(u)
    part(c,f"{s}_24_support_rungs",(vert,faces,uv),m,.19)

def bobbin(c,n,x,y,z,low,material):
    rings=[]
    for i in range(9):
        t=i/8.;r=3.84+4.10*math.sin(math.pi*t)**.77
        rings.append([(x+a,y+b,z-low*t) for a,b in rounded(-r,r,-.76*r,.76*r,.52*r)])
    return sweep(n,rings,c,material,True)

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True);ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H023 Bracken • hardwood Venetian blind",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="24 separate wooden louvers, ladder supports and decorative non-looped pull tails. Visual scenes only, no safety or mechanical certification."
    head=collection("01 Head rail, lower rail and trim",c)
    wood=collection("02 Individually tilting hardwood slats",c)
    fabric=collection("03 Two flax ladders with sewn standing supports",c)
    controls=collection("04 Short separate decorative tilt cords",c)
    walnut=paint_wood(cfg.out)
    housing,_=mat("Warm charcoal • powder-coated headrail",.485,(.139,.119,.093),.35)
    flax,_=mat("Muted natural jute • layered ladder tapes",.729,(.318,.246,.156))
    line,_=mat("Soft brown umber • separate tilt tails",.683,(.184,.127,.080))
    brass,_=mat("Burnished oat • fitting caps",.388,(.403,.304,.180),.63)
    rubber,_=mat("Deep coffee • rail liners",.639,(.097,.077,.057))
    tube=coat_rect(head,"Hollow_head_casing_exterior",-436,436,-32.0,32.0,908.,951.,housing,r=5.9,ed=1.05)
    cut=coat_rect(head,"Temporary_full_headrail_inner_channel",-442.,442.,-27.4,27.4,912.75,946.96,
                  housing,r=3.8,ed=.61)
    punch(tube,cut)
    coat_rect(head,"Independent_top_mounting_strip",-425,425,-23.1,26.5,949.8,955.4,housing,r=5.1,ed=.66)
    xz(head,"Snap_on_walnut_header_fascia",rounded(-438.5,438.5,906.3,953.1,7.1),-38.6,-30.8,walnut,1.01)
    coat_rect(head,"Fascia_shadow_seam",-421,421,-37.3,-30.5,905.6,909.4,rubber,r=1.21,ed=.42)
    for x,n in ((-1.,"Left"),(1.,"Right")):
        coat_rect(head,n+"_headrail_end_plug",x*436.-2.1,x*436.+2.1,-31.25,31.25,909.4,950.2,housing,r=1.7,ed=.55)
    roundbox(head,"Solid_weighted_bottom_bar",-426,426,-24.,24.,1.1,10.1,4.8,walnut,.88)
    for x,n in ((-250.,"Left"),(250.,"Right")):
        coat_rect(head,n+"_bottom_tape_socket",x-12.4,x+12.4,-23.2,23.2,9.73,13.73,housing,r=3.6,ed=.47)
        coat_rect(head,n+"_top_ladder_bushing",x-12.7,x+12.7,-23.7,23.7,905.7,913.2,housing,r=4.5,ed=.74)
        ladder(fabric,n,x,BASE,flax)
    for i in range(N):blade(wood,i,walnut)
    for x,n,y,z in ((374.,"Left_pull",-43.,623.),(390.,"Right_pull",-44.1,597.)):
        coat_rect(controls,n+"_external_cord_guide",x-5.8,x+5.8,-31.8,-20.01,907.2,918.0,
                  brass,r=3.3,ed=.31)
        pipe(controls,n+"_single_open_end_tilt_tail",[(x,-27,911),(x,-32,899),(x,-39,882),
             (x-1.7,y,782),(x-.3,y+1.3,704),(x,y,z)],1.29,line,True,(1,0,0))
        bobbin(controls,n+"_turned_walnut_tassel",x,y,z+1.15,28.2,walnut)
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(cfg.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(cfg.out/(ID+".glb")),export_format="GLB",export_extras=True,
                             export_materials="EXPORT",export_image_format="AUTO")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def angle_by_scene(sc,deg):
    for i,n in enumerate(BLADES):
        p=Vector((0.,0.,zc(i)))*.001
        o=sc.objects[n]
        o.matrix_world=Matrix.Translation(p)@Matrix.Rotation(math.radians(deg-BASE),4,"X")@Matrix.Translation(-p)@o.matrix_world
    bpy.context.view_layer.update()

def repose(sc,deg):
    angle_by_scene(sc,deg);flax=sc.objects[TAPES[0]].data.materials[0]
    for n in TAPES+RUNGS:bpy.data.objects.remove(sc.objects[n],do_unlink=True)
    c=collection("Photo only • reposed ladder geometry",sc.collection)
    for x,n in ((-250.,"Left"),(250.,"Right")):ladder(c,n,x,deg,flax)

def bnd(o,i,fn):return 1.e3*fn((o.matrix_world@v.co)[i] for v in o.data.vertices)

def verify(label):
    sc=bpy.context.scene;obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in sc.objects):
        raise ValueError(f"{len(obs)} parts, {EXPECTED} expected")
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);v=bm.calc_volume(signed=True)
            if bad or v<=0 or not o.data.uv_layers or any(f.calc_area()<1.e-14 for f in bm.faces):
                raise ValueError(f"{n}: open={bad}, volume={v}")
            if n in RUNGS and len(bm.verts)-len(bm.edges)+len(bm.faces)!=2*N:
                raise ValueError("one separate ladder support per slat expected")
            rows.append((n,raw,bad,round(v,11)))
        finally:bm.free()
    for i in range(N):
        o=obs[BLADES[i]]
        close(bnd(o,0,max)-bnd(o,0,min),848.,.10,"real independent hardwood blade lengths")
        z=ray(o,(0.,-.80,zc(i)+20.),(0,0,-1)).z
        if not zc(i)+1.<z<zc(i)+5.:raise ValueError("blade camber or center datum off")
    save={n:obs[n].matrix_world.copy() for n in BLADES}
    pp=[]
    try:
        for deg in (OPEN,CLOSED):
            for n,m in save.items():obs[n].matrix_world=m
            angle_by_scene(sc,deg)
            z0=bnd(obs[BLADES[10]],2,min);z1=bnd(obs[BLADES[10]],2,max)
            clear=PITCH-(z1-z0)
            if (deg==OPEN and clear<28.) or (deg==CLOSED and clear>-5.):
                raise ValueError(f"projected light gap outside nominal geometry: {deg}° {clear}")
            # Orthogonal plane separation stays positive even at vertically overlapping pose.
            if PITCH*math.cos(math.radians(deg))-6.1<7.0:raise ValueError("pose panels geometrically too close")
            pp.append((deg,round(clear,3)))
    finally:
        for n,m in save.items():obs[n].matrix_world=m
        bpy.context.view_layer.update()
    lo=[min(bnd(o,i,min) for o in obs.values()) for i in range(3)]
    hi=[max(bnd(o,i,max) for o in obs.values()) for i in range(3)]
    return {"format":label,"passed":True,"parts":rows,"bounds_mm":[lo,hi],"independent_slats":N,
            "closed_and_open_projected_light_gaps_mm":pp,"scope":"Geometric inclination only; no load, installation or safety certification"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        ims=[i for i in bpy.data.images if i.name.startswith("H023 Walnut ")]
        if len(ims)!=3 or any(not i.packed_file or tuple(i.size)!=(2048,2048) for i in ims):
            raise ValueError("three packed 2K walnut maps expected")
        d["packed_2K"]=len(ims)
    else:
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));k,j=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or j!=b"JSON":raise ValueError("GLB header")
            q=json.loads(f.read(k))
        ims=q.get("images",[])
        if len(q.get("meshes",[]))!=EXPECTED or len(ims)<3 or any("bufferView" not in i for i in ims):
            raise ValueError("independent meshes and GLB-packed texture slots expected")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("UV unavailable")
        d["embedded_maps"]=len(ims)
    print("H023 QA "+json.dumps(d),flush=True)

def stage(sc):
    c=collection("Photo only • simple interior casement",sc.collection)
    surround,_=mat("Photo only • rich mineral taupe surround",.825,(.120,.085,.061))
    outside,_=mat("Photo only • muted warm plaster beyond window",.86,(.328,.282,.208))
    for sx in (-1.,1.):
        a,b=sorted((sx*442.,sx*542.))
        coat_rect(c,"Photo wide recess jamb",a,b,5.5,90.1,-4.8,1015.,surround,r=5.25,ed=2.8)
    coat_rect(c,"Photo upper timber liner",-542,542,4.5,93.,955.8,1058.,surround,r=9.4,ed=2.3)
    coat_rect(c,"Photo broad interior sill",-542,542,-52.,94.,-47.,.21,surround,r=9.8,ed=2.4)
    coat_rect(c,"Photo soft outdoor plane",-640,640,188.,215.,-112.,1111.,outside,r=13.,ed=2.9)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    if a.view in ("open","closed"):
        repose(sc,OPEN if a.view=="open" else CLOSED);stage(sc)
    if a.view in ("hero","detail"):
        cb=collection("Photo only • subtle pigment background",sc.collection)
        steel,_=mat("Photo only • warm charcoal wall",.831,(.084,.075,.059))
        coat_rect(cb,"Photo plain vertical backdrop",-1600.,1600.,240.,270.,-271.,1450.,steel,r=16.,ed=2.1)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        pr=bpy.context.preferences.addons["cycles"].preferences;pr.compute_device_type="OPTIX";pr.refresh_devices()
        if not any(v.type=="OPTIX" for v in pr.devices):raise RuntimeError("OptiX unavailable")
        for v in pr.devices:v.use=v.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.89);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.09
    sc.world=bpy.data.worlds.new("Photo only • low ambient flags");sc.world.use_nodes=True
    k=sc.world.node_tree.nodes["Background"];k.inputs["Color"].default_value=(.431,.460,.504,1.)
    k.inputs["Strength"].default_value=.44
    for pos,power,sz,col in (((-.82,-.96,1.46),307.,.91,(1.,.934,.849)),
                              ((.84,-.59,1.08),167.,.77,(1.,.970,.908)),
                              ((.18,.14,1.21),91.,.435,(.899,.935,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(0.,0.,.52))
    if a.view=="hero":pos,focus,scale=(.843,-1.713,1.199),(0.,0.,.489),1.236
    elif a.view in ("open","closed"):pos,focus,scale=(.558,-1.735,1.022),(0.,-.008,.493),1.273
    else:pos,focus,scale=(.604,-.931,1.115),(.267,-.011,.786),.409
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.001;aim(cam,focus)
    sc.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
