"""H451 / Hearth Chroma, original twelve-hue artist's harmony dial.
This is a mechanical painted color-reference aid: illustrative colors and color relationships,
not calibrated pigments or a predictor of paint mixtures. Geometric windows expose the fixed swatches.
Category: https://colorwheelco.com/buy-now/product/creative-color-wheel/
Color-theory context: https://goldenartistcolors.com/inspiration/digital-color-wheel
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|face|detail|use [px] [spp]
"""
import json,math,re,sys
from pathlib import Path
import collections
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ASSET="H451"
FIX="01 Fixed twelve hue and three tone dial"
ROT="02 Rotating ivory window selector"
AXLE="03 Warm brass shouldered pivot"
WASH="04 Low friction center washer"
BASE="05 Recessed toasted cork foot"
PIN="06 Knurled index pull head"
PAD="07 Pressed relief finger grip"
COLORMAT="Hearth matte color swatch print"
MASKMAT="Warm ivory selector ink"
BRASS="Soft antique brass"
CUSH="Warm dark cork"
SAGE="Deep olive rotor thumb pad"
POLY="Soft grey low friction washer"
OWN={FIX:COLORMAT,ROT:MASKMAT,AXLE:BRASS,WASH:POLY,BASE:CUSH,PIN:BRASS,PAD:SAGE}
D=math.tau/12.
FACEZ,BOTTOM=6.18,2.18
TOPZ,LOWZ=10.52,7.80
PINR=21.7
PINJ=3
GUARD=2.42
SLOTS={(0,3):(39.65,4.22,7.84,"shade"),(0,4):(50.75,3.92,9.46,"hue"),
       (0,5):(60.90,3.75,10.25,"tint"),(4,4):(50.75,3.83,8.45,"triad A"),
       (6,4):(50.75,4.01,8.91,"opposite"),(8,4):(50.75,3.83,8.45,"triad B")}
NAMES=("CRIMSON","VERMILION","ORANGE","AMBER","YELLOW","CITRUS","LEAF","JADE","BLUE","IRIS","VIOLET","MULBERRY")
SWATCH=np.array(((.659,.128,.102),(.756,.245,.103),(.823,.365,.116),(.840,.519,.091),
       (.848,.664,.165),(.631,.642,.219),(.329,.514,.246),(.185,.499,.390),
       (.197,.361,.564),(.302,.289,.529),(.451,.276,.513),(.579,.211,.392)),np.float32)

class Stitch:
    def __init__(self):
        self.P=[];self.F=[];self.U=[];self.I={}
    def tri(self,*q):
        ids=[]
        for p in q:
            a=tuple(round(float(v),8) for v in p)
            if a not in self.I:self.I[a]=len(self.P);self.P.append(a)
            ids.append(self.I[a])
            self.U.append((.5+a[0]/179.,.5+a[1]/179.))
        self.F.append(tuple(ids))
    def join(self,A,B,loop=True):
        for i in range(len(A) if loop else len(A)-1):
            j=(i+1)%len(A);self.tri(A[i],A[j],B[j]);self.tri(A[i],B[j],B[i])
    def cap(self,A):
        c=np.mean(A,axis=0)
        for j in range(len(A)):self.tri(c,A[j],A[(j+1)%len(A)])
    def data(self):
        P=np.asarray(self.P);F=np.asarray(self.F,np.int32);U=np.asarray(self.U).reshape(-1,3,2)
        E={};adj=[[] for _ in F]
        for j,(a,b,c) in enumerate(F):
            for x,y in ((a,b),(b,c),(c,a)):
                k=(min(x,y),max(x,y))
                if k not in E:E[k]=(j,x<y)
                else:
                    if E[k] is None:raise ValueError("Nonmanifold source edge")
                    i,s=E[k];flip=s==(x<y);adj[i].append((j,flip));adj[j].append((i,flip));E[k]=None
        if any(e is not None for e in E.values()):raise ValueError("A disk has an open boundary")
        state={0:False};todo=[0]
        for i in todo:
            for j,f in adj[i]:
                s=state[i]^f
                if j not in state:todo.append(j);state[j]=s
                elif state[j]!=s:raise ValueError("Nonorientable source")
        if len(todo)!=len(F):raise ValueError("A source component is disconnected")
        k=np.array([state[j] for j in range(len(F))])
        F[k]=F[k][:,[0,2,1]];U[k]=U[k][:,[0,2,1],:]
        A=P[F];v=np.einsum("ij,ij->i",A[:,0],np.cross(A[:,1],A[:,2])).sum()/6.
        if abs(v)<1.e-8:raise ValueError("Zero volume patch")
        if v<0.:F=F[:,[0,2,1]];U=U[:,[0,2,1],:]
        return P,F.tolist(),U.reshape(-1,2)

def xy(P,z):
    return np.c_[P,np.broadcast_to(z,len(P))]

def grid(j,r1,r2,n=17):
    a=(j-.5)*D;b=(j+.5)*D
    def arc(r,a,b):t=np.linspace(a,b,n,endpoint=False);return np.c_[r*np.cos(t),r*np.sin(t)]
    def edge(a,r,x):q=np.linspace(r,x,n,endpoint=False);return np.c_[q*np.cos(a),q*np.sin(a)]
    return np.r_[arc(r1,a,b),edge(b,r1,r2),arc(r2,b,a),edge(a,r2,r1)]

def section(Q,j,r,rad,tan,p=2.4):
    a=j*D;u=np.array([math.cos(a),math.sin(a)]);v=np.array([-math.sin(a),math.cos(a)])
    C=u*r;X=Q-C
    T=np.c_[X@u,X@v]
    Z=T/(np.sum(abs(T/[rad,tan])**p,axis=1)**(1/p))[:,None]
    return C+Z[:,0,None]*u+Z[:,1,None]*v

def disk(top):
    R=(4.11,16.0,27.1,33.7,45.6,55.9,65.9) if top else (3.81,14.8,28.4,87.92)
    U,L=(TOPZ,LOWZ) if top else (FACEZ,BOTTOM)
    s=Stitch()
    for j in range(12):
        for i,(ra,rb) in enumerate(zip(R[:-1],R[1:])):
            Q=grid(j,ra,rb)
            A=xy(Q,U);B=xy(Q,L)
            if top and (j,i) in SLOTS:
                r,p,q,_=SLOTS[j,i]
                a=section(Q,j,r,p,q,2.56);b=section(Q,j,r,p*.919,q*.958,2.56)
                k=[A,xy(a,U),xy(b,U-.43),xy(b,L+.31),xy(a,L),B]
                for x,y in zip(k[:-1],k[1:]):s.join(x,y)
            elif top and (j,i)==(PINJ,1):
                a=section(Q,j,PINR,2.31,2.31,2.);b=section(Q,j,PINR,2.075,2.075,2.)
                k=[A,xy(a,U),xy(b,U-.32),xy(b,L+.21),xy(a,L),B]
                for x,y in zip(k[:-1],k[1:]):s.join(x,y)
            elif not top and i==1:
                S=section(Q,j,PINR,2.78,2.78,2.)
                T=section(Q,j,PINR,2.36,2.36,2.)
                W=section(Q,j,PINR,2.24,2.24,2.)
                k=[A,xy(S,U),xy(T,5.83),xy(T,4.96),xy(W,4.46)]
                for x,y in zip(k[:-1],k[1:]):s.join(x,y)
                s.cap(k[-1]);s.cap(B)
            else:s.cap(A);s.cap(B)
            # Close central bore/rim, leaving all inter-cell and inter-sector edges precisely shared.
            for j0 in range(len(Q)):
                j1=(j0+1)%len(Q)
                if (i==0 and (j0<=16)) or (i==len(R)-2 and (34<=j0<=50)):
                    s.tri(A[j0],B[j0],B[j1]);s.tri(A[j0],B[j1],A[j1])
    return s.data()

def lathe(R,x=0.,y=0.,ring=False,detail=112):
    A=np.arange(detail)*math.tau/detail
    B=np.c_[np.cos(A),np.sin(A)]
    O=[]
    for z,r,k in R:
        d=r+np.cos(A*12)*k
        O.append(xy(B*d[:,None]+[x,y],z))
    S=Stitch()
    for a,b in zip(O[:-1],O[1:]):S.join(a,b)
    if ring:S.join(O[-1],O[0])
    else:S.cap(O[0]);S.cap(O[-1])
    return S.data()

def rr(w,h,r):
    q=[]
    for i,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(i*math.pi/2,(i+1)*math.pi/2,16)
        q.extend(np.c_[x*(w/2-r)+r*np.cos(t),y*(h/2-r)+r*np.sin(t)])
    return np.asarray(q)

def thumb():
    B=Stitch()
    A=[]
    t=math.radians(227.)
    M=np.array(((math.cos(t),-math.sin(t)),(math.sin(t),math.cos(t))))
    for w,h,r,z in ((8.0,18.6,3.7,10.37),(8.7,19.7,4.08,10.43),(8.8,19.6,4.09,11.16),(7.8,18.1,3.77,11.34)):
        A.append(xy((rr(w,h,r)+[60.44,0.])@M.T,z))
    for a,b in zip(A[:-1],A[1:]):B.join(a,b)
    B.cap(A[0]);B.cap(A[-1])
    return B.data()

def parts():
    return {
        FIX:disk(False),ROT:disk(True),AXLE:lathe(((2.83,3.45,0.),(3.04,3.85,0.),(3.49,3.97,0.),
          (5.38,3.98,0.),(5.70,3.81,0.),(10.39,3.80,0.),(10.63,4.04,0.),(10.64,6.11,0.),
          (10.90,7.29,0.),(11.52,7.36,.079),(12.72,7.15,.080),(13.20,6.73,.052),(13.48,5.97,.002))),
        WASH:lathe(((6.08,8.27,0.),(6.24,8.60,0.),(7.49,8.50,0.),(7.74,8.12,0.),
               (7.74,3.92,0.),(7.47,3.90,0.),(6.36,3.92,0.),(6.08,3.99,0.)),ring=True),
        BASE:lathe(((0.,84.13,0.),(.17,85.59,0.),(.59,86.96,0.),(1.44,87.04,0.),(2.32,86.91,0.))),
        PIN:lathe(((4.72,1.40,0.),(4.93,1.75,0.),(6.58,1.76,0.),(10.77,1.75,0.),
                   (11.06,2.48,0.),(11.34,3.59,.18),(12.20,3.78,.23),(13.25,3.69,.20),(13.77,3.36,.19)),y=PINR),
        PAD:thumb()}

FONT={
 "A":"01110 10001 10001 11111 10001 10001 10001","B":"11110 10001 10001 11110 10001 10001 11110",
 "C":"01111 10000 10000 10000 10000 10000 01111","D":"11110 10001 10001 10001 10001 10001 11110",
 "E":"11111 10000 10000 11110 10000 10000 11111","F":"11111 10000 10000 11110 10000 10000 10000",
 "G":"01110 10001 10000 10111 10001 10001 01111","H":"10001 10001 10001 11111 10001 10001 10001",
 "I":"111 010 010 010 010 010 111","J":"00111 00010 00010 00010 10010 10010 01100",
 "K":"10001 10010 10100 11000 10100 10010 10001","L":"10000 10000 10000 10000 10000 10000 11111",
 "M":"10001 11011 10101 10101 10001 10001 10001","N":"10001 11001 10101 10011 10001 10001 10001",
 "O":"01110 10001 10001 10001 10001 10001 01110","P":"11110 10001 10001 11110 10000 10000 10000",
 "Q":"01110 10001 10001 10001 10101 10010 01101","R":"11110 10001 10001 11110 10100 10010 10001",
 "S":"01111 10000 10000 01110 00001 00001 11110","T":"11111 00100 00100 00100 00100 00100 00100",
 "U":"10001 10001 10001 10001 10001 10001 01110","V":"10001 10001 10001 10001 10001 01010 00100",
 "W":"10001 10001 10001 10101 10101 11011 10001","X":"10001 10001 01010 00100 01010 10001 10001",
 "Y":"10001 10001 01010 00100 00100 00100 00100","Z":"11111 00001 00010 00100 01000 10000 11111",
 "1":"010 110 010 010 010 010 111","2":"01110 10001 00001 00110 01000 10000 11111",
 "-":"000 000 000 111 000 000 000"}
GL={k:v.split() for k,v in FONT.items()}

class Ink:
    def __init__(self,U,V,C):
        self.X=(U-.5)*179.;self.Y=(V-.5)*179.;self.C=C
        self.u=U[0];self.v=V[:,0]
    def box(self,x,y,r,angle,col,sx=1.):
        ww=r*2.31
        ix=np.flatnonzero(abs(self.X[0]-x)<ww)
        iy=np.flatnonzero(abs(self.Y[:,0]-y)<ww)
        if not len(ix) or not len(iy):return
        i=slice(iy[0],iy[-1]+1);j=slice(ix[0],ix[-1]+1)
        A=self.X[i,j]-x;B=self.Y[i,j]-y;a=math.cos(angle);b=math.sin(angle)
        d=np.maximum(abs(a*A+b*B)/sx,abs(-b*A+a*B))
        w=np.clip((r-d)*12.2+.43,0.,1.)
        self.C[i,j]=self.C[i,j]*(1.-w[...,None])+col*w[...,None]
    def word(self,k,x,y,s,angle,col,center=True):
        C=np.array(col,np.float32)
        totals=sum(3.75 if v==" " else len(GL[v][0])+1.22 for v in k)
        u=-(totals-1.22)/2 if center else 0.
        a=math.cos(angle);b=math.sin(angle)
        for ch in k:
            if ch==" ":u+=3.75;continue
            for i,row in enumerate(GL[ch]):
                for j,v in enumerate(row):
                    if v=="1":
                        h=(u+j)*s;l=(3-i)*s
                        self.box(x+a*h-b*l,y+b*h+a*l,s*.465,angle,C)
            u+=len(GL[ch][0])+1.22

def print_faces(U,V,grain):
    X=(U-.5)*179.;Y=(V-.5)*179.
    r=np.hypot(X,Y);a=np.arctan2(Y,X)
    i=(np.floor(a/D+.5).astype(np.int32))%12
    mid=np.mod(a+D*.5,D)-D*.5
    Tone=SWATCH[i]
    C=np.ones(X.shape+(3,),np.float32)*np.array((.688,.609,.466),np.float32)
    D1=np.ones(X.shape+(3,),np.float32)*np.array((.728,.664,.522),np.float32)
    band=np.zeros(X.shape,np.float32)
    for lo,hi,mode in ((34.3,45.6,"shade"),(45.6,55.9,"hue"),(55.9,66.02,"tint"),(67.08,82.3,"rim")):
        q=((r>lo+.34)&(r<hi-.34)&(abs(mid)<D*.5-.016))
        color=Tone if mode in ("rim","hue") else (Tone*.60 if mode=="shade" else (Tone*.57+np.array([.811,.751,.611])*.43))
        C[q]=color[q];band[q]=1.
    for k in (31.72,66.62,84.04):
        p=abs(r-k)<.287
        C[p]=(.278,.242,.166)
    for k,w in ((30.02,.27),(32.30,.24),(64.24,.255)):
        p=abs(r-k)<w
        D1[p]=(.318,.227,.128)
    guide=(abs(mid)<.012)&(r>82.44)&(r<86.75)
    C[guide]=(.322,.244,.145)
    a0=Ink(U,V,C);a1=Ink(U,V,D1)
    for j,l in enumerate(NAMES):
        ang=j*D; q=ang-math.pi/2
        if math.cos(q)<0:q+=math.pi
        a0.word(l,74.9*math.cos(ang),74.9*math.sin(ang),.447,q,(.899,.842,.688) if j not in (2,3,4,5) else (.140,.161,.116))
    a1.word("HEARTH",0.,-13.1,.828,0.,(.112,.169,.123))
    a1.word("CHROMA",0.,-22.9,.572,0.,(.156,.188,.126))
    a1.word("SHADE",39.65,9.319,.464,0.,(.221,.167,.095))
    a1.word("HUE",50.75,10.511,.477,0.,(.221,.167,.095))
    a1.word("TINT",60.90,10.713,.462,0.,(.221,.167,.095))
    a1.word("OPPOSITE",-50.75,-9.8,.444,0.,(.121,.212,.159))
    for j,n in ((4,"TRIAD A"),(8,"TRIAD B")):
        ang=j*D;u=np.array([math.cos(ang),math.sin(ang)]);v=np.array([-math.sin(ang),math.cos(ang)])
        p=44.*u-8.2*v
        a1.word(n,p[0],p[1],.418,ang-math.pi/2,(.121,.207,.135))
    for j in (0,4,6,8):
        ang=j*D;u=np.array([math.cos(ang),math.sin(ang)])
        for rr0 in np.arange(7.5,30.,1.11):
            q=u*rr0;a1.box(*q,.225,ang,np.array((.375,.262,.132),np.float32),1.68)
    for A0 in (C,D1):A0[:]*=(1.+.045*grain)[...,None]
    return C,D1

def solid(n,c,r,m=0.):
    M=bpy.data.materials.new(n);M.use_nodes=True;M.diffuse_color=(*c,1.)
    q=M.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1.);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return M

def surfaces(out):
    rng=np.random.default_rng(53451)
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u)
    p=lattice(rng,21);q=lattice(rng,138);b=lattice(rng,361)
    F,M=print_faces(U,V,.72*p+.28*q)
    g=np.sin(math.tau*(32*V+1.14*p)+.13*U)
    C=np.array((.274,.172,.083),np.float32)[None,None,:]*(1+.149*p+.103*q+.079*b)[...,None]
    return {COLORMAT:material(out,COLORMAT,F,.73+.032*p+.022*b,.0015*q+.00044*b,174.),
            MASKMAT:material(out,MASKMAT,M,.68+.043*p+.031*q,.0036*g+.00118*b,135.),
            CUSH:material(out,CUSH,C,.764+.043*p+.024*q,.0054*q+.0021*b,176.),
            BRASS:solid(BRASS,(.462,.307,.129),.412,.654),
            SAGE:solid(SAGE,(.152,.232,.162),.624,0.),
            POLY:solid(POLY,(.102,.112,.092),.633,0.)}

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid source "+n)
    q.materials.append(M);q.uv_layers.new(name="Hearth Chroma authored UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:f.material_index=0;f.use_smooth=n in (AXLE,WASH,PIN,BASE)
    q.update()
    o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o)
    return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from project root")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    A=surfaces(out)
    for n,d in parts().items():
        o=mesh(n,d,A[OWN[n]])
        if n in (PIN,ROT,PAD):o["coaxial dial degrees per step"]=30.
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                      export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,n,fmt):
    S=[k.material for k in o.material_slots]
    if len(S)!=1 or S[0] is None or S[0].name!=n or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong print or UV "+o.name)
    if fmt=="blend" and n in (COLORMAT,MASKMAT,CUSH):
        I=[q.image for q in S[0].node_tree.nodes if q.type=="TEX_IMAGE" and q.image]
        if len(I)<3 or not all(i.packed_file and min(i.size)>=2048 for i in I):raise ValueError("Missing packed print")
    ob=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ob.to_mesh();b=bmesh.new();b.from_mesh(m);b.transform(o.matrix_world);ob.to_mesh_clear()
    if fmt=="glb" and any(not t.is_manifold for t in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not t.is_manifold or not t.is_contiguous for t in b.edges);zero=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or zero or v<=0:raise ValueError(f"Invalid {o.name}: edges={bad}, tiny={zero}, signed_mm3={v*1.e9:.9f}")
    P=np.asarray([tuple(v.co) for v in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def zray(T,x,y,z=18.,l=20.):
    q,_,_,_=T.ray_cast(Vector((x,y,z))*.001,Vector((0.,0.,-1.)),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def mechanical(M,T,k=0):
    F,A=M[FIX];R,B=M[ROT];U,C=M[AXLE];S,D1=M[WASH];P,E=M[PIN];Q,G=M[PAD]
    if not 175.73<np.ptp(F[:,0])<175.96 or not 131.65<np.ptp(R[:,1])<131.89:
        raise ValueError("Wrong hand dial scale")
    if k==0:
        if not C.overlap(A) or not M[BASE][1].overlap(A) or not D1.overlap(A) or not G.overlap(B):
            raise ValueError("Spindle, cushion or thumb grip unseated")
        if B.overlap(A) or C.overlap(B) or E.overlap(B) or E.overlap(A):
            raise ValueError("Neutral rotation surfaces bind")
        for a in range(12):
            i=a*D;x=PINR*math.cos(i);y=PINR*math.sin(i)
            q=zray(A,x,y)
            if q is None or not 4.43<q[2]<4.49:raise ValueError("No actual blind detent floor")
    checks=0
    for j,r in [(j,r) for (j,_),(r,__,___,____) in SLOTS.items()]:
        f=(j+k)*D
        for a,b in ((0.,0.),(-1.51,0.),(1.51,0.),(0.,2.04),(0.,-2.04)):
            x=(r+a)*math.cos(f)-b*math.sin(f)
            y=(r+a)*math.sin(f)+b*math.cos(f)
            s=zray(T,x,y,14.,(14.-LOWZ)+.17)
            q=zray(A,x,y)
            if s is not None or q is None or not 6.12<q[2]<6.24:
                raise ValueError("Opaque selector or missing color under real window")
            checks+=1
        u=f+D*.405
        if zray(T,r*math.cos(u),r*math.sin(u),14.,6.5) is None:
            raise ValueError("Opening erases side land")
    return checks

def audit(out,fmt):
    s=load(out,ASSET,fmt);bpy.context.view_layer.update()
    O={o.name:o for o in s.objects if o.type=="MESH"}
    if set(O)!=set(OWN):raise ValueError("Unexpected swatch photo prop or missing dial part")
    M={n:inspect(o,OWN[n],fmt) for n,o in O.items()}
    checks=0
    for j in range(12):
        R=Matrix.Rotation(j*D,4,"Z")
        for n in (ROT,PAD,PIN):
            o=O[n];o.matrix_world=R
        bpy.context.view_layer.update()
        H,T=inspect(O[ROT],MASKMAT,fmt)
        K,Q=inspect(O[PIN],BRASS,fmt)
        if T.overlap(M[FIX][1]) or T.overlap(M[AXLE][1]) or Q.overlap(T) or Q.overlap(M[FIX][1]):
            raise ValueError("Actual rotation state has interference")
        checks+=mechanical(M,T,j)
    unlocked=0
    for j in range(12):
        R=Matrix.Rotation((j+.5)*D,4,"Z")
        O[ROT].matrix_world=R;O[PAD].matrix_world=R
        O[PIN].matrix_world=Matrix.Translation((0.,0.,GUARD*.001))@R
        bpy.context.view_layer.update()
        Q,T=inspect(O[PIN],BRASS,fmt);U,B=inspect(O[ROT],MASKMAT,fmt)
        if Q[:,2].min()<=6.61 or T.overlap(B) or T.overlap(M[FIX][1]) or B.overlap(M[FIX][1]):
            raise ValueError("Physical pin cannot withdraw or rotor binds between index positions")
        unlocked+=1
    for n in (ROT,PAD,PIN):O[n].matrix_world=Matrix.Identity(4)
    d=dict(status="passed",format=fmt,solids=len(O),locked_positions=12,unlocked_between_positions=unlocked,physical_color_windows=6,
       actual_total_window_probe_rays=checks,lift_mm=GUARD,description="Hues are illustrative, not measured pigment mixtures.")
    with (out/("h451-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(d,f,indent=2)
    print(json.dumps(d),flush=True)

def photo_box(x,y,w,h,z,M,n):
    A=rr(w,h,min(w,h,4.)*.45)+[x,y]
    B=Stitch();P=xy(A,z-.21);Q=xy(A,z)
    B.join(P,Q);B.cap(P);B.cap(Q)
    return mesh(n,B.data(),M)

def use_props():
    M=solid("Photo only buff swatch card",(.588,.501,.347),.853)
    D=solid("Photo only graphite display marks",(.089,.164,.111),.903)
    photo_box(115.,-19.1,68.,80.,.37,M,"Photo only artist triad note")
    for j,i in enumerate((4,8,0)):
        C=solid("Photo only selected swatch "+str(j),tuple(SWATCH[i]),.756)
        photo_box(115.,4.3-j*20.32,49.1,14.06,.523,C,"Photo only matched triad sample "+str(j))
    for i,w in enumerate((34.,25.)):
        photo_box(105.,-44.6-i*4.4,w,1.02,.503,D,"Photo only notation row "+str(i))

VIEWS={
 "hero":((.096269,-.171479,.214487),(.000269,-.000479,.004487),.235),
 "face":((.008,-.018,.374),(0.,0.,.005),.240),
 "detail":((.053,-.134,.122),(.019,.004,.008),.119),
 "use":((.095768,-.151160,.247452),(.031768,-.002160,.006452),.311)
}
def lights(s):
    L=(
      ((-.209,-.170,.285),6.57,.133,.113,(1.,.924,.816),(0.,-.006,.011)),
      ((.232,-.171,.122),3.98,.110,.092,(.875,.950,1.),(.018,-.015,.012)),
      ((.130,.189,.221),4.53,.093,.119,(1.,.886,.758),(.002,.015,.013)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    G=s.world.node_tree.nodes["Background"].inputs;G["Color"].default_value=(.114,.131,.117,1.);G["Strength"].default_value=.397
    s.view_settings.exposure=-.22
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.209,.248,.203,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    S=load(out,ASSET,fmt)
    if view=="use":
        T=Matrix.Rotation(4*D,4,"Z")
        for n in (ROT,PAD,PIN):
            o=S.objects[n];o.matrix_world=T@o.matrix_world
        use_props()
    if view=="detail":
        o=S.objects[PIN];o.matrix_world=Matrix.Translation((0.,0.,GUARD*.001))@o.matrix_world
    c=studio(S);lights(S)
    p,t,z=VIEWS[view];c.location=p;orient(c,t);c.data.type="ORTHO";c.data.clip_start=.001;c.data.ortho_scale=z
    S.render.resolution_x=int(w);S.render.resolution_y=int(w) if view=="face" else int(w)*3//4
    S.render.resolution_percentage=100
    S.cycles.samples=int(spp);S.render.image_settings.file_format="PNG";S.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=sys.argv[sys.argv.index("--")+1:]
    out=directory(a[0]);cmd=a[1]
    if cmd=="build":build(out)
    elif cmd=="audit" and len(a)==3 and a[2] in ("blend","glb"):audit(out,a[2])
    elif cmd=="render" and len(a) in (4,5,6) and a[2] in ("blend","glb") and a[3] in VIEWS:render(out,*a[2:])
    else:raise ValueError(__doc__)
