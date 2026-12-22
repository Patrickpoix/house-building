"""H176 | 'Sunday Spritz': countertop lever cookie dough press.
Original upright kitchen biscuit depositor. A transparent removable barrel,
axial toothed stem, pressure plate and three independently interchangeable
patterned plates guide the visual story. One verified geometric indexing pose,
not a force, wear, certification or full actuation simulation.
https://www.oxo.com/14-piece-cookie-press-set.html
https://www.marcato.it/products/biscuits-design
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

ASSET="H176"
PITCH=4.52
PX=-17.30
PZ=166.75
N=180
ACTIVE=(0.,0.,9.42)
DIES=((0.,0.,9.42),(-45.4,-45.5,.72),(35.9,-58.9,.72))
ROLES=("Barrel","FootRing","TopCap","CapTrim","Bracket","Pivot","Lever","Palm","Rack","Piston","Pawl","Rosette","Flora","Ribbon")
MATS=("H176 radial satin stainless","H176 warm oiled cherry","H176 garden sage enamel","H176 clear tea-colored barrel","H176 champagne bronze fasteners")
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
    steel=material(out,MATS[0],np.array((.538,.515,.479),dtype=np.float32)*(1+(.041*a+.032*metal+.026*grit)[...,None]),
                   .371+.042*metal+.028*a,.008*(.53*metal+.21*grit),83.)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.84
    oak=material(out,MATS[1],np.array((.376,.165,.078),dtype=np.float32)*(1+(.18*wood+.119*a-.124*pores)[...,None]),
                 .471+.043*wood+.057*pores,.0103*(.34*wood-.21*pores+.18*grit),78.)
    oak.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.16
    moss=plain(MATS[2],(.145,.218,.157),.435)
    moss.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.23
    glass=plain(MATS[3],(.914,.841,.685),.131)
    sh=glass.node_tree.nodes["Principled BSDF"]
    sh.inputs["Transmission Weight"].default_value=1.
    sh.inputs["IOR"].default_value=1.47
    brass=plain(MATS[4],(.398,.266,.143),.382)
    brass.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.78
    return steel,oak,moss,glass,brass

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
        uv=me.uv_layers.new(name="Brushed steel and oiled cherry UV")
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












def ring_z(r,z,n=N,cx=0.,cy=0.):
    return [(cx+r*math.cos(t),cy+r*math.sin(t),z) for t in (i*math.tau/n for i in range(n))] if r else [(cx,cy,z)]

def around_y(x,y,z,r,n=120):
    return [(x+r*math.cos(t),y,z+r*math.sin(t)) for t in (i*math.tau/n for i in range(n))] if r else [(x,y,z)]

def degrees():
    # Pick the end key so the index tongue's front edge follows one tooth step.
    lo,hi=.21,.55;dx=12.22;dz=2.24
    for _ in range(42):
        a=.5*(lo+hi)
        down=dx*math.sin(a)+dz*(1.-math.cos(a))
        if down>PITCH:hi=a
        else:lo=a
    return .5*(lo+hi)

ANGLE=degrees()

def turned(x,y,z):
    a,b=math.cos(ANGLE),math.sin(ANGLE)
    return (PX+a*(x-PX)+b*(z-PZ),y,PZ-b*(x-PX)+a*(z-PZ))

def keys(ob,kind):
    if ob is not None:
        ob.shape_key_add(name="Basis")
        K=ob.shape_key_add(name="Index one cookie dose")
        for p,q in zip(ob.data.vertices,K.data):
            x,y,z=[1000.*v for v in p.co]
            vals=(x,y,z-PITCH) if kind=="push" else turned(x,y,z)
            q.co=tuple(.001*v for v in vals)
        K.value=0.

def barrel(clear):
    m=Mesh()
    P=((14.83,27.38),(14.56,28.24),(14.71,29.14),(15.57,29.71),(17.16,29.97),(19.11,30.12),
       (23.64,30.24),(38.01,30.22),(60.28,30.24),(93.23,30.28),(121.86,30.22),
       (130.14,30.03),(137.67,29.78),(142.82,29.54),(144.92,29.16),
       (145.32,28.09),(145.29,27.36),(144.81,26.98),(143.14,26.91),(137.14,26.91),
       (23.29,26.91),(19.74,26.93),(16.98,26.97),(15.78,27.04))
    m.add([ring_z(r,z) for z,r in P],close=True)
    m.put("Barrel | continuous transparent open-ended dough vessel",clear)

def stations(steel,sage,brass):
    m=Mesh()
    # The lower ledge catches the installed disk's outer perimeter only.
    P=((.08,30.88),(.22,32.24),(1.01,33.42),(2.97,34.11),(5.7,34.35),(7.27,34.13),
       (11.17,33.15),(15.73,32.48),(18.32,32.10),(20.80,31.81),(21.43,31.29),
       (21.43,30.32),(20.6,29.72),(18.26,29.46),(15.58,28.49),(13.37,27.23),
       (12.22,26.84),(10.96,26.76),(9.20,26.60),(9.14,24.61),(8.43,24.42),
       (6.18,24.42),(2.66,27.19),(1.14,28.43),(.33,29.76))
    m.add([ring_z(r,z) for z,r in P],close=True)
    m.put("FootRing | open anti-roll base and actual cookie disk seat",sage)
    m=Mesh()
    # Lower cap encases the tube lip; upper section has a real keyed axial guide.
    P=((139.28,30.07,"r"),(139.28,31.01,"r"),(140.31,32.22,"r"),(143.52,32.83,"r"),
       (149.07,33.24,"r"),(152.86,32.59,"r"),(155.80,30.26,"r"),(156.71,27.28,"r"),
       (156.71,11.39,"r"),(156.71,6.50,"k"),(156.01,6.12,"k"),(147.18,6.12,"k"),
       (145.75,6.50,"k"),(145.75,21.34,"r"),(145.44,28.62,"r"),(144.72,29.67,"r"),
       (142.83,30.00,"r"))
    def keyed(r,z):
        return [(r*math.copysign(abs(math.cos(t))**.48,math.cos(t)),
                     r*.808*math.copysign(abs(math.sin(t))**.48,math.sin(t)),z)
                for t in (j*math.tau/N for j in range(N))]
    m.add([ring_z(r,z) if k=="r" else keyed(r,z) for z,r,k in P],close=True)
    m.put("TopCap | removable enamel cap with through square stem guide",sage)
    m=Mesh()
    C=((147.66,31.64),(148.15,32.61),(148.92,33.19),(150.21,33.33),(150.92,32.82),
       (150.87,32.52),(148.03,31.64))
    m.add([ring_z(r,z) for z,r in C],close=True)
    brass_rim=m.put("CapTrim | rolled warm collar trim",brass)
    return brass_rim

def hole_rad(kind,a):
    if kind==0:return 15.51+3.04*math.cos(7*a+.32)+.48*math.sin(14*a+.16)
    if kind==1:return 14.74+3.26*math.cos(5*a)+.83*math.cos(10*a-.34)
    return 15.10+2.85*math.cos(6*a)+1.18*math.cos(12*a)+.57*math.sin(18*a+.41)

def dies(steel):
    for j,(name,(x,y,z)) in enumerate(zip(("Rosette","Flora","Ribbon"),DIES)):
        m=Mesh()
        P=[]
        for dz,a,b in ((0.,25.90,0.),(.26,26.42,0.),(1.35,26.42,0.),(1.60,25.99,0.),
                       (1.60,0.,.28),(1.42,0.,0.),(.18,0.,0.),(0.,0.,.27)):
            P.append(ring_z(a,z+dz,n=240,cx=x,cy=y) if a else
                [(x+(hole_rad(j,t)+b)*math.cos(t),y+(hole_rad(j,t)+b)*math.sin(t),z+dz)
                 for t in (k*math.tau/240 for k in range(240))])
        m.add(P,close=True)
        m.put(name+" | individually removable disk with an actual shaped opening",steel,
              lambda _,x,y,z,p,me:(.49+x*5.64+z*7.98,.47+y*5.27+z*13.57))
def capsule(a,L,r):
    x,y=math.cos(a),abs(math.sin(a))
    if x<=0.:return r
    q=r/max(1.e-10,y)
    if q*x<=L:return q
    return L*x+math.sqrt(max(0.,r*r-L*L*y*y))

def yoke(mat,is_bracket):
    m=Mesh()
    phi=-1.71 if is_bracket else .291
    Y=10.57 if is_bracket else 6.33
    R0=7.27 if is_bracket else 6.63
    L=15.18 if is_bracket else 70.94
    for side in (-1.,1.):
        P=[]
        for h,d,k in ((2.77,.96,1),(2.72,1.27,1),(.64,1.54,0),(.17,1.20,0),
                      (.17,-1.20,0),(.64,-1.54,0),(2.72,-1.27,1),(2.77,-.96,1)):
            B=[]
            for t in (j*math.tau/140 for j in range(140)):
                r=h if k else capsule(t-phi,L,R0)-h
                x=PX+r*math.cos(t);z=PZ+r*math.sin(t)
                off=.0 if is_bracket else .19*math.sin(math.pi*min(1.,max(0.,x/45.)))
                B.append((x,side*(Y+off)+d,z))
            P.append(B)
        m.add(P,close=True)
    ob=m.put("Bracket | twin true-bored cheek supports" if is_bracket else
             "Lever | twin fork plates with closed pivot bores",mat)
    if not is_bracket:
        keys(ob,"lever")

def hardware(steel,wood,brass):
    yoke(brass,True);yoke(steel,False)
    m=Mesh()
    S=((-13.92,0.),(-13.92,3.01),(-13.64,4.03),(-13.04,4.38),
       (-12.42,4.39),(-12.13,3.94),(-12.04,2.56),(12.04,2.56),
       (12.13,3.94),(12.42,4.39),(13.04,4.38),(13.64,4.03),(13.92,3.01),(13.92,0.))
    m.add([around_y(PX,y,PZ,r,n=116) for y,r in S])
    m.put("Pivot | real shared steel axis and two round bearing heads",steel)
    m=Mesh()
    # Warm cherry palm shoe masks the running bridge ends.
    B=((32.22,183.29,0.,0.),(32.22,183.29,5.44,3.24),(34.76,184.05,7.96,4.87),
       (39.26,185.26,9.10,5.60),(47.37,187.92,10.14,5.98),(54.22,189.67,10.54,6.0),
       (60.18,191.20,10.33,5.81),(65.56,192.35,8.53,5.20),(68.21,193.04,5.22,4.72),
       (69.32,193.35,2.13,2.09),(69.64,193.48,0.,0.))
    m.add([[(x,r*math.cos(t),z+s*math.sin(t)) for t in (k*math.tau/108 for k in range(108))]
           if r else [(x,0.,z)] for x,z,r,s in B])
    keys(m.put("Palm | smoothly rounded cherry lever pad",wood,
               lambda _,x,y,z,p,me:(.46+y*14.82+z*7.87,.39+x*7.21)), "lever")
    m=Mesh()
    # Toe of the indexing tongue tracks the 4.52 mm step at the rack.
    P=((-15.71,3.17,170.43,2.37),(-13.91,3.68,170.67,2.44),(-11.51,3.59,170.29,1.83),
       (-8.08,3.38,169.56,1.12),(-6.14,3.23,169.19,.66),(-5.21,2.81,168.99,.39),
       (-5.08,2.17,168.99,.24),(-5.08,0.,168.99,0.))
    m.add([[(x,r*math.cos(t),z+h*math.sin(t)) for t in (i*math.tau/64 for i in range(64))]
           if r else [(x,0.,z)] for x,r,z,h in P])
    keys(m.put("Pawl | separate smooth index tongue near measured rack shoulders",brass),"lever")

def bar_outline(z,L,R,w=3.71):
    h=.78
    return [(L+h,-w,z),(R-h,-w,z),(R,-w+h,z),(R,w-h,z),
            (R-h,w,z),(L+h,w,z),(L,w-h,z),(L,-w+h,z)]

def pressure(steel,sage):
    m=Mesh()
    S=[(100.95,-3.36,3.52),(106.14,-3.52,3.68),(113.15,-3.77,3.68)]
    for i in range(23):
        f=113.60+i*PITCH
        for d,l in ((0.,-4.72),(.66,-5.36),(1.02,-5.39),(1.27,-4.05),(1.55,-3.66),
                    (3.73,-3.66),(4.20,-4.15)):
            S.append((f+d,l,3.68))
    S.extend(((217.88,-3.76,3.68),(219.36,-3.68,3.51)))
    m.add([bar_outline(z,l,r) for z,l,r in S])
    # Broad round top knob for manually raising the loading stem.
    D=((218.13,0.),(218.13,7.42),(218.34,8.45),(219.05,9.41),(220.32,10.05),
       (221.78,10.17),(222.53,9.76),(222.97,8.01),(223.04,0.))
    m.add([ring_z(r,z,n=120) for z,r in D])
    keys(m.put("Rack | true asymmetric dose teeth and broad reset top",steel),"push")
    m=Mesh()
    P=((99.61,0.),(99.61,23.81),(100.03,25.30),(100.76,26.29),(101.89,26.69),
       (103.62,26.69),(104.50,26.31),(105.51,25.36),(105.90,22.71),(106.14,8.30),
       (106.38,5.63),(108.08,5.17),(112.63,5.03),(113.19,4.38),(113.19,0.))
    m.add([ring_z(r,z,n=180) for z,r in P])
    keys(m.put("Piston | complete fitted dough-driving pressure face",sage),"push")

def product(root,out):
    steel,wood,sage,glass,brass=pbr(root,out)
    barrel(glass);stations(steel,sage,brass);hardware(steel,wood,brass);pressure(steel,sage);dies(steel)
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
    print("H176 built; audit both formats and render",flush=True)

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
        animated=[o for o in doc["nodes"] if o["name"].split(" ")[1] in ("Lever","Palm","Rack","Piston","Pawl")]
        check(len(animated)==5 and all(any(len(p.get("targets",[]))==1 for p in doc["meshes"][o["mesh"]]["primitives"])
                                     for o in animated),"Local GLB retains the indexed cookie press pose")
        tex=[m for m in doc["materials"] if m["name"] in MATS[:2]]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual turned metal and walnut microtexture inputs")
        clear_mat=[m for m in doc["materials"] if m["name"]==MATS[3]]
        check(len(clear_mat)==1 and clear_mat[0].get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0.)>.95,
              "GLB has an optically clear physical barrel material")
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
def motion(o,key):
    K=o.data.shape_keys
    check(K and len(K.key_blocks)==2,"Editable dose position in both local product formats: "+key)
    a,b=K.key_blocks[0],K.key_blocks[1]
    check(abs(b.value)<1.e-6,"Parked default position")
    V=[]
    for q,s in zip(a.data,b.data):
        v=[1000.*i for i in o.matrix_world@q.co]
        w=[1000.*i for i in o.matrix_world@s.co]
        d=(v[0],v[1],v[2]-PITCH) if key in ("Rack","Piston") else turned(*v)
        check(max(abs(i-j) for i,j in zip(w,d))<.007,"Actual stored independent rigid endpoint transforms")
        V.append(w)
    return V

def fit(sc):
    D={k:surface(part(sc,k)) for k in ROLES}
    for k,(_,s) in D.items():
        n={"Bracket":2,"Lever":2,"Rack":2}.get(k,1)
        e=0 if k in ("Barrel","FootRing","TopCap","CapTrim","Bracket","Lever","Rosette","Flora","Ribbon") else 2*n
        check(s["euler"]==e and s["bodies"]==n,f"{k}: geometric topology")
    T,B,G=[D[k][0] for k in ("Barrel","FootRing","TopCap")]
    R,V,Q=[D[k][0] for k in ("Rack","Piston","Pawl")]
    U=[D[k][0] for k in ("Pivot","Lever","Bracket")]
    check(clear(T,(0.,0.,13.),(0,0,1),134.),"Physical dough barrel is hollow and through both sides")
    check(clear(G,(.31,.34,144.),(0,0,1),15.),"Physical axial guide through head")
    barrel=[];piston=[]
    for i in range(36):
        t=i*math.tau/36+.052;c,s=math.cos(t),math.sin(t)
        rain=(c,s,0)
        for z in (33.0,62.87,94.3,100.43,103.47,135.42):
            r=hit(T,0.,0.,z,rain)
            check(26.90<r<26.923,"Real constant cylindrical pressure chamber")
            barrel.append(r)
        r=hit(V,0.,0.,102.8,rain)
        check(26.676<r<26.701,"True piston flat face with close barrel fit")
        piston.append(r)
    clearance=min(barrel)-max(piston)
    check(.205<clearance<.246,"Piston does not touch the loading barrel through its travel")
    tips=[]
    for i in range(16):
        t=i*math.tau/16+.024;c,s=math.cos(t),math.sin(t)
        for y in (-10.45,-6.32,6.32,10.45):
            v=(c,0.,s)
            real=hit(U[0],PX,y,PZ,v)
            sleeve=hit(U[1 if abs(y)<9. else 2],PX,y,PZ,v)
            check(.147<sleeve-real<.222,"Both lever cheeks and both fixed bearing cheeks rotate clear of actual pivot")
            tips.append(sleeve-real)
    teeth=[]
    for i in range(1,22):
        f=113.60+i*PITCH
        a=9.-hit(R,-9.,.13,f+.84,(1,0,0))
        b=9.-hit(R,-9.,.13,f+2.42,(1,0,0))
        check(1.690<a-b<1.753,"True asymmetric index teeth on the axial dough stem")
        teeth.append(a-b)
    clear_first=-5.08-(-9.+hit(R,-9.,0.,168.99,(1,0,0)))
    # This positive check measures left-to-right separation from pawl to tooth.
    rack_face=-9.+hit(R,-9.,0.,168.99,(1,0,0))
    pawl_front=0.02-hit(Q,.02,0.,168.99,(-1,0,0))
    check(.22<rack_face-pawl_front<.60 and abs(clear_first)<.61,
          "Separate indexing toe closely approaches an actual exposed rack step")
    die_sizes=[]
    for j,k in enumerate(("Rosette","Flora","Ribbon")):
        M,S=D[k]
        x,y,z=DIES[j]
        check(clear(M,(x,y,z-1.70),(0,0,1),5.),"True axial opening of every exchangeable cookie die")
        val=[]
        for l in range(48):
            a=l*math.tau/48+.017
            c,s=math.cos(a),math.sin(a)
            r=hit(M,x,y,z+.79,(c,s,0))
            check(abs(r-hole_rad(j,a))<.036,"The reimported shaped opening matches the actual die silhouette")
            val.append(r)
        a0,a1=S["lo_mm"][0],S["hi_mm"][0]
        check(abs(a1-a0-52.84)<.012,"Shared mating diameters for the differently shaped discs")
        die_sizes.append([round(min(val),5),round(max(val),5)])
    check(clear(B,(.19,-.16,-3.),(0,0,1),26.),"Lower holder has actual cookie extrusion passage")
    shoulder=9.05+hit(B,25.87,.37,9.05,(0,0,1))
    rb=hit(B,0.,0.,10.61,(1,0,0))
    check(9.12<shoulder<9.18 and 26.66<rb<26.79,
          "True retaining shoulder holds the interchangeable disks open above tray")
    J={k:motion(part(sc,k),k) for k in ("Rack","Piston","Lever","Palm","Pawl")}
    k=min(J["Piston"],key=lambda v:v[2])
    check(abs(k[2]-(D["Piston"][1]["lo_mm"][2]-PITCH))<.004,"Real dose piston advances one tooth pitch")
    Rm=(min(J["Pawl"],key=lambda v:(abs(v[1])+abs(v[2]-(168.99-PITCH)))*20.-v[0]))
    check(abs(Rm[2]-(168.99-PITCH))<.75 and abs(Rm[0]-pawl_front)<.38,
          "The latched tongue follows the working pitch endpoint rather than losing engagement")
    return dict(barrel_internal_diameter_mm=round(2*min(barrel),5),
                piston_radial_motion_clearance_mm=round(clearance,5),index_pitch_mm=PITCH,
                geometric_displacement_per_index_ml=round(math.pi*min(piston)**2*PITCH/1000.,5),
                exposed_rack_teeth_sampled=len(teeth),minimum_axis_radial_play_mm=round(min(tips),5),
                initial_pawl_to_rack_mm=round(rack_face-pawl_front,5),
                plate_mating_diameter_mm=52.84,working_die_profiles_mm=die_sizes,
                parts={k:v for k,(_,v) in D.items()})
SHOTS={
    "hero":((.010,-.010,.109),(.132,-.221,.152),.389),
    "detail":((.002,-.044,.028),(.122,-.159,.215),.211),
    "drive":((.004,.000,.177),(.120,-.202,.162),.157),
    "use":((.003,-.016,.103),(.130,-.239,.171),.380),
}

def filled(mat,yshift):
    m=Mesh()
    P=((11.20,0.),(11.20,26.17),(12.14,26.55),(14.33,26.58),
       (91.93,26.62),(93.76,26.28),(94.52,25.25),(94.68,20.22),(94.71,0.))
    m.add([ring_z(r,z,194,0.,yshift) for z,r in P])
    m.put("TMP soft butter cookie dough behind a transparent barrel",mat)

def spritz(x,y,k,z,mat):
    m=Mesh()
    A=[]
    for h,p in ((.15,0.),(.15,.78),(.58,.94),(1.37,1.004),(2.68,1.018),(4.29,1.001),
                (6.01,.966),(7.32,.898),(8.20,.84),(8.57,.73),(8.74,.44),(8.77,0.)):
        Q=[]
        if p:
            for t in (j*math.tau/132 for j in range(132)):
                r=p*(hole_rad(k,t)+.18*math.cos(36*t+.43)+.23*math.sin(29*t+.61*z))
                Q.append((x+r*math.cos(t),y+r*math.sin(t),
                          z+h+p*(.11*math.sin(t*19+.2)+.19*math.cos(7*t+.25))))
        else:Q.append((x,y,z+h))
        A.append(Q)
    m.add(A)
    m.put("TMP spritz cookie shaped by real product die "+str((x,y)),mat)

def sheet(mat):
    m=Mesh()
    L=[]
    for z,r in ((-7.78,0.),(-7.78,.958),(-7.18,.981),(-5.49,1.),(-2.01,1.002),(-.67,.99),
                (-.21,.964),(-.13,.897),(-.14,0.)):
        V=[]
        for a in (k*math.tau/176 for k in range(176)):
            c,s=math.cos(a),math.sin(a)
            V.append((100.1*r*math.copysign(abs(c)**.62,c),-20.5+98.2*r*math.copysign(abs(s)**.62,s),z))
        L.append(V if r else [(0.,-20.5,z)])
    m.add(L);m.put("TMP dark smooth baking tray",mat)

def food_stage(yshift):
    dough=plain("TMP soft warm vanilla dough",(.577,.401,.229),.843)
    cooked=plain("TMP pale honey spritz crumb",(.511,.304,.118),.76)
    done=plain("TMP pecan-brown fluted cookie surface",(.450,.239,.091),.748)
    tray=plain("TMP muted dark cocoa baking tray",(.092,.073,.059),.67)
    for a,sc,s in ((cooked,105.,.54),(done,99.,.55),(dough,112.,.27)):
        n=a.node_tree.nodes;l=a.node_tree.links
        q=n.new("ShaderNodeTexNoise");q.inputs["Scale"].default_value=sc
        b=n.new("ShaderNodeBump");b.inputs["Strength"].default_value=s;b.inputs["Distance"].default_value=.00034
        l.new(q.outputs["Fac"],b.inputs["Height"]);l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    sheet(tray);filled(dough,yshift)
    spritz(0.,yshift,0,-.13,dough)
    spritz(-41.1,-28.6,0,-.13,cooked)
    spritz(20.4,-46.5,0,-.13,done)
    spritz(-27.1,-81.1,1,-.13,cooked)
    spritz(43.1,-95.3,2,-.13,done)

def stage_pose(sc,view):
    if view=="use":
        t=Matrix.Translation((0.,.026,0.))
        for k in ROLES:
            o=part(sc,k);o.matrix_world=t@o.matrix_world
            if k in ("Palm","Lever","Pawl","Rack","Piston"):
                o.data.shape_keys.key_blocks[1].value=1.
            if k in ("Flora","Ribbon"):
                o.hide_render=True
        food_stage(26.)
    elif view=="detail":
        for k,xyz in (("Rosette",(0.,-.062,-.00870)),("Flora",(-.008,.011,0.)),("Ribbon",(.014,.027,0.))):
            o=part(sc,k);o.matrix_world=Matrix.Translation(xyz)@o.matrix_world
    elif view=="drive":
        for k in ("Palm","Lever","Pawl","Rack","Piston"):
            part(sc,k).data.shape_keys.key_blocks[1].value=1.

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h176-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H176 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00786 if view=="use" else -.00006
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary warm slate-chestnut counter",(.071,.055,.047),.83))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.190,-.253,.318),33.8,.226,.187,(1,.941,.866)),
        ((.244,.117,.331),21.3,.188,.149,(.911,.951,1)),
        ((.167,-.182,.162),7.7,.091,.176,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.004,-.015,.087))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.14
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h176-render-",dir=out) as tmpdir:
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
    print("H176 PNG SAVED",dest,flush=True)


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


# END H176 RECIPE
