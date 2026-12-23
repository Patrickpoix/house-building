"""H097 / Fennelbank. Original molded foam roller with a keyed hollow core.

A physical olive EVA sleeve with two long-rib circumferential zones, rounded
and tapered ends, a separable load path, two through-mouth protectors and
bronze-colored seated end bands. Shape and fit only, not instructions for
treatment, equipment certification, or allowable loading.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png
from h002_boot_jack import blank,flat,rounded

ID="H097"
REFS=("https://tptherapy.com/products/grid-1-0-foam-roller",
      "https://www.optp.com/products/pro-roller-standard/pr-standard",
      "https://tptherapy.com/products/core-foam-roller")
VIEWS=("hero","end","ribs","roll","key","section","upright","profile")
EXPECTED=6
M0=144;M1=120;DEP=73.96161448516
FOAM="01 Fennel olive continuous molded EVA with long eased ribs"
CORE="02 Umber hollow polymer core with four true longitudinal keys"
CAPS=("03 Negative end open faced graphite collar with stem rebate","04 Positive end open faced graphite collar with stem rebate")
BANDS=("05 Negative browned brass seated open face band","06 Positive browned brass seated open face band")
KEY_PHASE=math.radians(12.5)
C0=56.71;GAP=.374;KI=2.385
CAP_PROFILE=((145.20,53.39),(145.63,53.67),(150.89,53.67),(151.46,54.14),
 (151.63,63.48),(151.98,67.87),(152.49,68.51),(154.40,68.51),(155.03,68.07),
 (155.66,66.87),(156.11,65.50),(156.32,60.26),(156.31,60.10),(155.53,59.97),
 (155.34,59.78),(155.34,57.80),(155.56,57.59),(156.38,57.47),(156.43,52.83),
 (156.31,52.17),(156.01,51.55),(155.45,51.18),(154.78,50.97),(151.20,50.97),
 (150.91,51.24),(145.22,51.24),(145.02,51.51),(145.02,53.12))
BAND_PROFILE=((155.37,58.13),(155.38,59.44),(155.46,59.57),(155.91,59.60),
 (156.04,59.50),(156.08,59.35),(156.08,58.23),(156.04,58.05),
 (155.90,57.98),(155.52,57.98))
CORE_O=((-151.22,56.13),(-150.92,56.48),(-150.48,56.65),(-147.20,C0),(-137.7,C0),(-131.2,C0),
       (-112.2,C0),(-75.3,C0),(-37.8,C0),(0.,C0),(37.8,C0),(75.3,C0),
       (112.2,C0),(131.2,C0),(137.7,C0),(147.20,C0),(150.48,56.65),(150.92,56.48),(151.22,56.13))
CORE_I=((151.22,54.54),(150.92,54.28),(150.51,54.022),(145.58,54.022),
       (144.02,54.022),(143.22,53.76),(142.63,52.99),(142.11,52.29),
       (141.32,51.71),(139.75,51.57),(-139.75,51.57),(-141.32,51.71),
       (-142.11,52.29),(-142.63,52.99),(-143.22,53.76),(-144.02,54.022),
       (-145.58,54.022),(-150.51,54.022),(-150.92,54.28),(-151.22,54.54))

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=VIEWS,default="hero")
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


def outward(n,V,F,U):
    # Establish one coherent orientation per closed component, then use its
    # signed tetrahedral sum after the world-axis/reflection mapping.
    # Reverse corresponding UV loops as well; there is no normal-only fix.
    edges={};adj=[[] for _ in F]
    for i,q in enumerate(F):
        for a,b in zip(q,q[1:]+q[:1]):
            if a==b:raise ValueError("collapsed face edge "+n)
            e=(min(a,b),max(a,b))
            edges.setdefault(e,[]).append((i,a<b))
    for p in edges.values():
        if len(p)!=2:raise ValueError("nonmanifold generator edge "+n)
        (i,a),(j,b)=p
        adj[i].append((j,a==b));adj[j].append((i,a==b))
    A=np.asarray(V,dtype=np.float64);flags={}
    for i in range(len(F)):
        if i in flags:continue
        flags[i]=False;queue=[i]
        for j in queue:
            for k,swap in adj[j]:
                wanted=bool(flags[j]^swap)
                if k not in flags:flags[k]=wanted;queue.append(k)
                elif flags[k]!=wanted:raise ValueError("nonorientable generator "+n)
        start=A[F[i][0]];vol0=[]
        for j in queue:
            p=A[list(F[j])]-start
            a,b=np.cross(p[1:-1],p[2:]),p[0]
            vol0.append(float(np.sum(a@b))*(-1. if flags[j] else 1.))
        vol=math.fsum(vol0)
        if abs(vol)<1.e-6:raise ValueError("zero oriented generator volume "+n)
        if vol<0.:
            for j in queue:flags[j]=not flags[j]
    return ([tuple(q[::-1] if flags[i] else q) for i,q in enumerate(F)],
            [tuple(q[::-1] if flags[i] else q) for i,q in enumerate(U)])

def faces_to_uv(V,F,s=113.):
    out=[]
    for q in F:
        a=np.asarray([V[k] for k in q]);b=np.sum(np.cross(a,np.roll(a,-1,axis=0)),axis=0)
        # Seam-free face islands; choose a physical-size projection with nonzero area.
        if abs(b[2])>=max(abs(b[0]),abs(b[1])):i,j=0,1
        elif abs(b[1])>abs(b[0]):i,j=0,2
        else:i,j=1,2
        out.append(tuple((.5+float(a0[i])/s,.5+float(a0[j])/s) for a0 in a))
    return out
def mesh(c,n,V,F,m,uv=None,smooth=False,flags=None):
    # Native build orients both the deep bore and the mirrored collars
    # as closed editable shells before exporting either format.
    U=faces_to_uv(V,F) if uv is None else uv
    Q,U=outward(n,V,F,U)
    me=bpy.data.meshes.new(n+" / mm authored editable")
    me.from_pydata([tuple(float(t)*.001 for t in p) for p in V],[],Q);me.update()
    for mm in (m if flags is not None else (m,)):me.materials.append(mm)
    L=me.uv_layers.new(name="UVMap")
    for p,W in zip(me.polygons,U,strict=True):
        for i,w in zip(p.loop_indices,W,strict=True):L.data[i].uv=w
        p.use_smooth=bool(smooth and len(p.vertices)==4)
        if flags is not None:p.material_index=int(flags[p.index])
    o=bpy.data.objects.new(n,me);c.objects.link(o)
    return o


def unit(x):return max(0.,min(1.,x))
def ease(x):
    x=unit(x);return x*x*(3.-2.*x)
def inc(x,a,b):return ease((x-a)/(b-a))
def radial_keys(t):
    # Distinct, rounded plateau lobes rather than merely coloring the tube.
    a=(t-KEY_PHASE+math.pi/4.)%(math.pi/2.)-math.pi/4.
    return 1.-inc(abs(a),.082,.195)
def sleeve_r(x,t):
    ax=abs(x)
    base=68.71+2.81*(1.-inc(ax,139.,148.83))
    mask=(1.-inc(ax,124.,140.8))
    # Wavy long bars fade to different lengths around a softly recessed center
    # and molded shallow taper relief keeps the entire perimeter continuous.
    phase=7.*t+(.510*math.sin(math.pi*x/150.)+.166*math.sin(3.*t+math.pi*x/176.))
    scallop=ease((math.cos(phase)-.07)/.72)
    lane=.37+.63*inc(ax,12.+6.2*math.sin(3.*t),35.+7.1*math.sin(3.*t))
    taper=.88+.12*math.cos(2.*t+math.pi*x/219.)
    return base+mask*(2.89*taper*scallop*lane + .255*(1.+math.sin(2.*t-math.pi*x/160.)))
def core_r(x,t,added=0.):
    return C0+added+(KI+added*.13)*(1.-inc(abs(x),131.2,147.2))*radial_keys(t)
def zipped(knots,n=4):
    out=[]
    for a,b in zip(knots,knots[1:]):
        for t in np.linspace(0.,1.,n,endpoint=False):out.append(float(a+t*(b-a)))
    return out+[float(knots[-1])]
def rings(c,n,R,m,s=1,nside=M0):
    # R is a closed ordered profile of sampled x and radius functions. The
    # wrapped surface follows its longitudinal/circumferential seam, while
    # the turned collars are uncomplicated planar/face-band unwrapped.
    V=[];F=[];U=[];K=len(R);B=np.arange(nside,dtype=float)*math.tau/nside
    for x,r in R:
        A=tuple(float(r(float(t)) if callable(r) else r) for t in B)
        V.extend((s*x,d*math.cos(t),DEP+d*math.sin(t)) for d,t in zip(A,B,strict=True))
    PC=np.asarray([tuple(V[j*nside]) for j in range(K)])
    L=np.r_[0.,np.cumsum(np.linalg.norm(np.roll(PC,-1,axis=0)-PC,axis=1))]
    for j in range(K):
        k=(j+1)%K;q=L[j]/L[-1];w=L[j+1]/L[-1]
        for i in range(nside):
            h=(i+1)%nside;F.append((j*nside+i,j*nside+h,k*nside+h,k*nside+i))
            p=i/nside;r=(i+1.)/nside
            U.append(((p,q),(r,q),(r,w),(p,w)))
    return mesh(c,n,V,F,m,U,smooth=True)
def product(c,M):
    f,poly,cap,bronze=M
    A=sorted(set([float(x) for x in np.linspace(-138.,138.,125)]
                 +[-148.83,-148.32,-147.73,-146.82,-145.35,-143.37,-140.28,
                   140.28,143.37,145.35,146.82,147.73,148.32,148.83]))
    R=[(x,lambda t,z=x:sleeve_r(z,t)) for x in A]
    R.extend(((148.98,68.12),(148.98,57.53),(148.83,57.30)))
    H=zipped([-148.73,-147.20,-142.1,-137.7,-131.2,-112.2,-65.3,0.,65.3,112.2,
                   131.2,137.7,142.1,147.20,148.73])
    R.extend((x,lambda t,z=x:core_r(z,t,GAP)) for x in reversed(H))
    R.extend(((-148.83,57.30),(-148.98,57.53),(-148.98,68.12)))
    rings(c,FOAM,R,f)
    c1=[]
    for i,(x,r) in enumerate(CORE_O):
        seq=[x] if i==len(CORE_O)-1 else zipped([x,CORE_O[i+1][0]],4)[:-1]
        for k in seq:
            c1.append((k,lambda t,z=k:core_r(z,t)) if abs(k)<=147.2 else
                  (k,r if len(seq)==1 else r+(CORE_O[i+1][1]-r)*(k-x)/(CORE_O[i+1][0]-x)))
    rings(c,CORE,c1+list(CORE_I),poly)
    for j,s in enumerate((-1,1)):
        rings(c,CAPS[j],CAP_PROFILE,cap,s,nside=M1)
        rings(c,BANDS[j],BAND_PROFILE,bronze,s,nside=M1)


def pbr(N,k):
    rng=np.random.default_rng(918723+322463*k);X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(rng,9,N);b=lattice(rng,37,N);c=lattice(rng,103,N);d=lattice(rng,229,N)
    if k==0:
        # Fine microcell depressions separate the closed-cell surface from
        # the geometric ribs and the much less porous turned faces.
        foam=np.maximum(0.,.52*b+.57*c+.24*d-.238)
        G=.072*a+.066*b+.043*c+.075*d-.262*foam**1.42;C=(.410,.457,.302);h=.265*G
    elif k==1:
        z=np.cos(math.tau*(107.*X+.032*b+.024*c))
        G=.023*a+.034*b+.051*c+.028*d+.021*z;C=(.231,.193,.163);h=.111*G
    elif k==2:
        z=np.cos(math.tau*(99.*Y+1.2*X+.071*b))
        G=.023*a+.047*b+.037*c+.041*d-.029*np.maximum(0.,z)**13;C=(.270,.234,.193);h=.128*G
    else:
        z=np.sin(math.tau*(145.*Y+.052*c))
        G=.055*a+.029*b+.023*c+.040*d+.033*z;C=(.738,.494,.253);h=.095*G
    dy,dx=np.gradient(h);z=np.sqrt(1.+(dx*5.45)**2+(dy*5.45)**2)
    rgb=np.asarray(C)[None,None,:]*(.956+G[:,:,None])
    nm=np.stack((.5-2.725*dx/z,.5+2.725*dy/z,.5+.5/z),axis=-1)
    return [np.clip(q,0.,1.).astype(np.float32) for q in (rgb,nm)]

def mapped(out,n,rough,c,k):
    m,b=mat(n,rough,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as p:
        for A,B in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(p)/("H097_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H097 Fennelbank "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.529
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m


def materials(out):
    f=mapped(out,"H097 olive molded full continuous fine cell EVA",.882,(.410,.457,.302),0)
    p=mapped(out,"H097 warm burnt umber internal tough keyed polymer",.623,(.231,.193,.163),1)
    c=mapped(out,"H097 graphite turned open protective collar",.543,(.270,.234,.193),2)
    b=mapped(out,"H097 tawny irregular bronze face band",.467,(.738,.494,.253),3)
    b.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.40
    return f,p,c,b

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H097 Fennelbank • original molded keyed foam roller",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original six-part molded foam roller: relieved sleeve, longitudinal keyed bore core, open collars and seated rings. Shape, open axial passage and unloaded geometric witness only. No clinical or load characterization. Cameras, room and reference marks are not shipped."
    product(c,materials(a.out));bpy.context.view_layer.update();verify("preflight")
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



def radial(x,r,t):return (x,r*math.cos(t),DEP+r*math.sin(t))
def rv(P):return math.hypot(P[1],P[2]-DEP)
def shot(ray,n,p,d,L):
    q=ray(n,p,d,L)
    if q is None:raise ValueError("actual geometric witness missed "+n+" at "+str(p))
    return q
def rtest(ray,n,x,t,r=0.,inward=False):
    d=(0.,math.cos(t),math.sin(t))
    return rv(shot(ray,n,radial(x,r,t),tuple(-a for a in d) if inward else d,95.))
def close(n,a,b,e):
    if abs(a-b)>e:raise ValueError(f"{n}: {a:.8f}, expected {b:.8f} ±{e:.8f} mm")
def support(YZ,t):
    q=YZ[:,0]*math.sin(t)+YZ[:,1]*math.cos(t)
    return -float(np.min(q))
def travel(YZ,t):
    # Trapezoid of the actual vertex support function. Used only to move
    # the assembly in the geometric no-slip photograph, not a physics sim.
    T=np.linspace(0.,t,43)
    H=[support(YZ,float(q)) for q in T]
    return float(sum((a+b)*.5*(y-x) for a,b,x,y in zip(H,H[1:],T,T[1:])))
def proof(W,ray):
    gaps=[];reject=[]
    for x in (-117.13,-61.35,.37,59.82,114.9):
        for j in range(4):
            t=KEY_PHASE+j*math.pi*.5
            a=rtest(ray,CORE,x,t,65.6,True);b=rtest(ray,FOAM,x,t)
            m=rtest(ray,FOAM,x,t+math.radians(12.))
            if not .30<b-a<.49 or not 1.59<a-m<2.11:raise ValueError("real keyed sliding fit/incompatible off-index shell")
            gaps.append(b-a);reject.append(a-m)
        for j in range(4):
            t=KEY_PHASE+math.pi*.25+j*math.pi*.5
            a=rtest(ray,CORE,x,t,65.6,True);b=rtest(ray,FOAM,x,t)
            if not .325<b-a<.426:raise ValueError("smooth between-key annulus not clear")
            gaps.append(b-a)
    depths=[];walls=[]
    for x in (-104.49,-73.68,-38.81,40.79,70.58,108.72):
        T=np.linspace(.019,math.tau-.019,48,endpoint=False)
        R=[rtest(ray,FOAM,x,float(t),92.8,True) for t in T]
        if not 2.17<max(R)-min(R)<3.58:raise ValueError("visible pressure relief must be actual varying contour")
        depths.append(max(R)-min(R))
        for i in range(0,len(T),6):
            w=R[i]-rtest(ray,FOAM,x,float(T[i]))
            if not 11.82<w<18.6:raise ValueError("inadequate real continuous molded foam wall")
            walls.append(w)
    through=[]
    for t in np.linspace(.111,math.tau-.12,13):
        a=radial(-167.,48.51,float(t));b=radial(167.,48.51,float(t))
        if any(ray(n,a,(1.,0.,0.),334.) is not None or ray(n,b,(-1.,0.,0.),334.) is not None for n in W):
            raise ValueError("working axial bore not through and open")
        through.append(t)
    p,t=CAM["end"][:2];Z=np.asarray(t)-np.asarray(p);Z/=np.linalg.norm(Z)
    L=334./-Z[0];C=-Z[1:]*L*.5;los=0
    for j in (-10.,0.,10.):
        for k in (-10.,0.,10.):
            a=(167.,float(C[0]+j),float(DEP+C[1]+k))
            if any(ray(n,a,tuple(float(x) for x in Z),L) is not None for n in W):
                raise ValueError("actual end camera must see through both bore mouths")
            los+=1
    planes=[]
    for j,s in enumerate((-1,1)):
        cap=CAPS[j];band=BANDS[j]
        for t in (.111,1.2,2.38,4.88,5.92):
            t=float(t)
            a=rtest(ray,cap,s*148.11,t,55.5,True);b=rtest(ray,CORE,s*148.11,t)
            if not .31<b-a<.392:raise ValueError("stem/tab seating gap")
            outer=rtest(ray,cap,s*153.73,t,72.5,True)
            close("turned edge protectors remain below pressure-ribs",outer,68.51,.033)
            direction=(-float(s),0.,0.)
            f=s*shot(ray,cap,radial(s*165.,58.83,t),direction,22.)[0]
            k=s*shot(ray,band,radial(s*165.,58.83,t),direction,22.)[0]
            z=s*shot(ray,band,radial(s*154.8,58.83,t),(-direction[0],0.,0.),2.8)[0]
            close("marker inscribed into real cap face pocket",k-f,.74,.024)
            close("marker band adhesive seat clearance",z-f,.0335,.017)
            planes.append((b-a,k-f,z-f))
    YZ=W[FOAM][:,1:]-np.array((0.,DEP))
    C=np.concatenate([A[:,1:]-np.array((0.,DEP)) for n,A in W.items() if n!=FOAM])
    A=np.linspace(-math.pi,math.pi,73)
    edge_clear=[support(YZ,float(v))-support(C,float(v)) for v in A]
    if min(edge_clear)<2.42:raise ValueError("ground contact moves from the foam to a hard collar")
    d=travel(YZ,math.radians(34.))
    if not 42.8<d<44.45:raise ValueError("rolling arc length not tied to actual product")
    rng=lambda a:[round(min(a),6),round(max(a),6)]
    total=np.concatenate(list(W.values()),axis=0)
    return {"grounded_asset_dimensions_xyz_mm":list(np.ptp(total,axis=0).round(5)),
            "real_foam_wall_at_pattern_48_samples_mm":rng(walls),
            "real_foam_to_key_core_slip_gap_mm":rng(gaps),"wrong_index_angular_radial_conflict_mm":rng(reject),
            "real_rib_relief_mm":rng(depths),"true_bidirectional_through_bore_clear_samples":len(through)*2,"open_angled_end_camera_ray_paths":los,
            "collar_stem_radial_clearance_mm":rng([x[0] for x in planes]),
            "seated_band_proud_of_real_pocket_floor_mm":rng([x[1] for x in planes]),
            "band_bond_seat_gap_mm":rng([x[2] for x in planes]),
            "rigid_edge_ground_margin_mm":rng(edge_clear),"empty_unloaded_roll_support_poses":len(A),
            "measured_empty_roll_demo_travel_mm":round(d,6)}
def verify(label):
    O={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if set(O)!={FOAM,CORE,*CAPS,*BANDS} or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in bpy.context.scene.objects):
        raise ValueError("exact non-photo assembly only")
    S=[];W={}
    for n,o in O.items():
        b=bmesh.new()
        try:
            b.from_mesh(o.data);b.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in b.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
            e=sum(not E.is_manifold for E in b.edges);v=b.calc_volume(signed=True)
            area=min((f.calc_area() for f in b.faces),default=0.)
            if e or v<=0. or area<1.e-14 or not o.data.uv_layers:
                raise ValueError(f"{n}: open={e}, volume={v}, minface={area}, UV={len(o.data.uv_layers)}")
            E=len(b.verts)-len(b.edges)+len(b.faces)
            if E!=0:raise ValueError("each editable annulus has one actual continuous closed passage "+n)
            W[n]=np.array([tuple(float(t)*1000. for t in q.co) for q in b.verts])
            S.append((n,len(b.verts),raw,round(v,15)))
        finally:b.free()
    return {"format":label,"parts":S,"actual_bore_keys_ribs_seats_and_roll":proof(W,lambda n,p,d,L:cast(O[n],p,d,L)), "passed":True}

def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H097 Fennelbank")]
        if len(I)!=8 or any(not q.packed_file for q in I):raise ValueError("eight internally packed PBR images")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=8 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("eight embedded images and actual asset-only meshes")
    print("H097 QA "+json.dumps(R),flush=True)



CAM={
 "hero":((.459,-.612,.422),(.007,-.007,.076),.436,.773),
 "end":((.576,-.063,.112),(.126,-.002,.074),.222,.842),
 "ribs":((.142,-.379,.303),(.019,-.045,.116),.211,.824),
 "roll":((.404,-.599,.322),(.003,-.036,.071),.448,.769),
 "key":((.377,-.452,.327),(.095,-.011,.084),.318,.791),
 "section":((.464,-.886,.536),(-.002,.004,.074),.912,.654),
 "upright":((.359,-.546,.457),(.008,-.011,.154),.406,1.28),
 "profile":((-.024,-.612,.245),(.001,-.001,.075),.395,.708)}
def tr(x,y,z):return Matrix.Translation(Vector((x*.001,y*.001,z*.001)))
def pose(sc,view):
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    if view=="section":
        for n,o in O.items():
            d=-188. if n==FOAM else 121. if n==CORE else -244. if n in (CAPS[0],BANDS[0]) else 196.
            o.matrix_world=tr(d,0.,0.)@o.matrix_world
        return
    if view=="key":
        O[FOAM].matrix_world=tr(-230.,0.,0.)@O[FOAM].matrix_world
        for n in CAPS+BANDS:O[n].hide_render=True
        return
    A=Matrix.Rotation(0.,4,"X")
    if view=="upright":A=Matrix.Rotation(-math.pi/2.,4,"Y")@tr(0.,0.,-DEP)
    elif view=="roll":
        t=math.radians(34.)
        V=np.array([tuple(float(z)*1000. for z in O[FOAM].matrix_world@p.co) for p in O[FOAM].data.vertices])
        YZ=V[:,1:]-np.array((0.,DEP))
        A=tr(0.,-travel(YZ,t),DEP)@Matrix.Rotation(t,4,"X")@tr(0.,0.,-DEP)
    z=1000.*min((A@o.matrix_world@v.co).z for o in O.values() for v in o.data.vertices)
    for o in O.values():o.matrix_world=tr(0.,0.,-z)@A@o.matrix_world
def bx(c,n,x,y,a,b,r,m):
    x0,x1=x;y0,y1=y
    V,F,U=blank(rounded(x0,x1,y0,y1,r),flat(a),flat(b))
    return mesh(c,n,V,F,m,U)
def photo(c,v):
    f=mat("Photo only matte warm dim cork-composite floor",.91,(.222,.197,.142))[0]
    w=mat("Photo only low amber greige wall",.908,(.264,.229,.179))[0]
    m=mat("Photo only small neutral distance references outside foam",.918,(.367,.269,.166))[0]
    bx(c,"Photo only studio floor",(-2100.,2100.),(-2050.,2100.),-23.,-.069,32.,f)
    bx(c,"Photo only studio muted reading room",(-1420.,1420.),(489.,555.),-.25,1080.,18.,w)
    if v=="roll":
        for j in (-1,1):
            for t in (-92.,-64.,-36.,-8.,20.):
                x=j*168.
                bx(c,f"Photo only far edge roll sample {j} {t}",(x-3.8,x+3.8),(t-.72,t+.72),-.081,.073,.29,m)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view);bpy.context.view_layer.update()
    photo(collection("Photo only • warm muted room and geometric contact only",sc.collection),a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=10
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    p,t,z,r=CAM[a.view];sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*r)
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.04
    sc.world=bpy.data.worlds.new("Photo only warm muted apartment ambient ceiling")
    sc.world.use_nodes=True;q=sc.world.node_tree.nodes["Background"]
    q.inputs["Color"].default_value=(.531,.508,.457,1.);q.inputs["Strength"].default_value=.347
    for n,P,w,W,H,c,K in (
        ("warm large window skims the actual foam ribs",(-.254,-.426,.492),86.1,.285,.354,(1.,.888,.742),(-.014,-.031,.089)),
        ("controlled warm side light inside the truly open positive bore",(.509,-.140,.248),31.5,.120,.183,(1.,.941,.851),(.123,.023,.069)),
        ("cool soft edge across the rolled foam",(.063,.389,.420),51.3,.286,.254,(.818,.906,1.),(-.014,.018,.089)),
        ("very soft front fill without flattening side channels",(.069,-.441,.155),9.2,.195,.272,(.958,.929,.820),(-.007,-.041,.066))):
        bpy.ops.object.light_add(type="AREA",location=P);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=W;o.data.size_y=H;o.data.color=c;aim(o,K)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
