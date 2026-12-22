"""H413 / Sepal: dual-power home-office desktop calculator.
Class scale / readable display reference: Casio MS-20UC,
https://www.casio.com/intl/basic-calculators/product.MS-20UC-BK/
Original sand wedge case, fern lower shell, engraved-style labels, dark sage equals.
Actual independent keys and wells, display and solar inserts, rear coin-cell hatch.
Asset only: it does not perform arithmetic or simulate electrical behavior.
CLI: -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|rear [px] [samples]
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from instrument_face import GLYPHS
from texture_a019_study import RESOLUTION,save_image
from lookdev import load,orient,studio

ID="H413"
UP="01 Sand upper enclosure with open switch wells"
LOW="02 Fern lower enclosure with integral inner lip"
BEZ="03 Raised LCD bezel"
LCD="04 Polarized display module"
PV="05 Four cell solar insert"
HATCH="06 Recessed battery service cover"
KEY="Key down 1.04 mm"
TRAVEL=1.04
TOP="Warm sand PC molding"
BOT="Muted fern back shell"
BM="Mineral green bezel"
LM="Sage reflective LCD"
PM="Graphite burgundy PV face"
KM="Sepal keypad legends"
RM="Smoke rubber feet"
FX,FY=112.,164.
SLOPE=.058
KEY_RADIUS=2.65
SCREEN=(0.,45.4,86.8,28.8)
SOLAR=(24.1,66.7,38.9,7.7)
BAT=(-10.3,46.1,29.3,23.0)
DARK=("AC","=")
ROWS=(("AC","CE","%","M+","M-"),("7","8","9","/","MR"),("4","5","6","x","MC"),
      ("1","2","3","-","+"),("0","00",".","="))

CUSTOM={
   "A":[[(.35,.25),(2.96,9.6),(5.68,.25)],[(1.34,3.70),(4.56,3.70)]],
   "C":[[(5.55,8.85),(4.60,9.68),(2.03,9.68),(.58,8.03),(.29,6.44),(.29,3.18),(.7,1.72),(2.02,.36),(4.44,.36),(5.53,1.15)]],
   "E":[[(5.49,9.71),(.53,9.71),(.53,.31),(5.49,.31)],[(.57,5.13),(4.66,5.13)]],
   "M":[[(.40,.29),(.40,9.65),(3.,5.45),(5.61,9.65),(5.61,.29)]],
   "R":[[(.44,.28),(.44,9.70),(3.51,9.70),(5.40,8.65),(5.49,6.37),(4.00,5.21),(.44,5.21)],[(2.82,5.21),(5.53,.34)]],
   "%":[[(1,.52),(5.,9.48)],[(1.34,7.09),(1.34,7.60)],[(4.67,2.3),(4.67,2.82)]],
   "-":[[(.73,4.93),(5.27,4.93)]],
   "+":[[(.73,4.93),(5.27,4.93)],[(3.0,2.44),(3.0,7.43)]],
   "=":[[(.73,3.56),(5.27,3.56)],[(.73,6.39),(5.27,6.39)]],
   "x":[[(1.2,3.0),(4.8,7.0)],[(1.2,7.0),(4.8,3.0)]],
   "/":[[(.78,4.97),(5.22,4.97)],[(3.,7.10),(3.,7.40)],[(3.,2.53),(3.,2.83)]],
   ".":[[(2.96,1.79),(2.96,2.2)]]
}

def deck(y):return 15.05+SLOPE*y
def rim(y):return 7.20+.023*y
def specs():
    E={}
    for i,row in enumerate(ROWS):
        for k,label in enumerate(row):
            # Nearly flat row arch. Independent cut outlines no longer share one
            # exactly collinear tangent across multiple separate machined wells.
            y=15.5-i*18.65+(-.222,-.048,.030,-.024,-.176)[k]
            x=-38.+19.*k;w=15.9
            if label=="=":x=28.5;w=34.90
            E[f"{20+i*5+k:02d} Key {label.replace('/','divide').replace('x','times').replace('.','decimal')}"]=(x,y,w,14.80,label)
    return E

def plain(name,c,r,metal=0.):
    a=bpy.data.materials.new(name);a.diffuse_color=(*c,1);a.use_nodes=True
    inputs=a.node_tree.nodes["Principled BSDF"].inputs
    inputs["Base Color"].default_value=(*c,1);inputs["Roughness"].default_value=r;inputs["Metallic"].default_value=metal
    return a

def uv_grid():
    N=RESOLUTION
    q=(np.arange(N,dtype=np.float32)+.5)/N-.5
    return q[None,:]*FX,q[:,None]*FY

def stroke_plane(A,a,b,w):
    N=RESOLUTION
    lo=[max(0,int((min(c,d)-w)/F*N+N/2)-1) for c,d,F in zip(a,b,(FX,FY))]
    hi=[min(N,int((max(c,d)+w)/F*N+N/2)+2) for c,d,F in zip(a,b,(FX,FY))]
    X=(np.arange(lo[0],hi[0],dtype=np.float32)+.5)/N*FX-FX/2-a[0]
    Y=(np.arange(lo[1],hi[1],dtype=np.float32)+.5)/N*FY-FY/2-a[1]
    dx=b[0]-a[0];dy=b[1]-a[1]
    z=np.clip((X[None,:]*dx+Y[:,None]*dy)/(dx*dx+dy*dy),0,1)
    cov=np.clip(.5+(w/2-np.hypot(X[None,:]-dx*z,Y[:,None]-dy*z))*N/FY,0,1)
    dest=A[lo[1]:hi[1],lo[0]:hi[0]]
    np.maximum(dest,cov,out=dest)

def textmark(mask,label,x,y,h):
    pitch=7.05
    for i,c in enumerate(label):
        for stroke in CUSTOM.get(c,GLYPHS.get(c,[])):
            P=[(x+(u-3.+(i-.5*(len(label)-1))*pitch)*h/10,y+(v-5.)*h/10) for u,v in stroke]
            for a,b in zip(P,P[1:]):stroke_plane(mask,a,b,h*.112)

def paint(C,mask,rgb):
    C[:]=C*(1.-mask[...,None])+mask[...,None]*np.array(rgb,np.float32)

def textured(out,name,base,rough,coat=0.):
    mat=plain(name,(.54,.55,.45),rough)
    tree=mat.node_tree;B=tree.nodes["Principled BSDF"]
    iq=tree.nodes.new("ShaderNodeTexImage")
    iq.image=save_image(name+" Albedo",np.clip(base,0,1),False,output=out,pack=True)
    iq.extension="EXTEND";iq.location=(-340,220)
    tree.links.new(iq.outputs["Color"],B.inputs["Base Color"])
    if coat:B.inputs["Coat Weight"].default_value=coat;B.inputs["Coat Roughness"].default_value=.24
    return mat

def keypad_map():
    X,Y=uv_grid();N=RESOLUTION
    C=np.broadcast_to(np.array([.722,.675,.595],np.float32),(N,N,3)).copy()
    ink=np.zeros((N,N),np.float32);bright=np.zeros_like(ink)
    for x,y,w,h,k in specs().values():
        warm=(.565,.286,.196) if k=="AC" else (.255,.365,.290) if k=="=" else \
             (.558,.581,.493) if k in ("%","M+","M-","MR","MC","CE") else (.758,.718,.633)
        C[(np.abs(X-x)<=w/2+.49)&(np.abs(Y-y)<=h/2+.47)]=warm
        textmark(bright if k in DARK else ink,k,x,y,5.9 if len(k)==1 else 4.55)
    paint(C,ink,(.138,.157,.128));paint(C,bright,(.894,.841,.703))
    C*=1+np.random.default_rng(4132).normal(0.,.0045,(N,N,1)).astype(np.float32)
    return C

SEG={
  "a":((-1.9,5.9),(1.95,5.9)),"b":((2.13,.8),(2.13,5.13)),"c":((2.13,-5.1),(2.13,-.86)),
  "d":((-1.9,-5.88),(1.95,-5.88)),"e":((-2.1,-5.1),(-2.1,-.86)),"f":((-2.1,.8),(-2.1,5.1)),
  "g":((-1.9,0.),(1.95,0.))
}
DIGITS={"0":"abcdef","1":"bc","2":"abdeg","3":"abcdg","4":"bcfg","5":"acdfg","6":"acdefg","7":"abc","8":"abcdefg","9":"abcdfg"," ":""}

def lcd_map():
    X,Y=uv_grid();N=RESOLUTION
    base=1.+.046*np.cos((Y-45.4)*.22)+.019*np.sin(X*.036)+.005*np.cos((X+Y)*13.)
    C=base[...,None]*np.array([.525,.579,.430],np.float32)
    shade=np.zeros((N,N),np.float32);seg=np.zeros_like(shade)
    textmark(shade,"M", -35.6,54.5,2.4)
    textmark(shade,"%", -30.2,54.5,2.4)
    for i,k in enumerate("       12850"):
        x=-36.15+i*6.53;y=43.59
        for sid,(a,b) in SEG.items():
            def place(q):return x+q[0]+.072*q[1],y+q[1]
            stroke_plane(seg if sid in DIGITS[k] else shade,place(a),place(b),1.08)
        stroke_plane(seg if i==9 else shade,(x+3.16,y-5.66),(x+3.16,y-5.84),.78)
    paint(C,shade,(.455,.508,.381));paint(C,seg,(.114,.164,.112))
    return C

def pv_map():
    X,Y=uv_grid()
    base=1.+.056*np.cos((X+Y)*.19)+.035*np.sin(Y*32.)+.025*np.cos(X*1.85)
    c=base[...,None]*np.array([.172,.135,.139],np.float32)
    lines=np.zeros(base.shape,np.float32)
    for x in (14.45,24.1,33.75):
        stroke_plane(lines,(x,63.05),(x,70.35),.19)
    stroke_plane(lines,(5.,64.6),(43.,64.6),.115)
    paint(c,lines,(.43,.369,.26))
    return c

def rounded(w,d,r,n=18):
    P=[]
    for i,(u,v) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        a=np.linspace(i*math.pi/2,(i+1)*math.pi/2,n);P.extend(np.c_[u*(w/2-r)+r*np.cos(a),v*(d/2-r)+r*np.sin(a)])
    return np.asarray(P)

def loop(w,d,r,loc,fun):
    a=rounded(w,d,r);a+=np.array(loc)
    return np.c_[a,fun(a[:,1])+np.zeros(len(a))]

def plate(w,d,r,loc,fun,depth,b):
    R=[]
    for k,t in ((b,0),(.31*b,.19*b),(0.,b),(0.,depth-b),(.31*b,depth-.16*b),(b,depth)):
        R.append(loop(w-2*k,d-2*k,r-k if r>k+.02 else .06,loc,lambda y:fun(y)+t))
    return np.asarray(R)

def upper_rows():
    R=[]
    rows=((96.8,145.2,8.,lambda y:deck(y)-2.10),(98.4,146.8,8.4,lambda y:deck(y)-2.14),
          (99.06,147.7,8.7,lambda y:deck(y)-2.61),(100.,148.4,9.05,lambda y:rim(y)+.10),
          (101.0,149.4,9.31,lambda y:rim(y)-.18),(103.7,151.6,10.3,lambda y:rim(y)-.14),
          (105.22,153.25,11.12,lambda y:rim(y)+.28),
          (106.2,154.60,11.65,lambda y:deck(y)-2.74),
          (106.,154.36,11.50,lambda y:deck(y)-1.38),
          (105.12,153.47,11.04,lambda y:deck(y)-.45),
          (103.63,151.93,10.15,deck))
    for w,d,r,f in rows:R.append(loop(w,d,r,(0.,0.),f))
    return np.asarray(R)

def lower_rows():
    R=[]
    rows=((100.0,148.,10.45,lambda y:1.42),(103.16,151.12,11.03,lambda y:1.74),
          (105.04,153.32,11.72,lambda y:2.57),(106.10,154.47,11.84,lambda y:3.86),
          (106.17,154.59,11.72,lambda y:rim(y)-.55),
          (105.31,153.47,10.95,lambda y:rim(y)-.30),
          (101.10,149.38,9.39,lambda y:rim(y)-.28),(100.82,149.13,9.20,lambda y:rim(y)+.34),
          (99.32,147.67,8.61,lambda y:rim(y)+.37),
          (98.62,147.,8.60,lambda y:rim(y)-.24),(97.7,145.98,8.16,lambda y:4.14),
          (96.80,145.09,7.98,lambda y:3.53),(95.86,144.04,7.66,lambda y:3.32))
    for w,d,r,f in rows:R.append(loop(w,d,r,(0.,0.),f))
    return np.asarray(R)

def arrays(R):
    n,k=R.shape[:2];F=[tuple(reversed(range(k)))]
    for i in range(n-1):
        for j in range(k):
            z=(j+1)%k;F.append((i*k+j,i*k+z,(i+1)*k+z,(i+1)*k+j))
    F.append(tuple((n-1)*k+j for j in range(k)))
    return R.reshape(-1,3),F

def recalc(m):
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free()
    m.update()

def UV(m):
    layer=m.uv_layers.get("Physical keypad XY") or m.uv_layers.new(name="Physical keypad XY")
    C=np.array([tuple(v.co) for v in m.vertices])*1000.
    data=[(.5+C[l.vertex_index,0]/FX,.5+C[l.vertex_index,1]/FY) for l in m.loops]
    layer.data.foreach_set("uv",np.asarray(data,np.float32).ravel())

def newmesh(name,allrows,mat=None):
    V=[];F=[]
    for R in allrows:
        A,q=arrays(R);F.extend(tuple(len(V)+j for j in face) for face in q);V.extend(A.tolist())
    m=bpy.data.meshes.new(name);m.from_pydata((np.asarray(V)*.001).tolist(),[],F)
    if m.validate():raise ValueError("Invalid sourced mesh "+name)
    if mat:m.materials.append(mat);UV(m)
    recalc(m)
    o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o)
    return o

def knit(o,rows,mat):
    d=newmesh("Temporary removed enclosure volume",rows)
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    m=o.modifiers.new("Actual apertures","BOOLEAN");m.object=d;m.solver="EXACT"
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(d,do_unlink=True)
    o.data.materials.clear();o.data.materials.append(mat)
    for p in o.data.polygons:p.material_index=0
    recalc(o.data);UV(o.data)

def keyhole(x,y,w,h):
    return np.asarray([loop(w+.49,h+.49,KEY_RADIUS+.245,(x,y),lambda y:deck(y)+dz) for dz in (-3.3,3.3)])

def opening(spec,allow,r,t0,t1):
    x,y,w,d=spec
    return np.asarray([loop(w+allow,d+allow,r,(x,y),lambda y:deck(y)+z) for z in (t0,t1)])

def hatch_cutter(z0,z1):
    x,y,w,d=BAT
    return np.asarray([loop(w+.60,d+.60,3.67,(x,y),lambda y:z) for z in (z0,z1)])

def seat(fname):return [f"{10+i:02d} Rubber pad {fname}" for i in range(4)]

def assemble(out):
    A=plain(TOP,(.646,.581,.477),.52)
    B=plain(BOT,(.202,.252,.204),.56)
    C=plain(BM,(.238,.279,.212),.43)
    T=textured(out,LM,lcd_map(),.29,.19)
    P=textured(out,PM,pv_map(),.29,.23)
    K=textured(out,KM,keypad_map(),.455)
    O=plain(RM,(.073,.093,.079),.74)
    b=newmesh(LOW,[lower_rows()],B);knit(b,[hatch_cutter(-.5,5.4)],B)
    a=newmesh(UP,[upper_rows()],A)
    holes=[keyhole(*r[:4]) for r in specs().values()]
    holes+=[opening(SCREEN,.52,4.22,-3.1,4.),opening(SOLAR,.48,1.62,-3.1,3.)]
    knit(a,holes,A)
    x,y,w,d=SCREEN
    q=newmesh(BEZ,[plate(w+5.2,d+4.82,5.8,(x,y),lambda y:deck(y)-.16,3.42,.72)],C)
    knit(q,[opening(SCREEN,.34,4.11,-1.1,4.)],C)
    newmesh(LCD,[plate(w,d,3.94,(x,y),lambda y:deck(y)-1.70,4.43,.45)],T)
    x,y,w,d=SOLAR
    newmesh(PV,[plate(w,d,1.38,(x,y),lambda y:deck(y)-1.90,2.04,.22)],P)
    x,y,w,d=BAT
    h=newmesh(HATCH,[plate(w,d,3.37,(x,y),lambda y:1.43,2.89,.41)],B)
    knit(h,[plate(8.85,1.46,.70,(x,y),lambda y:.80,1.76,.12)],B)
    for name,(x,y,w,h,label) in specs().items():
        P=plate(w,h,KEY_RADIUS,(x,y),lambda y:deck(y)-2.37,4.95,.49)
        o=newmesh(name,[P],K)
        for f in o.data.polygons:f.use_smooth=len(f.vertices)==4
        o.shape_key_add(name="Basis");k=o.shape_key_add(name=KEY)
        k.data.foreach_set("co",((P.reshape(-1,3)-np.array([0.,0.,TRAVEL]))*.001).astype(np.float32).ravel())
        k.value=0.
    for n,(x,y) in zip(seat("seat"),((-38.,-59.),(38.,-59.),(-38.,61.),(38.,61.))):
        newmesh(n,[plate(13.2,8.1,3.4,(x,y),lambda y:0.,1.81,.41)],O)

def output(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():
        raise ValueError("Run rNN from original house-building directory")
    return Path.cwd()/"assets"/"Studio"/ID/r

def build(out):
    if out.name=="r01":raise ValueError("r01 is retained with its recorded GLB tessellation failure; use r02 or newer")
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    assemble(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_texcoords=True,export_normals=True,export_apply=False,export_morph=True)

def read_part(o,mode,want):
    s=[x.material for x in o.material_slots]
    if len(s)!=1 or s[0] is None or s[0].name!=want or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Material or UV "+o.name)
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=ev.to_mesh();b=bmesh.new();b.from_mesh(m);b.transform(o.matrix_world);ev.to_mesh_clear()
    if mode=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8e-9)
    F=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    tiny=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if F or tiny or v<=0:raise ValueError("Broken reopened part "+str((o.name,F,tiny,v)))
    P=np.array([tuple(v.co) for v in b.verts])*1000.
    T=BVHTree.FromBMesh(b);b.free()
    return P,T

def ray(T,o,d,maxD=52):
    unit=Vector(d).normalized()
    p,_,_,r=T.ray_cast(Vector(o)*.001,unit,.001*maxD)
    return None if p is None else r*1000.

def verify(out,mode):
    sc=load(out,ID,mode);bpy.context.view_layer.update()
    M={o.name:o for o in sc.objects if o.type=="MESH"}
    E={UP:TOP,LOW:BOT,BEZ:BM,LCD:LM,PV:PM,HATCH:BOT}
    E.update({n:RM for n in seat("seat")});E.update({n:KM for n in specs()})
    if set(E)!=set(M):raise ValueError("Unexpected model part set "+str(set(M)^set(E)))
    G={n:read_part(o,mode,E[n]) for n,o in M.items()}
    W,T=G[UP];B,L=G[LOW]
    if not 106.1<np.ptp(W[:,0])<106.3 or not 154.5<np.ptp(W[:,1])<154.8:
        raise ValueError("Unexpected body width or length")
    if not L.overlap(T):raise ValueError("Lower shell has not registered onto inner molding lip")
    if max(abs(G[n][0][:,2].min()) for n in seat("seat"))>.02:raise ValueError("Feet do not sit level")
    for spec,n in ((SCREEN,LCD),(SOLAR,PV)):
        x,y,_,_=spec;d=deck(y)
        if ray(T,(x,y,d+6),(0,0,-1),11.) is not None:raise ValueError("Closed electronic insert well")
        h=ray(G[n][1],(x,y,d+6),(0,0,-1),10.)
        if h is None or not 3.19<h<6.04:raise ValueError("Missing screen insert from its own well")
    x,y,_,_=BAT
    if ray(L,(x,y,.5),(0,0,1),6.) is not None:raise ValueError("Lower service opening is blocked")
    center=ray(G[HATCH][1],(x,y,.15),(0,0,1),6.)
    neighbor=ray(G[HATCH][1],(x,y+2.,.15),(0,0,1),6.)
    if center is None or neighbor is None or not 1.02<center-neighbor<1.32:
        raise ValueError("Battery hatch lacks real recessed slot")
    keys={}
    for n,(x,y,w,h,label) in specs().items():
        kb=M[n].data.shape_keys
        if kb is None or kb.key_blocks.get(KEY) is None or abs(kb.key_blocks[KEY].value)>1e-6:
            raise ValueError("An editable key is missing its rest pose "+n)
        keys[n]=kb.key_blocks[KEY]
        rr=ray(T,(x,y,deck(y)+3.5),(0,0,-1),7.)
        if rr is not None:raise ValueError("Non-through real key well "+n)
    data=[]
    for i in (0.,1.):
        for k in keys.values():k.value=i
        bpy.context.view_layer.update()
        clear=[];btns=[]
        for n,(x,y,w,h,label) in specs().items():
            A,P=read_part(M[n],mode,KM)
            if P.overlap(T) or P.overlap(L):raise ValueError("Editable key clips casing "+str((n,i)))
            z=deck(y)-.49
            for phi in np.linspace(.033,math.tau+.033,12,endpoint=False):
                c,s=math.cos(phi),math.sin(phi);D=(c,s,SLOPE*s)
                e=ray(T,(x,y,z),D,23.);a=ray(P,(x,y,z),D,23.)
                if e is None or a is None or e<=a:
                    raise ValueError("Clearance ray could not reach both skirt and well "+str((n,i,e,a)))
                q=Vector((x,y,z))*.001+Vector(D).normalized()*(a*.001)
                at,_,_,dist=T.find_nearest(q,.0011)
                if at is None or not .233<1000.*dist<.260:
                    raise ValueError("Physical wall normal clearance wrong "+str((n,i,dist)))
                clear.append(1000.*dist)
            height=ray(P,(x,y,deck(y)+4),(0,0,-1),7.)
            if height is None or abs(height-(4.-2.58+TRAVEL*i))>.023:
                raise ValueError("Key stroke geometry wrong "+str((n,i,height)))
            btns.append(height)
        data.append(dict(pressed=bool(i),clearance_samples=len(clear),min_key_edge_gap_mm=min(clear),
                         max_key_edge_gap_mm=max(clear),key_surface_drop_mm=[min(btns),max(btns)]))
    report=dict(status="passed",format=mode,parts=len(E),independent_key_morphs=len(keys),
                housing_mm=[float(np.ptp(W[:,0])),float(np.ptp(W[:,1]))],
                designed_key_travel_mm=TRAVEL,battery_slot_depth_mm=center-neighbor,tests=data,
                scope="Visual geometric calculator, not electrical or arithmetic simulation.")
    with (out/("h413-audit-"+mode+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def note(out):
    N=RESOLUTION
    C=np.broadcast_to(np.array([.773,.735,.630],np.float32),(N,N,3)).copy()
    A=np.zeros((N,N),np.float32)
    for y,k in ((25,"79.00"),(14,"49.50"),(-5,"128.50")):textmark(A,k,5.,y,3.6)
    textmark(A,"+",-16.,14.,3.1)
    stroke_plane(A,(-22.,6.),(22.,6.),.50);paint(C,A,(.241,.250,.205))
    mat=textured(out,"Photo only paper arithmetic",C,.79)
    o=newmesh("Photo only home office notes",[
        plate(67.,82.,2.2,(0.,6.),lambda y:.09,.21,.045)],mat)
    o.rotation_euler.z=math.radians(-13.0);o.location.x=.082;o.location.y=-.020

def render(out,mode,view,w="1920",spp="64"):
    cfg={"hero":((-.182,-.219,.271),(0.,0.,.012),.215),
         "detail":((.062,-.054,.218),(.002,.031,.019),.134),
         "rear":((-.143,.225,.194),(0.,-.004,.012),.213),
         "use":((-.174,-.155,.301),(.025,-.007,.012),.258)}
    p,t,sz=cfg[view];file=out/(mode+"-"+view+"-"+w+".png")
    if file.exists():raise FileExistsError(file)
    sc=load(out,ID,mode)
    if view=="use":
        note(out)
        for o in sc.objects:
            if o.name.endswith("Key =") and o.data.shape_keys:
                o.data.shape_keys.key_blocks[KEY].value=1.
    if view=="rear":
        objects=[o for o in sc.objects if o.type=="MESH"]
        r=Matrix.Rotation(math.radians(170.),4,"X")
        z=min((r@o.matrix_world@v.co).z for o in objects for v in o.data.vertices)
        move=Matrix.Translation((0.,0.,.00012-z))@r
        for o in objects:o.matrix_world=move@o.matrix_world
    cam=studio(sc);cam.location=p;orient(cam,t);cam.data.type="ORTHO";cam.data.ortho_scale=sz;cam.data.clip_start=.001
    gray=bpy.data.materials.get("Temporary - matte gray")
    if gray:gray.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.268,.293,.269,1.)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4
    sc.cycles.samples=int(spp);sc.render.filepath=str(file);bpy.ops.render.render(write_still=True)

def main(r,action,*args):
    out=output(r)
    if action=="build" and not args:return build(out)
    if action=="audit" and len(args)==1 and args[0] in ("blend","glb"):return verify(out,args[0])
    if action=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(out,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use|rear [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
