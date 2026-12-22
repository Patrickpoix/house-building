"""H129 - "Sienna Track": countertop mandoline with captive hand guard.
Original blackened spruce decks, muted brick-red side chassis and sandstone
palm bridge. Scoped to one fixed nominal 2.9-mm straight vegetable slice.
References for straight slicing ramps and guarded food feed (no replica):
https://www.oxo.com/oxo-good-grips-hand-held-mandoline-slicer.html
https://shop.benriner.co.jp/view/item/000000000001
No food, room, package or brand is included in the models.
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail|use.
"""
import argparse
import json
import math
from pathlib import Path
import re
import struct
import sys
import tempfile

import bmesh
import bpy
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree

ASSET="H129"
S=.103
Z0=23.40
YC=47.35
CAR=57.0
TE=2.88
ROLES=("SideN","SideF","TrackN","TrackF","Nose","Heel","Feed","Landing","Blade",
       "Feet","SliderN","SliderF","Guard","Ram","Pad","Studs")
BODIES={"Feet":4,"Studs":7}
EULER={"Nose":0,"Guard":0,"Feet":8,"Studs":14}
# Profiles have yz coordinates at the local incline. Left/right parts are exact geometric mirrors.
SIDE=[(-7.92,-3.98),(-7.55,-5.42),(-6.61,-6.22),(4.17,-6.22),(5.60,-5.74),
      (6.53,-4.73),(6.95,-3.53),(7.11,.27),(6.82,1.71),(6.21,2.54),
      (5.12,3.08),(-5.12,3.08),(-6.69,2.74),(-7.78,1.47)]
RAIL=[(-1.61,3.08),(-1.61,6.94),(-1.84,7.15),(-2.97,7.15),(-3.40,7.43),(-3.53,7.83),
      (-3.53,9.13),(-3.31,9.54),(-2.96,9.74),(2.96,9.74),(3.31,9.54),(3.53,9.13),
      (3.53,7.83),(3.40,7.43),(2.97,7.15),(1.84,7.15),(1.61,6.94),(1.61,3.08)]
SHOE=[(-4.82,5.12),(-5.53,5.39),(-5.90,6.04),(-5.96,12.72),(-5.58,13.41),
      (-4.82,13.79),(-4.10,13.93),(4.10,13.93),(4.82,13.79),(5.58,13.41),
      (5.96,12.72),(5.90,6.04),(5.53,5.39),(4.82,5.12),(2.39,5.12),(2.13,5.34),
      (2.07,5.64),(2.07,6.51),(2.21,6.69),(3.27,6.73),(3.83,6.97),(4.03,7.31),
      (4.07,9.98),(3.85,10.35),(-3.85,10.35),(-4.07,9.98),(-4.03,7.31),
      (-3.83,6.97),(-3.27,6.73),(-2.21,6.69),(-2.07,6.51),(-2.07,5.64),
      (-2.13,5.34),(-2.39,5.12)]
# The upper shroud is raised over produce but drops to the guide shoes at its wing tips.
GUARD=[(6.23,28.44),(11.96,28.44),(17.79,28.44),(21.06,28.73),(27.38,29.04),
       (32.12,29.15),(35.63,29.43),(37.30,29.96),(37.93,30.95),(38.03,32.44),
       (37.67,33.18),(37.04,33.83),(35.78,34.47),(30.72,35.82),(23.42,36.77),
       (15.65,37.91),(10.20,38.63),(7.28,38.82),(6.56,38.66),(6.23,38.24)]
RAM=[(0.,10.43),(4.40,10.43),(5.63,10.43),(5.76,10.65),(5.78,10.94),(5.78,24.0),
     (5.78,35.12),(5.78,43.39),(5.86,44.12),(6.49,44.41),(9.30,44.58),(14.06,44.77),
     (17.90,45.49),(20.12,46.57),(21.40,47.88),(21.54,48.81),(20.81,50.03),
     (18.62,51.21),(15.43,52.54),(11.07,53.57),(0.,54.01)]
PAD=[(0.,8.70),(19.41,8.70),(21.28,8.70),(22.07,8.87),(22.72,9.24),(22.76,9.81),
     (22.24,10.22),(21.02,10.43),(0.,10.43)]
STUDS=((0.,0.),(-11.8,0.),(11.8,0.),(-6.05,-7.7),(6.05,-7.7),(-6.05,7.7),(6.05,7.7))
SLIDE=(-90.,89.)
FEET_X=(-114.0,113.6)
FEET_Y=(-YC,YC)

def check(ok,message):
    if not ok:
        raise RuntimeError(message)

def write_new(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(data)

def plain(name,rgb,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    sh=m.node_tree.nodes["Principled BSDF"]
    sh.inputs["Base Color"].default_value=(*rgb,1)
    sh.inputs["Roughness"].default_value=rough
    return m

def pbr(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=u[None,:],u[:,None]
    t=math.tau
    c=.53*np.cos(t*(3.5*x+4.2*y))+.27*np.sin(t*(8.2*x-7.3*y))+.12*np.cos(t*(22*x+13*y))
    grit=.46*np.sin(t*(191*x+227*y))+.31*np.cos(t*(361*x-145*y))+.15*np.sin(t*(454*x+277*y))
    clay=material(out,"H129 muted smoked paprika composite",np.array((.296,.109,.067),dtype=np.float32)*
                  (1+(.091*c+.063*grit)[...,None]),.482+.033*c+.049*grit,
                  .013*(.42*grit+.21*c),175.)
    clay.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.10
    deck=material(out,"H129 dark spruce-grey textured decks",np.array((.104,.153,.126),dtype=np.float32)*
                  (1+(.084*c+.063*grit)[...,None]),.519+.049*c+.036*grit,
                  .012*(.37*grit+.18*c),180.)
    steel=plain("H129 smoked stainless form polish",(.508,.495,.457),.354)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.79
    soft=plain("H129 cinnamon-coal nonslip elastomer",(.111,.072,.056),.60)
    guard=plain("H129 burnt umber palm grip",(.351,.175,.086),.446)
    guard.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.158
    return clay,deck,steel,soft,guard

def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

def sp(x,p):
    return math.copysign(abs(x)**p,x)

def z0(x):
    return Z0+S*x

def W(x,y,z):
    return (x,y,z0(x)+z)

def xc(y):
    return -5.25+.205*y

class Mesh:
    def __init__(self):
        self.v=[];self.f=[];self.flat=set()
    def loop(self,R):
        j=len(self.v)
        self.v.extend(R)
        return list(range(j,len(self.v)))
    def join(self,a,b,omit=()):
        n=max(len(a),len(b))
        for i in range(n):
            if i in omit:continue
            j=(i+1)%n
            if len(a)==1:f=(a[0],b[j],b[i])
            elif len(b)==1:f=(a[i],a[j],b[0])
            else:f=(a[i],a[j],b[j],b[i])
            self.f.append(f)
    def add(self,R,close=False):
        P=[self.loop(q) for q in R]
        for a,b in zip(P,P[1:]):self.join(a,b)
        if close:self.join(P[-1],P[0])
        else:
            for ring in (P[0][::-1],P[-1]):
                if len(ring)>1:self.flat.add(len(self.f));self.f.append(tuple(ring))
    def put(self,role,M):
        me=bpy.data.meshes.new(ASSET+" "+role)
        V=[tuple(t*.001 for t in p) for p in self.v]
        me.from_pydata(V,[],self.f)
        check(not me.validate(),role+" has bad indexing")
        me.update()
        me.materials.append(M)
        uv=me.uv_layers.new(name="Inclined molded chassis and sheared ramp charts")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for i in p.loop_indices:
                q=V[me.loops[i].vertex_index]
                x,y,z=q
                uv.data[i].uv=(.48+x/.307,.51+(y+.33*z)/.146)
        b=bmesh.new()
        try:
            b.from_mesh(me)
            bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
            b.to_mesh(me)
        finally:
            b.free()
        ob=bpy.data.objects.new(me.name,me)
        bpy.context.scene.collection.objects.link(ob)
        return ob



def capped(M,sections,axes):
    loops=[M.loop(P) for P in sections]
    for a,b in zip(loops,loops[1:]):
        M.join(a,b)
    for ring in (loops[0][::-1],loops[-1]):
        def p(v):
            return tuple(M.v[v][i] for i in axes)
        def turn(a,b,c):
            A,B,C=map(p,(a,b,c))
            return (B[0]-A[0])*(C[1]-A[1])-(B[1]-A[1])*(C[0]-A[0])
        area=sum(p(a)[0]*p(b)[1]-p(a)[1]*p(b)[0] for a,b in zip(ring,ring[1:]+ring[:1]))
        s=math.copysign(1,area)
        L=list(ring)
        while len(L)>3:
            for j,b in enumerate(L):
                a,c=L[j-1],L[(j+1)%len(L)]
                if s*turn(a,b,c)<=1.e-10:continue
                if any(all(s*turn(u,v,w)>=-1.e-10 for u,v in ((a,b),(b,c),(c,a)))
                       for w in L if w not in (a,b,c)):
                    continue
                M.flat.add(len(M.f)); M.f.append((a,b,c)); del L[j]
                break
            else:
                raise RuntimeError("Cannot triangulate a section cap")
        M.flat.add(len(M.f)); M.f.append(tuple(L))

def end_extrusion(name,profile,stations,sign,m):
    M=Mesh()
    seq=[]
    for x,A,B,d in stations:
        seq.append([W(x,sign*(YC+A*y),B*z+d) for y,z in profile])
    capped(M,seq,(1,2))
    return M.put(name,m)

def side(sign,m):
    stations=[(-133.,.71,.82,.11),(-132.72,.78,.88,.07),(-131.48,.90,.96,.05),
              (-129.28,.965,.98,0),(-124.,1.,1.,0),(-102.,1.,1.,0),(-62.,1.,1.,0),
              (-21.,1.,1.,0),(20.,1.,1.,0),(62.,1.,1.,0),(99.,1.,1.,0),(122.,1.,1.,0),
              (128.4,.969,.98,0),(131.66,.908,.97,.04),(133.58,.80,.91,.07),(134.12,.735,.85,.11)]
    return end_extrusion(("SideN" if sign<0 else "SideF")+" | molded chassis stretcher",SIDE,stations,sign,m)

def track(sign,m):
    stations=[(-116.82,.87,.95,.045),(-116.32,.96,.985,.022),(-115.56,1.,1.,0),
              (-93.,1.,1.,0),(-52.,1.,1.,0),(0.,1.,1.,0),(44.,1.,1.,0),
              (90.,1.,1.,0),(115.64,1.,1.,0),(116.37,.964,.985,.022),(116.89,.87,.95,.044)]
    return end_extrusion(("TrackN" if sign<0 else "TrackF")+" | continuous stainless T-rail",RAIL,stations,sign,m)

def slider(sign,m):
    stations=[(CAR-24.93,.942,1.,0),(CAR-24.63,.978,1.,0),(CAR-24.20,1.,1.,0),
              (CAR-19.85,1.,1.,0),(CAR-10.1,1.,1.,0),(CAR,1.,1.,0),(CAR+14.,1.,1.,0),
              (CAR+22.35,1.,1.,0),(CAR+23.58,1.,1.,0),(CAR+24.1,.977,1.,0),(CAR+24.46,.944,1.,0)]
    return end_extrusion(("SliderN" if sign<0 else "SliderF")+" | captive matching rail shoe",SHOE,stations,sign,m)

def broach(name,center,layers,m,close):
    M=Mesh(); seq=[]
    for A,B,z,d in layers:
        if A==0.0:seq.append([W(center+d,0,z)]);continue
        P=[]
        for j in range(152):
            t=math.tau*j/152
            x=center+d+A*sp(math.cos(t),.855)
            y=B*sp(math.sin(t),.746)
            z1=z
            if close:
                lift=2.55*sm((-110.-x)/31.)*(1.-.84*sm((abs(y)-28.)/15.))
                lift+=max(0.,.72-(z0(x)-6.22-5.07*.63+lift))
                z1=-6.22+(z+6.22)*.63+lift
            P.append(W(x,y,z1))
        seq.append(P)
    M.add(seq,close)
    return M.put(name,m)

def ends(clay):
    nose=[(14.0,23.0,-11.29,-8.9),(22.53,45.96,-11.29,0.),(24.07,49.96,-11.01,0.),
          (24.85,51.33,-10.58,0.),(25.10,52.36,-9.93,0.),(24.74,52.56,-8.77,0.),
          (24.16,52.52,-7.44,0.),(23.05,52.10,-6.54,0.),(21.87,51.78,-6.22,0.),
          (14.02,24.06,-6.22,-8.9),(13.46,23.71,-6.35,-8.9),
          (13.15,23.29,-6.64,-8.9),(13.09,23.12,-7.22,-8.9),
          (13.10,23.14,-10.6,-8.9),(13.41,23.21,-11.08,-8.9)]
    broach("Nose | genuine open carry loop",-126.1,nose,clay,True)
    heel=[(0.,0.,-9.36,0.),(9.75,47.60,-9.36,0.),(11.3,50.19,-9.02,0.),
          (12.11,51.52,-8.49,0.),(12.28,52.04,-7.73,0.),(11.91,52.01,-6.75,0.),
          (10.81,51.47,-6.22,0.),(0.,0.,-6.22,0.)]
    broach("Heel | rounded transverse tie",122.9,heel,clay,False)

def decks(feeding,m):
    k="Feed" if feeding else "Landing"
    Y=181
    seq=[]
    for j in range(Y):
        y=-39.92+79.84*j/(Y-1)
        border=max(0.,min(1.,(abs(y)-38.20)/1.72))**2
        ridge=.093*(.5+.5*math.cos(y*math.tau/5.75))**3*(1-.9*border)
        c=xc(y)
        if feeding:
            a,b=c+9.35+.52*border,116.23-.48*border
            z=ridge-.21*border
            path=[(a,z-.59),(a+.057,z-.39),(a+.19,z-.165),(a+.41,z-.046),
                  (a+.77,z),(a+2.25,z),(a+15.38,z),(b-14.7,z),(b-3.52,z),
                  (b-.54,z-.10),(b,z-.52),(b,z-3.48),(b-.86,z-4.14),
                  (a+1.02,z-4.14),(a+.24,z-3.95)]
        else:
            a,b=-117.23+.54*border,c-11.58-.39*border
            z=2.578+.046*ridge-.18*border
            path=[(a,z-.53),(a+.60,z-.14),(a+2.19,z),(a+12.38,z),
                  (b-12.0,z),(b-1.27,z),(b-.21,z-.06),(b,z-.41),
                  (b,z-3.75),(b-.42,z-4.25),(a+.94,z-4.25),(a+.21,z-3.93)]
        seq.append([W(x,y,z) for x,z in path])
    M=Mesh(); capped(M,seq,(0,2))
    return M.put(k+(" | subtly ribbed incoming ramp" if feeding else " | lower discharge support rail"),m)

def blade(m):
    path=[(.068,2.874),(.024,2.819),(-.18,2.765),(-2.04,2.65),(-5.44,2.58),
          (-13.4,2.54),(-15.09,2.55),(-15.61,2.64),(-15.79,2.80),(-15.61,2.96),
          (-15.11,3.10),(-12.03,3.16),(-7.23,3.167),(-3.03,3.05),(-.84,2.95)]
    seq=[]
    for i in range(173):
        y=-39.31+78.62*i/172
        a=xc(y)
        seq.append([W(a+x,y,z) for x,z in path])
    M=Mesh(); capped(M,seq,(0,2))
    return M.put("Blade | diagonal straight stainless vegetable cutting edge",m)

def feet(m):
    M=Mesh()
    R=[(0,0,0),(8.11,5.17,0),(8.61,5.51,.039),(8.89,5.65,.096),
       (8.81,5.49,.215),(8.61,5.24,.337),(8.44,4.90,.565),
       (8.24,4.78,.798),(8.11,4.70,.925),(8.03,4.65,1.),(0,0,1.)]
    for X in FEET_X:
        for Y in FEET_Y:
            seq=[]
            for a,b,h in R:
                if a==0.0:seq.append([(X,Y,(z0(X)-6.22)*h)]);continue
                pts=[]
                for j in range(96):
                    t=math.tau*j/96
                    x=X+a*sp(math.cos(t),.78)
                    y=Y+b*sp(math.sin(t),.88)
                    pts.append((x,y,(z0(x)-6.22)*h))
                seq.append(pts)
            M.add(seq)
    return M.put("Feet | four countertop-wide no-slip soles",m)

def sm(x):
    a=max(0.,min(1.,x))
    return a*a*(3.-2.*a)

def palm(m):
    M=Mesh(); P=[]
    for r,z in GUARD:
        seq=[]
        for j in range(192):
            t=j*math.tau/192
            u,v=polar(r,t)
            y=v*(1.+.434*sm((r-7.28)/12.))
            drop=15.30*sm((abs(y)-18.3)/22.7)
            seq.append(W(CAR+u,y,z-drop))
        P.append(seq)
    M.add(P,True)
    return M.put("Guard | high bridge around open thumb-ram bearing",m)

def around(profile,name,m,kind):
    M=Mesh(); P=[]
    for r,z in profile:
        if r==0: P.append([W(CAR,0,z)]);continue
        arr=[]
        for j in range(144):
            a=j*math.tau/144
            i=r*(1+.049*math.cos(3*a+.32)) if kind=="ram" and r>9.3 else r
            x,y=polar(i,a)
            arr.append(W(CAR+x,y*(.92 if kind=="pad" else 1.0),z))
        P.append(arr)
    M.add(P)
    return M.put(name,m)

def studs(m):
    M=Mesh()
    specs=[(0,8.70),(1.72,8.70),(1.84,8.55),(1.83,8.32),
           (1.64,7.68),(1.04,6.65),(.45,6.06),(.26,5.92),(0.,5.92)]
    for x0,y0 in STUDS:
        P=[]
        for r,z in specs:
            if r==0: P.append([W(CAR+x0,y0,z)]);continue
            P.append([W(CAR+x0+r*math.cos(a),y0+r*math.sin(a),z)
                      for a in (math.tau*j/48 for j in range(48))])
        M.add(P)
    return M.put("Studs | seven low holding nibs below hand shield",m)

def product(root,out):
    clay,deck,steel,soft,grip=pbr(root,out)
    for sign in (-1,1):
        side(sign,clay)
        track(sign,steel)
        slider(sign,deck)
    ends(clay)
    decks(True,deck)
    decks(False,deck)
    blade(steel)
    feet(soft)
    palm(clay)
    around(RAM,"Ram | large warm palm button with continuous pin",grip,"ram")
    around(PAD,"Pad | low rubber clad vegetable carrier",soft,"pad")
    studs(steel)

def path(root,rev):
    check(re.fullmatch(r"r[0-9]{2,}",rev),"Expected revision rNN")
    check((root/"DOT_TASK.md").is_file() and (root/"assets"/"README.md").is_file(),
          "Use original Blender project, not text-only copy")
    return root/"assets"/"Studio"/ASSET/rev

def build(root,out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    out.parent.mkdir(parents=True,exist_ok=True)
    ignore=out.parent/".gitignore"
    if not ignore.exists():
        write_new(ignore,"*\n")
    check(ignore.read_text(encoding="utf8").strip()=="*","Local-only ignore contract")
    out.mkdir(exist_ok=False)
    product(root,out)
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
          relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
          export_extras=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H129 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K chassis and deck maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==5 and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if any(k in m["name"] for k in ("paprika composite","spruce-grey textured"))]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked chassis and deck PBR")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only sixteen intended product meshes")
    return sc

def surface(ob):
    bm=bmesh.new()
    try:
        bm.from_mesh(ob.data)
        bm.transform(ob.matrix_world)
        raw=sum(not e.is_manifold for e in bm.edges)
        if raw:
            bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-8)
        bm.normal_update()
        check(all(e.is_manifold for e in bm.edges),ob.name+" must be manifold")
        check(all(f.calc_area()>1.e-13 for f in bm.faces),ob.name+" degeneracy")
        check(bm.calc_volume(signed=True)>0 and bool(ob.data.uv_layers),ob.name+" positive closed UV solid")
        unseen=set(bm.verts)
        chunks=[]
        while unseen:
            seed=unseen.pop()
            todo=[seed]
            size=0
            while todo:
                v=todo.pop()
                size+=1
                for e in v.link_edges:
                    w=e.other_vert(v)
                    if w in unseen:
                        unseen.remove(w)
                        todo.append(w)
            chunks.append(size)
        coords=[v.co for v in bm.verts]
        stats=dict(faces=len(bm.faces),uv_seam_edges_before_weld=raw,bodies=len(chunks),
                   volume_cm3=round(1.e6*bm.calc_volume(signed=True),4),euler=len(bm.verts)-len(bm.edges)+len(bm.faces),
                   lo_mm=[1000*min(v[i] for v in coords) for i in range(3)],
                   hi_mm=[1000*max(v[i] for v in coords) for i in range(3)],
                   plane_lo_mm=min(1000*v.z-z0(1000*v.x) for v in coords),
                   plane_hi_mm=max(1000*v.z-z0(1000*v.x) for v in coords))
        return BVHTree.FromBMesh(bm),stats
    finally:
        bm.free()

def part(sc,role):
    hits=[ob for ob in sc.objects if ob.name.startswith(ASSET+" "+role+" |")]
    check(len(hits)==1,"Missing or repeated component "+role)
    return hits[0]

def hit(tree,x,y,z,a):
    _,_,_,d=tree.ray_cast(Vector((.001*x,.001*y,.001*z)),Vector(a),1.)
    check(d is not None,f"Ray missed {x:.2f},{y:.2f},{z:.2f}, direction={a}")
    return 1000*d

def clear(tree,q,v,L):
    _,_,_,d=tree.ray_cast(Vector([w*.001 for w in q]),Vector(v),L*.001)
    return d is None

def by_plane(T,x,y,h,sense):
    return h+sense*hit(T,x,y,z0(x)+h,(0,0,sense))

def radial_planar(T,x,y,h,u,v):
    L=math.sqrt(1+(S*u)**2)
    return hit(T,x,y,z0(x)+h,(u/L,v/L,S*u/L))/L

def fit(sc):
    P={k:surface(part(sc,k)) for k in ROLES}
    T={k:p[0] for k,p in P.items()}
    V={k:p[1] for k,p in P.items()}
    lo=[min(p["lo_mm"][i] for p in V.values()) for i in range(3)]
    hi=[max(p["hi_mm"][i] for p in V.values()) for i in range(3)]
    dims=[hi[i]-lo[i] for i in range(3)]
    check(284.<dims[0]<290. and 108.1<dims[1]<110.65 and 82.9<dims[2]<84.4,
          f"Countertop slicer bounds {dims}")
    check(abs(lo[2])<.016 and all(V[k]["bodies"]==BODIES.get(k,1) and V[k]["euler"]==EULER.get(k,2)
          for k in ROLES),"Closed modeled components, captive-bearing cavity and real carry hole")
    ground=[]
    shoe_set=[]
    seat_set=[]
    top_clear=[]
    side_clear=[]
    trap_clear=[]
    rail_seats=[]
    guide_captures=0
    for sel,sign in (("N",-1),("F",1)):
        Y=sign*YC
        Side,Track,Shoe=[T[k+sel] for k in ("Side","Track","Slider")]
        for X in FEET_X:
            for d,e in ((0.,0.),(-2.4,1.9),(2.41,-1.88)):
                x,y=X+d,Y+e
                ground.append(-.8+hit(T["Feet"],x,y,-.8,(0,0,1)))
                z_foot=z0(x)+by_plane(T["Feet"],x,y,-5.60,-1)
                z_chassis=z0(x)+by_plane(Side,x,y,-6.41,1)
                seat_set.append(z_chassis-z_foot)
        for x in (-111.,-66.,-28.,.2,46.,85.8,110.):
            A=by_plane(Side,x,Y,3.68,-1)
            B=by_plane(Track,x,Y,2.66,1)
            rail_seats.append(B-A)
        for offset in (-23.91,-18.5,-9.4,0.,11.34,19.8,23.92):
            X=CAR+offset
            for d in (-1.,1.):
                shoe_headroom=by_plane(Shoe,X,Y,9.94,1)-by_plane(Track,X,Y,8.58,1)
                top_clear.append(shoe_headroom)
                blade_edge_height=8.52
                rail_width=hit(Track,X,Y,z0(X)+blade_edge_height,(0,d,0))
                shoe_width=hit(Shoe,X,Y,z0(X)+blade_edge_height,(0,d,0))
                side_clear.append(shoe_width-rail_width)
                yy=Y+d*2.68
                under_rail=by_plane(Track,X,yy,6.93,1)
                under_hook=by_plane(Shoe,X,yy,6.93,-1)
                trap_clear.append(under_rail-under_hook)
                hook_r=hit(Shoe,X,Y,z0(X)+5.81,(0,d,0))
                check(hook_r<rail_width-1.16,"The inward shoe lip cannot lift through the steel flange")
                guide_captures+=1
        for d in (-2.5,0.,2.5):
            x=CAR+d
            shoe=by_plane(Shoe,x,Y,14.22,-1)
            bridge=by_plane(T["Guard"],x,Y,13.50,1)
            shoe_set.append(bridge-shoe)
    check(max(map(abs,ground))<.021 and max(map(abs,seat_set+rail_seats))<.027,
          "Feet are coplanar and actually meet the side chassis; both steel tracks are seated")
    check(max(map(abs,shoe_set))<.113,f"Palm bridge and both guided feet physically seat {shoe_set}")
    check(.47<min(top_clear)<.64 and max(top_clear)<.74 and .38<min(side_clear) and max(side_clear)<.63 and
          .35<min(trap_clear) and max(trap_clear)<.55,
          f"Captured guides have sliding, side and return gaps {min(top_clear),min(side_clear),min(trap_clear),max(trap_clear)}")
    # The rails have a fixed section. Sample the full planned translation bounds with both end shoes.
    translations=0
    for CENTER in (SLIDE[0],SLIDE[0]+.19*(SLIDE[1]-SLIDE[0]),-8,30,57,SLIDE[1]):
        for sel,sign in (("N",-1),("F",1)):
            Track=T["Track"+sel];Y=sign*YC
            for u in (-24.8,.2,24.32):
                X=CENTER+u
                r=hit(Track,X,Y,z0(X)+8.52,(0,1,0))
                check(3.47<r<3.61,"Track flange remains full-width across the carriage travel")
                translations+=1
    vent_rays=0
    for x in (-141.,-138.2,-135.0,-131.2,-128.3):
        for y in (-15.,-8.5,0.,8.5,15.):
            check(clear(T["Nose"],(x,y,z0(x)-12.0),(0,0,1),8.0),"Handle loop is a through-opening")
            vent_rays+=1
    slice_height=[]
    land_contact=[]
    discharge_rays=0
    for y in (-35.4,-30.7,-27.9,-19.3,-15.8,-9.11,-4.2,0.,6.6,11.5,17.2,23.1,27.9,32.2,35.4):
        a=xc(y)
        approach=by_plane(T["Feed"],a+19.11,y,4.42,-1)
        metal=by_plane(T["Blade"],a-.025,y,4.42,-1)
        slice_height.append(metal-approach)
        landing=by_plane(T["Landing"],a-13.9,y,4.42,-1)
        blade_foot=by_plane(T["Blade"],a-13.9,y,2.13,1)
        land_contact.append(blade_foot-landing)
        for u in (1.4,3.13,5.31,7.22,8.46):
            x=a+u
            q=(x,y,z0(x)-7.1)
            check(all(clear(T[k],q,(0,0,1),12.) for k in ("Feed","Blade","Landing","SideN","SideF")),
                  "A true open drop slot beyond cutting edge")
            discharge_rays+=1
    check(2.75<min(slice_height) and max(slice_height)<2.93,
          f"Actual fixed slice rise {min(slice_height),max(slice_height)}")
    check(-.085<min(land_contact) and max(land_contact)<.034,"Steel rear seats on the discharge land")
    shaft=[]
    ram_seat=[]
    for t in ((i+.29)*math.tau/32 for i in range(32)):
        u,v=polar(1.,t)
        for z in (29.52,31.5,34.1,36.5,37.9):
            slot=radial_planar(T["Guard"],CAR,0,z,u,v)
            rod=radial_planar(T["Ram"],CAR,0,z,u,v)
            shaft.append(slot-rod)
        x,y=polar(2.39,t)
        x+=CAR
        top=by_plane(T["Pad"],x,y,10.91,-1)
        bottom=by_plane(T["Ram"],x,y,10.12,1)
        ram_seat.append(bottom-top)
    check(.408<min(shaft)<.49 and max(shaft)<.60 and max(map(abs,ram_seat))<.019,
          "Round shaft really slides in the shroud; underside pressure pad is seated")
    min_tip=V["Studs"]["plane_lo_mm"]
    high_edge=V["Blade"]["plane_hi_mm"]
    check(2.72<min_tip-high_edge<2.80 and V["Pad"]["plane_lo_mm"]-high_edge>5.45,
          "Nominal lower guard position remains above the actual blade")
    return dict(dimensions_mm=[round(v,4) for v in dims],mesh_parts=V,
                inspection=dict(rail_yz_fits_checked=guide_captures,full_rail_translation_samples=translations,
                                nominal_available_carriage_travel_mm=SLIDE[1]-SLIDE[0],
                                rail_side_clearance_mm=[round(min(side_clear),4),round(max(side_clear),4)],
                                rail_head_clearance_mm=[round(min(top_clear),4),round(max(top_clear),4)],
                                rail_lower_hook_clearance_mm=[round(min(trap_clear),4),round(max(trap_clear),4)],
                                clear_food_outlet_rays=discharge_rays,handle_loop_open_rays=vent_rays,
                                local_blade_rise_mm=[round(min(slice_height),4),round(max(slice_height),4)],
                                plunger_guard_radial_mm=[round(min(shaft),4),round(max(shaft),4)],
                                guard_lowest_nib_clearance_over_blade_mm=round(min_tip-high_edge,4)),
                limitations="One fixed-thickness geometry and a captured-slide fit study only; not a safety or cutting-performance certification.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h129-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H129 QA",json.dumps(q),flush=True)
    return sc,q

def fruit_material(name,deep,light):
    m=plain(name,deep,.395)
    nt=m.node_tree; sh=nt.nodes["Principled BSDF"]
    sh.inputs["Coat Weight"].default_value=.145
    sh.inputs["Coat Roughness"].default_value=.337
    sh.inputs["Subsurface Weight"].default_value=.133
    sh.inputs["Subsurface Scale"].default_value=.0022
    sh.inputs["Subsurface Radius"].default_value=(1.,.61,.35)
    t=nt.nodes.new("ShaderNodeTexNoise")
    t.inputs["Scale"].default_value=8.3
    t.inputs["Detail"].default_value=3.4
    t.inputs["Roughness"].default_value=.71
    f=nt.nodes.new("ShaderNodeValToRGB")
    f.color_ramp.elements[0].position=.13
    f.color_ramp.elements[0].color=(*deep,1)
    f.color_ramp.elements[1].position=.88
    f.color_ramp.elements[1].color=(*light,1)
    nt.links.new(t.outputs["Fac"],f.inputs["Fac"])
    nt.links.new(f.outputs["Color"],sh.inputs["Base Color"])
    s=nt.nodes.new("ShaderNodeTexNoise")
    s.inputs["Scale"].default_value=83.
    s.inputs["Detail"].default_value=2.5
    b=nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value=.16
    b.inputs["Distance"].default_value=.00062
    nt.links.new(s.outputs["Fac"],b.inputs["Height"])
    nt.links.new(b.outputs["Normal"],sh.inputs["Normal"])
    return m

def fruit_ball(cx,cy,R,m,phase):
    seq=[[(cx,cy,.025)]]
    for j in range(1,53):
        a=-math.pi*.5+math.pi*j/53
        A=math.cos(a)
        ring=[]
        for i in range(92):
            t=i*math.tau/92
            F=1+.019*A*math.cos(3*t-.8*a+phase)+.011*math.sin(11*t+3*a)*A
            x,y=polar(R*A*F,t)
            z=.025+R*(1+math.sin(a))+.028*R*A*math.sin(3*t+.4*phase+a)*math.sin(a)
            ring.append((cx+x,cy+y,z))
        seq.append(ring)
    seq.append([(cx,cy,.025+2*R)])
    M=Mesh(); M.add(seq)
    M.put("Temporary fruit ball witness",m)

def witnesses():
    orange=fruit_material("Temporary juicy cantaloupe",(.424,.116,.024),(.821,.348,.074))
    green=fruit_material("Temporary pale honeydew",(.376,.436,.123),(.666,.715,.299))
    fruit_ball(-64.,-34.5,14.56,orange,.45)
    fruit_ball(-32.,-36.1,10.64,green,1.83)


def produce_mat(name,a,b,scale,rough):
    m=plain(name,a,rough)
    nt=m.node_tree; sh=nt.nodes["Principled BSDF"]
    sh.inputs["Coat Weight"].default_value=.13
    sh.inputs["Subsurface Weight"].default_value=.115
    sh.inputs["Subsurface Scale"].default_value=.0019
    sh.inputs["Subsurface Radius"].default_value=(1.,.54,.42)
    n=nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value=scale
    n.inputs["Detail"].default_value=3.8
    n.inputs["Roughness"].default_value=.66
    r=nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position=.16
    r.color_ramp.elements[0].color=(*a,1)
    r.color_ramp.elements[1].position=.86
    r.color_ramp.elements[1].color=(*b,1)
    nt.links.new(n.outputs["Fac"],r.inputs["Fac"])
    nt.links.new(r.outputs["Color"],sh.inputs["Base Color"])
    return m

def produce_body(X,Y,R,profile,name,peel,flesh,tilt=.0,floor_z=0.):
    M=Mesh(); seq=[]
    for r,z in profile:
        if r==0:
            seq.append([W(X,Y,z) if tilt else (X,Y,z+floor_z)])
            continue
        P=[]
        for i in range(120):
            a=math.tau*i/120
            d=r*R*(1+.035*math.cos(3*a+.54)+.017*math.sin(7*a+.17))
            x,y=polar(d,a)
            P.append(W(X+x,Y+y,z) if tilt else (X+x,Y+y,z+floor_z+.005*x-.004*y))
        seq.append(P)
    M.add(seq)
    ob=M.put(name,peel)
    ob.data.materials.append(flesh)
    lb,hb=min(q[1] for q in profile),max(q[1] for q in profile)
    for f in ob.data.polygons:
        v=[ob.data.vertices[i].co for i in f.vertices]
        h=[(1000*q.z-z0(1000*q.x)) if tilt else 1000*(q.z-.005*q.x+.004*q.y)+.005*X-.004*Y-floor_z for q in v]
        if min(h)>hb-.17 or max(h)<lb+.13:
            f.material_index=1

def witness_cutting(sc):
    # Temporary loading pose stays on both captured rails; no witness enters exports.
    dx=-27.90
    for k in ("SliderN","SliderF","Guard","Ram","Pad","Studs"):
        o=part(sc,k)
        o.location=(dx*.001,0,(S*dx+(15.0 if k in ("Ram","Pad","Studs") else 0.0))*.001)
    peel=produce_mat("Temporary rosy radish skin",(.247,.021,.041),(.459,.085,.096),14.2,.415)
    flesh=produce_mat("Temporary radish white-pink face",(.627,.409,.365),(.843,.661,.594),18.2,.475)
    # Cut squat half-bulb rather than an impossibly tall uncut vegetable under the shield.
    profile=[(0,.06),(.78,.06),(.93,.29),(.989,.93),(1.,2.5),(1.,5.9),
             (.975,10.0),(.91,14.0),(.80,18.1),(.67,21.4),(.53,23.30),(.39,23.68),(0,23.68)]
    produce_body(CAR+dx,0,22.7,profile,"Temporary radish held under shield",peel,flesh,tilt=1.)
    for x,y,r,d in ((-111.,-80.,19.8,.159),(-66.,-80.,20.8,.164),(-88.,-115.,16.55,.133)):
        p=[(0,0),(.89,0),(.98,.23),(1.,.55),(1.,2.28),(.98,2.57),(.89,2.77),(0,2.77)]
        produce_body(x,y,r,p,"Temporary even radish slice",peel,flesh,floor_z=d)


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view=="use":
        witness_cutting(scene)

    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00007))
    bpy.context.object.data.materials.append(plain("Temporary warm ochre-grey studio paper",(.124,.115,.103),.86))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.179,-.214,.273),35,.277,.176,(1,.946,.861)),
        ((.147,.182,.218),22,.232,.123,(.912,.956,1)),
        ((.130,-.214,.112),7.2,.157,.103,(1,.951,.884))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((-.002,0,.044))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((-.007,-.004,.039),(-.126,-.285,.226),.355),
        "detail": ((.016,-.016,.037),(-.070,-.178,.181),.182),
        "use": ((-.024,-.033,.037),(-.123,-.236,.166),.332),
    }
    focus,delta,scale=shot_specs[view]
    aim,pos=Vector(focus),Vector(delta)
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.002
    orient=(aim-camera.location).to_track_quat("-Z","Y")
    if view=="hero":
        orient=orient @ Quaternion((0,0,1),math.radians(12.5))
    camera.rotation_euler=orient.to_euler()
    scene.camera=camera
    scene.render.engine="CYCLES"
    if dev=="OPTIX":
        prefs=bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type="OPTIX"
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use=d.type=="OPTIX" and "RTX" in d.name
        check(any(d.use for d in prefs.devices),"No OptiX RTX device")
        scene.cycles.device="GPU"
    else:
        scene.cycles.device="CPU"
    scene.cycles.samples=samples
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.011
    scene.cycles.max_bounces=7
    scene.render.resolution_x=size
    scene.render.resolution_y=round(size*.75)
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium Low Contrast"
    scene.view_settings.exposure=-1.36
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h129-render-",dir=out) as tmpdir:
        tmp=Path(tmpdir)/"render.png"
        scene.render.filepath=str(tmp)
        bpy.ops.render.render(write_still=True)
        with tmp.open("rb") as f:
            f.seek(-12,2)
            check(f.read()==bytes.fromhex("0000000049454E44AE426082"),"Incomplete PNG")
        check(not dest.exists(),f"Refusing overwrite: {dest}")
        if sys.platform=="win32":
            tmp.rename(dest)
        else:
            import os
            os.link(tmp,dest)
    print("H129 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use"),nargs="?",default="hero")
    p.add_argument("--root",type=Path,default=Path.cwd())
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    p.add_argument("--size",type=int,default=1600)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    check(320<=a.size<=4096 and 1<=a.samples<=512,"Render arguments out of bounds")
    root=a.root.resolve()
    out=path(root,a.revision)
    if a.action=="build":
        build(root,out)
    elif a.action=="audit":
        audit(out,a.mode)
    else:
        render(out,a.mode,a.view,a.device,a.size,a.samples)


if __name__=="__main__":
    main()

# END H129 RECIPE

# END H129 RECIPE

# END H129 RECIPE
