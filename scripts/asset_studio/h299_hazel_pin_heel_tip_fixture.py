"""H299 · Hazel Pin, a pocket heel-tip exchange fixture with a protected saddle.

Small opening C frame, independent paired steel clamp faces, actual axial
draw screw and lined heel cradle. A floating extension and separate press
puck share one centerline in the demonstration poses. Original geometry;
unloaded shop-tool fit only, not repair instructions, load or universal fit.
Heel, dowel and replacement-tip witnesses are photography-only.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png
from h002_boot_jack import blank,flat,rounded

ID="H299"
REFS=("https://www.scarletfreshshoe.com/products/long-nose-pliers",
      "https://www.casalitaly.com/en/inflex-pin/",
      "https://www.tradigo.it/blufox/sottotacchi_en.html",
      "https://patents.google.com/patent/US5448816A/en",
      "https://patentimages.storage.googleapis.com/aa/5c/09/e1e9e284115955/US2992445.pdf")
VIEWS=("hero","grip","extract","press","saddle","lead","lower","parts")
BASE="01 Low umber stand with long floor pads"
FEET="02 Four recessed elastomer floor pads"
FRAME="03 Rigid cast open C frame"
INSET="04 Bronze belly datum inset and set screws"
SADDLE="05 Open horseshoe heel cradle"
LINER="06 Soft lined open heel collar"
NUT="07 Female guided steel lead nut"
GUIDE="08 Two true lateral antirotation guides"
EARS="09 Two bronze planted guide seats"
SCREW="10 Helical moving draw screw"
WHEEL="11 Walnut lobed handwheel"
HEAD="12 Captive shoulder adapter at draw bridge"
BRIDGE="13 Captive annular carriage crosshead"
SLIDE="14 Twin real sliding bronze guide sleeves"
JAW=("15 Guided hardened left V jaw","16 Moving hardened right V jaw")
SIDE="17 Captured right clamp actuator shaft"
GRIP="18 Ribbed small walnut clamp thumb knob"
PUCK="19 Replaceable heel-tip pressure puck"
DOCK="20 Recessed retaining puck seat on base"
BOLTS="21 Upper shell cross fasteners and guide stops"
NAMES=(BASE,FEET,FRAME,INSET,SADDLE,LINER,NUT,GUIDE,EARS,SCREW,WHEEL,HEAD,BRIDGE,SLIDE,*JAW,SIDE,GRIP,PUCK,DOCK,BOLTS)
EXPECTED=len(NAMES)
X0=9.50
PITCH=2.42
DRAW=-6.66
MOVED=(SCREW,WHEEL,HEAD,BRIDGE,SLIDE,*JAW,SIDE,GRIP)
INNER=6.57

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
    # Native build stores explicitly positively oriented faces even on
    # separate connected needles and on the thinnest portal and guide parts.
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



def nrm(A):
    a=np.asarray(A,dtype=float);return a/float(np.linalg.norm(a))
def plate(c,n,P,f,g,m,K=10):
    # Explicit centered fan and concentric eased cloth field; no exporter n-gon
    # choices with subdivided textile edges. UVs remain sewn XY projections.
    N=len(P);V=[];F=[]
    for fn in (f,g):
        k=len(V);V.append((0.,0.,fn(0.,0.)))
        for j in range(1,K+1):
            v=j/K
            V.extend((v*x,v*y,fn(v*x,v*y)) for x,y in P)
        for i in range(N):F.append((k,k+1+i,k+1+(i+1)%N))
        for j in range(1,K):
            for i in range(N):
                a=k+1+(j-1)*N+i;b=k+1+(j-1)*N+(i+1)%N
                F.append((a,b,b+N,a+N))
    a=1+(K-1)*N;k=1+K*N
    for i in range(N):
        j=(i+1)%N;F.append((a+i,a+j,a+j+k,a+i+k))
    return mesh(c,n,V,F,m,smooth=True)
def solid_xy(P,f,g):
    n=len(P);x,y=np.mean(P,axis=0)
    V=[(a,b,k(a,b)) for k in (f,g) for a,b in P]+[(x,y,f(x,y)),(x,y,g(x,y))]
    F=[]
    for i in range(n):
        j=(i+1)%n
        F.extend(((2*n,i,j),(2*n+1,i+n,j+n),(i,j,j+n,i+n)))
    return V,F
def bb(c,n,x,y,z,r,m):
    V,F=solid_xy(rounded(*x,*y,r),flat(z[0]),flat(z[1]))
    return mesh(c,n,V,F,m)
def sweep(P,r,N=10,loop=False):
    P=np.asarray(P,dtype=float);K=len(P);V=[];F=[]
    if loop:D=[nrm(b-a) for a,b in zip(np.roll(P,1,axis=0),np.roll(P,-1,axis=0))]
    else:D=[nrm(P[1]-P[0])]+[nrm(b-a) for a,b in zip(P[:-2],P[2:])]+[nrm(P[-1]-P[-2])]
    q=np.array((0.,0.,1.)) if abs(D[0][2])<.85 else np.array((1.,0.,0.))
    for p,d in zip(P,D,strict=True):
        q=nrm(q-np.dot(d,q)*d);w=np.cross(d,q)
        V.extend(tuple(p+r*(q*math.cos(t)+w*math.sin(t))) for t in np.arange(N)*math.tau/N)
    for j in range(K if loop else K-1):
        k=(j+1)%K
        for i in range(N):
            a=(i+1)%N;F.append((j*N+i,j*N+a,k*N+a,k*N+i))
    if not loop:
        for j in (0,K-1):
            a=len(V);V.append(tuple(P[j]))
            F.extend((a,j*N+i,j*N+(i+1)%N) for i in range(N))
    return V,F
def merge(c,n,items,m,smooth=False):
    V=[];F=[]
    for P,Q in items:
        k=len(V);V.extend(P);F.extend(tuple(i+k for i in j) for j in Q)
    return mesh(c,n,V,F,m,smooth=smooth)
def normals(P):
    A=np.asarray(P);b=A[2:]-A[:-2]
    D=np.vstack((A[1]-A[0],b,A[-1]-A[-2]));D/=np.linalg.norm(D,axis=1)[:,None]
    return np.stack((D[:,1],-D[:,0]),axis=-1)

def polytri(P):
    A=np.asarray(P,dtype=float);J=list(range(len(P)));F=[]
    def cs(a,b,c):
        u=A[b]-A[a];v=A[c]-A[a];return float(u[0]*v[1]-u[1]*v[0])
    sg=1. if sum(A[i,0]*A[(i+1)%len(A),1]-A[i,1]*A[(i+1)%len(A),0] for i in J)>0. else -1.
    while len(J)>3:
        for k,b in enumerate(J):
            a=J[k-1];c=J[(k+1)%len(J)]
            if sg*cs(a,b,c)<=1.e-8:continue
            if any(sg*cs(a,b,j)>=-1.e-8 and sg*cs(b,c,j)>=-1.e-8 and sg*cs(c,a,j)>=-1.e-8
                   for j in J if j not in (a,b,c)):continue
            F.append((a,b,c));J.pop(k);break
        else:raise ValueError("cannot physically triangulate concave closure")
    F.append(tuple(J));return F
def prism(c,n,P,lo,hi,m):
    F=polytri(P);N=len(P);V=[(x,y,z) for z in (lo,hi) for x,y in P]
    Q=F+[tuple(i+N for i in q) for q in F]
    Q += [(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)]
    return mesh(c,n,V,Q,m)

def convex_button(c,n,P,B,m):
    W,F=solid_xy(P,flat(B[0]),flat(B[1]));return mesh(c,n,W,F,m)
def bound(P,r):
    P=np.asarray(P,float);A=[]
    for a,b,d in zip(np.roll(P,1,axis=0),P,np.roll(P,-1,axis=0)):
        u=b+r*nrm(a-b);v=b+r*nrm(d-b)
        A.extend(tuple((1.-t)**2*u+2.*(1.-t)*t*b+t*t*v) for t in np.linspace(0.,1.,6))
    return A
def slab(n,P,Y):
    N=len(P);F0=polytri(P)
    V=[(x,y,z) for y in Y for x,z in P]
    F=F0+[tuple(i+N for i in q) for q in F0]
    F += [(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)]
    return V,F
def profile(x,y,R,K=72,isopen=False,span=(0.,math.tau),axis="Z"):
    Q=len(R)
    H=np.linspace(*span,K,endpoint=isopen);V=[];F=[];U=[]
    for z,r in R:
        for a in H:
            rr=r(a) if callable(r) else r
            A=x+rr*math.cos(a);B=y+rr*math.sin(a)
            V.append((A,B,z) if axis=="Z" else (z,A,B))
    for j in range(Q if isopen else Q-1):
        k=(j+1)%Q
        for i in range(K-1 if isopen else K):
            h=(i+1)%K;F.append((j*K+i,j*K+h,k*K+h,k*K+i))
    if isopen:
        P=[(r(H[0]) if callable(r) else r,z) for z,r in R]
        T=polytri(P)
        F.extend(tuple(q*K for q in t) for t in T)
        F.extend(tuple(q*K+K-1 for q in t) for t in T)
    return V,F
def ring(x,y,R,K=72,axis="Z"):
    Q=len(R);V,F=profile(x,y,R,K,axis=axis)
    for i in range(K):F.append(((Q-1)*K+i,(Q-1)*K+(i+1)%K,(i+1)%K,i))
    return V,F
def core(x,y,R,K=72,axis="Z"):
    Q=len(R);V,F=profile(x,y,R,K,axis=axis)
    for j in (0,Q-1):
        a=len(V);z=R[j][0]
        V.append((x,y,z) if axis=="Z" else (z,x,y))
        F.extend((a,j*K+i,j*K+(i+1)%K) for i in range(K))
    return V,F
def hard(c,n,VF,m,smooth=True):
    V,F=VF;return mesh(c,n,V,F,m,smooth=smooth)
def oscill(t):
    q=abs((t+.5)%1.-.5)
    v=max(0.,min(1.,(.427-q)/.227))
    return v*v*(3.-2.*v)
def ridge(z,t):
    return oscill(z/PITCH-t/math.tau)
def radii(z,offset=0.):
    return lambda t:2.631+.928*ridge(z,t)+offset
def small(r,L):
    return lambda a:r*(1.+L*math.cos(9.*a)+.006*math.cos(18.*a))
def toe_jaw(s):
    A=[(2.218,0.),(1.923,.305),(1.631,.605),(1.343,.899),(1.066,1.19),(.77,1.50),
       (.622,1.67),(.632,2.05),(1.55,3.77),(4.1,4.48),(8.24,4.58),(9.89,3.51),(9.98,-3.51),
       (8.24,-4.58),(4.10,-4.48),(1.55,-3.77),(.632,-2.05),(.622,-1.67),(.77,-1.5),
       (1.066,-1.19),(1.343,-.899),(1.631,-.605),(1.923,-.305)]
    return [(X0+s*x,y) for x,y in A]
def holder(c,M):
    a,b,g,d=M
    R=np.asarray(rounded(-38.82,38.82,-23.72,23.72,5.11));P=[]
    for v,w in zip(R,np.roll(R,-1,axis=0)):
        n=max(1,math.ceil(float(np.linalg.norm(w-v))/3.8))
        P.extend(tuple(v+(w-v)*i/n) for i in range(n))
    Q=[(X0+12.74*u,12.74*v) for u,v in (nrm((x-X0,y)) for x,y in P)]
    V=[(x,y,z) for R,z in ((P,2.12),(P,6.33),(Q,6.33),(Q,2.12)) for x,y in R]
    K=len(P);F=[(k*K+i,k*K+(i+1)%K,((k+1)%4)*K+(i+1)%K,((k+1)%4)*K+i)
                for k in range(4) for i in range(K)]
    mesh(c,BASE,V,F,a)
    Feet=[]
    for x in (-28.3,28.3):
        for y in (-15.3,15.3):
            P=rounded(x-7.1,x+7.10,y-4.1,y+4.1,2.29)
            Feet.append(solid_xy(P,flat(0.),flat(2.29)))
    merge(c,FEET,Feet,d)
    A=bound([(-34.8,5.91),(-10.82,5.91),(-11.18,11.38),(-19.0,16.5),
             (-19.0,23.24),(-11.77,27.97),(1.63,29.71),(1.63,36.41),
             (-11.78,37.43),(-18.63,43.86),(-18.63,51.18),(-12.43,56.38),
             (-1.81,57.08),(-1.81,65.93),(-15.84,66.78),(-26.91,63.70),(-33.83,55.91),
             (-35.09,42.51),(-35.12,22.45)],1.50)
    hard(c,FRAME,slab(FRAME,A,(-9.25,9.25)),a)
    I=bound([(-31.7,14.9),(-28.84,21.3),(-27.84,47.6),(-24.71,54.5),
             (-20.91,57.5),(-17.2,58.2),(-19.17,54.5),(-23.43,49.4),
             (-24.97,25.58),(-27.1,20.0)],.90)
    B=[slab(INSET,I,(-9.98,-9.19)),slab(INSET,I,(9.19,9.98))]
    for x,z in ((-28.56,23.),(-24.82,53.77)):
        P=rounded(x-1.27,x+1.27,z-1.27,z+1.27,1.12)
        B.append(slab(INSET,P,(-10.18,-9.20)));B.append(slab(INSET,P,(9.20,10.18)))
    merge(c,INSET,B,g)
    ang=(1.135,math.tau-1.135)
    hard(c,SADDLE,profile(X0,0.,[(55.92,14.36),(56.31,15.18),(62.97,15.18),(63.64,14.32),
             (63.64,8.10),(62.83,7.98),(56.27,7.98),(55.92,8.63)],87,True,ang),g)
    hard(c,LINER,profile(X0,0.,[(56.90,7.93),(57.42,8.18),(62.65,8.18),
             (63.24,7.61),(62.98,6.73),(61.99,INNER),(58.05,INNER),(57.28,6.86)],87,True,ang),d)
    hard(c,NUT,ring(X0,0.,[(28.32,10.38),(28.95,11.25),(34.32,11.25),(35.14,10.53),
             *[(z,radii(z,.237)) for z in np.linspace(35.14,28.32,49)]],96),b)
    R=[];E=[];B=[]
    for y in (-11.4,11.4):
        R.append(core(X0,y,[(31.13,1.74),(31.54,1.94),(51.96,1.94),(52.31,1.73)],56))
        E.append(ring(X0,y,[(30.87,3.53),(31.42,4.0),(34.10,4.0),(34.70,3.53),(34.70,1.85),(30.87,1.85)],56))
        B.append(core(X0,y,[(51.98,1.73),(52.15,2.42),(52.67,2.37),(52.91,1.81)],52))
    for y in (-7.95,7.95):
        B.append(core(-3.27,y,[(63.10,1.92),(64.45,1.92),(64.73,1.60)],48))
    merge(c,GUIDE,R,b,smooth=True);merge(c,EARS,E,g,smooth=True);merge(c,BOLTS,B,b,smooth=True)
    hard(c,DOCK,ring(-23.32,15.68,[(6.36,6.13),(6.62,6.61),(10.82,6.61),(11.23,6.16),
             (11.23,4.95),(6.36,4.95)],64),g)
def assembly(c,M):
    a,b,g,d=M
    Z=[(19.43,2.28),(20.16,2.55)]
    Z += [(z,radii(z)) for z in np.linspace(20.66,40.73,105)]
    Z += [(41.26,2.58),(43.05,2.48),(43.82,2.33),(44.29,1.72)]
    hard(c,SCREW,core(X0,0.,Z,96),b)
    Z=[(8.95,8.85),(9.56,10.21),(10.44,small(11.03,.061)),(17.64,small(11.03,.061)),
       (18.87,10.49),(19.63,8.84)]
    hard(c,WHEEL,core(X0,0.,Z,126),a)
    hard(c,HEAD,core(X0,0.,[(42.18,2.35),(42.69,3.21),(44.24,3.21),(44.54,2.70)],72),b)
    hard(c,BRIDGE,ring(X0,0.,[(42.02,8.95),(42.68,10.12),(44.72,10.12),(45.21,9.51),
                             (45.21,2.73),(44.72,2.73),(44.62,3.48),(42.54,3.48),(42.42,2.72),(42.02,2.72)],80),g)
    R=[]
    for y in (-11.4,11.4):
        R.append(ring(X0,y,[(42.38,3.02),(42.75,3.26),(47.52,3.26),(47.86,2.95),
               (47.86,2.129),(42.38,2.129)],64))
    merge(c,SLIDE,R,g,smooth=True)
    for s,n in zip((-1,1),JAW,strict=True):
        P=toe_jaw(s);V,F=solid_xy(P,flat(44.93),flat(50.98))
        # All jaw perimeter turns are physically milled; the reference ID
        # shape uses a through V grip, not a closed generic pincer face.
        mesh(c,n,V,F,b)
    R=[(17.61,1.631),(20.13,1.631),(20.49,2.24),(24.67,2.24),(25.02,1.91)]
    hard(c,SIDE,core(0.,48.05,R,64,"X"),b)
    R=[(24.54,2.46),(25.17,3.44),(25.73,small(3.75,.076)),(29.37,small(3.75,.076)),
       (30.08,3.37),(30.57,2.45)]
    hard(c,GRIP,core(0.,48.05,R,90,"X"),a)
    # Swappable nonmarring pressure puck parks in a real bore, is not a heel.
    Z=[(6.50,4.17),(6.93,4.68),(10.63,4.68),(11.33,4.11),
       (11.33,4.32),(11.95,5.23),(13.24,5.68),(14.12,5.29),
       (14.12,4.36),(13.28,3.73),(8.08,3.73),(8.08,3.23),(6.50,3.23)]
    hard(c,PUCK,ring(-23.32,15.68,Z,72),d)
def product(c,M):
    holder(c,M);assembly(c,M)

def pbr(N,k):
    rng=np.random.default_rng(428769+61661*k)
    X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(rng,7,N);b=lattice(rng,26,N);c=lattice(rng,109,N);d=lattice(rng,243,N)
    U=X+Y*.0822
    W=np.maximum(0.,np.cos(math.tau*(89.*U+.068*b+.04*c)))**6.
    V=np.maximum(0.,np.cos(math.tau*(97.*Y+.125*b+.027*d)))**8.
    W*=.45+.55*np.cos(math.tau*(48.*Y+.025*a))**2
    V*=.62+.38*np.cos(math.tau*(44.*U+.025*b))**2
    C=((.479,.253,.125),(.272,.267,.241),(.584,.371,.213),(.323,.243,.190))[k]
    if k==0:g=.105*a+.089*b+.042*c+.039*d+.025*W-.024*V;h=.075*W+.057*V+.091*d
    elif k==1:g=.081*a+.052*b+.052*c+.051*d+.023*W-.033*V;h=.051*W+.116*V+.034*d
    elif k==2:g=.075*a+.042*b+.042*c+.027*d+.074*W+.004*V;h=.152*W+.025*V+.040*d
    else:g=.083*a+.036*b+.035*c+.074*d+.038*W;h=.058*W+.193*V+.048*d
    dy,dx=np.gradient(h);L=np.sqrt(1.+(dx*3.7)**2+(dy*3.7)**2)
    rgb=np.asarray(C)[None,None,:]*(.943+g[:,:,None])
    nm=np.stack((.5-1.85*dx/L,.5+1.85*dy/L,.5+.5/L),axis=-1)
    return [np.clip(q,0.,1.).astype(np.float32) for q in (rgb,nm)]
def mapped(out,n,rough,c,k):
    m,b=mat(n,rough,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as p:
        for A,B in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(p)/("H299_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H299 Hazel Pin "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.529
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m


def materials(out):
    A=mapped(out,"H299 matte umber bronze and oiled hazel",.608,(.479,.253,.125),0)
    B=mapped(out,"H299 satin smoked working steel",.443,(.272,.267,.241),1)
    C=mapped(out,"H299 warm lightly aged bronze guides",.538,(.584,.371,.213),2)
    D=mapped(out,"H299 dark pliable nonmarring saddle liner and pads",.836,(.323,.243,.190),3)
    B.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.58
    C.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.40
    return A,B,C,D

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H299 Hazel Pin • original compact heel-tip fixture",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original open C-frame with a lined shoe heel saddle, actual axial lead screw, parallel guide rods and two small V jaws. Qualitative, unloaded alignment geometry only. No shoe repair instructions, performance or universal fit claims. Heel witness and room are photography-only."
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

def pick(ray,n,P,D,L):
    q=ray(n,P,D,L)
    if q is None:raise ValueError("missing physical feature "+str((n,P,D,L)))
    return np.asarray(q,dtype=float)
def within(v,a,b,n):
    if not a<=v<=b:raise ValueError(f"{n}: {v:.6f} outside {a:.6f} to {b:.6f}")
def shaft_rad(ray,n,z,a,r,forward=True,y=0.):
    D=np.array((math.cos(a),math.sin(a),0.))
    O=np.array((X0,y,z))
    return float((pick(ray,n,tuple(O+r*D),tuple(D if forward else -D),17.)-O)@D)
def threadproof(ray,Z):
    G=[]
    for z in Z:
        for t in np.linspace(.17,math.tau+.17,14,endpoint=False):
            A=shaft_rad(ray,SCREW,z,t,5.,False)
            B=shaft_rad(ray,NUT,z,t,0.,True)
            within(B-A,.178,.291,"independent modeled male/female lead clearance")
            G.append(B-A)
    return [round(min(G),5),round(max(G),5)]
def closedproof(W,ray):
    g=threadproof(ray,(29.11,30.64,32.03,33.51,34.50))
    for z in (58.22,59.88,61.51):
        for a in (1.28,1.65,2.17,2.61,3.21,3.82,4.43,5.0):
            R=shaft_rad(ray,LINER,z,a,0.)
            within(R,6.561,6.574,"actual padded tapered heel saddle inner radius")
        if ray(LINER,(X0,0.,z),(1.,0.,0.),20.) is not None:
            raise ValueError("heel cradle cannot be a closed ring or block across entry")
    G=[]
    for z in (46.22,48.57,50.05):
        for y in (-1.21,-.82,-.45,0.,.45,.82,1.21):
            for s,n in zip((-1,1),JAW,strict=True):
                q=pick(ray,n,(X0,y,z),(s,0.,0.),6.)
                c=s*(q[0]-X0)-math.sqrt(1.55**2-y*y)
                within(c,.061,.675,"3.10 mm nominal used-pin V clearance")
                G.append(c)
    for y in (-11.4,11.4):
        for z in (42.76,43.51,44.98,46.86):
            a=shaft_rad(ray,GUIDE,z,.13,3.0,False,y)
            b=shaft_rad(ray,SLIDE,z,.13,0.,True,y)
            within(b-a,.173,.201,"real moving-guide sleeve radial clearance")
    for z in (2.75,4.41,5.96):
        for t in np.linspace(0.,math.tau,8,endpoint=False):
            b=shaft_rad(ray,BASE,z,t,0.)
            within(b,11.98,12.75,"wheel lower base bore exists continuously")
    for x in (-28.3,28.3):
        for y in (-15.3,15.3):
            q=pick(ray,FEET,(x,y,-2.),(0.,0.,1.),5.)
            within(q[2],-.00002,.00002,"standing pad floor")
    q=pick(ray,DOCK,(-23.32,15.68,8.62),(1.,0.,0.),7.)
    p=pick(ray,PUCK,(-17.24,15.68,8.62),(-1.,0.,0.),2.1)
    within(q[0]-p[0],.254,.285,"detachable pressure puck retained in separate dock")
    return {"unloaded_nominal_pin_diameter_mm":3.1,"jaw_radial_clearance_mm":[round(min(G),5),round(max(G),5)],
            "male_female_lead_clearance_mm":g,"radial_guide_probes":8,"open_saddle_probes":24,
            "complete_floor_and_separate_dock":True,"asset_dimensions_mm":list(np.round(np.ptp(np.concatenate(list(W.values())),axis=0),4))}
def drawnproof(ray):
    g=threadproof(ray,(29.12,30.61,32.03,33.47))
    for y in (-11.4,11.4):
        for z in (36.18,37.50,39.06,40.99):
            a=shaft_rad(ray,GUIDE,z,.23,3.0,False,y)
            b=shaft_rad(ray,SLIDE,z,.23,0.,True,y)
            within(b-a,.171,.206,"moving guide maintains a positive coaxial clearance while drawn")
    stem=pick(ray,BRIDGE,(X0+6.61,0.,36.),(0.,0.,-1.),3.)
    base=pick(ray,NUT,(X0+6.61,0.,35.27),(0.,0.,-1.),3.)
    within(stem[2]-base[2],.203,.240,"carriage remains above fixed axial nut after draw")
    for y in (-2.,0.,2.):
        floor=pick(ray,WHEEL,(X0,y,1.15),(0.,0.,1.),4.)
        within(floor[2],2.26,2.32,"actual wheel enters relief instead of intersecting the base")
    return g
def stage_press_check(ray):
    a=pick(ray,PUCK,(X0+4.799,0.,55.),(0.,0.,-1.),5.)
    within(a[2],52.807,52.845,"true upper support rim for the photographed replacement heel tip")
    if ray(PUCK,(X0,0.,55.),(0.,0.,-1.),9.) is not None:
        raise ValueError("pressure puck has a real central open passage")
    for s,n in zip((-1,1),JAW,strict=True):
        a=pick(ray,n,(X0,0.,48.),(s,0.,0.),18.)
        within(s*(a[0]-X0),7.272,7.349,"each jaw clears the separate replacement puck")
def verify(label):
    O={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if set(O)!=set(NAMES) or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in bpy.context.scene.objects):
        raise ValueError("exact tool assembly and interchangeable puck only, no photography")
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
            W[n]=np.array([tuple(float(t)*1000. for t in q.co) for q in b.verts])
            S.append((n,len(b.verts),raw,round(v,15)))
        finally:b.free()
    return {"format":label,"editable_parts":S,"real_heel_tip_fixture_checks":closedproof(W,lambda n,p,d,L:cast(O[n],p,d,L)),"passed":True}

def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H299 Hazel Pin")]
        if len(I)!=8 or any(not q.packed_file for q in I):raise ValueError("eight internally packed PBR images")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=8 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("eight embedded images and actual asset-only meshes")
    print("H299 QA "+json.dumps(R),flush=True)

CAM={
 "hero":((.168,-.223,.184),(.002,-.002,.032),.144,.811),
 "grip":((.136,-.202,.148),(.009,-.003,.054),.158,.846),
 "extract":((.152,-.222,.165),(.012,-.002,.053),.155,.882),
 "press":((.158,-.214,.160),(.011,-.004,.054),.158,.847),
 "saddle":((.099,-.120,.171),(.007,-.001,.061),.076,.762),
 "lead":((.125,-.204,.126),(.020,-.004,.031),.107,.786),
 "lower":((.142,-.186,.082),(.006,-.001,.021),.119,.766),
 "parts":((.188,-.235,.193),(.014,-.003,.061),.216,.792)}
def tr(x,y,z):return Matrix.Translation(Vector((x*.001,y*.001,z*.001)))
def axspin(theta,d):
    return tr(X0,0.,d)@Matrix.Rotation(theta,4,"Z")@tr(-X0,0.,0.)
def pose(sc,v):
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    if v=="extract":
        B=axspin(math.tau*DRAW/PITCH,DRAW)
        for n in MOVED:
            A=B if n in (SCREW,WHEEL) else tr(0.,0.,DRAW)
            O[n].matrix_world=A@O[n].matrix_world
        bpy.context.view_layer.update()
        drawnproof(lambda n,p,d,L:cast(O[n],p,d,L))
    elif v=="press":
        for n,dx in ((JAW[0],-5.08),(JAW[1],5.08),(SIDE,5.08),(GRIP,5.08)):
            O[n].matrix_world=tr(dx,0.,0.)@O[n].matrix_world
        O[PUCK].matrix_world=tr(X0+23.32,-15.68,38.71)@O[PUCK].matrix_world
        bpy.context.view_layer.update()
        stage_press_check(lambda n,p,d,L:cast(O[n],p,d,L))
    elif v=="lead":
        for n in (SCREW,WHEEL,HEAD):O[n].matrix_world=tr(35.,-1.2,0.)@O[n].matrix_world
        for n in (BRIDGE,SLIDE,*JAW,SIDE,GRIP):O[n].hide_render=True
    elif v=="parts":
        for n in (SADDLE,LINER):O[n].matrix_world=tr(30.,0.,24.)@O[n].matrix_world
        for n in (SCREW,WHEEL,HEAD):O[n].matrix_world=tr(47.,0.,0.)@O[n].matrix_world
        for n in (BRIDGE,SLIDE,*JAW,SIDE,GRIP):O[n].matrix_world=tr(21.,-20.,22.)@O[n].matrix_world
        O[PUCK].matrix_world=tr(35.,-39.,0.)@O[PUCK].matrix_world
def heel(c,n,add,m):
    # A generic removable-tipped heel evidence block, not a complete shoe.
    R=((53.78,5.42),(55.21,5.49),(57.41,5.87),(58.74,6.12),(61.84,6.25),
       (65.78,6.29),(69.16,6.42),(73.14,6.81),(77.47,7.34),(82.56,8.08),
       (86.89,9.04),(91.68,10.37),(95.34,12.38),(99.02,15.35),(101.35,16.41),
       (103.83,15.9),(104.50,14.72))
    W=[];F=[];K=96
    for z,r in R:
        w=max(0.,(z-65.)/40.)
        for t in np.arange(K)*math.tau/K:
            x=X0+6.58*w*w+r*(1.+.06*w*math.sin(t))*math.cos(t)
            y=r*(.932- .054*w)*math.sin(t)+.20*w
            W.append((x,y,z+add+.071*w*y))
    for j in range(len(R)-1):
        for i in range(K):
            h=(i+1)%K
            F.append((j*K+i,j*K+h,(j+1)*K+h,(j+1)*K+i))
    for j in (0,len(R)-1):
        a=len(W);z,r=R[j];w=max(0.,(z-65.)/40.)
        W.append((X0+6.58*w*w,.20*w,z+add+.071*w*.20*w))
        F.extend((a,j*K+i,j*K+(i+1)%K) for i in range(K))
    return mesh(c,n,W,F,m,smooth=True)
def photo(c,v):
    f=mat("Photo only quiet walnut bench top",.892,(.146,.109,.078))[0]
    w=mat("Photo only warm dim tool room",.920,(.190,.145,.105))[0]
    bb(c,"Photo only warm low textured bench",(-1235.,1235.),(-1485.,1550.),(-13.,-.084),24.,f)
    bb(c,"Photo only unobtrusive wall",(-1220.,1220.),(413.,436.),(-.23,820.),15.,w)
    if v not in ("grip","extract","press"):return
    a=mat("Photo only unbranded cream grey leather heel witness",.822,(.604,.490,.367))[0]
    b=mat("Photo only bronze unbranded untouched center dowel",.552,(.558,.385,.246))[0]
    d=mat("Photo only warm clay dusty replacement tread",.838,(.321,.180,.112))[0]
    press=v=="press";add=1.86 if press else 0.
    heel(c,"Photo only neutral cutaway shank in its lined saddle",add,a)
    if press:
        Z=[(52.83,4.64),(53.06,4.85),(54.99,4.85),(55.61,4.55)]
        hard(c,"Photo only independent replacement rubber tip",core(X0,0.,Z,72),d)
        Z=[(54.77,1.47),(55.24,1.55),(62.74,1.55),(63.22,1.34)]
        hard(c,"Photo only independent replacement pin",core(X0,0.,Z,62),b)
    else:
        dz=DRAW if v=="extract" else 0.
        Z=[(45.19+dz,1.31),(45.66+dz,1.550),(54.91+dz,1.550),(55.37+dz,1.43)]
        hard(c,"Photo only worn heel representative exposed 3.10 mm dowel",core(X0,0.,Z,72),b)
        Z=[(51.28+dz,4.23),(51.61+dz,4.39),(52.85+dz,4.6),(53.54+dz,4.55)]
        hard(c,"Photo only separate worn 1 mm remaining heel facing",core(X0,0.,Z,72),d)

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
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.15
    sc.world=bpy.data.worlds.new("Photo only warm low outfitting bench ambient")
    sc.world.use_nodes=True;q=sc.world.node_tree.nodes["Background"]
    q.inputs["Color"].default_value=(.531,.508,.457,1.);q.inputs["Strength"].default_value=.347
    for n,P,w,W,H,c,K in (
        ("warm broad window on cast rim and wood",(-.191,-.271,.269),31.75,.190,.244,(1.,.873,.737),(-.004,-.020,.048)),
        ("small dedicated grazing light into clamp and soft saddle",(.169,-.133,.154),9.63,.051,.103,(1.,.938,.823),(.014,0.,.052)),
        ("cool quiet rim shapes the steel screw and two rails",(.055,.213,.204),22.60,.180,.176,(.844,.907,1.),(.014,.004,.048)),
        ("restrained opposite fill",(-.182,.042,.117),3.22,.115,.140,(.946,.913,.808),(-.008,.004,.033))):
        bpy.ops.object.light_add(type="AREA",location=P);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=W;o.data.size_y=H;o.data.color=c;aim(o,K)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
