"""H484 / Lilt Basin, original detachable drip saucer for a hanging household planter.
A warm opaque continuous catch basin, open three-port bayonet ring and independent keeper clips.
Category context: https://www.elsepack.com/hanging-basket-drip-pan/
Host planter, cords, synthetic decorative leaves and glass drop shapes are photo fixtures only.
Geometric fit only; no liquid holding, load, hanging safety, flow or universal pot claims.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|joint|release|installed [width] [samples]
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

ASSET="H484"
BOWL="01 Continuous glazed drip catch dish"
RING="02 Three keyhole quick turn carrier ring"
STUD=tuple(f"{i+1:02d} rounded headed bayonet pin" for i in range(3))
CLIP=tuple(f"{i+1:02d} pressure free pot shoulder keeper" for i in range(3))
CLAY="Spiced dusty rose lightly glazed clay bowl"
MOSS="Muted moss lightly molded ring and keepers"
BRASS="Quiet apricot bronze bayonet pins"
OWN={BOWL:CLAY,RING:MOSS,**dict.fromkeys(STUD,BRASS),**dict.fromkeys(CLIP,MOSS)}
K=64.19
GZ0=24.890
GZ1=28.371
END=16.38
A=np.arange(144)*math.tau/144.
PH=tuple((i+.205)*math.tau/3. for i in range(3))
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
    p,f,u=d;K0=p[np.asarray(f)]
    W=.5+np.stack(((K0[:,:,0]+.18*K0[:,:,2])/221.,(K0[:,:,1]-.29*K0[:,:,2])/212.),axis=-1)
    return p,f,W.reshape(-1,2)

def ring(z,r,cx=0.,cy=0.,b=0.):
    q=r+b*(.739*np.cos(3*A+.322)+.281*np.sin(6*A-.284))
    return np.c_[cx+q*np.cos(A),cy+q*np.sin(A),np.full(len(A),z)]

def bowl():
    E=((2.31,69.14,1.07),(2.46,72.86,1.24),(2.99,77.20,1.47),(4.18,82.05,1.59),
       (6.74,87.16,1.70),(10.82,90.13,1.81),(15.56,92.69,1.94),(20.93,94.08,2.33),
       (23.39,94.66,2.45),(24.21,94.60,2.45),(24.95,93.87,2.47),(25.26,92.80,2.43),
       (25.07,91.46,2.45),(24.59,90.65,2.42),(23.47,90.31,2.35),
       (21.49,89.29,2.13),(17.56,87.49,1.93),(13.17,84.05,1.80),(9.68,79.72,1.66),
       (6.46,75.64,1.57),(5.63,71.14,1.41),(5.49,65.11,1.13),(5.47,58.68,.91),
       (5.64,46.58,.72),(5.83,26.75,.52),(5.95,12.76,.29),(5.97,6.45,.12))
    return uv(loft([ring(z,r,b=b) for z,r,b in E]))

def hole_profile():
    # A large round entry, shaped lead shoulder, then an honestly narrow retaining track.
    q=[]
    for a in np.linspace(math.pi,math.acos(4.09/5.35),34):
        q.append((5.35*math.cos(a),5.35*math.sin(a)))
    q[0]=(-5.35,0.)
    for x,y in ((4.49,3.121),(4.97,2.733),(5.79,2.612),(7.48,2.593),(10.71,2.593),(13.63,2.593),(END,2.593)):
        q.append((x,y))
    for a in np.linspace(math.pi/2.,0.,24)[1:]:
        q.append((END+2.593*math.cos(a),2.593*math.sin(a)))
    q[-1]=(END+2.593,0.)
    return q

def ring_grid():
    D=Stitch();h=hole_profile();start=-K*math.pi/3.;stop=K*math.pi/3.
    H=[(float(x),0.) for x in np.linspace(start,-5.35,28,endpoint=False)]+h+[
      (float(x),0.) for x in np.linspace(END+2.593,stop,31)[1:]]
    radius=(49.62,78.79)
    for t in PH:
        for i,((x,w),(x1,w1)) in enumerate(zip(H[:-1],H[1:])):
            a,b=t+x/K,t+x1/K
            def p(z,r,theta):return (r*math.cos(theta),r*math.sin(theta),z)
            for s in (-1,1):
                u,v=(0,1) if s==-1 else (1,0)
                R=[]
                for z in (GZ0,GZ1):
                    U=np.linspace(K+s*w,radius[u],7);V=np.linspace(K+s*w1,radius[u],7)
                    Q=[p(z,r,a) for r in U];W=[p(z,r,b) for r in V];D.join(Q,W,False)
                    R.append((Q,W))
                (Q,W),(U,V)=R
                D.face(Q[-1],W[-1],V[-1]);D.face(Q[-1],V[-1],U[-1])
                if max(w,w1)>1.e-7:
                    D.face(Q[0],W[0],V[0]);D.face(Q[0],V[0],U[0])
    return uv(D.data())

def stud(a):
    q=K*np.array([math.cos(a),math.sin(a)])
    E=((5.39,4.03),(5.99,4.47),(6.32,4.58),(7.27,4.42),
       (8.93,3.41),(10.11,2.404),(26.78,2.206),(28.301,2.232),
       (28.50,2.343),(28.50,3.942),(28.76,4.132),(29.28,4.282),
       (31.35,4.228),(31.72,3.941),(31.87,3.453))
    return uv(loft([ring(z,r,cx=q[0],cy=q[1]) for z,r in E]))

def smooth(points,k=12):
    P=np.asarray(points);Q=[]
    for a,b,c,d in zip(np.r_[P[:1],P[:-2]],P[:-1],P[1:],np.r_[P[2:],P[-1:]]):
        t=np.linspace(0.,1.,k,endpoint=False)[:,None]
        Q.extend(.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
    return np.r_[Q,[P[-1]]]

def wrap(P,w,h,a):
    P=np.asarray(P);B=np.asarray(a);T=np.gradient(P,axis=0)
    N=np.cross(T,B);N/=np.linalg.norm(N,axis=1,keepdims=True)
    t=np.arange(32)*math.tau/32.
    Q=P[:,None,:]+w*np.cos(t)[None,:,None]*B[None,None,:]+h*np.sin(t)[None,:,None]*N[:,None,:]
    return uv(loft(Q))

def keeper(a):
    e=np.asarray([math.cos(a),math.sin(a),0.]);u=np.asarray([-math.sin(a),math.cos(a),0.])
    Q=[e*r+[0.,0.,z] for r,z in ((74.7,27.42),(77.83,28.41),(79.69,30.69),(80.92,35.37),
        (81.47,39.53),(80.99,43.21),(79.05,45.72),(77.40,45.34),(76.91,44.56))]
    return wrap(smooth(Q),4.08,1.335,u)

def parts():
    return {BOWL:bowl(),RING:ring_grid(),**{n:stud(a+END/K) for n,a in zip(STUD,PH)},
           **{n:keeper(a+.19) for n,a in zip(CLIP,PH)}}

def material_set(out):
    rng=np.random.default_rng(484687);u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u);a=lattice(rng,17);b=lattice(rng,134);c=lattice(rng,299);d=lattice(rng,662)
    M={}
    for n,col,r,f,h in (
       (CLAY,(.413,.204,.128),.560,.055*a+.055*b+.056*c+.045*d,.0118*b+.0136*c+.0106*d),
       (MOSS,(.226,.310,.174),.644,.072*a+.041*b+.062*c+.053*d,.0095*c+.0138*d)):
        M[n]=material(out,n,np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None],r+.034*a+.039*c,h,496.)
    M[BRASS]=solid(BRASS,(.513,.326,.165),.467,.651)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Lilt Basin original finish UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Detachable household hanging-pot drip saucer. Host pot, drops and hanging ropes are photos only."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (CLAY,MOSS):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=-6 if o.name==RING else 2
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
    flow=[];floor=[];openings=[];tracks=[];caught=[];face=[]
    for x in np.linspace(-46.28,46.54,13):
        for y in np.linspace(-36.72,36.13,11):
            a=hit(BOWL,(x,y,31.),-UP,28.);b=hit(BOWL,(x,y,.65),UP,5.)
            if a is None or b is None or not 3.13<a[2]-b[2]<3.71:
                raise ValueError("The catch dish must have a real uninterrupted solid basin")
            floor.append(float(a[2]-b[2]))
    for t in np.linspace(.02,math.tau+.02,65,endpoint=False):
        v=xyz(t,1.,0.);q=xyz(t,21.2,16.82)
        a=hit(BOWL,q,v,86.)
        b=.739*math.cos(3*t+.322)+.281*math.sin(6*t-.284)
        k=(16.82-13.17)/(17.56-13.17)
        expected=84.05+k*(87.49-84.05)+(1.80+k*.13)*b
        if a is None or abs(np.linalg.norm(a[:2])-expected)>.046:raise ValueError("Actual retaining wall has opened")
        q=xyz(t,92.62+2.41*(.739*math.cos(3*t+.322)+.281*math.sin(6*t-.284)),35.)
        a=hit(BOWL,q,-UP,14.)
        if a is None or not 22.03<a[2]<=25.31:raise ValueError("Actual bowl rim is no longer raised around its full perimeter")
        flow.append(float(a[2]))
    for n,a0 in zip(STUD,PH):
        e=xyz(a0,1.,0.);b=np.asarray([-e[1],e[0],0.])
        q=xyz(a0,K,34.23)
        for t in np.linspace(.13,math.tau+.13,27,endpoint=False):
            a=q+4.276*(math.cos(t)*e+math.sin(t)*b)
            if hit(RING,a,-UP,12.) is not None:raise ValueError("A real large entry is not open for the pin head")
            openings.append(t)
        for x in np.linspace(.022,END-.47,31):
            a=a0+x/K;e=xyz(a,1.,0.);b=np.asarray([-e[1],e[0],0.]);q=xyz(a,K,34.23)
            for t in np.linspace(.1,math.tau+.1,13,endpoint=False):
                p=q+2.251*(math.cos(t)*e+math.sin(t)*b)
                if hit(RING,p,-UP,12.) is not None:raise ValueError("A real continuous twist track became occluded")
                tracks.append(x)
        a=a0+END/K;e=xyz(a,1.,0.);b=np.asarray([-e[1],e[0],0.])
        for x in (-.733,-.238,.309,.727):
            for r in (-3.36,-3.043,3.099,3.387):
                p=xyz(a,K,27.23)+e*r+b*x
                a1=hit(RING,p,UP,2.9)
                a2=hit(n,p,UP,2.9)
                if a1 is None or a2 is None or abs(a1[2]-GZ1)>.003 or not .111<a2[2]-a1[2]<.154:
                    raise ValueError("The actual locked head lacks a positive travel stop above the captured ring")
                caught.append(float(a2[2]-a1[2]))
        for s in (-1,1):
            p=xyz(a0,K+12.13*s,36.01)
            k=hit(RING,p,-UP,13.)
            if k is None or abs(k[2]-GZ1)>.003:raise ValueError("Missing carrier above its continuous planar annular face")
            face.append(float(k[2]))
    return dict(uninterrupted_catch_floor_rays=len(floor),actual_basin_floor_mm=[min(floor),max(floor)],
       closed_sidewall_witnesses=len(flow),actual_raised_basin_rim_mm=[min(flow),max(flow)],
       bayonet_head_entry_rays=len(openings),continuous_twist_track_rays=len(tracks),
       positive_captive_head_witnesses=len(caught),captured_head_axial_gap_mm=[min(caught),max(caught)],
       load_or_water_performance_simulated=False)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Eight basic basin components should remain individually editable")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 189.06<E[0]<189.24 or not 190.02<E[1]<190.21 or not 44.63<E[2]<45.16:
        raise ValueError(f"Original drip saucer extent changed: {E}")
    print("H484 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def shifted(d,t,ang=0.):
    p,f,u=d;s,c=math.sin(ang),math.cos(ang)
    Q=np.asarray([[c,s,0.],[-s,c,0.],[0.,0.,1.]])
    return p@Q+np.asarray(t),f,u

def pot():
    E=((32.15,65.99),(32.76,68.01),(34.41,70.04),(35.96,72.19),(38.91,75.09),
       (39.87,77.16),(40.58,78.51),(41.97,78.82),(42.71,78.43),(43.32,77.38),
       (43.51,75.35),(44.87,75.08),(55.29,76.41),(83.23,80.44),(109.56,86.36),
       (138.92,92.31),(141.58,93.18),(143.16,93.27),(144.02,92.44),(144.06,90.08),
       (143.55,89.01),(141.62,88.61),(138.41,89.34),(109.58,82.69),(80.02,76.04),
       (58.62,70.04),(45.52,67.67),(41.47,62.72),(39.28,54.11),(39.21,14.42),
       (38.61,12.31),(36.68,11.97),(33.08,11.99),(32.15,12.83))
    return uv(loft([ring(z,r) for z,r in E],True))

def droplet(x,y,z,r,h):
    return uv(loft([ring(z+h*math.cos(t),r*math.sin(t)*(1.-.27*math.cos(t)),x,y)
       for t in np.linspace(.052,math.pi-.052,35)]))

def flower_pet(x,y,z,a,l,w):
    E=xyz(a,1.,0.);N=np.asarray([-E[1],E[0],0.]);t=np.linspace(.011,.991,34)
    q=np.arange(24)*math.tau/24.
    P=np.asarray([x,y,z])+t[:,None]*l*E+(l*(.52*t-.88*t*t))[:,None]*UP
    V=w*np.sin(math.pi*t)**.713
    Q=P[:,None,:]+V[:,None,None]*np.cos(q)[None,:,None]*N[None,None,:]+(
         (.26+.611*np.sin(math.pi*t))[:,None]*np.sin(q)[None,:]+.128*V[:,None]*np.cos(q)[None,:]**2)[:,:,None]*UP
    return uv(loft(Q))

def stage_pot(include):
    D={"Temporary external ceramic hanging pot":(pot(),"Host")}
    if not include:return D
    for i,a in enumerate(PH):
        q=xyz(a,89.32,144.67)
        h=xyz(a,60.39,186.97)
        k=xyz(a,44.65,211.92)
        h[1]+=.61
        t=xyz(a,3.63,274.54)
        Q=smooth([q,h,k,t])
        ori=xyz(a+math.pi/2.,1.,0.)
        D[f"Temporary external suspension cord {i+1}"]=(wrap(Q,1.483,1.396,ori),"Cord")
    D["Temporary artificial pot top disk"]=(uv(loft([ring(z,r) for z,r in ((128.8,76.02),(130.8,86.29),(132.1,86.71),(132.76,76.32),(133.1,34.7))])),"Earth")
    for i in range(5):
        a=(i+.27)*math.tau/5.
        xy=xyz(a,37.3,133.01);Q=smooth([xy,xyz(a,54.89,149.27),xyz(a,77.24,151.49),xyz(a,91.18,141.31)])
        D[f"Temporary artificial curved stem {i+1}"]=(wrap(Q,1.068,.911,xyz(a+math.pi/2.,1.,0.)),"Leaf")
        for j in range(3):
            q=Q[13+j*6]
            D[f"Temporary artificial leaf {i+1}-{j+1}"]=(flower_pet(*q,a+(.52 if j%2==0 else -.45),19.69+4.08*j,7.63+.94*j),"Leaf")
    for i,(x,y,z,r,h) in enumerate(((.21,.24,27.91,2.57,4.56),(-.88,.71,16.99,2.03,3.09),(.65,-.91,10.51,1.86,1.44))):
        D[f"Temporary illustrative falling glass drop {i+1}"]=(droplet(x,y,z,r,h),"Drop")
    return D

def stage_data(v,P):
    D={}
    if v=="hero":return {n:(d,OWN[n]) for n,d in P.items()}
    if v=="joint":
        for n,d in P.items():
            if n==RING or n in CLIP:d=shifted(d,(0.,0.,18.05),.12)
            D[n]=(d,OWN[n])
    if v=="release":
        for n,d in P.items():
            d=shifted(d,(-96.4,0.,0.)) if n==RING or n in CLIP else shifted(d,(101.1,6.6,0.),-END/K)
            D[n]=(d,OWN[n])
        for n,(d,k) in stage_pot(False).items():D[n]=(shifted(d,(-96.4,0.,0.)),k)
    if v=="installed":
        D={n:(shifted(d,(0.,0.,24.)),OWN[n]) for n,d in P.items()}
        D.update({n:(shifted(d,(0.,0.,24.)),k) for n,(d,k) in stage_pot(True).items()})
    return D

VIEWS={
    "hero":((.246,-.419,.365),(.000,.000,.018),.251,4,5),
    "joint":((.267,.213,.221),(.059,.024,.034),.141,3,4),
    "release":((.162,-.620,.417),(.000,.000,.059),.490,4,5),
    "installed":((.254,-.629,.451),(.000,.000,.154),.388,6,5)
}
def stage(s,v):
    if v=="hero":return
    M={m:s.objects[n].data.materials[0] for n,m in OWN.items()}
    if v in ("release","installed"):M["Host"]=solid("Photo only warm shell pink external pot",(.545,.372,.262),.676)
    if v=="installed":
        M["Cord"]=solid("Photo only warm oat suspension cords",(.448,.343,.202),.746)
        M["Earth"]=solid("Photo only inert planting medium facade",(.091,.061,.042),.907)
        M["Leaf"]=solid("Photo only olive artificial decorative foliage",(.166,.266,.107),.679)
        M["Drop"]=solid("Photo only transmitted blue-tinted solid glass illustration",(.609,.829,.819),.144)
        I=M["Drop"].node_tree.nodes["Principled BSDF"].inputs
        I["Transmission Weight"].default_value=.917;I["IOR"].default_value=1.331
    for n in OWN:s.objects[n].hide_render=True
    for n,(d,k) in stage_data(v,parts()).items():mesh("Photo only "+v+" "+n,d,M[k])

def lights(s,v):
    L=(
      ((-.395,-.364,.392),72.6,.304,.415,(1.,.897,.748),(-.029,-.012,.027)),
      ((.431,-.145,.332),33.1,.239,.315,(.907,.945,1.),(.018,-.003,.026)),
      ((.247,.379,.514),51.7,.245,.414,(1.,.904,.769),(-.02,.017,.034)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.126,.136,.122,1.);B["Strength"].default_value=.292
    s.view_settings.exposure=-.276
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.229,.214,.198,1.)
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
