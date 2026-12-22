"""H226 chestnut net supplemental photographs, original textile preserved.
The use picture shows an anonymous staged bun volume only; never exports it.
"""
import argparse
from pathlib import Path
import math
import re
import sys
import bpy
from mathutils import Vector
import numpy as np

def material(name,color,rough):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1.);m.use_nodes=True
    p=m.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=(*color,1.)
    p.inputs["Roughness"].default_value=rough
    return m

def bun():
    # Conservative shape witness smaller than the real loaded cuff and dome.
    N=192;H=67;a=np.linspace(0.,math.tau,N,endpoint=False)
    V=[];UV=[]
    for t in np.linspace(0.,1.,H):
        z=.26+32.54*math.sin(math.pi*t/2.)**1.012
        r=.902*(31.8*math.cos(math.pi*t/2.)+4.28*math.sin(math.pi*t))+1.12*t**11
        y=1.+.008*np.sin(17*a+9*t)+.0045*np.sin(39*a-12*t)
        v=np.stack((.78*t*t+r*y*np.cos(a),-.40*t*t+.961*r*y*np.sin(a),np.full(N,z)),axis=-1)
        V.append(v);UV.append(np.stack((a/math.tau,np.full(N,t)),axis=-1))
    faces=[]
    for i in range(H-1):
        for j in range(N):
            k=(j+1)%N;faces.append((i*N+j,i*N+k,(i+1)*N+k,(i+1)*N+j))
    faces.extend((tuple(range(N-1,-1,-1)),tuple(range((H-1)*N,H*N))))
    d=bpy.data.meshes.new("Review only / compact bun shape")
    d.from_pydata((.001*np.concatenate(V)).tolist(),[],faces);d.update()
    mat=material("Review only / subdued honey-brown hair",(.353,.202,.108),.72)
    n=mat.node_tree.nodes;l=mat.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Specular IOR Level"].default_value=.31
    u,v=np.meshgrid(np.arange(512)/512,np.arange(512)/512)
    q=u+.19*v*v+.036*np.sin(math.tau*v)
    rib=.15*np.sin(math.tau*26*q)+.102*np.sin(math.tau*73*q)+.06*np.sin(math.tau*143*q)
    rgb=np.array((.338,.194,.101))[None,None,:]*(1.+rib[:,:,None])
    a=np.where(rgb<.0031308,rgb*12.92,1.055*rgb**(1/2.4)-.055)
    tex=n.new("ShaderNodeTexImage")
    im=bpy.data.images.new("Review only / honey direction swirls",512,512,alpha=True);im.colorspace_settings.name="sRGB"
    im.pixels.foreach_set(np.c_[a.reshape(-1,3),np.ones(u.size)].astype(np.float32).ravel())
    im.pack();tex.image=im;l.new(tex.outputs["Color"],p.inputs["Base Color"])
    d.materials.append(mat)
    uv=d.uv_layers.new(name="Review witness swirls")
    ids=np.empty(len(d.loops),dtype=np.int32);d.loops.foreach_get("vertex_index",ids)
    uv.data.foreach_set("uv",np.ascontiguousarray(np.concatenate(UV)[ids],dtype=np.float32).ravel())
    d.polygons.foreach_set("use_smooth",np.ones(len(d.polygons),dtype=np.bool_))
    o=bpy.data.objects.new("Review only / anonymous bun circumference witness",d)
    bpy.context.scene.collection.objects.link(o)
    return o

def aim(o,t):
    o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()

def photo(a):
    root=a.project.resolve()/"assets"/"Studio"/"H226"/a.rev
    orig=root/"h226-noma-open-bun-net.blend"
    if not orig.is_file():raise FileNotFoundError(orig)
    dest=root/"review-chestnut";dest.mkdir(exist_ok=True)
    png=dest/f"blend-chestnut-{a.view}-{a.size}.png"
    if png.exists():raise FileExistsError(png)
    bpy.ops.wm.open_mainfile(filepath=str(orig),load_ui=False)
    s=bpy.context.scene;assert len([o for o in s.objects if o.type=="MESH"])==5
    if a.view=="use":bun()
    bpy.ops.mesh.primitive_plane_add(size=2.,location=(0.,0.,-.00008))
    bg=material("Review only / warm coffee-dark background",(.036,.024,.020),.96)
    n=bg.node_tree.nodes;l=bg.node_tree.links
    c=n.new("ShaderNodeTexCoord");t=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump")
    t.inputs["Scale"].default_value=1840.;b.inputs["Strength"].default_value=.105;b.inputs["Distance"].default_value=.000082
    l.new(c.outputs["Object"],t.inputs["Vector"]);l.new(t.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(bg)
    for name,p,e,a1,a2,tone in (
        ("Low side colour key",(-.122,-.109,.117),7.6,.076,.110,(1.,.934,.865)),
        ("Narrow highlight through the crown",(.089,.096,.082),8.2,.071,.105,(1.,.883,.814)),
        ("Muted fill to keep dark cord readable",(.070,-.106,.076),2.1,.087,.101,(.88,.937,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=a1;d.size_y=a2;d.color=tone
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=p;aim(o,(0,0,.015))
    w=bpy.data.worlds.new("Review only / dim warm tone")
    w.use_nodes=True;s.world=w;b=w.node_tree.nodes["Background"]
    b.inputs["Color"].default_value=(.45,.425,.418,1.);b.inputs["Strength"].default_value=.079
    d=bpy.data.cameras.new("Chestnut net record");c=bpy.data.objects.new("Chestnut net record",d)
    s.collection.objects.link(c);s.camera=c;d.type="ORTHO";d.clip_start=.00045;d.clip_end=4
    if a.view=="hero":
        c.location=(.069,-.118,.093);aim(c,(0,0,.016));d.ortho_scale=.097
    else:
        c.location=(.051,-.109,.077);aim(c,(0,0,.016));d.ortho_scale=.094
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for d in pref.devices:d.use=d.type=="OPTIX" and "RTX" in d.name
    assert any(d.use for d in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=a.samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.76
    s.render.resolution_x=a.size;s.render.resolution_y=3*a.size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(png);bpy.ops.render.render(write_still=True)
    print("H226 CHESTNUT REVIEW COMPLETE",png,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("view",choices=("hero","use"))
    p.add_argument("--project",type=Path,default=Path.cwd())
    p.add_argument("--rev",default="r01");p.add_argument("--size",type=int,default=1920)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert re.fullmatch(r"r[0-9]{2,3}",a.rev) and int(a.rev[1:])>0
    assert (a.project/"DOT_TASK.md").is_file() and 480<=a.size<=4096 and 8<=a.samples<=256
    photo(a)
