"""H045 • Low Sky, original wall-mount liquid-free aneroid barometer model.
Function references only:
https://www.weems-plath.com/Products/Brass-Barometer.html
https://barometerworld.co.uk/
The current/reference positions are illustrative, not meteorological or calibrated
measurements. The depicted mechanism is not an assembly or adjustment specification.
"""
import argparse,json,math,re,struct,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,mat,solid
from h002_boot_jack import blank,close,flat,material_beech,rounded
from h003_mailbox import coat_rect
from h004_house_number import annulus,circle

ID="H045"
REFS=("https://www.weems-plath.com/Products/Brass-Barometer.html","https://barometerworld.co.uk/")
GLASS="Real_open_axis_bore_in_clear_front_crystal"
VENT="Rear_air_cover_with_eleven_vents_and_true_mount_slot"
LIVE="Blue_black_live_aneroid_pointer_1015hPa"
REM="Warm_brass_adjustable_reference_pointer_1005hPa"
DIAL="Matte_ivory_pressure_face_with_distinct_unit"
FAMILY="H045 Oiled Hardwood "
EXPECTED=33
RES=132
TEXT={
 "0":[[(.12,.23),(.12,.77),(.29,.96),(.71,.96),(.88,.77),(.88,.23),(.71,.04),(.29,.04),(.12,.23)]],
 "1":[[(.24,.75),(.55,.97),(.55,.06)],[(.26,.058),(.83,.058)]],
 "2":[[(.14,.79),(.28,.95),(.67,.95),(.86,.78),(.83,.64),(.15,.06),(.87,.06)]],
 "4":[[(.65,.96),(.1,.36),(.91,.36)],[(.66,.96),(.66,.055)]],
 "6":[[(.78,.87),(.61,.96),(.3,.88),(.12,.57),(.13,.24),(.28,.06),(.69,.06),(.86,.24),(.83,.47),(.66,.61),(.31,.60),(.13,.44)]],
 "8":[[(.49,.51),(.17,.63),(.13,.78),(.28,.944),(.71,.944),(.87,.78),(.83,.63),(.49,.51),(.15,.39),(.12,.18),(.29,.055),(.71,.055),(.89,.18),(.86,.38),(.49,.51)]],
 "9":[[(.86,.59),(.68,.42),(.32,.42),(.14,.54),(.13,.78),(.30,.96),(.70,.96),(.88,.77),(.86,.40),(.71,.11),(.43,.051),(.21,.124)]],
 "A":[[(.083,.05),(.50,.963),(.917,.05)],[(.224,.37),(.776,.37)]],
 "N":[[(.113,.055),(.113,.944),(.884,.055),(.884,.944)]],
 "E":[[(.868,.942),(.16,.942),(.16,.055),(.868,.055)],[(.16,.49),(.743,.49)]],
 "R":[[(.147,.057),(.147,.945),(.67,.945),(.865,.806),(.859,.658),(.679,.535),(.147,.535)],[(.53,.535),(.88,.055)]],
 "O":[[(.107,.253),(.107,.748),(.284,.947),(.716,.947),(.893,.748),(.893,.253),(.716,.055),(.284,.055),(.107,.253)]],
 "I":[[(.5,.941),(.5,.053)],[(.20,.941),(.80,.941)],[(.20,.053),(.80,.053)]],
 "D":[[(.15,.055),(.15,.942),(.647,.942),(.849,.757),(.849,.245),(.647,.055),(.15,.055)]],
 "h":[[(.17,.056),(.17,.944)],[(.17,.506),(.39,.676),(.673,.676),(.818,.52),(.818,.055)]],
 "P":[[(.147,.051),(.147,.943),(.655,.943),(.857,.808),(.857,.648),(.654,.512),(.147,.512)]],
 "a":[[(.786,.055),(.786,.673)],[(.786,.552),(.608,.675),(.314,.666),(.158,.521),(.153,.214),(.299,.063),(.589,.063),(.786,.216)]],
}

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","dial","rear","movement","installed"),default="hero")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("revision rNN/rNNN, size 320–3000, samples 4–256")
    r=a.project_root.resolve(strict=True)
    if not (r/"DOT_TASK.md").is_file() or not (r/"assets").is_dir():raise ValueError("actual user project checkout required")
    a.asset=r/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=r/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        raise ValueError("keep model in local Studio")
    return a

def face(x,z,y):
    # Layout x increases to the right of a +Y front observer; right projects along -X.
    return -x,y,z

def piece(c,n,data,m,pose=face):
    v,f,u=data
    return solid(n,[pose(*p) for p in v],f,u,m,c,(0.,0.))

def fast(c,n,p,a,b,m):
    return piece(c,n,blank(p,flat(a),flat(b)),m)

def wound(c,n,x,z,rows,m,closed=False,num=RES,uv="r"):
    v=[(x+r*math.cos(math.tau*i/num),z+r*math.sin(math.tau*i/num),y) for r,y in rows for i in range(num)]
    f=[]
    if not closed:f.append(tuple(range(num-1,-1,-1)))
    for j in range(len(rows) if closed else len(rows)-1):
        a=j*num;b=((j+1)%len(rows))*num
        for i in range(num):
            k=(i+1)%num;f.append((a+i,a+k,b+k,b+i))
    if not closed:f.append(tuple(range((len(rows)-1)*num,len(rows)*num)))
    if uv=="r":
        u=[[(.5+v[i][0]/153.,.5+v[i][1]/153.) for i in p] for p in f]
    else:
        u=[[(.5+v[i][0]/142.,.42+v[i][1]/150.+.013*v[i][2]) for i in p] for p in f]
    o=piece(c,n,(v,f,u),m)
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return o

def housing(c,m):
    wood,bronze,gold,ivory,ink,seal,glass,navy,brass,steel=m
    wound(c,"Oiled_hardwood_machined_circular_case",0.,0.,
          ((68.95,1.2),(70.72,1.78),(72.64,3.42),(73.94,6.74),(74.41,10.58),
           (74.41,16.49),(73.7,20.81),(72.15,24.36),(69.43,27.61),(67.65,28.24),
           (60.36,28.24),(59.83,26.5),(59.51,22.27),(59.51,5.02),(60.43,2.66),(63.8,1.2)),wood,True,uv="wood")
    wound(c,"Removable_rolled_tobacco_bronze_lens_bezel",0.,0.,
          ((67.02,26.43),(68.73,27.45),(68.75,29.4),(67.96,32.1),(66.0,33.7),(64.62,34.02),
           (58.49,34.02),(57.72,33.38),(57.56,32.67),(58.98,31.71),(60.33,31.66),(60.54,28.85),
           (61.81,26.43)),bronze,True)
    wound(c,"Captive_silicone_glazing_contact_ring",0.,0.,
          ((61.03,28.54),(61.57,28.93),(61.53,30.24),(60.89,30.51),(59.08,30.51),(58.72,29.93),
           (58.72,28.71),(59.3,28.54)),seal,True)
    wound(c,GLASS,0.,0.,
          ((60.18,29.27),(60.84,29.8),(60.84,31.78),(60.33,32.28),(57.53,32.36),
           (39.8,32.70),(6.64,33.03),(2.91,33.03),(2.68,32.7),(2.68,30.45),
           (2.91,29.75),(7.03,29.57),(40.79,29.39),(58.42,29.27)),glass,True)
    wound(c,DIAL,0.,0.,((58.46,21.34),(59.15,21.65),(59.23,22.66),(58.93,23.49),(58.08,23.63)),ivory)

def theta(p):return math.radians((p-1000.)*2.25)
def uv_r(r,a):return r*math.sin(a),r*math.cos(a)

def shift(coords,a):
    c,s=math.cos(a),math.sin(a)
    return [(x*c+z*s,z*c-x*s) for x,z in coords]

def groups(c,n,shapes,a,b,m):
    v=[];f=[];u=[]
    for pr in shapes:
        vv,ff,uu=blank(pr,flat(a),flat(b));off=len(v)
        v.extend(vv);f.extend(tuple(i+off for i in q) for q in ff);u.extend(uu)
    return piece(c,n,(v,f,u),m)

def small_strips(path,width):
    out=[]
    k=len(path)
    closed=math.dist(path[0],path[-1])<1.e-8
    if closed:path=path[:-1];k-=1
    for i in range(k if closed else k-1):
        a,b=path[i],path[(i+1)%k];dx,dz=b[0]-a[0],b[1]-a[1];D=math.hypot(dx,dz)
        ux,uz=dx/D,dz/D
        # Between neighboring runs a minute height offset avoids coincident split
        # boundaries while preserving the visible analog printed line.
        e=min(.15*width,.05*D)
        x,z=a[0]+ux*e,a[1]+uz*e
        X,Z=b[0]-ux*e,b[1]-uz*e
        n=(uz*width*.5,-ux*width*.5)
        out.append([(x+n[0],z+n[1]),(X+n[0],Z+n[1]),(X-n[0],Z-n[1]),(x-n[0],z-n[1])])
    return out

def font(text,x,z,w,h,width):
    shapes=[]
    for j,ch in enumerate(text):
        for line in TEXT[ch]:
            q=[(x+(j*1.2+a)*w,z+b*h) for a,b in line]
            shapes.extend(small_strips(q,width))
    return shapes

def dial(c,m):
    wood,bronze,gold,ivory,ink,seal,glass,navy,brass,steel=m
    thin=[];thick=[];nums=[];pips=[]
    for pressure in range(940,1061,5):
        a=theta(pressure);is_major=(pressure%20==0);r=50.6 if is_major else (52.2 if pressure%10==0 else 53.44)
        s=.352 if is_major else .201
        p=shift([(-s,r),(-s,55.51),(s,55.51),(s,r)],a)
        (thick if is_major else thin).append(p)
        if is_major:
            x,z=uv_r(42.2,a);st=str(pressure)
            w,h=3.47,5.56
            ww=((len(st)-1)*1.2+1.)*w
            nums.extend(font(st,x-ww*.5,z-h*.5,w,h,.46))
        if pressure in (980,1000,1020):
            x,z=uv_r(57.08,a);pips.append(circle(x,z,.596,26))
    groups(c,"Minor_and_midpoint_hPa_ticks",thin,23.58,23.82,ink)
    groups(c,"Seven_main_hPa_tick_marks",thick,23.57,23.94,ink)
    groups(c,"Readable_front_940_to_1060_scale_numerals",nums,23.58,23.895,ink)
    groups(c,"Three_warm_center_reference_accent_pips",pips,23.59,23.87,gold)
    groups(c,"Correct_view_side_ANEROID_heading",font("ANEROID",-19.80,17.39,4.81,6.88,.489),23.59,23.892,navy)
    groups(c,"Correct_view_side_hPa_units",font("hPa",-6.62,-20.34,3.79,5.83,.49),23.59,23.888,navy)
    for n,reading,profile,d0,d1,ma in (
        (LIVE,1015.,[(-1.05,-12.46),(-2.44,-7.1),(-2.39,1.87),(-1.44,13.),(-.62,41.82),
                     (0.,52.37),(.62,41.82),(1.44,13.),(2.39,1.87),(2.44,-7.1),(1.05,-12.46)],24.7,25.57,navy),
        (REM,1005.,[(-.68,-9.85),(-1.21,-5.62),(-1.09,3.75),(-.64,41.76),(0.,48.8),
                    (.64,41.76),(1.09,3.75),(1.21,-5.62),(.68,-9.85)],27.54,28.20,gold)):
        fast(c,n,shift(profile,theta(reading)),d0,d1,ma)
    wound(c,"Recessed_actual_pressure_needle_hub",0.,0.,
          ((4.56,24.36),(4.67,24.75),(4.67,25.68),(4.19,26.32),(3.67,26.4)),navy)
    wound(c,"Front_rotating_reference_knob",0.,0.,
          ((2.41,26.31),(2.52,27.12),(2.52,32.92),(3.88,33.7),(4.61,34.2),
           (4.77,36.04),(4.59,37.48),(3.73,37.99)),bronze)
    wound(c,"Brushed_center_screw_cap_of_reference_knob",0.,0.,
          ((2.18,37.91),(2.1,38.68),(1.86,38.78)),gold,num=72)

def rear_pattern():
    # A circular plate with twelve real ambient openings plus the center service opening.
    seg=12;sub=5;n=seg*sub
    out=[(57.65*math.cos(a),57.65*math.sin(a)) for a in [-math.pi/seg+math.tau*j/n for j in range(n)]]
    inside=[(4.27*x/57.65,4.27*z/57.65) for x,z in out]
    mid=[(27.2*out[i*sub][0]/57.65,27.2*out[i*sub][1]/57.65) for i in range(seg)]
    p=out+inside+mid;q=[]
    for i in range(seg):
        a=i*sub;b=(i+1)*sub;r=math.tau*i/seg
        mount=i==3
        dist=50.45 if mount else 43.16
        X,Z=dist*math.cos(r),dist*math.sin(r)
        rim=[k%n for k in range(a,b+1)]+[2*n+(i+1)%seg]+[n+k%n for k in range(b,a-1,-1)]+[2*n+i]
        hole=[]
        for j in rim:
            x,z=p[j];a=math.atan2(z-Z,x-X)
            # Shallow tangent-oriented oval opening.
            h=a-r;u=(5.23 if mount else 2.53)*math.cos(h);v=(3.68 if mount else 4.12)*math.sin(h)
            hole.append(len(p));p.append((X+u*math.cos(r)-v*math.sin(r),Z+u*math.sin(r)+v*math.cos(r)))
        q.append((rim,hole))
    K=len(p)
    v=[(x,z,y) for y in (1.29,3.89) for x,z in p];f=[]
    for rim,inn in q:
        H=len(rim)
        for i in range(H):
            j=(i+1)%H
            for b in (0,K):f.append((b+rim[i],b+rim[j],b+inn[j],b+inn[i]))
            f.append((inn[i],inn[j],inn[j]+K,inn[i]+K))
    for a in (0,n):
        for i in range(n):
            j=(i+1)%n;f.append((i+a,j+a,j+a+K,i+a+K))
    u=[[(.5+v[i][0]/121.,.5+v[i][1]/121.) for i in w] for w in f]
    return v,f,u

def rear(c,m):
    wood,bronze,gold,ivory,ink,seal,glass,navy,brass,steel=m
    piece(c,VENT,rear_pattern(),steel)
    x,z=0.,50.45
    # True independent slotted hanging plate with open passage to underlying mount.
    q=annulus(x,z,6.84,3.28,.72,2.62,72)
    v,f,u=q
    v=[(x,z0+(z0-z)*.53,y) for x,z0,y in v]
    piece(c,"Oval_true_slotted_hanging_eye_plate",(v,f,u),bronze)
    for i,a in enumerate((math.radians(25.),math.radians(145.),math.radians(265.)),1):
        x,z=53.05*math.cos(a),53.05*math.sin(a)
        fast(c,f"Rear_access_cap_head_{i}",circle(x,z,2.31,38),.69,2.14,brass)
        piece(c,f"Rear_access_screw_washer_{i}",annulus(x,z,3.39,2.26,.82,1.82,44),bronze)

def mechanism(c,m):
    wood,bronze,gold,ivory,ink,seal,glass,navy,brass,steel=m
    x,z=-19.76,-6.2;num=112
    for s,name in ((1.,"Front"),(-1.,"Rear")):
        r=[.84]+[1.62+.53*j for j in range(37)]
        prof=[(rr,12.26+s*(1.77+.494*math.cos(math.tau*rr/4.6)+.30*math.cos(math.pi*rr/24.))) for rr in r]
        prof.extend((r,y-s*.45) for r,y in prof[::-1])
        wound(c,name+"_closed_corrugated_aneroid_capsule_skin",x,z,prof,brass,False,num)
    wound(c,"Capsule_continuous_rim_spacer_bond",x,z,
          ((20.83,9.23),(21.03,9.96),(21.03,14.67),(20.44,15.12),(19.6,14.89),
           (19.42,13.93),(19.42,10.6),(19.64,9.6)),bronze,True,num)
    wound(c,"Central_adjustment_plunger_concept_only",0.,0.,((2.87,2.04),(3.38,3.44),(3.45,4.81),(2.91,6.27),(1.88,8.43)),brass,False,68)
    fast(c,"Shaped_transfer_bridge_from_capsule_to_axle",
         [(-22.6,-8.8),(-19.3,-11.1),(-12.4,-8.0),(-7.69,-6.21),(-2.76,-2.46),
          (3.3,1.04),(4.41,4.87),(2.04,6.1),(-4.22,2.55),(-9.35,-1.53),(-15.8,-3.22),(-21.,-4.93)],13.9,15.83,steel)
    wound(c,"Primary_hand_axle_stationary_bearing",0.,0.,
          ((4.45,12.8),(4.65,13.1),(4.65,16.2),(4.08,18.28),(2.49,18.32),(2.49,13.2)),bronze,True,86)
    def cog(x,z,r,count):
        p=[]
        for i in range(count):
            for s,rr in ((0.,r-.69),(.19,r-.69),(.29,r),(.68,r),(.81,r-.69)):
                t=math.tau*(i+s)/count;p.append((x+rr*math.cos(t),z+rr*math.sin(t)))
        return p
    fast(c,"Small_main_position_pinion_with_modeled_teeth",cog(0.,0.,5.13,17),15.3,16.88,brass)
    fast(c,"Shallow_demo_transfer_sector_with_modeled_teeth",cog(9.84,-3.48,5.69,18),15.04,16.54,bronze)
    fast(c,"Hidden_movement_mounting_carrier",rounded(-23.4,22.65,-8.8,8.8,5.4),18.85,20.17,steel)

def materials(out):
    wood=material_beech(out);wood.name="H045 warm oiled hardwood outer case"
    for im in bpy.data.images:
        if im.name.startswith("H002 Beech "):im.name=im.name.replace("H002 Beech ",FAMILY)
    lens,b=mat("H045 low-glare clear glass",.087,(.968,.973,.982))
    b.inputs["Transmission Weight"].default_value=1.;b.inputs["IOR"].default_value=1.47
    return (wood,mat("H045 smoky toasted bronze bezel",.401,(.246,.156,.093),.65)[0],
            mat("H045 mellow reference brass color",.425,(.449,.264,.118),.63)[0],
            mat("H045 satin warm ivory instrument dial",.683,(.503,.426,.326))[0],
            mat("H045 deep umber analog printing",.724,(.055,.043,.036))[0],
            mat("H045 graphite glass isolator ring",.734,(.052,.049,.043))[0],lens,
            mat("H045 blue graphite • live pressure indication",.559,(.051,.068,.075),.24)[0],
            mat("H045 old warm bronze inner movement",.437,(.347,.226,.136),.63)[0],
            mat("H045 charcoal nickel rear cover",.540,(.148,.129,.111),.48)[0])

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);g=a.asset/".gitignore"
    if not g.exists():
        with g.open("x",encoding="ascii") as f:f.write("*\n")
    if g.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H045 Low Sky • wall-mounted aneroid atmospheric pressure instrument",sc.collection)
    c["references"]=list(REFS);c["scope"]="Illustrative readings and representative capsule, no calibrated pressure measurement."
    m=materials(a.out)
    housing(collection("01 • Oiled wood, bezel, protective crystal and pressure dial",c),m)
    dial(collection("02 • Analog pressure scale and two independent needles",c),m)
    rear(collection("03 • Real rear vent holes, mount and access fixings",c),m)
    mechanism(collection("04 • Representative liquid-free mechanical interior",c),m)
    bpy.context.view_layer.update();verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,
                             export_materials="EXPORT",export_image_format="AUTO")

def load(a):
    file=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(file))
    bpy.context.view_layer.update()

def cast(o,p,d,lim=90.):
    inv=o.matrix_world.inverted()
    ok,x,*_=o.ray_cast(inv@Vector(tuple(a/1000. for a in p)),inv.to_3x3()@Vector(d),distance=lim/1000.)
    return tuple(1000.*a for a in o.matrix_world@x) if ok else None

def verify(label):
    objs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(objs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(objs)} parts, expected {EXPECTED}")
    rows=[]
    for n,o in objs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not i.is_manifold for i in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not i.is_manifold for i in bm.edges);v=bm.calc_volume(signed=True)
            amin=min((p.calc_area() for p in bm.faces),default=0.)
            if bad or not o.data.uv_layers or v<=0. or amin<1.e-14:
                raise ValueError(f"{n}: open={bad}, volume={v}, min_face={amin}, UV={len(o.data.uv_layers)}")
            e=len(bm.verts)-len(bm.edges)+len(bm.faces)
            if n==VENT and e!=-24:raise ValueError("all 11 ambient apertures, mount slot and center must survive")
            rows.append((n,raw,bad,round(v,14),e))
        finally:bm.free()
    readings=[]
    for n,p in ((LIVE,1015.),(REM,1005.)):
        o=objs[n]
        v=max((o.matrix_world@q.co for q in o.data.vertices),key=lambda u:u.x*u.x+u.z*u.z)
        a=math.atan2(-v.x,v.z)
        close(math.degrees(a),math.degrees(theta(p)),.041,"actual live/reference indicator angle")
        readings.append(round(1000.+math.degrees(a)/2.25,4))
    glass=objs[GLASS]
    if cast(glass,(0.,44.,0.),(0,-1,0)) is not None or cast(glass,(11.,44.,0.),(0,-1,0)) is None:
        raise ValueError("real lens and reference axis opening required")
    p=cast(objs[DIAL],(19.,43.,0.),(0,-1,0))
    if p is None:raise ValueError("analog dial missing")
    close(p[1],23.49,.22,"dial readable depth")
    for j in range(12):
        if j==3:continue
        a=math.tau*j/12.;x=43.16*math.cos(a);z=43.16*math.sin(a)
        if cast(objs[VENT],(-x,-13.,z),(0,1,0)) is not None:
            raise ValueError("ambient opening blocked")
    for n in (VENT,"Oval_true_slotted_hanging_eye_plate"):
        if cast(objs[n],(0.,-11.,50.45),(0,1,0)) is not None:
            raise ValueError("actual aligned mounting slot obstructed")
    if cast(objs["Correct_view_side_hPa_units"],(6.62-.17*3.79,33.,-20.34+.83*5.83),(0,-1,0)) is None:
        raise ValueError("hPa unit mirrored or leftmost tall stroke missing")
    return {"format":label,"passed":True,"parts":rows,"demo_reading_hPa":readings,
            "real_rear_vent_count":11,"view_side_pressure_unit":"hPa"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        im=[i for i in bpy.data.images if i.name.startswith(FAMILY)]
        if len(im)!=3 or any(not i.packed_file or tuple(i.size)!=(2048,2048) for i in im):
            raise ValueError("three native hardwood maps must be packed")
        d["native_packed_2K_hardwood"]=len(im)
    else:
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB header")
            q=json.loads(p.read(k))
        im=q.get("images",[])
        tr=[m.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0.) for m in q.get("materials",[])]
        if len(q.get("meshes",[]))!=EXPECTED or len(im)<3 or not any(x>.9 for x in tr) or any("bufferView" not in i for i in im):
            raise ValueError("GLB independent parts, clear glass extension and embedded maps required")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("GLB UVs missing")
        d["glb_embedded_images"]=len(im)
    print("H045 QA "+json.dumps(d),flush=True)

def stage(sc,view):
    c=collection("Photo only • dark sage-gray plaster",sc.collection)
    m,_=mat("Photo only • desaturated warm slate",.852,(.111,.145,.141))
    ya,yb=(-38.,-.48) if view not in ("rear","movement") else (94.4,123.2)
    coat_rect(c,"Photo limewash wall",-315.,315.,ya,yb,-306.,304.,m,r=8.1,ed=0.)
    if view=="installed":
        w,_=mat("Photo only • ebonized oak stile",.755,(.171,.112,.078))
        coat_rect(c,"Photo trim to right of mounted barometer",108.,135.,-.43,12.4,-264.,251.,w,r=3.86,ed=0.)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;stage(sc,a.view)
    if a.view=="movement":
        for o in list(sc.objects):
            if o.name==VENT or o.name.startswith("Rear_access_") or o.name=="Oval_true_slotted_hanging_eye_plate":
                bpy.data.objects.remove(o,do_unlink=True)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.transmission_bounces=11
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for d in p.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.81);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.18
    sc.world=bpy.data.worlds.new("Photo only • smokey low ambient light");sc.world.use_nodes=True
    r=sc.world.node_tree.nodes["Background"];r.inputs["Color"].default_value=(.492,.545,.564,1.)
    r.inputs["Strength"].default_value=.31
    for label,loc,w,size,sy,col in (
        ("Off-axis warm brass highlight",(-.149,.123,.126),3.15,.104,.119,(1.,.868,.728)),
        ("Neutral readable face fill",(.161,.098,.064),2.08,.094,.101,(.865,.949,1.)),
        ("Movement grazing light",(-.112,-.105,.089),1.96,.098,.091,(1.,.887,.744)),
        ("Rear plate silver skim",(.101,-.137,.012),1.23,.076,.089,(.902,.958,1.))):
        bpy.ops.object.light_add(type="AREA",location=loc);o=bpy.context.object
        o.name="Photo only • "+label;o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=size;o.data.size_y=sy
        o.data.color=col;aim(o,(0.,.019,0.))
    if a.view=="hero":pos,look,zoom=(.048,.245,.061),(0.,.017,.004),.192
    elif a.view=="dial":pos,look,zoom=(.013,.197,.023),(0.,.023,.001),.161
    elif a.view=="rear":pos,look,zoom=(.059,-.241,.058),(0.,.011,.003),.180
    elif a.view=="movement":pos,look,zoom=(.053,-.154,.019),(0.,.012,-.003),.139
    else:pos,look,zoom=(.067,.362,.092),(.027,.013,.003),.282
    bpy.ops.object.camera_add(location=pos);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.00055;aim(cam,look)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli();{"build":build,"audit":audit,"render":render}[a.action](a)
