"""H013 • Alder Court ground-standing two-chamber parcel drop cabinet.

First-party function/scale references (original styling and geometry):
Brizebox Large standalone https://www.brizebox.com/product/standalone-large/
Bobi Cargo https://bobi.com/en/mail-and-parcel-box-bobi-cargo/

Deep receiving hopper instead of a mail slit, drop space, separate lower
retrieval door and floor cushion. Parametric Blender geometry, not hardware
plans. All checks are geometric only, not security, rain or load testing.
"""
from pathlib import Path
import argparse
import json
import math
import re
import struct
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim, collection, finish_edges, mat, solid
from h002_boot_jack import blank, close, flat, ray, rounded
from h003_mailbox import coat_rect, faceplate, bearing
from h004_house_number import circle, upright
from h009_city_stroller import pipe

ID="H013"
REFS=("https://www.brizebox.com/product/standalone-large/",
      "https://bobi.com/en/mail-and-parcel-box-bobi-cargo/")
H=(0.,-176.,652.)
D=(-215.,-190.,0.)
HA=52.
DA=-101.
W=232.
BACK=201.
FRONT=-179.
TH=2.6
FLOOR0=(-174.,654.)
FLOOR1=(46.,460.)
PAD_TOP=82.
RECEIVE="Receive_face"
TRAY="Folded_hopper_tray"
DOOR="Lower_retrieval_door"
PAD="Impact_pad"
PARTS=(RECEIVE,TRAY,"Hopper_left_cheek","Hopper_right_cheek","Hopper_tail_lip",
       "Hopper_bent_handle","Hopper_handle_L","Hopper_handle_R","Parcel_icon",
       "Pull_chevron","Receive_inner_stiffener","Hopper_pivot_L","Hopper_pivot_R")
DOOR_PARTS=(DOOR,"Door_inside_top_welt","Door_inside_bottom_welt","Door_pull",
            "Door_pull_bottom_anchor","Door_pull_top_anchor","Cylinder_face",
            "Door_hinge_leaf_A","Door_hinge_leaf_B","Door_hem_left","Door_hem_right")

def args():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"])
    p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True)
    p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","receive","retrieve","detail"],default="hero")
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
        p.error("output must remain in local asset folder")
    return a

def part(c,n,vfu,m,bevel=0.):
    o=solid(n,*vfu,m,c,(0.,0.))
    if bevel:finish_edges(o,bevel,.46)
    return o

def formed_shell(c,n,z0,z1,m):
    """True thin continuous U. Radius and thickness persist round both rear bends."""
    r=17.
    def rail(inset):
        rr=r-inset
        p=[(-W+inset,FRONT)]
        for i in range(19):
            t=math.pi-math.pi*i/36.
            p.append((-W+r+rr*math.cos(t),BACK-r+rr*math.sin(t)))
        for i in range(19):
            t=math.pi/2.-math.pi*i/36.
            p.append((W-r+rr*math.cos(t),BACK-r+rr*math.sin(t)))
        p.append((W-inset,FRONT))
        return p
    return part(c,n,blank(rail(0)+rail(TH)[::-1],flat(z0),flat(z1)),m,.32)

def yz(c,n,outline,x0,x1,m,bevel=0.):
    v,f,u=blank(outline,flat(x0),flat(x1))
    return part(c,n,([(d,y,z) for y,z,d in v],f,u),m,bevel)

def xz(c,n,outline,d0,d1,m,bevel=0.):
    return part(c,n,upright(blank(outline,flat(d0),flat(d1))),m,bevel)

def roof_z(y):return 932.+.038*(y+202.)

def in_plane(c,n,width,start,end,th,m,ed):
    """Sloped sheet with material thickness measured normal to the face."""
    y,z=start;dy=end[0]-y;dz=end[1]-z
    d=math.hypot(dy,dz)
    ny,nz=-dz*th/d,dy*th/d
    return yz(c,n,[(y,z),(end[0],end[1]),(end[0]+ny,end[1]+nz),(y+ny,z+nz)],
              -width/2.,width/2.,m,ed)

def glyph(c,n,pts,d0,d1,m,width):
    """Infinite millimetre plane X/Z. Multiple capped, non-overlapping strokes."""
    v=[];f=[];u=[]
    for (x0,z0),(x1,z1) in pts:
        dx=x1-x0; dz=z1-z0;q=math.hypot(dx,dz)
        ex,ez=dx/q,dz/q;nx,nz=-ez*width/2,ex*width/2
        # Tiny intentional dark gap separates laser-cut segments.
        s=.58
        x0+=s*ex;z0+=s*ez;x1-=s*ex;z1-=s*ez
        m0,f0,u0=upright(blank([(x0+nx,z0+nz),(x1+nx,z1+nz),
                                  (x1-nx,z1-nz),(x0-nx,z0-nz)],flat(d0),flat(d1)))
        k=len(v);v.extend(m0);f.extend(tuple(i+k for i in face) for face in f0);u.extend(u0)
    return part(c,n,(v,f,u),m,.12)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True)
    ig=a.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H013 Alder Court • dual-chamber package cabinet",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Original scale prop. Hinged hopper and access door, independent drop cavity. Not a tested rain, lock, load or security product."
    shell=collection("01 Folded weather hood, carcass and base",c)
    hopper=collection("02 Parcel-receive hopper and hinge hardware",c)
    lower=collection("03 Separate retrieval door and cushion",c)
    stone,_=mat("Pebble taupe • fine powder-coated case",.468,(.317,.275,.221),.21)
    ox,_=mat("Mulberry brown • satin folded steel",.462,(.202,.091,.076),.18)
    inner,_=mat("Graphite violet • interior lining",.54,(.114,.099,.111),.19)
    brass,_=mat("Satin cognac • brushed bronze pulls",.398,(.441,.312,.194),.59)
    steel,_=mat("Smoke silicate • fastener steel",.31,(.165,.171,.172),.65)
    elast,_=mat("Warm graphite • rebound pad and plinth",.752,(.085,.070,.060))
    glaze,_=mat("Oat enamel • quiet parcel icon",.449,(.558,.481,.360),.10)
    formed_shell(shell,"One_piece_rear_and_side_wrap",34.,938.,stone)
    footprint=rounded(-245,245,-201,213,13.)
    part(shell,"Forward_rain_deflecting_pitched_cap",blank(footprint,
         lambda _x,y:roof_z(y),lambda _x,y:roof_z(y)+3.0),stone,.53)
    yz(shell,"Left_fold_return",[(-197,920),(211,935.5),(211,940.),(-197,924.5)],-244,-240.5,stone,.41)
    yz(shell,"Right_fold_return",[(-197,920),(211,935.5),(211,940.),(-197,924.5)],240.5,244,stone,.41)
    in_plane(shell,"Front_continuous_drip_bead",475,(-199,924),(-183,931),2.6,stone,.47)
    coat_rect(shell,"Recessed_moulded_plinth",-218.5,218.5,-164,187,7.5,43.,elast,r=12.5,ed=1.0)
    for x,tag in ((-169.,"L"),(169.,"R")):
        for y,end in ((-116.,"front"),(140.,"rear")):
            coat_rect(shell,f"{tag}_{end}_floor_isolator",x-26.,x+26.,y-22.,y+22.,0.,9.,elast,r=7.2,ed=.74)
    coat_rect(shell,"Raised_bottom_pan",-229,229,-179,199,51.5,55.,inner,r=6.5,ed=.49)
    coat_rect(lower,PAD,-205,205,-158,175,55.,PAD_TOP,elast,r=15.,ed=2.15)
    for i in range(11):
        x=-175.+35.*i
        coat_rect(lower,f"Impact_pad_raised_rib_{i+1:02}",x-3.1,x+3.1,-140.,159.,81.2,83.4,
                  elast,r=1.8,ed=.44)
    for sig,n in ((-1.,"L"),(1.,"R")):
        a0,b0=sorted((sig*207.,sig*229.))
        yz(shell,n+"_continuous_return_jamb",[(-192,62),(-174,62),(-174,926),(-192,926)],
           a0,b0,inner,.95)
        a0,b0=sorted((sig*201.,sig*218.))
        bearing(shell,n+"_hopper_fixed_bush",a0,b0,H[1],H[2],12.,6.5,steel)
        a0,b0=sorted((sig*188.6,sig*219.))
        yz(hopper,"Hopper_pivot_"+n,circle(H[1],H[2],6.3,44),a0,b0,brass,.28)
        for z,t in ((90.,"sill"),(879.,"head")):
            xz(shell,n+"_"+t+"_flush_rivet",circle(sig*220,z,3.8,36),192.,193.2,steel,.22)
    faceplate(shell,"Dark_head_reveal",-213,213,914.,932.,177.4,191.4,3.1,inner,.64)
    faceplate(shell,"Horizontal_separator",-212,212,622.,634.,175.,190.,2.8,inner,.52)
    faceplate(shell,"Sill_above_shadow_plinth",-214,214,50.,74.,169.,190.,3.8,inner,.57)
    faceplate(hopper,RECEIVE,-211.3,211.3,654.,912.,187.2,192.55,12.8,ox,1.23)
    faceplate(hopper,"Receive_inner_stiffener",-194,194,661.,686.,180.0,187.4,3.5,inner,.42)
    in_plane(hopper,TRAY,384.,FLOOR0,FLOOR1,2.6,inner,.40)
    for sg,n in ((-1.,"left"),(1.,"right")):
        a0,b0=sorted((sg*189.6,sg*192.))
        yz(hopper,"Hopper_"+n+"_cheek",[(FLOOR0[0],FLOOR0[1]),(FLOOR1[0],FLOOR1[1]),
             (55.,494.),(-123.,699.),(-174.,716.)],a0,b0,inner,.54)
    in_plane(hopper,"Hopper_tail_lip",383.8,FLOOR1,(53.0,482.0),2.35,inner,.35)
    for x,n in ((-76.,"L"),(76.,"R")):
        faceplate(hopper,"Hopper_handle_"+n,x-10.,x+10.,827.,848.,191.,217.,5.9,brass,.92)
    pipe(hopper,"Hopper_bent_handle",[(-76,-208,837.5),(-65,-224,837.8),
        (-45,-228,838),(45,-228,838),(65,-224,837.8),(76,-208,837.5)],7.4,brass,True,(0,0,1))
    icon=[((-11,777),(0,782)),((0,782),(11,777)),((11,777),(11,765)),
          ((11,765),(0,759)),((0,759),(-11,765)),((-11,765),(-11,777)),
          ((-9,775),(0,771)),((0,771),(9,775)),((0,769),(0,761))]
    glyph(hopper,"Parcel_icon",icon,192.30,193.44,glaze,.96)
    glyph(hopper,"Pull_chevron",[((-5,750),(0,746)),((0,746),(5,750))],192.31,193.44,glaze,.92)
    faceplate(lower,DOOR,-212,212,77.5,616.5,186.9,192.05,12.5,ox,1.14)
    for z,n in ((89.,"bottom"),(600.,"top")):
        faceplate(lower,"Door_inside_"+n+"_welt",-192,192,z,z+9.,178.,187.,3.9,inner,.53)
    for x,n in ((-197.,"left"),(197.,"right")):
        faceplate(lower,"Door_hem_"+n,x-4.,x+4.,100.,598.,177.4,187.1,3.4,inner,.58)
    for z,n in ((330.,"bottom"),(434.,"top")):
        faceplate(lower,"Door_pull_"+n+"_anchor",157.,178.,z-10.,z+10.,192.,215.5,5.6,brass,.68)
    pipe(lower,"Door_pull",[(167.5,-207,330.),(168,-220,343.),(168.,-222,361.),
        (168.,-222,405.),(168,-220,420.),(167.5,-207.,434.)],7.2,brass,True,(1,0,0))
    xz(lower,"Cylinder_face",circle(168.,286.,10.5,48),192.02,195.41,steel,.34)
    for z,n in ((150.,"A"),(542.,"B")):
        coat_rect(shell,"Fixed_vertical_hinge_pin_"+n,-221.1,-208.9,-196.1,-183.9,z-21.,z+21.,
                  steel,r=5.7,ed=.34)
        faceplate(lower,"Door_hinge_leaf_"+n,-214.,-195.,z-13.,z+13.,184.6,190.3,2.5,inner,.41)
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",
                             export_extras=True,export_materials="EXPORT")

def load(a):
    f=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(f))
    bpy.context.view_layer.update()

def pose(names,angle,axis,pivot):
    p=Vector(pivot)*.001
    m=Matrix.Translation(p)@Matrix.Rotation(math.radians(angle),4,axis)@Matrix.Translation(-p)
    for n in names:
        o=bpy.context.scene.objects[n];o.matrix_world=m@o.matrix_world
    bpy.context.view_layer.update()

def mm_minmax(o):
    pts=[o.matrix_world@v.co for v in o.data.vertices]
    return [[1000.*f(v[k] for v in pts) for k in range(3)] for f in (min,max)]

def at(o,point,vec,length):
    iv=o.matrix_world.inverted()
    hit,pos,_,_=o.ray_cast(iv@(Vector(point)*.001),(iv.to_3x3()@Vector(vec)).normalized(),
                           distance=length*.001)
    return ((o.matrix_world@pos)*1000.) if hit else None

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"Expected {EXPECTED} independent meshes; got {len(obs)}")
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            seams=sum(not e.is_manifold for e in bm.edges)
            if seams and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
            broken=sum(not e.is_manifold for e in bm.edges)
            vol=bm.calc_volume(signed=True)
            if broken or vol<=0 or any(f.calc_area()<1e-14 for f in bm.faces) or not o.data.uv_layers:
                raise ValueError(f"{n}: open={broken}, signed cubic metres={vol}")
            rows.append((n,seams,broken,round(vol,11)))
        finally:bm.free()
    for sig,s in ((-1.,"L"),(1.,"R")):
        for y,k in ((-116.,"front"),(140.,"rear")):
            close(ray(obs[f"{s}_{k}_floor_isolator"],(169.*sig,y,-9.),(0,0,1)).z,0.,.075,"four positive floor supports")
    wrap=obs["One_piece_rear_and_side_wrap"]
    outer=ray(wrap,(0,225,300),(0,-1,0)).y
    inner=ray(wrap,(0,170,300),(0,1,0)).y
    close(outer-inner,TH,.10,"genuine bent rear sheet thickness")
    low=obs[PAD]
    for x in (-145.,0.,145.):
        for y in (-76.,79.):
            p=ray(low,(x,y,150),(0,0,-1))
            close(p.z,PAD_TOP,.10,"genuine lower package bed")
    cap=obs["Forward_rain_deflecting_pitched_cap"]
    slopes=[ray(cap,(0,y,971),(0,0,-1)).z for y in (-150.,151.)]
    close(slopes[1]-slopes[0],.038*301.,.10,"projecting pitched canopy")
    hface=obs[RECEIVE];door=obs[DOOR];tray=obs[TRAY]
    close(ray(hface,(0,-234,795),(0,1,0)).y,-192.55,.09,"closed hopper face")
    close(ray(door,(0,-234,368),(0,1,0)).y,-192.05,.09,"closed retrieval face")
    moving={n:obs[n].matrix_world.copy() for n in PARTS+DOOR_PARTS}
    accepted=[]
    try:
        pose(PARTS,HA,"X",H)
        for x in (-140.,0.,140.):
            for y in (-102.,-20.,58.):
                p=ray(tray,(x,y,730),(0,0,-1))
                if not 650.<p.z<730.:raise ValueError("open hopper has no shaped package deck")
                accepted.append(round(p.z,2))
        for x in (-144.,0.,144.):
            for z in (830.,876.):
                if at(hface,(x,-437,z),(0,1,0),271.) is not None:
                    raise ValueError("posed face blocks upper parcel opening")
        pose(DOOR_PARTS,DA,"Z",D)
        for x in (-145.,0.,145.):
            for z in (132.,267.,400.):
                if at(door,(x,-484,z),(0,1,0),324.) is not None:
                    raise ValueError("posed retrieval door obstructs rectangular loading window")
    finally:
        for n,m in moving.items():obs[n].matrix_world=m
        bpy.context.view_layer.update()
    bounds=[mm_minmax(o) for o in obs.values()]
    lo=[min(b[0][i] for b in bounds) for i in range(3)]
    hi=[max(b[1][i] for b in bounds) for i in range(3)]
    close(hi[0]-lo[0],490.,.75,"floor-standing cabinet width")
    close(lo[2],0.,.03,"cabinet on floor")
    close(hi[2],950.77,.8,"cabinet roof height")
    return {"format":label,"passed":True,"independent_uv_parts":len(obs),"parts":rows,
            "bounds_mm":[lo,hi],"rear_folded_sheet_mm":TH,"lower_cushion_top_mm":PAD_TOP,
            "hopper_deck_samples_mm":accepted,"receive_and_retrieve_distinct_rectangular_paths":True,
            "scope":"Static and sampled geometry only, not fit certification, security or weather test."}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        f=a.out/(ID+".glb")
        with f.open("rb") as t:
            h,v,n=struct.unpack("<4sII",t.read(12))
            k,j=struct.unpack("<I4s",t.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("GLB header")
            q=json.loads(t.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("materials",[]))!=7:
            raise ValueError("discrete geometries and exportable PBR palette expected")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("UV not exported")
        d["glb_pbr_materials"]=len(q["materials"])
    print("H013 QA "+json.dumps(d),flush=True)

def pac(c,place):
    """Photo witness only: plain, unbranded recycled cardboard package."""
    box,_=mat("Photo only • warm kraft board",.785,(.405,.278,.164))
    seam,_=mat("Photo only • paper tape",.681,(.522,.377,.240))
    shadow,_=mat("Photo only • corrugation edge",.777,(.254,.179,.117))
    if place=="receive":
        x0,x1,y0,y1,z0,z1=-146.,146.,-149.,26.,683.0,790.
    else:
        x0,x1,y0,y1,z0,z1=-136.,156.,-102.,73.,83.4,190.4
    coat_rect(c,"Photo card box",x0,x1,y0,y1,z0,z1,box,r=3.1,ed=1.15)
    coat_rect(c,"Photo visible folded box seam",x0+4,x1-4,(y0+y1)/2.-.70,(y0+y1)/2.+.70,
              z1-.18,z1+.22,shadow,r=.28,ed=.09)
    coat_rect(c,"Photo paper tape across carton",-20.,18.,y0+1.8,y1-2.1,z1-.05,z1+.52,seam,r=.9,ed=.11)
    faceplate(c,"Photo returning tongue",-20.,18.,z1-25,z1-.17,-y0-.16,-y0+.53,.85,seam,.13)
    if place=="receive":
        a=math.radians(HA)
        dx=FLOOR1[0]-FLOOR0[0];dz=FLOOR1[1]-FLOOR0[1]
        tilt=a+math.atan2(dz,dx)
        y=FLOOR0[0]-H[1];z=FLOOR0[1]-H[2]
        yr=H[1]+y*math.cos(a)-z*math.sin(a);zr=H[2]+y*math.sin(a)+z*math.cos(a)
        # Hold the carton exactly on the hopper top sheet with nominal millimetre clearance.
        dy=(y0-yr); target=zr+dy*math.tan(tilt)+2.90
        anchor=Vector((0,y0,z0))*.001
        trans=Vector((0,0,(target-z0)*.001))
        m=Matrix.Translation(trans+anchor)@Matrix.Rotation(tilt,4,"X")@Matrix.Translation(-anchor)
        for o in c.objects:o.matrix_world=m@o.matrix_world

def render(a):
    p=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if p.exists():raise FileExistsError(p)
    load(a)
    sc=bpy.context.scene
    if a.view=="receive":
        pose(PARTS,HA,"X",H)
        c=collection("Photo only • nominal parcel in delivery hopper",sc.collection)
        pac(c,"receive")
    if a.view=="retrieve":
        pose(DOOR_PARTS,DA,"Z",D)
        c=collection("Photo only • nominal parcel on lower cushion",sc.collection)
        pac(c,"retrieve")
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        pref=bpy.context.preferences.addons["cycles"].preferences
        pref.compute_device_type="OPTIX";pref.refresh_devices()
        if not any(d.type=="OPTIX" for d in pref.devices):raise RuntimeError("OptiX unavailable")
        for d in pref.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.81);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.exposure=-.18
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.000035))
    m,_=mat("Photo only • warm gray exterior paving",.84,(.331,.297,.252))
    bpy.context.object.data.materials.append(m)
    sc.world=bpy.data.worlds.new("Photo only • broad outdoor sky");sc.world.use_nodes=True
    b=sc.world.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.461,.501,.561,1.)
    b.inputs["Strength"].default_value=.47
    for pos,power,sz,col in (((-1.45,-2.1,2.61),410.,2.05,(1.,.938,.859)),
                              ((1.86,1.25,1.93),380.,1.72,(1.,.960,.903)),
                              ((1.44,-1.7,1.08),173.,1.32,(.887,.940,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(0,-.04,.49))
    if a.view=="hero":pos,focus,scale=(1.58,-2.33,1.70),(0,0,.477),1.281
    elif a.view=="receive":pos,focus,scale=(.963,-1.99,1.453),(0,-.121,.772),.81
    elif a.view=="retrieve":pos,focus,scale=(1.11,-2.06,1.30),(-.06,-.116,.404),1.16
    else:pos,focus,scale=(-.91,-1.67,1.325),(-.005,-.173,.816),.659
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.002;aim(cam,focus)
    sc.render.filepath=str(p);bpy.ops.render.render(write_still=True)

EXPECTED=60

if __name__=="__main__":
    a=args()
    {"build":build,"audit":audit,"render":render}[a.action](a)
