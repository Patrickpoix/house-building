"""H213 / Sandline, original one-piece warm brass slip tie bar.
Blender after --: build | audit blend|glb | render blend|glb hero|detail|use
--project PATH [--rev r01] [--size 1920] [--samples 64].
The optional use render adds only a temporary digital tie strip.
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

ASSET="H213"
NAME="H213 Sandline open spring tie slide"
N=2048
DIV=104
M=.001
REFS=("https://www.thetiebar.com/product/tbr-1751-0162",
      "https://ties.com/v/a/executive-clasp-1.5-inch-gold-tie-bar")
# x, z, transverse half width, leaf thickness /2, front finishing allowance.
# True one-piece return connects rear spring to face. Ends turn away to lead
# the fabric into the slot without a knife-like edge.
PATH=(
    (21.10,1.60,1.55,.23,0.),(20.85,1.63,1.82,.31,0.),(20.35,1.75,2.04,.40,0.),
    (19.58,2.03,2.18,.45,0.),(18.51,2.37,2.22,.46,0.),(17.06,2.63,2.24,.46,0.),
    (14.81,2.77,2.23,.46,0.),(11.33,2.66,2.18,.465,0.),
    (5.76,2.48,2.12,.465,0.),(-1.57,2.23,2.09,.462,0.),
    (-9.5,1.99,2.12,.463,0.),(-16.58,1.83,2.20,.469,0.),
    (-20.47,1.91,2.35,.49,0.),(-22.02,2.11,2.5,.53,0.),
    (-22.91,2.65,2.62,.56,0.),(-23.43,3.46,2.75,.585,0.),
    (-23.42,4.38,2.86,.606,0.),(-22.84,5.07,2.96,.624,0.),
    (-21.86,5.47,3.06,.633,.0),(-20.52,5.60,3.18,.64,.05),
    (-17.0,5.66,3.22,.645,.91),(-12.5,5.69,3.226,.65,1.),
    (-3.6,5.714,3.235,.656,1.),(6.6,5.710,3.242,.658,1.),
    (15.0,5.675,3.225,.656,.98),(20.75,5.61,3.171,.631,.22),
    (22.95,5.58,3.03,.602,.02),(24.02,5.58,2.81,.549,0.),
    (24.48,5.586,2.53,.441,0.),(24.76,5.587,2.15,.317,0.),
    (24.883,5.587,1.59,.208,0.),(24.91,5.587,1.04,.129,0.),
)


def interpolate():
    q=np.array(PATH);pts=[]
    for i in range(len(q)-1):
        a,b=q[i],q[i+1]
        m=.43*(b-q[max(0,i-1)])
        n=.43*(q[min(i+2,len(q)-1)]-a)
        t=np.arange(9)[:,None]/9.;s=1-t
        w=(1+2*t)*s*s*a+t*s*s*m+t*t*(3-2*t)*b-t*t*s*n
        # Bound only section width/thickness/finish. A smooth spatial tangent
        # must carry the bent return and not create clamped duplicate rings.
        w[:,2:]=np.clip(w[:,2:],np.minimum(a,b)[2:],np.maximum(a,b)[2:])
        pts.extend(w)
    return np.array([*pts,q[-1]])


def geometry():
    data=interpolate();x,z,w,h,f=data.T
    center=np.c_[x,x*0.,z]
    T=np.gradient(center,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]
    across=np.broadcast_to((0.,1.,0.),T.shape)
    normal=np.cross(across,T)
    phi=np.arange(DIV)*math.tau/DIV
    a,b=np.cos(phi),np.sin(phi)
    X=np.sign(a)*np.abs(a)**.62
    Z=np.sign(b)*np.abs(b)**.62
    lat=w[:,None]*X
    depth=h[:,None]*Z
    # Subtle machined face rails are actual relief; no painted-on scratches.
    # The rear of the clip remains smooth and the soft rolled edges stay polished.
    depress=.075*(np.exp(-((lat-1.15)/.26)**2)+np.exp(-((lat+1.15)/.26)**2))
    depth+=f[:,None]*depress*np.maximum(0.,-b)[None,:]**2
    p=center[:,None,:]+lat[...,None]*across[:,None,:]+depth[...,None]*normal[:,None,:]
    dz=float(p[...,2].min())
    p[...,2]-=dz
    arc=np.r_[0.,np.linalg.norm(np.diff(center,axis=0),axis=1).cumsum()]
    return p,arc,dz


def image(path,pix):
    im=bpy.data.images.new(path.stem,width=N,height=N,alpha=True)
    im.colorspace_settings.name="Non-Color"
    a=np.ones((N,N,4),np.float32);a[:,:,:3]=pix if pix.ndim==3 else pix[:,:,None]
    im.pixels.foreach_set(a.ravel())
    im.filepath_raw=str(path);im.file_format="PNG"
    assert not path.exists()
    im.save();im.pack();im.filepath="//textures/"+path.name
    return im


def material(out,arc):
    u=(np.arange(N,dtype=np.float32)+.5)[None,:]/N
    v=(np.arange(N,dtype=np.float32)+.5)[:,None]/N
    angular=math.tau*u
    x=v*arc[-1]
    rear_length=arc[np.argmin(interpolate()[:,0])]
    face=np.clip((x-rear_length-2.4)/7.5,0.,1.)
    vec=np.clip((-np.sin(angular)-.23)/.67,0.,1.)
    broad=face*vec
    f=np.sin(math.tau*(222*u+.023*np.sin(9.2*v)))
    variation=np.sin(math.tau*(13*u+2*v))*np.cos(math.tau*(6*u-8*v))
    rough=(.201+.154*broad+broad*(.018*f+.012*variation)).clip(0.,1.)
    h=.000109*f*broad+.000026*variation
    dy,dx=np.gradient(h,float(arc[-1])/N,16./N)
    normal=np.stack((-dx,-dy,np.ones_like(h)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1)[...,None]
    m=bpy.data.materials.new("Soft-burnished champagne brass")
    m.use_nodes=True;m.diffuse_color=(.77,.514,.281,1)
    n=m.node_tree.nodes;l=m.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=m.diffuse_color
    p.inputs["Metallic"].default_value=1.;p.inputs["Roughness"].default_value=.29
    for j,(slot,pix) in enumerate((("Roughness",rough),("Normal",.5+.5*normal))):
        o=n.new("ShaderNodeTexImage");o.location=(-540,-280*j)
        o.image=image(out/"textures"/("H213_"+slot+".png"),pix)
        v=o.outputs["Color"]
        if slot=="Normal":
            b=n.new("ShaderNodeNormalMap");b.location=(-220,-290)
            l.new(v,b.inputs["Color"]);v=b.outputs["Normal"]
        l.new(v,p.inputs[slot])
    return m


def clip(out):
    q,arc,_=geometry()
    c=arc/arc[-1];p,n=q.shape[:2]
    verts=np.vstack((q.reshape(-1,3),q[0].mean(0),q[-1].mean(0)))
    f=[];uv=[]
    for i in range(p-1):
        for j in range(n):
            k=(j+1)%n
            f.append((i*n+j,(i+1)*n+j,(i+1)*n+k,i*n+k))
            uv.extend(((j/n,c[i]),(j/n,c[i+1]),((j+1)/n,c[i+1]),((j+1)/n,c[i])))
    for j in range(n):
        k=(j+1)%n
        for a,seq in ((0,(j,k)),(p-1,(k,j))):
            f.append((p*n+int(a>0),a*n+seq[0],a*n+seq[1]))
            uv.append((.5,.5))
            for t in seq:uv.append((.5+.45*math.cos(t*math.tau/n),.5+.45*math.sin(t*math.tau/n)))
    panel=bpy.data.meshes.new(NAME)
    panel.from_pydata((verts*M).tolist(),[],f);panel.update()
    assert not panel.validate(verbose=True)
    layer=panel.uv_layers.new(name="Physical length and rounded section")
    layer.data.foreach_set("uv",np.asarray(uv,dtype=np.float32).ravel())
    panel.materials.append(material(out,arc))
    for z in panel.polygons:z.use_smooth=True
    ob=bpy.data.objects.new(NAME,panel);bpy.context.scene.collection.objects.link(ob)
    ob["reference_urls"]="\n".join(REFS)
    ob["design_note"]="Original one-piece bent slip bar, dry-brushed face with actual sculpted lines and eased textile mouth."
    bpy.context.view_layer.objects.active=ob;ob.select_set(True)


def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    mark=out.parent/".gitignore"
    if not mark.exists():
        with mark.open("x",encoding="ascii") as f:f.write("*\n")
    assert mark.read_text(encoding="utf8").strip()=="*"
    out.mkdir(exist_ok=False);(out/"textures").mkdir()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    clip(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_extras=True,export_image_format="AUTO",export_tangents=True)
    print("H213 BUILD COMPLETE",out,flush=True)


def glb_check(path):
    with path.open("rb") as f:
        magic,v,total,n,k=struct.unpack("<4sIIII",f.read(20))
        assert (magic,v,total,k)==(b"glTF",2,path.stat().st_size,0x4e4f534a)
        d=json.loads(f.read(n))
    m,=d["materials"];p=m["pbrMetallicRoughness"]
    assert p.get("metallicFactor",1)>.99
    m1=d["textures"][m["normalTexture"]["index"]]["source"]
    m2=d["textures"][p["metallicRoughnessTexture"]["index"]]["source"]
    assert m1!=m2 and all("bufferView" in d["images"][i] for i in (m1,m2))
    assert all("uri" not in b for b in d["buffers"])


def load(out,mode):
    f=out/(ASSET+"."+mode)
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        p=[i for i in bpy.data.images if i.source=="FILE"]
        assert len(p)==2 and all(i.packed_file and tuple(i.size)==(N,N) for i in p)
    else:
        glb_check(f);bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    scene=bpy.context.scene
    ob,=scene.objects
    assert ob.name==NAME and ob.type=="MESH"
    return scene,ob


def gethit(t,d,xyz,dist):
    q,_,_,_=t.ray_cast(Vector(np.asarray(xyz)*M),Vector(d),dist*M)
    return None if q is None else np.array(q,dtype=np.float64)/M


def audit(out,mode):
    s,o=load(out,mode)
    b=bmesh.new()
    try:
        b.from_mesh(o.data);b.transform(o.matrix_world)
        raw=sum(not e.is_manifold for e in b.edges)
        if raw and mode=="glb":
            bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8e-9)
        broken=sum(not e.is_manifold for e in b.edges);zero=sum(f.calc_area()<5e-15 for f in b.faces)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        vol=b.calc_volume(signed=True)/M**3
        assert not broken and not zero and chi==2 and vol>0 and o.data.uv_layers,(broken,zero,chi,vol)
        xyz=np.array([tuple(x.co) for x in b.verts])/M
        tree=BVHTree.FromBMesh(b)
        _,_,dz=geometry()
        probe_z=4.13-dz
        fit=[];lo=[];hi=[]
        for x in np.linspace(-18.,19.3,85):
            for y in np.linspace(-1.52,1.52,9):
                l=gethit(tree,(0,0,-1),(x,y,probe_z),4.)
                h=gethit(tree,(0,0,1),(x,y,probe_z),4.)
                assert l is not None and h is not None
                fit.append(float(h[2]-l[2]))
                lo.append(float(l[2]));hi.append(float(h[2]))
        assert min(fit)>1.53 and max(lo)<(3.37-dz) and min(hi)>(4.74-dz)
        support=[float(np.ptp(xyz,axis=0)[i]) for i in range(3)]
        assert 48.<support[0]<50. and 6.2<support[1]<6.7 and 4.5<support[2]<6.
        rep=dict(mode=mode,app=bpy.app.version_string,dimension_mm=support,solid_volume_mm3=float(vol),
                 raw_open_edges=raw,ideal_cloth_stack_thickness_mm=1.18,min_normal_jaw_gap_mm=min(fit),
                 geometric_insertion_margin_mm=min(hi)-max(lo)-1.18,jaw_sample_pairs=len(fit),
                 caveat="Rigid slip-fit witness only, not spring force, fabric bend or coating/metal certification.")
    finally:
        b.free()
    d=json.dumps(rep,indent=2,allow_nan=False)
    a=out/("audit-"+mode+".json")
    if not a.exists():
        with a.open("x",encoding="utf8") as f:f.write(d+"\n")
    print("H213 AUDIT PASS",d,flush=True)


def stage_tie():
    _,_,dz=geometry()
    yy=np.linspace(-52.,51.,130)
    xx=np.linspace(-1.,1.,38)
    w=15.2+.083*(yy+18)
    X=xx[None,:]*w[:,None]
    Y=np.broadcast_to(yy[:,None],X.shape)
    gate=np.exp(-(np.abs(yy)/12.4)**3)
    Z=np.broadcast_to((1.13+(4.05-dz-1.13)*gate)[:,None],X.shape).copy()
    Z+= .03*np.sin(X*.52)*gate[:,None]
    verts=np.stack((X,Y,Z),axis=-1).reshape(-1,3)
    f=[(i*len(xx)+j,i*len(xx)+j+1,(i+1)*len(xx)+j+1,(i+1)*len(xx)+j)
       for i in range(len(yy)-1) for j in range(len(xx)-1)]
    me=bpy.data.meshes.new("Temporary wool witness")
    me.from_pydata((verts*M).tolist(),[],f);me.update()
    ob=bpy.data.objects.new("Temporary wool witness",me);bpy.context.scene.collection.objects.link(ob)
    sol=ob.modifiers.new("Temporary sewn fabric thickness","SOLIDIFY")
    sol.thickness=.00118;sol.offset=0.
    mat=bpy.data.materials.new("Temporary warm lapis fabric")
    mat.use_nodes=True;n=mat.node_tree.nodes;l=mat.node_tree.links
    p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.046,.075,.104,1)
    p.inputs["Roughness"].default_value=.84;p.inputs["Sheen Weight"].default_value=.16
    tex=n.new("ShaderNodeTexNoise");tex.inputs["Scale"].default_value=5550.
    uv=n.new("ShaderNodeTexCoord");l.new(uv.outputs["Object"],tex.inputs["Vector"])
    b=n.new("ShaderNodeBump");b.inputs["Strength"].default_value=.16;b.inputs["Distance"].default_value=.000063
    l.new(tex.outputs["Fac"],b.inputs["Height"]);l.new(b.outputs["Normal"],p.inputs["Normal"])
    me.materials.append(mat)
    for p in me.polygons:p.use_smooth=True


def orient(o,t):
    o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()


def render(out,mode,view,size,samples):
    t=out/(f"{mode}-{view}-{size}.png")
    if t.exists():raise FileExistsError(t)
    s,_=load(out,mode)
    if view=="use":stage_tie()
    bpy.ops.mesh.primitive_plane_add(size=1,location=(0,0,-.00005))
    bg=bpy.data.materials.new("Studio only / dark plum charcoal")
    bg.use_nodes=True;n=bg.node_tree.nodes;l=bg.node_tree.links
    p=n["Principled BSDF"];p.inputs["Base Color"].default_value=(.038,.025,.033,1.)
    p.inputs["Roughness"].default_value=.95
    tex=n.new("ShaderNodeTexNoise");tex.inputs["Scale"].default_value=3100.
    uv=n.new("ShaderNodeTexCoord");l.new(uv.outputs["Object"],tex.inputs["Vector"])
    b=n.new("ShaderNodeBump");b.inputs["Strength"].default_value=.14;b.inputs["Distance"].default_value=.000042
    l.new(tex.outputs["Fac"],b.inputs["Height"]);l.new(b.outputs["Normal"],p.inputs["Normal"])
    bpy.context.object.data.materials.append(bg)
    for label,pos,e,a,b,c in (
        ("Side silk key",(-.043,-.086,.087),1.84,.066,.142,(1.,.961,.891)),
        ("Long workplane line",(.062,.043,.048),.92,.025,.118,(.92,.962,1.)),
        ("Quiet underside fill",(.038,-.074,.035),.59,.067,.114,(1.,.94,.875)),
    ):
        d=bpy.data.lights.new(label,"AREA");d.shape="RECTANGLE";d.energy=e
        d.size=a;d.size_y=b;d.color=c
        o=bpy.data.objects.new(label,d);s.collection.objects.link(o);o.location=pos;orient(o,(0,0,.002))
    w=bpy.data.worlds.new("Studio only / low soft ambient")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.46,.45,.49,1)
    b.inputs["Strength"].default_value=.11
    d=bpy.data.cameras.new("Studio only camera");cam=bpy.data.objects.new("Studio only camera",d)
    s.collection.objects.link(cam);s.camera=cam
    d.type="ORTHO";d.clip_start=.00026;d.clip_end=2
    if view=="hero":
        cam.location=(.032,-.057,.051);orient(cam,(0,0,.0020));d.ortho_scale=.066
    elif view=="detail":
        cam.location=(.036,-.050,.022);orient(cam,(.008,0,.0023));d.ortho_scale=.039
    else:
        cam.location=(.028,-.057,.109);orient(cam,(0,0,.0023));d.ortho_scale=.077
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for x in pref.devices:x.use=x.type=="OPTIX" and "RTX" in x.name
    assert any(x.use for x in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples
    s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE";s.cycles.adaptive_threshold=.008
    s.view_settings.view_transform="AgX"
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(t);bpy.ops.render.render(write_still=True)
    print("H213 RENDER COMPLETE",t,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","use"),nargs="?")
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
