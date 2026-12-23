"""H289 | 'Alder Arrival': folding luggage stand.
Original oiled hardwood X frames with two aligned side pivots, six
true woven-loop supports and an editable folded display pose. The
carry-on is local set dressing only. Geometrical product model, not
load, transport, fatigue, stability, seating or material certification.
Primary product-type references (shape and materials are original):
https://www.winsomewood.com/products/94420
https://www.roootz.com/en/luggage-racks/hotel-luggage-rack-wood-compact/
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

ASSET="H289"
ROLES=("FrameA","FrameB","RailsA","RailsB","FeetA","FeetB","Pins","Washers","Bands")
MATS=("H289 warm straight-grain oiled hardwood","H289 narrow olive woven strap",
      "H289 aged bronze hinge","H289 dark nonskid heel")
POSE=tuple(k for k in ROLES if k not in ("Pins","Washers"))
Z0=242.52
OPEN=math.radians(36.2)
FOLD=math.radians(7.8)
RAIL=281.5
BANDS=(-204.,-124.,-42.,42.,124.,204.)
N=144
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
    cloud=.54*np.sin(t*(3.82*x+3.11*y))+.28*np.cos(t*(13.42*x-7.64*y))
    grain=.55*np.cos(t*(79.24*x+6.21*y+.43*cloud))+.3*np.cos(t*(177.33*x-17.11*y))
    weave=np.sin(t*191*x)*np.cos(t*161*y)+.51*np.cos(t*123*x)*np.sin(t*211*y)
    metal=.54*np.sin(t*(222.84*y+7.24*x))+.26*np.cos(t*(352.31*y-8.91*x))
    grit=.56*np.sin(t*(183.28*x+259.07*y))+.24*np.cos(t*(304.81*x-122.17*y))
    def mk(i,q,r,h,delta,mtl=0.,coat=.09):
        H=np.array(q,dtype=np.float32)*(1.+delta[...,None])
        m=material(out,MATS[i],H,r,h,57.)
        k=m.node_tree.nodes["Principled BSDF"]
        k.inputs["Metallic"].default_value=mtl;k.inputs["Coat Weight"].default_value=coat
        return m
    w=mk(0,(.354,.191,.097),.416+.056*grain+.036*cloud,.0081*(.6*grain+.3*cloud),
         .151*grain+.144*cloud,.012,.16)
    f=mk(1,(.149,.257,.184),.615+.063*weave+.039*cloud,.0127*(.71*weave+.23*grit),
          .08*cloud+.170*weave)
    b=mk(2,(.487,.367,.258),.319+.062*metal+.039*cloud,.0068*(.78*metal+.19*grit),
         .091*cloud+.089*metal,.854,.14)
    d=mk(3,(.058,.051,.040),.599+.055*grit+.041*cloud,.0087*(.69*grit+.21*cloud),
         .099*cloud+.109*grit)
    return w,f,b,d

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

def grommet_x(m,x,y,z,ir,rr,ext,p=.94):
    m.add([sx(x+f*ext,y,z,r,r,p) for f,r in (
        (-.5,ir+.43),(-.5,rr-.84),(-.423,rr-.18),(-.315,rr),(.315,rr),
        (.423,rr-.18),(.5,rr-.81),(.5,ir+.42),(.402,ir+.08),(.297,ir),
        (-.297,ir),(-.402,ir+.08))],True)

def spin(p,angle):
    x,y,z=p;c=math.cos(angle);s=math.sin(angle)
    return x,y*c-z*s,Z0+y*s+z*c

def outline():
    # Styled sandwich through the pivot plane. Eleven longitudinal
    # stations build a real external contour around an internal drilled hole.
    Q=[]
    profile=[(-292.45,-.09,6.1),(-291.45,-.01,8.67),(-288.39,.45,10.42),
      (-273.6,1.63,10.69),(-249.1,1.81,12.02),(-218.17,1.79,13.62),
      (-181.81,1.25,14.25),(-128.72,.43,14.47),(-81.88,-.28,15.51),(-42.13,-.49,16.44),
      (-18.95,-.47,17.81),(-13.5,-.421,18.07),(-9.2,-.34,18.22),(-4.7,-.265,18.35),(-.0,-.2,18.42),(4.7,-.121,18.38),(9.2,-.04,18.28),(14.2,.057,18.11),(20.41,.16,17.91),(48.18,.89,16.82),
      (89.91,1.54,15.3),(126.73,1.67,14.71),(167.25,1.53,14.48),(210.55,1.37,14.96),
      (244.19,1.17,15.37),(269.7,.94,16.22),(286.55,.69,16.81),
      (294.3,.26,15.37),(297.02,.18,12.44),(298.16,.12,8.13)]
    Q.extend([(q+r,s) for s,q,r in profile])
    Q.extend([(q-r,s) for s,q,r in profile[::-1]])
    return Q

def leg(m,x,th,angle):
    end=outline();per=[math.atan2(s,r) for r,s in end]
    V=[]
    for t,f in ((-.5,.979),(-.46,.992),(-.36,1.),(.36,1.),(.46,.993),(.5,.979)):
        V.append([spin((x+t*th,v*f,s),angle) for v,s in end])
    for t,r in ((.5,5.29),(.462,4.9),(.406,4.72),(.325,4.68),
                (-.325,4.68),(-.406,4.72),(-.462,4.9),(-.5,5.29)):
        V.append([spin((x+t*th,r*math.cos(a),r*math.sin(a)),angle) for a in per])
    m.add(V,True)

def frame(s,outer=False):
    m=Mesh()
    for x in ((-277.35,277.35) if outer else (-250.61,250.61)):
        leg(m,x,22.1,OPEN*s)
    return m

def rails(s,outer=False):
    m=Mesh()
    a=277.35 if outer else 250.61
    for z,r in ((RAIL,15.28),(-132.3,9.74)):
        N0=96;R=[]
        for x,k in ((-a-6.14,0.),(-a-6.14,.79),(-a-5.26,.94),(-a-3.41,1.),(-a+3.15,1.),
                    (-a+7.19,.977),(-a+33.69,.983),(-31.57,.999),(35.19,.999),(a-33.69,.987),
                    (a-7.19,.977),(a-3.15,1.),(a+3.41,1.),(a+5.26,.94),(a+6.14,.79),(a+6.14,0.)):
            R.append([spin(p,OPEN*s) for p in sx(x,0.,z,r*k,r*k,1.,N0)])
        m.add(R)
    return m

def feet(s,outer=False):
    m=Mesh()
    angle=OPEN*s
    for x in ((-277.35,277.35) if outer else (-250.61,250.61)):
        yy=math.sin(angle)*287.8
        m.add([ellipse(x,yy,z,rx,ry,.88,112) for z,rx,ry in (
        (0.,0.,0.),(0.,10.68,12.46),(.49,11.92,13.72),(1.34,12.48,14.17),
        (3.81,12.62,14.06),(7.91,12.46,12.68),(10.94,10.93,11.13),(11.67,0.,0.))])
    return m

def pin():
    m=Mesh()
    for s in (-1.,1.):
        q0=s*238.37;q1=s*290.93
        a,b=sorted((q0,q1))
        eased_x(m,0.,Z0,a,b,4.23,1.)
        for x in (a,b):
            r=2.1
            eased_x(m,0.,Z0,x-r,x+r,7.94,.94)
    return m

def washer():
    m=Mesh()
    for x in (-264.03,264.03):
        grommet_x(m,x,0.,Z0,4.42,8.67,3.14,1.)
    return m

def pathbelt(angle,sag,n=144):
    d=RAIL*math.sin(angle);z0=Z0+RAIL*math.cos(angle)
    R=16.51;P=[]
    for j in range(n):
        t=j/n
        P.append((-d+2.*d*t,z0+R-sag*math.sin(t*math.pi)**2))
    for i in range(48):
        a=math.pi/2.-math.pi*i/48
        P.append((d+R*math.cos(a),z0+R*math.sin(a)))
    for j in range(n):
        t=j/n
        P.append((d-2.*d*t,z0-R-sag*math.sin(t*math.pi)**2))
    for i in range(48):
        a=-math.pi/2.-math.pi*i/48
        P.append((-d+R*math.cos(a),z0+R*math.sin(a)))
    return P[::-1]

def perim(q):
    return sum(math.dist(a,b) for a,b in zip(q,q[1:]+q[:1]))

def strap_state():
    p=pathbelt(OPEN,6.92);length=perim(p)
    a,b=0.,299.
    for _ in range(42):
        q=(a+b)*.5
        if perim(pathbelt(FOLD,q))<length:a=q
        else:b=q
    q=pathbelt(FOLD,(a+b)*.5)
    check(abs(perim(q)-length)<.000001,"Display fold preserves developed band length")
    return p,q

def wrap(P):
    m=Mesh()
    for x in BANDS:
        def ring(offset,X):
            R=[]
            for j,(y,z) in enumerate(P):
                a,b=P[j-1];c,d=P[(j+1)%len(P)]
                D=math.hypot(c-a,d-b)
                # Shape varies minimally across the band while staying on the same rail wraps.
                ripple=.076*math.sin(j*.19)*(abs(X-x)/24.22)**2
                R.append((X,y+offset*(d-b)/D,z-offset*(c-a)/D+ripple))
            return R
        m.add([ring(.83,x-24.22),ring(.83,x+24.22),ring(-.83,x+24.22),ring(-.83,x-24.22)],True)
    return m

def ts(x,y,z):
    return Matrix.Translation((x*.001,y*.001,z*.001))

def numeric_pose(sign):
    return ts(0.,0.,Z0)@Matrix.Rotation((FOLD-OPEN)*sign,4,"X")@ts(0.,0.,-Z0)

def product(root,out):
    a,b,c,d=pbr(root,out)
    op,cl=strap_state()
    for k,g,m,t,sgn in (
        ("FrameA",frame(1,True),a,"wide hinged pair of continuous wood legs",1),
        ("FrameB",frame(-1,False),a,"nested inner hinged pair of wood legs",-1),
        ("RailsA",rails(1,True),a,"front spanning rail and lower stabilizing rail",1),
        ("RailsB",rails(-1,False),a,"rear spanning rail and lower stabilizing rail",-1),
        ("FeetA",feet(1,True),d,"front carrier nonskid contact pads",1),
        ("FeetB",feet(-1,False),d,"rear carrier nonskid contact pads",-1),
        ("Pins",pin(),c,"two visible coaxial pin assemblies across the paired wood bores",0),
        ("Washers",washer(),c,"thin spacer washer on each coaxial side hinge",0),
        ("Bands",wrap(op),b,"six continuous two-surface woven loops around open cross rails",0),
    ):
        uv=lambda _,x,y,z,p,v:(.51+x*1.38+z*.9,.52+(y+.13*z)*2.05)
        if k=="Bands":
            def uv(i,x,y,z,p,v):
                n=len(op);j=i%(n*4);q=j%(n)
                u=(.038,.962,.953,.047)[j//n]
                vv=.055+.89*q/n
                if q==0 and any(v.loops[j].vertex_index%n==n-1 for j in p.loop_indices):vv+=.89
                return u,vv
        o=g.put(k+" | "+t,m,uv)
        if k in POSE:
            o.shape_key_add(name="Basis")
            key=o.shape_key_add(name="Folded (editable endpoint)")
            if k=="Bands":
                for V,Q in zip(key.data,wrap(cl).v):V.co=tuple(c*.001 for c in Q)
            else:
                matrix=numeric_pose(sgn)
                for V,Q in zip(key.data,o.data.vertices):V.co=matrix@Q.co

def bag():
    m=Mesh();D=[]
    for z,x,y,r in (
        (485.29,0.,0.,0.),(485.31,221.2,139.4,.007),(486.19,232.36,151.1,.008),
        (490.63,239.42,158.08,.009),(499.8,245.21,165.97,.01),(516.33,247.12,167.22,.012),
        (533.41,247.21,167.49,.012),(553.54,247.31,167.51,.013),(575.95,247.29,167.75,.012),
        (595.61,246.96,167.35,.013),(622.18,246.38,166.92,.012),(644.86,245.74,166.67,.011),
        (663.5,245.09,165.77,.009),(681.22,244.33,163.09,.007),(694.84,242.24,160.19,.005),
        (704.55,237.71,155.43,.004),(712.32,226.18,147.4,.003),(714.59,218.86,140.07,.002),
        (715.34,209.21,132.66,.001),(715.65,0,0,0)):
        D.append([(0.,0.,z+1.56)] if not x else [
            (x*math.copysign(abs(math.cos(t))**.63,math.cos(t))*(1.+r*math.cos(64.*t)),
             y*math.copysign(abs(math.sin(t))**.63,math.sin(t))*(1.+r*math.cos(64.*t)),z+1.56)
            for t in (j*math.tau/240 for j in range(240))])
    m.add(D)
    return m

def bag_trim():
    m=Mesh()
    m.add([ellipse(0.,0.,z+1.56,rx,ry,.637,224) for z,rx,ry in ((589.1,245.34,166.36),(589.24,246.7,168.22),
       (590.06,247.93,169.51),(593.38,248.06,169.67),(595.34,247.48,168.89),
       (596.02,246.43,167.83),(595.88,245.45,166.56))],True)
    eased_x(m,-176.,587.56,-48.,48.,7.86,.849)
    return m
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
    print("H289 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==12 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Four packed 2K hardwood, webbing, bronze and heel materials")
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
        check(sum("weights" in m for m in doc["meshes"])==len(POSE),"Seven independent shape-preserving folded pose entities")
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
    op,cl=strap_state();X=wrap(op).v;Y=wrap(cl).v
    K={}
    def key(p):return tuple(round(a*20.) for a in p)
    for x,y in zip(X,Y):K[key(x)]=(x,y)
    er=0.;dr=0.
    for k in POSE:
        o=part(sc,k);sk=o.data.shape_keys
        check(sk is not None and len(sk.key_blocks)==2,k+" real folded endpoint through both formats")
        P=numeric_pose(1 if k.endswith("A") else -1)
        for x,y in zip(sk.key_blocks[0].data,sk.key_blocks[1].data):
            p=o.matrix_world@x.co;q=o.matrix_world@y.co
            if k!="Bands":
                er=max(er,((P@p)-q).length);continue
            v=tuple(1000.*u for u in p);h=key(v)
            vals=[K[(h[0]+a,h[1]+b,h[2]+c)] for a in (-1,0,1) for b in (-1,0,1) for c in (-1,0,1)
                  if (h[0]+a,h[1]+b,h[2]+c) in K]
            check(bool(vals),"Open material endpoints correspond across indexed or welded export")
            xx,yy=min(vals,key=lambda X:math.dist(X[0],v))
            dr=max(dr,math.dist(xx,v),math.dist(yy,tuple(t*1000. for t in q)))
    check(er<.000035 and dr<.038,f"Actual rigid / flexible endpoint residuals {er:.7f}, {dr:.7f}")
    return dict(rigid_error_mm=round(1000.*er,6),folded_webbing_error_mm=round(dr,6),
                open_closed_developed_loop_mm=[round(perim(op),6),round(perim(cl),6)])

def fit(sc):
    A={k:surface(part(sc,k)) for k in ROLES};P={k:v for k,(_,v) in A.items()}
    for k,p in P.items():
        n={"Pins":6,"Bands":6}.get(k,2)
        e={"FrameA":0,"FrameB":0,"Pins":12,"Washers":0,"Bands":0}.get(k,4)
        check((p["bodies"],p["euler"])==(n,e),k+" intentionally closed pivots, loops or timber bodies")
    B,F,C,D,E,G,I,J,V=(A[k][0] for k in ROLES)
    u=(0.,0.,1.);d=(0.,0.,-1.)
    gaps=[];wraps=[];sag=[];wear=[];ground=[]
    for i,(T,a,θ) in enumerate(((B,277.35,OPEN),(F,250.61,-OPEN))):
        for sign in (-1.,1.):
            x=a*sign
            for j in range(56):
                t=j*math.tau/56.+.029;c=math.cos(t);s=math.sin(t)
                n=(0.,c,s)
                l=hit(T,x,0.,Z0,n)
                p=4.39-hit(I,x,c*4.39,Z0+s*4.39,tuple(-q for q in n))
                check(.32<l-p<.59,f"Real timber through-bore clearance through actual pin {l-p:.6f}")
                gaps.append(l-p)
            y=math.sin(θ)*287.8
            z=1.41-hit(E if i==0 else G,x,y,1.41,d)
            check(abs(z)<.00087,"Each independent foot reaches the open display ground plane")
            ground.append(z)
    for i,(T,sgn,theta) in enumerate(((C,-1.,OPEN),(D,1.,-OPEN))):
        _,y,z=spin((0.,0.,RAIL),theta)
        for x in BANDS:
            for a in (-1.01,-.58,-.3,.049,.35,.652,1.029):
                n=(0.,sgn*math.cos(a),math.sin(a))
                d0=hit(T,x,y,z,n)
                d1=hit(V,x,y,z,n)
                check(.32<d1-d0<.78,f"Genuine woven wrap around actual rail contact {d1-d0:.6f}")
                wraps.append(d1-d0)
    for x in BANDS:
        for y in (-125.,-100.13,-70.,-36.1,0.,37.99,74.61,103.72,125.3):
            z=501.-hit(V,x,y,501.,d)
            check(477.<z<487.1,f"Broad actual fabric support {z:.6f}")
            sag.append(z)
    for x in (-164.2,-83.1,0.,82.3,163.7):
        for y in (-120.8,-71.91,0.64,72.83,123.13):
            check(clear(V,(x,y,503.4),d,71.3),"The cloth deck is six independent straps, not a seat or continuous breakfast tray")
    for x in (-264.03,264.03):
        for j in range(31):
            a=j*math.tau/31.+.061;c=math.cos(a);s=math.sin(a)
            r=hit(J,x,0.,Z0,(0,c,s))
            pin=4.45-hit(I,x,c*4.45,Z0+s*4.45,(0,-c,-s))
            check(.17<r-pin<.25,"Each real spacer has its own axis hole")
            wear.append(r-pin)
    return dict(parts=P,pivot_actual_min_radial_gap_mm=round(min(gaps),6),
      stand_open_four_ground_samples=len(ground),actual_wrap_rays=len(wraps),actual_inner_band_to_rail_gap_mm=round(min(wraps),6),
      six_strap_working_heights_mm=[round(min(sag),6),round(max(sag),6)],
      washer_min_pin_clearance_mm=round(min(wear),6),no_actual_load_or_seating_rating=True)

SHOTS={
    "hero":((.005,.009,.252),(.391,-.574,.258),.963),
    "detail":((.267,.004,.252),(.255,-.223,.102),.153),
    "use":((.002,.001,.366),(.384,-.574,.232),1.222),
    "fold":((.012,.007,.241),(.341,-.446,.162),.979),
}

def stage_pose(sc,view):
    if view=="fold":
        for k in POSE:part(sc,k).data.shape_keys.key_blocks[1].value=1.
    elif view=="use":
        m=plain("TMP soft clay carry-on molded shell",(.347,.218,.168),.397)
        q=m.node_tree.nodes["Principled BSDF"];q.inputs["Coat Weight"].default_value=.215
        q.inputs["Coat Roughness"].default_value=.386
        bag().put("TMP carry-on scaled for visual context",m)
        n=plain("TMP darker suitcase seam and carry grip",(.092,.066,.054),.479)
        bag_trim().put("TMP suitcase textile band and handle",n)

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"fit":fit(sc),"poses":motion(sc)}
    if record:
        write_new(out/f"h289-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H289 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    # The folded pads bottom at -57.752 mm; contact in both photo poses.
    table=-.05783 if view=="fold" else -.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.082,.075,.067),.837))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    extra=0.
    for loc,power,sx,sy,tint in (
        ((-.432,-.509,.727),133.16,.466,.392,(1,.928,.849)),
        ((.425,.369,.711),147.21,.366,.423,(.888,.946,1)),
        ((.314,-.369,.293),52.12,.296,.258,(1,.951,.889))):
        bpy.ops.object.light_add(type="AREA",location=(loc[0],loc[1],loc[2]+extra))
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.010,.009,.290) if view!="detail" else (.253,.0,.266))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.10
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h289-render-",dir=out) as tmpdir:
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
    print("H289 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use","fold"),nargs="?",default="hero")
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


# END H289 RECIPE
