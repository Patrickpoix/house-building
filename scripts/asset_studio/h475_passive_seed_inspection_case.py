"""H475 / Dayseed, original dry seed sorting case with six clear blind wells and a passive backlight path.
Two independent sliding channels: the clear upper cover and a reversible cream/ink contrast card.
Category context: https://www.gardeners.com/products/bamboo-seed-saver-kit-3-compartments
https://seedburo.com/products/3418
The case emits no light. Photographic samples are inert sculpted shapes and a separate source of illumination.
No seal rating, storage life, plant viability or diagnostic claim.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|open|light|dark|daylight [width] [samples]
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

ASSET="H475"
WOOD="Oil-finished reddish wild cherry"
GREEN="Fennel satin almond marked carrier"
FELT="Soft cocoa rubber cork seat"
CLEAR="Softly polished clear seed wells"
LIDC="Low mint clear sliding acrylic"
IVORY="Oat white contrast face"
INK="Graphite ink neutral reverse contrast face"
BRONZE="Muting bronze latch tab"
LEFT="01 Left cherry double sliding runner"
RIGHT="02 Right cherry double sliding runner"
REAR="03 Rear positive slide stop"
MATRIXN="04 Six socket marked aperture carrier"
CELLS=tuple(f"05 {i+1} clear blind sample capsule" for i in range(6))
COVER="06 Independent clear sliding pane"
PULL="07 Bronze upper pane pull"
CARD=("08 Oat contrast side","09 Ink reverse contrast side","10 Lower card pull tab")
FEET=tuple(f"11 Quiet cork foot {i+1}" for i in range(4))
OWN={LEFT:WOOD,RIGHT:WOOD,REAR:WOOD,MATRIXN:GREEN,**dict.fromkeys(CELLS,CLEAR),COVER:LIDC,PULL:BRONZE,
     CARD[0]:IVORY,CARD[1]:INK,CARD[2]:BRONZE,**dict.fromkeys(FEET,FELT)}
XC=(-44.501,0.,44.501)
YC=(-22.583,22.583)
CTR=tuple((x,y) for y in YC for x in XC)
HX=67.893
HY=46.411
CARR=24.168
FLOOR=11.021
TOP=26.121
LIDBOTTOM=26.272
LIDTOP=28.233
CARDMID=5.061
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

GLYPHS=(
 ("01110","11011","11011","11011","11011","11011","01110"),
 ("00110","01110","00110","00110","00110","00110","01111"),
 ("01110","11011","00011","00110","01100","11000","11111"),
 ("11110","00011","00011","01110","00011","00011","11110"),
 ("00011","00111","01111","11011","11111","00011","00011"),
 ("11111","11000","11000","11110","00011","11011","01110"),
 ("01110","11000","11000","11110","11011","11011","01110"),
 ("11111","00011","00110","00110","01100","01100","01100"),
 ("01110","11011","11011","01110","11011","11011","01110"),
 ("01110","11011","11011","01111","00011","00011","01110"))
PIX=np.asarray([[[v=="1" for v in row] for row in g] for g in GLYPHS])

def small_rr(x,y,r):
    O=[]
    for j,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
      t=np.linspace(j*math.pi/2,(j+1)*math.pi/2,13)
      O.extend(np.c_[sx*(x-r)+r*np.cos(t),sy*(y-r)+r*np.sin(t)])
    return np.asarray(O)

def merge_ring(D,A,B,c):
    # Inner round profile and shared outer tile edge use independent angular samples.
    def seq(P):
        xy=P[:,:2]-c
        a=np.arctan2(xy[:,1],xy[:,0]);j=np.argsort(a)
        return P[j],a[j]
    A,a=seq(A);B,b=seq(B);i=j=0
    while i<len(A) or j<len(B):
        x=a[i] if i<len(A) else math.inf;y=b[j] if j<len(B) else math.inf
        if x<=y:
            D.face(A[(i-1)%len(A)],A[i],B[(j-1)%len(B)]);i+=1
        else:
            D.face(A[(i-1)%len(A)],B[j],B[(j-1)%len(B)]);j+=1

def atlas(d,kind=0):
    P,F,_=d;X=P[np.asarray(F)]
    if kind:
        u=.5+(X[:,:,1]+.57*X[:,:,2])/124.;v=.5+(X[:,:,0]+.219*X[:,:,2])/172.
    else:u=.5+X[:,:,0]/151.;v=.5+X[:,:,1]/102.
    return P,F,np.stack((u,v),axis=-1).reshape(-1,2)

def socket_carrier():
    D=Stitch();ns,nt=23,17
    for j,y in enumerate(YC):
      a=-HY if not j else 0.;b=HY if j else 0.
      for i,x in enumerate(XC):
        l=(-HX,-22.2505,22.2505)[i];h=(-22.2505,22.2505,HX)[i]
        X=np.linspace(l,h,ns,endpoint=False);R=np.linspace(h,l,ns,endpoint=False)
        Y=np.linspace(a,b,nt,endpoint=False);T=np.linspace(b,a,nt,endpoint=False)
        P=np.r_[np.c_[X,np.full(ns,a)],np.c_[np.full(nt,h),Y],np.c_[R,np.full(ns,b)],np.c_[np.full(nt,l),T]]
        z0=7.184
        Op=xy(P,z0);Oo=xy(P,CARR)
        Q=[xy(small_rr(w,k,r)+[x,y],z) for z,w,k,r in (
          (z0,18.06,17.95,4.72),(7.478,17.66,17.71,4.50),(8.21,17.48,17.571,4.46),
          (23.267,17.484,17.573,4.48),(23.778,17.669,17.722,4.63),(CARR,17.941,17.990,4.83))]
        for A,B in zip(Q[:-1],Q[1:]):D.join(A,B)
        merge_ring(D,Op,Q[0],(x,y));merge_ring(D,Oo,Q[-1],(x,y))
        for k in range(len(P)):
            if (k<ns and j) or (ns<=k<ns+nt and i<2) or (ns+nt<=k<2*ns+nt and not j) or (k>=2*ns+nt and i):continue
            r=(k+1)%len(Op);D.face(Op[k],Op[r],Oo[r]);D.face(Op[k],Oo[r],Oo[k])
    return atlas(D.data())

def capsule(x,y):
    Q=((8.913,15.81,15.94,4.35),(9.053,16.439,16.52,4.46),(9.428,16.998,17.08,4.52),
       (10.13,17.214,17.321,4.57),(11.593,17.247,17.357,4.64),(22.87,17.276,17.362,4.64),
       (23.732,17.276,17.362,4.65),(24.243,17.31,17.54,4.69),(24.243,18.514,18.383,5.0),
       (24.588,18.704,18.57,5.17),(25.677,18.704,18.57,5.17),(26.037,18.432,18.28,5.0),
       (TOP,18.11,18.12,4.94),(TOP,16.574,16.63,4.36),(25.918,16.199,16.26,4.26),
       (25.655,16.062,16.172,4.17),(13.052,15.982,16.101,4.15),
       (12.13,15.87,15.974,4.16),(11.417,15.513,15.64,4.03),
       (11.148,15.04,15.25,3.98),(FLOOR,14.69,14.86,3.79))
    return atlas(loft([xy(small_rr(w,h,r)+[x,y],z) for z,w,h,r in Q]))

RUN=((67.55,29.11),(67.55,30.27),(67.89,31.029),(68.47,31.405),(69.83,31.653),
     (79.59,31.653),(80.98,31.312),(81.68,30.561),(81.89,29.09),(82.003,27.94),
     (82.003,4.640),(81.72,3.719),(81.023,2.887),(79.71,2.512),
     (70.94,2.512),(69.91,2.697),(68.44,3.367),(68.43,4.021),
     (72.268,4.021),(72.268,6.231),(68.44,6.231),(68.17,6.50),
     (66.83,6.718),(66.83,7.132),(68.153,7.132),(68.174,7.813),
     (68.174,25.13),(68.33,25.889),(69.09,26.062),(72.681,26.062),(72.681,28.522),
     (69.01,28.522),(67.98,28.62))

def runner(sign):
    p=np.asarray(RUN)
    A=[]
    for y,w,h in ((-53.14,.975,.979),(-52.94,.988,.988),(-52.39,1.,1.),
                  (51.99,1.,1.),(52.92,.988,.988),(53.412,.975,.979)):
        Q=(p-[74.50,16.141])*[w,h]+[74.5,16.141]
        A.append(np.c_[Q[:,0]*sign,np.full(len(Q),y),Q[:,1]])
    D=Stitch()
    for p,q in zip(A[:-1],A[1:]):D.join(p,q)
    for q in (A[0],A[-1]):
       for f in ears(q[:,[0,2,1]]):D.face(*q[np.asarray(f)])
    return atlas(D.data(),1)

def parts():
    R={
       LEFT:runner(-1),RIGHT:runner(1),
       REAR:box(2.611,30.922,0.,51.79,158.75,5.37,1.71,.58),
       MATRIXN:socket_carrier(),
       COVER:box(LIDBOTTOM,LIDTOP,0.,-.711,144.11,97.41,5.03,.411),
       PULL:box(28.245,30.7,0.,-49.81,34.08,8.84,3.63,.75),
       CARD[0]:box(5.082,6.068,0.,-.63,143.58,97.221,5.1,.144),
       CARD[1]:box(4.054,5.040,0.,-.63,143.58,97.221,5.1,.144),
       CARD[2]:box(4.29,5.824,0.,-52.224,27.38,12.37,3.21,.38)}
    R.update({n:capsule(*c) for n,c in zip(CELLS,CTR)})
    R.update({n:box(.061,2.471,x,y,8.811,15.64,2.90,.388) for n,(x,y) in
        zip(FEET,((-75.72,-37.77),(75.72,-37.77),(-75.72,36.87),(75.72,36.87)))})
    return R

def numberplate(U,V):
    X=(U-.5)*151.;Y=(V-.5)*102.;out=np.zeros_like(X)
    for i,(a,b) in enumerate(CTR):
        x=(X-a)/.517+2.5;y=(np.where(b>0.,2.04,-.713)-Y)/.356
        cx=np.floor(x).astype(np.int32);cy=np.floor(y).astype(np.int32)
        m=(cx>=0)&(cx<5)&(cy>=0)&(cy<7)
        out[m]=np.maximum(out[m],PIX[1+i,cy[m],cx[m]])
    return out

def material_set(out):
    rng=np.random.default_rng(475229);t=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(t,t);a=lattice(rng,21);b=lattice(rng,143);c=lattice(rng,409);d=lattice(rng,611)
    gr=.69*np.sin(math.tau*(191.*V+.56*a+.38*b))+.34*np.sin(math.tau*(62.*V+.77*a+.55*d))
    pores=np.maximum(0.,-np.sin(math.tau*(127.*V+.40*a+.81*b)))**12
    M={}
    for n,col,rr,x,h in (
       (WOOD,(.399,.159,.075),.546,.171*gr+.060*a+.045*b-.135*pores,.0096*gr+.0043*d-.0133*pores),
       (GREEN,(.146,.203,.123),.608,.068*a+.072*b+.070*c,.0083*b+.0106*d),
       (FELT,(.189,.110,.067),.789,.093*a+.139*b+.107*c-.120*pores,.0175*b+.0127*d)):
        C=np.array(col,np.float32)[None,None,:]*(1.+x)[...,None]
        if n==GREEN:
            P=numberplate(U,V)[...,None]
            C=C*(1.-P)+P*np.asarray([.595,.508,.337],np.float32)
        M[n]=material(out,n,C,rr+.037*a+.022*b,h,94.)
    for n,col,rr,io,tr in ((CLEAR,(.978,.944,.855),.062,1.474,.967),(LIDC,(.941,.973,.935),.086,1.490,.968)):
        M[n]=solid(n,col,rr)
        p=M[n].node_tree.nodes["Principled BSDF"].inputs;p["Transmission Weight"].default_value=tr;p["IOR"].default_value=io
    M[IVORY]=solid(IVORY,(.598,.530,.374),.813)
    M[INK]=solid(INK,(.069,.078,.060),.759)
    M[BRONZE]=solid(BRONZE,(.466,.297,.139),.433,.672)
    return M
def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Dayseed indexed millimetric UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Dry storage with six clear blind cells and removable passive contrast panel."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (WOOD,GREEN,FELT):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    if m in (CLEAR,LIDC):
        p=next((n for n in mats[0].node_tree.nodes if n.type=="BSDF_PRINCIPLED"),None)
        if p is None:raise ValueError("A clear sample vessel or lid lost the optical shader")
        t=p.inputs["Transmission Weight"];ix=p.inputs["IOR"].default_value
        if not (t.is_linked or t.default_value>.925) or not 1.448<ix<1.524:
            raise ValueError(f"Clear inspection transmission was lost: {t.default_value}, {ix}")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=-10 if o.name==MATRIXN else 2
    if len(b.verts)-len(b.edges)+len(b.faces)!=g:raise ValueError("A real light aperture or blind cell solid was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def mechanics(M):
    def ray(n,p,d,l):return cast(M[n][1],p,d,l)
    X=np.asarray([1.,0.,0.]);Y=np.asarray([0.,1.,0.]);Z=np.asarray([0.,0.,1.])
    face=[];bottom=[];floors=[];holes=[];gap=[];rims=[];card=[];lid=[]
    for (x,y),n in zip(CTR,CELLS):
      for dx,dy in ((0.,0.),(-7.78,0.),(7.65,0.),(0.,-8.11),(0.,8.34),(-7.84,8.21),(7.72,-8.41),(-7.66,-8.33),(7.77,8.21)):
         a=np.asarray([x+dx,y+dy,0.])
         for d,z in ((Z,3.1),(-Z,26.2)):
            if ray(MATRIXN,a+z*Z,d,24.) is not None:
               raise ValueError("One of the six real inspection apertures became blind")
            holes.append(n)
         p=ray(n,a+Z*7.2,Z,4.5);q=ray(n,a+Z*26.25,-Z,16.)
         if p is None or q is None or abs(q[2]-FLOOR)>.0031:raise ValueError("A dry sample capsule lost its real blind floor")
         bottom.append(float(q[2]-p[2]))
         if ray(COVER,a+Z*24.3,Z,6.) is None:raise ValueError("A basin is no longer physically covered")
      for v in (X,-X,Y,-Y):
         p=np.asarray([x,y,17.1])
         a=ray(MATRIXN,p,v,19.1);b=ray(n,p+19.*v,-v,3.8)
         if a is None or b is None:raise ValueError("Cup does not seat within a true socket wall")
         gap.append(float((a-b)@v))
      for t in (-1.,1.):
         p=(x+t*17.492,y+.75,30.18)
         a=ray(n,p,-Z,7.);q=ray(COVER,(p[0],p[1],25.3),Z,2.)
         if a is None or q is None:raise ValueError("Capsule rim or lid enclosure roof is missing")
         rims.append(float(q[2]-a[2]))
         v=ray(MATRIXN,(x+t*18.222,y+.75,24.211),-Z,1.5)
         r=ray(n,(x+t*18.222,y+.75,23.945),Z,2.)
         if v is None or r is None:raise ValueError("Snap seat below the retaining cap is missing")
         face.append(float(r[2]-v[2]))
    if (min(bottom)<2.102 or max(bottom)>2.113 or not .195<min(gap)<max(gap)<.240
       or min(rims)<.143 or max(rims)>.160 or min(face)<.065 or max(face)>.094):
           raise ValueError(f"Blind thickness, removal tolerance or retaining coverage changed: {min(bottom),max(bottom)}, {min(gap),max(gap)}, {min(rims),max(rims)}, {min(face),max(face)}")
    for s,n in ((-1.,LEFT),(1.,RIGHT)):
        for t in np.linspace(-44.7,45.29,31):
            p=(s*71.079,t,27.141);a=ray(n,p,Z,2.9);b=ray(n,p,-Z,2.9)
            if a is None or b is None:raise ValueError("Two true wood lip faces no longer contain upper slide")
            lid.append(float(min(a[2]-LIDTOP,LIDBOTTOM-b[2])))
            p=(s*71.079,t,CARDMID);a=ray(n,p,Z,2.9);b=ray(n,p,-Z,2.9)
            if a is None or b is None:raise ValueError("Contrast card guide is now a blind cosmetic line")
            card.append(float(min(a[2]-6.068,4.054-b[2])))
        for t in (-32.11,-.2,32.4):
            a=ray(n,(s*67.53,t,7.16),-Z,1.1);b=ray(MATRIXN,(s*67.53,t,7.14),Z,1.1)
            if a is None or b is None or not .049<b[2]-a[2]<.057:raise ValueError("Carrier mounting shelf is no longer in contact")
        for z in (5.1,27.12):
            if ray(n,(s*71.1,-60.,z),Y,108.) is not None:
               raise ValueError("An open front slide track is blocked before its back stop")
    for n,x,z in ((COVER,0.,27.43),(CARD[0],0.,5.73),(CARD[1],0.,4.56)):
       p=ray(n,(x,52.1,z),-Y,5.1);q=ray(REAR,(x,47.4,z),Y,4.)
       if p is None or q is None or not 0.82<q[1]-p[1]<1.265:
           raise ValueError("Sliding plane no longer stops at the true rear case")
       floors.append(float(q[1]-p[1]))
    if min(lid)<.206 or max(lid)>.229 or min(card)<.025 or max(card)>.047:
       raise ValueError("Actual side slide registration clearance is wrong")
    return dict(six_blind_members=len(bottom)//9,physical_optical_aperture_rays=len(holes),
         actual_glass_floor_mm=[min(bottom),max(bottom)],clear_capsule_side_fit_mm=[min(gap),max(gap)],
         covered_compartment_rim_gap_mm=[min(rims),max(rims)],
         true_upper_slide_support_mm=[min(lid),max(lid)],true_lower_reversible_slide_mm=[min(card),max(card)],
         rear_stop_gap_mm=floors)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Editable Dayseed storage case inventory changed")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    z=np.ptp(np.concatenate([r[0] for r in M.values()]),axis=0)
    if not 163.92<z[0]<164.14 or not 112.71<z[1]<113.02 or not 31.49<z[2]<31.70:
        raise ValueError(f"Calibrated outer envelope (no photo markers) changed: {z}")
    print("H475 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(z))))

def sample_shape(l,w,h,j,x,y,z):
    a=np.linspace(.001,math.pi-.001,36);u=np.arange(26)*math.tau/26.
    Q=[];s=1.+.08*math.sin(j*11.09)
    for t in a:
        q=l*math.cos(t)
        r=w*math.sin(t)**(1.05+.127*math.sin(j))*s
        p=h*math.sin(t)**(.86+.059*math.cos(j))
        A=np.c_[np.full(len(u),q),r*np.cos(u)*(1.+.067*np.cos(5.*u+t)),
          p*np.sin(u)*(1.+.04*np.sin(7.*u+.75*t))]
        A[:,2]+=.08*math.sin(q*1.7+j*.18)
        Q.append(A)
    P,F,UV=loft(Q)
    a=j*1.883+math.cos(j*.77)*.38
    P=P@np.asarray([[math.cos(a),math.sin(a),0.],[-math.sin(a),math.cos(a),0.],[0.,0.,1.]])
    P[:,2]+=z+.031-P[:,2].min()
    P[:,:2]+=[x,y]
    return P,F,UV

def samples():
    kinds=((2.11,.954,.642),(1.64,1.273,.697),(2.72,1.727,.717),
       (1.22,.946,.729),(2.031,1.014,.575),(2.50,1.259,.705))
    C=((.343,.205,.090),(.459,.277,.106),(.586,.421,.230),
        (.329,.143,.073),(.143,.117,.078),(.251,.216,.126))
    for k,((x,y),(a,b,c)) in enumerate(zip(CTR,kinds)):
      T=solid(f"Photo only inert seed-like samples shade {k+1}",C[k],.712)
      rng=np.random.default_rng(k+475)
      for j in range(12):
        dx=(j%3-1)*7.198+rng.uniform(-.481,.481);dy=(j//3-1.5)*6.337+rng.uniform(-.303,.303)
        D=sample_shape(a,b,c,k*16+j,x+dx,y+dy,FLOOR)
        mesh(f"Photo only chamber {k+1} dry silhouette {j+1:02}",D,T)

VIEWS={
 "hero":((.1713937,-.2504395,.184430),(.0003937,-.0004395,.017430),.253,4,5),
 "open":((.1771622,-.2436742,.2478931),(.0031622,-.0226742,.0308931),.283,4,5),
 "light":((.0291164,-.1727006,.3357795),(.0001164,-.0007006,.0187795),.233,4,5),
 "dark":((.0291164,-.1727006,.3357795),(.0001164,-.0007006,.0187795),.233,4,5),
 "daylight":((.0659755,-.1792674,.299811),(.0019755,-.0052674,.040811),.249,4,5)
}

def photo_light():
    L=solid("Photo only external matte daylight reflector",(.547,.561,.468),.74)
    t=L.node_tree.nodes["Principled BSDF"].inputs
    t["Emission Color"].default_value=(.821,.897,.670,1.);t["Emission Strength"].default_value=1.56
    mesh("Photo only powered source below the entirely passive case",box(.013,15.196,0.,0.,147.3,99.7,3.1,.542),L)

def stage(s,v):
    if v!="hero":samples()
    if v=="open":
        for n in (COVER,PULL):s.objects[n].location=(0.,-.057,0.)
    if v=="dark":
        P=parts()
        for n in CARD:
            o=s.objects[n];m=o.data.materials[0];o.hide_render=True
            A,F,U=P[n]
            mesh("Photo only reversed "+n,(A*[-1.,1.,-1.]+[0.,0.,2*CARDMID],F,U),m)
    if v=="daylight":
        for n in (*CARD,COVER,PULL):s.objects[n].hide_render=True
        for o in s.objects:
            if o.type=="MESH":o.location=(0.,0.,.025)
        photo_light()

def lights(s,v):
    A=(
      ((-.126,-.180,.247),6.8,.121,.174,(1.,.889,.740),(-.004,-.002,.017)),
      ((.143,-.062,.126),2.27,.077,.081,(.895,.944,1.),(.004,-.012,.010)),
      ((.113,.186,.196),5.13,.103,.141,(1.,.916,.796),(.016,.006,.012)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],A):
        o.location=p;o.data.energy=w*(.58 if v=="daylight" else 1.);o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.153,.163,.138,1.);B["Strength"].default_value=.401
    s.view_settings.exposure=-.211 if v!="daylight" else -.395
    m=bpy.data.materials.get("Temporary - matte gray")
    if m:m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.228,.217,.183,1.)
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
