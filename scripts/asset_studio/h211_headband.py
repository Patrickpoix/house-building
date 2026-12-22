"""H211 / Oat arc, padded upholstered headband, original laid-flat rest state.
Blender args: build | audit blend|glb | render blend|glb hero|detail
--project PATH [--rev r01] [--size 1920] [--samples 64].
Wrapped cover, nylon core, ribbed scalp lining, and seam are editable bodies.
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

ASSET="H211"
N=2048
S=330
Q=96
MM=.001
BEG=.755
END=math.tau-.742
NAMES=("Padded woven sleeve","Concealed spring nylon core","Scalp grip liner","Crown edge stitch")
REFS=(
    "https://www.jenniferbehr.com/products/tori-headband-in-velvet-topaz",
    "https://www.jenniferbehr.com/products/tori-headband-in-velvet-black",
    "https://www.neimanmarcus.com/p/lele-sadoughi-alice-velvet-padded-headband-prod276660870",
)


def frame(t):
    c=np.c_[66.2*np.sin(t),63.0*-np.cos(t),.19*np.sin(2*t+.13)+.16*np.sin(3*t)]
    n=np.c_[np.sin(t)/66.2,-np.cos(t)/63.0,0.*t]
    n/=np.linalg.norm(n,axis=1)[:,None]
    q=(.5-.5*np.cos(t))
    inner=2.00+.30*q+.08*np.cos(3*t+.1)
    outer=2.97+2.58*q+.26*np.sin(t-.16)+.06*np.sin(5*t)
    wide=6.55+5.30*q+.40*np.sin(t+.26)
    return c,n,inner,outer,wide


def outer_scale(t,lo,hi,r):
    d=np.minimum(t-lo,hi-t)*64.
    # Flattened oval ends close into small soft textile tips over the core.
    a=np.clip(d/r,0.,1.)
    return np.sqrt(np.maximum(0.,1.-(1.-a)**2))


def shell(t,phi,inner=False,lo=BEG,hi=END):
    root,n,mn,mx,w=frame(t)
    boundary=outer_scale(t,lo,hi,3.02 if inner else 2.75)
    a,b=np.cos(phi),np.sin(phi)
    r=(np.where(a[None,:]>=0.,mx[:,None],mn[:,None])-.39*inner)*np.sign(a)*np.abs(a)**.73
    # Narrow textile shaping at the sides; center remains deliberately clean.
    z=(w[:,None]-.40*inner)*np.sign(b)*np.abs(b)**.73
    cap=np.maximum(0.,a)[None,:]**1.6
    r+=.078*cap*np.sin(12*t[:,None]+.60*np.sin(5*t[:,None])+3.7*b[None,:])
    z+=.125*cap*np.sin(4*t[:,None]+.42*np.cos(3.2*b[None,:]))*np.abs(b)
    p=root[:,None,:]+n[:,None,:]*(r*boundary[:,None])[...,None]
    p[...,2]+=z*boundary[:,None]
    return p


def core():
    a,b=BEG+.124,END-.124;t=np.linspace(a,b,S-16)
    root,n,_,_,w=frame(t)
    scale=outer_scale(t,a,b,2.35)
    ph=np.arange(48)*math.tau/48;x,y=np.cos(ph),np.sin(ph)
    radial=.83*np.sign(x)*np.abs(x)**.68
    depth=(.62*w[:,None])*np.sign(y)[None,:]*np.abs(y)[None,:]**.68
    v=root[:,None,:]+n[:,None,:]*(scale[:,None,None]*radial[None,:,None])
    v[...,2]+=depth*scale[:,None]
    return v


def liner():
    a,b=BEG+.037,END-.037;t=np.linspace(a,b,S+8)
    root,n,m,_,w=frame(t)
    sc=outer_scale(t,a,b,2.58)
    ph=np.arange(58)*math.tau/58
    X,Y=np.cos(ph)[None,:],np.sin(ph)[None,:]
    z=w[:,None]*.594*np.sign(Y)*np.abs(Y)**.75*sc[:,None]
    p=2/.73
    shape=outer_scale(t,BEG,END,2.75)
    true_inner=-(m[:,None]*shape[:,None])*np.maximum(0.,1.-(np.abs(z)/(w[:,None]*shape[:,None]))**p)**(1./p)
    ribs=.177*np.exp(-((np.sin(22.*(t[:]-a)+.17*np.cos(3*t)))/.36)**2)
    x=true_inner-.104+(sc[:,None]*(.395*X-ribs[:,None]*np.maximum(0.,-X)))
    v=root[:,None,:]+n[:,None,:]*x[...,None];v[...,2]+=z
    return v


def thread(t):
    c=shell(t,np.array((.94,)))[:,0,:]
    c[:,2]+=.036
    c+=frame(t)[1]*.059
    vec=np.gradient(c,axis=0);vec/=np.linalg.norm(vec,axis=1)[:,None]
    up=np.tile((0.,0.,1.),(len(t),1));up-=vec*np.sum(up*vec,axis=1)[:,None]
    up/=np.linalg.norm(up,axis=1)[:,None]
    side=np.cross(up,vec)
    x=np.arange(18)*math.tau/18
    r=.158+.024*np.sin(101*t)
    return c[:,None,:]+r[:,None,None]*(up[:,None,:]*np.cos(x)[None,:,None]+side[:,None,:]*np.sin(x)[None,:,None])


def form():
    a=BEG;b=END;t=np.linspace(a,b,S+2)
    ph=np.arange(Q)*math.tau/Q
    out=shell(t,ph)
    b0,b1=BEG+.081,END-.081
    inn=shell(np.linspace(b0,b1,S-9),ph,True,b0,b1)
    pin=core()
    line=liner()
    sewn=thread(np.linspace(a+.075,b-.075,S+45))
    dz=min(x[...,2].min() for x in (out,pin,line,sewn))
    return (out,inn,pin,line,sewn),float(dz)


def mat(name,color,rough,sheen=0.):
    m=bpy.data.materials.new(name);m.use_nodes=True
    m.diffuse_color=(*color,1)
    p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=m.diffuse_color
    p.inputs["Roughness"].default_value=rough
    p.inputs["Sheen Weight"].default_value=sheen
    p.inputs["Sheen Roughness"].default_value=.68
    p.inputs["Metallic"].default_value=0.
    return m


def save_map(p,x,linear):
    assert not p.exists()
    img=bpy.data.images.new(p.stem,width=N,height=N,alpha=True)
    img.colorspace_settings.name="Non-Color" if linear else "sRGB"
    rgba=np.ones((N,N,4),np.float32)
    rgba[:,:,:3]=x if x.ndim==3 else x[:,:,None]
    img.pixels.foreach_set(rgba.ravel());img.filepath_raw=str(p);img.file_format="PNG"
    img.save();img.pack();img.filepath="//textures/"+p.name
    return img


def textile(out):
    a=(np.arange(N,dtype=np.float32)+.5)[None,:]*math.tau/N
    b=(np.arange(N,dtype=np.float32)+.5)[:,None]*math.tau/N
    wa=np.cos(361*a+.071*np.sin(13*b+.32))
    we=np.cos(49*b+.044*np.sin(8*a+.2))
    structure=.59*wa+.31*we+.21*np.cos(180*a)*np.cos(25*b)*(we-wa)
    jitter=.65*np.sin(74*a+15*b)*np.cos(7*a-2*b)
    h=.017*structure+.0024*jitter
    dy,dx=np.gradient(h,39./N,303./N)
    normal=np.stack((-dx,-dy,np.ones_like(h)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1)[...,None]
    rgb=(1.+.094*structure+.029*jitter)[...,None]*np.array((.695,.501,.354),np.float32)
    rough=.708+.044*structure+.013*jitter
    m=mat("Oat linen sateen",(.695,.501,.354),.71,.24)
    n=m.node_tree.nodes;l=m.node_tree.links
    p=n["Principled BSDF"]
    for j,(slot,vals,noncol) in enumerate((("Base Color",rgb,False),("Roughness",rough,True),("Normal",.5+.5*normal,True))):
        x=n.new("ShaderNodeTexImage");x.location=(-510,-280*j)
        x.image=save_map(out/"textures"/("H211_"+slot.replace(" ","")+".png"),vals,noncol)
        y=x.outputs["Color"]
        if slot=="Normal":
            x=n.new("ShaderNodeNormalMap");x.location=(-205,-390)
            l.new(y,x.inputs["Color"]);y=x.outputs["Normal"]
        l.new(y,p.inputs[slot])
    return m


def mesh(name,surfaces,dz,material):
    verts=[];f=[];uv=[]
    for grid,inside,poles in surfaces:
        base=len(verts)
        if poles:
            first,last=grid[0,0],grid[-1,0]
            rr=grid[1:-1]
        else:
            rr=grid
            first,last=rr[0].mean(0),rr[-1].mean(0)
        m,q=rr.shape[:2]
        verts.extend(rr.reshape(-1,3))
        verts.extend((first,last))
        for i in range(m-1):
            for a in range(q):
                b=(a+1)%q
                face=(base+i*q+a,base+(i+1)*q+a,base+(i+1)*q+b,base+i*q+b)
                seq=((i/m,a/q),((i+1)/m,a/q),((i+1)/m,(a+1)/q),(i/m,(a+1)/q))
                f.append(face[::-1] if inside else face);uv.extend(seq[::-1] if inside else seq)
        for i in (0,m-1):
            for a in range(q):
                b=(a+1)%q
                seq=(a,b) if i==0 else (b,a)
                if inside:seq=seq[::-1]
                f.append((base+m*q+int(i>0),base+i*q+seq[0],base+i*q+seq[1]))
                uv.extend(((i/(m-1),(a+.5)/q),(i/(m-1),seq[0]/q),(i/(m-1),seq[1]/q)))
    pos=np.array(verts);pos[:,2]-=dz
    me=bpy.data.meshes.new(name)
    me.from_pydata((pos*MM).tolist(),[],f);me.update()
    assert not me.validate(verbose=True)
    layer=me.uv_layers.new(name="Length / textile cross-section")
    layer.data.foreach_set("uv",np.asarray(uv,dtype=np.float32).ravel())
    me.materials.append(material)
    for p in me.polygons:p.use_smooth=True
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
    return o


def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    marker=out.parent/".gitignore"
    if not marker.exists():
        with marker.open("x",encoding="ascii") as f:f.write("*\n")
    assert marker.read_text(encoding="utf8").strip()=="*"
    out.mkdir(exist_ok=False);(out/"textures").mkdir()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    (A,B,C,D,E),dz=form()
    cover=mesh("H211 "+NAMES[0],((A,False,True),(B,True,True)),dz,textile(out))
    cover["reference_urls"]="\n".join(REFS)
    cover["design_note"]="Original oat textile outer sleeve, nylon core, soft interior gripper and edge seam. No real fit guarantee."
    mesh("H211 "+NAMES[1],((C,False,True),),dz,mat("Hidden flex nylon",(.646,.522,.412),.56))
    mesh("H211 "+NAMES[2],((D,False,True),),dz,mat("Camel felt lining",(.531,.349,.225),.85,.28))
    mesh("H211 "+NAMES[3],((E,False,False),),dz,mat("Matching warm stitch yarn",(.663,.451,.294),.75,.17))
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_extras=True,export_image_format="AUTO",export_tangents=True)
    print("H211 BUILD COMPLETE",out,flush=True)


def glb_info(path):
    with path.open("rb") as f:
        magic,v,length,chunk,k=struct.unpack("<4sIIII",f.read(20))
        assert (magic,v,length,k)==(b"glTF",2,path.stat().st_size,0x4e4f534a)
        d=json.loads(f.read(chunk))
    m=next(m for m in d["materials"] if m["name"]=="Oat linen sateen")
    p=m["pbrMetallicRoughness"]
    idx=(m["normalTexture"]["index"],p["baseColorTexture"]["index"],p["metallicRoughnessTexture"]["index"])
    buffers=[d["images"][d["textures"][x]["source"]]["bufferView"] for x in idx]
    assert len(set(buffers))==3 and all("uri" not in x for x in d["buffers"])


def load(out,mode):
    p=out/(ASSET+"."+mode)
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
        imgs=[i for i in bpy.data.images if i.source=="FILE"]
        assert len(imgs)==3 and all(i.packed_file and tuple(i.size)==(N,N) for i in imgs)
    else:
        glb_info(p);bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
    scene=bpy.context.scene
    assert {o.name for o in scene.objects}=={"H211 "+n for n in NAMES}
    return scene


def geom(o,mode):
    b=bmesh.new()
    try:
        b.from_mesh(o.data);b.transform(o.matrix_world)
        raw=sum(not e.is_manifold for e in b.edges)
        if raw and mode=="glb":
            bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1e-8)
        nm=sum(not e.is_manifold for e in b.edges)
        z=sum(p.calc_area()<3e-15 for p in b.faces)
        vol=b.calc_volume(signed=True)/MM**3
        assert not nm and not z and vol>0 and o.data.uv_layers,(o.name,nm,z,vol)
        return BVHTree.FromBMesh(b),np.array([tuple(v.co) for v in b.verts])/MM,int(raw),float(vol)
    finally:
        b.free()


def ray(tree,p,d,L):
    p,_,_,_=tree.ray_cast(Vector(np.array(p)*MM),Vector(d),L*MM)
    return None if p is None else np.array(p)/MM


def audit(out,mode):
    s=load(out,mode)
    outer,core0,liner0,seam=[geom(s.objects["H211 "+n],mode) for n in NAMES]
    assert not outer[0].overlap(core0[0]),"Core penetrates sleeve"
    assert outer[0].overlap(liner0[0]) and outer[0].overlap(seam[0]),"Detached liner/seam"
    assert not core0[0].overlap(liner0[0])
    sample=np.concatenate((outer[1],liner0[1],seam[1]))
    w=np.ptp(sample,axis=0)
    assert 132<w[0]<151 and 104<w[1]<128 and 20<w[2]<29
    shell=outer[0]
    mid=float(np.median(outer[1][:,2]))
    directions=np.linspace(BEG+.146,END-.146,151)
    r=[]
    for a in directions:
        for dz in (-1.0,0.,1.0):
            d=(math.sin(a),-math.cos(a),0.)
            got=ray(liner0[0],(0,0,mid+dz),d,76.)
            assert got is not None
            r.append(math.hypot(got[0],got[1]))
            assert ray(shell,(0,0,mid+dz),d,76.) is not None
    relative=np.hypot(liner0[1][:,0]/60.9,liner0[1][:,1]/58.35)
    assert float(relative.min())>1.009
    rays=0
    for x in np.linspace(-34,34,17):
        for dz in (-3.,0.,3.):
            assert ray(shell,(x,-84.,mid+dz),(0,1,0),110.) is None
            rays+=1
    result=dict(mode=mode,app=bpy.app.version_string,dimensions_mm=w.tolist(),parts=4,
                radial_inner_liner_probes=len(r),open_tail_probes=rays,
                liner_radius_mm=[float(min(r)),float(max(r))],rigid_head_proxy_diameters_mm=[121.8,116.7],
                min_lining_normalized_reference_clearance=float(relative.min()-1),
                raw_open_edges=sum(z[2] for z in (outer,core0,liner0,seam)),
                parts_volume_mm3=[z[3] for z in (outer,core0,liner0,seam)],
                caveat="Open rest shape only; sampled shape clearance, not real ergonomics or spring deformation.")
    data=json.dumps(result,indent=2,allow_nan=False)
    receipt=out/("audit-"+mode+".json")
    if not receipt.exists():
        with receipt.open("x",encoding="utf8") as f:f.write(data+"\n")
    print("H211 AUDIT PASS",data,flush=True)


def aim(o,t):
    o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()


def render(out,mode,view,size,samples):
    t=out/(f"{mode}-{view}-{size}.png")
    if t.exists():raise FileExistsError(t)
    scene=load(out,mode)
    bpy.ops.mesh.primitive_plane_add(size=2,location=(0,0,-.00006))
    m=bpy.data.materials.new("Studio only / dark Mulberry umber")
    m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links
    p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.047,.028,.037,1)
    p.inputs["Roughness"].default_value=.95
    uv=n.new("ShaderNodeTexCoord")
    tx=n.new("ShaderNodeTexNoise");tx.inputs["Scale"].default_value=2700.
    l.new(uv.outputs["Object"],tx.inputs["Vector"])
    z=n.new("ShaderNodeBump");z.inputs["Strength"].default_value=.12;z.inputs["Distance"].default_value=.000079
    l.new(tx.outputs["Fac"],z.inputs["Height"]);l.new(z.outputs["Normal"],p.inputs["Normal"])
    bpy.context.object.data.materials.append(m)
    for label,loc,energy,width,height,c in (
        ("Woven warm side key",(-.17,-.22,.23),12.8,.195,.31,(1.,.952,.895)),
        ("Soft far rim",(.22,.13,.14),6.8,.104,.24,(.925,.962,1.)),
        ("Quiet near fill",(.06,-.25,.090),4.4,.112,.221,(1.,.974,.923)),
    ):
        d=bpy.data.lights.new(label,"AREA");d.shape="RECTANGLE";d.energy=energy
        d.size=width;d.size_y=height;d.color=c
        o=bpy.data.objects.new(label,d);scene.collection.objects.link(o);o.location=loc;aim(o,(0,.01,.012))
    w=bpy.data.worlds.new("Studio only / low ambient")
    scene.world=w;w.use_nodes=True
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.46,.46,.49,1);b.inputs["Strength"].default_value=.11
    d=bpy.data.cameras.new("Studio only camera");o=bpy.data.objects.new("Studio only camera",d)
    scene.collection.objects.link(o);scene.camera=o
    d.type="ORTHO";d.clip_start=.0004;d.clip_end=3.
    if view=="hero":
        o.location=(.072,-.17,.222);aim(o,(0,.008,.010));d.ortho_scale=.202
    else:
        o.location=(.083,-.17,.102);aim(o,(.035,-.021,.011));d.ortho_scale=.089
    scene.render.engine="CYCLES"
    p=bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type="OPTIX";p.refresh_devices()
    for x in p.devices:x.use=x.type=="OPTIX" and "RTX" in x.name
    assert any(x.use for x in p.devices)
    scene.cycles.device="GPU";scene.cycles.samples=samples
    scene.cycles.use_denoising=True;scene.cycles.denoiser="OPENIMAGEDENOISE";scene.cycles.adaptive_threshold=.008
    scene.view_settings.view_transform="AgX"
    scene.render.resolution_x=size;scene.render.resolution_y=3*size//4;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGB"
    scene.render.filepath=str(t);bpy.ops.render.render(write_still=True)
    print("H211 RENDER COMPLETE",t,flush=True)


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
