"""H208 / Dune tile, an original pair of glazed cufflinks with real pivot toggles.
Blender after --: build | audit blend|glb | render blend|glb hero|detail
--project PATH [--rev r01] [--size 1920] [--samples 64].
The two mirrored display objects are a single category, not separate colorways.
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
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import numpy as np

ASSET="H208"
N=120
A=np.arange(N)*math.tau/N
M=.001
ZP=1.72
NAMES=("Satin gold bezel","Ivory ceramic tile","Fork low","Fork high","Swiveling T bar","Hinge axle")
REFS=(
    "https://us.tateossian.com/products/spazio-square-cufflinks-in-yellow-gold-plated-with-white-mother-of-pearl",
    "https://www.neimanmarcus.com/p/tateossian-mens-square-mother-of-pearl-cufflinks-prod272100070",
)


def small_profile(samples,steps=4):
    # Linear interpolation segments preserve contact flats and finite lip radii.
    return np.r_[np.concatenate([np.linspace(a,b,steps,endpoint=False) for a,b in zip(samples,samples[1:])]),[samples[-1]]]


def tile_geom(front=False):
    f=(
        (.035,8.345),(.32,8.345),(.62,8.348),(.77,8.35),(.841,8.357),
        (.892,8.382),(.912,8.423),(.915,8.50),(.901,8.608),(.878,8.715),
        (.818,8.816),(.694,8.902),(.53,8.99),(.34,9.062),(.16,9.108),(.035,9.116),
    ) if front else (
        (.033,7.715),(.23,7.715),(.43,7.719),(.65,7.736),(.795,7.775),(.89,7.83),
        (.957,7.944),(.987,8.09),(1.,8.28),(.991,8.463),(.974,8.625),(.950,8.683),
        (.932,8.675),(.920,8.62),(.913,8.54),(.907,8.442),(.889,8.387),
        (.81,8.376),(.66,8.374),(.45,8.374),(.23,8.374),(.033,8.374),
    )
    r,z=small_profile(f).T
    c=np.cos(A);s=np.sin(A)
    r=r[:,None]
    x=6.54*r*np.sign(c)*np.abs(c)**.586
    y=6.05*r*np.sign(s)*np.abs(s)**.597
    # Light shaping creates a wide reflecting plateau without a globe pattern.
    warp=.044*r*r*np.sin(A-.33)
    x=x+(.035*r*y)
    lift=(.043*np.exp(-((y-.19*x+.56)/.79)**2)*
          np.maximum(0.,1.-(x/5.9)**2)*np.clip((z[:,None]-8.62)/.32,0,1)) if front else 0.
    return np.stack(np.broadcast_arrays(x,y,z[:,None]+warp+lift),axis=-1)


def hinge_lug(which):
    # True bore around X, then a tall integral vertical fork reaching the tile.
    # Negative and positive are two editable prongs; they do not touch the bar
    # when it rotates within the open inter-prong space.
    x0,x1=((-1.745,-1.006) if which<0 else (1.006,1.745))
    co,si=np.cos(A),np.sin(A)
    outer=np.where(si>=0,(np.abs(co/1.03)**5.4+np.abs(si/6.28)**5.4)**(-1/5.4),
                   (.995+.026*co))
    steps=((x0,.484,0.),(x0,.473,.13),(x0,.473,.86),
           (x0+.105,.474,1.),(x1-.105,.474,1.),(x1,.473,.86),(x1,.473,.13),
           (x1,.484,0.),(x1-.066,.444,0.),(x0+.066,.444,0.))
    x,r,k=np.array(steps).T
    radii=r[:,None]+k[:,None]*(outer-r[:,None])
    return np.stack(np.broadcast_arrays(x[:,None],radii*co,ZP+radii*si),axis=-1)


def toggle():
    # Closed oblong swivel with a real transverse pivot bore. Bound polished
    # ends are narrower than a cuff's length but longer than the fitted slot.
    x0,x1=-.878,.878
    co,si=np.cos(A),np.sin(A)
    outer=(np.abs(co/5.18)**3.72+np.abs(si/.975)**3.72)**(-1/3.72)
    steps=((x0,.492,0.),(x0,.488,.13),(x0,.488,.89),(-.706,.49,1.),(.706,.49,1.),
           (x1,.488,.89),(x1,.488,.13),(x1,.492,0.),(.799,.445,0.),(-.799,.445,0.))
    x,r,k=np.array(steps).T
    radii=r[:,None]+k[:,None]*(outer-r[:,None])
    return np.stack(np.broadcast_arrays(x[:,None],radii*co,ZP+radii*si),axis=-1)


def axle():
    knots=((.155,-1.99),(.41,-1.971),(.477,-1.92),(.478,-1.871),(.444,-1.827),
           (.422,-1.785),(.385,-1.758),(.385,1.758),(.422,1.785),(.444,1.827),
           (.478,1.871),(.477,1.92),(.41,1.971),(.155,1.99))
    r,x=small_profile(knots).T
    return np.stack(np.broadcast_arrays(x[:,None],r[:,None]*np.cos(A),ZP+r[:,None]*np.sin(A)),axis=-1)


def parts():
    return tile_geom(),tile_geom(True),hinge_lug(-1),hinge_lug(1),toggle(),axle()


def rz(az):
    c,s=math.cos(az),math.sin(az)
    return np.array(((c,-s,0),(s,c,0),(0,0,1)))


def rx(an):
    c,s=math.cos(an),math.sin(an)
    return np.array(((1,0,0),(0,c,-s),(0,s,c)))


def poses():
    rings=parts()
    out=[]
    for a,t,x,y in ((.21,.10,-8.5,-.89),(-.42,2.16,8.5,1.90)):
        R=rz(a)@rx(t)
        zz=-min((p@R.T)[...,2].min() for p in rings)
        out.append((R,np.array((x,y,zz))))
    return out


def mat(label,col,rough,m,coat=0.):
    a=bpy.data.materials.new(label);a.use_nodes=True
    a.diffuse_color=(*col,1)
    p=a.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=a.diffuse_color
    p.inputs["Metallic"].default_value=m
    p.inputs["Roughness"].default_value=rough
    p.inputs["Coat Weight"].default_value=coat
    p.inputs["Coat Roughness"].default_value=.22
    return a


def mesh(name,rings,ring,pose,material):
    n=rings.shape[1];p=len(rings)
    f=[];uv=[]
    for i in range(p if ring else p-1):
        q=(i+1)%p
        for j in range(n):
            k=(j+1)%n
            f.append((i*n+j,i*n+k,q*n+k,q*n+j))
            uv.extend(((j/n,i/p),((j+1)/n,i/p),((j+1)/n,(i+1)/p),(j/n,(i+1)/p)))
    verts=rings.reshape(-1,3)
    if not ring:
        verts=np.vstack((verts,rings[0].mean(0),rings[-1].mean(0)))
        for i in (0,p-1):
            for j in range(n):
                k=(j+1)%n;seq=(k,j) if i==0 else (j,k)
                f.append((p*n+int(i>0),i*n+seq[0],i*n+seq[1]))
                uv.append((.5,.5))
                for a in seq:uv.append((.5+.46*math.cos(a*math.tau/n),.5+.46*math.sin(a*math.tau/n)))
    R,C=pose
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(((verts@R.T+C)*M).tolist(),[],f);mesh.update()
    assert not mesh.validate(verbose=True)
    layer=mesh.uv_layers.new(name="Surface arc / physical section")
    layer.data.foreach_set("uv",np.array(uv,dtype=np.float32).ravel())
    mesh.materials.append(material)
    for x in mesh.polygons:x.use_smooth=True
    o=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(o)
    return o


def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    marker=out.parent/".gitignore"
    if not marker.exists():
        with marker.open("x",encoding="ascii") as f:f.write("*\n")
    assert marker.read_text(encoding="utf8").strip()=="*"
    out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    gold=mat("Warm satin gold",(.81,.548,.301),.221,1.)
    ivory=mat("Oat ivory satin glaze",(.668,.570,.432),.33,0.,.17)
    for j,pose in enumerate(poses(),start=1):
        for i,(tail,p) in enumerate(zip(NAMES,parts())):
            o=mesh(f"H208 {j} {tail}",p,i in (2,3,4),pose,ivory if i==1 else gold)
            if i==0:
                o["reference_urls"]="\n".join(REFS)
                o["design_note"]="Original softened tile, unlettered warm ivory glaze, real bored fork and swivel toggle."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_extras=True,export_image_format="AUTO",export_tangents=True)
    print("H208 BUILD COMPLETE",out,flush=True)


def check_glb(path):
    with path.open("rb") as f:
        magic,v,length,count,t=struct.unpack("<4sIIII",f.read(20))
        assert (magic,v,length,t)==(b"glTF",2,path.stat().st_size,0x4e4f534a)
        data=json.loads(f.read(count))
    assert len(data["materials"])==2 and all("uri" not in x for x in data["buffers"])
    p=[i["pbrMetallicRoughness"] for i in data["materials"]]
    assert sorted(x.get("metallicFactor",1) for x in p)==[0,1]


def load(out,mode):
    p=out/(ASSET+"."+mode)
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:
        check_glb(p);bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
    s=bpy.context.scene
    assert {o.name for o in s.objects}=={f"H208 {i} {k}" for i in (1,2) for k in NAMES}
    return s


def unpack(ob,pose,mode):
    b=bmesh.new();R,C=pose
    try:
        b.from_mesh(ob.data);b.transform(ob.matrix_world)
        raw=sum(not e.is_manifold for e in b.edges)
        if raw and mode=="glb":
            bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=9e-9)
        broken=sum(not e.is_manifold for e in b.edges)
        flat=sum(f.calc_area()<3e-15 for f in b.faces)
        vol=b.calc_volume(signed=True)/M**3
        assert not broken and not flat and vol>0 and ob.data.uv_layers,(ob.name,broken,flat,vol)
        p=(np.array([tuple(v.co) for v in b.verts])/M-C)@R
        for v,q in zip(b.verts,p):v.co=Vector(q*M)
        b.normal_update()
        return BVHTree.FromBMesh(b),p,int(raw),float(vol)
    finally:
        b.free()


def ray(tree,xy,dirn,distance):
    v,_,_,_=tree.ray_cast(Vector(np.asarray(xy)*M),Vector(dirn),distance*M)
    return None if v is None else np.asarray(v,dtype=np.float64)/M


def audit(out,mode):
    scene=load(out,mode);proofs=[]
    for j,pose in enumerate(poses(),start=1):
        bl,cer,low,hi,bar,shaft=[unpack(scene.objects[f"H208 {j} {x}"],pose,mode) for x in NAMES]
        assert bl[0].overlap(cer[0]) and bl[0].overlap(low[0]) and bl[0].overlap(hi[0])
        assert not any(bar[0].overlap(x[0]) for x in (low,hi,shaft,bl))
        assert not shaft[0].overlap(low[0]) and not shaft[0].overlap(hi[0])
        bore=[];shaft_r=[]
        for tr,x in ((low[0],-1.27),(bar[0],0.),(hi[0],1.27)):
            for angle in np.arange(40)*math.tau/40:
                c,s=math.cos(angle),math.sin(angle)
                h=ray(tr,(x,0,ZP),(0,c,s),.83)
                assert h is not None
                bore.append(math.hypot(h[1],h[2]-ZP))
                h=ray(shaft[0],(x,.75*c,ZP+.75*s),(0,-c,-s),.80)
                assert h is not None
                shaft_r.append(math.hypot(h[1],h[2]-ZP))
        assert min(bore)-max(shaft_r)>.054
        inline=(bar[1]-np.array((0,0,ZP)))@rx(math.pi/2).T+np.array((0,0,ZP))
        across=float(np.ptp(bar[1][:,1]))
        aperture=(4.32,7.1)
        headroom=[]
        for a in np.linspace(0,math.pi/2,91):
            test=(bar[1]-np.array((0,0,ZP)))@rx(a).T+np.array((0,0,ZP))
            headroom.append(float(bl[1][:,2].min()-test[:,2].max()))
        gap=min(float(-low[1][:,0].max()-abs(bar[1][:,0]).max()),
                float(hi[1][:,0].min()-abs(bar[1][:,0]).max()))
        assert gap>.10 and min(headroom)>.73
        hardware=np.concatenate((inline,low[1],hi[1],shaft[1]))
        # Slot witness has a capsule-like axial opening; the hardware envelope
        # is well inside its rectangular centre under the exact 90° insertion pose.
        span=np.ptp(hardware[:,:2],axis=0)
        assert span[0]<aperture[0]-.20 and span[1]<aperture[1]-.20
        assert across>aperture[1]+2.5
        pp=(bl,cer,low,hi,bar,shaft)
        proofs.append(dict(parts=6,parts_volume_mm3=[x[3] for x in pp],
                           raw_open_edges=sum(x[2] for x in pp),hinge_radial_probes=len(bore),
                           min_pivot_clear_mm=float(min(bore)-max(shaft_r)),rotation_pose_count=len(headroom),
                           min_axial_tip_to_bezel_mm=min(headroom),each_axial_fork_clear_mm=gap,
                           aligned_hardware_footprint_xy_mm=span.tolist(),
                           transverse_toggle_length_mm=across,reference_slot_mm=aperture))
    desc=dict(mode=mode,app=bpy.app.version_string,pair=proofs,
              caveat="Static true-bore check, rigid rotary envelope and ideal flat reference slot only. No fabric strain, spring behavior or alloy claim.")
    data=json.dumps(desc,indent=2,allow_nan=False)
    path=out/("audit-"+mode+".json")
    if not path.exists():
        with path.open("x",encoding="utf8") as f:f.write(data+"\n")
    print("H208 AUDIT PASS",data,flush=True)


def aim(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()


def render(out,mode,view,size,samples):
    t=out/(f"{mode}-{view}-{size}.png")
    if t.exists():raise FileExistsError(t)
    s=load(out,mode)
    if view=="detail":
        # Rotate the right T-bar alone to the insertion pose on its true X axis.
        # Set the back-display group back down on the tabletop in memory.
        R,C=poses()[1]
        P=Matrix.Translation(Vector(C*M))@Matrix(R.tolist()).to_4x4()
        pivot=Matrix.Translation(Vector((0,0,ZP*M)))
        bar=s.objects["H208 2 Swiveling T bar"]
        bar.matrix_world=P@pivot@Matrix.Rotation(math.pi/2,4,"X")@pivot.inverted()@P.inverted()@bar.matrix_world
        bpy.context.view_layer.update()
        grp=[s.objects["H208 2 "+n] for n in NAMES]
        zmin=min((o.matrix_world@v.co).z for o in grp for v in o.data.vertices)
        for o in grp:o.location.z-=zmin
    bpy.ops.mesh.primitive_plane_add(size=1.,location=(0,0,-.000030))
    stage=bpy.data.materials.new("Studio only / dark mulberry leather")
    stage.use_nodes=True;n=stage.node_tree.nodes;l=stage.node_tree.links
    p=n["Principled BSDF"];p.inputs["Base Color"].default_value=(.046,.024,.032,1.)
    p.inputs["Roughness"].default_value=.94
    uv=n.new("ShaderNodeTexCoord");tex=n.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value=4800.;tex.inputs["Detail"].default_value=1.2
    l.new(uv.outputs["Object"],tex.inputs["Vector"])
    b=n.new("ShaderNodeBump");b.inputs["Strength"].default_value=.15;b.inputs["Distance"].default_value=.00004
    l.new(tex.outputs["Fac"],b.inputs["Height"]);l.new(b.outputs["Normal"],p.inputs["Normal"])
    bpy.context.object.data.materials.append(stage)
    for lab,loc,e,a,b,c in (
        ("Oblique warm silk",(-.048,-.054,.076),.85,.056,.11,(1.,.958,.898)),
        ("Restrained silver strip",(.063,-.025,.044),.44,.021,.076,(.90,.95,1.)),
        ("Low warm return",(.012,.057,.035),.37,.041,.073,(1.,.95,.92)),
    ):
        d=bpy.data.lights.new(lab,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=a;d.size_y=b;d.color=c
        o=bpy.data.objects.new(lab,d);s.collection.objects.link(o);o.location=loc;aim(o,(0,0,.003))
    w=bpy.data.worlds.new("Studio only / restrained soft fill");w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.45,.46,.47,1)
    b.inputs["Strength"].default_value=.10
    d=bpy.data.cameras.new("Studio only camera");cam=bpy.data.objects.new("Studio only camera",d)
    s.collection.objects.link(cam);s.camera=cam;d.type="ORTHO";d.clip_start=.0002;d.clip_end=2
    if view=="hero":
        cam.location=(.019,-.033,.056);aim(cam,(0,0,.0045));d.ortho_scale=.043
    else:
        cam.location=(.035,-.026,.047);aim(cam,(.008,.001,.0038));d.ortho_scale=.027
    s.render.engine="CYCLES"
    p=bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type="OPTIX";p.refresh_devices()
    for x in p.devices:x.use=x.type=="OPTIX" and "RTX" in x.name
    assert any(x.use for x in p.devices)
    s.cycles.device="GPU";s.cycles.samples=samples
    s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE";s.cycles.adaptive_threshold=.008
    s.view_settings.view_transform="AgX"
    s.render.resolution_x=size;s.render.resolution_y=3*size//4
    s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(t);bpy.ops.render.render(write_still=True)
    print("H208 RENDER COMPLETE",t,flush=True)


if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("task",choices=("build","audit","render"))
    a.add_argument("mode",choices=("blend","glb"),nargs="?")
    a.add_argument("view",choices=("hero","detail"),nargs="?")
    a.add_argument("--project",type=Path,default=Path.cwd())
    a.add_argument("--rev",default="r01")
    a.add_argument("--size",type=int,default=1920)
    a.add_argument("--samples",type=int,default=64)
    p=a.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert re.fullmatch(r"r[0-9]{2,3}",p.rev) and int(p.rev[1:])>0
    assert (p.project/"DOT_TASK.md").is_file()
    out=p.project.resolve()/"assets"/"Studio"/ASSET/p.rev
    if p.task=="build":
        assert not p.mode and not p.view
        build(out)
    elif p.task=="audit":
        assert p.mode and not p.view
        audit(out,p.mode)
    else:
        assert p.mode and p.view and 480<=p.size<=4096 and 8<=p.samples<=256
        render(out,p.mode,p.view,p.size,p.samples)
