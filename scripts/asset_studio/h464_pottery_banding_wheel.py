"""H464 / Silt Bloom, original hand-turned pottery banding wheel with a keyed removable ware bat.
A bell base, retained coaxial sleeve bearing, five true clay-centering grooves and two asymmetric flush-access bat keys.
For bench decorating and hand forming only, not an electric throwing wheel or a food-service rotary platter.
Category context only: https://www.nidec.com/en/products/other-products/pottery-product-equipment/banding-wheels/NSCJ-HandTurning/
Bat context only: https://shop.amaco.com/model-c-brent-pottery-wheel-110v/
Visual and geometric model; no load, tolerances-for-manufacture, friction, wear or speed claims.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|bare|use|service [width] [samples]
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

ASSET="H464"
BASE="01 Hollow sage cast pedestal with recessed bearing socket"
SLEEVE="02 True bronze sleeve bearing and retaining shoulder"
THRUST="03 Separate dark axial thrust washer"
ROTOR="04 Hand-driven wheel head with five true clay centering grooves"
KEEP="05 Captive retaining shoulder beneath the sleeve"
BAND="06 Sienna molded grip rim for hand turning"
PINS=("07 Small fixed ceramic-bat key","08 Large fixed ceramic-bat key")
BAT="09 Removable one-orientation composite pottery bat"
FEET=tuple(f"1{j} Broad soft cork support foot" for j in range(3))
FERN="Low-gloss sage powdered metal base"
BRONZE="Dark warm satin bronze bearing"
SOFT="Warm dark graphite thrust finish"
TABLE="Warm oat mineral wheel surface with subdued rings"
RIM="Muted burnt-sienna textured soft grip"
BOARD="Smoked parchment and muted green pottery bat"
POLISH="Quiet pale champagne pin shoulders"
CORK="Quiet bark-brown low slip feet"
OWN={BASE:FERN,SLEEVE:BRONZE,THRUST:SOFT,ROTOR:TABLE,KEEP:BRONZE,BAND:RIM,
     **{n:POLISH for n in PINS},BAT:BOARD,**{n:CORK for n in FEET}}
AZ=np.arange(144,dtype=np.float64)*math.tau/144.
UNIT=np.c_[np.cos(AZ),np.sin(AZ)]
KEYX=53.40
HEAD=68.287
BATZ=68.389
TOP=74.914
GR=(23.19,37.92,52.28,64.36,77.31)
FEET_XY=tuple((66.30*math.cos(a),66.30*math.sin(a)) for a in (.23,.23+math.tau/3.,.23+2.*math.tau/3.))

BO=((2.221,68.16),(2.598,72.05),(3.226,75.27),(4.44,77.42),(6.00,78.03),(8.95,78.31),
    (11.05,77.39),(12.78,75.27),(14.09,71.18),(15.04,65.59),(15.81,58.88),(16.67,51.43),
    (18.09,44.14),(20.42,36.51),(23.64,30.74),(27.89,26.86),(32.09,24.56),
    (37.61,22.91),(42.87,21.37),(47.48,20.48),(49.98,20.018),(51.38,19.91),(51.89,19.60))
BI=((2.221,57.32),(2.43,57.11),(3.77,56.82),(6.67,55.31),(8.98,52.18),(10.55,45.29),
    (14.17,37.89),(19.36,25.77),(23.28,17.73),(25.27,15.99),(28.31,15.512),(30.37,15.397),
    (34.45,15.381),(46.74,15.381),(50.87,15.381),(51.53,15.393),(51.89,15.506))
SO=((29.544,14.922),(29.72,15.111),(30.112,15.236),(31.42,15.244),(48.8,15.244),
    (50.55,15.245),(51.91,15.256),(51.952,18.07),(52.11,18.501),(52.722,18.575),
    (53.029,18.472),(53.071,18.276))
SI=((29.544,9.568),(29.759,9.41),(30.28,9.321),(31.96,9.304),(48.41,9.304),
    (51.28,9.311),(52.64,9.349),(53.071,9.477))
THR=((53.135,18.11),(53.196,18.49),(53.28,18.632),(53.662,18.631),(53.786,18.489),
     (53.806,18.302),(53.806,9.519),(53.734,9.385),(53.219,9.382),(53.135,9.481))
KO=((26.02,10.12),(26.098,10.64),(26.284,11.108),(26.675,11.301),(28.481,11.304),(28.862,11.246),
    (29.025,11.076),(29.046,10.18),(29.046,9.266),(28.871,9.202),(26.466,9.201),(26.159,9.221),(26.02,9.293))
R0=((25.461,8.032),(25.542,8.447),(25.749,8.793),(26.16,9.017),(26.599,9.073),(29.11,9.085),
    (31.9,9.115),(46.1,9.115),(52.84,9.117),(53.532,9.138),(53.864,9.266),(53.93,9.672),
    (53.972,11.618),(53.992,17.63),(54.029,23.08),(54.165,28.54),(54.58,38.122),(55.309,49.828),
    (56.173,61.77),(57.249,74.38),(58.15,83.05),(59.193,89.705),(60.684,93.316),
    (61.321,94.113),(61.371,94.000),(62.20,94.244),(63.44,94.607),(64.658,94.991),
    (65.633,95.114),(66.71,95.269),(66.815,95.473),
    (67.635,94.944),(68.006,94.301),(68.231,93.33),(HEAD,92.48))
GRIP=((61.371,94.812),(61.59,95.383),(61.91,95.742),(62.381,95.941),(63.70,96.02),
      (65.161,96.06),(66.286,95.95),(66.669,95.712),(66.815,95.499),(66.71,95.285),
      (65.633,95.13),(64.658,95.004),(63.44,94.624),(62.20,94.26),(61.371,94.004))
BLAY=((BATZ,86.39),(68.516,86.71),(68.791,87.35),(69.17,87.64),(69.67,87.86),(73.56,87.886),
      (74.213,87.76),(74.626,87.48),(74.857,87.02),(TOP,86.79))

class Stitch:
    def __init__(self,mode=1):
        self.mode=mode
        self.P=[];self.F=[];self.U=[];self.I={}
    def face(self,*pp):
        ix=[]
        for q in pp:
            x,y,z=q=tuple(round(float(v),8) for v in q)
            if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
            ix.append(self.I[q]);self.U.append([.5+x/197.,.5+y/197.])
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







def spin(Q,ring=False,x=0.,y=0.,flute=False,style=1):
    rings=[]
    for z,r in Q:
        if flute and r>95.25:
            a=np.interp(z,(61.6,62.38,65.17,66.25),(0.,1.,1.,0.),left=0.,right=0.)
            w=(.5+.5*np.cos(AZ*42.))**5
            g=r-.241*a*w
        else:g=np.full(len(AZ),r)
        rings.append(xy(UNIT*g[:,None]+[x,y],z))
    return loft(rings,ring,mode=style)

def turntop():
    Q=list(R0)
    for r in reversed(GR):
        Q.extend(((HEAD,r+.731),(HEAD-.041,r+.474),(HEAD-.147,r+.319),
                  (HEAD-.299,r+.200),(HEAD-.323,r+.049),(HEAD-.294,r-.113),
                  (HEAD-.151,r-.268),(HEAD-.046,r-.435),(HEAD,r-.663)))
    Q.extend(((HEAD,9.69),(HEAD,2.74)))
    return spin(Q)

def bat():
    D=Stitch();a=np.linspace(-math.pi*.5,math.pi*.5,151)
    arc=np.c_[np.cos(a),np.sin(a)];arc[0,0]=arc[-1,0]=0.
    seam=np.c_[np.zeros(47),np.linspace(1.,-1.,49)[1:-1]]
    raw=np.r_[arc,seam]
    def quad(P,Q,R,S):D.face(P,Q,R);D.face(P,R,S)
    for sign in (1.,-1.):
        x0=sign*KEYX;U=[];I=[]
        for z,r in BLAY:
            W=raw*r*np.asarray([sign,1.]);v=W-[x0,0.]
            a0=np.arctan2(v[:,1],v[:,0])
            if sign>0.:rx,ry=2.836,2.836
            else:rx,ry=2.887,2.526
            d=np.interp(z,(BATZ,69.36,73.89,TOP),(.166,0.,0.,.154))
            A=np.c_[(rx+d)*np.cos(a0),(ry+d)*np.sin(a0)]
            U.append(xy(W,z));I.append(xy(A+[x0,0.],z))
        D.join(U[0],I[0]);D.join(U[-1],I[-1])
        for j in range(len(U)-1):
            D.join(I[j],I[j+1])
            for k in range(len(arc)-1):quad(U[j][k],U[j][k+1],U[j+1][k+1],U[j+1][k])
    return D.data()

def buttons(s):
    bx=-KEYX if s==0 else KEYX
    r=2.324 if s==0 else 2.619
    return spin(((68.215,r-.207),(68.269,r+.641),(68.316,r+.610),(68.36,r+.145),
        (68.556,r+.016),(69.346,r),(72.922,r),(73.817,r-.033),
        (74.182,r-.144),(74.363,r-.334),(74.469,r-.584)),x=bx)

def support(x,y):
    Q=((.012,10.16),(.122,10.77),(.327,11.11),(.715,11.309),(1.694,11.37),(2.127,11.315),
       (2.291,11.022),(2.339,10.318))
    return spin(Q,x=x,y=y)

def parts():
    D={BASE:spin(BO+BI[::-1],True),SLEEVE:spin(SO+SI[::-1],True),THRUST:spin(THR,True),
      ROTOR:turntop(),KEEP:spin(KO,True),BAND:spin(GRIP,True,flute=True),
      PINS[0]:buttons(0),PINS[1]:buttons(1),BAT:bat()}
    D.update({n:support(x,y) for n,(x,y) in zip(FEET,FEET_XY)})
    return D

def solid(n,c,r,m=0.):
    v=bpy.data.materials.new(n);v.use_nodes=True;v.diffuse_color=(*c,1.)
    p=v.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1.);p["Roughness"].default_value=r;p["Metallic"].default_value=m
    return v





def material_set(out):
    rng=np.random.default_rng(464725)
    a1=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(a1,a1)
    a=lattice(rng,26);b=lattice(rng,120);c=lattice(rng,398);d=lattice(rng,65)
    X=(U-.5)*197.;Y=(V-.5)*197.;R=np.hypot(X,Y)
    ring=np.zeros_like(U)
    for r in GR:ring=np.maximum(ring,np.clip(1.-np.abs(R-r)/.515,0.,1.))
    speck=np.maximum(0.,c*.922+b*.475-.545)**3
    grain=np.sin(math.tau*(49.*U+.41*a+.67*d))+.33*np.cos(math.tau*(96.*U+.59*b))
    M={}
    for n,col,r,f,h in (
       (FERN,(.130,.224,.173),.598,.059*a+.047*b+.043*c-.153*speck,.0052*b+.0061*c-.015*speck),
       (TABLE,(.480,.358,.225),.625,.071*a+.049*b+.048*c-.185*speck-.13*ring,.0053*b+.005*c-.0079*ring),
       (BOARD,(.292,.333,.237),.687,.087*a+.069*b+.045*c-.218*speck,.0043*b+.0065*c-.016*speck),
       (CORK,(.209,.124,.058),.815,.107*a+.123*b+.054*c-.362*speck,.0048*grain+.013*b-.026*speck)):
        col=np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None]
        M[n]=material(out,n,col,r+.045*a+.017*c,h,191.6)
    M[BRONZE]=solid(BRONZE,(.383,.230,.106),.473,.590)
    M[SOFT]=solid(SOFT,(.123,.105,.079),.732)
    M[RIM]=solid(RIM,(.330,.123,.072),.666)
    M[POLISH]=solid(POLISH,(.490,.359,.175),.427,.598)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Silt Bloom authored physical UV physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:
        f.material_index=0;f.use_smooth=n!=BAT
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
        o["design intent"]="Manual home pottery decorating and forming; no electric drive or service capacity claims."
        if n==BAT:o["assembly intent"]="Lift along Z; asymmetric key seats select just one mounting orientation."
        if n==ROTOR:o["assembly intent"]="Turning head, rim, keys, keeper, and seated bat rotate together about Z."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
        export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (FERN,TABLE,BOARD,CORK):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    if o.name==BAT and len(b.verts)-len(b.edges)+len(b.faces)!=-2:raise ValueError("Two true key seats not preserved")
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def mechanics(M):
    def ray(n,p,d,l):return cast(M[n][1],p,d,l)
    def radius(n,x,y,z,a,outer=False):
        d=np.asarray([math.cos(a),math.sin(a),0.]);p=np.asarray([x,y,z])
        if outer:p+=22.*d
        q=ray(n,p,-d if outer else d,22.)
        if q is None:raise ValueError(f"Missing mechanical bore {n} z={z:.5f}, azimuth={a:.5f}")
        return float(math.hypot(q[0]-x,q[1]-y))
    sleeve=[];seated=[];bats=[];lift=[];washer=[];grooves=[];pad=[]
    for a in np.linspace(0.,math.tau,36,endpoint=False):
        for z in (31.232,34.93,40.92,47.79,50.82):
            sleeve.append(radius(SLEEVE,0.,0.,z,a)-radius(ROTOR,0.,0.,z,a,True))
            seated.append(radius(BASE,0.,0.,z,a)-radius(SLEEVE,0.,0.,z,a,True))
        for i,key in enumerate(PINS):
            x=KEYX*(1. if i else -1.)
            for z in (69.83,70.97,72.58,73.34,74.023):
                bats.append(radius(BAT,x,0.,z,a)-radius(key,x,0.,z,a,True))
            for u in (.071,.38,.81,1.22,1.87,2.19):
                p=np.array([x+math.cos(a)*u,math.sin(a)*u,76.2])
                if ray(BAT,p,(0.,0.,-1.),8.0) is not None:
                    raise ValueError(f"True vertical exchange bat aperture blocked at {(x,a,u)}")
        for r in (11.92,13.55,15.88,17.12):
            p=(r*math.cos(a),r*math.sin(a),54.00)
            f=ray(ROTOR,(p[0],p[1],53.84),(0.,0.,1.),1.7)
            h=ray(THRUST,p,(0.,0.,-1.),2.)
            low=ray(THRUST,(p[0],p[1],52.97),(0.,0.,1.),1.)
            base=ray(SLEEVE,(p[0],p[1],53.105),(0.,0.,-1.),1.)
            if any(x is None for x in (h,f,low,base)):raise ValueError("Missing axial thrust land")
            washer.append((f[2]-h[2],low[2]-base[2]))
        for r in GR:
            p=(r*math.cos(a),r*math.sin(a),71.4)
            h=ray(ROTOR,p,(0.,0.,-1.),5.8)
            if h is None:raise ValueError("Wheel centering groove does not have a floor")
            grooves.append(HEAD-h[2])
        for r in (9.21,33.65,58.43,69.15,83.18):
            p=np.asarray([r*math.cos(a),r*math.sin(a),70.3])
            h=ray(ROTOR,p,(0.,0.,-1.),3.)
            q=ray(BAT,p+np.asarray([0.,0.,-2.0]),(0.,0.,1.),9.)
            if h is None or q is None:raise ValueError("Bat does not sit above physical wheel land")
            pad.append(q[2]-h[2])
    if not .173<min(sleeve)<.204 or not .122<min(seated)<.156 or not .175<min(bats)<.258:
        raise ValueError(f"Rotor, bearing seat or keyed bat fit changed {min(sleeve),min(seated),min(bats)}")
    if min(grooves)<.305 or max(grooves)>.340 or min(pad)<.091 or max(pad)>.115:
        raise ValueError(f"Invalid centering groove or axial bat seating {min(grooves),max(grooves),min(pad),max(pad)}")
    if not all(.147<f<.233 and .051<b<.077 for f,b in washer):
        raise ValueError(f"Axial bearing contact drift {min(washer),max(washer)}")
    # Whole sleeve cannot escape upward after the keeper has engaged its underside.
    for a in np.linspace(0.,math.tau,24,endpoint=False):
        p=(10.46*math.cos(a),10.46*math.sin(a))
        q0=ray(KEEP,(p[0],p[1],29.14),(0.,0.,-1.),2.)
        q1=ray(SLEEVE,(p[0],p[1],29.21),(0.,0.,1.),3.)
        if q0 is None or q1 is None:raise ValueError("Retainer or stop not a true axle shoulder")
        lift.append(q1[2]-q0[2])
    if not .48<min(lift)<.52:raise ValueError("Keeper no longer axially captures the head")
    wrong=radius(PINS[1],KEYX,0.,72.41,math.pi/2.,True)-radius(BAT,-KEYX,0.,72.41,-math.pi/2.)
    if wrong<.078:raise ValueError("Intended asymmetric 180-degree lockout lost")
    return {"plain_bearing_radial_fit_mm":(min(sleeve),max(sleeve)),"bearing_seat_fit_mm":(min(seated),max(seated)),
      "bat_key_radial_fit_mm":(min(bats),max(bats)),"mechanical_centering_groove_depth_mm":(min(grooves),max(grooves)),
      "bat_lift_clear_aperture_rays":36*2*6,"seating_height_reserve_mm":(min(pad),max(pad)),
      "rotor_axial_retention_mm":min(lift),"reversed_bat_normal_interference_mm":wrong,
      "thrust_spacing_mm":(min(x[0] for x in washer),min(x[1] for x in washer))}

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Editable pottery wheel inventory changed")
    M={n:inspect(objects[n],g,fmt) for n,g in OWN.items()}
    P=np.concatenate([d[0] for d in M.values()]);E=np.ptp(P,axis=0)
    if max(abs(E-[191.93378,192.12,74.902]))>.051:raise ValueError(f"Wrong pottery turntable sizes {E}")
    print("H464 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def work():
    clay=solid("Photo only warm pale bisque unfinished clay",(.532,.372,.211),.726)
    ink=solid("Photo only original moody sage handpainted slip bands",(.196,.302,.197),.745)
    Z=TOP+.006
    wall=((0.,33.12),(.213,35.38),(1.251,36.34),(2.767,37.723),(4.77,40.41),(7.56,44.188),
        (12.55,48.625),(18.32,52.57),(23.60,54.12),(29.83,55.79),(36.45,56.42),(43.79,56.11),
        (49.61,55.28),(54.28,54.13),(57.74,53.95),(61.02,54.17),(63.92,54.81),(64.84,54.65))
    inside=((7.11,4.63),(7.624,16.80),(8.43,28.42),(10.88,35.53),(14.50,42.32),(18.37,46.68),
           (22.47,48.97),(30.93,50.87),(38.13,51.07),(45.60,50.61),(52.19,49.59),(58.32,49.428),
           (62.71,50.43),(64.39,51.152),(64.87,52.70))
    mesh("Photo only handmade bisque demonstration bowl",spin(tuple((z+Z,r) for z,r in wall+inside[::-1])),clay)
    w=np.asarray(wall)
    for j,(b,t) in enumerate(((29.17,30.83),(35.21,35.93),(47.52,48.62))):
        z=np.linspace(b,t,13)
        g=np.interp(z,w[:,0],w[:,1]);Q=[]
        for k,(x,r) in enumerate(zip(z,g)):
            smooth=.132*np.sin(3.*AZ+j*.65)+.062*np.cos(9.*AZ+j*.31)
            Q.append(xy(UNIT*(r+.053) ,Z+x+smooth))
        for k,(x,r) in enumerate(zip(z[::-1],g[::-1])):
            smooth=.132*np.sin(3.*AZ+j*.65)+.062*np.cos(9.*AZ+j*.31)
            Q.append(xy(UNIT*(r+.018) ,Z+x+smooth))
        mesh(f"Photo only quiet circumferential glaze band {j}",loft(Q,True),ink)
    coral=solid("Photo only close-grain warm umber glaze brush grip",(.282,.124,.050),.636)
    metal=solid("Photo only creamy satin ferrule",(.490,.326,.173),.441,.57)
    tip=solid("Photo only rounded dry glaze brush",(.225,.181,.109),.804)
    u=math.radians(16.9);d=np.asarray([math.cos(u),math.sin(u),0.]);s=np.asarray([-d[1],d[0],0.])
    P=np.asarray([-54.,-112.,3.42]);Q=UNIT[:,0,None]*s+UNIT[:,1,None]*np.array([0.,0.,1.])
    def brush(seq):return loft([P+x*d+r*Q for x,r in seq])
    mesh("Photo only original glazing brush handle",brush(((0.,2.68),(1.46,3.18),(8.44,3.36),(16.4,3.25),(44.,2.89),(65.3,2.541))),coral)
    mesh("Photo only original glazing brush ferrule",brush(((65.33,2.517),(65.87,2.693),(70.62,2.78),(74.51,2.713),(76.7,2.429))),metal)
    mesh("Photo only original glazing brush rounded tuft",brush(((76.72,2.375),(78.74,2.79),(81.68,3.058),(85.3,2.251),(87.4,1.224))),tip)

VIEWS={
 "hero":((.208,-.295,.258),(-.002,-.002,.036),.312),
 "bare":((.157,-.204,.261),(-.002,-.004,.039),.316),
 "use":((.201,-.301,.247),(0.,-.015,.063),.354),
 "service":((.197877,-.333727,.328885),(.083877,.000273,.062885),.550)
}

def shift(x=0.,y=0.,z=0.):
    return Matrix.Translation((x*.001,y*.001,z*.001))

def stage(s,v):
    if v=="bare":s.objects[BAT].hide_render=True
    elif v=="use":work()
    elif v=="service":
        for n,T in {
          SLEEVE:shift(0.,0.,20.55),THRUST:shift(0.,0.,27.63),
          ROTOR:shift(0.,0.,51.4),BAND:shift(0.,0.,51.4),
          PINS[0]:shift(0.,0.,51.4),PINS[1]:shift(0.,0.,51.4),
          KEEP:shift(-117.,-11.1,-26.01),
          BAT:shift(203.2,13.5,-68.377),
        }.items():o=s.objects[n];o.matrix_world=T@o.matrix_world

def lights(s,v):
    z=.049 if v!="use" else .080
    L=(
      ((-.218,-.239,.348),11.2,.133,.230,(1.,.864,.709),(-.009,-.007,z)),
      ((.219,-.118,.156),4.77,.077,.143,(.889,.948,1.),(.024,-.004,z)),
      ((.226,.241,.292),8.89,.116,.217,(1.,.901,.787),(.005,.013,z)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.124,.143,.133,1.);B["Strength"].default_value=.407
    s.view_settings.exposure=-.247
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.208,.240,.200,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    s=load(out,ASSET,fmt);stage(s,view)
    c=studio(s);lights(s,view);p,t,z=VIEWS[view]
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
