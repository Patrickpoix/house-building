"""H192 | 'Cinder & Moss': two-tin Boston-style drink shaker.
Two independently open drawn tins, with genuine rolled mouths, thicker
weighting bases, satin steel inside, and an actual dry-fit register.
Original cinder and soft moss exterior finishes. The witness ice and
soft drink are temporary only. No measured sealing, shaking, thermal
or food safety performance, and no third cap or strainer.
https://cocktailkingdom.com/products/set-of-koriko-weighted-shaking-tins-stainless-steel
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

ASSET="H192"
ROLES=("Main","CapTin")
MATS=("H192 forged moss outer sleeve","H192 copper cinder outer sleeve","H192 brushed bright stainless interiors")
N=288
JOIN=249.77
LIFT=34.84
SIDE=(.106,.010,0.)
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
    t=math.tau
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=u[None,:],u[:,None]
    ag=.52*np.sin(t*(4.81*x-5.37*y))+.26*np.cos(t*(9.82*x+8.51*y))
    grit=.46*np.sin(t*(171.9*x+281.24*y))+.33*np.cos(t*(406.91*x-157.26*y))
    hair=.52*np.cos(t*(192.41*y+11.73*x+.19*ag))+.35*np.sin(t*(415.43*y-13.16*x))
    freck=np.clip(.53*np.cos(t*(138.9*x-159.71*y))+.59*np.sin(t*(319.43*x+221.47*y))-.857,0.,1.)
    def satin(i,rgb,rough,w,contrast,metal):
        mat=material(out,MATS[i],np.array(rgb,dtype=np.float32)*(1+contrast[...,None]),rough,w,70.)
        sh=mat.node_tree.nodes["Principled BSDF"]
        sh.inputs["Metallic"].default_value=metal
        sh.inputs["Coat Weight"].default_value=.155
        sh.inputs["Coat Roughness"].default_value=.377
        return mat
    moss=satin(0,(.079,.157,.112),.389+.066*grit+.042*ag,.0071*(.49*grit+.26*hair),
                        .127*ag+.072*grit-.221*freck,.437)
    cinder=satin(1,(.326,.148,.080),.398+.055*grit+.037*ag,.0077*(.51*grit+.30*hair),
                          .126*ag+.053*hair+.08*grit-.122*freck,.589)
    steel=satin(2,(.508,.516,.502),.325+.057*hair+.035*ag,.0071*(.626*hair+.216*grit),
                        .056*hair+.036*grit+.036*ag,.987)
    return moss,cinder,steel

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

def rise(z,t,large):
    w=ease((z-14.)/34.)*ease(((123. if large else 95.)-z)/33.)
    a=.57*math.cos(3*t+.74)+.14*math.cos(6*t-.18)
    return a*w

def tin(P,I,large):
    m=Mesh()
    angles=[i*math.tau/N for i in range(N)]
    def row(r,z):
        if not r:return [(0.,0.,z)]
        return [(*rad(r+rise(z,t,large),t),z) for t in angles]
    m.add([row(r,z) for r,z in P+I])
    return m,len(P)*N

def large_tin():
    return tin(((0.,.19),(10.22,.19),(20.42,.19),(26.72,.19),(30.79,.19),
       (32.04,.19),(33.17,.30),(34.19,.69),(35.01,1.43),(35.47,2.58),
       (35.66,4.12),(35.74,5.96),(35.69,7.72),(35.52,8.74),(35.49,9.53),
       (35.62,10.52),(35.73,12.11),(35.89,14.91),(36.41,22.34),(37.01,31.13),
       (37.81,41.23),(38.45,49.09),(39.24,59.77),(40.07,70.12),(40.87,80.92),
       (41.83,92.46),(42.66,103.66),(43.69,115.57),(44.64,126.16),(45.39,134.61),
       (45.94,140.86),(46.31,145.04),(46.50,147.27),(46.65,148.15),(46.87,148.62),
       (47.06,149.12),(47.04,149.58),(46.83,149.96),(46.46,150.22),(45.99,150.25)),
       ((45.60,150.17),(45.31,149.91),(45.18,149.53),(45.13,149.04),(45.02,148.21),
       (44.97,146.96),(44.85,145.23),(44.71,143.56),(44.57,141.97),(44.34,139.28),
       (44.04,135.73),(43.81,133.08),(43.29,127.13),(42.38,116.71),(41.42,104.73),
       (40.53,93.15),(39.65,81.92),(38.81,71.18),(38.00,60.01),(37.17,49.78),
       (36.57,41.48),(35.79,31.41),(35.18,23.40),(34.74,17.06),(34.25,11.54),
       (33.85,9.02),(33.38,7.36),(32.71,6.13),(31.80,5.27),(30.47,4.76),(28.99,4.55),
       (23.88,4.45),(14.41,4.45),(0.,4.45)),True)

def short_tin():
    return tin(((0.,.18),(10.17,.18),(19.87,.18),(25.20,.18),(27.34,.18),(28.82,.21),(29.96,.42),
       (30.72,.94),(31.28,1.63),(31.71,2.57),(31.87,3.93),(31.97,5.63),
       (31.90,7.10),(31.75,8.04),(31.68,8.42),(31.75,9.51),(31.95,11.13),
       (32.42,15.50),(33.13,21.86),(33.99,29.66),(34.91,37.53),(35.77,45.56),
       (36.59,53.10),(37.56,61.66),(38.45,69.93),(39.51,79.13),(40.48,87.79),
       (41.27,95.16),(42.11,102.62),(42.74,108.48),(43.17,112.11),(43.483,114.20),
       (43.70,115.01),(43.782,115.55),(43.672,116.07),(43.37,116.40),(42.87,116.53),(42.46,116.51)),
       ((42.13,116.26),(41.98,115.88),(41.96,115.41),(41.89,114.67),(41.79,113.32),
       (41.58,111.23),(41.25,107.95),(40.73,103.39),(40.01,96.67),(39.21,89.32),
       (38.30,81.07),(37.32,72.12),(36.38,63.89),(35.52,55.77),(34.61,47.58),
       (33.76,39.83),(32.88,31.82),(31.98,24.02),(31.38,18.18),(30.84,13.24),
       (30.36,9.51),(29.88,7.51),(29.25,6.16),(28.16,5.20),(26.73,4.68),
       (24.71,4.52),(18.19,4.47),(11.21,4.47),(0.,4.47)),False)

def nesting():
    return Matrix.Translation((0.,0.,JOIN*.001))@Matrix.Rotation(math.pi,4,"X")

def product(root,out):
    moss,cinder,steel=pbr(root,out)
    m,d=large_tin()
    m.put("Main | large drawn weighted open tin with rolled lip",moss,
          lambda _,x,y,z,p,q:(.50+x*7.21+z*.416,.5+y*7.18+z*4.38),interior=(steel,d))
    m,d=short_tin()
    o=m.put("CapTin | independent short drawn weighted open tin with rolled seal insert",cinder,
            lambda _,x,y,z,p,q:(.49+x*8.14+z*.343,.50+y*8.14+z*4.92),interior=(steel,d))
    o.matrix_world=nesting()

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
    print("H189 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==9 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K rose bronze and wool maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS]
        check(len(tex)==3 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual embedded bronze metal and wool PBR diffuse, roughness and normal")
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
    L,S=surface(part(sc,"Main"));C,T=surface(part(sc,"CapTin"))
    check(S["bodies"]==T["bodies"]==1 and S["euler"]==T["euler"]==2,
          "Two independently open, heavy-footed, closed-surface drawn containers, no third built-in strainer")
    U,D=(0.,0.,1.),(0.,0.,-1.)
    seated=[];overlap=[];strip=[];b1=[];b2=[];lips=[]
    for j in range(54):
        a=.024+j*math.tau/54;c,s=rad(1.,a)
        v=(c,s,0.);rv=(-c,-s,0.)
        for z in (134.29,134.67,135.11,136.32,138.25,141.67,146.11,148.73):
            main=hit(L,0.,0.,z,v)
            small=51.-hit(C,51.*c,51.*s,z,rv)
            d=main-small
            check(.118<d<4.40,f"Actual rolled taper fit at z{z}: {d:.6f}")
            overlap.append(d)
            if z in (134.29,134.67,135.11):seated.append(d)
        for r in (.038,11.9,21.17,28.09):
            check(clear(L,(r*c,r*s,16.8),U,139.) and clear(C,(r*c,r*s,225.11),D,93.),
                  "Full-size open tins, not sealed lofts or cosmetic recesses")
            strip.append(r)
        for r in (3.74,11.02,19.33):
            hi=9.-hit(L,r*c,r*s,9.,D)
            lo=-1.+hit(L,r*c,r*s,-1.,U)
            hi2=254.-hit(C,r*c,r*s,254.,D)
            lo2=242.+hit(C,r*c,r*s,242.,U)
            check(4.20<hi-lo<4.31 and 4.25<hi2-lo2<4.30,"Real solid heavy landing bases")
            b1.append(hi-lo);b2.append(hi2-lo2)
        for low,high in ((153.,149.56),(131.,134.17)):
            k=L if low>140. else C
            # Rounded double-sided lip is a real thick edge; use a radial
            # first/last span around each intersecting section.
            n=hit(k,0.,0.,high,v)
            e=50.1-hit(k,50.1*c,50.1*s,high,rv)
            check(1.08<e-n<2.48,"Actual rolled mouth edge with enclosed material")
            lips.append(e-n)
    bind=S["hi_mm"][2]-T["lo_mm"][2]
    check(16.52<bind<17.14,"Short tin nests with measured axial overlap")
    check(T["lo_mm"][2]+LIFT-S["hi_mm"][2]>17.4,"True independent removal range")
    VA=[]
    for tin,a,b in ((L,4.47,142.4),(C,139.1,245.29)):
        y=0.
        for j in range(32):
            z=a+(b-a)*(j+.5)/32
            r=[hit(tin,0.,0.,z,(*rad(1.,i*math.tau/24+.027),0.)) for i in range(24)]
            y+=math.pi*sum(u*v for u,v in zip(r,r[1:]+r[:1]))/len(r)*(b-a)/32./1000.
        VA.append(round(y,5))
    check(635.<VA[0]<851. and 365.<VA[1]<556.,"Two different usable volumetric tin sizes, one category")
    return dict(parts={"Main":S,"CapTin":T},main_small_nominal_geometry_ml=VA,
                actual_registered_engagement_mm=round(bind,6),dry_taper_min_clearance_mm=round(min(seated),5),
                actual_rolled_cup_edge_mm=[round(min(lips),5),round(max(lips),5)],
                upper_release_clearance_mm=round(T["lo_mm"][2]+LIFT-S["hi_mm"][2],5),
                open_mouth_clearance_paired_rays=2*len(strip),main_and_secondary_weighted_floor_thickness_mm=[round(min(b1),5),round(min(b2),5)])

def liquid(mat):
    n=204;m=Mesh();R=[]
    for r,z in ((0.,8.04),(23.19,8.04),(29.81,8.19),(32.74,11.96),(34.49,25.87),(36.14,47.93),
                (37.18,65.82),(37.36,68.41),(37.33,69.73),(36.94,70.51),(36.51,70.77),
                (33.14,70.74),(24.71,70.62),(16.62,70.51),(0.,70.40)):
        if not r:R.append([(0.,0.,z)]);continue
        R.append([(*rad(r,t),z+.12*math.sin(7*t+.62)*ease(r/29.)) for t in
                  (j*math.tau/n for j in range(n))])
    m.add(R);m.put("TMP faintly rose citrus soda",mat)

def ice(mat):
    m=Mesh()
    places=((13.51,-4.28,68.21,11.36,11.99,10.82,.31),(-11.48,13.55,64.06,10.81,10.67,11.18,.48),
            (10.28,13.84,89.41,10.62,10.03,11.47,.65),(-12.71,-8.46,93.72,11.89,11.19,11.41,-.32),
            (4.13,-12.18,109.56,10.40,10.38,11.03,.185))
    def power(a,g):
        return math.copysign(abs(a)**g,a)
    for j,(X,Y,Z,A,B,C,phi) in enumerate(places):
        p,q=math.cos(phi),math.sin(phi)
        K=[[(X,Y,Z-C)]]
        for l in range(1,24):
            u=l*math.pi/24;p0=power(math.sin(u),.430)
            row=[]
            for t in (i*math.tau/44 for i in range(44)):
                xx=A*p0*power(math.cos(t),.444);yy=B*p0*power(math.sin(t),.444)
                zz=Z-C*power(math.cos(u),.462)+.18*math.sin(t*5.2+j)*math.sin(u)
                row.append((X+p*xx-q*yy,Y+q*xx+p*yy,zz))
            K.append(row)
        K.append([(X,Y,Z+C)])
        m.add(K)
    m.put("TMP five actual rounded ice pieces",mat)

def use_stage():
    s=plain("TMP pale rhubarb soda",(.603,.201,.132),.296)
    sh=s.node_tree.nodes["Principled BSDF"];sh.inputs["Transmission Weight"].default_value=.339
    c=plain("TMP faint blue ice edges",(.751,.863,.913),.163)
    sh=c.node_tree.nodes["Principled BSDF"]
    sh.inputs["Transmission Weight"].default_value=.598;sh.inputs["IOR"].default_value=1.31
    liquid(s);ice(c)

SHOTS={
    "hero":((.001,.000,.128),(.131,-.207,.131),.372),
    "detail":((.023,-.004,.141),(.095,-.106,.095),.138),
    "use":((.049,.004,.080),(.140,-.202,.169),.298),
    "apart":((.000,.000,.147),(.117,-.213,.134),.432),
}

def stage_pose(sc,view):
    if view=="use":
        o=part(sc,"CapTin")
        o.matrix_world=Matrix.Translation(SIDE)@Matrix.Rotation(-.109,4,"Z")
        use_stage()
    elif view=="apart":
        o=part(sc,"CapTin")
        o.matrix_world=Matrix.Translation((0.,0.,.001*LIFT))@o.matrix_world

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h192-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H192 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.093,.071,.052),.840))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    extra=0.
    for loc,power,sx,sy,tint in (
        ((-.197,-.167,.282),29.1,.169,.242,(1,.940,.859)),
        ((.205,.173,.301),31.25,.212,.274,(.908,.949,1)),
        ((.127,-.176,.129),6.11,.144,.192,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=(loc[0],loc[1],loc[2]+extra))
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.038,-.007,.075) if view=="use" else (.001,-.004,.124))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.18
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h192-render-",dir=out) as tmpdir:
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
    print("H192 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use","apart"),nargs="?",default="hero")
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


# END H192 RECIPE
