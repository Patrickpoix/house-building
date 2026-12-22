"""H008 • Aeris, manual bicycle floor pump. Modeling scale, not engineering data.
Reference products (form/function studies, no copied files, exact shapes or marks):
https://ride.lezyne.com/products/classic-floor-drive
https://www.topeak.com/us/en/product/1293-joeblow---sport-2stage
Original muted olive body, independent wood handle, analog scale, hose and thumb
lever chuck. No gas, pressure, sealing, actual calibration, or safety validation.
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
from h003_mailbox import coat_rect
from h004_house_number import annulus, circle, punch
from h005_raincoat_valet import sweep

ID="H008"
HEAD_X=64.
HEAD_Y=-25.
UV_WOOD=330.
GS=(0.,-28.,489.)
GV=(0.,.555,.83185)
GN=(0.,-.83185,.555)
HANDLE_PARTS=("Left_turned_beech_grip","Right_turned_beech_grip","Handle_metal_bridge","Actual_sliding_piston_rod")
EXPECTED=29
REFS=("https://ride.lezyne.com/products/classic-floor-drive",
      "https://www.topeak.com/us/en/product/1293-joeblow---sport-2stage")

def args():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"])
    p.add_argument("revision")
    p.add_argument("--project-root",required=True,type=Path)
    p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail","gauge","stroke","base"],default="hero")
    p.add_argument("--device",choices=["OPTIX","CPU"],default="OPTIX")
    p.add_argument("--size",type=int,default=1560)
    p.add_argument("--samples",type=int,default=48)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        p.error("revision rNN/rNNN, size 320-3000, samples 4-256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():p.error("actual project required")
    a.asset=root/"assets"/"Studio"/ID
    a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        p.error("output must remain in local Studio")
    return a

def part(c,n,g,m,e=0.):
    o=solid(n,*g,m,c,(0.,0.))
    if e:finish_edges(o,e,.46)
    return o

def cyl(c,n,x,y,r,b,t,m,e=0.):
    return part(c,n,blank(circle(x,y,r,64),flat(b),flat(t)),m,e)

def sleeve(c,n,x,y,outer,inner,b,t,m,e=0.):
    return part(c,n,annulus(x,y,outer,inner,b,t),m,e)

def oriented(v,f,u):
    return [(GS[0]+x,GS[1]+GV[1]*y+GN[1]*z,GS[2]+GV[2]*y+GN[2]*z) for x,y,z in v],f,u

def dial_cyl(c,n,r,b,t,m,e=0.):
    return part(c,n,oriented(*blank(circle(0,0,r,88),flat(b),flat(t))),m,e)

def dial_sleeve(c,n,r,q,b,t,m,e=0.):
    return part(c,n,oriented(*annulus(0,0,r,q,b,t,88)),m,e)

def tube_sections(path, radius):
    rings=[]
    for i,p in enumerate(path):
        a=Vector(path[max(0,i-1)]);b=Vector(path[min(i+1,len(path)-1)])
        tangent=(b-a).normalized()
        ref=Vector((0,1,0))
        u=(ref-tangent*tangent.dot(ref)).normalized()
        v=tangent.cross(u).normalized()
        rings.append([tuple(Vector(p)+radius*(math.cos(j*math.tau/32)*u+math.sin(j*math.tau/32)*v)) for j in range(32)])
    return rings

def smooth_path(pts):
    out=[]
    for i in range(len(pts)-1):
        p=[Vector(pts[max(0,i-1)]),Vector(pts[i]),Vector(pts[i+1]),Vector(pts[min(i+2,len(pts)-1)])]
        n=max(10,round((p[2]-p[1]).length/6))
        for k in range(n):
            t=k/n
            out.append(tuple(.5*((2*p[1])+(-p[0]+p[2])*t+(2*p[0]-5*p[1]+4*p[2]-p[3])*t*t+
                           (-p[0]+3*p[1]-3*p[2]+p[3])*t*t*t)))
    return out+[tuple(pts[-1])]

def hose_path():
    pts=[(0,-29,41),(0,-71,51),(49,-112,62),(132,-96,103),(167,-52,197),
         (170,-36,326),(147,-31,479),(111,-23,546),(83,-19,553),
         (65,-22,539),(HEAD_X,HEAD_Y,508),(HEAD_X,HEAD_Y,475)]
    return smooth_path(pts)

def grip(c,name,side,m):
    profiles=[(12.,10.7),(20.,13.7),(31.,16.1),(45.,17.8),(60.,16.8),(76.,14.0),
              (90.,14.2),(105.,15.8),(113.,14.9),(118.,12.1),(121.5,7.8),(122.2,3.4)]
    sections=[[(side*x,r*math.cos(math.tau*i/56),637.+r*.84*math.sin(math.tau*i/56))
               for i in range(56)] for x,r in profiles]
    return sweep(name,sections,c,m)

def marks_and_text(c,n,items,m):
    vs=[];fs=[];uvs=[]
    for poly in items:
        v,f,u=blank(poly,flat(.93),flat(1.105))
        n0=len(v);offset=len(vs)
        assert n0==2*len(poly)
        vs+=v;fs.extend(tuple(i+offset for i in face) for face in f);uvs+=u
    return part(c,n,oriented(vs,fs,uvs),m)

def tick(a,begin,end,w):
    c,s=math.cos(a),math.sin(a)
    return [(r*c-t*s,r*s+t*c) for r,t in ((begin,-w/2),(end,-w/2),(end,w/2),(begin,w/2))]

def char_polys(text,x,y,scale):
    # Embedded vector marks (stroke coordinates; not software/system fonts).
    L=((0.,1.),(0.,0.));R=((.58,1.),(.58,0.));T=((0,1),(.58,1))
    B=((0,0),(.58,0));M=((0,.50),(.58,.50))
    UL=((0,1),(0,.5));UR=((.58,1),(.58,.50))
    LL=((0,.5),(0,0));LR=((.58,.50),(.58,0))
    defs={"0":[L,R,T,B],"1":[R],"2":[T,UR,M,LL,B],"4":[UL,M,R],
          "6":[T,L,M,LR,B],"8":[T,M,B,L,R],"B":[L,T,M,B,R],"A":[L,R,T,M],
          "R":[L,T,M,UR,((.31,.5),(.58,0.))]}
    width=.093
    out=[]
    for j,k in enumerate(text):
        for (a,b),(u,v) in defs[k]:
            dx,dy=u-a,v-b
            length=math.hypot(dx,dy)
            nx,ny=-dy/length*width/2,dx/length*width/2
            # Butt ends stop short so physical microprinting components remain distinct.
            s0=.069; a,b=a+s0*dx/length,b+s0*dy/length
            u,v=u-s0*dx/length,v-s0*dy/length
            out.append([(x+(j*.82+s)*scale,y+t*scale) for s,t in ((a+nx,b+ny),(u+nx,v+ny),(u-nx,v-ny),(a-nx,b-ny))])
    return out

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True)
    ig=a.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H008 Aeris • manual bicycle track pump",sc.collection)
    c["references"]=list(REFS)
    c["needle_state"]="Static nominal zero; decorative geometric scale, not pressure calibration"
    stand=collection("01 Stable foot base / barrel",c)
    strokes=collection("02 Independent piston / handle",c)
    gauge=collection("03 Tilted analog instrument",c)
    hose=collection("04 Braided hose / positive-bore chuck",c)
    paint,_=mat("Muted olive brown • powder-coated barrel",.40,(.278,.300,.199))
    dark,_=mat("Warm obsidian • powder coated base",.43,(.124,.105,.082),.28)
    rubber,_=mat("Graphite brown • soft tube and skid pad",.69,(.054,.047,.042))
    brass,_=mat("Brushed dark bronze • chuck finish",.37,(.386,.301,.191),.68)
    metal,_=mat("Warm satin stainless • exposed shafts",.31,(.425,.400,.349),.75)
    beige,_=mat("Light flax • dial ground",.61,(.59,.511,.381))
    ink,_=mat("Soft graphite • vector printing",.65,(.067,.058,.050))
    oxide,_=mat("Burnt cinnabar • dial pointer",.42,(.527,.207,.123))
    glass,bs=mat("Clear instrument lens",.088,(.95,.963,.97))
    bs.inputs["Transmission Weight"].default_value=1.
    bs.inputs["IOR"].default_value=1.45
    wood=material_beech(a.out);wood.name="Honey beech • turned T-grip"
    for im in bpy.data.images:
        if im.name.startswith("H002 Beech"):im.name=im.name.replace("H002 Beech","H008 Beech")
    coat_rect(stand,"Weighted_foot_base",-120.,120.,-59.,63.,5.,23.5,dark,r=21,ed=2.2)
    for n,x,y in (("front_L",-87.,-39.),("front_R",87.,-39.),("back_L",-87.,42.),("back_R",87.,42.)):
        coat_rect(stand,"Sole_pad_"+n,x-18.,x+18.,y-10.,y+10.,0.,5.,rubber,r=5.5,ed=.79)
    for n,x in (("Left",-78.),("Right",78.)):
        coat_rect(stand,n+"_nitrile_foot_tread",x-27.,x+27.,-34.,40.,23.5,27.2,rubber,r=8,ed=.86)
    cyl(stand,"Lower_cast_manifold",0.,0.,28.,23.5,45.7,dark,1.35)
    sleeve(stand,"True_hollow_pump_barrel",0.,0.,19.8,17.8,45.7,589.4,paint,.38)
    sleeve(stand,"Upper_guide_cap",0.,0.,20.6,6.7,587.8,597.,dark,.62)
    cyl(strokes,HANDLE_PARTS[3],0.,0.,5.68,385.,628.1,metal,.37)
    cyl(strokes,HANDLE_PARTS[2],0.,0.,13.6,625.4,647.3,brass,1.1)
    grip(strokes,HANDLE_PARTS[0],-1.,wood)
    grip(strokes,HANDLE_PARTS[1],1.,wood)
    sleeve(gauge,"Dial_support_collar",0.,0.,24.3,19.7,482.2,498.4,dark,.72)
    dial_cyl(gauge,"Instrument_back_housing",31.9,-13.,.15,dark,1.18)
    dial_cyl(gauge,"Matte_instrument_face",28.3,.15,.947,beige,.22)
    dial_sleeve(gauge,"Satin_instrument_bezel",33.,28.6,-.75,4.3,brass,.68)
    dial_cyl(gauge,"Clear_instrument_cover",28.57,3.2,4.15,glass,.23)
    marks=[]
    for i in range(51):
        a0=math.radians(225.-270.*i/50.)
        marks.append(tick(a0,23.1 if i%5==0 else 25.15,27.6,.40 if i%5==0 else .21))
    for k in range(0,11,2):
        a0=math.radians(225.-27.*k);scale=3.5;lab=str(k)
        marks+=char_polys(lab,20.1*math.cos(a0)-(.6+.82*(len(lab)-1))*scale/2,20.1*math.sin(a0)-1.75,scale)
    marks+=char_polys("BAR",-3.8,-11.3,2.8)
    marks_and_text(gauge,"Molded_scale_marks_and_vector_labels",marks,ink)
    a0=math.radians(225)
    hand=tick(a0,-2.7,23.15,1.08)
    part(gauge,"Nominal_zero_pointer",oriented(*blank(hand,flat(1.18),flat(1.62))),oxide,.08)
    dial_cyl(gauge,"Pointer_center_hub",2.84,1.15,2.15,brass,.26)
    hose_start=hose_path()
    sweep("Arch_braided_hose",tube_sections(hose_start,4.35),hose,rubber)
    # Lower manifold ferrule points forward; upper ferrule points downward around the hose.
    path=[(0,-19.6,41),(0,-34.,41.3)]
    sweep("Manifold_hose_ferrule",tube_sections(path,7.34),hose,brass)
    cyl(hose,"Chuck_hose_ferrule",HEAD_X,HEAD_Y,7.25,464.,479.7,brass,.70)
    cyl(hose,"Chuck_main_body",HEAD_X,HEAD_Y,11.4,438.7,465.6,dark,1.3)
    sleeve(hose,"Valve_socket_open_bore",HEAD_X,HEAD_Y,10.2,4.12,422.5,438.7,brass,.59)
    lever_outline=[(438.4,-24.2),(447.,-23.2),(456.2,-20.2),(465.2,-15.3),
                   (468.,-11.3),(465.,-7.8),(459.2,-9.2),(451.7,-15.1),(441.1,-16.8)]
    v,f,u=blank(lever_outline,flat(HEAD_X-7.6),flat(HEAD_X+7.6))
    part(hose,"Molded_thumb_lock_lever",([(d,y,z) for z,y,d in v],f,u),brass,.77)
    # Cradle is an anchored offset pad under the stored head, rather than a floating hose loop.
    coat_rect(hose,"Low_profile_head_dock_bridge",12.8,65.,-28.,-13.,434.1,441.6,paint,r=3.9,ed=.63)
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,
                             export_materials="EXPORT",export_image_format="AUTO")

def load(a):
    f=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(f))
    bpy.context.view_layer.update()

def reachable(ob,p,n,max_mm):
    inv=ob.matrix_world.inverted()
    yes,_,_,_=ob.ray_cast(inv@(Vector(p)*.001),(inv.to_3x3()@Vector(n)).normalized(),distance=max_mm*.001)
    return yes

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type in {"LIGHT","CAMERA"} for o in bpy.context.scene.objects):
        raise ValueError(f"Expected {EXPECTED} meshes; got {len(obs)}: {list(obs)}")
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
            op=sum(not e.is_manifold for e in bm.edges)
            degen=sum(f.calc_area()<1e-14 for f in bm.faces)
            vol=bm.calc_volume(signed=True)
            if op or degen or vol<=0 or not o.data.uv_layers:
                raise ValueError(f"{n}: open {op} degenerate {degen} volume {vol}")
            rows.append({"part":n,"raw_open":raw,"validated_open":op,"volume_m3":vol})
        finally:bm.free()
    for n,x,y in (("front_L",-87.,-39.),("front_R",87.,-39.),("back_L",-87.,42.),("back_R",87.,42.)):
        close(ray(obs["Sole_pad_"+n],(x,y,-5),(0,0,1)).z,0.,.042,"foot contact")
    cap=obs["Upper_guide_cap"];tube=obs["True_hollow_pump_barrel"];rod=obs[HANDLE_PARTS[3]]
    cap_radius=ray(cap,(0,0,593),(1,0,0)).x
    inner_barrel=ray(tube,(0,0,481),(1,0,0)).x
    rod_radius=ray(rod,(10.,0,607),(-1,0,0)).x
    close(cap_radius,6.7,.045,"actual cap bore")
    close(inner_barrel,17.8,.045,"actual barrel internal bore")
    close(rod_radius,5.68,.045,"actual piston rod")
    open_run=ray(obs["Valve_socket_open_bore"],(HEAD_X,HEAD_Y,428.4),(1,0,0)).x-HEAD_X
    close(open_run,4.12,.055,"actual chuck nozzle bore")
    if reachable(obs["Valve_socket_open_bore"],(HEAD_X,HEAD_Y,413.),(0,0,1),31.):
        raise ValueError("Nozzle tunnel is obstructed")
    marks=obs["Molded_scale_marks_and_vector_labels"]
    dial_hits=0
    for i in range(51):
        a0=math.radians(225.-270.*i/50.);x,y=26.0*math.cos(a0),26.0*math.sin(a0)
        p,_,_=oriented([(x,y,8.)],[],[])
        if not reachable(marks,p[0],tuple(-d for d in GN),12.):
            raise ValueError(f"Missing actual raised dial tick {i}")
        dial_hits+=1
    def hose_center(p):
        # Project through the two endpoint fittings: confirms each physical hose end mates.
        return reachable(obs["Arch_braided_hose"],p,(1,0,0),22.)
    if not hose_center((-8.,-31.3,41.)) or not hose_center((HEAD_X-9.,HEAD_Y,476.6)):
        raise ValueError("Hose endpoint witness missing")
    return {"format":label,"ok":True,"parts":rows,"rubber_feet":4,"rod_guide_clear_mm":round(cap_radius-rod_radius,3),
            "barrel_inner_radius_mm":round(inner_barrel,3),"open_chuck_diameter_mm":round(open_run*2,3),
            "dial_ct":dial_hits,"visual_hose_connection_checks":2,"limits":"Geometry only, not a tested pressure instrument, sealing, actual stroke capacity or rated valve compatibility"}

def audit(a):
    load(a)
    d=verify(a.format)
    if a.format=="blend":
        maps=[i for i in bpy.data.images if i.name.startswith("H008 Beech")]
        if len(maps)!=3 or any(not i.packed_file or tuple(i.size)!=(2048,2048) for i in maps):
            raise ValueError("Expected 3 native packed maps")
        d["packed"]=len(maps)
    else:
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12))
            m,t=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or t!=b"JSON":raise ValueError("Invalid GLB header")
            data=json.loads(f.read(m))
        ims=data.get("images",[])
        if len(data.get("meshes",[]))!=EXPECTED or len(ims)<3 or any("bufferView" not in i for i in ims):
            raise ValueError("Expected standalone part meshes and embedded materials")
        d["embedded"]=len(ims)
    print("H008 QA "+json.dumps(d),flush=True)

def render(a):
    p=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if p.exists():raise FileExistsError(p)
    load(a)
    s=bpy.context.scene
    if a.view=="stroke":
        for n in HANDLE_PARTS:s.objects[n].location.z+=.152
        bpy.context.view_layer.update()
    s.render.engine="CYCLES";s.cycles.samples=a.samples;s.cycles.use_denoising=True
    if a.device=="OPTIX":
        c=bpy.context.preferences.addons["cycles"].preferences;c.compute_device_type="OPTIX";c.refresh_devices()
        if not any(d.type=="OPTIX" for d in c.devices):raise RuntimeError("OptiX unavailable")
        for d in c.devices:d.use=(d.type=="OPTIX")
        s.cycles.device="GPU"
    else:s.cycles.device="CPU"
    s.render.resolution_x=a.size;s.render.resolution_y=round(a.size*.75);s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.view_settings.view_transform="AgX";s.view_settings.exposure=-.23
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00005))
    photo,_=mat("Studio only • medium mushroom stone",.81,(.345,.300,.247))
    bpy.context.object.data.materials.append(photo)
    s.world=bpy.data.worlds.new("Studio only • calm skylight");s.world.use_nodes=True
    bg=s.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.404,.46,.52,1.);bg.inputs["Strength"].default_value=.40
    for loc,pow_,sz,tint in (((-.57,-.71,1.21),68.,.75,(1.,.941,.871)),
                             ((.63,.65,.92),61.,.57,(1.,.971,.912)),
                             ((.49,-.41,.57),19.,.44,(.901,.940,1.))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        o=bpy.context.object;o.data.energy=pow_;o.data.shape="DISK";o.data.size=sz;o.data.color=tint
        aim(o,(0,0,.405))
    bpy.ops.object.camera_add()
    cam=bpy.context.object;s.camera=cam;cam.data.type="ORTHO";cam.data.clip_start=.001
    if a.view=="hero":pos,focus,scale=(.40,-1.07,.671),(.026,-.043,.330),.963
    elif a.view=="stroke":pos,focus,scale=(.42,-1.06,.740),(.024,-.042,.408),1.12
    elif a.view=="gauge":pos,focus,scale=(.06,-.39,.727),(.013,-.028,.486),.159
    elif a.view=="base":pos,focus,scale=(.27,-.51,.37),(.022,-.041,.067),.355
    else:pos,focus,scale=(.27,-.49,.715),(.042,-.023,.502),.265
    cam.location=pos;cam.data.ortho_scale=scale;aim(cam,focus)
    s.render.filepath=str(p);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=args()
    {"build":build,"audit":audit,"render":render}[a.action](a)
