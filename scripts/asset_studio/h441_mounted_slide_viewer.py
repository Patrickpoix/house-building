"""H441 / Lantern: desk magnifying viewer for a single mounted photographic slide.
Original device and original illustrative transparency; strictly passive geometry and lighting study.
Class reference: https://www.kodak.com/en/consumer/product/printing-scanning/film-scanners/35mm-slide-and-film-viewer/
Mounted format reference: https://rybozen.us/products/5mm-slide-viewer-3x-magnification-led-lighted-illuminated-viewing-4aa-batteries-included
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|use|load|optic|rear [px] [spp]
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION,save_image
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ID="H441"
BASE="01 Oiled chestnut viewing plinth"
FOOT=("02 Forward nonslip foot","03 Rear nonslip foot")
FIN="04 Lidded sculptural lower support"
LANTERN="05 Dusty cyan rear light enclosure"
REAR="06 Rear pastel gray closure plate"
HOOD="07 Warm ivory blackened tapered optical hood"
RING="08 Bronze serrated clear-lens ring"
GLASS="09 Clear biconvex viewer lens"
MASK="10 Dark tapered slide side field stop"
GUIDE=("11 Left open upper slide sleeve","12 Right open upper slide sleeve")
STOP="13 Lower card travel stop"
DIFF="14 Rear even opal light diffuser"
POWER="15 Oat tactile power cap"
SEAT="16 Independent snap-in diffuser register"
WOOD="Warm chestnut oiled solid grain"
TEAL="Matte denim teal mineral powder"
PORC="Almond oatmeal microtexture casing"
BRONZE="Satin tonal antique bronze"
DARK="Graphite optical blackout polymer"
CLEAR="Very slight teal viewer optical element"
OPAL="Warm white opal light diffuser"
RUBBER="Soft smoked graphite feet"
C=np.array([0.,-42.2,65.3])
A=math.radians(16.)
M=np.array(((1.,0.,0.),(0.,math.cos(A),math.sin(A)),(0.,-math.sin(A),math.cos(A))))
SLIDE=46.4
CARD_BOTTOM=-25.44
RISER_R=56.4
N=16

class MeshData:
    def __init__(self,scope="default"):
        self.P=[];self.F=[];self.U=[];self.D={};self.scope=scope
    def idx(self,p):
        key=tuple(round(float(x),7) for x in p)
        if key not in self.D:self.D[key]=len(self.P);self.P.append(key)
        return self.D[key]
    def face(self,pts):
        self.F.append(tuple(self.idx(x) for x in pts))
        if self.scope=="film":
            P=(np.asarray(pts)-C)@M
            self.U.extend((.5+x/36.,.5+z/24.) for x,y,z in P)
        elif self.scope=="tray":
            self.U.extend((.5+x/109.,.5+y/113.) for x,y,z in pts)
        else:
            self.U.extend((.5+x/99.,z/112.) for x,y,z in pts)
    def bridge(self,A,B):
        for i in range(len(A)):
            j=(i+1)%len(A)
            self.face((A[i],A[j],B[j]));self.face((A[i],B[j],B[i]))
    def cap(self,A):
        c=np.mean(A,axis=0)
        for i in range(len(A)):self.face((c,A[i],A[(i+1)%len(A)]))
    def done(self):return np.asarray(self.P),self.F,self.U

def local(A):
    return A@M.T+C

def rrect(w,d,r,x=0.,y=0.):
    A=[]
    for j,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(j*math.pi/2,(j+1)*math.pi/2,N)
        A.extend(np.c_[x+sx*(w/2-r)+r*np.cos(t),y+sy*(d/2-r)+r*np.sin(t)])
    return np.asarray(A)

def stacks(S):
    G=[]
    for w,d,r,z,x,y in S:
        A=rrect(w,d,r,x,y);G.append(np.c_[A,np.full(len(A),z)])
    return np.asarray(G)

def section(w,h,p,x=0.,z=0.,n=128):
    a=np.arange(n)*math.tau/n;C0=np.cos(a);S0=np.sin(a)
    C0=np.where(abs(C0)<1.e-12,0.,C0);S0=np.where(abs(S0)<1.e-12,0.,S0)
    return np.c_[x+w/2*np.sign(C0)*abs(C0)**p,z+h/2*np.sign(S0)*abs(S0)**p]

def xz(P,y):
    return np.c_[P[:,0],np.full(len(P),y),P[:,1]]

def form(spec):
    return np.asarray([local(xz(section(w,h,p,0.,z),y)) for w,h,p,y,z in spec])

def plinth():
    return stacks(((83.4,96.3,14.36,1.6,0.,-1.15),(91.63,104.76,17.49,2.64,0.,-1.15),
       (96.66,109.68,19.81,4.20,0.,-1.15),(97.19,110.23,20.17,7.30,0.,-1.15),
       (94.57,107.76,19.44,9.23,0.,-1.15),(90.41,103.50,17.68,10.08,0.,-1.15)))

def foot(y):
    return stacks(((67.22,13.78,4.68,0.,0.,y),(72.16,16.02,5.52,.48,0.,y),
      (74.00,16.99,5.94,1.40,0.,y),(74.00,16.99,5.94,2.36,0.,y),(68.56,14.94,4.98,3.00,0.,y)))

def support():
    return stacks(((47.87,51.22,13.28,9.71,0.,-2.43),(51.38,55.79,14.92,11.49,0.,-1.8),
       (48.98,53.4,13.89,15.91,0.,-1.02),(44.76,50.49,12.96,20.61,0.,-.54),
       (41.16,47.03,12.28,28.35,0.,-1.12),(41.21,48.62,12.57,35.70,0.,-1.83),
       (40.33,46.78,12.09,39.13,0.,-2.0)))

def lantern():
    return form(((65.25,61.20,.58,48.04,-4.98),(69.66,68.25,.59,50.47,-5.28),
       (79.43,75.84,.60,57.34,-5.65),(82.11,78.41,.63,66.54,-5.36),
       (80.17,76.41,.65,72.24,-5.01),(73.84,70.20,.65,76.22,-4.76),
       (63.54,61.80,.62,76.22,-4.13),(62.00,61.41,.61,65.32,-4.18),
       (59.94,58.81,.60,52.73,-4.42),(59.88,57.42,.58,48.04,-4.43)))

def rear():
    return form(((68.12,64.08,.64,74.88,-4.55),(72.32,69.48,.67,76.02,-4.65),
       (73.91,70.22,.66,77.91,-4.64),(71.06,67.35,.66,79.39,-4.64),
       (68.00,64.54,.64,80.01,-4.62)))

def hood():
    return form(((75.27,74.95,.91,-.32,0.),(77.88,77.26,.87,1.94,0.),
       (76.63,75.85,.84,4.83,0.),(73.34,72.86,.83,12.15,-.05),
       (70.22,67.44,.82,25.65,-.14),(66.99,59.31,.80,37.21,-1.28),
       (65.34,53.55,.63,43.72,-6.19),(59.23,48.06,.63,43.72,-6.11),
       (60.21,52.74,.74,36.91,-1.52),(64.32,61.40,.81,22.27,-.11),
       (67.72,66.80,.85,8.17,0.),(69.94,69.94,.88,2.69,0.),(70.19,70.19,.92,-.32,0.)))

def lens():
    P=[]
    for r in (0.57,3.0,6.0,9.0,12.,15.,18.,21.,24.,28.,30.18,31.05,31.44):
        h=-6.45+(70.5-math.sqrt(70.5**2-r**2))
        P.append(local(xz(section(2*r,2*r,1.),h)))
    for r in (31.44,31.03,30.41,28.,25.,22.,19.,16.,13.,9.,5.,1.,.44):
        h=12.37-(92.1-math.sqrt(92.1**2-r**2))
        P.append(local(xz(section(2*r,2*r,1.),h)))
    return np.asarray(P)

def bezel():
    S=((34.11,-2.30),(35.43,-1.84),(36.27,-.91),(36.54,1.81),(36.22,5.94),
       (35.66,7.82),(34.29,9.03),(31.13,9.03),(30.86,8.54),(30.86,7.89),
       (31.06,7.42),(31.21,6.81),(31.19,1.56),(31.31,.76),(30.9,-1.46),
       (31.20,-2.30))
    U=[];t=np.arange(256)*math.tau/256.
    for r,y in S:
        rad=r+(0.129*np.cos(64.*t) if not 36.0>r else 0.)
        U.append(local(np.c_[rad*np.cos(t),np.full(len(t),y),rad*np.sin(t)]))
    return np.asarray(U)

def aperture():
    return form(((61.39,51.11,.58,39.31,-.98),(63.26,52.93,.56,40.18,-1.22),
       (62.91,52.28,.56,43.55,-1.11),(60.79,51.24,.54,43.97,-.92),
       (40.36,29.02,.286,44.14,0.),(39.24,27.87,.269,43.49,0.),
       (39.60,28.11,.278,39.62,0.),(40.41,29.02,.279,39.31,0.)))

def rail(s):
    # Open on the upper end. The slightly wider front and back shoulders capture a card.
    C0=np.array(((25.85,44.27),(31.73,43.14),(33.24,43.51),(33.24,48.73),
       (31.26,49.16),(25.82,48.52),(25.82,48.10),(26.43,47.78),(26.43,45.02),
       (25.85,44.73)))
    A=[]
    for z,f in ((-25.94,.934),(-24.93,.998),(-24.15,1.),(22.61,1.),(23.93,.976),(24.63,.891)):
        D=(C0-[27.82,46.38])*f+[27.82,46.38]
        A.append(local(np.c_[s*D[:,0],D[:,1],np.full(len(C0),z)]))
    return np.asarray(A)

def card_stop():
    A=[]
    for w,h,r,z in ((49.81,5.64,2.6,-28.),(51.74,6.80,2.96,-27.7),(52.63,7.43,3.17,-26.75),
                   (52.17,7.42,3.07,-25.57)):
        P=rrect(w,h,r,0.,SLIDE)
        A.append(local(np.c_[P,np.full(len(P),z)]))
    return np.asarray(A)

def diffuser():
    return form(((49.91,38.31,.465,54.18,0.),(51.99,39.03,.484,54.69,0.),
       (51.99,39.03,.484,56.40,0.),(50.06,37.88,.449,57.08,0.)))

def diffuser_mount():
    return form(((60.68,61.32,.61,55.26,-4.10),(64.96,65.44,.65,55.81,-4.10),
       (65.02,65.41,.65,57.61,-4.08),(61.62,62.33,.62,58.19,-4.13),
       (49.07,36.19,.46,58.19,0.),(49.11,36.23,.46,56.59,0.),
       (49.52,36.86,.46,55.26,0.)))

def click():
    P=[]
    for w,d,r,z in ((16.43,10.32,4.47,30.60),(17.3,11.45,4.91,31.77),
       (17.49,11.59,4.96,33.16),(16.89,10.69,4.65,34.32)):
        q=rrect(w,d,r,17.1,66.86)
        P.append(local(np.c_[q,np.full(len(q),z)]))
    return np.asarray(P)

def ear(P,Q):
    def cross(i,j,k):
        a=P[j]-P[i];b=P[k]-P[i]
        return a[0]*b[1]-a[1]*b[0]
    sign=np.sign(sum(cross(Q[0],Q[i],Q[i+1]) for i in range(1,len(Q)-1)))
    F=[]
    while len(Q)>3:
        for i,b in enumerate(Q):
            a=Q[i-1];c=Q[(i+1)%len(Q)]
            if sign*cross(a,b,c)<=1.e-10 or any(min(sign*cross(a,b,k),sign*cross(b,c,k),sign*cross(c,a,k))>=-1.e-9 for k in Q if k not in (a,b,c)):continue
            F.append((a,b,c));Q.pop(i);break
        else:raise ValueError("Guide sleeve cross section is not simple")
    F.append(tuple(Q));return F

def sweep(S,ring=False,uv="default",special=False):
    Q=MeshData(uv)
    for a,b in zip(S[:-1],S[1:]):Q.bridge(a,b)
    if ring:Q.bridge(S[-1],S[0])
    elif special:
        for A in S[[0,-1]]:
            p=(A-C)@M
            for i in ear(p[:,:2],list(range(len(A)))):Q.face(A[list(i)])
    else:Q.cap(S[0]);Q.cap(S[-1])
    return Q.done()

def surfaces(out):
    rng=np.random.default_rng(441128);n=RESOLUTION;t=(np.arange(n,dtype=np.float32)+.5)/n
    u=t[None,:];v=t[:,None];a=lattice(rng,35);b=lattice(rng,154);f=lattice(rng,640)
    grain=np.sin(math.tau*(28.*(v+.022*np.sin(math.tau*(u+.153)))+.21*a+.16*b))
    pores=np.exp(-9.1*abs(np.sin(math.tau*(73*(v+.018*np.sin(math.tau*(u+.19)))+.14*a+.136*b))))*(.52+.47*f)
    W=(1.+.063*grain+.066*a+.022*b-.078*pores)[...,None]*np.array([.494,.329,.213],np.float32)
    A=material(out,WOOD,W,.514+.024*a+.022*f+.031*pores,.0072*grain-.0067*pores+.0018*f,111.)
    t=lattice(rng,123);g=lattice(rng,576)
    B=(1.+.037*a+.023*t+.026*g)[...,None]*np.array([.579,.498,.386],np.float32)
    C=material(out,PORC,B,.599+.028*t+.035*g,.0033*t+.0048*g,86.)
    return A,C

def solid(n,c,r,m=0.):
    a=bpy.data.materials.new(n);a.use_nodes=True;a.diffuse_color=(*c,1)
    q=a.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return a

def mesh(n,data,m,soft=False):
    P,F,U=data
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Incorrect viewer source mesh "+n)
    q.materials.append(m);q.uv_layers.new(name="Lantern physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:f.material_index=0;f.use_smooth=soft
    b=bmesh.new();b.from_mesh(q);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(q);b.free();q.update()
    o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o)
    return o

def compose(out):
    W,P=surfaces(out)
    T=solid(TEAL,(.238,.342,.374),.55);B=solid(BRONZE,(.534,.421,.274),.364,.66)
    G=solid(DARK,(.112,.134,.129),.695);O=solid(OPAL,(.756,.706,.584),.51)
    C0=solid(RUBBER,(.121,.132,.116),.771)
    L=solid(CLEAR,(.950,.978,.964),.036)
    q=L.node_tree.nodes["Principled BSDF"].inputs
    q["Transmission Weight"].default_value=.987;q["IOR"].default_value=1.50
    mesh(BASE,sweep(plinth(),False,"tray"),W,True)
    for n,y in zip(FOOT,(-35.4,33.1)):mesh(n,sweep(foot(y)),C0,True)
    mesh(FIN,sweep(support()),T,True)
    mesh(LANTERN,sweep(lantern(),True),T,True)
    mesh(REAR,sweep(rear()),P,True)
    mesh(HOOD,sweep(hood(),True),P,True)
    mesh(RING,sweep(bezel(),True),B,True);mesh(GLASS,sweep(lens()),L,True)
    mesh(MASK,sweep(aperture(),True),G)
    for n,s in zip(GUIDE,(-1.,1.)):mesh(n,sweep(rail(s),False,"default",True),G)
    mesh(STOP,sweep(card_stop()),G)
    mesh(DIFF,sweep(diffuser()),O,True)
    mesh(SEAT,sweep(diffuser_mount(),True),G)
    mesh(POWER,sweep(click()),P,True)

def expected():
    return {BASE:WOOD,**{n:RUBBER for n in FOOT},FIN:TEAL,LANTERN:TEAL,REAR:PORC,HOOD:PORC,RING:BRONZE,
      GLASS:CLEAR,MASK:DARK,**{n:DARK for n in GUIDE},STOP:DARK,DIFF:OPAL,POWER:PORC,SEAT:DARK}

def outdir(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from main checkout")
    return Path.cwd()/"assets"/"Studio"/ID/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    compose(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False)

def read(o,name,fmt):
    r=[s.material for s in o.material_slots]
    if len(r)!=1 or r[0] is None or r[0].name!=name or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Actual UV or material missing "+o.name)
    if fmt=="blend" and name in (WOOD,PORC):
        m=[q.image for q in r[0].node_tree.nodes if q.type=="TEX_IMAGE" and q.image]
        if len(m)<3 or not all(i.packed_file and min(i.size)>=2048 for i in m):raise ValueError("Missing packed viewer finish")
    if name==CLEAR:
        q=r[0].node_tree.nodes.get("Principled BSDF")
        if q is None or q.inputs["Transmission Weight"].default_value<.86:raise ValueError("Actual viewer optical glass is opaque")
    g=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q=g.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);g.to_mesh_clear()
    if fmt=="glb" and any(not a.is_manifold for a in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    a=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if a or n or v<=0:raise ValueError("Actual viewer geometry invalid "+str((o.name,a,n,v)))
    P=np.asarray([tuple(v.co) for v in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(p)*.001,Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def at(T,p,d,l):
    b=cast(T,local(np.asarray(p)),np.asarray(d)@M.T,l)
    return None if b is None else (b-C)@M

def check(G):
    L=G[GLASS][1];B=G[HOOD][1];R=G[RING][1];A=G[MASK][1];D=G[DIFF][1]
    a=[]
    for x in np.linspace(-17.65,17.65,11):
        for z in np.linspace(-11.68,11.68,9):
            p=(x,-14.,z);v=(0,1,0)
            f=at(L,p,v,80.);q=at(L,(x,22.,z),(0,-1,0),31.)
            v2=x*x+z*z
            expected=18.82-(70.5-math.sqrt(70.5**2-v2))-(92.1-math.sqrt(92.1**2-v2))
            if f is None or q is None or abs(q[1]-f[1]-expected)>.061:
                raise ValueError("Actual optical element is missing or flattened")
            if any(at(T,p,v,69.4) is not None for T in (B,R,A)):
                raise ValueError("Lens to mounted image field is mechanically clipped")
            w=at(D,p,v,82.)
            if w is None or not 54.16<w[1]<54.21:raise ValueError("Sheet backing isn't directly behind the optical axis")
            a.append(float(q[1]-f[1]))
    u=[]
    for x in np.linspace(-24.91,24.91,15):
        for y in (45.38,46.42,47.43):
            p=(x,y,38.);v=(0,0,-1)
            if any(at(G[n][1],p,v,62.) is not None for n in (*GUIDE,HOOD,LANTERN,MASK,DIFF)):
                raise ValueError("Slide slot is obstructed")
            q=at(G[STOP][1],p,v,68.)
            if q is None or not -25.61<q[2]<-25.54:raise ValueError("Actual lower slide stop position moved")
            u.append(q[2])
    return a,u

def audit(out,fmt):
    sc=load(out,ID,fmt);bpy.context.view_layer.update()
    E=expected();O={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(E)!=set(O):raise ValueError("Wrong viewer archive component inventory")
    G={n:read(o,E[n],fmt) for n,o in O.items()}
    for a,b in ((BASE,FIN),(FIN,LANTERN),(FIN,HOOD),(LANTERN,REAR),(HOOD,RING),(RING,GLASS),
         (RING,HOOD),(HOOD,MASK),(GUIDE[0],STOP),(GUIDE[1],STOP),(LANTERN,SEAT),(SEAT,DIFF),(LANTERN,POWER),
         *((n,BASE) for n in FOOT)):
        if not G[a][1].overlap(G[b][1]):raise ValueError("Detached component "+str((a,b)))
    A,B=check(G)
    report=dict(status="passed",format=fmt,solids=len(G),actual_unobstructed_optical_field_rays=len(A),
       actual_empty_mounted_slide_path_rays=len(B),lens_thickness_over_photo_field_mm=[min(A),max(A)],
       actual_slide_bottom_registration_mm=[min(B),max(B)],scope="Geometry only, not calibrated magnification or LED output.")
    with (out/("h441-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def card(offset=0.):
    return form(((50.47,50.42,.46,45.31,offset),(50.81,50.78,.46,45.55,offset),
        (50.81,50.78,.46,47.19,offset),(50.47,50.42,.46,47.41,offset),
        (36.09,24.09,.39,47.41,offset),(35.85,23.87,.39,47.20,offset),
        (35.85,23.87,.39,45.51,offset),(36.13,24.17,.39,45.31,offset)))

def film(out,offset=0.):
    n=RESOLUTION;t=(np.arange(n,dtype=np.float32)+.5)/n;u=t[None,:];v=t[:,None]
    sky=np.array([.311,.572,.662],np.float32);haze=np.array([.719,.513,.321],np.float32)
    q=np.clip((v-.17)*1.21,0.,1.)
    A=np.broadcast_to(sky[None,None,:]*q[...,None]+haze[None,None,:]*(1.-q[...,None]),(n,n,3)).copy()
    glow=np.exp(-((u-.67)**2/.019+(v-.73)**2/.025)).astype(np.float32)
    A=A*(1.-.43*glow[...,None])+glow[...,None]*np.array([.373,.299,.149],np.float32)
    sun=((u-.67)**2+(v-.73)**2<.0038)
    A[sun]=np.array([.927,.655,.330],np.float32)
    for hz,am,f,k,color in ((.54,.078,4.9,.18,(.360,.442,.438)),(.41,.067,3.28,.28,(.263,.362,.356)),
                             (.29,.070,5.12,.06,(.201,.328,.278)),(.124,.055,6.92,.45,(.148,.247,.182))):
        C=v<hz+am*np.sin(math.tau*(f*u+k))+.029*np.cos(math.tau*(u*3.21+.18))
        A[C]=np.array(color,np.float32)
    home=(u>.273)&(u<.420)&(v>.213)&(v<.345)
    roof=(abs(u-.347)<(.426-v)*.94)&(v>=.345)&(v<=.426)
    pane=(abs(u-.372)<.024)&(v>.266)&(v<.321)
    A[home]=(.692,.367,.216);A[roof]=(.375,.202,.142);A[pane]=(.869,.681,.398)
    for x,z in ((.058,.40),(.176,.354),(.829,.413),(.912,.381)):
        tree=(abs(u-x)<(z-v)*.236)&(v>.14)&(v<z)
        A[tree]=(.192,.302,.279)
    f=.014*np.cos(u*1198.+v*1701.)+.008*np.sin(u*1209.-v*2131.)
    A=np.clip(A*(1.+f[...,None]),0.,1.)
    s=solid("Photo only original Lantern Hill positive film",(.431,.385,.284),.6)
    N=s.node_tree;T=N.nodes.new("ShaderNodeTexImage")
    T.image=save_image("Photo only original Lantern Hill transparency",A,False,output=out,pack=True)
    T.extension="EXTEND";q=N.nodes["Principled BSDF"]
    N.links.new(T.outputs["Color"],q.inputs["Base Color"]);N.links.new(T.outputs["Color"],q.inputs["Emission Color"])
    q.inputs["Emission Strength"].default_value=.985
    mesh("Photo only colored positive in the loaded slide",sweep(form((
       (36.11,24.14,.39,46.28,offset),(36.11,24.14,.39,46.43,offset))),False,"film"),s)

def show_slide(out,offset):
    D=solid("Photo only cream mounted slide carrier",(.727,.627,.474),.84)
    mesh("Photo only clearly mounted single photographic slide",sweep(card(offset),True),D)
    if offset==0.:film(out,offset)
    else:
        F=solid("Photo only slide film against soft light",(.180,.255,.197),.41)
        mesh("Photo only waiting film in upper carrier",sweep(form(
             ((36.11,24.14,.39,46.28,offset),(36.11,24.14,.39,46.43,offset)))),F)

def lights(sc):
    S=(
      ((-.263,-.227,.322),4.34,.112,.100,(1.,.875,.766),(0.,-.010,.046)),
      ((.233,-.209,.147),2.27,.090,.118,(.882,.927,1.),(.014,-.011,.039)),
      ((.273,.258,.250),3.06,.103,.105,(1.,.927,.845),(.010,.005,.042)))
    for o,(p,w,a,b,c,t) in zip([o for o in sc.objects if o.type=="LIGHT"],S):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c
        orient(o,t)
    A=sc.world.node_tree.nodes["Background"].inputs
    A["Color"].default_value=(.112,.137,.148,1.);A["Strength"].default_value=.30
    sc.view_settings.exposure=-.17
    G=bpy.data.materials.get("Temporary - matte gray")
    if G:G.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.180,.215,.196,1.)

def render(out,fmt,view,w="1920",spp="64"):
    V={"hero":((.130,-.174,.151),(0.,-.009,.044),.235),
       "use":((.006,-.217,.119),(0.,-.011,.054),.234),
       "load":((.126,-.151,.176),(0.,-.001,.055),.273),
       "optic":((.004,-.217,.117),(0.,-.043,.065),.113),
       "rear":((.138,.152,.146),(0.,-.006,.044),.245)}
    p,t,s=V[view];f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ID,fmt)
    if view in ("use","optic"):show_slide(out,0.)
    if view=="load":show_slide(out,18.4)
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.001
    lights(sc)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    p=outdir(r)
    if a=="build" and not args:return build(p)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(p,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(p,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|use|load|optic|rear [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
