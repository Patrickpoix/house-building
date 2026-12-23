"""H483 / Dawn Capsule, original single-stem florist travel vial.
An amber-transparent closed-bottom vial, removable soft snap cap with real stem bore, soft foot, and wristless lift tab.
Category context: https://www.oasisfloralproducts.com/products/oasis-water-tubes
The stem and illustrative inert optical fill are photos only. No watertightness, freshness, growth, glass impact or holding claim.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|open|fit|travel [width] [samples]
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

ASSET="H483"
VIAL="01 Closed bottom translucent flower tube with real rim"
CAP="02 Removable sage snap cap with true compliant bore"
BOOT="03 Cordial coral sleeve heel stand"
TAB="04 Terracotta webbing cap lift loop"
AMBER="Subtle warm amber transmitted vial walls"
LAUREL="Oil sage matte cap with fine tactile stipple"
CORAL="Cordovan coral muted soft sleeve"
TWILL="Warm saddle twill grip loop"
OWN={VIAL:AMBER,CAP:LAUREL,BOOT:CORAL,TAB:TWILL}
UP=np.asarray([0.,0.,1.])
A=np.arange(144)*math.tau/144.
C,S=np.cos(A),np.sin(A)

OUT=((1.44,7.05,5.49,2.07),(1.58,8.28,6.58,2.16),(2.00,9.56,7.75,2.21),(2.76,10.80,8.91,2.22),
     (4.17,11.40,9.49,2.28),(6.34,11.72,9.72,2.29),(9.21,12.12,10.04,2.29),(16.84,12.72,10.55,2.31),
     (33.16,13.20,10.90,2.31),(45.71,13.06,10.88,2.32),(55.21,12.81,10.81,2.29),
     (60.17,12.50,10.72,2.25),(63.30,11.76,10.59,2.15),(64.95,11.18,10.57,2.073),
     (66.64,10.77,10.55,2.025),(67.92,10.72,10.56,2.007),(69.66,10.74,10.60,2.002),
     (70.72,11.58,11.52,2.),(71.76,11.83,11.78,2.),(72.72,11.62,11.59,2.),(73.22,11.28,11.27,2.))
INS=((73.22,9.27,9.26,2.),(72.83,9.02,9.00,2.),(71.21,8.88,8.86,2.),(68.66,8.86,8.84,2.),
     (65.58,9.40,8.94,2.069),(63.52,10.08,8.98,2.16),(60.02,10.88,9.17,2.244),
     (54.59,11.22,9.21,2.29),(42.98,11.43,9.29,2.31),(32.61,11.57,9.33,2.30),
     (19.56,11.27,9.01,2.31),(11.63,10.66,8.70,2.29),(7.96,10.19,8.29,2.28),
     (5.36,9.53,7.82,2.26),(4.32,8.63,6.88,2.22),(3.98,6.81,5.36,2.14),(3.95,5.15,4.10,2.08))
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
    W=.5+np.stack(((K[:,:,0]+.18*K[:,:,2])/93.,(K[:,:,1]-.29*K[:,:,2])/75.),axis=-1)
    return p,f,W.reshape(-1,2)

def section(z,x,y=None,n=2.,cx=0.,cy=0.):
    if y is None:y=x
    q=2./n
    return np.c_[cx+x*np.sign(C)*abs(C)**q,cy+y*np.sign(S)*abs(S)**q,np.full(len(A),z)]

def curve(table,step=.487):
    P=np.asarray(table,float);sign=np.sign(P[-1,0]-P[0,0])
    H=abs(np.diff(P[:,0]));Q=P[:,1:];V=np.diff(Q,axis=0)/H[:,None];D=np.zeros_like(Q)
    D[0]=V[0];D[-1]=V[-1]
    for i in range(1,len(P)-1):
        L=(V[i-1]*V[i])>0.
        a=2.*H[i]+H[i-1];b=H[i]+2.*H[i-1]
        D[i,L]=(a+b)/(a/V[i-1,L]+b/V[i,L])
    R=[]
    for i,h in enumerate(H):
        for u in np.linspace(0.,1.,int(math.ceil(h/step))+1,endpoint=False):
            u2=u*u;u3=u*u2
            R.append(np.r_[P[i,0]+u*h*sign,Q[i]*(2*u3-3*u2+1)+h*D[i]*(u3-2*u2+u)+
                Q[i+1]*(-2*u3+3*u2)+h*D[i+1]*(u3-u2)])
    return np.r_[R,[P[-1]]]

def vial():
    Q=np.r_[curve(OUT),curve(INS)]
    return uv(loft([section(z,x,y,n) for z,x,y,n in Q]))

def cap(sd=0.):
    E=((64.97,11.63,11.26),(65.33,12.51,12.07),(66.21,13.18,12.73),(68.60,13.55,13.112),(71.23,13.57,13.122),
       (73.31,13.23,12.86),(74.87,12.76,12.37),(75.71,11.93,11.57),(76.02,10.38,10.16),
       (76.04,8.36,8.16),(76.04,5.11,5.01),(75.81,3.82,3.78),(75.61,2.758,2.744))
    # Native resting geometry is a soft free sleeve; the photo pose expands the tiny stem lip only.
    I=((75.61,2.758),(75.40,2.242),(75.12,1.828),(74.78,1.659),(74.45,1.647),
       (74.04,1.692),(73.70,2.038),(73.35,2.637),(73.318,4.19),(73.327,9.39),
       (73.329,11.97),(72.65,12.023),(71.60,12.033),(70.59,11.983),
       (69.63,11.49),(68.97,10.988),(67.60,10.966),(66.91,11.063),(65.44,11.396),(64.97,11.455))
    Q=[section(z,x,y) for z,x,y in E]
    for z,r in I[1:]:
        # Smooth, visibly small deformation localized to the modeled synthetic stem.
        q=sd*max(0.,1.-((r-1.647)/.942)**2)
        Q.append(section(z,r+q,r+q))
    return uv(loft(Q,True))

def boot():
    E=((.51,8.42,6.88,2.14),(.56,10.45,8.57,2.23),(.76,11.37,9.57,2.24),
         (1.33,11.84,10.13,2.27),(3.90,12.27,10.44,2.30),(5.86,12.59,10.65,2.30),
         (8.72,12.97,10.97,2.33),(10.31,13.07,11.06,2.33),(10.79,12.86,10.89,2.32),
         (10.78,12.53,10.40,2.31),(10.27,12.52,10.39,2.30),(8.21,12.27,10.19,2.30),
         (6.12,11.983,9.986,2.28),(4.05,11.690,9.787,2.28),(2.58,11.031,9.123,2.23),
         (1.87,9.63,7.81,2.22),(1.36,7.31,5.76,2.10))
    return uv(loft([section(z,x,y,n) for z,x,y,n in E]))

def smooth(points,times=12):
    P=np.asarray(points);Q=[]
    for a,b,c,d in zip(np.r_[P[:1],P[:-2]],P[:-1],P[1:],np.r_[P[2:],P[-1:]]):
        t=np.linspace(0.,1.,times,endpoint=False)[:,None]
        Q.extend(.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
    return np.r_[Q,[P[-1]]]

def ribbon(Q,th,edge,axis):
    Q=np.asarray(Q);Z=np.asarray(axis);T=np.gradient(Q,axis=0)
    N=np.cross(T,Z);N/=np.linalg.norm(N,axis=1,keepdims=True)
    t=np.arange(48)*math.tau/48.
    R=Q[:,None,:]+th*np.cos(t)[None,:,None]*N[:,None,:]+edge*np.sin(t)[None,:,None]*Z[None,None,:]
    return uv(loft(R))

def tab():
    Q=[]
    for t in np.linspace(0.,math.tau,148,endpoint=False):
        x=16.83+4.57*math.cos(t)+.71*math.cos(t)**2
        y=4.02*math.sin(t)*(1.+.14*math.cos(t))
        Q.append((x,y,70.33+.392*math.cos(t)+.174*math.sin(t)))
    Q=np.asarray(Q);T=np.roll(Q,-1,axis=0)-np.roll(Q,1,axis=0)
    N=np.cross(T,(0.,0.,1.));N/=np.linalg.norm(N,axis=1,keepdims=True)
    t=np.arange(48)*math.tau/48.
    R=Q[:,None,:]+.842*np.cos(t)[None,:,None]*N[:,None,:]+1.711*np.sin(t)[None,:,None]*UP[None,None,:]
    return uv(loft(R,True))

def parts():
    return {VIAL:vial(),CAP:cap(),BOOT:boot(),TAB:tab()}

def clear(n,c,tr,ior,r):
    m=solid(n,c,r);q=m.node_tree.nodes["Principled BSDF"].inputs
    q["Transmission Weight"].default_value=tr;q["IOR"].default_value=ior
    return m

def material_set(out):
    rng=np.random.default_rng(483491);u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u);a=lattice(rng,16);b=lattice(rng,97);c=lattice(rng,292);d=lattice(rng,646)
    t=np.cos(math.tau*(188.*U+.58*a))*np.cos(math.tau*(157.*V+.26*b))
    M={}
    for n,col,r,f,h in (
       (LAUREL,(.245,.349,.185),.653,.051*a+.041*b+.052*c,.0101*c+.0103*d),
       (TWILL,(.415,.186,.085),.691,.085*t+.042*a+.061*b+.053*c,.0116*t+.0106*c+.0091*d)):
        M[n]=material(out,n,np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None],r+.032*a+.031*c,h,491.)
    M[AMBER]=clear(AMBER,(.848,.681,.470),.961,1.455,.111)
    M[CORAL]=solid(CORAL,(.431,.195,.127),.629,.017)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Dawn Capsule original finish UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Single stem floral travel vial, dry archive; photo only synthetic stem and illustrative fill."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (LAUREL,TWILL):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    if m==AMBER:
        n=next((p for p in mats[0].node_tree.nodes if p.type=="BSDF_PRINCIPLED"),None)
        if not n or n.inputs["Transmission Weight"].default_value<.94:raise ValueError("True transmitted vial changed")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=0 if o.name in (CAP,TAB) else 2
    if len(b.verts)-len(b.edges)+len(b.faces)!=g:raise ValueError("A repaired seam or real fastener cavity was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def mechanics(M):
    def hit(n,p,d,l):return cast(M[n][1],p,d,l)
    fit=[];lip=[];lock=[];port=[];tube=[]
    for t in np.linspace(.034,math.tau+.034,46,endpoint=False):
        d=np.asarray([math.cos(t),math.sin(t),0.])
        for z,B,A0,arr in ((71.706,CAP,VIAL,fit),(68.344,CAP,VIAL,fit),(5.214,BOOT,VIAL,fit)):
            p=np.asarray([0.,0.,z])
            s=hit(A0,p+14.2*d,-d,8.1);u=hit(B,p,d,15.2)
            if s is None or u is None:raise ValueError("An actual cap receiver or heel sleeve has disappeared")
            arr.append(float((u-s)@d))
        p=np.asarray([0.,0.,71.725])
        a=hit(VIAL,p+15.2*d,-d,7.7);b=hit(CAP,np.asarray([0.,0.,67.903]),d,13.)
        if a is None or b is None or not .743<(a-b)@d<.887:
            raise ValueError("The rim cannot be geometrically retained by its real soft cap land")
        lock.append(float((a-b)@d))
        for r in (0.,.78,1.467):
            q=np.asarray([0.,0.,80.35])+r*d
            if hit(CAP,q,-UP,10.) is not None:raise ValueError("The cap has no real free stem aperture")
            a=hit(VIAL,q,-UP,80.)
            if a is None or abs(a[2]-3.95)>.005:raise ValueError("Actual vial chamber is not deep and blind-bottomed")
            port.append(float(a[2]))
        p=np.asarray([0.,0.,74.455])
        K=hit(CAP,p,d,3.15)
        if K is None or not 1.642<np.linalg.norm(K[:2])<1.665:
            raise ValueError("The actual soft stem lip no longer defines its support profile")
        lip.append(float(np.linalg.norm(K[:2])))
    for z in np.linspace(10.06,59.94,16):
        for t in np.linspace(.047,math.tau+.047,28,endpoint=False):
            d=np.asarray([math.cos(t),math.sin(t),0.]);p=np.array([0.,0.,z])
            a=hit(VIAL,p,d,17.);b=hit(VIAL,p+17.6*d,-d,9.4)
            if a is None or b is None or not 1.21<(b-a)@d<1.92:
                raise ValueError("True transparent chamber wall is no longer a regular closed solid")
            tube.append(float((b-a)@d))
    if not .169<min(fit)<max(fit)<.45:
        raise ValueError(f"As-authored removable cap/heel clearances changed: {min(fit),max(fit)}")
    return dict(through_cap_to_blind_vial_rays=len(port),continuous_vial_wall_checks=len(tube),
      actual_vial_wall_mm=[min(tube),max(tube)],actual_soft_cap_free_bore_radial_mm=[min(lip),max(lip)],
      separate_cap_and_heel_fit_rays=len(fit),cap_heel_clearance_mm=[min(fit),max(fit)],
      real_captive_rim_overlap_mm=[min(lock),max(lock)],seal_pressure_and_freshness_simulated=False)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Expected four independent editable traveler parts")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 35.7<E[0]<36.6 or not 26.19<E[1]<26.31 or not 75.5<E[2]<75.56:
        raise ValueError(f"Original single-stem traveler envelope changed: {E}")
    print("H483 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def shifted(d,t):
    p,f,u=d;return p+np.asarray(t),f,u

def stem_xy(z):
    q=max(0.,(z-80.10)/61.47);return .13*q+8.32*q*q,-3.92*q*q+.91*math.sin(math.pi*q)
def stem(end):
    Q=[]
    for z in np.linspace(25.38,end,164):
        a,b=stem_xy(z);r=1.935-.581*np.clip((z-88.)/58.,0.,1.)
        Q.append(section(z,r,r*.997,2.,a,b))
    return uv(loft(Q))

def petal(x,y,z,a,length,width,h):
    E=np.asarray([math.cos(a),math.sin(a),0.]);S0=np.asarray([-E[1],E[0],0.])
    t=np.linspace(.012,.994,41);q=np.arange(24)*math.tau/24.
    P=np.asarray([x,y,z])+t[:,None]*length*E+((2.10*np.sin(math.pi*t)+h*t*t)[:,None])*UP
    W=width*np.sin(math.pi*t)**.732
    Q=P[:,None,:]+W[:,None,None]*np.cos(q)[None,:,None]*S0[None,None,:]+(
       (.21+.426*np.sin(math.pi*t))[:,None]*np.sin(q)[None,:]+.17*W[:,None]*np.cos(q)[None,:]**2)[:,:,None]*UP
    return uv(loft(Q))

def water():
    a=curve(INS)[::-1];Q=[]
    for z in np.linspace(4.18,46.30,112):
        x,y,n=(float(np.interp(z,a[:,0],a[:,j])) for j in (1,2,3))
        Q.append(section(z,x-.10,y-.10,n))
    x,y,n=(float(np.interp(46.30,a[:,0],a[:,j])) for j in (1,2,3))
    Q.extend([section(46.50,.924*x,.929*y,n),section(46.37,.844*x,.851*y,n),
      section(46.28,5.48,5.24),section(46.29,2.051,2.047),section(45.43,1.993,1.991),
      section(25.24,1.993,1.991),section(25.13,1.778,1.77)])
    return uv(loft(Q))

def travel_prop():
    D={"Artificial full decorative stem":(stem(144.17),"stem"),"Illustrative clear inert insert":(water(),"water")}
    x,y=stem_xy(143.61)
    for i in range(11):
        t=(i+.24)*math.tau/11.
        Q=petal(x,y,143.91,t,14.17+2.47*math.sin(1.79*i),4.58+.81*math.cos(i*1.971),4.45*math.sin(1.73*i))
        D[f"Decorative peach flower petal {i+1:02d}"]=(Q,"petal")
    Q=[section(z,r,r,2.,x,y) for z,r in ((143.46,2.84),(144.23,4.17),(145.01,4.41),(145.93,2.84),(146.19,1.55))]
    D["Decorative flower center"]=(uv(loft(Q)),"core")
    for i,(z,t,l) in enumerate(((103.41,2.06,19.3),(115.11,4.53,21.8),(125.74,1.18,14.9))):
        x,y=stem_xy(z)
        D[f"Artificial leaf {i+1:02d}"]=(petal(x,y,z,t,l,4.17,5.14),"stem")
    return D

def stage_data(v,P):
    D={n:(q,OWN[n]) for n,q in P.items()}
    if v=="open":
        for n in (CAP,TAB):D[n]=(shifted(P[n],(28.7,3.2,7.1)),OWN[n])
    if v in ("fit","travel"):
        D[CAP]=(cap(.336),LAUREL)
        if v=="fit":D["Artificial stem fitting example"]=(stem(98.44),"stem")
        else:D.update(travel_prop())
    return D

VIEWS={
   "hero":((.112,-.248,.184),(.003,0.,.038),.119,6,5),
   "open":((.153,-.262,.228),(.015,0.,.043),.143,5,4),
   "fit":((.111,-.218,.173),(.008,0.,.070),.071,4,5),
   "travel":((.161,-.297,.242),(.005,0.,.072),.191,6,5)
}
def stage(s,v):
    if v=="hero":return
    M={m:s.objects[n].data.materials[0] for n,m in OWN.items()}
    if v in ("fit","travel"):M["stem"]=solid("Photo only dark olive synthetic stem",(.145,.244,.087),.699)
    if v=="travel":
        M["water"]=clear("Photo only illustrative clear optical fill",(.879,.919,.915),.981,1.323,.106)
        M["petal"]=solid("Photo only peach toned decorative petals",(.579,.252,.179),.622)
        M["core"]=solid("Photo only golden decorative center",(.547,.329,.104),.688)
    for n in OWN:s.objects[n].hide_render=True
    for n,(d,k) in stage_data(v,parts()).items():mesh("Photo only "+v+" "+n,d,M[k])

def lights(s,v):
    L=(
      ((-.395,-.364,.392),29.7,.304,.415,(1.,.897,.748),(-.029,-.012,.027)),
      ((.431,-.145,.332),11.6,.239,.315,(.907,.945,1.),(.018,-.003,.026)),
      ((.247,.379,.514),26.4,.245,.414,(1.,.904,.769),(-.02,.017,.034)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.126,.136,.122,1.);B["Strength"].default_value=.292
    s.view_settings.exposure=-.276
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.192,.195,.176,1.)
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
