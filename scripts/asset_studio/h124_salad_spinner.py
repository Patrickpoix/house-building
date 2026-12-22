"""H124 - "Sage Turn": manual crank centrifugal salad spinner.
Original translucent reservoir, oat stepped cap, one-piece molded rosette
basket with 108 real open slot cavities, a central thrust seat, removable
three-spoke rotor, square direct-drive engagement and offset handle.
This is a complete rotary drying appliance, not the static A188/A352
rinsing strainers. Food, branding and studio props are excluded.
Only use/size photo references:
https://www.roesle.com/en/salad-spinner-with-glass-lid-oe-24-cm-95-in/
https://www.oxo.com/oxo-good-grips-glass-salad-spinner.html
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail|drive.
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
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

ASSET="H124"
N=288
COLS=36
BANDS=((22.,48.),(55.,81.),(88.,118.))
ZZ=[18.3,20.5,22.,23.68,25.71,30.,35.,40.,45.87,47.,48.,51.5,55.,56.68,
    58.85,65.,71.,76.,78.74,79.90,81.,84.4,88.,89.65,91.94,97.,103.,110.,115.80,116.9,118.,
    121.,126.,130.,133.]
BOWL=[
 (0,4),(70,4),(74.5,3.9),(80.5,3.7),(83.9,3.24),(86.2,2.75),(89.7,2.70),
 (93.4,3.04),(97.5,4.83),(100.6,7.57),(103.7,12.72),(107.4,22),
 (111.2,34),(115.1,48),(118.9,65),(121.3,80),(123.5,96),(125.0,110),
 (126.8,125),(127.8,132.5),(129.0,136.1),(130.2,138.6),(130.4,139.7),
 (130.17,140.2),(129.4,140.52),(120.41,140.52),(119.8,140.23),
 (119.47,139.63),(119.65,138.0),(120.5,134.0),(120.33,128.3),
 (118.84,111),(117.12,95),(114.43,77),(111.31,61),(108.07,45),(104.00,31),
 (99.73,21),(95.13,15.72),(90.21,13.30),(82.88,12.50),(75.2,12.4),(0,12.4)]
SOLE=[(80.2,.54),(80.7,.26),(81.75,0),(91.60,0),(93.08,.19),(93.84,.67),
      (94.12,1.31),(94,2.55),(93.40,3.04),(89.70,2.70),(86.20,2.75),
      (83.90,3.24),(80.50,3.70),(80.17,3.50),(80.05,2.45)]
LID=[
 (8.97,138.02),(16.2,138.02),(21.41,138.89),(70.0,139.1),(108.13,139.06),
 (113.62,138.93),(116.92,138.90),(118.24,139.05),(118.7,139.30),
 (119.30,140.52),(127.84,140.52),(129.69,140.58),(131.07,141.24),
 (131.89,142.47),(132.00,146.27),(131.51,148.02),(130.01,149.39),
 (126.12,150.66),(121.58,151.85),(112.71,152.6),(103.03,152.8),(92.14,153.20),
 (85.12,154.02),(82.64,154.51),(80.85,154.46),(64.71,154.04),(35,153.92),
 (21.17,153.89),(17.0,153.79),(12.81,153.30),(9.30,152.86),
 (8.80,152.20),(8.72,151.50),(8.72,139.0),(8.79,138.39)]
SEAT=[(0,12.4),(11.65,12.4),(12.39,12.54),(12.84,13.11),(13.02,14.63),
      (12.72,15.55),(11.8,16.1),(6.15,16.1),(5.6,16.39),(5.30,16.92),
      (5.30,20.04),(5.10,20.53),(4.56,20.77),(0,20.80)]

def check(ok,m):
    if not ok:
        raise RuntimeError(m)

def write_new(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(data)

def plain(name,rgb,rough):
    m=bpy.data.materials.new(name);m.use_nodes=True
    sh=m.node_tree.nodes["Principled BSDF"]
    sh.inputs["Base Color"].default_value=(*rgb,1)
    sh.inputs["Roughness"].default_value=rough
    return m

def optical():
    m=plain("H124 faint leaf tinted reservoir",(.993,.993,.994),.032)
    tree=m.node_tree
    bs=tree.nodes["Principled BSDF"]
    bs.inputs["IOR"].default_value=1.491
    bs.inputs["Transmission Weight"].default_value=1.
    A=tree.nodes.new("ShaderNodeVolumeAbsorption")
    A.inputs["Color"].default_value=(.866,.945,.882,1)
    A.inputs["Density"].default_value=1/.187
    tree.links.new(A.outputs[0],tree.nodes["Material Output"].inputs["Volume"])
    key="glTF Material Output"
    G=bpy.data.node_groups.get(key)
    if not G:
        G=bpy.data.node_groups.new(key,"ShaderNodeTree")
        G.interface.new_socket(name="Occlusion",in_out="INPUT",socket_type="NodeSocketFloat")
        G.interface.new_socket(name="Thickness",in_out="INPUT",socket_type="NodeSocketFloat")
    E=tree.nodes.new("ShaderNodeGroup");E.node_tree=G
    E.inputs["Thickness"].default_value=.0052
    return m

def pbr(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    p=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=p[None,:],p[:,None]
    t=math.tau
    f=.48*np.sin(t*(2*x+3*y))+.28*np.cos(t*(5*x-8*y))+.20*np.cos(t*(7*x+4*y))
    sand=.4*np.sin(t*(x*97+y*178))+.33*np.cos(t*(x*141-y*221))+.24*np.cos(t*(x*213+y*155))
    slit=(.5+.5*np.cos(t*(231*x-173*y)))**15
    def mk(name,c,rough,width):
        vals=np.array(c,dtype=np.float32)*(1+(.075*f+.058*sand-.049*slit)[...,None])
        return material(out,name,vals,rough+.037*f+.032*sand,.024*(.34*sand-.16*slit+.13*f),width)
    oat=mk("H124 oat lid polymer",(.574,.444,.316),.514,271.)
    leaf=mk("H124 fresh sage spinner basket",(.264,.406,.307),.469,235.)
    brick=mk("H124 toasted rust crank grip",(.422,.173,.130),.579,125.)
    foot=plain("H124 dark cocoa soft base and hub",(.079,.062,.051),.64)
    return oat,leaf,brick,foot,optical()

def row(r,z,n=N):
    if r==0:return [(0,0,z)]
    return [(r*math.cos(t),r*math.sin(t),z) for t in (i*math.tau/n for i in range(n))]

def drum(P,n=N):
    return [row(r,z,n) for r,z in P]

class Mesh:
    def __init__(self):
        self.v=[];self.f=[];self.flat=set()
    def loop(self,p):
        i=len(self.v)
        self.v.extend(p)
        return list(range(i,len(self.v)))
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
        loop=[self.loop(row) for row in R]
        for i,j in zip(loop,loop[1:]):self.join(i,j)
        if close:self.join(loop[-1],loop[0])
        else:
            for p in (loop[0][::-1],loop[-1]):
                if len(p)>1:
                    self.flat.add(len(self.f));self.f.append(tuple(p))
    def put(self,role,mat):
        name="H124 "+role
        me=bpy.data.meshes.new(name)
        V=[tuple(q*.001 for q in p) for p in self.v]
        me.from_pydata(V,[],self.f)
        check(not me.validate(),role+" mesh topology")
        me.update()
        me.materials.append(mat)
        uv=me.uv_layers.new(name="Molded-parts plate and rounded seam chart")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for j in p.loop_indices:
                x,y,z=V[me.loops[j].vertex_index]
                uv.data[j].uv=(.50+x/.283+.35*z/.31,.50+y/.283+.27*z/.31)
        b=bmesh.new()
        try:
            b.from_mesh(me)
            bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
            b.to_mesh(me)
        finally:
            b.free()
        ob=bpy.data.objects.new(name,me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

def put(role,rows,mat,closed=False):
    v=Mesh();v.add(rows,closed)
    return v.put(role,mat)

def basket_outer(z):
    return 83.75+.2015*(z-18.3)+.000315*(z-18.3)**2

def wall(z,ri):
    r=basket_outer(z)-(2.72 if ri else 0.)
    R=[]
    for i in range(N):
        phase=i%8
        I=0.;dz=0.
        for a,b in BANDS:
            if abs(z-a)<.0001 or abs(z-b)<.0001:
                I={2:.39,3:.073,5:-.073,6:-.39}.get(phase,0.)
                if phase in (2,6):dz=.60 if abs(z-a)<.0001 else -.60
            elif min(abs(z-a-1.68),abs(z-b+1.1),abs(z-b+1.10))<.03:
                I={2:.14,3:.02,5:-.02,6:-.14}.get(phase,0.)
        t=(i+I)*math.tau/N
        R.append((r*math.cos(t),r*math.sin(t),z+dz))
    return R

def in_vent(a,b):
    return [(j,k) for j,k in BANDS if j<=min(a,b)+.001 and max(a,b)<=k+.001]

def basket(leaf):
    S=Mesh()
    outer_foot=[(0,21.32),(4.99,21.32),(5.47,21.08),(5.56,20.69),(5.56,16.8),
                (5.99,16.1),(11.94,16.1),(14.66,16.45),(26.5,16.26),(59.44,16.4),
                (72.64,16.49),(77.25,16.83),(80.51,17.35)]
    inner_foot=[(78.6,23.39),(76.40,22.05),(72.7,21.92),(51.38,22.14),(26.48,22.23),
                (12.21,24.60),(6.97,25.36),(0,25.41)]
    outer={z:S.loop(wall(z,False)) for z in ZZ}
    inner={z:S.loop(wall(z,True)) for z in ZZ}
    previous=None
    for r,z in outer_foot:
        loop=S.loop(row(r,z))
        if previous is not None:S.join(previous,loop)
        previous=loop
    S.join(previous,outer[ZZ[0]])
    holes={i for i in range(N) if 2<=i%8<6}
    for a,b in zip(ZZ,ZZ[1:]):
        has=in_vent(a,b)
        S.join(outer[a],outer[b],omit=holes if has else ())
        S.join(inner[b],inner[a],omit=holes if has else ())
    shell=[(basket_outer(134.2),134.2),(111.9,135.60),(113.25,136.42),
           (113.48,137.04),(112.96,137.61),(111.68,137.89),
           (109.93,137.96),(108.83,137.58),(108.40,136.81),(108.38,135.62)]
    previous=outer[ZZ[-1]]
    for r,z in shell:
        loop=S.loop(row(r,z));S.join(previous,loop);previous=loop
    S.join(previous,inner[ZZ[-1]])
    previous=inner[ZZ[0]]
    for r,z in inner_foot:
        loop=S.loop(row(r,z));S.join(previous,loop);previous=loop
    # Both skins use the same chamfered angular/height boundary indices.
    # Bridge only the four edges of each window, never a fill face.
    for z0,z1 in BANDS:
        heights=[z for z in ZZ if z0<=z<=z1]
        for j in range(COLS):
            a,b=j*8+2,j*8+6
            rim=[(z0,k) for k in range(a,b+1)]+[(h,b) for h in heights[1:]]+[
                 (z1,k) for k in range(b-1,a-1,-1)]+[(h,a) for h in heights[-2:0:-1]]
            for (q,i),(r,k) in zip(rim,rim[1:]+rim[:1]):
                S.f.append((outer[q][i],outer[r][k],inner[r][k],inner[q][i]))
    # Interior lattice sites inside each aperture are not geometry.
    keep=sorted({i for f in S.f for i in f})
    remap={g:i for i,g in enumerate(keep)}
    S.v=[S.v[g] for g in keep]
    S.f=[tuple(remap[g] for g in f) for f in S.f]
    return S.put("Basket | continuous 108-slot spinning insert",leaf)

def round_rect(a,b,r,n=8):
    P=[]
    for i,(x,y) in enumerate(((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r))):
        for j in range(n):
            t=(i+j/(n-1))*math.pi/2
            P.append((x+r*math.cos(t),y+r*math.sin(t)))
    return P

def square_ring(s,z):
    return [(s*math.cos(t)/max(abs(math.cos(t)),abs(math.sin(t))),
             s*math.sin(t)/max(abs(math.cos(t)),abs(math.sin(t))),z)
            for t in (i*math.tau/96 for i in range(96))]

def spider(m):
    q=Mesh()
    R=[square_ring(a,z) for a,z in ((5.73,132.5),(5.52,132.83),
                     (5.52,137.15),(5.63,137.70))]
    R+=[row(r,z,96) for r,z in ((13.08,137.70),(14.30,137.32),
                                (14.39,133.02),(13.70,132.5))]
    q.add(R,True)
    for j in range(3):
        a=math.tau*j/3
        u,w=math.cos(a),math.sin(a)
        P=[]
        for X,Y,Z,R,PZ in ((12.58,1.5,135.25,6,2.28),(16.5,2.4,135.33,7.4,2.33),
               (31.6,4.8,135.37,8.4,2.40),(56.0,5.2,135.4,8.9,2.54),
               (84.11,4.2,135.56,9.5,2.04),(104.3,3.7,137.20,9.0,1.46),
               (107.4,3.54,138.39,8.42,.394),(110.6,3.4,138.34,8.2,.38)):
            P.append([(X*u-(y+Y)*w,X*w+(y+Y)*u,Z+z) for y,z in round_rect(R,PZ,min(1.32,.66*PZ))])
        q.add(P)
    return q.put("Spider | removable rotor spider",m)

def spindle(mat):
    P=[[(0,0,132.64)]]+[square_ring(a,z) for a,z in ((5.13,132.64),(5.30,133.11),(5.30,138.12))]
    P += [row(r,z,96) for r,z in ((8.37,138.40),(8.49,138.71),(8.49,153.67),
                                  (8.44,153.92),(8.41,154.13),(0,154.13))]
    return put("Shaft | keyed direct rotor drive",P,mat)

def crank(mat):
    S=Mesh()
    S.add([row(r,z+1.44,96) for r,z in ((0,152.69),(10.2,152.69),(11.1,153.03),(11.40,154),
                                        (11.40,158.67),(10.21,159.82),(0,159.82))])
    T=[]
    for z,f in ((154.17,.94),(154.67,.98),(155.43,1),(158.70,1),(160.24,.97),(160.70,.93)):
        T.append([(24+x*f,2.4+y*f,z+1.44) for x,y in round_rect(29.92,8.16,6.53)])
    S.add(T)
    return S.put("Crank | hand-driven horizontal paddle",mat)

def pinch(mat):
    P=drum([(0,160.70),(6.25,160.70),(7.74,161.22),(8.36,162.0),(8.73,163.91),
            (9.21,167.54),(9.47,171.37),(9.65,177.5),(9.56,183.83),(9.31,185.5),
            (8.13,186.48),(6.58,187.03),(0,187.25)],96)
    return put("Knob | toasted rust hand roll",[[(x+47.8,y+2.4,z+1.44) for x,y,z in l] for l in P],mat)

def path(root,rev):
    check(re.fullmatch(r"r[0-9]{2,}",rev),"Expected revision rNN")
    check((root/"DOT_TASK.md").is_file() and (root/"assets"/"README.md").is_file(),
          "Use original Blender project, not text-only copy")
    return root/"assets"/"Studio"/ASSET/rev

def build(root,out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    out.parent.mkdir(parents=True,exist_ok=True)
    flag=out.parent/".gitignore"
    if not flag.exists():
        write_new(flag,"*\n")
    check(flag.read_text(encoding="utf8").strip()=="*","Local-only ignore contract")
    out.mkdir(exist_ok=False)
    oat,leaf,brick,foot,clear=pbr(root,out)
    put("Bowl | transparent catch reservoir",drum(BOWL),clear)
    put("Sole | grippy annular bottom",drum(SOLE),foot,True)
    put("Seat | central fixed spindle",drum(SEAT),foot)
    V=basket(leaf)
    V["Open slot count"]=COLS*len(BANDS)
    top=put("Lid | oat closed bearing surround",drum(LID),oat,True)
    x=spider(leaf)
    d=spindle(foot)
    p=crank(brick)
    k=pinch(brick)
    p.parent=d
    k.parent=p
    bpy.context.view_layer.update()
    p["Use"]="Hand crank about central +Z; crank and shaft rotate in sync at 1:1."
    d["Use"]="Square drive mates with the removable rotor spider."
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
          relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
          export_extras=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H124 built; audit geometry and actual rotor fits in both formats",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==9 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Nine packed 2K solid-finish surfaces")
        m=next(m for m in bpy.data.materials if "leaf tinted reservoir" in m.name)
        check(m.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value>.99 and
              any(n.type=="VOLUME_ABSORPTION" for n in m.node_tree.nodes),"Native optical catch bowl")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==9 and len(doc["materials"])==5 and
              all("mesh" in o and o["name"].startswith("H124 ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded finishes")
        m=next(m for m in doc["materials"] if "leaf tinted reservoir" in m["name"])
        ext=m.get("extensions",{})
        check({"KHR_materials_transmission","KHR_materials_ior","KHR_materials_volume"}<=set(ext) and
              ext["KHR_materials_transmission"]["transmissionFactor"]>.99 and
              .0050<ext["KHR_materials_volume"]["thicknessFactor"]<.0054,"Actual optical GLB medium")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected clean product verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==9 and all(ob.type=="MESH" for ob in sc.objects),
          "Only nine intended salad-spinner parts")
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

def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

def radial_clear(tree,r,z,t,extent):
    u,w=math.cos(t),math.sin(t)
    _,_,_,d=tree.ray_cast(Vector((r*u*.001,r*w*.001,z*.001)),Vector((u,w,0)),extent*.001)
    return d is None

def spin_tree(ob,degrees):
    M=Matrix.Rotation(math.radians(degrees),4,"Z")@ob.matrix_world
    return BVHTree.FromPolygons([M@v.co for v in ob.data.vertices],
                                 [tuple(f.vertices) for f in ob.data.polygons],all_triangles=False)

def fit(sc):
    roles=("Bowl","Sole","Seat","Basket","Lid","Spider","Shaft","Crank","Knob")
    parts={k:part(sc,k) for k in roles}
    G={k:surface(ob) for k,ob in parts.items()}
    v={k:v[1] for k,v in G.items()}
    bowl,foot,seat,basket,lid,spider,shaft,crank,knob=[G[k][0] for k in roles]
    dims=[max(s["hi_mm"][i] for s in v.values())-min(s["lo_mm"][i] for s in v.values()) for i in range(3)]
    check(all(abs(x-y)<.02 for x,y in zip(dims,(264.,264.,188.69))),f"Spinner assembly envelope {dims}")
    check(all(v["bodies"]==(4 if k=="Spider" else 2 if k=="Crank" else 1) for k,v in v.items()),
          "Intended closed spun and molded parts")
    check(v["Basket"]["euler"]==2-2*COLS*len(BANDS),
          "One continuous watertight basket surface with 108 topologically real windows")
    A=[i*math.tau/72 for i in range(72)]
    footprint=[-3+hit(foot,*polar(86.4,t),-3,(0,0,1)) for t in A]
    seat_err=[]
    for t in A:
        q=polar(87.6,t)
        pad=6-hit(foot,*q,6,(0,0,-1))
        shell=1.7+hit(bowl,*q,1.7,(0,0,1))
        seat_err.append(shell-pad)
    check(max(map(abs,footprint))<.015 and max(map(abs,seat_err))<.018,"Grounded soft ring secured to catch bowl")
    stop=[141.2-hit(bowl,*polar(123.2,t),141.2,(0,0,-1)) for t in A]
    under=[138+hit(lid,*polar(123.2,t),138,(0,0,1)) for t in A]
    check(max(abs(x-y) for x,y in zip(stop,under))<.015,"Physical lid flange seating")
    gaps=[]
    for t in A:
        u,w=polar(1,t)
        g=hit(basket,0,0,18.7,(u,w,0))-hit(seat,0,0,18.7,(u,w,0))
        gaps.append(g)
    support_top=17.-hit(seat,9.,0,17.,(0,0,-1))
    carrier_bottom=15.2+hit(basket,9.,0,15.2,(0,0,1))
    check(max(abs(support_top-carrier_bottom),abs(support_top-16.1))<.017 and
          .240<min(gaps)<.280 and max(gaps)<.282,"Rotor supported by actual clear vertical pivot")
    square_gap=[]
    for t in A:
        u,w=polar(1,t)
        a=hit(spider,0,0,136.0,(u,w,0))
        b=hit(shaft,0,0,136.0,(u,w,0))
        square_gap.append(a-b)
    check(.202<min(square_gap)<.241 and max(square_gap)<.34,"Keyed removable spinner axle engages, but does not weld")
    crown=[]
    for t in A:
        u,w=polar(1,t)
        crown.append(hit(lid,0,0,146,(u,w,0))-hit(shaft,0,0,146,(u,w,0)))
    check(min(crown)>.21 and max(crown)<.24 and parts["Crank"].parent==parts["Shaft"] and parts["Knob"].parent==parts["Crank"],
          "Independent crank and centered running bore; motion hierarchy survives the export")
    pass_cnt=wall_cnt=0
    spin_gap=[]
    for i in range(COLS):
        t=(i+.5)*math.tau/COLS
        for a,b in BANDS:
            for z in (a+3.0,.5*(a+b),b-3.0):
                r=basket_outer(z)-4.6
                check(radial_clear(basket,r,z,t,8.5),f"Blocked spinner window {i}/{a}/{z}")
                check(not radial_clear(basket,r,z,i*math.tau/COLS,8.5),"Rib separating vents must be actual shell material")
                pass_cnt+=1;wall_cnt+=1
        for z in (41.5,64.0,93.,119.,133.):
            u,w=polar(1,i*math.tau/COLS)
            r=hit(basket,0,0,z,(u,w,0))
            out=.035+r+hit(basket,(r+.035)*u,(r+.035)*w,z,(u,w,0))
            stat=hit(bowl,0,0,z,(u,w,0))
            spin_gap.append(stat-out)
    check(min(spin_gap)>6.1 and max(spin_gap)<23.,
          f"Actual basket can spin clear of reservoir sidewall: {min(spin_gap),max(spin_gap)}")
    capacity=0.
    for z in range(24,137,4):
        ring=[]
        for i in range(COLS):
            # Real ribs, not apertures, sample the basket bore radius.
            t=i*math.tau/COLS
            ring.append(hit(basket,0,0,z,(*polar(1,t),0)))
        capacity+=.5*math.sin(math.tau/COLS)*sum(a*b for a,b in zip(ring,ring[1:]+ring[:1]))*4.e-6
    check(2.85<capacity<3.8,f"Approximate actual dry-basket capacity {capacity:.3f} L")
    poses=(0,27,59,91,123,156,207,270,321)
    for angle in poses:
        for role in ("Basket","Spider"):
            q=spin_tree(parts[role],angle)
            check(not q.overlap(bowl) and not q.overlap(lid),f"{role} strikes a stationary outer part at {angle} degrees")
    return dict(size_mm=[round(q,3) for q in dims],meshes=v,actual_vent_open_rays=pass_cnt,solid_rib_control_rays=wall_cnt,
                real_open_slots=COLS*len(BANDS),basket_euler=v["Basket"]["euler"],approx_basket_capacity_L=round(capacity,3),
                peripheral_spin_clearance_range_mm=[round(min(spin_gap),4),round(max(spin_gap),4)],
                base_running_clearance_mm=[round(min(gaps),4),round(max(gaps),4)],
                square_coupling_radial_clearance_mm=[round(min(square_gap),4),round(max(square_gap),4)],
                lid_drive_running_bore_mm=[round(min(crown),4),round(max(crown),4)],
                discrete_assembly_rotation_sample_positions_degrees=poses,
                limitations="Geometry, aperture and rigid sampled rotation checks; not imbalance, fluid evacuation, food contact or real RPM testing.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h124-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H124 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view=="detail":
        for k in ("Lid","Shaft"):
            ob=part(scene,k)
            ob.location=(.216,.060,.071)
            ob.rotation_euler.x=math.radians(-17)
        part(scene,"Basket").location.z+=.034
        part(scene,"Spider").location.z+=.035
    if view=="drive":
        for k in ("Lid","Shaft"):
            ob=part(scene,k)
            ob.location=(.070,.093,.113)
            ob.rotation_euler.x=math.radians(-13)
        part(scene,"Spider").location.z+=.063
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.000075))
    bpy.context.object.data.materials.append(plain("Temporary warm pebble sandstone",(.162,.126,.104),.86))
    world=bpy.data.worlds.new("Temporary diffuse kitchen studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.505,.531,.523,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.24
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.35,-.33,.53),87,.49,.33,(1,.949,.872)),
        ((.37,.41,.45),79,.41,.27,(.91,.965,1)),
        ((.29,-.31,.186),22,.27,.19,(1,.963,.931))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx; ob.data.size_y=sy; ob.data.color=tint
        ob.rotation_euler=(Vector((0,0,.12))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((0,0,.092),(-.294,-.478,.275),.353),
        "detail": ((.100,.017,.137),(-.318,-.585,.420),.571),
        "drive": ((.028,.019,.164),(.242,-.449,.372),.430),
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
    scene.cycles.max_bounces=12
    scene.cycles.transmission_bounces=8
    scene.render.resolution_x=size
    scene.render.resolution_y=round(size*.75)
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium Low Contrast"
    scene.view_settings.exposure=-1.12
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h124-render-",dir=out) as tmpdir:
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
    print("H124 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","drive"),nargs="?",default="hero")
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
