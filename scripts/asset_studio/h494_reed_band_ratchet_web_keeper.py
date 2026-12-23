"""H494 / Reed Band, original hookless hand-ratcheting web keeper for storage-box staging.
Two visible asymmetric tooth wheels, separate parked and lever pawls, genuinely split mandrel, and continuous woven face.
Reference type only: https://ancracargo.com/1-in-13-ft-endless-ratchet-tie-down-clamshell
Inert prop geometry, not load-rated hardware, instructions, fit certification, material strength or retention/performance advice.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|teeth|slot|bundle [width] [samples]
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

ASSET="H494"
CX=-12.73
CZ=24.38
KX=-64.42
KZ=13.91
BW=12.35
BAND_T=.956
JAW=1.380
RCOUNT=24
TP=math.tau/RCOUNT
NEUTRAL=2.*TP
OPEN=4.*TP
A=np.arange(288)*math.tau/288.
D=np.c_[np.cos(A),np.sin(A)]
UP=np.asarray([0.,0.,1.])
DY=np.asarray([0.,1.,0.])
DX=np.asarray([1.,0.,0.])
SAGE="Warm ash-sage brushed enamel"
IRON="Pewter softened bead-blast"
RUBY="Faded soft terracotta tactile grip"
WEB="Autumn clay counted woven webbing"
BRONZE="Warm aged brass axle caps"
CASE=("01 Near fixed bore cheek","02 Far fixed bore cheek")
AXSUP=("03 Near sewn-end anchor eye","04 Far sewn-end anchor eye")
GEAR=("05 Near true asymmetric tooth wheel","06 Far true asymmetric tooth wheel")
NECK=("07 Near concentric mandrel bearing","08 Far concentric mandrel bearing")
D_SPLIT=("09 Lower D-section mandrel","10 Upper D-section mandrel")
LVR=("11 Near pivoted lever cheek","12 Far pivoted lever cheek")
FIX_DOG=("13 Near static ratchet dog","14 Far static ratchet dog")
DRV_DOG=("15 Near lever-pawl tip","16 Far lever-pawl tip")
HANDLE="17 Soft rounded transverse warm lever grip"
FIX_BAR="18 Real fixed transverse pawl bar"
DRV_BAR="19 Upper release paddle and crossbar"
ANCHOR="20 Fixed crossbar under the sewn return"
BAND="21 Full continuous woven terracotta web"
STITCHES=("22 Near raised lockstitch across the genuine layered return","23 Far raised lockstitch across the genuine layered return")
OWN={**dict.fromkeys(CASE,SAGE),**dict.fromkeys(AXSUP,SAGE),**dict.fromkeys(GEAR,IRON),
     **dict.fromkeys(NECK,BRONZE),**dict.fromkeys(D_SPLIT,IRON),**dict.fromkeys(LVR,SAGE),
     **dict.fromkeys(FIX_DOG,BRONZE),**dict.fromkeys(DRV_DOG,BRONZE),HANDLE:RUBY,
     FIX_BAR:BRONZE,DRV_BAR:BRONZE,ANCHOR:IRON,BAND:WEB,**dict.fromkeys(STITCHES,RUBY)}
RINGS={*CASE,*AXSUP,*GEAR,*LVR}
LEVER={*LVR,*DRV_DOG,HANDLE,DRV_BAR}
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


def uv(d,k=0):
    P,F,U=d;p=P[np.asarray(F,int)]
    s=.5+(p[:,:,0]+.49*p[:,:,1]-12.)/188.
    t=.5+(p[:,:,2]+.29*p[:,:,1]-28.)/104.
    if k:s=.5+(p[:,:,1]+.23*p[:,:,0])/93.;t=.5+(p[:,:,2]-.313*p[:,:,0]-22.)/81.
    return P,F,np.stack((s,t),axis=-1).reshape(-1,2)

def side(i):
    return -1 if i==0 else 1

def yc(y,r,center=(CX,CZ)):
    a=np.asarray(r);d=D*(a if a.ndim==0 else a[:,None])
    return np.c_[d[:,0]+center[0],np.full(len(d),y),d[:,1]+center[1]]

def body_profile(A0,r):
    A0=np.asarray(A0)
    return np.interp((A-r)%math.tau,np.r_[np.arange(len(A0))*math.tau/len(A0),math.tau],np.r_[A0,A0[0]])

def base(i):
    s=side(i)
    a=body_profile((17.3,16.8,16.37,15.33,15.54,17.19,18.57,20.82,25.54,
        43.29,53.86,34.38,24.60,19.7,18.87,17.18,17.07,17.39),.13)
    Q=((14.25,a-.42),(14.42,a-.18),(14.74,a),(16.02,a),(16.41,a-.18),(16.63,a-.49),
       (16.63,8.31),(16.41,7.95),(14.5,7.95),(14.25,8.31))
    return uv(loft([yc(s*y,r) for y,r in Q],True))

def anchor_cheek(i):
    s=side(i)
    a=body_profile((8.74,9.08,8.09,7.07,6.70,7.91,8.48,8.89,8.94,8.74,8.68,8.52),.19)
    Q=((14.22,a-.42),(14.48,a),(16.08,a),(16.41,a-.18),(16.55,a-.43),
       (16.55,5.02),(16.30,4.85),(14.51,4.85),(14.22,5.04))
    return uv(loft([yc(s*y,r,(KX,KZ)) for y,r in Q],True))

def tooth(a):
    return np.interp((a/TP+.102)%1.,
       [0.,.151,.411,.689,.814,.889,.934,.97,1.],
       [11.62,11.62,12.21,13.22,13.47,13.40,12.92,12.16,11.62])

def gear(i):
    s=side(i);a=np.arange(720)*math.tau/720.;r=tooth(a);D2=np.c_[np.cos(a),np.sin(a)]
    Q=((16.94,r-.27),(17.19,r),(18.98,r),(19.24,r-.27),(19.24,7.93),(19.02,7.79),
       (17.19,7.79),(16.94,7.92))
    L=[]
    for y,r in Q:
        d=D2*(r if np.ndim(r)==0 else r[:,None])
        L.append(np.c_[CX+d[:,0],np.full(len(d),s*y),CZ+d[:,1]])
    return uv(loft(L,True))

def collar(i):
    s=side(i)
    P=((13.43,6.25),(13.64,6.85),(13.88,7.42),(14.39,7.62),(20.01,7.62),(22.17,7.63),
       (22.36,7.78),(22.57,8.34),(23.22,8.48),(23.91,8.21),(24.14,7.61),(24.32,6.51))
    return uv(loft([yc(s*y,r) for y,r in P]))

def split(i):
    Q=[]
    a=np.linspace(0.,1.,128,endpoint=True)
    for y,r,h in ((-16.35,6.40,1.38),(-15.59,6.53,1.38),(-13.86,6.56,1.38),(-12.82,6.53,1.38),
      (12.82,6.53,1.38),(13.86,6.56,1.38),(15.59,6.53,1.38),(16.35,6.40,1.38)):
        t=math.asin(h/r);b=t+a*(math.pi-2.*t)
        Q.append(np.c_[CX+r*np.cos(b),np.full(len(b),y),CZ+side(i)*r*np.sin(b)])
    return uv(loft(Q))

def lever_cheek(i):
    s=side(i)
    a=body_profile((57.09,34.58,22.13,16.57,14.57,14.58,13.47,12.87,12.44,
      12.33,12.59,13.84,14.73,15.38,16.56,26.42,45.85,58.1),.211)
    Q=((19.69,a-.40),(19.91,a-.14),(20.14,a),(21.94,a),(22.13,a-.16),(22.34,a-.49),
       (22.34,8.21),(22.11,7.96),(19.90,7.96),(19.69,8.24))
    return uv(loft([yc(s*y,r) for y,r in Q],True))

def sections(Q,Y,S):
    Q=np.asarray(Q);c=Q.mean(0);v=c+S*(Q-c)
    return np.c_[CX+v[:,0],np.full(len(v),Y),CZ+v[:,1]]

def dog(i,j):
    s=side(i)
    Q=np.asarray(((11.906,-.081),(11.906,.109),(12.26,.345),(13.88,.542),
       (15.40,.759),(16.83,.784),(17.15,.432),(17.22,-.35),(16.87,-.79),
       (15.47,-.91),(13.43,-.623),(12.34,-.321)))
    if j==0:Q=Q@(-np.eye(2))
    return uv(loft([sections(Q,s*y,r) for y,r in ((16.89,.94),(17.08,1.),(19.02,1.),(19.23,.94))]))

def cross(i):
    x=CX + (-16.35 if i==0 else 16.35)
    z=CZ + (-.269 if i==0 else .73)
    Q=[]
    for y,r in ((-17.94,1.37),(-17.29,1.76),(-15.93,1.65),(-4.83,1.63),
       (-3.59,2.42),(-2.69,2.94),(2.69,2.94),(3.59,2.42),(4.83,1.63),
       (15.93,1.65),(17.29,1.76),(17.94,1.37)):
        add=5.9*np.clip((17.11-abs(y))/4.3,0.,1.) if i==0 else 0.
        Q.append(yc(y,r,(x,z+add)))
    return uv(loft(Q),1)

def anchor():
    Q=((14.72,4.56),(15.94,4.56),(16.29,4.83),(16.77,5.04),(17.26,4.86),(17.64,4.35))
    P=[(-y,r) for y,r in Q[::-1]]+list(Q)
    return uv(loft([yc(y,r,(KX,KZ)) for y,r in P]))

def grip():
    P=((-23.89,6.00,5.1),(-23.52,7.31,5.88),(-22.41,8.33,6.47),(-19.83,8.68,6.71),
       (-12.13,8.93,6.96),(-5.21,9.49,7.28),(1.03,9.64,7.34),(7.48,9.42,7.16),
       (12.98,8.86,6.99),(20.13,8.65,6.73),(22.45,8.15,6.46),(23.64,7.21,5.87),(23.99,6.19,5.1))
    R=np.sign(D)*abs(D)**.75
    Q=[np.c_[CX+51.58+R[:,0]*x,np.full(len(D),y),CZ+1.41+R[:,1]*z] for y,x,z in P]
    return uv(loft(Q),1)

def line(a,b,n):
    return np.linspace(a,b,n,endpoint=False)

def cubic(A,B,C,D,n=60):
    a,b,c,d=map(np.asarray,(A,B,C,D));t=np.linspace(0.,1.,n,endpoint=False)[:,None];u=1.-t
    return u**3*a+3.*u*u*t*b+3.*u*t*t*c+t**3*d

def strap_path(mode):
    r=5.23
    p=np.asarray([KX,KZ-r]);t=np.linspace(-math.pi/2.,math.pi/2.,70,endpoint=False)
    lay=KZ+r
    rt=lay-BAND_T-.041
    first=np.concatenate([line((-94.41,rt),(-84.19,rt),38),
        cubic((-84.19,rt),(-80.27,rt),(-77.19,p[1]),(-72.30,p[1]),44),
        line((-72.30,p[1]),p,29)])
    loop=np.c_[KX+r*np.cos(t),KZ+r*np.sin(t)]
    a=(KX,lay);b=(-94.84,lay)
    if mode=="bundle":
        P=[line(a,b,82),cubic(b,(-98.21,lay),(-102.87,13.11),(-104.09,5.21)),
          cubic((-104.09,5.21),(-111.38,-1.921),(-110.27,-11.52),(-110.27,-22.17)),
          cubic((-110.27,-22.17),(-110.27,-37.37),(-108.32,-44.87),(-90.94,-44.87)),
          line((-90.94,-44.87),(90.45,-44.87),152),
          cubic((90.45,-44.87),(103.41,-44.87),(109.58,-39.93),(109.58,-26.05)),
          line((109.58,-26.05),(109.58,-6.02),30),
          cubic((109.58,-6.02),(109.58,14.21),(94.48,CZ),(77.74,CZ)),
          line((77.74,CZ),(-54.27,CZ),147),
          cubic((-54.27,CZ),(-66.63,CZ),(-74.21,26.73),(-85.37,31.62)),
          np.asarray([[-85.37,31.62]])]
    else:
        P=[line(a,b,82),cubic(b,(-103.52,lay),(-114.41,19.02),(-126.43,21.73)),
          cubic((-126.43,21.73),(-153.81,25.21),(-170.87,37.37),(-165.77,51.51)),
          cubic((-165.77,51.51),(-160.92,65.10),(-146.17,74.23),(-124.18,71.36)),
          cubic((-124.18,71.36),(-99.57,68.08),(-81.52,44.31),(-64.53,33.22)),
          cubic((-64.53,33.22),(-52.89,25.62),(-48.29,CZ),(-41.15,CZ)),
          line((-41.15,CZ),(60.23,CZ),113),
          cubic((60.23,CZ),(69.97,CZ),(77.02,22.79),(89.86,18.56)),
          np.asarray([[89.86,18.56]])]
    return np.concatenate([first,loop,*P],axis=0)

def web_section():
    Q=[]
    r=.237;a=np.linspace(0.,math.pi/2.,7)
    for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=a+i*math.pi/2.
        Q.extend(np.c_[sx*(BW-r)+r*np.cos(t),sy*(BAND_T/2.-r)+r*np.sin(t)])
    return np.asarray(Q)

def ribbon(mode="hero"):
    P=strap_path(mode);C=web_section()
    T=np.empty_like(P);T[1:-1]=P[2:]-P[:-2];T[0]=P[1]-P[0];T[-1]=P[-1]-P[-2]
    T/=np.linalg.norm(T,axis=1,keepdims=True);N=np.c_[-T[:,1],T[:,0]]
    A=[];seen={}
    lengths=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    for i,(p,n) in enumerate(zip(P,N)):
        E=p+C[:,1,None]*n
        v=np.c_[E[:,0],C[:,0],E[:,1]]
        for q in v:seen[tuple(round(float(x),8) for x in q)]=lengths[i]/37.3
        A.append(v)
    for i in (0,-1):seen[tuple(round(float(x),8) for x in np.mean(A[i],axis=0))]=lengths[i]/37.3
    p,f,u=loft(A);m=p[np.asarray(f)]
    S=np.asarray([seen[tuple(x)] for x in m.reshape(-1,3)]).reshape(-1,3)
    V=.5+m[:,:,1]/(2.*BW)
    return p,f,np.stack((S,V),axis=-1).reshape(-1,2)

def lockstitch(i):
    t=np.linspace(-1.,1.,212)
    plunge=np.clip((np.cos(8.5*math.pi*t)-.59)/.41,0.,1.)**1.6
    G=np.c_[-91.94+2.17*i+.51*np.sin(6.5*math.pi*t),9.19*t,
        KZ+5.23+.468-1.59*plunge]
    R=[]
    aa=np.arange(16)*math.tau/16.
    for x,y,z in G:
        R.append(np.c_[x+.141*np.cos(aa),np.full(len(aa),y),z+.141*np.sin(aa)])
    return uv(loft(R))

def rotation(a):
    c,s=math.cos(a),math.sin(a)
    return np.asarray([[c,0.,-s],[0.,1.,0.],[s,0.,c]])

def tr(q,o,v=None):
    p,f,u=q
    if v is None:return p+np.asarray(o),f,u
    return (p-np.asarray(o))@v.T+np.asarray(o),f,u

def parts():
    V={**{n:base(i) for i,n in enumerate(CASE)},**{n:anchor_cheek(i) for i,n in enumerate(AXSUP)},
       **{n:gear(i) for i,n in enumerate(GEAR)},**{n:collar(i) for i,n in enumerate(NECK)},
       **{n:split(i) for i,n in enumerate(D_SPLIT)},**{n:lever_cheek(i) for i,n in enumerate(LVR)},
       **{n:dog(i,0) for i,n in enumerate(FIX_DOG)},**{n:dog(i,1) for i,n in enumerate(DRV_DOG)},
       HANDLE:grip(),FIX_BAR:cross(0),DRV_BAR:cross(1),ANCHOR:anchor(),BAND:ribbon(),
       **{n:lockstitch(i) for i,n in enumerate(STITCHES)}}
    return {n:tr(d,(CX,0.,CZ),rotation(NEUTRAL)) if n in LEVER else d for n,d in V.items()}

def material_set(out):
    rng=np.random.default_rng(494138);t=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(t,t);a=lattice(rng,19);b=lattice(rng,81);c=lattice(rng,249);d=lattice(rng,672)
    warp=np.cos(math.tau*(84.*V+.13*np.sin(math.tau*55.*U)+.05*c))
    weft=np.cos(math.tau*(55.*U+.11*np.sin(math.tau*84.*V)+.05*d))
    stitch=abs(V-.5)
    sel=np.clip(np.maximum(.028-abs(stitch-.381),.012-abs(stitch-.448))*240.,0.,1.)
    brushed=np.cos(math.tau*(129.*V+.63*a+.16*b))
    M={}
    for n,col,r,f,h,metal in (
       (WEB,(.448,.194,.105),.742,.068*a+.053*c+.058*d+.071*warp+.056*weft,
        .016*warp+.014*weft+.0081*d+.0073*warp*weft,.009),
       (SAGE,(.213,.302,.255),.561,.054*a+.046*b+.072*c+.044*d,.0094*c+.0099*d,.13),
       (IRON,(.306,.289,.240),.483,.056*a+.045*b+.062*brushed+.046*d,.0054*brushed+.0078*d,.677)):
        K=np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None]
        if n==WEB:
            K=K*(1.-.82*sel[...,None])+np.asarray([.653,.417,.236],np.float32)*.84*sel[...,None]
        m=material(out,n,K,r+.033*a+.042*c,h,423.)
        m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=metal;M[n]=m
    M[BRONZE]=solid(BRONZE,(.465,.316,.170),.492,.668)
    M[RUBY]=solid(RUBY,(.415,.186,.133),.663,.039)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Reed Band authored finish").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Hook-free storage-box bundle keeper. Case and alternate lever geometry are photo only."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (WEB,SAGE,IRON):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=0 if o.name in RINGS else 2
    if len(b.verts)-len(b.edges)+len(b.faces)!=g:raise ValueError("A repaired seam or real fastener cavity was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.






def xyz(x,y,z):
    return np.asarray([x,y,z])

def origin(y):
    return xyz(CX,y,CZ)

def rad(a):
    return xyz(math.cos(a),0.,math.sin(a))

def mechanics(M):
    def hit(n,p,d,l):return cast(M[n][1],p,d,l)
    def must(n,p,d,l):
        p=np.asarray(p,float);d=np.asarray(d,float)
        q=hit(n,p,d,l)
        if q is None:raise ValueError("Actual ray missed "+n+" at "+str(np.round(p,4)))
        return q
    split=[];web=[];base=[];anchor=[];flange=[];teeth=[];phase=[]
    fold=[]
    for x in (-92.86,-90.31,-88.76,-85.19):
        for y in np.linspace(-9.99,9.99,17):
            p=xyz(x,y,KZ+3.5)
            S=[]
            for j in range(4):
                p=must(BAND,p,UP,5.2)
                S.append(p[2]);p=p+.003*UP
            fold.append(S[2]-S[1])
            if not .950<S[1]-S[0]<.962 or not .950<S[3]-S[2]<.962:
                raise ValueError("Two continuous sewn return layers did not survive geometry")
    if not .037<min(fold)<=max(fold)<.045:
        raise ValueError(f"Actual two unmerged layers of the folded return changed: {min(fold),max(fold)}")
    for y in np.linspace(-12.12,12.12,61):
        for x in (CX-4.4,CX-.21,CX+4.29):
            p=xyz(x,y,CZ)
            a=must(D_SPLIT[0],p,-UP,4.)
            b=must(D_SPLIT[1],p,UP,4.)
            split.append(float(b[2]-a[2]))
            a=must(BAND,p+UP*1.12,-UP,2.)
            b=must(BAND,p-UP*1.12,UP,2.)
            web.append(float(a[2]-b[2]))
        for z in (CZ-1.09,CZ-.31,CZ+.84):
            p=xyz(CX-8.61,y,z)
            if any(hit(n,p,DX,17.23) is not None for n in D_SPLIT):
                raise ValueError("Real slotted mandrel cannot pass its continuous strip")
    for i,s in enumerate((-1.,1.)):
        for y,n in ((15.77*s,CASE[i]),(20.96*s,LVR[i])):
            p=origin(y)
            for j in range(73):
                a=(j+.213)*math.tau/73.;d=rad(a)
                base.append(float((must(n,p,d,10.)-must(NECK[i],p,d,10.))@d))
        p=origin(18.03*s)
        for j in range(65):
            a=(j+.409)*math.tau/65.;d=rad(a)
            flange.append(float((must(GEAR[i],p,d,9.)-must(NECK[i],p,d,9.))@d))
        for j in range(69):
            a=(j+.313)*math.tau/69.;d=rad(a)
            P=xyz(KX,15.21*s,KZ)
            anchor.append(float((must(AXSUP[i],P,d,6.2)-must(ANCHOR,P,d,6.2))@d))
        def rd(a):
            d=rad(a)
            return float((must(GEAR[i],p+d*9.31,d,8.1)-p)@d)
        for j in range(RCOUNT):
            r=[rd((j+f)*TP) for f in (.0,.41,.722)]
            if not (11.612<r[0]<11.628 and 12.565<r[1]<12.589 and 13.408<r[2]<13.483):
                raise ValueError(f"Missing actual asymmetric tooth faces: {i,j,r}")
            teeth.append(1)
        for a,n in ((math.pi,FIX_DOG[i]),(NEUTRAL,DRV_DOG[i])):
            d=rad(a)
            rr=float((must(n,p,d,17.4)-p)@d)
            dis=rr-rd(a)
            if not .267<dis<.306:raise ValueError("Actual parked/lever pawl missing tooth root clearance")
            F=np.linspace(0.,1.,121)
            left=np.asarray([rd(a-j*TP) for j in F]);right=np.asarray([rd(a+j*TP) for j in F])
            L, R=float(F[np.where(left>=rr)[0][0]]),float(F[np.where(right>=rr)[0][0]])
            if not (.093<L<.145 and .156<R<.222 and min(np.diff(right))<-.145):
                raise ValueError(f"Actual steep flank and tread return not distinct: {L,R}")
            phase.append([L,R,dis])
    if not 2.754<min(split)<=max(split)<2.766 or not .950<min(web)<=max(web)<.962:
        raise ValueError("The actual through-slot or independent woven strip thickness changed")
    if not .317<min(base)<=max(base)<.349 or not .164<min(flange)<=max(flange)<.181 or not .284<min(anchor)<=max(anchor)<.298:
        raise ValueError(f"Actual split reel and anchor bearing fits changed {min(base),max(base),min(flange),max(flange),min(anchor),max(anchor)}")
    return dict(slit_empty_horizontal_rays=183,actual_slot_wall_probes=len(split),slot_height_mm=[min(split),max(split)],
       true_woven_strip_probes=len(web),woven_thickness_mm=[min(web),max(web)],true_mandrel_journal_rays=len(base),
       journal_clearance_mm=[min(base),max(base)],actual_reel_end_clearance_rays=len(flange),real_visible_teeth=len(teeth),
       sewn_return_anchor_probes=len(anchor),double_return_layer_slices=len(fold),
       sewn_return_layer_clearance_mm=[min(fold),max(fold)],four_parked_and_drive_pawl_contact_phases=phase,
       external_load_or_dynamic_retention_simulated=False)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("The hookless webbing and separate pawls and axle pieces are required")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 255.0<E[0]<260.0 or not 48.56<E[1]<48.71 or not 74.01<E[2]<77.43:
        raise ValueError(f"Overall authored tie band dimensions changed: {E}")
    print("H494 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def box(x,y,Q):
    R=[]
    for z,w,h,r in Q:
        T=[]
        for k,(i,j) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            a=k*math.pi/2.+np.linspace(0.,math.pi/2.,31)
            T.extend(np.c_[i*(w-r)+r*np.cos(a)+x,j*(h-r)+r*np.sin(a)+y])
        R.append(np.c_[np.asarray(T),np.full(len(T),z)])
    return uv(loft(R))

def fixture():
    return box(.021,0.,((-42.54,99.07,37.43,6.6),(-41.98,101.28,38.86,6.95),
      (-40.67,103.39,40.33,7.25),(-23.79,103.55,40.53,7.45),(-21.91,102.79,39.81,7.18),
      (-21.09,101.93,38.98,6.91)))

def cover():
    return box(0.,0.,((-20.67,101.95,39.06,6.88),(-19.95,103.27,39.95,7.15),
       (-18.72,103.60,40.47,7.71),(-6.97,103.63,40.52,7.76),(-5.26,102.68,39.83,7.36),
       (-4.79,100.94,38.59,6.98)))

def stage_data(v,P):
    angle=OPEN if v=="teeth" else 5.*TP if v=="slot" else NEUTRAL
    Q={}
    for n,d in P.items():
        if v=="slot" and n in (BAND,*STITCHES):continue
        if n in LEVER:d=tr(d,(CX,0.,CZ),rotation(angle-NEUTRAL))
        if n==BAND and v=="bundle":d=ribbon("bundle")
        Q[n]=(d,OWN[n])
    if v=="bundle":
        Q["Photo only warm paper archive box lid"]=(cover(),"LidPaper")
        Q["Photo only warm paper archive container"]=(fixture(),"BoxPaper")
    zz=min(q[0][:,2].min() for q,k in Q.values())
    return {n:(tr(q,(0.,0.,.023-zz)),k) for n,(q,k) in Q.items()}

VIEWS={
    "hero":((.011,-.323,.321),(-.037,-.005,.035),.366,4,5),
    "teeth":((.131,-.202,.173),(-.003,-.004,.034),.197,4,5),
    "slot":((.167,-.115,.114),(-.034,-.002,.032),.168,4,5),
    "bundle":((.151,-.356,.271),(.001,-.002,.042),.335,4,5)
}

def stage(s,v):
    Q={m:s.objects[n].data.materials[0] for n,m in OWN.items()}
    if v=="bundle":
        Q["LidPaper"]=solid("Photo only light oat rigid box lid",(.479,.365,.241),.776)
        Q["BoxPaper"]=solid("Photo only wheaten-gray box lower shell",(.379,.291,.193),.778)
    for n in OWN:s.objects[n].hide_render=True
    for n,(d,m) in stage_data(v,parts()).items():mesh("Photo only "+n,d,Q[m])

def lights(s,v):
    L=(
      ((-.350,-.294,.352),48.7,.279,.352,(1.,.898,.764),(-.034,-.019,.035)),
      ((.341,-.179,.300),25.6,.223,.287,(.885,.939,1.),(.009,-.013,.038)),
      ((.043,.272,.345),42.6,.275,.383,(1.,.932,.754),(-.017,.003,.044)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.141,.159,.147,1.);B["Strength"].default_value=.292
    s.view_settings.exposure=-.321
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.184,.191,.175,1.)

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
