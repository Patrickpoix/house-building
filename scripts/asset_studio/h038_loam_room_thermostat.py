"""H038 • Loam, original wall room-heat setpoint controller.
Function references: Google Nest ring adjustment and Danfoss Icon room controls,
not a replica of either. Screen is a static UI example; no control electronics,
wiring specification or installation instructions.
https://support.google.com/googlehome/answer/9248184?hl=en
https://www.danfoss.com/en/products/dhs/smart-heating/solutions/danfoss-icon2/danfoss-icon-support/
"""
import argparse,json,math,re,struct,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,mat,solid
from h002_boot_jack import blank,close,flat,rounded
from h003_mailbox import coat_rect
from h004_house_number import annulus,circle

ID="H038"
REFS=("https://support.google.com/googlehome/answer/9248184?hl=en",
      "https://www.danfoss.com/en/products/dhs/smart-heating/solutions/danfoss-icon2/danfoss-icon-support/")
SCREEN=(-17.38,5.68)
DIAL=(22.91,-1.7)
FACE="Perforated_glazed_clay_face_skin"
MOUNT="Backplate_with_two_mount_slots_and_interconnect_window"
VENT="Inset_bottom_sensor_vent_with_ten_open_cells"
OLED="Black_antiglare_OLED_active_face"
NUM="Setpoint_ones_1"
MATS=("H038 dried clay • body","H038 sienna ceramic • face","H038 burnt umber • backplate",
      "H038 champagne smoke • dial alloy","H038 graphite rubber • captive edge",
      "H038 soft aubergine black • antiglare glass","H038 warm oat • setpoint UI",
      "H038 honey • heating state","H038 glazed olive • inner carrier","H038 bronze • contact","H038 smoked cream • dial tick")
EXPECTED=40
PIX={
"S":["11111","10000","10000","11111","00001","00001","11111"],
"E":["11111","10000","10000","11110","10000","10000","11111"],
"T":["11111","00100","00100","00100","00100","00100","00100"],
"H":["10001","10001","10001","11111","10001","10001","10001"],
"A":["01110","10001","10001","11111","10001","10001","10001"],
"C":["01111","10000","10000","10000","10000","10000","01111"],
"o":["01110","01010","01110","00000","00000","00000","00000"],
}

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","detail","adjust","service","installed"),default="hero")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("revision rNN/rNNN, size 320–3000, samples 4–256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():raise ValueError("use the actual project checkout")
    a.asset=root/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        raise ValueError("local Studio path only")
    return a

def part(c,n,data,m,pose=lambda x,y,z:(x,y,z)):
    v,f,u=data
    return solid(n,[pose(*q) for q in v],f,u,m,c,(0.,0.))

def fplane(x,z,y):return (x,y,z)

def rect(c,n,x0,x1,z0,z1,r,lo,hi,m):
    return part(c,n,blank(rounded(x0,x1,z0,z1,r),flat(lo),flat(hi)),m,fplane)

def rsdf(x,z,w,h,r):
    u=abs(x)-(w-r);v=abs(z)-(h-r)
    return math.hypot(max(u,0.),max(v,0.))+min(max(u,v),0.)-r

def onhole(ax,az,hole):
    cx,cz,w,h,r=hole
    hi=math.hypot(w,h)*1.003;lo=0.
    for i in range(35):
        t=(lo+hi)/2.
        if rsdf(ax*t,az*t,w,h,r)>0.:hi=t
        else:lo=t
    return cx+ax*(lo+hi)*.5,cz+az*(lo+hi)*.5

def clip_corner(x,z,w,h,r):
    if r==0.:return x,z
    a,b=abs(x)-w+r,abs(z)-h+r
    if a>0. and b>0.:
        q=math.hypot(a,b)
        if q>r:
            return math.copysign(w-r+r*a/q,x),math.copysign(h-r+r*b/q,z)
    return x,z

def skin(bounds,holes,lo,hi,corner,steps=16):
    """Shared-edge plate with independent through windows, no cutter sliver faces."""
    assert len(bounds)==len(holes)+1
    vx=[];fc=[];mp={}
    def vertex(p,d):
        x,z=p;k=round(x,9),round(z,9),d
        if k not in mp:mp[k]=len(vx);vx.append((x,z,d))
        return mp[k]
    u0,u1=bounds[0],bounds[-1];b,t=corner
    for j,((x0,x1),hole) in enumerate(zip(zip(bounds,bounds[1:]),holes)):
        border=[];inter=[]
        for i in range(4*steps):
            d,s=divmod(i,steps);f=s/steps
            px,pz=((2*f-1.,-1.),(1.,2*f-1.),(1.-2*f,1.),(-1.,1.-2*f))[d]
            x=x0+(x1-x0)*(px+1.)*.5
            raw=(x,b+(t-b)*(pz+1.)*.5)
            if u0==-u1 and b==-t:raw=clip_corner(*raw,u1,t,min(9.4,(t-b)*.25))
            border.append(raw)
            a=math.atan2(pz,px)
            inter.append(onhole(math.cos(a),math.sin(a),hole))
        outer=[[vertex(q,y) for q in border] for y in (lo,hi)]
        inner=[[vertex(q,y) for q in inter] for y in (lo,hi)]
        for i in range(len(border)):
            k=(i+1)%len(border)
            for y in (0,1):fc.append((outer[y][i],outer[y][k],inner[y][k],inner[y][i]))
            fc.append((inner[0][i],inner[0][k],inner[1][k],inner[1][i]))
            e=i//steps
            if e in (0,2) or (e==3 and j==0) or (e==1 and j==len(holes)-1):
                fc.append((outer[0][i],outer[0][k],outer[1][k],outer[1][i]))
    uv=[[(.5+vx[i][0]/98.,.5+vx[i][1]/87.) for i in p] for p in fc]
    return vx,fc,uv

def rim(c,n,rows,m):
    # Every station is a continuous closed rectangular ring; the path wraps in depth.
    v=[(x,z,y) for w,h,r,y in rows for x,z in rounded(-w,w,-h,h,r)]
    f=[];k=len(v)//len(rows)
    for tier in range(len(rows)):
        a=tier*k;b=((tier+1)%len(rows))*k
        for i in range(k):
            j=(i+1)%k;f.append((a+i,a+j,b+j,b+i))
    u=[[(.5+v[i][0]/98.,.5+v[i][1]/87.) for i in p] for p in f]
    return part(c,n,(v,f,u),m,fplane)

def circlepart(c,n,x,z,lo,hi,outer,m,inner=0.,sides=64):
    q=annulus(x,z,outer,inner,lo,hi,sides) if inner else blank(circle(x,z,outer,sides),flat(lo),flat(hi))
    return part(c,n,q,m,fplane)

def blockout(c,m):
    body,face,back,gold,seal,screen,text,heat,pcb,contact,tick=m
    rim(c,"Housing_soft_rectangular_deep_drawn_outer_flange",
        ((43.9,38.5,12.25,5.87),(45.13,39.6,12.92,6.17),(46.47,40.86,13.67,7.65),
         (46.47,40.86,13.67,17.63),(46.27,40.65,13.50,18.75),(44.79,39.2,12.57,19.75),
         (41.53,36.0,9.44,19.75),(41.4,35.88,9.33,18.65),(41.4,35.88,9.33,8.45),
         (41.73,36.16,9.55,6.36),(42.1,36.31,9.68,5.87)),body)
    part(c,FACE,skin((-41.65,7.72,41.65),((*SCREEN,20.14,24.88,6.12),(*DIAL,13.28,13.28,13.28)),
                     17.9,19.82,(-36.1,36.1)),face,fplane)
    backtrace=rounded(-33.6,32.7,-30.2,31.8,5.3)
    part(c,"Internal_service_board_outline",blank(backtrace,flat(9.8),flat(11.1)),pcb,fplane)
    for i,(x,z) in enumerate(((-35.,-24.1),(-35.,25.1),(34.2,-24.1),(34.2,25.1)),1):
        circlepart(c,f"Clip_indexed_service_standoff_{i}",x,z,7.15,12.1,2.25,body,1.0,40)
    circ=part(c,VENT,skin(tuple(-31.4+4.62*i for i in range(11)),
                  tuple((-31.4+4.62*(i+.5),5.6,1.45,.94,.66) for i in range(10)),
                  -37.97,-37.08,(3.6,7.54),steps=8),seal)
    return circ

def wall(c,m):
    body,face,back,gold,seal,screen,text,heat,pcb,contact,tick=m
    a=(-43.,-16.2,16.2,43.)
    q=((-28.45,2.,3.22,7.35,2.97),(0.,-2.2,9.6,12.1,3.45),(28.45,2.,3.22,7.35,2.97))
    part(c,MOUNT,skin(a,q,.59,4.72,(-35.28,35.28)),back,fplane)
    rim(c,"Snap_index_wall_mount_collar",
        ((40.7,33.6,9.1,4.12),(41.8,34.55,9.5,4.12),(42.9,35.4,10.1,4.91),
         (42.9,35.4,10.1,6.36),(42.37,34.84,9.65,7.39),(40.7,33.6,9.1,7.39)),back)
    for tag,x in (("L",-28.45),("R",28.45)):
        circlepart(c,tag+"_decorative_mount_screw_shoulder",x,2.,4.6,7.4,2.78,contact,0.,32)
        for k,(z,od) in enumerate(((25.3,2.3),(-24.9,2.6)),1):
            rect(c,tag+f"_positive_case_catch_{k}",x-od,x+od,z-2.9,z+2.9,1.0,5.15,8.83,seal)
    rect(c,"Interconnect_captured_terminal_block",-11.2,11.2,-19.2,-12.2,2.19,5.0,10.05,pcb)
    for i,x in enumerate((-6.39,0.,6.39),1):
        circlepart(c,f"Recessed_contact_surround_{i}",x,-15.5,9.84,10.9,1.99,seal,.96,40)
        circlepart(c,f"Protected_contact_face_{i}",x,-15.5,9.9,10.69,.88,contact,0.,40)

def display(c,m):
    body,face,back,gold,seal,screen,text,heat,pcb,contact,tick=m
    x,z=SCREEN
    rect(c,"Black_OLED_captive_cassette",x-19.87,x+19.87,z-24.40,z+24.40,5.8,14.15,19.23,seal)
    rect(c,OLED,x-19.81,x+19.81,z-24.36,z+24.36,5.75,19.0,20.21,screen)

def knob(c,m):
    body,face,back,gold,seal,screen,text,heat,pcb,contact,tick=m
    x,z=DIAL
    circlepart(c,"Fixed_rotary_dial_bezel",x,z,16.3,19.96,13.08,seal,10.41,96)
    circlepart(c,"Independent_dial_axle",x,z,12.5,23.85,3.47,contact,0.,64)
    circlepart(c,"Rotor_bush",x,z,18.95,22.68,10.03,body,3.55,96)
    # Fine scalloped side edge and separate gently stepped face.
    stations=((9.87,19.65,0.),(12.02,20.15,.20),(12.50,20.74,.27),(12.50,24.6,.27),
              (12.15,25.18,.16),(11.54,25.91,0.))
    n=192
    v=[]
    for r,y,pull in stations:
        for i in range(n):
            a=math.tau*i/n
            d=r-pull*(.5+.5*math.cos(a*48.))
            v.append((x+d*math.cos(a),z+d*math.sin(a),y))
    f=[tuple(range(n-1,-1,-1)),tuple(range((len(stations)-1)*n,len(stations)*n))]
    for k in range(len(stations)-1):
        for i in range(n):
            j=(i+1)%n;a=k*n
            f.append((a+i,a+j,a+j+n,a+i+n))
    uv=[[(.5+(v[i][0]-x)/26.,.5+(v[i][1]-z)/26.) for i in q] for q in f]
    o=part(c,"Turnable_scalloped_crown", (v,f,uv),gold,fplane)
    for p in o.data.polygons:p.use_smooth=(len(p.vertices)==4)
    circlepart(c,"Turnable_satin_cap",x,z,25.82,26.13,10.925,gold,0.,128)
    a=math.radians(117.)
    xx=x+8.46*math.cos(a);zz=z+8.46*math.sin(a)
    circlepart(c,"Turnable_ivory_index",xx,zz,26.125,26.245,.75,tick,0.,40)
    # Looking toward -Y with +Z upright, screen-right is world -X.
    rect(c,"Minus_control_mark",x+4.94,x+8.18,15.52,16.12,.24,19.78,19.946,tick)
    rect(c,"Plus_control_mark_h",x-8.18,x-4.94,15.52,16.12,.24,19.78,19.946,tick)
    rect(c,"Plus_control_mark_v",x-6.86,x-6.26,14.32,17.32,.24,19.81,19.972,tick)

def many(c,n,profs,lo,hi,m):
    v=[];f=[];u=[]
    for p in profs:
        vv,ff,uu=blank(p,flat(lo),flat(hi))
        k=len(v);v.extend(vv);f.extend(tuple(i+k for i in q) for q in ff);u.extend(uu)
    # Glyphs originate in natural reading coordinates. Front-world projection
    # reverses X, so countermap actual mesh positions about the display center.
    return part(c,n,(v,f,u),m,lambda x,z,y:(2.*SCREEN[0]-x,y,z))

def word(c,n,s,x,z,pitch,m):
    out=[]
    for k,ch in enumerate(s):
        for row,line in enumerate(PIX[ch]):
            for col,b in enumerate(line):
                if b!="1":continue
                a=x+(k*6+col)*pitch;d=z-row*pitch
                r=.425*pitch
                out.append([(a-r,d-r),(a+r,d-r),(a+r,d+r),(a-r,d+r)])
    return many(c,n,out,20.187,20.288,m)

def digit(c,n,d,x,top,m):
    chars={"1":"bc","2":"abged"}
    h=15.3;w=8.85;t=.92
    def hor(cx,z):
        a=3.4
        return [(cx-a,z),(cx-a+.47,z-t*.5),(cx+a-.47,z-t*.5),
                (cx+a,z),(cx+a-.47,z+t*.5),(cx-a+.47,z+t*.5)]
    def ver(x,top,bottom):
        return [(x,top),(x-t*.5,top-.45),(x-t*.5,bottom+.46),(x,bottom),
                (x+t*.5,bottom+.46),(x+t*.5,top-.45)]
    a=top;g=top-h*.5;b=top-h
    allseg={"a":hor(x,g+h*.5),"g":hor(x,g),"d":hor(x,b),
            "f":ver(x-w*.5+.51,a-.82,g+.86),"b":ver(x+w*.5-.51,a-.82,g+.86),
            "e":ver(x-w*.5+.51,g-.86,b+.82),"c":ver(x+w*.5-.51,g-.86,b+.82)}
    return many(c,n,[allseg[k] for k in chars[d]],20.194,20.313,m)

def ui(c,m):
    body,face,back,gold,seal,screen,text,heat,pcb,contact,tick=m
    word(c,"Setpoint_above_numeric_SET","SET",-33.,24.8,.76,text)
    digit(c,"Setpoint_tens_2","2",-28.0,15.6,text)
    digit(c,NUM,"1",-16.75,15.6,text)
    word(c,"Celsius_unit","oC",-8.55,13.84,.62,text)
    word(c,"Heating_call_HEAT","HEAT",-33.,-9.45,.59,heat)
    pp=[]
    for i,h in enumerate((1.8,2.65,3.52)):
        x=-15.8+i*1.3;z=-13.08
        pp.append(rounded(x-.34,x+.34,z,z+h,.25))
    many(c,"Small_heating_indicator",pp,20.191,20.292,heat)

def materials():
    vals=((.38,(.264,.131,.095),.18),(.455,(.349,.182,.125),.16),
          (.629,(.193,.093,.066),.08),(.387,(.367,.243,.143),.65),
          (.747,(.053,.043,.041),.03),(.276,(.036,.030,.037),.12),
          (.461,(.657,.594,.455),.03),(.471,(.804,.382,.153),.03),
          (.591,(.093,.121,.102),.14),(.417,(.395,.247,.134),.53),
          (.544,(.617,.523,.414),.12))
    ms=[]
    for i,(rough,rgb,metal) in enumerate(vals):
        m,b=mat(MATS[i],rough,rgb,metal)
        if i in (6,7):
            b.inputs["Emission Color"].default_value=(*rgb,1.)
            b.inputs["Emission Strength"].default_value=.71 if i==6 else .47
        ms.append(m)
    return ms

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True);ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H038 Loam • wall target-temperature thermostat",sc.collection)
    c["references"]=list(REFS);c["illustrative_interface"]="SET 21 C / HEAT, not ambient monitoring or real hardware."
    b=collection("01 • Wall mounting plate and protected contacts",c)
    dev=collection("02 • Detachable ceramic room controller",c)
    ms=materials()
    wall(b,ms)
    blockout(collection("02.1 • Ceramic body, case clips, sensor vent",dev),ms)
    display(collection("02.2 • Recessed UI optical stack",dev),ms)
    knob(collection("02.3 • Editable rotation subassembly",dev),ms)
    ui(collection("02.4 • Static UI solids",dev),ms)
    bpy.context.view_layer.update();verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(cfg.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(cfg.out/(ID+".glb")),export_format="GLB",export_extras=True,export_materials="EXPORT")

def load(a):
    f=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(f))
    bpy.context.view_layer.update()

def cast(o,p,d,limit=100.):
    inv=o.matrix_world.inverted()
    ok,q,*_=o.ray_cast(inv@Vector(tuple(x/1000. for x in p)),inv.to_3x3()@Vector(d),distance=limit/1000.)
    return tuple(1000.*v for v in o.matrix_world@q) if ok else None

def ui_hit(o,reader_x,z):
    # Independent right-vector basis for a front image: (-X) points right.
    p=(SCREEN[0]-(reader_x-SCREEN[0]),31.,z)
    return cast(o,p,(0,-1,0)) is not None

def read_word(o,s,x,z,step):
    for j,ch in enumerate(s):
        for i,row in enumerate(PIX[ch]):
            for col,value in enumerate(row):
                if ui_hit(o,x+(j*6+col)*step,z-i*step)!=(value=="1"):
                    raise ValueError(f"front glyph direction incorrect: {s}, {j}/{i}/{col}")

def read_digit(o,value,x):
    centers=(("a",x,15.6),("g",x,7.95),("d",x,.30),
             ("f",x-3.915,12.0),("b",x+3.915,12.0),
             ("e",x-3.915,4.0),("c",x+3.915,4.0))
    for seg,xx,z in centers:
        if ui_hit(o,xx,z)!=(seg in {"1":"bc","2":"abged"}[value]):
            raise ValueError(f"front setpoint {value}: incorrect segment {seg}")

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
            s=min((q.calc_area() for q in bm.faces),default=0.)
            if bad or not o.data.uv_layers or v<=0. or s<1.e-14:
                raise ValueError(f"{n}: open={bad}, v={v}, min_face={s}, UV={len(o.data.uv_layers)}")
            rows.append((n,raw,bad,round(v,14)))
        finally:bm.free()
    face=obs[FACE];mt=obs[MOUNT];vent=obs[VENT];sp=(0,-1,0)
    for x,z in (SCREEN,DIAL):
        if cast(face,(x,32.,z),sp) is not None:raise ValueError("nominal front aperture is closed")
    if cast(face,(6.82,32.,3.),sp) is None:raise ValueError("media divider missing")
    for x,z in ((-28.45,2.),(0.,-2.2),(28.45,2.)):
        if cast(mt,(x,24.,z),sp) is not None:raise ValueError("mount slot/interconnect path blocked")
    for i in range(10):
        x=-31.4+4.62*(i+.5)
        if cast(vent,(x,5.6,-26.),(0,0,-1)) is not None or cast(vent,(x+1.89,5.6,-26.),(0,0,-1)) is None:
            raise ValueError(f"sensor intake {i} missing geometry")
    p=cast(obs[OLED],(SCREEN[0],29.,SCREEN[1]),sp)
    if p is None:raise ValueError("recessed independent active surface missing")
    close(p[1],20.21,.03,"correct screen depth")
    px,pz=DIAL
    p=cast(obs["Turnable_satin_cap"],(px,31.,pz),sp)
    if p is None:raise ValueError("missing independent dial cap")
    close(p[1],26.13,.035,"tactile cap stands proud")
    read_word(obs["Setpoint_above_numeric_SET"],"SET",-33.,24.8,.76)
    read_word(obs["Celsius_unit"],"oC",-8.55,13.84,.62)
    read_word(obs["Heating_call_HEAT"],"HEAT",-33.,-9.45,.59)
    read_digit(obs["Setpoint_tens_2"],"2",-28.)
    read_digit(obs[NUM],"1",-16.75)
    return {"format":label,"passed":True,"parts":rows,"front_true_holes":2,"rear_true_holes":3,
            "bottom_sensor_intakes":10,"dial_above_glass_mm":5.92,"ui_demo":"SET 21 C / HEAT",
            "front_projection":"Latin glyph and seven-segment ray checks passed"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("GLB header")
            q=json.loads(p.read(k))
        if len(q.get("materials",[]))!=len(MATS) or len(q.get("meshes",[]))!=EXPECTED:
            raise ValueError("separate material or part count failure")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("exported mesh UVs not present")
        d["glb_materials"]=len(q["materials"])
    print("H038 QA "+json.dumps(d),flush=True)

def photo_stage(sc,installed,service):
    c=collection("Photo only • slate blue-gray limewash",sc.collection)
    blue,_=mat("Photo only • blue-gray low sheen",.852,(.088,.117,.132))
    timber,_=mat("Photo only • warm dark wood",.772,(.154,.104,.071))
    coat_rect(c,"Photo dark mineral wall",-340.,340.,-34.,-.47,-326.,392.,blue,r=4.3,ed=0.)
    if installed:
        coat_rect(c,"Photo flanking door architrave",91.2,126.5,-1.,11.2,-300.,350.,timber,r=2.7,ed=.44)
        coat_rect(c,"Photo cropped jamb reveal",126.1,249.4,-1.,5.9,-298.,349.,timber,r=2.1,ed=0.)
    elif service:
        base,_=mat("Photo only • inspection bottom field",.839,(.102,.102,.111))
        coat_rect(c,"Photo service horizon",-320.,320.,-40.,300.,-91.,-49.,base,r=4.3,ed=0.)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    if a.view in ("adjust","service") and a.format!="blend":raise ValueError("alternate assembly photos require native collections")
    load(a);sc=bpy.context.scene
    if a.view=="adjust":
        n=sc.objects[NUM];c=n.users_collection[0]
        bpy.data.objects.remove(n,do_unlink=True)
        adjusted=digit(c,"Photo_only_setpoint_ones_2","2",-16.75,15.6,bpy.data.materials[MATS[6]])
        bpy.context.view_layer.update()
        read_digit(sc.objects["Setpoint_tens_2"],"2",-28.)
        read_digit(adjusted,"2",-16.75)
        pivot=Vector((DIAL[0]/1000.,0.,DIAL[1]/1000.))
        mx=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(32.),4,"Y")@Matrix.Translation(-pivot)
        for o in sc.objects:
            if o.name.startswith("Turnable_"):o.matrix_world=mx@o.matrix_world
    elif a.view=="service":
        for o in bpy.data.collections["02 • Detachable ceramic room controller"].all_objects:
            o.location.x+=.103;o.location.y+=.013
    photo_stage(sc,a.view=="installed",a.view=="service")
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
    sc.view_settings.exposure=-1.22
    sc.world=bpy.data.worlds.new("Photo only • low brightness warm interior")
    sc.world.use_nodes=True;k=sc.world.node_tree.nodes["Background"]
    k.inputs["Color"].default_value=(.517,.532,.568,1.);k.inputs["Strength"].default_value=.33
    for p,w,r,col,look in (
        ((-.098,.127,.131),1.63,.087,(1.,.859,.731),(-.003,.015,.005)),
        ((.107,.071,.057),.76,.082,(.883,.943,1.),(.027,.015,-.008)),
        ((-.063,.057,-.061),.38,.073,(1.,.951,.877),(-.018,.012,0.)),
        ((.143,.103,.117),1.28,.077,(1.,.873,.727),(.106,.020,.001))):
        bpy.ops.object.light_add(type="AREA",location=p);l=bpy.context.object
        l.data.energy=w if a.view=="service" or p[0]<.13 else w*.2
        l.data.shape="DISK";l.data.size=r;l.data.color=col;aim(l,look)
    if a.view=="hero":pos,focus,zoom=(.039,.152,.043),(0.,.012,.001),.119
    elif a.view=="detail":pos,focus,zoom=(.059,.082,.029),(.001,.019,.002),.079
    elif a.view=="adjust":pos,focus,zoom=(.019,.115,.022),(0.,.017,.003),.109
    elif a.view=="installed":pos,focus,zoom=(.072,.307,.084),(.026,.012,.005),.235
    else:pos,focus,zoom=(.108,.267,.072),(.052,.012,.001),.218
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    aim(cam,focus);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
