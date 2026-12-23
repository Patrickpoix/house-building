"""H184 | 'Pine Hearth': countertop espresso knock box.
Original warm cobble enamel, shaded moss liner and actual lift-out
elastomer-clad impact bar. Two molded open-top side saddles support the
spindle below the shoulders while the large front portal passes a spent
puck. Continuous heavy base and removable nonslip ring. The portafilter
and grounds only stage use; no physical impact, hygiene or load claims.
https://www.breville.com/en-us/product/BEA501BSS0ZNA1
https://www.ecm.de/en/products/knock-box-m-drawer/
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

ASSET="H184"
N=480
ROLES=("Body","Spindle","Cushion","Foot")
MATS=("H184 warm cobble powder enamel","H184 moss mineral basin","H184 muted bronze bar spindle","H184 grippy dark forest elastomer")
YB=11.8
ZB=85.13
DROP=-26.9
LIFT=30.0
HOLDER_TOP=94.72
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
    cloud=.54*np.sin(t*(8.2*x-3.21*y))+.23*np.cos(t*(12.84*x+8.37*y))
    gran=.53*np.sin(t*(141.*x+223.17*y))+.31*np.cos(t*(281.10*x-216.25*y))
    pin=np.clip(.63*np.cos(t*(231.8*x-170.9*y))+.50*np.sin(t*(244.8*x+186.1*y))-.802,0.,1.)
    grain=.58*np.cos(t*(218.3*y+17.2*x+.113*cloud))+.26*np.sin(t*(412.2*y-6.1*x))
    def coated(name,col,rough,h,contrast,metal=0.,coat=.113):
        m=material(out,name,np.array(col,dtype=np.float32)*(1+contrast[...,None]),
                   rough,h,71.)
        s=m.node_tree.nodes["Principled BSDF"];s.inputs["Metallic"].default_value=metal
        s.inputs["Coat Weight"].default_value=coat;s.inputs["Coat Roughness"].default_value=.398
        return m
    cobble=coated(MATS[0],(.373,.243,.173),.437+.045*cloud+.043*gran,
                   .0097*(.46*gran+.28*pin),.12*cloud+.067*gran-.25*pin,.190,.148)
    moss=coated(MATS[1],(.095,.155,.117),.506+.044*grain+.047*gran,
                .0065*(.48*gran+.21*cloud),.095*cloud+.046*gran-.153*pin,.07,.17)
    brass=coated(MATS[2],(.365,.238,.131),.379+.045*grain+.036*cloud,
                .0043*(.68*grain+.12*gran),.065*grain+.071*cloud,.84,.18)
    rubber=coated(MATS[3],(.039,.064,.042),.643+.041*gran+.023*cloud,
                .0052*(.54*gran+.29*grain),.11*cloud+.043*gran-.16*pin,.02,.065)
    return cobble,moss,brass,rubber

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

def pebbled(rx,ry,t):
    p=3.26
    c,s=rad(1.,t)
    r=(abs(c/rx)**p+abs(s/ry)**p)**(-1./p)
    return c*r,s*r

def scallop(t):
    x,y=pebbled(64.39,57.7,t)
    j=abs(y-YB)
    notch=ease((12.6-j)/5.46)*ease((abs(x)-52.2)/7.)
    front=max(0.,-math.sin(t))
    return -27.51*front**4-25.80*notch+1.10*max(0.,math.sin(t))**2

def basin():
    P=((0.,0.,3.22),(12.12,10.44,3.22),(29.7,25.24,3.22),(46.58,39.27,3.22),
       (54.51,48.11,3.22),(57.09,50.57,3.22),(59.4,53.23,3.25),(60.53,54.82,3.45),
       (61.63,56.31,4.04),(62.39,57.11,4.82),(63.11,57.92,6.21),(63.65,58.58,8.36),
       (63.94,58.83,11.42),(64.27,59.09,17.16),(64.63,59.44,23.56),(65.07,59.82,31.12),
       (65.40,60.15,38.42),(65.67,60.42,45.11),(65.91,60.67,52.33),(66.13,60.97,60.52),
       (66.43,61.18,68.71),(66.72,61.41,77.21),(67.03,61.66,86.11),
       (67.22,61.89,92.46),(67.44,62.05,97.49),(67.52,62.11,100.22),
       (67.49,62.07,101.92),(67.35,61.91,103.35),(67.01,61.68,104.18),
       (66.63,61.31,104.64),(65.98,60.64,104.87),(65.23,59.93,104.98))
    R=((64.43,59.11,104.97),(63.83,58.49,104.79),(63.31,57.97,104.41),
       (62.95,57.63,103.79),(62.72,57.34,102.93),(62.61,57.26,101.29),
       (62.58,57.22,98.88),(62.52,57.14,94.97),(62.39,57.02,88.54),
       (62.11,56.77,80.07),(61.84,56.56,71.84),(61.51,56.34,65.41),
       (61.28,56.11,58.41),(60.97,55.86,51.62),(60.71,55.56,45.54),
       (60.47,55.21,38.51),(60.05,54.83,32.22),(59.51,54.30,26.11),
       (58.83,53.78,20.92),(58.01,53.02,17.03),(56.93,52.09,14.49),
       (55.49,50.71,12.63),(53.61,48.92,11.28),(51.51,46.96,10.48),
       (48.87,44.45,10.03),(45.93,41.69,9.72),(40.79,36.95,9.57),
       (31.87,28.71,9.55),(21.93,19.33,9.55),(11.22,10.41,9.55),(0.,0.,9.55))
    T=[t*math.tau/N for t in range(N)]
    def row(rx,ry,z):
        if not rx:return [(0.,0.,z)]
        w=ease((z-18.47)/85.1)
        return [(*pebbled(rx,ry,t),z+w*scallop(t)) for t in T]
    m=Mesh();m.add([row(*q) for q in P+R])
    return m,len(P)*N

def along_x(P,n,oy,oz,rubber=False,loop=False):
    m=Mesh();T=[i*math.tau/n for i in range(n)]
    def ring(x,r):
        if not r:return [(x,oy,oz)]
        def shape(t):
            q=r
            if rubber and r>7.6:
                u=ease((abs(x)-52.)/5.)
                q*=1.-(1.-u)*.012*math.cos(6*t+.24)
            return (x,oy+q*math.cos(t),oz+q*math.sin(t))
        return [shape(t) for t in T]
    m.add([ring(x,r) for x,r in P],loop)
    return m

def spindle():
    H=((0.,5.592),(9.64,5.592),(24.7,5.592),(39.70,5.592),(52.96,5.592),
       (55.73,5.593),(57.01,5.65),(57.90,5.693),(58.38,5.718),(60.19,5.755),
       (62.28,5.755),(65.82,5.755),(68.04,5.755),(68.70,5.755),(69.16,5.84),
       (69.54,6.31),(70.07,8.38),(70.45,9.22),(70.92,9.51),(71.49,9.39),
       (71.81,8.91),(71.98,8.09),(72.00,6.24),(71.98,5.84),(71.81,5.57),
       (71.66,5.10),(71.63,4.75),(71.69,4.40),(71.81,4.19),(72.09,3.70),
       (72.21,2.29),(72.28,0.))
    return along_x(tuple((-x,r) for x,r in reversed(H[1:]))+H,96,YB,ZB)

def pillow():
    H=((0.,9.38),(18.48,9.38),(29.51,9.37),(39.66,9.35),(46.23,9.30),(49.13,9.28),
       (51.14,9.23),(53.14,9.19),(54.75,9.11),(56.01,8.97),(56.77,8.73),
       (57.25,8.29),(57.52,7.75),(57.55,6.31),(57.47,6.07),(57.28,5.91),(56.91,5.861),
       (52.89,5.785),(39.54,5.785),(26.67,5.785),(12.75,5.785),(0.,5.785))
    i=H.index((57.55,6.31))
    P=tuple((-x,r) for x,r in reversed(H[:i+1]))+H[1:]+tuple((-x,r) for x,r in reversed(H[i+1:-1]))
    # The full mirrored bore crosses x=0 exactly once.
    return along_x(P,96,YB,ZB,True,True)

def resilient():
    Q=((60.02,54.39,.18),(59.96,54.34,.43),(59.97,54.33,.88),(60.17,54.49,1.48),
       (60.32,54.66,2.14),(60.20,54.59,2.65),(59.84,54.23,2.95),
       (59.34,53.71,3.105),(58.52,52.91,3.111),(57.28,51.51,3.11),
       (55.68,50.08,3.105),(54.93,49.34,2.93),(54.71,49.11,2.55),
       (54.69,49.10,1.82),(54.77,49.17,1.07),(55.09,49.49,.47),(55.57,50.03,.18),
       (56.30,50.85,.14),(57.30,51.73,.14),(58.92,53.31,.14),(59.62,54.04,.14))
    T=[j*math.tau/N for j in range(N)]
    m=Mesh();m.add([[(*pebbled(rx,ry,t),z) for t in T] for rx,ry,z in Q],True)
    return m

def product(root,out):
    c,g,b,r=pbr(root,out)
    m,i=basin()
    m.put("Body | real open catch cavity, lowered front and twin open-top axle saddles",c,
          lambda _,x,y,z,p,m:(.5+x*6.42+y*1.33+z*1.49,.5+y*6.21+z*6.21),interior=(g,i))
    spindle().put("Spindle | continuous turned bar with axle seats and outside retaining shoulders",b,
                  lambda _,x,y,z,p,m:(.5+x*6.37+z*2.21,.28+y*17.18+z*5.67))
    pillow().put("Cushion | cylindrical impact muffler with true end-to-end bore",r,
                 lambda _,x,y,z,p,m:(.50+x*6.66+z*1.40,.34+y*15.17+z*6.02))
    resilient().put("Foot | shaped one-piece molded counter contact ring",r,
                    lambda _,x,y,z,p,m:(.5+x*6.98+z*4.97,.5+y*7.47+z*6.37))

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
    print("H184 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==12 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Twelve packed 2K enamel, bronze and elastomer maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual embedded enamel, liner, metals and elastomer diffuse, roughness and normal")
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
    V={k:surface(part(sc,k)) for k in ROLES}
    T={k:v for k,(_,v) in V.items()}
    check(all(s["bodies"]==1 and s["euler"]==(0 if k in ("Cushion","Foot") else 2) for k,s in T.items()),
          "One closed catch body, one closed spindle, and two genuinely through rings")
    B,S,C,F=(V[k][0] for k in ROLES)
    U,D=(0.,0.,1.),(0.,0.,-1.)
    saddles=[];free=0;ends=[];impact=[];outer=[];food=[];seat=[]
    for j in range(2):
        k=-1. if j==0 else 1.
        for x in (63.79,64.51,65.23,65.89):
            for y in (YB-5.3,YB-2.4,YB+.06,YB+2.4,YB+5.3):
                h=116.-hit(B,k*x,y,116.,D)
                check(78.82<h<79.87,f"Real saddle floor, not the high lip: {h:.5f} at {x} {y}")
                check(clear(B,(k*x,y,h+.15),U,30.),"End spindle can be lifted through true open-top seat")
                saddles.append(h)
            for y in (YB-5.72,YB-4.2,YB-2.17,YB+.011,YB+2.17,YB+4.2,YB+5.72):
                steel=ZB-math.sqrt(5.755**2-(y-YB)**2)
                gap=steel-(116.-hit(B,k*x,y,116.,D))
                check(gap>.014,f"Actual ends do not interpenetrate their saddles: {gap:.5f} mm")
                ends.append(gap)
        for y in (YB-16.5,YB+16.5):
            h=116.-hit(B,64.89*k,y,116.,D)
            check(h>94.8,"High structural shoulders on both sides of each machined bar seat")
        x=58.70-hit(C,k*58.70,YB+7.2,ZB,(-k,0.,0.))
        check(57.1<x<57.68,"Real diameter-cushion terminates inboard of vessel edge")
        # At both sides the cap is well outside the global inlet wall.
        check(69.35<T["Spindle"]["hi_mm"][0]<72.35 and
              T["Body"]["hi_mm"][0]<67.62,"Outside retainer spans the rim without making the axle captive vertically")
        outer.append(x)
    for x in (-46.27,-37.8,-19.92,.061,19.92,37.8,46.27):
        for y in (-4.6,-2.4,0.,2.4,4.6):
            h=110.-hit(C,x,YB+y,110.,D)
            check(h>92.94,"Actual cushioned impact surface, not an unsupported painted stripe")
            impact.append(h)
        for a in (.047,.713,1.39,2.15,2.94,3.73,4.66,5.92):
            c,s=rad(1.,a);q=(0.,c,s)
            steel=hit(S,x,YB,ZB,q)
            bore=hit(C,x,YB,ZB,q)
            check(.175<bore-steel<.218,"Continuous bore fits the genuine steel axle")
    for a in (.073+j*math.tau/64 for j in range(64)):
        c,s=rad(1.,a)
        for r in (.087,11.6,20.11,27.5,28.37):
            p=(r*c,DROP+r*s,41.6)
            check(clear(B,p,U,72.) and clear(C,p,U,72.) and clear(S,p,U,72.),
                  f"Spent compressed espresso puck has a genuinely open drop path at {p}")
            free+=3
        x,y=pebbled(57.67,52.31,a)
        foot=7.-hit(F,x,y,7.,D)
        shell=2.15+hit(B,x,y,2.15,U)
        check(.080<shell-foot<.184,"Measured flat foot support with molded nonskid compression allowance")
        seat.append(shell-foot)
        r=23.17
        z=32.-hit(B,r*c,r*s,32.,D);d=1.+hit(B,r*c,r*s,1.,U)
        check(6.12<z-d<6.6,"Continuous rigid catch bottom")
        food.append(z-d)
    # Real interior area at sampled horizontal cuts; excludes the bar, as
    # this is the below-lip geometric storage estimate, not storage testing.
    cm=0.
    for j in range(24):
        z=9.56+(68.-9.56)*(j+.5)/24
        q=[hit(B,0.,0.,z,(*rad(1.,a*math.tau/48+.023),0.)) for a in range(48)]
        cm+=math.pi*sum(x*y for x,y in zip(q,q[1:]+q[:1]))/len(q)*(68.-9.56)/24./1000.
    check(517.<cm<968.,"Meaningful spent-puck receptacle volume below the low front rim")
    return dict(parts=T,open_saddle_count=2,real_saddle_floor_mm=[round(min(saddles),6),round(max(saddles),6)],
                end_pin_clearance_mm=[round(min(ends),6),round(max(ends),6)],
                actual_cushion_touch_height_mm_highest=round(max(impact),5),
                measured_food_catch_volume_ml_below_68mm=round(cm,4),axial_drop_no_hit_tests=free,spent_puck_witness_diameter_mm=56.74,
                cup_base_thickness_mm=[round(min(food),5),round(max(food),5)],
                foot_support_gap_mm=[round(min(seat),6),round(max(seat),6)])

def round_prop(P,mat,name,x0=0.,y0=0.,z0=0.,upside=False,n=192):
    m=Mesh();Q=[]
    for r,z in P:
        z=z0+(-z if upside else z)
        Q.append([(x0,y0,z)] if not r else [(x0+r*math.cos(t),y0+r*math.sin(t),z) for t in
                                             (j*math.tau/n for j in range(n))])
    m.add(Q);return m.put(name,mat)

def portafilter(metal,wood):
    CY=YB-31.92
    round_prop(((0.,5.51),(21.79,5.51),(25.93,5.78),(27.68,7.01),(29.04,8.89),
                (30.31,13.04),(31.15,19.30),(31.40,26.02),(31.89,28.23),(32.48,28.73),
                (32.67,29.39),(32.52,29.91),(31.8,30.08),(30.35,30.08),(29.71,29.85),
                (29.36,29.25),(29.28,26.27),(29.12,21.06),(28.75,15.01),(27.57,10.64),
                (24.77,9.31),(17.99,9.21),(0.,9.21)),metal,"TMP inverted espresso portafilter bowl",
               0.,CY,HOLDER_TOP+30.08,True)
    phi=-.51;c,s=rad(1.,phi)
    arm=along_x(((29.7,3.7),(31.37,5.27),(34.13,5.58),(39.41,5.60),(44.44,5.61),(51.20,5.62)),48,0.,0.)
    grip=along_x(((49.08,6.73),(51.12,7.91),(56.72,8.51),(62.82,8.74),(70.82,9.09),
                 (79.82,9.48),(87.12,9.62),(92.02,9.57),(96.13,9.18),(98.8,8.33),
                 (99.99,6.47),(100.46,2.62),(100.52,0.)),60,0.,0.)
    for m,z,M,title in ((arm,108.78,metal,"TMP steel portafilter extension"),
                        (grip,109.18,wood,"TMP dark cherry portafilter handle")):
        m.v=[(x*c-y*s,CY+x*s+y*c,z+h+.0273*x) for x,y,h in m.v]
        m.put(title,M)

def spent(mat,x0,y0,z0,r0,tag):
    m=Mesh();Q=[]
    for r,z in ((0.,.01),(r0*.66,.01),(r0*.97,.36),(r0,1.41),(r0*.994,4.83),
                (r0*.958,6.08),(r0*.843,6.43),(r0*.62,6.39),(r0*.41,6.15),(0.,6.30)):
        P=[]
        for a in (j*math.tau/216 for j in range(216)):
            a0=a+.71*tag
            t=.72*math.cos(19*a0)+.41*math.cos(27.*a0)+.59*math.cos(6.*a0)
            rr=r+t*.29*ease(r/r0)
            p,q=rad(rr,a)
            h=.57*math.sin(11*a0)*ease(r/r0)
            P.append((x0+p,y0+q,z0+z+h))
        Q.append(P if r else [(x0,y0,z0+z)])
    m.add(Q)
    m.put(f"TMP spent coffee puck {tag}",mat)

def use_stage():
    coat=plain("TMP cool dark brushed steel",(.285,.303,.304),.376)
    S=coat.node_tree.nodes["Principled BSDF"];S.inputs["Metallic"].default_value=.941
    wood=plain("TMP calm deep roasted cherry",(.102,.051,.037),.461)
    coffee=plain("TMP dark coffee particles",(.100,.044,.024),.717)
    for mat,n,k in ((wood,117.,.221),(coffee,125.,.622)):
        t=mat.node_tree
        R=t.nodes.new("ShaderNodeTexNoise");R.inputs["Scale"].default_value=n
        s=t.nodes.new("ShaderNodeBump");s.inputs["Strength"].default_value=k
        s.inputs["Distance"].default_value=.00039
        t.links.new(R.outputs["Fac"],s.inputs["Height"]);t.links.new(s.outputs["Normal"],t.nodes["Principled BSDF"].inputs["Normal"])
    portafilter(coat,wood)
    spent(coffee,-.21,DROP+.09,44.26,27.84,1)
    spent(coffee,-22.4,1.31,10.07,24.12,2)
    spent(coffee,25.36,8.98,10.08,22.51,3)

SHOTS={
    "hero":((.000,.000,.050),(.144,-.212,.193),.257),
    "detail":((.050,.010,.086),(.134,-.146,.144),.093),
    "use":((.013,-.005,.064),(.163,-.213,.227),.279),
    "lift":((.002,.000,.063),(.151,-.236,.170),.283),
}

def stage_pose(sc,view):
    if view=="use":use_stage()
    elif view=="lift":
        for k in ("Spindle","Cushion"):
            o=part(sc,k);o.matrix_world=Matrix.Translation((0.,0.,.001*LIFT))@o.matrix_world

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h184-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H184 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.061,.062,.051),.854))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.174,-.197,.232),25.12,.184,.144,(1,.940,.859)),
        ((.182,.148,.245),19.42,.175,.170,(.908,.949,1)),
        ((.121,-.165,.123),5.3,.133,.144,(1,.954,.903))):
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
    scene.view_settings.exposure=-1.28
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h184-render-",dir=out) as tmpdir:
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
    print("H184 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use","lift"),nargs="?",default="hero")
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


# END H184 RECIPE
