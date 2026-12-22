"""Supplemental H024 photographs. Reads preserved native model, never saves it."""
import argparse
from pathlib import Path
import re
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,mat
from h003_mailbox import coat_rect
from h024_calima_curtain_holdback import draped

def config():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("revision");p.add_argument("--project-root",required=True,type=Path)
    p.add_argument("--view",required=True,choices=["hero","detail"])
    p.add_argument("--device",choices=["OPTIX","CPU"],default="OPTIX")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:p.error("invalid range")
    r=a.project_root.resolve(strict=True);d=r/"assets"/"Studio"/"H024"
    if not (r/"DOT_TASK.md").is_file() or d.resolve().parent!=r/"assets"/"Studio":p.error("expected project")
    q=(d/a.revision).resolve(strict=True)
    if q.parent!=d.resolve():p.error("expected revision in asset folder")
    a.source=q/"H024.blend";a.output=q/f"alt-blend-{a.view}-{a.size}.png"
    if not a.source.is_file() or a.source.is_symlink():p.error("missing preserved model")
    if a.output.exists() or a.output.is_symlink():raise FileExistsError(a.output)
    return a

def light(pos,target,power,width,color,h=None):
    bpy.ops.object.light_add(type="AREA",location=pos)
    x=bpy.context.object;x.data.energy=power;x.data.color=color
    x.data.shape="DISK" if h is None else "RECTANGLE";x.data.size=width
    if h is not None:x.data.size_y=h
    aim(x,target)

def shot(a):
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    css=collection("ALT photo only • dark warm wall",sc.collection)
    color,bs=mat("ALT photo only • smoked umber limewash",.86,(.060,.037,.026))
    n=color.node_tree.nodes;t=color.node_tree.links
    q=n.new("ShaderNodeTexNoise");q.inputs["Scale"].default_value=150.;q.inputs["Detail"].default_value=2.
    bump=n.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.14;bump.inputs["Distance"].default_value=.00022
    t.new(q.outputs["Fac"],bump.inputs["Height"]);t.new(bump.outputs[0],bs.inputs["Normal"])
    coat_rect(css,"ALT photo matte wall",-420.,466.,-46.,-.78,-310.,399.,color,r=9.,ed=1.01)
    if a.view=="detail":
        draped(sc)
        # Only the transient photo textile changes, never a modeled product material.
        w=sc.objects["Photo partial optical fabric drape"]
        fabric=w.data.materials[0];tone=(.088,.145,.117,1.)
        fabric.diffuse_color=tone
        n=fabric.node_tree.nodes["Principled BSDF"];n.inputs["Base Color"].default_value=tone
        w.location.y-=.008;w.location.x+=.003
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(x.type=="OPTIX" for x in p.devices):raise RuntimeError("OptiX unavailable")
        for x in p.devices:x.use=x.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.84);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-2.42
    sc.world=bpy.data.worlds.new("ALT photo only • muted cool bounce");sc.world.use_nodes=True
    b=sc.world.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.34,.39,.43,1.)
    b.inputs["Strength"].default_value=.22
    p=(.044,.059,.047)
    light((-.186,.177,.239),p,6.4,.121,(1.,.865,.722),.095)
    light((.195,.256,.166),p,2.85,.155,(1.,.963,.862),.214)
    light((.092,.177,-.071),p,1.21,.103,(.847,.908,1.))
    if a.view=="hero":pos,focus,scale=(.145,.318,.213),(.042,.058,.047),.217
    else:pos,focus,scale=(.178,.314,.148),(.044,.056,.053),.203
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.0006;aim(cam,Vector(focus))
    sc.render.filepath=str(a.output);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    shot(config())
