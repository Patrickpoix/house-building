"""H205 / Hearth Pebbles: earrings with real posts and detachable butterfly fittings.
After Blender --: build | audit blend|glb | render blend|glb hero|detail
[--project PATH] [--rev r01] [--size 1920] [--samples 64].
The pair is a single category; all visible studio equipment is temporary.
"""
import argparse
import json
import math
from pathlib import Path
import re
import struct
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

ASSET="H205"
K=144
M=.001
REFS=(
    "https://www.monicavinader.com/us/nura-small-pebble-stud-earrings/gold-vermeil-nura-small-pebble-stud-earrings",
    "https://mejuri.com/world/en/products/tiny-diamond-stud",
)
# Original 6.6-mm-scale pebble, warm/polished belly, brushed face. Actual post
# is continuous with the head and possesses a circumferential retaining groove.
POST=np.array((
    (.065,-9.54),(.188,-9.513),(.288,-9.451),(.355,-9.37),(.394,-9.251),(.401,-9.136),
    (.401,-8.53),(.399,-8.43),(.383,-8.35),(.354,-8.30),(.345,-8.24),(.345,-8.00),
    (.354,-7.94),(.385,-7.89),(.399,-7.81),(.401,-7.71),(.401,-.57),
    (.417,-.40),(.505,-.30),(.789,-.229),(1.282,-.214),(1.775,-.179),
    (2.28,-.139),(2.72,-.066),(3.005,.042),(3.154,.196),(3.208,.417),
    (3.203,.637),(3.155,.855),(3.052,1.068),(2.887,1.269),(2.643,1.462),
    (2.365,1.606),(2.031,1.749),(1.67,1.863),(1.277,1.948),(.877,2.010),
    (.454,2.045),(.154,2.055),
))
# Through-bored stamped backing, including independent reinforced extents and
# a genuine lead-in around both lips. mm in the stud's local frame.
BACK=np.array((
    (.577,-7.24),(1.08,-7.24),(1.93,-7.24),(2.26,-7.225),(2.398,-7.171),
    (2.48,-7.065),(2.486,-6.924),(2.429,-6.796),(2.295,-6.697),
    (1.91,-6.646),(1.30,-6.637),(.727,-6.643),(.571,-6.668),
    (.495,-6.728),(.458,-6.811),(.448,-6.877),(.448,-7.013),(.458,-7.081),
    (.493,-7.163),(.554,-7.228),
))
# Rolled butterfly wings are modeled as real ribbon-like tubular returns,
# not painted holes or flattened decals. They attach through stamped feet.
WING=np.array((
    (1.29,-7.16),(1.64,-7.24),(2.07,-7.45),(2.37,-7.75),(2.48,-8.09),
    (2.37,-8.47),(2.12,-8.72),(1.74,-8.86),(1.365,-8.834),(1.019,-8.673),
    (.785,-8.438),(.630,-8.231),(.437,-8.118),
))


def smooth(points,sub,clamp=False):
    ctrl=np.asarray(points);line=[]
    for i,(p,q) in enumerate(zip(ctrl[:-1],ctrl[1:])):
        a=ctrl[max(0,i-1)];d=ctrl[min(len(ctrl)-1,i+2)]
        # Tighter end handles and bounded post radii prevent ringing at the groove.
        m=(q-a)*.45;n=(d-p)*.45
        t=(np.arange(sub)/sub)[:,None];u=1-t
        x=(1+2*t)*u*u*p + t*u*u*m + (3-2*t)*t*t*q - t*t*u*n
        if clamp:x=np.minimum(np.maximum(x,np.minimum(p,q)),np.maximum(p,q))
        line.extend(x)
    return np.r_[line,[ctrl[-1]]]


def shape_post():
    rz=smooth(POST,4,True)
    a=np.arange(K)*math.tau/K
    r,z=rz.T
    # Low-order asymmetry strengthens the recognisable pebble silhouette without
    # dents or wear. The precision shaft and detent stay perfectly round.
    ramp=np.clip((r-1.25)/1.55,0.,1.);spark=ramp*ramp*(3-2*ramp)
    organic=1+spark[:,None]*(.064*np.cos(3*a+.19)+.025*np.cos(2*a+.59)
                              +.014*np.sin(a-.24))
    x=r[:,None]*organic*np.cos(a)
    y=r[:,None]*organic*np.sin(a)*(.965+.035*(1.-spark[:,None]))
    zz=z[:,None]+spark[:,None]*(.043*np.sin(a+.21)+.025*np.cos(2*a))
    return np.stack(np.broadcast_arrays(x,y,zz),axis=-1)


def shape_collar():
    q=smooth(np.r_[BACK,BACK[:1]],4,True)[:-1]
    r,z=q.T;ang=np.arange(K)*math.tau/K
    return np.stack(np.broadcast_arrays(r[:,None]*np.cos(ang),r[:,None]*np.sin(ang),z[:,None]),axis=-1)


def shape_wing(sign):
    xyz=smooth(WING,5)
    p=np.c_[sign*xyz[:,0],np.zeros(len(xyz)),xyz[:,1]]
    t=np.gradient(p,axis=0);t/=np.linalg.norm(t,axis=1)[:,None]
    normal=np.c_[t[:,2],np.zeros(len(t)),-t[:,0]]
    phi=np.arange(32)*math.tau/32
    progress=np.linspace(0.,1.,len(p))
    wid=.45+.21*np.sin(math.pi*progress)-.148*progress**5
    thick=.116-.013*progress
    return p[:,None,:]+normal[:,None,:]*(thick[:,None,None]*np.cos(phi)[None,:,None])+\
        np.array((0.,1.,0.))[None,None,:]*(wid[:,None,None]*np.sin(phi)[None,:,None])


def rot(az,tilt):
    c,s=math.cos(az),math.sin(az);a,b=math.cos(tilt),math.sin(tilt)
    return np.array(((c,-s,0),(s,c,0),(0,0,1)))@np.array(((1,0,0),(0,a,-b),(0,b,a)))


def layout():
    form=(shape_post(),shape_collar(),shape_wing(1),shape_wing(-1))
    entries=[]
    for i,(az,tilt,x,y) in enumerate(((.74,1.39,-5.2,-1.4),(-1.93,1.16,5.15,2.0))):
        R=rot(az,tilt)
        depth=-min((a@R.T)[...,2].min() for a in form)
        C=np.array((x,y,depth))
        names=[f"H205 {i+1} {k}" for k in ("Pebble and post","Bored collar","Right ribbon spring","Left ribbon spring")]
        entries.append((R,C,list(zip(names,form))))
    return entries


def gold(name,rough,col):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    mat.diffuse_color=(*col,1)
    p=mat.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=mat.diffuse_color
    p.inputs["Metallic"].default_value=1.
    p.inputs["Roughness"].default_value=rough
    p.inputs["IOR"].default_value=1.48
    return mat


def object_mesh(name,v,pose,mats,part):
    jmax,n=v.shape[:2];faces=[];uv=[];slots=[]
    coords=v.reshape(-1,3).copy()
    closed=part==1
    for j in range(jmax if closed else jmax-1):
        k=(j+1)%jmax
        for i in range(n):
            l=(i+1)%n
            faces.append((j*n+i,j*n+l,k*n+l,k*n+i))
            w=j/(jmax if closed else jmax-1);z=(j+1)/(jmax if closed else jmax-1)
            uv.extend(((i/n,w),((i+1)/n,w),((i+1)/n,z),(i/n,z)))
            slots.append(1 if part==0 and min(v[j,:,2])>1.07 else 0)
    if not closed:
        for j in (0,jmax-1):
            tip=len(coords)
            centre=v[j].mean(0);coords=np.vstack((coords,centre))
            for i in range(n):
                l=(i+1)%n
                ids=(l,i) if j==0 else (i,l)
                faces.append((tip,j*n+ids[0],j*n+ids[1]))
                uv.extend(((.5,.5),(.5+.49*math.cos(ids[0]*math.tau/n),.5+.49*math.sin(ids[0]*math.tau/n)),
                           (.5+.49*math.cos(ids[1]*math.tau/n),.5+.49*math.sin(ids[1]*math.tau/n))))
                slots.append(1 if part==0 and j else 0)
    R,C=pose
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(((coords@R.T+C)*M).tolist(),[],faces)
    mesh.update()
    assert not mesh.validate(verbose=True)
    layer=mesh.uv_layers.new(name="Circumference / section")
    layer.data.foreach_set("uv",np.asarray(uv,dtype=np.float32).ravel())
    mesh.materials.append(mats[0])
    if part==0:mesh.materials.append(mats[1])
    mesh.polygons.foreach_set("material_index",np.array(slots,dtype=np.int32))
    for f in mesh.polygons:f.use_smooth=True
    ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob)
    return ob


def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    marker=out.parent/".gitignore"
    if not marker.exists():
        with marker.open("x",encoding="ascii") as f:f.write("*\n")
    assert marker.read_text(encoding="utf8").strip()=="*"
    out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    bright=gold("Soft polished warm gold",.19,(.82,.554,.304))
    satin=gold("Soft satin warm gold",.322,(.82,.554,.304))
    for R,C,entries in layout():
        for i,(name,points) in enumerate(entries):
            ob=object_mesh(name,points,(R,C),(bright,satin),i)
            if i==0:
                ob["reference_urls"]="\n".join(REFS)
                ob["design"]="Original softly triangular pebble dome; annular post detent, open bored clutch and paired curled returns."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_extras=True,export_image_format="AUTO",export_tangents=True)
    print("H205 BUILD COMPLETE",out,flush=True)


def glb_check(path):
    with path.open("rb") as f:
        m,v,total,n,type_=struct.unpack("<4sIIII",f.read(20))
        assert (m,v,total,type_)==(b"glTF",2,path.stat().st_size,0x4e4f534a)
        d=json.loads(f.read(n))
    assert all("uri" not in b for b in d["buffers"])
    assert len(d["materials"])==2
    for m in d["materials"]:
        p=m["pbrMetallicRoughness"]
        c=p["baseColorFactor"]
        assert c[0]>c[1]>c[2] and p.get("metallicFactor",1)>=.995
        assert .17<p["roughnessFactor"]<.34


def load(out,mode):
    p=out/(ASSET+"."+mode)
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:
        glb_check(p)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
    return bpy.context.scene


def unpack(o,R,C,mode,part):
    b=bmesh.new()
    try:
        b.from_mesh(o.data);b.transform(o.matrix_world)
        raw=sum(not e.is_manifold for e in b.edges)
        if raw and mode=="glb":
            bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1e-8)
        bad=sum(not e.is_manifold for e in b.edges)
        small=sum(f.calc_area()<2e-14 for f in b.faces)
        volume=b.calc_volume(signed=True)
        assert not bad and not small and volume>0 and o.data.uv_layers,(o.name,bad,small,volume)
        assert len(o.data.materials)==(2 if part==0 else 1)
        xyz=np.array([tuple(v.co) for v in b.verts])/M
        for v,pos in zip(b.verts,(xyz-C)@R):
            v.co=Vector(pos*M)
        b.normal_update()
        return BVHTree.FromBMesh(b),raw,volume/M**3,(xyz-C)@R
    finally:
        b.free()


def hit(tree,p,d,l):
    v,_,_,_=tree.ray_cast(Vector(np.array(p)*M),Vector(d),l*M)
    return None if v is None else np.array(v)/M


def audit(out,mode):
    s=load(out,mode);desc=[]
    assert len(s.objects)==8 and all(o.type=="MESH" for o in s.objects)
    for R,C,parts in layout():
        got=[unpack(s.objects[n],R,C,mode,i) for i,(n,_) in enumerate(parts)]
        head,collar,right,left=[x[0] for x in got]
        assert not head.overlap(collar) and not head.overlap(right) and not head.overlap(left)
        assert collar.overlap(right) and collar.overlap(left),"Missing stamped wing roots"
        assert not right.overlap(left)
        probes=[]
        angles=np.arange(56)*math.tau/56
        for z in (-8.93,-8.72,-8.12,-7.06,-6.91,-3.0):
            ins=[]
            for a in angles:
                d=(math.cos(a),math.sin(a),0.)
                r=hit(head,(1.2*d[0],1.2*d[1],z),(-d[0],-d[1],0),1.3)
                assert r is not None
                ins.append(np.linalg.norm(r[:2]))
            probes.append((z,min(ins),max(ins)))
        assert .342<probes[2][1]<.349 and .398<probes[-1][1]<.405
        lips=[]
        for z in (-7.14,-7.0,-6.94,-6.87,-6.735):
            v=[]
            for a in angles:
                d=(math.cos(a),math.sin(a),0.)
                p=hit(collar,(0,0,z),d,1.2)
                assert p is not None
                v.append(np.linalg.norm(p[:2]))
            lips.append(min(v))
        assert .445<min(lips)<.453 and min(lips)-probes[-1][2]>.040
        opening=0
        for r in (0,.20,.39):
            for a in ([0] if r==0 else angles):
                x,y=r*math.cos(a),r*math.sin(a)
                assert hit(collar,(x,y,-7.7),(0,0,1),1.5) is None
                opening+=1
        gaps=[]
        for section in got[-2:]:
            pts=section[3]
            dist=np.linalg.norm(pts[:,:2],axis=1)
            j=np.argmin(dist)
            assert -.49<pts[j,2]+7.95<.01
            assert .350<dist[j]<.397
            gaps.append((float(pts[j,2]),float(dist[j])))
        assert all(probes[2][2]+.015 < x[1] < probes[-1][1]-.010 for x in gaps)
        desc.append(dict(parts=4,raw_open=sum(x[1] for x in got),
                         solid_volume_mm3=[x[2] for x in got],bore_through_rays=opening,
                         smallest_bore_diameter_mm=float(2*min(lips)),full_post_diameter_mm=float(2*probes[-1][2]),
                         groove_diameter_mm=float(2*probes[2][1]),lip_radial_clearance_mm=float(min(lips)-probes[-1][2]),
                         detent_tip_positions_mm=gaps,shaft_and_collar_rays=(6+5)*len(angles)))
    result=dict(mode=mode,version=bpy.app.version_string,matched_pair=desc,
                caveat="Visible geometry and static assembly only; no spring elasticity, comfort, skin safety, or alloy claims.")
    # Format first so failures never leave a partially written receipt.
    # The first r01 run left a partial legacy audit-blend.json. Preserve it and
    # write a clearly named valid receipt next to it rather than replacing it.
    payload=json.dumps(result,indent=2,allow_nan=False)
    path=out/("audit-"+mode+".json")
    if path.exists():
        try:
            existing=json.loads(path.read_text(encoding="utf8"))
        except json.JSONDecodeError:
            existing=None
        if not isinstance(existing,dict) or existing.get("mode")!=mode or not existing.get("matched_pair"):
            path=out/("audit-"+mode+"-verified.json")
    if not path.exists():
        with path.open("x",encoding="utf8") as f:f.write(payload+"\n")
    print("H205 AUDIT PASS",json.dumps(result,allow_nan=False),"receipt",path,flush=True)


def aim(obj,point):
    obj.rotation_euler=(Vector(point)-obj.location).to_track_quat("-Z","Y").to_euler()


def render(out,mode,view,size,samples):
    dest=out/(f"{mode}-{view}-{size}.png")
    if dest.exists():raise FileExistsError(dest)
    scene=load(out,mode)
    if view=="detail":
        # Separate the open back along its accepted shaft, then lower the
        # detached backing as one unit onto the table. Not persisted into files.
        R,_,parts=layout()[0]
        names=[n for n,_ in parts[1:]]
        delta=R@np.array((0,0,-4.45))
        zmin=min((o.matrix_world@v.co).z/M for name in names for o in (scene.objects[name],) for v in o.data.vertices)
        delta[2]=-zmin
        for name in names:scene.objects[name].location+=Vector(delta*M)
    bpy.ops.mesh.primitive_plane_add(size=1,location=(0,0,-.000022))
    stage=bpy.data.materials.new("Studio only / warm cocoa plum")
    stage.use_nodes=True;n=stage.node_tree.nodes;l=stage.node_tree.links
    p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.105,.058,.073,1)
    p.inputs["Roughness"].default_value=.92
    tex=n.new("ShaderNodeTexNoise");tex.inputs["Scale"].default_value=6300.;tex.inputs["Detail"].default_value=1.4
    coords=n.new("ShaderNodeTexCoord");l.new(coords.outputs["Object"],tex.inputs["Vector"])
    normal=n.new("ShaderNodeBump");normal.inputs["Strength"].default_value=.13;normal.inputs["Distance"].default_value=.000034
    l.new(tex.outputs["Fac"],normal.inputs["Height"]);l.new(normal.outputs["Normal"],p.inputs["Normal"])
    bpy.context.object.data.materials.append(stage)
    for lab,pos,energy,a,b,c in (
        ("Oblique soft key",(-.035,-.066,.060),.74,.044,.089,(1.,.965,.9)),
        ("Slim curved edge highlight",(.057,-.006,.026),.31,.023,.077,(.88,.95,1.)),
        ("Soft warm bounce",(-.010,.048,.035),.25,.064,.04,(1.,.947,.895)),
    ):
        d=bpy.data.lights.new(lab,"AREA");d.shape="RECTANGLE";d.energy=energy
        d.size=a;d.size_y=b;d.color=c
        o=bpy.data.objects.new(lab,d);scene.collection.objects.link(o)
        o.location=pos;aim(o,(0,0,.003))
    world=bpy.data.worlds.new("Studio only / reflection fill")
    scene.world=world;world.use_nodes=True
    b=world.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.48,.46,.45,1)
    b.inputs["Strength"].default_value=.14
    d=bpy.data.cameras.new("Studio only / camera");cam=bpy.data.objects.new("Studio only / camera",d)
    scene.collection.objects.link(cam);scene.camera=cam
    d.type="ORTHO";d.clip_start=.00015;d.clip_end=2
    if view=="hero":
        cam.location=(.030,-.038,.045);aim(cam,(.000,0,.002));d.ortho_scale=.0315
    else:
        cam.location=(.014,-.036,.037);aim(cam,(-.004,.0015,.002));d.ortho_scale=.0225
    scene.render.engine="CYCLES"
    prefs=bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type="OPTIX";prefs.refresh_devices()
    for x in prefs.devices:x.use=x.type=="OPTIX" and "RTX" in x.name
    assert any(x.use for x in prefs.devices)
    scene.cycles.device="GPU";scene.cycles.samples=samples
    scene.cycles.use_denoising=True;scene.cycles.denoiser="OPENIMAGEDENOISE"
    scene.cycles.adaptive_threshold=.008
    scene.view_settings.view_transform="AgX"
    scene.render.resolution_x=size;scene.render.resolution_y=3*size//4
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGB"
    scene.render.filepath=str(dest)
    bpy.ops.render.render(write_still=True)
    print("H205 RENDER COMPLETE",dest,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail"),nargs="?")
    p.add_argument("--project",type=Path,default=Path.cwd())
    p.add_argument("--rev",default="r01")
    p.add_argument("--size",type=int,default=1920)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert re.fullmatch(r"r[0-9]{2,3}",a.rev) and int(a.rev[1:])>0
    assert (a.project/"DOT_TASK.md").is_file()
    out=a.project.resolve()/"assets"/"Studio"/ASSET/a.rev
    if a.task=="build":
        assert a.mode is a.view is None
        build(out)
    elif a.task=="audit":
        assert a.mode and not a.view
        audit(out,a.mode)
    else:
        assert a.mode and a.view and 480<=a.size<=4096 and 8<=a.samples<=256
        render(out,a.mode,a.view,a.size,a.samples)
