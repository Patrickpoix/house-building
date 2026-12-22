"""H206 / Oat Ember, wrapped open cuff with an asymmetric taper, in warm gold.
Blender after --: build | audit blend|glb | render blend|glb hero|detail
[--project PATH] [--rev r01] [--size 1920] [--samples 64].
The cuff is one editable solid; external references are geometry/finish studies only.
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

ASSET="H206"
NAME="H206 Oat Ember open cuff"
N=2048
D=432
Q=112
MM=.001
REFS=(
    "https://www.miansai.com/products/singular-cuff-14k-yellow-gold-polished",
    "https://us.missoma.com/products/classic-cuff-bracelet-18ct-gold-plated-vermeil",
    "https://www.missoma.com/pages/cuff-bangle-size-guide",
)


def shape():
    # Both ends close to explicit poles. Eased envelopes create rounded ends
    # without either bead-like nodes or razor edges. Asymmetry is deliberately
    # very shallow and comes from a change in width and local roll, not noise.
    ta=.500;tb=math.tau-.530
    t=np.linspace(ta,tb,D+2)
    ax=32.*np.sin(t);ay=-27.*np.cos(t)
    tvec=np.c_[32*np.cos(t),27*np.sin(t),t*0]
    tvec/=np.linalg.norm(tvec,axis=1)[:,None]
    outward=np.c_[tvec[:,1],-tvec[:,0],t*0.]
    c=np.c_[ax,ay,.12*np.sin(t)+.15*np.cos(t)]
    arc=np.r_[0.,np.linalg.norm(np.diff(c,axis=0),axis=1).cumsum()]
    end=np.minimum(arc,arc[-1]-arc)
    u=np.clip(end/1.47,0,1)
    cap=np.sqrt(np.maximum(0,1-(1-u)**2))
    around=(.5-.5*np.cos(t))
    halfwidth=2.46+1.39*around+.19*np.sin(t+.35)*around
    thickness=1.12+.20*around+.04*np.cos(3*t)
    phi=np.arange(Q)*math.tau/Q
    sx=np.sign(np.cos(phi))*np.abs(np.cos(phi))**.80
    sy=np.sign(np.sin(phi))*np.abs(np.sin(phi))**.79
    shift=.017*np.sin(t*2+.1)+(3.5*math.pi/180)*np.sin(t-.53)
    x0=cap[:,None]*thickness[:,None]*sx[None,:]
    z0=cap[:,None]*halfwidth[:,None]*sy[None,:]
    R=x0*np.cos(shift[:,None])-z0*np.sin(shift[:,None])
    Z=x0*np.sin(shift[:,None])+z0*np.cos(shift[:,None])
    rings=c[:,None,:]+outward[:,None,:]*R[...,None]
    rings[...,2]+=Z
    rings[...,2]-=rings[...,2].min()
    return rings[1:-1],rings[0,0],rings[-1,0],arc


def image(path,px):
    data=np.ones((N,N,4),np.float32)
    data[:,:,:3]=px if px.ndim==3 else px[:,:,None]
    img=bpy.data.images.new(path.stem,width=N,height=N,alpha=True)
    img.colorspace_settings.name="Non-Color"
    img.pixels.foreach_set(data.ravel())
    img.filepath_raw=str(path);img.file_format="PNG"
    if path.exists():raise FileExistsError(path)
    img.save();img.pack();img.filepath="//textures/"+path.name
    return img


def pbr(out,arc):
    # Soft circumferential satin sheen on the wider exterior face. Edges and
    # inside get a real reflected highlight, not a colored strip or edge decal.
    q=(np.arange(N,dtype=np.float32)+.5)/N
    u,v=q[None,:],q[:,None]
    theta=math.tau*u
    outward=np.clip((np.cos(theta)-.18)/.61,0.,1.)
    window=outward*outward*(3-2*outward)
    end=np.minimum(v,1-v)
    e=np.clip((end-.006)/.055,0.,1.)
    w=window*e
    phases=math.tau*(169*u+.031*np.sin(math.tau*7*v))
    fine=np.sin(phases)
    wide=np.sin(math.tau*(73*u-2*v+.025*np.cos(v*81)))
    modulation=np.cos(math.tau*(11*u+9*v))
    base_rough=.178+.171*w+.018*fine*w+.012*wide*w+.006*modulation
    raised=(.000145*fine+.000073*wide)*w+.000022*modulation
    dy,dx=np.gradient(raised,float(arc[-1])/N,17./N)
    normal=np.stack((-dx,-dy,np.ones_like(dx)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1)[...,None]
    mat=bpy.data.materials.new("Warm gold with center satin")
    mat.use_nodes=True;mat.diffuse_color=(.83,.574,.315,1)
    tree=mat.node_tree
    p=tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=mat.diffuse_color
    p.inputs["Metallic"].default_value=1.
    p.inputs["IOR"].default_value=1.48
    for j,(key,px) in enumerate((("Roughness",base_rough),("Normal",.5+.5*normal))):
        t=tree.nodes.new("ShaderNodeTexImage");t.location=(-540,-265*j)
        t.image=image(out/"textures"/("H206_"+key+".png"),px)
        port=t.outputs["Color"]
        if key=="Normal":
            b=tree.nodes.new("ShaderNodeNormalMap");b.location=(-180,-270)
            tree.links.new(port,b.inputs["Color"])
            port=b.outputs["Normal"]
        tree.links.new(port,p.inputs[key])
    return mat


def generate(out):
    rings,start,end,arc=shape()
    m,n=rings.shape[:2]
    vertices=np.vstack((rings.reshape(-1,3),start,end))
    v=arc/arc[-1];f=[];uv=[]
    for a in range(m-1):
        for j in range(n):
            k=(j+1)%n
            # path tangent × section axial tangent = outward at phi=0.
            f.append((a*n+j,(a+1)*n+j,(a+1)*n+k,a*n+k))
            uv.extend(((j/n,v[a+1]),(j/n,v[a+2]),((j+1)/n,v[a+2]),((j+1)/n,v[a+1])))
    for j in range(n):
        k=(j+1)%n
        f.append((m*n,j,k))
        uv.extend((((j+.5)/n,0),(j/n,v[1]),((j+1)/n,v[1])))
        f.append((m*n+1,(m-1)*n+k,(m-1)*n+j))
        uv.extend((((j+.5)/n,1),((j+1)/n,v[-2]),(j/n,v[-2])))
    mesh=bpy.data.meshes.new(NAME+" solid")
    mesh.from_pydata((vertices*MM).tolist(),[],f);mesh.update()
    assert not mesh.validate(verbose=True)
    layer=mesh.uv_layers.new(name="True arc / shaped section")
    layer.data.foreach_set("uv",np.asarray(uv,dtype=np.float32).ravel())
    mesh.materials.append(pbr(out,arc))
    for poly in mesh.polygons:poly.use_smooth=True
    ob=bpy.data.objects.new(NAME,mesh);bpy.context.scene.collection.objects.link(ob)
    ob["reference_urls"]="\n".join(REFS)
    ob["description"]="Original asymmetrical open wearable cuff, rolled rim and slimmer shoulders. Sample fit only."
    bpy.context.view_layer.objects.active=ob;ob.select_set(True)


def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    m=out.parent/".gitignore"
    if not m.exists():
        with m.open("x",encoding="ascii") as f:f.write("*\n")
    assert m.read_text(encoding="utf8").strip()=="*"
    out.mkdir(exist_ok=False);(out/"textures").mkdir()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    generate(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_extras=True,export_image_format="AUTO",export_tangents=True)
    print("H206 BUILD COMPLETE",out,flush=True)


def glb_check(path):
    with path.open("rb") as f:
        magic,version,total,size,kind=struct.unpack("<4sIIII",f.read(20))
        assert (magic,version,total,kind)==(b"glTF",2,path.stat().st_size,0x4e4f534a)
        d=json.loads(f.read(size))
    m,=d["materials"];p=m["pbrMetallicRoughness"];col=p["baseColorFactor"]
    assert col[0]>col[1]>col[2] and p.get("metallicFactor",1)>=.99
    a=[m["normalTexture"]["index"],p["metallicRoughnessTexture"]["index"]]
    im=[d["images"][d["textures"][i]["source"]] for i in a]
    assert all("bufferView" in x and "uri" not in x for x in im)
    assert len({x["bufferView"] for x in im})==2
    assert all("uri" not in x for x in d["buffers"])


def load(out,mode):
    p=out/(ASSET+"."+mode)
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
        imgs=[i for i in bpy.data.images if i.source=="FILE"]
        assert len(imgs)==2 and all(i.packed_file and tuple(i.size)==(N,N) for i in imgs)
    else:
        glb_check(p);bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
    scene=bpy.context.scene
    o,=scene.objects
    assert o.type=="MESH" and len(o.data.materials)==1 and o.data.uv_layers
    return scene


def normalized_watch(points):
    # Test a declared rigid, smooth elliptical section, not a generic person.
    # First insert sideways via the open tips, then rotate in the interior.
    x,y=points[:,0],points[:,1]
    worst=[]
    for yy in np.linspace(-57.,0.,115):
        d=np.hypot(x/13.15,(y-yy)/22.40)
        worst.append(float(np.min(d)-1))
    for a in np.linspace(0.,math.pi/2,63):
        u=x*math.cos(a)+y*math.sin(a)
        v=-x*math.sin(a)+y*math.cos(a)
        worst.append(float(np.min(np.hypot(u/13.15,v/22.40))-1))
    return min(worst),len(worst)


def audit(out,mode):
    s=load(out,mode)
    o,=s.objects
    b=bmesh.new()
    try:
        b.from_mesh(o.data);b.transform(o.matrix_world)
        raw=sum(not e.is_manifold for e in b.edges)
        if raw and mode=="glb":
            bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1e-8)
        boundary=sum(not e.is_manifold for e in b.edges)
        degenerate=sum(f.calc_area()<1e-14 for f in b.faces)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        vol=b.calc_volume(signed=True)/MM**3
        xy=np.array([tuple(v.co) for v in b.verts])/MM
        assert len(xy)==D*Q+2 and chi==2 and not boundary and not degenerate and vol>0
        assert abs(xy[:,2].min())<=.001
        poses,ns=normalized_watch(xy)
        assert poses>.060
        tree=BVHTree.FromBMesh(b)
        rooms=[]
        for angle in np.linspace(.66,math.tau-.69,168):
            c,sin=math.cos(angle),math.sin(angle)
            for z in (3.0,3.9,4.8):
                hit,_,_,_=tree.ray_cast(Vector((0,0,z*MM)),Vector((sin,-c,0)),.042)
                assert hit is not None
                rooms.append(1000*math.hypot(hit.x,hit.y))
        # Portal remains genuinely open at neighbouring centre lines, not just
        # in a single midpoint whether or not the wrist proxy is considered.
        open_rays=0
        for x in (-10,-5,0,5,10):
            for z in (2.8,3.4,4.,4.6,5.2):
                hit,_,_,_=tree.ray_cast(Vector((x*MM,-.067,z*MM)),Vector((0,1,0)),.071)
                assert hit is None
                open_rays+=1
        ends=sorted(float(p[0]) for p in xy if p[1]<-21.9 and abs(p[0])>10.)
        gap=min(x for x in ends if x>0)-max(x for x in ends if x<0)
        assert 29.<gap<35.
        a=dict(mode=mode,app=bpy.app.version_string,dimensions_mm=np.ptp(xy,axis=0).tolist(),
               volume_mm3=vol,closed_shell_count=1,raw_open_edges=raw,zero_faces=degenerate,
               portal_width_at_front_mm=gap,portal_clear_rays=open_rays,inner_radius_min_mm=min(rooms),
               inner_radius_max_mm=max(rooms),interior_samples=len(rooms),
               proxy_axial_diameters_mm=[26.3,44.8],fit_poses=ns,
               limiting_sampled_clearance_fraction=poses,fit_type="rigid elliptical section only; finite pose and mesh vertex samples",
               caution="No physical fit, sizing, flexibility, manufacturing or skin-safety claim.")
    finally:
        b.free()
    proof=out/("audit-"+mode+".json")
    if not proof.exists():
        with proof.open("x",encoding="utf8") as f:json.dump(a,f,indent=2)
    print("H206 AUDIT PASS",json.dumps(a),flush=True)


def point(o,target):
    o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()


def render(out,mode,view,size,samples):
    dest=out/(f"{mode}-{view}-{size}.png")
    if dest.exists():raise FileExistsError(dest)
    s=load(out,mode)
    bpy.ops.mesh.primitive_plane_add(size=2,location=(0,0,-.00007))
    m=bpy.data.materials.new("Studio only / deep roasted plum")
    m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links
    p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.041,.019,.030,1)
    p.inputs["Roughness"].default_value=.94
    tex=n.new("ShaderNodeTexNoise");tex.inputs["Scale"].default_value=2800.
    tex.inputs["Detail"].default_value=1.
    uv=n.new("ShaderNodeTexCoord");l.new(uv.outputs["Object"],tex.inputs["Vector"])
    relief=n.new("ShaderNodeBump");relief.inputs["Strength"].default_value=.12
    relief.inputs["Distance"].default_value=.000069
    l.new(tex.outputs["Fac"],relief.inputs["Height"]);l.new(relief.outputs["Normal"],p.inputs["Normal"])
    bpy.context.object.data.materials.append(m)
    for lab,loc,target,w,h,power,c in (
        ("Oblique warm silk key",(-.10,-.11,.13),(0,0,.003),.103,.17,3.0,(1.,.953,.87)),
        ("Fine strip on returning lips",(.092,-.066,.057),(0,-.022,.003),.031,.118,1.10,(.93,.96,1.)),
        ("Low restrained broad continuity",(.04,.143,.089),(0,.015,.004),.101,.17,1.28,(1.,.974,.93)),
    ):
        lgt=bpy.data.lights.new(lab,"AREA");lgt.shape="RECTANGLE";lgt.energy=power
        lgt.size=w;lgt.size_y=h;lgt.color=c
        o=bpy.data.objects.new(lab,lgt);s.collection.objects.link(o)
        o.location=loc;point(o,target)
    world=bpy.data.worlds.new("Studio only / almost-black fill")
    world.use_nodes=True;s.world=world
    bg=world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value=(.44,.45,.5,1);bg.inputs["Strength"].default_value=.075
    d=bpy.data.cameras.new("Studio camera");o=bpy.data.objects.new("Studio camera",d)
    s.collection.objects.link(o);s.camera=o
    d.type="ORTHO";d.clip_start=.0003;d.clip_end=4.
    if view=="hero":
        o.location=(.028,-.078,.101);point(o,(0,0,.003));d.ortho_scale=.092
    else:
        o.location=(.019,-.091,.042);point(o,(0,-.024,.0042));d.ortho_scale=.047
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
    s.render.filepath=str(dest)
    bpy.ops.render.render(write_still=True)
    print("H206 RENDER COMPLETE",dest,flush=True)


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
