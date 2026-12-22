"""H442 / Hearth Link, original home desktop five-port Ethernet switch appearance.
Enclosure, apertures and mechanically illustrative mating only. No functional electronics,
signal mapping, exact connector certification, performance or interoperability claim.
Class/size: https://www.tp-link.com/jp/home-networking/soho-switch/tl-sg105/
Secondary shape reference: https://www.netgear.com/business/wired/switches/unmanaged/gs305/
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|front|detail|use [px] [spp]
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
from lookdev import load,orient,studio


def lattice(U,V,nx,ny,seed):
    """Deterministic periodic rectangular noise sampled on an existing UV grid."""
    u=np.asarray(U[0],np.float32)*nx;v=np.asarray(V[:,0],np.float32)*ny
    x=np.floor(u).astype(np.int32);y=np.floor(v).astype(np.int32)
    a=(u-x).astype(np.float32);b=(v-y).astype(np.float32)
    a=a*a*(3.-2.*a);b=b*b*(3.-2.*b)
    n=np.random.default_rng(seed).standard_normal((ny,nx),dtype=np.float32)
    row=n[:,x%nx]*(1.-a)+n[:,(x+1)%nx]*a
    return row[y%ny]*(1.-b[:,None])+row[(y+1)%ny]*b[:,None]

ASSET="H442"
CELL=19.62
CH=20.18
Z=16.09
Y=39.22
X=tuple((j-2.5)*CELL for j in range(6))
PORT=np.array([[-6.25,-3.39],[-4.03,-3.39],[-4.03,-5.23],[4.03,-5.23],[4.03,-3.39],
               [6.25,-3.39],[6.25,3.55],[5.68,4.15],[-5.68,4.15],[-6.25,3.55]])
BLUEPRINT={
    "01 Olive clay wrap":"Olive microtexture baked enamel",
    "02 Glint at removable lower seam":"Soft warm bronze anodized seam",
    "03 Deep olive undersole":"Muted smoked olive underside",
    "04 Rear sage connector field":"Fired slate legends rear",
    "05 Front oat indicator field":"Oat face legends front",
    "06 Rear power contact ring":"Warm bead-blasted nickel",
    "07 Rear power insulator":"Dark blue tactile socket polymer",
    "08 Rear power center":"Aged socket copper",
}
for j in range(1,6):
    BLUEPRINT[f"1{j} Nickel shroud around jack {j}"]="Warm bead-blasted nickel"
    BLUEPRINT[f"2{j} Keyed black well {j}"]="Dark blue tactile socket polymer"
    BLUEPRINT[f"3{j} Indicator lens {j}"]="Frosted sage status lens"
    for k in range(1,9):BLUEPRINT[f"4{j}-{k} Contact spring detail"]="Aged socket copper"
for j in range(1,5):BLUEPRINT[f"5{j} Cork silicone foot"]="Roasted cork silicone"
BLUEPRINT["36 Small power lens"]="Honey glass status lens"

GLYPH={
 "1":("010","110","010","010","111"),"2":("111","001","111","100","111"),
 "3":("111","001","011","001","111"),"4":("101","101","111","001","001"),
 "5":("111","100","111","001","111"),"A":("010","101","111","101","101"),
 "E":("111","100","110","100","111"),"H":("101","101","111","101","101"),
 "L":("100","100","100","100","111"),"P":("110","101","110","100","100"),
 "R":("110","101","110","101","101"),"T":("111","010","010","010","010"),
 "W":("101","101","111","111","101"),
}

class Stitch:
    def __init__(self,uv="panel"):self.P=[];self.F=[];self.UV=[];self.index={};self.kind=uv
    def face(self,*pts):
        ni=[]
        for p in pts:
            key=tuple(round(float(v),7) for v in p)
            if key not in self.index:self.index[key]=len(self.P);self.P.append(key)
            ni.append(self.index[key])
            x,y,z=key
            uv=(.5+x/128.,.5+y/92.) if self.kind=="top" else ((.5+x/(6*CELL),(z-(Z-CH/2))/CH) if self.kind=="front" else (.5-x/(6*CELL),(z-(Z-CH/2))/CH))
            self.UV.append(uv)
        self.F.append(tuple(ni))
    def join(self,a,b):
        for i in range(len(a)):
            j=(i+1)%len(a)
            self.face(a[i],a[j],b[j]);self.face(a[i],b[j],b[i])
    def cap(self,a,flip=False):
        c=np.mean(a,axis=0)
        for i in range(len(a)):
            j=(i+1)%len(a)
            self.face(c,a[j] if flip else a[i],a[i] if flip else a[j])
    def data(self):return np.asarray(self.P),self.F,self.UV

def angle_set():
    opts=list(np.arange(96)*math.tau/96)
    opts.extend(math.atan2(z,x)%math.tau for x,z in PORT)
    opts.extend(math.atan2(z,x)%math.tau for x in (-CELL/2,CELL/2) for z in (-CH/2,CH/2))
    return np.asarray(sorted({round(t,12) for t in opts}))

ANG=angle_set()
UNIT=np.c_[np.cos(ANG),np.sin(ANG)]

def poly_ray(P,A):
    A=np.asarray(A)
    E=np.roll(P,-1,axis=0)-P
    a=A[:,None,:]
    d=a[:,:,0]*E[None,:,1]-a[:,:,1]*E[None,:,0]
    valid=abs(d)>1.e-12
    with np.errstate(divide="ignore",invalid="ignore"):
        t=(P[:,0]*E[:,1]-P[:,1]*E[:,0])/d
        s=(P[:,0]*a[:,:,1]-P[:,1]*a[:,:,0])/d
    return A*np.min(np.where(valid&(t>1.e-9)&(s>=-1.e-10)&(s<=1.+1.e-10),t,np.inf),axis=1)[:,None]

BASE=poly_ray(PORT,UNIT)

def rect_cell():
    den=np.maximum(abs(UNIT)/np.array([CELL/2,CH/2]),1.e-9).max(axis=1)
    return UNIT/den[:,None]

def place(A,x,y,z=Z):
    return np.c_[A[:,0]+x,np.full(len(A),y),A[:,1]+z]

def profile(j,which,scale=1.):
    if which=="front":
        a,b=(1.42,.675) if j<5 else (.76,.76)
        expo=3.4 if j<5 else 2.
        A=UNIT/(np.sum(abs(UNIT/np.array([a,b]))**expo,axis=1)**(1/expo))[:,None]
    else:A=BASE if j<5 else UNIT*2.65
    return A*scale

def panel(which):
    s=Stitch("front" if which=="front" else "panel")
    Q=rect_cell()
    y=-Y if which=="front" else Y
    inset=.98 if which=="front" else 1.25
    d=-1. if which=="front" else 1.
    for j,x in enumerate(X):
        fo=place(Q,x,y)
        fo2=place(Q,x,y-inset*d)
        t=profile(j,which,(1.02 if which=="front" else (1.148 if j<5 else 1.344)))
        hm=place(t,x,y)
        hm2=place(t,x,y-inset*d)
        s.join(fo,hm);s.join(hm,hm2);s.join(hm2,fo2)
        B=Q+np.array([x,0])
        for i in range(len(Q)):
            k=(i+1)%len(Q)
            if (all(abs(B[ii,1]-CH/2)<1.e-6 for ii in (i,k)) or
                all(abs(B[ii,1]+CH/2)<1.e-6 for ii in (i,k)) or
                all(abs(B[ii,0]-CELL*3)<1.e-6 for ii in (i,k)) or
                all(abs(B[ii,0]+CELL*3)<1.e-6 for ii in (i,k))):
                s.face(fo[i],fo2[i],fo2[k]);s.face(fo[i],fo2[k],fo[k])
    return s.data()

def rr(w,h,r):
    p=[]
    for j,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        u=np.linspace(j*math.pi/2,(j+1)*math.pi/2,16)
        p.extend(np.c_[sx*(w/2-r)+r*np.cos(u),sy*(h/2-r)+r*np.sin(u)])
    return np.asarray(p)

def xp(A,y,z):
    return place(A,0.,y,z)

def loft(R,closed=False,uv="panel"):
    s=Stitch(uv)
    for a,b in zip(R[:-1],R[1:]):s.join(a,b)
    if closed:s.join(R[-1],R[0])
    else:s.cap(R[0],True);s.cap(R[-1])
    return s.data()

def jacket():
    rr0=(
        (121.2,21.95,3.22,-40.40,16.07),(123.96,24.62,4.29,-39.16,16.13),
        (126.82,26.42,5.38,-35.42,16.15),(127.86,27.30,5.91,-29.15,16.19),
        (127.86,27.30,5.91,28.79,16.19),(126.80,26.65,5.50,35.53,16.18),
        (124.58,24.82,4.45,39.62,16.12),(121.25,22.01,3.24,40.55,16.07),
        (119.47,20.84,2.76,40.52,16.095),(117.24,19.64,2.61,39.12,16.09),
        (117.24,19.64,2.61,-39.13,16.09),(119.46,20.82,2.72,-40.37,16.095))
    return loft([xp(rr(w,h,r),y,z) for w,h,r,y,z in rr0],True,"top")

def platter(zs,shift=(0,0)):
    R=[]
    for z,w,h,r in zs:
        A=rr(w,h,r)+np.array(shift)
        R.append(np.c_[A,np.full(len(A),z)])
    return loft(R,False,"top")

def rim(j):
    x=X[j];A=profile(j,"rear")
    # Lip deliberately extends slightly over the chamfered aperture to secure this insert.
    r=((1.246,-.30),(1.277,.08),(1.245,.37),(1.043,.37),(1.014,.09),(1.006,-.54),
       (1.006,-2.17),(1.063,-2.65),(1.233,-2.65),(1.246,-.79)) if j<5 else (
       (1.449,-.24),(1.492,.06),(1.445,.43),(1.226,.43),(1.178,.19),(1.161,-.46),
       (1.161,-2.21),(1.218,-2.78),(1.429,-2.78),(1.451,-.70))
    return loft([place(A*k,x,Y+t) for k,t in r],True)

def liner(j):
    # Inboard blind recess: true walls, relieved key and positive concave depth.
    A=profile(j,"rear")
    r=((1.19,-.84),(1.212,-1.21),(1.211,-8.78),(1.167,-10.28),(1.116,-10.77),
       (.935,-9.91),(.932,-9.54),(.943,-1.48),(.965,-.94))
    if j==5:r=((1.425,-.70),(1.446,-1.34),(1.442,-8.47),(1.350,-9.98),(1.281,-10.46),
       (1.083,-9.65),(1.072,-9.25),(1.113,-1.14),(1.137,-.78))
    # Capped disk at blind end only. A closed ring wall is fused to its back with shared contour.
    s=Stitch();R=[place(A*k,X[j],Y+t) for k,t in r[:5]]
    s.cap(R[-1],True)
    # Route from outer mouth to rear back disk, and back along the inside toward the lip.
    for l,m in zip(R[:-1],R[1:]):s.join(l,m)
    T=[place(A*k,X[j],Y+t) for k,t in (r[:1]+r[-1:0:-1][:4])]
    for l,m in zip(T[:-1],T[1:]):s.join(l,m)
    s.cap(T[-1])
    return s.data()

def lens(j):
    A=profile(j,"front")
    return loft([place(A*k,X[j],-Y+t) for k,t in ((.69,.48),(1.13,.19),
        (1.09,-.035),(.88,-.195),(.61,-.250))],False,"front")

def pin():
    return loft([place(UNIT*r,X[-1],Y+t) for t,r in ((-9.96,.58),(-8.74,.68),(-4.64,.66),(-4.18,.55),(-3.95,.33))])

def spring(j,k):
    x=X[j]+(k-3.5)*1.16
    R=[]
    for y,z,w,h in ((Y-10.17,Z+3.78,.28,.08),(Y-8.9,Z+3.81,.34,.12),
        (Y-7.6,Z+3.30,.37,.13),(Y-6.27,Z+2.93,.365,.12),(Y-5.42,Z+3.02,.30,.10),
        (Y-5.16,Z+3.17,.22,.075)):
        R.append(place(rr(w,h,h*.43),x,y,z))
    return loft(R)

def parts():
    D={"01 Olive clay wrap":jacket(),
     "02 Glint at removable lower seam":platter(((2.66,117.1,72.3,8.0),(2.88,119.4,74.5,8.4),
                                                (3.42,120.6,75.9,8.8),(3.93,121.1,76.4,8.9))),
     "03 Deep olive undersole":platter(((1.02,110.1,63.5,6.6),(1.29,114.5,68.3,7.4),
                                      (2.10,117.9,73.24,8.05),(3.15,118.5,73.79,8.2))),
     "04 Rear sage connector field":panel("rear"),"05 Front oat indicator field":panel("front"),
     "06 Rear power contact ring":rim(5),"07 Rear power insulator":liner(5),"08 Rear power center":pin()}
    for j in range(5):
        D[f"1{j+1} Nickel shroud around jack {j+1}"]=rim(j)
        D[f"2{j+1} Keyed black well {j+1}"]=liner(j)
        D[f"3{j+1} Indicator lens {j+1}"]=lens(j)
        for k in range(8):D[f"4{j+1}-{k+1} Contact spring detail"]=spring(j,k)
    D["36 Small power lens"]=lens(5)
    for j,(x,y) in enumerate(((-44.,-24.),(44.,-24.),(-44.,24.),(44.,24.)),1):
        D[f"5{j} Cork silicone foot"]=platter(((0,17.7,10.2,4.8),(.24,18.0,10.5,4.9),
            (1.25,18.06,10.55,5.),(1.52,17.72,10.20,4.8)),(x,y))
    return D

def solid(name,c,r,m=0):
    p=bpy.data.materials.new(name);p.diffuse_color=(*c,1.);p.use_nodes=True
    i=p.node_tree.nodes["Principled BSDF"].inputs
    i["Base Color"].default_value=(*c,1.);i["Roughness"].default_value=r;i["Metallic"].default_value=m
    return p

def surfaces(out):
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u)
    g=lattice(U,V,121,89,542);f=lattice(U,V,346,317,508);h=lattice(U,V,27,19,218)
    x=(U-.5)*(6*CELL);z=Z+(V-.5)*CH
    mats={}
    for key,col,typed in (
        ("Olive microtexture baked enamel",(.227,.274,.189),"case"),
        ("Fired slate legends rear",(.101,.143,.123),"rear"),
        ("Oat face legends front",(.404,.323,.198),"front")):
        marks=np.zeros(U.shape,np.float32)
        if typed in ("rear","front"):
            W=[(str(j+1),-a,22.63,.47) for j,a in enumerate(X[:5])]
            if typed=="rear":W.append(("PWR",-X[-1],21.83,.43))
            if typed=="front":
                W=[(str(j+1),a,12.72,.42) for j,a in enumerate(X[:5])]
                W+=[("HEARTH",-12.8,22.46,.53),("PWR",X[-1],12.74,.39)]
            for seq,a,b,sz in W:
                for i,c in enumerate(seq):
                    for iy,row in enumerate(GLYPH[c]):
                        for ix,k in enumerate(row):
                            if k!="1":continue
                            dx=a+(i*4+ix-(len(seq)*4-2)/2)*sz
                            dz=b+(2-iy)*sz
                            m=np.maximum(abs(x-dx),abs(z-dz))
                            marks=np.maximum(marks,np.clip((sz*.427-m)*22.,0.,1.))
        C=np.array(col,np.float32)[None,None,:]*(1+.086*g+.055*f+.043*h)[...,None]
        glyph=np.array((.68,.64,.487) if typed=="rear" else (.106,.137,.119),np.float32)
        C=C*(1-marks[...,None]*.86)+glyph*marks[...,None]*.86
        mats[key]=material(out,key,C,.59+.06*g+.035*f-.022*marks,.0029*f+.0013*g,118.)
    for name,c,r,m in (
        ("Soft warm bronze anodized seam",(.316,.225,.111),.39,.72),
        ("Muted smoked olive underside",(.087,.109,.072),.69,.08),
        ("Warm bead-blasted nickel",(.548,.499,.381),.392,.70),
        ("Dark blue tactile socket polymer",(.058,.086,.098),.682,.04),
        ("Aged socket copper",(.589,.379,.155),.39,.70),
        ("Frosted sage status lens",(.302,.529,.286),.362,.02),
        ("Honey glass status lens",(.67,.408,.115),.353,.01),
        ("Roasted cork silicone",(.164,.106,.063),.798,0.)):
        M=mats[name]=solid(name,c,r,m)
        if "lens" in name:
            q=M.node_tree.nodes["Principled BSDF"].inputs
            q["Emission Color"].default_value=(*c,1.)
            q["Emission Strength"].default_value=.29 if "sage" in name else .22
    return mats

def mesh(n,data,m,soft=False):
    P,F,U=data
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid source "+n)
    q.materials.append(m);q.uv_layers.new(name="Hearth authored surface").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for p in q.polygons:p.material_index=0;p.use_smooth=soft
    b=bmesh.new();b.from_mesh(q);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(q);b.free();q.update()
    o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o)
    return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from main checkout")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    S=surfaces(out)
    for n,d in parts().items():mesh(n,d,S[BLUEPRINT[n]],not n.startswith(("04","05","2")))
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False)

def inspect(o,m,fmt):
    slots=[s.material for s in o.material_slots]
    if len(slots)!=1 or slots[0] is None or slots[0].name!=m or not o.data.uv_layers or set(p.material_index for p in o.data.polygons)!={0}:
        raise ValueError("Invalid material or UV "+o.name)
    if fmt=="blend" and m in ("Olive microtexture baked enamel","Fired slate legends rear","Oat face legends front"):
        im=[n.image for n in slots[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(im)<3 or not all(min(i.size)>=2048 and i.packed_file for i in im):
            raise ValueError("Missing packed PBR textures "+o.name)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());q=e.to_mesh()
    b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);e.to_mesh_clear()
    if fmt=="glb" and any(not s.is_manifold for s in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not s.is_manifold or not s.is_contiguous for s in b.edges)
    small=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or small or v<=0:raise ValueError("Invalid body "+str((o.name,bad,small,v)))
    p=np.asarray([tuple(v.co) for v in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return p,T

def hit(T,x,z,y=Y+2.,sg=-1.,length=16.):
    p,_,_,_=T.ray_cast(Vector((x,y,z))*.001,Vector((0.,sg,0.)),length*.001)
    return np.inf if p is None else sg*(p.y*1000.-y)

def mechanical(M):
    P,T=M["01 Olive clay wrap"]; floor=[M["04 Rear sage connector field"][1],T]
    if not (127.82<np.ptp(P[:,0])<127.91 and 80.88<np.ptp(P[:,1])<81.03 and 29.78<P[:,2].max()<29.89):
        raise ValueError("Incorrect desk scale")
    N=0;Zstop=[]
    for j,x in enumerate(X[:5],1):
        R=M[f"1{j} Nickel shroud around jack {j}"][1]
        W=M[f"2{j} Keyed black well {j}"][1]
        if not R.overlap(floor[0]) or not R.overlap(W):raise ValueError("Loose connector fit")
        # The latch in the lower center admits a gauge that the right and left shoulders reject.
        for a in [-3.,-1.5,0.,1.5,3.]:
            for b in [-4.70,-2.5,-.8,.85,2.15]:
                h=[hit(q,x+a,Z+b) for q in (*floor,R,W)]
                if min(h[:3])<11.6 or not 11.4<h[-1]<12.02:raise ValueError("Switch socket lacks depth "+str((j,a,b,h)))
                Zstop.append(h[-1]-2.);N+=1
        for a in (-5.43,5.43):
            if min(hit(R,x+a,Z-4.64),hit(floor[0],x+a,Z-4.64))>2.12 or hit(R,x+a,Z-3.72)>2.16:
                raise ValueError("Missing latch shoulders")
        for k in range(1,9):
            A,B=M[f"4{j}-{k} Contact spring detail"]
            if not B.overlap(W) or not (2.77<np.min(A[:,2])-Z<2.96 and 3.68<np.max(A[:,2])-Z<3.93):
                raise ValueError("Malformed or loose visible spring")
    K=M["06 Rear power contact ring"][1];I=M["07 Rear power insulator"][1];J=M["08 Rear power center"][1]
    if not K.overlap(floor[0]) or not K.overlap(I) or not J.overlap(I):raise ValueError("Loose barrel recess")
    if not 5.8<hit(J,X[-1],Z)<6.1:raise ValueError("Center contact inaccessible")
    for a in [-1.92,-1.17,1.13,1.98]:
        if min(hit(q,X[-1]+a,Z) for q in (K,J,*floor))<10.9 or not 11.1<hit(I,X[-1]+a,Z)<11.8:
            raise ValueError("No annular power clearance")
    front=M["05 Front oat indicator field"][1]
    for j,x in enumerate(X,1):
        A,B=M[f"3{j} Indicator lens {j}" if j<=5 else "36 Small power lens"]
        if not front.overlap(B) or hit(front,x,Z,-Y-2.,1.,4.)<np.inf or not 1.70<hit(B,x,Z,-Y-2.,1.,4.)<1.81:
            raise ValueError("Clipped or loose front indicator")
    sole=M["03 Deep olive undersole"][1];seam=M["02 Glint at removable lower seam"][1]
    if not (T.overlap(front) and T.overlap(floor[0]) and T.overlap(seam) and seam.overlap(sole)):
        raise ValueError("Floating shell, seam or inset facade")
    for j in range(1,5):
        A,F=M[f"5{j} Cork silicone foot"]
        if abs(A[:,2].min())>2.e-6 or not F.overlap(sole):raise ValueError("Non-coplanar support")
    return N,(min(Zstop),max(Zstop))

def audit(out,fmt):
    s=load(out,ASSET,fmt);bpy.context.view_layer.update()
    O={o.name:o for o in s.objects if o.type=="MESH"}
    if set(O)!=set(BLUEPRINT):raise ValueError("Real mesh part mismatch "+str(set(O)^set(BLUEPRINT)))
    M={n:inspect(o,BLUEPRINT[n],fmt) for n,o in O.items()}
    n,h=mechanical(M)
    report=dict(status="passed",format=fmt,closed_solids=len(M),keyed_eth_style_recesses=5,power_barrel_recesses=1,
                rear_open_probe_count=n,rear_cavity_depth_mm=h,individual_display_lenses=6,support_feet=4,
                scope="Inert home accessory model; measured geometry only.")
    with (out/("h442-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def plug(j):
    return loft([place(BASE*k,X[j],Y+t) for t,k in ((-8.36,.842),(-7.82,.867),(.22,.874),(.81,.856))])

def boot(j):
    R=[]
    for t,w,h,r,dz in ((.51,13.2,11.8,3.2,0.),(1.23,14.56,12.18,3.38,.02),
        (7.48,14.80,12.38,3.52,.02),(9.09,13.48,11.2,3.24,.03),
        (12.46,8.28,8.24,3.99,.01),(14.28,5.14,5.09,2.53,0.)):
        R.append(place(rr(w,h,r),X[j],Y+t,Z+dz))
    return loft(R)

def lead(j,sign):
    R=[];a=np.arange(48)*math.tau/48
    P=np.asarray(((X[j],Y+13.47,Z),(X[j],Y+39.,Z-.2),(X[j]+sign*34.,Y+58.,3.0),(X[j]+sign*64.,Y+89.,2.12)))
    for t in np.linspace(0.,1.,94):
        Q=P[0]*(1-t)**3+P[1]*3*t*(1-t)**2+P[2]*3*t*t*(1-t)+P[3]*t**3
        d=3*(1-t)**2*(P[1]-P[0])+6*(1-t)*t*(P[2]-P[1])+3*t*t*(P[3]-P[2])
        d=d/np.linalg.norm(d);a0=np.cross(d,(0.,0.,1.));a0=a0/np.linalg.norm(a0)
        b0=np.cross(d,a0)
        R.append(Q+2.08*(np.cos(a)[:,None]*a0+np.sin(a)[:,None]*b0))
    return loft(R)

def proof():
    n=solid("Photo only foster clear connector",(.476,.515,.501),.42,.08)
    for j,sg,c in ((1,-1,(.253,.433,.383)),(3,1,(.487,.268,.126))):
        b=solid("Photo only connector jacket "+str(j),c,.719)
        mesh("Photo only keyed connector "+str(j),plug(j),n)
        mesh("Photo only strain relief "+str(j),boot(j),b,True)
        mesh("Photo only gentle lead "+str(j),lead(j,sg),b,True)

VIEWS={
    "hero":((.105,.194,.117),(0.,.004,.016),.194),
    "front":((-.125,-.195,.122),(0.,-.004,.014),.195),
    "detail":((-.019,.177,.056),(-.010,.039,.015),.118),
    "use":((.086,.179,.148),(-.003,.019,.013),.222)
}

def lights(sc):
    L=(
        ((-.205,.134,.316),4.10,.139,.084,(1.,.91,.796),(0.,.0,.012)),
        ((.194,.210,.103),2.43,.096,.103,(.864,.952,1.),(.016,.022,.016)),
        ((.112,-.190,.205),3.16,.091,.103,(1.,.939,.813),(.009,-.014,.017)))
    for o,(p,w,a,b,c,q) in zip([o for o in sc.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    b=sc.world.node_tree.nodes["Background"].inputs
    b["Color"].default_value=(.108,.139,.155,1.);b["Strength"].default_value=.40
    sc.view_settings.exposure=-.22
    G=bpy.data.materials.get("Temporary - matte gray")
    if G:G.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.240,.190,.150,1.)

def render(out,mode,view,w="1920",spp="64"):
    p,t,z=VIEWS[view];f=out/(mode+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    s=load(out,ASSET,mode)
    if view=="use":proof()
    c=studio(s);lights(s)
    c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=z;c.data.clip_start=.001
    s.render.resolution_x=int(w);s.render.resolution_y=int(w)*3//4;s.render.resolution_percentage=100
    s.cycles.samples=int(spp);s.render.image_settings.file_format="PNG";s.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]
    out=directory(args[0]);cmd=args[1]
    if cmd=="build":build(out)
    elif cmd=="audit" and len(args)==3 and args[2] in ("blend","glb"):audit(out,args[2])
    elif cmd=="render" and len(args) in (4,5,6) and args[2] in ("blend","glb") and args[3] in VIEWS:
        render(out,*args[2:])
    else:raise ValueError(__doc__)
