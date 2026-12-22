"""H003 • Rainline, post-mounted LETTER box. Not a parcel/drop box.

Physical references (scale, operating arrangement, not visual copying):
https://bobi.com/en/mailbox-bobi-classic/
https://www.bravios-usa.com/products/soprano-contemporary-designer-stand-alone-mailbox-in-stainless-steel
Original gently pitched overhanging cap, folded over-slot hood, joint/cam details,
warm clay powder coat and putty-toned post. No weatherproof certification or lock
security claim. Uses existing house-studio geometric helpers, not original data.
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
from h002_boot_jack import blank, close, flat, ray, rounded
from h004_house_number import annulus, circle, punch, upright

ID="H003"
SLOT_HINGE=(0.,-111.,1178.4)
DOOR_HINGE=(0.,-111.5,842.8)
DOOR_PARTS=("Access_door","Door_hinge_1","Door_hinge_2","Door_leaf_1","Door_leaf_2",
            "Pull_body","Pull_bracket_L","Pull_bracket_R","Key_core","Latch_cam")
SLOT_PARTS=("Letter_flap","Flap_knuckle_1","Flap_knuckle_2")
REFS=("https://bobi.com/en/mailbox-bobi-classic/",
      "https://www.bravios-usa.com/products/soprano-contemporary-designer-stand-alone-mailbox-in-stainless-steel")

def args():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"])
    p.add_argument("revision")
    p.add_argument("--project-root",required=True,type=Path)
    p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail","open","back"],default="hero")
    p.add_argument("--device",choices=["OPTIX","CPU"],default="OPTIX")
    p.add_argument("--size",type=int,default=1560)
    p.add_argument("--samples",type=int,default=48)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        p.error("revision rNN/rNNN, size 320-3000, samples 4-256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir(): p.error("expected actual project checkout")
    a.asset=root/"assets"/"Studio"/ID
    a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        p.error("output must remain in local asset folder")
    return a

def joinery(c,name,vfu,m,ed=0.):
    ob=solid(name,*vfu,m,c,(0.,0.))
    if ed:
        finish_edges(ob,ed,.44)
    return ob

def panel(c,name,xy,z0,z1,m,ed=0.):
    return joinery(c,name,blank(xy,z0,z1),m,ed)

def horizontal(c,name,x0,x1,y0,y1,z0,z1,r,m,ed=0.):
    return panel(c,name,rounded(x0,x1,y0,y1,r),flat(z0),flat(z1),m,ed)

def front(c,name,xz,d0,d1,m,ed=0.):
    return joinery(c,name,upright(blank(xz,flat(d0),flat(d1))),m,ed)

def faceplate(c,name,x0,x1,z0,z1,d0,d1,r,m,ed=0.):
    return front(c,name,rounded(x0,x1,z0,z1,r),d0,d1,m,ed)

def axle(c,name,x0,x1,y,z,r,m,ed=0.):
    v,f,u=blank(circle(y,z,r,40),flat(x0),flat(x1))
    ob=joinery(c,name,([(d,a,b) for a,b,d in v],f,u),m)
    for face in ob.data.polygons: face.use_smooth=face.index>=2
    if ed: finish_edges(ob,ed,.55)
    return ob

def bearing(c,name,x0,x1,y,z,outer,inner,m):
    v,f,u=annulus(y,z,outer,inner,x0,x1,40)
    ob=joinery(c,name,([(d,a,b) for a,b,d in v],f,u),m)
    finish_edges(ob,.20,.55)
    return ob

def roof(y): return 1236.+.085*(y+131.)
def roof_b(x,y): return roof(y)
def roof_t(x,y): return roof(y)+2.
def coat_rect(c,name,x0,x1,y0,y1,z0,z1,m,r=1.2,ed=.26):
    return horizontal(c,name,x0,x1,y0,y1,z0,z1,r,m,ed)

def shell_rail(inner=False):
    h=159.9 if inner else 162.
    y=99.9 if inner else 102.
    r=10.9 if inner else 13.
    p=[(h,-104.)]
    for i in range(17):
        t=math.pi*i/32
        p.append((h-r+r*math.cos(t),y-r+r*math.sin(t)))
    p += [(-x,y) for x,y in p[::-1]]
    return p

def folded_rail(c,name,x0,x1,sec,m,ed=.46):
    v,f,u=blank(sec,flat(x0),flat(x1))
    return joinery(c,name,([(d,a,b) for a,b,d in v],f,u),m,ed)

def parts_material():
    clay,_=mat("Satin warm clay • exterior powder",.438,(.343,.148,.089))
    tone,_=mat("Mineral taupe • post and foot",.461,(.325,.273,.224))
    lip,_=mat("Warm charcoal • recessed wear parts",.464,(.089,.069,.058))
    metal,_=mat("Satin champagne nickel • detail hardware",.325,(.516,.396,.268),.87)
    return clay,tone,lip,metal

def make(a):
    a.asset.mkdir(parents=True,exist_ok=True)
    ig=a.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*": raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system="METRIC"
    scene.unit_settings.length_unit="MILLIMETERS"
    c=collection("H003 • Rainline letterbox",scene.collection)
    c["sources"]=list(REFS)
    c["function"]="Front deposit slot and distinct retrieval door; letters only"
    c["finish"]="Warm clay powder coated shell, mushroom post, satin nickel"
    c["pose"]="Closed deliverable. Open angle studies are temporary in verification and render."
    clay,tone,lip,metal=parts_material()
    stand=collection("01 Anchored post",c)
    cabinet=collection("02 Weather shell",c)
    retrieval=collection("03 Retrieval mechanics",c)
    letter=collection("04 Letter flap",c)
    coat_rect(stand,"Anchor_foot_plate",-88,88,-74,74,0,8,tone,r=8,ed=1.3)
    coat_rect(stand,"Rectangular_post",-38,38,-32,32,8,812,tone,r=4.5,ed=.8)
    coat_rect(stand,"Upper_mount_plate",-108,108,-66,66,812,820,tone,r=5,ed=.7)
    for i,(x,y) in enumerate(((-64,-51),(64,-51),(-64,51),(64,51)),1):
        panel(stand,f"Molded_anchor_head_{i}",circle(x,y,6.1,12),flat(8),flat(12),metal,.32)
    panel(cabinet,"Bent_housing_shell",shell_rail()+shell_rail(True)[::-1],flat(822),roof_b,clay,.44)
    panel(cabinet,"Pitched_one_piece_cap",rounded(-174,174,-131,114,9),roof_b,roof_t,clay,.55)
    folded_rail(cabinet,"Cap_front_drip_hem",-164,164,[(-130,1236.9),(-128.5,1236.9),
                (-128.5,1233.7),(-125.,1231.2),(-125.6,1229.9),(-130,1232.9)],clay,.25)
    base=horizontal(cabinet,"Drained_metal_floor",-161.95,161.95,-105.9,101.95,820,823,7.0,clay,.5)
    for x in (-138.,138.):
        for y in (-80.,78.):
            cut=panel(cabinet,"temporary drainage drill",circle(x,y,2.55,40),flat(818),flat(826),clay)
            punch(base,cut)
    frontplate=faceplate(cabinet,"Two_openings_faceplate",-162,162,822,1238.07,104,106.3,3.1,clay)
    for x0,x1,z0,z1,r in ((-145.,145.,839.5,1104.7,3.1),(-129.,129.,1138.3,1177.1,1.7)):
        cut=faceplate(cabinet,"temporary aperture cutter",x0,x1,z0,z1,101,110,r,clay)
        punch(frontplate,cut)
    finish_edges(frontplate,.32,.54)
    folded_rail(cabinet,"Folded_slot_weather_hood",-145,145,[
                (-105.9,1194.4),(-133.5,1188.8),(-137.3,1184.4),
                (-136.4,1182.7),(-132.2,1186.9),(-105.9,1192.4)],clay,.45)
    folded_rail(cabinet,"Tilted_letter_guide",-128,128,[(-106,1138.0),(-79.5,1128.4),(-79.5,1126.7),(-106,1136.2)],metal,.24)
    folded_rail(cabinet,"Inner_guard_panel",-148,148,[(20,1116),(22.2,1116),(56,1064),(53.6,1064)],lip,.40)
    flap=faceplate(letter,"Letter_flap",-129.5,129.5,1138.8,1177.1,107.3,109.8,1.2,metal,.42)
    flap["axis_from_front"]="x 0, y -111.0, z 1178.4 mm"
    axle(letter,"Mail_flap_axle",-138,138,SLOT_HINGE[1],SLOT_HINGE[2],1.35,metal,.18)
    for i,(x0,x1) in enumerate(((-95,-55),(55,95)),1):
        bearing(letter,f"Flap_knuckle_{i}",x0,x1,SLOT_HINGE[1],SLOT_HINGE[2],2.55,1.49,metal)
    for i,(x0,x1) in enumerate(((-138,-98),(-49,49),(98,138)),1):
        bearing(cabinet,f"Flap_shell_bearing_{i}",x0,x1,SLOT_HINGE[1],SLOT_HINGE[2],2.50,1.49,clay)
        faceplate(cabinet,f"Flap_fixed_leaf_{i}",x0+1,x1-1,1179.95,1188.4,106.28,109.90,1.,clay,.18)
    door=faceplate(retrieval,"Access_door",-142.8,142.8,842,1102.65,106.75,109.3,3.7,clay,.54)
    door["axis_from_front"]="x 0, y -111.5, z 842.8 mm"
    for i,(x0,x1) in enumerate(((-112,-64),(64,112)),1):
        bearing(retrieval,f"Door_hinge_{i}",x0,x1,DOOR_HINGE[1],DOOR_HINGE[2],3.10,1.75,metal)
        faceplate(retrieval,f"Door_leaf_{i}",x0,x1,843.5,854.1,109.3,110.6,1.15,metal,.23)
    axle(cabinet,"Door_axle",-141.3,141.3,DOOR_HINGE[1],DOOR_HINGE[2],1.6,metal,.18)
    for i,(x0,x1) in enumerate(((-141,-115),(-61,61),(115,141)),1):
        bearing(cabinet,f"Door_fixed_bearing_{i}",x0,x1,DOOR_HINGE[1],DOOR_HINGE[2],3.15,1.75,lip)
        faceplate(cabinet,f"Door_fixed_leaf_{i}",x0+1,x1-1,835.7,842.1,106.28,109.90,1.,lip,.20)
    for side,x in (("L",-40),("R",40)):
        faceplate(retrieval,"Pull_bracket_"+side,x-5.2,x+5.2,1049.5,1070.2,109.3,122.3,2.5,metal,.46)
    faceplate(retrieval,"Pull_body",-51,51,1049,1069.5,122.3,126.5,4.15,metal,.81)
    core=front(retrieval,"Key_core",circle(0,1090.4,8.5,48),99.5,112.1,metal,.52)
    cut=faceplate(retrieval,"temporary visible key-slot cutter",-.8,.8,1086.2,1094.6,110.35,115,.55,metal)
    punch(core,cut)
    faceplate(retrieval,"Latch_cam",-2.8,13.9,1086.4,1092.5,98.2,99.5,1.14,lip,.20)
    faceplate(cabinet,"Door_recess_lower_gasket",-140.0,140.0,840.3,841.75,104,106.68,.44,lip,.12)
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_materials="EXPORT",export_extras=True)

def load(a):
    f=a.out/(ID+"."+a.format)
    if a.format=="blend": bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(f))
    bpy.context.view_layer.update()

def movable(names,hinge,degrees):
    o=bpy.context.scene.objects
    anchor=Vector(hinge)*.001
    matx=Matrix.Translation(anchor) @ Matrix.Rotation(math.radians(degrees),4,"X") @ Matrix.Translation(-anchor)
    for n in names: o[n].matrix_world=matx@o[n].matrix_world
    bpy.context.view_layer.update()

def has_ray(ob,p,v,mm):
    inv=ob.matrix_world.inverted()
    return ob.ray_cast(inv@(Vector(p)*.001),
              (inv.to_3x3()@Vector(v)).normalized(),distance=mm*.001)[0]

def verify(label):
    scene=bpy.context.scene
    obs={o.name:o for o in scene.objects if o.type=="MESH"}
    if len(obs)!=43 or any(o.type in {"CAMERA","LIGHT"} for o in scene.objects):
        raise ValueError(f"Expected 43 editable parts, got {len(obs)}: {list(obs)}")
    report=[]
    for name,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb": bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
            opening=sum(not e.is_manifold for e in bm.edges)
            invalid=sum(f.calc_area()<4e-14 for f in bm.faces)
            vol=bm.calc_volume(signed=True)
            if opening or invalid or vol<=0 or not o.data.uv_layers:
                raise ValueError(f"{name}: open {opening}, degenerate {invalid}, volume {vol}")
            report.append({"name":name,"raw_open":raw,"checked_open":opening,"positive_volume_m3":vol})
        finally: bm.free()
    roof_ob=obs["Pitched_one_piece_cap"]
    frontz=ray(roof_ob,(0,-121,1270),(0,0,-1)).z
    rearz=ray(roof_ob,(0,105,1270),(0,0,-1)).z
    close(rearz-frontz,19.21,.09,"rain cap fall over 226 mm")
    posts=[]
    for lo,hi,z in (("Anchor_foot_plate","Rectangular_post",8),("Rectangular_post","Upper_mount_plate",812),
                    ("Upper_mount_plate","Drained_metal_floor",820)):
        # The shared ray helper is deliberately capped at 400 mm. Probe each
        # splice locally from opposite sides, not from the roof and floor.
        top=ray(obs[lo],(0,0,z+20.),(0,0,-1)).z
        bot=ray(obs[hi],(0,0,z-20.),(0,0,1)).z
        close(top,z,.06,lo);close(bot,z,.06,hi);posts.append(z)
    for x in (-138,138):
        for y in (-80,78):
            if has_ray(obs["Drained_metal_floor"],(x,y,815),(0,0,1),12):
                raise ValueError("drain hole absent")
            if not has_ray(obs["Drained_metal_floor"],(x-4,y,815),(0,0,1),12):
                raise ValueError("floor missing beside drain")
    face=obs["Two_openings_faceplate"]
    for x in (-119,0,119):
        for z in (1144,1155,1168,861,942,1085):
            if has_ray(face,(x,-135,z),(0,1,0),45):
                raise ValueError("front access or letter opening obstructed by face plate")
        if not has_ray(face,(x,-135,1120),(0,1,0),45): raise ValueError("opening separator missing")
    for x in (-119.,0.,119.):
        if not has_ray(obs["Letter_flap"],(x,-134.,1152.),(0,1,0),56):
            raise ValueError("closed delivery flap missing")
    # Open-the-flap and drop-the-door test only. External mail shape and lock are not included.
    closed={n:obs[n].matrix_world.copy() for n in DOOR_PARTS+SLOT_PARTS}
    try:
        movable(SLOT_PARTS,SLOT_HINGE,73)
        movable(DOOR_PARTS,DOOR_HINGE,67)
        through=[]
        for x in (-118,-59,0,59,118):
            p=(x,-140,1151.4)
            blocked=[n for n in ("Two_openings_faceplate","Letter_flap","Folded_slot_weather_hood","Tilted_letter_guide")
                     if has_ray(obs[n],p,(0,1,0),103)]
            if blocked: raise ValueError(f"mail passage blocked at {x}: {blocked}")
            through.append(x)
        retrieval=[]
        for x in (-112.,0.,112.):
            for z in (950.,1004.,1056.):
                blocked=[n for n in ("Two_openings_faceplate","Access_door","Pull_body")
                         if has_ray(obs[n],(x,-390,z),(0,1,0),351)]
                if blocked: raise ValueError(f"retrieval swing clears no path at {x}/{z}: {blocked}")
                retrieval.append([x,z])
    finally:
        for n,value in closed.items(): obs[n].matrix_world=value
        bpy.context.view_layer.update()
    return {"format":label,"ok":True,"parts":report,"actual_roof_fall_mm":round(rearz-frontz,3),
            "post_mating_z_mm":posts,"floor_drain_holes":4,"slot_insertion_clear_samples":through,
            "door_retrieval_clear_samples":retrieval,"flap_and_door_open_degrees":[73,67],
            "note":"Geometry only; no wind-driven rain, certification, locking strength, mail service rules or physical load test"}

def audit(a):
    load(a)
    report=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12))
            z,t=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or t!=b"JSON": raise ValueError("GLB header")
            doc=json.loads(f.read(z))
        if any("uri" in b for b in doc.get("buffers",[])) or len(doc.get("meshes",[]))!=len(report["parts"]):
            raise ValueError("GLB must be self-contained with individually editable parts")
        report["embedded_buffer"]=True
    print("H003 QA "+json.dumps(report),flush=True)

def render(a):
    dest=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if dest.exists(): raise FileExistsError(dest)
    load(a)
    if a.view=="open":
        movable(DOOR_PARTS,DOOR_HINGE,67)
        movable(SLOT_PARTS,SLOT_HINGE,73)
    sc=bpy.context.scene
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences
        p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for d in p.devices:d.use=(d.type=="OPTIX")
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.75)
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX"
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00006))
    ob=bpy.context.object
    m,_=mat("Stage-only warm mineral",.84,(.54,.504,.437))
    ob.data.materials.append(m)
    sc.world=bpy.data.worlds.new("Stage-only soft sky");sc.world.use_nodes=True
    b=sc.world.node_tree.nodes["Background"]
    b.inputs["Color"].default_value=(.48,.56,.69,1.)
    b.inputs["Strength"].default_value=.40
    for location,power,sz,col in (
        ((-1.12,-1.53,2.23),300,1.71,(1.,.933,.833)),
        (( .97, 1.06,1.80),200,.95,(1.,.966,.895)),
        (( .78,-1.25,1.27), 73,.86,(.871,.927,1.))):
        bpy.ops.object.light_add(type="AREA",location=location)
        light=bpy.context.object;light.data.shape="DISK";light.data.energy=power
        light.data.size=sz;light.data.color=col;aim(light,(0.,0.,.93))
    bpy.ops.object.camera_add()
    cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.clip_start=.003
    if a.view=="hero": pos,focus,scale=(.64,-1.85,1.39),(0,0,.641),1.805
    elif a.view=="back": pos,focus,scale=(-.77,1.69,1.48),(0,0,.64),1.805
    elif a.view=="open": pos,focus,scale=(.38,-1.,1.14),(0,-.075,1.041),.711
    else: pos,focus,scale=(.33,-.86,1.20),(0,-.082,1.135),.495
    cam.location=pos;cam.data.ortho_scale=scale;aim(cam,focus)
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=args()
    {"build":make,"audit":audit,"render":render}[a.action](a)
