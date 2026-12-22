"""H002 Sprig / boot-removal jack, Blender 5.2.3. Meters and a true floor datum.
Reference precedents:
  https://redwingheritage.jp/item/95196.html ; shaped U throat and soft lining.
  https://www.lechameau.com/products/unisex-wooden-boot-jack-neutre ; raised wood fork.
  https://www.haixusa.com/haix-boot-jack ; solid wood reference.
Use a single tapered beech deck on a hidden broad support, a replaceable warm
rubber ribbon, and narrow molded step ribs; no logos or brand geometry.
Loads, user safety, durability, and footwear compatibility not asserted.
"""
import argparse
import json
import math
from pathlib import Path
import re
import struct
import sys
import tempfile

import bpy
import bmesh
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
# Shared atlas/PBR, topology and scene utilities from the H001 script; no data dependencies.
from h001_bookends import aim, collection, finish_edges, lattice, mat, png, solid

ID = "H002"
THICK = 18.5
ANGLE = .122
FOOT = 3.0
PARTS = ("Beech_deck","Beech_support","Heel_jaw_rubber_liner","Sole_rear","Sole_front",
         "Step_grip_1","Step_grip_2","Step_grip_3")
WITNESS = ((77.,59.),(92.,61.5),(111.,65.6),(129.,73.8))

def args():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"])
    p.add_argument("revision")
    p.add_argument("--project-root",required=True,type=Path)
    p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail","back"],default="hero")
    p.add_argument("--size",default=1560,type=int)
    p.add_argument("--samples",default=48,type=int)
    p.add_argument("--device",choices=["OPTIX","CPU"],default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision): p.error("revision must be rNN or rNNN")
    if not 320 <= a.size <= 3000 or not 4 <= a.samples <= 256: p.error("size or samples outside supported range")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():
        p.error("pass the actual house-building checkout")
    a.asset=root/"assets"/"Studio"/ID
    a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        p.error("output must remain inside the asset's local Studio directory")
    return a

def bottom(x,y): return FOOT+(y+153.)*ANGLE
def top(x,y): return bottom(x,y)+THICK
def flat(z): return lambda x,y:z
def plus(f,d): return lambda x,y:f(x,y)+d

def bezier(a,b,c,d,n):
    curve=[]
    for i in range(n+1):
        t=i/n
        e=1.-t
        curve.append(tuple(e**3*a[j]+3.*e*e*t*b[j]+3.*e*t*t*c[j]+t**3*d[j] for j in (0,1)))
    return curve

def throat():
    rt = [(34.+12.*(i/12)**2,86.+59.*i/12) for i in range(12,0,-1)]
    arc = [(34.*math.cos(math.pi*i/28),86.-37.*math.sin(math.pi*i/28)) for i in range(29)]
    return rt+arc+[(-x,y) for x,y in rt[::-1]]

def deck():
    # Start at rear center; full spline tangents are controlled at the corners.
    right = bezier((0.,-153.),(19.,-153.),(32.,-155.),(41.,-143.),12)
    right += bezier((41.,-143.),(49.,-129.),(40.,-92.),(44.,-67.),12)[1:]
    right += bezier((44.,-67.),(46.,-36.),(55.,70.),(62.,128.),20)[1:]
    right += bezier((62.,128.),(63.8,141.),(56.,153.),(46.,145.),12)[1:-1]
    return right+throat()+[(-x,y) for x,y in right[:0:-1]]

def lining():
    jaw=throat()
    # End at ±131 mm depth to reveal about 14 mm of eased wood at the entry.
    jaw=[(x,y) for x,y in jaw if y<=135.]
    into=[]
    for i,(x,y) in enumerate(jaw):
        a,b=jaw[max(0,i-1)],jaw[min(i+1,len(jaw)-1)]
        dx,dy=b[0]-a[0],b[1]-a[1]
        n=math.hypot(dx,dy)
        into.append((x+2.55*dy/n,y-2.55*dx/n))
    return jaw+into[::-1]

def rounded(xmin,xmax,ymin,ymax,r):
    result=[]
    for x,y,a in [(xmax-r,ymax-r,0),(xmin+r,ymax-r,90),(xmin+r,ymin+r,180),(xmax-r,ymin+r,270)]:
        for i in range(9):
            t=math.radians(a+i*11.25)
            result.append((x+r*math.cos(t),y+r*math.sin(t)))
    return result

def blank(xy,z0,z1):
    n=len(xy)
    verts=[(x,y,f(x,y)) for f in (z0,z1) for x,y in xy]
    faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    uvs=[[(.5+verts[v][0]/330.,.5+verts[v][1]/330.) for v in f] for f in faces[:2]]
    perimeter=[0.]
    for i in range(n): perimeter.append(perimeter[-1]+math.dist(xy[i],xy[(i+1)%n]))
    for i in range(n):
        j=(i+1)%n
        a,b=perimeter[i]/330.,perimeter[i+1]/330.
        uvs.append([(.23,a),(.23,b),(.23+(verts[j+n][2]-verts[j][2])/330.,b),
                    (.23+(verts[i+n][2]-verts[i][2])/330.,a)])
    return verts,faces,uvs

def material_beech(out):
    """Seamless longitudinal beech fiber, no stains or distressed marks."""
    n=2048
    rng=np.random.default_rng(281062)
    u=np.arange(n,dtype=np.float32)/n
    X,Y=u[None,:],u[:,None]
    depth=lattice(rng,38,n)
    fine=lattice(rng,173,n)
    drift=.03*np.sin(Y*math.tau) + .007*np.sin(3*Y*math.tau+.3)
    warp=X+drift+(.001*depth)
    first=(.5+.5*np.sin(math.tau*(54*warp+.39*np.sin(4*math.tau*warp))))**4
    grain=(.5+.5*np.sin(math.tau*(167*warp+.11*np.sin(13*math.tau*warp))))**8
    body=np.array((.744,.587,.412),dtype=np.float32)
    tone=1.+.040*depth+.013*fine-.104*first-.025*grain
    color=body*tone[...,None]
    relief=.07*depth+.035*fine-.37*first-.09*grain
    dx=(np.roll(relief,-1,axis=1)-np.roll(relief,1,axis=1))*.14
    dy=(np.roll(relief,-1,axis=0)-np.roll(relief,1,axis=0))*.14
    lens=np.sqrt(1.+dx*dx+dy*dy)
    normal=np.stack((.5-.5*dx/lens,.5+.5*dy/lens,.5+.5/lens),axis=-1)
    rough=.44+.015*depth+.065*first+.026*grain
    m,b=mat("Warm oiled beech • longitudinal grain",.44,(.523,.316,.161))
    nt=m.node_tree
    maps={}
    with tempfile.TemporaryDirectory(prefix="_h002",dir=out) as tmp:
        for key,rgb,is_data in (
            ("BaseColor",color,False),
            ("Roughness",np.broadcast_to(rough[...,None],normal.shape),True),
            ("Normal",normal,True),
        ):
            p=Path(tmp)/("H002_Beech_"+key+".png")
            png(p,rgb)
            img=bpy.data.images.load(str(p),check_existing=False)
            img.name="H002 Beech "+key
            if is_data: img.colorspace_settings.name="Non-Color"
            img.pack()
            img.filepath="//"+p.name
            tex=nt.nodes.new("ShaderNodeTexImage")
            tex.image=img
            tex.label="Oiled beech • 330 mm tile • "+key
            maps[key]=tex
    sep=nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(maps["Roughness"].outputs["Color"],sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"],b.inputs["Roughness"])
    nm=nt.nodes.new("ShaderNodeNormalMap")
    nm.uv_map="UVMap"
    nt.links.new(maps["Normal"].outputs["Color"],nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"],b.inputs["Normal"])
    nt.links.new(maps["BaseColor"].outputs["Color"],b.inputs["Base Color"])
    return m

def add(c,name,xy,z0,z1,material,rounding):
    o=solid(name,*blank(xy,z0,z1),material,c,(0.,0.))
    if rounding:
        finish_edges(o,rounding,.39)
    return o

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True)
    ignore=a.asset/".gitignore"
    if not ignore.exists():
        with ignore.open("x",encoding="ascii") as f: f.write("*\n")
    if ignore.read_text(encoding="ascii").strip()!="*":
        raise RuntimeError("local-only ignore not present")
    a.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system="METRIC"
    scene.unit_settings.length_unit="MILLIMETERS"
    c=collection("H002 • Sprig boot jack",scene.collection)
    c["design"]="Original tapered oiled beech boot-removal tool with fork and soft contact padding"
    c["source_1"]="https://redwingheritage.jp/item/95196.html"
    c["source_2"]="https://www.lechameau.com/products/unisex-wooden-boot-jack-neutre"
    wood=material_beech(a.out)
    rubber,_=mat("Warm smoke rubber • molded grip",.70,(.127,.100,.077))
    pad,_=mat("Dark cocoa rubber • floor sole",.79,(.069,.058,.047))
    o=add(c,PARTS[0],deck(),bottom,top,wood,1.3)
    o["deck_mm"]=THICK
    o["rake_degrees"]=math.degrees(math.atan(ANGLE))
    add(c,PARTS[1],rounded(-44.,44.,28.,65.,5.),flat(FOOT),bottom,wood,1.0)
    add(c,PARTS[2],lining(),plus(bottom,1.60),plus(top,-1.55),rubber,.55)
    add(c,PARTS[3],rounded(-32.,32.,-148.,-122.,6.),flat(0.),bottom,pad,.7)
    add(c,PARTS[4],rounded(-44.,44.,28.,65.,5.),flat(0.),flat(FOOT),pad,.75)
    for i,y in enumerate((-102.,-83.,-64.)):
        add(c,PARTS[5+i],rounded(-31-i,31+i,y-3.6,y+3.6,3.1),top,plus(top,1.45),rubber,.55)
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",
                              export_materials="EXPORT",export_extras=True,export_image_format="AUTO")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def ray(o,p,v):
    p=Vector(p)*.001
    inv=o.matrix_world.inverted()
    d=(inv.to_3x3() @ Vector(v)).normalized()
    h,q,_,_=o.ray_cast(inv@p,d,distance=.4)
    if not h: raise ValueError(f"No {o.name} ray hit at {tuple(v for v in p)}")
    return (o.matrix_world@q)*1000.

def close(a,b,t,d):
    if abs(a-b)>t: raise ValueError(f"{d} {a:.4f} expected {b:.4f} mm")

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if set(obs)!=set(PARTS) or any(o.type in {"CAMERA","LIGHT"} for o in bpy.context.scene.objects):
        raise ValueError(f"Expected eight asset-only editable parts. Actual: {list(obs)}")
    rows=[]
    lo=[float("inf")]*3
    hi=[-float("inf")]*3
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data)
            bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":
                bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
            op=sum(not e.is_manifold for e in bm.edges)
            degen=sum(f.calc_area()<1e-13 for f in bm.faces)
            vol=bm.calc_volume(signed=True)
            if op or degen or vol<=0 or not o.data.uv_layers or not o.data.materials:
                raise ValueError(f"{n}: open={op}, degenerate={degen}, volume={vol}")
            for i in range(3):
                lo[i]=min(lo[i],min(v.co[i] for v in bm.verts))
                hi[i]=max(hi[i],max(v.co[i] for v in bm.verts))
            rows.append({"name":n,"raw_open":raw,"checked_open":op,"solid_m3":vol})
        finally:
            bm.free()
    rails,deck_ob,support=(obs[n] for n in ("Heel_jaw_rubber_liner","Beech_deck","Beech_support"))
    bearing=0
    for part,y in (("Sole_rear",-135.),("Sole_front",46.0)):
        ob=obs[part]
        fitted_surface=support if part.endswith("front") else deck_ob
        for x in (-23.,0.,23.):
            close(ray(ob,(x,y,-3),(0,0,1)).z,0.,.035,"floor")
            t=ray(ob,(x,y,70),(0,0,-1)).z
            mating=ray(fitted_surface,(x,y,-5),(0,0,1)).z
            close(t,mating,.035,"sole back face contact")
            if part.endswith("front"):
                close(ray(support,(x,y,70),(0,0,-1)).z,
                      ray(deck_ob,(x,y,-5),(0,0,1)).z,.035,"top of support meets deck")
            bearing+=1
    for i,y in enumerate((-102.,-83.,-64.)):
        fitted=obs[f"Step_grip_{i+1}"]
        close(ray(fitted,(0,y,0),(0,0,1)).z,ray(deck_ob,(0,y,70),(0,0,-1)).z,
              .04,"standing tread connection")
    fit=[]
    for y,heel in WITNESS:
        z=bottom(0.,y)+9.
        inner=sorted(ray(rails,(0,y,z),(d,0,0)).x for d in (-1,1))
        outer=sorted(ray(deck_ob,(0,y,z),(d,0,0)).x for d in (-1,1))
        gap=inner[1]-inner[0]
        if not 0.32 <= (gap-heel)/2 <= 1.65:
            raise ValueError(f"heel test at y={y}, open width={gap:.2f}, witness={heel}")
        if any(not 2.25 <= abs(a-b) <= 2.90 for a,b in zip(inner,outer)):
            raise ValueError(f"Measured liner allowance varies at y={y}")
        close(inner[0]+inner[1],0.,.06,"symmetric jaw")
        fit.append({"station_mm":y,"heel_section_mm":heel,"open_mm":round(gap,3),
                    "side_clearance_mm":round((gap-heel)/2,3)})
    if not all(b["open_mm"]>a["open_mm"] for a,b in zip(fit,fit[1:])):
        raise ValueError("jaw must flare toward front")
    # A depth ray into the throat proves an actual closed U and not parallel unjoined forks.
    close(ray(rails,(0.,125.,bottom(0.,51.)+10.),(0,-1,0)).y,51.55,.15,"centerline U seat")
    return {"format":label,"ok":True,"parts":rows,"shoe_witness_only":fit,
            "sole_points":bearing,"dimensions_mm":[round((h-l)*1000,3) for l,h in zip(lo,hi)],
            "claim":"clearance for nominal witness sections only; no load/friction/fit validation with real shoes"}

def audit(a):
    load(a)
    r=verify(a.format)
    if a.format=="blend":
        imgs=[i for i in bpy.data.images if i.name.startswith("H002 Beech")]
        if len(imgs)!=3 or any(not i.packed_file or tuple(i.size)!=(2048,2048) for i in imgs):
            raise ValueError("three packed 2k maps required")
        r["packed_baked_maps"]=3
    else:
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            magic,v,b=struct.unpack("<4sII",f.read(12))
            n,chunk=struct.unpack("<I4s",f.read(8))
            if magic!=b"glTF" or v!=2 or b!=p.stat().st_size or chunk!=b"JSON":
                raise ValueError("invalid glTF header")
            data=json.loads(f.read(n))
        mats=[m for m in data.get("materials",[]) if "oiled beech" in m.get("name","").lower()]
        if len(mats)!=1 or len(data.get("meshes",[]))!=8 or any("uri" in i for i in data.get("buffers",[])):
            raise ValueError("expected eight standalone meshes and embedded buffer")
        if "normalTexture" not in mats[0] or not mats[0].get("pbrMetallicRoughness",{}).keys()>={"baseColorTexture","metallicRoughnessTexture"}:
            raise ValueError("missing textured wood surface in exported file")
        images=data.get("images",[])
        if len(images)<3 or any("bufferView" not in i for i in images):
            raise ValueError("embedded maps required")
        r["embedded_maps"]=len(images)
    print("H002 QA "+json.dumps(r,ensure_ascii=False),flush=True)

def render(a):
    dest=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if dest.exists(): raise FileExistsError(dest)
    load(a)
    sc=bpy.context.scene
    sc.render.engine="CYCLES"
    sc.cycles.samples=a.samples
    sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences
        p.compute_device_type="OPTIX"
        p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices): raise RuntimeError("OptiX unavailable")
        for d in p.devices: d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:
        sc.cycles.device="CPU"
    sc.render.resolution_x=a.size
    sc.render.resolution_y=round(a.size*.75)
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG"
    sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX"
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00004))
    m,_=mat("Stage-only / muted flax",.78,(.53,.493,.433))
    bpy.context.object.data.materials.append(m)
    sc.world=bpy.data.worlds.new("Stage-only / warm studio")
    sc.world.use_nodes=True
    b=sc.world.node_tree.nodes["Background"]
    b.inputs["Color"].default_value=(.406,.446,.5,1.)
    b.inputs["Strength"].default_value=.28
    for xyz,power,size,col in (
        ((-.33,-.25,.57),25.,.43,(1.,.935,.861)),
        ((.29,.32,.45),20.,.33,(1.,.972,.913)),
        ((-.27,.28,.23),8.,.24,(.90,.931,1.))):
        bpy.ops.object.light_add(type="AREA",location=xyz)
        ob=bpy.context.object
        ob.data.energy=power
        ob.data.shape="DISK"
        ob.data.size=size
        ob.data.color=col
        aim(ob,(0,0,.03))
    bpy.ops.object.camera_add()
    cam=bpy.context.object
    sc.camera=cam
    cam.data.type="ORTHO"
    cam.data.clip_start=.001
    if a.view=="hero": pos,focus,scale=(.31,.36,.38),(0,.000,.030),.370
    elif a.view=="detail": pos,focus,scale=(.13,.25,.20),(0,.108,.045),.160
    else: pos,focus,scale=(-.31,-.32,.156),(0,-.015,.029),.381
    cam.location=pos
    cam.data.ortho_scale=scale
    aim(cam,focus)
    sc.render.filepath=str(dest)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=args()
    {"build":build,"audit":audit,"render":render}[a.action](a)
