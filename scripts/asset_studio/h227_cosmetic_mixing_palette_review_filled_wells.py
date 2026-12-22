"""H227 optional use-state macro, separate from both original asset and raked review.
These two simulated opaque creams occupy the original blind wells; their closed
mesh menisci are solved against the retained tile. No physical asset is resaved.
"""
import argparse
import math
from pathlib import Path
import re
import sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

def material(n,c,r):
    m=bpy.data.materials.new(n);m.diffuse_color=(*c,1.);m.use_nodes=True
    p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*c,1.);p.inputs["Roughness"].default_value=r
    return m

def meniscus(tree,c,rx,ry,fill,rise,key,col,r):
    """Solve against the retained tile surface, not an approximate drawn recess."""
    def ground(x,y):
        p,_,_,_=tree.ray_cast((float(x),float(y),15.0),(0.,0.,-1.),20.)
        if p is None:raise RuntimeError("Loaded H227 recess was not found")
        return p.z
    x,y=c;a=(np.arange(144)+.339)*math.tau/144.
    U=rx*np.cos(a);V=ry*np.sin(a);roots=[]
    rim=[ground(x+1.045*u,y+1.045*v) for u,v in zip(U,V)]
    floor=ground(x+.028,y+.019);target=fill+rise-.017
    assert .95<fill-floor<2.25 and min(rim)-fill-rise>.26,(floor,fill,min(rim))
    for u,v in zip(U,V):
        lo=.39;hi=.98
        assert ground(x+lo*u,y+lo*v)<target<ground(x+hi*u,y+hi*v),(key,u,v)
        for _ in range(21):
            t=.5*(lo+hi)
            if ground(x+t*u,y+t*v)>target:hi=t
            else:lo=t
        roots.append(.5*(lo+hi))
    end=np.asarray(roots);X=x+end*U;Y=y+end*V
    H=[];L=[];n=len(X)
    for f in (.032,.09,.18,.32,.46,.58,.68,.76,.82,.86,.90,.93,.953,.972,.985,1.):
        F=x+f*(X-x);G=y+f*(Y-y)
        z=np.array([ground(u,v) for u,v in zip(F,G)])
        t=np.clip((f-.782)/.218,0.,1.)
        up=np.maximum(z+.027,fill+rise*t*t*(3.-2.*t))
        up+=.018*np.sin(a*3.+.47)*np.sin(f*math.pi)**2
        assert np.all(up-z>.012) and max(up)<min(rim)-.23,(key,f)
        L.append(np.stack((F,G,z+.008),axis=-1));H.append(np.stack((F,G,up),axis=-1))
    V=np.concatenate(L+H);nP=len(L)*n;f=[]
    for j in range(len(L)-1):
        for i in range(n):
            k=(i+1)%n;p=(j*n+i,(j+1)*n+i,(j+1)*n+k,j*n+k)
            f.append(p[::-1]);f.append(tuple(ii+nP for ii in p))
    a=nP-n;b=2*nP-n
    for i in range(n):
        j=(i+1)%n;f.append((a+i,a+j,b+j,b+i))
    f.append(tuple(range(n-1,-1,-1)));f.append(tuple(range(nP,nP+n)))
    mesh=bpy.data.meshes.new(key);mesh.from_pydata((.001*V).tolist(),[],f);mesh.update()
    mat=material(key,col,r)
    bsdf=mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["IOR"].default_value=1.46;bsdf.inputs["Coat Weight"].default_value=.18
    bsdf.inputs["Coat Roughness"].default_value=.29
    mesh.materials.append(mat)
    for p in mesh.polygons:p.use_smooth=True
    o=bpy.data.objects.new(key,mesh);bpy.context.scene.collection.objects.link(o)
    print("Loaded well physical fill",key,"well centre mm",round(floor,4),
          "free exterior ceramic rim above meniscus mm",round(min(rim)-fill-rise,4),
          "diameters mm",round(float(np.ptp(X)),3),round(float(np.ptp(Y)),3),flush=True)
    return V

def aim(o,p):
    o.rotation_euler=(Vector(p)-o.location).to_track_quat("-Z","Y").to_euler()

def photo(a):
    root=a.project.resolve()/"assets"/"Studio"/"H227"/a.rev
    orig=root/"h227-drift-cosmetic-mixing-kit.blend"
    if not orig.is_file():raise FileNotFoundError(orig)
    out=root/"review-filled-wells";out.mkdir(exist_ok=True)
    dst=out/f"blend-use-filled-wells-{a.size}.png"
    if dst.exists():raise FileExistsError(dst)
    bpy.ops.wm.open_mainfile(filepath=str(orig),load_ui=False)
    s=bpy.context.scene;assert len([o for o in s.objects if o.type=="MESH"])==6
    tile=[o for o in s.objects if o.type=="MESH" and o.name.startswith("01 /")]
    assert len(tile)==1
    T=tile[0]
    v=[tuple(1000.*(T.matrix_world@p.co)) for p in T.data.vertices]
    f=[tuple(p.vertices) for p in T.data.polygons]
    tree=BVHTree.FromPolygons(v,f,all_triangles=False)
    meniscus(tree,(21.85,19.60),9.86,9.1698,7.246,.163,
            "Review only / warm sienna mixing cream",(.363,.085,.026),.385)
    meniscus(tree,(48.10,15.18),11.57,10.96836,7.196,.182,
            "Review only / smoky slate rose mixing cream",(.119,.071,.140),.338)
    bpy.ops.mesh.primitive_plane_add(size=2.2,location=(0,0,-.00007))
    bg=material("Review only / ink umber dressing table",(.014,.011,.014),.949)
    n=bg.node_tree.nodes;l=bg.node_tree.links
    c=n.new("ShaderNodeTexCoord");x=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1910.;x.inputs["Detail"].default_value=2.
    b.inputs["Strength"].default_value=.12;b.inputs["Distance"].default_value=.000086
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    bpy.context.object.data.materials.append(bg)
    for name,pos,p,w,h,col in (
        ("Slim low key grazes the true ceramic rims",(-.113,-.067,.068),1.65,.091,.028,(1.,.933,.858)),
        ("Fine window line reflected in both menisci",(.091,.117,.072),.94,.089,.022,(1.,.887,.818)),
        ("Very soft cool opposing fill",(.072,-.099,.078),.34,.117,.085,(.896,.954,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=p;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(.035,.017,.007))
    w=bpy.data.worlds.new("Review only / low neutral warm loft")
    w.use_nodes=True;s.world=w;b=w.node_tree.nodes["Background"]
    b.inputs["Color"].default_value=(.459,.424,.424,1.);b.inputs["Strength"].default_value=.045
    d=bpy.data.cameras.new("Raked tactile record");o=bpy.data.objects.new("Raked tactile record",d)
    s.collection.objects.link(o);s.camera=o;d.type="ORTHO";d.clip_start=.00046;d.clip_end=4.
    o.location=(.069,-.105,.171);aim(o,(.032,.018,.007));d.ortho_scale=.087
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for v in pref.devices:v.use=v.type=="OPTIX" and "RTX" in v.name
    assert any(v.use for v in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=a.samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.007;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.94
    s.render.resolution_x=a.size;s.render.resolution_y=3*a.size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H227 FILLED WELL REVIEW COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--project",type=Path,default=Path.cwd())
    p.add_argument("--rev",default="r01");p.add_argument("--size",type=int,default=1920)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert re.fullmatch(r"r[0-9]{2,3}",a.rev) and int(a.rev[1:])>0
    assert (a.project/"DOT_TASK.md").is_file() and 480<=a.size<=4096 and 8<=a.samples<=256
    photo(a)
