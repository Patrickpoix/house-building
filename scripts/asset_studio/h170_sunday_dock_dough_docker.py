"""H170 | 'Sunday Dock': rotary pastry and pizza dough docker.
One original compact navy food-prep roller with seven staggered lanes,
seventy blunt docking pegs and real blind sockets, plus turned beech grip
and satin bronze U-yoke. Vents dough; it does not slice or flatten.
The board and docked pastry are temporary image witnesses.
https://matferbourgeatusa.com/product/matfer-bourgeat-roller-docker/
https://kha.com.au/kitchenware/pizzaware/kh-amore-dough-docker/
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

ASSET="H170"
R=13.66
AXLE=20.18
HX=tuple(16.*i for i in range(-3,4))
N=200
LANES=10
SPAN=56.0
WOOD_AXIS=34.84
ROLES=("Drum","Pins","Axle","Bushings","Fork","Ferrule","Grip")
MATS=("H170 satin stainless steel","H170 oiled warm beech","H170 light bronze","H170 slate blue satin polymer")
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
    t=math.tau
    cloud=.54*np.cos(t*(4.37*x-4.92*y))+.29*np.sin(t*(8.18*x+7.21*y))
    scratch=.56*np.sin(t*(389*x+2.76*y+.26*cloud))+.31*np.cos(t*(609*x+5.34*y))
    fleck=.49*np.sin(t*(257*x-181*y))+.27*np.cos(t*(349*x+283*y))
    g=.54*np.sin(t*(46.32*x+3.17*y+.44*cloud))+.30*np.sin(t*(98.7*x+7.42*y))
    pores=(.5+.5*np.cos(t*(172*x+25.1*y+.46*g)))**12
    metal=material(out,MATS[0],np.array((.453,.470,.477),dtype=np.float32)*
                   (1+(.065*cloud+.046*scratch+.022*fleck)[...,None]),
                   .351+.037*scratch+.021*cloud,.009*(.52*scratch+.19*fleck),90.)
    metal.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.87
    wood=material(out,MATS[1],np.array((.432,.217,.103),dtype=np.float32)*
                  (1+(.181*cloud+.175*g-.106*pores+.024*fleck)[...,None]),
                  .452+.039*g+.046*pores,.014*(.48*g-.26*pores+.15*fleck),86.)
    wood.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.14
    dark=plain(MATS[2],(.325,.205,.089),.396)
    dark.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.75
    blue=plain(MATS[3],(.087,.147,.188),.395)
    glaze=blue.node_tree.nodes["Principled BSDF"]
    glaze.inputs["Coat Weight"].default_value=.23
    glaze.inputs["Coat Roughness"].default_value=.38
    return metal,wood,dark,blue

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
        uv=me.uv_layers.new(name="Satin steel and oiled beech UV")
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












def ring_x(x,y,z,r,s=None,n=100):
    return [(x,y+r*math.cos(t),z+(r if s is None else s)*math.sin(t))
             for t in (i*math.tau/n for i in range(n))] if r else [(x,y,z)]

def ring_y(y,x,z,u,v,power=.78,n=128):
    return [(x+u*math.copysign(abs(math.cos(t))**power,math.cos(t)),y,
             z+v*math.copysign(abs(math.sin(t))**power,math.sin(t))) for t in
            (i*math.tau/n for i in range(n))] if u else [(x,y,z)]

def polar(x,r,t):
    return (x,r*math.cos(t),AXLE+r*math.sin(t))

def positions():
    for j,c in enumerate(HX):
        for k in range(LANES):
            ix=(k*(N//LANES)+(N//LANES//2)*(j%2))%N
            yield j,k,c,ix,ix*math.tau/N

def shift_pivot(ob):
    if ob is not None:
        ob.data.transform(Matrix.Translation((0.,0.,-.001*AXLE)))
        ob.location=(0.,0.,.001*AXLE)

def drum(slate):
    m=Mesh(); cache={}
    step=N//LANES
    def idx(x,i):
        key=(round(x,8),i%N)
        if key not in cache:
            cache[key]=m.loop([polar(key[0],R,key[1]*math.tau/N)])[0]
        return cache[key]
    for j,k,c,ang,t0 in positions():
        lo,hi=c-8.,c+8.
        i0,i1=ang-step//2,ang+step//2
        line=tuple(lo+.8*l for l in range(1,20))
        P=[(lo,i) for i in range(i0,i1+1)]+[(x,i1) for x in line]
        P+=[(hi,i) for i in range(i1,i0-1,-1)]+[(x,i0) for x in reversed(line)]
        A=[idx(x,i) for x,i in P]
        T=[math.atan2(x-c,(i-ang)*math.tau*R/N) for x,i in P]
        Q=[A]
        for r,a in ((R,1.84),(R-.255,1.69),(R-1.40,1.69),(R-1.59,1.52)):
            Q.append(m.loop([polar(c+a*math.sin(t),r,t0+a*math.cos(t)/R) for t in T]))
        Q.append(m.loop([polar(c,R-1.60,t0)]))
        for a,b in zip(Q,Q[1:]):m.join(a,b)
    L=tuple(idx(SPAN,i) for i in range(N));U=tuple(idx(-SPAN,i) for i in range(N))
    Q=[L]
    for x,r in ((56.8,13.57),(57.75,13.23),(58.29,12.68),(58.47,12.08),(58.47,5.35),
                (58.34,4.39),(57.70,3.81),(56.81,3.74),(-56.81,3.74),(-57.70,3.81),
                (-58.34,4.39),(-58.47,5.35),(-58.47,12.08),(-58.29,12.68),(-57.75,13.23),(-56.8,13.57)):
        Q.append(m.loop(ring_x(x,0.,AXLE,r,n=N)))
    Q.append(U)
    for a,b in zip(Q,Q[1:]):m.join(a,b)
    shift_pivot(m.put("Drum | seventy actual blind wells and open centre journal",slate,
                      lambda _,x,y,z,p,me:(.47+6.20*x+7.22*y,.51+8.05*z+4.52*y)))

def pins(steel):
    m=Mesh()
    for j,k,c,i,th in positions():
        Q=[]
        for rr,d in ((R-1.31,0.),(R-1.31,1.38),(R-1.22,1.49),(R+.34,1.50),
                     (R+.62,1.56),(R+.82,1.55),(R+1.15,1.33),(R+5.32,1.07),
                     (R+5.90,.96),(R+6.29,.69),(AXLE,.31),(AXLE,0.)):
            if not d:Q.append([polar(c,rr,th)]);continue
            Q.append([(c+d*math.sin(t),rr*math.cos(th)-d*math.cos(t)*math.sin(th),
                       AXLE+rr*math.sin(th)+d*math.cos(t)*math.cos(th))
                      for t in (i*math.tau/36 for i in range(36))])
        m.add(Q)
    shift_pivot(m.put("Pins | seventy smooth rounded stainless pastry pegs",steel))
def axle(steel,bronze):
    m=Mesh()
    S=((-70.92,0.),(-70.92,3.17),(-70.59,4.87),(-70.12,5.61),(-69.5,5.88),(-68.48,5.77),
       (-67.18,5.19),(-66.51,4.99),(-66.43,4.30),(-66.02,3.37),(-55.8,3.37),(-54.61,3.322),
       (54.61,3.322),(55.8,3.37),(66.02,3.37),(66.43,4.30),(66.51,4.99),(67.18,5.19),
       (68.48,5.77),(69.5,5.88),(70.12,5.61),(70.59,4.87),(70.92,3.17),(70.92,0.))
    m.add([ring_x(x,0.,AXLE,r) for x,r in S])
    m.put("Axle | through spindle with rounded flush end buttons",steel)
    m=Mesh()
    S=((58.70,3.55),(58.70,4.29),(58.91,4.51),(60.38,4.53),(60.38,5.71),
       (60.86,6.79),(61.58,7.43),(64.44,7.38),(65.57,6.83),(66.14,5.52),
       (66.18,4.21),(65.95,3.55))
    for sg in (-1.,1.):
        m.add([ring_x(sg*x,0.,AXLE,r) for x,r in (S if sg>0. else S[::-1])],close=True)
    m.put("Bushings | two flanged collars isolate stationary fork from roll",bronze)

def fork(bronze):
    m=Mesh()
    S=((63.62,1.54,20.39,3.00,5.56),(63.43,5.76,21.56,3.33,5.23),
       (62.78,12.36,23.47,3.18,4.60),(61.34,19.27,25.76,2.72,3.82),
       (58.37,26.05,27.94,2.38,3.34),(53.13,33.13,29.17,2.27,3.28),
       (46.02,40.79,30.85,2.21,3.33),(37.87,48.70,32.12,2.30,3.37),
       (28.18,56.37,33.34,2.41,3.26),(18.20,62.73,34.07,2.55,3.28),
       (9.34,68.57,34.57,2.41,3.24),(4.02,72.63,34.84,2.13,2.62),
       (3.10,75.62,34.84,1.94,2.38))
    for side in (-1.,1.):
        Q=[]
        for i,(x,y,z,r,h) in enumerate(S):
            a,b=S[max(0,i-1)],S[min(len(S)-1,i+1)]
            dx=side*(b[0]-a[0]);dy=b[1]-a[1];D=math.hypot(dx,dy)
            Q.append([(side*x+dy/D*r*math.cos(t),y-dx/D*r*math.cos(t),z+h*math.sin(t))
                      for t in (k*math.tau/100 for k in range(100))])
        m.add(Q)
    m.put("Fork | twin cushioned bronze arms approach side journals",bronze)

def grip(wood,bronze):
    m=Mesh()
    # continuous stepped socket and ferrule at the base of the beech handle
    S=((69.40,0.,WOOD_AXIS,6.11,4.40),(70.25,0.,WOOD_AXIS,7.28,5.22),
       (74.12,0.,WOOD_AXIS,8.15,6.34),(78.49,0.,34.96,9.47,6.42),
       (82.12,0.,35.29,9.90,6.51),(83.25,0.,35.47,9.42,6.02),
       (83.25,0.,WOOD_AXIS,5.00,3.28),(76.71,0.,WOOD_AXIS,4.94,3.28),
       (69.40,0.,WOOD_AXIS,4.51,3.37))
    # A soft external sleeve with real hollow nose and fitted internal stay.
    m.add([ring_y(*q) for q in S],close=True)
    m.put("Ferrule | bronze throat with true two-arm recess",bronze)
    m=Mesh()
    S=((73.32,0.,WOOD_AXIS,4.36,2.93,.83),(75.41,0.,WOOD_AXIS,4.71,3.00,.83),
       (81.47,0.,WOOD_AXIS,4.72,3.04,.83),(83.41,0.,WOOD_AXIS,4.72,3.06,.81),
       (83.41,0.,35.37,9.20,5.92,.78),(84.51,0.,35.45,10.04,6.50,.72),
       (88.08,0.,35.83,11.79,7.43,.73),(94.58,0.,36.40,13.95,8.31,.73),
       (104.24,0.,36.70,14.37,8.28,.77),(115.33,0.,37.13,14.31,8.12,.81),
       (127.01,0.,37.77,14.13,8.43,.80),(141.25,0.,38.12,14.31,8.64,.77),
       (153.78,0.,38.73,13.27,8.37,.76),(163.42,0.,39.01,11.42,7.72,.79),
       (170.61,0.,39.44,8.90,6.66,.82),(174.31,0.,39.57,5.72,4.80,.85),
       (175.92,0.,39.64,2.84,2.31,.90),(176.44,0.,39.65,0.,0.,1.))
    m.add([ring_y(*q) for q in S])
    m.put("Grip | comfortable full beech profile and inset throat tenon",wood,
          lambda _,x,y,z,p,me:(.48+19.2*x+7.72*z,.16+3.64*y))

def product(root,out):
    steel,wood,bronze,slate=pbr(root,out)
    drum(slate);pins(steel);axle(steel,bronze);fork(bronze);grip(wood,bronze)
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
    print("H170 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K satin steel and beech maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS[:2]]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual radial satin and beech microtexture inputs")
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
def xyz(ob):
    return [tuple((ob.matrix_world@v.co)*1000.) for v in ob.data.vertices]

def fit(sc):
    D={k:surface(part(sc,k)) for k in ROLES}
    for k,(_,s) in D.items():
        e={"Pins":2*len(HX)*LANES,"Axle":2,"Grip":2,"Fork":4}.get(k,0)
        parts={"Pins":len(HX)*LANES,"Fork":2,"Bushings":2}.get(k,1)
        check(s["bodies"]==parts and s["euler"]==e,
              f"{k} topology: {s['bodies']} / {s['euler']}")
    A,B,C,U,F,T,W=[D[k][0] for k in ("Drum","Pins","Axle","Bushings","Fork","Ferrule","Grip")]
    for k in ("Drum","Pins"):
        x,y,z=part(sc,k).matrix_world.translation
        check(abs(x)*1000.<.004 and abs(y)*1000.<.004 and abs(z*1000.-AXLE)<.004,
              "Both roller parts rotate around the actual axle")
    check(clear(A,(-66.,.07,AXLE+.02),(1,0,0),132.),"Continuous through bore on roller")
    shaftdiff=[]
    for x in (-54.,-31.,.137,19.81,42.23,56.48):
        for j in range(16):
            t=(j+.132)*math.tau/16
            c,s=math.cos(t),math.sin(t)
            r=hit(A,x,0.,AXLE,(0,c,s));v=hit(C,x,0.,AXLE,(0,c,s))
            check(r-v>.36 and 3.735<r<3.745,"Actual rotating sleeve fits around the steel axle")
            shaftdiff.append(r-v)
    bearing=[]
    for x in (-64.9,-61.79,61.79,64.9):
        for j in range(16):
            a=(j+.116)*math.tau/16
            u=(0,math.cos(a),math.sin(a))
            gap=hit(U,x,0.,AXLE,u)-hit(C,x,0.,AXLE,u)
            check(.176<gap<.184,"True side bushing pair around axle")
            bearing.append(gap)
    axial=D["Bushings"][1]["hi_mm"][0]-D["Drum"][1]["hi_mm"][0]
    x0=hit(U,58.49,4.11,AXLE+.09,(1,0,0))+58.49
    end=D["Drum"][1]["hi_mm"][0]
    check(.219<x0-end<.240 and 7.68<axial<7.75,"Roller caps are axially clear of fixed flanged bushes")
    depths=[];tips=[];peg_gaps=[]
    for j,k,x,i,t in positions():
        c,s=math.cos(t),math.sin(t)
        u=(0.,-c,-s)
        z0=AXLE+23.*s
        b=23.-hit(A,x,23.*c,z0,u)
        p=23.-hit(B,x,23.*c,z0,u)
        check(abs(b-(R-1.60))<.024 and abs(p-AXLE)<.02,"Actual blind socket floor and working round peg")
        db=hit(A,x,(R-.63)*c,AXLE+(R-.63)*s,(1,0,0))
        dp=hit(B,x,(R-.63)*c,AXLE+(R-.63)*s,(1,0,0))
        check(abs(db-1.69)<.020 and .176<db-dp<.212,"Pin stem fits drilled receiving pocket")
        depths.append(R-b);tips.append(p-R);peg_gaps.append(db-dp)
    # Moving drum and pin tips cannot touch the side of either fork throughout a turn.
    Pin=xyz(part(sc,"Pins"))
    far=max(abs(x) for x,y,z in Pin)
    stationary=xyz(part(sc,"Fork"))
    drum_reach=min(abs(x) for x,y,z in stationary if math.hypot(y,z-AXLE)<R+.2)
    peg_reach=min(abs(x) for x,y,z in stationary if math.hypot(y,z-AXLE)<AXLE+.2)
    check(far<49.6 and drum_reach>D["Drum"][1]["hi_mm"][0]+.78 and peg_reach>far+8.,
          "Separate true motion envelopes clear both stationary arms")
    roll_pitch=R*math.tau/LANES
    check(abs(roll_pitch-8.5827)<.02 and len(set(HX))==7,"Seven physically offset bands of dough impressions")
    check(clear(T,(.11,68.39,WOOD_AXIS+.10),(0,1,0),15.2),"True hollow ferrule")
    m=21.-hit(W,21.,80.61,WOOD_AXIS+.14,(-1,0,0))
    r=hit(T,0.,80.61,WOOD_AXIS+.14,(1,0,0))
    check(.20<r-m<.31,"Hidden wood tenon fits the bronze sleeve")
    return dict(true_socket_count=len(depths),mechanical_drum_dimensions_mm=[round(2*end,4),round(2*R,4)],
                blind_socket_depth_mm=round(min(depths),5),pin_stem_min_radial_play_mm=round(min(peg_gaps),5),
                pin_extension_mm=round(min(tips),5),journal_radial_play_min_mm=round(min(shaftdiff),5),
                bronze_bushing_radial_play_mm=round(min(bearing),5),
                axial_end_clearance_mm=round(x0-end,5),fork_drum_envelope_clearance_mm=round(drum_reach-end,5),
                fork_peg_envelope_clearance_mm=round(peg_reach-far,5),kitchen_docking_track_pitch_mm=[16.0,round(roll_pitch,5)],
                stagger_between_lanes_mm=round(roll_pitch*.5,5),parts={k:v for k,(_,v) in D.items()})
def docked_sheet(mat):
    m=Mesh();cache={}
    tracks=R*math.tau/LANES
    X=(-85.,-56.,-40.,-24.,-8.,8.,24.,40.,56.,85.)
    Y=(-92.,-81.)+tuple(-76.+tracks*j for j in range(10))+(21.,37.,55.1)
    S=8
    def scale(y):
        a=min(1.,max(abs(y-(-15.))/77.,0.))
        return 1.-.102*a**5+.013*math.sin(.055*y)
    def point(x,y,z):
        return (x*scale(y),y+.017*x*math.sin(y*.119),z)
    def top(x,y):
        return 5.59+.14*math.sin(x*.094+y*.093)+.095*math.cos(x*.26-y*.13)
    def idx(x,y):
        k=(round(x,8),round(y,8))
        if k not in cache:cache[k]=m.loop([point(*k,top(*k))])[0]
        return cache[k]
    def samples(a,b,c,d):
        return ([(a+i*(b-a)/S,c) for i in range(S)]+[(b,c+i*(d-c)/S) for i in range(S)]
                +[(b-i*(b-a)/S,d) for i in range(S)]+[(a,d-i*(d-c)/S) for i in range(S)])
    for i,(a,b) in enumerate(zip(X,X[1:])):
        for j,(c,d) in enumerate(zip(Y,Y[1:])):
            P=samples(a,b,c,d)
            edge=[idx(x,y) for x,y in P]
            x0=.5*(a+b)
            if 1<=i<=7 and 2<=j<=8:
                y0=.5*(c+d)+(.247 if i%2 else -.247)*tracks
                ts=[math.atan2(y-y0,x-x0) for x,y in P]
                rings=[edge]
                for r,h in ((1.49,.023),(1.15,-.50),(.83,-2.48),(.34,-3.19)):
                    rings.append(m.loop([point(x0+r*math.cos(t),y0+r*math.sin(t),top(x0,y0)+h) for t in ts]))
                rings.append(m.loop([point(x0,y0,top(x0,y0)-3.25)]))
                for A,B in zip(rings,rings[1:]):m.join(A,B)
            else:
                y0=.5*(c+d)
                m.join(edge,m.loop([point(x0,y0,top(x0,y0))]))
    w=[]
    for a,b in zip(X,X[1:]):w.extend((a+(b-a)*j/S,Y[0]) for j in range(S))
    for a,b in zip(Y,Y[1:]):w.extend((X[-1],a+(b-a)*j/S) for j in range(S))
    for a,b in zip(X[:0:-1],X[-2::-1]):w.extend((a+(b-a)*j/S,Y[-1]) for j in range(S))
    for a,b in zip(Y[:0:-1],Y[-2::-1]):w.extend((X[0],a+(b-a)*j/S) for j in range(S))
    sides=[[idx(x,y) for x,y in w]]
    for s,z in ((1.007,3.77),(1.009,1.37),(.984,.21)):
        sides.append(m.loop([point(x*s,y*s,z) for x,y in w]))
    for A,B in zip(sides,sides[1:]):m.join(B,A)
    m.join(m.loop([(0.,-16.,.21)]),sides[-1])
    m.put("TMP hand-rolled pastry with 49 real staggered docking dimples",mat)

def board(mat):
    m=Mesh();L=[]
    for z,r in ((-11.9,0.),(-11.9,.96),(-11.2,.985),(-8.9,1.),(-2.1,1.),(-.63,.984),(0.,.970),(0.,0.)):
        L.append([(127.6*r*math.copysign(abs(math.cos(t))**.57,math.cos(t)),
                   -19.9+100.8*r*math.copysign(abs(math.sin(t))**.57,math.sin(t)),z)
                  for t in (i*math.tau/188 for i in range(188))] if r else [(0.,-19.9,z)])
    m.add(L)
    m.put("TMP oiled board under raw pastry",mat)

SHOTS={
    "hero":((.000,.058,.022),(.130,-.200,.207),.238),
    "detail":((.000,.012,.019),(.118,-.113,.187),.156),
    "use":((.004,.029,.020),(.125,-.192,.279),.387),
}

def rest_pose(A,B):
    def height(vertices,t):
        c,s=math.cos(t),math.sin(t)
        return min(y*s+z*c for x,y,z in vertices)
    low,high=-.39,.15
    check(height(A,low)>height(B,low) and height(A,high)<height(B,high),"Two true stable stage supports")
    for _ in range(40):
        mid=.5*(low+high)
        if height(A,mid)>height(B,mid):low=mid
        else:high=mid
    mid=.5*(low+high)
    check(abs(height(A,mid)-height(B,mid))<1.e-8,"Stage contacts settle flush")
    return mid,-height(A,mid)

def stage_pose(sc,view):
    if view=="use":
        T=Matrix.Translation((0.,.012,.00164))
        for k in ROLES:
            o=part(sc,k)
            o.matrix_world=(T@o.matrix_world@Matrix.Rotation(math.pi/10,4,"X")
                            if k in ("Drum","Pins") else T@o.matrix_world)
        wood=plain("TMP laid smoked oak prep surface",(.172,.081,.043),.74)
        dough=plain("TMP raw pastry honey-light color",(.506,.355,.215),.84)
        n=dough.node_tree.nodes;l=dough.node_tree.links
        noise=n.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=91.
        b=n.new("ShaderNodeBump");b.inputs["Strength"].default_value=.43;b.inputs["Distance"].default_value=.00024
        l.new(noise.outputs["Fac"],b.inputs["Height"])
        l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
        board(wood);docked_sheet(dough)
        return
    def cloud(roles):
        return [tuple(ob.matrix_world@v.co) for k in roles for ob in (part(sc,k),) for v in ob.data.vertices]
    front=cloud(ROLES[:-1]);back=cloud(ROLES[-1:])
    a,z=rest_pose(front,back)
    T=Matrix.Translation((0.,0.,z+.00005))@Matrix.Rotation(a,4,"X")
    for k in ROLES:
        o=part(sc,k);o.matrix_world=T@o.matrix_world

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h170-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H170 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.01215 if view=="use" else -.00011
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary warm charcoal putty counter",(.101,.075,.063),.83))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.168,-.148,.249),24.5,.239,.165,(1,.943,.862)),
        ((.181,.184,.225),18.8,.170,.120,(.899,.944,1)),
        ((.184,-.066,.134),6.4,.091,.155,(1,.957,.904))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.009,.050,.023))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.04
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h170-render-",dir=out) as tmpdir:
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
    print("H170 PNG SAVED",dest,flush=True)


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


# END H170 RECIPE
