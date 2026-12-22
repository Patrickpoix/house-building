"""H419 / Mora: direct thermal label maker for a home organization desk.
Brother QL-600 62 mm class and lift-up roll access, form/function reference only:
https://support.brother.com/g/b/spec.aspx?c=us&lang=en&prod=lpql600eus
Original warm mauve shell, through-fitted 58 mm paper roll and keyed lid.
No electronic/thermal printing, connector wiring, or durability claim.
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|open|rear [px] [spp]
"""
import math,json,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION,save_image
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ASSET="H419"
BASE="01 Deep plum lower printer shell"
LID="02 Dusty mauve removable roll door"
WINDOW="03 Translucent roll view lens"
BEZEL="04 Recessed roll view surround"
ROLL="05 Wound label paper roll"
CORE="06 Reusable cardboard support core"
SPINDLE="07 Continuous media spindle"
BACKER="08 Threaded label carrier strip"
LABEL="09 Printed pantry paper label"
PIN="10 Warm steel hinge axle"
MID="11 Roll door rotating journal"
LINK="12 Roll door hinge link"
HEAD="13 Recessed thermal head representation"
PLATEN="14 Retained feed platen"
TRIM="15 Fine front output apron"
PANEL="16 Lower control surface"
BTN="17 Lichen colored feed key"
LENS="18 Gentle power light"
PORT="19 Rear connector recess liner"
DATA="20 Recessed data receptacle"
POWER="21 Recessed power inlet"
FIXED=("22 Stationary left hinge barrel","23 Stationary right hinge barrel")
TABS=("24 Stationary left body hinge link","25 Stationary right body hinge link")
BRACKETS=("26 Left spindle saddle","27 Right spindle saddle")
FEET=("28 Left front rubber foot","29 Right front rubber foot","30 Left rear rubber foot","31 Right rear rubber foot")
TOWERS=("32 Left fixed platen tower","33 Right fixed platen tower")
SLOT_Y=-65.0
SZ=51.85
SLOT_W=65.1
HY=80.86
HZ=56.04
OPEN=math.radians(-103.0)
RY=15.72
RZ=61.52
RR=28.46
PRINT_Y=-52.18
PRINT_Z=46.14
PIN_R=1.669
PIN_B=1.829
KEY="Lift roll access lid 103 degrees"
MLID="Warm mauve cast texture"
MBASE="Black plum molding"
MPLAIN="Deep mulberry control rubber"
MTRIM="Brown bronze satin trim"
MVIEW="Smoked iris transparent window"
MROLL="Ivory wound label paper"
MCORE="Toasted raw paper core"
MN="Quiet steel rods"
MBACK="Faint tan release liner"
MLABEL="Basil direct thermal ink"
MKEY="Light lichen molded key"
MLED="Muted green power indicator"
MRUB="Dark seating rubber"

def expected():
    d={BASE:MBASE,LID:MLID,WINDOW:MVIEW,BEZEL:MBASE,ROLL:MROLL,CORE:MCORE,SPINDLE:MN,
       BACKER:MBACK,LABEL:MLABEL,PIN:MN,MID:MTRIM,LINK:MLID,HEAD:MPLAIN,PLATEN:MPLAIN,
       TRIM:MTRIM,PANEL:MPLAIN,BTN:MKEY,LENS:MLED,PORT:MBASE,DATA:MN,POWER:MPLAIN}
    d.update({k:MTRIM for k in FIXED});d.update({k:MBASE for k in (*TABS,*BRACKETS,*TOWERS)})
    d.update({k:MRUB for k in FEET})
    return d

def plain(n,c,r,m=0.):
    x=bpy.data.materials.new(n);x.use_nodes=True;x.diffuse_color=(*c,1)
    q=x.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return x

def mauve(out):
    rng=np.random.default_rng(419432)
    macro=lattice(rng,38);f=lattice(rng,221);n=lattice(rng,578)
    C=(1.+.048*macro+.033*f+.007*n)[...,None]*np.array([.608,.424,.469],np.float32)
    return material(out,MLID,C,.493+.045*f+.022*macro,.0094*f+.0024*n,143.)

def label_texture(out):
    N=RESOLUTION;r=(np.arange(N,dtype=np.float32)+.5)/N-.5
    X=r[None,:]*54.;Y=r[:,None]*42.
    C=np.broadcast_to(np.array([.881,.839,.732],np.float32),(N,N,3)).copy()
    mask=np.zeros((N,N),np.float32);deco=np.zeros_like(mask)
    def stroke(target,A,B,w):
        a=np.array(A);v=np.array(B)-a
        p=[max(0,int((min(s,t)-w)*N/k+N/2)-1) for s,t,k in zip(A,B,(54.,42.))]
        q=[min(N,int((max(s,t)+w)*N/k+N/2)+2) for s,t,k in zip(A,B,(54.,42.))]
        xx=X[:,p[0]:q[0]];yy=Y[p[1]:q[1],:]
        t=np.clip(((xx-a[0])*v[0]+(yy-a[1])*v[1])/np.dot(v,v),0,1)
        g=np.clip(.5+(w/2-np.hypot(xx-a[0]-t*v[0],yy-a[1]-t*v[1]))*N/50.,0,1)
        a=target[p[1]:q[1],p[0]:q[0]]
        np.maximum(a,g,out=a)
    letters={
      "B":(((0,0),(0,9),(3.43,9),(4.89,8.2),(4.98,6.49),(3.95,4.89),(0,4.70)),
           ((3.95,4.89),(5.07,3.84),(5.33,2.00),(4.08,.16),(0,0))),
      "A":(((0,0),(2.64,9),(5.29,0)),((1.14,3.77),(4.15,3.77))),
      "S":(((5.2,8.05),(3.79,9),(1.59,8.8),(.42,7.58),(.38,6.12),(1.67,5.14),(4.1,4.52),(5.03,3.63),(5.03,1.79),(4.1,.40),(1.75,.06),(.41,.91)),),
      "I":(((.2,8.9),(5.0,8.9)),((2.6,8.9),(2.6,.15)),((.2,.15),(5.,.15))),
      "L":(((.33,9.0),(.33,.15),(5.40,.15)),)}
    for i,k in enumerate("BASIL"):
        for s in letters[k]:
            for a,b in zip(s,s[1:]):
                cx=-16.85+i*6.75
                stroke(mask,(cx+a[0],a[1]-6.75),(cx+b[0],b[1]-6.75),.83)
    for y in (-12.0,7.8):stroke(deco,(-20.3,y),(20.3,y),.30)
    for t in (-1.,1.):
        p=np.array([[0.,10.1],[3.12*t,11.6],[3.84*t,14.0],[1.08*t,13.7],[0.,10.1]])
        for a,b in zip(p,p[1:]):stroke(deco,a,b,.45)
    for mask_,color in ((deco,(.31,.373,.275)),(mask,(.159,.176,.137))):
        C=C*(1-mask_[...,None])+mask_[...,None]*np.array(color,np.float32)
    m=plain(MLABEL,(.79,.74,.65),.77)
    t=m.node_tree;n=t.nodes.new("ShaderNodeTexImage")
    n.image=save_image("Basil label original artwork",C,False,output=out,pack=True)
    t.links.new(n.outputs["Color"],t.nodes["Principled BSDF"].inputs["Base Color"])
    return m

def sq(w,d,r,n=18):
    P=[]
    for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        a=np.linspace(i*math.pi/2,(i+1)*math.pi/2,n)
        P.extend(np.c_[sx*(w/2-r)+r*np.cos(a),sy*(d/2-r)+r*np.sin(a)])
    return np.asarray(P)

def loft(pro,loc=(0.,0.)):
    R=[]
    for w,d,r,z in pro:
        P=sq(w,d,r)+np.array(loc)
        R.append(np.c_[P,np.full(len(P),z)])
    return np.asarray(R)

def block(w,d,r,loc,z,t,b=.7):
    return loft([(w-2*x,d-2*x,r-x,z+a) for x,a in ((b,0),(.40*b,.17*b),(0.,b),(0.,t-b),(.38*b,t-.14*b),(b,t))],loc)

def by(A):return np.asarray(A)[...,[0,2,1]]

def tub():
    return loft(((106.93,134.3,14.46,1.23),(111.32,140.8,16.3,1.60),
      (115.72,145.5,18.21,3.58),(118.66,148.1,19.42,7.3),(119.21,148.7,19.65,13.8),
      (121.14,151.64,20.23,40.),(121.54,152.22,20.54,52.31),(121.28,151.90,20.45,55.16),
      (120.19,150.72,19.94,56.28),(118.29,148.89,19.34,56.51),(113.91,145.49,17.44,56.45),
      (112.36,144.05,16.96,55.63),(111.46,142.94,16.41,52.23),(109.75,139.85,15.86,14.70),
      (107.22,136.50,14.91,11.11),(104.31,133.31,13.86,9.33),(101.65,129.50,12.66,8.55)))

def door():
    return loft(((100.31,122.60,15.3,91.88),(106.92,132.0,16.72,91.49),
      (110.12,140.80,18.3,89.18),(111.76,144.79,18.81,83.27),(112.51,145.80,19.02,70.90),
      (114.16,147.20,19.46,58.46),(114.94,148.12,19.86,56.68),
      (117.20,150.24,20.55,56.51),(120.18,152.92,21.51,57.03),
      (122.35,154.50,22.45,59.71),(122.7,154.7,22.61,63.70),
      (121.13,152.91,22.1,74.77),(118.83,148.43,20.93,85.21),
      (115.32,142.70,19.93,92.64),(112.11,137.02,18.35,96.17),
      (105.90,129.73,16.19,98.71),(101.45,124.50,15.48,99.32)))

def circleX(cy,cz,pr,n=116):
    t=np.arange(n)*math.tau/n;S=np.sin(t);C=np.cos(t)
    return np.asarray([np.c_[np.full(n,x),cy+r*C,cz+r*S] for x,r in pr])

def ring(a,b,cy,z,r,s):
    return circleX(cy,z,((a,s-.19),(a+.16,s-.07),(a+.45,s),(b-.45,s),
       (b-.16,s-.07),(b,s-.19),(b,r+.105),(b-.27,r),(a+.27,r),(a,r+.105)))

def vector(P):
    A=np.asarray(P).copy();y=A[...,1].copy()-HY;z=A[...,2].copy()-HZ
    A[...,1]=HY+math.cos(OPEN)*y-math.sin(OPEN)*z
    A[...,2]=HZ+math.sin(OPEN)*y+math.cos(OPEN)*z
    return A

def strip(y0,y1,w,low,T):
    knots=np.array([-148.,-136.,-122.,-102.,-83.,-70.,-52.,-39.,-27.,-16.,-8.])
    z=np.array([16.4,23.0,34.37,45.29,51.44,51.43,51.08,52.21,56.7,63.9,68.0])
    steps=np.unique(np.r_[np.linspace(y0,y1,74),knots[(knots>y0)&(knots<y1)]])
    q=np.interp(steps,knots,z)+low
    return np.array([[[-w/2,y,v],[w/2,y,v],[w/2,y,v+T],[-w/2,y,v+T]] for y,v in zip(steps,q)])

def mesh_data(R,ring=False):
    j,n=R.shape[:2];P=R.reshape(-1,3);F=[];UV=[]
    cap=lambda q:(.5+P[q,0]/134.,.5+P[q,1]/165.)
    if not ring:
        F.append(tuple(reversed(range(n))));UV.extend(cap(q) for q in F[-1])
    for i in range(j if ring else j-1):
        k=(i+1)%j
        for m in range(n):
            r=(m+1)%n;F.append((i*n+m,i*n+r,k*n+r,k*n+m))
            UV.extend(((i/j,m/n),(i/j,(m+1)/n),((i+1)/j,(m+1)/n),((i+1)/j,m/n)))
    if not ring:
        F.append(tuple((j-1)*n+m for m in range(n)));UV.extend(cap(q) for q in F[-1])
    return P,F,UV

def recalc(m):
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free();m.update()

def mesh(n,R,mat=None,ring=False):
    P,F,U=mesh_data(R,ring)
    m=bpy.data.meshes.new(n);m.from_pydata((P*.001).tolist(),[],F)
    if m.validate():raise ValueError("Invalid source mesh "+n)
    if mat:
        m.materials.append(mat);m.uv_layers.new(name="Mora measured UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
        for f in m.polygons:f.material_index=0;f.use_smooth=len(f.vertices)==4 and n not in (BACKER,LABEL)
    recalc(m)
    o=bpy.data.objects.new(n,m);bpy.context.scene.collection.objects.link(o)
    return o

def cut(o,R,mat):
    a=mesh("Temporary removed shell volume",R)
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    m=o.modifiers.new("Real through aperture","BOOLEAN");m.solver="EXACT";m.object=a
    bpy.ops.object.modifier_apply(modifier=m.name);bpy.data.objects.remove(a,do_unlink=True)
    o.data.materials.clear();o.data.materials.append(mat)
    for p in o.data.polygons:p.material_index=0
    recalc(o.data)

def lid_move(o):
    P=np.asarray([tuple(v.co) for v in o.data.vertices])*1000.
    o.shape_key_add(name="Basis")
    g=o.shape_key_add(name=KEY);g.data.foreach_set("co",(vector(P)*.001).astype(np.float32).ravel());g.value=0.

def construct(out):
    B=plain(MBASE,(.222,.158,.185),.51)
    A=mauve(out)
    J=plain(MPLAIN,(.154,.110,.128),.67)
    T=plain(MTRIM,(.489,.383,.268),.36,.67)
    G=plain(MVIEW,(.609,.548,.672),.225)
    go=G.node_tree.nodes["Principled BSDF"].inputs;go["Transmission Weight"].default_value=.83;go["IOR"].default_value=1.45
    W=plain(MROLL,(.812,.784,.716),.76)
    C=plain(MCORE,(.431,.301,.171),.85)
    N=plain(MN,(.522,.487,.432),.35,.73)
    Y=plain(MBACK,(.752,.681,.527),.80)
    K=plain(MKEY,(.361,.457,.268),.49)
    LED=plain(MLED,(.323,.585,.401),.26)
    F=plain(MRUB,(.074,.066,.068),.74)
    b=mesh(BASE,tub(),B)
    cut(b,by(block(SLOT_W,4.66,1.68,(0.,SZ),-85.33,36.84,.36)),B)
    cut(b,by(block(43.71,10.94,3.76,(0.,17.72),65.78,15.91,.56)),B)
    o=mesh(LID,door(),A)
    cut(o,block(49.40,31.47,7.72,(0.,12.72),89.33,15.,.45),A)
    lid_move(o)
    o=mesh(BEZEL,block(51.60,33.75,8.3,(0.,12.72),98.72,1.22,.34),B)
    cut(o,block(45.22,27.63,6.12,(0.,12.72),97.90,4.3,.31),B);lid_move(o)
    o=mesh(WINDOW,block(45.04,27.46,6.02,(0.,12.72),97.70,1.83,.32),G);lid_move(o)
    mesh(ROLL,ring(-29.04,29.04,RY,RZ,7.70,RR),W,True)
    mesh(CORE,ring(-32.64,32.64,RY,RZ,4.19,7.75),C,True)
    mesh(SPINDLE,circleX(RY,RZ,((-46.00,3.45),(-45.55,3.92),(45.55,3.92),(46.00,3.45))),N)
    for n,x in zip(BRACKETS,(-37.55,37.55)):
        r=mesh(n,block(10.48,16.18,5.2,(x,RY),8.26,58.69,1.07),B)
        cut(r,circleX(RY,RZ,((x-6.95,4.14),(x+6.95,4.14))),B)
    mesh(PIN,circleX(HY,HZ,((-59.16,1.12),(-58.87,2.27),(-58.52,2.40),(-58.25,2.26),
      (-58.07,PIN_R),(58.07,PIN_R),(58.25,2.26),(58.52,2.40),(58.87,2.27),(59.16,1.12))),N)
    for i,(n,t,x) in enumerate(zip(FIXED,TABS,(-39.60,39.60))):
        br=(x-16.8,x+10.65) if i==0 else (x-10.65,x+16.8)
        mesh(n,ring(br[0],br[1],HY,HZ,PIN_B,4.22),T,True)
        mesh(t,block(21.47,10.43,4.36,(x,74.2),51.00,3.22,.89),B)
    o=mesh(MID,ring(-27.81,27.81,HY,HZ,PIN_B,4.22),T,True);lid_move(o)
    o=mesh(LINK,block(41.99,10.98,4.54,(0.,75.43),58.42,4.05,1.05),A);lid_move(o)
    for n,x in zip(TOWERS,(-36.27,36.27)):
        mesh(n,block(12.23,16.33,4.18,(x,PRINT_Y),8.19,44.92,1.09),B)
    mesh(PLATEN,circleX(PRINT_Y,PRINT_Z,((-39.,3.72),(-35.1,4.56),(-31.8,4.61),
         (31.8,4.61),(35.1,4.56),(39.,3.72))),J)
    mesh(HEAD,block(73.42,7.41,2.64,(0.,PRINT_Y-.38),51.83,5.92,.77),J)
    mesh(TRIM,block(70.02,10.2,3.63,(0.,-72.05),47.30,2.53,.67),T)
    mesh(BACKER,strip(-143.50,-8.,58.21,0.,.120),Y)
    o=mesh(LABEL,strip(-136.0,-94.0,54.0,.109,.147),label_texture(out))
    U=[(.5+o.data.vertices[p.vertex_index].co.x/.054,
        .5+(o.data.vertices[p.vertex_index].co.y+.115)/.042) for p in o.data.loops]
    o.data.uv_layers[0].data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    mesh(PANEL,by(block(30.37,9.03,3.45,(32.7,33.95),-76.46,2.52,.67)),J)
    mesh(BTN,by(block(12.74,4.23,1.83,(33.5,33.95),-77.84,2.01,.58)),K)
    mesh(LENS,by(block(3.26,3.26,1.43,(22.27,33.95),-77.36,1.36,.43)),LED)
    o=mesh(PORT,by(block(42.68,10.01,3.37,(0.,17.72),69.47,6.34,.58)),B)
    cut(o,by(block(36.23,6.60,2.62,(0.,17.71),72.30,6.64,.41)),B)
    o=mesh(DATA,by(block(12.09,4.79,1.91,(-10.19,17.69),71.34,3.69,.58)),N)
    cut(o,by(block(9.72,2.27,.88,(-10.19,17.69),73.51,4.1,.26)),N)
    o=mesh(POWER,by(block(8.82,5.41,2.36,(10.86,17.73),71.30,3.98,.52)),J)
    cut(o,by(block(5.42,3.48,1.35,(10.86,17.73),73.08,4.1,.31)),J)
    for n,(x,y) in zip(FEET,((-42.,-55.),(42.,-55.),(-42.,55.),(42.,55.))):
        mesh(n,block(13.7,9.14,3.88,(x,y),0.,1.66,.39),F)

def project(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from house-building main")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC";construct(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_texcoords=True,export_normals=True,export_apply=False,export_morph=True)

def readback(o,m,mode):
    sl=[l.material for l in o.material_slots]
    if len(sl)!=1 or sl[0] is None or sl[0].name!=m or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Bad material or UV "+o.name)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q=e.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);e.to_mesh_clear()
    if mode=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8e-9)
    f=sum(not x.is_manifold or not x.is_contiguous for x in b.edges)
    z=sum(x.calc_area()<1e-14 for x in b.faces);v=b.calc_volume(signed=True)
    if f or z or v<=0:raise ValueError("Invalid actual closed part "+str((o.name,f,z,v)))
    P=np.asarray([tuple(v.co) for v in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def ray(T,p,d,lim):
    h,_,_,dst=T.ray_cast(Vector(p)*.001,Vector(d).normalized(),lim*.001)
    return None if h is None else float(dst)*1000.

def audit(out,mode):
    sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"};E=expected()
    if set(O)!=set(E):raise ValueError("Named part set unexpectedly changed")
    D={n:readback(o,E[n],mode) for n,o in O.items()}
    if not 121.40<np.ptp(D[BASE][0][:,0])<121.66 or max(abs(D[n][0][:,2].min()) for n in FEET)>.01:
        raise ValueError("Case size or grounded foot changed")
    B,R,C,S,L=[D[n][1] for n in (BASE,ROLL,CORE,SPINDLE,LID)]
    if L.overlap(R) or R.overlap(B) or R.overlap(S) or C.overlap(S) or not R.overlap(C):
        raise ValueError("Label roll is not seated and clear")
    P=D[PIN][1]
    if P.overlap(D[MID][1]) or any(P.overlap(D[n][1]) for n in FIXED):
        raise ValueError("Through shaft blocked by its real hinge")
    for i,(n,t) in enumerate(zip(FIXED,TABS)):
        if not D[n][1].overlap(D[t][1]) or not D[t][1].overlap(B):
            raise ValueError("Case hinge link fails structural seating")
    for n in BRACKETS:
        if D[n][1].overlap(S) or not D[n][1].overlap(B):raise ValueError("Spindle saddle doesn't seat inside case")
    if not D[BACKER][1].overlap(R) or not D[BACKER][1].overlap(D[LABEL][1]):
        raise ValueError("Liner or label detached from media")
    holes=[]
    for x in np.linspace(-29.8,29.8,21):
        if ray(B,(x,-84.,SZ),(0,1,0),28.) is not None:
            raise ValueError("Working front output clearance blocked "+str(x))
        h=ray(D[BACKER][1],(x,-74.25,54.),(0,0,-1),7.)
        if abs(x)<29.12 and (h is None or not 2.41<h<2.51):raise ValueError("Threaded carrier shifted")
        holes.append(h)
    clear=[]
    for f in np.linspace(.013,math.tau+.013,32,endpoint=False):
        d=(0.,math.cos(f),math.sin(f))
        rp=ray(S,(0.,RY,RZ),d,10.);rc=ray(C,(0.,RY,RZ),d,10.)
        ro=ray(R,(0.,RY,RZ),d,34.)
        if rp is None or rc is None or ro is None or not .257<rc-rp<.283 or not 7.67<ro<7.73:
            raise ValueError("Actual wound paper and core bore dimensions incompatible")
        clear.append(rc-rp)
    moves=(LID,WINDOW,BEZEL,MID,LINK)
    for n in moves:
        s=O[n].data.shape_keys
        if s is None or s.key_blocks.get(KEY) is None or abs(s.key_blocks[KEY].value)>1e-5:raise ValueError("No usable lid rotation key")
        s.key_blocks[KEY].value=1.
    bpy.context.view_layer.update()
    M={n:readback(O[n],E[n],mode) for n in moves}
    r0=D[LID][0];r1=M[LID][0]
    if M[LID][1].overlap(R) or not M[MID][1].overlap(M[LINK][1]) or not M[LINK][1].overlap(M[LID][1]) or P.overlap(M[MID][1]):
        raise ValueError("Opened lid misses its rotating mount or clashes with supply")
    if r1[:,2].max()-r0[:,2].max()<107. or np.ptp(D[ROLL][0][:,0])<57.95:raise ValueError("Roll access arc or roll width scaling off")
    report=dict(status="passed",format=mode,editable_parts=len(E),actual_outlet_rays=len(holes),
                wound_media_width_mm=float(np.ptp(D[ROLL][0][:,0])),roll_core_radial_gap_mm=[min(clear),max(clear)],
                lid_open_height_gain_mm=float(r1[:,2].max()-r0[:,2].max()),scope="Geometric media passage only.")
    with (out/("h419-audit-"+mode+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def render(out,mode,view,w="1920",spp="64"):
    a={"hero":((.200,-.229,.201),(0.,-.025,.049),.239),
       "detail":((.069,-.201,.147),(.004,-.077,.039),.175),
       "open":((-.182,-.231,.258),(0.,.024,.093),.317),
       "rear":((-.184,.228,.137),(0.,.030,.044),.209)}
    p,t,s=a[view];fn=out/(mode+"-"+view+"-"+w+".png")
    if fn.exists():raise FileExistsError(fn)
    sc=load(out,ASSET,mode)
    if view=="open":
        for o in sc.objects:
            if o.type=="MESH" and o.data.shape_keys:
                k=o.data.shape_keys.key_blocks.get(KEY)
                if k:k.value=1.
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.001
    gray=bpy.data.materials.get("Temporary - matte gray")
    if gray:gray.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.302,.315,.257,1.)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(fn);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    out=project(r)
    if a=="build" and not args:return build(out)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(out,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(out,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|open|rear [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
