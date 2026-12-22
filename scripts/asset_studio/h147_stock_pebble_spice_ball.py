"""H147 - "Stock Pebble": original lidded immersion cage for stock aromatics.
Two genuinely porous spun bowls, a three-keeper bayonet closure, and a real
oval-link retrieval tether. A kitchen cup-top filter is not this device.
Temporary bay leaf and whole spices only in open loading photography.
Official references for immersed seasoning cages and retrieval functions:
https://www.gefu.com/en/Spice-Infuser-GUSTO/12910
https://www.kuchenprofiusa.com/products/kuchenprofi-giant-herb-spice-ball
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail|open.
"""
import argparse
import json
import math
from pathlib import Path
import re
import random
import struct
import sys
import tempfile

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

ASSET="H147"
N=144
ZR=((0.,6.87),(.39,8.08),(1.28,10.77),(3.10,14.72),(6.45,19.63),(10.55,24.01),
    (15.36,27.65),(20.17,30.18),(25.01,31.69),(29.82,32.69),(34.38,33.12),(35.68,33.25))
DIV=(0,0,0,12,16,18,24,24,24,24,0)
CAP_BASE=36.17
CAP_SCALE=.9814
ROLES=("Basin","Lid","Seat","Skirt","Keepers","Tabs","Eye","Tether","Hook")
MATS=("H147 brushed champagne stainless","H147 toasted copper-body closure accent")
BODY_COUNT={"Keepers":3,"Tabs":3,"Tether":15,"Hook":2}
E={"Basin":2-2*sum(DIV),"Lid":2-2*sum(DIV),"Seat":0,"Skirt":0,"Keepers":6,"Tabs":6,
   "Eye":0,"Tether":0,"Hook":2}
CZ=69.351
LINK_PITCH=8.42
LINK_COUNT=15
UPPER=("Lid","Skirt","Tabs","Eye","Tether","Hook")
THREE=(0.,math.tau/3.,2.*math.tau/3.)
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
    x,y=q[None,:],q[:,None]
    t=math.tau
    drift=.54*np.sin(t*(3.2*x+5.72*y))+.31*np.sin(t*(9.7*x-6.2*y))
    hair=.51*np.sin(t*(2*x+382*y+.188*drift))+.28*np.cos(t*(6*x-569*y+.241*drift))
    spec=.51*np.cos(t*(4*x+176*y))+.32*np.sin(t*(2*x+229*y))
    steel=material(out,MATS[0],np.array((.460,.409,.325),dtype=np.float32)*
                   (1+(.047*drift+.040*hair+.020*spec)[...,None]),.354+.046*hair+.023*spec,
                   .0027*(.48*hair+.17*spec),61.)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.86
    toasty=.43*np.cos(t*(2.36*x+13*y+.48*drift))+.26*np.sin(t*(6.83*x+59*y))+.17*hair
    bronze=material(out,MATS[1],np.array((.391,.199,.110),dtype=np.float32)*
                    (1+(.06*drift+.042*hair+.035*toasty)[...,None]),
                    .389+.054*toasty+.033*hair,.0034*(.51*hair+.23*toasty),36.)
    bronze.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.80
    return steel,bronze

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
    def put(self,role,M,uv_fn=None):
        me=bpy.data.meshes.new(ASSET+" "+role)
        V=[tuple(t*.001 for t in p) for p in self.v]
        me.from_pydata(V,[],self.f)
        check(not me.validate(),role+" has bad indexing")
        me.update()
        me.materials.append(M)
        uv=me.uv_layers.new(name="Spun champagne alloy and warm closure PBR")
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

















def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

def radius(z):
    for (a,r),(b,s) in zip(ZR,ZR[1:]):
        if z<=b+1.e-9:
            return r+(s-r)*(z-a)/(b-a)
    return ZR[-1][1]

def shell_point(z,t,u,lid):
    rad=radius(z)-1.26*u
    p=z+.91*u*math.exp(-(z/4.6)**2)
    if lid:
        r=CAP_SCALE*rad
        p=CAP_BASE+.93*(ZR[-1][0]-p)
    else:
        r=rad
    return r*math.cos(t),r*math.sin(t),p

def perforation(i,j):
    n=DIV[i]
    k=N//n
    s=k//2 if i%2 else 0
    a=j*k+s
    tc=(a+k*.5)*math.tau/N
    z=.5*(ZR[i][0]+ZR[i+1][0])
    arc=radius(z)*math.tau/n
    rr=min(.31*(ZR[i+1][0]-ZR[i][0]),1.48)
    rt=min(.295*arc,1.50)
    return a,k,z,tc,rr,rt

def shell(lid,m):
    M=Mesh()
    D={}
    def shared(i,t,s,sub=0):
        key=(i,t%N,s,sub)
        if key not in D:
            z=ZR[i][0]
            if sub:
                z+=(ZR[i+1][0]-z)*sub/4.
            D[key]=M.loop([shell_point(z,(t%N)*math.tau/N,s,lid)])[0]
        return D[key]
    for i,div in enumerate(DIV):
        if not div:
            for s in (0.,1.):
                a=[shared(i,j,s) for j in range(N)]; b=[shared(i+1,j,s) for j in range(N)]
                M.join(a,b) if s==0 else M.join(b,a)
            continue
        for j in range(div):
            a,k,z,t,rz,rt=perforation(i,j)
            perimeter=([(i,q,0) for q in range(a,a+k+1)]+[(i,a+k,q) for q in range(1,4)]+
                       [(i+1,q,0) for q in range(a+k,a-1,-1)]+[(i,a,q) for q in range(3,0,-1)])
            O=[shared(q,w,0.,sub) for q,w,sub in perimeter]
            I=[shared(q,w,1.,sub) for q,w,sub in perimeter]
            hole=[]
            for s,d in ((0.,1.128),(.20,1.),(.79,1.),(1.,1.128)):
                ring=[]
                for q,w,sub in perimeter:
                    e=ZR[q][0]
                    if sub:e+=(ZR[q+1][0]-e)*sub/4.
                    u=e-z
                    v=w*math.tau/N-t
                    k=math.hypot(u/rz,v*radius(z)/rt)/d
                    ring.append(shell_point(z+u/k,t+v/k,s,lid))
                hole.append(M.loop(ring))
            M.join(O,hole[0])
            for s,t in zip(hole,hole[1:]):M.join(s,t)
            M.join(hole[-1],I)
    outer=M.loop([(0.,0.,CAP_BASE+.93*ZR[-1][0] if lid else 0.)])
    inner=M.loop([(0.,0.,CAP_BASE+.93*(ZR[-1][0]-.91) if lid else .91)])
    M.join(outer,[shared(0,k,0.) for k in range(N)])
    M.join([shared(0,k,1.) for k in range(N)],inner)
    M.join([shared(len(ZR)-1,k,0.) for k in range(N)],[shared(len(ZR)-1,k,1.) for k in range(N)])
    return M.put(("Lid" if lid else "Basin")+" | true recessed liquid pass-through punched spice cage",m)

def ring_part(m,lid=False):
    P=(((31.09,36.19),(32.34,36.19),(32.83,36.40),(33.02,36.70),(33.02,38.43),
        (32.88,38.77),(32.61,39.05),(31.73,39.08),(31.15,38.62),(31.03,38.28))
       if lid else ((31.37,32.68),(32.27,32.63),(33.31,32.75),(34.36,33.01),(35.26,33.48),
        (35.67,34.03),(35.70,34.94),(35.48,35.38),(35.06,35.59),(33.15,35.68),(32.18,35.66),
        (31.60,35.42),(31.36,35.06)))
    M=Mesh()
    M.add([[(r*math.cos(j*math.tau/192),r*math.sin(j*math.tau/192),z) for j in range(192)]
            for r,z in P],close=True)
    return M.put(("Skirt" if lid else "Seat")+" | cleanable concentric rolled locking rail",m)

def sector(P,theta,extent,M):
    n=56
    rows=[]
    for j in range(n+1):
        t=theta+extent*(2*j/n-1.)
        rows.append([(r*math.cos(t),r*math.sin(t),z) for r,z in P])
    # Concave keeper profiles need authored triangulated caps, not ngon fan.
    rings=[M.loop(q) for q in rows]
    for a,b in zip(rings,rings[1:]):M.join(a,b)
    cap=ear(P)
    for f in cap:
        M.flat.add(len(M.f))
        M.f.append(tuple(rings[0][i] for i in reversed(f)))
        M.flat.add(len(M.f))
        M.f.append(tuple(rings[-1][i] for i in f))

def cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

def ear(P):
    order=list(range(len(P)))
    sign=1. if sum(x*b-y*a for (x,y),(a,b) in zip(P,P[1:]+P[:1]))>0 else -1.
    F=[]
    while len(order)>3:
        for i,b in enumerate(order):
            a,c=order[i-1],order[(i+1)%len(order)]
            if cross(P[a],P[b],P[c])*sign<1.e-9:continue
            if any(min(sign*cross(P[r],P[s],P[j]) for r,s in ((a,b),(b,c),(c,a)))>=-1.e-10
                   for j in order if j not in (a,b,c)):continue
            F.append((a,b,c))
            order.remove(b)
            break
        else:
            raise RuntimeError("Non-simple lock arc cross-section")
    F.append(tuple(order))
    return F

def locks(m,tab=False):
    M=Mesh()
    if tab:
        P=((32.04,36.10),(34.75,36.10),(34.99,36.23),(35.02,36.55),(34.97,37.36),
           (34.79,37.52),(32.04,37.52),(31.9,37.39),(31.90,36.29))
    else:
        P=((34.73,34.70),(35.89,34.70),(36.13,35.04),(36.15,38.22),(35.94,38.96),
           (35.56,39.28),(33.71,39.28),(33.35,39.08),(33.23,38.73),(33.23,38.12),
           (33.57,37.94),(35.27,37.94),(35.30,35.44),(34.87,35.41))
    for a in THREE:
        sector(P,a,math.radians(10.4 if tab else 22.25),M)
    return M.put(("Tabs" if tab else "Keepers")+" | three real removable bayonet segments",m)

def bez(P,n):
    Q=[]
    for i in range(n+1):
        t=i/n
        Q.append(tuple((1-t)**3*a+3*t*(1-t)**2*b+3*t*t*(1-t)*c+t**3*d for a,b,c,d in zip(*P)))
    return Q

def chain_axis():
    P=bez(((3.0,0.,76.33),(48.0,0.,84.9),(41.8,0.,4.5),(116.0,0.,4.5)),330)
    Q=[]
    t=0.;k=1
    for j in range(LINK_COUNT+1):
        q=j*LINK_PITCH
        while t+math.dist(P[k-1],P[k])<q:
            t+=math.dist(P[k-1],P[k]);k+=1
        a,b=P[k-1],P[k]
        d=math.dist(a,b)
        u=tuple((y-x)/d for x,y in zip(a,b))
        Q.append((tuple(x+v*(q-t) for x,v in zip(a,u)),u))
    return Q

def torus(M,center,T,U,l,w,r):
    V=(T[1]*U[2]-T[2]*U[1],T[2]*U[0]-T[0]*U[2],T[0]*U[1]-T[1]*U[0])
    surface=[]
    for j in range(56):
        a=j*math.tau/56
        c,s=math.cos(a),math.sin(a)
        n,m=c/l,s/w
        unit=math.hypot(n,m)
        n,m=n/unit,m/unit
        trail=[]
        for k in range(12):
            angle=k*math.tau/12
            q=l*c+r*n*math.cos(angle)
            u=w*s+r*m*math.cos(angle)
            v=r*math.sin(angle)
            trail.append(tuple(e+q*f+u*g+v*h for e,f,g,h in zip(center,T,U,V)))
        surface.append(trail)
    M.add(surface,close=True)

def eye(m):
    M=Mesh()
    torus(M,(0.,0.,CZ+3.07),(0.,0.,1.),(0.,1.,0.),3.78,3.29,.83)
    return M.put("Eye | fixed upper tether eye through true opening",m)

def tether(m):
    M=Mesh()
    for j,(p,T) in enumerate(chain_axis()[:-1]):
        U=(0.,1.,0.) if j%2 else (T[2],0.,-T[0])
        torus(M,p,T,U,5.47,2.55,.61)
    return M.put("Tether | fifteen individually closed alternating interlocked links",m)

def hook(m):
    M=Mesh()
    P,T=chain_axis()[-1]
    U=(0.,1.,0.) if LINK_COUNT%2 else (T[2],0.,-T[0])
    torus(M,P,T,U,5.56,2.61,.72)
    x,y,z=P
    grip=[]
    for a,r in ((-.68,3.06),(-.57,3.13),(-.35,3.23),(-.16,3.32)) + tuple((j*.052,3.34) for j in range(72)):
        X=x+7.13+r*math.cos(a)
        Y=y+r*math.sin(a)
        Z=z+.30+.84*math.sin(a*.68)
        # closed section wire in a J path with raised open outer tip.
        grip.append([(X+.87*math.cos(t*math.tau/18)*math.cos(a),Y+.87*math.cos(t*math.tau/18)*math.sin(a),
                      Z+.87*math.sin(t*math.tau/18)) for t in range(18)])
    M.add(grip)
    return M.put("Hook | true terminal open rim-catching wire",m)

def product(root,out):
    steel,bronze=pbr(root,out)
    shell(False,steel);shell(True,steel)
    ring_part(bronze);ring_part(bronze,True)
    locks(bronze);locks(bronze,True)
    eye(steel);tether(steel);hook(steel)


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
    print("H147 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed spun champagne and toasted alloy 2K maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked spun steel and closure PBR")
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
    B={k:surface(part(sc,k)) for k in ROLES}
    T={k:b[0] for k,b in B.items()}
    V={k:b[1] for k,b in B.items()}
    lo=[min(v["lo_mm"][i] for v in V.values()) for i in range(3)]
    hi=[max(v["hi_mm"][i] for v in V.values()) for i in range(3)]
    dims=[h-l for l,h in zip(lo,hi)]
    check(147.34<dims[0]<147.55 and 71.61<dims[1]<71.69 and 76.0<dims[2]<81.0 and abs(lo[2])<.035 and
          all(q["bodies"]==BODY_COUNT.get(k,1) and q["euler"]==E[k] for k,q in V.items()),
          f"Two immersion bowls, three angular detents and fifteen discrete tether loops {dims,lo,hi}")
    open_count=0
    for lid,key in ((False,"Basin"),(True,"Lid")):
        for i,n in enumerate(DIV):
            for j in range(n):
                a,k,z,t,rz,rt=perforation(i,j)
                for dz in (0.,.18):
                    x,y,p=shell_point(z+dz,t,0.,lid)
                    u,v=math.cos(t),math.sin(t)
                    check(clear(T[key],(x+.75*u,y+.75*v,p),(-u,-v,0.),3.15),
                          f"Inside water passage obstructed: {key}, ring {i+1}, cell {j+1}")
                    open_count+=1
    check(open_count==4*sum(DIV),"Each hemisphere is cut, not simulated with opacity")
    seam=[];floor=[]
    for i in range(84):
        t=(i+.29)*math.tau/84
        x,y=polar(32.16,t)
        a=35.88-hit(T["Basin"],x,y,35.88,(0,0,-1))
        b=35.88+hit(T["Lid"],x,y,35.88,(0,0,1))
        seam.append(b-a)
        x,y=polar(5.48,t)
        floor.append(-.30+hit(T["Basin"],x,y,-.30,(0,0,1)))
    check(.470<min(seam) and max(seam)<.515 and max(map(abs,floor))<.015,
          "Fully closed spice capsule has one constant restrained opening seam and planar foot")
    lock_gap=[]
    rail_gap=[]
    unlocked=0
    bore=[]
    for t0 in THREE:
        for t in (t0-.149,t0-.075,t0,t0+.076,t0+.148):
            for r in (33.61,34.12,34.70):
                x,y=polar(r,t)
                tab=34.+hit(T["Tabs"],x,y,34.,(0,0,1))
                seat=42.-hit(T["Seat"],x,y,42.,(0,0,-1))
                tabtop=42.-hit(T["Tabs"],x,y,42.,(0,0,-1))
                keeper=37.72+hit(T["Keepers"],x,y,37.72,(0,0,1))
                lock_gap.append(keeper-tabtop)
                rail_gap.append(tab-seat)
                x0,y0=polar(r,t+math.radians(38.))
                check(clear(T["Keepers"],(x0,y0,36.24),(0,0,1),5.1),"Turned tab has free straight lift-out path")
                unlocked+=1
            c,s=math.cos(t),math.sin(t)
            x,y=polar(34.80,t)
            stem=hit(T["Keepers"],x,y,36.84,(c,s,0.))
            edge=36.-hit(T["Tabs"],36*c,36*s,36.84,(-c,-s,0.))
            bore.append(34.80+stem-edge)
    check(.399<min(lock_gap) and max(lock_gap)<.51 and .399<min(rail_gap) and max(rail_gap)<.55 and
          .229<min(bore) and max(bore)<.320,
          f"Three hard bayonet bridges capture each tab, with genuinely cleared 38 degree removal track {min(lock_gap),max(lock_gap),min(rail_gap),max(rail_gap),min(bore),max(bore)}")
    u=0.
    for ((a,r),(b,s)) in zip(ZR,ZR[1:]):
        u+=math.pi*(b-a)*((r-1.26)**2+(r-1.26)*(s-1.26)+(s-1.26)**2)/3
    volume=u*(1.+.93*CAP_SCALE**2)/1000.
    check(115.<volume<164.,"Immersion volume is intentionally suitable for stock aromatics, not a cup-edge tea basket")
    return dict(dimensions_mm=[round(t,4) for t in dims],mesh_parts=V,
                proof=dict(punched_through_passages_per_half=sum(DIV),checked_liquid_rays=open_count,
                           nominal_enclosed_volume_ml=round(volume,2),actual_mating_seam_mm=[round(min(seam),4),round(max(seam),4)],
                           closure_tab_axial_clearance_mm=[round(min(lock_gap),4),round(max(lock_gap),4)],
                           closure_rail_under_tab_mm=[round(min(rail_gap),4),round(max(rail_gap),4)],
                           closure_tab_to_keeper_stem_mm=[round(min(bore),4),round(max(bore),4)],
                           bayonet_extraction_rotation_deg=38.,unlocked_lift_rays=unlocked,
                           independent_closed_tether_links=LINK_COUNT),
                limitations="Geometric immersion cage for larger whole herbs/spices; no fluid, fragment filtration, food-contact, thermal or retention performance testing.")


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h147-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H147 QA",json.dumps(q),flush=True)
    return sc,q










def temporary_seasoning():
    bay=plain("Set peppered bay leaves | temporary",(.224,.275,.062),.57)
    bay2=plain("Set dark dried bay edges | temporary",(.135,.174,.034),.56)
    bark=plain("Set real cinnamon curls | temporary",(.347,.120,.042),.62)
    vein=plain("Set raised pale bay midrib | temporary",(.343,.387,.119),.60)
    pepper=plain("Set toasted whole peppercorns | temporary",(.156,.074,.038),.70)
    g=random.Random(14719)
    for j,(x,y,z,a,L,W) in enumerate(((-6.1,-2.4,15.4,.61,32.0,6.95),
                                       (6.32,1.6,14.42,-.66,31.32,6.42),
                                       (-1.2,3.7,18.1,1.3,32.2,7.19))):
        C=Mesh()
        D=Mesh()
        cols=[]
        ca,sa=math.cos(a),math.sin(a)
        for i in range(31):
            s=i/30
            u=L*(s-.5)
            w=(math.sin(math.pi*(s*.983+.008))**.85)*W
            mid=.83*math.sin(s*math.pi)+1.15*math.sin(s*math.tau+.6+j*.83)
            t=z+2.37*math.sin(s*math.pi)+.13*u+.45*math.sin(2*s*math.tau+j*.27)
            q=[]
            for k in range(20):
                b=k*math.tau/20
                v=mid+w*math.cos(b)
                v+=.17*w*math.cos(13*s)*math.cos(b)**7
                zz=t+.22*math.sin(b)-.54*(math.cos(b)**2)*math.sin(s*math.pi)+.13*math.cos(11*s)*math.cos(b)
                q.append((x+u*ca-v*sa,y+u*sa+v*ca,zz))
            cols.append(q)
            if 1<=i<=29:
                D.add([[(x+t0*ca-(mid+.17*math.cos(k*math.tau/8))*sa,
                         y+t0*sa+(mid+.17*math.cos(k*math.tau/8))*ca,t+.245+.087*math.sin(k*math.tau/8))
                         for k in range(8)] for t0 in (u-.43,u+.43)])
        C.add(cols)
        C.put("Set bay leaf "+str(j)+" | temporary",bay if j%2==0 else bay2)
        D.put("Set fine pale bay vein "+str(j)+" | temporary",vein)
    P=Mesh()
    for j in range(12):
        b=j*2.39996
        r=2.31*j**.51
        x,y=r*math.cos(b),r*math.sin(b)
        R=g.uniform(1.23,1.76)
        z=4.0+.38*j
        groups=[[(x,y,z-R)]]
        for i in range(1,10):
            a=i*math.pi/10
            q=[]
            for k in range(18):
                b=k*math.tau/18
                d=1.0+.06*math.cos(4*b+.38*j)*math.sin(4*a)
                q.append((x+d*R*math.sin(a)*math.cos(b),y+d*R*math.sin(a)*math.sin(b),z-R*math.cos(a)))
            groups.append(q)
        groups.append([(x,y,z+R)])
        P.add(groups)
    P.put("Set whole pepper berries | temporary",pepper)
    # Hollow hand-rolled cinnamon tube with an actual open chamber.
    M=Mesh()
    Q=[]
    for u,r in ((-13.,1.4),(-13.35,2.84),(-12.86,3.05),(-9.,2.99),(8.4,2.84),(12.01,2.62),
                (12.42,2.49),(12.10,1.47),(9.48,1.39),(-10.49,1.42)):
        q=[]
        for j in range(48):
            a=j*math.tau/48
            dx=math.cos(a)*r;dy=math.sin(a)*r
            q.append((u*.94+2.32+.34*dx,u*.34-5.22-.94*dx,8.43+u*.069+dy))
        Q.append(q)
    M.add(Q,close=True)
    M.put("Set open cinnamon bark curl | temporary",bark)

def open_for_stage(sc):
    for k in UPPER:
        ob=part(sc,k)
        if k in ("Tether","Hook"):
            ob.hide_render=True
        else:
            ob.rotation_euler.z=math.radians(38.)
            ob.location.x=-.079
            ob.location.y=.007
            ob.location.z=-.03613
    temporary_seasoning()


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view=="open":
        open_for_stage(scene)

    table=-.00008
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary charcoal-olive kitchen backdrop",(.087,.098,.074),.84))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.117,-.174,.221),24,.231,.136,(1,.950,.881)),
        ((.143,.059,.162),20,.197,.123,(.902,.950,1)),
        ((.090,-.114,.090),3.3,.121,.078,(1,.958,.909))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0.,0.,.031))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.025,0.,.034),(.064,-.157,.169),.192),
        "detail": ((.030,-.004,.036),(.098,-.123,.064),.105),
        "open": ((-.036,.002,.020),(.074,-.137,.188),.183),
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
        orient=orient @ Quaternion((0,0,1),math.radians(2.7))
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
    with tempfile.TemporaryDirectory(prefix=".h147-render-",dir=out) as tmpdir:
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
    print("H147 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","open"),nargs="?",default="hero")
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









# END H147 RECIPE
