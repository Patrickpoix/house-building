"""H022 • Umber, original sheathed-cable window restrictor visual model.

First-party form/feature references:
https://www.jackloc.com/products/pro-5-key-locking-restrictor/
https://prod.eraeverywhere.com/default/window-components/casement-windows/window-hinges-and-friction-stays/restrictors/safety-locking-restrictor/

A bowing covered cable, independent frame anchor and receiver, compression
boots and appearance-only control faces. Not a safety product design, mounting
instruction, fall-protection rating or locking-mechanism model.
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
from h004_house_number import annulus,circle,punch,upright
from h005_raincoat_valet import sweep

ID="H022"
REFS=("https://www.jackloc.com/products/pro-5-key-locking-restrictor/",
      "https://prod.eraeverywhere.com/default/window-components/casement-windows/window-hinges-and-friction-stays/restrictors/safety-locking-restrictor/")
H=(370.,-14.)
A=(-37.,13.,35.)
B=(82.,16.1,35.)
LENGTH=178.
OPEN=-13.0
CABLE=("Continuous_flexible_jacket","Fixed_tapered_strain_relief","Moving_tapered_strain_relief",
       "Fixed_end_crimp","Moving_end_crimp","Fixed_end_crimp_bands","Moving_end_crimp_bands")
MOVING=("Receiver_elastomer_backer", "Receiver_staggered_cast_base", "Receiver_L_low_shank",
        "Receiver_L_low_screw", "Receiver_L_high_shank", "Receiver_L_high_screw",
        "Receiver_R_low_shank", "Receiver_R_low_screw", "Receiver_R_high_shank",
        "Receiver_R_high_screw", "Shallow_receiver_arched_cap", "Receiving_mouth_bright_collar",
        "Receiving_mouth_shaded_inner_bush", "Decorative_control_recess_bezel", "Blind_tactile_control_disk",
        "Muted_control_thumb_marker")
EXPECTED=35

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
    if ed:finish_edges(o,ed,.48)
    return o

def face(c,n,points,y0,y1,m,ed=0.):
    return part(c,n,upright(blank(points,flat(-y1),flat(-y0))),m,ed)

def ring(c,n,x,z,r,k,y0,y1,m,ed=.22):
    return part(c,n,upright(annulus(x,z,r,k,-y1,-y0,64)),m,ed)

def screw(c,n,x,z,m,base):
    o=face(c,n,circle(x,z,2.86,56),base-.46,base+1.18,m,.32)
    f=face(c,"Temporary_fastener_drive",rounded(x-1.84,x+1.84,z-.42,z+.42,.34),base+.48,base+1.75,m)
    punch(o,f)
    return o

def case_loft(c,n,config,m):
    rings=[[(x,y,z) for x,z in rounded(x0,x1,z0,z1,r)]
           for y,x0,x1,z0,z1,r in config]
    return sweep(n,rings,c,m,False)

def body_pivot(a):
    t=math.radians(a);co,si=math.cos(t),math.sin(t)
    x,y,z=B;x-=H[0];y-=H[1]
    return (H[0]+co*x-si*y,H[1]+si*x+co*y,z)

def sash_matrix(deg):
    p=Vector((*H,0))* .001
    return Matrix.Translation(p)@Matrix.Rotation(math.radians(deg),4,"Z")@Matrix.Translation(-p)

def path(deg,count=65):
    # Double-precision solve; no use of float32 scene vectors before endpoints converge.
    p0=A;p3=body_pivot(deg);t=math.radians(deg);nx,ny=-math.sin(t),math.cos(t)
    def shape(h):
        p1=(A[0],A[1]+h,A[2]+.165*h)
        p2=(p3[0]+nx*h,p3[1]+ny*h,p3[2]+.165*h)
        def point(p):
            q=1.-p; j=(q*q*q,3.*q*q*p,3.*q*p*p,p*p*p);u=(p0,p1,p2,p3)
            return tuple(sum(j[i]*u[i][k] for i in range(4)) for k in range(3))
        return [point(i/(count-1)) for i in range(count)]
    def arc(q):return sum(math.dist(x,y) for x,y in zip(q[:-1],q[1:]))
    lo,hi=0.,155.
    if math.dist(p0,p3)>LENGTH or arc(shape(hi))<LENGTH:raise ValueError("photo pose beyond cable bow envelope")
    for _ in range(54):
        h=(lo+hi)/2
        if arc(shape(h))<LENGTH:lo=h
        else:hi=h
    pts=shape((lo+hi)*.5)
    if abs(arc(pts)-LENGTH)>.00001:raise ValueError("cable length mismatch")
    return pts

def boot_r(s):
    return 2.30+2.35*(1.-s)**1.16+.34*math.sin(math.tau*6.*s)**2

def carved(c,n,pts,rad,m):
    rows=[]
    for i,p0 in enumerate(pts):
        p=Vector(p0);lo=Vector(pts[max(0,i-1)]);hi=Vector(pts[min(len(pts)-1,i+1)])
        d=(hi-lo).normalized();Z0=Vector((0.,0.,1.))
        q=(Z0-d*d.dot(Z0)).normalized();w=d.cross(q)
        r=rad(i/(len(pts)-1))
        rows.append([tuple(p+r*(math.cos(math.tau*j/28)*q+math.sin(math.tau*j/28)*w))
                    for j in range(28)])
    return sweep(n,rows,c,m,True)

def span(pts,start,end,n):
    cumulative=[0.]
    for i in range(len(pts)-1):cumulative.append(cumulative[-1]+math.dist(pts[i],pts[i+1]))
    def lerp(d):
        for i,q in enumerate(cumulative[1:]):
            if q>=d or i==len(cumulative)-2:
                r=(d-cumulative[i])/(q-cumulative[i])
                return tuple(a+(b-a)*r for a,b in zip(pts[i],pts[i+1]))
    return [lerp(start+(end-start)*i/(n-1)) for i in range(n)]

def cables(c,deg,shell,boot,steel):
    p=path(deg)
    carved(c,CABLE[0],p,lambda t:2.03+.12*math.cos(math.tau*15.*t)**6,shell)
    for reverse,off in ((False,1),(True,2)):
        k=p[::-1] if reverse else p
        carved(c,CABLE[off],span(k,4.2,23.1,34),boot_r,boot)
        # Seam and crimp bands are aesthetic components only, not a lock or connection design.
        carved(c,CABLE[off+2],span(k,.15,7.4,14),lambda t:4.76+.31*math.sin(math.pi*t),steel)
        carved(c,CABLE[off+4],span(k,7.31,9.35,8),lambda t:4.60+.14*math.sin(math.pi*t),steel)

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True);ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H022 Umber • sheathed-cable window opening restrictor",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Original scale visual model; no safety mechanism modeling, fall protection, installation ratings, or strength claims."
    static=collection("01 Fixed window-frame anchor",c)
    sash=collection("02 Sash receiver and visual release housing",c)
    flex=collection("03 Flexible cable, boots and compression ends",c)
    bronze,_=mat("Honey ash bronze • cushion finished trim",.414,(.321,.245,.159),.55)
    coal,_=mat("Burnished charcoal • hard receiver base",.441,(.152,.124,.100),.45)
    jacket,_=mat("Coated dark cable • smoke graphite jacket",.534,(.099,.077,.065))
    boot,_=mat("Soft cocoa • moulded strain reliefs",.702,(.130,.095,.068))
    steel,_=mat("Satin nickel • cable ferrules and fasteners",.366,(.413,.391,.333),.67)
    ebony,_=mat("Ebony polymer • hidden dead plate seals",.717,(.065,.052,.044))
    handle,_=mat("Muted rust red • tactile control accent",.535,(.351,.166,.103),.23)
    for n,x0,x1,r in (("Anchor",-66.,-11.8,9.1),("Receiver",56.,121.5,10.1)):
        dst=static if n=="Anchor" else sash
        face(dst,n+"_elastomer_backer",rounded(x0+.5,x1-.5,7.51,58.0,r),-.71,1.18,ebony,.34)
        face(dst,n+"_staggered_cast_base",rounded(x0,x1,7.1,58.4,r),.47,6.25,coal,.87)
        for x,tag in ((x0+9.8,"L"),(x1-9.8,"R")):
            for z,side in ((17.,"low"),(50.6,"high")):
                face(dst,n+"_"+tag+"_"+side+"_shank",circle(x,z,1.67,44),-10.4,6.02,steel,.27)
                screw(dst,n+"_"+tag+"_"+side+"_screw",x,z,steel,6.16)
    x,py,z=A
    f=case_loft(static,"Low_anchor_arched_boss",[(5.7,-56.,-21.2,23.,47.,7.3),
         (8.2,-56.,-21.2,23.,47.,7.3),(12.,-53.,-23.4,24.9,45.8,7.1),
         (13.6,-48.,-26.,26.2,43.6,6.7)],bronze)
    cut=face(static,"Temporary_anchor_port",circle(x,z,4.39,64),7.2,14.21,bronze)
    punch(f,cut)
    ring(static,"Anchor_front_seal_ring",x,z,6.3,4.36,12.1,13.7,ebony)
    x,py,z=B
    shell=case_loft(sash,"Shallow_receiver_arched_cap",[(5.7,59.4,118.,22.4,46.7,8.4),
          (9.04,59.,118.4,22.1,47.2,8.8),(14.74,60.2,117.2,23.2,46.1,8.6),
          (16.5,63.9,114.1,24.88,44.25,7.8)],bronze)
    cut=face(sash,"Temporary_receiver_service_aperture",circle(x,z,4.41,64),10.2,17.9,coal)
    punch(shell,cut)
    ring(sash,"Receiving_mouth_bright_collar",x,z,6.35,4.30,15.43,17.58,steel,.29)
    ring(sash,"Receiving_mouth_shaded_inner_bush",x,z,4.42,3.70,11.3,15.8,coal,.19)
    # Exterior control disk only; an opaque recess deliberately has no lock internals.
    ring(sash,"Decorative_control_recess_bezel",102.0,34.9,6.41,5.14,15.88,17.67,coal,.26)
    face(sash,"Blind_tactile_control_disk",circle(102.,34.9,5.03,56),15.95,17.19,ebony,.26)
    face(sash,"Muted_control_thumb_marker",rounded(101.49,102.51,33.30,36.7,.46),
         17.12,17.34,handle,.10)
    cables(flex,0.,jacket,boot,steel)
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
            broken=sum(not e.is_manifold for e in bm.edges);vol=bm.calc_volume(signed=True)
            if broken or vol<=0 or not o.data.uv_layers or any(f.calc_area()<1.e-14 for f in bm.faces):
                raise ValueError(f"{n}: open={broken}; volume={vol}")
            rows.append((n,raw,broken,round(vol,11)))
        finally:bm.free()
    sheath=obs[CABLE[0]]
    for x,y,z in (A,B):
        # End caps exactly follow the nominal ports.
        close(ray(sheath,(x,y-5,z),(0,1,0)).y,y,.65,"sheathed cable seated near port")
    tests=[]
    for deg in (0.,OPEN):
        pts=path(deg)
        close(math.dist(pts[0],A),0.,1.e-5,"cable fixed end reference")
        close(math.dist(pts[-1],body_pivot(deg)),0.,1.e-5,"cable moving end reference")
        ll=sum(math.dist(x,y) for x,y in zip(pts[:-1],pts[1:]))
        close(ll,LENGTH,.0002,"unchanged cable length by pose")
        tests.append((deg,round(ll,4),rel3(pts[-1])))
    for n,pt,rad in (("Anchor_front_seal_ring",A,6.3),("Receiving_mouth_bright_collar",B,6.35)):
        a=bound(obs[n],0,max)-bound(obs[n],0,min)
        close(a,2.*rad,.16,"outer annular collar diameter")
    lo=[min(bound(o,i,min) for o in obs.values()) for i in range(3)]
    hi=[max(bound(o,i,max) for o in obs.values()) for i in range(3)]
    return {"format":label,"passed":True,"parts":rows,"bounds_mm":[lo,hi],
            "posed_cable_length_mm":tests,"scope":"Not a safety-mechanism, operating, strength, or compliance check"}

def rel3(q):return [round(x,4) for x in q]

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));k,j=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or j!=b"JSON":raise ValueError("GLB header")
            q=json.loads(f.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("materials",[]))!=7:
            raise ValueError("expected independent meshes and seven distinct materials")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("missing UV")
        d["glb_materials"]=len(q["materials"])
    print("H022 QA "+json.dumps(d),flush=True)

def pose(sc,deg):
    o={n:sc.objects[n] for n in CABLE}
    shades=[o[CABLE[i]].data.materials[0] for i in (0,1,3)]
    m=sash_matrix(deg)
    for n in MOVING:
        v=sc.objects[n];v.matrix_world=m@v.matrix_world
    c=collection("Photo only • deformed cable proxy",sc.collection)
    for n in CABLE:bpy.data.objects.remove(o[n],do_unlink=True)
    cables(c,deg,*shades)
    bpy.context.view_layer.update()

def timber(name,a,b):
    m,bs=mat(name,.705,tuple((x+y)/2. for x,y in zip(a,b)))
    nt=m.node_tree;N,L=nt.nodes,nt.links
    t=N.new("ShaderNodeTexCoord");v=N.new("ShaderNodeVectorMath");v.operation="MULTIPLY"
    v.inputs[1].default_value=(41.,28.,5.);L.new(t.outputs["Generated"],v.inputs[0])
    n=N.new("ShaderNodeTexNoise");n.inputs["Scale"].default_value=4.6;n.inputs["Detail"].default_value=2.7
    L.new(v.outputs[0],n.inputs["Vector"])
    r=N.new("ShaderNodeValToRGB");r.color_ramp.elements[0].position=.15
    r.color_ramp.elements[0].color=(*a,1.);r.color_ramp.elements[1].position=.9
    r.color_ramp.elements[1].color=(*b,1.)
    L.new(n.outputs["Fac"],r.inputs[0]);L.new(r.outputs[0],bs.inputs["Base Color"])
    return m

def stage(sc,angle):
    t=collection("Photo only • cutaway timber casement",sc.collection)
    frame=timber("Photo only • browned walnut jamb",(.036,.026,.021),(.071,.047,.035))
    leaf=timber("Photo only • clay smoke sash",(.059,.038,.025),(.122,.083,.055))
    shade,_=mat("Photo only • recess mortar",.872,(.048,.045,.039))
    coat_rect(t,"Photo frame section",-149.,-4.5,-49.,-.79,-87.,191.,frame,r=4.,ed=1.42)
    section=coat_rect(t,"Photo hinged sash section",1.3,366.,-37.,-.79,-58.5,139.,leaf,r=4.,ed=1.18)
    section.matrix_world=sash_matrix(angle)@section.matrix_world
    coat_rect(t,"Photo shaded gap backing",-199.,347.,-88.,-77.,-113.,212.,shade,r=5.,ed=1.45)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    deg=OPEN if a.view=="open" else 0.
    if deg:pose(sc,deg)
    stage(sc,deg)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        pr=bpy.context.preferences.addons["cycles"].preferences;pr.compute_device_type="OPTIX";pr.refresh_devices()
        if not any(v.type=="OPTIX" for v in pr.devices):raise RuntimeError("OptiX unavailable")
        for v in pr.devices:v.use=v.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.77);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.32
    sc.world=bpy.data.worlds.new("Photo only • dim outdoor bounce");sc.world.use_nodes=True
    b=sc.world.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.386,.440,.481,1.)
    b.inputs["Strength"].default_value=.36
    for pos,power,sz,col in (((-.118,.218,.194),20.,.101,(1.,.924,.824)),
                              ((.215,.199,.166),12.2,.123,(1.,.962,.886)),
                              ((.071,.176,-.070),7.9,.108,(.888,.935,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(.031,.024,.037))
    if a.view=="hero":pos,focus,scale=(.153,.352,.243),(.024,.028,.040),.253
    elif a.view=="open":pos,focus,scale=(.178,.305,.251),(.031,.063,.042),.260
    else:pos,focus,scale=(.174,.233,.161),(.082,.029,.036),.111
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.0008;aim(cam,focus)
    sc.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
