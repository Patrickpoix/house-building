"""H177 | 'Sunday Churn': countertop hand-crank ice cream maker.
Original compact clay enamel housing with independently lifting pre-freeze
bowl, transparent lid, keyed direct crank, opposed swept scrapers and folding
vanes. One geometrically checked hand-turn display position. The machine
does not represent an active compressor or a certified freezer.
https://doc.formadore.co.uk/catalog/cuisipro/2022%20_Browne%20_Cuisipro.pdf
https://www.lehmans.com/products/immergood-amish-ice-cream-freezer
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

ASSET="H177"
TURN=math.radians(48.0)
N=204
ROLES=("Case","Grips","Foot","Seat","Bowl","Lid","Shaft","Dasher","Fins","Crank","Knob")
MATS=("H177 circular satin stainless","H177 oiled warm cherry","H177 clay pink enamel","H177 pale tea clear lid","H177 oatmeal scraper polymer","H177 warm olive friction sleeve")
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
    a=.51*np.sin(t*(5.24*x-8.3*y))+.34*np.cos(t*(8.27*x+6.56*y))
    metal=.62*np.sin(t*(354.7*x+2.83*y+.29*a))+.21*np.cos(t*(647.4*x-7.8*y))
    grit=.47*np.sin(t*(201.4*x-185.3*y))+.34*np.cos(t*(367*x+243.7*y))
    wood=.51*np.cos(t*(41.77*x+1.58*y+.78*a))+.34*np.sin(t*(91.28*x+4.11*y))
    pores=(.5+.5*np.sin(t*(178.1*x+5.11*y+.51*a)))**12
    steel=material(out,MATS[0],np.array((.482,.463,.426),dtype=np.float32)*(1+(.041*a+.032*metal+.026*grit)[...,None]),
                   .371+.042*metal+.028*a,.008*(.53*metal+.21*grit),83.)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.84
    oak=material(out,MATS[1],np.array((.375,.169,.075),dtype=np.float32)*(1+(.18*wood+.119*a-.124*pores)[...,None]),
                 .471+.043*wood+.057*pores,.0103*(.34*wood-.21*pores+.18*grit),78.)
    oak.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.16
    moss=plain(MATS[2],(.385,.161,.120),.435)
    moss.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.23
    glass=plain(MATS[3],(.944,.889,.800),.125)
    sh=glass.node_tree.nodes["Principled BSDF"]
    sh.inputs["Transmission Weight"].default_value=1.
    sh.inputs["IOR"].default_value=1.47
    paddle=plain(MATS[4],(.528,.418,.274),.483)
    mat=plain(MATS[5],(.146,.183,.107),.646)
    return steel,oak,moss,glass,paddle,mat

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
        uv=me.uv_layers.new(name="Circular satin steel and cherry grain UV")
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












def ring_z(r,z,n=N,peak=0.):
    return [((r+peak*math.cos(8*t))*math.cos(t),(r+peak*math.cos(8*t))*math.sin(t),z)
            for t in (i*math.tau/n for i in range(n))] if r else [(0.,0.,z)]

def rounded_z(x,r,z,p=.62,n=N):
    return [(x+r*math.copysign(abs(math.cos(t))**p,math.cos(t)),
             r*math.copysign(abs(math.sin(t))**p,math.sin(t)),z)
             for t in (i*math.tau/n for i in range(n))]

def turned(x,y,z):
    c,s=math.cos(TURN),math.sin(TURN)
    return (x*c-y*s,x*s+y*c,z)

def rotation_key(o):
    if o is not None:
        o.shape_key_add(name="Basis")
        s=o.shape_key_add(name="Turn hand crank")
        for a,b in zip(o.data.vertices,s.data):
            b.co=turned(*a.co)
        s.value=0.

def shell(enamel,wood,grip):
    m=Mesh()
    P=((2.33,0.),(2.33,84.28),(2.75,87.46),(4.14,90.89),(6.62,93.68),(10.92,95.11),
       (17.64,96.37),(28.12,96.69),(52.38,97.36),(82.04,97.96),(108.61,98.24),(123.73,97.71),
       (137.48,96.21),(145.61,94.61),(148.72,93.34),(149.48,92.12),(149.54,89.92),
       (149.37,87.69),(148.91,86.99),(147.88,86.88),(140.33,87.06),(124.42,88.01),
       (112.74,88.12),(87.43,88.01),(45.11,87.16),(24.08,86.52),(16.89,84.33),
       (12.04,81.11),(8.77,76.03),(8.21,69.59),(8.12,0.))
    m.add([ring_z(r,z,peak=.14 if 40.<z<124. else 0.) for z,r in P])
    m.put("Case | enamel double-surface housing with actual deep open recess",enamel)
    m=Mesh()
    P=((.08,79.23),(.08,88.12),(.51,90.28),(1.18,91.41),(2.67,91.69),(3.45,91.52),
       (4.02,90.92),(4.21,88.58),(4.12,81.01),(3.57,79.50))
    m.add([ring_z(r,z) for z,r in P],close=True)
    m.put("Foot | continuous rounded olive counter-contact ring",grip)
    m=Mesh()
    P=((8.18,61.79),(8.18,76.36),(8.61,76.97),(9.38,77.14),(10.55,76.90),
       (11.94,74.44),(12.63,67.25),(12.64,64.72),(12.52,62.94),(11.89,61.75),(10.23,61.67))
    m.add([ring_z(r,z) for z,r in P],close=True)
    m.put("Seat | low fitted bowl support ring",grip)
    m=Mesh()
    for q in (-1.,1.):
        P=[]
        for y,rx,rz in ((6.72,12.5,17.36),(7.22,13.37,18.40),(7.60,18.99,23.81),(6.58,20.44,24.42),
                        (0.,20.90,24.91),(-6.55,20.44,24.42),(-7.60,18.99,23.81),(-7.22,13.37,18.40),
                        (-6.72,12.5,17.36)):
            P.append([(q*(112.50+rx*math.cos(t)),y,108.56+rz*math.sin(t)+1.81*math.cos(t)) for t in
                      (i*math.tau/148 for i in range(148))])
        m.add(P if q>0. else P[::-1],close=True)
    m.put("Grips | two open cherry side handholds ease steadying and lift",wood,
          lambda _,x,y,z,p,me:(.49+y*16.64+x*5.13,.42+z*5.19+x*1.92))

def freezing_bowl(steel):
    m=Mesh()
    P=((12.64,0.),(12.64,66.15),(13.12,71.82),(14.21,75.62),(16.52,79.67),(22.44,82.19),
       (29.10,83.27),(37.10,84.27),(52.19,84.94),(83.29,85.08),(112.28,85.11),(134.41,84.93),
       (146.63,84.64),(149.48,84.71),(150.21,85.96),(150.73,87.88),(151.85,88.46),
       (153.29,88.49),(154.01,87.71),(154.27,86.58),(154.28,80.96),(153.77,79.21),
       (151.77,78.83),(148.11,78.55),(138.08,78.35),(111.84,78.13),(77.51,78.08),
       (54.28,77.99),(39.88,77.46),(30.31,75.53),(25.82,72.90),(22.60,67.99),
       (20.87,61.46),(20.17,50.06),(20.09,0.))
    m.add([ring_z(r,z) for z,r in P])
    m.put("Bowl | independently lifting thick canister with true service cavity",steel,
          lambda _,x,y,z,p,me:(.48+x*3.67+y*6.27+.37*z,.39+z*4.56+y*1.24))

def clear_lid(glass):
    m=Mesh()
    P=((6.23,154.07),(6.29,155.81),(6.32,161.29),(6.72,163.87),(7.23,165.49),
       (8.61,166.23),(10.73,165.96),(12.53,164.78),(15.42,163.53),
       (25.76,163.33),(42.72,162.98),(58.98,162.23),(73.46,161.79),(86.10,161.03),
       (88.85,160.89),(90.41,160.21),(91.13,158.75),(91.12,155.04),(90.91,152.58),
       (90.72,150.60),(90.06,149.72),(89.24,149.70),(88.89,150.30),(88.88,153.12),
       (88.59,154.89),(87.81,156.18),(85.83,156.75),(71.31,157.36),(56.52,157.94),
       (41.83,158.21),(24.98,158.48),(15.81,158.80),(12.21,158.52),(11.44,156.61),
       (10.39,154.43),(8.14,153.94))
    m.add([ring_z(r,z) for r,z in P],close=True)
    m.put("Lid | lightly tinted see-through dome with true central and rim seat openings",glass)
def shaft(steel):
    m=Mesh()
    P=((23.83,0.,0),(23.83,3.19,0),(24.84,4.13,0),(29.22,4.31,0),
       (34.14,4.69,0),(134.77,4.69,0),(137.76,5.12,0),(142.68,5.65,0),
       (153.27,5.65,0),(155.47,5.68,0),(158.81,5.67,0),(163.51,5.49,0),
       (165.81,5.27,0),(167.05,5.21,1),(178.77,5.21,1),(180.04,4.81,1),(180.04,0.,0))
    m.add([rounded_z(0.,r,z) if k else ring_z(r,z) for z,r,k in P])
    rotation_key(m.put("Shaft | through bearing stem terminating in square drive",steel))

def stirrer(pale):
    m=Mesh()
    A=((4.32,34.81,3.24,3.27),(14.41,31.98,3.65,3.78),(31.33,31.18,3.49,4.46),
       (49.37,30.01,3.12,4.73),(61.31,30.76,2.91,4.41),(67.43,34.41,2.73,4.39),
       (71.84,40.58,2.04,4.31),(73.85,47.17,2.04,4.32),(74.76,59.36,2.00,4.52),
       (75.13,82.24,1.77,4.32),(75.18,104.14,1.72,4.06),(74.86,119.23,1.93,3.94),
       (73.19,130.58,2.36,4.01),(68.85,135.09,2.81,4.36),(60.55,136.61,3.13,4.41),
       (45.07,137.37,3.62,4.29),(29.07,139.16,3.62,4.28),(13.09,140.02,3.40,3.86),
       (4.41,139.86,3.17,3.03))
    for i in range(2):
        P=[]
        for j,(r,z,w,d) in enumerate(A):
            q=A[max(0,j-1)];s=A[min(len(A)-1,j+1)]
            dy=s[1]-q[1];dx=s[0]-q[0];b=math.hypot(dx,dy)
            a=i*math.pi+.18+(z-27.01)*.0059;c,sn=math.cos(a),math.sin(a)
            Q=[]
            for t in (k*math.tau/76 for k in range(76)):
                u=r-w*dy/b*math.cos(t)
                v=d*math.sin(t)
                Q.append((c*u-sn*v,sn*u+c*v,z+w*dx/b*math.cos(t)))
            P.append(Q)
        m.add(P)
    rotation_key(m.put("Dasher | two complete curved wall-scraping rails on common keyed stem",pale))
    m=Mesh()
    A=((40.17,4.04,52.34,3.14),(42.57,4.06,54.72,3.76),(47.31,4.01,55.25,4.54),
       (60.91,3.94,55.96,5.77),(75.20,3.89,56.83,7.00),(90.06,3.84,58.61,7.19),
       (107.33,3.91,59.42,6.25),(119.54,4.06,59.20,5.12),(128.22,4.09,57.20,3.88),
       (132.72,4.16,54.31,3.36),(133.53,4.18,51.11,3.00))
    for i in range(2):
        P=[]
        for z,l,h,w in A:
            a=math.pi*i+.571+(z-40.17)*.0084;c,s=math.cos(a),math.sin(a)
            Q=[]
            for t in (k*math.tau/96 for k in range(96)):
                r=.50*(h+l)+.50*(h-l)*math.copysign(abs(math.cos(t))**.68,math.cos(t))
                q=w*math.copysign(abs(math.sin(t))**1.39,math.sin(t))*(.82+.28*math.cos(t))
                Q.append((c*r-s*q,s*r+c*q,z))
            P.append(Q)
        m.add(P)
    rotation_key(m.put("Fins | two separately swept folding fins inside the scraper envelope",pale))

def handle(steel,wood):
    m=Mesh()
    P=((182.73,0.,0),(182.73,4.72,0),(181.44,5.43,1),(167.34,5.44,1),
       (166.41,5.65,1),(166.41,13.28,0),(166.78,14.67,0),(167.78,15.77,0),
       (170.10,16.12,0),(177.38,16.16,0),(181.71,15.49,0),(183.12,13.68,0),
       (183.69,10.14,0),(183.88,0.,0))
    m.add([rounded_z(0.,r,z) if k else ring_z(r,z) for z,r,k in P])
    A=((10.34,176.60,7.81,4.98),(14.79,177.33,8.52,5.56),(21.66,178.94,8.32,5.33),
       (32.16,180.48,7.28,4.41),(49.38,181.26,6.83,4.00),(69.63,181.46,6.62,3.90),
       (85.14,181.99,7.09,4.08),(95.47,182.13,7.41,4.23),(101.29,182.21,6.71,4.21),
       (105.30,182.51,5.19,3.89),(106.72,182.61,3.12,3.0),(106.93,182.65,0.,0.))
    m.add([[(x,u*math.cos(t),z+v*math.sin(t)) for t in (j*math.tau/124 for j in range(124))]
           if u else [(x,0.,z)] for x,z,u,v in A])
    X=101.76
    P=((181.61,0.),(181.61,4.72),(182.48,5.18),(185.57,5.16),(186.22,4.48),
       (198.91,4.40),(199.49,4.14),(199.49,0.))
    m.add([[(X+x,y,z) for x,y,z in ring_z(r,s,n=108)] for s,r in P])
    rotation_key(m.put("Crank | bent offset handle with true keyed blind drive socket",steel))
    m=Mesh()
    P=((204.22,0.),(204.22,4.74),(203.01,5.003),(188.29,5.028),(186.43,5.34),(186.43,8.03),
       (187.15,10.47),(188.98,12.65),(193.21,15.12),(199.34,16.96),(205.30,17.81),
       (211.60,17.40),(216.31,15.72),(219.13,12.16),(220.77,7.74),(221.15,3.81),(221.23,0.))
    m.add([[(X+x,y,z) for x,y,z in ring_z(r,s,n=136)] for s,r in P])
    rotation_key(m.put("Knob | oiled cherry grip with real bored spindle socket",wood,
                       lambda _,x,y,z,p,me:(.42+y*13.65+x*2.64,.46+z*6.03+y*.55)))

def product(root,out):
    steel,wood,enamel,glass,pale,grip=pbr(root,out)
    shell(enamel,wood,grip);freezing_bowl(steel);clear_lid(glass)
    shaft(steel);stirrer(pale);handle(steel,wood)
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
    print("H177 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K satin steel and cherry")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        animated=[o for o in doc["nodes"] if o["name"].split(" ")[1] in ("Shaft","Dasher","Fins","Crank","Knob")]
        check(len(animated)==5 and all(any(len(p.get("targets",[]))==1 for p in doc["meshes"][o["mesh"]]["primitives"])
                                     for o in animated),"Local GLB retains the aligned hand-turn endpoint")
        tex=[m for m in doc["materials"] if m["name"] in MATS[:2]]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual turned metal and walnut microtexture inputs")
        clear_mat=[m for m in doc["materials"] if m["name"]==MATS[3]]
        check(len(clear_mat)==1 and clear_mat[0].get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0.)>.95,
              "GLB preserves optically transmissive lid material")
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
def world(o):
    return [tuple(1000.*v for v in (o.matrix_world@u.co)) for u in o.data.vertices]

def check_key(o):
    K=o.data.shape_keys
    check(K and len(K.key_blocks)==2,"Separate edited native and GLB turn keys")
    a,b=K.key_blocks[0],K.key_blocks[1]
    check(abs(b.value)<1.e-5,"Physical assembly exported in parked orientation")
    for v,q in zip(a.data,b.data):
        h=tuple(1000.*u for u in (o.matrix_world@v.co))
        k=tuple(1000.*u for u in (o.matrix_world@q.co))
        check(max(abs(c-d) for c,d in zip(k,turned(*h)))<.009,"True synchronized 48-degree direct drive")
    return len(a.data)

def fit(sc):
    D={k:surface(part(sc,k)) for k in ROLES}
    for k,(_,s) in D.items():
        n={"Grips":2,"Crank":3,"Dasher":2,"Fins":2}.get(k,1)
        e=0 if k in ("Grips","Foot","Lid","Seat") else 2*n
        check(n==s["bodies"] and e==s["euler"],f"{k}: actual closed topology")
    C,B,L,Q,A,H,K=[D[k][0] for k in ("Case","Bowl","Lid","Seat","Shaft","Crank","Knob")]
    up,down=(0,0,1),(0,0,-1)
    case_throat=[hit(C,0.,0.,z,(1,0,0)) for z in (43.21,51.73,68.31,96.76,121.3,140.13,148.66)]
    # Conservative measured throat: installed canister stays inside it at
    # every lift height once the independent lid is removed.
    free=[x for x,y,z in world(part(sc,"Bowl")) if z<=149.55]
    head=min(case_throat)-max(free)
    check(1.19<head<2.22,"Prefreeze bowl is truly removable through supporting case")
    for z in (14.42,17.62,22.23,29.87,33.61,41.33):
        case=hit(C,0.,0.,z,(1,0,0))
        can=100.-hit(B,100.,0.,z,(-1,0,0))
        check(case-can>2.42,"Lower canister clears the tapered outer housing before lift")
    inner=[hit(B,0.,0.,z,(1,0,0)) for z in (38.78,59.84,80.61,102.13,118.7,135.08,151.15)]
    check(77.19<min(inner)<77.32 and max(inner)>78.76,"Separate deeper service cavity follows true thick bowl")
    floor=153.2-hit(B,0.,0.,153.2,down)
    seat=15.-hit(Q,65.98,.02,15.,down)
    bottom=10.43+hit(B,65.98,.02,10.43,up)
    check(abs(floor-20.09)<.017 and abs(seat-bottom)<.024,"Independent canister rests on a real bearing seat")
    cap=0.
    for z in (20.87+(i+.5)*87.31/89 for i in range(89)):
        r=hit(B,0.,0.,z,(0,1,0))
        cap+=math.pi*r*r*87.31/89/1000.
    check(1510.<cap<1730.,"Measured geometric usable freezing chamber below working head")
    check(clear(L,(0.,0.,145.2),up,23.1),"A true shaft port through transparent lid")
    d1=hit(L,0.,0.,158.28,(1,0,0));d2=hit(A,0.,0.,158.28,(1,0,0))
    check(.61<d1-d2<.72,"Real circular shaft-guide clearance")
    lid_ring=hit(L,0.,0.,152.87,(0,1,0))
    b_ring=101.0-hit(B,0.,101.,152.87,(0,-1,0))
    check(.36<lid_ring-b_ring<.44,"Lid rim fits the independently removable freezing bowl")
    G=[]
    for i in range(24):
        t=i*math.tau/24+.026
        d=(math.cos(t),math.sin(t),0.)
        a=hit(A,0.,0.,174.6,d);b=hit(H,0.,0.,174.6,d)
        check(.181<b-a<.261,"Crank blind squared socket fits the solid mechanical shaft key")
        G.append(b-a)
    core=160.1+hit(H,0.,0.,160.1,up)
    tip=194.-hit(A,0.,0.,194.,down)
    check(2.65<core-tip<2.72,"True square drive rises into a blind load-bearing socket")
    st=101.76
    radius=hit(K,st,0.,192.51,(0,1,0))
    pin=hit(H,st,0.,192.51,(0,1,0))
    check(.54<radius-pin<.60,"Free-turning cherry grip around a distinct vertical crank pin")
    pts=world(part(sc,"Dasher"))+world(part(sc,"Fins"))
    separation=[]
    for x,y,z in pts[::11]:
        r=math.hypot(x,y)
        near=hit(B,0.,0.,z,(1,0,0)) if z>20.2 else 0.
        check(z>25.5 and near-r>.61,"Dasher and folding fin sweep fully clears true canister at any angle")
        separation.append(near-r)
    check(min(separation)<2.3,"Working scraper edges reach the canister wall rather than merely the centre")
    count=sum(check_key(part(sc,k)) for k in ("Shaft","Dasher","Fins","Crank","Knob"))
    return dict(case_to_bowl_radial_removal_clearance_mm=round(head,5),actual_canister_floor_mm=round(floor,5),
                measured_chamber_to_normal_fill_line_ml=round(cap,4),real_lid_rim_clearance_mm=round(lid_ring-b_ring,5),
                true_shaft_guide_diameter_mm=round(2*d1,5),keyed_crank_min_clearance_mm=round(min(G),5),
                drive_socket_end_play_mm=round(core-tip,5),rotating_knob_radial_play_mm=round(radius-pin,5),
                full_dasher_sweep_clearance_mm=round(min(separation),5),geometric_turn_degrees=48.,
                editable_turn_vertices=count,parts={k:v for k,(_,v) in D.items()})
SHOTS={
    "hero":((.005,-.006,.111),(.173,-.251,.210),.392),
    "detail":((.080,-.030,.086),(.110,-.270,.197),.589),
    "drive":((.030,-.002,.164),(.173,-.227,.197),.312),
    "use":((.034,-.032,.079),(.155,-.246,.262),.426),
}

MOVES=("Shaft","Dasher","Fins","Crank","Knob")
def stage_pose(sc,view):
    if view=="drive":
        for k in MOVES:
            part(sc,k).data.shape_keys.key_blocks[1].value=1.
    elif view=="detail":
        a=Matrix.Translation((.186,.038,-.023))
        b=Matrix.Translation((.179,-.117,-.149))
        for k in ("Shaft","Dasher","Fins"):
            o=part(sc,k);o.matrix_world=a@o.matrix_world
        for k in ("Lid","Crank","Knob"):
            o=part(sc,k);o.matrix_world=b@o.matrix_world
    elif view=="use":
        for k in ("Lid",)+MOVES:
            part(sc,k).hide_render=True
        serving_stage()

def gelato_fill(mat):
    m=Mesh()
    P=((21.1,0.),(21.37,56.6),(23.93,64.16),(32.66,72.16),(54.22,77.18),
       (77.43,77.43),(112.07,77.51),(114.22,77.23),(115.58,71.13),(117.31,64.23),
       (117.7,53.21),(117.94,36.53),(118.34,22.53),(119.31,0.))
    L=[]
    for z,r in P:
        A=[]
        for t in (j*math.tau/192 for j in range(192)):
            k=min(1.,max(0.,(z-111.)/6.))
            a=r+(.26*math.sin(t*24.21+.25)+.15*math.cos(t*16.19))*k
            f=z+(1.48*math.sin(t*6.27+.17)+.52*math.sin(t*17.16-.43))*k
            A.append((a*math.cos(t),a*math.sin(t),f))
        L.append(A if r else [(0.,0.,z)])
    m.add(L)
    m.put("TMP pistachio gelato in removable freezer bowl",mat)

def serving_stage():
    gelato=plain("TMP pale moss pistachio gelato",(.500,.493,.250),.79)
    scoopmat=plain("TMP soft ivory-green gelato scoop",(.573,.545,.354),.745)
    bowl=plain("TMP muted blue small porcelain bowl",(.122,.180,.195),.448)
    crumb=plain("TMP toasted pistachio crumbles",(.304,.198,.081),.777)
    for m,sc,r in ((gelato,76.,.63),(scoopmat,91.,.60),(bowl,118.,.18)):
        n=m.node_tree.nodes;l=m.node_tree.links
        a=n.new("ShaderNodeTexNoise");a.inputs["Scale"].default_value=sc
        b=n.new("ShaderNodeBump");b.inputs["Strength"].default_value=r
        b.inputs["Distance"].default_value=.00056
        l.new(a.outputs["Fac"],b.inputs["Height"]);l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    gelato_fill(gelato)
    m=Mesh()
    cx,cy=139.61,-105.31
    P=((.09,0.),(.09,28.12),(.62,30.44),(2.95,32.38),(6.45,33.69),(10.43,38.43),
       (17.91,44.95),(28.22,49.23),(35.71,50.13),(38.78,50.34),(39.52,49.68),
       (39.68,47.63),(39.06,46.06),(35.81,45.33),(30.76,44.01),(23.62,40.66),
       (16.32,34.14),(12.31,28.79),(10.73,21.29),(10.28,0.))
    m.add([[(cx+x,cy+y,z) for x,y,z in ring_z(r,z,176)] for z,r in P])
    m.put("TMP little blue serving dish",bowl)
    m=Mesh()
    for j,(x,y,z,r) in enumerate(((cx-8.3,cy-5.2,33.14,25.61),(cx+12.33,cy+9.47,39.01,23.5))):
        P=[]
        for a in (k*math.pi/32 for k in range(33)):
            d=r*math.sin(a); h=z-r*.83*math.cos(a)
            Q=[]
            if d<1.e-4:P.append([(x,y,h)]);continue
            for t in (i*math.tau/96 for i in range(96)):
                v=d*(1.+.042*math.sin(7.4*t+2.3*a+j)+.022*math.cos(14.0*t-1.3*a+j))
                Q.append((x+v*math.cos(t),y+v*.87*math.sin(t),h+.79*math.sin(5*t-a)*math.sin(a)))
            P.append(Q)
        m.add(P)
    m.put("TMP two hand-served pistachio scoops",scoopmat)
    m=Mesh()
    for j in range(39):
        t=j*2.39996;q=math.sqrt((j+.29)/39.)
        x=cx+21.1*q*math.cos(t);y=cy+17.4*q*math.sin(t)
        z=53.+4.1*math.sin(.57*j)+4.7*math.cos(.28*j)
        r=.40+.86*((j*.6181+.07)%1.)**1.55
        m.add([[(x+u*r*math.cos(t),y+.71*u*r*math.sin(t),z+r*h+.12*u*.5*math.sin(7*t))
                for t in (k*math.tau/9 for k in range(9))] if u else [(x,y,z+r*h)]
               for h,u in ((0.,0.),(0.,.64),(.30,1.),(.81,.69),(1.1,0.))])
    m.put("TMP small pistachio pieces",crumb)

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h177-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H177 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00007
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary smoky chestnut counter",(.078,.057,.049),.83))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.221,-.294,.346),41.9,.246,.218,(1,.939,.859)),
        ((.267,.163,.348),26.7,.208,.169,(.911,.951,1)),
        ((.171,-.207,.181),8.9,.102,.183,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.011,-.023,.088))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.cycles.max_bounces=7
    scene.render.resolution_x=size
    scene.render.resolution_y=round(size*.75)
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=-1.19
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h177-render-",dir=out) as tmpdir:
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
    print("H177 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","drive","use"),nargs="?",default="hero")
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


# END H177 RECIPE
