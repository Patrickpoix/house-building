"""H197 | 'Toast Yellow': one original household reusable drinking straw.
Single heatworked-looking tea-amber translucent body with a true through
lumen, easy long bend and soft rounded ends. The tumbler and ice appear
only in a local use photograph; no set or material variants counted.
No food-contact, cleaning, strength or consumption certification.
Form / typical dimensions only:
https://www.zwiesel-glas.com/en/shop/drinking-glasses/glass-straws/set-of-4-glass-straws-long
https://www.halm.co/en/collections/fur-alle-glaser-20cm/products/6x-20cm-gebogen-wiederverwendbare-glasstrohhalme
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

ASSET="H197"
MAT="H197 tea-amber translucent glass"
ROLE=ASSET+" Straw | one continuously hollow polished long elbow"
N=128
L=216.4
BSTART=154.24
BR=37.3
BEND=math.radians(32.85)
BSTOP=BSTART+BR*BEND
Z=5.16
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
    a=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=a[None,:],a[:,None];t=math.tau
    fold=.53*np.sin(t*(3.*x-1.38*y))+.26*np.cos(t*(6.*x+.68*y))
    kiln=.53*np.cos(t*(80.*x+8.31*y))+.25*np.sin(t*(187.*x+41.37*y))
    bands=.04+.043*np.sin(t*(y*.31+.07))+.035*fold+.014*kiln
    rough=.164+.022*fold+.013*kiln
    m=material(out,MAT,np.array((.682,.344,.147),dtype=np.float32)*(1.+bands[...,None]),
               rough,.00065*(.72*fold+.27*kiln),11.2)
    q=m.node_tree.nodes["Principled BSDF"]
    q.inputs["Transmission Weight"].default_value=.81
    q.inputs["IOR"].default_value=1.456
    q.inputs["Coat Weight"].default_value=.191
    q.inputs["Coat Roughness"].default_value=.116
    return m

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
        uv=me.uv_layers.new(name="Wrapped angle and arc length for clear glass")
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

def center(s):
    if s<BSTART:return (s-105.41,-9.4,Z),0.
    t=min(BEND,(s-BSTART)/BR)
    e=max(0.,s-BSTOP)
    return (BSTART-105.41+BR*math.sin(t)+e*math.cos(t),
            -9.4+BR*(1.-math.cos(t))+e*math.sin(t),Z),t

def smooth(a):
    a=max(0.,min(1.,a))
    return a*a*(3.-2.*a)

def profile(s):
    wool=smooth((s-14.6)/12.8)*smooth((150.3-s)/13.1)
    return 4.54+.054*math.cos(.0138*s+.538),3.01+.092*math.sin(.0108*s+.326),.217*wool

def ring(s,r,w=0.):
    (x,y,z),t=center(s)
    n=(-math.sin(t),math.cos(t))
    pts=[]
    for j in range(N):
        a=j*math.tau/N
        k=r+w*(.48+.52*math.cos(6.*a-.055*s))
        q=k*math.cos(a)
        pts.append((x+n[0]*q,y+n[1]*q,z+k*math.sin(a)))
    return pts

def straw():
    m=Mesh()
    row=[]
    s0=.56;s1=L-.56
    cuts=sorted(set([s0,s1,BSTART,BSTOP]+[1.46*j for j in range(1,149) if s0<1.46*j<s1]))
    sizes=[profile(s) for s in cuts]
    uv=[]
    def at(s,r,w=0.):
        row.append(ring(s,r,w))
        uv.extend([(.045+.91*j/N,.048+.903*s/L) for j in range(N)])
    for s,(r,i,f) in zip(cuts,sizes):at(s,r,f)
    ub,vb,_=sizes[-1]
    for j in range(1,12):
        p=j*math.pi/12.
        at(s1+.67*math.sin(p),.5*(ub+vb)+.5*(ub-vb)*math.cos(p))
    for s,(_,i,_) in zip(cuts[::-1],sizes[::-1]):at(s,i)
    ub,vb,_=sizes[0]
    for j in range(1,12):
        p=j*math.pi/12.
        at(s0-.67*math.sin(p),.5*(ub+vb)-.5*(ub-vb)*math.cos(p))
    m.add(row,True)
    return m,uv

def product(root,out):
    m,uv=straw()
    def mapping(i,_x,_y,_z,p,me):
        u,v=uv[i]
        if i%N==0 and any(me.loops[k].vertex_index%N==N-1 for k in p.loop_indices):
            u+=.91
        return u,v
    m.put("Straw | one continuously hollow polished long elbow",pbr(root,out),mapping)

def tilted():
    return Matrix.Translation((.0122,.0106,.1175))@Matrix.Rotation(math.radians(-82.67),4,"Y")

def cup_mesh():
    m=Mesh()
    R=[]
    for z,r in ((.18,0),(.18,23.4),(.15,27.6),(.24,30.6),(1.35,32.46),(3.69,33.11),
                (8.04,33.40),(13.66,33.62),(23.05,34.37),(54.85,35.68),(96.04,37.41),
                (119.77,38.12),(141.22,38.41),(143.75,38.56),(145.08,38.22),(145.69,37.59),
                (145.8,36.8),(145.17,36.18),(144.27,35.92),(140.61,35.65),(119.8,35.11),
                (96.12,34.31),(52.81,32.31),(23.38,30.89),(18.63,30.34),(15.45,27.62),
                (13.17,24.11),(12.57,13.82),(12.14,0)):
        w=.44*smooth((z-7.6)/8.6)*smooth((142.-z)/18.6) if len(R)<14 else 0.
        R.append([(9.1,2.75,z)] if not r else [
             (9.1+(r+w*math.cos(23*t))*math.cos(t),2.75+(r+w*math.cos(23*t))*math.sin(t),z)
             for t in (math.tau*j/N for j in range(N))])
    m.add(R)
    return m

def ice_mesh():
    f=Mesh()
    for x,y,s,z in ((-8.9,-11.89,6.75,26.22),(4.,23.6,9.44,26.22),(23.61,-4.6,8.32,24.68),
                    (-6.8,-13.55,7.12,36.72),(18.5,17.5,8.66,38.81),(23.86,-12.82,6.8,49.65)):
        R=[]
        for k,w in ((-.85,0),(-.64,.73),(-.33,.95),(.4,.87),(.73,.63),(.83,0)):
            def point(a):
                c=math.cos(a);v=math.sin(a)
                return x+s*w*math.copysign(abs(c)**.77,c),y+s*w*math.copysign(abs(v)**.78,v),z+k*s+.085*s*w*math.sin(4.*a+.23*x)
            R.append([point(j*math.tau/32) for j in range(32)] if w else [(x,y,z+k*s)])
        f.add(R)
    return f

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
    print("H197 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        p=bpy.data.materials[MAT]
        images={n.image for n in p.node_tree.nodes if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==3 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Three packed high resolution material maps")
        w=p.node_tree.nodes["Principled BSDF"]
        check(w.inputs["Transmission Weight"].default_value>.8,"Clear tinted glass material")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(doc["meshes"])==len(doc["materials"])==1 and
            doc["nodes"][0]["name"]==ROLE and "mesh" in doc["nodes"][0],"Only one actual standalone straw mesh")
        p=doc["materials"][0]
        check(p["name"]==MAT and len(doc["images"])==3 and "normalTexture" in p and
            all(x in p["pbrMetallicRoughness"] for x in ("baseColorTexture","metallicRoughnessTexture")) and
            all("bufferView" in im and "uri" not in im for im in doc["images"]),
            "All intended material channels embedded in GLB")
        check(p["extensions"]["KHR_materials_transmission"]["transmissionFactor"]>.8,
             "Glass is transmissive, not fake opacity")
        allowed={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in allowed,"Expected a clean independent reimport process")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    scene=bpy.context.scene
    check(len(scene.objects)==1 and scene.objects[0].name==ROLE and scene.objects[0].type=="MESH",
          "Standalone mesh with staging excluded")
    return scene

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

def hit(tree,x,y,z,a):
    _,_,_,d=tree.ray_cast(Vector((.001*x,.001*y,.001*z)),Vector(a),1.)
    check(d is not None,f"Ray missed {x:.2f},{y:.2f},{z:.2f}, direction={a}")
    return 1000*d

def clear(tree,q,v,L):
    _,_,_,d=tree.ray_cast(Vector([w*.001 for w in q]),Vector(v),L*.001)
    return d is None
def fit(scene):
    T,data=surface(scene.objects[0])
    check(data["bodies"]==1 and data["euler"]==0,"True one-piece continuous annular material and connected open lumen")
    passage=[]
    thickness=[]
    for j in range(101):
        s=.38+j*(L-.76)/100
        (x,y,z),t=center(s)
        U=(-math.sin(t),math.cos(t),0.)
        V=(0.,0.,1.)
        for k in range(24):
            a=.027+k*math.tau/24.
            c=math.cos(a);g=math.sin(a)
            n=(c*U[0],c*U[1],g)
            q=(x+6.21*n[0],y+6.21*n[1],z+6.21*n[2])
            inner=hit(T,x,y,z,n)
            outer=6.21-hit(T,*q,tuple(-d for d in n))
            check(2.985<inner<3.19,f"Full bore actual radial check at {s} mm: {inner}")
            check(1.23<outer-inner<1.83,f"Actual glass wall at {s}: {outer-inner}")
            passage.append(inner);thickness.append(outer-inner)
    for j in range(191):
        sa=.33+j*(L-.66)/191
        sb=.33+(j+1)*(L-.66)/191
        A,u=center(sa);B,_=center(sb)
        d=math.dist(A,B);v=tuple((b-a)/d for a,b in zip(A,B))
        for eo in ((0.,0.),(1.91,0.),(-1.91,0.),(0.,1.91),(0.,-1.91)):
            q=(A[0]-math.sin(u)*eo[0],A[1]+math.cos(u)*eo[0],A[2]+eo[1])
            check(clear(T,q,v,d),"Five clear centerline-parallel chords along the curved open lumen")
    for s,sgn in ((.39,-1.),(L-.39,1.)):
        (x,y,z),theta=center(s)
        n=(math.cos(theta)*sgn,math.sin(theta)*sgn,0.)
        p=(-math.sin(theta),math.cos(theta))
        for r in (0.,1.35,2.15,2.47):
            for a in (.11,.68,1.69,2.54,3.81,4.64,5.7):
                A=(x+r*math.cos(a)*p[0],y+r*math.cos(a)*p[1],z+r*math.sin(a))
                check(clear(T,A,n,1.81),"Both actual rounded ends open to room")
    # Real exterior glass glints across six shallow pulled ribs, unlike printed bands.
    flutes=[]
    for s in (38.36,57.17,94.26,119.77):
        (x,y,z),t=center(s);ds=[]
        for j in range(6):
            a=(.055*s)/6.+j*math.tau/6.
            for p in (a,a+math.pi/6.):
                n=(-math.sin(t)*math.cos(p),math.cos(t)*math.cos(p),math.sin(p))
                ds.append(6.21-hit(T,x+6.21*n[0],y+6.21*n[1],z+6.21*n[2],tuple(-di for di in n)))
        amp=[ds[i]-ds[i+1] for i in range(0,12,2)]
        check(min(amp)>.19,"Actual six pulled tactile rails")
        flutes.extend(amp)
    return dict(straw=data,
                actual_open_bore_min_diameter_mm=round(2.*min(passage),6),
                actual_wall_mm=[round(min(thickness),6),round(max(thickness),6)],
                cross_section_rays=len(passage),through_curved_centerline_witnesses=955,open_end_world_escape_rays=56,
                actual_flute_peak_prominence_mm=round(min(flutes),6),designed_bend_degrees=32.85)

SHOTS={
    "hero":((.002,-.002,.0034),(.106,-.252,.177),.270),
    "detail":((.102,.018,.0067),(.099,.046,.076),.061),
    "use":((.007,.006,.109),(.124,-.330,.142),.318),
}

def stage_pose(sc,view):
    if view!="use":return
    o=sc.objects[0]
    o.matrix_world=tilted()@o.matrix_world
    m=plain("TMP plum smoke glass at the table",(.281,.354,.353),.149)
    q=m.node_tree.nodes["Principled BSDF"];q.inputs["Transmission Weight"].default_value=.76
    q.inputs["IOR"].default_value=1.459
    cup_mesh().put("TMP tall removable drinking glass",m)
    i=plain("TMP misty solid ice",(.62,.79,.86),.183)
    q=i.node_tree.nodes["Principled BSDF"];q.inputs["Transmission Weight"].default_value=.54
    q.inputs["IOR"].default_value=1.31
    ice_mesh().put("TMP ice pieces for context only",i)

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"fit":fit(sc)}
    if record:
        write_new(out/f"h197-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H197 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.043,.054,.055),.837))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    extra=0.
    for loc,power,sx,sy,tint in (
        ((-.126,-.173,.251),51.28,.211,.077,(1,.926,.831)),
        ((.117,.129,.214),59.21,.266,.080,(.915,.969,1)),
        ((.154,-.219,.153),19.78,.148,.193,(1,.953,.896))):
        bpy.ops.object.light_add(type="AREA",location=(loc[0],loc[1],loc[2]+extra))
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.007,.006,.088) if view=="use" else (.000,.005,.009))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-.76
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h197-render-",dir=out) as tmpdir:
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
    print("H197 PNG SAVED",dest,flush=True)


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


# END H197 RECIPE
