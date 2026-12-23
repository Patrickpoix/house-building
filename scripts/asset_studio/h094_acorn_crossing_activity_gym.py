"""H094 • Acorn Crossing, an original freestanding overhead activity gym.
Two physically laminated ash arches, opposed true crown journals, retained
round crossbar, three short woven pendant attachments, separate quilted
play mat and four independent ground feet. This is only a digital asset;
not DIY construction, child fit, load bearing, small-parts or safety approval.
No infant or child model is included in the asset or its photo compositions.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png
from h002_boot_jack import blank,flat,rounded
from h004_house_number import circle,annulus

ID="H094"
REFS=("https://www.ikea.com/us/en/p/leka-baby-gym-birch-plywood-multicolor-70575080/",
      "https://lovevery.com/products/the-play-gym",
      "https://www.ikea.com/jp/en/p/gulligast-baby-gym-multicolour-10484276/")
VIEWS=("hero","front","reach","toys","swing","join","feet","mat")
EXPECTED=70
CX=254.21;FX=273.71;FY=301.82
CZ=491.55;BAR_R=9.74;J_R=10.28;TOPBAR="Crown_round_true_ash_spindle"
MAT="Mat_continuous_soft_oat_play_cushion_wide_base"
TOYS=(-147.82,1.35,146.39)
HANGER_R=11.33
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","front","reach","toys","swing","join","feet","mat"),default="hero")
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


def xring(c,n,y,z,a,b,r,p,m,N=60):
    G=annulus(y,z,r,p,a,b,n=N) if p else blank(circle(y,z,r,N),flat(a),flat(b))
    return ins(c,n,G,m,lambda y,z,x:(x,y,z))
def beam(s,t):
    x=s*(CX+(FX-CX)*abs(math.cos(t))**1.8)
    y=FY*math.cos(t)
    z=28.34+429.05*math.sin(t)
    return (x,y,z)
def arch(c,n,s,a,b,m):
    a0,b0=a,b
    N=131;K=12;V=[];F=[];U=[]
    V0=np.array([beam(s,t) for t in np.linspace(0.,math.pi,N)])
    T0=norm(np.vstack((V0[1]-V0[0],V0[2:]-V0[:-2],V0[-1]-V0[-2])))
    g=np.array((1.,0.,0.));S=norm(g-(T0@g)[:,None]*T0)
    R=norm(np.cross(T0,S))
    if R[N//2,2]<0:R=-R
    # The crown and two heels actually leave the laminated grain in one
    # uninterrupted curved ply, with mating planes shared between plies.
    for j,(P,X,Y) in enumerate(zip(V0,S,R)):
        k=j/(N-1);w=13.83+1.19*math.sin(k*math.pi)**1.7
        def r(x):return w-max(0.,(abs(x)-9.41)*1.08)
        x=(a+(b-a)/3.,b-(b-a)/3.)
        S0=((a,-r(a)),(x[0],-r(x[0])),(x[1],-r(x[1])),(b,-r(b)),(b,-.4*r(b)),(b,.4*r(b)),
            (b,r(b)),(x[1],r(x[1])),(x[0],r(x[0])),(a,r(a)),(a,.4*r(a)),(a,-.4*r(a)))
        for u,q in S0:V.append(tuple(P+u*X+q*Y))
    for j in range(N-1):
        for i in range(K):
            i1=(i+1)%K
            F.append((j*K+i,j*K+i1,(j+1)*K+i1,(j+1)*K+i))
            U.append(((j/(N-1),i/K),(j/(N-1),(i+1)/K),((j+1)/(N-1),(i+1)/K),((j+1)/(N-1),i/K)))
    for r in (0,N-1):
        # The sides of this closed section intentionally have several
        # exactly collinear perimeter points. A cap ngon's generic tessellation
        # can use three on the same straight edge; float32 GLB then exports a
        # numerically collapsed triangle. Fan only around a known interior
        # surface point, keep the existing perimeter and actual wood outline.
        q=tuple(r*K+i for i in range(K))
        z=len(V);P=V0[r];D=S[r];E=R[r]
        V.append(tuple(P+(.5*(a0+b0))*D))
        def uv(i):
            v=np.asarray(V[i])-P
            return (.5+float(v@D)/43.,.5+float(v@E)/43.)
        for u,v in zip(q,q[1:]+q[:1]):
            F.append((z,u,v));U.append(tuple(uv(k) for k in (z,u,v)))
    return mesh(c,n,V,F,m,U,smooth=True)
def feet(c,M):
    wood,ply,moss,oat,clay,wheat,brass,soft,thread=M
    for s in (-1,1):
        X=s*FX
        for j in (-1,1):
            Y=j*FY;q=str(s)+"_"+str(j)
            bx(c,"Foot_true_flat_pad_ash_long_shoe_"+q,X-37.31,X+37.31,Y-37.24,Y+37.24,3.44,13.24,13.06,wood)
            bx(c,"Foot_individual_dark_silicone_floor_sole_"+q,X-31.41,X+31.41,Y-31.52,Y+31.52,0.,3.59,11.81,soft)
            bx(c,"Foot_shaped_seated_wood_arch_tenon_"+q,X-9.47,X+9.47,Y-11.65,Y+11.65,12.94,32.18,3.22,ply)
            for i in (-1,1):
                x=X+i*18.91
                bx(c,"Foot_independent_real_open_shoe_channel_cheek_"+q+"_"+str(i),x-7.21,x+7.21,
                   Y-24.16,Y+24.16,12.88,27.41,5.91,wood)
                rz(c,"Foot_inset_warm_copper_collar_"+q+"_"+str(i),x,Y,26.98,27.81,3.78,0.,brass,42)
    bx(c,"Feet_rear_ash_stretcher_leaves_front_clear",-253.39,253.39,FY-10.69,FY+10.69,7.39,24.16,7.31,wood)
def structure(c,M):
    wood,ply,moss,oat,clay,wheat,brass,soft,thread=M
    for s in (-1,1):
        for j,(a,b,m) in enumerate(((-11.19,-7.72,ply),(-7.72,7.72,wood),(7.72,11.19,ply))):
            arch(c,"Arch_continuous_real_bent_laminated_ash_ply_"+str(s)+"_"+str(j),s,a,b,m)
        bx(c,"Crown_perched_round_journal_ash_saddle_"+str(s),s*CX-12.9,s*CX+12.9,-27.18,27.18,467.38,480.83,10.65,wood)
        a,b=sorted((s*(CX-13.28),s*(CX+13.28)))
        xring(c,"Crown_independent_true_axial_journal_"+str(s),0.,CZ,a,b,16.38,J_R,wood,N=82)
        a,b=sorted((s*(CX+12.68),s*(CX+14.91)))
        xring(c,"Crown_true_thin_bronze_outer_joint_ring_"+str(s),0.,CZ,a,b,14.58,J_R,brass,N=68)
        a,b=sorted((s*(CX+14.64),s*(CX+18.03)))
        xring(c,"Crown_captive_low_oiled_ash_end_stop_"+str(s),0.,CZ,a,b,12.92,0.,ply,N=68)
    xring(c,TOPBAR,0.,CZ,-268.98,268.98,BAR_R,0.,wood,N=96)
    feet(c,M)

def hanger(c,n,x,z,m):
    P=spline(((x,0.,CZ-11.33),(x,-.16,CZ-27.16),(x,-1.16,z+24.21),(x,-.35,z+9.41),(x,.07,z)),11)
    N=12;V=[];F=[]
    for j,(x,y,z) in enumerate(P):
        w=8.88+.31*math.sin(j/(len(P)-1)*math.pi)
        d=.98+.18*math.cos(j/(len(P)-1)*math.pi)
        for i in range(N):
            a=math.tau*i/N
            V.append((x+w*math.copysign(abs(math.cos(a))**.31,math.cos(a)),
                      y+d*math.copysign(abs(math.sin(a))**.39,math.sin(a)),z))
    for j in range(len(P)-1):
        for i in range(N):
            q=(i+1)%N;F.append((j*N+i,j*N+q,(j+1)*N+q,(j+1)*N+i))
    F.extend((tuple(range(N-1,-1,-1)),tuple((len(P)-1)*N+j for j in range(N))))
    mesh(c,n,V,F,m,smooth=True)
def contour(c,n,C,X,Z,b,m,seed=0,N=110):
    # Real cushion shell with controlled eased edge, not an alpha cutout.
    F=[];V=[];x,y,z=C
    for a,d in ((.84,-b),(.963,-.823*b),(1.,-.36*b),(1.,.31*b),(.961,.81*b),(.837,b)):
        for j in range(N):
            t=j*math.tau/N
            f=1.+.051*math.sin(3*t+seed)+.029*math.cos(4*t+.2+seed)
            V.append((x+X*f*a*math.cos(t),y+d,z+a*Z*f*math.sin(t)))
    for j in range(5):
        for i in range(N):
            k=(i+1)%N;F.append((j*N+i,j*N+k,(j+1)*N+k,(j+1)*N+i))
    F.extend((tuple(range(N-1,-1,-1)),tuple(5*N+i for i in range(N))))
    return mesh(c,n,V,F,m,smooth=True)
def stitch(c,n,Q,r,m):
    V=[];F=[]
    for P in Q:
        A,B=tube_v(P,r,9);k=len(V)
        V.extend(A);F.extend(tuple(k+e for e in q) for q in B)
    return mesh(c,n,V,F,m,smooth=True)
def costumes(c,M):
    wood,ply,moss,oat,clay,wheat,brass,soft,thread=M
    for j,x in enumerate(TOYS):
        n="Toy"+str(j)+"_"
        xring(c,n+"closed_true_woven_crossbar_wrap",0.,CZ,x-9.83,x+9.83,13.41,HANGER_R,oat,76)
        hanger(c,n+"real_short_woven_captured_pendant_tab",x,(385.11,379.17,388.62)[j],moss if j==1 else oat)
    x=TOYS[0];z=354.83
    contour(c,"Toy0_clay_quilted_seed_disc",(x,0.,z),43.17,37.32,7.81,clay,.53)
    contour(c,"Toy0_warm_oat_oversized_sewn_inner_medallion",(x,-7.49,z-.68),28.05,25.77,1.71,wheat,.53)
    Q=[]
    for t in np.arange(30)*math.tau/30:
        Q.append([(x+33.41*math.cos(u),-6.42-.33*math.sin(min(1.,k/3.)*math.pi),z+29.18*math.sin(u))
                  for k,u in enumerate(np.linspace(t-.045,t+.045,5))])
    stitch(c,"Toy0_actual_large_sewn_independent_seed_rim_stitch_crowns",Q,.389,thread)
    x=TOYS[1];z=340.37
    contour(c,"Toy1_broad_moss_leaf_cushion_main",(x,0.,z),44.7,45.53,7.19,moss,2.19)
    contour(c,"Toy1_continuous_left_felt_tactile_petal",(x-28.89,-4.75,z-5.79),24.33,26.61,4.87,wheat,1.73)
    contour(c,"Toy1_continuous_right_felt_tactile_petal",(x+29.42,-4.42,z+1.21),25.26,24.24,4.49,clay,2.0)
    contour(c,"Toy1_soft_bottom_leaf_panel",(x,-6.93,z-32.35),21.72,17.71,3.01,oat,2.84)
    Q=[]
    for i in range(17):
        t=i/16.;y=-7.72-.58*math.sin(math.pi*t)
        Q.append([(x+2.38*math.sin(math.pi*t)+a,y-.35*math.sin(math.pi*(a+.82)/1.64),z-25.+52.*t+.79*a)
                  for a in np.linspace(-.82,.82,6)])
    stitch(c,"Toy1_sewn_visible_soft_leaf_vein",Q,.41,thread)
    # True through wooden hollow grip ring with one broad quiet moss wear inlay.
    x=TOYS[2];z=348.14;N=110;V=[];F=[]
    for a,b,d in ((42.28,43.12,-5.31),(44.18,45.03,-3.42),(44.12,44.95,3.85),(41.55,42.49,6.37),
                  (30.13,30.92,6.56),(28.66,29.39,4.36),(28.68,29.42,-3.54),(30.09,30.95,-5.32)):
        for j in range(N):
            t=j*math.tau/N;V.append((x+a*math.cos(t),d,z+b*math.sin(t)))
    for j in range(8):
        k=(j+1)%8
        for i in range(N):
            q=(i+1)%N;F.append((j*N+i,j*N+q,k*N+q,k*N+i))
    mesh(c,"Toy2_wood_halo_with_real_continuous_through_grasp_opening",V,F,wood,smooth=True)
    Q=[]
    for t in np.linspace(math.radians(195),math.radians(342),38):
        Q.append((x+37.07*math.cos(t),-5.48,z+38.54*math.sin(t)))
    V,F=tube_v(Q,2.98,18);mesh(c,"Toy2_independent_inset_sage_tactile_half_rim",V,F,moss,smooth=True)

def mz(x,y):
    u=x/233.55;v=y/275.8
    return 16.34+2.88*math.cos(math.pi*u*.5)*math.cos(math.pi*v*.5)+.482*math.cos(.036*x+.06*y)-.39*math.cos(.093*y)
def quilt_xy(u,v):
    return 232.82*u*math.sqrt(1.-.207*v*v),275.17*v*math.sqrt(1.-.207*u*u)
def mat_base(c,M):
    wood,ply,moss,oat,clay,wheat,brass,soft,thread=M
    N=61;K=59
    XY=[quilt_xy(u,v) for v in np.linspace(-1.,1.,K) for u in np.linspace(-1.,1.,N)]
    V=[(x,y,mz(x,y)) for x,y in XY];F=[]
    for j in range(K-1):
        for i in range(N-1):
            a=j*N+i;F.append((a,a+1,a+N+1,a+N))
    P=list(range(N-1))+[j*N+N-1 for j in range(K-1)]+[(K-1)*N+i for i in range(N-1,0,-1)]+[j*N for j in range(K-1,0,-1)]
    k=len(V);V.extend((XY[i][0]*.981,XY[i][1]*.981,.032) for i in P)
    for i,j in enumerate(P):
        b=(i+1)%len(P);F.append((j,P[b],k+b,k+i))
    F.append(tuple(range(k,k+len(P))))
    mesh(c,MAT,V,F,oat,smooth=False)
    BX=[(x*.987,y*.987,8.02+.55*math.cos(x/61.7)) for x,y in (XY[i] for i in P)]
    T0=np.asarray(BX);D=norm(np.roll(T0,-1,axis=0)-np.roll(T0,1,axis=0));A=np.array((0.,0.,1.));B=norm(np.cross(D,A))
    C=[];F=[];N=14
    for x,b in zip(T0,B):
        for i in range(N):
            t=i*math.tau/N;C.append(tuple(x+1.44*(A*math.cos(t)+b*math.sin(t))))
    for j in range(len(BX)):
        h=(j+1)%len(BX)
        for i in range(N):
            k=(i+1)%N;F.append((j*N+i,j*N+k,h*N+k,h*N+i))
    mesh(c,"Mat_real_separate_moss_topstitch_outer_binding",C,F,moss,smooth=True)
    for j,(x,y,w,d,m,a) in enumerate(((-153.,-89.,43.,90.,moss,-.43),(-93.,108.,47.,66.,clay,.43),
                                    (120.,-102.,47.,78.,wheat,.52),(138.,86.,41.,81.,moss,-.38))):
        V=[];F=[];N=98;K=11;rad=[0.,.09,.20,.34,.48,.62,.74,.83,.91,.977,1.]
        for k,S in enumerate(rad):
            for t in np.arange(N if k else 1)*math.tau/N:
                S1=S*(1.+.13*math.sin(t)+.031*math.cos(3*t));A=S1*w*math.cos(t);B=S1*d*math.sin(t)
                X=x+A*math.cos(a)-B*math.sin(a);Y=y+A*math.sin(a)+B*math.cos(a)
                V.append((X,Y,mz(X,Y)+.36+1.63*(1.-S*S)))
        for j0 in range(N):
            q=(j0+1)%N;F.append((0,1+j0,1+q))
        for k in range(K-2):
            l=1+k*N
            for j0 in range(N):
                h=(j0+1)%N;F.append((l+j0,l+N+j0,l+N+h,l+h))
        k1=len(V);V.append((x,y,mz(x,y)-.371))
        for j0 in range(N):
            h=(j0+1)%N;l=1+(K-2)*N;F.append((k1,l+h,l+j0))
        mesh(c,"Mat_integral_original_large_quilt_applique_"+str(j),V,F,m,smooth=True)
    for j in range(4):
        P=np.array(((-94.-21*j,-209.),(-47.-22*j,-158.),(-25.-8*j,-67.),(-12.-4*j,13.),(-27.-2*j,81.),(-33.-13*j,151.)))
        Q=spline([(x,y,mz(x,y)+.58) for x,y in P],13)
        V,F=tube_v(Q,.431,10);mesh(c,"Mat_real_sweeping_quilted_needle_line_"+str(j),V,F,thread,smooth=True)
def product(c,M):
    structure(collection("01 • Two actual bent laminate ash arches, journals and independent wide feet",c),M)
    costumes(collection("02 • Three large unique pendant forms on captured short wide woven tabs",c),M)
    mat_base(collection("03 • Warm removable tactile padded play field with true bound seam",c),M)

def pbr(N,k):
    rng=np.random.default_rng(948851+k*35271);X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(rng,8,N);b=lattice(rng,46,N);c=lattice(rng,119,N);d=lattice(rng,191,N)
    if k==0:
        f=math.tau*(56.*Y+.236*a+.052*b+.31*np.sin(math.tau*(2.31*X+1.1*Y)))
        C=(.645,.455,.278);G=.064*a+.057*b+.037*c+.021*d-.160*np.maximum(0.,np.cos(f))**7
    elif k==1:
        f=math.tau*(81.*X+.124*b+.05*a);w=math.tau*(103.*Y+.096*b)
        C=(.309,.422,.318);G=.053*a+.061*b+.031*c+.034*d+.039*np.cos(f)+.027*np.cos(w)
    elif k==2:
        f=math.tau*(98.*X+.112*b+.05*a);w=math.tau*(109.*Y+.097*b)
        C=(.655,.545,.399);G=.045*a+.052*b+.038*c+.030*d+.037*np.cos(f)*np.cos(w)
    else:
        C=(.605,.367,.254);G=.038*a+.079*b+.064*c+.031*d+.027*np.sin(math.tau*(107.*X+.104*b))
    H=G*.207;dy,dx=np.gradient(H);z=np.sqrt(1.+(dx*5.23)**2+(dy*5.23)**2)
    rgb=np.asarray(C)[None,None,:]*(.968+G[:,:,None])
    nm=np.stack((.5-2.615*dx/z,.5+2.615*dy/z,.5+.5/z),axis=-1)
    return [np.clip(q,0.,1.).astype(np.float32) for q in (rgb,nm)]
def mapped(out,n,rough,c,k):
    m,b=mat(n,rough,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as p:
        for A,B in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(p)/("H094_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H094 Acorn Crossing "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.435
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m

def materials(out):
    wood=mapped(out,"H094 oiled honey ash long arch wood strip",.484,(.645,.455,.278),0)
    ply=mat("H094 deep oiled ash edge lamination individual curved ply",.508,(.410,.261,.144),.012)[0]
    moss=mapped(out,"H094 brushed moss green felt and woven soft panels",.829,(.309,.422,.318),1)
    oat=mapped(out,"H094 warm oatmeal textured flatwoven quilt and short tabs",.856,(.655,.545,.399),2)
    clay=mapped(out,"H094 muted cinnamon earth felt soft pendants",.836,(.605,.367,.254),3)
    wheat=mat("H094 muted subtle wheat grain appliques and felt overlapping seed inside",.768,(.520,.394,.222),.011)[0]
    brass=mat("H094 saddle tone satin rose copper quiet join rings",.452,(.440,.280,.162),.664)[0]
    soft=mat("H094 dusky sage charcoal floor cushions",.802,(.190,.205,.154),.021)[0]
    thread=mat("H094 distinct velvety dark honey loose seam crowns",.727,(.390,.282,.170),.009)[0]
    return wood,ply,moss,oat,clay,wheat,brass,soft,thread
def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H094 Acorn Crossing • soft activity gym",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original real curved ash frame with three captive short pendants and separate bound play cushion. No child model, load or product safety claim."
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








def swing_points(A,x):
    Q=np.array(A);y=Q[:,1].copy();z=Q[:,2]-CZ
    Q[:,1]=y*math.cos(x)-z*math.sin(x)
    Q[:,2]=CZ+y*math.sin(x)+z*math.cos(x)
    return Q
def witness(W,ray):
    def r(n,p,d,L):
        Q=ray(n,p,d,L);return np.asarray(Q) if Q is not None else None
    V=np.array(W[TOPBAR]);R=[]
    for s in (-1,1):
        n="Crown_independent_true_axial_journal_"+str(s)
        q=r(n,(s*CX,0.,CZ),(0.,1.,0.),25.)
        p=r(TOPBAR,(s*CX,0.,CZ),(0.,1.,0.),25.)
        bore=r(n,(s*CX-19.37,0.,CZ),(1.,0.,0.),39.)
        if q is None or p is None or bore is not None:
            raise ValueError("crown bore or actual living rod geometry is not right")
        if not .51<q[1]-p[1]<.57:raise ValueError("actual radius fit on two physical crown journals")
        R.append(float(q[1]-p[1]))
    L=[]
    for s in (-1,1):
        t=s*CX;n="Arch_continuous_real_bent_laminated_ash_ply_"+str(s)+"_1"
        a=r(n,(t,0.,490.),(0.,0.,-1.),48.)
        b=r(n,(t,0.,430.),(0.,0.,1.),48.)
        if a is None or b is None or not 29.70<a[2]-b[2]<30.53:raise ValueError("continuous bent wood thickness at crown")
        for i in (0,1):
            A=W["Arch_continuous_real_bent_laminated_ash_ply_"+str(s)+"_"+str(i)]
            B=W["Arch_continuous_real_bent_laminated_ash_ply_"+str(s)+"_"+str(i+1)]
            q=A[65*12:66*12];p=B[65*12:66*12]
            # The two separate neighboring plies share an actual mating
            # face at crown, not just a single tangency or painted stripe.
            e=min(float(np.linalg.norm(x-y)) for x in q for y in p)
            if e>1.e-4:raise ValueError("arch lamination itself is only visually adjacent")
        L.append(float(a[2]-b[2]))
    F=[];frame=[]
    for s in (-1,1):
        for j in (-1,1):
            q=str(s)+"_"+str(j);n="Foot_individual_dark_silicone_floor_sole_"+q
            A=W[n];B=W["Foot_shaped_seated_wood_arch_tenon_"+q]
            for i in (-1,1):
                K=W["Foot_independent_real_open_shoe_channel_cheek_"+q+"_"+str(i)][:,0]
                u=B[:,0].max() if i>0 else B[:,0].min()
                delta=(K.min()-u) if i>0 else (u-K.max())
                if not 2.19<delta<2.29:raise ValueError("real heel tenon is not contained in floor shoe")
                F.append(float(delta))
            if abs(A[:,2].min())>.001:raise ValueError("four separate shoes need exact common grounded contacts")
            frame.append((float(A[:,0].min()),float(A[:,0].max()),float(A[:,1].min()),float(A[:,1].max())))
    H=[];S=[];blocks=[]
    for i,x in enumerate(TOYS):
        j="Toy"+str(i)+"_";w=j+"closed_true_woven_crossbar_wrap"
        a=r(w,(x,0.,CZ),(0.,1.,0.),20.)
        b=r(TOPBAR,(x,0.,CZ),(0.,1.,0.),20.)
        if a is None or b is None or not 1.55<a[1]-b[1]<1.64:
            raise ValueError("strap wrap cannot be just a separate circle floating next to beam")
        H.append(float(a[1]-b[1]))
        a=W[j+"real_short_woven_captured_pendant_tab"]
        if not CZ-12.<a[:,2].max()<CZ-11.0:
            raise ValueError("top of actual short drop is not sewn to counter loop")
        W0=np.concatenate([p for n,p in W.items() if n.startswith(j)])
        blocks.append(W0)
        for t in np.linspace(-math.radians(20.),math.radians(22.),41):
            q=swing_points(W0,t)
            S.append(float(q[:,2].min()-W[MAT][:,2].max()))
    if min(S)<245.:raise ValueError("suspended pendant interferes with actual geometric mat")
    dx=[float(b[:,0].min()-a[:,0].max()) for a,b in zip(blocks,blocks[1:])]
    if min(dx)<36.:raise ValueError("independent moving pendant shapes collide")
    if r("Toy2_wood_halo_with_real_continuous_through_grasp_opening",(TOYS[2],-16.,348.30),(0.,1.,0.),35.) is not None:
        raise ValueError("large true wooden hollow grasp opening paved over")
    P=W[MAT]
    if W[MAT][:,2].min()<0. or P[:,0].max()>236.1 or P[:,0].max()+3.3>min(z[0] for z in frame if z[0]>0.):
        raise ValueError("mat needs independent usable area between four feet")
    return {"original_hardware_inner_crown_clearance_mm":[round(v,5) for v in R],
            "both_real_mated_laminated_crown_sections_mm":[round(v,5) for v in L],
            "real_foot_tenon_side_gap_min_mm":round(min(F),6),
            "four_genuine_coplanar_sole_contact_surfaces":True,
            "three_actual_short_hanger_radial_clearances_mm":[round(v,6) for v in H],
            "independent_swing_witness_angles_sampled_each":41,
            "smallest_actual_mat_above_clearance_mm":round(min(S),5),
            "moving_pendant_pair_clear_spans_mm":[round(v,5) for v in dx],
            "true_independent_hollow_grasp":True,"dry_geometry_and_photo_poses_only_no_child_safety_validation":True}
def verify(label):
    O={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(O)!=EXPECTED or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in bpy.context.scene.objects):
        raise ValueError("asset-only independent meshes "+str(len(O)))
    S=[];W={}
    for n,o in O.items():
        b=bmesh.new()
        try:
            b.from_mesh(o.data);b.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in b.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
            e=sum(not E.is_manifold for E in b.edges);v=b.calc_volume(signed=True)
            area=min((f.calc_area() for f in b.faces),default=0.)
            floor=1.e-9 if n.startswith("Arch_continuous_real_bent_laminated_ash_ply_") else 1.e-14
            if e or v<=0. or area<floor or not o.data.uv_layers:
                raise ValueError(f"{n}: open={e}, volume={v}, minface={area}, UV={len(o.data.uv_layers)}")
            E=len(b.verts)-len(b.edges)+len(b.faces)
            if (n.startswith(("Crown_independent_true_axial_journal","Crown_true_thin_bronze_outer_joint","Mat_real_separate_moss")) or
                "closed_true_woven_crossbar" in n or "wood_halo_with_real" in n) and E!=0:
                raise ValueError("literal sleeve, loop or hollow grasp not open "+n)
            W[n]=np.array([tuple(float(t)*1000. for t in q.co) for q in b.verts])
            S.append((n,len(b.verts),raw,round(v,15)))
        finally:b.free()
    return {"format":label,"parts":S,"actual_pendant_arch_and_mat_geometry":witness(W,lambda n,p,d,L:cast(O[n],p,d,L)),"passed":True}
def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H094 Acorn Crossing")]
        if len(I)!=8 or any(not q.packed_file for q in I):raise ValueError("eight internally packed PBR images")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=8 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("eight embedded images and actual asset-only meshes")
    print("H094 QA "+json.dumps(R),flush=True)

CAM={
 "hero":((.661,-.832,.651),(0.,-.024,.221),.984,.89),
 "front":((.009,-.976,.357),(0.,-.021,.236),.793,.875),
 "reach":((.401,-.742,.139),(.003,-.009,.217),.927,.87),
 "toys":((.115,-.731,.484),(-.001,.006,.385),.475,.82),
 "swing":((.469,-.696,.554),(.01,-.005,.235),.961,.90),
 "join":((.648,-.269,.627),(.255,-.003,.470),.188,1.01),
 "feet":((.608,-.548,.227),(.267,-.274,.063),.335,.87),
 "mat":((.367,-.349,.845),(.0,.000,.011),.779,.92)}
def tr(x,y,z):return Matrix.Translation(Vector((x*.001,y*.001,z*.001)))
def pose(sc,v):
    if v=="swing":
        for o in sc.objects:
            if o.type=="MESH" and o.name.startswith(("Toy0_","Toy1_","Toy2_")):
                i=int(o.name[3]);q=(20.6,-17.4,10.3)[i]
                A=tr(0.,0.,CZ)@Matrix.Rotation(math.radians(q),4,"X")@tr(0.,0.,-CZ)
                o.matrix_world=A@o.matrix_world
    if v=="mat":
        for o in sc.objects:
            if o.type=="MESH" and not o.name.startswith("Mat_"):o.hide_render=True
def photo(c,v):
    floor=mat("Photo only warm lichen charcoal matte floor",.882,(.138,.158,.130))[0]
    wall=mat("Photo only dry and understated toasted-grey background",.889,(.223,.207,.176))[0]
    bx(c,"Photo only endless muted warm ground under actual grounded pads",-2450.,2410.,-2580.,2550.,-35.,-.13,91.4,floor)
    bx(c,"Photo only soft broad reading room wall behind crown joints",-1870.,1870.,622.,693.,-1.1,1080.,18.6,wall)
    if v in ("hero","swing","front"):
        rug=mat("Photo only deep muted weathered shell backdrop skirting",.827,(.201,.223,.174))[0]
        bx(c,"Photo only shallow matte trim at quiet room wall foot",-1880.,1880.,601.,626.,.11,47.20,9.78,rug)
def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view);bpy.context.view_layer.update()
    photo(collection("Photo only • shaded home and normal clear space under soft pendant",sc.collection),a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=10
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    p,t,z,r=CAM[a.view]
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*r)
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.20
    sc.world=bpy.data.worlds.new("Photo only natural soft neutral morning light")
    sc.world.use_nodes=True
    q=sc.world.node_tree.nodes["Background"];q.inputs["Color"].default_value=(.524,.509,.475,1.);q.inputs["Strength"].default_value=.367
    for n,P,w,W,H,c,K in (
         ("warm slate window following curved ash laminations",(-.593,-.539,.920),118.,.431,.551,(1.,.933,.814),(-.029,-.007,.243)),
         ("short daylight rim on real wide pendant ties",(.656,-.023,.642),48.,.318,.430,(.811,.935,1.),(.132,.035,.289)),
         ("backs of legs and light quilt support without flattening",(.104,.535,.734),86.,.427,.348,(1.,.884,.729),(-.025,.035,.225)),
         ("mild fill underneath sparing the deeper green felt",(-.241,-.531,.261),12.7,.295,.321,(.933,.907,.862),(0.,-.041,.234))):
        bpy.ops.object.light_add(type="AREA",location=P);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=W;o.data.size_y=H;o.data.color=c;aim(o,K)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
