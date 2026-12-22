"""H004 / Kado, wall-mounted house-number plaque. Fictional number 27.

Geometry/finishes designed for this asset; no source geometry or address data.
References: Emtek modern house numbers (bold mass and real through-bolt fixing)
https://www.emtek.com/all-products/door-hardware/door-accessories/house-numbers/7-modern/
Modern House Numbers (clear contrast and visible stand-off shadow)
https://www.modernhousenumbers.com/products/plaque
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
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim, collection, finish_edges, lattice, mat, png, solid
from h002_boot_jack import bezier, blank, close, flat, ray, rounded

ID="H004"
PLATE_BACK=13.
PLATE_FRONT=23.
MOUNTS=(-81.,81.)
MH=50.
BORE=3.15
SHAFT=2.35
PARTS=("Dark_oiled_ash_plaque","Relief_digit_2","Relief_digit_7",
       "Left_standoff","Right_standoff","Left_screw","Right_screw")

def args():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"])
    p.add_argument("revision")
    p.add_argument("--project-root",required=True,type=Path)
    p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail","back"],default="hero")
    p.add_argument("--device",choices=["OPTIX","CPU"],default="OPTIX")
    p.add_argument("--size",type=int,default=1560)
    p.add_argument("--samples",type=int,default=48)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision): p.error("revision must be rNN or rNNN")
    if not 320<=a.size<=3000 or not 4<=a.samples<=256: p.error("size or samples")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():
        p.error("pass the house-building checkout")
    a.asset=root/"assets"/"Studio"/ID
    a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        p.error("output must remain within local Studio directory")
    return a

def upright(mesh):
    v,f,u=mesh
    return [(x,-d,y) for x,y,d in v],f,u

def piece(c,name,mesh,m,edge=0.):
    o=solid(name,*upright(mesh),m,c,(0.,0.))
    if edge: finish_edges(o,edge,.44)
    return o

def prism(c,name,xy,lo,hi,m,edge=0.):
    return piece(c,name,blank(xy,flat(lo),flat(hi)),m,edge)

def circle(cx,cy,r,n=64):
    return [(cx+r*math.cos(math.tau*i/n),cy+r*math.sin(math.tau*i/n)) for i in range(n)]

def punch(ob,cutter):
    bpy.context.view_layer.objects.active=ob
    md=ob.modifiers.new("Applied cut, actual opening","BOOLEAN")
    md.operation="DIFFERENCE"
    md.solver="EXACT"
    md.object=cutter
    bpy.ops.object.modifier_apply(modifier=md.name)
    me=cutter.data
    bpy.data.objects.remove(cutter,do_unlink=True)
    if me.users==0: bpy.data.meshes.remove(me)

def annulus(x,y,outer,inner,lo,hi,n=64):
    pos=[]
    for radius,z in ((outer,lo),(outer,hi),(inner,hi),(inner,lo)):
        pos.extend((a,b,z) for a,b in circle(x,y,radius,n))
    faces=[]
    for i in range(4):
        j=(i+1)%4
        for k in range(n):
            t=(k+1)%n
            faces.append((i*n+k,i*n+t,j*n+t,j*n+k))
    maps=[[(.5+pos[k][0]/197,.5+pos[k][1]/197) for k in f] for f in faces]
    return pos,faces,maps

def fastener(x):
    stations=((1.72,-11.4),(SHAFT,-10.6),(SHAFT,PLATE_FRONT),
              (4.1,PLATE_FRONT),(4.6,PLATE_FRONT+.38),(4.6,PLATE_FRONT+1.25),
              (4.26,PLATE_FRONT+1.62),(3.85,PLATE_FRONT+1.80))
    n=48
    verts=[]
    for rad,d in stations:
        verts += [(a,b,d) for a,b in circle(x,MH,rad,n)]
    faces=[tuple(reversed(range(n)))]
    for q in range(len(stations)-1):
        for k in range(n):
            j=(k+1)%n
            faces.append((q*n+k,q*n+j,(q+1)*n+j,(q+1)*n+k))
    faces.append(tuple(range((len(stations)-1)*n,len(stations)*n)))
    maps=[[(.5+(verts[k][0]-x)/12,.5+(verts[k][1]-MH)/12) for k in f] for f in faces]
    return verts,faces,maps

def digit_line(d):
    if d=="2":
        path=bezier((-15.,70.),(-11.,84.),(13.,84.),(15.,68.),18)
        path+=bezier((15.,68.),(17.,56.),(-10.,46.),(-10.,34.),20)[1:]
        path += [(-1.+9.*math.cos(math.pi+math.pi*i/32),34.+9.*math.sin(math.pi+math.pi*i/32)) for i in range(1,17)]
        path+= [(-1.+(17.*i/16),25.) for i in range(1,17)]
        return path
    path=[(-15.+(24.*i/12),76.) for i in range(13)]
    path+=bezier((9.,76.),(16.,76.),(18.,72.),(14.,66.),14)[1:]
    path+=bezier((14.,66.),(5.,53.),(-3.,36.),(-6.,25.),26)[1:]
    return path

def stroke(d,off):
    line=digit_line(d)
    width=4.0 if d=="7" else 4.05
    side1,side2=[],[]
    angles=[]
    for i,(x,y) in enumerate(line):
        a,b=line[max(0,i-1)],line[min(len(line)-1,i+1)]
        theta=math.atan2(b[1]-a[1],b[0]-a[0])
        # Tight interior curvature at the 2 baseline and 7 top creates a thin softer
        # inner edge; smoothly lower the stroke radius just at that corner.
        w=width
        if d=="7" and 13<=i<=25: w=2.85+1.15*math.cos(math.pi*max(0.,1-abs(i-19)/7)/2)
        angles.append((theta,w))
        side1.append((x+off-w*math.sin(theta),y+w*math.cos(theta)))
        side2.append((x+off+w*math.sin(theta),y-w*math.cos(theta)))
    def cap(i,sg):
        x,y=line[i]
        theta,w=angles[i]
        return [(x+off+w*math.cos(theta+sg*math.pi/2-math.pi*j/12),
                 y+w*math.sin(theta+sg*math.pi/2-math.pi*j/12)) for j in range(1,12)]
    return side1+cap(-1,1)+side2[::-1]+cap(0,-1)

def dark_ash(out):
    m,b=mat("Deep smoked ash • satin exterior oil",.455,(.133,.081,.051))
    n=2048
    rng=np.random.default_rng(9237)
    x=np.arange(n,dtype=np.float32)[None,:]/n
    y=x.T
    field=lattice(rng,49,n); detail=lattice(rng,217,n)
    z=y+.006*np.sin(math.tau*x)+.0014*field
    stripes=(.5+.5*np.sin(math.tau*(59*z+.24*np.sin(6*math.tau*z))))**6
    rgba=np.array((.339,.232,.173),dtype=np.float32)
    color=rgba*(1.+.097*field-.183*stripes+.026*detail)[...,None]
    h=(-.23*stripes+.08*field+.02*detail)
    dx=(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1))*.23
    dy=(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))*.23
    lengths=np.sqrt(1.+dx*dx+dy*dy)
    normal=np.stack((.5-.5*dx/lengths,.5+.5*dy/lengths,.5+.5/lengths),axis=-1)
    r=.44+.035*stripes+.025*detail
    nt=m.node_tree
    tex={}
    with tempfile.TemporaryDirectory(prefix="_h004",dir=out) as t:
        for name,data in (("BaseColor",color),("Roughness",np.broadcast_to(r[...,None],normal.shape)),("Normal",normal)):
            p=Path(t)/("H004_Ash_"+name+".png")
            png(p,data)
            im=bpy.data.images.load(str(p),check_existing=False)
            im.name="H004 Ash "+name
            if name!="BaseColor": im.colorspace_settings.name="Non-Color"
            im.pack(); im.filepath="//"+p.name
            node=nt.nodes.new("ShaderNodeTexImage");node.image=im
            tex[name]=node
    sep=nt.nodes.new("ShaderNodeSeparateColor")
    nm=nt.nodes.new("ShaderNodeNormalMap");nm.uv_map="UVMap"
    nt.links.new(tex["BaseColor"].outputs["Color"],b.inputs["Base Color"])
    nt.links.new(tex["Roughness"].outputs["Color"],sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"],b.inputs["Roughness"])
    nt.links.new(tex["Normal"].outputs["Color"],nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"],b.inputs["Normal"])
    return m

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True)
    ig=a.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f: f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*": raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system="METRIC"
    scene.unit_settings.length_unit="MILLIMETERS"
    c=collection("H004 · Kado number 27",scene.collection)
    c["fictional_number"]="27"
    c["mount_plane"]="Y=0; positive Y enters wall, Z up"
    c["ref_a"]="https://www.emtek.com/all-products/door-hardware/door-accessories/house-numbers/7-modern/"
    c["ref_b"]="https://www.modernhousenumbers.com/products/plaque"
    wood=dark_ash(a.out)
    brass,_=mat("Brushed pale brass • warm relief",.326,(.70,.51,.254),.78)
    bronze,_=mat("Soft-brushed silicon bronze • fasteners",.365,(.332,.238,.132),.78)
    plaque=prism(c,PARTS[0],rounded(-101.,101.,0.,100.,9.2),PLATE_BACK,PLATE_FRONT,wood)
    for x in MOUNTS:
        cut=prism(c,"Temporary through drilling",circle(x,MH,BORE),PLATE_BACK-3.,PLATE_FRONT+3.,wood)
        punch(plaque,cut)
    finish_edges(plaque,.95,.55)
    for digit,off in (("2",-25.),("7",25.)):
        prism(c,"Relief_digit_"+digit,stroke(digit,off),PLATE_FRONT,PLATE_FRONT+3.4,brass,.60)
    for side,x in zip(("Left","Right"),MOUNTS):
        piece(c,side+"_standoff",annulus(x,MH,6.35,3.25,0.,PLATE_BACK),bronze,.27)
        screw=piece(c,side+"_screw",fastener(x),bronze)
        cut=prism(c,"Temporary driver-slot cutter",rounded(x-3.13,x+3.13,MH-.57,MH+.57,.26),
                  PLATE_FRONT+.64,PLATE_FRONT+3.3,bronze)
        punch(screw,cut)
        finish_edges(screw,.10,.64)
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,
                              export_materials="EXPORT",export_image_format="AUTO")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend": bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if set(obs)!=set(PARTS) or any(o.type in {"CAMERA","LIGHT"} for o in bpy.context.scene.objects):
        raise ValueError(f"Asset-only seven parts, got {list(obs)}")
    rows=[]
    for name,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data); bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb": bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
            open_edges=sum(not e.is_manifold for e in bm.edges)
            deg=sum(f.calc_area()<1e-14 for f in bm.faces)
            vol=bm.calc_volume(signed=True)
            if open_edges or deg or vol<=0 or not o.data.uv_layers:
                raise ValueError(f"{name}: open {open_edges}, degenerate {deg}, volume {vol}")
            rows.append({"part":name,"raw_open":raw,"validated_open":open_edges,"vol_m3":vol})
        finally: bm.free()
    plate=obs[PARTS[0]]
    mount=[]
    for side,x in zip(("Left","Right"),MOUNTS):
        sp=obs[side+"_standoff"]; fast=obs[side+"_screw"]
        inner=ray(plate,(x,-18.,MH),(1,0,0)).x-x
        inside_sp=ray(sp,(x,-7.,MH),(1,0,0)).x-x
        shaft=ray(fast,(x+9,-9.,MH),(-1,0,0)).x-x
        close(inner,BORE,.043,"plate drill radius")
        close(inside_sp,3.25,.043,"standoff lumen radius")
        close(shaft,SHAFT,.045,"bolt shank radius")
        sp_wall=ray(sp,(x+4.5,1.,MH),(0,-1,0)).y
        sp_wood=ray(sp,(x+4.5,-16.,MH),(0,1,0)).y
        plate_back=ray(plate,(x+4.5,1.,MH),(0,-1,0)).y
        close(sp_wall,0.,.039,"wall datum")
        close(sp_wood,plate_back,.041,"standoff seats against wood")
        slot=ray(fast,(x,-37.,MH),(0,1,0)).y
        head=ray(fast,(x,-37.,MH+1.5),(0,1,0)).y
        if not 1.02<=slot-head<=1.29: raise ValueError("driver slot was not cut to depth")
        mount.append({"side":side,"plate_radius_mm":round(inner,3),"spacer_radius_mm":round(inside_sp,3),
                      "bolt_radius_mm":round(shaft,3),"slot_depth_mm":round(slot-head,3)})
    digits=[]
    for d,off in (("2",-25.),("7",25.)):
        ob=obs["Relief_digit_"+d]
        path=digit_line(d)
        for i in (0,len(path)//3,len(path)*2//3,len(path)-1):
            x,z=path[i]
            raised=ray(ob,(x+off,-35.,z),(0,1,0)).y
            touching=ray(ob,(x+off,0.,z),(0,-1,0)).y
            close(raised,-PLATE_FRONT-3.4,.045,"four actual raised stroke surfaces")
            close(touching,-PLATE_FRONT,.045,"raised stroke footprint bonds to plaque")
        digits.append(d)
    return {"format":label,"ok":True,"parts":rows,"fixtures":mount,"actual_relief":digits,
            "wood_mm":[202.,100.,10.],"mount_centers_mm":162.,"stand_off_mm":13.,
            "fictional_number":"27","note":"Geometric check only; no real load, weather or installation rating"}

def audit(a):
    load(a)
    r=verify(a.format)
    if a.format=="blend":
        ims=[i for i in bpy.data.images if i.name.startswith("H004 Ash")]
        if len(ims)!=3 or any(not i.packed_file or tuple(i.size)!=(2048,2048) for i in ims):
            raise ValueError("three packed 2K images required")
        r["packed_maps"]=3
    else:
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            magic,v,size=struct.unpack("<4sII",f.read(12))
            n,typ=struct.unpack("<I4s",f.read(8))
            if magic!=b"glTF" or v!=2 or size!=p.stat().st_size or typ!=b"JSON":
                raise ValueError("GLB header error")
            info=json.loads(f.read(n))
        maps=info.get("images",[])
        if len(info.get("meshes",[]))!=7 or len(maps)<3 or any("bufferView" not in a for a in maps):
            raise ValueError("GLB should have seven meshes with inlined wood textures")
        r["embedded_maps"]=len(maps)
    print("H004 QA "+json.dumps(r,ensure_ascii=False),flush=True)

def render(a):
    dest=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if dest.exists(): raise FileExistsError(dest)
    load(a)
    sc=bpy.context.scene
    sc.render.engine="CYCLES"
    sc.cycles.samples=a.samples
    sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences
        p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices): raise RuntimeError("OptiX unavailable")
        for d in p.devices: d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else: sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.75)
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX"
    if a.view!="back":
        bpy.ops.mesh.primitive_plane_add(size=20.,location=(0,.00007,.1),rotation=(math.pi/2,0.,0.))
    else:
        bpy.ops.mesh.primitive_plane_add(size=20.,location=(0,-.145,.1),rotation=(-math.pi/2,0.,0.))
    stage=bpy.context.object
    m,_=mat("Studio-only • warm mineral wall",.83,(.52,.486,.430))
    stage.data.materials.append(m)
    sc.world=bpy.data.worlds.new("Studio-only • warm ambient")
    sc.world.use_nodes=True
    b=sc.world.node_tree.nodes["Background"]
    b.inputs["Color"].default_value=(.54,.59,.68,1.)
    b.inputs["Strength"].default_value=.33
    if a.view=="back":
        specs=(((-.25,.31,.28),13.,.27,(1.,.943,.852)),((.17,.28,.11),7.,.20,(.90,.944,1.)))
    else:
        specs=(((-.25,-.32,.28),18.,.28,(1.,.942,.856)),((.19,-.28,.105),11.,.24,(.90,.944,1.)),
               ((.03,-.25,.34),12.,.31,(1.,.979,.933)))
    for xyz,power,sz,col in specs:
        bpy.ops.object.light_add(type="AREA",location=xyz)
        ob=bpy.context.object;ob.data.energy=power;ob.data.shape="DISK";ob.data.size=sz
        ob.data.color=col
        aim(ob,(0,-.015,.052))
    bpy.ops.object.camera_add()
    cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.clip_start=.001
    if a.view=="hero": pos,focus,scale=(.105,-.52,.19),(0.,-.015,.052),.274
    elif a.view=="detail": pos,focus,scale=(.21,-.37,.16),(.065,-.017,.054),.109
    else: pos,focus,scale=(.27,.35,.16),(0.,-.008,.050),.274
    cam.location=pos;cam.data.ortho_scale=scale
    aim(cam,focus)
    sc.render.filepath=str(dest)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=args()
    {"build":build,"audit":audit,"render":render}[a.action](a)
