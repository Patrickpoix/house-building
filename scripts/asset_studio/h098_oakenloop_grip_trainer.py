"""H098 / Oakenloop. Original torsion-grip trainer, editable geometric study.

A through-pinned clevis carries a continuous tangential-legged spring above
the hinge, two shaped oiled ash grips with olive contact inserts, and real
bored assembly interfaces. Still photographs show two unloaded illustrative
positions only; the model makes no force, health, or certification claim.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png
from h002_boot_jack import blank,flat,rounded

ID="H098"
REFS=("https://www.ironmind.com/product-info/ironmind-grippers/captains-of-crush-grippers",
      "https://harbingerfitness.com/products/power-hand-grip",
      "https://ironmind.com/export/sites/ironmind/.galleries/pdfs/IM-ProductDesignBrochureWEB-101218.pdf")
VIEWS=("hero","open","squeezed","spring","grip","pivot","side","stack")
REST=math.radians(24.0);CLOSE=math.radians(11.7)
PY=54.8;ZBASE=18.30
SR0=8.70;WIRE=1.22;AS=30.82;ZL=45.56;ZR=61.39
SPRING="01 Real unbroken torsion wire with opposite tangible legs"
PIN="02 Through axle with shoulder and chamfered bottom"
LOW="03 Left lower clevis eye and radial cheek"
HIGH="04 Left upper clevis eye and radial cheek"
TNG="05 Right fork tongue eye and radial cheek"
COL0="06 Lower porous bronze thrust washer"
COL1="07 Upper porous bronze thrust washer"
HEAD="08 Crown turned bronze flanged axle retainer"
TORSION_WALL=5.35
SIDES=("L","R")
def tag(k,s):return ("L " if s<0 else "R ")+k
def nlist(k):return tuple(tag(k,s) for s in (-1,1))
SOCK=nlist("visible tangential through-eye for continuous wire")
POST=nlist("rising cast support beneath captured wire eye")
SPINE=nlist("continuous dark metal grip shaft and shoulder")
WOOD=nlist("shaped oiled ash sleeve with open shaft bore")
INLAY=nlist("bonded sage contact field with shallow real ridges")
END=nlist("satin brass bottom closing plug and undercut seat")
PARTS={SPRING,PIN,LOW,HIGH,TNG,COL0,COL1,HEAD,*SOCK,*POST,*SPINE,*WOOD,*INLAY,*END}
ANNULAR={LOW,HIGH,TNG,COL0,COL1,HEAD,*SOCK,*WOOD}
EXPECTED=len(PARTS)
TURNS=5;NB=18
OUTER=((33.9,4.79,5.10),(35.5,5.72,5.84),(39.7,6.54,7.04),(47.4,7.89,8.36),
       (60.2,9.05,9.55),(76.4,10.01,10.23),(87.5,10.60,10.66),
       (100.6,10.95,10.15),(110.2,10.43,9.69),(117.5,9.58,8.84),
       (121.6,8.90,8.23),(123.83,8.56,7.91),(124.92,8.12,7.44))
B0=3.34;B1=3.72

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
    # Native build orients the mirrored cheeks, bored seats and coiled
    # wire as closed surfaces before exporting either format.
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




def u1(t):return min(1.,max(0.,t))
def ease(t):
    t=u1(t);return t*t*(3.-2.*t)
def inc(t,a,b):return ease((t-a)/(b-a))
def norm(v):
    a=np.asarray(v,dtype=float);return a/max(1.e-12,float(np.linalg.norm(a)))
def fr(x,u,z,a):
    return (x*math.cos(a)+u*math.sin(a),PY+x*math.sin(a)-u*math.cos(a),z)
def turn(V,a):
    a0=np.asarray(V,dtype=float);y=a0[:,1]-PY
    return np.column_stack((a0[:,0]*math.cos(a)-y*math.sin(a),
                            PY+a0[:,0]*math.sin(a)+y*math.cos(a),a0[:,2]))
def shell(c,n,A,m,closed=True,smooth=True):
    P=np.asarray(A,dtype=float);J,K,_=P.shape;V=P.reshape(-1,3);F=[];U=[]
    ds=np.linalg.norm(np.roll(P,-1,axis=0)-P,axis=2).mean(axis=1)
    X=np.r_[0.,np.cumsum(ds[:J if closed else J-1])]
    for j in range(J if closed else J-1):
        m0=(j+1)%J
        for i in range(K):
            k=(i+1)%K
            F.append((j*K+i,j*K+k,m0*K+k,m0*K+i))
            U.append(((i/K,X[j]/X[-1]),((i+1)/K,X[j]/X[-1]),((i+1)/K,X[j+1]/X[-1]),(i/K,X[j+1]/X[-1])))
    if not closed:
        f=(tuple(range(K-1,-1,-1)),tuple((J-1)*K+i for i in range(K)))
        F.extend(f);U.extend(faces_to_uv(V,f))
    return mesh(c,n,V,F,m,U,smooth=smooth)
def lathe(c,n,A,m,axis=None,closed=True,N=60):
    if axis is None:axis=lambda a,x,y:(x,PY+y,a)
    T=np.arange(N)*math.tau/N
    Q=np.array([[axis(a,float(r(x) if callable(r) else r)*math.cos(x),
                        float(r(x) if callable(r) else r)*math.sin(x)) for x in T] for a,r in A])
    return shell(c,n,Q,m,closed)
def center(a,r):
    phi0=-math.pi/2.-a;phi1=-math.pi/2.+a;k=math.acos(r/AS)
    q0=phi0+k;q1=phi1-k+math.tau*TURNS
    A=np.array((AS*math.cos(phi0),PY+AS*math.sin(phi0),ZL))
    B=np.array((AS*math.cos(phi1),PY+AS*math.sin(phi1),ZR))
    T=np.linspace(q0,q1,387)
    H=np.column_stack((r*np.cos(T),PY+r*np.sin(T),np.linspace(ZL,ZR,len(T))))
    return np.concatenate((np.linspace(A,H[0],31)[:-1],H,np.linspace(H[-1],B,31)[1:])),q1-q0
def length(P):return float(np.linalg.norm(np.diff(P,axis=0),axis=1).sum())
L0=length(center(REST,SR0)[0])
def flex(a):
    lo,hi=8.36,9.38
    for _ in range(38):
        r=(lo+hi)*.5;P,q=center(a,r)
        if length(P)>L0:hi=r
        else:lo=r
    return center(a,r)[0],r,q
def springloops(P):
    D=[norm(P[1]-P[0])]+[norm(p-q) for p,q in zip(P[2:],P[:-2])]+[norm(P[-1]-P[-2])]
    a=np.array((0.,0.,1.));Q=[];T=np.arange(NB)*math.tau/NB
    for j,(p,b) in enumerate(zip(P,D,strict=True)):
        a=norm(a-np.dot(a,b)*b);c=np.cross(b,a)
        R=WIRE*(.94 if j in (0,len(P)-1) else 1.)
        Q.append(p+R*(np.cos(T)[:,None]*a+np.sin(T)[:,None]*c))
    return np.array(Q)
def socketframe(P,j):
    E=P[0 if j==0 else -1]
    D=norm(E-P[1 if j==0 else -2]);X=np.array((D[1],-D[0],0.));B=np.array((0.,0.,1.))
    return E,D,X,B
def cheek(c,n,a,z0,z1,m):
    def R(t):
        v=(math.cos(t-math.pi*.5)-.76)/.24
        return 10.85+20.55*max(0.,v)**2.75
    A=[(z0,lambda t:R(t)-.43),(z0+.36,R),(z1-.36,R),(z1,lambda t:R(t)-.43),
       (z1,5.56),(z1-.33,TORSION_WALL),(z0+.33,TORSION_WALL),(z0,5.56)]
    return lathe(c,n,A,m,lambda z,x,y:fr(x,y,z,a),N=96)
def zshape(k,u):
    P=np.array(OUTER)
    X=float(np.interp(u,P[:,0],P[:,k]))
    return X
def ZCENTER(u):return 32.26+.89*math.sin((u-36.)*math.pi/100.)+.42*inc(u,76.,110.)
def woodloops(a):
    U=sorted(set(list(map(float,np.linspace(33.9,124.92,71)))+[r[0] for r in OUTER]))
    def rad(u,rx,rz,t):
        C=(abs(math.cos(t))**.93)*math.copysign(1.,math.cos(t))
        S=(abs(math.sin(t))**.96)*math.copysign(1.,math.sin(t))
        return fr(rx*C,u,ZCENTER(u)+rz*S,a)
    S=[(u,zshape(1,u),zshape(2,u)) for u in U]+[
       (124.92,7.39,6.85),(124.92,3.77,4.10),(124.45,B0,B1),(34.26,B0,B1),(33.9,3.67,4.09)]
    T=np.arange(64)*math.tau/64
    return [[rad(u,x,z,float(t)) for t in T] for u,x,z in S]
def gripgo(c,n,a,s,m):
    # Tongue-shaped bonded pad with a concave underside seated into the
    # curved wooden sleeve. Pairs are mirror-canted without mirror normals.
    U=np.linspace(45.3,118.5,59);V=np.linspace(-1.,1.,25)
    F=[];Uvs=[];W=[]
    for h in (0,1):
        for i,u in enumerate(U):
            A=.075+.710*math.sin(math.pi*i/(len(U)-1))**.48
            for v in V:
                t=math.pi*.5+s*.228+A*v
                taper=max(0,1-v*v)**.69*max(.034,math.sin(math.pi*i/(len(U)-1)))**.64
                b=-.194 if not h else .218+taper*(.529+.271*max(0.,math.cos((u-48)*math.tau/11.4+.70*v))**5)
                co=math.copysign(abs(math.cos(t))**.93,math.cos(t))
                si=math.copysign(abs(math.sin(t))**.96,math.sin(t))
                W.append(fr((zshape(1,u)+b)*co,u,ZCENTER(u)+(zshape(2,u)+b)*si,a))
    nu,nv=len(U),len(V);K=nu*nv
    for b in (0,K):
        for i in range(nu-1):
            for j in range(nv-1):
                q=b+i*nv+j;F.append((q,q+1,q+nv+1,q+nv))
                Uvs.append(((i/(nu-1),j/(nv-1)),(i/(nu-1),(j+1)/(nv-1)),((i+1)/(nu-1),(j+1)/(nv-1)),((i+1)/(nu-1),j/(nv-1))))
    B=list(range(nv))+[i*nv+nv-1 for i in range(1,nu)]+list(range(K-2,K-nv-1,-1))+list(range(K-2*nv,0,-nv))
    for i,j in zip(B,B[1:]+B[:1]):
        F.append((i,j,j+K,i+K));Uvs.extend(faces_to_uv(W,F[-1:]))
    return mesh(c,n,W,F,m,Uvs,smooth=True)
def ell(c,n,A,a,m,closed=False):
    Q=[[fr(x*math.cos(t),u,ZCENTER(u)+z*math.sin(t),a) for t in np.arange(64)*math.tau/64]
       for u,x,z in A]
    return shell(c,n,Q,m,closed)
def block(c,n,x0,x1,u0,u1,z0,z1,r,m,a=0.):
    V,F,U=blank(rounded(x0,x1,u0,u1,r),flat(z0),flat(z1))
    return mesh(c,n,[fr(*p,a) for p in V],F,m,U)
def product(c,M):
    w,g,m,b,d=M
    P=flex(REST)[0];shell(c,SPRING,springloops(P),d,False)
    lathe(c,PIN,[(18.30,6.04),(18.63,6.54),(19.46,6.74),(20.87,6.74),(21.28,6.29),
                  (21.58,4.89),(64.44,4.89),(64.84,4.55),(66.13,4.57),(66.52,4.24)],d,closed=False)
    cheek(c,LOW,-REST,22.86,26.30,m);cheek(c,HIGH,-REST,38.21,41.82,m);cheek(c,TNG,REST,30.31,34.59,m)
    for n,z in ((COL0,26.67),(COL1,35.06)):
        h=2.70 if n==COL0 else 2.74
        lathe(c,n,((z,6.81),(z+.20,7.13),(z+h-.20,7.13),(z+h,6.81),
                   (z+h,5.35),(z+h-.16,5.17),(z+.16,5.17),(z,5.35)),b)
    lathe(c,HEAD,((64.75,5.70),(65.06,6.38),(65.75,6.50),(66.36,6.33),(66.80,5.94),
                 (66.93,4.92),(66.57,4.72),(65.02,4.72),(64.75,4.83)),b)
    for j,s in enumerate((-1,1)):
        a=REST*s
        E,D,X,B=socketframe(P,j)
        lathe(c,SOCK[j],((-2.75,2.69),(-2.48,3.10),(1.13,3.10),(1.46,2.72),
                         (1.46,1.68),(1.21,1.48),(-2.45,1.48),(-2.75,1.68)),b,
                         lambda u,x,z:tuple(E+D*u+X*x+B*z))
        zz=ZL if j==0 else ZR
        block(c,POST[j],-3.57,3.57,24.6,34.4,25.91 if j==0 else 33.96,zz-1.71,2.21,m,a)
        ell(c,SPINE[j],((22.05,2.83,2.94),(23.31,3.91,3.42),(32.74,3.88,3.44),
                         (34.35,3.14,3.47),(40.24,3.14,3.47),(119.86,3.14,3.47),
                         (123.41,3.10,3.43),(124.29,2.91,3.21)),a,m)
        shell(c,WOOD[j],woodloops(a),w)
        gripgo(c,INLAY[j],a,s,g)
        # Small plug spigot ends at the shaft tip, then flares outside the wood.
        ell(c,END[j],((124.36,3.21,3.56),(124.88,3.22,3.58),(125.03,7.77,7.13),
                       (125.52,8.14,7.47),(127.82,8.06,7.38),(128.73,7.51,6.86),
                       (129.33,6.66,6.08)),a,b)


def pbr(N,k):
    rng=np.random.default_rng(918823+k*43991);X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(rng,8,N);b=lattice(rng,29,N);c=lattice(rng,106,N);d=lattice(rng,211,N)
    if k==0:
        f=math.tau*(45.*X+.27*a+.11*b+.19*np.sin(math.tau*(Y*1.62+X*2.31)))
        G=.101*a+.057*b+.040*c+.030*d-.240*np.maximum(0.,np.cos(f))**9
        C=(.668,.460,.289);h=.224*G
    elif k==1:
        G=.086*a+.073*b+.090*c+.061*d;C=(.398,.459,.294);h=.238*G
    elif k==2:
        z=np.cos(math.tau*(90.*Y+.107*b))
        G=.025*a+.069*b+.070*c+.045*d+.055*z;C=(.237,.256,.225);h=.133*G
    else:
        z=np.sin(math.tau*(113.*X+.100*c))
        G=.046*a+.024*b+.041*c+.022*d+.033*z;C=(.561,.556,.525);h=.092*G
    dy,dx=np.gradient(h);z=np.sqrt(1.+(dx*5.45)**2+(dy*5.45)**2)
    rgb=np.asarray(C)[None,None,:]*(.962+G[:,:,None])
    nm=np.stack((.5-2.725*dx/z,.5+2.725*dy/z,.5+.5/z),axis=-1)
    return [np.clip(q,0.,1.).astype(np.float32) for q in (rgb,nm)]

def mapped(out,n,rough,c,k):
    m,b=mat(n,rough,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as p:
        for A,B in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(p)/("H098_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H098 Oakenloop "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.529
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m



def materials(out):
    a=mapped(out,"H098 honey blond oiled ash longitudinal grain",.561,(.668,.460,.289),0)
    b=mapped(out,"H098 molded sage olive textured contact pad",.857,(.398,.459,.294),1)
    c=mapped(out,"H098 softly textured graphite forged yokes",.548,(.237,.256,.225),2)
    d=mat("H098 warm brushed bronze turned journals and seats",.493,(.476,.289,.138),.576)[0]
    e=mapped(out,"H098 dark satin stainless continuous wire",.404,(.561,.556,.525),3)
    c.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.36
    e.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.68
    return a,b,c,d,e



def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H098 Oakenloop • warm torsion grip trainer",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original clevis, axle, uninterrupted torsion coil, independently editable wood grips, two bored wire seats, and grip pads. Native verification of shape and unloaded geometry only; no force or health claim."
    product(c,materials(a.out))
    for o in sc.objects:o.matrix_world=tr(0.,0.,-ZBASE)@o.matrix_world
    bpy.context.view_layer.update();verify("preflight")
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


def cast_authored(o,p,d,L):
    x,y,z=p
    q=cast(o,(x,y,z-ZBASE),d,L)
    return None if q is None else (q[0],q[1],q[2]+ZBASE)


def hit(ray,n,p,d,L=20.):
    q=ray(n,tuple(p),tuple(d),L)
    if q is None:raise ValueError("real surface required: "+n+" at "+str(p))
    return np.asarray(q)
def check(n,a,b,t):
    if abs(a-b)>t:raise ValueError(f"{n}: {a:.8f}, expected {b:.8f} ± {t:.8f} mm")
def seated(P,j,ray):
    E,D,V,B=socketframe(P,j)
    A=E-1.31*D
    a=hit(ray,SPRING,A,B,3.8);b=hit(ray,SOCK[j],A,B,3.8)
    f=float(np.dot(b-a,B))
    if not .165<f<.354:raise ValueError("real tangential wire/seat radial slip gap")
    a1=hit(ray,SOCK[j],A,V,3.65)
    check("real tangential seat circle",float(np.dot(a1-A,V)),1.48,.008)
    if ray(SOCK[j],tuple(E-4.1*D),tuple(D),8.5) is not None:
        raise ValueError("real through seat axis")
    return f
def squeezeproof(W):
    G=[];SH=[];LL=[];OT=[];RI=[]
    P0=flex(REST)[0]
    for t in np.linspace(REST,CLOSE,45):
        P,R,q=flex(float(t));LL.append(length(P));RI.append(R)
        h=((ZR-ZL)*math.tau/q);SH.append(h-2.*WIRE)
        ells=[turn(np.concatenate((W[WOOD[j]],W[INLAY[j]],W[END[j]])),
                   s*(t-REST))[:,0] for j,s in enumerate((-1,1))]
        w=float(np.min(ells[1])-np.max(ells[0]));G.append(w)
        if w<=.80:raise ValueError("opposing grip envelope must never collide in exhibited travel")
        for j,s in enumerate((-1,1)):
            a0,d0,v0,_=socketframe(P0,j);a,d,V,B=socketframe(P,j)
            rot=s*(float(t)-REST);C=np.array((d0[0]*math.cos(rot)-d0[1]*math.sin(rot),
                                           d0[0]*math.sin(rot)+d0[1]*math.cos(rot),0.))
            check("spring endpoints follow actual seat center",float(np.linalg.norm(a-turn(np.array((a0,)),rot)[0])),0.,1.e-7)
            # Tilt of tangential leg is compared over insertion depth to the
            # original mount rather than pretending the eye can rotate freely.
            shaft_axis_error=float(np.linalg.norm(np.cross(C,d)))*2.45
            if shaft_axis_error>.062:raise ValueError("moving tangential leg binds in fixed eye")
            OT.append(shaft_axis_error)
    if min(SH)<.80 or max(LL)-min(LL)>1.e-7 or G[0]-G[-1]<13.:raise ValueError("unloaded articulated travel proof")
    return G,SH,LL,OT,RI
def proof(W,ray):
    P,R,q=flex(REST);G,SH,LL,OT,RI=squeezeproof(W)
    clear=[];D=[]
    for name,z,bore,pin in ((LOW,24.28,5.35,4.89),(TNG,32.49,5.35,4.89),(HIGH,39.61,5.35,4.89),
                   (COL0,28.11,5.17,4.89),(COL1,36.69,5.17,4.89),(HEAD,65.82,4.72,4.56)):
        p=np.array((0.,PY,z))
        for t in (.071,.692,2.916,4.016,5.11):
            a=(math.cos(t),math.sin(t),0.)
            r=float(np.linalg.norm(hit(ray,name,p,a)-p))
            k=float(np.linalg.norm(hit(ray,PIN,p,a)-p))
            check("actual spindle hole",r,bore,.011);check("actual spindle bearing radius",k,pin,.015)
            clear.append(r-k)
    for j,s in enumerate((-1,1)):
        a=s*REST;d=np.array((math.cos(a),math.sin(a),0.))
        for t in (52.3,71.4,95.7,109.3):
            p=np.array(fr(0.,t,ZCENTER(t),a))
            r=float(np.linalg.norm(hit(ray,WOOD[j],p,d)-p))
            k=float(np.linalg.norm(hit(ray,SPINE[j],p,d)-p))
            if not .182<r-k<.235:raise ValueError("editable ash sleeve not supported by captured handle spine")
            D.append(r-k)
    seating=[seated(P,j,ray) for j in range(2)]
    # Independently hit the top and bottom of each physical turn along a
    # single axial line distant from the two tangential wire legs.
    z=ZL-1.80;roots=[];phase=math.radians(45.2)
    a=(R*math.cos(phase),PY+R*math.sin(phase))
    for i in range(14):
        w=ray(SPRING,(a[0],a[1],z),(0.,0.,1.),25.)
        if w is None:break
        roots.append(float(w[2]));z=w[2]+.012
    sections=np.diff(roots)
    if len(roots) not in (8,10) or len(sections)<5 or min(sections)<.61 or max(sections)>2.63:
        raise ValueError("physical spatial turns or nongapped coil bore not hit as modeled: "+str(roots))
    axis0=np.min(W[PIN][:,2])
    h=np.concatenate([W[n] for n in W],axis=0)
    if abs(h[:,2].min()-axis0)>1.e-5 or abs(axis0-ZBASE)>1.e-5:raise ValueError("actual grounded bottom axle support plane")
    limits=lambda q:[round(min(q),6),round(max(q),6)]
    return {"dimensions_xyz_mm":list(np.ptp(h,axis=0).round(5)),
        "real_axle_journal_radial_gap_mm":limits(clear),"wood_metal_grip_shaft_fit_mm":limits(D),
        "actual_bored_tangential_eye_gap_mm":limits(seating),"actual_axial_coil_surface_separations_mm":limits(sections),
        "illustrated_positions_axis_angles_deg":[round(math.degrees(2*REST),4),round(math.degrees(2*CLOSE),4)],
        "real_opposed_grip_edge_open_and_squeezed_mm":[round(G[0],6),round(G[-1],6)],
        "continuous_wire_arc_length_mm":round(L0,6),"unloaded_sampled_hinge_positions":len(G),
        "computed_turn_free_spacing_during_illustration_mm":limits(SH),
        "computed_change_winding_radius_mm":limits(RI),"eye_axis_deviation_over_captured_leg_mm":limits(OT)}
def verify(label):
    O={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if set(O)!=PARTS or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in bpy.context.scene.objects):
        raise ValueError("only standalone editable parts allowed")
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
            if E!=(0 if n in ANNULAR else 2):raise ValueError("solid or real through-bore topology "+n)
            W[n]=np.array([tuple(float(t)*1000. for t in q.co) for q in b.verts])+np.array((0.,0.,ZBASE))
            S.append((n,len(b.verts),raw,round(v,15)))
        finally:b.free()
    return {"format":label,"parts":S,"geometry_fit_and_motion":proof(W,lambda n,p,d,L:cast_authored(O[n],p,d,L)),"passed":True}

def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H098 Oakenloop")]
        if len(I)!=8 or any(not q.packed_file for q in I):raise ValueError("eight internally packed PBR images")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=8 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("eight embedded images and actual asset-only meshes")
    print("H098 QA "+json.dumps(R),flush=True)





CAM={
 "hero":((.175,-.301,.228),(-.014,-.015,.020),.203,.826),
 "open":((.019,-.174,.418),(-.009,-.003,.021),.191,.913),
 "squeezed":((.019,-.174,.418),(-.009,-.003,.021),.191,.913),
 "spring":((.087,-.081,.143),(0.,.039,.037),.102,.845),
 "grip":((.165,-.178,.153),(.037,-.045,.018),.097,.831),
 "pivot":((.139,-.059,.084),(0.,.041,.023),.108,.840),
 "side":((.242,-.076,.061),(.000,-.005,.023),.183,.741),
 "stack":((.207,-.294,.231),(-.025,-.016,.067),.258,.835)}
def tr(x,y,z):return Matrix.Translation(Vector((x*.001,y*.001,z*.001)))
def transform(t):return tr(0.,PY,0.)@Matrix.Rotation(t,4,"Z")@tr(0.,-PY,0.)
def spring_pose(o):
    A=springloops(flex(REST)[0]).reshape(-1,3)*.001
    B=springloops(flex(CLOSE)[0]).reshape(-1,3)*.001
    A[:,2]-=ZBASE*.001;B[:,2]-=ZBASE*.001
    Q=np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices])
    if len(Q)==len(A) and np.max(np.abs(Q-A))<2.e-7:
        I=np.arange(len(A))
    else:
        from mathutils.kdtree import KDTree
        tr0=KDTree(len(A))
        for j,p in enumerate(A):tr0.insert(Vector(tuple(p)),j)
        tr0.balance();I=[]
        for p in Q:
            _,j,r=tr0.find(Vector(tuple(p)))
            if r>2.e-7:raise ValueError("rest spring has drifted from the neutral archive geometry")
            I.append(j)
    inv=o.matrix_world.inverted()
    for v,j in zip(o.data.vertices,I,strict=True):v.co=inv@Vector(tuple(B[j]))
    o.data.update()
def pose(sc,v):
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    if v=="squeezed":
        spring_pose(O[SPRING])
        for n,o in O.items():
            j=-1 if n in (LOW,HIGH) or n.startswith("L ") else 1 if n==TNG or n.startswith("R ") else 0
            if j:o.matrix_world=transform(j*(CLOSE-REST))@o.matrix_world
    if v=="stack":
        lifts={PIN:-12.,LOW:0.,HIGH:34.,TNG:18.,COL0:8.,COL1:26.,SPRING:59.,HEAD:82.,
               SOCK[0]:59.,SOCK[1]:59.}
        for n,g in lifts.items():O[n].matrix_world=tr(0.,0.,g)@O[n].matrix_world
        for n in (*SPINE,*POST,*WOOD,*INLAY,*END):
            O[n].matrix_world=tr(-17. if n.startswith("L ") else 17.,-13.,0.)@O[n].matrix_world
    z=min((o.matrix_world@q.co).z for o in O.values() for q in o.data.vertices)
    for o in O.values():o.matrix_world=tr(0.,0.,-1000.*z)@o.matrix_world
def photo(c,v):
    f=mat("Photo only warm slate putty work surface",.89,(.162,.149,.120))[0]
    b=mat("Photo only dusky taupe room wall",.923,(.208,.170,.126))[0]
    block(c,"Photo only clean warm floor",-1140.,1114.,-1233.,1158.,-25.,-.048,44.,f)
    block(c,"Photo only soft skyline",-1220.,1310.,-371.,-323.,-.43,990.,21.,b)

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
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.13
    sc.world=bpy.data.worlds.new("Photo only warm muted apartment ambient ceiling")
    sc.world.use_nodes=True;q=sc.world.node_tree.nodes["Background"]
    q.inputs["Color"].default_value=(.531,.508,.457,1.);q.inputs["Strength"].default_value=.347
    for n,P,w,W,H,c,K in (
        ("diffused warm broad side light on the two ash grips",(-.181,-.192,.298),42.4,.206,.190,(1.,.899,.758),(-.012,-.009,.019)),
        ("tighter neutral glance along the actual spring windings",(.169,.092,.222),30.7,.115,.100,(.891,.935,1.),(-.008,.048,.032)),
        ("quiet backlight separates wood from neutral stage",(-.073,.194,.217),26.6,.171,.181,(1.,.933,.813),(.015,.010,.019)),
        ("very low warm key fills visible journals",(.047,-.143,.097),5.7,.101,.136,(.937,.919,.836),(.008,.035,.022))):
        bpy.ops.object.light_add(type="AREA",location=P);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=W;o.data.size_y=H;o.data.color=c;aim(o,K)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
