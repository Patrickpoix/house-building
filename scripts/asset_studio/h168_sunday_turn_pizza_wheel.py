"""H168 | 'Sunday Turn': domestic rolling pizza cutter, original design.
Separate full rotary disc, through journal, isolating spacers, two formed
clevis arms, broad finger bolster and hand-shaped cherry handle. The pizza
and cutting board are temporary stage witnesses. Decorative asset, not a
hygiene, durability, safety or manufacturing certification.
Kitchen appliance form references, no copied branding:
https://www.oxo.com/shop/kitchenware/utensils/sets-holders-accessories/oxo-steel-pizza-wheel.html
https://www.roesle.com/en/pizza-cutter/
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

ASSET="H168"
AXLE=48.63
RADIUS=48.63
GRIP_Z=68.7
JOURNAL=2.96
EYE=(186.55,78.1)
ROLES=("Wheel","Cheeks","Pivot","Washers","Guard","Tang","Grip","Hanger")
MATS=("H168 radial satin stainless steel","H168 amber oiled cherry","H168 aged caramel bronze","H168 warm olive enamel")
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
    cloud=.54*np.cos(t*(4.37*x-4.92*y))+.29*np.sin(t*(8.18*x+7.21*y))
    scratch=.56*np.sin(t*(389*x+2.76*y+.26*cloud))+.31*np.cos(t*(609*x+5.34*y))
    fleck=.49*np.sin(t*(257*x-181*y))+.27*np.cos(t*(349*x+283*y))
    g=.54*np.sin(t*(46.32*x+3.17*y+.44*cloud))+.30*np.sin(t*(98.7*x+7.42*y))
    pores=(.5+.5*np.cos(t*(172*x+25.1*y+.46*g)))**12
    metal=material(out,MATS[0],np.array((.526,.541,.540),dtype=np.float32)*
                   (1+(.065*cloud+.046*scratch+.022*fleck)[...,None]),
                   .351+.037*scratch+.021*cloud,.009*(.52*scratch+.19*fleck),90.)
    metal.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.87
    wood=material(out,MATS[1],np.array((.373,.159,.069),dtype=np.float32)*
                  (1+(.181*cloud+.175*g-.106*pores+.024*fleck)[...,None]),
                  .452+.039*g+.046*pores,.014*(.48*g-.26*pores+.15*fleck),86.)
    wood.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.14
    dark=plain(MATS[2],(.325,.205,.089),.396)
    dark.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.75
    olive=plain(MATS[3],(.128,.155,.081),.395)
    oliva=olive.node_tree.nodes["Principled BSDF"]
    oliva.inputs["Coat Weight"].default_value=.23
    oliva.inputs["Coat Roughness"].default_value=.38
    return metal,wood,dark,olive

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
        uv=me.uv_layers.new(name="Rotary satin and oiled cherry charts")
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












def smooth(v):
    w=min(1.,max(0.,v));return w*w*(3.-2.*w)

def ring_y(y,r,x=0.,z=AXLE,n=144):
    return [(x+r*math.cos(t),y,z+r*math.sin(t)) for t in (i*math.tau/n for i in range(n))] if r else [(x,y,z)]

def ring_x(x,y,z,u,v,power=.83,n=108):
    return [(x,y+u*math.copysign(abs(math.cos(t))**power,math.cos(t)),
             z+v*math.copysign(abs(math.sin(t))**power,math.sin(t))) for t in
            (i*math.tau/n for i in range(n))] if u else [(x,y,z)]

def wheel(steel):
    m=Mesh()
    S=((.73,3.27),(.93,3.43),(.93,5.82),(.87,7.10),(.71,8.78),(.69,10.3),
       (.74,11.37),(.74,15.63),(.69,17.01),(.69,31.44),(.64,42.73),(.56,45.40),
       (.38,47.29),(.19,48.24),(.078,RADIUS),(-.078,RADIUS),(-.19,48.24),(-.38,47.29),
       (-.56,45.40),(-.64,42.73),(-.69,31.44),(-.69,17.01),(-.74,15.63),(-.74,11.37),
       (-.69,10.3),(-.71,8.78),(-.87,7.10),(-.93,5.82),(-.93,3.43),(-.73,3.27),
       (.73,3.27))
    m.add([ring_y(y,r,n=240) for y,r in S[:-1]],close=True)
    def brushed(_,x,y,z,p,me):
        r=math.hypot(x,z-AXLE*.001)
        return (.22+12.53*r+.42*x+.31*y,.49+6.1*x+4.8*(z-AXLE*.001)+.83*y)
    ob=m.put("Wheel | free-running radial satin disc and real centre bore",steel,brushed)
    if ob is not None:
        ob.data.transform(Matrix.Translation((0.,0.,-.001*AXLE)))
        ob.location=(0.,0.,.001*AXLE)

def cheeks(olive):
    m=Mesh()
    def capsule(t):
        c,s=math.cos(t),math.sin(t)
        if c<=0.:return 10.10
        d,r=47.65,10.10
        v=r/max(1.e-9,abs(s))
        if v*c<d:return v
        return d*c+math.sqrt(max(0.,r*r-d*d*s*s))
    for mid in (-1.,1.):
        grids=[]
        for shell,offset in ((0,1.44),(0,-1.44),(-1,-1.16),(1,-.99),(2,-.72),(2,.72),
                             (1,.99),(-1,1.16)):
            A=[]
            for t in (i*math.tau/192 for i in range(192)):
                c,s=math.cos(t),math.sin(t)
                if shell==2:
                    r=3.015
                elif shell==1:
                    r=3.30
                elif shell==-1:
                    r=capsule(t)+.32
                else:
                    r=capsule(t)-.23
                x=r*c
                z=AXLE+r*s+(13.54*smooth(x/55.3) if shell<1 else 0.)
                y=mid*(4.87+3.30*smooth((x-14.)/39.6))+offset
                A.append((x,y,z))
            grids.append(A)
        # The ring exterior pass is separated from the small inner bearing tube.
        G=[grids[6],grids[0],grids[7],grids[2],grids[1],grids[3],grids[4],grids[5]]
        m.add(G,close=True)
    return m.put("Cheeks | twin formed olive clevis with open axle support",olive)

def hardware(bronze,steel):
    m=Mesh()
    P=((7.22,0.),(7.22,2.52),(7.14,3.90),(6.89,4.64),(6.57,5.12),(6.35,5.21),
       (6.30,4.92),(6.30,3.25),(6.18,JOURNAL),(-6.18,JOURNAL),(-6.30,3.25),(-6.30,4.92),
       (-6.35,5.21),(-6.57,5.12),(-6.89,4.64),(-7.14,3.90),(-7.22,2.52),(-7.22,0.))
    m.add([ring_y(y,r) for y,r in P])
    m.put("Pivot | single retained journal with rounded bronze ends",bronze)
    m=Mesh()
    for g in (-1.,1.):
        P=[(g*y,r) for y,r in ((.999,3.01),(.999,4.98),(1.11,5.14),(3.28,5.14),
                               (3.414,4.98),(3.414,3.01))]
        if g>0:P.reverse()
        m.add([ring_y(y,r) for y,r in P],close=True)
    m.put("Washers | two separate shoulder spacers",steel)
    m=Mesh()
    S=((55.55,0.,61.1,9.83,7.45,.68),(56.64,0.,62.1,13.65,9.75,.67),
       (58.35,0.,63.22,15.13,10.53,.67),(60.75,0.,64.01,15.67,10.44,.70),
       (62.53,0.,65.10,13.92,9.28,.70),(64.68,0.,66.13,10.77,8.18,.75),
       (69.39,0.,67.46,9.57,7.53,.79),(70.25,0.,68.09,8.61,6.98,.81),
       (70.25,0.,GRIP_Z,4.72,3.44,.84),(69.12,0.,GRIP_Z,4.69,3.38,.85),
       (57.2,0.,62.8,5.11,3.33,.86),(55.55,0.,61.1,5.30,3.59,.86))
    m.add([ring_x(*q) for q in S],close=True)
    m.put("Guard | wide finger bolster with open stepped tang channel",bronze)
    m=Mesh()
    S=((53.9,0.,61.4,4.36,2.48), (57.7,0.,63.15,4.49,2.62),(63.9,0.,66.34,4.31,2.57),
       (69.10,0.,GRIP_Z,4.04,2.69),(76.20,0.,GRIP_Z,4.11,2.65),
       (90.40,0.,GRIP_Z,4.04,2.64),(96.30,0.,GRIP_Z,3.64,2.37),(96.30,0.,GRIP_Z,0.,0.))
    m.add([ring_x(*q) for q in S])
    m.put("Tang | continuous shaped stainless handle tenon",steel)

def wood_grip(wood):
    m=Mesh()
    S=((101.47,0.,GRIP_Z,0.,0.,1.),(101.47,0.,GRIP_Z,4.35,3.04,.84),
       (99.65,0.,GRIP_Z,4.59,3.16,.84),(90.00,0.,GRIP_Z,4.67,3.18,.84),
       (72.70,0.,GRIP_Z,4.72,3.24,.84),(70.38,0.,GRIP_Z,4.97,3.61,.83),
       (70.38,0.,68.2,8.62,6.74,.82),(71.63,0.,68.4,9.66,7.22,.82),
       (76.22,0.,68.66,11.34,8.26,.76),(82.67,0.,69.04,12.77,8.94,.74),
       (90.53,0.,69.65,13.28,9.01,.76),(99.81,0.,70.79,13.37,8.72,.79),
       (112.15,0.,72.25,12.84,8.22,.78),(124.26,0.,73.97,12.54,8.34,.77),
       (137.16,0.,75.52,12.70,8.59,.76),(150.42,0.,77.19,12.89,8.55,.77),
       (162.89,0.,78.77,12.12,8.01,.78),(170.26,0.,79.13,10.15,6.82,.81),
       (174.83,0.,79.24,7.11,5.71,.85),(176.43,0.,79.24,4.88,3.84,.88),
       (176.94,0.,79.24,2.6,2.19,.90),(177.02,0.,79.24,0.,0.,1.))
    m.add([ring_x(*q,n=144) for q in S])
    m.put("Grip | oiled hand-shaped cherry with blind socket",wood,
          lambda _,x,y,z,p,me:(.51+18.2*y+9.3*z,.24+3.58*x+.61*y))

def hanger(bronze):
    m=Mesh()
    A=[]
    for y,u,v in ((1.43,7.03,4.54),(1.62,7.52,4.96),(1.62,11.08,7.11),(1.21,11.72,7.69),
                  (-1.21,11.72,7.69),(-1.62,11.08,7.11),(-1.62,7.52,4.96),(-1.43,7.03,4.54)):
        A.append([(EYE[0]+u*math.cos(t),y,EYE[1]+v*math.sin(t)) for t in
                  (i*math.tau/120 for i in range(120))])
    m.add(A,close=True)
    m.put("Hanger | solid inset oval bronze eye",bronze)

def product(root,out):
    steel,wood,bronze,olive=pbr(root,out)
    wheel(steel);cheeks(olive);hardware(bronze,steel);wood_grip(wood);hanger(bronze)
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
    print("H168 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K satin steel and cherry maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual radial satin and cherry microtexture inputs")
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
    for k,(_,s) in D.items():
        expected=2 if k in ("Pivot","Tang","Grip") else 0
        check(s["euler"]==expected and s["bodies"]==(2 if k in ("Cheeks","Washers") else 1),
              "Expected independent watertight parts and through holes: "+k)
    W,Aw,C,S,G,T,H,E=[D[k][0] for k in ("Wheel","Pivot","Cheeks","Washers","Guard","Tang","Grip","Hanger")]
    Fw=D["Wheel"][1]
    mx,my,mz=part(sc,"Wheel").matrix_world.translation
    check(max(abs(mx)*1000.,abs(my)*1000.,abs(mz*1000.-AXLE))<.004,
          "Axle-centred editable wheel pivot survives reopen/import")
    check(abs(Fw["hi_mm"][0]-Fw["lo_mm"][0]-2*RADIUS)<.007 and abs(Fw["lo_mm"][2])<.007,
          "Actual concentric full wheel and board tangent")
    U=[];J=[];N=[]
    for i in range(32):
        t=i*math.tau/32+.077
        c,s=math.cos(t),math.sin(t)
        v=(c,0,s)
        for y in (-.61,.04,.62):
            w=hit(W,0.,y,AXLE,v)
            j=hit(Aw,0.,y,AXLE,v)
            check(3.268<w<3.272 and abs(j-JOURNAL)<.003 and w-j>.302,
                  "Working wheel bore clears the actual independent pivot over the entire turn")
            U.append(w);J.append(j)
        for y in (-4.90,4.89):
            cool=hit(C,0.,y,AXLE,v)
            check(3.01<cool<3.023,"Axle actually passes through both formed bearing eyes")
            N.append(cool)
    check(clear(W,(0.,-8.,AXLE),(0,1,0),16.3),"Actual axial through bore on rotor mesh")
    widths=[]
    for x,z in ((20.,AXLE+.087),(-23.85,AXLE+.21),(1.18,AXLE+30.47)):
        rear=-3.+hit(W,x,-3.,z,(0,1,0))
        front=3.-hit(W,x,3.,z,(0,-1,0))
        widths.append(front-rear)
    check(1.345<min(widths)<=max(widths)<1.405,"Actual thin continuous cutting disc away from centre")
    zed=AXLE+.117
    r1=6.-hit(W,5.47,6.,zed,(0,-1,0))
    gap=6.-hit(S,4.48,6.,zed,(0,-1,0))
    front=hit(S,4.42,0.,zed,(0,1,0))
    check(.928<r1<.932 and 3.40<gap<3.42 and .997<front<1.001,
          "Separate thrust rings seat just outside the central wheel land")
    bearing=[]
    for x,z in ((-6.3,AXLE+.09),(19.7,AXLE+3.11),(29.71,AXLE+7.32),(35.4,AXLE+11.29)):
        near=hit(C,x,0.,z,(0,1,0))
        far=hit(C,x,0.,z,(0,-1,0))
        wheel_t=-2.2+hit(W,x,-2.2,z,(0,1,0))
        check(min(near,far)-abs(wheel_t)>2.39,"Both stationary clevis sides clear the rotating disc")
        bearing.extend((near-abs(wheel_t),far-abs(wheel_t)))
    # Finger bolster is behind the outer sweep; the lowest non-wheel hardware clears a thick crust.
    separation=D["Guard"][1]["lo_mm"][0]-Fw["hi_mm"][0]
    check(separation>6.89 and min(D[k][1]["lo_mm"][2] for k in ROLES if k!="Wheel")>38.0,
          "Real guard and clevis outside the board/food working depth")
    breadth=D["Guard"][1]["hi_mm"][1]-D["Guard"][1]["lo_mm"][1]
    check(31.30<breadth<31.35,"Broad squared bronze thumb bolster")
    end=65.8+hit(H,65.8,0.,GRIP_Z,(1,0,0))
    tenon=109.-hit(T,109.,0.,GRIP_Z,(-1,0,0))
    check(abs(end-101.47)<.01 and abs(tenon-96.3)<.007 and 5.15<end-tenon<5.19,
          "True blind timber pocket and handle tang end play")
    socket=[]
    for x in (74.63,81.3,90.6,94.74):
        for k in range(16):
            t=k*math.tau/16+.052
            c,s=math.cos(t),math.sin(t)
            wide=hit(H,x,0.,GRIP_Z,(0,c,s))
            narrow=7.-hit(T,x,7.*c,GRIP_Z+7.*s,(0,-c,-s))
            check(wide-narrow>.41,"Tenon fits carved timber recess without planar intersection")
            socket.append(wide-narrow)
    ek,ez=EYE
    eyex=2*hit(E,ek,0.,ez,(1,0,0))
    eyez=2*hit(E,ek,0.,ez,(0,0,1))
    check(clear(E,(ek,-4.,ez),(0,1,0),8.) and abs(eyex-14.06)<.012 and abs(eyez-9.08)<.012,
          "Oval hanging passage fully open")
    return dict(wheel_diameter_mm=round(2*RADIUS,4),editable_axis_y_world_z_mm=round(mz*1000.,5),
                rolling_axial_true_diameter_mm=round(2*min(U),5),pivot_diameter_mm=round(2*min(J),5),
                radial_free_rotation_clearance_min_mm=round(min(U)-max(J),5),
                cheek_bore_min_mm=round(2*min(N),5),wheel_face_thickness_range_mm=[round(min(widths),5),round(max(widths),5)],
                guard_clear_of_sweep_mm=round(separation,5),guard_width_mm=round(breadth,5),
                spacers_side_play_min_mm=round(front-r1,5),clevis_free_spin_clearance_min_mm=round(min(bearing),5),
                handle_join_min_radial_play_mm=round(min(socket),5),socket_depth_mm=round(end-70.38,5),
                pocket_positive_end_play_mm=round(end-tenon,5),oval_hanger_mm=[round(eyex,5),round(eyez,5)],
                parts={k:v for k,(_,v) in D.items()})

def cap(cx,cy,P,w=0.,n=192,phase=0.):
    m=Mesh();Q=[]
    for z,r in P:
        A=[]
        for a in (i*math.tau/(n if r else 1) for i in range(n if r else 1)):
            d=r+w*(.50*math.sin(5*a+.3*phase)+.29*math.sin(11*a+phase)) if r else 0.
            f=w*(.61*math.sin(6*a+.3*phase)+.23*math.sin(13*a+phase)) if r else 0.
            A.append((cx+d*math.cos(a),cy+d*math.sin(a),z+f))
        Q.append(A)
    m.add(Q);return m

def half(sign,P,cx=-29.,off=1.42,n=130,phase=.11):
    m=Mesh()
    Q=[]
    for z,r,a in P:
        if not r:
            Q.append([(cx,sign*(off+44.),z)])
            continue
        L=[]
        for k in range(n+1):
            ang=math.pi*(k if sign>0 else n-k)/n
            c,s=math.cos(ang),math.sin(ang)
            noise=.46*math.sin(6.4*ang+phase)+.28*math.sin(13.7*ang-.31)+.14*math.sin(26.4*ang)
            w=r+a*noise
            L.append((cx+w*c,sign*(off+w*s),z+a*(.68*noise+.21*math.cos(15.4*ang+phase))))
        Q.append(L)
    m.add(Q)
    return m

def cutting_board(mat):
    m=Mesh()
    P=((-11.42,0.),(-11.42,.955),(-11.06,.979),(-9.50,.997),(-7.61,1.),
       (-1.53,.993),(-.40,.977),(0.,.956),(0.,0.))
    m.add([[(-18.+158.5*r*math.cos(t),136.4*r*math.sin(t),z) for t in
            (j*math.tau/216 for j in range(216))] if r else [(-18.,0.,z)] for z,r in P])
    return m.put("TMP round smoked-oak pizza cutting board",mat)

def prepare_pizza():
    crust=plain("TMP blistered honey-brown crust",(.449,.239,.092),.766)
    sauce=plain("TMP warm tomato layer",(.414,.091,.044),.638)
    cheese=plain("TMP pale baked fior di latte",(.727,.512,.262),.615)
    herb=plain("TMP soft fresh basil",(.101,.187,.036),.699)
    timber=plain("TMP smoked-oak board",(.186,.092,.040),.71)
    for m,strength,freq in ((crust,.55,53.),(sauce,.39,101.),(timber,.29,71.)):
        nodes=m.node_tree.nodes
        link=m.node_tree.links
        noise=nodes.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=freq
        bump=nodes.new("ShaderNodeBump");bump.inputs["Strength"].default_value=strength
        bump.inputs["Distance"].default_value=.00042
        link.new(noise.outputs["Fac"],bump.inputs["Height"])
        link.new(bump.outputs["Normal"],nodes["Principled BSDF"].inputs["Normal"])
    cutting_board(timber)
    for s in (-1,1):
        half(s,((.03,0.,0.),(.03,101.17,.45),(.82,105.95,1.20),(3.28,108.75,1.87),(7.84,110.01,2.30),
                (13.70,109.27,2.51),(17.82,106.39,2.83),(19.11,102.13,3.02),(17.48,98.74,2.62),
                (11.64,95.74,2.17),(7.26,90.64,1.51),(6.58,78.65,.99),(6.48,0.,0.)),
             phase=.30*s+.15).put("TMP truly separated handmade pizza half "+str(s),crust)
        half(s,((6.47,0.,0.),(6.48,83.75,.39),(7.05,89.2,1.08),(7.99,91.18,1.30),(8.35,83.97,.82),
                 (8.06,72.1,.48),(8.16,0.,0.)),cx=-29.1,off=1.58,phase=.63*s).put("TMP irregular tomato spread "+str(s),sauce)
    c=Mesh()
    h=Mesh()
    for j,(x,y) in enumerate(((-59.,-67.),(-72.3,-27.8),(-38.2,58.4),(-75.7,29.6),
                              (-23.33,-28.4),(-8.2,37.9),(10.79,-56.8),(32.02,16.38),(46.1,-40.78),
                              (-9.73,73.26),(-106.41,-5.93),(7.1,60.57))):
        r=7.36+1.74*math.cos(1.22*j+.88)
        P=((7.84,0.),(7.84,r*.81),(8.34,r*.97),(8.95,r),(10.39,r*.91),(11.54,r*.76),(12.82,r*.34),(13.,0.))
        tmp=cap(x,y,P,.64,72,j)
        n=len(c.v);c.v.extend(tmp.v);c.f.extend(tuple(i+n for i in f) for f in tmp.f)
        if j in (0,2,4,7,8,9):
            a=.87*j+.3
            c0,s0=math.cos(a),math.sin(a)
            X=x+2.4*math.cos(j);Y=y+3.2*math.sin(j)
            h.add([[(X+r*(7.84*c0*math.cos(t)-3.61*s0*math.sin(t)),
                      Y+r*(7.84*s0*math.cos(t)+3.61*c0*math.sin(t)),
                      z+.46*r*math.cos(t)) for t in (i*math.tau/66 for i in range(66))]
                     if r else [(X,Y,z)] for z,r in
                   ((12.72,0.),(12.72,.47),(12.85,.84),(13.19,1.),(13.51,.79),(13.91,.54),(14.38,0.))])
    c.put("TMP warm uneven melted cheese",cheese);h.put("TMP hand-shaped basil leaves",herb)

LAY=math.radians(87.0)
SHOTS={
    "hero":((.069,-.049,.015),(.080,-.166,.342),.307),
    "detail":((.006,-.049,.009),(.062,-.153,.287),.152),
    "use":((.010,-.002,.021),(.148,-.249,.320),.356),
}

def rest_on_stage(front,rear):
    ca,sa=math.cos(LAY),math.sin(LAY)
    def along(A):
        return [(x,sa*y+ca*z) for x,y,z in A]
    F=along(front);R=along(rear)
    def minimum(A,a):
        u,v=math.cos(a),math.sin(a)
        return min(z*u-x*v for x,z in A)
    lo,hi=-.27,.27
    check(minimum(F,lo)<minimum(R,lo) and minimum(F,hi)>minimum(R,hi),
          "Two broad, real resting contacts")
    for _ in range(38):
        t=.5*(lo+hi)
        if minimum(F,t)>minimum(R,t):hi=t
        else:lo=t
    t=.5*(lo+hi)
    check(abs(minimum(F,t)-minimum(R,t))<1.e-8,"Settle rotating head and grip onto one stage plane")
    return t,-minimum(F,t)

def stage_pose(sc,view):
    if view=="use":
        T=Matrix.Translation((.006,0.,.00020))
        W=part(sc,"Wheel")
        W.matrix_world=T @ W.matrix_world @ Matrix.Rotation(math.radians(36.),4,"Y")
        for key in ROLES:
            if key!="Wheel":
                ob=part(sc,key);ob.matrix_world=T @ ob.matrix_world
        prepare_pizza()
        return
    def group(roles):
        return [tuple(ob.matrix_world@v.co) for k in roles for ob in (part(sc,k),) for v in ob.data.vertices]
    f=group(ROLES[:6]);r=group(ROLES[6:])
    a,b=rest_on_stage(f,r)
    M=Matrix.Translation((0.,0.,b+.00004)) @ Matrix.Rotation(a,4,"Y") @ Matrix.Rotation(LAY,4,"X")
    for k in ROLES:
        o=part(sc,k);o.matrix_world=M @ o.matrix_world

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h168-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H168 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.012 if view=="use" else -.00010
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary warm putty counter",(.107,.073,.062),.82))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.175,-.148,.252),21.6,.239,.166,(1,.940,.869)),
        ((.192,.133,.235),17.4,.167,.117,(.900,.942,1)),
        ((.213,-.075,.119),4.7,.083,.153,(1,.955,.899))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.038,-.033,.022))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.cycles.max_bounces=7
    scene.render.resolution_x=size
    scene.render.resolution_y=round(size*.75)
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=-1.12
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h168-render-",dir=out) as tmpdir:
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
    print("H168 PNG SAVED",dest,flush=True)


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


# END H168 RECIPE
