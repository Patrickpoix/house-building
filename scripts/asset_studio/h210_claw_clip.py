"""H210 / Hearth clasp: warm satin acetate-style claw clip with open hair chamber.
Blender --: build | audit blend|glb | render blend|glb hero|detail
--project PATH [--rev r01] [--size 1920] [--samples 64].
Static cheek rotation/fit study only; not a flex or safety model.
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

ASSET="H210"
MM=.001
HZ=22.
RIVET_OUTBOARD=False
REFERENCES=(
    "https://chunks.shop/products/nimbus-claw-in-hazel-sparkle",
    "https://chunks.shop/products/nimbus-claw-in-phantom",
)
TEETH_RIGHT=(-36.,-24.,-12.,0.,12.,24.,36.)
TEETH_LEFT=(-30.,-18.,-6.,6.,18.,30.)


def curve(data,n=8):
    ctrl=np.asarray(data)
    seq=[]
    for i,(p,q) in enumerate(zip(ctrl[:-1],ctrl[1:])):
        m=.49*(ctrl[i+1]-ctrl[max(0,i-1)])
        k=.49*(ctrl[min(i+2,len(ctrl)-1)]-ctrl[i])
        t=np.arange(n)[:,None]/n;u=1-t
        seq.extend((1+2*t)*u*u*p+t*u*u*m+(3-2*t)*t*t*q-t*t*u*k)
    return np.r_[seq,ctrl[-1:]]


def sweep(path,w,h,ref,segments=32,soft_box=1.0):
    path=np.asarray(path)
    T=np.gradient(path,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]
    j=np.broadcast_to(np.array(ref,dtype=float),T.shape).copy()
    j-=T*np.sum(j*T,axis=1)[:,None];j/=np.linalg.norm(j,axis=1)[:,None]
    k=np.cross(j,T)
    a=np.arange(segments)*math.tau/segments
    c,s=np.cos(a),np.sin(a)
    u=np.sign(c)*np.abs(c)**soft_box
    v=np.sign(s)*np.abs(s)**soft_box
    return (path[:,None,:]+j[:,None,:]*(np.broadcast_to(w,len(path))[:,None,None]*u[None,:,None])+
                           k[:,None,:]*(np.broadcast_to(h,len(path))[:,None,None]*v[None,:,None]))


def tooth(side,x):
    bias=.51*math.sin(x*.084)*(side if side>0 else .85)
    stem=curve([(x,side*3.47,20.58),(x+.12*bias,side*5.53,19.65),
                (x+.23*bias,side*8.47,17.31),(x+.40*bias,side*10.77,14.33),
                (x+.55*bias,side*11.02,10.70),(x+.67*bias,side*9.33,7.11),
                (x+.89*bias,side*6.26,4.44),(x+bias,side*3.45,3.19),
                (x+bias,side*1.39,3.11),(x+bias,side*1.09,3.16)],10)
    q=np.linspace(0,1,len(stem))
    w=(2.36-1.63*q**1.24)*(1.-.70*np.clip((q-.95)/.05,0,1)**1.7)
    h=(1.32-.80*q**1.21)*(1.-.62*np.clip((q-.945)/.055,0,1)**1.8)
    return sweep(stem,w,h,(1,0,0),32,.83)


def rail(side):
    x=np.linspace(-38.4,38.4,105);v=x/38.4
    ends=np.minimum(x+38.4,38.4-x)
    u=np.clip(ends/2.25,0.,1.)
    cap=.13+.87*np.sqrt(1-(1-u)**2)
    path=np.c_[x,side*(3.61+.28*v*v),20.49+.17*np.cos(1.7*v)+.42*v*v]
    return sweep(path,(1.62+.17*np.cos(v*1.8))*cap,(1.59+.06*np.cos(v*2))*cap,(0,1,0),48,.72)


def paddle(side):
    c=curve(((0.,side*3.69,20.59),(0.,side*4.16,22.28),(0.,side*6.14,25.29),
             (0.,side*8.07,28.78),(.42,side*9.22,30.95),(.48,side*9.57,31.53)),14)
    q=np.linspace(0.,1.,len(c))
    w=np.interp(q,(0,.12,.36,.60,.80,.92,.98,1),(5.9,7.1,9.35,11.25,10.6,8.68,5.9,3.21))
    h=(1.47-.43*q)*(1.-.66*np.clip((q-.938)/.062,0,1)**1.4)
    return sweep(c,w,h,(1,0,0),52,.71)


def bearing(lo,hi):
    xy=np.array(((lo,.94),(lo,1.69),(lo,2.13),(lo+.195,2.34),(hi-.195,2.34),(hi,2.13),
                 (hi,1.50),(hi,.94),(hi-.116,.851),(lo+.116,.851)))
    a=np.arange(96)*math.tau/96
    x,r=xy.T
    return np.stack(np.broadcast_arrays(x[:,None],r[:,None]*np.cos(a),HZ+r[:,None]*np.sin(a)),axis=-1)


def axle():
    x=np.array((-19.6,-19.53,-19.40,-19.29,-19.19,-19.10,-18.99,-18.84,-18.65,
                 10.94,11.02,11.12,11.21,11.40,11.53,11.62,11.65))
    w=np.array((.28,.68,.96,1.045,1.024,.883,.759,.726,.725,.725,.73,.765,.886,.955,.915,.674,.25))
    if RIVET_OUTBOARD:
        # Carry the .725-mm shaft through the complete far bearing (x<=11.5).
        # The retaining head starts outside the bore instead of expanding inside.
        x[9:]=[11.53,11.59,11.65,11.77,11.89,12.03,12.12,12.15]
    q=np.c_[x,0.*x,np.full(len(x),HZ)]
    # side convention remains outward even with x as the sweep axis.
    return sweep(q,w,w,(0,1,0),54)


def spring():
    u=np.linspace(0.,1.,353);phi=.49+math.tau*5.5*u
    coil=np.c_[-18.78+6.04*u,1.27*np.cos(phi),HZ+1.27*np.sin(phi)]
    start=curve(((-8.7,6.25,25.15),(-12.34,5.69,25.20),(-16.59,3.88,25.10),
                 (-18.68,1.63,23.83),tuple(coil[0])),10)
    finish=curve((tuple(coil[-1]),(-12.31,-1.67,23.29),(-10.85,-4.18,24.39),
                  (-8.19,-5.92,25.10),(-7.86,-6.16,25.32)),10)
    return sweep(np.concatenate((start[:-1],coil,finish[1:])),.343,.343,(0,0,1),24)


def parts():
    rows=[]
    for side,ids,label in ((1,TEETH_RIGHT,"Right"),(-1,TEETH_LEFT,"Left")):
        rows.append((f"{label} rail",rail(side),"solid",side))
        rows.append((f"{label} thumb paddle",paddle(side),"solid",side))
        for i,x in enumerate(ids,start=1):
            rows.append((f"{label} tooth {i:02d}",tooth(side,x),"solid",side))
    rows.extend((("Right hinge lug A",bearing(-11.5,-4.25),"tube",1),
                 ("Right hinge lug B",bearing(4.25,11.5),"tube",1),
                 ("Left middle hinge lug",bearing(-3.4,3.4),"tube",-1),
                 ("Metal hinge pin",axle(),"solid",0),("Torsion spring",spring(),"solid",0)))
    floor=min(float(q[...,2].min()) for name,q,style,side in rows)
    for _,q,_,_ in rows:q[...,2]-=floor
    return rows,floor


def material(label,rgb,rough,metal=0.,coat=0.):
    m=bpy.data.materials.new(label);m.use_nodes=True;m.diffuse_color=(*rgb,1)
    p=m.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=m.diffuse_color
    p.inputs["Roughness"].default_value=rough;p.inputs["Metallic"].default_value=metal
    p.inputs["IOR"].default_value=1.49
    p.inputs["Coat Weight"].default_value=coat;p.inputs["Coat Roughness"].default_value=.23
    return m


def mesh(name,q,style,mat):
    p,n=q.shape[:2];f=[];uv=[];verts=q.reshape(-1,3)
    for i in range(p if style=="tube" else p-1):
        k=(i+1)%p
        for j in range(n):
            v=(j+1)%n
            # Tubes are axially revolved bearing profiles; solid profiles use
            # path-centred sweep frames and therefore the opposite winding.
            f0=(i*n+j,k*n+j,k*n+v,i*n+v)
            tex=((i/p,j/n),((i+1)/p,j/n),((i+1)/p,(j+1)/n),(i/p,(j+1)/n))
            if style=="tube":f0=f0[::-1];tex=tex[::-1]
            f.append(f0);uv.extend(tex)
    if style=="solid":
        verts=np.vstack((verts,q[0].mean(0),q[-1].mean(0)))
        for j in range(n):
            v=(j+1)%n
            for i,seq in ((0,(j,v)),(p-1,(v,j))):
                f.append((p*n+int(i>0),i*n+seq[0],i*n+seq[1]))
                uv.append((.5,.5))
                for t in seq:uv.append((.5+.45*math.cos(t*math.tau/n),.5+.45*math.sin(t*math.tau/n)))
    me=bpy.data.meshes.new(name);me.from_pydata((verts*MM).tolist(),[],f);me.update()
    assert not me.validate(verbose=True)
    layer=me.uv_layers.new(name="Body section / local arc")
    layer.data.foreach_set("uv",np.array(uv,dtype=np.float32).ravel())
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
    out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    clay=material("Warm apricot satin acetate-style resin",(.569,.258,.131),.268,0.,.18)
    axle_m=material("Soft stainless spring and pin",(.562,.60,.64),.227,1.)
    rows,_=parts()
    for label,q,style,side in rows:
        o=mesh("H210 "+label,q,style,clay if side else axle_m)
        if label=="Right rail":
            o["reference_urls"]="\n".join(REFERENCES)
            o["design_note"]="Original alternating 13-tooth clip; modeled staggered lugs, pin and sprung metal geometry."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_extras=True,export_image_format="AUTO",export_tangents=True)
    print("H210 BUILD COMPLETE",out,flush=True)


def check_glb(path):
    with path.open("rb") as f:
        magic,v,total,count,k=struct.unpack("<4sIIII",f.read(20))
        assert (magic,v,total,k)==(b"glTF",2,path.stat().st_size,0x4e4f534a)
        d=json.loads(f.read(count))
    assert all("uri" not in x for x in d["buffers"]) and len(d["materials"])==2
    q=[m["pbrMetallicRoughness"].get("metallicFactor",1) for m in d["materials"]]
    assert sorted(q)==[0,1]


def load(out,mode):
    p=out/(ASSET+"."+mode)
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:
        check_glb(p);bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
    s=bpy.context.scene;rows,_=parts()
    assert {o.name for o in s.objects}=={"H210 "+label for label,_,_,_ in rows}
    return s


def geom(o,mode):
    b=bmesh.new()
    try:
        b.from_mesh(o.data);b.transform(o.matrix_world)
        raw=sum(not e.is_manifold for e in b.edges)
        if raw and mode=="glb":
            bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1e-8)
        invalid=sum(not e.is_manifold for e in b.edges)
        deg=sum(f.calc_area()<5e-15 for f in b.faces)
        vol=b.calc_volume(signed=True)/MM**3
        assert not invalid and not deg and vol>0 and o.data.uv_layers,(o.name,invalid,deg,vol)
        xyz=np.array([tuple(v.co) for v in b.verts])/MM
        return BVHTree.FromBMesh(b),xyz,int(raw),float(vol)
    finally:
        b.free()


def ray(tree,p,d,L):
    q,_,_,_=tree.ray_cast(Vector(np.asarray(p)*MM),Vector(d),L*MM)
    return None if q is None else np.asarray(q,dtype=np.float64)/MM


def rotate(a,angle,zpivot):
    c,s=math.cos(angle),math.sin(angle)
    y=a[:,1];z=a[:,2]-zpivot
    return np.c_[a[:,0],c*y-s*z,s*y+c*z+zpivot]


def fit(right,left,zpivot):
    # Interleaving teeth are checked in their actual reopened full spans.
    # Rotation about X cannot alter the detailed non-neighbour x separation.
    skip=min((max(b[:,0].min()-a[:,0].max(),a[:,0].min()-b[:,0].max()))
             for a in right for b in left)
    assert skip>.45
    rr=np.concatenate(right);ll=np.concatenate(left)
    nominal_floor=min(rr[:,2].min(),ll[:,2].min())
    rtip=rr[rr[:,2]<(nominal_floor+1.45)]
    ltip=ll[ll[:,2]<(nominal_floor+1.45)]
    gaps=[]
    for p in np.linspace(0,math.radians(27),55):
        a=rotate(rtip,p,zpivot);b=rotate(ltip,-p,zpivot)
        gaps.append(float(a[:,1].min()-b[:,1].max()))
    assert 0.<gaps[0]<7. and gaps[-1]>16. and np.min(np.diff(gaps))>0
    cy=0.;cz=zpivot-10.9
    radius=float(min(np.min(np.hypot(rr[:,1]-cy,rr[:,2]-cz)),np.min(np.hypot(ll[:,1]-cy,ll[:,2]-cz))))
    assert radius>6.0
    return dict(positions=len(gaps),axial_tooth_gap_mm=float(skip),closed_tip_mouth_mm=gaps[0],
                open_tip_mouth_mm=gaps[-1],clear_internal_radius_around_sample_mm=radius)


def audit(out,mode):
    scene=load(out,mode);items={};rows,floor=parts()
    for label,_,_,side in rows:
        items[label]=geom(scene.objects["H210 "+label],mode)
    right=[];left=[]
    for side,target in (("Right",right),("Left",left)):
        rail0=items[side+" rail"][0]
        assert rail0.overlap(items[side+" thumb paddle"][0])
        for key,a in items.items():
            if key.startswith(side+" tooth"):
                assert rail0.overlap(a[0]),key+" missing contact with molded spine"
                target.append(a[1])
        for key,a in items.items():
            if key.startswith(side) and "hinge lug" in key:
                assert rail0.overlap(a[0]),key+" missing mount"
    piv=HZ-floor
    proof=fit(right,left,piv)
    holes=[];pin=items["Metal hinge pin"][0]
    for key,x in (("Right hinge lug A",-8.5),("Left middle hinge lug",0.),("Right hinge lug B",8.5)):
        b=items[key][0]
        assert not b.overlap(pin)
        for a in np.arange(46)*math.tau/46:
            d=(0.,math.cos(a),math.sin(a))
            h=ray(b,(x,0.,piv),d,1.08)
            assert h is not None
            r=math.hypot(h[1],h[2]-piv)
            q=ray(pin,(x,1.25*d[1],piv+1.25*d[2]),(0.,-d[1],-d[2]),1.3)
            assert q is not None
            r2=math.hypot(q[1],q[2]-piv)
            holes.append(r-r2)
    assert .115<min(holes)<.14
    spring0=items["Torsion spring"][0]
    assert not spring0.overlap(pin)
    xyz=np.concatenate([x[1] for x in items.values()])
    result=dict(mode=mode,app=bpy.app.version_string,dimensions_mm=np.ptp(xyz,axis=0).tolist(),
                closed_meshes=len(items),teeth_right=len(right),teeth_left=len(left),
                raw_open_edges=sum(t[2] for t in items.values()),pin_radial_clearance_samples=len(holes),
                min_pin_radial_clearance_mm=min(holes),rotation=proof,spring_turns_design=5.5,
                caveat="Digital shape, overlapping assembled skin parts and simplified rigid jaw sweep only; no grip force, hair mechanics, spring deflection or durability claims.")
    a=json.dumps(result,indent=2,allow_nan=False)
    receipt=out/("audit-"+mode+".json")
    if not receipt.exists():
        with receipt.open("x",encoding="utf8") as f:f.write(a+"\n")
    print("H210 AUDIT PASS",a,flush=True)


def aim(o,at):
    o.rotation_euler=(Vector(at)-o.location).to_track_quat("-Z","Y").to_euler()


def render(out,mode,view,size,samples):
    dest=out/(f"{mode}-{view}-{size}.png")
    if dest.exists():raise FileExistsError(dest)
    s=load(out,mode)
    bpy.ops.mesh.primitive_plane_add(size=1.,location=(0,0,-.000065))
    mat=bpy.data.materials.new("Review only / dark umber aubergine")
    mat.use_nodes=True;n=mat.node_tree.nodes;l=mat.node_tree.links
    b=n["Principled BSDF"];b.inputs["Base Color"].default_value=(.041,.026,.034,1.)
    b.inputs["Roughness"].default_value=.91
    tex=n.new("ShaderNodeTexNoise");tex.inputs["Scale"].default_value=2400.
    uv=n.new("ShaderNodeTexCoord");l.new(uv.outputs["Object"],tex.inputs["Vector"])
    bump=n.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.16;bump.inputs["Distance"].default_value=.00006
    l.new(tex.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],b.inputs["Normal"])
    bpy.context.object.data.materials.append(mat)
    for lab,loc,e,a,b,c in (
        ("Soft acetone highlight",(-.105,-.122,.151),3.6,.12,.203,(1.,.961,.883)),
        ("Quiet steel edge",(.105,-.035,.084),1.40,.038,.155,(.90,.95,1.)),
        ("Far sleeve bounce",(.019,.145,.091),1.75,.083,.16,(1.,.966,.915)),
    ):
        d=bpy.data.lights.new(lab,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=a;d.size_y=b;d.color=c
        o=bpy.data.objects.new(lab,d);s.collection.objects.link(o);o.location=loc;aim(o,(0,0,.014))
    w=bpy.data.worlds.new("Review only / quiet reflection")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.44,.45,.46,1)
    b.inputs["Strength"].default_value=.105
    d=bpy.data.cameras.new("Review only camera");o=bpy.data.objects.new("Review only camera",d)
    s.collection.objects.link(o);s.camera=o;d.type="ORTHO";d.clip_start=.0003;d.clip_end=2
    if view=="hero":
        o.location=(.063,-.114,.103);aim(o,(0,0,.015));d.ortho_scale=.104
    else:
        o.location=(.009,-.088,.080);aim(o,(-.011,.001,.020));d.ortho_scale=.057
    s.render.engine="CYCLES"
    p=bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type="OPTIX";p.refresh_devices()
    for x in p.devices:x.use=x.type=="OPTIX" and "RTX" in x.name
    assert any(x.use for x in p.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True
    s.cycles.denoiser="OPENIMAGEDENOISE";s.cycles.adaptive_threshold=.008
    s.view_settings.view_transform="AgX"
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dest);bpy.ops.render.render(write_still=True)
    print("H210 RENDER COMPLETE",dest,flush=True)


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
    RIVET_OUTBOARD=int(a.rev[1:])>=2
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
