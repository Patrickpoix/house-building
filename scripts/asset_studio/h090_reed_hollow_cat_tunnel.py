"""H090 • Reed Hollow, an original collapsible cloth cat play tunnel.
The 862 mm cloth passage, two open end rolls, open peek port and actual
continuous buried helical steel support are modeled, as are two real cloth
retention bands. Folded display preserves the actual wire and sleeve cross
sections and the sleeves contain, rather than stand in for, the wire.
Digital styling study only. No pet sizing, loading, fatigue or safety claim.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png
from h002_boot_jack import blank,flat,rounded
from h004_house_number import circle,annulus

ID="H090"
REFS=("https://www.ikea.com/gb/en/p/utsadd-play-tunnel-for-cat-white-orange-30570881/",
      "https://www.trixie.de/en/productworld/cat/toys-for-cats/cat-tunnel/playing-tunnel-harvey-1001435845-1001447319",
      "https://www.petmate.com/products/mad-cat-jumpin-jaws-shark-38-tunnel")
VIEWS=("hero","through","peek","folded","half","spring","hem","room")
EXPECTED=30
SHELL="Textile_sealed_two_face_shell_with_three_true_openings"
WIRE="Spring_continuous_actual_hidden_round_steel_wire"
SLEEVE="Spring_continuous_true_hollow_woven_wire_sleeve"
PORT="Textile_separate_rolled_warm_peek_port_binding"
L=862.; H=L*.5; PITCH=147.; PEEK_X=-19.75; PEEK_T=.075
PX=55.2; PT=.535; CZ=151.42
WIRE_R=2.06; SLEEVE_R=4.67; SLEEVE_I=2.46
CLOSED=.157; HALF=.545
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","through","peek","folded","half","spring","hem","room"),default="hero")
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
def mesh(c,n,V,F,m,uv=None,smooth=False):
    if isinstance(c,dict) and not hasattr(c,"objects"):
        c[n]=np.asarray(V,dtype=np.float64);return
    flags=None
    if isinstance(m,tuple):flags,m=m[1],m[0]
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
def ins(c,n,data,m,fn=None):
    V,F,U=data
    return mesh(c,n,V if fn is None else [fn(*p) for p in V],F,m,U)
def bx(c,n,x0,x1,y0,y1,a,b,r,m):
    r=min(.482*(x1-x0),.482*(y1-y0),r)
    return ins(c,n,blank(rounded(x0,x1,y0,y1,r),flat(a),flat(b)),m)
def rz(c,n,x,y,a,b,r,d,m,N=48):
    return ins(c,n,annulus(x,y,r,d,a,b,n=N) if d else blank(circle(x,y,r,N),flat(a),flat(b)),m)
def norm(V):return V/np.maximum(1.e-12,np.linalg.norm(V,axis=-1,keepdims=True))

def tube_v(P,R,N=12):
    P=np.asarray(P,dtype=np.float64);R=np.broadcast_to(R,(len(P),));K=len(P)
    D=norm(np.vstack((P[1]-P[0],P[2:]-P[:-2],P[-1]-P[-2])))
    # Parallel transport keeps the circular bristles and spring wire clear
    # through their continuous bends without roll discontinuities.
    a=np.array((1.,0.,0.)) if abs(D[0,0])<.9 else np.array((0.,1.,0.))
    T=[]
    for d in D:
        a=norm(a-(a@d)*d);b=np.cross(d,a);T.append((a,b))
    t=np.arange(N)*math.tau/N;Q=np.asarray(T)
    V=(P[:,None,:]+R[:,None,None]*(np.cos(t)[None,:,None]*Q[:,0:1,:]+np.sin(t)[None,:,None]*Q[:,1:2,:])).reshape((-1,3))
    F=[]
    for i in range(K-1):
        for a in range(N):
            b=(a+1)%N
            F.append((i*N+a,i*N+b,(i+1)*N+b,(i+1)*N+a))
    F += [tuple(range(N-1,-1,-1)),tuple((K-1)*N+i for i in range(N))]
    return V.tolist(),F

def grads(P):
    Q=np.asarray(P,dtype=np.float64)
    D=norm(np.vstack((Q[1]-Q[0],Q[2:]-Q[:-2],Q[-1]-Q[-2])))
    t=np.array((0.,1.,0.)) if abs(D[0,1])<.91 else np.array((1.,0.,0.))
    U=[];V=[]
    for a in D:
        t=norm(t-(a@t)*a);U.append(t);V.append(np.cross(a,t))
    return Q,D,np.asarray(U),np.asarray(V)
def spline(P,N=14):
    Q=np.asarray(P,dtype=float);R=[]
    S=np.diff(Q,axis=0);L=np.linalg.norm(S,axis=1);A=np.r_[L[0],L];B=np.r_[L,L[-1]]
    T=norm(np.vstack((S[0],Q[2:]-Q[:-2],S[-1])))*np.minimum(A,B)[:,None]
    for i,(a,b) in enumerate(zip(Q,Q[1:])):
        for t in np.linspace(0.,1.,N,endpoint=False):
            z=3*t*t-2*t*t*t;u=t**3-2*t*t+t;v=t**3-t*t
            R.append((1.-z)*a+z*b+u*T[i]+v*T[i+1])
    R.append(Q[-1])
    return np.asarray(R)

def local(c,n,V,F,m,uv=None):
    return mesh(c,n,V,F,m,uv,smooth=True)
def sk(c,n,data,m):return mesh(c,n,data[0],data[1],m,smooth=True)
def warp(a,b,t):
    return a+(b-a)*t
def axes(x):
    return 15.72*math.sin(math.tau*x/L+.154),CZ+1.58*math.cos(math.tau*x/L-.112)
def radial(x,t,k,r=1.):
    # Soft flattening under the nap, real shallow bias between turns and
    # smoothly interpolated cloth folds; panel compression does not scale the
    # welded round wire cross-section.
    v=(1.-k)
    f=.61*math.cos(4.*t+.013*x)+1.47*math.sin(5.*t-.022*x)+.73*math.sin(.049*x+1.*t)
    q=5.9*v*(.32+.68*math.cos(t-1.33)**2)
    q*=(.51+.49*math.cos((x+55.2)*math.tau/(PITCH/5.)))**1.8
    z0=(145.15+.91*f+q)*math.cos(t)
    y0=(147.53+f+q)*math.sin(t)
    if z0<-121.:
        a=max(0.,-z0-121.)
        z0=-121.-a*(1.-.115*min(1.,a/25.))
    return (y0*r,z0*r)
def skin(x,t,dd=0.,k=1.,r=1.):
    y,z=axes(x);a,b=radial(x,t,k,r);d=max(.01,math.hypot(a,b))
    # Underbody alignment keeps the compressed silhouette reasonably seated.
    return (x*k,y*(.77+.23*k)+a+dd*a/d,z+1.0*(1.-k)+b+dd*b/d)
def phi(x):return math.tau*(x+389.)/PITCH
def coil_axis(k,r,N=602):
    x=np.linspace(-416.76,416.68,N);t=np.array([phi(u) for u in x])
    # Do not crush the circular channel along X or distort it into the cloth.
    p=[skin(float(X),float(T),3.8,k,r) for X,T in zip(x,t)]
    return np.array(p)
def plen(P):
    return float(np.sum(np.linalg.norm(np.diff(np.asarray(P),axis=0),axis=1)))
def solve_radius(k):
    if k==1.:return 1.
    target=plen(coil_axis(1.,1.));l,r=.97,1.08
    for _ in range(33):
        u=(l+r)*.5
        if plen(coil_axis(k,u))>target:r=u
        else:l=u
    return (l+r)*.5

def peek_shape(q,k):
    # The cloth eye bows laterally rather than forcing its unchanged
    # bead diameter into the small gap between the packed spring turns.
    f=max(0.,min(1.,(1.-k)/(1.-CLOSED)))
    s=1.-.684*f**1.27;h=1.+.296*f**1.24
    t=PEEK_T+PT*h*math.sin(q)
    x=PEEK_X+PX*s*math.cos(q)+(t-PEEK_T)*PITCH/math.tau*f
    return x,t

def closed_shell_data(k,r):
    X=np.r_[np.linspace(-H,PEEK_X-PX-14.8,42,endpoint=False),
            np.linspace(PEEK_X-PX-14.8,PEEK_X+PX+14.8,26,endpoint=False),
            np.linspace(PEEK_X+PX+14.8,H,47)]
    T=np.r_[np.linspace(-math.pi,PEEK_T-PT-.184,38,endpoint=False),
            np.linspace(PEEK_T-PT-.184,PEEK_T+PT+.184,24,endpoint=False),
            np.linspace(PEEK_T+PT+.184,math.pi,40)]
    I=42;J=I+26;K=38;B=K+24
    V=[];F=[];U=[];M=[];val={};par={}
    def vertex(x,t,l):
        if abs(t-math.pi)<1.e-7:t=-math.pi
        key=(round(float(x),8),round(float(t),10),l)
        if key not in val:
            val[key]=len(V);par[len(V)]=key
            V.append(skin(x,t,.79 if l==0 else -.68,k,r))
        return val[key]
    def face(q,m):
        F.append(q);M.append(m)
        w=np.unwrap([par[j][1] for j in q])/math.tau
        U.append(tuple((.5+par[j][0]/L,float(t)+.5) for j,t in zip(q,w)))
    def bridge(a,b,m):
        for j in range(len(a)):
            h=(j+1)%len(a);face((a[j],a[h],b[h],b[j]),m)
    outer=[(X[i],T[K]) for i in range(I,J)]+[(X[J],T[j]) for j in range(K,B)]+\
          [(X[i],T[B]) for i in range(J,I,-1)]+[(X[I],T[j]) for j in range(B,K,-1)]
    loops=[]
    for l in (0,1):
        for i in range(len(X)-1):
            for j in range(len(T)-1):
                if I<=i<J and K<=j<B:continue
                face((vertex(X[i],T[j],l),vertex(X[i+1],T[j],l),vertex(X[i+1],T[j+1],l),vertex(X[i],T[j+1],l)),l)
        P=[]
        for x,t in outer:
            q=math.atan2((t-PEEK_T)/PT,(x-PEEK_X)/PX)
            P.append(vertex(*peek_shape(q,k),l))
        bridge([vertex(x,t,l) for x,t in outer],P,l)
        loops.append(P)
    bridge(*loops,1)
    for x in (-H,H):
        bridge([vertex(x,t,0) for t in T[:-1]],[vertex(x,t,1) for t in T[:-1]],1)
    return V,F,U,M
def textiles(c,M,k,r):
    sage,inner,clay,oat,wire,soft,brass,thread=M
    V,F,U,J=closed_shell_data(k,r)
    mesh(c,SHELL,V,F,((sage,inner),J),U,smooth=True)
    # True rounded binding is a separate routed bead along the actual opening.
    S=np.arange(158)*math.tau/158
    P=[skin(*peek_shape(q,k),1.51,k,r) for q in S]
    Q=np.asarray(P);D=norm(np.roll(Q,-1,axis=0)-np.roll(Q,1,axis=0));W=[];V=[];F=[]
    for j,(a,q) in enumerate(zip(D,S)):
        x,t=peek_shape(q,k)
        b=norm(np.asarray(skin(x,t,2.51,k,r))-Q[j])
        b=norm(b-(b@a)*a);W.append((b,norm(np.cross(a,b))))
    N=18
    for p,(a,b) in zip(Q,W):
        for i in range(N):
            q=i*math.tau/N;V.append(tuple(p+2.71*(a*math.cos(q)+b*math.sin(q))))
    for j in range(len(Q)):
        k0=(j+1)%len(Q)
        for i in range(N):
            h=(i+1)%N;F.append((j*N+i,j*N+h,k0*N+h,k0*N+i))
    mesh(c,PORT,V,F,clay,smooth=True)
def ringcloth(c,n,x,W,k,r,m,N=156,C=16):
    V=[];F=[]
    for j in range(N):
        t=math.tau*j/N
        for i in range(C):
            u=math.tau*i/C
            # Maintain the full roll and round hem, even when compressed.
            a,b,z=W
            p=np.asarray(skin(x,t,a+b*math.cos(u),k,r));p[0]+=z*math.sin(u)
            V.append(tuple(p))
    for j in range(N):
        p=(j+1)%N
        for i in range(C):
            u=(i+1)%C;F.append((j*C+i,j*C+u,p*C+u,p*C+i))
    return mesh(c,n,V,F,m,smooth=True)
def banding(c,M,k,r):
    sage,inner,clay,oat,steel,soft,brass,thread=M
    for s in (-1,1):
        x=s*(H-6.74);q=str(s)
        ringcloth(c,"Ends_independent_thick_clay_full_rolled_mouth_"+q,x,(.41,3.32,10.54),k,r,clay)
        ringcloth(c,"Ends_independent_pale_narrow_inner_welcome_piping_"+q,s*(H-15.61),(-.72,1.57,2.17),k,r,oat)
        ringcloth(c,"Ends_independent_neat_oat_topstitch_bead_"+q,s*(H-28.7),(.97,.58,.79),k,r,thread)
        V=[];F=[]
        for j in range(111):
            t=j*math.tau/111
            Q=[skin(x-s*10.84,t+.012*(i-.5),1.53,k,r) for i in range(2)]
            # Unlike displacement-only seams, every lockstitch crown has a
            # real raised span and rounded section.
            Q.insert(1,skin(x-s*10.84,t,1.89,k,r));A,B=tube_v(Q,.159,7);f=len(V)
            V.extend(A);F.extend(tuple(i+f for i in a) for a in B)
        mesh(c,"Ends_actual_radial_crown_stitches_"+q,V,F,thread,smooth=True)
def spring(c,M,k,r):
    C=coil_axis(k,r);_,D,A,B=grads(C)
    # Three aligned wall profiles make the sleeve a topologically actual
    # encasing tube with open bore and ring end faces.
    N=20;V=[];F=[];U=[]
    for d in (SLEEVE_R,SLEEVE_I):
        for p,y,z in zip(C,A,B):
            for j in range(N):
                t=j*math.tau/N;V.append(tuple(p+d*(y*math.cos(t)+z*math.sin(t))))
    K=len(C);W=K*N
    def face(q,i):
        F.append(tuple(q));R=[]
        for j in q:
            b=j%W;b,p=divmod(b,N)
            if p==0 and i==N-1:p=N
            R.append((b/(K-1)*32.6,p/N))
        U.append(R)
    for l in (0,W):
        for k0 in range(K-1):
            for j in range(N):
                i=(j+1)%N;a=l+k0*N;b=a+N
                face((a+j,a+i,b+i,b+j),j)
    for l in (0,(K-1)*N):
        for j in range(N):
            i=(j+1)%N;face((l+j,l+i,W+l+i,W+l+j),j)
    mesh(c,SLEEVE,V,F,M[3],U,smooth=True)
    sk(c,WIRE,tube_v(C,WIRE_R,N),M[4])

def patch(c,n,x,t,l,w,a,b,k,r,m):
    # A locally curved gusset/service pad with a real minor curved thickness
    # and four eased ends, not a floating color sticker.
    V=[];F=[];U=[];P=rounded(x-l,x+l,t-w,t+w,min(.482*(2*w),.064))
    # x and theta use different units: use the standard symmetric ellipse
    # here, physical dimensions are obtained with the anisotropic multiplier.
    P=[(x+l*math.copysign(abs(math.cos(q))**.6,math.cos(q)),
        t+w*math.copysign(abs(math.sin(q))**.53,math.sin(q))) for q in np.arange(68)*math.tau/68]
    for dd in (a,b):
        V.extend(skin(X,T,dd,k,r) for X,T in P)
    N=len(P);i=len(V);V += [skin(x,t,a,k,r),skin(x,t,b,k,r)]
    for j in range(N):
        h=(j+1)%N;F.extend(((j,h,N+h,N+j),(j,i,h),(N+j,N+h,i+1)))
    return mesh(c,n,V,F,m,smooth=False)
def spun(c,n,x,t,a,b,rr,ri,k,r,m):
    O=np.asarray(skin(x,t,0.,k,r));D=np.asarray(skin(x,t,1.,k,r))-O;D=norm(D)
    U=np.array((1.,0.,0.));V=norm(np.cross(D,U))
    f=lambda x,y,z:tuple(O+x*U+y*V+z*D)
    G=annulus(0.,0.,rr,ri,a,b,n=54) if ri else blank(circle(0.,0.,rr,54),flat(a),flat(b))
    return ins(c,n,G,m,f)
def strap_path(s,k,r,far=None):
    t=s*1.199;locked=k<.26
    if locked:
        xyz=[np.asarray(skin(x,t,d,k,r)) for x,d in ((-405.4,3.77),(-293.,9.33),(-154.,11.1),
              (4.,12.3),(153.,12.1),(323.,10.9),(372.,9.77),(404.36,8.43))]
        xyz[-1][0]-=5.12
        return spline(xyz,13)
    # Two thirds turns back toward the mouth over the outside so it remains
    # out of all three openings when the tunnel is erected.
    K=-330. if far is None else far
    xyz=[skin(x,t,d,k,r) for x,d in ((-405.4,3.77),(-389.,7.36),(K-14.,13.86),
         (K,22.30),(K-2.43,32.44),(K-16.81,36.19),(K-27.12,31.72),(K-34.49,22.4))]
    return spline(xyz,13)
def strap_geom(c,n,P,w,t,M):
    Q,D,Y,Z=grads(P)
    a=np.array((0.,math.sin(t),math.cos(t)))
    Y=norm(np.cross(D,np.broadcast_to(a,D.shape)));Z=norm(np.cross(Y,D))
    V=[];F=[];U=[];N=10
    for p,d,u,v in zip(Q,D,Y,Z):
        for j in range(N):
            q=j*math.tau/N
            V.append(tuple(p+w*math.copysign(abs(math.cos(q))**.30,math.cos(q))*u+
                           .81*math.copysign(abs(math.sin(q))**.32,math.sin(q))*v))
    K=len(Q)
    for i in range(K-1):
        for j in range(N):
            h=(j+1)%N;F.append((i*N+j,i*N+h,(i+1)*N+h,(i+1)*N+j))
    F.extend((tuple(range(N-1,-1,-1)),tuple((K-1)*N+j for j in range(N))))
    return mesh(c,n,V,F,M,smooth=True)
def catches(c,M,k,r):
    sage,inner,clay,oat,steel,soft,brass,thread=M
    for s in (-1,1):
        t=s*1.199;b=str(s);a=-405.4
        patch(c,"Store_actual_lapped_stitched_tape_anchor_"+b,a,t,16.8,.096,.38,3.10,k,r,clay)
        patch(c,"Store_opposite_independent_lapped_button_gusset_"+b,404.36,t,14.9,.102,.52,2.74,k,r,clay)
        spun(c,"Store_captive_male_button_flange_"+b,404.36,t,2.52,3.8,6.92,0.,k,r,brass)
        spun(c,"Store_solid_male_through_shank_"+b,404.36,t,3.68,8.12,2.42,0.,k,r,brass)
        spun(c,"Store_domed_male_button_top_"+b,404.36,t,8.06,9.03,3.13,0.,k,r,brass)
        P=strap_path(s,k,r)
        if k>=.26:
            Lmin,Lmax=-358.,-293.;target=plen(strap_path(s,CLOSED,solve_radius(CLOSED)))
            for _ in range(37):
                m=(Lmin+Lmax)*.5
                if plen(strap_path(s,k,r,m))>target:Lmax=m
                else:Lmin=m
            P=strap_path(s,k,r,(Lmin+Lmax)*.5)
        strap_geom(c,"Store_retention_woven_band_"+b,P,8.41,t,oat)
        if k<.26:
            spun(c,"Store_retention_keep_real_button_slot_"+b,404.36,t,7.76,9.64,6.21,3.49,k,r,brass)
        else:
            # Same actual metal loop geometry, now on swivelling loose tape;
            # its frame is constructed at the real tail, like the closed state.
            O=np.asarray(P[-1])
            T=norm(np.asarray(P[-1])-np.asarray(P[-3]))
            B=np.array((0.,math.sin(t),math.cos(t)));V=norm(np.cross(B,T));U=norm(np.cross(V,B))
            G=annulus(0.,0.,6.21,3.49,-.62,1.26,n=54)
            ins(c,"Store_retention_keep_real_button_slot_"+b,G,brass,
                lambda x,y,z:tuple(O+U*(x+5.12)+V*y+B*z))
def footprint(c,M,k,r):
    for s in (-1,1):
        for j in (-1,1):
            patch(c,"Contact_actual_axially_separate_rubber_patch_"+str(s)+"_"+str(j),s*291.7,math.pi+j*.148,
                  47.8,.11,.44,6.88,k,r,M[5])
def product(c,M,k=1.):
    r=solve_radius(k)
    groups=("01 • Dense warm moss woven through tunnel with biscuit interior",
            "02 • Two open contrasting rolled collars and stitch crowns",
            "03 • Real continuous encased steel spring",
            "04 • Two packing bands with through buttons and keep eyes",
            "05 • Separate floor contact pads")
    seq=(textiles,banding,spring,catches,footprint)
    for title,op in zip(groups,seq):
        op(c if isinstance(c,dict) and not hasattr(c,"objects") else collection(title,c),M,k,r)

def pbr(N,k):
    rng=np.random.default_rng(90342+k*13843);X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(rng,10,N);b=lattice(rng,45,N);c=lattice(rng,133,N);d=lattice(rng,209,N)
    P=math.tau*((106.+25*k)*X+.121*b+.074*a+.15*np.cos(math.tau*24.*Y))
    W=math.tau*((119.-9*k)*Y+.098*b+.068*a+.12*np.sin(math.tau*28.*X))
    S=np.cos(P)*(.65+.35*np.cos(W))+.81*np.cos(W)
    G=.066*S+.044*a+.043*b+.027*c+.012*d
    C=((.315,.428,.353),(.524,.428,.296),(.624,.365,.254),(.574,.482,.347))[k]
    H=G*.191;dy,dx=np.gradient(H);z=np.sqrt(1.+(dx*5.17)**2+(dy*5.17)**2)
    rgb=np.asarray(C)[None,None,:]*(.963+G[:,:,None])
    nm=np.stack((.5-2.585*dx/z,.5+2.585*dy/z,.5+.5/z),axis=-1)
    return [np.clip(q,0.,1.).astype(np.float32) for q in (rgb,nm)]
def mapped(out,n,rough,c,k):
    m,b=mat(n,rough,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as p:
        for A,B in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(p)/("H090_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H090 Reed Hollow "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.59
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m
def materials(out):
    sage=mapped(out,"H090 muted reed green two ply matte outside textile",.769,(.315,.428,.353),0)
    inner=mapped(out,"H090 lightly crosswoven oat–tobacco lining cotton",.85,(.524,.428,.296),1)
    clay=mapped(out,"H090 muted cinnamon terracotta linen bound mouth rims",.778,(.624,.365,.254),2)
    oat=mapped(out,"H090 warm biscuit contrast seam tape and coil casing",.746,(.574,.482,.347),3)
    wire=mat("H090 muted dark bronze galvanized spring steel witness",.406,(.393,.334,.255),.68)[0]
    soft=mat("H090 soft non gloss olive floor contact pads",.857,(.154,.179,.127),.022)[0]
    brass=mat("H090 muted satin copper plate four snap hardware elements",.466,(.437,.322,.224),.59)[0]
    thread=mat("H090 warm barley dense crown cotton stitching",.769,(.488,.380,.259),.018)[0]
    return sage,inner,clay,oat,wire,soft,brass,thread
def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H090 Reed Hollow • collapsible woven cat tunnel",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original open textile play tunnel, true round steel and hollow cloth casing, lined peek opening and two working snap retention tabs. No room props or cat exported."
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












def near(A,B):
    return math.sqrt(min(float(np.min(np.sum((a[:,None,:]-B[None,:,:])**2,axis=2)))
                     for a in np.array_split(A,max(1,len(A)//71))))
def evidence(W,ray):
    def r(n,p,d,L):
        q=ray(n,p,d,L);return np.asarray(q) if q is not None else None
    n0="Ends_independent_thick_clay_full_rolled_mouth_-1";n1="Ends_independent_thick_clay_full_rolled_mouth_1"
    for j in (-1,0,1):
        for i in (-2,-1,0,1,2):
            # All fifteen actual full-depth candidate paths must stay open
            # through both roll lips and the inward fabric face.
            p=(-485.,i*35.72,CZ+j*67.39)
            for n in (SHELL,n0,n1,PORT):
                if r(n,p,(1.,0.,0.),976.) is not None:raise ValueError("long actual playable passage blocked "+str((i,j,n)))
    T=[]
    for x in (-283.77,215.21):
        y,z=axes(x)
        a=r(SHELL,(x,y,z),(0.,1.,0.),180.);b=r(SHELL,(x,y,z),(0.,-1.,0.),180.)
        if a is None or b is None or not 285.<a[1]-b[1]<305.:raise ValueError("actual smooth oval passage side walls")
        f=r(SHELL,(x,y,z),(0.,0.,1.),176.);g=r(SHELL,(x,y,z),(0.,0.,-1.),176.)
        if f is None or g is None or not 278.<f[2]-g[2]<295.:raise ValueError("actual interior height and flattened foot")
        T.append((float(a[1]-b[1]),float(f[2]-g[2])))
    hits=[]
    for s,t in ((0.,0.),(.45,.03),(-.45,-.03),(.15,.58),(-.16,-.61)):
        x=PEEK_X+PX*s;q=PEEK_T+PT*t
        b=np.asarray(skin(x,q,0.));p=np.asarray(skin(x,q,47.));d=norm(b-p)
        if r(SHELL,tuple(p),tuple(d),100.) is not None or r(PORT,tuple(p),tuple(d),100.) is not None:
            raise ValueError("real upper oval peek hole filled")
    for s in (-1,1):
        x=PEEK_X+PX*1.14*s;t=PEEK_T+.137*s;b=np.asarray(skin(x,t,0.));p=np.asarray(skin(x,t,47.))
        z=r(SHELL,tuple(p),tuple(norm(b-p)),53.)
        if z is None or np.linalg.norm(b-z)>1.53:raise ValueError("peek hole needs land on both sides")
        hits.append(np.linalg.norm(b-z))
    C=coil_axis(1.,1.);_,D,A,B=grads(C)
    # Independently ray both coaxial actual steel and sleeve to confirm a
    # tunable real bore, and do not infer it from a tinted or hidden surface.
    G=[]
    for i in (19,57,135,184,260,335,389,483,561,584):
        p=C[i]
        for d in (A[i],B[i]):
            w=r(WIRE,tuple(p),tuple(d),6.);s=r(SLEEVE,tuple(p),tuple(d),6.)
            if w is None or s is None:
                raise ValueError("steel core or physical sleeve unseen")
            a=np.linalg.norm(w-p);b=np.linalg.norm(s-p)
            if not (2.012<a<2.109 and 2.409<b<2.508 and .35<b-a<.46):
                raise ValueError("true sleeve fit not verified "+str((a,b)))
            G.append(b-a)
    gap=near(C[::2],W[PORT][::2]) - SLEEVE_R
    if gap<8.:raise ValueError("continuous coil crosses actual bound side aperture "+str(gap))
    compact=[]
    for k in (HALF,CLOSED):
        r0=solve_radius(k);a=coil_axis(k,r0)
        if abs(plen(a)-plen(C))>.0004:raise ValueError("same physical coil length used after compression")
        p=PITCH*k
        if p<19. or p-2*SLEEVE_R<10.2:raise ValueError("separate turns compressed onto one another")
        compact.append({"body_axial_mm":round(L*k,4),"wire_length_mm":round(plen(a),5),
                        "min_axial_turn_pitch_less_sleeve_od_mm":round(p-2*SLEEVE_R,4)})
    return {"actual_pass_through_rays_each_15":True,"actual_interior_width_height_mm":T,
            "open_clear_peek_rays":5,"real_lands_mm":[round(float(a),4) for a in hits],
            "steel_inside_actual_hollow_sleeve_radial_gap_mm":round(float(min(G)),5),
            "sleeve_surface_to_peek_binding_min_sample_mm":round(float(gap),5),
            "continuous_turns":round((416.68+416.76)/PITCH,6),"compressed_witnesses":compact}
def verify(label):
    O={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(O)!=EXPECTED or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in bpy.context.scene.objects):
        raise ValueError("asset only independent meshes: "+str(len(O)))
    R=[];W={}
    for n,o in O.items():
        b=bmesh.new()
        try:
            b.from_mesh(o.data);b.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in b.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
            e=sum(not E.is_manifold for E in b.edges);v=b.calc_volume(signed=True);area=min((f.calc_area() for f in b.faces),default=0.)
            if e or v<=0. or area<1.e-14 or not o.data.uv_layers:
                raise ValueError(f"{n}: open={e}, volume={v}, minface={area}, UV={len(o.data.uv_layers)}")
            E=len(b.verts)-len(b.edges)+len(b.faces)
            if n==SHELL and E!=-2:raise ValueError("cloth body needs two open ends plus the open peek hole")
            if (n in (PORT,SLEEVE) or n.startswith(("Ends_independent","Store_retention_keep"))) and E!=0:
                raise ValueError("bound port or sleeve is not literally open")
            if n==WIRE and E!=2:raise ValueError("continuous single steel spring needs true welded-off section caps")
            W[n]=np.array([tuple(float(t)*1000. for t in q.co) for q in b.verts])
            R.append((n,len(b.verts),raw,round(v,14)))
        finally:b.free()
    return {"format":label,"parts":R,"real_continuous_geometry":evidence(W,lambda n,p,d,L:cast(O[n],p,d,L)),"passed":True}
def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H090 Reed Hollow")]
        if len(I)!=8 or any(not q.packed_file for q in I):raise ValueError("eight internally packed original PBR maps")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=8 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("eight embedded images and actual asset-only parts")
    print("H090 QA "+json.dumps(R),flush=True)

CAM={
 "hero":((-.843,-.751,.549),(0.,.004,.128),1.031,.82),
 "through":((-.962,-.082,.232),(-.17,.008,.147),.452,.99),
 "peek":((-.385,-.274,.589),(-.028,-.003,.265),.432,.94),
 "folded":((-.488,-.422,.355),(0.,.005,.143),.484,1.00),
 "half":((-.594,-.653,.529),(0.,-.005,.134),.71,.86),
 "spring":((-.281,-.612,.479),(-.017,-.008,.202),.687,.85),
 "hem":((-.664,-.39,.371),(-.395,-.060,.160),.317,.95),
 "room":((-.744,-.941,.604),(.007,.013,.126),1.145,.85)}
def witness(view):
    return {"folded":CLOSED,"half":HALF}.get(view,1.)
def pose(sc,view):
    if view=="spring":
        sc.objects[SLEEVE].hide_render=True
    k=witness(view)
    if k==1.:return
    U={};product(U,[None]*8,k)
    for n,V in U.items():
        o=sc.objects[n]
        if len(o.data.vertices)!=len(V):raise ValueError("compression photo needs actual vertex-compatible canonical BLEND: "+n+" "+str((len(o.data.vertices),len(V))))
        # Re-author the real geometric section at the actual compression
        # ratio; the steel and its true sleeve retain their original diameter.
        for p,q in zip(o.data.vertices,V,strict=True):
            p.co=Vector(tuple(float(t)*.001 for t in q))
        o.data.update()
def photo(c,v):
    d=mat("Photo only dark muted living clay plank surface",.899,(.123,.147,.126))[0]
    bx(c,"Photo only non glossy broad matte floor",-3580.,3610.,-3340.,3280.,-33.,.15,92.8,d)
    if v=="room":
        f=mat("Photo only subdued graphite umber wool rug",.91,(.148,.151,.107))[0]
        b=mat("Photo only deep dusky warm ochre wall",.897,(.185,.175,.144))[0]
        bx(c,"Photo only low dark wool plane under independent tunnel floor strips",-746.,737.,-495.,461.,.18,2.62,56.4,f)
        bx(c,"Photo only softly shaded living room wall",-2050.,2050.,599.6,630.,-.03,963.,10.6,b)
def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view);bpy.context.view_layer.update()
    photo(collection("Photo only • warm reading room and single geometry witness",sc.collection),a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=10
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.18
    sc.world=bpy.data.worlds.new("Photo only warm green–ochre afternoon air");sc.world.use_nodes=True
    q=sc.world.node_tree.nodes["Background"]
    q.inputs["Color"].default_value=(.516,.500,.458,1.);q.inputs["Strength"].default_value=.39
    for n,P,w,W,H,c,K in (
         ("wide warm angled linen key",(-.65,-.578,.878),112.,.592,.615,(1.,.898,.767),(-.124,.004,.161)),
         ("right rolled rim and actual bright through path",(.737,.204,.455),67.,.309,.423,(.817,.934,1.),(.186,.004,.173)),
         ("crossed window grazing weave, exposed steel and room tone",(.144,.596,.782),71.,.592,.410,(1.,.905,.771),(-.065,-.005,.151)),
         ("subtle contrast on cinnamon collar and silent warm lining",(-.609,-.027,.258),20.,.151,.225,(.952,.930,.872),(-.191,.013,.145))):
        bpy.ops.object.light_add(type="AREA",location=P);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=W;o.data.size_y=H;o.data.color=c;aim(o,K)
    p,t,z,ratio=CAM[a.view]
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*ratio)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
