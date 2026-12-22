"""H130 - "Amber Pause": low-gravity rectangular tofu press with nested catcher.
A single physical category: tender-block follower, removable separate
weights, draining inner basket and closed translucent amber catch reservoir.
References for holding a rectangular tofu block above a separate liquid sump:
https://tofuture.com/en-jp/products/tofuture-tofu-press
https://tofubud.com/products/tofu-press
The original pressure mechanism here uses gravity and two loose annular weights,
not either reference's press design. No food, water, package or logo in exports.
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail|use.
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
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree

ASSET="H130"
ROLES=("Basin","Basket","Follower","Stem","Lower","Upper","Button")
LAYERS=(9,7)
SUB=8
CX=13.5
CY=14.
R_HOLE=1.61
Z_FLOOR=19.10
BLOCK=(124.,92.,31.)
K={"Basin":2,"Basket":2-2*9*7,"Follower":2,"Stem":2,"Lower":0,"Upper":0,"Button":2}
BASIN=[(0,0,0,0),(73.08,57.47,11.7,0),(75.11,59.27,12.5,.17),
       (76.60,60.96,13.3,.84),(77.15,61.59,13.76,1.62),(77.42,61.77,13.95,2.53),
       (77.61,61.91,14.10,4.43),(77.88,62.19,14.21,10.8),(78.12,62.35,14.32,19.23),
       (78.39,62.62,14.50,31.21),(78.75,62.91,14.72,43.99),(79.06,63.19,14.95,52.18),
       (79.22,63.38,15.04,54.16),(79.64,63.68,15.19,55.12),(80.30,64.11,15.55,55.67),
       (80.65,64.30,15.89,56.40),(80.54,64.24,15.81,57.30),(80.19,63.98,15.54,57.78),
       (79.59,63.49,15.18,58.00),(77.57,61.55,13.90,58.00),(77.14,61.23,13.67,57.73),
       (76.86,60.93,13.37,57.13),(76.73,60.80,13.22,55.95),(76.58,60.65,13.09,53.89),
       (76.30,60.19,12.85,43.97),(75.94,59.91,12.66,30.42),(75.62,59.72,12.41,19.61),
       (75.40,59.54,12.30,11.31),(75.23,59.47,12.17,5.94),(74.89,59.15,11.94,4.09),
       (74.23,58.52,11.61,3.19),(73.24,57.46,11.51,2.95),(0,0,0,2.95)]
BASKET=[(72.05,55.67,12.06,16.68),(73.09,56.69,12.76,16.83),(73.84,57.57,13.29,17.27),
        (74.12,57.88,13.58,17.87),(74.29,58.02,13.77,18.74),(74.35,58.09,13.80,21.06),
        (74.44,58.16,13.86,30.06),(74.62,58.25,13.98,40.14),(74.80,58.39,14.08,50.25),
        (74.94,58.53,14.22,54.10),(75.13,58.71,14.40,55.91),(75.28,58.82,14.50,57.58),
        (75.70,59.11,14.63,58.00),(77.10,60.20,15.12,58.00),(79.13,62.43,15.98,58.00),
        (79.72,62.82,16.36,58.31),(79.89,62.96,16.45,58.98),(79.56,62.74,16.18,59.59),
        (78.99,62.38,15.94,59.91),(76.43,60.54,14.91,59.94),(74.80,59.10,14.36,60.03),
        (73.15,57.57,13.34,60.11),(72.36,56.84,12.75,59.76),(71.91,56.41,12.43,59.21),
        (71.70,56.23,12.32,58.37),(71.53,56.09,12.17,55.24),(71.42,56.01,12.08,50.07),
        (71.25,55.86,11.95,40.06),(71.04,55.64,11.81,29.87),(70.94,55.57,11.75,22.57),
        (70.86,55.30,11.63,20.78),(70.60,55.08,11.49,19.94),(70.04,54.60,11.17,19.37),
        (69.15,53.91,10.87,19.10)]
PLATE=[(0,0,0,19.10),(59.70,44.70,10.2,19.10),(62.77,47.28,11.38,19.10),
       (64.13,48.78,11.97,19.27),(64.98,49.44,12.23,19.75),(65.31,49.73,12.43,20.40),
       (65.34,49.80,12.45,21.43),(65.05,49.55,12.28,22.35),(64.50,49.02,12.01,22.94),
       (63.73,48.37,11.64,23.35),(60.18,45.38,10.4,23.36),(0,0,0,23.36)]
STEM=[(0,23.36),(11.7,23.36),(13.30,23.43),(14.99,23.81),(15.72,24.29),
      (15.90,24.98),(15.57,25.65),(14.79,26.19),(12.16,26.86),(10.18,27.69),
      (8.93,28.80),(8.41,30.48),(8.30,33.68),(8.30,53.65),(8.56,57.22),
      (9.63,59.12),(12.00,59.88),(14.04,60.28),(15.16,60.87),(15.39,61.41),
      (15.23,62.16),(14.83,62.60),(14.36,62.65),(8.08,62.65),(8.08,67.74),
      (8.08,73.68),(8.08,78.55),(0,78.55)]
LOW=[(8.51,62.65),(12.35,62.65),(29.21,62.65),(30.12,62.85),(30.84,63.23),
     (31.23,63.92),(31.27,64.48),(31.27,67.96),(31.16,68.37),(30.94,68.55),
     (30.80,68.72),(30.95,68.93),(31.12,69.11),(31.11,69.48),(30.88,70.06),
     (30.40,70.50),(29.46,70.70),(8.63,70.70),(8.46,70.51),(8.42,70.08),
     (8.42,63.02)]
HIGH=[(8.51,70.70),(12.35,70.70),(27.91,70.70),(28.91,70.8),(29.67,71.08),
      (29.97,71.66),(30.14,72.20),(30.14,75.38),(30.04,75.95),(29.59,76.53),
      (28.99,76.98),(28.10,77.16),(8.66,77.16),(8.45,76.96),(8.42,76.64),
      (8.42,71.12)]
KNOB=[(0,78.55),(7.65,78.55),(9.48,78.55),(11.11,78.70),(12.24,79.20),
      (12.82,79.91),(12.73,80.71),(12.54,82.0),(12.61,83.04),(13.23,84.04),
      (14.70,84.77),(16.45,85.23),(17.12,85.74),(17.45,86.55),(17.36,87.19),
      (16.97,88.04),(16.35,88.86),(15.40,89.56),(13.32,90.08),(10.10,90.51),
      (4.34,90.75),(0,90.79)]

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
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=u[None,:],u[:,None]
    t=math.tau
    c=.53*np.cos(t*(3.1*x+4.4*y))+.31*np.sin(t*(7.3*x-6.6*y))+.13*np.cos(t*(17*x+18*y))
    grit=.49*np.sin(t*(221*x+232*y))+.29*np.cos(t*(315*x-128*y))+.18*np.sin(t*(479*x+305*y))
    opaque=material(out,"H130 warm pine-teal matte inner molding",
                    np.array((.109,.187,.151),dtype=np.float32)*(1+(.095*c+.060*grit)[...,None]),
                    .458+.048*c+.039*grit,.015*(.36*grit+.18*c),161.)
    opaque.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.16
    bronze=plain("H130 warm muted pewter pressure weights",(.455,.381,.291),.353)
    bronze.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.76
    amber=plain("H130 lightly smoke-amber transparent catcher",(.576,.344,.174),.108)
    sh=amber.node_tree.nodes["Principled BSDF"]
    sh.inputs["Transmission Weight"].default_value=.78
    sh.inputs["IOR"].default_value=1.475
    sh.inputs["Coat Weight"].default_value=.22
    f=.45*np.sin(t*(1.3*x+19.8*y+.25*c))+.29*np.cos(t*(2.8*x+48.1*y))
    pores=(.5+.5*np.sin(t*(2.6*x+180*y+.39*f)))**16
    wood=material(out,"H130 orange-brown oiled acacia cap",np.array((.301,.123,.048),dtype=np.float32)*
                  (1+(.143*f+.070*c+.041*grit-.144*pores)[...,None]),
                  .485+.048*f+.046*pores,.014*(.39*f+.27*grit-.31*pores),52.)
    wood.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.15
    return amber,opaque,bronze,wood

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
        uv=me.uv_layers.new(name="Rounded rectangle, molded and fitted component UVs")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for i in p.loop_indices:
                q=V[me.loops[i].vertex_index]
                x,y,z=q
                if role.startswith("Button"):
                    uv.data[i].uv=(.5+x/.056,.5+y/.056)
                else:
                    uv.data[i].uv=(.5+x/.172,.5+(y+.28*z)/.154)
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

def oblong(role,profile,m,center=(0.,0.)):
    ox,oy=center
    seq=[]
    for a,b,r,z in profile:
        if a==0.: seq.append([(ox,oy,z)]);continue
        P=[]
        for i in range(232):
            t=i*math.tau/232
            x,y=outline(a,b,r,math.cos(t),math.sin(t))
            P.append((ox+x,oy+y,z))
        seq.append(P)
    S=Mesh(); S.add(seq)
    return S.put(role,m)

def cellbox(x0,y0,L,H,n):
    return [(x0+i,y0) for i in range(0,L,n)]+[(x0+L,y0+j) for j in range(0,H,n)]+[
           (x0+i,y0+H) for i in range(L,0,-n)]+[(x0,y0+j) for j in range(H,0,-n)]

def cellxy(i,j):
    n,m=LAYERS
    return ((i/SUB-n*.5)*CX,(j/SUB-m*.5)*CY)

def basket(m):
    M=Mesh()
    nx,ny=LAYERS
    border=cellbox(0,0,nx*SUB,ny*SUB,1)
    directions=[]
    for i,j in border:
        x,y=cellxy(i,j)
        L=math.hypot(x,y)
        directions.append((x/L,y/L))
    loops=[]
    for a,b,r,z in BASKET:
        P=[]
        for dx,dy in directions:
            x,y=outline(a,b,r,dx,dy)
            extend=5.1*max(0.,min(1.,(a-75.7)/4.13))*abs(dx)**27
            x+=math.copysign(extend,x)
            P.append((x,y,z))
        loops.append(M.loop(P))
    for a,b in zip(loops,loops[1:]):
        M.join(a,b)
    maps=[]
    hs=[]
    for high,z in enumerate((BASKET[0][-1],BASKET[-1][-1])):
        coords={}
        H={}
        for j in range(ny):
            for i in range(nx):
                corners=cellbox(i*SUB,j*SUB,SUB,SUB,1)
                P=[]
                Q=[]
                cx,cy=cellxy(i*SUB+SUB*.5,j*SUB+SUB*.5)
                for a,b in corners:
                    x,y=cellxy(a,b)
                    if (a,b) not in coords:
                        coords[a,b]=M.loop([(x,y,z)])[0]
                    P.append(coords[a,b])
                    dx,dy=x-cx,y-cy
                    L=math.hypot(dx,dy)
                    Q.append((cx+R_HOLE*dx/L,cy+R_HOLE*dy/L,z))
                orbit=M.loop(Q)
                H[i,j]=orbit
                M.join(P,orbit) if high else M.join(orbit,P)
        maps.append([coords[i,j] for i,j in border])
        hs.append(H)
    M.join(maps[0],loops[0])
    M.join(loops[-1],maps[1])
    for ij in hs[0]:
        M.join(hs[1][ij],hs[0][ij])
    role="Basket | removable board with 63 true drain holes"
    return M.put(role,m)

def annulus(role,profile,m,closed=False,button=False):
    seq=[]
    for r,z in profile:
        if r==0.:
            seq.append([(0.,0.,z)])
        else:
            R=[]
            for j in range(180):
                t=j*math.tau/180
                f=1.+(.037*math.cos(3*t+.14)+.013*math.sin(6*t))*max(0.,min(1.,(r-9.9)/4.2)) if button else 1.
                x,y=polar(f*r,t)
                R.append((x,y,z))
            seq.append(R)
    M=Mesh(); M.add(seq,closed)
    return M.put(role,m)

def product(root,out):
    amber,green,metal,wood=pbr(root,out)
    oblong("Basin | closed transparent amber liquid catcher",BASIN,amber)
    basket(green)
    oblong("Follower | broad low-pressure rectangle",PLATE,green)
    annulus("Stem | press column and weight ledge",STEM,metal)
    annulus("Lower | first removable weighted ring",LOW,metal,closed=True)
    annulus("Upper | second removable weighted ring",HIGH,metal,closed=True)
    annulus("Button | oiled acacia lift knob",KNOB,wood,button=True)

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
    print("H130 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K moulding and timber maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==4 and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if any(k in m["name"] for k in ("pine-teal matte","acacia cap"))]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked moulding and wood PBR")
        amber=next(m for m in doc["materials"] if "transparent catcher" in m["name"])
        check(amber.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0)>.70,
              "Catch reservoir retains actual optical transmission in GLB")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only seven intended product meshes")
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
    lo=[min(p["lo_mm"][i] for p in V.values()) for i in range(3)]
    hi=[max(p["hi_mm"][i] for p in V.values()) for i in range(3)]
    dims=[hi[i]-lo[i] for i in range(3)]
    check(169.3<dims[0]<170.45 and 128.51<dims[1]<128.68 and 90.73<dims[2]<90.84,
          f"Rectangular tofu press dimensions {dims}")
    check(abs(lo[2])<.016 and all(V[k]["euler"]==K[k] and V[k]["bodies"]==1 for k in ROLES),
          "One closed body per part, 63 true drainage perforations and two separately removable weight rings")
    ground=[]
    for x in (-58.,-33.,-8.3,22.6,51.4):
        for y in (-36.3,-15.4,0.,24.06,39.2):
            ground.append(-.61+hit(T["Basin"],x,y,-.61,(0,0,1)))
    check(max(map(abs,ground))<.020,"Closed catcher really sits flat on the countertop")
    open_rays=0
    closed_rays=0
    floor=[]
    for j in range(LAYERS[1]):
        for i in range(LAYERS[0]):
            x,y=cellxy(i*SUB+SUB*.5,j*SUB+SUB*.5)
            for u,v in ((0.,0.),(-.99,.42),(.99,.43),(-.42,-1.05),(.42,-1.04),
                        (-1.38,0.),(1.38,0.),(0.,1.38),(0.,-1.38)):
                q=(x+u,y+v,15.40)
                check(clear(T["Basket"],q,(0,0,1),5.),"Each of the 63 actual drainage exits remains open")
                open_rays+=1
            for u,v in ((2.76,0.),(0,2.76),(-3.3,-2.35)):
                q=(x+u,y+v)
                up=15.4+hit(T["Basket"],*q,15.4,(0,0,1))
                down=20.4-hit(T["Basket"],*q,20.4,(0,0,-1))
                floor.append(down-up)
                closed_rays+=1
    check(all(2.401<q<2.441 for q in floor),"Solid basket floor remains continuous outside the bored apertures")
    sump_lift=V["Basket"]["lo_mm"][2]-3.02
    actual_capacity=0.0
    nz,ny=7,24
    for j in range(nz):
        z=2.96+(j+.5)*(16.35-2.96)/nz
        A=hit(T["Basin"],0.,0.,z,(0,1,0))
        B=hit(T["Basin"],0.,0.,z,(0,-1,0))
        yr=A+B
        for i in range(ny):
            y=-B+(i+.5)*yr/ny
            xspan=hit(T["Basin"],0.,y,z,(1,0,0))+hit(T["Basin"],0.,y,z,(-1,0,0))
            actual_capacity+=xspan*(yr/ny)*((16.35-2.96)/nz)*.001
    check(219<actual_capacity<253 and 13.62<sump_lift<13.71,
          "Independent lower water reservoir is open below the elevated strainer")
    relief=[]
    basket_seats=[]
    for t in ((j+.31)*math.tau/64 for j in range(64)):
        u,v=polar(1.,t)
        for z in (23.,32.5,42.8,52.85):
            io=hit(T["Basket"],0,0,z,(u,v,0))
            oo=io+.025+hit(T["Basket"],(io+.025)*u,(io+.025)*v,z,(u,v,0))
            basin=hit(T["Basin"],0,0,z,(u,v,0))
            relief.append(basin-oo)
        x,y=outline(78.38,62.02,15.85,u,v)
        if abs(u)>.975 or abs(v)>.975:
            rim=58.12-hit(T["Basin"],x,y,58.12,(0,0,-1))
            flange=57.85+hit(T["Basket"],x,y,57.85,(0,0,1))
            basket_seats.append(flange-rim)
    check(1.19<min(relief) and max(relief)<3.30,
          f"Basket wall deliberately leaves collection gap {min(relief),max(relief)}")
    check(len(basket_seats)>=12 and max(map(abs,basket_seats))<.045,
          "The lift-out tray bears on the actual catcher rim")
    block=0
    follower_gap=[]
    plate_seats=[]
    for j in range(64):
        t=(j+.21)*math.tau/64
        u,v=polar(1.,t)
        x,y=outline(BLOCK[0]*.5,BLOCK[1]*.5,5.4,u,v)
        check(clear(T["Basket"],(x,y,19.20),(0,0,1),BLOCK[2]+1.2),"Nominal rectangular block enters freely")
        block+=1
        for z in (20.04,21.17,22.07):
            outer=hit(T["Follower"],0,0,z,(u,v,0))
            for dz in (0.,14.8,BLOCK[2]):
                basket_wall=hit(T["Basket"],0,0,z+dz,(u,v,0))
                follower_gap.append(basket_wall-outer)
    for x,y in ((-33.9,-21.0),(-20.1,21.0),(-6.8,-7.0),(6.8,7.0),(33.9,-7.0),(60,12.18)):
        f=18.96+hit(T["Follower"],x,y,18.96,(0,0,1))
        b=19.24-hit(T["Basket"],x,y,19.24,(0,0,-1))
        plate_seats.append(f-b)
    check(3.93<min(follower_gap) and max(follower_gap)<10.1 and max(map(abs,plate_seats))<.020,
          "Wide press plate moves through the open cavity and reaches the drain floor at rest")
    coax=[]
    shoulder=[]
    ringseat=[]
    buttonseat=[]
    for j in range(32):
        t=(j+.22)*math.tau/32
        u,v=polar(1.,t)
        for key,zs in (("Lower",(64.2,66.6,69.79)),("Upper",(72.4,74.5,76.3))):
            for z in zs:
                i=hit(T[key],0,0,z,(u,v,0))
                rod=hit(T["Stem"],0,0,z,(u,v,0))
                coax.append(i-rod)
        x,y=polar(12.66,t)
        a=62.89-hit(T["Stem"],x,y,62.89,(0,0,-1))
        b=62.40+hit(T["Lower"],x,y,62.40,(0,0,1))
        shoulder.append(b-a)
        x,y=polar(20.88,t)
        a=70.90-hit(T["Lower"],x,y,70.90,(0,0,-1))
        b=70.51+hit(T["Upper"],x,y,70.51,(0,0,1))
        ringseat.append(b-a)
        x,y=polar(7.30,t)
        a=78.80-hit(T["Stem"],x,y,78.80,(0,0,-1))
        b=78.31+hit(T["Button"],x,y,78.31,(0,0,1))
        buttonseat.append(b-a)
    check(.329<min(coax)<.35 and max(coax)<.40 and max(map(abs,shoulder+ringseat+buttonseat))<.025,
          "The loading rings are separately removable with genuine seats on the common guide")
    total_g=7.80*sum(V[k]["volume_cm3"] for k in ("Lower","Upper"))
    stress=(total_g*.001)*9.80665/(BLOCK[0]*BLOCK[1]*1.e-6)*.001
    check(260<total_g<347 and .21<stress<.31,"Weight geometry yields an appropriately gentle nominal load")
    return dict(dimensions_mm=[round(v,4) for v in dims],mesh_parts=V,
                proof=dict(drain_hole_count=63,open_drain_rays=open_rays,solid_floor_control_rays=closed_rays,
                           tested_drain_diameter_mm=2.76,catcher_capacity_below_tray_ml=round(actual_capacity,1),
                           strainer_floor_over_reservoir_floor_mm=round(sump_lift,3),
                           catcher_to_inner_tray_gap_mm=[round(min(relief),4),round(max(relief),4)],
                           nominal_tofu_block_mm=list(BLOCK),nominal_block_entry_rays=block,
                           follower_to_tray_min_clearance_mm=round(min(follower_gap),4),
                           weight_to_guide_radial_clearance_mm=[round(min(coax),4),round(max(coax),4)],
                           illustrative_metal_density_g_per_cm3=7.8,
                           illustrative_weights_mass_g=round(total_g,1),illustrative_weights_only_pressure_kpa=round(stress,4)),
                limitations="Structural and optical verification. Water capacity is geometric, pressure is calculated from assumed steel density over a nominal block, and not a physical or food-contact certification.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h130-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H130 QA",json.dumps(q),flush=True)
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


def separation(sc):
    part(sc,"Basin").location.x=-.047
    part(sc,"Basket").location=(-.047,0,.021)
    for k in ("Follower","Stem","Lower","Upper","Button"):
        part(sc,k).location=(.118,0,-.01909)

def tofu_material():
    M=plain("Temporary pore-soft tofu witness",(.611,.540,.407),.553)
    nt=M.node_tree
    sh=nt.nodes["Principled BSDF"]
    sh.inputs["Subsurface Weight"].default_value=.16
    sh.inputs["Subsurface Scale"].default_value=.0025
    sh.inputs["Subsurface Radius"].default_value=(1.,.74,.49)
    sh.inputs["Coat Weight"].default_value=.08
    fine=nt.nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value=46.
    fine.inputs["Detail"].default_value=3.
    bump=nt.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value=.00118
    bump.inputs["Strength"].default_value=.235
    nt.links.new(fine.outputs["Fac"],bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"],sh.inputs["Normal"])
    gross=nt.nodes.new("ShaderNodeTexNoise")
    gross.inputs["Scale"].default_value=5.1
    gross.inputs["Detail"].default_value=2.5
    c=nt.nodes.new("ShaderNodeValToRGB")
    c.color_ramp.elements[0].position=.14
    c.color_ramp.elements[0].color=(.521,.465,.358,1.)
    c.color_ramp.elements[1].position=.83
    c.color_ramp.elements[1].color=(.728,.641,.485,1.)
    nt.links.new(gross.outputs["Fac"],c.inputs["Fac"])
    nt.links.new(c.outputs["Color"],sh.inputs["Base Color"])
    return M

def use_pose(sc):
    # Real loaded height on the nominal slab, plus sample tofu on the stage.
    for k in ("Follower","Stem","Lower","Upper","Button"):
        part(sc,k).location.z=.001*BLOCK[2]
    f=tofu_material()
    profile=[(0.,0.,0.,19.10),(57.7,41.7,5.,19.10),(60.9,44.8,5.1,19.32),
             (62.,46.,5.4,20.79),(62.,46.,5.25,27.99),(61.98,45.94,5.62,43.64),
             (61.80,45.82,5.69,48.23),(60.88,44.97,5.33,49.67),(59.66,43.83,4.88,50.10),
             (0.,0.,0.,50.10)]
    oblong("Temporary 124 x 92 x 31 mm food block",profile,f)
    sample=[(0.,0.,0.,.026),(20.7,13.92,2.2,.026),(24.25,17.33,2.77,.34),
            (25.26,18.26,3.1,1.07),(25.24,18.15,3.2,15.82),(24.85,17.92,3.14,17.09),
            (23.93,17.16,2.81,17.72),(21.72,15.42,2.51,17.79),(0.,0.,0.,17.79)]
    oblong("Temporary cut tofu to illustrate use",sample,f,(64.,-87.))
    water=plain("Temporary clear amber-tinted drain water",(.612,.387,.151),.071)
    sh=water.node_tree.nodes["Principled BSDF"]
    sh.inputs["Transmission Weight"].default_value=.72
    sh.inputs["IOR"].default_value=1.333
    fill=[(0,0,0,3.31),(72.13,56.54,12.06,3.31),(73.3,57.93,12.48,3.83),
          (74.3,58.47,12.48,4.86),(74.39,58.50,12.58,8.95),(74.4,58.52,12.58,9.10),
          (73.97,58.21,12.56,8.92),(0,0,0,8.92)]
    oblong("Temporary water present below the lifted tray",fill,water)


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view=="use":
        use_pose(scene)
    elif view=="detail":
        separation(scene)

    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00007))
    bpy.context.object.data.materials.append(plain("Temporary warm ochre-grey studio paper",(.133,.111,.091),.83))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.136,-.225,.261),28,.291,.166,(1,.943,.859)),
        ((.132,.188,.241),24,.241,.128,(.901,.947,1)),
        ((.123,-.162,.128),7.5,.132,.097,(1,.946,.876))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.009,0,.052))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((0,0,.046),(.146,-.242,.165),.249),
        "detail": ((.024,0,.041),(.093,-.249,.173),.375),
        "use": ((.008,-.010,.054),(.147,-.237,.201),.292),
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
        orient=orient @ Quaternion((0,0,1),math.radians(3.2))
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
    scene.view_settings.exposure=-1.20
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h130-render-",dir=out) as tmpdir:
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
    print("H130 PNG SAVED",dest,flush=True)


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

# END H130 RECIPE

# END H130 RECIPE

# END H130 RECIPE
