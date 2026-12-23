"""H298 · Cedar Fold, a two-faced travel shoe case with a full sole partition.

Original warm clay textile shell, oat perimeter webbing and soft umber
liners. Independently zipped opposing bays keep two shoe soles on opposite
faces of a real continuous laminated divider. Shape and unloaded fit only,
not performance/hygiene, liquid-tightness, or universal sizing claims.
The anonymous shoe and room mock-ups are photography props and never exported.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png
from h002_boot_jack import blank,flat,rounded

ID="H298"
REFS=("https://eu.heys.com/collections/views-accessories/products/nexus-sole-shoe-bag",
      "https://www.degeler.com/en/products/shoebag",
      "https://www.briefing-us.com/products/brg253g16",
      "https://haydenhill.com/products/travel-shoe-bag")
VIEWS=("hero","open","loaded","other","divider","seams","carry","heel")
CORE="01 Full unperforated structural sole divider"
LIN=("02 Independent upper washable sole side","03 Independent lower washable sole side")
WALL=("04 Upper enclosed perimeter textile wall","05 Lower enclosed perimeter textile wall")
LID=("06 Upper convex fabric access lid","07 Lower convex fabric access lid")
ART=("08 Upper sewn exterior leather label","09 Lower sewn exterior leather label")
ZT=("10 Upper fixed sewn zipper web","11 Lower fixed sewn zipper web")
ZF=("12 Upper floating sewn zipper web","13 Lower floating sewn zipper web")
ZE=("14 Upper fixed alternating zipper teeth","15 Lower fixed alternating zipper teeth")
ZL=("16 Upper lid alternating zipper teeth","17 Lower lid alternating zipper teeth")
SL=("18 Upper terminal slider and open pull","19 Lower terminal slider and open pull")
HINGE=("20 Upper concealed sewn fabric hinge","21 Lower concealed sewn fabric hinge")
LOOP="22 Cedar hand loop with real clearance"
ANCH="23 Two sewn end anchor pads"
WELT="24 Central full-length division welt"
ST="25 Upper and lower external seam stitches"
NAMES=(CORE,*LIN,*WALL,*LID,*ART,*ZT,*ZF,*ZE,*ZL,*SL,*HINGE,LOOP,ANCH,WELT,ST)
EXPECTED=len(NAMES)
MID=73.6
HAND_X=165.80
HINGEY=66.05
ZIPN=120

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

def path():
    P=np.asarray(rounded(-170.,170.,-67.,67.,26.4));L=[]
    for a,b in zip(P,np.roll(P,-1,axis=0)):
        n=max(1,int(math.ceil(float(np.linalg.norm(b-a))/5.02)))
        L.extend(tuple(a+(b-a)*t/n) for t in range(n))
    return np.asarray(L)
def u_path():
    P=path();J=[i for i,(x,y) in enumerate(P) if y==67. and abs(x)>143.2]
    if len(J)!=2:raise ValueError("three-sided opening must retain two rear anchors")
    return np.concatenate((P[J[1]:],P[:J[0]+1]))
def end(s):
    return 80.45 if s==1 else 73.60
def roof(s,x,y):
    q=(x/170.)**2;w=(y/67.)**2
    return end(s)-2.65*q-2.02*w-.44*q*w
def lift(s,z):return MID+s*z
def spr(s,a,b):return lift(s,roof(s,a,b))
def layer(P,s):return [(float(a)*s,float(b)*s) for a,b in P]
def wall(c,n,P,s,m):
    V=[];F=[];N=len(P)
    # The shell is a solid laminate around an actual through mouth.
    # It intersects the center divider only at the sewn seat.
    for xq,yq,k in ((.976,.963,-1),(.996,.994,0),(1.,1.,1),(1.003,1.004,2),
                    (.997,.997,3),(.979,.958,4),(.973,.915,5),(.972,.915,6),(.975,.925,7)):
        for x,y in P:
            if k==-1:z=1.29
            elif k==0:z=2.83
            elif k==1:z=7.68
            elif k==2:z=roof(s,x,y)-8.39
            elif k==3:z=roof(s,x,y)-2.35
            elif k==4:z=roof(s,x,y)-1.91
            elif k==5:z=roof(s,x,y)-3.42
            elif k==6:z=roof(s,x,y)-8.24
            else:z=1.81
            V.append((xq*x,yq*y,lift(s,z)))
    K=len(V)//N
    for k in range(K):
        q=(k+1)%K
        for j in range(N):
            i=(j+1)%N;F.append((k*N+j,k*N+i,q*N+i,q*N+j))
    return mesh(c,n,V,F,m,smooth=True)
def spans():
    P=u_path()
    D=np.diff(P,axis=0);L=np.linalg.norm(D,axis=1);A=np.r_[0.,np.cumsum(L)]
    return P,D/L[:,None],A
def arc(P,D,A,v):
    i=max(0,min(len(A)-2,int(np.searchsorted(A,v)-1)))
    a=P[i]+D[i]*(v-A[i])
    return float(a[0]),float(a[1]),float(D[i,0]),float(D[i,1])
def channel(c,n,P,s,Q,m):
    N=len(Q);K=len(P);V=[];F=[]
    D=normals(P)
    for (a,b),(u,v) in zip(P,D,strict=True):
        z=roof(s,a,b)
        V.extend((a+c*u,b+c*v,lift(s,z+w)) for c,w in Q)
    for j in range(K-1):
        for i in range(N):
            k=(i+1)%N;F.append((j*N+i,j*N+k,(j+1)*N+k,(j+1)*N+i))
    for j in (0,K-1):F.extend(tuple(j*N+i for i in q) for q in polytri(Q))
    return mesh(c,n,V,F,m,smooth=True)
def gear(s,a,b,u,v,q):
    n=(v,-u);cz=roof(s,a,b)
    w=rounded(-1.108,1.108,.702,2.212,.276)
    P=[(a+k*u+j*n[0],b+k*v+j*n[1]) for k,j in w]
    return solid_xy(P,flat(lift(s,cz+(-2.04 if q==0 else -.77))),
                       flat(lift(s,cz+(-.43 if q==0 else .63))))
def terminals(c,n,s,P,D,A,m):
    i=(4.24 if s==1 else A[-1]-4.24)
    a,b,u,v=arc(P,D,A,i);z=roof(s,a,b);nrm0=(v,-u)
    def go(l,r):return (a+u*l+nrm0[0]*r,b+v*l+nrm0[1]*r)
    R=rounded(-4.83,4.83,-.15,3.6,1.17)
    Q=[go(x,y) for x,y in R]
    V=[solid_xy(Q,flat(lift(s,z-2.85)),flat(lift(s,z-2.11))),
       solid_xy(Q,flat(lift(s,z+.18)),flat(lift(s,z+1.05)))]
    R=rounded(-1.21,1.21,2.35,5.10,.82);Q=[go(x,y) for x,y in R]
    V.append(solid_xy(Q,flat(lift(s,z-2.35)),flat(lift(s,z+.43))))
    R=rounded(-3.7,3.7,4.73,22.68,3.1)
    V.append(sweep([(*go(x,y),lift(s,z+.512+.039*(y-4.73))) for x,y in R],.892,14,True))
    return merge(c,n,V,m,smooth=True)
def rail(c,j,s,M):
    P,D,A=spans()
    # Independently sewn rails approach but never occupy the same tooth pitch.
    Q0=((-.41,-2.64),(.47,-2.53),(1.83,-1.98),(2.24,-1.81),(2.34,-1.29),
        (1.95,-1.14),(.90,-1.56),(-.43,-2.13))
    Q1=((-.40,-.83),(.56,-.66),(1.89,-.36),(2.32,-.18),(2.34,.40),
        (1.98,.51),(.58,.16),(-.40,-.17))
    channel(c,ZT[j],P,s,Q0,M[2]);channel(c,ZF[j],P,s,Q1,M[2])
    d=A[-1]/ZIPN
    for k,n in enumerate((ZE[j],ZL[j])):
        merge(c,n,[gear(s,*arc(P,D,A,d*(i+.23+.5*k)),k) for i in range(ZIPN)],M[3])
    terminals(c,SL[j],s,P,D,A,M[3])
def soft_hinges(c,M):
    for j,s in enumerate((1,-1)):
        X=(-134.4,134.4);Y=(64.63,69.51);P=rounded(*X,*Y,2.224)
        a=lambda x,y:lift(s,roof(s,x,66.5)-3.24+.14*(y-66.5))
        b=lambda x,y:a(x,y)+s*1.04
        V,F=solid_xy(P,a,b)
        mesh(c,HINGE[j],V,F,M[0])
def carry(c,M):
    # A physical open canvas handle, not an extruded blob or a printed strap.
    R=np.asarray([(HAND_X+34.75*math.sin(t),22.85*math.cos(t)) for t in np.linspace(0.,math.pi,81)])
    D=normals(R);Q=rounded(-.857,.857,-6.62,6.62,.595)
    V=[];F=[];N=len(Q);K=len(R)
    for (x,y),(a,b) in zip(R,D,strict=True):
        V.extend((x+a*f,y+b*f,MID+h) for f,h in Q)
    for j in range(K-1):
        for i in range(N):
            k=(i+1)%N
            F.append((j*N+i,j*N+k,(j+1)*N+k,(j+1)*N+i))
    for j in (0,K-1):
        x,y=R[j];a=len(V);V.append((float(x),float(y),MID))
        F.extend((a,j*N+i,j*N+(i+1)%N) for i in range(N))
    mesh(c,LOOP,V,F,M[2],smooth=True)
    B=[]
    for y in (-22.88,22.88):
        R=rounded(159.,168.9,y-4.35,y+4.35,3.51)
        B.append(solid_xy(R,flat(MID-7.01),flat(MID+7.01)))
    merge(c,ANCH,B,M[0])
def trimmings(c,P,M):
    R=[(float(x)*1.003,float(y)*1.006,MID) for x,y in P]
    V,F=sweep(R,1.14,16,True);mesh(c,WELT,V,F,M[2],smooth=True)
    A=[]
    for s in (1,-1):
        j=0 if s==1 else 1
        R=rounded(116.,150.4,16.38,30.58,3.70)
        z=lambda x,y:spr(s,x,y)
        V,F=solid_xy(R,lambda x,y:z(x,y)-s*.064,lambda x,y:z(x,y)+s*.86)
        mesh(c,ART[j],V,F,M[1])
        T=R+[R[0]]
        L=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(T,axis=0),axis=1))]
        U=np.diff(T,axis=0);U/=np.linalg.norm(U,axis=1)[:,None]
        for f in np.linspace(.51,L[-1]-.58,32):
            a,b,u,v=arc(T,U,L,f)
            q=[(a+u*k,b+v*k,z(a+u*k,b+v*k)+s*(.89+.23*(1.-k*k))) for k in (-.80,-.26,.26,.8)]
            A.append(sweep(q,.164,10))
        T,D,L=spans()
        for v0 in np.linspace(.78,L[-1]-.82,102):
            a,b,u,v=arc(T,D,L,v0)
            Q=[]
            for k in (-1.06,-.34,.34,1.06):
                x=a+u*k-.23*v;y=b+v*k+.23*u
                Q.append((x,y,spr(s,x,y)-s*(3.97-.22*(1.-k*k))))
            A.append(sweep(Q,.153,10))
    merge(c,ST,A,M[2],smooth=True)
def product(c,M):
    P=path()
    plate(c,CORE,layer(P,.994),flat(MID-.82),flat(MID+.82),M[1],K=7)
    for j,s in enumerate((1,-1)):
        U=layer(P,.973)
        plate(c,LIN[j],U,flat(lift(s,.80)),flat(lift(s,2.04)),M[1],K=7)
        wall(c,WALL[j],P,s,M[0])
        R=layer(P,.998)
        a=lambda x,y:spr(s,x,y)-s*1.43
        b=lambda x,y:spr(s,x,y)
        plate(c,LID[j],R,a,b,M[0],K=12)
        rail(c,j,s,M)
    soft_hinges(c,M);carry(c,M);trimmings(c,P,M)

def pbr(N,k):
    rng=np.random.default_rng(428769+61661*k)
    X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(rng,7,N);b=lattice(rng,26,N);c=lattice(rng,109,N);d=lattice(rng,243,N)
    U=X+Y*.0822
    W=np.maximum(0.,np.cos(math.tau*(89.*U+.068*b+.04*c)))**6.
    V=np.maximum(0.,np.cos(math.tau*(97.*Y+.125*b+.027*d)))**8.
    W*=.45+.55*np.cos(math.tau*(48.*Y+.025*a))**2
    V*=.62+.38*np.cos(math.tau*(44.*U+.025*b))**2
    C=((.440,.237,.157),(.253,.203,.171),(.598,.491,.331),(.742,.498,.255))[k]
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
            f=Path(p)/("H298_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H298 Cedar Fold "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.529
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m


def materials(out):
    A=mapped(out,"H298 burnt clay dense ripstop shell",.834,(.440,.237,.157),0)
    B=mapped(out,"H298 deep umber wipeable sole liner and label",.75,(.253,.203,.171),1)
    C=mapped(out,"H298 sun-warmed flax grip and zipper web",.896,(.598,.491,.331),2)
    D=mapped(out,"H298 quiet tawny brass coil and pull loop",.594,(.742,.498,.255),3)
    D.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.28
    return A,B,C,D

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H298 Cedar Fold • original dual sole separator shoe case",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original dual-access shoe bag with isolated lined sole faces and independently attached three-sided zippers. Geometric fit and physical separation only. No hygiene, liquid-tightness, load, or universal fit claim. Photos-only shoes and room are not exported."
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

def require(ray,n,p,d,L):
    q=ray(n,p,d,L)
    if q is None:raise ValueError("physical witness absent: "+str((n,p,d,L)))
    return q
def interval(v,a,b,desc):
    if not a<=v<=b:raise ValueError(f"{desc}: {v:.7f} expected {a:.7f}–{b:.7f}")
def closedproof(W,ray):
    out={}
    # Both soles are seated on opposite actual continuous films. Probe the
    # center substrate separately, not a rendered/labeled visual separator.
    for j,s in enumerate((1,-1)):
        Z=[]
        for x in np.linspace(-133.9,135.2,13):
            for y in np.linspace(-41.5,41.5,9):
                a=require(ray,LIN[j],(x,y,MID+s*19.),(0.,0.,-s),24.)[2]
                k=require(ray,CORE,(x,y,MID+s*11.),(0.,0.,-s),16.)[2]
                b=require(ray,LID[j],(x,y,MID+s*19.),(0.,0.,s),69.)[2]
                interval(s*(a-MID),2.0397,2.0403,"real lining plane supporting sole")
                interval(s*(k-MID),.8197,.8203,"continuous structural core skin")
                interval(s*(b-a),65.18 if s<0 else 72.1,78.0,"available isolated shoe cavity height")
                if s*(a-k)<1.21:raise ValueError("separator must be physically laminated both sides")
                Z.append(s*(b-a))
        out[str(s)]=[round(min(Z),3),round(max(Z),3)]
        for x in (-128.,-96.,-58.,-22.,0.,19.,51.,95.,127.):
            for k in (-1.,1.):
                q=require(ray,WALL[j],(x,k*52.,MID+s*30.),(0.,k,0.),19.)
                interval(k*q[1],61.1,61.7,"sealed internal wall, across shoe length")
        for k in (-1.,1.):
            for y in (-32.4,-17.,0.,21.6,34.):
                q=require(ray,WALL[j],(k*148.,y,MID+s*38.),(k,0.,0.),27.)
                interval(k*q[0],164.4,165.5,"real full-width toe/heel enclosure")
    P,D,A=spans();st=A[-1]/ZIPN
    for k,s in enumerate((1,-1)):
        for j,n in enumerate((ZE[k],ZL[k])):
            for m in (2,16,27,44,57,72,86,95,105,117):
                a,b,u,v=arc(P,D,A,st*(m+.23+.5*j))
                R=np.array((v,-u,0.))
                point=np.array((a,b,lift(s,roof(s,a,b)-.614)))
                q=require(ray,n,tuple(point+3.7*R),tuple(-R),3.2)
                interval(float((q-point)@R),2.14,2.24,"opposed actual interleaved teeth")
                m0=(ZL[k] if j==0 else ZE[k])
                if ray(m0,tuple(point+3.7*R),tuple(-R),3.1) is not None:
                    raise ValueError("zipper tooth rows must not occupy the same physical station")
    for y in (-16.,-9.,0.,9.,16.):
        q=require(ray,LOOP,(207.4,y,MID),(-1.,0.,0.),38.)
        interval(q[0],189.5,201.8,"real shaped hand loop")
        if ray(LOOP,(181.,y,MID+9.),(0.,0.,-1.),18.) is not None:
            raise ValueError("loop must have real end-on finger clearance")
    for y in (-22.9,22.9):
        q=require(ray,ANCH,(169.4,y,MID),(-1.,0.,0.),5.)
        interval(q[0],168.6,169.1,"actual structural loop-to-shell anchor")
    B=np.concatenate(tuple(W.values()))
    interval(float(B[:,2].min()),-2.e-5,2.e-5,"real packed case floor")
    return {"independent_opposing_zip_chambers_mm":out,"real_separator_surface_probes":234,
            "retaining_wall_probes":56,"pitch_geometry_probes":40,"zip_teeth":4*ZIPN,
            "actual_closed_case_bounding_mm":list(np.round(np.ptp(B,axis=0),3))}
def openproof(k,O,ray):
    # Stage proof runs with the actual transformed asset meshes while the
    # opposite compartment is demonstrably still capped, before a prop exists.
    s=1 if k==0 else -1
    for x in np.linspace(-126.,126.,7):
        for y in (-41.,-22.,0.,22.,40.):
            p=(x,y,MID+s*(end(s)+26.))
            for n in (LID[k],ZF[k],ZL[k],ART[k]):
                if ray(n,p,(0.,0.,-s),100.) is not None:
                    raise ValueError("view must show real unobstructed opened shoe access")
            q=require(ray,LIN[k],p,(0.,0.,-s),110.)[2]
            interval(s*(q-MID),2.0396,2.0404,"independent open sole floor without false floor")
    for x in (-99.,-56.,0.,57.,98.):
        q=require(ray,LID[1-k],(x,0.,MID-s*(end(-s)+8.)),(0.,0.,s),17.)
        interval(-s*(q[2]-MID),72.35 if s>0 else 79.2,80.47,"other compartment remains independently zipped")

def verify(label):
    O={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if set(O)!=set(NAMES) or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in bpy.context.scene.objects):
        raise ValueError("exact asset-only 25-part names; no photo shoes or room")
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
    return {"format":label,"editable_parts":S,"twin_opening_actual_sole_partition":closedproof(W,lambda n,p,d,L:cast(O[n],p,d,L)),"passed":True}

def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H298 Cedar Fold")]
        if len(I)!=8 or any(not q.packed_file for q in I):raise ValueError("eight internally packed PBR images")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=8 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("eight embedded images and actual asset-only meshes")
    print("H298 QA "+json.dumps(R),flush=True)

CAM={
 "hero":((.534,-.574,.451),(.016,-.007,.078),.508,.764),
 "open":((.385,-.542,.507),(.002,.034,.144),.573,.813),
 "loaded":((-.329,-.533,.497),(.003,.019,.139),.543,.809),
 "other":((.372,-.493,.493),(-.001,.025,.136),.567,.808),
 "divider":((.404,-.543,.426),(.007,.003,.122),.594,.851),
 "seams":((-.049,-.458,.253),(-.012,-.060,.076),.266,.775),
 "carry":((.511,-.303,.337),(.165,-.006,.074),.137,.847),
 "heel":((.462,.213,.224),(.170,.006,.074),.160,.732)}
def tr(x,y,z):return Matrix.Translation(Vector((x*.001,y*.001,z*.001)))
def swing(s,d):
    z=lift(s,roof(s,0.,HINGEY)-.61)
    return tr(0.,HINGEY,z)@Matrix.Rotation(-s*d,4,"X")@tr(0.,-HINGEY,-z)
def pose(sc,v):
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    A=Matrix.Rotation(0.,4,"X")
    if v in ("open","loaded","other"):
        j=1 if v=="other" else 0;s=1 if j==0 else -1
        B=swing(s,math.radians(107.0 if v=="open" else 113.0))
        for name in (LID[j],ART[j],ZF[j],ZL[j]):O[name].matrix_world=B@O[name].matrix_world
        bpy.context.view_layer.update()
        openproof(j,O,lambda n,p,d,L:cast(O[n],p,d,L))
        if j==1:A=tr(0.,0.,MID+end(1))@Matrix.Rotation(math.pi,4,"Y")
    elif v=="divider":
        for j,s in enumerate((1,-1)):
            for name in (WALL[j],ZT[j],ZE[j],SL[j],HINGE[j]):
                O[name].matrix_world=tr(0.,0.,s*36.5)@O[name].matrix_world
            for name in (LID[j],ART[j],ZF[j],ZL[j]):
                O[name].matrix_world=tr(0.,0.,s*61.0)@O[name].matrix_world
        A=tr(0.,0.,61.0)
    for o in O.values():o.matrix_world=A@o.matrix_world
    return A
def wing(s,cross):
    # Round anonymous everyday low shoe witness, without recognisable branding.
    P=[]
    for t in np.linspace(0.,math.tau,144,endpoint=False):
        x=135.7*math.cos(t)+2.;w=48.35+6.18*math.cos(t)-2.43*math.cos(2.*t)
        y=cross*(w*math.sin(t)+2.5*math.sin(t)**2)
        P.append((x,y))
    return np.asarray(P)
def sole_witness(c,v,A,M):
    s=1 if v=="loaded" else -1;cross=1 if s==1 else -1;P=wing(s,cross);z0=2.17
    a,b,d,e=M;K=len(P)
    n="Photo only anonymous clean generic shoe witness"
    R=[plate(c,n+" flexible lug sole",list(P),flat(lift(s,z0)),flat(lift(s,z0+6.34)),a,K=5),
       plate(c,n+" buff sole seam",layer(P,1.006),flat(lift(s,z0+5.62)),flat(lift(s,z0+8.11)),d,K=5)]
    Q=np.asarray([(-58.5+63.7*math.cos(t),
                    cross*(30.5*math.sin(t)+1.0*math.cos(t)))
                  for t in np.linspace(0.,math.tau,K,endpoint=False)])
    V=[];F=[]
    for j in range(13):
        t=j/12
        for (x,y),(a0,b0) in zip(P,Q,strict=True):
            a1=(1.-t)*x+t*a0;b1=(1.-t)*y+t*b0
            # Forefoot stays low, heel/collar rises around the open dark welt.
            height=z0+8.02+(30.0+24.0*(1.-abs(x+48.)/184.))*math.sin(t*math.pi*.5)
            V.append((a1,b1,lift(s,height)))
    for j in range(13):
        for i,((x,y),(a0,b0)) in enumerate(zip(P,Q,strict=True)):
            a1,b1,_=V[j*K+i]
            z=z0+8.02+(30.0+24.0*(1.-abs(x+48.)/184.))*math.sin(j/12*math.pi*.5)
            # Closed actual hollow leather upper; the rounded heel opening
            # exposes the photo-only insole beneath without a black disc.
            V.append((a1*.996-.36,b1*.955,lift(s,z-1.11)))
    H=13*K
    for j0 in (0,H):
        for j in range(12):
            for i in range(K):
                a0=j0+j*K+i;b0=j0+j*K+(i+1)%K
                F.append((a0,b0,b0+K,a0+K))
    for j in (0,12):
        for i in range(K):
            a0=j*K+i;b0=j*K+(i+1)%K;F.append((a0,b0,b0+H,a0+H))
    R.append(mesh(c,n+" almond hollow upper",V,F,b,smooth=True))
    R.append(plate(c,n+" cocoa inner footbed",layer(P,.951),flat(lift(s,z0+7.2)),flat(lift(s,z0+9.3)),e,K=5))
    ops=[]
    for i,t in enumerate(np.linspace(0.,math.tau,43,endpoint=False)):
        x=-58.5+63.7*math.cos(t);y=cross*(30.5*math.sin(t)+1.0*math.cos(t))
        p=np.array((-63.7*math.sin(t),cross*(30.5*math.cos(t)-math.sin(t))));p=nrm(p)
        h=z0+38.+24.*(1.-abs(135.7*math.cos(t)+50.)/184.)
        # A fine bound collar runs as actual short raised textile stitches.
        ops.append(sweep([(x+k*p[0],y+k*p[1],lift(s,h+.21*(1.-k*k))) for k in (-.95,-.32,.32,.95)],.18,9))
    R.append(merge(c,n+" bound collar stitches",ops,d,smooth=True))
    for o in R:o.matrix_world=A@o.matrix_world
def photo(c,v,A):
    f=mat("Photo only muted dark ochre cork floor",.923,(.164,.109,.072))[0]
    w=mat("Photo only sympathetic deep clay wall",.918,(.203,.132,.091))[0]
    bb(c,"Photo only grounded matte floor",(-1620.,1620.),(-1570.,1570.),(-19.,-.101),33.,f)
    bb(c,"Photo only unobtrusive side light receiver",(-1520.,1520.),(583.,606.),(-.24,1110.),16.,w)
    if v in ("loaded","other"):
        a=mat("Photo only generic dark sole",.881,(.193,.139,.096))[0]
        b=mat("Photo only generic warm soft oatmeal leather",.842,(.584,.466,.323))[0]
        d=mat("Photo only buff collar details",.829,(.370,.240,.145))[0]
        e=mat("Photo only muted clay removable generic footbed",.868,(.312,.178,.119))[0]
        sole_witness(c,v,A,(a,b,d,e))

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;A=pose(sc,a.view);bpy.context.view_layer.update()
    photo(collection("Photo only • warm luggage bench and geometric fit gauge",sc.collection),a.view,A)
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
    sc.world=bpy.data.worlds.new("Photo only warm low outfitting bench ambient")
    sc.world.use_nodes=True;q=sc.world.node_tree.nodes["Background"]
    q.inputs["Color"].default_value=(.531,.508,.457,1.);q.inputs["Strength"].default_value=.347
    for n,P,w,W,H,c,K in (
        ("warm window skims the textured shell",(-.357,-.403,.561),106.4,.292,.384,(1.,.894,.757),(-.013,-.024,.084)),
        ("side key brightens the real open interior",(.424,-.270,.445),42.2,.152,.193,(1.,.937,.843),(.033,.011,.135)),
        ("restrained cool rim at the hinge",(.080,.468,.426),74.4,.265,.241,(.849,.906,1.),(.018,.098,.102)),
        ("warm distinction for both zipper rail seams",(-.425,.065,.205),14.4,.207,.161,(.964,.928,.819),(-.013,-.042,.071))):
        bpy.ops.object.light_add(type="AREA",location=P);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=W;o.data.size_y=H;o.data.color=c;aim(o,K)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
