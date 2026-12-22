"""H468 / Alder Orbit, original six-spoke collapsible wooden umbrella yarn swift.
Offset crossed hardwood ribs, real three-bore links, split sliding collet, center turning sleeve and side-table clamp.
Category reference only: https://www.ashford.co.nz/product/wooden-umbrella-swift/
This supports a hank while it unwinds; there is no ball-winding spindle, drive or knitted output.
The photographic hank, demonstration table and alternate folding pose are not included in either editable archive.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|use|fold|hub|clamp [width] [samples]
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

ASSET="H468"
WOOD="Alder oil finish with pale endgrain"
SAGE="Warm moss powder coated alloy"
CORK="Fine charcoal cork contact rubber"
POW="Bronzed spindle and shoulder pins"
DARK="Dull phenolic bearing graphite"
WARM="Satin champagne slider clamp"
T=480.24
RO=35.61
LONG=195.4
SHORT=98.16
H0=86.85
HF=193.32
HOLE=3.467
PR=3.214
ATT=18.5
SEG=64
AR=np.linspace(0.,math.tau,SEG,endpoint=False)
BANDS=((3.99,5.575),(-3.99,5.575),(10.62,4.8),(-10.62,4.8))
SHOES=((-19.11,6.41),(-18.54,8.34),(-17.82,9.86),(-16.84,10.7),
 (-14.97,10.74),(-13.,9.97),(-11.3,8.63),(-8.11,8.07),(-5.48,7.76),
 (-2.72,7.55),(0.,7.48),(2.73,7.555),(5.42,7.75),(8.17,8.05),
 (11.32,8.61),(13.72,10.12),(15.41,10.88),(16.62,10.72),(17.51,9.98),(18.47,7.95),(18.96,6.11))
BASE="01 Side clamp upper anchoring jaw"
LOW="02 Side clamp lower bored jaw"
POST="03 Rear oak-and-alloy clamp spine"
CAP="04 Upper cork table contact"
PAD="05 Floating lower cork pressure pad"
TURN="06 Thumb wheel and rising clamp thread"
SHAFT="07 Anchored center pintle"
SLEEVE="08 Free turning sleeve"
THRUST="09 Base thrust ring"
TIP="10 Upper removable journal crown"
TOP="11 Fixed top linkage collar"
SLIDE="12 Split height adjustment collet"
LUGS=("13 Left slider lock ear","14 Right slider lock ear")
KNOB="15 Height lock fluted thumb screw"
NAM=tuple(tuple(f"{i+1:02d} {j}" for j in (
  "Upper-A crossed maple bar","Lower-B crossed maple bar",
  "Outer lower return bar","Outer upper return bar",
  "Upper inboard cheek","Upper outboard cheek","Slider inboard cheek","Slider outboard cheek",
  "Low crown hinge","Upper crown hinge","Cross center hinge","Low return hinge","High return hinge",
  "Outer saddle hinge","Saddle carrier link","Contoured hank saddle")) for i in range(6))
PAT=(WOOD,WOOD,WOOD,WOOD,SAGE,SAGE,SAGE,SAGE,POW,POW,WARM,POW,POW,WARM,WOOD,WOOD)
OWN={BASE:SAGE,LOW:SAGE,POST:WOOD,CAP:CORK,PAD:CORK,TURN:WARM,SHAFT:POW,SLEEVE:WOOD,
     THRUST:DARK,TIP:POW,TOP:SAGE,SLIDE:SAGE,LUGS[0]:SAGE,LUGS[1]:SAGE,KNOB:WARM,
     **{k:m for ns in NAM for k,m in zip(ns,PAT)}}
HOOP=(SLEEVE,THRUST,TIP,TOP,CAP)
PIERCED={BASE:1,LOW:1,**{n:g for ns in NAM for n,g in zip(ns[:8],(3,3,2,2,1,1,1,1))},
         **{ns[14]:1 for ns in NAM},**{n:1 for n in LUGS}}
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


def lathe(Q,center=(0.,0.),closed=False,grip=0.,ridge=False):
    Q=np.asarray(Q,float)
    rings=[]
    for z,r in Q:
        scale=np.ones(len(AR))
        if grip and r>25.:
            scale+=grip*np.cos(16.*AR)
        rad=r*scale
        if ridge and 50.8<z<84.4:
            rad=rad+.53*(.5+.5*np.cos(math.tau*(z/3.82)-AR))**3
        rings.append(np.c_[rad*np.cos(AR)+center[0],rad*np.sin(AR)+center[1],np.full(len(AR),z)])
    P,F,_=loft(rings,closed)
    # Procedural rippling grain uses height/length rather than global room axes.
    x=P[:,0]-center[0];y=P[:,1]-center[1]
    A=np.asarray(F)
    u=(.5+P[A,2]/520.);v=(.5+(x[A]+y[A]*.57)/72.)
    return P,F,np.stack((u,v),axis=-1).reshape(-1,2)

def ring(z0,z1,ro,ri,xy0=(0.,0.)):
    return lathe(((z0,ro-.66),(z0+.46,ro),(z1-.46,ro),(z1,ro-.66),(z1,ri+.38),
      (z1-.40,ri),(z0+.40,ri),(z0,ri+.38)),xy0,True)

def zipper(D,A,B,x):
    # The exterior cell edge samples must match its neighboring tile; the
    # independent circular bore keeps truly uniform diameter around its full lap.
    # Merge angular events without inserting extras onto those shared outer edges.
    def sequence(P):
        a=np.arctan2(P[:,1],P[:,0]-x)
        j=np.argsort(a)
        return P[j],a[j]
    A,a=sequence(A);B,b=sequence(B)
    i=j=0;na=len(A);nb=len(B)
    while i<na or j<nb:
        u=a[i] if i<na else math.inf;v=b[j] if j<nb else math.inf
        if u<=v:
            D.face(A[(i-1)%na],A[i],B[(j-1)%nb]);i+=1
        else:
            D.face(A[(i-1)%na],B[j],B[(j-1)%nb]);j+=1

def strip(hh,xlo,xhi,radii,thick,half):
    """Tiled analytic plate with closed edge, eased faces and genuine axial holes.
    Local coordinates are X along the shank, Y across the profile, Z through thickness.
    """
    H=np.asarray(hh,float);D=Stitch()
    partition=np.r_[xlo,.5*(H[1:]+H[:-1]),xhi]
    nA,nB=15,9;beta=.53 if thick>8. else .38
    def width(x):
        elo=np.clip((x-xlo)/8.8,0.,1.);ehi=np.clip((xhi-x)/8.8,0.,1.)
        bulge=np.sqrt(max(0.,1.-(1.-min(elo,ehi))**2))
        d=np.min(abs(H-x));return half*(.78+.22*math.exp(-(d/15.)**2))*(.3+.7*bulge)
    for k,(x,rad) in enumerate(zip(H,radii)):
        l,h=partition[k:k+2]
        u=np.linspace(l,h,nA,endpoint=False);v=np.linspace(h,l,nA,endpoint=False)
        P=np.asarray([(p,-width(p)) for p in u]+[(h,width(h)*p) for p in np.linspace(-1.,1.,nB,endpoint=False)]
          +[(p,width(p)) for p in v]+[(l,width(l)*p) for p in np.linspace(1.,-1.,nB,endpoint=False)])
        scale_x=np.maximum(0.,1.-abs(P[:,0]-xlo)/5.)-np.maximum(0.,1.-abs(P[:,0]-xhi)/5.)
        Q=P+np.c_[scale_x*beta*.84,-beta*P[:,1]/np.vectorize(width)(P[:,0])]
        D0=np.c_[np.cos(AR),np.sin(AR)]
        C0=[x,0.]+D0*(rad+.40);C1=[x,0.]+D0*rad
        zz=thick*.5
        c=np.c_[C1,np.full(len(AR),-zz+.42)]
        d=np.c_[C1,np.full(len(AR),zz-.42)]
        a=np.c_[C0,np.full(len(AR),-zz)]
        b=np.c_[C0,np.full(len(AR),zz)]
        G0=np.c_[P,np.full(len(P),-zz+beta)]
        G1=np.c_[P,np.full(len(P),zz-beta)]
        J0=np.c_[Q,np.full(len(P),-zz)]
        J1=np.c_[Q,np.full(len(P),zz)]
        D.join(a,c);D.join(c,d);D.join(d,b);zipper(D,a,J0,x);zipper(D,b,J1,x)
        def seg(A,B,i,j):
            D.face(A[i],A[j],B[j]);D.face(A[i],B[j],B[i])
        for i in range(len(P)):
            j=(i+1)%len(P)
            # Shared tile interfaces are omitted completely, not capped intersections.
            if nA<=i<nA+nB and k<len(H)-1 or 2*nA+nB<=i and k>0:continue
            seg(J0,G0,i,j);seg(G0,G1,i,j);seg(G1,J1,i,j)
    P,F,_=D.data();Q=P[np.asarray(F)]
    uv=np.stack(((Q[:,:,0]-xlo+4.)/(xhi-xlo+8.),.5+(Q[:,:,1]+.63*Q[:,:,2])/(2*half+17.)),axis=-1)
    return P,F,uv.reshape(-1,2)

def pose(H):
    if not 85.8<H<194.2:raise ValueError("Swift pose outside modeled range")
    R=RO+math.sqrt(LONG**2-H**2)
    Y=math.sqrt(SHORT**2-(H*.5)**2)
    return np.asarray(((RO,T),(RO,T-H),(R,T-H),(R,T),(.5*(RO+R),T-.5*H),(R+Y,T-.5*H)))

def basis(i):
    a=i*math.pi/3.
    return np.asarray([math.cos(a),math.sin(a),0.]),np.asarray([-math.sin(a),math.cos(a),0.])

def place(d,U,V,W,origin):
    P,F,D=d;A=np.asarray([U,V,W])
    if np.linalg.det(A)<0.:
        return P@A+origin,np.asarray(F)[:,[0,2,1]].tolist(),D.reshape(-1,3,2)[:,[0,2,1]].reshape(-1,2)
    return P@A+origin,F,D

def p3(p,R,ta=0.,S=(0.,0.,0.)):
    return R*p[0]+[0.,0.,p[1]]+ta*np.asarray(S)

def align(d,a,b,i,t):
    R,S=basis(i);x=np.asarray(b)-a;x=x/np.linalg.norm(x)
    return place(d,p3(x,R),p3([-x[1],x[0]],R),S,p3(a,R,t,S))

def pin(d,a,i):
    R,S=basis(i)
    return place(d,R,[0.,0.,1.],S,p3(a,R))

def hinge(lo,hi):
    return lathe(((lo-1.14,4.04),(lo-.94,4.62),(lo-.39,4.71),(lo-.063,4.51),
       (lo-.063,3.154),(lo+.28,PR),(hi-.28,PR),(hi+.057,3.183),
       (hi+.057,4.51),(hi+.302,4.698),(hi+.919,4.69),(hi+1.121,4.16)))

def sector(z):
    q=np.asarray(((15.86,-7.81),(16.41,-8.34),(24.45,-8.34),(25.87,-7.19),(26.22,-5.39),
      (26.22,5.38),(25.73,7.19),(24.42,8.34),(16.42,8.34),(15.86,7.81)))
    a=np.linspace(math.pi/6.+.154,math.pi/6.+math.tau-.154,141)
    Q=[np.c_[q[:,0]*math.cos(t),q[:,0]*math.sin(t),q[:,1]+z] for t in a]
    return loft(Q)

def blocks():
    U=(1.,0.,0.);V=(0.,1.,0.);W=(0.,0.,1.)
    d=strip((0.,),-118.,44.,(11.852,),22.3,27.6)
    D={BASE:place(d,U,V,W,np.asarray((0.,0.,126.45))),
       LOW:place(strip((0.,),-111.,38.,(7.835,),15.5,25.5),U,V,W,np.asarray((-2.,0.,59.75))),
       POST:box(-90.3,0.,56.21,129.59,37.3,44.12,8.6),
       CAP:ring(112.79,115.23,25.52,13.88),
       PAD:lathe(((76.94,13.2),(77.80,15.03),(78.74,16.23),(81.27,16.33),(83.73,16.11),(84.203,15.42)),(-2.,0.)),
       TURN:lathe(np.r_[np.asarray(((31.80,15.8),(32.45,20.2),(34.01,23.41),(35.10,25.73),
              (43.45,25.73),(45.01,23.35),(45.95,14.66),(48.23,7.42),(50.12,7.122))),
            np.c_[np.linspace(50.4,83.15,165),np.full(165,7.122)],
            [[83.35,6.6],[83.62,4.7]]],(-2.,0.),grip=.039,ridge=True),
       SHAFT:lathe(((116.55,11.31),(118.12,11.55),(123.55,11.57),(137.694,11.57),(137.78,13.8),
                    (139.39,13.91),(140.02,13.41),(140.09,10.45),(500.76,10.45),(502.46,10.19),(503.17,9.39))),
       SLEEVE:lathe(((146.27,14.55),(146.75,15.215),(468.41,15.215),(468.68,16.29),
                    (469.10,20.43),(470.47,20.43),(470.96,19.80),(470.96,15.684),
                    (489.51,15.684),(489.51,19.78),(490.01,20.21),(491.28,20.21),
                    (491.66,16.16),(491.91,15.215),(494.37,15.215),(494.81,14.55),
                    (494.81,11.45),(494.39,11.071),(146.69,11.071),(146.27,11.45)),closed=True),
       THRUST:ring(140.26,146.12,15.17,10.748),
       TIP:ring(494.96,504.58,16.92,10.732),
       TOP:ring(T-9.2,T+9.2,26.44,15.86)}
    return D

def assembly(H,photo=False):
    A,B,C,D,M,E=pose(H);z=B[1]
    K={} if photo else blocks()
    K[SLIDE]=sector(z)
    a=math.pi/6.;R=np.asarray((math.cos(a),math.sin(a),0.));S=np.asarray((-math.sin(a),math.cos(a),0.));W=np.asarray((0.,0.,1.))
    for n,t in zip(LUGS,(-8.47,8.47)):
        K[n]=place(strip((0.,),-8.72,10.34,(2.727,),6.9,6.3),R,W,S,29.806*R+[0.,0.,z]+t*S)
    K[KNOB]=place(lathe(((-33.7,4.82),(-32.52,7.44),(-30.25,9.84),(-22.,9.85),
        (-20.22,8.72),(-18.74,8.12),(-17.84,5.32),(-13.02,4.31),(-12.03,2.443),
        (12.14,2.443),(13.2,2.37),(13.81,1.75))),R,W,S,29.806*R+[0.,0.,z])
    m0=strip((0.,LONG/2.,LONG),-10.71,LONG+10.71,(HOLE,)*3,5.575,8.42)
    m1=strip((0.,SHORT),-9.74,SHORT+9.74,(HOLE,)*2,4.8,7.32)
    sh=strip((0.,),-11.14,8.71,(HOLE,),4.08,7.79)
    sp=strip((0.,),-9.9,14.69,(HOLE,),5.925,7.828)
    q0=hinge(-4.317,12.33);q1=hinge(-12.33,4.317);q2=hinge(-6.779,6.779)
    q3=hinge(1.203,13.02);q4=hinge(-13.02,-1.203);q5=hinge(-13.02,13.02)
    d=lathe(SHOES)
    for i,ns in enumerate(NAM):
        R,S=basis(i)
        for n,b0,b1,f,m in zip(ns[:4],(A,B,C,D),(C,D,E,E),BANDS,(m0,m0,m1,m1)):
            K[n]=align(m,b0,b1,i,f[0])
        K[ns[4]]=align(sh,A,A+[1.,0.],i,-2.277);K[ns[5]]=align(sh,A,A+[1.,0.],i,10.29)
        K[ns[6]]=align(sh,B,B+[1.,0.],i,2.277);K[ns[7]]=align(sh,B,B+[1.,0.],i,-10.29)
        for n,f,p in zip(ns[8:14],(q0,q1,q2,q3,q4,q5),(A,B,M,C,D,E)):
            K[n]=pin(f,p,i)
        K[ns[14]]=align(sp,E,E+[1.,0.],i,0.)
        K[ns[15]]=place(d,R,S,W,p3(E+[ATT,0.],R))
    return K

def parts():
    return assembly(H0)
def solid(n,c,r,m=0.):
    v=bpy.data.materials.new(n);v.use_nodes=True;v.diffuse_color=(*c,1.)
    p=v.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1.);p["Roughness"].default_value=r;p["Metallic"].default_value=m
    return v

def material_set(out):
    rng=np.random.default_rng(468263);t=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(t,t)
    a=lattice(rng,19);b=lattice(rng,107);c=lattice(rng,333);d=lattice(rng,31)
    phase=234.*V+.46*a+.24*d+.037*np.sin(math.tau*(4.5*U+.81*V))
    grain=.67*np.sin(math.tau*phase)+.33*np.sin(math.tau*(72.*V+.71*a+1.19*d))
    pore=np.maximum(0.,-np.sin(math.tau*(171.*V+.36*a+1.41*d)))**9
    M={}
    for n,col,r,f,h in (
       (WOOD,(.405,.195,.077),.548,.164*grain+.071*a+.037*b-.118*pore,.0095*grain+.0035*c-.0145*pore),
       (SAGE,(.154,.236,.151),.591,.066*a+.043*b+.050*c,.007*b+.0069*c),
       (CORK,(.093,.077,.049),.808,.092*a+.118*b+.106*c-.168*pore,.019*b+.0086*c-.015*pore)):
        C=np.array(col,np.float32)[None,None,:]*(1.+f)[...,None]
        M[n]=material(out,n,C,r+.036*a+.025*b,h,111.)
    M[POW]=solid(POW,(.308,.238,.149),.373,.712)
    M[DARK]=solid(DARK,(.076,.073,.055),.674)
    M[WARM]=solid(WARM,(.476,.323,.154),.447,.753)
    return M
def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Alder Orbit millimetric local UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:
        f.material_index=0;f.use_smooth=n not in PIERCED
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
       o["design intent"]="Six-rib hand swift holds a yarn hank. Photo fixtures and pose alternate are not in this archive."
       if n==SLIDE:o["linkage envelope"]="Slider top-to-top spacing 86.85 mm in this archive; open/closed photograph is separate."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (WOOD,SAGE,CORK):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    if o.name in PIERCED or o.name in HOOP:
        g=PIERCED.get(o.name,1)
        if len(b.verts)-len(b.edges)+len(b.faces)!=2-2*g:raise ValueError("A true pivot or bearing opening was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.


def linkage():
    R=[]
    for h in np.linspace(H0,HF,111):
        A,B,C,D,M,E=pose(h)
        L=np.array([np.linalg.norm(A-C),np.linalg.norm(B-D),np.linalg.norm(C-E),np.linalg.norm(D-E)])
        if np.max(abs(L-[LONG,LONG,SHORT,SHORT]))>3.e-10 or np.linalg.norm(.5*(A+C)-M)>1.e-10 or np.linalg.norm(.5*(B+D)-M)>1.e-10:
            raise ValueError("The four real bar lengths do not close through the shared pivot")
        if not (0.<C[0]-B[0] and D[0]<E[0] and C[1]<E[1]<D[1]):raise ValueError("Swift crossed over a toggle singularity")
        cut=(A[0]-8.42)*math.tan(math.pi/6.)-13.02
        if cut<=2.2:raise ValueError("Adjacent rib sweeps leave their sectors")
        R.append(float(E[0]+ATT))
    if any(np.diff(R)>=0) or not 315.<R[0]<325. or not 90.<R[-1]<107.:raise ValueError("Collapsed arms do not close through modeled range")
    return (R[0],R[-1],len(R))

def mechanics(M):
    def ray(n,p,d,l):return cast(M[n][1],p,d,l)
    A,B,C,D,Q,E=pose(H0);fit=[];trueholes=[];mount=[];saddle=[]
    for i,ns in enumerate(NAM):
        R,S=basis(i);W=np.asarray([0.,0.,1.])
        tests=(((A,ns[8]),(Q,ns[10]),(C,ns[11])),((B,ns[9]),(Q,ns[10]),(D,ns[12])),
              ((C,ns[11]),(E,ns[13])),((D,ns[12]),(E,ns[13])),
              ((A,ns[8]),),((A,ns[8]),),((B,ns[9]),),((B,ns[9]),),((E,ns[13]),))
        N=ns[:8]+(ns[14],)
        ts=tuple(b[0] for b in BANDS)+(-2.277,10.29,2.277,-10.29,0.)
        for n,z,pins in zip(N,ts,tests):
         for pp,pin_n in pins:
            P=p3(pp,R,z,S)
            for d in (S,-S):
                if ray(n,P-5.*d,d,10.) is not None:raise ValueError("Hinge boring became blind: "+n)
                trueholes.append(n)
            for j in range(12):
                a=(j+.261)*math.tau/12.;d=R*math.cos(a)+W*math.sin(a)
                q=ray(n,P,d,5.);k=ray(pin_n,P+5.*d,-d,3.8)
                if q is None or k is None:raise ValueError("Actual through bore or pin missing: "+n)
                fit.append(float((q-k)@d))
        heel=p3(E+[ATT,0.],R)
        h=ray(ns[15],heel+17.*R,-R,20.)
        if h is None or not 7.47<np.dot(h-heel,R)<7.491:
            raise ValueError("Hank saddle missing its waisted radial belly")
        back=ray(ns[15],heel-17.*R,R,20.)
        contact=ray(ns[14],p3(E+[16.,0.],R),-R,10.)
        if back is None or contact is None or not 2.8<np.dot(contact-back,R)<4.0:
            raise ValueError("Saddle is no longer attached to its mortised carrier")
        for z in (-14.97,15.41):
            p=ray(ns[15],heel+z*W+19.*R,-R,14.)
            if p is None:raise ValueError("Rounded lips to retain the actual hank were lost")
            saddle.append(float((p-heel)@R))
        # The two crossed struts are mounted in staggered tangent planes; native exports must retain the real air gap.
        p=p3(Q,R);u=ray(ns[0],p+5.*R,S,8.);v=ray(ns[1],p+5.*R,-S,8.)
        if u is None or v is None or not 2.397<(u-v)@S<2.407:
            raise ValueError("Offset central wooden members no longer cross with clearance")
    if not .240<min(fit)<max(fit)<.302 or min(saddle)<10.72 or len(trueholes)!=180:
        raise ValueError(f"Pivot extraction changed: radial fit={min(fit),max(fit)}, through={len(trueholes)}, lips={min(saddle)}")
    for j in range(32):
        a=(j+.41)*math.tau/32.;d=np.asarray([math.cos(a),math.sin(a),0.])
        for n,kin,z,lowest,highest in (
            (BASE,SHAFT,126.4,.222,.330),(THRUST,SHAFT,142.83,.277,.315),
            (SLEEVE,SHAFT,303.14,.595,.642),(TOP,SLEEVE,T,.150,.204),
            (TIP,SHAFT,497.8,.261,.311),(LOW,TURN,61.82,.125,.742)):
          p=np.asarray([-2. if n==LOW else 0.,0.,z]);q=ray(n,p,d,22.);k=ray(kin,p+22.*d,-d,19.8)
          # Split ring has an actual opening between its tangential ears. Test that separately below.
          if q is None or k is None or not lowest<float((q-k)@d)<highest:
            raise ValueError(f"Actual shaft/jaw clearance failed: {n}, {j}, {None if q is None or k is None else (q-k)@d}")
          mount.append((n,float((q-k)@d)))
    z=B[1];p=np.asarray([0.,0.,z]);d=np.asarray([math.cos(math.pi/6.),math.sin(math.pi/6.),0.])
    if ray(SLIDE,p,d,30.) is not None:raise ValueError("Collet slit sealed")
    for a in (math.pi/6.-.19,math.pi/6.+.19,math.pi/6.+.44,math.pi/6.-.47):
        e=np.asarray([math.cos(a),math.sin(a),0.]);q=ray(SLIDE,p,e,28.);k=ray(SLEEVE,p+28.*e,-e,15.)
        if q is None or k is None or not .607<(q-k)@e<.673:
            raise ValueError("Actual slide clearance behind the split collar was lost")
    R=np.asarray([math.cos(math.pi/6.),math.sin(math.pi/6.),0.]);S=np.asarray([-R[1],R[0],0.]);p=29.806*R+[0.,0.,z]
    lock=[]
    for n,t in zip(LUGS,(-8.47,8.47)):
        o=p+t*S
        if ray(n,o-4.1*S,S,8.2) is not None:raise ValueError("Clamp ear hole is no longer through")
        for j in range(12):
            a=(j+.381)*math.tau/12.;e=R*math.cos(a)+[0.,0.,math.sin(a)]
            g=ray(n,o,e,4.5);k=ray(KNOB,o+4.*e,-e,2.9)
            if g is None or k is None:raise ValueError("Clamp screw did not pass both ears")
            lock.append(float((g-k)@e))
    if min(lock)<.253 or max(lock)>.301:raise ValueError("Height lock pin fit is wrong")
    n=ray(CAP,(20.,0.,100.),(0.,0.,1.),18.);k=ray(PAD,(-2.,0.,93.),(0.,0.,-1.),14.)
    if n is None or k is None or not 28.57<n[2]-k[2]<28.598:
        raise ValueError("Actual opposing tabletop clamp faces no longer align")
    rr=linkage()
    return dict(real_traversable_link_hole_rays=len(trueholes),pivot_shank_radial_fit_mm=[min(fit),max(fit)],
        shafts_and_mounts_rays=len(mount),locking_crossbolt_fit_mm=[min(lock),max(lock)],
        true_waisted_hank_saddles=len(saddle)//2,jaw_mouth_mm=float(n[2]-k[2]),last_and_first_sweep_radii_mm=rr[:2],
        continuous_linkage_pose_witnesses=rr[2])

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Editable umbrella swift inventory changed")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([r[0] for r in M.values()]),axis=0)
    if not (651.<E[0]<667. and 564.<E[1]<582. and 471.<E[2]<479.):
        raise ValueError(f"The swift physical envelope changed: {E}")
    print("H468 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def hank_track(j):
    E=pose(H0)[-1];z=-9.2+j*.875
    r=np.interp(z,[p[0] for p in SHOES],[p[1] for p in SHOES])+.476
    c=E[0]+ATT;Q=[]
    for i in range(6):
        a=i*math.pi/3.
        def p(t):return c*np.asarray([math.cos(a),math.sin(a)])+r*np.asarray([math.cos(t),math.sin(t)])
        Q.extend(p(t) for t in np.linspace(a-math.pi/6.,a+math.pi/6.,22,endpoint=False))
        t=a+math.pi/6.;A=p(t);B=p(t)+c*(np.asarray([math.cos(a+math.pi/3.),math.sin(a+math.pi/3.)])-np.asarray([math.cos(a),math.sin(a)]))
        Q.extend((1.-u)*A+u*B for u in np.linspace(0.,1.,38,endpoint=False))
    return np.c_[Q,np.full(len(Q),E[1]+z)]

def cord(P,j):
    T=np.roll(P,-1,axis=0)-np.roll(P,1,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]
    L=np.c_[-T[:,1],T[:,0],np.zeros(len(T))]
    N=np.cross(T,L)
    a=np.arange(10)*math.tau/10.;q=np.arange(len(P))*math.tau/len(P)
    r=.350+.022*np.cos(3.*a[None,:]+133.*q[:,None]+.45*j)+.011*np.sin(7.*a[None,:]+88.*q[:,None])
    return loft(P[:,None,:]+r[:,:,None]*(L[:,None,:]*np.cos(a)[None,:,None]+N[:,None,:]*np.sin(a)[None,:,None]),True)

def yarn():
    C=[solid(f"Only photo heathered blackberry wool {i+1}",c,.854) for i,c in enumerate(
        ((.243,.075,.103),(.302,.099,.114),(.191,.066,.094),(.303,.137,.126)))]
    for e in C:e.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value=.36
    for i in range(22):
        mesh(f"Photo only supported continuous hank circuit {i+1:02}",cord(hank_track(i),i),C[(i*13+i//4)%len(C)])

VIEWS={
 "hero":((.904,-1.229,.909),(.010,.015,.300),.952,3,4),
 "use":((.753,-1.082,1.037),(.012,-.001,.315),.973,3,4),
 "fold":((.692,-1.102,.691),(-.002,-.001,.269),.599,5,4),
 "hub":((.514,-.633,.674),(.048,.018,.436),.314,3,4),
 "clamp":((-.505,-.590,.338),(-.018,.011,.105),.313,3,4)
}

def stage(s,v):
    if v=="fold":
       P=assembly(HF,True)
       for n,d in P.items():
          o=s.objects[n];m=o.data.materials[0];o.hide_render=True
          mesh("Photo only folded "+n,d,m)
    if v=="use":yarn()
    if v in ("use","clamp"):
       D=box(145.,0.,84.24,112.735,421.7,274.,3.7)
       n=solid("Photo only mushroom tabletop sample",(.238,.190,.141),.659)
       mesh("Photo only table edge in the actual clamp",D,n)

def lights(s):
    L=(
      ((-.652,-.754,1.136),87.,.67,.85,(1.,.89,.765),(.012,-.018,.304)),
      ((.765,-.341,.604),35.,.43,.52,(.878,.941,1.),(.016,-.008,.275)),
      ((.231,.789,.994),61.,.52,.75,(1.,.907,.803),(.003,.002,.390)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.138,.151,.129,1.);B["Strength"].default_value=.393
    s.view_settings.exposure=-.248
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.209,.219,.180,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    s=load(out,ASSET,fmt);stage(s,view)
    c=studio(s);lights(s);p,t,z,y,x=VIEWS[view]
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
