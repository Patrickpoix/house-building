"""H041 • Tidepool, original low stoneware incense stick holder and catch basin.
First-party typology references, not copied products:
https://shoyeido.com/products/incense-holder-wheel
https://www.muji.com/sg/products/cmdty/detail/4549337184886
The stick in one photograph is unlit and disposable. Visual geometry only;
not a performance or fire safety claim.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat
from h003_mailbox import coat_rect
from h004_house_number import circle

ID="H041"
REFS=("https://shoyeido.com/products/incense-holder-wheel",
      "https://www.muji.com/sg/products/cmdty/detail/4549337184886")
TRAY="Continuous_stoneware_catch_basin"
SOCKET="Inclined_blind_bored_bronze_pebble"
COLLAR="Separate_burnished_mouth_ferrule"
FOOT="Continuous_unglazed_ceramic_foot_ring"
EARTH="H041 russet clay • exterior ceramic"
RIM="H041 pooled olive • glossy rim glaze"
GLAZE="H041 tidal sage • satin tray glaze"
UNG="H041 unglazed fluted foot"
SHADE="H041 smoky bronze • inset socket seat"
BRZ="H041 brushed bronze • drilled body"
TRIM="H041 worn pale bronze • lip ferrule"
ORG=(-81.1,-.42,13.1)
TH=math.radians(33.)
C=math.cos(TH)
S=math.sin(TH)
NST=148
AX=(C,0.,S)
SL=5.03
TIP=168.8
BORE_STOP=3.55
EXPECTED=5

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","use","detail","profile"),default="hero")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("revision rNN/rNNN, size 320–3000 and samples 4–256")
    p=a.project_root.resolve(strict=True)
    if not (p/"DOT_TASK.md").is_file() or not (p/"assets").is_dir():raise ValueError("actual user project checkout required")
    a.asset=p/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=p/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        raise ValueError("local-only Studio path")
    return a

def tray_pos(k,z,w,t):
    c=math.cos(t);u=math.sin(t)
    # Deliberately asymmetric oval. One end is fuller and the small lip wave is geometric.
    x=1.85+k*116.*math.copysign(abs(c)**.89,c)
    y=k*28.9*(.94+.13*c)*math.copysign(abs(u)**.73,u)+k*.87*math.sin(2.*t+.47)
    return x,y,z+w*(.49*math.cos(t-.29)+.27*math.sin(2.*t+.69))

def bands(c,n,rows,m,cyclic=False,uvmode="tray"):
    v=[p for row in rows for p in row]
    k=len(rows[0]);f=[];uv=[];iy=[]
    if not cyclic:
        f.append(tuple(range(k-1,-1,-1)));iy.append(-1)
    for j in range(len(rows) if cyclic else len(rows)-1):
        a=j*k;b=((j+1)%len(rows))*k
        for i in range(k):
            t=(i+1)%k
            f.append((a+i,a+t,b+t,b+i));iy.append(j)
    if not cyclic:
        f.append(tuple(range((len(rows)-1)*k,len(rows)*k)));iy.append(-2)
    for p in f:
        if uvmode=="tray":
            uv.append([(.5+v[i][0]/239.,.5+v[i][1]/60.5) for i in p])
        else:
            uv.append([(.5+v[i][0]/241.+v[i][1]*.008,.5+v[i][2]/41.) for i in p])
    o=solid(n,v,f,uv,m,c,(0.,0.))
    for p,row in zip(o.data.polygons,iy):
        p.use_smooth=(row>=0)
    return o,iy

def tray(c,ms):
    clay,rim,glaze,raw,shadow,bronze,trim=ms
    station=((.65,2.49,0.),(.69,2.69,0.),(.758,3.52,.14),(.845,5.2,.36),
             (.919,7.86,.61),(.978,11.91,.83),(.995,14.08,.94),(1.,15.41,1.),
             (.992,16.87,1.08),(.979,17.84,1.1),(.957,18.14,1.04),(.934,17.62,.95),
             (.912,16.62,.85),(.881,14.8,.75),(.836,12.38,.63),(.784,10.11,.51),
             (.716,8.53,.38),(.642,7.63,.29),(.562,7.17,.21),(.43,6.97,.12),
             (.27,6.86,.065),(.12,6.82,.022),(.037,6.79,0.))
    rows=[[tray_pos(k,z,w,math.tau*i/NST) for i in range(NST)] for k,z,w in station]
    o,item=bands(c,TRAY,rows,clay)
    o.data.materials.append(rim);o.data.materials.append(glaze)
    for s,j in zip(o.data.polygons,item):
        s.material_index=(1 if 6<=j<13 else (2 if j>=13 or j==-2 else 0))
    return o

def footing(c,ms):
    rows=[]
    for s,z in ((.603,0.),(.634,.27),(.647,1.0),(.646,2.65),(.623,2.93),(.532,2.93),
                (.511,2.59),(.511,.64),(.534,.13),(.563,0.)):
        rows.append([tray_pos(s,z,0.,math.tau*i/NST) for i in range(NST)])
    return bands(c,FOOT,rows,ms[3],True)[0]

def wxyz(r,t,w):
    return ORG[0]+C*w-S*r*math.cos(t),ORG[1]+r*math.sin(t),ORG[2]+S*w+C*r*math.cos(t)

def axis_point(p):
    return sum((p[i]-ORG[i])*AX[i] for i in range(3))

def socket(c,ms):
    # True blind hole is continuous with the conical mouth and a closed circular bore floor.
    stations=((3.85,.0),(4.62,.29),(5.81,1.43),(6.80,3.51),(7.24,6.27),(7.18,8.54),
              (6.4,10.68),(5.45,12.35),(5.19,13.45),(4.83,13.78),(3.39,13.78),
              (1.54,13.78),(1.36,13.44),(1.011,12.45),(1.011,4.09),(.941,3.64),(.781,BORE_STOP))
    def make(st):return [[wxyz(r,math.tau*i/96.,w) for i in range(96)] for r,w in st]
    anchor=[[(ORG[0]+r*math.cos(math.tau*i/96.),ORG[1]+r*math.sin(math.tau*i/96.),z) for i in range(96)]
            for r,z in ((5.94,7.58),(6.78,7.82),(7.33,8.55),(7.27,9.02),(6.66,9.75),(5.46,9.83))]
    bands(c,"Shallow_removable_socket_seating_disc",anchor,ms[4],False,"metal")
    bands(c,SOCKET,make(stations),ms[5],False,"metal")
    rim=((3.58,13.61),(3.68,13.83),(3.57,14.04),(3.32,14.22),(1.75,14.22),
         (1.66,14.1),(1.53,13.75),(1.55,13.61))
    bands(c,COLLAR,make(rim),ms[6],True,"metal")

def glaze(out):
    m,b=mat(GLAZE,.466,(.186,.211,.131))
    n=2048;rng=np.random.default_rng(410092)
    a=np.arange(n,dtype=np.float32)/(n-1)
    x=a[None,:];y=a[:,None]
    cloudy=lattice(rng,20,n);grain=lattice(rng,127,n);fine=lattice(rng,512,n)
    r=np.sqrt(((x-.494)*.90)**2+((y-.519)*1.01)**2)
    pool=np.clip(1.-r/.63+.19*cloudy,0.,1.)
    speck=np.clip((grain*.34+fine*.68-.61)*4.8,0.,1.)
    lip=(.5+.5*np.cos(np.pi*np.clip(r/.46,0.,1.)))**1.15
    base=np.array((.405,.445,.341),dtype=np.float32)
    pool_rgb=np.array((.552,.584,.439),dtype=np.float32)
    rgb=(base[None,None,:]+(pool_rgb-base)[None,None,:]*(.53*pool+.41*lip)[...,None])+.041*cloudy[...,None]-.10*speck[...,None]
    rough=np.repeat((.47+.077*grain-.086*pool+.19*speck)[...,None],3,axis=2)
    height=.36+.15*cloudy+.10*grain-.27*speck
    dy,dx=np.gradient(height)
    normal=np.stack((-dx*.74,-dy*.74,np.ones_like(height)),axis=2)
    normal=normal/np.sqrt(np.sum(normal*normal,axis=2,keepdims=True))*.5+.5
    nt=m.node_tree
    with tempfile.TemporaryDirectory(prefix="h041_pbr_",dir=out) as tmp:
        for name,values,isrgb,slot in (("BaseColor",rgb,True,"Base Color"),("Roughness",rough,False,"Roughness"),("Normal",normal,False,"Normal")):
            path=Path(tmp)/(name+".png");png(path,values)
            im=bpy.data.images.load(str(path),check_existing=False);im.name="H041 Stoneware "+name+" 2K"
            im.colorspace_settings.name="sRGB" if isrgb else "Non-Color";im.pack()
            t=nt.nodes.new("ShaderNodeTexImage");t.image=im
            if name=="Normal":
                h=nt.nodes.new("ShaderNodeNormalMap");h.inputs["Strength"].default_value=.26
                nt.links.new(t.outputs["Color"],h.inputs["Color"]);nt.links.new(h.outputs["Normal"],b.inputs["Normal"])
            else:nt.links.new(t.outputs["Color"],b.inputs[slot])
    return m

def materials(out):
    return (mat(EARTH,.557,(.249,.152,.108),.035)[0],mat(RIM,.349,(.136,.166,.089),.047)[0],
            glaze(out),mat(UNG,.807,(.179,.103,.071))[0],mat(SHADE,.517,(.104,.076,.055),.43)[0],
            mat(BRZ,.407,(.289,.184,.101),.65)[0],mat(TRIM,.405,(.405,.272,.149),.67)[0])

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H041 Tidepool • raked single-stick incense and ceramic catch basin",sc.collection)
    c["references"]=list(REFS);c["scope"]="Visual instance only, with real blind bore and sloping catch tray."
    m=materials(a.out);t=collection("01 • Glazed stoneware and separate low foot",c)
    tray(t,m);footing(t,m)
    socket(collection("02 • Independent machined blind socket, seat and ferrule",c),m)
    bpy.context.view_layer.update();verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,export_materials="EXPORT",
                             export_image_format="AUTO")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def cast(o,p,d,limit=60.):
    inv=o.matrix_world.inverted()
    ok,q,*_=o.ray_cast(inv@Vector(tuple(x/1000. for x in p)),inv.to_3x3()@Vector(d),distance=limit/1000.)
    return tuple(1000.*v for v in o.matrix_world@q) if ok else None

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} parts, expected {EXPECTED}")
    out=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);vol=bm.calc_volume(signed=True)
            amin=min((f.calc_area() for f in bm.faces),default=0.)
            if bad or not o.data.uv_layers or vol<=0. or amin<1.e-14:
                raise ValueError(f"{n}: open={bad}, volume={vol}, min_face={amin}, UV={len(o.data.uv_layers)}")
            out.append((n,raw,bad,round(vol,15)))
        finally:bm.free()
    tr=obs[TRAY];s=obs[SOCKET];d=tuple(-v for v in AX)
    z=cast(tr,(1.85,0.,30.),(0,0,-1))[2]
    close(z,6.79,.085,"recessed actual ceramic catch floor")
    hi=cast(tr,(1.85,26.5,33.),(0,0,-1))[2]
    if hi-z<8.5:raise ValueError("catch wall is not raised around the floor")
    p=cast(s,wxyz(0.,0.,29.),d)
    q=cast(s,wxyz(1.5,math.pi*.5,29.),d)
    if p is None or q is None:raise ValueError("blind socket probe misses body")
    close(axis_point(p),BORE_STOP,.046,"actual blind bore floor")
    if axis_point(q)-axis_point(p)<9.4:raise ValueError("blind bore and outer shoulder cannot be the same plane")
    if cast(obs[COLLAR],wxyz(0.,0.,29.),d) is not None:
        raise ValueError("mouth ferrule blocks passage")
    probe=[]
    for w in (14.22,75.,125.,TIP):
        x,y,z=wxyz(0.,0.,w)
        p=cast(tr,(x,y,33.),(0,0,-1))
        if p is None or z-p[2]<10.:raise ValueError("stick projection misses the fixed catch basin")
        probe.append([round(x,3),round(z-p[2],3)])
    f=obs[FOOT]
    zmin=1000.*min((f.matrix_world@v.co).z for v in f.data.vertices)
    close(zmin,0.,.02,"true foot contact plane")
    return {"format":label,"passed":True,"parts":out,"catch_wall_above_floor_mm":round(hi-6.79,3),
            "blind_bore_length_mm":round(13.78-axis_point(cast(s,wxyz(0.,0.,29.),d)),3),
            "tilt_degrees":33.,"stick_projection_x_clearance_mm":probe}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        ims=[i for i in bpy.data.images if i.name.startswith("H041 Stoneware ")]
        if len(ims)!=3 or any(not i.packed_file or tuple(i.size)!=(2048,2048) for i in ims):
            raise ValueError("native 2K base/roughness/normal must be packed")
        d["packed_2K_maps"]=len(ims)
    else:
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB header")
            q=json.loads(p.read(k))
        im=q.get("images",[])
        if len(q.get("meshes",[]))!=EXPECTED or len(im)<3 or any("bufferView" not in d for d in im):
            raise ValueError("GLB must preserve independent geometry and packed images")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("missing GLB UV")
        d["glb_embedded_images"]=len(im)
    print("H041 QA "+json.dumps(d),flush=True)

def stage(sc,view):
    c=collection("Photo only • subdued slate tabletop",sc.collection)
    g,b=mat("Photo only • charcoal slate green rough table",.851,(.089,.125,.135))
    n=g.node_tree.nodes;l=g.node_tree.links
    t=n.new("ShaderNodeTexNoise");t.inputs["Scale"].default_value=72.;t.inputs["Detail"].default_value=2.5
    z=n.new("ShaderNodeValToRGB")
    z.color_ramp.elements[0].color=(.064,.084,.097,1.);z.color_ramp.elements[1].color=(.108,.145,.150,1.)
    l.new(t.outputs["Fac"],z.inputs[0]);l.new(z.outputs["Color"],b.inputs["Base Color"])
    coat_rect(c,"Photo-only slate table plane",-640.,640.,-491.,590.,-25.,-.29,g,r=11.4,ed=0.)
    if view=="use":
        wood,_=mat("Photo only • unlit umber incense stick",.785,(.177,.090,.045))
        t=((.744,SL),(.845,SL+.6),(.845,20.2),(.97,24.7),(1.00,75.2),(.944,145.7),(.85,TIP-.12),(.715,TIP))
        rows=[[wxyz(r,math.tau*i/28.,w) for i in range(28)] for r,w in t]
        bands(c,"Photo-only unlit incense visual fit witness",rows,wood,False,"metal")

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for d in p.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.72);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.16
    sc.world=bpy.data.worlds.new("Photo only • smoky low softbox environment");sc.world.use_nodes=True
    g=sc.world.node_tree.nodes["Background"]
    g.inputs["Color"].default_value=(.511,.563,.602,1.);g.inputs["Strength"].default_value=.31
    for label,pos,power,size,sy,color,focus in (
        ("warm angled key",(-.187,.135,.228),5.4,.136,.115,(1.,.873,.744),(-.023,0.,.012)),
        ("rim-side cool lift",(.212,.109,.168),2.8,.123,.127,(.857,.936,1.),(.044,0.,.012)),
        ("low warm bronze highlight",(-.104,-.09,.121),1.36,.098,.035,(1.,.926,.783),(-.073,0.,.022))):
        bpy.ops.object.light_add(type="AREA",location=pos);l=bpy.context.object
        l.name="Photo only • "+label;l.data.energy=power;l.data.shape="RECTANGLE"
        l.data.size=size;l.data.size_y=sy;l.data.color=color;aim(l,focus)
    if a.view=="hero":pos,look,zoom=(.103,.267,.156),(0.,0.,.011),.261
    elif a.view=="use":pos,look,zoom=(.061,.237,.158),(0.,0.,.043),.263
    elif a.view=="detail":pos,look,zoom=(-.018,.119,.093),(-.0739,-.001,.019),.068
    else:pos,look,zoom=(.078,.24,.063),(0.,0.,.012),.256
    bpy.ops.object.camera_add(location=pos);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0008;aim(cam,look)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli();{"build":build,"audit":audit,"render":render}[a.action](a)
