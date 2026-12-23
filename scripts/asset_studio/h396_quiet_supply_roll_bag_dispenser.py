"""H396 | 'Quiet Supply': household coreless trash-bag roll dispenser.
Original sage standing housing, linen oat removable front plate, warm
feed lip and internal roll saddles. Independent loaded generic film
with a real transverse perforation row; not a waste bin or tissue box.
Model geometry only, no claimed tear force, dispensing rate, mounting
strength, film rating, or fit to any marketed roll.
Form and use precedents (no exact form, logos, or sizing copied):
https://youcopia.com/collections/cabinets/products/sinksuite-trash-bag-dispenser
https://punchout.medline.com/product/Trash-Bag-Dispensers/Trash-Liner-Dispensers/Z05-PF134226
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

ASSET="H396"
ROLES=("Case","Feet","Top","Face","Trim","Pulls","Saddles","Roll","Film")
MATS=("H396 smoky sage cast shell","H396 pale oatmeal enamel face","H396 toned copper throat",
      "H396 river stone grip pads","H396 folded mist charcoal bag film")
N=192
CZ=68.25
RY=20.
RZ=62.1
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
    p=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=p[None,:],p[:,None];t=math.tau
    c=.55*np.cos(t*(4.31*x+8.21*y))+.32*np.sin(t*(12.45*x-7.72*y))
    speck=.58*np.sin(t*(172.76*x+127.23*y))+.31*np.cos(t*(269.6*x-119.85*y))
    metal=.54*np.sin(t*(231.32*y+3.26*x))+.22*np.cos(t*(383.94*y-.18*c))
    wrinkles=.49*np.sin(t*(7.51*x-26.72*y+.22*c))+.24*np.cos(t*(11.71*x+78.47*y))
    def m(i,h,r,delta,md=0.,coat=.12):
        base=np.array(h,dtype=np.float32)*(1.+delta[...,None])
        skin=material(out,MATS[i],base,r,.010*(.64*speck+.28*c),52.)
        chip=skin.node_tree.nodes["Principled BSDF"]
        chip.inputs["Metallic"].default_value=md
        chip.inputs["Coat Weight"].default_value=coat
        return skin
    sage=m(0,(.148,.241,.190),.411+.042*c+.039*speck,.137*c+.091*speck,.13)
    oat=m(1,(.477,.348,.259),.435+.044*c+.033*speck,.107*c+.043*speck,.045)
    bronze=m(2,(.479,.341,.237),.301+.071*metal+.033*c,.119*metal+.057*c,.92,.21)
    dark=m(3,(.064,.061,.054),.592+.043*speck+.041*c,.108*c+.027*speck)
    film=m(4,(.196,.245,.219),.284+.059*wrinkles+.045*c,.152*wrinkles+.119*c,0.,.22)
    q=film.node_tree.nodes["Principled BSDF"];q.inputs["Transmission Weight"].default_value=.21
    q.inputs["IOR"].default_value=1.375
    return sage,oat,bronze,dark,film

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
        uv=me.uv_layers.new(name="Raked structural satin and inset contact grain")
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
            if not role.startswith("Comb |"):
                bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
            b.normal_update()
            if role.startswith(("Comb |","Handle |","Pads |","Pins |")):
                check(b.calc_volume(signed=True)>0,role+" requires outward product winding")
            b.to_mesh(me)
        finally:
            b.free()
        ob=bpy.data.objects.new(me.name,me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

def on_y(y,rx,rz,p,z0=CZ,n=N):
    if not rx:return [(0.,y,z0)]
    return [(rx*math.copysign(abs(math.cos(a))**p,math.cos(a)),y,
             z0+rz*math.copysign(abs(math.sin(a))**p,math.sin(a)))
            for a in (math.tau*j/n for j in range(n))]

def oval(x,y,z,rx,ry,p=.92,n=N):
    if not rx:return [(x,y,z)]
    return [(x+rx*math.copysign(abs(math.cos(a))**p,math.cos(a)),
             y+ry*math.copysign(abs(math.sin(a))**p,math.sin(a)),z)
            for a in (math.tau*j/n for j in range(n))]

def casing():
    m=Mesh()
    R=[(67.01,0.,0.,1.,CZ),(67.,111.07,55.1,.421,CZ),(66.92,123.42,59.09,.417,CZ),
       (65.59,128.12,63.35,.416,CZ),(62.84,131.04,64.97,.414,CZ),
       (57.29,132.66,65.51,.408,CZ),(33.8,133.14,65.47,.408,CZ),
       (-8.22,133.02,65.11,.410,CZ),(-39.14,132.72,64.85,.414,CZ),
       (-60.63,132.46,64.58,.421,CZ),(-65.4,131.72,63.71,.438,CZ),
       (-67.19,130.05,62.09,.456,CZ),(-67.84,127.06,59.56,.479,CZ),
       (-67.63,125.4,57.38,.477,CZ),(-66.69,124.78,56.91,.478,CZ),
       (-63.01,124.66,56.89,.474,CZ),(-58.49,124.28,56.38,.472,CZ),
       (-50.08,124.7,56.61,.463,CZ),(-21.55,125.19,57.68,.45,CZ),
       (19.92,125.42,57.96,.442,CZ),(46.1,124.92,57.69,.451,CZ),(54.04,123.43,57.12,.46,CZ),
       (57.7,120.78,55.48,.48,CZ),(58.76,116.99,53.42,.491,CZ),(59.36,110.06,48.79,.49,CZ),
       (59.43,0.,0.,1.,CZ)]
    m.add([on_y(*a) for a in R])
    return m

def feet():
    m=Mesh()
    for x in (-94.5,94.5):
        for y in (-46.03,45.74):
            m.add([oval(x,y,z,r,.8*r,.91,80) for z,r in (
                (0.,0),(0.,9.79),(.49,11.83),(1.28,12.29),(3.74,12.23),(5.03,9.43),(5.42,0))])
    return m

def top():
    m=Mesh()
    m.add([oval(0.,2.16,z,rx,ry,.452,208) for z,rx,ry in (
        (130.62,0,0),(130.62,100.14,44.4),(130.67,113.58,53.02),
        (131.19,119.57,57.2),(132.14,121.4,57.83),(133.23,121.59,57.94),
        (135.46,120.96,57.42),(136.77,119.26,56.66),(137.53,116.32,55.2),
        (137.97,105.26,48.67),(138.22,0.,0))])
    return m

def inner_lip(y,rx,rz,p,z,n=N,thumb=0.):
    rs=[]
    for i in range(n):
        a=math.tau*i/n
        c=math.cos(a);s=math.sin(a)
        x=rx*math.copysign(abs(c)**p,c)
        bump=thumb*math.exp(-((x-1.1)/28.8)**2)*max(0.,s)**1.2
        rs.append((x,y,z+rz*math.copysign(abs(s)**p,s)+bump))
    return rs

def cover():
    m=Mesh()
    contour=[on_y(*a) for a in ((
        -64.13,123.59,55.02,.509,68.21),(-64.47,124.08,55.31,.504,68.26),
        (-67.35,124.08,55.60,.498,68.15),(-68.98,128.44,59.1,.469,68.08),
        (-71.31,130.43,60.33,.467,67.85),(-74.18,130.52,60.73,.465,67.69),
        (-76.44,129.62,59.89,.469,67.61),(-78.15,127.89,58.12,.481,67.61),
        (-78.71,123.41,53.89,.49,67.55),(-79.03,119.77,48.91,.515,64.78))]
    contour.extend([inner_lip(y,rx,rz,p,z,N,t) for y,rx,rz,p,z,t in (
        (-79.21,113.31,15.66,.654,35.26,6.46),(-79.37,110.02,12.88,.683,35.29,6.02),
        (-78.91,109.21,11.29,.71,35.14,5.36),(-75.24,108.88,10.88,.716,34.63,4.93),
        (-69.23,108.64,10.58,.722,34.37,4.82),(-65.07,108.88,10.72,.724,34.51,4.85),
        (-64.15,109.45,11.39,.715,34.54,4.86),(-63.92,112.23,13.62,.675,34.78,5.43))])
    m.add(contour,True)
    return m

def edge_trim():
    m=Mesh()
    m.add([inner_lip(y,rx,rz,p,z,N,t) for y,rx,rz,p,z,t in (
        (-78.92,109.53,11.78,.708,35.21,5.50),(-79.16,111.24,13.98,.676,35.28,5.96),
        (-79.59,112.70,15.08,.660,35.28,6.39),(-80.66,112.96,15.16,.655,35.26,6.48),
        (-81.89,112.51,14.82,.66,35.21,6.18),(-82.74,111.34,13.54,.672,35.16,6.01),
        (-83.22,108.78,11.23,.701,35.06,5.71),(-82.90,107.31,10.17,.729,35.01,5.51),
        (-82.36,106.87,9.84,.738,34.99,5.37),(-79.16,106.93,9.85,.735,35.02,5.36))],True)
    return m

def pulls():
    m=Mesh()
    for x in (-111.4,111.4):
        m.add([oval(x,-76.7,z,rx,ry,.75,96) for z,rx,ry in (
            (83.11,0,0),(83.14,3.44,3.26),(86.38,5.14,4.26),(91.3,5.61,4.51),
            (98.87,5.99,4.91),(104.67,5.79,4.61),(110.02,5.01,3.49),
            (111.8,3.46,2.61),(112.46,0,0))])
    return m

def saddle():
    m=Mesh()
    # Three finite-width curved guides model the lower support and keep
    # a coreless roll out of the front film path; no solid axle required.
    for x in (-81.9,0.,81.9):
        S=[]
        for yc,z,rx,ry in (
            (.31,9.76,0.,0.),(.31,9.76,9.18,36.68),(.53,11.06,10.92,38.34),
            (.98,13.63,11.44,39.42),(1.06,17.31,11.41,37.66),(.32,18.36,11.07,36.71),
            (-1.94,19.2,10.21,33.34),(-6.71,20.13,9.19,24.18),
            (-15.81,21.91,8.82,12.11),(-16.92,22.71,8.17,10.88),(-17.74,23.98,6.92,8.51),
            (-18.24,24.66,0.,0.)):
            S.append([(px,py,pz-1.34*max(0.,min(1.,(py-4.9)/11.7))*max(0.,min(1.,(pz-11.2)/7.5))-.78*max(0.,min(1.,(15.1-py)/3.5))*max(0.,min(1.,(pz-11.4)/7.7))-.42*max(0.,min(1.,(pz-11.2)/7.9)))
                      for px,py,pz in oval(x,yc,z,rx,ry,.787,144)])
        m.add(S)
    return m

def roll():
    m=Mesh()
    # Discrete radial ridges on the end reveal wound stock without copy
    # planes. Both sides remain closed material around the actual small bore.
    def ring_x(x,r,phase):
        return [(x+.14*phase*math.sin(9.*a),(r+.14*math.cos(9.*a+.1*x))*math.cos(a)+RY,
                  (r+.11*math.cos(8.*a+.3))*math.sin(a)+RZ) for a in (j*math.tau/N for j in range(N))]
    path=[(-96.27,41.28,0.),(-95.77,42.13,.15),(-93.54,42.6,.51),
         (-76.03,42.5,.89),(-56.57,42.46,.81),(-32.78,42.54,.72),(2.3,42.77,.63),
         (32.03,42.6,.74),(61.12,42.64,.72),(87.64,42.6,.61),(95.30,42.41,.48),
         (96.19,41.56,.31)]
    ystep=.472
    for i in range(69):
        r=41.27-i*ystep
        d=.087*math.cos(i*math.pi)+.06*math.sin(.428*i)
        path.append((96.39+d,r,.28))
    path.extend(((96.24,8.72,.22),(95.89,8.03,.14),(94.27,7.91,.13),
         (84.4,7.82,.14),(43.71,7.78,.11),(0.,7.83,.13),(-43.71,7.82,.16),
         (-84.42,7.87,.13),(-94.25,7.89,.11),(-95.95,8.03,.14),(-96.52,8.65,.22)))
    for i in range(69):
        r=41.27-(68-i)*ystep
        d=.091*math.cos(i*math.pi)+.052*math.sin(.591*i)
        path.append((-96.42+d,r,.26))
    m.add([ring_x(*q) for q in path],True)
    return m

def film():
    # A thin creased slab with 19 genuine holes through both surfaces.
    # Values are graphics dimensions for legibility, never material ratings.
    B=[(21.11,19.43,96.39),(10.67,20.10,95.87),(-1.7,24.23,95.61),
        (-14.08,27.10,96.12),(-27.17,29.23,96.41),(-40.68,31.84,96.41),
        (-53.77,34.18,96.02),(-64.41,34.97,95.98),(-73.12,34.82,95.65),
        (-81.22,33.72,95.31),(-88.31,31.80,95.39),(-91.61,30.38,95.58),
        (-92.85,29.77,95.43),(-95.45,28.51,95.11),(-102.24,24.31,94.12),
        (-110.63,18.26,92.8),(-119.64,11.36,91.57),(-128.73,5.95,90.79),
        (-137.0,3.14,90.03),(-142.19,2.78,89.92)]
    xs=[-1.,-.915]
    for j in range(19):
        c=-.868+j*.09644
        xs.extend([c-.0254,c+.0254])
    xs.extend((.937,1.))
    N0=len(xs);m=Mesh()
    def row(y,z,rx,d):
        return [(x*rx,y,z+d+.39*math.cos(x*5.8+.093*y)+(.22+.48*abs(x))*
                 (math.sin(x*26.2+.035*y)+.31*math.cos(x*43.28-.04*y))) for x in xs]
    bot=[m.loop(row(*b,-.155)) for b in B]
    top=[m.loop(row(*b,.155)) for b in B]
    holes=set(range(2,39,2))
    k=11
    for i in range(len(B)-1):
        for j in range(N0-1):
            if i==k and j in holes:continue
            q=(top[i][j],top[i+1][j],top[i+1][j+1],top[i][j+1])
            r=(bot[i][j],bot[i+1][j],bot[i+1][j+1],bot[i][j+1])
            # The matching diagonal on both uneven film surfaces preserves actual thickness.
            m.f.extend(((q[0],q[1],q[2]),(q[0],q[2],q[3]),(r[0],r[2],r[1]),(r[0],r[3],r[2])))
    def wall(a,b,c,d):m.f.append((b,a,c,d))
    for i in range(len(B)-1):
        wall(top[i][0],top[i+1][0],bot[i][0],bot[i+1][0])
        wall(top[i+1][-1],top[i][-1],bot[i+1][-1],bot[i][-1])
    for j in range(N0-1):
        wall(top[0][j+1],top[0][j],bot[0][j+1],bot[0][j])
        wall(top[-1][j],top[-1][j+1],bot[-1][j],bot[-1][j+1])
    for j in sorted(holes):
        for a,b in (((k,j),(k,j+1)),((k,j+1),(k+1,j+1)),
                    ((k+1,j+1),(k+1,j)),((k+1,j),(k,j))):
            p,q=a;c,d=b
            # Boundary direction of the material top surface.
            wall(top[p][q],top[c][d],bot[p][q],bot[c][d])
    return m

def product(root,out):
    g,o,b,s,f=pbr(root,out)
    for k,q,m,n in (
        ("Case",casing(),g,"continuous open refill housing and real curved roll chamber"),
        ("Feet",feet(),s,"four separate low rubber base pads"),
        ("Top",top(),o,"oat display rail above the roll housing"),
        ("Face",cover(),o,"removable preload face with continuous open feed aperture"),
        ("Trim",edge_trim(),b,"softened warm front throat surrounding the pull opening"),
        ("Pulls",pulls(),s,"pair of side release grips on removable face"),
        ("Saddles",saddle(),b,"three independent roll support saddles no fictitious core arbor"),
        ("Roll",roll(),f,"independent generic winding with actual hollow center"),
        ("Film",film(),f,"contiguous folded bag stock and nineteen true perforations"),
    ):
        q.put(k+" | "+n,m,lambda _,x,y,z,p,v:(.5+x*3.43+z*.75,.51+y*4.1+z*1.68))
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
    print("H396 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==15 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Five packed 2K cast materials and rolled film")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS]
        check(len(tex)==5 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual embedded color, roughness and normal channels")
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
def fit(sc):
    A={k:surface(part(sc,k)) for k in ROLES}
    P={k:v for k,(_,v) in A.items()}
    for k,p in P.items():
        n={"Feet":4,"Pulls":2,"Saddles":3}.get(k,1)
        e={"Feet":8,"Face":0,"Trim":0,"Pulls":4,"Saddles":6,"Roll":0,"Film":-36}.get(k,2)
        check((p["bodies"],p["euler"])==(n,e),k+" actual expected continuous components and openings")
    C,F,H,G,T,P0,S,R,W=(A[k][0] for k in ROLES)
    U=(0.,0.,1.);D=(0.,0.,-1.);X=(1.,0.,0.);O=(-1.,0.,0.);B=(0.,1.,0.)
    slots=[];height=[];walls=[];cavity=[];foot=[];rollfit=[];gate=[]
    for x in (-103.11,-93.6,-81.17,-66.3,-39.32,-16.46,.27,18.31,40.31,62.3,80.14,93.2,103.05):
        for z in ((32.5,33.11,36.41,37.17) if abs(x)>98. else (29.31,33.11,36.41,39.27)):
            ok=all(clear(k,(x,-85.01,z),B,24.92) for k in (C,G,T))
            check(ok,f"One traversable broad film feed window at {x},{z}")
            slots.append(x)
        if abs(x)<90.:
            g0=57.17-hit(G,x,-72.06,57.17,D)
            g1=16.21+hit(G,x,-72.06,16.21,U)
            check(16.5<g0-g1<28.2,f"Real curved-lip slot, not a paint seam {x:.3f} {g0-g1:.5f}")
            height.append(g0-g1)
        for z in (61.27,82.21,100.22,108.81):
            check(clear(C,(x,-63.10,z),B,112.8),"Roll has dedicated deep refill body, not interleaved sheet box")
            rear=-65.93+hit(C,x,-65.93,z,B)
            check(56.3<rear<60.01,"Separate continuous rear retaining wall")
            cavity.append(rear-(-63.1))
    for z in (31.49,67.84,99.41,108.83):
        for y in (-65.35,-64.84):
            for v in (X,O):
                mid=hit(C,0.,y,z,v)
                ext=129.0-hit(G,v[0]*129.,y,z,(-v[0],0.,0.))
                check(.49<mid-ext<3.1,f"Geometric removable frontplate location at {y},{z}: {mid-ext:.6f}")
                walls.append(mid-ext)
    for x in (-78.63,-1.58,78.72):
        for y in (17.03,20.12,23.09):
            u=15.84+hit(R,x,y,15.84,U)
            d=22.87-hit(S,x,y,22.87,D)
            check(.46<u-d<1.81,f"Separate coreless roll seated within real lower support saddle {u-d:.5f}")
            rollfit.append(u-d)
    for y in (16.4,20.0,23.9):
        for z in (57.19,62.31,65.57):
            check(clear(R,(-104.53,y,z),X,209.13),"True open roll center instead of drawn rings on an end cap")
    for j in range(19):
        s=-.868+j*.09644
        y=-92.23
        for u in (-1.51,-.62,.12,.87,1.45):
            check(clear(W,(s*95.505+u,y,24.42),U,11.92),"Nineteen real film perforations, not dash textures")
            gate.append(u)
        for s0 in (s-.047,s+.047):
            if abs(s0)>.907:continue
            z=34.92-hit(W,s0*95.505,y,34.92,D)
            b=24.42+hit(W,s0*95.505,y,24.42,U)
            check(.299<z-b<.321,f"Film bridges between separate holes remain actual material {s0:.5f}: {z-b:.6f}")
    return dict(parts=P,actual_case_refill_depth_min_mm=round(min(cavity),6),actual_pull_window_rays=len(slots),
      actual_aperture_height_mm=[round(min(height),6),round(max(height),6)],face_locator_min_gap_mm=round(min(walls),6),
      roll_to_saddle_gap_mm=[round(min(rollfit),6),round(max(rollfit),6)],actual_perforation_paths=len(gate),
      true_perforations=19,geometry_only_no_pull_tear_strength_or_product_compatibility_claim=True)

SHOTS={
    "hero":((.001,-.038,.062),(.264,-.406,.208),.420),
    "detail":((.010,-.099,.039),(.096,-.208,.176),.227),
    "use":((.005,-.038,.048),(.156,-.353,.116),.389),
    "load":((.063,-.049,.090),(.207,-.411,.228),.514),
}

def stage_pose(sc,view):
    if view=="load":
        for k in ("Face","Trim","Pulls"):
            o=part(sc,k)
            o.matrix_world=Matrix.Translation((.172,-.071,.064))@o.matrix_world

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h396-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H396 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.102,.087,.072),.837))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    extra=0.
    for loc,power,sx,sy,tint in (
        ((-.255,-.291,.299),64.42,.256,.187,(1,.942,.855)),
        ((.291,.251,.319),88.42,.273,.251,(.891,.953,1)),
        ((.216,-.258,.079),22.25,.231,.193,(1,.961,.904))):
        bpy.ops.object.light_add(type="AREA",location=(loc[0],loc[1],loc[2]+extra))
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.025,-.045,.058) if view!="detail" else (.020,-.091,.044))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.04
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h396-render-",dir=out) as tmpdir:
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
    print("H396 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use","load"),nargs="?",default="hero")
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


# END H396 RECIPE
