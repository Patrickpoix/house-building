"""H059 • Burnt Oat Rail original three-spot home ceiling-track family.
Functional references only; not a manufacturer's replica or electrical schematic:
https://www.erco.com/en/products/indoor/spotlights-for-track/parscan-1473/
https://juno.acuitybrands.com/products/detail/656604/juno/r600l-trac-head/trac-litest-integral-led-cone-trac-head
Mechanical visualization with optional in-memory alternate pose, open bottom rail,
independently editable yaw joint, true tilt pins, and genuinely recessed optics.
Photo lighting is application illustration, not actual wiring or a rated beam map.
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

ID="H059"
REFS=("https://www.erco.com/en/products/indoor/spotlights-for-track/parscan-1473/",
      "https://juno.acuitybrands.com/products/detail/656604/juno/r600l-trac-head/trac-litest-integral-led-cone-trac-head")
RAIL="Continuous_open_bottom_mechanical_ceiling_rail"
PIVZ=-88.4
HEADS=((-509.,22.,49.,"L"),(-68.,-9.,36.,"C"),(514.,-24.,45.,"R"))
ALT=(83.,35.,54.,"C")
EXPECTED=68
PROFILE=((-21.43,-1.91),(-21.2,-.61),(-19.77,.04),(17.93,.04),(20.64,-.71),(22.09,-2.17),
         (22.47,-20.56),(21.52,-22.86),(19.77,-23.64),(9.02,-23.64),(7.78,-22.56),
         (7.78,-20.29),(18.33,-20.29),(18.56,-4.01),(-17.98,-4.01),(-17.82,-19.29),
         (-8.78,-19.29),(-7.69,-20.52),(-7.69,-23.64),(-17.83,-23.64),(-20.23,-22.72),(-21.37,-20.43))
BODY=((5.74,23.48),(14.38,23.27),(21.84,21.65),(24.35,18.52),(25.61,14.23),
      (26.19,-35.7),(26.39,-48.58),(25.91,-51.54),(24.74,-53.23),(23.47,-53.58),
      (21.46,-53.58),(20.21,-51.93),(20.18,-46.37),(20.08,-40.84),(19.93,-37.83),
      (18.23,-34.91),(16.74,-28.17),(15.82,-9.03),(13.82,8.78),(10.33,14.64),(5.15,16.36))
GL=((3.18,-46.72),(9.43,-46.64),(17.0,-46.36),(19.32,-46.19),(20.41,-45.61),
    (20.42,-44.46),(19.81,-43.43),(15.29,-42.59),(10.63,-41.83),(2.98,-41.41))

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","room","channel","pivot","moved","lens"),default="hero")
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
def yz(y,z,d):return d,y,z

def geom(c,n,v,f,uv,m,frame=None):
    return solid(n,v if frame is None else [frame(*q) for q in v],f,uv,m,c,(0.,0.))

def flatpart(c,n,p,a,b,m,frame=None):
    return geom(c,n,*blank(p,flat(a),flat(b)),m,frame)

def rr(c,n,x,y,w,h,r,a,b,m,frame=None):
    return flatpart(c,n,rounded(x-w,x+w,y-h,y+h,r),a,b,m,frame)

def cylindrical(c,n,xy,a,b,ro,ri,m,frame=None):
    if ri>0.:return geom(c,n,*annulus(*xy,ro,ri,a,b,n=72),m,frame)
    return flatpart(c,n,circle(*xy,ro,72),a,b,m,frame)

def spool(c,n,p,m,frame,loop=False,seg=92,steps=None):
    if steps is None:steps={}
    v=[];f=[];u=[]
    for j,(r,d) in enumerate(p):
        for i in range(seg):
            t=i*math.tau/seg;g=r+steps.get(j,0.)*(.56+.44*math.cos(22.*t))
            v.append((g*math.cos(t),g*math.sin(t),d))
    for j in range(len(p) if loop else len(p)-1):
        a=j*seg;b=(j+1)%len(p)*seg
        for i in range(seg):
            q=(i+1)%seg
            f.append((a+i,a+q,b+q,b+i))
            u.append(((i/seg,j/len(p)),((i+1)/seg,j/len(p)),((i+1)/seg,(j+1)/len(p)),(i/seg,(j+1)/len(p))))
    j=len(f)
    if not loop:
        for q in (tuple(range(seg-1,-1,-1)),tuple(range((len(p)-1)*seg,len(p)*seg))):
            f.append(q);u.append([(.5+v[x][0]/134.,.5+v[x][1]/134.) for x in q])
    o=geom(c,n,v,f,u,m,frame)
    for p in o.data.polygons:p.use_smooth=p.index<j
    return o

def transforms(row):
    x,yaw,pitch,n=row
    c=math.cos(math.radians(yaw));s=math.sin(math.radians(yaw))
    d=math.cos(math.radians(pitch));e=math.sin(math.radians(pitch))
    def base(u,v,w):return x+c*u-s*v,s*u+c*v,w
    def shade(u,v,w):return base(u,d*v-e*w,PIVZ+e*v+d*w)
    def head_local(p):
        a,y,z=p;a-=x;z-=PIVZ
        u=c*a+s*y;v=-s*a+c*y
        return u,d*v+e*z,-e*v+d*z
    return base,shade,head_local,(s*e,-c*e,d)

def materials():
    sand=mat("H059 almond fine-grain powder coated track",.54,(.346,.277,.189),.23)[0]
    brass=mat("H059 warm bronze optical casing",.414,(.336,.191,.108),.68)[0]
    dark=mat("H059 charcoal ash dark recessed baffle",.595,(.082,.089,.074),.32)[0]
    trace=mat("H059 dull brushed copper represented conductors",.455,(.355,.159,.085),.74)[0]
    steel=mat("H059 subdued bright bronze metal coupling",.415,(.428,.302,.174),.76)[0]
    black=mat("H059 almost black molded isolating guide",.735,(.059,.064,.052))[0]
    optic,b=mat("H059 three glass optics neutral champagne",.113,(.929,.914,.863))
    b.inputs["Transmission Weight"].default_value=.94;b.inputs["IOR"].default_value=1.472
    led,b=mat("H059 warm hidden optical source package",.418,(.634,.452,.241))
    b.inputs["Emission Color"].default_value=(1.,.853,.658,1.)
    return sand,brass,dark,trace,steel,black,optic,led

def rail(c,m):
    sand,brass,dark,trace,steel,black,optic,led=m
    flatpart(c,RAIL,PROFILE,-759.4,759.4,sand,yz)
    for y,n in ((-14.68,"Left"),(14.91,"Right")):
        rr(c,n+"_isolated_recessed_track_liner",0.,y,752.4,2.49,1.34,-17.32,-6.25,black)
        rr(c,n+"_actual_separate_buried_metal_bar",0.,y- math.copysign(1.44,y),751.36,1.09,.79,-14.28,-9.78,trace)
    for t,n in ((-1,"Left"),(1,"Right")):
        a,b=sorted((t*755.95,t*766.64))
        flatpart(c,n+"_separate_track_terminal_cap",rounded(-21.49,22.29,-23.34,-.10,3.62),a,b,dark,yz)
    # Feed enclosure is an inert visual part, with a molded split and mounting heads.
    rr(c,"Warm_sand_surface_feed_and_ceiling_interface",-650.1,.0,89.3,32.59,8.6,-17.02,-.35,sand)
    rr(c,"Independent_feed_control_lower_cover",-651.62,.0,86.4,29.08,8.08,-19.43,-16.61,brass)
    for x,n in ((-710.2,"L"),(-698.23,"R")):
        cylindrical(c,"Feed_"+n+"_recessed_immobile_hardware",(x,-19.6),-19.57,-18.99,2.7,0.,steel)

def head(c,m,row):
    sand,brass,dark,trace,steel,black,optic,led=m
    x,yaw,pitch,n=row
    b,h,inv,axis=transforms(row)
    ad=lambda u,v,w:(x+u,v,w)
    rr(c,n+"_separate_track_adapter_outer_body",0.,0.,37.82,15.88,6.37,-35.43,-23.42,brass,ad)
    rr(c,n+"_narrow_sliding_adapter_tongue",0.,0.,32.53,6.89,5.25,-27.16,-10.22,black,ad)
    for side,k in ((-1.,"A"),(1.,"B")):
        rr(c,n+"_"+k+"_positive_capture_wing_above_track_lip",0.,side*8.82,18.24,4.21,2.91,
           -20.02,-17.0,steel,ad)
        rr(c,n+"_"+k+"_tiny_inert_contact_shape",side*10.4,side*12.94,5.98,.69,.45,-14.93,-11.18,trace,ad)
    rr(c,n+"_independent_recessed_release_latch",23.67,11.15,7.37,5.02,2.61,-37.59,-34.26,black,ad)
    spool(c,n+"_recessed_vertical_swivel_bearing",((7.75,-47.67),(11.4,-46.76),(12.1,-44.53),
          (12.48,-37.21),(11.55,-34.88),(6.92,-34.88),(6.62,-36.41),(6.41,-45.9)),
          dark,b,True,seg=72)
    spool(c,n+"_separate_vertical_yaw_spindle",((5.11,-48.13),(6.29,-46.92),(6.3,-37.21),
          (6.13,-33.95),(5.58,-33.33)),steel,b,seg=68)
    # Pair of shaped arms meet both fixed-width side axes. Tilt rotates only the
    # optical section below this U bracket, never the installed track adapter.
    q=((-29.,0.,PIVZ),(-31.3,0.,-69.18),(-30.81,0.,-59.18),(-25.34,0.,-51.37),
       (-15.29,0.,-47.99),(-6.38,0.,-47.2),(6.38,0.,-47.2),(15.29,0.,-47.99),
       (25.34,0.,-51.37),(30.81,0.,-59.18),(31.3,0.,-69.18),(29.,0.,PIVZ))
    pipe(c,n+"_real_continuous_yaw_yoke_with_pivot_ends",tuple(b(*p) for p in q),3.96,dark,False,
         reference=(0.,0.,1.))
    pivot=lambda u,v,w:b(w,u,PIVZ+v)
    for sign,k in ((-1.,"A"),(1.,"B")):
        aa,bb=sorted((sign*24.75,sign*34.97))
        cylindrical(c,n+"_"+k+"_actual_hollow_U_yoke_pin_bush",(0.,0.),aa,bb,5.66,3.31,steel,pivot)
        aa,bb=sorted((sign*22.38,sign*36.18))
        cylindrical(c,n+"_"+k+"_separate_axis_pin",(0.,0.),aa,bb,3.22,0.,steel,pivot)
    spool(c,n+"_hollow_warm_bronze_optical_body",BODY,brass,h,seg=100)
    spool(c,n+"_matte_dark_cutoff_inner_baffle",((19.3,-49.48),(20.88,-49.29),(21.01,-47.72),
        (20.81,-43.13),(20.42,-41.41),(18.24,-39.77),(17.86,-41.21),(18.54,-44.66),
        (18.9,-48.32)),dark,h,True,seg=100)
    spool(c,n+"_physically_separate_seated_flood_lens",GL,optic,h,seg=84)
    spool(c,n+"_integral_warm_source_module",((6.31,-38.82),(10.13,-38.71),(12.55,-38.27),
           (13.17,-37.46),(12.93,-35.77),(12.34,-35.28)),led,h,seg=72)
    spool(c,n+"_short_satin_copper_grip_ring",((23.81,-31.93),(25.73,-31.81),(26.39,-30.78),
          (26.53,-26.18),(25.96,-25.22),(23.92,-24.97),(23.31,-25.47),(23.07,-31.51)),
          steel,h,True,seg=132,steps={1:.35,2:.56,3:.51,4:.19})

def key(n):return n+" • adjustable head and adapter"

def product(c,m):
    rail(collection("01 • Ceiling feed and actual linear hollow rail",c),m)
    a=collection("02 • Three independent swiveling light assemblies",c)
    for row in HEADS:head(collection(key(row[-1]),a),m,row)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H059 Burnt Oat • three-head ceiling track luminaire",sc.collection)
    c["references"]=list(REFS);c["scope"]="Mechanical visualization of independent adapters and double-jointed fixtures, no electrical design or beam ratings."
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
        raise ValueError(f"{len(obs)} pieces vs {EXPECTED}; no display props or lights belong to asset")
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
            if n.endswith(("pin_bush","swivel_bearing","inner_baffle","grip_ring")):
                if len(bm.verts)-len(bm.edges)+len(bm.faces)!=0:raise ValueError(n+" true axial passage")
            rows.append((n,raw,bad,round(vol,14)))
        finally:bm.free()
    for x in (-590.,-222.3,167.,682.79):
        q=cast(obs[RAIL],(x,.25,-42.),(0.,0.,1.),48.)
        if q is None:raise ValueError("rail top retention section missing")
        close(q[2],-4.01,.047,"real open bottom rail slot, roof inside")
    for y,n in ((-13.24,"Left"),(13.47,"Right")):
        p=cast(obs[n+"_actual_separate_buried_metal_bar"],(24.12,y,-20.),(0.,0.,1.),20.)
        if p is None:raise ValueError("actual recessed metal strip")
        close(p[2],-14.28,.04,"strip recessed behind real lower track lip")
    report=[]
    for row in HEADS:
        x,ya,pi,n=row;b,h,inv,axis=transforms(row)
        q=cast(obs[n+"_physically_separate_seated_flood_lens"],h(.21,-.37,-64.),axis,40.)
        if q is None:raise ValueError("actual independent optic opening")
        close(inv(q)[2],-46.72,.043,n+" physical optical face")
        p=cast(obs[n+"_hollow_warm_bronze_optical_body"],h(.21,-.37,-64.),axis,133.)
        if p is None or inv(p)[2]<15.0:raise ValueError("lens must be reachable through genuine front aperture")
        lens_rim=cast(obs[n+"_hollow_warm_bronze_optical_body"],h(23.,.06,-64.),axis,33.)
        if lens_rim is None:raise ValueError("true recessed room-side cutoff contour")
        close(inv(lens_rim)[2],-53.58,.064,n+" real optical cutoff lip")
        for sign,k in ((-1.,"A"),(1.,"B")):
            direction=tuple(b(-sign,0.,PIVZ)[i]-b(0.,0.,PIVZ)[i] for i in range(3))
            aa=b(sign*42.,.12,PIVZ-.14)
            if cast(obs[n+"_"+k+"_actual_hollow_U_yoke_pin_bush"],aa,direction,17.9) is not None:
                raise ValueError(n+" actual lateral pivotal bore blocked")
            if cast(obs[n+"_"+k+"_separate_axis_pin"],aa,direction,22.) is None:
                raise ValueError(n+" actual side pin missing")
        report.append((n,ya,pi,round(inv(q)[2]-inv(lens_rim)[2],3)))
    return {"format":label,"passed":True,"parts":rows,
            "actual_grooved_rail_and_separate_bus_objects":True,
            "three_pose_orientations_and_recess_mm":report,"photometric_scenes_not_in_product":True}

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
            raise ValueError("GLB must have true optical material and correct part count")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("GLB UV required")
        if "KHR_lights_punctual" in q.get("extensionsUsed",[]):raise ValueError("room illumination must stay outside the product")
        d["glb_real_lens_and_no_photo_emitters"]=True
    print("H059 QA "+json.dumps(d),flush=True)

def gallery(c):
    panel,_=mat("Photo only matte muted pale paper in a recessed gallery",.903,(.298,.329,.292))
    warm,_=mat("Photo only terracotta gouache",.866,(.358,.187,.123))
    outline,_=mat("Photo only ecru stone shape",.885,(.457,.395,.287))
    gl,_=mat("Photo only dusky graphite blue",.872,(.143,.232,.252))
    casing,_=mat("Photo only living walnut frame outer edge",.59,(.154,.092,.047))
    wall,_=mat("Photo only moss gray limewash",.866,(.116,.156,.137))
    coat_rect(c,"Photo only gallery wall",-1790.,1790.,537.,563.,-1870.,.07,wall,r=6.8,ed=0.)
    for j,(x,z) in enumerate(((-697.,-665.),(20.,-784.),(697.,-687.))):
        # Each opaque canvas is actually located on the wall at the beam plane.
        rr(c,"Photo only dark wooden gallery frame "+str(j+1),x,z,201.2,248.7,6.6,516.3,540.1,casing,xz)
        rr(c,"Photo only unglazed original abstract sheet "+str(j+1),x,z,186.7,233.88,3.8,514.71,516.45,panel,xz)
        p=circle(x+(-42.,61.,-23.)[j],z+69.5,(52.,63.,57.)[j],96)
        flatpart(c,"Photo only abstract solar disc "+str(j+1),p,514.41,514.77,outline,xz)
        p=((x-184.,z-191.),(x-184.,z-81.11),(x-82.,z+28.),(x-21.,z+51.),(x+46.,z+26.),
           (x+124.,z-54.82),(x+184.,z-70.71),(x+184.,z-191.))
        flatpart(c,"Photo only terracotta silhouette "+str(j+1),p,514.12,514.57,warm,xz)
        p=((x-184.,z-232.),(x-184.,z-163.13),(x-126.,z-139.7),(x-77.8,z-136.),
           (x-12.6,z-158.),(x+36.4,z-151.8),(x+92.4,z-92.7),(x+131.9,z-89.2),
           (x+184.,z-104.2),(x+184.,z-232.))
        flatpart(c,"Photo only shadow-colored foothills "+str(j+1),p,513.76,514.13,gl,xz)

def stage(sc,view):
    c=collection("Photo only • domestic lighting scene",sc.collection)
    ceiling,_=mat("Photo only dusty mineral ceiling",.818,(.153,.157,.141))
    wall,_=mat("Photo only moody blue-shale background",.827,(.106,.145,.157))
    if view=="room":
        coat_rect(c,"Photo only real ceiling plaque surface",-1920.,1920.,-1250.,581.,.07,19.2,ceiling,r=9.36,ed=0.)
        gallery(c)
    else:
        coat_rect(c,"Photo only dark reciprocal drywall",-2410.,2410.,-437.,-416.,-940.,682.,wall,r=8.17,ed=0.)
        if view not in ("lens","pivot","channel"):
            coat_rect(c,"Photo only ceiling context",-1830.,1830.,-437.,471.,.10,21.42,ceiling,r=8.17,ed=0.)

def photo_light(row):
    b,shade,_,axis=transforms(row);n=row[-1]
    pos=tuple(x*.001 for x in shade(0.,0.,-54.06))
    bpy.ops.object.light_add(type="SPOT",location=pos)
    l=bpy.context.object;l.name="Photo only warm illustrative room spot "+n
    l.data.energy=14.9;l.data.color=(1.,.891,.743);l.data.shadow_soft_size=.025
    l.data.spot_size=math.radians((36.,24.,39.)[("L","C","R").index(n)])
    l.data.spot_blend=.58
    # Follow the head’s actual geometric axis, without asserting a rated photometric shape.
    aim(l,tuple(pos[i]-axis[i] for i in range(3)))

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    if a.format!="blend" and a.view in ("moved","channel"):raise ValueError("alternate named native assemblies")
    load(a);sc=bpy.context.scene
    if a.view=="moved":
        c=bpy.data.collections[key("C")]
        for o in list(c.objects):bpy.data.objects.remove(o,do_unlink=True)
        m=[bpy.data.materials[n] for n in (
            "H059 almond fine-grain powder coated track","H059 warm bronze optical casing",
            "H059 charcoal ash dark recessed baffle","H059 dull brushed copper represented conductors",
            "H059 subdued bright bronze metal coupling","H059 almost black molded isolating guide",
            "H059 three glass optics neutral champagne","H059 warm hidden optical source package")]
        head(c,m,ALT)
    if a.view=="channel":
        o=sc.objects["Right_separate_track_terminal_cap"];bpy.data.objects.remove(o,do_unlink=True)
    stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=13;sc.cycles.transmission_bounces=9
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    if a.view=="room":
        for row in HEADS:photo_light(row)
        m=bpy.data.materials.get("H059 warm hidden optical source package")
        if m:m.node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"].default_value=.62
    ratios={"hero":.52,"room":.82,"channel":.82,"pivot":.89,"moved":.59,"lens":.87}
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*ratios[a.view])
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.11
    sc.world=bpy.data.worlds.new("Photo only • blue twilight room bounce");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.442,.53,.573,1.)
    bg.inputs["Strength"].default_value=.19 if a.view=="room" else .35
    fade=.51 if a.view=="room" else 1.
    for label,p,w,ws,hs,col,look in (
        ("Warm side highlight across satin bronze",(-.684,.422,-.402),36.4,.23,.39,(1.,.86,.71),(-.37,.013,-.058)),
        ("Cool silver rim for rail",(.611,.362,-.221),31.8,.11,.334,(.837,.931,1.),(.47,.02,-.062)),
        ("Secondary back-swing separation",(.086,-.287,-.226),14.71,.165,.223,(1.,.912,.762),(.005,.017,-.064)),
        ("Recessed optics beauty fill",(-.085,.182,-.209),4.12,.071,.134,(.933,.947,1.),(-.067,.042,-.115))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+label
        o.data.energy=w*fade;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    if a.view=="room":pos,look,zoom=(.123,-1.716,-.721),(.017,.355,-.488),2.148
    elif a.view=="channel":pos,look,zoom=(1.036,.106,-.091),(.698,.004,-.025),.257
    elif a.view=="pivot":pos,look,zoom=(.075,.207,-.168),(-.071,.014,-.065),.206
    elif a.view=="lens":pos,look,zoom=(-.042,.205,-.313),(-.069,.032,-.107),.143
    elif a.view=="moved":pos,look,zoom=(.284,.593,-.312),(.006,.014,-.065),1.52
    else:pos,look,zoom=(.319,1.114,-.487),(.0,.01,-.053),1.692
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
