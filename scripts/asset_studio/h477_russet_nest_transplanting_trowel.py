"""H477 / Russet Nest, original rounded hand trowel for moving a small ornamental root plug.
A dished blunt scoop, continuous curved neck, solid long-grain grip, real blind receiver and separate ferrule.
Category context only: https://www.gardena.com/int/products/soil-ground/garden-tools/narrow-hand-trowel/967095801.html
The decorative potted plant is a photo fixture, not part of either archive. Geometry/fit only; no load or outdoor durability claim.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|side|use|socket|bowl [width] [samples]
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

ASSET="H477"
HEAD="01 Continuous blunt dished head and curved neck"
GRIP="02 Sculpted elm grip with blind oval socket"
BOLSTER="03 Separate bronze ferrule real oval bore"
PINE="Fern-charcoal head with subtle mineral enamel"
ELM="Warm elm with long-grain tactile oil finish"
BRONZE="Satin warm bronze ferrule"
OWN={HEAD:PINE,GRIP:ELM,BOLSTER:BRONZE}
CX=19.520
ARC=np.arange(128)*math.tau/128.
Y=np.cos(ARC)
Z=np.sin(ARC)
UP=np.asarray([0.,0.,1.])
AX=np.asarray([1.,0.,0.])
# x, half width, floor reference, half material thickness, rolled side rise.
# The tip is intentionally broadly rounded and every cross-section retains a round rim.
PAN=(
 (-126.75,2.35,9.35,1.18,.071),(-126.23,5.10,9.25,1.57,.340),
 (-124.98,8.82,9.01,1.79,.92),(-121.91,13.51,8.04,1.89,2.31),
 (-117.3,17.82,6.41,1.94,4.88),(-109.2,22.05,4.95,1.98,8.12),
 (-96.1,25.17,4.04,2.07,11.52),(-78.6,26.21,4.09,2.16,13.22),
 (-60.8,24.91,4.95,2.21,14.63),(-45.1,21.03,7.45,2.31,13.31),
 (-33.2,16.94,11.22,2.69,9.31),(-22.8,12.4,14.92,3.31,4.59),
 (-14.3,9.82,17.72,4.28,1.52),(-7.3,8.53,19.05,5.22,.32),
 (-.2,8.12,CX,5.74,0.),(25.85,8.12,CX,5.74,0.),
 (27.15,7.95,CX,5.56,0.),(27.68,7.56,CX,5.12,0.))
WOOD=(
 (12.65,12.32,9.94),(13.14,13.03,10.53),(17.30,13.91,11.38),(26.91,15.72,12.73),
 (39.28,16.31,13.94),(52.49,15.56,14.36),(65.12,15.11,13.98),
 (83.42,15.39,14.29),(101.31,16.32,15.28),(111.62,17.14,15.63),
 (118.81,16.92,14.82),(123.44,14.81,12.76),(126.77,10.74,9.10),
 (128.34,6.05,5.34),(128.81,3.22,2.83))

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

def sweep(table,step=.62):
    """Shape-preserving Hermite loft; exact named station values are retained."""
    P=np.asarray(table,dtype=float);H=np.diff(P[:,0]);Q=P[:,1:]
    V=np.diff(Q,axis=0)/H[:,None];D=np.zeros_like(Q);D[0]=V[0];D[-1]=V[-1]
    for i in range(1,len(P)-1):
        m=(V[i-1]*V[i])>0.
        a=2.*H[i]+H[i-1];b=H[i]+2.*H[i-1]
        D[i,m]=(a+b)/(a/V[i-1,m]+b/V[i,m])
    R=[]
    for i,h in enumerate(H):
        for u in np.linspace(0.,1.,int(math.ceil(h/step))+1,endpoint=False):
            u2=u*u;u3=u*u2
            R.append(np.r_[P[i,0]+u*h,Q[i]*(2*u3-3*u2+1)+h*D[i]*(u3-2*u2+u)+
                        Q[i+1]*(-2*u3+3*u2)+h*D[i+1]*(u3-u2)])
    return np.r_[R,[P[-1]]]

def xy(P,z):
    return np.c_[P,np.broadcast_to(z,len(P))]

def ring(x,w,h,z=CX,camber=0.):
    return np.c_[np.full(len(ARC),x),w*Y,z+h*Z+camber*(.68*Y*Y+.32*Y**4)]

def x_uv(d):
    p,f,u=d;A=p[np.asarray(f)];u=.500+np.stack((A[:,:,0]/294.,A[:,:,1]/78.+.135*(A[:,:,2]-CX)/36.),axis=-1)
    return p,f,u.reshape(-1,2)

def head():
    return x_uv(loft([ring(x,w,t,z,r) for x,w,z,t,r in sweep(PAN)]))

def grip():
    P=[ring(x,w,h) for x,w,h in sweep(WOOD,.79)]
    I=[ring(x,w,h) for x,w,h in ((12.65,11.100,8.410),(13.01,10.728,8.149),(16.36,10.728,8.149),
       (16.57,10.550,7.971),(16.74,8.533,6.129),(17.19,8.385,6.004),
       (26.46,8.385,6.004),(29.05,8.385,6.004),(29.47,8.178,5.797),(29.61,7.69,5.36))]
    return x_uv(loft(I[::-1]+P))

def bolster():
    external=[ring(x,w,h) for x,w,h in ((.16,9.09,6.74),(.41,9.48,7.14),
      (1.08,9.62,7.34),(2.31,10.01,7.68),(5.6,11.0,8.67),(9.83,12.37,9.82),
      (11.9,13.11,10.49),(12.36,12.71,10.18),(12.48,12.30,9.92),
      (12.48,10.544,7.963),(15.76,10.544,7.963),(16.04,10.312,7.730))]
    inner=[ring(x,w,h) for x,w,h in ((16.04,8.442,6.092),(15.56,8.359,5.980),(.63,8.359,5.980),(.16,8.526,6.153))]
    return x_uv(loft(external+inner,True))

def parts():
    return {HEAD:head(),GRIP:grip(),BOLSTER:bolster()}

def material_set(out):
    rng=np.random.default_rng(477491);u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u);a=lattice(rng,17);b=lattice(rng,76);c=lattice(rng,237);d=lattice(rng,657)
    gr=np.sin(math.tau*(75.6*V+.85*a+.331*np.sin(2.8*U+.89*V)+.184*b))
    fine=np.cos(math.tau*(173.3*V+.523*a+.18*c+.23*np.sin(2.18*U)))
    coated=.071*a+.060*b+.064*c+.036*d
    wood=.145*gr+.042*fine+.071*a+.043*c
    M={}
    for n,col,r,f,h in (
        (PINE,(.128,.216,.167),.492,coated,.0095*c+.0121*d+.006*b),
        (ELM,(.422,.239,.116),.539,wood,.0093*gr+.0046*fine+.0098*c+.006*b)):
        base=np.array(col,np.float32)[None,None,:]*(1.+f)[...,None]
        M[n]=material(out,n,base,r+.042*a+.036*c,h,471.)
    M[BRONZE]=solid(BRONZE,(.503,.304,.137),.406,.683)
    return M
def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Russet Nest original finish UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Indoor narrow repotting scoop with a blunt compound-curved head. The photo fixtures are not exported."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (PINE,ELM):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=0 if o.name==BOLSTER else 2
    if len(b.verts)-len(b.edges)+len(b.faces)!=g:raise ValueError("A repaired seam or real fastener cavity was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def surface(x,y):
    cross=sweep(PAN)
    w,c,t,r=(float(np.interp(x,cross[:,0],cross[:,q])) for q in range(1,5))
    d=y/w
    return c+t*math.sqrt(max(0.,1.-d*d))+r*(.68*d*d+.32*d**4)

def mechanics(M):
    def hit(n,p,d,l):return cast(M[n][1],p,d,l)
    curve=[];pan=[];blunt=[];head_to_grip=[];head_to_collar=[];collar_to_grip=[]
    for x in np.linspace(-112.614,-44.197,33):
        L=[]
        for y in (0.,-9.83,9.83,-16.32,16.32):
            a=hit(HEAD,(x,y,38.),-UP,38.);b=hit(HEAD,(x,y,-2.43),UP,40.)
            if a is None or b is None or abs(a[2]-surface(x,y))>.023 or not 2.03<a[2]-b[2]<4.67:
                raise ValueError("The continuous bowl floor and full blunt thickness must exist in the real archive")
            L.append(a[2]);pan.append(float(a[2]-b[2]))
        o=min(L[3:])-L[0]
        if not 2.12<o<10.2 or min(L[1:3])<=L[0]:raise ValueError("The scooped head is not concave near the useful root-ball seat")
        curve.append(float(o))
    for y in (-2.07,-1.047,.019,1.147,2.027):
        f=hit(HEAD,(-137.,y,9.36),AX,13.0)
        a=hit(HEAD,(-126.24,y,18.4),-UP,12.);b=hit(HEAD,(-126.24,y,3.41),UP,12.)
        if f is None or a is None or b is None or not 2.62<a[2]-b[2]<3.2 or not -126.751<f[0]<-126.748:
            raise ValueError("Rounded front cap disappeared or resolved as a cutting edge")
        blunt.append(float(a[2]-b[2]))
    for j in range(48):
        t=(j+.291)*math.tau/48.;d=np.asarray([0.,math.cos(t),math.sin(t)])
        for x,A,B,arr,r in ((4.31,HEAD,BOLSTER,head_to_collar,9.81),(22.37,HEAD,GRIP,head_to_grip,9.87),
                              (14.723,BOLSTER,GRIP,collar_to_grip,12.31)):
            q=np.asarray([x,0.,CX])
            a=hit(A,q+d*r,-d,r-4.21);b=hit(B,q,d,r)
            if a is None or b is None:raise ValueError("Missing oval neck, separate ferrule, or wood receiver")
            arr.append(float((b-a)@d))
    if not (.238<min(head_to_collar)<max(head_to_collar)<.252 and .262<min(head_to_grip)<max(head_to_grip)<.278 and
            .182<min(collar_to_grip)<max(collar_to_grip)<.194):
        raise ValueError(f"Measured joint seat is not the intended nonintersecting fit: {[(min(b),max(b)) for b in (head_to_collar,head_to_grip,collar_to_grip)]}")
    back=hit(HEAD,(34.,0.,CX),-AX,11.)
    blind=hit(GRIP,(18.74,0.,CX),AX,16.)
    if back is None or blind is None or not 1.91<blind[0]-back[0]<1.95:
        raise ValueError("Shank hits blind wood back or cavity no longer ends")
    opened=[]
    for y in np.linspace(-6.19,6.19,11):
        for dz in (-2.3,-1.01,.011,1.21,2.42):
            p=np.asarray([-2.1,y,CX+dz])
            if hit(BOLSTER,p,AX,21.) is not None:raise ValueError("The ferrule is not genuinely open")
            a=hit(GRIP,p,AX,44.)
            if a is None or abs(a[0]-29.61)>.0012:raise ValueError("The deep socket is not genuinely recessed through the collar")
            opened.append(float(a[0]))
    # The rim cups a small rounded demonstration plug rather than acting as a flat turner.
    supported=[]
    for x in np.linspace(-86.24,-66.85,13):
        for y in np.linspace(-5.17,5.26,9):
            a=hit(HEAD,(x,y,37.),-UP,37.)
            if a is None or abs(a[2]-surface(x,y))>.013:raise ValueError("The functional plug footprint must be a true continuous curved basin")
            supported.append(float(a[2]))
    return dict(continuous_scoop_sections=len(curve),actual_dish_sidewall_mm=[min(curve),max(curve)],
      actual_curved_floor_thickness_mm=[min(pan),max(pan)],rounded_tip_thickness_mm=[min(blunt),max(blunt)],
      real_axial_ferrule_and_socket_witnesses=len(opened),annular_fit_rays=3*len(head_to_collar),
      neck_ferrule_mm=[min(head_to_collar),max(head_to_collar)],neck_grip_mm=[min(head_to_grip),max(head_to_grip)],
      ferrule_boss_grip_mm=[min(collar_to_grip),max(collar_to_grip)],blind_end_room_mm=float(blind[0]-back[0]),
      curved_root_plug_bearing_rays=len(supported),physical_load_simulated=False)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Original three separately editable trowel parts changed")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([r[0] for r in M.values()]),axis=0)
    if not 255.46<E[0]<255.67 or not 52.31<E[1]<52.51 or not 33.03<E[2]<33.29:
        raise ValueError(f"Original narrow trowel extent changed: {E}")
    print("H477 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

USE_R=np.asarray([[math.cos(.379),0.,-math.sin(.379)],[0.,1.,0.],[math.sin(.379),0.,math.cos(.379)]])
USE_T=np.asarray([35.,3.,69.50])
EXPLODE={HEAD:(-25.,0.,0.),BOLSTER:(12.9,0.,.01),GRIP:(52.5,0.,.04)}

def moved(d,R,T):
    p,f,u=d;return p@R.T+T,f,u

def pose(d,name,v):
    if v=="use":return moved(d,USE_R,USE_T)
    if v=="socket":return d[0]+EXPLODE[name],d[1],d[2]
    return d

def pot_parts():
    Q=((45.77,2.38),(48.07,2.61),(50.71,4.97),(51.83,9.02),
       (53.11,13.44),(55.91,27.58),(59.21,40.68),(60.71,43.66),
       (61.57,44.98),(61.73,46.46),(60.68,47.13),(58.63,47.21),
       (57.34,46.91),(56.88,45.75),(56.99,44.29),(55.83,41.91),
       (52.22,27.43),(49.49,15.23),(47.05,12.19),(40.12,11.68))
    q=[xy(np.c_[r*Y-77.22,r*Z+3.],z) for r,z in Q];return loft(q)

def plug():
    # Lower face is a contiguous triangulated fit section. It follows the scoop profile.
    c=np.asarray([-75.61,-.82])
    theta=np.arange(72)*math.tau/72.;c1=np.cos(theta);c2=np.sin(theta)
    f=1.+.052*np.sin(3.*theta+.42)+.042*np.cos(6.*theta+2.17)
    d=np.c_[16.16*c1*f,12.76*c2*f]
    Q=[]
    for r,z in ((.074,.073),(.32,.074),(.60,.076),(.858,.083),(.997,.107),
               (1.04,2.63),(1.021,8.81),(.944,14.92),(.868,20.19),(.725,22.44),(.353,23.18)):
       p=c+d*r;w=[surface(x,y)+z for x,y in p];Q.append(xy(p,w))
    return loft(Q)

def leaf(A,angle,length,width,i):
    E=np.asarray([math.cos(angle),math.sin(angle),0.]);D=np.asarray([-E[1],E[0],0.])
    t=np.linspace(.009,.994,45);q=np.arange(28)*math.tau/28
    C=A+t[:,None]*length*E+(length*(.672*t-.32*t*t))[:,None]*UP
    w=width*np.sin(math.pi*t)**.877
    P=C[:,None,:]+w[:,None,None]*np.cos(q)[None,:,None]*D[None,None,:]+(
       (.23+.513*np.sin(math.pi*t))[:,None]*np.sin(q)[None,:]-.156*w[:,None]*np.cos(q)[None,:]**2
       +.46*i*t[:,None]*np.cos(q)[None,:])[:,:,None]*UP
    return loft(P)

def scene_props():
    data={"Photo only earthenware receiving pot":(pot_parts(),0),
          "Photo only curved soil plug model":(moved(plug(),USE_R,USE_T),1)}
    S=np.asarray([-75.61,-.82,29.6])
    for i in range(9):
       t=.49+math.tau*i/3.82;l=29.86+6.13*(i%3)
       d=leaf(S+[.41*i,.14*i,1.175*i],t,l,7.22+1.02*(i%3),(i%3)-1.)
       data[f"Photo only ornamental leaf {i+1}"]=(moved(d,USE_R,USE_T),2+i%3)
    return data

def set_scene():
    M=[solid("Photo only "+n,c,r) for n,c,r in (
       ("warm oat-speckle terracotta bowl",(.486,.317,.194),.642),
       ("dark earthy plug",(.083,.050,.027),.924),
       ("muted warm clover leaf",(.169,.264,.111),.731),
       ("clear moss ornament leaf",(.128,.223,.082),.672),
       ("deep reflective sage leaf",(.099,.174,.072),.681))]
    for n,(d,i) in scene_props().items():mesh(n,d,M[i])

VIEWS={
  "hero":((.218,-.402,.458),(.001,0.,.016),.337,3,4),
  "side":((.073,-.484,.140),(.001,0.,.017),.338,3,4),
  "use":((.225,-.497,.614),(.003,0.,.072),.391,4,5),
  "socket":((-.201,-.326,.242),(.018,0.,.020),.201,3,4),
  "bowl":((-.197,-.168,.378),(-.073,0.,.011),.174,3,4)
}

def stage(s,v):
    if v in ("use","socket"):
        P=parts()
        for n,d in P.items():
            o=s.objects[n];m=o.data.materials[0];o.hide_render=True;mesh("Photo only "+v+" "+n,pose(d,n,v),m)
    if v=="use":set_scene()

def lights(s,v):
    L=(
      ((-.395,-.364,.492),51.5,.304,.415,(1.,.897,.748),(-.029,-.012,.027)),
      ((.431,-.145,.332),21.8,.239,.315,(.907,.945,1.),(.018,-.003,.026)),
      ((.247,.379,.514),47.8,.245,.414,(1.,.904,.769),(-.02,.017,.034)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.126,.136,.122,1.);B["Strength"].default_value=.292
    s.view_settings.exposure=-.301
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.253,.224,.181,1.)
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
