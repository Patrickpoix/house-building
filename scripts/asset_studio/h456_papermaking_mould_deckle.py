"""H456 / Alder Rill, an original household papermaking mould with separate lift-off deckle.
A real permeable sheet-forming screen, ash backing rails, removable brass-color screen binder and warm wood deckle.
Primary context only: https://www.mfa.org/programs/community-programs/art-making-at-home/handmade-paper
https://exhibits.library.cornell.edu/plant-based/feature/beaten-to-pulp
https://graphicarts.princeton.edu/2013/11/07/need-paper/
Visualization and geometric function only; no flow, hydraulic pressure, load or manufacturing claims.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|separated|use|under|detail [width] [samples]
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

ASSET="H456"
BASE="01 Spruce closed outer mould with real screen rebate"
TOP="02 Lift-off alder deckle with downstanding registration skirt"
NET="03 Fine perforated draining sheet-forming bronze screen"
RING="04 Removable bronze screen perimeter retainer"
SEAL="05 Compliant open deckle paper-edge land"
RIBX=(-64.4,-43.1,-21.5,0.,21.5,43.1,64.4)
RIBS=tuple(f"1{j} Separate ash screen support rib" for j in range(7))
FOOTP=((-98.2,-67.3),(-98.2,67.3),(98.2,-67.3),(98.2,67.3))
FEET=tuple(f"2{j} Broad dark cork draining foot" for j in range(4))
WOOD="Warm close-grain alder deckle"
ENAMEL="Spruce mineral mould finish"
BRONZE="Soft dark woven-tone phosphor bronze"
TRIM="Antique warm bronze perimeter retainer"
ASH="Neutral honey ash supports"
SOFT="Muted coal green soft paper-edge land"
CORK="Low-glare dusk cork feet"
OWN={BASE:ENAMEL,TOP:WOOD,NET:BRONZE,RING:TRIM,SEAL:SOFT,
     **{n:ASH for n in RIBS},**{n:CORK for n in FEET}}
NX,NY=108,74
GX=np.linspace(-89.9,89.9,NX+1)
GY=np.linspace(-62.05,62.05,NY+1)
NLOW,NHIGH=16.027,16.609
LOW_SEC=((219.2,158.5,9.13,3.08),(221.7,160.1,9.83,3.74),(223.04,161.84,10.40,5.58),
 (223.62,162.55,10.58,7.75),(223.65,162.60,10.60,13.24),(223.57,162.50,10.57,15.45),
 (223.02,162.03,10.38,16.49),(221.30,160.38,9.72,17.31),(180.81,124.91,.440,17.31),
 (180.81,124.91,.440,16.16),(180.70,124.76,.430,15.991),(173.80,118.40,4.23,15.991),
 (173.60,118.18,4.28,15.49),(173.62,118.16,4.29,5.10),(174.14,118.62,4.36,3.72),
 (175.21,119.68,4.65,3.08))
TOP_SEC=((228.18,167.25,11.21,11.74),(229.05,168.15,11.70,12.25),(229.53,168.65,11.97,13.44),
 (229.94,169.02,12.13,17.42),(229.91,168.99,12.12,24.14),(229.55,168.66,11.95,27.93),
 (228.61,167.73,11.42,29.60),(226.87,165.97,10.76,30.55),(224.41,163.58,10.11,31.13),
 (173.01,117.35,6.16,31.13),(171.60,116.01,5.67,30.66),(170.85,115.16,5.35,29.71),
 (169.91,114.58,5.11,20.34),(169.87,114.49,5.06,18.22),(170.07,114.69,5.16,17.89),
 (170.41,114.98,5.29,17.55),(221.66,160.99,10.19,17.55),
 (224.64,163.70,10.84,17.43),(224.81,163.86,10.89,16.96),(224.81,163.86,10.89,12.25),
 (225.60,164.64,10.99,11.74))
TRIM_SEC=((180.30,124.40,.35,16.645),(180.50,124.59,.35,16.812),(180.49,124.55,.38,17.116),
 (180.25,124.37,.47,17.256),(173.10,117.82,4.31,17.256),(172.81,117.52,4.21,17.132),
 (172.77,117.48,4.21,16.814),(173.05,117.74,4.31,16.645))
SEAL_SEC=((171.78,116.04,5.67,16.686),(172.03,116.29,5.78,16.811),
 (172.09,116.35,5.78,17.422),(171.92,116.21,5.69,17.686),(170.38,114.79,5.28,17.711),
 (169.26,113.80,4.86,17.597),(168.89,113.49,4.68,17.412),(168.91,113.52,4.69,16.821),
 (169.13,113.74,4.80,16.686))

class Stitch:
    def __init__(self,uv="disk"):
        self.P=[];self.F=[];self.U=[];self.I={};self.uv=uv
    def face(self,*pp):
        ix=[]
        for p in pp:
            x,y,z=q=tuple(round(float(v),8) for v in p)
            if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
            ix.append(self.I[q])
            u,v=.5+x/238.,.5+y/178.
            self.U.append((u,v))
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

def loft(RR,ring=False,uv="disk"):
    A=Stitch(uv)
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


def section(a):
    return loft([place_rr(*q) for q in a],True)

def rib(x):
    A=[]
    for y,k,z0 in ((-59.39,.66,11.89),(-58.77,.86,10.26),(-56.86,.96,8.65),(-49.7,1.0,6.98),
                    (-37.4,1.,6.26),(-18.4,1.02,5.82),(0.,1.01,5.69),(18.4,1.02,5.82),
                    (37.4,1.,6.26),(49.7,1.0,6.98),(56.86,.96,8.65),(58.77,.86,10.26),(59.39,.66,11.89)):
      Q=((-2.16,z0+.27),(-1.52,z0), (1.52,z0),(2.16,z0+.27),(2.34,z0+.63),
         (2.24,15.13),(1.87,15.74),(1.35,15.951),(-1.35,15.951),(-1.87,15.74),(-2.24,15.13),(-2.34,z0+.63))
      A.append([(x+k*a,y,z) for a,z in Q])
    return loft(A)

def foot(x,y):
    return loft([place_rr(w,h,r,z,x,y) for w,h,r,z in (
        (15.10,12.01,4.50,.008),(15.82,12.72,4.79,.27),(16.20,13.00,4.95,.85),
        (16.36,13.17,4.99,2.47),(15.88,12.70,4.78,3.13))])

def screen():
    xx,yy=np.meshgrid(GX,GY)
    gg=np.c_[xx.ravel(),yy.ravel()]
    i,j=np.meshgrid(np.arange(NX,dtype=np.int32),np.arange(NY,dtype=np.int32))
    ip=i.ravel();jp=j.ravel();n=NX*NY
    lo=jp*(NX+1)+ip
    O=np.c_[lo,lo+1,lo+NX+2,lo+NX+1]
    center=(gg[O[:,0]]+gg[O[:,2]])*.5
    # Slightly varied stamped open drains. Every aperture is real topology, not alpha.
    wx=.605+.028*np.sin(.67*ip+.86*jp)
    wy=.626+.024*np.sin(.43*ip-.57*jp)
    g=np.c_[wx,wy]
    u=np.asarray([[-1.,-1.],[1.,-1.],[1.,1.],[-1.,1.]])
    inner=(center[:,None,:]+g[:,None,:]*u).reshape(-1,2)
    m=len(gg);block=m+len(inner)
    Q=np.r_[gg,inner];K=np.arange(m,block,dtype=np.int32).reshape(n,4)
    P=np.r_[xy(Q,NHIGH),xy(Q,NLOW)]
    face=[]
    for k in range(4):
        l=(k+1)%4
        top=np.r_[np.c_[O[:,k],O[:,l],K[:,l]],np.c_[O[:,k],K[:,l],K[:,k]]]
        face.extend((top,block+top[:,[0,2,1]],np.c_[K[:,k],K[:,l],block+K[:,l]],np.c_[K[:,k],block+K[:,l],block+K[:,k]]))
        edge=(jp==0,ip==NX-1,jp==NY-1,ip==0)[k]
        o,l=O[edge,k],O[edge,l]
        face.extend((np.c_[l,o,block+o],np.c_[l,block+o,block+l]))
    F=np.concatenate(face,axis=0);uv=(P[F][:,:,:2]/[238.,178.]+.5).reshape(-1,2)
    return P,F.tolist(),uv

def parts():
    D={BASE:section(LOW_SEC),TOP:section(TOP_SEC),NET:screen(),RING:section(TRIM_SEC),SEAL:section(SEAL_SEC)}
    D.update({n:rib(x) for n,x in zip(RIBS,RIBX)})
    D.update({n:foot(*p) for n,p in zip(FEET,FOOTP)})
    return D

def solid(n,c,r,m=0.):
    v=bpy.data.materials.new(n);v.use_nodes=True;v.diffuse_color=(*c,1.)
    p=v.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1.);p["Roughness"].default_value=r;p["Metallic"].default_value=m
    return v


def material_set(out):
    rng=np.random.default_rng(456624)
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u)
    a=lattice(rng,23);b=lattice(rng,122);c=lattice(rng,397);d=lattice(rng,37)
    X=(U-.5)*238.;Y=(V-.5)*178.
    long=np.where(np.abs(X)/108.5>np.abs(Y)/79.7,U,V)
    grain=np.sin(math.tau*(78.*long+.70*a+.33*d))+.32*np.sin(math.tau*(156.*long+1.04*a+.59*b))
    pores=np.maximum(0.,-np.sin(math.tau*(113.*long+.79*a+.34*d)))**15
    softnotch=np.exp(-((np.abs(X)/108.5-np.abs(Y)/79.7)/.004)**2)
    speck=np.maximum(b*.55+c*.86-.66,0.)**2
    M={}
    for n,col,r,f,h in (
      (WOOD,(.367,.183,.077),.566,.119*grain-.108*pores+.067*a-.10*softnotch,.0089*grain-.0133*pores+.002*b),
      (ENAMEL,(.153,.227,.181),.606,.049*a+.040*b+.064*c-.36*speck,.0052*c+.0079*b-.0150*speck),
      (ASH,(.282,.173,.092),.584,.101*grain-.047*pores+.083*a,.0037*grain+.004*b),
      (CORK,(.128,.121,.089),.792,.092*a+.124*b+.075*c-.32*speck,.012*b+.018*c-.0212*speck)):
        col=np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None]
        M[n]=material(out,n,col,r+.045*a+.018*c,h,173.1)
    M[BRONZE]=solid(BRONZE,(.287,.225,.139),.547,.54)
    M[TRIM]=solid(TRIM,(.410,.297,.145),.468,.63)
    M[SOFT]=solid(SOFT,(.109,.142,.104),.717)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Alder Rill authored physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:
        f.material_index=0;f.use_smooth=n in (TOP,BASE,RING,SEAL,*RIBS,*FEET)
    q.update();o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o);return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Start in main repository")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def shift(x=0.,y=0.,z=0.):
    return Matrix.Translation((x*.001,y*.001,z*.001))

def build(out):
    P=parts()
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    M=material_set(out)
    for n,d in P.items():
        o=mesh(n,d,M[OWN[n]])
        o["design intent"]="Small household pulp screen with demountable upper deckle; all cavities modeled."
        if n in (TOP,SEAL):o["assembly transform"]="Both upper deckle parts lift together along Z."
        if n==NET:o["modeled drain openings"]=NX*NY
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
          export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (WOOD,ENAMEL,ASH,CORK):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    if o.name==NET and len(b.verts)-len(b.edges)+len(b.faces)!=2-2*NX*NY:
        raise ValueError("Drain screen lost real through-hole genus during export")
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    # Scale the double-precision coordinates before mathutils.Vector stores float32.
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def mechanics(M):
    V,T=M[NET]
    # Exact perimeter coordinates are not an exact-boundary ray question:
    # Blender BVH can reject a ray on the last pixel of a triangle after rounding.
    # Verify every actual top/bottom perimeter vertex, then hit face interiors
    # on both the solid web and all four outside vertical wall faces.
    perimeter=0
    for z in (NLOW,NHIGH):
        U=V[np.abs(V[:,2]-z)<.002]
        for axis,E,H in ((0,GX,GY),(1,GY,GX)):
            for edge in (E[0],E[-1]):
                chain=np.sort(U[np.abs(U[:,axis]-edge)<.002,1-axis])
                if len(chain)!=len(H) or np.max(np.abs(chain-H))>.002:
                    raise ValueError(f"Perimeter vertex chain missing or moved: z={z} axis={axis} edge={edge} expected={len(H)} got={len(chain)}")
                perimeter+=len(chain)
    rims=[]
    for i in range(0,NX+1,9):
        for j in range(0,NY+1,8):
            x=float(GX[i]+(.161 if i<NX else -.161))
            y=float(GY[j]+(.114 if j<NY else -.114))
            p=cast(T,(x,y,20.),(0.,0.,-1.),6.)
            if p is None or abs(p[2]-NHIGH)>.002:
                raise ValueError(f"Interior screen web missing near grid vertex {(i,j)} at {(x,y)}")
            rims.append(p)
    vertical=0
    for axis,E,H in ((0,GX,GY),(1,GY,GX)):
        for j,sign in ((0,-1),(-1,1)):
            edge=float(E[j]);d=np.zeros(3);d[axis]=-sign
            for a,b in zip(H[:-1],H[1:]):
                p=[0.,0.,NLOW+.263];p[axis]=edge+sign*1.4;p[1-axis]=float(a+.43*(b-a))
                q=cast(T,p,d,2.0)
                if q is None or abs(q[axis]-edge)>.002:
                    raise ValueError(f"Perimeter sidewall lost at axis={axis} edge={edge} along={p[1-axis]}")
                vertical+=1
    center_rays=0
    for i in range(NX):
        for j in range(NY):
            x=float(.5*(GX[i]+GX[i+1]));y=float(.5*(GY[j]+GY[j+1]))
            if cast(T,(x,y,20.),(0.,0.,-1.),8.) is not None:
                raise ValueError(f"Modeled opening {(i,j)} no longer passes through the mesh")
            center_rays+=1
    drain=[];direct=[]
    for i in range(1,NX-1,6):
      for j in range(1,NY-1,5):
        x=.5*(GX[i]+GX[i+1]);y=.5*(GY[j]+GY[j+1])
        if any(cast(T,(x+dx,y+dy,20.),(0.,0.,-1.),8.) is not None for dx,dy in ((0.,0.),(.32,.37),(-.32,.31),(.29,-.33),(-.35,-.37))):
            raise ValueError(f"Drain cell is blocked or has no clear throat {i},{j}")
        drain.append(5)
        if min(abs(x-a) for a in RIBX)>3.3 and abs(x)<84.5 and abs(y)<55.7:
            if any(cast(M[n][1],(x,y,36.),(0.,0.,-1.),37.) is not None for n in (BASE,TOP,RING,SEAL,*RIBS)):
                raise ValueError(f"Installed aperture crosses a support member {i},{j}")
            direct.append((i,j))
    if len(direct)<110:raise ValueError("Too little real open drainage region")
    seats=[];gap=[];depth=[];liftchecks=[]
    for v in (-43.,-26.3,-13.5,0.,12.8,28.4,45.4):
       for a in (0,1):
        b=1-a
        for sign in (-1,1):
          for z,lift in ((12.4,0.),(14.1,0.),(16.2,0.),(13.9,1.1),(15.9,3.4),(17.1,4.8)):
            p=[0.,0.,z];q=[0.,0.,z-lift];p[b]=q[b]=v;p[a]=sign*170.
            d=np.zeros(3);d[a]=-sign
            f=cast(M[BASE][1],p,d,120.)
            c=cast(M[TOP][1],q,-d,170.)
            if f is None or c is None:raise ValueError("Missing skirt fit witness")
            clearance=sign*(c[a]-f[a]);liftchecks.append(float(clearance))
            if clearance<.50 or clearance>1.95:
                raise ValueError(f"Rigid skirt collision or loose guide at {a} {v} {z} {lift}: {clearance}")
    for x,y in ((88.425,0.),(-88.425,0.),(0.,60.373),(0.,-60.373),(88.425,30.187),(-88.425,-30.187)):
        Sd=cast(M[BASE][1],(x,y,16.04),(0.,0.,-1.),3.)
        Hd=cast(M[RING][1],(x,y,16.56),(0.,0.,1.),3.)
        if Sd is None or Hd is None:raise ValueError("Rebate is not a true capture shoulder")
        seats.append((NLOW-Sd[2],Hd[2]-NHIGH))
    if min(v for p in seats for v in p)<.026 or max(v for p in seats for v in p)>.051:
        raise ValueError(f"Screen floats or is crushed in rebate: {seats}")
    for q,x in zip(RIBS,RIBX):
        for y in (-49.,-30.,0.,30.,49.):
            h=cast(M[q][1],(x,y,17.1),(0.,0.,-1.),3.)
            if h is None or not .069<NLOW-h[2]<.090:raise ValueError("Under-screen rib is too far or hard-intersects")
            gap.append(float(NLOW-h[2]))
    for x,y in ((84.92,0.),(-84.92,0.),(0.,57.33),(0.,-57.33),(84.92,25.),(-84.92,-25.)):
        h=cast(M[SEAL][1],(x,y,16.2),(0.,0.,1.),2.)
        if h is None or not .06<h[2]-NHIGH<.11:raise ValueError("Low deckle paper-edge land misses screen")
        depth.append(h[2]-NHIGH)
    return {"screen_labeled_throats":NX*NY,"individual_through_opening_rays":center_rays,
       "sampled_offset_aperture_rays":sum(drain),"unblocked_through_assembly_cells":len(direct),
       "perimeter_vertex_witnesses":perimeter,"perimeter_sidewall_witnesses":vertical,
       "interior_web_witnesses":len(rims),"skirt_guided_extraction_witnesses":len(liftchecks),
       "skirt_clearance_mm":(min(liftchecks),max(liftchecks)),"rabbet_clearance_mm":(min(v for p in seats for v in p),max(v for p in seats for v in p)),
       "rib_to_screen_mm":(min(gap),max(gap)),"soft_land_to_screen_mm":(min(depth),max(depth))}

def audit(out,fmt):
    sc=load(out,ASSET,fmt)
    objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Editable part count or names lost "+str(sorted(set(objects)^set(OWN))))
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    P=np.concatenate([v[0] for v in M.values()]);X=np.ptp(P,axis=0)
    if np.max(np.abs(X-[229.94,169.02,31.122]))>.035:raise ValueError(f"Mould changed scale {X}")
    print("H456 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(X))))

def sheet(x,y,z,w=166.3,h=111.5,shade=0):
    p=rr(w,h,7.1);t=np.arange(len(p))*math.tau/len(p)
    d=np.sin(21.*t+.2)+.48*np.cos(13*t+1.85)+.29*np.sin(31*t+.77)
    long=(p/[w*.50,h*.50])*(.48*d[:,None]);pen=p+long
    D=Stitch()
    A=xy(pen+[x,y],z)
    R=lambda a,z:xy(a*pen+[x,y],z)
    rings=[A,R(1.,z+.38+.11*d),R(.982,z+.72+.14*d),R(.897,z+.88+.18*d),
       R(.721,z+1.01+.20*d),R(.543,z+.94+.25*d),R(.284,z+1.07+.18*d)]
    for a,b in zip(rings[:-1],rings[1:]):D.join(a,b)
    D.cap(A);D.cap(rings[-1])
    return D.data()

def surface_height(mesh_data,x,y):
    V,F,U=mesh_data
    T=V[np.asarray(F)];A=T[:,1,:2]-T[:,0,:2];B=T[:,2,:2]-T[:,0,:2]
    P=np.asarray([x,y])-T[:,0,:2];den=A[:,0]*B[:,1]-A[:,1]*B[:,0]
    with np.errstate(divide="ignore",invalid="ignore"):
        u=(P[:,0]*B[:,1]-P[:,1]*B[:,0])/den;v=(A[:,0]*P[:,1]-A[:,1]*P[:,0])/den
        cover=(abs(den)>1.e-12)&(u>=-1.e-8)&(v>=-1.e-8)&(u+v<=1.+1.e-8)
    if not cover.any():raise ValueError("Pulp fiber left the real sheet")
    t=T[cover];return float(np.max(t[:,0,2]+u[cover]*(t[:,1,2]-t[:,0,2])+v[cover]*(t[:,2,2]-t[:,0,2])))

def sprig(p0,j,mat):
    x,y=p0
    m=3+(j%3);q=[];w=.09+(j%4)*.031;l=.58+(j%3)*.52
    a=math.sin(j*3.988)*math.tau;c,s=math.cos(a),math.sin(a)
    for u in np.linspace(-1.,1.,m):
        v=.27*(u*u-.31)+.18*u;X=x+u*l*.5*c+v*(-s);Y=y+u*l*.5*s+v*c
        q.append((X,Y))
    half=np.asarray([[-s,c]])*w
    Q=np.r_[np.asarray(q)+half,(np.asarray(q)-half)[::-1,:]]
    z=np.array([surface_height(mat,px,py) for px,py in Q]);D=Stitch();A=xy(Q,z-.013);B=xy(Q,z+.054);D.join(A,B);D.cap(A);D.cap(B)
    return D.data()

def pulp():
    P=solid("Photo only natural oat linen pulp",(.448,.387,.274),.547)
    dust=solid("Photo only retained roasted cellulose",(.294,.179,.088),.698)
    leaf=solid("Photo only retained fern cellulose",(.242,.280,.142),.71)
    S=sheet(0.,0.,33.865)
    mesh("Photo only original moist deckled pulp",S,P)
    rng=np.random.default_rng(122456)
    for j in range(135):
        x=float(rng.uniform(-77.,77.));y=float(rng.uniform(-51.,51.))
        mesh(f"Photo only pulp cellulose inclusion {j:03}",sprig((x,y),j,S),dust if j%5 else leaf)
    m=solid("Photo only warm gray-green draining dish",(.195,.252,.223),.54)
    T=((255.,194.,16.,.024),(260.,199.,18.3,1.06),(260.7,199.9,18.9,3.9),
       (258.6,198.0,18.3,15.74),(256.9,196.7,17.5,17.33),(249.2,189.2,14.7,17.36),
       (246.2,186.,13.8,15.63),(243.3,183.2,12.5,4.24))
    mesh("Photo only slab-backed draining dish",loft([place_rr(*q) for q in T]),m)
    water=solid("Photo only calm dark catchwater",(.152,.206,.196),.345,.34)
    mesh("Photo only catchwater plane",box(0.,0.,4.32,5.34,242.3,182.2,11.96),water)
    wood=solid("Photo only ochre draining bridge",(.337,.208,.112),.634)
    for i,y in enumerate((-67.3,67.3)):
        mesh(f"Photo only removable catch dish bearer {i}",box(0.,y,4.25,17.204,248.,13.6,2.6),wood)

VIEWS={
 "hero":((.246804,-.331054,.417301),(-.002196,.002946,.015301),.368),
 "separated":((.135975,-.431687,.519907),(.010975,-.006687,.008907),.661),
 "use":((.18903,-.284561,.440847),(.00303,-.004561,.018847),.435),
 "under":((.249,-.316,.298),(0.,-.002,.008),.362),
 "detail":((.145,-.201,.315),(.057,-.041,.041),.145)
}

def stage_geometry(s,view):
    if view in ("use","detail"):
        T=shift(0.,0.,17.197);pulp()
        for n in OWN:s.objects[n].matrix_world=T@s.objects[n].matrix_world
    elif view=="separated":
        T=shift(124.,7.,-11.734)@Matrix.Rotation(math.radians(-8.),4,"Z")
        U=shift(-122.,-1.,0.)@Matrix.Rotation(math.radians(7.),4,"Z")
        for n in OWN:
            o=s.objects[n];o.matrix_world=(T if n in (TOP,SEAL) else U)@o.matrix_world
    elif view=="under":
        T=shift(0.,0.,17.316)@Matrix.Rotation(math.pi,4,"X")
        for n in OWN:
            o=s.objects[n]
            if n in (TOP,SEAL):o.hide_render=True
            else:o.matrix_world=T@o.matrix_world

def lights(s):
    L=(
      ((-.224,-.263,.422),12.82,.188,.253,(1.,.869,.732),(-.016,-.003,.016)),
      ((.264,-.161,.181),5.62,.089,.151,(.869,.942,1.),(.019,-.011,.025)),
      ((.173,.226,.356),8.14,.150,.228,(1.,.901,.807),(.004,.005,.025)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.116,.143,.153,1.);B["Strength"].default_value=.409
    s.view_settings.exposure=-.23
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.223,.254,.253,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    s=load(out,ASSET,fmt);stage_geometry(s,view)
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
