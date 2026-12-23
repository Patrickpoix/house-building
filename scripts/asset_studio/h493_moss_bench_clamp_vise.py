"""H493 / Moss Bench, compact clamp-on home hobby vise.
Actual desk-edge throat and mount screw, stable lower base, transverse upper turntable, paired real guides and sliding T bar.
Type context only: https://besseytools.com/getmedia/9cae5381-b803-4186-810f-1fde52a61239/BESSEY_Vises_EN.pdf
Original independent geometry for inert woodworking staging; not a manufacturer replica, installation guide, load or tolerance specification.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|mount|travel|bench [width] [samples]
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ASSET="H493"
U0=-10.86
V0=-38.30
ZG=139.45
ZC=132.21
ZJ=166.14
YG=18.92
P=.3+3.6
PB=3.55
OPEN=23.4
ROT=math.radians(26.85)
A=np.arange(96)*math.tau/96.
CIRC=np.c_[np.cos(A),np.sin(A)]
UP=np.asarray([0.,0.,1.])
XR=np.asarray([1.,0.,0.])
YR=np.asarray([0.,1.,0.])
SLATE="Moss gray warm fine hammered powder enamel"
TOAST="Natural oat cork jaw sleeve silken grain"
IRON="Warm muted graphite burnished steel"
BRONZE="Amber brown satin journal detail"
WALNUT="Cinnamon and walnut main end beads"
FRAME="01 Continuous rounded open C-edge casting"
TOPPAD="02 Real flat elastomer pad below table shoulder"
MNTNUT="03 Bored lower mount collar with helical interior"
MNTSCREW="04 Lower vertical bench securing lead screw"
MNTPAD="05 Lower round bench cushion plate"
MNTGRIP="06 Five-lobe warm bench screw knob"
BASE="07 Stationary mount and drilled vertical register"
TURNTABLE="08 Round independent rotating journal and seat"
LOCK="09 Warm radial swivel lock slider"
BODY="10 Oiled moss stock with three real longitudinal ways"
NUT="11 Fixed real helical lead bushing"
FIXED="12 Fixed elevated jaw carrier"
MOVE="13 Moving upper jaw carriage"
LINERS=("14 Fixed oat flat jaw liner","15 Moving oat flat jaw liner")
RAILS=("16 Left round sliding steel guide rod","17 Right round sliding steel guide rod")
LEAD="18 True helical single moving-jaw lead"
EYE="19 A genuine cross-bored T-bar eye"
TBAR="20 Polished through T handle shaft"
BEADS=("21 Near walnut handle end bead","22 Far walnut handle end bead")
OWN={FRAME:SLATE,TOPPAD:TOAST,MNTNUT:IRON,MNTSCREW:IRON,MNTPAD:TOAST,MNTGRIP:WALNUT,
     BASE:SLATE,TURNTABLE:BRONZE,LOCK:WALNUT,BODY:SLATE,NUT:BRONZE,FIXED:SLATE,MOVE:SLATE,
     **dict.fromkeys(LINERS,TOAST),**dict.fromkeys(RAILS,IRON),LEAD:IRON,EYE:BRONZE,
     TBAR:IRON,**dict.fromkeys(BEADS,WALNUT)}
RING={MNTNUT,BASE,NUT,EYE}
UPPER={TURNTABLE,BODY,NUT,FIXED,MOVE,*LINERS,*RAILS,LEAD,EYE,TBAR,*BEADS}
TRANSLATE={MOVE,LINERS[1],*RAILS}
AXIAL={LEAD,EYE,TBAR,*BEADS}
class Stitch:
    def __init__(self,mode=1):
        self.mode=mode
        self.P=[];self.F=[];self.U=[];self.I={}
    def face(self,*pp):
        ix=[]
        for q in pp:
            x,y,z=q=tuple(round(float(v),8) for v in q)
            if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
            ix.append(self.I[q]);self.U.append([.5+x/163.,.5+y/163.])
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

def loft(RR,ring=False,mode=1):
    A=Stitch(mode)
    for a,b in zip(RR[:-1],RR[1:]):A.join(a,b)
    if ring:A.join(RR[-1],RR[0])
    else:A.cap(RR[0]);A.cap(RR[-1])
    return A.data()

def solid(n,c,r,m=0.):
    v=bpy.data.materials.new(n);v.use_nodes=True;v.diffuse_color=(*c,1.)
    p=v.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1.);p["Roughness"].default_value=r;p["Metallic"].default_value=m
    return v


def uv(d,mode=0):
    p,f,u=d;Q=p[np.asarray(f,int)]
    U=.5+(Q[:,:,0]+.437*Q[:,:,1])/220.
    V=.5+(Q[:,:,2]+.419*Q[:,:,1]-106.)/210.
    if mode:U=.5+(Q[:,:,0]+.35*Q[:,:,2]-60.)/191.;V=.5+Q[:,:,1]/126.
    return p,f,np.stack((U,V),axis=-1).reshape(-1,2)

def xring(x,y,z,r):
    a=np.asarray(r);q=CIRC*(a if a.ndim==0 else a[:,None])
    return np.c_[np.full(len(q),x),q[:,0]+y,q[:,1]+z]

def yring(y,x,z,r):
    a=np.asarray(r);q=CIRC*(a if a.ndim==0 else a[:,None])
    return np.c_[q[:,0]+x,np.full(len(q),y),q[:,1]+z]

def zring(z,x,y,r):
    a=np.asarray(r);q=CIRC*(a if a.ndim==0 else a[:,None])
    return np.c_[q[:,0]+x,q[:,1]+y,np.full(len(q),z)]

def zsolid(Q,x,y=0.,hollow=False):
    return uv(loft([zring(z,x,y,r) for z,r in Q],hollow))

def xsolid(Q,y=0.,z=ZC,hollow=False):
    return uv(loft([xring(x,y,z,r) for x,r in Q],hollow))

def ysolid(Q,x=0.,z=ZC,hollow=False):
    return uv(loft([yring(y,x,z,r) for y,r in Q],hollow))

def sign2(a,b,c):
    w=b-a;v=c-a
    return w[0]*v[1]-w[1]*v[0]

def ears(P):
    L=list(range(len(P)));F=[]
    if sum(sign2(np.zeros(2),P[i],P[(i+1)%len(P)]) for i in L)<0:L=L[::-1]
    while len(L)>3:
        found=False
        for j,k in enumerate(L):
            a,b,c=L[j-1],k,L[(j+1)%len(L)]
            if sign2(P[a],P[b],P[c])<1.e-8:continue
            if any(all(sign2(P[i0],P[i1],P[i2])>=-1.e-9 for i0,i1 in ((a,b),(b,c),(c,a)))
                for i2 in L if i2 not in (a,b,c)):continue
            F.append((a,b,c));L.pop(j);found=True;break
        if not found:raise ValueError("Invalid rounded C casting outline")
    return F+[tuple(L)]

def frame():
    Q=np.asarray([
     (-61.36,90.48),(-61.91,93.17),(-61.37,96.72),(-60.02,99.43),(-57.91,101.04),(-53.17,101.77),
     (13.51,102.07),(24.61,100.93),(31.81,97.66),(36.92,92.31),(39.06,84.94),(40.09,76.17),
     (39.41,51.46),(37.94,40.88),(35.31,33.82),(31.21,28.69),(24.77,24.81),(16.90,22.73),
     (5.11,22.20),(-20.17,22.29),(-28.90,24.1),(-31.61,26.42),(-32.14,29.47),(-31.50,33.14),
     (-28.91,36.36),(-25.03,37.64),(5.72,37.92),(13.24,39.43),(18.43,43.25),(21.31,48.23),
     (22.29,57.11),(22.21,76.92),(20.83,82.39),(18.15,85.24),(13.92,87.98),(4.2,89.51),
     (-53.33,90.44),(-59.48,90.65)])
    crop=np.asarray([-11.,63.])
    C=Stitch();L=[]
    for y,s in ((-20.71,.975),(-20.25,.987),(-19.17,.998),(-16.93,1.),(16.93,1.),(19.17,.998),(20.25,.987),(20.71,.975)):
        R=crop+(Q-crop)*s
        L.append(np.c_[R[:,0],np.full(len(R),y),R[:,1]])
    for a,b in zip(L[:-1],L[1:]):C.join(a,b)
    for i,j,k in ears(Q):C.face(L[0][i],L[0][j],L[0][k]);C.face(L[-1][i],L[-1][j],L[-1][k])
    return uv(C.data())

def rect(w,h,r):
    a=np.linspace(0.,math.pi/2.,24)
    R=[]
    for k,(i,j) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=k*math.pi/2.+a
        R.extend(np.c_[i*(w-r)+r*np.cos(t),j*(h-r)+r*np.sin(t)])
    return np.asarray(R)

def zblocks(Q,x,y):
    G=[]
    for z,w,h,r in Q:
        p=rect(w,h,r)+[x,y];G.append(np.c_[p,np.full(len(p),z)])
    return uv(loft(G))

def xblocks(Q,y,z,mode=0):
    G=[]
    for x,w,h,r in Q:
        p=rect(w,h,r)+[y,z];G.append(np.c_[np.full(len(p),x),p])
    return uv(loft(G),mode)

def top_pad():
    return zblocks(((89.49,17.42,14.58,4.24),(89.64,17.94,14.93,4.52),(90.01,18.21,15.22,4.67),
       (90.90,18.21,15.22,4.67),(91.24,17.74,14.78,4.37)),V0,0.)

def sample(a,b,s=.182):
    return np.linspace(a,b,math.ceil((b-a)/s)+1)

def ht(location,theta,p):
    return np.interp((location/p+theta/math.tau+.062)%1.,
       (0.,.16,.29,.65,.78,1.),(0.,0.,1.,1.,0.,0.))

def mount_screw():
    Q=[]
    for z in sample(11.36,62.25):
        k=np.clip((min(z-11.36,62.25-z))/.72,0.,1.)
        R=(4.31+.97*ht(z,A,PB))*(.72+.28*k)
        Q.append((z,R))
    return zsolid(Q,V0)

def mount_nut():
    Q=[(23.63,11.32),(24.05,12.04),(25.14,13.31),(26.51,13.78),(33.27,13.83),
       (34.85,13.44),(36.16,12.76),(36.80,11.90),(37.14,11.27)]
    for z in sample(23.63,37.14)[::-1]:
        r=4.31+.97*ht(z,A,PB)+.286+.24*np.clip((abs(z-30.385)-5.95)/.805,0.,1.)
        Q.append((z,r))
    return zsolid(Q,V0,hollow=True)

def mount_cushion():
    return zsolid(((58.88,4.64),(59.42,6.06),(60.20,9.39),(61.31,10.25),
       (62.83,10.47),(63.53,10.27),(63.83,9.74),(63.83,7.91)),V0)

def mount_knob():
    Q=[]
    for z,r in ((.30,9.41),(.69,11.44),(1.37,13.42),(2.91,14.32),(5.93,14.46),
       (8.21,13.48),(9.65,12.44),(10.60,9.04),(11.21,7.51),(12.48,5.68),(12.91,4.88)):
        d=np.clip((r-9.16)/3.19,0.,1.);q=r+d*(1.17*np.cos(5.*A)+.15*np.cos(10.*A))
        Q.append((z,q))
    return zsolid(Q,V0)

def pedestal():
    return zsolid(((100.27,26.32),(100.57,28.23),(101.39,29.17),(103.16,29.67),
       (106.93,29.59),(108.17,28.95),(108.87,27.89),(108.87,12.60),(108.64,12.293),
       (100.59,12.293),(100.27,12.57)),U0,hollow=True)

def turntable():
    return zsolid(((101.13,11.68),(101.66,12.023),(108.97,12.023),(109.14,12.18),(109.14,27.41),
       (109.62,28.71),(110.29,29.09),(112.38,28.93),(113.20,28.40),(113.42,25.97),
       (113.42,19.04),(114.28,16.72),(117.16,16.35),(120.75,12.74),(122.80,8.43)),U0)

def lock():
    return ysolid(((-46.29,5.63),(-45.68,6.62),(-43.94,8.18),(-41.28,8.59),(-38.43,8.42),(-35.11,7.38),
       (-33.98,6.43),(-33.31,4.71),(-25.87,4.26),(-21.23,3.92)),U0,104.83)

def body_outline(x,a,b,q,i):
    t=np.arange(32)/32.
    y0=a+(q if i==0 else 0.);y1=b-(q if i==2 else 0.)
    z0=120.99+q;z1=153.11-q
    R=np.r_[np.c_[y0+(y1-y0)*t,np.full(len(t),z0)],np.c_[np.full(len(t),y1),z0+(z1-z0)*t],
       np.c_[y1-(y1-y0)*t,np.full(len(t),z1)],np.c_[np.full(len(t),y0),z1-(z1-z0)*t]]
    return np.c_[np.full(len(R),x),R]

def stator():
    C=Stitch()
    B=(-31.77,-9.5,9.5,31.77)
    for i in range(3):
        yc,zc,R=((-YG,ZG,6.135),(0.,ZC,7.94),(YG,ZG,6.135))[i]
        PP=[body_outline(x,a,b,q,i) for x,q in ((-48.58,1.63),(-48.30,1.18),(-47.64,.47),(-46.92,.12),
           (-46.11,0.),(-9.21,0.),(-8.41,.12),(-7.76,.42),(-7.23,.79),(-6.98,1.63))
           for a,b in [(B[i],B[i+1])]]
        c=np.asarray([yc,zc]);D=PP[0][:,1:]-c;D/=np.linalg.norm(D,axis=1,keepdims=True)
        A=[np.c_[np.full(len(D),x),c+D*r] for x,r in ((-48.58,R+.44),(-48.03,R),(-7.48,R),(-6.98,R+.43))]
        C.join(PP[0],A[0]);C.join(A[-1],PP[-1])
        for p,q in zip(A[:-1],A[1:]):C.join(p,q)
        idx=list(range(0,32))+list(range(64,96))+(list(range(96,128)) if i==0 else list(range(32,64)) if i==2 else [])
        for p,q in zip(PP[:-1],PP[1:]):
            for j in idx:
                k=(j+1)%len(p);C.face(p[j],p[k],q[k]);C.face(p[j],q[k],q[j])
    return uv(C.data())

def bushing():
    Q=[(-47.70,7.43),(-47.41,7.67),(-46.64,7.73),(-40.10,7.73),(-39.13,7.63),(-38.43,7.39)]
    for x in sample(-47.70,-38.43)[::-1]:
        r=4.24+1.11*ht(x,A,P)+.264+.25*np.clip((abs(x+43.065)-3.96)/.675,0.,1.)
        Q.append((x,r))
    return xsolid(Q,hollow=True)

def jaw(i):
    Q=((22.02,32.29,22.11,5.02),(22.43,33.8,22.94,5.42),(23.51,34.79,23.71,6.09),
       (25.02,35.12,24.18,6.23),(27.12,35.38,24.32,6.42),(32.64,35.34,24.29,6.49),
       (36.54,34.23,23.75,6.62),(39.78,30.12,22.64,7.17),(41.71,23.84,20.73,8.92),
       (42.28,19.07,18.73,9.04)) if i else (
       (-55.91,25.52,11.43,4.78),(-55.16,26.99,12.52,5.11),(-53.48,29.27,14.20,5.62),
       (-49.53,30.21,15.91,6.72),(-42.01,31.08,17.69,6.92),(-35.85,33.37,18.77,6.61),
       (-25.70,34.95,18.89,6.29),(-21.09,35.64,18.28,5.81),(-17.72,35.22,17.86,5.37),
       (-16.07,34.17,17.36,4.70))
    return xblocks(Q,0.,154.09 if i else 165.02)

def liner(i):
    Q=((20.69,35.93,11.18,3.38),(20.83,36.59,11.61,3.71),(21.20,36.94,11.91,3.83),
       (24.47,36.81,11.82,3.77),(25.16,36.34,11.47,3.52),(25.43,35.71,11.06,3.44)) if i else (
       (-17.93,35.59,11.01,3.33),(-17.45,36.43,11.51,3.48),(-16.91,36.88,11.89,3.89),
       (-12.37,36.91,11.92,3.89),(-11.86,36.52,11.59,3.63),(-11.73,35.88,11.14,3.38))
    return xblocks(Q,0.,ZJ,1)

def guide(i):
    Q=((-83.09,4.89),(-82.79,5.21),(-81.96,5.37),(-80.64,5.93),(-78.08,5.95),
       (-70.13,5.95),(-39.32,5.95),(-8.49,5.95),(19.27,5.95),(39.21,5.95),(40.53,5.52))
    return xsolid(Q,(-YG,YG)[i],ZG)

def lead():
    Q=[]
    for x in sample(-80.86,47.64):
        k=np.clip(min(x+80.86,47.64-x)/1.03,0.,1.)
        t=np.clip((3.05-x)/6.54,0.,1.)
        r=(4.24+1.11*ht(x,A,P)*t+.33*(1.-t))*(.75+.25*k)
        Q.append((x,r))
    return xsolid(Q)

def eye():
    return ysolid(((-7.49,7.72),(-7.21,8.43),(-6.65,9.05),(-5.09,9.43),(5.12,9.43),
       (6.64,9.08),(7.19,8.42),(7.48,7.75),(7.48,3.87),(7.22,3.644),(-7.21,3.644),(-7.49,3.88)),51.69,ZC,True)

def t_bar():
    return ysolid(((-43.09,2.97),(-42.81,3.26),(-42.03,3.421),(-40.16,3.422),(41.29,3.422),
       (42.15,3.407),(43.02,3.188),(43.26,2.88)),51.69,ZC)

def bead(i):
    Q=((39.61,3.12),(39.84,4.06),(40.75,4.97),(42.52,5.40),(44.80,5.22),
      (46.08,4.81),(46.91,4.08),(47.08,3.22),(47.09,2.04))
    return ysolid([(a*(-1 if i==0 else 1),r) for a,r in Q],51.69,ZC)

def parts():
    return {FRAME:frame(),TOPPAD:top_pad(),MNTNUT:mount_nut(),MNTSCREW:mount_screw(),
       MNTPAD:mount_cushion(),MNTGRIP:mount_knob(),BASE:pedestal(),TURNTABLE:turntable(),LOCK:lock(),
       BODY:stator(),NUT:bushing(),FIXED:jaw(0),MOVE:jaw(1),
       **{n:liner(i) for i,n in enumerate(LINERS)},**{n:guide(i) for i,n in enumerate(RAILS)},
       LEAD:lead(),EYE:eye(),TBAR:t_bar(),**{n:bead(i) for i,n in enumerate(BEADS)}}

def material_set(out):
    rng=np.random.default_rng(493257);t=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(t,t);a=lattice(rng,23);b=lattice(rng,87);c=lattice(rng,233);d=lattice(rng,677)
    metal=np.cos(math.tau*(111.*V+.62*a+.23*b))
    flakes=np.clip(c*.68+.34*d-.491,0.,2.5)
    fiber=np.cos(math.tau*(173.*V+.54*a+.32*b))
    vals=(
      (SLATE,(.169,.298,.224),.548,.051*a+.057*b+.076*flakes+.042*d,.0115*c+.0106*d,.091),
      (TOAST,(.499,.341,.191),.723,.061*a+.052*b+.106*c+.071*d+.024*fiber,.0124*c+.0135*d+.0075*fiber,.012),
      (IRON,(.238,.214,.183),.469,.057*a+.047*b+.063*metal+.043*d,.0062*metal+.0081*d,.684))
    M={}
    for n,col,r,f,h,mm in vals:
        C=np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None]
        m=material(out,n,C,r+.032*a+.043*c,h,439.)
        m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=mm
        M[n]=m
    M[BRONZE]=solid(BRONZE,(.472,.269,.126),.489,.655)
    M[WALNUT]=solid(WALNUT,(.375,.173,.100),.623,.034)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Moss Bench authored finish").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:
        f.material_index=0;f.use_smooth=True
    q.update();o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o);return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Start in main repository")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def build(out):
    P=parts();out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    M=material_set(out)
    for n,d in P.items():
       o=mesh(n,d,M[OWN[n]])
       o["design intent"]="Household clamp-on hobby vise. Bench and wood sample are photo only."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (SLATE,TOAST,IRON):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=-4 if o.name==BODY else 0 if o.name in RING else 2
    if len(b.verts)-len(b.edges)+len(b.faces)!=g:raise ValueError("A repaired seam or real fastener cavity was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.





def ex(a):
    return np.asarray([0.,math.cos(a),math.sin(a)])

def ey(a):
    return np.asarray([math.cos(a),0.,math.sin(a)])

def ez(a):
    return np.asarray([math.cos(a),math.sin(a),0.])

def mechanics(M):
    def hit(n,p,d,l):return cast(M[n][1],p,d,l)
    def must(n,p,d,l):
        q=hit(n,p,d,l)
        if q is None:raise ValueError("Actual ray missed "+n+" "+str(np.round(p,3)))
        return q
    guide_gap=[];upper=[];screw_gap=[];v_screw=[];tool=[];free=[]
    for i,y in enumerate((-YG,YG)):
        for x in (-44.2,-28.1,-11.6):
            p=np.asarray([x,y,ZG])
            for j in range(66):
                d=ex((j+.317)*math.tau/66.)
                g=must(BODY,p,d,9.);h=must(RAILS[i],p,d,7.)
                guide_gap.append(float((g-h)@d))
        for j in range(41):
            p=np.asarray([-51.22,y,ZG])+5.76*ex((j+.273)*math.tau/41.)
            if hit(BODY,p,XR,46.4) is not None:raise ValueError("A round slide way became obstructed")
            free.append(1)
    for x in np.linspace(-46.2,-39.54,13):
        p=np.asarray([x,0.,ZC])
        for j in range(39):
            d=ex((j+.403)*math.tau/39.)
            screw_gap.append(float((must(NUT,p,d,8.)-must(LEAD,p,d,8.))@d))
    for z in np.linspace(25.32,35.25,13):
        p=np.asarray([V0,0.,z])
        for j in range(35):
            d=ez((j+.193)*math.tau/35.)
            v_screw.append(float((must(MNTNUT,p,d,9.)-must(MNTSCREW,p,d,9.))@d))
    for j in range(73):
        d=ez((j+.233)*math.tau/73.);p=np.asarray([U0,0.,104.77])
        upper.append(float((must(BASE,p,d,18.)-must(TURNTABLE,p,d,18.))@d))
        p=np.asarray([U0,0.,98.74])+11.68*d
        if hit(BASE,p,UP,11.4) is not None:raise ValueError("Turntable stationary bore is not truly open")
        free.append(1)
    for j in range(63):
        d=ey((j+.287)*math.tau/63.);p=np.asarray([51.69,0.,ZC])
        tool.append(float((must(EYE,p,d,6.)-must(TBAR,p,d,6.))@d))
        p=np.asarray([51.69,-9.23,ZC])+3.34*d
        if hit(EYE,p,YR,19.0) is not None or hit(LEAD,p,YR,19.0) is not None:
            raise ValueError("T bar work opening is not truly clear of the mounting lead")
        free.append(1)
    for j in range(41):
        d=ex((j+.361)*math.tau/41.)
        if hit(NUT,np.asarray([-49.1,0.,ZC])+3.83*d,XR,12.7) is not None:
            raise ValueError("Longitudinal lead bushing is blocked")
        if hit(MNTNUT,np.asarray([V0,0.,22.8])+3.96*ez((j+.221)*math.tau/41.),UP,15.7) is not None:
            raise ValueError("Vertical mount screw bore is not a real through hole")
        free.extend((1,1))
    for yy in np.linspace(-29.71,29.71,9):
        for z in (157.79,162.49,168.72,173.44):
            p=np.asarray([0.,yy,z])
            L=must(LINERS[0],p,-XR,20.);R=must(LINERS[1],p,XR,29.)
            if abs(L[0]+11.73)>.004 or abs(R[0]-20.69)>.004:
                raise ValueError("True parallel faces in neutral state changed")
    for a in range(49):
        pp=np.asarray([V0,0.,71.21])+6.77*ez((a+.283)*math.tau/49.)
        d=must(TOPPAD,pp,UP,22.)
        u=must(MNTPAD,pp,-UP,15.)
        if abs(d[2]-89.49)>.004 or abs(u[2]-63.83)>.004:
            raise ValueError("Underside bench mount pad and top support are not respectively open")
    if not .145<min(guide_gap)<=max(guide_gap)<.195 or not .260<min(upper)<=max(upper)<.279:
        raise ValueError(f"Actual dual guide or pedestal clearances changed {min(guide_gap),max(guide_gap),min(upper),max(upper)}")
    if not .112<min(screw_gap)<=max(screw_gap)<.423 or not .130<min(v_screw)<=max(v_screw)<.426:
        raise ValueError(f"Actual lead relief drifted in either screw {min(screw_gap),max(screw_gap),min(v_screw),max(v_screw)}")
    if not .216<min(tool)<=max(tool)<.227:raise ValueError(f"Actual T-bar lost sliding fit {min(tool),max(tool)}")
    return dict(sliding_way_pairs=2,actual_way_probes=len(guide_gap),guide_radial_clearance_mm=[min(guide_gap),max(guide_gap)],
       real_hollow_way_and_control_probes=len(free),rotating_pedestal_journal_probes=len(upper),
       rotation_ring_geometric_clearance_mm=[min(upper),max(upper)],linear_lead_fit_probes=len(screw_gap),
       linear_screw_relief_mm=[min(screw_gap),max(screw_gap)],vertical_clamp_lead_fit_probes=len(v_screw),
       vertical_clamp_screw_relief_mm=[min(v_screw),max(v_screw)],sliding_T_bar_rays=len(tool),jaw_faces_probes=72,
       mount_seat_rays=98,mount_flat_pad_separation_mm=25.66,no_force_supported_or_installation_simulated=True)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Clamp-on vise and independent tabletop fixation components missing")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 143.95<E[0]<144.45 or not 94.08<E[1]<94.25 or not 183.38<E[2]<183.85:
        raise ValueError(f"Vise baseline dimensions are no longer consistent: {E}")
    print("H493 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def tf(d,T,R=None):
    p,f,u=d
    return (p if R is None else p@R.T)+np.asarray(T),f,u

def about(d,q,R,T=None):
    q=np.asarray(q)
    return tf(d,q-q@R.T+(0. if T is None else np.asarray(T)),R)

def rx(a):
    c,s=math.cos(a),math.sin(a)
    return np.asarray([[1.,0.,0.],[0.,c,-s],[0.,s,c]])

def rz(a):
    c,s=math.cos(a),math.sin(a)
    return np.asarray([[c,-s,0.],[s,c,0.],[0.,0.,1.]])

def posed(G,shift,turn,bar=0.):
    Q={}
    for n,d in G.items():
        if n in (TBAR,*BEADS):d=tf(d,(0.,bar,0.))
        if n in TRANSLATE:d=tf(d,(shift,0.,0.))
        if n in AXIAL:d=about(d,(0.,0.,ZC),rx(-shift*math.tau/P),(shift,0.,0.))
        if n in UPPER:d=about(d,(U0,0.,0.),rz(turn))
        Q[n]=d
    return Q

def desktop(v):
    b=-16.01 if v=="travel" else -28.10
    w=49.24 if v=="travel" else 61.99
    y=40.30 if v=="travel" else 63.21
    return zblocks(((64.09,w-.84,y-.83,4.51),(64.31,w-.29,y-.29,5.03),(64.92,w,y,5.48),
       (88.50,w,y,5.48),(88.99,w-.32,y-.31,5.18),(89.19,w-.86,y-.92,4.72)),b-w+13.5,0.)

def workpiece(shift):
    l=-11.73+.286;r=20.69+shift-.286
    return xblocks(((l,22.36,26.11,3.78),(l+.305,22.83,26.62,4.21),
       (l+.68,23.13,26.82,4.39),(r-.69,23.13,26.82,4.39),
       (r-.31,22.84,26.64,4.22),(r,22.43,26.14,3.83)),.0,176.4,1)

def stage_data(v,P):
    shift=OPEN if v=="travel" else -11.7 if v=="bench" else 0.
    turn=ROT if v=="bench" else 0.
    bar=8.94 if v=="travel" else 10.62 if v=="bench" else 0.
    G=posed(P,shift,turn,bar)
    Q={n:(d,OWN[n]) for n,d in G.items()}
    Q["Photo only clean maple desktop edge"]=(desktop(v),"BenchWood")
    if v=="bench":
        Q["Photo only free-standing maple coupon held between liners"]=(about(workpiece(shift),(U0,0.,0.),rz(turn)),"SampleWood")
    return Q

VIEWS={
    "hero":((.322,-.409,.372),(-.034,-.002,.091),.329,4,5),
    "mount":((.296,-.447,.155),(-.035,-.001,.087),.325,4,5),
    "travel":((.268,-.224,.352),(-.014,.013,.121),.348,4,5),
    "bench":((.342,-.394,.348),(-.033,.007,.102),.355,4,5)
}

def stage(s,v):
    Q={m:s.objects[n].data.materials[0] for n,m in OWN.items()}
    Q["BenchWood"]=solid("Photo only oiled coffee-tan maple desktop",(.344,.223,.144),.627)
    Q["SampleWood"]=solid("Photo only pale straight maple coupon",(.498,.369,.226),.657)
    for n in OWN:s.objects[n].hide_render=True
    for n,(d,m) in stage_data(v,parts()).items():mesh("Photo only "+n,d,Q[m])

def lights(s,v):
    L=(
      ((-.322,-.374,.478),56.1,.301,.358,(1.,.901,.759),(-.038,-.013,.099)),
      ((.467,-.111,.290),29.7,.228,.304,(.854,.942,1.),(.013,-.004,.104)),
      ((-.031,.309,.452),49.8,.314,.357,(1.,.922,.772),(-.013,.002,.116)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.126,.146,.129,1.);B["Strength"].default_value=.289
    s.view_settings.exposure=-.319
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.178,.191,.167,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    s=load(out,ASSET,fmt);stage(s,view)
    c=studio(s);lights(s,view);p,t,z,y,x=VIEWS[view]
    c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=z;c.data.clip_start=.001
    s.render.resolution_x=int(w);s.render.resolution_y=int(w)*y//x;s.render.resolution_percentage=100
    s.cycles.samples=int(spp);s.cycles.max_bounces=8
    s.render.image_settings.file_format="PNG";s.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=sys.argv[sys.argv.index("--")+1:]
    out=directory(a[0]);cmd=a[1]
    if cmd=="build":build(out)
    elif cmd=="audit" and len(a)==3 and a[2] in ("blend","glb"):audit(out,a[2])
    elif cmd=="render" and len(a) in (4,5,6) and a[2] in ("blend","glb") and a[3] in VIEWS:render(out,*a[2:])
    else:raise ValueError(__doc__)
