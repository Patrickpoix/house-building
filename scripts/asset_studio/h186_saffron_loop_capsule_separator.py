"""H186 | 'Saffron Loop': used aluminum coffee-capsule separator.
Original warm ochre palm button and open three-post guide above a
wedge-registered aluminum shell seat and an independent amber grounds bin.
The blunt guided press reverses the spent shell above a working discharge
hole. No live blade, heating, material performance, or recycling eligibility
claims. Demonstrator coffee capsule and grounds are photography props only.
https://www.dualit.com/products/ecopress-aluminium-capsule-recycler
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

ASSET="H186"
N=256
TRAVEL=32.84
CLEAN=29.6
MOVES=("Ram","Palm")
ROLES=("Cup","Seat","Posts","Guide","Ram","Palm","Foot")
MATS=("H186 translucent dark amber collector","H186 toasted sage structural polymer","H186 glazed orange palm","H186 brushed straw steel","H186 charcoal-warm elastomer")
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
    f=.54*np.sin(t*(4.18*x-6.17*y))+.29*np.cos(t*(11.42*x+10.12*y))
    grain=.46*np.sin(t*(147.*x+243.21*y))+.39*np.cos(t*(247.49*x-171.09*y))
    spun=.48*np.sin(t*(165.21*y+18.2*x+.23*f))+.32*np.cos(t*(352.01*y-12.23*x))
    pits=np.clip(.58*np.cos(t*(177.4*x-100.17*y))+.53*np.sin(t*(387.52*x+71.31*y))-.948,0.,1.)
    def m(i,rgb,s,d,contrast,met=0.):
        mt=material(out,MATS[i],np.array(rgb,dtype=np.float32)*(1+contrast[...,None]),s,d,72.)
        sh=mt.node_tree.nodes["Principled BSDF"]
        sh.inputs["Metallic"].default_value=met
        sh.inputs["Coat Weight"].default_value=.152
        sh.inputs["Coat Roughness"].default_value=.365
        return mt
    glass=plain(MATS[0],(.889,.697,.505),.16)
    sh=glass.node_tree.nodes["Principled BSDF"]
    sh.inputs["Transmission Weight"].default_value=.846
    sh.inputs["IOR"].default_value=1.48
    slate=m(1,(.154,.234,.172),.461+.043*f+.049*grain,.0062*(.58*grain+.35*pits),.14*f+.061*grain-.178*pits,.093)
    ochre=m(2,(.494,.212,.047),.384+.062*f+.037*grain,.0068*(.62*grain+.34*pits),.101*f+.061*grain-.21*pits,.087)
    steel=m(3,(.395,.331,.248),.335+.056*spun+.042*grain,.0051*(.58*spun+.26*grain),.077*f+.043*spun,.92)
    pad=m(4,(.067,.073,.055),.633+.045*grain+.033*f,.0068*(.62*grain+.17*pits),.132*f+.071*grain)
    return glass,slate,ochre,steel,pad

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

def ease(t):
    p=min(1.,max(0.,t));return p*p*(3.-2.*p)

def lathe(P,n=N,f=None):
    Q=[]
    for r,z in P:
        T=[j*math.tau/n for j in range(n)]
        Q.append([(*rad(r if f is None else f(r,z,t),t),z) for t in T] if r else [(0.,0.,z)])
    m=Mesh();m.add(Q,bool(P[0][0]));return m

def cup():
    return lathe(((0.,2.93),(11.60,2.93),(23.60,2.93),(33.78,2.93),(39.68,2.95),(42.29,3.17),
        (44.10,3.71),(45.44,4.83),(46.40,6.44),(46.98,8.47),(47.34,11.43),
        (47.69,17.21),(48.18,24.81),(48.61,31.49),(48.91,37.14),(49.32,43.19),
        (49.69,47.81),(49.84,51.62),(49.84,54.61),(49.59,56.44),(49.17,57.19),
        (48.67,57.48),(47.86,57.58),(47.24,57.46),(46.73,57.17),(46.43,56.73),
        (46.32,56.21),(46.26,55.16),(46.26,53.05),(46.19,50.77),(46.03,47.14),
        (45.69,42.80),(45.24,36.91),(44.89,31.09),(44.45,24.72),(44.04,19.07),
        (43.52,13.21),(43.02,10.19),(42.44,8.71),(41.51,7.72),(39.73,6.99),
        (36.75,6.58),(29.51,6.43),(19.37,6.41),(9.11,6.41),(0.,6.41)))

def seat():
    P=((15.63,53.11),(16.14,52.81),(21.55,53.12),(31.92,53.44),(40.89,53.51),
       (44.72,53.52),(45.43,53.65),(45.79,53.94),(45.91,54.29),(45.91,55.27),
       (45.91,56.55),(46.08,57.23),(46.46,57.43),(46.98,57.73),(48.90,57.74),
       (49.78,57.79),(50.29,58.14),(50.68,58.72),(50.83,59.54),(50.82,60.63),
       (50.57,61.79),(50.21,62.78),(49.63,63.45),(48.78,63.80),(46.72,64.12),
       (43.06,64.51),(38.77,64.82),(35.19,64.99),(31.76,65.24),(27.23,65.45),
       (22.89,65.71),(20.50,66.15),(19.78,66.20),(19.26,66.11),(18.93,65.91),
       (18.65,65.56),(17.87,65.55),(16.66,65.55),(16.21,65.49),(15.86,65.18),
       (15.62,64.61),(15.51,63.71),(15.49,62.91),(15.49,59.06),(15.49,55.93),(15.54,54.13))
    return lathe(P,f=lambda r,z,t:r+2.17*ease((r-38.)/11.)*ease((z-57.65)/4.13)*max(0.,math.cos(3*t-.87))**6)

def posts():
    m=Mesh()
    for t0 in (-math.pi/6.,math.pi/2.,7.*math.pi/6.):
        c,s=rad(1.,t0);P=[]
        for z,r,w,d in ((64.45,38.33,5.12,4.07),(66.21,38.74,5.53,4.31),
                       (68.53,39.21,5.21,3.78),(72.19,39.63,4.82,3.41),
                       (80.78,39.72,4.44,3.31),(89.80,39.37,4.02,3.09),
                       (96.66,37.42,4.01,3.41),(101.27,33.31,4.27,4.02),
                       (104.32,26.63,4.61,3.53),(106.31,21.38,4.50,3.02),
                       (107.89,16.99,4.39,3.16),(108.93,14.30,4.09,2.94)):
            P.append([(c*(r+d*math.cos(t))-s*w*math.sin(t),s*(r+d*math.cos(t))+c*w*math.sin(t),z)
                      for t in (j*math.tau/36 for j in range(36))])
        m.add(P)
    return m

def guide():
    return lathe(((6.61,103.83),(7.04,103.35),(11.41,103.35),(13.74,103.52),(15.28,103.97),
        (16.43,104.53),(17.08,105.51),(17.35,106.57),(17.31,109.13),(17.01,110.38),
        (16.54,111.04),(15.55,111.65),(14.08,112.05),(11.18,112.12),(7.79,112.12),
        (7.11,112.02),(6.76,111.62),(6.61,110.91),(6.61,108.01),(6.61,105.29)),192)

def ram():
    P=((0.,94.20),(4.11,94.23),(7.42,94.30),(10.42,94.58),(12.49,95.01),(13.66,95.50),
       (14.28,96.08),(14.66,96.82),(14.78,97.48),(14.78,98.31),(14.56,99.01),
       (13.92,99.83),(12.84,100.31),(11.08,100.70),(9.28,101.11),(7.77,101.83),
       (6.86,102.73),(6.39,103.81),(6.35,105.74),(6.35,107.87),(6.35,112.24),
       (6.35,118.93),(6.35,126.71),(6.35,137.44),(6.35,146.27),(6.35,152.78),
       (6.32,155.24),(6.18,155.52),(5.91,155.88),(5.45,156.03),(0.,156.03))
    return lathe(P,192)

def palm():
    P=((0.,151.79),(4.43,151.79),(6.16,151.81),(8.91,151.88),(11.42,152.14),(14.22,152.61),
       (16.72,153.29),(18.61,154.28),(19.89,155.38),(20.91,156.64),(21.78,158.11),
       (22.06,159.69),(21.85,161.21),(21.33,162.62),(20.31,163.71),(18.63,164.52),
       (15.93,165.19),(12.46,165.69),(8.71,166.01),(5.25,166.16),(0.,166.23))
    return lathe(P,f=lambda r,z,t:r+1.31*ease((r-12.)/8.)*ease((z-152.59)/4.56)*
                 ease((166.12-z)/4.2)*math.cos(3*t+.47))

def foot():
    return lathe(((39.27,.15),(40.37,.135),(42.09,.136),(43.28,.169),(44.10,.336),(44.64,.83),
       (44.73,1.47),(44.63,2.21),(44.18,2.55),(43.48,2.718),(42.44,2.773),(40.91,2.851),
       (39.31,2.81),(38.55,2.732),(38.16,2.444),(37.98,1.9),(38.03,1.01),(38.34,.529)),224)

def install_travel(o):
    o.shape_key_add(name="Basis")
    k=o.shape_key_add(name="PRESS__32_84mm")
    for v in k.data:v.co.z-=TRAVEL*.001
    k.value=0
    o["press_axis_travel_mm"]=TRAVEL
    return o

def product(root,out):
    a,b,c,d,e=pbr(root,out)
    for k,m,M,n in (
        ("Cup",cup(),a,"washable translucent catch with genuine deep floor"),
        ("Seat",seat(),b,"working recessed capsule rim and enclosed discharge bore"),
        ("Posts",posts(),b,"three tapered opening supports with unobstructed front-and-side access"),
        ("Guide",guide(),d,"continuous through shaft collar for axial press"),
        ("Ram",ram(),d,"continuous guided blunt inversion head with positive registration"),
        ("Palm",palm(),c,"warm saffron three-lobed palm actuator"),
        ("Foot",foot(),e,"continuous sealing-free anti-slip base ring"),
    ):
        q=m.put(k+" | "+n,M,lambda _,x,y,z,p,me:(.5+x*8.79+z*.48,.5+y*8.71+z*4.98))
        if k in MOVES:install_travel(q)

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
    print("H186 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==12 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Twelve packed 2K ochre, sage, steel and pad textures; amber collector physically transmits")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS[1:]]
        check(len(tex)==4 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual embedded polymer, palm, steel and rubber diffuse, roughness and normal")
        optic=[m for m in doc["materials"] if m["name"]==MATS[0]]
        check(len(optic)==1 and optic[0]["extensions"]["KHR_materials_transmission"]["transmissionFactor"]>.83,
              "Actual amber optical polymer transmission")
        check(sum("weights" in m for m in doc["meshes"])==2,"Exactly two coherent movable morph meshes")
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
    for k in ROLES:
        o=part(sc,k)
        keys=o.data.shape_keys
        if k not in MOVES:
            check(keys is None,k+" is stationary")
            continue
        check(keys is not None and len(keys.key_blocks)==2,k+" genuine editable press key")
        a,b=keys.key_blocks
        check(abs(b.value)<1.e-6,k+" canonical open position")
        linear=o.matrix_world.to_3x3()
        delta=[(linear@(q.co-p.co))*1000 for p,q in zip(a.data,b.data)]
        check(len(delta)==len(o.data.vertices) and all(abs(v.x)<.0002 and abs(v.y)<.0002 and
              abs(v.z+TRAVEL)<.001 for v in delta),k+" real same-travel axial motion")

def fit(sc):
    T={k:surface(part(sc,k)) for k in ROLES}
    Q={k:v for k,(_,v) in T.items()}
    for k,v in Q.items():
        n=3 if k=="Posts" else 1
        check(v["bodies"]==n and v["euler"]==(0 if k in ("Guide","Seat","Foot") else 2*n),k+" closed purpose-built surfaces")
    C,A,P,G,R,F=(T[k][0] for k in ("Cup","Seat","Posts","Guide","Ram","Foot"))
    up,dn=(0.,0.,1.),(0.,0.,-1.)
    mouth=[];payload=0;loadtest=0;guide=[];stroke=[];skirt=[];seatgap=[];floor=[]
    for j in range(54):
        a=.031+j*math.tau/54.;c,s=rad(1.,a)
        v,rv=(c,s,0.),(-c,-s,0.)
        for r in (3.61,9.2,13.6,15.28):
            check(clear(A,(r*c,r*s,51.),up,17.28),"Open grounds discharge, no filled faux aperture")
            payload+=1
        z=69.-hit(A,17.81*c,17.81*s,69.,dn)
        check(65.51<z<65.59,"Real supported continuous flange seating floor")
        seatgap.append(z)
        for h in (53.99,54.97,56.11):
            body=hit(C,0.,0.,h,v)
            assembly=48.9-hit(A,48.9*c,48.9*s,h,rv)
            check(.329<body-assembly<.519,"Removable collector register seats without jams")
            skirt.append(body-assembly)
        for k in range(9):
            tr=TRAVEL*k/8.
            for h in (105.82,108.31,110.21):
                gw=hit(G,0.,0.,h,v)
                shaft=8.6-hit(R,8.6*c,8.6*s,h+tr,rv)
                check(.232<gw-shaft<.29,"Ram supported throughout its entire axial travel")
                guide.append(gw-shaft)
        for h in (62.4,63.43,64.77,65.18):
            q=hit(A,0.,0.,h,v)
            nw=17.3-hit(R,17.3*c,17.3*s,h+TRAVEL,rv)
            check(.635<q-nw<3.05,"Blunt press actually enters the discharge collar")
            stroke.append(q-nw)
        for r in (7.19,14.63,24.2):
            lo=10.-hit(C,r*c,r*s,10.,dn)
            hi=1.+hit(C,r*c,r*s,1.,up)
            check(3.43<lo-hi<3.51,"Actual closed washable cup floor")
            floor.append(lo-hi)
        for r in (39.81,40.9):
            lo=2.88+hit(C,r*c,r*s,2.88,up)
            hi=4.-hit(F,r*c,r*s,4.,dn)
            check(.112<lo-hi<.24,f"Fitted compliant foot under cup at {r}: {lo-hi:.6f} mm")
        mouth.append(hit(A,0.,0.,59.69,v))
    for h in (67.04,72.61,78.16,84.53,89.10):
        for x in (-18.65,-14.17,-7.59,.019,7.63,14.21,18.65):
            check(clear(P,(x,-58.,h),(0.,1.,0.),58.) and clear(A,(x,-58.,h),(0.,1.,0.),58.),
                  "A standard nominal witness passes the real front loading corridor before seating")
            loadtest+=1
    check(Q["Ram"]["lo_mm"][2]-TRAVEL<min(seatgap)-3.9,"Broad press deforms a shell well below retaining flange")
    check(Q["Cup"]["hi_mm"][2]<Q["Seat"]["hi_mm"][2] and Q["Guide"]["hi_mm"][2]<Q["Palm"]["lo_mm"][2]-TRAVEL,
          "Guide and hand control remain clear at full stroke")
    vol=0.
    for i in range(21):
        z=6.43+(50.1-6.43)*(i+.5)/21.
        k=hit(C,.014,0.,z,(0.,1.,0.))
        vol+=math.pi*k*k*(50.1-6.43)/21./1000.
    return dict(parts=Q,through_drop_diameter_mm=round(2.*min(mouth),6),real_grounds_clear_rays=payload,
                physically_clear_load_tests=loadtest,geometric_ground_collector_ml=round(vol,5),
                guided_press_travel_mm=TRAVEL,shaft_min_radial_clearance_mm=round(min(guide),6),
                actual_nose_clearance_mm_min=round(min(stroke),6),cup_removal_radial_clearance_mm_min=round(min(skirt),6),
                fitted_flange_seat_height_mm=round(min(seatgap),6),ground_bin_floor_thickness_mm=round(min(floor),6))

def witness(before,mat,foil):
    if before:
        P=((15.66,65.67),(16.11,65.36),(17.81,65.58),(18.56,65.58),(18.66,65.79),
           (18.52,65.96),(17.56,66.01),(16.11,66.01),(15.78,66.52),
           (15.20,70.21),(14.60,74.74),(13.82,79.82),(13.02,84.51),(12.02,88.26),
           (10.53,89.22),(7.55,89.42),(0.,89.43))
        # A pole is allowed only as the final wall of an open foil-bearing
        # mock. Bridge back from the thin internal pole to the rolled lip.
        P=((0.,89.16),(6.65,89.16),(9.91,88.99),(11.62,88.36),(12.69,84.60),(13.46,79.90),
           (14.25,74.74),(14.88,70.17),(15.42,66.51))+P
        lathe(P,180).put("TMP spent aluminum capsule before inversion",mat)
        lathe(((0.,65.68),(9.72,65.69),(13.90,65.68),(15.60,65.68),(15.67,65.72),
               (15.56,65.83),(12.23,65.84),(0.,65.84)),144).put("TMP loaded wrinkled foil outline",foil)
    else:
        P=((0.,58.63),(5.29,58.69),(9.15,58.78),(12.42,59.02),(14.27,59.46),(15.08,60.09),
           (15.19,60.67),(15.21,62.06),(15.23,63.77),(15.24,64.62),(15.53,65.12),
           (16.19,65.53),(17.72,65.58),(18.53,65.58),(18.66,65.69),(18.54,65.86),
           (17.79,65.91),(16.22,65.93),(15.32,65.53),(15.08,65.01),(14.99,64.53),
           (14.96,63.83),(14.96,62.21),(14.93,61.06),(14.78,60.60),(13.43,60.46),
           (12.10,60.38),(9.42,60.20),(5.54,60.15),(0.,60.11))
        lathe(P,180).put("TMP separated aluminum retained above collector",mat)

def demonstration(view):
    alu=plain("TMP warm used aluminum capsule",(.511,.282,.137),.367)
    alu.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.81
    foil=plain("TMP darkened foil witness",(.416,.368,.316),.319)
    foil.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.90
    grounds=plain("TMP dark spent coffee",(.093,.048,.027),.735)
    if view=="detail":witness(True,alu,foil);return
    witness(False,alu,foil)
    lathe(((0.,6.54),(11.01,6.54),(17.51,6.61),(23.01,7.09),(23.19,7.65),(21.93,8.56),
           (19.08,9.93),(14.83,11.17),(8.68,12.77),(3.12,13.17),(0.,13.12)),144,
          lambda r,z,t:r+.28*math.cos(13*t)*ease(r/10.)).put("TMP damp loose coffee in catch cup",grounds)

SHOTS={
    "hero":((.001,.000,.084),(.136,-.229,.124),.278),
    "detail":((.001,-.005,.082),(.093,-.181,.080),.121),
    "use":((.001,-.002,.070),(.104,-.231,.122),.234),
    "clean":((.002,.000,.100),(.130,-.244,.146),.329),
}

def stage_pose(sc,view):
    if view=="detail":demonstration(view)
    if view=="use":
        for k in MOVES:
            ob=part(sc,k);ob.data.shape_keys.key_blocks[-1].value=1.
        demonstration(view)
    if view=="clean":
        for k in ROLES:
            if k not in ("Cup","Foot"):
                ob=part(sc,k);ob.matrix_world=Matrix.Translation((0.,0.,CLEAN*.001))@ob.matrix_world

def audit(out,mode,record=True):
    sc=load(out,mode)
    motion(sc)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h186-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H186 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.095,.079,.069),.834))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.175,-.179,.239),27.58,.177,.171,(1,.940,.859)),
        ((.193,.176,.241),23.88,.173,.198,(.908,.949,1)),
        ((.129,-.146,.115),5.63,.126,.156,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.003,-.007,.081))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.25
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h186-render-",dir=out) as tmpdir:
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
    print("H186 PNG SAVED",dest,flush=True)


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


# END H186 RECIPE
