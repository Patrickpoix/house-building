"""H172 | 'Sunday Loaf': countertop bread slicing guide.
Original white-oak stand, real aligned through slots in two smoked-oak
combs, matching crumb-drop gaps, baked-loaf stop and removable inset
copper catch drawer. A slicing knife is not included in the deliverable.
Baked bread/crumbs are temporary staging pieces, not additional assets.
https://www.bambusi.com/products/bread-slicer-for-homemade-bread-new-upgrade-bamboo-bread-cutter-with-adjustable-width-foldable-compact-slicing-guide-and-crumb-tray-bread-cutter-for-loaf-cake-bagels-no-knife
https://www.lipperinternational.com/products/acacia-bread-board-with-crumb-catcher/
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

ASSET="H172"
SLOTS=tuple((j-4.5)*18.4 for j in range(10))
TRAVEL=103.0
DECK=32.50
ROLES=("Frame","Rails","Combs","Bed","Stop","Drawer","Pull","Feet")
MATS=("H172 pale quarter-sawn white oak","H172 dark smoked oak guides","H172 quiet copper drawer","H172 aged brass drawer pull","H172 warm dark cork feet")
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
    from pathlib import Path
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=u[None,:],u[:,None];t=math.tau
    drift=.67*np.sin(t*(2.77*x+1.23*y))+.32*np.cos(t*(5.52*x+1.91*y))
    grain=.55*np.sin(t*(36.51*x+2.71*y+.73*drift))+.31*np.cos(t*(88.7*x-3.55*y+.29*drift))
    pores=(.5+.5*np.cos(t*(147*x+5.42*y+.64*drift)))**13
    fine=.54*np.sin(t*(255*x-19.71*y))+.29*np.cos(t*(327*x+29.66*y))
    def wood(name,base,rough):
        m=material(out,name,np.array(base,dtype=np.float32)*(1+(.173*grain+.136*drift-.12*pores+.043*fine)[...,None]),
                   rough+.071*pores+.039*fine,.010*(.27*grain-.34*pores+.21*fine),79.)
        m.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.13
        return m
    pale=wood(MATS[0],(.417,.257,.133),.477)
    smoked=wood(MATS[1],(.255,.130,.072),.525)
    clay=plain(MATS[2],(.262,.103,.073),.451)
    clay.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.32
    brass=plain(MATS[3],(.368,.227,.107),.375)
    brass.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.76
    cork=plain(MATS[4],(.124,.083,.053),.82)
    return pale,smoked,clay,brass,cork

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
        uv=me.uv_layers.new(name="Quarter-sawn oak and generic satin UV")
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












def rrect(cx,cy,w,l,r,z,n=10):
    P=[]
    for j,(u,v) in enumerate(((1.,1.),(-1.,1.),(-1.,-1.),(1.,-1.))):
        for q in range(n+1):
            t=(j+q/n)*math.pi/2
            P.append((cx+u*(w-r)+r*math.cos(t),cy+v*(l-r)+r*math.sin(t),z))
    return P

def box(m,cx,cy,w,l,z0,z1,r,b):
    E=min(.37*(z1-z0),b)
    P=((z0,w-E,l-E,max(.29,r-E*.65)),(z0+E*.39,w-.34*E,l-.34*E,r),
       (z0+E,w,l,r),(z1-E,w,l,r),(z1-.34*E,w-.38*E,l-.38*E,r),(z1,w-E,l-E,max(.29,r-E*.65)))
    m.add([rrect(cx,cy,a,c,d,z) for z,a,c,d in P])

def wooden(_,x,y,z,p,me):
    return (.49+x*4.27+z*12.22,.47+y*3.01+z*1.14)

def cabinet(pale,dark,cork):
    m=Mesh()
    for sg in (-1.,1.):
        box(m,83.32*sg,-.75,11.22,125.0,3.38,26.67,4.45,1.12)
    box(m,0.,121.17,74.15,6.33,3.40,26.67,2.86,.81)
    m.put("Frame | oak sides and rear stop open to front",pale,wooden)
    m=Mesh()
    for sg in (-1.,1.):
        box(m,70.31*sg,-.13,3.56,119.0,6.42,8.12,1.66,.36)
        box(m,70.19*sg,.04,3.85,116.73,22.30,24.32,1.72,.43)
    m.put("Rails | two drawer glides plus two real slat ledges",dark,wooden)
    m=Mesh()
    for x in (-83.3,83.3):
        for y in (-104.0,104.0):
            box(m,x,y,9.12,12.45,.03,3.74,6.55,.69)
    m.put("Feet | four broad seated walnut-colored cork pads",cork)

def comb_top(y):
    return 105.76+13.15*math.exp(-((y-21.0)/93.)**2)+1.42*math.sin(y*.028)

def comb_profile():
    P=[(-119.85,46.83),(-118.89,56.72),(-116.19,70.08),(-111.61,84.41),
       (-105.98,94.63),(-101.73,100.37),(-96.48,comb_top(-96.48))]
    for k,y in enumerate(SLOTS):
        for a,d in ((-7.,0.),(-3.91,0.),(-2.48,0.),(-1.77,-.37)):
            P.append((y+a,comb_top(y+a)+d))
        P.extend(((y-1.65,comb_top(y-1.65)-1.04),(y-1.571,28.04),
                  (y-1.34,26.19),(y-.94,25.79),(y,25.56),(y+.94,25.79),(y+1.34,26.19),
                  (y+1.571,28.04),(y+1.65,comb_top(y+1.65)-1.04),(y+1.77,comb_top(y+1.77)-.37),
                  (y+2.48,comb_top(y+2.48)),(y+3.91,comb_top(y+3.91)),(y+7.,comb_top(y+7.))))
    P.extend(((96.48,comb_top(96.48)),(102.25,comb_top(102.25)-.45),(108.8,104.17),
              (113.7,95.69),(116.97,86.44),(117.40,74.67),(117.55,56.33)))
    return P

def boardweb(m,P,z0,stations,rear=False):
    # P is a monotone list of pairs (along-stock, working-height).
    # Each quad is bounded at the bottom and follows the true machined top.
    # Adjacent slots retain a single continuous raised base.
    G=[]
    for j,(a,d) in enumerate(stations):
        T=[];B=[]
        for v,z in P:
            q=(v,a,z-d) if rear else (a,v,z-d)
            p=(v,a,z0+d) if rear else (a,v,z0+d)
            T.append(m.loop([q])[0]);B.append(m.loop([p])[0])
        G.append((T,B))
    inv=rear
    def face(p):
        m.f.append(tuple(p[::-1] if inv else p))
    A,B=G[0];U,V=G[-1]
    for i in range(len(P)-1):
        j=i+1
        face((A[i],A[j],B[j],B[i]))
        face((U[j],U[i],V[i],V[j]))
    for (a,b),(c,d) in zip(G,G[1:]):
        for i in range(len(P)-1):
            j=i+1
            face((a[j],a[i],c[i],c[j]))
            face((b[i],b[j],d[j],d[i]))
        face((a[0],b[0],d[0],c[0]))
        face((b[-1],a[-1],c[-1],d[-1]))

def combs(dark):
    m=Mesh()
    P=comb_profile()
    T=((68.12,.62),(68.54,.18),(68.94,0.),(79.49,0.),(80.03,.22),(80.44,.68))
    boardweb(m,P,21.32,T)
    boardweb(m,P,21.32,tuple((-x,d) for x,d in T[::-1]))
    m.put("Combs | opposite ten-slot machined smoked-oak guides",dark,
          lambda _,x,y,z,p,me:(.49+x*11.6+z*5.61,.43+y*3.72+z*.82))

def deck(pale,dark):
    m=Mesh()
    L=[(-113.39,SLOTS[0]-2.31)]+[(a+2.31,b-2.31) for a,b in zip(SLOTS,SLOTS[1:])]+[(SLOTS[-1]+2.31,113.39)]
    for a,b in L:
        box(m,0.,.5*(a+b),67.88,.5*(b-a),24.32,DECK,2.84,.82)
    m.put("Bed | eleven eased removable oak slats with true crumb gaps",pale,
          lambda _,x,y,z,p,me:(.45+y*6.41+z*6.57,.48+x*3.31+z*.81))
    m=Mesh()
    P=((-67.64,75.16),(-66.17,82.31),(-63.11,86.68),(-59.01,88.28),(-26.91,88.75),(-16.93,88.75),
       (-14.38,86.68),(-12.43,81.91),(-9.32,79.22),(-5.21,78.35),(0.,78.21),(5.20,78.35),(9.32,79.22),
       (12.43,81.91),(14.38,86.68),(16.93,88.75),(26.91,88.75),(59.01,88.28),(63.11,86.68),
       (66.17,82.31),(67.64,75.16))
    boardweb(m,P,32.16,((100.39,.62),(100.81,.26),(101.47,0.),(108.26,0.),(108.84,.25),(109.23,.6)),rear=True)
    m.put("Stop | lift-out notched smoked-oak loaf stop",dark,
          lambda _,x,y,z,p,me:(.50+y*7.73+z*10.7,.51+x*3.55))
def movable(ob):
    if ob is not None:
        ob.shape_key_add(name="Basis")
        k=ob.shape_key_add(name="Slide crumb drawer forward")
        for a,b in zip(ob.data.vertices,k.data):
            x,y,z=a.co
            b.co=(x,y-TRAVEL*.001,z)
        k.value=0.

def cabinet_drawer(clay,brass):
    m=Mesh()
    cy=-4.91
    P=((8.22,0.,0.,0.),(8.22,68.88,115.57,7.23),(8.75,69.39,116.04,7.88),
       (9.22,69.63,116.34,8.12),(19.88,69.64,116.36,8.14),(21.28,69.61,116.38,8.14),
       (22.40,69.15,116.05,7.58),(22.60,68.63,115.48,7.22),(22.60,67.36,114.14,6.89),
       (21.99,66.93,113.83,6.82),(20.54,66.78,113.60,7.15),(13.92,66.24,113.18,8.03),
       (12.27,65.12,112.17,8.13),(11.84,64.45,111.37,8.93),(11.84,0.,0.,0.))
    L=[rrect(0.,cy,w,l,r,z,n=16) if w else [(0.,cy,z)] for z,w,l,r in P]
    m.add(L)
    # Integral bent low face/seat on the lip protects the wood.
    box(m,0.,-121.28,64.33,1.42,9.51,21.91,1.32,.31)
    movable(m.put("Drawer | genuinely recessed copper crumb catch with front lip",clay,
                  lambda _,x,y,z,p,me:(.46+x*3.35+z*11.41,.54+y*3.55)))
    m=Mesh()
    Q=[]
    for u in (-1.+2.*j/112 for j in range(113)):
        x=32.91*u
        y=-120.91-14.87*(1.-u**4)
        a=3.18-1.26*(1.-abs(u))**2
        b=1.72+.38*u*u
        dx=32.91;dy=4*14.87*u**3
        D=math.hypot(dx,dy)
        z=15.73+.86*(1.-u*u)
        Q.append([(x-dy/D*b*math.cos(t),y+dx/D*b*math.cos(t),z+a*math.sin(t)) for t in
                 (i*math.tau/104 for i in range(104))])
    m.add(Q)
    movable(m.put("Pull | formed flat brass brow for removing the crumb pan",brass))

def product(root,out):
    pale,dark,clay,brass,cork=pbr(root,out)
    cabinet(pale,dark,cork);combs(dark);deck(pale,dark);cabinet_drawer(clay,brass)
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
    print("H172 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K pale and smoked oak maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        animated=[o for o in doc["nodes"] if "Drawer |" in o["name"] or "Pull |" in o["name"]]
        check(len(animated)==2 and all(any(len(p.get("targets",[]))==1 for p in doc["meshes"][o["mesh"]]["primitives"])
                                     for o in animated),"Local GLB retains aligned removable-drawer morphs")
        tex=[m for m in doc["materials"] if m["name"] in MATS[:2]]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual quarter-sawn and smoked oak microtexture inputs")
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
def morph_check(o):
    K=o.data.shape_keys
    check(K and len(K.key_blocks)==2,"Both local formats preserve removable drawer motion")
    a,b=K.key_blocks[0],K.key_blocks[1]
    check(abs(b.value)<1.e-6,"Deliverables reopen in parked condition")
    samples=[]
    for q,s in zip(a.data,b.data):
        v=o.matrix_world@q.co;w=o.matrix_world@s.co
        dx,dy,dz=[1000.*(n-m) for m,n in zip(v,w)]
        check(abs(dx)<.0004 and abs(dz)<.0004 and abs(dy+TRAVEL)<.003,
              "Actual drawer edit translates straight along the raised guides")
        samples.append(dy)
    check(len(samples)>10,"Drawable morph carries all face geometry")
    return min(samples),max(samples)

def fit(sc):
    D={k:surface(part(sc,k)) for k in ROLES}
    for k,(_,s) in D.items():
        expected={"Frame":3,"Rails":4,"Combs":2,"Bed":11,"Drawer":2,"Feet":4}.get(k,1)
        check(s["euler"]==2*expected and s["bodies"]==expected,
              f"{k} expected closed mesh bodies: {s['euler']} / {s['bodies']}")
    F,R,P,B,S,A,H,E=[D[k][0] for k in ROLES]
    measured=[];bed=[];blade_paths=0
    for y in SLOTS:
        for z in (28.88,35.27,59.22,83.91,98.23):
            for x in (-74.17,74.17):
                left=hit(P,x,y,z,(0,-1,0))
                right=hit(P,x,y,z,(0,1,0))
                check(abs(left-right)<.026 and 3.135<left+right<3.32,
                      "Real matched-through full-height channels in both combs")
                measured.append(left+right)
        for z in (27.02,30.92,38.,51.56,79.26,94.16,104.32):
            for d in (-.97,0.,.97):
                q=(-110.,y+d,z)
                check(all(clear(D[k][0],q,(1,0,0),220.) for k in ("Frame","Rails","Combs","Bed","Stop")),
                      "Flat slicer witness passes through both aligned guides and below the bread bed")
                blade_paths+=1
        left=hit(B,0.,y,29.27,(0,-1,0));right=hit(B,0.,y,29.27,(0,1,0))
        check(4.613<left+right<4.627 and clear(B,(.31,y,38.),(0,0,-1),16.4),
              "Actual open crumb path across slats")
        bed.append(left+right)
    deck_height=40.-hit(B,.06,-99.,40.,(0,0,-1))
    stop=70.0+hit(S,.08,70.,54.23,(0,1,0))
    bread_a=hit(P,0.,-70.0,71.81,(1,0,0))
    bread_b=hit(P,0.,-70.0,71.81,(-1,0,0))
    check(32.495<deck_height<32.505 and abs(stop-100.39)<.025 and
          abs(bread_a+bread_b-136.24)<.035,"True loft bed, back stop and unobstructed bread cradle")
    front=D["Drawer"][1]["lo_mm"][1];back=D["Drawer"][1]["hi_mm"][1]
    wid=D["Drawer"][1]["hi_mm"][0]
    highest=D["Drawer"][1]["hi_mm"][2]
    # The underside is hit from the real cavity; nearest surface upward is the true ceiling.
    ceiling=16.0+hit(B,.082,-111.0,16.0,(0,0,1))
    w=[hit(F,0.,y,13.37,(g,0,0)) for y in (-112.98,-96.59,-60.23,-11.26,27.58,65.0,102.95)
       for g in (-1,1)]
    gl=18.0-hit(R,68.88,.14,18.,(0,0,-1))
    floor=18.0-hit(A,0.,-2.97,18.,(0,0,-1))
    check(11.835<floor<11.845 and clear(A,(.07,-2.97,14.5),(0,0,1),12.8)
          and highest-floor>10.73,"Crumb tray is a true open collection cavity")
    stop_drawer=89.+hit(F,0.,89.,14.,(0,1,0))
    check(stop_drawer-back>3.2 and min(w)-wid>2.43 and abs(gl-8.12)<.013 and
          D["Drawer"][1]["lo_mm"][2]-gl>.08 and ceiling-highest>1.68,
          "Authentic removable crumb pan fits vertical and lateral guide clearances")
    for t in [j/16 for j in range(17)]:
        for x in (-68.7,0.1,68.7):
            for y in (front+1.,-63.41,0.,50.15,back-1.6):
                q=(x,y-TRAVEL*t,13.47)
                check(clear(F,q,(0,-1,0),1.8),"Tray channel opens all the way toward front")
    morph=[morph_check(part(sc,k)) for k in ("Drawer","Pull")]
    check(abs(morph[0][0]-morph[1][0])<.003,"Copper pan and brass front move together")
    return dict(matched_slicing_channels=len(SLOTS),repeat_spacing_mm=round(SLOTS[1]-SLOTS[0],5),
                guide_actual_min_mm=round(min(measured),5),guide_actual_max_mm=round(max(measured),5),
                through_motion_rays=blade_paths,slicing_floor_below_bed_mm=round(deck_height-27.02,5),
                crumb_gap_mm=round(min(bed),5),clear_loaf_width_mm=round(bread_a+bread_b,5),
                drawer_radial_side_clearance_mm=round(min(w)-wid,5),
                drawer_overhead_clearance_mm=round(ceiling-highest,5),
                drawer_cleanout_travel_mm=round(-morph[0][0],5),
                parts={k:v for k,(_,v) in D.items()})
SHOTS={
    "hero":((.001,-.007,.043),(.192,-.301,.222),.378),
    "detail":((.009,-.074,.052),(.148,-.220,.199),.281),
    "use":((.000,-.012,.066),(.186,-.289,.232),.383),
    "clean":((.000,-.058,.043),(.204,-.273,.261),.473),
}

def bread(m,yprofile,cap_both=False):
    Q=[]
    for k,(y,s) in enumerate(yprofile):
        R=[]
        for t in (i*math.tau/148 for i in range(148)):
            c=math.cos(t);n=math.sin(t)
            p=.5+.5*n
            x=(64.12+1.51*math.sin(5.18*t+.25)+.46*math.cos(9.63*t+.13))*s*math.copysign(abs(c)**.64,c)
            z=32.66+(82.34*p if p>.10 else p*6.91+.15)+s*(1.91*math.sin(3.9*t+.16)+.60*math.cos(8.8*t))
            if p<.19:
                z=max(32.56,z)
            R.append((x,y,z))
        Q.append(m.loop(R))
    for a,b in zip(Q[::-1],Q[-2::-1]):m.join(a,b)
    face=[]
    if cap_both:face.append(Q[-1][::-1])
    else:
        m.flat.add(len(m.f));m.f.append(tuple(Q[-1][::-1]))
    face.append(Q[0])
    begin=len(m.f)
    for a in face:
        m.flat.add(len(m.f));m.f.append(tuple(a))
    return begin

def food_stage():
    crust=plain("TMP caramel brown baked bread crust",(.463,.223,.088),.781)
    crumb=plain("TMP exposed warm open bread crumb",(.587,.436,.266),.852)
    for mat,sc,h,porous in ((crust,54.,.36,False),(crumb,103.,.58,True)):
        N=mat.node_tree.nodes;L=mat.node_tree.links;sh=N["Principled BSDF"]
        val=N.new("ShaderNodeTexVoronoi" if porous else "ShaderNodeTexNoise")
        val.inputs["Scale"].default_value=sc
        b=N.new("ShaderNodeBump");b.inputs["Strength"].default_value=h
        b.inputs["Distance"].default_value=.00078 if porous else .00042
        L.new(val.outputs["Distance" if porous else "Fac"],b.inputs["Height"])
        L.new(b.outputs["Normal"],sh.inputs["Normal"])
    M=Mesh();start=bread(M,((-44.6,.987),(-42.87,1.),(-38.91,1.014),(-16.40,1.02),
                            (11.64,1.021),(38.18,1.018),(55.61,1.014),(77.35,.986),
                            (86.96,.963),(93.32,.910),(97.05,.722),(98.12,.529)))
    M.put("TMP freshly cut farmhouse loaf",crust,interior=(crumb,start))
    AN=Mesh();i=bread(AN,((-65.14,.946),(-64.55,.981),(-62.93,1.001),(-51.39,.997),(-49.40,.975)),True)
    AN.put("TMP single thick slice before guide lane",crust,interior=(crumb,i))

def loose_crumbs():
    m=Mesh()
    mat=plain("TMP coarse bread crumbs caught in clean-out drawer",(.556,.342,.133),.871)
    for k in range(96):
        x=(2.*((k*.61803398875+.103)%1.)-1.)*46.7
        y=-149.4+(2.*((k*.41421356237+.39)%1.)-1.)*46.7
        z=12.09
        r=.27+1.21*((k*.73524109+.612)%1.)**2
        S=[]
        for a,b in ((0.,0.),(.87,.05),(1.,.41),(.57,.79),(0.,1.14)):
            S.append([(x+r*a*math.cos(t),y+.78*r*a*math.sin(t),z+r*b+.15*r*a*math.sin(3*t))
                      for t in (i*math.tau/8 for i in range(8))] if a else [(x,y,z+r*b)])
        m.add(S)
    m.put("TMP bread crumbs caught below the slats",mat)

def stage_pose(sc,view):
    if view=="use":
        food_stage()
    elif view=="clean":
        for k in ("Drawer","Pull"):
            part(sc,k).data.shape_keys.key_blocks[1].value=1.
        loose_crumbs()

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h172-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H172 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00006
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary roasted olive-brown counter",(.084,.072,.059),.82))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.247,-.267,.323),38.7,.229,.204,(1,.941,.862)),
        ((.275,.146,.296),25.6,.215,.179,(.908,.949,1)),
        ((.207,-.167,.146),7.9,.142,.158,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.004,-.018,.042))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.17
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h172-render-",dir=out) as tmpdir:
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
    print("H172 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use","clean"),nargs="?",default="hero")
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


# END H172 RECIPE
