"""H199 | 'Dusk Saddle': original under-shelf inverted stemware rail.
Two flared formed side rails, genuine ledges under the glass feet,
separate quiet liners, round open fastener mounts and cushioned stop.
One model only; the shelf and both stemmed glasses are temporary
use-view witnesses. Geometric validation, not a load or safety rating.
Type reference only (not modeled from manufacturer dimensions):
https://www.emuca.com/uk/kitchen/storage-kitchens/supra-accessories/1-line-glass-holder-89300
https://www.jkadams.com/products/under-cabinet-stemware-rack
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

ASSET="H199"
MATS=("H199 muted toasted champagne steel","H199 quarter sawn walnut cheeks","H199 warm brown soft rim pads")
ROLES=("Rail","Liners","Mounts","Screws","Stop","Bumper")
N=112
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
    a=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=a[None,:],a[:,None];t=math.tau
    swamp=.55*np.sin(t*(4.52*x-2.11*y))+.29*np.cos(t*(11.75*x+9.11*y))
    grain=.56*np.sin(t*(42.53*x+2.33*y+.32*swamp))+.29*np.cos(t*(122.2*x-8.35*y+.72*swamp))
    metal=.53*np.cos(t*(143.11*y+9.35*x+.27*swamp))+.27*np.sin(t*(321.47*y+4.21*x))
    rubber=.68*np.sin(t*(149.1*x+285.3*y))+.27*np.cos(t*(275.2*x-137.5*y))
    def mk(i,k,r,h,density,mtl=0.):
        g=material(out,MATS[i],np.array(k,dtype=np.float32)*(1.+density[...,None]),r,h,38.)
        sh=g.node_tree.nodes["Principled BSDF"]
        sh.inputs["Metallic"].default_value=mtl
        sh.inputs["Coat Weight"].default_value=.137
        return g
    wood=mk(1,(.321,.172,.090),.431+.059*grain+.041*swamp,.0098*(.66*grain+.24*swamp),.18*swamp+.147*grain)
    bronze=mk(0,(.423,.293,.189),.318+.076*metal+.045*swamp,.0094*(.87*metal+.12*swamp),.118*metal+.04*swamp,.918)
    soft=mk(2,(.067,.048,.039),.538+.05*rubber+.03*swamp,.0076*(.75*rubber+.2*swamp),.089*swamp+.076*rubber)
    return bronze,wood,soft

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
            bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
            b.to_mesh(me)
        finally:
            b.free()
        ob=bpy.data.objects.new(me.name,me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

def polar(x,y,z,rx,ry,n=N,w=0.,p=1.):
    if not rx:return [(x,y,z)]
    def ring(a):
        c=math.cos(a);d=math.sin(a);b=1.+w*math.cos(22.*a)
        return x+rx*b*math.copysign(abs(c)**p,c),y+ry*b*math.copysign(abs(d)**p,d),z
    return [ring(k*math.tau/n) for k in range(n)]

def ear(P):
    # Actual concave section capping. No export-dependent fan triangulation.
    def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
    ids=list(range(len(P)));Q=[]
    while len(ids)>3:
        for j,c in enumerate(ids):
            a,b=ids[j-1],ids[(j+1)%len(ids)]
            s,t,u=P[a],P[c],P[b]
            if cross(s,t,u)<1.e-9:continue
            if any(cross(s,t,P[k])>-1.e-9 and cross(t,u,P[k])>-1.e-9 and cross(u,s,P[k])>-1.e-9
                   for k in ids if k not in (a,b,c)):continue
            Q.append((a,c,b));ids.pop(j);break
        else:raise RuntimeError("Could not triangulate solid lip")
    Q.append(tuple(ids))
    return Q

def section_rail():
    section=((.0,2.66),(.11,.93),(.61,.33),(1.67,.05),(5.11,0.),
     (11.7,0.),(17.14,.35),(20.97,.52),(22.71,1.26),(23.78,2.83),
     (23.89,5.43),(23.88,18.11),(23.51,22.1),(22.77,24.07),
     (21.72,24.83),(19.64,24.93),(18.12,24.54),(17.23,23.62),
     (16.91,20.18),(16.8,12.28),(16.89,8.22),(16.17,5.05),
     (15.36,4.03),(12.13,3.85),(7.77,3.81),(2.11,3.82),(.68,3.67),(.16,3.14))
    section=tuple((u+12.*max(0.,min(1.,(u-12.13)/4.5)),z) for u,z in section)
    yrows=(
      (-147.62,36.53,.55),(-146.81,36.28,.71),(-144.4,35.13,.83),(-141.62,32.7,.91),
      (-137.21,28.78,.96),(-132.24,24.73,.989),(-126.6,21.1,1.),
      (-119.05,17.44,1.),(-111.38,15.41,1.),(-103.3,14.44,1.),
      (-90.54,14.07,1.),(-66.07,14.01,1.),(-15.1,14.02,1.),(49.45,14.04,1.),
      (90.72,14.09,1.),(109.94,14.11,1.),(122.75,14.23,1.),
      (129.33,14.57,.981),(132.17,14.87,.962),(134.42,15.29,.896),(135.04,15.37,.822))
    C=ear(section);m=Mesh()
    for side in (-1.,1.):
        loops=[m.loop([(side*(x0+.0030*(y+5.)+u*s),y,z+.08*s) for u,z in section])
               for y,x0,s in (yrows if side<0. else yrows[::-1])]
        for a,b in zip(loops,loops[1:]):m.join(a,b)
        for end,w in ((loops[0],True),(loops[-1],False)):
            for f in C:
                m.flat.add(len(m.f));m.f.append(tuple(end[i] for i in (f[::-1] if w else f)))
    return m

def liners():
    m=Mesh()
    for g in (-1,1):
        m.add([polar(g*x,y,z,rx,ry,144,p=.66) for z,x,y,rx,ry in (
           (3.63,22.49,4.3,0,0),(3.64,22.49,4.3,6.4,108.91),
           (3.81,22.48,4.3,6.86,111.32),(4.11,22.46,4.31,7.03,112.67),
           (4.59,22.45,4.34,6.87,112.43),(4.78,22.46,4.34,6.59,111.57),
           (4.88,22.45,4.34,5.41,107.92),(4.89,22.45,4.34,0,0))])
    return m

def mounts():
    m=Mesh()
    for j,y in enumerate((-100.6,101.85)):
        for x0 in (-43.25,43.25):
            x=x0*(1. if j==0 else 1.017)
            m.add([polar(x,y,z,rx,ry,112,p=p) for z,rx,ry,p in (
                (20.88,12.44,25.17,.84),(21.01,13.4,26.6,.83),(23.3,14.22,27.8,.84),
                (29.48,14.35,27.85,.842),(32.55,13.96,27.21,.85),(33.91,12.99,26.01,.859),
                (34.32,10.44,21.64,.91),(34.35,3.48,3.48,1.),(33.97,3.04,3.05,1.),
                (32.84,2.86,2.86,1.),(26.3,2.84,2.84,1.),(23.76,2.97,2.97,1.),
                (23.16,4.02,4.02,1.),(22.26,4.93,4.93,1.),(21.4,5.14,5.14,1.),
                (20.91,5.53,5.53,1.))],True)
    return m

def screws():
    m=Mesh()
    for j,y in enumerate((-100.6,101.85)):
        for x0 in (-43.25,43.25):
            x=x0*(1. if j==0 else 1.017)
            m.add([polar(x,y,z,r,r,72) for z,r in ((20.91,0.),(20.91,3.46),(21.09,4.3),(21.61,4.42),
                  (22.19,4.33),(23.15,3.11),(24.46,2.52),(32.29,2.51),(33.22,1.96),(33.44,1.2),(33.53,0.))])
    return m

def stop():
    m=Mesh();m.add([polar(0.,124.22,z,x,y,144,p=.53) for z,x,y in (
      (.96,0,0),(.96,25.53,4.53),(1.59,28.2,5.58),(2.92,29.71,5.99),(6.4,30.09,6.02),
      (9.11,29.86,5.95),(10.63,28.93,5.81),(11.24,26.98,5.13),(11.44,0,0))])
    return m

def bumper():
    m=Mesh();m.add([polar(0.,118.93,z,x,y,144,p=.59) for z,x,y in (
      (1.42,0,0),(1.48,17.32,2.03),(1.83,20.41,2.94),(3.76,21.03,3.17),
      (6.01,21.08,3.21),(7.31,20.23,2.96),(7.88,17.62,2.38),(7.98,0,0))])
    return m

def product(root,out):
    bronze,wood,soft=pbr(root,out)
    for k,m,t,label in (
        ("Rail",section_rail(),bronze,"flared front lips and two full central heel tracks"),
        ("Liners",liners(),soft,"replaceable lower sound-deadening bearing ribbons"),
        ("Mounts",mounts(),wood,"four hardwood pads with real recessed and coaxial holes"),
        ("Screws",screws(),bronze,"four removable partial flush mounting pegs"),
        ("Stop",stop(),bronze,"metal crossbar preventing rearward loss of the stem"),
        ("Bumper",bumper(),soft,"soft sleeve in front of the rear crossbar"),
    ):
        m.put(k+" | "+label,t,lambda _,x,y,z,p,v:(.51+x*9.39+z*1.61,.52+y*3.29+z*2.88))

def demo_glass(y,short=False):
    z0=10.84 if not short else 10.27
    h=.87 if short else 1.
    m=Mesh()
    def rr(s,r,w=0.):
        return polar(0.,y,z0-h*s,r,r,128,w)
    # Inverted tabletop witness: solid stem carries the swept bowl and integral flat heel.
    m.add([rr(s,r,w) for s,r,w in (
        (0.,0,0),(.05,26.24,0),(.09,32.41,0),(.38,35.36,0),(1.09,36.71,0),(2.53,36.83,0),
        (3.61,35.85,0),(4.53,32.24,0),(5.62,22.05,0),(6.49,11.46,0),(8.19,6.,0),(10.67,4.12,0),
        (18.45,3.71,.012),(33.84,3.54,.009),(52.7,3.65,.007),(61.88,4.11,.013),(67.61,5.68,.009),
        (71.31,8.74,.008),(75.23,15.86,.009),(80.34,23.2,.009),(86.53,29.51,.011),
        (93.76,35.35,.013),(101.32,39.28,.014),(111.75,42.38,.013),(124.31,42.99,.009),
        (137.59,41.27,.004),(149.22,37.69,0),(154.79,35.02,0),(157.71,33.36,0),(158.62,32.74,0),
        (158.37,31.92,0),(157.61,31.66,0),(153.12,34.61,0),(145.45,37.26,0),(134.87,40.32,.002),
        (123.01,41.17,.006),(111.95,40.67,.008),(101.65,37.51,.009),(94.01,33.5,.009),
        (86.86,27.5,.01),(81.49,21.38,.008),(77.83,15.12,.005),(76.14,9.04,.004),(76.07,0.,0))][::-1])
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
    print("H199 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==9 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Three packed 2K brass, walnut, and liner materials")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS[:3]]
        check(len(tex)==3 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual embedded color, roughness and normal channels")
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
    A={k:surface(part(sc,k)) for k in ROLES};P={k:v for k,(_,v) in A.items()}
    for k,p in P.items():
        n={"Rail":2,"Liners":2,"Mounts":4,"Screws":4}.get(k,1)
        e={"Rail":4,"Liners":4,"Mounts":0,"Screws":8}.get(k,2)
        check((p["bodies"],p["euler"])==(n,e),k+" expected solids and real bores")
    R,L,M,C,G,B=(A[k][0] for k in ROLES)
    front=(0.,-1.,0.);rear=(0.,1.,0.);up=(0.,0.,1.);down=(0.,0.,-1.)
    xr=(1.,0.,0.);xl=(-1.,0.,0.)
    clear_s=[];flare=[];width=[];tr=[];seat=[];wall=[]
    for y in (-100.31,-75.72,-44.11,-16.02,4.48,25.91,59.37,87.66,103.4,119.8):
        for z in (1.37,2.53,3.12):
            dx=hit(R,0.,y,z,xr);sx=hit(R,0.,y,z,xl)
            check(27.39<dx+sx<30.2,"Physical opening accepts narrow feet stems, but not the foot itself")
            clear_s.append(dx+sx)
        for z in (8.55,12.7,17.24):
            dx=hit(R,0.,y,z,xr);sx=hit(R,0.,y,z,xl)
            check(83.4<dx+sx<89.4,"Real wide upper cavity holds entire stemware foot rather than clipping it")
            wall.append(dx+sx)
    for y in (-142.7,-140.5,-137.56,-133.59):
        dx=hit(R,0.,y,2.37,xr)+hit(R,0.,y,2.37,xl)
        check(44.5<dx<70.2,"Open funnel at front for sliding entry")
        flare.append(dx)
    for a in (-1.,1.):
        for y in (-91.8,-61.8,-27.6,0.18,28.6,59.37,91.6):
            through=0
            for x in (17.6,19.9,23.2,25.51,27.13):
                cap=7.18-hit(L,x*a,y,7.18,down)
                lip=3.7-hit(R,x*a,y,3.7,down) if cap<3.7 else 5.3-hit(R,x*a,y,5.3,down)
                check(4.35<cap<5.0 and .37<cap-lip<1.19,"Physical moulded bearing pads above rounded lip")
                through+=1
            width.append(through)
    for i,y in enumerate((-100.6,101.85)):
        for x0 in (-43.25,43.25):
            x=x0*(1. if i==0 else 1.017)
            for z in (28.38,30.3,32.08):
                for q in range(32):
                    a=q*math.tau/32+.031
                    v=(math.cos(a),math.sin(a),0.)
                    d=hit(M,x,y,z,v)
                    c=2.72-hit(C,x+2.72*v[0],y+2.72*v[1],z,tuple(-t for t in v))
                    check(.28<d-c<.43,"Actual fastener shaft sits inside open mount")
                    seat.append(d-c)
            for r in (0.,1.24,2.19):
                for j in range(12):
                    a=j*math.tau/12+.091
                    check(clear(M,(x+r*math.cos(a),y+r*math.sin(a),19.47),up,17.14),"Real independent mounting bore")
                    tr.append(r)
    for x in (-3.66,0.,3.94):
        for z in (2.18,3.81,6.72):
            check(clear(R,(x,-154.78,z),rear,284.3),"Continuous entirely open stem channel along the access path")
            bound=-153.+hit(B,x,-153.,z,rear)
            back=-153.+hit(G,x,-153.,z,rear)
            check(115.52<bound<116.63 and 2.2<back-bound<3.62,f"Separate real rear soft stop {bound:.5f}, {back:.5f}: {back-bound:.5f}")
    return dict(parts=P,measured_inner_channel_mm=[round(min(clear_s),5),round(max(clear_s),5)],
      flared_entry_mm=[round(min(flare),5),round(max(flare),5)],upper_foot_channel_min_mm=round(min(wall),5),
      mounting_fastener_min_radial_gap_mm=round(min(seat),5),real_mounting_bore_rays=len(tr),
      liner_support_samples=sum(width),geometric_only_not_load_rated=True)

SHOTS={
    "hero":((0.,.0,.016),(.198,-.347,.195),.350),
    "detail":((0.,-.111,.010),(.118,-.160,.049),.166),
    "use":((.007,.001,-.052),(.292,-.401,.091),.436),
}

def stage_pose(sc,view):
    if view!="use":return
    stone=plain("TMP smoky sage display shelf",(.12,.185,.156),.723)
    m=Mesh()
    m.add([polar(0.,3.3,z,rx,ry,144,p=.339) for z,rx,ry in (
          (34.41,0,0),(34.41,72.12,150.1),(34.95,74.01,151.99),(36.3,75.1,153.11),
          (44.9,75.02,152.89),(46.2,73.89,151.67),(46.4,71.44,150.25),(46.41,0,0))])
    m.put("TMP cropped undercabinet shelf sample",stone)
    clear_m=plain("TMP clear smoke stemmed glass",(.715,.865,.861),.107)
    q=clear_m.node_tree.nodes["Principled BSDF"];q.inputs["Transmission Weight"].default_value=.866
    q.inputs["IOR"].default_value=1.456
    amber=plain("TMP lightly honey-tinted stemmed glass",(.704,.484,.279),.135)
    q=amber.node_tree.nodes["Principled BSDF"];q.inputs["Transmission Weight"].default_value=.796
    q.inputs["IOR"].default_value=1.471
    demo_glass(-52.6).put("TMP long inverted empty stemware witness",clear_m)
    demo_glass(52.3,True).put("TMP shorter inverted stemware witness",amber)

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"fit":fit(sc)}
    if record:
        write_new(out/f"h199-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H199 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.158 if view=="use" else -.003
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.097,.083,.075),.837))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    extra=0.
    for loc,power,sx,sy,tint in (
        ((-.235,-.318,.208),55.26,.289,.173,(1,.935,.869)),
        ((.297,.321,.248),72.34,.320,.248,(.911,.951,1)),
        ((.187,-.275,-.081),26.92,.294,.129,(1,.968,.899))):
        bpy.ops.object.light_add(type="AREA",location=(loc[0],loc[1],loc[2]+extra))
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.001,-.012,-.042) if view=="use" else (.008,-.041,.020))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.22
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h199-render-",dir=out) as tmpdir:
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
    print("H199 PNG SAVED",dest,flush=True)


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


# END H199 RECIPE
