"""H162 | "Rosefold", reusable pastry piping bag and three interchangeable tips.
Coated cloth wall and genuine folded opening; threaded coupling with retaining
flange; round, six-pointed star and tapered leaf tips share one mechanical
interface. Temporary buttercream and one cupcake are photographed, not saved.
Functional references: https://wilton.com/how-to-use-a-coupler/wltech-432/
https://www.atecousa.com/8-piece-decorating-set---332.html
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

ASSET="H162"
TIP_Z=14.45
PITCH=1.68
LEAD=20.0
RADIUS=8.19
THREAD=.67
CLEARANCE=.235
N=112
ASSEMBLY=("Bag","Seam","Coupler","Collar","Star")
ROLES=ASSEMBLY+("Round","Leaf")
MATS=("H162 soft cinnamon silicone-coated cotton","H162 blush woven seam tape",
      "H162 oatmeal molded coupling","H162 brushed stainless nozzles")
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
    cloud=.52*np.cos(t*(5.27*x-5.53*y))+.31*np.sin(t*(9.34*x+7.31*y))
    fuzz=.53*np.cos(t*(195*x+243*y))+.32*np.sin(t*(305*x-431*y))
    warp=np.sin(t*(230*x+2.8*y)+.36*cloud)
    weft=np.cos(t*(3.23*x+259*y)-.33*cloud)
    cloth=.39*warp+.39*weft+.18*warp*weft
    brush=.58*np.sin(t*(422*x+3.41*y+.24*cloud))+.31*np.sin(t*(676*x+4.81*y))
    inner=material(out,MATS[0],np.array((.401,.137,.111),dtype=np.float32)*
                   (1+(.114*cloud+.063*cloth+.028*fuzz)[...,None]),
                   .535+.047*cloth+.036*cloud,.011*(.52*cloth+.15*fuzz),90.)
    rim=material(out,MATS[1],np.array((.484,.216,.178),dtype=np.float32)*
                 (1+(.064*cloud+.051*cloth+.021*fuzz)[...,None]),.632+.041*cloth,
                 .013*(.53*cloth+.24*fuzz),84.)
    polymer=plain(MATS[2],(.525,.422,.291),.438)
    alloy=material(out,MATS[3],np.array((.521,.473,.375),dtype=np.float32)*
                   (1+(.059*cloud+.036*brush+.021*fuzz)[...,None]),
                   .406+.043*brush+.033*cloud,.009*(.52*brush+.18*fuzz),81.)
    alloy.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.82
    return inner,rim,polymer,alloy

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
        uv=me.uv_layers.new(name="Bag warp and nozzle brush charts")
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







BAG_PROFILE=(
    (31.76,10.70,10.64,14.45,0.03),(33.90,11.20,11.04,14.47,.12),(38.90,12.36,11.83,14.50,.21),
    (45.2,14.91,12.46,14.57,.33),(54.2,18.74,13.19,14.42,.58),(67.1,22.89,14.24,15.08,.78),
    (83.1,27.16,15.71,16.69,1.14),(101.6,32.83,17.21,18.52,1.31),(121.59,36.71,18.81,20.21,1.72),
    (143.52,41.73,20.61,22.09,1.74),(164.05,47.47,21.18,22.52,1.92),(184.19,52.52,23.12,24.66,2.05),
    (204.5,57.04,24.31,26.25,2.27),(224.7,61.43,24.87,27.0,2.36),(240.0,65.22,25.04,27.05,2.19),
    (246.2,65.98,25.19,27.09,1.92),(248.70,66.42,25.28,27.19,1.86))
R_SPARES={"Round":(49.9,-66.41),"Leaf":(87.7,-68.02)}

def param(P,x):
    for A,B in zip(P,P[1:]):
        if A[0]<=x<=B[0]:
            f=(x-A[0])/(B[0]-A[0])
            return tuple(a+(b-a)*f for a,b in zip(A,B))
    return P[0 if x<P[0][0] else -1]

def bag_pt(s,a,b,c,w,t,d=0.):
    a+=d;b+=d
    power=.96
    wave=(.54*math.sin(3*t-.035*s)+.28*math.cos(5*t+.073*s)+.17*math.sin(8*t-.10*s))*w
    u=math.cos(t);v=math.sin(t)
    Y=a*math.copysign(abs(u)**power,u)+wave*u
    Z=c+b*math.copysign(abs(v)**power,v)+wave*v
    # Controlled flattened worktop-side panel. Its lower boundary never crosses
    # the rigid support datum, and soft folds continue naturally toward the hem.
    if Z<1.28:
        Z=1.28+.35*(Z-1.28)
    return s+.21*w*math.sin(2*t+s*.024),Y,Z

def bag_loop(A,d=0.):
    return [bag_pt(*A,t,d=d) for t in (i*math.tau/144 for i in range(144))]

def bag(fabric,trim):
    outer=[]
    for a,b in zip(BAG_PROFILE,BAG_PROFILE[1:]):
        for i in range(5):
            f=i/5.
            outer.append(tuple(u+(v-u)*f for u,v in zip(a,b)))
    outer.append(BAG_PROFILE[-1])
    m=Mesh()
    Q=[bag_loop(P) for P in outer]
    last=BAG_PROFILE[-1]
    for dx,d in ((.66,.15),(1.14,.52),(1.71,.62),(2.29,.35),(2.55,-.06),(2.34,-.64),(1.61,-.88),(.74,-.74)):
        A=list(last);A[0]+=dx;Q.append(bag_loop(A,d))
    Q.extend(bag_loop(A,-.54) for A in reversed(outer))
    m.add(Q,close=True)
    m.put("Bag | flexible conical coated cloth, open cuff and real inside",fabric,
          lambda _,x,y,z,p,me:(.51+(y+z*.30)*3.9,.48+x*2.66))
    m=Mesh()
    P=[]
    for i in range(158):
        x=33.71+i*(214.7/157)
        A=param(BAG_PROFILE,x)
        t=.793+.049*math.sin(.031*x)+.022*math.sin(.086*x)
        Q=[]
        for j in range(32):
            a=j*math.tau/32
            Q.append(bag_pt(*A,t+.019*math.cos(a),d=-.058+.29*math.sin(a)))
        P.append(Q)
    m.add(P)
    joint=[]
    # Additional folded opening hem, tangent to the opening lip, not a bottom cap.
    for dx,d in ((-.83,-.028),(-.83,.24),(-.42,.51),(.49,.56),(.83,.27),(.83,-.028)):
        A=list(last);A[0]+=dx;joint.append(bag_loop(A,d))
    m.add(joint,close=True)
    m.put("Seam | physical coated binding and folded mouth bead",trim,
          lambda _,x,y,z,p,me:(.51+y*9.7+z*.62,.51+x*4.2))

def thread(x,t):
    p=math.tau*(x-LEAD)/PITCH-t
    return (.5+.5*math.cos(p))**1.62

def end_taper(x):
    return min(1.,max(0.,(x-20.0)/1.35),max(0.,(31.76-x)/1.35))

def axis(x,r,z=TIP_Z,n=N,shape=None):
    angles=(i*math.tau/n for i in range(n))
    return [(x,(r if shape is None else shape(r,t))*math.cos(t),
            z+(r if shape is None else shape(r,t))*math.sin(t)) for t in angles]

def screw(polymer):
    m=Mesh()
    A=[axis(x,r) for x,r in ((19.44,7.58),(19.78,8.04))]
    X=[20.+i*.12 for i in range(99)]
    for x in X:
        A.append([(x,(RADIUS+THREAD*end_taper(x)*thread(x,t))*math.cos(t),
                   TIP_Z+(RADIUS+THREAD*end_taper(x)*thread(x,t))*math.sin(t))
                  for t in (i*math.tau/N for i in range(N))])
    A.extend(axis(x,r) for x,r in ((32.2,8.35),(33.11,9.94),(36.81,10.98),(39.41,11.78),
                (43.22,11.87),(47.1,11.62),(49.38,11.14),(50.51,10.62),(50.51,9.70),
                (48.79,9.68),(43.11,9.10),(39.42,8.66),(32.71,7.25),(24.1,6.42),(19.44,6.42)))
    m.add(A,close=True)
    m.put("Coupler | complementary male thread and continuous food lumen",polymer)
    m=Mesh()
    B=[]
    for x,r,n in ((17.71,11.08,.03),(18.13,12.51,.045),(19.64,13.28,.057),(23.22,13.32,.059),
                  (30.48,13.29,.059),(31.73,12.91,.053),(32.15,11.88,.04),(32.18,8.97,0.)):
        B.append(axis(x,r,n=N,shape=lambda r,t:r*(1+n*math.cos(22*t))))
    for x in reversed(X):
        B.append([(x,(RADIUS+CLEARANCE+THREAD*thread(x,t))*math.cos(t),
                   TIP_Z+(RADIUS+CLEARANCE+THREAD*thread(x,t))*math.sin(t))
                  for t in (i*math.tau/N for i in range(N))])
    B.extend(axis(x,r) for x,r in ((19.46,8.38),(18.57,8.35),(18.45,7.30),(18.01,7.29),(17.71,7.54)))
    m.add(B,close=True)
    m.put("Collar | knurled retainer with real helical female surface",polymer)

def aperture(kind,t):
    if kind=="Star":
        return 3.17+1.14*(.5+.5*math.cos(t*6.))**1.68
    if kind=="Round":return 2.81
    return (math.cos(t)**2/4.78**2+math.sin(t)**2/1.46**2)**-.5

def tip_world(kind,x,y,z):
    if kind in R_SPARES:
        X,Y=R_SPARES[kind]
        return (X-y,Y+(z-TIP_Z),19.45+.17-x)
    return (x,y,z)

def nozzle(alloy,kind):
    m=Mesh()
    f=((.57,0.,.35),(.86,.019,.38),(2.36,.111,.39),(4.90,.253,.43),(7.57,.374,.44),
       (10.68,.591,.45),(13.54,.756,.47),(16.49,.906,.48),(18.05,1.,.43))
    Q=[]
    # The frontmost section is the true cutting aperture for an icing profile.
    for X,F,h in f:
        Q.append([tip_world(kind,X+(0.48*(.5-.5*math.cos(t*6.))*(1-F)**2 if kind=="Star" else 0.),
                            (aperture(kind,t)*(1-F)+6.66*F+h)*math.cos(t),
                            TIP_Z+(aperture(kind,t)*(1-F)+6.66*F+h)*math.sin(t))
                  for t in (i*math.tau/N for i in range(N))])
    Q.extend([tip_world(kind,x,y,z) for x,y,z in axis(p,r)] for p,r in
             ((18.29,7.11),(18.52,7.27),(18.74,8.09),(19.45,8.09),(19.45,6.56),(19.08,6.59)))
    for X,F,h in reversed(f):
        Q.append([tip_world(kind,X+(0.48*(.5-.5*math.cos(t*6.))*(1-F)**2 if kind=="Star" else 0.),
                            (aperture(kind,t)*(1-F)+6.66*F)*math.cos(t),
                            TIP_Z+(aperture(kind,t)*(1-F)+6.66*F)*math.sin(t))
                  for t in (i*math.tau/N for i in range(N))])
    m.add(Q,close=True)
    m.put(kind+" | independently removable stainless frosting tip",alloy,
          lambda _,x,y,z,p,me:(.5+y*11.7+z*.7,.49+x*9.5+z*1.3))

def product(root,out):
    fabric,trim,polymer,alloy=pbr(root,out)
    bag(fabric,trim);screw(polymer)
    for kind in ("Star","Round","Leaf"):nozzle(alloy,kind)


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
    print("H162 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==9 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Nine packed coated cloth, cotton tape and stainless maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in (MATS[0],MATS[1],MATS[3])]
        check(len(tex)==3 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual coated cloth, binding and stainless PBR inputs")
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
    D={k:surface(part(sc,k)) for k in ROLES}
    for k,(_,stats) in D.items():
        n,e=(2,2) if k=="Seam" else (1,0)
        check(stats["bodies"]==n and stats["euler"]==e,"Real closed wall and aperture of "+k)
    X=(1,0,0);Y=(0,1,0);Z=(0,0,1)
    for k in ("Bag","Coupler","Collar","Star"):
        check(clear(D[k][0],(-2,0,TIP_Z),X,258.),"Genuine unrestricted axial icing route "+k)
    for k,(x,y) in R_SPARES.items():
        check(clear(D[k][0],(x,y,-1.),Z,24.),"Real aperture spans full alternate nozzle "+k)
    C=D["Coupler"][0];Q=D["Collar"][0];B=D["Bag"][0]
    threadplay=[]
    for x in (21.88,23.31,24.861,27.17,29.81):
        for i in range(16):
            t=i*math.tau/16;s,v=math.cos(t),math.sin(t)
            M=11.2-hit(C,x,11.2*s,TIP_Z+11.2*v,(0,-s,-v))
            R=hit(Q,x,0,TIP_Z,(0,s,v))
            check(abs(M-(RADIUS+THREAD*thread(x,t)))<.025,
                  "Actual helical male peak and valley, not a striped material")
            check(abs(R-(RADIUS+CLEARANCE+THREAD*thread(x,t)))<.025,
                  "Actual matching internal screw thread")
            threadplay.append(R-M)
    check(.210<min(threadplay)<max(threadplay)<.267,"Coupling radial travel has true screw clearance")
    throat=hit(Q,18.01,0,TIP_Z,Y)
    opening=hit(Q,22.31,0,TIP_Z,Y)
    collar=[]
    mouths={}
    for k in ("Star","Round","Leaf"):
        Qk=D[k][0]
        if k=="Star":
            z=TIP_Z;ky=0.
            outside=12.-hit(Qk,19.149,12.,z,(0,-1,0))
            hi=hit(Qk,1.36,0.,z,Y)
            lo=hit(Qk,1.36,0.,z,(0,math.cos(math.pi/6),math.sin(math.pi/6)))
            check(hi-lo>.92 and 3.11<lo<3.55 and 4.28<hi<4.61,"Six-fluted actual shaped star outlet")
        else:
            x,y=R_SPARES[k]
            outside=12.-hit(Qk,x+12.,y,19.62-19.149,(-1,0,0))
            hi=hit(Qk,x,y,19.62-1.38,(1,0,0))
            lo=hit(Qk,x,y,19.62-1.38,(0,1,0))
            if k=="Round":check(abs(hi-lo)<.008 and 2.81<lo<3.16,"Actual round bore")
            else:check(hi>4.72 and hi/lo>2.81 and 1.46<lo<1.75,"Real slim leaf aperture, not a decal")
        collar.append(outside)
        mouths[k]=[round(2*lo,4),round(2*hi,4)]
    check(max(collar)-min(collar)<.007 and 8.075<min(collar)<8.108 and max(collar)<opening-.08
          and min(collar)>throat+.75,"Capture by front lip and genuine shared insertion flange")
    bag_half=hit(B,241.,0.,27.15,Y)
    outside=72.-hit(B,241.,72.,27.15,(0,-1,0))
    check(64.<bag_half<66.7 and .39<outside-bag_half<.66,"Actual open cuff breadth and wall thickness")
    check(D["Bag"][1]["lo_mm"][2]>.15,"Flattened fabric does not intersect the counter")
    return dict(shapes=mouths,thread_pitch_mm=PITCH,thread_actual_radial_clearance_mm=[round(min(threadplay),4),round(max(threadplay),4)],
                shared_tip_flange_dia_mm=[round(2*w,4) for w in collar],bag_actual_cuff_width_mm=round(2*bag_half,4),
                bag_actual_wall_mm=round(outside-bag_half,4),parts={k:s for k,(_,s) in D.items()})


def V(a):
    d=math.sqrt(sum(x*x for x in a))
    return tuple(x/d for x in a)

def cross(u,v):
    return (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])

def rosette():
    P=[]
    for j in range(172):
        u=j/171.
        t=u*math.tau*2.15
        r=18.6*(1-u)**1.19+.97
        P.append((r*math.cos(t),r*math.sin(t),28.95+17.9*u))
    a=P[-1]
    for j in range(1,31):
        u=j/30.
        q=1-u
        A=(a,(a[0]-.69,a[1]+.62,a[2]+1.42),(0.,0.,50.72),(0.,0.,52.60))
        P.append(tuple(sum(math.comb(3,k)*u**k*q**(3-k)*A[k][j] for k in range(4)) for j in range(3)))
    m=Mesh()
    Q=[];prev=None
    for j,p in enumerate(P):
        u=P[max(0,j-1)];v=P[min(len(P)-1,j+1)]
        d=V(tuple(b-a for a,b in zip(u,v)))
        if prev is None:
            f=V(cross(d,(1.,0.,0.)))
        else:
            k=sum(a*b for a,b in zip(prev,d))
            f=V(tuple(a-k*b for a,b in zip(prev,d)))
        g=cross(d,f);prev=f
        scale=1.09-.09*max(0.,(j-168)/(len(P)-169))
        Q.append([tuple(a+scale*aperture("Star",t)*(b*math.cos(t)+c*math.sin(t))
              for a,b,c in zip(p,f,g)) for t in (i*math.tau/72 for i in range(72))])
    m.add(Q)
    return m

def stage_witness():
    paper=plain("TMP warm olive pleated cupcake liner",(.222,.231,.107),.824)
    cake=plain("TMP cinnamon sponge with brown dome",(.398,.170,.071),.738)
    cream=plain("TMP pink citrus frosting",(.716,.339,.259),.597)
    nodes=cake.node_tree.nodes
    links=cake.node_tree.links
    n=nodes.new("ShaderNodeTexNoise");n.inputs["Scale"].default_value=129.
    b=nodes.new("ShaderNodeBump");b.inputs["Strength"].default_value=.36;b.inputs["Distance"].default_value=.000096
    links.new(n.outputs["Fac"],b.inputs["Height"])
    links.new(b.outputs["Normal"],nodes["Principled BSDF"].inputs["Normal"])
    m=Mesh()
    P=[]
    for z,r,a in ((.30,0.,0.),(.30,17.62,0.),(.70,18.07,.28),(22.38,23.60,1.00),(23.32,23.72,1.00),
                  (23.32,23.27,.99),(22.38,23.00,.98),(1.09,17.51,.24),(1.02,16.94,.0),(1.02,0.,0.)):
        P.append([((r+a*(.5+.5*math.cos(t*42))) * math.cos(t),
                   (r+a*(.5+.5*math.cos(t*42))) * math.sin(t),z) for t in
                   (i*math.tau/252 for i in range(252))] if r else [(0.,0.,z)])
    m.add(P);m.put("TMP temporary folded paper cupcake liner",paper)
    m=Mesh()
    m.add([[(r*math.cos(t),r*math.sin(t),z) for t in (i*math.tau/140 for i in range(140))]
           if r else [(0.,0.,z)] for z,r in ((1.12,0.),(1.12,16.54),(2.15,17.17),(16.71,20.66),(23.74,22.76),
              (26.25,22.01),(28.19,20.13),(29.37,14.16),(29.78,8.10),(29.86,0.))])
    m.put("TMP toasted visible cake crumb below rosette",cake)
    rosette().put("TMP continuous six-flute rosette from matched nozzle",cream)

def stage_pose(sc,view):
    if view=="detail":
        part(sc,"Collar").location.x-=.029
        part(sc,"Star").location.x-=.037
    if view=="use":
        for k in ASSEMBLY:
            q=part(sc,k)
            q.rotation_euler.y=-math.pi/2.
            q.location.x=.001*TIP_Z
            q.location.z=.05203
        for k in R_SPARES:
            part(sc,k).hide_render=True
        stage_witness()


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h162-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H162 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00007
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary charcoal mauve pastry counter",(.091,.068,.083),.83))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.116,-.205,.273),31,.238,.144,(1,.951,.892)),
        ((.244,.111,.244),25,.203,.137,(.912,.951,1)),
        ((.118,-.136,.086),5.2,.133,.105,(1,.948,.883))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.061,-.010,.058))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.117,-.008,.019),(.112,-.181,.197),.339),
        "detail": ((.015,-.024,.021),(-.130,-.119,.177),.229),
        "use": ((.000,.000,.144),(.107,-.204,.175),.472),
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
        orient=orient @ Quaternion((0,0,1),math.radians(1.9))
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
    scene.view_settings.exposure=-1.21
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h162-render-",dir=out) as tmpdir:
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
    print("H162 PNG SAVED",dest,flush=True)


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


# END H162 RECIPE
