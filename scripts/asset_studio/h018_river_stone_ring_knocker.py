"""H018 • River Stone, hinged ring door knocker.

First-party function and scale references, not product shape copies:
https://www.baldwinhardware.com/p/0195-ring-knocker?variant=0195.033
https://www.fromtheanvil.co.uk/collections/door-knockers/products/ring-door-knocker-slim?variant=51143731970375

Original organic brass loop, separate low striker knob and four real bearing
details in upper support. Visual geometry only; no impact, load or lock claim.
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
from h003_mailbox import coat_rect,bearing
from h004_house_number import circle,punch,upright
from h005_raincoat_valet import sweep
from h009_city_stroller import cyl_x

ID="H018"
REFS=("https://www.baldwinhardware.com/p/0195-ring-knocker?variant=0195.033",
      "https://www.fromtheanvil.co.uk/collections/door-knockers/products/ring-door-knocker-slim?variant=51143731970375")
PIVOT=(0.,17.,147.)
STRIKE_Z=23.
POSE=37.
MOVING=("Closed_brass_pebble_ring","Split_sleeve_rotor","Strike_flat_cast_heel")
EXPECTED=22

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"]);p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True)
    p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail"],default="hero")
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
    if ed:finish_edges(ob,ed,.48)
    return ob

def xyfront(c,n,p,y0,y1,m,ed=0.):
    return part(c,n,upright(blank(p,flat(-y1),flat(-y0))),m,ed)

def yz(c,n,p,x0,x1,m,ed=0.):
    v,f,u=blank(p,flat(x0),flat(x1))
    return part(c,n,([(d,y,z) for y,z,d in v],f,u),m,ed)

def plaque(c,n,pp,m):
    rings=[]
    for y,rw,rh,zz in pp:
        rr=min(rw,rh)*.56
        local=rounded(-rw,rw,zz-rh,zz+rh,rr)
        rings.append([(x*(1.-.12*((z-zz)/rh)**2),y,z) for x,z in local])
    return sweep(n,rings,c,m,False)

def loop_geometry():
    """One closed toroidal sweep with a taller curve and full brass cross-sections."""
    N=144;M=32;v=[];f=[];u=[]
    for k in range(N):
        th=math.tau*k/N;s=math.sin(th);co=math.cos(th)
        spread=(1.-.112*co+.025*math.cos(2.*th))
        x=45.*s*spread
        z=75.+62.*co+1.62*math.sin(2.*th)
        y=17.+2.4*((1.-co)/2.)**1.45+.43*math.sin(2.*th)
        dx=45.*(co*spread+s*(.112*s-.05*math.sin(2.*th)))
        dz=-62.*s+3.24*math.cos(2.*th)
        q=math.hypot(dx,dz)
        nx,nz=-dz/q,dx/q
        low=(1.-co)/2.
        wr=5.3+1.65*low+1.01*(abs(s)**4)
        depth=5.9+1.22*low
        for i in range(M):
            a=math.tau*i/M
            v.append((x+wr*nx*math.cos(a),y+depth*math.sin(a),z+wr*nz*math.cos(a)))
    for k in range(N):
        kk=(k+1)%N
        for i in range(M):
            j=(i+1)%M
            f.append((k*M+i,k*M+j,kk*M+j,kk*M+i))
            u.append(((k/N,i/M),(k/N,(i+1)/M),((k+1)/N,(i+1)/M),((k+1)/N,i/M)))
    return v,f,u

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True);ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H018 River Stone • hinged brass door knocker",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Open brass loop, independent hinge assembly, and low impact land. Geometry only, not material-strength, mounting, security, noise or impact certification."
    fixed=collection("01 Door mounting and hinge ears",c)
    swing=collection("02 Liftable ring and flat contact heel",c)
    strike=collection("03 Independent recessed striker",c)
    brass,_=mat("Soft antique honey • polished cast brass",.378,(.482,.340,.177),.67)
    bronze,_=mat("Smoked cognac bronze • warm dark base",.473,(.178,.114,.075),.59)
    steel,_=mat("Fine nickel • finished captive pin",.340,(.402,.394,.359),.72)
    matblack,_=mat("Walnut-black nylon • isolators",.697,(.090,.072,.061))
    plaque(fixed,"Upper_stone_profile_rosace",[(.15,27.,24.,146.),(1.6,29.1,26.2,146.),
       (4.4,28.4,25.5,146.),(7.62,25.9,22.7,146.),(8.0,24.6,21.7,146.)],bronze)
    plaque(fixed,"Upper_invisible_mount_gasket",[(-.88,26.,23.,146.),(.22,26.,23.,146.)],matblack)
    for z,n in ((132.5,"low"),(159.5,"high")):
        xyfront(fixed,"Back_through_door_stud_"+n,circle(0.,z,2.65,48),-14.,2.5,steel,.33)
        xyfront(fixed,"Concealed_stud_foot_"+n,circle(0.,z,5.30,48),-1.3,.4,bronze,.27)
    for s,n in ((-1.,"L"),(1.,"R")):
        aa,bb=sorted((s*11.3,s*17.7))
        ear=yz(fixed,n+"_Cantilever_ear",[(6.1,139.),(6.1,154.3),(15.8,155.5),
           (20.45,154.2),(23.31,151.38),(24.,147.),(23.3,142.92),(20.45,140.),
           (16.07,138.4),(10.,138.9)],aa,bb,bronze,.62)
        cut=yz(fixed,"Temporary_bearing_seat",circle(PIVOT[1],PIVOT[2],5.31,56),
               aa-2.5,bb+2.5,bronze)
        punch(ear,cut)
        a,b=sorted((s*14.8,s*19.25))
        bearing(fixed,n+"_Press_fit_bore_insert",a,b,PIVOT[1],PIVOT[2],5.4,3.11,steel)
        a,b=sorted((s*10.93,s*11.5))
        bearing(fixed,n+"_Nylon_thrust_isolator",a,b,PIVOT[1],PIVOT[2],5.7,3.13,matblack)
    cyl_x(fixed,"Captured_horizontal_pin",-19.8,19.8,PIVOT[1],PIVOT[2],2.98,steel,.25)
    for s,n in ((-1.,"L"),(1.,"R")):
        a,b=sorted((s*19.2,s*20.55))
        cyl_x(fixed,n+"_Flush_turned_pin_end",a,b,PIVOT[1],PIVOT[2],4.64,bronze,.36)
    bearing(swing,MOVING[1],-10.9,10.9,PIVOT[1],PIVOT[2],7.75,3.31,brass)
    o=part(swing,MOVING[0],loop_geometry(),brass)
    for p in o.data.polygons:p.use_smooth=True
    xyfront(swing,MOVING[2],rounded(-8.75,8.75,17.3,28.6,3.65),7.48,15.1,brass,.71)
    plaque(strike,"Small_separate_striker_base",[(.02,15.7,15.15,STRIKE_Z),
      (1.2,17.6,16.9,STRIKE_Z),(3.5,16.3,16.2,STRIKE_Z),(5.15,15.13,14.1,STRIKE_Z)],bronze)
    xyfront(strike,"Replaceable_brass_impact_land",circle(0.,STRIKE_Z,8.45,60),
            4.82,7.50,brass,.48)
    xyfront(strike,"Striker_backing_isolator",circle(0.,STRIKE_Z,13.2,52),-.80,.16,matblack,.13)
    xyfront(strike,"Striker_hidden_threaded_stud",circle(0.,STRIKE_Z,2.65,48),-13.4,2.6,steel,.32)
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(cfg.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(cfg.out/(ID+".glb")),export_format="GLB",export_extras=True,
                             export_materials="EXPORT")

def load(a):
    f=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(f))
    bpy.context.view_layer.update()

def tilt(a):
    p=Vector(PIVOT)*.001
    m=Matrix.Translation(p)@Matrix.Rotation(math.radians(a),4,"X")@Matrix.Translation(-p)
    for n in MOVING:
        o=bpy.context.scene.objects[n];o.matrix_world=m@o.matrix_world
    bpy.context.view_layer.update()

def bbox(o,i,fn):
    return 1.e3*fn((o.matrix_world@v.co)[i] for v in o.data.vertices)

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
            if n==MOVING[0] and len(bm.verts)-len(bm.edges)+len(bm.faces)!=0:
                raise ValueError("lift ring is not one continuous closed-loop shell")
            rows.append((n,raw,broken,round(vol,11)))
        finally:bm.free()
    o=obs[MOVING[0]]
    width=bbox(o,0,max)-bbox(o,0,min)
    if not 99.<width<109.:raise ValueError(f"knocker ring width mismatch: {width}")
    heel=obs[MOVING[2]];strike=obs["Replaceable_brass_impact_land"]
    closed=ray(heel,(0.,2.,STRIKE_Z),(0,1,0)).y
    contact=ray(strike,(0.,18.,STRIKE_Z),(0,-1,0)).y
    close(closed,7.48,.11,"flat moving strike heel")
    close(contact,7.50,.10,"flat fixed landing")
    if abs(closed-contact)>.14:raise ValueError("closed heel does not meet fixed striker")
    pin=obs["Captured_horizontal_pin"]
    close(ray(pin,(0,17.,156.),(0,0,-1)).z,149.98,.10,"pin cross section")
    # When the ring lifts forward, the strike heel clears the fixed face.
    saved={n:obs[n].matrix_world.copy() for n in MOVING}
    try:
        tilt(POSE);lo=bbox(heel,1,min)
        if lo-contact<61.:raise ValueError("hinge release pose does not lift the heel")
    finally:
        for n,m in saved.items():obs[n].matrix_world=m
        bpy.context.view_layer.update()
    low=[min(bbox(o,i,min) for o in obs.values()) for i in range(3)]
    high=[max(bbox(o,i,max) for o in obs.values()) for i in range(3)]
    return {"format":label,"passed":True,"parts":rows,"bounds_mm":[low,high],"approx_ring_width_mm":width,
        "rest_strike_mm":[closed,contact],"raised_heel_separation_mm":lo-contact,
        "scope":"Visible geometry only; no impact, load, acoustics or security proof"}

def audit(a):
    load(a);r=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));k,j=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or j!=b"JSON":raise ValueError("GLB header")
            q=json.loads(f.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("materials",[]))!=4:
            raise ValueError("editable meshes and four PBR materials expected")
        if any("TEXCOORD_0" not in u["attributes"] for m in q["meshes"] for u in m["primitives"]):
            raise ValueError("UV missing")
        r["glb_pbr_materials"]=len(q["materials"])
    print("H018 QA "+json.dumps(r),flush=True)

def stage(sc):
    """Matte painted timber only in photography; entirely excluded from asset."""
    c=collection("Photo only • warm graphite oak plane",sc.collection)
    wood,b=mat("Photo only • slate walnut brushed paint",.697,(.163,.185,.170))
    nt=wood.node_tree;N=nt.nodes;L=nt.links
    t=N.new("ShaderNodeTexCoord");mul=N.new("ShaderNodeVectorMath");mul.operation="MULTIPLY"
    mul.inputs[1].default_value=(45.,62.,4.)
    L.new(t.outputs["Generated"],mul.inputs[0])
    nozzle=N.new("ShaderNodeTexNoise");nozzle.inputs["Scale"].default_value=3.9
    nozzle.inputs["Roughness"].default_value=.64;nozzle.inputs["Detail"].default_value=2.1
    L.new(mul.outputs[0],nozzle.inputs["Vector"])
    color=N.new("ShaderNodeValToRGB")
    color.color_ramp.elements[0].position=.14;color.color_ramp.elements[0].color=(.110,.125,.112,1.)
    color.color_ramp.elements[1].position=.89;color.color_ramp.elements[1].color=(.227,.241,.216,1.)
    L.new(nozzle.outputs["Fac"],color.inputs[0]);L.new(color.outputs[0],b.inputs["Base Color"])
    relief=N.new("ShaderNodeBump");relief.inputs["Strength"].default_value=.11
    relief.inputs["Distance"].default_value=.00029
    L.new(nozzle.outputs["Fac"],relief.inputs["Height"]);L.new(relief.outputs[0],b.inputs["Normal"])
    coat_rect(c,"Photo flush painted host board",-342.,342.,-39.,-.93,-301.,491.,wood,r=8.,ed=2.22)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;stage(sc)
    if a.view=="detail":tilt(POSE)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        pr=bpy.context.preferences.addons["cycles"].preferences;pr.compute_device_type="OPTIX";pr.refresh_devices()
        if not any(d.type=="OPTIX" for d in pr.devices):raise RuntimeError("OptiX unavailable")
        for d in pr.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.83);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.exposure=-.19
    sc.world=bpy.data.worlds.new("Photo only • broad cloudy daylight");sc.world.use_nodes=True
    k=sc.world.node_tree.nodes["Background"];k.inputs["Color"].default_value=(.458,.500,.550,1.)
    k.inputs["Strength"].default_value=.45
    for pos,power,sz,col in (((-.17,.31,.38),23.,.28,(1.,.941,.866)),
                              ((.19,.215,.209),15.,.199,(1.,.975,.925)),
                              ((.063,.29,-.049),9.,.16,(.883,.932,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(0.,.019,.088))
    if a.view=="hero":pos,focus,scale=(.199,.386,.262),(0,.009,.093),.244
    else:pos,focus,scale=(.245,.323,.197),(0,.035,.081),.202
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.001;aim(cam,focus)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
