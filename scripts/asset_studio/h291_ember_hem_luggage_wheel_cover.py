"""H291 / Ember Hem. Original removable spinner wheel rim cover.

A solid section of molded soft silicone shields the existing wheel tread
and its outer side, with opposed inward retaining beads, a peel tab and an
unobstructed axle opening. No tire, wheel, luggage, bearing or fork is
shipped; all fitted and unloaded movement witnesses are photographic only.
Not a compatibility, performance, wear, noise or load certification.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png
from h002_boot_jack import blank,flat,rounded

ID="H291"
REFS=("https://pak-and-go.com/products/luggage-wheel-protectors-8-pack",
      "https://www.triptopp.com/products/silicone-wheels-protector-for-luggage",
      "https://asahi-electro-chemical.com/products/smile-kids/household-goods/acc-02/",
      "https://store.ace.jp/shop/pages/suitcase_casters.aspx")
VIEWS=("hero","fit","pair","beads","peel","roll","tread","inside")
SHELL="01 Original silicone rim cover with opposing inward beads"
TAB="02 Soft ochre bonded side peel tongue"
EXPECTED=2
N=192
TORSION=.55
WHEEL_PROFILE=((-7.52,21.33),(-7.49,22.52),(-7.46,23.69),(-7.22,24.31),
    (-6.53,24.84),(-5.81,25.02),(-4.15,25.12),(4.21,25.12),(5.83,25.03),
    (6.55,24.82),(7.22,24.31),(7.44,23.56),(7.49,22.38))
TIRE_R=25.12
OUTER=((-9.41,21.82),(-9.68,22.16),(-9.84,22.75),(-9.83,23.73),(-9.71,24.78),
       (-9.20,26.02),(-8.69,26.68),(-7.98,27.22),(-7.13,27.67),(-6.18,28.05),
       (-5.02,28.29),(-4.12,28.51),(-3.30,28.61),(-2.28,28.71),(-1.11,28.76),(0.,28.79),
       (1.11,28.76),(2.28,28.71),(3.29,28.64),(4.28,28.55),(5.37,28.38),
       (6.29,28.15),(7.34,27.76),(8.12,27.26),(9.01,26.52),(9.70,25.72),
       (10.12,24.71),(10.22,23.32),(10.19,21.54),(10.16,19.20),(10.12,18.04),
       (9.86,17.71),(9.31,17.56),(8.69,17.56))
INNER=((8.26,17.84),(8.08,18.61),(8.06,21.83),(8.02,23.07),(7.97,24.25),
       (7.66,24.42),(7.19,24.77),(6.53,25.27),(5.42,25.47),(4.33,25.44),
       (3.63,25.28),(2.89,25.36),(1.59,25.49),(.02,25.50),(-1.74,25.49),
       (-2.78,25.35),(-3.42,25.29),(-4.25,25.41),(-5.31,25.47),(-6.44,25.30),
       (-7.19,24.79),(-7.57,24.55),(-7.83,24.08),(-8.24,23.25),(-8.38,22.55),
       (-8.62,22.16),(-8.95,21.87),(-9.26,21.73))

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
    # Orient both molded volumes before exporting any representation.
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




def ease(t):
    t=min(1.,max(0.,float(t)));return t*t*(3.-2.*t)
def lobe(x,t):
    # Offset pairs of rounded walking chevrons are real shape, not a
    # painted tire. The smooth inner cover remains distinct.
    a=ease((7.50-abs(x))/2.48)
    d=28.*t+.61*abs(x)+.19*math.sin(4.*t+x*.18)+TORSION
    return a*(.569*ease((math.cos(d)+.04)/.82)+.112*math.cos(2.*t-.22*x)**2)
def support0():
    return max(-math.sin(t)*(r+lobe(x,t)) for x,r in OUTER for t in np.arange(N)*math.tau/N)
Z0=support0()
def xyz(x,r,t):return (x,r*math.cos(t),Z0+r*math.sin(t))
def loft(c,n,Q,m,closed=True,flags=None):
    P=np.asarray(Q,dtype=float);J,K,_=P.shape;V=P.reshape(-1,3).tolist();F=[];U=[]
    E=np.linalg.norm(np.roll(P,-1,axis=0)-P,axis=2).mean(axis=1)
    S=np.r_[0.,np.cumsum(E[:J if closed else J-1])]
    G=[] if flags is not None else None
    for j in range(J if closed else J-1):
        q=(j+1)%J
        for k in range(K):
            t=(k+1)%K
            F.append((j*K+k,j*K+t,q*K+t,q*K+k))
            U.append(((k/K,S[j]/S[-1]),((k+1)/K,S[j]/S[-1]),((k+1)/K,S[j+1]/S[-1]),(k/K,S[j+1]/S[-1])))
            if G is not None:G.append(flags[j])
    if not closed:
        for j in (0,J-1):
            a=len(V);V.append(tuple(P[j].mean(axis=0)));B=[]
            for i in range(K):B.append((a,j*K+i,j*K+(i+1)%K))
            F.extend(B);U.extend(faces_to_uv(V,B))
    return mesh(c,n,V,F,m,U,smooth=True,flags=G)
def sleeve_coords(peel=False):
    P=[];K=len(OUTER)
    for j,(x,r) in enumerate(OUTER+INNER):
        R=[]
        for t in np.arange(N)*math.tau/N:
            v=r+(lobe(x,t) if j<K else 0.)
            k=1.+.178*ease((-x-1.15)/7.10) if peel else 1.
            R.append(xyz(x,k*v,t))
        P.append(R)
    return P
def cover(c,m,n=SHELL):
    t,s=m
    # Slightly darker molded inner shore, bite band and outer radius break.
    F=[int(j>=len(OUTER)-5 or j in range(4,7) or j in range(23,26))
       for j in range(len(OUTER)+len(INNER))]
    return loft(c,n,sleeve_coords(),(t,s),flags=F)
def thumb(c,m,n=TAB):
    # A low push/peel tongue fused only to the outside axial cheek. It
    # stays well inside the radial floor envelope at any roll angle.
    V=[];F=[];N0=39;N1=17
    for q in (0,1):
        for i,a in enumerate(np.linspace(-1.,1.,N0)):
            t=.73+.466*float(a)
            p=.11+.89*max(.015,1-a*a)**.66
            for j,u in enumerate(np.linspace(-1.,1.,N1)):
                r=21.39+2.46*p*u
                w=max(0.,(1.-a*a)*(1.-u*u))
                x=9.71 if not q else 10.47+.90*w+.421*w*max(0.,math.cos(5.81*u+1.4*a))**3
                V.append(xyz(x,r,t))
    K=N0*N1
    for a in (0,K):
        for j in range(N0-1):
            for i in range(N1-1):
                p=a+j*N1+i;F.append((p,p+1,p+N1+1,p+N1))
    A=list(range(N1))+[j*N1+N1-1 for j in range(1,N0)]+list(range(K-2,K-N1-1,-1))+list(range(K-2*N1,0,-N1))
    F.extend((a,b,b+K,a+K) for a,b in zip(A,A[1:]+A[:1]))
    return mesh(c,n,V,F,m,smooth=True)
def product(c,M):
    a,b,d=M
    cover(c,(a,b));thumb(c,d)
def bb(c,n,x,y,z,r,m):
    V,F,U=blank(rounded(*x,*y,r),flat(z[0]),flat(z[1]))
    return mesh(c,n,V,F,m,U)
def polar(c,n,Q,m,X=0.,Y=0.,Z=0.,N0=92):
    P=[[(X+x,Y+r*math.cos(t),Z0+Z+r*math.sin(t)) for t in np.arange(N0)*math.tau/N0] for x,r in Q]
    return loft(c,n,P,m,False)


def pbr(N,k):
    rng=np.random.default_rng(735817+k*17981);X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(rng,8,N);b=lattice(rng,40,N);c=lattice(rng,132,N);d=lattice(rng,214,N)
    if k==0:
        G=.053*a+.041*b+.073*c+.065*d-.045*np.maximum(0.,c-.175)
        C=(.519,.305,.239);h=.157*G
    elif k==1:
        G=.031*a+.049*b+.066*c+.070*d;C=(.328,.247,.203);h=.160*G
    else:
        z=np.cos(math.tau*(69.*X+.11*c+.17*a))
        G=.058*a+.046*b+.045*c+.034*d-.080*np.maximum(0.,z)**7
        C=(.656,.483,.287);h=.182*G
    dy,dx=np.gradient(h);z=np.sqrt(1.+(dx*5.45)**2+(dy*5.45)**2)
    rgb=np.asarray(C)[None,None,:]*(.957+G[:,:,None])
    nm=np.stack((.5-2.725*dx/z,.5+2.725*dy/z,.5+.5/z),axis=-1)
    return [np.clip(q,0.,1.).astype(np.float32) for q in (rgb,nm)]

def mapped(out,n,rough,c,k):
    m,b=mat(n,rough,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as p:
        for A,B in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(p)/("H291_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H291 Ember Hem "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.554
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m



def materials(out):
    a=mapped(out,"H291 muted terracotta resilient molded exterior",.797,(.519,.305,.239),0)
    b=mapped(out,"H291 dark cocoa seal and continuous inner bead",.863,(.328,.247,.203),1)
    c=mapped(out,"H291 mellow ochre tactile silicone peel tongue",.809,(.656,.483,.287),2)
    return a,b,c

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H291 Ember Hem • detachable suitcase wheel cover",sc.collection)
    c["references"]=list(REFS);c["scope"]="Molded detachable tire cover only, with an open axle window and an independent non-loadbearing pull tab. Existing casing and rolling wheel are unexported photo fixtures. No compatibility or operating certification."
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

def hit(ray,n,p,d,L=45.):
    q=ray(n,tuple(p),tuple(d),L)
    if q is None:raise ValueError("witness missed actual geometry "+n+" at "+str(p))
    return np.asarray(q)
def rr(q):return math.hypot(q[1],q[2]-Z0)
def ftr(x):
    return float(np.interp(x,[p[0] for p in WHEEL_PROFILE],[p[1] for p in WHEEL_PROFILE]))
def radial(ray,x,t,inward=False):
    d=np.array((0.,math.cos(t),math.sin(t)))
    p=xyz(x,34. if inward else 0.,t)
    return rr(hit(ray,SHELL,p,-d if inward else d,45.))
def proof(W,ray):
    clear=[];wrap=[];lin=[];lip=[]
    T=np.linspace(.113,math.tau-.099,26,endpoint=False)
    for x in (-6.22,-4.91,-3.31,-1.93,.11,2.83,4.18,5.61,6.37):
        for t in T:
            t=float(t)
            a=radial(ray,x,t);b=radial(ray,x,t,True)
            g=a-ftr(x)
            if not .119<g<.49 or not 2.15<b-a<4.01:
                raise ValueError(f"actual independent cover must shield the tread with positive geometric fit, x={x}, gap={g}, wall={b-a}")
            clear.append(g);wrap.append(b-a)
    for t in T[:16]:
        x,y,z=xyz(0.,16.89,float(t))
        if ray(SHELL,(-17.1,y,z),(1.,0.,0.),35.) is not None:
            raise ValueError("continuous open axial center; wheel or axle not part of accessory")
        for s,r in ((-1,22.24),(1,18.62)):
            p=xyz(0.,r,float(t))
            a=hit(ray,SHELL,(s*18.5,p[1],p[2]),(-s,0.,0.),19.)
            if s*a[0]<8.11:raise ValueError("presence of the real return skirt, not a painted cover")
            lin.append(s*a[0])
    for t in (0.,1.609,3.292,4.899):
        k0=radial(ray,-9.31,t);k1=radial(ray,8.91,t)
        lip.append((k0,k1))
        if not 21.67<k0<22.01 or not 17.52<k1<17.64:
            raise ValueError("distinct return beads must wrap over both real sides of the tire")
        if not 3.11<TIRE_R-k0<3.49 or not 7.46<TIRE_R-k1<7.60:
            raise ValueError("rolling surface shield not physically retained by both edge beads")
    minimum=min(v[0] for v in lip);peel_min=minimum*(1.+.178*ease((9.31-1.15)/7.10))
    if not .35<peel_min-TIRE_R<.74:
        raise ValueError("posed stretch-around geometry must clear the old tread, not simulate an incompatible fit")
    a=W[SHELL][:,1:]-np.array((0.,Z0));b=W[TAB][:,1:]-np.array((0.,Z0))
    D=np.column_stack((np.sin(np.linspace(0.,math.tau,73)),np.cos(np.linspace(0.,math.tau,73))))
    d=np.max(-a@D.T,axis=0)-np.max(-b@D.T,axis=0)
    if min(d)<4.53:raise ValueError("bonded thumb pad should not replace real tread contact")
    H=np.concatenate(list(W.values()))
    if abs(H[:,2].min())>.00008:raise ValueError("native prepared cover resting surface must be grounded")
    def R(L):return [round(min(L),6),round(max(L),6)]
    return {"cover_is_not_a_replacement_wheel":True,
            "real_molded_total_xyz_mm":list(np.ptp(H,axis=0).round(6)),
            "radial_gap_to_defined_dry_caster_gauge_mm":R(clear),"real_continuous_molded_running_wall_mm":R(wrap),
            "outer_bead_open_radius_mm":R([v[1] for v in lip]),"leading_bead_open_radius_mm":R([v[0] for v in lip]),
            "unobstructed_axle_bore_samples":16,"actual_geometric_peel_opening_radial_margin_mm":round(peel_min-TIRE_R,6),
            "live_tab_floor_margin_during_unloaded_display_mm":R(d),"lightweight_geometric_witness_poses":73}
def verify(label):
    O={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if set(O)!={SHELL,TAB} or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in bpy.context.scene.objects):
        raise ValueError("the exact branded-free detachable cover and bonded pull tab")
    S=[];W={}
    for n,o in O.items():
        b=bmesh.new()
        try:
            b.from_mesh(o.data);b.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in b.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
            e=sum(not E.is_manifold for E in b.edges);v=b.calc_volume(signed=True)
            a=min((f.calc_area() for f in b.faces),default=0.)
            E=len(b.verts)-len(b.edges)+len(b.faces)
            if e or v<=0. or a<1.e-14 or not o.data.uv_layers or E!=(0 if n==SHELL else 2):
                raise ValueError(f"{n}: open={e}, volume={v}, minface={a}, Euler={E}, UV={len(o.data.uv_layers)}")
            W[n]=np.array([tuple(float(t)*1000. for t in q.co) for q in b.verts])
            S.append((n,len(b.verts),raw,round(v,15)))
        finally:b.free()
    return {"format":label,"parts":S,"dry_cover_and_defined_caster_gauge":proof(W,lambda n,p,d,L:cast(O[n],p,d,L)),"passed":True}

def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H291 Ember Hem")]
        if len(I)!=6 or any(not q.packed_file for q in I):raise ValueError("six internally packed PBR images")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=6 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("six embedded images and actual asset-only meshes")
    print("H291 QA "+json.dumps(R),flush=True)





CAM={
 "hero":((.093,-.111,.117),(.001,-.001,.030),.095,.864),
 "fit":((.117,-.125,.102),(.001,-.001,.040),.102,.839),
 "pair":((.103,-.166,.120),(.003,-.001,.039),.120,.818),
 "beads":((.118,-.042,.080),(.003,-.002,.030),.080,.869),
 "peel":((.120,-.136,.113),(.015,-.001,.040),.116,.835),
 "roll":((.131,-.131,.101),(.001,-.017,.038),.103,.828),
 "tread":((.029,-.126,.112),(.002,-.015,.047),.080,.843),
 "inside":((-.110,-.073,.103),(-.002,.003,.028),.089,.882)}
RT=math.radians(33.0)
def tr(x,y,z):return Matrix.Translation(Vector((x*.001,y*.001,z*.001)))
def rolling():
    V=np.asarray(sleeve_coords(),dtype=float).reshape(-1,3)
    A=V[:,1:]-np.array((0.,Z0))
    q=np.linspace(0.,RT,42)
    h=-np.min(A@np.column_stack((np.sin(q),np.cos(q))).T,axis=0)
    d=float((h[:-1]+h[1:])@np.diff(q)*.5)
    return -d,float(h[-1]-Z0)
def deform(o):
    A=np.asarray(sleeve_coords(),dtype=float).reshape(-1,3)*.001
    B=np.asarray(sleeve_coords(True),dtype=float).reshape(-1,3)*.001
    Q=np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices])
    if len(Q)==len(A) and np.max(np.abs(Q-A))<1.e-7:I=np.arange(len(A))
    else:
        from mathutils.kdtree import KDTree
        kd=KDTree(len(A))
        for j,p in enumerate(A):kd.insert(Vector(tuple(p)),j)
        kd.balance();I=[]
        for p in Q:
            _,j,d=kd.find(Vector(tuple(p)))
            if d>1.e-7:raise ValueError("photographic collar cannot deform a nonneutral archive")
            I.append(j)
    inv=o.matrix_world.inverted()
    for v,j in zip(o.data.vertices,I,strict=True):v.co=inv@Vector(tuple(B[j]))
    o.data.update()
def pose(sc,v):
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    if v=="peel":
        deform(O[SHELL])
        for o in O.values():o.matrix_world=tr(16.05,0.,6.34)@o.matrix_world
    if v=="pair":
        for o in O.values():o.matrix_world=tr(14.1,0.,0.)@o.matrix_world
    if v=="roll":
        y,z=rolling();A=tr(0.,y,Z0+z)@Matrix.Rotation(RT,4,"X")@tr(0.,0.,-Z0)
        for o in O.values():o.matrix_world=A@o.matrix_world
def wheel(c,j,x,y,z,m,s=1):
    dark,hub,pin=m
    tire=lambda Q:[(s*a,b) for a,b in Q]
    Q=tire(WHEEL_PROFILE+((7.45,16.92),(7.15,16.78),(-7.18,16.78),(-7.51,16.92)))
    P=[[(x+a,y+r*math.cos(t),Z0+z+r*math.sin(t)) for t in np.arange(96)*math.tau/96] for a,r in Q]
    loft(c,"Photo only defined unbranded old suitcase tread "+str(j),P,dark)
    polar(c,"Photo only independent near caster side hub "+str(j),
          tire(((7.46,16.28),(7.67,16.94),(8.21,16.94),(8.36,16.52))),hub,x,y,z)
    polar(c,"Photo only independent cutaway axle end "+str(j),
          tire(((8.21,3.79),(8.42,4.44),(9.49,4.44),(9.67,3.77))),pin,x,y,z)
    polar(c,"Photo only contrasting inboard visible hub shoulder "+str(j),
          tire(((-7.69,16.35),(-7.61,16.94),(-7.42,16.94))),hub,x,y,z)
def photo(c,v):
    f=mat("Photo only warm low walnut ink entry floor",.861,(.172,.141,.106))[0]
    b=mat("Photo only darker olive plaster distant wall",.919,(.166,.171,.139))[0]
    bb(c,"Photo only dark olive warm satin floor",(-1030.,1060.),(-1040.,1055.),(-18.,-.060),38.,f)
    bb(c,"Photo only room backdrop beyond close product",(-970.,970.),(247.4,281.),(-.32,634.),17.,b)
    if v not in ("fit","pair","peel","roll"):return
    dark=mat("Photo only worn neutral charcoal spinner tread",.855,(.139,.143,.133))[0]
    hub=mat("Photo only subdued aged titanium wheel side",.616,(.302,.312,.272),.19)[0]
    p=mat("Photo only aged gray rigid axle and bracket",.509,(.286,.289,.266),.48)[0]
    s=mat("Photo only suitcase warm muted sage shell corner",.654,(.368,.440,.351))[0]
    t=mat("Photo only dark gusset seam on unbranded shell",.81,(.195,.218,.170))[0]
    y,z=rolling() if v=="roll" else (0.,6.34 if v=="peel" else 0.)
    if v=="pair":
        wheel(c,0,14.1,y,z,(dark,hub,p));wheel(c,1,-14.1,y,z,(dark,hub,p),-1)
        e=mat("Photo only warm terracotta matching opposite protector demonstration",.821,(.489,.265,.169))[0]
        d=mat("Photo only matched clay dark inner silicone",.861,(.359,.213,.163))[0]
        q=mat("Photo only warm thumb tongue counterpart",.805,(.613,.399,.228))[0]
        A=cover(c,(e,d),"Photo only second identical cover on generic twin wheel")
        B=thumb(c,q,"Photo only second cover's matching thumb tongue")
        V=tr(-14.1,0.,0.)@Matrix.Rotation(math.pi,4,"Z")
        A.matrix_world=V@A.matrix_world;B.matrix_world=V@B.matrix_world
        x=0.
    else:
        wheel(c,0,0.,y,z,(dark,hub,p));x=-15.32
    span=(-24.47,24.47) if v=="pair" else (-18.41,9.06)
    polar(c,"Photo only dry genuine axle through the staged caster",
          ((span[0],3.09),(span[0]+.55,3.78),(span[1]-.5,3.78),(span[1],3.18)),p,0.,y,z)
    bb(c,"Photo only dry spinner grounded-shaft scene bracket",(x-3.04,x+3.04),
       (y-7.4,y+8.65),(Z0+z-5.43,Z0+z+33.24),2.98,p)
    bb(c,"Photo only suitcase chassis bottom gusset",(-29.,30.),(y-26.,y+32.5),
       (z+Z0+31.73,z+Z0+40.16),8.5,t)
    bb(c,"Photo only plain luggage lower corner cropped as context",(-37.,39.),(y-30.24,y+45.2),
       (z+Z0+38.67,z+Z0+128.3),12.15,s)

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
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.10
    sc.world=bpy.data.worlds.new("Photo only warm muted apartment ambient ceiling")
    sc.world.use_nodes=True;q=sc.world.node_tree.nodes["Background"]
    q.inputs["Color"].default_value=(.531,.508,.457,1.);q.inputs["Strength"].default_value=.347
    for n,P,w,W,H,c,K in (
        ("broad warm edge to show molded annular side and peel tongue",(.071,-.160,.187),20.1,.104,.117,(1.,.888,.745),(.003,-.004,.035)),
        ("quiet cool raking light down actual shallow curved tread",(-.112,-.041,.133),12.7,.062,.101,(.831,.932,1.),(.006,.004,.035)),
        ("soft afternoon warmth behind the witness enclosure",(.077,.153,.169),17.9,.113,.138,(1.,.941,.791),(-.003,.007,.039)),
        ("low front fill for clear true opening",(.061,-.114,.041),3.7,.071,.092,(.964,.927,.826),(.002,-.008,.028))):
        bpy.ops.object.light_add(type="AREA",location=P);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=W;o.data.size_y=H;o.data.color=c;aim(o,K)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
