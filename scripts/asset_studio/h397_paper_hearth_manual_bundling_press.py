"""H397 | 'Paper Hearth': editable small domestic paper-bundling press.
Original warm sage frame, rounded enameled head, staged lever endpoints,
and matching open under-bed and platen tying paths. Nonmanufacturing
graphics asset; no rated force, stability, structural or real machine
claims. The two editable poses are discrete poses, not constraint rigs
or factory engineering. Paper and cords are temporary render props.
Type references only:
https://www.brander-landtechnik.de/en/manual-waste-compactor-cardboard-compactor-film-compactor-b250-an00829
https://www.techgene.com.tw/en/product/tg_018.html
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

ASSET="H397"
MATS=("H397 smoked sage frame powdercoat","H397 warm terracotta platen enamel","H397 soft champagne brass",
      "H397 oiled walnut palm grip","H397 deep umber counter contact")
ROLES=("Base","Feet","Bed","Sides","Columns","Crown","Guides","FixedPin","Lever","Palm","Links","TopPin",
       "BottomPin","Carriage","Ram","Gate","GateGrip","Hinges")
POSE=("Lever","Palm","Links","TopPin","BottomPin","Carriage","Ram","Gate","GateGrip")
PY=98.
PZ=377.
Y=-2.
L=104.
K=113.
A0=math.radians(31.)
A1=math.radians(-32.)
Z_AXIS=math.radians(-77.)
N=112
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
    s=prep(0,(.145,.251,.195),.438+.043*cloud+.042*dust,.114*cloud+.086*dust,.084)
    o=prep(1,(.434,.177,.116),.393+.042*cloud+.041*dust,.112*cloud+.074*dust,.051)
    b=prep(2,(.477,.361,.259),.326+.053*brush+.04*cloud,.128*brush+.038*cloud,.872)
    w=prep(3,(.292,.139,.063),.463+.067*knot+.036*cloud,.208*knot+.128*cloud,.019)
    d=prep(4,(.058,.049,.039),.584+.051*dust+.037*cloud,.127*cloud+.083*dust,.023)
    return s,o,b,w,d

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

def solid(m,x,y0,z0,rx,ry,h,p=.87):
    m.add([ellipse(x,y0,z0+d,r*rx,r*ry,p) for d,r in ((0.,0),(0.,.89),(.49,.96),
        (1.13,.987),(h*.2,1.),(h*.78,1.),(h-1.04,.972),(h-.36,.941),(h,.89),(h,0))])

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

def grommet_z(m,x,y,z,ir,rr,d):
    m.add([ellipse(x,y,z+f*d,r,r,1.,104) for f,r in (
       (-.5,ir+.29),(-.5,rr-.67),(-.421,rr-.13),(-.32,rr),
       (.32,rr),(.429,rr-.26),(.5,rr-.76),(.5,ir+.34),(.405,ir+.085),(.32,ir),
       (-.32,ir),(-.407,ir+.06))],True)

def pivot(a):
    return PY-L*math.cos(a),PZ+L*math.sin(a)

def follower(a):
    q,z=pivot(a)
    return z-math.sqrt(K*K-(q-Y)**2)

def base():
    m=Mesh()
    m.add([ellipse(0.,4.2,z,rx,ry,.721,176) for z,rx,ry in (
        (4.1,0.,0.),(4.1,153.2,116.4),(4.59,166.19,128.33),(5.82,172.25,135.56),
        (9.23,176.2,139.42),(13.93,177.41,140.05),(19.89,175.57,138.81),
        (25.73,173.53,136.37),(29.91,169.44,132.3),(31.74,158.84,122.03),(32.24,0.,0.))])
    # Three short under-bed chairs are separate closed support pads,
    # placed well clear of the two open tying corridors.
    for x in (-106.,0.,106.):
        for y in (-76.,73.):
            solid(m,x,y,29.29,22.95,27.8,25.91,.85)
    return m

def feet():
    m=Mesh()
    for x in (-113.,113.):
        for y in (-96.2,100.31):
            m.add([ellipse(x,y,z,r,r*.83,.88,80) for z,r in (
               (0.,0),(0.,14.11),(.43,15.8),(1.3,16.53),(4.59,16.22),(6.18,14.27),(6.64,0))])
    return m

def bed():
    m=Mesh()
    for x,rx in ((-107.2,37.02),(0.,55.17),(107.2,37.02)):
        solid(m,x,0.,51.29,rx,103.59,20.07)
    return m

def sides():
    m=Mesh()
    for x in (-153.72,153.72):
        # Low wrap cheeks retain the giftable sample bundle; no die or paper cutters.
        C=[(z,y,r,h) for z,y,r,h in ((65.6,0.4,0.,0.),(65.6,.4,7.66,97.1),
          (67.12,.93,8.34,101.10),(72.41,1.1,8.91,104.),(109.52,3.4,9.08,105.14),
          (148.18,12.08,8.89,96.43),(176.49,24.,8.41,84.14),(184.71,29.43,7.57,78.06),
          (188.43,31.11,6.88,72.64),(189.15,34.32,0.,0.))]
        m.add([ellipse(x,y,z,r,h,.839,144) for z,y,r,h in C])
    solid(m,0.,101.68,65.07,150.,8.42,121.56,.76)
    return m

def columns():
    m=Mesh()
    for x in (-162.4,162.4):
        m.add([ellipse(x,y,z,rx,ry,.824,120) for z,y,rx,ry in (
          (25.8,88.32,0.,0.),(25.8,88.32,12.23,21.16),(28.87,86.4,14.75,23.45),
          (39.29,82.54,15.07,24.86),(71.57,81.89,14.18,22.92),(119.3,81.78,12.81,20.83),
          (183.56,82.78,12.58,18.97),(250.28,84.11,12.61,18.54),
          (308.96,87.44,13.33,18.31),(347.6,92.59,14.21,18.93),
          (370.29,97.16,15.28,18.63),(387.58,98.12,14.94,17.85),
          (399.1,98.85,12.39,14.62),(403.64,99.31,10.37,12.73),(404.16,99.31,0.,0.))])
    return m

def crown():
    m=Mesh()
    # One top brace and two forward ties supporting external guide sleeves.
    eased_x(m,102.16,390.12,-165.,165.,10.94,.78)
    for x in (-112.4,112.4):
        beam(m,x,((102.4,382.46,0,0),(101.43,382.24,9.1,8.13),(97.98,382.11,11.32,9.06),
           (83.33,378.42,11.97,9.35),(63.1,372.48,10.85,7.98),(42.19,366.12,10.54,7.84),
           (21.78,361.71,11.24,8.07),(5.66,361.86,12.27,8.51),(-.41,362.16,9.56,7.28),(-1.09,362.31,0,0)))
    return m

def guides():
    m=Mesh()
    for x in (-112.4,112.4):
        m.add([ellipse(x,Y,z,r,r,1.,96) for z,r in (
          (181.7,0),(181.7,7.55),(183.03,8.59),(188.17,8.84),(193.73,7.97),
          (197.31,6.21),(205.81,6.0),(337.16,6.0),(351.13,6.15),(354.34,7.73),
          (359.52,8.18),(361.66,8.04),(362.12,0))])
    return m

def fixed():
    m=Mesh()
    eased_x(m,PY,PZ,-178.26,178.26,6.28,1.)
    for x in (-43.7,43.7):
        grommet_x(m,x,PY,PZ,6.62,12.13,10.11)
    return m

def swept(q):
    return PY-q*math.cos(A0),PZ+q*math.sin(A0)

def lever():
    m=Mesh()
    for x in (-43.7,43.7):
        R=[]
        for k,ex,h,r in (
          (-15.61,0,0,0),(-14.12,0,5.2,7.31),(-8.71,0,7.2,9.15),(8.54,0,7.64,9.76),
          (29.03,0,7.18,9.3),(53.91,.85,7.16,9.18),(82.19,1.75,7.22,9.41),
          (111.59,2.31,7.09,9.55),(151.4,2.71,7.03,8.84),(183.9,3.07,6.77,7.45),
          (211.31,3.81,6.45,6.61),(249.78,4.41,5.98,6.23),
          (279.94,6.57,6.22,6.88),(298.79,8.34,7.12,7.32),
          (313.52,9.62,7.57,7.49),(318.64,9.9,6.38,5.75),(319.4,10.19,0,0)):
            y,z=swept(k)
            R.append((y,z+ex,h,r))
        beam(m,x,R)
    return m

def palm():
    m=Mesh()
    y,z=swept(313.74);z+=9.44
    eased_x(m,y,z,-54.27,54.27,10.69,.94)
    return m

def links():
    m=Mesh()
    q,z=pivot(A0);j=follower(A0)
    for x in (-43.7,43.7):
        for yy,zz in ((q,z),(Y,j)):
            grommet_x(m,x,yy,zz,5.5,10.24,9.27)
        v=[(q+a*(Y-q),z+a*(j-z),h,r) for a,h,r in (
            (.056,0,0),(.070,3.02,4.48),(.096,3.77,5.6),(.17,4.39,5.76),(.37,4.51,5.68),
            (.63,4.5,5.68),(.83,4.36,5.76),(.904,3.83,5.6),(.930,3.04,4.48),(.944,0,0))]
        beam(m,x,v)
    return m

def pin(y,z):
    m=Mesh();eased_x(m,y,z,-55.32,55.32,5.01,1.);return m

def carriage():
    m=Mesh()
    z=follower(A0)
    eased_x(m,Y,z,-102.03,102.03,10.65,.851)
    for x in (-112.4,112.4):
        grommet_z(m,x,Y,z,6.83,13.52,22.3)
    return m

def ram():
    m=Mesh();z=follower(A0)
    for x,rx in ((-106.41,35.44),(0.,54.13),(106.41,35.44)):
        solid(m,x,-1.13,z-34.48,rx,94.32,12.64,.884)
    # crown sits above the working pads, letting lash cords travel the twin slots.
    for x in (-92.31,92.31):
        solid(m,x,Y,z-24.95,16.67,13.67,17.91)
    for x in (-43.4,43.4):
        solid(m,x,32.02,z-23.82,18.56,14.23,11.74)
    eased_x(m,4.53,z-16.47,-137.23,137.23,6.17,.73)
    return m

def gate(): 
    m=Mesh()
    y=-111.29
    for z in (94.11,181.43):
        eased_x(m,y,z,-154.83,153.61,7.01,.72)
    for x in (-147.38,146.26):
        solid(m,x,y,89.4,8.08,7.18,99.34,.88)
    return m

def latch():
    m=Mesh()
    solid(m,137.78,-117.51,165.32,11.77,10.1,29.39,.891)
    return m

def hinges():
    m=Mesh()
    for z in (94.11,181.43):
        grommet_z(m,-155.88,-111.29,z,4.19,8.19,17.83)
    return m

def trans(mm):
    return Matrix.Translation(tuple(.001*i for i in mm))

def about(mm,a,axis="X"):
    return trans(mm)@Matrix.Rotation(a,4,axis)@trans(tuple(-1.*q for q in mm))

def pose(k):
    a,b=pivot(A0);c,d=pivot(A1);j=follower(A0);i=follower(A1)
    if k in ("Lever","Palm"):return about((0.,PY,PZ),A0-A1)
    if k=="TopPin":return trans((0.,c-a,d-b))
    if k in ("BottomPin","Carriage","Ram"):return trans((0.,0.,i-j))
    if k=="Links":
        t0=math.atan2(j-b,Y-a)
        t1=math.atan2(i-d,Y-c)
        return trans((0.,c,d))@Matrix.Rotation(t1-t0,4,"X")@trans((0.,-a,-b))
    return about((-155.88,-111.29,0.),Z_AXIS,"Z")

def product(root,out):
    s,o,b,w,d=pbr(root,out)
    for k,g,m,t in (
        ("Base",base(),s,"platform with independent short under-bed seats leaving two routes"),
        ("Feet",feet(),d,"four ground pads"),
        ("Bed",bed(),o,"three lower plates and two genuinely open front to back cord corridors"),
        ("Sides",sides(),s,"rear fence and two short rolled side cheeks"),
        ("Columns",columns(),s,"two soft-edge rear support columns"),
        ("Crown",crown(),s,"fixed ornamental bridge and two external rod ties"),
        ("Guides",guides(),b,"two smooth fixed locator shafts"),
        ("FixedPin",fixed(),b,"fixed long hinge axis with two separate outside collars"),
        ("Lever",lever(),s,"two manually positioned arched arms, discrete poses"),
        ("Palm",palm(),w,"wide warm oiled grip clear of paper space"),
        ("Links",links(),o,"paired apparent links with genuinely open annular ends"),
        ("TopPin",pin(*pivot(A0)),b,"upper sharing pin edits with lever pose"),
        ("BottomPin",pin(Y,follower(A0)),b,"watch pin edits with carriage"),
        ("Carriage",carriage(),b,"rounded cross slide and two true bored guide sleeves"),
        ("Ram",ram(),o,"three matching planar press surfaces and real ties above paper"),
        ("Gate",gate(),s,"one removable-appearance front stop with real open window"),
        ("GateGrip",latch(),w,"separate finger tab on editable gate"),
        ("Hinges",hinges(),b,"paired visible open hinge knuckles"),
    ):
        x=g.put(k+" | "+t,m,lambda _,a,b,c,p,v:(.52+a*3.27+c*.55,.51+b*3.96+c*1.159))
        if k in POSE:
            x.shape_key_add(name="Basis")
            q=x.shape_key_add(name="Gate opened" if k in ("Gate","GateGrip") else "Lowered tableau position")
            M=pose(k)
            for u,v in zip(q.data,x.data.vertices):u.co=M@v.co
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
    print("H397 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==15 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Five packed 2K enamel, metal, walnut and foot materials")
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
        check(sum("weights" in m for m in doc["meshes"])==len(POSE),"Nine authored editable pose parts")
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
    e=0.
    for k in POSE:
        o=part(sc,k);K0=o.data.shape_keys
        check(K0 is not None and len(K0.key_blocks)==2,k+" native standalone editable pose")
        M=pose(k)
        for a,b in zip(K0.key_blocks[0].data,K0.key_blocks[1].data):
            e=max(e,((M@(o.matrix_world@a.co))-(o.matrix_world@b.co)).length)
    check(e<.000035,f"Round-tripped one-piece endpoint geometry delta {e:.7f}")
    return round(1000*e,6)

def fit(sc):
    A={k:surface(part(sc,k)) for k in ROLES}
    P={k:v for k,(_,v) in A.items()}
    for k,p in P.items():
        c={"Base":7,"Feet":4,"Bed":3,"Sides":3,"Columns":2,"Crown":3,"Guides":2,
           "FixedPin":3,"Lever":2,"Links":6,"Carriage":3,"Ram":8,"Gate":4,"Hinges":2}.get(k,1)
        e={"Base":14,"Feet":8,"Bed":6,"Sides":6,"Columns":4,"Crown":6,"Guides":4,
           "FixedPin":2,"Lever":4,"Links":4,"Carriage":2,"Ram":16,"Gate":8,"Hinges":0}.get(k,2)
        check((p["bodies"],p["euler"])==(c,e),k+" intended closed pieces and axle bores")
    E,B,S,R,G,J,C,V,L,T,H,U=(A[k][0] for k in ("Base","Bed","Sides","Ram","Gate","Guides","Carriage","Lever",
                                              "Links","TopPin","Hinges","Feet"))
    up=(0.,0.,1.);down=(0.,0.,-1.);front=(0.,-1.,0.);back=(0.,1.,0.);left=(-1.,0.,0.);right=(1.,0.,0.)
    j=follower(A0);i=follower(A1)
    bedpaths=[];ramps=[];supports=[];clearance=[];fit1=[];fit2=[]
    for g in (-1,1):
        for x0 in (59.28,62.62,66.3):
            x=g*x0
            for y in (-90.71,-73.62,-41.32,-18.6,.97,21.92,46.69,72.19,91.74):
                check(clear(B,(x,y,47.2),up,26.1),"Twin true lower lashing slots in the material, not grooves on a single pad")
                check(clear(R,(x,y,j-37.82),up,15.61),"Matching twin true lashing windows in the moving platen")
                bedpaths.append(x)
            for zz in (43.21,47.62,53.81,61.92,68.09):
                check(all(clear(t,(x,-106.2,zz),back,202.2) for t in (B,E)),"Full front-to-back access under or within the split bed for cords")
                ramps.append(zz)
    for x in (-124.3,-104.88,-25.71,0.17,32.47,100.22,124.8):
        for y in (-68.38,-47.41,-20.71,-.33,25.31,42.18,67.39):
            z=74.7-hit(B,x,y,74.7,down)
            r0=j-36.1+hit(R,x,y,j-36.1,up)
            r1=r0+i-j
            check(71.3<z<71.42 and 100.<r1-z<106.3,"Real opposed bottom and pressed surfaces leave rectangular paper envelope")
            supports.append(r1-z)
    for z in (109.32,132.03,161.33,174.18):
        for y in (-26.14,3.15,28.49,49.17):
            a=hit(S,0.,y,z,right);b=hit(S,0.,y,z,left)
            c=145.4-hit(R,145.4,y,j-29.71,left)
            check(2.3<min(a,b)-c<8.,f"Full plate moving down past real cheek walls: {min(a,b)-c:.6f}")
            clearance.append(min(a,b)-c)
    for x in (-112.4,112.4):
        for z in (-6.14,-3.35,1.73,6.29):
            for n in range(38):
                a=n*math.tau/38.+.036;s=math.cos(a);t=math.sin(a)
                dr=hit(C,x,Y,j+z,(s,t,0.))
                g=6.73-hit(J,x+6.73*s,Y+6.73*t,i+z,(-s,-t,0.))
                check(.68<dr-g<.99,"Bored two-sided digital carriage remains around smooth guide in the closed pose")
                fit1.append(dr-g)
    for x in (-43.7,43.7):
        y,z=pivot(A0)
        for n in range(33):
            a=n*math.tau/33.+.031;c0=math.cos(a);s0=math.sin(a)
            u=hit(L,x,y,z,(0.,c0,s0))
            p=5.29-hit(T,x,y+5.29*c0,z+5.29*s0,(0.,-c0,-s0))
            check(.38<u-p<.64,f"Upper visual links actually have pivot bores {u-p:.6f}")
            fit2.append(u-p)
    for x in (-109.,109.):
        for y in (-80.,66.):
            check(clear(G,(x,-121.,123.),back,18.29),"Genuine see-through front fence window remains above the floor")
    check(107.<j-i<111.6,"Discrete digital positions move follower through meaningful A4 envelope")
    return dict(parts=P,paired_tying_slot_vertical_rays=len(bedpaths),actual_front_to_back_cord_rays=len(ramps),
      actual_plate_extension_delta_mm=round(j-i,5),closed_digital_paper_gap_mm=[round(min(supports),5),round(max(supports),5)],
      side_cheeks_min_radial_clearance_mm=round(min(clearance),5),guide_sleeve_min_radial_gap_mm=round(min(fit1),5),
      upper_link_journal_min_gap_mm=round(min(fit2),5),geometric_poses_not_a_pressure_stability_or_load_claim=True)

def stack_temporary(closed):
    m=[Mesh(),Mesh(),Mesh()]
    start=72.77;end=follower(A1)-35.8 if closed else follower(A0)-46.5
    for j in range(28):
        a=(j+.057)/28
        z=start+(end-start)*a
        x=1.44*math.sin(1.82*j);y=.81*math.cos(3.18*j)+.91*math.sin(1.194*j)
        rx=124.6+7.73*math.sin(3.076*j);ry=80.19+5.82*math.cos(1.83*j)
        # Individual actual softly curled page sheets, not a textured cube.
        R=[]
        for d,r in ((0.,0.),(.09,.90),(.4,.997),(.94,1.),(1.28,.998),(1.71,.96),(1.81,0.)):
            if r==0.:
                R.append([(x,y,z+d)])
            else:
                Q=ellipse(x,y,z+d,rx*r,ry*r,.599,128)
                R.append([(xx,yy,zz+r*(.29*math.sin(.081*xx+j)*math.cos(.082*yy+.16*j)+
                                  (.48 if closed else 1.37)*math.sin(.037*xx+.071*yy+j)))
                          for xx,yy,zz in Q])
        m[j%3].add(R)
    return m

def cords():
    m=Mesh()
    z0=49.8;z1=follower(A1)-33.08
    cent=.5*(z0+z1);r=(z1-z0)*.5
    for x in (-64.66,64.66):
        Q=[]
        for j in range(144):
            a=j*math.tau/144
            y=91.33*math.copysign(abs(math.cos(a))**.38,math.cos(a))
            z=cent+r*math.copysign(abs(math.sin(a))**.38,math.sin(a))
            theta=math.atan2(math.sin(a)*91.33,math.cos(a)*r)
            Q.append([(x+3.41*math.cos(t),y+.66*math.sin(t)*math.cos(theta),
                        z+.66*math.sin(t)*math.sin(theta)) for t in (j*math.tau/28 for j in range(28))])
        m.add(Q,True)
    return m

SHOTS={
   "hero":((.006,-.024,.248),(.313,-.541,.218),.792),
   "detail":((.021,.047,.331),(.213,-.257,.097),.365),
   "load":((-.017,-.057,.252),(.245,-.571,.267),.850),
   "press":((.005,-.047,.197),(.274,-.550,.162),.745),
   "tie":((.007,-.045,.127),(.231,-.366,.085),.451),
}

def stage_pose(sc,view):
    if view in ("load","tie"):
        for k in ("Gate","GateGrip"):part(sc,k).data.shape_keys.key_blocks[1].value=1.
    if view in ("press","tie"):
        for k in POSE[:-2]:part(sc,k).data.shape_keys.key_blocks[1].value=1.
    if view in ("load","press","tie"):
        for i,(m,r) in enumerate(zip(stack_temporary(view!="load"),((.453,.333,.213),(.607,.542,.414),(.634,.493,.352)))):
            a=plain("TMP warm recycled paper shade "+str(i+1),r,.795)
            m.put("TMP scrap batch separated sheets "+str(i+1),a)
    if view in ("press","tie"):
        q=plain("TMP warm russet jute lashing",(.431,.212,.108),.728)
        cords().put("TMP two wrapping cords to demonstrate the split plate channels",q)

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc),"pose_max_error_mm":motion(sc)}
    if record:
        write_new(out/f"h397-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H397 QA",json.dumps(q),flush=True)
    return sc,q
def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.082,.073,.063),.837))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    extra=0.
    for loc,power,sx,sy,tint in (
        ((-.341,-.411,.525),107.42,.395,.301,(1,.932,.850)),
        ((.347,.346,.541),131.42,.352,.364,(.896,.949,1)),
        ((.246,-.321,.200),35.05,.288,.172,(1,.961,.904))):
        bpy.ops.object.light_add(type="AREA",location=(loc[0],loc[1],loc[2]+extra))
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.025,-.045,.248) if view not in ("detail","tie") else (.020,-.031,.235 if view=="detail" else .127))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.15
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h397-render-",dir=out) as tmpdir:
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
    print("H397 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","load","press","tie"),nargs="?",default="hero")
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


# END H397 RECIPE
