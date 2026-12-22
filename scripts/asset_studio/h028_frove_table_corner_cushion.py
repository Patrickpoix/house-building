"""H028 • Frove, original corner cushion visual model.

First-party category/form references, not copied geometry:
https://www.ikea.com/jp/en/p/undvika-corner-bumper-white-00349024/
https://consumercare.safety1st.com/s/product/hs209/01tf4000000TSoXAAW?language=en_US

Rounded shell with genuine wrap-around furniture recess and independent
compliant-looking contact skins. Visual prop only; not child-safety, adhesion,
impact or material-health certification or advice for a real childproofing job.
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
from h004_house_number import punch
from h005_raincoat_valet import sweep

ID="H028"
REFS=("https://www.ikea.com/jp/en/p/undvika-corner-bumper-white-00349024/",
      "https://consumercare.safety1st.com/s/product/hs209/01tf4000000TSoXAAW?language=en_US")
SHELL="Moulded_two_wing_cavity_shell"
ANCHOR="Inner_top_contact_patch"
EXPECTED=10
BASE=[(-14.0,-3.95),(-10.4,-13.0),(.5,-17.5),(15.2,-17.38),(32.4,-13.94),(48.7,-10.8),
      (58.9,-5.08),(60.9,1.5),(55.3,11.2),(44.5,19.9),(32.0,27.7),(25.1,34.5),
      (18.38,46.58),(7.93,56.03),(-1.82,58.55),(-10.08,52.26),(-13.80,42.6),
      (-17.9,24.9),(-18.45,8.9)]

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"]);p.add_argument("revision")
    p.add_argument("--project-root",required=True,type=Path);p.add_argument("--format",choices=["blend","glb"],default="blend")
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
    o=solid(n,*vfu,m,c,(0.,0.))
    if ed:finish_edges(o,ed,.51)
    return o

def catr():
    v=[]
    for i in range(len(BASE)):
        rows=[BASE[j%len(BASE)] for j in (i-1,i,i+1,i+2)]
        for k in range(7):
            t=k/7.
            v.append(tuple(.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)
                           for a,b,c,d in zip(*rows)))
    return v

def mould(c,m):
    p=catr();rings=[]
    for z,q,x0,y0 in ((-24.1,.842,-.6,-.33),(-23.1,.888,-.42,-.22),(-20.4,.941,-.11,0.),
          (-16.6,.991,0.,0.),(-10.1,1.018,0.,0.),(-3.0,1.020,0.,0.),
          (2.7,1.008,0.,0.),(5.91,.981,0.,0.),(8.73,.925,.21,.18),(10.35,.841,.58,.37),
          (11.42,.705,.93,.79),(11.99,.483,1.9,1.51),(12.16,.22,2.22,2.20)):
        rings.append([(8.+(x-8.)*q+x0,8.+(y-8.)*q+y0,z) for x,y in p])
    ob=sweep(SHELL,rings,c,m,False)
    for face in ob.data.polygons:face.use_smooth=len(face.vertices)==4
    cut=coat_rect(c,"Temporary_tabletop_corner_negative",-.64,108.,-.64,108.,-34.0,.83,m,r=2.64,ed=.42)
    punch(ob,cut)
    return ob

def top_patch(c,m):
    p=[(4.25,1.31),(29.8,1.31),(24.7,6.1),(15.1,13.9),(6.52,25.2),(1.33,29.7),
       (1.21,6.44),(1.30,3.11)]
    return part(c,ANCHOR,blank(p,flat(.15),flat(1.04)),m,.21)

def inner_wings(c,m,skin):
    coat_rect(c,"X_inside_soft_wall_strip",-.89,-.19,7.7,38.1,-17.67,-3.25,skin,r=.28,ed=.17)
    coat_rect(c,"Y_inside_soft_wall_strip",7.7,38.1,-.89,-.19,-17.67,-3.25,skin,r=.28,ed=.17)
    for k,z in enumerate((-15.3,-9.55,-4.65),1):
        coat_rect(c,"X_fine_compliance_ridge_"+str(k),-.45,.22,11.9,32.19,z-.59,z+.59,m,r=.24,ed=.13)
        coat_rect(c,"Y_fine_compliance_ridge_"+str(k),11.9,32.19,-.45,.22,z-.59,z+.59,m,r=.24,ed=.13)

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True);ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H028 Frove • compliant corner cushion visual",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Original household visual accessory with real open fitting recess, smooth bulbous outer shape and distinct lining. No safety, adhesion or performance claims."
    outside=collection("01 Moulded pocket shell",c)
    lin=collection("02 Concealed inner contact patches",c)
    ochre,bs=mat("Caramel clay • soft-touch moulded outer skin",.582,(.301,.133,.087))
    bs.inputs["Coat Weight"].default_value=.045;bs.inputs["Coat Roughness"].default_value=.61
    ad,_=mat("Warm ochre-gray • upper retention insert",.712,(.208,.131,.087))
    graphite,_=mat("Dark clay • soft interior liner surfaces",.714,(.151,.082,.059))
    mould(outside,ochre);top_patch(lin,ad);inner_wings(lin,ad,graphite)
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

def bound(o,i,fn):return 1000.*fn((o.matrix_world@v.co)[i] for v in o.data.vertices)

def clear(o,p,d,l):
    a=o.matrix_world.inverted()
    hit,_,_,_=o.ray_cast(a@(Vector(p)*.001),(a.to_3x3()@Vector(d)).normalized(),distance=l*.001)
    return not hit

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} parts, expected {EXPECTED}")
    parts=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);v=bm.calc_volume(signed=True)
            if bad or not o.data.uv_layers or v<=0 or any(f.calc_area()<1e-14 for f in bm.faces):
                raise ValueError(f"{n}: open={bad}, volume={v}")
            parts.append((n,raw,bad,round(v,11)))
        finally:bm.free()
    s=obs[SHELL];cav=[]
    for x,y in ((8.,8.),(18.,10.),(10.,18.),(23.,4.),(4.,23.)):
        if not clear(s,(x,y,-31.),(0,0,1),28.):raise ValueError("recess does not admit tabletop witness")
        hit=ray(s,(x,y,-12.),(0,0,1)).z
        close(hit,.83,.09,"genuine pocket ceiling")
        cav.append(round(hit,3))
    hx=ray(s,(9.,21.,-11.),(-1,0,0)).x
    hy=ray(s,(21.,9.,-11.),(0,-1,0)).y
    close(hx,-.64,.09,"first interior wing")
    close(hy,-.64,.09,"second interior wing")
    if bound(s,0,min)>-16. or bound(s,1,min)>-15.:raise ValueError("corner has little outward overhang")
    if not 11.5<bound(s,2,max)<13.:raise ValueError("top pad projection mismatch")
    b=[[min(bound(o,i,min) for o in obs.values()) for i in range(3)],
       [max(bound(o,i,max) for o in obs.values()) for i in range(3)]]
    return {"format":label,"passed":True,"parts":parts,"bounds_mm":b,"corner_inner_planes_mm":[hx,hy],
            "inside_ceiling_samples":cav,"scope":"Geometry only, not attachment, installation or child safety"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));k,j=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or j!=b"JSON":raise ValueError("GLB header")
            q=json.loads(f.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("materials",[]))!=3:
            raise ValueError("closed parts or PBR colors missing")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("UV not available")
        d["glb_materials"]=len(q["materials"])
    print("H028 QA "+json.dumps(d),flush=True)

def stage(sc,held):
    c=collection("Photo only • tonal macro studio",sc.collection)
    if held:
        wood,b=mat("Photo only • fumed black walnut sample",.706,(.114,.081,.053))
        n=wood.node_tree.nodes;t=wood.node_tree.links
        tc=n.new("ShaderNodeTexCoord");m=n.new("ShaderNodeVectorMath");m.operation="MULTIPLY"
        m.inputs[1].default_value=(4.,92.,41.);t.new(tc.outputs["Generated"],m.inputs[0])
        q=n.new("ShaderNodeTexNoise");q.inputs["Scale"].default_value=5.;q.inputs["Detail"].default_value=2.8
        t.new(m.outputs[0],q.inputs["Vector"])
        r=n.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position=.14;r.color_ramp.elements[0].color=(.053,.034,.021,1.)
        r.color_ramp.elements[1].position=.88;r.color_ramp.elements[1].color=(.167,.114,.071,1.)
        t.new(q.outputs["Fac"],r.inputs[0]);t.new(r.outputs[0],b.inputs["Base Color"])
        coat_rect(c,"Photo flush nominal square tabletop witness",.23,173.,.23,173.,-23.4,0.,wood,r=2.68,ed=.64)
    ink,_=mat("Photo only • dark soft stone background",.858,(.061,.063,.050))
    if held:coat_rect(c,"Photo distant horizontal stand",-400,400,-435,465,-63.0,-58.7,ink,r=4.79,ed=.98)
    else:coat_rect(c,"Photo higher ground behind open pocket",-390,390,-425,455,34.,39.3,ink,r=4.79,ed=.98)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    held=a.view=="hero";stage(sc,held)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(v.type=="OPTIX" for v in p.devices):raise RuntimeError("OptiX unavailable")
        for v in p.devices:v.use=v.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.83);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-2.04
    sc.world=bpy.data.worlds.new("Photo only • sparse ambient");sc.world.use_nodes=True
    q=sc.world.node_tree.nodes["Background"];q.inputs["Color"].default_value=(.405,.431,.456,1.)
    q.inputs["Strength"].default_value=.33
    sign=1. if held else -1.
    for pos,power,sz,col in (((-.080,-.116,sign*.113),4.8,.106,(1.,.925,.835)),
                              ((.120,-.053,sign*.080),2.8,.107,(1.,.970,.902)),
                              ((-.051,.105,sign*.052),1.21,.083,(.884,.929,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(.013,.013,-.006))
    if held:pos,focus,scale=(-.105,-.126,.092),(.024,.028,-.006),.142
    else:pos,focus,scale=(.069,.078,-.113),(.014,.016,-.007),.121
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.00035;aim(cam,focus)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
