"""H126 - "Morello Press": countertop single-cherry pitter.
Original toasted oat cantilever press, dark mulberry silicone fruit nest,
brushed metal plunger and pulled amber catch cup. No logos, packaging or fruit in exports.
Reference mechanisms (not an exterior replica):
https://www.leifheit.com/en-en/stoner/16882/cherry-pitter/37211
https://www.westmark.de/en-us/cherry-stoner-kerni-black-edition-40022260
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
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ASSET="H126"
CX=-13.50
N=144
STROKE=31.05
COIL_LO,COIL_HI,TURNS,WIRE=88.47,124.83,3.75,.47
ROLES=("Base","Frame","Left","Right","Ring","Seat","Drawer","Guide","Plunger","Spring","Knob")
K={"Base":2,"Frame":2,"Left":2,"Right":2,"Ring":0,"Seat":0,"Drawer":2,"Guide":0,"Plunger":2,"Spring":2,"Knob":2}
RING=[(15.36,31.80),(18.48,31.80),(18.90,32.04),(19.07,32.55),(19.07,37.37),
      (18.98,38.20),(18.72,38.68),(18.21,38.90),(15.14,38.90),(15.10,38.52),
      (15.19,38.23),(15.32,37.95),(15.33,32.31)]
SEAT=[(6.03,30.95),(13.99,30.95),(14.53,31.18),(14.82,31.80),(14.85,37.46),
      (14.93,38.59),(15.24,39.14),(16.13,39.41),(16.35,39.76),(16.08,40.37),
      (15.44,40.64),(12.41,40.69),(11.46,40.38),(10.55,39.56),(9.18,37.98),
      (8.05,36.18),(6.63,34.27),(5.63,32.60),(5.47,31.65),(5.53,31.17)]
DRAW=[(0,8.98),(10.73,8.98),(11.92,9.13),(12.52,10.00),(12.97,12.20),
      (13.19,18.10),(13.28,20.97),(13.34,24.66),(13.42,25.96),(13.22,26.57),
      (12.67,26.85),(12.14,26.74),(11.80,26.37),(11.74,25.76),(11.67,24.25),
      (11.24,17.23),(10.52,13.20),(9.13,11.06),(7.75,10.76),(0,10.63)]
GUIDE=[(4.15,74.50),(9.67,74.50),(11.23,74.76),(12.18,75.51),(12.84,76.63),
       (13.30,77.76),(13.65,78.90),(13.65,82.85),(13.41,83.90),(12.90,85.08),
       (12.02,86.30),(11.19,87.24),(10.42,87.77),(9.75,88.00),(4.38,88.00),
       (4.14,87.82),(4.13,87.48),(4.13,74.79)]
ROD=[(0,60.20,0),(1.20,60.20,.06),(2.45,60.52,.16),(3.23,61.04,.55),
     (3.79,62.06,1.),(3.79,64.37,1.),(3.76,65.47,.85),(3.66,67.05,.45),
     (3.53,69.70,.16),(3.68,72.16,0),(3.73,74.45,0),(3.73,85.00,0),
     (3.73,97.46,0),(3.73,119.50,0),(3.78,123.98,0),(4.95,125.30,0),(0,125.30,0)]
KNOB=[(0,125.30),(8.54,125.30),(11.15,125.38),(13.92,125.64),(15.49,126.16),
      (16.74,126.89),(17.32,127.74),(17.38,128.52),(17.12,129.86),(16.43,131.16),
      (15.29,132.47),(13.28,133.52),(10.34,134.38),(7.08,134.85),(3.44,135.04),
      (0,135.10)]
BASE=[(0,0,0),(47.9,29.0,0),(48.6,30.2,.32),(49.9,31.7,1.15),
      (51.0,32.7,2.31),(51.5,33.0,3.23),(51.53,33.0,5.54),
      (51.18,32.62,6.62),(50.63,32.04,7.70),(49.64,31.18,8.54),
      (48.66,30.42,8.98),(0,0,8.98)]
# Rounded forged arm: base foot, lean through the yoke, short landing into the ram guide.
ARM=[(26.4,8.98,6.19,7.7),(26.4,9.48,6.46,8.0),(26.45,11.68,6.73,8.2),
     (26.57,14.80,6.71,8.1),(27.07,20.00,6.31,7.75),(27.99,27.65,5.85,7.33),
     (28.68,35.30,5.45,7.07),(29.06,42.26,5.18,6.86),(29.11,48.40,5.10,6.82),
     (28.66,54.64,5.18,6.81),(27.67,60.90,5.35,6.78),(25.94,66.51,5.60,6.74),
     (23.13,71.66,5.43,6.71),(19.55,75.62,4.89,6.63),(15.86,78.31,4.31,6.50),
     (12.00,79.73,3.97,6.43),(7.75,80.36,3.72,6.19),(3.40,80.56,3.52,5.90),
     (.59,80.59,3.39,5.68),(-.28,80.59,3.20,5.41)]

def check(ok,message):
    if not ok:
        raise RuntimeError(message)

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
    v=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=v[None,:],v[:,None]
    t=math.tau
    shade=.52*np.cos(t*(2.3*x+5.6*y))+.24*np.sin(t*(8.5*x-4.4*y))
    grit=.45*np.sin(t*(237*x+182*y))+.39*np.cos(t*(334*x-119*y))+.14*np.sin(t*(419*x+346*y))
    shell=material(out,"H126 fine toasted oatmeal enamel",
                   np.array((.449,.335,.225),dtype=np.float32)*(1+(.041*shade+.034*grit)[...,None]),
                   .417+.027*shade+.044*grit,.016*(.64*grit+.16*shade),102.)
    shell.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.14
    ring=plain("H126 brushed warm stainless",(.52,.468,.378),.347)
    ring.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.84
    liner=plain("H126 quiet mulberry fruit seat",(.184,.039,.050),.52)
    drawer=plain("H126 warm amber molded catch cup",(.337,.141,.052),.323)
    d=drawer.node_tree.nodes["Principled BSDF"]
    d.inputs["Coat Weight"].default_value=.12
    d.inputs["Coat Roughness"].default_value=.37
    swirl=.36*np.sin(t*(1.35*x-1.8*y))+.16*np.cos(t*(4.1*x+y))
    grain=.52*np.sin(t*(x*2.22+26*y+swirl))+.25*np.cos(t*(x*4.1+43*y))
    fibres=.47*np.sin(t*(x*2.4+156*y+swirl))+.29*np.cos(t*(x*4.6+183*y))
    pores=(.5+.5*np.sin(t*(2.11*x+188*y+swirl)))**20
    wood=material(out,"H126 oiled dark cinnamon beech cap",
                  np.array((.322,.145,.065),dtype=np.float32)*
                  (1+(.154*grain+.061*shade+.069*fibres-.141*pores)[...,None]),
                  .507+.052*grain+.037*pores,.017*(.41*grain+.25*fibres-.28*pores),42.)
    wood.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.11
    return shell,ring,liner,drawer,wood

def signed_pow(x,p):
    return math.copysign(abs(x)**p,x)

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
        uv=me.uv_layers.new(name="Rolled shells and cap reference grain")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for i in p.loop_indices:
                q=V[me.loops[i].vertex_index]
                x,y,z=q
                if role.startswith("Knob"):
                    uv.data[i].uv=(.5+(x-.001*CX)/.044,.5+y/.044)
                else:
                    uv.data[i].uv=(.48+x/.159+.11*z/.136,.51+(y+.277*z)/.126)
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


def obj_lathe(role,profile,material,finish=None,close=False):
    M=Mesh()
    seq=[]
    for row in profile:
        r,z=row[:2]
        if r==0:
            seq.append([(CX,0,z)])
        else:
            q=[]
            for i in range(N):
                t=i*math.tau/N
                rr=r+(finish(r,z,t,row) if finish else 0)
                x,y=polar(rr,t)
                q.append((CX+x,y,z))
            seq.append(q)
    M.add(seq,close)
    return M.put(role,material)

def draw_shape(r,z,t,row):
    f=max(0.,min(1.,(z-15.)/8.8))
    return 7.9*f**1.65*max(0.,-math.sin(t))**16

def rod_shape(r,z,t,row):
    amp=row[2]
    return amp*(.415*math.cos(4*t)+.091*math.cos(8*t))

def base(m):
    seq=[]
    for a,b,z in BASE:
        if a==0:
            seq.append([(-2.25,0,z)])
        else:
            seq.append([(-2.25+a*signed_pow(math.cos(i*math.tau/N),.637),
                         b*signed_pow(math.sin(i*math.tau/N),.637),z) for i in range(N)])
    M=Mesh(); M.add(seq)
    return M.put("Base | rounded forged countertop plinth",m)

def arm(m):
    seq=[]
    for j,(x,z,a,b) in enumerate(ARM):
        p=ARM[max(0,j-1)]; q=ARM[min(j+1,len(ARM)-1)]
        dz,dx=q[1]-p[1],q[0]-p[0]
        L=math.hypot(dz,dx)
        ring=[]
        for i in range(96):
            t=i*math.tau/96
            rx=a*math.cos(t)
            y=b*math.sin(t)
            xx,zz=x+rx*dz/L,z-rx*dx/L
            if j==0:
                zz=z
            if j>=len(ARM)-2:
                xx-=max(0.,1.-abs(x+.28)/1.5)*.80*(y/b)**2
            ring.append((xx,y,zz))
        seq.append(ring)
    # Fan caps are explicit and strictly convex except the gently keyed terminal;
    # the latter remains single-valued across its yz section.
    seq=[[(ARM[0][0],0,ARM[0][1])]]+seq+[[(-.36,0,ARM[-1][1])]]
    M=Mesh(); M.add(seq)
    return M.put("Frame | one-piece forged cantilever",m)

def post(right,m):
    x=CX+(17.51 if right else -17.51)
    seq=[]
    P=[(0,0,8.98),(2.84,7.93,8.98),(3.19,8.31,9.39),
       (3.21,8.29,10.87),(3.12,7.91,12.66),(2.67,7.03,16.75),
       (2.62,6.38,20.38),(2.69,5.88,25.40),(2.92,5.71,28.70),
       (3.04,5.58,30.71),(2.95,5.42,31.80),(0,0,31.80)]
    for a,b,z in P:
        if a==0: seq.append([(x,0,z)])
        else:
            seq.append([(x+a*signed_pow(math.cos(i*math.tau/96),.73),
                         b*signed_pow(math.sin(i*math.tau/96),.73),z) for i in range(96)])
    M=Mesh();M.add(seq)
    return M.put(("Right" if right else "Left")+" | sculpted receiver pier",m)

def coil(m):
    seq=[]
    for j in range(361):
        a=TURNS*math.tau*j/360
        z=COIL_LO+(COIL_HI-COIL_LO)*j/360
        c,s=math.cos(a),math.sin(a)
        R=7.25
        p=(COIL_HI-COIL_LO)/(TURNS*math.tau)
        L=math.hypot(R,p)
        ring=[]
        for k in range(20):
            t=math.tau*k/20
            A=WIRE*math.cos(t)
            B=WIRE*math.sin(t)
            ring.append((CX+(R+A)*c+B*s*p/L,(R+A)*s-B*c*p/L,z+B*R/L))
        seq.append(ring)
    seq=[[(CX+7.25,0,COIL_LO)]]+seq+[[(CX, -7.25, COIL_HI)]]
    M=Mesh(); M.add(seq)
    return M.put("Spring | visible continuous return helix",m)

def product(root,out):
    tone,metal,liner,catch,wood=pbr(root,out)
    base(tone)
    arm(tone)
    post(False,tone)
    post(True,tone)
    obj_lathe("Ring | metal seat carriage",RING,metal,close=True)
    obj_lathe("Seat | soft taper and through eject hole",SEAT,liner,close=True)
    obj_lathe("Drawer | open pull-away catch cup",DRAW,catch,draw_shape)
    obj_lathe("Guide | continuous bored plunger bearing",GUIDE,metal,close=True)
    obj_lathe("Plunger | chamfered four-lobe crown and shaft",ROD,metal,rod_shape)
    coil(metal)
    obj_lathe("Knob | cinnamon beech palm button",KNOB,wood)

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
    print("H126 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K enamel and timber maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==5 and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if any(k in m["name"] for k in ("oatmeal enamel","cinnamon beech cap"))]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked enamel and wood PBR")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only eleven intended product meshes")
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
    S={k:p[1] for k,p in P.items()}
    lo=[min(p["lo_mm"][i] for p in S.values()) for i in range(3)]
    hi=[max(p["hi_mm"][i] for p in S.values()) for i in range(3)]
    dims=[h-l for l,h in zip(lo,hi)]
    check(102.95<dims[0]<103.17 and 65.94<dims[1]<66.07 and 135.05<dims[2]<135.17,
          f"Countertop press dimensions {dims}")
    check(abs(lo[2])<.016 and all(s["bodies"]==1 and s["euler"]==K[k] for k,s in S.items()),
          "One connected body per part; real open carriage, seat and guide")
    zs=[-2+hit(T["Base"],x,y,-2,(0,0,1)) for x in (-35,-15,6.,24.,34.) for y in (-15,0,15)]
    check(max(map(abs,zs))<.018,"Continuous stable ground support")
    touch=[]
    for name,xx in (("Frame",26.4),("Left",CX-17.51),("Right",CX+17.51),("Drawer",CX)):
        for d in (-1.4,0,1.32):
            u=14.-hit(T["Base"],xx,d,14.,(0,0,-1))
            l=8.64+hit(T[name],xx,d,8.64,(0,0,1))
            touch.append(l-u)
    check(max(map(abs,touch))<.045,f"Pier, cantilever and catcher seat on base {touch}")
    pier=[]
    for name,sgn in (("Left",-1),("Right",1)):
        for d in (-1.42,0,1.42):
            xx=CX+sgn*17.51+d*.55
            z=31.52+hit(T["Ring"],xx,d,31.52,(0,0,1))
            q=32.25-hit(T[name],xx,d,32.25,(0,0,-1))
            pier.append(z-q)
    check(max(map(abs,pier))<.048,"Two supports reach the metal carriage")
    frame=[]
    for y in (-1.41,0.,1.47):
        for z in (79.80,80.63,81.46):
            x1=-4+hit(T["Frame"],-4,y,z,(1,0,0))
            x2=5-hit(T["Guide"],5,y,z,(-1,0,0))
            frame.append(x1-x2)
    check(-.73<min(frame) and max(frame)<.04,f"Guide seats into the terminal keyed collar {frame}")
    gauge_rays=[]
    for r in (0.,1.2,2.7,3.9,5.15):
        for i in range(24):
            x,y=polar(r,(i+.27)*math.tau/24)
            q=(CX+x,y,29.45)
            check(clear(T["Seat"],q,(0,0,1),14.0) and clear(T["Ring"],q,(0,0,1),14.0),
                  "Free 10.3-mm ejection envelope through the detached liner and collar")
            gauge_rays.append(q)
    angular=[(i+.27)*math.tau/32 for i in range(32)]
    in_guide=[]
    inside_seat=[]
    trim=[]
    for t in angular:
        u,v=polar(1,t)
        for z in (75.02,77.8,80.1,84.,87.05):
            hole=hit(T["Guide"],CX,0,z,(u,v,0))
            shaft=hit(T["Plunger"],CX,0,z,(u,v,0))
            in_guide.append(hole-shaft)
        for z in (62.25,63.40,64.60,65.40,66.90):
            hole=hit(T["Seat"],CX,0,z-STROKE,(u,v,0))
            rod=hit(T["Plunger"],CX,0,z,(u,v,0))
            inside_seat.append(hole-rod)
        for z in (32.7,34.2,36.,37.2):
            hole=hit(T["Ring"],CX,0,z,(u,v,0))
            si=hit(T["Seat"],CX,0,z,(u,v,0))
            so=si+.025+hit(T["Seat"],CX+(si+.025)*u,(si+.025)*v,z,(u,v,0))
            trim.append(hole-so)
    check(.34<min(in_guide)<.45 and max(in_guide)<.55,"The actual plunger slides in its guide")
    check(1.02<min(inside_seat) and max(inside_seat)<5.5,
          f"Pressed four-lobe head clears silicone {min(inside_seat),max(inside_seat)}")
    check(.37<min(trim) and max(trim)<.57,"Replaceable nested stone seat fits metal collar")
    center_candidates=[]
    for i in range(11):
        r=7.20+.32*i
        for t in angular[::4]:
            x,y=polar(r,t)
            upper=43-hit(T["Seat"],CX+x,y,43,(0,0,-1))
            center_candidates.append(upper+math.sqrt(11.20**2-r*r))
    center=max(center_candidates)
    crown=hit(T["Plunger"],CX,0,57,(0,0,1))+57
    catch_top=S["Drawer"]["hi_mm"][2]
    press_limit=crown-STROKE
    check(43.9<center<44.9 and 3.9<crown-(center+11.20)<5.5 and 2.0<press_limit-catch_top<2.6,
          "Nominal fruit loads at rest and shaft exhausts below seat but above cup")
    margins=[S["Drawer"]["lo_mm"][0]-S["Left"]["hi_mm"][0],
             S["Right"]["lo_mm"][0]-S["Drawer"]["hi_mm"][0]]
    # Worst-case full-height envelopes, not just a single slice.
    check(min(margins)>.79 and catch_top<S["Ring"]["lo_mm"][2]-4.8,
          f"Front withdrawal path is clear between both piers {margins}")
    floor=29-hit(T["Drawer"],CX,0,29,(0,0,-1))
    check(10.56<floor<10.72 and catch_top-floor>16.0,"Catch cup is truly open into a closed floor")
    spring_lo,spring_hi=S["Spring"]["lo_mm"][2],S["Spring"]["hi_mm"][2]
    spring_guide=89-hit(T["Guide"],CX+7.25,0,89,(0,0,-1))
    spring_button=124.0+hit(T["Knob"],CX+7.25,0,124.0,(0,0,1))
    compressed=(spring_hi-spring_lo-.94-STROKE)/TURNS-.94
    check(max(abs(spring_lo-spring_guide),abs(spring_hi-spring_button))<.09 and compressed>.39,
          "Helix lands on both parts and keeps positive idealized pitch clearance at full travel")
    return dict(dimensions_mm=[round(v,4) for v in dims],mesh_parts=S,
                proof=dict(open_ejection_rays=len(gauge_rays),ejection_diameter_mm=10.30,
                           nominal_fruit_diameter_mm=22.4,fruit_centre_z_mm=round(center,4),
                           rest_fruit_loading_clearance_mm=round(crown-(center+11.20),4),
                           modelled_press_travel_mm=STROKE,remaining_tip_to_cup_lip_mm=round(press_limit-catch_top,4),
                           actual_guide_radial_mm=[round(min(in_guide),4),round(max(in_guide),4)],
                           plunger_into_seat_min_radial_mm=round(min(inside_seat),4),
                           fitted_seat_radial_mm=[round(min(trim),4),round(max(trim),4)],
                           min_pull_cup_clearance_between_piers_mm=round(min(margins),4),
                           ideal_full_travel_intercoil_gap_mm=round(compressed,4),
                           seat_pier_z_gap_max_mm=round(max(map(abs,pier)),4)),
                limitations="Geometric fit study in the rest pose, not measured spring force, fruit yield, actual pit trajectory or dishwasher/food-contact certification.")

def witnesses(proof):
    # A single seated destemmed ripe cherry clarifies the dedicated fixture.
    # A pit from a prior cycle independently demonstrates the destination.
    cz=proof["fruit_centre_z_mm"]+.07
    fruit=plain("Temporary ripe cherry with skin highlights",(.188,.011,.023),.294)
    sh=fruit.node_tree.nodes["Principled BSDF"]
    sh.inputs["Coat Weight"].default_value=.22
    sh.inputs["Subsurface Weight"].default_value=.085
    sh.inputs["Subsurface Radius"].default_value=(1.,.30,.16)
    sh.inputs["Subsurface Scale"].default_value=.0028
    nt=fruit.node_tree
    tex=nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value=5.3
    tex.inputs["Detail"].default_value=2.4
    red=nt.nodes.new("ShaderNodeValToRGB")
    red.color_ramp.elements[0].position=.19
    red.color_ramp.elements[0].color=(.111,.005,.018,1)
    red.color_ramp.elements[1].position=.84
    red.color_ramp.elements[1].color=(.227,.017,.027,1)
    nt.links.new(tex.outputs["Fac"],red.inputs["Fac"])
    nt.links.new(red.outputs["Color"],sh.inputs["Base Color"])
    seq=[[(CX,0,cz-10.95)]]
    for j in range(1,48):
        a=-math.pi*.5+math.pi*j/48
        R=11.20*math.cos(a)
        ring=[]
        for i in range(96):
            t=math.tau*i/96
            w=R*(1+.014*math.cos(2*t+.4)*math.cos(a)+.009*math.sin(3*t+.67))
            z=cz+10.99*math.sin(a)-(3.42*max(0.,math.sin(a))**15)
            ring.append((CX+w*math.cos(t),w*math.sin(t),z))
        seq.append(ring)
    seq.append([(CX,0,cz+7.57)])
    M=Mesh();M.add(seq)
    M.put("Temporary ripe cherry witness",fruit)
    stone=plain("Temporary warm red walnut color fruit pit",(.209,.066,.026),.626)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,
        location=(.001*(CX+1.2),-.0106,.0136))
    p=bpy.context.object
    p.name="Temporary expelled cherry pit witness"
    p.scale=(.0045,.0032,.00282)
    p.rotation_euler[2]=.39
    p.data.materials.append(stone)
    for f in p.data.polygons:
        f.use_smooth=True

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h126-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H126 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,q=audit(out,mode,record=False)
    if view=="detail":
        part(scene,"Drawer").location.y=-.0075
        witnesses(q["actual_fit"]["proof"])

    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00007))
    bpy.context.object.data.materials.append(plain("Temporary warm ochre-grey studio paper",(.117,.107,.088),.84))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.181,-.196,.244),24,.252,.163,(1,.935,.832)),
        ((.121,.126,.221),19,.209,.119,(.913,.956,1)),
        ((.034,-.160,.129),5.1,.109,.087,(1,.952,.886))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0,0,.069))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((-.002,0,.061),(-.176,-.275,.129),.218),
        "detail": ((-.009,0,.046),(-.136,-.211,.086),.121),
    }
    focus,delta,scale=shot_specs[view]
    aim,pos=Vector(focus),Vector(delta)
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.002
    camera.rotation_euler=(aim-camera.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.03
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h126-render-",dir=out) as tmpdir:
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
    print("H126 PNG SAVED",dest,flush=True)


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

# END H126 RECIPE
