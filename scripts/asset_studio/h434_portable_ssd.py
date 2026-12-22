"""H434 / Sienna: pocket solid-state storage with a fitted elastomer sleeve.
Original physical archive object, not electrically functional.
Scale/class reference: https://www.samsung.com/us/memory-storage/portable-ssd/t7-shield-1tb-black-mu-pe1t0s-am/
No electronic layout, storage speed, capacity, ingress or drop-rating claims.
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|layers [px] [spp]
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

ASSET="H434"
BELLY="01 Graphite lower armor plate"
BODY="02 Warm dark anodized chassis sleeve"
UPPER="03 Offset ribbed clay elastomer shell"
PANEL="04 Recessed front connector mask"
REAR="05 Blank closed rear end cap"
PORT="06 Nickel USB C connector shell"
TONGUE="07 Center insulating port tongue"
SIGNAL="08 Small amber activity lens"
EYE="09 Continuous through carry eye"
PCB="10 Interior green carrier"
FLASH0="11 Generic solid state flash housing A"
FLASH1="12 Generic solid state flash housing B"
CTL="13 Generic controller housing"
METAL="Muted graphite bronze metal casing"
POM="Warm gray rear and front polymer"
SIL="Warm cinnamon ribbed silicone"
IR="Satin nickel connector surfaces"
INS="Dark storm blue connector insulation"
DIODE="Amber glass activity lens"
BOARD="Faded evergreen solid state carrier"
CHIP="Dark brown graphite generic packages"
CX=2.84
CZ=7.00
FY=-43.02
BAND_X=21.8
EYE_Y=45.60
D=16
FONT={"S":("01111","10000","10000","01110","00001","00001","11110"),
      "D":("11110","10001","10001","10001","10001","10001","11110"),
      "F":("11111","10000","10000","11110","10000","10000","10000"),
      "I":("01110","00100","00100","00100","00100","00100","01110"),
      "E":("11111","10000","10000","11110","10000","10000","11111"),
      "L":("10000","10000","10000","10000","10000","10000","11111")}

class Patch:
    def __init__(self,kind="material"):
        self.P=[];self.F=[];self.U=[];self.I={};self.kind=kind
    def idx(self,p):
        q=tuple(round(float(x),7) for x in p)
        if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
        return self.I[q]
    def face(self,A):
        self.F.append(tuple(self.idx(p) for p in A))
        if self.kind=="side":self.U.extend((.5+p[0]/60.,p[2]/14.8) for p in A)
        else:self.U.extend((.5+p[0]/61.,.5+p[1]/93.) for p in A)
    def bridge(self,A,B):
        for i in range(len(A)):
            j=(i+1)%len(A)
            self.face((A[i],A[j],B[j]));self.face((A[i],B[j],B[i]))
    def sheet(self,G):
        m,n=G.shape[:2]
        for i in range(m-1):
            for j in range(n-1):
                self.face((G[i,j],G[i+1,j],G[i+1,j+1]))
                self.face((G[i,j],G[i+1,j+1],G[i,j+1]))
    def cap(self,A):
        c=np.mean(A,axis=0)
        for i in range(len(A)):self.face((c,A[i],A[(i+1)%len(A)]))
    def done(self):return np.asarray(self.P),self.F,self.U

def smooth(v):
    v=np.clip(v,0.,1.)
    return v*v*(3.-2.*v)

def rr(w,h,r,cx=0.,cy=0.):
    A=[]
    for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(i*math.pi/2,(i+1)*math.pi/2,D)
        A.extend(np.c_[cx+sx*(w/2-r)+r*np.cos(t),cy+sy*(h/2-r)+r*np.sin(t)])
    return np.asarray(A)

def dense(A):
    B=[]
    for p,q in zip(A,np.roll(A,-1,axis=0)):
        n=max(1,int(math.ceil(np.linalg.norm(q-p)/1.83)))
        B.extend(p+(q-p)*t for t in np.arange(n)/n)
    return np.asarray(B)

def xz(A,y):
    return np.c_[A[:,0],np.full(len(A),y),A[:,1]]

def stacks(S):
    A=[]
    for w,d,r,z,x,y in S:
        P=rr(w,d,r,x,y);A.append(np.c_[P,np.full(len(P),z)])
    return np.asarray(A)

def shell():
    desc=((52.1,9.18,3.86,-42.46),(55.0,10.82,4.52,-41.59),(58.10,11.92,5.09,-39.39),
      (59.55,12.61,5.47,-36.65),(60.35,12.98,5.60,-33.09),(60.68,13.42,5.89,-22.23),
      (60.47,13.43,5.91,17.91),(59.66,13.09,5.78,30.74),(58.10,12.42,5.42,37.52),
      (56.05,11.52,5.07,40.08),(52.7,9.73,4.38,42.31),
      (50.2,7.90,3.68,42.31),(54.01,9.34,4.19,39.21),(55.54,10.25,4.55,28.03),
      (55.81,10.47,4.58,-26.0),(54.9,9.93,4.41,-37.42),(50.4,7.79,3.27,-42.46))
    return np.asarray([xz(rr(w,h,r,0.,6.92),y) for w,h,r,y in desc])

def floor_plate():
    return stacks(((52.80,76.10,10.25,.26,0.,-.16),(54.34,78.11,10.61,.58,0.,-.2),
      (56.42,79.31,11.31,.94,0.,-.21),(56.80,79.56,11.40,1.54,0.,-.22),
      (56.80,79.56,11.40,2.46,0.,-.22),(55.15,78.88,10.82,3.01,0.,-.21)))

def top_z(x,y):
    axis=y+.166*x
    active=smooth((axis+25.7)/5.9)*(1-smooth((axis-30.2)/4.9))
    rib=(np.maximum(0.,np.cos(math.tau*(axis-.38)/4.76)))**3.8
    return 14.29+.415*active*rib-.438*(x/29.4)**2-.221*(y/42.0)**2

def grip_grid(w,h,r,layer):
    X=np.linspace(-w/2,w/2,73);Y=np.linspace(-1.,1.,142)
    out=[]
    for x in X:
        alpha=h/2-r+np.sqrt(max(0.,r*r-max(0.,abs(x)-(w/2-r))**2))
        y=Y*alpha+.82
        if layer=="top":z=top_z(x,y)
        else:z=np.full(len(y),11.77)+.166*(1.-(x/(w/2))**2)
        out.append(np.c_[np.full(len(y),x),y,z])
    return np.asarray(out)

def edges(A):
    return np.r_[A[:-1,0],A[-1,:-1],A[:0:-1,-1],A[0,:0:-1]]

def grip():
    T=grip_grid(57.35,79.0,12.78,"top")
    B=grip_grid(55.77,77.68,11.76,"bottom")
    Q=Patch();Q.sheet(T);Q.sheet(B)
    A=edges(B);C=edges(T)
    for k in (.22,.58,.81,1.):
        F=(1.-k)*edges(B)+k*C
        # A small full rim bulge instead of a sharp seam.
        F[:,:2]*=1.+.016*math.sin(math.pi*k)
        Q.bridge(A,F);A=F
    return Q.done()

def port_profile(w,h,p=4.2):
    A=dense(rr(2.,2.,.21))
    A=A/(np.sum(abs(A)**p,axis=1)**(1./p))[:,None]
    return A*np.array((w/2,h/2))

def port_apron():
    A=dense(rr(53.64,9.90,4.02,0.,6.92));p=np.array((CX,CZ))
    K=(A-p);K=K/(np.sum(abs(K)**4.2,axis=1)**(1./4.2))[:,None]
    P=[xz(A,FY)]
    for w,h,y in ((10.08,4.15,FY),(9.50,3.97,FY+.32),(9.30,3.74,FY+.72),
                   (9.30,3.74,FY+2.72),(9.47,3.90,FY+3.06)):
        P.append(xz(K*np.array((w/2.,h/2.))+p,y))
    P.append(xz(A,FY+3.06))
    return np.asarray(P)

def rear():
    desc=((52.6,9.66,4.47,40.41),(53.0,9.95,4.53,41.52),(52.9,9.87,4.50,42.24),(51.2,8.79,4.03,42.68))
    return np.asarray([xz(rr(w,h,r,0.,6.90),y) for w,h,r,y in desc])

def throat():
    D=((9.59,3.97,-.32),(9.72,4.14,.08),(9.71,4.12,1.00),(9.48,4.06,5.78),
       (9.05,3.73,6.49),(8.44,3.02,6.49),(8.77,3.32,5.93),(8.77,3.32,.86),
       (8.68,3.25,.29),(8.61,3.21,-.32))
    return np.asarray([xz(port_profile(w,h)+[CX,CZ],FY+y) for w,h,y in D])

def tongue():
    D=((5.98,1.02,1.26),(6.27,1.14,1.62),(6.27,1.14,5.71),(6.48,1.23,6.22),
       (6.48,1.23,6.93))
    return np.asarray([xz(port_profile(w,h)+[CX,CZ],FY+y) for w,h,y in D])

def dot():
    return np.asarray([xz(rr(w,h,r,-18.4,6.84),FY+y) for w,h,r,y in
      ((3.72,.96,.401,-.206),(3.92,1.12,.446,-.051),(3.75,1.01,.409,.289),
       (3.21,.80,.295,.60))])

def ring_eye():
    spec=((16.95,19.22,6.86,4.01),(17.66,20.02,7.11,4.63),(18.17,20.33,7.54,5.45),
          (18.17,20.33,7.54,7.75),(17.34,19.41,7.14,8.84),
          (15.91,18.34,6.72,9.05),(9.41,11.2,4.12,9.05),
          (8.72,10.53,3.97,8.26),(8.72,10.53,3.97,4.77),(9.37,11.19,4.19,4.01))
    return stacks(tuple((w,h,r,z,BAND_X,EYE_Y) for w,h,r,z in spec))

def pcb():
    return stacks(((48.54,65.60,5.22,2.79,0.,.52),(49.41,66.82,5.47,2.99,0.,.46),
       (49.41,66.82,5.47,3.80,0.,.46),(48.53,65.92,5.2,3.97,0.,.46)))

def flash(x,y,w,d):
    return stacks(((w-.48,d-.47,1.18,3.78,x,y),(w,d,1.47,4.05,x,y),
       (w,d,1.47,5.77,x,y),(w-.51,d-.49,1.21,6.15,x,y)))

def sweep(R,ring=False,kind="material"):
    Q=Patch(kind)
    for i in range(len(R)-1):Q.bridge(R[i],R[i+1])
    if ring:Q.bridge(R[-1],R[0])
    else:Q.cap(R[0]);Q.cap(R[-1])
    return Q.done()

def solid(n,c,r,m=0.):
    a=bpy.data.materials.new(n);a.use_nodes=True;a.diffuse_color=(*c,1)
    q=a.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return a

def textures(out):
    rng=np.random.default_rng(434671);n=RESOLUTION
    t=(np.arange(n,dtype=np.float32)+.5)/n;u=t[None,:];v=t[:,None]
    a=lattice(rng,35);b=lattice(rng,127);f=lattice(rng,623)
    dark=np.clip((a+.53*b-.60)*.08,0,.13)
    raw=(1.+.034*a+.019*b+.028*f-dark)[...,None]*np.array([.511,.228,.146],np.float32)
    x=(u-.5)*61.;y=(v-.5)*93.;mask=np.zeros((n,n),np.float32)
    word="FIELD SSD"
    for i,c in enumerate(word):
        if c==" ":continue
        for j,r in enumerate(FONT[c]):
            for k,s in enumerate(r):
                if s=="0":continue
                X=-15.6+.48*(i*6+k);Y=-31.45+.48*(3-j)
                mask=np.maximum(mask,np.clip((.217-np.maximum(abs(x-X),abs(y-Y)))*13.,0.,1.))
    C=raw*(1.-mask[...,None]*.56)+mask[...,None]*np.array([.080,.040,.028],np.float32)
    return material(out,SIL,C,.674+.035*a+.022*f-.047*mask,.0023*a+.0069*f+.0030*b,91.0)

def mesh(n,data,m,soft=False):
    P,F,U=data
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid source "+n)
    q.materials.append(m);q.uv_layers.new(name="Sienna physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for p in q.polygons:p.material_index=0;p.use_smooth=soft
    b=bmesh.new();b.from_mesh(q);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(q);b.free();q.update()
    o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o)
    return o

def assemble(out):
    S=textures(out)
    M=solid(METAL,(.240,.218,.182),.415,.80)
    P=solid(POM,(.156,.167,.147),.627)
    B=solid(IR,(.545,.536,.470),.372,.71)
    J=solid(INS,(.129,.197,.236),.569)
    A=solid(DIODE,(.481,.304,.122),.38)
    n=A.node_tree.nodes["Principled BSDF"].inputs
    n["Emission Color"].default_value=(.684,.348,.076,1.);n["Emission Strength"].default_value=.14
    T=solid(BOARD,(.090,.188,.126),.62);K=solid(CHIP,(.112,.101,.080),.638)
    mesh(BELLY,sweep(floor_plate()),M,True)
    mesh(BODY,sweep(shell(),True,"side"),M,True)
    mesh(UPPER,grip(),S,True)
    mesh(PANEL,sweep(port_apron(),True,"side"),P)
    mesh(REAR,sweep(rear(),False,"side"),P)
    mesh(PORT,sweep(throat(),True,"side"),B)
    mesh(TONGUE,sweep(tongue(),False,"side"),J)
    mesh(SIGNAL,sweep(dot()),A)
    mesh(EYE,sweep(ring_eye(),True),S,True)
    mesh(PCB,sweep(pcb()),T)
    mesh(FLASH0,sweep(flash(-10.21,15.5,19.03,16.70)),K)
    mesh(FLASH1,sweep(flash(10.0,15.5,19.03,16.7)),K)
    mesh(CTL,sweep(flash(-1.,-15.76,15.19,14.82)),K)

def expected():
    return {BELLY:METAL,BODY:METAL,UPPER:SIL,PANEL:POM,REAR:POM,PORT:IR,TONGUE:INS,
            SIGNAL:DIODE,EYE:SIL,PCB:BOARD,FLASH0:CHIP,FLASH1:CHIP,CTL:CHIP}

def outdir(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from main checkout")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    assemble(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False)

def inspect(o,name,fmt):
    A=[s.material for s in o.material_slots]
    if len(A)!=1 or A[0] is None or A[0].name!=name or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Wrong actual material or UV "+o.name)
    if fmt=="blend" and name==SIL:
        I=[n.image for n in A[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(I)<3 or not all(i.packed_file and min(i.size)>=2048 for i in I):raise ValueError("Missing packed grip maps")
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q=e.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);e.to_mesh_clear()
    if fmt=="glb" and any(not v.is_manifold for v in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    n=sum(not v.is_manifold or not v.is_contiguous for v in b.edges)
    a=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if n or a or v<=0:raise ValueError("Actual part invalid "+str((o.name,n,a,v)))
    P=np.asarray([tuple(p.co) for p in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,v,l):
    w,_,_,_=T.ray_cast(Vector(p)*.001,Vector(v),l*.001)
    return None if w is None else np.asarray(tuple(w))*1000.

def probe(M):
    P,T=M[UPPER]
    ribs=[]
    for i in range(-4,6):
        y=.38+i*4.76;z=cast(T,(0.,y,27.),(0,0,-1),20.)
        q=cast(T,(0.,y+2.38,27.),(0,0,-1),20.)
        if z is None or q is None or not .321<z[2]-q[2]<.448:
            raise ValueError("Actual sleeve ribs flattened "+str((i,None if z is None or q is None else z[2]-q[2])))
        ribs.append(z[2]-q[2])
    K=M[EYE][1];probes=0
    for a in np.linspace(-2.93,2.93,9):
        for b in (-3.1,-.7,1.35,3.55):
            if cast(K,(BAND_X+a,EYE_Y+b,23.),(0,0,-1),24.) is not None:
                raise ValueError("Actual carry eye is not open")
            probes+=1
    if cast(K,(BAND_X,EYE_Y+7.68,23.),(0,0,-1),24.) is None:
        raise ValueError("Carry eye has no continuous far wall")
    H=M[PORT][1];J=M[TONGUE][1];A=M[PANEL][1];sockets=0
    for x in np.linspace(-3.16,3.16,9):
        for z in (-1.09,1.09):
            if any(cast(v,(CX+x,FY-5.2,CZ+z),(0,1,0),10.55) is not None for v in (A,H,J)):
                raise ValueError("Port does not admit a visual C connector")
            sockets+=1
    a=cast(J,(CX,FY-5.2,CZ),(0,1,0),13.)
    if a is None or not 1.23<a[1]-FY<1.30:raise ValueError("Missing recessed connector tongue")
    return ribs,probes,sockets

def audit(out,fmt):
    sc=load(out,ASSET,fmt);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"};E=expected()
    if set(O)!=set(E):raise ValueError("An assembly component or photo prop count is invalid")
    M={n:inspect(o,E[n],fmt) for n,o in O.items()}
    if not 60.61<np.ptp(M[BODY][0][:,0])<60.75 or not 14.53<M[UPPER][0][:,2].max()<14.80:
        raise ValueError("Incorrect pocket-size enclosure")
    for a,b in ((BELLY,BODY),(UPPER,BODY),(EYE,REAR),(REAR,BODY),(PANEL,BODY),(PORT,PANEL),
      (PCB,BELLY),(FLASH0,PCB),(FLASH1,PCB),(CTL,PCB)):
        if not M[a][1].overlap(M[b][1]):raise ValueError("Detached actual assembly "+str((a,b)))
    g,h,i=probe(M)
    report=dict(status="passed",format=fmt,solids=len(M),actual_rib_heights_mm=g,
      actual_carry_eye_open_rays=h,actual_port_corridor_rays=i,storage_packages=2,
      scope="Physical archive asset only, no electronics validation.")
    with (out/("h434-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def male():
    D=((8.35,2.84,-.48),(8.48,2.97,.063),(8.48,2.97,4.1),(8.16,2.73,4.58),
       (7.37,1.95,4.58),(7.30,1.94,4.21),(7.41,2.07,.13),(7.43,2.08,-.48))
    return np.asarray([xz(port_profile(w,h)+[CX,CZ],FY+d) for w,h,d in D])

def overmold():
    return np.asarray([xz(rr(w,h,r,CX,CZ),FY+y) for w,h,r,y in
      ((5.74,5.61,2.68,-15.18),(7.19,6.92,3.1,-11.44),(9.8,7.80,3.69,-8.54),
       (11.04,8.42,3.86,-6.43),(11.04,8.42,3.86,-1.21),(10.15,6.72,3.15,-.47))])

def cable(spec):
    P=np.asarray(spec);K=[]
    for t in np.linspace(0.,1.,96):
        q=P[0]*(1-t)**3+P[1]*3*t*(1-t)**2+P[2]*3*t*t*(1-t)+P[3]*t**3
        d=3*(1-t)**2*(P[1]-P[0])+6*(1-t)*t*(P[2]-P[1])+3*t*t*(P[3]-P[2])
        d=d/np.linalg.norm(d);a=np.cross(d,(0.,0.,1.));a=a/np.linalg.norm(a);b=np.cross(d,a)
        c=np.arange(64)*math.tau/64
        K.append(q+1.92*np.cos(c)[:,None]*a+1.92*np.sin(c)[:,None]*b)
    return np.asarray(K)

def ribbon():
    A=np.asarray(((48.12,6.15),(48.35,8.72),(49.54,10.89),(52.67,11.14),(56.13,10.94),
       (63.72,9.57),(72.04,8.91),(79.64,7.1),(84.17,5.9),(82.53,4.58),(74.05,3.64),
       (64.01,2.53),(55.60,2.63),(51.26,3.53),(49.25,4.68)))
    Q=[]
    for k in range(len(A)):
        a,b,c,d=(A[(k+i)%len(A)] for i in (-1,0,1,2))
        for t in np.arange(9)/9:
            w=.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)
            E=.5*((-a+c)+2*(2*a-5*b+4*c-d)*t+3*(-a+3*b-3*c+d)*t*t)
            m=np.array((-E[1],E[0]));m=m/np.linalg.norm(m)
            p=rr(3.23,.76,.345);r=w+p[:,1,None]*m
            Q.append(np.c_[np.full(len(r),BAND_X)+p[:,0],r])
    return np.asarray(Q)

def proof():
    R=solid("Photo only linen rust loop elastomer weave",(.287,.205,.119),.766)
    L=solid("Photo only natural graphite cable insulation",(.241,.256,.225),.711)
    S=solid("Photo only bright connector metal",(.555,.553,.485),.339,.73)
    mesh("Photo only removable loop passes through rear eye",sweep(ribbon(),True),R,True)
    mesh("Photo only inserted model C plug",sweep(male(),True),S)
    mesh("Photo only cable overmold",sweep(overmold()),L,True)
    Q=((CX,FY-13.31,CZ),(CX,FY-43.1,CZ-.02),(CX-48.8,FY-58.3,3.3),(CX-105.3,FY-99.3,1.99))
    mesh("Photo only data lead extends past the frame",sweep(cable(Q)),L,True)

def studio_tone(sc):
    L=(
       ((-.226,-.129,.313),4.20,.111,.111,(1.,.874,.754),(.001,-.004,.011)),
       ((.211,-.195,.133),2.17,.094,.106,(.873,.927,1.),(.002,-.012,.009)),
       ((.242,.242,.161),2.60,.096,.103,(1.,.933,.854),(.002,.014,.012)))
    for o,(p,w,a,b,c,t) in zip([o for o in sc.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c
        orient(o,t)
    X=sc.world.node_tree.nodes["Background"].inputs
    X["Color"].default_value=(.126,.134,.150,1.);X["Strength"].default_value=.39
    sc.view_settings.exposure=-.17
    K=bpy.data.materials.get("Temporary - matte gray")
    if K:K.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.191,.224,.208,1.)

def render(out,mode,view,w="1920",spp="64"):
    V={"hero":((.119,-.169,.147),(0.,.004,.009),.145),
       "detail":((-.098,-.132,.059),(0.,-.026,.008),.101),
       "use":((.122,-.185,.156),(0.,.011,.009),.180),
       "layers":((.125,-.181,.183),(.018,.008,.028),.182)}
    p,t,s=V[view];f=out/(mode+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ASSET,mode)
    if view=="use":proof()
    if view=="layers":
        for n in (UPPER,BODY,EYE):
            O=sc.objects[n]
            O.matrix_world=Matrix.Translation((.036,.013,.047))@O.matrix_world
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.001
    studio_tone(sc)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    p=outdir(r)
    if a=="build" and not args:return build(p)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(p,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(p,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use|layers [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
