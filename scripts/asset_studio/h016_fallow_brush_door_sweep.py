"""H016 • Fallow, replaceable brush door-bottom sweep.

First-party references for replaceable nylon strip and slotted face fixings:
https://raven.com.au/professional/door-bottom-sweep-seals/rp2a
https://www.ngp.com/product-detail/?productId=990

Original warm anodized cover, continuous extruded C channel, separate crimp
strip with closed fiber geometry, and lift-off end clip. A scale prop only:
no claim for air, smoke, fire, water or real-world door certification.
"""
import argparse
import json
import math
from pathlib import Path
import random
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

ID="H016"
REFS=("https://raven.com.au/professional/door-bottom-sweep-seals/rp2a",
      "https://www.ngp.com/product-detail/?productId=990")
HALF=422.
CASES=("Main_through_channel","Curved_snap_fascia")
BRUSH="Replaceable_crimped_brush_spine"
FIBERS=("Nylon_fiber_row_1","Nylon_fiber_row_2","Nylon_fiber_row_3","Nylon_fiber_row_4")
CAP="R_release_end_clip"
RAIL=((0.,14.3),(0.,41.9),(1.15,43.),(5.25,43.),(5.25,40.4),(2.06,40.4),
      (2.06,22.),(12.20,22.),(13.20,21.),(13.20,14.3),(8.90,14.3),(8.90,16.10),
      (10.75,16.10),(10.75,19.55),(3.40,19.55),(3.40,16.10),(5.25,16.10),
      (5.25,14.30))
FASCIA=((3.9,42.97),(7.25,43.1),(9.82,42.35),(11.75,40.88),(12.80,38.79),
        (13.42,36.59),(13.42,23.45),(12.88,21.92),(11.30,21.35),(9.45,21.35),
        (9.45,23.64),(11.18,23.64),(11.47,24.15),(11.47,36.45),(10.97,38.26),
        (10.20,39.61),(8.69,40.62),(7.12,41.10),(5.14,41.1),(5.14,40.30),(3.90,40.30))
CRIMP=((3.82,16.5),(3.82,18.2),(4.46,18.87),(9.95,18.87),(10.33,18.23),
       (10.33,16.5),(8.02,16.5),(8.02,17.17),(6.13,17.17),(6.13,16.5))
CAPSHAPE=((-.2,14.95),(-.2,41.6),(1.5,43.25),(6.8,43.25),(9.7,42.64),
          (12.12,41.24),(13.55,39.0),(14.3,36.2),(14.30,16.9),(12.81,14.21),
          (9.02,14.21),(8.78,15.60),(5.30,15.60),(4.98,14.21),(1.4,14.21))
SCREW_X=(-345.,-174.,0.,174.,345.)
SHIFT=108.
STRANDS=620
DOOR_BOTTOM=17.3

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"])
    p.add_argument("revision");p.add_argument("--project-root",required=True,type=Path)
    p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail","service","installed"],default="hero")
    p.add_argument("--device",choices=["OPTIX","CPU"],default="OPTIX")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        p.error("revision rNN/rNNN, size 320–3000, samples 4–256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():p.error("expected project checkout")
    a.asset=root/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        p.error("output must remain in local asset folder")
    return a

def part(c,n,vfu,m,ed=0.):
    o=solid(n,*vfu,m,c,(0.,0.))
    if ed:finish_edges(o,ed,.51)
    return o

def yz(c,n,yz,x0,x1,m,ed=0.):
    v,f,u=blank(yz,flat(x0),flat(x1))
    return part(c,n,([(d,y,z) for y,z,d in v],f,u),m,ed)

def xz(c,n,xz,y0,y1,m,ed=0.):
    return part(c,n,upright(blank(xz,flat(-y1),flat(-y0))),m,ed)

def broom(c,idx,m):
    """Each of four independently editable rows: 620 full, closed fibers."""
    rng=random.Random(16019+idx*711)
    sides=6;segments=5
    verts=[];faces=[];uv=[]
    for j in range(STRANDS):
        x=-415.+(j+(idx+.37)/4.)*830./STRANDS
        x+=rng.uniform(-.18,.18)
        ymin=5.89+.78*idx
        y=ymin+rng.uniform(-.13,.13)
        curl=rng.uniform(-.52,.53)
        lean=(idx-1.5)*.38+rng.uniform(-.16,.25)
        tip=rng.uniform(.19,.52)+.14*(.5+.5*math.sin(3.97*j))
        rad=rng.uniform(.128,.179)
        k=len(verts)
        for t in (0.,.23,.52,.79,1.):
            xx=x+curl*t*t
            yy=y+lean*t**1.42
            zz=17.47+(tip-17.47)*t
            r=rad*(1.-.17*t)
            verts.extend((xx+r*math.cos(math.tau*s/sides),
                          yy+r*math.sin(math.tau*s/sides),zz) for s in range(sides))
        loc=[tuple(k+i for i in range(sides-1,-1,-1)),
             tuple(k+(segments-1)*sides+i for i in range(sides))]
        for i in range(segments-1):
            b=k+i*sides
            for s in range(sides):
                ns=(s+1)%sides
                loc.append((b+s,b+ns,b+ns+sides,b+s+sides))
        faces.extend(loc)
        for f in loc:
            uv.append([(.5+verts[i][0]/850.+(i-k)%sides*.000041,
                        verts[i][2]/43.) for i in f])
    o=part(c,FIBERS[idx],(verts,faces,uv),m)
    for f in o.data.polygons:f.use_smooth=len(f.vertices)==4
    return o

def phillips_head(c,k,x,m):
    # Continuous turning, with actual cross recess: intersect cutter with the metal face.
    n=f"Screw_{k}_recessed_countersunk_head"
    rings=[]
    for rr,y in ((1.32,1.10),(2.42,1.85),(3.18,3.0),(3.17,3.38),(2.55,3.74)):
        rings.append([(x+a,y,33.+b) for a,b in circle(0.,0.,rr,48)])
    v=[p for row in rings for p in row]
    f=[tuple(range(47,-1,-1)),tuple(range(192,240))]
    for i in range(4):
        for s in range(48):
            b=i*48;j=(s+1)%48
            f.append((b+s,b+j,b+j+48,b+s+48))
    uv=[[(.5+(v[i][0]-x)/12.,.5+(v[i][2]-33.)/12.) for i in ff] for ff in f]
    h=part(c,n,(v,f,uv),m,.16)
    a0=.42;a1=1.76
    cross=[(-a0,a1),(a0,a1),(a0,a0),(a1,a0),(a1,-a0),(a0,-a0),
           (a0,-a1),(-a0,-a1),(-a0,-a0),(-a1,-a0),(-a1,a0),(-a0,a0)]
    p=xz(c,"Temporary_screw_slot",[(x+q,33.+z) for q,z in cross],2.82,5.,m)
    punch(h,p)
    return h

def core(c,k,x,m):
    """Rounded-crest helical thread on a sealed independent fastener mesh."""
    v=[];f=[];u=[]
    n=120;steps=56
    for i in range(n+1):
        y=-13.6+15.15*i/n
        q=min(1.,.34+1.32*i/n)
        for j in range(steps):
            theta=math.tau*j/steps
            phase=(i/n*7.6-j/steps)%1.
            crest=.34*max(0.,1.-abs(phase-.5)*5.0)
            rr=q*(1.29+crest)
            v.append((x+rr*math.cos(theta),y,33.+rr*math.sin(theta)))
    f=[tuple(range(steps-1,-1,-1)),tuple(range(n*steps,(n+1)*steps))]
    for i in range(n):
        for j in range(steps):
            j1=(j+1)%steps;b=i*steps
            f.append((b+j,b+j1,b+j1+steps,b+j+steps))
    u=[[(.5+(v[j][0]-x)/10.,(v[j][1]+13.6)/16.) for j in ff] for ff in f]
    ob=part(c,f"Screw_{k}_core_and_thread",(v,f,u),m)
    for p in ob.data.polygons:p.use_smooth=len(p.vertices)==4
    return ob

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);ig=a.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H016 Fallow • sliding brush door-bottom sweep",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Door-face mounting, longitudinal replacement brush, true slotted carrier with hidden screws. Model for visual use only. No environmental, fire, drag or sealing certification."
    chassis=collection("01 Longitudinal channel, cover and end clips",c)
    insert=collection("02 Replaceable ferrule and four rows of nylon",c)
    hardware=collection("03 Five slotted height-adjustment fasteners",c)
    bronze,_=mat("Biscuit bronze • soft anodized fascia",.407,(.439,.299,.190),.63)
    metal,_=mat("Smoked nickel • hidden aluminum extrusion",.421,(.256,.236,.200),.57)
    collar,_=mat("Walnut black • moulded end clips",.563,(.115,.087,.067))
    base,_=mat("Dark bronze • crimp shell",.396,(.191,.154,.112),.64)
    dark,_=mat("Heather umber • warm nylon rows",.699,(.107,.078,.058))
    mid,_=mat("Grain brown • interleaved nylon rows",.701,(.154,.115,.081))
    ni,_=mat("Fine nickel steel • hidden fasteners",.364,(.409,.402,.374),.73)
    elast,_=mat("Olive charcoal • compression backing tape",.704,(.088,.081,.063))
    rail=yz(chassis,CASES[0],RAIL,-HALF,HALF,metal,.19)
    yz(chassis,CASES[1],FASCIA,-421.7,421.7,bronze,.21)
    for sg,n in ((-1.,"L"),(1.,"R")):
        a0,b0=sorted((sg*421.55,sg*424.25))
        yz(chassis,n+"_release_end_clip",CAPSHAPE,a0,b0,collar,.29)
        a0,b0=sorted((sg*418.5,sg*421.7))
        yz(chassis,n+"_clip_tang",[(10.02,24.3),(11.15,24.3),(11.15,37.6),(10.02,37.6)],
           a0,b0,collar,.11)
    # Long strips above and below the adjuster slots leave the screw paths clear.
    for z,n in ((25.45,"low"),(37.9,"high")):
        coat_rect(chassis,"Rear_compression_backing_"+n,-416,416,-.58,.06,z,z+2.2,
                  elast,r=.25,ed=.14)
    for i,x in enumerate(SCREW_X,1):
        cutter=xz(chassis,"Temporary_mount_adjuster_slot",rounded(x-1.82,x+1.82,31.05,34.96,1.58),
                   -1.15,4.50,metal)
        punch(rail,cutter)
        core(hardware,i,x,ni);phillips_head(hardware,i,x,ni)
    yz(insert,BRUSH,CRIMP,-416.1,416.1,base,.11)
    for row in range(4):broom(insert,row,dark if row%2 else mid)
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,
                             export_materials="EXPORT")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def service():
    sc=bpy.context.scene
    for n in (BRUSH,)+FIBERS:sc.objects[n].location.x+=SHIFT*.001
    for n in (CAP,"R_clip_tang"):
        o=sc.objects[n];o.location.x+=.147;o.location.y+=.014;o.location.z+=.015
    bpy.context.view_layer.update()

def vbound(o,i,fn):
    return 1000.*fn((o.matrix_world@v.co)[i] for v in o.data.vertices)

def through(o,p,d,l):
    inv=o.matrix_world.inverted()
    hit,_,_,_=o.ray_cast(inv@(Vector(p)*.001),(inv.to_3x3()@Vector(d)).normalized(),distance=l*.001)
    return not hit

def verify(fmt):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} parts, {EXPECTED} expected")
    rows=[];nylon=0
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            seams=sum(not e.is_manifold for e in bm.edges)
            if seams and fmt=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
            broken=sum(not e.is_manifold for e in bm.edges)
            volume=bm.calc_volume(signed=True)
            if broken or volume<=0 or not o.data.uv_layers or any(f.calc_area()<1e-14 for f in bm.faces):
                raise ValueError(f"{n}: open={broken}; volume={volume}")
            if n in FIBERS:
                # Euler characteristic of STRANDS disjoint closed tubes permits a topology-only strand count.
                chi=len(bm.verts)-len(bm.edges)+len(bm.faces)
                if chi!=2*STRANDS:raise ValueError(f"{n} has {chi} strand Euler characteristic")
                nylon+=chi//2
            rows.append((n,seams,broken,round(volume,11)))
        finally:bm.free()
    rail=obs[CASES[0]]
    for x in SCREW_X:
        if not through(rail,(x,-2.,33.),(0,1,0),6.):
            raise ValueError(f"{x}: mounting slot does not pass completely through flange")
        close(ray(rail,(x+5.,-4.,33.),(0,1,0)).y,0.,.075,"unslotted mounting flange reference")
    for x in (-415.,-201.,0.,229.,416.):
        if not through(rail,(x,7.07,12.),(0,0,1),5.):
            raise ValueError("center brush opening blocked")
        close(ray(rail,(x,4.59,10.),(0,0,1)).z,14.3,.11,"first retaining lip")
        close(ray(rail,(x,9.90,10.),(0,0,1)).z,14.3,.11,"second retaining lip")
    # Actual side-access cavity and inner head, checked independently of sampled tips.
    if not through(rail,(442.,7.07,18.),(-1,0,0),70.):
        raise ValueError("rear channel insert path obstructed")
    b=obs[BRUSH]
    close(vbound(b,1,max)-vbound(b,1,min),6.51,.17,"crimp head wider than lower slot")
    floor=[vbound(obs[n],2,min) for n in FIBERS]
    if not all(.18<v<.40 for v in floor):raise ValueError("brush does not reach near nominal plane")
    for name in CASES:
        if vbound(obs[name],2,min)<14.16:raise ValueError("solid shell enters the sweeping plane")
    save={n:obs[n].location.copy() for n in (BRUSH,)+FIBERS+(CAP,"R_clip_tang")}
    before=vbound(b,0,max);channel_x=vbound(rail,0,max)
    try:
        service()
        close(vbound(b,0,max)-before,SHIFT,.10,"replaceable brush lateral offset")
        if vbound(obs[CAP],0,min)<vbound(b,0,max)+20.:
            raise ValueError("render pose end cap not separated from partially pulled insert")
    finally:
        for n,p in save.items():obs[n].location=p
        bpy.context.view_layer.update()
    lo=[min(vbound(o,i,min) for o in obs.values()) for i in range(3)]
    hi=[max(vbound(o,i,max) for o in obs.values()) for i in range(3)]
    return {"format":fmt,"passed":True,"independent_mesh_parts":len(obs),"parts":rows,
            "bounds_mm":[lo,hi],"hardware_hidden_adjuster_slots":len(SCREW_X),"closed_nylon_strands":nylon,
            "brush_lift_mm":floor,"open_profile_end_mm":channel_x,"service_slide_mm":SHIFT,
            "scope":"Geometric checks only; no air, fire, water, drag or load test"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));k,j=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or j!=b"JSON":raise ValueError("GLB header")
            d0=json.loads(f.read(k))
        if len(d0.get("meshes",[]))!=EXPECTED or len(d0.get("materials",[]))!=8:
            raise ValueError("expected independent meshes and eight PBR materials")
        if any("TEXCOORD_0" not in p["attributes"] for m in d0["meshes"] for p in m["primitives"]):
            raise ValueError("UV not exported")
        d["glb_pbr_materials"]=len(d0["materials"])
    print("H016 QA "+json.dumps(d),flush=True)

def door_stage(sc):
    c=collection("Photo only • cropped flush-grain oak door",sc.collection)
    wood,bs=mat("Photo only • smoked muted honey oak",.565,(.366,.254,.156))
    nt=wood.node_tree;nodes=nt.nodes
    tc=nodes.new("ShaderNodeTexCoord")
    mul=nodes.new("ShaderNodeVectorMath");mul.operation="MULTIPLY"
    mul.inputs[1].default_value=(9.,54.,102.)
    nt.links.new(tc.outputs["Generated"],mul.inputs[0])
    noise=nodes.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=4.2
    noise.inputs["Detail"].default_value=2.3;noise.inputs["Roughness"].default_value=.58
    nt.links.new(mul.outputs[0],noise.inputs["Vector"])
    ramp=nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=.12
    ramp.color_ramp.elements[0].color=(.210,.126,.067,1.)
    ramp.color_ramp.elements[1].position=.87
    ramp.color_ramp.elements[1].color=(.435,.302,.180,1.)
    nt.links.new(noise.outputs["Fac"],ramp.inputs["Fac"]);nt.links.new(ramp.outputs["Color"],bs.inputs["Base Color"])
    coat_rect(c,"Photo trimmed face witness",-439.,439.,-40.5,-.68,DOOR_BOTTOM,205.,wood,r=1.6,ed=1.11)

def render(a):
    p=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if p.exists():raise FileExistsError(p)
    load(a);sc=bpy.context.scene
    if a.view=="service":service()
    if a.view=="installed":door_stage(sc)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        pr=bpy.context.preferences.addons["cycles"].preferences
        pr.compute_device_type="OPTIX";pr.refresh_devices()
        if not any(d.type=="OPTIX" for d in pr.devices):raise RuntimeError("OptiX unavailable")
        for d in pr.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(.67 if a.view=="installed" else .61))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG"
    sc.render.image_settings.color_mode="RGB";sc.view_settings.view_transform="AgX";sc.view_settings.exposure=-.15
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00003))
    m,_=mat("Photo only • dry mineral floor",.816,(.316,.304,.274))
    bpy.context.object.data.materials.append(m)
    sc.world=bpy.data.worlds.new("Photo only • soft light");sc.world.use_nodes=True
    b=sc.world.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.466,.514,.550,1.)
    b.inputs["Strength"].default_value=.43
    for pos,power,sz,col in (((-.507,.608,.708),69.,.75,(1.,.939,.876)),
                              ((.385,-.367,.438),44.,.56,(1.,.970,.923)),
                              ((.34,.554,.256),41.,.47,(.900,.945,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(.080,.007,.017))
    if a.view=="hero":pos,focus,scale=(.775,.88,.340),(0,.010,.024),.938
    elif a.view=="installed":pos,focus,scale=(.465,.935,.243),(0,-.010,.071),.940
    elif a.view=="service":pos,focus,scale=(.706,.307,.194),(.450,.009,.028),.365
    else:pos,focus,scale=(.594,.252,.129),(.365,.009,.018),.193
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.001;aim(cam,focus)
    sc.render.filepath=str(p);bpy.ops.render.render(write_still=True)

EXPECTED=23

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
