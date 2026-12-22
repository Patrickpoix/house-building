"""H204 alternate plum-linen review studio. No asset or original PNG writes."""
import argparse
import math
import os
from pathlib import Path
import re
import sys
from uuid import uuid4

import bpy
from mathutils import Vector


def point(obj, aim):
    obj.rotation_euler=(Vector(aim)-obj.location).to_track_quat("-Z","Y").to_euler()


def dress():
    bpy.ops.mesh.primitive_plane_add(size=2,location=(0,0,-.000065))
    material=bpy.data.materials.new("Review only / muted aubergine linen")
    material.use_nodes=True
    graph=material.node_tree;n=graph.nodes;l=graph.links
    p=n["Principled BSDF"]
    p.inputs["Roughness"].default_value=.92
    p.inputs["Sheen Weight"].default_value=.12
    p.inputs["Sheen Roughness"].default_value=.54
    coords=n.new("ShaderNodeTexCoord")
    def wave(axis,scale):
        w=n.new("ShaderNodeTexWave");w.wave_type="BANDS";w.bands_direction=axis
        w.inputs["Scale"].default_value=scale
        w.inputs["Distortion"].default_value=.42
        w.inputs["Detail Scale"].default_value=6.
        l.new(coords.outputs["Object"],w.inputs["Vector"])
        return w.outputs["Color"]
    blend=n.new("ShaderNodeMath");blend.operation="MULTIPLY"
    l.new(wave("X",315.),blend.inputs[0]);l.new(wave("Y",415.),blend.inputs[1])
    ramp=n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=.05
    ramp.color_ramp.elements[0].color=(.089,.043,.055,1.)
    ramp.color_ramp.elements[1].position=.89
    ramp.color_ramp.elements[1].color=(.126,.069,.082,1.)
    l.new(blend.outputs[0],ramp.inputs[0]);l.new(ramp.outputs[0],p.inputs["Base Color"])
    relief=n.new("ShaderNodeBump")
    relief.inputs["Strength"].default_value=.14
    relief.inputs["Distance"].default_value=.000064
    l.new(blend.outputs[0],relief.inputs["Height"])
    l.new(relief.outputs["Normal"],p.inputs["Normal"])
    bpy.context.object.data.materials.append(material)


def lighting(scene):
    for name,pos,aim,energy,w,h,tint in (
        ("Broad oblique gallery key",(-.18,-.21,.255),(0,0,0),18.5,.255,.42,(1.,.97,.91)),
        ("Long side highlight",(.21,.055,.11),(0,0,0),11.3,.066,.40,(.93,.96,1.)),
        ("Low narrow clasp line",(.10,-.175,.064),(0,-.072,.001),4.2,.048,.17,(1.,.94,.88)),
        ("Far edge bounce",(-.09,.22,.12),(0,.029,.001),4.8,.092,.22,(1.,1.,.98)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=energy
        d.size=w;d.size_y=h;d.color=tint
        o=bpy.data.objects.new(name,d);scene.collection.objects.link(o)
        o.location=pos
        point(o,aim)
    world=bpy.data.worlds.new("Review only / neutral daylight")
    world.use_nodes=True;scene.world=world
    bg=world.node_tree.nodes["Background"];bg.inputs["Strength"].default_value=.13
    bg.inputs["Color"].default_value=(.43,.46,.49,1)


def render(project,rev,view,size,samples):
    asset=project/"assets"/"Studio"/"H204"/rev
    if not (asset/"H204.blend").is_file():
        raise FileNotFoundError(asset/"H204.blend")
    output=asset/"review-plum"
    dest=output/(f"blend-{view}-plum-{size}.png")
    if dest.exists():raise FileExistsError(dest)
    bpy.ops.wm.open_mainfile(filepath=str(asset/"H204.blend"),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    objects=list(scene.objects)
    assert len(objects)==71 and all(o.type=="MESH" for o in objects)
    dress();lighting(scene)
    d=bpy.data.cameras.new("Review only / orthographic 4:3")
    camera=bpy.data.objects.new("Review only / camera",d)
    scene.collection.objects.link(camera);scene.camera=camera
    d.type="ORTHO";d.clip_start=.0005;d.clip_end=4.
    if view=="hero":
        camera.location=(.036,-.095,.40)
        point(camera,(0.,0.,.0012));d.ortho_scale=.238
    else:
        camera.location=(.015,-.20,.17)
        point(camera,(0.,-.073,.0012));d.ortho_scale=.063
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
    output.mkdir(exist_ok=True)
    tmp=output/("."+dest.stem+"-"+uuid4().hex+".png")
    scene.render.filepath=str(tmp)
    try:
        bpy.ops.render.render(write_still=True)
        with tmp.open("rb") as f:
            assert f.read(8)==b"\x89PNG\r\n\x1a\n"
            f.seek(-12,2)
            assert f.read()==bytes.fromhex("0000000049454e44ae426082")
        os.link(tmp,dest)
    finally:
        if tmp.exists():tmp.unlink()
    print("H204 PLUM REVIEW COMPLETE",dest,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("view",choices=("hero","detail"))
    p.add_argument("--project",required=True,type=Path)
    p.add_argument("--rev",default="r01")
    p.add_argument("--size",default=1920,type=int)
    p.add_argument("--samples",default=64,type=int)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert re.fullmatch(r"r[0-9]{2,3}",a.rev) and int(a.rev[1:])>0
    assert (a.project/"DOT_TASK.md").is_file() and 480<=a.size<=4096 and 8<=a.samples<=256
    render(a.project.resolve(),a.rev,a.view,a.size,a.samples)
