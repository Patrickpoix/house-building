"""H150 - "Evening Pop": original hand-cranked stovetop popcorn pot.
Enamel and steel vessel, direct vertical crank instead of a copied horizontal
drive, a true near-bottom stirring rod and a vented articulated loading flap.
Temporary recognizable dry kernels or popped corn only in photographs.
Official reference for the hand-stirred cookware category, not a replica:
https://whirleypopshop.com/product/stainless-steel-platinum-series-stovetop-popcorn-popper/
https://whirleypopshop.com/product/stainless-steel-whirley-pop-stovetop-popcorn-popper-with-metal-gears-gb/
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail|open|use.
"""
import argparse
import json
import math
from pathlib import Path
import re
import random
import struct
import sys
import tempfile

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

ASSET="H150"
RL=111.20
XH=25.0
ZH=158.68
SL=1.55
WING=XH+SL
SPLIT=XH-SL
YJ=(58.,-58.)
CR=-43.4
ROLES=("Pot","Fixed","Flap","HingeFixed","HingeFlap","HingePins","HingeMountFixed","HingeMountFlap",
       "Sleeve","Shaft","CrankArm","Knob","Wiper","Mount","Handle")
MATS=("H150 glazed warm brick exterior","H150 satin stainless food vessel and drive","H150 warm oil-rubbed alder grips")
BC={"HingeFixed":4,"HingeFlap":2,"HingePins":2,"HingeMountFixed":4,"HingeMountFlap":2}
E={"Fixed":0,"Flap":-14,"HingeFixed":0,"HingeFlap":0,"HingePins":4,
   "HingeMountFixed":8,"HingeMountFlap":4,"Sleeve":0}
MOVING=("Flap","HingeFlap","HingeMountFlap")
POT=(
    (0.,0.),(66.,0.),(85.8,0.),(93.22,.08),(98.44,.48),(101.38,1.91),(103.79,4.37),
    (105.13,8.27),(105.75,13.47),(106.67,24.36),(107.80,39.71),(109.11,58.23),
    (109.89,76.77),(110.19,91.03),(110.38,109.73),(110.59,128.28),(110.77,141.78),
    (110.96,146.92),(111.09,148.23),(111.62,149.36),(111.82,150.59),(111.40,151.68),
    (110.92,152.07),(110.19,152.12),(109.15,151.82),(108.69,151.11),(108.51,150.15),
    (108.58,147.09),(108.54,141.65),(108.31,128.26),(108.15,109.66),(107.90,91.10),
    (107.51,76.79),(106.90,58.27),(105.58,39.61),(104.41,24.48),(103.49,14.48),
    (102.80,10.16),(101.04,7.93),(97.62,6.88),(89.14,6.63),(65.15,6.63),(0.,6.63))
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
    q=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=q[None,:],q[:,None]
    t=math.tau
    d=.52*np.sin(t*(3.78*x+4.21*y))+.31*np.cos(t*(10.1*x-8.3*y))
    f=.53*np.cos(t*(192*x+311*y))+.28*np.sin(t*(322*x-281*y))+.13*np.cos(t*(501*x+331*y))
    brick=material(out,MATS[0],np.array((.331,.101,.060),dtype=np.float32)*
                   (1+(.081*d+.049*f)[...,None]),.392+.051*d+.031*f,
                   .0092*(.50*f+.19*d),220.)
    brick.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.19
    weave=.54*np.sin(t*(2.3*x+371*y+.22*d))+.29*np.cos(t*(5.13*x+620*y))
    mark=.49*np.sin(t*(2.3*x+109*y))+.26*np.cos(t*(4.34*x+173*y))
    metal=material(out,MATS[1],np.array((.461,.426,.364),dtype=np.float32)*
                   (1+(.031*d+.043*weave+.023*mark)[...,None]),
                   .376+.046*weave+.031*mark,.0036*(.55*weave+.16*mark),149.)
    metal.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.86
    warm=.54*np.sin(t*(3.28*x+38.1*y+.48*d))+.31*np.cos(t*(4.59*x+56.1*y+.29*d))
    streak=.61*np.cos(t*(4*x+184*y+.40*warm))+.27*np.sin(t*(7*x+319*y))
    pore=(.5+.5*np.sin(t*(3.9*x+229*y+.54*warm)))**10
    alder=material(out,MATS[2],np.array((.459,.254,.105),dtype=np.float32)*
                   (1+(.143*d+.162*warm+.067*streak-.142*pore)[...,None]),
                   .457+.055*warm+.045*pore,.015*(.44*warm+.33*streak-.28*pore),67.)
    alder.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.142
    return brick,metal,alder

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
        uv=me.uv_layers.new(name="Vitreous enamel, satin steel and alder charts")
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























def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

def sp(x,p):
    return math.copysign(abs(x)**p,x)

def face_height(x,y):
    return 153.58+3.30*max(0.,1.-(x*x+y*y)/(RL*RL))

def pot(brick,steel):
    M=Mesh()
    n=192
    M.add([[(0.,0.,z)] if r==0. else [(r*math.cos(j*math.tau/n),r*math.sin(j*math.tau/n),z)
            for j in range(n)] for r,z in POT])
    return M.put("Pot | one closed-bottom enameled vessel with formed steel interior",brick,interior=(steel,18*n))

def fixed(m):
    M=Mesh()
    exit_a=math.acos(SPLIT/RL)
    angles=sorted({j*math.tau/288 for j in range(288)}|{exit_a,math.tau-exit_a})
    S=[]
    for h in (0.,-1.76):
        q=[]
        for a in angles:
            c,s=math.cos(a),math.sin(a)
            r=min(RL,SPLIT/c) if c>0 else RL
            x,y=r*c,r*s
            q.append((x,y,face_height(x,y)+h))
        S.append(M.loop(q))
    # The zero-width boundary at the circular/split junction is avoided by
    # mapping both ring faces to the identical explicitly inserted angle.
    bore=[]
    for r,z in ((5.88,156.835),(5.71,156.61),(5.71,155.35),(5.86,155.11)):
        bore.append(M.loop([(*polar(r,a),z) for a in angles]))
    M.join(S[0],bore[0])
    for a,b in zip(bore,bore[1:]):M.join(a,b)
    M.join(bore[-1],S[-1])
    M.join(S[-1],S[0])
    return M.put("Fixed | full steel lid deck with real spindle hole",m)

def hinge_pivot(ob):
    shift=Vector((.001*XH,0.,.001*ZH))
    ob.data.transform(Matrix.Translation(-shift))
    ob.location=shift
    return ob

def vent_y():
    y=math.sqrt(RL*RL-WING*WING)
    return (-y,-72.55,-48.38,-25.14,0.,24.94,48.37,72.51,y)

def ventrow(i):
    q=vent_y()
    yc=.5*(q[i]+q[i+1])
    xc=WING+.59*(math.sqrt(RL*RL-yc*yc)-WING)
    return yc,xc

def flap(m):
    M=Mesh()
    Y=vent_y()
    D={}
    edges=lambda y:((WING if abs(y)>Y[-1]-.000000001 else math.sqrt(max(0.,RL**2-y*y))),WING)
    def node(x,y,top):
        k=(round(x,9),round(y,9),top)
        if k not in D:
            D[k]=M.loop([(k[0],k[1],face_height(k[0],k[1])-(0 if top else 1.76))])[0]
        return D[k]
    ys=[]
    for i,(a,b) in enumerate(zip(Y,Y[1:])):
        y=[a if j==0 else b if j==36 else a+(b-a)*j/36 for j in range(37)]
        ys.extend(y if i==0 else y[1:])
        def line(u):
            right,left=edges(u)
            return [(left+(right-left)*j/20,u) for j in range(21)]
        v=list(dict.fromkeys(line(a)+[(edges(u)[0],u) for u in y[1:-1]]+
                             line(b)[::-1]+[(WING,u) for u in y[-2:0:-1]]))
        top=[node(x,y,True) for x,y in v]
        bot=[node(x,y,False) for x,y in v]
        cy,cx=ventrow(i)
        hole=[]
        for scale,z in ((1.109,0.0),(1.,-.256),(1.,-1.504),(1.109,-1.76)):
            row=[]
            for x,y in v:
                dx,dy=x-cx,y-cy
                q=math.hypot(dx/3.24,dy/5.20)/scale
                xx,yy=cx+dx/q,cy+dy/q
                row.append((xx,yy,face_height(xx,yy)+z))
            hole.append(M.loop(row))
        M.join(top,hole[0])
        for a,b in zip(hole,hole[1:]):M.join(a,b)
        M.join(hole[-1],bot)
    outside=list(dict.fromkeys([(edges(y)[0],y) for y in ys]+[(WING,y) for y in ys[-2:0:-1]]))
    M.join([node(x,y,False) for x,y in outside],[node(x,y,True) for x,y in outside])
    return hinge_pivot(M.put("Flap | hinged forward steel lid with eight real steam slots",m))

def h_ranges(moving):
    if moving:return [(y-5.10,y+5.10) for y in YJ]
    return [(y-13.12,y-5.44) for y in YJ]+[(y+5.44,y+13.12) for y in YJ]

def hinge(moving,m):
    M=Mesh()
    n=88
    for a,b in h_ranges(moving):
        seq=((2.10,a),(1.96,a+.15),(1.89,a+.38),(1.89,b-.38),(1.96,b-.15),(2.10,b),
             (4.06,b),(4.29,b-.19),(4.43,b-.42),(4.43,a+.42),(4.29,a+.19),(4.06,a))
        M.add([[(XH+r*math.cos(j*math.tau/n),y,ZH+r*math.sin(j*math.tau/n)) for j in range(n)]
                for r,y in seq],close=True)
    name=("HingeFlap" if moving else "HingeFixed")+" | interleaved real Y-axis sleeves"
    ob=M.put(name,m)
    return hinge_pivot(ob) if moving else ob

def pins(m):
    M=Mesh()
    n=76
    P=((1.91,-14.44),(2.46,-14.27),(2.58,-14.04),(2.58,-13.81),(2.31,-13.54),
       (1.76,-13.37),(1.743,-13.25),(1.743,13.25),(1.76,13.37),(2.31,13.54),
       (2.58,13.81),(2.58,14.04),(2.46,14.27),(1.91,14.44))
    for y0 in YJ:
        M.add([[(XH+r*math.cos(j*math.tau/n),y0+y,ZH+r*math.sin(j*math.tau/n)) for j in range(n)]
               for r,y in P])
    return M.put("HingePins | two true axle pins with retained heads",m)

def hinge_mount(moving,m):
    M=Mesh()
    s=1. if moving else -1.
    p=((3.26,155.72,1.33,1.68),(4.72,154.95,2.43,1.51),(7.28,154.3,2.74,1.17),
       (10.97,154.45,2.60,1.15),(12.86,154.41,1.66,.95))
    for a,b in h_ranges(moving):
        y=.5*(a+b)
        M.add([[(XH+s*x,y+w*sp(math.cos(j*math.tau/48),.68),z+h*sp(math.sin(j*math.tau/48),.73))
                for j in range(48)] for x,z,w,h in p])
    obj=M.put(("HingeMountFlap" if moving else "HingeMountFixed")+" | seated knuckle arms",m)
    return hinge_pivot(obj) if moving else obj

def sleeve(m):
    M=Mesh()
    seq=((3.14,153.88),(3.064,154.31),(3.064,169.27),(3.17,169.74),
         (5.45,169.74),(6.18,169.61),(6.61,168.94),(6.67,164.27),(6.91,163.46),
         (7.99,162.91),(9.01,162.35),(9.17,161.62),(9.02,158.39),(8.71,157.31),
         (7.52,156.83),(5.69,156.64),(5.62,154.46),(5.33,153.88))
    M.add([[(*polar(r,i*math.tau/112),z) for i in range(112)] for r,z in seq],close=True)
    return M.put("Sleeve | through bored support of the drive spindle",m)

def shaft(m):
    M=Mesh()
    seq=((2.44,9.86),(2.82,10.14),(2.94,10.64),(2.94,14.14),(2.86,14.67),(2.82,153.4),
         (2.89,154.16),(2.89,175.62),(2.86,178.71),(2.63,179.41),(2.29,179.52))
    M.add([[(*polar(r,i*math.tau/112),z) for i in range(112)] for r,z in seq])
    return M.put("Shaft | true independently editable drive spindle",m)

def crank(m):
    M=Mesh()
    seq=((-47.35,1.93,175.95,1.58),(-45.75,3.92,176.72,2.97),
         (-41.80,5.38,177.45,3.26),(-34.33,4.91,177.68,2.91),(-16.18,4.43,177.42,2.61),
         (-4.18,4.43,176.54,2.22),(1.28,3.40,175.66,1.91),(2.24,1.92,175.53,1.53))
    M.add([[(x,w*sp(math.cos(j*math.tau/72),.76),z+h*sp(math.sin(j*math.tau/72),.72))
            for j in range(72)] for x,w,z,h in seq])
    return M.put("CrankArm | real radial metal hand-crank",m)

def knob(m):
    M=Mesh()
    seq=((3.39,178.76),(4.02,179.10),(4.11,181.86),(4.43,182.96),(6.42,184.41),
         (8.63,186.71),(10.26,189.86),(10.83,193.05),(10.78,198.18),(10.30,201.91),
         (9.68,203.68),(8.43,205.16),(6.91,205.87),(4.14,206.15))
    M.add([[(CR+r*math.cos(j*math.tau/104),r*math.sin(j*math.tau/104),z)
            for j in range(104)] for r,z in seq])
    return M.put("Knob | shaped alder spinner knob",m)

def wiper(m):
    M=Mesh()
    seq=((-95.1,4.0,11.76,.83),(-94.87,4.25,11.73,1.14),(-93.95,4.27,11.70,1.28),
         (-84.14,4.91,11.57,1.30),(-74.39,4.80,11.35,1.30),(-61.96,4.11,11.17,1.29),
         (-43.2,2.63,11.05,1.28),(-24.91,.96,10.91,1.24),(0.,0.,10.90,1.29),
         (24.91,-.96,10.91,1.24),(43.2,-2.63,11.05,1.28),(61.96,-4.11,11.17,1.29),
         (74.39,-4.80,11.35,1.30),(84.14,-4.91,11.57,1.30),(93.95,-4.27,11.70,1.28),
         (94.87,-4.25,11.73,1.14),(95.1,-4.0,11.76,.83))
    M.add([[(x,y+r*math.cos(j*math.tau/56),z+r*math.sin(j*math.tau/56))
            for j in range(56)] for x,y,z,r in seq])
    return M.put("Wiper | continuous real low pan stirrer",m)

def mount(m):
    M=Mesh()
    p=((-146.49,10.29,128.01,4.17),(-142.18,10.78,127.57,4.22),
       (-129.22,10.34,124.11,4.26),(-118.95,11.03,120.35,4.13),
       (-110.38,14.08,116.73,5.46),(-108.67,13.09,115.84,5.05))
    M.add([[(x,w*sp(math.cos(j*math.tau/72),.61),z+h*sp(math.sin(j*math.tau/72),.74))
            for j in range(72)] for x,w,z,h in p])
    return M.put("Mount | raised satin thumb-grip flange",m)

def handle(m):
    M=Mesh()
    P=((-249.6,5.8,130.,5.27),(-248.66,8.32,130.,6.69),(-246.97,10.3,130.,8.12),
       (-244.30,11.39,130.,9.42),(-236.12,12.78,130.,10.23),(-222.74,13.73,129.66,10.63),
       (-203.59,13.64,129.19,10.39),(-186.27,12.40,128.84,9.47),(-169.48,11.67,127.96,8.78),
       (-152.28,11.48,127.11,8.05),(-142.38,10.44,126.70,7.20),(-136.92,9.41,125.94,6.41),
       (-135.0,8.17,125.12,5.32))
    M.add([[(x,b*sp(math.cos(j*math.tau/96),.715),z+h*sp(math.sin(j*math.tau/96),.752))
            for j in range(96)] for x,b,z,h in P])
    return M.put("Handle | hearth-warm alder ergonomically shaped pot handle",m)

def product(root,out):
    brick,metal,wood=pbr(root,out)
    pot(brick,metal);fixed(metal);flap(metal)
    hinge(False,metal);hinge(True,metal);pins(metal)
    hinge_mount(False,metal);hinge_mount(True,metal)
    sleeve(metal);shaft(metal);crank(metal);knob(wood);wiper(metal);mount(metal);handle(wood)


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
    print("H150 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==9 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Nine packed enamel, metal and alder 2K maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS]
        check(len(tex)==3 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked enamel, metal and alder PBR")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only intended product meshes")
    for k in MOVING:
        check((part(sc,k).matrix_world.translation-Vector((.001*XH,0.,.001*ZH))).length<.00002,
              "The shared editable loading flap axis survives the two saved formats")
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











def cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

def hull(P):
    P=sorted({(round(x,8),round(z,8)) for x,z in P})
    Q=[];R=[]
    for seq,I in ((P,Q),(reversed(P),R)):
        for p in seq:
            while len(I)>1 and cross(I[-2],I[-1],p)<1.e-8:I.pop()
            I.append(p)
    return Q[:-1]+R[:-1]

def sat(A,B):
    sep=-999.
    for P in (A,B):
        for (x,z),(a,b) in zip(P,P[1:]+P[:1]):
            u,v=z-b,a-x
            k=math.hypot(u,v)
            u,v=u/k,v/k
            M=[u*x+v*z for x,z in A]; N=[u*x+v*z for x,z in B]
            sep=max(sep,min(M)-max(N),min(N)-max(M))
    return sep

def measured(ob):
    return [tuple(1000.*v for v in ob.matrix_world@p.co) for p in ob.data.vertices]

def project(P,angle):
    c,s=math.cos(angle),math.sin(angle)
    return [(XH+(x-XH)*c+(z-ZH)*s,y,ZH-(x-XH)*s+(z-ZH)*c) for x,y,z in P]

def fit(sc):
    B={k:surface(part(sc,k)) for k in ROLES}
    T={k:b[0] for k,b in B.items()}
    V={k:b[1] for k,b in B.items()}
    lo=[min(v["lo_mm"][i] for v in V.values()) for i in range(3)]
    hi=[max(v["hi_mm"][i] for v in V.values()) for i in range(3)]
    dims=[h-l for l,h in zip(lo,hi)]
    check(361.31<dims[0]<361.53 and 223.52<dims[1]<223.75 and 206.04<dims[2]<206.26 and abs(lo[2])<.011 and
          all(v["bodies"]==BC.get(k,1) and v["euler"]==E.get(k,2) for k,v in V.items()),
          f"Stovetop vessel, direct drive, two hinge pins and actual eight vent ports {dims,lo,hi}")
    pot=T["Pot"];wiper=T["Wiper"];shaft=T["Shaft"];bush=T["Sleeve"]
    floors=[]
    outer=[]
    for i in range(48):
        t=(i+.43)*math.tau/48
        for r in (7.62,34.92,88.44,94.03):
            x,y=polar(r,t)
            floors.append(45.-hit(pot,x,y,45.,(0,0,-1)))
        u,v=math.cos(t),math.sin(t)
        rim=hit(pot,0.,0.,11.46,(u,v,0.))
        outer.append(rim-95.7)
    blade=[]
    for x in (-94.2,-78.1,-64.1,-38.65,-12.31,0.,27.12,61.59,87.24,94.20):
        y=-4.1*math.sin(x*.015)
        p=29.-hit(wiper,x,y,29.,(0,0,-1))
        q=1.+hit(wiper,x,y,1.,(0,0,1))
        base=35.-hit(pot,x,y,35.,(0,0,-1))
        blade.append(q-base)
        check(p-q>.78,"Actual submerged-zone solid stir paddle must be thick")
    check(2.94<min(blade) and max(blade)<4.22 and min(outer)>7.05,
          f"Real near-floor paddle and unobstructed rim in all circular stir positions {min(blade),max(blade),min(outer)}")
    shaftfit=[]
    for z in (155.02,159.35,166.25,168.99):
        for i in range(44):
            a=(i+.29)*math.tau/44
            u,v=polar(1.,a)
            r=hit(bush,0.,0.,z,(u,v,0.))
            p=hit(shaft,0.,0.,z,(u,v,0.))
            shaftfit.append(r-p)
    contact=[]
    for i in range(32):
        a=(i+.24)*math.tau/32
        u,v=polar(1.,a)
        r=hit(T["Fixed"],0.,0.,155.61,(u,v,0.))
        contact.append(r-5.62)
    check(.159<min(shaftfit) and max(shaftfit)<.192 and .068<min(contact) and max(contact)<.115 and
          180.-hit(T["Wiper"],.05,0.,180.,(0,0,-1))>11.95 and
          205.-hit(T["CrankArm"],CR,0.,205.,(0,0,-1))>179.40 and
          205.-hit(T["CrankArm"],-1.1,0.,205.,(0,0,-1))>177.52,
          "Coaxial through lid support and actual drive overlap at blade and crank")
    journal=[]
    axial=[]
    hinge_mounting=[]
    for y in YJ:
        for moving,yy in ((False,y-9.11),(True,y),(False,y+9.27)):
            x=XH+(3.43 if moving else -3.43)
            arm="HingeMountFlap" if moving else "HingeMountFixed"
            hub="HingeFlap" if moving else "HingeFixed"
            zbot=148.+hit(T[hub],x,yy,148.,(0,0,1.))
            ztop=173.-hit(T[arm],x,yy,173.,(0,0,-1.))
            hinge_mounting.append(ztop-zbot)

        for label,yy in (("HingeFixed",y-9.31),("HingeFlap",y),("HingeFixed",y+9.34)):
            for k in range(24):
                a=(k+.26)*math.tau/24
                u,v=polar(1.,a)
                r=hit(T[label],XH,yy,ZH,(u,0.,v))
                p=hit(T["HingePins"],XH,yy,ZH,(u,0.,v))
                journal.append(r-p)
        for s in (-1.,1.):
            a=hit(T["HingeFixed"],XH+2.7,y,ZH,(0,s,0.))
            b=hit(T["HingeFlap"],XH+2.7,y,ZH,(0,s,0.))
            axial.append(a-b)
    check(.137<min(journal) and max(journal)<.158 and .327<min(axial) and max(axial)<.351 and min(hinge_mounting)>.53,
          f"Actual retained axles in the radial hinges and axial interleave {min(journal),max(journal),min(axial),max(axial)}")
    vents=[]
    for i in range(8):
        y,x=ventrow(i)
        for dx,dy in ((0.,0.),(-1.44,0.),(1.54,0.),(0.,2.26),(0.,-2.21)):
            check(clear(T["Flap"],(x+dx,y+dy,146.),(0,0,1.),15.),"Real non-opaque through steam holes in flap")
            vents.append((x+dx,y+dy))
    solid=measured(part(sc,"Flap"))
    deck=hull([(x,z) for x,y,z in measured(part(sc,"Fixed"))])
    arm=hull([(x,z) for k in ("CrankArm","Knob") for x,y,z in measured(part(sc,k))])
    safe=[]
    for j in range(57):
        u=math.radians(-88.)*j/56.
        q=hull([(x,z) for x,y,z in project(solid,u)])
        safe.append(min(sat(q,deck),sat(q,arm)))
    check(min(safe)>2.89,"Flap sweep proved against actual crank ensemble and fixed deck silhouettes")
    capacity=0.
    N0=84; z0=6.8; z1=144.0
    last=None
    for j in range(N0+1):
        z=z0+(z1-z0)*j/N0
        r=hit(pot,0.,0.,z,(1.,0.,0.))
        a=math.pi*r*r
        if last is not None:capacity+=(a+last)*.5*(z1-z0)/N0*.000001
        last=a
    check(4.48<capacity<5.47,"Whole usable cavity measured, excluding dry headspace")
    return dict(dimensions_mm=[round(d,4) for d in dims],mesh_parts=V,
                proof=dict(approx_litres_at_144_mm=round(capacity,5),
                           true_loading_flap_steam_holes=8,trusted_vent_probes=len(vents),
                           direct_crank_to_blade_shape_definition=True,
                           actual_spindle_to_guide_radial_clearance_mm=[round(min(shaftfit),4),round(max(shaftfit),4)],
                           loading_hinge_radial_clearance_mm=[round(min(journal),4),round(max(journal),4)],
                           loading_hinge_axial_clearance_mm=[round(min(axial),4),round(max(axial),4)],
                           stirrer_bottom_clearance_mm=[round(min(blade),4),round(max(blade),4)],
                           minimum_circular_stirrer_clearance_mm=round(min(outer),4),
                           independent_flap_sweep_samples=len(safe),
                           minimum_loading_flap_clearance_mm=round(min(safe),4)),
                limitations="Digital functional geometry, no physical popping, torque, stove compatibility or safety test.")


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h150-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H150 QA",json.dumps(q),flush=True)
    return sc,q













def prop_ovoid(M,x,y,z,axes,a,phase,n=20):
    u,v,w=axes
    Q=[[(x,y,z-w)]]
    for i in range(1,13):
        t=math.pi*i/13
        q=[]
        for j in range(n):
            b=j*math.tau/n
            ripple=1.+.10*math.cos(3*b+phase)*math.sin(t)**2+.053*math.sin(5*b-phase+2*t)
            p=u*math.sin(t)*math.cos(b)*ripple
            k=v*math.sin(t)*math.sin(b)*ripple
            q.append((x+p*math.cos(a)-k*math.sin(a),y+p*math.sin(a)+k*math.cos(a),z-w*math.cos(t)))
        Q.append(q)
    Q.append([(x,y,z+w)])
    M.add(Q)

def kernel_positions():
    gen=random.Random(15028)
    anchors=[]
    for _ in range(800):
        x,y=gen.uniform(-88,88),gen.uniform(-88,88)
        if x*x+y*y>91.2**2 or abs(y)<6.6:continue
        if any(math.hypot(x-v,y-w)<8.79 for v,w in anchors):continue
        anchors.append((x,y))
        if len(anchors)==52:break
    return anchors

def stage_raw():
    gen=random.Random(15060)
    groups=[Mesh() for i in range(3)]
    colors=((.764,.427,.077),(.621,.292,.045),(.841,.510,.111))
    for i,(x,y) in enumerate(kernel_positions()):
        w=gen.uniform(2.45,3.27)
        prop_ovoid(groups[i%3],x,y,6.71+w,(gen.uniform(3.4,4.01),gen.uniform(2.48,3.15),w),
                   gen.random()*math.tau,gen.random()*math.tau,18)
    for j,g in enumerate(groups):
        g.put("Set dry popping corn | temporary "+str(j+1),plain("Set dry maize color "+str(j+1),colors[j],.56))

def popped_positions():
    g=random.Random(15087)
    points=[]
    for layer,r,minimum,count in ((102.,92.83,15.4,41),(119.,93.77,14.6,57),(135.,91.,13.2,66),
                                  (147.,65.,12.9,28)):
        layer_xy=[]
        for _ in range(2600):
            x,y=g.uniform(-r,r),g.uniform(-r,r)
            if x*x+y*y>r*r or any(math.hypot(x-u,y-v)<minimum for u,v in layer_xy):
                continue
            layer_xy.append((x,y))
            points.append((x,y,layer+g.uniform(-3.5,3.3),g.uniform(4.6,6.89),g.random()*math.tau))
            if len(layer_xy)>=count:
                break
    return points

def stage_popped():
    g=random.Random(15001)
    popped=[Mesh() for i in range(4)]
    shell=Mesh()
    warm=((.744,.636,.403),(.784,.710,.537),(.829,.728,.532),(.680,.574,.393))
    for j,(x,y,z,r,a) in enumerate(popped_positions()):
        G=popped[j%4]
        for v in range(4):
            t=a+v*2.12
            u=x+.65*r*math.cos(t)*g.uniform(.7,1.08)
            w=y+.65*r*math.sin(t)*g.uniform(.73,1.06)
            h=z+r*g.uniform(-.20,.40)
            prop_ovoid(G,u,w,h,(r*g.uniform(.70,1.06),r*g.uniform(.63,.96),r*g.uniform(.59,.86)),t,g.random()*math.tau,15)
        if j%4:
            prop_ovoid(shell,x-.11*r*math.cos(a),y+.13*r*math.sin(a),z+.32*r,
                       (r*.36,r*.23,r*.19),a,g.random()*6,12)
    for j,G in enumerate(popped):
        G.put("Set actual cupped popped kernels | temporary "+str(j),plain("Set golden pale kernel "+str(j),warm[j],.66))
    shell.put("Set toasted kernel centers | temporary",plain("Set ochre hull center",(.34,.164,.058),.67))

def stage_pose(sc,view):
    if view in ("open","use"):
        for k in MOVING:
            part(sc,k).rotation_euler.y-=math.radians(74. if view=="open" else 88.)
        for k in ("Shaft","CrankArm","Knob","Wiper"):
            part(sc,k).rotation_euler.z+=math.radians(31. if view=="open" else 57.)
        if view=="open":
            stage_raw()
        else:
            stage_popped()


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00004
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary warm ink and flax studio surface",(.108,.091,.073),.84))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.343,-.394,.499),62,.483,.279,(1,.951,.881)),
        ((.337,.251,.429),46,.334,.282,(.915,.953,1)),
        ((.132,-.228,.184),8.0,.166,.107,(1,.944,.893))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((-.025,0.,.113))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((-.059,0.,.094),(.241,-.406,.312),.502),
        "detail": ((-.017,.001,.144),(.102,-.252,.229),.291),
        "open": ((-.044,-.001,.120),(.279,-.432,.357),.519),
        "use": ((-.045,-.004,.119),(.254,-.444,.329),.529),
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
        orient=orient @ Quaternion((0,0,1),math.radians(6.1))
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
    scene.view_settings.exposure=-1.21
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h150-render-",dir=out) as tmpdir:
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
    print("H150 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","open","use"),nargs="?",default="hero")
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

# END H150 RECIPE
