"""H181 | 'First Light': conical paper-filter coffee dripper.
Original deep juniper glaze, curved air ribs, ash cradle with over-rim vents,
and a true open throat. Brewing uses a paper cone (photography prop only), not
an integrated immersion valve, grinder, kettle, carafe, or bottle funnel.
Geometry and fit proof only, not food/material/thermal or measured liquid flow.
Conical filter support: https://www.hario-europe.com/products/v60-ceramic-colour-drippers-02
Air relief and removable support: https://origami-kai.com/en/products/origami_dripper_m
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

ASSET="H181"
N=480
RIBS=15
ROLES=("Cone","Cradle")
MATS=("H181 juniper mineral glaze","H181 honey ash over-rim cradle")
LIFT=73.96
CUP_RIM=(39.30,42.05)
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
    cloud=.51*np.sin(t*(4.6*x-2.7*y))+.28*np.sin(t*(10.03*x+6.64*y))+.20*np.cos(t*(29.7*x-6.*y))
    grain=.52*np.cos(t*(131*x+137.3*y))+.32*np.sin(t*(197*x-159.3*y))
    dots=np.clip((.53*np.cos(t*(175*x+36.9*y))+.32*np.sin(t*(117*x-128*y))+
                  .41*np.cos(t*(146*x-156*y))-.81)*2.75,0.,1.)
    mug=material(out,MATS[0],np.array((.097,.246,.211),dtype=np.float32)*
             (1+(.138*cloud+.045*grain)[...,None])+dots[...,None]*
             np.array((.127,.085,.051),dtype=np.float32),
             .326+.054*cloud+.028*grain+.052*dots,.0062*(grain+.25*cloud)-.0048*dots,74.)
    sh=mug.node_tree.nodes["Principled BSDF"]
    sh.inputs["Coat Weight"].default_value=.255
    sh.inputs["Coat Roughness"].default_value=.252
    drift=.59*np.sin(t*(1.58*x+1.18*y))+.42*np.cos(t*(3.6*x+.31*y))
    rings=np.sin(t*(71.6*y+1.1*x+.51*drift+.21*cloud))
    pores=np.clip(.60*np.cos(t*(109.0*y+.49*drift))+.44*np.cos(t*(17.8*x-88.9*y))-.698,0.,1.)
    fleck=.42*np.sin(t*(231.1*y+5.11*x+drift))+.34*np.cos(t*(378.8*y-7.4*x-.57*drift))
    maple=material(out,MATS[1],np.array((.356,.208,.106),dtype=np.float32)*
             (1+(.19*rings+.080*drift+.063*fleck-.38*pores)[...,None]),
             .417+.064*rings+.067*pores,.0132*(.59*rings+.24*fleck-1.07*pores),65.)
    m=maple.node_tree.nodes["Principled BSDF"]
    m.inputs["Coat Weight"].default_value=.162
    m.inputs["Coat Roughness"].default_value=.392
    return mug,maple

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
    q=min(1.,max(0.,a))
    return q*q*(3.-2.*q)

def inner_r(z):
    return 11.35+.609*(z-4.35)

def twist(z):
    return .0135*(z-12.)+.104*math.sin(.089*(z-13.))

def tip(z):
    return 1.78*ease((z-10.9)/13.)*ease((76.86-z)/7.66)

def rib(a,z):
    return max(0.,math.cos(RIBS*(a-twist(z))))**7.5*tip(z)

def throw_wave(a,z):
    return .23*ease((z-16.88)/12.)*ease((76.5-z)/9.)*math.cos(10*a-.056*z)

def circle(profile,builder=None,n=N):
    T=[j*math.tau/n for j in range(n)]
    m=Mesh()
    Q=[]
    for r,z in profile:
        if not r:Q.append([(0.,0.,z)]);continue
        Q.append([(*rad(r,t),z) if builder is None else builder(r,z,t) for t in T])
    return m,Q

def cone():
    outer=((11.375,2.70),(11.53,2.42),(11.88,2.28),(16.91,2.28),(17.37,2.37),
           (17.70,2.67),(17.75,3.34),(17.75,4.96),(18.11,5.57),(18.71,6.15),
           (19.25,6.42),(24.60,6.42),(25.65,6.51),(26.34,6.92),
           (26.42,7.46),(25.92,8.27),(24.91,9.26),(23.79,10.11),
           (22.78,11.41),(22.16,13.11),(22.06,14.88),(22.30,16.15),(22.48,17.19))
    outer+=tuple((inner_r(z)+3.10+.22*math.sin(.246*z),z) for z in
                 (18.03+1.14*j for j in range(51)))
    lip=((58.45,75.90),(59.01,76.75),(59.21,77.64),(58.98,78.42),
         (58.42,78.88),(57.68,79.09),(56.98,78.98),(56.51,78.76),
         (56.29,78.27),(56.22,77.91))
    inner=tuple((inner_r(z),z) for z in (77.39-.98*j for j in range(75)))+((11.36,4.14),(11.28,3.55),(11.29,3.04))
    T=[j*math.tau/N for j in range(N)]
    def spin(profile,b):
        return [[(*rad(r+b(t,z),t),z) for t in T] for r,z in profile]
    m=Mesh()
    m.add(spin(outer,throw_wave)+spin(lip,lambda *_:0.)+spin(inner,lambda t,z:-rib(t,z)),True)
    return m

def scallop(a):
    return max(0.,math.cos(3.*a+.51))**9

def vent(a):
    return max(0.,math.cos(3.*a-.81))**52

def cradle():
    profile=((18.105,3.49,0.,0.),(18.105,4.27,0.,0.),(18.19,5.14,0.,0.),(18.43,5.84,0.,0.),(18.87,6.18,0.,0.),
             (19.34,6.374,0.,0.),(22.53,6.374,0.,0.),(25.45,6.374,0.,0.),
             (26.37,6.46,0.,0.),(27.23,6.71,0.,0.),(29.11,7.37,0.,0.),
             (31.60,8.53,0.,0.),(34.11,9.69,0.,0.),(38.88,10.71,0.,0.),
             (47.89,11.27,.09,0.),(57.25,11.49,1.76,0.),(62.66,11.43,3.78,0.),
             (64.36,10.83,5.09,0.),(65.23,9.81,5.38,0.),(65.59,8.77,5.26,0.),
             (65.40,6.41,5.11,0.),(64.91,4.52,4.54,0.),(64.08,2.45,3.72,0.),
             (62.75,1.06,2.67,0.),(61.77,.36,1.83,0.),(60.64,.14,1.52,0.),
             (49.46,.14,.12,0.),(46.47,.14,0.,.14),(45.52,.30,0.,.54),
             (44.82,.73,0.,1.16),(44.06,1.43,0.,1.71),(43.32,2.48,0.,1.53),
             (42.82,3.40,0.,1.22),(42.42,3.86,0.,1.03),(41.89,4.04,0.,.964),
             (40.31,4.04,0.,.964),(38.88,4.04,0.,.964),(37.26,4.05,0.,.881),
             (34.20,4.09,0.,.293),(30.77,4.17,0.,0.),(27.48,4.16,0.,0.),
             (23.55,3.97,0.,0.),(19.12,3.18,0.,0.),(18.52,3.11,0.,0.),(18.18,3.20,0.,0.))
    m=Mesh()
    m.add([[(*rad(r+d*scallop(t),t),z+h*vent(t)) for t in
            (i*math.tau/N for i in range(N))] for r,z,d,h in profile],True)
    return m

def product(root,out):
    mug,oak=pbr(root,out)
    cone().put("Cone | continuous juniper glazed brew cone with fifteen integral S ribs and open throat",mug,
                lambda _,x,y,z,p,me:(.5+x*6.91+z*.438,.5+y*6.95+z*5.37))
    cradle().put("Cradle | removable solid ash cup landing with open centre and three underside relief channels",oak,
                 lambda _,x,y,z,p,me:(.5+x*7.05+z*.851,.5+y*7.05+z*8.15))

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
    print("H181 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K stoneware and ash surface maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Embedded mineral glaze and ash diffuse, roughness and normal")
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
    T={k:surface(part(sc,k)) for k in ROLES}
    q={k:v for k,(_,v) in T.items()}
    check(all(v["bodies"]==1 and v["euler"]==0 for v in q.values()),
          "Both the glazed cone and ash collar are single continuous genus-1 through parts")
    C,W=(T[k][0] for k in ROLES)
    U,D=(0.,0.,1.),(0.,0.,-1.)
    through=0;drain=[];ribd=[];paper=[];thick=[];seat=[];nest=[];cup=[];verts=[]
    for i in range(60):
        a=.023+i*math.tau/60
        x,y=rad(1.,a);d=(x,y,0.);n=(-x,-y,0.)
        for r in (.03,2.89,5.67,8.97,11.11):
            check(clear(C,(r*x,r*y,1.),U,80.5) and clear(W,(r*x,r*y,-1.),U,14.),
                  "Central throat is fully open from the paper tip through the removable cradle")
            through+=2
        drain.append(hit(C,0.,0.,3.71,d))
        for z in (21.5,30.6,44.26,58.33,73.55):
            r=hit(C,0.,0.,z,d)
            outside=66.-hit(C,66.*x,66.*y,z,n)
            check(outside-r>2.58,"Real minimum wall thickness, not a zero-volume surface")
            thick.append(outside-r)
        wood=hit(W,0.,0.,4.56,d)
        pod=20.-hit(C,20.*x,20.*y,4.56,n)
        check(.31<wood-pod<.44,"Ash throat registers and removes without clashing with the ceramic pilot")
        nest.append(wood-pod)
        for r in (20.05,22.81,24.16):
            top=6.395-hit(W,r*x,r*y,6.395,D)
            bottom=6.39+hit(C,r*x,r*y,6.39,U)
            gap=bottom-top
            check(.017<gap<.078,"Flat removable ceramic flange bears on the ash landing")
            seat.append(gap)
        for r in (39.4,40.73,41.75):
            h=1.5+hit(W,r*x,r*y,1.5,U)
            gap=h-(78.-LIFT)
            check(-.006<gap<.966,"Receiver mouth seats with no clash and purpose-made vent channels")
            cup.append(gap)
    for j in range(RIBS):
        for z in (26.35,39.28,54.85,63.8,67.33):
            on=twist(z)+j*math.tau/RIBS
            a=on+.5*math.tau/RIBS
            peak=hit(C,0.,0.,z,(*rad(1.,on),0.))
            valley=hit(C,0.,0.,z,(*rad(1.,a),0.))
            check(1.55<valley-peak<1.83,f"All fifteen spiral support ribs are measurable features: {valley-peak:.6f} mm at {z}")
            ribd.append(valley-peak)
            nominal=inner_r(z)-tip(z)-.135
            check(.109<peak-nominal<.365,f"Real paper witness fits under the rib crown: {peak-nominal:.6f} mm at {z}")
            for k in (0.,.16,.32,.49,.68,.84,1.):
                az=on+k*math.tau/RIBS
                channel=hit(C,0.,0.,z,(*rad(1.,az),0.))
                check(channel-nominal>.103,"All walls clear the inserted paper envelope")
                if .16<=k<=.84:paper.append(channel-nominal)
    for i in range(3):
        a=(i*math.tau+.81)/3.
        x,y=rad(1.,a)
        for r in (37.62,39.4,41.13,42.02):
            h=2.57+hit(W,r*x,r*y,2.57,U)-(78.-LIFT)
            check(h>.80,f"Each over-rim air groove geometrically crosses the mug lip: {h:.6f} mm at r={r}")
            verts.append(h)
    return dict(parts=q, axial_no_hit_paths=through, actual_open_bore_diameter_mm=round(2*min(drain),5),
                actual_min_wall_mm=round(min(thick),5),spiral_ribs_count=RIBS,
                rib_depth_mm=[round(min(ribd),5),round(max(ribd),5)],
                valley_paper_airspace_mm=[round(min(paper),5),round(max(paper),5)],
                ash_registration_clearance_mm=[round(min(nest),5),round(max(nest),5)],
                removable_ceramic_seat_clearance_mm=[round(min(seat),5),round(max(seat),5)],
                mouth_vent_channel_count=3,min_air_clearance_over_mug_lip_mm=round(min(verts),5),
                receiver_contact_plane_mm=78.-LIFT)

def radial_prop(profile,mat,name,wave=None,n=240):
    m,Q=circle(profile,wave,n)
    m.add(Q)
    return m.put(name,mat)

def carafe(stone,coffee):
    def thrown(P,mat,name):
        return radial_prop([(r,z) for z,r in P],mat,name)
    thrown(((.14,0.),(.14,25.24),(.18,28.67),(.60,30.22),(1.55,31.12),(2.95,31.63),
             (5.9,31.91),(8.4,34.19),(13.2,38.1),(18.77,40.97),(26.21,43.41),
             (36.37,44.37),(47.18,43.99),(57.12,42.26),(66.31,41.68),(74.4,41.87),
             (76.5,42.20),(77.75,42.12),(78.,41.86),(78.,39.52),(77.82,39.31),
             (77.22,39.20),(71.33,38.72),(63.91,38.46),(55.33,39.13),(47.11,40.69),
             (36.24,41.),(23.21,38.5),(15.41,35.13),(9.11,29.52),(8.70,25.42),(8.70,0.)),
             stone,"TMP hazelnut-glazed receiving cup")
    thrown(((19.25,0.),(19.25,24.57),(19.60,38.27),(23.30,38.56),
             (31.31,40.22),(33.07,40.07),(33.30,38.56),(33.52,30.63),(33.52,0.)),
             coffee,"TMP deep brewed coffee in receiving cup")
    # Organic formed crescent grip, swept ellipse. The ends purposely meet
    # the separate temporary cup wall descriptively; the prop is not exported.
    m=Mesh()
    # A conventional independent C-shaped loop behind the cup.
    R=[]
    c,s=math.cos(.74),math.sin(.74)
    for j in range(93):
        a=-1.61+3.23*j/92.
        r=41.5+21.9*math.cos(a);z=42.1+17.1*math.sin(a)
        dx,dz=-21.9*math.sin(a),17.1*math.cos(a)
        L=math.hypot(dx,dz);nx,nz=dz/L,-dx/L
        R.append([(c*(r+nx*3.42*math.cos(t))-s*3.31*math.sin(t),
                   s*(r+nx*3.42*math.cos(t))+c*3.31*math.sin(t),z+nz*3.42*math.cos(t))
                   for t in (j*math.tau/24 for j in range(24))])
    m.add(R);m.put("TMP hazelnut-glazed handle",stone)

def paper_shape(mat):
    def filt(z):
        if z<6.63:return 10.72*(max(.02,(z-1.37))/5.26)**.84
        return min(inner_r(z)-tip(z)-.143,10.72+.628*(z-6.63))
    Q=[(0.,1.36),(.38,1.39),(.72,1.48),(1.17,1.66),(2.08,2.03),(3.24,2.45),(5.83,3.93),(8.56,5.25)]
    Q+= [(filt(z),z) for z in (6.63+1.16*j for j in range(59))]
    Q +=[(filt(74.27),74.27),(filt(74.32)-.15,74.32)]
    Q +=[(max(.285,r-.24),z+.022) for r,z in Q[-3:0:-1]]
    Q +=[(0.,1.61)]
    def shaped(r,z,a):
        end=ease((z-67.)/7.)
        wiggle=.21*math.cos(2*a)+.53*math.cos(a-1.1)+.38*math.cos(5.*a+.73)
        return (*rad(r,a),LIFT+z+end*wiggle*.162)
    return radial_prop(Q,mat,"TMP removable demonstration paper filter",shaped)

def use_stage():
    mug=plain("TMP roasted hazelnut cup",(.178,.085,.057),.43)
    coffee=plain("TMP seeded deep brown beverage",(.060,.023,.012),.219)
    parchment=plain("TMP warm untreated paper filter",(.57,.456,.290),.71)
    grounds=plain("TMP coarse dark wet grounds",(.085,.037,.016),.441)
    for m,n,s in ((mug,139.,.188),(parchment,188.,.562),(grounds,94.,.721)):
        t=m.node_tree
        q=t.nodes.new("ShaderNodeTexNoise");q.inputs["Scale"].default_value=n
        b=t.nodes.new("ShaderNodeBump");b.inputs["Strength"].default_value=s
        b.inputs["Distance"].default_value=.00039
        t.links.new(q.outputs["Fac"],b.inputs["Height"])
        t.links.new(b.outputs["Normal"],t.nodes["Principled BSDF"].inputs["Normal"])
    carafe(mug,coffee);paper_shape(parchment)
    def wet(r,z,a):
        delta=(.68*math.cos(4.*a+.77)+.43*math.sin(13.*a+.21)+.23*math.cos(27.*a))*ease(r/24.)
        return (*rad(r,a),z+LIFT+delta)
    radial_prop(((0.,17.),(13.4,20.),(19.09,26.07),(23.82,33.81),(26.39,39.1),(26.51,42.02),
                 (25.86,42.61),(24.69,42.31),(20.89,41.09),(13.33,40.60),(5.03,40.57),(0.,40.36)),
                grounds,"TMP coffee bed in conical paper",wet)

SHOTS={
    "hero":((.000,.000,.039),(.153,-.220,.185),.200),
    "detail":((.000,.001,.051),(.051,-.117,.265),.151),
    "use":((.004,.000,.079),(.183,-.247,.205),.272),
    "seat":((.003,.001,.055),(.155,-.247,.133),.239),
}

def stage_pose(sc,view):
    if view=="seat":
        o=part(sc,"Cone")
        o.matrix_world=Matrix.Translation((0.,0.,.031))@o.matrix_world
    elif view=="use":
        for k in ROLES:
            o=part(sc,k)
            o.matrix_world=Matrix.Translation((0.,0.,.001*LIFT))@o.matrix_world
        use_stage()

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h181-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H181 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.099,.069,.055),.835))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.181,-.189,.208),23.9,.144,.141,(1,.940,.859)),
        ((.174,.143,.224),19.8,.138,.127,(.908,.949,1)),
        ((.092,-.185,.136),4.6,.102,.104,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.003,-.007,.055))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.19
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h181-render-",dir=out) as tmpdir:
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
    print("H181 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use","seat"),nargs="?",default="hero")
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


# END H181 RECIPE
