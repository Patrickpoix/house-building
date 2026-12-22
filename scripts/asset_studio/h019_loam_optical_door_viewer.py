"""H019 • Loam 18, original passive optical door viewer with swing shutter.

First-party form, dimensions and feature references:
https://www.abus.com/int/Consumer/Door-security/Door-viewers/2300
https://www.iveshinges.com/698-B3-Door-Viewer-detail.aspx

Scale prop: nested brass sleeves, four individual modeled lenses, decorative
concentric face features and independent rotating room-side shutter. Optical
prescription, real field of view and privacy performance are not specified.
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
from h003_mailbox import coat_rect
from h004_house_number import circle,punch,upright

ID="H019"
REFS=("https://www.abus.com/int/Consumer/Door-security/Door-viewers/2300",
      "https://www.iveshinges.com/698-B3-Door-Viewer-detail.aspx")
PIV=(10.1,27.5,7.7)
SHUTTER=("Indoor_swing_cover","Cover_thumb_pad","Cover_pivot_washer")
LENS=("Convex_outer_lens","Air_spaced_middle_lens_A","Air_spaced_middle_lens_B","Rear_ocular_lens")
EXPECTED=28
ANGLE=109.0

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"]);p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True)
    p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail","inside"],default="hero")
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

def front(c,n,xz,y0,y1,m,ed=0.):
    return part(c,n,upright(blank(xz,flat(-y1),flat(-y0))),m,ed)

def axial(c,n,profile,m,center=(0.,0.),count=96):
    """Each radial section closes onto itself, retaining a real axis aperture."""
    v=[];faces=[];uv=[];K=len(profile)
    for r,y in profile:
        v.extend((center[0]+r*math.cos(math.tau*i/count),y,center[1]+r*math.sin(math.tau*i/count))
                 for i in range(count))
    lengths=[0.]
    for j in range(K):lengths.append(lengths[-1]+math.dist(profile[j],profile[(j+1)%K]))
    for j in range(K):
        k=(j+1)%K;p,q=lengths[j]/lengths[-1],lengths[j+1]/lengths[-1]
        for i in range(count):
            h=(i+1)%count
            faces.append((j*count+i,j*count+h,k*count+h,k*count+i))
            uv.append(((i/count,p),((i+1)/count,p),((i+1)/count,q),(i/count,q)))
    o=part(c,n,(v,faces,uv),m)
    for f in o.data.polygons:f.use_smooth=True
    return o

def lens(c,n,r,f0,f1,m):
    n0=96;steps=14
    v=[];faces=[]
    k=n0*steps+1
    for func in (f0,f1):
        v.append((0.,func(0.),0.))
        for j in range(1,steps+1):
            u=j/steps;ri=r*u
            v.extend((ri*math.cos(math.tau*i/n0),func(u),ri*math.sin(math.tau*i/n0)) for i in range(n0))
    for b in (0,k):
        for i in range(n0):
            j=(i+1)%n0
            faces.append((b,b+1+i,b+1+j))
        for p in range(steps-1):
            s=b+1+p*n0
            for i in range(n0):
                h=(i+1)%n0
                faces.append((s+i,s+h,s+h+n0,s+i+n0))
    r0=1+(steps-1)*n0
    for i in range(n0):
        j=(i+1)%n0
        faces.append((r0+i,r0+j,r0+j+k,r0+i+k))
    uv=[[(.5+v[i][0]/(2.1*r),.5+v[i][2]/(2.1*r)) for i in f] for f in faces]
    o=part(c,n,(v,faces,uv),m)
    for f in o.data.polygons:f.use_smooth=True
    return o

def glass(n,color):
    m,b=mat(n,.108,color)
    b.inputs["IOR"].default_value=1.49
    b.inputs["Transmission Weight"].default_value=.96
    return m

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True);ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H019 Loam 18 • passive door viewer",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Original household scale model with two trim rings, four visual lenses and a swing shutter. Optical prescription, viewing angle, privacy and security performance not specified."
    case=collection("01 Outer telescoping housing and trim",c)
    core=collection("02 Four removable visual optics and seats",c)
    room=collection("03 Rear ocular housing and swing shutter",c)
    brass,_=mat("Soft honey bronze • satin bright cut rings",.377,(.427,.298,.164),.63)
    umber,_=mat("Ash bronze • darkened concentric collars",.424,(.192,.132,.094),.58)
    dark,_=mat("Warm graphite • light baffling",.596,(.082,.072,.057),.11)
    steel,_=mat("Subtle nickel polish • pivot and retainer",.333,(.377,.366,.330),.72)
    elast,_=mat("Dark acorn • face compression washers",.682,(.101,.072,.044))
    tint=glass("Storm teal • front optical glass",(.769,.872,.839))
    water=glass("Neutral clear • interior optical glass",(.919,.929,.872))
    axial(case,"Continuous_outer_barrel",[(8.72,-22.0),(8.88,-21.52),(8.88,3.26),(8.67,4.10),
               (7.43,4.10),(7.43,-17.8),(6.77,-18.23),(6.77,-22.)],umber)
    axial(case,"Outer_domed_rosette",[(15.62,-22.96),(15.79,-22.6),(15.79,-21.36),(15.44,-20.78),
               (8.22,-20.78),(8.22,-23.72),(8.88,-24.89),(12.13,-24.66),(14.31,-24.05)],brass)
    axial(case,"Outer_concentric_shadow_line",[(14.68,-23.657),(14.91,-23.600),(15.01,-23.373),
               (14.69,-23.412),(14.54,-23.622)],umber)
    axial(case,"Outer_back_face_compression_ring",[(15.22,-21.08),(15.48,-20.94),(15.43,-20.36),
               (14.95,-20.23),(8.73,-20.23),(8.73,-21.08)],elast)
    axial(core,"Objective_dark_lens_seat",[(8.16,-24.11),(8.16,-21.64),(6.39,-21.64),
               (6.39,-22.02),(6.66,-22.19),(6.66,-24.11)],dark)
    axial(core,"Objective_thin_bright_retainer",[(7.92,-24.01),(7.92,-23.50),(6.43,-23.50),
               (6.34,-23.91),(6.43,-24.16),(7.73,-24.21)],brass)
    axial(core,"Middle_anti_glare_baffle_A",[(7.30,-15.91),(7.39,-14.64),(5.18,-14.64),
               (5.18,-15.12),(5.72,-15.21),(5.72,-15.91)],dark)
    axial(core,"Middle_anti_glare_baffle_B",[(7.34,-8.18),(7.34,-6.95),(4.83,-6.95),
               (4.83,-7.37),(5.34,-7.51),(5.34,-8.18)],dark)
    axial(core,"Ocular_dark_lens_seat",[(6.79,20.9),(6.72,24.63),(4.65,24.63),
               (4.61,24.39),(5.06,24.02),(5.06,20.9)],dark)
    lens(core,LENS[0],6.59,lambda u:-25.64+2.3*u*u,lambda u:-22.75+.33*u*u,tint)
    lens(core,LENS[1],5.67,lambda u:-16.31+.46*u*u,lambda u:-15.07-.15*u*u,water)
    lens(core,LENS[2],5.28,lambda u:-8.81+.35*u*u,lambda u:-7.45-.09*u*u,water)
    lens(core,LENS[3],4.99,lambda u:22.46-.29*u*u,lambda u:23.85+.58*u*u,water)
    axial(room,"Nested_roomside_tube",[(7.26,-4.28),(7.36,-3.7),(7.36,20.9),(7.58,21.7),(7.48,23.4),
               (5.40,23.4),(5.40,20.78),(5.55,20.1),(5.55,-4.22)],brass)
    for i in range(5):
        y=-3.68+.91*i
        axial(room,"Grip_free_roll_mark_"+str(i+1),[(7.357,y-.12),(7.389,y-.08),(7.389,y+.08),
              (7.357,y+.12)],umber,count=72)
    axial(room,"Room_side_beveled_eyecup",[(14.31,21.20),(14.64,21.55),(14.64,23.74),
               (13.89,24.69),(7.49,25.53),(6.21,25.50),(6.03,25.22),(6.02,23.27),
               (7.22,22.82),(8.19,21.20)],umber)
    axial(room,"Rear_face_compression_ring",[(14.16,20.36),(14.49,20.58),(14.44,21.38),
               (13.99,21.48),(8.43,21.48),(8.43,20.36)],elast)
    axial(room,"Ocular_lip_accent",[(6.02,24.45),(6.17,24.34),(6.19,25.34),(6.06,25.56),
               (5.83,25.61),(5.74,25.45),(5.78,24.72)],brass)
    cx,_,cz=PIV
    front(room,"Shutter_fixed_pivot_boss",rounded(cx-2.6,cx+2.6,cz-2.7,cz+2.9,1.4),
          24.27,26.4,umber,.43)
    front(room,"Staked_shutter_hinge_pin",circle(cx,cz,1.52,50),25.28,29.12,steel,.19)
    front(room,"Shutter_pin_turned_heel",circle(cx,cz,2.14,52),28.92,29.75,brass,.22)
    outline=[]
    for j in range(108):
        t=math.tau*j/108.;a=math.atan2(math.sin(t-.65),math.cos(t-.65))
        r=10.22+5.77*math.exp(-(a/.34)**2)
        outline.append((r*math.cos(t),r*math.sin(t)))
    cover=front(room,SHUTTER[0],outline,26.42,28.36,brass,.39)
    cut=front(room,"Temporary_shutter_true_hinge_bore",circle(cx,cz,1.62,64),25.4,29.5,brass)
    punch(cover,cut)
    front(room,SHUTTER[1],rounded(-10.8,-8.1,-3.84,3.05,.98),27.97,28.82,umber,.31)
    axial(room,SHUTTER[2],[(2.25,28.00),(2.37,28.17),(2.34,28.57),(2.19,28.73),
                         (1.67,28.73),(1.67,28.0)],elast,(cx,cz),56)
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

def cover_pose(deg):
    p=Vector(PIV)*.001
    m=Matrix.Translation(p)@Matrix.Rotation(math.radians(deg),4,"Y")@Matrix.Translation(-p)
    for n in SHUTTER:
        o=bpy.context.scene.objects[n];o.matrix_world=m@o.matrix_world
    bpy.context.view_layer.update()

def bound(o,i,fn):return 1.e3*fn((o.matrix_world@v.co)[i] for v in o.data.vertices)

def clear(o,point,direction,L):
    inv=o.matrix_world.inverted()
    hit,_,_,_=o.ray_cast(inv@(Vector(point)*.001),(inv.to_3x3()@Vector(direction)).normalized(),distance=L*.001)
    return not hit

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
            rows.append((n,raw,broken,round(vol,11)))
        finally:bm.free()
    optic=[]
    for name,a,b in zip(LENS,(-25.64,-16.31,-8.81,22.46),(-22.75,-15.07,-7.45,23.85)):
        obj=obs[name]
        lo=ray(obj,(0.,a-3.,0.),(0,1,0)).y;hi=ray(obj,(0.,b+3.,0.),(0,-1,0)).y
        close(lo,a,.09,"individual optic front")
        close(hi,b,.09,"individual optic back")
        optic.append([round(lo,3),round(hi,3)])
    for name in ("Continuous_outer_barrel","Nested_roomside_tube","Outer_domed_rosette","Room_side_beveled_eyecup"):
        if not clear(obs[name],(0.,-38.,0.),(0,1,0),82.):
            raise ValueError(f"{name} should be a genuine through aperture")
    cover=obs[SHUTTER[0]]
    close(ray(cover,(0,35,0),(0,-1,0)).y,28.36,.11,"closed shutter covers center")
    save={name:obs[name].matrix_world.copy() for name in SHUTTER}
    try:
        cover_pose(ANGLE)
        for x,z in ((0.,0.),(-2.4,0.),(2.4,0.),(0.,-2.4),(0.,2.4)):
            if not clear(cover,(x,34.,z),(0,-1,0),12.):raise ValueError("open shutter still covers lens")
    finally:
        for n,m in save.items():obs[n].matrix_world=m
        bpy.context.view_layer.update()
    lo=[min(bound(o,i,min) for o in obs.values()) for i in range(3)]
    hi=[max(bound(o,i,max) for o in obs.values()) for i in range(3)]
    return {"format":label,"passed":True,"parts":rows,"bounds_mm":[lo,hi],
            "axis_optic_faces_mm":optic,"cover_rotation_degrees":ANGLE,
            "scope":"Geometric transmission materials and motion only, no optical performance or privacy claim"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));k,j=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or j!=b"JSON":raise ValueError("GLB header")
            q=json.loads(f.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("materials",[]))!=7:
            raise ValueError("discrete editable parts and seven materials expected")
        tr=sum("KHR_materials_transmission" in m.get("extensions",{}) for m in q["materials"])
        if tr!=2:raise ValueError(f"two transmissive glass materials expected, got {tr}")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("UV missing")
        d["glb_transmissive_materials"]=tr
    print("H019 QA "+json.dumps(d),flush=True)

def dock(sc):
    c=collection("Photo only • drilled dark wood door section",sc.collection)
    m,bs=mat("Photo only • deep smoked walnut",.722,(.084,.055,.038))
    nt=m.node_tree;N=nt.nodes;L=nt.links
    t=N.new("ShaderNodeTexCoord");v=N.new("ShaderNodeVectorMath");v.operation="MULTIPLY"
    v.inputs[1].default_value=(56.,54.,3.9);L.new(t.outputs["Generated"],v.inputs[0])
    n=N.new("ShaderNodeTexNoise");n.inputs["Scale"].default_value=4.2
    n.inputs["Detail"].default_value=2.5;L.new(v.outputs[0],n.inputs["Vector"])
    r=N.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position=.17;r.color_ramp.elements[0].color=(.043,.026,.017,1.)
    r.color_ramp.elements[1].position=.85;r.color_ramp.elements[1].color=(.122,.071,.038,1.)
    L.new(n.outputs["Fac"],r.inputs[0]);L.new(r.outputs[0],bs.inputs["Base Color"])
    shown=coat_rect(c,"Photo cut away wooden door", -118.,118.,-20.17,20.24,-95.,121.,m,r=2.75,ed=.70)
    hole=front(c,"Photo drilled hole witness",circle(0.,0.,9.06,96),-25.,25.,m)
    punch(shown,hole)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    if a.view=="inside":cover_pose(ANGLE);dock(sc)
    if a.view=="detail":cover_pose(ANGLE)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.transmission_bounces=12;sc.cycles.max_bounces=15
    if a.device=="OPTIX":
        pr=bpy.context.preferences.addons["cycles"].preferences;pr.compute_device_type="OPTIX";pr.refresh_devices()
        if not any(d.type=="OPTIX" for d in pr.devices):raise RuntimeError("OptiX unavailable")
        for d in pr.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.81);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.23
    if a.view!="inside":
        bpy.ops.mesh.primitive_plane_add(size=2,location=(0,0,-.0160))
        m,_=mat("Photo only • warm slate paper",.846,(.056,.061,.049))
        bpy.context.object.data.materials.append(m)
    sc.world=bpy.data.worlds.new("Photo only • dim neutral bounce");sc.world.use_nodes=True
    k=sc.world.node_tree.nodes["Background"];k.inputs["Color"].default_value=(.376,.428,.451,1.)
    k.inputs["Strength"].default_value=.36
    for pos,power,sz,col in (((-.066,-.072,.093),5.8,.073,(1.,.930,.822)),
                              ((.078,.079,.059),4.5,.076,(1.,.964,.901)),
                              ((.074,-.070,.027),2.15,.057,(.876,.933,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(0,0,.002))
    if a.view=="hero":pos,focus,scale=(.111,-.154,.076),(0,-.002,-.001),.078
    elif a.view=="inside":pos,focus,scale=(.064,.153,.055),(.005,.023,.008),.072
    else:pos,focus,scale=(.114,.121,.078),(.006,.008,.006),.081
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.00035;aim(cam,focus)
    sc.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
