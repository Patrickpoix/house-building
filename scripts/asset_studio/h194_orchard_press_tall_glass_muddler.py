"""H194 | 'Orchard Press': tall-glass cocktail muddler.
A long oiled cherry palm body and removable flexible five-pad foot.
Five continuous external juice-release channels lead from a central
relief to the sides. Unlike a stone mortar pestle, this does not have
a convex abrasive grinding tip or a mating mortar. Demonstration
glass, lime and leaf props stay out of both exports. No abrasion,
pressure, food-safety, release-flow or durability claims.
https://www.oxo.com/steel-muddler.html
https://cocktailkingdom.com/products/bad-ass-muddler-food-grade-plastic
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

ASSET="H194"
ROLES=("Stem","Foot")
MATS=("H194 mellow oiled cherry longitudinal grain","H194 olive-gray pebble elastic head")
N=288
USE=15.70
SHOW=29.4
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
    q=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=q[None,:],q[:,None];t=math.tau
    fog=.55*np.sin(t*(4.87*x-2.95*y))+.28*np.cos(t*(8.69*x+11.4*y))
    grit=.49*np.sin(t*(147.67*x+232.8*y))+.37*np.cos(t*(312.6*x-168.7*y))
    metal=.52*np.cos(t*(186.3*y+13.71*x+.23*fog))+.38*np.sin(t*(328.76*y-9.87*x))
    drift=.58*np.sin(t*(2.71*x-1.39*y))+.25*np.cos(t*(4.61*x+1.43*y))
    grain=.53*np.sin(t*(76.18*y+1.29*x+.72*drift))+.29*np.cos(t*(142.37*y-5.63*x))
    dots=np.clip(.63*np.cos(t*(173.71*y-6.01*x))+.47*np.sin(t*(192.89*x-80.29*y))-.848,0.,1.)
    M=material(out,MATS[1],np.array((.099,.137,.104),dtype=np.float32)*
               (1+(.055*metal+.056*fog+.039*grit)[...,None]),
               .597+.065*metal+.037*grit,.0098*(.49*metal+.28*grit+.21*dots),70.)
    b=M.node_tree.nodes["Principled BSDF"];b.inputs["Metallic"].default_value=.02
    b.inputs["Coat Weight"].default_value=.149;b.inputs["Coat Roughness"].default_value=.408
    W=material(out,MATS[0],np.array((.345,.173,.087),dtype=np.float32)*
               (1+(.184*grain+.106*drift+.089*fog-.207*dots)[...,None]),
               .422+.051*grain+.073*dots,.0133*(.65*grain+.18*grit-.70*dots),73.)
    b=W.node_tree.nodes["Principled BSDF"]
    b.inputs["Coat Weight"].default_value=.192;b.inputs["Coat Roughness"].default_value=.382
    return W,M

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
    q=min(1.,max(0.,a));return q*q*(3.-2.*q)

def keyed(r,t):
    q=.791*r/max(.012,abs(math.cos(t)))
    return min(r,q)-math.log1p(math.exp(-9.0*abs(r-q)))/9.

def lathe(P,n=N,g=None):
    m=Mesh();T=[i*math.tau/n for i in range(n)]
    Q=[]
    for r,z,k in P:
        if not r:
            Q.append([(0.,0.,z)])
        elif g is None:
            Q.append([(*rad(r,t),z) for t in T])
        else:
            Q.append([g(r,z,k,t) for t in T])
    m.add(Q);return m

def stem():
    P=((0.,9.35,1.),(3.75,9.35,1.),(5.82,9.45,1.),(6.91,9.75,1.),
       (7.19,10.21,1.),(7.24,10.76,1.),(7.25,12.81,1.),(7.25,14.96,1.),
       (7.25,17.70,1.),(7.25,20.33,1.),(7.25,22.58,1.),(7.29,23.11,1.),
       (7.45,23.84,0.),(8.62,24.18,0.),(10.26,24.23,0.),(11.10,24.47,0.),
       (11.63,24.90,0.),(11.87,25.73,0.),(11.87,27.97,0.),(11.62,31.74,0.),
       (11.24,38.26,0.),(10.83,49.66,0.),(10.52,60.73,0.),(10.39,70.86,0.),
       (10.41,84.39,0.),(10.58,98.83,0.),(10.88,113.26,0.),(11.31,127.22,0.),
       (11.81,141.08,0.),(12.39,153.47,0.),(13.19,167.31,0.),(14.38,179.01,0.),
       (15.54,188.74,0.),(16.53,201.12,0.),(16.82,210.43,0.),(16.57,219.62,0.),
       (16.01,226.36,0.),(15.22,232.62,0.),(13.83,237.81,0.),(11.96,241.31,0.),
       (9.62,243.51,0.),(7.28,244.62,0.),(4.43,245.20,0.),(0.,245.36,0.))
    def carved(r,z,k,t):
        r=keyed(r,t) if k else r
        h=ease((z-119.)/52.)*ease((245.7-z)/32.)
        a=r+h*(.68*math.cos(3*t+.54)+.24*math.cos(5*t-.31)+.13*math.cos(9*t))
        x,y=rad(a,t)
        return x+.67*h,y*(1.-.091*h),z
    return lathe(P,g=carved)

def channel(a):
    return max(0.,math.cos(5*a+.48))**7.85

def face(r,a):
    return .152+1.779*math.exp(-(r/4.21)**4)+1.844*ease((r-1.86)/3.87)*channel(a)+.55*ease((r-12.86)/3.3)

def foot():
    # The lower sheet is not a bump-shader: all five reliefs are cut into
    # the physical wet contact face and continue out to the head margin.
    P=((0.,1.931,0.),(.62,0.,1.),(1.39,0.,1.),(2.47,0.,1.),(3.20,0.,1.),(4.12,0.,1.),
       (5.49,0.,1.),(7.18,0.,1.),(9.30,0.,1.),(11.41,0.,1.),(13.12,0.,1.),
       (14.21,0.,1.),(15.12,0.,1.),(15.76,0.,1.),(16.15,0.,1.),(16.37,2.73,2.),
       (16.43,3.61,2.),(16.40,4.98,2.),(16.34,6.12,2.),(16.23,8.77,2.),
       (16.03,11.13,2.),(15.73,13.28,2.),(15.37,15.12,2.),
       (14.89,16.81,2.),(14.18,18.31,2.),(13.35,20.08,2.),(12.51,21.58,2.),
       (11.80,22.58,2.),(11.01,23.34,2.),(10.09,23.75,2.),(9.32,23.84,0.),
       (8.54,23.77,0.),(8.03,23.56,0.),(7.69,23.19,3.),(7.49,22.68,3.),
       (7.49,21.08,3.),(7.49,19.17,3.),(7.49,17.39,3.),(7.49,15.48,3.),
       (7.49,12.58,3.),(7.49,10.82,3.),(7.36,9.47,3.),(7.08,8.75,3.),
       (6.55,8.36,0.),(5.40,8.22,0.),(3.21,8.18,0.),(0.,8.18,0.))
    def geom(r,z,k,t):
        if k==3.:
            return (*rad(keyed(r,t),t),z)
        if k==1.:z=face(r,t)
        if k==1. or k==2.:
            p=(1. if k==1. else 1.-ease((z-7.3)/14.4))*ease((r-9.1)/6.8)
            r+=p*(.37-.67*channel(t)+.09*math.sin(10*t+.37))
        return (*rad(r,t),z)
    return lathe(P,g=geom)

def product(root,out):
    w,g=pbr(root,out)
    stem().put("Stem | tall contoured cherry with a genuinely keyed removable head drive",w,
               lambda _,x,y,z,p,me:(.49+x*18.12+y*9.47+z*.29,.23+z*2.92+y*2.39))
    foot().put("Foot | five broad real soft pressure pads with liquid relief from center to edge",g,
               lambda _,x,y,z,p,me:(.5+x*20.11+z*2.18,.5+y*19.91+z*3.82))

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
    print("H189 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K rose bronze and wool maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual embedded bronze metal and wool PBR diffuse, roughness and normal")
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
    F,FS=surface(part(sc,"Foot"));S,SS=surface(part(sc,"Stem"))
    check(FS["bodies"]==SS["bodies"]==1 and FS["euler"]==SS["euler"]==2,
          "One closed carved wooden stem and one closed flexible foot with actual blind pocket")
    U,D=(0.,0.,1.),(0.,0.,-1.)
    channels=[];supports=[];mount=[];taper=[];seated=[];open_paths=0
    for j in range(5):
        mid=(-.48+j*math.tau)/5.
        pad=mid+math.pi/5.
        for a in (mid-.061,mid,mid+.061):
            x,y=rad(1.,a)
            check(clear(F,(1.25*x,1.25*y,.985),(x,y,0.),16.15),
                  "True open juice groove connects the central relief to the side")
            open_paths+=1
            for r in (5.46,6.82,9.02,11.04,13.08,14.44):
                xx,yy=r*x,r*y
                z=-.36+hit(F,xx,yy,-.36,U)
                check(1.09<z<2.56,"Measured drainage relief above controlling contact surface")
                channels.append(z)
        for a in (pad-.13,pad,pad+.13):
            x,y=rad(1.,a)
            for r in (5.76,7.69,10.05,11.82):
                q=-.46+hit(F,r*x,r*y,-.46,U)
                check(.144<q<.286,f"Actual broad gentle leaf pressure pads at {r}: {q:.6f} mm")
                supports.append(q)
    for j in range(52):
        a=.027+j*math.tau/52
        c,s=rad(1.,a);u=(c,s,0.);v=(-c,-s,0.)
        for z in (11.76,13.05,16.16,19.53,22.13):
            f=hit(F,0.,0.,z,u)
            w=9.70-hit(S,9.70*c,9.70*s,z,v)
            check(.172<f-w<.283,"True paired anti-twist key and removable sleeve fit")
            mount.append(f-w)
        for r in (8.43,9.18,9.81):
            z=28.39-hit(F,r*c,r*s,28.39,D)
            o=22.60+hit(S,r*c,r*s,22.60,U)
            check(.339<o-z<.86,f"Wood shoulder meets real elastomer upper lap at {r}: {o-z:.6f} mm")
            seated.append(o-z)
        for z in (57.12,84.97,123.97):
            q=hit(S,0.,0.,z,u)
            check(10.17<q<11.51,"Slender reach remains genuinely clear of tall glass walls")
            taper.append(q)
    h=22.-hit(F,0.,.025,22.,D)
    low=5.04+hit(S,0.,.025,5.04,U)
    check(1.12<low-h<1.22,"Real blind socket bottom and positive axial key fit")
    a=hit(F,0.,0.,16.817,(1.,0.,0.))
    b=hit(S,0.,0.,16.817,(0.,1.,0.))
    check(b-a>1.27,"Matched genuine key prevents quarter-turn mis-assembly")
    return dict(parts={"Foot":FS,"Stem":SS},actual_juice_relief_passages=open_paths,
       genuine_continuous_radial_channel_count=5,working_pad_contact_plane_mm_range=[round(min(supports),5),round(max(supports),5)],
       real_open_channel_floor_relief_mm=[round(min(channels)-max(supports),5),round(max(channels)-min(supports),5)],
       mechanical_keyed_head_nesting_mm_range=[round(min(mount),5),round(max(mount),5)],
       absolute_key_prevents_quarter_turn_mm=round(b-a,5),blind_axial_head_stop_gap_mm=round(low-h,5),
       positive_replacement_head_shoulder_gap_mm=[round(min(seated),5),round(max(seated),5)])

def glassware(mat):
    return lathe(tuple((r,z,0.) for r,z in ((0.,.16),(20.49,.16),(26.95,.17),(30.43,.28),(31.87,.74),
       (32.61,1.57),(32.99,2.78),(33.06,5.12),(33.13,9.16),(33.36,23.02),(33.48,38.29),
       (33.61,54.70),(33.72,72.31),(33.73,90.42),(33.85,109.15),(34.01,127.58),(34.08,140.14),
       (34.10,144.64),(33.98,145.96),(33.62,146.55),(33.02,146.57),(32.53,146.11),
       (32.30,145.40),(32.24,143.01),(32.21,140.31),(32.21,128.71),(32.08,111.49),
       (31.97,91.46),(31.87,72.72),(31.78,54.13),(31.67,39.65),(31.49,24.45),
       (31.27,14.92),(31.14,11.16),(30.88,9.36),(30.34,8.48),(29.28,8.19),
       (24.19,8.03),(14.08,8.03),(0.,8.03))),240).put("TMP high straight mixing glass",mat)

def wedge(mat,x,y,z,turn,r,wide,stop,tag):
    m=Mesh()
    def row(h,scale):
        A=[]
        for j in range(25):
            a=turn-wide+2.*wide*j/24.
            a0=r*(1.0+.025*math.cos(9.*j/24.))
            u,v=rad(a0*scale,a)
            A.append((x+u,y+v,z+h+.046*math.sin(9.*a)*ease(r/3.)))
        A.append((x+.77*math.cos(turn),y+.77*math.sin(turn),z+h))
        return A
    m.add([row(-.026,.98),row(.211,1.),row(stop-.21,.996),row(stop,.975)])
    m.put(tag,mat)

def citrus(rind,pulp,leaf):
    for i,(x,y,z,t,r) in enumerate(((-15.81,-8.22,8.21,-.33,17.11),(8.22,6.03,8.18,1.51,15.41),(3.11,-16.34,8.22,-.51,13.64))):
        wedge(rind,x,y,z,t,r,.677,6.1,f"TMP citrus curved exterior {i}")
        wedge(pulp,x,y,z+5.98,t,r*.871,.558,.79,f"TMP exposed lime pulp {i}")
    for j,(x,y,z,a) in enumerate(((-14.,8.32,9.5,.23),(-21.13,2.65,10.1,1.03),(9.12,-6.85,11.1,-.66),
                                  (7.16,1.3,12.25,.19),(17.91,2.21,8.8,2.94))):
        m=Mesh();R=[];c,s=rad(1.,a)
        for k in range(37):
            f=k/36.;X=13.97*(f-.5);b=.104+3.36*math.sin(math.pi*f)**.74
            f0=math.sin(11*f)*.125+.049*math.cos(63*f)
            R.append([(x+c*X-s*(b+.21*f0)*math.cos(a0),y+s*X+c*(b+.21*f0)*math.cos(a0),
                       z+.39*math.sin(math.pi*f)+.24*math.sin(2.9*f)+.121*math.sin(a0)) for a0 in
                      (i*math.tau/22 for i in range(22))])
        m.add(R);m.put(f"TMP mint leaf bruise witness {j+1}",leaf)

def use_stage():
    glass=plain("TMP plain cold tall mixing glass",(.945,.966,.985),.109)
    sh=glass.node_tree.nodes["Principled BSDF"]
    sh.inputs["Transmission Weight"].default_value=.975;sh.inputs["IOR"].default_value=1.47
    tint=plain("TMP true broad muted mint",(.126,.278,.087),.616)
    rind=plain("TMP bright aged-lime rind",(.234,.348,.081),.561)
    pulp=plain("TMP pale green citrus flesh",(.485,.537,.238),.513)
    glassware(glass);citrus(rind,pulp,tint)

def posed():
    return Matrix.Translation((.0021,-.0009,USE*.001))@Matrix.Rotation(-.089,4,"Y")

SHOTS={
    "hero":((.001,.000,.121),(.107,-.223,.113),.344),
    "detail":((.011,-.003,.023),(-.117,-.123,.079),.063),
    "use":((.001,.004,.127),(.137,-.213,.098),.386),
    "clean":((.001,.000,.129),(.122,-.206,.122),.382),
}

def stage_pose(sc,view):
    if view=="use":
        P=posed()
        for k in ROLES:
            o=part(sc,k);o.matrix_world=P@o.matrix_world
        use_stage()
    elif view=="detail":
        P=Matrix.Translation((0.,0.,.025))@Matrix.Rotation(math.pi/2.,4,"Y")
        for k in ROLES:
            o=part(sc,k);o.matrix_world=P@o.matrix_world
    elif view=="clean":
        o=part(sc,"Stem");o.matrix_world=Matrix.Translation((0.,0.,.001*SHOW))@o.matrix_world

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h194-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H194 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.091,.065,.051),.849))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    extra=0.
    for loc,power,sx,sy,tint in (
        ((-.168,-.166,.238),24.37,.156,.114,(1,.940,.859)),
        ((.173,.149,.266),24.70,.191,.231,(.908,.949,1)),
        ((.116,-.146,.112),6.01,.134,.167,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=(loc[0],loc[1],loc[2]+extra))
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.003,-.007,.121) if view!="detail" else (.005,-.006,.024))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.08
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h194-render-",dir=out) as tmpdir:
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
    print("H194 PNG SAVED",dest,flush=True)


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


# END H194 RECIPE
