"""H486 / Alder Orbit, original visual model of a hinged household air-layering pod.
Two hollow valves, true hinge, sliding keeper, and split rod liners. The viewing valve has genuine transmission.
Category appearance only: https://frogfather.co.uk/product/plant-propagation-rooting-ball/
Inert display rod and an abstract molded pad are photography props. No propagation instructions, biology or performance claims.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|open|keeper|display [width] [samples]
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

ASSET="H486"
FRONT="01 Honey clear hollow hinged half"
BACK="02 Laurel solid finish hollow back half"
GATE="03 Actual lift off slide keeper"
PIN="04 Bronze hinge pin"
BARRELS=("05 Lower rear hollow hinge eye","06 Front center hollow hinge eye","07 Upper rear hollow hinge eye")
TABS=("08 Lower rear hinge limb","09 Front hinge limb","10 Upper rear hinge limb")
KEYS=("11 Rear captured keeper key","12 Front captured keeper key")
END=("13 Rear bottom half collar","14 Rear top half collar","15 Front bottom half collar","16 Front top half collar")
SEAL=("17 Right seam russet welt","18 Left seam russet welt")
AMBER="Warm pale honey transmission half"
LAUREL="Laurel sage fine stipple half"
RUSSET="Soft russet matte cushions and keeper"
BRASS="Satin burnished bronze pin"
OWN={FRONT:AMBER,BACK:LAUREL,GATE:RUSSET,PIN:BRASS,
     **dict.fromkeys(BARRELS,LAUREL),**dict.fromkeys(TABS,LAUREL),
     **dict.fromkeys(KEYS,LAUREL),**dict.fromkeys(END,RUSSET),**dict.fromkeys(SEAL,RUSSET)}
MOVING={FRONT,BARRELS[1],TABS[1],KEYS[1],END[2],END[3],*SEAL}
PX=-43.89
A=np.arange(120)*math.tau/120.
B=np.linspace(0.,math.pi,109)
UP=np.asarray([0.,0.,1.])

OUT=((3.20,7.44,7.40),(3.72,7.82,7.73),(6.03,8.10,8.02),(10.57,10.83,10.12),
     (14.28,15.07,13.90),(20.48,23.74,19.19),(28.23,31.48,26.64),(37.70,36.15,31.59),
     (46.47,37.72,34.22),(55.48,37.48,34.15),(64.41,34.79,31.53),(73.33,30.34,26.11),
     (79.76,24.09,20.20),(85.50,16.73,14.31),(89.23,11.21,10.71),(91.41,9.77,9.45),
     (92.93,9.65,9.36),(93.41,9.29,9.14))
IN=((3.20,5.92,5.82),(3.72,5.65,5.52),(6.03,5.82,5.68),(10.57,8.34,7.52),
     (14.28,12.43,11.22),(20.48,21.31,16.78),(28.23,29.08,24.07),(37.70,33.75,29.21),
     (46.47,35.28,31.67),(55.48,35.09,31.83),(64.41,32.33,29.22),(73.33,27.98,23.74),
     (79.76,21.58,17.81),(85.50,14.39,12.00),(89.23,8.78,8.26),(91.41,7.37,7.02),
     (92.93,7.22,6.87),(93.41,7.41,7.13))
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
    W=.5+np.stack(((K[:,:,0]+.14*K[:,:,2])/147.,(K[:,:,1]-.22*K[:,:,2])/119.),axis=-1)
    return p,f,W.reshape(-1,2)

def curve(P,step=.578):
    P=np.asarray(P,float);dx=np.diff(P[:,0]);V=np.diff(P[:,1:],axis=0)/dx[:,None]
    D=np.zeros_like(P[:,1:]);D[0]=V[0];D[-1]=V[-1]
    for i in range(1,len(P)-1):
        g=(V[i-1]*V[i])>0.
        a=2.*dx[i]+dx[i-1];b=dx[i]+2.*dx[i-1]
        D[i,g]=(a+b)/(a/V[i-1,g]+b/V[i,g])
    Q=[]
    for i,h in enumerate(dx):
        for u in np.linspace(0.,1.,int(math.ceil(h/step))+1,endpoint=False):
            u2=u*u;u3=u*u2
            v=P[i,1:]*(2*u3-3*u2+1)+h*D[i]*(u3-2*u2+u)+P[i+1,1:]*(-2*u3+3*u2)+h*D[i+1]*(u3-u2)
            Q.append(np.r_[P[i,0]+u*h,v])
    return np.r_[Q,[P[-1]]]

def half(n,s,t=0.):
    R=np.asarray(n);Q=[]
    for z,x,y in R:
        h=t*math.sin(math.pi*(z-3.20)/(93.41-3.20))**2
        f=h*(.76*np.cos(5.*B+.22)+.24*np.sin(9.*B))*(np.sin(B)**2)
        Q.append(np.c_[(x+f)*np.cos(B),s*(.228+(y+f)*np.sin(B)),np.full(len(B),z)])
    return Q

def half_walls(Q,P):
    R=Stitch()
    for a,b,c,d in zip(Q[:-1],Q[1:],P[:-1],P[1:]):
        R.join(a,b,False);R.join(c,d,False)
        for j in (0,-1):
            R.face(a[j],b[j],d[j]);R.face(a[j],d[j],c[j])
    R.join(Q[0],P[0],False);R.join(Q[-1],P[-1],False)
    return uv(R.data())

def shell(s):return half_walls(half(curve(OUT),s,.468 if s>0 else .29),half(curve(IN),s))

def collar(s,top):
    if top:
        E=((89.6,6.61,6.19),(90.04,7.14,6.82),(91.76,7.074,6.79),(93.57,7.06,6.77),
           (94.11,7.021,6.81),(94.47,6.614,6.43))
        I=((89.6,4.788,4.698),(90.04,4.837,4.752),(91.76,4.617,4.526),(93.57,4.576,4.481),
           (94.11,4.619,4.517),(94.47,4.753,4.662))
    else:
        E=((2.45,5.28,5.12),(2.83,5.57,5.45),(4.36,5.551,5.412),(5.56,5.567,5.450),
           (6.89,5.695,5.531),(7.22,5.68,5.541))
        I=((2.45,4.729,4.638),(2.83,4.63,4.542),(4.36,4.596,4.499),(5.56,4.620,4.510),
           (6.89,4.727,4.632),(7.22,4.765,4.682))
    return half_walls(half(E,s),half(I,s))

def turn(z,r,x=PX,y=0.):
    return np.c_[x+r*np.cos(A),y+r*np.sin(A),np.full(len(A),z)]

def barrel(z0,z1):
    E=((z0,4.98),(z0+.29,5.42),(z0+.73,5.65),(z1-.67,5.65),(z1-.29,5.42),(z1,5.11),
       (z1,2.94),(z1-.38,2.731),(z0+.42,2.731),(z0,2.95))
    return uv(loft([turn(z,r) for z,r in E],True))

def pin():
    E=((23.51,3.811),(23.74,4.00),(24.40,4.13),(24.81,4.03),(24.85,2.53),
       (26.61,2.51),(76.39,2.51),(77.33,2.48),(77.38,3.45),(78.13,3.61),(78.69,3.43),(79.01,3.14))
    return uv(loft([turn(z,r) for z,r in E]))

def box(x,y,z,w,h,t,r):
    def R(k,j):
        Q=[]
        for i,(s,b) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            a=i*math.pi/2.+np.linspace(0.,math.pi/2.,18)
            Q.extend(np.c_[x+s*(w-r)+(r-j)*np.cos(a),y+b*(h-r)+(r-j)*np.sin(a),np.full(len(a),k)])
        return np.asarray(Q)
    return uv(loft([R(z, .277),R(z+.379,0.),R(z+t-.332,0.),R(z+t,.262)]))

def polycap(P,Z,E):
    D=Stitch();P=np.asarray(P);arr=[np.c_[P,np.full(len(P),z)] for z in Z]
    for a,b in zip(arr[:-1],arr[1:]):D.join(a,b)
    def cross(a,b):return a[0]*b[1]-a[1]*b[0]
    q=list(range(len(P)));T=[];sg=math.copysign(1.,sum(cross(P[i],P[(i+1)%len(P)]) for i in q))
    while len(q)>3:
        for m,j in enumerate(q):
            i=q[m-1];k=q[(m+1)%len(q)]
            if sg*cross(P[j]-P[i],P[k]-P[i])<=1.e-8:continue
            if any(all(sg*cross(P[b]-P[a],P[l]-P[a])>=-1.e-9 for a,b in ((i,j),(j,k),(k,i)))
                    for l in q if l not in (i,j,k)):continue
            T.append((i,j,k));q.pop(m);break
        else:raise ValueError("Invalid nonconvex keeper")
    T.append(tuple(q))
    for R in (arr[0],arr[-1]):
        for a,b,c in T:D.face(R[a],R[b],R[c])
    return uv(D.data())

def gate():
    table=((38.19,-7.230),(43.91,-8.05),(47.68,-7.41),(48.46,-6.38),(48.49,6.31),
      (47.75,7.41),(44.08,8.063),(38.20,7.23),(37.79,6.75),(37.80,5.099),
      (44.37,4.790),(45.07,4.474),(45.42,3.72),(45.42,-3.72),
      (45.07,-4.474),(44.37,-4.790),(37.80,-5.099),(37.79,-6.75))
    return polycap(table,(49.10,49.66,63.04,63.40),0.)

def curve3(P):
    P=np.asarray(P);Q=[]
    for a,b,c,d in zip(np.r_[P[:1],P[:-2]],P[:-1],P[1:],np.r_[P[2:],P[-1:]]):
        t=np.linspace(0.,1.,11,endpoint=False)[:,None]
        Q.extend(.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
    return np.r_[Q,[P[-1]]]

def pipe(P,w,r,axis):
    Q=np.asarray(P);B0=np.asarray(axis);T=np.gradient(Q,axis=0)
    N=np.cross(T,B0);N/=np.linalg.norm(N,axis=1,keepdims=True)
    t=np.arange(32)*math.tau/32.
    L=Q[:,None,:]+w*np.cos(t)[None,:,None]*B0[None,None,:]+r*np.sin(t)[None,:,None]*N[:,None,:]
    return uv(loft(L))

def seal(k):
    C=curve(OUT);a=C[(C[:,0]>12.2)&(C[:,0]<86.61)]
    Q=np.c_[k*(a[:,1]-.74),np.full(len(a),-.185),a[:,0]]
    return pipe(Q,.183,.741,(0.,1.,0.))

def parts():
    Q={FRONT:shell(-1),BACK:shell(1),GATE:gate(),PIN:pin()}
    Q.update(zip(BARRELS,(barrel(25.11,43.08),barrel(43.42,61.28),barrel(61.67,77.01))))
    Q.update(zip(TABS,(box(-37.452,2.20,29.0,4.93,1.72,11.2,1.12),
                       box(-37.452,-2.20,47.1,4.93,1.72,11.2,1.12),
                       box(-35.552,2.02,65.1,6.95,1.72,7.91,1.11))))
    Q[KEYS[0]]=box(39.81,2.563,50.42,4.59,1.876,10.25,1.118)
    Q[KEYS[1]]=box(39.81,-2.563,50.42,4.59,1.876,10.25,1.118)
    Q.update(zip(END,(collar(1,False),collar(1,True),collar(-1,False),collar(-1,True))))
    Q[SEAL[0]]=seal(1);Q[SEAL[1]]=seal(-1)
    return Q

def material_set(out):
    rng=np.random.default_rng(486714);u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u);a=lattice(rng,25);b=lattice(rng,93);c=lattice(rng,258);d=lattice(rng,603)
    M={}
    for n,col,r,f,h in (
       (LAUREL,(.206,.303,.169),.651,.062*a+.042*b+.053*c+.051*d,.0108*b+.0076*c+.0101*d),
       (RUSSET,(.444,.210,.125),.663,.047*a+.056*b+.061*c+.035*d,.0119*b+.0109*c+.0084*d)):
        M[n]=material(out,n,np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None],r+.036*a+.031*c,h,491.)
    M[AMBER]=solid(AMBER,(.873,.674,.438),.163)
    I=M[AMBER].node_tree.nodes["Principled BSDF"].inputs
    I["Transmission Weight"].default_value=.956;I["IOR"].default_value=1.423
    M[BRASS]=solid(BRASS,(.523,.332,.151),.463,.682)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Alder Orbit authored finish").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Split household garden chamber. Inert demonstration rod and plug are render-stage props only."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (LAUREL,RUSSET):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    if m==AMBER:
        n=next((p for p in mats[0].node_tree.nodes if p.type=="BSDF_PRINCIPLED"),None)
        if not n or n.inputs["Transmission Weight"].default_value<.94:raise ValueError("Actual amber inspection transmission changed")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=0 if o.name in BARRELS else 2
    if len(b.verts)-len(b.edges)+len(b.faces)!=g:raise ValueError("A repaired seam or real fastener cavity was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def xyz(a,r,z):
    return np.asarray([r*math.cos(a),r*math.sin(a),z])

def twist(d,angle):
    p,f,u=d;c,s=math.cos(angle),math.sin(angle)
    Q=np.asarray([[c,s,0.],[-s,c,0.],[0.,0.,1.]])
    O=np.asarray([PX,0.,0.])
    return (p-O)@Q+O,f,u

def place(d,T):
    p,f,u=d;return p+np.asarray(T),f,u

def mechanics(M):
    def hit(n,p,d,l):return cast(M[n][1],p,d,l)
    cavities=[];bore=[];mount=[];opening=[];seal=[];locks=[]
    for z in np.linspace(24.669,76.396,16):
        for d,n in (((0.,1.,0.),BACK),((0.,-1.,0.),FRONT)):
            d=np.asarray(d);p=np.asarray([0.,0.,z])
            a=hit(n,p,d,42.);b=hit(n,p+d*45.,-d,36.)
            if a is None or b is None or not 2.06<(b-a)@d<2.98:raise ValueError("The mold cavity is no longer truly open with a closed thin wall")
            cavities.append(float((b-a)@d))
    for j in range(43):
        t=(j+.289)*math.tau/43.
        d=np.asarray([math.cos(t),math.sin(t),0.])
        for n,z in zip(BARRELS,(31.934,52.215,68.728)):
            p=np.asarray([PX,0.,z]);a=hit(n,p,d,5.1);b=hit(PIN,p+4.12*d,-d,2.92)
            if a is None or b is None or not .209<(a-b)@d<.233:
                raise ValueError("True open independent axle eyes no longer fit the pin")
            bore.append(float((a-b)@d))
        if hit(BACK,3.813*d+[0.,0.,98.],-UP,98.) is not None or hit(FRONT,3.813*d+[0.,0.,98.],-UP,98.) is not None:
            raise ValueError("The two closed pod halves leave no real enabled axial space for the inert display rod")
        for n in END:
            if hit(n,3.813*d+[0.,0.,98.],-UP,98.) is not None:
                raise ValueError("Actual separate elastomeric half-collars close the display rod passage")
        opening.append(1)
    for s,n in ((1,BACK),(-1,FRONT)):
        d=np.asarray([0.,float(s),0.])
        for z in (4.476,5.412,91.637,92.445):
            p=np.asarray([0.,0.,z])
            lip=END[(int(s<0)*2)+(1 if z>80. else 0)]
            a=hit(n,p,d,10.31);b=hit(lip,p+9.2*d,-d,4.6)
            if a is None or b is None or not .029<(a-b)@d<.572:raise ValueError(f"Actual split liner clearance invalid {n,z,a,b}")
            mount.append(float((a-b)@d))
    for s,n in ((1,KEYS[0]),(-1,KEYS[1])):
        d=np.asarray([0.,float(s),0.])
        for x in np.linspace(39.817,43.052,11):
            for z in np.linspace(51.89,59.12,8):
                p=np.asarray([x,0.,z])
                a=hit(GATE,p,d,8.9);b=hit(n,p+6.2*d,-d,3.81)
                if a is None or b is None or not .29<(a-b)@d<.732:
                    raise ValueError("The actual sliding clasp no longer receives both independent keys")
                locks.append(float((a-b)@d))
    for n,k in zip(SEAL,(1,-1)):
        for z in np.linspace(17.67,80.21,13):
            c=curve(OUT);x=k*(np.interp(z,c[:,0],c[:,1])-.74);p=np.array([x,.37,z])
            a=hit(n,p,np.array([0.,-1.,0.]),.792)
            if a is None or abs(a[1])>.072:raise ValueError("A physical split flange welt is missing")
            seal.append(float(a[1]))
    return dict(shell_wall_witnesses=len(cavities),actual_chamber_wall_mm=[min(cavities),max(cavities)],
      genuine_hinge_fit_witnesses=len(bore),axle_clearance_mm=[min(bore),max(bore)],
      closed_rod_passage_rays=len(opening),actual_split_liner_ring_mm=[min(mount),max(mount)],
      true_sliding_keeper_key_witnesses=len(locks),key_lateral_clearance_mm=[min(locks),max(locks)],
      real_perimeter_welts=len(seal),living_root_or_retention_effect_simulated=False)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("The fully editable independent chamber assembly is incomplete")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 97.88<E[0]<98.13 or not 68.5<E[1]<69.63 or not 91.98<E[2]<92.08:
        raise ValueError(f"Original hinged pod extent changed: {E}")
    print("H486 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def rod():
    Q=[]
    E=((-28.21,14.15,5.23,3.35),(-15.56,7.93,2.70,3.51),(-3.77,2.09,.77,3.56),
      (-.31,.11,.07,3.73),(2.29,0.,0.,3.812),(15.24,0.,0.,3.851),(45.68,0.,0.,3.69),
      (79.23,0.,0.,3.739),(96.17,0.,0.,3.810),(103.53,-2.22,.67,3.541),(117.18,-4.61,1.19,3.419),
      (133.4,-16.41,-1.72,2.96),(149.57,-25.73,-4.21,2.34),(159.44,-27.15,-6.41,2.14))
    for z,x,y,r in curve(E,.846):
        Q.append(turn(z,r,x,y))
    return uv(loft(Q))

def prop_insert():
    E=((28.30,10.21,8.43),(28.93,13.74,11.99),(36.08,18.86,16.34),(53.12,19.20,17.10),
        (64.71,16.89,13.34),(66.27,13.34,10.07))
    P=[]
    for z,x,y in E:
        f=1.+.051*np.cos(7*A+.8)+.033*np.sin(5*A+.04*z);c=np.cos(A);s=np.sin(A)
        P.append(np.c_[x*c*f,y*s*f,np.full(len(A),z)])
    for z,r in ((66.27,4.31),(64.49,4.24),(30.17,4.24),(28.30,4.31)):
        P.append(turn(z,r,0.,0.))
    return uv(loft(P,True))

def stage_data(v,P):
    Q={}
    for n,d in P.items():
        if v=="open":
            if n in MOVING:d=twist(d,math.radians(-104.7))
            if n==GATE:d=place(d,(6.2,0.,22.8))
        if v=="keeper" and n==GATE:d=place(d,(0.,0.,16.91))
        if v=="display":d=place(d,(0,0,30.2))
        Q[n]=(d,OWN[n])
    if v=="display":
        Q["Fake continuous uncut synthetic display rod"]=(place(rod(),(0,0,30.2)),"WOOD")
        Q["Fake inert separate molded sample plug"]=(place(prop_insert(),(0,0,30.2)),"CORE")
    return Q

VIEWS={
 "hero":((.166,-.273,.217),(.000,.000,.049),.143,5,4),
 "open":((.166,-.317,.213),(-.015,-.027,.049),.218,4,5),
 "keeper":((.214,-.196,.169),(.028,.000,.056),.104,4,5),
 "display":((.142,-.327,.241),(-.007,.000,.094),.233,6,5)
}

def stage(s,v):
    if v=="hero":return
    M={m:s.objects[n].data.materials[0] for n,m in OWN.items()}
    if v=="display":
        M["WOOD"]=solid("Photo only uncut molded display rod",(.249,.133,.071),.755)
        M["CORE"]=solid("Photo only dark inert synthetic core fixture",(.123,.136,.069),.854)
    for n in OWN:s.objects[n].hide_render=True
    for n,(d,k) in stage_data(v,parts()).items():mesh("Photo only "+v+" "+n,d,M[k])

def lights(s,v):
    L=(
      ((-.395,-.364,.392),43.9,.304,.415,(1.,.897,.748),(-.029,-.012,.027)),
      ((.431,-.145,.332),16.4,.239,.315,(.907,.945,1.),(.018,-.003,.026)),
      ((.247,.379,.514),31.3,.245,.414,(1.,.904,.769),(-.02,.017,.034)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.126,.136,.122,1.);B["Strength"].default_value=.292
    s.view_settings.exposure=-.276
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.210,.217,.183,1.)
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
