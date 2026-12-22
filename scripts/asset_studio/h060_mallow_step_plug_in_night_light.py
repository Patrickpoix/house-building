"""H060 • Mallow Step original ambient-sensing plug-in night light.
Functional precedent (not product replicas, wiring design, or a safety rating):
https://byjasco.com/products/ge-led-light-sensing-night-light-2-pack-amber
https://enbrightenme.com/products/ge-enbrighten-motion-select-led-night-light-brushed-nickel
This passive 3D asset shows a separate ambient cell, two appearance-only blades,
a downward low-glare view path, and optional scene-only wall and light demonstrations.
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
from h038_loam_room_thermostat import skin

ID="H060"
REFS=("https://byjasco.com/products/ge-led-light-sensing-night-light-2-pack-amber",
      "https://enbrightenme.com/products/ge-enbrighten-motion-select-led-night-light-brushed-nickel")
BACK="Plug_base_with_two_real_separate_blade_passages"
FRONT="Warm_ivory_front_shield_with_actual_ambient_sensor_aperture"
LENS="Frosted_lower_window_within_real_downward_cutoff"
LOUVER="Real_inset_room_side_cutoff_and_cavity_surround"
BROW="Satin_bronze_graduated_optical_sensor_bezel"
CELL="Independent_recessed_black_ambient_light_detector"
EYE="Protective_independent_smoke_amber_sensor_window"
Y0=11.8
Z0=-15.3
T=math.radians(17.5)
C=math.cos(T);S=math.sin(T)
BEAM=(0.,S,-C)
SENSOR=(1.5,11.8)
PINZ=3.12
PIN_X=(-6.35,6.35)
CENTER_UP=41.8
EXPECTED=25
PROFILE=((-25.19,-18.32),(-27.3,-14.13),(-28.31,-8.05),(-28.19,9.17),(-27.33,15.87),
         (-24.26,21.14),(-20.14,23.28),(-14.69,23.95),(15.52,23.95),(21.62,22.78),
         (25.36,20.07),(27.38,16.18),(28.36,9.87),(28.36,-8.53),(27.36,-14.34),
         (25.31,-18.91),(21.38,-19.32),(21.12,-16.18),(23.57,-13.65),(24.32,-8.22),
         (24.51,9.08),(23.59,14.88),(21.15,18.23),(17.31,19.66),(-17.13,19.66),
         (-20.98,18.54),(-23.47,14.96),(-24.21,9.57),(-24.16,-8.09),(-23.59,-13.5),
         (-21.21,-16.54),(-21.72,-19.45))

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","day","night","sensor","optic","pins"),default="hero")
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

def opt(x,v,w):return x,Y0+C*v+S*w,Z0+S*v-C*w

def local(p):
    x,y,z=p; y-=Y0;z-=Z0
    return x,C*y+S*z,S*y-C*z

def geom(c,n,v,f,uv,m,frame=None):
    return solid(n,v if frame is None else [frame(*p) for p in v],f,uv,m,c,(0.,0.))

def flatpart(c,n,p,a,b,m,frame=None):
    return geom(c,n,*blank(p,flat(a),flat(b)),m,frame)

def rr(c,n,x,y,w,h,r,a,b,m,frame=None):
    return flatpart(c,n,rounded(x-w,x+w,y-h,y+h,r),a,b,m,frame)

def cap(c,n,x,z,a,b,ro,ri,m):
    q=(annulus(x,z,ro,ri,a,b,n=72) if ri>0. else blank(circle(x,z,ro,72),flat(a),flat(b)))
    return geom(c,n,*q,m,xz)

def frame_ring(c,n,rows,m,frame=None):
    v=[]
    for w,h,r,z,x,y in rows:
        v.extend((p,q,z) for p,q in rounded(x-w,x+w,y-h,y+h,r))
    k=len(v)//len(rows);f=[];uv=[]
    for j in range(len(rows)):
        a=j*k;b=(j+1)%len(rows)*k
        for i in range(k):
            q=(i+1)%k
            f.append((a+i,a+q,b+q,b+i))
            uv.append(((i/k,j/len(rows)),((i+1)/k,j/len(rows)),((i+1)/k,(j+1)/len(rows)),(i/k,(j+1)/len(rows))))
    o=geom(c,n,v,f,uv,m,frame)
    for p in o.data.polygons:p.use_smooth=True
    return o

def materials():
    sand=mat("H060 gently warm ivory glaze face",.53,(.435,.363,.255),.075)[0]
    surround=mat("H060 muted bronze olive housing ring",.506,(.187,.211,.135),.20)[0]
    shade=mat("H060 deep grey-olive housing and genuine cutoff",.616,(.082,.091,.064),.20)[0]
    brass=mat("H060 satin cedar copper acoustic trim",.424,(.345,.208,.119),.63)[0]
    blade=mat("H060 pale muted steel plug-blade appearance",.394,(.451,.417,.336),.71)[0]
    sensor,b=mat("H060 smoked amber protective sensor coating",.123,(.538,.303,.136))
    b.inputs["Transmission Weight"].default_value=.93;b.inputs["IOR"].default_value=1.486
    lens,b=mat("H060 satin cream polycarbonate lower light guide",.194,(.907,.805,.634))
    b.inputs["Transmission Weight"].default_value=.76;b.inputs["IOR"].default_value=1.474
    emit,b=mat("H060 inactive warm LED board emitters",.423,(.638,.481,.247))
    b.inputs["Emission Color"].default_value=(1.,.749,.451,1.)
    return sand,surround,shade,brass,blade,sensor,lens,emit

def shell_parts(c,m):
    sand,surround,shade,brass,blade,sensor,lens,emit=m
    flatpart(c,"Continuous_U_rim_with_genuinely_open_lower_underside",PROFILE,3.31,17.01,surround,xz)
    frame_ring(c,"Independent_rose_bronze_face_gasket_seam",
          ((27.45,22.83,8.12,15.87,0.,.36),(27.75,23.07,8.22,16.39,0.,.36),
           (27.48,22.85,8.15,17.93,0.,.35),(25.9,21.52,7.66,18.37,0.,.33),
           (24.46,20.11,7.07,18.37,0.,.33),(24.77,20.35,7.19,16.19,0.,.33)),
          brass,xz)
    # Light exits downwards: the front face is opaque except for a real sensor port.
    x,z=SENSOR
    geom(c,FRONT,*skin((-26.33,26.33),((x,z,3.33,3.33,3.33),),17.53,21.28,
            (-22.04,22.04),steps=22),sand,xz)
    rr(c,"Recessed_matte_lower_anti_glare_lip_cap",0.,-19.99,22.18,2.18,1.49,18.41,22.07,sand,xz)
    rr(c,"Tiny_embedded_lower_trim_bar",0.,-18.87,9.45,.46,.27,21.16,21.65,brass,xz)
    holes=tuple((x,PINZ,.92,3.26,.67) for x in PIN_X)
    geom(c,BACK,*skin((-24.83,0.,24.83),holes,.59,4.66,(-20.73,20.73),steps=19),shade,xz)
    rr(c,"Rear_molded_peripheral_grip_band",0.,-17.54,17.82,2.36,1.57,1.51,4.82,surround,xz)
    for x,n in zip(PIN_X,("L","R"),strict=True):
        rr(c,n+"_separate_appearance_only_blade",x,PINZ,.657,2.98,.216,-14.53,-.81,blade,xz)
        rr(c,n+"_plug_blade_end_deep_insulating_neck",x,PINZ,.665,3.011,.233,-1.3,5.96,shade,xz)
    for x,n in ((-19.07,"L"),(19.07,"R")):
        cap(c,n+"_subflush_rear_enclosure_fastening_head",x,13.45,.37,1.16,1.91,0.,brass)

def optic(c,m):
    sand,surround,shade,brass,blade,sensor,lens,emit=m
    frame_ring(c,LOUVER,
          ((22.93,6.27,3.06,3.57,0.,.18),(22.93,6.29,3.09,6.42,0.,.18),
           (22.47,6.02,2.83,7.84,0.,.2),(21.71,5.42,2.4,8.38,0.,.29),
           (19.41,4.21,1.71,8.38,0.,.35),(18.76,3.76,1.52,7.44,0.,.43),
           (18.14,3.46,1.39,6.12,0.,.43),(17.91,3.35,1.35,4.86,0.,.39),
           (17.91,3.34,1.34,3.37,0.,.33),(20.95,5.13,2.01,3.29,0.,.23)),shade,opt)
    rr(c,LENS,0.,.34,18.47,3.57,1.75,2.12,4.28,lens,opt)
    rr(c,"Broad_mineral_polycarbonate_guide_reflector",0.,.35,19.77,4.8,2.11,-1.51,.87,sand,opt)
    rr(c,"Actual_separate_COB_board_installed_above_diffuser",0.,.31,17.26,3.62,1.37,-3.77,-1.39,brass,opt)
    for i,x in enumerate((-12.,-6.,0.,6.,12.)):
        rr(c,"Independent_warm_LED_package_"+str(i+1),x,.35,1.78,1.14,.58,-1.54,-.86,emit,opt)
    x,z=SENSOR
    cap(c,BROW,x,z,19.92,21.59,4.92,3.16,brass)
    cap(c,EYE,x,z,19.83,20.92,3.19,0.,sensor)
    cap(c,CELL,x,z,17.0,18.32,2.04,0.,shade)

def product(c,m):
    shell_parts(collection("01 • Independent two-blade plug and molded face",c),m)
    optic(collection("02 • Real glare cutoff, downward optic and ambient cell",c),m)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H060 Mallow Step • ambient sensing night light",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original appearance-only blade lamp with ambient eye. No internal wiring, certified dimensions or rated electrical properties."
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
        raise ValueError(f"{len(obs)} vs {EXPECTED} parts; the wall plate and lights belong to photos only")
    rows=[]
    ts=(FRONT,BROW,LOUVER,"Independent_rose_bronze_face_gasket_seam")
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
            if n in ts and e!=0:raise ValueError(n+": genuine open topology expected")
            if n==BACK and e!=-2:raise ValueError("two genuine blade penetrations expected")
            rows.append((n,raw,bad,round(vol,14)))
        finally:bm.free()
    x,z=SENSOR
    p=(x+.12,30.,z+.14)
    if cast(obs[FRONT],p,(0.,-1.,0.),16.) is not None:
        raise ValueError("opaque front covers the ambient cell")
    if cast(obs[BROW],p,(0.,-1.,0.),16.) is not None:
        raise ValueError("true ambient bezel must be open")
    for n,y in ((EYE,20.92),(CELL,18.32)):
        q=cast(obs[n],p,(0.,-1.,0.),18.)
        if q is None:raise ValueError("separate sensor optical layer missing")
        close(q[1],y,.035,"real recessed sensor depth")
    dr=tuple(-a for a in BEAM)
    for x in (-11.2,.2,11.2):
        p=opt(x,.34,12.8)
        if cast(obs[LOUVER],p,dr,14.2) is not None:
            raise ValueError("lower optical tunnel blocked")
        lin=cast(obs[LENS],p,dr,13.1)
        if lin is None:raise ValueError("physical recessed lower optic missing")
        close(local(lin)[2],4.28,.041,"actual aperture to diffuser recess")
    lip=cast(obs[LOUVER],opt(.12,4.88,12.6),dr,14.)
    if lip is None:raise ValueError("true forward optical cutoff lip")
    close(local(lip)[2],8.38,.055,"actual physical glare guard")
    p=opt(0.,.34,4.24)
    q=cast(obs[FRONT],(p[0],31.,p[2]),(0.,-1.,0.),23.)
    if q is None or q[1]<20.8:raise ValueError("horizontal view to source not actually shielded")
    coords=[]
    for x,n in zip(PIN_X,("L","R"),strict=True):
        w=(x+.11,-19.,PINZ+.16)
        if cast(obs[BACK],w,(0.,1.,0.),26.) is not None:
            raise ValueError("plug base visual clearance not real")
        q=cast(obs[n+"_separate_appearance_only_blade"],w,(0.,1.,0.),23.)
        if q is None:raise ValueError("physical plug blade missing")
        close(q[1],-14.53,.04,"separate visible plug blade front")
        coords.append(q[0]-.11)
    zmax=1000.*max((o.matrix_world@v.co).z for o in obs.values() for v in o.data.vertices)
    if CENTER_UP-3.3-zmax<12.:
        raise ValueError("illustrative second upper socket must remain unblocked")
    return {"format":label,"passed":True,"parts":rows,"independent_sensor_and_downward_optic":True,
            "frosted_optic_recess_mm":4.10,"plug_blades_center_distance_mm":round(coords[1]-coords[0],3),
            "second_upper_outlet_geometric_clearance_mm":round(CENTER_UP-3.3-zmax,3)}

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
        if sum(x>.72 for x in trs)!=2 or len(q.get("meshes",[]))!=EXPECTED:
            raise ValueError("GLB needs two separately represented optical surfaces and full parts")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("GLB UV required")
        if "KHR_lights_punctual" in q.get("extensionsUsed",[]):raise ValueError("photo light must not enter mesh delivery")
        d["glb_two_optical_windows"]=True
    print("H060 QA "+json.dumps(d),flush=True)

def outlet(c):
    # Photo plate makes mechanics visible, not a supported socket product or design.
    ivory,_=mat("Photo only aged pale warm outlet surround",.548,(.305,.292,.232))
    dark,_=mat("Photo only shadow inside wall plug slots",.825,(.068,.073,.057))
    metal,_=mat("Photo only faded warm plate fastening head",.444,(.327,.269,.169),.59)
    holes=[(z,x,3.26,.96,.65) for z in (PINZ,CENTER_UP) for x in PIN_X]
    # Positive plate is divided into left/right geometry only for the constructive
    # four holes; held in a scene wall aperture, *not* a file asset.
    for x,k in ((-1.,"L"),(1.,"R")):
        h=tuple((z,u-x*9.19,w,v,r) for z,u,w,v,r in holes if u*x>0.)
        a=skin((-23.21,22.5,67.8),h,-1.01,.48,(-9.19,9.19),steps=17)
        geom(c,"Photo only actual separate two-slot wall module half "+k,*a,ivory,
             lambda z,u,y:(u+x*9.19,y,z))
    for j,z in enumerate((PINZ,CENTER_UP)):
        for i,x in enumerate(PIN_X):
            rr(c,f"Photo only independent shadowed cavity behind blade footprint {j}-{i}",x,z,
               1.01,3.26,.62,-17.87,-16.11,dark,xz)
    frame_ring(c,"Photo only warm home wall plate border",(
        (34.42,56.17,6.69,-1.33,0.,22.18),(34.64,56.59,6.88,-.76,0.,22.18),
        (34.15,56.21,6.26,.47,0.,22.18),(30.17,53.06,5.34,.61,0.,22.18),
        (17.82,46.12,4.36,.56,0.,22.18),(17.65,45.71,4.34,-1.31,0.,22.18)),
        ivory,xz)
    for z,n in ((-27.75,"lower"),(72.53,"upper")):
        cap(c,"Photo only "+n+" wall plate fitting",0.,z,-.10,.83,2.31,0.,metal)

def stage(sc,view):
    c=collection("Photo only • muted near-floor installation",sc.collection)
    wall,_=mat("Photo only deep dusty green plaster",.853,(.105,.164,.146))
    floor,_=mat("Photo only charcoal warm fine wood floor",.791,(.174,.142,.114))
    skirting,_=mat("Photo only olive wooden skirting board",.771,(.146,.182,.135))
    if view in ("day","night"):
        # Gap in wall avoids filling the visual reference outlet pin recesses.
        coat_rect(c,"Photo only outer plaster left",-510.,-31.3,-31.,-.06,-171.,476.,wall,r=5.5,ed=0.)
        coat_rect(c,"Photo only outer plaster right",31.3,520.,-31.,-.06,-171.,476.,wall,r=5.5,ed=0.)
        coat_rect(c,"Photo only outer plaster above",-46.,46.,-31.,-.06,76.9,476.,wall,r=5.5,ed=0.)
        coat_rect(c,"Photo only outer plaster below",-45.,45.,-31.,-.06,-170.,-28.5,wall,r=5.5,ed=0.)
        coat_rect(c,"Photo only dark low skirting",-511.,519.,-2.1,9.94,-167.,-105.,skirting,r=4.8,ed=0.)
        coat_rect(c,"Photo only floor wash witness",-588.,588.,-58.,574.,-186.,-166.8,floor,r=8.7,ed=0.)
        outlet(c)
    else:
        a,b=(45.,54.) if view=="pins" else (-119.,-109.5)
        coat_rect(c,"Photo only muted mineral backdrop",-340.,340.,a,b,-290.,372.,wall,r=4.5,ed=0.)

def night_bounce():
    p=opt(0.,.32,8.61)
    s=tuple(x*.001 for x in p)
    bpy.ops.object.light_add(type="SPOT",location=s);o=bpy.context.object
    o.name="Photo only warm light softly falling to floor"
    o.data.energy=.294;o.data.color=(1.,.759,.476);o.data.shadow_soft_size=.008
    o.data.spot_size=math.radians(66.);o.data.spot_blend=.79
    aim(o,tuple(s[i]+BEAM[i] for i in range(3)))
    m=bpy.data.materials.get("H060 satin cream polycarbonate lower light guide")
    if m:
        b=m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Emission Color"].default_value=(1.,.705,.396,1.);b.inputs["Emission Strength"].default_value=.67

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=12;sc.cycles.transmission_bounces=9
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    if a.view=="night":night_bounce()
    ratio=1.13 if a.view in ("day","night") else .87
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*ratio)
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.08
    sc.world=bpy.data.worlds.new("Photo only • quietly dimmed green living space");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.443,.527,.591,1.)
    bg.inputs["Strength"].default_value=.094 if a.view=="night" else .30
    f0=.37 if a.view=="night" else 1.
    for label,p,w,ws,hs,col,look in (
        ("Raked copper and face key",(-.083,.149,.109),2.81,.072,.096,(1.,.861,.729),(0.,.014,-.005)),
        ("Precise cool curved front reflection",(.058,.069,.052),.776,.031,.045,(.812,.915,1.),(.001,.013,.012)),
        ("Separate rear plug prong rim",(-.049,-.086,.068),1.26,.044,.079,(1.,.917,.791),(.0,-.003,.005)),
        ("Control strip faint blue floor bounce",(.123,.186,-.102),.61,.075,.076,(.823,.907,1.),(0.,.025,-.111))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+label
        o.data.energy=w*f0;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    if a.view in ("day","night"):pos,look,zoom=(.083,.302,-.055),(0.,.012,-.056),.256
    elif a.view=="sensor":pos,look,zoom=(.022,.143,.044),(.001,.014,.009),.062
    elif a.view=="optic":pos,look,zoom=(.025,.091,-.117),(.001,.013,-.016),.071
    elif a.view=="pins":pos,look,zoom=(-.053,-.116,.043),(.0,-.001,.004),.088
    else:pos,look,zoom=(.059,.153,.066),(0.,.008,.001),.088
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
