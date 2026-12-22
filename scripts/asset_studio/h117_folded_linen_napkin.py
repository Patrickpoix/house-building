"""H117 - "Clove Thread": 43 cm washed linen table napkin.
Single continuous cloth volume with two softly folded axes, four still
separate layers, turned hems, actual spaced sewing dashes on both faces,
and a warm finely striped 2K warp/weft. Original visual object.
Functional and scale references only:
https://www.hawkinsnewyork.com/products/simple-linen-napkin-bronze
https://www.libecohomestores.com/mojave-napkin
No dishes, rings, furniture, packaging or scene delivered.
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail.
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
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ASSET="H117"
U=430.
V=430.
RX=8.4
RY=23.7
PX=(U-math.pi*RX)/2
PY=(V-math.pi*RY)/2
STITCH_N=115
STITCH_EDGE=8.8

def check(ok,msg):
    if not ok:
        raise RuntimeError(msg)

def write_new(p,t):
    with p.open("x",encoding="utf-8",newline="\n") as f:
        f.write(t)

def ease_decay(d,scale):
    return math.exp(-(math.hypot(d,8)-8)/scale)

def x_fold(u):
    if u<=PX:
        return u-PX/2,0.
    if u<=PX+math.pi*RX:
        t=(u-PX)/RX
        return PX/2+RX*math.sin(t),RX*(1-math.cos(t))
    q=u-PX-math.pi*RX
    return PX/2-q,3.48+(2*RX-3.48)*ease_decay(q,22.)

def place(u,v):
    x,h=x_fold(u)
    if v<=PY:
        y,z=v-PY/2,h
    elif v<=PY+math.pi*RY:
        t=(v-PY)/RY
        y=PY/2+(RY-h)*math.sin(t)
        z=RY-(RY-h)*math.cos(t)
    else:
        d=v-PY-math.pi*RY
        y=PY/2-d
        zlim=2*(3.48+(2*RX-3.48)*ease_decay(max(0,PX/2-x),22))+5.05
        z=zlim+(2*RY-zlim)*ease_decay(d,23.)-h
    sx=min(abs(u),abs(U-u)); sy=min(abs(v),abs(V-v))
    x+=.93*math.sin(.032*v+.018*u)+1.35*math.sin(.068*v+.4)*math.exp(-sx/16)
    y+=1.11*math.cos(.024*u-.021*v)+1.25*math.sin(.060*u-.3)*math.exp(-sy/18)
    z+=.64*math.sin(.038*x+.045*y)+.31*math.cos(.09*x-.053*y)
    z+=.38*math.exp(-((x-28)/36)**2)*math.sin(.08*y+.2)+.085*math.sin(.14*u+.073*v)
    return x,y,z

def add(a,b,d=1):
    return tuple(x+d*y for x,y in zip(a,b))

def difference(a,b):
    return add(a,b,-1)

def cross(a,b):
    x,y,z=a
    u,v,w=b
    return y*w-z*v,z*u-x*w,x*v-y*u

def normalize(v):
    d=math.sqrt(sum(x*x for x in v))
    check(d>1e-11,"Degenerate cloth tangent")
    return tuple(x/d for x in v)

def normal(u,v):
    return normalize(cross(difference(place(u+.055,v),place(u-.055,v)),
                           difference(place(u,v+.055),place(u,v-.055))))

def gauge(u,v):
    q=min(u,U-u,v,V-v)
    f=max(0.,min(1.,(10.3-q)/3.0))
    # Soft double-fold hem with a rounded reinforced lip.
    return .655+.53*f+.155*math.exp(-((q-1.18)/.86)**2)

def sheet_point(u,v,sign):
    return add(place(u,v),normal(u,v),sign*gauge(u,v)*.5)

def samples(L,flat,r):
    p={L*i/201 for i in range(202)}
    p.update((0.,.72,1.51,2.55,4.,6.0,7.25,8.8,10.3,12,13.5))
    p.update((L-x for x in (0.,.72,1.51,2.55,4.,6.,7.25,8.8,10.3,12.,13.5)))
    p.update((flat,flat+math.pi*r))
    p.update(flat+i*math.pi*r/33 for i in range(34))
    clean=[]
    for x in sorted(p):
        if not clean or x-clean[-1]>.11:
            clean.append(x)
    clean[-1]=L
    return clean

def cloth():
    A,B=samples(U,PX,RX),samples(V,PY,RY)
    n,m=len(A),len(B)
    sz=n*m
    points=[sheet_point(u,v,s) for s in (-1,1) for u in A for v in B]
    lowest=min(w[2] for w in points)
    P=[(x,y,z-lowest) for x,y,z in points]
    F=[]
    for j in range(n-1):
        for k in range(m-1):
            f=(j*m+k,(j+1)*m+k,(j+1)*m+k+1,j*m+k+1)
            F.extend((f,tuple(i+sz for i in reversed(f))))
    edge=list(range(m))+[(j+1)*m-1 for j in range(1,n)]+list(range(sz-2,(n-1)*m-1,-1))+[
        j*m for j in range(n-2,0,-1)]
    for i,a in enumerate(edge):
        b=edge[(i+1)%len(edge)]
        F.append((a,b,b+sz,a+sz))
    return P,F,[(u/U,v/V) for _ in (-1,1) for u in A for v in B],lowest

def stitches(lift):
    P,F,UV=[],[],[]
    for edge in range(4):
        for s in (1,-1):
            for i in range(STITCH_N):
                a=13+(U-26)*(i+.24)/STITCH_N
                b=a+1.98
                jac=lambda t:(t,STITCH_EDGE) if edge==0 else (
                    (t,V-STITCH_EDGE) if edge==1 else ((STITCH_EDGE,t) if edge==2 else (U-STITCH_EDGE,t)))
                vstart=len(P)
                for j in range(5):
                    t=j/4
                    u,v=jac(a+(b-a)*t)
                    N=normal(u,v)
                    tg=normalize(difference(place(*jac(a+(b-a)*t+.03)),place(*jac(a+(b-a)*t-.03))))
                    L=normalize(cross(N,tg))
                    z=.085+.055*math.sin(math.pi*t)
                    center=add(sheet_point(u,v,s),N,s*z)
                    for k in range(8):
                        th=k*math.tau/8
                        p=add(add(center,L,.143*math.cos(th)),N,.112*math.sin(th))
                        P.append((p[0],p[1],p[2]-lift))
                        UV.append((t,k/8))
                for j in range(4):
                    for k in range(8):
                        n=(k+1)%8
                        F.append(tuple(vstart+m for m in (j*8+k,j*8+n,(j+1)*8+n,(j+1)*8+k)))
                F.append(tuple(vstart+j for j in reversed(range(8))))
                F.append(tuple(vstart+32+j for j in range(8)))
    return P,F,UV

def mesh(name,p,f,u,mat):
    me=bpy.data.meshes.new(name)
    me.from_pydata([tuple(.001*w for w in v) for v in p],[],f)
    check(not me.validate(),name+" indexing")
    me.update()
    me.materials.append(mat)
    uv=me.uv_layers.new(name="Flat 430 mm flax pattern")
    for poly in me.polygons:
        poly.use_smooth=True
        for i in poly.loop_indices:
            uv.data[i].uv=u[me.loops[i].vertex_index]
    bm=bmesh.new()
    try:
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(me)
    finally:
        bm.free()
    ob=bpy.data.objects.new(name,me)
    bpy.context.scene.collection.objects.link(ob)
    return ob

def plain(name,rgb,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    s=m.node_tree.nodes["Principled BSDF"]
    s.inputs["Base Color"].default_value=(*rgb,1)
    s.inputs["Roughness"].default_value=rough
    return m

def fibres(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    p=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=p[None,:],p[:,None]
    t=math.tau
    col=np.floor(570*x)
    row=np.floor(616*y)
    fineA=(.5+.5*np.cos(t*(x*570+.048*np.sin(t*y*35))))**2
    fineB=(.5+.5*np.cos(t*(y*616+.045*np.sin(t*x*28))))**2
    which=np.mod(col+row,2)==0
    relief=np.where(which,.68*fineA+.32*fineB,.32*fineA+.68*fineB)
    slub=.39*np.cos(t*(13*x+1.7*y))+.34*np.sin(t*(4*x-9.5*y))+.18*np.cos(t*(32*x+15*y))
    dye=.52*np.sin(t*(x*3.05+y*4.6))+.31*np.sin(t*(x*6.8-y*3.11))
    near=np.minimum(np.minimum(x,1-x),np.minimum(y,1-y))*430.
    def line(c,w):
        return np.clip(1-(abs(near-c)-w*.36)/(w*.21),0,1)
    burg=np.clip(line(14.3,2.35)+line(21.7,1.16),0,1)
    oat=line(17.06,.93)
    hem=np.clip(1-(near-7.5)/2.6,0,1)
    rgb=np.array((.482,.243,.191),dtype=np.float32)*(1+(.098*dye+.083*slub+.16*relief+.031*hem)[...,None])
    rgb=rgb*(1-burg[...,None])+burg[...,None]*np.array((.241,.081,.077))*(1+(.18*relief)[...,None])
    rgb=rgb*(1-.89*oat[...,None])+.89*oat[...,None]*np.array((.616,.431,.291))
    clothmat=material(out,"H117 clove rose washed flax",rgb,.64+.074*slub+.061*relief,
                     .052*relief+.014*slub,430.)
    sh=clothmat.node_tree.nodes["Principled BSDF"]
    sh.inputs["Sheen Weight"].default_value=.28
    sh.inputs["Sheen Roughness"].default_value=.62
    thread=plain("H117 muted clove sewing thread",(.282,.124,.101),.74)
    thread.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value=.16
    return clothmat,thread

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
    a,b=fibres(root,out)
    points,faces,uv,z=cloth()
    thread_points,thread_faces,thread_uv=stitches(z)
    offset=max(0,-min(p[2] for p in thread_points))
    if offset:
        points=[(x,y,z+offset) for x,y,z in points]
        thread_points=[(x,y,z+offset) for x,y,z in thread_points]
    ob=mesh("H117 Cloth | four-layer folded single flax napkin",points,faces,uv,a)
    ob["Unfolded pattern dimension mm"]=[U,V]
    ob["Pose"]="Naturally folded twice. Both faces sewn. 430x430 mm UV sewing pattern."
    mesh("H117 Hem | individual sewing dashes",thread_points,thread_faces,thread_uv,b)
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
          relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
          export_extras=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H117 built; audit fabric weave and layers",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==3 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Three packed 2K physical flax maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["images"])>=3 and len(doc["materials"])==2 and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Embedded woven channels")
        tex=next(m for m in doc["materials"] if "washed flax" in m["name"])
        check("normalTexture" in tex and all(k in tex["pbrMetallicRoughness"] for k in
              ("baseColorTexture","metallicRoughnessTexture")),"Woven GLB texture bindings")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==2 and all(ob.type=="MESH" for ob in sc.objects),"One flax sheet and independent sewing dashes")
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
                   volume_cm3=round(1.e6*bm.calc_volume(signed=True),4),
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

def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

def stack(tree,x,y,lower=-1.):
    results=[]
    origin=lower
    for i in range(14):
        _,_,_,d=tree.ray_cast(Vector((x*.001,y*.001,origin*.001)),Vector((0,0,1)),.11)
        if d is None:break
        H=origin+d*1000.
        results.append(H)
        origin=H+.025
    return results

def fit(sc):
    cloth,clothinfo=surface(part(sc,"Cloth"))
    _,thread=surface(part(sc,"Hem"))
    sizes=[max(a,b)-min(c,d) for a,b,c,d in zip(clothinfo["hi_mm"],thread["hi_mm"],
                                               clothinfo["lo_mm"],thread["lo_mm"])]
    check(210<sizes[0]<219 and 202<sizes[1]<212 and 46<sizes[2]<51,
          f"Folded cloth pose outside the expected silhouette {sizes}")
    check(clothinfo["bodies"]==1 and thread["bodies"]==8*STITCH_N,
          "A continuous finished cloth and individually modeled stitch dashes")
    check(abs(min(clothinfo["lo_mm"][2],thread["lo_mm"][2]))<.016 and clothinfo["lo_mm"][2]<.31,
          "Napkin does not rest against the table")
    dims=[]
    gaps=[]
    rows=[]
    for x in (-75.,-50.,-25.,0.,25.,45.,63.):
        for y in (-70.,-52.,-27.,-4.,21.,43.,60.):
            r=stack(cloth,x,y)
            check(len(r)==8,f"Four distinct cloth thicknesses at {x},{y}, got {r}")
            thick=[r[i+1]-r[i] for i in range(0,8,2)]
            clear=[r[i+1]-r[i] for i in range(1,7,2)]
            dims+=thick
            gaps+=clear
            rows.append([x,y,round(r[-1]-r[0],4)])
    check(min(dims)>.637 and max(dims)<1.20 and min(gaps)>1.,
          f"Four unmerged layers, actual thicknesses {min(dims),max(dims)}, min gap {min(gaps)}")
    hem=[]
    # The four hem sheets finish at slightly different X positions,
    # so sample through the exposed free edge and keep each closed pair.
    for x in (-101.5,-100.5,-99.5,-98.5,-97.5,-96.5,-95.5,-94.5,-93.5):
        for y in (2,16,26):
            r=stack(cloth,x,y)
            if len(r) in (2,4,6,8):
                hem.extend(r[i+1]-r[i] for i in range(0,len(r),2))
    check(len(hem)>27 and 1.15<max(hem)<1.70,
          f"The actual reinforced hem must thicken the cloth, measured {max(hem,default=None)}")
    return dict(folded_dimensions_mm=[round(v,3) for v in sizes],unfolded_pattern_mm=[U,V],
                meshes=dict(cloth=clothinfo,thread=thread),four_layer_ray_columns=len(rows),
                single_cloth_layer_range_mm=[round(min(dims),4),round(max(dims),4)],
                min_interlayer_air_clearance_mm=round(min(gaps),4),
                sampled_hem_max_mm=round(max(hem),4),stitched_tubes=thread["bodies"],
                limitations="A static folded visual form with sampled geometric layer separation, not a cloth physics or sewing-performance simulation.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    qa={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h117-fit-{mode}.json",json.dumps(qa,indent=2)+"\n")
    print("H117 QA",json.dumps(qa),flush=True)
    return sc,qa

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.000075))
    bpy.context.object.data.materials.append(plain("Temporary muted blue sage paper",(.104,.155,.151),.83))
    world=bpy.data.worlds.new("Temporary diffuse studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.43,.47,.46,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.24
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.31,-.28,.35),52,.48,.27,(1,.936,.839)),
        ((.37,.31,.39),36,.36,.25,(.86,.934,1)),
        ((.17,-.32,.16),11,.22,.16,(1,.952,.890))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx
        ob.data.size_y=sy
        ob.data.color=tint
        ob.rotation_euler=(Vector((0,0,.025))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.003,.003,.023),(-.222,-.305,.229),.319),
        "detail": ((-.063,-.055,.023),(-.140,-.161,.084),.128),
    }
    focus,delta,scale=shot_specs[view]
    aim,pos=Vector(focus),Vector(delta)
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.002
    camera.rotation_euler=(aim-camera.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.03
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h117-render-",dir=out) as tmpdir:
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
    print("H117 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail"),nargs="?",default="hero")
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
