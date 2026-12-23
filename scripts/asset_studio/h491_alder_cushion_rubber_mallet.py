"""H491 / Alder Cushion, original household rubber mallet for furniture-layout photography.
Smooth replaceable mellow-cream cups, terracotta keeper seams, round charcoal carrier and gently offset white-ash handle.
Type context only: https://www.stanleytools.com/en-us/product/stht56145/16-oz-white-rubber-mallet
https://www.halder.com/eng/PM/Hand-Tools/Soft-Face-Mallets/SIMPLEX-soft-face-mallets-aluminium-housing
Display and actual relaxed geometric fit only; no material, impact, suitability, installation, or manufacturing claims.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|faces|fit|bench [width] [samples]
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

ASSET="H491"
CX=-85.27
Z0=34.37
A=np.arange(240)*math.tau/240.
UYZ=np.c_[np.cos(A),np.sin(A)]
UP=np.asarray([0.,0.,1.])
XAX=np.asarray([1.,0.,0.])
YAX=np.asarray([0.,1.,0.])
EY=7.08
EZ=9.18
XA=CX-22.12
XB=CX+22.94
MORTISE="01 Closed graphite carrier with true transverse handle eye"
HANDLE="02 Continuous oiled white ash oval handle and fitted tenon"
FERRULE="03 Warm copper-brown shank ferrule"
DRIVERS=("04 Minus keyed graphite receiver","05 Plus keyed graphite receiver")
CUPS=("06 Minus real hollow molded smooth rubber cup","07 Plus real hollow molded smooth rubber cup")
SEAMS=("08 Minus paprika collar reveal","09 Plus paprika collar reveal")
WOOD="Straw and amber white ash micro grain"
RUBBER="Milk-oat matte solid smooth rubber"
GRAPHITE="Smoked olive graphite powder texture"
COPPER="Muted burnt-copper satin trim"
CLAY="Warm paprika matte seam"
OWN={MORTISE:GRAPHITE,HANDLE:WOOD,FERRULE:COPPER,**dict.fromkeys(DRIVERS,GRAPHITE),
     **dict.fromkeys(CUPS,RUBBER),**dict.fromkeys(SEAMS,CLAY)}
RING={MORTISE,FERRULE,*SEAMS}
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


def uv(d,k=0):
    p,f,u=d;Q=p[np.asarray(f)]
    if k==1:
        U=.5+(Q[:,:,0]-26.)/276.;V=.5+(Q[:,:,1]+Q[:,:,2]*.73-22.)/60.
    else:
        U=.5+(Q[:,:,0]-CX)/164.;V=.5+(Q[:,:,1]+.71*(Q[:,:,2]-Z0))/149.
    return p,f,np.stack((U,V),axis=-1).reshape(-1,2)

def xloop(x,ry,rz,cy=0.,cz=Z0,p=1.):
    u=np.sign(UYZ)*abs(UYZ)**p
    return np.c_[np.full(len(u),x),cy+ry*u[:,0],cz+rz*u[:,1]]

def mortise():
    L=[]
    for x,w,h in ((XA,13.83,19.38),(XA+.26,14.64,20.32),(XA+.91,15.32,21.42),
        (XA+2.53,15.71,21.85),(CX-8.70,16.01,22.02),(CX+2.40,16.18,22.22),
        (CX+11.89,15.98,21.98),(CX+20.44,15.63,21.53),(XB-.61,15.18,21.11),(XB,14.34,20.15)):
        L.append(xloop(x,w,h,p=.74))
    for x,e in ((XB,.41),(XB-.48,.16),(XB-1.04,0.),(XA+1.14,0.),(XA+.44,.18),(XA,.43)):
        L.append(xloop(x,EY+e,EZ+e))
    return uv(loft(L,True))

def handle():
    Q=[]
    for x,cy,z,w,h,p in (
       (XA+.05,0.,Z0,6.47,8.58,1.),(XA+.39,0.,Z0,6.63,8.76,1.),(XA+.92,0.,Z0,6.73,8.83,1.),
       (CX-10.,0.,Z0,6.73,8.83,1.),(CX-3.,0.,Z0,6.73,8.83,1.),(CX+8.,0.,Z0,6.73,8.83,1.),
       (XB-1.,0.,Z0,6.73,8.83,1.),(XB+.20,0.,Z0,6.89,8.99,1.),(XB+1.12,0.,34.29,7.27,9.28,1.),
       (XB+3.73,0.,34.10,7.77,9.62,.985),(XB+9.58,0.,33.56,8.019,9.89,.96),
       (XB+22.5,.29,31.66,8.75,10.07,.93),(XB+40.19,.68,28.42,9.22,10.64,.91),
       (-12.81,.94,25.33,9.89,11.11,.875),(5.01,1.06,22.58,10.56,11.53,.861),
       (24.84,.82,20.78,11.31,12.29,.84),(44.72,.49,20.23,12.13,13.26,.813),
       (65.42,.1,20.23,12.87,13.58,.804),(84.48,-.44,20.67,13.19,13.62,.824),
       (102.94,-.74,21.72,13.30,13.62,.849),(117.28,-1.16,22.01,13.11,13.36,.882),
       (131.48,-1.69,22.3,12.55,12.53,.919),(140.30,-1.99,22.21,11.58,11.75,.966),
       (144.88,-2.10,22.19,10.57,10.81,.97),(147.14,-2.1,22.07,9.17,9.56,1.),
       (148.28,-2.11,21.99,6.95,7.26,1.),(148.88,-2.1,21.92,4.53,4.8,1.),
       (149.13,-2.1,21.80,2.26,2.41,1.)):
        Q.append(xloop(x,w,h,cy,z,p))
    return uv(loft(Q),1)

def ferrule():
    R=[]
    for x,w,h in ((XB-.12,7.77,9.85),(XB+.39,8.39,10.34),(XB+1.35,8.72,10.63),
       (XB+4.46,8.94,10.87),(XB+7.17,8.93,10.91),(XB+7.83,8.70,10.67),
       (XB+8.12,8.47,10.42),(XB+8.09,8.27,10.10),(XB+4.02,8.06,9.91),(XB+1.23,7.58,9.60),
       (XB-.14,7.08,9.28)):
        R.append(xloop(x,w,h,cz=34.36-.064*(x-XB),p=.994))
    return uv(loft(R,True))

def axis_profile():
    # Smooth barrel with a three-part registration outline, not an engraving.
    return -.392*(.5+.5*np.cos(A*3.+.337))**2.3+.099*np.cos(A*6.+.674)

def along(y,r,side):
    r=np.asarray(r)
    D=UYZ*(r if r.ndim==0 else r[:,None])
    return np.c_[CX+D[:,0],np.full(len(D),side*y),Z0+D[:,1]]

def driver(i):
    b=axis_profile()
    P=((13.11,17.99),(14.53,19.09),(16.38,19.99),(19.52,20.00),(21.61,19.72),
       (23.11,19.49),(25.87,19.43),(26.42,19.13),(27.35,18.54),
       (27.65,17.89+b),(31.18,17.89+b),(34.57,17.90+b),(39.29,17.90+b),
       (41.57,17.88+b),(42.97,17.54+b),(43.77,17.02+b))
    return uv(loft([along(y,r,2*i-1) for y,r in P]))

def cup(i):
    b=axis_profile()
    P=((44.193,16.58+b),(43.56,17.66+b),(42.28,18.15+b),(30.45,18.15+b),
       (29.16,18.18+b),(28.77,18.47+b),(28.77,20.05),(29.04,20.64),
       (29.76,21.22),(31.44,21.62),(33.02,21.99),(35.09,22.37),(37.31,22.85),
       (40.25,23.51),(42.89,24.16),(45.39,24.49),(48.09,24.59),(50.52,24.46),
       (52.16,24.12),(53.41,23.54),(54.15,22.77),(54.53,21.83),(54.68,20.65),
       (54.68,18.0),(54.68,11.31))
    return uv(loft([along(y,r,2*i-1) for y,r in P]))

def seam(i):
    P=((25.85,19.42),(26.09,19.75),(26.72,19.87),(28.24,19.92),(28.79,19.67),(28.79,18.14),
       (27.44,18.50),(25.97,19.36))
    return uv(loft([along(y,r,2*i-1) for y,r in P],True))

def parts():
    return {MORTISE:mortise(),HANDLE:handle(),FERRULE:ferrule(),**{n:driver(i) for i,n in enumerate(DRIVERS)},
       **{n:cup(i) for i,n in enumerate(CUPS)},**{n:seam(i) for i,n in enumerate(SEAMS)}}

def material_set(out):
    rng=np.random.default_rng(491963);t=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(t,t);a=lattice(rng,18);b=lattice(rng,87);c=lattice(rng,238);d=lattice(rng,659)
    warp=63.*V+.77*a+.21*b+.36*np.cos(math.tau*(1.041*U+.45*V))
    growth=np.cos(math.tau*warp)+.22*np.cos(math.tau*.371*warp)
    grain=np.cos(math.tau*(129.*V+.28*a+.36*b))
    dark=np.clip((growth-.71)*2.25,0.,1.)
    vals=(
      (WOOD,(.518,.321,.155),.536,.136*growth+.065*grain+.048*a+.029*d,.0091*dark+.0103*grain+.0102*d,.012),
      (RUBBER,(.483,.401,.291),.722,.051*a+.046*b+.058*c+.049*d,.0078*b+.0075*c+.0092*d,.012),
      (GRAPHITE,(.122,.153,.131),.590,.044*a+.045*b+.091*c+.059*d,.0077*b+.0108*c+.0116*d,.344))
    M={}
    for n,col,r,f,h,metal in vals:
        K=np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None]
        m=material(out,n,K,r+.032*a+.041*c,h,433.)
        m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=metal
        M[n]=m
    M[COPPER]=solid(COPPER,(.444,.247,.130),.497,.638)
    M[CLAY]=solid(CLAY,(.398,.165,.104),.623,.059)
    return M


def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Alder Cushion authored finish").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Household soft-face mallet. Bench items and removed cushion views are photo only."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (WOOD,RUBBER,GRAPHITE):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=0 if o.name in RING else 2
    if len(b.verts)-len(b.edges)+len(b.faces)!=g:raise ValueError("A repaired seam or real fastener cavity was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.



def ea(a):
    return np.asarray([math.cos(a),0.,math.sin(a)])

def yz(a):
    return np.asarray([0.,math.cos(a),math.sin(a)])

def origin(y):
    return np.asarray([CX,y,Z0])

def mechanics(M):
    def hit(n,p,d,l):return cast(M[n][1],p,d,l)
    def must(n,p,d,l):
        q=hit(n,p,d,l)
        if q is None:raise ValueError("Missing actual surface "+n+" "+str(np.round(p,4)))
        return q
    q=[]
    for x in (XA+2.3,CX-9.6,CX-.23,CX+12.72,XB-2.3):
        p=np.asarray([x,0.,Z0])
        for j in range(76):
            a=(j+.209)*math.tau/76.;d=yz(a)
            q.append(float((must(MORTISE,p,d,20.)-must(HANDLE,p,d,20.))@d))
    if not .335<min(q)<=max(q)<.362:
        raise ValueError("Real oval tenon and eye did not exhibit fixed fit: "+str((min(q),max(q))))
    for j in range(97):
        a=(j+.247)*math.tau/97.;d=yz(a)
        if hit(MORTISE,np.asarray([XA-1.,0.,Z0])+4.4*d,XAX,XB-XA+2.) is not None:
            raise ValueError("Closed metal carrier apparently lost its genuine longitudinal eye")
    ferr=[]
    for offset in (.52,1.86,3.57,5.12,7.19):
        p=np.asarray([XB+offset,0.,34.36-.064*offset])
        for j in range(53):
            a=(j+.213)*math.tau/53.;d=yz(a)
            ferr.append(float((must(FERRULE,p,d,12.)-must(HANDLE,p,d,12.))@d))
    if not .125<min(ferr)<=max(ferr)<.48:
        raise ValueError(f"Open trim ferrule and wood shank are not geometrically fitted: {min(ferr),max(ferr)}")
    flats=[];padfit=[];edge=[];cavity=[];slide=[];keys=[]
    for i,s in enumerate((-1.,1.)):
        c=CUPS[i];p=DRIVERS[i]
        for j in range(77):
            a=(j+.263)*math.tau/77.;d=ea(a)
            for rr in (3.65,11.9,18.5):
                A=origin(s*56.11)+rr*d
                v=must(c,A,-s*YAX,4.9)
                if abs(v[1]-s*54.68)>.003:
                    raise ValueError("A rubber contact face is not geometrically flat over all three radii")
                flats.append(float(v[1]*s))
            x=origin(s*56.11)+22.43*d
            y=must(c,x,-s*YAX,5.1)
            edge.append(float(y[1]*s))
            t=origin(s*28.19)+9.22*d
            k=must(c,t,s*YAX,20.)
            if abs(k[1]-s*44.193)>.003:
                raise ValueError("Cap sleeve cavity is closed at wrong measured depth")
            cavity.append(float(k[1]*s-28.77))
        for y in (30.7,34.09,38.52,41.01):
            for j in range(78):
                a=(j+.217)*math.tau/78.;d=ea(a);A=origin(s*y)
                B=must(c,A,d,22.)
                C=must(p,A,d,22.)
                padfit.append(float((B-C)@d))
                keys.append(float((C-A)@d))
        for j in range(93):
            m=(j+.173)*math.tau/93.;d=ea(m)
            start=origin(38.71*s)
            rr=float((must(p,start,d,22.)-start)@d)
            for yoff in (0.19,1.94,3.43,7.7,10.3,12.26,14.17):
                yy=41.35-min(yoff,41.35-28.91)
                Q=origin(s*yy)
                if 41.35-yoff<28.77:continue
                R=must(c,Q,d,23.)
                slide.append(float((R-Q)@d-rr))
        for j in range(83):
            a=(j+.393)*math.tau/83.
            d=ea(a);A=origin(s*41.48)+15.9*d
            H=must(p,A,s*YAX,4.0);Q=must(c,H,s*YAX,5.)
            if not .407<(Q-H)@YAX*s<.44:
                raise ValueError("Sleeve actual back clearance changed")
    if not .237<min(padfit)<=max(padfit)<.286 or min(slide)<.233:
        raise ValueError(f"True three-key rubber sleeve seated/slide relief changed {min(padfit),max(padfit),min(slide)}")
    if not .382<max(keys)-min(keys)<.408 or not 54.19<min(edge)<=max(edge)<54.42:
        raise ValueError(f"Three-key register profile or rounded face perimeter lost: {max(keys)-min(keys),min(edge),max(edge)}")
    return dict(tenon_flat_neutral_probes=len(q),handle_eye_actual_open_rays=97,
       real_oval_radial_gap_mm=[min(q),max(q)],trim_ferrule_clearance_mm=[min(ferr),max(ferr)],
       actual_ferrule_fit_witnesses=len(ferr),real_smooth_rubber_face_rays=len(flats),
       perimeter_bevel_rays=len(edge),blind_cup_floor_rays=len(cavity),blind_cup_depth_mm=[min(cavity),max(cavity)],
       actual_nested_radial_fit_probes=len(padfit),cup_relief_mm=[min(padfit),max(padfit)],
       removal_path_radial_probes=len(slide),removal_min_relief_mm=min(slide),closed_cap_axial_relief_probes=166,
       cap_outside_face_to_face_mm=2.*max(flats),scope="inert geometric fit, no installation, impact or material-performance test")

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("The nine independent molded, wood and mount pieces must be in the reopened asset")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 258.87<E[0]<259.10 or not 109.27<E[1]<109.45 or not 52.15<E[2]<52.49:
        raise ValueError(f"Original mallet extent changed: {E}")
    print("H491 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def tf(d,T,R=None):
    p,f,u=d;return (p if R is None else p@R.T)+np.asarray(T),f,u

def rest(P,zero=.023):
    def rot(a):
        c,s=math.cos(a),math.sin(a)
        return np.asarray([[c,0.,s],[0.,1.,0.],[-s,0.,c]])
    def low(n,R):return float(np.min(P[n][0]@R[2]))
    a,b=-.149,.149
    for i in range(38):
        t=(a+b)*.5;R=rot(t)
        if low(CUPS[0],R)<low(HANDLE,R):a=t
        else:b=t
    R=rot((a+b)*.5)
    return R,(1.71,0.,zero-low(HANDLE,R))

def fixture_box(x,y,z0,z1,w,h,r):
    T=[]
    for j,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        theta=j*math.pi/2.+np.linspace(0.,math.pi/2.,28)
        T.extend(np.c_[sx*(w-r)+r*np.cos(theta),sy*(h-r)+r*np.sin(theta)])
    T=np.asarray(T);Q=[]
    for z,sz in ((z0,.957),(z0+.49,.985),(z0+.88,1.),(z1-.83,1.),(z1-.34,.988),(z1,.967)):
        Q.append(np.c_[T*sz+[x,y],np.full(len(T),z)])
    return uv(loft(Q))

def token_pin(x,y,z):
    t=np.arange(90)*math.tau/90.
    D=np.c_[np.cos(t),np.sin(t)]
    return uv(loft([np.c_[D*r+[x,y],np.full(len(D),z+h)] for h,r in (
        (-.69,3.04),(-.14,3.22),(2.13,3.23),(5.47,3.23),(6.74,3.09),(7.17,2.77))]))

def stage_data(v,P):
    R,T=rest(P)
    if v=="fit":
        angle=math.radians(122.);c,s=math.cos(angle),math.sin(angle)
        RR=np.asarray([[1.,0.,0.],[0.,c,-s],[0.,s,c]])
        E=np.asarray([-98.09,-78.94,32.79])-origin(-41.6)@RR.T
        E[2]+=.023-np.min(P[CUPS[0]][0]@RR[2]+E[2])
        return {n:(tf(d,E,RR) if n==CUPS[0] else tf(d,T,R),OWN[n]) for n,d in P.items()}
    Q={n:(tf(d,T,R),OWN[n]) for n,d in P.items()}
    if v=="bench":
        Q["Photo only thin oak base witness"]=(fixture_box(-49.3,-89.59,.023,13.4,58.35,33.03,3.29),"FixtureWood")
        Q["Photo only taller light oak joinery edge"]=(fixture_box(-76.63,-72.95,13.09,38.63,33.23,17.72,2.91),"FixtureLight")
        for j in range(3):
            Q[f"Photo only loose furniture-joining plug {j}"]=(token_pin(-25.8+9.72*j,-93.2,13.39),"FixtureLight")
    return Q

VIEWS={
    "hero":((-.237,-.356,.369),(.022,-.004,.022),.364,4,5),
    "faces":((-.229,.257,.304),(-.073,.016,.035),.194,4,5),
    "fit":((-.251,-.241,.325),(-.080,-.023,.037),.248,4,5),
    "bench":((-.108,-.498,.389),(.021,-.046,.023),.394,4,5)
}

def stage(s,v):
    Q={m:s.objects[n].data.materials[0] for n,m in OWN.items()}
    if v=="bench":
        Q["FixtureWood"]=solid("Photo only dark tan oak ledge",(.356,.219,.131),.636)
        Q["FixtureLight"]=solid("Photo only natural bone oak pieces",(.485,.328,.176),.656)
    for n in OWN:s.objects[n].hide_render=True
    for n,(d,m) in stage_data(v,parts()).items():mesh("Photo only "+n,d,Q[m])

def lights(s,v):
    L=(
      ((-.436,-.397,.405),58.6,.288,.358,(1.,.915,.789),(-.041,-.023,.034)),
      ((.388,-.192,.394),27.1,.268,.331,(.841,.924,1.),(.023,-.014,.025)),
      ((.018,.332,.400),55.2,.297,.383,(1.,.922,.752),(-.003,.004,.031)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.121,.139,.125,1.);B["Strength"].default_value=.281
    s.view_settings.exposure=-.302
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.174,.189,.166,1.)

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
