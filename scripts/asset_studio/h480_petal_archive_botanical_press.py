"""H480 / Petal Archive, original ambient botanical specimen press.
Two warm laminated plates, four captive shafts with hand nuts, three open corrugated boards and independent paper liners.
Reference for purpose only: https://www.woodlandtrust.org.uk/blog/how-to-press-flowers
All decorative botanical samples are modeled props. Geometry only, no drying speed, preservation or pressure claims.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|stack|use|corner [width] [samples]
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

ASSET="H480"
LOWER="01 Lower rounded laminated pressure deck"
UPPER="02 Upper rounded laminated pressure deck"
WOOD="Chestnut honey layered oak"
PAPER="Mushroom ivory matte specimen paper"
CORK="Toasted fiber corrugation and separator skin"
BRASS="Burnished brass threaded hardware"
GREEN="Deep laurel olive tactile hand nuts"
OWN={LOWER:WOOD,UPPER:WOOD}
CORNERS=((-1,-1),(1,-1),(1,1),(-1,1))
FAST=tuple(tuple(f"{i+1:02d} {name}" for name in (
    "captive male press screw","true open brass bearing washer","female threaded four lobe hand nut")) for i in range(4))
VENT=tuple(tuple(f"{i+1:02d} air board {name}" for name in ("bottom cover","corrugated core","top cover")) for i in range(3))
SHEET=tuple(f"{i+1:02d} loose oat specimen liner" for i in range(6))
for f in FAST:OWN.update(zip(f,(BRASS,BRASS,GREEN)))
for f in VENT:OWN.update(zip(f,(CORK,CORK,CORK)))
for n in SHEET:OWN[n]=PAPER
A=np.arange(96)*math.tau/96.
XY=np.c_[np.cos(A),np.sin(A)]
UP=np.asarray([0.,0.,1.])
CX=76.18
CY=52.32
BODY=(13.520,19.195,24.870)
PADS=(16.041,18.032,21.716,23.707,27.391,29.139)
PITCH=2.65
LOW_ST=(2.37,13.36)
TOP_ST=(30.012,41.002)
NUT=41.855
THROAT=4.42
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

def uv(d):
    p,f,u=d;K=p[np.asarray(f)]
    W=.5+np.stack((K[:,:,0]/241.,(K[:,:,1]+.88*K[:,:,2])/212.),axis=-1)
    return p,f,W.reshape(-1,2)

def lq(a,b,n):
    t=np.arange(n)/float(n)
    return np.asarray(a)+t[:,None]*(np.asarray(b)-np.asarray(a))

def quad(w,h,r,z,sg=(1,1)):
    a=np.arange(22)*math.pi/44.
    X=np.r_[lq((0.,0.),(w,0.),25),lq((w,0.),(w,h-r),32),
       np.c_[w-r+r*np.cos(a),h-r+r*np.sin(a)],lq((w-r,h),(0.,h),32),lq((0.,h),(0.,0.),25)]
    # A shallow eased thumb scallop at the two short sides.
    X[:,0]-=5.37*np.exp(-(X[:,1]/18.8)**2)*np.clip((X[:,0]-(w-14.))/(14.),0.,1.)
    return np.c_[X*np.asarray(sg),np.full(len(X),z)]

def plate(a,b):
    D=Stitch()
    levels=((a,1.39),(a+.33,.522),(a+1.28,0.),(b-1.28,0.),(b-.33,.522),(b,1.39))
    for s in CORNERS:
        Q=[quad(98.16-d,70.67-d,17.9-.41*d,z,s) for z,d in levels]
        W=np.asarray(s)*[CX,CY];H=[]
        captive=a<5.
        for J,z,r in ((Q[0],a,7.52 if captive else 4.78),(Q[-1],b,4.79)):
            p=J[:,:2]-W
            T=np.c_[W+r*p/np.linalg.norm(p,axis=1,keepdims=True),np.full(len(p),z)]
            D.join(J,T);H.append(T)
        q=Q[0][:,:2]-W;u=q/np.linalg.norm(q,axis=1,keepdims=True)
        lower=[H[0],np.c_[W+u*7.356,np.full(len(u),a+.35)],np.c_[W+u*7.356,np.full(len(u),4.46)],
            np.c_[W+u*THROAT,np.full(len(u),4.62)]] if captive else [H[0],np.c_[W+u*THROAT,np.full(len(u),a+.52)]]
        rings=lower+[
            np.c_[W+u*THROAT,np.full(len(u),b-.53)],H[1]]
        for a0,b0 in zip(rings[:-1],rings[1:]):D.join(a0,b0)
        for a0,b0 in zip(Q[:-1],Q[1:]):
            for j in range(25,111):
                k=j+1;D.face(a0[j],a0[k],b0[k]);D.face(a0[j],b0[k],b0[j])
    return uv(D.data())

def thread(z,t):
    d=np.abs((z/PITCH-t/math.tau+.5)%1.-.5)
    q=np.clip((.382-d)/.289,0.,1.)
    return 3.315+.795*(q*q*(3.-2.*q))

def at(z,r,s=None):
    if s is None:s=(0,0)
    return np.c_[XY*np.broadcast_to(r,(len(A),))[:,None]+[s[0]*CX,s[1]*CY],np.full(len(A),z)]

def shaft(s):
    seq=((2.47,5.98),(2.71,6.63),(3.16,7.07),(4.02,7.12),(4.40,6.81),
         (4.42,4.05),(4.69,3.49),(12.47,3.32),(14.35,3.315))
    Q=[at(z,r,s) for z,r in seq]
    for z in np.linspace(14.58,56.76,399):
        v=thread(z,A)-3.315;r=3.315+v*min(1.,(z-14.35)/1.8,(56.98-z)/1.4)
        Q.append(at(z,r,s))
    Q.extend([at(56.98,3.31,s),at(57.13,3.09,s)])
    return uv(loft(Q))

def washer(s):
    Q=[at(z,r,s) for z,r in ((41.028,6.91),(41.107,7.48),(41.679,7.48),(41.824,7.11),
                              (41.824,4.33),(41.67,4.29),(41.160,4.29),(41.028,4.33))]
    return uv(loft(Q,True))

def handnut(s):
    E=((0.,8.33,.021),(.51,9.14,.157),(1.74,10.60,.628),(3.82,11.20,1.264),
       (7.92,11.14,1.122),(9.81,10.31,.748),(11.05,9.30,.352),(11.47,8.42,.113))
    Q=[at(NUT+z,r+w*np.cos(4.*A+.22),s) for z,r,w in E]
    for z in np.linspace(NUT+11.47,NUT,151):
        e=.328*max(0.,1.-min(z-NUT,NUT+11.47-z)/.569)
        Q.append(at(z,thread(z,A)+.196+e,s))
    return uv(loft(Q,True))

def rounded_rect(w,h,r,z):
    Q=[]
    for i,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=i*math.pi/2.+np.linspace(0.,math.pi/2.,21)
        Q.extend(zip(x*(w-r)+r*np.cos(t),y*(h-r)+r*np.sin(t),np.full(len(t),z)))
    return np.asarray(Q)

def sheet(z,w,h,r,th=.425):
    P=[rounded_rect(w-(1.-k)*.13,h-(1.-k)*.13,r-(1.-k)*.09,z+a) for a,k in (
        (0.,0.),(.088,1.),(th-.088,1.),(th,0.))]
    return uv(loft(P))

def vent_z(y):
    return .641*np.sin(math.tau*(y+56.36)*19./112.72)

def corrugate(z):
    C=Stitch();Y=np.linspace(-56.36,56.36,19*24+1);Z=z+1.169+vent_z(Y)
    for y0,y1,z0,z1 in zip(Y[:-1],Y[1:],Z[:-1],Z[1:]):
       # True continuous corrugated skin; real open air spaces remain between its mates.
       for k in (-.123,.123):
          a=(-79.31,y0,z0+k);b=(79.31,y0,z0+k)
          c=(79.31,y1,z1+k);d=(-79.31,y1,z1+k);C.face(a,b,c);C.face(a,c,d)
       for x in (-79.31,79.31):
          a=(x,y0,z0-.123);b=(x,y1,z1-.123);c=(x,y1,z1+.123);d=(x,y0,z0+.123)
          C.face(a,b,c);C.face(a,c,d)
    for y,z0 in ((Y[0],Z[0]),(Y[-1],Z[-1])):
        a=(-79.31,y,z0-.123);b=(79.31,y,z0-.123);c=(79.31,y,z0+.123);d=(-79.31,y,z0+.123)
        C.face(a,b,c);C.face(a,c,d)
    return uv(C.data())

def parts():
    Q={LOWER:plate(*LOW_ST),UPPER:plate(*TOP_ST)}
    for s,n in zip(CORNERS,FAST):
        Q.update(zip(n,(shaft(s),washer(s),handnut(s))))
    for z,n in zip(BODY,VENT):
        Q.update(zip(n,(sheet(z,80.04,56.72,5.16,.523),corrugate(z),sheet(z+1.809,80.04,56.72,5.16,.537))))
    for i,(z,n) in enumerate(zip(PADS,SHEET)):
        q=sheet(z,77.62,54.10,4.12,.764)
        p,f,u=q;Q[n]=(p+[-.54+(i%2)*1.16,-.67+(i%3)*.579,0.],f,u)
    return Q

def material_set(out):
    rng=np.random.default_rng(480167);u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u);a=lattice(rng,13);b=lattice(rng,113);c=lattice(rng,319);d=lattice(rng,705)
    gr=np.sin(math.tau*(71.*V+.891*a+.22*np.sin(3.23*U)+.21*b))
    vein=np.cos(math.tau*(143.4*V+.381*a+.175*b))
    M={}
    for n,col,r,f,h in (
       (WOOD,(.414,.251,.133),.532,.132*gr+.051*vein+.069*a+.037*c,.0106*gr+.0065*vein+.0096*c),
       (PAPER,(.577,.487,.353),.774,.029*a+.037*b+.053*c+.033*d,.0084*c+.0131*d),
       (CORK,(.341,.206,.111),.801,.066*a+.053*b+.076*c+.059*d,.0115*b+.0138*c+.0082*d)):
        B=np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None]
        M[n]=material(out,n,B,r+.037*a+.029*c,h,491.)
    M[BRASS]=solid(BRASS,(.519,.341,.160),.436,.657)
    M[GREEN]=solid(GREEN,(.119,.186,.098),.571,.044)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Petal Archive original texture UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Manual botanical pressing stack with planar plates and loose liners. Decorative specimens only in photography."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (WOOD,PAPER,CORK):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=-6 if o.name in (LOWER,UPPER) else 0 if any(o.name in q[1:] for q in FAST) else 2
    if len(b.verts)-len(b.edges)+len(b.faces)!=g:raise ValueError("A repaired seam or real fastener cavity was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def mechanics(M):
    def hit(n,p,d,l):return cast(M[n][1],p,d,l)
    relief=[];threadg=[];blades=[];seat=[];airs=[];planes=[];liner=[]
    for s,ns in zip(CORNERS,FAST):
        x,y=np.asarray(s)*[CX,CY]
        for j in range(36):
            t=(j+.231)*math.tau/36.;d=np.asarray([math.cos(t),math.sin(t),0.])
            for name,z in ((LOWER,9.383),(UPPER,35.73),(ns[1],41.415)):
                q=np.asarray([x,y,z])
                b=hit(name,q,d,8.4);a=hit(ns[0],q+8.15*d,-d,5.6)
                if b is None or a is None:
                    raise ValueError("Real coaxial screw, platen bore, or open washer missing")
                gap=float((b-a)@d)
                if not .169<gap<1.18:raise ValueError(f"No actual moving assembly clearance {name} {gap}")
                blades.append(gap)
            for dz in (.769,2.281,4.42,6.35,9.183):
                z=NUT+dz;q=np.asarray([x,y,z])
                a=hit(ns[0],q+5.13*d,-d,2.19);b=hit(ns[2],q,d,5.16)
                if a is None or b is None:
                    raise ValueError("A real threaded flank vanished")
                r=float((a-q)@d);g=float((b-a)@d)
                if abs(r-thread(z,t))>.018 or not .174<g<.219:raise ValueError(f"Physical screw motion mismatches authored helical thread {r,g}")
                threadg.append(g);relief.append(r)
            q=np.asarray([x,y,3.551])
            a=hit(ns[0],q+8.28*d,-d,2.39);b=hit(LOWER,q,d,8.28)
            if a is None or b is None or not .206<(b-a)@d<.298:
                raise ValueError("The captive flange is not recessed in its own real counterbore")
            seat.append(float((b-a)@d))
            edge=hit(UPPER,q+6.41*d+[0.,0.,41.],-UP,8)
            if edge is None or abs(edge[2]-TOP_ST[1])>.003:raise ValueError("The upper washer does not sit above a real continuous plate")
    for n,(a,b) in ((LOWER,LOW_ST),(UPPER,TOP_ST)):
        for x in np.linspace(-57.17,57.4,11):
            for y in np.linspace(-36.11,36.23,9):
                h=hit(n,(x,y,b+5.),-UP,7.)
                g=hit(n,(x,y,a-1.),UP,4.)
                if h is None or g is None or abs(h[2]-b)>.002 or abs(g[2]-a)>.002:
                    raise ValueError("The original flat pressing area was lost")
                planes.append(h[2]-g[2])
    for z,ns in zip(BODY,VENT):
        for j in range(19):
            for k in (.253,.743):
                y=-56.36+112.72*(j+k)/19.
                t=z+(.842 if k<.5 else 1.465)
                if any(hit(n,(-84.38,y,t),np.asarray([1.,0.,0.]),168.76) is not None for n in ns):
                    raise ValueError("A real corrugation tunnel is pinched")
                top=hit(ns[2],(-.213,y,t),UP,2.0);bottom=hit(ns[0],(-.213,y,t),-UP,2.0)
                if top is None or bottom is None or not 1.279<top[2]-bottom[2]<1.294:
                    raise ValueError("A ventilated interlayer lost its separate skins")
                airs.append(float(top[2]-bottom[2]))
    for z,n in zip(PADS,SHEET):
       for x in (-59.76,-24.68,.321,29.41,59.16):
          for y in (-39.33,-13.16,13.77,37.81):
              a=hit(n,(x,y,z+1.),-UP,.48);b=hit(n,(x,y,z-.10),UP,.38)
              if a is None or b is None or not .760<a[2]-b[2]<.767:
                 raise ValueError("An independently removable liner lost its whole absorption-width geometry")
              liner.append(float(a[2]-b[2]))
    if max(relief)-min(relief)<.773:raise ValueError("The helical screw is only decorative")
    return dict(actual_panel_bores=8,captive_head_seats=len(seat),flange_clearance_mm=[min(seat),max(seat)],
      thread_flank_witnesses=len(threadg),thread_clearance_mm=[min(threadg),max(threadg)],shaft_guide_clearance_mm=[min(blades),max(blades)],
      planar_bearing_points=len(planes),actual_corrugation_air_paths=len(airs),inner_air_board_spacing_mm=[min(airs),max(airs)],
      removable_paper_liner_points=len(liner),press_force_or_drying_simulated=False)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("The original editable press stack inventory changed")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 196.0<E[0]<196.34 or not 141.24<E[1]<141.44 or not 54.73<E[2]<54.80:
        raise ValueError(f"Original pressing stack envelope changed: {E}")
    print("H480 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def shifted(d,t):
    p,f,u=d;return p+np.asarray(t),f,u

def petal(x,y,z,t,length,w,side=1.):
    E=np.asarray([math.cos(t),math.sin(t),0.]);S=np.asarray([-E[1],E[0],0.])
    T=np.linspace(.012,.991,35);a=np.arange(24)*math.tau/24.
    p=np.asarray([x,y,z])+T[:,None]*length*E+(w*.126*T**2)[:,None]*S
    r=w*np.sin(math.pi*T)**.77
    Q=p[:,None,:]+r[:,None,None]*np.cos(a)[None,:,None]*S[None,None,:]+(
          (.087+.171*np.sin(math.pi*T))[:,None]*np.sin(a)[None,:]
          +.317*T[:,None]**2+.24*side*T[:,None]*np.cos(a)[None,:])[:,:,None]*UP
    return uv(loft(Q))

def stem(A0,V0,z,r):
    A0=np.asarray(A0);V0=np.asarray(V0)
    T=np.linspace(0.,1.,70);c=np.arange(20)*math.tau/20.
    D=V0-A0;N=np.asarray([-D[1],D[0]])/np.linalg.norm(D);Q=[]
    for t in T:
        a=A0+t*D+N*(3.93*math.sin(3.08*t));R=r*(1.+.12*math.sin(4.19*t))*(1.-.22*t)
        xy=a+R*np.cos(c)[:,None]*N
        Q.append(np.c_[xy,z+.161*t+R*.41*np.sin(c)])
    return uv(loft(Q))

def botanical(z):
    D={}
    for k,(x,y,a) in enumerate(((-30.31,-6.29,.22),(22.30,7.42,.61),(41.80,-20.11,.11))):
        l=(17.23,13.46,8.61)[k]
        for j in range(11 if k==0 else 8):
            t=(j+.239)*math.tau/(11. if k==0 else 8.)+a
            D[f"Photo only botanical petal {k+1}-{j+1}"]=(petal(x,y,z+.13+j*.028,t,l*(.87+.13*math.cos(j*2.46)),l*.188,(-1)**j),("rose","ochre","lilac")[k])
        c=sheet(z+.47,1.82+.72*(k%2),1.91+.51*(k%2),1.72,.35)
        D[f"Photo only botanical center {k+1}"]=(shifted(c,(x,y,0.)),"earth")
        D[f"Photo only botanical curved line {k+1}"]=(stem((x-10.,y-24.5),(x,y),z+.091,.48),"fern")
    X,Y=-43.27,30.65
    D["Photo only broad pressed fern rachis"]=(stem((X-23.9,Y-.7),(X+36.72,Y+.18),z+.17,.59),"fern")
    for i in range(10):
        q=i/9.;x=X-17.1+q*45.23;y=Y+.89+3.95*math.sin(q*2.83)
        for j in (-1,1):
            D[f"Photo only fern pinna {i+1}-{j}"]=(petal(x,y,z+.27,j*(1.21-.61*q),14.4*(1.-.57*q),2.36*(1.-.32*q),j),"fern")
    return D

def stage_data(v,P):
    Q={}
    for n,d in P.items():
        if v=="stack":
            if n==UPPER:d=shifted(d,(0,0,66.8))
            for ns in FAST:
                if n in ns[1:]:d=shifted(d,(0.,0.,77.+((7.10) if n==ns[2] else 0.)))
            for i,(vv,pp) in enumerate(zip(VENT,(SHEET[:2],SHEET[2:4],SHEET[4:]))):
                if n in vv:d=shifted(d,(.34*i,0.,i*15.6))
                if n in pp:d=shifted(d,(.34*i,0.,i*15.6+6.85+(5.3 if n==pp[1] else 0.)))
        if v=="use":
            if n==UPPER:d=shifted(d,(10.1,132.2,-27.19))
            if any(n in f[1:] for f in FAST):d=shifted(d,(10.1,132.2,-27.19))
        if v=="corner":
            if n==FAST[1][2]:d=shifted(d,(0,0.,10.7))
            if n==FAST[1][1]:d=shifted(d,(0,0.,3.1))
        Q[n]=(d,OWN[n])
    if v=="use":Q.update(botanical(PADS[-1]+.764))
    return Q

VIEWS={
  "hero":((.322,-.486,.404),(.000,.000,.027),.295,4,5),
  "stack":((.258,-.444,.319),(.001,.000,.068),.341,4,5),
  "use":((.264,-.440,.633),(.003,.061,.021),.420,4,5),
  "corner":((.258,-.212,.155),(.077,-.051,.033),.114,3,4)
}
def stage(s,v):
    if v=="hero":return
    C={m:s.objects[n].data.materials[0] for n,m in OWN.items()}
    if v=="use":
        for key,col in (("rose",(.408,.111,.084)),("ochre",(.538,.306,.089)),("lilac",(.285,.151,.258)),("fern",(.154,.240,.101)),("earth",(.255,.138,.057))):
            C[key]=solid("Photo only modeled specimen "+key,col,.734)
    for n in OWN:s.objects[n].hide_render=True
    for n,(d,k) in stage_data(v,parts()).items():mesh("Photo only "+v+" "+n,d,C[k])

def lights(s,v):
    L=(
      ((-.395,-.364,.392),76.8,.304,.415,(1.,.897,.748),(-.029,-.012,.027)),
      ((.431,-.145,.332),29.5,.239,.315,(.907,.945,1.),(.018,-.003,.026)),
      ((.247,.379,.514),59.4,.245,.414,(1.,.904,.769),(-.02,.017,.034)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.126,.136,.122,1.);B["Strength"].default_value=.292
    s.view_settings.exposure=-.276
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.242,.228,.210,1.)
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
