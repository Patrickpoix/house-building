"""H453 / Alder Palm, original handheld ball-cage baren for transferring relief prints.
Distinct from an inking brayer: the coplanar spherical contact array burnishes the back of paper.
Class: https://art-design-glossary.musabi.ac.jp/baren/ and
https://www.speedballart.com/speedball-baren/
Appearance, geometric bearing capture and editable pose only; no pressure, wear or fabrication claims.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|underside|detail|use [px] [spp]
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

ASSET="H453"
CAGE="01 Open thirty-seven pocket bearing cage"
LID="02 Recessed backer and captured bearing ceiling"
RIM="03 Ink-free celadon service band"
WOOD="04 Warm rounded alder dome"
GRIP="05 Dark sculpted walnut palm bridge"
PAD="06 Woven sesame thumb cushion"
BOLTS=("07 Left bronze handle peg","08 Right bronze handle peg")
SEAL=tuple(f"09 Brass crown fastener {j+1}" for j in range(3))
BALLS=tuple(f"B{j+1:02d} Independently retained pressure sphere" for j in range(37))
CLAY="Smoke brass nylon bearing cage"
CEL="Muted deep celery circumferential band"
BASE="Warm toasted alder oil"
TOUCH="Dark russet brittle-free walnut sheen"
FLAX="Dry sesame handgrip texture"
METAL="Low-glare stainless rolling contacts"
CROWN="Oil brushed bronze crown pegs"
BACK="Soft matte charcoal backing carrier"
OWN={CAGE:CLAY,LID:BACK,RIM:CEL,WOOD:BASE,GRIP:TOUCH,PAD:FLAX,
     **{n:CROWN for n in (*BOLTS,*SEAL)},**{n:METAL for n in BALLS}}
R=3.580
ZC=3.607
GROOVES=(17.20,31.27,45.34)
OFF=(0.,math.radians(4.0),math.radians(-5.0))
STEP=math.tau/12.
ZA=1.36
ZB=7.22
PHI=np.arange(84)*math.tau/84.
UNIT=np.c_[np.cos(PHI),np.sin(PHI)]
SOCKET=((ZA,3.038),(1.613,3.145),(2.083,3.456),(2.940,3.778),
        (4.983,3.796),(6.947,3.849),(ZB,3.924))
LIDSEC=((7.319,0.00),(7.319,50.16),(7.282,51.49),(6.932,52.43),
        (6.961,53.70),(7.758,54.43),(9.297,54.49),(10.796,53.97),(11.02,52.71))

class Stitch:
    def __init__(self,uv="disk"):
        self.P=[];self.F=[];self.U=[];self.I={};self.uv=uv
    def face(self,*pp):
        ix=[]
        for p in pp:
            x,y,z=q=tuple(round(float(v),8) for v in p)
            if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
            ix.append(self.I[q])
            if self.uv=="grip":u,v=.5+x/103.,.5+y/30.
            else:u,v=.5+x/116.,.5+y/116.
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

def axis(R0,cycle=False,x=0.,y=0.,tooth=0.):
    A=[]
    for z,w in R0:
        r=w+tooth*np.cos(PHI*12.)*np.clip((w-3.)/5.,0.,1.)
        A.append(xy(UNIT*r[:,None]+[x,y],z))
    return loft(A,cycle)

def rr(w,h,r):
    P=[]
    for j,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(j*math.pi/2,(j+1)*math.pi/2,17)
        P.extend(np.c_[x*(w/2-r)+r*np.cos(t),y*(h/2-r)+r*np.sin(t)])
    return np.asarray(P)

def sector(j,r0,r1,n=14):
    a=(j-.5)*STEP;b=(j+.5)*STEP
    t=np.linspace(a,b,n,endpoint=False);u=np.linspace(b,a,n,endpoint=False)
    m=np.linspace(r0,r1,n,endpoint=False);q=np.linspace(r1,r0,n,endpoint=False)
    return np.r_[np.c_[r0*np.cos(t),r0*np.sin(t)],np.c_[m*math.cos(b),m*math.sin(b)],
                 np.c_[r1*np.cos(u),r1*np.sin(u)],np.c_[q*math.cos(a),q*math.sin(a)]]

def center(i,j):
    a=j*STEP+OFF[i];return np.array([GROOVES[i]*math.cos(a),GROOVES[i]*math.sin(a)])

def sites():
    return np.r_[[[0.,0.]],np.asarray([center(i,j) for i in range(3) for j in range(12)])]

def cage():
    B=Stitch()
    rad=(8.06,24.42,38.89,52.86)
    edges=[]
    for j in range(12):edges.extend(sector(j,rad[0],rad[1])[:14])
    right=np.asarray(edges)
    phi=right/rad[0]
    central=[xy(phi*r,z) for z,r in SOCKET]
    B.join(xy(right,ZA),central[0])
    for a,b in zip(central[:-1],central[1:]):B.join(a,b)
    B.join(central[-1],xy(right,ZB))
    for i,(r0,r1) in enumerate(zip(rad[:-1],rad[1:])):
        for j in range(12):
            p=sector(j,r0,r1)
            C=center(i,j);e=p-C;e=e/np.linalg.norm(e,axis=1)[:,None]
            F=xy(p,ZA);Q=xy(p,ZB)
            D=[xy(e*r+C,z) for z,r in SOCKET]
            B.join(F,D[0])
            for p1,q1 in zip(D[:-1],D[1:]):B.join(p1,q1)
            B.join(D[-1],Q)
            if i==2:
                for k in range(28,42):
                    h=k+1;B.face(F[k],Q[k],Q[h]);B.face(F[k],Q[h],F[h])
    return B.data()

def lid():
    # Recessed interior ceiling at z7.319; only the outer snap shoulder overlaps the cage.
    r=[xy(UNIT*q,z) for z,q in LIDSEC[1:]]
    return loft(r)

def rim():
    return axis(((4.88,52.31),(4.72,53.38),(5.16,54.08),(6.32,54.85),(8.70,55.09),
            (10.37,54.93),(11.41,54.01),(11.62,53.16),(10.73,52.93),(8.82,52.72),
            (6.30,52.43),(4.89,52.31)),True)

def wood():
    return axis(((9.59,52.92),(9.96,54.41),(11.31,56.42),(13.14,57.68),(15.58,57.78),
         (16.86,57.01),(18.23,55.01),(19.63,51.29),(20.86,46.94),(21.58,41.78),
         (22.11,37.49),(22.42,29.84),(22.53,21.91)))

def bar():
    A=[]
    for x,y,z,w,h in ((-47.14,.15,21.92,14.3,10.5),(-46.08,.12,23.21,20.45,12.10),
        (-43.1,.12,26.66,24.58,13.88),(-39.24,.08,31.82,25.07,15.13),(-35.91,.04,38.00,24.26,15.31),
        (-31.13,.02,43.80,23.16,15.10),(-25.28,-.01,47.44,22.73,14.44),(-17.51,-.05,49.86,23.11,13.73),
        (-8.50,-.12,50.97,24.01,13.55),(0.,-.18,51.15,24.70,13.55),(8.50,-.18,50.97,24.46,13.53),
        (17.51,-.17,49.86,23.72,13.73),(25.28,-.10,47.44,22.88,14.46),(31.13,-.06,43.80,23.51,15.12),
        (35.91,-.02,38.,24.49,15.25),(39.24,.01,31.82,25.18,15.11),(43.1,.04,26.66,24.28,13.84),
        (46.08,.05,23.21,20.67,12.11),(47.14,.06,21.92,14.48,10.47)):
        Q=rr(w,h,min(w,h)*.432);A.append(np.c_[np.full(len(Q),x),y+Q[:,0],z+Q[:,1]])
    return loft(A,False,"grip")

def cushion():
    A=[]
    for w,h,r,z in ((36.2,19.07,7.88,56.23),(37.52,20.64,8.66,56.91),(37.61,20.52,8.65,58.09),
                   (35.6,18.93,8.09,58.94),(32.8,16.88,7.66,59.10)):
        Q=rr(w,h,r)
        A.append(xy(Q,z-.00492*Q[:,0]**2-.0155*Q[:,1]**2))
    return loft(A,False,"grip")

def ball(x,y):
    S=Stitch()
    n=30
    # Vertex counts are intentionally bounded; there is no fake normal-map bearing.
    Q=np.arange(70)*math.tau/70.
    U=np.c_[np.cos(Q),np.sin(Q)];A=[]
    for t in np.linspace(-math.pi/2,math.pi/2,n+1)[1:-1]:
        A.append(xy(R*math.cos(t)*U+[x,y],ZC+R*math.sin(t)))
    for a,b in zip(A[:-1],A[1:]):S.join(a,b)
    for j in range(len(U)):
        k=(j+1)%len(U)
        S.face((x,y,ZC-R),A[0][j],A[0][k])
        S.face((x,y,ZC+R),A[-1][j],A[-1][k])
    return S.data()

def parts():
    D={CAGE:cage(),LID:lid(),RIM:rim(),WOOD:wood(),GRIP:bar(),PAD:cushion()}
    for n,x in zip(BOLTS,(-43.13,43.13)):
        D[n]=axis(((19.11,3.59),(19.67,3.72),(23.48,3.77),(24.37,4.29),(25.19,4.29),(25.61,3.97)),x=x,y=.38)
    for j,n in enumerate(SEAL):
        a=math.pi/10+j*math.tau/3
        D[n]=axis(((11.11,2.61),(12.16,2.98),(14.33,3.38),(15.08,3.23),(15.32,2.85)),
             x=54.2*math.cos(a),y=54.2*math.sin(a))
    for n,(x,y) in zip(BALLS,sites()):D[n]=ball(x,y)
    return D

def solid(n,c,r,m=0.):
    M=bpy.data.materials.new(n);M.use_nodes=True;M.diffuse_color=(*c,1.)
    q=M.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1.);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return M

def finishes(out):
    rng=np.random.default_rng(453038)
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u)
    a=lattice(rng,29);b=lattice(rng,127);c=lattice(rng,375);p=lattice(rng,21)
    grain=np.sin(math.tau*(38*V+.53*a+.52*p+.18*U))+.45*np.sin(math.tau*(87*V+.42*a))
    cord=np.sin(math.tau*U*112.)*np.cos(math.tau*V*62.)
    D={}
    for n,col,r,f in ((BASE,(.479,.290,.129),.548,.16*grain+.063*a+.023*c),
        (TOUCH,(.263,.112,.048),.551,.171*grain+.071*a+.033*c),
        (FLAX,(.489,.334,.152),.763,.105*cord+.070*a+.024*b),
        (CEL,(.152,.238,.179),.631,.063*a+.044*b+.041*c)):
        A=np.array(col,np.float32)[None,None,:]*(1.+f)[...,None]
        D[n]=material(out,n,A,r+.04*a+.029*b,(.0102*cord if n==FLAX else .0079*grain if n in (BASE,TOUCH) else .004*b)+.0011*c,118.)
    for n,c,r,m in ((BACK,(.083,.121,.109),.746,0.),(CLAY,(.270,.185,.108),.648,.10),
        (METAL,(.457,.434,.359),.436,.74),(CROWN,(.449,.277,.119),.431,.67)):
        D[n]=solid(n,c,r,m)
    return D

def mesh(n,d,M,pivot=(0,0,0)):
    P,F,U=d;p=np.asarray(pivot)
    q=bpy.data.meshes.new(n);q.from_pydata(((P-p)*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Alder Palm authored UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:f.material_index=0;f.use_smooth=n!=CAGE
    q.update()
    o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o);o.location=p*.001
    return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from project root")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    M=finishes(out);P={n:(x,y,ZC) for n,(x,y) in zip(BALLS,sites())}
    for n,d in parts().items():
        o=mesh(n,d,M[OWN[n]],P.get(n,(0,0,0)))
        if n in P:o["independent rolling center"]=tuple(float(a) for a in P[n])
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                         export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    Q=[s.material for s in o.material_slots]
    if len(Q)!=1 or Q[0] is None or Q[0].name!=m or not o.data.uv_layers or {f.material_index for f in o.data.polygons}!={0}:
        raise ValueError("Invalid finish or UV "+o.name)
    if fmt=="blend" and m in (BASE,TOUCH,FLAX,CEL):
        im=[n.image for n in Q[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(im)<3 or not all(i.packed_file and min(i.size)>=2048 for i in im):
            raise ValueError("Missing packed PBR "+o.name)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());q=e.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);e.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges);small=sum(f.calc_area()<1.e-14 for f in b.faces)
    vol=b.calc_volume(signed=True)
    if bad or small or vol<=0.:raise ValueError(f"Invalid {o.name}: edges={bad} tiny_faces={small} signed_mm3={vol*1.e9:.8f}")
    P=np.asarray([tuple(v.co) for v in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(p)*.001,Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def mechanical(M):
    C,T=M[CAGE];L,U=M[LID];E=M[RIM][1];W=M[WOOD][1];H=M[GRIP][1]
    if not 105.64<np.ptp(C[:,0])<105.79 or not 115.47<np.ptp(M[WOOD][0][:,0])<115.68:
        raise ValueError("Disk pressure footprint missed")
    if not T.overlap(E) or not E.overlap(U) or not U.overlap(W) or not W.overlap(H) or not H.overlap(M[PAD][1]):
        raise ValueError("Cage, backer, shell or palm bridge loose")
    if not all(M[n][1].overlap(W) and M[n][1].overlap(H) for n in BOLTS) or not all(M[n][1].overlap(W) for n in SEAL):
        raise ValueError("Fastener not physically registered")
    out=[];mouths=[];ceil=[]
    for n,(x,y) in zip(BALLS,sites()):
        P,B=M[n];p=P[:,2].min();q=P[:,2].max()
        if B.overlap(T) or B.overlap(U) or not .025<p<.029 or not 7.183<q<7.197:
            raise ValueError("Sphere not free and aligned "+n)
        out.append(p)
        for u,v in ((0.,0.),(-2.46,0.),(2.46,0.),(0.,-2.46),(0.,2.46)):
            if cast(T,(x+u,y+v,.0),(0.,0.,1.),7.23) is not None:raise ValueError("Cage pocket is obstructed")
        r=cast(T,(x,y,1.394),(1.,0.,0.),4.2)
        if r is None or not 3.02<r[0]-x<3.085:
            raise ValueError("Bottom opening won't retain rolling member")
        c=cast(U,(x,y,6.98),(0.,0.,1.),1.01)
        if c is None or not .12<c[2]-q<.144:raise ValueError("Backing doesn't capture sphere")
        mouths.append(float(r[0]-x));ceil.append(float(c[2]-q))
    reach=[]
    for x in (-19.0,0.,19.0):
        a=cast(W,(x,0.,22.8),(0.,0.,-1.),25.)
        b=cast(H,(x,0.,23.2),(0.,0.,1.),45.)
        if a is None or b is None or b[2]-a[2]<17.:
            raise ValueError("Finger clearance under bridge disappeared")
        reach.append(float(b[2]-a[2]))
    return len(out),float(max(out)-min(out)),(min(mouths),max(mouths)),(min(ceil),max(ceil)),min(reach)

def audit(out,fmt):
    s=load(out,ASSET,fmt);bpy.context.view_layer.update()
    O={o.name:o for o in s.objects if o.type=="MESH"}
    if set(O)!=set(OWN):raise ValueError("Unexpected stage object or lost component")
    M={n:inspect(o,OWN[n],fmt) for n,o in O.items()}
    k,t,a,b,f=mechanical(M)
    # Turn every real sphere about its own imported center, not the assembly origin.
    count=0
    for name,(x,y) in zip(BALLS,sites()):
        o=O[name];old=o.matrix_world.copy();p=Vector((x,y,ZC))*.001
        for axis in ("X","Y"):
            o.matrix_world=Matrix.Translation(p)@Matrix.Rotation(math.radians(33.),4,axis)@Matrix.Translation(-p)@old
            bpy.context.view_layer.update()
            _,V=inspect(o,METAL,fmt)
            if V.overlap(M[CAGE][1]) or V.overlap(M[LID][1]):raise ValueError("Rollable contact binds "+name)
            count+=1
        o.matrix_world=old;bpy.context.view_layer.update()
    d=dict(status="passed",format=fmt,solids=len(O),coplanar_contact_spheres=k,geometric_rolling_checks=count,
      contact_plane_variation_mm=t,retention_throat_radius_mm=a,upper_clearance_mm=b,palm_bridge_min_clearance_mm=f,
      scope="Independent geometry and contact fit; no actual pressure distribution or material lifetime claim.")
    with (out/("h453-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(d,f,indent=2)
    print(json.dumps(d),flush=True)

def plaque(x,y,w,h,z0,z1):
    R=[]
    for z,k in ((z0,.974),(z0+.145*(z1-z0),1.),(z1-.172*(z1-z0),1.),(z1,.976)):
        R.append(xy(rr(w*k,h*k,min(w,h)*.058*k)+[x,y],z))
    return loft(R)

def proof():
    base=solid("Photo only sapwood relief block",(.437,.312,.187),.801)
    fib=solid("Photo only warm rice paper back",(.688,.593,.419),.874)
    linen=solid("Photo only foreground cotton print",(.713,.627,.467),.882)
    color=solid("Photo only original indigo wave imprint",(.073,.193,.209),.797)
    rose=solid("Photo only copper sun imprint",(.495,.225,.107),.802)
    mesh("Photo only woodblock below the paper",plaque(-14.75,-7.85,138.12,125.10,.014,5.197),base)
    mesh("Photo only sheet reverse for burnishing",plaque(-14.75,-8.20,144.90,131.32,5.182,5.641),fib)
    mesh("Photo only printed rice paper proof",plaque(105.28,10.29,88.30,110.91,.026,.469),linen)
    for j in range(9):
        x=70.2+np.linspace(0,70.1,62);y=4.3+(j-4)*5.22+3.1*np.sin(.112*(x-66.1)+j*.28)
        A=np.r_[np.c_[x,y],np.c_[x[::-1],(y+1.39+(j-4)*.06)[::-1]]]
        mesh("Photo only indigo tide mark "+str(j),loft([xy(A,.465),xy(A,.488)]),color)
    a=np.arange(64)*math.tau/64
    A=np.c_[np.cos(a)*12.4+111.6,np.sin(a)*12.4+43.41]
    mesh("Photo only copper sun from the proof",loft([xy(A,.466),xy(A,.492)]),rose)

VIEWS={
 "hero":((.093209,-.183345,.160059),(.002209,-.004345,.019059),.158),
 "underside":((.108954,-.142030,.213970),(-.003046,.003970,.039970),.166),
 "detail":((.053,-.153,.132),(.016,-.004,.045),.103),
 "use":((.103461,-.219015,.187481),(.033461,-.010015,.015481),.356)
}
def lights(s):
    L=(
      ((-.152,-.144,.233),5.27,.112,.106,(1.,.912,.792),(0.,.008,.025)),
      ((.213,-.174,.113),3.61,.109,.093,(.876,.950,1.),(.013,.001,.022)),
      ((.101,.169,.187),4.27,.090,.112,(1.,.879,.759),(.003,.009,.024)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    b=s.world.node_tree.nodes["Background"].inputs;b["Color"].default_value=(.113,.138,.125,1.);b["Strength"].default_value=.39
    s.view_settings.exposure=-.21
    G=bpy.data.materials.get("Temporary - matte gray")
    if G:G.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.211,.259,.215,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    s=load(out,ASSET,fmt)
    if view=="use":
        proof()
        A=Matrix.Translation((-.013,-.009,(5.641+.008-(ZC-R))*.001))
        for n in OWN:s.objects[n].matrix_world=A@s.objects[n].matrix_world
    elif view in ("underside","detail"):
        top=float(np.max(cushion()[0][:,2]))
        A=Matrix.Translation((0.,0.,(top+.015)*.001))@Matrix.Rotation(math.pi,4,"X")
        for n in OWN:s.objects[n].matrix_world=A@s.objects[n].matrix_world
    c=studio(s);lights(s);p,t,z=VIEWS[view]
    c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=z;c.data.clip_start=.001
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
