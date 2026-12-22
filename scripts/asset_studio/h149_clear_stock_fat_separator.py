"""H149 - "Clear Stock": an original bottom-draw gravy/stock fat separator.
One manifold transparent vessel includes a genuine low feed and swept hollow
spout, with a real fitted stopper, hardwood handle and removable lid sieve.
Temporary two-phase liquid pictures only; no fluid physics or safety claims.
Official references for the functional bottom-fed pitcher and spout stopper:
https://www.oxo.com/2-cup-fat-separator.html
https://www.oxouk.com/products/kitchenware/cooking-baking/measuring-scales/fat-separator-500ml/
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail|open|use.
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
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

ASSET="H149"
N=192
YF=.87
Z=(0.,.36,1.14,2.49,4.42,7.21,9.97,11.82,13.70,15.56,17.45,19.31,21.18,23.07,24.96,27.26,
   31.65,41.63,52.14,62.65,72.99,83.17,92.92,102.0,109.18,114.08,116.68,117.71,118.04)
R=(39.2,41.2,42.6,43.9,45.05,45.83,46.2,46.35,46.50,46.65,46.81,46.92,47.04,47.16,47.26,47.37,
   47.62,48.15,48.66,49.19,49.73,50.24,50.79,51.37,51.82,52.09,52.18,52.15,51.62)
J0=6
J1=14
A=91
B=101
PORT_Z=17.46
PIPE_H=123.40
ROLES=("Vessel","Handle","Mounts","Sieve","Stopper")
MATS=("H149 clear pale smoke glass","H149 warmed pearwood","H149 satin champagne metal","H149 tinted clay stopper")
BC={"Mounts":2}
SI_RAD=(7.2,14.32,22.,30.25,38.05,44.90)
SI_DIV=(8,12,16,24,24)
E={"Vessel":0,"Handle":0,"Mounts":4,"Sieve":2-2*sum(SI_DIV),"Stopper":2}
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
    broad=.52*np.sin(t*(4*x+3.79*y))+.28*np.cos(t*(7.9*x-11.2*y))
    wood=.53*np.sin(t*(2.69*x+46.4*y+.52*broad))+.28*np.cos(t*(4.16*x+76*y))
    fine=.59*np.sin(t*(4*x+191*y+.43*wood))+.27*np.cos(t*(8.1*x+286*y))
    pore=(.5+.5*np.cos(t*(7.69*x+229*y+.25*wood)))**12
    pear=material(out,MATS[1],np.array((.443,.209,.087),dtype=np.float32)*
                  (1+(.114*broad+.162*wood+.057*fine-.156*pore)[...,None]),
                  .459+.05*wood+.062*pore,.0137*(.44*wood+.24*fine-.28*pore),48.)
    pear.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.135
    swirl=.59*np.sin(t*(2.1*x+407*y+.16*broad))+.28*np.cos(t*(5.32*x+592*y))
    metal=material(out,MATS[2],np.array((.427,.352,.264),dtype=np.float32)*
                   (1+(.04*broad+.036*swirl)[...,None]),.358+.043*swirl+.026*broad,
                   .0041*(.45*swirl+.16*broad),54.)
    metal.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.85
    glass=plain(MATS[0],(.913,.954,.930),.093)
    shader=glass.node_tree.nodes["Principled BSDF"]
    shader.inputs["Transmission Weight"].default_value=1.
    shader.inputs["IOR"].default_value=1.461
    seal=plain(MATS[3],(.349,.085,.051),.518)
    return glass,pear,metal,seal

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
        uv=me.uv_layers.new(name="Smoked glass exterior and crafted kitchen trim charts")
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

def sp(x,p):
    return math.copysign(abs(x)**p,x)

def bez(P,n,skip=False):
    return [tuple((1.-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d
                  for a,b,c,d in zip(*P)) for j in range(int(skip),n+1) for t in (j/n,)]

def pipe_axis():
    A0=bez(((52.44,PORT_Z),(63.88,PORT_Z),(71.63,27.52),(73.5,46.72)),35)
    A0+=bez((A0[-1],(76.17,74.42),(77.84,107.17),(88.24,123.40)),49,True)
    K=[]
    for j,(x,z) in enumerate(A0):
        x0,z0=A0[max(0,j-1)];x1,z1=A0[min(len(A0)-1,j+1)]
        u,v=x1-x0,z1-z0
        f=math.hypot(u,v)
        T,V=(u/f,v/f),(-v/f,u/f)
        t=j/(len(A0)-1)
        ro=7.46+.16*math.sin(math.pi*2*t)+.72*t**7
        ri=5.39+.05*math.sin(math.pi*t)+.39*t**9
        K.append((x,z,T,V,ro,ri))
    return K

def vessel(m):
    M=Mesh()
    OUT=[];IN=[]
    for j,z in enumerate(Z):
        face=[]
        inner=[]
        zi=z+3.49*math.exp(-(z/4.81)**2)
        for i in range(N):
            t=(i-N//2)*math.tau/N
            x,y=polar(R[j],t)
            u,v=polar(R[j]-(2.43+.32*math.exp(-(z/10.01)**2)),t)
            face.append((x,YF*y,z))
            inner.append((u,YF*v,zi))
        OUT.append(M.loop(face))
        IN.append(M.loop(inner))
    mask=tuple(range(A,B))
    for j in range(len(Z)-1):
        gap=mask if J0<=j<J1 else ()
        M.join(OUT[j],OUT[j+1],gap)
        M.join(IN[j+1],IN[j],gap)
    M.join(M.loop([(0.,0.,0.)]),OUT[0])
    M.join(IN[0],M.loop([(0.,0.,3.49)]))
    M.join(OUT[-1],IN[-1])
    indices=([(J0,i) for i in range(A,B+1)]+[(j,B) for j in range(J0+1,J1+1)]+
             [(J1,i) for i in range(B-1,A-1,-1)]+[(j,A) for j in range(J1-1,J0,-1)])
    O=[OUT[j][i] for j,i in indices]
    I=[IN[j][i] for j,i in indices]
    phase=[math.atan2(M.v[k][2]-PORT_Z,M.v[k][1]) for k in O]
    R0=[];R1=[]
    for x,z,T,V,o,i in pipe_axis():
        for r,Q in ((o,R0),(i,R1)):
            Q.append(M.loop([(x+r*math.sin(a)*V[0],r*math.cos(a),z+r*math.sin(a)*V[1]) for a in phase]))
    M.join(O,R0[0])
    for a,b in zip(R0,R0[1:]):M.join(a,b)
    M.join(R0[-1],R1[-1])
    for a,b in zip(R1,R1[1:]):M.join(b,a)
    M.join(R1[0],I)
    live=sorted({v for face in M.f for v in face})
    remap={v:i for i,v in enumerate(live)}
    M.v=[M.v[v] for v in live]
    M.f=[tuple(remap[v] for v in f) for f in M.f]
    return M.put("Vessel | one hollow glass bowl welded to the true bottom feed and long outlet",m)

def handle(m):
    M=Mesh()
    O=[]
    arc=144
    for k in range(arc):
        t=math.tau*k/arc
        x=-73.03+19.43*sp(math.cos(t),.53)
        z=74.7+39.56*sp(math.sin(t),.50)
        O.append((x,z))
    I=[]
    for x,z in O:
        a=math.atan2(z-75.2,x+72.1)
        d=1./math.hypot(math.cos(a)/11.12,math.sin(a)/29.41)
        I.append((-72.1+d*math.cos(a),75.2+d*math.sin(a)))
    Q=[]
    for y,k in ((-5.88,.073),(-7.02,.034),(-7.55,0.),(0.,0.),(7.55,0.),(7.02,.034),(5.88,.073),
                (4.98,.21),(4.96,.67),(4.73,.91),(4.21,1.),(-4.21,1.),(-4.73,.91),(-4.96,.67),(-4.98,.21)):
        Q.append([(a+k*(c-a),y,b+k*(d-b)) for (a,b),(c,d) in zip(O,I)])
    M.add(Q,close=True)
    return M.put("Handle | original full-loop warm pearwood handhold",m)

def mounts(m):
    M=Mesh()
    for zz,right in ((45.81,-47.20),(104.20,-50.29)):
        segment=((-59.14,5.42,3.19),(-58.86,6.21,3.55),(-57.63,7.45,4.02),
                 (right-1.75,7.79,4.19),(right-.32,7.41,4.02),(right,6.1,3.54))
        M.add([[(x,w*sp(math.cos(j*math.tau/64),.66),zz+h*sp(math.sin(j*math.tau/64),.70))
                for j in range(64)] for x,w,h in segment])
    return M.put("Mounts | two through-wall-following pearwood bridge fixings",m)

def sieve_shape(r,t,z,extension=0.):
    x,y=polar(r+extension,t)
    return x,YF*y,z

def sieve(m):
    M=Mesh()
    rim={}
    def edge(i,k,s,sub=0):
        key=(i,k%N,s,sub)
        if key not in rim:
            r=SI_RAD[i]
            if sub:r+=(SI_RAD[i+1]-r)*sub/4.
            z=108.44+.00081*r*r+1.61*s
            rim[key]=M.loop([sieve_shape(r,(k%N)*math.tau/N,z)])[0]
        return rim[key]
    for i,n in enumerate(SI_DIV):
        k=N//n
        for j in range(n):
            a=j*k+(k//2 if i%2 else 0)
            t=(a+.5*k)*math.tau/N
            R0=.5*(SI_RAD[i]+SI_RAD[i+1])
            dr=min(1.56,.36*(SI_RAD[i+1]-SI_RAD[i]))
            dt=min(1.72,.34*R0*math.tau/n)
            v=[(i,q,0) for q in range(a,a+k+1)]+[(i,a+k,q) for q in range(1,4)]+[
                (i+1,q,0) for q in range(a+k,a-1,-1)]+[(i,a,q) for q in range(3,0,-1)]
            top=[edge(q,w,1.,s) for q,w,s in v]
            bot=[edge(q,w,0.,s) for q,w,s in v]
            rr=[]
            for f,h in ((1.13,1.61),(1.,1.38),(1.,.22),(1.13,0.)):
                boundary=[]
                for k0,k1,k2 in v:
                    rad=SI_RAD[k0]
                    if k2:rad+=(SI_RAD[k0+1]-rad)*k2/4.
                    d0=rad-R0
                    d1=k1*math.tau/N-t
                    n0=math.hypot(d0/dr,d1*R0/dt)/f
                    r=R0+d0/n0
                    boundary.append(sieve_shape(r,t+d1/n0,108.44+.00081*r*r+h))
                rr.append(M.loop(boundary))
            # 'v' lists the smaller radius with increasing tangent; the
            # clockwise loops below order the two opposed skin normals.
            M.join(bot,rr[-1])
            for q,p in zip(rr[::-1],rr[-2::-1]):M.join(q,p)
            M.join(rr[0],top)
    M.join(M.loop([(0.,0.,108.44)]),[edge(0,k,0.) for k in range(N)])
    M.join([edge(0,k,1.) for k in range(N)],M.loop([(0.,0.,110.05)]))
    outer=len(SI_RAD)-1
    layers=[[edge(outer,k,0.) for k in range(N)]]
    for r,z,w in ((46.18,110.26,0.),(47.01,111.11,0.),(48.10,114.99,0.),(48.46,116.40,0.),
                 (49.32,117.44,.05),(50.17,118.04,.13),(52.41,118.04,.56),(52.98,118.31,.93),
                 (53.0,118.94,1.),(52.72,119.37,1.),(51.99,119.56,.88),(49.85,119.43,.26),
                 (48.97,118.73,.045),(48.00,117.57,0.),(47.38,115.78,0.),(46.36,113.27,0.),
                 (45.62,111.99,0.)):
        q=[]
        for k in range(N):
            t=k*math.tau/N
            ext=w*5.17*max(0.,-math.sin(t))**34
            q.append(sieve_shape(r,t,z,ext))
        layers.append(M.loop(q))
    layers.append([edge(outer,k,1.) for k in range(N)])
    for a,b in zip(layers,layers[1:]):M.join(a,b)
    return M.put("Sieve | removable whole-pieces straining tray and lifted finger edge",m)

def stopper(m):
    M=Mesh()
    x,z,T,V,_,_=pipe_axis()[-1]
    P=((-8.02,4.35),(-7.78,4.77),(-7.29,5.12),(-6.67,5.20),(-4.49,5.20),
       (-2.40,5.24),(-.58,5.32),(-.041,5.34),(-.033,8.32),(.39,8.90),
       (1.27,9.06),(2.43,8.68),(3.38,7.74),(4.89,6.01),(6.11,5.21),
       (8.67,5.03),(10.88,5.62),(12.13,6.29),(13.14,6.49),(14.21,6.18),(14.91,5.17))
    M.add([[(x+h*T[0]+r*math.sin(a*math.tau/144)*V[0],r*math.cos(a*math.tau/144),
              z+h*T[1]+r*math.sin(a*math.tau/144)*V[1]) for a in range(144)] for h,r in P])
    return M.put("Stopper | shaped separate silicone air lock plug",m)

def product(root,out):
    glass,wood,metal,seal=pbr(root,out)
    vessel(glass)
    handle(wood)
    mounts(metal)
    sieve(metal)
    stopper(seal)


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
    print("H149 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed pearwood and champagne 2K maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]) and
              any("KHR_materials_transmission" in k.get("extensions",{}) for k in doc["materials"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS[1:3]]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked pearwood and champagne PBR")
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










def capacity(H,fill):
    start=3.62
    A=[]
    for i in range(65):
        z=start+(fill-start)*i/64
        # The opposite (non-spout) wall and left/right cavity are actual glass.
        x=hit(H,0.,0.,z,(-1,0,0))
        y=hit(H,0.,0.,z,(0,1,0))
        A.append(math.pi*x*y)
    return (fill-start)/64.*sum(.5*(a+b) for a,b in zip(A,A[1:]))*.001

def fit(sc):
    B={k:surface(part(sc,k)) for k in ROLES}
    T={k:b[0] for k,b in B.items()}
    V={k:b[1] for k,b in B.items()}
    lo=[min(v["lo_mm"][i] for v in V.values()) for i in range(3)]
    hi=[max(v["hi_mm"][i] for v in V.values()) for i in range(3)]
    dims=[h-l for l,h in zip(lo,hi)]
    check(193.33<dims[0]<193.53 and 96.63<dims[1]<96.82 and 138.73<dims[2]<138.88 and abs(lo[2])<.018 and
          all(v["bodies"]==BC.get(k,1) and v["euler"]==E[k] for k,v in V.items()),
          f"Deep glass cup and genuinely joined underfeed spout {dims,lo,hi}")
    vessel=T["Vessel"]
    for dz in (-1.83,-.41,.08,.51,1.82):
        for y in (-2.59,-1.18,0.,1.11,2.61):
            check(clear(vessel,(24.,y,PORT_Z+dz),(1,0,0),33.5),
                  "Bottom chamber must communicate with the outside spout bore at all inlet gauges")
    hollow=[]
    glasswall=[]
    longitudinal=pipe_axis()
    for j,(x,z,P,Q,o,i) in enumerate(longitudinal):
        # The outlet end is a coplanar annulus, not a transverse section.
        # Gauge it from an inset station and use the independent axial ray.
        if j<4 or j%4 or j==len(longitudinal)-1:continue
        for k in range(16):
            a=(k+.24)*math.tau/16
            u=math.sin(a)
            n=(u*Q[0],math.cos(a),u*Q[1])
            r=hit(vessel,x,0.,z,n)
            D=38.-hit(vessel,x+38.*n[0],38.*n[1],z+38.*n[2],tuple(-p for p in n))
            hollow.append(r)
            # Only use unobstructed outward rays not also seeing the jug.
            if 8<j and math.sin(a)<.23:
                glasswall.append(D-r)
    check(5.27<min(hollow)<5.56 and 5.64<max(hollow)<6.05 and
          1.59<min(glasswall) and max(glasswall)<2.79,
          f"True continuous nozzle bore, not an occluded solid decorated stem {min(hollow),max(hollow),min(glasswall),max(glasswall)}")
    x,z,P,Q,ro,ri=pipe_axis()[-1]
    check(clear(vessel,(x-P[0]*.67,0.,z-P[1]*.67),(P[0],0.,P[1]),12.),
          "Physical open end to the free atmosphere after removing stopper")
    terminal=[]
    for j in range(40):
        a=(j+.19)*math.tau/40
        s=math.sin(a)
        terminal.append(hit(vessel,x-.26*P[0],0.,z-.26*P[1],(s*Q[0],math.cos(a),s*Q[1])))
    check(5.67<min(terminal) and max(terminal)<5.81,"True opening immediately before the flared outlet lip")
    plug=[]
    for j in range(28):
        a=(j+.3)*math.tau/28
        s=math.sin(a); n=(Q[0]*s,math.cos(a),Q[1]*s)
        g=hit(vessel,x-3.7*P[0],0.,z-3.7*P[1],n)
        h=hit(T["Stopper"],x-3.7*P[0],0.,z-3.7*P[1],n)
        plug.append(g-h)
    check(.21<min(plug) and max(plug)<.69,
          f"Independent spout plug geometry fits inside the flared outlet {min(plug),max(plug)}")
    grate=[]
    tip=T["Sieve"]
    for i,n in enumerate(SI_DIV):
        q=math.tau/n
        for j in range(n):
            t=(j+.5)*q+(.5*q if i%2 else 0.)
            r=.5*(SI_RAD[i]+SI_RAD[i+1])
            for dt in (0.,.012):
                xx,yy=polar(r,t+dt)
                check(clear(tip,(xx,YF*yy,107.),(0,0,1),15.),"All actual sieve holes independently open")
                grate.append((xx,yy))
    support=[]
    for j in range(60):
        t=(j+.31)*math.tau/60
        x0,y0=polar(51.65,t)
        a=122.-hit(vessel,x0,y0*YF,122.,(0,0,-1))
        b=107.+hit(tip,x0,y0*YF,107.,(0,0,1))
        support.append(b-a)
    check(max(map(abs,support))<.25 and len(grate)==168,
          f"Removable shallow strainer rests on the rounded vessel rim {min(support),max(support)}")
    seeds=[]
    for z in (45.81,104.20):
        pi=hit(vessel,0.,0.,z,(-1,0,0))
        po=69.-hit(vessel,-69.,0.,z,(1,0,0))
        ma=hit(T["Mounts"],0.,0.,z,(-1,0,0))
        seeds.append((ma-pi,po-ma))
    check(all(.57<a<1.83 and .41<b<1.88 for a,b in seeds) and all(
        clear(T["Handle"],(-72.1+7.8*math.cos(t),-13.,75.2+23.1*math.sin(t)),(0,1,0),26.)
        for t in (k*math.tau/48 for k in range(48))),"Mounts truly attach outside wall and handhold surrounds an open finger passage")
    vol=capacity(vessel,105.)
    check(535.<vol<695. and 85.<105.-PORT_Z<95.,"Stock is drawn substantially below the separate illustrative upper layer")
    return dict(dimensions_mm=[round(d,4) for d in dims],mesh_parts=V,
                proof=dict(proven_inlet_probe_rays=25,feed_center_height_mm=PORT_Z,
                           outlet_height_mm=PIPE_H,
                           sustained_nozzle_inner_diameter_mm=[round(2*min(hollow),4),round(2*max(hollow),4)],
                           representative_glass_tube_wall_mm=[round(min(glasswall),4),round(max(glasswall),4)],
                           flared_open_tip_diameter_mm=[round(2*min(terminal),4),round(2*max(terminal),4)],
                           independent_stop_fit_radial_mm=[round(min(plug),4),round(max(plug),4)],
                           removable_sieve_cut_holes=sum(SI_DIV),verified_sieve_through_rays=len(grate),
                           nominal_ml_at_105mm=round(vol,4),strainer_rest_plane_error_mm=[round(min(support),4),round(max(support),4)]),
                limitations="Digital shape and illustrated layers; no separation efficiency, fluid chemistry, glass strength, sealing, or hot-liquid safety validation.")


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h149-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H149 QA",json.dumps(q),flush=True)
    return sc,q












def inner_radius(z):
    P=[(t+3.49*math.exp(-(t/4.81)**2),r-(2.43+.32*math.exp(-(t/10.01)**2)))
       for t,r in zip(Z,R)]
    for (a,r),(b,s) in zip(P,P[1:]):
        if z<=b:
            return r+(s-r)*(z-a)/(b-a)
    return P[-1][1]

def fluid_material(name,rgb,density,ior):
    m=plain(name,rgb,.104)
    nt=m.node_tree
    sh=nt.nodes["Principled BSDF"]
    sh.inputs["Transmission Weight"].default_value=.94
    sh.inputs["IOR"].default_value=ior
    abs=nt.nodes.new("ShaderNodeVolumeAbsorption")
    abs.inputs["Color"].default_value=(*rgb,1)
    abs.inputs["Density"].default_value=density
    nt.links.new(abs.outputs["Volume"],nt.nodes["Material Output"].inputs["Volume"])
    return m

def temporary_contents():
    stock=fluid_material("SET amber clear stock | temporary",(.724,.314,.085),4.1,1.333)
    oil=fluid_material("SET lighter golden oil layer | temporary",(.892,.689,.238),3.0,1.465)
    for m,z0,z1 in ((stock,3.63,76.62),(oil,76.63,85.11)):
        M=Mesh()
        Q=[[(0.,0.,z0+.02)]]
        for j in range(26):
            z=z0+.029+(z1-z0-.064)*j/25
            r=inner_radius(z)-.21
            if j==0:r-=.42
            Q.append([(r*math.cos(k*math.tau/192),YF*r*math.sin(k*math.tau/192),z) for k in range(192)])
        r=inner_radius(z1)-.21
        Q.append([(r*math.cos(k*math.tau/192),YF*r*math.sin(k*math.tau/192),z1) for k in range(192)])
        Q.append([[0.,0.,z1]])
        M.add(Q)
        M.put("Set layered liquid vessel witness | temporary",m)
    # The narrow branch communicates with stock below the fat-liquid
    # interface. The separate column is deliberately still, not simulated.
    K=pipe_axis()
    M=Mesh()
    Q=[]
    for xx in (43.44,46.1,49.02):
        Q.append([(xx,4.61*math.cos(j*math.tau/72),PORT_Z+4.61*math.sin(j*math.tau/72)) for j in range(72)])
    for x,z,T,V,o,r in K:
        if z>82.37:
            break
        q=min(4.81,r-.36)
        Q.append([(x+q*math.sin(j*math.tau/72)*V[0],q*math.cos(j*math.tau/72),z+q*math.sin(j*math.tau/72)*V[1])
                  for j in range(72)])
    x,z,T,V,o,r=next(p for p in K if p[1]>82.37)
    w=4.81
    # Flat terminal surface of the illustrative aqueous column.
    top=83.76
    Q.append([(x+w*math.sin(j*math.tau/72)*V[0]+T[0]*(top-z-w*math.sin(j*math.tau/72)*V[1])/T[1],
               w*math.cos(j*math.tau/72),top) for j in range(72)])
    M.add(Q)
    M.put("Set continuous lower layer inside glass outlet | temporary",stock)

def stage_pose(sc,view):
    if view in ("open","use"):
        stopper=part(sc,"Stopper")
        # Place the loose insert on the table with a felt-looking small
        # contact shadow rather than moving or editing the actual product.
        a=Matrix.Rotation(math.radians(63.),4,"Y")
        l=Matrix.Rotation(math.radians(12.),4,"Z")@a
        world_vertices=[l@stopper.matrix_world@v.co for v in stopper.data.vertices]
        x=sum(q.x for q in world_vertices)/len(world_vertices)
        y=sum(q.y for q in world_vertices)/len(world_vertices)
        z=min(q.z for q in world_vertices)
        stopper.matrix_world=Matrix.Translation(Vector((.071-x,-.048-y,-z)))@l@stopper.matrix_world
    if view=="open":
        s=part(sc,"Sieve")
        s.location=(.023,-.110,-.10844)
    elif view=="use":
        temporary_contents()


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00004
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary charcoal bark stone kitchen stage",(.104,.082,.065),.84))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.218,-.214,.274),36,.273,.122,(1,.958,.903)),
        ((.195,.150,.205),33,.169,.248,(.907,.951,1)),
        ((.090,-.102,.081),5.0,.084,.175,(1,.946,.892))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0.,0.,.062))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.003,.000,.066),(.117,-.242,.194),.270),
        "detail": ((.055,-.005,.041),(.100,-.162,.102),.153),
        "open": ((.005,-.041,.051),(.122,-.176,.257),.374),
        "use": ((.006,-.001,.063),(.120,-.239,.168),.262),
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
        orient=orient @ Quaternion((0,0,1),math.radians(4.4))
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
    scene.cycles.max_bounces=11
    scene.cycles.transmission_bounces=9
    scene.render.resolution_x=size
    scene.render.resolution_y=round(size*.75)
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium Low Contrast"
    scene.view_settings.exposure=-1.18
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h149-render-",dir=out) as tmpdir:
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
    print("H149 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","open","use"),nargs="?",default="hero")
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











# END H149 RECIPE
