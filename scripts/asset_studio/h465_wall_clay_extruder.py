"""H465 / Sienna Loom, original wall-mounted slow clay extruder with a vertical slider and paired links.
Fixed upright hopper, side loading state, and a removable bridge-centered hollow clay shaping insert.
Original scene geometry for household pottery crafts; not a hand-held dough or cookie press.
Category context: https://northstarequipment.com/Extruders.htm
https://scottcreekpottery.net/product-category/scott-creek-pottery-clay-extruders/studio-extruder-wall-mount/
Geometry only. No working-pressure, strength, extrusion quality, pinch safety, or manufacturing specification.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|loading|use|die [width] [samples]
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

ASSET="H465"
BACK=("01 Left wall rail with two actual mount bores","02 Right wall rail with two actual mount bores")
BLK=("03 Left fixed bronze-supported yoke eye","04 Right fixed bronze-supported yoke eye")
BRACE=("05 Left fixed back web","06 Right fixed back web")
UPWEB=("26 Central stationary upper rod-guide stay","27 Cross brace connecting fixed wall rails behind the lever")
BAR="07 Spruce glazed hollow vertical clay hopper"
LIN="08 Open removable warm steel clay liner"
BRING="09 Fixed upper plunger-guide mount and collar"
DIE="10 Removable open outer rounded-rectangle clay die"
HOLD="11 Captive removable bottom keeper collar"
CORE="12 Floating center mandrel for hollow ceramic coil"
BRIDGE="13 Bridge supporting independent centered hollow core"
RAM="14 Vertically translating resilient broad ram face"
ROD="15 Vertically translating plunger rod"
CROSS="16 Translating open crosshead around rod"
STUD=("17 Left live slider trunnion","18 Right live slider trunnion")
LEVER=("19 Left pivoting fixed-fulcrum lever rail","20 Right pivoting fixed-fulcrum lever rail")
LINK=("21 Left articulating compression link","22 Right articulating compression link")
HARD=("23 Fixed main pivot axle","24 Left captive moving upper link axle","28 Right captive moving upper link axle")
GRIP="25 Hollow warm ash lever sleeve"
SAGE="Warm powdered juniper studio metal"
STEEL="Pale low-gloss stainless clay-contact steel"
BRONZE="Muted warm bronze removable retaining components"
ASY="Honey brown ash hand sleeve"
SOFT="Quiet dark polymer ram face"
OWN={**{n:SAGE for n in (*BACK,*BRACE,*UPWEB,BAR,*LEVER)},**{n:BRONZE for n in (*BLK,BRING,HOLD,CROSS,*LINK)},
     **{n:STEEL for n in (LIN,DIE,CORE,BRIDGE,ROD,*STUD,*HARD)},RAM:SOFT,GRIP:ASY}
ZP=315.
YP=45.
UPPER_R=49.
LL=43.
DEFAULT=34.
MINMAX=(-40.,49.)
AN=np.arange(96,dtype=np.float64)*math.tau/96.
VEC=np.c_[np.cos(AN),np.sin(AN)]

class Stitch:
    def __init__(self,mode=1):
        self.mode=mode
        self.P=[];self.F=[];self.U=[];self.I={}
    def face(self,*pp):
        ix=[]
        for q in pp:
            x,y,z=q=tuple(round(float(v),8) for v in q)
            if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
            ix.append(self.I[q]);self.U.append([.5+x/182.,.1+z/410.])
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

def loft(RR,ring=False,mode=1):
    A=Stitch(mode)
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








def xx(P,u):
    p=np.asarray(P,float)
    return np.c_[np.full(len(p),u),p]

def ring(P,loop=False,d=(0.,0.)):
    return loft([xy(VEC*r+np.asarray(d),z) for z,r in P],loop)

def shell(upper,lower,z0,z1,r):
    return ring(((z0,upper),(z1,upper),(z1,lower),(z0,lower)),True)

def rounded_xy(w,h,r,rad):
    q=np.asarray([w*.5-r,h*.5-r]);lo=np.zeros(len(rad));hi=np.full(len(rad),max(w,h)*2.)
    for i in range(36):
        t=(lo+hi)*.5
        p=rad*t[:,None];bad=np.sum(np.maximum(np.abs(p)-q,0.)**2,axis=1)>r*r
        lo=np.where(bad,lo,t);hi=np.where(bad,t,hi)
    return rad*((lo+hi)*.5)[:,None]

def hub(x,y,z,w,h,d,b=.85):
    O=np.asarray((x,y))
    return loft([xy(rr(w*k,h*k,r*k)+O,t) for w,h,r,k,t in (
      (w,h,min(w,h)*.20,.964,z),(w,h,min(w,h)*.2,1.,z+b),(w,h,min(w,h)*.2,1.,z+d-b),
      (w,h,min(w,h)*.2,.969,z+d))])

def barrel():
    o=((100.21,36.01),(100.39,37.14),(100.77,37.57),(102.09,37.74),(106.75,37.76),
       (109.82,37.50),(111.71,36.92),(114.02,36.24),(120.37,36.008),(209.70,36.008),
       (222.54,36.01),(229.28,36.18),(232.75,36.43),(234.17,36.38),(235.09,36.041),(235.411,35.51))
    i=((100.21,33.89),(100.55,33.38),(102.17,32.73),(107.18,32.666),(227.34,32.665),
       (233.12,32.687),(234.69,32.826),(235.411,32.970))
    return ring(o+i[::-1],True)

def liner():
    o=((101.751,32.305),(102.161,32.535),(103.026,32.550),(110.18,32.550),(221.89,32.550),
       (232.71,32.549),(235.451,32.586),(235.478,34.146),(235.784,34.74),(236.272,34.86),(236.566,34.41))
    i=((101.751,31.002),(102.13,30.895),(103.64,30.795),(226.19,30.793),(234.404,30.841),
       (235.336,30.998),(236.102,31.326),(236.566,31.633))
    return ring(o+i[::-1],True)

DSEC=((87.76,33.104,27.24,21.52,4.24),(87.945,33.52,27.25,21.56,4.24),
      (88.482,33.84,27.29,21.60,4.26),(90.64,34.03,27.35,21.68,4.31),
      (93.55,34.13,27.59,21.96,4.47),(96.84,34.16,29.88,24.65,5.35),
      (99.29,34.08,36.81,32.00,7.29),(101.49,33.82,42.13,38.22,9.28))
CSEC=((87.83,17.08,11.83,2.97),(88.19,17.25,12.02,3.02),(89.85,17.29,12.10,3.06),
      (92.63,17.26,12.11,3.05),(96.24,16.96,11.91,3.03),(99.71,15.42,10.55,2.75),
      (103.29,12.01,8.25,2.26),(106.33,8.89,6.37,1.91),(110.694,8.48,6.04,1.792))

def die():
    o=[];i=[]
    for z,r,w,h,b in DSEC:
        o.append(xy(r*VEC,z));i.append(xy(rounded_xy(w,h,b,VEC),z))
    return loft(o+i[::-1],True)

def mandrel():
    return loft([xy(rounded_xy(w,h,r,VEC),z) for z,w,h,r in CSEC])

def clamp():
    o=((85.44,35.91),(85.65,39.17),(86.10,41.54),(86.81,42.43),(88.07,42.88),(90.42,43.08),
       (94.40,43.15),(97.81,42.56),(100.55,41.50),(102.89,40.64),(104.78,40.36),(105.22,39.87))
    i=((85.44,30.46),(85.66,30.22),(87.36,30.22),(87.59,30.52),(87.63,34.246),
       (88.28,34.328),(91.08,34.344),(94.78,34.351),(99.66,34.385),(99.93,34.504),
       (100.13,38.031),(103.54,38.009),(105.22,38.139))
    return ring(o+i[::-1],True)

def guides():
    o=((321.12,10.45),(321.32,10.91),(322.10,11.18),(325.39,11.22),(332.41,11.19),(334.75,11.12),(335.24,10.64))
    i=((321.12,6.062),(321.45,5.909),(322.21,5.843),(334.08,5.847),(334.87,5.918),(335.24,6.088))
    return ring(o+i[::-1],True)

def arm_mesh(bounds,holes,widths,thickness,convert):
    D=Stitch()
    def half(u):return float(np.interp(u,*np.asarray(widths).T))
    for l,(u0,u1) in enumerate(zip(bounds[:-1],bounds[1:])):
        u=np.linspace(u0,u1,max(11,int((u1-u0)/1.20)+1))
        q=np.c_[u,np.asarray([half(t) for t in u])]
        right=np.c_[np.full(16,u1),np.linspace(-half(u1),half(u1),18)[1:-1]]
        left=np.c_[np.full(16,u0),np.linspace(half(u0),-half(u0),18)[1:-1]]
        P=np.r_[q*[1.,-1.],right,q[::-1],left]
        Q=P-[holes[l][0],0.]
        K=Q/np.linalg.norm(Q,axis=1)[:,None]*holes[l][1]+[holes[l][0],0.]
        a=convert(P,-thickness);b=convert(P,thickness)
        c=convert(K,-thickness);d=convert(K,thickness)
        D.join(a,c);D.join(b,d);D.join(c,d)
        for i in range(len(P)):
           j=(i+1)%len(P)
           if (l<len(holes)-1 and P[i,0]==P[j,0]==u1) or (l>0 and P[i,0]==P[j,0]==u0):continue
           D.face(a[i],a[j],b[j]);D.face(a[i],b[j],b[i])
    return D.data()

def back(side):
    x=side*32.63
    def convert(q,t):return np.c_[q[:,1]+x,np.full(len(q),53.1+t),q[:,0]+88.]
    return arm_mesh((-12.,111.4,275.3),((0.,4.145),(263.1,4.145)),
      ((-12.,6.1),(-9.,8.12),(0.,8.50),(39.38,8.02),(221.8,8.06),(263.1,8.69),(275.3,6.91)),3.11,convert)

def lever(side):
    x=side*19.62
    def convert(q,t):return np.c_[np.full(len(q),x+t),-q[:,0],q[:,1]]
    return arm_mesh((-11.52,24.96,173.12),((0.,4.851),(UPPER_R,4.658)),
      ((-11.52,4.77),(-7.24,8.04),(0.,9.12),(16.22,9.45),(32.32,9.41),
       (50.93,9.51),(62.40,8.52),(89.33,7.34),(123.49,6.44),(151.28,5.77),(173.12,5.11)),2.48,convert)

def link(side):
    x=side*13.72
    def convert(q,t):return np.c_[np.full(len(q),x+t),q[:,1],q[:,0]]
    return arm_mesh((-7.64,21.81,50.67),((0.,4.644),(LL,4.701)),
      ((-7.64,4.89),(-4.02,7.19),(0.,7.51),(8.94,5.70),(21.80,5.42),
       (33.66,5.71),(43.21,7.37),(50.67,5.18)),2.30,convert)

def anchor(side):
    x=side*28.11
    def convert(q,t):return np.c_[np.full(len(q),x+t),q[:,0]+YP,q[:,1]+ZP]
    return arm_mesh((-11.56,11.16),((0.,4.870),),
      ((-11.56,5.17),(-9.31,8.09),(0.,10.92),(9.37,11.11),(11.16,9.06)),3.38,convert)

def grip():
    t=(-156.36,-156.62,-157.53,-158.94,-170.13,-181.11,-185.49,-187.83,-188.33)
    O=[(49.2,17.20,4.78),(50.2,18.48,5.3),(53.1,20.44,6.39),(55.1,21.98,6.4),(56.1,22.50,6.62),
      (55.6,21.83,6.3),(53.36,20.32,6.177),(48.28,17.9,5.94),(46.89,17.01,5.55)]
    I=[(46.72,13.26,4.08),(46.26,13.05,4.0),(46.18,12.93,4.0),(46.18,12.93,4.0),(46.11,12.92,4.0),
      (45.82,12.89,3.94),(44.44,12.15,3.74),(43.87,11.91,3.6),(43.25,11.65,3.5)]
    def A(j,k):return np.c_[rr(*k)[:,0],np.full(72,t[j]),rr(*k)[:,1]]
    P=[]
    for j,k in enumerate(O):P.append(A(j,k))
    for j in reversed(range(len(I))):P.append(A(j,I[j]))
    return loft(P,True)

def horizontal(P):
    return loft([xx(r*VEC,x) for x,r in P])

def axis_pin(big):
    rz=4.663 if big else 4.451;h=32.81 if big else 25.03
    return horizontal(((-h,rz-.23),(-h+.21,rz+.79),(-h+.48,rz+.914),
      (-h+1.25,rz+.929),(-h+1.64,rz+.823),(-h+1.83,rz),
      (h-1.83,rz),(h-1.64,rz+.828),(h-1.25,rz+.923),
      (h-.48,rz+.901),(h-.21,rz+.774),(h,rz-.197)))

def upper_pin(s):
    q=((11.342,4.477),(11.359,5.141),(11.401,5.16),(11.415,4.451),
       (14.49,4.451),(19.43,4.451),(22.126,4.451),(22.178,4.393),(22.42,5.017),
       (22.685,5.231),(23.141,5.188),(23.429,4.782))
    return horizontal(tuple((s*x,r) for x,r in q))

def trunnion(s):
    q=((8.75,4.37),(9.05,4.553),(10.10,4.860),(10.67,4.836),(10.91,4.458),
       (15.96,4.437),(16.12,4.532),(16.35,5.136),(16.83,5.211),(17.50,4.993),(17.71,4.498))
    return horizontal(tuple((s*x,r) for x,r in q))

def raw_parts():
    D={BAR:barrel(),LIN:liner(),BRING:guides(),DIE:die(),HOLD:clamp(),CORE:mandrel(),
      BRIDGE:hub(0.,0.,107.744,58.18,5.22,4.54,b=.39),
      ROD:ring(((-67.38,5.021),(-67.04,5.583),(-66.62,5.601),(-54.46,5.596),(88.43,5.597),(94.10,5.583),
         (94.326,5.42),(96.18,5.33),(96.71,4.94))),
      RAM:ring(((-69.00,28.93),(-68.781,29.78),(-68.257,30.365),(-67.842,30.531),
         (-66.58,30.586),(-65.12,30.582),(-64.12,30.47),(-63.23,30.204),(-62.74,29.49))),
      CROSS:ring(((-6.31,8.367),(-5.99,9.396),(-5.36,10.02),(-4.18,10.22),(4.18,10.22),
          (5.36,10.02),(5.997,9.397),(6.32,8.36),(6.32,5.841),(5.70,5.76),
          (-5.7,5.76),(-6.31,5.84)),True),
      HARD[0]:axis_pin(True),HARD[1]:upper_pin(-1.),HARD[2]:upper_pin(1.),GRIP:grip()}
    for j,sg in enumerate((-1,1)):
       D[BACK[j]]=back(sg);D[BLK[j]]=anchor(sg)
       D[BRACE[j]]=hub(sg*26.02,36.3,129.60,15.18,36.32,24.31,b=1.34)
       D[LEVER[j]]=lever(sg);D[LINK[j]]=link(sg);D[STUD[j]]=trunnion(sg)
    Q=[]
    for y,w,h,z in ((8.39,11.75,11.28,328.21),(9.31,13.2,12.28,328.44),
                    (14.17,15.01,12.60,328.79),(24.06,15.85,12.58,332.76),
                    (42.71,16.44,11.44,336.41),(51.74,17.11,10.88,338.56),
                    (54.16,16.67,10.62,339.56)):
        p=rr(w,h,1.62);Q.append(np.c_[p[:,0],np.full(len(p),y),p[:,1]+z])
    D[UPWEB[0]]=loft(Q);D[UPWEB[1]]=hub(0.,53.52,333.87,74.71,5.39,10.27,b=.77)
    return D

def rx(a):
    c=math.cos(a);s=math.sin(a)
    return np.asarray([[1.,0.,0.],[0.,c,-s],[0.,s,c]])

def kinematics(theta):
    a=math.radians(theta)
    pivot=np.array([0.,YP,ZP])
    K=pivot+np.array([0.,-UPPER_R*math.cos(a),UPPER_R*math.sin(a)])
    dz=math.sqrt(LL*LL-K[1]*K[1])
    J=np.asarray([0.,0.,K[2]-dz])
    return pivot,K,J,a,-math.atan2(K[1],dz)

def matrices(theta):
    P,K,J,a,u=kinematics(theta)
    E=np.eye(3)
    Q={n:(E,np.zeros(3)) for n in OWN}
    Q.update({n:(rx(-a),P) for n in (*LEVER,GRIP)})
    Q.update({n:(rx(u),J) for n in LINK})
    Q[HARD[0]]=(E,P);Q[HARD[1]]=(E,K);Q[HARD[2]]=(E,K)
    Q.update({n:(E,J) for n in (ROD,RAM,CROSS,*STUD)})
    return Q

def placed(D,P):
    return {n:(d[0]@P[n][0].T+P[n][1],d[1],d[2]) for n,d in D.items()}

def parts(angle=DEFAULT):
    D=raw_parts();return placed(D,matrices(angle))

def solid(n,c,r,m=0.):
    v=bpy.data.materials.new(n);v.use_nodes=True;v.diffuse_color=(*c,1.)
    p=v.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1.);p["Roughness"].default_value=r;p["Metallic"].default_value=m
    return v






def material_set(out):
    rng=np.random.default_rng(465211)
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u)
    a=lattice(rng,28);b=lattice(rng,119);c=lattice(rng,402);d=lattice(rng,16)
    film=np.maximum(0.,.65*b+.82*c-.621)**2
    wood=np.sin(math.tau*(67.*U+.81*a+.54*d))+.34*np.sin(math.tau*(146.*U+1.12*b))
    M={}
    for n,col,r,f,h in (
       (SAGE,(.114,.216,.168),.619,.064*a+.043*b+.061*c-.124*film,.0061*b+.0067*c-.022*film),
       (ASY,(.401,.193,.086),.584,.152*wood+.060*a+.041*b,.0085*wood+.0038*b+.0028*c),
       (BRONZE,(.439,.248,.111),.497,.062*a+.026*b+.044*c,.0034*b+.0037*c)):
        col=np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None]
        M[n]=material(out,n,col,r+.044*a+.027*b,h,84.)
    M[BRONZE].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.587
    M[STEEL]=solid(STEEL,(.436,.426,.375),.442,.67)
    M[SOFT]=solid(SOFT,(.151,.138,.089),.769)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Sienna Loom authored physical UV physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:
        f.material_index=0;f.use_smooth=n not in (*BACK,*LEVER,*BLK,*LINK,*BRACE,*UPWEB,BRIDGE)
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
        o["design intent"]="Low-speed ceramic-clay form making with open vertically linked ram and removable hollow die."
        if n in (ROD,RAM,*LEVER,*LINK,CROSS):o["kinematic intent"]="Paired lever links to full-height guide; recompute pose as one linkage group."
        if n==DIE:o["hollow inset"]="Change as assembly with above bridge-supported centered core."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (SAGE,ASY,BRONZE):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    if o.name in (*BACK,*LEVER,*LINK) and len(b.verts)-len(b.edges)+len(b.faces)!=-2:raise ValueError("Both through bores must survive transport")
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def specs(M):
    T=matrices(DEFAULT)
    P,K,J,a,u=kinematics(DEFAULT)
    def q(n,p,d,length):
        B,t=T[n];h=cast(M[n][1],B@p+t,B@d,length)
        return None if h is None else (h-t)@B
    def rz(n,x,y,z,a,outer=False):
        d=np.asarray([math.cos(a),math.sin(a),0.]);p=np.asarray([x,y,z],float)
        h=q(n,p+(42.*d if outer else 0.),-d if outer else d,42.)
        return None if h is None else math.hypot(h[0]-x,h[1]-y)
    def rxr(n,x,y,z,a,outer=False):
        d=np.asarray([0.,math.cos(a),math.sin(a)]);p=np.asarray([x,y,z],float)
        h=q(n,p+(10.*d if outer else 0.),-d if outer else d,10.)
        return None if h is None else math.hypot(h[1]-y,h[2]-z)
    h=[];s=[];piv=[];rod=[];die=[]
    for a0 in np.linspace(0.,math.tau,24,endpoint=False):
       for z in (105.1,118.44,157.31,222.91,230.27):
          r=rz(BAR,0.,0.,z,a0);p=rz(LIN,0.,0.,z,a0,True)
          if p is None or r is None:raise ValueError("Liner is not truly removable")
          h.append(r-p)
       for zz in (-66.49,-66.17,-65.83,-65.40):
          z=J[2]+zz
          p=rz(RAM,0.,0.,zz,a0,True);r=rz(LIN,0.,0.,z,a0)
          if r is None or p is None:raise ValueError("Ram enters nowhere in real chamber")
          s.append(r-p)
       for z in (323.27,326.11,329.20,332.34):
          r=rz(BRING,0.,0.,z,a0);p=rz(ROD,0.,0.,z-J[2],a0,True)
          if r is None or p is None:raise ValueError("Vertical rod or true fixed guide missing")
          rod.append(r-p)
       for i,n in enumerate(LEVER):
          x=(-1 if i==0 else 1)*19.62
          for y,ax in ((0.,0),(-UPPER_R,1)):
              r=rxr(n,x,y,0.,a0);p=rxr(HARD[0] if ax==0 else HARD[i+1],x,0.,0.,a0,True)
              if r is None or p is None:raise ValueError("Lever eye or joint captured axle absent")
              piv.append(r-p)
       for z in (90.28,92.52,95.80,98.28):
          r=rz(HOLD,0.,0.,z,a0);p=rz(DIE,0.,0.,z,a0,True)
          if p is None or r is None:raise ValueError("Die retention lip is not hollow")
          die.append(r-p)
    if min(h)<.099 or max(h)>.145 or min(s)<.180 or max(s)>.295:
        raise ValueError(f"Clay liner or piston bore mismatch: {min(h),max(h),min(s),max(s)}")
    if min(rod)<.229 or min(piv)<.176 or min(die)<.180:
        raise ValueError(f"Fixed guide, linkage or exchange die fit invalid: {min(rod),min(piv),min(die)}")
    strips=[]
    for z in (88.131,89.127,90.013,91.83,94.31):
       for a0 in np.linspace(0.,math.tau,32,endpoint=False):
            o=rz(DIE,0.,0.,z,a0);i=rz(CORE,0.,0.,z,a0,True)
            if o is None or i is None or not 4.60<o-i<(6.68 if z<=92. else 7.74):
                raise ValueError(f"Continuous hollow-profile die path closed or too thin: {(z,a0,i,o)}")
            strips.append(o-i)
    pass_rays=0
    for x,y in ((9.46,0.),(-9.46,0.),(10.32,1.76),(-10.32,-1.76),(0.,7.20),(0.,-7.20),(4.26,7.78),(-4.26,-7.78)):
       for z in (101.78,105.34):
          if any(q(n,(x,y,z),(0.,0.,-1.),20.) is not None for n in (CORE,DIE,HOLD)):
              raise ValueError("Intended hollow section has flows obstructed by modeled hardware")
          pass_rays+=1
    return {"ram_radial_fit_mm":(min(s),max(s)),"liner_radial_fit_mm":(min(h),max(h)),
       "guided_rod_radial_mm":(min(rod),max(rod)),"lever_axle_minimum_mm":min(piv),
       "die_retainer_radial_mm":min(die),"hollow_profile_path_witnesses":len(strips),
       "continuous_hollow_path_mm":(min(strips),max(strips)),"through_die_witnesses":pass_rays}

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Editable clay-extruder assembly changed")
    M={n:inspect(objects[n],g,fmt) for n,g in OWN.items()}
    E=np.ptp(np.concatenate([d[0] for d in M.values()]),axis=0)
    if np.max(np.abs(E-[86.3,173.106445,351.453089]))>.11:
       raise ValueError(f"Wrong wall-extruder assembly scale {E}")
    print("H465 actual "+fmt+" "+json.dumps(dict(specs(M),parts=len(M),mm=list(E))))

def shift(x=0.,y=0.,z=0.):
    return Matrix.Translation((x*.001,y*.001,z*.001))

def matrix(R,p):
    return Matrix(tuple(tuple(float(v) for v in a) for a in np.c_[R,p*.001]) + ((0.,0.,0.,1.),))

def wall():
    P=solid("Photo only warm clay-green sealed mounting backer",(.266,.325,.241),.787)
    L=solid("Photo only dark ash contact rail",(.354,.193,.112),.73)
    # The wall directly meets the fixed rear rails; it is intentionally absent from exports.
    def wrap(top,width,h,y0,cz,deep):
        a=rr(width,h,5.22)+[0.,cz]
        return loft([np.c_[a[:,0],np.full(len(a),y0+t),a[:,1]] for t in (0.,deep)])
    mesh("Photo only mounting wall plane",wrap(365.3,151.5,318.4,56.243,220.3,12.7),P)
    mesh("Photo only thin lower wall backer accent",wrap(71.45,131.2,16.5,55.88,72.54,.361),L)

def clay():
    m=solid("Photo only freshly formed ochre ceramic clay",(.403,.203,.112),.745)
    o=solid("Photo only dark saturated clay side of sample",(.275,.117,.065),.791)
    T=solid("Photo only small sealed ash ledge under samples",(.419,.276,.149),.789)
    def hollow(z0,z1,x=0.,y=0.,turn=0.,sway=0.):
        v=np.asarray([[math.cos(turn),-math.sin(turn)],[math.sin(turn),math.cos(turn)]])
        Q=[];U=[]
        for j,z in enumerate(np.linspace(z0,z1,12)):
            p=(z1-z)/(z1-z0)
            if sway:k=.47*p*p;s=.48*math.sin(p*math.pi*.74)
            else:k=0.;s=0.
            A=rounded_xy(27.02+.15*p,21.32+.055*p,4.219,VEC)
            B=rounded_xy(17.428+.039*p,12.222+.05*p,3.109,VEC)
            Q.append(xy(A@v.T+[x+k,y+s],z));U.append(xy(B@v.T+[x+k,y+s],z))
        return loft(Q+U[::-1],True)
    mesh("Photo only hollow coil meeting die outlet",hollow(45.69,87.749,sway=1.),m)
    mesh("Photo only small work ledge",hub(24.,-20.,20.33,172.,92.3,13.616,1.37),T)
    mesh("Photo only earlier hollow clay sample",hollow(34.03,59.91,54.,-32.64,math.radians(-18.3)),o)
    mesh("Photo only second small hollow clay section",hollow(34.03,51.83,79.,-12.63,math.radians(15.64)),m)

VIEWS={
 "hero":((.243032,-.464273,.365873),(.025032,-.022273,.243873),.355),
 "loading":((.259557,-.493986,.433633),(.026557,-.009986,.262633),.386),
 "use":((.273406,-.462823,.316446),(.028406,-.027823,.207446),.422),
 "die":((.146,-.277,.213),(.038,-.021,.101),.261)
}

def stage(s,v):
    theta={"hero":DEFAULT,"loading":49.,"use":-34.,"die":DEFAULT}[v]
    T=matrices(theta);Q=matrices(DEFAULT)
    for n in OWN:
        a,t=Q[n];b,r=T[n];m=b@a.T
        o=s.objects[n];o.matrix_world=matrix(m,r-m@t)@o.matrix_world
    wall()
    if v=="use":clay()
    elif v=="die":
        for n in (DIE,CORE,BRIDGE):s.objects[n].matrix_world=shift(93.,-7.,-34.5)@s.objects[n].matrix_world
        s.objects[HOLD].matrix_world=shift(11.,-32.,-38.5)@s.objects[HOLD].matrix_world

def lights(s,v):
    a=(
      ((-.229,-.359,.436),15.9,.218,.303,(1.,.894,.760),(.002,-.019,.177)),
      ((.280,-.234,.257),7.8,.165,.211,(.883,.948,1.),(.009,-.041,.176)),
      ((.249,.143,.412),11.7,.141,.266,(1.,.901,.784),(.003,-.023,.194)))
    for o,(p,w,k,h,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],a):
        o.location=p;o.data.energy=w;o.data.size=k;o.data.size_y=h;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.120,.134,.119,1.);B["Strength"].default_value=.414
    s.view_settings.exposure=-.235
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.204,.231,.190,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    s=load(out,ASSET,fmt);stage(s,view)
    c=studio(s);lights(s,view);p,t,z=VIEWS[view]
    c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=z;c.data.clip_start=.001
    s.render.resolution_x=int(w);s.render.resolution_y=int(w)*(3 if view=="die" else 5)//4;s.render.resolution_percentage=100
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
