"""H179 | 'Sunday Serve': spring-return ice cream disher.
Original metal portioning bowl, actual diameter-spanning moving
sweep, rotary end journal, pinion / rack contact and separate formed
torsion spring. Warm walnut palm, honey bronze lever, no quoted brand.
Two geometrically authored release endpoints, not a kinetic force or
food-contact certification. Serving vessel and scoops are temporary.
https://www.oxo.com/shop/kitchenware/oxo-stl-lever-ice-cream-scoop.html
https://www.oxo.com/classic-swipe-ice-cream-scoop.html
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

ASSET="H179"
ZC=28.71
IR=26.12
DR=math.radians(138.)
PARK=math.radians(19.)
HX=58.18
HZ=33.23
SQUEEZE=math.radians(25.)
N=320
ROLES=("Bowl","Sweep","Shaft","Pinion","Fork","Tang","Lever","Pin","Rack","Spring","Grip","Collar")
MATS=("H179 satin steel scoop","H179 honey walnut handle","H179 warm bronze actuation metal","H179 cocoa silicone accent")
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
    steel=material(out,MATS[0],np.array((.471,.477,.472),dtype=np.float32)*(1+(.041*a+.032*metal+.026*grit)[...,None]),
                   .371+.042*metal+.028*a,.008*(.53*metal+.21*grit),83.)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.84
    oak=material(out,MATS[1],np.array((.313,.147,.067),dtype=np.float32)*(1+(.18*wood+.119*a-.124*pores)[...,None]),
                 .471+.043*wood+.057*pores,.0103*(.34*wood-.21*pores+.18*grit),78.)
    oak.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.16
    warm=plain(MATS[2],(.329,.228,.147),.401)
    warm.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.72
    cocoa=plain(MATS[3],(.129,.073,.056),.615)
    return steel,oak,warm,cocoa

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
        uv=me.uv_layers.new(name="Satin bowl grain and warm walnut UV")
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












def ring_z(r,z,n=N):
    return [(r*math.cos(t),r*math.sin(t),z) for t in (j*math.tau/n for j in range(n))] if r else [(0.,0.,z)]

def ring_y(x,y,z,r,s=None,n=112,p=1.):
    return [(x+r*math.copysign(abs(math.cos(t))**p,math.cos(t)),y,
             z+(r if s is None else s)*math.copysign(abs(math.sin(t))**p,math.sin(t)))
             for t in (j*math.tau/n for j in range(n))] if r else [(x,y,z)]

def ring_x(x,y,z,r,n=96):
    return [(x,y+r*math.cos(t),z+r*math.sin(t)) for t in (j*math.tau/n for j in range(n))] if r else [(x,y,z)]

def rotate_sweep(x,y,z):
    c,s=math.cos(DR),math.sin(DR)
    return (x*c+(z-ZC)*s,y,ZC-x*s+(z-ZC)*c)

def squeeze(x,y,z):
    c,s=math.cos(SQUEEZE),math.sin(SQUEEZE)
    return (x,HX+(y-HX)*c-(z-HZ)*s,HZ+(y-HX)*s+(z-HZ)*c)

DYZ=squeeze(-3.20,36.88,28.86)

def motion_point(k,x,y,z):
    if k=="sweep":return rotate_sweep(x,y,z)
    if k=="lever":return squeeze(x,y,z)
    return (x,y,z+DYZ[2]-28.86)

def key(ob,k):
    if ob is not None:
        ob.shape_key_add(name="Basis")
        d=ob.shape_key_add(name="Squeeze and sweep release")
        for a,b in zip(ob.data.vertices,d.data):
            p=motion_point(k,*(1000.*u for u in a.co))
            b.co=tuple(.001*u for u in p)
        d.value=0.

def spoon(steel):
    m=Mesh()
    zs=(24.91,25.76,26.72,27.53,28.71,29.57,30.43,31.48)
    outer=[(27.18,z) for z in zs];inner=[(26.12,z) for z in zs[::-1]]
    def lows(rad):
        a=math.acos((ZC-zs[0])/rad)
        return [(rad*math.sin(t),ZC-rad*math.cos(t)) for t in (a*j/92 for j in range(92))]
    T=lows(27.26)+outer+[(27.07,31.80),(26.89,32.01),(26.59,32.03),(26.34,31.91),(26.15,31.68)]+inner+lows(IR)[::-1]
    L=[m.loop(ring_z(r,z)) for r,z in T]
    rows1={z:L[T.index((27.18,z))] for z in zs};rows2={z:L[T.index((26.12,z))] for z in zs}
    centres=(N//4,N*3//4)
    omit=[j%N for k in centres for j in range(k-11,k+11)]
    for i,a in enumerate(L[:-1]):
        r,z=T[i];rr,zz=T[i+1]
        m.join(a,L[i+1],omit if z in zs and zz in zs and r==rr else ())
    for k in centres:
        js=[j%N for j in range(k-11,k+12)]
        def border(Q):
            return [Q[zs[0]][j] for j in js]+[Q[z][js[-1]] for z in zs[1:-1]]+[
              Q[zs[-1]][j] for j in reversed(js)]+[Q[z][js[0]] for z in zs[-2:0:-1]]
        O=border(rows1);B=border(rows2)
        t0=k*math.tau/N
        c,s=math.cos(t0),math.sin(t0)
        T1=[math.atan2(m.v[q][2]-ZC,-s*m.v[q][0]+c*m.v[q][1]) for q in O]
        P=[O]
        for r,a in ((27.18,1.98),(27.02,1.77),(26.32,1.77),(26.12,1.96)):
            V=[]
            for t in T1:
                x=t0+math.asin(a*math.cos(t)/r)
                V.append((r*math.cos(x),r*math.sin(x),ZC+a*math.sin(t)))
            P.append(m.loop(V))
        P.append(B)
        for a,b in zip(P,P[1:]):m.join(a,b)
    used=sorted({q for f in m.f for q in f});idx={q:i for i,q in enumerate(used)}
    m.v=[m.v[q] for q in used];m.f=[tuple(idx[q] for q in f) for f in m.f]
    m.put("Bowl | true hemispherical pressed steel, twin through journal ports",steel,
          lambda _,x,y,z,p,me:(.45+x*9.70+z*10.65,.51+y*8.34+z*12.1))

def release(steel,bronze):
    m=Mesh()
    G=[]
    for t in (.042+(math.pi-.084)*j/188 for j in range(189)):
        P=[]
        for r,a in ((24.52,-.057),(24.38,-.043),(24.34,.038),(24.53,.062),
                    (25.50,.071),(25.70,.052),(25.73,-.047),(25.50,-.065)):
            u=PARK+a
            P.append((r*math.sin(t)*math.cos(u),-r*math.cos(t),ZC-r*math.sin(t)*math.sin(u)))
        G.append(P)
    m.add(G)
    key(m.put("Sweep | close swept continuous curved portion release ribbon",steel),"sweep")
    m=Mesh()
    H=((-30.43,0.),(-30.43,1.58),(-30.21,2.43),(-29.83,2.81),(-28.83,2.76),
       (-28.23,2.28),(-27.65,1.59),(-24.64,1.59),(-24.10,1.50),(24.16,1.50),
       (24.82,1.59),(28.57,1.59),(29.66,1.74),(33.58,1.72),(36.82,1.68),(38.10,1.53),(38.10,0.))
    m.add([ring_y(0.,y,ZC,r) for y,r in H])
    key(m.put("Shaft | full diameter-spanning journal with retained front cap",steel),"sweep")
    m=Mesh()
    P=[]
    for y,root,height in ((32.3,1.56,0.),(32.3,3.13,.57),(32.52,3.33,.67),(34.82,3.33,.67),
                          (35.02,3.12,.57),(35.02,1.56,0.)):
        V=[]
        for t in (j*math.tau/198 for j in range(198)):
            r=root+height*(.50+.50*math.cos(11*t+.15))**1.7
            V.append((r*math.cos(t),y,ZC+r*math.sin(t)))
        P.append(V)
    m.add(P,close=True)
    key(m.put("Pinion | eleven actual release teeth on an open axle hub",bronze),"sweep")
def capsule(t):
    c,s=math.cos(t),abs(math.sin(t))
    L=18.48 if c>0 else 22.4
    c=abs(c);r=7.06
    v=r/max(1.e-12,s)
    return v if v*c<L else L*c+math.sqrt(max(0.,r*r-L*L*s*s))

def supports(steel,bronze):
    m=Mesh()
    Q=((6.51,2.64,1),(6.82,2.47,1),(8.87,2.47,1),(9.07,2.65,1),
       (9.07,.68,0),(8.54,.12,0),(7.20,.12,0),(6.51,.67,0))
    for w in (-1.,1.):
        A=[]
        for x,h,k in Q:
            V=[]
            for t in (i*math.tau/160 for i in range(160)):
                r=h if k else capsule(t)-h
                V.append((w*x,HX+r*math.cos(t),HZ+r*math.sin(t)))
            A.append(V)
        m.add(A if w>0. else A[::-1],close=True)
    m.put("Fork | fixed support cheeks with genuine cross-axis mounting holes",bronze)
    m=Mesh()
    A=((26.37,4.06,3.73,29.68),(28.13,6.33,3.65,31.73),(31.12,8.27,3.69,34.46),
       (37.26,8.88,4.08,37.18),(46.24,8.24,4.15,39.25),(55.73,8.17,4.02,40.03),
       (65.32,8.71,4.08,40.83),(72.76,8.73,3.87,41.27),(75.13,8.24,3.69,41.29),
       (75.21,5.11,3.63,41.15),(78.89,4.42,2.85,41.10),(86.14,4.42,2.83,41.10),
       (95.96,4.38,2.79,41.10),(99.17,4.13,2.66,41.10),(99.95,3.84,2.42,41.10),
       (99.95,0.,0.,41.10))
    m.add([ring_y(0.,y,z,r,s=s,p=.66) for y,r,s,z in A])
    m.put("Tang | forged raised backbone and hidden walnut tenon",steel)
    m=Mesh()
    P=((-10.98,0.),(-10.98,2.88),(-10.65,3.55),(-10.11,3.73),(-9.56,3.72),
       (-9.12,2.65),(-8.98,2.27),(8.98,2.27),(9.12,2.65),(9.56,3.72),(10.11,3.73),
       (10.65,3.55),(10.98,2.88),(10.98,0.))
    m.add([ring_x(x,HX,HZ,r) for x,r in P])
    m.put("Pin | physical transverse squeeze axle",steel)

def lever(bronze,steel):
    m=Mesh()
    # Two open hinge ears feed smoothly into the independent bronze trigger.
    for k in (-1.,1.):
        H=[]
        for x,r,s in ((4.46,2.38,0.),(4.46,6.31,0.),(4.89,7.07,.18),
                      (6.00,7.18,.21),(6.21,6.61,.19),(6.21,2.40,0.)):
            H.append([(x*k,HX+(r+s*math.cos(3*t))*math.cos(t),HZ+r*math.sin(t))
                      for t in (i*math.tau/104 for i in range(104))])
        m.add(H if k>0 else H[::-1],close=True)
    P=((35.79,-3.40,2.52,1.97,27.94),(39.34,-2.08,3.37,2.43,28.82),
       (45.94,-.77,4.53,2.97,29.59),(52.28,0.,4.82,3.06,29.55),(58.04,0.,4.81,2.81,28.18),
       (65.63,0.,5.41,2.61,24.54),(77.55,0.,6.66,2.56,18.42),(90.35,0.,8.03,2.73,11.59),
       (100.74,0.,9.08,3.03,6.91),(106.89,0.,8.54,3.28,5.36),(110.68,0.,5.78,2.73,4.76),
       (112.22,0.,2.25,1.42,4.34),(112.74,0.,0.,0.,4.16))
    m.add([ring_y(x,y,z,r,s,p=.77) for y,x,r,s,z in P])
    key(m.put("Lever | underside squeeze bar with two bored ears",bronze),"lever")
    m=Mesh()
    # Tangential rack. Its square follower slides vertically through a relief
    # at the lever nose, avoiding unwanted axial travel at the gear.
    S=[(19.35,-4.34),(19.66,-3.88)]
    for i in range(8):
        z=20.12+2.04*i
        S.extend(((z,-3.67),(z+.43,-2.33),(z+.72,-2.28),(z+1.06,-3.54),(z+1.72,-3.68)))
    S.extend(((36.58,-3.86),(37.23,-4.62)))
    A=[]
    for z,r in S:
        x=-8.82;b=1.10;Y=34.43;v=.36
        top=[(x+v,Y-b,z),(r-v,Y-b,z),(r,Y-b+v,z),(r,Y+b-v,z),
             (r-v,Y+b,z),(x+v,Y+b,z),(x,Y+b-v,z),(x,Y-b+v,z)]
        A.append([(x-1.645,y,z+.30625) for x,y,z in top])
    m.add(A)
    key(m.put("Rack | true tangential teeth and translating sweep foot",steel),"rack")

def spring(steel):
    m=Mesh()
    P=[]
    t0=-.42
    for j in range(240):
        t=t0+math.tau*4.35*j/239.
        x=-3.46+6.92*j/239.
        P.append((x,HX+4.22*math.cos(t),HZ+4.22*math.sin(t)))
    a=P[0];b=P[-1]
    P=[(a[0]-.27,a[1]+4.11,a[2]+3.76)]+P+[(b[0]+.33,b[1]-6.25,b[2]-3.12)]
    E=[]
    for i,(x,y,z) in enumerate(P):
        p,q=P[max(0,i-1)],P[min(i+1,len(P)-1)]
        ax,ay,az=(b-a for a,b in zip(p,q))
        d=math.sqrt(ax*ax+ay*ay+az*az)
        ax,ay,az=ax/d,ay/d,az/d
        l=math.hypot(ay,az)
        U=(0.,-az/l,ay/l)
        V=(l,-ax*ay/l,-ax*az/l)
        r=.63
        E.append([(x+r*(U[0]*math.cos(t)+V[0]*math.sin(t)),
                   y+r*(U[1]*math.cos(t)+V[1]*math.sin(t)),
                   z+r*(U[2]*math.cos(t)+V[2]*math.sin(t)))
                  for t in (j*math.tau/18 for j in range(18))])
    m.add(E)
    m.put("Spring | actual continuous 4.35-turn return spring and paired anchor ends",steel)

def warm_grip(wood,soft):
    m=Mesh()
    P=((104.83,0.,0.,41.10,.71),(104.83,4.55,3.15,41.10,.73),
       (103.93,4.73,3.24,41.10,.73),(99.26,4.85,3.25,41.10,.73),
       (77.24,4.87,3.28,41.10,.73),(75.06,5.39,3.80,41.10,.73),
       (75.06,7.84,4.63,41.36,.71),(76.09,9.42,5.41,41.56,.70),(79.28,10.48,6.07,41.88,.72),
       (85.19,11.53,7.09,42.10,.74),(96.11,13.05,7.84,42.62,.74),
       (107.89,13.16,8.11,42.99,.73),(120.14,13.07,8.07,43.48,.71),(133.08,13.18,8.42,43.80,.71),
       (146.47,13.91,8.52,43.74,.73),(157.97,13.48,8.33,43.14,.74),
       (169.87,11.28,7.87,42.49,.78),(177.48,8.48,6.91,41.88,.79),
       (181.89,5.78,5.43,41.50,.84),(184.33,2.33,2.96,41.36,.90),(184.92,0.,0.,41.32,1.))
    m.add([ring_y(0.,y,z,r,s,p=p,n=136) for y,r,s,z,p in P])
    m.put("Grip | stout warm walnut palm with a true blind metal socket",wood,
          lambda _,x,y,z,p,me:(.47+18.15*x+7.33*z,.45+y*2.94+z*.81))
    m=Mesh()
    P=((72.23,8.84,4.35),(72.36,9.25,4.89),(73.67,9.52,5.23),(75.59,10.02,5.71),
       (77.48,10.34,5.91),(78.31,10.10,5.68),(78.18,9.90,5.01),(76.68,9.28,4.77),
       (75.17,8.46,4.08),(72.84,8.41,3.95))
    m.add([ring_y(0.,y,41.29,r,s,p=.73,n=128) for y,r,s in P],close=True)
    m.put("Collar | dark cushioning throat trim around walnut joint",soft)

def product(root,out):
    steel,wood,bronze,soft=pbr(root,out)
    spoon(steel);release(steel,bronze);supports(steel,bronze);lever(bronze,steel);spring(steel);warm_grip(wood,soft)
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
    print("H179 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K bowl steel and walnut")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        animated=[o for o in doc["nodes"] if o["name"].split(" ")[1] in ("Sweep","Shaft","Pinion","Lever","Rack")]
        check(len(animated)==5 and all(any(len(p.get("targets",[]))==1 for p in doc["meshes"][o["mesh"]]["primitives"])
                                     for o in animated),"Local GLB retains spring-scoop geometry at both endpoints")
        tex=[m for m in doc["materials"] if m["name"] in MATS[:2]]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual turned metal and walnut microtexture inputs")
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
def read_stroke(ob,kind):
    K=ob.data.shape_keys
    check(K and len(K.key_blocks)==2,"Native and GLB keep an independently editable serving action")
    a,b=K.key_blocks[0],K.key_blocks[1]
    check(abs(b.value)<1.e-5,"Stored default is parked")
    xyz=[]
    for q,s in zip(a.data,b.data):
        p=[1000.*i for i in (ob.matrix_world@q.co)]
        w=[1000.*i for i in (ob.matrix_world@s.co)]
        check(max(abs(x-y) for x,y in zip(w,motion_point(kind,*p)))<.008,
              "Stored sweep, lever and rack actually follow authored rigid endpoints")
        xyz.append(w)
    return xyz

def fit(sc):
    D={k:surface(part(sc,k)) for k in ROLES}
    for k,(_,s) in D.items():
        n={"Fork":2,"Lever":3}.get(k,1)
        e={"Bowl":-2,"Fork":0,"Lever":2,"Pinion":0,"Collar":0}.get(k,2*n)
        check(s["bodies"]==n and s["euler"]==e,
              f"{k}: actual geometric topology")
    B,W,A,G,D0,T,E,H,R,S,C=[D[k][0] for k in ROLES[:-1]]
    center=42.-hit(B,0.,0.,42.,(0,0,-1))
    check(abs(center-(ZC-IR))<.015,"True hemisphere for frozen dessert")
    volume=2.*math.pi*IR**3/3000.
    wheels=[]
    for w in (-1.,1.):
        pt=(.17,w*23.11,ZC+.11)
        check(clear(B,pt,(0,w,0),7.6),"True open opposed sides for the sweep journal")
        for i in range(24):
            t=(i+.132)*math.tau/24;c,s=math.cos(t),math.sin(t)
            ww=hit(B,0.,w*26.67,ZC,(c,0,s))-hit(A,0.,w*26.67,ZC,(c,0,s))
            check(.148<ww<.224,"Actual journal clearance from both pressed bowl sides")
            wheels.append(ww)
    pts=[tuple(1000.*q for q in (part(sc,"Sweep").matrix_world@v.co)) for v in part(sc,"Sweep").data.vertices]
    radius=max(math.sqrt(x*x+y*y+(z-ZC)**2) for x,y,z in pts)
    check(.365<IR-radius<.421,"Curved scraper follows the bowl without touching along the whole stroke")
    for i in range(12):
        t=i*math.tau/12+.083
        for x in (-7.82,7.82,-5.52,5.52):
            c,s=math.cos(t),math.sin(t);u=(0,c,s)
            pins=hit(H,x,HX,HZ,u)
            a=hit(D0 if abs(x)>6.3 else E,x,HX,HZ,u)
            check(.08<a-pins<.228,"Actual two supports and two trigger ears fit fixed squeeze axis")
    tooth=[]
    for i in range(11):
        a=(i*math.tau-.15)/11
        b=a+math.pi/11
        p=(math.cos(a),0.,math.sin(a));q=(math.cos(b),0.,math.sin(b))
        r=6.-hit(G,6.*p[0],33.77,ZC+6.*p[2],(-p[0],0.,-p[2]))
        u=6.-hit(G,6.*q[0],33.77,ZC+6.*q[2],(-q[0],0.,-q[2]))
        check(.641<r-u<.68,"Eleven physical pinion teeth rather than drawn notches")
        tooth.append(r-u)
    s0=23.01625
    rack=10.-hit(R,10.,34.43,s0,(-1,0,0))
    post=10.-hit(R,10.,34.43,s0+1.03,(-1,0,0))
    check(rack-post>.8,"Distinct tangential moving rack has real raised teeth")
    for y in (82.24,90.73,97.06):
        check(.35<hit(C,0.,y,41.10,(1,0,0))-hit(T,0.,y,41.10,(1,0,0))<.71,
              "Integral wood grip contains a true fitted tenon cavity")
    blind=71.+hit(C,0.,71.,41.10,(0,1,0))
    pole=109.-hit(T,0.,109.,41.10,(0,-1,0))
    check(4.81<blind-pole<4.94,"Actual hidden handle socket end clearance")
    bound=D["Spring"][1]
    check(bound["hi_mm"][0]-bound["lo_mm"][0]>8.0 and bound["hi_mm"][1]-bound["lo_mm"][1]>11.1,
          "Return spring is physically shaped with two anchor ends")
    actual={k:read_stroke(part(sc,k),("sweep" if k in ("Sweep","Shaft","Pinion") else "lever" if k=="Lever" else "rack"))
            for k in ("Sweep","Shaft","Pinion","Lever","Rack")}
    btn=actual["Lever"]
    top=max(z for x,y,z in btn if y>98.0 and abs(x)<7.5)
    seat=22.+hit(C,0.,103.17,22.,(0,0,1))
    check(top<seat-1.0,"Squeezed trigger terminates comfortably below palm")
    gap=28.86-DYZ[2]
    check(8.58<gap<8.62,"Actual rack stroke location remains synchronized with squeeze trigger")
    intermesh=[]
    def optional_hit(tree,p,v):
        hit=tree.ray_cast(Vector(tuple(x*.001 for x in p)),Vector(v),.028)[3]
        return None if hit is None else 1000.*hit
    for f in (0.,.16,.34,.5,.66,.84,1.):
        q=f*DR;c,s=math.cos(q),math.sin(q)
        for j in range(121):
            z=ZC-3.96+7.92*j/120
            # Inverse position of a leftward workplane ray in the parked pinion.
            a=optional_hit(G,(-14.*c-(z-ZC)*s,34.43,ZC-14.*s+(z-ZC)*c),(c,0.,s))
            b=optional_hit(R,(10.,34.43,z+gap*f),(-1,0,0))
            if a is not None and b is not None:intermesh.append(a+b-24.)
    check(len(intermesh)>640 and .037<min(intermesh)<.140,
          "Sampled rigid-release clearance rather than rack teeth piercing pinion")
    return dict(min_sampled_gear_sweep_clearance_mm=round(min(intermesh),5),
                measured_bowl_floor_mm=round(center,5),bowl_geometric_hemisphere_ml=round(volume,5),
                axle_diametral_clearance_mm=round(2*min(wheels),5),
                whole_sweep_radial_wall_clearance_mm=round(IR-radius,5),release_arc_degrees=138,
                loaded_squeeze_degrees=25,actual_rack_stroke_mm=round(gap,5),
                physical_pinion_tooth_count=len(tooth),return_spring_turns=4.35,
                blind_walnut_socket_end_clearance_mm=round(blind-pole,5),
                parts={k:v for k,(_,v) in D.items()})
SHOTS={
    "hero":((.003,.074,.026),(.158,-.153,.198),.235),
    "detail":((.004,.020,.024),(.158,-.103,.144),.126),
    "use":((-.007,.026,.051),(.109,-.185,.206),.287),
    "release":((.005,.039,.025),(.133,-.169,.197),.222),
}

def resting_pose(sc):
    A=part(sc,"Bowl");B=part(sc,"Lever")
    front=[tuple(A.matrix_world@v.co) for v in A.data.vertices]
    back=[tuple(B.matrix_world@v.co) for v in B.data.vertices]
    def bottom(V,t):
        c,s=math.cos(t),math.sin(t)
        return min(y*s+z*c for x,y,z in V)
    lo,hi=-.135,.045
    check(bottom(front,lo)>bottom(back,lo) and bottom(front,hi)<bottom(back,hi),"Natural front and rear resting contacts")
    for _ in range(34):
        a=.5*(lo+hi)
        if bottom(front,a)>bottom(back,a):lo=a
        else:hi=a
    b=.5*(lo+hi)
    return b,-bottom(front,b)

def dessert(mat):
    m=Mesh()
    P=((.07,0.),(.07,23.38),(.36,25.23),(1.76,27.13),(3.67,28.25),(7.12,29.01),
       (11.55,33.26),(16.96,38.18),(23.8,41.46),(29.44,43.15),(33.04,43.18),
       (33.57,42.25),(33.66,41.22),(33.10,40.71),(30.71,40.24),(26.37,38.55),
       (20.13,34.49),(16.63,30.81),(14.21,26.21),(13.34,18.30),(13.33,0.))
    m.add([[(x-43.98,y-38.81,z) for x,y,z in ring_z(r,z,n=160)] for z,r in P])
    m.put("TMP small muted teal earthenware dessert dish",mat)

def scoop_food(mat):
    m=Mesh()
    for x,y,z,r,j in ((-51.87,-51.61,38.16,20.01,0),(-34.52,-30.72,38.21,20.72,1)):
        G=[]
        for a in (i*math.pi/39 for i in range(40)):
            R=r*math.sin(a);h=z-r*.91*math.cos(a)
            Q=[]
            if R>.001:
                for t in (i*math.tau/102 for i in range(102)):
                    v=R*(1.+.049*math.cos(7.2*t+.77*j+1.61*a)+.021*math.sin(18.02*t+j))
                    Q.append((x+v*math.cos(t),y+.86*v*math.sin(t),
                              h+.91*math.sin(8*t-3.9*a+j)*math.sin(a)+.20*math.cos(17*t)))
            else:Q=[(x,y,h)]
            G.append(Q)
        m.add(G)
    m.put("TMP two dairy scoops to demonstrate portion size",mat)

def use_stage():
    bowl=plain("TMP dusty teal earthenware dessert bowl",(.137,.218,.222),.51)
    ice=plain("TMP pale warm buttery peach ice cream",(.539,.351,.213),.778)
    n=ice.node_tree.nodes;l=ice.node_tree.links;b=n.new("ShaderNodeBump")
    b.inputs["Strength"].default_value=.54;b.inputs["Distance"].default_value=.00035
    v=n.new("ShaderNodeTexNoise");v.inputs["Scale"].default_value=102.
    l.new(v.outputs["Fac"],b.inputs["Height"]);l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    dessert(bowl);scoop_food(ice)

def stage_pose(sc,view):
    if view in ("release","use"):
        for k in ("Sweep","Shaft","Pinion","Lever","Rack"):
            part(sc,k).data.shape_keys.key_blocks[1].value=1.
    if view=="use":
        t=Matrix.Translation((.027,.004,.029))@Matrix.Rotation(math.radians(-12.),4,"X")
        for k in ROLES:
            o=part(sc,k);o.matrix_world=t@o.matrix_world
        use_stage()
    else:
        a,p=resting_pose(sc)
        if view=="release":
            p+=.018
        t=Matrix.Translation((0.,0.,p+.000024))@Matrix.Rotation(a,4,"X")
        for k in ROLES:
            o=part(sc,k);o.matrix_world=t@o.matrix_world

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h179-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H179 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00007
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary warm brown plaster counter",(.079,.061,.054),.82))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.184,-.204,.244),25.6,.185,.176,(1,.941,.869)),
        ((.185,.165,.232),17.3,.146,.138,(.913,.950,1)),
        ((.179,-.118,.113),5.7,.084,.133,(1,.952,.905))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.007,.042,.024))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.16
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h179-render-",dir=out) as tmpdir:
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
    print("H179 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","release","use"),nargs="?",default="hero")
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


# END H179 RECIPE
