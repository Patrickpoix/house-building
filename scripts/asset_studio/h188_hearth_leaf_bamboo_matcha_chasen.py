"""H188 | 'Hearth Leaf': original split bamboo matcha chasen.
One truly continuous bamboo wall becomes 112 individually curved,
separately cut tines in two opposing crown layers. Dark textile binding
and continuous in/out lace curve physically around the root. Dedicated
fine powder suspension across a low tea bowl, not a balloon egg whisk
or rotating milk frother. Temporary tea and bowl are not exported.
https://www.kogeistandard.com/craft/white-bamboo-chasen-tea-whisk-shinkazuho/
https://ippodotea.com/products/matcha-whisk-chasen-2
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

ASSET="H188"
ROLES=("Bamboo","Binding","Lace")
MATS=("H188 warm split-surface bamboo","H188 saddle indigo woven tea cord")
LAYERS=56
TEETH=2*LAYERS
SEG=6
ACTIVE=4
N=TEETH*SEG
ROOT=42.18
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
    wave=.56*np.sin(t*(4.17*x-1.64*y))+.27*np.cos(t*(12.19*x+2.88*y))
    bundles=.51*np.cos(t*(154.9*x+4.29*y+.461*wave))+.36*np.sin(t*(219.36*x-11.76*y))
    grain=.55*np.sin(t*(407.1*x+4.97*y))+.21*np.cos(t*(717.99*x-11.4*y))
    cross=.52*np.sin(t*(167.98*x+165.2*y))+.22*np.cos(t*(231.17*x-156.77*y))
    grooves=np.clip(cross+.39*np.cos(t*(167.1*x-198.9*y))-.62,0.,1.)
    straw=material(out,MATS[0],np.array((.465,.305,.139),dtype=np.float32)*
         (1+(.185*bundles+.071*grain+.087*wave-.12*grooves)[...,None]),
         .441+.057*bundles+.051*grain,.0125*(.63*bundles+.31*grain-.35*grooves),71.)
    st=straw.node_tree.nodes["Principled BSDF"]
    st.inputs["Coat Weight"].default_value=.213
    st.inputs["Coat Roughness"].default_value=.433
    thread=material(out,MATS[1],np.array((.061,.065,.096),dtype=np.float32)*
           (1+(.253*cross+.114*wave-.185*grooves)[...,None]),
           .651+.045*cross+.027*bundles,.0081*(.71*cross+.29*grain),70.)
    th=thread.node_tree.nodes["Principled BSDF"]
    for socket,v in (("Sheen Weight",.167),("Sheen Roughness",.521)):
        q=th.inputs.get(socket)
        if q is not None:q.default_value=v
    return straw,thread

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
    a=min(1.,max(0.,a));return a*a*(3.-2.*a)

OUT=((0.,12.315,42.18,.230,.825),(.035,12.771,44.12,.229,.713),
     (.11,14.63,49.71,.242,.545),(.22,17.81,57.31,.261,.379),
     (.37,23.01,68.29,.295,.280),(.52,28.11,78.78,.331,.214),
     (.66,30.55,88.89,.339,.183),(.78,29.74,96.77,.313,.151),
     (.88,27.76,102.24,.253,.125),(.95,25.37,106.64,.182,.093),
     (.985,23.52,108.91,.127,.071),(1.,22.14,109.65,.069,.054))
INN=((0.,12.315,42.18,.230,.825),(.035,12.031,44.12,.228,.714),
     (.11,11.53,49.54,.231,.562),(.22,10.48,56.83,.253,.397),
     (.37,8.75,67.07,.275,.276),(.52,9.53,76.35,.282,.206),
     (.66,10.57,85.41,.254,.165),(.78,10.97,92.05,.217,.138),
     (.88,10.23,97.19,.179,.115),(.95,9.17,101.03,.135,.087),
     (.985,8.21,103.05,.104,.071),(1.,7.41,103.59,.061,.056))

def hermite(f,P):
    if f<=0.:return P[0][1:]
    if f>=1.:return P[-1][1:]
    j=next(j for j in range(len(P)-1) if f<=P[j+1][0])
    a,b=P[j],P[j+1];dx=b[0]-a[0];x=(f-a[0])/dx
    F=x*x*(3.-2.*x);A=x*(1.-x)**2;B=x*x*(x-1.)
    def d(k,i):
        if k==0:return (P[1][i]-P[0][i])/(P[1][0]-P[0][0])
        if k==len(P)-1:return (P[k][i]-P[k-1][i])/(P[k][0]-P[k-1][0])
        s=(P[k+1][i]-P[k][i])/(P[k+1][0]-P[k][0])
        t=(P[k][i]-P[k-1][i])/(P[k][0]-P[k-1][0])
        return 2.*s*t/(s+t) if s*t>0 else 0.
    return tuple((1.-F)*a[i]+F*b[i]+dx*(A*d(j,i)+B*d(j+1,i)) for i in range(1,5))

def az(j,f):
    q=(j*SEG+ACTIVE*.5)*math.tau/N
    amt=(.0075 if j%2==0 else .0137)*ease((f-.12)/.63)
    return q+amt*math.sin(7.17*j+.415)+.014*ease((f-.4)/.6)*math.cos(2.13*j+.61)

def tooth(j,f):
    P=OUT if j%2==0 else INN
    r,z,w,h=hermite(f,P)
    a=az(j,f)
    v=ease((f-.18)/.68)
    r+=v*(.39*math.sin(2.138*j+.71)+.19*math.cos(j*.487))
    z+=v*(.74*math.cos(2.475*j+.21)+.33*math.sin(4.22*j+.12))
    return (r,z,w,h,a)

def culm():
    O=((0.,.08),(4.64,.08),(7.76,.08),(9.09,.083),(10.18,.105),(11.13,.211),
       (11.64,.438),(11.98,.768),(12.09,1.29),(12.18,2.08),(12.24,3.77),(12.19,6.29),
       (12.03,9.72),(12.05,12.71),(12.16,16.32),(12.21,20.31),(12.24,24.44),
       (12.36,26.19),(12.40,27.31),(12.37,28.61),(12.45,31.23),(12.60,34.35),
       (12.77,36.19),(12.87,37.18),(12.91,38.16),(12.97,39.17),(13.04,40.46),
       (13.09,41.25),(13.14,ROOT))
    I=((11.49,ROOT),(11.45,41.21),(11.34,39.57),(11.24,37.01),(11.04,34.52),
       (10.95,31.49),(10.82,27.19),(10.71,22.20),(10.57,17.41),(10.49,12.22),
       (10.37,8.40),(10.13,5.89),(9.87,4.75),(9.42,4.08),(8.57,3.70),
       (7.24,3.55),(3.24,3.42),(0.,3.42))
    T=[j*math.tau/N for j in range(N)]
    def row(r,z):
        if not r:return [(0.,0.,z)]
        d=1.-ease((z-31.3)/(ROOT-31.3))
        return [(r*math.cos(a)+.14*d*math.sin(2.*a),r*(1.-.037*d)*math.sin(a),z) for a in T]
    m=Mesh()
    A=[m.loop(row(r,z)) for r,z in O]
    B=[m.loop(row(r,z)) for r,z in I]
    for n in (A,B):
        for a,b in zip(n,n[1:]):m.join(a,b)
    L=A[-1];R=B[0]
    spaces=[j for j in range(N) if j%SEG>=ACTIVE]
    m.join(L,R,omit=tuple(j for j in range(N) if j not in spaces))
    for j in range(TEETH):
        indices=[(j*SEG+k)%N for k in range(ACTIVE+1)]
        a=[L[k] for k in indices]+[R[k] for k in reversed(indices)]
        for q in range(1,70):
            f=q/69.
            r,z,w,h,t=tooth(j,f)
            r0,z0,*_=tooth(j,max(0.,f-.0002))
            r1,z1,*_=tooth(j,min(1.,f+.0002))
            ds=math.hypot(r1-r0,z1-z0)
            nr,nz=(z1-z0)/ds,-(r1-r0)/ds
            c,s=rad(1.,t)
            def point(u,k):
                E=h*(.882+.118*math.cos(math.pi*u*.5))*k
                rr=r+nr*E;yy=w*u
                return rr*c-yy*s,rr*s+yy*c,z+E*nz
            seq=[-1.+2*k/ACTIVE for k in range(ACTIVE+1)]
            a1=m.loop([point(u,1.) for u in seq]+[point(u,-1.) for u in reversed(seq)])
            m.join(a,a1);a=a1
        m.flat.add(len(m.f));m.f.append(tuple(a))
    return m

def fiber_path(fun,N,r,facets=12):
    def sub(A,B):return tuple(x-y for x,y in zip(A,B))
    def cross(A,B):return (A[1]*B[2]-A[2]*B[1],A[2]*B[0]-A[0]*B[2],A[0]*B[1]-A[1]*B[0])
    def unit(q):
        h=math.sqrt(sum(t*t for t in q));return tuple(v/h for v in q)
    Q=[]
    for j in range(N+1):
        f=j/N;c=fun(f)
        w=unit(sub(fun(min(1.,f+.00001)),fun(max(0.,f-.00001))))
        a=unit(cross(w,(0.,0.,1.)));b=cross(w,a)
        R=[]
        for t in (k*math.tau/facets for k in range(facets)):
            vv=r*(.962+.038*math.cos(3*t-291.3*f))
            R.append(tuple(x+vv*(u*math.cos(t)+v*math.sin(t)) for x,u,v in zip(c,a,b)))
        Q.append(R)
    m=Mesh();m.add(Q);return m

def binding():
    def fun(f):
        a=(3.31*f+.067)*math.tau
        tail=ease((f-.951)/.049)
        node=.41*math.exp(-((f-.706)/.0142)**2)+.24*math.exp(-((f-.747)/.021)**2)
        r=13.13+.18*f+.083*math.sin(3.*a)+node+.68*tail
        z=38.10+3.06*f+.12*math.sin(a+.25)-1.44*tail
        return (*rad(r,a),z)
    return fiber_path(fun,777,.346,16)

def lace():
    def fun(f):
        a=.041+f*(math.tau-.091)
        b=(a-(ACTIVE*.5)*math.tau/N)*LAYERS
        r=12.763+.662*math.cos(b)+.082*math.cos(2.*b+.77)
        z=44.68+.24*math.sin(b+.16)+.072*math.cos(2*a)
        return (*rad(r,a),z)
    return fiber_path(fun,1960,.131,12)

def product(root,out):
    s,t=pbr(root,out)
    def straw(i,x,y,z,p,me):
        a=math.atan2(y,x)/math.tau
        # Calm polar fiber flow. The narrow seam is unwrapped face-by-face
        # so atlas interpolation never bridges the textured fiber direction.
        J=[me.vertices[k].co for k in p.vertices]
        marks=[math.atan2(q.y,q.x)/math.tau for q in J if abs(q.y)+abs(q.x)>.00012]
        crossing=bool(marks) and max(marks)-min(marks)>.52
        if crossing and a<0.:a+=1.
        return (.5+.61*a+z*.338, .31+5.47*z)
    culm().put("Bamboo | one continuous culm splitting into 112 true two-tier curled tines",s,straw)
    binding().put("Binding | three wrapped turns with a real returning tail in saddle indigo thread",t,
                  lambda _,x,y,z,p,m:(.5+x*19.12+z*9.41,.5+y*17.11+z*7.12))
    lace().put("Lace | continuous hand-over-hand warp at the tine roots",t,
               lambda _,x,y,z,p,m:(.5+x*19.18+z*8.38,.5+y*18.74+z*5.17))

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
    print("H188 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K bamboo fiber and braided thread maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual embedded bamboo fiber and braided thread PBR diffuse, roughness and normal")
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
def parameter(j,z):
    a,b=0.,1.
    for _ in range(25):
        m=.5*(a+b)
        if tooth(j,m)[1]<z:a=m
        else:b=m
    return .5*(a+b)

def fit(sc):
    T={k:surface(part(sc,k)) for k in ROLES}
    Q={k:v for k,(_,v) in T.items()}
    check(all(q["bodies"]==1 and q["euler"]==2 for q in Q.values()),
          "One genuinely continuous culm, one genuine wrapping and one actual lace")
    B,H,L=(T[k][0] for k in ROLES)
    U,D=(0.,0.,1.),(0.,0.,-1.)
    bound=[];tips={"outer":[],"inner":[]};air=[];bamboo=[];gaps=0;cord=[]
    for j in range(TEETH):
        outer=j%2==0
        k="outer" if outer else "inner"
        P=(64.51,80.78,94.11,104.41) if outer else (55.49,73.57,92.37,100.24)
        for h in P:
            f=parameter(j,h)
            r,z,w,w2,a=tooth(j,f)
            ca,sa=rad(1.,a);v=(ca,sa,0.);nv=(-ca,-sa,0.)
            if outer:
                inside=16.01+hit(B,16.01*ca,16.01*sa,h,v)
                outside=36.-hit(B,36.*ca,36.*sa,h,nv)
            else:
                inside=hit(B,0.,0.,h,v)
                outside=15.94-hit(B,15.94*ca,15.94*sa,h,nv)
            check(.103<outside-inside<1.31 and abs(.5*(outside+inside)-r)<.62,
                  f"Tine {j} {k} section at z{h} is actual split lamella: {(outside-inside):.6f} mm")
            bamboo.append(outside-inside)
            if h==P[-1]:tips[k].append(.5*(inside+outside))
        # Same-layer adjacent teeth are physically optically separate.
        h=86.23
        a=tooth(j,parameter(j,h))[-1]
        j2=(j+2)%TEETH
        b=tooth(j2,parameter(j2,h))[-1]
        w=a+.5*((b-a)%math.tau)
        x,y=rad(1.,w)
        r0,r1=(16.1,21.5) if outer else (0.,15.8)
        check(clear(B,(r0*x,r0*y,h),(x,y,0.),r1),"True open tine slot, not brush shading or translucent card")
        gaps+=1
    for i in range(44):
        a=.018+i*math.tau/44;c,s=rad(1.,a)
        for r in (.03,4.73,8.11):
            bot=16.45-hit(B,r*c,r*s,16.45,D)
            lo=-.53+hit(B,r*c,r*s,-.53,U)
            check(3.31<bot-lo<3.70,"Real recessed bamboo node at foot, not solid cylindrical prop")
            bound.append(bot-lo)
            check(clear(B,(r*c,r*s,11.0),U,39.),"Genuinely hollow split culm")
            air.append(1)
        check(not clear(H,(12.8*c,12.8*s,37.),U,6.5) or
              not clear(H,(13.16*c,13.16*s,37.),U,6.5),
              "Physical cord surrounds the bamboo handle")
        if i%2==0:
            w=hit(L,0.,0.,44.68,(c,s,0.)) if not clear(L,(0.,0.,44.68),(c,s,0.),17.) else None
            if w is not None:cord.append(w)
    check(len(cord)>=5,"Interlacing thread is discoverable as actual geometry")
    return dict(parts=Q,outer_tines_qualified=len(tips["outer"]),inner_tines_qualified=len(tips["inner"]),
                actual_tine_sections_tested=len(bamboo),tine_section_thickness_mm=[round(min(bamboo),5),round(max(bamboo),5)],
                clear_same_layer_slot_proofs=gaps,true_handle_hollow_ray_count=len(air),
                outer_distal_ring_range_mm=[round(min(tips["outer"]),5),round(max(tips["outer"]),5)],
                inner_distal_ring_range_mm=[round(min(tips["inner"]),5),round(max(tips["inner"]),5)],
                handle_node_thickness_mm=[round(min(bound),5),round(max(bound),5)])

def lathe_prop(P,mat,name,kind=0):
    n=240;m=Mesh();Q=[]
    for r,z in P:
        R=[]
        for a in (i*math.tau/n for i in range(n)):
            vib=(.33*math.cos(3*a+.73)+.16*math.cos(7*a-1.06)) if kind==1 else (.33*math.cos(5*a)+.32*math.sin(13*a+.38))
            rr=r+vib*ease(r/38.)
            ZZ=z+(vib*.44 if kind==1 else vib*.59)*ease(r/36.)
            R.append((*rad(rr,a),ZZ))
        Q.append(R if r else [(0.,0.,z)])
    m.add(Q);return m.put(name,mat)

def tea():
    clay=plain("TMP iron-violet low tea bowl",(.164,.103,.111),.415)
    green=plain("TMP opaque warm matcha suspension",(.208,.261,.064),.566)
    for m,n,k in ((clay,127.,.306),(green,184.,.454)):
        t=m.node_tree
        a=t.nodes.new("ShaderNodeTexNoise");a.inputs["Scale"].default_value=n
        b=t.nodes.new("ShaderNodeBump");b.inputs["Distance"].default_value=.00034;b.inputs["Strength"].default_value=k
        t.links.new(a.outputs["Fac"],b.inputs["Height"])
        t.links.new(b.outputs["Normal"],t.nodes["Principled BSDF"].inputs["Normal"])
    lathe_prop(((0.,.14),(28.81,.14),(33.19,.22),(35.17,.69),(36.72,1.71),(37.21,3.91),
       (40.12,5.54),(45.89,8.42),(50.61,13.29),(55.78,20.31),(59.66,28.24),(62.01,37.12),
       (62.72,44.19),(62.86,48.42),(62.56,50.01),(61.56,50.85),(60.42,50.91),
       (59.71,50.52),(59.34,49.61),(59.13,45.17),(58.41,38.36),(56.13,29.73),(52.36,21.31),
       (47.92,15.39),(42.58,11.43),(36.41,8.61),(29.68,7.54),(18.83,7.32),(0.,7.32)),
       clay,"TMP hand-thrown warm violet tea bowl",1)
    lathe_prop(((0.,11.42),(23.48,11.42),(37.01,12.53),(43.64,17.11),(48.08,23.39),
       (50.72,28.81),(50.91,30.69),(49.91,31.05),(46.33,31.12),(37.89,31.30),
       (31.26,31.58),(23.41,31.54),(13.98,31.22),(8.57,31.03),(3.41,30.92),(0.,30.93)),
       green,"TMP low matcha surface with mild bowl ripples",2)

SHOTS={
    "hero":((.000,.001,.056),(.119,-.172,.098),.176),
    "detail":((.001,.003,.092),(.105,-.102,.112),.101),
    "use":((.000,.000,.064),(.114,-.176,.141),.219),
    "join":((.000,-.005,.043),(.117,-.147,.046),.056),
}

def stage_pose(sc,view):
    if view=="use":
        P=(Matrix.Translation((.001,0.,.0296))@Matrix.Rotation(math.pi-.151,4,"X")@
           Matrix.Translation((0.,0.,-.107)))
        for k in ROLES:
            o=part(sc,k);o.matrix_world=P@o.matrix_world
        tea()

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h188-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H188 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.096,.066,.054),.837))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.171,-.157,.188),17.53,.153,.133,(1,.940,.859)),
        ((.179,.137,.224),21.60,.142,.130,(.908,.949,1)),
        ((.140,-.153,.106),4.73,.127,.164,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.001,-.007,.066))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.07
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h188-render-",dir=out) as tmpdir:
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
    print("H188 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use","join"),nargs="?",default="hero")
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


# END H188 RECIPE
