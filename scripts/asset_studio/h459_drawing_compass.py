"""H459 / Hearth Arc, original drawing compass with friction hinge and blunt stationary center.
Two independently editable jointed legs. One rounded center locator and one removable graphite lead.
Category context only, not copied: https://www.staedtler.com/us/en/products/technical-drawing-instruments/compasses/student-550-metal-compass-550-60-a6/
Visual and geometric demonstration; no load, puncture resistance, calibration or manufacture claims.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|use|wide|hinge [width] [samples]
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

ASSET="H459"
LEFT="01 Juniper left center-leg with integral bored eye"
RIGHT="02 Juniper right graphite-leg with integral bored eye"
GRIP="03 Oat-colored central spin handle with independent eye"
AXLE="04 Captive through friction hinge axle"
WASH=("05 Near independent bronze preload washer","06 Far independent bronze preload washer")
KNOB="07 Fluted soft-bronze hinge preload thumb cap"
CAP="08 Far closed axle retaining crown"
SLEEVE=("09 Center-leg hollow bronze toe socket","10 Graphite-leg hollow bronze toe socket")
CENTER="11 Rounded blunt polished center locator"
LEAD="12 Independent short dark graphite lead"
SAGE="Muted juniper mineral enamel"
TOP="Warm oat burnished molded spin grip"
METAL="Warm dark-bronze friction hardware"
PIN="Pale satiny stainless brass-neutral axle"
CARBON="Dense low-gloss dark graphite"
OWN={LEFT:SAGE,RIGHT:SAGE,GRIP:TOP,AXLE:PIN,**{n:METAL for n in WASH},
    KNOB:METAL,CAP:METAL,**{n:METAL for n in SLEEVE},CENTER:PIN,LEAD:CARBON}
LEGN=((LEFT,SLEEVE[0],CENTER),(RIGHT,SLEEVE[1],LEAD))
DEFAULT=19.
SET=(10.2,35.)

LEG_POLY=((0.,8.31),(2.36,7.96),(4.70,6.62),(6.46,4.56),(7.46,1.98),(7.72,-.13),
 (7.54,-3.04),(6.70,-6.06),(5.69,-9.03),(5.00,-13.43),(4.72,-17.73),(4.55,-23.72),
 (4.38,-29.72),(4.29,-36.91),(4.08,-44.93),(3.82,-54.27),(3.56,-62.31),(3.27,-70.04),
 (2.98,-79.62),(2.72,-87.32),(2.50,-93.62),(2.24,-97.41),(2.16,-100.42),(2.05,-102.93),
 (1.68,-103.34),(0.,-103.50),(-1.68,-103.34),(-2.05,-102.93),(-2.16,-100.42),(-2.24,-97.41),
 (-2.50,-93.62),(-2.72,-87.32),(-2.98,-79.62),(-3.27,-70.04),(-3.56,-62.31),(-3.82,-54.27),
 (-4.08,-44.93),(-4.29,-36.91),(-4.38,-29.72),(-4.55,-23.72),(-4.72,-17.73),(-5.,-13.43),
 (-5.69,-9.03),(-6.70,-6.06),(-7.54,-3.04),(-7.72,-.13),(-7.46,1.98),(-6.46,4.56),(-4.70,6.62),(-2.36,7.96))
GRIP_POLY=((0.,29.28),(2.47,29.08),(3.95,28.54),(4.62,27.51),(4.89,26.02),(5.01,23.88),
 (4.88,21.91),(4.49,19.17),(4.09,17.11),(3.49,14.51),(3.28,11.16),(3.37,7.46),
 (4.06,5.34),(5.21,3.71),(5.62,1.45),(5.58,-.88),(5.04,-2.97),(3.89,-4.53),(1.95,-5.24),(0.,-5.56),
 (-1.95,-5.24),(-3.89,-4.53),(-5.04,-2.97),(-5.58,-.88),(-5.62,1.45),(-5.21,3.71),
 (-4.06,5.34),(-3.37,7.46),(-3.28,11.16),(-3.49,14.51),(-4.09,17.11),(-4.49,19.17),
 (-4.88,21.91),(-5.01,23.88),(-4.89,26.02),(-4.62,27.51),(-3.95,28.54),(-2.47,29.08))
TOE_OUT=((-112.04,2.154),(-111.90,2.325),(-111.47,2.448),(-110.80,2.497),(-109.45,2.593),
 (-107.77,2.782),(-106.23,2.995),(-104.80,3.190),(-103.15,3.329),(-102.0,3.399),
 (-100.32,3.444),(-98.40,3.459),(-97.07,3.434),(-96.41,3.351),(-96.22,3.239))
TOE_IN=((-112.04,1.847),(-111.62,1.784),(-110.36,1.782),(-107.14,1.782),(-105.64,1.800),
 (-105.03,1.911),(-104.65,2.194),(-104.34,2.535),(-103.94,2.829),(-103.36,2.911),
 (-101.77,2.927),(-98.45,2.951),(-96.55,3.002),(-96.22,3.025))
P_CENTER=((-118.62,.133),(-118.58,.226),(-118.48,.353),(-118.28,.432),(-117.95,.486),
 (-117.57,.498),(-116.91,.555),(-116.09,.683),(-115.12,.807),(-114.49,.988),(-113.36,1.117),
 (-112.03,1.379),(-111.00,1.645),(-109.63,1.684),(-105.88,1.690),(-105.53,1.646))
P_LEAD=((-118.61,.118),(-118.55,.186),(-118.36,.304),(-117.95,.409),(-117.30,.570),(-116.40,.758),
 (-115.31,.911),(-113.92,1.155),(-112.21,1.458),(-111.00,1.623),(-109.00,1.671),(-106.44,1.675),(-105.68,1.657))

class Stitch:
    def __init__(self):
        self.P=[];self.F=[];self.U=[];self.I={}
    def face(self,*pp):
        ix=[]
        for q in pp:
            x,y,z=q=tuple(round(float(v),8) for v in q)
            if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
            ix.append(self.I[q]);self.U.append([.5+x/139.,.82+z/145.])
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

def loft(RR,ring=False):
    A=Stitch()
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


def contour(P):
    P=np.asarray(P,dtype=float)
    uv=(np.arctan2(P[:,1],P[:,0])+math.tau)%math.tau
    an=np.unique(np.round(np.r_[uv,np.arange(120)*math.tau/120.],12))
    d=np.c_[np.cos(an),np.sin(an)];a=P;b=np.roll(P,-1,axis=0)-P
    result=[]
    for p in d:
        denom=p[0]*b[:,1]-p[1]*b[:,0]
        with np.errstate(invalid="ignore",divide="ignore"):
            u=(a[:,0]*b[:,1]-a[:,1]*b[:,0])/denom
            v=(a[:,0]*p[1]-a[:,1]*p[0])/denom
        m=(abs(denom)>1.e-11)&(v>=-1.e-9)&(v<=1.+1.e-9)&(u>0.)
        assert m.any()
        result.append(u[m].min())
    return d,np.asarray(result)

def eyebeam(sign):
    A,r=contour(GRIP_POLY if sign==0 else LEG_POLY)
    def side(z):
        if sign==0:
            h=np.interp(z,(-8.,6.,9.,13.,17.,21.,26.,34.),(1.737,1.737,1.94,2.47,3.75,4.24,4.03,3.79))
            return np.zeros(len(z)),h
        y=sign*np.interp(z,(-104.,-40.,-30.,-21.,-15.,-4.,12.),(0.,0.,1.55,3.55,4.38,4.38,4.38))
        h=np.interp(z,(-109.,-94.,-73.,-51.,-25.,-12.,-5.,12.),(1.456,1.545,1.657,1.822,1.936,2.081,2.10,2.10))
        return y,h
    Q=[]
    for rev,b in ((-1.,.46),(-.94,.21),(-.84,0.),(.84,0.),(.94,.21),(1.,.46)):
        p=A*(r-b)[:,None];y,h=side(p[:,1]);Q.append(np.c_[p[:,0],y+rev*h,p[:,1]])
    # Refine the spin grip side skins so the narrow lower hub is truly relieved,
    # rather than bridging straight from its thick upper thumb pad to the axle.
    frac=np.linspace(1.,0.,17)[1:-1] if sign==0 else ()
    for f in frac:
        p=A*(2.913+f*(r-.46-2.913))[:,None]
        y,h=side(p[:,1]);Q.append(np.c_[p[:,0],y+h,p[:,1]])
    for rev,k in ((1.,2.913),(.88,2.822),(-.88,2.822),(-1.,2.913)):
        p=A*k;y,h=side(p[:,1]);Q.append(np.c_[p[:,0],y+rev*h,p[:,1]])
    for f in tuple(frac)[::-1]:
        p=A*(2.913+f*(r-.46-2.913))[:,None]
        y,h=side(p[:,1]);Q.append(np.c_[p[:,0],y-h,p[:,1]])
    return loft(Q,True)

def spin(P,axis="z",closed=False,groove=False):
    a=np.arange(120)*math.tau/120.;Q=[]
    for t,r in P:
      z= t if axis=="z" else 0.
      y= t if axis=="y" else 0.
      h=(.5+.5*np.cos(24*a))**4
      s=np.interp(t,[-11.38,-10.97,-8.23,-7.77],[0.,1.,1.,0.],left=0.,right=0.) if groove and r>5.87 else 0.
      A=(r-.318*s*h)*np.cos(a);B=(r-.318*s*h)*np.sin(a)
      Q.append(np.c_[A, np.full(len(a),y) if axis=="y" else B, np.full(len(a),z) if axis=="z" else B])
    return loft(Q,closed)

def raw_parts():
    d={LEFT:eyebeam(-1),RIGHT:eyebeam(1),GRIP:eyebeam(0)}
    d[AXLE]=spin(((-10.83,2.398),(-10.67,2.567),(-10.32,2.624),(-9.38,2.652),(-7.11,2.653),
      (-4.63,2.653),(4.63,2.653),(7.11,2.653),(9.38,2.652),(9.95,2.627),(10.19,2.533),(10.26,2.410)),"y")
    ws=((6.58,4.40),(6.71,4.591),(7.08,4.596),(7.28,4.46),(7.28,2.799),
        (7.13,2.752),(6.70,2.752),(6.58,2.797))
    d[WASH[0]]=spin(tuple((-y,r) for y,r in ws),"y",True)
    d[WASH[1]]=spin(ws,"y",True)
    K=((-11.89,3.48),(-11.79,5.11),(-11.58,6.024),(-11.18,6.29),(-10.67,6.50),
       (-9.21,6.52),(-8.41,6.37),(-7.93,6.17),(-7.65,5.84),(-7.47,4.94),(-7.41,2.826),
       (-7.62,2.764),(-8.03,2.762),(-9.67,2.762),(-11.08,2.834))
    d[KNOB]=spin(K,"y",False,True)
    U=((7.42,3.232),(7.58,3.177),(7.83,4.30),(8.17,4.82),(8.70,4.97),(9.58,5.01),
       (10.23,4.955),(10.68,4.71),(11.03,4.06),(11.12,2.67))
    d[CAP]=spin(((10.67,2.37),(10.55,2.64),(10.32,2.734),(8.11,2.746),(7.65,2.759),(7.42,2.839))+U,"y")
    d.update({n:spin(TOE_OUT+TOE_IN[::-1],closed=True) for n in SLEEVE})
    d[CENTER]=spin(P_CENTER);d[LEAD]=spin(P_LEAD)
    return d

def ry(t):
    c,s=math.cos(t),math.sin(t)
    return np.asarray([[c,0.,s],[0.,1.,0.],[-s,0.,c]],dtype=np.float64)

def pose(theta,D):
    a=math.radians(theta);L=ry(a);R=ry(-a);E=np.eye(3)
    floor=(D[CENTER][0]@L.T)[:,2].min()
    low=(D[LEAD][0]@R.T)[:,2].min()
    advance=(floor-low)/math.cos(a)
    q={n:(E,np.array([0.,0.,-floor+.006])) for n in OWN}
    for j,names in enumerate(LEGN):
        for n in names:
            B=L if j==0 else R
            p=q[n][1]+(B@np.array([0.,0.,advance]) if n==LEAD else np.zeros(3))
            q[n]=(B,p)
    return q

def transformed(D,i):
    return {n:(d[0]@i[n][0].T+i[n][1],d[1],d[2]) for n,d in D.items()}

def parts(theta=DEFAULT):
    D=raw_parts();return transformed(D,pose(theta,D))

def solid(n,c,r,m=0.):
    v=bpy.data.materials.new(n);v.use_nodes=True;v.diffuse_color=(*c,1.)
    p=v.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1.);p["Roughness"].default_value=r;p["Metallic"].default_value=m
    return v

def material_set(out):
    rng=np.random.default_rng(459722);u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u)
    a=lattice(rng,26);b=lattice(rng,113);c=lattice(rng,391);d=lattice(rng,73)
    tooth=np.maximum(0.,b*.64+c*.83-.533)**2
    grain=np.sin(math.tau*(122.*U+.75*a+.47*d))+.36*np.sin(math.tau*(279.*U+.4*b))
    M={}
    for n,col,r,f,h in (
       (SAGE,(.136,.250,.191),.584,.072*a+.045*b+.076*c-.19*tooth,.0046*b+.0036*c-.0099*tooth),
       (TOP,(.523,.356,.205),.663,.078*a+.060*c+.053*grain-.14*tooth,.0038*grain+.0047*b-.0069*tooth),
       (METAL,(.384,.221,.102),.492,.048*a+.027*b+.042*grain,.0017*grain+.0027*c)):
        C=np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None]
        M[n]=material(out,n,C,r+.044*a+.020*c,h,147.)
    M[METAL].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.606
    M[PIN]=solid(PIN,(.406,.388,.332),.425,.64)
    M[CARBON]=solid(CARBON,(.071,.076,.077),.644,.103)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Hearth Arc authored physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:
        f.material_index=0;f.use_smooth=n in OWN
    q.update();o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o);return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Start in main repository")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def build(out):
    D=parts();out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    M=material_set(out)
    for n,d in D.items():
        o=mesh(n,d,M[OWN[n]])
        o["design intent"]="Paper compass with separate friction hinge ears, blunt center, and removable pencil lead."
        if n in (*LEGN[0],*LEGN[1]):o["hinge motion axes"]="Left and right groups turn independently around common Y axle."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
        export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (SAGE,TOP,METAL):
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

def specs(M):
    D=raw_parts();Z=pose(DEFAULT,D);data={}
    for k,(R,P) in Z.items():data[k]=(M[k][0]-P)@R
    def ray(name,p,d,l):
        R,t=Z[name];o=cast(M[name][1],R@p+t,R@d,l)
        return None if o is None else (o-t)@R
    def radial(name,h,a,axis="y",out=False):
        c,s=math.cos(a),math.sin(a)
        d=np.array([c,0.,s]) if axis=="y" else np.array([c,s,0.])
        p=np.array([0.,h,0.]) if axis=="y" else np.array([0.,0.,h])
        if out:p=p+12.*d
        o=ray(name,p,-d if out else d,12.)
        if o is None:raise ValueError(f"Missing radial compass part {name} at {h:.3f}, {a:.3f}")
        return math.hypot(o[0],o[2] if axis=="y" else o[1])
    piv=[];wash=[];fit=[];insert=[]
    for a in np.linspace(0.,math.tau,24,endpoint=False):
       for name,y in ((LEFT,-4.38),(GRIP,0.),(RIGHT,4.38)):
          piv.append(radial(name,y,a)-radial(AXLE,y,a,out=True))
       for name,y in ((WASH[0],-6.94),(WASH[1],6.94)):
          wash.append(radial(name,y,a)-radial(AXLE,y,a,out=True))
       for i,(n,needle) in enumerate(((LEFT,CENTER),(RIGHT,LEAD))):
          sv=SLEEVE[i]
          for z in (-97.13,-98.39,-100.49,-102.39):
              fit.append(radial(sv,z,a,"z")-radial(n,z,a,"z",True))
          for z in (-106.14,-107.64,-109.71,-110.56):
              insert.append(radial(sv,z,a,"z")-radial(needle,z,a,"z",True))
    if min(piv)<.153 or max(piv)>.201 or min(wash)<.078 or max(wash)>.149:
        raise ValueError(f"Axle/fiber friction-stack bore issue {min(piv),max(piv),min(wash),max(wash)}")
    if min(fit)<.098 or min(insert)<.080 or max(insert)>.181:
        raise ValueError(f"Toe attachment issue {min(fit),min(insert),max(insert)}")
    y=[]
    for n,j in ((LEFT,-1.),(RIGHT,1.)):
       a=Z[n];Q=data[n];p=np.asarray([v for v in Q if math.hypot(v[0],v[2])<7.55])
       yh=max(j*p[:,1]);yl=min(j*p[:,1])
       g0=min(j*data[WASH[0] if j<0 else WASH[1]][:,1])-yh
       g1=yl-max(j*data[GRIP][:,1][abs(data[GRIP][:,2])<6.])
       if not .087<g0<.128 or not .508<g1<.579:raise ValueError(f"Axial friction stack collision {g0,g1}")
       y.extend((g0,g1))
    center=M[CENTER][0];lead=M[LEAD][0]
    sep=np.linalg.norm(center[np.argmin(center[:,2]),:2]-lead[np.argmin(lead[:,2]),:2])
    if abs(center[:,2].min()-lead[:,2].min())>.003 or not 76.8<sep<77.7:raise ValueError("Compass tips no longer share plane or radius")
    return {"friction_pivot_bore_mm":(min(piv),max(piv)),"toe_socket_radial_min_mm":min(fit),
     "removable_lead_and_center_radial_mm":(min(insert),max(insert)),
     "friction_assembly_axial_mm":(min(y),max(y)),"reopened_drawing_radius_mm":sep,
     "native_mechanical_ray_witnesses":2*(len(piv)+len(wash)+len(fit)+len(insert))}

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Editable compass part inventory changed")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    Q=np.concatenate([d[0] for d in M.values()]);S=np.ptp(Q,axis=0)
    if not 77.0<S[0]<79.9 or not 22.8<S[1]<23.4 or not 140.7<S[2]<141.9:raise ValueError(f"Wrong compass dimensions {S}")
    print("H459 actual "+fmt+" "+json.dumps(dict(specs(M),mm=list(S),parts=len(M))))

def ribbon(p,z0,z1,w=.19):
    A=np.asarray(p,dtype=float);v=np.gradient(A,axis=0);t=np.c_[-v[:,1],v[:,0]]
    t/=np.linalg.norm(t,axis=1)[:,None]
    h=np.broadcast_to(np.asarray(w),len(A))*.5
    a=xy(A-h[:,None]*t,z0);b=xy(A+h[:,None]*t,z0)
    c=xy(A-h[:,None]*t,z1);d=xy(A+h[:,None]*t,z1)
    D=Stitch()
    for i in range(len(A)-1):
        j=i+1
        for P,Q in ((a,b),(c,d),(a,c),(b,d)):
            D.face(P[i],P[j],Q[j]);D.face(P[i],Q[j],Q[i])
    for i in (0,len(A)-1):
        D.face(a[i],b[i],d[i]);D.face(a[i],d[i],c[i])
    return D.data()

PS=.686
USE_THETA=20.8

def paper(D):
    Z=transformed(D,pose(USE_THETA,D))
    A=Z[CENTER][0];B=Z[LEAD][0]
    C=A[np.argmin(A[:,2]),:2];H=B[np.argmin(B[:,2]),:2]
    r=float(np.linalg.norm(H-C));q=float(math.atan2(H[1]-C[1],H[0]-C[0]))
    M=solid("Photo only grained warm oat drafting card",(.582,.486,.347),.842)
    L=solid("Photo only dull native graphite line",(.123,.131,.121),.827,.032)
    S=solid("Photo only quiet pale sienna construction marks",(.344,.287,.190),.773)
    mesh("Photo only original drawing sheet",box(5.93,-22.7,.012,PS,160.8,141.9,4.34),M)
    def arc(rad,a,b,m,n,w):
        u=np.linspace(a,b,149)+q
        P=C+np.c_[np.cos(u),np.sin(u)]*rad
        mesh(n,ribbon(P,PS+.004,PS+.021,w),m)
    u=np.linspace(0,1,149)
    arc(r,-1.12,0.,L,"Photo only graphite arc from real leg spacing",.410+.117*np.sin(u*math.tau)**2)
    arc(r*.62,-.93,.23,S,"Photo only muted construction arc",.175)
    arc(r*.83,-.97,-.22,S,"Photo only muted intermediate arc",.163)
    for j in range(6):
        q0=-.17-.165*j
        p=np.linspace(r+2.3,r+4.38,5)
        U=C+np.c_[p*np.cos(q+q0),p*np.sin(q+q0)]
        mesh(f"Photo only radian witness mark {j}",ribbon(U,PS+.005,PS+.018,.149),S)
    t=np.arange(48)*math.tau/48.
    b=.67*np.c_[np.cos(t),np.sin(t)]+C
    mesh("Photo only tiny center registration dot",loft([xy(b,PS+.004),xy(b,PS+.015)]),L)

VIEWS={
 "hero":((.103226,-.320853,.212327),(.000226,-.000853,.069327),.246),
 "use":((.126095,-.311912,.281146),(.008095,-.027912,.049146),.334),
 "wide":((-.118149,.324031,.222009),(-.001149,.003031,.062009),.233),
 "hinge":((.075,-.160,.164),(.001,-.001,.128),.092)
}

def matrix(R,p):
    return Matrix(tuple(tuple(float(v) for v in row) for row in np.c_[R,.001*p]) + ((0.,0.,0.,1.),))

def stage(s,v):
    if v not in ("wide","use"):return
    D=raw_parts();S=pose(DEFAULT,D);Q=pose(32.4 if v=="wide" else USE_THETA,D)
    for n in OWN:
        a,pa=S[n];b,pb=Q[n]
        d=b@a.T;shift=pb-d@pa+[0.,0.,PS if v=="use" else 0.]
        o=s.objects[n];o.matrix_world=matrix(d,shift)@o.matrix_world
    if v=="use":paper(D)

def lights(s):
    L=(
      ((-.204,-.210,.261),7.5,.172,.180,(1.,.890,.751),(.001,-.001,.069)),
      ((.178,-.152,.125),3.4,.107,.128,(.866,.940,1.),(.000,-.001,.064)),
      ((.140,.205,.248),6.23,.133,.204,(1.,.909,.797),(.001,.001,.075)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.127,.135,.121,1.);B["Strength"].default_value=.400
    s.view_settings.exposure=-.206
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.202,.219,.179,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    s=load(out,ASSET,fmt);stage(s,view)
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
