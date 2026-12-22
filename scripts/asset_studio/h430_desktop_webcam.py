"""H430 / Peat: home desktop webcam with a real translating privacy shutter.
Original form; no claims about electronics, recording, or measured optical performance.
Class reference for an occluding built-in privacy shutter:
https://www.elgato.com/ww/en/p/facecam-mk2
and body scale / assembly: https://support.logi.com/hc/en-us/articles/8076748576663-Specification-BRIO-500
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|closed|rear|tilt [px] [spp]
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

ID="H430"
WOOD="01 Weighted waxed smoked ash plinth"
FOOT="02 Soft anti slip foot"
NECK="03 Recurved adjustable support"
JOINT="04 Lower camera swivel barrel"
CASE="05 Mineral sage camera capsule"
FRONT="06 Anthracite front optical bezel"
BACK="07 Recessed rear connection panel"
BARREL="08 Champagne lens retaining tube"
LENS="09 Convex coated front lens"
STOP="10 Dark optical aperture back"
UP="11 Upper captive blind rail"
LOW="12 Lower captive blind rail"
SLIDE="13 Opaque clay privacy slider"
UT="14 Upper slider tongue"
LT="15 Lower slider tongue"
GRIP="16 Satin raised shutter thumb pad"
PORT="17 Recessed metal USB C surround"
TONGUE="18 Rear USB C insulating tongue"
PIN="19 Low output status light"
OAK="Smoked natural ash wax finish"
SAGE="Dusty sage blasted magnesium"
GRAPH="Soft graphite optical housing"
BROWN="Burnt cinnamon ceramic shutter"
BRASS="Brushed nickel bronze"
GLASS="Low reflection blue gray optical glass"
FOAM="Warm charcoal non slip rubber"
DIODE="Warm amber low output status mark"
CZ=67.5
CX=-12.8
PARK=19.8
SHIFT=CX-PARK
PIV=(0.,4.56,44.00)
MOVE=(SLIDE,UT,LT,GRIP)
HEAD=(CASE,FRONT,BACK,BARREL,LENS,STOP,UP,LOW,*MOVE,PORT,TONGUE,PIN)
MORPH="Cover lens privacy detent"
N=16

def rr(w,h,r,cx=0.,cy=0.):
    A=[]
    for j,(i,k) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(j*math.pi/2,(j+1)*math.pi/2,N)
        A.extend(np.c_[cx+i*(w/2-r)+r*np.cos(t),cy+k*(h/2-r)+r*np.sin(t)])
    return np.asarray(A)

def xz(A,y):
    return np.c_[A[:,0],np.full(len(A),y),A[:,1]]

def ring_table(items):
    return np.asarray([np.c_[rr(w,d,r,x,y),np.full(N*4,z)] for w,d,r,z,x,y in items])

def front_shape(w,h,r,y):
    return xz(rr(w,h,r,0.,CZ),y)

def lips():
    return np.asarray([front_shape(w,h,r,y) for w,h,r,y in
      ((82.10,28.13,8.28,-18.64),(85.39,31.29,10.05,-17.65),(87.20,33.23,11.03,-15.33),
       (88.40,34.15,11.54,-12.62),(88.66,34.37,11.56,11.96),(88.10,33.81,11.21,15.44),
       (85.66,31.67,10.10,18.01),(82.26,28.32,8.32,19.23),
       (78.4,24.84,8.01,19.18),(79.17,25.61,8.14,15.36),
       (79.17,25.61,8.14,-14.01),(78.55,25.04,8.11,-17.47),(78.36,24.94,8.04,-18.64))])

def subdivide_boundary(A):
    # Include straight spans before radial mapping; a single top-edge chord
    # would flatten the apparent lens hole across its center.
    B=[]
    for p,q in zip(A,np.roll(A,-1,axis=0)):
        n=max(1,int(math.ceil(np.linalg.norm(q-p)/2.0)))
        B.extend(p+(q-p)*t for t in np.arange(n)/n)
    return np.asarray(B)

def dense_panel(front):
    if front:
        A=subdivide_boundary(rr(81.04,27.50,8.01,0.,CZ));p=np.array((CX,CZ))
        param=((9.28,-18.62),(9.05,-18.29),(8.87,-17.94),(8.87,-15.04),(9.14,-14.81))
        q=(A-p);q=q/np.linalg.norm(q,axis=1)[:,None]
        # Aperture outer edge to depth. Same angular loop throughout the part.
        op=[xz(p+r*q,y) for r,y in param]
        O=(xz(A,-18.62),xz(A,-14.81))
    else:
        A=subdivide_boundary(rr(81.75,27.40,8.01,0.,CZ));p=np.array((18.05,CZ-2.20))
        q=(A-p);q=q/np.linalg.norm(q,axis=1)[:,None]
        q=q/(np.sum(abs(q)**3.7,axis=1)**(1/3.7))[:,None]
        op=[xz(p+q*np.array((4.74*s,2.22*s)),y) for s,y in
            ((1.11,19.18),(1.029,18.91),(1.,18.61),(1.,15.38),(1.11,15.01))]
        O=(xz(A,19.18),xz(A,15.01))
    return np.asarray([O[0],*op,O[1]])

def lathe(cx,cz,profiles):
    T=np.arange(96)*math.tau/96
    C=np.cos(T);S=np.sin(T)
    return np.asarray([np.c_[cx+r*C,np.full(len(C),y),cz+r*S] for r,y in profiles])

def retainer():
    return lathe(CX,CZ,((8.18,-16.62),(8.57,-16.44),(9.02,-16.02),(9.02,-13.09),
       (8.58,-11.47),(8.54,-9.89),(7.57,-9.70),(7.34,-10.79),(7.34,-14.98),
       (7.56,-16.02),(7.91,-16.52)))

def optical():
    return lathe(CX,CZ,((7.48,-14.56),(7.72,-14.78),(7.73,-15.46),(7.43,-15.99),
       (6.78,-16.48),(5.83,-16.84),(4.72,-17.03),(3.35,-17.16),(1.92,-17.23),(.68,-17.26)))

def wood():
    return ring_table(((67.8,51.3,14.88,1.96,0.,3.8),(72.2,55.9,17.26,2.61,0.,3.8),
       (74.5,58.1,18.41,4.78,0.,3.8),(74.5,58.1,18.41,8.96,0.,3.8),
       (72.9,56.5,17.88,11.01,0.,3.8),(68.1,51.73,15.25,12.20,0.,3.8),
       (60.2,44.9,13.32,12.31,0.,3.8)))

def rubber():
    return ring_table(((65.64,49.35,13.99,0.,0.,3.8),(67.56,51.41,14.81,.41,0.,3.8),
      (68.66,52.09,15.11,1.17,0.,3.8),(68.66,52.09,15.11,2.41,0.,3.8),
      (66.7,50.16,14.7,2.84,0.,3.8)))

def neck():
    return ring_table(((20.8,21.6,6.76,10.83,0.,5.91),(23.0,22.4,6.82,12.22,0.,6.06),
      (22.1,21.1,6.23,14.18,0.,7.18),(18.7,18.7,5.72,18.3,0.,10.17),
      (15.5,14.3,4.31,25.17,0.,12.28),(14.22,13.32,4.03,32.64,0.,10.52),
      (16.4,15.9,5.03,38.62,0.,6.99),(18.62,17.84,5.86,43.2,0.,4.81),
      (17.11,14.29,4.96,46.41,0.,4.59),(15.17,10.74,4.29,49.31,0.,4.31),
      (13.93,8.74,4.0,52.81,0.,4.21)))

def hinge():
    T=np.arange(96)*math.tau/96
    return np.asarray([np.c_[np.full(len(T),x),PIV[1]+r*np.cos(T),PIV[2]+r*np.sin(T)] for r,x in
      ((4.64,-12.21),(5.40,-11.94),(6.25,-11.28),(6.54,-10.27),(6.54,10.27),
       (6.26,11.24),(5.43,11.96),(4.64,12.23))])

def slider():
    return np.asarray([xz(rr(w,h,r,PARK,CZ),y) for w,h,r,y in
      ((21.14,20.27,5.82,-23.43),(22.35,21.53,6.34,-23.08),(22.86,22.08,6.62,-22.58),
       (22.86,22.08,6.62,-21.58),(21.91,21.09,6.18,-21.11))])

def thumb():
    return np.asarray([xz(rr(w,h,r,PARK+3.4,CZ+.23),y) for w,h,r,y in
      ((6.6,10.4,2.08,-24.81),(7.43,11.98,2.27,-24.55),(7.91,12.36,2.55,-24.04),
       (7.76,12.11,2.41,-23.35),(6.95,11.20,2.21,-22.88))])

def tongue(sign):
    return np.asarray([xz(rr(w,h,r,PARK,CZ+sign*11.22),y) for w,h,r,y in
      ((14.44,2.42,.78,-23.408),(14.63,2.63,.87,-23.17),(14.63,2.63,.87,-21.37),
       (14.45,2.46,.79,-21.103))])

def rails(sign):
    # Asymmetric open C section, turned toward the matching slider tongue.
    Q=np.array(((-24.81,10.66),(-24.81,13.83),(-24.46,14.16),(-20.22,14.16),(-19.76,13.78),
      (-18.98,12.35),(-18.28,11.43),(-20.91,11.43),(-20.91,12.70),(-23.62,12.70),
      (-23.62,10.66)))
    P=[]
    for x,s in ((-33.7,.825),(-33.02,.958),(-32.28,1.),(36.9,1.),(37.6,.958),(38.28,.825)):
        a=(Q[:,0]+21.32)*s-21.32;b=sign*((Q[:,1]-12.33)*s+12.33)
        P.append(np.c_[np.full(len(Q),x),a,CZ+b])
    return np.asarray(P)

def usb():
    A=[]
    for w,h,r,y in ((9.53,4.37,1.83,17.88),(9.93,4.69,1.94,18.34),(9.53,4.37,1.83,18.81),
      (8.18,3.24,1.48,18.81),(7.87,3.00,1.33,18.40),(7.87,3.00,1.33,14.01),
      (8.28,3.30,1.46,13.75),(9.31,4.12,1.81,13.75)):
        A.append(xz(rr(w,h,r,18.05,CZ-2.2),y))
    return np.asarray(A)

def usb_tongue():
    return np.asarray([xz(rr(w,h,r,18.05,CZ-2.20),y) for w,h,r,y in
      ((6.12,1.11,.42,13.22),(6.34,1.25,.49,13.60),(6.34,1.25,.49,16.88),
       (6.04,1.06,.41,17.27))])

def slit():
    # Tiny independent optical indicator in the front face; this is not a software/privacy LED claim.
    return np.asarray([xz(rr(w,h,r,-34.27,CZ-3.74),y) for w,h,r,y in
     ((3.63,1.43,.56,-18.91),(3.72,1.52,.61,-18.63),(3.64,1.42,.60,-18.37),(3.31,1.11,.48,-18.13))])

def rail_cap(P,idx):
    q=P[:,1:3]
    cross=lambda a,b,c:(q[b,0]-q[a,0])*(q[c,1]-q[a,1])-(q[b,1]-q[a,1])*(q[c,0]-q[a,0])
    sign=np.sign(sum(cross(idx[0],idx[j],idx[j+1]) for j in range(1,len(idx)-1)))
    row=list(idx);tri=[]
    while len(row)>3:
        for i,b in enumerate(row):
            a=row[i-1];c=row[(i+1)%len(row)]
            if sign*cross(a,b,c)<=1.e-9:continue
            if any(min(sign*cross(a,b,k),sign*cross(b,c,k),sign*cross(c,a,k))>=-1.e-9 for k in row if k not in (a,b,c)):continue
            tri.append((a,b,c));row.pop(i);break
        else:raise ValueError("Concave blind track cap did not triangulate")
    tri.append(tuple(row))
    return tri

def arrays(R,ring=False,uv="body",concave=False):
    j,n=R.shape[:2];P=R.reshape(-1,3);F=[];U=[]
    def pu(t):
        x,y,z=P[t]
        if uv=="wood":return (.5+x/77.,.5+(y-3.8)/61.)
        if uv=="head":return (.5+x/94.,.5+(z-CZ)/38.)
        return (.5+x/96.,.5+(y-4.)/61.)
    for i in range(j if ring else j-1):
        h=(i+1)%j
        for k in range(n):
            a=(k+1)%n;f=(i*n+k,i*n+a,h*n+a,h*n+k);F.append(f)
            if uv in ("wood","head"):U.extend(pu(t) for t in f)
            else:U.extend(((i/j,k/n),(i/j,(k+1)/n),((i+1)/j,(k+1)/n),((i+1)/j,k/n)))
    if not ring:
        if concave:
            a=tuple(reversed(range(n)));b=tuple((j-1)*n+q for q in range(n))
            for tri in rail_cap(P,a)+rail_cap(P,b):
                F.append(tri);U.extend(pu(t) for t in tri)
        else:
            P=np.r_[P,R[[0,-1]].mean(axis=1)]
            for i in range(n):
                k=(i+1)%n
                for q in ((j*n,k,i),(j*n+1,(j-1)*n+i,(j-1)*n+k)):
                    F.append(q);U.extend(pu(t) for t in q)
    return P,F,U

def solid(n,c,r,m=0.):
    a=bpy.data.materials.new(n);a.use_nodes=True;a.diffuse_color=(*c,1)
    q=a.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return a

def textures(out):
    rng=np.random.default_rng(43008);n=RESOLUTION
    k=(np.arange(n,dtype=np.float32)+.5)/n;u=k[None,:];v=k[:,None]
    l=lattice(rng,23);f=lattice(rng,106);t=lattice(rng,561)
    curve=v+.027*np.sin(math.tau*(1.12*u+.261))+.013*np.cos(math.tau*(.85*u+.33*v))
    g=np.sin(math.tau*(26.*curve+.21*l+.098*f))
    p=np.exp(-9.8*abs(np.sin(math.tau*(87.*curve+.17*l+.17*f))))*(.56+.44*t)
    A=(1.+.071*g+.073*l+.026*f-.102*p)[...,None]*np.array([.581,.383,.239],np.float32)
    W=material(out,OAK,A,.526+.032*l+.018*f+.034*p,.0069*g-.0082*p+.0016*t,79.0)
    g1=lattice(rng,47);f1=lattice(rng,683)
    S=(1.+.026*g1+.032*f1)[...,None]*np.array([.268,.387,.351],np.float32)
    M=material(out,SAGE,S,.50+.027*g1+.039*f1,.0011*g1+.0047*f1,90.0)
    return W,M

def mesh(n,R,m,ring=False,uv="body",concave=False,facets=False):
    P,F,U=arrays(R,ring,uv,concave)
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid source geometry "+n)
    q.materials.append(m);q.uv_layers.new(name="Peat physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for t in q.polygons:t.material_index=0;t.use_smooth=(not facets and len(t.vertices)==4)
    b=bmesh.new();b.from_mesh(q);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(q);b.free();q.update()
    o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o)
    if n in MOVE:
        o.shape_key_add(name="Basis");k=o.shape_key_add(name=MORPH)
        for v in k.data:v.co.x+=SHIFT*.001
        k.value=0.
    return o

def assemble(out):
    W,S=textures(out)
    B=solid(GRAPH,(.076,.105,.103),.61)
    C=solid(BROWN,(.618,.257,.157),.49,.052)
    T=solid(BRASS,(.519,.431,.318),.298,.72)
    F=solid(FOAM,(.086,.092,.087),.74)
    D=solid(DIODE,(.648,.477,.238),.38)
    q=D.node_tree.nodes["Principled BSDF"].inputs
    q["Emission Color"].default_value=(.789,.389,.081,1.);q["Emission Strength"].default_value=.15
    G=solid(GLASS,(.155,.243,.304),.152,.145)
    q=G.node_tree.nodes["Principled BSDF"].inputs
    q["Transmission Weight"].default_value=.38;q["Coat Weight"].default_value=.38
    q["Coat Roughness"].default_value=.106;q["IOR"].default_value=1.48
    mesh(WOOD,wood(),W,False,"wood");mesh(FOOT,rubber(),F)
    mesh(NECK,neck(),S);mesh(JOINT,hinge(),T)
    mesh(CASE,lips(),S,True,"head")
    mesh(FRONT,dense_panel(True),B,True,"head",False,True)
    mesh(BACK,dense_panel(False),S,True,"head",False,True)
    mesh(BARREL,retainer(),T,True)
    mesh(LENS,optical(),G)
    mesh(STOP,lathe(CX,CZ,((7.5,-12.1),(7.7,-11.839),(7.73,-9.92),(7.22,-9.67))),B)
    mesh(UP,rails(1),T,False,"head",True,True);mesh(LOW,rails(-1),T,False,"head",True,True)
    mesh(SLIDE,slider(),C);mesh(GRIP,thumb(),T)
    mesh(UT,tongue(1),C);mesh(LT,tongue(-1),C)
    mesh(PORT,usb(),T,True);mesh(TONGUE,usb_tongue(),B)
    mesh(PIN,slit(),D)

def expected():
    return {WOOD:OAK,FOOT:FOAM,NECK:SAGE,JOINT:BRASS,CASE:SAGE,FRONT:GRAPH,BACK:SAGE,
      BARREL:BRASS,LENS:GLASS,STOP:GRAPH,UP:BRASS,LOW:BRASS,SLIDE:BROWN,UT:BROWN,LT:BROWN,
      GRIP:BRASS,PORT:BRASS,TONGUE:GRAPH,PIN:DIODE}

def outdir(rev):
    if not re.fullmatch(r"r[0-9]{2}",rev) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from main checkout")
    return Path.cwd()/"assets"/"Studio"/ID/rev

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    assemble(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False)

def meshinfo(o,fmt,m):
    M=[s.material for s in o.material_slots]
    if len(M)!=1 or M[0] is None or M[0].name!=m or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Incorrect material UV "+o.name)
    if fmt=="blend" and m in (OAK,SAGE):
        I=[i.image for i in M[0].node_tree.nodes if i.type=="TEX_IMAGE" and i.image]
        if len(I)<3 or not all(q.packed_file and min(q.size)>=2048 for q in I):raise ValueError("Missing packed finish "+m)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q=e.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);e.to_mesh_clear()
    if fmt=="glb" and any(not x.is_manifold for x in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    k=sum(not x.is_manifold or not x.is_contiguous for x in b.edges)
    a=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if k or a or v<=0:raise ValueError("Actual part invalid "+str((o.name,k,a,v)))
    Q=np.asarray([tuple(v.co) for v in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return Q,T

def shutter(sc,w):
    for n in MOVE:
        o=sc.objects[n]
        assert o.data.shape_keys is not None
        k=o.data.shape_keys.key_blocks.get(MORPH)
        if k is None:raise ValueError("Missing saved shutter geometry transition "+n)
        k.value=w
    bpy.context.view_layer.update()

def cast(T,p,d=(0,1,0),maxl=42.0):
    v,_,_,_=T.ray_cast(Vector(p)*.001,Vector(d),maxl*.001)
    return None if v is None else np.asarray(tuple(v))*1000.

def rays(O):
    L=O[LENS][1];C=O[SLIDE][1];D=O[FRONT][1];P=[]
    for r,n in ((0.,1),(2.98,16),(5.06,24),(6.82,30)):
        for a in np.arange(n)*math.tau/n:
            p=np.array((CX+r*np.cos(a),-35.,CZ+r*np.sin(a)))
            b=cast(L,p)
            if b is None or cast(D,p,maxl=b[1]-p[1]-.012) is not None:raise ValueError("The face masks the real lens")
            q=cast(C,p)
            P.append((b,q))
    return P

def audit(out,fmt):
    sc=load(out,ID,fmt);bpy.context.view_layer.update()
    U={o.name:o for o in sc.objects if o.type=="MESH"};E=expected()
    if set(U)!=set(E):raise ValueError("Lost independent webcam parts")
    def get(k):return meshinfo(U[k],fmt,E[k])
    M={k:get(k) for k in U}
    if abs(np.ptp(M[CASE][0][:,0])-88.66)>.09 or np.ptp(M[FRONT][0][:,2])<27.35:
        raise ValueError("Incorrect case scale")
    if not M[WOOD][1].overlap(M[FOOT][1]) or not M[WOOD][1].overlap(M[NECK][1]) or not M[NECK][1].overlap(M[JOINT][1]):
        raise ValueError("Weighted stand fell apart")
    if not M[CASE][1].overlap(M[FRONT][1]) or not M[CASE][1].overlap(M[BACK][1]):
        raise ValueError("Loose face panel")
    op=rays(M)
    if not all(q is None for b,q in op):raise ValueError("Saved parked shutter covers the active lens")
    O0={k:M[k][0].mean(axis=0) for k in MOVE}
    cle=[]
    for w in (0.,.25,.5,.75,1.):
        shutter(sc,w)
        for C,R in ((UT,UP),(LT,LOW)):
            M[C]=get(C)
            if M[C][1].overlap(M[R][1]):raise ValueError("Slider guide binds at "+str((w,C)))
            P=M[C][0]
            g=min(P[:,1].min()+23.62,-20.91-P[:,1].max(),12.70-abs(P[:,2]-CZ).max())
            if not .13<g<.35:raise ValueError("Slider tongue missed the matching channel")
            cle.append(float(g))
    for k in (SLIDE,GRIP):M[k]=get(k)
    pr=rays(M)
    shade=[b[1]-q[1] for b,q in pr if q is not None]
    if len(shade)!=len(op) or min(shade)<4.8:
        raise ValueError("Opaque closed slider does not cover the whole objective")
    for n in MOVE:
        if abs(M[n][0].mean(axis=0)[0]-O0[n][0]-SHIFT)>.06:raise ValueError("Shutter stroke was not preserved")
    for dz in (-1.04,1.04):
        U=(18.05,24.,CZ-2.2+dz)
        if cast(M[PORT][1],U,(0,-1,0),9.) is not None or cast(M[TONGUE][1],(18.05,24.,CZ-2.2),(0,-1,0),9.) is None:
            raise ValueError("Actual rear connector slot and tongue are not open")
    shutter(sc,0.)
    report=dict(status="passed",format=fmt,solids=len(M),open_and_closed_sight_rays=len(op),
      actual_shutter_travel_mm=-SHIFT,slider_running_clearance_mm=[min(cle),max(cle)],
      opaque_front_gap_mm=[min(shade),max(shade)],scope="Geometric privacy only, not electronics or image certification.")
    with (out/("h430-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def warm_stage(sc,view):
    L=(
      ((-.242,-.059,.309),3.40,.114,.107,(1.,.878,.773),(.005,-.006,.043)),
      ((.217,-.246,.126),2.10,.084,.102,(.875,.937,1.),(-.004,-.010,.057)),
      ((.235,.216,.247),2.54,.097,.114,(1.,.930,.849),(0.,.004,.063)))
    for o,(p,power,a,b,c,g) in zip([x for x in sc.objects if x.type=="LIGHT"],L):
        o.location=p;o.data.energy=power;o.data.size=a;o.data.size_y=b;o.data.color=c
        orient(o,g)
    m=sc.world.node_tree.nodes["Background"].inputs
    m["Color"].default_value=(.125,.133,.155,1.);m["Strength"].default_value=.34
    sc.view_settings.exposure=-.20
    m=bpy.data.materials.get("Temporary - matte gray")
    if m:
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(
          (.256,.222,.175,1.) if view=="rear" else (.209,.229,.213,1.))

def render(out,fmt,view,w="1920",spp="64"):
    V={"hero":((.134,-.185,.141),(0.,0.,.042),.181),
       "detail":((.115,-.173,.110),(-.007,-.007,.063),.126),
       "closed":((.109,-.202,.113),(0.,-.001,.043),.181),
       "rear":((.148,.183,.130),(0.,.001,.041),.181),
       "tilt":((-.144,-.139,.128),(0.,.003,.041),.181)}
    p,t,s=V[view];f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ID,fmt)
    shutter(sc,1. if view=="closed" else 0.)
    if view=="tilt":
        H=Vector(PIV)*.001;R=Matrix.Translation(H)@Matrix.Rotation(math.radians(15.),4,"X")@Matrix.Translation(-H)
        for n in HEAD:sc.objects[n].matrix_world=R@sc.objects[n].matrix_world
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.001
    warm_stage(sc,view)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

def main(rev,a,*args):
    p=outdir(rev)
    if a=="build" and not args:return build(p)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(p,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(p,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|closed|rear|tilt [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
