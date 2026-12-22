"""H049 • Bracken Arch, original plant-support trellis with true interlaced metal bands.
Functional typology references, not matching products:
https://www.esschertdesign.com/shop/en/indoor-plantensteun-geom-ass-py141
https://www.gardeners.com/products/jardin-pot-trellis
Decorative/model geometry; no soil anchorage, load, growing or outdoor durability claim.
Planter, soil and vine are render-only fit witnesses.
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
from h009_city_stroller import pipe
from h048_root_ledger_wall_propagation_rack import leaf

ID="H049"
REFS=("https://www.esschertdesign.com/shop/en/indoor-plantensteun-geom-ass-py141",
      "https://www.gardeners.com/products/jardin-pot-trellis")
FAMILY="H049 Bent Hardwood "
FLOOR=148.
SH=402.8
RISE=130.1
W0=104.4
WH=132.3
ZMIN=167.5
ZMAX=529.4
PITCH=69.
SLOW=.69
ZS=200.
PERIOD=PITCH/(2.*SLOW)
AMP=1.092
HALFDEPTH=1.039
BANDW=5.84
BOWL=FLOOR+.2
FIXED=12

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","planted","detail","base","installed"),default="hero")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("revision rNN/rNNN, size 320–3000, samples 4–256")
    p=a.project_root.resolve(strict=True)
    if not (p/"DOT_TASK.md").is_file() or not (p/"assets").is_dir():raise ValueError("real user project checkout required")
    a.asset=p/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=p/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        raise ValueError("asset and revision must stay under the local Studio path")
    return a

def ease(t):
    t=min(1.,max(0.,t))
    return t*t*t*(10.-15.*t+6.*t*t)

def outline(z):
    if z<SH:return W0+(WH-W0)*ease((z-FLOOR)/(SH-FLOOR))
    t=min(1.,max(0.,(z-SH)/RISE))
    return WH*math.sqrt(1.-t*t)

def edge_points():
    v=[(-outline(z),0.,z) for z in [FLOOR-4.+(SH-FLOOR+4.)*i/56. for i in range(56)]]
    v.extend((WH*math.cos(t),0.,SH+RISE*math.sin(t)) for t in [math.pi*(1.-i/99.) for i in range(100)])
    v.extend((outline(z),0.,z) for z in [SH-(SH-FLOOR+4.)*i/56. for i in range(1,57)])
    return v

def solid_as(c,n,mesh,m,f=lambda x,y,z:(x,y,z)):
    v,p,u=mesh
    return solid(n,[f(*a) for a in v],p,u,m,c,(0.,0.))

def ribbon_field(c,n,path,sections,uroll,m):
    # General thick profile sweep, real finite thickness and end faces.
    v=[];q=len(sections[0]);F=[];uv=[]
    lens=[0.]
    for a,b in zip(path,path[1:]):lens.append(lens[-1]+math.dist(a,b))
    for j,(s,items) in enumerate(zip(path,sections)):
        P=Vector(s)
        D=(Vector(path[min(j+1,len(path)-1)])-Vector(path[max(j-1,0)])).normalized()
        y=Vector((0.,1.,0.));normal=(y-D*D.dot(y)).normalized();side=normal.cross(D).normalized()
        v.extend(tuple(P+side*x+normal*d) for x,d in items)
    F.append(tuple(range(q-1,-1,-1)))
    uv.append(tuple((.5+.33*math.cos(math.tau*i/q),.5+.33*math.sin(math.tau*i/q)) for i in range(q-1,-1,-1)))
    for j in range(len(path)-1):
        a=j*q
        for i in range(q):
            k=(i+1)%q
            F.append((a+i,a+k,a+k+q,a+i+q))
            uv.append(((lens[j]/uroll,i/q),(lens[j]/uroll,(i+1)/q),
                       (lens[j+1]/uroll,(i+1)/q),(lens[j+1]/uroll,i/q)))
    F.append(tuple(range((len(path)-1)*q,len(path)*q)))
    uv.append(tuple((.5+.33*math.cos(math.tau*i/q),.5+.33*math.sin(math.tau*i/q)) for i in range(q)))
    o=solid(n,v,F,uv,m,c,(0.,0.))
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return o

def woodwork(c,ms):
    wood,bronze,bronze2,stake,tie,accent=ms
    p=edge_points();N=len(p)
    sec=[]
    for j in range(N):
        t=j/(N-1.)
        X=7.19+.53*math.sin(math.pi*t)
        Y=6.34+.82*math.sin(math.pi*t)
        sec.append([(X*math.cos(math.tau*k/20),Y*math.sin(math.tau*k/20)) for k in range(20)])
    ribbon_field(c,"Continuous_steam_bent_broad_ash_arch",p,sec,725.,wood)
    X1=W0+(WH-W0)*ease((ZMIN-FLOOR)/(SH-FLOOR))
    q=[(-X1+2.+(X1-2.)*2.*i/31.,0.,ZMIN-.37-2.47*math.cos(math.pi*(i-.5)/31.)) for i in range(32)]
    w=[(-5.7,-4.79),(5.7,-4.79),(6.34,-4.22),(6.34,4.22),(5.7,4.79),(-5.7,4.79),(-6.34,4.22),(-6.34,-4.22)]
    ribbon_field(c,"Closed_low_ash_trestle_cross_rail",q,[w]*len(q),385.,wood)

def clip_line(sign,k):
    def err(z):return outline(z)-2.6-abs(k*PITCH+sign*SLOW*(z-ZS))
    n=380
    q=[ZMIN+(ZMAX-ZMIN)*j/n for j in range(n+1)]
    good=[j for j,z in enumerate(q) if err(z)>=0.]
    if not good:return None
    a,b=good[0],good[-1]
    if len(good)!=b-a+1:raise ValueError("multiple clipped branches")
    def solve(a,b,pos):
        for _ in range(31):
            c=(a+b)*.5
            if (err(c)>=0.)==pos:b=c
            else:a=c
        return (a+b)*.5
    lo=q[a] if a==0 else solve(q[a-1],q[a],True)
    hi=q[b] if b==n else solve(q[b],q[b+1],False)
    return (lo,hi) if hi-lo>21. else None

def intervals():
    return [(s,k,*p) for s in (1,-1) for k in range(-8,9) if (p:=clip_line(s,k))]

def bandpos(s,k,z):
    return k*PITCH+s*SLOW*(z-ZS),s*AMP*math.cos(math.pi*(z-ZS)/PERIOD),z

def tag(s,k):return ("Ascending" if s>0 else "Descending")+f"_interwoven_diagonal_{k:+d}"

def endstock(c,ms):
    wood,bronze,bronze2,stake,tie,accent=ms
    V=[];F=[];U=[]
    for s,k,a,b in intervals():
        q=[bandpos(s,k,z) for z in [a+(b-a)*i/max(12,round((b-a)/4.1)) for i in range(max(12,round((b-a)/4.1))+1)]]
        k0=BANDW*.5;t=HALFDEPTH;e=.292
        xz=[(-k0+e,-t),(k0-e,-t),(k0,-t+e),(k0,t-e),(k0-e,t),(-k0+e,t),(-k0,t-e),(-k0,-t+e)]
        ribbon_field(c,tag(s,k),q,[xz]*len(q),323.,bronze if s>0 else bronze2)
        for z0 in (a,b):
            x,y,z=bandpos(s,k,z0)
            pr=circle(x,z,1.91,32)
            # Tiny top-set pins penetrate the boundary slat and make each strip editable.
            if abs(x)<outline(z)-5.:d=4.6
            else:d=6.29
            v,f,u=blank(pr,flat(d-.72),flat(d+.51))
            a0=len(V);V.extend((x,y,z) for x,z,y in v);F.extend(tuple(j+a0 for j in p) for p in f);U.extend(u)
    solid("Individual_flush_boundary_band_rivets",V,F,U,accent,c,(0.,0.))

def axial(c,n,x,y,rows,m,cap=True):
    N=72;v=[(x+r*math.cos(math.tau*i/N),y+r*math.sin(math.tau*i/N),z) for r,z in rows for i in range(N)]
    f=[]
    if cap:f.append(tuple(range(N-1,-1,-1)))
    for j in range(len(rows)-1 if cap else len(rows)):
        a=j*N;b=((j+1)%len(rows))*N
        for i in range(N):
            q=(i+1)%N
            f.append((a+i,a+q,b+q,b+i))
    if cap:f.append(tuple(range(len(v)-N,len(v))))
    u=[[(.5+v[i][0]/288.,v[i][2]/561.) for i in p] for p in f]
    o=solid(n,v,f,u,m,c,(0.,0.))
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return o

def footing(c,ms):
    wood,bronze,bronze2,stake,tie,accent=ms
    for s,n in ((-1.,"L"),(1.,"R")):
        x=s*W0
        axial(c,n+"_Deep_blunt_taper_stainless_soil_stake",x,0.,
              ((.68,0.),(1.46,.72),(2.44,3.82),(3.31,10.55),(3.71,21.4),(3.71,136.18),
               (3.52,142.14),(3.35,153.1),(3.02,155.83)),stake,True)
        axial(c,n+"_Bronze_wood_to_soil_stake_sleeve",x,0.,
              ((4.63,124.92),(5.18,125.31),(5.46,126.79),(5.5,141.18),(6.98,144.2),
               (7.01,151.99),(6.51,153.22),(4.1,153.22),(3.83,149.02),(3.83,126.08),(4.01,124.92)),
              bronze,False)
        axial(c,n+"_Higher_textured_soil_line_depth_collar",x,0.,
              ((4.29,141.35),(4.6,142.13),(4.62,144.85),(4.52,147.56),(3.78,148.22),(3.77,141.35)),
              accent,False)

def clasp(c,n,x,y,z,m):
    p=[]
    for j in range(42):
        a=math.radians(39.+285.*j/41.)
        p.append((x+7.13*math.cos(a),y+5.86*math.sin(a),z+.53*math.cos(a+.2)))
    pipe(c,n,p,1.07,m,False,reference=(0,0,1))

def clips(c,ms):
    for i,(s,k,t,j) in enumerate(((1,0,-1,1),(1,-2,-1,1),(1,-3,-1,2)),1):
        z=ZS+(j-k)*PERIOD;x=(k+j)*PITCH*.5
        clasp(c,"Reusable_open_stem_clip_"+str(i),x,3.75,z,ms[4])

def materials(out):
    timber=material_beech(out);timber.name="H049 warm bent ash • open trellis frame"
    for i in bpy.data.images:
        if i.name.startswith("H002 Beech "):i.name=i.name.replace("H002 Beech ",FAMILY)
    return (timber,mat("H049 warm chestnut • ascending interlace",.455,(.247,.153,.086),.60)[0],
            mat("H049 dark warm umber • alternating diagonal",.476,(.177,.109,.061),.61)[0],
            mat("H049 charcoal bronze steel • underground stake",.507,(.108,.10,.088),.54)[0],
            mat("H049 olive umber • soft plant clips",.689,(.104,.135,.081),.09)[0],
            mat("H049 muted pale bronze • knees and end fixings",.427,(.292,.205,.123),.63)[0])

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H049 Bracken Arch • pot-insert interwoven climbing plant trellis",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original model, independent composite trellis. The planted context is render-only."
    m=materials(a.out)
    woodwork(collection("01 • Ash arch and physical crossrail",c),m)
    endstock(collection("02 • Real alternating diagonal metal strips and pegs",c),m)
    footing(collection("03 • Blunt dual soil stakes and sleeves",c),m)
    clips(collection("04 • Independent open plant clips",c),m)
    bpy.context.view_layer.update();verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,
                             export_materials="EXPORT",export_image_format="AUTO")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def cast(o,p,d,lim=70.):
    inv=o.matrix_world.inverted()
    ok,q,*_=o.ray_cast(inv@Vector(tuple(x/1000. for x in p)),inv.to_3x3()@Vector(d),distance=lim/1000.)
    return tuple(1000.*x for x in o.matrix_world@q) if ok else None

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    k=FIXED+len(intervals())
    if len(obs)!=k or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} parts, expected {k}")
    out=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);vol=bm.calc_volume(signed=True)
            amin=min((p.calc_area() for p in bm.faces),default=0.)
            if bad or not o.data.uv_layers or vol<=0. or amin<1.e-14:
                raise ValueError(f"{n}: open={bad}, volume={vol}, min_face={amin}, UV={len(o.data.uv_layers)}")
            out.append((n,raw,bad,round(vol,14)))
        finally:bm.free()
    weave=[]
    for k,l in ((0,1),(-1,1),(-1,2),(-1,3)):
        z=ZS+(l-k)*PERIOD;x=(k+l)*PITCH*.5
        if tag(1,k) not in obs or tag(-1,l) not in obs:raise ValueError("crossing strip missing")
        a=cast(obs[tag(1,k)],(x,15.,z),(0,-1,0));b=cast(obs[tag(-1,l)],(x,15.,z),(0,-1,0))
        if a is None or b is None:raise ValueError("missing actual crossing at lattice")
        close(a[1]-b[1],2.*AMP*math.cos(math.pi*(z-ZS)/PERIOD),.045,"true alternating front/back lattice crossing")
        weave.append(round(a[1]-b[1],3))
    for n in ("L","R"):
        o=obs[n+"_Deep_blunt_taper_stainless_soil_stake"]
        lo=min((o.matrix_world@v.co).z for v in o.data.vertices)*1000.
        hi=max((o.matrix_world@v.co).z for v in o.data.vertices)*1000.
        close(lo,0.,.025,"actual stake depth endpoint")
        if hi<FLOOR+5.:raise ValueError("separate metal stand must connect above soil datum")
    return {"format":label,"passed":True,"parts":out,
            "alternating_true_weave_depth_mm":weave,"max_ground_insertion_mm":FLOOR,
            "open_diagonal_spans":len(intervals())}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        im=[i for i in bpy.data.images if i.name.startswith(FAMILY)]
        if len(im)!=3 or any(not i.packed_file or tuple(i.size)!=(2048,2048) for i in im):
            raise ValueError("three native packed hardwood 2K maps required")
        d["packed_native_hardwood_maps"]=len(im)
    else:
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB header")
            q=json.loads(p.read(k))
        im=q.get("images",[])
        if len(q.get("meshes",[]))!=len(d["parts"]) or len(im)<3 or any("bufferView" not in p for p in im):
            raise ValueError("GLB open lattice geometry and embedded hardwood images")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("GLB UVs missing")
        d["glb_embedded_hardwood_maps"]=len(im)
    print("H049 QA "+json.dumps(d),flush=True)

def vines(c):
    stem,_=mat("Photo only • cool green climbing stems",.611,(.178,.263,.102))
    foliage,_=mat("Photo only • young matte leaf green",.541,(.127,.278,.080))
    shade,_=mat("Photo only • sage leaves and cooler secondary",.508,(.225,.340,.103))
    vein,_=mat("Photo only • soft olive veins",.569,(.264,.337,.108))
    # Contact points sit at independent, actual lattice crossings for the installed witness.
    p=[(-63.,11.,147.),(-70.1,10.5,178.),(-94.,7.8,207.3),(-102.8,3.76,250.),
       (-69.3,3.19,300.),(-55.1,6.6,321.4),(-34.1,3.47,350.),(-3.6,4.84,393.1),
       (-.4,3.67,400.),(-33.91,3.61,450.),(-18.9,6.26,483.8)]
    pipe(c,"Photo only leafy vine seated in soil",p,1.96,stem,True)
    seq=[(1,-86.,219.,16.8),(2,-113.,240.,23.3),(3,-58.,278.,23.6),(4,-115.,319.,27.1),
         (5,-94.,354.,26.4),(6,-12.,377.,23.2),(7,-87.1,420.97,23.7),(8,-3.4,451.97,20.5),
         (9,-89.9,471.3,20.8),(10,-14.,520.8,16.9)]
    for j,(i,x,z,w) in enumerate(seq):
        a=p[i];b=(x+(.1 if x==a[0] else 0),a[1]+6.8,z)
        start=tuple(.77*q+.23*r for q,r in zip(a,b))
        pipe(c,f"Photo only climbing petiole {j+1:02d}",[a,start],.99,stem,False)
        leaf(c,f"Photo only intertwined climbing leaf {j+1:02d}",start,b,w,(foliage,shade)[j%2],vein)
    for i,(x,z) in enumerate(((-103.5,250.),(-69.,300.),(0.,400.)),1):
        q=[]
        for k in range(28):
            a=math.radians(12.+312.*k/27)
            q.append((x+3.57*math.cos(a),2.2+4.91*math.sin(a),z+1.78*math.sin(a)))
        pipe(c,f"Photo only stem fastening twine {i:02d}",q,.531,stem,False,reference=(0,0,1))

def stage(sc,planted,installed):
    c=collection("Photo only • linen gray floor and quiet wall",sc.collection)
    wall,_=mat("Photo only • smoke blue mineral wall",.876,(.114,.147,.153))
    floor,_=mat("Photo only • olive gray limestone slab",.845,(.174,.184,.169))
    coat_rect(c,"Photo basalt matte ground",-1593.,1593.,-710.,1290.,-46.,-.4,floor,r=14.4,ed=0.)
    coat_rect(c,"Photo muted clay-slate wall",-1390.,1390.,-382.,-347.,-1.,1120.,wall,r=13.6,ed=0.)
    if planted:
        pot,_=mat("Photo only • matte low-fired sepia terracotta pot",.809,(.244,.128,.087))
        soil,_=mat("Photo only • cocoa pot soil",.927,(.087,.061,.046))
        axial(c,"Photo only rounded stoneware planter",0.,3.,
              ((96.,1.),(112.,3.),(120.,8.2),(126.,16.9),(136.,73.5),(146.,127.),(149.5,151.2),
               (150.7,157.8),(147.5,161.74),(141.82,161.74),(140.4,157.32),(140.3,149.2),
               (136.,117.),(123.,57.3),(113.,16.22),(104.22,11.0)),pot,True)
        axial(c,"Photo only fully independent soil datum disk",0.,3.,
              ((111.,12.),(124.,64.),(134.,115.),(139.8,146.3),(138.9,BOWL)),soil,True)
        vines(c)
    if installed:
        edge,_=mat("Photo only • dark earthy doorway jamb",.834,(.133,.096,.071))
        coat_rect(c,"Photo jamb left edge",-373.,-341.,-349.,-311.,-.5,932.,edge,r=4.7,ed=0.)
        coat_rect(c,"Photo base molding",-1031.,1100.,-349.,-328.,-.3,36.,edge,r=4.9,ed=0.)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;stage(sc,a.view in ("planted","installed"),a.view=="installed")
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for d in p.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(1.03 if a.view in ("hero","planted","installed") else .77))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.26
    sc.world=bpy.data.worlds.new("Photo only • shaded fern-green room");sc.world.use_nodes=True
    g=sc.world.node_tree.nodes["Background"];g.inputs["Color"].default_value=(.488,.558,.585,1.)
    g.inputs["Strength"].default_value=.39
    for label,p,w,X,Y,col,aimat in (
        ("Warm guiding light for formed ash",(-.416,.502,.681),29.,.296,.579,(1.,.882,.742),(0.,0.,.258)),
        ("Softer bronze side highlight",(.384,.411,.596),15.8,.233,.449,(.894,.943,1.),(.036,.012,.315)),
        ("Narrow upper rim glint",(.056,-.113,.658),10.3,.189,.327,(1.,.935,.85),(.008,.008,.378)),
        ("Metal tip fill",(.169,.267,.192),6.12,.172,.205,(.954,.981,1.),(.068,.004,.083))):
        bpy.ops.object.light_add(type="AREA",location=p);l=bpy.context.object;l.name="Photo only • "+label
        l.data.energy=w;l.data.shape="RECTANGLE";l.data.size=X;l.data.size_y=Y;l.data.color=col;aim(l,aimat)
    if a.view=="hero":pos,look,zoom=(.188,.885,.401),(.0,0.,.266),.550
    elif a.view=="planted":pos,look,zoom=(.124,.895,.432),(0.,.006,.272),.568
    elif a.view=="detail":pos,look,zoom=(.092,.345,.402),(.025,.003,.345),.196
    elif a.view=="base":pos,look,zoom=(.181,.437,.289),(.013,.006,.104),.315
    else:pos,look,zoom=(.152,1.013,.480),(.012,.002,.283),.677
    bpy.ops.object.camera_add(location=pos);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0009;aim(cam,look)
    sc.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli();{"build":build,"audit":audit,"render":render}[a.action](a)
