"""Supplemental H201 use-state photo only. Never saves or exports the staging scene."""
import argparse
import math
import os
from pathlib import Path
import sys
from uuid import uuid4

import bpy
import numpy as np

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import h201_ring_cone as base


def ring(name, inside, height, thick, z, color, rough):
    # Rounded-rectangle annular cross section. The inner .31-mm fillet is
    # exactly the one represented by the H201 contact test's in-memory gauge.
    lo=inside*0.5; hi=lo+thick; inner=.31; outer=.43
    h=height*0.5
    profile=[]
    for r,w,f,a,b in (
        (hi-outer,-h+outer,outer,-90,0),
        (hi-outer,h-outer,outer,0,90),
        (lo+inner,h-inner,inner,90,180),
        (lo+inner,-h+inner,inner,180,270),
    ):
        for t in np.radians(np.linspace(a,b,12)):
            profile.append((r+f*math.cos(t),z+w+f*math.sin(t)))
    n=base.SLICES*2; k=len(profile)
    points=[(r*math.cos(math.tau*j/n)*.001,r*math.sin(math.tau*j/n)*.001,z*.001)
            for r,z in profile for j in range(n)]
    faces=[(i*n+j,i*n+(j+1)%n,((i+1)%k)*n+(j+1)%n,((i+1)%k)*n+j)
           for i in range(k) for j in range(n)]
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(points,[],faces)
    mesh.update()
    for face in mesh.polygons:
        face.use_smooth=True
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(obj)
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    shader=mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value=(*color,1)
    shader.inputs["Metallic"].default_value=1
    shader.inputs["Roughness"].default_value=rough
    mesh.materials.append(mat)


def render(project,target,size,samples):
    if target.suffix.lower()!=".png":
        raise ValueError("Specify a .png target")
    if not target.parent.is_dir():
        raise ValueError("The target directory must already exist")
    if target.exists():
        raise FileExistsError(target)
    asset=project/"assets"/"Studio"/base.ASSET/"r01"
    if target.is_relative_to(asset.resolve()):
        raise ValueError("Keep the supplemental shot outside the formal r01 folder")
    scene,_=base.open_file(asset,"blend")
    body,_=base.world_geom(bpy.data.objects[base.BODY],False)
    for label,bore,width,thick,color,rough in (
        ("Temporary silver band",15.7,2.1,1.10,(.72,.76,.78),.215),
        ("Temporary champagne band",21.,4.6,1.29,(.78,.51,.28),.275),
    ):
        check=base.witness(body,bore,width)
        print("STAGING SEAT",label,check,flush=True)
        ring(label,bore,width,thick,check["centre_z_mm"],color,rough)
    bpy.ops.mesh.primitive_plane_add(size=2,location=(0,0,-.00008))
    floor=bpy.data.materials.new("Temporary warm ivory sweep")
    floor.use_nodes=True
    p=floor.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.515,.469,.403,1)
    p.inputs["Roughness"].default_value=.88
    bpy.context.object.data.materials.append(floor)

    for label,loc,energy,width,height,c in (
        ("Warm key",(-.109,-.137,.159),3.7,.118,.165,(1,.945,.875)),
        ("Tall silver reflection",(.113,.103,.107),2.3,.050,.160,(.90,.95,1)),
        ("Quiet bounce",(.109,-.092,.049),.85,.112,.079,(1,.985,.94)),
    ):
        l=bpy.data.lights.new(label,"AREA")
        l.shape="RECTANGLE";l.energy=energy;l.size=width;l.size_y=height;l.color=c
        o=bpy.data.objects.new(label,l)
        scene.collection.objects.link(o)
        o.location=loc
        base.point(o,(0,0,.026))

    scene.world=bpy.data.worlds.new("Temporary daylight")
    scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value=(.57,.555,.53,1)
    bg.inputs["Strength"].default_value=.24
    d=bpy.data.cameras.new("Temporary review camera")
    camera=bpy.data.objects.new("Temporary review camera",d)
    scene.collection.objects.link(camera);scene.camera=camera
    d.type="ORTHO";d.ortho_scale=.075;d.clip_start=.0004;d.clip_end=5
    camera.location=(.087,-.125,.082)
    base.point(camera,(0,0,.026))

    scene.render.engine="CYCLES"
    prefs=bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type="OPTIX";prefs.refresh_devices()
    for dev in prefs.devices:
        dev.use=dev.type=="OPTIX" and "RTX" in dev.name
    assert any(d.use for d in prefs.devices),"RTX OptiX not available"
    scene.cycles.device="GPU";scene.cycles.samples=samples
    scene.cycles.use_denoising=True;scene.cycles.denoiser="OPENIMAGEDENOISE"
    scene.cycles.adaptive_threshold=.009
    scene.render.resolution_x=size;scene.render.resolution_y=size*3//4
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGB"
    scene.view_settings.view_transform="AgX"
    tmp=target.with_name("."+target.stem+"-"+uuid4().hex+".png")
    scene.render.filepath=str(tmp)
    try:
        bpy.ops.render.render(write_still=True)
        with tmp.open("rb") as f:
            assert f.read(8)==b"\x89PNG\r\n\x1a\n"
            f.seek(-12,2)
            assert f.read()==bytes.fromhex("0000000049454e44ae426082")
        # Same-directory atomic, non-replacing publish; Windows supports hardlinks on NTFS.
        os.link(tmp,target)
    finally:
        if tmp.exists():
            tmp.unlink()
    print("H201 REVIEW USE RENDER DONE",target,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--project",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--size",type=int,default=1920)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert 480<=a.size<=4096 and 8<=a.samples<=256
    assert (a.project/"DOT_TASK.md").is_file()
    render(a.project.resolve(),a.out.resolve(),a.size,a.samples)
