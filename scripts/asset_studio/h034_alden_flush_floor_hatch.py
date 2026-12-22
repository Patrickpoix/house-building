"""H034 • Alden, original flush lift-out floor access hatch visual asset.

First-party functional references:
https://www.howegreen.com/product/access-cover-howe-green-2500-series
https://www.bilco.com/ProductDetail/Flush-Lift-Handle-30

Original hardwood-infilled removable tray, recessed pivoting pulls and metal
sill ring. No structural, fire, access, walking load or installation claims.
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
from h002_boot_jack import blank,close,flat,material_beech,ray,rounded
from h003_mailbox import bearing,coat_rect
from h004_house_number import circle,punch
from h005_raincoat_valet import sweep
from h009_city_stroller import cyl_x

ID="H034"
REFS=("https://www.howegreen.com/product/access-cover-howe-green-2500-series",
      "https://www.bilco.com/ProductDetail/Flush-Lift-Handle-30")
FRAME="One_piece_recessed_sill_frame"
PULLS=(("L",-135.),("R",135.))
Y=-113.
Z=-6.74
COVER="Liftout_structural_wood_infill_pan"
BANDS=((-238.1,-143.26),(-142.67,-48.12),(-47.44,47.02),(47.68,142.11),(142.72,238.1))
BOARDS=tuple("Quarter_sawn_infill_course_"+str(i+1) for i in range(5))
MOVING=("Liftout_structural_wood_infill_pan", "Continuous_slim_perimeter_lid_insert", "Quarter_sawn_infill_course_1",
        "Quarter_sawn_infill_course_2", "Quarter_sawn_infill_course_3", "Quarter_sawn_infill_course_4",
        "Quarter_sawn_infill_course_5", "L_undertray_structural_web", "R_undertray_structural_web",
        "L_bowl_bottom", "L_recessed_flush_pull_rim", "L_bowl_continuous_under_wall",
        "L_recessed_pull_pin", "L_fixed_pull_bearing_left", "L_fixed_pull_bearing_right",
        "L_fold_flat_pull_loop", "R_bowl_bottom", "R_recessed_flush_pull_rim",
        "R_bowl_continuous_under_wall", "R_recessed_pull_pin", "R_fixed_pull_bearing_left",
        "R_fixed_pull_bearing_right", "R_fold_flat_pull_loop")
EXPECTED=29

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"]);p.add_argument("revision")
    p.add_argument("--project-root",required=True,type=Path);p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail","open"],default="hero")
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
    if ed:finish_edges(o,ed,.50)
    return o

def loop4(c,n,rows,m,x=0.,y=0.,ed=0.):
    """Actual rounded rectangular section annulus, with no floor cap."""
    v=[];f=[];uv=[];Q=36
    for a,b,d,z,r in rows:v.extend((x+p,y+q,z) for p,q in rounded(-a,a,b,d,r))
    for i in range(len(rows)):
        j=(i+1)%len(rows)
        for k in range(Q):
            h=(k+1)%Q
            f.append((i*Q+k,i*Q+h,j*Q+h,j*Q+k))
            uv.append(((k/Q,i/len(rows)),((k+1)/Q,i/len(rows)),
                       ((k+1)/Q,(i+1)/len(rows)),(k/Q,(i+1)/len(rows))))
    return part(c,n,(v,f,uv),m,ed)

def surround():
    return [(313,-269,269,-59.1,12.4),(313,-269,269,-55.0,12.2),(302,-258,258,-54.8,10.9),
            (302,-258,258,-3.1,11.0),(306,-262,262,-1.14,11.8),(304.8,-260.9,260.9,0.,11.2),
            (288.79,-244.79,244.79,0.,6.9),(287.85,-243.85,243.85,-1.75,6.5),
            (287.85,-243.85,243.85,-26.4,6.53),(274.12,-230.12,230.12,-26.4,5.6),
            (274.12,-230.12,230.12,-33.7,5.6),(285.92,-241.92,241.92,-34.1,6.05),
            (285.92,-241.92,241.92,-59.1,6.05)]

def plank(c,i,m):
    y0,y1=BANDS[i]
    v,f,u=blank(rounded(-282.3,282.3,y0,y1,4.0),flat(-19.05),flat(0.0))
    uv=[[(v[j][1]/165.+i*.297,v[j][0]/683.+i*.093) for j in p] for p in f]
    return part(c,BOARDS[i],(v,f,uv),m,.32)

def bushing(c,n,x,y,m):
    o=loop4(c,n+"_recessed_flush_pull_rim",[(25.6,-20.41,20.41,-2.91,5.95),
            (26.26,-21.18,21.18,-1.06,6.57),(25.25,-20.70,20.70,-.26,6.45),
            (20.65,-16.89,16.89,-.26,4.64),(19.81,-16.42,16.42,-1.14,4.40),
            (19.22,-16.14,16.14,-2.78,4.31)],m,x,y,.16)
    return o

def grip(c,n,x,m):
    a=loop4(c,n+"_fold_flat_pull_loop",[(14.5,-4.54,22.83,-8.18,4.02),
      (15.47,-5.62,23.99,-7.31,4.71),(15.68,-6.0,24.20,-3.31,4.91),
      (14.85,-5.28,23.42,-2.31,4.55),(11.7,-2.61,20.72,-2.31,3.77),
      (11.13,-1.99,19.94,-3.31,3.42),(11.13,-1.99,19.94,-7.38,3.42),
      (11.62,-2.62,20.65,-8.18,3.72)],m,x,Y,.18)
    return a

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True);ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H034 Alden • lift-out floor access assembly",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Floor hatch scale prop with removable pan, actual open frame and flush folding pull loops. Not construction, egress, load, weather or fire certification."
    frame=collection("01 Continuous sill surround and gasket",c)
    mobile=collection("02 Lift-out removable pan and hardwood boards",c)
    pulls=collection("03 Two actual recessed adjustable-looking folds",mobile)
    wood=material_beech(cfg.out);wood.name="Warm honey oak look • recessed top inlay"
    for i in bpy.data.images:
        if i.name.startswith("H002 Beech "):i.name=i.name.replace("H002 Beech ","H034 Wood-look ")
    steel,_=mat("Smoky satin bronze • framing and pan seams",.431,(.238,.179,.127),.56)
    copper,_=mat("Deep champagne • quiet trim and fold-loops",.405,(.404,.290,.170),.63)
    rubber,_=mat("Bitter dark cocoa • separate acoustic threshold gasket",.741,(.114,.081,.058))
    dark,_=mat("Dark umber • tray and cup liners",.534,(.125,.100,.079),.31)
    loop4(frame,FRAME,surround(),steel,ed=.32)
    loop4(frame,"Continuous_compression_seat_gasket",[(286.35,-242.35,242.35,-26.51,6.3),
           (286.35,-242.35,242.35,-25.08,6.3),(277.4,-233.4,233.4,-25.02,5.3),
           (277.4,-233.4,233.4,-26.59,5.3)],rubber,ed=.21)
    for x,s in ((-293.4,"L"),(293.4,"R")):
        for y,n in ((-171.5,"lower"),(171.5,"upper")):
            p=blank(circle(x,y,3.1,46),flat(-.64),flat(-.16))
            part(frame,s+"_"+n+"_visible_rim_pin",p,copper,.14)
    coat_rect(mobile,COVER,-285.1,285.1,-241.05,241.05,-25.08,-19.1,
              dark,r=5.91,ed=.69)
    loop4(mobile,"Continuous_slim_perimeter_lid_insert",[(285.1,-241.05,241.05,-19.9,5.99),
          (285.1,-241.05,241.05,-1.18,6.0),(284.2,-240.15,240.15,-.28,5.72),
          (282.18,-238.20,238.20,-.28,4.46),(282.18,-238.20,238.20,-19.9,4.46)],
          steel,ed=.28)
    for i in range(5):
        bo=plank(mobile,i,wood)
        if i==1:
            for n,x in PULLS:
                cut=coat_rect(mobile,"Temporary_recessed_lift_pocket",x-25.72,x+25.72,Y-16.63,Y+33.95,-20.8,1.32,
                              dark,r=7.4,ed=.49)
                punch(bo,cut)
    for x,s in ((-186.,"L"),(186.,"R")):
        coat_rect(mobile,s+"_undertray_structural_web",x-10.4,x+10.4,-214.,214.,-42.8,-23.1,
                  steel,r=4.61,ed=.57)
    for n,x in PULLS:
        yc=Y+8.55
        coat_rect(pulls,n+"_bowl_bottom",x-23.8,x+23.8,yc-22.7,yc+22.7,-19.42,-16.4,
                   dark,r=7.4,ed=.49)
        bushing(pulls,n,x,yc,copper)
        loop4(pulls,n+"_bowl_continuous_under_wall",[(24.51,-23.73,23.73,-18.62,7.2),
              (24.8,-24.0,24.0,-3.1,7.45),(23.2,-21.3,23.1,-3.16,6.95),
              (22.7,-20.8,22.4,-18.39,6.51)],dark,x,yc,.18)
        cyl_x(pulls,n+"_recessed_pull_pin",x-18.4,x+18.4,Y,Z,2.61,steel,.37)
        for sign,s in ((-1.,"left"),(1.,"right")):
            a0,b0=sorted((x+sign*15.4,x+sign*19.25))
            bearing(pulls,n+"_fixed_pull_bearing_"+s,a0,b0,Y,Z,3.55,2.67,steel)
        grip(pulls,n,x,copper)
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(cfg.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(cfg.out/(ID+".glb")),export_format="GLB",export_extras=True,
                             export_materials="EXPORT",export_image_format="AUTO")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def swing_pull(deg):
    sc=bpy.context.scene
    p=Vector((0.,Y,Z))*.001
    m=Matrix.Translation(p)@Matrix.Rotation(math.radians(deg),4,"X")@Matrix.Translation(-p)
    for n,x in PULLS:
        o=sc.objects[n+"_fold_flat_pull_loop"];o.matrix_world=m@o.matrix_world
    bpy.context.view_layer.update()

def park_cover():
    sc=bpy.context.scene
    m=Matrix.Translation(Vector((.081,.655,.043)))
    for n in MOVING:sc.objects[n].matrix_world=m@sc.objects[n].matrix_world
    bpy.context.view_layer.update()

def bnd(o,i,fn):return 1e3*fn((o.matrix_world@v.co)[i] for v in o.data.vertices)

def clear(o,p,d,l):
    v=o.matrix_world.inverted()
    h,_,_,_=o.ray_cast(v@(Vector(p)*.001),(v.to_3x3()@Vector(d)).normalized(),distance=l*.001)
    return not h

def verify(label):
    sc=bpy.context.scene;obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in sc.objects):
        raise ValueError(f"{len(obs)} parts, expected {EXPECTED}")
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);v=bm.calc_volume(signed=True)
            if bad or v<=0 or not o.data.uv_layers or any(f.calc_area()<1.e-14 for f in bm.faces):
                raise ValueError(f"{n}: open={bad}, volume={v}")
            rows.append((n,raw,bad,round(v,11)))
        finally:bm.free()
    frame=obs[FRAME]
    z=ray(frame,(298.,0.,15.),(0,0,-1)).z
    close(z,0.,.075,"integral frame top datum")
    for i,(y0,y1) in enumerate(BANDS):
        y=(y0+y1)/2;u=ray(obs[BOARDS[i]],(0.,y,19.),(0,0,-1)).z
        close(u,z,.08,"individual inlay is flush")
    for n,x in PULLS:
        if bnd(obs[n+"_fold_flat_pull_loop"],2,max)>-1.9:raise ValueError("stowed loop rises above floor")
        if not clear(obs[BOARDS[1]],(x,Y,14.),(0,0,-1),35.):
            raise ValueError("recessed pull pocket contains solid wood")
    moved={n:obs[n].matrix_world.copy() for n in MOVING}
    heights=[]
    try:
        swing_pull(70.)
        for n,x in PULLS:
            q=bnd(obs[n+"_fold_flat_pull_loop"],2,max)
            if q<13.0:raise ValueError("pull did not emerge above plane")
            heights.append(round(q,3))
        park_cover()
        for x in (-235.,0.,235.):
            for y in (-192.,0.,192.):
                p=(x,y,13.)
                if not clear(frame,p,(0,0,-1),85.) or not clear(obs[COVER],p,(0,0,-1),85.):
                    raise ValueError("parked lid or rim still obstructs an access sample")
    finally:
        for n,m in moved.items():obs[n].matrix_world=m
        bpy.context.view_layer.update()
    box=[[min(bnd(o,i,min) for o in obs.values()) for i in range(3)],
         [max(bnd(o,i,max) for o in obs.values()) for i in range(3)]]
    return {"format":label,"passed":True,"parts":rows,"bounds_mm":box,"pulls_raised_mm_above_floor":heights,
            "unobstructed_access_probes":9,"scope":"Geometry only"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        im=[i for i in bpy.data.images if i.name.startswith("H034 Wood-look ")]
        if len(im)!=3 or any(not i.packed_file or tuple(i.size)!=(2048,2048) for i in im):
            raise ValueError("three packed wood maps expected")
        d["packed_maps"]=len(im)
    else:
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("GLB header")
            q=json.loads(p.read(k))
        ims=q.get("images",[])
        if len(q.get("meshes",[]))!=EXPECTED or len(ims)<3 or any("bufferView" not in i for i in ims):
            raise ValueError("editable independent parts and embedded texture expected")
        d["glb_maps"]=len(ims)
    print("H034 QA "+json.dumps(d),flush=True)

def floor_stage(sc):
    c=collection("Photo only • floor cutaway around the object",sc.collection)
    olive,_=mat("Photo only • dark burnt wax oak surroundings",.73,(.158,.117,.079))
    pit,_=mat("Photo only • cocoa charcoal foundation recess",.841,(.065,.049,.040))
    for a,b,y0,y1,i in ((-1090.,-306.,-900.,1090.,1),(306.,1090.,-900.,1090.,2),
                         (-306.,306.,-900.,-262.6,3),(-306.,306.,262.6,1090.,4)):
        coat_rect(c,"Photo gallery floor edge "+str(i),a,b,y0,y1,-60.3,-.13,olive,r=4.50,ed=.84)
    coat_rect(c,"Photo deep floor pit bottom",-390.,390.,-356.,356.,-196.,-165.,pit,r=5.,ed=1.5)
    coat_rect(c,"Photo underfloor plank left",-361.,-313.,-302.,303.,-162.,-55.,pit,r=4.5,ed=1.2)
    coat_rect(c,"Photo underfloor plank right",313.,361.,-302.,303.,-162.,-55.,pit,r=4.5,ed=1.2)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;floor_stage(sc)
    if a.view!="hero":swing_pull(70.)
    if a.view=="open":park_cover()
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for d in p.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.81);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.61
    sc.world=bpy.data.worlds.new("Photo only • dim indirectly lit interior");sc.world.use_nodes=True
    r=sc.world.node_tree.nodes["Background"];r.inputs["Color"].default_value=(.433,.459,.485,1.)
    r.inputs["Strength"].default_value=.37
    for pos,power,sz,col in (((-.551,-.619,.834),125.,.537,(1.,.921,.833)),
                              ((.628,.32,.705),80.,.705,(1.,.963,.912)),
                              ((.233,.611,.597),35.,.414,(.885,.932,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(0,.067,-.015))
    if a.view=="hero":pos,focus,scale=(.499,-.673,.836),(0.,0.,-.009),.844
    elif a.view=="open":pos,focus,scale=(.827,-.628,1.385),(.017,.286,-.028),1.376
    else:pos,focus,scale=(.401,-.481,.496),(.103,-.10,-.007),.376
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.001;aim(cam,focus)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
