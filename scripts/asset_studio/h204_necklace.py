"""H204 / Quiet orbit: original oval-link necklace with genuine open toggle clasp.
Blender arguments after --: build | audit blend|glb | render blend|glb hero|detail
--project PATH [--rev r01] [--size 1920] [--samples 64]
The necklace is deliberately displayed open so both halves of the closure can be read.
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
from mathutils.kdtree import KDTree
import numpy as np

ASSET="H204"
COUNT=70
SLICES=144
RADIAL=14
UP=np.array((0.,0.,1.))
REFS=("https://www.monicavinader.com/capture-oval-link-chain-necklace-18/gold-vermeil-oval-link-chain-charm-necklace",
      "https://www.missoma.com/products/chunky-t-bar-chain-necklace-18ct-gold-plated")


def layout():
    # Use distance along the open path, not angle stepping; each link is a
    # different separate edit part, and rotates about its local length axis.
    angle=np.linspace(.27,math.tau-.27,21000)
    a,b=62.,78.
    xy=np.c_[a*np.sin(angle),-b*np.cos(angle)]
    d=np.r_[0,np.linalg.norm(np.diff(xy,axis=0),axis=1).cumsum()]
    q=np.interp(np.linspace(0,d[-1],COUNT),d,angle)
    rows=[]
    for i,t in enumerate(q):
        tangent=np.array((a*math.cos(t),b*math.sin(t),0.))
        tangent/=np.linalg.norm(tangent)
        side=np.array((-tangent[1],tangent[0],0.))
        roll=.55 if i==0 else (-1)**i*math.pi/4
        lateral=math.cos(roll)*side+math.sin(roll)*UP
        rx,ry,wire=3.6,2.07 if i==0 else 1.65,.53 if i==0 else .44
        centre=np.array((a*math.sin(t),-b*math.cos(t),wire+abs(lateral[2])*ry))
        rows.append((centre,tangent,lateral,rx,ry,wire))
    return rows,float(d[-1])


def axis_points(row,n=SLICES):
    c,t,s,a,b,_=row
    angle=np.arange(n)*math.tau/n
    return c+a*np.cos(angle[:,None])*t+b*np.sin(angle[:,None])*s


def link_points(row):
    c,t,s,a,b,w=row
    ang=np.arange(SLICES)*math.tau/SLICES
    path=axis_points(row)
    norm=np.cos(ang[:,None])*t/a+np.sin(ang[:,None])*s/b
    norm/=np.linalg.norm(norm,axis=1)[:,None]
    axial=np.cross(t,s)
    phi=np.arange(RADIAL)*math.tau/RADIAL
    v=path[:,None,:]+w*(np.cos(phi)[None,:,None]*norm[:,None,:]
                        +np.sin(phi)[None,:,None]*axial)
    return v,path


# A low turned toggle bar with rounded tips and understated stepped collars.
# The centre is joined to the terminal link's free end like a brazed eye.
PROFILE=(
    (-6.5,.19),(-6.46,.28),(-6.38,.42),(-6.25,.58),(-6.05,.715),(-5.85,.78),
    (-5.40,.82),(-5.2,.82),(-5.09,.79),(-4.94,.74),(-4.65,.728),(-4.47,.75),
    (-3.9,.765),(-2.1,.783),(-.84,.806),(-.54,.847),(-.28,.861),(0.,.862),
    (.28,.861),(.54,.847),(.84,.806),(2.1,.783),(3.9,.765),(4.47,.75),(4.65,.728),
    (4.94,.74),(5.09,.79),(5.2,.82),(5.40,.82),(5.85,.78),(6.05,.715),
    (6.25,.58),(6.38,.42),(6.46,.28),(6.5,.19),
)


def bar_points(last):
    c,t,*_=last
    along=np.array((-t[1],t[0],0.))
    perp=np.cross(along,UP)
    centre=c+3.57*t
    centre[2]=.862
    ang=np.arange(72)*math.tau/72
    rings=np.array([centre+dx*along+r*(np.cos(ang[:,None])*UP+np.sin(ang[:,None])*perp)
                    for dx,r in PROFILE])
    return rings,centre


def gold(name,metal_rgb,rough):
    m=bpy.data.materials.new(name);m.use_nodes=True
    m.diffuse_color=(*metal_rgb,1)
    shader=m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value=m.diffuse_color
    shader.inputs["Metallic"].default_value=1.
    shader.inputs["Roughness"].default_value=rough
    shader.inputs["IOR"].default_value=1.48
    return m


def mesh_obj(name,coords,faces,uv,mat):
    mesh=bpy.data.meshes.new(name+" solid mesh")
    mesh.from_pydata((coords.reshape(-1,3)*.001).tolist(),[],faces)
    mesh.update()
    if mesh.validate(verbose=True):
        raise ValueError("Mesh repair would have been required")
    layer=mesh.uv_layers.new(name="Arc length / wire circumference")
    layer.data.foreach_set("uv",np.asarray(uv,dtype=np.float32).ravel())
    mesh.materials.append(mat)
    for p in mesh.polygons:
        p.use_smooth=len(p.vertices)==4
    o=bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(o)
    return o


def link_mesh(name,row,mat):
    rings,path=link_points(row)
    arc=np.r_[0,np.linalg.norm(np.roll(path,-1,axis=0)-path,axis=1).cumsum()]
    arc/=arc[-1]
    f=[];uv=[]
    for i in range(SLICES):
        ni=(i+1)%SLICES
        for j in range(RADIAL):
            nj=(j+1)%RADIAL
            f.append((i*RADIAL+j,ni*RADIAL+j,ni*RADIAL+nj,i*RADIAL+nj))
            s,t=j/RADIAL,(j+1)/RADIAL
            u,v=arc[i],arc[i+1]
            uv.extend(((u,s),(v,s),(v,t),(u,t)))
    return mesh_obj(name,rings,f,uv,mat)


def bar_mesh(last,mat):
    rings,_=bar_points(last)
    n=rings.shape[1];f=[];uv=[]
    for i in range(len(rings)-1):
        for j in range(n):
            k=(j+1)%n
            # Outward orientation for (up, along × up) radial basis.
            f.append((i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j))
            a,b=i/(len(rings)-1),(i+1)/(len(rings)-1)
            c,d=j/n,(j+1)/n
            uv.extend(((c,a),(d,a),(d,b),(c,b)))
    for ids in (list(range(n-1,-1,-1)),list(range((len(rings)-1)*n,len(rings)*n))):
        f.append(ids)
        for j in ids:
            a=math.tau*(j%n)/n
            uv.append((.5+.45*math.cos(a),.5+.45*math.sin(a)))
    return mesh_obj("H204 Toggle bar",rings,f,uv,mat)


def name_link(i):
    if i==0:return "H204 000 Toggle receiving eye"
    if i==COUNT-1:return f"H204 {i:03d} Toggle bar bail"
    return f"H204 {i:03d} Interlocked oval link"


def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    marker=out.parent/".gitignore"
    if not marker.exists():
        with marker.open("x",encoding="ascii") as f:f.write("*\n")
    assert marker.read_text(encoding="utf8").strip()=="*"
    out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    chain=gold("Soft-polished warm gold",(.819,.555,.287),.245)
    clasp=gold("Fine-polished warm gold clasp",(.832,.586,.327),.212)
    rows,length=layout()
    for i,row in enumerate(rows):
        o=link_mesh(name_link(i),row,clasp if i in (0,COUNT-1) else chain)
        if i==0:
            o["reference_urls"]="\n".join(REFS)
            o["design_note"]="Original open toggle necklace, 70 individually editable wire loops; no assembly motion or alloy certification."
            o["laid_open_centreline_mm"]=round(length,2)
    bar_mesh(rows[-1],clasp)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_extras=True,export_image_format="AUTO",export_tangents=True)
    print("H204 BUILD COMPLETE",out,flush=True)


def glb_meta(path):
    with path.open("rb") as f:
        magic,ver,total,count,kind=struct.unpack("<4sIIII",f.read(20))
        assert (magic,ver,total,kind)==(b"glTF",2,path.stat().st_size,0x4e4f534a)
        d=json.loads(f.read(count))
    assert all("uri" not in a for a in d["buffers"])
    assert len(d["materials"])==2
    for mat in d["materials"]:
        p=mat["pbrMetallicRoughness"];col=p["baseColorFactor"]
        assert col[0]>col[1]>col[2] and p.get("metallicFactor",1)>=.99
        assert .19<=p["roughnessFactor"]<=.27
    return d


def load(out,mode):
    path=out/(ASSET+"."+mode)
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    else:
        glb_meta(path)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(path),merge_vertices=True)
    return bpy.context.scene


def line_cross(row,other):
    # Count a closed linkage by penetration of the spanning ellipse: the other
    # centrelines crosses the solid's spanning plane once in the hole, once outside.
    c,t,s,a,b,_=row
    n=np.cross(t,s)
    pv=other-c; heights=pv@n; vals=[]
    for i,h in enumerate(heights):
        j=(i+1)%len(heights)
        if (h<0)!=(heights[j]<0):
            x=pv[i]+(pv[j]-pv[i])*h/(h-heights[j])
            vals.append(math.hypot((x@t)/a,(x@s)/b))
    if len(vals)!=2:
        raise ValueError("Incorrect crossing count")
    u,v=sorted(vals)
    assert u<.83 and v>1.50,(u,v)
    return u,v


def mesh_check(obj,expected,is_glb):
    b=bmesh.new()
    try:
        b.from_mesh(obj.data);b.transform(obj.matrix_world)
        raw=sum(not e.is_manifold for e in b.edges)
        if raw and is_glb:
            bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=2e-8)
        non_manifold=sum(not e.is_manifold for e in b.edges)
        bad=sum(p.calc_area()<7e-14 for p in b.faces)
        vol=b.calc_volume(signed=True)
        assert not non_manifold and not bad and vol>0 and obj.data.uv_layers
        assert len(obj.data.materials)==1
        # Recover both sample directions against the actual reopened mesh.
        # This prevents checking just the intended linkage after an import drift.
        xyz=[v.co.copy() for v in b.verts]
        pts=expected.reshape(-1,3)*.001
        assert len(xyz)==len(pts)
        kd=KDTree(len(xyz))
        for i,p in enumerate(xyz):kd.insert(p,i)
        kd.balance()
        err=max(kd.find(Vector(p))[2] for p in pts)*1000
        assert err<.005
        floor=min(p.z for p in xyz)*1000
        assert -.005<floor<.034,(obj.name,floor)
        return BVHTree.FromBMesh(b),raw,err,vol*1e9,floor
    finally:
        b.free()


def audit(out,mode):
    s=load(out,mode)
    rows,length=layout()
    names=[name_link(i) for i in range(COUNT)]+["H204 Toggle bar"]
    assert set(names)=={o.name for o in s.objects}
    lp=[link_points(r) for r in rows]
    bar,_=bar_points(rows[-1])
    result=[mesh_check(s.objects[n],e,mode=="glb")
            for n,e in zip(names,[v for v,_ in lp]+[bar])]
    threads=[]
    for i in range(COUNT-1):
        p,q=lp[i][1],lp[i+1][1]
        together=result[i][0].overlap(result[i+1][0])
        assert not together,(i,"adjacent surfaces intersect")
        threads.extend((line_cross(rows[i],q),line_cross(rows[i+1],p)))
    # Check all nonadjacent loops too, including the clasp's free halves.
    for i in range(COUNT):
        for j in range(i+2,COUNT):
            assert not result[i][0].overlap(result[j][0]),(i,j)
    assert result[-1][0].overlap(result[-2][0]),"Missing intended brazed bar/bail contact"
    assert not any(result[-1][0].overlap(r[0]) for r in result[:-2])
    clear=2*(rows[0][4]-rows[0][5])
    bar_thickness=2*max(r for _,r in PROFILE)
    bar_length=PROFILE[-1][0]-PROFILE[0][0]
    eye_open=2*(rows[0][3]-rows[0][5])
    assert bar_thickness<clear and bar_length>eye_open
    pts=np.concatenate([v.reshape(-1,3) for v,_ in lp]+[bar.reshape(-1,3)])
    report=dict(mode=mode,app=bpy.app.version_string,dimensions_mm=np.ptp(pts,axis=0).tolist(),
                closed_bodies=len(result),chain_links=COUNT,neighbour_linkage_pairs=len(threads)//2,
                max_inner_normalised_cross=max(x[0] for x in threads),
                min_outer_normalised_cross=min(x[1] for x in threads),
                max_actual_vertex_error_mm=max(r[2] for r in result),
                raw_open_edges=sum(r[1] for r in result),
                min_volume_mm3=min(r[3] for r in result),
                ground_mm=[min(r[4] for r in result),max(r[4] for r in result)],
                laid_open_centreline_mm=length,clasp_eye_minor_open_mm=clear,
                clasp_eye_major_open_mm=eye_open,bar_width_mm=bar_thickness,bar_length_mm=bar_length,
                caveat="Open laid-down display; intended brazed bar contact only. No strength test, articulation simulation, alloy, or physical wearable sizing claimed.")
    target=out/("audit-"+mode+".json")
    if not target.exists():
        with target.open("x",encoding="utf8") as f:json.dump(report,f,indent=2)
    print("H204 AUDIT PASS",json.dumps(report),flush=True)


def orient(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()


def render(out,mode,view,size,samples):
    target=out/(f"{mode}-{view}-{size}.png")
    if target.exists():raise FileExistsError(target)
    scene=load(out,mode)
    bpy.ops.mesh.primitive_plane_add(size=2,location=(0,0,-.000065))
    floor=bpy.data.materials.new("Studio only / warm limestone paper")
    floor.use_nodes=True
    n=floor.node_tree.nodes["Principled BSDF"]
    n.inputs["Base Color"].default_value=(.48,.438,.376,1)
    n.inputs["Roughness"].default_value=.93
    bpy.context.object.data.materials.append(floor)
    for name,pos,energy,width,height,c in (
        ("Warm broad window",(-.26,-.22,.35),24.,.27,.52,(1.,.97,.91)),
        ("Silver reflection",(.24,.19,.21),15.,.10,.49,(.91,.95,1.)),
        ("Quiet toggle bounce",(.23,-.27,.10),7.,.24,.15,(1.,.97,.92)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=energy
        d.size=width;d.size_y=height;d.color=c
        o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=pos
        orient(o,(0,0,0.))
    world=bpy.data.worlds.new("Studio only / daylight fill")
    world.use_nodes=True;scene.world=world
    bg=world.node_tree.nodes["Background"];bg.inputs["Strength"].default_value=.22
    bg.inputs["Color"].default_value=(.46,.48,.48,1)
    a=bpy.data.cameras.new("Studio camera");o=bpy.data.objects.new("Studio camera",a)
    scene.collection.objects.link(o);scene.camera=o
    a.type="ORTHO";a.clip_start=.0005;a.clip_end=5.
    if view=="hero":
        o.location=(.056,-.096,.41);orient(o,(0,0,0));a.ortho_scale=.232
    else:
        o.location=(.012,-.20,.14);orient(o,(0,-.073,.0011));a.ortho_scale=.066
    scene.render.engine="CYCLES"
    prefs=bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type="OPTIX";prefs.refresh_devices()
    for x in prefs.devices:x.use=x.type=="OPTIX" and "RTX" in x.name
    assert any(x.use for x in prefs.devices),"No RTX OptiX device"
    scene.cycles.device="GPU";scene.cycles.samples=samples
    scene.cycles.use_denoising=True;scene.cycles.denoiser="OPENIMAGEDENOISE"
    scene.cycles.adaptive_threshold=.008
    scene.view_settings.view_transform="AgX"
    scene.render.resolution_x=size;scene.render.resolution_y=3*size//4
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGB"
    scene.render.filepath=str(target)
    bpy.ops.render.render(write_still=True)
    print("H204 RENDER COMPLETE",target,flush=True)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail"),nargs="?")
    p.add_argument("--project",type=Path,default=Path.cwd())
    p.add_argument("--rev",default="r01")
    p.add_argument("--size",type=int,default=1920)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert re.fullmatch("r[0-9]{2,3}",a.rev) and int(a.rev[1:])>0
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


if __name__=="__main__":
    main()
