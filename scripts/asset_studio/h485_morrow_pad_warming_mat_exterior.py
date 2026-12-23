"""H485 / Morrow Pad, original household seedling warming-mat exterior concept.
Cinnamon clay soft upper shell, continuous sage binding, separate padded underside and a dead exterior control housing.
Category appearance only: https://acinfinity.com/seedling-heat-mats/
No electronics or heater internals, wiring, operational specifications, thermal simulations or live growing procedure.
Inert pots and ornamental faux leaves only in photos. The surface is not animated as energized.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|edge|back|use [width] [samples]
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

ASSET="H485"
FACE="01 Continuous terracotta upper work surface"
BIND="02 Closed soft sage perimeter binding"
REAR="03 Fine twill lap on the reverse"
CONTROL="04 Inert blind well exterior controller housing"
GLASS="05 Smoked dead status lens"
ISLAND="06 Discrete molded exterior edge coupler"
MOLD="07 Mock strain relief shape no internal model"
MARKS=tuple(f"{i+1:02d} mute status dash" for i in range(2))
KEYS=tuple(f"{i+1:02d} inactive tactile exterior oval" for i in range(2))
PADS=tuple(f"{i+1:02d} outer rear silicone grip island" for i in range(8))
CLAY="Cinnamon soft wipe finish"
LAUREL="Deep warm aloe sage binding"
BACKING="Graphite taupe twill reverse skin"
SMOKE="Smoked dark status display inactive surface"
LIGHT="Warm ivory inert status marks"
COPPER="Terra umber rounded exterior coupler"
OWN={FACE:CLAY,BIND:LAUREL,REAR:BACKING,CONTROL:LAUREL,GLASS:SMOKE,ISLAND:COPPER,MOLD:BACKING,
     **dict.fromkeys(MARKS,LIGHT),**dict.fromkeys(KEYS,COPPER),**dict.fromkeys(PADS,LAUREL)}
XG=285.52
YG=-83.2
A=np.arange(120)*math.tau/120.
UP=np.asarray([0.,0.,1.])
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
    W=.5+np.stack(((K[:,:,0]+.14*K[:,:,2])/701.,(K[:,:,1]-.21*K[:,:,2])/322.),axis=-1)
    return p,f,W.reshape(-1,2)

def rr(w,h,r,z,x=0.,y=0.):
    Q=[]
    for j,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=j*math.pi/2.+np.linspace(0.,math.pi/2.,28)
        a=x+sx*(w-r)+r*np.cos(t);b=y+sy*(h-r)+r*np.sin(t)
        Q.extend(np.c_[a,b,np.full(len(t),z)])
    return np.asarray(Q)

def loft_rr(prof,x=0.,y=0.,w=False):
    return uv(loft([rr(a,b,r,z,x,y) for z,a,b,r in prof],w))

def face():
    P=((2.97,242.81,120.37,18.11),(3.31,243.23,120.77,18.26),(4.08,243.27,120.79,18.26),
       (5.59,243.27,120.79,18.26),(6.06,243.26,120.79,18.25),(6.40,242.79,120.33,18.20),
       (6.71,242.06,119.65,17.96),(6.80,241.12,118.89,17.69))
    return loft_rr(P)

def binding():
    P=((1.96,242.04,119.86,18.49),(1.90,245.36,123.50,21.37),(2.07,246.51,124.85,22.02),
       (2.39,247.52,125.78,22.37),(3.35,247.89,126.14,22.53),(5.07,247.92,126.15,22.53),
       (6.44,247.44,125.72,22.33),(7.16,246.31,124.69,21.70),(7.43,244.87,123.39,20.71),
       (7.46,242.87,121.72,19.25),(7.12,241.62,119.76,18.57),(6.88,241.59,119.72,18.55),
       (6.47,243.32,121.06,18.53),(6.11,243.55,121.107,18.49),(3.24,243.55,121.107,18.49),
       (2.83,243.39,120.94,18.486),(2.43,242.65,120.56,18.50))
    return loft_rr(P,w=True)

def backing():
    P=((2.02,239.42,117.22,18.29),(2.07,240.75,118.23,18.70),(2.28,241.94,119.39,18.92),
       (2.79,242.71,120.12,18.99),(3.012,242.72,120.14,18.99),(3.056,241.88,119.23,18.60))
    return loft_rr(P)

def ctrl():
    Q=[rr(x,y,r,z,XG+10.1,YG) for z,x,y,r in (
       (1.97,33.94,19.73,8.81),(2.18,36.08,21.34,9.59),(3.07,38.62,22.53,10.30),
       (5.83,39.59,23.39,10.92),(13.43,39.60,23.46,10.96),(15.29,39.16,22.96,10.74),
       (16.74,37.94,21.94,10.34),(17.13,36.51,20.21,9.98))]
    K=[rr(x,y,r,z,XG+1.36,YG) for z,x,y,r in (
       (17.13,18.97,10.84,4.58),(16.75,18.74,10.55,4.44),(15.47,18.47,10.32,4.38),(14.95,18.19,10.10,4.14))]
    return uv(loft(Q+K))

def lens():
    return loft_rr(((15.014,17.89,9.79,4.05),(15.20,18.03,9.88,4.19),
                    (16.36,18.14,10.03,4.29),(16.73,17.91,9.81,4.23),(16.87,17.61,9.51,4.12)),XG+1.36,YG)

def gland():
    Q=[]
    for x,w,h,z in ((246.81,12.21,2.614,4.93),(247.48,12.11,2.89,4.94),(248.62,11.32,3.76,5.21),
               (251.59,8.86,4.51,5.53),(254.29,6.68,4.05,5.69),(255.83,6.37,3.59,5.79)):
        Q.append(rr(h,w,2.057,x,z,YG)[:,[2,1,0]])
    return uv(loft(Q))

def molded_exterior():
    P=[]
    for x,z,w in ((254.17,5.94,3.23),(254.75,6.01,3.30),(255.97,6.18,3.36),
       (257.41,6.48,3.01),(259.18,6.72,2.49),(260.86,6.83,2.38)):
        P.append(np.c_[np.full(len(A),x),YG+w*np.cos(A),z+w*.79*np.sin(A)])
    return uv(loft(P))

def grip(x,y):
    return loft_rr(((.52,10.53,5.29,4.67),(.63,11.41,5.79,4.88),
              (1.23,11.98,6.13,5.12),(2.057,11.72,5.81,4.92),(2.083,10.86,5.37,4.69)),x,y)

def as_mark(i):
    x=XG+(-3.43 if i==0 else 4.70)
    return loft_rr(((16.85,2.62,.537,.469),(16.91,2.72,.605,.479),(17.019,2.57,.53,.473)),x,YG)

def as_key(i):
    y=YG+(-7.68 if i==0 else 7.68)
    return loft_rr(((17.11,5.81,4.12,2.96),(17.45,6.19,4.59,3.18),(18.14,6.24,4.67,3.33),
        (18.72,5.76,4.18,3.13),(18.94,4.99,3.62,2.77)),XG+25.6,y)

def parts():
    Q={FACE:face(),BIND:binding(),REAR:backing(),CONTROL:ctrl(),GLASS:lens(),ISLAND:gland(),MOLD:molded_exterior()}
    Q.update({n:as_mark(i) for i,n in enumerate(MARKS)})
    Q.update({n:as_key(i) for i,n in enumerate(KEYS)})
    Q.update({n:grip(x,y) for n,(x,y) in zip(PADS,((x,y) for y in (-103.91,103.91) for x in (-224.71,-76.36,76.36,224.71)))})
    return Q

def material_set(out):
    rng=np.random.default_rng(485161);u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u);a=lattice(rng,13);b=lattice(rng,91);c=lattice(rng,263);d=lattice(rng,681)
    warp=np.cos(math.tau*(211.*U+.32*a))*np.cos(math.tau*(193.*V+.38*b))
    # A discreet graphic positioning frame, not an electrical or temperature diagram.
    x=abs((U-.5)*701.);y=abs((V-.495)*322.)
    xx=np.maximum(x-199.5,0.);yy=np.maximum(y-92.1,0.)
    R=np.hypot(xx,yy)
    toward=np.exp(-((R-13.9)/.70)**2)*np.clip((np.maximum(x-199.55,y-92.16)+.1)*25.,0.,1.)
    corners=np.clip((np.minimum(x-172.8,y-66.4)+2.)*.28,0.,1.)
    M={}
    for n,col,r,f,h in (
      (CLAY,(.472,.239,.155),.651,.073*a+.056*b+.072*c+.039*d+.112*toward*corners,.0086*c+.0124*d),
      (LAUREL,(.223,.306,.177),.682,.046*a+.041*b+.077*c+.055*d,.0102*b+.0132*d),
      (BACKING,(.235,.220,.180),.778,.069*a+.043*b+.051*c+.081*warp,.0117*warp+.0111*d)):
        M[n]=material(out,n,np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None],r+.033*a+.027*c,h,491.)
    M[SMOKE]=solid(SMOKE,(.080,.116,.091),.292,.111)
    M[LIGHT]=solid(LIGHT,(.538,.491,.333),.637,.03)
    M[COPPER]=solid(COPPER,(.422,.221,.142),.592,.134)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Morrow Pad authored finish").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="External industrial-design prop only. No wiring, heater internals, electrical function, or live plants."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (CLAY,LAUREL,BACKING):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=0 if o.name==BIND else 2
    if len(b.verts)-len(b.edges)+len(b.faces)!=g:raise ValueError("A repaired seam or real fastener cavity was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def xyz(a,r,z):
    return np.asarray([r*math.cos(a),r*math.sin(a),z])

def mechanics(M):
    def hit(n,p,d,l):return cast(M[n][1],p,d,l)
    deck=[];back=[];clearance=[];feet=[];face_lens=[];pocket=[]
    for i,x in enumerate(np.linspace(-182.88,182.47,17)):
        for y in np.linspace(-91.71,90.95,13):
            a=hit(FACE,(x,y,10.77),-UP,6.8);b=hit(FACE,(x,y,.071),UP,5.7)
            c=hit(REAR,(x,y,4.0),-UP,2.4)
            if a is None or b is None or c is None or not 3.823<a[2]-b[2]<3.837 or not 3.046<c[2]<3.063:
                raise ValueError("The actual continuous cover and reverse shell geometry changed")
            deck.append(float(a[2]-b[2]));back.append(float(c[2]))
    def outline_ray(P,d):
        W=P[:,:2];L=np.roll(W,-1,axis=0)-W
        vx,vy=d[:2];det=vx*L[:,1]-vy*L[:,0]
        keep=abs(det)>1.e-9
        W=W[keep];L=L[keep];det=det[keep]
        u=(W[:,0]*vy-W[:,1]*vx)/det
        r=(W[:,0]*L[:,1]-W[:,1]*L[:,0])/det
        q=(u>=0.)&(u<=1.)&(r>0.)
        return float(r[q].min())
    for t in np.linspace(.031,math.tau+.031,77,endpoint=False):
        d=np.asarray([math.cos(t),math.sin(t),0.]);p=np.asarray([0.,0.,4.67])
        a=hit(FACE,p+290*d,-d,181.);b=hit(BIND,p,d,290.)
        r0=outline_ray(rr(243.27,120.79,18.26,0.),d);r1=outline_ray(rr(243.55,121.107,18.49,0.),d)
        if a is None or b is None or abs(a@d-r0)>.013 or abs(b@d-r1)>.013 or (b-a)@d<.238:
            raise ValueError("Separate continuous pressure-free perimeter trim no longer fits the outer shell")
        # The center of the separate binding must be physically open before installing the face.
        q=np.asarray([0.,0.,11.20])+91.39*d
        if hit(BIND,q,-UP,10.0) is not None:raise ValueError("The binding is a solid duplicate backing instead of an open real rim")
        clearance.append(float((b-a)@d))
    for n,(x,y) in zip(PADS,((x,y) for y in (-103.91,103.91) for x in (-224.71,-76.36,76.36,224.71))):
        for t in np.linspace(.07,math.tau+.07,16,endpoint=False):
            p=np.asarray([x+2.39*math.cos(t),y+2.1*math.sin(t),-.611])
            a=hit(n,p,UP,2.8);b=hit(REAR,p,UP,4.3)
            if a is None or b is None or not .51<a[2]<.53 or not 2.014<b[2]<2.03:
                raise ValueError("Real elevated underside grip island no longer supports the modeled skin")
            feet.append(float(b[2]-a[2]))
    for x in np.linspace(-14.81,14.84,12):
        for y in np.linspace(-7.18,7.12,8):
            p=np.asarray([XG+1.36+x,YG+y,19.34])
            a=hit(GLASS,p,-UP,5.1);b=hit(CONTROL,p,-UP,5.6)
            if a is None or b is None or abs(a[2]-16.87)>.004 or abs(b[2]-14.95)>.004:
                raise ValueError("Dead status lens requires a real blind exterior housing recess")
            face_lens.append(float(a[2]-b[2]))
    for t in np.linspace(.03,math.tau+.03,51,endpoint=False):
        d=np.asarray([math.cos(t),math.sin(t),0.]);p=np.asarray([XG+1.36,YG,15.861])
        a=hit(GLASS,p+24.1*d,-d,16.);b=hit(CONTROL,p,d,23.1)
        v=(15.861-15.20)/(16.36-15.20);w=(15.861-15.47)/(16.75-15.47)
        q=outline_ray(rr(18.03+.11*v,9.88+.15*v,4.19+.10*v,0.),d)
        k=outline_ray(rr(18.47+.27*w,10.32+.23*w,4.38+.06*w,0.),d)
        if a is None or b is None or abs((a-p)@d-q)>.014 or abs((b-p)@d-k)>.014 or (b-a)@d<.367:
            raise ValueError("Actual dead exterior status lens no longer sits in its recessed housing")
        pocket.append(float((b-a)@d))
    return dict(complete_surface_samples=len(deck),continuous_surface_thickness_mm=[min(deck),max(deck)],
       real_reverse_skin_samples=len(back),continuous_separate_trim_witnesses=len(clearance),
       rim_radial_clearance_mm=[min(clearance),max(clearance)],grip_elevation_witnesses=len(feet),grip_standoff_mm=min(feet),
       true_blind_status_lens_seat_witnesses=len(face_lens),status_lens_seat_radial_mm=[min(pocket),max(pocket)],
       electrical_or_temperature_function_simulated=False)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Visible exterior finish model elements must remain independently editable")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 582.1<E[0]<584.1 or not 252.23<E[1]<252.40 or not 18.39<E[2]<18.46:
        raise ValueError(f"Original exterior continuum changed: {E}")
    print("H485 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

REV=np.asarray([[1.,0.,0.],[0.,-1.,0.],[0.,0.,-1.]])
def flipped(d):
    p,f,u=d;return p@REV+[0.,0.,21.05],f,u

def pot(x,y):
    Q=[np.c_[x+r*np.cos(A),y+r*np.sin(A),np.full(len(A),z)] for z,r in
       ((10.74,17.95),(11.48,19.24),(13.59,20.02),(29.52,23.66),(31.29,24.13),(32.31,23.57),
         (32.37,22.11),(31.61,21.42),(17.31,18.03),(15.23,15.96),(14.96,12.37))]
    return uv(loft(Q))

def leaf(x,y,z,a,L,w):
    E=np.asarray([math.cos(a),math.sin(a),0.]);N=np.asarray([-E[1],E[0],0.])
    t=np.linspace(.014,.993,37);q=np.arange(24)*math.tau/24.
    Q=np.asarray([x,y,z])+L*t[:,None]*E+(L*(.39*t-.172*t*t))[:,None]*UP
    b=w*np.sin(math.pi*t)**.73
    R=Q[:,None,:]+b[:,None,None]*np.cos(q)[None,:,None]*N[None,None,:]+(
       (.152+.343*np.sin(math.pi*t))[:,None]*np.sin(q)[None,:]+.097*b[:,None]*np.cos(q)[None,:]**2
       -1.87*t[:,None]*np.cos(q)[None,:]**2)[:,:,None]*UP
    return uv(loft(R))

def demonstration():
    D={}
    Q=((6.845,151.2,69.8,10.33),(7.24,153.9,71.5,11.66),(8.71,154.7,72.8,12.37),
       (11.76,155.7,73.9,12.73),(17.59,157.4,75.3,13.31),(18.97,158.8,76.2,14.11),
       (19.23,158.1,75.7,13.92),(19.21,154.1,71.9,12.73),(18.12,153.3,71.3,12.36),
       (13.01,151.5,69.7,11.61),(10.57,149.7,67.9,10.84))
    D["Temporary ochre outer carrier"]=(loft_rr(Q,-48.2,-.32),"Carrier")
    for i,(x,y) in enumerate(((x,y) for x in (-144.68,-46.31,50.4) for y in (-35.46,36.49))):
        D[f"Temporary bisque starter cup {i+1}"]=(pot(x,y),"Cup")
        # Solid inert insert art, not saved with the product or used in any growing procedure.
        u=[np.c_[x+r*np.cos(A),y+r*np.sin(A),np.full(len(A),z)] for r,z in ((17.65,26.04),(20.71,28.01),(20.64,29.05),(19.11,29.50))]
        D[f"Temporary inert cup disk {i+1}"]=(uv(loft(u)),"Plug")
        for j in range(4):
            q=2.42*j+.75*i;l=19.8+3.4*(j%2)+2.18*(i%2)
            z=29.40+j*1.03
            D[f"Temporary molded decorative leaf {i+1}-{j+1}"]=(leaf(x+.48*j,y-.36*j,z,q,l,5.22+j*.37),"Leaf")
    return D

def stage_data(v,P):
    if v=="back":return {n:(flipped(d),OWN[n]) for n,d in P.items()}
    D={n:(d,OWN[n]) for n,d in P.items()}
    if v=="use":D.update(demonstration())
    return D

VIEWS={
 "hero":((.241,-.496,.568),(.015,-.014,.011),.741,4,5),
 "edge":((.413,-.317,.229),(.263,-.081,.010),.214,3,4),
 "back":((.208,-.446,.573),(.046,.004,.014),.791,4,5),
 "use":((.245,-.496,.574),(.015,-.012,.025),.762,4,5)
}
def stage(s,v):
    if v not in ("back","use"):return
    M={m:s.objects[n].data.materials[0] for n,m in OWN.items()}
    if v=="use":
        for key,col,r in (
          ("Carrier",(.276,.336,.181),.637),("Cup",(.533,.384,.246),.708),("Plug",(.111,.071,.041),.921),("Leaf",(.184,.285,.102),.658)):
            M[key]=solid("Photo only "+key,col,r)
    for n in OWN:s.objects[n].hide_render=True
    for n,(d,k) in stage_data(v,parts()).items():mesh("Photo only "+v+" "+n,d,M[k])

def lights(s,v):
    L=(
      ((-.395,-.364,.392),130.4,.304,.415,(1.,.897,.748),(-.029,-.012,.027)),
      ((.431,-.145,.332),39.6,.239,.315,(.907,.945,1.),(.018,-.003,.026)),
      ((.247,.379,.514),83.7,.245,.414,(1.,.904,.769),(-.02,.017,.034)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.126,.136,.122,1.);B["Strength"].default_value=.292
    s.view_settings.exposure=-.276
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.256,.217,.181,1.)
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
