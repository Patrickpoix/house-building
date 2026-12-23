"""H496 / Rowan Jaw, open-sided household adjustable wrench.
Actual long sliding rack, helical adjustment nut, capped axle, and two aligned jaw working flats.
Category context only: https://www.crescenttool.com/all-tools/wrenches-pliers-drivers/adjustable-wrenches/ac26vs-6-adjustable-wrench-carded
https://www.bahco.com/us_en/ergo-central-nut-wide-opening-jaw-adjustable-wrenches-with-rubber-handle-and-chrome-finish-pb_90_rc_.html
Inert visual model with geometrical clearances only, not a manufacturing or torque specification.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|worm|open|use [width] [samples]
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

ASSET="H496"
CX=-54.30
WX=-41.82
Z0=8.70
G0=-10.27
G1=10.17
PITCH=3.60
A=np.arange(120)*math.tau/120.
D=np.c_[np.cos(A),np.sin(A)]
DX=np.asarray([1.,0.,0.])
DY=np.asarray([0.,1.,0.])
UP=np.asarray([0.,0.,1.])
FORGE="Warm stone brushed satin alloy"
GREEN="Muted moss-green tactile long handle"
IRON="Warm dark oxide ridged worm"
BRONZE="Cinnamon bronze bushing accents"
FRAME="01 Curved solid forged back yoke with open thumbwell"
TANG="02 Gradually flared forged handle tang"
GRIP="03 Soft molded grip with true hanging eye"
FIXED="04 Fixed open side short slim working jaw"
MOVABLE="05 Long movable flat working jaw"
POST="06 Real end connection from sliding rack into jaw"
GUIDES=("07 Near keyed guide with true open controlled profile","08 Far keyed guide with true open controlled profile")
RACK="09 Captured continuous sliding rack with formed tooth face"
WORM="10 Actual helical captive knurled adjustment wheel"
PIN="11 Continuous shouldered worm axle pin"
ENDS=("12 Near capped axle buffer","13 Far capped axle buffer")
OWN={FRAME:FORGE,TANG:FORGE,GRIP:GREEN,FIXED:FORGE,MOVABLE:FORGE,POST:FORGE,
     **dict.fromkeys(GUIDES,FORGE),RACK:IRON,WORM:IRON,PIN:FORGE,**dict.fromkeys(ENDS,BRONZE)}
RINGS={GRIP,*GUIDES,WORM}
SHIFT={MOVABLE,POST,RACK}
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


def uv(a,k=0):
    p,f,u=a;T=p[np.asarray(f,int)]
    if k:
        U=.5+(T[:,:,0]-53.)/127.;V=.5+(T[:,:,1]+.524*(T[:,:,2]-9.))/43.
    else:
        U=.5+T[:,:,0]/199.;V=.5+(T[:,:,1]+.40*(T[:,:,2]-10.))/115.
    return p,f,np.stack((U,V),axis=-1).reshape(-1,2)

def sign2(a,b,c):
    u=b-a;v=c-a
    return u[0]*v[1]-u[1]*v[0]

def ears(P):
    L=list(range(len(P)));F=[]
    if sum(sign2(np.zeros(2),P[i],P[(i+1)%len(P)]) for i in L)<0:L=L[::-1]
    while len(L)>3:
        found=False
        for j,k in enumerate(L):
            a,b,c=L[j-1],k,L[(j+1)%len(L)]
            if sign2(P[a],P[b],P[c])<1.e-8:continue
            if any(all(sign2(P[i0],P[i1],P[i2])>=-1.e-9 for i0,i1 in ((a,b),(b,c),(c,a)))
                for i2 in L if i2 not in (a,b,c)):continue
            F.append((a,b,c));L.pop(j);found=True;break
        if not found:raise ValueError("Invalid bevel frame outline")
    return F+[tuple(L)]

def prism(P,zrows,k=0):
    P=np.asarray(P,float);C=Stitch();c=P.mean(0);Q=[]
    for z,s in zrows:
        R=c+(P-c)*s
        Q.append(np.c_[R,np.full(len(R),z)])
    for a,b in zip(Q[:-1],Q[1:]):C.join(a,b)
    for i,j,k0 in ears(P):
        C.face(Q[0][i],Q[0][j],Q[0][k0]);C.face(Q[-1][i],Q[-1][j],Q[-1][k0])
    return uv(C.data(),k)

def frame():
    P=((-47.42,-23.76),(-47.74,-21.23),(-47.73,-15.11),(-47.58,-12.83),
       (-43.77,-11.56),(-38.63,-11.58),(-36.49,-11.17),(-34.55,-9.56),(-33.87,-7.79),
       (-33.87,7.49),(-34.39,9.25),(-36.22,10.81),(-38.41,11.55),(-44.13,11.55),
       (-47.58,12.86),(-47.76,15.30),(-47.80,20.38),(-47.43,22.46),(-45.39,23.12),
       (-34.18,21.67),(-30.06,19.71),(-26.21,16.63),(-22.81,12.69),(-18.78,10.18),
       (-11.59,7.33),(-.56,6.29),(15.23,6.22),(15.82,3.54),(15.70,-3.77),(14.47,-6.23),
       (.30,-6.39),(-9.53,-7.37),(-17.81,-10.40),(-24.08,-15.51),(-29.06,-20.53),
       (-35.83,-23.07),(-42.93,-24.18))
    # Bevel keeps the central thumb pocket genuine throughout its thickness.
    return prism(P,((3.09,.951),(3.27,.978),(3.66,.994),(4.34,1.),(12.93,1.),(13.63,.993),
        (14.11,.978),(14.29,.949)))

def fixed():
    P=((-89.17,-11.64),(-88.28,-10.29),(-84.08,G0),(-60.86,G0),(-58.99,-11.31),
       (-53.31,-14.01),(-46.17,-15.70),(-44.83,-18.21),(-45.91,-21.93),(-49.87,-24.40),
       (-58.77,-26.58),(-68.43,-26.09),(-76.42,-23.99),(-84.76,-19.13),(-88.52,-15.72))
    return prism(P,((14.15,.975),(14.36,.987),(14.62,1.),(20.81,1.),(21.21,.991),(21.48,.973)))

def moving():
    P=((-88.13,11.39),(-87.36,10.19),(-83.51,G1),(-60.86,G1),(-58.91,11.28),
       (-54.19,14.62),(-50.30,18.71),(-49.12,22.01),(-48.44,27.33),(-50.17,31.54),
       (-55.23,33.16),(-61.48,32.63),(-68.72,28.42),(-77.12,23.78),(-84.30,18.30),(-87.63,13.91))
    return prism(P,((14.48,.978),(14.66,.991),(15.12,1.),(20.81,1.),(21.21,.993),(21.49,.976)))

def jaw_post():
    P=((-58.34,27.93),(-57.49,26.41),(-52.18,26.22),(-49.04,28.11),(-49.33,30.87),
       (-51.41,32.19),(-56.42,31.71),(-58.15,30.68))
    return prism(P,((10.41,.86),(11.12,1.),(15.92,1.),(16.42,.91)))

def tang():
    Q=[]
    d=np.sign(D)*np.abs(D)**.83
    for x,y,z,a,b in ((-2.16,0.,8.63,5.48,4.38),(6.79,0.,8.65,5.15,3.99),
      (17.9,.19,8.61,5.2,3.65),(31.11,.43,8.70,5.71,3.7),(48.44,.58,8.84,5.55,3.68),
      (62.46,.20,8.98,5.07,3.24),(71.32,-.22,9.04,4.41,2.82),(73.23,-.38,9.02,3.25,2.14)):
        Q.append(np.c_[np.full(len(d),x),y+a*d[:,0],z+b*d[:,1]])
    return uv(loft(Q))

def ray_profile(P,c,T):
    P=np.asarray(P)-c;R=[]
    for v in T:
        e=np.roll(P,-1,axis=0)-P
        den=v[0]*e[:,1]-v[1]*e[:,0]
        ok=abs(den)>1.e-10
        f=np.where(ok,den,1.)
        rs=(P[:,0]*e[:,1]-P[:,1]*e[:,0])/f
        u=(P[:,0]*v[1]-P[:,1]*v[0])/f
        R.append(np.min(rs[ok&(rs>0.)&(u>=-1.e-8)&(u<=1.+1.e-8)]))
    return np.asarray(R)

def grip():
    P=((11.71,-4.01),(14.51,-5.48),(23.51,-7.51),(35.24,-9.28),(47.21,-10.43),
       (58.57,-10.61),(69.20,-10.51),(80.06,-10.95),(90.69,-10.41),(97.11,-8.81),
       (100.22,-5.16),(101.27,-1.54),(101.50,2.28),(99.90,6.24),(96.34,9.49),
       (89.19,10.64),(80.48,10.43),(69.62,10.20),(58.91,10.51),(48.27,10.10),
       (36.20,9.53),(24.90,8.01),(15.39,5.72),(12.04,4.32))
    Q=np.asarray(P,float);center=np.asarray([87.19,.12]);C=Q.mean(0)
    # Dense, angularly registered hanging eye and compliant beveled perimeter.
    theta=np.unique(np.r_[np.arange(192)*math.tau/192.,np.arctan2(Q[:,1]-center[1],Q[:,0]-center[0])%math.tau]);T=np.c_[np.cos(theta),np.sin(theta)]
    R=ray_profile(Q,center,T);base=center+T*R[:,None];L=[]
    for z,s in ((2.58,.987),(2.82,.995),(3.31,1.),(4.25,1.003),(6.23,1.01),
       (12.89,1.01),(14.32,1.003),(15.04,1.),(15.57,.995),(15.98,.984)):
        L.append(np.c_[C+(base-C)*s,np.full(len(T),z)])
    for z,r in ((15.98,4.88),(15.72,4.59),(15.39,4.46),(3.18,4.46),(2.78,4.60),(2.58,4.87)):
        L.append(np.c_[center+T*r,np.full(len(T),z)])
    return uv(loft(L,True),1)

def yzring(y,r,x=CX):
    q=np.asarray(r);T=D*(q if q.ndim==0 else q[:,None])
    return np.c_[x+T[:,0],np.full(len(T),y),Z0+T[:,1]]

def flank(t):
    return np.interp(t%1.,(0.,.12,.289,.619,.804,1.),(0.,0.,1.,1.,0.,0.))

def ht(y,a):
    return 6.11+1.13*flank(y/PITCH+a/math.tau+.083)

def rack_profile(y):
    # Match the skew of a real worm flank across the width of the mating tooth.
    center=WX-CX-.268-ht(y,math.pi)
    u=np.maximum(np.cos(A),0.)**3.73
    z=(4.22+(center-4.22)*u)*np.sin(A)
    phi=math.pi-np.arcsin(np.clip(z/6.665,-.91,.91))
    front=WX-CX-.268-ht(y,phi)
    return 4.22+(front-4.22)*u

def yy(a,b,step=.176):
    N=int(math.ceil((b-a)/step))
    return np.linspace(a,b,N+1)

def rack():
    Q=[]
    for y in yy(-32.53,32.41,.20):
        k=np.clip(min(y+32.53,32.41-y)/1.92,0.,1.)
        Q.append(yzring(y,rack_profile(y)*(.78+.22*k)))
    return uv(loft(Q))

def guide(i):
    lo,hi=(-26.27,-14.42) if i==0 else (12.31,19.48)
    r=4.505+((6.28-4.505)*np.maximum(np.cos(A),0.)**3.73)
    outer=6.32+.91*np.maximum(np.cos(A),0.)**3.1
    Q=((lo,outer-.29),(lo+.27,outer-.10),(lo+.62,outer),(hi-.65,outer),
       (hi-.31,outer-.12),(hi,outer-.31),(hi,r+.17),(hi-.43,r),(lo+.43,r),(lo,r+.17))
    return uv(loft([yzring(y,p) for y,p in Q],True))

def worm():
    Q=[]
    for y in yy(-10.21,10.21,.133):
        k=np.clip((10.21-abs(y))/1.28,0.,1.)
        r=ht(y,A)-.64*(1.-k)+.029*np.cos(30.*A)
        Q.append(yzring(y,r,WX))
    for y,r in ((10.21,3.12),(9.91,2.985),(-9.91,2.985),(-10.21,3.12)):
        Q.append(yzring(y,r,WX))
    return uv(loft(Q,True))

def pin():
    return uv(loft([yzring(y,r,WX) for y,r in ((-13.67,2.47),(-13.42,2.77),(-12.89,2.81),
      (-9.95,2.81),(10.04,2.81),(13.08,2.81),(13.41,2.73),(13.66,2.45))]))

def end(i):
    s=2*i-1
    return uv(loft([yzring(y*s,r,WX) for y,r in ((11.45,2.36),(11.61,3.19),(11.88,3.57),
       (12.59,3.83),(13.48,3.82),(14.01,3.54),(14.31,2.91))]))

def parts():
    return {FRAME:frame(),TANG:tang(),GRIP:grip(),FIXED:fixed(),MOVABLE:moving(),POST:jaw_post(),
       **{n:guide(i) for i,n in enumerate(GUIDES)},RACK:rack(),WORM:worm(),PIN:pin(),**{n:end(i) for i,n in enumerate(ENDS)}}

def material_set(out):
    rng=np.random.default_rng(496243);t=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(t,t);a=lattice(rng,17);b=lattice(rng,96);c=lattice(rng,241);d=lattice(rng,676)
    brushed=np.cos(math.tau*(147.*V+.43*a+.38*b))
    grain=np.cos(math.tau*(129.*V+.47*a+.27*c))
    nums=(
       (FORGE,(.445,.397,.326),.506,.062*a+.045*b+.069*brushed+.048*d,.0067*brushed+.0085*d,.670),
       (GREEN,(.230,.322,.224),.651,.053*a+.049*b+.069*c+.039*d+.033*grain,.0093*b+.0139*c+.0087*d,.032),
       (IRON,(.198,.178,.146),.489,.054*a+.051*b+.072*brushed+.046*d,.0063*brushed+.0095*d,.664))
    M={}
    for n,col,r,f,h,metal in nums:
        K=np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None]
        m=material(out,n,K,r+.032*a+.043*c,h,449.)
        m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=metal;M[n]=m
    M[BRONZE]=solid(BRONZE,(.489,.269,.136),.441,.632)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Rowan Jaw authored finish").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Household open-side adjustable wrench. Bench fastener and alternate jaw spans are staged only."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (FORGE,GREEN,IRON):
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

def a3(a):
    return np.asarray([math.cos(a),0.,math.sin(a)])

def mechanics(M):
    def hit(n,p,d,l):return cast(M[n][1],p,d,l)
    def must(n,p,d,l):
        q=hit(n,p,d,l)
        if q is None:raise ValueError("Actual surface was missing on "+n+" "+str(np.round(p,3)))
        return q
    mouth=[];guide_gap=[];helix_gap=[];pin_gap=[];through=[];window=[];core=[]
    for x in np.linspace(-83.21,-61.91,26):
        for z in (15.54,17.62,19.98):
            p=xyz(x,0.,z)
            n=must(FIXED,p,-DY,22.);v=must(MOVABLE,p,DY,22.)
            mouth.append(float((v-n)@DY))
    for j in range(55):
        y=-8.91+j*17.89/54.
        for z in (16.59,18.56,20.21):
            p=xyz(-91.91,y,z)
            if hit(FIXED,p,DX,27.) is not None or hit(MOVABLE,p,DX,27.) is not None:
                raise ValueError("Open-side jaw mouth blocked, unlike an open wrench")
            through.append(1)
    for i,n in enumerate(GUIDES):
        for y in ((-25.14,-20.85,-15.31) if i==0 else (13.07,15.92,18.58)):
            p=xyz(CX,y,Z0)
            for j in range(83):
                a=(j+.319)*math.tau/83.
                d=a3(a)
                u=must(n,p,d,9.);v=must(RACK,p,d,8.)
                guide_gap.append(float((u-v)@d))
    for y in np.linspace(-8.66,8.77,53):
        p=xyz(CX,y,Z0)
        for z in (-.65,-.31,.026,.327,.702):
            q=p+z*UP
            v=must(RACK,q,DX,9.);u=must(WORM,q,DX,9.)
            gap=float((u-v)@DX)
            helix_gap.append(gap)
            if abs(z)<.34:core.append(gap)
    for y in (-8.79,-3.76,1.83,8.51):
        p=xyz(WX,y,Z0)
        for j in range(73):
            a=(j+.313)*math.tau/73.;d=a3(a)
            u=must(WORM,p,d,8.);v=must(PIN,p,d,8.)
            pin_gap.append(float((u-v)@d))
    for j in range(62):
        a=(j+.123)*math.tau/62.;d=a3(a)
        p=xyz(WX,-11.,Z0)+2.89*d
        if hit(WORM,p,DY,22.) is not None:raise ValueError("Worm is molded over its axial pin")
        through.append(1)
    for j in range(59):
        p=xyz(87.19,.12,.34)+3.97*np.asarray([math.cos((j+.443)*math.tau/59.),
               math.sin((j+.443)*math.tau/59.),0.])
        if any(hit(n,p,UP,17.4) is not None for n in (GRIP,TANG)):
            raise ValueError("True usable hanger opening lost")
        through.append(1)
    for y in np.linspace(-9.65,9.65,37):
        for z in (5.47,7.19,9.32,10.89,12.14):
            p=xyz(WX,y,z)
            q=must(FRAME,p,DX,21.)
            t=must(WORM,p,DX,9.)
            window.append(float((q-t)@DX))
    if not 20.434<min(mouth)<=max(mouth)<20.446:
        raise ValueError(f"Actual machined jaw flats lost their neutral independent span: {min(mouth),max(mouth)}")
    if not .15<min(guide_gap)<=max(guide_gap)<1.69:
        raise ValueError(f"Actual rack retaining ways lose shaped clearance: {min(guide_gap),max(guide_gap)}")
    if not .133<min(helix_gap)<=max(helix_gap)<.495 or not .151<min(core)<=max(core)<.426:
        raise ValueError(f"Genuine rack to helical wheel lost core or flank clearance {min(core),max(core),min(helix_gap),max(helix_gap)}")
    if not .168<min(pin_gap)<=max(pin_gap)<.182 or min(window)<.474:
        raise ValueError(f"Genuine axle and open wheel well clearance drift: {min(pin_gap),max(pin_gap),min(window)}")
    return dict(real_parallel_working_flat_pairs=len(mouth),original_span_mm=[min(mouth),max(mouth)],
       open_mouth_and_other_through_rays=len(through),actual_sliding_key_profile_probes=len(guide_gap),
       rack_guide_clearance_mm=[min(guide_gap),max(guide_gap)],actual_thread_rack_teeth_fit_probes=len(helix_gap),
       worm_rack_core_relief_mm=[min(core),max(core)],worm_rack_side_relief_mm=[min(helix_gap),max(helix_gap)],
       actual_worm_axle_clearance_probes=len(pin_gap),
       real_worm_window_probe_count=len(window),minimum_actual_thumb_window_clearance_mm=min(window),
       torque_or_tool_service_not_modeled=True)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("The real sliding rack, movable jaw and axle must remain independent")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 190.94<E[0]<191.21 or not 65.50<E[1]<66.01 or not 19.92<E[2]<20.14:
        raise ValueError(f"Original compact tool extent changed: {E}")
    print("H496 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def tf(d,T,R=None):
    p,f,u=d;return (p if R is None else p@R.T)+np.asarray(T),f,u

def ry(a):
    c,s=math.cos(a),math.sin(a)
    return np.asarray([[c,0.,-s],[0.,1.,0.],[s,0.,c]])

def posed(P,shift):
    Q={}
    for n,d in P.items():
        if n in SHIFT:d=tf(d,(0.,shift,0.))
        if n==WORM:
            c=xyz(WX,0.,Z0);R=ry(shift*math.tau/PITCH)
            d=tf(d,c-c@R.T,R)
        Q[n]=d
    return Q

FX=-73.58
FY=(G0+G1-3.60)*.5
def witness():
    A=np.arange(192)*math.tau/192.
    alpha=(A-math.pi/2.+math.pi/6.)%(math.tau/6.)-math.pi/6.
    radii=8.225/np.cos(alpha)-.09*np.clip((abs(alpha)/(math.pi/6.)-.887)/.113,0.,1.)**2.
    D=np.c_[np.cos(A),np.sin(A)]
    U=[]
    for z,r in ((1.72,6.72),(2.59,7.31),(12.64,7.91),(14.1,8.17),(15.0,radii*.941),
       (15.56,radii),(22.78,radii),(23.52,radii*.954),(23.83,radii*.917)):
        r=np.asarray(r);V=D*(r if r.ndim==0 else r[:,None])+[FX,FY]
        U.append(np.c_[V,np.full(len(V),z)])
    return uv(loft(U))

def board():
    Q=[]
    t=np.linspace(0.,math.pi/2.,29)
    for z,w,h,r in ((.023,11.61,20.21,4.99),(.29,12.01,20.78,5.28),
       (.87,12.21,20.97,5.44),(10.77,12.21,20.97,5.44),(11.82,11.95,20.68,5.31),
       (12.12,11.53,20.19,4.92)):
        R=[]
        for i,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            a=t+i*math.pi/2.
            R.extend(np.c_[FX+x*(w-r)+r*np.cos(a),FY+y*(h-r)+r*np.sin(a)])
        Q.append(np.c_[R,np.full(len(R),z)])
    return uv(loft(Q))

def stage_data(v,P):
    Y=6.48 if v=="open" else -3.6 if v=="use" else 0.
    D=posed(P,Y)
    R=None
    if v=="use":
        Z=1.47
    else:
        l,h=-.083,.081
        def low(n,A):return float(np.min(D[n][0]@A[2]))
        for i in range(37):
            q=(l+h)*.5;A=ry(q)
            if low(GRIP,A)>min(low(n,A) for n in (FRAME,WORM,GUIDES[0],GUIDES[1])):h=q
            else:l=q
        R=ry((l+h)*.5)
        Z=.027-min(low(n,R) for n in D)
    Q={n:(tf(d,(0.,0.,Z),R),OWN[n]) for n,d in D.items()}
    if v=="use":
        Q["Photo only inert prefitted hex furniture boss"]=(witness(),"PropNut")
        Q["Photo only warm maple block for scale"]=(board(),"PropWood")
    return Q

VIEWS={
   "hero":((-.110,-.268,.283),(.006,-.000,.012),.281,4,5),
   "worm":((-.112,-.136,.181),(-.058,.001,.011),.180,4,5),
   "open":((-.105,.122,.242),(-.057,.003,.012),.181,4,5),
   "use":((.014,-.229,.195),(-.002,-.005,.014),.305,4,5)
}

def stage(s,v):
    Q={m:s.objects[n].data.materials[0] for n,m in OWN.items()}
    if v=="use":
        Q["PropNut"]=solid("Photo only warm neutral brass furniture boss",(.508,.329,.169),.475,.596)
        Q["PropWood"]=solid("Photo only tanned maple furniture sample",(.416,.271,.149),.632)
    for n in OWN:s.objects[n].hide_render=True
    for n,(d,m) in stage_data(v,parts()).items():mesh("Photo only "+n,d,Q[m])

def lights(s,v):
    L=(
      ((-.328,-.277,.359),47.7,.276,.355,(1.,.910,.772),(-.018,-.014,.012)),
      ((.379,-.099,.303),25.1,.241,.303,(.859,.928,1.),(.002,-.010,.010)),
      ((.023,.257,.331),46.7,.281,.359,(1.,.925,.774),(-.021,.003,.019)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.139,.151,.138,1.);B["Strength"].default_value=.289
    s.view_settings.exposure=-.318
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.159,.177,.159,1.)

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
