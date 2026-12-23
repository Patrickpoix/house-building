"""H295 · Clover Drift, a removable dual-rail luggage cup and flexible-flask cradle.

Individually side-wrapping textile cuffs connect a compact bridge and two
actual pivot shoulders. The hanging soft socket has a true fabric floor and
padded mouth, and remains vertical in two geometrically staged handle poses.
Original shape and unloaded geometry only; no load, spill or compatibility
claims. The unbranded rail frame and both containers are photography-only.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png
from h002_boot_jack import blank,flat,rounded

ID="H295"
REFS=("https://kikkerland.com/products/suitcase-cup-holder",
      "https://www.eminent.com/products/cup-holder",
      "https://perilogics.com/products/luggage-cup-holder",
      "https://www.riemot.com/collections/top-featured-products/products/riemot-luggage-travel-cup-holder-perfect-gifts-for-frequent-travelersblack")
VIEWS=("hero","mounted","angle","flask","mouth","rear","pivot","seams")
FRAME="01 Warm reinforced rear dual-rail bridge"
CUF=("02 Left side-opening textile rail cuff","03 Right side-opening textile rail cuff")
LAP=("04 Left stitched releasable overlap","05 Right stitched releasable overlap")
TAB="06 Two contrasting cuff peel tabs"
FIX=("07 Left rigid support arm","08 Right rigid support arm")
EAR=("09 Left fixed true bearing eye","10 Right fixed true bearing eye")
MOV=("11 Left moving relieved bracket","12 Right moving relieved bracket")
BUSH=("13 Left moving shouldered bearing","14 Right moving shouldered bearing")
AX=("15 Left satin pin with retaining flange","16 Right satin pin with retaining flange")
WASH="17 Two soft isolating thrust washers"
POUCH="18 Continuous lined tapered textile sleeve"
TOP="19 Padded true open mouth rim"
BOTTOM="20 Genuine stitched round cup floor"
CROSS="21 Two corded underfoot support straps"
SEAM="22 Hem binding and reinforcement stitches"
WEB="23 Two cup support loop anchor patches"
NAMES=(FRAME,*CUF,*LAP,TAB,*FIX,*EAR,*MOV,*BUSH,*AX,WASH,POUCH,TOP,BOTTOM,CROSS,SEAM,WEB)
EXPECTED=len(NAMES)
XC=74.72
YC=-51.
AXZ=104.22
ANGLE=math.radians(-20.)
STILL=(FRAME,*CUF,*LAP,TAB,*FIX,*EAR)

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

def last(t):
    e=4.35
    return (abs(math.cos(t)/10.72)**e+abs(math.sin(t)/8.43)**e)**(-1./e)
def profile0(r,k):
    return lambda t:last(t)+r+k*math.cos(t*2.)
def tcase(c,M):
    a,b,d,g=M
    bb(c,FRAME,(-68.94,68.94),(7.49,15.87),(98.36,110.21),3.04,b)
    bits=[]
    for k,s in enumerate((-1,1)):
        x=s*XC
        a0=math.pi*.5+.55;b0=math.pi*2.5-.55
        hard(c,CUF[k],profile(x,0.,[(88.5,profile0(1.30,.02)),(89.29,profile0(2.13,.08)),
             (116.83,profile0(2.13,.08)),(117.68,profile0(1.36,.04)),
             (117.61,profile0(.17,0.)),(88.66,profile0(.17,0.))],97,True,(a0,b0)),a)
        hard(c,LAP[k],profile(x,0.,[(90.97,profile0(2.21,.04)),(91.65,profile0(2.93,.041)),
              (114.86,profile0(2.93,.041)),(115.52,profile0(2.18,.041)),(113.97,profile0(1.57,.029)),
              (92.09,profile0(1.57,.029))],49,True,(.78,2.44)),d)
        P=rounded(x-3.6,x+3.6,10.61,17.38,2.42)
        bits.append(solid_xy(P,flat(111.05),flat(113.54)))
        P=[(s*x,y) for x,y in bound([(55.44,-47.29),(62.8,-45.37),(65.74,-33.28),
           (68.3,-26.42),(72.50,-16.38),(72.95,-8.19),(66.28,-7.51),
           (61.60,-18.60),(60.29,-30.92),(54.09,-43.21)],1.41)]
        prism(c,FIX[k],P,99.33,109.27,b)
    merge(c,TAB,bits,g)
def ax(c,M):
    a,b,d,g=M
    W=[]
    for j,s in enumerate((-1,1)):
        y=YC;z=AXZ
        def f(P):
            return [(s*t,r) for t,r in P]
        hard(c,EAR[j],ring(y,z,f([(52.46,6.19),(52.79,6.77),(57.23,6.77),(57.74,6.20),
              (57.74,3.045),(52.46,3.045)]),64,"X"),b)
        hard(c,BUSH[j],ring(y,z,f([(44.92,5.81),(45.24,6.39),(51.34,6.39),(51.77,5.84),
              (51.77,2.982),(44.92,2.982)]),64,"X"),d)
        P=[(s*x,y) for x,y in bound([(41.93,YC-6.48),(47.76,YC-6.14),(51.11,YC-3.38),
               (51.31,YC+3.40),(46.83,YC+6.87),(41.92,YC+7.28)],1.22)]
        prism(c,MOV[j],P,107.77,111.34,b)
        hard(c,AX[j],core(y,z,f([(44.25,3.68),(44.51,4.11),(44.92,4.14),(45.1,2.786),
                (57.86,2.786),(58.02,4.97),(58.84,4.97),(59.43,4.25)]),72,"X"),d)
        W.append(ring(y,z,f([(51.93,4.79),(52.02,5.03),(52.31,5.03),(52.40,4.79),
              (52.40,3.048),(51.93,3.048)]),64,"X"))
    merge(c,WASH,W,g,smooth=True)
def repeat(z,r,w,N):
    # Soft real cotton wall with tiny profile shaping, not a stamped cup.
    V=[];F=[];K=len(z)
    for a,b in zip(z,r,strict=True):
        for t in np.arange(N)*math.tau/N:
            q=b+w*(.235+.735*(1.-a/114.))*math.sin(5.*t+.035*a)*math.sin(3.*t+.17)
            V.append((q*math.cos(t),YC+1.027*q*math.sin(t),a))
    for j in range(K):
        k=(j+1)%K
        for i in range(N):
            t=(i+1)%N;F.append((j*N+i,j*N+t,k*N+t,k*N+i))
    return V,F
def sphere_circle(C,A,B,K=120):
    return [(C[0]+A*math.cos(t),C[1]+B*math.sin(t)) for t in np.arange(K)*math.tau/K]
def cup(c,M):
    a,b,d,g=M
    P=[(7.64,33.45),(8.13,34.61),(10.42,35.54),(15.43,35.91),(24.84,36.58),(41.43,37.32),
       (56.22,38.16),(70.43,39.21),(84.51,40.13),(97.73,41.53),(103.49,42.47),(106.12,43.0),
       (106.12,41.64),(103.49,40.93),(97.73,40.09),(84.51,38.75),(70.43,37.79),(56.22,36.83),
       (41.43,35.91),(24.84,35.16),(15.43,34.49),(10.42,34.12),(7.64,32.2)]
    z,r=zip(*P,strict=True)
    hard(c,POUCH,repeat(z,r,.91,144),a)
    R=[(103.78,42.91),(104.45,44.21),(105.78,45.26),(108.94,45.26),(111.39,44.48),
       (112.14,43.48),(112.14,41.89),(111.46,41.62),(105.01,41.21),(103.78,41.11)]
    z,r=zip(*R,strict=True);hard(c,TOP,repeat(z,r,.34,144),b)
    hard(c,BOTTOM,solid_xy(sphere_circle((0.,YC),34.66,35.54),flat(6.19),flat(9.30)),g)
    W=[]
    for k in (-1,1):
        t=k*math.pi*.25;v=math.cos(t);w=math.sin(t)
        V=[];F=[];NX=53;NY=9;N=NX*NY
        for roof in (0.,1.68):
            for x in np.linspace(-35.96,35.96,NX):
                q=max(0.,3.64-(35.96-abs(x)))
                width=2.14+math.sqrt(max(0.,3.64**2-q*q))
                for y in np.linspace(-width,width,NY):
                    r=math.hypot(x,y);s0=max(0.,min(1.,(r-8.63)/13.21))
                    low=3.20+2.44*(r/36.)**2-(1.76*(1.-s0*s0*(3.-2.*s0)) if k<0 else 0.)
                    V.append((x*v-y*w,YC+x*w+y*v,low+roof))
        for j in (0,N):
            for i in range(NX-1):
                for a0 in range(NY-1):
                    p=j+i*NY+a0;F.append((p,p+1,p+1+NY,p+NY))
        G=list(range(NY))+[i*NY+NY-1 for i in range(1,NX)]+list(range(N-2,N-NY-1,-1))+list(range(N-2*NY,0,-NY))
        F.extend((u,q,q+N,u+N) for u,q in zip(G,G[1:]+G[:1]))
        W.append((V,F))
    merge(c,CROSS,W,d,smooth=True)
    W=[]
    for z,R in ((12.06,35.79),(17.48,36.07),(62.63,38.58),(100.15,42.12)):
        p=[(x,y,z) for x,y in sphere_circle((0.,YC),R,R*1.029)]
        V,F=sweep(p,.482 if z>90. else .392,12,True);W.append((V,F))
    G=[]
    for t in np.arange(99)*math.tau/99:
        R=36.14;z=18.05
        P=[(R*math.cos(t+x/36.),YC+R*1.029*math.sin(t+x/36.),z+.21*(1.-x*x)) for x in (-.9,-.3,.3,.9)]
        G.append(sweep(P,.151,9))
    for t in np.arange(112)*math.tau/112:
        R=42.2;z=99.24
        P=[(R*math.cos(t+x/42.),YC+R*1.027*math.sin(t+x/42.),z+.22*(1.-x*x)) for x in (-.95,-.3,.3,.95)]
        G.append(sweep(P,.142,9))
    merge(c,SEAM,W+G,d,smooth=True)
    W=[]
    for s in (-1,1):
        P=[(s*x,y) for x,y in bound([(38.10,YC-11.8),(44.70,YC-10.1),(44.70,YC+10.1),
                                    (38.10,YC+11.8)],.8)]
        W.append(solid_xy(P,flat(101.1),flat(103.62)))
    merge(c,WEB,W,a,smooth=True)
def hard(c,n,VF,M):
    V,F=VF;return mesh(c,n,V,F,M,smooth=True)
def product(c,M):
    tcase(c,M);ax(c,M);cup(c,M)

def pbr(N,k):
    rng=np.random.default_rng(428769+61661*k)
    X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(rng,7,N);b=lattice(rng,26,N);c=lattice(rng,109,N);d=lattice(rng,243,N)
    U=X+Y*.0822
    W=np.maximum(0.,np.cos(math.tau*(89.*U+.068*b+.04*c)))**6.
    V=np.maximum(0.,np.cos(math.tau*(97.*Y+.125*b+.027*d)))**8.
    W*=.45+.55*np.cos(math.tau*(48.*Y+.025*a))**2
    V*=.62+.38*np.cos(math.tau*(44.*U+.025*b))**2
    C=((.432,.229,.153),(.263,.331,.267),(.639,.504,.308),(.356,.237,.178))[k]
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
            f=Path(p)/("H295_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H295 Clover Drift "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.529
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m


def materials(out):
    A=mapped(out,"H295 burnished terracotta woven cup wall",.863,(.432,.229,.153),0)
    B=mapped(out,"H295 warm moss matte arm and support hem",.651,(.263,.331,.267),1)
    C=mapped(out,"H295 honey bronze fittings and dressed thread",.747,(.639,.504,.308),2)
    D=mapped(out,"H295 smoky padded welt and woven cup base",.849,(.356,.237,.178),3)
    C.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.34
    return A,B,C,D

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H295 Clover Drift • original moving dual-rail suitcase drink cradle",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original detachable hanging soft cup/flask cradle, with two independent cuff overlaps and actual transverse pin and bushing planes. Unloaded fit and rotation geometry only. No carry suitability or spill protection claim. Rail/handle frame, scenery and both vessels are photo-only."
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

def good(v,a,b,name):
    if not a<=v<=b:raise ValueError(f"{name}: {v:.6f} not in {a:.6f}–{b:.6f}")
def meet(ray,n,p,d,L):
    q=ray(n,tuple(p),tuple(d),L)
    if q is None:raise ValueError("missing real geometric witness: "+str((n,p,d,L)))
    return np.asarray(q,dtype=float)
def rrail(t):
    e=4.35
    return (abs(math.cos(t)/10.12)**e+abs(math.sin(t)/7.72)**e)**(-1./e)
def support(shape,n,ray,s,x,z,t):
    P=np.array((s*x,0.,z));D=np.array((math.cos(t),math.sin(t),0.))
    a=meet(ray,n,P,D,19.)
    good(float((a-P)@D)-shape(t),.62,1.32,"actual cuff clearance to the tapered dual-post gauge")
def bearing(n,ray,s,k,t):
    R=np.array((0.,math.cos(t),math.sin(t)));P=np.array((s*k,YC,AXZ))
    b=meet(ray,n,P,R,8.)
    a=meet(ray,AX[0 if s<0 else 1],P+5.*R,-R,7.)
    return float((b-a)@R)
def closedproof(W,ray):
    for j,s in enumerate((-1,1)):
        for z in (90.01,97.71,104.44,111.92,115.84):
            for t in (2.27,2.68,math.pi,3.74,4.44,5.21,math.tau-.01,.41,.82):
                # .82 and the greater angles are outside the true rear slit.
                support(rrail,CUF[j],ray,s,XC,z,t)
        for z in (93.22,100.47,109.42,113.53):
            for t in (1.10,1.54,1.98):
                P=np.array((s*XC,0.,z));D=np.array((math.cos(t),math.sin(t),0.))
                q=meet(ray,LAP[j],P,D,16.)
                good(float((q-P)@D)-rrail(t),2.10,2.47,"separate physically curved releasable lap over the cuff slit")
        for t in np.linspace(.21,math.tau+.21,12,endpoint=False):
            good(bearing(BUSH[j],ray,s,48.18,t),.173,.219,"moving hollow bearing radial probe")
            good(bearing(EAR[j],ray,s,54.97,t),.234,.283,"stationary hollow bearing radial probe")
        for t in (.25,1.52,2.64,3.32,4.1,5.43):
            P=np.array((s*51.865,YC+4.48*math.cos(t),AXZ+4.48*math.sin(t)))
            a=meet(ray,BUSH[j],P,(-s,0.,0.),4.)
            b=meet(ray,EAR[j],P,(s,0.,0.),4.)
            good(s*(b[0]-a[0]),.669,.721,"separate axial hinge faces beyond their real pin")
    G=[]
    for z in (17.,29.,42.,53.,65.,77.,88.,97.,102.05):
        for t in np.linspace(.23,math.tau+.23,10,endpoint=False):
            R=np.array((math.cos(t),math.sin(t),0.));P=np.array((0.,YC,z))
            a=meet(ray,POUCH,P,R,51.)
            # Explicit 61 mm base by 78 mm high-rim tapered generic cup gauge.
            C=30.5+.087*(z-9.37);gap=float((a-P)@R)-C
            good(gap,1.08,4.51,"real cloth-wall gap without enlarging or intersecting vessel")
            G.append(gap)
    for x in (-24.6,-12.,0.,13.5,24.6):
        for y in (-16.,0.,17.8):
            q=meet(ray,BOTTOM,(x,YC+y,42.),(0.,0.,-1.),40.)
            good(q[2],9.2995,9.3005,"sewn bottom physically catches cup instead of passing through")
    for x in (-2.92,0.,2.92):
        for y in (-2.92,0.,2.92):
            z=3.20+2.44*((x/36.)**2+(y/36.)**2)-.04
            q=meet(ray,CROSS,(x,YC+y,z),(0.,0.,1.),1.2)
            a=meet(ray,CROSS,(x,YC+y,z),(0.,0.,-1.),1.2)
            good(q[2]-a[2],.0788,.0812,"two actual separated textile strands at underfloor crossing")
    for t in np.linspace(0.,math.tau,12,endpoint=False):
        P=np.array((0.,YC,109.7));R=np.array((math.cos(t),math.sin(t),0.))
        q=meet(ray,TOP,P,R,50.)
        good(float((q-P)@R),41.27,43.21,"real unobstructed padded mouth aperture")
    return {"actual_nominal_rail_centers_mm":2.*XC,"cuff_geometric_clearance_witnesses":90,
            "transverse_stationary_and_moving_pin_witnesses":48,"axial_pair_witnesses":12,
            "sewn_floor_probes":15,"cup_wall_clearance_mm":[round(min(G),4),round(max(G),4)],
            "rigid_fit_envelope_mm":list(np.round(np.ptp(np.concatenate(tuple(W.values())),axis=0),3))}
def angleproof(ray):
    for j,s in enumerate((-1,1)):
        for t in np.linspace(.13,math.tau+.13,15,endpoint=False):
            good(bearing(EAR[j],ray,s,54.97,t),.233,.284,"fixed bracket turns around shared physical axis")
            good(bearing(BUSH[j],ray,s,48.18,t),.173,.222,"hanging vessel cradle remains physically level")
        for t in (1.57,2.62,3.25,4.45,5.3):
            u=np.array((s*51.88,YC+4.4*math.cos(t),AXZ+4.4*math.sin(t)))
            p=meet(ray,BUSH[j],u,(-s,0.,0.),4.)
            q=meet(ray,EAR[j],u,(s,0.,0.),4.)
            good(s*(q[0]-p[0]),.668,.722,"joint remains physically unlocked by angular position")
    for p in ((0.,YC,24.),(22.7,YC+16.,24.),(-25.01,YC-13.,24.)):
        a=meet(ray,BOTTOM,p,(0.,0.,-1.),20.)
        good(a[2],9.2996,9.3004,"real cup floor remains level against tilted suitcase rails")
def verify(label):
    O={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if set(O)!=set(NAMES) or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in bpy.context.scene.objects):
        raise ValueError("exact 23-component hanging holder only")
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
    return {"format":label,"molded_compatibility_and_articulation":closedproof(W,lambda n,p,d,L:cast(O[n],p,d,L)),
            "asset_only_editable_components":S,"passed":True}

def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H295 Clover Drift")]
        if len(I)!=8 or any(not q.packed_file for q in I):raise ValueError("eight internally packed PBR images")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=8 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("eight embedded images and actual asset-only meshes")
    print("H295 QA "+json.dumps(R),flush=True)

CAM={
 "hero":((.237,-.365,.219),(.003,-.039,.067),.244,.842),
 "mounted":((.303,-.442,.285),(.001,-.023,.082),.303,.913),
 "angle":((.355,-.436,.291),(.004,-.026,.082),.315,.904),
 "flask":((.292,-.438,.316),(.001,-.023,.102),.313,.884),
 "mouth":((.152,-.258,.267),(.006,-.046,.095),.184,.829),
 "rear":((-.249,.227,.234),(-.006,-.012,.094),.225,.798),
 "pivot":((.214,-.164,.189),(.055,-.043,.104),.096,.769),
 "seams":((.173,-.294,.131),(.005,-.071,.066),.205,.752)}
def tr(x,y,z):return Matrix.Translation(Vector((x*.001,y*.001,z*.001)))
def tilt(a):
    return tr(0.,YC,AXZ)@Matrix.Rotation(a,4,"X")@tr(0.,-YC,-AXZ)
def pose(sc,v):
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    A=Matrix.Rotation(0.,4,"X")
    if v=="angle":
        A=tilt(ANGLE)
        for n in STILL:O[n].matrix_world=A@O[n].matrix_world
        bpy.context.view_layer.update()
        angleproof(lambda n,p,d,L:cast(O[n],p,d,L))
    elif v=="rear":
        x=-XC-2.05
        R=tr(x,8.84,0.)@Matrix.Rotation(math.radians(47.),4,"Z")@tr(-x,-8.84,0.)
        O[LAP[0]].matrix_world=R@O[LAP[0]].matrix_world
    return A
def ghost_rails(c,A,M):
    a,b,d,g=M
    N=88;O=[]
    for s in (-1,1):
        P=[(s*XC+rrail(t)*math.cos(t),rrail(t)*math.sin(t))
           for t in np.arange(N)*math.tau/N]
        O.append(hard(c,f"Photo only unbranded real rounded rectangular luggage rail {s}",
                      solid_xy(P,flat(-20.21),flat(156.93)),b))
        x=s*XC
        O.append(bb(c,f"Photo only telescoping shoe mounting tip {s}",(x-14.11,x+14.11),(-11.01,12.10),(-24.,-13.),4.85,d))
    O.append(bb(c,"Photo only generic rolling case top body",(-132.,132.),(-9.11,87.1),(-139.2,-15.66),12.6,a))
    O.append(bb(c,"Photo only understated soft latch and edge",(-124.,124.),(-10.36,84.7),(-24.55,-18.83),10.3,d))
    O.append(bb(c,"Photo only generic telescopic top grip",(-86.4,86.4),(-10.7,12.1),(153.32,171.1),9.34,d))
    for n in (-111.27,-81.,-53.6,-26.4,0.,26.4,53.6,81.,111.27):
        O.append(bb(c,"Photo only shallow generic bag rib "+str(n),(n-2.18,n+2.18),(-10.65,-8.5),(-121.1,-37.9),1.03,g))
    for o in O:o.matrix_world=A@o.matrix_world
def drink(c,M,v):
    a,b,d,g=M
    if v!="flask":
        q=((9.44,29.81),(9.68,30.54),(11.07,30.72),(21.39,31.62),(46.11,33.75),(67.42,35.13),
           (92.42,37.52),(110.15,39.23),(120.04,40.45),(121.42,40.22))
        hard(c,"Photo only generic taper-wall take-away cup",core(0.,YC,q,110),a)
        q=((118.81,40.65),(119.38,41.76),(121.74,41.76),(123.18,41.29),(124.96,40.34),
           (125.58,37.3),(125.58,35.1))
        hard(c,"Photo only unbranded light cup lid",core(0.,YC,q,110),b)
        q=((44.61,34.6),(46.57,35.13),(65.29,36.47),(67.01,36.80),
           (66.7,35.85),(45.23,33.87))
        hard(c,"Photo only neutral ribbed paper grip",ring(0.,YC,q,96),g)
    else:
        # A generic soft-sided sports flask has pinched shoulder seams,
        # actual crinkles and an unbranded cap. It stays a prop, not new asset.
        zrl=((9.43,27.7,21.2),(10.61,28.8,25.4),(17.45,32.65,26.21),
             (29.23,33.7,27.6),(40.17,34.82,28.9),(53.42,36.1,29.81),(67.86,37.27,30.19),
             (83.28,38.28,31.06),(99.61,38.82,31.84),(112.79,38.13,30.08),(123.65,32.67,25.52),
             (132.68,21.53,16.88),(138.27,10.51,9.69),(140.28,9.34,9.21))
        K=len(zrl);N=113;V=[];F=[]
        for z,r,u in zrl:
            for t in np.arange(N)*math.tau/N:
                q=1.+.015*math.sin(t*5.+z*.095)*math.sin(t*3.-z*.038)
                V.append((.990*q*r*math.cos(t),YC+q*u*math.sin(t),z+.24*math.cos(4.*t) if z>15. else z))
        for j in range(K-1):
            for i in range(N):
                t=(i+1)%N;F.append((j*N+i,j*N+t,(j+1)*N+t,(j+1)*N+i))
        for j in (0,K-1):
            a0=len(V);V.append((0.,YC,zrl[j][0]))
            F.extend((a0,j*N+i,j*N+(i+1)%N) for i in range(N))
        mesh(c,"Photo only no-logo pliable upright soft flask",V,F,d,smooth=True)
        P=((137.66,8.44),(138.39,10.12),(146.9,10.12),(148.42,8.93),(149.92,7.54),
           (153.11,7.31),(154.24,6.18))
        hard(c,"Photo only no-logo soft flask cap",core(0.,YC,P,88),b)
def photo(c,v,A):
    mounted=v in ("mounted","angle","flask")
    h=-187. if mounted else 1.39
    floor=mat("Photo only deep honey charcoal floor",.927,(.149,.109,.073))[0]
    wall=mat("Photo only muted warm clay distant wall",.916,(.213,.163,.119))[0]
    bb(c,"Photo only muted warm stage",(-1780.,1780.),(-1780.,1780.),(h-17.1,h),37.,floor)
    bb(c,"Photo only quiet distant corridor surface",(-1800.,1800.),(493.,519.),(h-.01,1200.),19.,wall)
    if not mounted:return
    a=mat("Photo only cool warm sage neutral rolling case",.883,(.182,.238,.209))[0]
    b=mat("Photo only hairline muted satin aluminum dual posts",.596,(.434,.386,.315))[0]
    d=mat("Photo only dark brown molded frame",.832,(.167,.129,.106))[0]
    g=mat("Photo only unsaturated dusty mint trunk shell rim",.872,(.269,.326,.275))[0]
    ghost_rails(c,A,(a,b,d,g))
    a=mat("Photo only warmer recycled paper body",.892,(.765,.627,.446))[0]
    b=mat("Photo only neutral ivory unbranded vessel lid",.791,(.705,.665,.534))[0]
    d=mat("Photo only warm roasted slate compliant soft flask",.842,(.308,.431,.335))[0]
    g=mat("Photo only warm neutral kraft corrugation grip",.906,(.530,.336,.185))[0]
    drink(c,(a,b,d,g),v)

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
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-.91
    sc.world=bpy.data.worlds.new("Photo only warm low outfitting bench ambient")
    sc.world.use_nodes=True;q=sc.world.node_tree.nodes["Background"]
    q.inputs["Color"].default_value=(.531,.508,.457,1.);q.inputs["Strength"].default_value=.347
    for n,P,w,W,H,c,K in (
        ("warm directional window grazes woven walls",(-.259,-.349,.431),51.34,.204,.281,(1.,.890,.752),(-.001,-.044,.076)),
        ("soft edge keeps the round sleeve readable",(.272,-.258,.277),24.21,.141,.206,(.992,.913,.798),(.043,-.052,.097)),
        ("small cold rim on the dual stage rails",(.129,.317,.342),33.4,.248,.192,(.833,.910,1.),(.008,.012,.095)),
        ("light from left opposite exposes retaining washers",(-.272,.054,.204),7.63,.220,.177,(.988,.936,.844),(-.032,-.038,.055))):
        bpy.ops.object.light_add(type="AREA",location=P);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=W;o.data.size_y=H;o.data.color=c;aim(o,K)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
