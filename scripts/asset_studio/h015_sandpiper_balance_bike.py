"""H015 • Sandpiper 12, pedal-free children's balance-bike prop.

First-party references for proportions, low step-over and headset details:
https://striderbikes.com/balance-bikes/12-sport/
https://www.kokua.de/likeabike-jumper/
Original low serpentine single-beam frame, saddle assembly, two equal spoked
wheels and steerable front unit. Geometry only, no child-safety or load claims.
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
from h004_house_number import annulus,circle
from h005_raincoat_valet import sweep
from h009_city_stroller import cyl_x,pipe,tire,ring_rim

ID="H015"
REFS=("https://striderbikes.com/balance-bikes/12-sport/","https://www.kokua.de/likeabike-jumper/")
R=151.
FY=-318.
RY=318.
YH=-257.
ZH=319.
SLOPE=.218
AZ=math.sqrt(1.+SLOPE*SLOPE)
SEAT_SLOPE=.212
SEAT_Y=131.
SEAT_Z=268.
TURN=20.
LIFT=39.
HEAD_P=(0.,YH,ZH)
HEAD_AXIS=(0.,SLOPE/AZ,1./AZ)
COLLAR="Rear_seat_tube_clamp"
STOPS=("Head_fixed_L_stop","Head_fixed_R_stop")
STOP="Fork_moving_stop_key"
SADDLE=("Removable_seatpost","Saddle_rail_L","Saddle_rail_R","Saddle_rail_cradle",
        "Molded_saddle_pan","Saddle_welt","Leather_saddle_upper")

def sy(z):return SEAT_Y+SEAT_SLOPE*(z-SEAT_Z)
def hy(z):return YH+SLOPE*(z-ZH)

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"]);p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True)
    p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","profile","steering","detail"],default="hero")
    p.add_argument("--device",choices=["OPTIX","CPU"],default="OPTIX")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        p.error("revision rNN/rNNN, size 320–3000, samples 4–256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():p.error("expected project checkout")
    a.asset=root/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        p.error("output must remain in local asset folder")
    return a

def part(c,n,vfu,m,edge=0.):
    ob=solid(n,*vfu,m,c,(0.,0.))
    if edge:finish_edges(ob,edge,.50)
    return ob

def ycyl(c,n,z0,z1,r,m,axis,inner=None,edge=.32):
    if inner is None:v,f,u=blank(circle(0.,0.,r,64),flat(z0),flat(z1))
    else:v,f,u=annulus(0.,0.,r,inner,z0,z1,64)
    if axis=="head":
        v=[(x,hy(z)+y/AZ,z-y*SLOPE/AZ) for x,y,z in v]
    else:
        b=math.sqrt(1.+SEAT_SLOPE**2)
        v=[(x,sy(z)+y/b,z-y*SEAT_SLOPE/b) for x,y,z in v]
    o=part(c,n,(v,f,u),m,edge)
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return o

def head_sector(c,n,a,b,z0,z1,r0,r1,m):
    def row(r,lo,hi):
        return [(r*math.sin(math.radians(lo+(hi-lo)*i/12)),
                 r*math.cos(math.radians(lo+(hi-lo)*i/12))) for i in range(13)]
    v,f,u=blank(row(r1,a,b)+row(r0,b,a),flat(z0),flat(z1))
    return part(c,n,([(x,hy(z)+y/AZ,z-y*SLOPE/AZ) for x,y,z in v],f,u),m,.08)

def ring_fade(c,n,m,sections):
    # Seat-form around smooth low-point topology, completely closed editable skin.
    rings=[]
    for w,y0,y1,r,z,wave in sections:
        base=rounded(-w,w,y0,y1,r)
        rings.append([(x*(.49+.47*(1.+math.tanh((y-136.)/30.))/2.),y,
                       z+wave*(abs(x)/w)**2+1.42*math.cos((y-75.)/164.*math.pi)) for x,y in base])
    return sweep(n,rings,c,m,True)

def wheel_spoke_web(c,n,cy,m):
    """16 independent slender closed spokes in alternating offset lace pattern."""
    v=[];f=[];u=[]
    for i in range(16):
        s=1. if i%2==0 else -1.
        t=math.tau*i/16.
        j=t+s*.262
        a=Vector((s*15.1,cy+19.8*math.cos(j),R+19.8*math.sin(j)))
        b=Vector((s*3.1,cy+123.3*math.cos(t),R+123.3*math.sin(t)))
        v0=(b-a).normalized()
        d=Vector((1.,0.,0.));nr=(d-v0*d.dot(v0)).normalized();w=v0.cross(nr)
        rings=[]
        for p,rad in ((a,1.42),(a.lerp(b,.075),1.32),(a.lerp(b,.89),1.07),(b,1.15)):
            rings.append([tuple(p+rad*(nr*math.cos(math.tau*k/16)+w*math.sin(math.tau*k/16)))
                          for k in range(16)])
        # Multiple intentionally disjoint but closed parts remain individually editable in mesh.
        k=len(v)
        v.extend(p for row in rings for p in row)
        loc=[tuple(range(15,-1,-1)),tuple(range(48,64))]
        for t in range(3):
            for i in range(16):
                j=(i+1)%16;d=t*16
                loc.append((d+i,d+j,d+j+16,d+i+16))
        f.extend(tuple(q+k for q in face) for face in loc)
        u.extend([[(.5+v[k+j][0]/70.,.5+(v[k+j][1]-cy)/315.) for j in face] for face in loc])
    o=part(c,n,(v,f,u),m)
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return o

def ribbed_grip(c,n,s,y,z,m):
    rings=[]
    for i in range(82):
        x=66.+i*.881
        r=13.15+.57*(.5+.5*math.cos(math.tau*i/5.8))**2
        r+=2.4*math.exp(-((x-67.3)/3.2)**2)+2.0*math.exp(-((x-136.8)/3.5)**2)
        cy=y+.12*(x-67.)
        rings.append([(s*x,cy+r*math.cos(math.tau*j/44.),z+r*math.sin(math.tau*j/44.)) for j in range(44)])
    return sweep(n,rings,c,m,True)

def fork_hardware(c,prefix,y,m):
    for s,tag in ((-1.,"L"),(1.,"R")):
        x0,x1=sorted((s*41.,s*48.5));cyl_x(c,prefix+"_"+tag+"_axle_end",x0,x1,y,R,9.3,m,.7)
        x0,x1=sorted((s*34.,s*41.2));cyl_x(c,prefix+"_"+tag+"_spacer",x0,x1,y,R,7.1,m,.39)

def wheel(c,n,y,mtire,mrim,alloy,ax,sand):
    tire(c,n+"_solid_foam_tyre",0.,y,R,R,45.,mtire)
    ring_rim(c,n+"_rolled_rim",0.,y,R,R,45.,mrim)
    wheel_spoke_web(c,n+"_alternating_wire_16",y,alloy)
    cyl_x(c,n+"_barrel_hub",-18.6,18.6,y,R,17.5,mrim,1.07)
    cyl_x(c,n+"_thru_axle",-45.4,45.4,y,R,5.7,ax,.39)
    for s,tag in ((-1.,"L"),(1.,"R")):
        x0,x1=sorted((s*15.1,s*21.6))
        cyl_x(c,n+"_"+tag+"_spoke_flange",x0,x1,y,R,21.2,mrim,.75)
        x0,x1=sorted((s*20.1,s*35.2))
        cyl_x(c,n+"_"+tag+"_stepped_bearing_cap",x0,x1,y,R,9.9,sand,.78)
    fork_hardware(c,n,y,ax)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);ig=a.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H015 Sandpiper • pedal-free two-wheel balance bike",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Original household model: low single beam, paired in-line wheels, separate head bearings and limiters, selectable saddle heights. No pedals or standing deck; no child-riding, load or safety certification."
    base=collection("01 Main frame, rear wheel and fixed bearings",c)
    front=collection("02 Steerable front unit and moving limit key",c)
    seat=collection("03 Removable saddle and sliding seatpost",c)
    terr,_=mat("Calcareous clay • satin powder-coated low-slung frame",.433,(.386,.184,.121),.23)
    honey,_=mat("Golden cinnamon • saddle leather and grip",.631,(.336,.190,.105))
    pan,_=mat("Walnut hull • seat shell and rear bumper",.554,(.151,.100,.067))
    tire_col,_=mat("Warm moondust • dense champagne-gray foam tyres",.687,(.257,.234,.204))
    rim,_=mat("Smoked olive • baked alloy rims",.422,(.147,.166,.133),.39)
    spoke,_=mat("Satin nickel • straight-gauge spokes",.354,(.392,.412,.386),.71)
    dark,_=mat("Deep graphite • sealed bearing and axle",.354,(.094,.086,.081),.65)
    nickel,_=mat("Bead-blasted ash bronze • pivots and collars",.37,(.425,.345,.235),.64)
    bumper,_=mat("Chestnut rubber • stem protection and keyed stops",.682,(.151,.105,.088))
    pipe(base,"Low_curved_single_beam",[(0,-240.,374.),(0,-217.,321.),(0,-182.,260.),
         (0,-123.,215.),(0,-57.,187.),(0,7.,180.),(0,69.,190.),(0,114.,216.),(0,141.,246.)],
         21.0,terr,True,(1,0,0))
    ycyl(base,"Inclined_open_head_tube",338.,430.,24.2,terr,"head",17.35,1.01)
    ycyl(base,"Upper_headset_flush_bearing",425.,441.,23.5,nickel,"head",12.24,.64)
    ycyl(base,"Lower_headset_guide",330.,340.,22.4,nickel,"head",13.0,.47)
    for n,a0,b0 in (("L",-35.,-29.),("R",29.,35.)):
        head_sector(base,"Head_fixed_"+n+"_stop",a0,b0,327.,334.,21.,29.,bumper)
    ycyl(base,"Seat_tube_open_socket",192.,288.,19.65,terr,"seat",12.75,.50)
    ycyl(base,COLLAR,279.,303.,22.2,nickel,"seat",12.72,.58)
    coat_rect(base,"Seat_collar_cam_boss",16.7,31.8,sy(289.)-7.8,sy(289.)+7.8,282.,297.,
              nickel,r=4.4,ed=.8)
    cyl_x(base,"Seat_collar_clip_axle",29.,37.4,sy(290.),290.,4.1,dark,.55)
    pipe(base,"Right_seat_clamp_lever",[(34.,sy(290.),291.),(37.,sy(290.)+8,298.),
         (35.,sy(290.)+16.,311.),(36.,sy(290.)+21.,315.)],4.0,pan,True,(1,0,0))
    for s,side in ((-1.,"L"),(1.,"R")):
        pipe(base,side+"_rear_bridge_to_dropout",[(s*9,111,203),(s*25,146,190),(s*35,189,168),
             (s*39,252,154),(s*39,318,151)],11.7,terr,True,(1,0,0))
        pipe(base,side+"_rear_stay_gusset",[(s*9,142,244),(s*17,159,220),(s*28,175,192),
             (s*36,192,162)],8.3,terr,True,(1,0,0))
        a0,b0=sorted((s*36.,s*43.))
        cyl_x(base,side+"_rear_dropout_insert",a0,b0,RY,R,12.6,pan,.67)
        pipe(front,side+"_curved_fork_blade",[(s*14,hy(318.),318.),(s*29,-261,298),
             (s*37,-277,256),(s*39,-295,210),(s*40,-317,153)],10.6,terr,True,(1,0,0))
        a0,b0=sorted((s*36.,s*43.2))
        cyl_x(front,side+"_front_dropout_insert",a0,b0,FY,R,12.7,pan,.62)
    wheel(base,"Rear",RY,tire_col,rim,spoke,dark,nickel)
    wheel(front,"Front",FY,tire_col,rim,spoke,dark,nickel)
    ycyl(front,"Fork_crown_transition",308.,321.,21.5,terr,"head",None,.57)
    ycyl(front,"Moving_lower_key_carrier",318.,328.5,23.3,rim,"head",11.85,.50)
    head_sector(front,STOP,-9.,9.,324.,333.2,21.5,29.,bumper)
    ycyl(front,"Rotating_bore_steerer",314.,466.,11.94,spoke,"head",7.4,.40)
    ycyl(front,"Steerer_taper_pad",442.,479.,16.2,bumper,"head",11.4,.63)
    ycyl(front,"Oversize_riser_column",465.,535.,15.1,terr,"head",None,.86)
    ycyl(front,"Head_riser_top_button",530.,546.,12.4,nickel,"head",None,.48)
    yy=hy(533.)
    pipe(front,"Shallow_swept_bar",[(-132,yy+7.,532.),(-89,yy+2.,533.),(-46,yy-3.,527.),
         (0,yy-5.,521.),(46,yy-3.,527.),(89,yy+2.,533.),(132,yy+7.,532.)],9.7,terr,True,(0,0,1))
    for s,n in ((-1.,"L"),(1.,"R")):
        ribbed_grip(front,n+"_coiled_small_hand_grip",s,yy,532.8,honey)
        a0,b0=sorted((s*135.4,s*141.0))
        cyl_x(front,n+"_soft_handle_endplug",a0,b0,yy+8.28,532.8,13.9,pan,.87)
    coat_rect(front,"Bar_center_tactile_bumper",-35.5,35.5,yy-17.,yy+7.,515.,532.,
              bumper,r=8.7,ed=1.40)
    ycyl(seat,SADDLE[0],239.,324.,12.42,spoke,"seat",8.75,.49)
    coat_rect(seat,"Saddle_rail_cradle",-23.,23.,sy(322.)-13.,sy(322.)+15.,317.,332.,pan,r=7.60,ed=.76)
    for s,n in ((-1.,"L"),(1.,"R")):
        pipe(seat,"Saddle_rail_"+n,[(s*10,89,336),(s*12,112,327),(s*16,141,326),
             (s*17,185,332),(s*22,220,339)],3.9,nickel,True,(1,0,0))
    ring_fade(seat,"Molded_saddle_pan",pan,[(37.,83.,226.,21.5,331.2,-1.1),
         (47.,78.,231.,22.8,334.5,-.63),(48.,77.,232.,23.1,338.6,-.62)])
    ring_fade(seat,"Saddle_welt",nickel,[(48.,77.,232.,23.1,337.5,-.61),
         (50.,74.,235.,24.8,339.5,-.43),(50.8,74.,236.,25.,341.2,-.37)])
    ring_fade(seat,"Leather_saddle_upper",honey,[(50.,74.,236.,25.,339.8,-.43),
         (53.,72.,239.,26.2,343.5,.2),(51.7,74.8,236.1,25.1,349.4,.4),
         (44.,79.,232.,22.8,354.,.72),(35.,84.,225.,21.,355.2,.23)])
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,
                             export_materials="EXPORT")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def steer(a):
    p=Vector(HEAD_P)*.001
    m=Matrix.Translation(p)@Matrix.Rotation(math.radians(a),4,Vector(HEAD_AXIS))@Matrix.Translation(-p)
    for n in FRONT_PARTS:
        o=bpy.context.scene.objects[n];o.matrix_world=m@o.matrix_world
    bpy.context.view_layer.update()

def lift():
    m=Matrix.Translation(Vector((0.,SEAT_SLOPE*LIFT,LIFT))*.001)
    for n in SADDLE:
        o=bpy.context.scene.objects[n];o.matrix_world=m@o.matrix_world
    bpy.context.view_layer.update()

def mmb(o,i,fn):return 1.e3*fn((o.matrix_world@v.co)[i] for v in o.data.vertices)

def key_range(o):
    ang=[]
    for v in o.data.vertices:
        p=(o.matrix_world@v.co)*1000.-Vector(HEAD_P)
        side=p.y/AZ-p.z*SLOPE/AZ
        ang.append(math.degrees(math.atan2(p.x,side)))
    return min(ang),max(ang)

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"Expected {EXPECTED} parts, got {len(obs)}")
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            broken=sum(not e.is_manifold for e in bm.edges)
            vol=bm.calc_volume(signed=True)
            if broken or not o.data.uv_layers or vol<=0 or any(f.calc_area()<1.e-14 for f in bm.faces):
                raise ValueError(f"{n}: open={broken} volume={vol}")
            rows.append((n,raw,broken,round(vol,11)))
        finally:bm.free()
    for n,cy in (("Front",FY),("Rear",RY)):
        o=obs[n+"_solid_foam_tyre"]
        close(ray(o,(0.,cy,-20.),(0,0,1)).z,0.,.10,"two aligned ground contacts")
        close(ray(o,(0.,cy,343.),(0,0,-1)).z,302.,.11,"equal nominal wheel diameters")
    tube=obs["Inclined_open_head_tube"]
    bore=ray(tube,(0.,hy(384.),384.),(1,0,0)).x
    close(bore,17.35,.15,"actual headtube bore")
    saddle=obs[SADDLE[-1]]
    top=mmb(saddle,2,max)
    if not 353.<top<358.5:raise ValueError("saddle top outside expected geometry")
    step=ray(obs["Low_curved_single_beam"],(0.,7.,235.),(0,0,-1)).z
    if not 198.0<step<205.0:raise ValueError("clear low step top out of envelope")
    saves={n:obs[n].matrix_world.copy() for n in FRONT_PARTS+SADDLE}
    l,r=[key_range(obs[n]) for n in STOPS]
    readings=[]
    try:
        for a in (-TURN,0.,TURN):
            for n in FRONT_PARTS:obs[n].matrix_world=saves[n]
            steer(a)
            q=key_range(obs[STOP]);readings.append([round(v,2) for v in q])
            if q[0]<l[1]-.30 or q[1]>r[0]+.30:raise ValueError(f"steering key leaves gap between stops: {a} {q}")
            if a and min(q[0]-l[1],r[0]-q[1])>1.4:raise ValueError("stop not aligned at nominal angle")
        lift()
        close(mmb(saddle,2,max)-top,LIFT,.12,"editable saddle height probe")
        clamp=obs[COLLAR];post=obs[SADDLE[0]]
        ov=min(mmb(clamp,2,max),mmb(post,2,max))-max(mmb(clamp,2,min),mmb(post,2,min))
        if ov<19.0:raise ValueError("seatpost no longer inside clamp after lift")
    finally:
        for n,m in saves.items():obs[n].matrix_world=m
        bpy.context.view_layer.update()
    lo=[min(mmb(o,i,min) for o in obs.values()) for i in range(3)]
    hi=[max(mmb(o,i,max) for o in obs.values()) for i in range(3)]
    return {"format":label,"passed":True,"parts":rows,"independent_parts":len(obs),"bounds_mm":[lo,hi],
            "wheelbase_mm":RY-FY,"wheel_diameter_mm":2.*R,"step_over_mm":round(step,3),
            "steering_key_sweep_degrees":readings,"saddle_raise_mm":LIFT,"scope":"Geometric only"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));k,m=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or m!=b"JSON":raise ValueError("GLB header")
            q=json.loads(f.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("materials",[]))!=9:
            raise ValueError("expected independent meshes and nine PBR materials")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("UV unavailable")
        d["glb_pbr_materials"]=len(q["materials"])
    print("H015 QA "+json.dumps(d),flush=True)

def render(a):
    p=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if p.exists():raise FileExistsError(p)
    load(a);sc=bpy.context.scene
    if a.view=="steering":steer(TURN)
    if a.view=="detail":lift()
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        pref=bpy.context.preferences.addons["cycles"].preferences
        pref.compute_device_type="OPTIX";pref.refresh_devices()
        if not any(d.type=="OPTIX" for d in pref.devices):raise RuntimeError("OptiX unavailable")
        for d in pref.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.73);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.exposure=-.21
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.000045))
    m,_=mat("Photo only • mushroom gray terrazzo",.80,(.305,.278,.243))
    bpy.context.object.data.materials.append(m)
    # Only in wide photographs: an understated studio wheel cradle, not bundled.
    if a.view in ("hero","profile"):
        helper=collection("Photo only • tail wheel floor cradle",sc.collection)
        rock,_=mat("Photo only • muted kilned gray support",.77,(.263,.242,.217))
        coat_rect(helper,"Photo floor cradle",-33.,33.,286,351.,0.,5.5,rock,r=4.5,ed=.71)
        for x in (-26.,26.):
            coat_rect(helper,"Photo opposing low tyre guide",x-5.5,x+5.5,290.,347.,3.,19.,rock,r=4.2,ed=.70)
    sc.world=bpy.data.worlds.new("Photo only • soft daylight");sc.world.use_nodes=True
    b=sc.world.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.473,.501,.550,1.)
    b.inputs["Strength"].default_value=.44
    for pos,power,sz,col in (((-1.39,-1.56,1.67),310.,1.51,(1.,.945,.868)),
                              ((1.3,.94,1.66),292.,1.46,(1.,.971,.912)),
                              ((1.03,-1.30,.75),140.,1.20,(.907,.947,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(0.,.01,.239))
    if a.view=="hero":pos,focus,scale=(1.42,-1.01,.92),(0,0,.269),1.13
    elif a.view=="profile":pos,focus,scale=(-1.81,.29,.66),(0,0,.258),1.109
    elif a.view=="steering":pos,focus,scale=(.795,-.741,.654),(0,-.244,.390),.437
    else:pos,focus,scale=(.753,.597,.645),(0,.156,.32),.455
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.001;aim(cam,focus)
    sc.render.filepath=str(p);bpy.ops.render.render(write_still=True)

FRONT_PARTS=(
             "L_curved_fork_blade","L_front_dropout_insert","R_curved_fork_blade",
             "R_front_dropout_insert","Front_solid_foam_tyre","Front_rolled_rim",
             "Front_alternating_wire_16","Front_barrel_hub","Front_thru_axle",
             "Front_L_spoke_flange","Front_L_stepped_bearing_cap","Front_R_spoke_flange",
             "Front_R_stepped_bearing_cap","Front_L_axle_end","Front_L_spacer",
             "Front_R_axle_end","Front_R_spacer","Fork_crown_transition",
             "Moving_lower_key_carrier","Fork_moving_stop_key","Rotating_bore_steerer",
             "Steerer_taper_pad","Oversize_riser_column","Head_riser_top_button",
             "Shallow_swept_bar","L_coiled_small_hand_grip","L_soft_handle_endplug",
             "R_coiled_small_hand_grip","R_soft_handle_endplug","Bar_center_tactile_bumper",
)
EXPECTED=67

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
