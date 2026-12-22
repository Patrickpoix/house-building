"""H215 / Dawn station, an original single automatic-watch winder model.
Blender --: build | audit blend|glb | render blend|glb hero|detail
--project PATH [--rev r01] [--size 1920] [--samples 64].
Hero has an unbranded temporary watch fit witness, NOT part of the saved asset.
No motor, electronics, timing, charging or automatic-winding claims.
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

ASSET="H215"
N=2048
Q=192
A=np.arange(Q)*math.tau/Q
M=.001
ZC=85.
NAMES=("Rounded oak housing","Dark recessed base","Fixed bronze trim ring","Rotating cup",
       "Removable graphite cushion","Cushion mounting boss","Single selector")
REFS=("https://swisskubik.com/en/products/masterbox-oak-1-watch",
      "https://www.wolf1834.com/cub-winder")

# y, horizontal radius, vertical radius, power of polar outline.
# The outer corner blend is genuinely rounded square. The window rim
# transitions into a strictly circular bore and solid back.
BOX=(
    (63.2,5.0,5.0,.78),(63.2,20.,20.,.71),(63.2,46.,45.,.63),
    (63.2,67.,65.,.59),(63.2,75.4,71.9,.57),(62.9,76.98,74.36,.56),
    (61.96,77.95,75.93,.55),(60.27,78.73,77.31,.54),(58.16,79.,78.,.54),
    (48.,79.,78.,.54),(-45.8,79.,78.,.54),(-58.12,79.,78.,.54),
    (-60.27,78.70,77.76,.54),(-62.18,77.97,76.86,.55),
    (-63.55,77.01,75.99,.55),(-64.28,75.43,73.52,.57),
    (-64.48,72.65,70.40,.63),(-64.59,68.15,67.22,.73),
    (-64.57,63.3,63.05,.86),(-64.46,60.75,60.71,.95),(-64.28,59.65,59.65,1.),
    (-63.52,59.18,59.18,1.),(-62.43,58.72,58.72,1.),(-61.2,58.41,58.41,1.),
    (-59.45,58.20,58.20,1.),(-54.7,58.2,58.2,1.),(-38.,58.20,58.2,1.),
    (-20.0,58.20,58.20,1.),(-11.15,58.20,58.2,1.),(-8.2,58.06,58.06,1.),
    (-6.2,57.6,57.6,1.),(-3.7,56.2,56.2,1.),(-2.6,53.9,53.9,1.),
    (-2.16,49.5,49.5,1.),(-2.04,41.2,41.2,1.),(-2.,24.8,24.8,1.),(-2.,4.5,4.5,1.),
)
CUP=(
    (-11.12,4.0),(-11.12,29.0),(-11.12,47.3),(-11.12,52.5),(-11.24,54.31),
    (-11.66,55.50),(-12.37,56.23),(-13.91,56.68),(-18.06,56.84),
    (-49.6,56.84),(-55.88,56.82),(-57.41,56.74),(-58.63,56.53),
    (-59.10,56.1),(-59.3,55.08),(-59.28,53.02),(-59.13,51.87),
    (-58.85,51.03),(-58.17,50.56),(-57.17,50.31),(-55.2,50.28),
    (-48.09,50.25),(-30.77,50.25),(-25.48,50.25),(-21.5,50.1),
    (-19.6,49.72),(-18.76,48.51),(-18.31,46.49),(-18.27,37.28),
    (-18.27,23.37),(-18.27,4.5),
)
BEZEL=(
    (-64.29,57.98),(-64.31,59.03),(-64.27,59.66),(-64.23,60.38),
    (-64.35,60.72),(-64.77,60.96),(-65.14,61.08),(-65.85,60.88),
    (-66.13,60.51),(-66.40,59.94),(-66.43,59.17),(-66.42,58.34),
    (-66.35,57.97),(-66.16,57.61),(-65.89,57.46),(-65.54,57.38),
    (-64.88,57.38),(-64.57,57.53),
)
CUSHION=(
    (-22.5,3.,3.,.80),(-22.5,14,14,.72),(-22.54,20.0,21.2,.61),
    (-22.72,22.4,25.2,.57),(-23.66,24.6,29.1,.55),(-25.7,26.05,30.1,.54),
    (-30,26.91,30.87,.54),(-43.7,27.12,31.1,.54),
    (-51.2,27.02,30.94,.54),(-55.7,26.29,30.35,.55),
    (-59.1,24.88,28.72,.57),(-61.30,22.6,26.4,.59),
    (-62.48,19.44,23.8,.63),(-63.12,16.09,19.6,.68),
    (-63.38,10.22,13.86,.73),(-63.46,3.3,3.5,.85),
)
BOSS=(
    (-16.9,3.4),(-16.9,11.3),(-17.02,15.8),(-17.5,17.38),
    (-18.1,18.17),(-20.5,18.17),(-23.2,17.73),(-24.2,16.1),(-24.3,10.4),(-24.32,3.4),
)
KNOB=(
    (-61.7,1.2),(-61.7,4.8),(-62.14,5.86),(-62.6,6.21),
    (-64.12,6.57),(-65.80,6.58),(-66.55,6.43),(-67.12,6.07),
    (-67.44,5.61),(-67.52,4.78),(-67.52,1.35),
)


def outline(rows,cx=0.,cz=ZC,steps=4):
    data=[]
    for a,b in zip(rows[:-1],rows[1:]):
        data.extend(np.linspace(a,b,steps,endpoint=False))
    data=np.array([*data,rows[-1]])
    y,rx,rz,p=data.T
    c,s=np.cos(A),np.sin(A)
    xx=cx+rx[:,None]*np.sign(c)*np.abs(c)**p[:,None]
    zz=cz+rz[:,None]*np.sign(s)*np.abs(s)**p[:,None]
    return np.stack(np.broadcast_arrays(xx,y[:,None],zz),axis=-1)


def lathe(rows,cx=0.,cz=ZC,loop=False):
    path=(*rows,rows[0]) if loop else rows
    q=outline([(s,r,r,1.) for s,r in path],cx,cz,3)
    return q[:-1] if loop else q


def base_rings():
    ts=np.arange(120)*math.tau/120
    x=np.sign(np.cos(ts))*np.abs(np.cos(ts))**.54
    y=np.sign(np.sin(ts))*np.abs(np.sin(ts))**.54
    rz=((69.8,55.8,0.0),(71.4,57.4,0.15),(73.,58.70,.42),(74.5,59.32,1.10),
        (74.8,59.53,2.2),(74.9,59.60,5.9),(74.78,59.40,7.08),
        (74.31,59.03,8.10),(73.50,58.25,8.7),(72.,56.2,8.92))
    return np.array([np.c_[xx*x,yy*y,np.full(len(x),z)] for xx,yy,z in rz])


def shape():
    return (outline(BOX),base_rings(),lathe(BEZEL,loop=True),lathe(CUP),
            outline(CUSHION),lathe(BOSS),lathe(KNOB,52.8,19.7))


def material(label,col,rough,metal=0.,sheen=0.,coat=0.):
    m=bpy.data.materials.new(label);m.use_nodes=True;m.diffuse_color=(*col,1.)
    shader=m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value=m.diffuse_color
    shader.inputs["Roughness"].default_value=rough;shader.inputs["Metallic"].default_value=metal
    shader.inputs["Coat Weight"].default_value=coat;shader.inputs["Coat Roughness"].default_value=.23
    shader.inputs["Sheen Weight"].default_value=sheen;shader.inputs["Sheen Roughness"].default_value=.76
    return m


def texture(path,px,linear):
    im=bpy.data.images.new(path.stem,width=N,height=N,alpha=True)
    im.colorspace_settings.name="Non-Color" if linear else "sRGB"
    p=np.ones((N,N,4),np.float32)
    p[:,:,:3]=px if px.ndim==3 else px[:,:,None]
    im.pixels.foreach_set(p.ravel());im.filepath_raw=str(path);im.file_format="PNG"
    assert not path.exists()
    im.save();im.pack();im.filepath="//textures/"+path.name
    return im


def oak(out):
    q=(np.arange(N,dtype=np.float32)+.5)/N
    u,v=q[None,:],q[:,None]
    grain=17*v+.79*np.sin(11*u+.13)+.16*np.sin(27*u+6*v)+.080*np.sin(71*v+.5)
    late=np.exp(-(((grain%1)-.21)/.15)**2)
    noise=np.cos(math.tau*(173*v+.25*np.sin(93*u+.58)))
    pore=np.maximum(0,noise)**9*late
    mild=np.sin(19*v-3.4*u)*np.cos(8.3*u+4.7*v)
    rgb=(1+.063*mild-.103*late-.071*pore)[...,None]*np.array((.675,.490,.312),np.float32)
    rough=.451+.077*late+.033*mild+.037*pore
    h=.012*mild-.014*late-.026*pore
    dy,dx=np.gradient(h,171./N,185./N)
    norm=np.stack((-dx,-dy,np.ones_like(h)),axis=-1)
    norm/=np.linalg.norm(norm,axis=-1)[...,None]
    mat=material("Oiled warm oak longitudinal grain",(.675,.490,.312),.46)
    n=mat.node_tree.nodes;l=mat.node_tree.links;p=n["Principled BSDF"]
    for j,(slot,pix,data) in enumerate((("Base Color",rgb,False),("Roughness",rough,True),("Normal",.5+.5*norm,True))):
        x=n.new("ShaderNodeTexImage");x.location=(-520,-268*j)
        x.image=texture(out/"textures"/("H215_"+slot.replace(" ","")+".png"),pix,data)
        a=x.outputs["Color"]
        if slot=="Normal":
            b=n.new("ShaderNodeNormalMap");b.location=(-200,-380)
            l.new(a,b.inputs["Color"]);a=b.outputs["Normal"]
        l.new(a,p.inputs[slot])
    return mat


def surface(name,arr,mat,closed=False,zaxis=False,wood=False):
    m,n=arr.shape[:2]
    p=arr.reshape(-1,3)
    f=[];uv=[]
    def xy(v,a,k):
        x,y,z=v
        if wood:
            return ((x+85)/185.,((z-.18*(y+64))+15)/171.)
        return (k/max(1,m-1),a/n)
    for i in range(m if closed else m-1):
        j=(i+1)%m
        for a in range(n):
            b=(a+1)%n
            f.append((i*n+a,i*n+b,j*n+b,j*n+a))
            uv.extend((xy(arr[i,a],a,i),xy(arr[i,b],a+1,i),xy(arr[j,b],a+1,j),xy(arr[j,a],a,j)))
    if not closed:
        p=np.vstack((p,arr[0].mean(0),arr[-1].mean(0)))
        for i in (0,m-1):
            for a in range(n):
                b=(a+1)%n
                j,k=(b,a) if i==0 else (a,b)
                f.append((m*n+int(i>0),i*n+j,i*n+k))
                uv.extend((xy(arr[i].mean(0),0,i),xy(arr[i,j],j,i),xy(arr[i,k],k,i)))
    # The horizontal upholstery foot and accessory straps use the same
    # positive meridional winding in their own sections.
    me=bpy.data.meshes.new(name)
    me.from_pydata((p*M).tolist(),[],f);me.update()
    assert not me.validate(verbose=True),name
    t=me.uv_layers.new(name="Port and physical wrap")
    t.data.foreach_set("uv",np.asarray(uv,dtype=np.float32).ravel())
    me.materials.append(mat)
    for poly in me.polygons:poly.use_smooth=len(poly.vertices)==4
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
    return o


def make(out):
    oak0=oak(out)
    ox=material("Dark earthy graphite lining",(.069,.057,.053),.865,0.,.23)
    foot=material("Dark satin plinth rubber",(.092,.062,.055),.77)
    brass=material("Soft Champagne bronze",(.675,.479,.282),.287,1.)
    for i,(n,k,mat) in enumerate(zip(NAMES,shape(),(oak0,foot,brass,ox,ox,foot,brass))):
        o=surface("H215 "+n,k,mat,closed=(i==2),wood=(i==0))
        if not i:
            o["reference_urls"]="\n".join(REFS)
            o["design_note"]="Original single upright watch winder model with replaceable cushion and oil oak shell. The actuation is not simulated."
        if i in (3,4,5):
            # Origin at the rotor axis; orientation can be edited as a group.
            for v in o.data.vertices:v.co.z-=ZC*M
            o.location.z=ZC*M
            o["rotor_axis"]="Y"


def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    marker=out.parent/".gitignore"
    if not marker.exists():
        with marker.open("x",encoding="ascii") as f:f.write("*\n")
    assert marker.read_text(encoding="utf8").strip()=="*"
    out.mkdir(exist_ok=False);(out/"textures").mkdir()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    make(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_extras=True,export_image_format="AUTO",export_tangents=True)
    print("H215 BUILD COMPLETE",out,flush=True)


def glb(path):
    with path.open("rb") as f:
        magic,v,sz,n,k=struct.unpack("<4sIIII",f.read(20))
        assert (magic,v,sz,k)==(b"glTF",2,path.stat().st_size,0x4e4f534a)
        d=json.loads(f.read(n))
    mats=d["materials"]
    assert len(mats)==4 and all("uri" not in b for b in d["buffers"])
    m=next(z for z in mats if z["name"]=="Oiled warm oak longitudinal grain")
    p=m["pbrMetallicRoughness"]
    q=(m["normalTexture"]["index"],p["baseColorTexture"]["index"],p["metallicRoughnessTexture"]["index"])
    refs=[d["images"][d["textures"][i]["source"]]["bufferView"] for i in q]
    assert len(set(refs))==3


def load(out,mode):
    path=out/(ASSET+"."+mode)
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
        imgs=[i for i in bpy.data.images if i.source=="FILE"]
        assert len(imgs)==3 and all(i.packed_file and tuple(i.size)==(N,N) for i in imgs)
    else:
        glb(path);bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(path),merge_vertices=True)
    scene=bpy.context.scene
    assert {o.name for o in scene.objects}=={"H215 "+t for t in NAMES}
    return scene


def mesh_check(o,mode):
    bm=bmesh.new()
    try:
        bm.from_mesh(o.data);bm.transform(o.matrix_world)
        raw=sum(not e.is_manifold for e in bm.edges)
        if raw and mode=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=8e-9)
        bad=sum(not e.is_manifold for e in bm.edges)
        zero=sum(f.calc_area()<5e-14 for f in bm.faces)
        vol=bm.calc_volume(signed=True)/M**3
        assert not bad and not zero and vol>0 and o.data.uv_layers,(o.name,bad,zero,vol)
        return BVHTree.FromBMesh(bm),np.array([tuple(v.co) for v in bm.verts])/M,int(raw),float(vol)
    finally:
        bm.free()


def ray(box,p,d,R):
    p,_,_,_=box.ray_cast(Vector(np.asarray(p)*M),Vector(d),R*M)
    return None if p is None else np.array(p,dtype=np.float64)/M


def audit(out,mode):
    sc=load(out,mode)
    enclosure,foot,trim,cup,pad,plug,selector=[mesh_check(sc.objects["H215 "+x],mode) for x in NAMES]
    for bearing in (trim,enclosure):
        assert not bearing[0].overlap(cup[0])
    assert enclosure[0].overlap(foot[0]),"Unseated plinth"
    assert enclosure[0].overlap(trim[0]),"Unseated circular trim"
    assert enclosure[0].overlap(selector[0]),"Unseated selector"
    assert cup[0].overlap(plug[0]) and plug[0].overlap(pad[0])
    assert not cup[0].overlap(pad[0]),"Cushion rubs on cup wall"
    gap=[]
    for s in (-58.4,-54.2,-46.5,-32.0,-23.6,-14.9):
        for a in np.arange(64)*math.tau/64:
            c,z=math.cos(a),math.sin(a)
            b=ray(enclosure[0],(0,s,ZC),(c,0,z),59.4)
            rot=ray(cup[0],(57.6*c,s,ZC+57.6*z),(-c,0,-z),14)
            assert b is not None and rot is not None
            gap.append(math.hypot(b[0],b[2]-ZC)-math.hypot(rot[0],rot[2]-ZC))
    assert 1.15<min(gap)<1.6
    rim=[]
    for a in np.arange(64)*math.tau/64:
        c,z=math.cos(a),math.sin(a)
        h=ray(trim[0],(0,-65.27,ZC),(c,0,z),59.95)
        assert h is not None
        rim.append(math.hypot(h[0],h[2]-ZC))
    bodydepth=[]
    for x in (-18,0,18):
        for z in (ZC-18,ZC,ZC+18):
            v=ray(enclosure[0],(x,-72,z),(0,1,0),77.)
            assert v is not None and -2.13<v[1]< -1.95
            bodydepth.append(float(v[1]))
    rmax=float(np.hypot(pad[1][:,0],pad[1][:,2]-ZC).max())
    assert rmax<42.0 and min(rim)-rmax>15.0
    watched=7.0
    contact_frames=[]
    # Rotor and cushion extrema from actual loaded vertices after ideal rigid
    # rotation, with the fixed circular bore and circular trim as witnesses.
    for a in np.linspace(0,math.tau,73):
        c,s=math.cos(a),math.sin(a)
        x=pad[1][:,0]*c-(pad[1][:,2]-ZC)*s
        z=pad[1][:,0]*s+(pad[1][:,2]-ZC)*c
        contact_frames.append(float(min(rim)-np.hypot(x,z).max()))
    assert min(contact_frames)>15.0
    size=np.ptp(np.concatenate((enclosure[1],foot[1],trim[1],selector[1])),axis=0)
    r=dict(mode=mode,app=bpy.app.version_string,parts=7,station_dims_mm=size.tolist(),
           finite_rotor_rays=len(gap),rotor_radial_gap_min_mm=min(gap),
           trim_min_aperture_radius_mm=min(rim),pad_max_axis_radius_mm=rmax,
           rigid_rotor_virtual_pose_count=len(contact_frames),min_padded_rotation_clearance_mm=min(contact_frames),
           rear_wall_depth_checks=bodydepth,raw_open_edges=sum(x[2] for x in (enclosure,foot,trim,cup,pad,plug,selector)),
           construction="Removable digital cushion and rotor casing. No motor or timing claims; unbranded watch appears only in hero staging.")
    data=json.dumps(r,indent=2,allow_nan=False);receipt=out/("audit-"+mode+".json")
    if not receipt.exists():
        with receipt.open("x",encoding="utf8") as f:f.write(data+"\n")
    print("H215 AUDIT PASS",data,flush=True)


def witness():
    steel=material("Temporary brushed steel watch witness",(.55,.47,.31),.21,1.)
    dark=material("Temporary slate face",(.055,.073,.087),.49)
    warm=material("Temporary tobacco strap",(.195,.094,.062),.66)
    white=material("Temporary marks",(.70,.642,.531),.34)
    # A generic static size witness only, not a deliverable watch model.
    b=(( -63.8,1.),(-63.8,18.),(-64.1,18.7),(-65.3,19.1),(-68.,19.1),(-68.8,18.25),(-68.9,1.0))
    surface("Temporary watch housing",lathe(b),steel)
    face=((-68.8,1.),(-68.80,17.65),(-68.96,17.8),(-69.18,17.52),(-69.18,1.))
    surface("Temporary clean dial",lathe(face),dark)
    # Bands made as two wrapped readable pads, dark and deliberately unbranded.
    for s in (-1,1):
        q=np.linspace(0.,1.,45)
        y=-64.9+7.55*q*q
        z=ZC+s*(16.1+12.89*q)
        geom=[]
        for i,t in enumerate(q):
            u=np.arange(52)*math.tau/52
            geom.append(np.c_[9.4*np.cos(u),np.full(52,y[i])+1.12*np.sin(u),np.full(52,z[i])])
        a=np.array(geom)
        # This stage-only strip is kept independent of the pad and cup.
        surface("Temporary draped strap",a if s>0 else a[::-1],warm)
    for j in range(12):
        a=j*math.tau/12
        r=14.55
        b=((-69.10,.06),(-69.10,.67),(-69.18,.78),(-69.30,.78),(-69.44,.61),(-69.50,.06))
        surface("Temporary inset dial marker",lathe(b,r*math.cos(a),ZC+r*math.sin(a)),white)
    for alpha,long,w in ((.91,8.2,.69),(2.84,11.0,.48)):
        a=np.array((math.cos(alpha),0.,math.sin(alpha)));b=np.array((a[2],0.,-a[0]))
        c=np.array((0.,-69.54,ZC))
        P=np.array([c+b*w,c+a*long+b*w*.5,c+a*long-b*w*.5,c-b*w,])
        me=bpy.data.meshes.new("Temporary slim hands")
        me.from_pydata((P*M).tolist(),[],[(0,1,2,3)]);me.materials.append(white)
        o=bpy.data.objects.new("Temporary slim hands",me);bpy.context.scene.collection.objects.link(o)


def aim(o,t):
    o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()


def render(out,mode,view,size,samples):
    dst=out/(f"{mode}-{view}-{size}.png")
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode)
    if view=="hero":witness()
    bpy.ops.mesh.primitive_plane_add(size=4.,location=(0,0,-.00011))
    stage=bpy.data.materials.new("Studio only / plum grey surface");stage.use_nodes=True
    n=stage.node_tree.nodes;l=stage.node_tree.links
    p=n["Principled BSDF"];p.inputs["Base Color"].default_value=(.062,.043,.052,1)
    p.inputs["Roughness"].default_value=.934
    uv=n.new("ShaderNodeTexCoord");x=n.new("ShaderNodeTexNoise");x.inputs["Scale"].default_value=1740.
    l.new(uv.outputs["Object"],x.inputs["Vector"])
    b=n.new("ShaderNodeBump");b.inputs["Strength"].default_value=.13;b.inputs["Distance"].default_value=.000095
    l.new(x.outputs["Fac"],b.inputs["Height"]);l.new(b.outputs["Normal"],p.inputs["Normal"])
    bpy.context.object.data.materials.append(stage)
    for name,pos,power,a,b,c in (
        ("Warm broad loft key",(-.22,-.30,.33),29,.237,.37,(1.,.955,.878)),
        ("Interior soft strip",(.222,-.236,.25),15,.114,.29,(.935,.969,1.)),
        ("Gold line return",(.160,.166,.25),12,.149,.259,(1.,.966,.926)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=power;d.size=a;d.size_y=b;d.color=c
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0,-.018,.087))
    world=bpy.data.worlds.new("Studio only / soft warm ambient");world.use_nodes=True;s.world=world
    b=world.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.44,.45,.48,1);b.inputs["Strength"].default_value=.15
    d=bpy.data.cameras.new("Studio camera");o=bpy.data.objects.new("Studio camera",d)
    s.collection.objects.link(o);s.camera=o;d.type="ORTHO";d.clip_start=.00055;d.clip_end=6
    if view=="hero":
        o.location=(.146,-.390,.233);aim(o,(0,-.012,.081));d.ortho_scale=.241
    else:
        o.location=(.048,-.385,.145);aim(o,(.010,-.052,.080));d.ortho_scale=.183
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
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H215 RENDER COMPLETE",dst,flush=True)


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
