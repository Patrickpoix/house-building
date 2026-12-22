"""H043 • Orchard Quiet, original hanging lavender sachet and sealed dry insert.
Typology references (no borrowed decoration):
https://www.terrebleu.ca/products/fennario-lavender-sachets
https://www.norwoodlavenderfarm.com/store/p129/Wholesale_Sachet_Bags.html
Dry aromatic textile, not a soap saver, vaporizer, medicine, or carrying bag.
"""
import argparse,json,math,random,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat,rounded
from h003_mailbox import coat_rect
from h004_house_number import circle
from h009_city_stroller import catm

ID="H043"
REFS=("https://www.terrebleu.ca/products/fennario-lavender-sachets",
      "https://www.norwoodlavenderfarm.com/store/p129/Wholesale_Sachet_Bags.html")
FRONT="Front_linen_outer_panel_with_spring_drape"
BACK1="Back_upper_crossover_envelope_panel"
BACK2="Back_lower_crossover_envelope_panel"
IFR="Sealed_inner_dry_insert_front_cheesecloth"
IBK="Sealed_inner_dry_insert_back_cheesecloth"
HANG="Wide_woven_hanging_loop_closed_at_seam"
MOUTH="03 • Closed dry botanical insert"
TEX="H043 Linen "
EXPECTED=19
RIBBON=((-8.2,.04,90.4),(-10.0,.42,102.4),(-9.2,.70,115.8),
        (-6.14,1.34,122.78),(-.8,1.67,125.6),(5.22,1.21,123.6),
        (8.9,.78,117.4),(9.69,.52,105.67),(7.85,.02,90.2))
BASE=(-1.1,-.5)

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","detail","drawer","insert"),default="hero")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("revision rNN/rNNN, size 320–3000 and samples 4–256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():raise ValueError("actual user project checkout required")
    a.asset=root/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        raise ValueError("asset must remain in local Studio")
    return a

def pos(u,v):
    a=max(0.,(abs(v)-.666)/.334)
    b=max(0.,(abs(u)-.774)/.226)
    x=42.7*u*(1.-.124*a*a)*(1.-.031*v)+.63*math.sin(math.pi*v)
    z=47.64+47.46*v*(1.-.116*b*b)+.65*u*(1.-v*v)
    return x,z

def puff(u,v):
    return max(0.,1.-abs(u)**2.56)*max(0.,1.-abs(v)**2.54)

def uy(u,v,front=True):
    q=puff(u,v)
    s=(.39*math.sin(7.6*math.pi*v+2.9*u)*math.exp(-((1.-abs(u))/.20)**2)+
       .30*math.sin(6.8*math.pi*u+2.0*v)*math.exp(-((1.-abs(v))/.21)**2))
    y=.75+(9.48 if front else 7.31)*q**.63+s*(.45+.55*q)
    return y if front else -y

def offset_v(u):return .39+.11*u+.048*math.sin(math.pi*u)
def seam_lo(u):return offset_v(u)-.092
def seam_hi(u):return offset_v(u)+.086

def at(u,v,kind):
    x,z=pos(u,v)
    if kind=="front":return x,uy(u,v,True),z
    if kind=="upper":return x,uy(u,v,False)-.63*max(0.,1.-(v-seam_lo(u))/.41),z
    if kind=="lower":return x,uy(u,v,False)+.36*max(0.,1.-(seam_hi(u)-v)/.44),z
    x,z=pos(.803*u,.833*v-.052)
    q=puff(u,v)
    y=(.44+5.78*q**.60)*(1. if kind=="inner_f" else -1.)
    return x,y,z

def sheet(c,n,kind,m,nx=51,nz=47):
    v=[];f=[];a=nx*nz
    front=kind in ("front","inner_f")
    k=.585 if kind in ("front","upper","lower") else .465
    for t in (0.,k):
        for j in range(nz):
            vv=j/(nz-1)
            for i in range(nx):
                u=2.*i/(nx-1)-1.
                if kind=="upper":v0=seam_lo(u);v1=1.
                elif kind=="lower":v0=-1.;v1=seam_hi(u)
                else:v0,v1=-1.,1.
                x,y,z=at(u,v0+(v1-v0)*vv,kind)
                v.append((x,y-t*(1. if front else -1.),z))
    for d in (0,a):
        for j in range(nz-1):
            for i in range(nx-1):
                k=d+j*nx+i;f.append((k,k+1,k+1+nx,k+nx))
    for j in (0,nz-1):
        for i in range(nx-1):
            k=j*nx+i;f.append((k,k+1,k+1+a,k+a))
    for i in (0,nx-1):
        for j in range(nz-1):
            k=j*nx+i;f.append((k,k+nx,k+nx+a,k+a))
    uv=[[(.5+v[i][0]/89.,v[i][2]/97.) for i in p] for p in f]
    o=solid(n,v,f,uv,m,c,(0.,0.))
    for p in o.data.polygons:p.use_smooth=p.index<2*(nx-1)*(nz-1)
    return o

def loopuv(s=.991,count=36):
    return [(x*s,y*s) for x,y in
            [(-1.+2.*i/count,-1.) for i in range(count)]+
            [(1.,-1.+2.*i/count) for i in range(count)]+
            [(1.-2.*i/count,1.) for i in range(count)]+
            [(-1.,1.-2.*i/count) for i in range(count)]]

def strand(paths,radius,closed=False,sides=10):
    v=[];f=[];u=[]
    for path in paths:
        n=len(path);a=len(v)
        for k,p in enumerate(path):
            lo=path[(k-1)%n] if closed else path[max(0,k-1)]
            hi=path[(k+1)%n] if closed else path[min(n-1,k+1)]
            d=(Vector(hi)-Vector(lo)).normalized()
            w=Vector((0.,1.,0.))
            x=(w-d*d.dot(w)).normalized();y=d.cross(x)
            for i in range(sides):
                h=math.tau*i/sides
                v.append(tuple(Vector(p)+radius*(math.cos(h)*x+math.sin(h)*y)))
        for k in range(n if closed else n-1):
            b=a+sides*k;q=a+sides*((k+1)%n)
            for i in range(sides):
                j=(i+1)%sides
                f.append((b+i,b+j,q+j,q+i))
                u.append(((i/sides,k/31.),((i+1)/sides,k/31.),((i+1)/sides,(k+1)/31.),(i/sides,(k+1)/31.)))
        if not closed:
            for k in (0,n-1):
                f.append(tuple(a+sides*k+i for i in range(sides)))
                u.append(tuple((.5+.31*math.cos(math.tau*i/sides),.5+.31*math.sin(math.tau*i/sides)) for i in range(sides)))
    return v,f,u

def thread(c,n,paths,r,m,closed=False,sides=10):
    o=solid(n,*strand(paths,r,closed,sides),m,c,(0.,0.))
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return o

def embroidery(c,m):
    linen,tape,bind,stem,bud,bud2,paper,dried,dried2=m
    def on(u,v,d=.27):
        x,y,z=at(u,v,"front")
        return x,y+d,z
    x0,y0=BASE
    raw=[((-.191,-.63),(-.245,-.28),(-.305,.22),(-.332,.55)),
         ((-.108,-.56),(-.087,-.18),(-.016,.36),(.027,.65)),
         ((-.026,-.60),(.187,-.11),(.282,.25),(.311,.535))]
    def interp(seq,t):
        a,b,c,d=seq;s=1.-t
        return tuple(s*s*s*a[i]+3.*s*s*t*b[i]+3.*s*t*t*c[i]+t*t*t*d[i] for i in range(2))
    thread(c,"Hand_guided_stitched_olive_lavender_stems",
           [[on(*interp(seq,j/32.),.31) for j in range(33)] for seq in raw],.265,stem)
    leaves=[]
    for j,seq in enumerate(raw):
        for k,t in enumerate((.24,.46,.61)):
            u,v=interp(seq,t)
            for s in (-1,1):
                leaves.append([on(u+s*(.125+.01*j)*f, v+(.027+.025*k)*f+.028*math.sin(math.pi*f),.27)
                               for f in [i/10. for i in range(11)]])
    thread(c,"Fine_stitched_cotton_leaves",leaves,.225,stem)
    for k,m0 in enumerate((bud,bud2)):
        paths=[]
        for j,seq in enumerate(raw):
            for i,t in enumerate((.65,.714,.779,.842,.90,.95,.99)):
                u,v=interp(seq,t)
                for side in (-1,1):
                    sgn=1 if (i+j+k)%2 else -1
                    if k==0 or side==sgn:
                        a=side*(.057-.028*(t-.65)/.34);b=.037-.013*(t-.65)/.34
                        paths.append([on(u+a*f*.99,v+b*f+.019*math.sin(math.pi*f)+.016*k,.29+.19*math.sin(math.pi*f))
                                      for f in [k2/7. for k2 in range(8)]])
        thread(c,("Dusky_lilac_long_embroidered_petals" if k==0 else "Small_lavender_highlight_stitches"),paths,.32 if k==0 else .195,m0)
    # Small geometric weave lines reinforce the lower corner without a replicated motif.
    paths=[[on(-.69+i*.026,-.67+.020*j,.22) for i in range(12)] for j in range(3)]
    thread(c,"Woven_lower_corner_brandless_bar_tacks",paths,.15,bind)

def outer(c,m):
    linen,tape,binding,stem,bud,bud2,paper,dried,dried2=m
    sheet(c,FRONT,"front",linen);sheet(c,BACK1,"upper",linen,nz=29);sheet(c,BACK2,"lower",linen,nz=38)
    outlines=loopuv()
    def bindpath(u,v):
        x,z=pos(u,v)
        return x,.03,z
    thread(c,"Continuous_siena_linen_welt_at_real_outer_seam",[[bindpath(u,v) for u,v in outlines]],1.18,binding,True,12)
    threads=[]
    for i in range(0,len(outlines),2):
        p=outlines[i];q=outlines[(i+1)%len(outlines)]
        x,y,z=at(*p,"front");a,b,c0=at(*q,"front")
        threads.append([(x*.973,y+.18,z*.981+.78),(a*.973,b+.18,c0*.981+.78)])
    thread(c,"Discrete_running_stitch_along_front_seam",threads,.134,tape,sides=8)
    pp=[]
    for j in range(55):
        u=-.987+1.974*j/54
        x,y,z=at(u,seam_lo(u)+.018,"upper")
        pp.append((x,y-.19,z))
    thread(c,"Back_turned_envelope_hem", [pp],.535,binding)
    p=catm(RIBBON);v=[];f=[];uv=[]
    for j,q in enumerate(p):
        lo=Vector(p[max(0,j-1)]);hi=Vector(p[min(len(p)-1,j+1)])
        d=(hi-lo).normalized();w=Vector((0.,1.,0.))
        x=d.cross(w).normalized();w=x.cross(d).normalized()
        a=2.41;b=.325;ed=.153
        for i,k in ((-a+ed,-b),(a-ed,-b),(a,-b+ed),(a,b-ed),(a-ed,b),(-a+ed,b),(-a,b-ed),(-a,-b+ed)):
            v.append(tuple(Vector(q)+i*x+k*w))
    for j in range(len(p)-1):
        for i in range(8):
            q=(i+1)%8;a=j*8
            f.append((a+i,a+q,a+q+8,a+i+8))
            uv.append(((i/8.,j/25.),((i+1)/8.,j/25.),((i+1)/8.,(j+1)/25.),(i/8.,(j+1)/25.)))
    for a in (0,(len(p)-1)*8):
        f.append(tuple(a+i for i in range(8)))
        uv.append(tuple((.5+.22*math.cos(math.tau*i/8),.5+.22*math.sin(math.tau*i/8)) for i in range(8)))
    o=solid(HANG,v,f,uv,tape,c,(0.,0.))
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    for s,tag in ((-1.,"L"),(1.,"R")):
        p=rounded(s*7.84-3.36,s*7.84+3.36,89.28,93.83,1.5)
        vv,ff,uu=blank(p,flat(-.72),flat(.82))
        solid(tag+"_bar_tacked_top_seam_ribbon_keeper",[(x,y,z) for x,z,y in vv],ff,uu,binding,c,(0.,0.))
    embroidery(c,m)

def botanical(seed=430616):
    rng=random.Random(seed);pts=[]
    for j in range(6200):
        u=rng.uniform(-.87,.87);v=rng.uniform(-.87,.9)
        x,z=pos(.803*u,.833*v-.052)
        room=.44+5.78*puff(u,v)**.60-.47
        h=rng.uniform(1.39,2.22);r=rng.uniform(.54,.86)
        if room<r+.46:continue
        y=rng.uniform(-room+r+.3,room-r-.3)
        a=rng.uniform(0.,math.tau)
        if all((x-q[0])**2+(y-q[1])**2+(z-q[2])**2>4.2 for q in pts):
            pts.append((x,y,z,h,r,a,j%2))
        if len(pts)>=232:break
    if len(pts)!=232:raise ValueError("not enough packed flower buds")
    return pts

def dry_geometry(seq):
    V=[];F=[];U=[]
    for x,y,z,h,r,ang,group in seq:
        a=len(V);s=8
        d=(math.cos(ang),.18*math.sin(3.*ang),math.sin(ang))
        d=tuple(Vector(d).normalized())
        p=Vector((x,y,z));du=Vector(d)
        n=du.cross(Vector((0.,1.,0.))).normalized();w=du.cross(n)
        for i,(t,swell) in enumerate(((-1.,.34),(-.64,.81),(-.16,1.),(.47,.79),(1.,.28))):
            for k in range(s):
                q=math.tau*k/s
                f=1.+.115*math.cos(4.*q+.36*i)
                V.append(tuple(p+t*h*du+r*swell*f*(math.cos(q)*n+math.sin(q)*w)))
        faces=[tuple(a+i for i in range(s-1,-1,-1)),tuple(a+4*s+i for i in range(s))]
        for k in range(4):
            for i in range(s):
                j=(i+1)%s;b=a+k*s
                faces.append((b+i,b+j,b+j+s,b+i+s))
        for f in faces:
            F.append(f);U.append([(.5+(V[i][0]-x)/5.,.5+(V[i][2]-z)/5.) for i in f])
    return V,F,U

def insert(c,m):
    linen,tape,binding,stem,bud,bud2,paper,dried,dried2=m
    sheet(c,IFR,"inner_f",paper,nx=39,nz=37);sheet(c,IBK,"inner_b",paper,nx=39,nz=37)
    path=[]
    for u,v in loopuv(.991,32):
        x,y,z=at(u,v,"inner_f");path.append((x,0.,z))
    thread(c,"Closed_internal_inset_packet_seam",[path],.738,paper,True)
    cc=botanical()
    for i,n in enumerate(("Dried_lavender_calyces_inside_sealed_insert","Lighter_dried_buds_inside_sealed_insert")):
        solid(n,*dry_geometry([p for p in cc if p[-1]==i]),dried if i==0 else dried2,c,(0.,0.))

def linen_texture(out):
    m,b=mat("H043 toasted oat • natural linen",.785,(.398,.319,.221))
    n=2048;rng=np.random.default_rng(43037)
    a=np.arange(n,dtype=np.float32)/n;x=a[None,:];y=a[:,None]
    weave=.5+.5*np.sin(math.tau*x*164.)*np.sin(math.tau*y*185.)
    speck=lattice(rng,376,n);strand=lattice(rng,93,n);soft=lattice(rng,24,n)
    filt=.52*weave+.34*speck+.17*strand
    base=np.array((.715,.657,.533),dtype=np.float32)
    arr=base[None,None,:]+(.114*(filt-.32)+.034*soft)[...,None]
    rough=np.repeat((.749+.115*weave+.059*speck)[...,None],3,axis=2)
    dy,dx=np.gradient(filt);normal=np.stack((-dx*.8,-dy*.8,np.ones_like(dy)),axis=2)
    normal=normal/np.sqrt((normal**2).sum(axis=2,keepdims=True))*.5+.5
    nt=m.node_tree
    with tempfile.TemporaryDirectory(prefix="h043_linen_",dir=out) as tmp:
        for name,values,s,slot in (("BaseColor",arr,True,"Base Color"),("Roughness",rough,False,"Roughness"),("Normal",normal,False,"Normal")):
            f=Path(tmp)/(name+".png");png(f,values)
            im=bpy.data.images.load(str(f),check_existing=False);im.name=TEX+name+" 2K"
            im.colorspace_settings.name="sRGB" if s else "Non-Color";im.pack()
            q=nt.nodes.new("ShaderNodeTexImage");q.image=im
            if name=="Normal":
                z=nt.nodes.new("ShaderNodeNormalMap");z.inputs["Strength"].default_value=.36
                nt.links.new(q.outputs["Color"],z.inputs["Color"]);nt.links.new(z.outputs["Normal"],b.inputs["Normal"])
            else:nt.links.new(q.outputs["Color"],b.inputs[slot])
    return m

def materials(out):
    spec=(("H043 warm umber • hanging twill",( .277,.142,.091),.78),("H043 mid-sienna • folded binding",(.281,.177,.106),.794),
          ("H043 smoky olive • stitched stem",(.120,.178,.086),.740),("H043 prune lilac • stem buds",(.282,.136,.231),.751),
          ("H043 dust lilac • tip embroidery",(.387,.262,.342),.738),("H043 cream • internal sealed packet",(.457,.388,.292),.809),
          ("H043 violet-brown • dry calyx",(.207,.119,.152),.875),("H043 drift-lilac • dry florets",(.299,.181,.236),.851))
    return (linen_texture(out),)+tuple(mat(n,r,p)[0] for n,p,r in spec)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H043 Orchard Quiet • stitched hanging aromatic sachet",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original closed dry aromatic packet in a linen envelope. Not a soap or liquid product."
    m=materials(a.out);outer(collection("01 • Linen envelope, fixed loop and stitched lavender",c),m)
    insert(collection(MOUTH,c),m)
    bpy.context.view_layer.update();verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,
                             export_materials="EXPORT",export_image_format="AUTO")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def cast(o,p,d,limit=75.):
    inv=o.matrix_world.inverted()
    ok,q,*_=o.ray_cast(inv@Vector(tuple(x/1000. for x in p)),inv.to_3x3()@Vector(d),distance=limit/1000.)
    return tuple(1000.*x for x in o.matrix_world@q) if ok else None

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} parts, expected {EXPECTED}")
    stats=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);v=bm.calc_volume(signed=True)
            pmin=min((p.calc_area() for p in bm.faces),default=0.)
            if bad or v<=0. or not o.data.uv_layers or pmin<1.e-14:
                raise ValueError(f"{n}: open={bad}, volume={v}, min_face={pmin}, UV={len(o.data.uv_layers)}")
            e=len(bm.verts)-len(bm.edges)+len(bm.faces)
            stats.append((n,raw,bad,round(v,15),e))
        finally:bm.free()
    f=cast(obs[FRONT],(0.,22.,47.64),(0,-1,0))
    p=cast(obs[IFR],(0.,22.,47.64),(0,-1,0))
    if f is None or p is None or not 3.7<f[1]-p[1]<4.4:raise ValueError("packet and inflated linen must be distinct")
    x,z=pos(0.,offset_v(0.))
    a=cast(obs[BACK1],(x,-22.,z),(0,1,0));b=cast(obs[BACK2],(x,-22.,z),(0,1,0))
    if a is None or b is None or not .40<b[1]-a[1]<1.2:raise ValueError("separate overlapping rear closure panels required")
    if cast(obs[HANG],(0.,14.,115.75),(0,-1,0)) is not None or cast(obs[HANG],(-.8,14.,125.6),(0,-1,0)) is None:
        raise ValueError("actual open hanging loop and top crossband required")
    e=sum(row[-1] for row in stats if row[0] in ("Dried_lavender_calyces_inside_sealed_insert","Lighter_dried_buds_inside_sealed_insert"))
    if e!=464:raise ValueError("232 discrete closed buds must survive the asset transfer")
    return {"format":label,"passed":True,"parts":stats,"dry_buds":232,"front_insert_spacing_mm":round(f[1]-p[1],3),
            "closure_panel_air_seam_mm":round(b[1]-a[1],3),"actual_hanging_loop_gap":True}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        im=[i for i in bpy.data.images if i.name.startswith(TEX)]
        if len(im)!=3 or any(not i.packed_file or tuple(i.size)!=(2048,2048) for i in im):
            raise ValueError("three native packed 2K linen maps required")
        d["native_packed_linen_2K"]=len(im)
    else:
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB header")
            q=json.loads(p.read(k))
        im=q.get("images",[])
        if len(q.get("meshes",[]))!=EXPECTED or len(im)<3 or any("bufferView" not in i for i in im):
            raise ValueError("GLB geometry and packed linen maps")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("missing exported UV")
        d["glb_embedded_linen"]=len(im)
    print("H043 QA "+json.dumps(d),flush=True)

def stage(sc,view):
    c=collection("Photo only • charcoal plum closet side and wood drawer",sc.collection)
    if view=="drawer":
        wood,b=mat("Photo only • faded chocolate wood drawer bed",.81,(.151,.091,.071))
        g,_=mat("Photo only • subtle darker wooden rail",.844,(.117,.070,.054))
        coat_rect(c,"Photo floor of drawer",-201.,201.,-216.,201.,-12.,-.33,wood,r=4.2,ed=0.)
        coat_rect(c,"Photo crop near drawer edge",-205.,205.,-.42,18.,-1.,13.5,g,r=3.1,ed=0.)
        coat_rect(c,"Photo drawer right edge",79.3,92.4,-190.,19.,-.5,14.2,g,r=2.8,ed=0.)
    else:
        b,_=mat("Photo only • dark ash plum panel",.859,(.116,.085,.117))
        coat_rect(c,"Photo dark plum drawer-room wall",-315.,315.,-61.,-42.,-136.,300.,b,r=5.2,ed=0.)
        if view in ("hero","detail"):
            g,_=mat("Photo only • aged warm garment hook",.417,(.341,.226,.151),.65)
            v,f,u=blank(circle(0.,121.3,3.55,56),flat(-44.),flat(3.8))
            solid("Photo only hanger peg through ribbon",[(x,y,z) for x,z,y in v],f,u,g,c,(0.,0.))
        if view=="insert":
            t,_=mat("Photo only • neutral linen inspection base",.868,(.135,.139,.127))
            coat_rect(c,"Photo neutral inset shelf",-302.,304.,-68.,223.,-13.,-.54,t,r=6.2,ed=0.)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    if a.view=="insert" and a.format!="blend":raise ValueError("cutaway view needs the native insert collection")
    load(a);sc=bpy.context.scene
    if a.view=="insert":
        c=bpy.data.collections[MOUTH]
        bpy.data.objects.remove(sc.objects[IFR],do_unlink=True)
        for o in c.all_objects:o.location.x+=.098;o.location.y+=.017
    elif a.view=="drawer":
        rx=Matrix.Rotation(math.pi*.5,4,"X")
        z=min((rx@o.matrix_world@v.co).z for o in sc.objects if o.type=="MESH" for v in o.data.vertices)
        mx=Matrix.Translation(Vector((0.,-.035,-z+.0008)))@rx
        for o in sc.objects:o.matrix_world=mx@o.matrix_world
    stage(sc,a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for d in p.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.82);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.25
    sc.world=bpy.data.worlds.new("Photo only • dark quiet closet atmosphere");sc.world.use_nodes=True
    g=sc.world.node_tree.nodes["Background"]
    g.inputs["Color"].default_value=(.504,.545,.594,1.);g.inputs["Strength"].default_value=.32
    for label,p,w,size,col,at in (
        ("Warm thread relief",(-.101,.123,.174),2.49,.122,(1.,.889,.752),(-.002,0.,.052)),
        ("Blue-gray cool fill",(.095,.111,.131),1.31,.099,(.846,.925,1.),(.039,.002,.052)),
        ("Fine linen rim",(-.018,.017,.202),.71,.075,(1.,.933,.808),(.018,.001,.076)),
        ("Open drawer sky",(.132,-.11,.244),1.92,.121,(.962,.909,.838),(.011,-.078,.051))):
        bpy.ops.object.light_add(type="AREA",location=p);l=bpy.context.object;l.name="Photo only • "+label
        l.data.energy=w if a.view=="drawer" or p[1]>-.1 else w*.21
        l.data.shape="DISK";l.data.size=size;l.data.color=col;aim(l,at)
    if a.view=="hero":pos,look,zoom=(.036,.181,.09),(0.,0.,.063),.162
    elif a.view=="detail":pos,look,zoom=(.031,.112,.072),(0.,.007,.056),.077
    elif a.view=="drawer":pos,look,zoom=(.045,-.011,.234),(0.,-.085,.012),.172
    else:pos,look,zoom=(.092,.216,.103),(.049,.008,.061),.201
    bpy.ops.object.camera_add(location=pos);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005;aim(cam,look)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli();{"build":build,"audit":audit,"render":render}[a.action](a)
