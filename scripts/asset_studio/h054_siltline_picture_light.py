"""H054 • Siltline original forward-mounted linear picture light.
Functional examples, not reproductions:
https://www.visualcomfort.com/24-cabinet-maker-s-picture-light-sl2706/
https://www.houseoftroy.com/product/direct-wire-slim-line-led-picture-light-6/
A real backward-aimed optical channel and wall bracket are independently editable.
The framed abstract artwork and the illustrative light wash exist only in photo scenes.
"""
import argparse,json,math,re,struct,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,mat,solid
from h002_boot_jack import blank,close,flat,rounded
from h003_mailbox import coat_rect
from h004_house_number import circle,annulus
from h009_city_stroller import pipe
from h038_loam_room_thermostat import skin

ID="H054"
REFS=("https://www.visualcomfort.com/24-cabinet-maker-s-picture-light-sl2706/",
      "https://www.houseoftroy.com/product/direct-wire-slim-line-led-picture-light-6/")
WALL=0.
Y=176.
Z=32.6
TH=math.radians(31.)
C=math.cos(TH);S=math.sin(TH)
WASH=(0.,-S,-C)
HOUSING="Satin_copper_open_continuous_back_aimed_optical_channel"
BLIND="Long_dark_recessed_room_side_cutoff_louver"
BACK="Wall_fixing_carrier_with_three_actual_through_ports"
LENS="Separately_seated_rear_aimed_frosted_linear_optic"
BOARD="Independent_linear_aluminum_LED_substrate"
DIODES="Thirty_two_discrete_visible_LED_modules"
EXPECTED=31
# Section in (u,v); u points roomwards, v back into housing. Consequently -v
# points down and towards the wall. This single non-convex closed polygon
# has a real downward-facing mouth, not a surface simulated with a texture.
PROFILE=((-12.45,-8.1),(-13.27,-6.63),(-14.41,-2.31),(-14.57,2.51),(-13.48,7.41),
         (-10.18,11.5),(-6.24,14.27),(-.44,16.14),(6.62,16.41),(12.19,14.53),
         (15.37,12.47),(18.02,8.07),(18.93,3.22),(18.64,-3.77),(17.62,-9.78),
         (16.44,-11.2),(15.14,-11.39),(14.06,-10.49),(14.72,-5.23),(15.27,-1.28),
         (14.39,4.19),(12.4,7.84),(8.84,10.19),(4.54,11.34),(-.7,11.29),
         (-6.27,8.85),(-9.38,5.45),(-10.49,1.22),(-10.14,-3.09),(-9.84,-6.73),
         (-10.43,-8.12))

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","lit","optics","mount","profile"),default="hero")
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


def tilt(x,u,v):
    return x,Y+C*u+S*v,Z-S*u+C*v

def local(p):
    x,y,z=p;y-=Y;z-=Z
    return x,C*y-S*z,S*y+C*z

def skin_xz(x,z,d):return x,d,z

def geom(c,n,v,f,uv,m,frame=None):
    if frame is not None:v=[frame(*p) for p in v]
    return solid(n,v,f,uv,m,c,(0.,0.))

def flatpart(c,n,p,a,b,m,frame=None):
    return geom(c,n,*blank(p,flat(a),flat(b)),m,frame)

def polar_x(c,n,x0,x1,y,z,a,b,m):
    # annulus has an actual axial passage, not enclosed front/rear circles.
    return geom(c,n,*annulus(y,z,a,b,x0,x1,n=72),m,lambda u,v,x:(x,u,v))

def rounded_section(c,n,part,stations,m,pose=tilt):
    k=len(part)
    v=[(x,u*sz,v*sz) for x,sz in stations for u,v in part]
    f=[tuple(range(k-1,-1,-1)),tuple(range((len(stations)-1)*k,len(stations)*k))]
    uv=[[(.5+v[q][1]/90.,.5+v[q][2]/90.) for q in p] for p in f]
    for i in range(len(stations)-1):
        a=i*k;b=a+k
        for j in range(k):
            q=(j+1)%k
            f.append((a+j,a+q,b+q,b+j))
            x0=(v[a+j][0]+229.)/458.;x1=(v[b+j][0]+229.)/458.
            uv.append(((x0,j/k),(x0,(j+1)/k),(x1,(j+1)/k),(x1,j/k)))
    o=geom(c,n,v,f,uv,m,pose)
    for p in o.data.polygons:p.use_smooth=p.index>=2
    return o

def shift_profile(p,du,dv):
    return tuple((u+du,v+dv) for u,v in p)

def install(c,m):
    bronze,copper,light,mute,optic,emit,seal=m
    # Narrow main foreplate can be removed separately from its three pierced rear ports.
    holes=((-78.,0.,3.43,3.43,3.43),(0.,0.,13.1,13.1,13.1),(78.,0.,3.43,3.43,3.43))
    for n,a,b,material in ((BACK,.38,2.81,bronze),("Independent_back_isolation_pad",.06,.43,seal)):
        v,f,uv=skin((-105.,-50.,50.,105.),holes,a,b,(-23.8,23.8),steps=20)
        geom(c,n,v,f,uv,material,skin_xz)
    # Closed front shell with robust curved edges and crisp dark gasket seam.
    p=rounded(-105.,105.,-24.4,24.4,9.44)
    flatpart(c,"Satin_copper_removable_wall_cover",p,2.83,12.79,copper,skin_xz)
    flatpart(c,"Two_copper_tone_center_ridges_in_one_mount_lip",
             rounded(-95.87,95.87,-19.72,19.72,8.7),12.64,14.33,copper,skin_xz)
    for x,n in ((-78.,"L"),(78.,"R")):
        flatpart(c,n+"_real_recessed_installation_screw_shank",circle(x,0.,3.01,54),.10,7.65,light,skin_xz)
        flatpart(c,n+"_independent_cover_retaining_screw_head",circle(x,0.,4.16,54),14.09,15.51,bronze,skin_xz)
        flatpart(c,n+"_retainer_drive_slot_inset",
                 rounded(x-2.44,x+2.44,-.42,.42,.23),15.42,15.65,seal,skin_xz)
    for x,n in ((-91.,"L"),(91.,"R")):
        b=((-0.,9.6,.02),(0.,21.4,.03),(0.,44.11,2.61),(0.,62.8,7.89),
           (0.,86.77,17.12),(0.,111.84,27.16),(0.,133.41,31.88),(0.,151.28,32.58),
           (0.,168.16,32.6))
        p=tuple((x+a,y,z) for a,y,z in b)
        pipe(c,n+"_continuously_bent_satin_copper_support",p,5.49,copper,False)
        p=tuple((x,y,z) for y,z in ((10.85,0.),(17.26,0.),(22.43,.22)))
        pipe(c,n+"_wall_spacer_support_boot",p,8.43,bronze,False)
        polar_x(c,n+"_real_hollow_vertical_tilt_knuckle",x-7.9,x+7.9,Y,Z,9.73,4.37,bronze)
        p=circle(Y,Z,4.23,72)
        flatpart(c,n+"_physical_tilt_axis_pin",p,x-7.62,x+7.62,light,lambda u,v,w:(w,u,v))
        p=circle(Y,Z,5.73,64)
        side=-1. if x<0. else 1.
        a,b=sorted((x+side*7.32,x+side*9.14))
        flatpart(c,n+"_end_witness_for_adjustment_pin",p,a,b,light,lambda u,v,w:(w,u,v))

def head(c,m):
    bronze,copper,light,mute,optic,emit,seal=m
    rounded_section(c,HOUSING,PROFILE,((-210.5,.91),(-208.8,.985),(-203.83,1.),
        (-175.,1.),(175.,1.),(203.83,1.),(208.8,.985),(210.5,.91)),copper)
    # Short, physically touching bearing webs on the wall-facing extrusion edge.
    bridge=((-14.83,-5.1),(-13.99,-6.48),(-11.31,-6.81),(-9.03,-4.91),
            (-8.81,-1.83),(-8.81,3.34),(-10.22,5.81),(-12.72,7.21),(-14.48,6.58),(-15.3,3.49))
    for x,n in ((-91.,"L"),(91.,"R")):
        rounded_section(c,n+"_true_extending_bearing_web_of_the_head",bridge,
                        ((x-7.81,.92),(x-7.12,1.),(x+7.12,1.),(x+7.81,.92)),bronze)
    # Well-cut room-side baffle at named distance from lens surface.
    lip=((12.68,-2.3),(14.48,-2.75),(14.44,-7.04),(13.93,-11.29),
         (12.88,-11.9),(11.77,-11.11),(12.5,-6.97))
    rounded_section(c,BLIND,lip,((-202.9,.986),(-201.6,1.),(201.6,1.),(202.9,.986)),bronze)
    optics=((-8.61,-3.89),(-8.18,-4.63),(-3.5,-5.09),(0.,-5.2),(3.32,-5.14),
            (8.92,-4.71),(9.61,-4.19),(9.61,-2.35),(8.3,-1.74),(-7.95,-1.74),(-8.61,-2.22))
    rounded_section(c,LENS,optics,((-199.3,.96),(-196.16,1.),(196.16,1.),(199.3,.96)),optic)
    board=((-8.85,4.84),(9.1,4.84),(9.68,5.32),(9.27,6.75),(-8.67,6.75),(-9.07,6.07))
    rounded_section(c,BOARD,board,((-203.01,.94),(-200.86,1.),(200.86,1.),(203.01,.94)),light)
    b1=((-10.38,-2.23),(-8.31,-2.29),(-8.21,-.66),(-8.75,.15),(-10.41,.12))
    rounded_section(c,"Actual_inner_wall_side_optic_slot_guide",b1,((-202.5,.92),(-200.,1.),(200.,1.),(202.5,.92)),bronze)
    b2=((9.21,-2.42),(13.07,-2.23),(13.13,.11),(9.95,.19),(9.19,-.71))
    rounded_section(c,"Actual_inner_room_side_optic_slot_guide",b2,((-202.5,.92),(-200.,1.),(200.,1.),(202.5,.92)),bronze)
    for side,n in ((-1.,"L"),(1.,"R")):
        cap=tuple(q for q in PROFILE[:17])+((-11.32,-10.64),)
        a=tuple(sorted((side*x,s) for x,s in ((209.98,.918),(211.2,.925),(214.15,.89),(216.1,.79),(217.38,.66))))
        rounded_section(c,n+"_separate_curved_copper_end_cap",cap,a,copper)
    vertices=[];faces=[];uv=[]
    for i in range(32):
        x=-187.55+i*12.10
        v,f,u=blank(rounded(x-1.92,x+1.92,.05,3.54,.48),flat(4.08),flat(5.03))
        k=len(vertices);vertices.extend(v);faces.extend(tuple(k+j for j in q) for q in f);uv.extend(u)
    geom(c,DIODES,vertices,faces,uv,emit,tilt)

def materials():
    bronze=mat("H054 soft black coffee bronze cutoff and base",.441,(.113,.066,.046),.72)[0]
    copper=mat("H054 brushed rose-bronze warm copper housing",.418,(.389,.226,.146),.77)[0]
    light=mat("H054 satin dark champagne hardware",.429,(.432,.337,.213),.70)[0]
    mute=mat("H054 matte smokey secondary shade",.661,(.093,.092,.078),.08)[0]
    optic,b=mat("H054 gentle neutral satin acrylic of recessed optic",.176,(.929,.917,.879))
    b.inputs["Transmission Weight"].default_value=.91;b.inputs["IOR"].default_value=1.471
    emit,b=mat("H054 amber-white emitter packages dormant",.357,(.691,.485,.275))
    b.inputs["Emission Color"].default_value=(1.,.812,.562,1.)
    seal=mat("H054 blue charcoal insulating gasket",.735,(.061,.07,.071))[0]
    return bronze,copper,light,mute,optic,emit,seal

def product(c,m):
    install(collection("01 • Pierced wall carrier and actual axial pivots",c),m)
    head(collection("02 • 31-degree back-aimed light slot, body and optic",c),m)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H054 Siltline • copper linear picture light",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original wall picture light asset; 31 degree aim relative to vertical plane. Gallery prop and illumination demonstration are separate."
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
        raise ValueError(f"{len(obs)} part count vs {EXPECTED}; only the lamp belongs to this asset")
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
            ec=len(bm.verts)-len(bm.edges)+len(bm.faces)
            if n in {BACK,"Independent_back_isolation_pad"} and ec!=-4:raise ValueError("three real rear ports")
            if n.endswith("tilt_knuckle") and ec!=0:raise ValueError("true hinge pin bore")
            if n==DIODES and ec!=64:raise ValueError("32 real light source packages")
            rows.append((n,raw,bad,round(vol,14)))
        finally:bm.free()
    for x in (-78.,0.,78.):
        if cast(obs[BACK],(x+.12,-2.,.18),(0.,1.,0.),8.) is not None:
            raise ValueError("backplate fastener/wiring cut obstructed")
    travel=(0.,S,C)
    for x in (-164.51,-29.31,30.18,166.54):
        # Ray starts at local v = -19. The inner roof at +11.295 is
        # 30.295 mm away in the unit optical direction; a 30 mm cap misses it.
        b=cast(obs[HOUSING],tilt(x,0.,-19.),travel,33.)
        q=cast(obs[LENS],tilt(x,0.,-19.),travel,24.)
        if b is None:raise ValueError("cannot reach actual interior shade roof through aperture")
        if q is None:raise ValueError("cannot reach the separate optical surface")
        close(local(b)[2],11.295,.08,"housing must not block gallery-side opening")
        close(local(q)[2],-5.2,.05,"actual underslung linear optic exterior")
    p=cast(obs[BLIND],tilt(.05,21.4,-8.7),(0.,-C,S))
    if p is None:raise ValueError("room-facing glare path not blocked by real louver")
    verts=[obs[LENS].matrix_world@v.co for v in obs[LENS].data.vertices]
    wallplane=.021
    dz=[q.z+(wallplane-q.y)*C/S for q in verts if abs(q.x)<.200]
    if not dz or not -.252<sum(dz)/len(dz)<-.210:
        raise ValueError("rear-directed axis misses art's upper-third target")
    return {"format":label,"passed":True,"parts":rows,"cutoff_louver_is_real":True,
            "beam_back_from_vertical_deg":round(math.degrees(TH),2),
            "ray_on_art_plane_z_mm":round(1000.*sum(dz)/len(dz),2),"light_output_not_rated":True}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB")
            q=json.loads(p.read(k))
        mats=q.get("materials",[])
        trs=[m.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0.) for m in mats]
        if sum(x>.9 for x in trs)!=1 or len(q.get("meshes",[]))!=EXPECTED:
            raise ValueError("GLB requires actual optical material and all lamp components")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("GLB UV required")
        if "KHR_lights_punctual" in q.get("extensionsUsed",[]):raise ValueError("gallery lighting must remain photo-only")
        d["glb_real_lens_and_no_photo_emitters"]=True
    print("H054 QA "+json.dumps(d),flush=True)

def artwork(c):
    wood,_=mat("Photo only • dark walnut frame",.55,(.145,.085,.049),.06)
    inner,_=mat("Photo only • lighter walnut inward step",.589,(.223,.146,.085))
    paper,_=mat("Photo only • dusk oyster cotton sheet",.861,(.39,.337,.259))
    sea,_=mat("Photo only • ink storm green",.825,(.112,.221,.208))
    blue,_=mat("Photo only • weathered slate blue",.826,(.184,.268,.284))
    ochre,_=mat("Photo only • rose-earth river cut",.836,(.489,.228,.154))
    sun,_=mat("Photo only • dusty apricot high sun",.86,(.732,.436,.273))
    light,_=mat("Photo only • mineral beige dune",.855,(.552,.445,.339))
    def xz(n,p,a,b,m):
        return flatpart(c,"Photo only "+n,p,a,b,m,skin_xz)
    for n,p in (
        ("upper walnut frame",((-321.,-105.),(321.,-105.),(306.,-122.),(-306.,-122.))),
        ("lower walnut frame",((-321.,-666.),(-306.,-649.),(306.,-649.),(321.,-666.))),
        ("left walnut frame",((-321.,-666.),(-321.,-105.),(-306.,-122.),(-306.,-649.))),
        ("right walnut frame",((321.,-666.),(306.,-649.),(306.,-122.),(321.,-105.)))):
        xz(n,p,1.1,24.6,wood)
    for name,p in (
        ("frame upper reveal",((-306.,-122.),(306.,-122.),(300.,-129.),(-300.,-129.))),
        ("frame lower reveal",((-306.,-649.),(-300.,-642.),(300.,-642.),(306.,-649.))),
        ("frame left reveal",((-306.,-649.),(-306.,-122.),(-300.,-129.),(-300.,-642.))),
        ("frame right reveal",((306.,-649.),(300.,-642.),(300.,-129.),(306.,-122.)))):
        xz(name,p,12.3,22.1,inner)
    xz("original abstract cotton base sheet",rounded(-300.1,300.1,-642.1,-128.9,1.9),1.9,20.61,paper)
    xz("original sun disc",circle(-129.,-252.,67.,96),20.55,20.81,sun)
    xz("original dusty field",
       ((-298.1,-588.),(-298.3,-350.),(-253.3,-320.5),(-216.13,-309.2),
        (-183.4,-315.4),(-144.71,-337.2),(-104.67,-374.5),(-23.38,-409.1),
        (68.37,-380.94),(136.63,-318.8),(196.3,-287.63),(243.95,-295.71),
        (298.19,-332.23),(298.1,-589.)),20.54,20.88,light)
    xz("original terracotta ridge cut",
       ((-298.1,-574.),(-298.1,-441.11),(-238.89,-415.44),(-193.1,-404.33),
        (-122.61,-414.21),(-81.73,-430.09),(-23.06,-460.07),(39.56,-467.77),
        (79.91,-448.70),(124.85,-410.12),(194.11,-372.9),(242.96,-365.33),
        (298.18,-392.86),(298.13,-578.)),20.55,20.92,ochre)
    xz("original blue ridge cut",
       ((-298.1,-619.),(-298.1,-513.05),(-248.59,-498.89),(-187.19,-481.39),(-145.12,-478.12),
        (-86.91,-464.31),(-48.66,-465.11),(3.1,-480.23),(53.53,-493.40),(88.27,-493.20),
        (136.19,-471.11),(203.12,-448.5),(264.67,-444.43),(298.1,-455.72),(298.1,-619.)),20.57,20.97,blue)
    xz("original blue-green foreshore",
       ((-298.1,-640.0),(-298.1,-569.91),(-243.86,-553.24),(-204.88,-549.65),(-139.66,-553.05),
        (-94.93,-572.37),(-40.23,-584.47),(21.14,-581.94),(80.55,-552.1),
        (128.45,-536.19),(198.77,-530.63),(250.06,-541.71),(298.1,-558.92),(298.1,-640.0)),20.66,21.01,sea)

def stage(sc,view):
    c=collection("Photo only • gallery wall and original artwork",sc.collection)
    dark,_=mat("Photo only • smoked sage limewash",.858,(.122,.169,.154))
    y0,y1=(428.,451.) if view=="mount" else (-24.,-.06)
    coat_rect(c,"Photo only uninterrupted gallery wall",-1200.,1200.,y0,y1,-1390.,1000.,dark,r=6.8,ed=0.)
    if view=="lit":artwork(c)

def lighting_face():
    p=tilt(0.,.14,-12.3)
    p=tuple(.001*x for x in p)
    d=tuple(p[i]+WASH[i] for i in range(3))
    bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • rear-directed 31-degree art wash"
    o.data.energy=11.1;o.data.shape="RECTANGLE";o.data.size=.375;o.data.size_y=.014
    o.data.spread=math.radians(91.);o.data.color=(1.,.87,.745);aim(o,d)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    if a.view=="mount":
        for o in list(sc.objects):
            if o.name.startswith(("Satin_copper_removable_wall_cover","Two_copper_tone_center_ridges","L_independent_cover_",
                "R_independent_cover_","L_retainer_","R_retainer_")):
                bpy.data.objects.remove(o,do_unlink=True)
    stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=12;sc.cycles.transmission_bounces=9
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    if a.view=="lit":
        lighting_face()
        diode=bpy.data.materials.get("H054 amber-white emitter packages dormant")
        if diode is not None:
            bs=diode.node_tree.nodes.get("Principled BSDF");bs.inputs["Emission Strength"].default_value=.67
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(1.10 if a.view=="lit" else .79))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.15
    sc.world=bpy.data.worlds.new("Photo only • dim soft slate room");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.472,.551,.569,1.)
    bg.inputs["Strength"].default_value=.22 if a.view=="lit" else .33
    sign=-1. if a.view=="mount" else 1.
    for label,p,w,ws,hs,col,look in (
        ("Raking copper strip",(-.254,sign*.336,.293),11.33,.101,.27,(1.,.865,.723),(0.,.076,.025)),
        ("Cool opposite rim",(.281,sign*.247,.177),5.87,.099,.176,(.808,.904,1.),(.013,.080,.026)),
        ("Optic reading bounce",(-.113,.145,-.148),4.46,.137,.091,(.946,.938,.886),(0.,.166,.026)),
        ("Soft room bounce",(.112,.399,-.603),5.21,.298,.362,(.91,.951,1.),(0.,.02,-.447))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+label
        o.data.energy=w*(.57 if a.view=="lit" else 1.);o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    if a.view=="mount":pos,look,zoom=(.125,-.293,.123),(.019,.042,.008),.304
    elif a.view=="optics":pos,look,zoom=(.109,.058,-.274),(.031,.166,.035),.455
    elif a.view=="profile":pos,look,zoom=(.553,.255,.151),(.035,.086,.034),.337
    elif a.view=="lit":pos,look,zoom=(.141,.921,-.174),(0.,.055,-.301),.787
    else:pos,look,zoom=(.238,.647,.243),(.003,.092,.022),.563
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
