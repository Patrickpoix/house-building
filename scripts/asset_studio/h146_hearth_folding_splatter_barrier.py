"""H146 - "Hearth Fold": an original freestanding accordion splatter barrier.
Three smooth upright enamel panels, four real interleaving hinge locations,
soft lower shoes, and editable swing axes. No real splash or heat test.
An unheated illustrative pan is only in the use photo, not the product.
Functional references for side-guard functions and storage:
https://www.yamazakihome.com/en/products/h10481
https://www.aux-ltd.co.jp/docs/rangeguard_NEWS%20_RELEASE.pdf
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail|folded|use.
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

ASSET="H146"
HX=196.0
HY=7.8
OPEN=math.radians(82.5)
BAYS=(42.,186.)
STATIC=(-14.28,-5.59,5.59,14.28)
SWING=(-5.28,5.28)
ROLES=("Center","CenterShoe")+tuple(prefix+k for k in ("L","R") for prefix in
    ("Panel","Shoe","FixKnuckles","SwingKnuckles","FixLeaves","SwingLeaves","Pins"))
MATS=("H146 bone-oat satin enamel","H146 brushed rosy bronze hardware","H146 cacao soft lower shoes")
BODY_COUNT={prefix+k:n for k in ("L","R") for prefix,n in
    (("FixKnuckles",4),("SwingKnuckles",2),("FixLeaves",4),("SwingLeaves",2),("Pins",2))}
E={prefix+k:number for k in ("L","R") for prefix,number in
    (("FixKnuckles",0),("SwingKnuckles",0),("FixLeaves",8),("SwingLeaves",4),("Pins",4))}
PIVOTS=tuple(prefix+k for k in ("L","R") for prefix in ("Panel","Shoe","SwingKnuckles","SwingLeaves"))
OUTLINE=((-188.95,5.45),(188.95,5.45),(189.75,9.55),(189.75,252.75),(188.71,261.56),
         (183.10,268.38),(176.23,270.32),(-176.23,270.32),(-183.10,268.38),(-188.71,261.56),
         (-189.75,252.75),(-189.75,9.55))
WING=((7.93,5.45),(181.81,5.45),(183.42,8.67),(183.42,231.72),(182.22,239.47),(177.80,244.97),
      (170.21,247.99),(26.42,267.14),(15.68,267.21),(9.55,263.07),(7.92,255.96),(7.83,12.04))
SOLE=((-5.94,.08),(-5.17,0.),(5.17,0.),(5.94,.08),(6.30,.56),(6.43,1.26),(6.42,4.32),
      (6.10,6.15),(5.48,7.63),(4.44,8.93),(3.17,9.48),(2.16,9.37),(1.54,8.84),(1.43,7.79),
      (1.43,5.45),(-1.43,5.45),(-1.43,7.79),(-1.54,8.84),(-2.16,9.37),(-3.17,9.48),
      (-4.44,8.93),(-5.48,7.63),(-6.10,6.15),(-6.42,4.32),(-6.43,1.26),(-6.30,.56))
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
    d=.59*np.sin(t*(3.6*x+3.4*y))+.25*np.cos(t*(9.3*x-6*y))
    m=.55*np.sin(t*(211*x+313*y))+.27*np.cos(t*(417*x-227*y))+.14*np.sin(t*(373*x+555*y))
    enamel=material(out,MATS[0],np.array((.548,.429,.310),dtype=np.float32)*
                    (1+(.063*d+.029*m)[...,None]),.417+.034*d+.048*m,.008*(.48*m+.15*d),239.)
    enamel.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.187
    grain=.56*np.cos(t*(2.2*x+412*y+.16*d))+.31*np.sin(t*(6.6*x-269*y))
    brass=material(out,MATS[1],np.array((.330,.217,.141),dtype=np.float32)*
                   (1+(.063*grain+.056*d)[...,None]),.364+.052*grain+.022*m,
                   .0035*(.48*grain+.15*m),25.)
    brass.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.78
    foot=plain(MATS[2],(.207,.083,.051),.66)
    return enamel,brass,foot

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
        uv=me.uv_layers.new(name="Enamel and brushed hardware charts")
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















def cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

def polygon_area(P):
    return .5*sum(x*b-y*a for (x,y),(a,b) in zip(P,P[1:]+P[:1]))

def cap_faces(P):
    order=list(range(len(P)))
    if polygon_area(P)<0:order.reverse()
    F=[]
    while len(order)>3:
        for i,b in enumerate(order):
            a,c=order[i-1],order[(i+1)%len(order)]
            if cross(P[a],P[b],P[c])<=1.e-9:continue
            if any(min(cross(P[k],P[m],P[j]) for k,m in ((a,b),(b,c),(c,a)))>=-1e-10
                   for j in order if j not in (a,b,c)):continue
            F.append((a,b,c))
            order.remove(b)
            break
        else:
            raise RuntimeError("Non-simple authored part contour")
    F.append(tuple(order))
    return F

def round_path(P,sizes):
    Q=[]
    for i,p in enumerate(P):
        a,b=P[i-1],P[(i+1)%len(P)]
        t=min(sizes[i],.41*math.dist(a,p),.41*math.dist(b,p))
        if abs(cross(a,p,b))<1.e-5:
            Q.append(p)
            continue
        A=tuple(z+(u-z)*t/math.dist(a,p) for z,u in zip(p,a))
        B=tuple(z+(u-z)*t/math.dist(b,p) for z,u in zip(p,b))
        for j in range(9):
            q=j/8.
            Q.append(tuple(x*(1-q)**2+2*p*q*(1-q)+y*q*q for x,p,y in zip(A,p,B)))
    return Q

def world(s,u,v,z,angle=OPEN):
    if s==0:return u,v,z
    c,w=math.cos(angle),math.sin(angle)
    return s*(HX+u*c-v*w),HY+u*w+v*c,z

def first(s):
    return "L" if s<0 else "R"

def pivot(ob,s):
    if s:
        p=Vector((.001*s*HX,.001*HY,0.))
        ob.data.transform(Matrix.Translation(-p))
        ob.location=p
    return ob

def caps(M,P,rings,forward=True):
    F=cap_faces(P)
    for face in F:
        for i,order in ((0,reversed(face)),(-1,face)):
            M.flat.add(len(M.f))
            M.f.append(tuple(rings[i][k] for k in order))

def panel(s,m):
    M=Mesh()
    path=round_path(WING if s else OUTLINE,(2.7,3.12,2.0,7.5,5.3,2.5,2.8,3.0,3.0,2.0,4.2,3.2))
    uc=92. if s else 0.
    zc=139.
    O=[]
    for h,ux,uz in ((-1.56,.993,.992),(-1.51,.997,.996),(-1.32,.999,.999),(-.94,1.,1.),
                   (.94,1.,1.),(1.32,.999,.999),(1.51,.997,.996),(1.56,.993,.992)):
        polygon=[(uc+(u-uc)*ux,zc+(z-zc)*uz) for u,z in path]
        q=[world(s,u,h-(HY if s else 0.),z) for u,z in polygon]
        O.append(M.loop(q))
    # xz-positive section is normal -y, so reverse the loft for ascending y.
    for a,b in zip(O,O[1:]):
        if polygon_area(path)>0:
            M.join(a[::-1],b[::-1])
        else:
            M.join(a,b)
    F=cap_faces(path)
    for face in F:
        M.flat.add(len(M.f));M.f.append(tuple(O[0][k] for k in face))
        M.flat.add(len(M.f));M.f.append(tuple(O[-1][k] for k in reversed(face)))
    key="Panel"+first(s) if s else "Center"
    return pivot(M.put(key+" | rounded solid cleanable enamel baffle",m),s)

def shoe(s,m):
    M=Mesh()
    if s:
        bounds=(13.31,15.82,19.35,171.88,175.04,177.19)
    else:
        bounds=(-183.,-180.4,-176.9,176.90,180.40,183.)
    Q=[]
    for u,w in zip(bounds,(.84,.95,1.,1.,.95,.84)):
        Q.append(M.loop([world(s,u,v*w-(HY if s else 0.),4.44+(z-4.44)*w) for v,z in SOLE]))
    for a,b in zip(Q,Q[1:]):
        M.join(a,b) if polygon_area(SOLE)>0 else M.join(a[::-1],b[::-1])
    caps(M,SOLE,Q)
    key="Shoe"+first(s) if s else "CenterShoe"
    return pivot(M.put(key+" | continuous soft U-section countertop shoe",m),s)

def spans(moving):
    if moving:
        return [(z+SWING[0],z+SWING[1]) for z in BAYS]
    return [(z+STATIC[0],z+STATIC[1]) for z in BAYS]+[(z+STATIC[2],z+STATIC[3]) for z in BAYS]

def knuckles(s,moving,m):
    M=Mesh()
    for a,b in spans(moving):
        p=((2.18,a),(2.11,a+.16),(2.068,a+.48),(2.068,b-.48),(2.11,b-.16),(2.18,b),
           (4.39,b),(4.68,b-.19),(4.81,b-.49),(4.81,a+.49),(4.68,a+.19),(4.39,a))
        M.add([[world(s,r*math.cos(j*math.tau/72),r*math.sin(j*math.tau/72),z,
                      OPEN if moving else 0.) for j in range(72)] for r,z in p],close=True)
    key=("SwingKnuckles" if moving else "FixKnuckles")+first(s)
    ob=M.put(key+" | interleaved through-bored hinge sleeves",m)
    return pivot(ob,s) if moving else ob

def leaf(s,moving,m):
    M=Mesh()
    sign=1. if moving else -1.
    A=(sign*13.83,-7.80)
    B=(sign*3.91,-.22)
    theta=math.atan2(B[1]-A[1],B[0]-A[0])
    path=[(B[0]+1.43*math.cos(theta-math.pi/2+j*math.pi/24),
           B[1]+1.43*math.sin(theta-math.pi/2+j*math.pi/24)) for j in range(25)]
    path +=[(A[0]+1.49*math.cos(theta+math.pi/2+j*math.pi/24),
             A[1]+1.49*math.sin(theta+math.pi/2+j*math.pi/24)) for j in range(25)]
    for a,b in spans(moving):
        z=.5*(a+b)
        q=[]
        for dz,w in ((-2.53,.89),(-2.32,1.),(2.32,1.),(2.53,.89)):
            q.append([world(s,(u-A[0])*1.+A[0],A[1]+w*(v-A[1]),z+dz,OPEN if moving else 0.) for u,v in path])
        M.add(q)
    key=("SwingLeaves" if moving else "FixLeaves")+first(s)
    ob=M.put(key+" | hardware lever connector to enamel edge",m)
    return pivot(ob,s) if moving else ob

def pins(s,m):
    M=Mesh()
    p=((2.32,-15.81),(2.72,-15.66),(2.98,-15.33),(2.99,-15.04),(2.73,-14.79),
       (2.08,-14.66),(1.893,-14.48),(1.893,14.48),(2.08,14.66),(2.73,14.79),
       (2.99,15.04),(2.98,15.33),(2.72,15.66),(2.32,15.81))
    for z in BAYS:
        M.add([[world(s,r*math.cos(j*math.tau/72),r*math.sin(j*math.tau/72),z+u,0.)
               for j in range(72)] for r,u in p])
    return M.put("Pins"+first(s)+" | captured hinge pin at both elevations",m)

def product(root,out):
    enamel,brass,foot=pbr(root,out)
    panel(0,enamel)
    shoe(0,foot)
    for s in (-1,1):
        panel(s,enamel)
        shoe(s,foot)
        for moving in (False,True):
            knuckles(s,moving,brass)
            leaf(s,moving,brass)
        pins(s,brass)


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
    print("H146 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed enamel and metal 2K maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked enamel and brushed hardware PBR")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only intended product meshes")
    for k in PIVOTS:
        s=1 if k.endswith("R") else -1
        check((part(sc,k).matrix_world.translation-Vector((.001*s*HX,.001*HY,0.))).length<.00002,
              "The actual editable vertical swing axis must survive both formats")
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







def poly_hull(P):
    keys=sorted({(round(x,7),round(y,7)) for x,y in P})
    low=[]
    for q in keys:
        while len(low)>1 and cross(low[-2],low[-1],q)<=1.e-8:low.pop()
        low.append(q)
    up=[]
    for q in reversed(keys):
        while len(up)>1 and cross(up[-2],up[-1],q)<=1.e-8:up.pop()
        up.append(q)
    return low[:-1]+up[:-1]

def sep2d(A,B):
    clear=-999.
    for P in (A,B):
        for (x,y),(a,b) in zip(P,P[1:]+P[:1]):
            u,v=y-b,a-x
            norm=math.hypot(u,v)
            u,v=u/norm,v/norm
            pa=[i*u+j*v for i,j in A]
            pb=[i*u+j*v for i,j in B]
            clear=max(clear,min(pb)-max(pa),min(pa)-max(pb))
    return clear

def measured_points(ob):
    return [tuple(1000.*k for k in ob.matrix_world@v.co) for v in ob.data.vertices]

def project_turn(P,s,angle):
    a=s*(angle-OPEN)
    c,t=math.cos(a),math.sin(a)
    return [(s*HX+c*(x-s*HX)-t*(y-HY),HY+t*(x-s*HX)+c*(y-HY),z) for x,y,z in P]

def sweep(sc):
    fixed=[measured_points(part(sc,k)) for k in ("Center","CenterShoe")]
    center=poly_hull([q[:2] for k in fixed for q in k])
    A={s:[q for p in ("Panel","Shoe") for q in measured_points(part(sc,p+first(s)))] for s in (-1,1)}
    motion=[]
    for j in range(65):
        phi=OPEN+j*(math.pi-OPEN)/64.
        left,right=(poly_hull([p[:2] for p in project_turn(A[s],s,phi)]) for s in (-1,1))
        motion.append(min(sep2d(center,left),sep2d(center,right),sep2d(left,right)))
    closed=[q for P in fixed for q in P]+[q for s,P in A.items() for q in project_turn(P,s,math.pi)]
    return min(motion),motion[-1],max(q[1] for q in closed)-min(q[1] for q in closed)

def fit(sc):
    B={k:surface(part(sc,k)) for k in ROLES}
    T={k:b[0] for k,b in B.items()}
    V={k:b[1] for k,b in B.items()}
    lo=[min(v["lo_mm"][i] for v in V.values()) for i in range(3)]
    hi=[max(v["hi_mm"][i] for v in V.values()) for i in range(3)]
    dims=[h-l for l,h in zip(lo,hi)]
    check(465.08<dims[0]<465.49 and 194.91<dims[1]<195.33 and 270.23<dims[2]<270.42 and abs(lo[2])<.012 and
          all(q["bodies"]==BODY_COUNT.get(k,1) and q["euler"]==E.get(k,2) for k,q in V.items()),
          f"Whole self-standing panel shield, 4 separate axis pins, and true interleaved cylinders {dims,lo,hi}")
    thick=[];planted=[]
    for s in (-1,0,1):
        key="Panel"+first(s) if s else "Center"
        shoe="Shoe"+first(s) if s else "CenterShoe"
        v=(-s*math.sin(OPEN),math.cos(OPEN),0.) if s else (0.,1.,0.)
        for u in ((30.,76.,148.) if s else (-147.,0.,147.)):
            for z in (35.12,109.19,204.3):
                x,y,_=world(s,u,(-HY if s else 0.),0.)
                thick.append(hit(T[key],x,y,z,v)+hit(T[key],x,y,z,tuple(-t for t in v)))
            x,y,_=world(s,u,(-HY if s else 0.),0.)
            planted.append(-.71+hit(T[shoe],x,y,-.71,(0,0,1)))
            # Within the deep U valley, the full enclosure extends above the
            # actual plate floor; plate floor and rail touch at their plane.
            edge=-1.+hit(T[key],x,y,-1.,(0,0,1))
            recess=14.-hit(T[shoe],x,y,14.,(0,0,-1))
            check(abs(edge-recess)<.065,"Plate floor genuinely seats on the sole's inner bed")
    check(all(3.102<t<3.139 for t in thick) and max(map(abs,planted))<.019,
          "Three non-perforated smooth baffles supported by all three removable lower rails")
    gaps=[]; axial=[]; preloads=[]
    for side in (-1,1):
        k=first(side)
        x=side*HX;y=HY
        for z in BAYS:
            for key,zz in (("FixKnuckles",z-9.90),("FixKnuckles",z+10.11),("SwingKnuckles",z)):
                for j in range(32):
                    t=(j+.24)*math.tau/32
                    d=(math.cos(t),math.sin(t),0.)
                    a=hit(T[key+k],x,y,zz,d)
                    b=hit(T["Pins"+k],x,y,zz,d)
                    gaps.append(a-b)
            for s in (-1,1):
                v=(0.,0.,s)
                a=hit(T["FixKnuckles"+k],x+3.22,y,z,v)
                b=hit(T["SwingKnuckles"+k],x+3.22,y,z,v)
                axial.append(a-b)
            for M in (False,True):
                key=("SwingLeaves" if M else "FixLeaves")+k
                u=13.70 if M else -13.70
                xx,yy,_=world(side,u,-7.8,0.,OPEN if M else 0.)
                zz=z if M else z-9.92
                tag=T["Panel"+k] if M else T["Center"]
                sign=(-side*math.sin(OPEN),math.cos(OPEN),0.) if M else (0.,1.,0.)
                frame=hit(tag,xx,yy,zz,sign)
                bite=hit(T[key],xx,yy,zz,sign)
                preloads.append((frame,bite))
    check(.155<min(gaps) and max(gaps)<.194 and .27<min(axial) and max(axial)<.35 and
          all(1.40<a<1.76 and .29<b-a<.53 for a,b in preloads),
          f"Four working hinge journals, separated interleaving barrels and attached leaves {min(gaps),max(gaps),min(axial),max(axial),preloads}")
    motion,final,depth=sweep(sc)
    check(motion>2.32 and final>2.32 and 27.9<depth<29.1,
          f"Collision-free sweep and honest compact folded envelope {motion,final,depth}")
    return dict(dimensions_mm=[round(t,4) for t in dims],mesh_parts=V,
                proof=dict(count_opaque_barrier_panels=3,independent_full_height_fold_axes=2,
                           captured_double_anchor_pin_count=4,actual_hardware_axial_gap_mm=[round(min(axial),4),round(max(axial),4)],
                           pin_to_bore_radial_clearance_mm=[round(min(gaps),4),round(max(gaps),4)],
                           outward_leaf_relief_mm=[round(min(b-a for a,b in preloads),4),round(max(b-a for a,b in preloads),4)],
                           formed_sheet_thickness_mm=[round(min(thick),4),round(max(thick),4)],
                           fold_frames_proven=65,first_operating_angle_deg=round(math.degrees(OPEN),4),closed_deg=180.,
                           minimum_panel_and_rail_clearance_during_swing_mm=round(motion,4),
                           folded_body_depth_mm=round(depth,4)),
                limitations="Digital cookware geometry only. No actual heat, flame, knock-over or hot oil capture performance testing.")


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h146-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H146 QA",json.dumps(q),flush=True)
    return sc,q









def set_folded(sc):
    for k in PIVOTS:
        s=1 if k.endswith("R") else -1
        part(sc,k).rotation_euler.z+=s*(math.pi-OPEN)

def temporary_pan():
    iron=plain("Set smoked blue-green pan | temporary",(.048,.088,.095),.451)
    iron.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.13
    clay=plain("Set low terracotta pan handle | temporary",(.332,.122,.067),.47)
    M=Mesh()
    P=((0.,.03),(65.31,.03),(76.6,.08),(84.93,.82),(91.71,3.69),(96.03,8.23),(100.6,16.75),
       (104.72,27.77),(105.13,30.5),(104.72,31.34),(103.71,31.68),(102.73,31.21),(102.26,30.01),
       (101.10,26.83),(98.38,20.14),(94.41,12.68),(90.04,7.78),(84.53,5.45),
       (73.1,4.55),(47.74,4.49),(0.,4.49))
    n=192
    M.add([[(0.,123.,z)] if r==0 else [(r*math.cos(j*math.tau/n),123.+r*math.sin(j*math.tau/n),z) for j in range(n)]
           for r,z in P])
    M.put("Set oatmeal kitchen shallow skillet | temporary",iron)
    G=Mesh()
    prof=((100.9,5.56,25.20,2.58),(107.37,8.87,26.13,3.98),(125.09,12.13,29.45,5.06),
          (144.50,11.96,34.19,5.38),(164.30,10.90,37.90,4.88),(189.01,9.66,41.99,4.69),
          (206.17,8.04,43.87,3.77),(213.55,5.12,44.46,2.68),(216.13,3.20,44.62,1.50))
    a=math.radians(68.4)
    rings=[]
    for u,w,z,h in prof:
        q=[]
        for j in range(64):
            t=j*math.tau/64
            v=w*math.copysign(abs(math.cos(t))**.695,math.cos(t))
            q.append((u*math.cos(a)-v*math.sin(a),123.+u*math.sin(a)+v*math.cos(a),
                      z+h*math.copysign(abs(math.sin(t))**.705,math.sin(t))))
        rings.append(q)
    G.add(rings)
    G.put("Set cinnamon handled skillet grip | temporary",clay)


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view=="folded":
        set_folded(scene)
    elif view=="use":
        temporary_pan()

    table=-.00008
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary warm ink-grey studio",(.103,.094,.081),.85))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.365,.441,.529),67,.664,.421,(1,.942,.858)),
        ((.377,-.245,.470),47,.514,.311,(.908,.947,1)),
        ((.306,.356,.253),8.7,.247,.168,(1,.956,.906))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0.,.085,.132))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.001,.078,.135),(.274,.452,.316),.619),
        "detail": ((.194,.019,.181),(.116,.133,.075),.133),
        "folded": ((0.,.009,.136),(.289,.351,.237),.532),
        "use": ((.017,.124,.115),(.322,.501,.322),.698),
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
    scene.view_settings.exposure=-1.23
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h146-render-",dir=out) as tmpdir:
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
    print("H146 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","folded","use"),nargs="?",default="hero")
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








# END H146 RECIPE
