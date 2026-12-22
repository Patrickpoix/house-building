"""H030 • Hearthpath, original indoor low double-way floor cable cover.

First-party typology references:
https://d-line-it.com/cable-protectors/
https://www.legrand.us/wire-and-cable-management/raceway-and-cord-covers/floor-based/corduct-5-overfloor-cord-protector-black/p/cdbk-5

Original subdued terracotta hinge cover and low cocoa ramps. Both under-cover
channels, all hinge sections and raised tread pads are modeled. No real load,
slip, wiring, electrical, trip, accessibility or compliance rating.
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
from h003_mailbox import bearing,coat_rect
from h004_house_number import circle
from h009_city_stroller import cyl_x,pipe

ID="H030"
REFS=("https://d-line-it.com/cable-protectors/",
      "https://www.legrand.us/wire-and-cable-management/raceway-and-cord-covers/floor-based/corduct-5-overfloor-cord-protector-black/p/cdbk-5")
L=298.
PIV=(0.,-24.35,23.35)
ANGLE=78.
BASE="One_piece_two_channel_ramp_base"
LID="Gently_bowed_separate_channel_cover"
MOVING=(LID,"Cover_inner_stiffener_left","Cover_inner_stiffener_right","Cover_thumb_grip",
        "Raised_walnut_cover_relief","Moving_cover_rolled_bush_A","Moving_cover_rolled_bush_B",
        "Moving_cover_rolled_bush_C","Moving_cover_rolled_bush_D")
EXPECTED=27
SLOPE=((23.7,22.2),(27.52,21.34),(31.55,18.91),(38.85,14.48),(49.20,9.88),
       (61.82,5.5),(74.2,2.9),(77.65,2.24),(78.30,1.53))

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"]);p.add_argument("revision")
    p.add_argument("--project-root",required=True,type=Path);p.add_argument("--format",choices=["blend","glb"],default="blend")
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

def yz(c,n,p,a,b,m,ed=0.):
    v,f,u=blank(p,flat(a),flat(b))
    return part(c,n,([(x,y,z) for y,z,x in v],f,u),m,ed)

def housing_profile():
    # Open continuous channels through both ends; the full solid is machining-free.
    lower=[(-78.30,1.53),(-77.7,.75),(-75.2,.48),(-55.,.48),(-45.,.74),(-39.,1.46),
           (-20.5,1.46),(-16.3,.96),(16.3,.96),(20.5,1.46),(39.0,1.46),(45.0,.74),
           (55.,.48),(75.2,.48),(77.7,.75),(78.3,1.53)]
    channels=[(23.7,7.40),(22.46,5.62),(20.98,5.26),(5.06,5.26),(3.71,6.41),
         (3.21,8.10),(3.21,18.9),(2.64,19.75),(-2.64,19.75),(-3.21,18.9),
         (-3.21,8.10),(-3.71,6.41),(-5.06,5.26),(-20.98,5.26),(-22.46,5.62),
         (-23.7,7.40)]
    return lower+list(SLOPE[-2::-1])+channels+[(-x,z) for x,z in SLOPE[:-1]]

def rise(y):
    u=abs(y)
    for (a,b),(q,r) in zip(SLOPE,SLOPE[1:]):
        if u<=q:
            return b+(r-b)*(u-a)/(q-a)
    return SLOPE[-1][1]

def lid_top(y):return 25.9-1.21*((y-.55)/26.0)**2

def cover(c,m):
    p0=[(-24.6,22.88),(-21.78,21.28),(-15.1,20.9),(-6.0,20.83),(6.0,20.83),
         (16.2,20.91),(23.8,21.6),(25.51,22.92)]
    p0 += [(y,lid_top(y)) for j in range(27) for y in (24.8-j*48.8/26.,)]
    return yz(c,LID,p0,-296.4,296.4,m,.33)

def shoulders(c,name,side,m,t):
    v=[];f=[];uv=[]
    for j in range(26):
        x=-278.+j*21.55
        for k in (0,1):
            y=-38.0 if k==0 else -62.3
            p=[]
            for u,vv in rounded(-6.5,6.5,-2.76,2.76,1.52):
                p.append((x+u+.16*(y+40.0),side*(y+vv-.197*u)))
            vv,ff,uu=blank(p,lambda x,y:rise(y)-.21,lambda x,y:rise(y)+t)
            rem=len(v);v+=vv;f.extend(tuple(i+rem for i in face) for face in ff);uv+=uu
    return part(c,name,(v,f,uv),m,.12)

def relief(c,n,m):
    v=[];f=[];uv=[]
    for j in range(22):
        x=-271.+25.75*j
        p=[(x+a,b+.11*a) for a,b in rounded(-6.6,6.6,-1.8,1.8,1.12)]
        vv,ff,uu=blank(p,lambda x,y:lid_top(y)-.19,lambda x,y:lid_top(y)+.38)
        k=len(v);v+=vv;f.extend(tuple(i+k for i in fc) for fc in ff);uv+=uu
    return part(c,n,(v,f,uv),m,.11)

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True);ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H030 Hearthpath • low floor cord bridge",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Two molded open channels with flip-up cover, detachable-looking model geometry and ground strips. No performance or installation assertions."
    body=collection("01 Molded base channels and ramp faces",c)
    gate=collection("02 Terracotta lid and its hinge eyes",c)
    axis=collection("03 Fixed hinge saddles and full pin",c)
    cocoa,_=mat("Coffee charcoal • molded base",.603,(.154,.104,.076),.11)
    clay,_=mat("Warm burnt clay • soft satin lid",.493,(.345,.150,.084),.125)
    dark,_=mat("Deep bark • low profile anti skid elastomer",.752,(.099,.073,.055))
    steel,_=mat("Bittersweet bronze • captive hinge metal",.415,(.347,.259,.175),.61)
    accent,_=mat("Muted maple clay • soft raised tread marks",.594,(.237,.149,.091))
    yz(body,BASE,housing_profile(),-L,L,cocoa,.23)
    for y,n in ((-56.0,"far_left"),(-16.0,"left_inner"),(16.0,"right_inner"),(56.0,"far_right")):
        coat_rect(body,n+"_positive_floor_isolator",-291.8,291.8,y-4.80,y+4.80,0.,1.74,
                  dark,r=3.1,ed=.39)
    for side,n in ((-1.,"Near"),(1.,"Far")):
        shoulders(body,n+"_moulded_ramp_tread_bars",side,accent,.79)
    for i,x in enumerate((-215.,0.,215.),1):
        coat_rect(body,"Underbody_soft_web_bridge_"+str(i),x-17.2,x+17.2,-57.,57.,.44,1.55,
                  dark,r=5.7,ed=.30)
    cover(gate,clay)
    for y,n in ((-10.5,"left"),(10.5,"right")):
        coat_rect(gate,"Cover_inner_stiffener_"+n,-292.,292.,y-1.6,y+1.6,19.67,21.24,
                  clay,r=1.12,ed=.26)
    coat_rect(gate,"Cover_thumb_grip",-25.6,25.6,24.4,29.1,21.47,24.07,clay,r=1.86,ed=.28)
    relief(gate,"Raised_walnut_cover_relief",accent)
    y,z=PIV[1:]
    intervals=[(-287.,-238.),(-158.,-105.),(-27.,27.),(105.,161.),(242.,286.)]
    comps=[(-232.,-164.),(-99.,-33.),(33.,99.),(167.,236.)]
    for i,(a,b) in enumerate(intervals,1):
        bearing(axis,"Fixed_hinge_knuckle_"+str(i),a,b,y,z,3.45,1.18,steel)
    for tag,(a,b) in zip("ABCD",comps):
        bearing(gate,"Moving_cover_rolled_bush_"+tag,a,b,y,z,3.39,1.19,steel)
    cyl_x(axis,"Full_length_captured_pivot",-293.,293.,y,z,1.11,steel,.15)
    for i,x in enumerate((-294.4,292.15),1):
        cyl_x(axis,"End_retaining_roll_head_"+str(i),x,x+2.3,y,z,2.84,steel,.31)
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

def tilt(deg):
    p=Vector(PIV)*.001
    m=Matrix.Translation(p)@Matrix.Rotation(math.radians(deg),4,"X")@Matrix.Translation(-p)
    for n in MOVING:
        o=bpy.context.scene.objects[n];o.matrix_world=m@o.matrix_world
    bpy.context.view_layer.update()

def bnd(o,i,fn):return 1000.*fn((o.matrix_world@v.co)[i] for v in o.data.vertices)

def clear(o,p,vec,d):
    iv=o.matrix_world.inverted();h,_,_,_=o.ray_cast(iv@(Vector(p)*.001),
                   (iv.to_3x3()@Vector(vec)).normalized(),distance=d*.001)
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
            if bad or not o.data.uv_layers or v<=0 or any(f.calc_area()<1.e-14 for f in bm.faces):
                raise ValueError(f"{n}: open={bad}; volume={v}")
            rows.append((n,raw,bad,round(v,11)))
        finally:bm.free()
    base=obs[BASE];lid=obs[LID]
    samples=[]
    for x in (-249.,0.,249.):
        for y in (-13.9,12.8):
            z=ray(base,(x,y,19.),(0,0,-1)).z
            close(z,5.26,.10,"continuous cable cavity floor")
            close(ray(lid,(x,y,12.7),(0,0,1)).z,20.9,.22,"closed lid clears the cable sample")
            samples.append(round(z,3))
        close(ray(base,(x,0,37),(0,0,-1)).z,19.75,.11,"fixed center separator")
        for y in (-57.,57.):
            close(ray(base,(x,y,29.),(0,0,-1)).z,rise(y),.11,"true tapered approach")
    for n,y in (("far_left",-56.),("left_inner",-16.),("right_inner",16.),("far_right",56.)):
        close(ray(obs[n+"_positive_floor_isolator"],(0.,y,-10.),(0,0,1)).z,0.,.08,"ground contact")
    ms={n:obs[n].matrix_world.copy() for n in MOVING}
    try:
        tilt(ANGLE)
        for x in (-226.,-32.,226.):
            for y in (-10.,8.,16.):
                if not clear(lid,(x,y,90.),(0,0,-1),70.):
                    raise ValueError("open cover crosses the loading line")
        if bnd(lid,2,max)<67.:raise ValueError("lid did not open on hinge")
    finally:
        for n,m in ms.items():obs[n].matrix_world=m
        bpy.context.view_layer.update()
    bb=[[min(bnd(o,i,min) for o in obs.values()) for i in range(3)],
        [max(bnd(o,i,max) for o in obs.values()) for i in range(3)]]
    return {"format":label,"passed":True,"parts":rows,"bounds_mm":bb,"channel_floor_probes_mm":samples,
            "lid_open_degrees":ANGLE,"scope":"Geometric visual inspection only"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));k,j=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or j!=b"JSON":raise ValueError("GLB header")
            q=json.loads(f.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("materials",[]))!=5:
            raise ValueError("expected independent meshes and five PBR materials")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("UV missing")
        d["glb_materials"]=len(q["materials"])
    print("H030 QA "+json.dumps(d),flush=True)

def cable_stage(sc,name):
    c=collection("Photo only • unconnected colored cord witnesses",sc.collection)
    for j,(y,col,r) in enumerate(((-12.25,(.080,.183,.162),4.12),(11.11,(.279,.213,.130),4.02)),1):
        m,_=mat("Photo only • wax jacket "+str(j),.571,col)
        pipe(c,"Photo unconnected demo cord "+str(j),[(-386.,y+(-11.0 if j==1 else 13.2),5.2),
             (-340.,y+(-4.1 if j==1 else 5.0),7.3),(-298.5,y,9.61),(-226.,y,9.61),(0.,y,9.61),
             (227.,y,9.61),(299.,y,9.61),(340.,y+(3.2 if j==1 else -7.15),6.7),
             (386.,y+(17. if j==1 else -21.),5.1)],r,m,True,(0.,0.,1.))

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    if a.view!="hero":tilt(ANGLE)
    if a.view!="detail":cable_stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(k.type=="OPTIX" for k in p.devices):raise RuntimeError("OptiX unavailable")
        for k in p.devices:k.use=k.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.735);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.48
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00004))
    mat_,_=mat("Photo only • medium neutral putty terrazzo",.820,(.182,.157,.129))
    bpy.context.object.data.materials.append(mat_)
    sc.world=bpy.data.worlds.new("Photo only • soft gray bounce");sc.world.use_nodes=True
    b=sc.world.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.428,.461,.497,1.)
    b.inputs["Strength"].default_value=.37
    for pos,power,sz,col in (((-.298,.482,.543),64.,.44,(1.,.929,.837)),
                              ((.459,.367,.451),43.,.37,(1.,.970,.910)),
                              ((.296,-.356,.309),21.,.31,(.885,.939,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(.03,0.,.025))
    if a.view=="hero":pos,focus,scale=(.404,.554,.334),(0,0.,.018),.837
    elif a.view=="open":pos,focus,scale=(.330,.526,.454),(0,0.,.031),.824
    else:pos,focus,scale=(.508,.303,.288),(.250,.006,.036),.292
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.0008;aim(cam,focus)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
