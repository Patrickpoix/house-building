"""H156 | "Fettuccine Portico": a freestanding fresh-pasta drying rack.
Seven authentic lift-out rails seat in curved air-spaced saddles in carved ash
trestles. Warm walnut, olive clay supports and small champagne endbands.
The temporary ribbons, loaded and pulled-out rail poses are photographs only.
Functional precedents: https://imperia.com/product/stendipasta/
https://www.marcato.it/products/tacapasta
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

ASSET="H156"
Y=tuple(-91.2+30.4*i for i in range(7))
XR=157.5
SIDE=9.42
RNOTE=6.08
RSEAT=5.41
ROLES=("Trestles","FootRails","Undersoles","Fasteners","Bands")+tuple("Rail"+str(i) for i in range(1,8))
MATS=("H156 oiled pale ash trestles","H156 smooth nut brown walnut rails",
      "H156 mineral olive lacquered shoe runners","H156 champagne hardware","H156 naturally dark cork")
COUNTS={"Trestles":2,"FootRails":2,"Undersoles":4,"Fasteners":4,"Bands":14}
EULER={"Trestles":4,"FootRails":4,"Undersoles":8,"Fasteners":8,"Bands":0}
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
    slow=.48*np.sin(t*(4.19*x+5.43*y))+.30*np.cos(t*(7.66*x-3.78*y))
    ash=.53*np.sin(t*(43.1*x+3.64*y+.38*slow))+.27*np.cos(t*(82.1*x+5.4*y))
    nut=.53*np.sin(t*(35.4*x+4.43*y+.43*slow))+.29*np.cos(t*(65.7*x+6.3*y))
    late=(.5+.5*np.sin(t*(119.4*x+18.2*y+.37*ash)))**11
    pores=(.5+.5*np.cos(t*(173.3*x+28.8*y+.5*nut)))**12
    fleck=.52*np.sin(t*(185.5*x-271.6*y))+.26*np.cos(t*(334.4*x+367.3*y))
    blonde=material(out,MATS[0],np.array((.506,.318,.153),dtype=np.float32)*
                    (1+(.122*slow+.116*ash-.051*late+.025*fleck)[...,None]),
                    .445+.038*ash+.041*late,.014*(.49*ash+.12*fleck-.24*late),91.)
    brown=material(out,MATS[1],np.array((.231,.093,.044),dtype=np.float32)*
                   (1+(.154*slow+.172*nut-.075*pores+.031*fleck)[...,None]),
                   .442+.047*nut+.041*pores,.015*(.54*nut+.15*fleck-.21*pores),83.)
    paint=material(out,MATS[2],np.array((.172,.208,.103),dtype=np.float32)*
                   (1+(.072*slow+.041*fleck-.025*pores)[...,None]),
                   .465+.037*slow+.042*pores,.009*(.52*fleck+.19*slow),98.)
    for node in (blonde,brown,paint):
        node.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.14
    brass=plain(MATS[3],(.351,.247,.137),.433)
    brass.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.69
    return blonde,brown,paint,brass,plain(MATS[4],(.069,.048,.030),.76)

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
        uv=me.uv_layers.new(name="Ash and walnut longitudinal grain")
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



def sg(v,p):
    return math.copysign(abs(v)**p,v)

def crown(y):
    return 277.-.00435*y*y

def anchor(y):
    return crown(y)-2.05

def center(y):
    return anchor(y)-(RNOTE-RSEAT)+.06

def floor(y):
    return 10.45+155.*max(0.,1.-(abs(y)/82.)**2)**.68

def ridge():
    Q=[(float(y),crown(y)) for y in range(-114,115,2)
       if all(abs(y-p)>RNOTE+.48 for p in Y)]
    for p in Y:
        a=anchor(p)
        Q.append((p-RNOTE-.38,crown(p-RNOTE-.38)))
        Q.extend((p+RNOTE*math.cos(t),a-RNOTE*math.sin(t)) for t in
                 (math.pi*(1-i/28) for i in range(29)))
        Q.append((p+RNOTE+.38,crown(p+RNOTE+.38)))
    return sorted(Q)

def side_frame(ash):
    A=ridge();n=len(A)
    m=Mesh()
    for sign in (-1,1):
        curves=[]
        for x,rim in ((XR-SIDE,.61),(XR-SIDE+.81,0.),(XR+SIDE-.81,0.),(XR+SIDE,.61)):
            top=[(sign*x,y*(1-.0019*rim),z-rim) for y,z in A]
            bot=[(sign*x,y*(1-.0019*rim),floor(y)+rim) for y,z in A]
            curves.append(m.loop(top+bot[::-1]))
        for left,right in zip(curves,curves[1:]):
            m.join(left,right)
        left,right=curves[0],curves[-1]
        for i in range(n-1):
            j=2*n-1-i
            m.flat.add(len(m.f));m.f.append((left[i+1],left[i],left[j],left[j-1]))
            m.flat.add(len(m.f));m.f.append((right[i],right[i+1],right[j-1],right[j]))
    m.put("Trestles | sculpted ash arches with real open-top scoops",ash,
          lambda _,x,y,z,p,me:(.50+2.37*y+.12*x,.51+z*1.74))

def slab(m,x,y,P,p=.36,n=128):
    m.add([[(x+a*sg(math.cos(t),p),y+b*sg(math.sin(t),p),z) for t in
            (math.tau*i/n for i in range(n))] for z,a,b in P])

def desk(molive,mrubber,mbrass):
    m=Mesh()
    for yy in (-97.3,97.3):
        slab(m,0.,yy,((2.56,174.3,13.57),(3.04,176.80,14.32),(8.82,177.52,14.74),
                      (10.85,175.15,13.4)))
    m.put("FootRails | gently everted olive-colored twin stretchers",molive)
    m=Mesh()
    for x in (-150.,150.):
        for y in (-97.3,97.3):
            slab(m,x,y,((.17,13.8,10.3),(.78,15.1,10.88),(2.33,15.81,11.02),(2.61,15.48,10.84)),.44,64)
    m.put("Undersoles | four cork worktop contacts",mrubber)
    m=Mesh()
    for x in (-1,1):
        for y in (-94.5,94.5):
            axial(m,y,24.2,[(x*a,b) for a,b in ((166.84,0.),(166.84,3.84),(167.02,4.12),
                         (167.77,4.01),(168.04,2.51),(168.04,0.))],56)
    m.put("Fasteners | bronze cheek joinery caps",mbrass)

def section(x,y,z,r,n=96):
    return [(x,y+r*math.cos(math.tau*i/n),z+r*math.sin(math.tau*i/n)) for i in range(n)] if r else [(x,y,z)]

def axial(m,y,z,P,n=96,closed=False):
    m.add([section(x,y,z,r,n) for x,r in P],close=closed)

def rails(wood,brass):
    B=Mesh()
    for j,y in enumerate(Y,1):
        z=center(y)
        Q=((141.1,7.24),(145.7,7.03),(146.54,6.49),(147.63,5.82),(148.01,5.41),
           (166.98,5.41),(167.54,5.12),(170.17,5.12),(170.58,4.81),(170.73,4.44),(170.73,0.))
        P=[(-x,r) for x,r in reversed(Q)]+[(-136.1,7.28),(136.1,7.28)]+list(Q)
        m=Mesh();axial(m,y,z,P)
        ob=m.put("Rail"+str(j)+" | individually removable tapered walnut rod",wood,
                 lambda _,x,y,z,p,me:(.50+5*y+2.4*z,.50+2.8*x))
        p=Vector((0.,.001*y,.001*z))
        ob.data.transform(Matrix.Translation(-p))
        ob.location=p
        for s in (-1,1):
            axial(B,y,z,[(s*x,r) for x,r in ((167.69,5.16),(167.69,5.30),(168.08,5.46),
                       (169.79,5.46),(170.17,5.29),(170.17,5.16))],96,True)
    B.put("Bands | fourteen independent annular champagne bands",brass)

def product(root,out):
    ash,wood,olive,brass,cork=pbr(root,out)
    side_frame(ash);desk(olive,cork,brass);rails(wood,brass)

def hanging(y,x,drop0,drop1,rank):
    z=center(y)
    zbase=z
    # Neutral mid-line rests 0.11 mm clear of the cylinder after application of thickness.
    rad=8.02
    A=[]
    for a in range(18):
        t=a/18.
        dz=drop0*(1.-t)
        sway=.025*dz*math.sin(.08*dz+.77*rank)*min(1.,dz/29.)
        A.append((y-rad+sway,z-dz,-1.,.0))
    for a in range(35):
        t=math.pi*(1-a/34)
        A.append((y+rad*math.cos(t),z+rad*math.sin(t),math.cos(t),math.sin(t)))
    for a in range(1,19):
        dz=drop1*(a/18.)
        sway=.021*dz*math.sin(.059*dz+1.02*rank)*min(1.,dz/29.)
        A.append((y+rad+sway,z-dz,1.,.0))
    m=Mesh()
    for i,(y,z,ny,nz) in enumerate(A):
        fall=abs(z-zbase)
        dx=.95*min(1.,fall/87.)*math.sin(.23*i+.49*rank)
        w=3.65+.23*math.sin(.18*i+.61*rank)
        for side,u in ((-1.,-1.),(-1.,1.),(1.,1.),(1.,-1.)):
            h=.63*side
            m.v.append((x+dx+u*w,y+h*ny,z+h*nz))
    for i in range(len(A)-1):
        k=4*i
        for j in range(4):
            w=(j+1)%4
            m.f.append((k+j,k+w,k+w+4,k+j+4))
    m.f.insert(0,(3,2,1,0))
    k=len(m.v)-4;m.f.append((k,k+1,k+2,k+3))
    return m

def ribbon_plan():
    return [(j,y,-97.5+k*31.9+4.5*math.sin(k*.8+j),min(150.,center(y)-44.)*(.72+.20*math.sin(k*.7+j)**2),
             min(139.,center(y)-40.)*(.65+.27*math.cos(k*.6+j)**2),j*7+k)
            for j,y in enumerate(Y) if j!=5 for k in range(6 if j%2==0 else 5)]

def stage_pose(sc,view):
    if view=="detail":
        part(sc,"Rail4").location.z+=.039
        # Detach its two rings from the group temporarily without disturbing delivered data.
        bands=part(sc,"Bands")
        bm=bmesh.new()
        try:
            bm.from_mesh(bands.data)
            for v in bm.verts:
                if abs(v.co.y)<.0062:
                    v.co.z+=.039
            bm.to_mesh(bands.data)
        finally:
            bm.free()
    if view=="use":
        pasta=plain("Temporary warm fresh fettuccine",(.685,.441,.162),.73)
        nodes=pasta.node_tree.nodes
        links=pasta.node_tree.links
        tex=nodes.new("ShaderNodeTexNoise");tex.inputs["Scale"].default_value=136.
        bump=nodes.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.285
        bump.inputs["Distance"].default_value=.000084
        links.new(tex.outputs["Fac"],bump.inputs["Height"])
        links.new(bump.outputs["Normal"],nodes["Principled BSDF"].inputs["Normal"])
        for j,y,x,l,r,rank in ribbon_plan():
            hanging(y,x,l,r,rank).put("TMP Fettuccine "+str(rank+1),pasta)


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
    print("H156 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==9 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Nine packed ash, lacquer and walnut 2K maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual ash, lacquer and walnut PBR inputs")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only intended product meshes")
    for k,y in enumerate(Y,1):
        p=Vector((0.,.001*y,.001*center(y)))
        check((part(sc,"Rail"+str(k)).matrix_world.translation-p).length<.000015,
              "Individual rail socket position and pivot preserved")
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
    for k,(_,d) in D.items():
        check(d["euler"]==EULER.get(k,2) and d["bodies"]==COUNTS.get(k,1),"Intended closed shape and penetrations "+k)
    a,b=(0,1,0),(0,-1,0); down=(0,0,-1);up=(0,0,1)
    T=D["Trestles"][0]
    p=[]
    cushion=[]
    for j,y in enumerate(Y,1):
        z=center(y)
        k=D["Rail"+str(j)][0]
        w=370-hit(k,-185.,y,z,(1,0,0))-hit(k,185.,y,z,(-1,0,0))
        p.append(round(w,3))
        check(341.44<w<341.48 and abs(7.28-(13.-hit(k,0,y,z+13.,down)))<.014,
              "Actual rail length and supportive cylindrical profile")
        for x in (-XR,XR):
            h=z+14.4-hit(k,x,y,z+14.4,down)
            check(abs(h-z-RSEAT)<.013,"Actual undersized tenon at both seats")
            for v in (a,b):
                check(abs(hit(T,x,y,anchor(y)-1.1,v)-math.sqrt(RNOTE*RNOTE-1.21))<.016,
                      "Machined scoops are genuinely open")
            floorz=295.-hit(T,x,y,295.,down)
            check(abs(floorz-anchor(y)+RNOTE)<.011,"Actual seat floor")
            cushion.append(z-RSEAT-floorz)
            for i in range(19):
                t=math.pi*i/18
                q=(x,y+RSEAT*math.cos(t),z-RSEAT*math.sin(t))
                floorz2=295.-hit(T,q[0],q[1],295.,down)
                check(q[2]-floorz2>.038 and clear(T,q,up,55.),
                      "An actual tenon underside has a 55 mm collision-free upward lifting path")
    check(min(cushion)>.049 and max(cushion)<.072,"Supported seating with matching near-contact")
    for x in (-150.,150.):
        for y in (-97.3,97.3):
            check(abs(hit(D["Undersoles"][0],x,y,-1.,up)-1.17)<.005 and
                  abs(15-hit(D["FootRails"][0],x,y,15.,down)-10.85)<.007,
                  "Coplanar cork feet and actual top of olive stretcher")
    for x in (-XR,XR):
        check(clear(T,(x,0,55.),up,110.),"Clear architectural arch under both drying ends")
    return dict(rails=len(p),actual_lengths_mm=p,rail_axis_spacing_mm=30.4,
                rail_underface_to_seat_mm=[round(min(cushion),4),round(max(cushion),4)],
                lifted_path_mm=55.,base_support_centres_xy_mm=[[-150.,-97.3],[-150.,97.3],[150.,-97.3],[150.,97.3]],
                parts={k:v for k,(_,v) in D.items()})

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h156-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H156 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00007
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark fig and clay studio counter",(.105,.078,.071),.84))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.29,-.298,.456),60,.340,.229,(1,.951,.892)),
        ((.193,.238,.383),46,.233,.186,(.912,.951,1)),
        ((.222,-.232,.179),10,.172,.151,(1,.948,.883))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0.,-.011,.135))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.002,0.,.137),(.256,-.406,.280),.608),
        "detail": ((.109,-.012,.251),(.279,-.216,.211),.337),
        "use": ((-.001,-.001,.132),(.197,-.403,.265),.605),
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
    with tempfile.TemporaryDirectory(prefix=".h156-render-",dir=out) as tmpdir:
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
    print("H156 PNG SAVED",dest,flush=True)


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


# END H156 RECIPE
