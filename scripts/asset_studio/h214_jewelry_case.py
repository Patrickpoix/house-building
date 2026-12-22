"""H214 / Oat key, a hinged ash jewelry case with functional velvet ring rolls.
Blender after --: build | audit blend|glb | render blend|glb hero|detail
--project PATH [--rev r01] [--size 1920] [--samples 64].
All moving pieces retain a local origin on the hinge, and are saved open.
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

ASSET="H214"
MM=.001
N=2048
PIV=np.array((0.,61.0,43.75))
OPEN=math.radians(-102)
NROWS=6
ROW_STEP=13.45
REFS=(
    "https://stackers.com/taupe-classic-jewellery-box-set-of-984",
    "https://www.potterybarn.com/products/mckenna-large-jewelry-box/",
)
WALL=(
    (4.8,4.8,2.1,0.,0), (22,18,4.8,0.,0),(72,46,9.8,0.,0),
    (85.,54.6,12.1,0.,0),(87.5,56.1,13.0,.16,0),(88.8,57.6,13.7,.63,0),
    (89.64,58.47,14.0,1.42,0),(89.94,58.94,14.2,2.9,0),
    (90.,59.,14.3,4.20,0),(90.,59.,14.3,34.98,1),(89.99,58.98,14.2,40.27,1),
    (89.886,58.87,14.2,41.32,1),(89.62,58.60,13.95,41.78,1),
    (89.15,58.13,13.55,42.08,1),(88.69,57.69,13.06,42.12,0),
    (85.65,54.65,11.12,42.12,0),(82.50,51.50,9.16,42.12,0),
    (81.79,50.89,8.67,42.06,0),(81.45,50.54,8.19,41.77,0),
    (81.24,50.32,8.05,41.19,0),(81.18,50.28,8.01,10.12,1),
    (81.03,50.06,7.88,8.44,1),(80.73,49.77,7.61,7.55,0),
    (79.98,49.09,7.17,7.12,0),(78.9,48.1,6.83,7.02,0),
    (42.,28.,5.9,7.00,0),(7.1,4.5,2.9,7.00,0),
)
LID=(
    (5.,5.,2.2,43.64,0),(38,27,5.2,43.64,0),(76,46,10.0,43.64,0),
    (81.8,50.55,11.8,43.58,0),(83.0,51.6,12.0,43.20,0),
    (83.8,52.7,12.2,42.75,0),(85.2,54.1,13.,42.63,0),
    (88.3,57.3,13.6,42.63,0),(89.2,58.3,14.0,42.81,0),
    (89.83,58.86,14.21,43.21,0),(89.96,58.99,14.23,44.03,1),
    (89.96,58.99,14.23,49.02,1),(89.75,58.73,14.1,50.42,1),
    (89.21,58.14,13.68,51.06,0),(88.25,57.2,13.13,51.36,0),
    (86.7,55.65,12.62,51.53,0),(67,42,9.36,51.56,0),
    (33,25,5.4,51.56,0),(5.,5.,2.2,51.56,0),
)


def rr(hx,hy,r):
    a=np.arange(24)*math.pi/46.
    seq=[]
    for i,(c,d) in enumerate(((hx-r,hy-r),(-hx+r,hy-r),(-hx+r,-hy+r),(hx-r,-hy+r))):
        u=a+i*math.pi/2
        seq.extend(np.c_[c+r*np.cos(u),d+r*np.sin(u)])
    return np.array(seq)


def xyprofile(path):
    rrings=[];styles=[]
    for a,b,r,z,w in path:
        xy=rr(a,b,r)
        rrings.append(np.c_[xy,np.full(len(xy),z)]);styles.append(w)
    return np.array(rrings),np.array(styles)


def block(hx,hy,r,z0,z1,cx=0.,cy=0.,edge=.39):
    path=(
        (hx-edge,hy-edge,r-edge*.60,z0,0),
        (hx-edge*.75,hy-edge*.75,r-edge*.52,z0+edge*.13,0),
        (hx-edge*.26,hy-edge*.26,r-edge*.23,z0+edge*.46,0),
        (hx,hy,r,z0+edge,1),
        (hx,hy,r,z1-edge,1),
        (hx-edge*.24,hy-edge*.24,r-edge*.23,z1-edge*.46,0),
        (hx-edge*.73,hy-edge*.73,r-edge*.52,z1-edge*.13,0),
        (hx-edge,hy-edge,r-edge*.60,z1,0),
    )
    rings,st=xyprofile(path)
    return rings+np.array((cx,cy,0)),st


def roll(i):
    # Six separate fitted rollers; broader crown, tucked ends and very subtle
    # loft changes reflect compression around a real longitudinal pad.
    cy=(i-(NROWS-1)/2)*ROW_STEP
    xx=np.linspace(-75.,-5.1,93)
    u=np.linspace(0,1,len(xx));d=np.minimum(u,1-u)
    cap=.26+.74*np.sqrt(1-(1-np.clip(d/.081,0,1))**2)
    ang=np.arange(62)*math.tau/62
    y=cy+cap[:,None]*(5.972+.09*np.sin(u[:,None]*math.pi)*np.cos(2*ang))*np.cos(ang)
    z=12.75+.108*np.sin(u*np.pi)[:,None]+cap[:,None]*(4.27+.13*np.sin(3*ang+.73))*np.sin(ang)
    return np.stack(np.broadcast_arrays(xx[:,None],y,z),axis=-1)


def hinge(x,mode):
    if mode=="axle":
        p=((x-11.72,.25),(x-11.68,.82),(x-11.52,1.12),(x-11.4,1.16),
           (x+11.4,1.16),(x+11.52,1.12),(x+11.68,.82),(x+11.72,.25))
    else:
        a,b=dict(low=(-11.15,-5.62),mid=(-4.65,4.65),high=(5.62,11.15))[mode]
        p=((x+a,1.45),(x+a,2.15),(x+a+.19,2.42),
           (x+b-.19,2.42),(x+b,2.15),(x+b,1.45),(x+b-.15,1.30),(x+a+.15,1.30))
    w,r=np.array(p).T
    q=np.arange(58)*math.tau/58
    return np.stack(np.broadcast_arrays(w[:,None],PIV[1]+r[:,None]*np.cos(q),
                                         PIV[2]+r[:,None]*np.sin(q)),axis=-1)


def move_points(x,a):
    c,s=math.cos(a),math.sin(a)
    v=x-PIV
    return np.c_[v[:,0],c*v[:,1]-s*v[:,2],s*v[:,1]+c*v[:,2]]+PIV


def pack(path,payload,data):
    im=bpy.data.images.new(path.stem,width=N,height=N,alpha=True)
    im.colorspace_settings.name="Non-Color" if data else "sRGB"
    a=np.ones((N,N,4),np.float32)
    a[:,:,:3]=payload if payload.ndim==3 else payload[:,:,None]
    im.pixels.foreach_set(a.ravel());im.filepath_raw=str(path);im.file_format="PNG"
    assert not path.exists()
    im.save();im.pack();im.filepath="//textures/"+path.name
    return im


def mat(label,rgb,rough,metal=0.,sheen=0.):
    a=bpy.data.materials.new(label);a.use_nodes=True;a.diffuse_color=(*rgb,1.)
    shader=a.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value=a.diffuse_color
    shader.inputs["Metallic"].default_value=metal
    shader.inputs["Roughness"].default_value=rough
    shader.inputs["Sheen Weight"].default_value=sheen
    shader.inputs["Sheen Roughness"].default_value=.78
    return a


def textured(out,fabric):
    u=(np.arange(N,dtype=np.float32)+.5)[None,:]/N
    v=(np.arange(N,dtype=np.float32)+.5)[:,None]/N
    if not fabric:
        wave=15.5*v+.38*np.sin(u*9.4+.2)+.13*np.sin(u*33.+v*4.1)
        late=np.exp(-(((wave%1)-.17)/.133)**2)
        pore=np.cos(math.tau*(124*v+.061*np.sin(u*69.+v*6.9)))
        tight=np.maximum(0,pore)**9*late
        mellow=np.cos(u*11.1+v*15.)*np.sin(v*31.-3.1*u)
        col=np.array((.71,.507,.328),np.float32)*(1.+.052*mellow-.090*late-.097*tight)[...,None]
        rough=.452+.059*late+.016*mellow+.033*tight
        height=.010*mellow-.014*late-.021*tight
        a=mat("Oiled pale ash shell",(.71,.507,.328),.45)
        dx0,dy0=220.,180.
    else:
        weave=np.cos(math.tau*(164*u+.074*np.sin(4.3*v)))*np.cos(math.tau*(149*v+.053*np.sin(7.1*u)))
        fibre=np.sin(math.tau*(95*u+121*v))*np.cos(math.tau*(23*u-29*v))
        light=np.sin(39*v+7*u)*np.cos(12*u-3*v)
        shade=1.+.037*weave+.028*fibre+.020*light
        col=shade[...,None]*np.array((.543,.405,.315),np.float32)
        rough=.807+.041*weave+.013*fibre+.019*light
        height=.011*weave+.004*fibre+.003*light
        a=mat("Warm mushroom velvet",(.543,.405,.315),.81,0.,.26)
        dx0,dy0=166.,155.
    dy,dx=np.gradient(height,dy0/N,dx0/N)
    normal=np.stack((-dx,-dy,np.ones_like(height)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1)[...,None]
    t=a.node_tree;n=t.nodes;l=t.links;shader=n["Principled BSDF"]
    for j,(name,pix,linear) in enumerate((("Base Color",col,False),("Roughness",rough,True),("Normal",.5+.5*normal,True))):
        v=n.new("ShaderNodeTexImage");v.location=(-580,-270*j)
        v.image=pack(out/"textures"/(("Velvet" if fabric else "Ash")+"_"+name.replace(" ","")+".png"),pix,linear)
        e=v.outputs["Color"]
        if name=="Normal":
            no=n.new("ShaderNodeNormalMap");no.location=(-260,-390)
            l.new(e,no.inputs["Color"]);e=no.outputs["Normal"]
        l.new(e,shader.inputs[name])
    return a


def vessel(name,coords,mat,style="z",closed=False,mover=False,flags=None):
    rr=coords;n=rr.shape[1];m=rr.shape[0]
    pred=rr.reshape(-1,3)
    f=[];uv=[]
    if flags is None:flags=np.zeros(m)
    def sample(v,j,i):
        x,y,z=v
        if style=="x":return ((x+90)/219.,j/n)
        if bool(flags[i]):return ((x+92)/220.,(z+41+y*.51)/180.)
        return ((x+92)/220.,(y+61)/180.)
    for a in range(m if closed else m-1):
        b=(a+1)%m
        for i in range(n):
            j=(i+1)%n
            f.append((a*n+i,a*n+j,b*n+j,b*n+i))
            uv.extend((sample(rr[a,i],i,a),sample(rr[a,j],i+1,a),sample(rr[b,j],i+1,b),sample(rr[b,i],i,b)))
    if not closed:
        center=np.array((rr[0].mean(0),rr[-1].mean(0)))
        pred=np.vstack((pred,center))
        for a in (0,m-1):
            for i in range(n):
                j=(i+1)%n
                t=(j,i) if a==0 else (i,j)
                f.append((m*n+int(a>0),a*n+t[0],a*n+t[1]))
                uv.extend((sample(rr[a].mean(0),0,a),sample(rr[a,t[0]],t[0],a),sample(rr[a,t[1]],t[1],a)))
    me=bpy.data.meshes.new("H214 "+name)
    me.from_pydata(((pred-(PIV if mover else 0.))*MM).tolist(),[],f);me.update()
    assert not me.validate(verbose=True),name
    uv0=me.uv_layers.new(name="Physical material axes")
    uv0.data.foreach_set("uv",np.asarray(uv,dtype=np.float32).ravel())
    me.materials.append(mat)
    for p in me.polygons:p.use_smooth=len(p.vertices)==4
    ob=bpy.data.objects.new("H214 "+name,me)
    bpy.context.scene.collection.objects.link(ob)
    if mover:
        ob.location=Vector(PIV*MM);ob.rotation_euler.x=OPEN
        ob["local_hinge_axis"]="X"
        ob["open_degrees"]=102.
    return ob


def make(out):
    ash=textured(out,False);velvet=textured(out,True);metal=mat("Muted champagne hinge brass",(.718,.471,.251),.289,1.)
    body,flags=xyprofile(WALL)
    base=vessel("Hollow ash carcass",body,ash,flags=flags)
    base["reference_urls"]="\n".join(REFS)
    base["design_note"]="Warm single-lid jewelry case, six fitted ring rolls and two broad lined valets; not a generic box."
    lid,flags=xyprofile(LID);vessel("Lid shell",lid,ash,mover=True,flags=flags)
    sheet,s=block(79.95,49.06,7.5,7.08,8.55,edge=.44)
    vessel("Velvet floor",sheet,velvet,flags=s)
    pad,s=block(81.03,49.65,8.9,42.91,43.88,edge=.40)
    vessel("Lid cushioned panel",pad,velvet,mover=True,flags=s)
    d,s=block(2.42,49.21,1.12,8.43,17.4,cx=-1.9,edge=.32)
    vessel("Permanent ring bay divider",d,velvet,flags=s)
    d,s=block(39.92,2.1,1.18,8.43,17.0,cx=40.2,cy=1.3,edge=.34)
    vessel("Right valet divider",d,velvet,flags=s)
    for i in range(NROWS):vessel(f"Fixed velvet ring roll {i+1:02d}",roll(i),velvet,style="x")
    for label,x in (("West",-54.),("East",54.)):
        d,s=block(11.11,.79,.65,34.9,43.18,cx=x,cy=59.01,edge=.22)
        vessel(f"{label} fixed hinge leaf",d,metal,flags=s)
        d,s=block(10.98,.79,.65,43.88,50.17,cx=x,cy=59.18,edge=.22)
        vessel(f"{label} moving hinge leaf",d,metal,mover=True,flags=s)
        for k,t in (("low","Fixed hinge barrel A"),("high","Fixed hinge barrel B"),("mid","Moving hinge barrel")):
            vessel(f"{label} {t}",hinge(x,k),metal,style="x",closed=True,mover=(k=="mid"))
        vessel(f"{label} press pin",hinge(x,"axle"),metal,style="x")


def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    m=out.parent/".gitignore"
    if not m.exists():
        with m.open("x",encoding="ascii") as f:f.write("*\n")
    assert m.read_text(encoding="utf8").strip()=="*"
    out.mkdir(exist_ok=False);(out/"textures").mkdir()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    make(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_extras=True,export_image_format="AUTO",export_tangents=True)
    print("H214 BUILD COMPLETE",out,flush=True)


def check_glb(path):
    with path.open("rb") as f:
        m,v,t,size,k=struct.unpack("<4sIIII",f.read(20))
        assert (m,v,t,k)==(b"glTF",2,path.stat().st_size,0x4e4f534a)
        d=json.loads(f.read(size))
    assert all("uri" not in x for x in d["buffers"])
    assert len(d["materials"])==3
    ids=[]
    for m in d["materials"]:
        if m["name"] in ("Oiled pale ash shell","Warm mushroom velvet"):
            p=m["pbrMetallicRoughness"]
            for i in (p["baseColorTexture"]["index"],p["metallicRoughnessTexture"]["index"],m["normalTexture"]["index"]):
                ids.append(d["images"][d["textures"][i]["source"]]["bufferView"])
    assert len(set(ids))==6


def load(out,mode):
    p=out/(ASSET+"."+mode)
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
        imgs=[i for i in bpy.data.images if i.source=="FILE"]
        assert len(imgs)==6 and all(m.packed_file and tuple(m.size)==(N,N) for m in imgs)
    else:
        check_glb(p);bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
    scene=bpy.context.scene
    assert len(scene.objects)==24 and all(o.type=="MESH" and o.name.startswith("H214 ") for o in scene.objects)
    return scene


def mesh_check(o,mode):
    b=bmesh.new()
    try:
        b.from_mesh(o.data);b.transform(o.matrix_world)
        raw=sum(not e.is_manifold for e in b.edges)
        if raw and mode=="glb":bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1e-8)
        open_=sum(not e.is_manifold for e in b.edges)
        empty=sum(x.calc_area()<2e-14 for x in b.faces)
        vol=b.calc_volume(signed=True)/MM**3
        assert not open_ and not empty and vol>0 and o.data.uv_layers,(o.name,open_,empty,vol)
        return BVHTree.FromBMesh(b),np.array([tuple(v.co) for v in b.verts])/MM,int(raw),float(vol)
    finally:
        b.free()


def ray(tree,p,d,length):
    q,_,_,_=tree.ray_cast(Vector(np.array(p)*MM),Vector(d),length*MM)
    return None if q is None else np.array(q,dtype=np.float64)/MM


def audit(out,mode):
    scene=load(out,mode)
    worlds={o.name.split(" ",1)[1]:mesh_check(o,mode) for o in scene.objects}
    case=worlds["Hollow ash carcass"]
    floor=worlds["Velvet floor"]
    lid=worlds["Lid shell"]
    cavity=[]
    for x in (-73,-52,-33,-10,10,31,55,73):
        for y in (-44,-31,-16.,1.,19.,35.,44.):
            hit=ray(case[0],(x,y,50),(0.,0.,-1.),51)
            assert hit is not None and 6.97<hit[2]<7.08
            cavity.append(float(hit[2]))
    lower=move_points(lid[1],-OPEN)
    min_clear=[]
    for a in np.linspace(0.,OPEN,103):
        pose=move_points(lower,a)
        inside=pose[(np.abs(pose[:,0])<90.001)&(np.abs(pose[:,1])<59.001)]
        if len(inside):min_clear.append(float(inside[:,2].min()-42.12))
    assert min(min_clear)>.47
    for i in range(NROWS):
        x=worlds[f"Fixed velvet ring roll {i+1:02d}"]
        assert floor[0].overlap(x[0]),(i,"Detached ring roll")
    slots=[]
    for i in range(NROWS-1):
        yc=(i-(NROWS-1)/2+.5)*ROW_STEP
        lo=worlds[f"Fixed velvet ring roll {i+1:02d}"][0]
        hi=worlds[f"Fixed velvet ring roll {i+2:02d}"][0]
        for x in np.linspace(-64,-17,14):
            for h in (11.9,12.6,13.35,14.25):
                a=ray(lo,(x,yc,h),(0.,-1.,0.),8)
                b=ray(hi,(x,yc,h),(0.,1.,0.),8)
                assert a is not None and b is not None
                slots.append(float(b[1]-a[1]))
    assert min(slots)>1.31
    pin_gaps=[]
    for label,x in (("West",-54.),("East",54.)):
        pin=worlds[label+" press pin"]
        for subj,dx in (("Fixed hinge barrel A",-8.01),("Fixed hinge barrel B",8.01),("Moving hinge barrel",0.)):
            hoop=worlds[label+" "+subj]
            assert not pin[0].overlap(hoop[0])
            for angle in np.arange(44)*math.tau/44:
                c,s=math.cos(angle),math.sin(angle)
                v=ray(hoop[0],(x+dx,PIV[1],PIV[2]),(0.,c,s),1.8)
                z=ray(pin[0],(x+dx,PIV[1]+1.84*c,PIV[2]+1.84*s),(0.,-c,-s),1.88)
                assert z is not None and v is not None
                pin_gaps.append(math.hypot(v[1]-PIV[1],v[2]-PIV[2])-math.hypot(z[1]-PIV[1],z[2]-PIV[2]))
    assert min(pin_gaps)>.132
    result=dict(mode=mode,app=bpy.app.version_string,parts=len(worlds),
                case_bounds_mm=np.ptp(case[1],axis=0).tolist(),visible_open_degrees=102,
                open_close_lid_pose_samples=len(min_clear),min_case_to_lid_clear_mm=min(min_clear),
                cavity_floor_rays=len(cavity),min_true_cavity_floor_mm=min(cavity),
                ring_bays=NROWS-1,ring_channel_probes=len(slots),min_open_channel_mm=min(slots),
                sample_max_ring_band_mm=1.15,pin_bore_probes=len(pin_gaps),
                minimum_pin_clearance_mm=float(min(pin_gaps)),raw_open=sum(x[2] for x in worlds.values()),
                caveat="Rigid geometric motion and ideal static ring section only. No velvet compression, holding force, manufacturing or wood species guarantee.")
    text=json.dumps(result,indent=2,allow_nan=False)
    path=out/("audit-"+mode+".json")
    if not path.exists():
        with path.open("x",encoding="utf8") as f:f.write(text+"\n")
    print("H214 AUDIT PASS",text,flush=True)


def aim(o,at):
    o.rotation_euler=(Vector(at)-o.location).to_track_quat("-Z","Y").to_euler()


def render(out,mode,view,size,samples):
    f=out/(f"{mode}-{view}-{size}.png")
    if f.exists():raise FileExistsError(f)
    s=load(out,mode)
    bpy.ops.mesh.primitive_plane_add(size=4.,location=(0,0,-.00014))
    m=bpy.data.materials.new("Studio only / dark umber plum")
    m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links
    p=n["Principled BSDF"];p.inputs["Base Color"].default_value=(.062,.038,.05,1)
    p.inputs["Roughness"].default_value=.92
    uv=n.new("ShaderNodeTexCoord");t=n.new("ShaderNodeTexNoise");t.inputs["Scale"].default_value=1800.
    l.new(uv.outputs["Object"],t.inputs["Vector"])
    b=n.new("ShaderNodeBump");b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.000086
    l.new(t.outputs["Fac"],b.inputs["Height"]);l.new(b.outputs["Normal"],p.inputs["Normal"])
    bpy.context.object.data.materials.append(m)
    for label,pos,e,a,b,c in (
        ("Wide warm morning key",(-.27,-.29,.39),31.,.217,.461,(1.,.965,.906)),
        ("Raking lining and brass",(.246,-.18,.22),16.,.104,.29,(.91,.963,1.)),
        ("Low soft fill through lid",(.179,.32,.301),14.,.164,.287,(1.,.955,.926)),
    ):
        n=bpy.data.lights.new(label,"AREA");n.shape="RECTANGLE";n.energy=e;n.size=a;n.size_y=b;n.color=c
        q=bpy.data.objects.new(label,n);s.collection.objects.link(q);q.location=pos;aim(q,(0,.027,.062))
    w=bpy.data.worlds.new("Studio only restrained fill");w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.46,.47,.49,1);b.inputs["Strength"].default_value=.15
    d=bpy.data.cameras.new("Studio camera");o=bpy.data.objects.new("Studio camera",d)
    s.collection.objects.link(o);s.camera=o
    d.type="ORTHO";d.clip_start=.0006;d.clip_end=8.
    if view=="hero":
        o.location=(.239,-.315,.27);aim(o,(0,.026,.071));d.ortho_scale=.299
    else:
        o.location=(.05,-.177,.180);aim(o,(-.041,.001,.025));d.ortho_scale=.148
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences;pref.compute_device_type="OPTIX";pref.refresh_devices()
    for x in pref.devices:x.use=x.type=="OPTIX" and "RTX" in x.name
    assert any(x.use for x in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples
    s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE";s.cycles.adaptive_threshold=.008
    s.view_settings.view_transform="AgX"
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(f);bpy.ops.render.render(write_still=True)
    print("H214 RENDER COMPLETE",f,flush=True)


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
