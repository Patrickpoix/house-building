"""H450 / Tidemark, original telescoping carrier for rolled drawings and art paper.
An actual hollow double-shell case, keyed sliding rail, blind indexed stops, captive pull tab and soft strap.
Class: https://usartsupply.com/products/USA-DT-607
Model and geometric motion study only, without a load, seal or manufacturing claim.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|extended|open|lock [px] [spp]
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

ASSET="H450"
BODY="01 Tide green closed-end carry shell"
INNER="02 Clay moving document sleeve"
CAGE="03 Fixed mouth ring with actual rail keyway"
RAIL="04 Nine blind indexing pockets on the sliding shoe"
BRIDGE="05 Keeper bridge around a true pin passage"
PIN="06 Captive brass index pull pin"
CAP="07 Removable warm sand cap"
GASKET="08 Soft retaining ring on the cover plug"
BUMP="09 Dark cradle band over the blind end"
WRAP="10 Tactile palm collar"
EYES=("11 Rear shoulder band eye","12 Front shoulder band eye")
ANCHOR=("13 Rear hard shell eye socket","14 Front hard shell eye socket")
WEB="15 Woven continuous flax shoulder loop"
SEAM=("16 Rear stitched return","17 Front stitched return")
JADE="Dusk sage molded shell"
CLAY="Warm baked clay moving shell"
SLATE="Dark green keeper and mount"
NICKEL="Satin brushed bronze pin"
SAND="Soft warm ochre cap"
RUBBER="Muted dark cedar elastomer"
FLAX="Honey natural flax weave"
OWN={BODY:JADE,INNER:CLAY,CAGE:SLATE,RAIL:CLAY,BRIDGE:SLATE,PIN:NICKEL,CAP:SAND,
  GASKET:RUBBER,BUMP:RUBBER,WRAP:SAND,**{n:NICKEL for n in EYES},**{n:SLATE for n in ANCHOR},
  WEB:FLAX,**{n:FLAX for n in SEAM}}
LOCKX=349.
STEPS=tuple(35.*i for i in range(-3,6))
STATIONS=tuple(reversed(tuple(LOCKX-i for i in STEPS)))
MOUTH=473.29
GROUND=55.655
TH=np.arange(144)*math.tau/144.
UNIT=np.c_[np.cos(TH),np.sin(TH)]
ROOTS=(-247.,287.)

class Stitch:
    def __init__(self,typ="axis",pivot=(0,0,0)):
        self.P=[];self.F=[];self.U=[];self.seen={};self.typ=typ;self.pivot=np.array(pivot)
    def face(self,*PP):
        indices=[];uv=[]
        for p in PP:
            a=tuple(round(float(x),8) for x in p)
            if a not in self.seen:self.seen[a]=len(self.P);self.P.append(a)
            indices.append(self.seen[a])
            x,y,z=np.array(a)-self.pivot
            if self.typ=="web":out=(.5+x/594.,.5+y/103.)
            elif self.typ=="rail":out=(.5+x/343.,.5+y/18.)
            elif self.typ=="proof":
                theta=math.atan2(z,y)/math.tau+.5
                out=(theta,.5+x/470.)
            else:
                theta=math.atan2(z,y)/math.tau+.5
                out=(.5+x/840.,theta)
            uv.append(out)
        if self.typ in ("axis","proof"):
            j=0 if self.typ=="proof" else 1
            if max(a[j] for a in uv)-min(a[j] for a in uv)>.55:
                uv=[(a[0]+(a[0]<.5),a[1]) if j==0 else (a[0],a[1]+(a[1]<.5)) for a in uv]
        self.U.extend(uv);self.F.append(tuple(indices))
    def join(self,A,B,closed=True):
        for i in range(len(A) if closed else len(A)-1):
            j=(i+1)%len(A)
            self.face(A[i],A[j],B[j]);self.face(A[i],B[j],B[i])
    def cap(self,A,c=None):
        if c is None:c=np.mean(A,axis=0)
        for i in range(len(A)):self.face(c,A[i],A[(i+1)%len(A)])
    def data(self):
        P=np.asarray(self.P);F=np.asarray(self.F,np.int32);U=np.asarray(self.U).reshape(-1,3,2)
        side={};links=[[] for _ in F]
        for i,(a,b,c) in enumerate(F):
            for v,w in ((a,b),(b,c),(c,a)):
                k=(min(v,w),max(v,w))
                if k not in side:side[k]=(i,v<w)
                else:
                    if side[k] is None:raise ValueError("Nonmanifold source edge")
                    j,t=side[k];sg=t==(v<w);side[k]=None
                    links[i].append((j,sg));links[j].append((i,sg))
        if any(e is not None for e in side.values()):raise ValueError("A source shell is open")
        mark={0:False};route=[0]
        for i in route:
            for j,sg in links[i]:
                t=mark[i]^sg
                if j in mark and mark[j]!=t:raise ValueError("Nonorientable source")
                if j not in mark:mark[j]=t;route.append(j)
        if len(route)!=len(F):raise ValueError("Disconnected source part")
        flag=np.array([mark[j] for j in range(len(F))])
        F[flag]=F[flag][:,[0,2,1]];U[flag]=U[flag][:,[0,2,1],:]
        A=P[F]
        v=np.einsum('ij,ij->i',A[:,0],np.cross(A[:,1],A[:,2])).sum()/6.
        if abs(v)<1.e-7:raise ValueError("Zero signed volume")
        if v<0.:F=F[:,[0,2,1]];U=U[:,[0,2,1],:]
        return P,F.tolist(),U.reshape(-1,2)

def loft(A,ring=False,typ="axis",pivot=(0,0,0)):
    P=Stitch(typ,pivot)
    for r,s in zip(A[:-1],A[1:]):P.join(r,s)
    if ring:P.join(A[-1],A[0])
    else:P.cap(A[0]);P.cap(A[-1])
    return P.data()

def rr(w,h,r):
    P=[]
    for j,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(j*math.pi/2,(j+1)*math.pi/2,15)
        P.extend(np.c_[x*(w/2-r)+r*np.cos(t),y*(h/2-r)+r*np.sin(t)])
    return np.asarray(P)

def yz(x,r,key=0.,p=0.):
    t=abs(TH-math.pi/2)
    ramp=np.clip((.201-t)/.048,0.,1.);ramp=ramp*ramp*(3.-2.*ramp)
    T=(r+key*ramp+p*np.cos(TH*36.))
    return np.c_[np.full(len(TH),x),UNIT*T[:,None]]

OUTER=((-326.1,47.60,0.,.13),(-323.7,50.58,0.,.18),(-319.8,51.94,0.,.19),
       (-316.27,52.05,0.,.14),(-307.21,51.82,0.,.032),(-288.10,50.66,0.,.00),(-275.,50.29,0.,.0),
       (286.4,50.28,0.,.00),(302.03,50.55,0.,.02),(318.80,51.03,0.,.091),
       (326.16,51.99,0.,.12),(331.89,52.01,0.,.13),(335.29,51.12,0.,.06),
       (335.49,48.64,1.45,0.),(334.19,44.74,3.43,0.),
       (328.19,44.35,3.82,0.),(308.64,44.31,3.87,0.),(236.02,44.24,3.93,0.),
       (176.19,44.21,3.97,0.),(-185.41,44.22,3.97,0.),
       (-286.70,44.13,2.97,0.),(-302.21,43.96,1.8,0.),(-312.04,42.78,.27,0.),
       (-317.37,40.16,.02,0.))
# Inside the keyed guide, the groove becomes a gently flared entrance. Cross sections remain positive annuli.
COLLAR=((303.06,51.68,0.,.00),(305.1,54.49,0.,.05),(310.96,55.19,0.,.27),(314.46,55.28,0.,.36),
        (329.08,55.21,0.,.36),(333.81,54.62,0.,.20),(336.8,52.59,0.,.08),(337.42,49.03,1.28,0.),
        (336.0,44.63,3.70,0.),(331.2,44.47,3.74,0.),(323.8,47.57,.55,0.),
        (314.0,50.12,.00,0.),(306.02,50.67,0.,0.))
SLIDER=((-30.51,41.18,0.,.0),(-28.23,42.01,0.,.0),(-16.81,42.43,0.,.0),
        (151.29,42.58,0.,.0),(303.60,42.61,0.,.0),(419.39,42.64,0.,.0),
        (454.36,42.80,0.,.04),(466.56,43.28,0.,.071),(471.59,43.44,0.,.070),
        (473.25,42.73,0.,.06),(473.29,39.57,0.,0.),(471.94,38.93,0.,0.),
        (458.50,38.69,0.,0.),(419.39,38.51,0.,0.),(-11.41,38.57,0.,0.),
        (-27.7,38.54,0.,0.),(-30.51,39.11,0.,0.))
COVER=((451.93,36.90,0.,.02),(453.1,37.56,0.,.03),(456.53,37.61,0.,.03),
       (461.93,37.61,0.,.03),(470.61,37.59,0.,.04),(473.31,37.59,0.,.02),
       (473.55,44.55,0.,.09),(475.54,47.98,0.,.21),(478.64,49.16,0.,.32),
       (490.79,49.24,0.,.31),(494.51,47.68,0.,.20),(496.19,45.11,0.,.07),
       (497.11,40.15,0.,.0))

def band(spec):
    return loft([yz(*a) for a in spec],True)

def cyl(spec,axis="z",center=(0,0)):
    A=[]
    for p,r,k in spec:
        T=UNIT*(r+k*np.cos(TH*12))[:,None]
        if axis=="z":A.append(np.c_[T+[center[0],center[1]],np.full(len(T),p)])
        else:A.append(np.c_[T[:,0]+center[0],np.full(len(T),p),T[:,1]+center[1]])
    return loft(A,False,"rail",(*center,0.))

def xy(A,z):
    return np.c_[A,np.broadcast_to(z,len(A))]

def grid(w,h,n=72):
    z=list(np.arange(n)*math.tau/n)
    z.extend(math.atan2(y,x)%math.tau for x in (-w/2,w/2) for y in (-h/2,h/2))
    t=np.array(sorted({round(float(a),12) for a in z}))
    O=np.c_[np.cos(t),np.sin(t)]
    return O,O/(np.max(abs(O)/[w/2,h/2],axis=1)[:,None])

def rail():
    U,Q=grid(35.,10.5)
    A=Stitch("rail",(319.,0.,0.))
    for x in STATIONS:
        F=xy(Q+[x,0.],47.36);B=xy(Q+[x,0.],42.17)
        K=[xy(U*r+[x,0.],z) for r,z in ((3.89,47.36),(3.65,47.15),(3.55,46.64),
                  (3.09,45.07),(2.88,44.60))]
        A.join(F,K[0])
        for a,b in zip(K[:-1],K[1:]):A.join(a,b)
        A.cap(K[-1])
        for i in range(len(Q)):
            j=(i+1)%len(Q)
            if abs(Q[i,1]-Q[j,1])<1.e-6 and abs(abs(Q[i,1])-5.25)<1.e-6:
                A.face(F[i],B[i],B[j]);A.face(F[i],B[j],F[j])
    # Rounded unit sample angles are taken from the exact corresponding upper cell parameters.
    for x,sign in ((STATIONS[0],-1.),(STATIONS[-1],1.)):
        E=Q[abs(Q[:,0]-17.5*sign)<1.e-6]
        E=E[np.argsort(E[:,1])]+[x,0.]
        A.join(xy(E,47.36),xy(E,42.17),False)
    # Close the segmented bottom independently below every well without overlapping edge T-junctions.
    for x in STATIONS:
        Q0=xy(Q+[x,0.],42.17)
        A.cap(Q0)
    # Cap per cell uses the shared seam as a continuous topological edge.
    return A.data()

def saddle():
    U,V=grid(54.,23.5)
    A=Stitch("rail",(336.8,0.,0.))
    hull=V+[335.1,0.]
    F=xy(hull,49.24);B=xy(hull*.998+[.65,0.],59.14)
    H=xy(U*4.88+[LOCKX,0.],49.24);J=xy(U*4.10+[LOCKX,0.],50.22)
    K=xy(U*4.10+[LOCKX,0.],58.41);T=xy(U*4.91+[LOCKX,0.],59.14)
    for a,b in ((F,H),(H,J),(J,K),(K,T),(T,B),(B,F)):A.join(a,b)
    return A.data()

def plunger():
    return cyl(((45.04,2.59,.0),(45.68,2.91,.0),(50.23,2.97,.0),(60.86,2.96,.0),
                (62.02,3.15,.0),(62.95,5.59,.0),(64.41,7.76,.54),(68.85,7.41,.52),
                (69.93,6.62,.47),(70.39,5.88,.18)),center=(LOCKX,0.))

def eye(x):
    O=rr(26.0,24.06,7.57)
    I=rr(17.28,15.28,5.80)
    def put(P,y):
        return np.c_[P[:,0]+x,np.full(len(P),y),P[:,1]+29.5]
    return loft([put(O*.925,-53.44),put(O,-52.69),put(O,-48.78),put(O*.935,-47.96),
                 put(I*1.04,-47.96),put(I,-48.81),put(I,-52.66),put(I*1.035,-53.44)],True)

def anchor(x):
    A=[]
    for z,w,h,r,y in ((18.93,19.68,15.36,5.1,-43.19),(20.07,22.8,16.14,5.5,-43.08),
                     (28.80,23.15,16.35,5.8,-44.49),(32.66,21.80,15.90,5.1,-44.82)):
        P=rr(w,h,r)+[x,y];A.append(xy(P,z))
    return loft(A,False,"rail",(x,0,0))

def strap_path(t):
    p0=np.array([ROOTS[0]-5.,-50.95,29.65])
    p1=np.array([-148.,-134.,-58.9])
    p2=np.array([162.,-102.,-58.2])
    p3=np.array([ROOTS[1]+5.,-50.95,29.65])
    P=p0*(1.-t)**3+3*p1*t*(1.-t)**2+3*p2*t*t*(1.-t)+p3*t**3
    d=3*(1.-t)**2*(p1-p0)+6*t*(1.-t)*(p2-p1)+3*t*t*(p3-p2)
    d=d/np.linalg.norm(d)
    v=np.cross(d,(0.,1.,0.));v=v/np.linalg.norm(v)
    a=np.cross(v,d)
    return P,a,v

def strap(s0=0.,s1=1.,thick=1.55,width=17.8,extra=0.):
    A=[]
    for t in np.linspace(s0,s1,131 if s1-s0>.5 else 19):
        P,a,v=strap_path(t)
        P=P+a*extra
        K=rr(thick,width,min(thick*.455,.9))
        A.append(P+K[:,0,None]*a+K[:,1,None]*v)
    return loft(A,False,"web")

def parts():
    D={BODY:loft([yz(*s) for s in OUTER]),INNER:band(SLIDER),CAGE:band(COLLAR),RAIL:rail(),BRIDGE:saddle(),
      PIN:plunger(),CAP:loft([yz(*s) for s in COVER]),
      GASKET:band(((457.33,38.01,0.,0.),(458.35,38.193,0.,0.),(462.01,38.21,0.,0.),
            (463.62,38.06,0.,0.),(463.75,37.48,0.,0.),(457.16,37.49,0.,0.))),
      BUMP:band(((-324.91,49.26,0.,0.),(-324.16,52.93,0.,.031),(-322.38,55.59,0.,.047),
          (-306.43,55.58,0.,.042),(-302.79,52.58,0.,.016),(-302.32,50.28,0.,0.),
          (-306.70,51.38,0.,0.),(-319.75,51.47,0.,0.))),
      WRAP:band(((-283.,49.85,0.,0.),(-281.83,51.38,0.,.13),(-278.22,52.14,0.,.21),
           (-228.46,52.08,0.,.21),(-225.09,51.49,0.,.11),(-223.69,49.89,0.,0.))),
      WEB:strap(),SEAM[0]:strap(0.,.060,1.22,16.66,.82),SEAM[1]:strap(.939,1.,1.22,16.66,.81)}
    for n,x in zip(EYES,ROOTS):D[n]=eye(x)
    for n,x in zip(ANCHOR,ROOTS):D[n]=anchor(x)
    return D

def solid(n,c,r,m=0.):
    M=bpy.data.materials.new(n);M.use_nodes=True;M.diffuse_color=(*c,1.)
    q=M.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1.);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return M

def finishes(out):
    rng=np.random.default_rng(450764)
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u)
    a=lattice(rng,33);b=lattice(rng,124);c=lattice(rng,369);d=lattice(rng,23)
    f=np.clip((c-1.8)*.32,0.,.55);w=np.sin(math.tau*U*174.)*np.cos(math.tau*V*69.)
    K={}
    for n,col,r,p in ((JADE,(.138,.246,.218),.587,.07*a+.035*b-.075*f),
        (CLAY,(.281,.128,.069),.624,.095*a+.036*b-.066*f),
        (SAND,(.511,.318,.119),.598,.068*a+.031*b-.043*f),
        (FLAX,(.486,.365,.195),.755,.176*w+.076*a+.025*c)):
        F=np.array(col,np.float32)[None,None,:]*(1.+p+.017*d)[...,None]
        K[n]=material(out,n,F,r+.039*a+.015*b,(.0081*w if n==FLAX else .0024*b)+.0011*c,360.)
    for n,c,r,m in ((SLATE,(.084,.133,.108),.612,.08),(NICKEL,(.494,.321,.141),.393,.62),
                   (RUBBER,(.112,.113,.090),.793,0.)):
        K[n]=solid(n,c,r,m)
    return K

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored shape "+n)
    q.materials.append(M);q.uv_layers.new(name="Tidemark authored UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:f.material_index=0;f.use_smooth=n not in (RAIL,BRIDGE)
    q.update()
    o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o)
    return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from the main checkout")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

MOVING=(INNER,RAIL,CAP,GASKET)
def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    M=finishes(out)
    for n,d in parts().items():
        o=mesh(n,d,M[OWN[n]])
        if n in MOVING:o["relative_extend_axis_local"]=(1.,0.,0.)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                      export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,name,fmt):
    pools=[s.material for s in o.material_slots]
    if len(pools)!=1 or pools[0] is None or pools[0].name!=name or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Missing actual material or print coordinates "+o.name)
    if fmt=="blend" and name in (JADE,CLAY,SAND,FLAX):
        I=[n.image for n in pools[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(I)<3 or not all(z.packed_file and min(z.size)>=2048 for z in I):raise ValueError("Missing packed material "+o.name)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());q=e.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);e.to_mesh_clear()
    if fmt=="glb" and any(not p.is_manifold for p in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not p.is_manifold or not p.is_contiguous for p in b.edges)
    tiny=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or tiny or v<=0.:raise ValueError(f"Invalid {o.name}: edges={bad}, tiny={tiny}, signed_mm3={v*1.e9:.9f}")
    P=np.asarray([tuple(v.co) for v in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(p)*.001,Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def mechanical(M):
    a,A=M[BODY];b,B=M[INNER];c,C=M[CAGE];d,D=M[RAIL];E=M[BRIDGE][1];P=M[PIN][1]
    if not (-326.14<a[:,0].min()<-326.01 and 337.32<c[:,0].max()<337.51 and 473.23<b[:,0].max()<473.34):
        raise ValueError("Incorrect carry-tube scale")
    if not all(V.overlap(A) for V in (M[BUMP][1],M[WRAP][1],C)) or not B.overlap(D) or not E.overlap(C):
        raise ValueError("Tube, key or keeper not registered")
    if any(I.overlap(J) for I in (B,D) for J in (A,C,E,P)) or E.overlap(P):
        raise ValueError("An assembled sliding or locking member binds")
    K=M[CAP][1];Q=M[GASKET][1]
    if not K.overlap(Q) or K.overlap(B) or Q.overlap(B):
        raise ValueError("Cap plug or soft ring doesn't fit")
    S=M[WEB][1]
    for j in range(2):
        F=M[EYES[j]][1];G=M[ANCHOR[j]][1]
        if not G.overlap(A) or not F.overlap(G) or not F.overlap(S) or not M[SEAM[j]][1].overlap(S):
            raise ValueError("Anchor, shoulder loop or return not seated")
    one,two=0,0
    for y,z in ((0,0.),(7.,0.),(-7.,0.),(0,17.),(0,-17.),(27.,7.),(-27.,0.)):
        q=cast(A,(350.,y,z),(-1,0,0),690.)
        if q is None or not -317.44<q[0]<-317.30:raise ValueError("No continuous blind external shell")
        one+=1
        if cast(B,(481.,y,z),(-1,0,0),523.) is not None:raise ValueError("Moving paper tunnel occluded")
        two+=1
    for x in STATIONS:
        q=cast(D,(x,0.,49.),(0,0,-1),9.)
        if q is None or not 44.55<q[2]<44.64:raise ValueError("No real blind index pocket")
        q=cast(D,(x+4.7,0.,49.),(0,0,-1),9.)
        if q is None or not 47.28<q[2]<47.44:raise ValueError("Deck rim is open")
    return one,two

def audit(out,fmt):
    S=load(out,ASSET,fmt);bpy.context.view_layer.update()
    O={o.name:o for o in S.objects if o.type=="MESH"}
    if set(O)!=set(OWN):raise ValueError("Unexpected paper props or missing case parts")
    M={n:inspect(o,OWN[n],fmt) for n,o in O.items()}
    a,b=mechanical(M);check=0
    pin_obj=O[PIN];old=pin_obj.matrix_world.copy()
    pin_obj.matrix_world=Matrix.Translation((0.,0.,.0059))@old;bpy.context.view_layer.update()
    V,K=inspect(pin_obj,NICKEL,fmt)
    if not 50.89<V[:,2].min()<50.99 or K.overlap(M[BRIDGE][1]):
        raise ValueError("Pull pin can't clear the key while captured")
    pin_obj.matrix_world=old;bpy.context.view_layer.update()
    for i,d in enumerate(STEPS):
        for n in MOVING:
            o=O[n];origin=o.matrix_world.copy()
            o.matrix_world=Matrix.Translation((d*.001,0.,0.))@origin;bpy.context.view_layer.update()
            Q,P=inspect(o,OWN[n],fmt)
            if any(P.overlap(M[k][1]) for k in (BODY,CAGE,BRIDGE,PIN)):
                raise ValueError("Indexed telescope axis obstruction "+str((d,n)))
            if n==RAIL:
                v=cast(P,(LOCKX,0.,49.),(0,0,-1),8.)
                if v is None or not 44.52<v[2]<44.69:raise ValueError("Wrong stop alignment")
            o.matrix_world=origin;bpy.context.view_layer.update()
        check+=1
    pin_obj.matrix_world=Matrix.Translation((0.,0.,.0059))@old;bpy.context.view_layer.update()
    K=inspect(pin_obj,NICKEL,fmt)[1];mid=0
    for a0,a1 in zip(STEPS[:-1],STEPS[1:]):
        d=(a0+a1)/2.
        for n in (INNER,RAIL):
            o=O[n];origin=o.matrix_world.copy()
            o.matrix_world=Matrix.Translation((d*.001,0.,0.))@origin;bpy.context.view_layer.update()
            _,P=inspect(o,OWN[n],fmt)
            if any(P.overlap(B) for B in (M[BODY][1],M[CAGE][1],M[BRIDGE][1],K)):
                raise ValueError("Telescope jams between index positions")
            o.matrix_world=origin;bpy.context.view_layer.update()
        mid+=1
    pin_obj.matrix_world=old;bpy.context.view_layer.update()
    unpack=0
    for x in (7.,14.,27.):
        for n in (CAP,GASKET):
            o=O[n];origin=o.matrix_world.copy()
            o.matrix_world=Matrix.Translation((x*.001,0.,0.))@origin;bpy.context.view_layer.update()
            _,P=inspect(o,OWN[n],fmt)
            if P.overlap(M[INNER][1]):raise ValueError("Cover seal can't leave the paper mouth")
            o.matrix_world=origin;bpy.context.view_layer.update()
        unpack+=1
    result=dict(status="passed",format=fmt,solids=len(O),blind_index_positions=check,cover_extraction_checks=unpack,
                unlocked_mid_position_checks=mid,index_travel_mm=STEPS[-1]-STEPS[0],
                continuous_outer_bore_probes=a,continuous_inner_bore_probes=b,pull_pin_travel_mm=5.9,
                scope="3D travel and paper clearance only; no weather or load rating.")
    with (out/("h450-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(result,f,indent=2)
    print(json.dumps(result),flush=True)

def paper():
    # Full three-turn thin annular spiral, with longitudinal paper edge, not a filled dowel.
    b=Stitch("proof",(349.,0.,0.))
    P=[]
    for t in np.linspace(.28,math.tau*3+.34,357):
        phi=t+.203;u=np.array([math.cos(phi),math.sin(phi)])
        r=23.4+.455*t
        P.append(np.array([(x,y,z) for x,w in ((157.6,r+.19),(592.1,r+.19),(592.1,r-.19),(157.6,r-.19)) for y,z in [tuple(u*w)]]))
    for a,z in zip(P[:-1],P[1:]):b.join(a,z)
    b.cap(P[0]);b.cap(P[-1])
    P,F,U=b.data()
    # Roll settles near the lower wall while retaining real clearance through the whole inner sleeve.
    lo,hi=0.,11.
    for _ in range(36):
        z=(lo+hi)*.5
        if np.max(np.linalg.norm(P[:,1:]-[0.,z],axis=1))<38.12:lo=z
        else:hi=z
    P[:,2]-=(lo+hi)*.5
    M=solid("Photo only warm cream rolled paper",(.693,.588,.406),.814)
    return mesh("Photo only rolled ink drawing sheets",(P,F,U),M)

VIEWS={
 "hero":((.396077,-.901155,.709534),(.087077,-.007155,.064534),1.077),
 "extended":((.303485,-.988409,.796055),(.173485,-.007409,.065055),1.335),
 "open":((.492882,-.804225,.623762),(.140882,-.004225,.073762),1.190),
 "lock":((.523,-.482,.363),(.334,-.019,.088),.282)
}
def lights(S):
    L=(
      ((-.498,-.616,1.026),51.2,.535,.436,(1.,.916,.797),(-.024,-.018,.052)),
      ((.862,-.524,.437),31.3,.425,.44,(.901,.956,1.),(.137,-.011,.057)),
      ((.789,.612,.674),34.17,.472,.397,(1.,.886,.775),(.247,.02,.062)))
    for o,(p,w,a,b,c,q) in zip([o for o in S.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=S.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.105,.129,.122,1.);B["Strength"].default_value=.393
    S.view_settings.exposure=-.21
    G=bpy.data.materials.get("Temporary - matte gray")
    if G:G.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.201,.236,.191,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    s=load(out,ASSET,fmt)
    for n in OWN:
        x,y,z=0.,0.,GROUND
        if view=="extended" and n in MOVING:x=STEPS[-1]
        if view=="open" and n in (CAP,GASKET):x=65.;y=101.
        if view=="lock" and n==PIN:z+=5.9
        o=s.objects[n];o.matrix_world=Matrix.Translation((x*.001,y*.001,z*.001))@o.matrix_world
    if view=="open":
        p=paper();p.matrix_world=Matrix.Translation((0.,0.,GROUND*.001))@p.matrix_world
    c=studio(s);lights(s)
    p,t,z=VIEWS[view];c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=z;c.data.clip_start=.002
    s.render.resolution_x=int(w);s.render.resolution_y=int(w)*3//4;s.render.resolution_percentage=100
    s.cycles.samples=int(spp);s.render.image_settings.file_format="PNG";s.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]
    out=directory(args[0]);cmd=args[1]
    if cmd=="build":build(out)
    elif cmd=="audit" and len(args)==3 and args[2] in ("blend","glb"):audit(out,args[2])
    elif cmd=="render" and len(args) in (4,5,6) and args[2] in ("blend","glb") and args[3] in VIEWS:render(out,*args[2:])
    else:raise ValueError(__doc__)
