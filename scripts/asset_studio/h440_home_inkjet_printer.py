"""H440 / Marigold: print-only home inkjet with rear feed, CMYK carriage and output shelf.
Original visual design; not a scanner combination. Geometric model, not print/Electronics performance.
Feed/output class reference: https://ij.manual.canon/ij/webmanual/Manual/All/TS200%20series/EN/UG/ug_o_02_01_01_c.html
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|use|service|rear [px] [spp]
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

ID="H440"
BASE="01 Rounded warm printer base"
CHEEKS=("02 Left full height warm shell cheek","03 Right full height warm shell cheek")
FACE="04 Front true paper exit aperture"
BACK="05 Low rear chassis slot frame"
LID="06 Warm flax hinged cartridge access lid"
LID_LIN="07 Access lid dark underside"
HARM=("08 Left chassis lid hinge bearing","09 Right chassis lid hinge bearing")
HP=("10 Left lid hinge leaf","11 Right lid hinge leaf")
AXLE=("12 Left retained hinge pin","13 Right retained hinge pin")
INPUT="14 Angled rear A4 feeder plate"
FENCE=("15 Left raised rear paper fence","16 Right raised rear paper fence")
MAIN="17 Front output tray"
EXT="18 Sliding output shelf extension"
TRAK=("19 Left output extension rail","20 Right output extension rail")
PRESS=("21 Front paper pinch roller","22 Opposing lower paper drive roller","23 Interior top drive roller","24 Interior lower drive roller")
LWG=("25 Front lower guide","26 Intermediate lower bed","27 Continuous rear lower guide")
UPG=("28 Front upper guide","29 Intermediate upper bed","30 Continuous rear upper guide")
RAIL="31 Horizontal cartridge rail"
BRG="32 Cartridge block guide sleeve"
HEAD="33 Traversing cartridge carrier"
CART=("34 Cyan ink cell body","35 Magenta ink cell body","36 Yellow ink cell body","37 Black ink cell body")
TAB=("38 Cyan closure","39 Magenta closure","40 Yellow closure","41 Black closure")
BTN=("42 Warm start key","43 Warm stop key","44 Small activity mark")
FOOT=("45 Front soft runner","46 Rear soft runner")
EAR=("47 Left output tray mounting ear","48 Right output tray mounting ear")
RISER=("49 Left rear feed support bracket","50 Right rear feed support bracket")
BEAM="51 Fixed service hinge cross beam"
OAT="Warm ivory fiber filled casing"
SLATE="Soft dark herbal internal plastic"
INK="Neutral molded ink bodies"
CLAY="Soft terracotta desk paper trays"
PAPER="Warm ivory blank feed guides"
BRASS="Satin rail hardware"
GRIP="Fine charcoal paper roller elastomer"
COLORS=("Cyan ink code","Magenta ink code","Yellow ink code","Graphite ink code")
HA=(0.,60.35,116.70)
MOVE=(BRG,HEAD,*CART,*TAB)
HAIRS=(*HP,LID,LID_LIN)
EXTKEY="Extend output tray"
CARKEY="Traverse inkjet carrier"
SX=88.5
DY=-35.83
DZ=73.4
TRAVEL=-177.
MARGIN=54.
N=15

class Patch:
    def __init__(self,uv="normal"):
        self.P=[];self.F=[];self.U=[];self.D={};self.uv=uv
    def at(self,p):
        q=tuple(round(float(v),7) for v in p)
        if q not in self.D:self.D[q]=len(self.P);self.P.append(q)
        return self.D[q]
    def face(self,A):
        self.F.append(tuple(self.at(p) for p in A))
        if self.uv=="page":self.U.extend((.5+p[0]/210.,(p[1]+331.)/297.) for p in A)
        else:self.U.extend((.5+p[0]/370.,.5+p[1]/270.) for p in A)
    def bridge(self,A,B):
        for i in range(len(A)):
            j=(i+1)%len(A)
            self.face((A[i],A[j],B[j]));self.face((A[i],B[j],B[i]))
    def cap(self,A):
        p=np.mean(A,axis=0)
        for i in range(len(A)):self.face((p,A[i],A[(i+1)%len(A)]))
    def done(self):return np.asarray(self.P),self.F,self.U

def rr(w,d,r,x=0.,y=0.,n=N):
    Q=[]
    for j,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(j*math.pi/2,(j+1)*math.pi/2,n)
        Q.extend(np.c_[x+sx*(w/2-r)+r*np.cos(t),y+sy*(d/2-r)+r*np.sin(t)])
    return np.asarray(Q)

def dense(A):
    V=[]
    for p,q in zip(A,np.roll(A,-1,axis=0)):
        k=max(1,int(math.ceil(np.linalg.norm(q-p)/5.1)))
        V.extend(p+(q-p)*t for t in np.arange(k)/k)
    return np.asarray(V)

def xy(A,z):
    return np.c_[A,np.full(len(A),z)]

def xz(A,y):
    return np.c_[A[:,0],np.full(len(A),y),A[:,1]]

def stacks(spec):
    return np.asarray([xy(rr(w,d,r,x,y),z) for w,d,r,z,x,y in spec])

def body():
    return stacks(((339.21,220.32,23.34,2.82,0.,.5),(354.6,235.66,29.12,4.13,0.,.5),
     (364.11,244.69,33.31,7.34,0.,.5),(367.22,247.83,34.81,12.95,0.,.5),
     (366.31,247.02,34.43,19.26,0.,.5),(362.41,243.60,32.72,24.44,0.,.5),
     (356.46,237.32,30.38,26.40,0.,.5)))

def foot(y):
    return stacks(((252.3,15.64,6.79,0.,0.,y),(259.2,17.50,7.4,.61,0.,y),
      (263.6,18.74,8.11,1.88,0.,y),(263.6,18.74,8.11,4.52,0.,y),
      (259.7,17.41,7.61,5.02,0.,y)))

def cheek(s):
    S=((50.2,221.,18.9,22.17,147.72),(56.68,228.7,22.32,25.39,148.73),
       (56.89,230.0,23.34,38.76,150.25),(55.4,228.9,23.11,56.13,150.87),
       (54.24,224.0,22.34,88.73,151.38),(53.77,221.1,21.7,111.21,151.15),
       (51.67,218.72,20.8,118.98,150.21),(49.40,214.44,19.9,123.72,149.33),
       (46.32,210.40,18.18,126.39,148.17))
    return stacks(tuple((w,d,r,z,s*x,.11) for w,d,r,z,x in S))

def face():
    # Both boundary loops are derived from the same angular points, leaving a true open printer mouth.
    O=dense(rr(349.45,101.2,23.11,0.,69.67))
    o=O-np.array([0.,46.87])
    uv=o/(np.sum(abs(o)**5.40,axis=1)**(1./5.40))[:,None]
    S=[]
    for t,y in ((.997,-115.31),(1.004,-114.36),(1.009,-112.51),(.994,-107.02)):
        P=(O-[0.,69.67])*t+[0.,69.67];S.append(xz(P,y))
    for w,h,y in ((227.2,25.67,-107.02),(225.84,24.45,-108.87),
      (225.84,24.45,-112.74),(227.21,26.03,-114.63),(230.45,29.06,-115.31)):
        S.append(xz(uv*np.array([w/2,h/2])+[0.,46.87],y))
    return np.asarray(S)

def rear_panel():
    return np.asarray([xz(rr(w,h,r,0.,54.11),y) for w,h,r,y in
      ((342.88,61.77,12.34,109.4),(345.76,65.06,13.49,111.12),(345.4,64.83,13.41,115.52),
       (341.88,61.76,12.27,117.96))])

def hood():
    return stacks(((252.25,169.20,15.12,117.66,0.,-24.2),(259.01,175.77,17.36,118.91,0.,-24.2),
      (261.66,178.25,18.23,122.32,0.,-24.2),(261.64,178.23,18.24,126.62,0.,-24.2),
      (259.64,176.12,17.10,129.39,0.,-24.2),(254.41,170.95,15.12,131.18,0.,-24.2)))

def lining():
    return stacks(((230.08,138.05,11.99,115.21,0.,-26.8),(238.29,144.25,14.30,116.45,0.,-26.8),
       (242.33,147.46,16.24,118.34,0.,-26.8),(239.04,144.90,15.21,119.41,0.,-26.8)))

def swing_cyl(x0,spec,center):
    T=np.arange(88)*math.tau/88.
    return np.asarray([np.c_[np.full(len(T),x0+x),center[1]+r*np.cos(T),center[2]+r*np.sin(T)] for r,x in spec])

def fixed_hinge(x,s):
    S=((11.12,-22.42),(12.17,-21.27),(12.48,-20.05),(12.48,-8.33),(11.76,-7.35),
       (11.26,-6.37),(5.02,-6.37),(4.88,-7.11),(4.88,-21.66),(5.03,-22.42))
    return swing_cyl(x,[(r,s*t) for r,t in S],HA)

def move_hinge(x,s):
    S=((10.88,-5.53),(11.83,-4.51),(12.38,-3.61),(12.38,12.44),(11.7,13.23),(10.94,14.30),
       (5.07,14.30),(4.88,13.59),(4.88,-4.71),(5.03,-5.53))
    return swing_cyl(x,[(r,s*t) for r,t in S],HA)

def pivot(x,s):
    S=((4.31,-23.08),(4.54,-22.7),(4.65,-22.06),(4.65,14.69),(4.48,15.17),(4.28,15.61))
    return swing_cyl(x,[(r,s*t) for r,t in S],HA)

def path_z(y):
    p=np.asarray(y)
    return 43.6+.00254*np.maximum(p+36.,0.)**2.11

def rear_z(y):
    return float(path_z(85.))+(np.asarray(y)-85.)*1.756

def feed():
    D=[]
    for w,h,r,k in ((223.12,88.31,11.66,-4.24),(231.09,96.42,14.71,-3.15),
       (232.63,97.43,15.23,-1.39),(229.62,94.67,14.48,-.23)):
        p=rr(w,h,r,0.,131.97)
        D.append(np.c_[p,rear_z(p[:,1])+k])
    return np.asarray(D)

def fence(s):
    A=[]
    for w,h,r,z in ((5.14,32.08,2.26,-2.72),(7.7,34.78,3.15,-1.76),(8.36,35.1,3.44,3.9),
       (7.89,34.07,3.16,8.17),(6.71,32.47,2.89,9.39)):
        p=rr(w,h,r,s*109.4,108.73)
        A.append(np.c_[p,rear_z(p[:,1])+z])
    return np.asarray(A)

def output_ear(s):
    x=116.8*s
    return stacks(((16.22,18.87,3.98,31.08,x,-111.98),(20.76,23.94,6.17,32.06,x,-112.1),
      (20.91,23.94,6.18,36.79,x,-112.1),(17.07,20.14,4.08,39.28,x,-111.98)))

def feeder_post(s):
    x=108.9*s
    return stacks(((15.31,17.43,4.76,77.28,x,111.7),(17.19,18.57,5.34,81.71,x,111.0),
       (16.03,15.24,4.65,91.37,x,105.2),(13.75,15.24,4.33,104.00,x,97.1),
       (13.09,13.21,4.31,111.62,x,91.55),(12.25,12.14,4.04,115.12,x,91.03)))

def hinge_cross():
    return stacks(((255.2,11.2,4.27,104.72,0.,58.8),(263.5,14.1,5.63,105.58,0.,58.8),
         (265.32,15.0,6.28,108.94,0.,58.8),(260.14,13.44,4.75,111.04,0.,58.8)))

def main_tray():
    return stacks(((221.56,89.6,13.66,32.82,0.,-156.7),(230.72,97.31,16.68,33.44,0.,-156.7),
      (233.61,100.4,18.13,35.43,0.,-156.7),(233.41,100.22,18.09,38.07,0.,-156.7),
      (229.59,96.61,16.91,38.39,0.,-156.7)))

def extension():
    return stacks(((205.53,84.5,12.72,39.161,0.,-167.31),(210.89,89.71,15.29,39.705,0.,-167.31),
      (212.06,90.08,15.60,40.42,0.,-167.31),(210.42,88.79,14.85,40.96,0.,-167.31)))

def tray_rail(s):
    # The runner overhangs, leaving the normal free clearance above the extension.
    W=np.array(((101.1,41.61),(108.70,41.61),(109.10,41.22),(109.10,37.19),
       (113.88,37.19),(114.43,37.85),(114.43,41.91),(113.63,42.60),(101.1,42.60)))
    return np.asarray([np.c_[W[:,0]*s,np.full(len(W),y),W[:,1]] for y in (-191.6,-190.4,-122.8,-121.5)])

def ear(A,idx):
    C=A[:,[0,2]]
    def k(i,j,l):return (C[j,0]-C[i,0])*(C[l,1]-C[i,1])-(C[j,1]-C[i,1])*(C[l,0]-C[i,0])
    sg=np.sign(sum(k(idx[0],idx[j],idx[j+1]) for j in range(1,len(idx)-1)))
    U=list(idx);S=[]
    while len(U)>3:
        for i,b in enumerate(U):
            a=U[i-1];c=U[(i+1)%len(U)]
            if sg*k(a,b,c)<1.e-9 or any(min(sg*k(a,b,n),sg*k(b,c,n),sg*k(c,a,n))>=-1.e-8 for n in U if n not in (a,b,c)):
                continue
            S.append((a,b,c));U.pop(i);break
        else:raise ValueError("Paper tray cheek failed concave triangulation")
    S.append(tuple(U));return S

def special(A):
    Q=Patch()
    for a,b in zip(A[:-1],A[1:]):Q.bridge(a,b)
    for q in A[[0,-1]]:
        for j in ear(q,list(range(len(q)))):Q.face(q[list(j)])
    return Q.done()

def roller(y,s):
    z=float(path_z(y))+s*4.57
    return swing_cyl(0.,((2.17,-126.45),(2.55,-125.97),(2.66,-118.18),(4.01,-117.95),(4.26,-117.49),
      (4.26,117.49),(4.01,117.95),(2.66,118.18),(2.55,125.97),(2.17,126.45)),(0.,y,z))

def path_bed(a,b,side):
    P=[]
    for y in np.linspace(a,b,29):
        k=float(path_z(y))+side*3.45
        if side==1:l=k;h=k+3.1
        else:l=k-3.1;h=k
        P.append(np.array(((-113.92,y,l),(113.92,y,l),(113.92,y,h),(-113.92,y,h))))
    return np.asarray(P)

def rail():
    return swing_cyl(0.,((3.71,-124.77),(4.16,-124.25),(4.22,-123.65),
       (4.22,123.49),(4.16,124.21),(3.71,124.91)),(0.,DY,DZ))

def bushing():
    D=((6.87,-17.15),(7.47,-16.66),(7.92,-15.87),(7.92,15.94),(7.41,16.7),(6.83,17.12),
       (4.61,17.12),(4.47,16.58),(4.47,-16.62),(4.61,-17.15))
    return swing_cyl(SX,D,(0.,DY,DZ))

def carriage():
    return stacks(((48.64,40.76,6.75,50.53,SX,-34.01),(51.44,43.11,7.56,51.45,SX,-34.01),
      (56.01,46.29,8.41,55.82,SX,-34.01),(56.01,46.29,8.41,70.31,SX,-34.01),
      (53.72,44.4,7.99,73.39,SX,-34.01),(50.2,41.42,7.52,74.17,SX,-34.01)))

def cartridge(i,top=False):
    x=SX+(i-1.5)*12.07;y=-34.9
    S=((10.89,25.67,3.72,69.78),(11.32,26.22,4.01,71.12),(11.32,26.22,4.01,87.49),
       (10.47,24.37,3.48,90.17)) if not top else (
       (10.15,19.22,3.07,86.98),(11.44,20.68,3.97,88.25),(11.41,20.53,3.86,90.01),
       (10.41,19.52,3.45,91.28))
    return stacks(tuple((w,d,r,z,x,y) for w,d,r,z in S))

def but(i):
    x=(-154.16,-154.16,-154.14)[i];y=(-79.27,-54.01,-33.93)[i]
    w=(15.08,15.08,11.2)[i];h=(12.06,12.06,4.67)[i]
    return stacks(((w-.5,h-.47,min(w,h)*.39,125.77,x,y),(w,h,min(w,h)*.42,126.40,x,y),
       (w,h,min(w,h)*.42,127.92,x,y),(w-.88,h-.80,min(w,h)*.365,128.69,x,y)))

def sweep(A,ring=False,uv="normal"):
    Q=Patch(uv)
    for a,b in zip(A[:-1],A[1:]):Q.bridge(a,b)
    if ring:Q.bridge(A[-1],A[0])
    else:Q.cap(A[0]);Q.cap(A[-1])
    return Q.done()

def surface(out):
    rng=np.random.default_rng(440202);n=RESOLUTION;t=(np.arange(n,dtype=np.float32)+.5)/n
    u=t[None,:];v=t[:,None]
    a=lattice(rng,31);b=lattice(rng,164);f=lattice(rng,696)
    w=np.sin(math.tau*(296*u+.142*b))*np.sin(math.tau*(291*v+.17*a))
    C=(1.+.035*a+.027*b+.020*f+.062*w)[...,None]*np.array([.651,.559,.463],np.float32)
    return material(out,OAT,C,.621+.033*a+.035*w+.011*f,.0059*w+.0025*b+.0017*f,365.)

def solid(n,c,r,m=0.):
    t=bpy.data.materials.new(n);t.use_nodes=True;t.diffuse_color=(*c,1)
    q=t.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return t

def mesh(n,data,m,soft=False):
    P,F,U=data
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid printer source "+n)
    q.materials.append(m);q.uv_layers.new(name="Marigold physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for k in q.polygons:k.material_index=0;k.use_smooth=soft
    b=bmesh.new();b.from_mesh(q);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(q);b.free();q.update()
    o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o)
    if n in MOVE or n==EXT:
        o.shape_key_add(name="Basis");k=o.shape_key_add(name=CARKEY if n in MOVE else EXTKEY)
        for v in k.data:
            if n in MOVE:v.co.x+=TRAVEL*.001
            else:v.co.y-=MARGIN*.001
        k.value=0.
    return o

def assemble(out):
    W=surface(out)
    G=solid(SLATE,(.214,.289,.265),.594);K=solid(INK,(.124,.155,.146),.609)
    C=solid(CLAY,(.494,.300,.232),.607);P=solid(PAPER,(.542,.523,.455),.693)
    B=solid(BRASS,(.542,.488,.379),.371,.72);S=solid(GRIP,(.114,.131,.121),.76)
    ink=[solid(n,c,.50) for n,c in zip(COLORS,((.196,.526,.568),(.521,.222,.353),(.676,.518,.168),(.157,.173,.165)))]
    mesh(BASE,sweep(body()),G,True)
    for n,s in zip(CHEEKS,(-1,1)):mesh(n,sweep(cheek(s)),W,True)
    mesh(FACE,sweep(face(),True),G);mesh(BACK,sweep(rear_panel()),G,True)
    mesh(LID,sweep(hood()),W,True);mesh(LID_LIN,sweep(lining()),G)
    for n,x,s,p,k in zip(HARM,(-93.7,93.7),(-1,1),HP,AXLE):
        mesh(n,sweep(fixed_hinge(x,s),True),B);mesh(p,sweep(move_hinge(x,s),True),B)
        mesh(k,sweep(pivot(x,s)),B)
    mesh(INPUT,sweep(feed()),P,True)
    for n,s in zip(FENCE,(-1,1)):mesh(n,sweep(fence(s)),C,True)
    mesh(MAIN,sweep(main_tray()),C,True);mesh(EXT,sweep(extension()),P,True)
    mesh(BEAM,sweep(hinge_cross()),G,True)
    for n,k,sg in zip(EAR,RISER,(-1.,1.)):
        mesh(n,sweep(output_ear(sg)),G,True);mesh(k,sweep(feeder_post(sg)),G,True)
    for n,s in zip(TRAK,(-1,1)):mesh(n,special(tray_rail(s)),G)
    for n,(y,s) in zip(PRESS,((-82.0,1),(-82.0,-1),(-22.,1),(-22.,-1))):
        mesh(n,sweep(roller(y,s)),S,True)
    for n,(a,b0) in zip(LWG,((-114.91,-87.1),(-76.90,-27.1),(-16.90,85.35))):
        mesh(n,sweep(path_bed(a,b0,-1)),P)
    for n,(a,b0) in zip(UPG,((-111.88,-87.1),(-76.90,-27.1),(-16.90,84.12))):
        mesh(n,sweep(path_bed(a,b0,1)),G)
    mesh(RAIL,sweep(rail()),B,True);mesh(BRG,sweep(bushing(),True),B)
    mesh(HEAD,sweep(carriage()),K,True)
    for i,(n,k,c) in enumerate(zip(CART,TAB,ink)):
        mesh(n,sweep(cartridge(i)),K);mesh(k,sweep(cartridge(i,True)),c)
    for i,n in enumerate(BTN):mesh(n,sweep(but(i)),(C,C,ink[2])[i])
    for n,y in zip(FOOT,(-78.6,79.35)):mesh(n,sweep(foot(y)),S,True)

def expected():
    return {BASE:SLATE,**{n:OAT for n in CHEEKS},FACE:SLATE,BACK:SLATE,LID:OAT,LID_LIN:SLATE,
       **{n:BRASS for n in (*HARM,*HP,*AXLE)},INPUT:PAPER,**{n:CLAY for n in FENCE},
       MAIN:CLAY,EXT:PAPER,**{n:SLATE for n in TRAK},**{n:GRIP for n in PRESS},**{n:PAPER for n in LWG},
       **{n:SLATE for n in UPG},RAIL:BRASS,BRG:BRASS,HEAD:INK,**{n:INK for n in CART},
       **dict(zip(TAB,COLORS)),BTN[0]:CLAY,BTN[1]:CLAY,BTN[2]:COLORS[2],**{n:GRIP for n in FOOT},**{n:SLATE for n in (*EAR,*RISER,BEAM)}}

def outdir(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from main checkout")
    return Path.cwd()/"assets"/"Studio"/ID/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    assemble(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False)

def inspect(o,n,fmt):
    M=[k.material for k in o.material_slots]
    if len(M)!=1 or M[0] is None or M[0].name!=n or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Actual material or UV changed "+o.name)
    if fmt=="blend" and n==OAT:
        I=[k.image for k in M[0].node_tree.nodes if k.type=="TEX_IMAGE" and k.image]
        if len(I)<3 or not all(k.packed_file and min(k.size)>=2048 for k in I):raise ValueError("Missing packed linen casing")
    g=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q=g.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);g.to_mesh_clear()
    if fmt=="glb" and any(not j.is_manifold for j in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    a=sum(not j.is_manifold or not j.is_contiguous for j in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if a or n or v<=0:raise ValueError("Actual assembly piece invalid "+str((o.name,a,n,v)))
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(p)*.001,Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def morph(sc,parts,k,w):
    for n in parts:
        o=sc.objects[n];c=o.data.shape_keys
        if c is None or c.key_blocks.get(k) is None:raise ValueError("Actual archive morph is missing on "+n)
        c.key_blocks[k].value=w
    bpy.context.view_layer.update()

def paper_corridor(M):
    p=[]
    for y in (-113.,-103.,-92.,-82.,-72.,-55.,-41.,-22.,-8.,12.,35.,52.,68.,79.):
        z=float(path_z(y))
        for x in np.linspace(-104.8,104.8,17):
            d=[]
            for v in [M[k][1] for k in (*LWG,*UPG,*PRESS,FACE)]:
                for a in (-1.,1.):
                    Q=cast(v,(x,y,z),(0,0,a),10.1)
                    if Q is not None:d.append(abs(z-Q[2]))
            if not d or min(d)<.272:raise ValueError("Actual A4 channel obstructed "+str((x,y,z,d)))
            p.append(min(d))
    return p

def hinge_pose(a):
    H=Vector(HA)*.001
    return Matrix.Translation(H)@Matrix.Rotation(math.radians(-a),4,"X")@Matrix.Translation(-H)

def rotated(o,a):
    b=bmesh.new();b.from_mesh(o.data);b.transform(hinge_pose(a)@o.matrix_world);t=BVHTree.FromBMesh(b);b.free()
    return t

def audit(out,fmt):
    sc=load(out,ID,fmt);bpy.context.view_layer.update()
    E=expected();O={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(O)!=set(E):raise ValueError("A photographic sheet leaked into the asset")
    def get(n):return inspect(O[n],E[n],fmt)
    M={n:get(n) for n in O}
    for a,b in ((*[(n,BASE) for n in (*CHEEKS,*FOOT)],(FACE,CHEEKS[0]),(FACE,CHEEKS[1]),
       (BACK,CHEEKS[0]),(BACK,CHEEKS[1]),(LID,LID_LIN),(MAIN,TRAK[0]),(MAIN,TRAK[1]),
       (EAR[0],MAIN),(EAR[1],MAIN),(EAR[0],FACE),(EAR[1],FACE),(RISER[0],BACK),(RISER[1],BACK),
       (RISER[0],INPUT),(RISER[1],INPUT),(BEAM,CHEEKS[0]),(BEAM,CHEEKS[1]),
       *((k,BEAM) for k in HARM),*((k,LID) for k in HP),
       (HEAD,BRG),*((n,k) for n,k in zip(CART,TAB)),*((n,INPUT) for n in FENCE))):
        if not M[a][1].overlap(M[b][1]):raise ValueError("Actual assembly detached "+str((a,b)))
    for n,p,k in zip(HARM,HP,AXLE):
        P=M[k][1]
        if M[n][1].overlap(P) or M[p][1].overlap(P):raise ValueError("Actual lid hinge binds")
        for a in (18.,37.,64.):
            if rotated(O[p],a).overlap(P):raise ValueError("Lid hinge binds when opened")
    z=[]
    for t in np.linspace(0.,1.,9):
        morph(sc,MOVE,CARKEY,float(t))
        A,T=get(BRG);C,_=get(HEAD)
        if T.overlap(M[RAIL][1]) or abs(A[:,0].mean()-SX-t*TRAVEL)>.04:
            raise ValueError("Actual inkjet rail misses or binds at "+str(t))
        z.append(float(A[:,0].mean()))
        if t in (0.,1.,.5):
            for n in TAB:
                V,_=get(n)
                if not (C[:,0].min()<V[:,0].mean()<C[:,0].max()):raise ValueError("Ink cartridge no longer follows carriage")
    morph(sc,MOVE,CARKEY,0.)
    C=M[EXT][0][:,1].mean()
    for t in (0.,.25,.5,.75,1.):
        morph(sc,(EXT,),EXTKEY,t)
        Q,T=get(EXT)
        if abs(Q[:,1].mean()-C+t*MARGIN)>.050 or T.overlap(M[MAIN][1]) or any(T.overlap(M[n][1]) for n in TRAK):
            raise ValueError("Actual output tray extension interferes")
    morph(sc,(EXT,),EXTKEY,0.)
    k=paper_corridor(M)
    R=dict(status="passed",format=fmt,solids=len(M),actual_paper_corridor_probes=len(k),
      tightest_single_side_paper_clearance_mm=min(k),actual_cartridge_center_travel_mm=abs(z[-1]-z[0]),
      actual_output_extension_mm=MARGIN,scope="Geometric model and clearance only, no print validation.")
    with (out/("h440-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(R,f,indent=2)
    print(json.dumps(R),flush=True)

def page_art(out):
    n=RESOLUTION;t=(np.arange(n,dtype=np.float32)+.5)/n
    u=t[None,:];v=t[:,None]
    k=1.+.010*np.cos(u*1493.+v*1251.)+.009*np.sin(u*1147.-v*1309.)
    C=k[...,None]*np.array([.753,.701,.606],np.float32)
    ink=np.zeros((n,n),np.float32)
    for i in range(9):
        cy=.25+i*.065
        cx=.515+.085*np.sin(i*1.81)
        shape=(((u-cx)/(.053+.005*i))**2+((v-cy)/.041)**2)
        s=np.clip((1.-shape)*10.,0.,1.)
        hue=np.array([.294,.442,.366] if i%3 else [.559,.391,.231],np.float32)
        C=C*(1.-s[...,None])+s[...,None]*hue
    line=np.clip((.0028-abs(u-.52+.012*np.sin(v*19)))*310.,0.,1.)*(v>.135)*(v<.865)
    C=C*(1.-line[...,None])+line[...,None]*np.array([.298,.397,.313],np.float32)
    a=solid("Photo only original foliage print",(.753,.701,.606),.84)
    q=a.node_tree;I=q.nodes.new("ShaderNodeTexImage")
    I.image=save_image("Photo only original inkjet foliage proof",C,False,output=out,pack=True)
    I.extension="EXTEND";q.links.new(I.outputs["Color"],q.nodes["Principled BSDF"].inputs["Base Color"])
    return a

def paper(out):
    P=solid("Photo only plain rear A4 paper",(.737,.690,.593),.91)
    E=page_art(out)
    for i in range(3):
        # Visible length in the feeder is shorter than the portion still below the slot.
        a=rr(210.,108.,1.27,0.,140.0)
        Q=np.asarray([np.c_[a,rear_z(a[:,1])+z] for z in (.123+i*.179,.281+i*.179)])
        mesh("Photo only safely guided blank sheet "+str(i+1),sweep(Q),P)
    F=[]
    for y in np.linspace(-252.6,-82.3,92):
        k=float(np.clip((-y-104.)/100.,0.,1.))
        z=43.58-2.34*k*k*(3.-2.*k)+.49*max(0.,(-y-215.)/40.)**2
        F.append(np.array(((-105.,y,z),(105.,y,z),(105.,y,z-.192),(-105.,y,z-.192))))
    mesh("Photo only short exposed part of printed A4 page",sweep(np.asarray(F),False,"page"),E)

def stage(sc):
    L=(
      ((-.630,-.291,.702),30.6,.261,.225,(1.,.875,.768),(0.,-.014,.065)),
      ((.495,-.545,.308),15.37,.201,.231,(.888,.936,1.),(.022,-.008,.061)),
      ((.493,.580,.542),18.3,.216,.165,(1.,.936,.861),(.011,.015,.071)))
    for o,(p,w,a,b,c,t) in zip([o for o in sc.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c
        orient(o,t)
    A=sc.world.node_tree.nodes["Background"].inputs
    A["Color"].default_value=(.129,.140,.151,1);A["Strength"].default_value=.37
    sc.view_settings.exposure=-.17
    G=bpy.data.materials.get("Temporary - matte gray")
    if G:G.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.172,.210,.190,1.)

def render(out,mode,view,w="1920",spp="64"):
    V={"hero":((.334,-.514,.410),(0.,.025,.126),.763),
       "use":((.306,-.518,.453),(0.,-.004,.144),.868),
       "service":((.293,-.440,.429),(0.,.019,.128),.775),
       "rear":((.367,.522,.376),(0.,.020,.118),.753)}
    p,t,s=V[view];f=out/(mode+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ID,mode)
    if view=="service":
        H=hinge_pose(65.)
        for n in HAIRS:sc.objects[n].matrix_world=H@sc.objects[n].matrix_world
        morph(sc,MOVE,CARKEY,.5)
    if view=="use":
        morph(sc,(EXT,),EXTKEY,1.)
        paper(out)
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.001
    stage(sc)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    p=outdir(r)
    if a=="build" and not args:return build(p)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(p,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(p,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|use|service|rear [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
