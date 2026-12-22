"""H160 | "Pantry Reserve", countertop bag vacuum sealer.
Warm mineral polymer appliance with independent openable lid, twin full-length
sealing rails, real shaped gasket rings, open air passage, and removable
drip tray. Geometry only, not electrical/cooking instructions or certification.
Props and operating pose are temporary. Functional references:
https://help.foodsaver.com/s/article/FM2000
https://www.nesco.com/product/deluxe-vacuum-sealer/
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

ASSET="H160"
YH=72.60
ZH=34.35
AIR=7.3
GY=1.1
SEALS=(-43.9,-37.6)
GX=149.28
GW=20.41
LID=("Lid","UpperGasket","PressBars","UpperHinges","LidArms","Grip","Controls","Legend","Indicator")
ROLES=("Body","Tray","LowerGasket","SealBars","AirPort","Lid","UpperGasket","PressBars","LowerHinges","UpperHinges",
       "Pins","FixedArms","LidArms","Feet","Clips","Grip","Controls","Legend","Indicator")
MATS=("H160 brick rose polymer body","H160 mellow oat lid enamel","H160 walnut lip pull",
      "H160 cool charcoal tray","H160 cool gray gasket","H160 brushed bronze sealing rails",
      "H160 charcoal graphics","H160 amber non emissive indicator")
COMP={"SealBars":2,"PressBars":2,"LowerHinges":2,"UpperHinges":4,"Pins":2,"Feet":4,"Clips":2,"Controls":3,"FixedArms":2,"LidArms":4}
EULER={"Body":0,"Tray":0,"LowerGasket":0,"AirPort":0,"UpperGasket":0,"LowerHinges":0,"UpperHinges":0,
       "SealBars":4,"PressBars":4,"Pins":4,"Feet":8,"Clips":4,"Controls":6,"FixedArms":4,"LidArms":8}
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
    fog=.53*np.cos(t*(4.73*x-5.45*y))+.29*np.sin(t*(8.31*x+8.74*y))
    dust=.53*np.cos(t*(191*x+231*y))+.30*np.sin(t*(318*x-427*y))
    p=(.5+.5*np.sin(t*(228.1*x+281.3*y+.25*fog)))**11
    g=.54*np.sin(t*(38.7*x+4.31*y+.39*fog))+.29*np.cos(t*(82.76*x+7.3*y))
    pores=(.5+.5*np.sin(t*(159.4*x+24.9*y+.35*g)))**13
    def resin(i,rgb,rough,scope):
        return material(out,MATS[i],np.array(rgb,dtype=np.float32)*
                        (1+(.059*fog+.038*dust-.034*p)[...,None]),rough+.035*fog+.035*p,
                        .010*(.43*dust-.22*p+.12*fog),scope)
    red=resin(0,(.364,.107,.083),.435,101.)
    oat=resin(1,(.591,.423,.273),.408,94.)
    wood=material(out,MATS[2],np.array((.244,.098,.047),dtype=np.float32)*
                  (1+(.166*fog+.154*g-.104*pores+.026*dust)[...,None]),
                  .439+.045*g+.035*pores,.014*(.51*g-.29*pores+.17*dust),85.)
    tray=plain(MATS[3],(.079,.080,.073),.496)
    gasket=plain(MATS[4],(.148,.152,.133),.649)
    bronze=plain(MATS[5],(.403,.285,.158),.444)
    bronze.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.61
    dark=plain(MATS[6],(.031,.028,.022),.662)
    honey=plain(MATS[7],(.613,.296,.069),.346)
    return red,oat,wood,tray,gasket,bronze,dark,honey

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
        uv=me.uv_layers.new(name="Appliance paint and longitudinal walnut charts")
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






def rect(x,y,z,a,b,r,n=32):
    P=[]
    for j,(u,v) in enumerate(((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r))):
        for i in range(n):
            t=math.pi*(j+i/(n-1))/2.
            P.append((x+u+r*math.cos(t),y+v+r*math.sin(t),z))
    return P

def circle(p,z,r):
    return [(r*math.cos(t),AIR+r*math.sin(t),z) for t in p]

def case(m,x,y,profiles,n=32,close=False):
    m.add([rect(x,y,z,a,b,r,n) for z,a,b,r in profiles],close=close)

def radial_rect(cy,z,a,b,r,angles):
    P=[]
    for t in angles:
        x,y=math.cos(t),math.sin(t)
        A,B=0.,450.
        for _ in range(34):
            f=(A+B)*.5
            bx=max(0.,abs(f*x)-a+r)
            by=max(0.,abs(AIR+f*y-cy)-b+r)
            if bx*bx+by*by<=r*r:A=f
            else:B=f
        P.append((A*x,AIR+A*y,z))
    return P

def skin(red,shale,bronze):
    m=Mesh()
    angle=tuple(i*math.tau/288 for i in range(288))
    P=[radial_rect(-2.7,z,a,b,r,angle) for z,a,b,r in
       ((4.07,164.05,67.15,12.80),(4.86,166.62,68.85,13.75),(7.7,169.9,71.14,14.88),
        (17.19,170.18,71.65,15.28),(25.36,169.79,71.5,15.22),(28.42,167.44,69.57,14.77),
        (29.48,165.83,68.39,14.40))]
    Q=[radial_rect(GY,z,a,b,r,angle) for z,a,b,r in
       ((29.48,145.74,15.7,7.21),(28.80,145.42,15.36,7.13),(22.21,145.1,15.10,6.92),
        (21.16,144.41,14.62,6.61))]
    P+=Q+[circle(angle,z,r) for z,r in ((21.16,3.36),(20.81,2.80),(19.75,2.72),
                                        (5.23,2.72),(4.07,3.18))]
    m.add(P,close=True)
    m.put("Body | vacuum bay and true internal air route",red)
    m=Mesh()
    P=[radial_rect(GY,z,a,b,r,angle) for z,a,b,r in ((21.33,140.20,12.18,6.43),(21.88,141.27,12.63,6.74),
                   (25.84,142.03,13.15,6.85),(26.67,142.48,13.61,7.19),(27.19,142.46,13.53,7.21),
                   (27.19,141.16,12.25,6.51),(26.75,140.89,11.98,6.32),(22.51,139.32,10.99,5.91))]
    P.extend(circle(angle,z,r) for z,r in ((22.51,3.54),(22.07,3.42),(21.33,3.49)))
    m.add(P,close=True)
    m.put("Tray | liftable drip well with open suction penetration",shale)
    m=Mesh()
    V=[i*math.tau/112 for i in range(112)]
    m.add([circle(V,z,r) for z,r in ((19.99,2.49),(20.48,2.61),(22.55,2.42),(23.02,3.23),
                                    (24.62,3.23),(25.12,2.77),(25.12,1.97),(24.64,1.83),(20.17,1.83),
                                    (19.99,1.95))],close=True)
    m.put("AirPort | actual bronze air nipple opening inside trough",bronze)

def real_pivot(ob):
    p=Vector((0.,.001*YH,.001*ZH))
    ob.data.transform(Matrix.Translation(-p))
    ob.location=p
    return ob

def cavity_ring(m,profile):
    case(m,0.,GY,profile,36,True)

def hardware(gray,bronze,shale):
    m=Mesh()
    cavity_ring(m,((29.42,148.81,19.89,9.53),(29.94,GX,GW,9.76),(31.61,GX,GW,9.76),
                    (32.06,148.93,20.00,9.53),(32.06,143.77,14.85,7.18),
                    (31.63,143.27,14.37,7.08),(29.96,143.27,14.37,7.08),(29.42,143.65,14.71,7.16)))
    m.put("LowerGasket | continuous removable resilient foam frame",gray)
    m=Mesh()
    cavity_ring(m,((34.55,148.87,19.92,9.5),(34.11,149.25,20.39,9.74),(32.54,149.25,20.39,9.74),
                    (32.09,148.90,19.99,9.51),(32.09,143.77,14.85,7.18),(32.51,143.25,14.35,7.06),
                    (34.15,143.25,14.35,7.06),(34.55,143.70,14.78,7.13)))
    real_pivot(m.put("UpperGasket | full mating replaceable lid gasket",gray))
    for label,material,P in (("SealBars",bronze,((29.33,147.1,2.38,1.91),(29.77,147.91,2.63,2.02),
                  (31.59,147.80,2.61,1.93),(32.02,147.49,2.27,1.68))),
                ("PressBars",shale,((32.045,147.49,2.43,1.78),(32.48,147.8,2.78,2.08),
                  (34.12,147.83,2.79,2.08),(34.51,147.17,2.43,1.89)))):
        m=Mesh()
        for y in SEALS:
            case(m,0.,y,P,32)
        ob=m.put(label+" | full matched double sealing track",material)
        if label=="PressBars":real_pivot(ob)
    m=Mesh()
    for x in (-131.,131.):
        case(m,x,9.35,((23.01,6.19,2.8,2.39),(23.37,7.1,3.25,2.78),(27.02,7.18,3.30,2.79),
                       (27.81,6.81,2.9,2.33)),18)
    m.put("Clips | actual bag-edge guides within vacuum tray",shale)

def ring_x(m,sign,P,n=100,close=False):
    m.add([[(sign*x,YH+r*math.cos(t),ZH+r*math.sin(t)) for t in (i*math.tau/n for i in range(n))]
            if r else [(sign*x,YH,ZH)] for x,r in P],close=close)

def axle(bronze,oat,red):
    m=Mesh()
    for s in (-1,1):
        ring_x(m,s,((151.22,3.50),(151.22,7.14),(151.67,7.62),(159.08,7.62),
                    (159.54,7.12),(159.54,3.46),(159.09,3.37),(151.65,3.37)),close=True)
    m.put("LowerHinges | two actual bored chassis sleeves",red)
    m=Mesh()
    for s in (-1,1):
        for a,b in ((142.10,150.79),(159.98,165.74)):
            ring_x(m,s,((a,3.54),(a,6.98),(a+.42,7.43),(b-.42,7.43),
                        (b,6.96),(b,3.51),(b-.39,3.36),(a+.39,3.36)),close=True)
    real_pivot(m.put("UpperHinges | four interleaved lid sleeves",oat))
    m=Mesh()
    for s in (-1,1):
        ring_x(m,s,((140.76,0.),(140.76,3.79),(141.45,3.96),(142.07,3.17),
                    (165.89,3.17),(166.37,4.03),(167.27,3.82),(167.27,0.)))
    m.put("Pins | visible working pins on one shared rotational axis",bronze)
    m=Mesh()
    for x in (-155.1,155.1):
        case(m,x,61.3,((23.93,4.22,8.94,2.79),(24.42,4.31,9.23,2.84),
                       (29.77,4.31,9.23,2.84),(30.34,3.91,8.82,2.63)),20)
    m.put("FixedArms | physically sustained rear hinge anchors",red)
    m=Mesh()
    for x in (-162.55,-146.5,146.5,162.55):
        case(m,x,59.5,((36.49,2.66,10.92,2.23),(36.94,2.86,11.23,2.54),
                       (40.40,2.86,11.22,2.53),(41.22,2.62,10.90,2.20)),20)
    real_pivot(m.put("LidArms | four held arms for the separate hinge sleeves",oat))

def lid(oat,shale,wood,bronze,char,honey):
    m=Mesh()
    case(m,0.,-6.7,((34.36,162.6,67.7,12.74),(34.8,166.38,68.65,13.84),
                    (36.28,168.6,68.94,14.12),(43.06,168.83,68.79,14.26),
                    (49.82,167.16,68.06,14.11),(51.89,165.16,67.12,13.99),
                    (53.28,161.06,64.91,13.14),(53.63,158.29,63.28,12.17)))
    real_pivot(m.put("Lid | rounded oatmeal cover with true rear movement",oat))
    m=Mesh()
    case(m,-35.8,-70.8,((39.04,58.79,4.72,4.1),(39.62,63.86,5.47,5.12),
                        (44.51,65.25,5.89,5.43),(49.23,64.11,5.61,5.02),
                        (51.23,58.03,4.38,3.79)),32)
    real_pivot(m.put("Grip | chamfered dark walnut finger-lift pull",wood,
                     lambda _,x,y,z,p,me:(.47+y*8.95+z*.81,.51+x*4.01)))
    controls(bronze,char,honey)
    m=Mesh()
    for x in (-142.8,142.8):
        for y in (-54.1,51.2):
            case(m,x,y,((.17,11.4,8.3,4.61),(.68,13.18,9.73,5.07),
                          (3.32,13.26,9.79,5.19),(4.17,12.60,9.29,4.61)),24)
    m.put("Feet | four vibration-damping countertop seats",shale)

FONT={"V":("10001","10001","10001","10001","01010","01010","00100"),
      "A":("01110","10001","10001","11111","10001","10001","10001"),
      "C":("01111","10000","10000","10000","10000","10000","01111"),
      "S":("01111","10000","10000","01110","00001","00001","11110"),
      "E":("11111","10000","10000","11110","10000","10000","11111"),
      "L":("10000","10000","10000","10000","10000","10000","11111"),
      "P":("11110","10001","10001","11110","10000","10000","10000"),
      "U":("10001","10001","10001","10001","10001","10001","01110")}
LABELS=((58.6,-26.4,"VAC"),(96.61,-26.4,"SEAL"),(134.62,-26.4,"PULSE"))

def pixels():
    step=.530
    for x,y,word in LABELS:
        w=(len(word)*6-2)*.5
        for j,c in enumerate(word):
            for k,row in enumerate(FONT[c]):
                for q,b in enumerate(row):
                    if b=="1":yield x+(j*6+q-w)*step,y+(3-k)*step

def controls(bronze,char,honey):
    m=Mesh()
    for x,y,_ in LABELS:
        case(m,x,y,((53.51,14.48,7.54,5.36),(53.72,15.20,7.96,5.67),
                    (54.38,15.03,7.82,5.58),(54.82,14.63,7.47,5.25)),20)
    real_pivot(m.put("Controls | three discrete mechanical finger keys",bronze))
    m=Mesh()
    for x,y in pixels():
        a=.194
        m.add([[(x-a,y-a,z),(x+a,y-a,z),(x+a,y+a,z),(x-a,y+a,z)] for z in (54.810,54.950)])
    real_pivot(m.put("Legend | readable dark VAC SEAL PULSE molded key type",char))
    m=Mesh()
    case(m,128.82,16.38,((53.49,5.32,2.38,2.11),(53.69,5.66,2.57,2.34),
                         (54.35,5.45,2.46,2.25),(54.59,4.99,2.14,1.98)),24)
    real_pivot(m.put("Indicator | non-glowing honey status lens",honey))

def product(root,out):
    red,oat,wood,shale,gray,bronze,char,honey=pbr(root,out)
    skin(red,shale,bronze);hardware(gray,bronze,shale)
    axle(bronze,oat,red);lid(oat,shale,wood,bronze,char,honey)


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
    print("H160 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==9 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Nine packed tint, roughness and normal 2K maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual polymer, enamel and walnut PBR inputs")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only intended product meshes")
    center=Vector((0.,.001*YH,.001*ZH))
    for k in LID:
        check((part(sc,k).matrix_world.translation-center).length<.000015,
              "Actual hinge origin retained on independently movable "+k)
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
    for k,(_,v) in D.items():
        n=len(tuple(pixels())) if k=="Legend" else COMP.get(k,1)
        ee=2*n if k=="Legend" else EULER.get(k,2)
        check(v["bodies"]==n and v["euler"]==ee,"Actual closed separable geometry "+k)
    U=(0,0,1);L=(0,0,-1);R=(1,0,0);B=(0,-1,0);F=(0,1,0)
    V=D["Body"][0];T=D["Tray"][0]
    for k in ("Body","Tray","AirPort"):
        check(clear(D[k][0],(0,AIR,.0),U,32.),"Suction circuit really passes through "+k)
    bore=hit(D["AirPort"][0],0,AIR,22.91,F)
    check(hit(T,0.,AIR,22.07,F)>3.39,"Tray can lift over detachable intake collar")
    check(abs(bore-1.83)<.009,"Measured accessory air opening")
    width=hit(V,0,GY,25.32,R)
    tw=190.-hit(T,190.,GY,26.17,(-1,0,0))
    wrist=hit(D["LowerGasket"][0],0,GY,30.19,R)
    check(145.1<width<145.5 and 142.02<tw<142.37 and 143.27<wrist<143.43,
          "Removable tray really nests into the well and fits the gasket opening")
    seats=[]
    heat=[]
    for x,y in ((0.,GY-17.6),(0.,GY+17.6),(102.3,GY-17.6),(-102.3,GY+17.6),
                (146.29,GY),(-146.29,GY)):
        lo=44.-hit(D["LowerGasket"][0],x,y,44.,L)
        hi=25.+hit(D["UpperGasket"][0],x,y,25.,U)
        check(abs(lo-32.06)<.008 and abs(hi-32.09)<.008,
              "Mating seals have a continuous actual flat contact lip")
        seats.append(hi-lo)
    for y in SEALS:
        for x in (-142.,-82.,-.4,72.,142.):
            z1=41.-hit(D["SealBars"][0],x,y,41.,L)
            z2=27.+hit(D["PressBars"][0],x,y,27.,U)
            check(abs(z1-32.02)<.007 and abs(z2-32.045)<.007,
                  "Two matched eighty-plus-percent longitudinal sealing tracks")
            heat.append(z2-z1)
    for side in (-1,1):
        h=hit(D["LowerHinges"][0],side*155.4,YH,ZH,U)
        u=hit(D["UpperHinges"][0],side*147.,YH,ZH,U)
        check(abs(h-3.37)<.009 and abs(u-3.36)<.009,"Actual coaxial hinge bores")
    return dict(
        vacuum_intake_dia_mm=round(2*bore,4), lower_bay_inner_width_mm=round(2*width,4),
        intended_max_bag_aperture_mm=round(2*wrist,4),
        measured_gasket_gap_mm=[round(min(seats),4),round(max(seats),4)],
        measured_rail_gap_mm=[round(min(heat),4),round(max(heat),4)],
        seal_spacing_mm=SEALS[1]-SEALS[0],tracked_closed_width_mm=284.,
        parts={k:v for k,(_,v) in D.items()})


def smooth(q):
    q=min(1.,max(0.,q))
    return q*q*(3.-2.*q)

def film_lower(x,y):
    return 1.46+28.38*smooth((y+95.)/20.3)+2.45*math.exp(-((y+40.7)/10.8)**4)+.04*math.sin(.21*x+.25*y)

CARROTS=((-4.,-139.,8.43,67.),(8.,-117.,8.51,67.),(-8.,-98.4,7.80,66.))
PROFILE=((-1,0.),(-.97,.23),(-.73,.53),(-.39,.68),(-.04,.88),(.29,.99),(.62,1.),(.85,.86),(.96,.51),(1,0.))

def carrot_sampler(u):
    for (a,r),(b,s) in zip(PROFILE,PROFILE[1:]):
        if a<=u<=b:return r+(s-r)*(u-a)/(b-a)
    return 0.

def film_top(x,y):
    z=film_lower(x,y)+.19
    for cx,cy,rr,half in CARROTS:
        r=rr*carrot_sampler((x-cx)/half)
        if r>0.:
            q=abs(y-cy)
            bump=2.56+r+math.sqrt(max(0.,(r+1.29)**2-min(q,r+1.29)**2))
            blend=1-smooth((q-r-1.11)/3.6)
            z=max(z,film_lower(x,y)+blend*(bump-film_lower(x,y)))
    if y<-80.:
        z+=.35*(1+smoother_pleat(x,y))*(1-smooth((y+97.)/17.))
    return z

def smoother_pleat(x,y):
    return .66*math.sin(.16*x+.25*y)+.26*math.cos(.34*x-.21*y)

def film_mesh(top):
    m=Mesh();nx,ny=57,72
    for side in (0,1):
        for j in range(ny+1):
            y=-168.4+171.58*j/ny
            for k in range(nx+1):
                x=99.24*(2*k/nx-1.)*(1.-.025*(abs(j/ny-.5)*2.)**15)
                z=(film_top(x,y) if top else film_lower(x,y))+.17*side
                m.v.append((x,y,z))
    n=(nx+1)*(ny+1)
    for j in range(ny):
        for k in range(nx):
            a=j*(nx+1)+k
            q=(a,a+1,a+nx+2,a+nx+1)
            m.f.append(q[::-1]);m.f.append(tuple(v+n for v in q))
    P=list(range(nx+1))+[j*(nx+1)+nx for j in range(1,ny+1)]+[
        ny*(nx+1)+k for k in range(nx-1,-1,-1)]+[j*(nx+1) for j in range(ny-1,0,-1)]
    for a,b in zip(P,P[1:]+P[:1]):
        m.f.append((a,b,b+n,a+n))
    return m

def carrot_parts(orange):
    m=Mesh()
    for xx,yy,rr,length in CARROTS:
        Q=[]
        for u,r in PROFILE:
            z=1.69+rr*r; x=xx+u*length
            Q.append([(x,yy+rr*r*math.cos(t),z+rr*r*math.sin(t)) for t in (i*math.tau/96 for i in range(96))]
                     if r else [(x,yy,z)])
        m.add(Q)
    return m.put("TMP carrots inside loaded open-mouth bag",orange)

def witness():
    film=plain("TMP clear embossed barrier pouch",(.855,.882,.807),.247)
    p=film.node_tree.nodes["Principled BSDF"]
    p.inputs["Transmission Weight"].default_value=.91
    p.inputs["IOR"].default_value=1.45
    p.inputs["Coat Weight"].default_value=.23
    orange=plain("TMP carrots with warm skin",(.586,.182,.050),.546)
    carrot_parts(orange)
    film_mesh(False).put("TMP transparent bottom sheet",film)
    film_mesh(True).put("TMP transparent upper sheet",film)
    edge=plain("TMP slightly hazed bag seam",(.432,.460,.391),.448)
    s=edge.node_tree.nodes["Principled BSDF"]
    s.inputs["Transmission Weight"].default_value=.57
    m=Mesh()
    # End and edge welds clearly mark the otherwise open-ended bag.
    for x in (-97.2,97.2):
        m.add([[(x-a,y,film_lower(x,y)+z) for a,z in ((1.14,.03),(-1.14,.03),(-1.14,.32),(1.14,.32))]
               for y in (-166.7,-151.9,-136.,-118.,-100.,-82.,-67.,-42.,-23.,2.8)])
    case(m,0.,-165.94,((1.55,97.73,1.99,1.37),(1.78,97.81,1.94,1.38),(2.04,97.35,1.8,1.23)),26)
    m.put("TMP continuous three finished seams without welding the bag mouth",edge)

def stage_pose(sc,view):
    if view!="hero":
        a={"detail":-73.,"use":-59.}[view]
        for k in LID:
            part(sc,k).rotation_euler.x+=math.radians(a)
    if view=="use":witness()


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h160-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H160 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00007
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary muted clay slate countertop",(.092,.074,.067),.84))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.223,-.259,.334),39,.293,.188,(1,.951,.892)),
        ((.188,.177,.287),28,.239,.144,(.912,.951,1)),
        ((.194,-.172,.135),5.6,.137,.099,(1,.948,.883))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.009,-.018,.056))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.009,-.004,.027),(.151,-.271,.195),.445),
        "detail": ((.008,.025,.086),(.127,-.291,.244),.470),
        "use": ((.009,-.046,.073),(.122,-.286,.237),.489),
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
    with tempfile.TemporaryDirectory(prefix=".h160-render-",dir=out) as tmpdir:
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
    print("H160 PNG SAVED",dest,flush=True)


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


# END H160 RECIPE
