"""H498 / Board Linen, reusable hand sanding platen for broad flat wood coupons.
Oiled cherry palm, dark resilient sole, real wrapped replaceable paper, and two independently pivoted ends.
Form context: https://www.leevalley.com/en-us/shop/tools/hand-tools/sanders/20184-veritas-sanding-block
https://www.3m.com/3M/en_US/p/d/b10013802/
Original inert presentation and relaxed geometric fit. No abrasive grade, removal speed, dust, manufacturing or force claims.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|face|load|work [width] [samples]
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

ASSET="H498"
XJ=55.84
ZJ=22.84
PW=29.30
PT=.744
OPEN=math.radians(41.8)
A=np.arange(144)*math.tau/144.
D=np.c_[np.cos(A),np.sin(A)]
UP=np.asarray([0.,0.,1.])
DY=np.asarray([0.,1.,0.])
DX=np.asarray([1.,0.,0.])
PALM="01 Cambered continuous oil-washed cherrywood palm"
BASE="02 True rigid flat cedar-green support platen"
CUSH="03 Separate dark peat cork sole"
WEB="04 Single replaceable wrapped satin-grain paper"
SEATS=("05 Near true flat clip landing","06 Far true flat clip landing")
BRACK={(i,j):f"{'Near' if i==0 else 'Far'} {'left' if j==0 else 'right'} bored mount cheek" for i in range(2) for j in range(2)}
WINGS={(i,j):f"{'Near' if i==0 else 'Far'} {'left' if j==0 else 'right'} bored cam rocker" for i in range(2) for j in range(2)}
AXLES=("07 Near physical cross pin","08 Far physical cross pin")
TOES=("09 Near clamping toe under the movable bridge","10 Far clamping toe under the movable bridge")
UPPERS=("11 Near warm padded thumb lever","12 Far warm padded thumb lever")
WOOD="Lightly oiled sun-warmed cherry grain"
OLIVE="Olive-brown powder platen"
PAPER="Rust mineral abrasion face and flax paper backing"
PEAT="Dark porous peat cushion"
BRONZE="Soft champagne-copper clip and axle"
SPICE="Warm terracotta thumb fence"
OWN={PALM:WOOD,BASE:OLIVE,CUSH:PEAT,WEB:PAPER,**dict.fromkeys(SEATS,OLIVE),
     **dict.fromkeys(BRACK.values(),OLIVE),**dict.fromkeys(WINGS.values(),BRONZE),
     **dict.fromkeys(AXLES,BRONZE),**dict.fromkeys(TOES,BRONZE),**dict.fromkeys(UPPERS,SPICE)}
RINGS={*BRACK.values(),*WINGS.values()}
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
    p,f,u=d;C=p[np.asarray(f,int)]
    if k:
        U=.5+C[:,:,0]/119.;V=.5+(C[:,:,1]+.319*(C[:,:,2]-27.))/85.
    else:
        U=.5+C[:,:,0]/160.;V=.5+(C[:,:,1]+.41*(C[:,:,2]-10.))/111.
    return p,f,np.stack((U,V),axis=-1).reshape(-1,2)

def shell(w,h,r,t=28):
    U=[]
    for i,(a,b) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        q=i*math.pi/2.+np.linspace(0.,math.pi/2.,t)
        U.extend(np.c_[a*(w-r)+r*np.cos(q),b*(h-r)+r*np.sin(q)])
    return np.asarray(U)

def zblock(rows,x=0.,y=0.,mode=0):
    Q=[]
    for z,w,h,r in rows:
        p=shell(w,h,r)+[x,y]
        Q.append(np.c_[p,np.full(len(p),z)])
    return uv(loft(Q),mode)

def platen():
    return zblock(((4.71,63.63,31.65,6.99),(5.01,66.83,32.61,7.41),
       (5.57,67.43,33.59,7.84),(6.39,67.61,33.98,8.04),(7.73,67.75,34.10,8.21),
       (10.86,67.37,33.91,8.06),(11.59,66.51,33.37,7.81),(12.03,65.41,32.61,7.44)))

def cushion():
    return zblock(((2.40,64.39,31.33,6.31),(2.51,65.47,31.96,6.48),(2.89,66.13,32.52,6.77),
       (3.27,66.31,32.63,6.91),(4.94,66.20,32.59,6.89),(5.45,65.73,32.09,6.57),
       (5.71,64.84,31.68,6.20)))

def seat(i):
    s=2*i-1
    return zblock(((11.54,9.11,30.11,2.89),(11.77,9.53,30.34,3.01),
        (12.12,9.75,30.49,3.11),(12.69,9.72,30.51,3.13),(12.84,9.39,30.24,3.02)),s*55.81)

def palm():
    Q=[]
    s=np.sign(D)*abs(D)**.67
    for z,x,y,w,h in ((11.59,0.,-.72,40.79,26.22),(12.16,0.,-.62,41.73,26.99),
       (13.79,.13,-.61,43.03,28.03),(16.44,.26,-.75,43.11,28.24),(19.34,.38,-.84,43.38,27.99),
       (22.99,.48,-.93,42.86,26.1),(27.48,.62,-1.02,41.73,24.14),(31.83,.77,-1.18,39.83,23.74),
       (35.98,.81,-1.33,37.64,24.87),(40.05,.93,-1.58,34.70,25.19),(42.79,1.2,-1.63,31.78,24.70),
       (45.27,1.52,-1.76,28.49,23.28),(47.53,1.88,-1.88,25.60,21.22),(49.76,2.00,-1.96,21.24,18.34),
       (51.35,2.07,-2.09,16.74,14.51),(52.10,2.14,-2.14,11.83,10.23),(52.49,2.18,-2.17,6.47,5.59)):
        wave=.34*(z/52.)**2*np.sin(A*3.0+.21)
        Q.append(np.c_[x+s[:,0]*w,y+s[:,1]*(h+wave),np.full(len(s),z)])
    return uv(loft(Q),1)

def yr(y,r,x=XJ,z=ZJ):
    q=np.asarray(r);T=D*(q if q.ndim==0 else q[:,None])
    return np.c_[x+T[:,0],np.full(len(T),y),z+T[:,1]]

def yrshape(t,R):
    return np.interp(t%(math.tau),np.r_[np.arange(len(R))*math.tau/len(R),math.tau],np.r_[R,R[0]])

def bracket(i,j):
    s=2*i-1;t=2*j-1;q=np.arctan2(D[:,1],D[:,0]*s)
    outer=yrshape(q,(7.56,7.01,6.48,6.15,6.73,7.43,8.91,9.99,12.19,12.89,12.91,10.59))
    Q=((29.85,outer-.42),(30.09,outer-.13),(30.46,outer),(33.1,outer+.06),(33.47,outer-.19),
       (33.69,outer-.48),(33.69,3.51),(33.41,3.289),(30.18,3.289),(29.85,3.54))
    return uv(loft([yr(y*t,r,XJ*s) for y,r in Q],True))

def pin(i):
    s=2*i-1
    T=((-35.73,3.50),(-35.43,3.91),(-34.91,4.21),(-34.14,4.24),(-33.80,3.84),(-33.65,3.08),
       (-24.19,3.08),(24.19,3.08),(33.65,3.08),(33.80,3.84),(34.14,4.24),(34.91,4.21),
       (35.43,3.91),(35.73,3.50))
    return uv(loft([yr(y,r,XJ*s) for y,r in T]))

def wing(i,j):
    s=2*i-1;t=2*j-1;q=np.arctan2(D[:,1],D[:,0]*s)
    r=yrshape(q,(10.91,10.46,8.11,6.57,6.34,6.57,7.28,7.9,8.12,7.89,7.70,9.04))
    Q=((23.37,r-.44),(23.65,r-.12),(24.22,r),(27.47,r),(28.06,r-.17),(28.29,r-.48),
       (28.29,3.51),(28.03,3.303),(23.69,3.303),(23.37,3.52))
    return uv(loft([yr(y*t,p,XJ*s) for y,p in Q],True))

def toe(i):
    return zblock(((13.998,2.96,25.46,1.68),(14.19,3.29,25.64,1.81),(14.58,3.48,25.81,1.88),
       (15.82,3.62,25.88,2.02),(16.27,3.51,25.61,1.92),(16.51,3.16,25.29,1.68)),(2*i-1)*51.12)

def upper(i):
    return zblock(((21.97,3.44,25.73,2.82),(22.24,4.30,26.42,3.28),(22.89,4.95,26.96,3.61),
       (23.92,5.16,27.12,3.89),(24.87,5.12,27.02,3.93),(25.54,4.73,26.79,3.82),
       (25.92,4.08,26.31,3.45)),(2*i-1)*62.44)

def line(a,b,n):
    return np.linspace(a,b,n,endpoint=False)

def bez(A,B,C,D,n=56):
    a,b,c,d=map(np.asarray,(A,B,C,D));t=np.linspace(0.,1.,n,endpoint=False)[:,None];u=1.-t
    return u**3*a+3*u*u*t*b+3*u*t*t*c+t**3*d

def paper_path(opened=False):
    right=[bez((64.05,1.84),(67.63,1.84),(68.89,3.55),(68.89,6.71))]
    close=right+[
      bez((68.89,6.71),(68.89,9.92),(68.46,12.02),(66.36,13.18)),
      bez((66.36,13.18),(65.25,13.80),(62.98,13.47),(59.7,13.47)),
      line((59.7,13.47),(47.41,13.47),52),np.asarray([[47.41,13.47]])]
    final=right+[
      bez((68.89,6.71),(69.55,9.61),(74.11,12.71),(79.11,12.73)),
      bez((79.11,12.73),(87.04,13.51),(94.12,10.11),(104.62,10.18)),np.asarray([[104.62,10.18]])] if opened else close
    left=np.concatenate(close)[::-1]*[-1.,1.]
    mid=line((-64.05,1.84),(64.05,1.84),177)[1:]
    return np.concatenate([left,mid,*final])

def paper(opened=False):
    P=paper_path(opened);S=shell(PW,PT/2.,.18,7);U=np.diff(P,axis=0)
    norm=np.linalg.norm(U,axis=1)
    if min(norm)<1.e-5:raise ValueError("Repeating folded sheet witness")
    T=np.r_[U[:1],U[:-1]+U[1:],U[-1:]];T/=np.linalg.norm(T,axis=1,keepdims=True)
    N=np.c_[-T[:,1],T[:,0]]
    dist=np.r_[0.,np.cumsum(norm)];R=[];lookup={}
    for i,(p,n) in enumerate(zip(P,N)):
        C=p+S[:,1,None]*n
        Q=np.c_[C[:,0],S[:,0],C[:,1]]
        for j,q in enumerate(Q):
            a=(.5+q[1]/(2.*PW))*.463+.031+(.501 if S[j,1]>.0 else 0.)
            lookup[tuple(round(float(x),8) for x in q)]=(dist[i]/51.21,a)
        R.append(Q)
    for i in (0,-1):lookup[tuple(round(float(x),8) for x in R[i].mean(0))]=(dist[i]/51.21,.516)
    q,f,u=loft(R)
    V=np.asarray([lookup[tuple(p)] for p in q[np.asarray(f)].reshape(-1,3)])
    return q,f,V

def parts():
    return {PALM:palm(),BASE:platen(),CUSH:cushion(),WEB:paper(),**{n:seat(i) for i,n in enumerate(SEATS)},
       **{n:bracket(*ij) for ij,n in BRACK.items()},**{n:wing(*ij) for ij,n in WINGS.items()},
       **{n:pin(i) for i,n in enumerate(AXLES)},**{n:toe(i) for i,n in enumerate(TOES)},
       **{n:upper(i) for i,n in enumerate(UPPERS)}}

def material_set(out):
    rng=np.random.default_rng(498433);t=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(t,t);a=lattice(rng,17);b=lattice(rng,86);c=lattice(rng,251);d=lattice(rng,701)
    grow=np.cos(math.tau*(72.*V+.48*a+.19*b+.51*np.cos(math.tau*(.402*U+.644*V))))
    hair=np.cos(math.tau*(196.*V+.39*a+.39*b))
    grit=np.clip(.76*d+.29*c-.271,0.,2.18)
    pit=np.clip(-.89*c-.31*b-.32,0.,2.03)
    mask=np.clip((.501-V)*61.,0.,1.)
    M={}
    for n,col,r,f,h,m in (
       (WOOD,(.509,.307,.157),.542,.144*grow+.05*hair+.071*a+.039*d,.0085*grow+.0116*hair+.0081*d,.019),
       (PEAT,(.186,.155,.111),.787,.06*a+.068*b+.080*c+.071*d-.061*pit,.0093*b+.0124*c-.0091*pit,.013),
       (OLIVE,(.217,.305,.230),.571,.047*a+.044*b+.067*c+.043*d,.0092*b+.0084*c+.0097*d,.044),
       (PAPER,(.419,.233,.168),.728,.070*a+.039*b+.167*grit+.104*d,
        .0149*c+.0189*d+.0161*grit,.008)):
        K=np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None]
        if n==PAPER:
            back=np.asarray([.529,.383,.230],np.float32)[None,None,:]*(1.+.077*a+.051*b+.057*c)[...,None]
            K=K*mask[...,None]+back*(1.-mask)[...,None]
            h=h*mask+(.038*a+.0096*b+.0085*c)*(1.-mask)
            r=r+.066*mask
        q=material(out,n,K,r+.029*a+.047*c,h,367.)
        q.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=m;M[n]=q
    M[BRONZE]=solid(BRONZE,(.488,.296,.140),.473,.623)
    M[SPICE]=solid(SPICE,(.448,.205,.131),.637,.022)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Board Linen authored finish").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Hand sanding platen with independent paper. Only wood coupon and released end are staged."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (WOOD,PAPER,PEAT,OLIVE):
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

def mechanics(M):
    def hit(n,p,d,l):return cast(M[n][1],p,d,l)
    def must(n,p,d,l):
        q=hit(n,p,d,l)
        if q is None:raise ValueError("Actual surface probe missed "+n+" "+str(np.round(p,6)))
        return q
    layer=[];sole_gap=[];clip=[];axle=[];ledge=[];paper_wrap=[];openers=[]
    for x in np.linspace(-55.52,55.52,23):
        for y in np.linspace(-26.29,26.29,17):
            p=xyz(x,y,.40)
            q=must(WEB,p,UP,4.5)
            v=must(WEB,p+2.58*UP,-UP,2.8)
            r=must(CUSH,p,UP,7.)
            if abs(q[2]-1.468)>.004 or abs(v[2]-2.212)>.004:
                raise ValueError("A physically flat and continuous paper backing was lost")
            layer.append(float(v[2]-q[2]))
            sole_gap.append(float(r[2]-v[2]))
    for i in range(2):
        s=2*i-1
        for z in (5.35,6.07,6.84,7.49,8.36):
            for y in np.linspace(-27.13,27.13,16):
                p=xyz(s*59.3,y,z)
                v=must(BASE,p,s*DX,16.);r=must(WEB,p,s*DX,16.)
                paper_wrap.append(float((r-v)@DX*s))
        for x in (49.18,50.31,51.97,53.28):
            for y in np.linspace(-22.29,22.29,19):
                p=xyz(s*x,y,13.92)
                N=must(WEB,p,-UP,3.42)
                S=must(TOES[i],p,UP,4.1)
                k=must(SEATS[i],p,-UP,3.79)
                clip.append(float(S[2]-N[2]))
                ledge.append(float(N[2]-PT-k[2]))
        for j in range(2):
            t=2*j-1
            for k in range(65):
                a=(k+.293)*math.tau/65.;d=xyz(math.cos(a),0.,math.sin(a))
                for n,y in ((BRACK[i,j],31.41),(WINGS[i,j],25.93)):
                    p=xyz(s*XJ,t*y,ZJ)
                    k0=must(n,p,d,7.);v=must(AXLES[i],p,d,7.)
                    axle.append(float((k0-v)@d))
            for n,l,y in ((BRACK[i,j],4.88,28.90),(WINGS[i,j],6.33,22.21)):
                for k in range(47):
                    a=(k+.231)*math.tau/47.
                    p=xyz(s*XJ,t*y,ZJ)+3.14*xyz(math.cos(a),0.,math.sin(a))
                    if hit(n,p,t*DY,l) is not None:
                        raise ValueError("One real cam-wave bearing eye was blocked")
                    openers.append(1)
    if not .738<min(layer)<=max(layer)<.750 or not .184<min(sole_gap)<=max(sole_gap)<.192:
        raise ValueError(f"The true paper flatness and support gap are not consistent: {min(layer),max(layer),min(sole_gap)}")
    if not .147<min(clip)<=max(clip)<.168 or not .243<min(ledge)<=max(ledge)<.276:
        raise ValueError(f"Actual opposite landing edges lost their three-piece paper fit: {min(clip),max(clip),min(ledge),max(ledge)}")
    if not .194<min(axle)<=max(axle)<.235 or not .558<min(paper_wrap)<=max(paper_wrap)<1.72:
        raise ValueError(f"Actual bearing travel or folded wrap changed: {min(axle),max(axle),min(paper_wrap),max(paper_wrap)}")
    return dict(flat_sheet_and_sole_samples=len(layer),continuous_paper_thickness_mm=[min(layer),max(layer)],
       actual_flexible_sole_relief_mm=[min(sole_gap),max(sole_gap)],actual_near_and_far_folds=len(paper_wrap),
       measured_folded_wall_clearance_mm=[min(paper_wrap),max(paper_wrap)],
       circular_release_axle_clearance_count=len(axle),true_rotating_eye_open_bores=len(openers),
       flat_clip_face_samples=len(clip),actual_clip_paper_geometric_relief_mm=[min(clip),max(clip)],
       seat_to_paper_underlay_mm=[min(ledge),max(ledge)],no_sanding_removal_life_or_load_simulated=True)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Independent reusable sole, folded paper and clip eyes missing")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 138.37<E[0]<138.62 or not 71.34<E[1]<71.54 or not 50.92<E[2]<51.14:
        raise ValueError(f"Original hand sanding platen extent changed: {E}")
    print("H498 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def tf(d,T,R=None):
    p,f,u=d
    return (p if R is None else p@R.T)+np.asarray(T),f,u

def ry(a):
    c,s=math.cos(a),math.sin(a)
    return np.asarray([[c,0.,-s],[0.,1.,0.],[s,0.,c]])

def pose(P,which=-1):
    D=dict(P)
    if which<0:return D
    s=2*which-1;R=ry(-s*OPEN);C=xyz(s*XJ,0.,ZJ)
    for n in (WINGS[which,0],WINGS[which,1],TOES[which],UPPERS[which]):
        D[n]=tf(P[n],C-C@R.T,R)
    return D

def board():
    return zblock(((.022,98.91,51.28,7.37),(.28,99.37,51.71,7.59),(.83,100.16,52.31,8.03),
       (7.65,100.16,52.31,8.03),(8.24,99.69,51.9,7.86),(8.54,99.09,51.41,7.54)),x=-3.21,y=2.59,mode=1)

def stage_data(v,P):
    Q=pose(P,1 if v=="load" else -1)
    if v=="load":Q[WEB]=paper(True)
    if v=="face":
        R=ry(math.radians(146.82))
        Q={n:tf(d,(0.,0.,0.),R) for n,d in Q.items()}
    rise=.023-min(p[0][:,2].min() for p in Q.values())
    if v=="work":rise+=8.671
    Q={n:(tf(d,(0.,0.,rise)),OWN[n]) for n,d in Q.items()}
    if v=="work":Q["Photo only warm cherry surface wafer"]=(board(),"FixtureWood")
    return Q

VIEWS={
   "hero":((.161,-.282,.232),(-.001,.002,.025),.226,4,5),
   "face":((.097,-.232,.191),(.011,.003,.032),.255,4,5),
   "load":((.191,-.227,.228),(.019,-.002,.024),.264,4,5),
   "work":((.132,-.285,.212),(.002,.003,.028),.299,4,5)
}
def stage(s,v):
    Q={m:s.objects[n].data.materials[0] for n,m in OWN.items()}
    if v=="work":Q["FixtureWood"]=solid("Photo only warm cherry surface coupon",(.402,.275,.188),.656)
    for n in OWN:s.objects[n].hide_render=True
    for n,(d,m) in stage_data(v,parts()).items():mesh("Photo only "+n,d,Q[m])

def lights(s,v):
    L=(
      ((-.279,-.283,.288),43.5,.259,.315,(1.,.904,.771),(-.014,-.016,.031)),
      ((.305,-.096,.236),20.7,.216,.281,(.875,.937,1.),(.011,.002,.029)),
      ((.038,.218,.273),38.7,.271,.323,(1.,.923,.777),(-.011,.012,.034)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.139,.150,.139,1.);B["Strength"].default_value=.297
    s.view_settings.exposure=-.313
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.185,.199,.180,1.)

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
