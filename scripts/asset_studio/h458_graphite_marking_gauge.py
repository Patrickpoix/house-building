"""H458 / Quiet Edge, original adjustable parallel graphite marking gauge for small domestic woodwork.
A wide bearing fence, marked adjustable beam, captive thumb lock and rounded graphite point, not a blade or sharp metal scribe.
Category examples only: https://www.garryrogersfinewoodandpencil.com/wood/p/pencil-gauge
https://www.rockler.com/rockler-quick-draw-marking-gauge
Geometry and paper/wood visual layout only, not calibration, force, wear or manufacture approval.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|reverse|use|adjust [width] [samples]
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

ASSET="H458"
BEAM="01 Matte sage rectangular graduated beam"
TAIL="02 Captive dark-ash antiroll beam heel"
FENCE="03 Walnut C-shaped sliding edge fence"
CAP="04 Bronze colored removable lock bridge"
BOLT="05 Fluted captive thumb screw"
PAD="06 Resilient clamp pressure shoe"
SKIDS=("07 First planar warm bone fence shoe","08 Second planar warm bone fence shoe")
IDX="09 Pale copper pointer with calibrated edge datum"
HEAD="10 Sage rounded graphite carrier with true bore"
NOSE="11 Blunt warm bronze lower graphite seat"
MARK="12 Rounded removable graphite stylus"
F_BEAM="Sage rule face with original metric scale"
F_WOOD="Smoked warm walnut fence and heel"
F_BRASS="Low glare natural warm bronze"
F_DARK="Warm spruce rounded head finish"
F_SOFT="Deep umber resilient pressure shoe"
F_BONE="Muted oat bearing glide material"
F_INDEX="Warm copper index"
F_MARK="Dull nonmetallic dark graphite"
OWN={BEAM:F_BEAM,TAIL:F_WOOD,FENCE:F_WOOD,CAP:F_BRASS,BOLT:F_BRASS,PAD:F_SOFT,
     **{n:F_BONE for n in SKIDS},IDX:F_INDEX,HEAD:F_DARK,NOSE:F_BRASS,MARK:F_MARK}
OBS=(FENCE,CAP,BOLT,PAD,*SKIDS,IDX)
M_X=65.8
DATUM=10.98
FX=24.82
TX=-3.09
UP=2.72
LOCK=-.084
TOPZ=41.8
MARKZ=8.806
BSTART,BEND=-93.89,57.49
FENCE_SECTIONS=((-13.54,.962),(-13.10,.981),(-12.20,.995),(-9.34,1.),(6.94,1.),
 (9.46,.993),(10.37,.982),(10.487,.974),(10.53,.972))
COPEN=((-26.55,1.51),(-28.75,2.68),(-30.08,5.43),(-30.41,9.73),(-30.65,18.42),
 (-30.62,32.14),(-30.59,43.69),(-30.12,48.18),(-28.61,51.22),(-25.67,52.27),
 (-10.64,52.39),(-9.82,51.96),(-9.58,50.89),(-9.56,29.07),(-9.17,28.36),
 (-8.44,27.87),(8.44,27.87),(9.17,28.36),(9.56,29.07),(9.58,50.89),
 (9.82,51.96),(10.64,52.39),(25.67,52.27),(28.61,51.22),(30.12,48.18),(30.59,43.69),
 (30.62,32.14),(30.65,18.42),(30.41,9.73),(30.08,5.43),(28.75,2.68),(26.55,1.51))
BRIDGE=((22.02,18.31,4.19,42.63,3.94),(22.43,18.44,4.42,42.88,3.95),
 (22.62,18.46,4.48,43.47,3.95),(22.62,18.46,4.48,45.47,3.95),
 (22.62,18.47,4.48,45.80,3.84),(22.62,18.48,4.49,46.11,2.810),
 (22.69,18.59,4.50,52.46,2.810),(22.76,27.21,4.70,52.57,2.810),
 (22.76,34.78,4.76,53.05,2.815),(22.61,34.54,4.62,53.67,2.825),
 (22.25,34.21,4.44,53.91,2.936))
HEAD_SEC=((4.82,4.69,1.57,15.98,1.899),(5.29,5.08,1.86,16.77,1.91),(6.43,6.26,2.29,18.36,1.872),
 (8.62,7.86,3.09,21.43,1.867),(11.87,10.59,4.53,24.76,1.864),
 (14.72,13.71,5.08,28.58,1.864),(16.85,16.15,6.75,33.19,1.864),
 (16.83,16.10,6.73,40.00,1.864),(16.03,15.24,6.24,43.65,1.868),
 (14.41,13.67,5.90,45.45,1.876),(10.01,9.91,4.23,46.21,1.93))
NIB=((8.806,.165),(8.854,.218),(9.08,.354),(9.51,.635),(10.13,.867),(11.18,1.197),
 (12.26,1.432),(13.42,1.704),(15.12,1.731),(24.52,1.734),(43.82,1.729),(45.27,1.698),
 (47.33,1.684),(47.62,1.552))

class Stitch:
    def __init__(self,uv="disk"):
        self.P=[];self.F=[];self.U=[];self.I={};self.uv=uv
    def face(self,*pp):
        ix=[]
        for p in pp:
            x,y,z=q=tuple(round(float(v),8) for v in p)
            if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
            ix.append(self.I[q])
            if self.uv=="rule":u,v=(x+95.)/155.,(.50+y*.0357 if z>41.61 else .035+.0013*z)
            else:u,v=.5+x/236.,.5+y/161.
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


def triangulation(Q):
    P=np.asarray(Q,dtype=float)
    def d(a,b,c):
        v=b-a;w=c-a
        return v[0]*w[1]-v[1]*w[0]
    z=np.sum(P[:,0]*np.roll(P[:,1],-1)-P[:,1]*np.roll(P[:,0],-1))
    s=1. if z>0 else -1.
    ids=list(range(len(P)));tri=[]
    while len(ids)>3:
      ok=False
      for k,j in enumerate(ids):
        a=ids[k-1];b=j;c=ids[(k+1)%len(ids)]
        if s*d(P[a],P[b],P[c])<1.e-10:continue
        if any(s*d(P[a],P[b],P[t])>-.00000001 and s*d(P[b],P[c],P[t])>-.00000001 and s*d(P[c],P[a],P[t])>-.00000001
               for t in ids if t not in (a,b,c)):continue
        tri.append((a,b,c));del ids[k];ok=True;break
      if not ok:raise ValueError("Fence cap failed exact concave triangulation")
    return tri+[tuple(ids)]

def fence():
    D=Stitch();Q=np.asarray(COPEN,dtype=float);rings=[]
    for x,k in FENCE_SECTIONS:
        z=26.8+(Q[:,1]-26.8)*k;rings.append(np.c_[np.full(len(Q),x),k*Q[:,0],z])
    for a,b in zip(rings[:-1],rings[1:]):D.join(a,b)
    for j in triangulation(Q):
        for r in (rings[0],rings[-1]):D.face(*(r[k] for k in j))
    return D.data()

def beam():
    q=[]
    for x,k in ((BSTART,.939),(-93.65,.975),(-92.88,1.),(-89.1,1.),(-7.,1.),(45.16,1.),(52.01,1.),
                (55.65,.998),(57.17,.975),(BEND,.923)):
        P=rr(18.24*k,13.6*k,1.36*k);q.append(np.c_[np.full(len(P),x),P+[0.,35.]])
    return loft(q,uv="rule")

def heel():
    p=[]
    for x,y,z,a in ((-97.33,20.16,16.32,.82),(-97.00,20.65,16.78,.91),(-96.34,21.3,17.12,1.),
                    (-94.76,21.48,17.32,1.),(-93.71,21.32,17.16,1.),(-93.31,20.41,16.05,.97),
                    (-93.07,20.02,15.82,.964)):
      r=rr(y*a,z*a,2.4*a);p.append(np.c_[np.full(len(r),x),r+[0.,35.]])
    z=[]
    for x,y,h,k in ((-95.24,16.68,12.19,1.78),(-94.78,18.23,13.76,1.56),
                    (-93.97,18.55,13.94,1.47),(-93.07,18.61,14.01,1.45)):
        r=rr(y,h,k);z.append(np.c_[np.full(len(r),x),r+[0.,35.]])
    return loft(p+z[::-1])

def column(P,x0=0.,y0=0.,i0=0.):
    outer=[];inner=[]
    an=np.arange(96,dtype=np.float64)*math.tau/96.
    d=np.c_[np.cos(an),np.sin(an)]
    k=np.asarray([i0,0.]);mid=np.asarray([x0,y0])
    for w,h,r,z,o in P:
        box=np.asarray([w*.5-r,h*.5-r]);lo=np.zeros(len(an));hi=np.full(len(an),max(w,h)*2.)
        for j in range(38):
            t=(lo+hi)*.5
            q=k+d*t[:,None]
            outside=np.sum(np.maximum(0.,np.abs(q-mid)-box)**2,axis=1)>r*r
            lo=np.where(outside,lo,t);hi=np.where(outside,t,hi)
        outer.append(xy(k+d*((lo+hi)*.5)[:,None],z));inner.append(xy(k+o*d,z))
    return loft(outer+inner[::-1],True)

def polish(P,x=0.,y=0.,closed=False,flutes=False):
    a=np.arange(96)*math.tau/96.
    r=[]
    for z,w in P:
        k=np.interp(z,(56.1,57.01,59.86,60.74),(0.,1.,1.,0.),left=0.,right=0.) if flutes else 0.
        g=w-.37*k*(.5+.5*np.cos(24*a))**3
        r.append(xy(np.c_[g*np.cos(a),g*np.sin(a)]+[x,y],z))
    return loft(r,closed)

def marks():
    return polish(NIB,M_X)

def nose():
    q=((14.30,2.54),(14.48,2.82),(14.84,3.13),(15.29,3.28),(16.12,3.32),(17.12,3.27),(17.32,3.16),
       (17.42,2.75),(16.98,2.52),(16.10,2.42),(15.84,1.901),(14.66,1.89),(14.30,1.935))
    return polish(q,M_X,closed=True)

def shaft():
    return polish(((42.320,2.30),(42.45,2.483),(42.65,2.55),(45.00,2.584),(51.82,2.584),
       (52.48,2.600),(54.41,2.598),(55.14,2.94),(55.74,4.25),(56.12,6.93),
       (56.49,8.07),(56.96,8.62),(57.52,8.760),(58.92,8.774),(60.04,8.671),
       (60.48,8.420),(60.82,7.881),(61.03,7.018),(61.09,5.76)),TX,flutes=True)

def pad():
    return polish(((41.893,3.10),(41.98,3.37),(42.143,3.648),(42.43,3.642),(42.548,3.46),(42.597,3.13)),TX)

def skid(y):
    p=[]
    for x,k in ((10.402,.987),(10.561,1.),(10.839,1.),(10.949,.975),(DATUM,.953)):
        V=rr(11.26*k,22.65*k,3.17*k);p.append(np.c_[np.ones(len(V))*x,V+[y,15.6]])
    return loft(p)

def index():
    Q=np.asarray(((7.40,-1.84),(9.348,-1.25),(DATUM,0.),(9.348,1.25),(7.40,1.84),(7.02,0.)),float)
    return loft([xy(Q,42.67),xy(Q,43.18)])

def parts():
    return {BEAM:beam(),TAIL:heel(),FENCE:fence(),CAP:column(BRIDGE,x0=-1.91,i0=TX),
       BOLT:shaft(),PAD:pad(),SKIDS[0]:skid(-18.65),SKIDS[1]:skid(18.65),IDX:index(),
       HEAD:column(HEAD_SEC,x0=M_X,i0=M_X),NOSE:nose(),MARK:marks()}

def solid(n,c,r,m=0.):
    v=bpy.data.materials.new(n);v.use_nodes=True;v.diffuse_color=(*c,1.)
    p=v.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1.);p["Roughness"].default_value=r;p["Metallic"].default_value=m
    return v



PIX=(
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

def scale_mask(U,V):
    m=np.zeros_like(U)
    X=U[0]*155.-95.;Y=(V[:,0]-.50)/.0357
    def tile(x,y,w,h):
        i0,i1=np.searchsorted(X,[x-w*.5-.08,x+w*.5+.08])
        j0,j1=np.searchsorted(Y,[y-h*.5-.10,y+h*.5+.10])
        v=m[j0:j1,i0:i1]
        alpha=np.minimum((w*.5-np.abs(X[None,i0:i1]-x))/.066+.46,
                         (h*.5-np.abs(Y[j0:j1,None]-y))/.089+.46)
        np.maximum(v,np.maximum(0.,alpha),out=v)
    for i in range(15,151):
        ex=M_X-i
        if i%10==0:tile(ex,-4.16,.24,4.92);tile(ex,4.16,.24,4.92)
        elif i%5==0:tile(ex,-4.68,.18,3.87);tile(ex,4.68,.18,3.87)
        else:tile(ex,-5.28,.118,2.63);tile(ex,5.28,.118,2.63)
        if i%20==0:
          chars=str(i);w=.325;h=.385
          for j,k in enumerate(chars):
            for p,line in enumerate(PIX[int(k)]):
              for q,c in enumerate(line):
                if c=="1":tile(ex+(j-(len(chars)-1)/2.)*6.*w+(q-2.)*w,(3.-p)*h,w*1.05,h*1.06)
    return np.clip(m,0.,1.)

def material_set(out):
    rng=np.random.default_rng(458119)
    a1=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(a1,a1)
    a=lattice(rng,23);b=lattice(rng,109);c=lattice(rng,347);d=lattice(rng,19)
    g=np.sin(math.tau*(55.*V+.69*a+.92*d))+.35*np.sin(math.tau*(111.*V+.54*a+1.25*b))
    p=np.maximum(0.,-np.sin(math.tau*(97.*V+.71*d+.89*a)))**14
    B=scale_mask(U,V);M={}
    for n,col,r,f,h in (
       (F_BEAM,(.137,.244,.216),.601,.058*a+.037*c,.0053*b+.0033*c),
       (F_WOOD,(.280,.122,.057),.567,.131*g-.098*p+.102*a,.0071*g-.016*p+.004*c),
       (F_DARK,(.106,.197,.171),.593,.067*a+.049*b+.043*c,.0043*b+.0038*c)):
        C=np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None]
        if n==F_BEAM:
            C=C*(1.-B[...,None])+np.asarray([.754,.606,.328],np.float32)[None,None,:]*B[...,None];h=h-.0039*B
        M[n]=material(out,n,C,r+.041*a+.025*b,h,150.)
    M[F_BRASS]=solid(F_BRASS,(.454,.232,.099),.455,.64)
    M[F_SOFT]=solid(F_SOFT,(.093,.058,.039),.745)
    M[F_BONE]=solid(F_BONE,(.629,.465,.270),.687)
    M[F_INDEX]=solid(F_INDEX,(.595,.325,.148),.478,.57)
    M[F_MARK]=solid(F_MARK,(.089,.095,.095),.662,.084)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Quiet Edge authored physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:
        f.material_index=0;f.use_smooth=n in (CAP,BOLT,PAD,HEAD,NOSE,MARK)
    q.update();o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o);return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Start in main repository")
    return Path.cwd()/"assets"/"Studio"/ASSET/r


def shift(x=0.,y=0.,z=0.):
    return Matrix.Translation((x*.001,y*.001,z*.001))

def build(out):
    P=parts();out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    M=material_set(out)
    for n,d in P.items():
        o=mesh(n,d,M[OWN[n]])
        o["design intent"]="Parallel layout using a blunt graphite mark and flat edge fence."
        if n in OBS:o["guide setting movement"]="These labeled fence parts translate together along X."
        if n==IDX:o["index datum local mm"]=DATUM
        if n==BEAM:o["marking axis datum mm"]=M_X
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
        export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (F_BEAM,F_WOOD,F_DARK):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(p)*.001,Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def radial(T,x,y,z,phi,outer=False):
    c,s=math.cos(phi),math.sin(phi)
    p=[x+(12.*c if outer else 0.),y+(12.*s if outer else 0.),z]
    d=(c,s,0.) if not outer else (-c,-s,0.)
    h=cast(T,p,d,12.)
    if h is None:raise ValueError(f"Missing radial gauge core {z:.4f} / {phi:.3f}")
    return float(math.hypot(h[0]-x,h[1]-y))

def guide_dims(M):
    A,H,F,C,B,P,_,_,I,G,N,K=(M[n][1] for n in OWN)
    rail=[];arch=[];heel=[];stem=[];padgap=[];point=[]
    for x in (-12.5,-10.6,-5.5,-2.9,0.42,4.67,8.81,10.07):
      zb=cast(A,(x,0.,24.),(0.,0.,1.),8.)
      zg=cast(F,(x,0.,34.7),(0.,0.,-1.),9.)
      if zb is None or zg is None:raise ValueError("Missing slide bearing floor")
      rail.append(zb[2]-zg[2])
      for z in (29.9,32.4,35.8,39.13,41.31):
        for d in (-1.,1.):
          s=cast(F,(x,0.,z),(0.,d,0.),13.)
          h=cast(A,(x,d*15.,z),(0.,-d,0.),11.)
          if s is None or h is None:raise ValueError("Keyed rail guide is obstructed")
          arch.append(d*(s[1]-h[1]))
    for x in (-93.84,-93.73,-93.52,-93.26,-93.13):
       railhead=cast(A,(x,0.,24.),(0.,0.,1.),11.)
       seat=cast(H,(x,0.,34.),(0.,0.,-1.),9.)
       if railhead is None or seat is None:raise ValueError("Heel lacks actual axial socket")
       heel.append(railhead[2]-seat[2])
    for a in np.linspace(0,math.tau,12,endpoint=False):
      for z in (46.54,47.0,48.75,50.21,51.52,52.85,53.15,53.79):
        stem.append(radial(C,TX,0.,z,a)-radial(B,TX,0.,z,a,True))
      for z in (42.753,43.24,44.29,45.12):
        padgap.append(radial(C,TX,0.,z,a)-max(r for _,r in ((42.143,3.648),(42.43,3.642))))
      for z in (17.41,19.42,21.98,24.98,27.74,30.61,33.79,35.82,41.61,43.20):
        point.append(radial(G,M_X,0.,z,a)-radial(K,M_X,0.,z,a,True))
    if not .23<min(rail)<.38 or not .196<min(arch)<.46:
        raise ValueError(f"Fence binds or floats: bottom={min(rail)} lateral={min(arch)}")
    if not .12<min(heel)<.49 or not .17<min(stem)<.34 or min(padgap)<.221:
        raise ValueError(f"Heel, bolt, or pad geometry fails: {min(heel),min(stem),min(padgap)}")
    if min(point)<.113 or max(point)>.224:
        raise ValueError(f"Graphite carrier closed, too tight or too loose {min(point),max(point)}")
    front=[]
    for names,y in zip(SKIDS,(-18.65,18.65)):
       for z in (7.33,9.91,13.6,17.2,23.8):
          h=cast(M[names][1],(24.,y,z),(-1.,0.,0.),19.)
          if h is None:raise ValueError("Missing planar fence ledge")
          front.append(h[0])
    ix=M[IDX][0][:,0].max()
    if max(abs(f-DATUM) for f in front)>.003 or abs(ix-DATUM)>.003:raise ValueError("Index and edge fence datum disagree")
    if abs(np.min(M[MARK][0][:,2])-MARKZ)>.003:raise ValueError("Graphite datum height lost")
    return {"guide_floor_mm":min(rail),"guide_lateral_mm":min(arch),"heel_seat_mm":min(heel),
       "bolt_bore_mm":min(stem),"released_shoe_moat_mm":min(padgap),"graphite_bore_mm":min(point),
       "reference_witnesses":len(front),"stored_offset_mm":M_X-ix,"demonstrated_offset_mm":M_X-FX-ix}

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Editable parent or child mesh inventory changed")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    Q=np.concatenate([v[0] for v in M.values()]);bounds=np.ptp(Q,axis=0)
    if not 171.1<bounds[0]<171.8 or not 60.9<bounds[1]<61.5 or not 59.4<bounds[2]<59.8:
        raise ValueError(f"Marking tool size mismatch {bounds}")
    print("H458 actual "+fmt+" "+json.dumps(dict(guide_dims(M),mm=list(bounds),parts=len(M))))

def board():
    xleft=FX+DATUM+.028
    W=104.56;center=xleft+W*.5;h=177.6
    S=solid("Photo only warm barely-oiled ash test board",(.456,.315,.179),.698)
    B=solid("Photo only dark graphite parallel demonstration stripe",(.119,.109,.093),.818,.045)
    R=solid("Photo only subtle warm gray end grain",(.353,.240,.134),.746)
    Z=((.025,.987),(.43,.996),(.719,1.),(7.97,1.),(8.538,.997),(8.803,.991))
    mesh("Photo only ash test board with straight registering edge",
          loft([place_rr(W*k,h*k,4.13*k,z,center,-3.0) for z,k in Z]),S)
    def stripe(x,y0,y1,w,wig,j=0):
        a=np.linspace(y0,y1,81)
        b=x+wig*np.sin(a*.57+j*.388)+.3*wig*np.cos(a*.243-j*.12)
        h=w*(.75+.25*np.sin(a*.88+j))
        D=Stitch()
        A=np.c_[b-h,a,np.full(len(a),8.807)];C=np.c_[b+h,a,np.full(len(a),8.807)]
        U=A+[0.,0.,.015];V=C+[0.,0.,.015]
        for k in range(len(a)-1):
            m=k+1
            for P,Q in ((A,C),(U,V),(A,U),(C,V)):
                D.face(P[k],P[m],Q[m]);D.face(P[k],Q[m],Q[k])
        for k in (0,len(a)-1):
            D.face(A[k],C[k],V[k]);D.face(A[k],V[k],U[k])
        return D.data()
    mesh("Photo only true parallel graphite line 30mm from edge",stripe(M_X,-68.4,.02,.254,.043),B)
    for j in range(9):
        X=xleft+8.3+j*9.3+.22*math.sin(j)
        if abs(X-M_X)<2.3:continue
        mesh(f"Photo only ash surface grain note {j:02}",stripe(X,-83.1,74.8,.091,.22,j),R)

VIEWS={
 "hero":((.108,-.306,.210),(-.013,0.,.025),.253),
 "reverse":((-.178,.294,.187),(-.009,.001,.026),.254),
 "use":((.236,-.373,.410),(.027,-.010,.027),.392),
 "adjust":((.129,-.141,.130),(.013,-.004,.044),.139)
}

def stage_geometry(s,view):
    if view=="use":
        board()
        for n in OBS:
            o=s.objects[n];o.matrix_world=shift(FX,0.,LOCK if n in (BOLT,PAD) else 0.)@o.matrix_world
    elif view=="adjust":
        for n in OBS:
            o=s.objects[n];o.matrix_world=shift(2.73,0.,UP if n in (BOLT,PAD) else 0.)@o.matrix_world
    else:
        for n in OWN:
            o=s.objects[n];o.matrix_world=shift(0.,0.,-1.505)@o.matrix_world

def lights(s):
    a=(
       ((-.239,-.214,.338),9.7,.205,.159,(1.,.881,.754),(-.017,-.001,.025)),
       ((.181,-.118,.132),3.1,.108,.105,(.892,.944,1.),(.035,-.002,.018)),
       ((.151,.192,.277),5.87,.147,.201,(1.,.902,.790),(.004,.001,.028)))
    for o,(p,w,r,h,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],a):
       o.location=p;o.data.energy=w;o.data.size=r;o.data.size_y=h;o.data.color=c;orient(o,q)
    back=s.world.node_tree.nodes["Background"].inputs;back["Color"].default_value=(.111,.124,.120,1.);back["Strength"].default_value=.408
    s.view_settings.exposure=-.246
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.218,.228,.161,1.)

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
