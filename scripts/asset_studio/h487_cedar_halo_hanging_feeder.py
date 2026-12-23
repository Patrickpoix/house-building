"""H487 / Cedar Halo, original ordinary hanging fly-through bird feeder.
A warm cedar oval gallery, sage convex rain-cover form and removable terracotta-colored perforated platform.
Category appearance only: https://www.perkypet.com/perky-pet-hanging-tray-bird-feeder-50170
Decorative inert granules only in photos. No live birds, animal health, rain, food, capacity or suspension safety claims.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|tray|perch|feed [width] [samples]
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

ASSET="H487"
TRAY="01 Independent terracotta tray with true drain openings"
FRAME="02 Continuous warm cedar open perimeter frame"
LEGS=tuple(f"{i+1:02d} sculpted solid cedar canopy stand" for i in range(2))
ROOF="03 Soft convex sage weather cover"
MOUNT="04 Rounded external eye seat"
EYE="05 True closed bronze suspension eye"
CLAY="Burnished warm clay liner"
CEDAR="Honey cedar subtle natural long grain"
MOSS="Dark aloe sage slightly coated canopy"
BRASS="Mellow bronze display hanging eye"
OWN={TRAY:CLAY,FRAME:CEDAR,**dict.fromkeys(LEGS,CEDAR),ROOF:MOSS,MOUNT:BRASS,EYE:BRASS}
NU=36
NV=4
HOLES=NU*NV
A=np.arange(144)*math.tau/144.
AT=np.arange(NU*2)*math.tau/(NU*2)
UP=np.asarray([0.,0.,1.])
S8=np.asarray(((0.,0.),(.5,0.),(1.,0.),(1.,.5),(1.,1.),(.5,1.),(0.,1.),(0.,.5)))
RS=(.207,.387,.558,.727,.931)
BASE0=6.91
BASE1=9.22
CORN=((-1,0),(1,0))
FITZ=.48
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
    W=.5+np.stack(((K[:,:,0]+.13*K[:,:,2])/321.,(K[:,:,1]-.17*K[:,:,2])/274.),axis=-1)
    return p,f,W.reshape(-1,2)

def circle(z,w,h,a=A,cx=0.,cy=0.,t=0.):
    v=1.+t*(.749*np.cos(3*a+.141)+.251*np.sin(5*a-.27))
    return np.c_[cx+w*v*np.cos(a),cy+h*v*np.sin(a),np.full(len(a),z)]

def xy(a,r):
    return np.stack((105.81*r*np.cos(a),75.33*r*np.sin(a)),axis=-1)

def point(i,j):
    return xy((i+.5)*math.tau/NU,(RS[j]+RS[j+1])*.5)

def tray():
    C=Stitch()
    for j in range(NV):
        r=RS[j+1]-RS[j]
        for i in range(NU):
            T=((i+S8[:,0])%NU)*math.tau/NU
            a=xy(T,RS[j]+r*S8[:,1]);p=point(i,j)
            K=a-p;Q=p+(1.393+.052*j)*K/np.linalg.norm(K,axis=1,keepdims=True)
            I=[]
            for z in (BASE0,BASE1):
                U=np.c_[a,np.full(len(a),z)];V=np.c_[Q,np.full(len(Q),z)]
                C.join(U,V);I.append(V)
            C.join(*I)
    for z in (BASE0,BASE1):
        q=xy(AT,RS[0]);C.cap(np.c_[q,np.full(len(q),z)])
    P=((BASE0,105.81*RS[-1],75.33*RS[-1]),(7.091,100.89,71.58),(7.76,104.96,74.71),
       (9.26,107.33,76.11),(12.09,108.66,77.24),(15.63,110.06,78.07),(19.34,110.76,78.72),
       (21.05,110.56,78.66),(21.65,110.02,78.06),(21.71,109.38,77.41),(20.94,107.95,76.62),
       (18.92,107.58,75.89),(14.91,106.32,74.76),(11.02,103.06,73.01),(9.54,100.29,71.51),
       (BASE1,105.81*RS[-1],75.33*RS[-1]))
    Q=[circle(z,w,h,AT) for z,w,h in P]
    for a,b in zip(Q[:-1],Q[1:]):C.join(a,b)
    p,f,u=uv(C.data());return p+[0.,0.,FITZ],f,u

def frame():
    P=((3.51,108.65,77.82),(3.36,113.29,81.09),(3.92,117.44,84.31),
       (5.17,120.55,86.91),(7.17,121.73,88.03),(10.27,122.34,88.21),(13.29,121.67,87.55),
       (15.33,119.34,85.24),(16.10,116.83,83.21),(15.89,112.19,80.02),(15.39,110.72,79.11),
       (13.72,109.87,78.24),(10.91,108.00,76.88),(8.91,106.56,75.77),
       (7.71,104.99,74.91),(7.64,101.42,72.73),(7.33,99.08,70.86),(5.61,99.51,70.94),
       (4.37,103.17,73.42))
    return uv(loft([circle(z,x,y) for z,x,y in P],True))

def leg(s,t):
    P=((13.27,116.89,4.07,7.41),(14.39,116.99,4.36,7.96),(18.79,117.76,4.33,8.08),
       (26.61,118.83,4.27,7.79),(48.36,120.12,3.89,6.43),(73.39,120.85,3.61,6.11),
       (98.48,119.33,3.92,6.48),(122.07,118.33,4.03,7.27),
       (142.23,119.09,4.37,7.69),(145.26,120.42,4.49,7.96))
    Q=[circle(z,x,y,cx=s*a) for z,a,x,y in P]
    R=Q[-1].copy();r=np.hypot(R[:,0]/135.54,R[:,1]/96.54)
    R[:,2]=roof_z(r)-4.26
    Q.append(R);return uv(loft(Q))

def roof_z(f):
    return 178.90-31.7*f**1.70

def canopy():
    Q=[]
    for f in np.linspace(.039,1.0,65)[::-1]:
        z=roof_z(f)-4.634
        Q.append(circle(z,135.54*f,96.54*f,t=.011*f))
    Q=Q[::-1]
    Q.extend(circle(z,x,y,t=.011) for z,x,y in ((143.66,135.97,97.22),(145.12,136.38,97.48),
       (146.66,135.78,96.81),(147.20,135.54,96.54)))
    for f in np.linspace(.987,.033,65):
        Q.append(circle(roof_z(f),135.54*f,96.54*f,t=.011*f))
    return uv(loft(Q))

def mount():
    Q=((178.23,6.91,5.31),(178.60,8.10,6.72),(179.21,8.74,7.21),(181.04,8.91,7.27),
       (182.91,8.73,6.93),(185.22,6.78,5.49),(186.39,5.21,4.45),(186.79,3.98,3.50))
    return uv(loft([circle(z,w,h) for z,w,h in Q]))

def eye():
    R=[]
    q=np.arange(48)*math.tau/48.
    for a in np.arange(160)*math.tau/160.:
        x,z=14.43*math.cos(a),204.62+19.63*math.sin(a)
        e=np.asarray([math.cos(a)/14.43,0.,math.sin(a)/19.63]);e/=np.linalg.norm(e)
        R.append(np.asarray([x,0.,z])+2.08*np.cos(q)[:,None]*e[None,:]+np.c_[np.zeros(len(q)),2.22*np.sin(q),np.zeros(len(q))])
    return uv(loft(R,True))

def parts():
    return {TRAY:tray(),FRAME:frame(),ROOF:canopy(),MOUNT:mount(),EYE:eye(),**{n:leg(*s) for n,s in zip(LEGS,CORN)}}

def material_set(out):
    rng=np.random.default_rng(487608);u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u);a=lattice(rng,19);b=lattice(rng,93);c=lattice(rng,241);d=lattice(rng,661)
    gr=np.cos(math.tau*(97.3*V+.712*a+.187*np.sin(4.22*U)+.137*b))
    x=np.cos(math.tau*(193.*V+.428*a+.21*c))
    M={}
    for n,col,r,f,h in (
       (CEDAR,(.435,.241,.117),.582,.139*gr+.055*x+.076*a+.053*b+.032*d,.011*gr+.0077*x+.0094*c),
       (MOSS,(.212,.303,.169),.584,.046*a+.034*b+.083*c+.048*d,.0098*b+.0132*c+.0082*d),
       (CLAY,(.418,.208,.134),.661,.055*a+.050*b+.074*c+.030*d,.0117*b+.0169*c+.011*d)):
        M[n]=material(out,n,np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None],r+.032*a+.037*c,h,491.)
    M[BRASS]=solid(BRASS,(.513,.337,.172),.442,.682)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Cedar Halo authored finish").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Hanging fly-through bird feeder with removable perforated insert. No food, animals or hanging load modeled in the archive."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (CEDAR,MOSS,CLAY):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=-2*HOLES+2 if o.name==TRAY else 0 if o.name in (FRAME,EYE) else 2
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
    holes=[];floor=[];carrier=[];shade=[];air=[];loop=[]
    for i in range(NU):
        for j in range(NV):
            x,y=point(i,j);q=np.asarray([x,y,BASE1+FITZ+3.])
            for dx,dy in ((0.,0.),(.872,.011),(-.62,.649)):
                a=q+[dx,dy,0.]
                if hit(TRAY,a,-UP,7.52) is not None or hit(FRAME,a,-UP,12.) is not None:
                    raise ValueError("A genuine tray opening or its clear support route was blocked")
                holes.append(1)
            p=q+[1.971,.443,0.]
            a=hit(TRAY,p,-UP,5.)
            if a is None or not BASE1+FITZ-.004<a[2]<BASE1+FITZ+.004:
                raise ValueError("The solid seed tray floor has disappeared between actual openings")
            floor.append(float(a[2]))
    for j in range(52):
        t=(j+.213)*math.tau/52.;d=np.asarray([math.cos(t),math.sin(t),0.])
        p=np.asarray([0.,0.,14.911])
        a=hit(TRAY,p+134.89*d,-d,64.);b=hit(FRAME,p,d,135.)
        if a is None or b is None or not .433<(b-a)@d<2.588:
            raise ValueError(f"Actual removable liner and separate frame gap is invalid {t,a,b}")
        carrier.append(float((b-a)@d))
    for x in np.linspace(-78.9,79.37,13):
        for y in np.linspace(-54.2,54.7,9):
            p=np.asarray([x,y,188.4]);q=hit(ROOF,p,-UP,59.)
            u=hit(ROOF,[x,y,125.6],UP,62.0)
            if q is None or u is None or not 4.535<q[2]-u[2]<4.748:
                raise ValueError("The genuine continuous canopy has lost thickness above the serving area")
            shade.append(float(q[2]-u[2]))
    for x in np.linspace(-79.71,79.82,21):
        for z in (37.89,57.31,80.75,106.41,132.84):
            p=np.asarray([x,-95.3,z])
            if any(hit(n,p,np.asarray([0.,1.,0.]),190.6) is not None for n in OWN):
                raise ValueError("The actual fly-through access is occluded by a wall or center post")
            air.append(1)
    for x in np.linspace(-9.28,9.24,17):
        for z in (195.41,201.94,208.52,214.44):
            p=np.asarray([x,-12.7,z])
            if hit(EYE,p,np.asarray([0.,1.,0.]),25.4) is not None:
                raise ValueError("The suspension eye was filled")
            loop.append(1)
    return dict(real_liner_holes=HOLES,available_hole_rays=len(holes),solid_platform_witnesses=len(floor),
       liner_perimeter_contact_none_mm=[min(carrier),max(carrier)],true_canopy_thickness_mm=[min(shade),max(shade)],
       physical_canopy_witness_rays=len(shade),open_feeding_galleries=len(air),open_suspension_eye_rays=len(loop),
       real_load_or_wildlife_response_simulated=False)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Original removable fly-through feeder inventory changed")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 270.1<E[0]<276.2 or not 193.4<E[1]<197.5 or not 222.1<E[2]<224.2:
        raise ValueError(f"Original fly-through feeder extent changed: {E}")
    print("H487 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def placed(d,t):
    p,f,u=d;return p+np.asarray(t),f,u

def pellet(x,y,r,i):
    a=np.arange(24)*math.tau/24.;R=[]
    q=1.+.132*np.sin(3*a+.43*i)+.071*np.cos(5*a+.35*i)
    for t in np.linspace(.083,math.pi-.083,14):
        R.append(np.c_[x+r*math.sin(t)*np.cos(a)*q,y+r*.741*math.sin(t)*np.sin(a)*q,
           np.full(len(a),BASE1+FITZ+r*.481+r*.452*math.cos(t))])
    return uv(loft(R))

def photos():
    rng=np.random.default_rng(48729)
    centers=np.array([point(i,j) for i in range(NU) for j in range(NV)])
    D={}
    for j in range(12):
        for i in range(19):
            x=-83.5+i*9.37+(j%2)*3.83+rng.uniform(-.362,.362)
            y=-51.12+j*9.1+rng.uniform(-.374,.374)
            if (x/85.0)**2+(y/57.14)**2>1.:continue
            k=(i*7+j*3)%6
            if k in (2,3):continue
            r=float(rng.uniform(1.58,2.78))
            if min(np.linalg.norm(centers-[x,y],axis=1))<r+1.54:continue
            n=f"Inert display granule {i+1:02}-{j+1:02}"
            D[n]=(pellet(x,y,r,3*i+j),("LIGHT","RUSSET","DARK")[k%3])
    return D

def stage_data(v,P):
    D={n:(d,OWN[n]) for n,d in P.items()}
    if v=="tray":D[TRAY]=(placed(P[TRAY],(12.82,-177.9,25.7)),CLAY)
    if v=="feed":D.update(photos())
    return D

VIEWS={
    "hero":((.261,-.493,.387),(.000,.000,.112),.403,6,5),
    "tray":((.210,-.473,.464),(.016,-.077,.094),.500,5,4),
    "perch":((.197,-.366,.215),(.010,-.020,.039),.276,3,4),
    "feed":((.213,-.462,.377),(.002,-.007,.099),.412,6,5)
}
def stage(s,v):
    if v not in ("tray","feed"):return
    M={m:s.objects[n].data.materials[0] for n,m in OWN.items()}
    if v=="feed":
        for n,c in (("LIGHT",(.515,.350,.182)),("RUSSET",(.342,.158,.085)),("DARK",(.143,.089,.054))):
            M[n]=solid("Photo only inert display grain "+n,c,.803)
    for n in OWN:s.objects[n].hide_render=True
    for n,(d,k) in stage_data(v,parts()).items():mesh("Photo only "+v+" "+n,d,M[k])

def lights(s,v):
    L=(
      ((-.395,-.364,.392),76.0,.304,.415,(1.,.897,.748),(-.029,-.012,.027)),
      ((.431,-.145,.332),26.5,.239,.315,(.907,.945,1.),(.018,-.003,.026)),
      ((.247,.379,.514),53.7,.245,.414,(1.,.904,.769),(-.02,.017,.034)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.126,.136,.122,1.);B["Strength"].default_value=.292
    s.view_settings.exposure=-.276
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.217,.208,.170,1.)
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
