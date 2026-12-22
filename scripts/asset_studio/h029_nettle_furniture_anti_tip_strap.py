"""H029 • Nettle, original woven furniture restraint strap visual prop.

First-party layout references, no borrowed lock or product geometry:
https://www.kidco.com/product/s142/
https://www.babydan.com/home-safety

Separate wall and furniture brackets, sewn webbing, transverse mounting rods,
real open strap return loops and an appearance-only center adjuster. No child
safety, furniture mounting, restraint, fastener, seismic or load certification.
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
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,finish_edges,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat,ray,rounded
from h003_mailbox import coat_rect
from h004_house_number import annulus,circle,punch,upright
from h005_raincoat_valet import sweep
from h009_city_stroller import cyl_x

ID="H029"
REFS=("https://www.kidco.com/product/s142/","https://www.babydan.com/home-safety")
A=(0.,13.4,89.6)
B=(6.0,176.5,61.9)
WEB="Continuous_25mm_woven_restraint_webbing"
EXPECTED=32

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"]);p.add_argument("revision")
    p.add_argument("--project-root",required=True,type=Path);p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail","installed"],default="hero")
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
    ob=solid(n,*vfu,m,c,(0.,0.))
    if ed:finish_edges(ob,ed,.51)
    return ob

def front(c,n,p,y0,y1,m,ed=0.):
    return part(c,n,upright(blank(p,flat(-y1),flat(-y0))),m,ed)

def yz(c,n,p,a,b,m,ed=0.):
    v,f,u=blank(p,flat(a),flat(b))
    return part(c,n,([(d,y,z) for y,z,d in v],f,u),m,ed)

def p(t):
    return (B[0]*t,A[1]+(B[1]-A[1])*t,A[2]+(B[2]-A[2])*t-6.72*math.sin(math.pi*t)**2+3.83*math.cos(math.pi*t)**6)

def cross(t):
    P=Vector(p(t))
    Y=Vector(p(min(1.,t+.0003)))-Vector(p(max(0.,t-.0003)));Y=Y.normalized()
    X=Vector((1.,0.,0.));X=(X-Y*Y.dot(X)).normalized()
    Z=X.cross(Y).normalized()
    return P,X,Z

def web_shader(out):
    """Pack original high-frequency crossed yarns, softly flecked flax stripe edges."""
    N=2048;rng=np.random.default_rng(29442);q=np.arange(N,dtype=np.float32)/N
    x,y=q[None,:],q[:,None];base=lattice(rng,139,N);fine=lattice(rng,227,N)
    u=(.5+.5*np.sin(math.tau*(127*x+.126*np.sin(math.tau*149*y))))**5
    v=(.5+.5*np.sin(math.tau*(221*y+.091*np.sin(math.tau*107*x))))**4
    flip=.5+.5*np.cos(math.tau*(64*x+111*y))
    relief=.45*u*(.58+.34*flip)+.40*v*(.57+.38*(1.-flip))+.042*base+.017*fine
    side=np.minimum(x,1.-x)
    braid=np.minimum(1.,np.exp(-((side-.074)/.009)**2)+.7*np.exp(-((side-.112)/.0065)**2))
    base_col=np.array((.389,.315,.218),np.float32)
    strand=np.array((.581,.386,.195),np.float32)-base_col
    rgb=(base_col+braid[...,None]*strand)*(1.+(.082*base+.049*fine+.184*(relief-.20))[...,None])
    dx=(np.roll(relief,-1,axis=1)-np.roll(relief,1,axis=1))*.57
    dy=(np.roll(relief,-1,axis=0)-np.roll(relief,1,axis=0))*.57
    norm=np.sqrt(1.+dx*dx+dy*dy)
    nrm=np.stack((.5-.5*dx/norm,.5+.5*dy/norm,.5+.5/norm),axis=-1)
    rough=.686+.086*(relief-.17)+.034*base
    m,bs=mat("Flax-edged cocoa • woven flat strap",.69,(.197,.138,.086))
    bs.inputs["Sheen Weight"].default_value=.192
    nt=m.node_tree;images={}
    with tempfile.TemporaryDirectory(dir=out,prefix="_h029") as tmp:
        for name,im in (("BaseColor",rgb),("Roughness",np.broadcast_to(rough[...,None],nrm.shape)),("Normal",nrm)):
            file=Path(tmp)/("H029_Web_"+name+".png");png(file,im)
            im=bpy.data.images.load(str(file),check_existing=False);im.name="H029 Web "+name
            if name!="BaseColor":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+file.name
            tex=nt.nodes.new("ShaderNodeTexImage");tex.image=im;images[name]=tex
    nt.links.new(images["BaseColor"].outputs["Color"],bs.inputs["Base Color"])
    s=nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(images["Roughness"].outputs["Color"],s.inputs[0]);nt.links.new(s.outputs["Green"],bs.inputs["Roughness"])
    n=nt.nodes.new("ShaderNodeNormalMap");n.uv_map="UVMap"
    nt.links.new(images["Normal"].outputs["Color"],n.inputs["Color"]);nt.links.new(n.outputs[0],bs.inputs["Normal"])
    return m

def weave(c,n,m,t0=0.,t1=1.,W=12.50,H=.80,upper=0.):
    profile=rounded(-W,W,-H,H,min(.49,.68*H))
    R=len(profile);N=50
    v=[];f=[];uv=[]
    for i in range(N):
        t=t0+(t1-t0)*i/(N-1)
        P,X,Z=cross(t)
        v.extend(tuple(P+x*X+(h+upper)*Z) for x,h in profile)
    f.extend((tuple(range(R-1,-1,-1)),tuple(range((N-1)*R,N*R))))
    for i in range(N-1):
        for j in range(R):
            k=(j+1)%R;b=i*R
            f.append((b+j,b+k,b+k+R,b+j+R))
    for ff in f:
        uv.append([(.5+profile[j%R][0]/(2.*W),t0+1.73*(t1-t0)*(j//R)/(N-1)) for j in ff])
    o=part(c,n,(v,f,uv),m)
    for poly in o.data.polygons:poly.use_smooth=len(poly.vertices)==4
    return o

def loop(c,n,P,m):
    x,y,z=P
    v,f,uv=annulus(y,z,4.52,3.10,x-12.56,x+12.56,80)
    # Same edge-to-edge U mapping as the continuous flat band.
    p=[(s,d,b) for d,b,s in v]
    u=[[(.5+(p[i][0]-x)/25.12,.47+math.atan2(p[i][2]-z,p[i][1]-y)/math.tau) for i in ff] for ff in f]
    return part(c,n,(p,f,u),m,.21)

def stitches(c,n,m,interval):
    v=[];f=[];u=[]
    for t in interval:
        P,X,Z=cross(t)
        for a in (-9.5,9.5):
            rr=rounded(a-.26,a+.26,-.69,.69,.21)
            vv,ff,uu=blank(rr,flat(1.6),flat(2.09))
            x0,y0,z0=P;off=len(v)
            v.extend((x0+x,y0+y,z0+z) for x,y,z in vv)
            f.extend(tuple(j+off for j in l) for l in ff);u+=uu
    return part(c,n,(v,f,u),m,.10)

def anchors(c,n,XYZ,flip,bron,steel,dark):
    x,y,z=XYZ
    plane=.0 if not flip else 189.8
    y0,y1=(.22,4.05) if not flip else (plane-3.90,plane)
    tile=front(c,n+"_beveled_end_plate",rounded(x-22.,x+22.,z-19.6,z+19.6,7.7),y0,y1,bron,.57)
    for s,dd in ((-1.,"L"),(1.,"R")):
        h=x+s*16.1
        aperture=front(c,"Temporary_anchor_end_screw_lumen",circle(h,z,2.08,50),y0-1.,y1+1.,bron)
        punch(tile,aperture)
        c0,c1=(3.7,5.19) if not flip else (plane-4.93,plane-3.54)
        head=front(c,n+"_"+dd+"_flat_fastener_cap",circle(h,z,3.45,52),c0,c1,steel,.26)
        cut=front(c,"Temporary_stylised_screw_rebate",rounded(h-1.8,h+1.8,z-.41,z+.41,.27),
                  (c1-.51 if not flip else c0-.61),(c1+.61 if not flip else c0+.49),steel)
        punch(head,cut)
        d0,d1=(-12.4,4.3) if not flip else (plane-3.88,plane+12.6)
        front(c,n+"_"+dd+"_concealed_shank",circle(h,z,1.76,48),d0,d1,steel,.22)
        f0,f1=sorted((x+s*14.0,x+s*18.4))
        sy0=3.52 if not flip else plane-3.5
        pp=[(sy0,z-7.61),(sy0,z+9.42),(y,z+8.19),(y+(5.28 if not flip else -5.28),z+5.0),
            (y+(6.32 if not flip else -6.32),z-.12),(y+(4.87 if not flip else -4.87),z-5.83)]
        o=yz(c,n+"_"+dd+"_formed_pin_yoke",pp,f0,f1,bron,.55)
        h0=yz(c,"Temporary_transverse_pin_hole",circle(y,z,2.8,52),f0-1.,f1+1.,bron)
        punch(o,h0)
        f0,f1=sorted((x+s*18.13,x+s*20.2))
        cyl_x(c,n+"_"+dd+"_spun_pin_cap",f0,f1,y,z,4.19,steel,.31)
    cyl_x(c,n+"_transverse_bar",x-18.62,x+18.62,y,z,2.72,steel,.36)
    front(c,n+"_protective_gasket",rounded(x-21.,x+21.,z-18.,z+18.,7.),-.59 if not flip else 189.58,
          .38 if not flip else 190.26,dark,.25)

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True);ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H029 Nettle • wall-to-furniture woven restraint prop",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Purely visual-scale restraint model, no use, safety, installation or load claims."
    w=collection("01 Fixed wall anchor and shoulder bolt",c)
    h=collection("02 Furniture side end bracket",c)
    strap=collection("03 Flat webbing and stitched closed eyes",c)
    con=collection("04 Independent open adjustment plate",c)
    cloth=web_shader(cfg.out)
    bronze,_=mat("Smoked bronze • warmth at the bracket",.424,(.273,.190,.125),.57)
    steel,_=mat("Soft pewter • turned pivot metal",.363,(.379,.352,.290),.66)
    dark,_=mat("Roasted coffee • rear compression liner",.738,(.088,.069,.052))
    thread,_=mat("Amber flax • visible stitch tops",.704,(.435,.283,.146))
    anchors(w,"Wall",A,False,bronze,steel,dark);anchors(h,"Furniture",B,True,bronze,steel,dark)
    weave(strap,WEB,cloth)
    loop(strap,"Wall_closed_webbing_return_loop",A,cloth);loop(strap,"Furniture_closed_webbing_return_loop",B,cloth)
    weave(strap,"Wall_short_foldover_tail",cloth,.015,.228,12.30,.59,1.08)
    weave(strap,"Furniture_short_foldover_tail",cloth,.778,.987,12.30,.59,1.08)
    stitches(strap,"Wall_twin_rows_of_stitching",thread,[.062+.013*i for i in range(11)])
    stitches(strap,"Furniture_twin_rows_of_stitching",thread,[.807+.013*i for i in range(11)])
    rim=coat_rect(con,"Center_open_buckle_perimeter",-15.7,22.1,72.0,109.,67.86,74.25,bronze,r=5.95,ed=.83)
    cut=coat_rect(con,"Temporary_open_rectangular_buckle_well",-10.35,16.72,76.55,104.5,66.58,75.54,bronze,r=4.37,ed=.59)
    punch(rim,cut)
    cyl_x(con,"Bridge_crossbar_above_web",-10.7,16.92,91.2,74.49,2.02,steel,.27)
    coat_rect(con,"Rounded_appearance_only_thumb_lever",-5.6,13.1,87.8,99.5,75.51,79.82,bronze,r=3.58,ed=.66)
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

def bnd(o,i,fn):return 1000.*fn((o.matrix_world@v.co)[i] for v in o.data.vertices)

def clear(o,p,d,l):
    x=o.matrix_world.inverted()
    h,_,_,_=o.ray_cast(x@(Vector(p)*.001),(x.to_3x3()@Vector(d)).normalized(),distance=l*.001)
    return not h

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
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
                raise ValueError(f"{n}: open={bad}; volume={v}")
            rows.append((n,raw,bad,round(v,11)))
        finally:bm.free()
    yy=[]
    for t in (.10,.29,.50,.71,.90):
        x,y,z=p(t)
        r=ray(obs[WEB],(x,y,113.),(0,0,-1)).z
        if not .53<r-z<1.14:raise ValueError("physical woven web center line departs from pose")
        yy.append(round(r,3))
    for n,(x,y,z) in (("Wall",A),("Furniture",B)):
        w=obs[n+"_closed_webbing_return_loop"]
        close(bnd(w,0,max)-bnd(w,0,min),25.12,.12,"purposeful webbing width")
        if not clear(w,(x-29.,y,z),(1,0,0),58.):raise ValueError("constructed return loop has no true aperture")
        close(ray(obs[n+"_transverse_bar"],(x,y,z+11),(0,0,-1)).z-z,2.72,.08,"real mounting axle")
    plate=obs["Center_open_buckle_perimeter"]
    for x,y in ((-5.,81.),(11.,98.),(3.,89.)):
        if not clear(plate,(x,y,85.),(0,0,-1),25.):raise ValueError("buckle opening not modeled")
    b=[[min(bnd(o,i,min) for o in obs.values()) for i in range(3)],
        [max(bnd(o,i,max) for o in obs.values()) for i in range(3)]]
    return {"format":label,"passed":True,"parts":rows,"bounds_mm":b,"strap_sample_top_mm":yy,
            "scope":"Geometric sewn-strap and plate inspection only"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        ims=[i for i in bpy.data.images if i.name.startswith("H029 Web ")]
        if len(ims)!=3 or any(not i.packed_file or tuple(i.size)!=(2048,2048) for i in ims):
            raise ValueError("three packed 2K weave image maps expected")
        d["packed_maps"]=len(ims)
    else:
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));k,j=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or j!=b"JSON":raise ValueError("GLB header")
            q=json.loads(f.read(k))
        ims=q.get("images",[])
        if len(q.get("meshes",[]))!=EXPECTED or len(ims)<3 or any("bufferView" not in i for i in ims):
            raise ValueError("expected separate geometry and embedded maps")
        d["glb_embedded_maps"]=len(ims)
    print("H029 QA "+json.dumps(d),flush=True)

def stage(sc,name):
    c=collection("Photo only • deep timber and clay witness",sc.collection)
    stone,_=mat("Photo only • dark soft studio",.847,(.075,.052,.038))
    coat_rect(c,"Photo sample floor",-591.,591.,-640.,698.,-18.82,-14.3,stone,r=9.1,ed=1.09)
    if name=="hero":return
    plaster,_=mat("Photo only • burnt gray plaster wall",.816,(.105,.087,.075))
    wood,_=mat("Photo only • soot brown walnut offcut",.715,(.170,.103,.068))
    coat_rect(c,"Photo cropped wall witness",-96.,97.,-28.,-.73,1.6,137.,plaster,r=2.8,ed=.76)
    coat_rect(c,"Photo cropped furniture rear plane",-98.,100.,190.21,227.5,-16.,111.,wood,r=3.8,ed=1.23)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for d in p.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.75);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.78
    sc.world=bpy.data.worlds.new("Photo only • subtle soft ambient");sc.world.use_nodes=True
    b=sc.world.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.417,.452,.483,1.)
    b.inputs["Strength"].default_value=.33
    for pos,power,sz,col in (((-.178,.091,.221),12.9,.138,(1.,.921,.809)),
                              ((.204,.231,.177),8.4,.171,(1.,.973,.894)),
                              ((.124,-.136,.137),3.85,.141,(.886,.932,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(.003,.087,.071))
    if a.view=="hero":pos,focus,scale=(.269,.052,.202),(.008,.094,.073),.273
    elif a.view=="installed":pos,focus,scale=(.341,.093,.257),(.019,.094,.079),.323
    else:pos,focus,scale=(.137,.088,.149),(.002,.090,.073),.140
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.0005;aim(cam,focus)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
