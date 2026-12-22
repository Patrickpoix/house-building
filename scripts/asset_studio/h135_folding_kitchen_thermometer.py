"""H135 - "Ember Read": folding digital kitchen probe thermometer.
Original clay-red grip, deep smoke-green overmould, brushed asymmetric probe
and an actual rounded LCD well. Geometry-only sample readout "42.8 °C";
not a calibrated instrument or a cooking-temperature recommendation.
Form/function references for folding food probe and protected storage:
https://www.oxo.com/thermocouple-thermometer.html
https://www.thermoworks.com/products/thermapen-one
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail.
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

ASSET="H135"
HX,HY,HZ=-45.70,-19.02,6.24
OPEN=math.radians(-148.)
ROLES=("Back","Body","Screen","Digits","Button","Hinge","Pin","Rotor","Probe","Clip")
BODIES={"Digits":24}
K={"Body":0,"Digits":44,"Hinge":0,"Rotor":0}
PROBE=[(5.81,0.,0.),(5.81,1.96,1.98),(5.89,2.29,2.25),(6.22,2.53,2.53),
       (7.01,2.64,2.64),(8.95,2.66,2.65),(10.39,2.61,2.61),(11.38,2.48,2.47),
       (12.87,2.183,2.18),(14.18,1.98,1.98),(16.21,1.80,1.80),(19.00,1.70,1.70),
       (27.40,1.67,1.66),(37.30,1.66,1.65),(48.10,1.65,1.64),(58.92,1.64,1.63),
       (70.78,1.62,1.61),(80.56,1.60,1.60),(87.24,1.57,1.55),(92.30,1.46,1.43),
       (96.03,1.23,1.22),(98.15,.91,.91),(99.53,.57,.55),(100.49,.33,.32),
       (100.81,.16,.15),(100.94,0.,0.)]
BACK=[(0.,0.,0.,0.),(47.64,11.07,7.37,0.),(50.38,12.75,8.10,.22),(52.21,13.85,8.63,.69),
      (53.30,14.30,9.26,1.28),(54.22,14.83,9.75,2.19),(54.70,15.11,10.10,3.23),
      (54.88,15.21,10.31,4.55),(54.84,15.31,10.37,5.92),(54.77,15.34,10.41,6.68),
      (54.53,15.29,10.35,7.23),(54.21,15.07,10.18,7.51),(53.64,14.71,10.04,7.62),
      (52.82,14.36,9.89,7.63),(52.82,14.36,9.89,8.55),(0.,0.,0.,8.55)]
TOP=[(53.37,14.59,10.09,7.63),(54.05,14.88,10.21,7.66),(54.59,15.16,10.37,7.89),
     (54.93,15.36,10.47,8.43),(55.10,15.46,10.56,9.02),(55.08,15.54,10.63,10.38),
     (54.99,15.53,10.69,11.55),(54.73,15.38,10.71,12.49),(54.33,15.05,10.77,13.31),
     (53.76,14.65,10.61,13.79),(52.84,14.14,10.42,14.07),(51.94,13.52,9.85,14.12),
     (46.18,13.02,9.06,14.12),(37.78,12.47,8.10,14.12),(28.45,11.85,7.05,14.12),
     (-23.52,11.20,5.38,14.12),(-23.12,10.78,5.15,14.04),(-22.95,10.59,5.01,13.87),
     (-22.91,10.54,4.98,13.55),(-22.91,10.54,4.98,8.49),(-23.07,10.70,5.06,7.95),
     (-23.36,11.03,5.24,7.63)]
SCREEN=[(0.,0.,0.,8.55),(19.55,7.32,2.16,8.55),(22.19,9.77,4.07,8.55),(22.53,10.08,4.47,8.68),
        (22.55,10.12,4.51,9.16),(22.55,10.12,4.51,12.27),(22.55,10.12,4.51,13.24),
        (22.53,10.10,4.48,13.58),(22.39,9.96,4.36,13.84),(22.19,9.73,4.12,13.93),
        (21.56,9.10,3.59,13.96),(0.,0.,0.,13.96)]
HINGE=[(2.72,9.91),(4.05,9.91),(5.68,9.91),(6.45,10.01),(6.92,10.33),(7.17,10.86),
       (7.24,11.63),(7.22,12.57),(7.00,13.24),(6.57,13.80),(6.15,14.11),
       (5.23,14.17),(3.50,14.17),(2.73,14.07),(2.68,13.85),(2.68,10.20)]
PIN=[(0.,3.75),(4.93,3.75),(5.17,3.82),(5.26,3.95),(5.24,4.11),(5.02,4.25),
     (3.02,4.25),(2.70,4.30),(2.65,4.42),(2.65,5.33),(2.65,7.20),(2.65,10.84),
     (2.65,13.83),(2.79,14.12),(3.31,14.14),(3.90,14.16),(4.08,14.30),(4.08,14.56),
     (3.95,14.72),(3.66,14.83),(0.,14.83)]
ROTOR=[(2.90,4.32),(5.28,4.32),(5.80,4.50),(6.09,4.91),(6.16,5.43),(6.16,7.63),
       (6.13,8.53),(5.98,9.03),(5.69,9.48),(5.27,9.64),(2.93,9.64),(2.85,9.47),
       (2.85,8.81),(2.85,4.99),(2.85,4.57)]
# Open-front rubber cradle; the tip is recessed between its two protective cheeks.
CLIP=[(-22.09,2.57),(-21.3,2.24),(-19.48,2.16),(-16.00,2.34),(-14.23,2.94),
      (-13.98,3.72),(-13.98,8.92),(-14.24,9.66),(-15.16,10.09),(-18.90,10.49),
      (-20.78,10.63),(-21.41,10.35),(-21.79,9.54),(-21.66,8.77),(-20.70,8.48),
      (-18.52,8.45),(-17.82,8.30),(-17.31,7.83),(-17.24,6.92),(-17.33,5.43),
      (-17.69,4.78),(-18.37,4.43),(-20.08,4.24),(-21.97,4.26),(-22.36,3.81),
      (-22.43,3.16)]
DISPLAY_X,DISPLAY_Y=1.15,.83

def check(ok,message):
    if not ok: raise RuntimeError(message)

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
    c=.50*np.cos(t*(3.12*x+5.26*y))+.31*np.sin(t*(8.15*x-6.18*y))+.16*np.cos(t*(17.34*x+21.1*y))
    grain=.50*np.sin(t*(222*x+179*y))+.29*np.cos(t*(337*x-211*y))+.17*np.sin(t*(433*x+329*y))
    clay=material(out,"H135 smooth smokey guava clay composite",np.array((.345,.116,.080),dtype=np.float32)*
                  (1+(.083*c+.059*grain)[...,None]),.452+.051*grain+.034*c,.015*(.45*grain+.16*c),120.)
    clay.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.18
    dark=plain("H135 muted spruce charcoal overmould",(.090,.137,.111),.496)
    display=plain("H135 ambient sage LCD polarizer",(.361,.448,.318),.339)
    display.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.19
    char=plain("H135 dark phantom-sage readout",(.027,.053,.031),.548)
    # Dark working display is held legible without emissive cheat.
    steel=plain("H135 warm brushed stainless probe",(.520,.490,.428),.330)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.85
    pin=plain("H135 anodized warm bronze axle",(.389,.223,.112),.352)
    pin.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.74
    btn=plain("H135 burnt yellow-orange elastomer button",(.490,.215,.049),.418)
    return clay,dark,display,char,steel,pin,btn

def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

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
    def put(self,role,M):
        me=bpy.data.meshes.new(ASSET+" "+role)
        V=[tuple(t*.001 for t in p) for p in self.v]
        me.from_pydata(V,[],self.f)
        check(not me.validate(),role+" has bad indexing")
        me.update()
        me.materials.append(M)
        uv=me.uv_layers.new(name="Composite shell and stainless shaft UV")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for i in p.loop_indices:
                q=V[me.loops[i].vertex_index]
                x,y,z=q
                uv.data[i].uv=(.5+x/.111,.5+(y+.261*z)/.104)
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



def outline(a,b,r,dx,dy):
    x,y=abs(dx),abs(dy)
    t=min(a/x if x>1.e-15 else 1.e40,b/y if y>1.e-15 else 1.e40)
    if t*x>a-r and t*y>b-r:
        X,Y=a-r,b-r
        p=x*X+y*Y
        t=p+math.sqrt(max(0.,p*p-X*X-Y*Y+r*r))
    return dx*t,dy*t

def capped(M,sections,axes):
    loops=[M.loop(P) for P in sections]
    for a,b in zip(loops,loops[1:]):
        M.join(a,b)
    for ring in (loops[0][::-1],loops[-1]):
        def p(v):
            return tuple(M.v[v][i] for i in axes)
        def turn(a,b,c):
            A,B,C=map(p,(a,b,c))
            return (B[0]-A[0])*(C[1]-A[1])-(B[1]-A[1])*(C[0]-A[0])
        area=sum(p(a)[0]*p(b)[1]-p(a)[1]*p(b)[0] for a,b in zip(ring,ring[1:]+ring[:1]))
        s=math.copysign(1,area)
        L=list(ring)
        while len(L)>3:
            for j,b in enumerate(L):
                a,c=L[j-1],L[(j+1)%len(L)]
                if s*turn(a,b,c)<=1.e-10:continue
                if any(all(s*turn(u,v,w)>=-1.e-10 for u,v in ((a,b),(b,c),(c,a)))
                       for w in L if w not in (a,b,c)):
                    continue
                M.flat.add(len(M.f)); M.f.append((a,b,c)); del L[j]
                break
            else:
                raise RuntimeError("Cannot triangulate a section cap")
        M.flat.add(len(M.f)); M.f.append(tuple(L))

# Rounded stencil fragments are genuinely distinct mesh deposits, not floating images.
SEG={"a":(0.,4.92,4.55,.84),"g":(0.,0.,4.55,.84),"d":(0.,-4.92,4.55,.84),
     "f":(-2.73,2.50,.84,3.86),"b":(2.73,2.50,.84,3.86),
     "e":(-2.73,-2.50,.84,3.86),"c":(2.73,-2.50,.84,3.86)}
ACTIVE=(("4",-14.33,.05,"bcfg"),("2",-5.05,.05,"abged"),("8",6.90,.05,"abcdefg"))
DOT=(.63,-5.06,1.26,1.15)
CGLYPH=((16.91,2.20,2.64,.59),(15.33,.66,.59,2.40),
        (15.33,-1.60,.59,1.80),(16.91,-2.89,2.65,.59))
# Rounded battery contact, simple perimeter and a separate interior bar.

def oval_shell(role,profile,m,x0=0.,y0=0.):
    S=Mesh()
    P=[]
    for a,b,r,z in profile:
        if a==0.0: P.append([(x0,y0,z)]);continue
        Q=[]
        for i in range(208):
            t=i*math.tau/208
            x,y=outline(a,b,r,math.cos(t),math.sin(t))
            Q.append((x0+x,y0+y,z))
        P.append(Q)
    S.add(P)
    return S.put(role,m)

def body(m):
    M=Mesh()
    S=[]
    for a,b,r,z in TOP:
        ci=a<0.
        A=abs(a)
        L=[]
        for i in range(208):
            t=i*math.tau/208
            x,y=outline(A,b,r,math.cos(t),math.sin(t))
            w=1.0 if ci else max(0.,min(.80,(52.8-A)/32.0))
            L.append((x+w*DISPLAY_X,y+w*DISPLAY_Y,z))
        S.append(L)
    M.add(S,True)
    return M.put("Body | molded clay housing around the LCD cutout",m)

def stem_pose(x,y,z):
    s,c=math.sin(OPEN),math.cos(OPEN)
    return (HX+c*x-s*y,HY+s*x+c*y,HZ+z)

def hinge_origin(ob):
    # Store the actual axis as object origin in the native file and the glTF node.
    ob.data.transform(Matrix.Translation(Vector((-.001*HX,-.001*HY,-.001*HZ))))
    ob.location=(.001*HX,.001*HY,.001*HZ)
    return ob

def ring(role,P,m,close=True,grow=False,rotating=False):
    M=Mesh(); S=[]
    for r,z in P:
        if r==0.: S.append([(HX,HY,z)]);continue
        seq=[]
        for i in range(160):
            t=i*math.tau/160
            x,y=polar(r,t)
            # A front shoulder guards the pivot, with gently drawn inward radius
            # in the body direction linked to the ginger-colored moulding.
            if grow and r>5.3:
                y+=.25*max(0.,y/7.)**2
            seq.append((HX+x,HY+y,z))
        S.append(seq)
    M.add(S,close)
    ob=M.put(role,m)
    return hinge_origin(ob) if rotating else ob

def probe(m):
    M=Mesh(); S=[]
    for x,a,b in PROBE:
        if a==0.:
            S.append([stem_pose(x,0.,0.)])
            continue
        P=[]
        for i in range(92):
            t=i*math.tau/92
            P.append(stem_pose(x,a*math.cos(t),b*math.sin(t)))
        S.append(P)
    M.add(S)
    return hinge_origin(M.put("Probe | movable steel sensing shaft",m))

def blocker(m):
    M=Mesh()
    Q=[]
    for x,k in ((46.67,.86),(47.01,.97),(47.59,1.),(50.9,1.),(54.6,1.),(57.55,.99),(58.05,.90),(58.24,.79)):
        Q.append([(x,HY+(y-HY)*k,HZ+(z-HZ)*k) for y,z in CLIP])
    capped(M,Q,(1,2))
    return M.put("Clip | lateral-opening probe tip pocket",m)

def block(A,x,y,a,b,r,h=13.962,z=14.048):
    P=[[(x,y,h)]]
    for q,zz in ((.92,h),(1.,h+.021),(1.,z-.025),(.94,z)):
        L=[]
        for i in range(40):
            t=i*math.tau/40
            u,v=outline(q*a,q*b,q*r,math.cos(t),math.sin(t))
            L.append((x+u,y+v,zz))
        P.append(L)
    P.append([(x,y,z)])
    A.add(P)

def digits(m):
    M=Mesh()
    for k,x,y,act in ACTIVE:
        for pad in act:
            u,v,a,b=SEG[pad]
            block(M,x+u,y+v,a/2,b/2,.268 if a<1 or b<1 else .16)
    x,y,a,b=DOT
    block(M,x,y,a/2,b/2,.36)
    for x,y,a,b in CGLYPH:
        block(M,x,y,a/2,b/2,.185)
    # Degree sign and battery outline have actual open centers.
    for x,y,W,H,p,q in ((12.42,4.03,1.12,1.12,.635,.635),
                         (19.46,5.94,2.09,.94,1.65,.56)):
        P=[]
        for a,b,z in ((p,q,13.963),(W,H,13.963),(W,H,14.049),(p,q,14.049)):
            ring=[]
            for i in range(48):
                t=i*math.tau/48
                u,v=outline(a,b,min(a,b)*.47,math.cos(t),math.sin(t))
                ring.append((x+u,y+v,z))
            P.append(ring)
        M.add(P,True)
    block(M,18.80,5.94,.72,.28,.17)
    return M.put("Digits | protrusion-safe static 42.8 degree C demo",m)

def product(root,out):
    clay,dark,disp,char,steel,pin,btn=pbr(root,out)
    oval_shell("Back | lower smoke-spruce grip case",BACK,dark)
    body(clay)
    oval_shell("Screen | discrete green-grey LCD panel",SCREEN,disp,DISPLAY_X,DISPLAY_Y)
    digits(char)
    button=[(0.,0.,0.,14.12),(3.56,1.98,1.04,14.12),(4.18,2.38,1.34,14.15),
            (4.56,2.62,1.48,14.31),(4.55,2.61,1.49,14.63),
            (4.34,2.47,1.43,14.84),(3.79,2.04,1.14,14.96),(0.,0.,0.,14.97)]
    oval_shell("Button | recessed burnt amber hold control",button,btn,38.85,.99)
    ring("Hinge | stationary counterbored shoulder",HINGE,clay,grow=True)
    ring("Pin | bronze crown and continuous center axle",PIN,pin,close=False)
    ring("Rotor | true annular folding beam pivot",ROTOR,steel,rotating=True)
    probe(steel)
    blocker(dark)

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
    print("H135 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==3 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Three packed 2K housing maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==7 and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if any(k in m["name"] for k in ("smooth smokey guava clay composite",))]
        check(len(tex)==1 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked tactile composite PBR")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only ten intended product meshes")
    for role in ("Rotor","Probe"):
        o=part(sc,role)
        expect=Vector((.001*HX,.001*HY,.001*HZ))
        check((o.matrix_world.translation-expect).length<.000018,"Saved and imported hinge origin")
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
    P={k:surface(part(sc,k)) for k in ROLES}
    T={k:p[0] for k,p in P.items()}
    V={k:p[1] for k,p in P.items()}
    lo=[min(q["lo_mm"][i] for q in V.values()) for i in range(3)]
    hi=[max(q["hi_mm"][i] for q in V.values()) for i in range(3)]
    dims=[hi[i]-lo[i] for i in range(3)]
    check(189.45<dims[0]<189.67 and 87.94<dims[1]<88.35 and 14.95<dims[2]<15.00,
          f"Folding kitchen thermometer bounds {dims}")
    check(abs(lo[2])<.016 and all(row["bodies"]==BODIES.get(k,1) and row["euler"]==K.get(k,2)
                             for k,row in V.items()),"Ten intended parts; LCD stencil deposits and true pin and rotor bores")
    feet=[]
    viewer=[]
    for x in (-42.,-23.1,-3.3,16.8,39.84):
        for y in (-7.91,-.3,8.09):
            feet.append(-.41+hit(T["Back"],x,y,-.41,(0,0,1)))
    for i in range(32):
        t=(i+.27)*math.tau/32
        u,v=polar(1.,t)
        for z in (9.18,11.11,12.88,13.31):
            outer=hit(T["Screen"],DISPLAY_X,DISPLAY_Y,z,(u,v,0))
            r=hit(T["Body"],DISPLAY_X,DISPLAY_Y,z,(u,v,0))
            viewer.append(r-outer)
    check(max(map(abs,feet))<.014 and .32<min(viewer) and max(viewer)<.86,
          f"Stable lower housing; slate display sits with positive perimeter fit in its actual cutout {(min(feet),max(feet),min(viewer),max(viewer))}")
    minima=[]
    for x,y in ((-14.32,.05),(-17.06,2.55),(-11.60,2.55),(-5.05,4.96),
                (-2.32,2.55),(6.90,-4.87),(9.63,-2.45),(.63,-5.06),(16.91,2.20),(18.80,5.94)):
        upper=14.32-hit(T["Screen"],x,y,14.32,(0,0,-1))
        lower=13.81+hit(T["Digits"],x,y,13.81,(0,0,1))
        minima.append(lower-upper)
    check(min(minima)>-.011 and max(minima)<.022,"Digital sample strokes align on glass and remain visibly distinct")
    btn=[]
    for x,y in ((38.85,.99),(37.75,.57),(40.15,.78),(39.62,1.47)):
        a=14.51-hit(T["Body"],x,y,14.51,(0,0,-1))
        b=13.92+hit(T["Button"],x,y,13.92,(0,0,1))
        btn.append(b-a)
    check(max(map(abs,btn))<.031,f"Control shoulder seats on the moulded face {btn}")
    shaft=[]
    neck=[]
    for i in range(40):
        t=(i+.29)*math.tau/40
        u,v=polar(1.,t)
        for z in (4.99,5.76,6.67,7.53,8.65,9.15):
            pin=hit(T["Pin"],HX,HY,z,(u,v,0))
            bore=hit(T["Rotor"],HX,HY,z,(u,v,0))
            shaft.append(bore-pin)
        X,Y=polar(4.86,t)
        pin_top=4.30-hit(T["Pin"],HX+X,HY+Y,4.30,(0,0,-1))
        rotor_floor=4.30+hit(T["Rotor"],HX+X,HY+Y,4.30,(0,0,1))
        neck.append(rotor_floor-pin_top)
    check(.182<min(shaft)<.209 and max(shaft)<.218 and .047<min(neck) and max(neck)<.095,
          f"The probe has a real radial journal and axial washer seating {min(shaft),max(shaft),min(neck),max(neck)}")
    u,v=polar(1.,OPEN)
    base_dist=hit(T["Probe"],HX,HY,HZ,(u,v,0))
    shell_start=hit(T["Rotor"],HX,HY,HZ,(u,v,0))
    x,y=HX+(shell_start+.02)*u,HY+(shell_start+.02)*v
    shell_end=shell_start+.02+hit(T["Rotor"],x,y,HZ,(u,v,0))
    check(.32<shell_end-base_dist<.39,"Probe root attaches to rotor but not into axle bore")
    # Measure probe radii at the actual saved pose and apply the true in-plane hinge transform.
    radii={}
    for X in (7.6,8.94,10.63,12.68,16.55,23.25,36.,55.9,72.7,83.4,90.50,92.81,95.52,98.61,100.07):
        x,y=HX+X*u,HY+X*v
        radii[X]=3.14-hit(T["Probe"],x,y,HZ+3.14,(0,0,-1))
    envelope=min(V["Body"]["lo_mm"][1],V["Back"]["lo_mm"][1])-HY-max(radii.values())
    hl=V["Hinge"]["lo_mm"][2]-(HZ+max(radii.values()))
    check(.762<envelope<.91 and .91<hl<1.17,
          f"The full front-side folding sweep clears the fixed housing and overhead shoulder {envelope,hl}")
    clip_free=[]
    slot_rays=0
    for X in (92.81,95.52,98.61,100.07):
        for a in (0.,-.020,-.041,-.065):
            x,y=HX+X*math.cos(a),HY+X*math.sin(a)
            rad=radii[X]
            if a==0.:
                ceiling=hit(T["Clip"],x,y,HZ,(0,0,1))
                floor=hit(T["Clip"],x,y,HZ,(0,0,-1))
                back=hit(T["Clip"],x,y,HZ,(0,1,0))
                clip_free.append(min(ceiling,floor,back)-rad)
            for z in (HZ-rad-.015,HZ,HZ+rad+.015):
                check(clear(T["Clip"],(x,HY-14.8,z),(0,1,0),15.14),
                      "Open lateral route for the probe entering the tip guard")
                slot_rays+=1
    cap_depth=V["Clip"]["hi_mm"][0]-(HX+PROBE[-1][0])
    check(.28<min(clip_free) and max(clip_free)<2.05 and 2.92<cap_depth<3.08,
          f"Probe tip is actually recessed inside both outer pockets {clip_free,cap_depth}")
    tip=HX+PROBE[-1][0]*u,HY+PROBE[-1][0]*v
    return dict(dimensions_mm=[round(v,4) for v in dims],mesh_parts=V,
                proof=dict(static_display="42.8 C",preview_open_rotation_degrees=round(math.degrees(OPEN),3),
                           probed_axes_sampled=len(shaft),journal_radial_mm=[round(min(shaft),4),round(max(shaft),4)],
                           swing_away_from_housing_clearance_mm=round(envelope,4),
                           measured_tip_guard_min_clearance_mm=round(min(clip_free),4),
                           measured_closed_tip_recess_mm=round(cap_depth,4),closed_guard_mouth_ray_checks=slot_rays,
                           thermal_shaft_diameter_after_taper_mm=round(radii[36.]*2,4),
                           screen_bezel_clearance_mm=[round(min(viewer),4),round(max(viewer),4)],
                           example_pose_tip_xy_mm=[round(x,4) for x in tip]),
                limitations="Mechanical mockup, no electronics or sensing performance. Display is geometry, not calibration, doneness or safety advice.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h135-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H135 QA",json.dumps(q),flush=True)
    return sc,q

def fruit_material(name,deep,light):
    m=plain(name,deep,.395)
    nt=m.node_tree; sh=nt.nodes["Principled BSDF"]
    sh.inputs["Coat Weight"].default_value=.145
    sh.inputs["Coat Roughness"].default_value=.337
    sh.inputs["Subsurface Weight"].default_value=.133
    sh.inputs["Subsurface Scale"].default_value=.0022
    sh.inputs["Subsurface Radius"].default_value=(1.,.61,.35)
    t=nt.nodes.new("ShaderNodeTexNoise")
    t.inputs["Scale"].default_value=8.3
    t.inputs["Detail"].default_value=3.4
    t.inputs["Roughness"].default_value=.71
    f=nt.nodes.new("ShaderNodeValToRGB")
    f.color_ramp.elements[0].position=.13
    f.color_ramp.elements[0].color=(*deep,1)
    f.color_ramp.elements[1].position=.88
    f.color_ramp.elements[1].color=(*light,1)
    nt.links.new(t.outputs["Fac"],f.inputs["Fac"])
    nt.links.new(f.outputs["Color"],sh.inputs["Base Color"])
    s=nt.nodes.new("ShaderNodeTexNoise")
    s.inputs["Scale"].default_value=83.
    s.inputs["Detail"].default_value=2.5
    b=nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value=.16
    b.inputs["Distance"].default_value=.00062
    nt.links.new(s.outputs["Fac"],b.inputs["Height"])
    nt.links.new(b.outputs["Normal"],sh.inputs["Normal"])
    return m

def fruit_ball(cx,cy,R,m,phase):
    seq=[[(cx,cy,.025)]]
    for j in range(1,53):
        a=-math.pi*.5+math.pi*j/53
        A=math.cos(a)
        ring=[]
        for i in range(92):
            t=i*math.tau/92
            F=1+.019*A*math.cos(3*t-.8*a+phase)+.011*math.sin(11*t+3*a)*A
            x,y=polar(R*A*F,t)
            z=.025+R*(1+math.sin(a))+.028*R*A*math.sin(3*t+.4*phase+a)*math.sin(a)
            ring.append((cx+x,cy+y,z))
        seq.append(ring)
    seq.append([(cx,cy,.025+2*R)])
    M=Mesh(); M.add(seq)
    M.put("Temporary fruit ball witness",m)

def witnesses():
    orange=fruit_material("Temporary juicy cantaloupe",(.424,.116,.024),(.821,.348,.074))
    green=fruit_material("Temporary pale honeydew",(.376,.436,.123),(.666,.715,.299))
    fruit_ball(-64.,-34.5,14.56,orange,.45)
    fruit_ball(-32.,-36.1,10.64,green,1.83)


def rosemary_leaf(base,bend,tip,width,mat):
    P=Vector(base); Q=Vector(bend); R=Vector(tip)
    M=Mesh(); seq=[[tuple(P)]]
    for j in range(1,18):
        f=j/18.
        c=(1-f)**2*P+2*(1-f)*f*Q+f*f*R
        tan=(Q-P)*(1-f)+(R-Q)*f
        side=tan.cross(Vector((0.06,.07,1.0))).normalized()
        up=side.cross(tan).normalized()
        s=math.sin(f*math.pi)**.79*(1.-.22*f)
        A=width*s
        ring=[]
        for h in range(14):
            t=h*math.tau/14
            ring.append(tuple(c+side*(A*math.cos(t))+up*(A*.26*math.sin(t)+.14*s*math.cos(t)**2)))
        seq.append(ring)
    seq.append([tuple(R)])
    M.add(seq)
    M.put("Temporary narrow rosemary leaf",mat)

def witnesses():
    stalk=plain("Temporary natural green-brown rosemary stem",(.143,.174,.066),.558)
    herbs=tuple(plain("Temporary rosemary leaf",q,.472) for q in
                ((.087,.168,.065),(.102,.194,.078),(.136,.218,.097)))
    for m in herbs:
        sh=m.node_tree.nodes["Principled BSDF"]
        sh.inputs["Subsurface Weight"].default_value=.113
        sh.inputs["Subsurface Scale"].default_value=.0009
    pts=[(-12.57,-8.98,.76),(-12.51,-9.00,2.22),(-12.42,-9.10,4.47),(-12.23,-9.23,6.18),
         (-10.85,-6.88,8.74),(-8.38,-4.57,11.01),(-5.35,-1.40,13.05),(-1.6,.77,14.58),
         (2.82,3.38,15.93),(7.4,7.24,17.46),(12.14,10.07,17.79),
         (16.84,12.35,17.1),(20.6,13.73,16.0)]
    V=[Vector(p) for p in pts]
    M=Mesh()
    seq=[[pts[0]]]
    for j,p in enumerate(V):
        tangent=V[min(len(V)-1,j+1)]-V[max(0,j-1)]
        u=tangent.cross(Vector((0.,1.,0.))).normalized()
        v=tangent.normalized().cross(u)
        r=.68-.40*(j/(len(V)-1))**1.38
        seq.append([tuple(p+u*(r*math.cos(t))+v*(r*math.sin(t))) for t in (i*math.tau/20 for i in range(20))])
    seq.append([pts[-1]])
    M.add(seq)
    M.put("Temporary rosemary stem threaded through 3.32 mm bore",stalk)
    for j in range(4,len(V)-1):
        C=V[j]
        tangent=V[j+1]-V[j-1]
        d=Vector((tangent.x,tangent.y,.0)).normalized()
        Q=Vector((-d.y,d.x,0.))
        L=13.66-.58*(j-4)
        for sign in (-1,1):
            s=sign*(1.05+.10*math.sin(j*1.55))
            B=C+.18*sign*Q
            C1=C+d*L*.31+Q*(L*.41*s)+Vector((0,0,3.5))
            R=C+d*L*.64+Q*(L*.63*s)+Vector((0,0,2.2+.55*math.cos(j*.77+sign)))
            rosemary_leaf(B,C1,R,.79+.17*math.cos(j*.71+sign),herbs[(j+(sign>0))%3])
    for i,(x,y,phi,L) in enumerate(((-39.,-29.8,-.30,12.6),(-30.0,-32.16,.92,9.5),(-24.7,-34.4,.41,12.0))):
        rosemary_leaf((x,y,.29),(x+L*.46*math.cos(phi),y+L*.53*math.sin(phi),1.03),
                      (x+L*math.cos(phi),y+L*math.sin(phi),.24),.83,herbs[i])


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view=="detail":
        for k in ("Rotor","Probe"):
            part(scene,k).rotation_euler.z-=OPEN

    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00007))
    bpy.context.object.data.materials.append(plain("Temporary warm ochre-grey studio paper",(.134,.120,.099),.854))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.132,-.145,.199),25,.220,.129,(1,.946,.861)),
        ((.114,.143,.176),17,.181,.106,(.909,.952,1)),
        ((.074,-.111,.086),5.5,.109,.076,(1,.955,.883))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((-.026,-.003,.007))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((-.039,-.023,.010),(.061,-.176,.146),.228),
        "detail": ((.002,-.007,.008),(.045,-.139,.150),.145),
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
        orient=orient @ Quaternion((0,0,1),math.radians(9.4))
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
    scene.view_settings.exposure=-1.22
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h135-render-",dir=out) as tmpdir:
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
    print("H135 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail"),nargs="?",default="hero")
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

# END H135 RECIPE

# END H135 RECIPE

# END H135 RECIPE

# END H135 RECIPE
