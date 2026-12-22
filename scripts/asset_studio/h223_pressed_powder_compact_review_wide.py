"""H223: independent framed mirror-visible hero. Native r01 remains unmodified.
A graded reflection card is visible only to specular rays, not to the camera.
The real loaded asset bounds set the horizontal/vertical negative space.
"""
import argparse
from pathlib import Path
import re
import sys
import bpy
from mathutils import Vector
import numpy as np

def aim(o,t):
    o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()

def bounds(o):
    a=np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices],dtype=float)
    assert len(a)>0 and np.isfinite(a).all()
    return a

def camera(s,v,size):
    d=bpy.data.cameras.new("Wide mirror hero")
    c=bpy.data.objects.new("Wide mirror hero",d);s.collection.objects.link(c)
    c.location=(.087,-.206,.158);aim(c,(0,.016,.036));s.camera=c
    d.type="ORTHO";d.clip_start=.00046;d.clip_end=4.5
    # Quaternion set by aim. Move in the image plane, retaining the same view.
    q=c.rotation_euler.to_quaternion()
    right=np.array(tuple(q@Vector((1.,0.,0.))))
    up=np.array(tuple(q@Vector((0.,1.,0.))))
    f=v@np.column_stack((right,up))
    low=f.min(axis=0);top=f.max(axis=0);wh=top-low
    center=.5*(low+top)
    c0=np.asarray(c.location,dtype=float)
    c0+=right*(center[0]-c0@right)+up*(center[1]-c0@up)
    c.location=Vector(tuple(c0))
    aspect=(3*size//4)/size
    d.ortho_scale=max(float(wh[0])/.79,float(wh[1])/(.79*aspect))
    margin=(.5-.5*float(wh[0])/d.ortho_scale,.5-.5*float(wh[1])/(d.ortho_scale*aspect))
    assert min(margin)>.10,margin
    return c,margin

def reflect_card(scene,points,cam):
    centered=points-points.mean(axis=0)
    _,_,vh=np.linalg.svd(centered,full_matrices=False)
    n=Vector(tuple(vh[-1]))
    viewing=cam.rotation_euler.to_quaternion()@Vector((0.,0.,1.))
    if n.dot(viewing)<0:n=-n
    incidence=n.dot(viewing)
    assert incidence>.68
    r=2.*incidence*n-viewing
    r.normalize()
    # Perpendicular to the reflection rays; a fit to the actual mirror footprint.
    C=Vector(tuple(points.mean(axis=0)))
    Q=(-r).to_track_quat("Z","Y")
    right=np.array(tuple(Q@Vector((1.,0.,0.))))
    up=np.array(tuple(Q@Vector((0.,1.,0.))))
    limits=np.ptp(centered@np.column_stack((right,up)),axis=0)
    bpy.ops.mesh.primitive_plane_add(size=2.,location=tuple(C+.157*r))
    card=bpy.context.object;card.name="STUDIO ONLY / graduated reflection card"
    card.rotation_euler=Q.to_euler()
    card.scale=(.68*float(limits[0]),.67*float(limits[1]),1.)
    card.visible_camera=False
    for k in ("visible_diffuse","visible_transmission","visible_shadow","visible_volume_scatter"):
        if hasattr(card,k):setattr(card,k,False)
    card.visible_glossy=True
    m=bpy.data.materials.new("STUDIO ONLY / softly graded warm reflector");m.use_nodes=True
    n=m.node_tree.nodes;l=m.node_tree.links
    p=n.get("Principled BSDF");n.remove(p)
    out=n.get("Material Output")
    uv=n.new("ShaderNodeTexCoord");x=n.new("ShaderNodeSeparateXYZ")
    ramp=n.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation="EASE"
    ramp.color_ramp.elements[0].position=.13;ramp.color_ramp.elements[0].color=(.068,.077,.095,1.)
    ramp.color_ramp.elements[1].position=.88;ramp.color_ramp.elements[1].color=(.414,.364,.306,1.)
    ramp.color_ramp.elements.new(.55).color=(.240,.227,.216,1.)
    sh=n.new("ShaderNodeEmission");sh.inputs["Strength"].default_value=.74
    l.new(uv.outputs["Generated"],x.inputs["Vector"]);l.new(x.outputs["X"],ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"],sh.inputs["Color"]);l.new(sh.outputs["Emission"],out.inputs["Surface"])
    card.data.materials.append(m)
    return incidence

def photo(a):
    root=a.project.resolve()/"assets"/"Studio"/"H223"/a.rev
    src=root/"h223-alma-pressed-powder-compact.blend"
    if not src.is_file():raise FileNotFoundError(src)
    dst=root/"review-wide";dst.mkdir(exist_ok=True)
    png=dst/f"blend-wide-mirror-hero-{a.size}.png"
    if png.exists():raise FileExistsError(png)
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
    s=bpy.context.scene;parts=[o for o in s.objects if o.type=="MESH"]
    m=[o for o in parts if o.name.startswith("07 /")]
    assert len(parts)==16 and len(m)==1
    prod=np.concatenate([bounds(o) for o in parts]); mirror=bounds(m[0])
    cam,margins=camera(s,prod,a.size)
    incidence=reflect_card(s,mirror,cam)
    bpy.ops.mesh.primitive_plane_add(size=2.,location=(0.,0.,-.00006))
    m=bpy.data.materials.new("STUDIO ONLY / warm dark chocolate stone");m.use_nodes=True
    n=m.node_tree.nodes;l=m.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.022,.015,.019,1.);p.inputs["Roughness"].default_value=.93
    f=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    f.inputs["Scale"].default_value=1940.;b.inputs["Strength"].default_value=.13;b.inputs["Distance"].default_value=.000082
    l.new(c.outputs["Object"],f.inputs["Vector"]);l.new(f.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(m)
    for n,p,watts,x,y,col in (
        ("Warm side edge",(-.154,-.109,.177),13.6,.076,.156,(1.,.934,.866)),
        ("Controlled lid return",(.085,.162,.169),10.9,.121,.064,(1.,.897,.831)),
        ("Low neutral tray lift",(.093,-.154,.095),5.6,.074,.116,(.893,.947,1.)),
    ):
        d=bpy.data.lights.new(n,"AREA");d.shape="RECTANGLE";d.energy=watts;d.size=x;d.size_y=y;d.color=col
        o=bpy.data.objects.new(n,d);s.collection.objects.link(o);o.location=p;aim(o,(0,.012,.034))
    world=bpy.data.worlds.new("STUDIO ONLY / low warm fill")
    world.use_nodes=True;s.world=world
    b=world.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.462,.426,.453,1)
    b.inputs["Strength"].default_value=.118
    s.render.engine="CYCLES"
    opt=bpy.context.preferences.addons["cycles"].preferences
    opt.compute_device_type="OPTIX";opt.refresh_devices()
    for z in opt.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in opt.devices)
    s.cycles.device="GPU";s.cycles.samples=a.samples;s.cycles.use_denoising=True
    s.cycles.denoiser="OPENIMAGEDENOISE";s.cycles.adaptive_threshold=.008
    s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.33
    s.render.resolution_x=a.size;s.render.resolution_y=3*a.size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(png);bpy.ops.render.render(write_still=True)
    print("H223 WIDE REVIEW",png,"min margins",margins,"mirror cosine",incidence,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--project",type=Path,default=Path.cwd())
    p.add_argument("--rev",default="r01");p.add_argument("--size",type=int,default=1920)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert re.fullmatch(r"r[0-9]{2,3}",a.rev) and int(a.rev[1:])>0
    assert (a.project/"DOT_TASK.md").is_file() and 480<=a.size<=4096 and 8<=a.samples<=256
    photo(a)
