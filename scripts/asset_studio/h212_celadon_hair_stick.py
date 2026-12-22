"""H212 / Misted seed, maple hair stick with a socketed celadon-glaze end bead.
Blender --: build | audit blend|glb | render blend|glb hero|detail
--project PATH [--rev r01] [--size 1920] [--samples 64].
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

ASSET="H212"
N=2048
Q=120
A=np.arange(Q)*math.tau/Q
M=.001
CLEAN_PROFILE=False
NAMES=("Soft tapered maple shaft","Brass slip-on ferrule","Celadon socket ornament")
REFERENCES=(
    "https://wargo.jp/en/products/14007",
    "https://www.creema.jp/item/19356873/detail",
)
# X is insertion length, yz section radii. The shoulder stays planar enough for
# the ferrule. Tip starts with an explicit small round land, not a needle.
STEM=(
    (-70.5,.084,.084),(-70.471,.201,.20),(-70.375,.353,.35),(-70.21,.488,.485),
    (-69.95,.645,.636),(-69.59,.785,.78),(-69.1,.902,.896),(-68.4,1.038,1.022),
    (-67.30,1.157,1.13),(-65.9,1.256,1.212),(-62.1,1.395,1.31),
    (-55.,1.55,1.433),(-42.,1.808,1.642),(-26.,2.086,1.867),(-8.,2.34,2.053),
    (14.,2.55,2.195),(32.,2.69,2.31),(46.,2.74,2.40),(50.,2.728,2.402),
    (51.78,2.706,2.392),(52.20,2.666,2.366),(52.47,2.505,2.250),
    (52.68,1.77,1.756),(52.78,1.682,1.682),(53.08,1.681,1.681),
    (63.22,1.680,1.680),(65.49,1.678,1.678),(65.585,1.63,1.63),(65.62,1.51,1.51),
)
FERRULE=(
    (52.84,1.798,1.798),(52.84,2.40,2.40),(52.863,2.659,2.659),
    (52.922,2.787,2.787),(53.085,2.88,2.88),(53.27,2.927,2.927),
    (53.465,2.925,2.925),(53.53,2.871,2.871),(53.62,2.844,2.844),
    (53.88,2.858,2.858),(54.68,2.884,2.884),(54.92,2.914,2.914),
    (55.04,2.976,2.976),(55.22,3.006,3.006),(55.41,2.974,2.974),
    (55.62,2.911,2.911),(55.78,2.802,2.802),(55.84,2.602,2.602),
    (55.84,1.793,1.793),(55.721,1.732,1.732),(52.967,1.732,1.732),
)
# Begins on the closed bottom of the blind socket, proceeds toward the open
# base, then continues around the exterior to the rounded decorative nose.
GLAZE=(
    (66.80,.055,.055),(66.80,.88,.88),(66.799,1.34,1.34),(66.76,1.566,1.566),
    (66.66,1.700,1.700),(66.49,1.78,1.78),(66.12,1.799,1.799),
    (65.7,1.799,1.799),(56.45,1.799,1.799),(56.24,1.815,1.815),(56.04,1.877,1.877),
    (55.94,1.950,1.950),(55.94,2.482,2.43),(55.961,2.734,2.625),
    (56.055,2.924,2.761),(56.36,3.145,2.924),(56.84,3.379,3.086),
    (57.76,3.747,3.303),(59.45,4.17,3.52),(61.55,4.77,3.745),
    (64.02,5.398,3.91),(66.59,6.007,4.053),(69.37,6.333,4.120),(72.06,6.40,4.05),
    (74.81,6.147,3.904),(77.41,5.60,3.556),(79.76,4.845,3.115),(81.62,4.04,2.608),
    (83.07,3.14,2.085),(84.16,2.284,1.526),(84.797,1.501,1.072),
    (85.142,.879,.671),(85.297,.429,.349),(85.344,.135,.117),
)


def smooth(rows,sub=5,closed=False):
    # Sample curved but range-bounded segments to retain the true joint fits.
    f=np.array(rows)
    if closed:f=np.concatenate((f,f[:1]),axis=0)
    result=[]
    for i in range(len(f)-1):
        p,q=f[i],f[i+1]
        u=.47*(q-f[max(i-1,0)])
        v=.47*(f[min(i+2,len(f)-1)]-p)
        t=np.arange(sub)[:,None]/sub;s=1-t
        x=(1+2*t)*s*s*p+t*s*s*u+t*t*(3-2*t)*q-t*t*s*v
        x=np.maximum(np.minimum(p,q),np.minimum(np.maximum(p,q),x))
        result.extend(x)
    return np.array(result if closed else [*result,f[-1]])


def shape(rows,label,closed=False):
    r=smooth(rows,6,closed)
    x,y,z=r.T
    c,s=np.cos(A),np.sin(A)
    yy=y[:,None]*c;zz=z[:,None]*s
    if label==0:
        phase=np.maximum(0.,1.-((x+11.9)/64.)**2)
        yy+=.821*phase[:,None]*np.sin(.042*x[:,None]+.27)
        zz+=.553*phase[:,None]*np.cos(.024*x[:,None]+.66)
        mask=np.clip((52.4-x)/27.5,0.,1.)
        yy*=1.+.041*mask[:,None]*np.sin(3*A+.37)
        zz*=1.+.024*mask[:,None]*np.cos(3*A+.56)
    elif label==2:
        use=np.clip((np.arange(len(x))[:,None]-79)/36,0.,1.)
        large=np.clip((x[:,None]-60.0)/6.8,0.,1.)
        yy*=1.+use*large*(.091*np.cos(3*A+.45)+.053*np.cos(A+.56))
        zz*=1.+use*large*(.075*np.sin(2*A-.47)-.038*np.cos(3*A+.28))
        yy+=use[:,0,None]*large*(.41*np.sin(.151*x[:,None]+.32))
        zz+=use[:,0,None]*large*(.232*np.cos(.212*x[:,None]-1.16))
    rings=np.stack(np.broadcast_arrays(x[:,None],yy,zz),axis=-1)
    if CLEAN_PROFILE:
        # Clamping cubic samples at cylindrical shoulder/bore joins can land
        # multiple adjacent samples on one identical section. Drop those exact
        # rings before topology; never drop real dimensions or audit faces.
        step=np.max(np.linalg.norm(np.diff(rings,axis=0),axis=-1),axis=1)
        rings=rings[np.r_[True,step>1e-7]]
        if closed and np.max(np.linalg.norm(rings[-1]-rings[0],axis=-1))<=1e-7:
            rings=rings[:-1]
    return rings


def geo():
    return shape(STEM,0),shape(FERRULE,1,True),shape(GLAZE,2)


def layout():
    a,_,c=geo()
    ax=a.reshape(-1,3);cx=c.reshape(-1,3)
    lo,hi=-.14,.11
    def rotation(t):
        c,s=math.cos(t),math.sin(t)
        return np.array(((c,0,s),(0,1.,0),(-s,0,c)))
    for _ in range(36):
        mid=(lo+hi)*.5
        R=rotation(mid)
        delta=(cx@R.T)[:,2].min()-(ax@R.T)[:,2].min()
        if delta>0:lo=mid
        else:hi=mid
    R=rotation((lo+hi)*.5)
    zz=-min((k.reshape(-1,3)@R.T)[:,2].min() for k in geo())
    return R,np.array((-7.0,0,zz))


def image(path,payload,linear):
    img=bpy.data.images.new(path.stem,width=N,height=N,alpha=True)
    img.colorspace_settings.name="Non-Color" if linear else "sRGB"
    data=np.ones((N,N,4),np.float32)
    data[:,:,:3]=payload if payload.ndim==3 else payload[:,:,None]
    img.pixels.foreach_set(data.ravel());img.filepath_raw=str(path);img.file_format="PNG"
    assert not path.exists()
    img.save();img.pack();img.filepath="//textures/"+path.name
    return img


def mat(name,col,rough,metal,coat=0.):
    x=bpy.data.materials.new(name);x.use_nodes=True;x.diffuse_color=(*col,1)
    p=x.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=x.diffuse_color
    p.inputs["Metallic"].default_value=metal
    p.inputs["Roughness"].default_value=rough
    p.inputs["Coat Weight"].default_value=coat
    p.inputs["Coat Roughness"].default_value=.21
    p.inputs["IOR"].default_value=1.47
    return x


def wood(out):
    a=(np.arange(N,dtype=np.float32)+.5)[None,:]*math.tau/N
    b=(np.arange(N,dtype=np.float32)+.5)[:,None]
    base=12.*np.cos(a)+4.7*np.cos(2*a-.23)+2.8*np.sin(3*a+.69)
    grain=base+.51*np.sin(4.3*b+1.5*a)+.32*np.sin(11*b-.20*a)+.24*np.sin(26*a+.86)
    bands=np.exp(-((((grain*.410+.19*np.sin(17*b))%1)-.15)/.130)**2)
    flecks=np.maximum(0.,np.cos(73*a+21*b+.71*np.sin(4.*b)))**11
    body=.66*np.sin(16*a+.21*np.sin(9*b))+.34*np.cos(32*a+4*b)
    shade=1+.035*body-.083*bands-.058*flecks*bands
    rgb=shade[...,None]*np.array((.736,.524,.323),np.float32)
    rough=.426+.052*bands+.016*body+.03*flecks*bands
    heights=.006*body-.011*bands-.006*flecks*bands
    dy,dx=np.gradient(heights,136./N,16./N)
    norm=np.stack((-dx,-dy,np.ones_like(heights)),axis=-1)
    norm/=np.linalg.norm(norm,axis=-1)[...,None]
    m=mat("Honey maple oiled grain",(.736,.524,.323),.43,0.)
    t=m.node_tree;l=t.links;n=t.nodes;p=n["Principled BSDF"]
    for i,(slot,data,linear) in enumerate((("Base Color",rgb,False),("Roughness",rough,True),("Normal",.5+.5*norm,True))):
        o=n.new("ShaderNodeTexImage");o.location=(-560,-270*i)
        o.image=image(out/"textures"/("H212_"+slot.replace(" ","")+".png"),np.clip(data,0,1),linear)
        y=o.outputs["Color"]
        if slot=="Normal":
            norm=n.new("ShaderNodeNormalMap");norm.location=(-210,-430)
            l.new(y,norm.inputs["Color"]);y=norm.outputs["Normal"]
        l.new(y,p.inputs[slot])
    return m


def make(name,arr,ring,transform,material):
    R,C=transform
    p,n=arr.shape[:2];points=arr.reshape(-1,3);face=[];uv=[]
    d=arr[:,0].copy()
    steps=np.linalg.norm(np.roll(d,-1,axis=0)-d,axis=1)
    if not ring:steps[-1]=0
    arc=np.r_[0.,steps.cumsum()];arc/=arc[-1]
    for i in range(p if ring else p-1):
        j=(i+1)%p
        for a in range(n):
            b=(a+1)%n
            face.append((i*n+a,i*n+b,j*n+b,j*n+a))
            uv.extend(((a/n,arc[i]),((a+1)/n,arc[i]),((a+1)/n,arc[i+1]),(a/n,arc[i+1])))
    if not ring:
        points=np.vstack((points,arr[0].mean(0),arr[-1].mean(0)))
        for i in (0,p-1):
            for a in range(n):
                b=(a+1)%n;seq=(b,a) if i==0 else (a,b)
                face.append((p*n+int(i>0),i*n+seq[0],i*n+seq[1]))
                uv.append((.5,.5))
                for k in seq:uv.append((.5+.46*math.cos(k*math.tau/n),.5+.46*math.sin(k*math.tau/n)))
    me=bpy.data.meshes.new(name)
    me.from_pydata(((points@R.T+C)*M).tolist(),[],face);me.update()
    assert not me.validate(verbose=True)
    u=me.uv_layers.new(name="Physical circumferential arc")
    u.data.foreach_set("uv",np.asarray(uv,dtype=np.float32).ravel())
    me.materials.append(material)
    for poly in me.polygons:poly.use_smooth=True
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
    return o


def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    mark=out.parent/".gitignore"
    if not mark.exists():
        with mark.open("x",encoding="ascii") as f:f.write("*\n")
    assert mark.read_text(encoding="utf8").strip()=="*"
    out.mkdir(exist_ok=False);(out/"textures").mkdir()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    colors=(wood(out),mat("Satin deep brass ferrule",(.672,.454,.257),.27,1.),
            mat("Soft eucalyptus ceramic glaze",(.229,.386,.311),.286,0.,.23))
    P=layout()
    for i,(label,k,m) in enumerate(zip(NAMES,geo(),colors)):
        o=make("H212 "+label,k,i==1,P,m)
        if not i:
            o["reference_urls"]="\n".join(REFERENCES)
            o["design_note"]="Original single maple hair stick with blunt tip, slotted warm ferrule and blind-socket celadon end."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_extras=True,export_image_format="AUTO",export_tangents=True)
    print("H212 BUILD COMPLETE",out,flush=True)


def header(path):
    with path.open("rb") as f:
        magic,v,total,n,k=struct.unpack("<4sIIII",f.read(20))
        assert (magic,v,total,k)==(b"glTF",2,path.stat().st_size,0x4e4f534a)
        d=json.loads(f.read(n))
    m=next(a for a in d["materials"] if a["name"]=="Honey maple oiled grain")
    p=m["pbrMetallicRoughness"]
    idx=(m["normalTexture"]["index"],p["baseColorTexture"]["index"],p["metallicRoughnessTexture"]["index"])
    im=[d["images"][d["textures"][i]["source"]]["bufferView"] for i in idx]
    assert len(set(im))==3 and all("uri" not in x for x in d["buffers"])


def load(out,mode):
    k=out/(ASSET+"."+mode)
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(k),load_ui=False,use_scripts=False)
        files=[i for i in bpy.data.images if i.source=="FILE"]
        assert len(files)==3 and all(i.packed_file and tuple(i.size)==(N,N) for i in files)
    else:
        header(k);bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(k),merge_vertices=True)
    scene=bpy.context.scene
    assert {o.name for o in scene.objects}=={"H212 "+x for x in NAMES}
    return scene


def body(o,mode):
    b=bmesh.new()
    try:
        b.from_mesh(o.data);b.transform(o.matrix_world)
        raw=sum(not e.is_manifold for e in b.edges)
        if raw and mode=="glb":
            bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8e-9)
        broken=sum(not e.is_manifold for e in b.edges)
        zero=sum(f.calc_area()<5e-15 for f in b.faces)
        vol=b.calc_volume(signed=True)/M**3
        assert not broken and not zero and vol>0 and o.data.uv_layers,(o.name,broken,zero,vol)
        w=np.array([tuple(v.co) for v in b.verts])/M
        R,C=layout()
        loc=(w-C)@R
        for v,g in zip(b.verts,loc):v.co=Vector(g*M)
        b.normal_update()
        return BVHTree.FromBMesh(b),loc,w,int(raw),float(vol)
    finally:
        b.free()


def ray(tree,x,d,L):
    p,_,_,_=tree.ray_cast(Vector(np.array(x)*M),Vector(d),L*M)
    return None if p is None else np.array(p,dtype=np.float64)/M


def audit(out,mode):
    scene=load(out,mode)
    parts=[body(scene.objects["H212 "+k],mode) for k in NAMES]
    W,F,G=[p[0] for p in parts]
    assert not W.overlap(F) and not W.overlap(G) and not F.overlap(G)
    fit=[];clearance=dict(ferrule=[],glaze=[])
    for name,bore,xs in (("ferrule",F,(53.17,53.55,54.65,55.40)),("glaze",G,(56.52,58.44,60.88,63.92,65.21))):
        for x in xs:
            for a in np.arange(64)*math.tau/64:
                c,s=math.cos(a),math.sin(a)
                v=ray(bore,(x,0,0),(0,c,s),2.7)
                q=ray(W,(x,2.3*c,2.3*s),(0,-c,-s),2.8)
                assert v is not None and q is not None
                delta=math.hypot(v[1],v[2])-math.hypot(q[1],q[2])
                assert .040<delta<.15
                clearance[name].append(delta)
    for r in (0.,.64,1.47):
        for a in ([0.] if not r else np.arange(40)*math.tau/40):
            y=r*math.cos(a);z=r*math.sin(a)
            v=ray(G,(55.05,y,z),(1.,0,0),15.)
            assert v is not None and v[0]>66.45,"Blind socket obstructed too early"
            fit.append(float(v[0]-65.62))
    support=[float(p[2][:,2].min()) for p in parts]
    assert abs(support[0])<.005 and abs(support[2])<.005
    slope=[]
    for x in (-69.1,-65.9,-55.,-42.,-26.,-8.,14.,32.):
        a=[]
        for d in ((0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
            p=ray(W,(x,0,0),d,4.2)
            assert p is not None
            a.append(float(abs(p[1] if d[1] else p[2])))
        slope.append(float((a[0]+a[1]+a[2]+a[3])/4))
    assert all(j>i for i,j in zip(slope,slope[1:]))
    rep=dict(mode=mode,app=bpy.app.version_string,dimensions_mm=np.ptp(np.concatenate([p[2] for p in parts]),axis=0).tolist(),
             parts=3,radii_taper_mm=slope,shaft_bore_pairs={k:len(v) for k,v in clearance.items()},
             min_ferrule_clearance_mm=min(clearance["ferrule"]),min_ceramic_socket_clearance_mm=min(clearance["glaze"]),
             blind_socket_clearance_min_mm=min(fit),blind_socket_pass_rays=len(fit),floor_contacts_mm=support,
             part_volume_mm3=[p[4] for p in parts],raw_open=sum(p[3] for p in parts),
             caveat="Digital blunt shaft, measured socket clearance and supported display only; no real grip/wear or hair dynamics claim.")
    data=json.dumps(rep,indent=2,allow_nan=False)
    receipt=out/("audit-"+mode+".json")
    if not receipt.exists():
        with receipt.open("x",encoding="utf8") as f:f.write(data+"\n")
    print("H212 AUDIT PASS",data,flush=True)


def aim(o,t):
    o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()


def render(out,mode,view,size,samples):
    p=out/(f"{mode}-{view}-{size}.png")
    if p.exists():raise FileExistsError(p)
    scene=load(out,mode)
    bpy.ops.mesh.primitive_plane_add(size=1,location=(0,0,-.00006))
    stage=bpy.data.materials.new("Studio only / charcoal plum")
    stage.use_nodes=True
    n=stage.node_tree.nodes;link=stage.node_tree.links
    p0=n["Principled BSDF"];p0.inputs["Base Color"].default_value=(.039,.025,.031,1)
    p0.inputs["Roughness"].default_value=.94
    tx=n.new("ShaderNodeTexNoise");tx.inputs["Scale"].default_value=3200.
    uv=n.new("ShaderNodeTexCoord");link.new(uv.outputs["Object"],tx.inputs["Vector"])
    b=n.new("ShaderNodeBump");b.inputs["Strength"].default_value=.13;b.inputs["Distance"].default_value=.000075
    link.new(tx.outputs["Fac"],b.inputs["Height"]);link.new(b.outputs["Normal"],p0.inputs["Normal"])
    bpy.context.object.data.materials.append(stage)
    for name,loc,e,w,h,c in (
        ("Silk side key",(-.039,-.143,.196),7.4,.16,.291,(1.,.955,.889)),
        ("Cool clay return",(.114,.035,.114),4.3,.063,.196,(.94,.97,1.)),
        ("Quiet shaft strip",(-.13,.103,.109),3.7,.067,.21,(1.,.946,.890)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e
        d.size=w;d.size_y=h;d.color=c
        o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=loc
        aim(o,(0,0,.005))
    w=bpy.data.worlds.new("Studio only / soft ambient");w.use_nodes=True;scene.world=w
    bg=w.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.45,.46,.49,1)
    bg.inputs["Strength"].default_value=.12
    d=bpy.data.cameras.new("Studio camera");cam=bpy.data.objects.new("Studio camera",d)
    scene.collection.objects.link(cam);scene.camera=cam
    d.type="ORTHO";d.clip_start=.0003;d.clip_end=3.
    if view=="hero":
        cam.location=(.022,-.082,.177);aim(cam,(0,0,.004));d.ortho_scale=.184
    else:
        cam.location=(.096,-.056,.092);aim(cam,(.062,0,.006));d.ortho_scale=.061
    scene.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for x in pref.devices:x.use=x.type=="OPTIX" and "RTX" in x.name
    assert any(x.use for x in pref.devices)
    scene.cycles.device="GPU";scene.cycles.samples=samples
    scene.cycles.use_denoising=True;scene.cycles.denoiser="OPENIMAGEDENOISE";scene.cycles.adaptive_threshold=.008
    scene.view_settings.view_transform="AgX"
    scene.render.resolution_x=size;scene.render.resolution_y=3*size//4;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGB"
    scene.render.filepath=str(p);bpy.ops.render.render(write_still=True)
    print("H212 RENDER COMPLETE",p,flush=True)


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
    CLEAN_PROFILE=int(a.rev[1:])>=2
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
