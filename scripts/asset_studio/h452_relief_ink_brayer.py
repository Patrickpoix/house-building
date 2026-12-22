"""H452 / Pollen, original hand inking brayer for relief printmaking.
A real free axle, 100 mm continuous ground rubber sleeve and reversible parking feet.
Class: https://www.essdee.co.uk/product/ink-roller-100mm/ and
https://www.speedballart.com/speedball-professional-brayers/
Appearance and geometric fit only; no material specification or measured ink-transfer claim.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|use|detail|rest [px] [spp]
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ASSET="H452"
Z=24.68
RADIUS=23.89
UP=56.68
KICK="15 Tactile raised heel parking pad"
GRIP="12 Cambered warm beech hand grip"
TANG="11 Captured bronze handle stem"
CHEEKS=("01 Left drilled powder frame cheek","02 Right drilled powder frame cheek")
BRIDGE="03 Sculpted cross-yoke"
RUBBER="04 Smooth continuous printmaking rubber barrel"
CORE="05 Hollow roller carrier"
BEARS=("06 Left ivory free bearing","07 Right ivory free bearing")
AXLE="08 Fixed through axle"
CAPS=("09 Left hand service retainer","10 Right hand service retainer")
REST=("13 Left reversible parking pad","14 Right reversible parking pad")
FRAME="Warm dark celadon forged frame"
INK="Deep mineral ground rubber"
SILVER="Soft brushed warm nickel core"
POLY="Warm ivory bronze-filled bearing"
AMBER="Fine oxidized honey bronze"
BEECH="Dark golden beech grip"
SOFT="Warm bark silicone pads"
OWN={**{n:FRAME for n in (*CHEEKS,BRIDGE)},RUBBER:INK,CORE:SILVER,**{n:POLY for n in BEARS},AXLE:SILVER,
     **{n:AMBER for n in (*CAPS,TANG)},GRIP:BEECH,**{n:SOFT for n in (*REST,KICK)}}
ROLL=(RUBBER,CORE,*BEARS)
CIRCLE=np.arange(120)*math.tau/120.;UNIT=np.c_[np.cos(CIRCLE),np.sin(CIRCLE)]
POLYLINE=np.array(((-9.26,-5.36),(-9.80,-1.1),(-9.72,4.67),(-7.23,8.51),(-2.57,10.12),
 (6.51,10.36),(14.22,10.29),(24.87,12.17),(35.23,17.10),(43.13,22.63),(49.68,26.15),
 (53.91,26.04),(58.09,23.68),(59.09,18.64),(57.12,13.62),(50.37,9.84),
 (41.29,6.01),(35.08,3.94),(23.14,.65),(15.81,-2.59),(8.04,-6.34),(1.96,-8.98),(-3.82,-9.17),(-7.45,-7.60)))

class Stitch:
    def __init__(self,typ="wood"):
        self.P=[];self.F=[];self.U=[];self.I={};self.typ=typ
    def tri(self,*q):
        ids=[]
        for p in q:
            a=tuple(round(float(v),8) for v in p)
            if a not in self.I:self.I[a]=len(self.P);self.P.append(a)
            ids.append(self.I[a])
            self.U.append((.5+a[0]/134.,.5+math.atan2(a[2]-Z,a[1])/math.tau) if self.typ=="roll" else (.5+a[0]/151.,.5+(a[1]-49.)/230.))
        self.F.append(tuple(ids))
    def join(self,A,B,loop=True):
        for i in range(len(A) if loop else len(A)-1):
            j=(i+1)%len(A);self.tri(A[i],A[j],B[j]);self.tri(A[i],B[j],B[i])
    def cap(self,A):
        c=np.mean(A,axis=0)
        for j in range(len(A)):self.tri(c,A[j],A[(j+1)%len(A)])
    def data(self):
        P=np.asarray(self.P);F=np.asarray(self.F,np.int32);U=np.asarray(self.U).reshape(-1,3,2)
        E={};adj=[[] for _ in F]
        for j,(a,b,c) in enumerate(F):
            for x,y in ((a,b),(b,c),(c,a)):
                k=(min(x,y),max(x,y))
                if k not in E:E[k]=(j,x<y)
                else:
                    if E[k] is None:raise ValueError("Nonmanifold source edge")
                    i,s=E[k];flip=s==(x<y);adj[i].append((j,flip));adj[j].append((i,flip));E[k]=None
        if any(e is not None for e in E.values()):raise ValueError("A disk has an open boundary")
        state={0:False};todo=[0]
        for i in todo:
            for j,f in adj[i]:
                s=state[i]^f
                if j not in state:todo.append(j);state[j]=s
                elif state[j]!=s:raise ValueError("Nonorientable source")
        if len(todo)!=len(F):raise ValueError("A source component is disconnected")
        k=np.array([state[j] for j in range(len(F))])
        F[k]=F[k][:,[0,2,1]];U[k]=U[k][:,[0,2,1],:]
        A=P[F];v=np.einsum("ij,ij->i",A[:,0],np.cross(A[:,1],A[:,2])).sum()/6.
        if abs(v)<1.e-8:raise ValueError("Zero volume patch")
        if v<0.:F=F[:,[0,2,1]];U=U[:,[0,2,1],:]
        return P,F.tolist(),U.reshape(-1,2)

def xy(P,z):
    return np.c_[P,np.broadcast_to(z,len(P))]


def rr(w,h,r):
    q=[]
    for j,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(j*math.pi/2,(j+1)*math.pi/2,16)
        q.extend(np.c_[x*(w/2-r)+r*np.cos(t),y*(h/2-r)+r*np.sin(t)])
    return np.asarray(q)

def loft(R,ring=False,typ="wood"):
    b=Stitch(typ)
    for a,c in zip(R[:-1],R[1:]):b.join(a,c)
    if ring:b.join(R[-1],R[0])
    else:b.cap(R[0]);b.cap(R[-1])
    return b.data()

def yz(P,x,y=0.,z=Z):
    return np.c_[np.full(len(P),x),P[:,0]+y,P[:,1]+z]

def xz(P,y,x=0.,z=0.):
    return np.c_[P[:,0]+x,np.full(len(P),y),P[:,1]+z]

def ray_outline(P,A):
    E=np.roll(P,-1,axis=0)-P
    a=A[:,None,:]
    d=a[:,:,0]*E[None,:,1]-a[:,:,1]*E[None,:,0]
    with np.errstate(divide="ignore",invalid="ignore"):
        t=(P[:,0]*E[:,1]-P[:,1]*E[:,0])/d
        s=(P[:,0]*a[:,:,1]-P[:,1]*a[:,:,0])/d
    return A*np.min(np.where((abs(d)>1.e-12)&(t>1.e-8)&(s>=-1.e-10)&(s<=1.+1.e-10),t,np.inf),axis=1)[:,None]

def cheek(s):
    a=list(CIRCLE)
    a.extend(math.atan2(z,y)%math.tau for y,z in POLYLINE)
    a=np.asarray(sorted({round(float(x),12) for x in a}))
    V=np.c_[np.cos(a),np.sin(a)]
    P=ray_outline(POLYLINE,V)
    # Outside broad plane is followed by the concentric axle aperture.
    return loft([yz((P if q=="o" else V)*v,s*x) for x,q,v in (
        (53.66,"o",.971),(54.37,"o",.998),(58.81,"o",1.),(59.53,"o",.972),
        (59.53,"i",3.179),(58.81,"i",2.952),(54.36,"i",2.944),(53.66,"i",3.177))],True)

def yoke():
    A=[]
    for x in np.r_[-60.7,-59.8,np.linspace(-57.3,57.3,31),59.8,60.7]:
        w=1.-min(max(abs(x)-57.3,0.)*.025,.13)
        y=53.02+8.10*math.cos(x*math.pi/124.)
        z=43.23+.98*math.cos(x*math.pi/128.)
        A.append(yz(rr(11.92*w,10.27*w,4.58*w),x,y,z))
    return loft(A)

SLEEVE=((-50.83,20.59),(-50.82,22.63),(-50.61,23.26),(-50.18,23.71),(-49.52,RADIUS),
        (-47.91,RADIUS),(-33.,RADIUS),(0.,RADIUS),(33.,RADIUS),(47.91,RADIUS),(49.52,RADIUS),
        (50.18,23.71),(50.61,23.26),(50.82,22.63),(50.83,20.59),(50.35,20.47),
        (-49.93,20.47),(-50.49,20.55))
HUB=((-52.49,6.06),(-52.32,7.03),(-51.68,8.34),(-50.90,13.39),(-50.17,20.39),
     (-49.38,20.74),(49.37,20.74),(50.12,20.46),(50.91,13.29),(51.65,8.33),
     (52.33,7.05),(52.56,6.13),(52.53,5.36),(51.33,5.26),(-51.38,5.26),(-52.46,5.36))
def lathe(R,cycle=False,center=(0.,Z),typ="roll"):
    return loft([yz(UNIT*r,x,*center) for x,r in R],cycle,typ)

def bearing(s):
    return lathe([(s*x,r) for x,r in ((44.59,5.25),(45.04,5.42),(51.21,5.42),(52.73,5.71),(53.00,5.68),
       (53.02,3.39),(52.50,3.19),(45.09,3.19),(44.59,3.40))],True)

def axle():
    return lathe(((-62.49,2.41),(-61.88,2.72),(-59.83,2.79),(-59.10,2.969),(-54.22,2.967),(-53.37,2.79),
           (53.33,2.79),(54.21,2.973),(59.06,2.971),(59.82,2.79),(61.87,2.72),(62.49,2.41)))

def retainer(s):
    A=[]
    for x,r,k in ((59.28,3.13,0.),(59.64,4.01,.0),(60.19,5.34,.12),(61.02,7.18,.45),
         (62.44,7.26,.49),(64.04,6.69,.41),(64.85,6.09,.31),(65.21,5.56,.18)):
        rr0=r+k*np.cos(CIRCLE*12.)
        A.append(yz(UNIT*rr0[:,None],s*x))
    return loft(A)

def grip():
    A=[]
    for y,w,h,z in ((66.21,18.49,15.19,43.04),(66.66,20.63,17.11,43.05),
      (70.89,21.28,17.57,43.17),(76.31,21.49,17.51,43.33),(86.05,21.82,18.18,43.61),
      (100.64,23.03,19.26,43.73),(113.98,24.95,20.38,43.94),(126.56,25.44,20.98,44.12),
      (138.88,24.61,20.30,44.11),(146.89,21.26,18.82,43.97),(151.22,16.21,15.69,43.80),
      (153.01,12.43,12.87,43.24)):
        A.append(xz(rr(w,h,min(w,h)*.447),y,z=z))
    return loft(A)

def tang():
    A=[]
    for y,w,h,z in ((56.17,14.07,9.47,43.79),(58.58,14.77,10.06,43.93),
         (62.54,15.34,11.17,43.32),(65.53,16.83,13.27,43.25),(66.20,17.92,14.34,43.11),
         (68.44,13.79,11.36,43.13),(75.74,12.48,10.79,43.22),(81.2,9.96,8.57,43.32)):
        A.append(xz(rr(w,h,min(w,h)*.44),y,z=z))
    return loft(A)

def block(x,y,z0,z1,w,h,r):
    A=[]
    for z,t in ((z0,.94),(z0+(z1-z0)*.263,1.),(z1-(z1-z0)*.166,1.),(z1,.95)):
        A.append(xy(rr(w*t,h*t,r*t)+[x,y],z))
    return loft(A)

def parts():
    d={CHEEKS[0]:cheek(-1.),CHEEKS[1]:cheek(1.),BRIDGE:yoke(),RUBBER:lathe(SLEEVE,True),CORE:lathe(HUB,True),
       BEARS[0]:bearing(-1.),BEARS[1]:bearing(1.),AXLE:axle(),CAPS[0]:retainer(-1.),CAPS[1]:retainer(1.),
       TANG:tang(),GRIP:grip(),REST[0]:block(-56.6,49.75,48.83,UP,11.13,12.31,3.58),
       REST[1]:block(56.6,49.75,48.83,UP,11.13,12.31,3.58),KICK:block(0.,137.32,52.12,UP,18.89,15.62,5.02)}
    return d

def solid(n,c,r,m=0.):
    M=bpy.data.materials.new(n);M.use_nodes=True;M.diffuse_color=(*c,1.)
    a=M.node_tree.nodes["Principled BSDF"].inputs
    a["Base Color"].default_value=(*c,1.);a["Roughness"].default_value=r;a["Metallic"].default_value=m
    return M

def finishes(out):
    rng=np.random.default_rng(452117)
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u)
    a=lattice(rng,31);b=lattice(rng,113);d=lattice(rng,389);l=lattice(rng,22)
    tw=np.sin(math.tau*(39*U+.61*l+.83*a+.33*V))+.41*np.sin(math.tau*(84*U+.33*a))
    C={}
    for n,col,h,r in ((FRAME,(.127,.214,.180),.061*a+.046*b,.608),
     (INK,(.108,.179,.157),.033*a+.047*d,.657),(BEECH,(.451,.244,.102),.153*tw+.065*a+.031*b,.538),
     (SOFT,(.164,.113,.065),.066*a+.054*b+.047*d,.788)):
        base=np.array(col,np.float32)[None,None,:]*(1.+h)[...,None]
        C[n]=material(out,n,base,r+.039*a+.024*b,.0031*b+.0012*d,107.)
    for n,c,r,m in ((SILVER,(.495,.458,.363),.388,.67),(AMBER,(.419,.261,.103),.399,.65),
                    (POLY,(.609,.523,.333),.621,.09)):C[n]=solid(n,c,r,m)
    return C

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid source "+n)
    q.materials.append(M);q.uv_layers.new(name="Pollen authored surface").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:f.material_index=0;f.use_smooth=n not in CHEEKS
    q.update()
    o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o);return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from the main checkout")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    S=finishes(out)
    for n,x in parts().items():
        o=mesh(n,x,S[OWN[n]])
        if n in ROLL:o["axle pivot height mm"]=Z
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,name,fmt):
    Q=[s.material for s in o.material_slots]
    if len(Q)!=1 or Q[0] is None or Q[0].name!=name or not o.data.uv_layers or {f.material_index for f in o.data.polygons}!={0}:
        raise ValueError("Missing material or UV "+o.name)
    if fmt=="blend" and name in (FRAME,INK,BEECH,SOFT):
        I=[n.image for n in Q[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(I)<3 or not all(i.packed_file and min(i.size)>=2048 for i in I):raise ValueError("Missing packed finish "+o.name)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());q=e.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);e.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges);tiny=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or tiny or v<=0:raise ValueError(f"Invalid {o.name}: bad_edges={bad}, tiny_faces={tiny}, signed_mm3={v*1.e9:.8f}")
    P=np.asarray([tuple(v.co) for v in b.verts])*1000.;B=BVHTree.FromBMesh(b);b.free()
    return P,B

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(p)*.001,Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def mechanical(M):
    r,A=M[RUBBER];b,B=M[CORE];c,C=M[AXLE]
    if not (101.54<np.ptp(r[:,0])<101.76 and 47.70<np.ptp(r[:,2])<47.85):
        raise ValueError("Ground print width or diameter off scale")
    if not A.overlap(B) or A.overlap(C) or B.overlap(C):raise ValueError("Roller sleeve not fixed to a freely bearing core")
    for s,name,cap,rest,br in zip((-1.,1.),CHEEKS,CAPS,REST,BEARS):
        J=M[name][1];D=M[cap][1];E=M[rest][1];F=M[br][1]
        if not (J.overlap(C) and J.overlap(M[BRIDGE][1]) and J.overlap(E) and
                D.overlap(J) and D.overlap(C) and F.overlap(B)):
            raise ValueError("Frame/axle/parking feet not registered "+name)
        if any(k.overlap(J) for k in (A,B,F)) or F.overlap(C):
            raise ValueError("Swept roller face touches stationary support")
        for dy,dz in ((0.,0.),(-2.68,0.),(2.68,0.),(0.,-2.68),(0.,2.68)):
            p=(s*61.,dy,Z+dz);v=(-s,0.,0.)
            if cast(J,p,v,9.4) is not None or cast(F,p,v,18.2) is not None:
                raise ValueError("Axle pass is obstructed")
    if not M[GRIP][1].overlap(M[TANG][1]) or not M[TANG][1].overlap(M[BRIDGE][1]) or not M[KICK][1].overlap(M[GRIP][1]):
        raise ValueError("Handle, throat or parking heel loose")
    touch=[]
    for x in np.linspace(-49.7,49.7,23):
        q=cast(A,(x,0.,-5.),(0.,0.,1.),12.)
        if q is None or not .744<q[2]<.864:raise ValueError("Ground roller doesn't reach flat film across 100mm")
        touch.append(q[2])
    for n in (*REST,KICK):
        if abs(M[n][0][:,2].max()-UP)>1.e-3:raise ValueError("Inverted feet not coplanar")
    clearance=UP-r[:,2].max()
    if not 7.9<clearance<8.22:raise ValueError("Wet rubber contacts table when parked")
    return len(touch),float(clearance),float(max(touch)-min(touch))

def around(angle):
    return Matrix.Translation((0.,0.,Z*.001))@Matrix.Rotation(angle,4,"X")@Matrix.Translation((0.,0.,-Z*.001))

def audit(out,fmt):
    s=load(out,ASSET,fmt);bpy.context.view_layer.update()
    O={o.name:o for o in s.objects if o.type=="MESH"}
    if set(O)!=set(OWN):raise ValueError("Unexpected relief block prop or missing axis piece")
    M={n:inspect(o,OWN[n],fmt) for n,o in O.items()}
    contact,park,flat=mechanical(M)
    N=0
    for a in np.arange(16)*math.tau/16.:
        K=around(a)
        for n in ROLL:
            o=O[n];p=o.matrix_world.copy();o.matrix_world=K@p
            bpy.context.view_layer.update()
            _,A=inspect(o,OWN[n],fmt)
            if any(A.overlap(M[k][1]) for k in (*CHEEKS,BRIDGE,AXLE,*CAPS)):
                raise ValueError("Roller binds in full turn")
            o.matrix_world=p;bpy.context.view_layer.update()
        N+=1
    removed_checks=0
    for s0,n in zip((-1.,1.),CAPS):
        o=O[n];ref=o.matrix_world.copy()
        for dist in (3.7,7.2,10.5):
            o.matrix_world=Matrix.Translation((s0*dist*.001,0.,0.))@ref
            bpy.context.view_layer.update()
            _,A=inspect(o,OWN[n],fmt)
            if any(A.overlap(M[k][1]) for k in (*CHEEKS,AXLE,*ROLL)):
                raise ValueError("Service retainer does not clear its fixed axle")
            removed_checks+=1
        o.matrix_world=ref;bpy.context.view_layer.update()
    r=dict(status="passed",format=fmt,solids=len(O),free_spin_positions=N,uniform_face_probes=contact,
           retainer_extraction_probes=removed_checks,
           full_span_contact_delta_mm=flat,wet_clearance_when_inverted_mm=park,
           scope="Geometric proof only, without hardness or ink metrology claims.")
    with (out/("h452-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(r,f,indent=2)
    print(json.dumps(r),flush=True)

def demonstration():
    cream=solid("Photo only linen-backed relief base",(.516,.396,.235),.759)
    pink=solid("Photo only muted terra relief printing plate",(.394,.197,.116),.648)
    ink=solid("Photo only semi matte indigo relief ink",(.054,.119,.145),.493)
    pale=solid("Photo only cotton paper reference proof",(.694,.611,.439),.831)
    mesh("Photo only carving-free relief printing base",block(0.,-16.8,.006,4.42,121.7,101.91,6.5),cream)
    mesh("Photo only soft printmaking block",block(0.,-16.8,3.83,5.61,113.5,93.02,4.21),pink)
    # Geometric inked leaf relief; no cutter or carving directions accompany the model.
    S=rr(5.5,69.,2.64)+[.1,-18.1]
    mesh("Photo only inked original stem",loft([xy(S,5.58),xy(S,6.701)]),ink)
    A=np.arange(68)*math.tau/68.;U=np.c_[np.cos(A),np.sin(A)]
    for i in range(8):
        side=(-1.)**i;az=side*.45
        Q=np.c_[np.cos(A),np.sin(A)]
        R=np.array(((math.cos(az),-math.sin(az)),(math.sin(az),math.cos(az))))
        Q=Q*[15.6-abs(3.5-i)*1.62,5.23-abs(3.5-i)*.22]
        Q=Q@R.T+[side*(19.2-abs(4.-i)*.88),-45.92+i*8.66]
        mesh("Photo only raised fern leaf "+str(i),loft([xy(Q*.996+[0.,0.],5.511),xy(Q,6.31),xy(Q*.998,6.693)]),ink)
    mesh("Photo only blank cotton border proof",block(-96.8,-11.72,.01,.382,63.21,83.66,2.42),pale)
    for i in range(7):
        a=np.array([15.32-abs(i-3)*1.59,5.42])
        Q=U*a
        r=(-1)**i;phi=r*.480
        B=np.array(((math.cos(phi),-math.sin(phi)),(math.sin(phi),math.cos(phi))))
        Q=Q@B.T+[-96.7+r*9.85,-37.91+i*8.02]
        mesh("Photo only transferred indigo pigment "+str(i),loft([xy(Q,.374),xy(Q,.417)]),ink)

VIEWS={
 "hero":((.088967,-.190153,.167558),(-.015033,.056847,.026558),.224),
 "use":((.096954,-.241871,.212463),(-.048046,.030129,.014463),.304),
 "detail":((.125,-.102,.082),(.043,.01,.027),.113),
 "rest":((.136370,.191614,.076463),(-.014630,-.050386,.021463),.198)
}

def lights(s):
    L=(
      ((-.196,-.124,.260),6.95,.123,.110,(1.,.898,.774),(0.,.037,.025)),
      ((.228,-.132,.132),4.58,.091,.099,(.885,.946,1.),(.012,.049,.026)),
      ((.152,.211,.237),5.04,.109,.115,(1.,.881,.737),(0.,.052,.033)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    b=s.world.node_tree.nodes["Background"].inputs;b["Color"].default_value=(.122,.137,.122,1.);b["Strength"].default_value=.394
    s.view_settings.exposure=-.185
    G=bpy.data.materials.get("Temporary - matte gray")
    if G:G.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.222,.257,.209,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    s=load(out,ASSET,fmt)
    if view=="use":
        demonstration()
        X=Matrix.Translation((0.,0.,(6.708-(Z-RADIUS))*.001))
        for n in OWN:
            o=s.objects[n];o.matrix_world=X@o.matrix_world
    elif view=="rest":
        X=Matrix.Translation((0.,0.,(UP+.011)*.001))@Matrix.Rotation(math.pi,4,"X")
        for n in OWN:
            o=s.objects[n];o.matrix_world=X@o.matrix_world
    else:
        T=Matrix.Translation((0.,0.,(-(Z-RADIUS)+.011)*.001))
        for n in OWN:
            o=s.objects[n];o.matrix_world=T@o.matrix_world
        if view=="detail":
            n=CAPS[1];o=s.objects[n]
            o.matrix_world=Matrix.Translation((.0105,0.,0.))@o.matrix_world
    c=studio(s);lights(s);p,t,z=VIEWS[view];c.location=p;orient(c,t)
    c.data.type="ORTHO";c.data.ortho_scale=z;c.data.clip_start=.001
    s.render.resolution_x=int(w);s.render.resolution_y=int(w)*3//4;s.render.resolution_percentage=100
    s.cycles.samples=int(spp);s.render.image_settings.file_format="PNG";s.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=sys.argv[sys.argv.index("--")+1:]
    out=directory(a[0]);cmd=a[1]
    if cmd=="build":build(out)
    elif cmd=="audit" and len(a)==3 and a[2] in ("blend","glb"):audit(out,a[2])
    elif cmd=="render" and len(a) in (4,5,6) and a[2] in ("blend","glb") and a[3] in VIEWS:render(out,*a[2:])
    else:raise ValueError(__doc__)
