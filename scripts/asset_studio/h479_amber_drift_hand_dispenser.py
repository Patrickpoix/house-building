"""H479 / Amber Drift, original hand seed dispenser with a dial-equivalent sliding metering gate.
A clear amber palm reservoir, three genuine selectable apertures, positive blank shutoff, and open exit flume.
Category context only: https://www.johnnyseeds.com/tools-supplies/seed-starting-supplies/hand-seed-sower-9136.0.html
Use and geometric tests use only fabricated inert sample beads; not a biological, feed rate or reliability claim.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|load|selector|use [width] [samples]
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

ASSET="H479"
HOP="01 Amber open hopper with real connected throat"
LID="02 Low clear olive lift off lid"
PULL="03 Oiled sage leaf lid pull"
SLIDE="04 Terracotta slide three apertures and solid off state"
KNOB="05 Bronze slide thumb paddle"
LEFT="06 Left longitudinal captive guide"
RIGHT="07 Right longitudinal captive guide"
CHUTE="08 Continuous dished dispensing flume"
AMBER="Translucent warm honey reservoir"
CLEAR="Low tint transmitted lid"
SAGE="Tactile warm olive mineral finish"
CLAY="Terracotta gate micro texture"
BRONZE="Satin golden thumb paddle"
OWN={HOP:AMBER,LID:CLEAR,PULL:SAGE,SLIDE:CLAY,KNOB:BRONZE,LEFT:SAGE,RIGHT:SAGE,CHUTE:SAGE}
A=np.arange(96)*math.tau/96.
UP=np.asarray([0.,0.,1.])
XY=np.c_[np.cos(A),np.sin(A)]
FRONT=np.asarray([1.,0.,0.])
SHIFTS=(22.5,8.,-7.,-17.4)
SIZES=(1.38,2.23,3.36)
Z1=11.91
Z2=12.95
GATE=8.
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

def R(z,x,rx,ry=None,y=0.,w=0.):
    if ry is None:ry=rx
    c,s=XY.T
    return np.c_[x+rx*c*(1.+w*c),y+ry*s*(1.+w*c),np.full(len(A),z)]

def X(d):
    p,f,u=d;B=p[np.asarray(f)];U=.5+np.stack(((B[:,:,0]-.266*B[:,:,2])/136.,(B[:,:,1]+.129*B[:,:,2])/87.),axis=-1)
    return p,f,U.reshape(-1,2)

def hopper():
    E=((13.46,0.,7.47,7.47,.0),(13.78,0.,9.93,8.53,.0),(14.43,-.77,13.56,10.27,.0),
       (16.42,-1.65,18.68,13.19,.071),(19.31,-2.51,24.62,16.34,.068),(23.04,-3.24,29.12,20.31,.062),
       (29.92,-3.88,33.14,23.77,.063),(38.43,-4.10,34.78,24.82,.064),(45.53,-4.11,34.14,24.77,.064),
       (48.57,-4.09,33.89,24.57,.064),(49.15,-4.07,33.48,24.29,.064))
    I=((49.15,-4.07,31.98,22.790,.064),(48.54,-4.09,31.90,22.665,.064),(45.53,-4.11,32.21,22.820,.064),
       (38.43,-4.10,32.81,22.835,.064),(29.92,-3.88,31.211,21.66,.063),
       (23.04,-3.24,27.234,18.31,.062),(19.91,-2.48,22.91,15.28,.060),
       (17.67,-1.59,16.50,11.42,.055),(16.65,-.57,9.64,7.32,.051),
       (15.86,0.,5.08,5.08,.0),(14.61,0.,4.62,4.62,.0),(13.46,0.,4.62,4.62,.0))
    return X(loft([R(z,q,x,y,w=t) for z,q,x,y,t in E+I],True))

def lid():
    Q=((47.38,31.629,22.352),(47.84,31.645,22.376),(48.82,31.631,22.418),
       (49.23,31.583,22.443),(49.23,33.487,24.395),(49.63,33.84,24.63),
       (50.42,33.52,24.36),(51.47,32.64,23.78),(52.46,28.20,21.17),
       (53.23,21.52,16.44),(53.73,13.38,10.59),(53.94,4.61,4.05))
    return X(loft([R(z,-4.065,rx,ry,w=.064) for z,rx,ry in Q]))

def pull():
    E=((53.82,7.88,4.84),(54.10,9.65,5.78),(54.66,10.52,6.41),(55.72,10.86,6.53),
       (56.91,10.62,6.29),(57.99,9.11,5.45),(58.52,6.77,4.70),(58.75,4.39,3.26))
    return X(loft([R(z,-4.60,x,y,w=.067) for z,x,y in E]))

def perimeter(x0,x1,w,z):
    T=np.arange(24)/24.
    return np.r_[np.c_[x0+(x1-x0)*T,np.full(24,-w),np.full(24,z)],
           np.c_[np.full(24,x1),-w+2.*w*T,np.full(24,z)],
           np.c_[x1-(x1-x0)*T,np.full(24,w),np.full(24,z)],
           np.c_[np.full(24,x0),w-2.*w*T,np.full(24,z)]]

def slider():
    P=Stitch();W=8.36
    xs=(-37.1,-30.0,-15.0,-1.,15.,27.,36.71)
    specs={1:(-22.50,SIZES[0]),2:(-8.,SIZES[1]),3:(7.,SIZES[2])}
    for i,(a,b) in enumerate(zip(xs,xs[1:])):
        polygons=[]
        for z in (Z1,Z2):
            Q=perimeter(a,b,W,z)
            if i in specs:
                cx,r=specs[i];t=Q[:,:2]-[cx,0.]
                q=np.c_[t/np.linalg.norm(t,axis=1,keepdims=True)*r+[cx,0.],np.full(len(t),z)]
                P.join(Q,q);polygons.append(q)
            else:P.cap(Q)
        U,V=[perimeter(a,b,W,z) for z in (Z1,Z2)]
        for j in list(range(0,24))+list(range(48,72))+(list(range(72,96)) if i==0 else [])+(list(range(24,48)) if i==len(xs)-2 else []):
            k=(j+1)%len(U);P.face(U[j],U[k],V[k]);P.face(U[j],V[k],V[j])
        if polygons:P.join(*polygons)
    p,f,u=X(P.data());return p+[GATE,0.,0.],f,u

def knob():
    Q=((12.89,2.84,4.60),(13.19,3.06,4.72),(13.68,3.16,4.80),(14.63,3.18,4.77),
       (15.11,3.09,4.60),(15.68,2.51,3.94),(15.94,1.47,1.91))
    return X(loft([R(z,33.04+GATE,x,y,w=-.102) for z,x,y in Q]))

def guide(s):
    K=((8.13,9.37),(8.55,8.94),(10.13,8.63),(11.24,9.45),(11.30,14.02),(10.77,14.56),
       (9.10,15.12),(8.21,14.49),(8.26,13.23),(8.63,13.12),(8.65,11.68),
       (8.02,11.68),(7.76,11.46),(7.75,9.77))
    Q=[np.asarray([(x,y*s,z) for y,z in K]) for x in (-24.42,-23.93,23.39,24.20)]
    # Ear clipping of the nonconvex cross-section leaves the slot genuinely open at both ends.
    P=Stitch()
    for a,b in zip(Q[:-1],Q[1:]):P.join(a,b)
    L=[list(range(len(K))),[]]
    v=np.asarray(K)
    def cross(a,b):return a[0]*b[1]-a[1]*b[0]
    area=sum(cross(v[(i+1)%len(v)]-v[i],-v[i]) for i in range(len(v)));mode=math.copysign(1.,area)
    while len(L[0])>3:
        for ith,j in enumerate(L[0]):
            i=L[0][ith-1];k=L[0][(ith+1)%len(L[0])]
            if mode*cross(v[j]-v[i],v[k]-v[j])<=0.:continue
            if any(all(mode*cross(v[b]-v[a],v[q]-v[a])>=-1.e-10 for a,b in ((i,j),(j,k),(k,i)))
                      for q in L[0] if q not in (i,j,k)):continue
            L[1].append((i,j,k));L[0].pop(ith);break
        else:raise ValueError("Invalid guide cap triangulation")
    L[1].append(tuple(L[0]))
    for T in (Q[0],Q[-1]):
        for i,j,k in L[1]:P.face(T[i],T[j],T[k])
    return X(P.data())

def chute_values(x):
    q=np.clip((x+21.30)/87.4,0.,1.)
    return 8.28-5.35*q+.39*math.sin(2.72*q),8.99+2.61*math.sin(math.pi*q)**1.12-2.64*q,3.31*(1.-.49*q)

def flume():
    Q=[];C,S=XY.T
    for x in np.linspace(-21.30,66.10,144):
        z,w,h=chute_values(x)
        if x<-19.87:w*=.61+.39*(x+21.30)/1.43
        if x>64.63:w*=1.-.32*(x-64.63)/1.47
        Q.append(np.c_[np.full(len(C),x),w*C,z+.83*S+h*(.69*C*C+.31*C**4)])
    return X(loft(Q))

def parts():
    return {HOP:hopper(),LID:lid(),PULL:pull(),SLIDE:slider(),KNOB:knob(),LEFT:guide(-1),RIGHT:guide(1),CHUTE:flume()}

def glass(n,c,tr,ior,r):
    m=solid(n,c,r)
    I=m.node_tree.nodes["Principled BSDF"].inputs
    I["Transmission Weight"].default_value=tr;I["IOR"].default_value=ior
    return m

def material_set(out):
    rng=np.random.default_rng(47996);u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u);a=lattice(rng,23);b=lattice(rng,155);c=lattice(rng,361)
    wave=np.cos(math.tau*(58.*V+.813*a+.121*np.cos(3.23*U)))
    M={}
    for n,col,r,f,h in (
       (SAGE,(.241,.326,.192),.610,.039*a+.057*b+.041*c+.072*wave,.006*b+.0079*c+.0052*wave),
       (CLAY,(.489,.258,.158),.605,.062*a+.058*b+.045*c,.0069*b+.0111*c)):
        M[n]=material(out,n,np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None],r+.028*a+.033*c,h,491.)
    M[AMBER]=glass(AMBER,(.754,.523,.278),.955,1.441,.136)
    M[CLEAR]=glass(CLEAR,(.895,.897,.731),.967,1.455,.105)
    M[BRONZE]=solid(BRONZE,(.537,.346,.164),.437,.652)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Amber Drift texture UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Household hand dispenser with three real aperture choices and positive shutoff. Props never exported."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (SAGE,CLAY):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    if m in (AMBER,CLEAR):
        node=next((x for x in mats[0].node_tree.nodes if x.type=="BSDF_PRINCIPLED"),None)
        if not node or not .927<node.inputs["Transmission Weight"].default_value<=1.:
            raise ValueError("Actual transparent inspection finish was lost: "+o.name)
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=-4 if o.name==SLIDE else 0 if o.name==HOP else 2
    if len(b.verts)-len(b.edges)+len(b.faces)!=g:raise ValueError("A repaired seam or real fastener cavity was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def mechanics(M):
    def hit(n,p,d,l):return cast(M[n][1],p,d,l)
    apertures=[];retained=[];sidefit=[];heightfit=[];lidfit=[];drop=[]
    for j in range(37):
        t=(j+.243)*math.tau/37.;d=np.asarray([math.cos(t),math.sin(t),0.])
        for r in (0.,1.18,2.37,3.63):
            q=np.asarray([0.,0.,46.2])+r*d
            if hit(HOP,q,-UP,32.93) is not None:raise ValueError("Hopper must actually open into one continuous true outlet")
        a=hit(HOP,np.asarray([0.,0.,13.79]),d,6.)
        if a is None or not 4.595<np.linalg.norm(a[:2])<4.64:raise ValueError("True metering outlet changed")
        q=np.asarray([-4.065,0.,48.119]);b=hit(LID,q+37.*d,-d,21.);c=hit(HOP,q,d,37.)
        if b is None or c is None:raise ValueError("True removable lid insert or inner upper hopper missing")
        lidfit.append(float((c-b)@d))
        for i,(s,r) in enumerate(zip(SHIFTS[:3],SIZES)):
            p=np.asarray([GATE-s,0.,(Z1+Z2)/2.])
            a=hit(SLIDE,p,d,4.3)
            p[2]=17.62
            if a is None or abs(float((a-p)@d)-r)>.009:raise ValueError("A true metering bore vanished or size changed")
            if hit(SLIDE,p+(r-.046)*d,-UP,7.1) is not None:raise ValueError("True selected bore is obstructed")
            b=hit(SLIDE,p+(r+.076)*d,-UP,7.1)
            if b is None or abs(b[2]-Z2)>.0034:raise ValueError("Selected plate does not close the boundary of its metering bore")
            apertures.append(float((a-p)@d))
        q=np.asarray([GATE-SHIFTS[3],0.,17.62])+2.964*d
        B=hit(SLIDE,q,-UP,7.1)
        if B is None or abs(B[2]-Z2)>.0034:raise ValueError("Off position contains a leaking bore within the actual outlet footprint")
        retained.append(float(B[2]))
    for x in np.linspace(-17.31,18.91,15):
        for n,s in ((LEFT,-1),(RIGHT,1)):
            d=np.asarray([0.,s,0.]);q=np.asarray([x,0.,12.36])
            a=hit(n,q,d,12.)
            if a is None:raise ValueError("True side rail missing alongside the captured plate")
            sidefit.append(float(a@d)-8.36)
            q=np.asarray([x,s*8.33,12.372])
            b=hit(n,q,UP,1.47);c=hit(n,q,-UP,1.3)
            if b is None or c is None:raise ValueError("Rail is decorative rather than a captive ledge pair")
            heightfit.append([float(b[2]-Z2),float(Z1-c[2])])
    for x in np.linspace(-9.91,60.69,23):
        q=np.asarray([x,.61,13.20]);b=hit(CHUTE,q,-UP,13.2)
        if b is None:raise ValueError("The dispensing path must actually run down the entire flume")
        d=hit(CHUTE,(x,chute_values(x)[1]*.877,13.20),-UP,13.2)
        if d is None or d[2]-b[2]<.74:raise ValueError("The actual flume no longer cups loose inert sample pellets")
        drop.append(float(b[2]))
    if not .211<min(sidefit)<=max(sidefit)<.33 or not all(.090<a<.33 and .20<b<.261 for a,b in heightfit):
        raise ValueError(f"Slider rail noninterference invalid: {min(sidefit),max(sidefit),heightfit[0]}")
    if not .167<min(lidfit)<max(lidfit)<.397 or min(-np.diff(drop))<.04:
        raise ValueError(f"Actual removable cover clearance or one-way falling channel changed: {min(lidfit),max(lidfit),min(-np.diff(drop))}")
    return dict(independent_metering_choices=len(SIZES),true_control_aperture_witnesses=len(apertures),
      metering_bore_radii_mm=list(SIZES),true_off_plane_witnesses=len(retained),actual_guide_side_mm=[min(sidefit),max(sidefit)],
      actual_guide_vertical_mm=heightfit[0],actual_lid_seat_mm=[min(lidfit),max(lidfit)],actual_sloping_flume_stations=len(drop),
      actual_flume_drop_mm=drop[0]-drop[-1],volumetric_flow_simulated=False)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("The eight working parts must remain individually editable")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 101.9<E[0]<104.1 or not 49.2<E[1]<51.1 or not 54.92<E[2]<56.83:
        raise ValueError(f"Original palm dispenser envelope changed: {E}")
    print("H479 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

TURN=np.asarray([[.9763,0.,.2164],[0.,1.,0.],[-.2164,0.,.9763]])
T0=np.asarray([-17.2,1.9,32.70])
def shifted(d,t,R=None):
    p,f,u=d
    return ((p if R is None else p@R.T)+t,f,u)

def pebble(x,y,z,r,i):
    Q=[];a=np.arange(24)*math.tau/24.
    for t in np.linspace(.045,math.pi-.045,15):
        m=1.+.072*np.sin(3*a+i*.45)*math.sin(t)
        Q.append(np.c_[x+r*math.sin(t)*np.cos(a)*m,y+r*math.sin(t)*np.sin(a)*m,
             np.full(len(a),z+r*.763*math.cos(t))])
    return X(loft(Q))

def catch():
    E=((2.73,32.11),(2.87,35.28),(3.51,37.42),(4.97,39.19),(6.68,39.70),
       (7.57,38.73),(7.65,36.18),(7.13,34.43),(6.46,32.10),(6.00,25.36))
    return X(loft([R(z,57.68,r,.62*r,y=.70) for z,r in E]))

def pellet_staging(hopper_geometry):
    v,f,_=hopper_geometry;T=v[np.asarray(f)]
    L=T[:,:,:2].min(axis=1);H=T[:,:,:2].max(axis=1)
    def floor(x,y):
        q=np.asarray([x,y]);K=T[np.all(L<=q+1.e-8,axis=1)&np.all(H>=q-1.e-8,axis=1)]
        a,b,c=K[:,0],K[:,1],K[:,2];A=b-a;B=c-a;D=q-a[:,:2]
        det=A[:,0]*B[:,1]-B[:,0]*A[:,1]
        good=abs(det)>1.e-8
        if not good.any():return None
        A=A[good];B=B[good];D=D[good];a=a[good];det=det[good]
        u=(D[:,0]*B[:,1]-D[:,1]*B[:,0])/det
        w=(A[:,0]*D[:,1]-A[:,1]*D[:,0])/det
        Q=a[:,2]+u*A[:,2]+w*B[:,2]
        ok=(u>=-1.e-9)&(w>=-1.e-9)&(u+w<=1.+1.e-9)
        return None if not ok.any() else float(Q[ok].max())
    rng=np.random.default_rng(479737);D={}
    for i in range(11):
        for j in range(9):
            x=(i-5)*2.89+(j%2)*1.445-3.45+rng.uniform(-.12,.12)
            y=(j-4)*2.85+rng.uniform(-.12,.12)
            if math.hypot(x,y)<5.94 or ((x+3.45)/16.15)**2+(y/12.55)**2>.981:continue
            r=float(rng.uniform(.678,1.124));f=floor(x,y)
            pn=[floor(x+r*.692*math.cos(t),y+r*.692*math.sin(t)) for t in np.linspace(0.,math.tau,9,endpoint=False)]
            if f is None or any(q is None for q in pn):continue
            z=max(f+r*.763,max(pn)+r*.529)+.042
            D[f"Inert test pellet in hopper {i:02}-{j:02}"]=(pebble(x,y,z,r,3*j+i), "PELLET")
    return D

def stage_data(v,P):
    Q={}
    for n,d in P.items():
        if v=="load" and n in (LID,PULL):d=shifted(d,(22.1,43.4,-44.7))
        if v=="selector" and n in (SLIDE,KNOB):d=shifted(d,(-7.9,-29.2,1.9))
        if v=="use":d=shifted(d,T0,TURN)
        Q[n]=(d,OWN[n])
    if v in ("load","use"):
        for n,(d,k) in pellet_staging(P[HOP]).items():
            Q[n]=(shifted(d,T0,TURN) if v=="use" else d,k)
    if v=="use":
        Q["Separate inert sample catch plate"]=(catch(),"DISH")
        for i,x in enumerate((12.7,18.1,26.4,33.3,39.12,49.3,58.49,64.45)):
            z,w,h=chute_values(x);q=pebble(x,-.37*(i%2),z+.83+.72,.92,i)
            Q[f"Inert sample pellet on the open flume {i+1}"]=(shifted(q,T0,TURN),"PELLET")
        for i in range(6):
            q=pebble(50.1+i*3.89,-2.1+3.7*(i%3),6.67,.95,i)
            Q[f"Inert sample pellet in the dish {i+1}"]=(q,"PELLET")
    return Q

VIEWS={
 "hero":((.159,-.286,.299),(.010,.000,.024),.145,4,5),
 "load":((.160,-.221,.338),(.008,.017,.023),.168,4,5),
 "selector":((.097,-.226,.344),(.007,-.011,.022),.159,4,5),
 "use":((.151,-.337,.323),(.026,.002,.044),.202,4,5)
}

def stage(s,v):
    if v=="hero":return
    M={OWN[n]:s.objects[n].data.materials[0] for n in OWN}
    if v in ("load","use"):M["PELLET"]=solid("Photo only inert muted claret sample pellets",(.177,.073,.048),.689)
    if v=="use":M["DISH"]=solid("Photo only oaty ceramic sample catch plate",(.486,.395,.265),.699)
    for n in OWN:s.objects[n].hide_render=True
    for n,(d,k) in stage_data(v,parts()).items():mesh("Photo only "+v+" "+n,d,M[k])

def lights(s,v):
    L=(
      ((-.395,-.364,.392),51.5,.304,.415,(1.,.897,.748),(-.029,-.012,.027)),
      ((.431,-.145,.332),21.8,.239,.315,(.907,.945,1.),(.018,-.003,.026)),
      ((.247,.379,.514),47.8,.245,.414,(1.,.904,.769),(-.02,.017,.034)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.126,.136,.122,1.);B["Strength"].default_value=.292
    s.view_settings.exposure=-.276
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.233,.243,.208,1.)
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
