"""H089 • Saffronseed, original hand-operated flexible cat teaser wand.
An oiled elm handle, continuously tapered flexible rod, captured bronze tip
eye, three-start elastic jacket and soft sewn felt seed lure are actual
independent meshes. The deflected display is an alternate photographic pose,
not a force, longevity, production or pet-safety claim. No cat or stand is
bundled with the asset.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png
from h002_boot_jack import blank,flat,rounded
from h004_house_number import circle,annulus

ID="H089"
REFS=("https://catdancer.com/product/cat-charmer/",
      "https://www.kongcompany.com/connects-angler-door-teaser/",
      "https://go-cat.com/product/da-bird/")
VIEWS=("hero","swing","profile","handle","tip","lure","braid","seat")
EXPECTED=55
GRIP="Grip_continuous_elm_shell_with_measured_blind_rod_seat"
ROD="Wand_continuous_tapered_resilient_graphite_sage_rod"
TIP="Tip_captured_bronze_true_axial_bore_link_eye"
UPPER="Link_integral_soft_braided_return_through_tip_eye"
CORE="Elastic_continuous_low_visibility_dark_oat_core"
LOWER="Elastic_terminating_soft_closed_hitch"
SEED="Lure_separate_integral_cloth_body_bight"
TAIL_A="Lure_sealed_saffron_main_bamboo_felt_core"
CZ=116.
EYE=(487.8,0.,253.7);EYE_R=4.59;EYE_I=2.80;EYE_HALF=1.19
T0=(496.19,0.,253.7)
T1=(538.27,20.41,53.55)
SEED_C=(538.27,20.41,45.87)
BEND_Y=51.8
SWING=math.radians(-37.5)
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","swing","profile","handle","tip","lure","braid","seat"),default="hero")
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
    # Native build stores explicitly positively oriented faces even on
    # separate connected needles and on the thinnest portal and guide parts.
    U=faces_to_uv(V,F) if uv is None else uv
    Q,U=outward(n,V,F,U)
    me=bpy.data.meshes.new(n+" / mm authored editable")
    me.from_pydata([tuple(float(t)*.001 for t in p) for p in V],[],Q);me.update()
    L=me.uv_layers.new(name="UVMap")
    for p,W in zip(me.polygons,U,strict=True):
        for i,w in zip(p.loop_indices,W,strict=True):L.data[i].uv=w
        p.use_smooth=bool(smooth and len(p.vertices)==4)
    o=bpy.data.objects.new(n,me);c.objects.link(o);me.materials.append(m)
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
def turn(c,n,P,m,origin=(0.,0.,116.),N=72):
    # stations (axis-x, physical radius-Y, radius-Z); zero-radius terminals
    # are individual cap vertices, not coincident stacked circle triangles.
    V=[];F=[];U=[];R=[]
    for x,a,b in P:
        J=[]
        for i in range(N if min(a,b)>0. else 1):
            q=math.tau*i/N
            J.append(len(V));V.append((origin[0]+x,origin[1]+a*math.cos(q),origin[2]+b*math.sin(q)))
        R.append(J)
    def face(q):
        F.append(tuple(q))
        # Axial face UVs follow the elm grain, radial closing and bore lands
        # reserve an alternate nonzero UV patch.
        a=[V[k] for k in q]
        if max(p[0] for p in a)-min(p[0] for p in a)<.04:
            U.append(tuple((.5+y/35.,.5+(z-origin[2])/35.) for x,y,z in a))
        else:
            v=np.unwrap([math.atan2(z-origin[2],y-origin[1]) for x,y,z in a])/math.tau
            U.append(tuple((x/123.,.5+float(t)) for (x,y,z),t in zip(a,v)))
    for a,b in zip(R,R[1:]):
        for i in range(N):
            j=(i+1)%N
            if len(a)==1:face((a[0],b[j],b[i]))
            elif len(b)==1:face((a[i],a[j],b[0]))
            else:face((a[i],a[j],b[j],b[i]))
    if len(R[0])>1 and len(R[-1])>1:
        for i in range(N):
            j=(i+1)%N;face((R[-1][i],R[-1][j],R[0][j],R[0][i]))
    return mesh(c,n,V,F,m,U,smooth=True)
def o_tube(c,n,Q,R,m,N=14):
    V,F=tube_v(Q,R,N)
    return mesh(c,n,V,F,m,smooth=True)
def ctube(c,n,P,R,m,N=14):
    Q=np.asarray(P,dtype=float);K=len(Q)
    T=norm(np.roll(Q,-1,axis=0)-np.roll(Q,1,axis=0))
    # Loops are planar; a constant plane normal avoids frame flips at return.
    Z=norm(np.cross(Q[0]-Q[K//4],Q[K//2]-Q[K//4]));B=norm(np.cross(T,Z))
    A=np.arange(N)*math.tau/N
    V=(Q[:,None,:]+R*(np.sin(A)[None,:,None]*Z[None,None,:]+np.cos(A)[None,:,None]*B[:,None,:])).reshape((-1,3)).tolist()
    F=[]
    for i in range(K):
        k=(i+1)%K
        for j in range(N):
            q=(j+1)%N;F.append((i*N+j,i*N+q,k*N+q,k*N+j))
    return mesh(c,n,V,F,m,smooth=True)
def qellipse(P,a,b,u=(1.,0.,0.),v=(0.,1.,0.),N=96):
    p=np.asarray(P);u=np.asarray(u);v=np.asarray(v)
    return [tuple(p+u*a*math.cos(q)+v*b*math.sin(q)) for q in np.arange(N)*math.tau/N]

def rod_path():
    return spline(((105.42,0.,CZ),(124.14,0.,CZ),(154.28,-.2,116.23),(217.11,-.42,125.43),
                   (287.69,-.34,154.29),(367.76,.12,194.55),(435.92,.21,229.04),
                   (468.65,.04,245.36),(479.29,0.,250.37)),16)
def rod_radius(P):
    return np.interp(P[:,0],(105.42,128.4,195.73,293.32,389.11,479.29),(3.08,3.03,2.66,2.16,1.64,1.31))
def tip_shape(c,M):
    wood,sage,bronze,elm,pale,saffron,smoky,cord=M
    D=np.array((.905,0.,.425));B=np.array((-.425,0.,.905));p=np.array((463.96,.03,243.18))
    def ts(n,S,m):
        # Work in the boot's actual reconstructed axis, including two literal
        # open ends around the main tapered shaft.
        v=[];f=[];K=64;S=list(S)
        for x,r in S:
            for j in range(K):
                a=j*math.tau/K;v.append(tuple(p+x*D+r*math.cos(a)*np.array((0.,1.,0.))+r*math.sin(a)*B))
        for i in range(len(S)):
            k=(i+1)%len(S)
            for j in range(K):
                d=(j+1)%K;f.append((i*K+j,i*K+d,k*K+d,k*K+j))
        return mesh(c,n,v,f,m,smooth=True)
    ts("Tip_formed_sage_strain_relief_open_at_both_ends",
       ((-.36,2.03),(.02,2.67),(2.85,2.88),(4.2,3.43),(15.74,4.02),(17.01,3.55),
        (16.95,2.30),(10.55,1.93),(.59,1.95)),sage)
    ts("Tip_independent_tiny_bronze_captured_head_ferrule",
       ((15.8,3.18),(16.67,4.12),(19.62,4.06),(21.53,3.25),(21.2,2.17),(16.56,2.21)),bronze)
    ts("Tip_rounded_rolled_bronze_ring_socket_neck",
       ((19.95,2.78),(20.36,3.15),(21.12,3.43),(22.46,3.05),(22.88,2.23),(22.79,1.04),(20.07,1.02)),bronze)
    x,y,z=EYE
    ins(c,TIP,annulus(0.,0.,EYE_R,EYE_I,-EYE_HALF,EYE_HALF,n=112),bronze,
        lambda a,b,d:(x+a,y+d,z+b))
def grip(c,M):
    wood,sage,bronze,elm,pale,saffron,smoky,cord=M
    P=((-2.86,0.,0.),(-2.26,4.21,3.93),(-.36,8.7,8.19),(2.47,10.82,9.22),
       (8.49,12.01,9.57),(18.31,12.94,10.16),(29.18,13.28,10.55),(47.22,13.66,10.81),
       (62.64,13.15,10.54),(75.61,12.41,9.84),(91.39,10.33,8.17),(104.71,8.59,7.2),
       (114.26,7.52,6.74),(122.56,6.18,6.15),(122.89,5.69,5.7),(122.91,3.69,3.69),
       (121.7,3.4,3.4),(100.31,3.40,3.43),(99.54,3.03,3.07),(99.54,0.,0.))
    turn(c,GRIP,P,wood)
    turn(c,"Grip_independent_soft_throat_lip_open_ferrule",
         ((115.8,6.79,6.43),(116.68,7.25,6.82),(120.0,7.05,6.71),(122.50,6.92,6.86),
          (125.14,5.41,5.53),(125.73,4.59,4.61),(125.76,3.52,3.54),(120.82,3.54,3.55),(116.28,4.46,4.43)),sage)
    turn(c,"Grip_lipped_low_aged_bronze_band_at_the_wood_transition",
         ((112.54,7.65,6.95),(113.12,7.88,7.03),(114.16,7.85,7.02),(115.71,7.65,6.96),
          (116.02,7.24,6.52),(112.72,7.27,6.51)),bronze)
    turn(c,"Grip_gently_raised_moss_tail_cushion",
         ((3.71,10.21,9.05),(4.22,11.47,9.92),(6.16,11.78,9.91),(9.84,12.33,10.03),(10.91,12.41,10.05),
          (11.43,12.39,10.01),(11.52,11.56,9.27),(4.1,10.59,8.87)),sage)
    for j in range(8):
        x=27.31+6.36*j
        a,b=(13.08+.52*math.sin((j+.3)*math.pi/8.),10.29+.56*math.sin((j+.55)*math.pi/8.))
        # Small separate tactile crowns are inset on two sides, not stacked full-width rings.
        for s in (-1,1):
            Q=[(x+s*.42*math.sin(t),s*a*math.cos(t),CZ+b*math.sin(t))
               for t in np.linspace(-.54,.54,13)]
            o_tube(c,"Grip_subtle_side_tactile_inlay_"+str(j)+"_"+str(s),Q,.54,elm,12)
def tether():
    x,y,z=T1
    Q=spline((T0,(505.29,-1.72,250.14),(516.78,-2.14,232.29),(529.17,.11,199.42),
              (534.36,10.12,156.09),(531.88,17.45,112.95),(530.06,19.81,74.09),
              (x-4.10,y,z)),27)
    return Q
def links(c,M):
    wood,sage,bronze,elm,pale,saffron,smoky,cord=M
    x,y,z=EYE
    ctube(c,UPPER,qellipse((x+3.94,y,z),4.45,4.21),.679,cord,16)
    Q=tether();U,T,N,B=grads(Q);o_tube(c,CORE,Q,.87,cord,16)
    S=np.r_[0.,np.linalg.norm(np.diff(Q,axis=0),axis=1).cumsum()]
    for j,m in enumerate((pale,elm,cord)):
        q=math.tau*(S/6.72+j/3.)
        P=U+.775*(N*np.cos(q)[:,None]+B*np.sin(q)[:,None])
        o_tube(c,"Elastic_independent_braided_counterline_"+str(j),P,.147,m,8)
    x,y,z=T1
    ctube(c,LOWER,qellipse((x,y,z),4.10,3.60),.62,cord,16)
    x,y,z=SEED_C
    ctube(c,SEED,qellipse((x+2.87,y,z),4.80,10.80,(1.,0.,0.),(0.,0.,1.)),.74,smoky,16)
    # Seven short wraps are physical continuous loops on elastic, not drawn bands.
    for top in (True,False):
        m=5 if top else len(Q)-7
        for i in range(5):
            k=m+i if top else m-i
            f=np.arange(46)*math.tau/46
            P=[U[k]+1.205*(N[k]*math.cos(t)+B[k]*math.sin(t)) for t in f]
            o="Link_" if top else "Elastic_"
            ctube(c,o+"captured_soft_wrapping_stitch_"+str(i),P,.243,cord,10)

def fabric(c,n,Z,m):
    # Felt sections describe a stitched taper in real geometry, not alpha cards.
    V=[];F=[];U=[];R=[];N=58
    X,Y,_=SEED_C
    for z,x,y,w,d,theta in Z:
        q=[]
        for i in range(N if min(w,d)>0 else 1):
            a=i*math.tau/N;u=w*math.cos(a);v=d*math.sin(a);p=math.radians(theta)
            q.append(len(V));V.append((X+x+u*math.cos(p)-v*math.sin(p),Y+y+u*math.sin(p)+v*math.cos(p),z))
        R.append(q)
    for i,(a,b) in enumerate(zip(R,R[1:])):
        for k in range(N):
            l=(k+1)%N
            if len(a)==1:f=(a[0],b[l],b[k])
            elif len(b)==1:f=(a[k],a[l],b[0])
            else:f=(a[k],a[l],b[l],b[k])
            F.append(f);U.append(tuple((.515+(V[j][0]-X)/83.,.43+V[j][2]/115.) for j in f))
    return mesh(c,n,V,F,m,U,smooth=True)
def lure(c,M):
    wood,sage,bronze,elm,pale,saffron,smoky,cord=M
    P=((44.58,1.18,.2,0.,0.,0.),(43.95,.91,.12,4.76,3.26,0.),(40.97,.83,.08,7.5,5.0,-4.4),
       (32.24,.16,-.03,11.88,7.22,-7.3),(19.14,-.8,.1,13.19,8.28,-6.4),
       (8.47,-.31,.59,11.52,7.08,1.22),(-2.23,1.13,1.26,7.43,4.93,9.73),
       (-9.92,2.83,1.41,3.77,2.68,12.92),(-13.70,3.68,1.47,.88,.73,18.0),(-14.09,3.95,1.49,0.,0.,22.6))
    fabric(c,TAIL_A,P,saffron)
    for s in (-1,1):
        for j,(m,d,e) in enumerate(((smoky,1.,1.),(pale,.79,.75),(sage,.64,.64))):
            q=((38.-2*j,s*4.6,-.1+j*2.,0.,0.,0.),(32.-2*j,s*(10.58+1.9*j),-.02+j*1.2,4.51,1.53,s*19.5),
               (24.4-3*j,s*(20.2*d+3.7),.85+j*1.4,6.90*d,2.1,s*17.9),
               (12.56-4*j,s*(26.9*d+5.27),2.13+j*.92,7.68*d,2.2,s*15.3),
               (1.06-4*j,s*(31.76*e+4.82),3.47+j*2.2,5.47*d,1.55,s*9.3),
               (-11.43-2*j,s*(34.9*e+4.46),5.82+j*2.49,3.07*d,.91,s*-1.63),
               (-19.08-j,s*(36.51*e+4.38),7.08+j*3.5,1.18*d,.49,s*-10.41),
               (-21.84-j,s*(36.83*e+4.71),7.51+j*3.92,0.,0.,s*-19.60))
            fabric(c,"Lure_independent_felt_petal_"+str(s)+"_"+str(j),q,m)
    X,Y,Z=SEED_C
    for s in (-1,1):
        P=spline(((X+1.21,Y+s*2.84,43.18),(X-1.14,Y+s*5.08,38.17),(X-2.8,Y+s*7.02,28.67),
                  (X-2.33,Y+s*8.29,19.02),(X-1.41,Y+s*7.27,9.62),(X+1.41,Y+s*5.02,.38),
                  (X+3.26,Y+s*2.69,-8.11),(X+3.72,Y+s*1.60,-12.91)),14)
        o_tube(c,"Lure_recessed_shaped_cloth_center_seam_"+str(s),P,.46,smoky,10)
        V=[];F=[]
        A=np.r_[0.,np.linalg.norm(np.diff(P,axis=0),axis=1).cumsum()]
        for z in np.arange(5.08,A[-1]-.51,3.03):
            i=int(np.argmin(np.abs(A-z)));p=P[i].copy();p[1]+=s*.35
            Q=(p+(-.78,-s*.17,-1.06),p+(-.39,s*.32,-.55),p+(.29,s*.38,.57),p+(.72,-s*.19,1.0))
            vv,ff=tube_v(Q,.133,8);j=len(V);V.extend(vv);F.extend(tuple(k+j for k in u) for u in ff)
        mesh(c,"Lure_actual_sewn_raised_lockstitch_crowns_"+str(s),V,F,pale,smooth=True)
    # Two lightly crimped woven trailing tapes, entirely sewn at the tapered cloth body.
    for s in (-1,1):
        P=((9.8,2.2+s*2.81,2.46,0.,0.,0.),(4.8,4.6+s*3.23,4.52,2.73,.64,s*9.7),
           (-4.8,6.95+s*4.12,9.8,3.21,.64,s*22.34),(-12.82,7.9+s*5.5,12.4,3.06,.71,s*39.7),
           (-22.38,7.12+s*8.10,13.46,2.42,.61,s*18.94),(-29.11,5.96+s*11.41,11.41,1.34,.52,s*5.78),
           (-32.28,5.29+s*13.3,9.27,0.,0.,0.))
        fabric(c,"Lure_independent_cinnamon_trailing_woven_tape_"+str(s),P,elm)
def product(c,M):
    grip(collection("01 • Real blind-seated elm handle, soft grip and lip",c),M)
    P=rod_path()
    o_tube(collection("02 • Continuously tapered flexible rod",c),ROD,P,rod_radius(P),M[1],22)
    tip_shape(collection("03 • Two open tapered strain relief fittings and captured eye",c),M)
    links(collection("04 • Braided elastic tether, actual soft loops and wraps",c),M)
    lure(collection("05 • Soft layered saffronseed lure with actual seam crowns",c),M)

def pbr(N,k):
    rng=np.random.default_rng(294116+k*39881);X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(rng,9,N);b=lattice(rng,38,N);c=lattice(rng,119,N);d=lattice(rng,186,N)
    if k==0:
        q=math.tau*(44.*Y+.17*a+.031*b+.31*np.sin(math.tau*(1.38*X+2.9*Y)))
        hi=np.maximum(0.,np.cos(q))**7
        L=.064*a+.073*b+.052*c-.212*hi+.022*d;C=(.553,.327,.179)
    elif k==1:
        q=math.tau*(94.*Y+.11*b+.068*a)
        L=.041*a+.043*b+.056*c+.037*d+.029*np.sin(q);C=(.281,.363,.296)
    elif k==2:
        q=math.tau*(109.*Y+4.9*X+.18*b+.15*a)
        L=.067*a+.082*b+.066*c+.061*d+.073*np.cos(q);C=(.648,.458,.267)
    else:
        q=math.tau*(119.*X-9.*Y+.072*b+.108*a)
        L=.045*a+.056*b+.103*c+.065*d+.094*np.cos(q);C=(.526,.331,.207)
    Y0=L*(.209 if k>=2 else .134);dy,dx=np.gradient(Y0)
    z=np.sqrt(1.+(dx*4.87)**2+(dy*4.87)**2);C=np.asarray(C)
    rgb=C[None,None,:]*(.973+L[:,:,None])
    nm=np.stack((.5-2.435*dx/z,.5+2.435*dy/z,.5+.5/z),axis=-1)
    return [np.clip(q,0.,1.).astype(np.float32) for q in (rgb,nm)]
def mapped(out,n,rough,c,k):
    m,b=mat(n,rough,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as p:
        for A,B in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(p)/("H089_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H089 Saffronseed "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.59
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m
def materials(out):
    wood=mapped(out,"H089 linear pores and oiled warm elm handheld grip",.481,(.553,.327,.179),0)
    sage=mapped(out,"H089 warmly muted moss green flexible polymer",.512,(.281,.363,.296),1)
    bronze=mat("H089 antique dark honey bronze sleeve and rounded eye",.408,(.415,.289,.145),.68)[0]
    elm=mapped(out,"H089 cinnamon wool fibers and cloth control inlay",.805,(.526,.331,.207),3)
    pale=mat("H089 pale unbleached oatmeal thread and thin felt layer",.810,(.545,.425,.268),.021)[0]
    saffron=mapped(out,"H089 saffron colored brushed wool body",.843,(.648,.458,.267),2)
    smoky=mat("H089 quiet charcoal russet felt wing",.822,(.246,.167,.114),.021)[0]
    cord=mat("H089 deep warm chestnut rubberized braided cord",.664,(.19,.142,.102),.016)[0]
    return wood,sage,bronze,elm,pale,saffron,smoky,cord
def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H089 Saffronseed • flexible soft felt cat teaser wand",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original oiled elm, tapered flexible rod, true end eye, visible elastic and independently sewn felt lure. No animal or stand exported."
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











def length(P):return float(np.sum(np.linalg.norm(np.diff(np.asarray(P),axis=0),axis=1)))
def ez(x):
    a=np.clip((np.asarray(x)-126.)/337.33,0.,1.)
    return a*a*(3.-2.*a)
def bending_drop():
    a=rod_path();w=ez(a[:,0]);T=length(a);L,H=-29.0,.1
    for _ in range(38):
        q=(L+H)*.5;P=a+w[:,None]*np.array((0.,BEND_Y,q))[None,:]
        if length(P)>T:H=q
        else:L=q
    return (L+H)*.5
def pivot_deflection(P,delta):
    f=np.asarray(P)-np.asarray(T0)
    sin,cos=math.sin(SWING),math.cos(SWING)
    return np.asarray(T0)+delta+np.array((f[0],cos*f[1]-sin*f[2],sin*f[1]+cos*f[2]))
def near(A,B):
    return math.sqrt(min(float(np.min(np.sum((a[:,None,:]-B[None,:,:])**2,axis=2)))
                         for a in np.array_split(A,max(1,len(A)//78))))
def evidence(W,ray):
    def r(n,p,v,L=25.):
        q=ray(n,p,v,L)
        return np.asarray(q) if q is not None else None
    o=r(GRIP,(135.6,.121,CZ+.083),(-1.,0.,0.),38.4)
    if o is None or abs(o[0]-99.54)>.025:raise ValueError("rod blind seat not machined into elm")
    A=r(GRIP,(113.99,.19,CZ+.032),(0.,1.,0.),6.)
    B=r(ROD,(113.99,.19,CZ+.032),(0.,1.,0.),4.)
    if A is None or B is None or not .282<A[1]-B[1]<.41:
        raise ValueError("rod housing clearance not physical")
    P=rod_path();t=rod_radius(P)
    a=W[ROD];insert=122.91-a[:,0].min();blind=a[:,0].min()-o[0]
    if not 17.2<insert<17.7 or not 5.73<blind<5.99:
        raise ValueError("rod actual inserted length and blind-end gap")
    x,y,z=EYE
    if r(TIP,(x+.041,-4.,z+.67),(0.,1.,0.),8.) is not None:
        raise ValueError("captured end eye is not a literal through opening")
    w=r(TIP,(x+.034,-5.,z+3.52),(0.,1.,0.),10.)
    if w is None or abs(w[1]+EYE_HALF)>.01:raise ValueError("wall of bronze eye missing")
    L=W[UPPER];a=L[np.abs(L[:,1])<=EYE_HALF+.053];rad=np.linalg.norm(a[:,(0,2)]-np.array((x,z)),axis=1)
    middle=rad<.5*(EYE_R+EYE_I)
    gap0=min(float(EYE_I-rad[middle].max()),float(rad[~middle].min()-EYE_R))
    if gap0<.5 or not (middle.any() and (~middle).any()):
        raise ValueError("top soft loop must cross exactly inside and outside the eye")
    # The partner loops include full low and high side loops; every exposed
    # vertex from one is checked against the other sampled physical loop.
    S=W[SEED];R=W[LOWER];B0=np.array(T1)
    f=S[np.abs(S[:,2]-B0[2])<.811]
    s=(f-B0)[:,:2];Q=np.hypot(s[:,0]/4.10,s[:,1]/3.60)
    gap1=near(R,S)
    if len(f)<70 or not (np.any(Q<.65) and np.any(Q>1.23)) or gap1<.39:
        raise ValueError("lower pair needs distinct physical links, not overlapping or unthreaded: "+str((len(f),gap1)))
    for i in (2,44,92,139):
        a0=tether()[i]
        o=r(CORE,tuple(a0+np.array((0.,-1.7,0.))),(0.,1.,0.),3.2)
        if o is None or not .5<np.linalg.norm(o-a0)<1.11:
            raise ValueError("continuous round elastic core geometry not present")
    L0=tether();D=np.array((0.,BEND_Y,bending_drop()))
    E=np.array([pivot_deflection(a,D) for a in L0]);F=P+ez(P[:,0])[:,None]*D[None,:]
    if abs(length(E)-length(L0))>.001 or abs(length(F)-length(P))>.005:
        raise ValueError("photographed arc must preserve rod and elastic line path lengths")
    if W[TAIL_A][:,2].max()<S[:,2].min()+5. or near(S,W[TAIL_A])>.9:
        raise ValueError("cloth loop must actually seat in sewn lure core, not float")
    return {"positive_handle_seat_wall_clear_radial_mm":round(float(A[1]-B[1]),6),
            "actual_rod_insert_mm":round(float(insert),6),"actual_blind_end_gap_mm":round(float(blind),6),
            "top_through_bronze_eye_link_min_gap_mm":round(gap0,6),
            "actual_soft_link_pair_min_surface_gap_sample_mm":round(gap1,6),
            "soft_braided_core_mid_path_measured_mm":round(length(L0),6),
            "flexible_rod_real_taper_radii_mm":[float(t[0]),float(t[-1])],
            "true_rod_centerline_mm":round(length(P),6),"photo_bend_tip_real_xyz_mm":[round(float(x),6) for x in D],
            "tether_and_rod_arc_length_preserved_in_flex_photo":True}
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
            open0=sum(not E.is_manifold for E in b.edges);v=b.calc_volume(signed=True)
            ar=min((f.calc_area() for f in b.faces),default=0.)
            if open0 or v<=0. or ar<1.e-14 or not o.data.uv_layers:raise ValueError(f"{n}: open={open0}, volume={v}, minface={ar}, UV={len(o.data.uv_layers)}")
            Z=len(b.verts)-len(b.edges)+len(b.faces)
            if n in (TIP,UPPER,LOWER,SEED) and Z!=0:
                raise ValueError("should be open and continuously captured "+n)
            if n in (GRIP,ROD,CORE,TAIL_A) and Z!=2:
                raise ValueError("blind seat or continuous closed structural envelope lost "+n)
            W[n]=np.array([tuple(float(t)*1000. for t in q.co) for q in b.verts])
            R.append((n,len(b.verts),raw,round(v,14)))
        finally:b.free()
    return {"format":label,"parts":R,"geometry":evidence(W,lambda n,p,d,L:cast(O[n],p,d,L)),"passed":True}
def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H089 Saffronseed")]
        if len(I)!=8 or any(not q.packed_file for q in I):raise ValueError("eight internally packed original PBR maps")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=8 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("eight embedded images and actual asset-only parts")
    print("H089 QA "+json.dumps(R),flush=True)

def pose(sc,view):
    if view=="seat":
        for o in sc.objects:
            if o.type=="MESH" and not o.name.startswith("Grip_"):o.location.x+=.048
    if view!="swing":return
    D=np.array((0.,BEND_Y,bending_drop()))
    for o in sc.objects:
        if o.type!="MESH":continue
        n=o.name
        if n==ROD:
            for p in o.data.vertices:
                q=p.co*1000.;w=float(ez(q.x))
                p.co=Vector(tuple(float(x)*.001 for x in (np.asarray(tuple(q))+w*D)))
        elif n.startswith("Tip_") or n==UPPER:
            for p in o.data.vertices:
                q=np.asarray(tuple(p.co))*1000.
                p.co=Vector(tuple(float(x)*.001 for x in (q+D)))
        elif n.startswith(("Lure_","Elastic_","Link_captured_")):
            for p in o.data.vertices:
                u=pivot_deflection(tuple(p.co*1000.),D)
                p.co=Vector(tuple(float(x)*.001 for x in u))
        o.data.update()
CAM={
 "hero":((.811,-.723,.450),(.278,.004,.106),.660,.88),
 "swing":((.779,-.689,.521),(.286,-.027,.099),.721,.86),
 "profile":((.287,-.899,.169),(.282,.014,.108),.647,.77),
 "handle":((.232,-.226,.248),(.055,.002,.119),.179,.88),
 "tip":((.546,-.143,.324),(.483,.009,.246),.081,.95),
 "lure":((.602,-.149,.146),(.539,.022,.010),.134,1.04),
 "seat":((.239,-.191,.222),(.127,.000,.116),.142,.91)}
def camera(v):
    if v!="braid":return CAM[v]
    q=tether()[115]*.001
    return (tuple(q+(.038,-.094,.026)),tuple(q),.035,.89)
def photo(c,v):
    d=mat("Photo only slate green–umber matte dark sweep",.92,(.108,.133,.117))[0]
    bx(c,"Photo only sweeping color terrace under suspended wool focal point",-1420.,1440.,-1460.,1430.,-61.1,-49.3,17.4,d)
    if v not in ("hero","swing","profile"):return
    d=mat("Photo only low reflection warm charcoal wool padded holder",.9,(.081,.104,.084))[0]
    b=mat("Photo only satin charcoal oxide pin column",.58,(.101,.121,.094),.28)[0]
    for x,w,a in ((36.42,13.72,105.55),(85.6,14.41,106.39)):
        rz(c,"Photo only discreet upright support "+str(x),x,0.,-48.88,a-1.7,3.66,0.,b,N=42)
        bx(c,"Photo only low felt saddle crosses underneath the handle "+str(x),x-6.42,x+6.42,-5.41,5.41,a-1.9,a,3.12,d)
        rz(c,"Photo only silhouette footing "+str(x),x,0.,-49.45,-47.17,w,0.,d,N=64)
def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view);bpy.context.view_layer.update()
    photo(collection("Photo only • warm domestic product views and flexible demonstration",sc.collection),a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=10
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.29
    sc.world=bpy.data.worlds.new("Photo only subdued natural charcoal morning light");sc.world.use_nodes=True
    q=sc.world.node_tree.nodes["Background"]
    q.inputs["Color"].default_value=(.534,.494,.438,1.);q.inputs["Strength"].default_value=.34
    for n,P,w,W,H,c,K in (
         ("west facing warm oblique felt side window",(.326,-.422,.547),62.1,.378,.335,(1.,.894,.781),(.282,.005,.145)),
         ("short cool luminous edge runs down the cord and cloth tips",(.682,.102,.364),39.2,.168,.221,(.807,.934,1.),(.46,.020,.195)),
         ("warm secondary glare restrained to wood and satin copper",(-.091,-.052,.287),15.8,.221,.165,(1.,.919,.827),(.112,.001,.118)),
         ("quiet broad fill across taper and separated dangling lure",(.277,.339,.422),20.7,.244,.343,(.965,.942,.889),(.364,.013,.166))):
        bpy.ops.object.light_add(type="AREA",location=P);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=W;o.data.size_y=H;o.data.color=c;aim(o,K)
    p,t,z,ratio=camera(a.view)
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*ratio)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
