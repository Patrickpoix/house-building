"""H488 / Harbor Level, original pocket spirit level with two perpendicular true optical vials.
Soft olive housing, brushed tobacco bronze datums and a real negative air pocket in each colored insert.
Category appearance: https://www.stabila.com/en/products/details/pocket-pro-magnetic-spirit-level.html
Geometric visualization only; no real precision, calibration, magnet, certification or load claims.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|vial|plumb|tilt [width] [samples]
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

ASSET="H488"
CASE="01 Continuous double window handheld housing"
RAILS=("02 Forward flat bronze bearing rail","03 Rear flat bronze bearing rail","04 Flat orthogonal right datum")
HX=("05 Long true clear sealed wall","06 Long amber green liquid with real air cavity","07 Long left closure","08 Long right closure")
VZ=("09 Upright true clear sealed wall","10 Upright amber green liquid with real air cavity","11 Upright lower closure","12 Upright upper closure")
BANDS=("13 Long comparison mark left","14 Long comparison mark right","15 Upright comparison mark left","16 Upright comparison mark right")
HOLD=("17 Long left annular vial cradle","18 Long right annular vial cradle","19 Upright lower annular vial cradle","20 Upright upper annular vial cradle")
BODY="Warm olive textured aluminium like housing"
BRASS="Muted brushed tobacco bronze datum"
OPT="Near clear thick optical body"
FLUID="Amber lime non emissive optical demonstration material"
CAP="Ceramic warm oat captive closures"
INK="Soft charcoal reading bands"
OWN={CASE:BODY,**dict.fromkeys(RAILS,BRASS),
     **dict(zip(HX,(OPT,FLUID,CAP,CAP))),**dict(zip(VZ,(OPT,FLUID,CAP,CAP))),**dict.fromkeys(BANDS,INK),**dict.fromkeys(HOLD,CAP)}
H=np.asarray([-22.76,0.,25.12])
V=np.asarray([37.56,0.,24.17])
HL=20.76
VL=13.08
A=np.arange(112)*math.tau/112.
UP=np.array([0.,0.,1.])
Y=np.asarray([0.,1.,0.])
X=np.asarray([1.,0.,0.])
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
    p,f,u=d;C=p[np.asarray(f)]
    W=.5+np.stack(((C[:,:,0]+.111*C[:,:,1])/152.,(C[:,:,2]+.31*C[:,:,1]-20.)/61.),axis=-1)
    return p,f,W.reshape(-1,2)

def line(a,b,n):
    t=np.arange(n)/float(n)
    return np.asarray(a)+t[:,None]*(np.asarray(b)-np.asarray(a))

def polygon(half,bevel):
    h=63.11-bevel;l=4.2+bevel;u=43.20-bevel;r=7.45-.44*bevel;c=9.11
    if half==0:
        a=np.linspace(-math.pi/2.,-math.pi,27,endpoint=False);b=np.linspace(-math.pi,-3.*math.pi/2.,27,endpoint=False)
        q=np.r_[line((c,l),(-h+r,l),44),np.c_[-h+r+r*np.cos(a),l+r+r*np.sin(a)],line((-h,l+r),(-h,u-r),35),
          np.c_[-h+r+r*np.cos(b),u-r+r*np.sin(b)],line((-h+r,u),(c,u),44),line((c,u),(c,l),35)]
    else:
        a=np.linspace(-math.pi/2.,0.,27,endpoint=False);b=np.linspace(0.,math.pi/2.,27,endpoint=False)
        q=np.r_[line((c,l),(h-r,l),44),np.c_[h-r+r*np.cos(a),l+r+r*np.sin(a)],line((h,l+r),(h,u-r),35),
          np.c_[h-r+r*np.cos(b),u-r+r*np.sin(b)],line((h-r,u),(c,u),44),line((c,u),(c,l),35)]
    return q

def window(P,center,w,h,r):
    D=P-center;v=D/np.linalg.norm(D,axis=1,keepdims=True)
    lo=np.zeros(len(P));hi=np.full(len(P),math.hypot(w,h)+2.)
    for i in range(44):
        b=(lo+hi)*.5;q=np.maximum(abs(v*b[:,None])-[w-r,h-r],0.)
        inside=np.linalg.norm(q,axis=1)<=r
        lo=np.where(inside,b,lo);hi=np.where(inside,hi,b)
    return center+lo[:,None]*v

def plane(P,y):return np.c_[P[:,0],np.full(len(P),y),P[:,1]]

def frame():
    B0=Stitch()
    zzt=((-10.7,1.21),(-10.27,.455),(-9.61,0.),(9.61,0.),(10.27,.455),(10.7,1.21))
    for i,(g,w,h,r) in enumerate(((H,23.918,6.61,5.11),(V,6.66,16.55,4.891))):
        O=[polygon(i,b) for y,b in zzt];L=[plane(p,y) for p,(y,b) in zip(O,zzt)]
        for P,Q in zip(L[:-1],L[1:]):
            for j in range(len(P)-35):
                k=j+1;B0.face(P[j],P[k],Q[k]);B0.face(P[j],Q[k],Q[j])
        Q=[]
        for j,(y,b) in enumerate(((-10.70,.77),(-9.90,0.),(9.90,0.),(10.70,.77))):
            a=O[0 if j<=1 else -1]
            Q.append(plane(window(a,g[[0,2]],w+b,h+b,r+.44*b),y))
        for a,b in zip(Q[:-1],Q[1:]):B0.join(a,b)
        B0.join(L[0],Q[0]);B0.join(L[-1],Q[-1])
    return uv(B0.data())

def rounded(w,h,r,z,x=0.,y=0.):
    Q=[]
    for i,(a,b) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=i*math.pi/2.+np.linspace(0.,math.pi/2.,22)
        Q.extend(np.c_[x+a*(w-r)+r*np.cos(t),y+b*(h-r)+r*np.sin(t),np.full(len(t),z)])
    return np.asarray(Q)

def rails(i):
    if i<2:
        c=(-6.45,6.45)[i]
        R=((1.33,55.34,2.43,1.72),(1.39,57.78,2.76,1.89),(1.69,59.15,2.97,2.02),
           (2.74,60.16,3.15,2.07),(4.53,59.92,2.97,1.93))
        return uv(loft([rounded(a,b,r,z,0.,c) for z,a,b,r in R]))
    R=((62.89,7.37,15.16,2.88),(63.31,8.01,16.04,3.35),(64.22,8.31,16.62,3.51),
        (65.03,8.13,16.48,3.25),(65.11,7.68,16.03,3.08))
    return uv(loft([rounded(a,b,r,z,0.,23.74)[:,[2,0,1]] for z,a,b,r in R]))

def local(R,c,k):
    return R+c if k==0 else R[:,[2,1,0]]*[-1.,1.,1.]+c

def v_ring(z,r):return np.c_[np.full(len(A),z),r*np.cos(A),r*np.sin(A)]

def glass(c,L,k):
    P=((-L,4.69),(-L+.43,5.11),(-L+1.21,5.37),(-L+2.88,5.47),(-L*.51,5.46),
       (0.,5.49),(L*.51,5.46),(L-2.88,5.47),(L-1.21,5.37),(L-.43,5.11),(L,4.69),
       (L,4.28),(L-.65,4.24),(L-2.32,4.31),(L*.46,4.49),(0.,4.57),
       (-L*.46,4.49),(-L+2.32,4.31),(-L+.65,4.24),(-L,4.28))
    return uv(loft([local(v_ring(z,r),c,k) for z,r in P],True))

def c_cap(c,L,k,s):
    P=((L-1.35,3.95),(L-.98,4.065),(L-.38,4.115),(L-.07,4.172),(L+.14,4.20),
       (L+.51,4.02),(L+.64,3.73))
    return uv(loft([local(v_ring(z*s,r),c,k) for z,r in P]))

def band(c,L,k,s):
    o=(5.32 if k==0 else 4.42)*s
    P=((o-.172,5.473),(o-.19,5.496),(o-.134,5.519),(o+.137,5.518),
       (o+.196,5.495),(o+.169,5.469))
    return uv(loft([local(v_ring(z,r),c,k) for z,r in P],True))

def void_center(x,q):return np.asarray([x,2.70*math.sin(q),2.70*math.cos(q)])

def liquid(c,L,k,x=0.,q=0.):
    # Positive optical fill and a truly negative oriented contained cavity.
    P=((-L+1.57,3.74),(-L+2.39,4.09),(-L*.54,4.24),(0.,4.33),
       (L*.54,4.24),(L-2.39,4.09),(L-1.57,3.74))
    a,f,z=uv(loft([local(v_ring(u,r),c,k) for u,r in P]))
    Rs=[];K=void_center(x,q);T=np.linspace(.025,math.pi-.025,57);s0=4.48 if k==0 else 3.43
    for t in T:
        y=1.81*np.cos(A)*math.sin(t);z0=1.257*np.sin(A)*math.sin(t)
        b=np.c_[np.full(len(A),s0*math.cos(t)),y*math.cos(q)+z0*math.sin(q),-y*math.sin(q)+z0*math.cos(q)]+K
        Rs.append(local(b,c,k))
    p,j,w=uv(loft(Rs))
    j=np.asarray(j)[:,[0,2,1]]+len(a);W=np.asarray(w).reshape(-1,3,2)[:,[0,2,1]].reshape(-1,2)
    return np.r_[a,p],f+j.tolist(),np.r_[z,W]

def holder(c,L,k,s):
    a=L-2.21
    Q=((a-1.34,6.18),(a-.95,6.48),(a-.51,6.74),(a+1.58,6.75),(a+2.16,6.47),
       (a+2.39,6.24),(a+2.39,5.325),(a+1.97,5.463),(a-.64,5.619),(a-1.34,5.663))
    return uv(loft([local(v_ring(z*s,r),c,k) for z,r in Q],True))

def parts():
    Q={CASE:frame(),**{n:rails(i) for i,n in enumerate(RAILS)}}
    for k,(c,L,ns) in enumerate(((H,HL,HX),(V,VL,VZ))):
       Q.update(zip(ns,(glass(c,L,k),liquid(c,L,k,0. if k==0 else 6.68,0. if k==0 else math.pi),
                        c_cap(c,L,k,-1),c_cap(c,L,k,1))))
    for i,n in enumerate(BANDS):
        k=i//2;s=1 if i%2 else -1;c,L=(H,HL) if k==0 else (V,VL);Q[n]=band(c,L,k,s);Q[HOLD[i]]=holder(c,L,k,s)
    return Q

def material_set(out):
    rng=np.random.default_rng(488651);u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u);a=lattice(rng,16);b=lattice(rng,98);c=lattice(rng,263);d=lattice(rng,647)
    gr=np.cos(math.tau*(153.*V+.87*a));M={}
    for n,col,r,f,h,metal in (
       (BODY,(.232,.318,.180),.538,.051*a+.047*b+.064*c+.044*d,.0102*c+.0117*d,.255),
       (BRASS,(.530,.359,.171),.472,.038*a+.044*b+.071*gr+.035*d,.0101*gr+.0071*d,.669)):
        mat=material(out,n,np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None],r+.033*a+.045*c,h,491.)
        mat.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=metal
        M[n]=mat
    M[OPT]=solid(OPT,(.913,.945,.895),.073);M[FLUID]=solid(FLUID,(.633,.767,.229),.118)
    for name,tr,ior in ((OPT,.983,1.472),(FLUID,.958,1.322)):
        I=M[name].node_tree.nodes["Principled BSDF"].inputs
        I["Transmission Weight"].default_value=tr;I["IOR"].default_value=ior
    M[CAP]=solid(CAP,(.539,.437,.262),.584,.075)
    M[INK]=solid(INK,(.084,.102,.057),.581,.141)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Harbor Level authored finish").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Pocket level visual geometry with true liquid-void cavities; no real calibration or building compliance claim."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (BODY,BRASS):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    if m in (OPT,FLUID):
        n=next((p for p in mats[0].node_tree.nodes if p.type=="BSDF_PRINCIPLED"),None)
        if not n or n.inputs["Transmission Weight"].default_value<.939:raise ValueError("Actual optical transmission lost")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=-2 if o.name==CASE else 0 if o.name in (HX[0],VZ[0],*BANDS,*HOLD) else 4 if o.name in (HX[1],VZ[1]) else 2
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
    open_sight=[];cavities=[];datum=[];shell=[];brackets=[]
    for i,(c,L,ns,hatch) in enumerate(((H,HL,HX,0.),(V,VL,VZ,6.68))):
        q=0. if i==0 else math.pi
        w=void_center(hatch,q)
        for u in np.linspace(-7.41,7.63,19):
            for z in (-3.19,-1.56,.014,1.56,3.21):
                p=local(np.asarray([[u,-17.05,z]]),c,i)[0]
                if hit(CASE,p,Y,34.1) is not None:raise ValueError("The actual exterior window is not physically open")
                open_sight.append(1)
        for z in np.linspace(-.711,.752,9):
            for x in np.linspace(-1.62,1.64,9):
                p=local(np.asarray([w+[x,0.,z]]),c,i)[0]
                a=hit(ns[1],p,Y,3.01);b=hit(ns[1],p,-Y,3.01)
                if a is None or b is None or not 2.22<a[1]-b[1]<3.64:
                    raise ValueError("The viewable liquid insert has no real distinct internal negative air volume")
                cavities.append(float(a[1]-b[1]))
        for x in np.linspace(-.69*L,.69*L,16):
            for z in (-.91,.003,.923):
                p=local(np.asarray([[x,0.,z]]),c,i)[0]
                a=hit(ns[0],p,Y,7.);b=hit(ns[0],p+7.21*Y,-Y,4.1)
                if a is None or b is None or not .892<b[1]-a[1]<1.22:
                    raise ValueError("The true clear optical wall has been lost")
                shell.append(float(b[1]-a[1]))
        for side in (-1,1):
            n=HOLD[2*i+int(side>0)]
            for t in np.linspace(.071,math.tau+.071,25,endpoint=False):
                p=local(np.asarray([[side*(L-2.89),0.,0.]]),c,i)[0]
                d=local(np.asarray([[0.,math.cos(t),math.sin(t)]]),np.zeros(3),i)[0]
                a=hit(n,p,d,7.9);b=hit(ns[0],p+7.98*d,-d,4.4)
                if a is None or b is None or not .11<(a-b)@d<.28:
                    raise ValueError("A true independent annular cradle lost its support clearance")
                brackets.append(float((a-b)@d))
    for n,y in zip(RAILS[:2],(-6.45,6.45)):
        for x in np.linspace(-42.82,42.89,19):
            for dy in (-1.1,-.53,.002,.63,1.22):
                a=hit(n,(x,y+dy,-.041),UP,3.)
                if a is None or abs(a[2]-1.33)>.003:raise ValueError("The long flat bearing datums no longer coincide geometrically")
                datum.append(float(a[2]))
    for y in np.linspace(-5.03,5.02,11):
        for z in np.linspace(12.27,35.18,15):
            q=hit(RAILS[2],(69.19,y,z),-X,6.8)
            if q is None or abs(q[0]-65.11)>.003:raise ValueError("The orthogonal secondary datum is not a real flat native face")
            datum.append(float(q[0]))
    return dict(actual_open_viewing_window_rays=len(open_sight),negative_bubble_mesh_rays=len(cavities),
      actual_internal_air_width_mm=[min(cavities),max(cavities)],independent_vial_wall_witnesses=len(shell),
      actual_optical_wall_mm=[min(shell),max(shell)],actual_cradle_fit_witnesses=len(brackets),cradle_radial_clearance_mm=[min(brackets),max(brackets)],
      total_datum_face_witnesses=len(datum),calibration_and_measurement_performance_simulated=False)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Original double-vial level should retain each editable part")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 128.13<E[0]<128.33 or not 21.34<E[1]<21.46 or not 41.79<E[2]<41.94:
        raise ValueError(f"Original double-vial shell extent changed: {E}")
    print("H488 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def transform(d,R,p):
    v,f,u=d;return v@R.T+p,f,u

def ry(t):
    a,b=math.cos(t),math.sin(t)
    return np.asarray([[a,0.,-b],[0.,1.,0.],[b,0.,a]])

def block(x,y,z,w,h,height,r):
    P=((z,w-.48,h-.48,r-.21),(z+.57,w,h,r),(z+height-.48,w,h,r),(z+height,w-.43,h-.43,r-.20))
    return uv(loft([rounded(a,b,c,z1,x,y) for z1,a,b,c in P]))

def stage_data(v,P):
    Q={}
    for n,d in P.items():
        if v=="plumb":
            if n==VZ[1]:d=liquid(V,VL,1,0.,0.)
            if n==HX[1]:d=liquid(H,HL,0,-10.71,0.)
            R=ry(-math.pi/2)
            d=transform(d,R,np.asarray([-22.23,0.,65.19]))
        if v=="tilt":
            if n==HX[1]:d=liquid(H,HL,0,9.21,0.)
            R=ry(math.radians(7.84));d=transform(d,R,np.array([0.,0.,18.61]))
        Q[n]=(d,OWN[n])
    if v=="plumb":
        Q["Photo only simple upright masonry reference"]=(block(43.41,5.7,.029,22.26,12.11,133.5,2.42),"Plaster")
    if v=="tilt":
        R=ry(math.radians(7.84))
        b=block(0.,0.,-4.51,70.16,15.49,5.77,3.01)
        Q["Photo only tabletop demonstration inclined wood piece"]=(transform(b,R,np.asarray([0.,0.,18.61])),"Wood")
    return Q

VIEWS={
    "hero":((.18,-.354,.133),(.001,.000,.021),.166,4,5),
    "vial":((.021,-.261,.082),(-.019,.000,.025),.095,3,4),
    "plumb":((.176,-.319,.218),(.022,.011,.060),.202,5,4),
    "tilt":((.179,-.332,.142),(.002,.000,.040),.185,4,5)
}
def stage(s,v):
    if v not in ("plumb","tilt"):return
    M={m:s.objects[n].data.materials[0] for n,m in OWN.items()}
    if v=="plumb":M["Plaster"]=solid("Photo only chalk taupe vertical reference",(.472,.407,.320),.807)
    if v=="tilt":M["Wood"]=solid("Photo only muted oak angled witness",(.362,.243,.118),.772)
    for n in OWN:s.objects[n].hide_render=True
    for n,(d,k) in stage_data(v,parts()).items():mesh("Photo only "+v+" "+n,d,M[k])

def lights(s,v):
    L=(
      ((-.395,-.364,.392),48.8,.304,.415,(1.,.897,.748),(-.029,-.012,.027)),
      ((.431,-.145,.332),24.6,.239,.315,(.907,.945,1.),(.018,-.003,.026)),
      ((.037,.293,.330),72.6,.313,.409,(.965,.966,.832),(-.010,.002,.029)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.126,.136,.122,1.);B["Strength"].default_value=.292
    s.view_settings.exposure=-.276
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.199,.212,.179,1.)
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
