"""H461 / Estuary Ratio, an original artist's proportional divider with four rounded transfer contacts.
Two genuinely pierced overlapping arms and a movable captive thumb fulcrum. No pencil tip or constant-radius center.
Category context only: https://access.si.edu/spotlight/dividers-compasses/proportional-dividers
https://www.derwentart.com/en-gb/p/2300580/professional-products/accessories/scale-divider
Functional geometric ratio demonstration only; not a calibrated measuring or manufacturing drawing.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|use|three|joint [width] [samples]
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ASSET="H461"
ARM0="01 Lower cherry arm with true long pivot slot"
ARM1="02 Upper honey cherry arm with true long pivot slot"
FERR0=("03 Short lower bronze end fitting","04 Long lower bronze end fitting")
FERR1=("05 Short upper bronze end fitting","06 Long upper bronze end fitting")
PIN0=("07 Short lower rounded paper transfer contact","08 Long lower rounded paper transfer contact")
PIN1=("09 Short upper rounded paper transfer contact","10 Long upper rounded paper transfer contact")
AXLE="11 Captive sliding fulcrum shaft and lower return head"
WASH=("12 Lower bronze travel washer","13 Bronze separator washer between sliding arms","14 Upper bronze travel washer")
KNOB="15 Deep green fluted setting knob and axle catch"
LINES=tuple(f"2{j} Warm engraved ratio tick" for j in range(5))
DIGITS=("30 Ratio one warm fine legend","31 Ratio two warm fine legend","32 Ratio three warm fine legend")
WOODO="Intimate reddish smoked cherry rail"
WOODI="Soft light honey cherry rail"
BRONZE="Satin smoked bronze end fittings"
PIN="Warm silver rounded contact pins"
CAP="Deep spruce anodized setting knob"
GOLD="Soft cream ratio markings"
OWN={ARM0:WOODO,ARM1:WOODI,**{n:BRONZE for n in (*FERR0,*FERR1,*WASH)},AXLE:PIN,
    **{n:PIN for n in (*PIN0,*PIN1)},KNOB:CAP,**{n:GOLD for n in (*LINES,*DIGITS)}}
LOCAL=((ARM0,*FERR0,*PIN0),(ARM1,*FERR1,*PIN1,*LINES,*DIGITS))
E=99.4
STACK=5.12
THETA0=16.25
RATIO0=2.
PAPER=.685
RRANGE=(1.,3.8)
A0=((-90.43,-4.83),(-90.35,-5.30),(-89.78,-5.55),(-85.5,-5.94),(-75.1,-6.65),(-63.2,-7.28),
 (-49.2,-8.30),(-33.8,-9.33),(-17.9,-9.66),(0.,-9.77),(17.9,-9.66),(33.8,-9.33),(49.2,-8.30),
 (63.2,-7.28),(75.1,-6.65),(85.5,-5.94),(89.78,-5.55),(90.35,-5.30),(90.43,-4.83),
 (90.43,4.83),(90.35,5.30),(89.78,5.55),(85.5,5.94),(75.1,6.65),(63.2,7.28),(49.2,8.30),
 (33.8,9.33),(17.9,9.66),(0.,9.77),(-17.9,9.66),(-33.8,9.33),(-49.2,8.30),
 (-63.2,7.28),(-75.1,6.65),(-85.5,5.94),(-89.78,5.55),(-90.35,5.30),(-90.43,4.83))
SLOT_L=-64.60
SLOT_R=62.85
SLOT_RR=2.940
FERR_PROFILE=((14.64,11.50,2.48,3.18,1.655),(15.05,11.88,2.61,3.39,1.586),
 (15.36,12.14,2.78,3.64,1.571),(15.44,12.25,2.86,4.62,1.566),(15.43,12.23,2.85,6.18,1.562),
 (15.31,12.11,2.77,6.92,1.568),(15.11,11.93,2.68,7.126,1.601),(14.63,11.46,2.54,7.285,1.698))

def shift_x(ratio):
    return E*(1.-ratio)/(ratio+1.)

class Stitch:
    def __init__(self):
        self.P=[];self.F=[];self.U=[];self.I={}
    def face(self,*pp):
        ix=[]
        for q in pp:
            x,y,z=q=tuple(round(float(v),8) for v in q)
            if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
            ix.append(self.I[q]);self.U.append([.5+x/269.,.5+y/170.])
        self.F.append(ix)
    def join(self,A,B,loop=True):
        for i in range(len(A) if loop else len(A)-1):
            j=(i+1)%len(A);self.face(A[i],A[j],B[j]);self.face(A[i],B[j],B[i])
    def cap(self,A):
        c=np.mean(A,axis=0)
        for i in range(len(A)):self.face(c,A[i],A[(i+1)%len(A)])
    def data(self):
        P=np.asarray(self.P);F=np.asarray(self.F,np.int32);U=np.asarray(self.U).reshape(-1,3,2)
        E={};adj=[[] for _ in F]
        for i,(a,b,c) in enumerate(F):
            for j,k in ((a,b),(b,c),(c,a)):
                q=(min(j,k),max(j,k))
                if q not in E:E[q]=(i,j<k)
                else:
                    if E[q] is None:raise ValueError("Source edge shared by three faces")
                    l,p=E[q];v=p==(j<k);E[q]=None
                    adj[i].append((l,v));adj[l].append((i,v))
        if any(a is not None for a in E.values()):raise ValueError("Source shell has boundary")
        state={0:False};todo=[0]
        for i in todo:
            for j,t in adj[i]:
                s=state[i]^t
                if j in state:
                    if state[j]!=s:raise ValueError("Nonorientable source part")
                else:state[j]=s;todo.append(j)
        if len(todo)!=len(F):raise ValueError("Source component disconnected")
        k=np.array([state[i] for i in range(len(F))])
        F[k]=F[k][:,[0,2,1]];U[k]=U[k][:,[0,2,1],:]
        A=P[F];vol=np.einsum('ij,ij->i',A[:,0],np.cross(A[:,1],A[:,2])).sum()/6.
        if abs(vol)<1.e-8:raise ValueError("Zero authored body volume")
        if vol<0.:F=F[:,[0,2,1]];U=U[:,[0,2,1],:]
        return P,F.tolist(),U.reshape(-1,2)

def xy(P,z):
    return np.c_[P,np.broadcast_to(z,len(P))]

def loft(RR,ring=False):
    A=Stitch()
    for a,b in zip(RR[:-1],RR[1:]):A.join(a,b)
    if ring:A.join(RR[-1],RR[0])
    else:A.cap(RR[0]);A.cap(RR[-1])
    return A.data()


def rr(w,h,r):
    q=[]
    for j,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(j*math.pi/2,(j+1)*math.pi/2,18)
        q.extend(np.c_[x*(w/2-r)+r*np.cos(t),y*(h/2-r)+r*np.sin(t)])
    return np.asarray(q)

def place_rr(w,h,r,z,x=0.,y=0.):
    p=rr(w,h,r)+[x,y]
    return xy(p,z)

def box(x,y,z0,z1,w,h,r):
    k=min(.81,(z1-z0)*.20)
    return loft([place_rr(w*a,h*a,r*a,z,x,y) for z,a in (
            (z0,.976),(z0+k,1.),(z1-k,1.),(z1,.981))])




def outline_r():
    P=np.asarray(A0);dv=np.roll(P,-1,axis=0)-P
    q=np.asarray([math.atan2(float(y),float(x))%math.tau for x,y in A0])
    u=np.linspace(SLOT_L,SLOT_R,143)
    T=np.mod(np.arctan2(np.r_[np.full(len(u),SLOT_RR),np.full(len(u),-SLOT_RR)],np.r_[u,u]),math.tau)
    angle=np.unique(np.round(np.r_[q,T,np.arange(140)*math.tau/140.],12))
    A=np.c_[np.cos(angle),np.sin(angle)];RR=[]
    for v in A:
        a=v[0]*dv[:,1]-v[1]*dv[:,0]
        with np.errstate(divide="ignore",invalid="ignore"):
            t=(P[:,0]*dv[:,1]-P[:,1]*dv[:,0])/a
            f=(P[:,0]*v[1]-P[:,1]*v[0])/a
        m=(np.abs(a)>1.e-11)&(f>=-1.e-9)&(f<=1.+1.e-9)&(t>0.)
        assert m.any()
        RR.append(t[m].min())
    return A,np.asarray(RR)

def slot_r(A):
    s=np.abs(A[:,1]);c=A[:,0]
    t=np.divide(SLOT_RR,s,out=np.full(len(A),1.e6),where=s>1.e-11)
    x=t*c;m=(x<SLOT_L)|(x>SLOT_R)
    edge=np.where(x<SLOT_L,SLOT_L,SLOT_R)
    dc=edge*c
    t[m]=dc[m]+np.sqrt(np.maximum(0.,(SLOT_RR**2-edge**2+dc**2)[m]))
    return t

def arm(z0=0.):
    A,r=outline_r();w=slot_r(A)
    O=((3.100,-.42),(3.18,-.264),(3.36,-.118),(3.62,0.),(6.81,0.),(7.06,-.087),(7.24,-.227),(7.30,-.405))
    I=((7.30,.27),(7.18,.130),(6.96,.0),(3.56,.0),(3.31,.101),(3.10,.27))
    return loft([xy(A*(r+h)[:,None],z+z0) for z,h in O]+[xy(A*(w+h)[:,None],z+z0) for z,h in I],True)

def carrier(sign,z0):
    angle=np.arange(96)*math.tau/96.;a=np.c_[np.cos(angle),np.sin(angle)]
    Q=[];L=[]
    for w,h,r,z,rh in FERR_PROFILE:
        C=np.asarray([sign*97.96,0.]);P=np.asarray([sign*E,0.]);H=np.asarray([w*.5-r,h*.5-r])
        lo=np.zeros(len(a));hi=np.full(len(a),19.)
        for _ in range(35):
            t=(lo+hi)*.5;U=P+t[:,None]*a
            st=np.sum(np.maximum(0.,np.abs(U-C)-H)**2,axis=1)>r*r
            lo=np.where(st,lo,t);hi=np.where(st,t,hi)
        Q.append(xy(P+((lo+hi)*.5)[:,None]*a,z+z0));L.append(xy(P+rh*a,z+z0))
    return loft(Q+L[::-1],True)

def pin(sign,z=0.):
    Q=((.025,.164),(.069,.227),(.194,.307),(.463,.386),(.782,.481),(1.246,.665),(1.805,.918),
      (2.615,.997),(3.694,1.312),(4.435,1.464),(5.596+z,1.491),(6.744+z,1.487),(7.115+z,1.422))
    if z:Q=Q[:8]+((3.67,.938),(5.14,.985),(7.11,1.119),(8.712,1.313),(9.448,1.464))+Q[10:]
    return revolve(Q,x=sign*E)

def revolve(P,x=0.,ring=False,flutes=False):
    A=np.arange(120)*math.tau/120.;C=np.c_[np.cos(A),np.sin(A)]
    Q=[]
    for z,r in P:
        f=np.interp(z,(13.94,14.47,16.78,17.21),(0.,1.,1.,0.),left=0.,right=0.) if flutes and r>5.6 else 0.
        q=(r-.248*f*(.5+.5*np.cos(A*24.))**3)[:,None]*C+[x,0.]
        Q.append(xy(q,z))
    return loft(Q,ring)

def washer(z,r):
    return revolve(tuple((h+z,s) for h,s in (
       (0.,r-.237),(.134,r),(.481,r),(.634,r-.192),(.634,2.907),
       (.54,2.834),(.121,2.834),(0.,2.910))),ring=True)

def axle():
    return revolve(((.561,3.20),(.618,4.50),(.813,4.956),(1.043,5.103),(1.643,5.167),(1.935,5.040),
      (2.015,4.61),(2.038,2.711),(2.22,2.714),(4.67,2.712),(11.15,2.712),(16.722,2.711),
      (17.014,2.627),(17.169,2.401)))

def knob():
    P=((13.33,2.887),(13.44,4.82),(13.68,5.78),(14.02,6.43),(14.49,6.708),(15.24,6.76),
       (16.49,6.76),(17.20,6.605),(17.64,6.242),(18.055,5.401),(18.235,4.189),(18.27,2.51))
    C=((17.62,2.45),(17.44,2.766),(17.22,2.815),(14.31,2.821),(13.62,2.832),(13.33,2.847))
    return revolve(C+P,flutes=True)

def tape(Q,z0,z1,w=.22):
    A=np.asarray(Q,dtype=float);v=np.gradient(A,axis=0);v=np.c_[-v[:,1],v[:,0]]
    v/=np.linalg.norm(v,axis=1)[:,None]
    h=np.broadcast_to(np.asarray(w),len(A))*.5
    a=xy(A-h[:,None]*v,z0);b=xy(A+h[:,None]*v,z0)
    c=xy(A-h[:,None]*v,z1);d=xy(A+h[:,None]*v,z1)
    D=Stitch()
    for i in range(len(A)-1):
        j=i+1
        for P,Q in ((a,b),(c,d),(a,c),(b,d)):D.face(P[i],P[j],Q[j]);D.face(P[i],Q[j],Q[i])
    for i in (0,len(A)-1):D.face(a[i],b[i],d[i]);D.face(a[i],d[i],c[i])
    return D.data()

GLYPHS=(
 ((-.4,.7),(.08,1.13),(.08,.91),(.08,-.67)),
 ((-.49,.84),(-.18,1.08),(.28,1.02),(.50,.71),(.27,.32),(-.45,-.43),(-.48,-.67),(.52,-.67)),
 ((-.42,.94),(.09,1.06),(.48,.82),(.31,.42),(.062,.30),(.38,.09),(.49,-.24),(.274,-.59),(-.21,-.672),(-.46,-.52)))

def raw_parts():
    D={ARM0:arm(),ARM1:arm(STACK)}
    for s,j in ((-1,0),(1,1)):
        D[FERR0[j]]=carrier(s,0.);D[FERR1[j]]=carrier(s,STACK)
        D[PIN0[j]]=pin(s);D[PIN1[j]]=pin(s,STACK)
    D[AXLE]=axle();D[KNOB]=knob()
    D.update({n:washer(z,r) for n,z,r in zip(WASH,(2.11,7.377,12.489),(5.57,5.36,6.498))})
    for j,r in enumerate((1.,1.5,2.,2.5,3.)):
        x=shift_x(r);D[LINES[j]]=tape(((x,3.62),(x,6.82 if j%2==0 else 5.42)),12.42,12.454,.243)
    for j,r in enumerate((1.,2.,3.)):
        x=shift_x(r);D[DIGITS[j]]=tape(np.asarray(GLYPHS[j])+[x,(8.10,7.98,7.04)[j]],12.42,12.458,.218)
    return D

def transform(ratio,angle):
    t=math.radians(angle);P=shift_x(ratio);Q={}
    for j,names in enumerate(LOCAL):
        c,s=math.cos(t),math.sin(t)*(1. if j else -1.)
        R=np.asarray([[c,-s,0.],[s,c,0.],[0.,0.,1.]])
        shift=-R@np.asarray([P,0.,0.])
        Q.update({n:(R,shift) for n in names})
    Q.update({n:(np.eye(3),np.zeros(3)) for n in (AXLE,*WASH,KNOB)})
    return Q

def placed(D,Q):
    return {n:(d[0]@Q[n][0].T+Q[n][1],d[1],d[2]) for n,d in D.items()}

def parts(ratio=RATIO0,angle=THETA0):
    return placed(raw_parts(),transform(ratio,angle))

def solid(n,c,r,m=0.):
    v=bpy.data.materials.new(n);v.use_nodes=True;v.diffuse_color=(*c,1.)
    p=v.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1.);p["Roughness"].default_value=r;p["Metallic"].default_value=m
    return v



def material_set(out):
    rng=np.random.default_rng(461290)
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u)
    a=lattice(rng,23);b=lattice(rng,113);c=lattice(rng,365);d=lattice(rng,17)
    g=np.sin(math.tau*(67.*V+.83*a+.73*d+.115*np.sin(13.*U)))+.351*np.sin(math.tau*(142.*V+.624*a+.67*b))
    pore=np.maximum(0.,-np.sin(math.tau*(86.*V+.72*a+.41*d)))**13
    M={}
    for n,col,r,f,h in (
        (WOODO,(.271,.107,.057),.553,.125*g-.102*pore+.057*a+.044*d,.0063*g-.0125*pore+.0027*c),
        (WOODI,(.382,.175,.076),.581,.133*g-.107*pore+.060*a+.050*d,.0074*g-.0144*pore+.0039*c),
        (CAP,(.106,.191,.147),.547,.069*a+.046*b+.031*c,.0039*b+.0035*c)):
        C=np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None]
        M[n]=material(out,n,C,r+.042*a+.022*b,h,165.)
    M[CAP].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.183
    M[BRONZE]=solid(BRONZE,(.436,.255,.116),.457,.61)
    M[PIN]=solid(PIN,(.416,.400,.364),.395,.60)
    M[GOLD]=solid(GOLD,(.701,.472,.252),.716)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Estuary Ratio authored physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:
        f.material_index=0;f.use_smooth=n in (*FERR0,*FERR1,*PIN0,*PIN1,AXLE,*WASH,KNOB)
    q.update();o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o);return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Start in main repository")
    return Path.cwd()/"assets"/"Studio"/ASSET/r



def build(out):
    D=parts();out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    M=material_set(out)
    for n,d in D.items():
        o=mesh(n,d,M[OWN[n]])
        o["design intent"]="Slotted adjustable two-arm artist's span ratio transfer; four rounded contact pads."
        if n in (ARM0,ARM1):o["axle range concept"]="Slide both true slots past the common axle and rotate freely in plane."
        if n==KNOB:o["stored nominal ratio"]="2:1"
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
         export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (WOODO,WOODI,CAP):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    if o.name in (*FERR0,*FERR1,*WASH,ARM0,ARM1) and len(b.verts)-len(b.edges)+len(b.faces)!=0:
        raise ValueError("Guide slot or hardware bore lost its geometry")
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.


def specs(M):
    Q=transform(RATIO0,THETA0)
    src={n:(v[0]-Q[n][1])@Q[n][0] for n,v in M.items()}
    def ray(n,p,d,l):
        R,S=Q[n];a=cast(M[n][1],R@p+S,R@d,l)
        return None if a is None else (a-S)@R
    land=[];slots=[];caps=[];clear=[];openings=[]
    for k,n in enumerate((ARM0,ARM1)):
        z0=k*STACK
        for x in (-61.23,-56.2,-48.75,-36.5,-20.1,-8.3,.09,13.42,28.19,43.23,62.0):
            for z in (3.86,4.23,5.66,6.77):
                for d in (-1.,1.):
                    h=ray(n,(x,0.,z+z0),(0.,d,0.),9.2)
                    if h is None:raise ValueError("Missing real moving-slot wall")
                    slots.append(d*h[1])
            for y in (-1.89,-.27,0.,.82,1.78):
                h=ray(n,(x,y,4.+z0),(0.,0.,-1.),3.)
                b=ray(n,(x,y,4.+z0),(0.,0.,1.),6.)
                if h is not None or b is not None:raise ValueError(f"Moving slot is blind {n} {x} {y}")
                openings.extend((1,1))
        for steer,PINN in zip((FERR0,FERR1)[k],(PIN0,PIN1)[k]):
            cx=float(np.mean(src[PINN][:,0]))
            H=src[PINN][:,2].max()-z0
            for a in np.linspace(0.,math.tau,18,endpoint=False):
              d=np.asarray([math.cos(a),math.sin(a),0.]);o=np.r_[cx,0.,0.]
              for z in (4.72,5.59,6.41,6.99):
                p=ray(steer,o+[0.,0.,z+z0],d,7.)
                q=ray(PINN,o+[0.,0.,z+z0]+d*7.,-d,7.5)
                if p is None or q is None:raise ValueError("Transfer end pin is not inside a true socket")
                caps.append(float((p-q)@d))
            if H<6.85 or H>7.126:raise ValueError("Transfer pointer mounting height drift")
    if min(slots)<2.910 or max(slots)>2.968 or min(caps)<.059 or max(caps)>.161:
        raise ValueError(f"Slot or transfer pin clearance failed {min(slots),max(slots),min(caps),max(caps)}")
    for n in (ARM0,ARM1):
       for z in (4.62,6.32) if n==ARM0 else (9.59,11.11):
          for a in np.linspace(0.,math.tau,12,endpoint=False):
             p=np.asarray([math.cos(a),math.sin(a),0.])
             v=cast(M[AXLE][1],np.asarray([0.,0.,z])+7.*p,-p,6.)
             if v is None:raise ValueError("Actual through axle missing")
             rem=min(slots)-float(np.linalg.norm(v[:2]))
             if not .201<rem<.264:raise ValueError(f"Axle no longer fits slot {rem}")
             clear.append(rem)
    for n in (*LINES,*DIGITS):
        v=src[n]
        for i in (0,len(v)//2):
            h=ray(ARM1,(v[i,0],v[i,1],13.),(0.,0.,-1.),6.)
            if h is None or abs(h[2]-12.42)>.002:raise ValueError("Ratio legend drifts from graduated arm")
            land.append(h[2])
    points={}
    for n in (*PIN0,*PIN1):
        p=M[n][0];z=float(p[:,2].min())
        if abs(z-.025)>.002:raise ValueError("Transfer contacts no longer share paper plane")
        points[n]=np.mean(p[np.abs(p[:,2]-z)<.00002,:2],axis=0)
    span=[np.linalg.norm(points[PIN0[j]]-points[PIN1[j]]) for j in (0,1)]
    if abs(span[1]/span[0]-2.)>.0002:raise ValueError("Reopened ratio not 2:1")
    if not (0.902<min(M[ARM1][0][:,2])-max(M[ARM0][0][:,2])<.94):raise ValueError("The rotating arms cross physically")
    return {"stored_native_spans_mm":span,"stored_ratio":span[1]/span[0],"native_hole_axis_rays":sum(openings),
      "pivot_wall_casts":len(slots),"pivot_radial_free_play_mm":(min(clear),max(clear)),
      "axial_arm_separation_mm":min(M[ARM1][0][:,2])-max(M[ARM0][0][:,2]),
      "end_socket_clearance_mm":(min(caps),max(caps)),"traceable_ratio_mark_elements":len(land)}

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Editable proportional divider part inventory changed")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    V=np.concatenate([d[0] for d in M.values()]);B=np.ptp(V,axis=0)
    if not 196.<B[0]<208. or not 78.<B[1]<89. or not 18.22<B[2]<18.26:
        raise ValueError(f"Wrong proportional-divider size {B}")
    print("H461 actual "+fmt+" "+json.dumps(dict(specs(M),parts=len(M),mm=list(B))))

def proof(raw,r=2.,a=THETA0):
    ratio=float(r)
    P=placed(raw,transform(ratio,a));Q=[]
    for j in range(2):
        q=[]
        for name in (PIN0[j],PIN1[j]):
            v=P[name][0];m=v[:,2].min();q.append(v[np.abs(v[:,2]-m)<1.e-9,:2].mean(axis=0))
        Q.append(np.asarray(q))
    C=np.concatenate(Q);x0=.5*(C[:,0].min()+C[:,0].max())
    M=solid("Photo only warm uncoated drawing stock",(.642,.555,.407),.828)
    p=solid("Photo only pale smoked graphite dimension transfers",(.229,.248,.192),.79)
    S=solid("Photo only waxy penciled fern large",(.165,.248,.167),.748)
    T=solid("Photo only waxy pecan ink fern small",(.329,.198,.109),.749)
    mesh("Photo only original measurement drafting sheet",box(x0+1.7,.9,.014,PAPER,240.,114.,5.31),M)
    for j,ends in enumerate(Q):
        k,l=ends[np.argsort(ends[:,1])];C=(k+l)*.5;r=.5*np.linalg.norm(l-k)
        card=[]
        for sign in (-1.,1.):
            t=np.linspace(-1.,1.,89)
            Y=r*t;X=sign*r*.374*np.maximum(0.,1.-t*t)**.86*(1+.23*t)
            card.append(np.c_[X,Y]+C)
        for i,q in enumerate(card):
            mesh(f"Photo only exactly scaled fern contour {j} {i}",tape(q,PAPER+.006,PAPER+.024,.219*(ratio if j else 1.)),S if j else T)
        m=np.linspace(-.994,.994,86)
        q=C+np.c_[r*.069*np.sin(m*math.pi),m*r]
        mesh(f"Photo only exactly scaled fern stem {j}",tape(q,PAPER+.007,PAPER+.025,.151*(ratio if j else 1.)),S if j else T)
        for u in (-.62,-.34,-.10,.17,.429,.650):
            t=np.linspace(0.,1.,31)
            for f in (-1.,1.):
                q=C+np.c_[f*r*.295*t*(1.-abs(u))**.7,r*(u+.139*t+f*.017*t*t)]
                mesh(f"Photo only scaled interior leaf vein {j} {u:+.2f} {f:+.0f}",tape(q,PAPER+.006,PAPER+.020,.108*(ratio if j else 1.)),S if j else T)
        for j2,q0 in enumerate(ends):
            phi=np.arange(64)*math.tau/64.
            A=q0+np.c_[np.cos(phi),np.sin(phi)]
            mesh(f"Photo only endpoint transfer dot {j} {j2}",loft([xy(A*.999+q0*.001,PAPER+.004),
              xy(A*.952+q0*.048,PAPER+.021)]),p)

VIEWS={
 "hero":((.153048,-.271158,.302921),(.038048,-.005158,.003921),.283),
 "use":((.140553,-.266199,.377551),(.035553,-.004199,.007551),.351),
 "three":((-.125818,.300905,.359338),(.046182,.005905,.006338),.351),
 "joint":((.107,-.198,.154),(-.010,.007,.013),.132)
}

def matrix(R,p):
    return Matrix(tuple(tuple(float(v) for v in row) for row in np.c_[R,.001*p]) + ((0.,0.,0.,1.),))

def stage(s,view):
    if view not in ("use","three"):return
    ratio,angle=(2.,THETA0) if view=="use" else (3.,17.5)
    Q=transform(ratio,angle);B=transform(RATIO0,THETA0)
    for n in OWN:
        a,p=B[n];b,q=Q[n];R=b@a.T;v=q-R@p+[0.,0.,PAPER-.021]
        o=s.objects[n];o.matrix_world=matrix(R,v)@o.matrix_world
    proof(raw_parts(),ratio,angle)

def lights(s,view):
    L=(
      ((-.166,-.243,.342),9.32,.191,.242,(1.,.861,.703),(.010,-.005,.013)),
      ((.239,-.142,.163),4.31,.129,.107,(.882,.948,1.),(.024,-.013,.012)),
      ((.201,.197,.311),7.90,.159,.205,(1.,.902,.781),(.015,.005,.016)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.114,.127,.118,1.);B["Strength"].default_value=.413
    s.view_settings.exposure=-.237
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.196,.219,.165,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    s=load(out,ASSET,fmt);stage(s,view)
    c=studio(s);lights(s,view);p,t,z=VIEWS[view]
    c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=z;c.data.clip_start=.001
    s.render.resolution_x=int(w);s.render.resolution_y=int(w)*3//4;s.render.resolution_percentage=100
    s.cycles.samples=int(spp);s.cycles.max_bounces=9
    s.render.image_settings.file_format="PNG";s.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=sys.argv[sys.argv.index("--")+1:]
    out=directory(a[0]);cmd=a[1]
    if cmd=="build":build(out)
    elif cmd=="audit" and len(a)==3 and a[2] in ("blend","glb"):audit(out,a[2])
    elif cmd=="render" and len(a) in (4,5,6) and a[2] in ("blend","glb") and a[3] in VIEWS:render(out,*a[2:])
    else:raise ValueError(__doc__)
