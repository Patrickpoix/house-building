"""H431 / Margin: mechanical indexed line finder for a loose document.
It masks neighboring lines; it is not a copy stand, a measure, or a display.
Class / masking reference: https://shop.rnib.org.uk/products/reading-stationery-guides
Sliding reference: https://www.kensington.com/p/products/ergonomic-desk-accessories/copy-holders/kensington-metal-letter-size-copyholder/
Original furniture-finish desktop aid; no accessibility certification.
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|line|track [px] [spp]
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

ASSET="H431"
BASE="01 Warm quartered ash registration spine"
PAD="02 Recessed grippy underside"
RAIL="03 Captive aluminum line travel rail"
RACK="04 Champagne interval index rack"
C1="05 Reversible anti run off top stop"
C2="06 Reversible anti run off lower stop"
CARR="07 Captive line guide runner"
MASK="08 Through reading window with twin opaque masks"
ARM="09 Cantilever bridge"
PAW="10 Rounded spring lifted interval follower"
G="11 Burnt coral thumb lift paddle"
ASH="Oiled warm ash quartered grain"
TEAL="Dark eucalyptus anodized aluminum"
METAL="Soft champagne rail and index bronze"
RUB="Warm dark cork rubber support"
CLAY="Non reflective burnt coral adjustment tab"
MASK_M="Low sheen warm dark cacao reading bars"
LINE="Index six full lines"
LIFT="Lift detent clear of rack"
YE=41.60
PITCH=6.4
STROKE=-6*PITCH
CX=-83.5
WX=4.9
XPL=-93.2
CH=12
WINDOW=5.56
ROWS=("OPEN THE WINDOW","WATER THE PLANTS","SORT THE SEED TRAYS","WRITE TO OLIVE","FOLD THE TEA TOWELS","FIND THE SMALL VASE","SET OUT FRESH LINEN",
      "CHECK THE BOOK LIST","RETURN THE SCISSORS","PUT THE KETTLE ON","LEAVE A LITTLE TIME","SHUT THE GARDEN GATE","TIDY AWAY THE THREAD")
ACTIVE=(CARR,MASK,ARM,PAW,G)
FONT={
  "A":("01110","10001","10001","11111","10001","10001","10001"),"B":("11110","10001","10001","11110","10001","10001","11110"),
  "C":("01111","10000","10000","10000","10000","10000","01111"),"D":("11110","10001","10001","10001","10001","10001","11110"),
  "E":("11111","10000","10000","11110","10000","10000","11111"),"F":("11111","10000","10000","11110","10000","10000","10000"),
  "G":("01110","10000","10000","10111","10001","10001","01110"),"H":("10001","10001","10001","11111","10001","10001","10001"),
  "I":("01110","00100","00100","00100","00100","00100","01110"),"J":("00001","00001","00001","00001","10001","10001","01110"),
  "K":("10001","10010","10100","11000","10100","10010","10001"),"L":("10000","10000","10000","10000","10000","10000","11111"),
  "M":("10001","11011","10101","10001","10001","10001","10001"),"N":("10001","11001","10101","10011","10001","10001","10001"),
  "O":("01110","10001","10001","10001","10001","10001","01110"),"P":("11110","10001","10001","11110","10000","10000","10000"),
  "Q":("01110","10001","10001","10001","10101","10010","01101"),"R":("11110","10001","10001","11110","10100","10010","10001"),
  "S":("01111","10000","10000","01110","00001","00001","11110"),"T":("11111","00100","00100","00100","00100","00100","00100"),
  "U":("10001","10001","10001","10001","10001","10001","01110"),"V":("10001","10001","10001","10001","01010","01010","00100"),
  "W":("10001","10001","10001","10101","10101","11011","10001"),"X":("10001","10001","01010","00100","01010","10001","10001"),
  "Y":("10001","10001","01010","00100","00100","00100","00100"),"Z":("11111","00001","00010","00100","01000","10000","11111")}

def rr(w,h,r,cx=0.,cy=0.):
    A=[]
    for j,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(j*math.pi/2,(j+1)*math.pi/2,CH)
        A.extend(np.c_[cx+x*(w/2-r)+r*np.cos(t),cy+y*(h/2-r)+r*np.sin(t)])
    return np.asarray(A)

def prism(profile):
    return np.asarray([np.c_[rr(w,l,r,x,y),np.full(CH*4,z)] for w,l,r,z,x,y in profile])

def base():
    return prism(((22.07,218.68,10.44,1.10,-86.1,0.),(23.36,221.9,10.96,1.68,-86.1,0.),
     (23.92,224.4,11.17,2.99,-86.1,0.),(23.92,224.4,11.17,4.68,-86.1,0.),
     (23.16,222.76,10.74,5.62,-86.1,0.),(22.3,221.40,10.45,5.87,-86.1,0.),
     (20.40,218.56,9.59,5.92,-86.1,0.)))

def pad():
    return prism(((17.77,214.13,8.44,0.,-86.1,0.),(20.22,216.62,9.04,.31,-86.1,0.),
     (20.54,216.91,9.26,1.15,-86.1,0.),(18.93,215.0,8.72,1.50,-86.1,0.)))

def mask():
    return prism(((148.95,15.40,5.84,1.26,WX,YE),(152.09,16.9,6.14,1.56,WX,YE),
      (152.9,17.85,6.62,2.14,WX,YE),(152.9,17.85,6.62,3.24,WX,YE),
      (152.2,16.95,6.22,3.75,WX,YE),(143.96,6.33,2.65,3.75,WX,YE),
      (142.8,WINDOW,2.22,3.32,WX,YE),(142.8,WINDOW,2.22,1.72,WX,YE),
      (143.92,6.45,2.75,1.26,WX,YE)))

def sleeve(top,lo,hi):
    if top:
        Q=np.array(((-6.59,8.28),(-6.59,12.10),(-5.98,12.65),(5.97,12.65),(6.59,12.10),(6.59,8.28),
         (5.77,7.55),(4.01,7.55),(4.01,8.56),(5.46,8.56),(5.46,11.08),(-5.46,11.08),
         (-5.46,8.56),(-4.01,8.56),(-4.01,7.55),(-5.77,7.55)))
    else:
        Q=np.array(((-5.20,5.50),(5.20,5.50),(5.45,5.68),(5.45,6.66),
         (3.68,6.66),(3.68,8.80),(5.16,8.80),(5.16,10.42),(4.75,10.79),
         (-4.75,10.79),(-5.16,10.42),(-5.16,8.80),(-3.68,8.80),(-3.68,6.66),
         (-5.45,6.66),(-5.45,5.68)))
    A=[]
    for y in (lo,lo+.759,hi-.759,hi):
        A.append(np.c_[Q[:,0]+CX,np.full(len(Q),y),Q[:,1]])
    return np.asarray(A)

def tooth(y):
    t=(y-YE)/PITCH
    k=np.cos(math.tau*t)
    return 8.111-.788*k+.024*np.cos(2*math.tau*t)

def rack():
    P=[]
    for y in np.linspace(-102.42,102.56,521):
        z=tooth(y)
        P.append(np.array(((XPL-1.77,y,5.52),(XPL+1.77,y,5.52),(XPL+1.71,y,z-.71),
           (XPL+1.39,y,z-.16),(XPL+.98,y,z),(XPL-.98,y,z),
           (XPL-1.39,y,z-.16),(XPL-1.71,y,z-.71))))
    return np.asarray(P)

def endstop(y):
    return prism(((11.33,5.63,2.44,5.72,CX,y),(13.39,7.21,3.02,6.10,CX,y),
       (13.73,7.43,3.13,8.20,CX,y),(12.47,6.80,2.62,10.92,CX,y),
       (10.58,5.64,2.43,11.57,CX,y)))

def bridge():
    return prism(((9.6,10.37,3.37,2.58,-68.18,YE),(10.14,11.27,3.81,3.02,-68.64,YE),
        (10.3,11.35,3.85,4.78,-69.55,YE),(10.88,11.86,3.92,6.30,-71.93,YE),
        (12.85,11.74,3.98,8.29,-71.21,YE),(13.1,12.18,4.21,9.75,-71.53,YE),
        (13.30,12.86,4.42,10.97,-71.65,YE),(17.9,13.34,4.63,11.68,-79.51,YE),
        (16.34,12.74,4.28,12.58,-79.1,YE)))

def pawl():
    return prism(((1.52,.96,.41,7.46,XPL,YE),(1.79,1.24,.54,7.62,XPL,YE),
       (2.08,1.53,.58,8.28,XPL,YE),(2.16,1.74,.67,9.25,XPL,YE),
       (2.6,2.21,.90,10.83,XPL+.1,YE),(2.26,2.13,.83,12.65,XPL+.08,YE),
       (2.03,1.9,.76,14.03,XPL+.07,YE)))

def grip():
    return prism(((9.2,8.62,3.38,11.44,-91.40,YE),(10.33,10.0,3.77,12.29,-92.0,YE),
       (10.88,10.76,4.08,14.41,-92.30,YE),(10.42,10.25,3.91,15.11,-92.55,YE),
       (9.47,8.88,3.51,15.59,-92.61,YE)))

def ear(P,idx):
    q=P[:,[0,2]]
    cross=lambda a,b,c:(q[b,0]-q[a,0])*(q[c,1]-q[a,1])-(q[b,1]-q[a,1])*(q[c,0]-q[a,0])
    sign=np.sign(sum(cross(idx[0],idx[i],idx[i+1]) for i in range(1,len(idx)-1)))
    H=list(idx);F=[]
    while len(H)>3:
        for i,b in enumerate(H):
            a=H[i-1];c=H[(i+1)%len(H)]
            if sign*cross(a,b,c)<=1.e-8:continue
            if any(min(sign*cross(a,b,k),sign*cross(b,c,k),sign*cross(c,a,k))>=-1.e-8 for k in H if k not in (a,b,c)):continue
            F.append((a,b,c));H.pop(i);break
        else:raise ValueError("Invalid rail section")
    F.append(tuple(H))
    return F

def arrays(R,loop=False,uv="plane",special=False):
    j,n=R.shape[:2];P=R.reshape(-1,3);F=[];U=[]
    def f(t):
        x,y,z=P[t]
        if uv=="wood":return (.5+(y/224.5),.5+(x+86.1)/24.0)
        if uv=="paper":return ((x+73.)/155.,(y+96.)/193.)
        return (.5+x/196.,.5+y/225.)
    for i in range(j if loop else j-1):
        h=(i+1)%j
        for k in range(n):
            v=(k+1)%n;a=i*n+k;b=i*n+v;c=h*n+v;d=h*n+k
            F.extend(((a,b,c),(a,c,d)));U.extend(f(t) for t in (a,b,c,a,c,d))
    if not loop:
        if special:
            for k in ear(P,tuple(reversed(range(n))))+ear(P,tuple((j-1)*n+i for i in range(n))):
                F.append(k);U.extend(f(t) for t in k)
        else:
            P=np.r_[P,R[[0,-1]].mean(axis=1)]
            for i in range(n):
                v=(i+1)%n
                for k in ((j*n,v,i),(j*n+1,(j-1)*n+i,(j-1)*n+v)):
                    F.append(k);U.extend(f(t) for t in k)
    return P,F,U

def material_ash(out):
    rng=np.random.default_rng(43105);n=RESOLUTION
    t=(np.arange(n,dtype=np.float32)+.5)/n
    u=t[None,:];v=t[:,None]
    a=lattice(rng,27);b=lattice(rng,131);f=lattice(rng,614)
    k=v+.019*np.sin(math.tau*(.85*u+.252))+.012*np.cos(math.tau*(1.41*u+.44*v))
    grain=np.sin(math.tau*(34.*k+.21*a+.17*b))
    pore=np.exp(-9.1*np.abs(np.sin(math.tau*(88*k+.121*a+.15*b))))*(.57+.43*f)
    C=(1.+.073*grain+.060*a+.033*b-.061*pore)[...,None]*np.array([.566,.375,.227],np.float32)
    return material(out,ASH,C,.536+.024*a+.022*b+.021*pore,.0072*grain-.0076*pore+.0015*f,224.)

def solid(n,c,r,m=0.):
    k=bpy.data.materials.new(n);k.use_nodes=True;k.diffuse_color=(*c,1)
    q=k.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return k

def mesh(n,R,M,loop=False,uv="plane",special=False,soft=False):
    P,F,U=arrays(R,loop,uv,special)
    m=bpy.data.meshes.new(n);m.from_pydata((P*.001).tolist(),[],F)
    if m.validate():raise ValueError("Invalid source mesh "+n)
    m.materials.append(M)
    m.uv_layers.new(name="Margin dimensioned UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for q in m.polygons:q.material_index=0;q.use_smooth=soft
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free();m.update()
    o=bpy.data.objects.new(n,m);bpy.context.scene.collection.objects.link(o)
    if n in ACTIVE:
        o.shape_key_add(name="Basis")
        k=o.shape_key_add(name=LINE)
        for p in k.data:p.co.y+=STROKE*.001
        k.value=0.
        if n in (PAW,G):
            k=o.shape_key_add(name=LIFT)
            k.relative_key=o.data.shape_keys.key_blocks["Basis"]
            for p in k.data:p.co.z+=.00168
            k.value=0.
    return o

def assemble(out):
    W=material_ash(out);T=solid(TEAL,(.185,.257,.235),.463,.30);B=solid(METAL,(.586,.465,.306),.36,.71)
    R=solid(RUB,(.126,.134,.113),.76);C=solid(CLAY,(.633,.290,.183),.523,.053)
    D=solid(MASK_M,(.216,.174,.142),.692)
    mesh(BASE,base(),W,False,"wood")
    mesh(PAD,pad(),R)
    mesh(RAIL,sleeve(False,-107.75,107.75),T,False,"plane",True)
    mesh(RACK,rack(),B)
    for n,y in ((C1,106.62),(C2,-106.62)):mesh(n,endstop(y),C)
    mesh(CARR,sleeve(True,YE-8.39,YE+8.39),T,False,"plane",True)
    mesh(MASK,mask(),D,True)
    mesh(ARM,bridge(),B)
    mesh(PAW,pawl(),B)
    mesh(G,grip(),C)

def expected():
    return {BASE:ASH,PAD:RUB,RAIL:TEAL,RACK:METAL,C1:CLAY,C2:CLAY,CARR:TEAL,
         MASK:MASK_M,ARM:METAL,PAW:METAL,G:CLAY}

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

def inspect(o,m,fmt):
    k=[x.material for x in o.material_slots]
    if len(k)!=1 or k[0] is None or k[0].name!=m or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Incorrect actual material or UV "+o.name)
    if fmt=="blend" and m==ASH:
        I=[n.image for n in k[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(I)<3 or not all(q.packed_file and min(q.size)>=2048 for q in I):raise ValueError("Missing wood maps")
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q=e.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);e.to_mesh_clear()
    if fmt=="glb" and any(not r.is_manifold for r in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    n=sum(not r.is_manifold or not r.is_contiguous for r in b.edges)
    a=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if n or a or v<=0:raise ValueError("Actual part invalid "+str((o.name,n,a,v)))
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def move(sc,k,l):
    for n in ACTIVE:
        O=sc.objects[n]
        if O.data.shape_keys is None:raise ValueError("Saved traveler morphs missing on "+n)
        keys=O.data.shape_keys.key_blocks
        if keys.get(LINE) is None:raise ValueError("Saved line advance missing on "+n)
        keys[LINE].value=k
        if n in (PAW,G):
            if keys.get(LIFT) is None:raise ValueError("Saved follower release missing on "+n)
            keys[LIFT].value=l
    bpy.context.view_layer.update()

def hit(T,x,y):
    w,_,_,q=T.ray_cast(Vector((x,y,24.))*.001,Vector((0.,0.,-1.)),.026)
    return None if w is None else w.z*1000.

def audit(out,fmt):
    sc=load(out,ASSET,fmt);bpy.context.view_layer.update()
    M={o.name:o for o in sc.objects if o.type=="MESH"};E=expected()
    if set(M)!=set(E):raise ValueError("Reading prop leaked into production asset, or a part was lost")
    def read(n):return inspect(M[n],E[n],fmt)
    V={n:read(n) for n in E}
    if not (223.95<np.ptp(V[BASE][0][:,1])<224.55 and np.ptp(V[MASK][0][:,0])>151.6):
        raise ValueError("Incorrect document guide scale")
    for n,p in ((PAD,BASE),(RAIL,BASE),(RACK,BASE),(CARR,ARM),(ARM,MASK),(PAW,G)):
        if not V[n][1].overlap(V[p][1]):raise ValueError("Separated assembly "+str((n,p)))
    B=V[RAIL][1];R=V[RACK][1];f=[];slots=[]
    for i in range(13):
        k=i/12.;pa=i%2!=0;move(sc,k,float(pa))
        y=YE+k*STROKE
        S,C=read(CARR);Q,P=read(PAW);W,T=read(MASK)
        if B.overlap(C) or B.overlap(read(ARM)[1]) or R.overlap(P):
            raise ValueError("Runner, bridge or lifted follower binds at "+str((i,k)))
        rack=hit(R,XPL,y)
        if rack is None or not 7.30<rack<8.98:raise ValueError("Actual bronze index rack lacks peaks and valleys")
        gap=float(Q[:,2].min()-rack)
        if not (.055<gap<.17 if not pa else .10<gap<.31):
            raise ValueError("Actual pawl does not register or lift correctly "+str((i,gap)))
        if abs(W[:,1].mean()-y)>.06 or abs(Q[:,1].mean()-y)>.06:
            raise ValueError("Slide travel did not propagate to line mask")
        for x in np.linspace(-59.,68.,16):
            for dy in (-1.64,0.,1.64):
                if hit(T,x,y+dy) is not None:raise ValueError("Expected line hidden through aperture")
            if hit(T,x,y-PITCH) is None or hit(T,x,y+PITCH) is None:
                raise ValueError("An adjacent line is not masked")
        f.append(gap);slots.append(float(W[:,2].min()))
    move(sc,0.,0.)
    A=np.asarray(f)
    report=dict(status="passed",format=fmt,solids=len(V),actual_line_pitch_mm=PITCH,
      actual_registered_positions=7,lifted_releases_checked=6,actual_window_sight_tests=13*16*5,
      travel_mm=-STROKE,registered_follower_clearance_mm=[float(A[::2].min()),float(A[::2].max())],
      lifted_peak_clearance_mm=[float(A[1::2].min()),float(A[1::2].max())],
      bottom_window_mm=min(slots),scope="Paper held beneath a mechanically moving sight window; no acuity claim.")
    with (out/("h431-audit-"+fmt+".json")).open("x",encoding="utf-8") as h:json.dump(report,h,indent=2)
    print(json.dumps(report),flush=True)

def page_art(n):
    t=(np.arange(n,dtype=np.float32)+.5)/n
    x=-73.+155.*t[None,:];y=-96.+193.*t[:,None]
    grain=.011*np.cos(6.24*x+.731*y)+.008*np.sin(9.74*y-4.88*x)
    C=(1.+grain)[...,None]*np.array([.721,.653,.534],np.float32)
    a=np.zeros((n,n),np.float32)
    for k,text in enumerate(ROWS):
        y0=YE-k*PITCH
        dot=.618
        for i,c in enumerate(text):
            if c==" ":continue
            for j,row in enumerate(FONT[c]):
                for b,s in enumerate(row):
                    if s!="1":continue
                    p=-54.0+dot*(i*6+b)
                    q=y0+dot*(3-j)
                    r=.292-np.maximum(abs(x-p),abs(y-q))
                    a=np.maximum(a,np.clip(r*14.+.05,0.,1.))
        bullet=np.sqrt((x+61.)**2+(y-y0)**2)
        a=np.maximum(a,np.clip((.711-bullet)*11.,0.,1.))
    B=np.zeros((n,n),np.float32)
    for w,c,h in ((42.,-34.,59.),(29.,-40.,63.),(12.,-48.,68.)):
        t=(abs(x-c)<=w*.5)*np.clip((.59-abs(y-h))*6.2,0,1)
        B=np.maximum(B,t)
    C=C*(1.-.83*a[...,None])+a[...,None]*np.array([.036,.046,.041],np.float32)
    C=C*(1.-.70*B[...,None])+B[...,None]*np.array([.178,.223,.197],np.float32)
    return C

def stationery(out):
    P=solid("Photo only muted cream correspondence stock",(.72,.65,.53),.864)
    T=P.node_tree;N=T.nodes.new("ShaderNodeTexImage")
    N.image=save_image("Photo only home notes for the line guide",page_art(RESOLUTION),False,output=out,pack=True)
    N.extension="EXTEND";T.links.new(N.outputs["Color"],T.nodes["Principled BSDF"].inputs["Base Color"])
    A=rr(153.6,192.72,2.63,4.45,.44)
    mesh("Photo only paper with original task rows",np.asarray([np.c_[A,np.full(len(A),z)] for z in (.059,.354)]),
        P,False,"paper")

def custom_light(sc,view):
    L=(
      ((-.329,-.126,.388),5.5,.142,.107,(1.,.882,.768),(-.021,.010,.004)),
      ((.291,-.229,.208),2.77,.114,.148,(.912,.944,1.),(.00,.021,.006)),
      ((.281,.268,.238),2.85,.129,.126,(1.,.925,.836),(-.019,.015,.007)))
    for o,(p,w,a,b,c,t) in zip([o for o in sc.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c
        orient(o,t)
    q=sc.world.node_tree.nodes["Background"].inputs
    q["Color"].default_value=(.122,.136,.141,1.);q["Strength"].default_value=.37
    sc.view_settings.exposure=-.16
    o=bpy.data.materials.get("Temporary - matte gray")
    if o:
        o.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(
          (.219,.264,.239,1.) if view in ("use","line") else (.253,.262,.231,1.))

def render(out,fmt,view,w="1920",spp="64"):
    V={"hero":((.185,-.230,.259),(-.015,0.,.005),.367),
       "detail":((-.177,-.181,.189),(-.067,.034,.007),.167),
       "use":((.064,-.074,.389),(-.016,-.001,.005),.462),
       "line":((.026,-.052,.320),(.005,.003,.003),.174),
       "track":((-.160,.142,.155),(-.068,.006,.006),.139)}
    p,t,s=V[view];f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ASSET,fmt)
    move(sc,1. if view in ("use","line","track") else 0.,1. if view=="track" else 0.)
    if view in ("use","line"):stationery(out)
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.001
    custom_light(sc,view)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    p=outdir(r)
    if a=="build" and not args:return build(p)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(p,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(p,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use|line|track [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
