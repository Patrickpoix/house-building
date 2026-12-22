"""H436 / Alder: screenless drawing tablet, pressure stylus and parking channel.
Original home-desk design. Physical positions can be re-opened in BLEND and GLB,
but no digitizer, drawing, Bluetooth or sensitivity performance is claimed.
Class reference: https://wacom.com/en-jp/products/pen-tablets/wacom-intuos
https://www.wacom.com/en-us/products/pen-tablets/wacom-intuos-pro?id=45
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|dock [px] [spp]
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

ID="H436"
BASE="01 Low edged shell with recessed interior tray"
FRAME="02 Warm ceramic active-area surround"
MAT="03 Screenless pressure work field"
SWITCH="04 Left structural key canyon and dial socket"
KEYS=("05 Paler shortcut key 1","06 Paler shortcut key 2","07 Paler shortcut key 3","08 Paler shortcut key 4")
DIAL="09 Fluted warm bronze rotary cap"
AXLE="10 Recessed control dial core"
DOCK="11 Open stylus parking channel"
FEET=("12 Front soft runner","13 Rear soft runner")
PEN="14 Warm matte stylus barrel"
GRIP="15 Tactile graphite stylus grip"
RING="16 Stylus collar"
TIP="17 Independent compressible stylus point"
ROCKER="18 Stylus side rocker"
TELL="19 Small amber pairing indicator"
WARM="Warm mist clay powder coat"
PALE="Fine toasted ceramized surround"
SLATE="Graphite eucalyptus textured drawing surface"
SAGE="Muted dark eucalyptus elastomer"
METAL="Warm burnished tonal bronze"
AMBER="Amber pinpoint status lens"
GRPH="Dark clay pressure nib polymer"
MUTE="Warm dust gray detent buttons"
RUBBER="Soft charcoal runner and stylus grip"
ACTIVE_X=22.0
ACTIVE_Y=-6.74
AX=206.0
AY=128.0
AZ=9.82
CTRL_X=-112.0
KEY_Y=(-47.,-25.7,25.1,46.5)
PARK_X=-50.6
PARK_Y=72.29
DOCK_Z=9.78
RINGY=1.06
E=12
N=16
PRESS="Physical short throw"
NIB="Short pressure nib travel"

class Patch:
    def __init__(self):
        self.P=[];self.F=[];self.U=[];self.D={}
    def at(self,p):
        q=tuple(round(float(v),7) for v in p)
        if q not in self.D:self.D[q]=len(self.P);self.P.append(q)
        return self.D[q]
    def face(self,A):
        self.F.append(tuple(self.at(p) for p in A))
        self.U.extend((.5+p[0]/285.,.5+p[1]/181.) for p in A)
    def bridge(self,a,b):
        for i in range(len(a)):
            j=(i+1)%len(a)
            self.face((a[i],a[j],b[j]));self.face((a[i],b[j],b[i]))
    def sheet(self,P):
        for i in range(len(P)-1):
            for j in range(len(P[i])-1):
                self.face((P[i,j],P[i+1,j],P[i+1,j+1]))
                self.face((P[i,j],P[i+1,j+1],P[i,j+1]))
    def cap(self,A):
        c=np.mean(A,axis=0)
        for i in range(len(A)):self.face((c,A[i],A[(i+1)%len(A)]))
    def data(self):return np.asarray(self.P),self.F,self.U

def rr(w,d,r,x=0.,y=0.):
    Q=[]
    for j,(a,b) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(j*math.pi/2,(j+1)*math.pi/2,N)
        Q.extend(np.c_[x+a*(w/2-r)+r*np.cos(t),y+b*(d/2-r)+r*np.sin(t)])
    return np.asarray(Q)

def zshape(P,h):
    return np.c_[P,np.full(len(P),h)]

def stack(spec):
    return np.asarray([zshape(rr(w,d,r,x,y),z) for w,d,r,z,x,y in spec])

def soften(x):
    q=np.clip(x,0.,1.)
    return q*q*(3.-2.*q)

def base():
    # Closed perimeter sweep ending in the floor of the shallow top tray.
    return stack(((264.82,168.34,18.93,1.52,0.,0.),(273.15,176.59,23.02,2.76,0.,0.),
      (277.10,180.18,24.80,4.49,0.,0.),(277.52,180.62,25.17,7.19,0.,0.),
      (274.53,177.61,24.11,8.82,0.,0.),(271.94,175.3,22.68,9.39,0.,0.),
      (261.66,165.88,20.74,9.39,0.,-.31),(259.40,164.26,19.44,8.39,0.,-.31),
      (259.40,164.26,19.44,4.92,0.,-.31),(257.39,162.81,19.0,4.72,0.,-.31)))

def bezel():
    S=[]
    for w,d,r,z,x,y in ((215.70,142.64,11.60,4.60,23.1,-5.46),(216.48,143.60,12.07,6.43,23.1,-5.46),
        (216.01,143.04,11.89,8.63,23.1,-5.46),(214.02,141.24,10.85,9.41,23.1,-5.46),
        (206.85,128.81,6.52,9.49,ACTIVE_X,ACTIVE_Y),(205.04,127.04,5.66,8.92,ACTIVE_X,ACTIVE_Y),
        (205.04,127.04,5.66,6.52,ACTIVE_X,ACTIVE_Y),(206.20,128.23,6.24,4.60,ACTIVE_X,ACTIVE_Y)):
        S.append(zshape(rr(w,d,r,x,y),z))
    return np.asarray(S)

def working():
    return stack(((AX-.76,AY-.69,5.37,6.18,ACTIVE_X,ACTIVE_Y),(AX+.23,AY+.22,5.95,6.70,ACTIVE_X,ACTIVE_Y),
      (AX+.23,AY+.22,5.95,8.75,ACTIVE_X,ACTIVE_Y),(AX+.05,AY+.07,5.88,9.55,ACTIVE_X,ACTIVE_Y),
      (AX-.49,AY-.62,5.68,AZ,ACTIVE_X,ACTIVE_Y)))

def box(l,r,d,u):
    t=np.arange(E)/E
    return np.r_[np.c_[l+(r-l)*t,np.full(E,d)],np.c_[np.full(E,r),d+(u-d)*t],
      np.c_[r-(r-l)*t,np.full(E,u)],np.c_[np.full(E,l),u-(u-d)*t]]

def slots():
    Q=Patch();C=(KEY_Y[0],KEY_Y[1],RINGY,KEY_Y[2],KEY_Y[3])
    ys=np.r_[-61.18,(np.asarray(C[:-1])+C[1:])/2,61.18]
    xa=-129.46;xb=-94.54;upper=10.12;bottom=4.60
    for j,y in enumerate(C):
        P=box(xa,xb,ys[j],ys[j+1]);a=zshape(P,upper);b=zshape(P,bottom)
        k=box(-1.,1.,-1.,1.);k=k/(np.sum(abs(k)**(2. if j==2 else 5.4),axis=1)**(1/(2. if j==2 else 5.4)))[:,None]
        w,d=(25.6,25.6) if j==2 else (22.45,12.14)
        for s,z in ((1.055,upper),(1.019,9.87),(1.,9.66),(1.,6.43),(1.058,bottom)):
            p=zshape(k*np.array((w/2,d/2))*s+[CTRL_X,y],z);Q.bridge(a,p);a=p
        Q.bridge(a,b)
    xx=np.linspace(xa,xb,E+1)
    yy=np.r_[np.concatenate([np.linspace(a,b,E,endpoint=False) for a,b in zip(ys[:-1],ys[1:])]),ys[-1]]
    C=np.r_[np.c_[xx[:-1],np.full(E,yy[0])],np.c_[np.full(len(yy)-1,xx[-1]),yy[:-1]],
      np.c_[xx[:0:-1],np.full(E,yy[-1])],np.c_[np.full(len(yy)-1,xx[0]),yy[:0:-1]]]
    def outline(w,d,r,z):
        A=np.asarray(C,float).copy()
        A[:,0]-=CTRL_X;A[:,0]*=w/np.ptp(A[:,0]);A[:,1]*=d/np.ptp(A[:,1])
        K=np.array((w/2-r,d/2-r));J=np.clip(A,-K,K);X=A-J
        f=np.linalg.norm(X,axis=1)>r;A[f]=J[f]+r*X[f]/np.linalg.norm(X[f],axis=1)[:,None]
        A[:,0]+=CTRL_X
        return zshape(A,z)
    a=zshape(C,upper)
    for w,d,r,z in ((38.21,125.24,8.3,upper),(39.6,126.8,9.24,9.67),(39.6,126.8,9.24,6.51),
                     (38.21,125.24,8.3,bottom)):
        P=outline(w,d,r,z);Q.bridge(a,P);a=P
    Q.bridge(a,zshape(C,bottom))
    return Q.data()

def pill(w,h,p=5.4):
    B=box(-1.,1.,-1.,1.);U=B/(np.sum(abs(B)**p,axis=1)**(1./p))[:,None]
    return U*np.array([w/2,h/2])

def key(y):
    p=[]
    for w,h,z in ((21.61,11.28,7.04),(21.86,11.49,7.34),(21.86,11.49,9.63),
                  (21.74,11.36,10.69),(20.69,10.61,11.32),(19.19,9.78,11.54)):
        p.append(zshape(pill(w,h)+[CTRL_X,y],z))
    return np.asarray(p)

def rotary(profiles,noise=False):
    t=np.arange(160)*math.tau/160.
    N=np.cos(t*40)**2
    A=[]
    for r,z in profiles:
        a=r+(.155*N if noise and 11.35<z<14.7 else 0.)
        A.append(np.c_[CTRL_X+a*np.cos(t),RINGY+a*np.sin(t),np.full(len(t),z)])
    return np.asarray(A)

def pads(y):
    return stack(((188.36,8.14,2.99,0.,0.,y),(195.38,9.01,3.34,.33,0.,y),
        (199.64,10.48,4.02,.99,0.,y),(199.64,10.48,4.02,2.00,0.,y),
        (191.53,9.51,3.87,2.52,0.,y)))

def top_dock(x,y):
    q=y-PARK_Y
    return DOCK_Z+.049*q*q+.104*soften((abs(x-21.4)-55.)/13.)

def dock_grid(w,d,r,kind):
    t=np.linspace(-w/2,w/2,111);u=np.linspace(-1.,1.,26);P=[]
    for x in t:
        half=d/2-r+np.sqrt(max(0.,r*r-max(0.,abs(x)-(w/2-r))**2))
        X=21.4+x;y=PARK_Y+half*u
        Z=top_dock(X,y) if kind=="top" else np.full(len(y),4.60)
        P.append(np.c_[np.full(len(y),X),y,Z])
    return np.asarray(P)

def dock():
    H=dock_grid(164.5,16.15,5.77,"top");L=dock_grid(162.1,15.03,5.31,"bottom");Q=Patch()
    def edge(A):
        return np.r_[A[:-1,0],A[-1,:-1],A[:0:-1,-1],A[0,:0:-1]]
    Q.sheet(H);Q.sheet(L)
    a=edge(L)
    for t in (.26,.62,1.):
        b=edge(L)*(1-t)+edge(H)*t;Q.bridge(a,b);a=b
    return Q.data()

def lathe(S,oval=1.):
    T=np.arange(100)*math.tau/100.
    return np.asarray([np.c_[r*np.cos(T),oval*r*np.sin(T),np.full(len(T),z)] for r,z in S])

def penbar():
    return lathe(((4.05,53.23),(4.69,54.36),(5.08,57.64),(5.11,68.14),(5.09,105.38),
       (4.87,123.61),(4.64,139.24),(4.14,145.25),(3.59,147.35),(2.51,148.84),
       (1.52,149.76),(.73,150.05)),.96)

def gripper():
    return lathe(((2.46,8.31),(2.89,9.28),(3.36,11.71),(3.86,15.26),
       (4.56,21.19),(5.22,28.23),(5.40,34.57),(5.33,39.41),(5.26,45.21),
       (5.15,50.94),(4.98,55.66),(4.53,57.88)),.96)

def ring_for_pen():
    return lathe(((1.02,4.23),(1.39,4.53),(1.80,5.42),(2.40,7.16),(2.57,8.12),(2.56,9.04),
      (1.98,10.97),(1.20,11.15),(.89,9.41),(.89,5.16)),.99)

def needle():
    return lathe(((.178,0.),(.372,.064),(.521,.17),(.665,.87),(.704,2.86),(.706,4.81),(.772,6.14),
       (.781,7.19),(.543,7.88)),.98)

def rocker():
    # In pen-local coordinates the Y faces are recessed into the rubber shoulder.
    A=[]
    for w,h,r,y in ((2.89,19.2,1.21,4.45),(3.18,20.55,1.31,4.93),
       (3.46,21.23,1.5,5.40),(3.41,21.09,1.47,5.68),(2.89,20.13,1.25,5.82)):
        q=rr(w,h,r,0.,41.20);A.append(np.c_[q[:,0],np.full(len(q),y),q[:,1]])
    return np.asarray(A)

def light():
    return stack(((4.3,1.88,.81,9.71,-117.0,59.71),(4.65,2.09,.92,10.02,-117.0,59.71),
       (4.53,2.02,.90,10.32,-117.0,59.71),(4.24,1.79,.82,10.47,-117.0,59.71)))

def sweep(A,loop=False):
    Q=Patch()
    for a,b in zip(A[:-1],A[1:]):Q.bridge(a,b)
    if loop:Q.bridge(A[-1],A[0])
    else:Q.cap(A[0]);Q.cap(A[-1])
    return Q.data()

def finish_art(out):
    rng=np.random.default_rng(436234);n=RESOLUTION
    t=(np.arange(n,dtype=np.float32)+.5)/n;u=t[None,:];v=t[:,None]
    l=lattice(rng,27);g=lattice(rng,184);f=lattice(rng,715)
    a=(1.+.045*l+.017*g+.023*f)[...,None]*np.array([.559,.396,.306],np.float32)
    W=material(out,WARM,a,.566+.032*l+.037*f,.0026*g+.0039*f,278.)
    x=(u-.5)*285.;y=(v-.5)*181.
    guide=np.zeros((n,n),np.float32)
    for h in (-1.,1.):
        for k in (-1.,1.):
            X=h*(x-ACTIVE_X);Y=k*(y-ACTIVE_Y)
            D1=np.clip((.31-abs(X-94.6))*11.,0.,1.)*(Y>50.2)*(Y<57.9)
            D2=np.clip((.31-abs(Y-57.5))*11.,0.,1.)*(X>88.1)*(X<94.9)
            guide=np.maximum(guide,np.maximum(D1,D2))
    c=(1.+.018*l+.023*g+.015*f)[...,None]*np.array([.181,.237,.223],np.float32)
    c=c*(1.-guide[...,None]*.45)+guide[...,None]*np.array([.294,.333,.278],np.float32)
    M=material(out,SLATE,c,.714+.019*g+.028*f-.046*guide,.0031*g+.0047*f,208.)
    return W,M

def solid(n,c,r,m=0.):
    a=bpy.data.materials.new(n);a.use_nodes=True;a.diffuse_color=(*c,1)
    q=a.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return a

def mesh(n,data,mat,soft=False):
    P,F,U=data
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Bad source "+n)
    q.materials.append(mat);q.uv_layers.new(name="Alder physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for p in q.polygons:p.material_index=0;p.use_smooth=soft
    b=bmesh.new();b.from_mesh(q);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(q);b.free();q.update()
    o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o)
    if n in KEYS or n==TIP:
        o.shape_key_add(name="Basis");s=o.shape_key_add(name=PRESS if n in KEYS else NIB)
        for a in s.data:a.co.z+=-.00064 if n in KEYS else .00044
        s.value=0.
    return o

def park_matrix():
    return Matrix.Translation((PARK_X*.001,PARK_Y*.001,.01520))@Matrix.Rotation(math.pi/2,4,"Y")

def write_matrix():
    return Matrix.Translation((.024,-.017,(AZ+.145)*.001))@Matrix.Rotation(math.radians(24.),4,"Y")@Matrix.Rotation(math.radians(-15.),4,"X")

def assemble(out):
    W,M=finish_art(out)
    A=solid(PALE,(.625,.506,.391),.576);C=solid(SAGE,(.299,.350,.295),.610)
    B=solid(METAL,(.561,.391,.231),.362,.68);D=solid(RUBBER,(.132,.160,.130),.766)
    K=solid(MUTE,(.506,.431,.346),.573);P=solid(GRPH,(.125,.141,.131),.6)
    X=solid(AMBER,(.621,.401,.153),.369);n=X.node_tree.nodes["Principled BSDF"].inputs
    n["Emission Color"].default_value=(.782,.421,.121,1.);n["Emission Strength"].default_value=.12
    mesh(BASE,sweep(base()),W,True);mesh(FRAME,sweep(bezel(),True),A)
    mesh(MAT,sweep(working()),M)
    mesh(SWITCH,slots(),C)
    for n,y in zip(KEYS,KEY_Y):mesh(n,sweep(key(y)),K)
    mesh(DIAL,sweep(rotary(((12.26,10.72),(12.55,11.33),(12.61,11.84),(12.61,14.25),
       (12.32,14.72),(11.64,15.04),(10.81,15.18)),True)),B,True)
    mesh(AXLE,sweep(rotary(((10.87,6.11),(11.25,6.55),(11.68,7.62),(11.68,10.48),
      (11.37,11.61),(10.61,12.03)))),B)
    mesh(DOCK,dock(),C)
    for n,y in zip(FEET,(-57.11,57.11)):mesh(n,sweep(pads(y)),D)
    for o in (mesh(PEN,sweep(penbar()),A,True),mesh(GRIP,sweep(gripper()),D,True),
      mesh(RING,sweep(ring_for_pen(),True),B),mesh(TIP,sweep(needle()),P,True),
      mesh(ROCKER,sweep(rocker()),B,True)):
        o.matrix_world=park_matrix()
    mesh(TELL,sweep(light()),X)

def owned():
    return {BASE:WARM,FRAME:PALE,MAT:SLATE,SWITCH:SAGE,
       **{n:MUTE for n in KEYS},DIAL:METAL,AXLE:METAL,DOCK:SAGE,**{n:RUBBER for n in FEET},
       PEN:PALE,GRIP:RUBBER,RING:METAL,TIP:GRPH,ROCKER:METAL,TELL:AMBER}

def outdir(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from main checkout")
    return Path.cwd()/"assets"/"Studio"/ID/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    assemble(out);bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False)

def inspect(o,m,fmt):
    q=[c.material for c in o.material_slots]
    if len(q)!=1 or q[0] is None or q[0].name!=m or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Wrong actual texture or UV "+o.name)
    if fmt=="blend" and m in (WARM,SLATE):
        I=[n.image for n in q[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(I)<3 or not all(i.packed_file and min(i.size)>=2048 for i in I):raise ValueError("Missing packed tablet finish")
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q=e.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);e.to_mesh_clear()
    if fmt=="glb" and any(not r.is_manifold for r in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    n=sum(not r.is_manifold or not r.is_contiguous for r in b.edges)
    t=sum(p.calc_area()<1.e-14 for p in b.faces);v=b.calc_volume(signed=True)
    if n or t or v<=0:raise ValueError("Incorrect actual solid "+str((o.name,n,t,v)))
    P=np.asarray([tuple(v.co) for v in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def hit(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(p)*.001,Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def path(s,k,j):
    o=s.objects[k]
    if o.data.shape_keys is None:raise ValueError("Direction stimulus missing on "+k)
    key=o.data.shape_keys.key_blocks.get(PRESS if k in KEYS else NIB)
    if key is None:raise ValueError("Actual morph target lost on "+k)
    key.value=j;bpy.context.view_layer.update()

def audit(out,fmt):
    sc=load(out,ID,fmt);bpy.context.view_layer.update()
    E=owned();S={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(S)!=set(E):raise ValueError("Wrong part count")
    def get(n):return inspect(S[n],E[n],fmt)
    M={n:get(n) for n in E}
    for n,k in ((BASE,FRAME),(FRAME,MAT),(BASE,DOCK),(BASE,SWITCH),(TELL,SWITCH),(PEN,GRIP),(GRIP,ROCKER),(RING,GRIP),
      (DIAL,AXLE),*((k,BASE) for k in FEET)):
        if not M[n][1].overlap(M[k][1]):raise ValueError("Unseated actual parts "+str((n,k)))
    B,T=M[MAT];g=np.ptp(B,axis=0)
    if not (206.0<g[0]<206.35 and 128.0<g[1]<128.36):raise ValueError("Sizing lost in archive")
    h=[]
    for x in np.linspace(ACTIVE_X-98.,ACTIVE_X+98.,13):
        for y in np.linspace(ACTIVE_Y-58.1,ACTIVE_Y+58.1,9):
            q=hit(T,(x,y,37.),(0,0,-1),40.)
            if q is None or abs(q[2]-AZ)>.020:raise ValueError("The archive lacks a continuous working surface")
            h.append(float(q[2]))
    d=[]
    for key,y in zip(KEYS,KEY_Y):
        A,Q=M[key]
        if not 11.52<A[:,2].max()<11.57 or abs(A[:,1].mean()-y)>.01:raise ValueError("Wrong resting key location")
        if Q.overlap(M[SWITCH][1]):raise ValueError("Resting key intersects the frame")
        path(sc,key,1.)
        B,U=get(key)
        if U.overlap(M[SWITCH][1]) or not .624<A[:,2].max()-B[:,2].max()<.655:
            raise ValueError("Actual mechanical button travel is blocked")
        d.append(float(A[:,2].max()-B[:,2].max()))
        path(sc,key,0.)
    if M[AXLE][1].overlap(M[SWITCH][1]):
        raise ValueError("Command wheel cannot sit inside its bore")
    nud=M[TIP][0]
    path(sc,TIP,1.);P,K=get(TIP)
    if not .425<P[:,0].mean()-nud[:,0].mean()<.459:raise ValueError("Actual nib did not shorten under pressure")
    path(sc,TIP,0.)
    support=[]
    for x in np.linspace(-13.1,42.1,15):
        for y in (PARK_Y-2.4,PARK_Y,PARK_Y+2.4):
            A=hit(M[DOCK][1],(x,y,25.),(0,0,-1),20.)
            if A is None:raise ValueError("Parking channel is not continuous")
            if not -.025<top_dock(x,y)-A[2]<.02:raise ValueError("Actual curved parking channel is deformed")
            support.append(float(A[2]))
    park=[]
    for x,y,z in M[GRIP][0]:
        if z>10.308:continue
        q=hit(M[DOCK][1],(x,y,25.),(0,0,-1),20.)
        if q is None:raise ValueError("Pen did not rest over its actual cradle")
        park.append(float(z-q[2]))
    if not park or not .004<min(park)<.072:
        raise ValueError("Pen floats above or penetrates the actual cradle")
    R=write_matrix()@park_matrix().inverted()
    writing_gap=min((R@(Vector(q)*.001)).z*1000. for q in nud)-AZ
    if not .015<writing_gap<.049:raise ValueError("Demonstration nib misses the actual drawing plane")
    report=dict(status="passed",format=fmt,parts=len(M),active_surface_laser_probes=len(h),
      dock_curve_probes=len(support),parked_minimum_gap_mm=min(park),writing_gap_mm=writing_gap,
      actual_key_travel_mm=d,actual_nib_travel_mm=float(P[:,0].mean()-nud[:,0].mean()),
      scope="A physical pen tablet and passive stylus geometry study, not an electronic device.")
    with (out/("h436-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def scene_tone(sc):
    L=(
      ((-.420,-.178,.519),12.2,.204,.161,(1.,.880,.766),(0.,-.003,.014)),
      ((.337,-.377,.304),7.12,.152,.194,(.885,.929,1.),(.011,-.009,.018)),
      ((.379,.408,.341),7.00,.162,.191,(1.,.937,.867),(.013,.011,.018)))
    for o,(p,w,a,b,c,t) in zip([o for o in sc.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,t)
    I=sc.world.node_tree.nodes["Background"].inputs
    I["Color"].default_value=(.135,.142,.154,1.);I["Strength"].default_value=.34
    sc.view_settings.exposure=-.18
    q=bpy.data.materials.get("Temporary - matte gray")
    if q:q.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.199,.231,.214,1.)

def render(out,mode,view,w="1920",spp="64"):
    V={"hero":((.194,-.286,.356),(0.,-.003,.013),.406),
       "detail":((-.232,-.238,.233),(-.103,.001,.012),.238),
       "dock":((.108,.245,.202),(.029,.063,.017),.265),
       "use":((.201,-.349,.326),(0.,.004,.037),.407)}
    p,t,s=V[view];f=out/(mode+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ID,mode)
    if view=="use":
        for name in (PEN,GRIP,RING,TIP,ROCKER):
            o=sc.objects[name]
            # Native and GLB both store the pen meshes in their common local frame.
            o.matrix_world=write_matrix()@park_matrix().inverted()@o.matrix_world
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.001
    scene_tone(sc)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    p=outdir(r)
    if a=="build" and not args:return build(p)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(p,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(p,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use|dock [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
