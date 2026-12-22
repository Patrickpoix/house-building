"""H020 • Ember, original inside-door chain guard scale prop.

First-party functional layout references:
https://www.abus.com/int/Consumer/Door-security/Door-chain-guards/SK66
https://www.national-hardware.com/p/1926-chain-door-guards

Separate fixed jamb lug, recessed face track, movable head and twelve
interlaced closed links. Stage uses a nominal closed/open pair only, not a
physical load, resistance, interference or security test.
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
from mathutils import Matrix,Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,finish_edges,mat,solid
from h002_boot_jack import blank,close,flat,ray,rounded
from h003_mailbox import coat_rect
from h004_house_number import circle,punch,upright

ID="H020"
REFS=("https://www.abus.com/int/Consumer/Door-security/Door-chain-guards/SK66",
      "https://www.national-hardware.com/p/1926-chain-door-guards")
ANCHOR=(-35.,14.50,0.)
SLIDE=(80.,14.50,0.)
HINGE=(557.,-13.)
N=12
PITCH=12.4
OPEN=-10.6
ANCHOR_EYE=(-32.,14.50,-1.)
SLIDER_EYE=(79.,14.50,-2.)
FIXED_EYE_PARAMS=(5.8,5.0)
SLIDER_EYE_PARAMS=(4.6,4.5)
CHAIN=tuple(f"Closed_welded_link_{i:02}" for i in range(1,N+1))
DOORPARTS=("Guide_rear_gasket", "Guide_full_depth_back", "Guide_forming_spacer",
           "Raised_bronze_slot_face", "L_front_guide_screw", "L_guide_screw_engine_pin",
           "R_front_guide_screw", "R_guide_screw_engine_pin", "Sliding_lower_recessed_flange",
           "Sliding_throat", "Sliding_front_button", "Sliding_button_closed_attachment_eye")
EXPECTED=32

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"]);p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True)
    p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail","open"],default="hero")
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
    if ed:finish_edges(o,ed,.49)
    return o

def front(c,n,points,y0,y1,m,ed=0.):
    return part(c,n,upright(blank(points,flat(-y1),flat(-y0))),m,ed)

def rz(p,deg):
    a=math.radians(deg);co,si=math.cos(a),math.sin(a)
    x,y,z=p;x-=HINGE[0];y-=HINGE[1]
    return (HINGE[0]+co*x-si*y,HINGE[1]+si*x+co*y,z)

def linkage(deg):
    # Blender's mathutils vectors are float32: solve the equal-pitch chain in
    # Python float64 and convert only the final world-space coordinates.
    A=ANCHOR;B=rz(SLIDE,deg)
    dx=B[0]-A[0];dy=B[1]-A[1]
    d=math.hypot(dx,dy)
    if not d<(N+1)*PITCH:raise ValueError("nominal stage exceeds articulated reach")
    ux,uy=dx/d,dy/d
    def bend(k,a):return (2.*k/N-1.)*a
    lo,hi=0.,1.92
    for _ in range(58):
        q=(lo+hi)/2.
        length=PITCH*sum(math.cos(bend(k,q)) for k in range(N+1))
        if length>d:lo=q
        else:hi=q
    pp=[A]
    for k in range(N+1):
        a=bend(k,(lo+hi)/2.)
        h=PITCH*math.cos(a);dz=PITCH*math.sin(a)
        x,y,z=pp[-1]
        pp.append((x+h*ux,y+h*uy,z+dz))
    if math.dist(pp[-1],B)>1.e-7:raise ValueError("polyline does not connect endpoints")
    return [Vector(p) for p in pp[:-1]+[B]]

def frame(pts,i):
    x=(pts[i+1]-pts[i-1]).normalized()
    basis=Vector((0.,0.,1.)) if i%2 else Vector((0.,1.,0.))
    y=(basis-x*x.dot(basis)).normalized();z=x.cross(y)
    return (x,y,z)

def eye_basis(tilt):
    rad=math.radians(tilt)
    q=Vector((-math.sin(rad),math.cos(rad),0.))
    up=Vector((0.,0.,1.))
    return q,up,q.cross(up)

def topology_passes(p,f,q,g,l1,s1,l2=8.7,s2=3.85):
    # A neighboring centerline passes once through the span of each modeled oval.
    poly=[q+l2*math.cos(math.tau*j/96)*g[0]+s2*math.sin(math.tau*j/96)*g[1]-p for j in range(96)]
    k=0
    for a,b in zip(poly,poly[1:]+poly[:1]):
        h=a.dot(f[2]);i=b.dot(f[2])
        if (h<0)!=(i<0):
            cross=a+(b-a)*(h/(h-i))
            if (cross.dot(f[0])/l1)**2+(cross.dot(f[1])/s1)**2<1.:k+=1
    return k==1

def toroidal(L,s,rad,c,n,m,P=None,bases=None):
    """Rounded continuous welded-oval visual geometry; connecting lobes are not filled."""
    K=64;Q=16;v=[];f=[];uv=[]
    # Shape with a slightly long center portion while staying smooth at all junctions.
    for i in range(K):
        t=math.tau*i/K;co,si=math.cos(t),math.sin(t)
        xx=L*co;yy=s*si
        dx=-L*si;dy=s*co;l=math.hypot(dx,dy);orn=(dy/l,-dx/l)
        for j in range(Q):
            w=math.tau*j/Q
            u=xx+rad*math.cos(w)*orn[0]
            q=yy+rad*math.cos(w)*orn[1]
            d=rad*math.sin(w)
            pos=(u,q,d) if P is None else tuple(P+u*bases[0]+q*bases[1]+d*bases[2])
            v.append(pos)
    for i in range(K):
        k=(i+1)%K
        for j in range(Q):
            h=(j+1)%Q
            f.append((i*Q+j,i*Q+h,k*Q+h,k*Q+j))
            uv.append(((i/K,j/Q),(i/K,(j+1)/Q),((i+1)/K,(j+1)/Q),((i+1)/K,j/Q)))
    o=part(c,n,(v,f,uv),m)
    for p in o.data.polygons:p.use_smooth=True
    return o

def groove():
    """Contiguous opening on the front of the decorative hollow guide."""
    left=77.9;port=149.5;mouth=2.85;R=5.65
    t=math.pi-math.asin(mouth/R)
    p=[(left+mouth*math.cos(math.pi/2+math.pi*i/24.),
        mouth*math.sin(math.pi/2+math.pi*i/24.)) for i in range(25)]
    p.extend((port+R*math.cos(-t+2.*t*i/34.),R*math.sin(-t+2.*t*i/34.)) for i in range(35))
    return p

def screw(c,n,x,z,y0,y1,m):
    h=front(c,n,circle(x,z,2.8,42),y0,y1,m,.22)
    chip=front(c,"Temporary_screw_drive",rounded(x-1.51,x+1.51,z-.40,z+.40,.31),
               y1-.57,y1+.65,m)
    punch(h,chip)
    return h

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True);ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H020 Ember • interior chain restraint",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Original scale household geometry: keyed-looking hollow slide and separately modeled steel links. Geometric closed and ajar poses only; no mechanical, load or security performance."
    jamb=collection("01 Fixed jamb lug and fasteners",c)
    door=collection("02 Door-face hollow slide and head",c)
    chain=collection("03 Twelve continuous interlaced links",c)
    bronze,_=mat("Burnished chestnut bronze • shaped faceplates",.423,(.358,.243,.157),.59)
    dark,_=mat("Dim umber • charcoal isolating liners",.586,(.112,.083,.066),.12)
    silver,_=mat("Warm stainless • rounded chain and pin",.377,(.406,.407,.370),.65)
    shadow,_=mat("Bead-blasted graphite • recessed fittings",.433,(.128,.113,.096),.53)
    front(jamb,"Wall_lug_lower_gasket",rounded(-54.2,-17.0,-18.4,18.4,7.6),-.53,1.55,dark,.28)
    front(jamb,"Fixed_wide_jamb_plate",rounded(-55.,-16.,-19.7,19.7,9.1),.30,5.1,bronze,.89)
    for zo,n in ((-12.1,"lower"),(12.1,"upper")):
        screw(jamb,"Jamb_"+n+"_head",-35.,zo,4.63,5.86,shadow)
        front(jamb,"Jamb_"+n+"_short_shank",circle(-35.,zo,1.53,36),-10.0,4.85,silver,.22)
    front(jamb,"Jamb_anchor_pendant_block",rounded(-46.,-25.,-6.1,6.1,4.0),4.4,9.40,bronze,.71)
    # Forged transverse anchor eye; overlap with the lug is localized to its rear, not its opening.
    toroidal(*FIXED_EYE_PARAMS,1.69,jamb,"Anchor_folded_closed_eye",silver,Vector(ANCHOR_EYE),eye_basis(-28.))
    front(door,"Guide_rear_gasket",rounded(55.9,175.3,-14.0,14.0,9.),-.50,1.26,dark,.27)
    front(door,"Guide_full_depth_back",rounded(55.2,176.,-15.25,15.25,10.05),.34,1.96,bronze,.51)
    rim=front(door,"Guide_forming_spacer",rounded(55.4,175.8,-15.1,15.1,9.85),1.92,5.58,shadow,.37)
    cut=front(door,"Temporary_nested_track_well",rounded(67.1,162.0,-8.45,8.45,6.2),1.50,6.20,shadow)
    punch(rim,cut)
    hot=front(door,"Raised_bronze_slot_face",rounded(55.1,176.2,-15.5,15.5,10.2),5.53,9.0,bronze,.65)
    cut=front(door,"Temporary_visual_track",groove(),4.9,9.65,shadow)
    punch(hot,cut)
    for x,n in ((63.5,"L"),(168.0,"R")):
        screw(door,n+"_front_guide_screw",x,0.,8.64,9.72,shadow)
        front(door,n+"_guide_screw_engine_pin",circle(x,0.,1.55,36),-10.,8.9,silver,.22)
    front(door,"Sliding_lower_recessed_flange",circle(80.,0.,4.88,52),2.76,5.32,silver,.33)
    front(door,"Sliding_throat",circle(80.,0.,2.28,52),5.02,10.15,shadow,.29)
    front(door,"Sliding_front_button",circle(80.,0.,4.54,52),9.36,11.77,silver,.36)
    toroidal(*SLIDER_EYE_PARAMS,1.26,door,"Sliding_button_closed_attachment_eye",silver,Vector(SLIDER_EYE),eye_basis(-18.))
    pp=linkage(0.)
    for i,n in enumerate(CHAIN,1):
        toroidal(8.70,3.85,1.28,chain,n,silver,pp[i],frame(pp,i))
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

def bmat(x,y,z):
    return Matrix(((x.x,y.x,z.x,0.),(x.y,y.y,z.y,0.),(x.z,y.z,z.z,0.),(0.,0.,0.,1.)))

def door_m(deg):
    p=Vector((*HINGE,0.))*.001
    return Matrix.Translation(p)@Matrix.Rotation(math.radians(deg),4,"Z")@Matrix.Translation(-p)

def pose(deg):
    dm=door_m(deg);sc=bpy.context.scene
    for n in DOORPARTS:
        o=sc.objects[n];o.matrix_world=dm@o.matrix_world
    p0=linkage(0.);p1=linkage(deg)
    for i,n in enumerate(CHAIN,1):
        o=sc.objects[n]
        m=Matrix.Translation(p1[i]*.001)@bmat(*frame(p1,i))@bmat(*frame(p0,i)).transposed()@Matrix.Translation(-p0[i]*.001)
        o.matrix_world=m@o.matrix_world
    bpy.context.view_layer.update()

def bnd(o,i,fn):return 1000.*fn((o.matrix_world@v.co)[i] for v in o.data.vertices)

def mean(o):
    # Ignore duplicated export seam vertices when recovering the link center.
    pp={tuple(round(x,7) for x in v.co):o.matrix_world@v.co for v in o.data.vertices}
    return 1000.*sum(pp.values(),Vector((0.,0.,0.)))/len(pp)

def clear(o,p,vec,d):
    iv=o.matrix_world.inverted()
    h,_,_,_=o.ray_cast(iv@(Vector(p)*.001),(iv.to_3x3()@Vector(vec)).normalized(),distance=d*.001)
    return not h

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"expected {EXPECTED} meshes, got {len(obs)}")
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            seams=sum(not e.is_manifold for e in bm.edges)
            if seams and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            errors=sum(not e.is_manifold for e in bm.edges);vol=bm.calc_volume(signed=True)
            if errors or not o.data.uv_layers or vol<=0 or any(f.calc_area()<1.e-14 for f in bm.faces):
                raise ValueError(f"{n}: open={errors}, volume={vol}")
            if n in CHAIN and len(bm.verts)-len(bm.edges)+len(bm.faces)!=0:
                raise ValueError(f"{n} is not a closed tubular chain link")
            rows.append((n,seams,errors,round(vol,11)))
        finally:bm.free()
    slot=obs["Raised_bronze_slot_face"]
    for x in (80.,95.,118.,142.,151.):
        if not clear(slot,(x,2.2,0.),(0,1,0),10.):
            raise ValueError("guide throat is not an actual through slot")
        close(ray(slot,(x,14.,7.4),(0,-1,0)).y,9.,.09,"recessed track surface")
    before={n:obs[n].matrix_world.copy() for n in DOORPARTS+CHAIN}
    tests=[]
    try:
        for deg in (0.,OPEN):
            for n,m in before.items():obs[n].matrix_world=m
            pose(deg)
            pts=[Vector(ANCHOR)]+[mean(obs[n]) for n in CHAIN]+[Vector(rz(SLIDE,deg))]
            for p,q in zip(pts[:-1],pts[1:]):
                close((q-p).length,PITCH,.16,"fixed link pitch")
            hits=[topology_passes(pts[i],frame(pts,i),pts[i+1],frame(pts,i+1),8.7,3.85)
                  for i in range(1,N)]
            hits += [topology_passes(Vector(ANCHOR_EYE),eye_basis(-28.),pts[1],frame(pts,1),*FIXED_EYE_PARAMS),
                     topology_passes(Vector(rz(SLIDER_EYE,deg)),eye_basis(-18.+deg),pts[N],
                                     frame(pts,N),*SLIDER_EYE_PARAMS)]
            if not all(hits):raise ValueError("chain closure does not interlace at every modeled joint")
            sag=-min(k.z for k in pts)
            if (deg==0. and sag<30.) or (deg!=0. and sag>32.):raise ValueError("opened chain still hangs too loosely")
            tests.append({"angle_deg":deg,"link_pitch_mm":PITCH,"link_centers_sag_mm":round(sag,2),"interlaced_pairs":sum(hits)})
    finally:
        for n,m in before.items():obs[n].matrix_world=m
        bpy.context.view_layer.update()
    bounds=[[min(bnd(o,i,min) for o in obs.values()) for i in range(3)],
            [max(bnd(o,i,max) for o in obs.values()) for i in range(3)]]
    return {"format":label,"passed":True,"parts":rows,"bounds_mm":bounds,
            "closed_chain_links":N,"pose_samples":tests,"scope":"Geometric checks only, no security or load rating"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));k,j=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or j!=b"JSON":raise ValueError("GLB header")
            q=json.loads(f.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("materials",[]))!=4:
            raise ValueError("editable meshes and four distinct materials expected")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("UV not exported")
        d["glb_materials"]=len(q["materials"])
    print("H020 QA "+json.dumps(d),flush=True)

def wood(name,low,high):
    m,bs=mat(name,.742,tuple((x+y)*.5 for x,y in zip(low,high)))
    nt=m.node_tree;N=nt.nodes;L=nt.links
    tc=N.new("ShaderNodeTexCoord");v=N.new("ShaderNodeVectorMath");v.operation="MULTIPLY"
    v.inputs[1].default_value=(71.,29.,4.);L.new(tc.outputs["Generated"],v.inputs[0])
    q=N.new("ShaderNodeTexNoise");q.inputs["Scale"].default_value=4.87
    q.inputs["Detail"].default_value=2.34;L.new(v.outputs[0],q.inputs["Vector"])
    r=N.new("ShaderNodeValToRGB");r.color_ramp.elements[0].position=.15
    r.color_ramp.elements[0].color=(*low,1.);r.color_ramp.elements[1].position=.89
    r.color_ramp.elements[1].color=(*high,1.)
    L.new(q.outputs["Fac"],r.inputs[0]);L.new(r.outputs[0],bs.inputs["Base Color"])
    return m

def stage(sc,d):
    c=collection("Photo only • ebonized ash jamb and cropped chestnut door",sc.collection)
    f=wood("Photo only • espresso-black ash",(.028,.023,.018),(.063,.051,.037))
    m=wood("Photo only • dark clay chestnut",(.058,.033,.023),(.119,.073,.048))
    coat_rect(c,"Photo stationary jamb",-153.,-7.,-43.,-.71,-180.,156.,f,r=2.8,ed=.84)
    o=coat_rect(c,"Photo hinged door leaf",1.25,556.,-40.,-.71,-180.,156.,m,r=3.55,ed=.89)
    o.matrix_world=door_m(d)@o.matrix_world
    backing,_=mat("Photo only • shadow behind reveal",.82,(.031,.033,.027))
    coat_rect(c,"Photo negative gap background",-242.,356.,-116.,-104.,-217.,220.,backing,r=5.,ed=.8)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    d=OPEN if a.view=="open" else 0.
    if d:pose(d)
    stage(sc,d)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        pr=bpy.context.preferences.addons["cycles"].preferences;pr.compute_device_type="OPTIX";pr.refresh_devices()
        if not any(k.type=="OPTIX" for k in pr.devices):raise RuntimeError("OptiX unavailable")
        for k in pr.devices:k.use=k.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.70);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.30
    sc.world=bpy.data.worlds.new("Photo only • near-dark ambient");sc.world.use_nodes=True
    k=sc.world.node_tree.nodes["Background"];k.inputs["Color"].default_value=(.410,.466,.499,1.)
    k.inputs["Strength"].default_value=.32
    for pos,power,sz,col in (((-.109,.193,.181),22.,.112,(1.,.915,.811)),
                              ((.280,.248,.126),13.5,.12,(1.,.963,.878)),
                              ((.073,.212,-.129),7.4,.109,(.892,.943,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(.058,.024,-.013))
    if a.view=="hero":pos,focus,scale=(.145,.414,.155),(.056,.010,-.016),.296
    elif a.view=="open":pos,focus,scale=(.191,.357,.235),(.060,.057,-.016),.290
    else:pos,focus,scale=(.208,.314,.113),(.105,.017,-.015),.190
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.0005;aim(cam,focus)
    sc.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
