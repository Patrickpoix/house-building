"""H189 | 'Sable Shoulder': removable bottle-neck drip ring.
Original solid three-petal turned bronze collar carrying a removable
mulberry wool-like annulus. The exposed concave textile touch surface
encircles the outside of a nominal bottle neck; nothing enters the neck
or obstructs the mouth. Bottle and droplets are temporary geometric
witnesses, not exported. No absorption, sanitation, or universal fit claim.
https://koalaspain.com/en/producto/anillo-recogegotas-botellas-vino/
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

ASSET="H189"
N=288
ROLES=("Sleeve","Felt")
MATS=("H189 brushed rose bronze","H189 lofty mulberry wool")
LIFT=218.30
LINEUP=12.0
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
    x,y=u[None,:],u[:,None];t=math.tau
    nature=.56*np.sin(t*(3.863*x-6.18*y))+.27*np.cos(t*(14.18*x+9.33*y))
    spin=.58*np.cos(t*(137.18*y+13.6*x+.248*nature))+.31*np.sin(t*(454.12*y-12.19*x))
    grit=.42*np.sin(t*(182.31*x+329.7*y))+.27*np.cos(t*(499.93*x-239.15*y))
    fine=.43*np.sin(t*(259.97*x+121.91*y))+.37*np.cos(t*(157.17*x-249.63*y))
    speck=np.clip(.51*np.cos(t*(317.41*x+270.11*y))+.51*np.sin(t*(129.19*x-98.4*y))-.73,0.,1.)
    m=material(out,MATS[0],np.array((.397,.230,.142),dtype=np.float32)*
         (1+(.102*nature+.061*spin+.046*grit)[...,None]),.338+.063*spin+.038*nature,.0067*(.67*spin+.23*grit),72.)
    sh=m.node_tree.nodes["Principled BSDF"]
    sh.inputs["Metallic"].default_value=.897
    sh.inputs["Coat Weight"].default_value=.192
    sh.inputs["Coat Roughness"].default_value=.391
    f=material(out,MATS[1],np.array((.158,.052,.076),dtype=np.float32)*
         (1+(.207*fine+.134*grit+.128*nature+.195*speck)[...,None]),.717+.101*fine+.052*grit,
         .0239*(.54*fine+.39*grit+.13*nature+.32*speck),68.)
    sh=f.node_tree.nodes["Principled BSDF"]
    for socket,v in (("Sheen Weight",.381),("Sheen Roughness",.597)):
        q=sh.inputs.get(socket)
        if q is not None:q.default_value=v
    return m,f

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
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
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
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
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
def rad(r,t):
    return r*math.cos(t),r*math.sin(t)

def ease(a):
    a=min(1.,max(0.,a));return a*a*(3.-2.*a)

def lathe(P,n=N,g=None,start=0.):
    m=Mesh();T=[i*math.tau/n for i in range(n)]
    m.add([[(0.,0.,z+start)] if not r else
           [(*rad(r if g is None else g(r,z,a),a),z+start) for a in T] for r,z in P],bool(P[0][0]))
    return m

def sleeve():
    P=((15.94,.59),(16.12,.31),(16.50,.188),(17.39,.166),(19.77,.148),(22.31,.148),
       (23.48,.205),(24.43,.327),(25.13,.589),(25.63,1.032),(26.03,1.758),(26.16,2.534),
       (26.31,3.520),(26.42,4.884),(26.48,6.17),(26.45,7.36),(26.28,8.66),
       (26.06,9.46),(25.76,9.98),(25.34,10.26),(24.69,10.41),(23.82,10.43),
       (23.12,10.36),(22.56,10.16),(22.24,9.88),(22.06,9.47),(21.99,8.81),
       (21.99,7.46),(21.99,5.23),(21.99,4.46),(21.90,3.91),(21.66,3.56),(21.27,3.37),
       (20.77,3.304),(19.42,3.244),(18.42,3.199),(17.38,3.16),(16.63,3.106),
       (16.22,2.96),(16.02,2.71),(15.94,2.39),(15.89,1.71),(15.89,.972))
    def cut(r,z,t):
        a=(.50-.50*math.cos(3*t+.41))**3.4
        b=.18*math.cos(6*t+.72)+.09*math.cos(9*t+1.17)
        u=ease((r-22.04)/3.22)
        w=ease((z-.26)/3.74)*ease((10.78-z)/3.19)
        return r+u*(2.19*a+.27*b)*w
    return lathe(P,g=cut)

def felt():
    return lathe(((15.495,1.04),(15.73,1.00),(15.87,1.23),(15.84,2.61),
        (15.96,2.99),(16.35,3.26),(16.63,3.277),(17.35,3.322),(18.48,3.369),
        (19.58,3.418),(20.66,3.465),(21.27,3.55),(21.58,3.77),(21.69,4.08),
        (21.736,4.72),(21.747,5.96),(21.745,7.13),(21.714,8.81),(21.62,9.39),
        (21.43,9.76),(21.19,9.93),(20.85,9.93),(20.53,9.73),(20.05,9.49),
        (19.37,9.245),(18.63,9.118),(17.84,9.101),(17.13,9.218),(16.55,9.456),
        (16.10,9.729),(15.70,10.13),(15.44,10.319),(15.238,10.318),(15.124,10.16),
        (15.108,9.67),(15.134,8.98),(15.151,8.07),(15.184,7.05),(15.206,6.11),
        (15.244,5.19),(15.282,4.06),(15.326,2.73),(15.369,1.71)))

def product(root,out):
    m,f=pbr(root,out)
    sleeve().put("Sleeve | one open three-petal bronze collar with actual felt catch seat",m,
                 lambda _,x,y,z,p,me:(.50+x*15.81+z*1.33,.50+y*15.81+z*3.10))
    felt().put("Felt | independent lift-out mulberry wool collar with exposed concave channel",f,
               lambda _,x,y,z,p,me:(.49+x*19.18+z*.71,.50+y*18.98+z*1.70))

NECK=((209.81,19.83),(213.03,17.40),(215.13,16.43),(216.42,15.98),(217.72,15.46),
      (218.11,15.33),(219.48,15.21),(222.22,15.07),(227.10,14.85),(232.54,14.70),
      (240.33,14.67),(248.23,14.68),(257.96,14.70),(263.10,14.74),(266.23,14.84),
      (268.17,14.88),(270.87,14.88),(272.31,14.74),(273.95,14.35))

def interp(z,seq):
    for (a,x),(b,y) in zip(seq,seq[1:]):
        if z<=b:return x+(y-x)*(z-a)/(b-a)
    return seq[-1][1]

def bottle():
    return lathe(((0.,4.81),(15.32,4.33),(20.81,3.48),(24.61,2.43),(29.20,.59),(31.88,.18),
       (34.81,.18),(36.45,.54),(37.23,1.52),(37.82,4.09),(38.01,7.95),(38.15,12.19),
       (38.37,20.97),(38.56,37.82),(38.58,59.38),(38.57,83.17),(38.48,107.31),(38.39,132.18),
       (38.32,151.16),(38.16,166.23),(37.52,176.98),(36.29,183.19),(33.98,190.47),
       (30.41,197.55),(25.51,204.28),(22.31,207.51))+
       tuple((r,z) for z,r in NECK)+
       ((13.81,274.21),(13.27,274.13),(12.82,273.81),(12.56,273.11),(12.47,271.04),
        (12.51,266.51),(12.43,262.52),(12.41,257.01),(12.38,248.20),(12.31,240.30),
        (12.33,232.81),(12.50,227.31),(12.74,221.91),(13.35,216.87),(14.45,212.70),
        (16.71,207.13),(20.68,203.04),(26.28,197.34),(30.22,190.41),(33.15,183.35),
        (34.44,177.03),(34.96,166.16),(35.21,152.22),(35.32,130.47),(35.38,92.11),
        (35.42,56.21),(35.41,28.74),(35.07,17.02),(34.66,10.17),(33.47,7.46),(31.25,6.58),
        (26.84,6.78),(22.83,7.25),(19.45,7.73),(0.,8.27)),240)

def fit(sc):
    T={k:surface(part(sc,k)) for k in ROLES}
    Q={k:v for k,(_,v) in T.items()}
    check(all(v["bodies"]==1 and v["euler"]==0 for v in Q.values()),
          "Two independently removable real annuli, no stopper or funnel")
    M,F=(T[k][0] for k in ROLES)
    U,D=(0.,0.,1.),(0.,0.,-1.)
    depth=[];mouth=[];tail=[];base=[];fabr=[];flow=0;x0=[]
    for j in range(72):
        a=.014+j*math.tau/72.;x,y=rad(1.,a)
        V=(x,y,0.);NV=(-x,-y,0.)
        for r in (.091,4.34,8.39,12.76,14.92):
            check(clear(M,(r*x,r*y,-1.),U,14.) and clear(F,(r*x,r*y,-1.),U,14.),
                  "Bottle's contents pass wholly inside a real unobstructed mouth")
            flow+=2
        for z in (1.50,3.45,5.24,7.07,9.42):
            r=hit(F,0.,0.,z,V)
            ok=r-interp(z+LIFT,NECK)
            check(.011<ok<.349,f"Present felt does not intrude into the nominal bottle neck: {ok:.6f}")
            tail.append(ok);mouth.append(r)
        for dz in (0.,1.91,3.58,6.12,9.41,18.21,26.13,34.92,41.98):
            for z in (1.55,5.12,7.31,9.33):
                r=hit(F,0.,0.,z,V)
                bt=interp(z+LIFT+dz,NECK) if z+LIFT+dz<=NECK[-1][0] else 14.36
                check(r-bt>.012,"Both rings slip off an open neck over the rolled top rim")
        for z in (5.02,6.28,7.39,8.21):
            inside=hit(M,0.,0.,z,V)
            outside=33.-hit(F,33.*x,33.*y,z,NV)
            check(.223<inside-outside<.305,"Removable wool insert actually lies inside the bronze cup")
            fabr.append(inside-outside)
        for r in (17.31,18.70,19.31,20.30):
            A=2.87+hit(F,r*x,r*y,2.87,U)
            B=5.19-hit(M,r*x,r*y,5.19,D)
            check(.111<A-B<.234,"Wool ring has geometric bottom support")
            base.append(A-B)
        a1=14.5-hit(F,15.42*x,15.42*y,14.5,D)
        a2=14.5-hit(F,17.91*x,17.91*y,14.5,D)
        a3=14.5-hit(F,21.17*x,21.17*y,14.5,D)
        h=14.5-hit(M,23.96*x,23.96*y,14.5,D)
        check(min(a1,a3,h)-a2>.485,"Real concave exposed felt catch area with higher rim, not flush paint")
        depth.append((a1-a2,a3-a2,h-a2))
        rn=33.-hit(M,33.*x,33.*y,6.,NV)
        x0.append(rn)
    return dict(parts=Q,unobstructed_mouth_ray_count=flow,minimum_sampled_open_bore_mm=round(2.*min(mouth),6),
                nominal_bottle_neck_clearance_mm=[round(min(tail),6),round(max(tail),6)],
                removable_wool_outer_clearance_mm=[round(min(fabr),6),round(max(fabr),6)],
                replaceable_wool_seat_mm=[round(min(base),6),round(max(base),6)],
                actual_concave_wool_crossfall_from_glass_mm=round(min(r[0] for r in depth),6),
                actual_outer_reservoir_rise_mm=round(min(r[1] for r in depth),6),
                outer_bronze_lobe_radius_minmax_mm=[round(min(x0),6),round(max(x0),6)])

def drops(mat):
    # A posed residual bead above the felt at the same outer glass azimuth.
    T=-1.062
    c,s=rad(1.,T)
    m=Mesh()
    for off,w,h,th,z0 in ((0.,.81,1.47,.89,237.83),(.21,.63,1.01,.66,233.37),(.31,.82,1.34,.79,230.09)):
        Q=[]
        for i in range(20):
            f=(i+.152)/19.32
            z=z0+h*(2*f-1.)
            vi=max(.061,math.sin(math.pi*f))**.75
            rr=interp(z,NECK)+.316*th
            Q.append([(c*(rr+vi*th*math.cos(t))-s*(off+vi*w*math.sin(t)),
                       s*(rr+vi*th*math.cos(t))+c*(off+vi*w*math.sin(t)),z)
                      for t in (j*math.tau/28 for j in range(28))])
        m.add(Q)
    m.put("TMP illustrated residual beads on outside of bottle",mat)

def use_stage():
    glass=plain("TMP muted warm olive bottle glass",(.153,.208,.093),.19)
    ss=glass.node_tree.nodes["Principled BSDF"]
    ss.inputs["Transmission Weight"].default_value=.721
    ss.inputs["IOR"].default_value=1.474
    bottle().put("TMP opened witness bottle geometry",glass)
    red=plain("TMP dark mulberry residual beads",(.177,.036,.047),.232)
    ss=red.node_tree.nodes["Principled BSDF"]
    ss.inputs["Transmission Weight"].default_value=.312
    ss.inputs["Coat Weight"].default_value=.221
    drops(red)

SHOTS={
    "hero":((.000,.000,.005),(.083,-.128,.130),.071),
    "detail":((.008,-.004,.009),(.073,-.084,.117),.055),
    "use":((.002,-.001,.235),(.092,-.144,.089),.124),
    "clean":((.000,.001,.010),(.074,-.136,.105),.077),
}

def stage_pose(sc,view):
    if view=="use":
        for k in ROLES:
            o=part(sc,k);o.matrix_world=Matrix.Translation((0.,0.,LIFT*.001))@o.matrix_world
        use_stage()
    if view=="clean":
        o=part(sc,"Felt");o.matrix_world=Matrix.Translation((0.,0.,LINEUP*.001))@o.matrix_world

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h189-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H189 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.092,.067,.069),.862))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.133,-.137,.174),16.05,.171,.176,(1,.940,.859)),
        ((.143,.148,.195),18.27,.173,.143,(.908,.949,1)),
        ((.105,-.123,.083),4.37,.123,.126,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.004,-.007,.142) if view=="use" else (.001,-.004,.008))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.24
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h189-render-",dir=out) as tmpdir:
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
    print("H189 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use","clean"),nargs="?",default="hero")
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


# END H189 RECIPE
