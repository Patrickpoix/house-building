"""H296 · Mesa Link, a removable short add-a-bag luggage coupler.

A padded detachable upper luggage-handle capture and separately gated,
deep lower J pocket join through real captive transverse strap bars. A
compact closed web loop bridges two different bags, never wraps one case.
Original digital structure; unloaded fit, not safety, strength or use advice.
Photo-only handles, rolled case and personal bag are never exported.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png
from h002_boot_jack import blank,flat,rounded

ID="H296"
REFS=("https://aviation.travelpro.com/products/flightcrew%E2%84%A2-collection-j-hook-attachment",
      "https://briggs-riley.co.uk/products/smartlink-hook",
      "https://www.tumi.com/p/alpha-add-a-bag-strap-0050DH/",
      "https://www.travelonbags.com/shop/travel-accessories/luggage-straps-pullers/bag-bungee-/12181-500.html")
VIEWS=("hero","linked","release","upper","saddle","weave","hinges","side")
RING=("01 Upper wide padded handle clamp body","02 Lower deep personal bag J cradle")
SOFT=("03 Upper continuous protected handle face","04 Lower separate deep buckled saddle pad")
GATE=("05 Independently opening upper brass side gate","06 Independently opening lower spring latch")
BOSS=("07 Upper captive pivot mounting cheeks","08 Lower captive pivot mounting cheeks")
PIN=("09 Upper real through hinge pin","10 Lower real through hinge pin")
LIP=("11 Upper rounded gate receiver","12 Lower rounded gate receiver")
SPR=("13 Real upper miniature torsion spring","14 Real lower miniature torsion spring")
LINK="15 Two forged load-path bridges"
EYE="16 Four open transverse textile bar eyes"
BAR=("17 Upper real textile return bar","18 Lower real textile return bar")
WEB="19 Continuous captive dual-bag woven return"
BELLY="20 Slim smoky central web keeper"
STITCH="21 Saddled high contrast physical bar tacks"
RIVET="22 Four flush attachment cap screws"
NAMES=(*RING,*SOFT,*GATE,*BOSS,*PIN,*LIP,*SPR,LINK,EYE,*BAR,WEB,BELLY,STITCH,RIVET)
EXPECTED=len(NAMES)
CY=(65.,-48.15)
ANGLES=(1.00,.95)
RET=(45.7,-26.62)
WEBZ=9.50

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

def pad_r(j,t):
    a,b,e=((13.20,10.08,3.64),(15.72,16.48,2.35))[j]
    r=(abs(math.cos(t)/a)**e+abs(math.sin(t)/b)**e)**(-1./e)
    return r if j==0 else r+.79*max(0.,-math.sin(t))**2
def offset(j,d):
    return lambda t:pad_r(j,t)+d
def hard(c,n,VF,m):
    V,F=VF;return mesh(c,n,V,F,m,smooth=True)
def pivot(j):
    return ((9.61,11.47)[j],CY[j]+(13.31,16.59)[j])
def gateplate(c,n,j,M):
    x,y=pivot(j);H=(26.47,32.16)[j]
    Q=[(-1.64,-3.12),(2.75,-2.66),(6.23,-6.18),(7.21,-.48*H),
       (6.73,-.72*H),(3.98,-.89*H),(.09,-.983*H),(-2.18,-.948*H),
       (-1.05,-.849*H),(2.11,-.779*H),(3.43,-.575*H),(3.16,-.465*H),
       (2.54,-.303*H),(-.81,-.195*H)]
    P=[(x+a,y+b) for a,b in bound(Q,.51)]
    # Same object, two closed manufactured volumes: the pivot collar is a
    # genuinely open eye and the backed lever does not mask its bore.
    W0,F0=ring(x,y,[(13.55,3.39),(13.76,3.72),(17.43,3.72),(17.66,3.45),
                        (17.66,1.842),(13.55,1.842)],72)
    T=polytri(P);K=len(P);V=[(x,y,z) for z in (13.55,17.66) for x,y in P]
    F=T+[tuple(i+K for i in f) for f in T]+[(i,(i+1)%K,(i+1)%K+K,i+K) for i in range(K)]
    merge(c,n,[(W0,F0),(V,F)],M,smooth=True)
def latches(c,M):
    a,b,d,g=M
    for j in (0,1):
        y=CY[j]
        H=ANGLES[j];z0=5.19 if j==0 else 5.63
        R=[(z0,offset(j,5.43)),(z0+.52,offset(j,6.15)),(11.69,offset(j,6.15)),
           (12.64,offset(j,5.36)),(12.64,offset(j,1.52)),(12.21,offset(j,1.16)),
           (z0+.41,offset(j,1.16)),(z0,offset(j,1.57))]
        hard(c,RING[j],profile(0.,y,R,103,True,(H,math.tau-H)),b)
        R=[(6.10,offset(j,1.38)),(6.47,offset(j,1.67)),(11.31,offset(j,1.67)),
           (11.76,offset(j,1.12)),(11.67,offset(j,.24)),(11.22,offset(j,0.)),
           (6.58,offset(j,0.)),(6.17,offset(j,.27))]
        hard(c,SOFT[j],profile(0.,y,R,107,True,(H+.034,math.tau-H-.034)),g)
        x,p=pivot(j)
        B=[ring(x,p,[(12.05,3.16),(12.21,4.16),(13.22,4.16),(13.37,3.63),(13.37,1.845),(12.05,1.845)],72),
           ring(x,p,[(19.16,3.71),(19.31,4.12),(20.40,4.12),(20.54,3.54),(20.54,1.845),(19.16,1.845)],72)]
        P=rounded(x-6.01,x-3.12,p-1.22,p+3.09,1.23)
        B.append(solid_xy(P,flat(11.45),flat(20.31)))
        merge(c,BOSS[j],B,b)
        P=[(11.68,1.06),(12.14,1.717),(20.47,1.717),(20.62,2.51),(21.03,2.51),(21.23,2.03)]
        hard(c,PIN[j],core(x,p,P,70),d)
        gateplate(c,GATE[j],j,d if j==0 else g)
        q=p-(26.47,32.16)[j];P=rounded(x-3.38,x+2.92,q-2.26,q+.72,1.0)
        V=[solid_xy(P,flat(11.51),flat(13.29)),solid_xy(P,flat(17.83),flat(18.51))]
        P=rounded(x-4.26,x-2.52,q-2.31,q+.98,.63)
        V.append(solid_xy(P,flat(12.63),flat(18.19)))
        merge(c,LIP[j],V,b)
        W=[]
        for a0 in range(85):
            a1=a0/84.;t=1.13+a1*1.42*math.tau
            W.append((x+2.16*math.cos(t),p+2.16*math.sin(t),17.92+a1*1.01))
        W=[(x-3.7,p+2.49,17.88),(x-.08,p+3.19,17.92)]+W+[(x-2.31,p-2.78,18.94),(x-3.85,p-3.90,18.90)]
        V,F=sweep(W,.174,12)
        mesh(c,SPR[j],V,F,b,smooth=True)
def straps(c,M):
    a,b,d,g=M
    W=[];E=[];F=[]
    for j,y in enumerate(RET):
        for k in (-1,1):
            P=[(k*x,y+j0*(1 if j==0 else -1)) for x,j0 in bound([(10.93,-1.08),
                     (16.06,-1.82),(16.92,1.91),(14.28,5.08),(10.98,7.62),(10.38,5.41)],.69)]
            ff=polytri(P);N=len(P);vv=[(x,y,z) for z in (5.91,12.46) for x,y in P]
            uf=ff+[tuple(p+N for p in f) for f in ff]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)]
            W.append((vv,uf))
            P=[(k*t,r) for t,r in [(10.96,4.05),(11.32,4.51),(15.61,4.51),(15.97,4.13),
                                  (15.97,2.77),(10.96,2.77)]]
            E.append(ring(y,WEBZ,P,72,"X"))
            F.append(core(k*13.32,y+(-1.0 if j>0 else 1.0),[(12.28,1.47),(12.72,1.91),(13.45,1.91),
                                                                      (13.78,1.43)],56))
        hard(c,BAR[j],core(y,WEBZ,[(-16.13,2.63),(-15.57,2.96),(-15.22,2.452),
                                     (15.17,2.452),(15.63,2.97),(16.02,2.61)],72,"X"),d)
    merge(c,LINK,W,b);merge(c,EYE,E,b,smooth=True);merge(c,RIVET,F,d,smooth=True)
    V=[];F=[]
    for x,r in ((-10.71,3.81),(10.71,3.81),(10.71,2.741),(-10.71,2.741)):
        P=[]
        for t in np.linspace(0.,math.pi,55):
            P.append((x,RET[0]+r*math.sin(t),WEBZ+r*math.cos(t)))
        for y in np.linspace(RET[0],RET[1],58)[1:-1]:
            P.append((x,y,WEBZ-r))
        for t in np.linspace(0.,math.pi,55):
            P.append((x,RET[1]-r*math.sin(t),WEBZ-r*math.cos(t)))
        for y in np.linspace(RET[1],RET[0],58)[1:-1]:
            P.append((x,y,WEBZ+r))
        V.extend(P)
    N=len(V)//4
    for j in range(4):
        k=(j+1)%4
        for i in range(N):
            h=(i+1)%N
            F.append((j*N+i,j*N+h,k*N+h,k*N+i))
    mesh(c,WEB,V,F,a,smooth=True)
    A=rounded(-12.04,12.04,-5.49,5.49,1.32)
    B=rounded(-10.95,10.95,-4.06,4.06,1.11)
    V=[];F=[];N=len(A)
    for P,y in ((A,1.41),(A,13.11),(B,13.11),(B,1.41)):
        V.extend((x,y,WEBZ+z) for x,z in P)
    for j in range(4):
        h=(j+1)%4
        for i in range(N):
            k=(i+1)%N;F.append((j*N+i,j*N+k,h*N+k,h*N+i))
    mesh(c,BELLY,V,F,g,smooth=True)
    W=[]
    for y,d0 in ((-18.53,.88),(-14.58,.97),(34.8,.95),(39.16,.86)):
        for x in np.linspace(-8.98,8.98,14):
            P=[(x+u,y+.018*math.cos(x),WEBZ+3.836+.287*(1.-u*u/d0**2))
               for u in np.linspace(-d0,d0,6)]
            W.append(sweep(P,.151,10))
    for x in (-10.55,10.55):
        for y in np.linspace(-24.03,42.82,63):
            if 1.02<y<13.33:continue
            W.append(sweep([(x,y+u,WEBZ+3.836+.154*(1.-u*u)) for u in (-.67,-.28,.28,.67)],.104,10))
    merge(c,STITCH,W,d,smooth=True)
def product(c,M):
    latches(c,M);straps(c,M)

def pbr(N,k):
    rng=np.random.default_rng(428769+61661*k)
    X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(rng,7,N);b=lattice(rng,26,N);c=lattice(rng,109,N);d=lattice(rng,243,N)
    U=X+Y*.0822
    W=np.maximum(0.,np.cos(math.tau*(89.*U+.068*b+.04*c)))**6.
    V=np.maximum(0.,np.cos(math.tau*(97.*Y+.125*b+.027*d)))**8.
    W*=.45+.55*np.cos(math.tau*(48.*Y+.025*a))**2
    V*=.62+.38*np.cos(math.tau*(44.*U+.025*b))**2
    C=((.369,.392,.258),(.293,.247,.205),(.677,.448,.258),(.352,.272,.215))[k]
    if k==0:g=.098*a+.044*b+.074*c+.066*d+.063*W-.127*V;h=.228*W+.176*V+.044*d
    elif k==1:g=.076*a+.046*b+.062*c+.042*d+.059*W-.131*V;h=.198*W+.260*V+.057*d
    elif k==2:g=.081*a+.046*b+.045*c+.041*d+.065*W+.042*V;h=.247*W+.319*V+.068*d
    else:g=.083*a+.036*b+.035*c+.074*d+.038*W;h=.058*W+.193*V+.048*d
    dy,dx=np.gradient(h);L=np.sqrt(1.+(dx*3.7)**2+(dy*3.7)**2)
    rgb=np.asarray(C)[None,None,:]*(.943+g[:,:,None])
    nm=np.stack((.5-1.85*dx/L,.5+1.85*dy/L,.5+.5/L),axis=-1)
    return [np.clip(q,0.,1.).astype(np.float32) for q in (rgb,nm)]
def mapped(out,n,rough,c,k):
    m,b=mat(n,rough,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as p:
        for A,B in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(p)/("H296_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H296 Mesa Link "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.529
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m


def materials(out):
    A=mapped(out,"H296 moss olive load-path woven loop",.863,(.369,.392,.258),0)
    B=mapped(out,"H296 warm umber forged profile",.651,(.293,.247,.205),1)
    C=mapped(out,"H296 honey bronze fittings and dressed thread",.747,(.677,.448,.258),2)
    D=mapped(out,"H296 smoked brown protected sleeve and low gate",.849,(.352,.272,.215),3)
    C.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.34
    return A,B,C,D

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H296 Mesa Link • original dual-ended add-a-bag luggage coupler",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original independent short connector intended to attach a secondary bag to a primary luggage handle; two protected separate capture geometries, two independently pivoted gates and a genuine captive textile return around transverse bars. Digital unloaded fit only, not load-rated; both bags and harness test shapes are photos only."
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

def hit(ray,n,p,d,L):
    q=ray(n,tuple(p),tuple(d),L)
    if q is None:raise ValueError("unavailable actual geometry "+str((n,p,d,L)))
    return np.asarray(q,dtype=float)
def good(v,a,b,n):
    if not a<=v<=b:raise ValueError(f"{n}: {v:.6f} not in {a:.6f}–{b:.6f}")
def gauge_r(t):
    e=3.64
    return (abs(math.cos(t)/11.91)**e+abs(math.sin(t)/8.86)**e)**(-1./e)
def xy(t):
    return np.array((math.cos(t),math.sin(t),0.))
def closedproof(W,ray):
    G=[]
    for z in (6.75,8.5,9.52,11.05):
        for t in np.linspace(1.115,5.168,17):
            P=np.array((0.,CY[0],z));D=xy(t)
            p=hit(ray,SOFT[0],P,D,25.)
            x=float((p-P)@D)-gauge_r(t)
            good(x,1.09,1.82,"upper luggage grip inside the protected saddle")
            G.append(x)
    for z in (6.75,9.5,10.9):
        for t in np.linspace(1.22,5.02,13):
            P=np.array((0.,CY[1],z));D=xy(t)
            q=hit(ray,SOFT[1],P,D,31.)
            good(float((q-P)@D)-pad_r(1,t),-.017,.044,"actual distinct deep lower bag-handle saddle")
    for j in (0,1):
        for z in (14.21,15.31,16.63):
            for t in np.linspace(.12,math.tau+.12,9,endpoint=False):
                x,y=pivot(j);P=np.array((x,y,z));D=xy(t)
                h=hit(ray,GATE[j],P,D,8.)
                p=hit(ray,PIN[j],P+3.1*D,-D,4.)
                good(float((h-p)@D),.105,.145,"two independently opening real gate eyes on real pins")
            for y in (CY[j]-4.81,CY[j],CY[j]+4.22):
                h=hit(ray,GATE[j],(0.,y,z),(1.,0.,0.),22.)
                good(h[0],11.1,16.5,"closed gate crosses actual route able to hold an extra handle")
        table=np.array((0.,RET[j],WEBZ))
        for x in (-9.17,-5.38,0.,3.63,8.66):
            for t in np.linspace(-.97,.97,11):
                D=np.array((0.,(1. if j==0 else -1.)*math.cos(t),math.sin(t)))
                p=table+np.array((x,0.,0.))
                a=hit(ray,WEB,p,D,6.)
                b=hit(ray,BAR[j],p+3.5*D,-D,4.0)
                good(float((a-b)@D),.275,.305,"continuous web physically loops around its captive return bar")
        for x in (-13.16,13.16):
            for t in (-.42,.54,1.54,2.6):
                D=np.array((0.,math.cos(t),math.sin(t)))
                p=table+np.array((x,0.,0.))
                a=hit(ray,EYE,p,D,6.)
                b=hit(ray,BAR[j],p+3.5*D,-D,4.)
                good(float((a-b)@D),.302,.342,"true parent metal eye contains separate transverse bar")
    for x in (-8.6,0.,8.8):
        for y in (-21.,-13.,18.,29.7,42.1):
            a=hit(ray,WEB,(x,y,WEBZ),(0.,0.,1.),6.)
            b=hit(ray,WEB,(x,y,WEBZ),(0.,0.,-1.),6.)
            good(a[2]-b[2],5.478,5.487,"two physically different web returns separated down length")
    return {"two_capture_junctions":True,"upper_handle_actual_form_clearance_mm":list(np.round([min(G),max(G)],4)),
            "bar_return_radial_probes":110,"separate_press_eyes_actual_probes":54,
            "bounded_dimensions_mm":list(np.round(np.ptp(np.concatenate(list(W.values())),axis=0),3)),
            "load_capability_or_compatibility_claim":False}
def releaseproof(ray):
    # Verify the open side path, while each rotating eye remains supported
    # by the exact same immobile real pin. Closures have not been deleted.
    for j in (0,1):
        x,y=pivot(j)
        for yy in (CY[j]-6.,CY[j]-2.,CY[j]+2.,CY[j]+6.):
            for z in (14.4,16.28):
                if ray(GATE[j],(0.,yy,z),(1.,0.,0.),27.8) is not None:
                    raise ValueError("real moved gate did not provide side entry for a separate handle")
        for a in np.linspace(.22,math.tau+.22,13,endpoint=False):
            P=np.array((x,y,15.43));D=xy(a)
            q=hit(ray,GATE[j],P,D,7.)
            b=hit(ray,PIN[j],P+3.*D,-D,5.)
            good(float((q-b)@D),.105,.145,"actual rotation leaves both gate axes aligned")
def verify(label):
    O={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if set(O)!=set(NAMES) or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in bpy.context.scene.objects):
        raise ValueError("exact 22-part standalone luggage-coupling product; no case or second bag")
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
    return {"format":label,"editable_parts":S,"two_distinct_actual_bag_capture_checks":closedproof(W,lambda n,p,d,L:cast(O[n],p,d,L)),"passed":True}

def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H296 Mesa Link")]
        if len(I)!=8 or any(not q.packed_file for q in I):raise ValueError("eight internally packed PBR images")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=8 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("eight embedded images and actual asset-only meshes")
    print("H296 QA "+json.dumps(R),flush=True)

CAM={
 "hero":((.166,-.208,.251),(.003,.010,.010),.192,1.004),
 "linked":((.286,.525,.444),(.001,-.005,.215),.348,.945),
 "release":((.178,-.191,.250),(.008,.009,.012),.197,.948),
 "upper":((.105,.164,.204),(.000,.063,.015),.088,.824),
 "saddle":((.108,-.161,.205),(.003,-.048,.012),.097,.802),
 "weave":((.127,-.118,.209),(.000,.010,.011),.132,.849),
 "hinges":((.193,-.104,.198),(.017,.008,.013),.192,.865),
 "side":((.185,-.110,.128),(.004,.009,.013),.184,.746)}
def tr(x,y,z):return Matrix.Translation(Vector((x*.001,y*.001,z*.001)))
def pose(sc,v):
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    A=Matrix.Rotation(0.,4,"X")
    if v=="linked":
        A=tr(0.,0.,205.)@Matrix.Rotation(math.pi*.5,4,"X")@Matrix.Rotation(math.pi*.5,4,"Y")
    else:
        if v=="release":
            for j,n in enumerate(GATE):
                x,y=pivot(j)
                a=math.radians(73. if j==0 else 68.)
                Q=tr(x,y,0.)@Matrix.Rotation(a,4,"Z")@tr(-x,-y,0.)
                O[n].matrix_world=Q@O[n].matrix_world
            bpy.context.view_layer.update()
            releaseproof(lambda n,p,d,L:cast(O[n],p,d,L))
        A=tr(0.,0.,-5.19)
    for o in O.values():o.matrix_world=A@o.matrix_world
    return A
def primary(c,M,A):
    a,b,d,g=M
    O=[bb(c,"Photo only primary generic rolling hard-shell case",(-107.72,-14.70),(-211.4,51.90),
       (-123.22,125.20),13.38,a),
       bb(c,"Photo only primary front bumper lip",(-16.29,-12.80),(-207.61,46.1),(-117.05,120.9),1.65,b)]
    Z=np.linspace(-62.4,62.4,91);W=[];F=[];N=81
    for z in Z:
        t0=max(0.,min(1.,(abs(z)-39.)/23.4));v=t0*t0*(3.-2.*t0)
        for t in np.arange(N)*math.tau/N:
            w=gauge_r(t)*(1.-.064*v)
            W.append((-21.32*v+w*math.cos(t),CY[0]-15.21*v+w*math.sin(t),float(z)))
    for j in range(len(Z)-1):
        for t in range(N):
            k=(t+1)%N;F.append((j*N+t,j*N+k,(j+1)*N+k,(j+1)*N+t))
    for j in (0,len(Z)-1):
        a0=len(W);W.append((-21.32,CY[0]-15.21,float(Z[j])))
        F.extend((a0,j*N+t,j*N+(t+1)%N) for t in range(N))
    O.append(mesh(c,"Photo only primary horizontal nominal 24 mm luggage grip",W,F,d,smooth=True))
    for z in (-74.0,74.):
        O.append(bb(c,"Photo only bottom wheel and carriage "+str(z),(-96.52,-63.32),(-234.1,-205.74),
                    (z-9.98,z+9.98),11.0,d))
        O.append(bb(c,"Photo only extended rear rod "+str(z),(-93.9,-81.5),(43.81,145.12),
                    (z-5.79,z+5.79),3.49,g))
    O.append(bb(c,"Photo only secondary telescopic rear hand grip",(-98.83,-76.64),(137.1,151.9),
                (-79.32,79.32),7.27,d))
    for o in O:o.matrix_world=A@o.matrix_world
def secondary(c,M,A):
    a,b,d,g=M
    O=[bb(c,"Photo only separate canvas personal bag body",(10.3,78.1),(-180.3,-100.26),
       (-76.14,76.14),13.21,a),bb(c,"Photo only secondary bag raised top piping",
       (11.73,76.0),(-107.43,-98.91),(-72.6,72.6),4.08,b)]
    Q=rounded(-6.6,6.60,-1.337,1.337,.72)
    P=[]
    for t in np.linspace(-math.pi*.5,math.pi*.5,145):
        P.append(np.array((.45+8.82*math.sin(t)**2,-102.80+40.02*math.cos(t),52.88*math.sin(t))))
    U=[]
    for p,q in zip([P[0]]+P[:-1],P[1:]+[P[-1]],strict=True):
        d0=nrm(q-p);U.append(nrm(np.cross(d0,np.array((1.,0.,0.)))))
    N=len(Q);K=len(P);W=[];F=[]
    for p,n in zip(P,U,strict=True):
        W.extend(tuple(p+(x,0.,0.)+z*n) for x,z in Q)
    for j in range(K-1):
        for i in range(N):
            b0=(i+1)%N;F.append((j*N+i,j*N+b0,(j+1)*N+b0,(j+1)*N+i))
    for j in (0,K-1):
        a0=len(W);W.append(tuple(P[j]));F.extend((a0,j*N+i,j*N+(i+1)%N) for i in range(N))
    O.append(mesh(c,"Photo only separate genuine woven personal-bag span",W,F,g,smooth=True))
    for z in (-52.65,52.65):
        O.append(bb(c,"Photo only separate bag handle stitching base "+str(z),(9.25,20.01),(-114.98,-100.85),
                    (z-7.06,z+7.06),2.8,b))
    for o in O:o.matrix_world=A@o.matrix_world
def photo(c,v,A):
    h=-29.15 if v=="linked" else -.104
    f=mat("Photo only dim warm walnut station floor",.913,(.165,.119,.079))[0]
    w=mat("Photo only unobtrusive tobacco stage wall",.915,(.194,.144,.107))[0]
    bb(c,"Photo only grounded warm studio",(-1840.,1840.),(-1890.,1890.),(h-13.2,h),31.,f)
    if v=="linked":
        bb(c,"Photo only softly muted opposite station wall",(-1490.,1490.),(-624.,-599.),(h-.08,1300.),18.2,w)
    else:
        bb(c,"Photo only distant workshop wall",(-1490.,1490.),(456.,479.),(h-.08,1300.),18.2,w)
    if v!="linked":return
    a=mat("Photo only dark neutral willow hard case",.898,(.215,.260,.213))[0]
    b=mat("Photo only charcoal green bumper lip",.905,(.151,.177,.149))[0]
    d=mat("Photo only vague neutral worn-out rubber luggage grip",.864,(.247,.226,.188))[0]
    g=mat("Photo only satin broad aluminum generic telescopes",.681,(.388,.354,.291))[0]
    primary(c,(a,b,d,g),A)
    a=mat("Photo only warm sand canvas personal bag",.921,(.500,.317,.188))[0]
    b=mat("Photo only brown slightly worn bag trim",.879,(.351,.229,.143))[0]
    d=mat("Photo only no-brand trim",.861,(.398,.260,.163))[0]
    g=mat("Photo only soft smoked caramel personal bag web",.911,(.564,.351,.200))[0]
    secondary(c,(a,b,d,g),A)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;A=pose(sc,a.view);bpy.context.view_layer.update()
    photo(collection("Photo only • warm station and two unbranded bags",sc.collection),a.view,A)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=10
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    p,t,z,r=CAM[a.view];sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*r)
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.00
    sc.world=bpy.data.worlds.new("Photo only warm low outfitting bench ambient")
    sc.world.use_nodes=True;q=sc.world.node_tree.nodes["Background"]
    q.inputs["Color"].default_value=(.531,.508,.457,1.);q.inputs["Strength"].default_value=.347
    L=(
        ("warm directional window grazes the cast brass",(-.234,-.297,.362),39.0,.248,.281,(1.,.890,.750),(-.004,.010,.013)),
        ("broad close shade shows flat corded web",(.263,-.226,.221),21.1,.186,.203,(.992,.922,.801),(.017,.006,.013)),
        ("controlled cold trim on both openings",(.123,.231,.299),33.2,.237,.216,(.839,.909,1.),(.008,.012,.022)),
        ("small opposite mid tone shoulder light",(-.234,.024,.184),8.17,.178,.148,(.990,.945,.834),(-.001,.005,.031)))
    if a.view=="linked":L=(
        ("warm station side light on both cases",(-.304,.487,.632),115.3,.317,.381,(1.,.900,.774),(.010,-.019,.209)),
        ("grazing softer warm fill on linked hardware",(.385,.219,.497),68.5,.241,.291,(1.,.929,.817),(.004,.012,.210)),
        ("muted cool side on upper handhold",(.136,-.318,.471),49.94,.312,.266,(.855,.907,1.),(.022,-.008,.249)))
    for n,P,w,W,H,c,K in L:
        bpy.ops.object.light_add(type="AREA",location=P);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=W;o.data.size_y=H;o.data.color=c;aim(o,K)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
