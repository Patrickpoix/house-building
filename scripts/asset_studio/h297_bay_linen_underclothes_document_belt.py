"""H297 · Bay Linen, under-clothing passport and reserve-document money belt.

Teal pebbled woven face and oatmeal contact panel. Actual low pouch, opposed
sewn top zipper with individual teeth, soft waist loop and low two-piece lock.
Original scale and appearance. Unloaded geometry only, not a theft, load, water,
medical, radio-frequency, abrasion, or traveler-safety claim. Fictional neutral
document and garment silhouettes belong only in photography, never export.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png
from h002_boot_jack import blank,flat,rounded

ID="H297"
REFS=("https://eaglecreek.com/products/undercover-rfid-money-belt",
      "https://pacsafe.com/products/coversafe-s100-secret-travel-waist-pouch",
      "https://store.ricksteves.com/products/silk-moneybelt")
VIEWS=("hero","body","load","mouth","zip","waistband","lock","profile")
BACK="01 Bay Linen body contact panel and thin back sheet"
FACE="02 Juniper long low woven exterior panel"
GUSSET="03 Real three-side compressible woven bellows"
SEAM="04 Bound low perimeter sewn welt"
STITCH="05 Warm saddle perimeter and waist anchor stitches"
ZT=("06 Body-side concealed zipper tape","07 Face-side concealed zipper tape")
TEETH=("08 Body-side precisely pitched bronze teeth","09 Face-side opposing bronze teeth")
SLIDE="10 Low graphite captured zipper slider"
PULL="11 Folded ribbed rust covered zip pull eye"
STOPS="12 Upper terminal crimp and seated box stops"
FLAP="13 Narrow concealed coil cover lip"
ANCHOR="14 Two soft waist strap reinforcement pads"
BELT=("15 Long ribbed soft waist band","16 Short ribbed soft waist band")
KEEP="17 Graphite belt tail hole and keeper"
LOCK=("18 Slim rear receiver open chamber","19 Rear flex catch fork")
TONGUE="20 Short tail through the keeper"
LOCKY=0.;LOCKZ=-178.8
NAMES=(BACK,FACE,GUSSET,SEAM,STITCH,*ZT,*TEETH,SLIDE,PULL,STOPS,FLAP,ANCHOR,*BELT,KEEP,*LOCK,TONGUE)
EXPECTED=len(NAMES)
COVER_COIN=69.45
TEETHN=60
OPEN=17.75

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

def unit(x):return max(0.,min(1.,float(x)))
def ease(x):
    x=unit(x);return x*x*(3.-2.*x)
def nrm(A):
    a=np.asarray(A,dtype=float);return a/float(np.linalg.norm(a))
def low(x,y):
    return 1.62+1.54*(x/105.)**2+.34*(y/67.)**2
def lip(x,y):
    return .91*(x/100.)**2+.17*math.cos(math.pi*x/204.)
def front(x,y,o):
    return 10.21-1.16*(x/104.)**2+.67*math.sin(math.pi*(y+66.)/132.)**2+opening(x,y,o)
def opening(x,y,o):
    # Stay sewn to the side ends, expand only with a measured open slider pose.
    return o*ease((y+40.)/104.)*ease((96.-abs(x))/24.)
def perimeter():
    P=np.asarray(rounded(-103.8,103.8,-65.5,65.5,16.1))
    L=[]
    for a,b in zip(P,np.roll(P,-1,axis=0)):
        U=max(1,int(math.ceil(float(np.linalg.norm(b-a))/4.10)))
        L.extend(tuple(a+(b-a)*t/U) for t in range(U))
    return L
def sides():
    P=perimeter()
    J=[i for i,(x,y) in enumerate(P) if y==65.5 and abs(x)>87.50]
    if len(J)!=2:raise ValueError("construction requires two top shoulders and a real separate opening")
    return P[J[1]:]+P[:J[0]+1]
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
def crease(t):
    return 1.13*math.sin(t*math.pi)**1.4+.44*math.sin(t*math.tau)**2
def bellows(c,P,o,m):
    nz=13;N=len(P);V=[];F=[]
    for side in (0.,.72):
        for (x,y),(nx,ny) in zip(P,normals(P),strict=True):
            zb=low(x,y)+.31;zf=front(x,y,o)-.31
            for j in range(nz):
                t=j/(nz-1)
                b=crease(t)-side
                V.append((x+b*nx,y+b*ny,zb+(zf-zb)*t))
    Z=N*nz
    for k in (0,Z):
        for i in range(N-1):
            for j in range(nz-1):
                a=k+i*nz+j;F.append((a,a+nz,a+nz+1,a+1))
    for j in (0,nz-1):
        for i in range(N-1):
            a=i*nz+j;F.append((a,a+nz,a+nz+Z,a+Z))
    for i in (0,N-1):
        for j in range(nz-1):
            a=i*nz+j;F.append((a,a+1,a+1+Z,a+Z))
    return mesh(c,GUSSET,V,F,m,smooth=True)
def junction(c,n,xs,Q,m):
    N=len(Q(0.));K=len(xs);V=[(float(x),float(y),float(z)) for x in xs for y,z in Q(float(x))]
    F=[(j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i) for j in range(K-1) for i in range(N)]
    for j in (0,K-1):
        F.extend(tuple(j*N+i for i in face) for face in polytri(Q(float(xs[j]))))
    return mesh(c,n,V,F,m,smooth=True)
def tapeq(x,i,o):
    z=lip(x,0.)
    if i==1:
        o=opening(x,67.,o)
        return [(63.86,z+9.52+o),(65.58,z+8.79+o),(69.24,z+7.06+o),(70.23,z+6.96+o),
                (70.43,z+7.53+o),(69.61,z+7.74+o),(65.81,z+9.37+o),(64.13,z+10.11+o)]
    return [(63.73,z+2.14),(65.79,z+3.40),(69.22,z+5.59),(70.18,z+5.83),
            (70.37,z+6.45),(69.18,z+6.29),(65.47,z+4.07),(63.49,z+2.78)]
def flapq(x,o):
    z=lip(x,0.)+opening(x,67.,o)
    return [(61.0,z+10.16),(64.35,z+10.42),(69.67,z+10.03),(72.45,z+9.10),(73.15,z+8.61),
            (73.53,z+8.89),(72.55,z+9.72),(69.67,z+10.58),(64.33,z+11.05),(62.1,z+10.82)]
def tooth(cx,i,o):
    # Alternating opposed tooth heads. Narrow axial stems preserve real jaw
    # paths while wider heads actually cross the joint in paired offset rows.
    z=lip(cx,0.)+(opening(cx,67.,o) if i else 0.)
    P=rounded(cx-.595,cx+.595,68.12,70.19,.23)
    V,F=solid_xy(P,flat(z+(6.30 if i else 5.24)),flat(z+(7.59 if i else 6.62)))
    return V,F
def ziprail(c,M,o):
    for i in (0,1):
        junction(c,ZT[i],np.linspace(-88.43,88.43,65),lambda x:tapeq(x,i,o),M[2])
        ops=[]
        for j in range(TEETHN):
            x=-85.15+j*2.864+i*1.432
            # In the load pose, the captured slider is at the left terminal.
            # Both rows stay attached; their span follows the fabric lips.
            ops.append(tooth(x,i,o))
        merge(c,TEETH[i],ops,M[3])
    junction(c,FLAP,np.linspace(-89.10,89.10,61),lambda x:flapq(x,o),M[0])
    ops=[]
    for x in (-88.05,88.05):
        z=lip(x,0.)
        ops.append(solid_xy(rounded(x-1.39,x+1.39,67.92,70.61,.34),flat(z+5.17),flat(z+7.76)))
    merge(c,STOPS,ops,M[3])
    x=-84.7 if o else 79.55;z=lip(x,0.)+.21
    merge(c,SLIDE,[solid_xy(rounded(x-4.85,x+4.85,67.17,71.2,1.17),flat(z+a),flat(z+b))
                  for a,b in ((4.19,5.25),(7.75,8.95))]+[
                  solid_xy(rounded(x-1.45,x+1.45,70.01,71.74,.50),flat(z+5.10),flat(z+7.89))],M[1])
    u=rounded(x-3.15,x+3.15,71.85,88.26,2.62)
    V,F=sweep([(A,B,z+7.62+.12*(B-71.85)) for A,B in u],.86,14,True)
    mesh(c,PULL,V,F,M[3],smooth=True)

def curves(c,n,m,P):
    return merge(c,n,[sweep(q,r,10) for q,r in P],m,smooth=True)
def seam_work(c,P,o,M):
    Q=[(x,y,front(x,y,o)-.15) for x,y in P]
    V,F=sweep(Q,.773,14)
    mesh(c,SEAM,V,F,M[0],smooth=True)
    L=np.asarray(P);S=np.linalg.norm(np.diff(L,axis=0),axis=1)
    A=np.r_[0.,np.cumsum(S)];ops=[]
    for t in np.linspace(1.5,A[-1]-1.5,116):
        j=min(len(S)-1,max(0,int(np.searchsorted(A,t)-1)));v=L[j];d=(L[j+1]-v)/S[j]
        q=.956*(v+(t-A[j])*d)
        w=[]
        for u in (-1.,-.33,.33,1.):
            x,y=q+1.04*u*d;w.append((float(x),float(y),front(x,y,o)+.06+.21*(1.-u*u)))
        ops.append((w,.139))
    for x in (-100.53,100.53):
        for j in np.linspace(-8.,8.,9):
            d=1. if x<0 else -1.
            w=[(x+d*k,j,low(x,j)-.54-.20*math.sin(k*math.pi/4.4)) for k in (0.,1.45,2.94,4.40)]
            ops.append((w,.154))
    curves(c,STITCH,M[2],ops)
    o=[]
    for s in (-1.,1.):
        B=rounded(*sorted((s*87.,s*103.)), -9.86,9.86,3.80)
        o.append(solid_xy(B,lambda x,y:low(x,y)-1.27,lambda x,y:low(x,y)-.24))
    merge(c,ANCHOR,o,M[1])
def beltpos(s):
    A=np.array((98.75,2.23));B=np.array((206.65,4.59))
    C=np.array((205.35,-178.80));D=np.array((18.57,-178.80))
    r=[]
    for t in np.linspace(0.,1.,103):
        w=1.-t
        q=w**3*A+3.*w*w*t*B+3.*w*t*t*C+t**3*D
        r.append((s*q[0],q[1]))
    return np.asarray(r)
def waistband(c,n,P,m):
    N=len(P);V=[];F=[];UV=[]
    # Continuous woven section; no flat cards pretending to be belt or side.
    Q=rounded(-9.19,9.19,-.584,.584,.383)
    D=normals(P);K=len(Q)
    A=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    for (x,z),(u,w) in zip(P,D,strict=True):
        q=1.-.214*ease((31.+x)/8.20) if n==BELT[0] else 1.
        fit=1.42*ease((27.5-x)/9.4) if n==BELT[1] else 0.
        V.extend((float(x+u*b),float(q*y),float(z+w*b+fit)) for y,b in Q)
    for j in range(N-1):
        for i in range(K):
            k=(i+1)%K
            f=(j*K+i,j*K+k,(j+1)*K+k,(j+1)*K+i);F.append(f)
            UV.append(((A[j]/116.,.5+V[f[0]][1]/33.),(A[j]/116.,.5+V[f[1]][1]/33.),
                       (A[j+1]/116.,.5+V[f[2]][1]/33.),(A[j+1]/116.,.5+V[f[3]][1]/33.)))
    for j in (0,N-1):
        a=len(V);x,z=P[j];V.append((float(x),0.,float(z)))
        for i in range(K):
            f=(a,j*K+i,j*K+(i+1)%K);F.append(f);UV.extend(faces_to_uv(V,[f]))
    return mesh(c,n,V,F,m,UV,smooth=True)
def locktube(c,n,xs,shapes,m):
    V=[];F=[];M=36
    for x,(yb,zb,r) in zip(xs,shapes,strict=True):
        V.extend((x,y,LOCKZ+z) for y,z in rounded(-yb,yb,-zb,zb,r))
    for j in range(len(xs)):
        k=(j+1)%len(xs)
        for i in range(M):F.append((j*M+i,j*M+(i+1)%M,k*M+(i+1)%M,k*M+i))
    return mesh(c,n,V,F,m,smooth=True)
def filleted(Q,r):
    P=np.asarray(Q);V=[]
    for a,b,c in zip(np.roll(P,1,axis=0),P,np.roll(P,-1,axis=0)):
        k=b+r*nrm(a-b);w=b+r*nrm(c-b)
        V.extend(tuple((1.-t)**2*k+2.*(1.-t)*t*b+t*t*w) for t in np.linspace(0.,1.,5))
    return V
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
def locking(c,M):
    for j,s in enumerate((-1.,1.)):waistband(c,BELT[j],beltpos(s),M[1])
    locktube(c,LOCK[0],(-23.30,-22.50,4.75,5.28,5.28,1.54,.57,-1.91,-23.30),
             ((9.25,3.18,.94),(9.78,3.55,1.18),(9.78,3.55,1.18),(9.32,3.20,.99),
              (5.91,1.74,.64),(5.91,1.74,.64),(5.99,1.74,.64),(7.57,1.74,.64),(7.57,1.74,.64)),M[1])
    locktube(c,KEEP,(34.2,34.75,42.65,43.3,43.3,34.2),
             ((10.25,2.93,.96),(10.60,3.15,1.11),(10.60,3.15,1.11),(10.25,2.93,.96),
              (9.65,1.46,.67),(9.65,1.46,.67)),M[1])
    P=filleted([(-11.6,-5.09),(-9.71,-6.49),(-4.17,-6.89),(2.,-5.28),
       (11.96,-5.28),(14.15,-8.95),(23.85,-8.95),(23.85,8.95),(14.15,8.95),
       (11.96,5.28),(2.,5.28),(-4.17,6.89),(-9.71,6.49),(-11.6,5.09),
       (-10.63,3.10),(15.02,2.92),(15.02,-2.92),(-10.63,-3.10)],.42)
    prism(c,LOCK[1],P,LOCKZ-1.16,LOCKZ+1.16,M[1])
    bb(c,TONGUE,(25.,48.60),(-8.38,8.38),(LOCKZ+.66,LOCKZ+1.36),2.42,M[0])
def product(c,M,o=0.):
    P=perimeter();Q=sides()
    plate(c,BACK,P,low,lambda x,y:low(x,y)+1.09,M[2])
    plate(c,FACE,P,lambda x,y:front(x,y,o)-1.24,lambda x,y:front(x,y,o),M[0])
    bellows(c,Q,o,M[0]);seam_work(c,Q,o,M);ziprail(c,M,o);locking(c,M)

def pbr(N,k):
    rng=np.random.default_rng(428769+61661*k)
    X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(rng,7,N);b=lattice(rng,26,N);c=lattice(rng,109,N);d=lattice(rng,243,N)
    U=X+Y*.0822
    W=np.maximum(0.,np.cos(math.tau*(89.*U+.068*b+.04*c)))**6.
    V=np.maximum(0.,np.cos(math.tau*(97.*Y+.125*b+.027*d)))**8.
    W*=.45+.55*np.cos(math.tau*(48.*Y+.025*a))**2
    V*=.62+.38*np.cos(math.tau*(44.*U+.025*b))**2
    C=((.206,.309,.276),(.246,.207,.171),(.617,.541,.402),(.624,.383,.226))[k]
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
            f=Path(p)/("H297_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H297 Bay Linen "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.529
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m


def materials(out):
    A=mapped(out,"H297 Bay matte juniper ripstop and body",.834,(.206,.309,.276),0)
    B=mapped(out,"H297 bark elastic web and slim graphite lock",.75,(.246,.207,.171),1)
    C=mapped(out,"H297 oat contact twill and fabric zipper tape",.896,(.617,.541,.402),2)
    D=mapped(out,"H297 warm understated bronze coil and fold eye",.594,(.624,.383,.226),3)
    D.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.28
    return A,B,C,D

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H297 Bay Linen • original under-clothing passport belt",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original low under-clothing waist pouch with a real document envelope, individual opposing zipper teeth and open low receiver. No travel safety, load, RFID or waterproof claims. Photography-only document and cloth are not exported."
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
    a=ray(n,p,d,L)
    if a is None:raise ValueError("missing actual surface "+n+" "+str(p))
    return a
def between(v,a,b,n):
    if not a<=v<=b:raise ValueError(f"{n}: {v:.6f} outside {a:.6f}–{b:.6f}")
def closedproof(W,ray):
    pre=[]
    # Real opposing interior skins of the sewn low document cavity. This
    # uses actual rays in meters converted to canonical authored mm.
    for x in np.linspace(-62.5,62.5,11):
        for y in np.linspace(-44.,44.,9):
            a=hit(ray,BACK,(x,y,5.56),(0.,0.,-1.),8.)[2]
            b=hit(ray,FACE,(x,y,5.56),(0.,0.,1.),8.)[2]
            between(a,2.6,3.70,"body liner floor")
            between(b,8.28,10.18,"front liner ceiling")
            if not (a+.55 <4.37<7.14 < b-.71):raise ValueError("125x88 travel document envelope is obstructed")
            pre.append(b-a)
    for x in (-100.4,-73.,-45.,-19.,0.,19.,45.,73.,100.4):
        p=hit(ray,GUSSET,(x,-53.,6.17),(0.,-1.,0.),16.)
        between(p[1],-67.,-55.0,"continuous sewn bottom retention per actual ray")
    for s in (-1.,1.):
        for y in (-40.,-18.,0.,18.,42.):
            p=hit(ray,GUSSET,(s*95.,y,6.05),(s,0.,0.),16.)
            between(s*p[0],102.2,106.1,"real bellows side retention")
    for i,j in ((0,0),(0,17),(0,31),(0,46),(0,59),(1,0),(1,14),(1,32),(1,47),(1,59)):
        x=-85.15+j*2.864+i*1.432
        z=lip(x,0.)+(6.47 if i else 6.442)
        a=hit(ray,TEETH[i],(x,73.,z),(0.,-1.,0.),8.)
        between(a[1],69.70,70.21,"physical interlocking tooth head")
        if ray(TEETH[1-i],(x,73.,z),(0.,-1.,0.),8.) is not None:
            raise ValueError("teeth must be tangentially staggered and not occupy each other's X station")
    for s,n in zip((-1.,1.),BELT,strict=True):
        for i in (1,17,31,48,68,82,99):
            P=beltpos(s);x,z=P[i]
            a=hit(ray,n,(x,13.,z),(0.,-1.,0.),8.)[1]
            b=hit(ray,n,(x,-13.,z),(0.,1.,0.),8.)[1]
            between(a-b,18.02,18.42,"actual soft band width")
    # Solid, G0 latch is distinct from the receiver's genuine low through bore.
    for y in (-4.91,0.,4.91):
        for dz in (-.92,0.,.92):
            if ray(LOCK[0],(8.,y,LOCKZ+dz),(-1.,0.,0.),35.) is not None:
                raise ValueError("receiver center is not open through the real chamber")
    for y in (-4.81,4.81):
        p=hit(ray,LOCK[1],(-14.,y,LOCKZ),(1.,0.,0.),8.)
        between(p[0],-11.60,-9.5,"two real captured prong tips")
        at=hit(ray,LOCK[0],(p[0]+1.,y,LOCKZ),(0.,0.,1.),5.)[2]
        seat=hit(ray,LOCK[1],(p[0]+1.,y,LOCKZ),(0.,0.,1.),4.)[2]
        between(at-seat,.56,.61,"prong-to-chamber low height clearance")
    if ray(LOCK[1],(-14.,0.,LOCKZ),(1.,0.,0.),23.) is not None:raise ValueError("fork middle must remain physically open")
    throat=hit(ray,LOCK[0],(3.5,0.,LOCKZ),(0.,1.,0.),9.)[1]
    bulge=hit(ray,LOCK[1],(-4.18,9.5,LOCKZ),(0.,-1.,0.),8.)[1]
    bore=hit(ray,LOCK[0],(-4.18,0.,LOCKZ),(0.,1.,0.),9.)[1]
    between(bulge-throat,.84,1.1,"actual hook shoulder behind a narrower throat")
    between(bore-bulge,.57,.86,"retention is without intersection inside receiver")
    fit=hit(ray,BELT[0],(-19.83,12.,LOCKZ),(0.,-1.,0.),9.)[1]
    mouth=hit(ray,LOCK[0],(-19.83,0.,LOCKZ),(0.,1.,0.),9.)[1]
    between(mouth-fit,.20,.47,"left elastic strap neck inside actual open hardware")
    for x in (36.94,40.2):
        a=hit(ray,KEEP,(x,0.,LOCKZ+1.41),(0.,0.,1.),5.)[2]
        b=hit(ray,TONGUE,(x,0.,LOCKZ+1.41),(0.,0.,-1.),5.)[2]
        between(a-b,.09,.12,"sewn woven tail in physical open guide")
    A=np.concatenate((W[FACE],W[BACK],W[FLAP],W[GUSSET],W[PULL]))
    between(float(np.ptp(A[:,2])),9.87,13.92,"under-clothing shell profile, excluding soft waist loop")
    return {"document_profile_mm":[125.,88.,2.77],"measured_inner_gap_mm":[round(min(pre),4),round(max(pre),4)],
            "sealed_bottom_side_probes":19,"real_alternating_zipper_teeth":TEETHN*2,"actual_belt_width_witnesses":14,
            "load_free_lock_chamber_rays":9,"allowable_load_or_protection_claims":False}
def openproof(O,ray):
    # The photograph is geometrically legible because the SAME upper shell
    # billows, not because the camera removes part of the product.
    P=(BACK,FACE,GUSSET,*ZT,*TEETH,STOPS,SLIDE,FLAP)
    for x in np.linspace(-61.7,61.7,9):
        for z in (9.64,10.51,11.50,12.47):
            for n in P:
                if ray(n,(x,82.4,z),(0.,-.9952,-.0978),30.) is not None:
                    raise ValueError(f"real opened document insertion blocked by {n} at {x:.2f},{z:.2f}")
    for x in (-49.3,-21.7,0.,16.5,43.8):
        p=hit(ray,FACE,(x,60.,12.),(0.,0.,1.),28.)[2]
        between(p,20.3,28.9,"real widened front mouth above inserted document")
    for i in (0,1):
        x=-85.15+35*2.864+i*1.432
        z=lip(x,0.)+(6.46 if i==0 else 7.07+opening(x,67.,OPEN))
        hit(ray,TEETH[i],(x,73.,z),(0.,-1.,0.),7.)
    return (36,5,2)
def verify(label):
    O={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if set(O)!=set(NAMES) or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in bpy.context.scene.objects):
        raise ValueError("exact asset-only 20-part names; no stage or documents")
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
    return {"format":label,"editable_parts":S,"real_document_pouch_and_belt":closedproof(W,lambda n,p,d,L:cast(O[n],p,d,L)),"passed":True}

def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H297 Bay Linen")]
        if len(I)!=8 or any(not q.packed_file for q in I):raise ValueError("eight internally packed PBR images")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=8 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("eight embedded images and actual asset-only meshes")
    print("H297 QA "+json.dumps(R),flush=True)

CAM={
 "hero":((.382,-.575,.377),(-.008,.045,.069),.438,.783),
 "body":((.291,-.586,.340),(-.012,.011,.132),.497,.802),
 "load":((.219,-.490,.367),(-.006,.008,.110),.367,.794),
 "mouth":((.086,-.373,.331),(.006,-.014,.127),.238,.709),
 "zip":((-.106,-.232,.280),(.055,-.004,.139),.152,.704),
 "waistband":((-.355,.519,.357),(-.017,.112,.086),.420,.753),
 "lock":((-.083,.466,.203),(.009,.179,.069),.125,.711),
 "profile":((.088,-.300,.334),(-.003,-.003,.092),.323,.754)}
def tr(x,y,z):return Matrix.Translation(Vector((x*.001,y*.001,z*.001)))
def ground():
    return tr(0.,0.,65.5+max(crease(i/12.) for i in range(13)))@Matrix.Rotation(math.pi/2.,4,"X")
def cloth_card(c,n,P,f,g,m):
    V,F=solid_xy(P,f,g);return mesh(c,n,V,F,m)
def pose(sc,view):
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    A=ground()
    if view in ("load","mouth"):
        c=collection("Photo only duplicated real pliable assembly in open unload stance",sc.collection)
        M=(O[FACE].data.materials[0],O[LOCK[0]].data.materials[0],O[BACK].data.materials[0],O[TEETH[0]].data.materials[0])
        for o in O.values():o.hide_render=True
        product(c,M,OPEN)
        bpy.context.view_layer.update()
        Q={o.name.split(".")[0]:o for o in sc.objects if o.type=="MESH" and not o.hide_render}
        if set(Q)!=set(NAMES):raise ValueError("photo-only real open assembly unexpectedly incomplete")
        openproof(Q,lambda n,p,d,L:cast(Q[n],p,d,L))
    if view=="zip":
        # A separate fabrication detail peels the cover aside visually only.
        # The hero and all delivery files preserve the closed cover geometry.
        O[FLAP].hide_render=True
    for o in sc.objects:
        if o.type=="MESH" and not o.hide_render:o.matrix_world=A@o.matrix_world
def photo(c,v):
    f=mat("Photo only dark honey corkcloth floor",.915,(.152,.110,.079))[0]
    w=mat("Photo only dusty cocoa studio bench wall",.934,(.211,.160,.125))[0]
    bb(c,"Photo only warmly muted floor",(-1620.,1620.),(-1570.,1570.),(-19.,-.101),33.,f)
    bb(c,"Photo only restrained warm wall",(-1520.,1520.),(585.,607.),(-.24,1110.),16.,w)
    A=ground()
    if v=="body":
        a=mat("Photo only deep warm pepper waist fabric",.895,(.109,.086,.075))[0]
        b=mat("Photo only folded muted red travel overshirt",.918,(.271,.118,.079))[0]
        k=mat("Photo only upper ochre hem binding",.856,(.331,.190,.122))[0]
        P=rounded(-139.,139.,-63.62,242.,28.4)
        z=lambda x,y:-15.12-.00196*x*x+.005*y
        O=[cloth_card(c,"Photo only neutral inner body / garment form",P,z,lambda x,y:z(x,y)+2.86,a)]
        P=rounded(36.,158.,-63.25,197.,17.25)
        h=lambda x,y:18.8+5.15*math.sin((y+64.)/61.)+.023*(x-36.)
        O.append(cloth_card(c,"Photo only folded outer overshirt covering right portion",P,h,lambda x,y:h(x,y)+1.49,b))
        P=rounded(37.68,42.21,-56.,174.07,1.79)
        O.append(cloth_card(c,"Photo only subtle fold hem",P,lambda x,y:h(x,y)+1.41,lambda x,y:h(x,y)+2.17,k))
        for o in O:o.matrix_world=A@o.matrix_world
    if v in ("load","mouth"):
        a=mat("Photo only neutral ochre passport-size gauge",.816,(.524,.364,.209))[0]
        b=mat("Photo only quiet ivory paper leaves",.917,(.735,.653,.494))[0]
        k=mat("Photo only thin two-tone blank band",.925,(.300,.177,.110))[0]
        d=18.65 if v=="load" else 32.08
        P=rounded(-62.50,62.50,d,d+88.,3.03)
        z=lambda x,y:9.64+.098*(y-82.4)
        O=[cloth_card(c,"Photo only anonymous no-data 125 by 88 mm document gauge",P,lambda x,y:z(x,y)+2.45,lambda x,y:z(x,y)+2.77,a)]
        O.append(cloth_card(c,"Photo only neutral closed cloth document back",P,z,lambda x,y:z(x,y)+.415,a))
        P=rounded(-61.88,61.88,d+.49,d+87.65,2.81)
        O.append(cloth_card(c,"Photo only paper edges of neutral anonymous document",P,lambda x,y:z(x,y)+.415,lambda x,y:z(x,y)+2.45,b))
        P=rounded(-58.70,58.70,d+75.41,d+82.28,1.62)
        O.append(cloth_card(c,"Photo only distinctive decorative band with no text",P,lambda x,y:z(x,y)+2.745,lambda x,y:z(x,y)+2.924,k))
        for o in O:o.matrix_world=A@o.matrix_world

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
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-.90
    sc.world=bpy.data.worlds.new("Photo only warm low outfitting bench ambient")
    sc.world.use_nodes=True;q=sc.world.node_tree.nodes["Background"]
    q.inputs["Color"].default_value=(.531,.508,.457,1.);q.inputs["Strength"].default_value=.347
    for n,P,w,W,H,c,K in (
        ("warm window over the woven face",(-.302,-.315,.481),88.6,.313,.323,(1.,.904,.775),(-.013,-.024,.084)),
        ("narrow shaping light into the envelope",(.390,-.255,.277),32.4,.106,.172,(1.,.932,.826),(.048,-.019,.114)),
        ("soft rear light on belt receiver",(.050,.439,.357),60.4,.248,.233,(.828,.903,1.),(.018,.135,.093)),
        ("controlled cloth side fill",(-.251,.172,.166),12.0,.194,.172,(.954,.916,.823),(-.013,.126,.082))):
        bpy.ops.object.light_add(type="AREA",location=P);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=W;o.data.size_y=H;o.data.color=c;aim(o,K)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
