"""H051 • Root Note, original portable single-probe digital soil-moisture meter.
Functional references, not matching product or circuitry:
https://drmeter.com/products/s10-soil-moisture-meter
https://www.blumat.com/en/product/blumat-digital
The on-screen 6/10 and 2/10 are illustrative relative readings, not measurements,
water advice, calibrated values or electrical specifications.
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
from h009_city_stroller import pipe
from h038_loam_room_thermostat import skin
from h048_root_ledger_wall_propagation_rack import leaf

ID="H051"
REFS=("https://drmeter.com/products/s10-soil-moisture-meter","https://www.blumat.com/en/product/blumat-digital")
TH=math.radians(12.5)
C=math.cos(TH);S=math.sin(TH)
H=183.7
DNAME="Front_recessed_opaque_LCD_display_substrate"
GLASS="Separate_low_glare_clear_cover_over_display"
BODY="One_piece_molded_clay_instrument_handle"
BANDS="Dark_isolating_gap_between_the_metal_electrodes"
LOWER="Distal_stainless_electrode_with_gentle_blunt_tip"
UPPER="Proximal_exposed_stainless_probe_electrode"
BAR="Active_relative_moisture_bars_six"
DIGIT="Live_example_relative_moisture_digit_six"
EXPECTED=28
SOIL={
"S":["11111","10000","10000","11111","00001","00001","11111"],
"O":["01110","10001","10001","10001","10001","10001","01110"],
"I":["11111","00100","00100","00100","00100","00100","11111"],
"L":["10000","10000","10000","10000","10000","10000","11111"],
}

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","detail","probe","soil","rear","dry"),default="hero")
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

def head_xyz(x,z,d):
    # In front view image-right is world -X; use true reader-side glyph geometry.
    return -x,d*C-z*S,H+d*S+z*C

def head_local(p):
    x,y,z=p;z-=H
    return -x,z*C-y*S,y*C+z*S

def solidp(c,n,q,m,pose=head_xyz):
    v,f,u=q
    return solid(n,[pose(*p) for p in v],f,u,m,c,(0.,0.))

def cover(c,n,p,y0,y1,m):
    return solidp(c,n,blank(p,flat(y0),flat(y1)),m)

def profile(c,n,w,h,r,y0,y1,m,z=0.,x=0.):
    return cover(c,n,rounded(x-w,x+w,z-h,z+h,r),y0,y1,m)

def shell(c,n,rows,m):
    v=[(x,z,d) for w,h,z,r,d in rows for x,z in rounded(-w,w,z-h,z+h,r)]
    k=len(v)//len(rows);f=[]
    for j in range(len(rows)):
        a=j*k;b=((j+1)%len(rows))*k
        for i in range(k):
            q=(i+1)%k;f.append((a+i,a+q,b+q,b+i))
    p=[[(.5+v[i][0]/57.,.5+v[i][1]/67.+.009*v[i][2]) for i in a] for a in f]
    o=solidp(c,n,(v,f,p),m)
    for a in o.data.polygons:a.use_smooth=True
    return o

def shell_case(c,m):
    clay,shade,dark,glass,ink,green,metal,pale,cap=m
    shell(c,BODY,
          ((22.1,26.82,0.,10.2,-8.74),(23.97,28.15,0.,11.05,-7.99),(25.27,29.51,0.,11.84,-5.79),
           (25.49,29.68,0.,12.49,-2.35),(25.49,29.68,0.,12.49,5.6),(25.12,29.28,0.,11.93,8.48),
           (24.32,28.6,0.,11.58,10.17),(23.05,27.6,0.,10.56,11.36),(20.86,25.37,0.,9.58,11.94),
           (17.97,19.9,2.64,5.71,11.94),(17.83,19.72,2.64,5.51,10.79),(18.85,22.2,.52,6.57,7.45),
           (19.44,23.32,.15,7.91,-5.27),(20.38,24.61,0.,8.95,-8.74)),clay)
    profile(c,"Separate_contoured_rear_shell",21.57,26.46,10.13,-10.2,-7.99,shade)
    profile(c,"Separate_rear_battery_hatch",15.53,15.18,4.17,-11.1,-9.94,shade,z=-2.3)
    profile(c,"Hatch_sliding_thumb_catch",4.16,1.75,1.1,-11.58,-10.02,dark,z=10.55)
    for s,n in ((-1.,"L"),(1.,"R")):
        cover(c,n+"_rear_case_screw_head",circle(s*13.3,18.45,2.06,48),-11.02,-9.98,pale)
        p=rounded(s*22.2-2.18,s*22.2+2.18,-15.76,13.93,1.47)
        cover(c,n+"_tactile_side_grip_panel",p,8.3,10.02,dark)
    shell(c,"Separate_low_olive_display_rebate",
          ((18.66,20.59,2.62,6.34,10.1),(19.02,20.88,2.62,6.62,10.76),
           (18.39,20.23,2.62,6.05,11.8),(16.81,18.25,2.57,4.79,11.83),
           (16.16,17.64,2.59,4.2,11.47),(16.14,17.63,2.59,4.21,10.1)),dark)
    profile(c,GLASS,16.44,18.02,4.43,11.43,11.95,glass,z=2.61)
    profile(c,DNAME,16.35,17.93,4.28,9.64,10.99,dark,z=2.61)
    profile(c,"Grounded_tactile_function_key",5.12,2.63,2.28,11.36,12.96,green,z=-22.89)
    q=skin((-8.43,8.43),((0.,34.3,3.68,4.79,2.95),),-3.08,1.38,(26.87,42.5),steps=14)
    solidp(c,"True_open_lanyard_passage_at_top_of_handle",q,shade)

def patch(c,n,pr,a,b,m):
    v=[];f=[];u=[]
    for r in pr:
        vv,ff,uu=blank(r,flat(a),flat(b));k=len(v)
        v.extend(vv);f.extend(tuple(i+k for i in q) for q in ff);u.extend(uu)
    return solidp(c,n,(v,f,u),m)

def word(c,m):
    n="SOIL";u=-12.3;z=16.99;p=.783;q=.335;out=[]
    for j,k in enumerate(n):
        for row,l in enumerate(SOIL[k]):
            for col,b in enumerate(l):
                if b!="1":continue
                x=u+(j*6+col)*p;y=z-row*p
                out.append([(x-q,y-q),(x+q,y-q),(x+q,y+q),(x-q,y+q)])
    return patch(c,"Readable_SOIL_lattice_ui_word",out,10.98,11.204,m)

def digit(c,n,d,x,top,h,w,m):
    thick=.69 if h>10. else .51
    def H(x,z):
        a=.394*w
        return [(x-a,z),(x-a+.42,z-thick*.5),(x+a-.42,z-thick*.5),
                (x+a,z),(x+a-.42,z+thick*.5),(x-a+.42,z+thick*.5)]
    def V(x,a,b):
        return [(x,a),(x-thick*.5,a-.40),(x-thick*.5,b+.38),(x,b),
                (x+thick*.5,b+.38),(x+thick*.5,a-.40)]
    a=top;e=top-h*.5;b=top-h;L=x-w*.5+.34;R=x+w*.5-.34
    p={"a":H(x,a),"g":H(x,e),"d":H(x,b),
       "f":V(L,a-.59,e+.71),"b":V(R,a-.59,e+.71),
       "e":V(L,e-.67,b+.59),"c":V(R,e-.67,b+.59)}
    on={"1":"bc","2":"abged","0":"abcedf","6":"afgecd"}[d]
    return patch(c,n,[p[j] for j in on],10.982,11.23,m)

def bars(c,n,level,m,lo,hi):
    q=[]
    for i in range(level):
        x=-12.26+i*2.72
        q.append(rounded(x-1.035,x+1.035,-11.51,-8.91,.503))
    return patch(c,n,q,lo,hi,m)

def interface(c,m):
    clay,shade,dark,glass,ink,green,metal,pale,cap=m
    word(c,ink)
    digit(c,DIGIT,"6",-7.86,8.11,13.31,8.64,ink)
    patch(c,"Relative_reading_fraction_divider",[[(-1.57,-3.89),(-1.03,-4.14),(2.03,4.27),(1.5,4.53)]],10.98,11.2,ink)
    digit(c,"Relative_scale_maximum_one","1",5.02,5.25,8.31,4.62,ink)
    digit(c,"Relative_scale_maximum_zero","0",11.1,5.25,8.31,4.62,ink)
    bars(c,"Ten_shallow_LCD_status_bar_recess_segments",10,cap,10.97,11.105)
    bars(c,BAR,6,green,11.09,11.247)

def roundprobe(c,name,m,rows,cycle=False):
    n=72
    v=[(r*math.cos(math.tau*i/n),r*math.sin(math.tau*i/n),z) for r,z in rows for i in range(n)]
    f=[]
    if not cycle:f.append(tuple(range(n-1,-1,-1)))
    for j in range(len(rows) if cycle else len(rows)-1):
        a=j*n;b=((j+1)%len(rows))*n
        for i in range(n):
            q=(i+1)%n;f.append((a+i,a+q,b+q,b+i))
    if not cycle:f.append(tuple(range(len(v)-n,len(v))))
    uv=[[(.5+v[i][0]/14.,.5+v[i][1]/13.+v[i][2]/182.) for i in p] for p in f]
    o=solid(name,v,f,uv,m,c,(0.,0.))
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return o

def probe(c,m):
    clay,shade,dark,glass,ink,green,metal,pale,cap=m
    roundprobe(c,LOWER,pale,((.95,0.),(1.35,.44),(1.88,1.03),(2.27,1.97),(2.54,3.47),
                            (2.66,5.74),(2.76,9.71),(2.82,13.47),(2.82,31.84),(2.73,32.62)))
    roundprobe(c,BANDS,dark,((2.62,32.32),(2.715,33.07),(2.715,35.12),(2.67,35.67)))
    roundprobe(c,UPPER,metal,((2.66,35.47),(2.80,36.02),(2.82,55.1),(2.76,59.64),(2.66,60.64)))
    roundprobe(c,"Straight_insulated_single_probe_shank",shade,
               ((2.69,60.29),(2.97,61.0),(3.28,62.27),(3.39,68.41),(3.39,143.27),(3.29,148.72),(3.22,154.19)))
    roundprobe(c,"Blunt_probe_grip_pressure_strain_relief",dark,
               ((3.03,142.16),(4.65,143.11),(5.41,145.39),(5.55,149.83),(5.98,152.35),(5.92,156.18),
                (5.35,159.66),(4.16,160.85)))
    roundprobe(c,"Warm_bronze_probe_attachment_collar",metal,
               ((5.29,151.19),(6.05,151.55),(6.36,152.01),(6.31,154.76),(6.04,155.11),
                (5.71,155.12),(5.25,154.71),(5.23,151.67)),True)
    for n,z in (("Lower",88.7),("Upper",96.9)):
        roundprobe(c,n+"_illustrative_insertion_depth_band",metal,
                   ((3.38,z-.65),(3.63,z-.59),(3.65,z+.57),(3.49,z+.67),(3.38,z+.58)),True)

def materials():
    glass,b=mat("H051 just-smoked clear acrylic screen lens",.131,(.972,.979,.972))
    b.inputs["Transmission Weight"].default_value=1.;b.inputs["IOR"].default_value=1.443
    ink,b=mat("H051 luminous oat LCD icons",.52,(.635,.631,.509))
    b.inputs["Emission Color"].default_value=(.58,.56,.43,1.);b.inputs["Emission Strength"].default_value=.32
    green,b=mat("H051 shaded olive active LCD markers and push button",.488,(.235,.341,.128))
    b.inputs["Emission Color"].default_value=(.223,.336,.127,1.);b.inputs["Emission Strength"].default_value=.17
    return (mat("H051 warm russet clay • molded palm shell",.586,(.308,.159,.105),.075)[0],
            mat("H051 ochre brown • insulated shank and back",.537,(.133,.094,.071),.17)[0],
            mat("H051 smoky sage • grippy seal and black LCD",.752,(.059,.072,.053),.03)[0],
            glass,ink,green,mat("H051 dull golden steel • probe and collars",.476,(.309,.223,.139),.67)[0],
            mat("H051 subdued nickel • rounded contact pin",.445,(.336,.315,.268),.70)[0],
            mat("H051 pale aubergine charcoal • inactive LCD pixels",.696,(.105,.119,.089))[0])

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H051 Root Note • handheld single-probe soil water indicator",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original visual meter with dual separated sensing bands on one probe. Display is relative demo, not actual moisture."
    m=materials();shell_case(collection("01 • Soft handheld body, independent hatch and window",c),m)
    interface(collection("02 • Viewer-correct geometric soil readout",c),m)
    probe(collection("03 • Physically separated metal soil probe sections",c),m)
    bpy.context.view_layer.update();verify("preflight")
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

def ux_hit(o,x,z):
    return cast(o,head_xyz(x,z,29.),(0.,-C,-S)) is not None

def ui_demo(obs,d,maxes,B):
    # Physical positions sampled in an independent observer-right basis.
    o=obs["Readable_SOIL_lattice_ui_word"]
    for j,s in enumerate("SOIL"):
        for row,a in enumerate(SOIL[s]):
            for col,v in enumerate(a):
                if ux_hit(o,-12.3+(j*6+col)*.783,16.99-row*.783)!=(v=="1"):
                    raise ValueError("mirrored or missing SOIL glyph")
    x=-7.86;T=8.11;S0=13.31
    coords=(("a",x,T),("g",x,T-S0/2),("d",x,T-S0),
            ("b",x+3.98,T-2.5),("f",x-3.98,T-2.5),
            ("c",x+3.98,T-S0+2.5),("e",x-3.98,T-S0+2.5))
    for n,p,q in coords:
        want=n in {"6":"afgecd","2":"abged"}[maxes]
        if ux_hit(d,p,q)!=want:raise ValueError("main indicator is not right-reading")
    for i in range(10):
        if ux_hit(B,-12.26+i*2.72,-10.2)!=(i<int(maxes)):raise ValueError("actual LCD bar count incorrect")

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
            bad=sum(not e.is_manifold for e in bm.edges);vol=bm.calc_volume(signed=True)
            pmin=min((p.calc_area() for p in bm.faces),default=0.)
            if bad or vol<=0. or not o.data.uv_layers or pmin<1.e-14:
                raise ValueError(f"{n}: open={bad}, volume={vol}, min_face={pmin}, UV={len(o.data.uv_layers)}")
            e=len(bm.verts)-len(bm.edges)+len(bm.faces)
            if n=="True_open_lanyard_passage_at_top_of_handle" and e!=0:raise ValueError("real lanyard hole required")
            rows.append((n,raw,bad,round(vol,14)))
        finally:bm.free()
    for n,z in ((LOWER,26.),(UPPER,44.),(BANDS,34.1)):
        o=obs[n];p=cast(o,(8.,0.,z),(-1,0,0))
        if p is None or p[0]<2.5:raise ValueError("actual separated contact/isolator surfaces missing")
    ax=obs[LOWER];a=1000.*min((ax.matrix_world@v.co).z for v in ax.data.vertices)
    close(a,0.,.032,"blunt soil probe tip datum")
    p=cast(obs[DNAME],head_xyz(0.,16.,26.),(0.,-C,-S))
    if p is None:raise ValueError("actual independently recessed display")
    close(head_local(p)[2],10.99,.04,"actual LCD viewing substrate")
    q=cast(obs[GLASS],head_xyz(0.,16.,26.),(0.,-C,-S))
    if q is None:raise ValueError("actual low-glare lens")
    close(head_local(q)[2],11.95,.04,"separate protective lens over readout")
    ui_demo(obs,obs[DIGIT],"6",obs[BAR])
    return {"format":label,"passed":True,"parts":rows,"front_reading_demo":"SOIL 6/10",
            "electrode_separation_mm":35.47-32.62,"dual_contacts_single_probe":True,"reading_guide":"Illustration only"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB header")
            q=json.loads(p.read(k))
        mats=q.get("materials",[])
        trs=[m.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0.) for m in mats]
        if sum(x>.9 for x in trs)!=1 or len(q.get("meshes",[]))!=EXPECTED:
            raise ValueError("GLB mesh or protective lens transmission count")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("GLB UV required")
        d["glb_clear_protective_lens"]=True
    print("H051 QA "+json.dumps(d),flush=True)

def plant(c):
    pot,_=mat("Photo only • dusky green pottery",.827,(.174,.213,.158))
    ground,_=mat("Photo only • mulched cocoa soil",.921,(.109,.073,.047))
    stalk,_=mat("Photo only • charcoal olive plant stem",.655,(.127,.221,.074))
    foliage,_=mat("Photo only • satin leaf green",.513,(.139,.293,.097))
    vein,_=mat("Photo only • moss veins",.622,(.267,.376,.139))
    x=-9.0;y=-7.26
    roundprobe(c,"Photo only open dark earthenware pot",pot,((60.2,1.2),(71.27,4.5),(78.01,17.42),(83.3,61.03),
                 (86.62,99.6),(87.51,112.13),(85.76,113.01),(80.86,112.99),(79.82,111.91),
                 (80.09,101.),(77.85,61.28),(72.06,13.56),(63.23,8.3)))
    roundprobe(c,"Photo only raised soil for illustrated probe insertion",ground,((58.,6.6),(73.9,48.4),(79.65,90.3),(79.6,98.7),
                 (76.38,99.75)))
    q=[(x-21.,y-6.,96.0),(x-25.,y-11.,113.0),(x-25.9,y-14.2,155.),
       (x-32.6,y-20.8,186.7),(x-26.49,y-23.8,212.7)]
    pipe(c,"Photo only nearby living plant stem",q,2.13,stalk,True)
    for i,(k,b,w) in enumerate(((1,(-64.,-3.2,139.6),17.6),(2,(-73.5,-9.1,175.2),18.1),
                                (2,(-13.2,-10.,185.42),13.8),(3,(-71.8,-18.64,218.2),17.8),
                                (4,(-42.98,-16.92,254.8),22.1))):
        a=q[k];t=tuple(.72*x+.28*y for x,y in zip(a,b))
        pipe(c,"Photo only leaf stalk "+str(i),[a,t],1.16,stalk,False)
        leaf(c,"Photo only neighboring pot leaf "+str(i),t,b,w,foliage,vein)

def stage(sc,view):
    c=collection("Photo only • shadow slate and plant witness",sc.collection)
    wall,_=mat("Photo only • faded denim mineral backdrop",.865,(.108,.141,.150))
    floor,_=mat("Photo only • stone tabletop shadow",.829,(.153,.158,.149))
    ya,yb=(-328.,-301.) if view!="rear" else (270.,297.)
    coat_rect(c,"Photo matte wall",-426.,426.,ya,yb,-18.,547.,wall,r=9.1,ed=0.)
    coat_rect(c,"Photo muted low countertop",-626.,626.,-498.,522.,-23.,-.37,floor,r=11.3,ed=0.)
    if view in ("soil","dry"):plant(c)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    if a.view=="dry" and a.format!="blend":raise ValueError("relative display alternate uses native material names")
    load(a);sc=bpy.context.scene
    if a.view=="hero":
        ends=tuple([o.matrix_world@v.co for v in o.data.vertices] for o in (sc.objects[LOWER],sc.objects["Separate_contoured_rear_shell"]))
        def g(points,a):return min(p.y*math.sin(a)+p.z*math.cos(a) for p in points)
        lo,hi=math.radians(81.),math.radians(92.)
        for _ in range(28):
            t=(lo+hi)*.5
            if g(ends[1],t)>g(ends[0],t):lo=t
            else:hi=t
        t=(lo+hi)*.5
        rot=Matrix.Rotation(math.radians(-27.),4,"Z")@Matrix.Rotation(t,4,"X")
        floor=min((rot@o.matrix_world@v.co).z for o in sc.objects if o.type=="MESH" for v in o.data.vertices)
        mx=Matrix.Translation(Vector((0.,.084,.00034-floor)))@rot
        for o in sc.objects:
            if o.type=="MESH":o.matrix_world=mx@o.matrix_world
    if a.view=="dry":
        for n in (BAR,DIGIT):bpy.data.objects.remove(sc.objects[n],do_unlink=True)
        c=bpy.data.collections["02 • Viewer-correct geometric soil readout"]
        g=bpy.data.materials["H051 shaded olive active LCD markers and push button"]
        k=bpy.data.materials["H051 luminous oat LCD icons"]
        d=digit(c,"Photo only alternate relative digit two","2",-7.86,8.11,13.31,8.64,k)
        b=bars(c,"Photo only dry relative display bar",2,g,11.09,11.247)
        bpy.context.view_layer.update()
        ui_demo(dict(sc.objects.items()),d,"2",b)
    stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=12;sc.cycles.transmission_bounces=9
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(1.10 if a.view=="hero" else .81))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.17
    sc.world=bpy.data.worlds.new("Photo only • soft blue-gray living room bounce");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.505,.554,.592,1.)
    bg.inputs["Strength"].default_value=.37
    for label,p,w,ws,hs,col,look in (
        ("Warm ceramic key",(-.137,.183,.293),5.86,.104,.175,(1.,.864,.743),(.0,.003,.157)),
        ("Softer cool LCD lift",(.144,.164,.236),3.62,.096,.142,(.854,.92,1.),(.0,.006,.181)),
        ("Raked probe strip",(.106,.102,.09),1.29,.054,.135,(.946,.972,1.),(0.,0.,.059)),
        ("Rear hatch glaze",(-.116,-.141,.252),4.37,.109,.135,(1.,.913,.793),(0.,-.007,.179))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+label
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col
        aim(o,look)
    if a.view=="hero":pos,look,zoom=(.039,.045,.273),(-.048,-.012,.011),.247
    elif a.view=="detail":pos,look,zoom=(.025,.159,.216),(0.,.007,.184),.091
    elif a.view=="probe":pos,look,zoom=(.033,.145,.084),(0.,0.,.050),.116
    elif a.view=="rear":pos,look,zoom=(.079,-.25,.243),(0.,-.001,.163),.157
    elif a.view=="dry":pos,look,zoom=(.028,.198,.245),(-.009,.002,.167),.153
    else:pos,look,zoom=(.110,.356,.298),(-.021,-.025,.131),.306
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli();{"build":build,"audit":audit,"render":render}[a.action](a)
