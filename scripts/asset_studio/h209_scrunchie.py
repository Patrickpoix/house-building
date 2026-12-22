"""H209 / Russet fold: original linen-weave scrunchie with internal elastic.
Blender after --: build | audit blend|glb | render blend|glb hero|detail
--project PATH [--rev r01] [--size 1920] [--samples 64].
Gathering is modeled through sleeve geometry, not from wear or cloth simulation.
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

ASSET="H209"
N=2048
P=576
Q=104
MM=.001
T=np.arange(P)*math.tau/P
PHI=np.arange(Q)*math.tau/Q
REFS=("https://www.slip.com/products/large-scrunchie-multi",
      "https://www.slip.com/products/skye-large-scrunchies")
NAMES=("Gathered linen sleeve","Hidden elastic ribbon","Raised sewn edge")
RELAXED=False


def frame():
    t=T
    C=np.c_[24.4*np.cos(t),21.9*np.sin(t),.23*np.sin(3*t)+.18*np.cos(2*t+.58)]
    r=np.c_[np.cos(t)/24.4,np.sin(t)/21.9,np.zeros(P)]
    r/=np.linalg.norm(r,axis=1)[:,None]
    g=21*t+.54*np.sin(3*t+.44)+.32*np.sin(8*t+.8)
    a=5.48+.26*np.sin(9*t)+.19*np.sin(g+.74)
    b=8.46+2.30*np.sin(g)+.63*np.sin(2*g+.42)+.42*np.sin(5*t)
    h=4.07+.70*np.sin(g+.73)+.26*np.sin(2*g-.14)+.155*np.cos(3*t)
    if RELAXED:
        # Outer folds have independently sized bunches. A lower envelope
        # supports smaller wrinkles so deep periodic sawteeth cannot recur.
        a=5.44+.28*np.sin(3*t+.39)+.13*np.sin(9*t-.17)+.075*np.sin(17*t+.69)
        b=8.66+.91*np.sin(2*t+.63)+.47*np.cos(4*t-.51)+.28*np.sin(7*t)
        h=4.05+.54*np.cos(3*t-.31)+.47*np.sin(5*t+.63)+.29*np.cos(8*t-.91)
        C[:,2]=.24*np.sin(2*t+.4)-.16*np.sin(5*t+.9)+.12*np.cos(7*t-.11)
    return C,r,a,b,h


def surface(phi,inner=False):
    C,r,a,b,h=frame()
    phi=np.atleast_1d(phi)
    c,s=np.cos(phi),np.sin(phi)
    inset=.34 if inner else 0.
    W=np.where(c[None,:]>=0.,b[:,None],a[:,None])-inset
    x=W*np.sign(c)[None,:]*np.abs(c)[None,:]**.70
    z=(h[:,None]-inset)*np.sign(s)[None,:]*np.abs(s)[None,:]**.70
    shuffle=np.zeros_like(x)
    if RELAXED:
        t=T[:,None]
        out=np.maximum(0.,c[None,:])
        # 17 wide fold packets, with discontinuous rhythm suppressed through
        # smoothly changing pitch, crest amplitude, bias and circumferential lean.
        phase=17*t+.83*np.sin(3*t-.2)+.64*np.sin(5*t+.38)+.37*np.sin(7*t+.69)
        fullness=np.clip(.88+.34*np.sin(2*t+.29)+.24*np.cos(5*t-.74)+.16*np.sin(9*t+.27),.25,1.51)
        lean=.86*np.sin(t+.48)+.38*np.cos(4*t-.27)+.23*np.sin(7*t)
        turn=phase+lean*s[None,:]+.42*np.sin(3*phi[None,:]+t)*out
        folds=fullness*(1.39*np.cos(turn)+.22*np.cos(2*turn-.51))
        detail=.17*np.sin(2.0*turn+1.14*np.cos(6*t)+4.7*s[None,:])
        detail+=.085*np.sin(3.0*turn+.73*np.sin(11*t)-3.2*s[None,:])
        x+=out**1.24*(folds+detail)
        # Crests wash diagonally over the top fabric before receding toward
        # the sewn inside. No perturbation changes the elastic landing region.
        lean_mask=out**1.3*(.65+.35*np.maximum(0.,s[None,:]))
        z+=lean_mask*(.72*fullness*np.cos(turn+.86)+.16*np.sin(2*turn+.24))
        shuffle=out**1.52*(.42*np.sin(turn+.75)+.27*np.sin(3*t-.91))*s[None,:]
    tangent=np.c_[-r[:,1],r[:,0],np.zeros(len(r))]
    o=C[:,None,:]+r[:,None,:]*x[...,None]+tangent[:,None,:]*shuffle[...,None]
    o[...,2]+=z
    return o


def elastic():
    C,n,a,b,h=frame()
    t=np.arange(46)*math.tau/46
    z=1.25*np.sin(t)[None,:]*np.ones((P,1))
    k=2/.70
    # The ribbon follows the inner surface of the actual sleeve. Both corners
    # clear the fabric; this expresses a realistic close-contained rest state.
    left=-(a[:,None]-.34)*(1-(np.abs(z)/(h[:,None]-.34))**k)**(1/k)
    x=left+.121+.94*(.5+.5*np.cos(t))[None,:]
    v=C[:,None,:]+n[:,None,:]*x[...,None];v[...,2]+=z
    return v


def thread():
    c=surface([2.04])[:,0,:]
    c[:,2]+=.056
    c+=frame()[1]*(-.02)
    t=np.roll(c,-1,axis=0)-np.roll(c,1,axis=0)
    t/=np.linalg.norm(t,axis=1)[:,None]
    up=np.broadcast_to(np.array([0.,0.,1.]),t.shape).copy()
    up-=t*np.sum(up*t,axis=1)[:,None];up/=np.linalg.norm(up,axis=1)[:,None]
    side=np.cross(up,t)
    radius=.123+.017*np.sin(94*T+.19*np.sin(7*T+.22))
    a=np.arange(18)*math.tau/18
    return c[:,None,:]+radius[:,None,None]*(np.cos(a)[None,:,None]*up[:,None,:]+
                                           np.sin(a)[None,:,None]*side[:,None,:])


def form():
    A=surface(PHI);B=surface(PHI,True);C=elastic();D=thread()
    dz=float(A[...,2].min())
    for e in (A,B,C,D):e[...,2]-=dz
    return A,B,C,D,dz


def image(path,payload,linear):
    data=np.ones((N,N,4),np.float32)
    data[:,:,:3]=payload if payload.ndim==3 else payload[:,:,None]
    im=bpy.data.images.new(path.stem,width=N,height=N,alpha=True)
    im.colorspace_settings.name="Non-Color" if linear else "sRGB"
    im.pixels.foreach_set(data.ravel());im.filepath_raw=str(path);im.file_format="PNG"
    if path.exists():raise FileExistsError(path)
    im.save();im.pack();im.filepath="//textures/"+path.name
    return im


def base_mat(name,clr,rough,sheen=0.):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    mat.diffuse_color=(*clr,1)
    p=mat.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=mat.diffuse_color
    p.inputs["Roughness"].default_value=rough
    p.inputs["Metallic"].default_value=0.
    p.inputs["IOR"].default_value=1.46
    p.inputs["Sheen Weight"].default_value=sheen
    p.inputs["Sheen Roughness"].default_value=.68
    return mat


def cloth_mat(out):
    # Linen thread directions map continuously across both circumferences.
    # The slight over/under alternation is real microsurface, not painted age.
    u=(np.arange(N,dtype=np.float32)+.5)[None,:]/N
    v=(np.arange(N,dtype=np.float32)+.5)[:,None]/N
    a,b=math.tau*u,math.tau*v
    fx=np.cos(176*a+.042*np.sin(5*b))
    fy=np.cos(52*b+.028*np.sin(7*a+.23))
    weave=.50*fx+.38*fy + .19*np.cos(88*a)*np.cos(26*b)*(fx-fy)
    tonal=np.sin(9*a-3*b)*np.sin(2*a+5*b+.39)
    f=(1+.103*weave+.018*tonal+.022*np.sin(12*a+16*b))
    c=(f[...,None]*np.array((.637,.304,.200),dtype=np.float32)).clip(0,1)
    rough=(.711-.056*weave+.018*tonal).clip(0,1)
    h=.018*weave+.0027*tonal
    dy,dx=np.gradient(h,40./N,147./N)
    normal=np.stack((-dx,-dy,np.ones_like(dx)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1)[...,None]
    mat=base_mat("Soft clay flax",(.637,.304,.20),.71,.25)
    tr=mat.node_tree;shader=tr.nodes["Principled BSDF"]
    for i,(key,dat,lin) in enumerate((("Base Color",c,False),("Roughness",rough,True),("Normal",.5+.5*normal,True))):
        x=tr.nodes.new("ShaderNodeTexImage");x.location=(-550,-260*i)
        x.image=image(out/"textures"/("H209_"+key.replace(" ","")+".png"),dat,lin)
        port=x.outputs["Color"]
        if key=="Normal":
            tang=tr.nodes.new("ShaderNodeNormalMap");tang.location=(-200,-260)
            tr.links.new(port,tang.inputs["Color"]);port=tang.outputs["Normal"]
        tr.links.new(port,shader.inputs[key])
    return mat


def mesh(name,parts,mat):
    f=[];uv=[];v=[];base=0
    for ring,inside in parts:
        m,n=ring.shape[:2];v.extend(ring.reshape(-1,3))
        for i in range(m):
            k=(i+1)%m;s,t=i/m,(i+1)/m
            for j in range(n):
                q=(j+1)%n;u,w=j/n,(j+1)/n
                face=(base+i*n+j,base+k*n+j,base+k*n+q,base+i*n+q)
                tex=((s,u),(t,u),(t,w),(s,w))
                if inside:face=face[::-1];tex=tex[::-1]
                f.append(face);uv.extend(tex)
        base+=m*n
    me=bpy.data.meshes.new(name)
    me.from_pydata((np.asarray(v)*MM).tolist(),[],f);me.update()
    assert not me.validate(verbose=True)
    layer=me.uv_layers.new(name="Continuous warp and weft")
    layer.data.foreach_set("uv",np.asarray(uv,dtype=np.float32).ravel())
    me.materials.append(mat)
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
    a,b,c,d,_=form()
    linen=cloth_mat(out)
    elastic_mat=base_mat("Hidden warm elastomer",(.59,.463,.34),.83)
    sewn=base_mat("Same-tone flax seam yarn",(.576,.259,.171),.76,.18)
    o=mesh("H209 "+NAMES[0],((a,False),(b,True)),linen)
    o["reference_urls"]="\n".join(REFS)
    o["design_note"]=("Original relaxed flax sleeve with 17 rounded, varying fold packets, inclined folds and contained elastic." if RELAXED else
                      "Original flax-rust volume, 21 body gathers, hollow sleeved wall, contained elastic and raised seam.")
    o["construction_scope"]="Procedural gathered rest shape, not fabric simulation."
    mesh("H209 "+NAMES[1],((c,False),),elastic_mat)
    mesh("H209 "+NAMES[2],((d,False),),sewn)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_extras=True,export_image_format="AUTO",export_tangents=True)
    print("H209 BUILD COMPLETE",out,flush=True)


def glb_info(path):
    with path.open("rb") as f:
        magic,v,total,n,kind=struct.unpack("<4sIIII",f.read(20))
        assert (magic,v,total,kind)==(b"glTF",2,path.stat().st_size,0x4e4f534a)
        d=json.loads(f.read(n))
    base=next(i for i in d["materials"] if i["name"]=="Soft clay flax")
    p=base["pbrMetallicRoughness"]
    ims=[p["baseColorTexture"]["index"],p["metallicRoughnessTexture"]["index"],base["normalTexture"]["index"]]
    buffers=[d["images"][d["textures"][i]["source"]]["bufferView"] for i in ims]
    assert len(set(buffers))==3 and all("uri" not in b for b in d["buffers"])


def load(out,mode):
    path=out/(ASSET+"."+mode)
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
        images=[i for i in bpy.data.images if i.source=="FILE"]
        assert len(images)==3 and all(i.packed_file and tuple(i.size)==(N,N) for i in images)
    else:
        glb_info(path);bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(path),merge_vertices=True)
    s=bpy.context.scene
    assert {o.name for o in s.objects}=={"H209 "+n for n in NAMES}
    return s


def geom(o,mode):
    b=bmesh.new()
    try:
        b.from_mesh(o.data);b.transform(o.matrix_world)
        raw=sum(not e.is_manifold for e in b.edges)
        if raw and mode=="glb":
            bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=9e-9)
        non=sum(not e.is_manifold for e in b.edges)
        deg=sum(f.calc_area()<1e-15 for f in b.faces)
        vol=b.calc_volume(signed=True)/MM**3
        assert not non and not deg and vol>0 and o.data.uv_layers,(o.name,non,deg,vol)
        assert len(o.data.materials)==1 and len(b.verts)-len(b.edges)+len(b.faces)==0
        xyz=np.array([tuple(v.co) for v in b.verts])/MM
        return BVHTree.FromBMesh(b),xyz,int(raw),float(vol)
    finally:
        b.free()


def ray(tree,p,v,limit):
    q,_,_,_=tree.ray_cast(Vector(np.array(p)*MM),Vector(v),limit*MM)
    return None if q is None else q


def audit(out,mode):
    s=load(out,mode)
    cover,band,seam=[geom(s.objects["H209 "+n],mode) for n in NAMES]
    shell=cover[0]
    assert not shell.overlap(band[0]),"Elastic touches or exits fabric"
    assert shell.overlap(seam[0]),"Unsupported stitch seam"
    bmin=band[1].min(0);bmax=band[1].max(0)
    assert np.all(cover[1].min(0)<bmin) and np.all(cover[1].max(0)>bmax)
    allverts=np.concatenate([cover[1],band[1],seam[1]])
    span=np.ptp(allverts,axis=0)
    assert abs(allverts[:,2].min())<.001 and 60<span[0]<75 and 56<span[1]<72 and 8<span[2]<13
    opening=0
    for rr in (0.,4.,9.,14.):
        for a in ([0] if rr==0 else np.arange(72)*math.tau/72):
            x,y=rr*math.cos(a),rr*math.sin(a)
            assert ray(shell,(x,y,-2),(0,0,1),19.) is None
            assert ray(band[0],(x,y,-2),(0,0,1),19.) is None
            opening+=1
    radius=[]
    for a in np.arange(128)*math.tau/128:
        hit=ray(shell,(0,0,4.70),(math.cos(a),math.sin(a),0),34.)
        assert hit is not None
        radius.append(1000*math.hypot(hit.x,hit.y))
    assert 15.5<min(radius)<18.5
    report=dict(mode=mode,app=bpy.app.version_string,parts=3,sleeve_wall_nominal_mm=.34,
                dimensions_mm=span.tolist(),aperture_vertical_rays=opening,
                radius_probes=len(radius),min_inside_aperture_radius_at_4_7_mm=min(radius),
                max_inside_aperture_radius_at_4_7_mm=max(radius),
                part_volume_mm3=[x[3] for x in (cover,band,seam)],
                raw_open_edges=sum(x[2] for x in (cover,band,seam)),
                limitation="Suspended topology/fit in one ideal rest pose. No stretch curve, durability or fibre certification.")
    data=json.dumps(report,indent=2,allow_nan=False)
    target=out/("audit-"+mode+".json")
    if not target.exists():
        with target.open("x",encoding="utf8") as f:f.write(data+"\n")
    print("H209 AUDIT PASS",data,flush=True)


def aim(o,at):
    o.rotation_euler=(Vector(at)-o.location).to_track_quat("-Z","Y").to_euler()


def render(out,mode,view,size,samples):
    target=out/(f"{mode}-{view}-{size}.png")
    if target.exists():raise FileExistsError(target)
    scene=load(out,mode)
    bpy.ops.mesh.primitive_plane_add(size=1,location=(0,0,-.00008))
    mat=bpy.data.materials.new("Studio only / deep mineral cocoa")
    mat.use_nodes=True;n=mat.node_tree.nodes;l=mat.node_tree.links
    p=n["Principled BSDF"];p.inputs["Base Color"].default_value=(.033,.022,.025,1)
    p.inputs["Roughness"].default_value=.93
    noise=n.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=3200.
    tex=n.new("ShaderNodeTexCoord");l.new(tex.outputs["Object"],noise.inputs["Vector"])
    bump=n.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.15
    bump.inputs["Distance"].default_value=.000065
    l.new(noise.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    bpy.context.object.data.materials.append(mat)
    alternate=view in ("drape","drape-detail")
    if alternate:
        # Keep the actual woven maps and height. Control only their reflected
        # sheen in memory to keep broad crease shadows instead of bright glare.
        cloth=scene.objects["H209 Gathered linen sleeve"].data.materials[0]
        n=cloth.node_tree.nodes
        l=cloth.node_tree.links
        p=n["Principled BSDF"]
        slot=p.inputs["Roughness"]
        previous=slot.links[0].from_socket if slot.is_linked else None
        if previous is not None:
            lift=n.new("ShaderNodeMath");lift.operation="MULTIPLY_ADD"
            lift.inputs[1].default_value=.83;lift.inputs[2].default_value=.222
            l.new(previous,lift.inputs[0]);l.new(lift.outputs[0],slot)
        else:slot.default_value=.82
        p.inputs["Sheen Weight"].default_value=.19
        p.inputs["Sheen Roughness"].default_value=.82
        print("H209 DRAPE PRESENTATION matte map×0.83+0.222; sheen 0.19/roughness 0.82; exposure -1.4",flush=True)
    lights=(
        (("Low side-back rake",(-.069,.043,.071),4.9,.083,.124,(1.,.952,.874)),
         ("Narrow silhouette return",(.062,.103,.049),3.2,.032,.115,(.925,.963,1.)),
         ("Very soft front fill",(.041,-.146,.090),.85,.15,.131,(1.,.97,.92)))
        if alternate else
        (("Raking flax highlights",(-.062,-.109,.081),2.12,.08,.133,(1.,.95,.883)),
         ("Gentle cool separation",(.107,-.016,.061),1.27,.045,.14,(.92,.96,1.)),
         ("Warm curved return",(.023,.123,.069),1.17,.074,.13,(1.,.972,.924))))
    for name,pos,e,w,h,c in lights:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e
        d.size=w;d.size_y=h;d.color=c
        o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=pos
        aim(o,(0,0,.005))
    world=bpy.data.worlds.new("Studio only / restrained fill")
    world.use_nodes=True;scene.world=world
    bg=world.node_tree.nodes["Background"];bg.inputs["Strength"].default_value=.136
    bg.inputs["Color"].default_value=(.46,.46,.48,1)
    d=bpy.data.cameras.new("Studio only / camera");o=bpy.data.objects.new("Studio only / camera",d)
    scene.collection.objects.link(o);scene.camera=o
    d.type="ORTHO";d.clip_start=.00035;d.clip_end=2.
    if view=="hero":
        o.location=(.024,-.069,.126);aim(o,(0,0,.0045));d.ortho_scale=.091
    elif view=="detail":
        o.location=(.016,-.083,.052);aim(o,(.001,-.020,.006));d.ortho_scale=.047
    elif view=="drape":
        o.location=(.044,-.099,.054);aim(o,(0,0,.0045));d.ortho_scale=.088
    else:
        o.location=(.013,-.089,.038);aim(o,(.002,-.018,.005));d.ortho_scale=.048
    scene.render.engine="CYCLES"
    p=bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type="OPTIX";p.refresh_devices()
    for x in p.devices:x.use=x.type=="OPTIX" and "RTX" in x.name
    assert any(x.use for x in p.devices)
    scene.cycles.device="GPU";scene.cycles.samples=samples
    scene.cycles.use_denoising=True;scene.cycles.denoiser="OPENIMAGEDENOISE";scene.cycles.adaptive_threshold=.008
    scene.view_settings.view_transform="AgX"
    if alternate:scene.view_settings.exposure=-1.4
    scene.render.resolution_x=size;scene.render.resolution_y=3*size//4
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGB"
    scene.render.filepath=str(target);bpy.ops.render.render(write_still=True)
    print("H209 RENDER COMPLETE",target,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","drape","drape-detail"),nargs="?")
    p.add_argument("--project",type=Path,default=Path.cwd())
    p.add_argument("--rev",default="r01")
    p.add_argument("--size",type=int,default=1920)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    RELAXED=int(a.rev[1:])>=2 if re.fullmatch(r"r[0-9]{2,3}",a.rev) else False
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
