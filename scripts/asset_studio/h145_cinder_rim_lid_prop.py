"""H145 - "Cinder Vent": original pot-rim lid prop, not a pan cover.
One red-clay silicone body with a curved through-going clip channel, sprung
look feet, a side thumb grip and a broad upper saddle. Temporary vessel and
tilted lid only in the in-use picture. No real fluid/thermal performance claim.
Official references for the basic rim-clip lid-venting function:
https://tovolo.com/products/lid-lifters
https://www.norpro.com/wp-content/uploads/2023/08/2023-Norpro50thYrCatalogDigitalw1.pdf#page=149
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail|use.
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

ASSET="H145"
ROLES=("Clip",)
MATS=("H145 fired terracotta silicone",)
R0=88.6
GAP_Z=16.14
TOP_Z=25.59
PROFILE=(
    (-8.08,.05),(-5.96,.05),(-4.86,.34),(-3.79,1.36),(-2.96,2.96),(-2.70,5.04),
    (-2.65,7.40),(-2.63,10.52),(-2.59,13.25),(-2.61,14.63),(-2.43,15.47),
    (-1.87,16.02),(-1.24,16.14),(1.23,16.14),(1.87,16.02),(2.39,15.42),
    (2.62,14.55),(2.68,13.11),(2.77,10.20),(2.94,7.32),(3.41,4.19),(4.09,2.47),
    (5.53,1.29),(7.11,1.17),(8.66,1.71),(9.75,3.04),(10.02,4.78),
    (11.27,5.64),(14.17,5.57),(17.30,5.95),(19.94,6.79),(22.03,8.17),
    (22.95,9.85),(22.73,11.22),(21.69,12.80),(19.38,13.63),(16.36,13.44),
    (13.94,12.60),(11.90,11.53),(10.89,11.79),(10.51,13.37),(10.27,16.69),
    (9.97,19.23),(9.44,21.49),(8.35,23.25),(6.98,24.61),(5.54,25.51),(3.97,25.69),
    (1.97,25.62),(-.42,25.56),(-2.87,25.54),(-4.77,25.36),(-6.53,25.01),
    (-7.89,24.07),(-8.78,22.93),(-9.47,21.34),(-9.81,19.42),(-9.80,16.34),
    (-9.78,11.84),(-9.64,8.06),(-9.48,4.78),(-9.22,2.42),(-8.72,.79),
)
YSECTIONS=((-14.91,.826),(-14.79,.875),(-14.48,.919),(-14.04,.957),(-13.48,.988),(-12.84,1.),
           (-11.5,1.),(-10.,1.),(-8.5,1.),(-7.,1.),(-5.5,1.),(-4.,1.),(-2.5,1.),(-1.,1.),
           (.4,1.),(1.9,1.),(3.4,1.),(4.9,1.),(6.4,1.),(7.9,1.),(9.4,1.),(10.9,1.),(12.36,1.),
           (12.91,1.),(13.62,.985),(14.13,.954),(14.53,.915),(14.85,.871),(14.96,.826))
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
    c=.56*np.sin(t*(4.3*x+2.06*y))+.28*np.cos(t*(5*x-6*y))
    f=.55*np.sin(t*(211*x+153*y))+.29*np.cos(t*(331*x-277*y))+.13*np.sin(t*(523*x+357*y))
    pores=(.5+.5*np.sin(t*(189*x+233*y+.37*c)))**13
    a=material(out,MATS[0],np.array((.404,.111,.052),dtype=np.float32)*
               (1+(.06*c+.075*f-.098*pores)[...,None]),.513+.047*c+.045*pores,
               .010*(.42*f-.29*pores),44.)
    a.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.11
    return a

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
        uv=me.uv_layers.new(name="Terracotta clip UV shell")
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

def polygon_area(I):
    return .5*sum(x*b-y*a for (x,y),(a,b) in zip(I,I[1:]+I[:1]))

def cap_faces(P):
    order=list(range(len(P)))
    if polygon_area(P)<0:
        order.reverse()
    result=[]
    while len(order)>3:
        for i,b in enumerate(order):
            a,c=order[i-1],order[(i+1)%len(order)]
            if cross(P[a],P[b],P[c])<=1e-8:
                continue
            if any(min(cross(P[l],P[m],P[j]) for l,m in ((a,b),(b,c),(c,a)))>=-1e-8
                   for j in order if j not in (a,b,c)):
                continue
            result.append((a,b,c))
            order.remove(b)
            break
        else:
            raise RuntimeError("Mould cross-section is not a simple polygon")
    result.append(tuple(order))
    return result

def profile():
    P=[]
    n=len(PROFILE)
    for i,b in enumerate(PROFILE):
        a,c=PROFILE[i-1],PROFILE[(i+1)%n]
        if abs(cross(a,b,c))<.002:
            P.append(b)
            continue
        # Quadratic fillets retain broad genuine planar bearing lands.
        d=min(.29,.37*math.dist(a,b),.37*math.dist(b,c))
        u=d/math.dist(a,b);v=d/math.dist(b,c)
        s=tuple(k+u*(m-k) for k,m in zip(b,a))
        e=tuple(k+v*(m-k) for k,m in zip(b,c))
        for j in range(5):
            t=j/4
            P.append(tuple((1.-t)**2*x+2.*(1.-t)*t*y+t*t*z for x,y,z in zip(s,b,e)))
    return P

def curve(y):
    return math.sqrt(R0**2-y*y)-R0

def cross_section(y,scale,P):
    sh=curve(y)
    grooves=sum(math.exp(-((y-c)/1.05)**2) for c in (-6.6,0.,6.5))
    ledge=.26*sum(math.exp(-((y-c)/.84)**2) for c in (-7.83,7.51))
    result=[]
    for x,z in P:
        h=math.exp(-((x-20.63)/3.97)**2-((z-11.29)/3.03)**2)
        position=2.33+(x-2.33)*scale+sh-.443*h*grooves
        height=13.81+(z-13.81)*scale+ledge*math.exp(-((x-1.2)/6.1)**2-((z-25.5)/1.60)**2)
        result.append((position,y,height))
    return result

def clip(m):
    H=Mesh()
    P=profile()
    A=[cross_section(y,s,P) for y,s in YSECTIONS]
    V=[H.loop(a) for a in A]
    sign=polygon_area(P)>0.
    for a,b in zip(V,V[1:]):
        H.join(a[::-1],b[::-1]) if sign else H.join(a,b)
    for end,k in ((0,V[0]),(-1,V[-1])):
        # XZ-positive cap projects toward negative Y.
        S=[(x,z) for x,_,z in A[end]]
        for f in cap_faces(S):
            H.flat.add(len(H.f))
            H.f.append(tuple(k[i] for i in (f if end==0 else reversed(f))))
    def uv(ix,x,y,z,p,mesh):
        k,j=divmod(ix,len(P))
        if p.index in H.flat:
            return .19+(x+.015)*12.1,.48+(z-.0127)*19.0
        if j==0 and any(mesh.loops[l].vertex_index%len(P)==len(P)-1 for l in p.loop_indices):
            j=len(P)
        return .23+y*21.7,j/len(P)
    return H.put("Clip | continuous curved rim channel, external thumb tongue, and upper lid saddle",m,uv)

def product(root,out):
    clip(pbr(root,out))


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
    print("H145 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==3 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Three packed silicone 2K maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS]
        check(len(tex)==1 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked silicone PBR")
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






def lid_columns(tree):
    # Near rim edge exact lifted pose; opposite rim sits at the nominal
    # 16.14 mm while the three radial lanes at the clip meet its real saddle.
    R=88.52
    lanes=(87.56,88.09,R)
    s=.054
    for _ in range(8):
        c=math.sqrt(1.-s*s)
        contact=[]
        for r in lanes:
            for j in range(-50,51):
                y=j*.24
                q=math.sqrt(r*r-y*y)
                x=c*q-R0
                support=41.-hit(tree,x,y,41.,(0,0,-1))
                contact.append((q,support))
        s=max((z-GAP_Z)/(R+q) for q,z in contact)
    clearance=[GAP_Z+s*(R+q)-z for q,z in contact]
    check(-.00005<min(clearance)<.00005 and max(clearance)<.40 and .049<s<.060,
          f"Lid is held by saddle rather than floating or penetrating {min(clearance),max(clearance),s}")
    return dict(angle_rad=-math.asin(s),axis_height_mm=GAP_Z+s*R,
                vent_mm=2*s*R, near_clearance_mm=[round(min(clearance),5),round(max(clearance),5)])

def fit(sc):
    H,V=surface(part(sc,"Clip"))
    lo=V["lo_mm"];hi=V["hi_mm"]
    dims=[h-l for l,h in zip(lo,hi)]
    check(33.3<dims[0]<34.17 and 29.85<dims[1]<29.89 and 25.75<dims[2]<25.94 and .041<lo[2]<.052 and
          V["bodies"]==1 and V["euler"]==2,
          f"One topologically continuous over-rim molded clip {dims,lo,hi}")
    gauge=[]
    roof=[]
    opening=0
    for y in (-12.0,-10.75,-9.3,-7.41,-4.98,-2.67,.21,2.15,4.18,6.68,8.92,10.31,12.0):
        x=curve(y)
        for z,w in ((1.30,1.92),(4.41,1.83),(8.85,1.83),(12.76,1.86),(14.25,1.96),(15.48,1.64)):
            a=hit(H,x,y,z,(-1,0,0))
            b=hit(H,x,y,z,(1,0,0))
            gauge.append(a+b)
            check(min(a,b)>w,f"Actual curved pot profile will not fit at {x,y,z,a,b}")
            opening+=2
        for p in (-.73,-.44,0.,.43,.73):
            roof.append(-1.+hit(H,x+p,y,-1.,(0,0,1)))
    check(4.55<min(gauge)<4.81 and 9.23<max(gauge)<9.78 and max(abs(z-GAP_Z) for z in roof)<.023,
          f"Over-rim entry, backed flat shelf and 65 true ceiling contact points {min(gauge),max(gauge),roof}")
    poses=lid_columns(H)
    thumb=[]
    for y in (-7.1,-3.36,0.,4.41,7.84):
        ztop=43.-hit(H,17.98+curve(y),y,43.,(0,0,-1))
        zlow=-1.+hit(H,17.98+curve(y),y,-1.,(0,0,1))
        thumb.append(ztop-zlow)
    check(6.57<min(thumb) and max(thumb)<8.2 and 9.1<poses["vent_mm"]<10.1,
          f"True outside grasp tongue and real presented lid vent {thumb,poses}")
    return dict(dimensions_mm=[round(d,4) for d in dims],mesh_parts={"Clip":V},
                proof=dict(rim_channel_inner_width_mm=[round(min(gauge),4),round(max(gauge),4)],
                           sampled_lip_fit_rays=opening,
                           top_rim_roof_contact_height_mm=GAP_Z,roof_sample_count=len(roof),
                           outside_thumb_pad_thickness_mm=[round(min(thumb),4),round(max(thumb),4)],
                           matched_lid_pose=poses),
                limitations="Geometric fit on the representative rim only. No fluid overflow, steam hazard, thermal, universal fit or mechanical performance claim.")


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h145-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H145 QA",json.dumps(q),flush=True)
    return sc,q








def revolve(M,profile,n=192):
    M.add([[(0.,0.,z)] if r==0. else [(r*math.cos(k*math.tau/n),r*math.sin(k*math.tau/n),z)
             for k in range(n)] for r,z in profile])

def temporary_vessel(pose):
    jade=plain("Set old tea-green enameled saucepan | temporary",(.072,.145,.135),.44)
    jade.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.20
    cream=plain("Set buttery enamel lid | temporary",(.474,.360,.212),.445)
    cream.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.14
    forest=plain("Set browned beech lid pull | temporary",(.207,.098,.043),.53)
    gray=plain("Set glazed inner dark floor | temporary",(.065,.081,.075),.45)
    shape=((0.,-59.98),(58.,-59.98),(69.79,-59.88),(75.48,-59.19),(79.45,-57.43),(83.21,-54.14),
           (85.45,-49.70),(86.78,-44.71),(87.5,-34.23),(88.7,-19.1),(89.14,-1.60),(89.65,10.37),
           (89.94,12.69),(90.07,13.52),(90.42,14.21),(90.49,14.75),(90.32,15.30),(89.91,15.86),
           (89.42,16.14),(87.79,16.14),(87.29,15.88),(86.88,15.30),(86.72,14.73),(86.81,14.18),
           (87.29,13.42),(87.42,11.98),(87.33,8.42),(86.65,-14.66),(85.63,-33.41),(84.01,-45.36),
           (80.43,-51.62),(72.07,-54.15),(60.06,-55.47),(22.91,-55.47),(0.,-55.47))
    # Form the representative rounded bead slightly slimmer than the full
    # upper channel. Leave the real lower pan body dimensions unchanged.
    shape=[(R0+(r-R0)*(1-.092*min(1.,max(0.,(z-10.4)/3.0))) if r else r,z) for r,z in shape]
    M=Mesh()
    revolve(M,shape)
    pot=M.put("Set enameled pot with true rolled rim | temporary",jade)
    pot.location=(-.001*R0,0.,.060)
    pot.data.materials.append(gray)
    for p in pot.data.polygons:
        if min(p.vertices)>1+192*19:
            p.material_index=1
    shell=((0.,12.70),(22.,12.56),(43.,11.77),(59.,9.37),(73.33,6.86),(81.06,4.31),
           (85.49,2.22),(87.11,.58),(87.56,0.),(88.52,0.),(89.10,.45),(89.36,1.20),
           (89.21,2.23),(88.64,2.94),(86.54,4.02),(82.99,5.63),(76.17,8.38),(66.78,11.30),
           (54.41,13.69),(39.03,15.28),(25.79,15.69),(9.88,15.75),(0.,15.74))
    L=Mesh()
    revolve(L,shell,720)
    lid=L.put("Set tilted enameled lid | temporary",cream)
    K=Mesh()
    revolve(K,((0.,15.32),(5.39,15.33),(7.63,15.72),(8.28,17.01),(8.35,18.59),
               (8.65,21.09),(10.17,22.06),(13.96,23.42),(16.75,25.04),(17.21,27.68),
               (16.93,29.26),(15.87,30.64),(13.87,31.36),(9.89,31.77),(5.17,31.81),(0.,31.80)),132)
    knob=K.put("Set rounded brown lid pull | temporary",forest)
    for o in (lid,knob):
        o.rotation_euler.y=pose["angle_rad"]
        o.location=(-.001*R0,0.,.060+.001*pose["axis_height_mm"])

def pose_clip(scene,view):
    clip_ob=part(scene,"Clip")
    if view=="hero":
        clip_ob.location.z=-.00005
    elif view=="detail":
        mat=Matrix.Rotation(math.radians(19.4),4,"X")
        z=min((mat@clip_ob.matrix_world@v.co).z for v in clip_ob.data.vertices)
        clip_ob.matrix_world=Matrix.Translation(Vector((0.,0.,-z)))@mat@clip_ob.matrix_world
    else:
        clip_ob.location.z=.060


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,q=audit(out,mode,record=False)
    pose_clip(scene,view)
    if view=="use":
        temporary_vessel(q["actual_fit"]["proof"]["matched_lid_pose"])

    table=-.00008
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary grey flax kitchen table",(.114,.105,.085),.86))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.092,-.114,.153),15,.177,.078,(1,.949,.902)),
        ((.104,.077,.131),12,.117,.066,(.902,.949,1)),
        ((.041,-.056,.059),2.9,.065,.045,(1,.953,.903))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0.,0.,.022))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.004,-.001,.013),(.052,-.079,.061),.068),
        "detail": ((.003,-.002,.016),(-.031,-.071,.041),.064),
        "use": ((-.022,-.002,.080),(.116,-.122,.090),.151),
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
        orient=orient @ Quaternion((0,0,1),math.radians(4.9))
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
    scene.view_settings.exposure=-1.16
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h145-render-",dir=out) as tmpdir:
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
    print("H145 PNG SAVED",dest,flush=True)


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







# END H145 RECIPE
