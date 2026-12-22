"""H033 • Sable Sill, original broad indoor threshold ramp visual model.

First-party shape/typology references:
https://ezaccess.com/products/transitions-angled-entry-mat-work
https://www.theramppeople.co.uk/blog/new-metric-rubber-threshold-ramps

Original lower wedge with lateral bevels, small molded grip marks, high-edge
nose and independent ground strips. No wheelchair safety, slip, capacity,
installation, maneuvering or accessibility compliance claims.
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

ID="H033"
REFS=("https://ezaccess.com/products/transitions-angled-entry-mat-work",
      "https://www.theramppeople.co.uk/blog/new-metric-rubber-threshold-ramps")
BASE="Complete_moulded_cross_threshold_wedge"
F=-206.0
B=181.0
W=436.0
HT=34.6
NOSE="Independent_high_end_bronze_nosing"
EXPECTED=19

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"]);p.add_argument("revision")
    p.add_argument("--project-root",required=True,type=Path);p.add_argument("--format",choices=["blend","glb"],default="blend")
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
    if ed:finish_edges(o,ed,.48)
    return o

def width(y):return W-34.0*math.exp(-((y-F)/19.3)**2)-2.0*math.exp(-((y-B)/8.5)**2)

def rise(x,y):
    t=min(1.,max(0.,(y-F)/(174.-F)))
    plain=2.88+(HT-2.88)*(.82*t+.18*t*t)
    side=max(0.,(abs(x)-(width(y)-37.0))/37.0)
    return plain-(plain-1.95)*.68*(side**1.58)

def matbody(c,m):
    a=89;b=109
    v=[];f=[];uv=[];k=a*b
    for layer in (0,1):
        for i in range(b):
            y=F+(B-F)*i/(b-1)
            for j in range(a):
                x=width(y)*(2.*j/(a-1)-1.)
                z=rise(x,y) if layer else (.65+.32*math.sin(math.pi*i/(b-1))**1.08)
                v.append((x,y,z))
    for d in (0,k):
        for i in range(b-1):
            for j in range(a-1):
                t=d+i*a+j;f.append((t,t+1,t+1+a,t+a))
    for i in (0,b-1):
        for j in range(a-1):
            t=i*a+j;f.append((t,t+1,t+1+k,t+k))
    for j in (0,a-1):
        for i in range(b-1):
            t=i*a+j;f.append((t,t+a,t+a+k,t+k))
    uv=[[(.5+v[t][0]/889.,.5+v[t][1]/402.) for t in face] for face in f]
    o=part(c,BASE,(v,f,uv),m)
    for p in o.data.polygons:p.use_smooth=p.index<2*(a-1)*(b-1)
    return o

def treadfield(c,n,side,m):
    v=[];f=[];uv=[]
    for i in range(23):
        y=-178.+14.67*i
        for j in range(9):
            x=side*(23.3+42.1*j)
            p=[]
            for a,b in rounded(-17.88,17.88,-1.71,1.71,1.17):
                p.append((x+a,y+b+.11*side*a+.00071*a*a))
            def t0(x,y):return rise(x,y)-.18
            def t1(x,y):return rise(x,y)+.59
            vv,ff,uu=blank(p,t0,t1);k=len(v)
            v.extend(vv);f.extend(tuple(i+k for i in fc) for fc in ff);uv.extend(uu)
    return part(c,n,(v,f,uv),m,.12)

def nosing(c,m):
    xy=rounded(-416.2,416.2,168.5,208.6,4.15)
    def z(x,y):return 34.61+.137*min(1.,max(0.,(y-168.5)/19.6))
    return part(c,NOSE,blank(xy,lambda x,y:z(x,y)-2.2,z),m,.24)

def raised_mark(c,n,x,y,m):
    b=rounded(x-5.3,x+5.3,y-10.9,y+10.9,4.2)
    return part(c,n,blank(b,lambda x,y:rise(x,y)-.10,lambda x,y:rise(x,y)+.48),m,.13)

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True);ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H033 Sable Sill • broad smooth rise doorway wedge",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Original visual threshold ramp with independent landing lip and cross-grip field. Not an accessibility, wheelchair stability, loading or installation claim."
    base=collection("01 Continuous molded deck and front approach",c)
    tread=collection("02 Two warm rubber traction fields",c)
    feet=collection("03 Floor contact strips and lip backer",c)
    cacao,_=mat("Roast umber • dense formed rubber body",.644,(.187,.127,.087))
    warm,_=mat("Mulberry tobacco • low molded grip marks",.704,(.249,.150,.104))
    bronze,_=mat("Burnished cinnamon • slim floor transition lip",.406,(.342,.236,.136),.51)
    dark,_=mat("Coal umber • shallow underside pads",.746,(.073,.051,.041))
    mapl,_=mat("Muted flax • tiny corner marks",.675,(.323,.211,.130))
    matbody(base,cacao);nosing(base,bronze)
    for s,n in ((-1.,"L"),(1.,"R")):
        treadfield(tread,n+"_rounded_herringbone_floor_field",s,warm)
        for j,y in enumerate((-139.,-25.,85.,148.),1):raised_mark(tread,n+"_side_texture_mark_"+str(j),s*382.,y,mapl)
    for i,y in enumerate((-183.0,-89.73,16.23,120.09,169.61),1):
        w=377.2 if i==1 else 411.9
        coat_rect(feet,"Wide_flat_positive_floor_strip_"+str(i),-w,w,y-5.3,y+5.3,
                  0.,1.42,dark,r=3.28,ed=.32)
    for s,n in ((-1.,"L"),(1.,"R")):
        x=s*270.0
        coat_rect(feet,n+"_high_landing_lip_backer",x-24.8,x+24.8,173.,203.3,31.81,32.72,dark,r=3.3,ed=.23)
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

def bnd(o,i,fn):return 1000.*fn((o.matrix_world@v.co)[i] for v in o.data.vertices)

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} parts, expected {EXPECTED}")
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);v=bm.calc_volume(signed=True)
            if bad or v<=0 or any(f.calc_area()<1.e-14 for f in bm.faces) or not o.data.uv_layers:
                raise ValueError(f"{n}: open={bad}; volume={v}")
            rows.append((n,raw,bad,round(v,11)))
        finally:bm.free()
    base=obs[BASE];nose=obs[NOSE];s=[]
    for x in (-267.,0.,267.):
        p=[]
        for y in (-201.,-159.,-117.,-67.,-13.,42.,93.,149.,175.):
            z=ray(base,(x,y,58.),(0,0,-1)).z
            close(z,rise(x,y),.12,"gradual real ramp elevation")
            p.append(round(z,3))
        if any(p[j+1]<=p[j] for j in range(len(p)-1)):raise ValueError("non-monotone ramp")
        prev=ray(base,(x,175.,60.),(0,0,-1)).z
        t=ray(nose,(x,175.,55.),(0,0,-1)).z
        close(t,prev,.18,"mounted transition lip near flush with high edge")
        s.append(p)
    for x in (-429.,429.):
        z=ray(base,(x,74.,58.),(0,0,-1)).z
        if z>rise(0.,74.)-8.:raise ValueError("genuine lateral bevel missing")
    for i,y in enumerate((-183.,-89.73,16.23,120.09,169.61),1):
        g=ray(obs["Wide_flat_positive_floor_strip_"+str(i)],(0.,y,-10.),(0,0,1)).z
        close(g,0.,.06,"floor bearing reaches nominal ground")
    b=[[min(bnd(o,i,min) for o in obs.values()) for i in range(3)],
        [max(bnd(o,i,max) for o in obs.values()) for i in range(3)]]
    return {"format":label,"passed":True,"parts":rows,"bounds_mm":b,"ramp_center_track_height_probes":s,
            "prop_nominal_height":HT,"scope":"Visual geometry only. No trust for real-world accessibility, installation or safety."}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));k,j=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or j!=b"JSON":raise ValueError("GLB header")
            q=json.loads(f.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("materials",[]))!=5:
            raise ValueError("expected individual meshes and five PBR colors")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):raise ValueError("UV missing")
        d["glb_materials"]=len(q["materials"])
    print("H033 QA "+json.dumps(d),flush=True)

def stage(sc,placed):
    c=collection("Photo only • warm still-life floor",sc.collection)
    base,_=mat("Photo only • medium mushroom mineral floor",.835,(.158,.132,.103))
    coat_rect(c,"Photo no-gap starting plane",-1500.,1500.,-1350.,1100.,-37.,-.28,base,r=11.4,ed=.92)
    if not placed:return
    timber,b=mat("Photo only • dark oak door threshold sample",.731,(.187,.129,.083))
    n=timber.node_tree.nodes;t=timber.node_tree.links
    tc=n.new("ShaderNodeTexCoord");m=n.new("ShaderNodeVectorMath");m.operation="MULTIPLY"
    m.inputs[1].default_value=(3.87,81.,45.);t.new(tc.outputs["Generated"],m.inputs[0])
    q=n.new("ShaderNodeTexNoise");q.inputs["Scale"].default_value=5.4;q.inputs["Detail"].default_value=2.3
    t.new(m.outputs[0],q.inputs["Vector"])
    r=n.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position=.15;r.color_ramp.elements[0].color=(.075,.048,.029,1.)
    r.color_ramp.elements[1].position=.86;r.color_ramp.elements[1].color=(.260,.184,.122,1.)
    t.new(q.outputs["Fac"],r.inputs[0]);t.new(r.outputs[0],b.inputs["Base Color"])
    coat_rect(c,"Photo floor-height drift witness",-584.,584.,195.1,629.,.10,34.75,timber,r=3.18,ed=.64)
    edge,_=mat("Photo only • charcoal warm door jamb",.846,(.093,.075,.060))
    for sg in (-1,1):
        a,b=sorted((sg*442.,sg*566.))
        coat_rect(c,"Photo void-flanking wall",a,b,206.7,362.,30.9,666.5,edge,r=4.8,ed=1.37)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;stage(sc,a.view=="installed")
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for d in p.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.77);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.65
    sc.world=bpy.data.worlds.new("Photo only • subdued warm bounce");sc.world.use_nodes=True
    b=sc.world.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.423,.45,.482,1.)
    b.inputs["Strength"].default_value=.40
    for pos,power,sz,col in (((-.533,-.697,.748),110.,.54,(1.,.921,.833)),
                              ((.617,-.412,.653),67.,.62,(1.,.967,.912)),
                              ((.390,.477,.427),31.,.37,(.894,.936,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(0.,.008,.022))
    if a.view=="hero":pos,focus,scale=(.473,-.821,.503),(0.,.006,.016),1.079
    elif a.view=="installed":pos,focus,scale=(.482,-.919,.473),(0.,.055,.071),1.133
    else:pos,focus,scale=(.564,-.303,.193),(.275,.122,.031),.330
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.001;aim(cam,focus)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
