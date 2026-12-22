"""H133 - "Chestnut Screw": countertop walnut cracker with retained shell cup.
An original wood, cast enamel and brass bench tool. The central screw is a
continuous meshed helix and the guide has a matching through-thread; a cupped
anvil supports the nut. Not a shellfish jaw or another plier silhouette.
Reference concepts only:
https://www.westmark.de/en-us/nutcracker-holzi-16772270
https://drosselmeyer.com/en/products/notknockare-copy
No walnuts, skins, studio, branding or packaging in either export.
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

ASSET="H133"
N=176
XC=-23.60
PITCH=5.20
DRIVE_TRAVEL=16.40
ROLES=("Plinth","Bowl","Anvil","Forge","Guide","Screw","Ram","Wing")
K={"Guide":0}
PLINTH=[(0.,0.,0.),(73.24,43.09,0.),(74.89,44.98,.18),(76.07,46.15,.69),
        (76.51,46.78,1.45),(77.02,47.10,2.76),(77.24,47.18,5.67),
        (77.19,47.06,8.82),(76.87,46.73,10.96),(76.37,46.21,12.47),
        (75.39,45.38,13.27),(74.02,44.10,13.8),(0.,0.,13.80)]
BOWL=[(0,0,13.8),(37.80,28.62,13.80),(39.48,30.84,14.),(40.71,32.04,14.65),
      (41.79,33.10,15.88),(42.29,33.71,17.48),(42.66,34.11,19.39),
      (42.99,34.34,21.94),(43.08,34.49,25.17),(43.21,34.64,29.16),
      (43.37,34.82,30.24),(43.4,34.86,31.04),(43.19,34.69,31.79),
      (42.75,34.26,32.35),(41.98,33.66,32.61),(40.13,31.89,32.61),
      (39.55,31.37,32.29),(39.13,31.05,31.65),(38.99,30.93,30.55),
      (38.74,30.66,28.71),(38.41,30.19,24.92),(37.55,29.38,21.6),
      (36.25,28.04,19.43),(34.93,26.81,18.42),(31.99,24.24,17.52),(0.,0.,17.52)]
ANVIL=[(0.,17.52),(16.10,17.52),(19.30,17.80),(20.55,18.64),(21.39,21.50),
       (22.33,24.79),(23.64,27.26),(24.23,29.04),(24.45,31.44),(24.54,33.09),
       (24.25,33.79),(23.65,34.19),(22.61,34.25),(21.61,33.93),(20.42,33.39),
       (18.74,32.51),(16.69,31.45),(14.98,30.41),(13.53,29.25),(11.09,27.78),
       (8.76,26.57),(6.31,25.51),(3.69,24.77),(0.,24.31)]
PAD=[(0.,73.65),(5.53,73.53),(9.58,73.15),(14.06,72.46),(17.99,71.67),
     (19.32,71.36),(19.86,71.42),(20.09,71.76),(20.13,72.22),(19.92,72.89),
     (19.35,73.73),(18.39,74.63),(17.12,75.64),(15.56,76.63),(13.69,77.62),
     (11.29,78.5),(8.85,79.14),(7.32,79.81),(6.85,80.55),(0,80.55)]
STEM_LO=[(0.,80.55),(5.19,80.55),(6.00,80.65),(6.38,80.94),(6.52,81.31),
         (6.39,82.16),(6.11,82.70),(5.84,83.16),(5.52,84.18),(5.54,85.33),
         (5.84,86.19),(5.88,87.45)]
STEM_HI=[(5.89,141.91),(5.96,142.06),(6.07,142.31),(6.04,142.62),
         (5.94,143.08),(5.76,143.52),(5.48,144.01),(0.,144.01)]
GOUT=[(8.20,98.90),(15.30,98.90),(16.24,99.19),(17.22,99.78),(18.08,100.70),
      (18.76,101.94),(19.19,103.29),(19.48,104.91),(19.64,106.34),(19.64,116.41),
      (19.48,118.69),(18.94,121.12),(18.34,122.61),(17.52,123.69),(16.71,124.21),
      (15.61,124.48),(8.22,124.48)]
ARM=[(43.0,13.8,10.45,16.05),(43.0,14.52,10.80,16.4),(43.29,18.27,10.9,16.2),
     (43.72,22.92,10.46,15.7),(44.81,33.36,9.49,14.85),(46.05,44.24,8.74,14.16),
     (46.46,55.96,8.42,13.60),(46.19,67.42,8.21,13.23),(44.97,78.21,8.24,12.92),
     (42.33,88.04,8.45,12.84),(38.45,96.24,8.39,12.73),(33.02,103.07,7.84,12.49),
     (26.83,107.75,7.23,12.15),(19.40,110.70,6.60,11.44),(11.87,111.92,6.08,10.65),
     (4.0,112.27,5.78,9.92),(-1.60,112.31,5.49,9.16),(-4.98,112.30,5.22,8.37)]

def check(ok,message):
    if not ok: raise RuntimeError(message)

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
    c=.55*np.cos(t*(2.8*x+5.12*y))+.26*np.sin(t*(8.4*x-5.9*y))+.14*np.cos(t*(16.3*x+21.5*y))
    skin=.48*np.sin(t*(217*x+341*y))+.31*np.cos(t*(343*x-180*y))+.16*np.sin(t*(429*x+297*y))
    forge=material(out,"H133 toasted paprika fine cast enamel",np.array((.304,.113,.073),dtype=np.float32)*
                   (1+(.075*c+.077*skin)[...,None]),.43+.041*c+.045*skin,.019*(.43*skin+.16*c),157.)
    forge.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.154
    f=.51*np.sin(t*(1.6*x+22.1*y+.31*c))+.30*np.cos(t*(1.88*x+41.9*y))
    g=.46*np.sin(t*(3.15*x+145*y+.23*f))+.33*np.cos(t*(2.74*x+218*y))
    p=(.5+.5*np.sin(t*(2.19*x+160*y+.30*f)))**17
    w=material(out,"H133 oiled warm figured chestnut",np.array((.356,.175,.080),dtype=np.float32)*
               (1+(.176*f+.066*c+.052*g-.180*p)[...,None]),.489+.042*f+.045*p,
               .017*(.39*f+.23*g-.29*p),166.)
    w.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.14
    bowl=plain("H133 smoke-green shell catcher",(.093,.148,.126),.42)
    bowl.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.14
    steel=plain("H133 satin pewter press working faces",(.482,.451,.396),.342)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.82
    brass=plain("H133 softly rubbed tobacco-bronze nut guide",(.392,.223,.106),.373)
    brass.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.72
    return w,bowl,steel,forge,brass

def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

def sp(x,p):
    return math.copysign(abs(x)**p,x)

def sm(x):
    v=max(0.,min(1.,x))
    return v*v*(3.-2.*v)

def tooth(z,t):
    u=abs(((z/PITCH-t/math.tau+.5)%1.)-.5)
    return sm((.380-u)/.280)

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
        uv=me.uv_layers.new(name="Chestnut grain and cast enamel coordinates")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for i in p.loop_indices:
                q=V[me.loops[i].vertex_index]
                x,y,z=q
                if role.startswith(("Plinth","Wing")):
                    uv.data[i].uv=(.52+x/.172,.50+(y+.14*z)/.105)
                else:
                    uv.data[i].uv=(.52+x/.166,.43+(y+.31*z)/.148)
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



def oval(name,profile,C,m,shape=1.0):
    M=Mesh()
    S=[]
    for a,b,z in profile:
        seq=[]
        if a==0.0:
            seq.append((C,0.,z))
        else:
            for i in range(192):
                t=math.tau*i/192
                K=1.0+.012*math.cos(3*t+.11)*sm((z-14.)/12.) if name.startswith("Bowl") else 1.
                seq.append((C+K*a*sp(math.cos(t),shape),K*b*sp(math.sin(t),shape),z))
        S.append(seq)
    M.add(S)
    return M.put(name,m)

def round_lathe(name,profile,m):
    M=Mesh()
    S=[]
    for r,z in profile:
        if r==0: S.append([(XC,0,z)])
        else: S.append([(XC+x,y,z) for x,y in (polar(r,i*math.tau/N) for i in range(N))])
    M.add(S)
    return M.put(name,m)

def frame(m):
    seq=[[(ARM[0][0],0,ARM[0][1])]]
    for j,(x,z,rz,ry) in enumerate(ARM):
        a,b=ARM[max(0,j-1)],ARM[min(len(ARM)-1,j+1)]
        dx,dz=b[0]-a[0],b[1]-a[1]
        L=math.hypot(dx,dz)
        points=[]
        for i in range(112):
            t=i*math.tau/112
            u=rz*sp(math.cos(t),.78)
            y=ry*sp(math.sin(t),.86)
            X=x+u*dz/L
            Z=z-u*dx/L if j else z
            if j>=len(ARM)-2:
                X-=.42*(y/ry)**2*sm((-x-.5)/4.5)
            points.append((X,y,Z))
        seq.append(points)
    seq.append([(-5.02,0.,112.30)])
    M=Mesh(); M.add(seq)
    return M.put("Forge | continuous cast open cantilever",m)

def spindle(m):
    R=[]
    for r,z in STEM_LO:
        R.append((r,z,False))
    for i in range(250):
        z=87.66+PITCH*i/24.
        R.append((5.91,z,True))
    for r,z in STEM_HI:
        R.append((r,z,False))
    M=Mesh(); S=[]
    for r,z,thread in R:
        if r==0: S.append([(XC,0.,z)]);continue
        P=[]
        for i in range(N):
            t=math.tau*i/N
            h=r
            if thread:
                h+=1.44*tooth(z,t)*sm((z-87.62)/2.40)*sm((141.97-z)/2.23)
            x,y=polar(h,t)
            P.append((XC+x,y,z))
        S.append(P)
    M.add(S)
    return M.put("Screw | actual single-start 5.2-mm press helix",m)

def guide(m):
    M=Mesh(); Q=[]
    R=[(r,z,False) for r,z in GOUT]+[(8.14,124.27,False)]
    R += [(6.30,124.10-PITCH*i/24.,True) for i in range(116)]
    for r,z,thread in R:
        P=[]
        for i in range(N):
            t=math.tau*i/N
            h=r
            if thread:
                a=sm((z-99.15)/2.80)*sm((124.13-z)/2.78)
                h=a*(r+1.44*tooth(z,t))+(1-a)*8.16
            x,y=polar(h,t)
            P.append((XC+x,y,z))
        Q.append(P)
    M.add(Q,True)
    return M.put("Guide | matching threaded bronze nut bore",m)

def wing(m):
    S=[];M=Mesh()
    WA=[(-46.52,0,148.8,148.8),(-46.25,3.12,146.54,151.08),(-45.37,6.21,145.66,152.49),
        (-43.8,8.30,145.23,153.31),(-40.61,9.61,145.03,154.21),(-35.0,10.75,144.74,155.29),
        (-28.26,11.80,144.43,156.26),(-20.84,12.36,144.19,157.08),
        (-11.55,13.03,144.01,157.74),(0,13.47,144.01,158.04),(11.55,13.03,144.01,157.74),
        (20.84,12.36,144.19,157.08),(28.26,11.80,144.43,156.26),(35.,10.75,144.74,155.29),
        (40.61,9.61,145.03,154.21),(43.8,8.30,145.23,153.31),(45.37,6.21,145.66,152.49),
        (46.25,3.12,146.54,151.08),(46.52,0,148.8,148.8)]
    for x,r,a,b in WA:
        if r==0:
            S.append([(XC+x,0.,a)]);continue
        p=-.43-.32*sm((abs(x)-12.)/35.)
        Q=[]
        for j in range(144):
            t=j*math.tau/144
            y=r*sp(math.cos(t),.85)
            z=a+(b-a)*max(0.,(math.sin(t)-p)/(1.-p))**.97
            Q.append((XC+x,y,z))
        S.append(Q)
    M.add(S)
    return M.put("Wing | two-sided thumb-friendly chestnut twist bar",m)

def product(root,out):
    wood,catch,steel,clay,bronze=pbr(root,out)
    oval("Plinth | broad oiled chestnut floor",PLINTH,-6.,wood,.650)
    oval("Bowl | removable closed shell catcher",BOWL,XC,catch,.891)
    round_lathe("Anvil | walnut-sized dished reaction seat",ANVIL,steel)
    frame(clay)
    guide(bronze)
    spindle(steel)
    round_lathe("Ram | shallow cupped upper shell face",PAD,steel)
    wing(wood)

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
    print("H133 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K enamel and chestnut maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==5 and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if any(k in m["name"] for k in ("paprika fine cast enamel","figured chestnut"))]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked enamel and chestnut PBR")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only eight intended product meshes")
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
    V={k:p[1] for k,p in P.items()}
    lo=[min(q["lo_mm"][i] for q in V.values()) for i in range(3)]
    hi=[max(q["hi_mm"][i] for q in V.values()) for i in range(3)]
    dims=[hi[i]-lo[i] for i in range(3)]
    check(154.38<dims[0]<154.59 and 94.30<dims[1]<94.42 and 158.00<dims[2]<158.08,
          f"Countertop walnut cracker dimensions {dims}")
    check(abs(lo[2])<.018 and all(s["bodies"]==1 and s["euler"]==K.get(k,2) for k,s in V.items()),
          "Eight real closed components, including one genuine through-thread guide")
    ground=[]
    plinth=[]
    anvil=[]
    for x in (-63.,-46.,-11.,8.34,31.,51.28):
        for y in (-26.2,-7.11,0.,12.78,23.16):
            ground.append(-.44+hit(T["Plinth"],x,y,-.44,(0,0,1)))
    for k,x in (("Forge",43.18),("Bowl",XC)):
        for dx in (-6.01,0.,6.02):
            for y in (-4.32,0.,4.33):
                x1=x+dx
                top=14.12-hit(T["Plinth"],x1,y,14.12,(0,0,-1))
                bottom=13.51+hit(T[k],x1,y,13.51,(0,0,1))
                plinth.append(bottom-top)
    for x0,y in ((0.,0.),(4.11,5.1),(-6.,-5.1),(10.05,4.8),(-10.7,-8.2)):
        x=XC+x0
        a=17.83-hit(T["Bowl"],x,y,17.83,(0,0,-1))
        b=17.31+hit(T["Anvil"],x,y,17.31,(0,0,1))
        anvil.append(b-a)
    check(max(map(abs,ground))<.018 and max(map(abs,plinth+anvil))<.032,
          "Flat countertop supports; shell catcher and real anvil both seated")
    catch_depth=[]
    for t in ((i+.27)*math.tau/16 for i in range(16)):
        x,y=polar(29.0,t)
        h=33.28-hit(T["Bowl"],XC+x,y,33.28,(0,0,-1))
        catch_depth.append(V["Bowl"]["hi_mm"][2]-h)
    check(min(catch_depth)>10.3 and max(catch_depth)<15.2,f"Concentric open shell reservoir has genuine depth {catch_depth}")
    brace=[]
    for y in (-2.1,0.,2.09):
        for z in (110.41,112.53,114.30):
            a=-7.1+hit(T["Forge"],-7.1,y,z,(1,0,0))
            g=2.1-hit(T["Guide"],2.1,y,z,(-1,0,0))
            brace.append(g-a)
    check(.87<min(brace) and max(brace)<1.31,
          f"Cast terminal actually seats into outside of nut guide, never the center bore {brace}")
    fits=[]
    ma=[]
    fe=[]
    for d in (0.,-4.08,-8.57,-12.71,-DRIVE_TRAVEL):
        rotation=d*math.tau/PITCH
        for z in (102.9,106.91,110.22,113.28,116.42,119.22,121.04):
            for j in range(20):
                t=(j+.33)*math.tau/20
                va,vb=polar(1.,t)
                ma1,mb1=polar(1.,t-rotation)
                bore=hit(T["Guide"],XC,0,z,(va,vb,0))
                screw=hit(T["Screw"],XC,0,z-d,(ma1,mb1,0))
                fits.append(bore-screw)
                ma.append(screw)
                fe.append(bore)
    check(.324<min(fits)<.399 and max(fits)<.458 and min(ma)<5.94 and 7.32<max(ma)<7.38
          and 1.37<max(fe)-min(fe)<1.49,
          f"Actual matched right-hand threads have both depth and positive clearance over stroke {min(fits),max(fits)}")
    pitch=[]
    for offset in (.072,.157,.235,.517,.611):
        radii=[]
        for j in range(4):
            h=104.0+PITCH*(j+offset)
            r=hit(T["Screw"],XC,0,h,(1,0,0))
            radii.append(r)
        pitch.append(max(radii)-min(radii))
    check(max(pitch)<.011,f"Identical crest/root geometry recurs at 5.2 mm, not a cosmetic stripe {pitch}")
    press_seats=[]
    wing_seats=[]
    for j in range(16):
        t=(j+.17)*math.tau/16
        x,y=polar(3.85,t)
        x+=XC
        p=81.1-hit(T["Ram"],x,y,81.1,(0,0,-1))
        s=80.24+hit(T["Screw"],x,y,80.24,(0,0,1))
        press_seats.append(s-p)
        screw_top=144.39-hit(T["Screw"],x,y,144.39,(0,0,-1))
        bottom=143.71+hit(T["Wing"],x,y,143.71,(0,0,1))
        wing_seats.append(bottom-screw_top)
    handle_gap=V["Wing"]["lo_mm"][2]-DRIVE_TRAVEL-max(V[k]["hi_mm"][2] for k in ("Forge","Guide"))
    check(max(map(abs,press_seats+wing_seats))<.024 and 3.06<handle_gap<3.21,
          "Cap and pressure pad seat and the rotating grip clears the fixed frame through stroke")
    R=19.15
    nominal=0.
    for j in range(20):
        r=j*.86
        for h in range(12):
            a=(h+.31)*math.tau/12
            x,y=polar(r,a)
            z=35-hit(T["Anvil"],XC+x,y,35,(0,0,-1))
            nominal=max(nominal,z+math.sqrt(R*R-r*r))
    approach=[]
    for j in range(18):
        r=j*.68
        for h in range(12):
            a=(h+.31)*math.tau/12
            x,y=polar(r,a)
            z=70+hit(T["Ram"],XC+x,y,70,(0,0,1))
            shell=nominal+math.sqrt(R*R-r*r)
            approach.append(z-shell)
    down=min(approach)
    nut_floor=35-hit(T["Anvil"],XC,0.,35,(0,0,-1))
    rise=nominal-R-nut_floor
    check(43.55<nominal<43.85 and .125<rise<.32 and 9.0<down<11.2 and down<DRIVE_TRAVEL-4.5,
          f"A typical walnut fits into the cup and is reached by gentle screw travel {nominal,down}")
    return dict(dimensions_mm=[round(v,4) for v in dims],mesh_parts=V,
                proof=dict(thread_pitch_mm=PITCH,geometric_screw_stroke_mm=DRIVE_TRAVEL,
                           tested_indexed_thread_fit_rays=len(fits),
                           thread_radial_clearance_mm=[round(min(fits),4),round(max(fits),4)],
                           male_thread_radius_range_mm=[round(min(ma),4),round(max(ma),4)],
                           pitch_repetition_radius_error_max_mm=round(max(pitch),5),
                           handle_guide_min_axial_clearance_mm=round(handle_gap,4),
                           useful_catcher_depth_mm=[round(min(catch_depth),4),round(max(catch_depth),4)],
                           nominal_walnut_diameter_mm=38.3,nominal_nut_centre_mm=round(nominal,4),
                           nominal_nut_bottom_above_cup_centre_mm=round(rise,4),
                           first_nominal_walnut_contact_travel_mm=round(down,4)),
                limitations="Geometric drive, capture and nut envelope only; no force, shell fracture, material durability or food-contact certification.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h133-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H133 QA",json.dumps(q),flush=True)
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


def shell_mat():
    M=plain("Temporary dry English walnut shell",(.349,.187,.080),.747)
    nt=M.node_tree
    sh=nt.nodes["Principled BSDF"]
    base=nt.nodes.new("ShaderNodeTexNoise")
    base.inputs["Scale"].default_value=7.8
    base.inputs["Detail"].default_value=5.9
    base.inputs["Roughness"].default_value=.74
    high=nt.nodes.new("ShaderNodeTexNoise")
    high.inputs["Scale"].default_value=52.1
    high.inputs["Detail"].default_value=4.4
    high.inputs["Roughness"].default_value=.75
    colors=nt.nodes.new("ShaderNodeValToRGB")
    colors.color_ramp.elements[0].position=.17
    colors.color_ramp.elements[0].color=(.153,.060,.024,1)
    colors.color_ramp.elements[1].position=.85
    colors.color_ramp.elements[1].color=(.533,.297,.128,1)
    nt.links.new(base.outputs["Fac"],colors.inputs["Fac"])
    nt.links.new(colors.outputs["Color"],sh.inputs["Base Color"])
    rise=nt.nodes.new("ShaderNodeBump")
    rise.inputs["Strength"].default_value=.44
    rise.inputs["Distance"].default_value=.00137
    nt.links.new(base.outputs["Fac"],rise.inputs["Height"])
    bump=nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value=.60
    bump.inputs["Distance"].default_value=.00048
    nt.links.new(rise.outputs["Normal"],bump.inputs["Normal"])
    nt.links.new(high.outputs["Fac"],bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"],sh.inputs["Normal"])
    return M

def witness_nut(Z,m):
    M=Mesh();P=[[(XC,0,Z-19.15)]]
    for j in range(1,81):
        a=-math.pi*.5+math.pi*j/81
        A=math.cos(a)
        ring=[]
        for i in range(160):
            t=i*math.tau/160
            ridge=(.36*math.cos(11*t+.55*math.sin(7*a))+
                   .25*math.sin(23*t+.77*math.cos(9*a))+.16*math.sin(39*t-11*a))
            seam=.52*abs(math.cos(t+.32))**24*(.40+.60*A)
            ribs=.88*math.cos(2*t+.74)*A+.36*math.cos(5*t-.53)*A
            r=(18.50+ribs+ridge+seam)*A*(1.+.08*math.sin(a))
            x,y=polar(r,t)
            h=Z+19.15*math.sin(a)+.32*math.sin(5*t+.23)*A**3
            ring.append((XC+x,y,h))
        P.append(ring)
    P.append([(XC,0,Z+19.15)])
    M.add(P)
    M.put("Temporary English walnut seated in cracking chamber",m)

def working_pose(sc,proof):
    d=-proof["first_nominal_walnut_contact_travel_mm"]+.52
    a=d*math.tau/PITCH
    for k in ("Screw","Wing"):
        o=part(sc,k)
        o.location=(.001*XC*(1.-math.cos(a)),-.001*XC*math.sin(a),.001*d)
        o.rotation_euler.z=a
    part(sc,"Ram").location.z=.001*d
    witness_nut(proof["nominal_nut_centre_mm"],shell_mat())


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,q=audit(out,mode,record=False)
    if view=="use":
        working_pose(scene,q["actual_fit"]["proof"])

    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00007))
    bpy.context.object.data.materials.append(plain("Temporary warm ochre-grey studio paper",(.129,.134,.108),.86))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.166,-.211,.278),29,.261,.165,(1,.943,.854)),
        ((.151,.143,.239),20,.216,.124,(.907,.954,1)),
        ((.128,-.164,.116),6.9,.129,.095,(1,.951,.894))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((-.009,0,.070))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((-.006,0,.074),(-.137,-.242,.125),.263),
        "detail": ((-.012,-.005,.068),(-.109,-.171,.111),.174),
        "use": ((-.011,-.004,.068),(-.144,-.239,.122),.254),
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
        orient=orient @ Quaternion((0,0,1),math.radians(3.9))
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
    scene.view_settings.exposure=-1.24
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h133-render-",dir=out) as tmpdir:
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
    print("H133 PNG SAVED",dest,flush=True)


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

# END H133 RECIPE

# END H133 RECIPE

# END H133 RECIPE
