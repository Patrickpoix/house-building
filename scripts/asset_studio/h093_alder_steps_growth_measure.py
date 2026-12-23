"""H093 • Alder Steps, original wall-mounted household growth measure.
Metric geometry spans 50–175 cm from the same model datum as a captured
sliding headpiece and a folding horizontal reading arm. Distinct engraved-look
solid face marks, continuous captive guide rail and actual wall keyholes.
No diagnosis, clinical accuracy, certification, mounting-load or fit claim.
The innocuous lab reference in one photo is not part of either export.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png
from h002_boot_jack import blank,flat,rounded
from h004_house_number import circle,annulus

ID="H093"
REFS=("https://www.seca.com/en_us/products/all-products/product-details/seca216.html",
      "https://www.seca.com/en_be/products/all-products/product-details/seca217.html",
      "https://www.miihin.jp/smp/item/sasaki-2603.html")
VIEWS=("hero","use","scale","low","high","stowed","mount","rail")
EXPECTED=81
H0=1210.0; GX=29.38; AY=-36.24; AZ=H0+5.83
FOLD=-87.0
BOARD="Body_long_warm_elm_arch_milled_wall_back"
SCALE="Scale_warm_biscuit_full_physically_machined_inset_strip"
RAIL="Rail_continuous_actual_T_section_main_slide"
SLIDE="Moving_capture_actual_open_C_section_carriage"
HEAD="Moving_fold_headplate_actual_horizontal_wood_reference"
PAD="Moving_fold_reference_flat_replaceable_soft_sole"
POINTER="Moving_bronze_true_level_index_triangle"
TICKS="Scale_true_ticks_band_"
RZ0=470.12;RZ1=1787.92
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","use","scale","low","high","stowed","mount","rail"),default="hero")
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


def prism(c,n,P,a,b,m,f):
    return ins(c,n,blank(P,flat(a),flat(b)),m,f)
def xz(c,n,P,y0,y1,m):
    return prism(c,n,P,y0,y1,m,lambda x,z,y:(x,y,z))
def XY(c,n,P,a,b,m):
    return prism(c,n,P,a,b,m,lambda x,v,z:(GX+x,-v,z))
def yhole(c,n,x,z,a,b,r,u,m,K=54):
    Q=annulus(x,z,r,u,a,b,n=K) if u else blank(circle(x,z,r,K),flat(a),flat(b))
    return ins(c,n,Q,m,lambda x,z,y:(x,y,z))
def xhole(c,n,y,z,a,b,r,u,m,K=54):
    Q=annulus(y,z,r,u,a,b,n=K) if u else blank(circle(y,z,r,K),flat(a),flat(b))
    return ins(c,n,Q,m,lambda y,z,x:(x,y,z))
def wood_outline(xmin,xmax,lo,hi):
    H=27.6;D=.5*(xmax-xmin);C=.5*(xmax+xmin)
    P=[(xmin+6.937,lo),(xmax-6.937,lo),(xmax-1.72,lo+2.13),(xmax,lo+8.02),
       (xmax,hi-H-.91)]
    for t in np.linspace(0.,math.pi,70):
        P.append((C+D*math.cos(t),hi-H+H*math.sin(t)))
    P += [(xmin,lo+8.02),(xmin+1.72,lo+2.13)]
    return P
def body(c,M):
    wood,ivory,green,ink,brass,soft,match=M
    xz(c,BOARD,wood_outline(-64.83,64.83,449.49,1817.82),-15.31,-1.36,wood)
    xz(c,SCALE,wood_outline(-63.12,-5.45,462.72,1792.37),-16.89,-15.11,ivory)
    xz(c,"Body_smoked_elm_thin_upper_accent_physical_inlay",
       rounded(-43.1,-10.62,1792.32,1804.03,3.29),-15.91,-15.05,wood)
    P=((-8.27,15.11),(8.27,15.11),(8.27,18.08),(5.58,18.20),(5.58,23.38),(11.19,23.38),
       (11.19,26.59),(10.62,27.15),(-10.62,27.15),(-11.19,26.59),(-11.19,23.38),(-5.58,23.38),
       (-5.58,18.20),(-8.27,18.08))
    XY(c,RAIL,P,RZ0,RZ1,green)
    for i,z in enumerate((467.61,1791.63)):
        xz(c,"Rail_independent_cork_silent_end_capture_"+str(i),
           rounded(GX-14.69,GX+14.69,z-3.61,z+3.61,2.51),-28.43,-15.22,soft)
    for i,z in enumerate((480.,618.13,825.11,1542.26,1779.83)):
        yhole(c,"Rail_visible_brass_dome_mount_pin_"+str(i),GX,z,-27.45,-25.33,2.44,0.,brass,34)

D={
 "1":(((.24,.72),(.55,.95),(.55,.07)),((.25,.07),(.82,.07))),
 "2":(((.11,.766),(.22,.919),(.48,.97),(.74,.907),(.83,.75),(.77,.605),(.12,.132),(.872,.073)),),
 "3":(((.125,.856),(.28,.955),(.56,.971),(.79,.866),(.804,.705),(.667,.582),(.462,.527),
          (.685,.478),(.85,.382),(.849,.192),(.689,.082),(.433,.052),(.178,.128),(.096,.251)),),
 "4":(((.645,.965),(.157,.348),(.876,.342)),((.658,.925),(.658,.069))),
 "5":(((.807,.944),(.226,.944),(.171,.544),(.450,.586),(.710,.537),(.863,.377),
          (.821,.194),(.678,.077),(.424,.047),(.191,.128),(.115,.249)),),
 "6":(((.765,.922),(.521,.949),(.282,.775),(.171,.523),(.172,.265),(.302,.098),(.517,.056),
          (.730,.114),(.844,.267),(.809,.442),(.668,.541),(.431,.55),(.220,.466)),),
 "7":(((.141,.918),(.86,.918),(.607,.549),(.428,.284),(.279,.073)),),
 "9":(((.79,.543),(.556,.443),(.322,.489),(.171,.614),(.162,.795),(.263,.918),
          (.49,.972),(.699,.924),(.842,.736),(.822,.433),(.707,.214),(.529,.062),(.271,.064)),),
 "c":(((.88,.745),(.701,.889),(.367,.862),(.151,.611),(.17,.337),(.399,.117),(.699,.136),(.875,.264)),),
 "m":(((.124,.123),(.124,.911)),((.123,.809),(.29,.884),(.458,.871),(.52,.668),(.52,.122)),
       ((.51,.797),(.69,.888),(.853,.856),(.913,.64),(.913,.12)))}
def rimstroke(P,r,N=12):
    Q=np.asarray(P);K=len(Q);D=norm(np.roll(Q,-1,axis=0)-np.roll(Q,1,axis=0))
    U=np.asarray((0.,-1.,0.));B=norm(np.cross(D,U));t=np.arange(N)*math.tau/N
    V=(Q[:,None,:]+r*(U[None,None,:]*np.cos(t)[None,:,None]+B[:,None,:]*np.sin(t)[None,:,None])).reshape((-1,3))
    F=[]
    for j in range(K):
        b=(j+1)%K
        for i in range(N):
            q=(i+1)%N;F.append((j*N+i,j*N+q,b*N+q,b*N+i))
    return V.tolist(),F
def glyph(c,n,text,x,z,m,w=7.76,h=9.45,s=.403):
    V=[];F=[];Y=-16.95
    def append(A,B):
        j=len(V);V.extend(A);F.extend(tuple(k+j for k in q) for q in B)
    for i,d in enumerate(text):
        X=x+i*(w+1.11)
        place=lambda c,z:(X+c*w,Y,z0+z*h)
        z0=z
        if d in ("0","8"):
            cfg=((.435,.465,.495),) if d=="0" else ((.335,.232,.725),(.379,.239,.275))
            for A,B,T in cfg:
                Q=[place(.5+A*math.cos(q),T+B*math.sin(q)) for q in np.arange(60)*math.tau/60]
                append(*rimstroke(Q,s))
        else:
            for line in D[d]:
                P=[place(a,b) for a,b in line]
                append(*tube_v(spline(P,7),s,10))
    return mesh(c,n,V,F,m,smooth=True)
def graduations(c,M):
    wood,ivory,green,ink,brass,soft,match=M
    for j,s in enumerate(range(50,176,10)):
        end=min(s+10,176);V=[];F=[]
        for a in range(s,end):
            z=a*10.
            high=a%10==0;mid=a%5==0
            l=24.07 if high else 16.67 if mid else 10.39
            h=.865 if high else .634 if mid else .499
            Q=rounded(-9.43-l,-9.43,z-h,z+h,min(.441,h*.74))
            P,G,U=blank(Q,flat(-17.13),flat(-16.81))
            i=len(V);V.extend((x,y,z) for x,z,y in P);F.extend(tuple(k+i for k in q) for q in G)
        mesh(c,TICKS+str(j),V,F,ink,smooth=False)
    for j in range(50,176,10):
        t=str(j);X=-35.97-(len(t)-1)*8.87-7.76
        glyph(c,"Scale_positive_reading_left_to_right_CM_"+t,t,X,j*10.-4.69,ink)
    glyph(c,"Scale_positive_reading_left_to_right_CM_175","175",-61.47,1745.34,ink)
    glyph(c,"Scale_positive_reading_left_to_right_units_cm","cm",-51.55,1769.91,ink,7.65,7.6,.415)

def carriage(c,M):
    wood,ivory,green,ink,brass,soft,match=M
    P=((-17.2,20.23),(-16.58,18.32),(-6.05,18.32),(-6.03,22.91),(-11.58,22.91),
       (-11.67,27.57),(11.67,27.57),(11.58,22.91),(6.03,22.91),(6.05,18.32),
       (16.58,18.32),(17.2,20.23),(17.2,29.97),(16.30,31.31),(-16.30,31.31),(-17.2,29.97))
    XY(c,SLIDE,P,H0-23.49,H0+30.62,green)
    for s in (-1,1):
        x=GX+s*6.94
        bx(c,"Moving_actual_cork_light_passive_slide_liner_"+str(s),x-1.23,x+1.23,-27.59,-27.18,H0-16.34,H0+21.11,.39,soft)
    xz(c,"Moving_curved_copper_carriage_fascia",
       rounded(GX-17.47,GX+18.18,H0-20.91,H0+26.21,7.68),-34.73,-30.92,brass)
    xz(c,POINTER,[(-9.24,H0),(9.09,H0+4.31),(16.31,H0+4.74),(16.31,H0-3.77),(8.83,H0-4.91)],-20.94,-17.48,brass)
    xz(c,"Moving_actual_pointer_slim_offset_copper_return",
       rounded(12.87,GX-1.05,H0-3.62,H0+4.71,1.61),-31.92,-19.67,brass)
    bx(c,"Moving_continuous_bronze_full_width_hinge_bridge",-44.21,53.08,-36.09,-30.82,AZ-3.31,AZ+2.72,2.64,brass)
    for j,(a,b) in enumerate(((-41.9,-27.76),(-13.14,-2.43),(17.03,28.11),(44.11,52.31))):
        xhole(c,"Moving_fixed_hinge_actual_open_knuckle_"+str(j),AY,AZ,a,b,5.04,2.74,brass)
        bx(c,"Moving_fixed_hinge_rigged_mount_strap_"+str(j),a+.31,b-.31,-36.13,-29.81,AZ-2.79,AZ+3.05,1.93,brass)
    for j,(a,b) in enumerate(((-27.26,-13.62),(-1.99,16.51),(28.62,43.63))):
        xhole(c,"Moving_fold_real_hinge_two_ear_bore_"+str(j),AY,AZ,a,b,4.83,2.79,brass)
        bx(c,"Moving_fold_hinge_sunk_flat_mount_leaf_"+str(j),a+.31,b-.31,-47.24,-36.11,AZ-1.91,AZ+1.72,1.19,brass)
    xhole(c,"Moving_independent_captured_stainless_through_hinge_axle",AY,AZ,-42.59,53.07,2.42,0.,match,K=60)
    for i,x in enumerate((-42.59,53.07)):
        xhole(c,"Moving_independent_hinge_pin_brass_countersink_cap_"+str(i),AY,AZ,x-.62,x+.62,3.61,0.,brass,52)
    bx(c,"Moving_actual_fixed_level_horizontal_plate_abutment",-17.19,18.17,-46.55,-34.21,H0+1.08-5.92,H0+.55,2.13,green)
    box=rounded(-51.59,52.41,-199.44,-40.13,11.22)
    P,Q,U=blank(box,flat(H0+.55),flat(H0+7.07))
    mesh(c,HEAD,P,Q,wood,U,smooth=False)
    bx(c,PAD,-35.15,34.96,-174.63,-62.27,H0,H0+.62,12.39,soft)
    bx(c,"Moving_fold_tactile_blunt_front_copper_inlay",-33.22,32.87,-198.24,-192.51,H0+6.96,H0+7.42,2.52,brass)
def mount_one(c,n,z,brass):
    b=2.87;t=z+10.35;c0=z-7.15;R=6.87
    Q=[(b*math.cos(a),t+b*math.sin(a)) for a in np.linspace(0.,math.pi,28)]
    a=math.acos(b/R)
    Q.extend((R*math.cos(t),c0+R*math.sin(t)) for t in np.linspace(math.pi-a,math.tau+a,91))
    W=[]
    for x,y in Q:
        C=y-c0
        k=min(17.31/max(1.e-8,abs(x)),(z+23.14-c0)/max(1.e-8,C) if C>0. else (c0-z+22.17)/max(1.e-8,-C))
        W.append((x*k,c0+C*k))
    V=[(x,y,z1) for y in (.17,2.97) for p in (W,Q) for x,z1 in p]
    F=[];N=len(Q)
    for j in range(4):
        a=j*N;b=(j+1)%4*N
        # geometric row order: outer low, inner low, outer high, inner high
        pairs=((0,N),(N,3*N),(3*N,2*N),(2*N,0))
        a,b=pairs[j]
        for i in range(N):
            k=(i+1)%N;F.append((a+i,a+k,b+k,b+i))
    return mesh(c,n,V,F,brass,smooth=False)
def mount(c,M):
    wood,ivory,green,ink,brass,soft,match=M
    for j,z in enumerate((533.4,1719.17)):
        mount_one(c,"Back_real_open_wall_keyhole_plate_"+str(j),z,brass)
        for s in (-1,1):
            x=s*12.66
            bx(c,"Back_recess_support_heel_"+str(j)+"_"+str(s),x-3.62,x+3.62,-1.57,.31,z-15.88,z+16.19,1.84,green)
            yhole(c,"Back_keyhole_plate_independent_blunt_screw_"+str(j)+"_"+str(s),
                  x,z+15.83,2.77,3.64,2.49,0.,brass,34)
    for j,(x,z) in enumerate(((41.1,550.32),(-43.1,550.32),(-43.1,1688.56),(41.1,1688.56))):
        yhole(c,"Back_independent_compliant_wall_pellet_"+str(j),x,z,-1.75,3.68,8.31,0.,soft,56)
def product(c,M):
    body(collection("01 • Original warm arched elm wall rule and separate captive T rail",c),M)
    graduations(collection("02 • Correctly aligned geometrically engraved-look metric ticks and numerals",c),M)
    carriage(collection("03 • Positively captured floating slide carriage and independent folding headplane",c),M)
    mount(collection("04 • Actual hidden wall mounting keyholes and quiet rubber standoffs",c),M)
def pbr(N,k):
    rng=np.random.default_rng(932116+k*39131);X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(rng,8,N);b=lattice(rng,37,N);c=lattice(rng,127,N);d=lattice(rng,199,N)
    if k==0:
        f=math.tau*(47.*X+.278*a+.074*b+.457*np.sin(math.tau*(2.31*Y+1.1*X)))
        C=(.591,.398,.226);G=.071*a+.029*b+.043*c+.027*d-.169*np.maximum(0.,np.cos(f))**7
    elif k==1:
        C=(.697,.603,.462);G=.033*a+.031*b+.027*c+.018*d
    else:
        C=(.283,.391,.317);G=.055*a+.046*b+.037*c+.032*d
    H=G*.209;dy,dx=np.gradient(H);z=np.sqrt(1.+(dx*5.09)**2+(dy*5.09)**2)
    rgb=np.asarray(C)[None,None,:]*(.975+G[:,:,None])
    nm=np.stack((.5-2.545*dx/z,.5+2.545*dy/z,.5+.5/z),axis=-1)
    return [np.clip(q,0.,1.).astype(np.float32) for q in (rgb,nm)]
def mapped(out,n,rough,c,k):
    m,b=mat(n,rough,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as p:
        for A,B in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(p)/("H093_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H093 Alder Steps "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.435
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m

def materials(out):
    wood=mapped(out,"H093 gently oiled long grained elm warm back rail and folding stop",.51,(.591,.398,.226),0)
    ivory=mapped(out,"H093 matte biscuit enamel ruled inset face",.666,(.697,.603,.462),1)
    green=mapped(out,"H093 lightly molded warm charred pine sliding rail",.589,(.283,.391,.317),2)
    ink=mat("H093 dense espresso contrasting engraving-like true marks",.705,(.151,.109,.072),.01)[0]
    brass=mat("H093 warm muted antique brass pointer and articulation",.48,(.421,.277,.151),.595)[0]
    soft=mat("H093 warm dark cork and textile slide pads",.811,(.273,.209,.135),.014)[0]
    match=mat("H093 graphite satin positive hinge spindle",.407,(.232,.229,.190),.695)[0]
    return wood,ivory,green,ink,brass,soft,match
def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H093 Alder Steps • household adjustable wall growth measure",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original captured wall slide with physically level head face and clear 50 to 175 cm dry modeled marks. Abstract fixture and room stage not exported."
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








def unfold(points,a):
    YZ=np.asarray(points,float).copy()
    y=YZ[:,1]-AY;z=YZ[:,2]-AZ;theta=math.radians(a)
    YZ[:,1]=AY+y*math.cos(theta)-z*math.sin(theta)
    YZ[:,2]=AZ+y*math.sin(theta)+z*math.cos(theta)
    return YZ
def reading_geometry(W,A):
    # mathutils.MeshVertex stores coordinates in meters as IEEE binary32:
    # exactly authored 1.210 m becomes 1210.0000381469727 mm. Compare the
    # physical underside and point with the stored representation, rather
    # than treating a sub-ULP difference from the decimal as missing metal.
    native=np.float32(H0*.001)
    z_native=1000.*float(native)
    ulp=1000.*float(np.spacing(native))
    Q=W[PAD][:,2];lo=float(np.min(Q));L=Q[Q<lo+.11]
    median=float(np.median(L))
    Q=W[POINTER];i=Q[:,0].argmin();Z=float(Q[i,2])
    if len(L)<12 or np.max(np.abs(L-z_native))>.5*ulp+1.e-5 or abs(Z-z_native)>.5*ulp+1.e-5:
        raise ValueError(f"physical lower pad and pointer must encode the same authored level: {median!r}, {Z!r}, expected {z_native!r} mm")
    if A is None or abs(float(A[2])-median)>ulp+1.e-5 or abs(Z-float(A[2]))>.001:
        raise ValueError(f"reading ray must meet the actual flat underside at the pointer level: {A!s}, {median!r}, {Z!r} mm")
    return Z

def proof(W,ray):
    def R(n,p,d,L=43.):
        v=ray(n,p,d,L);return np.asarray(v) if v is not None else None
    count=0
    h=[]
    for k,j in enumerate(range(50,176,10)):
        n=TICKS+str(k)
        for a in range(j,min(j+10,176)):
            z=a*10.
            g=R(n,(-11.651,-25.46,z),(0.,1.,0.),18.42)
            b=R(n,(-11.651,-25.46,z+1.63),(0.,1.,0.),18.42)
            if g is None or b is not None or abs(g[1]+17.13)>.013:raise ValueError("metric mark missing or at wrong baseline "+str(a))
            count+=1
            q=W[n];keep=np.abs(q[:,2]-z)<1.
            mn,mx=q[keep,2].min(),q[keep,2].max()
            if abs((mn+mx)*.5-z)>1.e-3:raise ValueError("geometry baseline on nominal metric height differs")
            h.append(float(abs((mn+mx)*.5-z)))
    for n,p in (("Scale_positive_reading_left_to_right_CM_120",(-57.202,-29.,1199.764)),
                ("Scale_positive_reading_left_to_right_CM_120",(-36.474,-29.,1199.987)),
                ("Scale_positive_reading_left_to_right_CM_175",(-57.202,-27.,1749.91))):
        if R(n,p,(0.,1.,0.),15.) is None:raise ValueError("front-facing digit curve missing or mirrored "+n)
    A=R(PAD,(3.14,-125.72,H0-8.29),(0.,0.,1.),18.)
    Z=reading_geometry(W,A)
    B=[]
    for z in (501.,746.,1009.,1212.,1422.,1515.,1749.):
        q=R(RAIL,(GX,-38.,z),(0.,1.,0.),20.)
        if q is None or abs(q[1]+27.15)>.008:raise ValueError("real continuous track face gap")
        B.append(float(q[1]))
    q=R(SLIDE,(GX,-26.91,H0+.28),(0.,-1.,0.),3.)
    p=R(RAIL,(GX+.07,-20.17,H0+.28),(1.,0.,0.),14.)
    r=R(SLIDE,(GX+.07,-20.17,H0+.28),(1.,0.,0.),15.)
    if any(v is None for v in (p,q,r)):raise ValueError("actual sliding bracket T and guide walls absent")
    gap0=abs(q[1]-B[0]);gap1=float(r[0]-p[0])
    if not .403<gap0<.435 or not .42<gap1<.53:raise ValueError("positive radial and axial T capture profile missing")
    gate=[]
    for k in range(3):
        n="Moving_fold_real_hinge_two_ear_bore_"+str(k);q=W[n];x=float((q[:,0].min()+q[:,0].max())*.5)
        if R(n,(x-2.7,AY+.061,AZ+.031),(1.,0.,0.),6.8) is not None:raise ValueError("fold hinge pin hole is not actually open")
        a=R(n,(x,AY,AZ),(0.,1.,0.),7.)
        b=R("Moving_independent_captured_stainless_through_hinge_axle",(x,AY,AZ),(0.,1.,0.),6.)
        if a is None or b is None or not .34<a[1]-b[1]<.40:raise ValueError("actual centered independent hinge barrel clearance")
        gate.append(float(a[1]-b[1]))
    delta=[]
    for t in np.linspace(500.,1750.,61):
        u=W[SLIDE][:,2]+t-H0
        if u.min()<RZ0 or u.max()>RZ1:raise ValueError("head slide extends off actual captured bar")
        delta.append(min(u.min()-RZ0,RZ1-u.max()))
    near=[]
    F=W[HEAD]
    for a in np.linspace(0.,FOLD,44):
        A0=unfold(F,a)
        near.append(float(-31.31-A0[:,1].max()))
        U=A0[(A0[:,0]>-18.05)&(A0[:,0]<18.2)&(A0[:,1]>-46.56)&(A0[:,1]<-33.91)]
        if len(U) and U[:,2].min()<H0+.549:raise ValueError("plate passes through its horizontal positive stop")
        if A0[:,1].max()>-33.12:raise ValueError("parked arm penetrates captured slide body")
    P=[]
    for j,z in enumerate((533.4,1719.17)):
        n="Back_real_open_wall_keyhole_plate_"+str(j)
        for x,Y,positive in ((0.,z+9.33,False),(4.72,z-7.15,False),(3.6,z+9.33,True),(-8.13,z+5.4,True)):
            u=R(n,(x,8.1,Y),(0.,-1.,0.),13.4)
            if (u is not None)!=positive:raise ValueError("back mounting slot must have actual wide head and narrow captive neck")
            if u is not None:P.append(u)
    return {"actual_cm_tick_marks":count,"metric_scale_interval_cm":[50,175],
            "maximum_metric_baseline_error_mm":round(max(h),8),
            "geometric_default_horizontal_plane_and_index_mm":float(Z),
            "true_T_guide_face_clearance_mm":round(float(gap0),6),
            "actual_side_guide_clearance_mm":round(gap1,6),"physical_ear_axle_gap_mm":round(min(gate),6),
            "true_61_position_travel_end_margin_mm":round(min(delta),6),
            "44_folding_positions_default_move_clearance_mm":round(min(near),5),
            "real_through_hidden_keyhole_captures":2,"no_clinical_measurement_validation":True}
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
            if e or v<=0. or area<1.e-14 or not o.data.uv_layers:
                raise ValueError(f"{n}: open={e}, volume={v}, minface={area}, UV={len(o.data.uv_layers)}")
            E=len(b.verts)-len(b.edges)+len(b.faces)
            if n.startswith(("Moving_fixed_hinge_actual_open","Moving_fold_real_hinge_two_ear","Back_real_open_wall_keyhole")) and E!=0:
                raise ValueError("real open keyhole or hinge bore filled "+n)
            W[n]=np.array([tuple(float(t)*1000. for t in q.co) for q in b.verts])
            S.append((n,len(b.verts),raw,round(v,15)))
        finally:b.free()
    return {"format":label,"parts":S,"actual_scale_and_mechanical_fit":proof(W,lambda n,p,d,L:cast(O[n],p,d,L)),"passed":True}
def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H093 Alder Steps")]
        if len(I)!=6 or any(not q.packed_file for q in I):raise ValueError("six internally packed PBR images")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=6 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("six embedded images and actual asset-only meshes")
    print("H093 QA "+json.dumps(R),flush=True)

CAM={
 "hero":((.741,-2.092,1.388),(.006,-.013,1.034),1.876,1.43),
 "use":((.704,-2.243,1.261),(-.012,-.034,.926),2.002,1.43),
 "scale":((.187,-.688,1.340),(-.012,-.041,1.207),.298,1.11),
 "low":((.226,-.935,1.205),(-.003,-.048,.965),.460,1.15),
 "high":((.232,-.921,1.682),(-.003,-.054,1.475),.481,1.16),
 "stowed":((.601,-.999,1.530),(-.004,-.043,1.285),.514,1.18),
 "mount":((.518,1.638,1.34),(.009,.002,1.136),1.488,1.43),
 "rail":((.153,-.297,1.376),(.001,-.067,1.192),.328,1.05)}
def tr(x,y,z):return Matrix.Translation(Vector((x*.001,y*.001,z*.001)))
def stage_height(v):
    return {"low":970.,"high":1480.}.get(v,H0)
def pose(sc,v):
    H=stage_height(v)-H0
    for o in sc.objects:
        if o.type!="MESH" or not o.name.startswith("Moving_"):continue
        A=tr(0.,-35.12 if v=="rail" else 0.,H)
        if v=="stowed" and o.name.startswith("Moving_fold_"):
            A=A@tr(0.,AY,AZ)@Matrix.Rotation(math.radians(FOLD),4,"X")@tr(0.,-AY,-AZ)
        o.matrix_world=A@o.matrix_world
def photo(c,v):
    wall=mat("Photo only shaded muted juniper-clay warm wall",.877,(.211,.273,.208))[0]
    floor=mat("Photo only umber warm reading-room matte floor",.86,(.164,.131,.104))[0]
    trim=mat("Photo only low smoke sage wall skirting",.799,(.241,.273,.199))[0]
    if v=="mount":
        bx(c,"Photo only matte reverse view background plane",-2370.,2350.,-399.,-328.,-24.5,2355.,28.5,wall)
    else:
        bx(c,"Photo only modern reed green matte installation wall",-2370.,2350.,3.75,78.77,-24.5,2355.,28.5,wall)
    bx(c,"Photo only floor datum surface with understated low finish",-2130.,2150.,-2490.,2125.,-38.,0.,51.5,floor)
    if v in ("hero","use"):
        bx(c,"Photo only simple warm matte room skirting",-2130.,2150.,-12.4,4.1,.11,83.21,5.30,trim)
    if v=="use":
        d=mat("Photo only abstract warm cinnamon nominal-height gauge rod",.764,(.342,.243,.161))[0]
        g=mat("Photo only isolated dense charcoal cork fixture floor plinth",.843,(.177,.147,.116))[0]
        rz(c,"Photo only reference pole ground plate",1.42,-129.79,.0,13.8,45.83,0.,g,N=86)
        rz(c,"Photo only unequivocally nonhuman physical height witness pole",1.42,-129.79,12.94,H0-11.72,8.32,0.,d,N=54)
        rz(c,"Photo only horizontal gauge witness touching the actual head plate underside",1.42,-129.79,H0-12.1,H0,23.42,0.,d,N=70)
def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view);bpy.context.view_layer.update()
    photo(collection("Photo only • floor datum and warm home wall",sc.collection),a.view)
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
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.23
    sc.world=bpy.data.worlds.new("Photo only low diffuse shaded afternoons")
    sc.world.use_nodes=True
    q=sc.world.node_tree.nodes["Background"];q.inputs["Color"].default_value=(.522,.509,.456,1.);q.inputs["Strength"].default_value=.361
    L=((- .817,-.873,1.922),(.611,-.568,1.666),(.494,-.340,.818),(-.274,-.662,1.133))
    T=((- .013,-.009,1.130),(.043,-.018,1.352),(.014,-.010,.632),(0.,-.037,1.197))
    if a.view=="mount":
        L=tuple((x,-y,z) for x,y,z in L);T=tuple((x,-y,z) for x,y,z in T)
    for i,(n,w,W,H,c) in enumerate((
         ("lengthwise warm window wash on elm",153.,.622,.963,(1.,.913,.785)),
         ("subtle contrasting scale and hinge shadow",75.,.370,.575,(.834,.954,1.)),
         ("quiet lower carved support edge and floor datum",32.,.399,.588,(1.,.911,.766)),
         ("faint close fill through actual pointer and brass pin",21.,.344,.462,(.932,.907,.868)))):
        bpy.ops.object.light_add(type="AREA",location=L[i]);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=W;o.data.size_y=H;o.data.color=c;aim(o,T[i])
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
