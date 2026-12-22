"""H155 Sunday Sheet, original manual pasta-sheet roller with keyed drive,
working slot, walnut crank-grip and table edge mounting. Illustrative only.
References: https://www.marcato.it/products/atlas-roller
https://imperia.com/product/sfogliatrice-imperia-ipasta-classic/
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

ASSET="H155"
YA=-19.65
YB=19.65
Z=103.4
YC=-77.85
ZC=142.90
XT=-62.4
YT=-47.5
PITCH=math.tau/20
ROLES=("Base","Feet","Towers","BearingA","BearingB","RollA","RollB","Gears","Cover","Socket",
       "Arm","Handle","Pin","Selector","WitnessMarks","Clamp","ClampBoss","ClampScrew","ClampPad","Tommy")
PIV={"RollA":(0.,YA,Z),"RollB":(0.,YB,Z),"Socket":(99.,YA,Z),"Arm":(99.,YA,Z)}
COUNTS={"Feet":4,"Towers":4,"BearingA":2,"BearingB":2,"Gears":2,"WitnessMarks":10}
EULER={"Feet":8,"Towers":0,"BearingA":0,"BearingB":0,"Gears":0,"Handle":0,"WitnessMarks":20,"ClampBoss":0}
MATS=("H155 paprika powder coat","H155 brushed warm steel","H155 red walnut","H155 champagne bronze","H155 graphite rubber")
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
    x,y=u[None,:],u[:,None]; t=math.tau
    cloud=.51*np.sin(t*(5.84*x+7.43*y))+.29*np.cos(t*(8.5*x-10.2*y))
    dust=.55*np.cos(t*(272*x+389*y))+.32*np.sin(t*(293*x-397*y))
    brush=.58*np.sin(t*(391*x+2.82*y+.23*cloud))+.29*np.sin(t*(621*x+4.71*y))
    grain=.53*np.sin(t*(45.4*x+2.44*y+.38*cloud))+.24*np.cos(t*(88.36*x+5.03*y))
    coat=material(out,MATS[0],np.array((.374,.105,.057),dtype=np.float32)*(1+(.058*cloud+.041*dust)[...,None]),
                  .41+.038*cloud+.04*dust,.010*(.29*cloud+.53*dust),91.)
    steel=material(out,MATS[1],np.array((.450,.410,.355),dtype=np.float32)*(1+(.069*cloud+.036*brush+.018*dust)[...,None]),
                  .411+.049*brush+.029*cloud,.009*(.53*brush+.23*dust),89.)
    wood=material(out,MATS[2],np.array((.364,.144,.061),dtype=np.float32)*(1+(.16*cloud+.16*grain+.051*dust)[...,None]),
                  .455+.043*grain+.033*dust,.013*(.21*dust+.52*grain),78.)
    coat.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.21
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.81
    wood.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.17
    brass=plain(MATS[3],(.341,.226,.122),.43)
    brass.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.67
    return coat,steel,wood,brass,plain(MATS[4],(.042,.038,.032),.67)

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
        uv=me.uv_layers.new(name="Steel axis and walnut grain")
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


def sgn(x,p):
    return math.copysign(abs(x)**p,x)

def cx(x,y,z,r,n=96):
    return [(x,y+r*math.cos(math.tau*i/n),z+r*math.sin(math.tau*i/n)) for i in range(n)] if r else [(x,y,z)]

def cyl(m,y,z,P,n=96,close=False):
    m.add([cx(x,y,z,r,n) for x,r in P],close=close)

def cz(x,y,z,r,n=80):
    return [(x+r*math.cos(math.tau*i/n),y+r*math.sin(math.tau*i/n),z) for i in range(n)] if r else [(x,y,z)]

def slab(m,x,y,P,p=.31):
    m.add([[(x+a*sgn(math.cos(t),p),y+b*sgn(math.sin(t),p),z) for t in
            (i*math.tau/128 for i in range(128))] for z,a,b in P])

def base(red,rubber):
    m=Mesh();slab(m,0.,-1.,((3.48,91.74,55.9),(4.11,94.9,58.21),(7.8,95.78,59.37),
             (11.58,94.2,58.2),(13.24,91.42,55.6)))
    m.put("Base | chamfered dark paprika platform",red)
    m=Mesh()
    for x in (-76.9,76.9):
        for y in (-44.5,43.9):slab(m,x,y,((.17,12.12,8.9),(.68,13.64,10.32),
                  (3.04,13.92,10.58),(3.52,12.72,9.87)),.45)
    m.put("Feet | four non-slip countertop contacts",rubber)

def slotted(t,r,d):
    u,v=abs(math.cos(t)),abs(math.sin(t))
    return r/v if r*u<d*v else d*u+math.sqrt(r*r-d*d*v*v)

def columns(red,brass):
    m=Mesh()
    for side in (-1,1):
        for y,d in ((YA,0.),(YB,2.2)):
            P=[]
            for x,a,lo,hi in ((75.73,16.1,89.2,24.3),(76.39,17.42,90.3,25.68),(78.4,18.01,90.31,26.56),
                (87.88,17.99,90.31,26.57),(90.1,16.94,90.1,25.61),(90.9,15.6,89.77,24.27)):
                pts=[]
                for i in range(128):
                    t=i*math.tau/128; u,v=math.cos(t),sgn(math.sin(t),.70)
                    pts.append((side*x,y+a*sgn(u,.67)+math.copysign(1.,y)*1.19*max(0.,-v),Z+v*(hi if v>=0 else lo)))
                P.append(pts)
            for x,r in ((90.9,10.15),(90.38,9.75),(76.21,9.75),(75.73,10.13)):
                P.append([(side*x,y+slotted(t,r,d)*math.cos(t),Z+slotted(t,r,d)*math.sin(t))
                          for t in (i*math.tau/128 for i in range(128))])
            m.add(P,close=True)
    m.put("Towers | four flared legs with round and floating bores",red)
    for y,label in ((YA,"BearingA"),(YB,"BearingB")):
        m=Mesh()
        for k in (-1,1):cyl(m,y,Z,[(k*x,r) for x,r in ((75.49,8.58),(75.91,9.49),(90.88,9.49),
               (91.07,10.13),(92.33,10.13),(92.57,9.51),(92.57,6.43),(92.21,6.35),(75.74,6.35),(75.49,6.52))],close=True)
        m.put(label+" | paired bronze bushing inserts",brass)

def pivot(ob,k):
    p=Vector(tuple(v*.001 for v in PIV[k]));ob.data.transform(Matrix.Translation(-p));ob.location=p

def key(t,r):
    return r*(1-.068*math.cos(6*t)-.008*math.cos(12*t))

def keyed(x,y,r,n=144):
    return [(x,y+key(t,r)*math.cos(t),Z+key(t,r)*math.sin(t)) for t in (math.tau*i/n for i in range(n))]

def roller(steel,B=False):
    y=YB if B else YA
    profile=((-102.49,0.),(-102.49,5.25),(-102.02,5.58),(-92.4,5.58),(-92.28,6.19),(-75.43,6.19),
       (-75.40,16.62),(-75.20,17.63),(-74.57,17.93),(-73.75,18.),
       (73.75,18.),(74.57,17.93),(75.20,17.63),(75.40,16.62),(75.43,6.19),(92.33,6.19))
    P=[cx(x,y,Z,r,144) for x,r in profile]
    if B:P.extend(cx(x,y,Z,r,144) for x,r in ((92.82,5.97),(93.05,5.70),(93.05,0.)))
    else:
        P.extend(keyed(x,y,r) for x,r in ((92.73,5.58),(99.36,5.58),(99.98,5.13)))
        P.append([(99.98,y,Z)])
    m=Mesh();m.add(P)
    k="RollB" if B else "RollA"
    pivot(m.put(k+" | full working cylinder and stepped journals",steel,
                lambda _,x,y,z,p,me:(.51+3.72*y+3.79*z,.53+x*3.94)),k)

def gear_profile():
    p=19.65; alpha=math.radians(20.)
    base=p*math.cos(alpha)
    def half(r):
        a=math.acos(base/max(base,r))
        return PITCH/4-.009+math.tan(alpha)-alpha-math.tan(a)+a
    rt=17.22;ro=21.40; R=(18.13,18.65,19.37,20.18,20.86,ro)
    Q=[(-PITCH*.5,rt),(-.130,rt),(-half(R[0])-.007,rt)]
    Q.extend((-half(r),r) for r in R)
    Q.extend((f*half(ro),ro) for f in (-.5,0,.5))
    Q.extend((half(r),r) for r in reversed(R))
    Q.extend(((half(R[0])+.007,rt),(.130,rt)))
    return [(t+k*PITCH,r) for k in range(20) for t,r in Q]

def gearbox(brass,red):
    m=Mesh()
    F=gear_profile()
    for y,phase in ((YA,0.),(YB,PITCH*.5)):
        P=[[(x,y+(r+d)*math.cos(t+phase),Z+(r+d)*math.sin(t+phase)) for t,r in F]
           for x,d in ((-100.59,-.34),(-100.31,0.),(-94.11,0.),(-93.87,-.34))]
        P.extend([(x,y+r*math.cos(t+phase),Z+r*math.sin(t+phase)) for t,_ in F] for x,r in
                 ((-93.87,6.04),(-94.22,5.66),(-100.20,5.66),(-100.59,6.04)))
        m.add(P,close=True)
    m.put("Gears | phased left twenty-tooth contra-rotating pair",brass)
    m=Mesh()
    m.add([[(x,a*sgn(math.cos(t),.34),Z+b*sgn(math.sin(t),.48)) for t in
            (math.tau*i/144 for i in range(144))] for x,a,b in
           ((-107.1,43.5,25.3),(-106.32,45.8,27.38),(-104.21,46.7,28.31),(-91.77,46.8,28.36),
            (-91.15,46.3,27.85),(-91.15,43.81,25.89),(-91.62,43.49,25.54),(-104.80,43.49,25.54))])
    m.put("Cover | hollow powder-coated left gearbox cover",red)

def bez(P,n,skip=False):
    return [tuple(sum(math.comb(3,i)*t**i*(1-t)**(3-i)*P[i][k] for i in range(4)) for k in range(3))
            for t in (j/n for j in range(1 if skip else 0,n+1))]

def tube(P,r):
    def norm(q):
        d=math.sqrt(sum(v*v for v in q));return tuple(v/d for v in q)
    def cross(a,b):
        return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    F=[];prev=None
    for j,p in enumerate(P):
        d=norm(tuple(b-a for a,b in zip(P[max(0,j-1)],P[min(len(P)-1,j+1)])))
        if prev is None:f=norm(cross(d,(0.,1.,0.) if abs(d[1])<.85 else (0.,0.,1.)))
        else:
            v=sum(a*b for a,b in zip(prev,d));f=norm(tuple(a-v*b for a,b in zip(prev,d)))
        g=cross(d,f);prev=f
        F.append([tuple(v+r*(u*math.cos(t)+w*math.sin(t)) for v,u,w in zip(p,f,g))
                  for t in (math.tau*i/56 for i in range(56))])
    return F

def crank(steel,wood,brass,red):
    m=Mesh()
    a=[m.loop(cx(x,YA,Z,r,144)) for x,r in ((94.,7.48),(94.39,8.02),(101.31,8.02),(101.9,7.49),
       (102.29,6.61),(102.29,0.))]
    b=[m.loop(keyed(x,YA,r)) for x,r in ((94.,6.02),(94.52,5.84),(100.31,5.84),(100.53,5.59))]
    for A,B in zip(a,a[1:]):m.join(A,B)
    m.join(b[0],a[0])
    for A,B in zip(b,b[1:]):m.join(B,A)
    m.flat.add(len(m.f));m.f.append(tuple(b[-1][::-1]))
    pivot(m.put("Socket | removable keyed blind steel connector",steel),"Socket")
    P=bez(((101.61,YA,Z),(111.,YA,Z),(121.,YA-12.,Z+6.8),(121.,YA-21.,Z+15.4)),22)
    P+=bez(((121.,YA-21.,Z+15.4),(121.,YA-32.,Z+27.4),(121.,YC-6.,ZC+2.),(131.42,YC,ZC)),28,True)
    m=Mesh();m.add(tube(P,4.23))
    pivot(m.put("Arm | bent steel crank arm",steel),"Arm")
    m=Mesh();cyl(m,YC,ZC,((130.74,5.48),(131.58,7.89),(139.33,10.81),(151.21,11.86),
                 (169.42,11.22),(181.68,9.76),(186.32,7.41),(187.29,6.68),(187.29,4.50),
                 (185.65,4.26),(131.18,4.26),(130.74,4.49)),close=True)
    m.put("Handle | free spinning walnut grip with axial passage",wood,
          lambda _,x,y,z,p,me:(.52+8.8*y+8.8*z,.5+x*5.2))
    m=Mesh();cyl(m,YC,ZC,((129.91,0.),(129.91,3.65),(132.29,4.02),(187.67,4.02),(187.89,6.42),
                    (189.16,6.35),(189.5,5.8),(189.5,0.)))
    m.put("Pin | stepped handle spindle",brass)
    m=Mesh()
    m.add([[(x,YB+r*(1+g*math.cos(t*28))*math.cos(t),Z+r*(1+g*math.cos(t*28))*math.sin(t))
            for t in (math.tau*i/168 for i in range(168))] if r else [(x,YB,Z)] for x,r,g in
           ((91.7,0.,0.),(91.7,8.4,.02),(92.61,12.02,.02),(94.19,13.77,.056),(98.52,13.84,.056),
            (100.67,11.9,.036),(101.62,9.9,.02),(101.62,0.,0.))])
    m.put("Selector | ten-place scalloped setting dial",red)
    m=Mesh()
    for j in range(10):
        t=j*math.tau/10;y=YB+8*math.cos(t);z=Z+8*math.sin(t)
        cyl(m,y,z,((101.59,0.),(101.59,.59 if j else .81),(101.81,.58 if j else .80),(101.81,0.)),40)
    m.put("WitnessMarks | ten physical bronze calibration dots",brass)

def clamp(red,steel,brass,rubber):
    X=XT;Y=YT
    P=bez(((X,-39.1,10.4),(X,-50.3,10.4),(X,-58.,10.4),(X,-72.9,10.4)),17)
    P+=bez(((X,-72.9,10.4),(X,-87.34,10.4),(X,-87.42,8.),(X,-87.42,-.34)),14,True)
    P+=bez(((X,-87.42,-.34),(X,-87.42,-15.3),(X,-88.,-26.2),(X,-85.42,-36.51)),18,True)
    P+=bez(((X,-85.42,-36.51),(X,-80.2,-52.7),(X,-66.5,-52.12),(X,Y,-52.12)),19,True)
    m=Mesh();m.add(tube(P,5.24))
    m.put("Clamp | continuous forged C-clamp bow",red)
    m=Mesh();m.add([cz(X,Y,z,r) for z,r in ((-58.3,7.75),(-57.5,9.15),(-48.23,9.15),(-46.7,7.8),
                    (-46.7,5.6),(-47.11,5.16),(-57.95,5.16),(-58.3,5.6))],close=True)
    m.put("ClampBoss | through-bored lower pressure guide",red)
    m=Mesh();T=[]
    for z,r in ((-65.43,0.),(-65.43,4.2),(-63.79,4.77),(-61.2,4.88),
                *tuple((-61.+j*.252,4.55) for j in range(119)),(-30.73,4.54),(-29.85,3.7),(-29.85,0.)):
        if -61.<z<-30.75:
            T.append([(X+v*math.cos(t),Y+v*math.sin(t),z)
                      for t in (i*math.tau/80 for i in range(80))
                      for v in (r+.49*(.5+.5*math.cos(math.tau*z/1.76-t)),)])
        else:T.append(cz(X,Y,z,r))
    m.add(T);m.put("ClampScrew | real helical pressure screw",steel)
    m=Mesh();m.add([cz(X,Y,z,r) for z,r in ((-31.2,0.),(-31.2,4.12),(-30.2,7.79),
                     (-29.45,9.16),(-27.5,9.48),(-27.05,8.74),(-27.05,0.))])
    m.put("ClampPad | under-counter swivel contact pad",rubber)
    m=Mesh();cyl(m,Y,-63.3,[(X+d,r) for d,r in ((-18.43,0.),(-18.43,3.48),(-17.82,3.88),(-15.63,3.22),
                    (-14.79,2.52),(14.83,2.52),(15.63,3.21),(17.84,3.89),(18.43,3.48),(18.43,0.))],64)
    m.put("Tommy | captured clamp crossbar",brass)

def product(root,out):
    red,steel,wood,brass,rubber=pbr(root,out)
    base(red,rubber);columns(red,brass);roller(steel);roller(steel,True)
    gearbox(brass,red);crank(steel,wood,brass,red);clamp(red,steel,brass,rubber)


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
    print("H155 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==9 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Nine packed enamel, steel and walnut 2K maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS[:3]]
        check(len(tex)==3 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual enamel, steel and walnut PBR inputs")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only intended product meshes")
    for k,p in PIV.items():
        check((part(sc,k).matrix_world.translation-Vector(tuple(v*.001 for v in p))).length<.00002,"Saved working axis "+k)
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
    D={k:surface(part(sc,k)) for k in ROLES}
    for k,(_,a) in D.items():
        check(a["euler"]==EULER.get(k,2) and a["bodies"]==COUNTS.get(k,1),"Surface and through-bores "+k)
    F=(0,1,0);B=(0,-1,0);U=(0,0,1);N=(0,0,-1);R=(1,0,0);L=(-1,0,0)
    A,C=D["RollA"][0],D["RollB"][0]
    gap=[]
    for x in (-73.5,-69.,-41.7,0.,31.7,67.,73.5):
        for z in (Z,Z-.92,Z+.92):
            g=hit(A,x,0,z,B)+hit(C,x,0,z,F)
            check(3.29<g<3.37 and abs(g-(39.3-2*math.sqrt(324-(z-Z)**2)))<.018,
                  "Usable nip and round roller surfaces")
            gap.append(g)
        for k in ("RollA","RollB","Base","Towers"):
            check(clear(D[k][0],(x,0,134.),N,98.),"Unobstructed nip intake and discharge")
    width=[]
    for tree,y in ((A,YA),(C,YB)):
        w=236.-hit(tree,-118.,y,Z+12.,R)-hit(tree,118.,y,Z+12.,L)
        check(150.72<w<150.88,"Measured shoulder width of working channel")
        width.append(round(w,3))
    holes=[]
    for x in (-84.,84.):
        for k,y,d in (("BearingA",YA,0.),("BearingB",YB,2.2)):
            for t in (0.,math.pi/5,math.pi/2,math.pi,1.4*math.pi):
                v=(0,math.cos(t),math.sin(t))
                bore=hit(D[k][0],x,y,Z,v)
                hole=hit(D["Towers"][0],x,y,Z,v)
                check(abs(bore-6.35)<.014 and abs(hole-slotted(t,9.75,d))<.014,"Static and floating carrier openings")
                holes.append(round(hole,3))
    S=D["Socket"][0]
    depth=hit(S,93.4,YA,Z,R)-.6
    check(abs(depth-6.53)<.014,"Actual blind socket depth")
    clearance=[]
    for j in range(24):
        t=j*math.tau/24;c,s=math.cos(t),math.sin(t)
        inner=hit(S,97.,YA,Z,(0,c,s))
        outer=7.9-hit(A,97.,YA+7.9*c,Z+7.9*s,(0,-c,-s))
        check(abs(inner-key(t,5.84))<.017 and abs(outer-key(t,5.58))<.017,"True corresponding six-lobed sections")
        clearance.append(inner-outer)
    check(min(clearance)>.23 and max(clearance)<.30,"Actual key assembly clearance")
    for y in (YA,YB):
        check(clear(D["Gears"][0],(-110.,y,Z),R,18.),"Both drive wheels have shaft bores")
    check(abs(hit(D["Cover"][0],-101.5,0.,Z,L)-3.30)<.015,"Spun gearcase has genuine hollow back")
    for x in (-76.9,76.9):
        for y in (-44.5,43.9):
            check(abs(hit(D["Feet"][0],x,y,-3.,U)-3.17)<.007,"Four coplanar supporting feet")
    check(abs(hit(D["ClampPad"][0],XT,YT,-21.2,N)-5.85)<.01 and
          clear(D["ClampBoss"][0],(XT,YT,-61.),U,18.),"Under-worktop pad and unobstructed screw bore")
    return dict(roller_mm=width,nip_mm=round(min(gap),5),actual_bearing_bores=holes,
                keyed_socket_depth_mm=round(depth,3),key_radial_play_mm=[round(min(clearance),4),round(max(clearance),4)],
                static_fixture_top_to_pad_mm=27.05,parts={k:stats for k,(_,stats) in D.items()})

def dough_mesh():
    H=bez(((0.,1.23,172.),(0.,-.08,151.),(0.,0.,124.),(0.,0.,103.4)),30)
    H+=bez(((0.,0.,103.4),(0.,0.,79.2),(0.,-.86,74.3),(0.,-10.9,65.1)),26,True)
    H+=bez(((0.,-10.9,65.1),(0.,-24.5,49.9),(0.,-58.16,28.05),(0.,-83.2,22.3)),37,True)
    n=32; stride=2*(n+1);m=Mesh()
    for i,(_,y,z) in enumerate(H):
        p,q=H[max(0,i-1)],H[min(len(H)-1,i+1)]
        dy,dz=q[1]-p[1],q[2]-p[2]
        h=math.hypot(dy,dz);ey,ez=-dz/h,dy/h
        for sign in (-1,1):
            for j in range(n+1):
                u=2*j/n-1.
                v=(.62*math.sin(.181*i+.34*j)+.34*math.cos(.27*i-.31*j))*.098*max(0.,(abs(z-Z)-9.)/100)
                v+=sign*.50
                m.v.append((u*(61.76+.36*math.sin(i*.22)+.16*math.sin(i*.51+u)),y+v*ey,z+v*ez))
    F=m.f
    for i in range(len(H)-1):
        a,b=i*stride,(i+1)*stride
        for j in range(n):
            A,B=a+j,b+j
            F.append((A,A+1,B+1,B))
            A+=n+1;B+=n+1
            F.append((A,B,B+1,A+1))
        F.append((a,b,b+n+1,a+n+1))
        F.append((a+n,a+2*n+1,b+2*n+1,b+n))
    for j in range(n):
        k=(len(H)-1)*stride
        F.extend(((j,j+n+1,j+n+2,j+1),(k+j,k+j+1,k+j+n+2,k+j+n+1)))
    return m

def stage_pose(sc,view):
    m=Mesh()
    slab(m,29.,99.74,((-27.,262.5,151.83),(-26.1,263.6,152.7),(-1.07,263.6,152.7),
                     (0.,262.54,151.83)),.21)
    m.put("TMP cutaway counter",plain("Temporary sage mineral worktop",(.106,.123,.104),.84))
    if view=="use":
        ob=dough_mesh().put("TMP one connected pasta sheet",plain("Temporary semolina ribbon",(.613,.383,.121),.73))
        nodes=ob.data.materials[0].node_tree.nodes
        links=ob.data.materials[0].node_tree.links
        tex=nodes.new("ShaderNodeTexNoise");tex.inputs["Scale"].default_value=105.
        b=nodes.new("ShaderNodeBump");b.inputs["Strength"].default_value=.31;b.inputs["Distance"].default_value=.00012
        links.new(tex.outputs["Fac"],b.inputs["Height"])
        links.new(b.outputs["Normal"],nodes["Principled BSDF"].inputs["Normal"])
    if view=="detail":
        part(sc,"Cover").hide_render=True
    if view=="drive":
        for k in ("Socket","Arm","Handle","Pin"):
            part(sc,k).location.x+=.025

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h155-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H155 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.073
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary espresso cabinetry backdrop",(.087,.069,.061),.84))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.25,-.245,.336),36,.258,.213,(1,.951,.892)),
        ((.173,.191,.333),29,.216,.163,(.912,.951,1)),
        ((.204,-.185,.151),6.7,.164,.116,(1,.948,.883))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0.,-.020,.057))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.025,-.016,.046),(.240,-.262,.195),.443),
        "detail": ((-.053,.001,.093),(-.230,-.101,.186),.307),
        "drive": ((.114,-.024,.103),(.149,-.182,.165),.298),
        "use": ((.020,-.010,.066),(.199,-.244,.257),.455),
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
        orient=orient @ Quaternion((0,0,1),math.radians(1.9))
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
    with tempfile.TemporaryDirectory(prefix=".h155-render-",dir=out) as tmpdir:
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
    print("H155 PNG SAVED",dest,flush=True)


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


# END H155 RECIPE
