"""H005 • Ameno raincoat drip valet, warm-modern entry item.

Sources for separate topics, not copied product geometry:
https://theyamazakihome.com/collections/shoe-and-coat-racks/products/plain-coat-rack
(weight toward foot, gentle wood garment contact) and
https://www.yamazakihome.com/en/products/h10314
(removable drip handling and ventilation principle). Original wide permanent
shoulder cradle and swept gather pan, expressly not an umbrella holder, shoe
tray, clothing hook or generic laundry rack. No structural/waterproof ratings.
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
from h002_boot_jack import blank, close, flat, material_beech, ray, rounded
from h003_mailbox import coat_rect, faceplate
from h004_house_number import annulus, circle, punch

ID="H005"
MIDY=-27.
SHOULDER_X=229.
RAKE=.043
REFS=("https://theyamazakihome.com/collections/shoe-and-coat-racks/products/plain-coat-rack",
      "https://www.yamazakihome.com/en/products/h10314")
SLIDE=("Deep_drawn_catch_cassette","Cassette_pull","Cassette_pull_post_L","Cassette_pull_post_R")
EXPECTED=15

def args():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"])
    p.add_argument("revision")
    p.add_argument("--project-root",required=True,type=Path)
    p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail","service","shoulder"],default="hero")
    p.add_argument("--device",choices=["OPTIX","CPU"],default="OPTIX")
    p.add_argument("--size",type=int,default=1560)
    p.add_argument("--samples",type=int,default=48)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        p.error("revision rNN/rNNN, size 320-3000, samples 4-256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():p.error("expected actual project root")
    a.asset=root/"assets"/"Studio"/ID
    a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        p.error("output must remain within local Studio")
    return a

def model(c,name,p,m,ed=0.):
    ob=solid(name,*p,m,c,(0.,0.))
    if ed:finish_edges(ob,ed,.42)
    return ob

def sweep(name,sections,c,m,smooth=True):
    k=len(sections[0])
    n=len(sections)
    verts=[v for r in sections for v in r]
    faces=[tuple(reversed(range(k)))]
    uv=[[(.5+.2*math.cos(math.tau*i/k),.5+.2*math.sin(math.tau*i/k)) for i in range(k-1,-1,-1)]]
    lens=[0.]
    means=[tuple(sum(row[i] for row in s)/k for i in range(3)) for s in sections]
    for a,b in zip(means[:-1],means[1:]):lens.append(lens[-1]+math.dist(a,b))
    for i in range(n-1):
        for j in range(k):
            t=(j+1)%k
            faces.append((i*k+j,i*k+t,(i+1)*k+t,(i+1)*k+j))
            u,v=.44*j/k,.44*(j+1)/k
            uv.append([(u,lens[i]/330),(v,lens[i]/330),
                       (v,lens[i+1]/330),(u,lens[i+1]/330)])
    faces.append(tuple((n-1)*k+i for i in range(k)))
    uv.append([(.5+.2*math.cos(math.tau*i/k),.5+.2*math.sin(math.tau*i/k)) for i in range(k)])
    ob=model(c,name,(verts,faces,uv),m)
    if smooth:
        for f in ob.data.polygons:f.use_smooth=(f.index not in (0,len(faces)-1))
    return ob

def rail_axis():
    sections=[(210.,34.,0.,-1.),(210.,1603.,0.,-1.)]
    # Flow tangent from vertical into the forward-facing horizontal top arm.
    for i in range(1,25):
        t=math.pi*i/48
        sections.append((154.+56.*math.cos(t),1603.+56.*math.sin(t),-math.sin(t),math.cos(t)))
    sections.append((MIDY-16.,1659.,-1.,0.))
    return sections

def bent_rail():
    sections=[]
    for y,z,dy,dz in rail_axis():
        if z<=1603.:dy,dz=0.,1.
        ring=[]
        for i in range(48):
            v=math.tau*i/48
            ring.append((17.2*math.cos(v), y-17.2*dz*math.sin(v), z+17.2*dy*math.sin(v)))
        sections.append(ring)
    return sections

def profile(x):
    a=abs(x)/SHOULDER_X
    cy=MIDY+(.14*x*x/SHOULDER_X)
    cz=1596.5 - 50.*a - 50.*a*a + 8.*a**10
    rz=15.6 - 1.6*a + 4.5*a*a
    ry=31.-7.5*a+2.*a*a
    return cy,cz,ry,rz

def shoulders():
    sections=[]
    for i in range(73):
        x=-SHOULDER_X+2.*SHOULDER_X*i/72
        y,z,ry,rz=profile(x)
        taper=.56+.44*math.sin(min(1.,(SHOULDER_X-abs(x))/14.)*math.pi/2)
        sections.append([(x,y+ry*taper*math.cos(math.tau*j/48),z+rz*taper*math.sin(math.tau*j/48)) for j in range(48)])
    return sections

def floor_inside(x,y): return 53.2+RAKE*(y+206.)

def cassette(c,m):
    # Fabricated basin as a single closed loft. Interior plane is lower at front.
    shape=[
      (288.,-212.,154.,16.,flat(46.)),
      (292.,-216.,158.,19.,flat(49.)),
      (294.,-218.,160.,21.,flat(80.8)),
      (298.,-222.,164.,23.,flat(87.5)),
      (299.,-223.,165.,23.5,flat(89.5)),
      (295.,-219.,161.,21.5,flat(90.0)),
      (290.,-214.,156.,19.,flat(86.5)),
      (287.3,-211.3,153.3,17.,lambda x,y:floor_inside(x,y)+4.5),
      (282.,-206.,148.,14.7,floor_inside),
    ]
    verts=[]
    for w,y0,y1,r,z in shape:verts.append([(x,y,z(x,y)) for x,y in rounded(-w,w,y0,y1,r)])
    ob=sweep(SLIDE[0],verts,c,m,False)
    for f in ob.data.polygons:f.use_smooth=(f.index not in (0,len(ob.data.polygons)-1))
    return ob

def make(a):
    a.asset.mkdir(parents=True,exist_ok=True)
    ig=a.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.unit_settings.system="METRIC"
    sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H005 • Ameno raincoat drip valet",sc.collection)
    c["references"]=list(REFS)
    c["design"]="Permanent vented broad-shape support, open air around wet raincoat, inclined collection floor and removable one-piece cassette"
    c["preview_partial_pull_mm"]=233
    stand=collection("01 Weighted gallows frame",c)
    shoulder=collection("02 Vented garment former",c)
    basin=collection("03 Sloped pull-out basin",c)
    cream,_=mat("Mineral oat • satin powder coated steel",.43,(.52,.445,.339))
    muted,_=mat("Muted forest green • molded basin",.39,(.164,.224,.174))
    dark,_=mat("Soft warm rubber • isolated base pads",.74,(.107,.080,.061))
    brass,_=mat("Light matte brass • turned connection",.348,(.53,.407,.243),.8)
    wood=material_beech(a.out)
    wood.name="Honey beech • ventilated shoulder block"
    for im in bpy.data.images:
        if im.name.startswith("H002 Beech"):im.name=im.name.replace("H002 Beech","H005 Beech")
    coat_rect(stand,"Weighted_plate",-324,324,-252,254,6,34,cream,r=45,ed=1.65)
    for i,(x,y) in enumerate(((-268,-202),(268,-202),(-268,198),(268,198)),1):
        coat_rect(stand,f"Rubber_floor_pad_{i}",x-24,x+24,y-16,y+16,0,6,dark,r=7.0,ed=.85)
    sweep("Continuous_bent_gallows",bent_rail(),stand,cream)
    v=annulus(0,210,25.9,17.34,34.,56.,56)
    model(stand,"Load_spreading_base_collar",v,brass,.68)
    for side,x in (("L",-288.5),("R",288.5)):
        coat_rect(stand,"Cassette_bearing_rail_"+side,x-7.,x+7.,-192,129,34,46,cream,r=4.,ed=.5)
    model(shoulder,"Brass_shoulder_hanger_spindle",
          blank(circle(0,MIDY,8.75,48),flat(1611.75),flat(1643.0)),brass,.45)
    ob=sweep("Sculpted_vented_beech_shoulder",shoulders(),shoulder,wood)
    for x in (-151.,-81.,81.,151.):
        z=profile(x)[1]
        cut=faceplate(shoulder,"temporary vent tool",x-16,x+16,z-3.7,z+3.7,-30,69,2.8,wood)
        punch(ob,cut)
    finish_edges(ob,.49,.44)
    cassette(basin,muted)
    for side,x in (("L",-55),("R",55)):
        faceplate(basin,"Cassette_pull_post_"+side,x-8,x+8,66.0,84.0,216.0,239.4,3.55,brass,.43)
    faceplate(basin,"Cassette_pull",-68,68,66.,84.,239.4,245.2,4.9,brass,.72)
    # Closed watertight-like surface topology; no real-world water-pressure guarantee.
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,
                              export_materials="EXPORT",export_image_format="AUTO")

def load(a):
    f=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(f))
    bpy.context.view_layer.update()

def limit(ob,p,v,mm):
    inv=ob.matrix_world.inverted()
    return ob.ray_cast(inv@(Vector(p)*.001),(inv.to_3x3()@Vector(v)).normalized(),distance=mm*.001)[0]

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type in {"CAMERA","LIGHT"} for o in bpy.context.scene.objects):
        raise ValueError(f"Expected {EXPECTED} mesh parts, got {len(obs)} {list(obs)}")
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
            op=sum(not e.is_manifold for e in bm.edges)
            bad=sum(f.calc_area()<1e-14 for f in bm.faces)
            vol=bm.calc_volume(signed=True)
            if op or bad or vol<=0. or not o.data.uv_layers:
                raise ValueError(f"{n}: open {op}, degenerate {bad}, volume {vol}")
            rows.append({"name":n,"raw_open":raw,"checked_open":op,"closed_m3":vol})
        finally:bm.free()
    base=obs["Weighted_plate"]
    for i,(x,y) in enumerate(((-268,-202),(268,-202),(-268,198),(268,198)),1):
        part=obs[f"Rubber_floor_pad_{i}"]
        close(ray(part,(x,y,-6),(0,0,1)).z,0.,.05,"floor rubber contact")
        close(ray(part,(x,y,13),(0,0,-1)).z,ray(base,(x,y,-7),(0,0,1)).z,.05,"pad/base mating")
    top=obs["Sculpted_vented_beech_shoulder"]
    for x in (-151.,-81.,81.,151.):
        z=profile(x)[1]
        if limit(top,(x,-74,z),(0,1,0),180): raise ValueError(f"Vent cut missing at x {x}")
        if not limit(top,(x,-74,z+9),(0,1,0),180): raise ValueError(f"Vent bridge missing at x {x}")
    center=ray(top,(0,MIDY,1649),(0,0,-1)).z
    ends=[ray(top,(x,profile(x)[0],1575),(0,0,-1)).z for x in (-211.,211.)]
    if not all(68<=center-hi<=104 for hi in ends):raise ValueError("Garment former shape has insufficient anatomical slope")
    joint=ray(obs["Brass_shoulder_hanger_spindle"],(0,MIDY,1590),(0,0,1)).z
    close(center,joint,.42,"hanger crown is connected")
    bowl=obs[SLIDE[0]]
    witnesses=[]
    for x in (-235.,0.,235.):
        for y in (-143.,-28.,93.):
            hit=ray(bowl,(x,y,310),(0,0,-1)).z
            close(hit,floor_inside(x,y),.12,"drip projection to actual sloped cassette")
            witnesses.append([x,y,round(hit,3)])
    span=148.+206.
    fall=span*RAKE
    if not 13.0<=fall<=17.0:raise ValueError("cassette sump pitch")
    # Cabinet support/clearance follows directly from measured opposing geometry.
    rail=[]
    for x,side in ((-286.5,"L"),(286.5,"R")):
        z0=ray(obs["Cassette_bearing_rail_"+side],(x,-40.,74.),(0,0,-1)).z
        z1=ray(bowl,(x,-40.,35.),(0,0,1)).z
        close(z0,z1,.045,"cassette on runner")
        rail.append(round(z0,2))
    return {"format":label,"passed":True,"components":rows,"vent_paths":4,"floor_pads":4,
            "support_and_pour_witness_mm":witnesses,"pan_floor_fall_mm":round(fall,3),
            "runner_seats_mm":rail,"scope":"static geometric proxies only; no load, waterproof pressure or tip certification"}

def audit(a):
    load(a)
    d=verify(a.format)
    if a.format=="blend":
        imgs=[i for i in bpy.data.images if i.name.startswith("H005 Beech")]
        if len(imgs)!=3 or any(not i.packed_file or tuple(i.size)!=(2048,2048) for i in imgs):
            raise ValueError("native beech maps not packed")
        d["packed_maps"]=len(imgs)
    else:
        f=a.out/(ID+".glb")
        with f.open("rb") as stream:
            h,v,n=struct.unpack("<4sII",stream.read(12))
            m,t=struct.unpack("<I4s",stream.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or t!=b"JSON":raise ValueError("GLB header")
            data=json.loads(stream.read(m))
        maps=data.get("images",[])
        if len(data.get("meshes",[]))!=EXPECTED or len(maps)<3 or any("bufferView" not in im for im in maps):
            raise ValueError("GLB editable part count / embedded maps")
        d["embedded_maps"]=len(maps)
    print("H005 QA "+json.dumps(d),flush=True)

def render(a):
    png=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if png.exists():raise FileExistsError(png)
    load(a)
    sc=bpy.context.scene
    if a.view=="service":
        for n in SLIDE:
            ob=sc.objects[n]
            ob.location.y-=.233
        bpy.context.view_layer.update()
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences
        p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for d in p.devices:d.use=(d.type=="OPTIX")
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.75);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX"
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00004))
    m,_=mat("Photo only • flax limestone",.82,(.50,.466,.405))
    bpy.context.object.data.materials.append(m)
    sc.world=bpy.data.worlds.new("Photo only • soft teal-gray studio")
    sc.world.use_nodes=True
    b=sc.world.node_tree.nodes["Background"]
    b.inputs["Color"].default_value=(.393,.47,.52,1.);b.inputs["Strength"].default_value=.36
    for xyz,power,sz,col in (((-1.12,-1.46,2.85),390,1.68,(1.,.930,.831)),
                              ((1.35,1.13,2.30),230,1.06,(1.,.960,.904)),
                              ((1.15,-1.18,1.30),91,.97,(.867,.923,1.))):
        bpy.ops.object.light_add(type="AREA",location=xyz)
        o=bpy.context.object;o.data.energy=power;o.data.shape="DISK";o.data.size=sz;o.data.color=col
        aim(o,(0.,0.,.96))
    bpy.ops.object.camera_add()
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.clip_start=.003
    if a.view=="hero": pos,focus,scale=(.96,-2.89,1.61),(0.,-.003,.83),2.39
    elif a.view=="shoulder":pos,focus,scale=(.44,-.98,1.96),(0,.029,1.557),.610
    elif a.view=="service":pos,focus,scale=(.65,-1.23,.88),(0.,-.149,.119),1.09
    else:pos,focus,scale=(.53,-1.14,.73),(0.,-.070,.080),.924
    cam.location=pos;cam.data.ortho_scale=scale;aim(cam,focus)
    sc.render.filepath=str(png);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=args()
    {"build":make,"audit":audit,"render":render}[a.action](a)
