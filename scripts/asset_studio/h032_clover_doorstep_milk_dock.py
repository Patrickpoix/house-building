"""H032 • Clover Dock, original fixed doorstep milk-bottle exchange station.

First-party function references:
https://www.milkandmore.co.uk/Pantry-%26-Home/Milk-Minders-%26-Doorstep-Storage/milk-and-more-milk-minder/p/73911
https://kerrsdairy.co.uk/new-insulated-milk-box-carrier/
https://www.milksafes.co.uk/

Original porch dock without a carry handle: dedicated upright bottle wells,
thermal-looking liner and flipped weather cap. Not a food storage guarantee,
temperature certification, theft protection, or generic portable picnic cooler.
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
from h003_mailbox import coat_rect,bearing
from h004_house_number import circle,punch,upright
from h005_raincoat_valet import sweep
from h009_city_stroller import cyl_x

ID="H032"
REFS=("https://www.milkandmore.co.uk/Pantry-%26-Home/Milk-Minders-%26-Doorstep-Storage/milk-and-more-milk-minder/p/73911",
      "https://kerrsdairy.co.uk/new-insulated-milk-box-carrier/","https://www.milksafes.co.uk/")
PIV=(0.,110.1,269.0)
OPEN=-95.
D=39.6
WELLS=(("AL",-57.6,-50.8),("AR",57.6,-50.8),("BL",-57.6,50.8),("BR",57.6,50.8))
LID=("Pitched_rain_cap","Continuous_lid_thermal_insert","Copper_finger_concealed_pull",
     "Inner_lid_underside_gasket","Moving_lid_center_hinge","Moving_lid_left_hinge","Moving_lid_right_hinge")
CASSETTE="Fixed_foam_four_bottle_cassette"
EXPECTED=36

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

def front(c,n,p,y0,y1,m,ed=0.):
    return part(c,n,upright(blank(p,flat(-y1),flat(-y0))),m,ed)

def shell(c,n,m,rows):
    rings=[[(x,y,z) for x,y in rounded(-w,w,y0,y1,r)] for w,y0,y1,r,z in rows]
    return sweep(n,rings,c,m,False)

def roundplate(c,n,x,y,r,z0,z1,m,ed=0.):
    return part(c,n,blank(circle(x,y,r,72),flat(z0),flat(z1)),m,ed)

def annular(c,n,x,y,p,m):
    ns=88;v=[];f=[];uv=[]
    for r,z in p:v.extend((x+r*math.cos(math.tau*k/ns),y+r*math.sin(math.tau*k/ns),z) for k in range(ns))
    for j in range(len(p)):
        i=(j+1)%len(p)
        for k in range(ns):
            q=(k+1)%ns
            f.append((j*ns+k,j*ns+q,i*ns+q,i*ns+k))
            uv.append(((k/ns,j/len(p)),((k+1)/ns,j/len(p)),((k+1)/ns,(j+1)/len(p)),(k/ns,(j+1)/len(p))))
    o=part(c,n,(v,f,uv),m)
    for t in o.data.polygons:t.use_smooth=True
    return o

def cap(c,n,material):
    def pitched(x,y):return 266.8+.025*(y+128.)+.58*(1.-(x/137.)**2)
    v,f,u=blank(rounded(-140,140,-125,118.,17.),pitched,lambda x,y:pitched(x,y)+8.3)
    return part(c,n,(v,f,u),material,.81)

def icon(c,m):
    # Legible anonymous bottle emblem, not letters or a copied brand.
    p=[(-8.9,143.),(-8.7,158.8),(-5.2,163.5),(-4.1,165.7),(-4.1,171.1),
       (4.1,171.1),(4.1,165.7),(5.2,163.5),(8.7,158.8),(8.9,143.),(7.2,141.5),(-7.2,141.5)]
    a=front(c,"Milk_bottle_symbol_bright_outline",p,-116.64,-115.48,m,.30)
    h=[(x*.74,155.9+(z-155.9)*.83) for x,z in p]
    q=front(c,"Temporary_symbol_inner_cut",h,-117.91,-114.91,m)
    punch(a,q)
    front(c,"Milk_emblem_small_fill_line",rounded(-4.67,4.67,149.01,150.17,.48),-116.55,-115.41,m,.19)

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True);ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H032 Clover Dock • dedicated four-bottle doorstep exchange",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Fixed exterior delivery dock with four separate bottle wells, no carrying handles or unrestricted cooler cavity. No temperature, spoilage, safety or security claims."
    body=collection("01 Plinth and stationary insulated-looking shell",c)
    inside=collection("02 Four cylindrical bottle chambers",c)
    roof=collection("03 Weather flap and molded lid lining",c)
    pier=collection("04 Fixed hinge and bottle pictogram",c)
    green,_=mat("Smoky lichen • satin double-wall housing skin",.459,(.183,.251,.189),.22)
    clay,_=mat("Quiet auburn oxide • raised weather cover",.438,(.359,.178,.118),.25)
    foam,_=mat("Oatmeal • fine foam looking bottle separator",.737,(.376,.304,.211))
    cream,_=mat("Smoothed cream taupe • removable tube lining",.579,(.419,.351,.249),.12)
    dark,_=mat("Warm graphite • base and compression seals",.721,(.101,.077,.061))
    bronze,_=mat("Old bronze • hinge and lettering",.397,(.415,.316,.187),.60)
    coat_rect(body,"Heavy_stationary_rubber_skirt",-126,126,-109,112,4.5,31.85,dark,r=13.33,ed=1.18)
    for x,s in ((-89.,"L"),(89.,"R")):
        for y,q in ((-70.,"front"),(77.,"rear")):
            coat_rect(body,s+"_"+q+"_porch_floor_foot",x-15,x+15,y-16,y+16,0.,9.3,dark,r=6.7,ed=.86)
    shell(body,"Continuous_gently_tapered_outer_case",green,[(114,-104.,103.,14.1,18.3),(122,-107.,107.,15.4,25.4),
         (130,-116.1,114.3,17.9,49.5),(134.1,-116.1,116.6,18.5,233.9),
         (133.2,-115.,116.4,18.1,256.1),(130.6,-112.7,113.7,17.3,262.4),
         (116.4,-102.3,102.7,14.6,262.4),(114.2,-100.9,101.,14.,251.),
         (112.8,-99.1,99.,13.6,51.4),(105.7,-92.,92.,13.,30.4)])
    coat_rect(body,"Wall_facing_station_guide_rail",-91,91,111.2,120.2,175.4,194.8,dark,r=3.8,ed=.54)
    for x,s in ((-67.5,"L"),(67.5,"R")):
        front(body,s+"_rear_slotted_receiver_boss",circle(x,183.2,3.64,52),119.62,122.41,bronze,.33)
    block=coat_rect(inside,CASSETTE,-111.7,111.7,-95.31,95.95,35.69,248.0,foam,r=11.9,ed=1.0)
    for n,x,y in WELLS:
        tool=roundplate(inside,"Temporary_bottle_well",x,y,36.95,32.,251.,foam,.34)
        punch(block,tool)
        annular(inside,n+"_formed_bottle_chamber_wall",x,y,[(35.9,39.0),(36.79,41.3),
          (36.79,244.),(36.4,249.),(35.97,251.2),(34.22,251.2),(32.75,248.1),
          (32.7,241.0),(32.7,45.6),(33.63,39.0)],cream)
        roundplate(inside,n+"_true_bottom_buffer",x,y,33.71,35.1,D,dark,.63)
        annular(inside,n+"_circular_bottle_seat_thread",x,y,[(29.93,39.28),(31.48,39.28),
          (31.52,39.8),(31.22,40.12),(30.0,40.04)],cream)
    cap(roof,LID[0],clay)
    coat_rect(roof,"Continuous_lid_thermal_insert",-112,112,-98.7,103.5,260.2,268.8,foam,r=13.45,ed=1.03)
    coat_rect(roof,"Inner_lid_underside_gasket",-119,119,-103.2,107.92,258.1,261.2,dark,r=15.2,ed=.67)
    coat_rect(roof,"Copper_finger_concealed_pull",-41.2,41.2,-127.3,-116.4,263.6,271.4,bronze,r=4.32,ed=.62)
    py,pz=PIV[1:]
    for a,b,n in ((-109.,-85.,"left"),(-30,-7.3,"inner_left"),(7.3,30,"inner_right"),(85.,109.,"right")):
        bearing(pier,"Fixed_lid_hinge_"+n,a,b,py,pz,5.1,2.5,bronze)
    for a,b,n in ((-80.,-34.,"left"),(-5.2,5.2,"center"),(34.,80.,"right")):
        bearing(roof,"Moving_lid_"+n+"_hinge",a,b,py,pz,5.04,2.48,bronze)
    cyl_x(pier,"Captive_hinge_pin",-113.9,113.9,py,pz,2.33,bronze,.31)
    icon(pier,bronze)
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

def tilt(deg):
    p=Vector(PIV)*.001
    m=Matrix.Translation(p)@Matrix.Rotation(math.radians(deg),4,"X")@Matrix.Translation(-p)
    for n in LID:
        o=bpy.context.scene.objects[n];o.matrix_world=m@o.matrix_world
    bpy.context.view_layer.update()

def bnd(o,i,fn):return 1000.*fn((o.matrix_world@v.co)[i] for v in o.data.vertices)

def clear(o,p,d,l):
    iv=o.matrix_world.inverted()
    h,_,_,_=o.ray_cast(iv@(Vector(p)*.001),(iv.to_3x3()@Vector(d)).normalized(),distance=l*.001)
    return not h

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
            if bad or v<=0 or not o.data.uv_layers or any(f.calc_area()<1.e-14 for f in bm.faces):
                raise ValueError(f"{n}: open={bad}, volume={v}")
            rows.append((n,raw,bad,round(v,11)))
        finally:bm.free()
    tray=obs[CASSETTE];lid=obs[LID[0]]
    mem={n:obs[n].matrix_world.copy() for n in LID}
    samples=[]
    try:
        tilt(OPEN)
        for n,x,y in WELLS:
            tube=obs[n+"_formed_bottle_chamber_wall"]
            for dx,dy in ((0,0),(-27.,0),(27.,0),(0,-27.),(0,27.)):
                P=(x+dx,y+dy,315.)
                if not all(clear(o,P,(0,0,-1),270.) for o in (lid,tube,tray)):
                    raise ValueError("actual upright bottle access path is obstructed")
            r=ray(obs[n+"_true_bottom_buffer"],(x,y,130.),(0,0,-1)).z
            close(r,D,.10,"individual bottle seat")
            side=ray(tube,(x,y,123.),(1,0,0)).x
            close(side-x,32.7,.13,"dedicated bottle holder radius")
            samples.append([n,round(r,3),round(side-x,3)])
    finally:
        for n,m in mem.items():obs[n].matrix_world=m
        bpy.context.view_layer.update()
    for x,s in ((-89.,"L"),(89.,"R")):
        for y,k in ((-70.,"front"),(77.,"rear")):
            close(ray(obs[s+"_"+k+"_porch_floor_foot"],(x,y,-8.),(0,0,1)).z,0.,.08,"positive floor contact")
    for x,y in ((0.,0.),(0.,47.)):
        p=ray(tray,(x,y,280.),(0,0,-1)).z
        close(p,248.,.10,"fixed cell divider, not a generic cooler compartment")
    b=[[min(bnd(o,j,min) for o in obs.values()) for j in range(3)],
       [max(bnd(o,j,max) for o in obs.values()) for j in range(3)]]
    return {"format":label,"passed":True,"parts":rows,"bounds_mm":b,"bottle_wells":samples,
            "closed_contents_form":"4 separate upright chambers","scope":"Geometric only, no food storage or cooling assurance"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));k,j=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or j!=b"JSON":raise ValueError("GLB header")
            q=json.loads(f.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("materials",[]))!=6:
            raise ValueError("editable individual meshes or PBR palette missing")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("UV missing")
        d["glb_materials"]=len(q["materials"])
    print("H032 QA "+json.dumps(d),flush=True)

def bottles(sc):
    c=collection("Photo only • glass-format bottle witnesses",sc.collection)
    m,_=mat("Photo only • pale cream bottle witness",.49,(.489,.406,.314))
    k,_=mat("Photo only • muted cinnamon seal caps",.428,(.281,.133,.084),.21)
    for title,x,y in (WELLS[0],WELLS[2],WELLS[3]):
        rings=[]
        for z,r in ((39.58,25.),(42.,28.4),(48.,29.5),(140.,29.5),(164.,29.1),(180.,25.9),
           (191.,20.5),(200.,17.1),(208.,15.),(216.,14.5),(219.,15.6),(222.,15.6)):
            rings.append([(a,b,z) for a,b in circle(x,y,r,72)])
        sweep("Photo non-business milk-bottle silhouette "+title,rings,c,m,True)
        roundplate(c,"Photo foil-colored cap "+title,x,y,16.31,221.4,225.52,k,.43)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    if a.view!="hero":tilt(OPEN)
    if a.view=="open":bottles(sc)
    c=collection("Photo only • muted porch background",sc.collection)
    grey,_=mat("Photo only • deep brown gray porch floor",.844,(.126,.097,.071))
    wall,_=mat("Photo only • dark cinnamon stained entry",.857,(.091,.067,.044))
    coat_rect(c,"Photo clay porch paver",-915.,915.,-830.,811.,-37.,-.32,grey,r=11.3,ed=1.41)
    coat_rect(c,"Photo wall at sheltered porch",-799.,799.,192.8,218.6,-29.,789.,wall,r=13.2,ed=1.69)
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
    sc.view_settings.exposure=-1.58
    sc.world=bpy.data.worlds.new("Photo only • dim gray morning fill");sc.world.use_nodes=True
    k=sc.world.node_tree.nodes["Background"];k.inputs["Color"].default_value=(.433,.465,.502,1.)
    k.inputs["Strength"].default_value=.39
    for pos,power,sz,col in (((-.345,-.559,.588),65.,.34,(1.,.927,.834)),
                              ((.416,-.374,.429),43.,.42,(1.,.972,.910)),
                              ((.245,-.220,.684),18.,.29,(.880,.935,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(0.,0.,.187))
    if a.view=="hero":pos,focus,scale=(.387,-.528,.411),(0,.002,.141),.478
    elif a.view=="open":pos,focus,scale=(.336,-.603,.634),(0,.003,.253),.633
    else:pos,focus,scale=(.245,-.431,.617),(.047,-.013,.22),.393
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.0009;aim(cam,focus)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
