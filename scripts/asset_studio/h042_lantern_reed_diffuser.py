"""H042 • Lantern Reed, original flameless capillary home diffuser.
First-party function references (not matching product):
https://apothekeco.com/collections/flameless-fragrance/products/vanilla-cream-reed-diffuser
https://www.rituals.com/en-gb/imperial-rose-refill-fragrance-sticks-900ml-1117998.html
The seven open-pore solids, refill mouth, cavity and fill surface are represented
as real geometry. No fragrance formula, safety claim or diffusion prediction.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png,solid
from h002_boot_jack import close
from h003_mailbox import coat_rect

ID="H042"
REFS=("https://apothekeco.com/collections/flameless-fragrance/products/vanilla-cream-reed-diffuser",
      "https://www.rituals.com/en-gb/imperial-rose-refill-fragrance-sticks-900ml-1117998.html")
GLASS="Real_hollow_pressed_glass_flask"
OIL="Independent_golden_fill_and_meniscus"
PULL="Removable_burnished_collar_over_open_neck"
INSERT="Separate_open_reed_bushing_gasket"
RNAME="Porous_capillary_rattan_reed_"
PORENAME="H042 Rattan "
N=120
SUB=5
SECT=6
CR=.27
HA=.107
HM=.673
EXPECTED=11
SPEC=((8.,4.8,10.21,284.,38.,1.44,5.),(59.,4.2,10.28,263.,32.,1.36,-2.8),
      (111.,4.7,10.39,298.,52.,1.42,5.2),(164.,4.8,10.19,281.,33.,1.39,-4.3),
      (218.,4.5,10.31,315.,43.,1.48,4.6),(272.,4.6,10.35,273.,25.,1.38,5.4),
      (320.,4.55,10.27,307.,43.,1.40,-6.8))

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","neck","backlit","refill","pore"),default="hero")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("revision rNN/rNNN, size 320–3000, samples 4–256")
    p=a.project_root.resolve(strict=True)
    if not (p/"DOT_TASK.md").is_file() or not (p/"assets").is_dir():raise ValueError("actual user project checkout required")
    a.asset=p/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=p/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        raise ValueError("local-only Studio output")
    return a

def squircle(a,b,p,z,theta):
    c,s=math.cos(theta),math.sin(theta)
    return a*math.copysign(abs(c)**p,c),b*math.copysign(abs(s)**p,s),z

def turn(c,n,m,stations,cyclic=False):
    rows=[[squircle(a,b,p,z,math.tau*j/N) for j in range(N)] for a,b,p,z in stations]
    v=[p for seq in rows for p in seq];f=[];u=[]
    if not cyclic:
        f.append(tuple(range(N-1,-1,-1)))
        u.append([(.5+v[i][0]/100.,.5+v[i][1]/80.) for i in f[-1]])
    for i in range(len(rows) if cyclic else len(rows)-1):
        a=i*N;b=((i+1)%len(rows))*N
        for k in range(N):
            l=(k+1)%N
            f.append((a+k,a+l,b+l,b+k))
            u.append(((k/N,v[a+k][2]/113.),((k+1)/N,v[a+l][2]/113.),
                      ((k+1)/N,v[b+l][2]/113.),(k/N,v[b+k][2]/113.)))
    if not cyclic:
        f.append(tuple(range((len(rows)-1)*N,len(rows)*N)))
        u.append([(.5+v[i][0]/100.,.5+v[i][1]/80.) for i in f[-1]])
    o=solid(n,v,f,u,m,c,(0.,0.))
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return o

def flask(c,m):
    station=((22.5,14.8,.74,2.95),(30.7,20.8,.63,2.85),(36.5,25.2,.60,1.61),
             (39.65,27.36,.57,.62),(41.62,29.66,.54,0.),(42.6,30.65,.54,.63),
             (44.42,31.96,.54,2.68),(45.23,32.79,.55,5.31),(45.54,33.13,.55,9.11),
             (45.45,33.11,.55,16.2),(45.23,33.09,.55,37.8),(44.99,32.87,.56,56.5),
             (44.21,32.34,.57,65.79),(42.4,30.99,.59,71.4),(38.57,28.78,.64,77.29),
             (32.42,24.9,.72,82.93),(25.84,20.76,.82,86.77),(20.01,17.66,.92,88.94),
             (16.1,15.46,.99,91.93),(14.71,14.71,1.,94.3),(14.66,14.66,1.,97.3),
             (15.29,15.29,1.,98.4),(15.38,15.38,1.,101.8),(14.43,14.43,1.,103.28),
             (11.29,11.29,1.,103.32),(10.66,10.66,1.,102.5),(10.46,10.46,1.,96.9),
             (10.47,10.47,1.,94.1),(11.15,11.15,1.,91.04),(15.31,14.52,.98,88.11),
             (22.41,18.17,.84,84.39),(28.87,21.99,.74,80.7),(34.53,25.6,.66,75.71),
             (38.16,27.07,.6,69.33),(39.85,28.24,.57,63.14),(40.55,28.7,.56,56.51),
             (40.92,29.05,.55,42.4),(41.03,29.22,.55,20.54),(40.52,28.59,.55,13.43),
             (39.25,27.66,.58,10.72),(36.0,24.13,.61,9.83),(27.1,17.6,.67,9.75),
             (11.6,7.92,.77,10.12))
    return turn(c,GLASS,m,station)

def fill(c,m):
    st=((29.5,19.4,.65,10.92),(34.94,23.1,.62,11.39),(37.54,25.12,.59,12.24),
        (39.06,27.11,.56,15.1),(39.91,28.08,.55,22.),(39.90,28.04,.55,38.56),
        (39.53,27.96,.56,48.85),(39.36,27.72,.56,55.64),(39.25,27.66,.56,56.61),
        (39.05,27.53,.56,57.06),(38.52,27.1,.56,56.99),(37.29,26.16,.56,56.55),
        (35.01,24.46,.56,56.38),(27.84,19.33,.60,56.33),(8.04,5.62,.72,56.32))
    return turn(c,OIL,m,st)

def collar(c,a,b):
    def rings(seq):return [(r,r,1.,z) for r,z in seq]
    turn(c,PULL,a,rings(((14.91,95.41),(15.43,95.33),(16.18,96.14),(16.93,97.36),
                        (17.26,98.17),(17.26,101.12),(17.08,103.73),(16.79,104.41),
                        (16.76,105.48),(16.58,106.06),(15.13,107.39),(14.42,107.65),
                        (9.18,107.65),(8.95,107.17),(8.95,104.02),(10.71,103.18),
                        (11.05,102.85),(15.54,102.85),(15.63,98.17),(14.93,96.77))),True)
    turn(c,INSERT,b,rings(((10.09,102.9),(10.36,103.4),(10.13,104.01),(9.10,104.51),
                         (8.8,105.93),(8.65,105.81),(8.45,104.8),(8.45,103.33),(8.83,102.9))),True)

def unit(a):
    d=math.sqrt(sum(x*x for x in a))
    return tuple(x/d for x in a)

def cross(a,b):
    return a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]

def center(r,z):
    ang,rs,b,t,splay,rr,warp=r
    tr=math.radians(ang);q=max(0.,(z-106.)/(t-106.))
    reach=rs+(z-b)*.0121+splay*q**1.62
    shear=warp*q**2
    return math.cos(tr)*reach-math.sin(tr)*shear,math.sin(tr)*reach+math.cos(tr)*shear,z

def basis(r,z):
    lo=center(r,z-.1);hi=center(r,z+.1)
    t=unit(tuple(b-a for a,b in zip(lo,hi)))
    y=unit(cross(t,(1.,0.,0.)));x=unit(cross(y,t))
    return x,y,t

def micro_pattern():
    # Circular six-sector O-grid, one radial lumen per sector and a shared central lumen.
    k=SUB*SECT
    ring=tuple(-math.pi/SECT+math.tau*j/k for j in range(k))
    p0=[(math.cos(t),math.sin(t)) for t in ring]
    p1=[(CR*x,CR*y) for x,y in p0]
    p2=[((1.+CR)*.5*p0[i*SUB][0],(1.+CR)*.5*p0[i*SUB][1]) for i in range(SECT)]
    points=p0+p1+p2;outer=list(range(k));inner=list(range(k,2*k));channels=[];cells=[]
    for i in range(SECT):
        a=i*SUB;b=(i+1)*SUB
        rim=[j%k for j in range(a,b+1)]+[2*k+(i+1)%SECT]+[k+j%k for j in range(b,a-1,-1)]+[2*k+i]
        q=math.tau*i/SECT;cx=HM*math.cos(q);cy=HM*math.sin(q)
        hole=[]
        for j in rim:
            x,y=points[j];u=math.atan2(y-cy,x-cx)
            hole.append(len(points));points.append((cx+HA*math.cos(u),cy+HA*math.sin(u)))
        cells.append((rim,hole));channels.append(hole)
    return points,outer,inner,channels,cells

def reed_mesh(r,idx):
    p,outer,inner,chan,cells=micro_pattern()
    low,high,rad=r[2],r[3],r[5]
    sec=[];seg=37
    for j in range(seg):
        t=j/(seg-1);z=low+(high-low)*t
        radius=rad*(.999-.10*t+.016*math.sin(t*math.tau+idx*.72)*math.sin(math.pi*t))
        x,y,d=basis(r,z);sec.append((center(r,z),radius,x,y,z))
    v=[];f=[];u=[];known={}
    def vert(k,i):
        lookup=(k,i)
        if lookup not in known:
            c,r,a,b,z=sec[k];x,y=p[i]
            known[lookup]=len(v);v.append(tuple(c[j]+r*(x*a[j]+y*b[j]) for j in range(3)))
        return known[lookup]
    for seq in (outer,inner,*chan):
        for k in range(seg-1):
            for i,a in enumerate(seq):
                j=(i+1)%len(seq);b=seq[j]
                f.append((vert(k,a),vert(k,b),vert(k+1,b),vert(k+1,a)))
                u.append(((i/len(seq),(sec[k][4]-low)/191.+.13*idx),
                          ((i+1)/len(seq),(sec[k][4]-low)/191.+.13*idx),
                          ((i+1)/len(seq),(sec[k+1][4]-low)/191.+.13*idx),
                          (i/len(seq),(sec[k+1][4]-low)/191.+.13*idx)))
    smooth=len(f)
    for k in (0,seg-1):
        for border,hole in cells:
            for i in range(len(border)):
                j=(i+1)%len(border);corners=(border[i],border[j],hole[j],hole[i])
                f.append(tuple(vert(k,n) for n in corners))
                u.append([(.5+p[i][0]*.405,.5+p[i][1]*.405) for i in corners])
    return v,f,u,smooth

def reed_texture(out):
    m,b=mat("H042 honey-oat • fine rattan bundles",.624,(.389,.266,.147))
    n=2048;rng=np.random.default_rng(420184)
    q=np.arange(n,dtype=np.float32)/n;x=q[None,:];y=q[:,None]
    thin=(.58*np.sin(math.tau*x*145.+1.4*np.cos(math.tau*y*3.))+.33*np.cos(math.tau*x*63.+1.1*np.sin(math.tau*y*5.)))
    cloud=lattice(rng,56,n);grit=lattice(rng,353,n)
    bark=np.clip((thin+.38*cloud-.61)*1.66,0.,1.)
    rgb=np.array((.708,.586,.404),dtype=np.float32)[None,None,:]+(.055*cloud-.126*bark+.035*grit)[...,None]
    rough=np.repeat((.64+.11*bark+.075*cloud)[...,None],3,axis=2)
    alt=.5+.26*thin+.16*cloud+.14*grit
    dy,dx=np.gradient(alt);normal=np.stack((-dx*.92,-dy*.22,np.ones_like(dx)),axis=2)
    normal=normal/np.sqrt(np.sum(normal*normal,axis=2,keepdims=True))*.5+.5
    nt=m.node_tree
    with tempfile.TemporaryDirectory(prefix="h042_rattan_",dir=out) as tmp:
        for name,arr,isrgb,slot in (("BaseColor",rgb,True,"Base Color"),("Roughness",rough,False,"Roughness"),("Normal",normal,False,"Normal")):
            path=Path(tmp)/(name+".png");png(path,arr)
            im=bpy.data.images.load(str(path),check_existing=False);im.name=PORENAME+name+" 2K"
            im.colorspace_settings.name="sRGB" if isrgb else "Non-Color";im.pack()
            t=nt.nodes.new("ShaderNodeTexImage");t.image=im
            if name=="Normal":
                k=nt.nodes.new("ShaderNodeNormalMap");k.inputs["Strength"].default_value=.31
                nt.links.new(t.outputs["Color"],k.inputs["Color"]);nt.links.new(k.outputs["Normal"],b.inputs["Normal"])
            else:nt.links.new(t.outputs["Color"],b.inputs[slot])
    return m

def optical(name,color,rough,ior):
    m,b=mat(name,rough,color)
    b.inputs["Transmission Weight"].default_value=1.;b.inputs["IOR"].default_value=ior
    return m

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H042 Lantern Reed • passive rattan capillary diffuser",sc.collection)
    c["references"]=list(REFS);c["scope"]="Concept visualization only. Geometry does not imply tested wicking or formulas."
    s=collection("01 • Refillable glass vessel and independent fill",c)
    t=collection("02 • Open collar and reed gasket",c)
    u=collection("03 • Seven individually editable open-pore reeds",c)
    flask(s,optical("H042 Old honey • pressed glass outer jacket",(.845,.648,.449),.129,1.46))
    fill(s,optical("H042 Golden maple • transparent separate fill",(.907,.702,.359),.119,1.438))
    collar(t,mat("H042 soft umber • brushed brass collar",.385,(.282,.194,.126),.62)[0],
           mat("H042 graphite • removable bore gasket",.752,(.069,.053,.045))[0])
    m=reed_texture(a.out)
    for i,r in enumerate(SPEC,1):
        v,f,uv,smooth=reed_mesh(r,i)
        o=solid(RNAME+f"{i:02d}",v,f,uv,m,u,(0.,0.))
        o["integral_capillary_lumens"]=SECT+1
        for p in o.data.polygons:p.use_smooth=p.index<smooth
    bpy.context.view_layer.update();verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,export_materials="EXPORT",
                             export_image_format="AUTO")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def cast(o,p,d,limit=95.):
    inv=o.matrix_world.inverted()
    ok,q,*_=o.ray_cast(inv@Vector(tuple(x/1000. for x in p)),inv.to_3x3()@Vector(d),distance=limit/1000.)
    return tuple(1000.*x for x in o.matrix_world@q) if ok else None

def stem_clearance():
    values=[]
    for z in (21.6,39.,58.,92.,103.33,105.5,107.65,155.,218.):
        p=[(center(r,z),r[5]) for r in SPEC if z>=r[2] and z<=r[3]]
        gap=min(math.dist(a,b)-r-s for j,(a,r) in enumerate(p) for b,s in p[:j])
        wall=8.45-max(math.hypot(a[0],a[1])+r for a,r in p) if 102.9<=z<=107.65 else None
        if gap<.34 or (wall is not None and wall<.15):raise ValueError("intersecting rattan shank")
        values.append((z,round(gap,3),None if wall is None else round(wall,3)))
    return values

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} parts, expected {EXPECTED}")
    checks=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);vol=bm.calc_volume(signed=True)
            amin=min((f.calc_area() for f in bm.faces),default=0.)
            if bad or not o.data.uv_layers or vol<=0. or amin<1.e-14:
                raise ValueError(f"{n}: open={bad}, vol={vol}, min_face={amin}, UV={len(o.data.uv_layers)}")
            e=len(bm.verts)-len(bm.edges)+len(bm.faces)
            if n.startswith(RNAME) and e!=2-2*(SECT+1):raise ValueError(f"{n}: capillary network topology {e}")
            checks.append((n,raw,bad,round(vol,14),e))
        finally:bm.free()
    g=obs[GLASS];o=obs[OIL]
    p=cast(g,(0.,0.,107.),(0,0,-1),129.)
    if p is None:raise ValueError("missing actual vessel floor")
    close(p[2],10.12,.07,"open bottle neck to interior floor")
    for n in (PULL,INSERT):
        if cast(obs[n],(0.,0.,111.),(0,0,-1)) is not None:raise ValueError("fillable bore occluded")
    z=46.
    q=cast(g,(0.,0.,z),(1,0,0));t=cast(g,(66.,0.,z),(-1,0,0))
    if q is None or t is None or not 3.9<t[0]-q[0]<4.8:
        raise ValueError("missing thick glass shell")
    p=cast(o,(0.,0.,84.),(0,0,-1))
    if p is None:raise ValueError("missing visible liquid meniscus")
    close(p[2],56.32,.08,"separate refill solution surface")
    for i,r in enumerate(SPEC,1):
        u,v,t=basis(r,r[3]);p=center(r,r[3])
        tube=obs[RNAME+f"{i:02d}"];direction=tuple(-x for x in t)
        start=tuple(p[k]+.35*t[k] for k in range(3))
        if cast(tube,start,direction,.64) is not None:
            raise ValueError("central open capillary tip occluded")
        offsets=(.48,.673)
        a,b=[tuple(start[k]+r[5]*.9*o*u[k] for k in range(3)) for o in offsets]
        if cast(tube,a,direction,.65) is None or cast(tube,b,direction,.65) is not None:
            raise ValueError("side lumen or solid web not discernible")
    return {"format":label,"passed":True,"parts":checks,"cavity_floor_mm":10.12,"inner_liquid_z_mm":56.32,
            "reed_clearances":stem_clearance(),"through_lumens_per_reed":SECT+1}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        im=[i for i in bpy.data.images if i.name.startswith(PORENAME)]
        if len(im)!=3 or any(not i.packed_file or tuple(i.size)!=(2048,2048) for i in im):
            raise ValueError("three reed maps must be packed in the native file")
        d["packed_rattan_maps"]=len(im)
    else:
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB header")
            q=json.loads(p.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("images",[]))<3 or any("bufferView" not in i for i in q["images"]):
            raise ValueError("GLB geometry or packed map count")
        tr=[m.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0.) for m in q.get("materials",[])]
        if sum(x>.9 for x in tr)!=2:raise ValueError("clear fill and glass transmission must survive GLB")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("GLB UV data missing")
        d["glb_transmitting_and_embedded"]=[2,len(q["images"])]
    print("H042 QA "+json.dumps(d),flush=True)

def stage(sc,back):
    c=collection("Photo only • dark slate blue table",sc.collection)
    floor,_=mat("Photo only • blue umber matte background",.873,(.105,.125,.148))
    wall,_=mat("Photo only • cool shaded limewash",.868,(.086,.101,.122))
    coat_rect(c,"Photo slate table",-575.,575.,-366.,612.,-26.,-.44,floor,r=12.3,ed=0.)
    coat_rect(c,"Photo seamless back wall",-449.,449.,-258.,-234.,-2.,536.,wall,r=9.5,ed=0.)
    if back:
        z,b=mat("Photo only • soft amber lightbox witness",.883,(.242,.2,.162))
        b.inputs["Emission Color"].default_value=(.59,.45,.311,1.)
        b.inputs["Emission Strength"].default_value=.29
        coat_rect(c,"Photo softly lit panel behind glass",-91.,96.,-185.,-162.,-2.,149.,z,r=7.3,ed=0.)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;stage(sc,a.view=="backlit")
    if a.view=="refill":
        for o in list(sc.objects):
            if o.name.startswith(RNAME):bpy.data.objects.remove(o,do_unlink=True)
            elif o.name==PULL:o.location.x+=.079;o.location.z-=.09533
            elif o.name==INSERT:o.location.x+=.115;o.location.z-=.1029
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.transmission_bounces=13;sc.cycles.max_bounces=15
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for d in p.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(.88 if a.view=="hero" else .76))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.22
    world=bpy.data.worlds.new("Photo only • low ash-blue gloss fill");sc.world=world
    world.use_nodes=True;g=world.node_tree.nodes["Background"];g.inputs["Color"].default_value=(.495,.538,.593,1.)
    g.inputs["Strength"].default_value=.34
    for label,pos,w,sz,sy,col,look in (
        ("Warm glass key",(-.14,.158,.243),7.6,.13,.208,(1.,.872,.728),(0.,0.,.089)),
        ("Gold through open glass",(.052,-.145,.109),9.1 if a.view=="backlit" else 4.1,.103,.163,(1.,.819,.644),(.005,.011,.050)),
        ("Soft reed edge",(.158,.137,.291),5.9,.116,.166,(.884,.945,1.),(.0,.007,.171)),
        ("Tighter raised cut end",(-.067,.074,.401),.77,.053,.056,(1.,.881,.739),(-.047,-.021,.294))):
        bpy.ops.object.light_add(type="AREA",location=pos);l=bpy.context.object;l.name="Photo only • "+label
        l.data.energy=w;l.data.shape="RECTANGLE";l.data.size=sz;l.data.size_y=sy;l.data.color=col;aim(l,look)
    if a.view=="hero":pos,focus,zoom=(.176,.358,.228),(0.,.003,.155),.390
    elif a.view=="neck":pos,focus,zoom=(.074,.096,.167),(.002,.002,.111),.086
    elif a.view=="backlit":pos,focus,zoom=(.032,.308,.156),(0.,-.008,.080),.194
    elif a.view=="refill":pos,focus,zoom=(.097,.205,.173),(.037,.003,.047),.222
    else:
        r=SPEC[4];p0=center(r,r[3])
        focus=tuple(x/1000. for x in p0)
        pos=(focus[0]+.012,focus[1]+.020,focus[2]+.032);zoom=.018
    bpy.ops.object.camera_add(location=pos);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.00041;aim(cam,focus)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli();{"build":build,"audit":audit,"render":render}[a.action](a)
