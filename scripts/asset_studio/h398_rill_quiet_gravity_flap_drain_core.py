"""H398 | 'Rill Quiet': removable dry floor-drain insert model.
An open cartridge, distinct soft landing ring and exterior cuffs, one
hinged blunt disk, and an offset balancing weight. Two editable poses
show blocked direct rays vs open geometric drainage path. Geometry is
not gas sealing, gravity calibration, actual flow, backflow protection,
plumbing compatibility or installation advice. Receiving drain is a
synthetic staging prop only, excluded from both exports.
Primary form/typology references (not replicas):
https://melodydrain.com/products/smart-anti-odor-traps/deodorizer-cores/
https://www.dallmer.info/default-wAssets/docs/int/broschueren/produktsortiment/Floor-drain-system-DallDrain.pdf#page=16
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

ASSET="H398"
MATS=("H398 flax mineral satin collar","H398 sage dry flap polymer","H398 warm machined bronze","H398 deep moss soft seats")
ROLES=("Shell","Ribs","Seat","Lift","Clevis","Pin","Flap","Moving","Weight")
POSE=("Flap","Moving","Weight")
Y=24.41
Z=15.37
ANG=math.radians(69.)
N=192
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
    cloud=.57*np.sin(t*(4.12*x+8.01*y))+.27*np.cos(t*(10.17*x-5.93*y))
    dust=.54*np.cos(t*(271.67*x+224.82*y))+.26*np.sin(t*(154.03*x-342.32*y))
    brush=.51*np.sin(t*(212.31*y+1.77*x+.19*cloud))+.28*np.cos(t*(341.16*y-4.13*x))
    knot=.54*np.sin(t*(68.63*x+2.27*y+.68*cloud))+.26*np.cos(t*(142.5*x-11.12*y))
    def prep(i,r,rg,tex,metal=0.):
        a=np.array(r,dtype=np.float32)*(1.+tex[...,None])
        m=material(out,MATS[i],a,rg,.0095*(.76*tex+.15*dust),51.)
        q=m.node_tree.nodes["Principled BSDF"]
        q.inputs["Metallic"].default_value=metal;q.inputs["Coat Weight"].default_value=.162
        q.inputs["Coat Roughness"].default_value=.405
        return m
    s=prep(0,(.434,.335,.254),.438+.043*cloud+.042*dust,.114*cloud+.086*dust,.084)
    o=prep(1,(.134,.281,.196),.393+.042*cloud+.041*dust,.112*cloud+.074*dust,.051)
    b=prep(2,(.475,.347,.227),.326+.053*brush+.04*cloud,.128*brush+.038*cloud,.872)
    d=prep(3,(.069,.087,.067),.584+.051*dust+.037*cloud,.127*cloud+.083*dust,.023)
    return s,o,b,d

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

def ellipse(x,y,z,rx,ry,p=.84,n=N):
    if not rx:return [(x,y,z)]
    return [(x+rx*math.copysign(abs(math.cos(a))**p,math.cos(a)),
             y+ry*math.copysign(abs(math.sin(a))**p,math.sin(a)),z) for a in (math.tau*k/n for k in range(n))]

def sx(x,y,z,ry,rz,p=.94,n=96):
    if not ry:return [(x,y,z)]
    return [(x,y+ry*math.copysign(abs(math.cos(a))**p,math.cos(a)),
             z+rz*math.copysign(abs(math.sin(a))**p,math.sin(a))) for a in (math.tau*k/n for k in range(n))]

def eased_x(m,y,z,q1,q2,r,p=.88):
    m.add([sx(x,y,z,r*k,r*k,p) for x,k in ((q1,0),(q1,.73),(q1+.58,.92),(q1+1.89,1.),
        (q2-1.89,1.),(q2-.58,.92),(q2,.73),(q2,0))])

def beam(m,x,coords):
    R=[]
    for i,(y,z,h,r) in enumerate(coords):
        if h==0:
            R.append([(x,y,z)])
            continue
        f=coords[max(0,i-1)];b=coords[min(len(coords)-1,i+1)]
        dy=b[0]-f[0];dz=b[1]-f[1];q=math.hypot(dy,dz)
        v=dz/q;w=-dy/q
        R.append([(x+h*math.cos(a),y+r*math.sin(a)*v,z+r*math.sin(a)*w)
                  for a in (j*math.tau/80. for j in range(80))])
    m.add(R)

def grommet_x(m,x,y,z,ir,rr,ext,p=.94):
    m.add([sx(x+f*ext,y,z,r,r,p) for f,r in (
        (-.5,ir+.43),(-.5,rr-.84),(-.423,rr-.18),(-.315,rr),(.315,rr),
        (.423,rr-.18),(.5,rr-.81),(.5,ir+.42),(.402,ir+.08),(.297,ir),
        (-.297,ir),(-.402,ir+.08))],True)

def foot(x,y,z,r,amp=0.,n=N):
    if not r:return [(x,y,z)]
    return [(x+r*(1.+amp*math.cos(16.*a))*math.cos(a),y+r*(1.+amp*math.cos(16.*a))*math.sin(a),z)
            for a in (j*math.tau/n for j in range(n))]

def shell():
    m=Mesh()
    m.add([foot(0.,0.,z,r,w) for z,r,w in ((16.16,18.13,0.),(16.15,19.14,.001),
        (16.27,20.34,.0012),(16.92,21.4,.0019),(17.78,22.07,.0022),(19.28,22.45,.0026),
        (22.80,22.72,.0027),(27.26,23.17,.0028),(32.41,23.61,.0028),
        (38.39,24.11,.0032),(43.6,24.67,.0034),(47.24,25.11,.0029),
        (49.82,25.78,.0021),(51.12,26.92,.002),(51.55,28.3,.0016),(51.97,29.64,.0008),
        (53.15,30.11,.0005),(54.59,29.96,.0006),(55.43,29.31,.0005),
        (55.83,28.43,.0004),(55.96,26.99,0.),(55.87,24.54,0.),(55.41,23.41,0.),
        (54.26,22.34,0.),(51.54,21.41,0.),(45.31,21.03,0.),(37.97,20.61,0.),
        (30.9,20.14,0.),(24.16,19.63,0.),(19.86,19.06,0.),(17.83,18.44,0.),
        (17.03,17.77,0.),(16.79,17.52,0.),(16.39,17.52,0.),(16.18,17.7,0.))],True)
    return m

def cuffs():
    m=Mesh()
    for z0,s in ((30.1,23.41),(41.13,24.51)):
        m.add([foot(0.,0.,z+z0,s+r,w) for z,r,w in (
           (-3.21,-.29,.002),(-3.19,.51,.003),(-2.80,1.23,.0032),(-1.91,1.79,.0036),
           (-.47,2.57,.0041),(.39,2.81,.0045),(1.06,2.52,.004),(1.73,1.84,.003),
           (2.26,1.12,.0027),(2.35,.21,.0023),(2.03,-.07,.0018),(-1.41,-.179,.0018))],True)
    return m

def seal():
    m=Mesh()
    m.add([foot(0.,0.,z,r,w) for z,r,w in ((15.39,17.71,0),(15.35,18.23,0),
       (15.48,19.52,.0024),(15.95,20.18,.0028),(16.41,20.25,.0026),
       (16.83,19.61,.0019),(16.99,18.67,.0014),(16.79,17.66,.0004),
       (16.27,17.36,0),(15.78,17.31,0))],True)
    return m

def lift():
    m=Mesh()
    # A short blunt window handle on top of the cartridge is not a hair-filter basket.
    # Arch goes from side to side behind the top aperture rather than plugging the throat.
    C=[(-15.99,18.82,54.36,0,0),(-15.61,18.62,55.12,2.53,1.91),
       (-14.89,18.44,56.34,2.96,2.12),(-13.63,18.23,58.01,2.7,1.89),
       (-11.77,18.22,59.32,2.6,1.89),(-8.3,18.19,61.01,2.42,1.78),(-4.35,18.07,61.75,2.44,1.82),
       (0.,18.03,62.04,2.46,1.83),(4.39,18.09,61.76,2.45,1.83),
       (8.38,18.19,60.99,2.42,1.8),(11.85,18.28,59.3,2.59,1.9),
       (13.75,18.29,58.03,2.73,1.96),(14.97,18.45,56.43,2.94,2.11),
       (15.67,18.67,55.17,2.51,1.91),(16.02,18.82,54.34,0,0)]
    m.add([sx(*q,n=84) for q in C])
    return m

def clevis():
    m=Mesh()
    for x in (-9.05,9.05):
        m.add([ellipse(x,y,z,rx,ry,.77,96) for z,y,rx,ry in (
           (17.09,24.02,0,0),(17.095,24.02,2.53,3.72),(17.57,23.89,3.26,4.29),
           (19.12,22.71,3.42,4.57),(21.32,22.25,3.35,4.48),(24.52,21.58,3.08,4.22),
           (26.03,21.16,2.5,3.4),(26.27,21.,0,0))])
        grommet_x(m,x,Y,Z,1.66,3.26,4.56)
    return m

def hinge_pin():
    m=Mesh()
    eased_x(m,Y,Z,-12.22,12.22,1.39,1.)
    # Tiny round visible head buttons are separate digital pivot details.
    for p in (-1.,1.):
        a,b=sorted((p*11.36,p*12.68))
        m.add([sx(a,Y,Z,0,0,n=80),sx(a+.07,Y,Z,1.59,1.59,n=80),sx(a+.29,Y,Z,1.82,1.82,n=80),
               sx(b-.17,Y,Z,1.82,1.82,n=80),sx(b,Y,Z,1.61,1.61,n=80),sx(b,Y,Z,0,0,n=80)])
    return m

def flap():
    m=Mesh()
    m.add([foot(0.,-.122,z+.30,r,w) for z,r,w in ((11.71,0.,0),(11.71,6.37,0),(11.82,10.48,.002),
      (12.25,13.07,.0032),(12.69,16.4,.0034),(12.91,17.35,.0034),(13.58,17.91,.0025),
      (14.16,18.19,.0023),(14.71,17.94,.002),(15.21,17.03,.0015),(15.12,15.77,.0011),
      (14.91,13.81,.0006),(14.789,10.91,0),(14.72,0,0))])
    return m

def moving():
    m=Mesh()
    for x in (-3.91,3.91):
        grommet_x(m,x,Y,Z,1.64,2.93,3.03)
    d=[]
    for y,z in ((12.47,13.46),(15.24,13.74),(17.56,14.89),(19.87,12.91),
                (21.6,12.33),(24.8,12.26),(26.81,13.48),(28.38,12.81),(31.02,12.31)):
        w=4.58-min(abs(y-22.4)*.075,.66)
        k=1.18 if 13.<y<30.29 else 0.0
        d.append((y+1.55*max(0.,min(1.,(y-15.5)/7.)),z,w if k else 0.,k))
    beam(m,0.,d)
    return m

def weight():
    m=Mesh()
    m.add([ellipse(0.,y,z,rx,ry,.81,120) for z,y,rx,ry in (
        (6.42,29.,0,0),(6.48,29.,3.92,3.13),(7.16,29.22,5.41,3.65),(8.23,29.31,5.83,3.81),
        (10.82,29.42,6.07,3.88),(12.73,29.36,5.88,3.74),(14.19,29.21,5.13,3.1),
        (14.93,29.12,3.73,2.18),(15.13,29.09,0.,0.))])
    return m

def translate(q):
    return Matrix.Translation(tuple(.001*c for c in q))

def open_pose():
    return translate((0.,Y,Z))@Matrix.Rotation(ANG,4,"X")@translate((0.,-Y,-Z))

def product(root,out):
    a,b,c,d=pbr(root,out)
    for k,g,m,t in (
        ("Shell",shell(),a,"real open floor core, through funnel and broad lifting shoulder"),
        ("Ribs",cuffs(),d,"two removable annular outer flexible ribs"),
        ("Seat",seal(),d,"thin relieved lower independent soft annulus"),
        ("Lift",lift(),c,"curved lift eye at outer top collar"),
        ("Clevis",clevis(),a,"two fixed external carriers and two true pivot eyes"),
        ("Pin",hinge_pin(),c,"one pin spanning both sets of eyes and two visible head buttons"),
        ("Flap",flap(),b,"true round closing disk swept from below, no membrane simulation"),
        ("Moving",moving(),c,"paired movable eyelets and balanced neck"),
        ("Weight",weight(),c,"offset appearance mass on opposite side of pivot"),
    ):
        o=g.put(k+" | "+t,m,lambda _,x,y,z,p,v:(.5+x*11.87+z*1.91,.5+y*12.39+z*1.72))
        if k in POSE:
            o.shape_key_add(name="Basis")
            q=o.shape_key_add(name="Demonstration open 69 degrees")
            T=open_pose()
            for u,v in zip(q.data,o.data.vertices):u.co=T@v.co
            q.value=0.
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
    print("H398 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==12 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Four packed 2K collar, polymer, bronze and soft-ring materials")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual embedded color, roughness and normal channels")
        check(sum("weights" in m for m in doc["meshes"])==len(POSE),"Three authored editable pivoting flap pieces")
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
    T=open_pose()
    a=0.
    for k in POSE:
        o=part(sc,k);s=o.data.shape_keys
        check(s is not None and len(s.key_blocks)==2,k+" two genuinely editable states")
        for q,v in zip(s.key_blocks[0].data,s.key_blocks[1].data):
            a=max(a,((T@(o.matrix_world@q.co))-(o.matrix_world@v.co)).length)
    check(a<.000017,f"Actual imported per-vertex state error {a:.7f}")
    return round(1000*a,7)

def fit(sc):
    A={k:surface(part(sc,k)) for k in ROLES};P={k:v for k,(_,v) in A.items()}
    for k,p in P.items():
        n={"Ribs":2,"Clevis":4,"Pin":3,"Moving":3}.get(k,1)
        e={"Shell":0,"Ribs":0,"Seat":0,"Clevis":4,"Pin":6,"Moving":2}.get(k,2)
        check((p["bodies"],p["euler"])==(n,e),k+" actual intended volumes and annular openings")
    S,G,Q,L,C,I,F,J,W=(A[k][0] for k in ROLES)
    D=(0.,0.,-1.);U=(0.,0.,1.)
    O=open_pose();A0=O.inverted();R=A0.to_3x3()
    path=[];seal=[];j0=[];j1=[];bore=[]
    for j in range(60):
        a=.038+j*math.tau/60.;c=math.cos(a);s=math.sin(a)
        for r in (3.71,8.13,12.31,15.13):
            x,y=r*c,r*s
            check(clear(S,(x,y,54.4),D,44.),"Body contains a real through throat, not a closed hair-lift basket")
            check(not clear(F,(x,y,41.),D,28.3),"Default flap covers real axial target through outlet")
        for r in (17.57,17.62):
            x,y=r*c,r*s
            t=16.09-hit(Q,x,y,16.09,D)
            h=16.09-hit(F,x,y,16.09,D)
            check(.13<t-h<.44,f"Physical underseat separation over curved full flap {t-h:.5f}")
            seal.append(t-h)
        for z in (20.29,31.29,43.02,50.74):
            d=hit(S,0.,0.,z,(c,s,0.))
            check(18.9<d<21.61,f"Actual continuous funnel diameter at {z}: {d:.6f}")
            bore.append(d)
    for x in (-11.66,-8.13,-4.27,-.19,3.15,6.58,10.74):
        for y in (-11.82,-8.41,-5.13,-2.14,1.21,3.92):
            if math.hypot(x,y)>15.5:continue
            q=(x,y,50.3)
            check(all(clear(t,q,D,82.) for t in (S,Q)),"No fixed structure occupying the opened path")
            check(not clear(F,q,D,41.),"Actual flap blocks these test rays when placed closed")
            org=tuple(1000*t for t in (A0@Vector([.001*s for s in q])))
            direction=tuple(R@Vector(D))
            check(all(clear(t,org,direction,82.) for t in (F,J,W)),"Same actual probes pass the opened display geometry")
            path.append(q)
    for k,x in ((C,-9.05),(C,9.05),(J,-3.91),(J,3.91)):
        for j in range(42):
            a=.036+j*math.tau/42.;c=math.cos(a);s=math.sin(a)
            n=(0.,c,s);v=tuple(-t for t in n)
            c0=hit(k,x,Y,Z,n)
            p0=1.53-hit(I,x,Y+1.53*c,Z+1.53*s,v)
            check(.22<c0-p0<.37,f"Actual transverse annular pin bore; measured radius fit {c0-p0:.5f}")
            (j0 if k==C else j1).append(c0-p0)
    for x in (-5.79,-1.14,0.29,3.65,5.77):
        check(clear(L,(x,18.41,55.2),U,3.69),"Visible continuous lifting window in the arch")
    return dict(parts=P,closed_direct_axial_block_rays=240,matched_open_vs_closed_rays=len(path),
                minimum_true_funnel_diameter_mm=round(2.*min(bore),6),
                flap_to_soft_seat_geometric_gap_mm=[round(min(seal),6),round(max(seal),6)],
                pin_fixed_carrier_min_radial_gap_mm=round(min(j0),6),pin_moving_carrier_min_radial_gap_mm=round(min(j1),6),
                not_a_gas_flow_seal_backflow_or_installation_claim=True)

def receiving():
    m=Mesh()
    m.add([foot(0.,0.,z,r,0,176) for z,r in ((-11.71,34.95),(-11.72,37.23),(-10.93,39.81),
        (-9.81,41.29),(-7.63,41.71),(43.61,41.41),(48.31,41.13),(50.29,40.48),
        (51.4,39.53),(51.69,35.89),(51.49,32.19),(50.66,30.62),(47.18,29.68),
        (43.64,29.35),(38.51,29.18),(30.1,29.92),(24.11,31.73),(19.31,35.28),(11.92,35.36),(0.,35.55),(-10.81,34.91))],True)
    return m

SHOTS={
    "hero":((.004,.002,.033),(.120,-.171,.092),.114),
    "closed":((.002,.000,.027),(.093,.151,.063),.122),
    "open":((.004,.009,.026),(.107,.148,.046),.132),
    "seat":((.002,.008,.030),(.119,-.156,.110),.162),
}

def stage_pose(sc,view):
    if view in ("closed","open"):
        if view=="open":
            for k in POSE:part(sc,k).data.shape_keys.key_blocks[1].value=1.
        M=translate((2.35,0.,26.2))@Matrix.Rotation(math.radians(72.1),4,"X")@translate((0.,0.,-27.2))
        for k in ROLES:
            o=part(sc,k);o.matrix_world=M@o.matrix_world
    if view=="seat":
        m=plain("TMP translucent observation sleeve, not an installation specification",(.438,.598,.548),.203)
        q=m.node_tree.nodes["Principled BSDF"];q.inputs["Transmission Weight"].default_value=.698
        q.inputs["IOR"].default_value=1.482
        receiving().put("TMP synthetic floor drain receiving sleeve",m)

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc),"editable_pose_max_error_mm":motion(sc)}
    if record:
        write_new(out/f"h398-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H398 QA",json.dumps(q),flush=True)
    return sc,q
def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.0122 if view=="seat" else (-.021 if view in ("closed","open") else .00635)
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.083,.068,.062),.837))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    extra=0.
    for loc,power,sx,sy,tint in (
        ((-.104,-.135,.156),27.21,.109,.101,(1,.931,.871)),
        ((.112,.109,.173),38.36,.097,.118,(.889,.951,1)),
        ((.081,-.086,.077),16.2,.078,.072,(1,.973,.936))):
        bpy.ops.object.light_add(type="AREA",location=(loc[0],loc[1],loc[2]+extra))
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.003,.005,.031))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-.85
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h398-render-",dir=out) as tmpdir:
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
    print("H398 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","closed","open","seat"),nargs="?",default="hero")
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


# END H398 RECIPE
