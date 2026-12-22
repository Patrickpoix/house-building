"""H231 optional targeted photographs, no original poses or deliveries changed.
All feature framing comes from the retained geometry rather than the bounds
of the entire garment. Waist, pockets and hem are separate detail views.
"""
import argparse
from pathlib import Path
import re
import sys
import bpy
from mathutils import Vector
import numpy as np

def aim(o,p):
    o.rotation_euler=(Vector(p)-o.location).to_track_quat("-Z","Y").to_euler()


def parts(s):
    return {o.name[:2]:np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices])
            for o in s.objects if o.type=="MESH"}

def selected(q,view):
    if view=="hem":
        a=q["01"]
        p=a[a[:,2] < a[:,2].min()+.109]
        return p, (.348,-1.,.57), .815
    sgn=-1. if view=="front" else 1.
    p=q["02"];p=p[(p[:,0]>.048)&(sgn*p[:,1]>.044)&(p[:,2]>.82)]
    assert len(p)>250,(view,len(p))
    loop=q["03"]
    lo,hi=(.069,.116) if view=="front" else (.047,.084)
    loop=loop[(loop[:,0]>lo)&(loop[:,0]<hi)&(sgn*loop[:,1]>.060)]
    assert len(loop)>160,(view,len(loop))
    belt=q["07"]
    belt=belt[(belt[:,0]>.009)&(belt[:,0]<.197)&(sgn*belt[:,1]>.058)&(belt[:,2]>.997)]
    if view=="front":
        return np.concatenate((p,loop,belt,q["05"],q["06"])), (.68,-1.,.206), .775
    return np.concatenate((p,loop,belt)), (.545,1.,.235), .758

def framed(c,p,fill,size):
    q=c.rotation_euler.to_quaternion()
    r=np.array(tuple(q@Vector((1.,0.,0.))));u=np.array(tuple(q@Vector((0.,1.,0.))))
    x=p@np.column_stack((r,u));lo=x.min(axis=0);hi=x.max(axis=0);mid=.5*(lo+hi)
    w=hi-lo;aspect=(3*size//4)/size
    loc=np.array(tuple(c.location));loc+=r*(mid[0]-loc@r)+u*(mid[1]-loc@u)
    c.location=Vector(tuple(loc));c.data.ortho_scale=max(w[0]/fill,w[1]/(fill*aspect))
    return float(c.data.ortho_scale)

def photo(a):
    root=a.project.resolve()/"assets"/"Studio"/"H231"/a.rev
    inp=root/"h231-cinder-straight-twill-trousers.blend"
    if not inp.is_file():raise FileNotFoundError(inp)
    out=root/"review-pocket-waist";out.mkdir(exist_ok=True)
    dst=out/f"blend-pocket-waist-{a.view}-{a.size}.png"
    if dst.exists():raise FileExistsError(dst)
    bpy.ops.wm.open_mainfile(filepath=str(inp),load_ui=False)
    s=bpy.context.scene;Q=parts(s)
    assert len(Q)==7 and len(s.objects)==7
    p,d,fill=selected(Q,a.view)
    c0=.5*(p.min(axis=0)+p.max(axis=0))
    d=np.asarray(d);d=d/np.linalg.norm(d)
    fdir=-1. if d[1]<0. else 1.
    bpy.ops.mesh.primitive_plane_add(size=7.,location=(0.,0.,Q["01"][:,2].min()-.0009))
    m=bpy.data.materials.new("Review only / warm slate dressing floor");m.use_nodes=True;m.diffuse_color=(.019,.017,.016,1.)
    t=m.node_tree.nodes["Principled BSDF"];t.inputs["Base Color"].default_value=(.019,.017,.016,1.)
    t.inputs["Roughness"].default_value=.93;bpy.context.object.data.materials.append(m)
    for name,off,w,h,e,colour in (
        ("Raking soft key defines actual opening rims",(-.39,fdir*.47,.115),.193,.283,22.3,(1.,.929,.856)),
        ("Quiet front fill returns colour to deep twill",(.34,fdir*.52,.225),.267,.228,9.03,(.899,.94,1.)),
        ("Small soft kicker in thread direction",(.31,-fdir*.27,.318),.212,.111,14.8,(1.,.879,.79)),
    ):
        light=bpy.data.lights.new(name,"AREA");light.shape="RECTANGLE";light.size=w;light.size_y=h;light.energy=e;light.color=colour
        o=bpy.data.objects.new(name,light);s.collection.objects.link(o);o.location=Vector(tuple(c0+off));aim(o,c0)
    w=bpy.data.worlds.new("Review only / low warm ambient");w.use_nodes=True;s.world=w
    n=w.node_tree.nodes["Background"];n.inputs["Color"].default_value=(.473,.438,.429,1.)
    n.inputs["Strength"].default_value=.085
    cam=bpy.data.cameras.new("Targeted true pocket and waist detail")
    o=bpy.data.objects.new("Targeted true pocket and waist detail",cam);s.collection.objects.link(o);s.camera=o
    cam.type="ORTHO";cam.clip_start=.005;cam.clip_end=11.
    o.location=Vector(tuple(c0+1.05*d));aim(o,c0);width=framed(o,p,fill,a.size)
    print("H231 exact feature framing",a.view,len(p),c0.tolist(),width,flush=True)
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for v in pref.devices:v.use=v.type=="OPTIX" and "RTX" in v.name
    assert any(v.use for v in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=a.samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.007;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.78
    s.render.resolution_x=a.size;s.render.resolution_y=3*a.size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H231 POCKET WAIST REVIEW COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("view",choices=("front","back","hem"))
    p.add_argument("--project",type=Path,default=Path.cwd())
    p.add_argument("--rev",default="r01");p.add_argument("--size",type=int,default=1920)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert (a.project/"DOT_TASK.md").is_file() and re.fullmatch(r"r[0-9]{2,3}",a.rev) and int(a.rev[1:])>0
    assert 480<=a.size<=4096 and 8<=a.samples<=256
    photo(a)
