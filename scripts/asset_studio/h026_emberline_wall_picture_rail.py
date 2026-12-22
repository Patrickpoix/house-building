"""H026 • Emberline, original wall picture rail and adjustable cable hangers.

First-party references to suspension system architecture:
https://www.artiteq.com/en/products/click-rail
https://www.stasgroup.com/en/cliprail.html

Open-bottom extrusion, concentrated hard mount clips, separate sliding heads,
steel-length witnesses and height-adjustable-looking hooks. Mock art is only a
rendered scale witness. No mounting strength, performance or safety claims.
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
from h004_house_number import annulus,circle,punch,upright
from h005_raincoat_valet import sweep

ID="H026"
REFS=("https://www.artiteq.com/en/products/click-rail","https://www.stasgroup.com/en/cliprail.html")
RAIL="Open_bottom_longitudinal_extrusion"
Y=9.60
TOP=839.2
END=83.0
GROUPS=(("Left",-190.,354.),("Right",166.,254.))
DRIFT=85.
ADJUST=45.
EXPECTED=50

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"]);p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=["blend","glb"],default="blend")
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

def yz(c,n,p,x0,x1,m,ed=0.):
    v,f,u=blank(p,flat(x0),flat(x1))
    return part(c,n,([(d,y,z) for y,z,d in v],f,u),m,ed)

def front(c,n,p,y0,y1,m,ed=0.):
    return part(c,n,upright(blank(p,flat(-y1),flat(-y0))),m,ed)

def puck(c,n,x,y,r,z0,z1,m,bevel=0.,hole=None,points=56):
    if hole is None:w=blank(circle(x,y,r,points),flat(z0),flat(z1))
    else:w=annulus(x,y,r,hole,z0,z1,points)
    return part(c,n,w,m,bevel)

def wire(c,n,x,m):
    """Complete narrow cable with actual fine, blended three-flute cross-section."""
    n0=18;N=260;rr=[]
    for i in range(N):
        q=i/(N-1);z=END+(TOP-END)*q
        section=[]
        for j in range(n0):
            a=math.tau*j/n0
            # Visual lay, intentionally superficial; not a cable prescription.
            rm=1.14+.072*math.cos(3.*a+math.tau*41.5*q)+.031*math.sin(6.*a+math.tau*31.*q)
            section.append((x+rm*math.cos(a),Y+rm*math.sin(a),z))
        rr.append(section)
    return sweep(n,rr,c,m,True)

def mountclip(c,i,x,steel,shadow):
    z=847.
    o=front(c,"Wall_snap_mount_clip_"+str(i),rounded(x-10.85,x+10.85,835.6,858.8,5.6),-1.3,1.75,shadow,.54)
    cutter=front(c,"Temporary_snap_clip_drive_recess",rounded(x-2.30,x+2.30,z-3.4,z+3.4,2.02),-2.0,2.46,shadow)
    punch(o,cutter)
    for a,b in ((1.3,5.2),(18.6,22.1)):
        yz(c,"Wall_mount_bent_tab_"+str(i)+"_"+str(a),[(1.4,836.+b),(3.76,836.+b),
           (4.8,836.+a),(2.01,836.+a)],x-7.6,x+7.6,shadow,.26)
    front(c,"Wall_mount_hidden_screw_"+str(i),circle(x,z,3.17,48),1.3,3.03,steel,.19)
    front(c,"Wall_mount_engagement_pin_"+str(i),circle(x,z,1.52,46),-13.8,1.62,steel,.21)

def hanger(c,s,x,z,steel,bronze,dark):
    coat_rect(c,s+"_sliding_head_cap",x-8.3,x+8.3,5.21,14.28,835.55,842.9,bronze,r=3.5,ed=.43)
    puck(c,s+"_captured_head_throat",x,Y,2.26,825.9,837.0,steel,.21)
    puck(c,s+"_sliding_sling_seating_bush",x,Y,2.14,822.7,828.77,dark,.18,hole=1.23)
    puck(c,s+"_upper_swage",x,Y,2.36,816.7,824.88,steel,.29)
    wire(c,s+"_continuous_wire",x,steel)
    puck(c,s+"_tapered_wire_tip",x,Y,1.84,80.4,91.0,bronze,.35)
    puck(c,s+"_bored_hook_slider",x,Y,3.92,z-11.2,z+13.25,bronze,.47,hole=1.28)
    puck(c,s+"_slider_top_button",x,Y,3.26,z+11.40,z+15.20,steel,.27,hole=1.30)
    yz(c,s+"_bent_actual_frame_hook",[(8.6,z+2.4),(11.8,z+4.6),(13.8,z+1.4),
       (14.2,z-9.2),(17.19,z-12.7),(23.2,z-12.3),(25.8,z-7.3),(25.2,z-2.5),
       (28.0,z-1.0),(29.25,z-4.9),(28.82,z-10.0),(26.32,z-14.9),(21.9,z-17.10),
       (16.49,z-17.42),(12.29,z-14.74),(9.45,z-10.10)],x-4.48,x+4.48,bronze,.54)
    puck(c,s+"_hook_detent_micro_pin",x+2.88,Y+1.4,1.58,z-4.5,z-1.45,dark,.17,points=36)

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True);ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H026 Emberline • wall rail suspension",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Original slide-bearing furniture: actual rear clips, open-bottom extrusion, twin cable supports and height collars. No load or wall fastening certification."
    head=collection("01 Main rail, seam and concealed rear hardware",c)
    drops=collection("02 Twin cable hanger units",c)
    bron,_=mat("Richer cinnamon bronze • frosted front and hook fittings",.423,(.352,.217,.126),.59)
    dark,_=mat("Smoky brown • satin rail extrusion",.468,(.164,.128,.098),.52)
    steel,_=mat("Warm steel • cable wires and mounting",.372,(.349,.332,.282),.64)
    shadow,_=mat("Coffee charcoal • inserts and guide end protectors",.612,(.106,.082,.061),.21)
    yz(head,RAIL,[(.45,830.35),(.45,859.95),(1.7,863.2),(15.48,863.2),
       (17.94,861.7),(17.94,831.5),(16.81,830.35),(12.04,830.35),(12.04,833.19),
       (14.81,833.19),(14.81,851.6),(4.31,851.6),(4.31,833.19),(7.18,833.19),
       (7.18,830.35)],-454.0,454.0,dark,.36)
    front(head,"Thin_snap_front_woodtone_collar",rounded(-454.7,454.7,839.05,862.11,3.3),17.30,20.39,
          bron,.64)
    coat_rect(head,"Lower_dark_consistent_reveal",-450.9,450.9,17.39,18.75,834.95,837.15,shadow,r=.63,ed=.2)
    for sign,s in ((-1.,"Left"),(1.,"Right")):
        a,b=sorted((sign*453.7,sign*457.5))
        yz(head,s+"_profile_end_closure",[(.06,831.1),(.06,859.98),(1.1,863.55),(15.6,863.55),
           (19.1,861.8),(20.24,859.35),(20.24,833.21),(18.20,830.21),(1.40,830.21)],a,b,shadow,.51)
    for i,x in enumerate((-376.,-186.,0.,186.,376.),1):mountclip(head,i,x,steel,shadow)
    for s,x,z in GROUPS:hanger(drops,s,x,z,steel,bron,shadow)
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

def posed(sc):
    for tail in ("sliding_head_cap","captured_head_throat","sliding_sling_seating_bush","upper_swage",
                  "continuous_wire","tapered_wire_tip","bored_hook_slider","slider_top_button",
                  "bent_actual_frame_hook","hook_detent_micro_pin"):
        o=sc.objects["Right_"+tail]
        o.location.x+=DRIFT*.001
        if tail in ("bored_hook_slider","slider_top_button","bent_actual_frame_hook","hook_detent_micro_pin"):
            o.location.z+=ADJUST*.001
    bpy.context.view_layer.update()

def bnd(o,i,fn):return 1000.*fn((o.matrix_world@v.co)[i] for v in o.data.vertices)

def clear(o,p,v,l):
    iv=o.matrix_world.inverted()
    h,_,_,_=o.ray_cast(iv@(Vector(p)*.001),(iv.to_3x3()@Vector(v)).normalized(),distance=l*.001)
    return not h

def verify(label):
    sc=bpy.context.scene;obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in sc.objects):
        raise ValueError(f"{len(obs)} parts, expected {EXPECTED}")
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);v=bm.calc_volume(signed=True)
            if bad or v<=0 or any(f.calc_area()<1e-14 for f in bm.faces) or not o.data.uv_layers:
                raise ValueError(f"{n}: open={bad}, volume={v}")
            rows.append((n,raw,bad,round(v,11)))
        finally:bm.free()
    rail=obs[RAIL]
    for x in (-410.,-190.,0.,251.,408.):
        if not clear(rail,(x,Y,805.),(0,0,1),40.):
            raise ValueError("actual lower track passage is blocked")
        close(ray(rail,(x,Y,804.),(0,0,1)).z,851.6,.08,"upper boundary of cavity")
        close(ray(rail,(x,6.36,817.),(0,0,1)).z,830.35,.10,"left track lip")
        close(ray(rail,(x,13.40,817.),(0,0,1)).z,830.35,.10,"right track lip")
    for s,x,z in GROUPS:
        w=obs[s+"_continuous_wire"]
        close(bnd(w,2,max)-bnd(w,2,min),TOP-END,.11,"genuine full-length cable")
        if not clear(obs[s+"_bored_hook_slider"],(x,Y,z-25.),(0,0,1),48.):
            raise ValueError("hook slider is not actually bored")
    mov={n:obs[n].location.copy() for n in obs if n.startswith("Right_") and "end_closure" not in n}
    dst=obs["Right_sliding_head_cap"];hk=obs["Right_bored_hook_slider"]
    xb=bnd(dst,0,max);zb=bnd(hk,2,max)
    try:
        posed(sc)
        close(bnd(dst,0,max)-xb,DRIFT,.12,"right slide translated along rail")
        close(bnd(hk,2,max)-zb,ADJUST,.12,"right hook height changed along wire")
        if not clear(rail,(251.,Y,818.),(0,0,1),23.):
            raise ValueError("relocated hanger reaches rail outside usable passage")
    finally:
        for n,q in mov.items():obs[n].location=q
        bpy.context.view_layer.update()
    bounds=[[min(bnd(o,i,min) for o in obs.values()) for i in range(3)],
            [max(bnd(o,i,max) for o in obs.values()) for i in range(3)]]
    return {"format":label,"passed":True,"parts":rows,"bounds_mm":bounds,"continuous_wire_length_mm":TOP-END,
        "sampled_slider_displacement_mm":DRIFT,"sampled_hook_height_difference_mm":ADJUST,
        "scope":"Geometric inspections only"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));k,j=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or j!=b"JSON":raise ValueError("GLB header")
            q=json.loads(f.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("materials",[]))!=4:
            raise ValueError("expected discrete geometries and four materials")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("missing UV")
        d["glb_materials"]=len(q["materials"])
    print("H026 QA "+json.dumps(d),flush=True)

def stage(sc,with_art):
    c=collection("Photo only • two-dimensional art and deep plaster",sc.collection)
    deep,_=mat("Photo only • warm mineral cinder wall",.851,(.088,.065,.051))
    coat_rect(c,"Photo gallery wall",-1150.,1150.,-40.,-1.38,-285.,1380.,deep,r=10.5,ed=.94)
    if not with_art:return
    wood,_=mat("Photo only • toasted frame art witness",.685,(.146,.082,.046))
    linen,_=mat("Photo only • oat ground art witness",.784,(.343,.268,.183))
    blue,_=mat("Photo only • teal pigment art witness",.790,(.105,.196,.174))
    terr,_=mat("Photo only • clay pigment art witness",.774,(.337,.137,.077))
    x=-190.
    # The blank canvas frame is ancillary; its reverse support aligns with the first hook.
    coat_rect(c,"Photo canvas frame",x-114.,x+114.,12.2,29.6,107.,338.1,wood,r=6.75,ed=.96)
    coat_rect(c,"Photo matte witness",x-100.,x+100.,28.9,30.42,121.,326.,linen,r=3.4,ed=.39)
    front(c,"Photo original blue oval",[(a+x-7.0,b) for a,b in circle(0.,232.,61.,96)],
          30.30,30.90,blue,.13)
    front(c,"Photo original clay motif",[(a+x+19.,b) for a,b in circle(0.,208.,38.,96)],
          30.45,31.04,terr,.13)
    coat_rect(c,"Photo slender rear hanging flange",x-25.,x+25.,17.6,21.6,336.0,340.5,wood,r=1.18,ed=.33)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    if a.view=="installed":posed(sc)
    stage(sc,a.view=="installed")
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        pr=bpy.context.preferences.addons["cycles"].preferences;pr.compute_device_type="OPTIX";pr.refresh_devices()
        if not any(v.type=="OPTIX" for v in pr.devices):raise RuntimeError("OptiX unavailable")
        for v in pr.devices:v.use=v.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.87);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.65
    sc.world=bpy.data.worlds.new("Photo only • soft dim gallery fill");sc.world.use_nodes=True
    k=sc.world.node_tree.nodes["Background"];k.inputs["Color"].default_value=(.429,.453,.477,1.)
    k.inputs["Strength"].default_value=.34
    for pos,power,sz,col in (((-.53,.73,1.21),107.,.43,(1.,.928,.835)),
                              ((.629,.619,.781),64.,.582,(1.,.968,.902)),
                              ((.25,.467,.361),23.,.40,(.892,.937,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(0,.009,.415))
    if a.view=="hero":pos,focus,scale=(.528,1.635,.885),(0,.004,.465),1.105
    elif a.view=="installed":pos,focus,scale=(.465,1.64,.882),(0,.008,.466),1.099
    else:pos,focus,scale=(.272,.495,1.042),(.261,.008,.812),.286
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.001;aim(cam,focus)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
