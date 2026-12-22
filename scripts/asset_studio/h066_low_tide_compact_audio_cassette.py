"""H066 • Low Tide original visual compact audio cassette.
Functional references, not trademark, audio or magnetic data:
https://www.nationalaudiocompany.com/cassette-manufacturing/
https://www.canada.ca/en/conservation-institute/services/conservation-preservation-publications/technical-bulletins/digitization-audio-tapes.html
Two freely shaped hubs carry a continuous 3.81 mm visual tape ribbon. Actual
head cavity, roller guides and sprung felt pad; fictionally lettered two sides.
"""
import argparse,json,math,re,struct,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,mat,solid
from h002_boot_jack import blank,close,flat,rounded
from h003_mailbox import coat_rect
from h004_house_number import circle,annulus
from h038_loam_room_thermostat import skin

ID="H066"
REFS=("https://www.nationalaudiocompany.com/cassette-manufacturing/",
      "https://www.canada.ca/en/conservation-institute/services/conservation-preservation-publications/technical-bulletins/digitization-audio-tapes.html")
RA=16.13;RB=12.66;RG=3.14
REELS=((-21.75,4.92,RA,"L"),(21.75,4.92,RB,"R"))
GUIDEX=38.87;GUIDEY=-21.83
TZ=6.03;TW=3.81;TT=.049
EXPECTED=39
STRIP="One_continuous_tape_ribbon_with_real_guided_route"
UPPER="Upper_translucent_shell_with_real_two_reel_apertures"
LOWER="Lower_translucent_shell_with_real_two_reel_apertures"
NOSE="Three_true_open_head_and_pinch_regions_at_tape_edge"
LABEL_A="A_normal_reading_original_label_geometry"
LABEL_B="B_normal_reading_original_label_geometry"
FONT={
"A":"01110/10001/10001/11111/10001/10001/10001","B":"11110/10001/10001/11110/10001/10001/11110",
"D":"11110/10001/10001/10001/10001/10001/11110","E":"11111/10000/10000/11110/10000/10000/11111",
"I":"11111/00100/00100/00100/00100/00100/11111","L":"10000/10000/10000/10000/10000/10000/11111",
"O":"01110/10001/10001/10001/10001/10001/01110","T":"11111/00100/00100/00100/00100/00100/00100",
"W":"10001/10001/10001/10101/10101/10101/01010"," ":"00000/00000/00000/00000/00000/00000/00000"}

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","side_b","path","front","opened","hubs"),default="hero")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("revision rNN/rNNN, size 320–3000, samples 4–256")
    r=a.project_root.resolve(strict=True)
    if not (r/"DOT_TASK.md").is_file() or not (r/"assets").is_dir():raise ValueError("actual project checkout required")
    a.asset=r/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=r/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        raise ValueError("keep asset in local Studio")
    return a



def xz(x,z,d):return x,d,z
def bf(x,y,z):return x,-y,z

def geom(c,n,v,f,uv,m,frame=None):
    return solid(n,v if frame is None else [frame(*p) for p in v],f,uv,m,c,(0.,0.))

def rr(c,n,x,y,w,h,r,a,b,m,frame=None):
    return geom(c,n,*blank(rounded(x-w,x+w,y-h,y+h,r),flat(a),flat(b)),m,frame)

def cap(c,n,x,y,a,b,ra,ri,m,frame=None):
    q=annulus(x,y,ra,ri,a,b,n=88) if ri>0. else blank(circle(x,y,ra,88),flat(a),flat(b))
    return geom(c,n,*q,m,frame)

def profiles(c,n,rows,xy,m,teeth=None,loop=False,seg=96):
    if teeth is None:teeth={}
    v=[];f=[];u=[]
    for j,(r,z) in enumerate(rows):
        for i in range(seg):
            t=i*math.tau/seg;k=r+teeth.get(j,0.)*(.58+.42*math.cos(6.*t+.33))
            v.append((xy[0]+k*math.cos(t),xy[1]+k*math.sin(t),z))
    for j in range(len(rows) if loop else len(rows)-1):
        a=j*seg;b=(j+1)%len(rows)*seg
        for i in range(seg):
            q=(i+1)%seg
            f.append((a+i,a+q,b+q,b+i));u.append(((i/seg,j/len(rows)),((i+1)/seg,j/len(rows)),
                  ((i+1)/seg,(j+1)/len(rows)),(i/seg,(j+1)/len(rows))))
    k=len(f)
    if not loop:
        for q in (tuple(range(seg-1,-1,-1)),tuple(range((len(rows)-1)*seg,len(rows)*seg))):
            f.append(q);u.append([(.5+(v[i][0]-xy[0])/100.,.5+(v[i][1]-xy[1])/100.) for i in q])
    o=geom(c,n,v,f,u,m)
    for p in o.data.polygons:p.use_smooth=p.index<k
    return o

def coords(word,u,v,d):
    for i,ch in enumerate(word):
        for j,row in enumerate(FONT[ch].split("/")):
            for k,s in enumerate(row):
                yield u+(6*i+k)*d,v-j*d,s=="1"

def specs(n):return (("LOW TIDE",-20.4,24.64,.57),(n,24.26,24.77,.87))

def print_word(c,n,items,z0,z1,m,fn=None):
    v=[];f=[];uv=[]
    for word,x,y,d in items:
        for u,w,b in coords(word,x,y,d):
            if not b:continue
            h=.41*d;poly=((u-h,w-h),(u+h,w-h),(u+h,w+h),(u-h,w+h))
            q,ff,p=blank(poly,flat(z0),flat(z1));k=len(v)
            v.extend(q);f.extend(tuple(k+j for j in face) for face in ff);uv.extend(p)
    return geom(c,n,v,f,uv,m,fn)

def labels(c,m):
    shell,trim,hub,tape,steel,glass,coral,oat,pad=m
    for s,n,fn,base,col in ((1.,"A",None,10.99,coral),(-1.,"B",bf,.644,trim)):
        a,b=sorted((base,base+s*.115));y=21.51*s
        rr(c,n+"_own_original_printed_cassette_title_card",0.,y,40.81,6.88,4.7,a,b,col)
        a,b=sorted((base+s*.101,base+s*.228))
        print_word(c,LABEL_A if s>0. else LABEL_B,specs(n),a,b,oat,fn)
        rr(c,n+"_independent_original_small_warm_masking_band",0.,y-3.69*s,20.91,.25,.16,a,b,steel)

def hull(c,m):
    shell,trim,hub,tape,steel,glass,coral,oat,pad=m
    h=((-21.75,4.92,6.39,6.39,6.39),(0.,5.051,11.61,6.48,3.22),(21.75,4.92,6.39,6.39,6.39))
    for n,lo,hi in ((LOWER,.64,1.15),(UPPER,10.43,11.04)):
        geom(c,n,*skin((-49.8,-13.5,13.5,49.8),h,lo,hi,(-23.41,31.51),steps=22),shell)
    rr(c,"A_narrow_independent_clear_window_between_the_two_reels",0.,5.05,12.13,7.08,3.29,10.46,11.19,glass)
    rr(c,"B_narrow_independent_clear_window_between_the_two_reels",0.,5.05,12.13,7.08,3.29,.57,1.20,glass)
    rr(c,"Fixed_burnished_back_spine_between_molded_halves",0.,30.01,48.63,1.8,1.42,1.03,10.61,trim)
    for s,n in ((-1.,"L"),(1.,"R")):
        rr(c,n+"_real_cassette_lateral_shell_seam",s*48.21,3.54,1.81,27.39,1.15,1.03,10.57,shell)
    bh=((-29.7,-27.43,1.82,1.95,1.5),(29.7,-27.43,1.82,1.95,1.5))
    for n,lo,hi in (("A",9.88,11.4),("B",.29,1.77)):
        geom(c,n+"_beveled_front_nose_plate_real_drive_guide_holes",
             *skin((-46.6,0.,46.6),bh,lo,hi,(-31.55,-23.18),steps=18),trim)
    hd=((-22.7,6.,6.52,2.64,1.11),(0.,6.,10.45,2.72,1.41),(22.7,6.,6.52,2.64,1.11))
    geom(c,NOSE,*skin((-46.2,-12.9,12.9,46.2),hd,-31.55,-29.24,(1.72,10.05),steps=20),trim,xz)
    for x,y,n in ((-43.8,25.2,"LU"),(43.8,25.2,"RU"),(-43.3,-19.1,"LD"),(43.3,-19.1,"RD")):
        cap(c,n+"_small_real_shell_screw_post",x,y,1.13,10.79,1.85,0.,hub)
        cap(c,n+"_separate_upper_shell_retaining_top_head",x,y,10.96,11.52,1.92,0.,steel)

def tangent(side):
    x,y,r,n=REELS[0] if side<0 else REELS[1]
    gx=side*GUIDEX;gy=GUIDEY
    dx=gx-x;dy=gy-y;d=math.hypot(dx,dy);dx/=d;dy/=d
    k=(r-RG)/d;j=math.sqrt(1.-k*k)
    n0=k*dx-j*dy,k*dy+j*dx;n1=k*dx+j*dy,k*dy-j*dx
    a,b=max((n0,n1),key=lambda v:side*v[0])
    return (x+(r+TT*.5)*a,y+(r+TT*.5)*b),(gx+(RG+TT*.5)*a,gy+(RG+TT*.5)*b),math.atan2(b,a)

def path():
    a,b,theta=tangent(-1)
    qo,qe,phi=tangent(1)
    lo=theta%math.tau;hi=phi%math.tau
    if hi<1.5*math.pi:hi+=math.tau
    r=RG+TT*.5;v=[a,b]
    for i in range(1,27):
        t=lo+(math.pi*1.5-lo)*i/26.
        v.append((-GUIDEX+r*math.cos(t),GUIDEY+r*math.sin(t)))
    v.append((GUIDEX,GUIDEY-r))
    for i in range(1,27):
        t=1.5*math.pi+(hi-1.5*math.pi)*i/26.
        v.append((GUIDEX+r*math.cos(t),GUIDEY+r*math.sin(t)))
    v.append(qo)
    return v

def ribbon(c,m):
    p=path();v=[];f=[];uv=[]
    for j,(x,y) in enumerate(p):
        a=p[max(0,j-1)];b=p[min(j+1,len(p)-1)]
        dx=b[0]-a[0];dy=b[1]-a[1];l=math.hypot(dx,dy);ny=dx/l;nx=-dy/l
        for w,z in ((-TT*.5,TZ-TW*.5),(TT*.5,TZ-TW*.5),(TT*.5,TZ+TW*.5),(-TT*.5,TZ+TW*.5)):
            v.append((x+w*nx,y+w*ny,z))
    for j in range(len(p)-1):
        a=j*4;b=a+4
        for i in range(4):
            q=(i+1)%4;f.append((a+i,a+q,b+q,b+i))
            uv.append(((j/11.,i/4),(j/11.,(i+1)/4),((j+1)/11.,(i+1)/4),((j+1)/11.,i/4)))
    for q in ((3,2,1,0),tuple(range(len(v)-4,len(v)))):
        f.append(q);uv.append(((0.,0.),(0.,1.),(1.,1.),(1.,0.)))
    o=geom(c,STRIP,v,f,uv,m)
    for a in o.data.polygons:a.use_smooth=a.index<len(f)-2
    return o

def inside(c,m):
    shell,trim,hub,tape,steel,glass,coral,oat,pad=m
    for x,y,r,n in REELS:
        xy=(x,y)
        profiles(c,n+"_open_scalloped_drive_hub_and_flange",((4.81,1.51),(6.21,1.51),(8.72,2.03),
         (9.81,2.61),(9.81,3.13),(7.99,3.24),(7.98,8.73),(9.86,8.84),(9.87,9.53),
         (8.65,10.09),(6.37,10.23),(4.81,10.23),(4.43,9.8),(4.36,2.08)),
         xy,hub,teeth={0:-.39,11:-.39,12:-.54,13:-.52},loop=True,seg=108)
        profiles(c,n+"_physically_independent_wound_tape_pack",((7.99,4.16),(r-.20,4.20),(r,4.32),
            (r,7.73),(r-.22,7.86),(7.99,7.87)),xy,tape,loop=True,seg=120)
        cap(c,n+"_thin_separate_lower_reel_retaining_slip_ring",x,y,2.77,3.26,11.06,8.15,glass)
        cap(c,n+"_thin_separate_upper_reel_retaining_slip_ring",x,y,8.73,9.16,11.06,8.15,glass)
    for s,n in ((-1.,"L"),(1.,"R")):
        x=s*GUIDEX
        cap(c,n+"_independent_axle_for_tape_guide",x,GUIDEY,2.07,9.79,1.18,0.,steel)
        profiles(c,n+"_actual_annular_tape_guide_roller",((1.27,3.6),(2.89,3.6),
            (3.14,3.94),(3.14,8.16),(2.88,8.41),(1.26,8.41)),(x,GUIDEY),hub,loop=True,seg=88)
    rr(c,"Spring_lid_and_actual_felt_pressure_pad_abutment",0.,-23.91,12.29,.6,.44,4.2,7.6,steel)
    rr(c,"Separate_felt_tape_pressure_pad",0.,-24.46,3.82,.439,.39,4.48,7.53,pad)
    ribbon(c,tape)

def materials():
    shell,b=mat("H066 gentle smoked amber transparent shell halves",.162,(.735,.596,.415))
    b.inputs["Transmission Weight"].default_value=.53;b.inputs["IOR"].default_value=1.472
    trim=mat("H066 subtle amber charcoal opaque lower bridges",.517,(.177,.134,.085),.18)[0]
    hub=mat("H066 matte lighter golden nylon spool and rollers",.588,(.426,.332,.189),.075)[0]
    tape=mat("H066 continuous oxide-brown satin magnetic-looking tape",.411,(.127,.088,.052),.17)[0]
    steel=mat("H066 muted nickel spring and tiny screws",.421,(.386,.375,.32),.71)[0]
    glass,b=mat("H066 low-tint clear reel-view inserts",.119,(.954,.905,.813))
    b.inputs["Transmission Weight"].default_value=.93;b.inputs["IOR"].default_value=1.47
    coral=mat("H066 original clay-rose paper label",.705,(.439,.195,.129))[0]
    oat=mat("H066 the warm parchment-facing ink",.764,(.698,.593,.421))[0]
    pad=mat("H066 warm dull brown small pressure felt",.873,(.277,.185,.102))[0]
    return shell,trim,hub,tape,steel,glass,coral,oat,pad

def product(c,m):
    hull(collection("01 • Independent molded shells and front tape-head passage",c),m)
    inside(collection("02 • Actual film, opposing reel packs, guide rollers and pad",c),m)
    labels(collection("03 • Two fictional normal-reading cassette cards",c),m)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H066 Low Tide • standalone visual compact audio cassette",sc.collection)
    c["references"]=list(REFS);c["scope"]="An original compact cassette appearance model. Representative transport geometry with no sound or magnetic information."
    product(c,materials());bpy.context.view_layer.update();verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,export_materials="EXPORT")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def cast(o,p,d,lim=65.):
    inv=o.matrix_world.inverted()
    ok,q,*_=o.ray_cast(inv@Vector(tuple(x/1000. for x in p)),inv.to_3x3()@Vector(d),distance=lim/1000.)
    return tuple(1000.*x for x in o.matrix_world@q) if ok else None



def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} vs {EXPECTED} asset parts")
    req={UPPER:-4,LOWER:-4,NOSE:-4,STRIP:2,
         "A_beveled_front_nose_plate_real_drive_guide_holes":-2,"B_beveled_front_nose_plate_real_drive_guide_holes":-2}
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);vol=bm.calc_volume(signed=True)
            pmin=min((p.calc_area() for p in bm.faces),default=0.)
            if bad or vol<=0. or not o.data.uv_layers or pmin<1.e-14:
                raise ValueError(f"{n}: open={bad}, volume={vol}, min_face={pmin}, UV={len(o.data.uv_layers)}")
            e=len(bm.verts)-len(bm.edges)+len(bm.faces)
            if n in req and e!=req[n]:raise ValueError(n+" actual opening count")
            if n.endswith(("drive_hub_and_flange","tape_guide_roller")) and e!=0:raise ValueError(n+" true axial access")
            rows.append((n,raw,bad,round(vol,14)))
        finally:bm.free()
    p=obs[STRIP];zz=[1000.*(p.matrix_world@v.co).z for v in p.data.vertices]
    close(max(zz)-min(zz),TW,.018,"actual visual tape strip width")
    for x0 in (-24.31,0.,24.11):
        q=cast(p,(x0,-33.63,TZ+.13),(0.,1.,0.),11.)
        if q is None:raise ValueError("tape not actually presented along head opening")
        close(q[1],GUIDEY-RG-TT,.09,"actual tape contact plane")
    for x in (-22.7,.12,22.7):
        if cast(obs[NOSE],(x,-36.1,6.15),(0.,1.,0.),11.) is not None:raise ValueError("masked head access")
    for x,y,r,n in REELS:
        for k in (UPPER,LOWER,n+"_open_scalloped_drive_hub_and_flange"):
            if cast(obs[k],(x+.35,y+.18,14.63),(0.,0.,-1.),17.) is not None:
                raise ValueError("a physical spindle opening is blocked")
        q=cast(obs[n+"_open_scalloped_drive_hub_and_flange"],(x,y+.07,6.1),(1.,0.,0.),10.)
        if q is None or not 3.7<q[0]-x<5.:raise ValueError("actual drive spline absent")
    for s,n,k in ((1.,"A",LABEL_A),(-1.,"B",LABEL_B)):
        for word,x,y,d in specs(n):
            for u,w,b in coords(word,x,y,d):
                if (cast(obs[k],(u,s*w,14.1 if s>0. else -2.1),(0.,0.,-s),6.2) is not None)!=b:
                    raise ValueError(n+" original title or side marking not right-reading")
    return {"format":label,"passed":True,"parts":rows,"actual_continuous_tape_mm":TW,"reel_count":2,
            "true_head_access_regions":3,"right_reading_sides":["A","B"],"no_encoded_tape_data":True}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB")
            q=json.loads(p.read(k))
        trs=[m.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0.) for m in q.get("materials",[])]
        if len(q.get("meshes",[]))!=EXPECTED or sum(x>.5 for x in trs)!=2:raise ValueError("GLB components and two optical materials")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):raise ValueError("GLB UV required")
        d["glb_translucent_shell_distinct_from_insert"]=True
    print("H066 QA "+json.dumps(d),flush=True)

def stage(sc):
    c=collection("Photo only • quiet analog listening table",sc.collection)
    wall,_=mat("Photo only matte desaturated mineral slate wall",.842,(.107,.144,.151))
    floor,_=mat("Photo only subdued warm gray olive desktop",.823,(.164,.157,.129))
    coat_rect(c,"Photo only matte tabletop catching shell shadow",-353.,353.,-341.,331.,-23.,-.16,floor,r=7.6,ed=0.)
    coat_rect(c,"Photo only soft background gradient wall",-407.,407.,-228.,-213.,-25.,293.,wall,r=6.5,ed=0.)

def flip_or_lift(sc,view):
    if view=="side_b":
        q=[o for o in sc.objects if o.type=="MESH"]
        r=Matrix.Rotation(math.pi,4,"X")
        low=min((r@o.matrix_world@v.co).z for o in q for v in o.data.vertices)
        r=Matrix.Translation(Vector((0.,0.,.00026-low)))@r
        for o in q:o.matrix_world=r@o.matrix_world
    if view in ("path","opened"):
        d=.026 if view=="opened" else .044
        mx=Matrix.Translation(Vector((0.,.0036,d)))
        k={UPPER,LABEL_A,"A_own_original_printed_cassette_title_card","A_independent_original_small_warm_masking_band",
           "A_narrow_independent_clear_window_between_the_two_reels","A_beveled_front_nose_plate_real_drive_guide_holes"}
        for o in sc.objects:
            if o.name in k or o.name.endswith("upper_shell_retaining_top_head"):o.matrix_world=mx@o.matrix_world

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;flip_or_lift(sc,a.view);stage(sc)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=13;sc.cycles.transmission_bounces=10
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(.99 if a.view in ("opened","path") else .83))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.15
    sc.world=bpy.data.worlds.new("Photo only • cool quiet cassette-room bounce");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.438,.53,.586,1.)
    bg.inputs["Strength"].default_value=.36
    for label,p,w,ws,hs,col,look in (
        ("Soft warm shoulder key",(-.093,-.149,.126),4.38,.072,.122,(1.,.863,.726),(0.,.004,.013)),
        ("Cool low angled reel-fill",(.118,-.092,.086),2.25,.057,.093,(.823,.927,1.),(.023,.01,.013)),
        ("Slender backlit smoked amber edge",(-.081,.102,.132),4.19,.048,.108,(1.,.924,.812),(.0,.014,.01)),
        ("Quiet upper paper bounce",(.071,.04,.186),2.09,.098,.094,(.943,.947,.884),(0.,.012,.017))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+label
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    if a.view=="front":pos,look,zoom=(.033,-.141,.044),(0.,-.024,.007),.118
    elif a.view=="path":pos,look,zoom=(.027,-.127,.195),(.002,-.018,.017),.125
    elif a.view=="opened":pos,look,zoom=(.066,-.154,.156),(.0,.003,.019),.152
    elif a.view=="hubs":pos,look,zoom=(.025,-.035,.147),(.0,.005,.008),.101
    elif a.view=="side_b":pos,look,zoom=(.029,-.054,.213),(.0,.001,.009),.129
    else:pos,look,zoom=(.055,-.101,.167),(0.,.001,.008),.139
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
