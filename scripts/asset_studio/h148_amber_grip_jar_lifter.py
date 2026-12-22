"""H148 - "Amber Grip": original jar-neck lifting tongs.
Crossed steel arms with an actual through-riveted pivot, paired radial
overmolded gripping saddles and hand-finished maple palms. One cold,
unbranded canning jar is a temporary use witness, not product content.
Official references for jar-neck gripping and specialized lifting:
https://www.ballmasonjars.com/products/essentials-accessories/accessories/secure-grip-jar-lifter/SP_1887265.html
https://www.norpro.com/wp-content/uploads/2023/08/2023-Norpro50thYrCatalogDigitalw1.pdf#page=35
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

ASSET="H148"
XJ=87.60
RNECK=35.75
RFLANGE=40.27
COLLAR_Z=19.12
OPEN=math.radians(11.6)
ROLES=("Pin",)+tuple(key+s for s in ("L","R") for key in ("Front","Rear","Hub","Jaw","Pad","Grip"))
MATS=("H148 satin steel frame","H148 warm tea maple grain","H148 rust-orange ribbed elastomer")
PIVOTS=ROLES[1:]
E={"HubL":0,"HubR":0}
RP=((36.84,6.43),(36.52,7.17),(36.18,8.46),(36.18,10.31),(36.43,11.19),(36.45,11.47),
    (36.16,12.02),(36.15,13.17),(36.41,14.03),(36.42,14.33),(36.17,14.97),(36.20,17.64),
    (36.45,18.44),(37.15,19.12),(41.14,19.12),(42.54,18.75),(43.38,17.74),(43.65,16.19),
    (43.67,10.42),(43.21,8.21),(42.66,7.04),(41.76,6.42),(39.61,6.24),(37.69,6.26))
JP=((40.92,8.34),(41.20,7.88),(43.30,7.88),(44.17,8.24),(44.53,8.92),(44.57,15.93),
    (44.41,16.73),(43.79,17.32),(41.79,17.49),(41.17,17.22),(40.92,16.55))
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
    fog=.49*np.sin(t*(3.23*x+4.66*y))+.27*np.cos(t*(8.9*x-7.14*y))
    hair=.48*np.sin(t*(2*x+408*y+.29*fog))+.31*np.cos(t*(5.23*x+643*y-.1*fog))
    steel=material(out,MATS[0],np.array((.414,.407,.379),dtype=np.float32)*
                   (1+(.055*fog+.051*hair)[...,None]),.353+.039*hair+.031*fog,
                   .0037*(.55*hair+.16*fog),94.)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.84
    grain=.52*np.sin(t*(3.55*x+57*y+.56*fog))+.28*np.cos(t*(2.36*x+96*y))
    fine=.52*np.sin(t*(3.99*x+204*y+.44*grain))+.25*np.cos(t*(4.1*x+287*y))
    holes=(.5+.5*np.cos(t*(4.66*x+229*y+.29*fog)))**10
    amber=.48*np.sin(t*(2.14*x+19.4*y))+.25*np.cos(t*(4.31*x-22.5*y))
    maple=material(out,MATS[1],np.array((.437,.242,.097),dtype=np.float32)*
                   (1+(.165*amber+.14*grain+.06*fine-.156*holes)[...,None]),
                   .461+.045*grain+.063*holes,.014*(.43*grain+.35*fine-.22*holes),53.)
    maple.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.139
    pad=plain(MATS[2],(.376,.096,.049),.552)
    return steel,maple,pad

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
        uv=me.uv_layers.new(name="Satin frame and maple palms")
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

def tag(s):
    return "L" if s<0 else "R"

def pivot(ob):
    p=Vector((0.,0.,.012315))
    ob.data.transform(Matrix.Translation(-p))
    ob.location=p
    return ob

def loft(profiles,s,side_bump=False):
    M=Mesh()
    paths=[]
    for i,(x,y,z,w,h,p) in enumerate(profiles):
        Q=[]
        for j in range(80):
            a=j*math.tau/80
            cy=sp(math.cos(a),p)
            sy=sp(math.sin(a),p)
            XX=x
            yy=y+w*cy
            zz=z+h*sy
            if side_bump:
                pocket=.39*math.exp(-((x+116.)/21.)**2)*(math.sin(.65*(x+116))**2)
                zz-=pocket*max(0.,sy)**2
            Q.append((XX,s*yy,zz))
        paths.append(Q)
    M.add(paths)
    return M

def arm(s,front,m):
    Q=10.325 if s<0 else 14.305
    if front:
        profiles=((5.67,1.92,Q,2.53,1.71,.66),(7.68,2.73,Q,3.22,1.71,.59),
          (11.64,4.11,Q,3.51,1.77,.63),(20.17,8.38,Q+.10,3.55,1.80,.68),
          (35.11,17.37,11.68 if s<0 else 13.12,3.8,1.92,.66),
          (50.20,28.79,12.41,4.12,1.96,.64),(62.78,37.93,12.78,4.16,1.97,.73),
          (71.28,42.12,12.82,4.19,1.91,.71),(78.48,43.77,12.85,4.12,1.88,.72),
          (84.67,43.6,12.86,3.03,1.58,.73))
    else:
        profiles=((-148.94,-34.81,12.36,2.9,1.53,.71),(-145.10,-34.39,12.45,3.48,1.87,.69),
          (-126.75,-32.63,12.26,3.64,1.91,.66),(-104.19,-28.76,12.12,3.66,1.88,.64),
          (-79.3,-22.87,12.03,3.53,1.83,.63),(-57.05,-17.15,12.18,3.33,1.84,.63),
          (-35.44,-11.63,11.28 if s<0 else 13.35,3.21,1.79,.68),
          (-20.10,-6.49,Q,3.13,1.76,.62),(-10.10,-3.26,Q,3.09,1.78,.65),(-5.62,-1.88,Q,2.53,1.64,.69))
    M=loft(profiles,s)
    return pivot(M.put(("Front" if front else "Rear")+tag(s)+" | formed steel scissor leg",m))

def hub(s,m):
    M=Mesh()
    a,b=(8.5,12.15) if s<0 else (12.48,16.13)
    P=((2.75,a),(2.64,a+.15),(2.590,a+.36),(2.590,b-.36),(2.64,b-.15),(2.75,b),
       (7.12,b),(7.49,b-.17),(7.66,b-.41),(7.66,a+.41),(7.49,a+.17),(7.12,a))
    M.add([[(r*math.cos(j*math.tau/112),r*math.sin(j*math.tau/112),z) for j in range(112)] for r,z in P],close=True)
    return pivot(M.put("Hub"+tag(s)+" | full-through opposing journal",m))

def pin(m):
    M=Mesh()
    P=((2.24,7.31),(3.55,7.47),(4.31,7.83),(4.43,8.11),(4.31,8.27),(3.89,8.38),
       (2.54,8.41),(2.454,8.58),(2.454,16.06),(2.54,16.22),(3.89,16.25),(4.31,16.36),
       (4.43,16.52),(4.31,16.83),(3.56,17.14),(2.24,17.29))
    M.add([[(r*math.cos(j*math.tau/112),r*math.sin(j*math.tau/112),z) for j in range(112)] for r,z in P])
    return M.put("Pin | satin rivet with both genuine retaining heads",m)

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
            raise RuntimeError("Non-simple cross section")
    F.append(tuple(order))
    return F

def jaw(s,pad,m):
    M=Mesh()
    P=RP if pad else JP
    angle=math.radians(52.50 if pad else 48.62)
    n=112
    R=[]
    for i in range(n+1):
        t=(2*i/n-1.)*angle
        cap=1.-(.27 if pad else .23)*math.exp(-((angle-abs(t))/.024)**2)
        poly=[]
        for r,z in P:
            # Molded matte ribs only on the glass-facing cheek; actual upper
            # supporting shelf stays level along the entire jaw.
            jitter=.065*(.5+.5*math.cos(51*t)) if pad and r<36.20 else 0.
            rr=40.+(r-40.)*cap+jitter
            zz=12.76+(z-12.76)*cap
            poly.append((XJ-rr*math.sin(t),s*rr*math.cos(t),zz))
        R.append(M.loop(poly))
    for a,b in zip(R,R[1:]):
        M.join(a,b)
    for f in ear(P):
        M.flat.add(len(M.f));M.f.append(tuple(R[0][k] for k in reversed(f)))
        M.flat.add(len(M.f));M.f.append(tuple(R[-1][k] for k in f))
    return pivot(M.put(("Pad" if pad else "Jaw")+tag(s)+" | radial under-rim hot-jar saddle",m))

def grip(s,m):
    p=((-156.33,-35.91,12.66,5.87,4.19,.86),(-155.85,-35.87,12.66,7.46,5.21,.79),
       (-154.70,-35.73,12.66,8.74,6.11,.74),(-152.39,-35.50,12.68,10.00,6.73,.70),
       (-148.03,-35.01,12.75,11.18,7.37,.65),(-140.85,-34.15,12.77,11.94,7.76,.63),
       (-131.22,-32.72,12.80,12.22,7.82,.62),(-121.73,-31.19,12.66,11.91,7.66,.64),
       (-108.08,-28.80,12.57,11.56,7.49,.64),(-95.60,-26.01,12.29,11.32,7.23,.63),
       (-83.97,-23.48,12.24,10.58,6.82,.68),(-75.15,-21.31,12.25,9.40,6.32,.69),
       (-69.36,-19.86,12.20,8.52,5.72,.73),(-66.94,-19.26,12.22,7.11,4.92,.77))
    return pivot(loft(p,s,True).put("Grip"+tag(s)+" | shaped warm oil-rubbed maple palms",m))

def product(root,out):
    steel,wood,rubber=pbr(root,out)
    pin(steel)
    for s in (-1,1):
        hub(s,steel)
        arm(s,True,steel);arm(s,False,steel)
        jaw(s,False,steel);jaw(s,True,rubber)
        grip(s,wood)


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
    print("H148 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed steel and maple 2K maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked brushed steel and warm maple PBR")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only intended product meshes")
    for k in PIVOTS:
        check((part(sc,k).matrix_world.translation-Vector((0.,0.,.012315))).length<.00002,
              "Vertical scissor axis preserved in editable formats")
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









def motion(Pads):
    apertures=[]
    for j in range(21):
        t=j*OPEN/20.
        row=[]
        for s in (-1,1):
            ux=XJ*math.cos(t)
            uy=-s*XJ*math.sin(t)
            q=hit(Pads[tag(s)],ux,uy,12.48,(math.sin(t),s*math.cos(t),0.))
            row.append(q)
        apertures.append(sum(row))
    check(all(b-a>1.12 for a,b in zip(apertures,apertures[1:])) and
          71.95<apertures[0]<73.10 and 105.6<apertures[-1]<111.4,
          f"Continuous measurable jaw opening: {apertures}")
    return apertures

def fit(sc):
    B={k:surface(part(sc,k)) for k in ROLES}
    T={k:b[0] for k,b in B.items()}
    V={k:b[1] for k,b in B.items()}
    lo=[min(v["lo_mm"][i] for v in V.values()) for i in range(3)]
    hi=[max(v["hi_mm"][i] for v in V.values()) for i in range(3)]
    dims=[h-l for l,h in zip(lo,hi)]
    check(277.70<dims[0]<277.89 and 95.68<dims[1]<95.89 and 15.54<dims[2]<15.66 and
          all(q["bodies"]==1 and q["euler"]==E.get(k,2) for k,q in V.items()),
          f"Crossed long-arm jar tongs with independently editable true eye geometry {dims,lo,hi}")
    holes=[]
    play=[]
    depths=[]
    shelf=[]
    pad_bite=[]
    cross_bite=[]
    handle_bite=[]
    arms_under=[]
    for s,za in ((-1,10.325),(1,14.305)):
        k=tag(s)
        H=T["Hub"+k];R=T["Rear"+k];F=T["Front"+k]
        P=T["Pad"+k];J=T["Jaw"+k];G=T["Grip"+k]
        for j in range(64):
            t=(j+.25)*math.tau/64
            u,v=polar(1.,t)
            p=hit(T["Pin"],0.,0.,za,(u,v,0.))
            bore=hit(H,0.,0.,za,(u,v,0.))
            holes.append(bore-p)
        for q in (-1.,1.):
            za1=za
            x=5.8*q; y=1.94*q*s
            obj=F if q>0 else R
            v=q*s
            a=hit(obj,x,y,za1,(0,v,0))
            b=hit(H,x,y,za1,(0,v,0))
            cross_bite.append((a,b))
        for x,y,z in ((-143.4,-34.2,12.3),(-123.65,-32.13,12.18),(-101.91,-28.22,12.12),(-81.74,-23.53,12.04)):
            n=hit(G,x,s*y,z,(0,s,0))
            q=hit(R,x,s*y,z,(0,s,0))
            handle_bite.append(n-q)
        for x in (73.85,78.76,82.85):
            fa=hit(F,x,0,12.84,(0,s,0))
            fb=65.-hit(F,x,65*s,12.84,(0,-s,0))
            ja=hit(J,x,0,12.84,(0,s,0))
            jb=65.-hit(J,x,65*s,12.84,(0,-s,0))
            arms_under.append(min(fb,jb)-max(fa,ja))
        for j in range(-5,6):
            t=math.pi/2+j*.105
            dx,dy=math.cos(t),s*math.sin(t)
            for z in (8.57,10.14,11.42,12.78,14.21,15.86,17.05):
                depths.append(hit(P,XJ,0.,z,(dx,dy,0.))-RNECK)
            x,y=XJ+39.4*dx,39.4*dy
            shelf.append(24.-hit(P,x,y,24.,(0,0,-1)))
            a=hit(J,XJ,0.,12.84,(dx,dy,0.))
            b=58.-hit(P,XJ+58*dx,58*dy,12.84,(-dx,-dy,0.))
            pad_bite.append(b-a)
    for j in range(24):
        t=(j+.33)*math.tau/24
        x,y=polar(4.86,t)
        v=12.299
        a=v-hit(T["HubL"],x,y,v,(0,0,-1))
        b=v+hit(T["HubR"],x,y,v,(0,0,1))
        play.append(b-a)
    check(.126<min(holes) and max(holes)<.151 and .318<min(play) and max(play)<.345 and
          all(1.76<a<4.07 and 2.37<b<5.60 for a,b in cross_bite),
          f"True rivet fit, separated scissor leaves and actual roots {min(holes),max(holes),min(play),max(play),cross_bite}")
    check(.387<min(depths) and max(depths)<.789 and max(abs(t-COLLAR_Z) for t in shelf)<.009 and
          min(pad_bite)>2.62 and max(pad_bite)<2.863 and 6.1<min(handle_bite)<8.03 and
          min(arms_under)>2.31 and max(arms_under)<4.81,
          f"Actual non-slip jaw lip supports a neck; frame embedded and palm encloses shank {min(depths),max(depths),min(pad_bite),max(pad_bite),handle_bite,arms_under}")
    d=motion({k:T["Pad"+k] for k in ("L","R")})
    return dict(dimensions_mm=[round(t,4) for t in dims],mesh_parts=V,
                proof=dict(jar_witness_diameter_mm=2*RNECK,
                           measured_neck_radial_clearance_mm=[round(min(depths),4),round(max(depths),4)],
                           under_rim_contact_plane_mm=round(sum(shelf)/len(shelf),4),
                           shelf_count=len(shelf),actual_pivot_radial_clearance_mm=[round(min(holes),4),round(max(holes),4)],
                           axially_stacked_hub_clearance_mm=[round(min(play),4),round(max(play),4)],
                           positive_ribbed_pad_to_jaw_capture_mm=[round(min(pad_bite),4),round(max(pad_bite),4)],
                           opening_probe_frames=len(d),opening_max_angle_per_side_deg=round(math.degrees(OPEN),5),
                           actual_jar_axis_working_widths_mm=[round(d[0],4),round(d[-1],4)]),
                limitations="Only digital fit of an unheated jar witness denoted; no mechanical lifting safety, real load, heat or universal canning compatibility testing.")


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h148-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H148 QA",json.dumps(q),flush=True)
    return sc,q











def revolve(M,profile,n=192):
    M.add([[(XJ,0.,z)] if r==0. else [(XJ+r*math.cos(k*math.tau/n),r*math.sin(k*math.tau/n),z)
             for k in range(n)] for r,z in profile])

def temporary_jar():
    glass=plain("Set real canning glass | temporary",(.896,.954,.961),.121)
    sh=glass.node_tree.nodes["Principled BSDF"]
    sh.inputs["Transmission Weight"].default_value=1.
    sh.inputs["IOR"].default_value=1.465
    preserves=plain("Set dark apricot preserves silhouette | temporary",(.377,.106,.030),.44)
    ps=preserves.node_tree.nodes["Principled BSDF"]
    ps.inputs["Subsurface Weight"].default_value=.05
    cap=plain("Set toasted honey jar rim flange | temporary",(.423,.278,.151),.39)
    cap.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.63
    P=((0.,.035),(27.92,.035),(35.67,.08),(38.31,.49),(40.21,1.41),(41.09,3.55),(41.40,6.88),
       (41.40,58.1),(41.19,62.49),(40.35,67.59),(38.91,71.28),(36.80,73.98),(RNECK,75.93),
       (RNECK,87.84),(35.62,89.49),(35.21,90.03),(33.89,90.22),(33.15,89.47),(33.02,88.49),
       (33.37,75.84),(34.50,73.56),(36.76,70.22),(38.10,66.31),(38.80,61.53),(38.87,57.30),
       (38.85,8.98),(38.13,5.66),(35.84,4.36),(29.71,4.11),(0.,4.08))
    G=Mesh()
    revolve(G,P)
    G.put("Set plain preserving jar | temporary",glass)
    W=Mesh()
    revolve(W,((0.,4.22),(27.52,4.25),(34.96,4.52),(37.06,5.65),(38.46,8.9),(38.49,56.81),
               (38.12,61.39),(37.86,64.01),(37.57,64.41),(35.21,64.28),(24.29,63.95),(0.,63.95)))
    W.put("Set apricot fill | temporary",preserves)
    # Lower wide sheet is exactly aligned with the digital shelf pad. The
    # knurl only rises above the lower support plane so it cannot fake grip.
    zz=70.+COLLAR_Z
    S=Mesh()
    Q=[]
    for r,z,kn in ((0.,zz+1.93,0),(34.75,zz+1.92,0),(36.46,zz+1.43,0),(38.57,zz,0),(39.29,zz,0),(40.01,zz+.17,.25),
                   (RFLANGE,zz+.40,.9),(RFLANGE+.06,zz+1.0,1.),(RFLANGE+.06,zz+4.87,1.),
                   (RFLANGE,zz+5.42,.83),(39.89,zz+5.98,.33),(39.28,zz+6.35,.07),
                   (38.43,zz+6.49,0.),(34.87,zz+6.68,0.),(16.89,zz+6.86,0.),(0.,zz+6.86,0.)):
        if not r:
            Q.append([(XJ,0.,z)])
        else:
            a=[]
            for j in range(360):
                t=j*math.tau/360
                rho=r+.195*kn*(.52+.48*math.cos(72*t))**3
                a.append((XJ+rho*math.cos(t),rho*math.sin(t),z))
            Q.append(a)
    S.add(Q)
    S.put("Set fitted steel sealing cap | temporary",cap)

def stage_pose(sc,view):
    if view=="open":
        for k in PIVOTS:
            part(sc,k).rotation_euler.z+=OPEN*(1. if k.endswith("R") else -1.)
    elif view=="use":
        temporary_jar()
        for k in ROLES:
            part(sc,k).location.z+=.070


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00004 if view=="use" else .00487
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark graphite-taupe kitchen stage",(.098,.090,.078),.84))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.182,-.187,.265),32,.323,.172,(1,.952,.895)),
        ((.151,.119,.192),22,.264,.138,(.907,.950,1)),
        ((.096,-.094,.103),4.4,.134,.092,(1,.949,.888))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0.,0.,.031))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((-.013,.001,.012),(.117,-.210,.251),.351),
        "detail": ((.020,-.001,.012),(.051,-.109,.097),.128),
        "open": ((-.012,.001,.013),(.123,-.185,.246),.356),
        "use": ((-.005,.000,.052),(.110,-.197,.158),.367),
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
        orient=orient @ Quaternion((0,0,1),math.radians(7.1))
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
    scene.view_settings.exposure=-1.15
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h148-render-",dir=out) as tmpdir:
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
    print("H148 PNG SAVED",dest,flush=True)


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










# END H148 RECIPE
