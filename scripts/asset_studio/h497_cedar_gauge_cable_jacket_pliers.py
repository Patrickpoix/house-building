"""H497 / Cedar Gauge, original household stepped-eye cable-jacket plier prop.
Actual opposing half eyes, a complete opening joint, free coil and separate cam seat, terracotta cuffs and sage palms.
Type reference only: https://www.kleintools.com/catalog/combination-cutting-tools/solid-and-stranded-copper-wire-stripper-and-cutter
No energization, wire choice, cutting action, insulation, construction instruction or electrical-safety claim. Study cord is inert polymer.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|gauge|hinge|sample [width] [samples]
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

ASSET="H497"
XC=-33.74
C=np.asarray([XC,0.,0.])
GC=(-84.85,-76.92,-68.67,-60.35,-51.95)
GR=(1.09,1.53,1.95,2.35,2.739)
SEAM=.068
A=np.arange(112)*math.tau/112.
D=np.c_[np.cos(A),np.sin(A)]
UP=np.asarray([0.,0.,1.])
DX=np.asarray([1.,0.,0.])
DY=np.asarray([0.,1.,0.])
IRON="Warm dark powder-satin stripping head"
SAGE="Sage pebble soft molded palms"
CLAY="Terracotta capped guard"
BRONZE="Warm champagne satin joint collars"
STEEL="Soft graphite satin spring wire"
JAWS=("01 Near jaw with five actual concave half eyes","02 Far jaw with five actual concave half eyes")
RIMS=("03 Near true bored rotating pivot journal","04 Far true bored rotating pivot journal")
SPINES=("05 Near continuous curved handle tang","06 Far continuous curved handle tang")
CUFFS=("07 Near thin terracotta handle guard","08 Far thin terracotta handle guard")
GRIPS=("09 Near muted sage curved grip","10 Far muted sage curved grip")
POSTS=("11 Left coil seat and locator","12 Right coil seat and locator")
PIN="13 Through-going stepped metal joint axle"
COIL="14 Actual continuous return coil"
PARK="15 Warm bronze parking retainer with actual eye"
PARKPIN="16 Retainer axis pin"
LOCK="17 Paired locking landing stud"
OWN={**dict.fromkeys(JAWS,IRON),**dict.fromkeys(RIMS,IRON),**dict.fromkeys(SPINES,IRON),
     **dict.fromkeys(CUFFS,CLAY),**dict.fromkeys(GRIPS,SAGE),**dict.fromkeys(POSTS,BRONZE),
     PIN:BRONZE,COIL:STEEL,PARK:BRONZE,PARKPIN:STEEL,LOCK:BRONZE}
RINGS={*RIMS,PARK}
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
    p,f,u=d;C0=p[np.asarray(f)]
    U=.5+C0[:,:,0]/233.
    V=.5+(C0[:,:,1]+.39*(C0[:,:,2]-12.))/129.
    if k:
        U=.5+(C0[:,:,0]-51.)/119.
        V=.5+(C0[:,:,1]+.55*(C0[:,:,2]-13.))/109.
    return p,f,np.stack((U,V),axis=-1).reshape(-1,2)

def sign2(a,b,c):
    u=b-a;v=c-a
    return u[0]*v[1]-u[1]*v[0]

def ears(P):
    L=list(range(len(P)));F=[]
    if sum(sign2(np.zeros(2),P[i],P[(i+1)%len(P)]) for i in L)<0:L=L[::-1]
    # Clipping the array of remaining vertices is intentionally numeric, not a cap fan over concavity.
    while len(L)>3:
        found=False
        for j,k in enumerate(L):
            a,b,c=L[j-1],k,L[(j+1)%len(L)]
            if sign2(P[a],P[b],P[c])<1.e-10:continue
            ix=np.asarray(L);w=(ix!=a)&(ix!=b)&(ix!=c);q=P[ix[w]]
            def positive(k,l):
                v=P[l]-P[k];ds=q-P[k]
                return v[0]*ds[:,1]-v[1]*ds[:,0]>=-1.e-10
            if np.any(positive(a,b)&positive(b,c)&positive(c,a)):continue
            F.append((a,b,c));L.pop(j);found=True;break
        if not found:raise ValueError("Bad non-convex outline on the paired eyes")
    return F+[tuple(L)]

def side(i):return -1 if i==0 else 1
def handle_side(i):return -side(i)

def jaw_outline(b):
    P=[(-92.16,.873),(-91.41,.267),(-90.72,SEAM),(-88.32,SEAM)]
    for i,(x,r) in enumerate(zip(GC,GR)):
        q=r+b; t=np.linspace(math.pi,0.,33)
        P.extend([[x+q*math.cos(a),SEAM+q*math.sin(a)] for a in t])
        P.append((x+q+(.80 if i<4 else 1.10),SEAM))
    P.extend([(-47.22,.128),(-44.53,1.39),(-42.41,2.99),(-39.25,4.02),(-37.83,4.22),
       (-36.51,6.54),(-36.60,8.83),(-38.06,11.31),(-41.48,13.28),(-46.48,13.40),
       (-51.83,11.73),(-58.27,10.53),(-65.49,9.26),(-73.38,7.84),(-82.38,6.37),
       (-88.93,4.38),(-91.01,3.29),(-92.11,2.03)])
    return np.asarray(P,float)

def jaw(i):
    L=[];C0=Stitch()
    for z,b in ((11.22,.189),(11.49,.102),(11.96,0.),(16.82,0.),(17.33,.098),(17.54,.186)):
        Q=jaw_outline(b)
        # The gallery eye plane remains aligned; each attached shoulder follows its lapped pivot side.
        zoff=np.interp(Q[:,0],[-49.02,-48.43,-46.64,-45.11,-43.27,-41.5,-36.0],
            [0.,0.,-1.18,-3.47,-4.80,-4.97,-4.97] if i==0 else [0.,0.,.31,1.15,1.98,2.13,2.13])
        L.append(np.c_[Q[:,0],Q[:,1]*side(i),z+zoff])
    for a,b in zip(L[:-1],L[1:]):C0.join(a,b)
    for j,k,l in ears(jaw_outline(.189)):
        C0.face(L[0][j],L[0][k],L[0][l]);C0.face(L[-1][j],L[-1][k],L[-1][l])
    return uv(C0.data())

def zz(z,r,x=XC,y=0.):
    rr=np.asarray(r);T=D*(rr if rr.ndim==0 else rr[:,None])
    return np.c_[x+T[:,0],y+T[:,1],np.full(len(T),z)]

def zloft(Q,x=XC,y=0.,hole=False,mode=0):
    return uv(loft([zz(z,r,x,y) for z,r in Q],hole),mode)

def rim(i):
    z=7.49 if i==0 else 12.981
    return zloft(tuple((z+h,r) for h,r in ((0.,8.09),(.27,8.77),(.67,9.31),(1.17,9.58),
       (4.47,9.58),(5.02,9.28),(5.29,8.77),(5.29,4.83),(5.11,4.707),(.24,4.707),
       (0.,4.85))),hole=True)

def tang(j):
    y=handle_side(j)
    z=9.81 if j==0 else 14.43
    P=((-34.14,3.1,6.48,2.12),(-32.97,4.13,6.85,2.52),(-29.93,5.88,6.69,2.61),
        (-26.68,8.94,5.99,2.7),(-21.13,11.11,4.77,2.71),(-13.38,12.30,4.14,2.71),
        (-5.74,13.43,3.82,2.69),(4.47,14.97,3.73,2.61),(13.21,17.32,3.68,2.57),
        (23.61,20.12,3.68,2.53),(39.33,23.88,3.72,2.39),(54.01,26.38,3.58,2.37),
        (69.43,27.07,3.41,2.32),(84.11,26.57,3.22,2.17),(94.78,25.42,2.99,2.04),
        (100.50,24.15,2.18,1.67))
    U=np.sign(D)*abs(D)**.84;Q=[]
    for x,w,a,b in P:
        Q.append(np.c_[np.full(len(U),x),y*w+U[:,0]*a,z+.36*np.clip((x+11.)/91.,0.,1.)+(1.61*np.clip((-x-24.0)/9.60,0.,1.) if j==1 else 0.)+U[:,1]*b])
    return uv(loft(Q),1)

def grip(j):
    s=handle_side(j);z=10.21 if j==0 else 14.17
    U=np.sign(D)*abs(D)**.78
    L=[]
    for x,u,a,b in ((9.48,16.18,5.02,3.64),(10.03,16.29,5.52,4.02),(12.19,16.57,6.18,4.49),
       (17.13,18.55,6.89,4.81),(23.59,20.28,7.28,5.18),(25.16,20.72,6.99,5.05),
       (28.37,21.71,7.42,5.39),(35.27,23.11,7.76,5.59),(43.01,24.88,7.9,5.76),
       (52.81,26.31,8.13,5.88),(62.86,27.14,8.18,5.99),(73.04,27.31,8.28,6.08),
       (82.19,27.08,8.21,5.99),(91.46,26.18,7.96,5.83),(98.84,25.05,7.56,5.41),
       (103.72,23.89,6.71,4.82),(107.18,23.25,5.62,4.37),(108.77,22.81,4.19,3.39),
       (109.61,22.58,2.87,2.38),(109.82,22.44,1.54,1.04)):
        L.append(np.c_[np.full(len(U),x),s*(u+(j*.23*np.sin(.073*x)))+U[:,0]*a,
          z+.74*np.sin((x-13.)*.031)+U[:,1]*b])
    return uv(loft(L),1)

def cuff(j):
    s=handle_side(j);z=10.11 if j==0 else 14.06
    U=np.sign(D)*abs(D)**.81
    L=[]
    for x,y,w,h in ((7.24,15.39,4.67,3.31),(7.59,15.49,5.20,3.67),(8.57,15.72,5.91,4.20),
       (10.29,16.25,6.07,4.35),(12.56,16.78,6.3,4.48),(13.37,17.10,6.1,4.38),(13.62,17.26,5.76,4.19)):
        L.append(np.c_[np.full(len(U),x),s*y+w*U[:,0],z+h*U[:,1]])
    return uv(loft(L),1)

def loc(j):
    return np.asarray([-2.48,handle_side(j)*9.87,12.14])

def xy_tube(p,b,U,R):
    return p+R*(np.cos(U)[:,None]*b[None,:]+np.sin(U)[:,None]*np.cross(b,[0.,1.,0.])[None,:])

def post(j):
    p=loc(j);s=handle_side(j);Q=[]
    for t,r in ((-.79,1.43),(-.51,1.85),(.25,2.18),(.81,2.62),(1.79,2.69),(2.89,2.49),
       (4.19,2.33),(4.62,2.08)):
        v=p+s*t*DY
        Q.append(np.c_[v[0]+D[:,0]*r,np.full(len(D),v[1]),v[2]+D[:,1]*r])
    return uv(loft(Q))

def pivot():
    return zloft(((6.71,4.16),(6.85,5.53),(7.07,6.03),(7.48,6.06),(7.65,4.524),
      (12.51,4.524),(17.95,4.524),(18.27,4.524),(18.28,5.98),(18.69,6.07),
      (19.04,5.83),(19.47,5.18),(19.51,4.48)))

def rz(a):
    c,s=math.cos(a),math.sin(a)
    return np.asarray([[c,-s,0.],[s,c,0.],[0.,0.,1.]])

def tf(d,T,R=None):
    p,f,u=d
    return (p if R is None else p@R.T)+np.asarray(T),f,u

def points(j,a):
    R=rz(-side(j)*a)
    return (loc(j)-C)@R.T+C

def spring(a):
    L=points(0,a);R=points(1,a)
    u=(R-L);n=np.linalg.norm(u);u/=n
    p=np.cross(u,UP);p/=np.linalg.norm(p);v=np.cross(u,p)
    T=np.arange(24)*math.tau/24.
    Q=[]
    for t in np.linspace(0.,1.,633):
        w=math.tau*7.26*t
        rr=2.18+.49*np.clip(min(t,1.-t)*10.,0.,1.)
        cc=L+u*(.29+(n-.58)*t)+rr*(p*math.cos(w)+v*math.sin(w))
        nn=p*math.cos(w)+v*math.sin(w)
        vv=np.cross(nn,u*.12-p*math.sin(w)+v*math.cos(w));vv/=np.linalg.norm(vv)
        Q.append(cc+.381*(np.cos(T)[:,None]*nn+np.sin(T)[:,None]*vv))
    return uv(loft(Q))

def park():
    P=[]
    for z,a,b in ((16.254,1.0,1.0),(16.47,1.,.996),(17.11,1.045,.988),(17.35,1.02,.97)):
        p=np.c_[17.61+a*(4.22+2.61*np.cos(A)**4)*np.cos(A),-15.55+b*2.77*np.sin(A)]
        P.append(np.c_[p,np.full(len(p),z)])
    for z,r in ((17.35,1.90),(17.14,1.76),(16.50,1.76),(16.254,1.89)):
        P.append(zz(z,r,17.61,-15.55))
    return uv(loft(P,True))

def park_pin():
    return zloft(((15.13,1.54),(15.84,1.606),(17.23,1.606),(17.35,1.64),(17.46,2.02),
       (17.68,2.16),(17.89,1.92)),17.61,-15.55)

def lock():
    return zloft(((14.12,1.35),(14.71,1.55),(15.71,1.55),(16.1,1.73),(16.4,2.18),(16.62,1.93)),
          13.97,15.34)

def parts():
    return {**{n:jaw(i) for i,n in enumerate(JAWS)},**{n:rim(i) for i,n in enumerate(RIMS)},
       **{n:tang(i) for i,n in enumerate(SPINES)},**{n:cuff(i) for i,n in enumerate(CUFFS)},
       **{n:grip(i) for i,n in enumerate(GRIPS)},**{n:post(i) for i,n in enumerate(POSTS)},
       PIN:pivot(),COIL:spring(0.),PARK:park(),PARKPIN:park_pin(),LOCK:lock()}

def material_set(out):
    rng=np.random.default_rng(497109);t=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(t,t);a=lattice(rng,19);b=lattice(rng,93);c=lattice(rng,247);d=lattice(rng,691)
    pelt=np.cos(math.tau*(135.*V+.35*a+.36*b))
    steel=np.cos(math.tau*(161.*U+.43*a+.39*c))
    M={}
    for n,col,r,f,h,metal in (
       (IRON,(.175,.157,.137),.501,.045*a+.048*b+.051*steel+.042*d,.0061*steel+.0088*d,.674),
       (SAGE,(.229,.332,.251),.665,.057*a+.053*b+.085*c+.040*d+.031*pelt,.012*c+.0108*d+.007*pelt,.022),
       (CLAY,(.416,.194,.121),.622,.043*a+.055*b+.071*c+.048*d,.0097*b+.012*d,.026)):
        K=np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None]
        if n==IRON:
            X=(U-.5)*233.;Y=(V-.5)*129.-.39*(17.54-12.);mark=np.zeros_like(X)
            for i,x in enumerate(GC):
                h0=4.45+.749*i
                ink=np.clip((.17-abs(Y-h0))*52.,0.,1.)
                ink*=np.clip((.83+ .124*i-abs(X-(x+.23)))*58.,0.,1.)
                mark=np.maximum(mark,ink)
            K=K*(1.-.82*mark[...,None])+np.asarray([.56,.463,.333],np.float32)*.77*mark[...,None]
        m=material(out,n,K,r+.032*a+.046*c,h,419.)
        m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=metal;M[n]=m
    M[BRONZE]=solid(BRONZE,(.488,.310,.165),.478,.604)
    M[STEEL]=solid(STEEL,(.345,.328,.284),.460,.666)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Cedar Gauge authored finish").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Household cable-jacket opening plier prop. Inert sample and staged open poses are photo-only."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (IRON,SAGE,CLAY):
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









def mechanics(M):
    def hit(n,p,d,l):return cast(M[n][1],p,d,l)
    def must(n,p,d,l):
        q=hit(n,p,d,l)
        if q is None:raise ValueError("Actual geometric probe missed "+n+" "+str(np.round(p,4)))
        return q
    gap=[];notch=[];clear=[];metal=[];fixed_lap=[]
    for i,(x,r) in enumerate(zip(GC,GR)):
        for j in range(71):
            d=np.asarray([math.cos((j+.261)*math.tau/71.),math.sin((j+.261)*math.tau/71.),0.])
            p=np.asarray([x,0.,10.48])+(.932*r)*d
            if any(hit(n,p,UP,8.03) is not None for n in JAWS):
                raise ValueError("Real closed matching eye was blocked "+str(i))
            clear.append(1)
        for z in (12.34,14.17,16.30):
            p=np.asarray([x,0.,z])
            H=must(JAWS[0],p,-DY,7.);U=must(JAWS[1],p,DY,7.)
            notch.append(float((U-H)@DY))
            if abs(H[1]+r+SEAM)>.004 or abs(U[1]-r-SEAM)>.004:
                raise ValueError(f"Actual closed opposing half eyes failed opening witness at {(i,z,H,U)}")
        for y,s,n in ((-.0,-1.,JAWS[0]),(.0,1.,JAWS[1])):
            a=(i+.326)/6.;X=x+.59*r
            p=np.asarray([X,s*r*1.41,9.93])
            if hit(n,p,UP,9.1) is None:
                raise ValueError("A visible slot was modeled as a painted eye edge")
            metal.append(1)
    for i,n in enumerate(RIMS):
        base=7.49 if i==0 else 12.981
        for z in (base+1.19,base+3.06,base+4.44):
            p=np.asarray([XC,0.,z])
            for k in range(71):
                a=(k+.137)*math.tau/71.;d=np.asarray([math.cos(a),math.sin(a),0.])
                u=must(n,p,d,9.);v=must(PIN,p,d,9.)
                gap.append(float((u-v)@d))
        for j in range(57):
            a=(j+.291)*math.tau/57.
            p=np.asarray([XC,0.,base-.211])+4.47*np.asarray([math.cos(a),math.sin(a),0.])
            if hit(n,p,UP,6.) is not None:
                raise ValueError("Hinge journal ceased to be a true bore")
            clear.append(1)
    for j in range(71):
        a=(j+.411)*math.tau/71.
        p=np.asarray([XC,0.,12.881])+7.65*np.asarray([math.cos(a),math.sin(a),0.])
        a=must(RIMS[0],p,-UP,1.15)
        b=must(RIMS[1],p,UP,1.15)
        fixed_lap.append(float(b[2]-a[2]))
    if not .174<min(gap)<=max(gap)<.192 or not .195<min(fixed_lap)<=max(fixed_lap)<.208:
        raise ValueError(f"Actual opposed rotating journal alignment changed: {min(gap),max(gap),min(fixed_lap),max(fixed_lap)}")
    p=np.asarray([-89.41,0.,14.19])
    lo=must(JAWS[0],p,-DY,4.)
    hi=must(JAWS[1],p,DY,4.)
    if not .13<hi[1]-lo[1]<.148:raise ValueError("The true neutral shoulder seam changed")
    return dict(true_cable_eye_sizes=5,measured_aperture_width_mm=notch[1::3],actual_hinge_and_open_eye_rays=len(clear),
       real_through_hinge_radial_fit_probes=len(gap),joint_clearance_mm=[min(gap),max(gap)],
       true_lap_shell_axial_probes=len(fixed_lap),journal_axial_spacing_mm=[min(fixed_lap),max(fixed_lap)],
       nearby_actual_metal_probes=len(metal),real_cutting_insulation_or_energization_modeled=False)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Separate eye jaws, two journals, spring and curved handle cores are required")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 201.74<E[0]<202.15 or not 69.88<E[1]<72.15 or not 14.70<E[2]<16.25:
        raise ValueError(f"Original layered plier extent changed: {E}")
    print("H497 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def posed(P,a):
    Q={}
    for seq in (JAWS,RIMS,SPINES,CUFFS,GRIPS,POSTS):
        for i,n in enumerate(seq):
            R=rz(-side(i)*a)
            Q[n]=tf(P[n],C-C@R.T,R)
    for n,i in ((PARK,1),(PARKPIN,1),(LOCK,0)):
        R=rz(-side(i)*a);Q[n]=tf(P[n],C-C@R.T,R)
    Q[COIL]=spring(a)
    Q[PIN]=P[PIN]
    return Q

FX=GC[2]
def inert_core(foot):
    if not foot+.34<7.34:raise ValueError("Photo sample foot would enter the fit witness")
    P=[]
    for z,r in ((foot,1.57),(foot+.34,1.68),(7.34,1.704),(15.59,1.706),
       (21.7,1.705),(28.59,1.704),(28.97,1.643),(29.38,1.434)):
        P.append(zz(z,r,FX,0.))
    return uv(loft(P))

def inert_jacket():
    P=((21.53,2.56),(21.67,2.83),(22.23,2.93),(30.91,2.94),(33.69,2.89),
       (34.61,2.66),(34.61,1.95),(34.31,1.814),(21.66,1.814),(21.53,1.918))
    return zloft(P,FX,0.,hole=True)

def muted_sample(x,y,k):
    Q=[]
    for z,r in ((.052,1.33*k),(.35,1.55*k),(4.06,1.65*k),(11.1,1.65*k),
       (14.62,1.62*k),(16.89,1.51*k),(17.29,1.39*k)):
        Q.append(zz(z,r,x,y))
    return uv(loft(Q))

def stage_data(v,P):
    a={"hero":.122,"gauge":0.,"hinge":.226,"sample":0.}[v]
    D=posed(P,a)
    z=.023-min(q[0][:,2].min() for q in D.values())
    Q={n:(tf(d,(0.,0.,z)),OWN[n]) for n,d in D.items()}
    if v=="sample":
        # Keep every gauged radius in place and trim only the nonfunctional lower photo tip.
        Q["Photo only cylindrical soft polymer example core"]=(tf(inert_core(.031-z),(0.,0.,z)),"SoftCore")
        Q["Photo only loose inert sleeve above the eye"]=(tf(inert_jacket(),(0.,0.,z)),"LooseSleeve")
        Q["Photo only spare measured solid resin sample"]=(muted_sample(-61.4,-20.42,1.21),"OtherCord")
        Q["Photo only second short solid resin sample"]=(muted_sample(-56.1,-25.47,.83),"OtherCord")
    return Q

VIEWS={
   "hero":((.127,-.304,.314),(.014,-.002,.012),.308,4,5),
   "gauge":((-.113,.002,.325),(-.062,-.001,.017),.125,4,5),
   "hinge":((.169,-.275,.290),(.005,-.005,.013),.313,4,5),
   "sample":((-.175,-.162,.235),(-.047,-.009,.019),.166,4,5)
}

def stage(s,v):
    Q={m:s.objects[n].data.materials[0] for n,m in OWN.items()}
    if v=="sample":
        Q["SoftCore"]=solid("Photo only warm natural resin core",(.524,.389,.254),.653)
        Q["LooseSleeve"]=solid("Photo only terracotta non-electric sleeve",(.412,.161,.109),.698)
        Q["OtherCord"]=solid("Photo only staged ochre resin",(.495,.301,.135),.659)
    for n in OWN:s.objects[n].hide_render=True
    for n,(d,m) in stage_data(v,parts()).items():mesh("Photo only "+n,d,Q[m])

def lights(s,v):
    L=(
      ((-.304,-.291,.382),52.5,.279,.353,(1.,.889,.753),(-.029,-.014,.016)),
      ((.360,-.125,.304),24.6,.226,.296,(.871,.938,1.),(.012,-.001,.012)),
      ((.038,.232,.337),47.3,.282,.359,(1.,.926,.766),(-.018,.016,.019)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.139,.153,.133,1.);B["Strength"].default_value=.294
    s.view_settings.exposure=-.293
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.184,.198,.173,1.)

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
