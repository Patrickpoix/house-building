"""H207 / Fog Alder, original warm gold and sage enamel leaf brooch.
Blender after --: build | audit blend|glb | render blend|glb hero|detail
[--project PATH] [--rev r01] [--size 1920] [--samples 64].
The hero uses the enamel face. Detail flips the assembly in memory to reveal
the wearable hinge, pin and guarded C-keeper without saving the staging pose.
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

ASSET="H207"
N=144
MM=.001
AX=np.arange(N)*math.tau/N
SUFFIX=("Gold canvas","Pale sage enamel","Raised gold midrib","Hinge lug low",
        "Hinge lug high","Moving eye","Hinge axle","Pin needle","C keeper")
REFS=("https://www.tiffany.com/jewelry/brooches/palomas-olive-leaf-18k-yellow-gold-brooches-75643829.html",
      "https://www.ottofrei.com/products/sterling-silver-pin-backs",
      "https://www.riogrande.com/product/sterling-silver-pin-catch/630191GP/")
HINGEX=-10.8
CZ=1.39


def profile(knots,steps=4,closed=False):
    if closed:knots=tuple(knots)+(knots[0],)
    return np.array([np.array(a)*(1-t)+np.array(b)*t for a,b in zip(knots[:-1],knots[1:])
                     for t in np.linspace(0,1,steps,endpoint=False)]+([] if closed else [knots[-1]]))


def leaf_xy(r,theta):
    # Avoid both a perfect ellipse and a copy of a branch. Off-centre camber
    # at the tip and broad shoulders draw a single recognisable modern leaf.
    x=18.7*r*np.cos(theta)
    y=8.67*r*np.sin(theta)*(.92+.19*np.cos(theta)-.145*np.cos(2*theta))
    y+=1.10*(x/18.7)**2+.51*(x/18.7)
    return x,y


def warp(x,y):
    return .055*(x/18.7)+.18*(y/9.6)**2-.093*x*y/174.


def leaf_geom(section,enamel=False):
    rr,z=section.T
    x,y=leaf_xy(rr[:,None],AX)
    spine=.108*np.exp(-((y-(1.10*(x/18.7)**2+.51*(x/18.7)))/1.48)**2)
    spine*=np.maximum(0,1-(x/16.6)**2)
    z=z[:,None]+warp(x,y)+(spine*np.clip((z[:,None]-2.99)/.19,0,1) if enamel else 0.)
    return np.stack(np.broadcast_arrays(x,y,z),axis=-1)


BODY=(
    (.025,2.095),(.26,2.10),(.51,2.12),(.72,2.15),(.86,2.19),(.945,2.21),
    (.975,2.255),(.993,2.36),(1.,2.50),(.996,2.67),(.982,2.86),(.963,3.05),
    (.938,3.21),(.911,3.27),(.891,3.235),(.877,3.151),(.872,3.067),(.859,3.00),
    (.79,2.97),(.63,2.95),(.38,2.94),(.15,2.94),(.025,2.94),
)
PANEL=(
    (.025,2.91),(.37,2.91),(.63,2.92),(.77,2.925),(.838,2.941),(.862,2.971),
    (.875,3.017),(.880,3.077),(.875,3.133),(.863,3.176),(.83,3.209),
    (.73,3.224),(.57,3.236),(.34,3.221),(.17,3.205),(.025,3.205),
)


def midrib():
    s=np.linspace(0,1,82);x=-14.6+28.25*s
    y=1.10*(x/18.7)**2+.51*(x/18.7)+.23*np.sin(math.pi*s)
    z=3.248+warp(x,y)+.075*np.sin(math.pi*s)
    rad=.043+.167*np.sin(math.pi*s)**.72
    c=np.c_[x,y,z];t=np.gradient(c,axis=0);t/=np.linalg.norm(t,axis=1)[:,None]
    side=np.cross(np.array((0,0,1.)),t);side/=np.linalg.norm(side,axis=1)[:,None]
    top=np.cross(t,side)
    a=np.arange(32)*math.tau/32
    return c[:,None,:]+rad[:,None,None]*(np.cos(a)[None,:,None]*side[:,None,:]+np.sin(a)[None,:,None]*top[:,None,:])


def round_axis(knots,column,base,closed=False):
    path=profile(knots,3,closed);r,k=path.T
    c=np.cos(AX)*r[:,None];s=np.sin(AX)*r[:,None];z=np.broadcast_to(k[:,None],c.shape)
    coords=np.stack((c,-s,z),axis=-1)[...,[0,2,1]] if column=="y" else np.stack((z,c,s),axis=-1)
    return coords+np.array(base)


def bearing(low,hi,r):
    return round_axis((
        (.49,low),(.61,low),(r-.09,low),(r,low+.085),(r,hi-.085),
        (r-.09,hi),(.61,hi),(.49,hi),(.442,hi-.082),(.442,low+.082)
    ),"y",(HINGEX,0,CZ),True)


def axle():
    return round_axis(((.175,-1.62),(.35,-1.59),(.390,-1.50),(.390,1.50),(.35,1.59),(.175,1.62)),
                      "y",(HINGEX,0,CZ))


def pin():
    return round_axis(((.16,-10.32),(.295,-10.275),(.368,-10.15),(.368,-8.3),(.368,9.84),
                      (.346,10.70),(.281,11.27),(.184,11.72),(.081,12.03),(.023,12.23)),
                      "x",(0,0,CZ))


def keeper():
    # Machined C end has a true aperture at +Y plus a 0.68-mm nose overhang.
    # Moving loose spring steel is not part of this model.
    arc=np.linspace(.879,math.tau-.879,106)
    a=np.r_[arc,arc[::-1]]
    rr=np.r_[np.full(len(arc),.945),np.full(len(arc),.525)]
    tx=np.array((9.26,9.34,9.45,9.69,11.52,12.51,12.82,12.905,12.92))
    swell=np.array((.84,.925,.984,1.,1.,1.,.985,.919,.84))
    y=np.cos(a)[None,:]*(.735+(rr[None,:]-.735)*swell[:,None])
    z=CZ+np.sin(a)[None,:]*(.735+(rr[None,:]-.735)*swell[:,None])
    return np.stack(np.broadcast_arrays(tx[:,None],y,z),axis=-1)


def positions():
    return (
        leaf_geom(profile(BODY,4)),
        leaf_geom(profile(PANEL,4),True),
        midrib(),bearing(-1.38,-.59,.975),bearing(.59,1.38,.975),bearing(-.48,.48,.686),
        axle(),pin(),keeper(),
    )


def make_mat(name,col,rough,metal,coat=0.):
    m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*col,1)
    p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=m.diffuse_color
    p.inputs["Metallic"].default_value=metal
    p.inputs["Roughness"].default_value=rough
    p.inputs["Coat Weight"].default_value=coat
    p.inputs["Coat Roughness"].default_value=.21
    return m


def mesh_obj(name,rings,style,mat):
    n=rings.shape[1];m=len(rings)
    f=[];uv=[];vertices=rings.reshape(-1,3)
    for a in range(m if style=="tube" else m-1):
        b=(a+1)%m
        for j in range(n):
            k=(j+1)%n
            face=(a*n+j,a*n+k,b*n+k,b*n+j)
            u0,u1=j/n,(j+1)/n
            uvs=((u0,a/m),(u1,a/m),(u1,(a+1)/m),(u0,(a+1)/m))
            f.append(face);uv.extend(uvs)
    if style=="keeper":
        for a in (0,m-1):
            ids=list(range(a*n,(a+1)*n))
            if a==0:ids.reverse()
            f.append(ids)
            for i in ids:
                _,y,z=vertices[i]
                uv.append((.5+.47*y,.5+.47*(z-CZ)))
    elif style=="solid":
        centres=np.array((rings[0].mean(0),rings[-1].mean(0)))
        vertices=np.vstack((vertices,centres))
        for j in range(n):
            k=(j+1)%n
            for a,seq in ((0,(k,j)),(m-1,(j,k))):
                f.append((m*n+int(a>0),a*n+seq[0],a*n+seq[1]))
                uv.append((.5,.5))
                for i in seq:uv.append((.5+.45*math.cos(i*math.tau/n),.5+.45*math.sin(i*math.tau/n)))
    me=bpy.data.meshes.new(name)
    me.from_pydata((vertices*MM).tolist(),[],f);me.update()
    assert not me.validate(verbose=True)
    lay=me.uv_layers.new(name="Arc / physical section")
    lay.data.foreach_set("uv",np.asarray(uv,dtype=np.float32).ravel())
    me.materials.append(mat)
    for p in me.polygons:p.use_smooth=(len(p.vertices)==4)
    ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob)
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
    g=make_mat("Warm polished gold",(.80,.526,.271),.24,1.)
    en=make_mat("Soft sage kiln enamel",(.205,.356,.263),.249,0.,.22)
    st=make_mat("Dark satin brass needle",(.636,.437,.284),.26,1.)
    for i,(label,p) in enumerate(zip(SUFFIX,positions())):
        style="keeper" if i==8 else "tube" if i in (3,4,5) else "solid"
        o=mesh_obj("H207 "+label,p,style,en if i==1 else st if i in (6,7) else g)
        if i==0:
            o["reference_urls"]="\n".join(REFS)
            o["design"]="Original Fog Alder leaf, enamel inlay, raised midrib, pinned hinge and C keeper."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_extras=True,export_image_format="AUTO",export_tangents=True)
    print("H207 BUILD COMPLETE",out,flush=True)


def header(path):
    with path.open("rb") as f:
        magic,v,total,length,kind=struct.unpack("<4sIIII",f.read(20))
        assert (magic,v,total,kind)==(b"glTF",2,path.stat().st_size,0x4e4f534a)
        d=json.loads(f.read(length))
    assert all("uri" not in x for x in d["buffers"]) and len(d["materials"])==3
    return d


def load(out,mode):
    p=out/(ASSET+"."+mode)
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:
        header(p);bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
    s=bpy.context.scene
    assert {o.name for o in s.objects}=={"H207 "+k for k in SUFFIX}
    return s


def geom(o,mode):
    b=bmesh.new()
    try:
        b.from_mesh(o.data);b.transform(o.matrix_world)
        raw=sum(not e.is_manifold for e in b.edges)
        if raw and mode=="glb":
            bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=7e-9)
        nonm=sum(not e.is_manifold for e in b.edges)
        deg=sum(p.calc_area()<5e-15 for p in b.faces)
        vol=b.calc_volume(signed=True)
        assert not nonm and not deg and vol>0 and o.data.uv_layers,(o.name,nonm,deg,vol)
        assert len(o.data.materials)==1
        xyz=np.array([tuple(v.co) for v in b.verts])/MM
        return BVHTree.FromBMesh(b),xyz,int(raw),float(vol/MM**3)
    finally:
        b.free()


def ray(tree,p,d,L):
    h,_,_,_=tree.ray_cast(Vector(np.array(p)*MM),Vector(d),L*MM)
    return None if h is None else np.asarray(h,dtype=np.float64)/MM


def audit(out,mode):
    s=load(out,mode)
    items=[geom(s.objects["H207 "+n],mode) for n in SUFFIX]
    body,enamel,vein,lug0,lug1,eye,axle0,pin0,catch=[x[0] for x in items]
    assert body.overlap(enamel) and enamel.overlap(vein),"Detached decorative pieces"
    assert body.overlap(lug0) and body.overlap(lug1) and body.overlap(catch),"Detached hardware mount"
    assert not body.overlap(pin0) and not body.overlap(eye)
    assert eye.overlap(pin0) and not pin0.overlap(catch)
    assert not axle0.overlap(eye) and not axle0.overlap(lug0) and not axle0.overlap(lug1)
    bore=[]
    for tree,y in ((lug0,-.98),(eye,0),(lug1,.98)):
        for a in np.arange(32)*math.tau/32:
            c,sn=math.cos(a),math.sin(a)
            v=ray(tree,(HINGEX,y,CZ),(c,0,sn),.78)
            assert v is not None
            bore.append(math.hypot(v[0]-HINGEX,v[2]-CZ))
            v=ray(axle0,(HINGEX+.75*c,y,CZ+.75*sn),(-c,0,-sn),.8)
            assert v is not None
            assert .387<math.hypot(v[0]-HINGEX,v[2]-CZ)<.394
    assert .437<min(bore)<.447
    sleeve=0
    for x in (9.73,10.25,11.65):
        for a in np.linspace(1.02,math.tau-1.02,46):
            v=ray(catch,(x,0,CZ),(0,math.cos(a),math.sin(a)),.9)
            assert v is not None and .515<math.hypot(v[1],v[2]-CZ)<.545
            sleeve+=1
    for x in (9.76,10.91,12.50):
        for z in (-.335,-.26,-.13,0.,.13,.26,.335):
            assert ray(catch,(x,-.005,CZ+z),(0,1,0),1.52) is None
    guarded=float(items[-1][1][:,0].max()-items[-2][1][:,0].max())
    assert .60<guarded<.75
    result=dict(mode=mode,version=bpy.app.version_string,solid_parts=len(items),
                dimensions_mm=np.ptp(np.concatenate([x[1] for x in items]),axis=0).tolist(),
                raw_open_edges=sum(x[2] for x in items),part_volume_mm3=[x[3] for x in items],
                pivot_radial_probes=len(bore),pivot_bore_radius_min_mm=float(min(bore)),
                keeper_radial_probes=sleeve,open_slit_probes=21,nose_overhang_mm=guarded,
                limitation="Closed display geometry and keeper opening only. No wear, pinch, material elasticity or actuation claims.")
    target=out/("audit-"+mode+".json")
    data=json.dumps(result,indent=2,allow_nan=False)
    if not target.exists():
        with target.open("x",encoding="utf8") as f:f.write(data+"\n")
    print("H207 AUDIT PASS",data,flush=True)


def aim(o,at):
    o.rotation_euler=(Vector(at)-o.location).to_track_quat("-Z","Y").to_euler()


def render(out,mode,view,size,samples):
    dest=out/(f"{mode}-{view}-{size}.png")
    if dest.exists():raise FileExistsError(dest)
    s=load(out,mode)
    content=list(s.objects)
    if view=="detail":
        flip=Matrix.Rotation(math.pi,4,"X")
        for o in content:o.matrix_world=flip@o.matrix_world
    bpy.context.view_layer.update()
    z=min((o.matrix_world@v.co).z for o in content for v in o.data.vertices)
    for o in content:o.location.z-=z
    bpy.ops.mesh.primitive_plane_add(size=1,location=(0,0,-.000033))
    stage=bpy.data.materials.new("Studio only / deep oxblood charcoal")
    stage.use_nodes=True;tree=stage.node_tree;n=tree.nodes;l=tree.links
    p=n["Principled BSDF"];p.inputs["Base Color"].default_value=(.047,.021,.027,1)
    p.inputs["Roughness"].default_value=.94
    tex=n.new("ShaderNodeTexNoise");tex.inputs["Scale"].default_value=3800.
    uv=n.new("ShaderNodeTexCoord");l.new(uv.outputs["Object"],tex.inputs["Vector"])
    bump=n.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.10
    bump.inputs["Distance"].default_value=.000040
    l.new(tex.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    bpy.context.object.data.materials.append(stage)
    for lab,loc,energy,width,height,c in (
        ("Silk side key",(-.064,-.081,.081),1.41,.060,.13,(1.,.965,.9)),
        ("Thin cool return",(.069,-.028,.046),.67,.025,.082,(.90,.95,1.)),
        ("Small continuity bounce",(.006,.067,.049),.46,.055,.085,(1.,.95,.90)),
    ):
        d=bpy.data.lights.new(lab,"AREA");d.shape="RECTANGLE";d.energy=energy
        d.size=width;d.size_y=height;d.color=c
        o=bpy.data.objects.new(lab,d);s.collection.objects.link(o)
        o.location=loc;aim(o,(0,0,.002))
    world=bpy.data.worlds.new("Studio only / restrained reflection")
    world.use_nodes=True;s.world=world
    bg=world.node_tree.nodes["Background"];bg.inputs["Strength"].default_value=.095
    bg.inputs["Color"].default_value=(.42,.45,.49,1)
    d=bpy.data.cameras.new("Studio only camera");cam=bpy.data.objects.new("Studio only camera",d)
    s.collection.objects.link(cam);s.camera=cam
    d.type="ORTHO";d.clip_start=.0003;d.clip_end=4
    if view=="hero":
        cam.location=(.012,-.031,.075);aim(cam,(0,0,.0017));d.ortho_scale=.049
    else:
        cam.location=(.006,-.038,.044);aim(cam,(.0003,0,.002));d.ortho_scale=.037
    s.render.engine="CYCLES"
    prefs=bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type="OPTIX";prefs.refresh_devices()
    for x in prefs.devices:x.use=x.type=="OPTIX" and "RTX" in x.name
    assert any(x.use for x in prefs.devices)
    s.cycles.device="GPU";s.cycles.samples=samples
    s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008
    s.view_settings.view_transform="AgX"
    s.render.resolution_x=size;s.render.resolution_y=3*size//4
    s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dest);bpy.ops.render.render(write_still=True)
    print("H207 RENDER COMPLETE",dest,flush=True)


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
        assert not a.mode and not a.view
        build(out)
    elif a.task=="audit":
        assert a.mode and not a.view
        audit(out,a.mode)
    else:
        assert a.mode and a.view and 480<=a.size<=4096 and 8<=a.samples<=256
        render(out,a.mode,a.view,a.size,a.samples)
