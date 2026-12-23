"""H183 | 'Chestnut Noon': manual flat-face espresso coffee tamper.
Original six-facet oiled cherry palm grip, quiet aged bronze ferrule and
satin stainless Ø58.40 mm face. A genuine keyed, blind connection keeps the
head aligned in the grip. A benign 58.68 mm espresso basket and coffee are
photography props, not model parts. Geometry only: no pressure, fit to a
specific manufactured brand, materials safety, or extraction claims.
https://www.ecm.de/en/products/flat-tamper/
https://www.normcorewares.com/products/normcore-spring-loaded-tamper-v4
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

ASSET="H183"
N=288
ROLES=("Base","Grip","Ferrule")
MATS=("H183 satin stainless flat head","H183 oiled chestnut cherry palm","H183 deep copper bronze ferrule")
BASKET_R=29.34
PUCK_Z=24.83
INSERT=24.71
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
    r=np.hypot(x-.5,y-.5);t=math.tau
    mineral=.51*np.sin(t*(4.12*x-5.4*y))+.34*np.cos(t*(9.21*x+2.63*y))
    grit=.48*np.sin(t*(194.4*x+317.7*y))+.26*np.cos(t*(312.3*x-165.1*y))
    turned=.52*np.cos(t*(163.4*r+.18*mineral))+.27*np.sin(t*(501.7*r+.37*grit))
    chrome=material(out,MATS[0],np.array((.499,.496,.474),dtype=np.float32)*
              (1+(.049*turned+.018*mineral+.022*grit)[...,None]),
              .325+.045*turned+.021*grit,.0062*(.77*turned+.17*grit),73.)
    sh=chrome.node_tree.nodes["Principled BSDF"];sh.inputs["Metallic"].default_value=.98
    drift=.52*np.cos(t*(2.1*x-1.3*y))+.31*np.sin(t*(6.8*x+.52*y))
    growth=np.sin(t*(81.6*x+1.83*y+.59*drift+.18*mineral))
    flame=.5*np.sin(t*(33.21*x-7.3*y+.48*mineral+.18*growth))+.34*np.cos(t*(73.*x+16.2*y))
    pores=np.clip(.59*np.cos(t*(194.1*x+.4*drift))+.52*np.cos(t*(129.1*x-22.5*y))-.76,0.,1.)
    wood=material(out,MATS[1],np.array((.282,.119,.061),dtype=np.float32)*
          (1+(.172*growth+.073*flame+.088*drift-.31*pores)[...,None]),
          .415+.060*growth+.063*pores,.0107*(.46*growth+.21*flame-.74*pores),69.)
    sh=wood.node_tree.nodes["Principled BSDF"]
    sh.inputs["Coat Weight"].default_value=.265;sh.inputs["Coat Roughness"].default_value=.324
    bronze=material(out,MATS[2],np.array((.264,.134,.072),dtype=np.float32)*
             (1+(.114*mineral+.05*turned+.065*grit)[...,None]),
             .369+.068*mineral+.027*grit,.0051*(grit+.12*turned),68.)
    sh=bronze.node_tree.nodes["Principled BSDF"];sh.inputs["Metallic"].default_value=.863
    return chrome,wood,bronze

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
        uv=me.uv_layers.new(name="Molded satin, rounded skirt, and lifting tabs")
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

def rad(r,t):
    return r*math.cos(t),r*math.sin(t)

def ease(a):
    q=min(1.,max(0.,a))
    return q*q*(3.-2.*q)

def key(r,t,k):
    if k<=0.:return r
    edge=(1.-.245*k)*r/max(.01,abs(math.cos(t)))
    gap=abs(r-edge)
    return min(r,edge)-math.log1p(math.exp(-6.*gap))/6.

def lathe(P,Q,N0=N):
    m=Mesh()
    T=[i*math.tau/N0 for i in range(N0)]
    rings=[[(0.,0.,z)] if r==0. else [(*rad(Q(r,z,k,a),a),z) for a in T] for r,z,k in P]
    m.add(rings,close=P[0][0]!=0.)
    return m

def steel():
    P=((0.,.12,0.),(6.49,.12,0.),(13.88,.12,0.),(22.22,.12,0.),(28.54,.12,0.),
       (28.88,.154,0.),(29.08,.262,0.),(29.17,.406,0.),(29.20,.691,0.),
       (29.20,7.87,0.),(29.15,8.41,0.),(28.99,8.78,0.),(28.68,9.15,0.),
       (28.21,9.46,0.),(27.57,9.62,0.),(24.77,9.73,0.),(22.54,9.87,0.),
       (19.04,10.19,0.),(16.17,10.58,0.),(13.37,10.98,0.),(11.35,11.63,0.),
       (10.32,12.23,0.),(9.86,12.33,0.),(8.41,12.33,0.),(7.76,12.47,0.),
       (7.40,12.63,.0),(6.91,12.94,.0),(6.85,13.19,.32),(6.84,13.54,.62),
       (6.81,14.13,1.),(6.81,16.43,1.),(6.81,18.53,1.),(6.81,23.32,1.),(6.81,28.43,1.),
       (6.81,33.75,1.),(6.81,38.77,1.),(6.67,39.22,1.),(6.38,39.39,1.),(4.93,39.43,.26),(0.,39.43,0.))
    return lathe(P,lambda r,z,k,t:key(r,t,k))

def ferrule():
    P=((8.262,12.39,0.),(8.44,12.39,0.),(9.38,12.39,0.),(9.81,12.63,0.),
       (10.06,13.04,0.),(10.23,13.41,0.),(10.45,14.68,0.),(10.82,16.99,0.),
       (11.03,17.78,0.),(11.33,18.33,0.),(11.37,18.55,0.),(11.36,18.80,0.),
       (11.26,18.97,0.),(11.24,19.21,0.),(11.36,19.35,0.),(11.38,19.51,0.),
       (11.37,19.76,0.),(11.27,20.05,0.),(11.10,20.36,0.),(11.08,21.01,0.),
       (11.27,21.69,0.),(11.45,22.41,0.),(11.60,23.20,0.),(11.66,23.52,0.),
       (11.61,23.77,0.),(11.46,23.99,0.),(10.72,24.05,0.),(10.31,23.97,0.),
       (10.236,23.63,0.),(10.236,22.42,0.),(10.236,20.63,0.),(10.236,19.33,0.),
       (10.212,18.99,0.),(10.08,18.77,0.),(9.84,18.64,0.),
       (8.10,18.64,.26),(7.261,18.60,.88),(7.025,18.39,1.),(7.025,17.76,1.),
       (7.025,16.72,1.),(7.025,15.13,1.),(7.064,14.33,1.),(7.105,14.03,.88),(7.135,13.82,.68),
       (7.255,13.62,.46),(7.34,13.29,.24),(7.62,12.87,.07),(8.01,12.63,0.),(8.162,12.45,0.))
    return lathe(P,lambda r,z,k,t:key(r,t,k))

def palm():
    P=((7.205,18.79,.91),(8.06,18.79,.19),(9.638,18.79,0.),(9.93,18.90,0.),(10.062,19.03,0.),
       (10.064,19.52,0.),(10.064,20.72,0.),(10.064,22.21,0.),(10.064,23.89,0.),
       (10.103,24.16,0.),(10.29,24.71,0.),(10.72,25.91,0.),(11.45,27.03,0.),
       (12.18,28.21,0.),(12.70,29.19,0.),(13.08,30.51,0.),(13.33,31.88,0.),
       (13.53,34.14,0.),(13.86,36.33,0.),(14.52,38.81,0.),(15.31,41.11,0.),
       (16.35,43.90,0.),(17.81,46.78,0.),(19.51,49.43,0.),(21.51,52.33,0.),
       (23.62,55.23,0.),(25.16,58.13,0.),(25.93,60.65,0.),(26.29,63.17,0.),
       (26.19,65.67,0.),(25.69,68.02,0.),(24.82,70.44,0.),(23.73,72.34,0.),
       (22.09,74.32,0.),(20.22,75.98,0.),(18.38,77.21,0.),(16.06,78.36,0.),
       (13.42,79.39,0.),(10.05,80.29,0.),(7.13,80.89,0.),(3.77,81.26,0.),
       (1.63,81.37,0.),(0.,81.41,0.))
    # The lower loop is an opening, while the upper interior terminates in
    # a blind radiused socket floor. No screw bitmap or geometric overlap.
    P=((0.,41.65,0.),(2.39,41.65,0.),(4.17,41.60,.06),(5.60,41.40,.39),
       (6.32,41.15,.74),(6.75,40.87,.89),(7.005,40.49,1.),(7.005,39.56,1.),
       (7.005,37.95,1.),(7.005,36.14,1.),(7.005,32.94,1.),(7.005,28.11,1.),
       (7.005,23.23,1.),(7.005,20.45,1.),(7.005,19.65,1.),(7.057,19.22,1.)) +P
    def q(r,z,k,t):
        v=key(r,t,k)
        f=ease((r-12.)/9.5)*ease((z-36.)/24.)*ease((80.01-z)/13.1)
        return v+f*(.71*math.cos(6*t+.29)-.18*math.cos(12*t+.58)+.15*math.cos(3*t-.23))
    return lathe(P,q)

def product(root,out):
    s,w,f=pbr(root,out)
    steel().put("Base | satin lathe face with genuine keyed solid stem",s,
                lambda _,x,y,z,p,m:(.5+x*14.26+z*.39,.5+y*14.26+z*.19))
    palm().put("Grip | six subtly carved finger facets and a genuine keyed blind socket",w,
               lambda _,x,y,z,p,m:(.5+x*13.18+y*8.47+z*.91,.25+z*7.75+x*2.88-y*2.27))
    ferrule().put("Ferrule | open bronze locating ring with opposed flats and shoulder",f,
                  lambda _,x,y,z,p,m:(.5+x*17.84+z*4.07,.5+y*18.81+z*10.27))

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
    print("H183 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==9 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Nine packed 2K steel, cherry, and bronze maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS]
        check(len(tex)==3 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Embedded steel, cherry and bronze diffuse, roughness and normal")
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
def fit(sc):
    T={k:surface(part(sc,k)) for k in ROLES}
    S={k:v for k,(_,v) in T.items()}
    check(all(v["bodies"]==1 and v["euler"]==(0 if k=="Ferrule" else 2) for k,v in S.items()),
          "Closed level steel and blind wooden grip, with independent through ferrule taper")
    B,G,F=(T[k][0] for k in ROLES)
    U,D=(0.,0.,1.),(0.,0.,-1.)
    face=[];size=[];clock=[];keyg=[];neck=[];overlap=0
    for i in range(72):
        a=.026+i*math.tau/72
        x,y=rad(1.,a);v=(x,y,0.)
        for r in (.019,8.62,16.98,23.38,28.26):
            z=-.54+hit(B,r*x,r*y,-.54,U)
            check(.114<z<.126,"The contact circle is actually flat; no curved, printed, or perforated face")
            face.append(z)
        s=hit(B,0.,0.,4.43,v)
        g=BASKET_R-s
        check(.123<g<.156,"Measured contact disk enters the independent nominal basket")
        size.append(s);clock.append(g)
        for z in (22.83,27.56,31.21,34.98,37.84):
            p=hit(B,0.,0.,z,v)
            q=hit(G,0.,0.,z,v)
            check(.137<q-p<.211,"Positive clearance in the genuinely keyed wooden socket")
            keyg.append(q-p)
        for z in (15.36,16.22,17.77):
            p=hit(B,0.,0.,z,v)
            q=hit(F,0.,0.,z,v)
            check(.155<q-p<.239,"Bronze ferrule passes and locates the steel key")
        for z in (19.51,21.23,22.81,23.64):
            p=12.74-hit(G,12.74*x,12.74*y,z,(-x,-y,0.))
            q=hit(F,0.,0.,z,v)
            check(.142<q-p<.217,"Cherry shoulder seats in bronze without interpenetrating")
            neck.append(q-p)
        for z in (12.46,12.68,12.97,13.33,13.70,14.04):
            p=hit(B,0.,0.,z,v)
            q=hit(F,0.,0.,z,v)
            check(q-p>.046,f"Correct transition at the bronze lower bore lead at z{z}: {q-p:.6f} mm")
            overlap+=1
    X=hit(B,0.,0.,28.4,(1.,0.,0.))
    Y=hit(B,0.,0.,28.4,(0.,1.,0.))
    f=hit(G,0.,0.,28.4,(1.,0.,0.))
    check(5.13<X<5.16 and 6.79<Y<6.83 and Y-f>1.47,
          "Matching opposed flats positively exclude 90-degree actuation; no decorative etched key")
    for r in (.03,1.62,3.42,4.81):
        check(clear(G,(0.,r,17.6),U,21.0),"Usable pocket down its full intended insertion depth")
        check(hit(G,0.,r,17.6,U)<24.3,"True blind bore rather than through grip")
    end=17.6+hit(G,.028,0.,17.6,U)
    stud=46.1-hit(B,.028,0.,46.1,D)
    check(2.06<end-stud<2.44,"Independent measured end stop; key does not bottom under load")
    contact=[]
    for j in range(36):
        x,y=rad(9.022,.063+j*math.tau/36)
        h=15.8-hit(B,x,y,15.8,D)
        h2=11.8+hit(F,x,y,11.8,U)
        check(.044<h2-h<.086,"Ferrule planar seating face meets steel shoulder")
        contact.append(h2-h)
    return dict(parts=S,actual_flat_working_face_rays=len(face),face_max_deviation_mm=round(max(face)-min(face),7),
                actual_nominal_head_diameter_mm=round(2.*min(size),6),demonstrator_basket_radial_clearance_mm=[round(min(clock),6),round(max(clock),6)],
                key_nonrotating_fit_clearance_mm=[round(min(keyg),5),round(max(keyg),5)],
                lower_chamfer_clearance_tests=overlap,actual_key_flat_half_width_mm=round(X,5),
                genuine_key_interference_when_turned_90deg_mm=round(Y-f,5),blind_socket_end_clearance_mm=round(end-stud,5),
                handle_tenon_and_collar_clearance_mm=[round(min(neck),5),round(max(neck),5)],
                steel_to_bronze_axial_register_mm=[round(min(contact),5),round(max(contact),5)])

def temporary_lathe(profile,mat,name,n=192):
    m=lathe(tuple((r,z,0.) for r,z in profile),lambda r,z,k,t:r,n)
    return m.put(name,mat)

def basket(mat):
    temporary_lathe(((0.,.22),(21.81,.22),(25.87,.42),(27.20,1.68),(28.38,3.79),(29.78,7.21),
                     (30.14,11.25),(30.34,18.55),(30.47,25.73),(30.62,29.44),(31.42,29.75),
                     (32.43,30.33),(32.87,31.04),(32.70,31.71),(31.92,32.02),(30.45,32.06),
                     (29.86,31.94),(29.52,31.61),(29.35,31.21),(29.34,30.76),(29.34,27.31),
                     (29.34,24.81),(29.24,20.75),(28.81,11.02),(27.89,7.32),(25.83,5.62),
                     (22.43,5.20),(16.82,5.13),(0.,5.13)),mat,"TMP 58.68 mm stainless witness espresso basket")

def grounds(mat):
    m=Mesh();N=240;R=[]
    for r,z in ((0.,7.1),(17.2,7.1),(25.50,7.87),(27.70,11.8),(28.63,20.6),
                (28.94,24.43),(28.82,PUCK_Z),(26.18,PUCK_Z),(20.38,PUCK_Z),(11.04,PUCK_Z),(0.,PUCK_Z)):
        R.append([(0.,0.,z)] if not r else [(*rad(r+.08*math.cos(12*a)*ease((r-24.)/4.),
                         a),z) for a in (j*math.tau/N for j in range(N))])
    m.add(R)
    m.put("TMP compacted coffee bed with true flat upper field",mat)

def witness_handle(iron,wood):
    # A clipped exterior cradle, explicit as a staging basket carrier. It
    # is not classified as a second production asset or an espresso machine.
    beta=-.38;c,s=rad(1.,beta)
    def piece(P,mat,L):
        m=Mesh()
        Q=[]
        for x,rsy,rsz,z in P:
            Q.append([(x*c,x*s,z)] if rsy==0. else
                     [(x*c-rsy*math.cos(a)*s,x*s+rsy*math.cos(a)*c,z+rsz*math.sin(a)) for a in
                      (j*math.tau/48 for j in range(48))])
        m.add(Q);m.put(L,mat)
    piece(((29.31,4.8,3.51,16.21),(31.28,6.18,4.2,16.20),(34.96,6.31,4.87,16.1),
           (37.17,6.64,5.03,15.7),(41.73,6.37,4.99,15.44),(48.13,6.41,4.67,15.06),
           (52.42,6.26,4.49,14.64),(55.17,5.91,4.35,14.39)),iron,"TMP steel portafilter cradle neck")
    piece(((51.80,6.75,4.89,14.63),(53.9,7.75,5.70,14.44),(56.9,8.14,6.69,14.20),
           (61.7,8.25,7.31,13.89),(69.4,8.38,7.48,13.46),(79.9,8.95,7.53,13.01),
           (90.78,9.51,7.87,12.89),(100.59,9.64,7.72,12.86),(103.85,9.25,7.31,12.78),
           (105.26,8.59,6.63,12.73),(106.19,6.61,5.09,12.72),(106.48,0.,0.,12.72)),
           wood,"TMP oiled espresso carrier grip")

def use_stage():
    iron=plain("TMP subdued dark satin basket steel",(.249,.258,.251),.407)
    sh=iron.node_tree.nodes["Principled BSDF"];sh.inputs["Metallic"].default_value=.953
    wood=plain("TMP deep toasted black walnut",(.096,.052,.035),.507)
    coffee=plain("TMP espresso roast coffee grounds",(.086,.043,.027),.741)
    for m,n,a in ((wood,97.4,.198),(coffee,186.,.715)):
        nodes=m.node_tree.nodes;links=m.node_tree.links
        q=nodes.new("ShaderNodeTexNoise");q.inputs["Scale"].default_value=n
        b=nodes.new("ShaderNodeBump");b.inputs["Distance"].default_value=.00032
        b.inputs["Strength"].default_value=a;links.new(q.outputs["Fac"],b.inputs["Height"])
        links.new(b.outputs["Normal"],nodes["Principled BSDF"].inputs["Normal"])
    basket(iron);grounds(coffee)
    witness_handle(iron,wood)

SHOTS={
    "hero":((0.,.001,.042),(.114,-.208,.121),.151),
    "detail":((.001,-.012,.012),(.102,-.159,.042),.077),
    "use":((.027,-.006,.051),(.137,-.211,.146),.215),
    "fit":((.000,.000,.067),(.139,-.204,.142),.205),
}

def stage_pose(sc,view):
    if view=="use":
        for k in ROLES:
            o=part(sc,k);o.matrix_world=Matrix.Translation((0.,0.,INSERT*.001))@o.matrix_world
        use_stage()
    if view=="fit":
        for k,d in (("Ferrule",.040),("Grip",.050)):
            o=part(sc,k);o.matrix_world=Matrix.Translation((0.,0.,d))@o.matrix_world

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h183-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H183 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.098,.074,.059),.835))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.154,-.142,.195),18.06,.151,.115,(1,.940,.859)),
        ((.149,.138,.202),16.54,.144,.132,(.908,.949,1)),
        ((.121,-.158,.119),4.5,.122,.133,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.003,-.007,.055))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.23
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h183-render-",dir=out) as tmpdir:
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
    print("H183 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use","fit"),nargs="?",default="hero")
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


# END H183 RECIPE
