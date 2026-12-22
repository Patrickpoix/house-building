"""H227 low-key directional supplementary photographs.
Both wells are kept empty and unobscured. Three temporary tint strokes are on
the separate flat area in overview only; no original assets are rewritten.
"""
import argparse
import math
from pathlib import Path
import re
import sys
import bpy
from mathutils import Vector
import numpy as np

def material(n,c,r):
    m=bpy.data.materials.new(n);m.diffuse_color=(*c,1.);m.use_nodes=True
    p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*c,1.);p.inputs["Roughness"].default_value=r
    return m

def samples(cx,cy,w,h,a,peak,c,name):
    t=np.arange(101)*math.tau/101.
    L=[]
    for f in (1,.995,.86,.67,.42,.09):
        r=f*(1.+.16*np.cos(2*t-.48)+.052*np.sin(7*t+.43))
        x=w*r*np.cos(t);y=h*r*np.sin(t)
        X=cx+x*math.cos(a)-y*math.sin(a);Y=cy+x*math.sin(a)+y*math.cos(a)
        z=7.76+.12*X/64.+.16*(Y/41.)**14+.019
        z+=peak*(1.-f*f)**1.62*(1.+.17*np.sin(t)*f)
        L.append(np.stack((X,Y,z),axis=-1))
    L.insert(0,L[0]-np.array([0.,0.,.047]))
    v=np.concatenate(L);N=len(t);faces=[]
    for i in range(len(L)-1):
        for j in range(N):
            k=(j+1)%N;faces.append((i*N+j,i*N+k,(i+1)*N+k,(i+1)*N+j))
    faces.extend((tuple(range(N-1,-1,-1)),tuple(range(len(v)-N,len(v)))))
    h=bpy.data.meshes.new(name);h.from_pydata((.001*v).tolist(),[],faces);h.update()
    h.materials.append(material(name,c,.66))
    for p in h.polygons:p.use_smooth=True
    o=bpy.data.objects.new(name,h);bpy.context.scene.collection.objects.link(o)

def aim(o,p):
    o.rotation_euler=(Vector(p)-o.location).to_track_quat("-Z","Y").to_euler()

def photo(a):
    root=a.project.resolve()/"assets"/"Studio"/"H227"/a.rev
    orig=root/"h227-drift-cosmetic-mixing-kit.blend"
    if not orig.is_file():raise FileNotFoundError(orig)
    out=root/"review-raked";out.mkdir(exist_ok=True)
    dst=out/f"blend-raked-{a.view}-{a.size}.png"
    if dst.exists():raise FileExistsError(dst)
    bpy.ops.wm.open_mainfile(filepath=str(orig),load_ui=False)
    s=bpy.context.scene;assert len([o for o in s.objects if o.type=="MESH"])==6
    if a.view=="overview":
        samples(-13.2,-13.3,8.47,4.43,.29,1.03,(.493,.246,.123),"Review only / golden biscuit cream")
        samples(9.1,-18.65,8.18,4.24,-.18,1.09,(.309,.094,.071),"Review only / warm rose-clay cream")
        samples(32.6,-11.2,8.40,4.08,.30,1.22,(.184,.060,.036),"Review only / deep mocha cream")
    bpy.ops.mesh.primitive_plane_add(size=2.2,location=(0,0,-.00007))
    bg=material("Review only / dark smoked cocoa dressing table",(.022,.014,.012),.949)
    n=bg.node_tree.nodes;l=bg.node_tree.links
    c=n.new("ShaderNodeTexCoord");x=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1910.;x.inputs["Detail"].default_value=2.
    b.inputs["Strength"].default_value=.12;b.inputs["Distance"].default_value=.000086
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    bpy.context.object.data.materials.append(bg)
    for name,pos,p,w,h,col in (
        ("Long low window across both cavities",(-.162,-.075,.079),8.3,.109,.047,(1.,.933,.858)),
        ("Subdued copper tool-strip reflection",(.087,.146,.095),4.8,.134,.045,(1.,.887,.818)),
        ("Gentle frontal stone tone",(.076,-.133,.114),1.78,.101,.067,(.896,.954,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=p;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(.009,.011,.006))
    w=bpy.data.worlds.new("Review only / low neutral warm loft")
    w.use_nodes=True;s.world=w;b=w.node_tree.nodes["Background"]
    b.inputs["Color"].default_value=(.459,.424,.424,1.);b.inputs["Strength"].default_value=.069
    d=bpy.data.cameras.new("Raked tactile record");o=bpy.data.objects.new("Raked tactile record",d)
    s.collection.objects.link(o);s.camera=o;d.type="ORTHO";d.clip_start=.00046;d.clip_end=4.
    if a.view=="overview":
        o.location=(.072,-.158,.171);aim(o,(0,0,.006));d.ortho_scale=.172
    else:
        o.location=(.079,-.137,.116);aim(o,(.016,.012,.007));d.ortho_scale=.130
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for v in pref.devices:v.use=v.type=="OPTIX" and "RTX" in v.name
    assert any(v.use for v in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=a.samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.007;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.83
    s.render.resolution_x=a.size;s.render.resolution_y=3*a.size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H227 RAKED REVIEW COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("view",choices=("overview","wells"))
    p.add_argument("--project",type=Path,default=Path.cwd())
    p.add_argument("--rev",default="r01");p.add_argument("--size",type=int,default=1920)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert re.fullmatch(r"r[0-9]{2,3}",a.rev) and int(a.rev[1:])>0
    assert (a.project/"DOT_TASK.md").is_file() and 480<=a.size<=4096 and 8<=a.samples<=256
    photo(a)
