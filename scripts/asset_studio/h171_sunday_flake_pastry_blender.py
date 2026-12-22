"""H171 | 'Sunday Flake': hand pastry blender for working butter into flour.
Original open five-ribbon cradle with radiused butter-contact edges, plum
graphite side bridges, genuinely fitted walnut grip and warm bronze rivets.
A stationary cut-in utensil; not a rotating mixer, dough dock or potato masher.
Temporary bowl, butter and flour illustrate use, never exported.
https://www.oxo.com/dough-blender-with-blades.html
https://www.kitchenaid.com/countertop-appliances/pinch-of-help/what-is-a-pastry-blender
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

ASSET="H171"
NECK=96.74
OFFSET=(-23.9,-11.95,0.,11.95,23.9)
ROLES=("Ribbons","Cheeks","Pins","EndCollars","Grip","Rivets")
MATS=("H171 satin stainless steel","H171 warm black walnut","H171 patinated honey bronze","H171 plum graphite satin")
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
    metal=material(out,MATS[0],np.array((.512,.496,.470),dtype=np.float32)*
                   (1+(.065*cloud+.046*scratch+.022*fleck)[...,None]),
                   .351+.037*scratch+.021*cloud,.009*(.52*scratch+.19*fleck),90.)
    metal.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.87
    wood=material(out,MATS[1],np.array((.301,.157,.077),dtype=np.float32)*
                  (1+(.181*cloud+.175*g-.106*pores+.024*fleck)[...,None]),
                  .452+.039*g+.046*pores,.014*(.48*g-.26*pores+.15*fleck),86.)
    wood.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.14
    dark=plain(MATS[2],(.332,.236,.129),.421)
    dark.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.75
    blue=plain(MATS[3],(.160,.081,.093),.395)
    glaze=blue.node_tree.nodes["Principled BSDF"]
    glaze.inputs["Coat Weight"].default_value=.23
    glaze.inputs["Coat Roughness"].default_value=.38
    return metal,wood,dark,blue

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
        uv=me.uv_layers.new(name="Satin ribbon and walnut UV")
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












def ring_x(x,y,z,r,s=None,n=128,p=1.):
    return [(x,y+r*math.copysign(abs(math.cos(t))**p,math.cos(t)),
             z+(r if s is None else s)*math.copysign(abs(math.sin(t))**p,math.sin(t)))
             for t in (i*math.tau/n for i in range(n))] if r else [(x,y,z)]

def centre(k,t):
    c,s=math.cos(t),math.sin(t)
    return (56.77*s,OFFSET[k]*(1.-.352*s*s)+.12*s*(2-k)**2,64.34-59.11*c)

def bands(steel):
    m=Mesh()
    for i in range(5):
        L=[]
        for t in (-1.49+j*2.98/176 for j in range(177)):
            x,y,z=centre(i,t)
            c,s=math.cos(t),math.sin(t)
            d=math.hypot(56.77*c,59.11*s)
            u,v=-59.11*s/d,56.77*c/d
            side=.92-.10*(1.-abs(s))+.14*s*s
            skirt=1.01+.22*s*s
            k=1.-.24*abs(s)**14
            B=((-4.93*k,0.),(-4.84*k,-.24),(-4.52*k,-.40),(-2.35*k,-.74*side),
               (.67*k,-side),(3.87*k,-skirt),(4.54*k,-.86*skirt),(4.71*k,-.45*skirt),
               (4.78*k,0.),(4.71*k,.45*skirt),(4.54*k,.86*skirt),(3.87*k,skirt),
               (.67*k,side),(-2.35*k,.74*side),(-4.52*k,.40),(-4.84*k,.24))
            L.append([(x+r*u,y+w,z+r*v) for r,w in B])
        m.add(L)
    m.put("Ribbons | five continuous independently formed butter-working hoops",steel,
          lambda _,x,y,z,p,me:(.50+5.41*x+8.46*y,.13+6.06*z+3.45*y))

def plate_boundary(t):
    # Polar radial mapping from the true bearing centre to a soft-sided plate outline.
    P=((22.2,57.17),(22.58,60.64),(21.36,63.64),(18.17,68.89),(15.02,74.33),(13.41,77.76),
       (12.14,83.68),(11.57,90.46),(11.95,96.84),(11.14,103.63),(8.84,107.34),
       (5.31,109.64),(0.,110.09),(-5.47,109.61),(-8.83,107.48),(-11.43,103.39),
       (-12.06,96.09),(-11.37,88.53),(-12.45,81.66),(-14.37,75.90),(-17.23,70.22),
       (-21.91,65.32),(-22.88,60.90),(-22.31,57.81),(-19.59,55.14),(-12.54,54.17),
       (0.,54.08),(12.31,54.10),(19.59,54.96))
    c,s=math.cos(t),math.sin(t)
    r=[]
    for (a,b),(d,e) in zip(P,P[1:]+P[:1]):
        b-=NECK;e-=NECK;v=d-a;w=e-b
        den=c*w-s*v
        if abs(den)<1.e-10:continue
        f=(s*a-c*b)/den
        g=(a*w-b*v)/den
        if -1.e-9<=f<=1.+1.e-9 and g>0.:r.append(g)
    return min(r)

def cheek(plum):
    m=Mesh()
    for sg in (-1.,1.):
        Q=[]
        for x,k,hole in ((54.80,0.,4.51),(55.44,0.,4.29),(60.23,0.,4.29),(60.75,0.,4.52),
                         (60.75,.944,0.),(60.50,.981,0.),(59.79,1.00,0.),(55.64,1.,0.),
                         (55.02,.981,0.),(54.80,.950,0.)):
            B=[]
            for t in (j*math.tau/180 for j in range(180)):
                r=hole if hole else plate_boundary(t)*k
                yy,zz=r*math.cos(t),NECK+r*math.sin(t)
                bend=0. if hole else .53*min(1.,max(0.,(79.-zz)/22.))
                B.append((sg*(x+bend),yy,zz))
            Q.append(B)
        m.add(Q if sg>0. else Q[::-1],close=True)
    m.put("Cheeks | plum metal side bridges with true fitted through bores",plum)

def fasteners(bronze):
    m=Mesh()
    H=((44.63,0.),(44.63,3.36),(45.32,3.83),(46.24,3.98),(54.29,3.98),
       (55.44,4.01),(60.75,4.01),(60.79,5.61),(61.11,6.24),(61.75,6.51),
       (62.37,6.26),(62.76,5.13),(62.92,3.36),(62.99,0.))
    for sg in (-1.,1.):
        m.add([ring_x(sg*x,0.,NECK,r,n=120) for x,r in (H if sg>0. else H[::-1])])
    m.put("Pins | independent turned walnut-joint rivets",bronze)
    m=Mesh()
    H=((53.65,4.23),(53.65,8.45),(54.66,8.79),(55.32,8.74),(55.53,8.35),
       (55.53,4.50),(54.76,4.23))
    for sg in (-1.,1.):
        m.add([ring_x(sg*x,0.,NECK,r,n=120) for x,r in (H if sg>0. else H[::-1])],close=True)
    m.put("EndCollars | hollow bronze slip collars protect the timber ends",bronze)
    m=Mesh()
    H=((60.72,0.),(60.72,2.62),(61.01,2.92),(61.27,2.91),(61.69,2.62),
       (62.02,1.98),(62.12,.86),(62.16,0.))
    for sg in (-1.,1.):
        for i in range(5):
            y=OFFSET[i]*.647+sg*.116*(2-i)**2
            z=60.67+(.40*(-1 if i%2 else 1))
            m.add([ring_x(sg*x,y,z,r,n=80) for x,r in (H if sg>0. else H[::-1])])
    m.put("Rivets | ten peened heads lock the five separate ribbon joints",bronze)

def grip(wood):
    m=Mesh()
    H=((-41.72,0.,NECK,0.,0.,1.),(-41.72,0.,NECK,4.17,4.11,.97),
       (-43.03,0.,NECK,4.30,4.19,.95),(-52.43,0.,NECK,4.35,4.24,.95),
       (-54.64,0.,NECK,4.65,4.54,.93),(-54.64,0.,NECK,8.28,8.25,.85),
       (-53.52,0.,NECK,9.23,8.97,.84),(-50.24,0.,NECK+.09,10.87,9.77,.83),
       (-43.86,0.,NECK+.44,12.91,10.80,.81),(-34.07,0.,NECK+.94,14.64,12.09,.79),
       (-20.31,0.,NECK+1.54,14.79,12.23,.77),(-7.44,0.,NECK+1.66,14.48,12.37,.76),
       (6.72,0.,NECK+1.48,14.50,12.54,.76),(21.22,0.,NECK+1.16,14.82,12.44,.78),
       (34.72,0.,NECK+.91,14.12,11.93,.80),(43.74,0.,NECK+.50,12.57,10.52,.81),
       (50.33,0.,NECK+.14,10.71,9.68,.83),(53.63,0.,NECK,9.25,8.96,.84),
       (54.64,0.,NECK,8.28,8.25,.85),(54.64,0.,NECK,4.65,4.54,.93),
       (52.43,0.,NECK,4.35,4.24,.95),(43.03,0.,NECK,4.30,4.19,.95),
       (41.72,0.,NECK,4.17,4.11,.97),(41.72,0.,NECK,0.,0.,1.))
    m.add([ring_x(x,y,z,r,s,n=144,p=p) for x,y,z,r,s,p in H])
    m.put("Grip | full sculpted walnut bridge with two blind fitted ends",wood,
          lambda _,x,y,z,p,me:(.52+14.44*y+13.25*z,.55+3.77*x+.52*z))

def product(root,out):
    steel,wood,bronze,plum=pbr(root,out)
    bands(steel);cheek(plum);fasteners(bronze);grip(wood)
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
    print("H171 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K satin steel and walnut maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual radial satin and walnut microtexture inputs")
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
def xyz(o):
    return [tuple((o.matrix_world@v.co)*1000.) for v in o.data.vertices]

def fit(sc):
    D={k:surface(part(sc,k)) for k in ROLES}
    for k,(_,s) in D.items():
        n={"Ribbons":5,"Cheeks":2,"Pins":2,"EndCollars":2,"Rivets":10}.get(k,1)
        e=0 if k in ("Cheeks","EndCollars") else 2*n
        check((s["bodies"],s["euler"])==(n,e),f"{k} bodies and Euler not as expected")
    B,C,P,E,W,V=[D[k][0] for k in ROLES]
    passages=[];working=[]
    for x in (.15,16.20,29.6,-16.1):
        a=math.asin(x/56.77)
        yc=[centre(i,a)[1] for i in range(5)]
        z=centre(0,a)[2]
        limits=[]
        for y in yc:
            left=y-4.+hit(B,x,y-4.,z,(0,1,0))
            right=y+4.-hit(B,x,y+4.,z,(0,-1,0))
            check(.99<right-left<2.07,"Same thin worked section for every true individual ribbon")
            limits.append((left,right))
        for (_,hi),(lo,_) in zip(limits,limits[1:]):
            sep=lo-hi
            check(8.65<sep<10.75,"Real open ingredients gaps, not a masher grid or face material")
            q=(hi+lo)*.5
            check(clear(B,(x,q,z-7.1),(0,0,1),18.),
                  "Completely open notch between each pair of butter-working ribbons")
            passages.append(sep)
    for i in range(5):
        _,y,z=centre(i,.0)
        tip=-2.7+hit(B,0.,y,-2.7,(0,0,1))
        heel=-2.7+hit(B,0.,y+.51,-2.7,(0,0,1))
        check(.278<tip<.323 and heel-tip>.44,"Rounded feeding lip and non-flat ribbon section")
        working.append(tip)
    for x in (-37.6,-18.0,0.07,18.73,38.2):
        for z in (44.,53.,63.,71.,76.7):
            check(all(clear(D[k][0],(x,-24.7,z),(0,1,0),52.) for k in ROLES),
                  "Large truly open index and knuckle area")
    hand=77.21+hit(W,.05,0.,77.21,(0,0,1))
    check(84.5<hand<86.6,"Actual high contoured walnut cross grip")
    rad=[];joint=[];tips=[]
    for g in (-1.,1.):
        check(clear(C,(g*52.6,.17,NECK+.09),(g,0,0),11.2),"Through bore in both cheek shoulders")
        left=g*64.93+(-g)*hit(W,g*64.93,0.,NECK,(-g,0,0))
        t=g*38.81+g*hit(P,g*38.81,0.,NECK,(g,0,0))
        check(abs(abs(left)-41.72)<.017 and 2.89<abs(t-left)<2.93,
              "True twin blind grip sockets with terminal play")
        tips.append(abs(t-left))
        for j in range(16):
            th=(j+.11)*math.tau/16
            c,s=math.cos(th),math.sin(th)
            a=hit(C,g*57.82,0.,NECK,(0,c,s))
            p=hit(P,g*57.82,0.,NECK,(0,c,s))
            q=hit(W,g*48.8,0.,NECK,(0,c,s))
            w=hit(P,g*48.8,0.,NECK,(0,c,s))
            check(.275<a-p<.285 and .20<q-w<.43,
                  "Separate positive side and walnut slip-fit clearances")
            rad.append(a-p);joint.append(q-w)
    seating=[]
    for g in (-1.,1.):
        for k in range(5):
            _,y,z=centre(k,g*1.482)
            o=69.2-hit(C,g*69.2,y,z,(-g,0,0))
            p=43.9+hit(C,g*43.9,y,z,(g,0,0))
            b=69.2-hit(B,g*69.2,y,z,(-g,0,0))
            check(b>p+3.40 and b<o-.18,"Each real ribbon seats inside its two fork shoulders")
            seating.append(b-p)
    check(clear(E,(72.65,0.,NECK),( -1,0,0),146.),"Both bronze grip collars are hollow rings")
    low=D["Ribbons"][1]["lo_mm"][2]
    return dict(ribbon_count=5,actual_open_passages_sampled=len(passages),ribbon_gap_mm=[round(min(passages),5),round(max(passages),5)],
                working_span_mm=round(D["Ribbons"][1]["hi_mm"][0]-D["Ribbons"][1]["lo_mm"][0],5),
                total_open_height_at_handle_mm=round(hand-low,5),
                minimum_ribbon_seat_mm=round(min(seating),5),
                working_bottom_contact_z_mm=round(min(working),5),cheek_pin_radial_clearance_mm=round(min(rad),5),
                wood_pin_radial_clearance_mm=round(min(joint),5),wood_hidden_positive_end_play_mm=round(min(tips),5),
                parts={k:v for k,(_,v) in D.items()})
SHOTS={
    "hero":((.004,.002,.054),(.093,-.161,.131),.189),
    "detail":((.001,.002,.032),(.083,-.184,.131),.144),
    "use":((.006,-.002,.059),(.122,-.181,.205),.264),
}

def receiving_bowl(mat):
    m=Mesh();L=[]
    for z,r in ((.08,0.),(.08,39.49),(.77,41.65),(3.41,43.48),(6.78,47.14),(13.28,63.89),
                (20.14,76.63),(28.06,86.22),(38.78,94.05),(46.73,97.09),(52.55,98.31),
                (55.93,98.49),(57.03,97.72),(57.48,96.93),(57.29,95.64),(56.64,94.78),
                (54.61,94.21),(50.81,93.53),(44.15,90.31),(37.78,86.79),(31.67,80.20),
                (25.07,72.66),(20.16,64.30),(16.38,55.79),(13.70,43.16),(12.07,25.88),(11.61,0.)):
        L.append([(r*math.cos(t),r*math.sin(t),z) for t in (i*math.tau/176 for i in range(176))] if r else [(0.,0.,z)])
    m.add(L);m.put("TMP mineral blue earthenware mixing bowl",mat)

def flour_lump(x,y,z0,r,h,j=0.):
    m=Mesh();A=[]
    for f,d in ((0.,0.),(.72,.02),(1.,.127),(.865,.43),(.62,.72),(.32,.955),(0.,1.)):
        if f:
            B=[]
            for t in (k*math.tau/56 for k in range(56)):
                a=r*f*(1.+.13*math.sin(5*t+j)+.056*math.sin(11*t-1.3*j))
                z=z0+h*(d+.11*f*math.sin(4*t+j)+.076*f*math.cos(8*t))
                B.append((x+a*math.cos(t),y+.78*a*math.sin(t),z))
            A.append(B)
        else:A.append([(x,y,z0+h*d)])
    m.add(A);return m

def food_stage():
    bowl=plain("TMP dark slate-blue celadon",(.072,.140,.173),.44)
    butter=plain("TMP muted cold golden butter",(.626,.326,.105),.61)
    soft=butter.node_tree.nodes["Principled BSDF"]
    soft.inputs["Subsurface Weight"].default_value=.11
    soft.inputs["Subsurface Radius"].default_value=(1.,.46,.16)
    flour=plain("TMP pale wheat flour",(.562,.449,.329),.91)
    for mat,sc,bm in ((bowl,65.,.12),(flour,112.,.67),(butter,91.,.17)):
        n=mat.node_tree.nodes;l=mat.node_tree.links
        t=n.new("ShaderNodeTexNoise");t.inputs["Scale"].default_value=sc
        b=n.new("ShaderNodeBump");b.inputs["Strength"].default_value=bm;b.inputs["Distance"].default_value=.00032
        l.new(t.outputs["Fac"],b.inputs["Height"])
        l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    receiving_bowl(bowl)
    main=flour_lump(-5.,-4.61,12.24,55.08,9.1,5.4)
    sacks=[(-32.54,-22.44,16.59,14.52,5.07),(-24.18,25.72,16.50,14.84,6.33),
           (49.36,-16.32,15.90,10.89,7.02),(31.19,26.88,16.89,13.30,5.70),
           (-14.02,17.17,17.78,15.69,5.54),(4.63,-36.56,17.62,13.26,4.11)]
    for j,(x,y,z,r,h) in enumerate(sacks):
        p=flour_lump(x,y,z,r,h,j);n=len(main.v)
        main.v.extend(p.v);main.f.extend(tuple(n+i for i in f) for f in p.f)
    main.put("TMP uneven bed of flour, divided into real solids",flour)
    m=Mesh()
    for j,(x,y,z,rx,ry,h) in enumerate(((-37.78,-14.34,18.30,7.31,6.64,12.02),
                                      (-25.52,-29.02,19.33,5.83,6.05,10.19),(17.12,-31.44,19.11,7.34,5.98,11.36),
                                      (31.02,-13.31,19.25,7.89,7.12,9.90),(36.45,11.32,19.86,6.51,6.49,10.91),
                                      (-8.80,-23.65,20.12,7.03,5.28,11.99),(-20.64,14.36,20.42,6.77,5.66,9.93),
                                      (4.67,2.51,20.19,6.50,5.59,10.93),(-29.19,35.6,18.23,6.78,6.03,8.89),
                                      (-15.22,-42.36,17.83,3.48,3.18,4.47),(29.78,-41.15,15.41,3.37,4.53,5.42))):
        v=.63*j+.10;c,s=math.cos(v),math.sin(v)
        Q=[]
        for a,b in ((0.,0.),(.77,0.),(.936,.086),(1.,.185),(1.014,.727),(.959,.886),(.826,.967),(.49,.985),(0.,1.)):
            L=[]
            if not a:
                Q.append([(x,y,z+h*b)]);continue
            for t in (i*math.tau/76 for i in range(76)):
                f=math.copysign(abs(math.cos(t))**.38,math.cos(t))
                g=math.copysign(abs(math.sin(t))**.39,math.sin(t))
                xc=a*rx*f;yc=a*ry*g
                L.append((x+c*xc-s*yc,y+s*xc+c*yc,z+h*b+a*(.25*f+.27*g+.19*math.sin(7*t+j))))
            Q.append(L)
        m.add(Q)
    m.put("TMP recognizable cold butter cubes at different crushing stages",butter)
    m=Mesh()
    for k in range(168):
        a=math.tau*((k*.618033+ .113)%1.)
        b=math.sqrt((k*.7367+ .093)%1.)
        x=57.*b*math.cos(a)-2.;y=47.*b*math.sin(a)-3.1
        h=.22+1.14*((k*.31523+.17)%1.)**2
        r=.28+.61*((k*.5731+.07)%1.)**2
        z=14.39+4.51*(1.-b)%3.
        p=flour_lump(x,y,z,r,h,k*.1)
        i=len(m.v);m.v.extend(p.v);m.f.extend(tuple(j+i for j in f) for f in p.f)
    m.put("TMP fine variable flour and butter crumbs",flour)

def stage_pose(sc,view):
    if view=="use":
        T=Matrix.Translation((0.,.004,.0194))@Matrix.Rotation(math.radians(6.3),4,"X")
        for k in ROLES:
            o=part(sc,k);o.matrix_world=T@o.matrix_world
        food_stage()
    else:
        T=Matrix.Translation((0.,0.,-.00026))
        for k in ROLES:
            o=part(sc,k);o.matrix_world=T@o.matrix_world

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h171-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H171 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00006
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary brown graphite counter",(.088,.067,.058),.83))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.151,-.193,.220),22.5,.161,.172,(1,.941,.862)),
        ((.182,.086,.205),15.7,.146,.119,(.908,.949,1)),
        ((.167,-.131,.138),4.9,.102,.127,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.004,.000,.057))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.15
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h171-render-",dir=out) as tmpdir:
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
    print("H171 PNG SAVED",dest,flush=True)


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


# END H171 RECIPE
