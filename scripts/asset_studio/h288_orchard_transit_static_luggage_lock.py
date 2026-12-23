"""H288 | 'Orchard Transit': an inert combination-luggage-lock prop.
A solid closed silhouette, permanently attached decorative arch and three
fixed graphic sections. No mechanisms, keyway, lock core, code state,
latching, motion, opening, strength or security claims. Public product
photography referenced for recognizable category cues only:
https://shop.samsonite.com/accessories/luggage-accessories/3-dial-travel-sentry-combination-lock/911654386.html
https://pacsafe.com/collections/locks-and-cables/products/prosafe-1000-tsa-combination-padlock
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

ASSET="H288"
ROLES=("Body","Arch","Pleats","Plaques","Relief","Index","Rear")
MATS=("H288 burnt apricot soft-tumbled finish","H288 honey bronze close-grain alloy",
      "H288 smoked juniper faced enamel","H288 warm oat raised lettering")
N=112
NUM=(-8.88,0.,8.88)
MARK_Z=16.2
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
    p=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=p[None,:],p[:,None];t=math.tau
    C=.55*np.sin(t*(5.0*x+3.0*y))+.26*np.cos(t*(12*x-7*y))
    peel=.50*np.sin(t*(151.4*x+227.2*y+.21*C))+.30*np.cos(t*(317.7*x-171.7*y))
    hair=.6*np.cos(t*(287.1*y+7.2*x+.23*C))+.19*np.sin(t*(416.7*y-9.6*x))
    pec=.50*np.sin(t*(289*x+17*y))+.29*np.cos(t*(174.5*x-244.13*y))
    tones=((.340,.106,.062),(.449,.282,.145),(.039,.088,.087),(.552,.450,.304))
    rough=(.482,.338,.434,.530)
    metallic=(.06,.78,.16,.04)
    G=(peel,hair,pec,pec)
    M=[]
    for i,(tone,g) in enumerate(zip(tones,G)):
        H=np.array(tone,np.float32)*(1.+(.110*C+.082*g)[...,None])
        m=material(out,MATS[i],H,rough[i]+.046*g+.029*C,(.0061 if i==0 else .0029)*(g+.16*C),52.)
        h=m.node_tree.nodes["Principled BSDF"]
        h.inputs["Metallic"].default_value=metallic[i]
        h.inputs["Coat Weight"].default_value=.17 if i==0 else .115
        M.append(m)
    return tuple(M)

class Mesh:
    def __init__(self):
        self.v=[];self.f=[];self.flat=set();self.labels=[];self.paint=0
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
            self.f.append(f);self.labels.append(self.paint)
    def add(self,R,close=False):
        P=[self.loop(q) for q in R]
        for a,b in zip(P,P[1:]):self.join(a,b)
        if close:self.join(P[-1],P[0])
        else:
            for ring in (P[0][::-1],P[-1]):
                if len(ring)>1:self.flat.add(len(self.f));self.f.append(tuple(ring));self.labels.append(self.paint)
    def put(self,role,M,uv_fn=None):
        me=bpy.data.meshes.new(ASSET+" "+role)
        V=[tuple(t*.001 for t in p) for p in self.v]
        me.from_pydata(V,[],self.f)
        check(not me.validate(),role+" has bad indexing")
        me.update()
        for mat in (M if isinstance(M,tuple) else (M,)):me.materials.append(mat)
        if isinstance(M,tuple):
            for p,i in zip(me.polygons,self.labels):p.material_index=i
        uv=me.uv_layers.new(name="H288 dyed shell, bronze and fixed numeral UV")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for i in p.loop_indices:
                q=V[me.loops[i].vertex_index]
                x,y,z=q
                ix=me.loops[i].vertex_index
                uv.data[i].uv=uv_fn(ix,x,y,z,p,me) if uv_fn else (.5+x*22.+y*9.,.5+(z+.35*y)*15.)
        b=bmesh.new()
        try:
            b.from_mesh(me)
            b.normal_update()
            check(b.calc_volume(signed=True)>0,role+" requires outward product winding")
            b.to_mesh(me)
        finally:
            b.free()
        ob=bpy.data.objects.new(me.name,me)
        bpy.context.scene.collection.objects.link(ob)
        return ob



def oval(x,y,z,rx,ry,p=.61,n=N):
    if not rx:return [(x,y,z)]
    return [(x+rx*math.copysign(abs(math.cos(t))**p,math.cos(t)),
             y+ry*math.copysign(abs(math.sin(t))**p,math.sin(t)),z)
            for t in (math.tau*k/n for k in range(n))]

def outer():
    R=((0.,0.,0.),(0.,11.87,5.71),(.42,13.12,6.61),(1.3,14.79,7.74),(2.72,15.91,8.47),
       (4.9,16.81,8.83),(7.32,17.19,8.92),(12.6,17.42,8.91),(21.2,17.35,8.87),
       (26.89,16.91,8.69),(29.34,16.18,8.29),(31.11,14.91,7.43),
       (32.01,13.29,6.49),(32.17,11.98,5.79),(32.22,0.,0.))
    m=Mesh();m.add([oval(.03*math.sin(.14*z),0.,z,x,y,.61) for z,x,y in R]);return m

def arch():
    m=Mesh()
    Q=[(-10.84,28.40,0.,1.,0.),(-10.84,28.40,0.,1.,.69),
       (-10.84,29.1,0.,1.,.93),(-10.84,31.71,0.,1.,1.),
       (-10.84,34.84,0.,1.,1.),(-10.84,37.45,0.,1.,1.)]
    th=38.92;rr=10.84
    for j in range(97):
        t=math.pi*j/96
        Q.append((-rr*math.cos(t),th+rr*math.sin(t),math.sin(t),math.cos(t),1.-.055*math.sin(t)**2))
    Q.extend(((-x,z,-dx,-dz,h) for x,z,dx,dz,h in Q[:6][::-1]))
    # Nonmoving welded-looking loop: the two blunt ends deliberately terminate
    # inside the same solid display blank. No opening or mating recess exists.
    R=[]
    for x,z,dx,dz,r in Q:
        R.append([(x,.09,z)] if not r else
             [(x+dz*r*2.68*math.cos(t),.09+r*2.82*math.sin(t),z-dx*r*2.68*math.cos(t))
              for t in (math.tau*k/40 for k in range(40))])
    m.add(R);return m

def front_oval(x,y,z,rx,rz,e=.49,n=80):
    if not rx:return [(x,y,z)]
    return [(x+rx*math.copysign(abs(math.cos(t))**e,math.cos(t)),y,
             z+rz*math.copysign(abs(math.sin(t))**e,math.sin(t))) for t in (math.tau*k/n for k in range(n))]

def plaques():
    m=Mesh()
    for x in NUM:
        m.add([front_oval(x,y,MARK_Z,a,b) for y,a,b in (
            (-8.09,0,0),(-8.09,3.33,4.7),(-8.82,3.67,5.05),(-9.61,3.67,5.05),
            (-9.96,3.48,4.88),(-10.13,3.25,4.63),(-10.15,0,0))])
    return m

def pleats():
    m=Mesh()
    for x in NUM:
        for side in (-1.,1.):
            for k in range(5):
                z=MARK_Z+(-3.45+1.72*k)
                m.add([front_oval(x+side*2.97,y,z,rx,rz,.70,24) for y,rx,rz in (
                 (-9.83,0.,0.),(-9.83,.49,.22),(-10.11,.49,.22),
                 (-10.25,.41,.17),(-10.26,0.,0.))])
    return m

def stroke(m,x,y,z,lo,hi,w,di=0.,d=.19):
    # Raised printed-looking graphics. Every mark is stationary, with no
    # encoded rotation, hidden mechanical feature or physical index channel.
    P=[(lo+w*.50,-w),(hi-w*.50,-w),(hi+w*.22,-w*.48),(hi+w*.22,w*.48),
       (hi-w*.50,w),(lo+w*.50,w),(lo-w*.22,w*.48),(lo-w*.22,-w*.48)]
    c,s=math.cos(di),math.sin(di)
    R=[]
    for u,k in ((0.,.85),(.19,1.),(.81,1.),(1.,.86)):
        a=(lo+hi)*.5
        R.append([(x+(a+(q-a)*k)*c-v*k*s,y-d*u,z+(a+(q-a)*k)*s+v*k*c) for q,v in P])
    m.add(R)

def glyphs():
    m=Mesh()
    use=((0,1,2,3,6),(0,2,3,4,5,6),(0,1,2,3,4,5,6))
    for x,ids in zip(NUM,use):
        for i in ids:
            if i in (0,3,6):
                tz=(3.02 if i==0 else -3.02 if i==3 else 0.)
                stroke(m,x,-10.107,MARK_Z+tz,-1.43,1.43,.27)
            else:
                xx=1.69 if i in (1,2) else -1.69
                sg=1. if i in (1,5) else -1.
                stroke(m,x+xx,-10.109,MARK_Z,sg*1.54-1.06,sg*1.54+1.06,.264,math.pi/2)
    return m

def index():
    m=Mesh()
    stroke(m,0.,-8.715,24.13,-1.44,1.44,.23,0.,.24)
    stroke(m,0.,-8.715,7.39,-1.61,1.61,.22,0.,.22)
    return m

def rear():
    m=Mesh()
    R=((7.02,0.,0.),(7.02,9.1,6.92),(7.53,10.96,8.44),(8.04,11.3,8.62),
       (8.84,11.3,8.62),(9.08,10.76,8.18),(9.13,10.24,7.64),(9.14,0.,0.))
    m.add([front_oval(0,y,15.8,a,b,.57) for y,a,b in R[::-1]])
    return m

def product(root,out):
    q,g,d,l=pbr(root,out)
    for name,part,mat in (
      ("Body | solid burnt-apricot scenic blank",outer(),q),
      ("Arch | permanently closed honey-metal silhouette",arch(),g),
      ("Pleats | static tiny embossed rail ridges",pleats(),g),
      ("Plaques | three stationary dark enamel graphics",plaques(),d),
      ("Relief | decorative fixed numerals not a code",glyphs(),l),
      ("Index | fixed copper color layout highlights",index(),g),
      ("Rear | solid matching foil medallion",rear(),d)):
        o=part.put(name,mat)
        o["Purpose"]="Inert exterior digital display; no mechanical or security function of any kind."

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
          export_extras=True,export_morph=False,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H288 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==12 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Four packed 2K finish, bronze and decorative face materials")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS]
        check(len(tex)==4 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual embedded color, roughness and normal channels")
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
    stats={}
    expected={"Body":1,"Arch":1,"Pleats":30,"Plaques":3,"Relief":18,"Index":2,"Rear":1}
    for k in ROLES:
        o=part(sc,k)
        _,s=surface(o)
        check(o.data.shape_keys is None and o.animation_data is None,k+" must be unanimated fixed geometry")
        check((s["bodies"],s["euler"])==(expected[k],2*expected[k]),k+" decorative solid topology")
        stats[k]=s
    A,B,R,T=(stats[k] for k in ("Body","Arch","Relief","Plaques"))
    check(34.<A["hi_mm"][0]-A["lo_mm"][0]<36. and
          51.<B["hi_mm"][2]<54.,"Appearance envelope")
    check(.12<T["lo_mm"][1]-R["lo_mm"][1]<.19,"Raised graphics fixed in front of their face plaques")
    return dict(parts=stats,decorative_raised_strokes=18,parts_animated=0,
                non_functional_display=True,overall_height_mm=B["hi_mm"][2])

def stage_pose(sc,view):
    # Stage changes camera and lighting only. Product geometry never moves.
    pass

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"appearance":fit(sc)}
    if record:
        write_new(out/f"h288-appearance-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H288 QA",json.dumps(q),flush=True)
    return sc,q

SHOTS={
 "hero":((.001,.0,.024),(.082,-.125,.063),.079),
 "digits":((.000,-.005,.016),(.025,-.128,.034),.046),
 "back":((-.001,.0,.024),(-.065,.114,.066),.077),
}

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary muted slate and warm walnut counter",(.104,.122,.122),.837))
    world=bpy.data.worlds.new("Temporary soft window studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    extra=0.
    for loc,power,sx,sy,tint in (
        ((-.092,-.109,.141),7.2,.065,.055,(1,.913,.837)),
        ((.080,.086,.129),7.6,.058,.068,(.901,.956,1)),
        ((.060,-.131,.077),2.8,.066,.062,(1,.943,.891))):
        bpy.ops.object.light_add(type="AREA",location=(loc[0],loc[1],loc[2]+extra))
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector(SHOTS[view][0])-ob.location).to_track_quat("-Z","Y").to_euler()
    focus,delta,scale=SHOTS[view]
    aim,pos=Vector(focus),Vector(delta)
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.00030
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
    scene.view_settings.exposure=-.96
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h288-render-",dir=out) as tmpdir:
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
    print("H288 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","digits","back"),nargs="?",default="hero")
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


# END H288 RECIPE
