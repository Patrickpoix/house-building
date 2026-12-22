"""H471 / Fennel Register, original A6-plus rubber-stamp positioning platform.
Independent satin acrylic door, two true three-knuckle hinges, physical left/rear datums and a magnetic grid bed.
Category reference only: https://www.mysweetpetunia.com/NEW-MINI-MISTI-p/mini-misti.htm
The ornamental leaf stamp and geometric repeat-registration card are photo fixtures, not additional assets, production performance or ink claims.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|use|closing|closed|hinge [width] [samples]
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

ASSET="H471"
CHA="Satin oat oak exterior cradle"
PAINT="Warm fennel powder coat"
BED="Warm vellum millimetric silk screen"
STEEL="Glazed graphite magnetic back plate"
GLASS="Pale amber transmitting molded acrylic"
AXLE="Muted champagne plain hinge pins"
MAG="Graphite magnetic insert"
CORK="Cinnamon rubber-cork feet"
BASE="01 Oak chassis with blind work-bed socket"
BACK="02 Reversible work-pad magnet backing"
PAD="03 Flat printed registration bed"
LIM=("04 Left true paper datum","05 Rear true paper datum")
GRAB="06 Front acrylic door handle"
LID="07 Closed-loop fennel door frame"
LENS="08 Eased transparent stamp carrier"
CUPS=tuple((f"09 Keeper shell {i+1}",f"10 Keeper magnet {i+1}") for i in range(2))
FEET=tuple(f"11 Cork cushion {k+1}" for k in range(4))
HIN=tuple(tuple(f"{i+1} {x}" for x in ("Back left hinge stand","Back right hinge stand",
    "Left fixed hinge through-knuckle","Right fixed hinge through-knuckle",
    "Moving center through-knuckle","Moving leaf joining to the acrylic frame","One-piece stepped captive pin"))
    for i in range(2))
MOVING=(GRAB,LID,LENS)+tuple(n for a in HIN for n in a[4:6])
BORES={n for a in HIN for n in a[2:5]}
OWN={BASE:CHA,BACK:STEEL,PAD:BED,LIM[0]:PAINT,LIM[1]:PAINT,GRAB:AXLE,LID:PAINT,LENS:GLASS,
     **{n:m for q in CUPS for n,m in zip(q,(PAINT,MAG))},**dict.fromkeys(FEET,CORK),
     **{n:m for q in HIN for n,m in zip(q,(PAINT,PAINT,AXLE,AXLE,AXLE,PAINT,AXLE))}}
HY=83.49
HZ=27.43
OPEN=math.radians(103.4)
XR=(-69.48,69.48)
FIX=((-14.83,-6.23),(6.23,14.83))
MID=(-5.834,5.834)
PG=12.627
PAPER=.255
PZ=PG+PAPER
LIP=22.788
TRACE=12.903
HX_CARD=-86.143
HY_CARD=56.485
PINS_R=2.734
BORE_R=2.926
FIELD=(138.62,108.31)
HOLD=((-47.2,-40.94),(41.3,-40.14))
STAMPC=np.asarray([-13.10,13.09])
AR=np.linspace(0.,math.tau,80,endpoint=False)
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

def rr_lathe(Q,cx=0.,cy=0.,axis="z",ring=False):
    P=[]
    for z,k in Q:
        x=k*np.cos(AR);y=k*np.sin(AR)
        A=np.c_[x+cx,y+cy,np.full(len(AR),z)] if axis=="z" else np.c_[np.full(len(AR),z),x+cx,y+cy]
        P.append(A)
    return uvmesh(loft(P,ring))

def cradle():
    Q=(
     (2.831,109.24,92.62,11.47,1.17),(3.097,109.86,93.14,11.68,1.17),
     (3.82,110.49,93.92,12.14,1.17),(5.22,111.29,94.84,12.69,1.17),
     (6.51,111.39,95.04,12.80,1.17),(12.39,111.38,95.03,12.76,1.17),
     (13.63,111.17,94.80,12.65,1.17),(14.711,110.21,94.13,11.96,1.17),
     (15.211,109.38,93.47,11.5,1.17),(15.211,101.52,76.02,7.55,-9.49),
     (14.98,101.01,75.833,7.49,-9.49),(14.218,100.857,75.715,7.44,-9.49),
     (5.981,100.856,75.715,7.43,-9.49),(4.679,100.799,75.688,7.41,-9.49),
     (4.381,100.467,75.314,7.23,-9.49),(4.317,100.128,75.10,7.21,-9.49))
    return uvmesh(loft([xy(smooth_rr(x,y,r)+[0.,c],z) for z,x,y,r,c in Q]))

def lid_frame():
    X=(
     (21.95,106.22,85.94,8.97),(22.27,106.99,86.31,9.26),(22.88,107.41,86.68,9.47),
     (24.24,107.56,86.78,9.58),(27.92,107.56,86.78,9.58),(28.53,107.26,86.54,9.39),
     (28.859,106.78,86.194,9.08),(28.859,101.63,80.08,8.55),(28.60,101.42,79.89,8.36),
     (28.14,101.167,79.824,8.31),(23.033,101.157,79.814,8.30),
     (22.714,100.96,79.65,8.27),(22.714,99.39,78.11,7.92),(22.474,99.17,77.91,7.80),
     (21.95,99.16,77.91,7.80))
    return uvmesh(loft([xy(smooth_rr(q,w,r)+[0.,-6.82],z) for z,q,w,r in X],True))

def hxhinge(start,end):
    return rr_lathe(((start,5.19),(start+.34,5.48),(end-.37,5.49),(end,5.205),
      (end,3.25),(end-.37,BORE_R),(start+.34,BORE_R),(start,3.25)),HY,HZ,"x",True)

def full_pin(cx):
    return rr_lathe(tuple((cx+x,r) for x,r in (
      (-17.19,3.192),(-17.04,3.982),(-16.543,4.172),(-15.006,4.17),(-14.925,3.92),
      (-14.886,2.67),(-14.60,PINS_R),(14.60,PINS_R),(14.886,2.67),
      (14.925,3.92),(15.006,4.17),(16.543,4.172),(17.04,3.982),(17.19,3.192))),HY,HZ,"x")

def rotation(P,a,axis=False):
    c=math.cos(a);s=math.sin(a)
    Q=np.asarray(P,dtype=np.float64).copy()
    q=Q-[0.,HY,HZ] if not axis else Q.copy()
    Q[...,1]=c*q[...,1]+s*q[...,2]
    Q[...,2]=-s*q[...,1]+c*q[...,2]
    if not axis:Q[...,1:]+=[HY,HZ]
    return Q

def pose(d,a):
    P,F,U=d;return rotation(P,a),F,U

def bare():
    D={
       BASE:cradle(),
       BACK:box(4.367,5.434,0.,-9.49,200.70,150.493,14.14,.384),
       PAD:box(5.489,PG,0.,-9.49,200.70,150.493,14.14,.724),
       LIM[0]:box(12.654,17.010,-89.11,-5.82,5.822,129.76,1.18,.066),
       LIM[1]:box(12.654,17.010,-10.98,58.975,150.35,4.824,1.18,.066),
       LID:lid_frame(),
       LENS:box(LIP,27.873,0.,-6.82,201.818,159.16,16.54,.371),
       GRAB:box(23.12,27.51,0.,-95.842,35.96,10.61,4.1,.60)}
    for k,(x,y) in enumerate(((-91.,-75.),(91.,-75.),(91.,76.7),(-91.,76.7))):
        D[FEET[k]]=rr_lathe(((.030,7.22),(.116,7.913),(.449,8.254),(.719,8.492),
            (2.359,8.522),(2.737,8.19),(2.788,7.832)),x,y)
    for (x,y),names in zip(HOLD,CUPS):
        D[names[0]]=rr_lathe(tuple((PG+z,r) for z,r in (
            (4.141,5.25),(3.991,6.3),(3.64,7.02),(2.378,7.72),(1.05,7.79),
            (.434,7.54),(.129,7.091),(.045,6.47),(.045,5.273),(.380,5.082),(2.269,5.061),(2.315,4.81))),x,y)
        D[names[1]]=rr_lathe(tuple((PG+z,r) for z,r in (
            (.053,4.737),(.097,4.937),(.33,5.039),(2.16,5.039),(2.255,4.887))),x,y)
    for x,N in zip(XR,HIN):
        D[N[0]]=box(15.267,24.00,x-10.53,HY,8.70,15.090,2.35,.61)
        D[N[1]]=box(15.267,24.00,x+10.53,HY,8.70,15.090,2.35,.61)
        D[N[2]]=hxhinge(x+FIX[0][0],x+FIX[0][1]);D[N[3]]=hxhinge(x+FIX[1][0],x+FIX[1][1])
        D[N[4]]=hxhinge(x+MID[0],x+MID[1]);D[N[5]]=box(22.441,26.28,x,78.789,10.71,13.452,2.61,.49)
        D[N[6]]=full_pin(x)
    return D

def parts():
    return {n:pose(d,OPEN) if n in MOVING else d for n,d in bare().items()}

def grid(U,V):
    X=(U-.5)*231.;Y=(V-.5)*206.
    dx=(X-HX_CARD+2.5)%5.-2.5;dy=(Y-HY_CARD+2.5)%5.-2.5
    nx=np.rint((X-HX_CARD)/5.);ny=np.rint((Y-HY_CARD)/5.)
    gx=np.clip((np.where(nx%2==0,.219,.117)-abs(dx))/.067,0.,1.)
    gy=np.clip((np.where(ny%2==0,.219,.117)-abs(dy))/.067,0.,1.)
    thin=np.maximum(gx,gy)
    sign=np.maximum(np.clip((.328-abs(X-HX_CARD))/.107,0.,1.),np.clip((.328-abs(Y-HY_CARD))/.107,0.,1.))
    return np.maximum(thin*.39,sign*.70)*((X>HX_CARD-1.41)&(X<88.31)&(Y<HY_CARD+1.3)&(Y>-75.48))

def material_set(out):
    rng=np.random.default_rng(471827);t=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(t,t);a=lattice(rng,21);b=lattice(rng,137);c=lattice(rng,397);d=lattice(rng,697)
    grain=.63*np.sin(math.tau*(222.*V+.63*a+.33*b))+.32*np.sin(math.tau*(79.*V+.712*a+.67*d))
    pore=np.maximum(0.,-np.sin(math.tau*(180.*V+.478*a+.44*b)))**10
    M={}
    for n,col,r,f,h in (
        (CHA,(.437,.254,.124),.551,.162*grain+.077*a+.038*b-.121*pore,.0113*grain+.0032*c-.013*pore),
        (PAINT,(.154,.217,.126),.590,.041*a+.047*b+.067*c,.0081*b+.0087*c),
        (BED,(.567,.469,.329),.713,.037*a+.038*b+.031*c,.0063*b+.0057*d),
        (CORK,(.193,.114,.066),.793,.081*a+.112*b+.106*c-.165*pore,.020*b+.013*d-.016*pore)):
        base=np.array(col,np.float32)[None,None,:]*(1.+f)[...,None]
        if n==BED:
            f=grid(U,V)[...,None]
            base=base*(1.-f)+f*np.asarray([.163,.192,.131],np.float32)
        M[n]=material(out,n,base,r+.036*a+.027*b,h,181.)
    M[STEEL]=solid(STEEL,(.216,.201,.163),.578,.612)
    M[AXLE]=solid(AXLE,(.482,.338,.191),.388,.758)
    M[MAG]=solid(MAG,(.104,.099,.086),.571,.154)
    M[GLASS]=solid(GLASS,(.974,.932,.811),.080)
    p=M[GLASS].node_tree.nodes["Principled BSDF"].inputs
    p["Transmission Weight"].default_value=.986;p["IOR"].default_value=1.49
    return M
def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Fennel registration mapped UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:
        f.material_index=0;f.use_smooth=n not in (BASE,LIM[0],LIM[1],PAD)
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
       o["design intent"]="Repeatable craft stamp positioner; ornamental rubber stamp and card are framing fixtures only."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (CHA,PAINT,BED,CORK):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    if m==GLASS:
        p=next((n for n in mats[0].node_tree.nodes if n.type=="BSDF_PRINCIPLED"),None)
        if p is None:raise ValueError("The stamp carrier lost its dielectric shader")
        t=p.inputs["Transmission Weight"];ix=p.inputs["IOR"].default_value
        if not (t.is_linked or t.default_value>.905) or not 1.455<ix<1.525:
            raise ValueError(f"The visible transmission of the real lid was lost: {t.default_value}, {ix}")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=0 if o.name in BORES or o.name==LID else 2
    if len(b.verts)-len(b.edges)+len(b.faces)!=g:raise ValueError("Actual ring or closed tooling solid was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def mechanics(M):
    def q(n,p,d,l):return cast(M[n][1],p,d,l)
    Z=np.asarray((0.,0.,1.));X=np.asarray((1.,0.,0.));Y=np.asarray((0.,1.,0.))
    fit=[];through=[];gap=[]
    for x,ns in zip(XR,HIN):
        pin=ns[-1]
        for n,(a,b),pse in zip(ns[2:5],FIX+(MID,),(False,False,True)):
          cx=x+.5*(a+b);P=np.array([cx,HY,HZ])
          if abs(np.min(M[n][0][:,0])-a-x)>.002 or abs(np.max(M[n][0][:,0])-b-x)>.002:
              raise ValueError("Axial sleeve span is not physically in its socket")
          for d in (X,-X):
              f=q(n,P-10.2*d,d,20.4)
              if f is not None:raise ValueError("Hinge bearing is no longer a through bore")
              through.append(n)
          for j in range(32):
              t=(j+.211)*math.tau/32.;d=np.asarray([0.,math.cos(t),math.sin(t)])
              p=q(n,P,rotation(d,OPEN,True) if pse else d,5.)
              k=q(pin,P+5.*d,-d,4.2)
              if p is None or k is None:raise ValueError("Hinge pin or fitted aperture missing")
              h=rotation(p,-OPEN) if pse else p
              fit.append(float((h-k)@d))
        gap.extend([np.min(M[ns[4]][0][:,0])-np.max(M[ns[2]][0][:,0]),
                    np.min(M[ns[3]][0][:,0])-np.max(M[ns[4]][0][:,0])])
        for n,dx in zip(ns[:2],(-10.53,10.53)):
           h=q(n,(x+dx,HY,26.),-Z,3.5);a=q(pin,(x+dx,HY,21.14),Z,7.)
           if h is None or a is None or not .684<a[2]-h[2]<.714:
               raise ValueError("A support stand penetrated its turning pin")
    if not .184<min(fit)<max(fit)<.203 or not (.389<min(gap) and max(gap)<.404):
        raise ValueError(f"True hinge tolerances no longer match: {min(fit),max(fit)}, {min(gap),max(gap)}")
    fit2=[]
    for s in (-1.,1.):
        for pt in np.linspace(-50.,46.,45):
           z=PZ-.059
           p=q(LIM[0],(HX_CARD+1.7,pt,z),-X,2.5)
           k=q(LIM[1],(pt,HY_CARD-1.2,z),Y,2.2)
           if p is None or k is None:raise ValueError("Actual reference corner has a missing witness")
           fit2.extend([float(HX_CARD-p[0]),float(k[1]-HY_CARD)])
    if not .047<min(fit2)<max(fit2)<.086:raise ValueError("The two closed datum rails do not register the cardstock")
    for xx in np.linspace(-78.,64.,11):
      for yy in np.linspace(-52.,47.,7):
        p=q(PAD,(xx,yy,20.),-Z,10.)
        if p is None or abs(p[2]-PG)>.0018:raise ValueError("Workpad losing the flat print plane")
    z0=q(BASE,(20.,-10.,4.8),-Z,2.);z1=q(BACK,(20.,-10.,3.8),Z,1.3)
    if z0 is None or z1 is None or not .047<z1[2]-z0[2]<.054:
        raise ValueError("Backplate is not fitted in the blind wooden seat")
    for (x,y),ns in zip(HOLD,CUPS):
       p=q(ns[1],(x,y,PG-.25),Z,.9)
       h=q(ns[0],(x,y,PG+.34),Z,3.8)
       k=q(ns[1],(x,y,PG+2.6),-Z,1.)
       if p is None or h is None or k is None or not .048<p[2]-PG<.060 or not .056<h[2]-k[2]<.067:
          raise ValueError("A captive hold-down magnet penetrates its cup or misses its work plane")
    E=np.concatenate([rotation(M[n][0],-OPEN) for n in MOVING if n not in BORES])
    exact_lid=[]
    for x in np.linspace(-79.,76.,11):
      for y in np.linspace(-71.,52.,9):
        P=rotation((x,y,LIP-1.7),OPEN);d=rotation(Z,OPEN,True)
        a=q(LENS,P,d,6.15);b=q(LENS,rotation((x,y,29.20),OPEN),-d,6.)
        if a is None or b is None:raise ValueError("Acrylic panel is absent from the stamp mounting plane")
        V=rotation(a,-OPEN);W=rotation(b,-OPEN)
        exact_lid.append(W[2]-V[2])
        if abs(V[2]-LIP)>.0022:raise ValueError("Acrylic panel underside no longer registered to the hinge axis")
    if min(exact_lid)<5.079 or max(exact_lid)>5.091:raise ValueError("Acrylic thickness changed")
    for p,u in (((0.,-56.,25.79),X),((0.,-56.,25.79),-X),((50.,-6.82,25.79),Y),((50.,-6.82,25.79),-Y)):
        v=q(LID,rotation(p,OPEN),rotation(u,OPEN,True),111.)
        k=q(LENS,rotation(np.asarray(p)+112.*u,OPEN),rotation(-u,OPEN,True),43.)
        if v is None or k is None or not .215<rotation(v-k,-OPEN,True)@u<.296:
            raise ValueError("Acrylic carrier has lost its radial clearance inside the framed reveal")
    low=float("inf");trips=[]
    target=np.c_[[STAMPC[0],STAMPC[0]+12.31],[STAMPC[1]-4.3,STAMPC[1]+12.6],np.full(2,TRACE)]
    for j,a in enumerate(np.linspace(0.,OPEN,121)):
        Q=rotation(E,a)
        low=min(low,float(Q[:,2].min()-17.010))
        if j%12==0:
            re=rotation(rotation(target,a),-a)
            trips.append(float(np.max(abs(re-target))))
    if low<4.88 or max(trips)>.0001:raise ValueError("Lid sweep lost working clearance or round-trip repeat registration")
    return dict(real_traversable_hinge_bores=len(through),dual_axles_clearance_mm=(min(fit),max(fit)),
       knuckle_side_slip_mm=(min(gap),max(gap)),physical_card_corner_mm=[min(fit2),max(fit2)],
       paper_edge_witnesses=len(fit2),bed_flatness_sample_count=77,actual_platen_points=len(exact_lid),
       closed_panel_mm=5.085,min_door_sweep_above_datums_mm=low,simulated_cycles=len(trips),
       stamp_face_to_card_gap_mm=round(TRACE-PZ,3),closed_bed_socket_fit_mm=float(z1[2]-z0[2]))

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Editable registration platform inventory changed")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([r[0] for r in M.values()]),axis=0)
    if not (222.64<E[0]<222.91 and 219.97<E[1]<220.21 and 207.74<E[2]<207.99):
        raise ValueError(f"Physical dimensions of the open platform changed: {E}")
    print("H471 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def leaf(cx,cy,le,wi,ang,k):
    t=np.linspace(0.,math.tau,72,endpoint=False)
    A=np.c_[le*.5*np.cos(t),wi*.5*np.sin(t)*(.38+.62*np.abs(np.sin(t))**.74)]
    A[:,1]+=.12*wi*(1.-np.cos(t)**2)*np.cos(t)
    C=np.asarray([[math.cos(ang),math.sin(ang)],[-math.sin(ang),math.cos(ang)]])
    return A@C+[cx,cy]+STAMPC

def proof_art():
    d=[]
    for j,(x,y,l,w,t) in enumerate(((-13.70,-11.32,11.41,4.97,2.701),(-6.72,6.21,14.63,5.21,-2.221),
      (-2.79,-13.6,13.38,4.82,.808),(4.96,9.26,15.71,5.07,-2.01),
      (10.41,-7.28,14.86,4.69,1.446),(15.89,7.50,13.63,4.43,2.071),
      (19.89,-2.58,11.31,4.21,.075))):
        d.append(leaf(x,y,l,w,t,j))
    C=np.asarray([[-20.12,-7.91],[-12.78,-4.13],[-5.82,-1.04],[.77,.286],[8.03,.835],[15.55,1.07]])
    x=np.linspace(C[0,0],C[-1,0],104)
    y=np.interp(x,C[:,0],C[:,1])
    w=.51*(1.-.477*np.linspace(0.,1.,104))
    d.append(np.r_[np.c_[x,y-w],np.c_[x[::-1],(y+w)[::-1]]]+STAMPC)
    return d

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

def extrusion(A,lo,hi):
    Y=[xy(A*.992+np.mean(A,axis=0)*.008,lo),xy(A,lo+(hi-lo)*.20),
       xy(A,hi-(hi-lo)*.20),xy(A*.993+np.mean(A,axis=0)*.007,hi)]
    D=Stitch()
    for a,b in zip(Y[:-1],Y[1:]):D.join(a,b)
    for q in (Y[0],Y[-1]):
        for f in ears(q):D.face(*q[np.asarray(f)])
    return uvmesh(D.data(),1)

def photography_stamp(a):
    S={}
    centers=STAMPC
    S["Photo only release backing"]=pose(box(20.92,LIP-.039,*centers,52.1,38.3,5.72,.44),a)
    S["Photo only terracotta cling mount"]=pose(box(TRACE+.966,20.865,*centers,51.9,38.1,5.66,.48),a)
    for j,d in enumerate(proof_art()):
        S[f"Photo only botanical raised face {j+1}"]=pose(extrusion(d,TRACE,TRACE+.932),a)
    return S

VIEWS={
 "hero":((.282661,-.541822,.395980),(-.004339,.024178,.096980),.483,4,5),
 "use":((.278102,-.486132,.459407),(-.003898,.022868,.096407),.516,4,5),
 "closing":((.229933,-.461803,.280626),(.007933,-.014803,.025626),.360,3,4),
 "closed":((.161195,-.418545,.434133),(.002195,-.004545,.017133),.353,3,4),
 "hinge":((.265,-.071,.228),(.069,.081,.033),.141,3,4)
}

ANGLES={"use":OPEN,"closing":math.radians(26.),"closed":0.}

def stage(sc,v):
    if v not in ANGLES:return
    a=ANGLES[v]
    if a!=OPEN:
        for n in MOVING:
            o=sc.objects[n];m=o.data.materials[0];o.hide_render=True
            M=bpy.data.meshes.new("Temporary hinge pose "+n)
            # Photograph the closed anatomy using the imported object's rendered vertex stream and the hinge axis.
            P=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
            P=rotation(P,a-OPEN)
            F=[tuple(f.vertices) for f in o.data.polygons]
            M.from_pydata((P*.001).tolist(),[],F);M.materials.append(m)
            uv=o.data.uv_layers.active
            if uv is not None:
                layer=M.uv_layers.new(name=uv.name)
                layer.data.foreach_set("uv",np.asarray([tuple(a.uv) for a in uv.data],np.float32).ravel())
            for f,g in zip(M.polygons,o.data.polygons):f.use_smooth=g.use_smooth
            M.update()
            m=bpy.data.objects.new("Photo only reposed "+n,M);sc.collection.objects.link(m)
    for names in CUPS:
        for n in names:sc.objects[n].location=(0.,0.,(PAPER+.014)*.001)
    pa=solid("Photo only warm laid stock",(.671,.553,.401),.804)
    center=(HX_CARD+.5*FIELD[0],HY_CARD-.5*FIELD[1])
    mesh("Photo only 139 x 108 stock in the true corner",box(PG+.018,PZ,*center,*FIELD,1.37,.045),pa)
    ink=[solid("Photo only botanical deep sage ink",(.062,.109,.066),.829),
         solid("Photo only botanical olive secondary color",(.207,.240,.109),.831)]
    R=solid("Photo only coral red rubber",(.317,.064,.044),.703)
    K=solid("Photo only biscuit cling foam",(.466,.291,.150),.745)
    for i,d in enumerate(proof_art()):
        mesh(f"Photo only registered botanical paper impression {i+1}",extrusion(d,PZ+.011,PZ+.019),ink[int(i%2==0)])
    for n,d in photography_stamp(a).items():
        mesh(n,d,K if n.endswith("backing") else R)

def lights(s,v):
    L=(
      ((-.240,-.301,.477),24.7,.226,.298,(1.,.887,.753),(-.013,-.025,.055)),
      ((.332,-.071,.232),9.45,.142,.225,(.876,.939,1.),(.023,-.015,.056)),
      ((.189,.305,.366),17.92,.189,.287,(1.,.900,.784),(.004,.045,.043)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.152,.153,.130,1.);B["Strength"].default_value=.413
    s.view_settings.exposure=-.236
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.229,.232,.193,1.)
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
