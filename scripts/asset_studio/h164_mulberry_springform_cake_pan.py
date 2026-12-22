"""H164 | "Mulberry Spring", open-sided springform cake pan.
An open, rolled spring wall with a continuous formed bottom-retention groove,
a removable shallow pressed disc, and a real pivoted over-centre style latch.
Native and GLB preserve the wall's release morph. Food and release arrangements
are illustrative photography. No manufacturing/oven certification.
Functional precedent: https://www.lecreuset.com/nonstick-metal-bakeware-springform-pan/46091020001005.html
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

ASSET="H164"
R=111.0
DELTA=3.60
A0=-math.pi/2-.054
A1=math.tau+.124
ZBASE=4.18
PB=A1-.284
PA=.224
RELEASE="Expand for release"
ROLES=("Band","Disk","Anchor","Knuckle","Catch","Lever","Bail","Pin","Rivets","Grip")
MATS=("H164 mulberry exterior satin steel","H164 cocoa interior nonstick finish",
      "H164 champagne latch alloy","H164 baked brick silicone grip")
C={"Knuckle":2,"Rivets":4}
E={"Knuckle":0,"Rivets":8,"Lever":0,"Bail":0}
PROFILE=((1.55,-1.36),(2.29,-1.34),(2.60,-1.13),(3.08,.68),(3.39,.78),(4.99,.78),
         (5.49,.64),(6.09,-.31),(6.92,-.22),(9.27,-.02),(65.24,.16),(68.17,.29),
         (69.45,.34),(70.28,.48),(70.89,.91),(71.21,1.45),(71.13,2.05),(70.70,2.48),
         (70.08,2.53),(69.53,2.37),(69.09,1.89),(68.52,1.27),(67.85,1.12),
         (64.52,1.00),(9.34,.90),(7.99,1.01),(7.16,1.09),(6.43,1.22),
         (5.32,1.57),(3.68,1.60),(2.86,1.41),(2.20,.10),(1.57,-.61))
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
    v=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=v[None,:],v[:,None]
    t=math.tau
    veil=.55*np.cos(t*(4.8*x-5.1*y))+.28*np.sin(t*(7.7*x+8.33*y))
    dust=.49*np.cos(t*(172*x+283*y))+.30*np.sin(t*(291*x-383*y))
    stip=(.5+.5*np.sin(t*(211*x+447*y+.18*veil)))**13
    grain=.52*np.sin(t*(448*x+2.52*y+.28*veil))+.31*np.sin(t*(661*x+4.92*y))
    def steel(i,col,rough,center,strength):
        return material(out,MATS[i],np.array(col,dtype=np.float32)*
               (1+(.065*veil+.045*dust-.039*stip)[...,None]),rough+.033*veil+.043*stip,
               strength*(.33*dust+.29*grain-.21*stip),center)
    plum=steel(0,(.327,.125,.093),.432,86.,.011)
    dark=steel(1,(.108,.084,.069),.518,91.,.013)
    alloy=steel(2,(.417,.319,.203),.394,84.,.008)
    plum.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.35
    dark.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.18
    alloy.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.67
    grip=plain(MATS[3],(.373,.121,.074),.572)
    return plum,dark,alloy,grip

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
        uv=me.uv_layers.new(name="Coated steel face charts")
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









def ease(t):
    t=max(0.,min(1.,t));return t*t*(3.-2*t)

def tongue(t):
    return 3.46*ease((t-(A1-.51))/.405)

def sector(t,d):
    return A0+t*R/(R+d)

def wallpt(t,z,r,d):
    th=sector(t,d)
    k=R+d+tongue(t)+r
    return (k*math.cos(th),k*math.sin(th),z)

def band_pts(d):
    return [[wallpt(A1*i/540.,z,r,d) for z,r in PROFILE] for i in range(541)]

def band(plum,dark):
    m=Mesh();m.add(band_pts(0.))
    ob=m.put("Band | true open spring wall with stepped disk catch and rolled lip",plum,
             lambda i,x,y,z,p,me:(4.28*(i//len(PROFILE))/540,.47+z*9.6))
    ob.data.materials.append(dark)
    for p in ob.data.polygons:
        if p.index<540*len(PROFILE) and p.index%len(PROFILE)<15:
            p.material_index=1
    ob.shape_key_add(name="Basis")
    target=ob.shape_key_add(name=RELEASE)
    A=[p for loop in band_pts(DELTA) for p in loop]
    check(len(A)==len(target.data),"Release retains one-to-one mesh semantics")
    for v,p in zip(target.data,A):
        v.co=tuple(x*.001 for x in p)

def roundz(z,r,n=160,zf=None):
    return [(r*math.cos(t),r*math.sin(t),z if zf is None else zf(z,r,t))
            for t in (i*math.tau/n for i in range(n))] if r else [(0.,0.,z)]

def disk(dark):
    m=Mesh()
    P=((.19,0.),(.19,101.31),(.26,106.34),(.49,108.48),(1.18,109.11),(2.92,109.50),
       (3.30,111.28),(3.55,111.48),(4.13,111.48),(4.42,111.19),(4.37,108.25),
       (4.21,106.16),(ZBASE,103.04),(ZBASE,0.))
    Q=[roundz(z,r) for z,r in P[:-1]]
    for i in range(100,0,-1):
        r=103.04*i/101.
        z=ZBASE+.08*(.5+.5*math.cos(.186*r))**2
        Q.append(roundz(z,r))
    Q.append([(0.,0.,ZBASE+.08)])
    m.add(Q)
    m.put("Disk | removable spot-embossed flat baking base with captured edge",dark)

def anchor(t,d=0.):
    a=sector(t,d)
    r=R+d+tongue(t)
    return (a,r)

def point(t,u,v,z,d=0.):
    a,r=anchor(t,d)
    return ((r+v)*math.cos(a)-u*math.sin(a),(r+v)*math.sin(a)+u*math.cos(a),z)

def hinge(d=0.):
    return point(PB,0.,7.22,0.,d)

def target(d=0.):
    return point(PA,0.,6.6,0.,d)

def at_latch(u,v,z):
    B=hinge()
    C=target()
    d=math.hypot(C[0]-B[0],C[1]-B[1])
    a,b=(C[0]-B[0])/d,(C[1]-B[1])/d
    return (B[0]+a*u+b*v,B[1]+b*u-a*v,z)

def place_pivot(ob):
    v=Vector(tuple(x*.001 for x in hinge()))
    ob.data.transform(Matrix.Translation(-v));ob.location=v
    return ob

def squircle(z,a,b,v=0.,n=72,p=.44):
    return [(a*math.copysign(abs(math.cos(t))**p,math.cos(t)),
             v+b*math.copysign(abs(math.sin(t))**p,math.sin(t)),z) for t in
            (j*math.tau/n for j in range(n))]

def support(brass):
    m=Mesh()
    m.add([[point(PB,x,y,h) for x,y,h in squircle(z,a,b,v)] for z,a,b,v in
           ((30.8,13.63,1.45,2.24),(31.45,14.2,1.66,2.45),(52.23,14.2,1.68,2.46),
            (52.95,13.54,1.41,2.19))])
    m.put("Anchor | curved anchored latch-side escutcheon",brass)
    m=Mesh()
    for z in (36.72,48.77):
        m.add([[point(PB,r*math.cos(t),7.22+r*math.sin(t),z+h) for t in
                (i*math.tau/112 for i in range(112))] for h,r in
               ((0.,2.15),(0.,4.74),(.39,5.19),(2.96,5.15),(3.48,4.74),(3.48,2.15),
                (3.19,2.065),(.24,2.065))],close=True)
    m.put("Knuckle | two actually bored hinge cheeks on latch mount",brass)
    m=Mesh()
    m.add([[(hinge()[0]+r*math.cos(t),hinge()[1]+r*math.sin(t),z) for t in
            (i*math.tau/88 for i in range(88))] if r else [(*hinge()[:2],z)] for z,r in
           ((35.76,0.),(35.76,2.78),(36.14,2.92),(36.73,2.88),(36.96,1.92),(51.96,1.92),
            (52.08,2.87),(52.68,2.82),(53.01,2.47),(53.01,0.))])
    m.put("Pin | solid latch axis through both copper-gray ears",brass)
    m=Mesh()
    m.add([[point(PA,x,y,h) for x,y,h in squircle(z,a,b,v)] for z,a,b,v in
           ((31.52,11.12,1.29,2.17),(32.18,11.61,1.66,2.40),(38.82,11.66,2.49,2.95),
            (41.26,8.31,4.11,4.9),(45.32,7.35,4.51,5.76),(48.49,6.89,2.81,6.43),
            (50.16,6.90,1.50,6.99))])
    m.put("Catch | curved latch hook mounted on the other wall edge",brass)
    m=Mesh()
    for s in (-1,1):
        for u in (-8.42,8.42):
            tt=PB if s<0 else PA
            z=45.51 if s<0 else 35.22
            m.add([[point(tt,u+r*math.cos(t),v,z+r*math.sin(t)) for t in
                    (i*math.tau/72 for i in range(72))]
                   if r else [point(tt,u,v,z)] for v,r in ((3.14,0.),(3.14,2.26),(3.6,2.52),
                                                     (4.22,2.21),(4.52,1.51),(4.55,0.))])
    m.put("Rivets | four small fixing head geometries",brass)

def latch_plate(z,a,b,c,r,inside=False):
    P=[]
    for i in range(144):
        t=i*math.tau/144;co=math.cos(t);si=math.sin(t)
        if inside:
            d=r
        else:
            A=(co/a)**2+(si/b)**2
            B=-2*c*co/a**2
            C=(c/a)**2-1
            d=(-B+math.sqrt(B*B-4*A*C))/(2*A)
        P.append(at_latch(d*co,d*si,z))
    return P

def racetrack(a,b,z,R,N=32):
    # R is the rounded corner of a rectangle in x-z.
    Q=[]
    for j,(x,y) in enumerate(((a-R,b-R),(-a+R,b-R),(-a+R,-b+R),(a-R,-b+R))):
        Q.extend((x+R*math.cos(t),z+y+R*math.sin(t)) for t in
                 (math.pi/2*(j+i/(N-1)) for i in range(N)))
    return Q

def lever(brass,rubber):
    m=Mesh()
    m.add([latch_plate(z,a,b,c,r,k) for z,a,b,c,r,k in
           ((40.37,21.28,5.0,15.57,0.,False),(41.02,22.21,5.32,15.88,0.,False),
            (44.72,22.15,5.26,15.89,0.,False),(45.45,21.54,4.93,15.63,0.,False),
            (45.45,0.,0.,0.,2.28,True),(45.07,0.,0.,0.,2.08,True),
            (40.80,0.,0.,0.,2.08,True),(40.37,0.,0.,0.,2.28,True))],close=True)
    place_pivot(m.put("Lever | real pivoted champagne latch release paddle",brass))
    m=Mesh()
    m.add([[at_latch(u+26.1,v+.2,h) for u,v,h in squircle(z,a,b,0.)] for z,a,b in
           ((45.30,9.10,3.96),(45.67,9.62,4.25),(46.78,9.81,4.19),(47.47,9.38,3.84),(47.76,8.83,3.59))])
    place_pivot(m.put("Grip | brick colored thumb pad on real lever",rubber))
    B=hinge();C=target()
    length=math.hypot(C[0]-B[0],C[1]-B[1])
    a=(length-5.)*.5;cx=(length+11.4)*.5
    Q=racetrack(a,7.23,43.8,4.82,24)
    P=[]
    for i,(u,z) in enumerate(Q):
        s,t=Q[i-1],Q[(i+1)%len(Q)]
        du,dz=t[0]-s[0],t[1]-s[1]
        d=math.hypot(du,dz);du,dz=du/d,dz/d
        P.append([at_latch(cx+u+1.19*dz*math.cos(w),2.75+1.19*math.sin(w),
                           z-1.19*du*math.cos(w)) for w in (j*math.tau/56 for j in range(56))])
    m=Mesh();m.add(P,close=True)
    place_pivot(m.put("Bail | one genuine closed wire pull link",brass))

def product(root,out):
    plum,dark,brass,rubber=pbr(root,out)
    band(plum,dark);disk(dark);support(brass);lever(brass,rubber)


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
    print("H164 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==9 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Nine packed 2K steel, nonstick and clasp maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual exterior and interior steel and clasp PBR inputs")
        morphs=[o for o in doc.get("meshes",[]) if o.get("extras",{}).get("targetNames")]
        check(len(morphs)==1 and all("POSITION" in target for p in morphs[0]["primitives"] for target in p.get("targets",[])),
              "Portable GLB contains actual wall release vertex target")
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

def fit(sc):
    A={k:surface(part(sc,k)) for k in ROLES}
    for k,(_,stats) in A.items():
        check(stats["bodies"]==C.get(k,1) and stats["euler"]==E.get(k,2),"Actual separate solid or pierced hardware "+k)
    band_ob=part(sc,"Band")
    keys=band_ob.data.shape_keys
    check(keys and len(keys.key_blocks)==2,"Saved opening morph must exist in both formats")
    target_vertices=[tuple(1000*v for v in p.co) for p in keys.key_blocks[1].data]
    basis_vertices=[tuple(1000*v for v in p.co) for p in keys.key_blocks[0].data]
    cb=largest_gaps(basis_vertices); ab=largest_gaps(target_vertices)
    desired=math.tau-A1*R/(R+DELTA)
    check(cb<.014 and abs(ab-desired)<.00096,"True overlapping closed wall to genuine open loop")
    R_open=min(math.hypot(x,y) for x,y,z in target_vertices if z<2.3)
    V=A["Band"][0];disk=A["Disk"][0]
    d=(1,0,0);up=(0,0,1)
    b=hit(V,0,0,4.,d)
    base=125.-hit(disk,125.,0,4.,(-1,0,0))
    clip0=hit(V,0,0,2.29,d);clip1=hit(V,0,0,6.09,d)
    check(.267<b-base<.334 and base-clip0>1.5 and base-clip1>.70,
          "Closed wall actually captures and straddles the independent disk plate")
    check(R_open-base>1.62,"Released lower radius truly allows entire disk to pass")
    for a in (0,math.pi/3,2*math.pi/3,math.pi):
        d=(math.cos(a),math.sin(a),0.)
        check(abs(hit(V,0.,0.,42.0,d)-(R+.076))<.12,"True circular closed working sidewall")
    t=A0+.063
    d=(math.cos(t),math.sin(t),0.)
    i=hit(V,0.,0.,37.0,d)
    o=126.-hit(V,126.*d[0],126.*d[1],37.0,(-d[0],-d[1],0.))
    check(o-i>4.18,"Real overlapping sheet region, not a circular surface with a drawn seam")
    x,y,_=hinge()
    q=hit(A["Knuckle"][0],x,y,38.,(1,0,0))
    p=hit(A["Lever"][0],x,y,43.,(1,0,0))
    rod=8.-hit(A["Pin"][0],x+8.,y,43.,(-1,0,0))
    check(abs(q-2.065)<.009 and abs(p-2.08)<.009 and abs(rod-1.92)<.009,"Both real coaxial pivots clear pin")
    check(clear(V,(0.,0.,72.),(0,0,-1),68.),"Actual open-upward springform cavity")
    fill=(hit(V,0,0,45.4,(1,0,0)))**2*math.pi*(69.0-ZBASE)/1.e6
    return dict(closed_inner_diameter_mm=round(2.*hit(V,0,0,42.,(1,0,0)),4),
                disk_actual_diameter_mm=round(2*base,4),groove_radial_play_mm=round(b-base,4),
                open_disk_clearance_mm=round(R_open-base,4),open_angle_gap_degrees=round(math.degrees(ab),4),
                nominal_modeled_working_volume_l=round(fill,4),
                genuine_release_target=True,parts={k:s for k,(_,s) in A.items()})


def rigid_delta(t):
    a,r=anchor(t)
    b,R1=anchor(t,DELTA)
    return b-a,((R1-r)*math.cos(b),(R1-r)*math.sin(b))

def transform_xy(x,y,t):
    a,of=rigid_delta(t)
    c,s=math.cos(a),math.sin(a)
    return c*x-s*y+of[0],s*x+c*y+of[1]

def move_mount(ob,t):
    a,c=rigid_delta(t)
    ob.rotation_euler.z+=a
    ob.location.x+=.001*c[0]
    ob.location.y+=.001*c[1]

def expansion(sc):
    ob=part(sc,"Band")
    ob.data.shape_keys.key_blocks[1].value=1.
    for k in ("Anchor","Knuckle","Pin"):move_mount(part(sc,k),PB)
    move_mount(part(sc,"Catch"),PA)
    for k in ("Lever","Bail","Grip"):
        ob=part(sc,k)
        a,of=rigid_delta(PB)
        ob.rotation_euler.z+=a-math.radians(77.)
        ob.location=Vector(tuple(v*.001 for v in hinge(DELTA)))
    rv=part(sc,"Rivets")
    bm=bmesh.new()
    try:
        bm.from_mesh(rv.data)
        for v in bm.verts:
            x,y=transform_xy(1000*v.co.x,1000*v.co.y, PB if v.co.x<0. else PA)
            v.co.x=x*.001
            v.co.y=y*.001
        bm.to_mesh(rv.data)
    finally:
        bm.free()

def cheesecake():
    crumb=plain("TMP lightly baked graham base",(.346,.138,.057),.758)
    curd=plain("TMP rich honey ivory baked cheesecake",(.665,.459,.231),.648)
    berries=plain("TMP plum-colored blueberries",(.145,.109,.192),.479)
    glaze=plain("TMP amber caramelized top",(.469,.234,.084),.564)
    for mat in (crumb,curd,glaze):
        nodes=mat.node_tree.nodes; links=mat.node_tree.links
        noise=nodes.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=183.
        bump=nodes.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.37
        bump.inputs["Distance"].default_value=.000128
        links.new(noise.outputs["Fac"],bump.inputs["Height"])
        links.new(bump.outputs["Normal"],nodes["Principled BSDF"].inputs["Normal"])
    def rings(P,mat,role,w):
        m=Mesh()
        m.add([roundz(z,r,192,lambda z,r,t:z+w*(.54*math.sin(t*9+.12*z)+.29*math.cos(t*16-.03*z))) for z,r in P])
        m.put(role,mat)
    rings(((4.31,0.),(4.31,103.2),(5.84,105.0),(8.36,105.13),(13.86,105.38),(15.22,104.96),(15.37,0.)),
          crumb,"TMP toasted crumb crust on original drop base",.41)
    rings(((14.91,0.),(14.91,103.17),(16.56,105.40),(21.40,106.42),(37.05,106.74),
           (51.67,106.34),(57.19,105.02),(60.51,103.46),(62.37,99.67),(62.86,96.34),(62.95,0.)),
          curd,"TMP finished cheesecake side",.47)
    rings(((62.33,0.),(62.33,96.00),(62.85,97.05),(63.19,95.88),(63.48,75.),(63.42,36.),(63.50,0.)),
          glaze,"TMP warm baked top glaze",.32)
    m=Mesh()
    for j,(x,y,r) in enumerate(((-29.,13.4,5.),(-22.8,22.7,4.48),(-13.,22.8,5.1),(-8.5,12.4,4.6),
                                 (-18.2,9.6,4.55),(-22.74,15.41,5.2),(-14.4,16.5,4.50))):
        P=[]
        for i in range(21):
            t=math.pi*i/20
            p=r*math.sin(t)
            z=66.7+r*.96*math.cos(t)+(.8 if j in (5,6) else 0.)
            P.append([(x+p*math.cos(a),y+p*.94*math.sin(a),z-.45*(.5+.5*math.cos(a*5.))*(i/20.))
                      for a in (math.tau*h/48 for h in range(48))] if i not in (0,20) else [(x,y,z)])
        m.add(P)
    m.put("TMP small soft purple berry cluster",berries)

def stage_pose(sc,view):
    if view in ("detail","use"):
        expansion(sc)
    if view=="use":
        cheesecake()
        for k in ROLES:
            if k!="Disk":
                ob=part(sc,k)
                ob.location.x+=.242;ob.location.y+=.035


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h164-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H164 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00007
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark faded terracotta tile",(.089,.063,.059),.86))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.190,-.264,.305),37,.266,.173,(1,.951,.892)),
        ((.201,.161,.284),26,.203,.136,(.912,.951,1)),
        ((.132,-.150,.107),4.8,.122,.093,(1,.948,.883))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.045,-.015,.038))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.002,-.014,.035),(.129,-.221,.207),.319),
        "detail": ((.002,-.071,.037),(.113,-.153,.180),.242),
        "use": ((.115,-.004,.035),(.127,-.245,.212),.552),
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
    with tempfile.TemporaryDirectory(prefix=".h164-render-",dir=out) as tmpdir:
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
    print("H164 PNG SAVED",dest,flush=True)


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


# END H164 RECIPE
