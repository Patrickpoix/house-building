"""H021 • Silt, removable window insect-screen panel.

First-party functional and scale references:
https://parts.andersenwindows.com/product/white-truscene-full-200-series-doublehung-window-insect-screen/01t2J000006Xb4mQAC
https://www.phifer.com/product/standard-fiberglass/
https://www.phifer.com/screening/diy/sizing/

Original warm graphite extrusion, true Y-separated fused screen strands,
continuous spline, four miter keys and independent retention hardware.
Geometric apertures only: no promise of insect protection, load or fit.
"""
import argparse
import json
import math
from pathlib import Path
import re
import struct
import sys

import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,finish_edges,mat,solid
from h002_boot_jack import blank,close,flat,ray,rounded
from h003_mailbox import coat_rect
from h004_house_number import circle,punch,upright

ID="H021"
REFS=("https://parts.andersenwindows.com/product/white-truscene-full-200-series-doublehung-window-insect-screen/01t2J000006Xb4mQAC",
      "https://www.phifer.com/product/standard-fiberglass/","https://www.phifer.com/screening/diy/sizing/")
X=300.
Z=840.
C=Z/2.
U=18.
DY=7.55
PX=1.48
PZ=1.42
R=.108
NX=384
NZ=566
FR=("Left_mitered_extrusion","Right_mitered_extrusion","Lower_mitered_extrusion","Upper_mitered_extrusion")
THREADS=("Lengthwise_fused_fibers","Crosswise_fused_fibers")
PROFILE=((0.,-6.1),(1.15,-7.15),(16.4,-7.15),(18.,-5.60),(18.,-.39),(15.,-.39),(15.,1.90),
         (13.45,1.90),(13.45,5.60),(14.45,6.45),(15.75,6.45),(15.75,4.09),(18.,4.09),
         (18.,6.50),(16.8,7.55),(1.25,7.55),(0.,6.25))
EXPECTED=31

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"]);p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True)
    p.add_argument("--format",choices=["blend","glb"],default="blend")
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
    o=solid(n,*vfu,m,c,(0.,0.))
    if ed:finish_edges(o,ed,.50)
    return o

def flat_face(c,n,points,y0,y1,m,ed=0.):
    return part(c,n,upright(blank(points,flat(-y1),flat(-y0))),m,ed)

def section(c,n,side,outline,m,margin,ed=0.):
    long=C if side<2 else X
    v,f,u=blank(outline,lambda q,y:-(long-q-margin),lambda q,y:long-q-margin)
    maps=(lambda q,y,t:(-X+q,y,C+t),lambda q,y,t:(X-q,y,C+t),
          lambda q,y,t:(t,y,q),lambda q,y,t:(t,y,Z-q))
    return part(c,n,([maps[side](*a) for a in v],f,u),m,ed)

def side_rail(c,n,side,m):
    o=section(c,n,side,PROFILE,m,.15,.24)
    slot=((1.64,-4.93),(2.43,-5.20),(10.43,-5.20),(10.88,-4.65),(10.88,4.70),
          (10.43,5.12),(2.38,5.12),(1.64,4.62))
    cut=section(c,"Temporary_hollow_box_bore",side,slot,m,-1.35)
    punch(o,cut)
    return o

def spline(c,m):
    r=rounded(-X+16.40,X-16.4,16.40,Z-16.40,4.4)
    # Full continuous elastomer strand, with UV continuity through four turns.
    o=[];faces=[];uv=[];ns=20
    for i,(x,z) in enumerate(r):
        a,b=r[i-1],r[(i+1)%len(r)]
        tx,tz=b[0]-a[0],b[1]-a[1];u=math.hypot(tx,tz);ox,oz=-tz/u,tx/u
        for j in range(ns):
            t=math.tau*j/ns
            o.append((x+1.46*ox*math.cos(t),2.19+1.47*math.sin(t),z+1.46*oz*math.cos(t)))
    for i in range(len(r)):
        q=(i+1)%len(r)
        for j in range(ns):
            k=(j+1)%ns
            faces.append((i*ns+j,i*ns+k,q*ns+k,q*ns+j))
            uv.append(((i/len(r),j/ns),(i/len(r),(j+1)/ns),((i+1)/len(r),(j+1)/ns),((i+1)/len(r),j/ns)))
    mesh=part(c,"One_piece_compression_spline", (o,faces,uv),m)
    for f in mesh.data.polygons:f.use_smooth=True
    return mesh

def bow(x,z):
    return .314*math.cos(math.pi*x/570.)*math.sin(math.pi*(z-16.)/808.)

def yarn(c,which,m):
    goes_up=which==0
    P=PX if goes_up else PZ
    N=NX if goes_up else NZ
    density=9;ns=8;v=[];f=[];u=[]
    for k in range(N):
        cur=(k-(N-1)/2.)*P
        rad=R*(.96+.11*(.5+.5*math.sin(k*2.279)))
        q=len(v)
        for s in range(density):
            t=s/(density-1)
            a,b=(cur,15.76+(Z-31.52)*t) if goes_up else (-X+15.77+(2.*X-31.54)*t,C+cur)
            dy=.912 if goes_up else 1.076
            y=dy+bow(a,b)
            for j in range(ns):
                si,co=math.sin(math.tau*j/ns),math.cos(math.tau*j/ns)
                v.append((a+rad*co if goes_up else a,y+rad*si,b if goes_up else b+rad*co))
        local=[tuple(q+i for i in range(ns-1,-1,-1)),
               tuple(q+(density-1)*ns+i for i in range(ns))]
        for s in range(density-1):
            for j in range(ns):
                i=(j+1)%ns;b=q+s*ns
                local.append((b+j,b+i,b+i+ns,b+j+ns))
        f.extend(local);u.extend([[(.5+v[j][0]/610.+(j-q)%ns*.000034,v[j][2]/845.) for j in p] for p in local])
    ob=part(c,THREADS[which],(v,f,u),m)
    for p in ob.data.polygons:p.use_smooth=len(p.vertices)==4
    return ob

def corner(c,n,sx,sz,m):
    pts=((2.45,2.5),(29.1,2.5),(29.1,8.5),(8.3,8.5),(8.3,30.),(2.45,30.))
    points=[(sx*(X-u),Z-z if sz>0 else z) for u,z in pts]
    return flat_face(c,n,points,-3.9,3.91,m,.52)

def tab(c,n,x,m):
    outer=rounded(x-10.6,x+10.6,21.8,52.1,7.35)
    o=flat_face(c,n,outer,8.0,10.65,m,.50)
    inner=rounded(x-6.79,x+6.79,32.30,45.6,4.99)
    cut=flat_face(c,"Temporary_finger_tab_hole",inner,7.1,11.4,m)
    punch(o,cut);return o

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True);ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H021 Silt • removable flyscreen frame",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Original hollow four-rail frame, spline, miter keys and fine separate strands with real openings. No insect, strength or window fit certification."
    rails=collection("01 Four hollow aluminum miter rails",c)
    mesh=collection("02 Continuous spline and tension screen fibers",c)
    mount=collection("03 Miter keys, spring tabs and retrieval pulls",c)
    alum,_=mat("Silky warm ash • satin powder-coated rails",.448,(.246,.234,.193),.35)
    dark,_=mat("Bitter cocoa rubber • replaceable spline",.651,(.111,.085,.063))
    glass1,_=mat("Smoked brown • vertical coated screen yarn",.636,(.109,.092,.071))
    glass2,_=mat("Muted brown • horizontal coated screen yarn",.634,(.135,.113,.080))
    spring,_=mat("Old nickel • spring strip and blind rivets",.397,(.314,.288,.207),.66)
    plastic,_=mat("Warm charcoal • pull tabs and inner keys",.598,(.121,.099,.073))
    for i,n in enumerate(FR):side_rail(rails,n,i,alum)
    for sx,xn in ((-1.,"L"),(1.,"R")):
        for sz,zn in ((-1.,"lower"),(1.,"upper")):
            corner(mount,xn+"_"+zn+"_concealed_miter_key",sx,sz,plastic)
    spline(mesh,dark)
    for i,m in enumerate((glass1,glass2)):yarn(mesh,i,m)
    for sx,n in ((-1.,"L"),(1.,"R")):
        x=sx*158.
        tab(mount,n+"_lift_loop",x,plastic)
        flat_face(mount,n+"_lift_hinge_protrusion",rounded(x-10.8,x+10.8,9.,25.,4.5),6.2,9.15,plastic,.39)
        for ix in (-6.4,6.4):
            flat_face(mount,n+"_lift_fastener_"+("a" if ix<0 else "b"),
                      circle(x+ix,13.67,1.96,40),8.6,9.35,spring,.19)
        for z,label in ((222.,"lower"),(617.,"upper")):
            p=sx*293.
            flat_face(mount,n+"_"+label+"_leaf_spring_root",rounded(p-3.64,p+3.64,z-8.2,z+7.0,2.3),
                       -8.08,-6.82,plastic,.25)
            # Curved retaining tongue set behind the front cloth. Flat base and thin bend.
            v,f,u=blank([(-8.,z-4.9),(-7.5,z+5.77),(-11.31,z+13.2),(-10.25,z+13.7),
                 (-6.46,z+6.06),(-6.82,z-5.03)],flat(p-2.62),flat(p+2.62))
            part(mount,n+"_"+label+"_curved_retention_leaf",([(x,y,w) for y,w,x in v],f,u),spring,.16)
            flat_face(mount,n+"_"+label+"_blind_mount_rivet",circle(p,z,1.8,38),-8.22,-7.50,spring,.14)
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(cfg.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(cfg.out/(ID+".glb")),export_format="GLB",export_extras=True,
                             export_materials="EXPORT")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def bound(o,i,fn):return 1.e3*fn((o.matrix_world@v.co)[i] for v in o.data.vertices)

def clear(o,p,d,l):
    iv=o.matrix_world.inverted()
    hit,_,_,_=o.ray_cast(iv@(Vector(p)*.001),(iv.to_3x3()@Vector(d)).normalized(),distance=l*.001)
    return not hit

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} parts, {EXPECTED} expected")
    rows=[];strand_count=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);v=bm.calc_volume(signed=True)
            if bad or not o.data.uv_layers or v<=0 or any(f.calc_area()<1.e-14 for f in bm.faces):
                raise ValueError(f"{n}: open={bad} volume={v}")
            if n in THREADS:
                k=(len(bm.verts)-len(bm.edges)+len(bm.faces))//2
                if k!=(NX if n==THREADS[0] else NZ):raise ValueError(f"{n}: disconnected strand count {k}")
                strand_count.append(k)
            rows.append((n,raw,bad,round(v,11)))
        finally:bm.free()
    left=obs[FR[0]];bottom=obs[FR[2]]
    if not clear(left,(-X+5.2,0.,856.),(0,0,-1),43.):
        raise ValueError("left rail missing its hollow extrusion bore")
    if not clear(bottom,(315.,0.,5.2),(-1,0,0),43.):
        raise ValueError("lower rail missing its hollow extrusion bore")
    for p,x in ((left,-X+4.),(obs[FR[1]],X-4.)):
        close(ray(p,(x,32.,360.),(0,-1,0)).y,7.55,.11,"rectilinear exposed border")
    v,h=[obs[n] for n in THREADS]
    close(ray(v,(PX/2.,9.,C),(0,-1,0)).x,PX*.5,.065,"fine vertical strand present")
    close(ray(h,(0.,9.,C+PZ/2.),(0,-1,0)).z,C+.5*PZ,.065,"fine horizontal strand present")
    for ux in (-13,-1,0,1,13):
        for uz in (-12,0,12):
            p=(ux*PX,11.,C+uz*PZ)
            if not (clear(v,p,(0,-1,0),21.) and clear(h,p,(0,-1,0),21.)):
                raise ValueError("nominal cloth opening must allow an actual geom ray")
    spline=obs["One_piece_compression_spline"]
    close(ray(spline,(X-16.4,9.,Z*.48),(0,-1,0)).y,3.66,.12,"pressed full-turn spline axis")
    lo=[min(bound(o,i,min) for o in obs.values()) for i in range(3)]
    hi=[max(bound(o,i,max) for o in obs.values()) for i in range(3)]
    return {"format":label,"passed":True,"parts":rows,"bounds_mm":[lo,hi],"axial_closed_fibers":strand_count,
            "screen_pitch_mm":[PX,PZ],"nominal_clear_samples":15,"scope":"Geometry only, no standards or fit claim"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));k,j=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or j!=b"JSON":raise ValueError("GLB header")
            q=json.loads(f.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("materials",[]))!=6:
            raise ValueError("actual separate meshes and six PBR materials expected")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("missing UV")
        d["glb_materials"]=len(q["materials"])
    print("H021 QA "+json.dumps(d),flush=True)

def window_stage(sc):
    c=collection("Photo only • smoke-brown deep window section",sc.collection)
    burl,bs=mat("Photo only • smoked sugar maple",.746,(.111,.071,.044))
    nt=burl.node_tree;N=nt.nodes;L=nt.links
    t=N.new("ShaderNodeTexCoord");scale=N.new("ShaderNodeVectorMath");scale.operation="MULTIPLY"
    scale.inputs[1].default_value=(58.,31.,4.3);L.new(t.outputs["Generated"],scale.inputs[0])
    n=N.new("ShaderNodeTexNoise");n.inputs["Scale"].default_value=4.1;L.new(scale.outputs[0],n.inputs["Vector"])
    r=N.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position=.17;r.color_ramp.elements[0].color=(.062,.036,.020,1.)
    r.color_ramp.elements[1].position=.87;r.color_ramp.elements[1].color=(.159,.104,.069,1.)
    L.new(n.outputs["Fac"],r.inputs[0]);L.new(r.outputs[0],bs.inputs["Base Color"])
    for x in (-1.,1.):
        x0,x1=sorted((x*301.,x*355.))
        coat_rect(c,"Photo dark wood jamb",x0,x1,-58.0,13.7,-39.,896.,burl,r=3.6,ed=1.8)
    coat_rect(c,"Photo deep timber sill",-355,355,-67.,27.,-40.,-.36,burl,r=6.8,ed=2.4)
    coat_rect(c,"Photo recessed head",-355,355,-59.,14.0,840.6,896.,burl,r=6.8,ed=1.8)
    dummy,_=mat("Photo only • side-lit plaster beyond screen",.88,(.186,.184,.151))
    coat_rect(c,"Photo smooth recess plane",-399.,399.,-157.,-139.,-91.,933.,dummy,r=16.4,ed=2.2)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    if a.view=="installed":window_stage(sc)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        pr=bpy.context.preferences.addons["cycles"].preferences;pr.compute_device_type="OPTIX";pr.refresh_devices()
        if not any(d.type=="OPTIX" for d in pr.devices):raise RuntimeError("OptiX unavailable")
        for d in pr.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.81);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.17
    stage=collection("Photo only • warm gray studio",sc.collection)
    studio,_=mat("Photo only • subtle dark-gray stone",.829,(.089,.085,.072))
    if a.view!="installed":
        coat_rect(stage,"Photo background plane",-1500.,1500.,-293.,-284.,-260.,1410.,studio,r=12.,ed=1.)
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.04015 if a.view=="installed" else -.00004))
    bpy.context.object.data.materials.append(studio)
    sc.world=bpy.data.worlds.new("Photo only • dim diffuse ambient");sc.world.use_nodes=True
    q=sc.world.node_tree.nodes["Background"];q.inputs["Color"].default_value=(.426,.463,.512,1.)
    q.inputs["Strength"].default_value=.39
    for pos,power,sz,col in (((-.59,.92,1.26),180.,.63,(1.,.924,.831)),
                              ((.80,.55,1.04),155.,.77,(1.,.963,.891)),
                              ((.27,-.16,1.22),132.,.52,(.884,.934,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(0.,0.,.42))
    if a.view=="hero":pos,focus,scale=(.79,1.67,1.06),(0.,0.,.407),1.164
    elif a.view=="installed":pos,focus,scale=(.625,1.66,.935),(0.,.005,.435),1.256
    else:pos,focus,scale=(.495,.625,.340),(.214,.004,.094),.220
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.001;aim(cam,focus)
    sc.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
