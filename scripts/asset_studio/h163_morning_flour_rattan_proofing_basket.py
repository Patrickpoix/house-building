"""H163 | "Morning Flour", natural-coil sourdough proving basket.
One continuous rattan spiral, conforming bound upper rim and fine wrapping
loops. Pull-out stitched linen and temporary dough illustration. Geometry,
not a certification of capacity, baking or food-contact performance.
Functional precedents: https://breadtopia.com/store/bread-proofing-basket/
https://breadtopia.com/store/small-round-proofing-basket-liner/
"""
import argparse
import bisect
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

ASSET="H163"
R0=5.56
R1=110.39
RL=49.4
Z0=3.77
ZT=84.65
TUBE=3.43
OV=1.016
SKEW=.983
ROLES=("Cane","Core","Rim","Lashes","Linen","Hem")
MATS=("H163 warm honey coiled cane","H163 darker rim reed","H163 flax lacing",
      "H163 woven oat linen","H163 clay colored cuff piping")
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
    wax=.56*np.cos(t*(4.23*x-5.43*y))+.26*np.sin(t*(6.75*x+8.23*y))
    reed=.52*np.sin(t*(41.66*x+2.75*y+.35*wax))+.30*np.cos(t*(102.3*x+5.66*y))
    fleck=.51*np.cos(t*(201*x+169*y))+.27*np.sin(t*(291*x-499*y))
    knot=(.5+.5*np.sin(t*(141*x+22.75*y+.32*reed)))**11
    warp=np.sin(t*(231.5*x+4.4*y)+.27*wax);weft=np.cos(t*(2.43*x+249.7*y)-.21*wax)
    weave=.48*warp+.44*weft+.13*warp*weft
    cane=material(out,MATS[0],np.array((.529,.318,.145),dtype=np.float32)*
                  (1+(.151*wax+.173*reed-.102*knot+.035*fleck)[...,None]),
                  .461+.049*reed+.043*knot,.014*(.45*reed-.27*knot+.19*fleck),84.)
    trim=material(out,MATS[1],np.array((.411,.237,.101),dtype=np.float32)*
                  (1+(.131*wax+.152*reed-.105*knot+.043*fleck)[...,None]),
                  .473+.045*reed+.040*knot,.014*(.46*reed-.28*knot+.17*fleck),86.)
    braid=plain(MATS[2],(.331,.177,.071),.627)
    linen=material(out,MATS[3],np.array((.642,.534,.380),dtype=np.float32)*
                   (1+(.075*wax+.063*weave+.028*fleck)[...,None]),
                   .658+.046*weave+.034*wax,.014*(.47*weave+.22*fleck),82.)
    piping=plain(MATS[4],(.370,.162,.132),.572)
    return cane,trim,braid,linen,piping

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
        uv=me.uv_layers.new(name="Rattan fibre and linen warp charts")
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








def norm(v):
    d=math.sqrt(sum(x*x for x in v))
    return tuple(x/d for x in v)

def ax(u,v):
    return (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])

def adda(a,b):
    return tuple(x+y for x,y in zip(a,b))

def suba(a,b):
    return tuple(x-y for x,y in zip(a,b))

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def mul(a,b):
    return tuple(x*b for x in a)

def bowlz(r):
    return Z0+(ZT-Z0)*max(0.,(r-RL)/(R1-RL))**1.54

def rin(z):
    return RL+(R1-RL)*max(0.,(z-Z0)/(ZT-Z0))**(1./1.54)

def make_table():
    R=[R0+(R1-R0)*i/1100 for i in range(1101)]
    s=[0.]
    for a,b in zip(R,R[1:]):
        s.append(s[-1]+math.hypot(b-a,bowlz(b)-bowlz(a)))
    return R,s

RR,SS=make_table()
TURN=int(SS[-1]/7.22)
STEP=SS[-1]/TURN
PHI=.37*math.pi

def at_arc(s):
    s=min(SS[-1],max(0.,s))
    j=min(len(SS)-2,max(0,bisect.bisect_right(SS,s)-1))
    f=(s-SS[j])/(SS[j+1]-SS[j])
    return RR[j]+(RR[j+1]-RR[j])*f

def coil(t):
    r=at_arc(STEP*t)
    a=PHI+math.tau*t
    return (OV*r*math.cos(a),SKEW*r*math.sin(a),bowlz(r))

def coil_basis(t):
    P=coil(t)
    a=PHI+math.tau*t
    r=at_arc(STEP*t)
    d=norm(suba(coil(min(TURN,t+.00016)),coil(max(0.,t-.00016))))
    u=(bowlz(r+.014)-bowlz(r-.014))/.028
    f=norm((u*math.cos(a)/OV,u*math.sin(a)/SKEW,-1.))
    f=norm(suba(f,mul(d,dot(d,f))))
    g=ax(d,f)
    return P,d,f,g

def csection(t):
    P,d,f,g=coil_basis(t)
    wig=.034*math.sin(29.61*t)+.027*math.cos(18.6*t)
    return [adda(P,adda(mul(f,(TUBE+wig)*math.cos(a)),mul(g,(3.36+wig*.43)*math.sin(a))))
            for a in (j*math.tau/36 for j in range(36))]

def outer_rim(t):
    P,_,f,_=coil_basis(t)
    return adda(P,mul(f,5.99))

def rsection(t):
    P,d,f,g=coil_basis(t)
    P=outer_rim(t)
    w=.071*math.sin(39.22*t)
    return [adda(P,adda(mul(f,(2.45+w)*math.cos(a)),mul(g,(2.45+w)*math.sin(a))))
            for a in (j*math.tau/48 for j in range(48))]

def center(cane,trim):
    m=Mesh()
    m.add([csection(i/104) for i in range(TURN*104+1)])
    m.put("Cane | one true continuous coil from inner foot to crown",cane,
          lambda i,x,y,z,p,me:(.04+(i%36)/36.,.015+(i//36)/(TURN*104)*5.5))
    m=Mesh()
    m.add([[(r*math.cos(t),r*math.sin(t),z) for t in (j*math.tau/96 for j in range(96))]
           if r else [(0.,0.,z)] for z,r in ((.88,0.),(.88,2.25),(1.41,2.55),(5.64,2.52),
                                                             (6.71,2.26),(6.98,1.47),(6.98,0.))])
    m.put("Core | small coiled start button",trim)
    m=Mesh()
    m.add([rsection(TURN-1.+i/186) for i in range(187)])
    m.put("Rim | parallel bound cane crown reinforcement",trim,
          lambda i,x,y,z,p,me:(.03+(i%48)/48.,.015+(i//48)/186.*2.1))

def loop_mesh(m,C,D,along,r=.42):
    # A closed racetrack-shaped cord can surround both actual canes in the
    # normal section without intersecting either one.
    along=norm(along)
    v=norm(suba(D,C));w=norm(ax(along,v))
    along=norm(ax(v,w))
    R=3.75
    P=[]
    for p,o in ((D,-math.pi/2.),(C,math.pi/2.)):
        P.extend(adda(p,adda(mul(v,R*math.cos(t)),mul(w,R*math.sin(t))))
                 for t in (o+math.pi*j/28 for j in range(29)))
    Q=[]
    for j,p in enumerate(P):
        d=norm(suba(P[(j+1)%len(P)],P[j-1]))
        n=norm(ax(d,along))
        Q.append([adda(p,adda(mul(along,r*math.cos(t)),mul(n,r*math.sin(t))))
                  for t in (i*math.tau/24 for i in range(24))])
    m.add(Q,close=True)

def tie_plan():
    for q,f in enumerate((.075,.248,.431,.584,.771,.932)):
        for i in range(5):
            a=TURN-11.8+1.67*i+f
            b=a+1.
            A,d,_,_=coil_basis((a+b)*.5)
            t=PHI+math.tau*a
            direction=(-math.sin(t),math.cos(t),.04*math.cos(t))
            yield coil(a),coil(b),direction,.252+.016*math.sin(q+i*.7)
    for j in range(11):
        t=TURN-1.+(j+.47)/11.
        P,d,f,g=coil_basis(t)
        yield P,outer_rim(t),d,.313

def lacing(flax):
    m=Mesh()
    for A,B,d,r in tie_plan():
        loop_mesh(m,A,B,d,r)
    m.put("Lashes | individual continuous hand-bound flax stitches",flax)

def fabric_ring(z,r,s,t,offset=0.):
    p=(.63*math.sin(7*t+.37*z/24)+.26*math.cos(13*t-.04*z)+.21*math.sin(17*t+.18*z/14))*s
    q=(.69*math.sin(9*t-.039*z)+.25*math.sin(16*t+.071*z))*s
    R=r+p+offset*.33
    return (R*OV*math.cos(t),R*SKEW*math.sin(t),z+q+offset*.78)

def cloth(plain_linen,pink):
    # Smooth unbleached cotton working surface, open at top, doubles up at hem.
    outer=((8.50,0.,0.),(8.50,27.9,.09),(8.68,46.1,.18),(10.91,52.17,.23),(15.32,57.92,.30),
           (24.18,65.22,.39),(34.42,72.54,.50),(45.63,80.12,.64),(56.17,86.50,.79),
           (68.33,93.74,.94),(78.93,100.14,1.17),(86.24,105.08,1.12),(91.36,111.24,1.83),
           (92.7,117.45,1.77),(89.33,120.72,2.21),(83.29,121.16,2.25),(75.69,120.92,2.50),
           (72.43,119.63,2.71))
    P=[]
    for i in (0,1):
        C=outer if i==0 else reversed(outer)
        for z,r,s in C:
            o=-.49*i
            P.append([fabric_ring(z,r,s,t,o) for t in (j*math.tau/208 for j in range(208))]
                     if r else [(0.,0.,z+o*.78)])
    m=Mesh();m.add(P)
    m.put("Linen | fitted removable proofing liner with soft dropped cuff",plain_linen,
          lambda i,x,y,z,p,me:(.48+x*7.89+z*.63,.53+y*7.34+z*.73))
    m=Mesh()
    m.add([[fabric_ring(73.47+.63*math.sin(a),120.30+.62*math.cos(a),2.51,t)
            for t in (j*math.tau/208 for j in range(208))] for a in (i*math.tau/40 for i in range(40))],close=True)
    m.put("Hem | muted raspberry binding around linen cuff",pink)

def product(root,out):
    cane,trim,flax,linen,pink=pbr(root,out)
    center(cane,trim);lacing(flax);cloth(linen,pink)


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
    print("H163 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==9 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Nine packed 2K rattan reed and woven linen maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual cane, reed and linen PBR inputs")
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
    A={k:surface(part(sc,k)) for k in ROLES}
    for k,(_,s) in A.items():
        if k=="Lashes":b,e=len(tuple(tie_plan())),0
        elif k=="Hem":b,e=1,0
        else:b,e=1,2
        check(s["bodies"]==b and s["euler"]==e,"Actual coherent coiling or cloth enclosure "+k)
    t=A["Cane"][0]
    L=A["Linen"][0]
    thickness=[]
    records=[]
    for q in (.63,2.38,5.28,8.71,10.23,12.70,14.36,16.12,17.9,19.16):
        if q>=TURN:continue
        p,d,f,g=coil_basis(q)
        x,y,z=adda(p,mul(f,5.31))
        k=hit(t,x,y,z,mul(f,-1.))
        x,y,z=suba(p,mul(f,5.31))
        m=hit(t,x,y,z,f)
        w=10.62-k-m
        check(6.72<w<7.08,"Actual round cane thickness on the continuously changing surface")
        thickness.append(w)
        records.append(coil(q))
    for x,y in ((0,0),(32.,0.),(0,31.6),(-27.,-24.)):
        for role in ("Cane","Linen"):
            check(clear(A[role][0],(x,y,97.),(0,0,-1),63.),"Wide usable top opening, not a closed vessel")
    z0=11.-hit(L,0.,0.,11.,(0,0,-1))
    check(abs(z0-8.5)<.009,"Correct fitted fabric foot datum")
    hc=A["Cane"][1]["hi_mm"];lc=A["Cane"][1]["lo_mm"]
    check(215.<hc[0]-lc[0]<239. and 82.<hc[2]<90. and .16<lc[2]<.46,"Separate worktop and full proofing silhouette")
    vol=0.
    dz=80./200
    for i in range(200):
        h=8.+(i+.5)*dz
        vol+=math.pi*OV*SKEW*(rin(h)-4.9)**2*dz/1000.
    return dict(one_continuous_cane_turns=TURN,measured_cane_mm=[round(min(thickness),4),round(max(thickness),4)],
                centerline_pitch_mm=round(STEP,4),actual_sample_centers_mm=[list(p) for p in records],
                outer_x_width_mm=round(hc[0]-lc[0],4),bare_height_mm=round(hc[2]-lc[2],4),
                cloth_working_floor_mm=round(z0,4),estimated_modeled_open_volume_ml=round(vol,1),
                stitches=len(tuple(tie_plan())),parts={k:v for k,(_,v) in A.items()})

def proof_dough():
    m=Mesh()
    P=[]
    for z,r,w in ((8.62,0.,0.),(8.62,29.20,.09),(10.26,42.31,.18),(12.71,49.63,.34),
                  (17.29,54.32,.35),(22.92,61.08,.43),(29.73,66.98,.59),(39.14,73.20,.78),
                  (47.22,77.31,1.02),(57.16,81.11,1.31),(65.64,81.98,1.43),(75.38,77.21,1.35),
                  (84.06,66.51,1.31),(90.20,53.24,1.11),(93.76,33.61,.83),(95.43,17.86,.42),
                  (95.6,0.,0.)):
        Q=[]
        for j in range(196 if r else 1):
            a=j*math.tau/196
            rd=r+w*(.53*math.sin(4*a-.12*z)+.22*math.cos(7*a+.14*z))
            zd=z+w*(.61*math.sin(5*a+.04*z)+.19*math.sin(9*a-.13*z))
            Q.append((1.014*rd*math.cos(a),.979*rd*math.sin(a),zd))
        P.append(Q)
    m.add(P)
    return m

def stage_pose(sc,view):
    if view=="hero":
        for k in ("Linen","Hem"):part(sc,k).hide_render=True
    if view=="use":
        flour=plain("TMP matte flour and softly risen dough",(.656,.486,.264),.793)
        nodes=flour.node_tree.nodes;links=flour.node_tree.links
        tex=nodes.new("ShaderNodeTexNoise");tex.inputs["Scale"].default_value=131.
        tex.inputs["Detail"].default_value=2.4
        bump=nodes.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.36
        bump.inputs["Distance"].default_value=.00015
        links.new(tex.outputs["Fac"],bump.inputs["Height"])
        links.new(bump.outputs["Normal"],nodes["Principled BSDF"].inputs["Normal"])
        proof_dough().put("TMP shaped floured boule sitting in fitted cloth",flour)


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h163-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H163 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00007
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary smoked figwood counter",(.084,.061,.062),.84))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.186,-.207,.300),34,.226,.148,(1,.951,.892)),
        ((.184,.152,.246),25,.184,.128,(.912,.951,1)),
        ((.118,-.122,.086),4.3,.113,.097,(1,.948,.883))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0.,-.011,.053))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((0.,-.002,.043),(.131,-.197,.203),.308),
        "detail": ((.008,-.012,.058),(.104,-.179,.237),.354),
        "use": ((-.003,-.003,.050),(.122,-.194,.226),.349),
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
    with tempfile.TemporaryDirectory(prefix=".h163-render-",dir=out) as tmpdir:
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
    print("H163 PNG SAVED",dest,flush=True)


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


# END H163 RECIPE
