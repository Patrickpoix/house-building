"""H127 - "Fennel Twist": palm-held open-bottom vegetable spiralizer.
Original roasted-oat case, dark moss cutting cassette, radial julienne steel
comb, centered open coring collar and separate counter-stowed palm guard.
Manufacturers used only to understand twist feed, open mouth and safe-holder layout:
https://www.oxo.com/hand-held-spiralizer.html
https://www.gefu.com/en/Spiral-slicer-SPIRELLI-2.0/13780
No branding, external textures or food in the product exports.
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
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ASSET="H127"
N=240
C=(84.,-4.,20.24)
ROLES=("Shell","Deck","Crown","Knife","Comb","Guard","Studs")
BODIES=(1,1,1,1,1,1,8)
EULER=(0,-2,0,2,2,2,16)
RAD=(6.95,7.16,7.56,8.50,9.35,11.0,14.0,18.0,22.0,27.0,30.0,32.7,33.65,34.55,35.16,35.43,36.41,37.10,37.21)
J0,J1=3,13
I0,I1=110,130
TEETH=(11.45,15.55,19.65,23.75,27.85,31.95)
SHELL=[(38.30,0),(40.4,0),(41.8,.25),(43.3,1.03),(43.5,2.30),(43.9,7.40),
       (44.20,12.4),(44.55,19.),(44.10,25.5),(43.96,31.),(44.68,36.),
       (44.95,41.60),(44.57,43.8),(43.93,45.22),(43.11,45.86),(42.40,45.98),
       (38.48,45.98),(37.75,45.83),(37.26,45.47),(37.07,44.80),(37.07,40.0),
       (37.22,36.),(37.44,31.),(37.57,26.),(37.62,23.0),(37.64,20.05),
       (37.63,18.15),(37.55,17.99),(33.65,17.99),(33.24,17.88),(33.24,16.91),
       (33.85,16.20),(37.58,14.51),(38.06,12.50),(38.38,8.90),(38.45,3.35),
       (38.39,.47)]
CORE=[(6.12,19.43),(6.74,19.43),(6.82,19.70),(6.82,22.40),(6.85,22.68),
      (7.96,22.70),(8.22,22.96),(8.27,23.34),(8.27,26.74),(8.08,27.65),
      (7.72,28.34),(7.36,28.64),(6.91,28.72),(6.33,28.53),(6.12,28.22)]
GUARD=[(0,0),(30.70,0),(31.80,.32),(32.55,.96),(32.68,1.57),(32.70,5.90),
       (32.68,9.70),(33.12,10.14),(36.20,10.30),(40.57,10.30),(41.08,10.66),
       (41.30,11.40),(40.94,12.08),(39.84,12.88),(37.25,13.32),(33.81,13.63),
       (31.36,13.94),(29.24,14.71),(27.47,16.70),(26.90,18.61),(26.46,19.62),
       (25.87,20.11),(25.33,20.24),(0,20.24)]
KNIFE_R=(8.35,8.66,9.16,9.62,10.50,12.,14.,16.,18.,20.,22.,24.,26.,28.,
         30.,31.8,33.15,33.96,34.54,34.93,35.19)
SKIN_P=[(22.,26.75),(24.6,27.38),(25.41,28.82),(26.07,32.43),(26.85,38.35),
        (27.22,44.86),(27.40,51.62),(27.23,58.21),(26.52,63.38),(25.31,65.61),(24.95,66.10)]

def smooth(x):
    u=max(0.,min(1.,x))
    return u*u*(3-2*u)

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
    v=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=v[None,:],v[:,None]
    t=math.tau
    cloud=.48*np.cos(t*(2.43*x+3.71*y))+.27*np.sin(t*(4.93*x-7.1*y))+.14*np.cos(t*(13.37*x+18.21*y))
    grains=.45*np.sin(t*(196*x+273*y))+.28*np.cos(t*(302*x-218*y))+.17*np.sin(t*(455*x+337*y))
    dots=(.5+.5*np.sin(t*(126*x+113*y))*.86*np.sin(t*(198*x-151*y)))**11
    shell=material(out,"H127 warm roasted-oat flake composite",np.array((.492,.333,.195),dtype=np.float32)*
                   (1+(.083*cloud+.038*grains-.241*dots)[...,None]),.468+.043*cloud+.049*grains+.018*dots,
                   .018*(.32*grains-.58*dots),98.)
    shell.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.14
    steel=plain("H127 warm fine-polished stainless",(.60,.562,.482),.337)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.82
    moss=material(out,"H127 satin deep olive-grey moulding",np.array((.118,.159,.092),dtype=np.float32)*
                  (1+(.098*cloud+.062*grains)[...,None]),.485+.061*grains,
                  .014*(.39*grains+.25*cloud),90.)
    moss.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.095
    return shell,steel,moss

def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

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
        uv=me.uv_layers.new(name="Axis-aligned formed and polished surface chart")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for i in p.loop_indices:
                q=V[me.loops[i].vertex_index]
                x,y,z=q
                if role.startswith(("Guard","Studs")):
                    uv.data[i].uv=(.5+(x-.001*C[0])/.102,.5+(y-.001*C[1])/.102)
                else:
                    uv.data[i].uv=(.5+x/.111,.5+(y+.33*z)/.111)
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



def stowed(x,y,z):
    return (C[0]+x,C[1]-y,C[2]-z)

def shape_shell(r,z,t):
    if r<40.:
        return 0.0
    A=smooth((z-3.3)/6.1)*smooth((43.-z)/7.6)
    return A*(.68*math.cos(3*t+.25)+.29*math.cos(24*t+.15)+.16*math.sin(12*t-.2))

def shape_guard(r,z,t):
    a=smooth((z-10.18)/3.2)*smooth((19.80-z)/3.3)
    return a*(.34*math.sin(3*t-.2)+.26*math.cos(27*t+.35))

def lathe(role,profile,m,close=False,delta=None,transform=None):
    S=Mesh()
    seq=[]
    for r,z in profile:
        if r==0:
            P=[(0.,0.,z)]
        else:
            P=[]
            for i in range(N):
                t=i*math.tau/N
                q=r+(delta(r,z,t) if delta else 0.)
                x,y=polar(q,t)
                P.append((x,y,z))
        seq.append([transform(*q) for q in P] if transform else P)
    S.add(seq,close)
    return S.put(role,m)

def wave(r):
    return smooth((r-7.0)/4.1)*smooth((37.21-r)/5.8)

def upper(r,t):
    return 22.70+wave(r)*(.85*math.sin(t)+.42*math.sin(2*t)+.13*math.cos(3*t))

def lower(r,t):
    return 17.99+1.45*smooth((35.43-r)/1.7)+.17*wave(r)*math.sin(t)*smooth((35.43-r)/.75)

def deck(m):
    M=Mesh()
    layer=[]
    for high in (False,True):
        rings=[]
        for j,r in enumerate(RAD):
            P=[]
            for i in range(N):
                t=(i-N/2)*math.tau/N
                dr=dt=0.0
                if i in (I0,I0+1,I1-1,I1):
                    k=1 if i<I0+2 else -1
                    if j in (J0,J1):
                        dt=k*(.060 if i in (I0,I1) else .011)
                        dr=(.48 if j==J0 else -.54) if i in (I0,I1) else 0.
                    elif j in (J0+1,J1-1):
                        dt=k*.017 if i in (I0,I1) else 0.
                rr,tt=r+dr,t+dt
                x,y=polar(rr,tt)
                P.append((x,y,upper(rr,tt) if high else lower(rr,tt)))
            rings.append(M.loop(P))
        start=len(M.f)
        for j in range(len(rings)-1):
            M.join(rings[j],rings[j+1],range(I0,I1) if J0<=j<J1 else ())
        if high:
            M.f[start:]=[tuple(reversed(f)) for f in M.f[start:]]
        layer.append(rings)
    A,B=layer
    M.join(B[0],A[0])
    M.join(A[-1],B[-1])
    rim=[(J0,i) for i in range(I0,I1+1)]+[(j,I1) for j in range(J0+1,J1+1)]+[
         (J1,i) for i in range(I1-1,I0-1,-1)]+[(j,I0) for j in range(J1-1,J0,-1)]
    for (j,i),(k,l) in zip(rim,rim[1:]+rim[:1]):
        M.f.append((A[j][i],A[k][l],B[k][l],B[j][i]))
    keep=sorted({i for face in M.f for i in face})
    remap={q:i for i,q in enumerate(keep)}
    M.v=[M.v[i] for i in keep]
    M.f=[tuple(remap[j] for j in face) for face in M.f]
    # Interior disks use opposite winding; Blender also recalculates orientation.
    return M.put("Deck | two distinct paths through cambered cassette",m)

def stitch_section_caps(M,seq):
    rings=[M.loop(P) for P in seq]
    for a,b in zip(rings,rings[1:]):
        M.join(a,b)
    for ring in (rings[0][::-1],rings[-1]):
        def uv(i):
            x,y,z=M.v[i]
            return math.atan2(y,x),z
        def turn(a,b,c):
            A,B,C=map(uv,(a,b,c))
            return (B[0]-A[0])*(C[1]-A[1])-(B[1]-A[1])*(C[0]-A[0])
        signed=sum(uv(a)[0]*uv(b)[1]-uv(a)[1]*uv(b)[0] for a,b in zip(ring,ring[1:]+ring[:1]))
        sign=math.copysign(1,signed)
        p=list(ring)
        while len(p)>3:
            for j,b in enumerate(p):
                a,c=p[j-1],p[(j+1)%len(p)]
                if sign*turn(a,b,c)<=1.e-11:
                    continue
                if any(all(sign*turn(u,v,w)>=-1.e-11 for u,v in ((a,b),(b,c),(c,a)))
                       for w in p if w not in (a,b,c)):
                    continue
                M.flat.add(len(M.f))
                M.f.append((a,b,c))
                del p[j]
                break
            else:
                raise RuntimeError("Cannot triangulate folded stainless end")
        M.flat.add(len(M.f))
        M.f.append(tuple(p))

def knife(m):
    seq=[]
    for r in KNIFE_R:
        h=upper(r,.33)
        L=.61+.39*smooth((r-8.35)/1.45)*smooth((35.2-r)/1.70)
        sect=[(.061,h+1.48*L),(.070,h+1.60*L),(.106,h+1.69*L),(.185,h+1.60*L),
              (.286,h+1.40*L),(.346,h+1.03*L),(.367,h+.79*L),(.366,h+.04),
              (.349,h-.133),(.309,h-.102),(.267,h+.12),(.135,h+.82*L),
              (.085,h+1.31*L)]
        p=[(*polar(r,a),z) for a,z in sect]
        seq.append(p)
    M=Mesh()
    stitch_section_caps(M,seq)
    return M.put("Knife | radial continuous bevel above discharge slot",m)

def comb(m):
    M=Mesh()
    radii=sorted({10.19,10.42,10.69,32.81,33.15,33.41}|
                 {c+d for c in TEETH for d in (-.85,-.62,-.47,-.32,-.18,-.08,0.,.08,.18,.34,.48,.66,.85)}|
                 {(a+b)*.5 for a,b in zip(TEETH,TEETH[1:])})
    seq=[]
    for r in radii:
        d=min(abs(r-c) for c in TEETH)
        f=smooth((.85-d)/.85)
        h=upper(r,.30)
        # The single folded sheet has a strip below the crests, not eight detached pieces.
        sect=[(-.094,h+.82),(-.093,h+1.09),(-.084,h+1.14+3.02*f),
              (-.047,h+1.26+2.86*f),(-.014,h+1.30+2.50*f),
              (.041,h+1.27+1.67*f),(.106,h+1.14+.59*f),(.151,h+1.07),
              (.155,h+.83),(.077,h+.72),(-.047,h+.70)]
        seq.append([(*polar(r,a),z) for a,z in sect])
    stitch_section_caps(M,seq)
    return M.put("Comb | six 4.1-mm stagger-free julienne crests",m)

def studs(m):
    M=Mesh()
    profile=[(0.,0),(1.96,0),(2.17,-.35),(2.11,-.93),
             (1.48,-2.25),(.95,-3.72),(.44,-4.89),(.205,-5.08),(0,-5.10)]
    for j in range(8):
        x0,y0=polar(17.82,(j+.5)*math.tau/8)
        P=[]
        for r,z in profile:
            if r==0: P.append([stowed(x0,y0,z)])
            else:
                ring=[]
                for k in range(48):
                    a=k*math.tau/48
                    x,y=polar(r*(1+.043*math.cos(4*a)),a)
                    ring.append(stowed(x0+x,y0+y,z))
                P.append(ring)
        M.add(P)
    return M.put("Studs | eight pocketed produce grip pins",m)

def product(root,out):
    oat,steel,moss=pbr(root,out)
    lathe("Shell | open-bottom warm fluted palm collar",SHELL,oat,close=True,delta=shape_shell)
    deck(moss)
    lathe("Crown | open core guide ferrule",CORE,steel,close=True)
    knife(steel)
    comb(steel)
    lathe("Guard | upturned removable palm pusher",GUARD,moss,delta=shape_guard,transform=stowed)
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
    print("H127 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K composite and moulding maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==3 and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if any(k in m["name"] for k in ("oat flake composite","olive-grey moulding"))]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked composite and moulding PBR")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only seven intended product meshes")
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
                   hi_mm=[1000*max(v[i] for v in coords) for i in range(3)])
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

def fit(sc):
    P={k:surface(part(sc,k)) for k in ROLES}
    T={k:p[0] for k,p in P.items()}
    S={k:p[1] for k,p in P.items()}
    lo=[min(p["lo_mm"][i] for p in S.values()) for i in range(3)]
    hi=[max(p["hi_mm"][i] for p in S.values()) for i in range(3)]
    dims=[h-l for l,h in zip(lo,hi)]
    check(169.4<dims[0]<172.6 and 89.<dims[1]<92.6 and 45.94<dims[2]<46.02,
          f"Two-component tabletop bounds {dims}")
    check(abs(lo[2])<.015 and [(S[k]["bodies"],S[k]["euler"]) for k in ROLES]==list(zip(BODIES,EULER)),
          "Closed solids, real double-aperture deck, two annuli and eight gripping pins")
    angular=[(i+.28)*math.tau/48 for i in range(48)]
    ground=[]
    collar_gap=[]
    collar_seat=[]
    for t in angular:
        x,y=polar(39.13,t)
        ground.append(-1+hit(T["Shell"],x,y,-1,(0,0,1)))
        for z in (19.57,21.0,22.20):
            u,v=polar(1,t)
            edge=35.61+hit(T["Deck"],35.61*u,35.61*v,z,(u,v,0))
            inside=hit(T["Shell"],0,0,z,(u,v,0))
            collar_gap.append(inside-edge)
        x,y=polar(36.55,t)
        floor=18.18-hit(T["Shell"],x,y,18.18,(0,0,-1))
        bottom=17.72+hit(T["Deck"],x,y,17.72,(0,0,1))
        collar_seat.append(bottom-floor)
    for x,y in ((0.,0.),(8.,0.),(-10.,4.),(0.,-12.)):
        ground.append(-1+hit(T["Guard"],C[0]+x,C[1]-y,-1,(0,0,1)))
    check(max(map(abs,ground))<.019 and max(map(abs,collar_seat))<.030,
          "Stable use and storage; cassette really seats on annular ledge")
    check(.34<min(collar_gap)<.48 and max(collar_gap)<.55,"Cassette has positive concentric housing fit")
    core_rays=0
    feed_rays=0
    for r in (0.,1.9,3.7,5.90):
        for t in angular:
            x,y=polar(r,t)
            check(all(clear(T[k],(x,y,12.),(0,0,1),18.) for k in ("Deck","Crown")),
                  "Distinct through-core path")
            core_rays+=1
    for r in (10.2,11.7,13.7,16.4,20.1,23.6,27.1,30.2,32.50):
        for t in (-.204,-.188,-.166,-.143,-.118):
            x,y=polar(r,t)
            check(all(clear(T[k],(x,y,12.),(0,0,1),18.) for k in ("Deck","Knife","Comb","Shell")),
                  "Open ribbon exit beside radial slicing tools")
            feed_rays+=1
        for t in (-.37,.41):
            x,y=polar(r,t)
            check(not clear(T["Deck"],(x,y,12.),(0,0,1),16.),"Closed supporting rails outside exit")
    for t in angular:
        x,y=polar(34.,t)
        check(clear(T["Shell"],(x,y,46.23),(0,0,-1),16.45),"Open Ø68 vegetable load envelope")
    blade_height=[]
    blade_mount=[]
    for r in (10.3,12.8,15.7,18.4,21.1,24.05,27.8,30.25,32.55,34.05):
        x,y=polar(r,-.285)
        deck_top=29-hit(T["Deck"],x,y,29,(0,0,-1))
        x,y=polar(r,.081)
        edge=29-hit(T["Knife"],x,y,29,(0,0,-1))
        blade_height.append(edge-deck_top)
        x,y=polar(r,.348)
        upper_surface=29-hit(T["Deck"],x,y,29,(0,0,-1))
        low_blade=22.25+hit(T["Knife"],x,y,22.25,(0,0,1))
        blade_mount.append(low_blade-upper_surface)
    check(1.99<min(blade_height) and max(blade_height)<2.75,
          f"Raised continuous slicer relative to approaching food {blade_height}")
    check(min(blade_mount)>-.23 and max(blade_mount)<.05,
          f"Steel cutting band seats into the actual carrier {blade_mount}")
    crest=[]
    for j,r in enumerate(TEETH):
        x,y=polar(r,-.066)
        z=31-hit(T["Comb"],x,y,31,(0,0,-1))
        local=[]
        for d in (-1.09,1.09):
            x,y=polar(r+d,-.066)
            valley=31-hit(T["Comb"],x,y,31,(0,0,-1))
            local.append(z-valley)
        crest.append(min(local))
    check(min(crest)>2.79 and max(crest)<3.29,"Six physically raised independent comb crests")
    reach=[]
    guard_face=[]
    for t in angular:
        x,y=polar(39.20,t)
        body_top=49-hit(T["Shell"],x,y,49,(0,0,-1))
        shoulder=C[2]-(15.0-hit(T["Guard"],C[0]+x,C[1]-y,15.0,(0,0,-1)))
        reach.append(body_top-shoulder)
        x,y=polar(24.,t)
        guard_face.append(C[2]-25+hit(T["Guard"],C[0]+x,C[1]-y,25,(0,0,-1)))
    min_final_stud_z=min(reach)+C[2]-S["Studs"]["hi_mm"][2]
    max_tool=max(p["hi_mm"][2] for k,p in S.items() if k in ("Crown","Comb","Knife"))
    check(max(map(abs,guard_face))<.027 and max(reach)-min(reach)<.016 and
          1.80<min_final_stud_z-max_tool<2.0,"Guard bottoms on rim before stud reaches cutting geometry")
    return dict(dimensions_mm=[round(v,4) for v in dims],parts=S,
                proof=dict(open_core_diameter_mm=11.80,open_core_rays=core_rays,
                           ribbon_exit_rays=feed_rays,loading_gauge_diameter_mm=68.0,
                           deck_seated_gap_abs_max_mm=round(max(map(abs,collar_seat)),5),
                           body_cassette_radial_mm=[round(min(collar_gap),4),round(max(collar_gap),4)],
                           blade_rise_mm=[round(min(blade_height),4),round(max(blade_height),4)],
                           cutting_comb_pitch_mm=4.1,comb_crest_min_relief_mm=round(min(crest),4),
                           lowest_guard_pin_to_highest_cutting_geometry_mm=round(min_final_stud_z-max_tool,4)),
                limitations="Geometry only: two real exit paths, rest storage, guard travel; no cutting-performance or food-contact certification.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h127-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H127 QA",json.dumps(q),flush=True)
    return sc,q

def organic(name,a,b,rough,freq):
    M=plain(name,a,rough)
    nt=M.node_tree
    sh=nt.nodes.get("Principled BSDF")
    n=nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value=freq
    n.inputs["Detail"].default_value=3.1
    n.inputs["Roughness"].default_value=.71
    ramp=nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=.17
    ramp.color_ramp.elements[0].color=(*a,1)
    ramp.color_ramp.elements[1].position=.84
    ramp.color_ramp.elements[1].color=(*b,1)
    nt.links.new(n.outputs["Fac"],ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"],sh.inputs["Base Color"])
    sh.inputs["Coat Weight"].default_value=.14
    return M

def ribbons(cx,cy,phase,base_r,z,flesh,skin,stripe):
    M=Mesh()
    seq=[]
    for j in range(171):
        u=j/170.
        t=phase+u*math.tau*1.32
        rr=base_r*(.46+.64*u)+.83*math.cos(2.6*t)
        x,y=cx+rr*math.cos(t),cy+rr*math.sin(t)
        z1=z+.68*(.5+.5*math.cos(3*t+.43))+.72*u*u
        twist=.56*math.sin(.78*t+.4)+.27*math.cos(1.8*t)
        fin=.73+.27*smooth(min(u,1-u)*18)
        P=[]
        for i in range(18):
            q=i*math.tau/18.
            a=1.97*fin*math.copysign(abs(math.cos(q))**.69,math.cos(q))
            b=1.02*fin*math.copysign(abs(math.sin(q))**.69,math.sin(q))
            h=a*math.cos(twist)-b*math.sin(twist)
            v=a*math.sin(twist)+b*math.cos(twist)
            P.append((x+h*math.cos(t),y+h*math.sin(t),z1+v))
        seq.append(P)
    M.add(seq)
    ob=M.put("Temporary handmade courgette ribbon",flesh)
    if stripe:
        ob.data.materials.append(skin)
        for f in ob.data.polygons:
            if len(f.vertices)==4 and f.index%18 in (7,8,9):
                f.material_index=1

def witnesses(sc):
    # Loading pose is deliberately not written to either library binary.
    for k in ("Guard","Studs"):
        ob=part(sc,k)
        ob.rotation_euler.x=math.pi
        ob.location=(-.001*C[0],.001*C[1],.001*(66.10+C[2]))
    peel=organic("Temporary lightly freckled courgette skin",(.046,.109,.023),(.146,.227,.046),.47,19.5)
    flesh=organic("Temporary courgette flesh",(.415,.520,.231),(.690,.701,.415),.59,9.3)
    seq=[[(0,0,26.75)]]
    for r,z in SKIN_P:
        P=[]
        for i in range(N):
            t=i*math.tau/N
            mod=1+.026*math.cos(5*t+.028*z)+.016*math.cos(3*t-.031*z)+.007*math.sin(11*t-.06*z)
            x,y=polar(r*mod,t)
            P.append((x+.035*(z-45),y,z))
        seq.append(P)
    seq.append([(.035*(66.1-45),0,66.10)])
    M=Mesh(); M.add(seq)
    ob=M.put("Temporary vegetable fed through open mouth",peel)
    ob.data.materials.append(flesh)
    for f in ob.data.polygons:
        zz=[1000*ob.data.vertices[i].co.z for i in f.vertices]
        if min(zz)>66.06 or max(zz)<26.78:
            f.material_index=1
    ribbons(56.,-37.,.35,11.1,1.63,flesh,peel,True)
    ribbons(58.,-43.,2.78,11.3,1.37,flesh,peel,False)
    ribbons(53.,-48.,4.21,9.4,1.62,flesh,peel,True)


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,q=audit(out,mode,record=False)
    if view=="use":
        witnesses(scene)
    elif view=="detail":
        part(scene,"Guard").hide_render=True
        part(scene,"Studs").hide_render=True

    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00007))
    bpy.context.object.data.materials.append(plain("Temporary warm ochre-grey studio paper",(.129,.118,.097),.855))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.092,-.181,.232),23,.263,.153,(1,.952,.867)),
        ((.143,.117,.192),17,.207,.120,(.912,.952,1)),
        ((.101,-.134,.144),5.9,.130,.092,(1,.957,.897))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.016,0,.028))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.036,-.002,.021),(.123,-.252,.189),.220),
        "detail": ((.016,.001,.025),(.047,-.098,.241),.122),
        "use": ((.012,-.010,.034),(.143,-.236,.110),.186),
    }
    focus,delta,scale=shot_specs[view]
    aim,pos=Vector(focus),Vector(delta)
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.002
    camera.rotation_euler=(aim-camera.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.03
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h127-render-",dir=out) as tmpdir:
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
    print("H127 PNG SAVED",dest,flush=True)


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

# END H127 RECIPE

# END H127 RECIPE
