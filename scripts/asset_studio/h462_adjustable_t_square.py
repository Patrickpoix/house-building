"""H462 / Lark Datum, an original adjustable drafting T-square with separate edge fence and angle detents.
A flat graduated ruler pivots against a fixed perpendicular head; a lift-off latch selects seven real stops.
Category context, not copied: https://upload.wikimedia.org/wikipedia/commons/0/03/A_manual_of_engineering_drawing_for_students_and_draftsmen_%28IA_manualofengineer00frenrich%29.pdf
https://goingmake.co/products/goingmake-adjustable-angle-t-square-12-in
No sharp blade, cutting function, calibration, manufacture, or load certification.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|angle|use|lock [width] [samples]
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

ASSET="H462"
STOCK="01 Cherry edge stock with real pivot counterbore"
GLIDES=("02 Near broad low-friction paper-edge datum glide","03 Far broad low-friction paper-edge datum glide")
RULE="04 Warm oat graduated drafting rule with pivot aperture"
TAIL="05 Independent bronze detent-fork tail with through bore"
PEG="06 Lift-up sage detent latch with rounded seating nose"
AXLE="07 Captive pivot axle and underside crown"
WASH=("08 Lower spacer washer","09 Upper thumb-lock washer")
LOCK="10 Fluted sage captive thumb-lock"
CUPS=tuple(f"1{i} Blind-backed snap stop at {a:+d} degrees" for i,a in enumerate(range(-45,46,15)))
INDEX="17 Thin pale pointer inlay over true detent direction"
WOOD="Warm oiled cherry headstock with angle engraving"
RULER="Satin cream blade finish with original metric marks"
BARE="Warm quiet natural bronze"
SAGE="Deep spruce green fluted grip finish"
SOFT="Neutral warm lichen edge-guide glides"
ACC="Fine muted oat pointer"
OWN={STOCK:WOOD,**{n:SOFT for n in GLIDES},RULE:RULER,TAIL:BARE,PEG:SAGE,
     AXLE:BARE,**{n:BARE for n in WASH},LOCK:SAGE,**{n:BARE for n in CUPS},INDEX:ACC}
DATUM=10.96
EDGE=14.87
RAD=27.36
SET=tuple(range(-45,46,15))
LIFT=2.28
BOARD=7.391
CUPZ=6.837
SZ=5.682
RULELO,RULEHI=7.418,9.301
S_EDGE=((10.55,-56.06),(9.77,-59.54),(7.82,-61.08),(4.27,-61.61),(-15.48,-61.62),(-20.78,-60.88),
 (-25.12,-58.56),(-26.47,-54.23),(-26.76,-44.39),(-27.37,-34.69),(-30.61,-27.63),(-35.77,-19.04),
 (-39.89,-9.61),(-41.84,-2.07),(-41.85,2.01),(-40.31,8.91),(-37.67,15.72),(-33.91,22.84),
 (-30.45,29.16),(-27.22,35.46),(-26.41,43.41),(-26.46,54.34),(-25.15,58.53),(-20.77,60.90),
 (-15.47,61.62),(4.28,61.61),(7.84,61.08),(9.75,59.52),(10.55,56.08))
B_EDGE=((249.48,-11.51),(249.88,-9.45),(249.94,9.62),(249.56,11.63),(248.45,13.71),
 (246.37,14.87),(219.19,14.87),(163.75,14.87),(118.43,14.87),(80.42,14.87),
 (45.08,14.87),(23.12,14.87),(16.82,14.70),(12.61,13.96),(7.44,13.53),
 (1.15,13.32),(-4.01,12.74),(-9.43,11.32),(-13.17,9.02),(-15.68,6.59),
 (-16.52,4.99),(-16.53,-4.96),(-15.67,-6.63),(-13.24,-9.05),(-9.43,-11.32),
 (-4.02,-12.77),(1.12,-13.33),(7.40,-13.53),(12.66,-13.96),(16.81,-14.71),
 (23.14,-14.87),(45.08,-14.87),(80.42,-14.87),(118.43,-14.87),(163.75,-14.87),
 (219.19,-14.87),(246.40,-14.87),(248.56,-13.59))
S_LAY=((.019,-.88),(.127,-.60),(.37,-.24),(.72,-.0),(4.82,0.),(5.308,-.113),(5.547,-.304),(SZ,-.617))
S_IN=((SZ,3.143),(5.45,2.981),(5.05,2.930),(2.01,2.930),(1.62,3.311),(.955,4.493),(.419,4.841),(.019,4.91))
B_LAY=((RULELO,-.236),(7.483,-.123),(7.577,-.038),(7.789,0.),(8.875,0.),(9.036,-.096),(9.207,-.187),(RULEHI,-.363))
B_IN=((RULEHI,3.043),(9.154,2.937),(8.886,2.92),(7.769,2.92),(7.579,2.951),(RULELO,3.057))

class Stitch:
    def __init__(self):
        self.P=[];self.F=[];self.U=[];self.I={}
    def face(self,*pp):
        ix=[]
        for q in pp:
            x,y,z=q=tuple(round(float(v),8) for v in q)
            if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
            ix.append(self.I[q]);self.U.append([(x+53.)/310.,.5+y/185.])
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

def loft(RR,ring=False):
    A=Stitch()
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





def polar(P):
    P=np.asarray(P,float);V=np.roll(P,-1,axis=0)-P
    ang=np.mod(np.arctan2(P[:,1],P[:,0]),math.tau)
    A=np.unique(np.round(np.r_[ang,np.arange(144)*math.tau/144.],12))
    D=np.c_[np.cos(A),np.sin(A)]
    H=[]
    for u in D:
        k=u[0]*V[:,1]-u[1]*V[:,0]
        with np.errstate(divide="ignore",invalid="ignore"):
            s=(P[:,0]*V[:,1]-P[:,1]*V[:,0])/k
            t=(P[:,0]*u[1]-P[:,1]*u[0])/k
        ok=(np.abs(k)>1.e-12)&(s>0.)&(t>=-1.e-9)&(t<=1.+1.e-9)
        assert ok.any()
        H.append(s[ok].min())
    return D,np.asarray(H)

def ringbody(P,A,B):
    U,V=polar(P)
    return loft([xy(U*(V+offset)[:,None],z) for z,offset in A]+[xy(U*r,z) for z,r in B],True)

def shape_column(P,x0,i0):
    U=np.arange(100,dtype=np.float64)*math.tau/100.
    A=np.c_[np.cos(U),np.sin(U)]
    Q=np.asarray([i0,0.]);S=np.asarray([x0,0.]);O=[];I=[]
    for w,h,r,z,d in P:
        lo=np.zeros(len(U));hi=np.full(len(U),30.);K=np.asarray([w*.5-r,h*.5-r])
        for j in range(38):
            t=(lo+hi)*.5;v=Q+A*t[:,None]
            bad=np.sum(np.maximum(np.abs(v-S)-K,0.)**2,axis=1)>r*r
            lo=np.where(bad,lo,t);hi=np.where(bad,t,hi)
        O.append(xy(Q+A*((lo+hi)*.5)[:,None],z));I.append(xy(Q+A*d,z))
    return loft(O+I[::-1],True)

def spin(P,x=0.,y=0.,ring=False,ripple=False):
    an=np.arange(120,dtype=np.float64)*math.tau/120.;a=np.c_[np.cos(an),np.sin(an)]
    Q=[]
    for z,r in P:
        relief=0.
        if ripple:
            f=np.interp(z,(10.39,10.92,14.45,15.27),(0.,1.,1.,0.),left=0.,right=0.)
            relief=(.5+.5*np.cos(an*24.))**4*.227*f if r>5.0 else np.zeros(len(an))
        Q.append(xy(a*np.asarray(r-relief)[...,None]+[x,y],z))
    return loft(Q,ring)

def glide(y):
    A=[]
    for x,k in ((10.421,.938),(10.563,.987),(10.721,1.),(10.899,.984),(DATUM,.946)):
        p=rr(23.39*k,4.89*k,1.59*k)
        A.append(np.c_[np.full(len(p),x),p+[y,2.83]])
    return loft(A)

def socket(a):
    a=math.radians(a);x=-RAD*math.cos(a);y=-RAD*math.sin(a)
    return spin(((SZ-.04,2.98),(SZ,3.10),(SZ+.213,3.193),(6.548,3.178),(6.747,3.052),
      (CUPZ,2.891),(CUPZ,1.991),(6.732,1.872),(6.542,1.837),(5.821,1.836),(SZ-.04,1.894)),x,y,True)

def pointer():
    P=np.asarray(((-32.32,0.),(-31.14,-.65),(-30.26,-.77),(-30.17,.69),(-31.14,.65)))
    return loft([xy(P,9.295),xy(P,9.343)])

def plunger():
    return spin(((5.888,.548),(5.962,.822),(6.141,1.191),(6.342,1.486),(6.529,1.591),
      (6.752,1.682),(7.024,1.674),(8.134,1.669),(8.712,1.667),(9.629,1.652),
      (10.11,1.731),(10.35,2.401),(10.57,3.106),(10.96,3.548),(11.42,3.517),
      (11.83,3.266),(12.05,2.541)),-RAD)

def pivot():
    return spin(((.062,3.80),(.106,4.35),(.277,4.703),(.551,4.703),(.842,4.340),
      (1.13,3.77),(1.49,3.228),(1.78,2.742),(2.16,2.746),(4.08,2.752),(8.92,2.752),
      (12.01,2.752),(14.71,2.747),(15.03,2.681),(15.19,2.553)))

def washer(z,a,h=.447):
    return spin(tuple((z+t*h,r) for t,r in ((0.,a-.173),(.173,a),(.716,a),(1.,a-.158),
      (1.,2.961),(.710,2.900),(.239,2.899),(0.,2.956))),ring=True)

def thumb():
    k=((9.93,3.021),(10.06,4.719),(10.314,5.64),(10.63,6.261),(11.033,6.492),
      (11.83,6.578),(13.17,6.579),(14.34,6.523),(14.97,6.220),(15.42,5.636),(15.76,4.233),(15.86,2.605))
    q=((15.53,2.385),(15.33,2.763),(15.14,2.844),(14.62,2.851),(10.29,2.85),(9.93,2.895))
    return spin(q+k,ripple=True)

def parts():
    D={STOCK:ringbody(S_EDGE,S_LAY,S_IN),RULE:ringbody(B_EDGE,B_LAY,B_IN),TAIL:shape_column(
       ((16.34,10.49,2.66,7.417,1.846),(16.57,10.78,2.79,7.541,1.808),(16.67,10.88,2.84,7.906,1.803),
        (16.65,10.84,2.82,8.865,1.806),(16.55,10.77,2.77,9.126,1.819),(16.19,10.42,2.582,9.295,1.884)),
       -24.816,-RAD),PEG:plunger(),AXLE:pivot(),LOCK:thumb(),INDEX:pointer()}
    for n,y in zip(GLIDES,(-38.3,38.3)):D[n]=glide(y)
    for n,a in zip(CUPS,SET):D[n]=socket(a)
    D[WASH[0]]=washer(5.711,4.84,1.613)
    D[WASH[1]]=washer(9.365,5.73)
    return D

def solid(n,c,r,m=0.):
    v=bpy.data.materials.new(n);v.use_nodes=True;v.diffuse_color=(*c,1.)
    p=v.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1.);p["Roughness"].default_value=r;p["Metallic"].default_value=m
    return v




DIGITS=(
 ("01110","11011","11011","11011","11011","11011","01110"),
 ("00100","01100","00100","00100","00100","00100","01110"),
 ("01110","11011","00011","00110","01100","11000","11111"),
 ("11110","00011","00011","01110","00011","11011","01110"),
 ("00110","01110","11010","11010","11111","00010","00010"),
 ("11111","11000","11000","11110","00011","11011","01110"),
 ("01110","11000","11000","11110","11011","11011","01110"),
 ("11111","00011","00110","00110","01100","01100","01100"),
 ("01110","11011","11011","01110","11011","11011","01110"),
 ("01110","11011","11011","01111","00011","00011","01110"))

def stencil(U,V,stock):
    M=np.zeros_like(U);X=310.*U[0]-53.;Y=(V[:,0]-.5)*185.
    def tile(x,y,w,h):
        i0,i1=np.searchsorted(X,[x-w*.5-.1,x+w*.5+.1]);j0,j1=np.searchsorted(Y,[y-h*.5-.12,y+h*.5+.12])
        p=M[j0:j1,i0:i1]
        k=np.minimum(.49+(w*.50-np.abs(X[None,i0:i1]-x))/.096,.49+(h*.50-np.abs(Y[j0:j1,None]-y))/.094)
        np.maximum(p,np.clip(k,0.,1.),out=p)
    def num(x,y,n,dx,dy):
        m=str(n)
        for j,k in enumerate(m):
          for p,v in enumerate(DIGITS[int(k)]):
            for i,a in enumerate(v):
              if a=="1":tile(x+((j-(len(m)-1)*.5)*6.+i-2.)*dx,y+(3.-p)*dy,dx*1.07,dy*1.07)
    if stock:
        x=U*310.-53.;y=(V-.5)*185.
        A=np.arctan2(-y,-x);R=np.hypot(x,y)
        cap=np.clip((math.radians(49.)-abs(A))/.006,0.,1.)
        M=np.maximum(M,np.clip(1.-abs(R-34.36)/.168,0.,1.)*cap)
        for a in SET:
          t=math.radians(a);d=np.asarray([-math.cos(t),-math.sin(t)])
          for z in np.linspace(32.78,35.12,23):
            q=d*z
            tile(*q,.317,.315)
          p=d*37.0;num(*p,abs(a),.280,.286)
    else:
        for j in range(0,226,2):
            x=19.5+j
            for y in (-1.,1.):
                length=6.10 if j%10==0 else 3.82
                tile(x,y*(14.16-length*.5),.313 if j%10==0 else .176,length)
            if j%20==0:
                num(x,-4.1,j,.348,.415)
                num(x,4.1,j,.348,.415)
    return np.clip(M,0.,1.)

def material_set(out):
    rng=np.random.default_rng(462177)
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION;U,V=np.meshgrid(u,u)
    a=lattice(rng,24);b=lattice(rng,109);c=lattice(rng,391);d=lattice(rng,31)
    grain=np.sin(math.tau*(85.*U+.33*a+.79*d+.061*np.sin(8.2*V)))+.33*np.sin(math.tau*(164.*U+.65*b+.57*d))
    pores=np.maximum(0.,-.85*np.sin(math.tau*(104.*U+.79*a+.42*d)))**12
    M={}
    for n,col,r,f,h in (
        (WOOD,(.403,.173,.075),.587,.129*grain-.143*pores+.056*a+.044*b,.011*grain-.017*pores+.004*c),
        (RULER,(.582,.504,.371),.561,.049*a+.031*b+.047*c,.0032*b+.0039*c),
        (SAGE,(.101,.206,.169),.612,.051*a+.030*b+.062*c,.0042*b+.0028*c)):
        col=np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None]
        if n in (WOOD,RULER):
            Z=stencil(U,V,n==WOOD);col=col*(1.-Z[...,None])+np.asarray([.098,.112,.075],np.float32)[None,None,:]*Z[...,None]
            h=h-.0038*Z
        M[n]=material(out,n,col,r+.048*a+.019*c,h,241.)
    M[BARE]=solid(BARE,(.396,.233,.106),.463,.602)
    M[SOFT]=solid(SOFT,(.229,.267,.193),.739)
    M[ACC]=solid(ACC,(.663,.488,.258),.556,.287)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Lark Datum authored physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:
        f.material_index=0;f.use_smooth=n in (*CUPS,PEG,AXLE,LOCK,*WASH,TAIL)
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
        o["design intent"]="Draft straight lines against a fixed board edge; seven visible moving-latch stops."
        if n==RULE:o["nominal graduated rule zero millimeters"]=19.5
        if n in (RULE,TAIL,PEG,INDEX):o["joint move concept"]="Rotate around global +Z pivot; lift latch before moving between indexed sockets."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
        export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (WOOD,RULER,SAGE):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    if o.name in (STOCK,RULE,TAIL,*WASH,*CUPS) and len(b.verts)-len(b.edges)+len(b.faces)!=0:
        raise ValueError("Guide slot or hardware bore lost its geometry")
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.



def specs(M):
    def ray(n,p,d,u):return cast(M[n][1],p,d,u)
    def centered(n,cx,cy,z,a,outer=False):
        d=np.array([math.cos(a),math.sin(a),0.])
        p=np.array([cx,cy,z])+(10.*d if outer else 0.)
        h=ray(n,p,-d if outer else d,10.)
        return None if h is None else math.hypot(h[0]-cx,h[1]-cy)
    piv=[];lower=[];stop=[];fork=[];base=[];q0=[];tops=[]
    for k,angle in enumerate(SET):
        s=math.radians(angle);x=-RAD*math.cos(s);y=-RAD*math.sin(s);cup=CUPS[k]
        for a in np.linspace(0.,math.tau,24,endpoint=False):
            for z in (6.103,6.42,6.66):
                r=centered(cup,x,y,z,a)
                p=centered(PEG,-RAD,0.,z,a-s,True)
                if r is None or p is None:raise ValueError(f"Stop detent missing physical radial sleeve at {angle}, {z}, {a}")
                stop.append(r-p)
            b=ray(cup,(x+.81*math.cos(a),y+.81*math.sin(a),7.35),(0.,0.,-1.),2.)
            h=ray(STOCK,(x+.81*math.cos(a),y+.81*math.sin(a),7.35),(0.,0.,-1.),2.)
            if b is not None or h is None or abs(h[2]-SZ)>.002:
                raise ValueError(f"Detent {angle} not a true open cup bounded by its stock seat")
            base.append(h[2])
        tops.append(M[cup][0][:,2].max())
        if abs(tops[-1]-CUPZ)>.003:raise ValueError("Physical stop heights changed")
    for a in np.linspace(0.,math.tau,24,endpoint=False):
        for q,z in ((STOCK,3.19),(STOCK,4.62),(STOCK,5.26),(RULE,7.92),(RULE,8.48),(RULE,8.81),
                    (WASH[0],6.29),(WASH[1],9.72)):
            r=centered(q,0.,0.,z,a);p=centered(AXLE,0.,0.,z,a,True)
            if r is None or p is None:raise ValueError(f"Main revolute bore missing {q} {z:.3f}")
            piv.append(r-p)
        for z in (7.767,8.131,8.72,9.12):
            r=centered(TAIL,-RAD,0.,z,a);p=centered(PEG,-RAD,0.,z,a,True)
            if r is None or p is None:raise ValueError("Moving lifting latch path collapsed")
            fork.append(r-p)
        for axis in (0,1):
            p=np.zeros(3);p[2]=.512;p[axis]=7.
            d=np.zeros(3);d[axis]=-1.
            k=np.zeros(3);k[2]=2.32;k[axis]=0.
            d1=-d
            H=ray(AXLE,p,d,6.);B=ray(STOCK,k,d1,7.)
            if H is None or B is None or abs(B[axis])<2.92 or abs(H[axis])<4.41:
                raise ValueError("Head or true shoulder got lost")
            lower.append(abs(H[axis])-abs(B[axis]))
    if not (.138<min(piv)<.198 and .103<min(fork)<.174 and .137<min(stop)<.304):
        raise ValueError(f"Hardware sleeve fit changed {min(piv),min(fork),min(stop)}")
    for n,y in zip(GLIDES,(-38.3,38.3)):
       for z in (1.31,1.75,2.39,3.19,3.81,4.17):
          h=ray(n,(18.,y,z),(-1.,0.,0.),8.)
          if h is None or abs(h[0]-DATUM)>.002:raise ValueError("Fixed crosshead no longer provides a planar T datum")
          q0.append(h[0])
    for x in (33.5,46.33,62.54,84.54,114.37,140.89,163.22,189.61,212.19,231.33):
       for sign in (-1.,1.):
          h=ray(RULE,(x,sign*24.,8.23),(0.,-sign,0.),14.)
          if h is None or abs(h[1]-sign*EDGE)>.004:raise ValueError("Useful straightedge is no longer straight")
    return {"captured_angle_slots":len(SET),"fixed_datum_mm":np.mean(q0),
     "pivot_radial_clearance_mm":(min(piv),max(piv)),"latch_fork_clearance_mm":(min(fork),max(fork)),
     "cup_contact_clearance_mm":(min(stop),max(stop)),"true_blind_cup_basis_rays":len(base),
     "detent_nose_to_bottom_mm":float(M[PEG][0][:,2].min()-max(base)),"crosshead_datum_rays":len(q0)}

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Editable T-square part inventory changed")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    P=np.concatenate([a[0] for a in M.values()]);E=np.ptp(P,axis=0)
    if not 290.1<E[0]<292.1 or not 122.5<E[1]<123.5 or not 15.80<E[2]<15.88:
        raise ValueError(f"Wrong square dimensions {E}")
    print("H462 actual "+fmt+" "+json.dumps(dict(specs(M),parts=len(M),mm=list(E))))

def tape(Q,z0,z1,w=.22):
    A=np.asarray(Q,dtype=float);v=np.gradient(A,axis=0);v=np.c_[-v[:,1],v[:,0]]
    v/=np.linalg.norm(v,axis=1)[:,None]
    h=np.broadcast_to(np.asarray(w),len(A))*.5
    a=xy(A-h[:,None]*v,z0);b=xy(A+h[:,None]*v,z0)
    c=xy(A-h[:,None]*v,z1);d=xy(A+h[:,None]*v,z1)
    D=Stitch()
    for i in range(len(A)-1):
        j=i+1
        for P,Q in ((a,b),(c,d),(a,c),(b,d)):D.face(P[i],P[j],Q[j]);D.face(P[i],Q[j],Q[i])
    for i in (0,len(A)-1):D.face(a[i],b[i],d[i]);D.face(a[i],d[i],c[i])
    return D.data()

def rz(theta):
    a=math.radians(theta);c=math.cos(a);s=math.sin(a)
    return np.asarray([[c,-s,0.],[s,c,0.],[0.,0.,1.]],dtype=np.float64)

def card():
    b=solid("Photo only modern warm maple drawing board",(.470,.321,.167),.768)
    h=solid("Photo only warm natural drawing paper",(.657,.569,.419),.839)
    l=solid("Photo only primary sage graphite stroke",(.121,.159,.109),.749)
    p=solid("Photo only quiet old sienna earlier datum",(.366,.265,.144),.764)
    left=DATUM+.037;w=237.98;cx=left+w*.5;D=[]
    for z,k in ((.011,.981),(.318,.998),(.69,1.),(5.89,1.),(6.38,.998),(6.69,.988)):
        D.append(place_rr(w*k,181.8*k,5.81*k,z,cx,4.8))
    mesh("Photo only straight-edged warm drafting board",loft(D),b)
    mesh("Photo only original soft-oat work paper",box(cx+2.1,4.1,6.699,BOARD,231.7,174.32,3.45),h)
    R=rz(30.)[:2,:2]
    t=np.linspace(31.4,177.9,185);q=np.c_[t,np.full(len(t),-EDGE-.205)]@R.T
    D=tape(q,BOARD+.005,BOARD+.023,.375)
    mesh("Photo only new graphite proof traced at 30 degrees",D,l)
    t=np.linspace(29.0,204.,176);q0=np.c_[t,np.full(len(t),-EDGE-.224)]
    mesh("Photo only lower perpendicular reference stroke",tape(q0,BOARD+.003,BOARD+.021,.207),p)
    for j,x in enumerate((52.4,74.2,98.5,123.5,146.1,171.5)):
       a=np.c_[np.full(9,x),np.linspace(-EDGE-2.41,-EDGE-5.67,9)]@R.T
       mesh(f"Photo only offset angled drafting witness {j}",tape(a,BOARD+.004,BOARD+.019,.170),p)

VIEWS={
 "hero":((.219854,-.358226,.414903),(.101854,.008774,.016903),.380),
 "angle":((.193169,-.387299,.393176),(.060169,-.063299,.002176),.396),
 "use":((.234251,-.341418,.432193),(.117251,.000582,.003193),.414),
 "lock":((-.026,-.198,.155),(-.008,.007,.021),.137)
}

def matrix(R,z=0.):
    return Matrix(tuple(tuple(float(v) for v in t) for t in np.c_[R,[0.,0.,z*.001]])+((0.,0.,0.,1.),))

def stage(s,v):
    angle={"hero":0.,"angle":-45.,"use":30.,"lock":-18.}[v]
    O=rz(angle)
    for n in (RULE,TAIL,PEG,INDEX):
        p=s.objects[n];p.matrix_world=matrix(O,LIFT if n==PEG and v=="lock" else 0.)@p.matrix_world
    if v=="use":card()

def lights(s):
    L=(
      ((-.123,-.315,.433),14.8,.170,.276,(1.,.875,.719),(.079,-.006,.015)),
      ((.353,-.163,.196),7.1,.112,.156,(.881,.940,1.),(.073,-.002,.016)),
      ((.269,.212,.358),10.3,.153,.237,(1.,.910,.788),(.105,.016,.013)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.112,.132,.117,1.);B["Strength"].default_value=.417
    s.view_settings.exposure=-.231
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.190,.229,.202,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    s=load(out,ASSET,fmt);stage(s,view)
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
