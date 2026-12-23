"""H191 | 'Orchard Float': dedicated soda layering spoon.
A real open receiving petal and shallow continuous downhill U guide
feed a wide asymmetric convex wall-directed spoon back. Not an
ordinary stirring/measuring spoon or a container's spout. Original
warm-satin bronze-toned steel and inset mellow cherry thumb pad.
Glass, separated soda colors and illustrative stream are temporary
scene props; no real pouring, food contact or layering guarantee.
https://vacuvin.com/en-eu/products/bar-spoon-stainless-steel-copy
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
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ASSET="H191"
ROLES=("Guide","Thumb")
MATS=("H191 warm satin brushed metal","H191 oiled shortgrain cherry")
DROP=(-28.33,-.70,78.21)
LEAN=math.radians(-51.8)
REFERENCE=(-125.54,1.71,2.14)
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
    a=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=a[None,:],a[:,None];t=math.tau
    cloud=.55*np.cos(t*(4.08*x+5.94*y))+.25*np.sin(t*(11.71*x-7.11*y))
    polish=.51*np.sin(t*(219.1*y+6.2*x+.248*cloud))+.34*np.cos(t*(462.62*y+15.21*x))
    grit=.47*np.sin(t*(293.71*x+211.17*y))+.28*np.cos(t*(380.17*x-131.42*y))
    drift=.64*np.sin(t*(2.1*x+3.31*y))+.34*np.sin(t*(5.11*x-1.29*y))
    ring=.59*np.cos(t*(72.3*y+2.63*x+.62*drift))+.31*np.cos(t*(159.98*y+8.98*x))
    pore=np.clip(.62*np.cos(t*(285.4*y+8.33*x))+.48*np.sin(t*(151.1*y-31.41*x))-.77,0.,1.)
    s=material(out,MATS[0],np.array((.413,.348,.270),dtype=np.float32)*
          (1+(.071*polish+.049*grit+.073*cloud)[...,None]),.337+.042*polish+.045*cloud,
          .0061*(.68*polish+.22*grit),68.)
    q=s.node_tree.nodes["Principled BSDF"];q.inputs["Metallic"].default_value=.938
    q.inputs["Coat Weight"].default_value=.153
    q.inputs["Coat Roughness"].default_value=.345
    wood=material(out,MATS[1],np.array((.316,.142,.069),dtype=np.float32)*
         (1+(.237*ring+.093*drift+.11*cloud-.28*pore)[...,None]),.422+.058*ring+.043*pore,
         .0122*(.61*ring-.81*pore+.23*grit),69.)
    q=wood.node_tree.nodes["Principled BSDF"]
    q.inputs["Coat Weight"].default_value=.197
    q.inputs["Coat Roughness"].default_value=.381
    return s,wood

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
    def put(self,role,M,uv_fn=None,interior=None):
        me=bpy.data.meshes.new(ASSET+" "+role)
        V=[tuple(t*.001 for t in p) for p in self.v]
        me.from_pydata(V,[],self.f)
        check(not me.validate(),role+" has bad indexing")
        me.update()
        me.materials.append(M)
        if interior is not None:
            material,first=interior
            me.materials.append(material)
            for p in me.polygons:
                if p.index>=first:
                    p.material_index=1
        uv=me.uv_layers.new(name="Molded satin, rounded skirt, and lifting tabs")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for i in p.loop_indices:
                q=V[me.loops[i].vertex_index]
                x,y,z=q
                ix=me.loops[i].vertex_index
                uv.data[i].uv=uv_fn(ix,x,y,z,p,me) if uv_fn else (.5+x*4.,.5+(y+.17*z)*8.)
        b=bmesh.new()
        try:
            b.from_mesh(me)
            # The strip plus caps has exact analytic outward winding.
            # Do not let automatic recalc reinterpret the thin U profile.
            if not role.startswith("Guide |"):
                bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
            b.normal_update()
            if role.startswith(("Guide |","Thumb |")):
                check(b.calc_volume(signed=True)>0,role+" authored outward solid")
            b.to_mesh(me)
        finally:
            b.free()
        ob=bpy.data.objects.new(me.name,me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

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
    print("H191 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K rose bronze and wool maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual embedded bronze metal and wool PBR diffuse, roughness and normal")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only intended product meshes")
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
        check(bool(ob.data.uv_layers),ob.name+" missing UV layer")
        check(bm.calc_volume(signed=True)>0,ob.name+" nonpositive signed solid volume")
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
def ease(a):
    q=min(1.,max(0.,a));return q*q*(3.-2.*q)

def rad(r,t):
    return r*math.cos(t),r*math.sin(t)

P=((-126.10,.26,1.71,2.129,-.11,.70),(-125.61,1.94,1.72,2.156,-.18,.74),
   (-124.72,4.75,1.69,2.192,-.38,.82),(-123.17,7.94,1.63,2.262,-.64,.89),
   (-121.37,10.32,1.49,2.304,-.84,.94),(-118.78,12.78,1.36,2.424,-1.05,.99),
   (-115.44,14.04,1.14,2.551,-1.19,1.02),(-111.88,14.11,.94,2.641,-1.28,1.08),
   (-107.63,13.83,.77,2.827,-1.31,1.13),(-103.66,12.61,.47,3.055,-1.23,1.14),
   (-99.81,10.52,.09,3.271,-1.14,1.15),(-95.32,8.39,-.31,3.543,-.81,1.17),
   (-90.33,6.41,-.56,3.887,-.42,1.19),(-84.78,4.88,-.71,4.239,.084,1.22),
   (-80.32,3.98,-.80,4.618,.75,1.29),(-75.16,3.31,-.84,4.969,1.19,1.33),
   (-67.07,3.04,-.86,5.570,1.40,1.36),(-55.03,2.91,-.69,6.580,1.38,1.38),
   (-40.51,2.90,-.39,7.811,1.34,1.38),(-28.55,2.88,-.09,8.806,1.36,1.37),
   (-13.10,2.91,.09,10.241,1.37,1.36),(3.08,2.90,.29,11.822,1.37,1.35),
   (17.32,2.93,.35,13.253,1.36,1.34),(32.28,2.96,.19,14.787,1.38,1.33),
   (47.76,3.14,-.08,16.453,1.41,1.31),(57.08,3.57,-.39,17.541,1.60,1.29),
   (63.86,4.47,-.57,18.329,2.08,1.24),(69.75,6.31,-.65,19.098,2.66,1.20),
   (74.59,8.36,-.58,19.752,3.13,1.17),(79.48,10.12,-.38,20.429,3.42,1.15),
   (84.88,10.81,-.13,21.135,3.69,1.13),(89.63,10.19,.27,21.806,3.62,1.13),
   (94.67,8.51,.56,22.492,3.25,1.14),(99.51,6.77,.70,23.128,2.78,1.17),
   (103.22,5.87,.72,23.726,2.19,1.21),(107.67,5.32,.63,24.277,1.27,1.24),
   (113.47,5.38,.47,24.770,.64,1.27),(120.01,5.72,.41,25.191,.47,1.26),
   (126.54,5.80,.42,25.528,.435,1.24),(132.98,5.27,.43,25.821,.45,1.21),
   (136.47,3.84,.44,25.958,.47,1.19),(138.41,1.59,.45,26.041,.40,1.16),
   (139.03,.31,.46,26.072,.33,1.11))

def properties(x):
    if x<=P[0][0]:return P[0][1:]
    if x>=P[-1][0]:return P[-1][1:]
    for j in range(len(P)-1):
        A,B=P[j],P[j+1]
        if x<=B[0]:break
    dx=B[0]-A[0];f=(x-A[0])/dx
    F=f*f*(3.-2.*f);C=f*(1.-f)**2;D=f*f*(f-1.)
    def slope(k,i):
        if k==0:return (P[1][i]-P[0][i])/(P[1][0]-P[0][0])
        if k>=len(P)-1:return (P[k][i]-P[k-1][i])/(P[k][0]-P[k-1][0])
        s=(P[k+1][i]-P[k][i])/(P[k+1][0]-P[k][0])
        t=(P[k][i]-P[k-1][i])/(P[k][0]-P[k-1][0])
        return 2.*s*t/(s+t) if s*t>0. else 0.
    return tuple(a*(1.-F)+b*F+dx*(slope(j,k)*C+slope(j+1,k)*D)
                 for k,(a,b) in enumerate(zip(A[1:],B[1:]),1))

def top(x,u):
    w,y,z,h,d=properties(x)
    p=abs(u)
    asym=.28*ease((-x-89.)/26.)*(u**3)
    wax=.044*ease((-x-91.)/26.)*math.sin(9.62*u+.117*x)*ease(p/.38)
    return z+h*(.53*p*p+.47*p**6)+asym+wax

def guide():
    m=Mesh();R=[]
    H=sorted(set([p[0] for p in P]+[-125.80+j*.816 for j in range(325)]))
    H=[h for i,h in enumerate(H) if i==0 or h-H[i-1]>.059]
    U=[-1.+j*2./32 for j in range(33)]
    for x in H:
        w,y,z,h,d=properties(x)
        w0=.93*w
        A=[(x,y+w0*u,top(x,.93*u)) for u in U]
        F=[]
        for j in range(1,6):
            t=j*math.pi/6.
            F.append((x,y+w0+.07*w*math.sin(t),top(x,.93)+.5*d*(math.cos(t)-1.)))
        B=[(x,y+w0*u,top(x,.93*u)-d) for u in reversed(U)]
        L=[]
        for j in range(5,0,-1):
            t=j*math.pi/6.
            L.append((x,y-w0-.07*w*math.sin(t),top(x,-.93)+.5*d*(math.cos(t)-1.)))
        R.append((A+F+B+L)[::-1])
    loop=[m.loop(q) for q in R]
    for a,b in zip(loop,loop[1:]):m.join(a,b)
    # Both end rings are thin, slightly nonconvex cross sections. A fan
    # from the mean point draws overlapping triangles outside this strip.
    # Pair top/bottom at equal y, then close each convex rolled lip.
    cross=[]
    for j in range(32):
        a,b,c,d=j,j+1,69-j,70-j
        cross.extend(((a,b,c),(a,c,d)))
    for side in (tuple(range(32,39)),tuple(range(70,76))+(0,)):
        cross.extend((side[0],side[j],side[j+1]) for j in range(1,len(side)-1))
    for q,sgn in ((loop[0],-1),(loop[-1],1)):
        original=q[::-1]
        for f in cross:
            oriented=f if sgn<0 else f[::-1]
            m.flat.add(len(m.f))
            m.f.append(tuple(original[i] for i in oriented))
    return m

def thumb():
    m=Mesh();R=[]
    for j in range(69):
        f=j/68.
        x=109.71+26.51*f
        w,y,z,h,d=properties(x)
        a=.57+.43*math.sin(math.pi*f)**.68
        side=w*(.56*a)
        if j in (0,68):side*=.63
        def row(t):
            u=side*math.cos(t)/w
            k=(1.+math.sin(t))*.5
            return x,y+w*u,top(x,u)+.129+(1.98+.44*math.sin(math.pi*f))*a*k
        R.append([row(j*math.tau/48) for j in range(48)])
    m.add(R);return m

def product(root,out):
    a,b=pbr(root,out)
    guide().put("Guide | one open receiving petal, continuous U track, and convex wall diffuser",a,
                lambda _,x,y,z,p,me:(.52+x*3.23+z*.47,.48+y*19.18+z*3.18))
    thumb().put("Thumb | inlaid mellow cherry resting pad at the safe dry heel",b,
                lambda _,x,y,z,p,me:(.39+(x-.109)*20.11+z*.58,.38+y*109.7+z*17.9))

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
    print("H191 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K rose bronze and wool maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual embedded bronze metal and wool PBR diffuse, roughness and normal")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only intended product meshes")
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
        check(bool(ob.data.uv_layers),ob.name+" missing UV layer")
        check(bm.calc_volume(signed=True)>0,ob.name+" nonpositive signed solid volume")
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
    A,Q=surface(part(sc,"Guide"));W,F=surface(part(sc,"Thumb"))
    check(Q["bodies"]==F["bodies"]==1 and Q["euler"]==F["euler"]==2,"One true continuous thin formed spreader and one closed thumb piece")
    U,D=(0.,0.,1.),(0.,0.,-1.)
    z=[];neck=[];petal=[];fan=[];th=[];hand=[]
    for j in range(91):
        x=-120.72+2.401*j
        w,y,h,a,_=properties(x)
        Z=36.22-hit(A,x,y,36.22,D)
        z.append(Z)
        for k in (-.55,0.,.55):
            yy=y+k*w
            p=34.-hit(A,x,yy,34.,D)
            q=-2.2+hit(A,x,yy,-2.2,U)
            check(.81<p-q<1.405,f"True closed shell thickness at {x:.5f}: {p-q:.5f}")
            th.append(p-q)
        if -72.<x<59.4:
            for s in (-1.,1.):
                r=(36.2-hit(A,x,y+s*.791*w,36.2,D))-Z
                check(.527<r<.846,"Longitudinal track remains a real open concave U-profile")
                neck.append(r)
        if 75.0<x<94.67:
            for s in (-1.,1.):
                r=36.4-hit(A,x,y+s*.86*w,36.4,D)-Z
                check(1.57<r<2.49,"Flared upper receiving petal geometrically has higher edges")
                petal.append(r)
        if -119.9<x<-98.23:
            for s in (-1.,1.):
                r=Z-(36.3-hit(A,x,y+s*.80*w,36.3,D))
                check(.238<r<1.044,f"Lower spoon convex spreader at {x:.5f}: {r:.6f}")
                fan.append(r)
    fall=[b-a for a,b in zip(z,z[1:])]
    check(min(fall)>.050 and z[-1]-z[0]>19.8,f"Uninterrupted downhill flow track on the posed utensil rest: {min(fall):.6f}, {z[-1]-z[0]:.6f}")
    for x in (111.23,116.51,121.38,126.69,132.91,135.08):
        w,y,h,a,thickness=properties(x)
        for c in (-.21,.032,.21):
            yy=y+w*c
            M=33.21-hit(A,x,yy,33.21,D)
            Z=19.23+hit(W,x,yy,19.23,U)
            check(.119<Z-M<.249,f"Wood pad genuinely fitted without crossing the tool: {Z-M:.5f}")
            hand.append(Z-M)
    return dict(parts={"Guide":Q,"Thumb":F},nominal_mouth_guide_slope_fall_mm=round(z[-1]-z[0],6),
                verified_track_cross_sections=len(z),true_shell_thickness_mm=[round(min(th),5),round(max(th),5)],
                narrow_u_guide_depth_mm=[round(min(neck),5),round(max(neck),5)],
                inlet_petal_raised_rail_mm=[round(min(petal),5),round(max(petal),5)],
                lower_diffuser_convex_mm=[round(min(fan),5),round(max(fan),5)],
                cherry_inset_mount_clearance_mm=[round(min(hand),6),round(max(hand),6)])

def lathe_prop(P,mat,name,n=192,f=None):
    m=Mesh();Q=[]
    for r,z in P:
        if not r:Q.append([(0.,0.,z)]);continue
        R=[]
        for t in (j*math.tau/n for j in range(n)):
            p=r if f is None else f(r,z,t)
            R.append((*rad(p,t),z))
        Q.append(R)
    m.add(Q)
    return m.put(name,mat)

def glass_model(glass):
    return lathe_prop(((0.,.23),(21.96,.23),(28.54,.256),(31.69,.37),(33.24,.651),(34.24,1.94),
        (34.75,3.88),(34.83,6.72),(34.94,13.55),(35.14,25.22),(35.48,38.47),(35.72,53.67),
        (35.91,71.06),(36.11,86.54),(36.26,99.35),(36.37,113.32),(36.47,118.38),(36.44,120.56),
        (36.21,121.14),(35.83,121.43),(35.20,121.44),(34.87,121.04),(34.74,120.39),
        (34.65,118.08),(34.61,112.15),(34.49,101.18),(34.37,88.35),(34.21,74.47),
        (34.08,58.47),(33.85,43.88),(33.60,29.28),(33.24,16.89),(32.93,10.87),
        (32.52,8.47),(31.98,7.56),(30.92,7.02),(28.85,6.94),(24.16,6.94),(13.24,6.92),(0.,6.92)),
        glass,"TMP handblown high soda glass",240,
        lambda r,z,t:r+.13*ease(r/23.)*(.73*math.cos(6*t+.53)+.31*math.cos(13*t)))

def dyes(inner_lo,inner_hi,foil):
    lathe_prop(((0.,7.06),(24.1,7.06),(30.66,7.58),(31.31,10.49),(32.25,15.97),
        (32.63,27.86),(32.83,31.21),(32.67,31.59),(32.12,31.73),(31.77,31.75),(0.,31.72)),
        inner_lo,"TMP dark berry soda bottom layer")
    lathe_prop(((0.,31.73),(31.24,31.75),(32.82,31.77),(32.94,32.11),(33.48,46.31),
        (33.59,60.61),(33.73,72.01),(33.75,75.38),(33.66,76.14),(33.42,76.39),
        (32.71,76.49),(23.69,76.45),(11.19,76.40),(0.,76.40)),
        inner_hi,"TMP warm pale soda upper layer")
    # Tiny thin response bubbles remain temporary. Mesh true spheres, no billboards.
    m=Mesh()
    for j in range(37):
        t=(j*2.39996+1.03)%math.tau
        R=21.71+9.84*(.5+.5*math.sin(j*1.74+.75))
        x,y=rad(R,t);z=35.03+38.40*(.5+.5*math.sin(j*1.36+.724))
        n=.159+.57*(.5+.5*math.sin(j*6.23+.241))**2
        Q=[[(x,y,z-n)]]
        for i in range(1,10):
            a=math.pi*i/10.
            Q.append([(x+n*math.sin(a)*math.cos(b),y+n*math.sin(a)*math.sin(b),z-n*math.cos(a))
                      for b in (j*math.tau/16 for j in range(16))])
        Q.append([(x,y,z+n)])
        m.add(Q)
    m.put("TMP individual tiny carbonation bubbles",foil)

def transformation():
    return (Matrix.Translation(tuple(.001*v for v in DROP))@Matrix.Rotation(LEAN,4,"Y")@
            Matrix.Translation(tuple(-.001*v for v in REFERENCE)))

def stream(mat):
    P=transformation();Q=[];m=Mesh()
    for j in range(171):
        f=j/170
        x=87.57-211.78*f
        w,y,z,h,d=properties(x)
        u=.13*math.sin(math.pi*f*1.7)*ease((x+114.)/33.)
        z=top(x,u)+.224
        x,y,z=P@Vector((x*.001,(y+u*w)*.001,z*.001))
        rad0=.252+.207*ease((f-.76)/.23)+.061*math.sin(11.3*f)**2
        Q.append([(x*1000.,y*1000.+rad0*math.cos(a),z*1000.+rad0*math.sin(a)) for a in
                  (k*math.tau/16 for k in range(16))])
    m.add([r[::-1] for r in Q]);m.put("TMP illustrated gentle stream in actual spoon channel",mat)

def scenery():
    glass=plain("TMP clean cooler glass",(.931,.962,.979),.088)
    s=glass.node_tree.nodes["Principled BSDF"]
    s.inputs["Transmission Weight"].default_value=.962;s.inputs["IOR"].default_value=1.46
    rose=plain("TMP dark warm soda layer",(.442,.078,.111),.22)
    amber=plain("TMP pale warm soda layer",(.746,.522,.262),.231)
    sheen=plain("TMP light carbonation pinlights",(.797,.731,.577),.225)
    for me,b in ((rose,.551),(amber,.509),(sheen,.371)):
        s=me.node_tree.nodes["Principled BSDF"]
        s.inputs["Transmission Weight"].default_value=b;s.inputs["IOR"].default_value=1.333
    glass_model(glass);dyes(rose,amber,sheen);stream(amber)

SHOTS={
    "hero":((.005,.000,.016),(.012,-.204,.232),.318),
    "detail":((-.103,.001,.006),(.018,-.099,.120),.072),
    "use":((.055,.006,.157),(.200,-.234,.127),.424),
    "entry":((.082,.000,.024),(.075,-.095,.143),.076),
}

def stage_pose(sc,view):
    if view=="use":
        M=transformation()
        for k in ROLES:
            ob=part(sc,k);ob.matrix_world=M@ob.matrix_world
        scenery()

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h191-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H191 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.074,.061,.054),.847))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    extra=.119 if view=="use" else 0.
    for loc,power,sx,sy,tint in (
        ((-.162,-.174,.237),22.06,.204,.139,(1,.940,.859)),
        ((.165,.162,.266),21.92,.231,.157,(.908,.949,1)),
        ((.138,-.157,.105),4.36,.158,.167,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=(loc[0],loc[1],loc[2]+extra))
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.054,-.007,.144) if view=="use" else (.001,-.004,.011))-ob.location).to_track_quat("-Z","Y").to_euler()
    focus,delta,scale=SHOTS[view]
    aim,pos=Vector(focus),Vector(delta)
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.002
    orient=(aim-camera.location).to_track_quat("-Z","Y")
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
    scene.cycles.max_bounces=12
    scene.cycles.transmission_bounces=9
    scene.render.resolution_x=size
    scene.render.resolution_y=round(size*.75)
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=-1.11
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h191-render-",dir=out) as tmpdir:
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
    print("H191 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use","entry"),nargs="?",default="hero")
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


# END H191 RECIPE
