"""H010 • Vale pressure-fit doorway barrier, ornamental model only.
Product photo/scale studies (no copied geometry):
https://www.babydan.com/products/safety-gates/babydan-designergate-safety-gate-silver-nature-2
https://ca.munchkin.com/wood-steel-designer-gate-29-5-43
Original softly arched wooden leaf, saddle-colored metal frame, recessed hinge
caps and contrasting jamb pads. No real installation instructions, geometry
compliance claim, latch security, physical loading or use with children.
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
from mathutils import Matrix, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim, collection, finish_edges, mat, solid
from h002_boot_jack import blank, close, flat, material_beech, ray, rounded
from h003_mailbox import coat_rect, faceplate
from h004_house_number import annulus, circle
from h005_raincoat_valet import sweep

ID="H010"
EXPECTED=50
JAMB=410.
HINGE=(-344.,0.,0.)
STATIONS=[-255.+51.*i for i in range(11)]
GATE_NAMES=("Arched_leaf_upper_rail","Leaf_lower_rail","Left_leaf_stile","Right_leaf_stile",
            "Upper_moving_lug","Lower_moving_lug","Moving_latch_cover","Release_visual_tab","Lower_leaf_stop")
REFS=("https://www.babydan.com/products/safety-gates/babydan-designergate-safety-gate-silver-nature-2",
      "https://ca.munchkin.com/wood-steel-designer-gate-29-5-43")

def args():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"])
    p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True)
    p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail","open","back"],default="hero")
    p.add_argument("--device",choices=["OPTIX","CPU"],default="OPTIX")
    p.add_argument("--size",type=int,default=1560)
    p.add_argument("--samples",type=int,default=48)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        p.error("revision rNN/rNNN, size 320-3000, samples 4-256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():
        p.error("expected actual checkout")
    a.asset=root/"assets"/"Studio"/ID
    a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        p.error("output must stay inside local Studio")
    return a

def obj(c,n,g,m,e=0.):
    o=solid(n,*g,m,c,(0.,0.))
    if e:finish_edges(o,e,.47)
    return o

def around_x(c,n,r,y,z,x0,x1,m,e=0.):
    v,f,u=blank(circle(y,z,r,48),flat(x0),flat(x1))
    return obj(c,n,([(d,a,b) for a,b,d in v],f,u),m,e)

def shaft(c,n,side,z,m):
    # Circumferential root lines are an ornamental representation, not a thread spec.
    sec=[]
    order=[(368.,4.2),(368.6,4.7)]
    for j in range(11):
        x=369.+j*2.35
        order.extend([(x,4.95),(x+.78,4.4),(x+1.55,4.95)])
    order.extend([(396.5,4.95),(398.5,5.3),(401.,5.3)])
    for x,r in order:
        sec.append([(side*x,r*math.sin(j*math.tau/42),z+r*math.cos(j*math.tau/42)) for j in range(42)])
    return sweep(n,sec,c,m)

def topz(x):
    return 714.+17.*max(0.,1.-(x/337.)**2)

def archtop(c,m):
    sec=[]
    for i in range(83):
        x=-323.+646.*i/82
        z=topz(x)
        sec.append([(x,-11.9,z-20.),(x,11.9,z-20.),(x,13.2,z-17.7),(x,13.2,z-4.),
                    (x,10.3,z),(x,-10.3,z),(x,-13.2,z-4.),(x,-13.2,z-17.7)])
    return sweep(GATE_NAMES[0],sec,c,m,False)

def slat(c,i,x,m):
    # Flattened rounded-rectangle section; rows end on the real curved pocket line.
    section=[]
    for z,s in ((57.,.91),(66.,.99),(168.,1.),(360.,.95),(525.,.99),(580.,1.02)):
        section.append([(a,b,z) for a,b in rounded(x-10.6*s,x+10.6*s,-7.7*s,7.7*s,3.2)])
    # Slat extends into the top rail by a controlled shallow tongue.
    section.append([(a,b,topz(a)-17.9) for a,b in rounded(x-10.1,x+10.1,-7.4,7.4,3.05)])
    ob=sweep(f"Vertical_beech_picket_{i:02d}",section,c,m)
    return ob

def rev_names():
    return GATE_NAMES+tuple(f"Vertical_beech_picket_{i:02d}" for i in range(1,len(STATIONS)+1))

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True)
    ignore=a.asset/".gitignore"
    if not ignore.exists():
        with ignore.open("x",encoding="ascii") as f:f.write("*\n")
    if ignore.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H010 Vale • decorative pressure-mounted doorway gate",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Closed decorative arrangement, zero actual child safety claims. Alternate open render is a geometric pose, not latch operation."
    fixed=collection("01 Fixed U frame and jamb pads",c)
    moving=collection("02 Independent moving leaf",c)
    trim=collection("03 Closed-position visual latch / hinge caps",c)
    sage,_=mat("Deep warm sage • satin coated uprights",.42,(.220,.262,.208))
    sage2,_=mat("Desaturated mineral sage • leaf edge",.40,(.251,.293,.236))
    carbon,_=mat("Cocoa gray • pressure pad and hinge polymer",.70,(.083,.071,.058))
    tan,_=mat("Brushed umber metal • adjuster details",.373,(.337,.261,.170),.75)
    latch,_=mat("Quiet antique clay • visual release tab",.45,(.395,.220,.148))
    beech=material_beech(a.out);beech.name="Oiled pale beech • vertical gate infill"
    for im in bpy.data.images:
        if im.name.startswith("H002 Beech"):im.name=im.name.replace("H002 Beech","H010 Beech")
    coat_rect(fixed,"Floor_level_threshold",-380.,380.,-19.5,19.5,0.,22.4,sage,r=4.7,ed=1.1)
    for side,sg in (("Left",-1.),("Right",1.)):
        a0,a1=sorted((sg*351.,sg*378.))
        coat_rect(fixed,side+"_fixed_pressure_stile",a0,a1,-16.2,16.2,22.4,717.,sage,r=3.5,ed=.80)
        coat_rect(fixed,side+"_upright_soft_cap",a0-.35,a1+.35,-16.65,16.65,717.,723.2,carbon,r=4.29,ed=.50)
        for i,z in enumerate((64.,684.),1):
            s0,s1=sorted((sg*374.,sg*389.))
            shaft(fixed,side+f"_pressure_stud_{i}",sg,z,tan)
            v,f,u=annulus(0,z,10.5,5.65,s0,s1,6)
            obj(fixed,side+f"_thumb_adjuster_{i}",([(d,x,y) for x,y,d in v],f,u),tan,.64)
            x0,x1=sorted((sg*399.7,sg*404.6))
            around_x(fixed,side+f"_padded_head_shell_{i}",17.8,0.,z,x0,x1,carbon,.76)
            x0,x1=sorted((sg*404.6,sg*JAMB))
            around_x(fixed,side+f"_jamb_pad_{i}",20.0,0.,z,x0,x1,carbon,.91)
    for nm,z in (("Upper",660.),("Lower",104.)):
        coat_rect(trim,nm+"_fixed_hinge_bridge",-371.,-344.,-12.5,12.5,z+10.65,z+18.8,sage,r=3.,ed=.7)
        obj(trim,nm+"_fixed_hinge_pin",blank(circle(-344,0,5.5,48),flat(z-20),flat(z+20)),tan,.65)
        obj(moving,nm+"_moving_lug",annulus(-344,0,12.,5.86,z-10.8,z+10.0,54),carbon,.31)
        coat_rect(moving,nm+"_leaf_hinge_bridge",-345.,-315.,-8.4,8.4,z-6.6,z+6.6,sage2,r=2.3,ed=.63)
    coat_rect(moving,"Left_leaf_stile",-331.,-306.,-12.2,12.2,49.1,topz(-318)-4.,sage2,r=3.7,ed=.80)
    coat_rect(moving,"Right_leaf_stile",306.,331.,-12.2,12.2,49.1,topz(318)-4.,sage2,r=3.7,ed=.80)
    coat_rect(moving,"Leaf_lower_rail",-320.,320.,-12.7,12.7,39.,61.2,sage2,r=4.,ed=.85)
    archtop(moving,sage2)
    for i,x in enumerate(STATIONS,1):slat(moving,i,x,beech)
    # Distinct hinge-side spaces also have fixed flanking posts, model-only.
    coat_rect(moving,"Left_leaf_inner_shoulder",-301.,-284.,-9.,9.,57.,topz(-293)-17.9,beech,r=2.8,ed=.66)
    coat_rect(moving,"Right_leaf_inner_shoulder",284.,301.,-9.,9.,57.,topz(293)-17.9,beech,r=2.8,ed=.66)
    coat_rect(trim,"Fixed_latch_catch",344.,367.,-19.,19.,685.,713.,carbon,r=4.2,ed=.88)
    coat_rect(moving,"Moving_latch_cover",311.,344.,-22.,22.,681.,715.,carbon,r=5.8,ed=1.12)
    coat_rect(moving,"Release_visual_tab",316.,338.,-12.,12.,715.,718.1,latch,r=3.8,ed=.52)
    coat_rect(moving,"Lower_leaf_stop",315.,337.,-10.,10.,47.8,60.4,carbon,r=3.9,ed=.54)
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,
                             export_materials="EXPORT",export_image_format="AUTO")

def load(a):
    f=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(f))
    bpy.context.view_layer.update()

def moving_names():
    return rev_names()+("Upper_leaf_hinge_bridge","Lower_leaf_hinge_bridge",
                        "Left_leaf_inner_shoulder","Right_leaf_inner_shoulder")

def pose(angle,names):
    center=Vector(HINGE)*.001
    transform=Matrix.Translation(center)@Matrix.Rotation(math.radians(angle),4,"Z")@Matrix.Translation(-center)
    for n in names:
        ob=bpy.context.scene.objects[n];ob.matrix_world=transform@ob.matrix_world
    bpy.context.view_layer.update()

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type in {"CAMERA","LIGHT"} for o in bpy.context.scene.objects):
        raise ValueError(f"Expected {EXPECTED} asset-only parts: got {len(obs)}")
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
            op=sum(not e.is_manifold for e in bm.edges)
            deg=sum(f.calc_area()<1e-14 for f in bm.faces)
            vol=bm.calc_volume(signed=True)
            if op or deg or vol<=0 or not o.data.uv_layers:
                raise ValueError(f"{n} open {op}, invalid {deg}, volume {vol}")
            rows.append({"part":n,"raw_open_edges":raw,"checked_open_edges":op,"volume_m3":vol})
        finally:bm.free()
    pads=[]
    for side,sg in (("Left",-1.),("Right",1.)):
        for i,z in enumerate((64.,684.),1):
            o=obs[side+f"_jamb_pad_{i}"]
            for y,dz in ((-9.,0.),(9.,0.),(0.,6.)):
                reach=ray(o,(sg*422,y,z+dz),(-sg,0,0)).x
                close(reach,sg*JAMB,.047,"four pad planar contact")
                pads.append(round(reach,3))
    sill=ray(obs["Floor_level_threshold"],(0,0,-8),(0,0,1)).z
    close(sill,0.,.052,"threshold bottom")
    slats=[]
    for i,x in enumerate(STATIONS,1):
        p=obs[f"Vertical_beech_picket_{i:02d}"]
        low=ray(p,(x,0,41),(0,0,1)).z
        high=ray(p,(x,0,750),(0,0,-1)).z
        close(low,57.,.045,"lower seat overlap")
        close(high,topz(x)-17.9,.095,"arched upper seat overlap")
        slats.append(round(high,2))
    for n,z in (("Upper",660.),("Lower",104.)):
        bore=ray(obs[n+"_moving_lug"],(-344,0,z),(1,0,0)).x+344
        close(bore,5.86,.048,"hinge shaft radial opening")
    names=moving_names()
    base={n:obs[n].matrix_world.copy() for n in names}
    samples=[]
    try:
        for angle in (-18.,-38.,-65.):
            for n in names:obs[n].matrix_world=base[n]
            bpy.context.view_layer.update()
            pose(angle,names)
            x0=min((obs[n].matrix_world@v.co).x*1000 for n in names for v in obs[n].data.vertices)
            x1=max((obs[n].matrix_world@v.co).x*1000 for n in names for v in obs[n].data.vertices)
            bottom=min((obs[n].matrix_world@v.co).z*1000 for n in names for v in obs[n].data.vertices)
            if x0<-(JAMB-1) or x1>(JAMB-1) or bottom<22.5:raise ValueError("display sweep leaves jamb or threshold envelope")
            samples.append({"angle":angle,"extent_x_mm":[round(x0,2),round(x1,2)],"bottom_mm":round(bottom,2)})
    finally:
        for n in names:obs[n].matrix_world=base[n]
        bpy.context.view_layer.update()
    return {"format":label,"passed":True,"parts":rows,"jamb_plane_probe_x_mm":pads,
            "wooden_picket_tops_mm":slats,"display_pose_envelopes":samples,
            "scope":"Jamb clearance and geometry only; not tested as a child barrier; latch, safety and pressure are decorative"}

def audit(a):
    load(a)
    d=verify(a.format)
    if a.format=="blend":
        maps=[i for i in bpy.data.images if i.name.startswith("H010 Beech")]
        if len(maps)!=3 or any(not i.packed_file or tuple(i.size)!=(2048,2048) for i in maps):
            raise ValueError("native wood maps must be packed")
        d["packed_maps"]=len(maps)
    else:
        f=a.out/(ID+".glb")
        with f.open("rb") as t:
            h,v,size=struct.unpack("<4sII",t.read(12))
            k,j=struct.unpack("<I4s",t.read(8))
            if h!=b"glTF" or v!=2 or size!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB")
            info=json.loads(t.read(k))
        ims=info.get("images",[])
        if len(info.get("meshes",[]))!=EXPECTED or len(ims)<3 or any("bufferView" not in im for im in ims):
            raise ValueError("editable parts or embedded material data missing")
        d["embedded_maps"]=len(ims)
    print("H010 QA "+json.dumps(d),flush=True)

def render(a):
    out=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if out.exists():raise FileExistsError(out)
    load(a)
    sc=bpy.context.scene
    if a.view=="open":pose(-65.,moving_names())
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for d in p.devices:d.use=(d.type=="OPTIX")
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.75);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.exposure=-.20
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00004))
    photo,_=mat("Photo only • warm dark stone",.84,(.346,.319,.271))
    bpy.context.object.data.materials.append(photo)
    if a.view=="open":
        jamb,_=mat("Photo only • matte neutral mock jamb",.74,(.402,.386,.338))
        room=collection("Photo only • non-asset wall faces",sc.collection)
        coat_rect(room,"Mock jamb left",-525,-410,-48,59,0,753,jamb,r=2.0,ed=.31)
        coat_rect(room,"Mock jamb right",410,525,-48,59,0,753,jamb,r=2.0,ed=.31)
    sc.world=bpy.data.worlds.new("Photo only • quiet warm ambient");sc.world.use_nodes=True
    env=sc.world.node_tree.nodes["Background"];env.inputs["Color"].default_value=(.45,.49,.53,1.);env.inputs["Strength"].default_value=.39
    for xyz,power,sz,col in (((-.64,-1.19,1.27),111,1.10,(1.,.946,.862)),
                              (( .73,.66,1.14),95,.77,(1.,.975,.912)),
                              (( .63,-.88,.46),27,.63,(.891,.940,1.))):
        bpy.ops.object.light_add(type="AREA",location=xyz)
        light=bpy.context.object;light.data.energy=power;light.data.shape="DISK";light.data.size=sz;light.data.color=col
        aim(light,(0,0,.43))
    bpy.ops.object.camera_add()
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.clip_start=.001
    if a.view=="hero":pos,focus,scale=(.55,-1.63,.88),(0,0,.371),1.185
    elif a.view=="open":pos,focus,scale=(.60,-1.58,1.12),(-.024,-.173,.369),1.385
    elif a.view=="back":pos,focus,scale=(-.52,1.62,.89),(0,0,.372),1.187
    else:pos,focus,scale=(.58,-.80,.845),(.239,-.009,.640),.428
    cam.location=pos;cam.data.ortho_scale=scale;aim(cam,focus)
    sc.render.filepath=str(out);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=args()
    {"build":build,"audit":audit,"render":render}[a.action](a)
