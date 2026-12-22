"""H139 - "Hearth Pleat": single-dumpling folding seam press.
Two original hinged half bowls, true paired smooth crimp relief, separately
formed end bearings, and dark willow paddles. One dough pocket size, no replica.
Official references for the fold-and-seal form:
https://www.gefu.com/en/Ravioli-pasta-case-maker-RAVENNA-round/28490
https://www.westmark.de/en-us/3-ravioli-formers-61342260
No ingredients, studio or brands in either asset.
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail|closed.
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
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

ASSET="H139"
H=17.64
XG=1.43
N=181
ROLES=("Lower","Upper","LowerTabs","UpperTabs","LowerSleeves","UpperSleeves","Pin","LowerPaddle","UpperPaddle")
BODY_COUNT={"LowerTabs":2,"UpperTabs":2,"LowerSleeves":2,"UpperSleeves":2}
E={"LowerTabs":4,"UpperTabs":4,"LowerSleeves":0,"UpperSleeves":0}
RAD=(0.,4.53,9.90,14.74,19.52,23.8,27.45,30.54,33.0,35.40,37.1,38.63,40.10,41.43,42.72,44.02,45.48,46.43,47.12)
ZT=(8.72,8.80,9.22,10.18,11.49,12.87,14.11,15.25,16.19,16.86,17.103,17.103,17.103,
    17.103,17.103,17.103,17.02,16.88,16.65)
ZB=(0.,0.,0.,0.,0.,.06,.43,1.09,1.70,2.47,3.67,4.48,5.48,6.33,7.13,7.83,8.57,9.12,9.76)
EDGE=[(47.71,16.45),(48.26,16.03),(48.54,15.52),(48.61,14.89),(48.60,13.91),
      (48.47,12.53),(48.22,11.69),(47.80,10.71),(47.47,10.06)]
HINGE_Y=((-56.00,-50.36),(50.36,56.00),(-62.04,-56.34),(56.34,62.04))
PIVOTS=("Upper","UpperTabs","UpperSleeves","UpperPaddle")

def check(ok,message):
    if not ok:raise RuntimeError(message)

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
    c=.56*np.cos(t*(2.92*x+5.17*y))+.30*np.sin(t*(8.27*x-6.11*y))+.11*np.cos(t*(17.8*x+21.3*y))
    grit=.52*np.sin(t*(222*x+199*y))+.29*np.cos(t*(339*x-111*y))+.15*np.sin(t*(427*x+208*y))
    clay=material(out,"H139 mellow clay-apricot food mould",np.array((.489,.223,.126),dtype=np.float32)*
                  (1+(.084*c+.067*grit)[...,None]),.431+.043*c+.051*grit,
                  .015*(.44*grit+.19*c),111.)
    clay.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.163
    w=.51*np.sin(t*(2.91*x+28.0*y+.42*c))+.27*np.cos(t*(2.12*x+49.6*y))
    f=.48*np.sin(t*(3.9*x+154*y+.39*w))+.27*np.cos(t*(3.12*x+229*y))
    p=(.5+.5*np.sin(t*(3.13*x+196*y+.23*w)))**16
    wood=material(out,"H139 warm dark hand-rubbed willow",np.array((.361,.166,.067),dtype=np.float32)*
                  (1+(.163*w+.065*c+.073*f-.167*p)[...,None]),.488+.054*w+.047*p,
                  .015*(.38*w+.26*f-.27*p),46.)
    wood.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.146
    metal=plain("H139 aged ginger bronze hinge",(.356,.198,.091),.359)
    metal.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.74
    return clay,wood,metal

def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

def sp(x,p):
    return math.copysign(abs(x)**p,x)

def sm(q):
    t=max(0.,min(1.,q))
    return t*t*(3.-2.*t)

def crimp(r,t):
    radial=sm((r-37.15)/3.92)*sm((45.14-r)/2.62)
    end=sm((math.pi/2-abs(t))/.22)
    return .64*radial*end*math.cos(34*t+.37)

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
        uv=me.uv_layers.new(name="Formed pocket and willow-grain charts")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for i in p.loop_indices:
                q=V[me.loops[i].vertex_index]
                x,y,z=q
                if role.endswith("willow paddle"):
                    uv.data[i].uv=(.50+abs(x+.001)/.085,.50+(y+.17*z)/.039)
                else:
                    uv.data[i].uv=(.5+x/.170,.5+(y+.22*z)/.139)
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



def open_strip(M,a,b):
    n=max(len(a),len(b))
    for i in range(n-1):
        j=i+1
        if len(a)==1: M.f.append((a[0],b[j],b[i]))
        elif len(b)==1: M.f.append((a[i],a[j],b[0]))
        else: M.f.append((a[i],a[j],b[j],b[i]))

def cap_straight(M):
    pending=set()
    for f in M.f:
        for p,q in zip(f,f[1:]+f[:1]):
            if (q,p) in pending:
                pending.remove((q,p))
            else:
                pending.add((p,q))
    jump={b:a for a,b in pending}
    check(len(jump)==len(pending),"Seam bar has one ordered boundary")
    s=next(iter(jump))
    P=[s]
    q=jump[s]
    while q!=s:
        P.append(q)
        check(len(P)<=len(jump),"Nonclosing seam cap")
        q=jump[q]
    check(len(P)==len(jump),"Only one seam cap is needed")
    def pt(k):
        return M.v[k][1:3]
    def cross(a,b,c):
        u,v,w=map(pt,(a,b,c))
        return (v[0]-u[0])*(w[1]-u[1])-(v[1]-u[1])*(w[0]-u[0])
    signed=sum(pt(a)[0]*pt(b)[1]-pt(a)[1]*pt(b)[0] for a,b in zip(P,P[1:]+P[:1]))
    q=math.copysign(1.,signed)
    while len(P)>3:
        for i,b in enumerate(P):
            a,c=P[i-1],P[(i+1)%len(P)]
            if q*cross(a,b,c)<=1.e-10:continue
            if any(all(q*cross(u,v,w)>=-1.e-10 for u,v in ((a,b),(b,c),(c,a))) for w in P if w not in (a,b,c)):
                continue
            M.flat.add(len(M.f))
            M.f.append((a,b,c))
            del P[i]
            break
        else:
            raise RuntimeError("Unable to triangulate straight tray heel")
    M.flat.add(len(M.f));M.f.append(tuple(P))

def pivot_ob(ob,upper):
    if upper:
        ob.data.transform(Matrix.Translation(Vector((0,0,-.001*H))))
        ob.location.z=.001*H
    return ob

def shell(s,m):
    M=Mesh()
    A=[]
    B=[]
    for high,Z in ((False,ZB),(True,ZT)):
        Q=[]
        for r,z in zip(RAD,Z):
            if r==0.:
                Q.append(M.loop([(s*XG,0,z)]));continue
            rr=[]
            for i in range(N):
                t=math.pi*(i/(N-1)-.5)
                u,v=polar(r,t)
                rr.append((s*(XG+u),v,z-s*crimp(r,t) if high else z))
            Q.append(M.loop(rr))
        k=len(M.f)
        for a,b in zip(Q,Q[1:]):
            open_strip(M,a,b)
        if high:
            M.f[k:]=[tuple(reversed(f)) for f in M.f[k:]]
            B=Q
        else:
            A=Q
    R=[B[-1]]
    for r,z in EDGE:
        P=[]
        for i in range(N):
            t=math.pi*(i/(N-1)-.5)
            u,v=polar(r,t)
            P.append((s*(XG+u),v,z))
        R.append(M.loop(P))
    R.append(A[-1])
    for a,b in zip(R,R[1:]):
        open_strip(M,b,a)
    cap_straight(M)
    role="Upper" if s>0 else "Lower"
    return pivot_ob(M.put(role+" | complementary molded half with true crimp track",m),s>0)

def tabs(s,m):
    P=[(42.58,0.,0.,0.,12.47),(42.58,8.04,3.31,3.11,12.47),
       (43.13,8.18,3.33,3.16,12.63),(45.89,8.76,3.30,3.02,13.02),
       (48.84,8.62,3.04,2.85,14.08),(51.60,8.25,2.62,2.38,15.20)]
    P+= ([(54.52,8.00,2.18,2.10,15.71),(55.35,7.82,1.96,1.97,15.99),
          (56.21,7.23,1.87,1.94,16.21),(58.28,5.49,1.69,1.95,16.63),
          (59.72,4.83,1.49,1.70,16.80),(60.31,4.72,1.23,1.51,16.84),
          (60.36,4.72,0.,0.,16.84)] if s>0 else
         [(53.16,6.93,2.07,2.06,15.84),(54.51,5.45,1.90,2.00,16.    ),
          (55.31,5.15,1.55,1.68,16.32),(55.44,5.15,0.0,0.0,16.32)])
    M=Mesh()
    for sign in (-1,1):
        V=[]
        for Y,c,a,b,z in P:
            if a==0:
                V.append([(s*(c if c else 8.04),sign*Y,z)])
                continue
            seq=[]
            for j in range(88):
                t=j*math.tau/88
                x,h=polar(1.,t)
                seq.append((s*(c+a*sp(x,.85)),sign*Y,z+b*sp(h,.87)))
            V.append(seq)
        M.add(V)
    return pivot_ob(M.put(("UpperTabs" if s>0 else "LowerTabs")+" | pair of shaped hinge anchors",m),s>0)

def sleeves(s,m):
    M=Mesh()
    pair=HINGE_Y[2:] if s>0 else HINGE_Y[:2]
    for l,h in pair:
        R=[(2.24,l),(4.10,l),(4.49,l+.17),(4.68,l+.49),(4.75,l+.88),
           (4.75,h-.88),(4.68,h-.49),(4.49,h-.17),(4.14,h),(2.25,h),
           (2.17,h-.19),(2.15,h-.44),(2.15,l+.41),(2.18,l+.18)]
        seq=[]
        for r,y in R:
            seq.append([(x,y,H+z) for x,z in (polar(r,j*math.tau/120) for j in range(120))])
        M.add(seq,True)
    return pivot_ob(M.put(("UpperSleeves" if s>0 else "LowerSleeves")+" | interleaved open-pin bearings",m),s>0)

def pin(m):
    P=[(0.,-63.02),(2.70,-63.02),(3.07,-62.90),(3.20,-62.70),(3.15,-62.45),
       (2.86,-62.27),(2.04,-62.19),(1.96,-62.08),(1.96,-58.20),(1.96,-42.50),
       (1.96,-27.0),(1.96,-12.7),(1.96,0.),(1.96,12.7),(1.96,27.0),(1.96,42.5),
       (1.96,58.20),(1.96,62.10),(2.04,62.20),(2.84,62.28),(3.15,62.44),
       (3.20,62.70),(3.06,62.91),(2.70,63.02),(0.,63.02)]
    M=Mesh()
    seq=[]
    for r,y in P:
        if not r:seq.append([(0,y,H)])
        else: seq.append([(x,y,H+z) for x,z in (polar(r,j*math.tau/112) for j in range(112))])
    M.add(seq)
    return M.put("Pin | single transverse axle with two rolled stops",m)

def paddle(s,m):
    P=[(48.63,0.,0.,0.),(48.63,6.13,10.4,14.08),(49.04,6.73,10.3,14.44),
       (50.32,7.41,10.02,14.78),(52.15,8.20,9.93,14.98),(54.9,9.12,9.51,15.18),
       (58.12,10.28,8.99,15.52),(62.53,11.23,8.38,15.78),(66.85,11.82,8.00,15.92),
       (71.24,11.91,7.68,16.01),(74.43,11.54,7.57,15.79),(76.32,10.44,7.73,15.50),
       (77.54,9.13,8.03,15.07),(78.49,6.72,8.68,14.40),(79.10,3.63,9.54,13.16),
       (79.21,0.,0.,0.)]
    M=Mesh()
    Q=[]
    for x,r,a,b in P:
        if r==0:
            Q.append([(s*x,0,12.14 if x<50 else 11.53)]);continue
        seq=[]
        for j in range(144):
            t=math.tau*j/144
            y=r*sp(math.cos(t),.81)
            z=.5*(b+a)+.5*(b-a)*sp(math.sin(t),.94)
            seq.append((s*x,y,z))
        Q.append(seq)
    M.add(Q)
    return pivot_ob(M.put(("UpperPaddle" if s>0 else "LowerPaddle")+" | hand-oiled willow paddle",m),s>0)

def product(root,out):
    clay,wood,metal=pbr(root,out)
    for s in (-1,1):
        shell(s,clay)
        tabs(s,metal)
        sleeves(s,metal)
        paddle(s,wood)
    pin(metal)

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
    print("H139 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K mould and willow maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==3 and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if any(k in m["name"] for k in ("clay-apricot food mould","hand-rubbed willow"))]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked mould and willow PBR")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only nine intended product meshes")
    for key in PIVOTS:
        ob=part(sc,key)
        check((ob.matrix_world.translation-Vector((0.,0.,.001*H))).length<.000020,
              "Actual native and GLB preservation of all moving-part axis origins")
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
    B={k:surface(part(sc,k)) for k in ROLES}
    T={k:b[0] for k,b in B.items()}
    V={k:b[1] for k,b in B.items()}
    lo=[min(v["lo_mm"][i] for v in V.values()) for i in range(3)]
    hi=[max(v["hi_mm"][i] for v in V.values()) for i in range(3)]
    dims=[h-l for l,h in zip(lo,hi)]
    check(158.37<dims[0]<158.49 and 125.96<dims[1]<126.10 and 22.36<dims[2]<22.44,
          f"One medium dough press dimensions {dims}")
    check(abs(lo[2])<.018 and all(v["bodies"]==BODY_COUNT.get(k,1) and v["euler"]==E.get(k,2) for k,v in V.items()),
          "Two closed cups, plural independent bore and anchor pieces, and single axle")
    floor=[]
    depth=[]
    gap=[]
    crimps=[]
    bumps=[]
    for side,k in ((-1,"Lower"),(1,"Upper")):
        obj=T[k]
        for x in (4.62,8.82,11.75):
            for y in (-14.5,-6.3,0.,7.5,14.55):
                floor.append(-.41+hit(obj,side*(XG+x),y,-.41,(0,0,1)))
        for x,y in ((.71,0.),(3.23,-2.5),(6.61,0.),(4.3,3.86)):
            z=19.42-hit(obj,side*(XG+x),y,19.42,(0,0,-1))
            depth.append(z)
    for i in range(78):
        t=(i+.32)*math.pi/78-math.pi/2
        for r in (39.81,40.72,41.66,42.68,43.50):
            x,y=polar(r,t)
            a=19.05-hit(T["Lower"],-XG-x,y,19.05,(0,0,-1))
            b=19.05-hit(T["Upper"],XG+x,y,19.05,(0,0,-1))
            gap.append(2*H-a-b)
            if r==41.66:
                crimps.append((a,b))
    for j in range(-7,8):
        tx=(math.tau*j-.37)/34.
        x,y=polar(41.66,tx)
        y1=19.05-hit(T["Lower"],-XG-x,y,19.05,(0,0,-1))
        y2=19.05-hit(T["Upper"],XG+x,y,19.05,(0,0,-1))
        bumps.append(y1-y2)
    pocket_height=2*H-max(depth)-min(depth)
    check(max(map(abs,floor))<.019 and 8.69<min(depth)<8.77 and 17.28<pocket_height<17.94 and
          1.018<min(gap) and max(gap)<1.145 and max(bumps)>1.21 and
          max(q[0] for q in crimps)-min(q[0] for q in crimps)>1.211,
          f"Open shell contact and actual inverse crimp pair through its closed pressing gap {min(depth),pocket_height,min(gap),max(gap),max(bumps)}")
    radial=[]
    anchor=[]
    rail=[]
    for k,ids in (("LowerSleeves",(0,1)),("UpperSleeves",(2,3))):
        for i in ids:
            a,b=HINGE_Y[i]
            for y in (a+.89,(a+b)*.5,b-.89):
                for j in range(24):
                    t=(j+.28)*math.tau/24
                    u,v=polar(1.,t)
                    q=hit(T[k],0,y,H,(u,0,v))
                    p=hit(T["Pin"],0,y,H,(u,0,v))
                    radial.append(q-p)
    for sign in (-1,1):
        for y,z,base,k in ((54.62,16.24,"LowerTabs","LowerSleeves"),
                          (59.7,16.72,"UpperTabs","UpperSleeves")):
            s=-1 if base.startswith("Lower") else 1
            r=hit(T[k],0,sign*y,z,(s,0,0))
            o=r+.022+hit(T[k],s*(r+.022),sign*y,z,(s,0,0))
            tab=hit(T[base],0,sign*y,z,(s,0,0))
            anchor.append(o-tab)
        for y,z in ((51.7,15.5),(53.9,16.05),(54.8,16.1)):
            r=hit(T["UpperTabs"],0,sign*y,z,(1,0,0))
            rail.append(math.hypot(r,z-H)-4.75)
    check(.172<min(radial) and max(radial)<.225 and min(anchor)>.59 and max(anchor)<1.40 and
          min(rail)>.69,"True pivot fits, linked bearing ears and outer sweep clears fixed hinge barrels")
    ears=[]
    handles=[]
    for k,s in (("Lower",-1),("Upper",1)):
        ntab=k+"Tabs"
        padd=k+"Paddle"
        for z,y in ((12.24,0.),(12.76,-2.41),(13.17,2.78)):
            plate=61.-hit(T[k],61*s,y,z,(-s,0,0))
            wood=46.2+hit(T[padd],46.2*s,y,z,(s,0,0))
            handles.append(plate-wood)
        for y in (-44.15,44.15):
            for x in (6.3,8.3,9.9):
                q=18.1-hit(T[k],s*x,y,18.1,(0,0,-1))
                z=8.30+hit(T[ntab],s*x,y,8.30,(0,0,1))
                ears.append(q-z)
    check(.80<min(handles) and max(handles)<1.80 and 4.6<min(ears) and max(ears)<8.9,
          f"Both wood paddles and hinge adapters actually meet the moulds {handles,ears}")
    return dict(dimensions_mm=[round(v,4) for v in dims],mesh_parts=V,
                proof=dict(checked_crimp_pairs=len(gap),seal_companion_pitch_deg=round(360/34,6),
                           folded_crimp_gap_mm=[round(min(gap),4),round(max(gap),4)],
                           complementary_crimp_peak_difference_mm=round(max(bumps),4),
                           empty_closed_pocket_depth_mm=round(pocket_height,4),
                           measured_axle_radial_mm=[round(min(radial),4),round(max(radial),4)],
                           bearing_outer_swing_clearance_mm=round(min(rail),4),
                           hinge_anchor_engagement_mm=[round(min(anchor),4),round(max(anchor),4)],
                           flat_open_rest_error_mm=round(max(map(abs,floor)),5),nominal_dough_blank_diameter_mm=85.0),
                limitations="Geometry/placement study, not empirical release, sealing-force or food-contact certification.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h139-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H139 QA",json.dumps(q),flush=True)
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


def dough_material(name,rgb):
    m=plain(name,rgb,.59)
    nt=m.node_tree
    sh=nt.nodes["Principled BSDF"]
    sh.inputs["Subsurface Weight"].default_value=.126
    sh.inputs["Subsurface Radius"].default_value=(1.,.70,.42)
    sh.inputs["Subsurface Scale"].default_value=.0023
    noise=nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value=33.
    noise.inputs["Detail"].default_value=3.0
    bump=nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value=.17
    bump.inputs["Distance"].default_value=.00043
    nt.links.new(noise.outputs["Fac"],bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"],sh.inputs["Normal"])
    return m

def wrapper_and_fill():
    flour=dough_material("Temporary pale wheat wrapper",(.707,.567,.375))
    def seat(x,y):
        r=math.hypot(max(0.,abs(x)-XG),y)
        for i,(a,b) in enumerate(zip(RAD,RAD[1:])):
            if a<=r<=b:
                u=(r-a)/(b-a)
                return ZT[i]+u*(ZT[i+1]-ZT[i])
        return ZT[-1]
    M=Mesh()
    grid=[]
    for up in (False,True):
        loops=[M.loop([(0.,0.,8.89+(.642 if up else 0.))])]
        for i in range(1,44):
            r=39.98*i/43
            P=[]
            for j in range(162):
                t=j*math.tau/162
                R=r*(1+.007*math.sin(5*t+.3)*sm(i/43)+.004*math.sin(11*t)*sm(i/43))
                x,y=polar(R,t)
                z=seat(x,y)+.115+(.64 if up else 0.)
                P.append((x,y,z))
            loops.append(M.loop(P))
        k=len(M.f)
        for a,b in zip(loops,loops[1:]):
            M.join(a,b)
        if up:
            M.f[k:]=[tuple(reversed(f)) for f in M.f[k:]]
        grid.append(loops)
    M.join(grid[0][-1],grid[1][-1])
    M.put("Temporary circular wrapper on the open mould",flour)
    filling=plain("Temporary mushroom and cabbage dumpling filling",(.261,.192,.087),.635)
    M=Mesh();P=[]
    for r,z in ((0,9.4),(5.4,9.48),(9.9,10.13),(12.6,11.72),(13.04,13.44),
                (11.46,15.59),(9.08,17.02),(5.12,18.04),(0,18.30)):
        if r==0:
            P.append([(-10.7,-2.9,z)]);continue
        ring=[]
        for j in range(100):
            t=j*math.tau/100
            f=1.+.073*math.sin(13*t+.71*z)+.038*math.cos(23*t-.23*z)
            u,v=polar(r*f,t)
            ring.append((-10.7+u,-2.9+v*.89,z+.365*math.sin(j*.63+.78*z)))
        P.append(ring)
    M.add(P)
    M.put("Temporary mushroom filling mound",filling)

def finished_dumpling():
    dough=dough_material("Temporary lightly floured pocket dough",(.719,.576,.390))
    C,Y=25.5,-6.8
    M=Mesh(); allt=[]
    for up in (False,True):
        R=[]
        for i in range(40):
            r=37.18*i/39
            if r==0:
                R.append(M.loop([(C,Y,1.20 if up else .085)]));continue
            P=[]
            for j in range(159):
                t=(j/158-.5)*math.pi
                rr=r*(1.+.012*math.sin(3*t)+.020*math.cos(34*t+.35)*sm((r-29.8)/5.8))
                x,y=polar(rr,t)
                fat=11.5*sm(x/12.6)*math.sqrt(max(0.,1.-(r/37.21)**2))
                lift=(.76+.40*math.cos(34*t+.37))*sm((r-32.)/5.)*sm(x/10.5)
                z=(1.20+fat+lift) if up else .085+.07*sm(r/35.7)
                P.append((C+x,Y+y,z))
            R.append(M.loop(P))
        start=len(M.f)
        for a,b in zip(R,R[1:]):
            open_strip(M,a,b)
        if up:M.f[start:]=[tuple(reversed(f)) for f in M.f[start:]]
        allt.append(R)
    open_strip(M,allt[0][-1],allt[1][-1])
    cap_straight(M)
    M.put("Temporary formed semicircular dough pocket",dough)


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view=="detail":
        wrapper_and_fill()
    elif view=="closed":
        for k in PIVOTS:
            part(scene,k).rotation_euler.y=-math.pi
        finished_dumpling()

    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00007))
    bpy.context.object.data.materials.append(plain("Temporary warm ochre-grey studio paper",(.132,.137,.109),.86))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.156,-.183,.206),24,.257,.140,(1,.944,.861)),
        ((.108,.117,.191),17,.207,.108,(.905,.952,1)),
        ((.095,-.137,.095),4.9,.112,.084,(1,.950,.896))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0.,0.,.017))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((0,-.001,.011),(.096,-.182,.198),.222),
        "detail": ((-.002,-.003,.017),(.079,-.154,.205),.198),
        "closed": ((-.016,-.005,.018),(.110,-.174,.139),.188),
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
        orient=orient @ Quaternion((0,0,1),math.radians(9.3))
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
    scene.view_settings.exposure=-1.14
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h139-render-",dir=out) as tmpdir:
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
    print("H139 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","closed"),nargs="?",default="hero")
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

# END H139 RECIPE

# END H139 RECIPE

# END H139 RECIPE

# END H139 RECIPE
