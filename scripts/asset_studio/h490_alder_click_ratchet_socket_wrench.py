"""H490 / Alder Click, original household ratcheting socket handle.
Asymmetric internal teeth and separate guided pawl; open square drive and removable, double-sided adapter.
One true socket has a 1/4-inch square recess and opposite 10-mm-class external-hex recess, separated by a solid web.
Category context only: https://www.wera.de/en/tools/8003-a-zyklop-metal-ratchet-with-push-through-square-and-1-4-drive
Original look and geometry, not a replica or service tool. No torque, material-strength, spring-loading, or certification claims.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|mechanism|socket|use [width] [samples]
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

ASSET="H490"
CX=-58.2
C=np.asarray([CX,0.])
S=np.asarray([-2.4,-31.6])
UP=np.asarray([0.,0.,1.])
XAX=np.asarray([1.,0.,0.])
N=30
PITCH=math.tau/N
NA=720
A=np.arange(NA)*math.tau/NA
COS=np.cos(A)
SIN=np.sin(A)
D=np.c_[COS,SIN]
TOP=30.72
SHAFT_BASE=11.19
SHAFT_CAP=30.22
SHIFT=7.211
SQ=3.175
BORE=3.388
POS=16.36
CASE="01 Satin compact ring housing"
LID="02 Ivory nickel removable upper bearing cap"
RACE="03 Lower bearing ring"
GEAR="04 Thirty asymmetric full-depth ratchet teeth wheel"
PAWL="05 Radially guided bronze pawl"
SPRING="06 Separate spring behind pawl"
RAILS=("13 Lower actual pawl guide rail","14 Upper actual pawl guide rail")
AXLE="07 Double-ended removable square drive"
NECK="08 Curved forged support spine"
GRIP="09 Cambered saddle-red tactile grip"
FOOT="10 Warm metal end trim"
NUTSOCK="11 Two blind service cavities in detachable socket"
LIP="12 Brass socket size finder band"
STEEL="Flax brushed satin nickel housing"
WARM="Faded saddle-red grained tool grip"
CARBON="Graphite steel microbrush"
BRONZE="Soft gold-brown anodized bronze look"
NICKEL="Ivory warm satin keeper"
OWN={CASE:STEEL,LID:NICKEL,RACE:CARBON,GEAR:CARBON,PAWL:BRONZE,SPRING:NICKEL,
     AXLE:STEEL,NECK:STEEL,GRIP:WARM,FOOT:BRONZE,NUTSOCK:STEEL,LIP:BRONZE,**dict.fromkeys(RAILS,NICKEL)}
RING={CASE,LID,RACE,GEAR,LIP}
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
    p,f,u=d;C0=p[np.asarray(f,int)]
    if mode==1:
        U=.5+np.stack(((C0[:,:,0]-54.)/98.,(C0[:,:,1]+.313*C0[:,:,2]-7.)/39.),axis=-1)
    elif mode==2:
        L=C0[:,:,:2]-S
        u=np.arctan2(L[:,:,1],L[:,:,0])/math.tau
        d=np.max(u,axis=1)-np.min(u,axis=1)
        u=np.where((d[:,None]>.5)&(u<0.),u+1.,u)
        U=np.stack((u+.5,C0[:,:,2]/31.6),axis=-1)
    else:
        U=.5+np.stack((C0[:,:,0]/190.,(C0[:,:,1]+.41*C0[:,:,2])/114.),axis=-1)
    return p,f,U.reshape(-1,2)

def ring(z,r,p=C):
    q=np.asarray(r)
    return np.c_[D*(q if q.ndim==0 else q[:,None])+p,np.full(NA,z)]

def annular(rows,p=C,mode=0):
    return uv(loft([ring(z,r,p) for z,r in rows],True),mode)

def face_profile(af,n,phase=0.):
    t=(A-phase+math.pi/n)%(math.tau/n)-math.pi/n
    # Short true corner radii; flat span remains broad and independently measurable.
    q=af/np.cos(t)
    e=abs(t)/(math.pi/n)
    return q-.055*np.clip((e-.899)/.101,0.,1.)**2

def case():
    o=np.interp(np.cos(A),[-1.,-.4,.22,.76,1.],[17.86,17.97,18.27,18.48,18.81])
    return annular(((16.44,o-.42),(16.83,o),(17.37,o+.12),(28.92,o+.13),(29.86,o),
      (30.29,o-.48),(30.29,16.98),(29.87,16.70),(17.06,16.70),(16.44,17.06)))

def bearing(top):
    P=((28.12,16.54),(28.29,16.92),(29.91,16.91),(30.59,16.73),(30.72,16.42),(30.72,9.34),
      (30.45,8.96),(28.56,8.96),(28.12,9.27))
    return annular(P if top else tuple((47.06-z,r) for z,r in P))

def tooth(a):
    t=(a/PITCH+.105)%1.
    return np.interp(t,[0.,.14,.43,.71,.84,.915,.956,1.],
        [11.61,11.61,12.37,13.071,13.19,13.12,12.28,11.61])

def gear():
    r=tooth(A)
    square=face_profile(BORE,4)
    return annular(((17.34,8.34),(17.59,8.684),(20.87,8.684),(21.11,8.77),
      (21.11,r-.28),(21.35,r),(25.70,r),(25.94,r-.29),(25.94,8.77),(26.21,8.684),
      (29.61,8.684),(29.96,8.35),(29.96,square+.34),(29.70,square),(17.58,square),(17.34,square+.32)))

def sections(poly,z,b=1.):
    Q=np.asarray(poly);p=Q.mean(0)
    return np.c_[p+(Q-p)*b,np.full(len(Q),z)]

def pawl():
    P=np.asarray([[11.91,-.134],[11.91,.143],[12.095,.456],[12.874,.89],
      [13.79,.97],[14.78,.92],[15.11,.63],[15.11,-.63],[14.75,-.96],
      [13.6,-.91],[12.57,-.652],[12.011,-.321]])+C
    return uv(loft([sections(P,z,s) for z,s in ((21.58,.91),(21.77,1.),(25.26,1.),(25.46,.91))]))

def wire():
    Q=[]
    for a in np.linspace(0.,math.tau*4.25,390):
        v=np.asarray([15.06+1.21*a/(math.tau*4.25),.65*math.cos(a),23.57+.65*math.sin(a)])
        u=np.asarray([.0453,-.65*math.sin(a),.65*math.cos(a)])
        n=np.asarray([0.,math.cos(a),math.sin(a)]); b=np.cross(n,u)
        b/=np.linalg.norm(b)
        T=np.arange(20)*math.tau/20.
        Q.append(v+np.r_[C,0.]+.128*(np.cos(T)[:,None]*n+np.sin(T)[:,None]*b))
    return uv(loft(Q))

def guide(i):
    side=1 if i else -1
    p=np.asarray([(13.74,1.052),(16.49,1.052),(16.79,1.177),(16.83,1.538),(16.59,1.835),
       (14.03,1.835),(13.68,1.664),(13.63,1.349)])*[1.,side]+C
    return uv(loft([sections(p,z,s) for z,s in ((21.35,.9),(21.52,1.),(25.63,1.),(25.81,.9))]))

def axle():
    s=face_profile(SQ,4)
    return uv(loft([ring(z,s*k) for z,k in ((SHAFT_BASE,.77),(11.52,.877),(12.21,1.),
      (13.73,1.),(14.26,1.),(19.7,1.),(26.24,1.),(28.82,1.),
      (29.52,.947),(TOP-.79,.874),(SHAFT_CAP,.762))]))

def sweep(rows,mode=0):
    t=np.arange(104)*math.tau/104.
    Y=np.sign(np.cos(t))*abs(np.cos(t))**.77
    Z=np.sign(np.sin(t))*abs(np.sin(t))**.73
    return uv(loft([np.c_[np.full(len(t),x),Y*w+cy,Z*h+cz] for x,cy,cz,w,h in rows]),mode)

def hand_ridges():
    x=np.linspace(15.01,92.02,125)
    v=(x-15.)/77.1
    swell=np.sin(math.pi*v)**.68
    train=.86*np.sin(math.tau*(x-16.)/7.25)**10.
    return [(a,.26*np.sin(1.8*math.pi*w),23.44+1.33*w,7.763+5.71*s+.29*t,5.45+2.67*s+.34*t)
      for a,w,s,t in zip(x,v,swell,train)]

def grip():
    rows=[(11.41,0.,23.36,5.25,3.79),(12.74,0.,23.38,6.87,4.52),
          (14.35,0.,23.42,7.58,5.29)]+hand_ridges()+[
       (93.41,.04,24.91,7.17,5.11),(95.52,.04,24.94,6.01,4.43),(96.43,.04,24.97,4.74,3.64),
       (96.89,.04,24.97,3.31,2.23)]
    return sweep(rows,1)

def neck():
    return sweep(((-40.99,0.,23.4,6.17,4.14),(-40.32,0.,23.41,7.08,4.63),
      (-39.33,0.,23.4,7.16,4.53),(-33.18,.17,23.27,5.76,3.92),(-23.78,.36,23.21,4.69,3.38),
      (-13.86,.26,23.18,4.49,3.27),(-2.82,.15,23.21,4.39,3.18),(7.78,.03,23.26,4.87,3.51),
      (15.3,.0,23.34,5.10,3.74),(20.5,.01,23.39,5.22,3.77)))

def foot():
    return sweep(((93.23,.04,24.9,6.63,4.81),(94.82,.04,24.93,6.38,4.72),(96.32,.04,24.97,5.33,4.05),
      (96.86,.04,24.97,4.75,3.61),(97.42,.04,24.97,3.14,2.64),(97.57,.04,24.97,2.19,1.59)))

def socket():
    K=face_profile(4.98,6)
    Q=face_profile(BORE,4)
    L=[]
    for z,r in ((3.02,K-.08),(3.32,K),(12.28,K),(14.10,K-.13),(14.89,5.19),(15.1,4.73)):
        L.append(ring(z,r if z>3.03 else r+.78,S))
    L=L[::-1]
    for z,r in ((3.02,7.31),(3.24,7.64),(3.78,8.02),(4.99,8.19),(9.01,8.23),(18.65,8.24),
                (19.66,8.17),(20.08,8.09),(20.64,8.13),(21.18,8.13),(21.77,8.21),
                (23.25,8.22),(25.46,8.17),(27.03,8.14),(29.34,8.10),(30.11,7.73),(30.56,7.2),
                (30.56,Q+.68),(30.33,Q+.41),(29.92,Q+.29),(29.37,Q),(21.11,Q),(20.12,Q-.12),(19.31,4.11)):
        if 23.25<=z<=27.03:r=r+.24*np.cos(42*A)-.055*(np.cos(42*A)**2)
        L.append(ring(z,r,S))
    return uv(loft(L),2)

def lip():
    return annular(((20.12,8.07),(20.25,8.262),(21.37,8.267),(21.64,8.21),(21.74,8.076),
       (21.5,7.98),(20.2,7.98)),S,2)

def parts():
    return {CASE:case(),LID:bearing(True),RACE:bearing(False),GEAR:gear(),PAWL:pawl(),
       SPRING:wire(),AXLE:axle(),NECK:neck(),GRIP:grip(),FOOT:foot(),NUTSOCK:socket(),LIP:lip(),
       **{n:guide(i) for i,n in enumerate(RAILS)}}

def material_set(out):
    rng=np.random.default_rng(490911)
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u);a=lattice(rng,19);b=lattice(rng,97);c=lattice(rng,239);d=lattice(rng,683)
    enamel=np.cos(math.tau*(236*U+.29*a+.12*b));brush=np.cos(math.tau*(133.*V+.61*a+.39*b))
    M={}
    for n,col,r,f,h,metal in (
       (WARM,(.344,.101,.073),.613,.057*a+.052*b+.074*c+.047*d,.0104*b+.012*c+.0163*d,.016),
       (STEEL,(.417,.359,.279),.476,.054*a+.042*b+.045*brush+.039*d,.0058*brush+.0094*d,.749),
       (CARBON,(.172,.166,.153),.508,.048*a+.054*b+.072*enamel+.043*d,.0081*enamel+.0082*d,.683)):
        k=np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None]
        m=material(out,n,k,r+.033*a+.041*c,h,470.)
        m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=metal;M[n]=m
    M[BRONZE]=solid(BRONZE,(.507,.281,.120),.437,.634)
    M[NICKEL]=solid(NICKEL,(.556,.493,.378),.438,.704)
    return M
def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Alder Click authored finish").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Household ratchet and socket. Removable drive, bearing cap, and tooth wheel; use fixture and exposed service positions are photo only."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (WARM,STEEL,CARBON):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=0 if o.name in RING else 2
    if len(b.verts)-len(b.edges)+len(b.faces)!=g:raise ValueError("A repaired seam or real fastener cavity was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.


def ea(a):
    return np.asarray([math.cos(a),math.sin(a),0.])

def xyz(p,z):
    return np.asarray([p[0],p[1],z])

def mechanics(M):
    def hit(n,p,d,l):return cast(M[n][1],p,d,l)
    def must(n,p,d,l):
        q=hit(n,p,d,l)
        if q is None:raise ValueError("Real surface probe missed "+n+" "+str(np.round(p,3)))
        return q
    bearing_clear=[];shaft_clear=[];sock_square=[];hex_open=[];ny=0
    for z,n in ((17.92,RACE),(28.71,LID)):
        for i in range(95):
            a=(i+.232)*math.tau/95.;d=ea(a);p=xyz(C,z)
            bearing_clear.append(float((must(n,p,d,18.)-must(GEAR,xyz(C+5.*d[:2],z),d,14.))@d))
    for zz in (18.12,21.23,25.41,28.31):
        for j in range(4):
            p=xyz(C,zz);d=ea(j*math.pi/2.)
            shaft_clear.append(float((must(GEAR,p,d,6.5)-must(AXLE,p,d,6.5))@d))
    for z in (21.71,24.2,28.67):
        for j in range(4):
            d=ea(j*math.pi/2.);p=xyz(S,z)
            q=must(NUTSOCK,p,d,8.1)
            sock_square.append(float((q-p)@d)-SQ)
    for z in (3.58,6.96,11.72):
        for j in range(6):
            d=ea(j*math.pi/3.);p=xyz(S,z)
            q=must(NUTSOCK,p,d,8.1);hex_open.append(float((q-p)@d))
    for i in range(29):
        p=xyz(S+2.16*ea((i+.33)*math.tau/29.)[:2],2.51)
        a=must(NUTSOCK,p,UP,18.5);b=must(NUTSOCK,p+29.21*UP,-UP,18.5)
        if not 15.088<a[2]<15.112 or not 19.299<b[2]<19.321:
            raise ValueError(f"True separated blind sockets are missing an end floor: {a[2],b[2]}")
        ny+=2
    for i in range(45):
        p=xyz(C+2.86*ea((i+.219)*math.tau/45.)[:2],15.92)
        if any(hit(n,p,UP,17.) is not None for n in (GEAR,CASE,LID,RACE)):
            raise ValueError("Square drive should pass cleanly through all hollow bearing surfaces")
    if min(bearing_clear)<.269 or max(bearing_clear)>.283:
        raise ValueError("Seated rotor journals lost positive diameter fit "+str((min(bearing_clear),max(bearing_clear))))
    if not (.209<min(shaft_clear)<=max(shaft_clear)<.216 and .209<min(sock_square)<=max(sock_square)<.216):
        raise ValueError("Actual square drive clearance changed")
    if not 4.975<min(hex_open)<=max(hex_open)<4.985:
        raise ValueError("External nut six real flats do not meet socket size")
    def rad_gear(a,z):
        d=ea(a);p=xyz(C+5.*d[:2],z)
        return float((must(GEAR,p,d,15.)-xyz(C,z))@d)
    for j in range(N):
        r=[rad_gear((j+f)*PITCH,23.84) for f in (0.,.51,.737)]
        if not 11.60<r[0]<11.63 or not 12.78<r[1]<13.10 or not 13.15<r[2]<13.21:
            raise ValueError("Any missing, rounded-off, or copied label-only tooth profile "+str(r))
    p=xyz(C,23.93)
    pin=float((must(PAWL,p,XAX,16.)-p)@XAX)
    back=float((must(PAWL,p+15.88*XAX,-XAX,2.)-p)@XAX)
    frontgap=pin-rad_gear(0.,23.93)
    A0=np.linspace(0.,1.,101)
    right=np.asarray([rad_gear(a*PITCH,23.93) for a in A0]);left=np.asarray([rad_gear(-a*PITCH,23.93) for a in A0])
    fwd=float(A0[np.where(right>=pin)[0][0]])
    reverse=float(A0[np.where(left>=pin)[0][0]])
    lift=float(right.max()-pin+.042)
    radial_room=float((must(CASE,p,XAX,19.)-p)@XAX)-back
    if not (.28<frontgap<.32 and .14<fwd<.21 and .09<reverse<.14 and 1.24<lift<1.37 and radial_room>lift+.17):
        raise ValueError(f"Lock-side/contact ramp geometry changed: {frontgap,fwd,reverse,lift,radial_room}")
    guides=[]
    for j,n in enumerate(RAILS):
        sign=2*j-1
        q=np.asarray([0.,float(sign),0.])
        for x in (14.01,14.23,14.59,14.74):
            for z in (21.99,23.47,24.99):
                p=xyz(C+(x,0.),z)
                delta=float((must(n,p,q,2.1)-must(PAWL,p,q,2.1))@q)
                guides.append(delta)
    if min(guides)<.077 or max(guides)>.15:
        raise ValueError(f"Actual pawl guide shoulders failed sliding clearance {min(guides),max(guides)}")
    step=np.diff(right)
    if not (.017<max(step)<.044 and min(step)<-.142):
        raise ValueError("Actual asymmetric ramp lost gradual/abrupt return geometry")
    return dict(actual_asymmetric_teeth=N,detachable_adapter_axial_shift_mm=SHIFT,
       empty_through_drive_rays=45,actual_radial_bearing_probes=len(bearing_clear),
       bearing_clearance_mm=[min(bearing_clear),max(bearing_clear)],
       shaft_flat_probes=len(shaft_clear),socket_drive_flat_probes=len(sock_square),
       socket_square_radial_clearance_mm=[min(sock_square),max(sock_square)],
       external_hex_probes=len(hex_open),opposed_cavity_floor_probes=ny,unperturbed_pawl_gap_mm=frontgap,
       two_fixed_pawl_contact_phases_as_fraction_of_one_tooth=[fwd,reverse],
       opposing_actual_pawl_guide_probes=len(guides),actual_pawl_guide_side_clearance_mm=[min(guides),max(guides)],
       profile_radial_lift_with_relief_mm=lift,pawl_max_unobstructed_radial_travel_mm=radial_room,
       demonstrated_scope="inert geometry only, no spring forces, torque or tool service simulation")

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("The housing, editable pawl mechanism and hollow socket must be present")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 173.6<E[0]<174.1 or not 58.16<E[1]<58.39 or not 29.35<E[2]<29.70:
        raise ValueError(f"Original wrench and companion socket extent changed: {E}")
    print("H490 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def tf(d,T,R=None):
    p,f,u=d;return (p if R is None else p@R.T)+np.asarray(T),f,u

LIFT=15.23
SOCKET_USE=np.asarray([CX-S[0],-S[1],POS-30.56+LIFT])
BLOCK_Z=3.54
def inert_nut():
    K=face_profile(4.798,6)
    return uv(loft([ring(z,K*k) for z,k in ((BLOCK_Z-.22,.92),(BLOCK_Z+.48,1.),
       (BLOCK_Z+4.60,1.),(BLOCK_Z+5.06,.93))]))

def board():
    T=np.arange(216)*math.tau/216.
    Y=np.sign(np.sin(T))*abs(np.sin(T))**.43
    X=np.sign(np.cos(T))*abs(np.cos(T))**.43
    return uv(loft([np.c_[CX+X*w,-.6+Y*h,np.full(len(T),z)] for z,w,h in (
      (-.04,22.38,21.13),(.17,22.98,21.54),(.48,23.39,21.89),(3.10,23.39,21.89),
      (3.35,22.95,21.42),(BLOCK_Z,22.65,21.10))]))

def lift(n,d,v):
    if n==LID:return tf(d,(-9.3,27.85,13.62)) if v=="mechanism" else d
    if n==AXLE and v=="mechanism":return tf(d,(7.1,13.7,17.91))
    return d

def context(n,d,v):
    if v=="mechanism":return lift(n,d,v)
    if v=="socket":
        if n in (NUTSOCK,LIP):
            R=np.asarray([[1.,0.,0.],[0.,-1.,0.],[0.,0.,-1.]])
            O=np.asarray([-34.1,-9.62,4.7])
            return tf(d,O-np.r_[S,30.56]@R.T,R)
        if n==AXLE:
            R=np.asarray([[0.,0.,1.],[0.,1.,0.],[-1.,0.,0.]])
            return tf(d,np.asarray([16.4,9.7,7.81])-np.asarray([CX,0.,20.7])@R.T,R)
        return tf(d,(-12.,50.1,0.))
    if v=="use":return tf(d,SOCKET_USE if n in (NUTSOCK,LIP) else (0.,0.,LIFT))
    return d

def resting_body(P):
    # A loose socket stands on its base. The handle touches the same plane at its exposed drive and grip.
    def rotation(a):
        c,s=math.cos(a),math.sin(a)
        return np.asarray([[c,0.,s],[0.,1.,0.],[-s,0.,c]])
    def low(n,R):return float(np.min(P[n][0]@R[2]))
    lo,hi=0.,.122
    for i in range(38):
        a=(lo+hi)*.5;R=rotation(a)
        if min(low(GRIP,R),low(FOOT,R))>low(AXLE,R):lo=a
        else:hi=a
    R=rotation((lo+hi)*.5)
    return R,(0.,0.,3.02-low(AXLE,R))

def stage_data(v,P):
    if v=="hero":
        R,T=resting_body(P)
        return {n:(d if n in (NUTSOCK,LIP) else tf(d,T,R),OWN[n]) for n,d in P.items()}
    Q={n:(context(n,d,v),OWN[n]) for n,d in P.items()}
    if v=="socket":
        Q={n:Q[n] for n in (NUTSOCK,LIP,AXLE)}
        # Also inspect an original socket in its upturned external hex orientation.
        for n in (NUTSOCK,LIP):
            Q["Drive-facing companion "+n]=(tf(P[n],(-.9,10.53,1.71)),OWN[n])
    if v=="use":
        Q["Photo only sunk fixed hex head"]=(inert_nut(),"FMetal")
        Q["Photo only oiled maple witness block"]=(board(),"FWood")
    return Q

VIEWS={
    "hero":((.087,-.311,.279),(.008,-.009,.018),.270,4,5),
    "mechanism":((-.186,-.105,.323),(-.050,.004,.029),.126,4,5),
    "socket":((-.074,-.159,.288),(-.009,-.008,.020),.112,4,5),
    "use":((.051,-.249,.162),(.005,-.006,.023),.272,4,5)
}

def stage(s,v):
    Q={m:s.objects[n].data.materials[0] for n,m in OWN.items()}
    if v=="use":
        Q["FWood"]=solid("Photo only toasted maple",(.362,.207,.122),.647)
        Q["FMetal"]=solid("Photo only matte bronze nut witness",(.470,.259,.106),.493,.54)
    for n in OWN:s.objects[n].hide_render=True
    for n,(d,m) in stage_data(v,parts()).items():mesh("Photo only "+n,d,Q[m])

def lights(s,v):
    L=(
      ((-.384,-.277,.358),44.9,.260,.315,(1.,.889,.761),(-.032,-.013,.024)),
      ((.322,-.145,.287),26.8,.212,.291,(.832,.909,1.),(.007,-.009,.020)),
      ((.046,.273,.337),48.6,.265,.338,(1.,.924,.755),(-.018,.004,.026)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.139,.158,.152,1.);B["Strength"].default_value=.285
    s.view_settings.exposure=-.326
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.189,.225,.202,1.)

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
