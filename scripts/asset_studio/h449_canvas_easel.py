"""H449 / Fenline, original apartment-scale adjustable floor easel for stretched artist canvas.
An open oak H-frame, two separately pinned sliders and fitted floor braces.
Class/scale reference: https://www.mabef.com/en/node/81
This is an editable visual/geometry asset; no rated weight, fastening specification or safety certification.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|use|rear|adjust [px] [spp]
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

ASSET="H449"
OAK="Oil wax warm pale oak"
SAGE="Smoked celadon lacquer over beech"
BRASS="Soft oxidized amber bronze"
DARK="Warm graphite ground and clamp cushion"
CORK="Cork beige contact liner"
BASES=("01 Left floor runner","02 Right floor runner")
TIES=("03 Front tapered floor cross tie","04 Rear tapered floor cross tie")
LEGS=("05 Left oak upright","06 Right oak upright")
RAKES=("07 Left raked rear brace","08 Right raked rear brace")
CROSS=("09 Lower bridge between uprights","10 Upper bridge between uprights")
MAST="11 Center height rail with 17 through detents"
FEET=tuple(f"12 Floor pad {i+1}" for i in range(4))
TOPPER="13 Crown of center mast"
HINGE=tuple(f"14 {k} visible seated brace cap" for k in ("Left lower","Right lower","Left upper","Right upper"))
LEDGE="15 Lower canvas support plank"
LIP="16 Rounded front retaining ledge"
GUSSETS=("17 Left small carved ledge bolster","18 Right small carved ledge bolster")
KEEP="19 Upper canvas keeper"
KEEP_PAD="20 Upper floating-look cork facing"
SUPPORTS=("21 Left warm lower friction pad","22 Right warm lower friction pad")
PACKS=tuple(tuple(f"{20+i} {a} {part}" for i,part in enumerate(("left slide shoe","right slide shoe",
      "rear bridge shoe","front drilled lock saddle","brass height pin"),31)) for a in ("Lower","Upper"))
OWN={**{n:OAK for n in (*BASES,*LEGS,*RAKES,LEDGE,LIP,*GUSSETS,KEEP)},
     **{n:SAGE for n in (*TIES,*CROSS,MAST,TOPPER)},
     **{n:DARK for n in FEET},**{n:BRASS for n in HINGE},
     KEEP_PAD:CORK,**{n:CORK for n in SUPPORTS}}
for names in PACKS:
    for n in names:OWN[n]=BRASS if "height pin" in n else SAGE
# The stand's tilt is fixed. Both canvas supports independently index on the physical holes.
ANGLE=math.radians(9.24)
R=np.array(((1.,0.,0.),(0.,math.cos(ANGLE),math.sin(ANGLE)),(0.,-math.sin(ANGLE),math.cos(ANGLE))))
STEP=65.
FIRST=385.
ZHOLES=tuple(FIRST+STEP*j for j in range(17))
LEVEL=(ZHOLES[4],ZHOLES[14])
MASTW,MASTIN,MASTOUT=64.6,-40.91,-2.11
ARMY=(-64.8,-43.3)
FOOT_STAY=(( -230.,-208.),(-230.,243.),(230.,-208.),(230.,243.))
CANVAS=(474.0,613.50,28.2)
PITCH_STATE=((2,4,6,8),(10,12,14,16))

def world(P):return np.asarray(P)@R.T

class Stitch:
    def __init__(self,typ="local",origin=(0,0,0)):
        self.P=[];self.F=[];self.U=[];self.I={};self.typ=typ;self.origin=np.array(origin)
    def tri(self,*pts):
        row=[]
        for p in pts:
            a=tuple(round(float(k),8) for k in p)
            if a not in self.I:self.I[a]=len(self.P);self.P.append(a)
            row.append(self.I[a])
            x,y,z=np.array(a)-self.origin
            if self.typ=="z":uv=(x/100.+.5,z/1720.+.5)
            elif self.typ=="y":uv=(x/99.+.5,y/670.+.5)
            elif self.typ=="canvas":uv=(x/CANVAS[0]+.5,z/CANVAS[1]+.5)
            elif self.typ=="x":uv=(y/130.+.5,x/580.+.5)
            else:uv=(x/149.+.5,z/141.+.5)
            self.U.append(uv)
        self.F.append(tuple(row))
    def join(self,A,B,cycle=True):
        for i in range(len(A) if cycle else len(A)-1):
            j=(i+1)%len(A);self.tri(A[i],A[j],B[j]);self.tri(A[i],B[j],B[i])
    def cap(self,A):
        c=np.mean(A,axis=0)
        for i in range(len(A)):self.tri(c,A[i],A[(i+1)%len(A)])
    def solid(self):
        P=np.asarray(self.P);F=np.asarray(self.F,np.int32);C=np.asarray(self.U).reshape(-1,3,2)
        edges={}
        con=[[] for _ in F]
        for i,(a,b,c) in enumerate(F):
            for j,k in ((a,b),(b,c),(c,a)):
                key=(min(j,k),max(j,k))
                if key in edges:
                    if edges[key] is None:raise ValueError("More than two shell faces meet at an edge")
                    l,q=edges[key];v=bool(q==(j<k));con[i].append((l,v));con[l].append((i,v));edges[key]=None
                else:edges[key]=(i,j<k)
        if any(e is not None for e in edges.values()):raise ValueError("Open authored shell")
        sign={0:False};todo=[0]
        for j in todo:
            for i,parity in con[j]:
                m=sign[j]^parity
                if i in sign and m!=sign[i]:raise ValueError("Non-orientable authored shell")
                if i not in sign:sign[i]=m;todo.append(i)
        if len(todo)!=len(F):raise ValueError("Designed part must be one connected solid")
        K=np.array([sign[i] for i in range(len(F))])
        F[K]=F[K][:,[0,2,1]];C[K]=C[K][:,[0,2,1],:]
        A=P[F]
        vl=np.einsum("ij,ij->i",A[:,0],np.cross(A[:,1],A[:,2])).sum()/6.
        if abs(vl)<1.e-8:raise ValueError("Zero-volume authored shell")
        if vl<0.:F=F[:,[0,2,1]];C=C[:,[0,2,1],:]
        return P,F.tolist(),C.reshape(-1,2)

def rr(w,h,r):
    q=[]
    for i,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(i*math.pi/2,(i+1)*math.pi/2,15)
        q.extend(np.c_[x*(w/2-r)+r*np.cos(t),y*(h/2-r)+r*np.sin(t)])
    return np.asarray(q)

def rings(Q,closed=False,typ="local",origin=(0,0,0)):
    c=Stitch(typ,origin)
    for a,b in zip(Q[:-1],Q[1:]):c.join(a,b)
    if closed:c.join(Q[-1],Q[0])
    else:c.cap(Q[0]);c.cap(Q[-1])
    return c.solid()

def beam(a,b,wx,wy,q=2.6,typ="z",bevel=2.1):
    a=np.asarray(a,float);b=np.asarray(b,float);d=b-a;l=np.linalg.norm(d);d/=l
    ref=(0.,0.,1.) if abs(d[2])<.92 else (0.,1.,0.)
    u=np.cross(ref,d);u/=np.linalg.norm(u);v=np.cross(d,u)
    A=[]
    for p,t in ((0.,.902),(bevel,.989),(bevel*1.6,1.),(l-bevel*1.6,1.),(l-bevel,.987),(l,.902)):
        C=rr(wx*t,wy*t,q*t)
        A.append(a+p*d+C[:,0,None]*u+C[:,1,None]*v)
    return rings(A,False,typ,tuple((a+b)/2.))

def z_box(cx,cy,z0,z1,w,h,r,typ="local"):
    K=[]
    b=(z1-z0)*.145
    for z,q in ((z0,.937),(z0+b,1.),(z1-b,1.),(z1,.937)):
        C=rr(w*q,h*q,r*q)+[cx,cy]
        K.append(np.c_[C,np.full(len(C),z)])
    return rings(K,False,typ,(cx,cy,(z0+z1)/2.))

def xz(P,y,x=0.,z=0.):
    return np.c_[P[:,0]+x,np.full(len(P),y),P[:,1]+z]

def angles(w,h):
    u=list(np.arange(64)*math.tau/64.)
    u.extend(math.atan2(z,x)%math.tau for x in (-w/2.,w/2.) for z in (-h/2.,h/2.))
    u=np.array(sorted({round(float(a),12) for a in u}))
    return np.c_[np.cos(u),np.sin(u)]

def box(A,w,h):
    return A/(np.max(abs(A)/[w/2.,h/2.],axis=1)[:,None])

def mast():
    O=angles(MASTW,STEP)
    Q=box(O,MASTW,STEP)
    A=Stitch("z",(0,0,920.))
    for z in ZHOLES:
        F=xz(Q,MASTIN,z=z);B=xz(Q,MASTOUT,z=z)
        h0=xz(O*5.73,MASTIN,z=z);h1=xz(O*5.25,MASTIN+.83,z=z)
        h2=xz(O*5.25,MASTOUT-.77,z=z);h3=xz(O*5.73,MASTOUT,z=z)
        for C,D in ((F,h0),(h0,h1),(h1,h2),(h2,h3),(h3,B)):A.join(C,D)
        for i in range(len(Q)):
            j=(i+1)%len(Q)
            if abs(Q[i,0]-Q[j,0])<1.e-7 and abs(abs(Q[i,0])-MASTW/2)<1.e-7:
                A.tri(F[i],B[i],B[j]);A.tri(F[i],B[j],F[j])
    for s,z in ((-1.,ZHOLES[0]),(1.,ZHOLES[-1])):
        K=Q[abs(Q[:,1]-s*STEP/2)<1.e-7];K=K[np.argsort(K[:,0])]
        F=xz(K,MASTIN,z=z);B=xz(K,MASTOUT,z=z)
        tip=184. if s<0 else 1658.
        y0=K[:,0]
        n=z+s*STEP/2
        for e,k,b in ((.82,1.,0.),(.969,1.,0.),(1.,.972,.57)):
            Z=n+(tip-n)*e
            t=np.c_[y0*k,np.full(len(K),Z)]
            V=xz(t,MASTIN+b);W=xz(t,MASTOUT-b)
            A.join(F,V,False);A.join(W,B,False)
            for j in (0,-1):
                A.tri(F[j],B[j],W[j]);A.tri(F[j],W[j],V[j])
            F,B=V,W
        A.join(F,B,False)
    return A.solid()

def saddle(z):
    A=angles(99.,71.0)
    D=box(A,99.,71.)
    Q=Stitch("z",(0,0,z))
    F=xz(D,ARMY[0],z=z);B=xz(D*.973,ARMY[1],z=z)
    O=xz(A*5.78,ARMY[0],z=z);P=xz(A*4.93,ARMY[0]+1.2,z=z)
    V=xz(A*4.93,ARMY[1]-.76,z=z);W=xz(A*5.58,ARMY[1],z=z)
    for H,K in ((F,O),(O,P),(P,V),(V,W),(W,B),(B,F)):Q.join(H,K)
    return Q.solid()

def pin(z):
    R=[]
    U=angles(12.,12.)
    for y,r in ((-94.87,7.34),(-94.1,9.73),(-92.13,11.84),(-86.11,11.90),
                 (-84.11,10.84),(-82.0,6.82),(-80.8,4.35),(-64.11,4.37),
                 (3.27,4.31),(5.97,3.76),(7.13,2.81)):
        f=(1.+.077*np.cos(np.arctan2(U[:,1],U[:,0])*6.)) if y<-82.0 else 1.
        R.append(xz(U*r*np.broadcast_to(f,len(U))[:,None],y,z=z))
    return rings(R)

def hardware(z):
    return (z_box(-42.35,-21.5,z-33.8,z+33.8,17.7,55.8,2.30),
            z_box(42.35,-21.5,z-33.8,z+33.8,17.7,55.8,2.30),
            z_box(0.,9.19,z-32.6,z+32.6,102.69,17.02,2.72),
            saddle(z),pin(z))

def cylindrical_button(P,ax,d1=8.,r=11.):
    t=np.arange(56)*math.tau/56.;Q=np.c_[np.cos(t),np.sin(t)]
    P=np.asarray(P);a=np.asarray(ax,float);a/=np.linalg.norm(a)
    u=np.cross(a,(0.,0.,1.));u/=np.linalg.norm(u);v=np.cross(a,u)
    A=[]
    for d,k in ((-d1*.62,.77),(-d1*.41,.96),(d1*.41,1.),(d1*.60,.81)):
        A.append(P+d*a+r*k*(Q[:,0,None]*u+Q[:,1,None]*v))
    return rings(A)

def parts_local():
    L={}
    # Base, shoes and braces are already floor coordinates.
    for n,x in zip(BASES,(-230.,230.)):
        L[n]=beam((x,-281.,24.9),(x,332.,24.9),76.2,41.6,11.0,"y",10.9)
    for n,y in zip(TIES,(-176.,223.)):
        L[n]=beam((-267.,y,33.),(267.,y,33.),53.3,32.8,5.6,"x",5.8)
    for n,ax,ay,top in zip(RAKES,(-206.,206.),(267.,267.),(-219.,219.)):
        P=world(np.array([[top,29.4,855.]]))[0]
        L[n]=beam((ax,ay,39.8),P,37.1,32.1,4.3,"z",4.1)
    for n,(x,y) in zip(FEET,FOOT_STAY):L[n]=z_box(x,y,0.,8.12,58.,74.,13.3,"y")
    P0=world(np.asarray([[-219.,29.4,855.],[219.,29.4,855.]]))
    xyz=[(-224.1,264.,54.3),(224.1,264.,54.3),(P0[0,0]-18.1,P0[0,1],P0[0,2]),
         (P0[1,0]+18.1,P0[1,1],P0[1,2])]
    for n,p in zip(HINGE,xyz):
        # Horizontal bolt head is intentionally proud, shaft hidden in the brace.
        L[n]=cylindrical_button(p,(1.,0.,0.),9.8,10.9)
    for n,x in zip(LEGS,(-214.,214.)):
        L[n]=beam((x,1.16,34.),(x,1.16,1539.8),59.7,40.8,6.4,"z",9.6)
    for n,z in zip(CROSS,(217.8,1331.1)):
        L[n]=beam((-247.5,4.75,z),(247.5,4.75,z),27.8,70.3,5.2,"x",8.7)
    L[MAST]=mast()
    L[TOPPER]=z_box(0.,-21.5,1654.9,1677.2,66.35,41.77,4.72)
    z=LEVEL[0]
    L[LEDGE]=z_box(0.,-85.1,z-17.8,z+10.02,529.7,95.9,10.71,"x")
    L[LIP]=z_box(0.,-127.5,z+8.35,z+24.13,511.3,15.30,5.95,"x")
    for n,x in zip(GUSSETS,(-33.,33.)):
        L[n]=beam((x,-46.8,z-32.1),(x,-106.9,z-12.85),18.2,22.3,4.38,"x",3.11)
    for n,x in zip(SUPPORTS,(-168.8,168.8)):
        L[n]=z_box(x,-75.4,z+9.51,z+10.91,67.52,35.22,5.66,"x")
    z=LEVEL[1]
    L[KEEP]=z_box(0.,-84.19,z-25.02,z-9.19,153.16,61.34,6.83,"x")
    L[KEEP_PAD]=z_box(0.,-91.65,z-25.54,z-24.67,130.01,43.08,7.4,"x")
    for z,keys in zip(LEVEL,PACKS):
        for k,d in zip(keys,hardware(z)):L[k]=d
    return L

GROUND=set((*BASES,*TIES,*RAKES,*FEET,*HINGE))
LOW_MOVE=set((*PACKS[0],LEDGE,LIP,*GUSSETS,*SUPPORTS))
TOP_MOVE=set((*PACKS[1],KEEP,KEEP_PAD))
def parts():
    return {n:(P if n in GROUND else world(P),F,U) for n,(P,F,U) in parts_local().items()}

def solid(n,c,r,m=0.):
    M=bpy.data.materials.new(n);M.use_nodes=True;M.diffuse_color=(*c,1.)
    q=M.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1.);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return M

def finishes(out):
    rng=np.random.default_rng(49650)
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION;U,V=np.meshgrid(u,u)
    a=lattice(rng,37);b=lattice(rng,137);c=lattice(rng,387);h=lattice(rng,12)
    grain=np.sin(math.tau*(32*U+.51*a+.69*h+.37*V))+.43*np.sin(math.tau*(87*U+.62*a+.19*b))
    O=np.array((.453,.303,.153),np.float32)[None,None,:]*(1+.162*grain+.063*a+.025*c)[...,None]
    S=np.array((.178,.259,.202),np.float32)[None,None,:]*(1+.044*a+.022*b+.023*grain)[...,None]
    C=np.array((.292,.199,.104),np.float32)[None,None,:]*(1+.092*a+.057*b+.044*c)[...,None]
    return {OAK:material(out,OAK,O,.554+.044*grain+.031*b,.011*grain+.002*c,630.),
            SAGE:material(out,SAGE,S,.626+.055*a+.033*b,.0041*b+.0013*c,350.),
            CORK:material(out,CORK,C,.773+.043*a+.023*b,.0041*b+.0011*c,141.),
            BRASS:solid(BRASS,(.402,.264,.108),.414,.64),
            DARK:solid(DARK,(.077,.111,.087),.791)}

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid source "+n)
    q.materials.append(M);q.uv_layers.new(name="Fenline physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:f.material_index=0;f.use_smooth=False
    # Source finish has already explicitly fixed every connected orientation.
    q.update()
    o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o)
    return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from main checkout")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    T=finishes(out)
    for n,d in parts().items():
        o=mesh(n,d,T[OWN[n]])
        if n in LOW_MOVE or n in TOP_MOVE:o["slider_level_axis_world"]=tuple(float(a) for a in R[:,2])
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    S=[s.material for s in o.material_slots]
    if len(S)!=1 or S[0] is None or S[0].name!=m or not o.data.uv_layers or {f.material_index for f in o.data.polygons}!={0}:
        raise ValueError("Wrong part surface or UV "+o.name)
    if fmt=="blend" and m in (OAK,SAGE,CORK):
        I=[n.image for n in S[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(I)<3 or not all(i.packed_file and min(i.size)>=2048 for i in I):raise ValueError("Missing packed finish "+o.name)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());q=e.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);e.to_mesh_clear()
    if fmt=="glb" and any(not E.is_manifold for E in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges);tiny=sum(p.calc_area()<1.e-14 for p in b.faces)
    vol=b.calc_volume(signed=True)
    if bad or tiny or vol<=0:raise ValueError(f"Invalid {o.name}: edges={bad} tiny={tiny} signed_mm3={vol*1.e9:.6f}")
    P=np.asarray([tuple(v.co) for v in b.verts])*1000.
    T=BVHTree.FromBMesh(b);b.free();return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(world([p])[0])*.001,Vector(world([d])[0]),l*.001)
    if q is None:return None
    return np.asarray(tuple(q))*1000.@R

def hardware_contacts(M):
    for n,j in zip(FEET,(0,0,1,1)):
        p,a=M[n]
        if abs(p[:,2].min())>1.e-6 or not a.overlap(M[BASES[j]][1]):raise ValueError("Runner footpad not attached")
    for n in TIES:
        if not all(M[n][1].overlap(M[k][1]) for k in BASES):raise ValueError("Base cross tie not caught")
    for j,n in enumerate(LEGS):
        if not M[n][1].overlap(M[BASES[j]][1]):raise ValueError("Upright not fixed to runner")
        brace=M[RAKES[j]][1];base=M[BASES[j]][1];low=M[HINGE[j]][1];high=M[HINGE[2+j]][1]
        if not (M[n][1].overlap(brace) and base.overlap(brace) and low.overlap(base) and
                low.overlap(brace) and high.overlap(M[n][1]) and high.overlap(brace)):
            raise ValueError("Rear brace or visible hinge fastener not seated")
        for c in CROSS:
            if not M[c][1].overlap(M[n][1]) or not M[c][1].overlap(M[MAST][1]):
                raise ValueError("Upright frame is not closed by both bridges")
    if not M[TOPPER][1].overlap(M[MAST][1]):raise ValueError("Mast crown floating")
    for keys,z in zip(PACKS,LEVEL):
        *fixed,pin_name=keys
        a,b,c,d=(M[n][1] for n in fixed);p,k=M[pin_name]
        if any(q.overlap(M[MAST][1]) for q in (a,b,c,d,k)):
            raise ValueError("Slide package binds on actual mast")
        if not (a.overlap(c) and b.overlap(c) and a.overlap(d) and b.overlap(d)):raise ValueError("Split carriage unsecured")
        if not 7.05<(p@R)[:,1].max()<7.21:raise ValueError("Pin cannot fully enter guide")
    A=M[LEDGE][1];rear=M[PACKS[0][3]][1]
    if not A.overlap(rear) or not A.overlap(M[LIP][1]) or not all(A.overlap(M[n][1]) for n in SUPPORTS):
        raise ValueError("Canvas tray support floating")
    for n in GUSSETS:
        if not M[n][1].overlap(A) or not M[n][1].overlap(rear):raise ValueError("Ledge bolster unseated")
    q,c=M[KEEP]
    if not c.overlap(M[KEEP_PAD][1]) or not c.overlap(M[PACKS[1][3]][1]):
        raise ValueError("Upper keeper unsecured")

def mechanical(M):
    hardware_contacts(M)
    Q,T=M[MAST];count=0
    for z in ZHOLES:
        for x,dz in ((0,0.),(-4.24,0.),(4.24,0.),(0,-4.19),(0,4.19)):
            if cast(T,(x,-48.,z+dz),(0,1,0),53.) is not None:raise ValueError("Blocked actual detent")
            count+=1
        if cast(T,(8.41,-48.,z),(0,1,0),53.) is None:raise ValueError("Open edge substituted for detent")
    for group,z in zip(PACKS,LEVEL):
        S=M[group[3]][1]
        for x in (-3.62,0.,3.62):
            if cast(S,(x,-70.,z),(0,1,0),32.) is not None:raise ValueError("Carrier pin bore occluded")
    shelf=[]
    for x in (-210.,-155.,-68.,0.,68.,155.,210.):
        a=cast(M[LEDGE][1],(x,-96.,LEVEL[0]+28.),(0,0,-1),35.)
        if a is None or abs(a[2]-(LEVEL[0]+10.02))>.065:raise ValueError("Canvas landing is not flat")
        shelf.append(a[2])
    top=cast(M[KEEP_PAD][1],(0.,-96.,LEVEL[1]-38.),(0,0,1),30.)
    if top is None or not 613.7<float(top[2]-np.mean(shelf))<614.8:raise ValueError("Keeper does not fit intended canvas")
    return count,float(top[2]-np.mean(shelf))

def audit(out,fmt):
    sc=load(out,ASSET,fmt);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(O)!=set(OWN):raise ValueError("Unexpected photo canvas or omitted frame member")
    M={n:inspect(o,OWN[n],fmt) for n,o in O.items()}
    holes,span=mechanical(M)
    T=M[MAST][1]
    checks=0
    for names,z,ids in zip(PACKS,LEVEL,PITCH_STATE):
        for j in ids:
            for n in names:
                o=O[n];ref=o.matrix_world.copy()
                d=world([[0.,0.,ZHOLES[j]-z]])[0]*.001
                o.matrix_world=Matrix.Translation(d)@ref;bpy.context.view_layer.update()
                if inspect(o,OWN[n],fmt)[1].overlap(T):raise ValueError("Invalid real slide/index position")
                o.matrix_world=ref;bpy.context.view_layer.update()
            checks+=1
        n=names[-1];o=O[n];U=o.matrix_world.copy()
        d=world([[0.,-52.,0.]])[0]*.001;o.matrix_world=Matrix.Translation(d)@U;bpy.context.view_layer.update()
        P,V=inspect(o,OWN[n],fmt)
        if (P@R)[:,1].max()>MASTIN+.01 or V.overlap(T):raise ValueError("Pin cannot pull clear")
        o.matrix_world=U;bpy.context.view_layer.update()
    r=dict(status="passed",format=fmt,solids=len(O),actual_detent_probe_rays=holes,usable_path_samples=checks,
           canvas_clear_span_mm=span,pose_degrees=math.degrees(ANGLE),
           scope="Geometric fit and stand mechanism, no rated loads or safety certification")
    with (out/("h449-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(r,f,indent=2)
    print(json.dumps(r),flush=True)

def art(U,V):
    rng=np.random.default_rng(92449)
    c=rng.standard_normal(U.shape).astype(np.float32)*.013
    P=np.zeros((*U.shape,4),np.float32);P[:,:,3]=1.
    P[:,:,:3]=np.array((.644,.512,.315),np.float32)*(1+.12*V+.05*np.cos(U*12)+c)[...,None]
    def mark(b,col):
        t=np.asarray(b,dtype=np.float32)
        P[:,:,:3]=P[:,:,:3]*(1.-t[...,None])+t[...,None]*np.asarray(col)
    mark(((U-.672)**2+(V-.777)**2*.63<.072**2)*.81,(.687,.337,.137))
    for j,(h,f,c1) in enumerate(((.621,.058,(.292,.355,.266)),(.560,.063,(.201,.280,.235)),
                            (.482,.043,(.169,.257,.236)),(.373,.040,(.133,.217,.200)))):
        ridge=h+f*np.sin(U*(5+j)+j*.78)+.028*np.sin(U*(18+j*2)+j*.47)
        mark((V<ridge)*(.85+.072*(j%2)),c1)
    river=(V<.36+.033*np.sin(U*7.))&(U>.21+.18*np.cos(V*8.))
    mark(river*.73,(.474,.565,.403))
    xx=U-.678;z=V-.445
    roof=(abs(xx)<.093)&(z>.076)&(z<.171-abs(xx)*.97)
    house=(abs(xx)<.066)&(z>.004)&(z<.092)
    mark(house*.96,(.583,.347,.195));mark(roof*.98,(.217,.151,.109))
    mark((house&(abs(xx+.027)<.014)&(z<.050)&(z>.017))*.93,(.178,.247,.203))
    mark((house&(abs(xx-.021)<.013)&(z>.027)&(z<.068))*.89,(.702,.588,.324))
    for i in range(13):
        v=.063+i*.020;u=.37+.43*math.sin(i*1.91)**2
        mask=(abs(V-v-.012*np.cos(U*9.+i))<.0021)&(abs(U-u)<.112+.081*math.sin(i*1.97)**2)&river
        mark(mask*.56,(.597,.636,.436))
    weave=np.sin(math.tau*U*181)*np.cos(math.tau*V*237)
    P[:,:,:3]*=(1+.035*weave+c)[...,None]
    return P

def canvas():
    w,h,t=CANVAS
    z0=LEVEL[0]+10.91
    lower=z0+h/2
    X=rr(w,h,3.86)
    P=rings([xz(X*.992,-109.21,z=lower),xz(X,-108.49,z=lower),
             xz(X,-81.7,z=lower),xz(X*.987,-81.01,z=lower)],False,"canvas",(0.,0.,lower))
    u=(np.arange(1120,dtype=np.float32)+.5)/1120;v=(np.arange(1448,dtype=np.float32)+.5)/1448
    U,V=np.meshgrid(u,v);data=art(U,V)
    im=bpy.data.images.new("Photo only woven Quiet Inlet original",width=1120,height=1448,alpha=False)
    im.pixels.foreach_set(data.reshape(-1));im.colorspace_settings.name="Linear Rec.709";im.update()
    M=solid("Photo only original painting on stretched cloth",(.361,.333,.252),.734)
    node=M.node_tree.nodes.new("ShaderNodeTexImage");node.image=im;node.interpolation="Linear"
    M.node_tree.links.new(node.outputs["Color"],M.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    return mesh("Photo only Quiet Inlet stretched cloth", (world(P[0]),P[1],P[2]),M)

VIEWS={
  "hero":((1.253386,-2.463366,1.812661),(-.006614,.038634,.796661),1.893),
  "use":((.960555,-2.688764,1.829993),(-.003445,.035236,.802993),1.890),
  "rear":((1.451436,2.224646,1.790295),(.032436,.074646,.746295),1.772),
  "adjust":((.768,-1.02,1.033),(.021,.022,.667),.871)
}
def lights(sc):
    L=(
      ((-2.225,-1.985,3.261),366.,1.41,1.39,(1.,.898,.767),(0.,.03,.90)),
      ((2.309,-1.407,1.870),176.,1.14,1.20,(.865,.955,1.),(.03,.05,.85)),
      ((1.182,2.211,2.714),218.,1.19,1.26,(1.,.885,.770),(.023,.12,.94)))
    for o,(p,w,a,b,c,q) in zip([o for o in sc.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=sc.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.143,.166,.153,1.)
    B["Strength"].default_value=.40;sc.view_settings.exposure=-.11
    G=bpy.data.materials.get("Temporary - matte gray")
    if G:G.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.224,.280,.240,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ASSET,fmt)
    if view=="use":canvas()
    if view=="adjust":
        o=sc.objects[PACKS[0][-1]]
        d=world([[0.,-52.,0.]])[0]*.001;o.matrix_world=Matrix.Translation(d)@o.matrix_world
    c=studio(sc);lights(sc);p,t,z=VIEWS[view]
    c.location=p;orient(c,t);c.data.type="ORTHO";c.data.sensor_fit="HORIZONTAL";c.data.ortho_scale=z;c.data.clip_start=.01
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*(3 if view=="adjust" else 5)//4;sc.render.resolution_percentage=100
    sc.cycles.samples=int(spp);sc.render.image_settings.file_format="PNG";sc.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=sys.argv[sys.argv.index("--")+1:]
    out=directory(a[0]);cmd=a[1]
    if cmd=="build":build(out)
    elif cmd=="audit" and len(a)==3 and a[2] in ("blend","glb"):audit(out,a[2])
    elif cmd=="render" and len(a) in (4,5,6) and a[2] in ("blend","glb") and a[3] in VIEWS:render(out,*a[2:])
    else:raise ValueError(__doc__)
