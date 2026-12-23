"""H190 | 'Quiet Draw': manual bottle-preserving vacuum pump.
Original smoked olive pump body, walnut yoke, true chamber and inlet,
a six-window piston and separate valve-equipped reusable bottle stopper.
The stroke is an editable shape key in the native and exported model.
Bottle only stages use. No vacuum, pressure, leakage, food safety, shelf
life, or universal bottle compatibility claims.
https://us.vacuvin.com/products/original-stainless-steel-wine-saver-2-stoppers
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

ASSET="H190"
N=240
TRAVEL=34.74
LIFT=249.18
MOVES=("Piston","CupSeal","Rod","Grip")
ROLES=("Barrel","Cuff","Guide","Piston","CupSeal","Rod","Grip","Intake","Flap","Stopper","Poppet")
MATS=("H190 olive gray powder coat","H190 brushed champagne steel","H190 quiet walnut oil","H190 warm charcoal rubber")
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
    x,y=u[None,:],u[:,None];t=math.tau
    cloud=.55*np.sin(t*(4.29*x-6.71*y))+.26*np.cos(t*(9.71*x+10.46*y))
    grit=.52*np.sin(t*(202.29*x+156.13*y))+.31*np.cos(t*(373.41*x-174.11*y))
    spun=.48*np.cos(t*(163.37*y+17.93*x+.24*cloud))+.35*np.sin(t*(452.11*y+5.99*x))
    curl=.48*np.sin(t*(1.73*x-2.18*y))+.29*np.cos(t*(4.6*x-1.15*y))
    ring=.56*np.cos(t*(76.42*x+1.61*y+.58*curl))+.24*np.sin(t*(149.15*x-12.94*y))
    dot=np.clip(.61*np.cos(t*(188.*x+73.51*y))+.553*np.sin(t*(320.91*x-155.93*y))-.843,0.,1.)
    def mat(i,c,r,h,f,me=0.):
        p=material(out,MATS[i],np.array(c,dtype=np.float32)*(1.+f[...,None]),r,h,71.)
        w=p.node_tree.nodes["Principled BSDF"]
        w.inputs["Metallic"].default_value=me
        w.inputs["Coat Weight"].default_value=.149
        w.inputs["Coat Roughness"].default_value=.391
        return p
    olive=mat(0,(.184,.228,.146),.437+.044*cloud+.05*grit,.0067*(.51*grit+.31*dot),.113*cloud+.064*grit-.162*dot,.154)
    nickel=mat(1,(.404,.343,.248),.329+.055*spun+.035*cloud,.0051*(.65*spun+.21*grit),.053*cloud+.046*spun,.91)
    wood=mat(2,(.232,.106,.055),.426+.071*ring+.052*dot,.0143*(.48*ring+.21*curl-.68*dot),.183*ring+.117*curl-.31*dot)
    seal=mat(3,(.071,.068,.052),.628+.047*cloud+.047*grit,.0073*(.53*grit+.51*dot),.152*cloud+.061*grit-.104*dot)
    return olive,nickel,wood,seal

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
            bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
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
    print("H189 built; audit both formats and render",flush=True)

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
def rad(r,t):
    return r*math.cos(t),r*math.sin(t)

def ease(a):
    a=min(1.,max(0.,a));return a*a*(3.-2.*a)

def lathe(P,n=N,q=None,center=(0.,0.)):
    t=[j*math.tau/n for j in range(n)]
    x,y=center;m=Mesh()
    m.add([[(x,y,z)] if not r else
           [(x+r0*math.cos(a),y+r0*math.sin(a),z) for a in t
            for r0 in ((r if q is None else q(r,z,a)),)] for r,z in P],bool(P[0][0]))
    return m

def barrel():
    P=((14.61,14.66),(15.12,14.40),(16.99,14.40),(18.34,14.64),(19.43,15.41),
       (19.87,16.57),(19.99,18.48),(19.78,21.32),(19.41,24.89),(19.28,29.20),
       (19.37,35.71),(19.54,40.30),(19.67,48.14),(19.71,55.99),(19.64,64.07),
       (19.56,74.53),(19.49,83.75),(19.49,91.16),(19.39,98.18),(19.16,103.02),
       (18.88,105.49),(18.23,107.07),(17.11,107.84),(15.96,107.93),(15.19,107.80),
       (14.72,107.47),(14.35,106.75),(14.15,105.62),(14.08,104.22),(14.05,101.63),
       (14.01,98.10),(13.95,93.18),(13.95,86.44),(13.95,78.78),(13.95,71.32),
       (13.95,63.33),(13.95,55.50),(13.95,48.93),(13.95,43.16),(13.95,37.92),
       (13.92,36.59),(13.71,35.67),(13.21,34.92),(12.30,34.46),(11.05,34.15),
       (9.44,33.92),(7.11,33.74),(5.10,33.58),(4.14,33.55),(3.91,33.39),
       (3.83,33.11),(3.83,32.16),(3.59,31.90),(2.74,31.77),(2.74,30.43),(3.07,29.28),(3.62,28.74),
       (6.64,28.64),(9.10,28.48),(11.11,28.02),(12.58,27.27),(13.78,26.12),
       (14.16,25.02),(14.37,23.13),(14.47,20.64),(14.49,18.49),(14.49,16.42))
    def scallop(r,z,a):
        f=ease((r-14.5)/4.1)*ease((z-19.4)/18.0)*ease((106.-z)/23.5)
        return r+f*(.81*math.cos(3*a+.35)+.16*math.cos(6*a-.8))
    return lathe(P,q=scallop)

def cuff():
    return lathe(((19.89,15.88),(20.02,15.69),(20.46,15.67),(20.84,15.78),
       (21.06,16.08),(21.14,16.64),(21.18,17.29),(21.18,18.81),(21.13,19.72),
       (20.92,20.29),(20.59,20.54),(20.24,20.59),(20.04,20.43),
       (20.03,20.11),(20.13,19.30),(20.20,18.19),(20.18,17.34),(20.06,16.54)),192)

def guide():
    return lathe(((3.68,99.61),(4.03,99.28),(6.81,99.27),(9.18,99.34),(11.92,99.63),
        (13.50,99.83),(13.72,100.11),(13.75,101.31),(13.76,102.61),
        (13.80,104.29),(13.94,105.31),(14.08,105.80),(14.68,106.37),
        (14.88,106.90),(14.81,107.44),(14.47,107.96),(13.98,108.22),(13.02,108.30),
        (6.62,108.47),(4.26,108.48),(3.92,108.32),(3.70,108.04),(3.68,107.63),(3.68,101.96)),192)

def ported_piston():
    n=192;m=Mesh()
    z0,z1=43.64,46.98
    rr=(0.,2.96,5.02,6.35,6.87,7.22,7.81,8.61,9.40,10.06,10.61,11.22,12.12,12.54,12.87)
    def row(r,z):
        return [((r*math.cos(j*math.tau/n)),(r*math.sin(j*math.tau/n)),z) for j in range(n)] if r else [(0.,0.,z)]
    T=[m.loop(row(r,z1)) for r in rr];B=[m.loop(row(r,z0)) for r in rr]
    holes=[14+j*32 for j in range(6)]
    OMIT=[j%n for i in holes for j in range(i-5,i+6)]
    lo,hi=4,10
    for i in range(len(T)-1):
        omit=OMIT if lo<=i<hi else ()
        m.join(T[i],T[i+1],omit)
        m.join(B[i+1],B[i],omit)
    rim=[m.loop(row(r,z)) for r,z in ((13.02,46.75),(13.06,46.46),(13.06,44.22),(13.00,43.88))]
    p=[T[-1]]+rim+[B[-1]]
    for a,b in zip(p,p[1:]):m.join(a,b)
    for a in holes:
        indices=[j%n for j in range(a-5,a+7)]
        def border(K):
            return ([K[lo][j] for j in indices]+[R[indices[-1]] for R in K[lo+1:hi]]
                    +[K[hi][j] for j in reversed(indices)]+[R[indices[0]] for R in reversed(K[lo+1:hi])])
        outer,inner=border(T),border(B)
        m.join(outer,inner)
    used=sorted({i for p in m.f for i in p});d={i:n for n,i in enumerate(used)}
    m.v=[m.v[i] for i in used];m.f=[tuple(d[i] for i in reversed(p)) for p in m.f]
    return m

def piston_seal():
    return lathe(((12.998,43.77),(13.21,43.61),(13.48,43.61),(13.60,43.77),(13.66,44.15),
       (13.73,44.59),(13.739,45.41),(13.69,46.04),(13.56,46.43),(13.36,46.69),
       (13.16,46.72),(13.02,46.58),(13.091,46.29),(13.099,45.61),(13.099,44.48)),192)

def rod():
    return lathe(((0.,46.49),(1.58,46.49),(2.19,46.51),(2.82,46.66),(3.18,46.89),
       (3.41,47.22),(3.41,48.18),(3.407,51.11),(3.406,55.68),(3.406,63.11),
       (3.406,75.62),(3.406,88.26),(3.406,98.39),(3.407,102.68),(3.406,110.79),
       (3.406,116.98),(3.407,123.11),(3.403,126.88),(3.318,127.30),(3.004,127.58),
       (2.26,127.70),(0.,127.71)),128)

def handle():
    m=Mesh();Q=[]
    for x,w,h,z in ((-31.26,2.02,2.03,126.93),(-30.72,4.06,3.65,126.78),(-29.21,5.62,4.64,126.48),
        (-26.63,6.58,5.33,126.12),(-23.29,7.10,5.40,125.91),(-19.54,7.05,5.34,125.86),
        (-15.13,6.81,5.31,126.01),(-9.71,6.37,5.28,126.27),(-5.18,6.12,5.31,126.40),
        (0.,6.11,5.33,126.40),(5.18,6.12,5.31,126.40),(9.71,6.37,5.28,126.27),
        (15.13,6.81,5.31,126.01),(19.54,7.05,5.34,125.86),(23.29,7.10,5.40,125.91),
        (26.63,6.58,5.33,126.12),(29.21,5.62,4.64,126.48),(30.72,4.06,3.65,126.78),(31.26,2.02,2.03,126.93)):
        Q.append([(x,w*math.cos(t),z+h*math.sin(t)+.16*math.cos(2*t)) for t in
                  (j*math.tau/48 for j in range(48))])
    m.add(Q);return m

def intake():
    return lathe(((2.04,30.09),(2.42,29.99),(2.60,30.09),(2.63,30.34),(2.63,31.86),
       (2.68,32.20),(3.05,32.39),(3.65,32.52),(3.75,32.79),(3.71,33.15),
       (3.39,33.37),(2.60,33.37),(2.21,33.27),(2.04,32.93)),128)

def flap():
    return lathe(((0.,33.73),(1.21,33.73),(1.53,33.78),(1.88,33.95),(2.28,34.22),
       (2.604,34.51),(2.69,34.76),(2.52,35.00),(2.08,35.09),(1.41,35.17),
       (1.08,35.43),(.84,35.68),(.60,35.86),(0.,35.90)),128)

def stopper():
    return lathe(((2.68,.12),(4.67,.12),(6.78,.172),(7.92,.30),(8.33,.64),(8.66,1.20),
       (8.79,2.16),(8.80,3.62),(9.18,4.02),(9.40,4.38),(9.37,4.84),(9.12,5.16),
       (8.83,5.33),(8.84,6.68),(9.30,7.13),(9.47,7.51),(9.43,7.94),(9.12,8.34),
       (8.86,8.54),(8.88,9.72),(9.36,10.17),(9.52,10.57),(9.48,11.00),(9.10,11.35),
       (8.91,11.48),(8.99,12.86),(9.42,13.36),(9.62,13.99),(10.20,14.67),
       (11.69,14.90),(12.67,15.17),(13.12,15.69),(13.38,16.49),
       (13.45,17.46),(13.48,19.44),(13.51,21.37),(13.61,23.24),(13.54,24.45),
       (13.27,25.01),(12.84,25.34),(11.26,25.54),(8.31,25.52),(5.41,25.43),
       (3.69,25.34),(3.19,25.22),(2.83,24.88),(2.72,24.40),(2.68,22.91),(2.68,19.11),
       (2.67,15.82),(2.67,11.73),(2.68,8.09),(2.68,4.02),(2.68,1.34)),192)

def poppet():
    return lathe(((0.,21.53),(.98,21.53),(1.43,21.64),(1.60,21.94),(1.59,22.88),
       (1.61,23.40),(1.93,23.82),(2.21,24.16),(2.30,24.46),(2.30,24.70),
       (2.45,25.02),(2.47,25.49),(2.40,25.84),(2.25,26.03),(1.67,26.19),(.83,26.24),(0.,26.25)),128)

def moving_edit(o):
    o.shape_key_add(name="Basis")
    q=o.shape_key_add(name="PULL__34_74mm")
    for p in q.data:p.co.z+=.001*TRAVEL
    q.value=0.
    o["geometric_pull_mm"]=TRAVEL

def product(root,out):
    a,m,w,g=pbr(root,out)
    for k,q,c,title in (
        ("Barrel",barrel(),a,"dry hand pump housing with actual chamber and low inlet throat"),
        ("Cuff",cuff(),g,"independent fit indicator cuff"),
        ("Guide",guide(),m,"real upper shaft bore and satin landing"),
        ("Piston",ported_piston(),m,"six actual relief windows in one ported piston"),
        ("CupSeal",piston_seal(),g,"true annular working piston cup"),
        ("Rod",rod(),m,"continuous pressure stroke shaft"),
        ("Grip",handle(),w,"comfortable walnut T palm grip"),
        ("Intake",intake(),m,"true central intake bore"),
        ("Flap",flap(),g,"independently sculpted intake membrane"),
        ("Stopper",stopper(),g,"removable reusable triple-rib bottle closure and actual bore"),
        ("Poppet",poppet(),m,"separate withdrawable stopper center valve"),
    ):
        o=q.put(k+" | "+title,c,lambda _,x,y,z,p,me:(.5+x*9.64+z*.37,.3+y*12.16+z*4.73))
        if k in MOVES:moving_edit(o)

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
          export_extras=True,export_morph=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H190 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==12 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Twelve packed 2K olive, steel, walnut and elastomer maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS]
        check(len(tex)==4 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual embedded enamel, metal, walnut and seal PBR diffuse, roughness and normal")
        check(sum("weights" in m for m in doc["meshes"])==4,"Exactly four synchronously traveling morphs")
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
def motion(sc):
    for k in ROLES:
        o=part(sc,k)
        s=o.data.shape_keys
        if k not in MOVES:
            check(s is None,"Unexpected motion key "+k);continue
        check(s is not None and len(s.key_blocks)==2,k+" has real editable draw stroke")
        a,b=s.key_blocks
        check(abs(b.value)<1.e-7,k+" compressed pose")
        q=o.matrix_world.to_3x3()
        delta=[(q@(v.co-u.co))*1000 for u,v in zip(a.data,b.data)]
        check(len(delta)==len(o.data.vertices) and all(abs(d.x)<.0002 and abs(d.y)<.0002 and
              abs(d.z-TRAVEL)<.0015 for d in delta),k+" follows exact positive shaft translation")

def fit(sc):
    T={k:surface(part(sc,k)) for k in ROLES}
    Q={k:v for k,(_,v) in T.items()}
    tor={"Barrel","Cuff","Guide","Intake","CupSeal","Stopper"}
    for k,p in Q.items():
        correct=-10 if k=="Piston" else 0 if k in tor else 2
        check(p["bodies"]==1 and p["euler"]==correct,k+" real continuous permitted topology")
    B,G,P,C,R,I,F,S,Y=(T[k][0] for k in
        ("Barrel","Guide","Piston","CupSeal","Rod","Intake","Flap","Stopper","Poppet"))
    U,D=(0.,0.,1.),(0.,0.,-1.)
    gap=[];guide=[];well=[];lower=[];sv=[];ports=0;flow=0;stop=[];cuff_gap=[];branch=0
    for j in range(50):
        a=.038+j*math.tau/50.;x,y=rad(1.,a)
        v,rv=(x,y,0.),(-x,-y,0.)
        for j0 in range(12):
            k0=TRAVEL*j0/11
            for z in (44.56,45.69):
                h=hit(B,0.,0.,z+k0,v)
                c=16.5-hit(C,16.5*x,16.5*y,z,rv)
                check(.198<h-c<.282,"Coaxial annular piston cup clears the real cylinder on full travel")
                gap.append(h-c)
            for z in (100.51,103.41,107.05):
                q=hit(G,0.,0.,z,v)
                rd=7.-hit(R,7.*x,7.*y,z-k0,rv)
                check(.245<q-rd<.299,"Rod stays guided over the full active stroke")
                guide.append(q-rd)
        for z in (16.81,20.43,23.93,25.16):
            receiver=hit(B,0.,0.,z,v)
            stopr=16.-hit(S,16.*x,16.*y,z,rv)
            check(.525<receiver-stopr<1.89,"Actual pump cup centers detachable stopper")
            stop.append(receiver-stopr)
        for z in (30.51,31.44,32.89,33.09):
            ip=hit(B,0.,0.,z,v)
            pp=6.21-hit(I,6.21*x,6.21*y,z,rv)
            check(.076<ip-pp<1.29,f"Fitted actual intake seat at {z}: {ip-pp:.6f}")
            well.append(ip-pp)
        for r in (.102,.98,1.83):
            q=(r*x,r*y,27.1)
            check(clear(I,q,U,7.15),"Genuine lower intake air port")
            flow+=1
        for z in (16.37,17.7,19.25):
            inside=hit(T["Cuff"][0],0.,0.,z,v)
            outside=25.-hit(B,25.*x,25.*y,z,rv)
            check(.147<inside-outside<.405,"Reversible exterior cuff actually clears the outer barrel")
            cuff_gap.append(inside-outside)
        start=(1.72*x,1.72*y,27.1)
        elbow=(1.72*x,1.72*y,33.62)
        last=(4.46*x,4.46*y,33.62)
        for K in (B,I,F):
            check(clear(K,start,U,6.52) and clear(K,elbow,v,2.74) and clear(K,last,U,8.67),
                  "A continuous inlet path routes around separate molded membrane before the piston")
        branch+=1
        for r in (2.51,2.59):
            q=(r*x,r*y,-.51)
            check(clear(S,q,U,27.39) and clear(Y,q,U,27.39),"An actual passage around the raised stopper valve")
            flow+=2
        for r in (4.51,6.12,10.91):
            mid=40.-hit(B,r*x,r*y,40.,D)
            check(33.42<mid<34.2,"Bottom of cylinder is a genuine working wall")
            lower.append(mid)
        for r in (1.21,1.70):
            zF=30.01+hit(F,r*x,r*y,30.01,U)
            check(zF>33.66,f"Separate warm rubber membrane under clearance from intake: {zF:.5f}")
            sv.append(zF)
    for k in range(6):
        a=(.5+14+k*32)*math.tau/192
        for d in (-.036,0.,.036):
            x,y=rad(1.,a+d)
            for r in (7.14,7.72,8.43,9.13,9.82,10.34):
                check(clear(P,(r*x,r*y,42.),U,7.8),"Exhaust window physically traverses piston plate")
                ports+=1
        x,y=rad(8.48,a+.264)
        check(not clear(P,(x,y,42.),U,7.8),"Full webs maintain the six distinct windows")
    rr=[hit(B,0.,0.,h,(0.,1.,0.)) for h in (41.19,47.52,57.82,68.39,77.17,82.49)]
    capacity=math.pi*(sum(r*r for r in rr)/len(rr))*TRAVEL/1000.
    return dict(parts=Q,draw_stroke_mm=TRAVEL,nominal_geometric_displacement_ml=round(capacity,5),
                actual_piston_window_paths=ports,combined_air_route_witness_paths=flow,
                continuous_inlet_branch_paths=branch,exterior_cuff_clearance_mm_min=round(min(cuff_gap),6),
                cylinder_seal_radial_gap_mm_min=round(min(gap),6),top_rod_guidance_gap_mm_min=round(min(guide),6),
                actual_detachable_stopper_receiver_gap_mm_min=round(min(stop),6),
                inlet_mount_clearance_mm_min=round(min(well),6))

def bottle():
    return lathe(((0.,6.18),(15.42,5.66),(21.31,4.39),(25.72,2.62),(29.06,.98),(31.82,.23),
       (34.89,.14),(36.21,.48),(37.35,1.29),(37.89,3.29),(38.12,6.08),(38.22,11.28),
       (38.39,21.93),(38.44,49.68),(38.45,78.09),(38.38,106.83),(38.29,136.11),
       (38.12,154.78),(37.91,168.96),(37.33,177.94),(35.83,185.03),(33.33,191.81),
       (29.84,198.28),(25.63,204.11),(21.79,210.21),(19.16,216.61),(17.38,222.81),
       (16.27,229.61),(15.51,238.32),(15.18,245.47),(14.93,252.61),(14.81,256.90),
       (14.94,259.19),(14.98,261.22),(14.91,262.60),(14.69,263.14),(14.21,263.57),
       (13.57,263.62),(11.39,263.62),(10.67,263.50),(10.21,263.19),(9.91,262.69),
       (9.84,261.47),(9.84,257.05),(9.84,251.18),(9.92,247.53),(10.21,241.01),
       (10.73,234.02),(11.54,227.10),(13.07,219.57),(15.21,213.61),(18.37,207.06),
       (22.70,200.08),(27.54,193.54),(31.27,186.37),(33.39,179.21),(34.63,169.02),
       (35.12,154.56),(35.24,133.56),(35.29,107.17),(35.34,79.27),(35.37,52.36),
       (35.38,27.91),(35.13,15.02),(34.29,9.85),(32.63,8.01),(29.71,8.12),
       (23.93,8.49),(17.87,9.10),(0.,9.49)),240)

SHOTS={
    "hero":((.002,.001,.065),(.132,-.191,.088),.194),
    "detail":((.013,-.009,.027),(.110,-.124,.111),.101),
    "use":((.000,.002,.321),(.163,-.205,.093),.304),
    "mechanism":((.000,-.005,.084),(.118,-.151,.113),.274),
}

def stage_pose(sc,view):
    if view in ("use","mechanism"):
        for k in MOVES:part(sc,k).data.shape_keys.key_blocks[-1].value=1.
    if view=="detail":
        for k in ("Stopper","Poppet"):
            o=part(sc,k);o.matrix_world=Matrix.Translation((.036,-.012,0.))@o.matrix_world
    if view=="mechanism":
        for k in ("Barrel","Cuff"):part(sc,k).hide_render=True
    if view=="use":
        for k in ROLES:
            o=part(sc,k);o.matrix_world=Matrix.Translation((0.,0.,LIFT*.001))@o.matrix_world
        glass=plain("TMP smoky travel bottle without label",(.214,.248,.146),.181)
        sh=glass.node_tree.nodes["Principled BSDF"];sh.inputs["Transmission Weight"].default_value=.683
        sh.inputs["IOR"].default_value=1.468
        bottle().put("TMP opened geometric bottle witness",glass)

def audit(out,mode,record=True):
    sc=load(out,mode)
    motion(sc)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h190-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H190 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.094,.077,.056),.836))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    extra=.227 if view=="use" else 0.
    for loc,power,sx,sy,tint in (
        ((-.186,-.169,.209),24.71,.153,.141,(1,.940,.859)),
        ((.161,.158,.259),23.81,.162,.187,(.908,.949,1)),
        ((.128,-.156,.098),5.16,.128,.149,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=(loc[0],loc[1],loc[2]+extra))
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.004,-.007,.334) if view=="use" else (.001,-.004,.071))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.18
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h190-render-",dir=out) as tmpdir:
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
    print("H190 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use","mechanism"),nargs="?",default="hero")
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


# END H190 RECIPE
