"""H203 / Low Sun, an original solid warm-gold annular ring.
Usage after Blender's --: build | audit blend|glb | render blend|glb hero|detail
Common options: --project PATH [--rev r01] [--size 1920] [--samples 64].
Standalone; does not load a ring cone or use a staged witness mesh.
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

ASSET="H203"
NAME="H203 Low Sun solid ring"
MM=.001
N=2048
DIV=384
REFS=(
    "https://www.brilliantearth.com/Beveled-Edge-Matte-4mm-Wedding-Ring-14K-Gold-BE2244M/",
    "https://mejuri.com/products/4mm-curve-band",
)

# Cross-section around one continuous solid. Bottom and top have minute flat lands;
# inside is a comfort-fit dome with eased entrances; outside is a separate camber.
# Consecutive handles are tangent through the visible lips, with custom weights.
PATH=(
    ((10.10,0.),(10.16,0.),(10.24,0.),(10.32,0.),7),
    ((10.32,0.),(10.50,0.),(10.64,.162),(10.72,.34),14),
    ((10.72,.34),(10.88,.696),(10.970,1.27),(10.97,1.87),23),
    ((10.97,1.87),(10.97,2.49),(10.870,3.04),(10.70,3.44),23),
    ((10.70,3.44),(10.604,3.665),(10.48,3.85),(10.20,3.85),14),
    ((10.20,3.85),(10.14,3.85),(10.05,3.85),(9.99,3.85),7),
    ((9.99,3.85),(9.76,3.85),(9.59,3.64),(9.48,3.34),15),
    ((9.48,3.34),(9.30,2.849),(9.22,2.36),(9.22,1.90),22),
    ((9.22,1.90),(9.22,1.44),(9.28,.874),(9.45,.48),22),
    ((9.45,.48),(9.589,.158),(9.82,0.),(10.10,0.),16),
)


def section():
    coords=[];labels=[]
    for i,(p0,p1,p2,p3,n) in enumerate(PATH):
        if PATH[(i+1)%len(PATH)][0] != p3:
            raise ValueError("open meridian")
        t=np.linspace(0,1,n,endpoint=False)[:,None]
        u=1-t
        coords.extend(u**3*np.array(p0)+3*u*u*t*np.array(p1)
                      +3*u*t*t*np.array(p2)+t**3*np.array(p3))
        labels.extend([2<=i<=3]*n)
    p=np.array(coords)
    edge=np.linalg.norm(np.roll(p,-1,axis=0)-p,axis=1)
    arc=np.r_[0.,edge.cumsum()]
    satin=np.nonzero(labels)[0]
    return p,arc,(satin[0],satin[-1]+1)


def image(path,pixels):
    if path.exists():
        raise FileExistsError(path)
    img=bpy.data.images.new(path.stem,width=N,height=N,alpha=True)
    img.colorspace_settings.name="Non-Color"
    rgba=np.ones((N,N,4),np.float32)
    rgba[:,:,:3]=pixels if pixels.ndim==3 else pixels[:,:,None]
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw=str(path);img.file_format="PNG"
    img.save();img.pack()
    img.filepath="//textures/"+path.name
    return img


def pbr(out,profile,distance,window):
    # Continuous machining finish around circumference. Matte shoulder region
    # fades to crisp polish at unequal upper/lower heights. No bevel decal,
    # scratches, wear, logos, plating seams or dirt.
    q=(np.arange(N,dtype=np.float32)+.5)/N
    u=q[None,:]
    v=q[:,None]
    ar=v*distance[-1]
    a,b=distance[window[0]],distance[window[1]]
    span_lo=np.clip((ar-a-.10)/.20,0.,1.)
    span_hi=np.clip((b-ar-.23)/.20,0.,1.)
    w=span_lo*span_lo*(3-2*span_lo)*span_hi*span_hi*(3-2*span_hi)
    tool=np.sin(math.tau*(211*v+0.031*np.sin(math.tau*13*u)))
    fine=np.sin(math.tau*(391*v+.014*np.cos(math.tau*29*u)))
    long=np.cos(math.tau*(13*u+5*v))*np.sin(math.tau*(7*u-11*v))
    rough=np.broadcast_to(.172+.173*w,(N,N)).copy()
    rough+=w*(.021*tool+.011*fine+.017*long)+(1-w)*.006*long
    micro=(.000105*tool+.000029*fine)*w + .000022*long
    dy,dx=np.gradient(micro,float(distance[-1])/N,math.tau*10.5/N)
    normal=np.stack((-dx,-dy,np.ones_like(dx)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1)[...,None]
    mat=bpy.data.materials.new("Satin and polished warm gold")
    mat.use_nodes=True
    mat.diffuse_color=(.83,.567,.291,1)
    graph=mat.node_tree
    p=graph.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=mat.diffuse_color
    p.inputs["Metallic"].default_value=1.
    p.inputs["IOR"].default_value=1.48
    for j,(slot,pix) in enumerate((("Roughness",rough),("Normal",normal*.5+.5))):
        n=graph.nodes.new("ShaderNodeTexImage")
        n.location=(-520,-270*j)
        n.image=image(out/"textures"/("H203_"+slot+".png"),pix)
        src=n.outputs["Color"]
        if slot=="Normal":
            tangent=graph.nodes.new("ShaderNodeNormalMap")
            tangent.location=(-195,-290);graph.links.new(src,tangent.inputs["Color"])
            src=tangent.outputs["Normal"]
        graph.links.new(src,p.inputs[slot])
    return mat


def body(out):
    profile,arc,window=section()
    vertices=[];faces=[];uv=[]
    v=arc/arc[-1];k=len(profile)
    a=np.arange(DIV)*math.tau/DIV
    cs=np.cos(a);sn=np.sin(a)
    for r,z in profile:
        vertices.extend(zip(r*MM*cs,r*MM*sn,np.full(DIV,z*MM)))
    for i in range(k):
        t=(i+1)%k
        for j in range(DIV):
            l=(j+1)%DIV
            faces.append((i*DIV+j,i*DIV+l,t*DIV+l,t*DIV+j))
            u0,u1=j/DIV,(j+1)/DIV
            uv.extend(((u0,v[i]),(u1,v[i]),(u1,v[i+1]),(u0,v[i+1])))
    mesh=bpy.data.meshes.new(NAME+" real annulus")
    mesh.from_pydata(vertices,[],faces);mesh.update()
    if mesh.validate(verbose=True):
        raise ValueError("Unexpected geometry repair")
    uvl=mesh.uv_layers.new(name="Circumference / meridian arc")
    uvl.data.foreach_set("uv",np.asarray(uv,dtype=np.float32).ravel())
    mesh.materials.append(pbr(out,profile,arc,window))
    for f in mesh.polygons:
        f.use_smooth=True
    obj=bpy.data.objects.new(NAME,mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj["reference_urls"]="\n".join(REFS)
    obj["design_note"]="Comfort-fit dome; modern warm satin face with asymmetric polished borders. No stamps or brand marks."
    obj["nominal_mm"]="Outer 21.94 × 21.94 × 3.85; narrowest bore 18.44"
    return obj


def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    marker=out.parent/".gitignore"
    if not marker.exists():
        with marker.open("x",encoding="ascii") as f:
            f.write("*\n")
    assert marker.read_text(encoding="utf8").strip()=="*"
    out.mkdir(exist_ok=False);(out/"textures").mkdir()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    obj=body(out)
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_extras=True,export_image_format="AUTO",export_tangents=True)
    print("H203 BUILD COMPLETE",out,flush=True)


def glb_info(path):
    with path.open("rb") as f:
        magic,version,total,count,kind=struct.unpack("<4sIIII",f.read(20))
        assert (magic,version,total,kind)==(b"glTF",2,path.stat().st_size,0x4e4f534a)
        d=json.loads(f.read(count))
    mat,=d["materials"];p=mat["pbrMetallicRoughness"]
    color=p["baseColorFactor"]
    assert len(color)==4 and color[0]>color[1]>color[2] and p.get("metallicFactor",1)>=.995
    used=[p["metallicRoughnessTexture"]["index"],mat["normalTexture"]["index"]]
    images=[d["images"][d["textures"][i]["source"]] for i in used]
    assert all("bufferView" in im and "uri" not in im for im in images)
    assert len({im["bufferView"] for im in images})==2
    assert all("uri" not in b for b in d["buffers"])
    return len(images)


def load(out,mode):
    path=out/(ASSET+"."+mode)
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
        files=[im for im in bpy.data.images if im.source=="FILE"]
        assert len(files)==2 and all(im.packed_file and tuple(im.size)==(N,N) for im in files)
        textures=2
    else:
        textures=glb_info(path)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(path),merge_vertices=True)
    o,=bpy.context.scene.objects
    assert o.type=="MESH" and o.data.uv_layers and len(o.data.materials)==1
    return o,textures


def audit(out,mode):
    ob,tex=load(out,mode)
    bm=bmesh.new()
    try:
        bm.from_mesh(ob.data);bm.transform(ob.matrix_world)
        raw=sum(not e.is_manifold for e in bm.edges)
        if raw and mode=="glb":
            bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=4e-9)
        boundary=sum(not e.is_manifold for e in bm.edges)
        zero=sum(f.calc_area()<1e-14 for f in bm.faces)
        v=bm.calc_volume(signed=True)
        euler=len(bm.verts)-len(bm.edges)+len(bm.faces)
        assert not boundary and not zero and euler==0 and 2e-7<v<6e-7
        xyz=np.array([tuple(x.co) for x in bm.verts])/MM
        span=np.ptp(xyz,axis=0)
        assert abs(xyz[:,2].min())<1e-5 and np.allclose(span,(21.94,21.94,3.85),atol=.008)
        bvh=BVHTree.FromBMesh(bm)
        xy=[(0.,0.)]+[(r*math.cos(t),r*math.sin(t))
                      for r in (3.,7.,9.10) for t in np.arange(72)*math.tau/72]
        for x,y in xy:
            loc,_,_,_=bvh.ray_cast(Vector((x*MM,y*MM,-.003)),Vector((0,0,1)),.014)
            assert loc is None,"Bore is blocked"
        contact=0
        for a in np.arange(96)*math.tau/96:
            c,s=math.cos(a),math.sin(a)
            for rr in (10.17,10.28):
                loc,_,_,_=bvh.ray_cast(Vector((rr*c*MM,rr*s*MM,-.001)),Vector((0,0,1)),.006)
                assert loc is not None and abs(loc.z)<1e-7
                contact+=1
        # Ray outward from axis at 96 azimuths across 11 axial slices, and once
        # inward per azimuth at the centre, to measure the actual comfort relief.
        inside={}
        out_radius=[]
        zs=(.12,.25,.55,.85,1.15,1.55,1.90,2.25,2.65,3.30,3.73)
        for z in zs:
            samples=[]
            for a in np.arange(96)*math.tau/96+math.pi/(2*DIV):
                c,s=math.cos(a),math.sin(a)
                loc,_,_,_=bvh.ray_cast(Vector((0,0,z*MM)),Vector((c,s,0)),.015)
                assert loc is not None
                samples.append(1000*math.hypot(loc.x,loc.y))
                if z==1.90:
                    wall,_,_,_=bvh.ray_cast(Vector((.014*c,.014*s,z*MM)),Vector((-c,-s,0)),.010)
                    assert wall is not None
                    out_radius.append(1000*math.hypot(wall.x,wall.y)-samples[-1])
            assert max(samples)-min(samples)<.002
            inside[z]=sum(samples)/len(samples)
        assert abs(inside[1.90]-.5*18.44)<.005
        assert min(inside[.12],inside[3.73])-inside[1.90]>.47
        assert min(out_radius)>1.735 and max(out_radius)<1.755
        r=dict(mode=mode,app=bpy.app.version_string,dimensions_mm=span.tolist(),solid_volume_mm3=v/MM**3,
               euler=euler,raw_open_edges=raw,open_edges_after_position_check=boundary,zero_area_faces=zero,
               texture_maps_embedded=tex,bore_pass_through_rays=len(xy),table_support_rays=contact,
               contact_sampling="96 azimuths at two base radii",comfort_radial_samples=96*len(zs),
               bore_diameter_by_plane_mm={z:2*a for z,a in inside.items()},
               centre_radial_wall_mm=[min(out_radius),max(out_radius)],
               limitation="Digital geometry only; not an alloy composition, fit, or wear guarantee.")
    finally:
        bm.free()
    receipt=out/("audit-"+mode+".json")
    if not receipt.exists():
        with receipt.open("x",encoding="utf8") as f:
            json.dump(r,f,indent=2)
    print("H203 AUDIT PASS",json.dumps(r),flush=True)


def point(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()


def render(out,mode,view,size,samples):
    dest=out/(f"{mode}-{view}-{size}.png")
    if dest.exists():
        raise FileExistsError(dest)
    load(out,mode)
    scene=bpy.context.scene
    bpy.ops.mesh.primitive_plane_add(size=.5,location=(0,0,-.000012))
    floor=bpy.data.materials.new("Studio only / soft ash stone")
    floor.use_nodes=True
    n=floor.node_tree.nodes["Principled BSDF"]
    n.inputs["Base Color"].default_value=(.505,.469,.415,1)
    n.inputs["Roughness"].default_value=.86
    bpy.context.object.data.materials.append(floor)
    for label,loc,power,sz,sy,tint in (
        ("Soft camber ribbon",(-.037,-.052,.062),.58,.033,.085,(1,.96,.91)),
        ("Inner polish strip",(.046,.047,.041),.50,.016,.067,(.92,.97,1)),
        ("Lower border fill",(.053,-.015,.023),.19,.059,.037,(1,.97,.94)),
    ):
        area=bpy.data.lights.new(label,"AREA")
        area.shape="RECTANGLE";area.size=sz;area.size_y=sy;area.energy=power;area.color=tint
        light=bpy.data.objects.new(label,area);scene.collection.objects.link(light)
        light.location=loc;point(light,(0,0,.002))
    world=bpy.data.worlds.new("Studio only / open neutral sweep")
    scene.world=world;world.use_nodes=True
    bg=world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value=(.55,.54,.51,1)
    bg.inputs["Strength"].default_value=.26

    camera=bpy.data.cameras.new("Studio only")
    o=bpy.data.objects.new("Studio only",camera)
    scene.collection.objects.link(o);scene.camera=o
    camera.type="ORTHO";camera.clip_start=.00018;camera.clip_end=2
    if view=="hero":
        o.location=(.026,-.037,.042);point(o,(0,0,.0018));camera.ortho_scale=.0345
    else:
        o.location=(.012,-.041,.012);point(o,(0,-.0073,.00145));camera.ortho_scale=.016
    scene.render.engine="CYCLES"
    prefs=bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type="OPTIX";prefs.refresh_devices()
    for d in prefs.devices:
        d.use=d.type=="OPTIX" and "RTX" in d.name
    assert any(d.use for d in prefs.devices),"RTX OptiX not available"
    scene.cycles.device="GPU";scene.cycles.samples=samples
    scene.cycles.use_denoising=True;scene.cycles.denoiser="OPENIMAGEDENOISE"
    scene.cycles.adaptive_threshold=.007
    scene.render.resolution_x=size;scene.render.resolution_y=size*3//4
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGB"
    scene.view_settings.view_transform="AgX"
    scene.render.filepath=str(dest)
    bpy.ops.render.render(write_still=True)
    print("H203 RENDER COMPLETE",dest,flush=True)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail"),nargs="?")
    p.add_argument("--project",type=Path,default=Path.cwd())
    p.add_argument("--rev",default="r01")
    p.add_argument("--size",type=int,default=1920)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert re.fullmatch(r"r[0-9]{2,3}",a.rev) and int(a.rev[1:])>=1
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


if __name__=="__main__":
    main()
