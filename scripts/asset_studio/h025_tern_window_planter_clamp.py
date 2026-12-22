"""H025 • Tern, original pair of window-sill planter-box support clamps.

First-party functional references:
https://www.achla.com/adproducts/p/clamp-on-railing-flower-box-brackets
https://www.hooksandlattice.com/railing-shelf-bracket-8-25/
https://www.esschertdesign.com/en/new-bring-nature-indoors-with-our-cheerful-window-dressing-range/

Original visual bracket pair: folded sill saddles, pressure feet, lower cradles
and bored braces. No real-world edge-mounting, load or anti-fall certification.
The example sill/planter are local photography only, never part of the asset.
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
from h004_house_number import annulus,circle,punch
from h005_raincoat_valet import sweep

ID="H025"
REFS=("https://www.achla.com/adproducts/p/clamp-on-railing-flower-box-brackets",
      "https://www.hooksandlattice.com/railing-shelf-bracket-8-25/",
      "https://www.esschertdesign.com/en/new-bring-nature-indoors-with-our-cheerful-window-dressing-range/")
SIDE=(("L",-154.),("R",154.))
EXPECTED=44
SILL_TOP=200.15
SILL_BOTTOM=163.2
BED=110.2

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
    if ed:finish_edges(o,ed,.49)
    return o

def yz(c,n,pts,x0,x1,m,ed=0.):
    v,f,u=blank(pts,flat(x0),flat(x1))
    return part(c,n,([(d,y,z) for y,z,d in v],f,u),m,ed)

def puck(c,n,x,y,r,z0,z1,m,ed=0.,q=64,inside=None):
    if inside is None:q0=blank(circle(x,y,r,q),flat(z0),flat(z1))
    else:q0=annulus(x,y,r,inside,z0,z1,q)
    return part(c,n,q0,m,ed)

def bolt(c,n,x,y,z0,z1,m):
    ns=48;N=118
    rr=[]
    for i in range(N):
        t=i/(N-1);z=z0+(z1-z0)*t
        row=[]
        for j in range(ns):
            a=math.tau*j/ns;ph=(t*11.0-j/ns)%1.
            peak=.45*max(0.,1.-abs(ph-.47)*4.6)
            r=3.55+peak*min(1.,10.*t,10.*(1.-t))
            row.append((x+r*math.cos(a),y+r*math.sin(a),z))
        rr.append(row)
    return sweep(n,rr,c,m,True)

def cast_knob(c,n,x,y,m):
    rr=[]
    for z,r,sc in ((118.,10.02,.72),(119.22,13.52,.70),(122.4,14.14,.76),
                   (128.3,14.14,.76),(131.6,12.7,.77),(132.7,9.8,.78)):
        rr.append([(x+(r+sc*math.cos(6.*t))*math.cos(t),y+(r+sc*math.cos(6.*t))*math.sin(t),z)
                   for i in range(72) for t in (math.tau*i/72.,)])
    return sweep(n,rr,c,m,True)

def axial_cap(c,n,x,y,z,m):
    rr=[]
    for d,r in ((-2.9,4.45),(-1.9,5.1),(1.9,5.1),(2.9,4.45)):
        rr.append([(x+d,y+a,z+b) for a,b in circle(0.,0.,r,12)])
    return sweep(n,rr,c,m,False)

def picture_bracket(c,s,x,body,brace,soft,metal,brown):
    # Body wraps the sample wooden sill and leaves space for the lower pressure shoe.
    collar=[(-60.6,155.),(-56.15,155.),(-56.15,196.),(-54.,200.36),(52.5,200.36),
       (56.25,196.61),(56.25,58.0),(61.1,58.0),(61.1,197.8),(57.91,202.21),
       (53.1,205.0),(-54.6,205.0),(-58.13,203.24),(-60.6,199.8)]
    yz(c,s+"_continuous_folded_sill_saddle",collar,x-15.2,x+15.2,body,.71)
    for y,n in ((-29.0,"back"),(22.,"front")):
        coat_rect(c,s+"_"+n+"_nonmarring_top_pad",x-13.3,x+13.3,y-12.1,y+12.1,200.15,200.72,
                  soft,r=3.6,ed=.15)
    coat_rect(c,s+"_inner_rear_edge_protection",x-13.5,x+13.5,-56.40,-55.36,168.5,195.6,soft,r=.46,ed=.16)
    lower=[(56.7,137.3),(-29.1,137.3),(-34.,140.),(-34.,143.9),(-29.,146.2),(55.8,146.2),
           (57.1,148.1),(57.1,169.),(61.2,169.),(63.1,166.),(63.1,141.3)]
    jaw=yz(c,s+"_sliding_lower_cast_jaw",lower,x-12.8,x+12.8,brace,.64)
    die=puck(c,"Temporary_pressure_screw_housing",x,-14.7,4.12,135.45,148.5,metal)
    punch(jaw,die)
    for z in (147.5,160.7):axial_cap(c,s+"_side_clamp_adjuster_"+str(z),x+15.8,59.1,z,metal)
    y=-14.7
    bolt(c,s+"_pressure_screw",x,y,127.,158.00,metal)
    cast_knob(c,s+"_hand_knob",x,y,brown)
    puck(c,s+"_knob_hub_trim_disc",x,y,8.05,132.32,134.28,metal,.51)
    puck(c,s+"_floating_jaw_swivel",x,y,5.58,151.92,159.01,metal,.33)
    puck(c,s+"_broad_clamping_face",x,y,12.8,157.41,162.15,brace,.52)
    puck(c,s+"_cushioned_clamping_pad",x,y,12.28,161.63,SILL_BOTTOM,soft,.33)
    # Single low tray cradle with radiused toes from back buttress to front lip.
    shelf=[(57.,98.6),(235.,98.6),(241.0,99.83),(246.4,104.4),(247.3,131.9),(249.0,135.2),
         (252.6,135.2),(254.0,132.1),(252.4,102.6),(249.1,98.1),(244.9,94.97),(235.,93.85),
         (57.,93.85)]
    yz(c,s+"_formed_long_planter_cradle",shelf,x-19.8,x+19.8,body,.63)
    detail=[(60.,60.),(61.6,99.),(178.,98.3),(183.5,95.6),(177.4,91.7),(66.4,59.)]
    gusset=yz(c,s+"_reinforcement_open_web_gusset",detail,x-4.,x+4.,brace,.70)
    cutter=yz(c,"Temporary_gusset_triangle_window",[(70.8,67.9),(71.22,88.92),
           (151.6,88.92),(148.1,86.5)],x-5.7,x+5.7,brace)
    punch(gusset,cutter)
    for i,y in enumerate((94.,166.,224.),1):
        coat_rect(c,s+"_raised_bearing_stripe_"+str(i),x-15.4,x+15.4,y-8.1,y+8.1,
                  98.14,101.2,soft,r=3.6,ed=.42)
    for i,y in enumerate((108.,204.),1):
        coat_rect(c,s+"_raised_cork_planter_pad_"+str(i),x-13.2,x+13.2,y-14.5,y+14.5,
                  99.70,BED,soft,r=4.8,ed=1.05)
    # Stud caps at the visible side of the original forged cradle profile.
    for i,z in enumerate((81.7,91.4),1):axial_cap(c,s+"_gusset_side_rivet_"+str(i),x+5.6,64.7,z,metal)

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True);ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H025 Tern • pair of planter-box clamp supports",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Scale model. Two independent folded steel cradles with pressure shoes; photography adds a nominal sill and empty sample box. No roof/window installation, load, falling-object or hardware certification."
    pine,_=mat("Dusted olive green • powder-coated saddle and cradle",.441,(.207,.266,.194),.34)
    deep,_=mat("Smoked forest green • clamp jaw and web gusset",.478,(.144,.197,.146),.41)
    soft,_=mat("Biscuit charcoal • cork/elastomer shoe surfaces",.732,(.239,.164,.103))
    nickel,_=mat("Warm nickel • threaded press hardware",.367,(.404,.366,.307),.65)
    brown,_=mat("Dark cognac • six-lobed knob shell",.592,(.220,.136,.081))
    for s,x in SIDE:
        pair=collection("Left bracket" if s=="L" else "Right bracket",c)
        picture_bracket(pair,s,x,pine,deep,soft,nickel,brown)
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

def clear(o,p,vec,d):
    iv=o.matrix_world.inverted()
    h,_,_,_=o.ray_cast(iv@(Vector(p)*.001),(iv.to_3x3()@Vector(vec)).normalized(),distance=d*.001)
    return not h

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} parts vs {EXPECTED}")
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
            bad=sum(not e.is_manifold for e in bm.edges);v=bm.calc_volume(signed=True)
            if bad or v<=0 or any(f.calc_area()<1.e-14 for f in bm.faces) or not o.data.uv_layers:
                raise ValueError(f"{n}: open={bad}, volume={v}")
            rows.append((n,raw,bad,round(v,11)))
        finally:bm.free()
    checks=[]
    for s,x in SIDE:
        hi=ray(obs[s+"_front_nonmarring_top_pad"],(x,22.,185.),(0,0,1)).z
        low=ray(obs[s+"_cushioned_clamping_pad"],(x,-14.7,183.),(0,0,-1)).z
        close(hi,SILL_TOP,.09,"upper pressure plane")
        close(low,SILL_BOTTOM,.09,"lower pressure plane")
        for i,y in ((1,108.),(2,204.)):
            p=ray(obs[s+"_raised_cork_planter_pad_"+str(i)],(x,y,140.),(0,0,-1)).z
            close(p,BED,.09,"four independent bearing planes")
        if not clear(obs[s+"_reinforcement_open_web_gusset"],(x-9.,95.,85.),(1,0,0),20.):
            raise ValueError("triangular brace is not genuinely relieved")
        if not clear(obs[s+"_continuous_folded_sill_saddle"],(x,8.,189.),(0,0,-1),25.):
            raise ValueError("clear sill recess blocked by casting")
        checks.append((s,round(low,3),round(hi,3)))
    bounds=[[min(bound(o,i,min) for o in obs.values()) for i in range(3)],
            [max(bound(o,i,max) for o in obs.values()) for i in range(3)]]
    return {"format":label,"passed":True,"parts":rows,"bounds_mm":bounds,"clamp_faces_mm":checks,
            "equal_planter_bearing_plane_mm":BED,"scope":"Geometry only, not installation or load tests"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));k,j=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or j!=b"JSON":raise ValueError("GLB header")
            q=json.loads(f.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("materials",[]))!=5:
            raise ValueError("expected independent geometry and five PBR materials")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("missing UV")
        d["glb_materials"]=len(q["materials"])
    print("H025 QA "+json.dumps(d),flush=True)

def stage(sc,a):
    c=collection("Photo only • window-profile demo",sc.collection)
    plaster,_=mat("Photo only • low-contrast warm textured surround",.84,(.115,.079,.054))
    wood,_=mat("Photo only • medium smoked cedar sill",.694,(.188,.122,.074))
    stone,_=mat("Photo only • dark mineral backing plane",.88,(.078,.077,.061))
    coat_rect(c,"Photo actual sill-contact witness",-349.,349.,-54.,55.,SILL_BOTTOM,SILL_TOP,wood,r=3.2,ed=1.1)
    coat_rect(c,"Photo rear simple recessed surround",-465.,465.,-158.,-139.,-99.,417.,plaster,r=10.,ed=1.5)
    coat_rect(c,"Photo safe visual ground",-841.,841.,-291.,618.,-31.,.0,stone,r=20.,ed=1.0)
    if a.view!="installed":return
    ceramic,_=mat("Photo only • warm clay planter cross-section witness",.656,(.278,.128,.078))
    shape=[(254.,73.,239.,8.1,BED),(266.,67.,245.,10.2,114.2),(283.,63.,248.,11.3,169.),
           (283.8,62.1,248.9,12.1,177.),(279.1,66.8,244.2,10.2,177.),
           (275.7,70.5,240.3,9.6,169.),(258.,78.3,233.2,8.2,121.2)]
    ring=[[(x,y,z) for x,y in rounded(-w,w,y0,y1,r)] for w,y0,y1,r,z in shape]
    sweep("Photo empty terracotta planter only",ring,c,ceramic,False)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    stage(sc,a)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        pr=bpy.context.preferences.addons["cycles"].preferences;pr.compute_device_type="OPTIX";pr.refresh_devices()
        if not any(d.type=="OPTIX" for d in pr.devices):raise RuntimeError("OptiX unavailable")
        for d in pr.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.76);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.22
    sc.world=bpy.data.worlds.new("Photo only • silent outdoor ambient");sc.world.use_nodes=True
    k=sc.world.node_tree.nodes["Background"];k.inputs["Color"].default_value=(.40,.452,.479,1.)
    k.inputs["Strength"].default_value=.37
    for pos,power,sz,col in (((-.431,.572,.521),100.,.43,(1.,.931,.837)),
                              ((.57,.54,.419),63.,.49,(1.,.972,.901)),
                              ((.284,.352,.059),27.,.26,(.879,.937,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(0.,.090,.137))
    if a.view=="hero":pos,focus,scale=(.50,.669,.461),(0.,.083,.136),.645
    elif a.view=="detail":pos,focus,scale=(.564,.322,.296),(.154,.059,.152),.336
    else:pos,focus,scale=(.556,.758,.389),(0.,.104,.141),.722
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.001;aim(cam,focus)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
