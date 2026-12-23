"""H300 · Alder Relay. Original rotary round-hole belt pliers.

Six independently hollow fixed-scale steel die tubes in a physically indexed
rotor, distinct handle pivot, gripped steel shanks, live spring and solid
copper anvil. All measurements are unloaded simulation witnesses rather than
cutting or strength claims. Leather strip and press swatches are photo props.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png
from h002_boot_jack import blank,flat,rounded

ID="H300"
REFS=("https://www.knipex.com/products/special-pliers/revolving-punch-pliers/revolving-punch-pliers/9070220",
      "https://tandyleather.com/products/deluxe-rotary-leather-punch",
      "https://www.prym.com/en/punch-pliers-13909050")
VIEWS=("hero","open","index","belt","dies","hinge","stow","underside")
FIX="01 Lower forged anvil arm and hole"
UP="02 Upper forged selector arm and hole"
GUARD=("03 Warm lower olive molded open grip","04 Warm upper olive molded open grip")
PIV="05 Through main shoulder axle and peened heads"
SPR="06 True three-turn opening spring with legs"
CHEEK="07 U-shaped open-sided selector fork and bracket"
RX="08 Selector shaft and exposed amber cap"
HUB="09 Rotary hub with six positive detent valleys"
WEB="10 Six paired structural open-mouth web links"
SOCK="11 Six open-base tool seats"
DIA=(3.5,4.,5.,2.,2.5,3.)
DIES=tuple(f"{12+i:02d} Reversible hollow steel tube {d:.1f} mm" for i,d in enumerate(DIA))
TICK="18 Six raised nonnumeric position dot groups"
SNAP="19 Stationary spring pawl and rounded indexing tip"
BACKING="20 Lower solid anvil mounting bush"
COPPER="21 Cuprous anvil with solid receiving face"
CATCH="22 Compact recessed storage latch"
ANCH="23 Lower storage latch pivot mount"
UPKEEP="24 Underside storage catch striker"
NAMES=(FIX,UP,*GUARD,PIV,SPR,CHEEK,RX,HUB,WEB,SOCK,*DIES,TICK,SNAP,BACKING,COPPER,CATCH,ANCH,UPKEEP)
EXPECTED=len(NAMES)
PX=-20.
WX=-60.
WY=18.60
ZZ=10.55
CAP=25.75
ANV=25.96
ANG0=-math.pi/2.
DET=ANG0+math.pi/6.
ROT=(HUB,WEB,SOCK,*DIES,TICK)
LIFT=(UP,GUARD[1],CHEEK,RX,*ROT,SNAP,UPKEEP)
THETA=math.radians(-14.)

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

def ee(z):
    z=max(0.,min(1.,float(z)));return z*z*(3.-2.*z)
def limb_y(j,t):
    return (0.158*t-4.05*ee((-t-17.)/30.)) if j==0 else (-.184*t+6.46*ee((-t-15.)/34.))
def plan(j):
    X=(-48.,-47.,-44.,-39.,-30.,-19.,-10.,-4.,0.,4.,13.,29.,52.,83.,108.,133.,153.,163.,166.)
    B=(.88,3.56,6.15,7.05,6.25,5.75,5.74,7.0,7.46,7.15,6.62,6.38,6.07,5.89,6.1,6.55,6.75,5.1,.95)
    return [(PX+t,limb_y(j,t)+b) for t,b in zip(X,B,strict=True)]+[
            (PX+t,limb_y(j,t)-b) for t,b in zip(X[::-1],B[::-1],strict=True)]
def orient2(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
def bore_plan(P,C,z0,z1,r):
    # Angular ray fan intersects the real irregular forged outline and the
    # round central bearing separately; no solid plate under the pivot.
    A=np.asarray(P)-C;B=np.roll(A,-1,axis=0)-A
    T=np.arange(720)*math.tau/720;D=np.column_stack((np.cos(T),np.sin(T)))
    S=[]
    for d in D:
        w=orient2(d,B);k=np.abs(w)>1.e-10
        R=orient2(A[k],B[k])/w[k];Q=orient2(A[k],d)/w[k]
        rr=R[(R>0.)&(Q>=-1.e-8)&(Q<=1.+1.e-8)]
        if not len(rr):raise ValueError("bearing has no bounded metal")
        S.append(float(np.min(rr)))
    points=D*np.asarray(S)[:,None]
    V=[];F=[];N=len(T)
    for p,z in ((points,z0),(points,z1),(D*r,z1),(D*r,z0)):
        V.extend((x+C[0],y+C[1],z) for x,y in p)
    for k in range(4):
        for i in range(N):
            a=(i+1)%N;b=(k+1)%4
            F.append((k*N+i,k*N+a,b*N+a,b*N+i))
    return V,F
def handles(c,j,m):
    part=j
    Y=np.linspace(53.8,164.2,89);N=60;K=len(Y);V=[];F=[]
    Q=np.arange(N)*math.tau/N
    z0=7.05 if j==0 else 14.60
    for inner in (False,True):
        for t in Y:
            y=limb_y(j,t);gain=max(0.,math.sin(math.pi*(t-Y[0])/(Y[-1]-Y[0])))**.6
            w=(6.72+.55*gain) if inner else (7.89+2.20*gain)
            hz=(2.17+.28*gain) if inner else (3.73+1.11*gain)
            for j1,a in enumerate(Q):
                q=1. if inner else 1.+.018*math.sin(t*math.pi*.48)**2*math.sin(a*2.)**2
                V.append((PX+t,y+w*math.cos(a)*q,z0+hz*math.sin(a)*q))
    H=K*N
    for do in (0,H):
        for j in range(K-1):
            for k in range(N):
                i=(k+1)%N;a=do+j*N+k;b=do+j*N+i
                F.append((a,b,b+N,a+N))
    for j in (0,K-1):
        for k in range(N):
            a=j*N+k;b=j*N+(k+1)%N;F.append((a,b,b+H,a+H))
    return mesh(c,GUARD[part],V,F,m,smooth=True)
def hard(c,n,T,m,smooth=True):
    V,F=T;return mesh(c,n,V,F,m,smooth=smooth)
def loc(t,d,q=0.,at=None):
    x,y,z=(WX,WY,ZZ) if at is None else at
    u,v=math.cos(t),math.sin(t)
    return (x+u*d-v*q,y+v*d+u*q,z)
def dform(t,R,N=72,solid=False,at=None):
    V=[];F=[];K=len(R)
    for d,r in R:
        x,y,z=loc(t,d,0.,at)
        for a in np.arange(N)*math.tau/N:
            V.append((x-r*math.cos(a)*math.sin(t),y+r*math.cos(a)*math.cos(t),z+r*math.sin(a)))
    for j in range(K-1 if solid else K):
        k=(j+1)%K
        for i in range(N):
            b=(i+1)%N
            F.append((j*N+i,j*N+b,k*N+b,k*N+i))
    if solid:
        for j in (0,K-1):
            a=len(V);V.append(loc(t,R[j][0],0.,at))
            F.extend((a,j*N+i,j*N+(i+1)%N) for i in range(N))
    return V,F
def radial_plate(t,D,Q,Z,r=.36):
    P=[loc(t,d,q)[:2] for d,q in rounded(*D,*Q,r)]
    return solid_xy(P,flat(Z[0]),flat(Z[1]))
def arm(c,M):
    a,b,e,d=M
    for j,n in enumerate((FIX,UP)):
        z0=(5.08,12.60)[j];z1=(9.12,16.65)[j]
        hard(c,n,bore_plan(plan(j),(PX,0.),z0,z1,3.135),b,False)
        handles(c,j,a)
    hard(c,PIV,core(PX,0.,[(3.71,3.67),(4.15,4.54),(5.03,4.54),(5.14,3.0),
                           (16.57,3.0),(16.68,4.52),(17.55,4.52),(18.18,3.81)],96),d)
    Q=rounded(-67.18,-49.5,11.91,25.23,3.32)
    B=[bore_plan(Q,(WX,WY),4.11,5.24,2.94),bore_plan(Q,(WX,WY),15.49,16.96,2.94)]
    Q=rounded(-50.62,-42.89,15.10,22.10,2.)
    B.append(solid_xy(Q,flat(4.84),flat(16.29)))
    merge(c,CHEEK,B,b)
    hard(c,RX,core(WX,WY,[(2.91,2.92),(3.43,3.68),(4.14,3.68),(4.33,2.842),
              (16.76,2.842),(16.94,3.88),(18.03,3.88),(18.37,3.09)],88),d)
    T=ANG0
    hard(c,BACKING,dform(T,[(27.84,5.46),(28.24,6.24),(31.97,6.34),(32.48,5.66)],88,True),b)
    hard(c,COPPER,dform(T,[(ANV,4.28),(ANV+.23,4.66),(28.21,4.66),(28.66,4.08)],104,True),d)
    P=rounded(17.9,33.68,1.96,7.72,2.18)
    Q=rounded(18.15,23.86,5.71,11.07,2.47)
    merge(c,ANCH,[solid_xy(P,flat(9.02),flat(10.35)),solid_xy(Q,flat(8.62),flat(11.19))],d)
    P=bound([(21.33,4.63),(21.13,-6.31),(22.57,-8.72),(24.92,-10.20),(28.52,-10.19),
             (30.15,-9.04),(30.15,-7.85),(28.52,-7.85),(28.20,-8.83),(25.29,-8.83),
             (24.98,-7.75),(24.98,-6.33),(26.32,-5.70),(30.13,-5.69),(30.23,-4.61),
             (24.87,-4.20),(24.96,2.92),(28.12,4.30),(26.64,5.73),(22.75,5.86)],.36)
    prism(c,CATCH,P,10.13,11.28,d)
    hard(c,UPKEEP,core(26.5,-7.15,[(10.15,.93),(10.34,1.16),(12.75,1.16),(13.11,.95)],64),b)
def notch(t):
    return 9.13+.463*(1.-math.cos(6.*(t-DET)))/2.
def turntable(c,M):
    a,b,e,d=M
    hard(c,HUB,ring(WX,WY,[(4.91,8.74),(5.22,notch),(14.19,notch),(14.62,8.84),
                          (14.62,2.995),(4.91,2.995)],144),b)
    B=[];D=[];U=[]
    for i,n in enumerate(DIES):
        t=ANG0+i*math.tau/6;R=DIA[i]/2.
        tube=((10.91,3.12),(11.14,3.39),(11.25,3.442),(11.61,3.442),(11.78,3.34),
              (14.24,3.34),(14.36,3.442),(14.68,3.442),(14.91,3.29),(15.42,3.05),
              (22.94,R+.79),(25.53,R+.63),(CAP,R+.22),
              (CAP,R),(25.38,R),(10.91,R+.01))
        hard(c,n,dform(t,tube,96),e)
        U.append(dform(t,((10.06,3.77),(10.38,4.02),(14.22,4.02),(14.58,3.69),
                          (14.58,3.47),(10.06,3.47)),76))
        for k in (-1.,1.):
            B.append(radial_plate(t,(7.85,12.27),tuple(sorted((k*2.99,k*3.76))),(7.27,12.95),.27))
        for j in range(i+1):
            D.append(radial_plate(t,(7.41,8.31),(-.36+.75*(j-i*.5),.36+.75*(j-i*.5)),
                                  (14.23,14.77),.28))
    merge(c,WEB,B,b);merge(c,SOCK,U,d,smooth=True);merge(c,TICK,D,d)
    W=[]
    # Probe approaches the indexed outer wall from a position between adjacent
    # cartridges, above their actual outer diameters. Separate leaf and tip.
    W.append(radial_plate(DET,(9.19,16.26),(-.68,.68),(14.02,14.75),.27))
    V,P=dform(DET,[(9.18,.32),(9.39,.64),(10.41,.63),(10.68,.32)],56,True,
              at=(WX,WY,13.52))
    W.append((V,P));merge(c,SNAP,W,d,smooth=True)
def spring(c,m,t=0.,n=SPR):
    W=[];t0=-1.2;Q=5.488
    for i in range(171):
        w=i/170;t1=t0+w*(math.tau*3.12+t)
        W.append((PX+Q*math.cos(t1),Q*math.sin(t1),9.57+2.61*w))
    z=W[0][2];a,b=W[0][:2]
    P=[(4.47,7.58,8.99),(-2.08,7.21,9.42),(a+.88,b-.33,z-.01)]
    x,y,z=W[-1]
    theta=t;u=math.cos(theta);v=math.sin(theta)
    P2=[(x+.6,y+.27,z+.02),(PX+18.1*u+4.82*v,18.1*v-4.82*u,12.34),
        (PX+32.04*u+5.91*v,32.04*v-5.91*u,12.76)]
    V,F=sweep(P+W+P2,.391,16)
    mesh(c,n,V,F,m,smooth=True)
def product(c,M):
    arm(c,M);turntable(c,M);spring(c,M[2])

def pbr(N,k):
    rng=np.random.default_rng(428769+61661*k)
    X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(rng,7,N);b=lattice(rng,26,N);c=lattice(rng,109,N);d=lattice(rng,243,N)
    U=X+Y*.0822
    W=np.maximum(0.,np.cos(math.tau*(89.*U+.068*b+.04*c)))**6.
    V=np.maximum(0.,np.cos(math.tau*(97.*Y+.125*b+.027*d)))**8.
    W*=.45+.55*np.cos(math.tau*(48.*Y+.025*a))**2
    V*=.62+.38*np.cos(math.tau*(44.*U+.025*b))**2
    C=((.328,.373,.232),(.286,.261,.245),(.399,.393,.357),(.690,.391,.191))[k]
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
            f=Path(p)/("H300_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H300 Alder Relay "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.529
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m


def materials(out):
    A=mapped(out,"H300 warm moss olive soft overmold",.731,(.328,.373,.232),0)
    B=mapped(out,"H300 charcoal satin forged arm",.511,(.286,.261,.245),1)
    C=mapped(out,"H300 honed gently tinted tool steel",.421,(.399,.393,.357),2)
    D=mapped(out,"H300 warm solid copper anvil and fittings",.55,(.690,.391,.191),3)
    B.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.58
    C.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.68
    D.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.49
    return A,B,C,D

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H300 Alder Relay • original leather belt rotary punch",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original six-position rotary leather belt punch, independently bored removable metal dies, opening spring, fixed replaceable soft copper anvil and forged arms with actual pivots. Unloaded geometry only; no durability, cutting or load claims. Photo-only leather sample excluded."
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

def value(ray,n,P,D,L):
    a=ray(n,tuple(P),tuple(D),L)
    if a is None:raise ValueError("missing working surface "+str((n,P,D,L)))
    return np.asarray(a,dtype=float)
def must(v,a,b,n):
    if not a<=v<=b:raise ValueError(f"{n}: {v:.6f} expected {a:.6f}–{b:.6f}")
def framevec(t):
    return np.array((math.cos(t),math.sin(t),0.)),np.array((-math.sin(t),math.cos(t),0.)),np.array((0.,0.,1.))
def axial(ray,n,R,t,seat=False):
    X=np.asarray((WX,WY,ZZ));A,B,C=framevec(t)
    if seat:
        E=X+14.25*A
        v=value(ray,SOCK,E,B,7.)
        # The six metal seats have real through bores around removable tubes.
        must(float((v-E)@B),3.459,3.48,"real cartridge sleeve passage")
        for h0 in (11.40,14.46):
            K=X+h0*A
            u=value(ray,SOCK,K,B,7.)
            w=value(ray,n,K+4.02*B,-B,7.)
            must(float((u-w)@B),.023,.034,"separate true fitted radial die lands")
    out=[]
    for phi in np.linspace(.04,math.tau+.04,9,endpoint=False):
        D=B*math.cos(phi)+C*math.sin(phi)
        E=X+23.92*A
        h=value(ray,n,E,D,4.)
        out.append(float((h-E)@D))
        u=value(ray,n,X+28.6*A+(R+.112)*D,-A,6.)
        must(float((u-X)@A),CAP-.014,CAP+.014,"real coaxial leading punch land")
        p=X+28.6*A+(R-.054)*D
        if ray(n,tuple(p),tuple(-A),19.35) is not None:raise ValueError("barrel lacks an actual continuous hole")
    return out
def closeproof(W,ray):
    results=[]
    for i,(n,d) in enumerate(zip(DIES,DIA,strict=True)):
        G=axial(ray,n,d/2.,ANG0+i*math.tau/6,True)
        for o in G:must(o,d/2.-.0057,d/2.+.0020,"actual measured circular punch bore radius")
        results.append([d,round(2.*min(G),4),round(2.*max(G),4)])
    for n,z in ((FIX,6.26),(UP,14.43)):
        for phi in np.linspace(.10,math.tau+.10,8,endpoint=False):
            A,_,_=framevec(phi);P=np.array((PX,0.,z));d=value(ray,n,P,A,8.)
            b=value(ray,PIV,P+4.2*A,-A,4.5)
            must(float((d-b)@A),.109,.155,"separate arm hole and real through shoulder pin")
    X=np.array((WX,WY,ZZ));A,B,C=framevec(ANG0)
    for d in np.linspace(-3.9,3.9,9):
        q=value(ray,COPPER,X+24.55*A+d*C,A,7.)
        must(float((q-X)@A),ANV-.005,ANV+.006,"solid replaceable anvil plane")
    F,_,_=framevec(DET);P=X+np.array((0.,0.,2.97))
    q=value(ray,HUB,P+7.6*F,F,8.)
    u=value(ray,SNAP,P+7.6*F,F,9.)
    must(float((u-q)@F),.043,.067,"index nose rests in a physical valley")
    F,_,_=framevec(DET+math.pi/6.)
    N=value(ray,HUB,P+7.6*F,F,8.)
    must(float(np.linalg.norm(N[:2]-X[:2]))-float(np.linalg.norm(q[:2]-X[:2])),.449,.469,
         "real six-lobed spring-index rotor depth")
    p=np.array((26.5,-7.15,10.72))
    q=value(ray,UPKEEP,p,(0.,-1.,0.),4.)
    u=value(ray,CATCH,p,(0.,-1.,0.),5.0)
    must(q[1]-u[1],.501,.532,"parked latch physically captures the actual striker")
    if ray(CATCH,tuple(p),(1.,0.,0.),8.) is not None:raise ValueError("storage horn needs a real side release")
    return {"six_nominal_and_measured_diameter_mm":results,"actually_through_ray_count":54,
            "replaceable_centered_solid_anvil_gap_mm":ANV-CAP,"pivot_hole_probes":16,
            "rotor_and_body_both_have_separate_axes":True,"dimensions_mm":list(np.round(np.ptp(np.concatenate(list(W.values())),axis=0),4))}
def indexing(j,ray):
    # Rotor only may rotate; wheel, hub, sleeves and six tubes remain on
    # their own physical shaft and all replaceable mouths stay coaxial.
    R=DIA[j]/2.;N=DIES[j]
    a=axial(ray,N,R,ANG0)
    for x in a:must(x,R-.006,R+.0022,"selected bore returns to real datum")
    X=np.array((WX,WY,ZZ));D,_,_=framevec(DET);P=X+np.array((0.,0.,2.97))
    a=value(ray,HUB,P+7.6*D,D,8.);b=value(ray,SNAP,P+7.6*D,D,9.5)
    must(float((b-a)@D),.043,.067,"coherent groove alignment all indexed positions")
def moving(t,j,ray):
    s,c=math.sin(t),math.cos(t);A,B,C=framevec(ANG0+t)
    x=WX-PX
    O=np.array((PX+c*x-s*WY,s*x+c*WY,ZZ))
    n=DIES[j];R=DIA[j]*.5
    a=value(ray,n,O+29.4*A+(R+.115)*C,-A,6.)
    must(float((a-O)@A),CAP-.013,CAP+.013,"installed rotating die even on open jaw")
    p=value(ray,COPPER,(a[0]-.03,-4.98,ZZ),(0.,-1.,0.),8.)
    gap=a[1]-p[1]
    if t==THETA:must(gap,9.78,10.39,"physically released belt aperture")
    else:must(gap,2.97,3.11,"unloaded leather placement pose")
def verify(label):
    O={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if set(O)!=set(NAMES) or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in bpy.context.scene.objects):
        raise ValueError("exact autonomous tool assembly only, no strap or photo spring")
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
    return {"format":label,"parts":S,"rotary_belt_hole_tool":closeproof(W,lambda n,p,d,L:cast(O[n],p,d,L)),"passed":True}

def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H300 Alder Relay")]
        if len(I)!=8 or any(not q.packed_file for q in I):raise ValueError("eight internally packed PBR images")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=8 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("eight embedded images and actual asset-only meshes")
    print("H300 QA "+json.dumps(R),flush=True)

CAM={
 "hero":((.226,-.305,.279),(.019,-.010,.006),.283,.744),
 "open":((-.113,-.298,.244),(-.024,-.001,.011),.218,.754),
 "index":((-.101,-.180,.161),(-.056,.003,.012),.111,.791),
 "belt":((-.180,-.246,.186),(-.073,-.004,.011),.167,.812),
 "dies":((-.175,-.078,.152),(-.058,.015,.011),.107,.805),
 "hinge":((.026,-.167,.155),(-.014,-.004,.009),.097,.730),
 "stow":((.149,-.306,.253),(.031,-.008,.010),.275,.768),
 "underside":((-.127,-.239,.230),(.035,.009,.012),.268,.727)}
def tr(x,y,z):return Matrix.Translation(Vector((x*.001,y*.001,z*.001)))
def around(x,y,a):
    return tr(x,y,0.)@Matrix.Rotation(a,4,"Z")@tr(-x,-y,0.)
def pose(sc,v):
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    ray=lambda n,p,d,L:cast(O[n],p,d,L)
    j=2 if v=="index" else 0
    if j:
        C=around(WX,WY,-j*math.tau/6.)
        for n in ROT:O[n].matrix_world=C@O[n].matrix_world
    bpy.context.view_layer.update()
    if v in ("index","belt"):indexing(j,ray)
    t=THETA if v in ("hero","open","index","hinge") else math.radians(-4.) if v=="belt" else 0.
    if t:
        C=around(PX,0.,t)
        for n in LIFT:O[n].matrix_world=C@O[n].matrix_world
        O[CATCH].matrix_world=around(23.9,4.48,math.radians(73.))@O[CATCH].matrix_world
        sc1=collection("Photo only repositioned spring without disengaging the arms",sc.collection)
        O[SPR].hide_render=True
        spring(sc1,O[SPR].data.materials[0],t,"Photo only same torsion spring in open geometric pose")
        bpy.context.view_layer.update();moving(t,j,ray)
    R=Matrix.Rotation(math.pi if v=="underside" else 0.,4,"X")
    z=1000.*min((R@o.matrix_world@p.co).z for o in sc.objects if o.type=="MESH" and not o.hide_render for p in o.data.vertices)
    A=tr(0.,0.,max(-z,2.17) if v=="belt" else -z)@R
    for o in sc.objects:
        if o.type=="MESH" and not o.hide_render:o.matrix_world=A@o.matrix_world
    return A
def belt_geom():
    # Four genuine round through holes in one continuous, stitched photo-only
    # piece of firm saddle leather. Internal tile borders share exact vertices.
    Xs=(-111.7,-94.56,-77.31,-60.401)
    XR=(-124.56,-103.13,-85.935,-68.855,-35.67);ZB=-2.10;ZT0=23.20
    N=24;M0=4*N;V=[];F=[];Index={}
    def at(x,y,z):
        key=tuple(round(float(q),8) for q in (x,y,z))
        if key not in Index:Index[key]=len(V);V.append(key)
        return Index[key]
    for j,x0 in enumerate(Xs):
        a,b=XR[j:j+2];h=ZZ
        E=[(a+(b-a)*k/N,ZB) for k in range(N)]+[(b,ZB+(ZT0-ZB)*k/N) for k in range(N)]+[
           (b+(a-b)*k/N,ZT0) for k in range(N)]+[(a,ZT0-(ZT0-ZB)*k/N) for k in range(N)]
        I=[(x0+1.75*u,h+1.75*v) for u,v in (nrm((x-x0,z-h)) for x,z in E)]
        L=len(E);P={}
        for i,y in enumerate((-7.320,-4.552)):
            for j0,Q in enumerate((E,I)):
                P[(i,j0)]=[at(x,y,z) for x,z in Q]
        for k in range(L):
            l=(k+1)%L
            for i in (0,1):F.append((P[(i,0)][k],P[(i,0)][l],P[(i,1)][l],P[(i,1)][k]))
            F.append((P[(0,1)][k],P[(0,1)][l],P[(1,1)][l],P[(1,1)][k]))
            w=k//N
            if w in (0,2) or w==1 and j==3 or w==3 and j==0:
                F.append((P[(0,0)][k],P[(0,0)][l],P[(1,0)][l],P[(1,0)][k]))
    return V,F
def photo(c,v,A):
    f=mat("Photo only quiet warm charcoal cork bench",.918,(.150,.107,.074))[0]
    w=mat("Photo only unassuming tobacco wall",.932,(.205,.158,.110))[0]
    bb(c,"Photo only low burnished oak work surface",(-1690.,1690.),(-1840.,1840.),(-23.,-.093),26.,f)
    bb(c,"Photo only distant neutral wall",(-1660.,1660.),(400.,432.),(-.29,1200.),17.,w)
    if v!="belt":return
    a=mat("Photo only correct dark warm saddle leather",.829,(.376,.220,.126))[0]
    b=mat("Photo only subtle warm linen stitch",.865,(.536,.373,.223))[0]
    V,F=belt_geom();O=mesh(c,"Photo only one real four-hole unbranded belt cross section",V,F,a)
    O.matrix_world=A@O.matrix_world
    U=[]
    for x in np.linspace(-123.15,-37.45,32):
        for z in (-.79,21.82):
            S=[(x+j,-7.34-.12*(1.-j*j),z) for j in (-.87,-.29,.29,.87)]
            U.append(sweep(S,.13,10))
    O=merge(c,"Photo only saddle edge stitch accents",U,b,smooth=True)
    O.matrix_world=A@O.matrix_world

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;A=pose(sc,a.view);bpy.context.view_layer.update()
    photo(collection("Photo only • warm leather craft surface and comparison swatch",sc.collection),a.view,A)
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
        ("warm broad window picks up the olive handle",(-.307,-.332,.414),58.6,.261,.358,(1.,.888,.752),(.006,-.015,.012)),
        ("small secondary key for six truly open die tubes",(-.136,-.183,.158),12.45,.098,.136,(1.,.945,.839),(-.058,.007,.012)),
        ("soft cool rim across the copper anvil",(.227,.341,.327),41.34,.308,.256,(.833,.905,1.),(.023,.009,.016)),
        ("restrained side fill",(.260,-.059,.183),9.34,.240,.212,(.958,.926,.824),(.017,-.018,.014))):
        bpy.ops.object.light_add(type="AREA",location=P);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=W;o.data.size_y=H;o.data.color=c;aim(o,K)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
