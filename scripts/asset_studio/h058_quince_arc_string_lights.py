"""H058 • Quince Arc original decorative indoor string lighting.
Functional examples only, not reproductions:
https://www.ikea.com/jp/en/p/solvinden-led-lighting-chain-with-12-bulbs-indoor-multicolour-70615509/
https://us.govee.com/blogs/outdoor-lighting/how-to-hang-outdoor-string-lights
One real flexible main line, nine independent downward optics, capped low-voltage-
looking lead, and actual suspension eyes. No electrical, weather or light-output claims.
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
from h048_root_ledger_wall_propagation_rack import leaf

ID="H058"
REFS=("https://www.ikea.com/jp/en/p/solvinden-led-lighting-chain-with-12-bulbs-indoor-multicolour-70615509/",
      "https://us.govee.com/blogs/outdoor-lighting/how-to-hang-outdoor-string-lights")
A=((-1450.,548.),(-97.,453.),(1421.,559.))
SUPPORTY=52.4
CATPAR=(856.,1005.)
N=9
CABLE="Main_olive_cable_single_continuous_hanging_conductor_jacket"
EXPECTED=65

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","evening","detail","glow","controller","mount"),default="hero")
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

def geom(c,n,v,f,uv,m,frame=None):
    return solid(n,v if frame is None else [frame(*a) for a in v],f,uv,m,c,(0.,0.))

def flatpart(c,n,p,a,b,m,frame=None):
    return geom(c,n,*blank(p,flat(a),flat(b)),m,frame)

def rr(c,n,x,y,w,h,r,a,b,m,frame=None):
    return flatpart(c,n,rounded(x-w,x+w,y-h,y+h,r),a,b,m,frame)

def span(n):
    x,z=A[n];b,v=A[n+1];a=CATPAR[n]
    c=(x+b)*.5-a*math.asinh((v-z)/(2.*a*math.sinh((b-x)/(2.*a))))
    offset=z-a*math.cosh((x-c)/a)
    length=a*(math.sinh((b-c)/a)-math.sinh((x-c)/a))
    return x,b,a,c,offset,length

def hpoint(j,x):
    a,b,t,c,o,L=span(j)
    return x,SUPPORTY,t*math.cosh((x-c)/t)+o

def point_s(j,s):
    a,b,t,c,o,L=span(j)
    x=c+t*math.asinh(s/t+math.sinh((a-c)/t))
    return hpoint(j,x)

def slope(j,x):
    a,b,t,c,o,L=span(j)
    return math.sinh((x-c)/t)

def lay():
    a=span(0)[-1];total=a+span(1)[-1]
    s=[total*(i+.53)/N for i in range(N)]
    return [(0,point_s(0,q),q) if q<a else (1,point_s(1,q-a),q) for q in s]

def lead():
    # No duplicate join positions; the main jacket is genuinely a single mesh.
    first=((-1326.,67.21,127.83),(-1368.,63.1,145.61),(-1402.,59.3,168.4),
           (-1438.,55.82,204.83),(-1467.,53.22,252.41),(-1482.,52.5,295.22),
           (-1484.,52.4,340.4),(-1474.8,52.4,392.24),(-1460.98,52.4,447.98),
           (-1452.42,52.4,497.11),(-1450.,52.4,529.65))
    last=((1431.11,52.4,562.48),(1452.08,52.4,568.97),(1461.,52.4,570.71))
    marks=lay();ps=[q for q in first]
    for j in (0,1):
        a,b,t,c,o,L=span(j);ns=44;roots=[p[1][0] for p in marks if p[0]==j]
        v=[a+(b-a)*i/ns for i in range(ns)]
        v=[x for x in v if all(abs(x-y)>1.83 for y in roots)]
        v=sorted(v+roots);ps.extend(hpoint(j,x) for x in v)
    ps.append(hpoint(1,A[2][0]));ps+=last
    return ps

def shell(c,n,p,xy,m,loop=False,seg=88,phase=.19,frame=None):
    v=[];f=[];u=[]
    for rr0,z,*rest in p:
        s=rest[0] if rest else 0.
        for i in range(seg):
            a=i*math.tau/seg
            r=rr0+s*(.58+.42*math.cos(12.*a+phase))
            v.append((xy[0]+r*math.cos(a),xy[1]+r*math.sin(a),z))
    for j in range(len(p) if loop else len(p)-1):
        a=j*seg;b=(j+1)%len(p)*seg
        for i in range(seg):
            q=(i+1)%seg
            f.append((a+i,a+q,b+q,b+i));u.append(((i/seg,j/len(p)),((i+1)/seg,j/len(p)),((i+1)/seg,(j+1)/len(p)),(i/seg,(j+1)/len(p))))
    h=len(f)
    if not loop:
        for q in (tuple(range(seg-1,-1,-1)),tuple(range((len(p)-1)*seg,len(p)*seg))):
            f.append(q);u.append([(.5+(v[i][0]-xy[0])/118.,.5+(v[i][1]-xy[1])/118.) for i in q])
    o=geom(c,n,v,f,u,m,frame)
    for p in o.data.polygons:p.use_smooth=p.index<h
    return o

# Measured in local z from centerline of the flexible main wire. Actual geometry
# gives continuous flute features through curved walls, not a normal-map illusion.
GLOBE=((2.75,-98.31,0.),(5.53,-97.42,.057),(9.41,-94.96,.18),(13.72,-91.08,.39),
       (19.36,-84.08,.82),(22.7,-76.21,1.31),(23.21,-70.18,1.52),(22.69,-63.57,1.37),
       (19.6,-56.41,.98),(15.37,-50.11,.34),(12.0,-45.16,.04),(11.98,-39.51,0.),
       (11.42,-38.71,0.),(10.22,-38.71,0.),(10.19,-44.92,.02),(11.08,-48.03,.11),
       (14.23,-51.33,.30),(18.25,-57.34,.88),(21.36,-64.09,1.15),(21.93,-70.22,1.30),
       (21.49,-75.63,1.16),(18.22,-83.40,.71),(12.76,-90.02,.34),(8.2,-93.8,.17),
       (4.82,-95.99,.057),(2.63,-96.93,0.))
CUP=((11.35,-47.1),(13.02,-46.77),(13.89,-44.6),(14.08,-36.58),(13.2,-32.93),
     (11.33,-26.02),(9.11,-17.54),(7.61,-8.5),(7.09,-2.07),(6.33,1.31),(4.08,1.89),
     (3.21,-.34),(3.65,-7.31),(4.81,-14.31),(6.65,-25.28),(9.52,-34.21),(11.53,-37.86),
     (11.58,-45.26),(11.35,-46.88))
EMITTER=((2.32,-87.73),(3.88,-87.4),(5.03,-86.2),(5.48,-83.53),(5.48,-56.6),(5.15,-53.13),
        (4.31,-50.32),(3.02,-49.38),(2.08,-49.38))

def materials():
    cable=mat("H058 live olive-black supple jacket",.743,(.078,.101,.063))[0]
    cup=mat("H058 cocoa bronze molded lamp holders",.473,(.226,.133,.084),.49)[0]
    metal=mat("H058 satin chestnut brass accent and edge",.408,(.378,.251,.143),.68)[0]
    glass,b=mat("H058 soft champagne borosilicate-like ribbed sleeve",.096,(.963,.855,.702))
    b.inputs["Transmission Weight"].default_value=.92;b.inputs["IOR"].default_value=1.461
    lamp,b=mat("H058 unlit frosted warm-white LED inner capsules",.466,(.592,.447,.242))
    b.inputs["Emission Color"].default_value=(1.,.677,.359,1.)
    ctrl=mat("H058 mottled warm grey textured controller",.666,(.234,.205,.152))[0]
    return cable,cup,metal,glass,lamp,ctrl

def bulb(c,m,p,dz,n):
    cable,cup,metal,glass,lamp,ctrl=m
    x,y,z=p
    world=lambda a,b,t:(x+a,y+b,z+t)
    xy=(0.,0.)
    shell(c,n+"_hollow_ribbed_amber_shade",GLOBE,xy,glass,seg=108,phase=.21,frame=world)
    shell(c,n+"_supporting_hollow_molded_holder",CUP,xy,cup,True,seg=80,frame=world)
    shell(c,n+"_separate_roll_machined_neck_retaining_ring",((13.0,-45.01),(14.27,-44.66),
          (14.44,-43.83),(14.37,-41.05),(13.83,-39.87),(12.96,-39.76),(12.82,-41.07),
          (12.88,-44.3)),xy,metal,True,seg=84,frame=world)
    shell(c,n+"_independent_frosted_inner_light_capsule",EMITTER,xy,lamp,seg=72,frame=world)
    shell(c,n+"_upper_light_capsule_retaining_boss",((3.38,-52.01),(5.79,-51.48),(6.31,-49.66),
          (6.12,-39.56),(4.74,-37.9),(3.91,-37.8)),xy,cup,seg=68,frame=world)
    q=math.atan(dz);co=math.cos(q);si=math.sin(q)
    axes=lambda u,v,w:(x+co*w-si*v,y+u,z+si*w+co*v)
    shell(c,n+"_through_jacket_strain_relief_sleeve",((2.46,-12.92),(3.13,-11.79),(3.58,-8.41),
           (3.63,8.23),(3.23,11.2),(2.6,12.91),(2.035,12.91),(2.035,-12.92)),
           xy,cable,True,seg=58,frame=axes)

def base(c,m):
    cable,cup,metal,glass,lamp,ctrl=m
    q=lead()
    pipe(c,CABLE,q,2.08,cable,False,reference=(0.,1.,0.))
    # Three actual hanging eyes on the continuous line, not wall geometry.
    for k,(x,z) in enumerate(A):
        p=(x,z+5.76)
        geom(c,"Hanger"+str(k+1)+"_independent_true_open_hanger_eye",
             *annulus(*p,9.76,5.25,SUPPORTY-3.75,SUPPORTY+3.55,n=80),metal,xz)
    rr(c,"Separate_warm_olive_inline_controller_box",-1300.3,117.9,29.2,14.57,7.07,57.18,76.84,ctrl,xz)
    rr(c,"Dark_elastomer_controller_thumb_button",-1298.3,118.1,7.86,5.72,3.58,76.65,79.43,cable,xz)
    rr(c,"Small_inset_brass_indicator_on_controller",-1284.7,117.9,2.62,1.47,1.11,76.76,77.53,metal,xz)
    tail=((-1271.28,67.21,116.6),(-1235.,67.2,112.22),(-1190.1,67.01,105.17),(-1140.5,66.76,96.03),
          (-1098.5,66.76,79.46),(-1071.31,67.0,59.15),(-1035.7,67.13,54.5),(-1004.12,67.21,54.43))
    pipe(c,"Short_captive_low_voltage_style_input_leader",tail,2.39,cable,False,reference=(0.,1.,0.))
    rr(c,"Rounded_unpowered_input_plug_housing",66.97,54.39,7.03,6.24,2.25,-1008.3,-985.18,ctrl,
       lambda y,z,x:(x,y,z))
    rr(c,"Recessed_port_visual_marker_blank_end",67.0,54.4,3.55,2.33,1.68,-985.55,-978.46,metal,
       lambda y,z,x:(x,y,z))
    # Terminated low-voltage member rather than unfinished cut of continuous wire.
    tail=q[-3:]
    pipe(c,"Right_independent_weatherward_endcap_mold",tail,3.19,cup,False,reference=(0.,1.,0.))

def product(c,m):
    base(collection("01 • One flexible double-sag cable with eyes and attached controls",c),m)
    b=collection("02 • Nine independently editable ambient pendants",c)
    for i,(j,p,s) in enumerate(lay()):
        n=f"B{i+1:02d}"
        bulb(collection(n+" • original ribbed quince pendant",b),m,p,slope(j,p[0]),n)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H058 Quince Arc • flexible domestic string lights",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original lighting strand with nine equally developed placements and real supports. Lighting was added in photo scenes only."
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
        raise ValueError(f"{len(obs)} meshes vs {EXPECTED}; no photography lighting should ship")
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
            if n.endswith(("strain_relief_sleeve","open_hanger_eye","hollow_molded_holder","neck_retaining_ring")) and e!=0:
                raise ValueError(n+" requires real through topology")
            if n==CABLE and e!=2:raise ValueError("one flexible main cable with sealed terminal ends")
            rows.append((n,raw,bad,round(vol,14)))
        finally:bm.free()
    q=lay()
    for i,(j,(x,y,z),s) in enumerate(q):
        n=f"B{i+1:02d}"
        # Actual copper-colored outer sleeve has a usable bore aligned with
        # the observable single flexible jacket, not merely at a stored anchor.
        tangent=slope(j,x);angle=math.atan(tangent);dx=math.cos(angle);dz=math.sin(angle)
        back=(x-17.6*dx,y+.13,z-17.6*dz)
        if cast(obs[n+"_through_jacket_strain_relief_sleeve"],back,(dx,0.,dz),35.2) is not None:
            raise ValueError(n+" sleeve passage blocked")
        c=cast(obs[CABLE],(x,y-5.31,z),(0.,1.,0.),11.)
        if c is None:raise ValueError(n+" visually detached from main cable")
        close(c[1],y-2.08,.18,n+" physical jacket side")
        p=cast(obs[n+"_hollow_ribbed_amber_shade"],(x+.15,y+.31,z-34.),(0.,0.,-1.),69.)
        ext=cast(obs[n+"_hollow_ribbed_amber_shade"],(x+.15,y+.31,z-104.),(0.,0.,1.),13.)
        if p is None or ext is None:raise ValueError(n+" amber shell aperture required")
        close(p[2],z-96.93,.051,"actual hollow shade floor")
        close(ext[2],z-98.31,.051,"actual exterior shade floor")
        p=cast(obs[n+"_independent_frosted_inner_light_capsule"],(x+.4,y-.3,z-91.),(0.,0.,1.),11.)
        if p is None or abs(p[2]-(z-87.73))>.11:raise ValueError(n+" independent inner emitter missing")
    for i,(x,z) in enumerate(A):
        n="Hanger"+str(i+1)+"_independent_true_open_hanger_eye"
        if cast(obs[n],(x+.15,SUPPORTY-9.,z+5.83),(0.,1.,0.),18.) is not None:
            raise ValueError("true hanger mounting eye required")
    s=[p[2] for p in q];pace=sum(span(i)[-1] for i in (0,1))/N
    for d in [b-a for a,b in zip(s,s[1:])]:close(d,pace,1.e-9,"real equal developed spacing")
    return {"format":label,"passed":True,"parts":rows,"nine_real_downward_hollow_pendants":True,
            "real_three_support_apertures":True,"bulb_pitch_developed_mm":round(pace,3),
            "single_flexible_feed_and_controller":True}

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
            raise ValueError("GLB requires one physical translucent optic material and all assembly pieces")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("GLB UV required")
        if "KHR_lights_punctual" in q.get("extensionsUsed",[]):raise ValueError("stage light cannot enter the portable asset")
        d["glb_clear_amber_shells_and_asset_only"]=True
    print("H058 QA "+json.dumps(d),flush=True)

def stageprops(c):
    clay,_=mat("Photo only blue-green pottery texture",.796,(.115,.209,.191))
    dirt,_=mat("Photo only subdued rough pot soil",.893,(.104,.082,.067))
    stem,_=mat("Photo only green stem",.659,(.119,.195,.077))
    g,_=mat("Photo only dusky olive leaves",.479,(.137,.251,.101))
    v,_=mat("Photo only sage leaf lateral veins",.677,(.194,.313,.121))
    xy=(991.,85.1)
    q=((36.56,-322.),(44.25,-318.2),(58.52,-227.71),(59.26,-206.28),(57.9,-203.69),
       (53.86,-203.69),(51.93,-208.76),(52.84,-222.1),(39.88,-315.36),(36.41,-315.69))
    shell(c,"Photo only open ceramic plant pot",q,xy,clay,seg=76)
    q=((34.61,-317.),(47.8,-247.23),(51.8,-221.15),(51.43,-214.61),(48.21,-212.71))
    shell(c,"Photo only soil witness under foliage",q,xy,dirt,seg=76)
    p=[(984.3,82.,-213.),(985.3,80.8,-191.),(987.,81.3,-140.),(979.3,79.7,-91.31),
       (965.1,75.2,-40.62),(955.61,72.9,-8.6)]
    pipe(c,"Photo only compact green plant stem",p,2.2,stem,False)
    for i,(j,q,w) in enumerate(((1,(933.52,91.1,-146.43),17.82),(2,(1033.22,95.1,-111.3),17.23),
          (2,(920.31,72.8,-91.6),18.88),(3,(1024.22,68.7,-49.3),14.74),(4,(921.31,69.3,-9.86),15.11),
          (5,(965.23,84.3,27.55),13.31))):
        a=p[j];b=tuple(.66*x+.34*y for x,y in zip(a,q))
        pipe(c,f"Photo only branch {i}",[a,b],.94,stem,False)
        leaf(c,f"Photo only leaf {i}",b,q,w,g,v)

def stage(sc,view):
    c=collection("Photo only • warm twilight wall and optional room witness",sc.collection)
    back,_=mat("Photo only matte blue-shale wall",.871,(.105,.147,.156))
    shelf,_=mat("Photo only dark walnut sill",.793,(.163,.119,.082))
    coat_rect(c,"Photo only dark sage wall",-2220.,2220.,-62.,-37.,-623.,1145.,back,r=7.33,ed=0.)
    if view in ("evening","hero"):
        coat_rect(c,"Photo only low home shelf",-1396.,1371.,-54.,223.,-346.,-322.1,shelf,r=8.88,ed=0.)
        stageprops(c)
    if view in ("evening","hero","mount"):
        brass,_=mat("Photo only hanging hook metal appearance",.43,(.275,.201,.129),.62)
        for i,(x,z) in enumerate(A):
            q=((x,-35.1,z+7.9),(x,-19.8,z+7.21),(x,1.81,z+6.39),(x,24.71,z+5.87),
               (x,44.31,z+5.71),(x,55.52,z+6.94),(x,60.41,z+10.16),(x,61.42,z+14.66))
            pipe(c,"Photo only compatible existing wall hook "+str(i+1),q,2.36,brass,False)

def radiance(sc,only_one):
    for i,(j,(x,y,z),s) in enumerate(lay()):
        if only_one and i!=4:continue
        # External wall bounce lamp is a photography aid; lamp capsule emits a
        # little too. No point lights or rendered radiance are stored in BLEND/GLB.
        bpy.ops.object.light_add(type="POINT",location=(x*.001,(y-24.)*.001,(z-72.)*.001))
        o=bpy.context.object;o.name=f"Photo only small diffuse lamp sample {i+1:02d}"
        o.data.color=(1.,.661,.376);o.data.energy=.59;o.data.shadow_soft_size=.017
    m=bpy.data.materials.get("H058 unlit frosted warm-white LED inner capsules")
    if m:
        b=m.node_tree.nodes.get("Principled BSDF");b.inputs["Emission Strength"].default_value=1.46 if only_one else 2.18

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=14;sc.cycles.transmission_bounces=10
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    if a.view in ("glow","evening"):radiance(sc,a.view=="glow")
    ratios={"hero":.47,"evening":.47,"detail":.92,"glow":.92,"controller":.74,"mount":.79}
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*ratios[a.view])
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.02
    sc.world=bpy.data.worlds.new("Photo only • softly dimmed living room");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.441,.54,.588,1.)
    bg.inputs["Strength"].default_value=.127 if a.view=="evening" else .29
    fade=.45 if a.view=="evening" else (.68 if a.view=="glow" else 1.)
    for label,p,w,ws,hs,col,look in (
        ("Left shaded warm strip",(-1.14,.482,.692),55.,.233,.375,(1.,.897,.763),(-.7,.054,.336)),
        ("Right narrow blue rim",(.997,.361,.565),48.6,.148,.34,(.827,.936,1.),(.73,.05,.365)),
        ("Satin glass center stripe",(.113,.23,.44),9.81,.083,.199,(1.,.942,.801),(-.09,.052,.35)),
        ("Small light for attached controller",(-1.308,.34,.204),4.5,.096,.128,(.957,.965,1.),(-1.29,.06,.103))):
        if not w:continue
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+label
        o.data.energy=w*fade;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    if a.view in ("detail","glow"):
        _,(x,y,z),_=lay()[4];x*=.001;y*=.001;z*=.001
        pos,look,zoom=(x+.056,y+.201,z+.019),(x,y,z-.044),.157
    elif a.view=="mount":pos,look,zoom=(.101,.247,.514),(-.091,.041,.447),.295
    elif a.view=="controller":pos,look,zoom=(-1.238,.405,.205),(-1.256,.059,.119),.375
    elif a.view=="evening":pos,look,zoom=(.06,2.702,.428),(-.03,.053,.155),3.16
    else:pos,look,zoom=(.265,2.681,.461),(-.032,.054,.15),3.146
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
