"""H006 • Onyx shoe-sole mud scraper, an original removable-debris grate.

Physical reference only: cast scraper edge at Esschert Design
https://www.esschertdesignusa.com/product/boot-brush-scraper-scroll-design-cast-iron/
and portable, step-side soil removal at Wearwell
https://www.wearwell.com/catalog/pdf/download/product/188596/
No brush, mat pile, boot-removal fork, foot-support claim, or footwear certification.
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
from h001_bookends import aim, collection, finish_edges, mat, solid
from h002_boot_jack import blank, close, flat, ray, rounded
from h003_mailbox import coat_rect, faceplate
from h004_house_number import circle, punch
from h005_raincoat_valet import sweep

ID="H006"
Y=(-91.,-57.,-23.,11.,45.,79.)
TRAY=("Lift_out_debris_pan","Small_front_pull","Pull_left_post","Pull_right_post")
PARTS=31
REFS=("https://www.esschertdesignusa.com/product/boot-brush-scraper-scroll-design-cast-iron/",
      "https://www.wearwell.com/catalog/pdf/download/product/188596/")

def args():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"])
    p.add_argument("revision")
    p.add_argument("--project-root",required=True,type=Path)
    p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail","service","back"],default="hero")
    p.add_argument("--device",choices=["OPTIX","CPU"],default="OPTIX")
    p.add_argument("--size",type=int,default=1560)
    p.add_argument("--samples",type=int,default=48)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        p.error("revision rNN/rNNN, size 320-3000, samples 4-256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():
        p.error("expected actual project checkout")
    a.asset=root/"assets"/"Studio"/ID
    a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        p.error("output must remain inside local Studio folder")
    return a

def obj(c,n,geom,m,ed=0.):
    o=solid(n,*geom,m,c,(0.,0.))
    if ed:finish_edges(o,ed,.44)
    return o

def edgez(x):
    # 21 mm pitched blunt crests, continuous cast profile (not individual sharp studs).
    t=min(max((abs(x)-110.)/25.,0.),1.)
    wings=t*t*(3.-2.*t)
    u=(x+110.)/21.
    envelope=min(max((116.-abs(x))/14.,0.),1.)
    envelope=envelope*envelope*(3.-2.*envelope)
    return 66.3 - 8.8*wings + 3.2*envelope*(.5-.5*math.cos(math.tau*u))**1.5

def blade_sections(center):
    # Eight-section cast bevel in the cross-profile, with softened lips and distinct
    # web. The tooth rail repeats assymetrically across the working face.
    sections=[]
    for i in range(201):
        x=-145.+290.*i/200
        a=edgez(x)
        k=max(0.,min((abs(x)-126.)/19.,1.0))
        base_tab=max(0.,min((abs(x)-113.)/20.,1.))
        y=center
        q=[
          (x,y-5.6+k*.9,52.00),
          (x,y+5.5-k*.9,52.00),
          (x,y+6.2-k*.9,54.2),
          (x,y+4.2-k*.4,a-1.5),
          (x,y+2.0-k*.2+1.47*base_tab,a),
          (x,y-1.6+k*.2-1.88*base_tab,a),
          (x,y-3.7+k*.4,a-1.4),
          (x,y-6.4+k*.9,54.1),
        ]
        sections.append(q)
    return sections

def liner_rings():
    rings=[]
    for w,y0,y1,r,z in ((111.5,-130.,109.,12.,14.),(115.,-133.,112.,15.,17.),
                         (116.,-134.,113.,16.,35.),(120.,-138.,117.,19.,40.3),
                         (120.,-138.,117.,19.5,41.5),(115.,-133.,112.,15.8,41.8),
                         (112.3,-130.3,109.3,14.,38.2),(111.,-129.,108.,13.0,22.5),
                         (106.,-124.,103.,11.5,18.3)):
        rings.append([(x,y,z) for x,y in rounded(-w,w,y0,y1,r)])
    return rings

def rooflights(sc):
    for xyz,power,sz,col in (((-.36,-.42,.65),34,.59,(1.,.941,.847)),
                             (( .39, .34,.46),19,.38,(1.,.979,.933)),
                             (( .29,-.28,.29), 8,.32,(.895,.934,1.))):
        bpy.ops.object.light_add(type="AREA",location=xyz)
        o=bpy.context.object;o.data.energy=power;o.data.shape="DISK";o.data.size=sz;o.data.color=col
        aim(o,(0,0,.035))

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True)
    ig=a.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system="METRIC"
    scene.unit_settings.length_unit="MILLIMETERS"
    c=collection("H006 • Onyx sole mud scraper",scene.collection)
    c["references"]=list(REFS)
    c["purpose"]="Boot sole scrapes across radiused steel crests; debris falls between rails into closed removable pan"
    c["floor_datum"]="Four rubber pads, Z=0"
    base=collection("01 Frame with isolated feet",c)
    gr=collection("02 Six serrated scrape bars",c)
    pan=collection("03 Lift-away debris pan",c)
    dark,_=mat("Carbon mushroom • cast powder coat",.47,(.113,.094,.079))
    scrape,_=mat("Dark brushed manganese • molded scrape bars",.41,(.208,.171,.134),.64)
    rubber,_=mat("Nitrile brown • non-marking feet",.76,(.077,.063,.051))
    insert,_=mat("Bronzed olive • pressed debris pan",.47,(.164,.179,.142))
    pin,_=mat("Olive bronzed stainless • flush hardware",.37,(.32,.277,.182),.72)
    for side,x in (("L",-139),("R",139)):
        # Cast sides slim upward; the lower flare resists twisting. Four shaped sled
        # caps separate the housing from flooring, no anchor into the building.
        cross=[(x-24.,7.),(x+24.,7.),(x+24.,17.),(x+19.,30.),(x+17.,47.),(x+13.8,52.),
               (x-13.8,52.),(x-17.,47.),(x-19.,30.),(x-24.,17.)]
        v,f,uv=blank(cross,flat(-146.),flat(146.))
        ob=obj(base,"Cast_side_rail_"+side,([(a,d,b) for a,b,d in v],f,uv),dark,1.43)
        ob["height_from_floor_mm"]=52.0
        for k,y in enumerate((-105.,105.),1):
            coat_rect(base,f"Rubber_sled_pad_{side}_{k}",x-20,x+20,y-24,y+24,0,7,rubber,r=6.1,ed=1.1)
        x0,x1=(-124,-105) if side=="L" else (105,124)
        coat_rect(base,"Pan_runner_"+side,x0,x1,-119.,101.,10.,14.,dark,r=2.1,ed=.22)
    coat_rect(base,"Rear_frame_bridge",-120,120,119,139,7,22,dark,r=3.1,ed=.87)
    for k,center in enumerate(Y,1):
        beam=sweep(f"Scrape_row_{k}",blade_sections(center),gr,scrape,False)
        beam["pitch_mm"]=21.
        for f in beam.data.polygons:
            if f.index not in (0,len(beam.data.polygons)-1) and (f.index-1)%8 in (3,4,5): f.use_smooth=True
        for side,x in (("L",-137.),("R",137.)):
            cap=obj(gr,f"Flush_fastener_{k}_{side}",
                    blank(circle(x,center,3.05,32),flat(edgez(x)),flat(edgez(x)+1.15)),pin,.19)
            cut=obj(gr,"temporary hex socket",blank(circle(x,center,1.36,6),
                    flat(edgez(x)+.58),flat(edgez(x)+2.1)),pin)
            punch(cap,cut)
    sweep(TRAY[0],liner_rings(),pan,insert)
    for side,x in (("left",-42.),("right",42.)):
        faceplate(pan,("Pull_left_post" if side=="left" else "Pull_right_post"),
                  x-5,x+5,27.1,37.2,132.3,143.2,2.35,pin,.44)
    faceplate(pan,TRAY[1],-52,52,26.7,37.6,143.2,147.4,4.,pin,.7)
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,export_materials="EXPORT")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def sampled(ob,p,n,max_mm):
    inv=ob.matrix_world.inverted()
    ok,_,_,_=ob.ray_cast(inv@(Vector(p)*.001),
                         (inv.to_3x3()@Vector(n)).normalized(),distance=max_mm*.001)
    return ok

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=PARTS or any(o.type in {"CAMERA","LIGHT"} for o in bpy.context.scene.objects):
        raise ValueError(f"Expected {PARTS} asset only parts; found {len(obs)}, {list(obs)}")
    rows=[]
    for o in obs.values():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
            open_edges=sum(not e.is_manifold for e in bm.edges)
            deg=sum(f.calc_area()<1e-14 for f in bm.faces)
            vol=bm.calc_volume(signed=True)
            if open_edges or deg or vol<=0 or not o.data.uv_layers:
                raise ValueError(f"{o.name} open {open_edges}, degenerate {deg}, signed volume {vol}")
            rows.append({"name":o.name,"raw_open":raw,"checked_open":open_edges,"volume_m3":vol})
        finally:bm.free()
    pan=obs[TRAY[0]]
    rests=[]
    for side,x in (("L",-139.),("R",139.)):
        rail=obs["Cast_side_rail_"+side]
        for k,y in enumerate((-105.,105.),1):
            foot=obs[f"Rubber_sled_pad_{side}_{k}"]
            close(ray(foot,(x,y,-5),(0,0,1)).z,0,.055,"sled ground")
            close(ray(foot,(x,y,27),(0,0,-1)).z,ray(rail,(x,y,-5),(0,0,1)).z,.055,"isolator seats")
        rx=-108. if side=="L" else 108.
        y=-20.
        dz=ray(obs["Pan_runner_"+side],(rx,y,25.),(0,0,-1)).z
        close(ray(pan,(rx,y,2.),(0,0,1)).z,dz,.065,"pan runner bearing")
        for i,y in enumerate(Y,1):
            blade=obs[f"Scrape_row_{i}"]
            top=ray(rail,(x,y,65.),(0,0,-1)).z
            lower=ray(blade,(x,y,40.),(0,0,1)).z
            close(lower,top,.056,"positive blade end bearing")
            rests.append(round(lower,3))
    sample=[]
    for k,y in enumerate(Y,1):
        beam=obs[f"Scrape_row_{k}"]
        for x in (-94.,-48.,-12.,35.,89.):
            h=ray(beam,(x,y,87),(0,0,-1)).z
            close(h,edgez(x),.095,"actual rounded scraping crest")
            sample.append(round(h,3))
    drops=[]
    for y in [(a+b)/2. for a,b in zip(Y[:-1],Y[1:])]:
        for x in (-87.,0.,87.):
            if any(sampled(obs[f"Scrape_row_{j}"],(x,y,91),(0,0,-1),65) for j in range(1,7)):
                raise ValueError("debris gap is obstructed")
            catch=ray(pan,(x,y,91),(0,0,-1)).z
            close(catch,18.3,.09,"soil catches below actual grate gaps")
            drops.append((x,y,round(catch,3)))
    separation=min(rests)-max((o.matrix_world@v.co).z*1000 for n in TRAY for v in obs[n].data.vertices for o in (obs[n],))
    if separation<9.8:raise ValueError(f"removal plane clearance insufficient: {separation}")
    return {"format":label,"passed":True,"parts":rows,"actual_bearing_contacts":len(rests),
            "actual_crest_samples_mm":sample,"debris_gap_shots":drops,
            "minimum_vertical_draw_clearance_mm":round(separation,2),
            "limitations":"No runtime footwear abrasion/cleaning/load capacity tests"}

def audit(a):
    load(a)
    d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12))
            k,typ=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or typ!=b"JSON":raise ValueError("invalid GLB header")
            info=json.loads(f.read(k))
        if len(info.get("meshes",[]))!=PARTS or any("uri" in k for k in info.get("buffers",[])):
            raise ValueError("self-contained individual part meshes required")
        d["embedded_buffer"]=True
    print("H006 QA "+json.dumps(d),flush=True)

def render(a):
    dest=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if dest.exists():raise FileExistsError(dest)
    load(a)
    sc=bpy.context.scene
    if a.view=="service":
        for n in TRAY:sc.objects[n].location.y-=.178
        bpy.context.view_layer.update()
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for d in p.devices:d.use=(d.type=="OPTIX")
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.75);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.exposure=-.25
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.000035))
    m,_=mat("Stage-only • warm graphite limestone",.81,(.31,.281,.241))
    bpy.context.object.data.materials.append(m)
    sc.world=bpy.data.worlds.new("Stage-only • calm daylight")
    sc.world.use_nodes=True
    b=sc.world.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.409,.49,.55,1.);b.inputs["Strength"].default_value=.38
    rooflights(sc)
    bpy.ops.object.camera_add()
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.clip_start=.001
    if a.view=="hero":pos,focus,scale=(.35,-.50,.38),(0,0,.032),.509
    elif a.view=="back":pos,focus,scale=(-.35,.53,.31),(0,0,.029),.506
    elif a.view=="service":pos,focus,scale=(.27,-.62,.48),(0,-.074,.032),.625
    else:pos,focus,scale=(.21,-.34,.30),(.051,-.023,.042),.266
    cam.location=pos;cam.data.ortho_scale=scale;aim(cam,focus)
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=args()
    {"build":build,"audit":audit,"render":render}[a.action](a)
