"""H476 / Fern Spill, original fold-up mat for containing loose soil while repotting.
A single continuously folded coated textile, a soft sewn perimeter, and four independently removable two-socket corner bands.
Category context: https://www.durasackbags.com/durasack-repotting-mat/
Use props are decorative geometry; no water-tightness, textiles certification or horticultural outcome claim.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|flat|use|corner|release [width] [samples]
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

ASSET="H476"
MAT="01 Continuous coated soil containment sheet"
HEM="02 True piped binding around continuous mat edge"
FERN="Muted fern coated fabric with tactile weave"
TAPE="Warm mushroom textile edge binding"
TAN="Saddle ochre soft corner strap"
BRASS="Satin bronze modeled press fittings"
CORNERS=((-1,-1),(1,-1),(1,1),(-1,1))
NAMES=tuple(tuple(f"{i+1:02d} {x}" for x in ("first corner press post","second corner press post",
    "soft removable corner bridge","first actual recessed press cup","second actual recessed press cup")) for i in range(4))
OWN={MAT:FERN,HEM:TAPE,**{n:m for Q in NAMES for n,m in zip(Q,(BRASS,BRASS,TAN,BRASS,BRASS))}}
FA=239.5
FB=174.8
FW=67.6
TH=0.438
Z0=1.77
FOLD=math.radians(70.10)
T0=59.82
T1=28.42
ZAX=np.asarray([0.,0.,1.])
WA=FA+FW
WB=FB+FW
ARC=np.arange(64)*math.tau/64.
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

def smooth_rr(hx,hy,r):
    U=[]
    # Densities fixed across profiles so the hidden and visible rings register exactly.
    for i,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        a=i*math.pi*.5;cx=x*(hx-r);cy=y*(hy-r)
        q=np.linspace(a,a+math.pi*.5,18,endpoint=False)
        U.extend(np.c_[cx+r*np.cos(q),cy+r*np.sin(q)])
        p=np.array([cx+r*math.cos(a+math.pi*.5),cy+r*math.sin(a+math.pi*.5)])
        X,Y=((-1,1),(-1,-1),(1,-1),(1,1))[i]
        b=np.asarray([X*(hx-r)+r*math.cos(a+math.pi*.5),Y*(hy-r)+r*math.sin(a+math.pi*.5)])
        n=91 if i%2==0 else 73
        U.extend(p+np.linspace(0.,1.,n,endpoint=False)[:,None]*(b-p))
    return np.asarray(U)

def solid(n,c,r,m=0.):
    v=bpy.data.materials.new(n);v.use_nodes=True;v.diffuse_color=(*c,1.)
    p=v.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1.);p["Roughness"].default_value=r;p["Metallic"].default_value=m
    return v

def uvmesh(d,uvmode=0):
    P,F,_=d;X=P[np.asarray(F)]
    if uvmode==1:U=.5+X[:,:,:2]/[231.,206.]
    else:U=np.stack((.5+(X[:,:,0]+.312*X[:,:,2])/234.,.5+(X[:,:,1]+.182*X[:,:,2])/211.),axis=-1)
    return P,F,U.reshape(-1,2)

def box(z0,z1,x,y,w,h,r,ba=.53):
    q=((z0,.0),(z0+ba,1.),(z1-ba,1.),(z1,.0));A=[]
    for k,s in q:
        step=(1.-s)*ba
        A.append(xy(smooth_rr(w/2.-step,h/2.-step,r-step*.43)+[x,y],k))
    return uvmesh(loft(A),1)

def ears(P):
    Q=P[:,:2];tri=[]
    n=len(Q);k=list(range(n))
    prev=np.roll(Q,-1,axis=0)
    if np.sum(Q[:,0]*prev[:,1]-Q[:,1]*prev[:,0])<0.:k=k[::-1]
    def cross(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
    while len(k)>3:
        js=np.asarray(k);removed=False
        for i,v in enumerate(k):
          l=k[i-1];r=k[(i+1)%len(k)]
          a,b,c=Q[[l,v,r]]
          if cross(b-a,c-a)<1.e-7:continue
          rest=Q[js[(js!=l)&(js!=r)&(js!=v)]]
          if np.any((cross(b-a,rest-a)>-1.e-8)&(cross(c-b,rest-b)>-1.e-8)&(cross(a-c,rest-c)>-1.e-8)):continue
          tri.append((l,v,r));k.pop(i);removed=True;break
        if not removed:raise ValueError("Untriangulable slot collar return")
    tri.append(tuple(k))
    return tri

def wash(x):
    a=np.clip(x,0.,1.);return a*a*(3.-2.*a)

def fold(P,view="assembled"):
    x=np.asarray(P)[...,0];y=np.asarray(P)[...,1]
    u=np.maximum(abs(x)-FA,0.);v=np.maximum(abs(y)-FB,0.)
    if view=="flat":
        z=Z0+.176*np.cos(x/51.)*np.sin(y/43.)
        return np.stack((x,y,z),axis=-1)
    c=math.cos(FOLD);s=math.sin(FOLD)
    A=2*s*s+c*c
    k=(c+math.sqrt(c*c-A*(1.-2*s*s)))/A
    h=(1.-c*k)/s
    cr=np.minimum(u,v)
    xx=np.sign(x)*(np.minimum(abs(x),FA)+c*(u-cr)+k*cr)
    yy=np.sign(y)*(np.minimum(abs(y),FB)+c*(v-cr)+k*cr)
    zz=Z0+s*(u+v-2.*cr)+h*cr
    wr=.211*np.sin(x/46.+.17*np.cos(y/38.))*np.cos(y/43.)*np.maximum(1.-(x/FA)**2,0.)*np.maximum(1.-(y/FB)**2,0.)
    drape=.94*np.sin(y/67.+.51)*np.maximum(1.-abs(y)/FB,0.)*u/FW+.87*np.cos(x/89.)*np.maximum(1.-abs(x)/FA,0.)*v/FW
    zz+=wr+drape
    if view=="release":
        t=wash((x-FA+98.)/85.)*wash((-y-FB+98.)/85.)
        xx=xx+(x-xx)*t;yy=yy+(y-yy)*t;zz=zz+(Z0-zz)*t*.978
    return np.stack((xx,yy,zz),axis=-1)

def frame(x,y,v):
    x=float(x);y=float(y)
    A=fold((x,y),v)
    U=fold((x+.008,y),v)-fold((x-.008,y),v)
    V=fold((x,y+.008),v)-fold((x,y-.008),v)
    U/=np.linalg.norm(U)
    N=np.cross(U,V);N/=np.linalg.norm(N)
    V=np.cross(N,U)
    return A,U,V,N

def grids():
    ox=np.linspace(-FW,0.,27)[:-1];ex=-ox[::-1]
    x=np.r_[ox-FA,np.linspace(-FA,FA,83),FA+ex]
    y=np.r_[ox-FB,np.linspace(-FB,FB,67),FB+ex]
    X,Y=np.meshgrid(x,y)
    P=np.c_[X.ravel(),Y.ravel()]
    Q=np.arange(len(P)).reshape(len(y),len(x));O=np.r_[Q[0,:-1],Q[:-1,-1],Q[-1,1:][::-1],Q[1:,0][::-1]]
    j=Q[:-1,:-1].ravel();w=len(x);mid=.5*(P[j]+P[j+w+1])
    eq=(abs(mid[:,0])>FA)&(abs(mid[:,1])>FB)&(mid[:,0]*mid[:,1]<0.)
    a=np.c_[j,j+1,j+w+1];b=np.c_[j,j+w+1,j+w]
    a[eq]=np.c_[j[eq],j[eq]+1,j[eq]+w]
    b[eq]=np.c_[j[eq]+1,j[eq]+w+1,j[eq]+w]
    return P,np.r_[a,b],O

def sheet(v):
    W,F,O=grids();P=fold(W,v)
    N=np.zeros_like(P)
    Q=P[F];C=np.cross(Q[:,1]-Q[:,0],Q[:,2]-Q[:,0])
    for j in range(3):np.add.at(N,F[:,j],C)
    N/=np.linalg.norm(N,axis=1)[:,None]
    B=np.r_[P+N*TH,P-N*TH];L=len(W)
    R=np.r_[F,F[:,[0,2,1]]+L,np.c_[O+L,np.roll(O,-1)+L,np.roll(O,-1)],np.c_[O+L,np.roll(O,-1),O]]
    P0=W[R%L]
    return (B,R.tolist(),(.5+P0/[2*WA,2*WB]).reshape(-1,2)),P[O],N[O]

def seam(P,N):
    T=np.roll(P,-1,axis=0)-np.roll(P,1,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]
    L=np.cross(N,T);L/=np.linalg.norm(L,axis=1)[:,None]
    Q=np.arange(16)*math.tau/16.
    A=P[:,None,:]+.29*N[:,None,:]+2.83*np.cos(Q)[None,:,None]*L[:,None,:]+1.34*np.sin(Q)[None,:,None]*N[:,None,:]
    D=loft(A,True);X,F,U=D
    B=X[np.asarray(F)]
    uv=np.stack((.5+B[:,:,0]/627.,.5+(B[:,:,1]+.32*B[:,:,2])/506.),axis=-1)
    return X,F,uv.reshape(-1,2)

def place(d,fr):
    P,F,U=d;C,X,Y,N=fr
    return P@np.asarray([X,Y,N])+C,F,U

def fast(Q,closed=False):
    R=[xy(np.c_[r*np.cos(ARC),r*np.sin(ARC)],z) for z,r in Q]
    return loft(R,closed)

POST=(
 (.259,3.53),(.401,3.87),(.590,4.08),(.798,4.21),(1.031,4.125),(1.207,3.931),
 (1.334,2.202),(1.498,1.719),(1.89,1.637),(2.317,1.635),(2.48,1.821),
 (2.81,1.924),(3.095,1.918),(3.301,1.823),(3.414,1.62),(3.523,1.409))
CUP=(
 (1.889,3.62),(2.033,3.931),(2.33,4.15),(2.72,4.21),(3.49,4.12),(4.064,3.97),
 (4.369,3.76),(4.487,3.49),(4.527,2.28),(4.527,1.603),(4.431,1.481),(4.294,1.402),
 (4.16,1.453),(4.101,1.59),(4.101,1.885),(3.954,2.041),(3.721,2.098),(2.326,2.085),(2.14,1.794),(2.008,1.786),(1.889,1.813))

def mounts(i,pose):
    x,y=CORNERS[i]
    return (frame(x*(FA+T0),y*(FB+T1),pose),frame(x*(FA+T1),y*(FB+T0),pose))

def band(fr):
    (A,X,Y,N),(B,XX,YY,M)=fr
    p0=A+N*4.88;p1=B+M*4.88
    D=p1-p0;d0=D-N*(D@N);d1=D-M*(D@M)
    u=np.linspace(0.,1.,56)
    P=(2*u**3-3*u*u+1)[:,None]*p0+(u**3-2*u*u+u)[:,None]*d0+(-2*u**3+3*u*u)[:,None]*p1+(u**3-u*u)[:,None]*d1
    n=(1.-u[:,None])*N+u[:,None]*M;n/=np.linalg.norm(n,axis=1)[:,None]
    P+=.78*np.sin(math.pi*u)[:,None]*n
    t=np.roll(P,-1,axis=0)-np.roll(P,1,axis=0);t[0]=P[1]-P[0];t[-1]=P[-1]-P[-2];t/=np.linalg.norm(t,axis=1)[:,None]
    e=np.cross(n,t);e/=np.linalg.norm(e,axis=1)[:,None]
    b=np.cross(t,e);b/=np.linalg.norm(b,axis=1)[:,None]
    R=np.arange(32)*math.tau/32.
    W=4.78*(.68+.32*np.sin(math.pi*u)**.63)
    C=P[:,None,:]+W[:,None,None]*np.cos(R)[None,:,None]*e[:,None,:]+.681*np.sin(R)[None,:,None]*b[:,None,:]
    return loft(C)

def parts(v="assembled"):
    s,p,n=sheet(v)
    D={MAT:s,HEM:seam(p,n)}
    a=fast(POST);b=fast(CUP,True)
    for i,ns in enumerate(NAMES):
        A,B=mounts(i,v);D[ns[0]]=place(a,A);D[ns[1]]=place(a,B)
        if v=="flat":
            # Detached bands are laid beside the cloth; the installed studs flatten with the textile.
            J,K=mounts(i,"assembled")
            V=(band((J,K)),place(b,J),place(b,K));z=min(d[0][:,2].min() for d in V)
            SX,SY=CORNERS[i];T=np.asarray([SX*(WA+16.)-(J[0][0]+K[0][0])*.5,SY*(FB+11.)-(J[0][1]+K[0][1])*.5,.035-z])
            for n,d in zip(ns[2:],V):
               p,f,u=d;D[n]=(p+T,f,u)
        elif v=="release" and i==1:
            J,K=mounts(i,"assembled")
            T=np.asarray([61.,-38.,-29.])
            for n,d in ((ns[2],band((J,K))),(ns[3],place(b,J)),(ns[4],place(b,K))):
               p,f,u=d;D[n]=(p+T,f,u)
        else:
            D[ns[2]]=band((A,B));D[ns[3]]=place(b,A);D[ns[4]]=place(b,B)
    return D

def material_set(out):
    rng=np.random.default_rng(476992);u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u);a=lattice(rng,17);b=lattice(rng,129);c=lattice(rng,347);d=lattice(rng,707)
    wa=np.cos(math.tau*(268.*U+.313*a));we=np.cos(math.tau*(218.*V+.962*b))
    t=wa*we
    px=(U-.5)*2*WA;py=(V-.5)*2*WB
    dx=WA-abs(px);dy=WB-abs(py);di=np.minimum(dx,dy);p=np.where(dx<dy,py,px)
    seam_mask=np.exp(-((di-4.4)/.759)**2)*np.clip((np.sin(math.tau*p/7.74)-.05)*2.1,0.,1.)
    M={}
    for n,col,r,f,h in (
       (FERN,(.192,.263,.169),.744,.077*wa+.061*we+.082*t+.062*a+.052*b,.016*wa+.011*we+.008*t+.006*c),
       (TAPE,(.338,.231,.140),.737,.083*a+.066*b+.093*t+.056*c,.015*t+.013*c+.012*d),
       (TAN,(.316,.165,.077),.661,.043*a+.061*b+.088*c,.0093*b+.0141*d)):
        base=np.array(col,np.float32)[None,None,:]*(1.+f)[...,None]
        if n==FERN:
           F=seam_mask[...,None]
           base=base*(1.-.56*F)+F*np.asarray([.249,.198,.109],np.float32)
        M[n]=material(out,n,base,r+.042*a+.039*c,h,507.)
    M[BRASS]=solid(BRASS,(.472,.308,.155),.459,.664)
    return M
def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Fern Spill original sewn UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Fold-up continuous household soil mat. Pots and loose soil are posing fixtures only."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (FERN,TAPE,TAN):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=0 if o.name==HEM or any(o.name in ns[3:] for ns in NAMES) else 2
    if len(b.verts)-len(b.edges)+len(b.faces)!=g:raise ValueError("A repaired seam or real fastener cavity was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def mechanics(M):
    def ray(n,p,d,l):return cast(M[n][1],p,d,l)
    rows=[];corn=[];floor=[];pads=[];mouth=[];bulb=[];edge=[]
    for k in range(3):
        z=(12.36,24.11,40.38)[k]
        for j in range(132):
            t=(j+.217)*math.tau/132.;u=(math.cos(t),math.sin(t),0.)
            A=ray(MAT,(0.,0.,z),u,500.)
            if A is None:raise ValueError("A turned edge or continuous corner fold no longer retains the area")
            rows.append(float(np.linalg.norm(A[:2])))
    for x in np.linspace(-199.,198.,19):
       for y in np.linspace(-143.,142.,13):
          a=ray(MAT,(x,y,4.),(0.,0.,-1.),4.2);b=ray(MAT,(x,y,.31),ZAX,4.)
          if a is None or b is None or not .866<a[2]-b[2]<.887:
             raise ValueError("Actual work area is not a continuous durable-thickness sheet")
          floor.append(float(a[2]-b[2]))
    for i,ns in enumerate(NAMES):
        s,t=CORNERS[i];Z=fold((s*WA,t*WB))[2]
        p=fold((s*WA,t*WB));q=p.copy();q[2]+=3.
        k=ray(HEM,q,-ZAX,8.)
        if k is None or not 49.<k[2]<59.:
            raise ValueError("A visible bound ear corner is no longer raised")
        corn.append(float(k[2]))
        for (p,U,V,N),stud,holder in zip(mounts(i,"assembled"),ns[:2],ns[3:]):
            for phi in np.linspace(.133,math.tau-.021,17,endpoint=False):
               d=math.cos(phi)*U+math.sin(phi)*V
               for z,arr in ((2.78,bulb),(2.06,mouth)):
                   c=p+z*N
                   a=ray(stud,c+3.14*d,-d,2.4);b=ray(holder,c,d,4.42)
                   if a is None or b is None:
                       raise ValueError("A real molded male or mating female cup wall has disappeared")
                   arr.append(float((b-a)@d))
               rr=ray(holder,p+1.97*N,d,4.33)
               if rr is None:raise ValueError("True elastic retainment lip missing")
               latched=ray(stud,p+2.87*N+3.13*d,-d,3.1)
               if latched is None:raise ValueError("Head of true attached stud disappeared")
               pads.append(float((latched-rr)@d))
            b=ray(stud,p+4.11*N,-N,1.1)
            if b is None or not 3.518<(b-p)@N<3.528:raise ValueError("The installed corner closure head went missing")
        c,_,_,n=mounts(i,"assembled")[0]
        A=ray(MAT,c+2.7*n,-n,3.8)
        if A is None or abs((A-c)@n-TH)>.014:raise ValueError("The real closure mount does not attach to a solid sheet")
        edge.append(float((A-c)@n))
    if not .151<min(bulb)<max(bulb)<.177 or not .144<min(mouth)<max(mouth)<.199 or min(pads)<.107:
        raise ValueError(f"Measured corner latch fit invalid {min(bulb),max(bulb)}, {min(mouth),max(mouth)}, {min(pads)}")
    return dict(raised_boundary_rays=len(rows),continuous_floor_thickness_mm=[min(floor),max(floor)],
      independent_corner_step_heights_mm=corn,corner_snap_bulb_fit_mm=[min(bulb),max(bulb)],
      corner_snap_neck_fit_mm=[min(mouth),max(mouth)],positive_snap_retention_rays=len(pads),latched_lip_overlap_mm=min(pads),
      pressure_and_water_tightness_simulated=False)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Editable fold-up sheet inventory changed")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([r[0] for r in M.values()]),axis=0)
    if not 596.25<E[0]<596.65 or not 466.84<E[1]<467.22 or not 67.62<E[2]<68.03:
        raise ValueError(f"Original basin or folded extent changed: {E}")
    print("H476 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def pot_parts():
    # A studio-only squat earthen pot with actual curved walls.
    P=((2.28,46.7),(2.54,48.5),(3.07,50.14),(4.74,51.01),(7.52,51.35),
      (14.32,52.42),(25.9,54.93),(42.1,58.29),(53.8,61.82),(58.4,62.98),
      (60.4,63.69),(62.3,63.31),(63.14,62.12),(63.24,59.2),
      (62.85,58.13),(61.65,57.68),(58.39,57.16),(51.02,55.4),
      (33.31,51.29),(18.12,47.89),(13.63,46.32),(10.627,44.51),(10.1,40.12))
    A=fast(P);Q,F,W=A
    return Q+[-75.8,12.39,0.],F,W

def pebble(r,seed,P0,flatten=1.):
    rng=np.random.default_rng(seed)
    d=np.linspace(.03,math.pi-.03,13);a=np.arange(20)*math.tau/20.
    f=[rng.uniform(0.,6.) for _ in range(3)];Q=np.sin(d)[:,None];z=np.cos(d)[:,None]
    v=(1.+.11*np.cos(3*a[None,:]+f[0])*np.sin(2*d)[:,None]+.066*np.sin(5*a[None,:]+f[1]))
    B=np.stack((r*Q*np.cos(a)[None,:]*v,r*Q*np.sin(a)[None,:]*v,
            np.broadcast_to(flatten*r*z,Q.shape[:1]+(len(a),))*v),axis=-1)
    B[:,:,0]+=P0[0];B[:,:,1]+=P0[1];B[:,:,2]+=P0[2]-B[:,:,2].min()
    return loft(B)

def branch(A):
    Q=[]
    for j in range(3):
        X,Y,Z=A;jj=(j-1.)
        T=np.linspace(0.,1.,26);R=T*T
        x=X+jj*(16.3*R+5.9*T);y=Y+T*(13.16*(j==1)-13.36*(j!=1));z=Z+67.51*T+12.1*np.cos(j*1.5)*R
        rr=1.81-.97*T
        B=np.c_[x,y,z]
        for a,r in zip(B,rr):Q.append(xy(r*np.c_[np.cos(ARC),np.sin(ARC)]+a[:2],a[2]))
        d=loft(Q,False);Q=[]
        yield B[-1],d

def leaf(A,angle,l,w):
    E=np.asarray([math.cos(angle),math.sin(angle),0.]);N=np.asarray([-E[1],E[0],0.])
    t=np.linspace(.003,.995,47)
    r=np.arange(24)*math.tau/24
    P=A+t[:,None]*l*E+np.c_[np.zeros(len(t)),np.zeros(len(t)),l*(.29*np.sin(math.pi*t)-.05*t)]
    f=w*np.sin(math.pi*t)**.715
    Q=P[:,None,:]+f[:,None,None]*np.cos(r)[None,:,None]*N[None,None,:]+(
         (.3+.56*np.sin(t*math.pi))[:,None]*np.sin(r)[None,:]-.088*f[:,None]*np.cos(r)[None,:]**2)[:,:,None]*ZAX
    return loft(Q)

def set_scene():
    p=solid("Photo only pale terracotta bowl",(.572,.269,.132),.622)
    mesh("Photo only empty rounded pottery container",pot_parts(),p)
    soil=solid("Photo only walnut soil substrate",(.104,.066,.040),.942)
    soil2=solid("Photo only larger natural bark crumbs",(.196,.112,.059),.875)
    moss=solid("Photo only dark garden earth grains",(.079,.068,.038),.897)
    root=(53.4,6.31,2.402)
    mesh("Photo only demonstration soil root ball",pebble(36.12,1,root,.694),soil)
    g=solid("Photo only dull plant stems",(.121,.193,.092),.809)
    C=[solid("Photo only "+n,c,.648) for n,c in (("warm foliage",(.169,.296,.121)),("darker foliage",(.095,.213,.075)),("mid foliage",(.135,.255,.098)))]
    for i,(xyz,d) in enumerate(branch((root[0],root[1],49.4))):
        mesh(f"Photo only short ornamental stalk {i+1}",d,g)
        for j in range(3):
            Q=xyz+[2.37*(j-1),-.81*j,-12.2*j]
            mesh(f"Photo only modeled sample leaf {i+1}-{j+1}",leaf(Q,2.1*i+.9*j,35.8+6.39*((j+i)%3),13.75),C[(j+i)%3])
    rng=np.random.default_rng(476567)
    for i in range(112):
        x,y=np.asarray([-3.81,-43.4])+rng.normal(size=2)*[72.2,37.1]
        if not (-189.<x<189. and -137.<y<144.):continue
        if math.hypot(x+75.8,y-12.39)<57. or math.hypot(x-53.4,y-6.31)<40.4:continue
        q=fold((x,y));r=float(rng.uniform(.87,4.83))
        mesh(f"Photo only loose soil fragment {i+1:03}",pebble(r,i,(x,y,q[2]+TH+.019),rng.uniform(.44,.68)),[soil,soil2,moss][i%3])

VIEWS={
 "hero":((.476199,-.691033,.635153),(-.004801,.006968,.048153),.975,4,5),
 "flat":((.020,-.240,1.087),(0.,0.,.006),.894,4,4),
 "use":((.517921,-.739599,.686808),(.003921,-.005599,.058808),.978,4,5),
 "corner":((.449,-.389,.164),(.271,-.204,.051),.157,3,4),
 "release":((.538825,-.717419,.621367),(.007825,-.010419,.032367),.978,4,5)
}

def stage(s,v):
    if v in ("flat","release"):
        for n,d in parts(v).items():
            o=s.objects[n];m=o.data.materials[0];o.hide_render=True
            mesh("Photo only "+v+" "+n,d,m)
    if v=="use":set_scene()

def lights(s,v):
    L=(
      ((-.58,-.627,.861),106,.566,.622,(1.,.874,.729),(-.012,-.017,.048)),
      ((.632,-.205,.468),32.7,.319,.396,(.885,.931,1.),(.021,-.003,.024)),
      ((.391,.553,.749),68.3,.421,.566,(1.,.914,.796),(.009,.017,.024)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.137,.147,.128,1.);B["Strength"].default_value=.384
    s.view_settings.exposure=-.210
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.238,.216,.180,1.)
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
