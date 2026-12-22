"""H457 / Juniper Reach, original clip-on pencil lengthener for a short graphite stub.
A captive moving collar visibly closes a real three-slot spring collet against a removable pencil stub.
Reference for category use, not copied: https://www.derwentart.com/en-gb/p/2300124/collections/accessories/drawing-aids/pencil-extenders
https://www.jacksonsart.com/en-us/jackson-s-plastic-pencil-extender
Geometric rehearsal only; no spring strength, grip force, wear or manufacture claim.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|release|use|nose [width] [samples]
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

ASSET="H457"
BAR="01 Juniper-pigmented axial handle with blind heel socket"
HEEL="02 Warm ash blind-seated heel plug"
COLLET="03 One-piece spring ferrule with three real open collet slots"
SLIDE="04 Captive bronze axial draw-collar with recessed flutes"
STOP="05 Fixed resilient short pencil backstop"
ACCENT="06 Thin matte heel indexing band"
F_COAT="Warm deep juniper green satin finish"
F_WOOD="Natural honed honey ash"
F_COL="Muted warm pale steel drawn ferrule"
F_SLIDE="Soft bronze satin sleeve"
F_STOP="Soft smoky brown heel seat"
F_LINE="Brown buff linen index"
OWN={BAR:F_COAT,HEEL:F_WOOD,COLLET:F_COL,SLIDE:F_SLIDE,STOP:F_STOP,ACCENT:F_LINE}
Z0=6.675
NA=120
ANG=np.arange(NA)*math.tau/NA
AR=np.c_[np.cos(ANG),np.sin(ANG)]
DRIVE=7.05
HROOT=8.15
RHEX=3.985
GAUGE_AT=6.868
SX=((-4.84,5.37),(-4.74,5.56),(-4.25,5.69),(-2.14,5.69),(-.68,5.55),(.81,5.49),
      (2.86,5.48),(3.34,5.37),(3.54,5.14),(3.72,4.99),(4.13,4.98),(6.25,4.98),(7.25,4.988),
      (8.15,4.999),(8.95,5.035),(9.72,5.082),(10.52,5.137),(11.35,5.204),
      (12.10,5.253),(12.95,5.310),(13.80,5.367),(14.62,5.426),(15.32,5.477),
      (16.03,5.517),(16.71,5.546),(17.22,5.556),(17.78,5.554),(18.33,5.674),
      (18.68,6.008),(18.90,5.777))
IX=((-4.84,5.135),(-4.75,5.105),(-4.10,5.094),(-2.14,5.094),(-.10,5.096),(.21,5.045),
      (1.11,4.923),(2.86,4.583),(3.54,4.255),(3.72,4.212),(4.13,4.184),(6.25,4.190),(7.25,4.376),
      (8.15,4.398),(8.95,4.414),(9.72,4.426),(10.52,4.426),(11.35,4.421),
      (12.10,4.390),(12.95,4.37),(13.80,4.36),(14.62,4.34),(15.32,4.332),
      (16.03,4.331),(16.71,4.338),(17.22,4.340),(17.78,4.355),(18.33,4.382),
      (18.68,4.429),(18.90,4.533))
SO=((3.86,6.202),(3.98,6.365),(4.21,6.516),(4.53,6.575),(4.96,6.596),(5.45,6.600),
    (6.32,6.606),(7.37,6.609),(8.43,6.610),(9.17,6.609),(9.48,6.608),
    (10.20,6.579),(10.54,6.518),(10.74,6.401),(10.87,6.195))
SI=((3.86,5.313),(4.22,5.255),(5.19,5.235),(7.13,5.225),(8.19,5.217),
    (9.30,5.213),(10.19,5.228),(10.58,5.373),(10.87,5.420))
BO=((-94.21,5.331),(-94.06,5.485),(-93.78,5.594),(-91.67,5.731),(-86.96,5.896),
    (-82.4,5.996),(-77.32,6.003),(-71.81,5.956),(-65.78,5.916),(-59.1,5.919),
    (-53.80,5.941),(-48.42,5.957),(-43.09,5.973),(-35.54,5.959),(-28.51,5.877),
    (-21.0,5.750),(-14.63,5.630),(-10.33,5.564),(-7.28,5.563),(-5.31,5.558),
    (-4.99,5.498),(-4.96,5.161),(-4.70,4.987),(-4.05,4.979),(-2.12,4.971),(-.19,4.950),(.05,4.82))
BI=((-94.21,3.933),(-94.02,3.866),(-93.57,3.820),(-91.7,3.803),(-88.7,3.762),(-85.8,3.728),(-84.42,3.708),(-84.29,2.92))
HE=((-100.39,2.71),(-100.27,3.464),(-99.99,4.135),(-99.52,4.658),(-98.81,5.019),(-97.88,5.287),
    (-97.26,5.362),(-96.89,5.272),(-95.94,5.282),(-95.56,5.384),(-94.79,5.402),
    (-94.52,5.387),(-94.35,5.300),(-94.335,3.718),(-94.07,3.676),(-93.50,3.664),
    (-90.8,3.633),(-87.4,3.594),(-85.45,3.555),(-84.64,3.391))
HEMR=((-96.81,5.303),(-96.75,5.355),(-96.07,5.357),(-96.00,5.316),(-96.04,5.271),(-96.76,5.263))
BACK=((6.400,4.105),(6.469,4.157),(6.561,4.198),(6.682,4.222),(6.781,4.226),(6.802,4.108))

def flex(x):
    return np.clip((np.asarray(x)-HROOT)/(18.90-HROOT),0.,1.)**.85

def radius_profile(P,x):
    a=np.asarray(P);return np.interp(x,a[:,0],a[:,1])

def draw_amount(dt):
    L=max(SI[0][0]+dt,HROOT+.01);H=min(SI[-1][0]+dt,SX[-1][0])
    if H<=L:return 0.
    X=np.linspace(L,H,676)
    E=(radius_profile(SX,X)-radius_profile(SI,X-dt))/flex(X)
    return float(max(0.,float(E.max())+.0031))

CLOSED=draw_amount(DRIVE)

def hexr(a):
    s=(a+math.pi/6.)%(math.pi/3.)-math.pi/6.
    return RHEX*math.cos(math.pi/6.)/np.cos(s)

class Stitch:
    def __init__(self,uv="disk"):
        self.P=[];self.F=[];self.U=[];self.I={};self.uv=uv
    def face(self,*pp):
        ix=[]
        for p in pp:
            x,y,z=q=tuple(round(float(v),8) for v in p)
            if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
            ix.append(self.I[q])
            if self.uv=="axial":u,v=(math.atan2(z-Z0,y)/math.tau)%1.,(x+101.)/142.
            else:u,v=.5+x/125.,.5+y/110.
            self.U.append([u,v])
        if self.uv=="axial":
            uv=self.U[-len(pp):]
            if max(a[0] for a in uv)-min(a[0] for a in uv)>.5:
                for a in uv:
                    if a[0]<.5:a[0]+=1.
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


def axial(x,r):
    q=AR*np.broadcast_to(r,len(ANG))[:,None]
    return np.c_[np.full(len(q),x),q+[0.,Z0]]

def spin(P,ring=False,flutes=False):
    V=Stitch("axial");Q=[]
    for x,r in P:
        if flutes and r>6.14:
            strength=np.interp(x,[4.48,5.07,9.68,10.30],[0.,1.,1.,0.],left=0.,right=0.)
            wave=(.5+.5*np.cos(ANG*20.))**4
            Q.append(axial(x,r-.196*strength*wave))
        else:Q.append(axial(x,r))
    for a,b in zip(Q[:-1],Q[1:]):V.join(a,b)
    if ring:V.join(Q[-1],Q[0])
    else:V.cap(Q[0]);V.cap(Q[-1])
    return V.data()

def ferrule(dt):
    d=draw_amount(dt);D=Stitch("axial")
    A=[];B=[]
    for x,o in SX:
        i=float(radius_profile(IX,x))
        k=float(flex(x))
        m=np.interp(x,(10.52,11.35,12.10,12.95,13.80,14.62,15.32,17.78,18.33,18.68,18.90),
           (0.,.10,.25,.45,.63,.84,1.,1.,1.,1.,1.))
        tip=np.interp(x,(17.78,18.33,18.68,18.90),(0.,.018,.061,.120),left=0.)
        # Relief between broad hex bearing faces is real; the unlocked lips sit farther out.
        contact=hexr(ANG)+.013+.004*np.cos(ANG*3.)+tip+CLOSED*k
        A.append(axial(x,o-d*k));B.append(axial(x,(1.-m)*i+m*contact-d*k))
    root=next(j for j,(x,_) in enumerate(SX) if x==HROOT)
    def edge(i):return 1<=i%(NA//3)<NA//3-1
    def quad(a,b,c,d):D.face(a,b,c);D.face(a,c,d)
    for j in range(len(A)-1):
      for i in range(NA):
        if j>=root and not edge(i):continue
        k=(i+1)%NA;quad(A[j][i],A[j][k],A[j+1][k],A[j+1][i]);quad(B[j][i],B[j][k],B[j+1][k],B[j+1][i])
      if j>=root:
        for i in range(NA):
          if edge(i)!=edge((i-1)%NA):quad(A[j][i],B[j][i],B[j+1][i],A[j+1][i])
    for i in range(NA):
       k=(i+1)%NA
       quad(A[0][i],A[0][k],B[0][k],B[0][i])
       if not edge(i):quad(A[root][i],A[root][k],B[root][k],B[root][i])
       if edge(i):quad(A[-1][i],A[-1][k],B[-1][k],B[-1][i])
    return D.data()

def parts(dt=0.):
    collar=spin(SO+SI[::-1],True,True)
    return {BAR:spin(BI[::-1]+BO),HEEL:spin(HE),COLLET:ferrule(dt),SLIDE:(collar[0]+[dt,0.,0.],collar[1],collar[2]),
            STOP:spin(BACK),ACCENT:spin(HEMR,True)}

def solid(n,c,r,m=0.):
    v=bpy.data.materials.new(n);v.use_nodes=True;v.diffuse_color=(*c,1.)
    p=v.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1.);p["Roughness"].default_value=r;p["Metallic"].default_value=m
    return v



def material_set(out):
    rng=np.random.default_rng(457250)
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u)
    a=lattice(rng,26);b=lattice(rng,129);c=lattice(rng,393);d=lattice(rng,13)
    grain=np.sin(math.tau*(51.*U+.71*a+.32*d))+.39*np.sin(math.tau*(111.*U+1.29*a+.41*b))
    pore=np.maximum(0.,-np.sin(math.tau*(79.*U+.7*d+a)))**16
    brush=np.sin(math.tau*(405.*U+.36*a+.075*V))
    M={}
    for n,col,r,f,h in (
       (F_COAT,(.098,.215,.190),.563,.069*a+.036*b+.038*c,.0031*b+.0036*c),
       (F_WOOD,(.411,.208,.086),.592,.138*grain-.12*pore+.067*a,.0063*grain-.018*pore+.00410*c),
       (F_SLIDE,(.411,.238,.107),.505,.074*a+.026*c+.032*d,.0019*brush+.0015*c)):
        C=np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None]
        M[n]=material(out,n,C,r+.044*a+.018*c,h,33.0)
    M[F_SLIDE].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.57
    M[F_COL]=solid(F_COL,(.354,.368,.343),.451,.68)
    M[F_STOP]=solid(F_STOP,(.091,.079,.058),.767)
    M[F_LINE]=solid(F_LINE,(.535,.347,.180),.655)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Juniper Reach authored physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:
        f.material_index=0;f.use_smooth=n in OWN
    q.update();o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o);return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Start in main repository")
    return Path.cwd()/"assets"/"Studio"/ASSET/r


def shift(x=0.,y=0.,z=0.):
    return Matrix.Translation((x*.001,y*.001,z*.001))

def build(out):
    P=parts()
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    M=material_set(out)
    for n,d in P.items():
        o=mesh(n,d,M[OWN[n]])
        o["design intent"]="Household short-pencil lengthener. Editable open state; model-based use example only."
        if n in (COLLET,SLIDE):o["collar working axial travel mm"]=DRIVE
        if n==COLLET:o["modeled through slots"]=3
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
        export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (F_COAT,F_WOOD,F_SLIDE):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(p)*.001,Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def radial(T,x,j,outer=True):
    y,z=AR[j];q=(x,12.*y,Z0+12.*z) if outer else (x,0.,Z0)
    d=(0.,-y,-z) if outer else (0.,y,z)
    h=cast(T,q,d,12.)
    if h is None:raise ValueError(f"Missing collet meridian x={x:.4f} theta={j}")
    return float(math.hypot(h[1],h[2]-Z0))

def mechanics(M):
    H,F,J,C,K,L=(M[n][1] for n in OWN)
    handle=[];tail=[];slide=[];ap=[];slits=0
    for j in range(5,NA,10):
        for x in (-4.597,-3.725,-2.284,-1.197,-.42):
            handle.append(radial(J,x,j,False)-radial(H,x,j))
        for x in (-93.98,-91.56,-89.42,-87.31,-85.73):
            tail.append(radial(H,x,j,False)-radial(F,x,j))
        for x in (4.093,5.78,7.302,8.83,9.816,10.28):
            slide.append(radial(C,x,j,False)-radial(J,x,j))
        for x in (10.42,11.88,13.78,15.82,17.82,18.44):
            ap.append(radial(J,x,j,False)-hexr(ANG[j]))
    for i in (0,40,80):
        c,s=AR[i]
        for x in (8.39,9.89,11.75,13.21,16.29,18.63):
            if cast(J,(x,7.2*c,Z0+7.2*s),(0.,-c,-s),3.09) is not None:raise ValueError("Collet slit is decorative or closed")
            if cast(J,(x,0.,Z0),(0.,c,s),5.9) is not None:raise ValueError("Collet slit does not reach its lumen")
            slits+=2
        if cast(J,(7.537,7.2*c,Z0+7.2*s),(0.,-c,-s),3.1) is None:raise ValueError("Slit root has no structural web")
    front_stop=min(radial(J,18.675,j)-CLOSED*float(flex(18.675)) for j in (20,60,100))-max(r for _,r in SI)
    rear_stop=min(radial(J,-2.29,j) for j in (20,60,100))-max(r for _,r in SI)
    if min(front_stop,rear_stop)<.148:raise ValueError("Collar lacks axial hard end stops")
    limit=cast(K,(43.,0.,Z0),(-1.,0.,0.),40.)
    shell=cast(J,(43.,0.,Z0),(-1.,0.,0.),28.)
    if limit is None or shell is not None or not .053<GAUGE_AT-limit[0]<.081:raise ValueError("Axial stub insertion is blocked or not captured")
    if min(handle)<.094 or max(handle)>.18 or min(tail)<.122 or max(tail)>.254:
        raise ValueError(f"Seated handpiece joints do not fit {min(handle),max(handle),min(tail),max(tail)}")
    if min(slide)<.075 or min(ap)<.170:
        raise ValueError(f"Relaxed sleeve or gauge obstructed {min(slide),min(ap)}")
    return {"pencil_axial_stop_clearance_mm":float(GAUGE_AT-limit[0]),"true_slot_witnesses":slits,
       "open_slide_radial_clearance_mm":(min(slide),max(slide)),"open_stored_stub_bore_clearance_mm":min(ap),
       "axial_collar_travel_mm":DRIVE,"closed_collet_end_flex_model_mm":CLOSED,
       "axial_collar_stop_radii_reserve_mm":(front_stop,rear_stop),
       "body_radial_joint_mm":(min(handle),max(handle)),"heel_socket_radial_joint_mm":(min(tail),max(tail))}

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Editable lengthener inventory changed "+str(set(objects)^set(OWN)))
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    all=np.concatenate([v[0] for v in M.values()]);size=np.ptp(all,axis=0)
    if abs(size[0]-119.29)>.041 or min(size[1:])<12.9 or max(size[1:])>13.24:raise ValueError(f"Handle scale changed: {size}")
    print("H457 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(size))))

LEAD_X=40.24
LEAD_R=.075
ANG_USE=.294
PAPER_TOP=.681
USE_LIFT=PAPER_TOP+.003+math.sin(ANG_USE)*LEAD_X-math.cos(ANG_USE)*(Z0-LEAD_R)

def stub():
    P=solid("Photo only original ochre stub lacquer",(.544,.254,.093),.485)
    W=solid("Photo only rounded exposed pencil cedar",(.506,.312,.164),.644)
    K=solid("Photo only dull graphite tip",(.101,.109,.102),.625,.22)
    def make(Q,hex=True):
        D=Stitch("axial")
        t=[axial(x,r*(hexr(ANG)/RHEX if hex else 1.)) for x,r in Q]
        for a,b in zip(t[:-1],t[1:]):D.join(a,b)
        D.cap(t[0]);D.cap(t[-1]);return D.data()
    Y=(
      ("Photo only short hex pencil lacquer",make(((GAUGE_AT,3.88),(GAUGE_AT+.16,RHEX),(27.26,RHEX),(29.37,RHEX),(30.22,3.95))),P),
      ("Photo only original tapered cedar of stub",make(((30.234,3.942),(30.375,3.904),(31.56,3.648),(33.25,2.918),
         (35.00,2.126),(36.49,1.389),(37.315,.846),(37.52,.715))),W),
      ("Photo only original working graphite tip",make(((37.524,.712),(37.79,.593),(38.45,.416),(39.40,.205),(40.02,.103),(LEAD_X,LEAD_R)),False),K))
    return [mesh(n,p,c) for n,p,c in Y]

def card():
    a=solid("Photo only pressed sand oat drawing card",(.562,.471,.340),.816)
    k=solid("Photo only hand-drawn soft graphite pigment",(.159,.143,.119),.841,.08)
    def tile(P,z0,z1):
        D=Stitch();p=np.asarray(P,dtype=float)
        A=np.c_[p,np.full(len(p),z0)];B=np.c_[p,np.full(len(p),z1)]
        D.join(A,B);D.cap(A);D.cap(B);return D.data()
    P=np.array([[-24.9,-39.],[-23.85,-41.4],[70.6,-40.7],[73.1,-39.23],[74.0,30.],
                [72.74,31.8],[-23.16,30.0],[-24.55,28.09]])+[16.1,-3.4]
    mesh("Photo only small winter meadow drawing paper",tile(P,.012,PAPER_TOP),a)
    def trail(G,z0,w):
        D=Stitch();V=np.asarray(G,float);v=np.gradient(V,axis=0);v=np.c_[-v[:,1],v[:,0]]
        v=v/np.linalg.norm(v,axis=1)[:,None]*(np.asarray(w)*.5)[:,None]
        def ip(Q,z):return np.r_[np.c_[Q-v,np.full(len(Q),z)],np.c_[Q+v,np.full(len(Q),z)][::-1]]
        A=ip(V,z0);B=ip(V,z0+.018)
        # Local strip cap triangulation follows the slightly uneven drawn curves.
        n=len(V)
        for j in range(n-1):
            i,k=j+1,2*n-1-j
            for P in (A,B):D.face(P[j],P[i],P[k-1]);D.face(P[j],P[k-1],P[k])
        D.join(A,B);return D.data()
    for j in range(9):
        base=math.cos(ANG_USE)*LEAD_X+math.sin(ANG_USE)*(Z0-LEAD_R)
        x=np.linspace(base if j==4 else 32+j*.2,76+j*.6,65)
        q=(x-51.)/17.
        y=(j-3.9)*2.48-2.+1.1*np.cos(q*2.45+j*.19)+.79*np.sin(q*4.36+j*.78)+.28*np.sin(x*1.19+j*.88)
        if j==4:y-=y[0]*np.exp(-((x-x[0])/10.)**2)
        G=np.c_[x,y]
        w=.285+.13*(.5+.5*np.sin(np.arange(len(x))*.17+j*.88))
        mesh(f"Photo only drawing pigment contour {j}",trail(G,PAPER_TOP+.005,w),k)

VIEWS={
 "hero":((.043042,-.182276,.121819),(-.032958,-.007276,.002819),.177),
 "release":((.136711,-.182954,.10725),(-.018289,-.005954,.01125),.178),
 "use":((.077711,-.22915,.16496),(.003711,-.00615,.01496),.247),
 "nose":((.103,-.155,.086),(.013,-.004,.010),.083)
}

def stage_geometry(s,v):
    if v in ("use","nose"):
        a=Matrix.Rotation(ANG_USE,4,"Y");X=shift(0.,0.,USE_LIFT)@a if v=="use" else shift(0.)
        j=s.objects[COLLET];j.hide_render=True
        o=mesh("Photo only geometric closed three-leaf spring ferrule",ferrule(DRIVE),j.data.materials[0])
        o.matrix_world=X@o.matrix_world
        for n in (BAR,HEEL,SLIDE,STOP,ACCENT):
            o=s.objects[n]
            if n==SLIDE:o.matrix_world=X@shift(DRIVE)@o.matrix_world
            else:o.matrix_world=X@o.matrix_world
        for o in stub():o.matrix_world=X@o.matrix_world
        if v=="use":card()
    else:
        if v=="hero":X=shift(2.5,-21.1,-2.586)@Matrix.Rotation(math.radians(-11.),4,"Z")
        else:X=shift(16.30,0.,0.)
        for o in stub():o.matrix_world=X@o.matrix_world

def lights(s):
    a=(
       ((-.197,-.157,.201),3.32,.185,.113,(1.,.867,.736),(-.039,-.004,.013)),
       ((.108,-.098,.081),1.77,.111,.066,(.890,.941,1.),(-.012,-.004,.009)),
       ((.113,.101,.192),2.97,.119,.131,(1.,.914,.792),(.002,.001,.014)))
    for o,(p,w,h,k,c,t) in zip([o for o in s.objects if o.type=="LIGHT"],a):
       o.location=p;o.data.energy=w;o.data.size=h;o.data.size_y=k;o.data.color=c;orient(o,t)
    b=s.world.node_tree.nodes["Background"].inputs;b["Color"].default_value=(.129,.123,.112,1.);b["Strength"].default_value=.416
    s.view_settings.exposure=-.265
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.204,.211,.180,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    s=load(out,ASSET,fmt);stage_geometry(s,view)
    c=studio(s);lights(s);p,t,z=VIEWS[view]
    c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=z;c.data.clip_start=.001
    s.render.resolution_x=int(w);s.render.resolution_y=int(w)*3//4;s.render.resolution_percentage=100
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
