"""H445 / Tempo, original laser-free slide presentation remote and its inert stowable receiver.
Geometry and illustrative controls only; no optical emitter, wireless functions or connector certification.
References for category: https://www.logi.com/en-us/shop/p/spotlight-presentation-remote
Laser-free stowable class: https://www.kensington.com/en-ca/p/products/control/wireless-presenter-remotes/wireless-presenter-nano-receiver/
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|dock|detail|use [px] [spp]
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION
from camera_finish import material
from lookdev import load,orient,studio


def lattice(U,V,nx,ny,seed):
    """Deterministic periodic rectangular noise sampled on an existing UV grid."""
    u=np.asarray(U[0],np.float32)*nx;v=np.asarray(V[:,0],np.float32)*ny
    x=np.floor(u).astype(np.int32);y=np.floor(v).astype(np.int32)
    a=(u-x).astype(np.float32);b=(v-y).astype(np.float32)
    a=a*a*(3.-2.*a);b=b*b*(3.-2.*b)
    n=np.random.default_rng(seed).standard_normal((ny,nx),dtype=np.float32)
    row=n[:,x%nx]*(1.-a)+n[:,(x+1)%nx]*a
    return row[y%ny]*(1.-b[:,None])+row[(y+1)%ny]*b[:,None]

ASSET="H445"
SOLE="01 Rounded lichen base"
EDGE="02 Continuous dark rim with receiver opening"
FACE="03 Olive control front with open key wells"
WOOD="04 Warm cherry palm insert"
NOSE="05 Receiver bay outside apron"
CUP="06 Deep guided dock"
STOP="07 Soft inboard dock stop"
KEYS=("08 Small blank-slide key","09 Back slide key","10 Next slide key")
SLEEVES=("11 Blank key return cushion","12 Back key return cushion","13 Next key return cushion")
LIGHT="14 Small amber indicator"
RCVR=("15 Receiver nickel sleeve","16 Receiver warm pull head","17 Receiver inert dark inner tongue")
BAS="Lichen powdered polymer"
RIM="Deep olive side seam"
OLIVE="Muted sage control face"
CHERRY="Low sheen cherry hand inset"
NICKEL="Muted blasted nickel"
COAL="Warm dark graphite"
COPPER="Baked ochre receiver head"
PAD="Dark warm rubber internal cushions"
AMBER="Small smoked honey indicator"
BLANK="Graphite blank key painted icon"
PREV="Muted celadon back key painted icon"
NEXT="Warm oat advance key painted icon"
OWN={SOLE:BAS,EDGE:RIM,FACE:OLIVE,WOOD:CHERRY,NOSE:COAL,CUP:COAL,STOP:PAD,LIGHT:AMBER,
  **{k:n for k,n in zip(KEYS,(BLANK,PREV,NEXT))},**{n:PAD for n in SLEEVES},
  **{k:n for k,n in zip(RCVR,(NICKEL,COPPER,COAL))}}
W,H=33.68,15.34
Y=tuple(-9.83+j*H for j in range(4))
FY=-53.65
CZ=8.54
CX=-.83
PRESS=(.55,.67,.73)

class Stitch:
    def __init__(self,typ="body"):self.P=[];self.F=[];self.U=[];self.I={};self.typ=typ
    def tri(self,*P):
        k=[]
        for p in P:
            q=tuple(round(float(x),8) for x in p)
            if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
            k.append(self.I[q]);x,y,z=q
            if self.typ=="key":
                j=int(np.argmin(abs(np.array(Y[:3])-y)))
                a=(x/([8.99,12.93,19.47][j]))+.5;b=(y-Y[j])/([8.80,11.50,12.90][j])+.5
            elif self.typ=="wood":a=x/31.+.5;b=(y+33.)/30.+.5
            else:a=x/37.+.5;b=y/109.+.5
            self.U.append((a,b))
        self.F.append(tuple(k))
    def join(self,A,B,closed=True):
        for i in range(len(A) if closed else len(A)-1):
            j=(i+1)%len(A)
            self.tri(A[i],A[j],B[j]);self.tri(A[i],B[j],B[i])
    def cap(self,A,flip):
        c=np.mean(A,axis=0)
        for i in range(len(A)):
            j=(i+1)%len(A)
            self.tri(c,A[j] if flip else A[i],A[i] if flip else A[j])
    def data(self):return np.asarray(self.P),self.F,self.U

def rr(w,h,r):
    v=[]
    for j,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        a=np.linspace(j*math.pi/2,(j+1)*math.pi/2,17)
        v.extend(np.c_[x*(w/2-r)+r*np.cos(a),y*(h/2-r)+r*np.sin(a)])
    return np.asarray(v)

def loft(R,closed=False,typ="body"):
    c=Stitch(typ)
    for a,b in zip(R[:-1],R[1:]):c.join(a,b)
    if closed:c.join(R[-1],R[0])
    else:c.cap(R[0],True);c.cap(R[-1],False)
    return c.data()

def xy(A,z):
    return np.c_[A,np.broadcast_to(z,len(A))]

def xz(A,y,x=CX,z=CZ):
    return np.c_[A[:,0]+x,np.full(len(A),y),A[:,1]+z]

def warp(A):
    x,y=A.T
    return np.c_[x*(1.-.071*(y/55.)**2)+.81*np.sin(y/34.)+.29*np.sin(y/15.),y]

def outer_rr(w,h,r):
    P=[]
    for j,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        k=r if j<2 else min(r,w/2-11.88)
        a=np.linspace(j*math.pi/2,(j+1)*math.pi/2,17)
        P.extend(np.c_[x*(w/2-k)+k*np.cos(a),y*(h/2-k)+k*np.sin(a)])
    return np.asarray(P)

def sole():
    return loft([xy(warp(outer_rr(w,h,r)),z) for z,w,h,r in (
         (0.,27.84,93.39,9.49),(.22,29.92,96.50,10.11),(1.39,34.81,104.23,11.16),
         (3.57,36.39,107.02,11.73),(4.62,36.68,107.27,11.80),(5.16,36.30,106.55,11.65))])

def gapped(w,h,r,x):
    A=warp(outer_rr(w,h,r));y=-h/2
    return np.r_[[[CX+x,y]],A[51:],A[:51],[[CX-x,y]]]

def edge():
    s=Stitch()
    R=[xy(gapped(w,h,r,9.94),z) for w,h,r,z in (
       (36.42,107.19,11.83,4.27),(37.41,108.01,12.1,4.85),(37.83,108.26,12.23,7.91),
       (37.57,108.07,12.19,11.95),(36.58,107.47,11.80,13.76),(34.20,105.74,11.22,14.07),
       (32.41,103.29,10.57,13.72),(32.34,103.12,10.50,4.32))]
    for a,b in zip(R,np.roll(R,-1,axis=0)):s.join(a,b,False)
    s.cap([a[0] for a in R],True);s.cap([a[-1] for a in R],False)
    return s.data()

def angles(w,h,n=80):
    a=list(np.arange(n)*math.tau/n)
    a.extend(math.atan2(y,x)%math.tau for x in (-w/2,w/2) for y in (-h/2,h/2))
    a=np.asarray(sorted({round(float(v),12) for v in a}))
    return np.c_[np.cos(a),np.sin(a)]

A=angles(W,H)
E=angles(20.86,9.88)
def rect(A,w,h):
    return A/(np.max(abs(A)/[w/2,h/2],axis=1)[:,None])

def oval(A,w,h,p=3.28):
    return A/(np.sum(abs(A/[w/2,h/2])**p,axis=1)**(1/p))[:,None]

def deck_curve(x,y):
    return 15.31+1.06*np.exp(-((y-10.)/31.)**2)-.78*(x/17.)**2+.028*x

OPEN=((8.66,8.64,4.2),(12.53,11.42,3.63),(19.47,13.,3.55),(2.67,1.76,3.15))
def face():
    b=Stitch();Q=rect(A,W,H)
    floor=12.46
    for j,y in enumerate(Y):
        F=Q+[0.,y];B=xy(F,floor);T=xy(F,deck_curve(*F.T))
        s=oval(A,*OPEN[j])+[0.,y]
        U=xy(s,deck_curve(*s.T)-.035)
        S=xy(s*[.987,1.]+[0.,0.],deck_curve(*s.T)-.186)
        u=xy(s*[.987,1.]+[0.,0.],floor)
        b.join(T,U);b.join(U,S);b.join(S,u);b.join(u,B)
        for i in range(len(Q)):
            k=(i+1)%len(Q)
            if abs(Q[i,0]-Q[k,0])<1.e-6 and abs(abs(Q[i,0])-W/2)<1.e-6:
                b.tri(T[i],B[i],B[k]);b.tri(T[i],B[k],T[k])
    for sign,y in ((-1.,Y[0]),(1.,Y[-1])):
        end=Q[abs(Q[:,1]-sign*H/2)<1.e-6]
        end=end[np.argsort(end[:,0])]+[0.,y]
        line=end[:,0]
        yf=y+sign*H/2
        spec=((-17.50,1.,0.,0.),(-34.7,.992,-.38,.0),(-44.7,.956,-.74,-.36),
             (-49.02,.846,-.96,-.49),(-52.19,.680,-1.35,-.75),(-53.0,.505,-1.64,-.84)) if sign<0 else (
             (42.86,1.,0.,0.),(46.93,.968,-.57,.13),(50.36,.812,-.82,.20),(52.56,.615,-1.26,.25))
        # First fold shares every exact boundary point of the pressed deck.
        spec=((yf,1.,0.,0.),)+spec[1:]
        T=[xy(end,deck_curve(*end.T))];B=[xy(end,floor)]
        for y,t,delta,dx in spec[1:]:
            q=np.c_[line*t+dx,np.full(len(line),y)]
            T.append(xy(q,deck_curve(*q.T)+delta));B.append(xy(q,floor))
        for i in range(len(T)-1):
            b.join(T[i],T[i+1],False);b.join(B[i+1],B[i],False)
            for j in (0,-1):
                b.tri(T[i][j],B[i][j],B[i+1][j]);b.tri(T[i][j],B[i+1][j],T[i+1][j])
        b.join(T[-1],B[-1],False)
    return b.data()

def wood():
    R=[]
    for w,h,r,a in ((27.58,28.89,7.51,-.60),(28.05,29.35,7.69,-.17),(27.99,29.31,7.62,.284),
                    (27.46,28.86,7.45,.617),(26.17,27.22,7.24,.846)):
        Q=rr(w,h,r)+[-.36,-33.14]
        R.append(xy(Q,deck_curve(*Q.T)-.48+a))
    return loft(R,False,"wood")

def key(j):
    u,v,p=OPEN[j];y=Y[j];R=[]
    for w,h,q in ((u-.92,v-.93,-2.77),(u-.68,v-.64,-2.58),(u-.65,v-.63,.17),
                 (u-.77,v-.79,.69),(u-1.26,v-1.32,.95)):
        Q=oval(A,w,h,p)+[0.,y]
        R.append(xy(Q,deck_curve(*Q.T)+q))
    return loft(R,False,"key")

def seat(j):
    u,v,_=OPEN[j]
    return loft([xy(rr(u+a,v+a,2.52)+[0.,Y[j]],z)
        for a,z in ((-1.41,4.89),(-.95,5.24),(-.79,9.6),(-2.22,12.8),(-2.73,14.56))])

def light():
    Q=oval(A,2.67,1.76)+[0.,Y[-1]]
    return loft([xy((Q-[0,Y[-1]])*k+[0,Y[-1]],deck_curve(*Q.T)+q) for q,k in (
          (-.95,.81),(-.78,1.066),(.016,1.008),(.146,.817),(.187,.68))])

def apron():
    a=rect(E,20.86,9.88)
    b=oval(E,13.66,6.12,5.3)
    return loft([xz(a,FY-.00),xz(a,FY+1.59),xz(b,FY+1.59),xz(b,FY+.00)],True)

def cup():
    R=[]
    for w,h,y in ((14.27,6.83,FY+.08),(14.70,7.28,FY+.56),(14.62,7.19,FY+15.26),
                  (14.20,6.98,FY+17.38),(13.79,6.67,FY+17.68),(12.77,5.31,FY+17.68),
                  (12.68,5.23,FY+17.29),(12.83,5.31,FY+2.65),(12.96,5.53,FY+.58),
                  (13.25,5.70,FY+.081)):
        R.append(xz(oval(E,w,h,5.25),y))
    return loft(R,True)

def stop():
    return loft([xz(oval(E,w,h,4.1),FY+t) for w,h,t in (
           (11.7,5.13,15.95),(12.58,5.77,16.21),(13.60,6.90,17.02),(13.76,6.98,18.63),(13.63,6.77,18.97))])

def receiver():
    collar=[]
    for w,h,t in ((12.19,4.48,-.73),(12.22,4.51,-.38),(12.16,4.49,13.31),(11.92,4.29,13.81),
                  (11.49,3.82,13.81),(11.37,3.67,13.40),(11.46,3.67,-.36),(11.49,3.78,-.73)):
        collar.append(xz(oval(E,w,h,5.35),FY+t))
    head=[]
    for w,h,t in ((13.66,6.51,-5.77),(15.42,8.16,-5.36),(16.16,8.37,-4.12),(16.22,8.24,-1.20),
                  (15.12,7.64,-.78),(12.14,4.47,-.67),(11.63,4.16,-.18)):
        head.append(xz(oval(E,w,h,4.25),FY+t))
    tab=[]
    for w,h,t in ((10.76,1.83,-.58),(10.80,1.86,-.22),(10.79,1.64,12.74),(10.16,1.23,13.18)):
        tab.append(xz(oval(E,w,h,4.52),FY+t,z=CZ-.67))
    return [loft(collar,True),loft(head),loft(tab)]

def parts():
    return {SOLE:sole(),EDGE:edge(),FACE:face(),WOOD:wood(),NOSE:apron(),CUP:cup(),STOP:stop(),
      **{n:key(j) for j,n in enumerate(KEYS)},**{n:seat(j) for j,n in enumerate(SLEEVES)},LIGHT:light(),
      **{n:d for n,d in zip(RCVR,receiver())}}

def solid(n,c,r,m=0):
    d=bpy.data.materials.new(n);d.use_nodes=True;d.diffuse_color=(*c,1.)
    i=d.node_tree.nodes["Principled BSDF"].inputs
    i["Base Color"].default_value=(*c,1.);i["Roughness"].default_value=r;i["Metallic"].default_value=m
    return d

def mat_set(out):
    q=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(q,q)
    A=lattice(U,V,151,149,244);B=lattice(U,V,387,364,580)
    X=lattice(U,V,36,18,702);L=lattice(U,V,19,112,872)
    d=U-.47
    grain=np.sin(math.tau*(28*U+4.7*X+1.8*L+.4*V))
    warm=np.array((.326,.144,.064),np.float32)[None,None,:]*(1.+.16*grain+.067*L+.035*B)[...,None]
    S={}
    S[CHERRY]=material(out,CHERRY,warm,.53+.072*grain+.048*B,.010*grain+.0049*B,126.)
    for n,c,r,ink in (
        (BAS,(.241,.302,.244),.648,None),(OLIVE,(.184,.240,.181),.603,None),
        (BLANK,(.080,.108,.082),.664,(.70,.656,.484)),(PREV,(.324,.423,.341),.632,(.075,.115,.079)),
        (NEXT,(.579,.452,.285),.620,(.126,.167,.107))):
        F=np.asarray(c,np.float32)[None,None,:]*(1.+.066*A+.045*B+.018*X)[...,None]
        if ink is not None:
            if n==BLANK:
                outer=(abs(U-.5)<.21)&(abs(V-.5)<.158)
                inner=(abs(U-.5)<.157)&(abs(V-.5)<.110)
                m=(outer&~inner)|((abs(V-(.86-.71*U))<.028)&(abs(U-.5)<.204))
            else:
                g=1. if n==NEXT else -1.
                arm=(abs(V-.5)<.035)&(abs(d)<.239)
                m=arm|((abs(V-.5)<.203)&(abs((U-.5)-g*(.218-abs(V-.5)*.83))<.040))
            F=F*(1.-m[...,None]*.96)+np.array(ink,np.float32)*m[...,None]*.96
        S[n]=material(out,n,F,r+.036*A+.023*B,.0027*B+.0008*A,122.)
    for n,c,r,m in ((RIM,(.105,.139,.116),.592,.15),(NICKEL,(.559,.511,.386),.365,.73),
        (COAL,(.076,.103,.083),.638,.08),(COPPER,(.288,.142,.065),.619,.18),
        (PAD,(.080,.116,.083),.769,0.),(AMBER,(.541,.291,.084),.439,.05)):
        S[n]=solid(n,c,r,m)
    i=S[AMBER].node_tree.nodes["Principled BSDF"].inputs
    i["Emission Color"].default_value=(.60,.31,.080,1.);i["Emission Strength"].default_value=.105
    return S

def mesh(n,d,m,soft=False):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Bad topology "+n)
    q.materials.append(m);q.uv_layers.new(name="Tempo authored UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:f.material_index=0;f.use_smooth=soft
    b=bmesh.new();b.from_mesh(q);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(q);b.free();q.update()
    o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o)
    return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from project root")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    S=mat_set(out)
    for n,d in parts().items():
        o=mesh(n,d,S[OWN[n]],n in (SOLE,EDGE,WOOD,RCVR[1],LIGHT))
        if n in KEYS:
            j=KEYS.index(n)
            o.shape_key_add(name="Basis");k=o.shape_key_add(name="Press inward")
            for p in k.data:p.co.z-=PRESS[j]*.001
            k.value=0.
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
         export_normals=True,export_texcoords=True,export_apply=False,export_morph=True)

def inspect(o,m,fmt,shift=(0,0,0)):
    slots=[s.material for s in o.material_slots]
    if len(slots)!=1 or slots[0] is None or slots[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material or UV "+o.name)
    if fmt=="blend" and m in (BAS,OLIVE,CHERRY,BLANK,PREV,NEXT):
        I=[n.image for n in slots[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(I)<3 or not all(i.packed_file and min(i.size)>=2048 for i in I):raise ValueError("Missing two-k material")
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());q=e.to_mesh();b=bmesh.new();b.from_mesh(q)
    b.transform(Matrix.Translation(Vector(shift)*.001)@o.matrix_world);e.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    if any(not e.is_manifold or not e.is_contiguous for e in b.edges) or any(p.calc_area()<1.e-14 for p in b.faces) or b.calc_volume(signed=True)<=0:
        raise ValueError("Broken physical solid "+o.name)
    P=np.asarray([tuple(v.co) for v in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(p)*.001,Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def mechanics(M,ACTION,PULLED):
    S,A=M[SOLE];X,B=M[EDGE];G,C=M[FACE];J=M[WOOD][1];N=M[NOSE][1];P=M[CUP][1];F=M[STOP][1]
    if not (36.7<np.ptp(X[:,0])<38.17 and 108.11<np.ptp(X[:,1])<108.40):raise ValueError("Wrong hand scale")
    if not (A.overlap(B) and B.overlap(C) and J.overlap(C) and N.overlap(B) and N.overlap(A) and
        N.overlap(P) and P.overlap(F) and M[LIGHT][1].overlap(C)):
        raise ValueError("Floating grip surface, bay or light")
    key_travel=[]
    for i,n in enumerate(KEYS):
        V,K=M[n];U,K1=ACTION[n];T=M[SLEEVES[i]][1]
        z=float(V[:,2].max()-U[:,2].max())
        if abs(z-PRESS[i])>.005 or C.overlap(K) or C.overlap(K1) or not (T.overlap(K) and T.overlap(K1) and T.overlap(A)):
            raise ValueError("Key obstructed or missing spring land "+n)
        x=(0.,Y[i],20.)
        if cast(K,x,(0,0,-1),6.) is None or cast(C,x,(0,0,-1),6.) is not None:
            raise ValueError("No open button well")
        key_travel.append(z)
    r0,r1,r2=(M[n][1] for n in RCVR)
    if not r0.overlap(r1) or not r1.overlap(r2):raise ValueError("Receiver parts not seated")
    for T in [r0,r1,r2]+[PULLED[n,s][1] for n in RCVR for s in (4.,9.,16.,22.)]:
        if any(T.overlap(Q) for Q in (A,B,C,N,P,F)):raise ValueError("Receiver cannot slide freely")
    n=0
    for dx in (-5.,-3.1,0.,3.1,5.):
        for dz in (-1.54,-.74,.0,.74,1.54):
            p=(CX+dx,FY-3.,CZ+dz)
            if any(cast(Q,p,(0,1,0),18.75) is not None for Q in (A,B,C,N,P)):
                raise ValueError("Receiver bay is not a long open pocket")
            q=cast(F,p,(0,1,0),22.)
            if q is None or not 15.94<q[1]-FY<17.05:raise ValueError("Missing receiver bay end stop")
            n+=1
    # Positive pocket depth and parked receiver-to-stop clearance are physically distinct.
    parked_mm=float(M[RCVR[0]][0][:,1].max()-FY)
    if not 13.78<parked_mm<13.85:raise ValueError("Receiver parked against its wrong end")
    return n,key_travel,parked_mm

def audit(out,fmt):
    sc=load(out,ASSET,fmt);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(O)!=set(OWN):raise ValueError("Unexpected render objects or missing remote parts")
    M={n:inspect(o,OWN[n],fmt) for n,o in O.items()}
    A={}
    for n in KEYS:
        o=O[n]
        if not o.data.shape_keys or not o.data.shape_keys.key_blocks.get("Press inward"):raise ValueError("Page key action missing")
        k=o.data.shape_keys.key_blocks["Press inward"]
        if abs(k.value)>1.e-8:raise ValueError("Parked copy keys must be raised")
        k.value=1.;bpy.context.view_layer.update();A[n]=inspect(o,OWN[n],fmt)
        k.value=0.;bpy.context.view_layer.update()
    P={(n,s):inspect(O[n],OWN[n],fmt,(0,-s,0)) for n in RCVR for s in (4.,9.,16.,22.)}
    rays,k,d=mechanics(M,A,P)
    r=dict(status="passed",format=fmt,solids=len(O),actual_open_receiver_rays=rays,
           key_travel_mm=k,actual_receiver_test_positions_mm=[0,4,9,16,22],insertion_depth_mm=d,
           scope="Inert presentation accessory geometry, no laser or electronics.")
    with (out/("h445-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(r,f,indent=2)
    print(json.dumps(r),flush=True)

def slide_cards():
    tones=((.514,.435,.285),(.587,.517,.365),(.708,.642,.485))
    M=[solid("Photo only aged slide sheet "+str(j),c,.919) for j,c in enumerate(tones)]
    for j in range(3):
        center=np.array([-51.8+j*2.49,4.65+j*3.72])
        R=[xy(rr(73.,52.,2.0)+center,z) for z in (.2+j*.38,.43+j*.38)]
        mesh("Photo only storyboard page "+str(j),loft(R),M[j])
    c=solid("Photo only muted slide ink",(.081,.166,.128),.89)
    d=solid("Photo only rust slide ink",(.375,.183,.077),.87)
    for j,(x,y,w,h,m) in enumerate(((-49.,5.,15.,19.,c),(-33.,3.7,13.,17.,d),(-64.,18.,40.,2.3,c),
      (-64.,13.7,24.,1.3,c),(-58.,-8.6,34.,2.4,c),(-66.,-12.8,20.,1.6,c))):
        a=rr(w,h,min(w,h,.76)/2.6)+[x,y]
        mesh("Photo only storyboard ink "+str(j),loft([xy(a,.426+2*.38),xy(a,.44+2*.38)]),m)

VIEWS={
    "hero":((.124382,-.131865,.153691),(.000382,-.001865,.008691),.132),
    "dock":((.120388,-.194994,.115121),(.011388,-.019994,.010121),.138),
    "detail":((.036,-.026,.153),(0.,.008,.015),.082),
    "use":((.117008,-.069278,.221515),(-.020992,.006722,.008515),.186),
}
def lights(sc):
    L=(
      ((-.155,-.077,.220),3.74,.106,.089,(1.,.900,.773),(0.,-.008,.006)),
      ((.178,-.167,.089),2.88,.078,.100,(.879,.951,1.),(.011,-.016,.011)),
      ((.158,.155,.150),2.60,.078,.091,(1.,.864,.723),(0.,.008,.011)))
    for o,(p,w,a,b,c,q) in zip([o for o in sc.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    b=sc.world.node_tree.nodes["Background"].inputs;b["Color"].default_value=(.105,.132,.124,1.);b["Strength"].default_value=.39
    sc.view_settings.exposure=-.18
    G=bpy.data.materials.get("Temporary - matte gray")
    if G:G.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.241,.211,.165,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ASSET,fmt)
    if view=="dock":
        s=Matrix.Translation((.019,-.026,-.004))
        for n in RCVR:sc.objects[n].matrix_world=s@sc.objects[n].matrix_world
    if view=="use":
        slide_cards();sc.objects[KEYS[-1]].data.shape_keys.key_blocks["Press inward"].value=1.
    cam=studio(sc);lights(sc)
    p,t,z=VIEWS[view];cam.location=p;orient(cam,t);cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.001
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.render.resolution_percentage=100
    sc.cycles.samples=int(spp);sc.render.image_settings.file_format="PNG";sc.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=sys.argv[sys.argv.index("--")+1:]
    out=directory(a[0]);cmd=a[1]
    if cmd=="build":build(out)
    elif cmd=="audit" and len(a)==3 and a[2] in ("blend","glb"):audit(out,a[2])
    elif cmd=="render" and len(a) in (4,5,6) and a[2] in ("blend","glb") and a[3] in VIEWS:render(out,*a[2:])
    else:raise ValueError(__doc__)
