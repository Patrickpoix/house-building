"""H166 | "Apricot Frost", eight-cube soft silicone freezer tray.
One continuous drafted silicone insert, a separate open carrying frame and
a removable stack lid. One cavity has a modeled thumb-ejection deformation
(native and GLB morph). Ice props and inverted parts are photography-only.
Functional precedent: https://www.oxo.com/covered-silicone-ice-cube-tray-large-cube.html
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

ASSET="H166"
TOP=34.6
UNDER=32.94
PITCH=45.9
X=tuple(PITCH*(i-2.) for i in range(5))
Y=tuple(PITCH*(i-1.) for i in range(3))
W=tuple((PITCH*(i-1.5),PITCH*(j-.5)) for j in range(2) for i in range(4))
SELECT=1
PUSH=10.75
LABEL="Press one cube out"
ROLES=("Tray","Carrier","Standoffs","Lid","LidTabs")
MATS=("H166 apricot matte silicone","H166 toasted sage carrier resin","H166 frosted oat lid")
IN=((TOP,19.80,19.66,4.32),(34.25,19.35,19.21,4.05),(33.30,18.98,18.84,3.83),
    (30.56,18.72,18.63,3.68),(24.19,18.38,18.32,3.51),(16.7,17.93,17.91,3.48),
    (9.47,17.03,16.99,3.48),(6.10,16.48,16.42,3.83),(4.80,15.62,15.59,4.49),
    (4.39,14.21,14.18,4.15),(4.36,0.,0.,0.))
OUT=((UNDER,20.52,20.38,4.63),(31.97,20.4,20.31,4.50),(28.68,20.01,20.0,4.49),
    (22.9,19.64,19.63,4.37),(16.2,19.15,19.13,4.39),(9.13,18.31,18.20,4.33),
    (5.9,17.85,17.71,4.38),(3.35,16.31,16.19,4.36),(2.56,14.4,14.34,4.10),
    (2.16,12.04,12.04,4.11),(1.26,10.14,10.14,4.09),(.27,8.84,8.84,4.00),(.26,0.,0.,0.))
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
    wash=.51*np.cos(t*(5.21*x-4.03*y))+.25*np.sin(t*(8.24*x+7.54*y))
    dust=.54*np.cos(t*(179*x+297*y))+.28*np.sin(t*(319*x-379*y))
    stip=(.5+.5*np.sin(t*(209*x+271*y+.29*wash)))**13
    mold=material(out,MATS[0],np.array((.463,.150,.103),dtype=np.float32)*
                  (1+(.071*wash+.042*dust-.049*stip)[...,None]),
                  .539+.047*wash+.038*stip,.010*(.52*dust-.25*stip+.14*wash),91.)
    carrier=material(out,MATS[1],np.array((.182,.209,.117),dtype=np.float32)*
                     (1+(.061*wash+.034*dust-.024*stip)[...,None]),
                     .457+.041*wash+.035*stip,.009*(.44*dust-.20*stip+.14*wash),92.)
    frosted=plain(MATS[2],(.556,.469,.347),.435)
    f=frosted.node_tree.nodes["Principled BSDF"]
    f.inputs["Transmission Weight"].default_value=.12
    f.inputs["Coat Weight"].default_value=.11
    return mold,carrier,frosted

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
        uv=me.uv_layers.new(name="Silicone and carrier UV charts")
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











def border(a,b,c,d,n=24,k=24):
    return ([(a+(b-a)*i/n,c) for i in range(n)]
            +[(b,c+(d-c)*i/k) for i in range(k)]
            +[(b-(b-a)*i/n,d) for i in range(n)]
            +[(a,d-(d-c)*i/k) for i in range(k)])

def softened(x,y):
    a,b=abs(x),abs(y)
    r=7.9
    u=max(0.,a-(X[-1]-r));v=max(0.,b-(Y[-1]-r))
    if u>0 and v>0:
        k=max(u,v)/math.hypot(u,v)
        x=math.copysign(X[-1]-r+u*k,x)
        y=math.copysign(Y[-1]-r+v*k,y)
    return round(x,8),round(y,8)

def outer():
    P=[(a+(b-a)*i/24,Y[0]) for a,b in zip(X,X[1:]) for i in range(24)]
    P.extend((X[-1],a+(b-a)*i/24) for a,b in zip(Y,Y[1:]) for i in range(24))
    P.extend((b-(b-a)*i/24,Y[-1]) for a,b in reversed(tuple(zip(X,X[1:]))) for i in range(24))
    P.extend((X[0],b-(b-a)*i/24) for a,b in reversed(tuple(zip(Y,Y[1:]))) for i in range(24))
    return [softened(x,y) for x,y in P]

def radial(a,b,r,t):
    u,v=math.cos(t),math.sin(t)
    A,B=0.,max(a,b)*1.5
    for _ in range(28):
        d=(A+B)*.5
        x=max(0.,abs(d*u)-(a-r));y=max(0.,abs(d*v)-(b-r))
        if x*x+y*y<=r*r:A=d
        else:B=d
    return (A+B)*.5

def well_ring(x,y,z,a,b,r,T):
    if not a:return [(x,y,z)]
    return [(x+s*math.cos(t),y+s*math.sin(t),z) for t in T for s in (radial(a,b,r,t),)]

def snap(v):
    v=max(0.,min(1.,v))
    return v*v*(3.-2*v)

def deform(p):
    x,y,z=p
    cx,cy=W[SELECT]
    g=math.hypot((x-cx)/26.,(y-cy)/26.)
    # Smooth independent dishing of one lower membrane; no deck/cage motion.
    q=PUSH*snap((33.65-z)/29.29)
    if g>1.08:q*=1.-snap((g-1.08)/.13)
    return x,y,z+q

def body(silicone):
    m=Mesh();cache={};selected=set()
    def land(P,z):
        I=[]
        for x,y in P:
            key=(z,x,y)
            if key not in cache:
                cache[key]=len(m.v);m.v.append((x,y,z))
            I.append(cache[key])
        return I
    for k in range(2):
        for j in range(4):
            x,y=W[k*4+j]
            P=[softened(u,v) for u,v in border(X[j],X[j+1],Y[k],Y[k+1])]
            T=[math.atan2(v-y,u-x) for u,v in P]
            a=land(P,TOP)
            for z,u,v,r in IN:
                b=m.loop(well_ring(x,y,z,u,v,r,T))
                if k*4+j==SELECT:selected.update(b)
                m.join(a,b);a=b
            a=land(P,UNDER)
            for z,u,v,r in OUT:
                b=m.loop(well_ring(x,y,z,u,v,r,T))
                if k*4+j==SELECT:selected.update(b)
                m.join(b,a);a=b
    P=outer();Q=[land(P,TOP)]
    for z,d in ((34.73,.68),(35.16,1.59),(35.24,2.41),(34.93,3.15),(34.22,3.52),(33.53,3.33),
                 (32.81,2.54),(32.24,1.65),(32.28,.73)):
        U=[]
        for i,(x,y) in enumerate(P):
            p,q=P[i-1],P[(i+1)%len(P)]
            a,b=q[0]-p[0],q[1]-p[1];d0=math.hypot(a,b)
            U.append((x+d*b/d0,y-d*a/d0,z))
        Q.append(m.loop(U))
    Q.append(land(P,UNDER))
    for a,b in zip(Q,Q[1:]):m.join(b,a)
    ob=m.put("Tray | eight deep square seats and individual compressible thumb pads",silicone)
    ob.shape_key_add(name="Basis")
    out=ob.shape_key_add(name=LABEL)
    check(len(out.data)==len(m.v),"Eject shape retains the actual well topology")
    for i,(q,p) in enumerate(zip(out.data,m.v)):
        q.co=tuple(a*.001 for a in (deform(p) if i in selected else p))

def rectangle(x,y,z,a,b,rad,n=30):
    P=[]
    for j,(u,v) in enumerate(((a-rad,b-rad),(-a+rad,b-rad),(-a+rad,-b+rad),(a-rad,-b+rad))):
        for i in range(n):
            t=math.pi*(j+i/(n-1))/2.
            P.append((x+u+rad*math.cos(t),y+v+rad*math.sin(t),z))
    return P

def rail(m,x,y,Q,n=30,closed=False):
    m.add([rectangle(x,y,z,a,b,r,n) for z,a,b,r in Q],close=closed)

def carrier(polymer,frosted):
    m=Mesh()
    rail(m,0.,0.,((29.82,93.0,47.3,9.58),(30.42,96.05,49.79,10.71),(31.36,97.51,50.70,11.42),
                 (34.89,97.48,50.68,11.42),(36.08,96.99,50.21,11.15),(36.53,95.62,49.02,10.66),
                 (36.22,94.55,47.94,10.01),(35.27,94.34,47.76,9.90),(33.47,93.82,47.30,9.70),
                 (32.36,91.77,45.55,9.04),(30.75,91.63,45.45,9.02),(29.82,92.09,46.1,9.11)),closed=True)
    m.put("Carrier | non-spill carrying bridge around a hollow bottom",polymer)
    m=Mesh()
    for sign in (-1,1):
        for s in (-1,1):
            Q=[]
            for z,x,y,a,b,r in ((.17,88.75,49.37,6.44,4.25,2.52),(.70,89.13,49.57,7.37,4.51,2.61),
                         (3.44,89.23,49.61,7.18,4.51,2.65),(17.1,89.8,49.77,5.40,3.47,2.22),
                         (26.62,90.23,49.57,6.02,4.06,2.57),(30.35,90.53,49.39,7.32,4.82,2.75),
                         (31.70,90.65,49.32,7.11,4.33,2.63)):
                Q.append(rectangle(sign*x,s*y,z,a,b,r,24))
            m.add(Q)
    m.put("Standoffs | four supportive posts keep the eight buttons reachable",polymer)
    m=Mesh()
    rail(m,0.,0.,((42.6,92.12,46.27,9.14),(42.91,95.78,49.04,10.66),(42.8,97.48,51.26,11.5),
                 (42.17,98.26,52.24,12.19),(40.73,99.42,53.03,12.96),(35.87,99.41,53.00,12.92),
                 (34.17,98.91,52.73,12.70),(33.68,98.73,52.53,12.61),(33.68,98.04,51.74,12.17),
                 (35.30,98.18,51.80,12.25),(37.60,98.12,51.63,11.99),(39.08,97.47,50.58,11.34),
                 (40.04,95.58,48.81,10.63),(40.28,93.06,46.48,9.11)))
    m.put("Lid | rigid soft frost cover with real deep overlap skirt",frosted)
    m=Mesh()
    for x in (-99.09,99.09):
        rail(m,x,0.,((34.19,5.27,11.38,4.05),(34.71,6.69,12.63,4.54),(37.35,6.52,12.53,4.53),
                     (38.64,5.77,11.69,4.14),(38.83,4.31,10.28,3.91)),20)
    m.put("LidTabs | two rounded finger releases",frosted)

def product(root,out):
    silicone,polymer,frosted=pbr(root,out)
    body(silicone);carrier(polymer,frosted)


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
    print("H166 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K silicone and carrier maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual silicone and carrier microtexture inputs")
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
def largest_gaps(v):
    T=sorted(math.atan2(y,x)%math.tau for x,y,z in v)
    return max(b-a for a,b in zip(T,T[1:]+[T[0]+math.tau]))
def envelope(P,z):
    for (a,*r),(b,*s) in zip(P,P[1:]):
        if b<=z<=a:
            f=(z-a)/(b-a)
            return tuple(u+f*(v-u) for u,v in zip(r,s))
    return P[0 if z>P[0][0] else -2][1:]

def sectional_area(a,b,r):
    return 4*a*b-(4.-math.pi)*r*r

def volume():
    return sum((a-b)*(sectional_area(*x)+sectional_area(*y))*.5 for (a,*x),(b,*y) in zip(IN,IN[1:]))*1.e-3

def fit(sc):
    D={k:surface(part(sc,k)) for k in ROLES}
    C={"Standoffs":4,"LidTabs":2}
    E={"Carrier":0,"Standoffs":8,"LidTabs":4}
    for k,(_,s) in D.items():
        check(s["bodies"]==C.get(k,1) and s["euler"]==E.get(k,2),"Real complete part topology "+k)
    t=D["Tray"][0];d=(0,0,-1);u=(0,0,1)
    floors=[];bottoms=[];mouths=[]
    for x,y in W:
        a=44.-hit(t,x,y,44.,d)
        b=-1.+hit(t,x,y,-1.,u)
        check(abs(a-4.36)<.007 and abs(b-.26)<.007,"Eight separate blind cavities with underside thumb pads")
        floors.append(TOP-a);bottoms.append(a-b)
        mouths.append(hit(t,x,y,33.3,(1,0,0))*2)
        for z in (5.84,12.1,19.65,27.3,32.91):
            a,b,r=envelope(IN,z)
            k=hit(t,x,y,z,(0,1,0))
            q=hit(t,x,y,z,(math.sqrt(.5),math.sqrt(.5),0))
            check(abs(k-b)<.035 and abs(q-radial(a,b,r,math.pi/4))<.09,
                  "Genuine square drafted cube geometry and relieved corner")
    for x in (-89.,89.):
        for y in (-49.42,49.42):
            check(abs(hit(D["Standoffs"][0],x,y,-1.,u)-1.17)<.011,
                  "Support stand actually rests on four coplanar shoulders")
    check(clear(D["Carrier"][0],(0,0,38.),d,39.),"Rigid carrier is open underneath for direct eject access")
    lip=115.-hit(D["Carrier"][0],115.,0.,34.5,(-1,0,0))
    lap=hit(D["Lid"][0],0.,0.,35.30,(1,0,0))
    check(.65<lap-lip<.77,"True removable cover overlap and skirt clearance")
    o=part(sc,"Tray")
    K=o.data.shape_keys
    check(K and len(K.key_blocks)==2,"Both deliverables retain independent thumb-press deformation")
    a,b=K.key_blocks[0],K.key_blocks[1]
    Xc,Yc=W[SELECT];dir_z=[]
    other_max=0.
    for v,q in zip(a.data,b.data):
        x,y,z=[1000*t for t in v.co]
        dz=1000*(q.co[2]-v.co[2])
        if abs(x-Xc)+abs(y-Yc)<.009 and z<5.:
            dir_z.append(dz)
        if abs(x-Xc)>22.2 or abs(y-Yc)>22.2:
            other_max=max(other_max,abs(dz))
    check(len(dir_z)>=2 and min(dir_z)>PUSH-.013 and max(dir_z)<PUSH+.013 and other_max<.002,
          "Only one real underside membrane moves, preserving adjacent wells")
    return dict(cube_wells=8,formed_depth_mm=round(min(floors),4),actual_cube_mouth_mm=round(min(mouths),4),
                geometric_contents_per_cube_ml=round(volume(),4),actual_underside_pad_thickness_mm=round(min(bottoms),4),
                lid_radial_fit_gap_mm=round(lap-lip,4),independent_thumb_ejection_mm=round(min(dir_z),4),
                remaining_cells_motion_mm=round(other_max,5),parts={k:s for k,(_,s) in D.items()})


ICE=((4.48,0.,0.,0.),(4.48,13.77,13.64,4.09),(5.20,14.83,14.74,4.16),
     (6.54,15.93,15.88,3.72),(10.06,16.59,16.54,3.50),(16.88,17.48,17.41,3.47),
     (24.19,17.99,17.95,3.64),(30.28,18.42,18.36,3.79),(31.8,18.31,18.24,3.90),
     (32.35,17.66,17.61,3.79),(32.65,16.49,16.39,3.40),(32.65,0.,0.,0.))
def cube(x,y,dz=0.,angle=0.):
    m=Mesh()
    A=math.radians(angle)
    T=[i*math.tau/100 for i in range(100)]
    L=[]
    for z,a,b,r in ICE:
        P=well_ring(0.,0.,z,a,b,r,T)
        Q=[]
        for k,(u,v,z) in enumerate(P):
            spiral=.085*math.sin(k*.265+z*.72)*min(1.,a/12)
            c,s=math.cos(A),math.sin(A)
            Q.append((x+c*u-s*v+spiral,y+s*u+c*v-spiral,z+dz))
        L.append(Q)
    m.add(L)
    return m

def frost_inside(m,x,y,z):
    # Small frozen cloud core well inside the clear cubic envelope.
    P=[]
    for j in range(19):
        t=math.pi*j/18; qw=math.sin(t);zz=z+4.15*math.cos(t)
        P.append([(x+(5.62+.54*math.sin(a*5+t*.23))*qw*math.cos(a),
                   y+(4.76+.40*math.cos(a*7-t*.44))*qw*math.sin(a),zz)
                   for a in (k*math.tau/70 for k in range(70))]
                  if j not in (0,18) else [(x,y,zz)])
    m.add(P)

def props():
    ice=plain("TMP optically clear freezer ice",(.812,.875,.902),.131)
    shading=ice.node_tree
    n=shading.nodes
    p=n["Principled BSDF"]
    p.inputs["Transmission Weight"].default_value=.97
    p.inputs["IOR"].default_value=1.308
    fog=plain("TMP soft white frost trapped inside ice",(.584,.706,.734),.409)
    f=fog.node_tree.nodes["Principled BSDF"]
    f.inputs["Transmission Weight"].default_value=.48
    cc=Mesh()
    for j in (0,1,4,5,7):
        x,y=W[j]
        dz=PUSH+.24 if j==SELECT else 0.
        cube(x,y,dz).put("TMP clear cube "+str(j+1),ice)
        if j in (1,4):frost_inside(cc,x+.42,y+.76,18.1+dz)
    cube(45.,-78.7,-4.27,23.).put("TMP dispensed ice on the worktop",ice)
    frost_inside(cc,45.1,-79.1,13.6)
    cc.put("TMP frosted centers within select cubes",fog)

def stage_pose(sc,view):
    for k in ("Lid","LidTabs"):
        o=part(sc,k);o.location.y+=.124;o.location.z-=.03345
    if view in ("detail","use"):
        ob=part(sc,"Tray")
        ob.data.shape_keys.key_blocks[1].value=.91 if view=="detail" else 1.
    if view=="detail":
        for k in ("Tray","Carrier","Standoffs"):
            o=part(sc,k);o.rotation_euler.x=math.pi;o.location.z+=.03673
    if view=="use":
        props()


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h166-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H166 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00007
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary muted cedar countertop",(.095,.069,.064),.84))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.156,-.198,.254),25,.183,.130,(1,.951,.892)),
        ((.171,.147,.241),21,.155,.111,(.912,.951,1)),
        ((.122,-.134,.101),3.8,.111,.085,(1,.948,.883))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.003,.039,.028))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((-.001,.059,.022),(.098,-.173,.197),.352),
        "detail": ((-.003,.040,.017),(.093,-.177,.185),.349),
        "use": ((.005,.027,.028),(.133,-.192,.223),.393),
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
    scene.view_settings.exposure=-1.18
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h166-render-",dir=out) as tmpdir:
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
    print("H166 PNG SAVED",dest,flush=True)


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


# END H166 RECIPE
