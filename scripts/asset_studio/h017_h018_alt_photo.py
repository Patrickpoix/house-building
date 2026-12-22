"""Photography-only alternate for existing Studio H017/H018 native assets.

No geometry/material substitutions in source files, no edits to original
views, no native/GLB exports. Creates only an exclusive alt-blend*.png.
"""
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
import h017_sere_scissor_arm_closer as H017
import h018_river_stone_ring_knocker as H018

PRESETS={
    ("H017","installed"):((.375,.536,.441),(-.018,.044,.052),.406,.744),
    ("H017","open"):((.151,.408,.532),(-.104,.098,.047),.407,.779),
    ("H018","hero"):((.149,.351,.211),(0.,.010,.088),.219,.84),
    ("H018","detail"):((.211,.294,.161),(0.,.042,.085),.197,.87),
}

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("asset",choices=["H017","H018"]);p.add_argument("revision")
    p.add_argument("--project-root",required=True,type=Path)
    p.add_argument("--view",required=True,choices=["installed","open","hero","detail"])
    p.add_argument("--device",choices=["OPTIX","CPU"],default="OPTIX")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if (a.asset,a.view) not in PRESETS:p.error("unsupported view for this asset")
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        p.error("revision rNN/rNNN, size 320–3000, samples 4–256")
    r=a.project_root.resolve(strict=True);q=r/"assets"/"Studio"/a.asset
    if not (r/"DOT_TASK.md").is_file() or q.resolve().parent!=r/"assets"/"Studio":
        p.error("expected actual project")
    a.folder=(q/a.revision).resolve(strict=True)
    if a.folder.parent!=q.resolve():p.error("revision must be inside Studio asset path")
    a.source=a.folder/(a.asset+".blend")
    a.output=a.folder/f"alt-blend-{a.view}-{a.size}.png"
    if not a.source.is_file() or a.source.is_symlink():p.error("preserved asset missing")
    if a.output.exists() or a.output.is_symlink():raise FileExistsError(a.output)
    return a

def timber(name,low,high,zgrain):
    m,bs=mat(name,.703,tuple((l+h)/2 for l,h in zip(low,high)))
    nt=m.node_tree;N=nt.nodes;L=nt.links
    tc=N.new("ShaderNodeTexCoord")
    scale=N.new("ShaderNodeVectorMath");scale.operation="MULTIPLY"
    scale.inputs[1].default_value=zgrain
    L.new(tc.outputs["Generated"],scale.inputs[0])
    noise=N.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=4.4
    noise.inputs["Roughness"].default_value=.63;noise.inputs["Detail"].default_value=2.
    L.new(scale.outputs[0],noise.inputs["Vector"])
    r=N.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position=.16;r.color_ramp.elements[0].color=(*low,1.)
    r.color_ramp.elements[1].position=.88;r.color_ramp.elements[1].color=(*high,1.)
    L.new(noise.outputs["Fac"],r.inputs[0]);L.new(r.outputs[0],bs.inputs["Base Color"])
    b=N.new("ShaderNodeBump");b.inputs["Strength"].default_value=.105;b.inputs["Distance"].default_value=.00035
    L.new(noise.outputs["Fac"],b.inputs["Height"]);L.new(b.outputs[0],bs.inputs["Normal"])
    return m

def background(sc,a):
    c=collection("ALT photo only • warm deep-toned architectural sample",sc.collection)
    drift,_=mat("ALT photo only • charcoal warm plaster",.867,(.041,.036,.030))
    coat_rect(c,"ALT dark recess outside the door",-1600.,1600.,-365.,-275.,-1100.,1500.,drift,r=8.,ed=1.2)
    if a.asset=="H017":
        moss,_=mat("ALT photo only • browned black frame",.746,(.043,.036,.030))
        wood=timber("ALT photo only • sumptuous dark cherry",(.065,.030,.020),(.118,.066,.038),(3.8,61.,112.))
        header_z=58.9
        coat_rect(c,"ALT fixed door header",-374.,380.,-57.,-.75,header_z,311.,moss,r=3.7,ed=1.2)
        leaf=coat_rect(c,"ALT moving dark cherry leaf",-221.5,359.,-41.2,-1.32,
                       -274.,54.5,wood,r=3.7,ed=1.3)
        da=57. if a.view=="open" else 0.
        H017.pose(da)
        leaf.matrix_world=H017.move(H017.HINGE,H017.HINGE,da*0.017453292519943295)@leaf.matrix_world
    else:
        wood=timber("ALT photo only • warm charcoal-stained ash",(.032,.027,.019),(.068,.058,.039),(76.,40.,4.))
        coat_rect(c,"ALT wide charcoal ash door",-340.,340.,-38.8,-.94,-285.,481.,wood,r=7.8,ed=1.5)
        if a.view=="detail":H018.tilt(H018.POSE)
    bpy.context.view_layer.update()

def light(pos,aim_at,power,sz,color,shape="DISK",other=None):
    bpy.ops.object.light_add(type="AREA",location=pos)
    o=bpy.context.object;o.data.energy=power;o.data.shape=shape;o.data.size=sz;o.data.color=color
    if other is not None:o.data.size_y=other
    aim(o,aim_at)

def render(a):
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    background(sc,a)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        r=bpy.context.preferences.addons["cycles"].preferences;r.compute_device_type="OPTIX";r.refresh_devices()
        if not any(d.type=="OPTIX" for d in r.devices):raise RuntimeError("OptiX unavailable")
        for d in r.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.view_settings.view_transform="AgX"
    sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.37
    sc.render.resolution_x=a.size
    pos,focus,scale,ratio=PRESETS[a.asset,a.view]
    sc.render.resolution_y=round(a.size*ratio);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.world=bpy.data.worlds.new("ALT photo only • black bounce studio");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.33,.355,.397,1.)
    bg.inputs["Strength"].default_value=.30
    if a.asset=="H017":
        light((-.295,.258,.387),focus,57.,.124,(1.,.918,.809))
        light((.335,.301,.282),focus,29.,.184,(1.,.964,.880),"RECTANGLE",.275)
        light((.023,.104,.534),focus,27.,.205,(.888,.937,1.),"RECTANGLE",.266)
    else:
        light((-.163,.225,.276),focus,27.,.096,(1.,.907,.787))
        light((.194,.261,.194),focus,18.,.133,(1.,.962,.880),"RECTANGLE",.202)
        light((.084,.247,-.061),focus,8.9,.112,(.874,.930,1.))
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.001;aim(cam,Vector(focus))
    sc.render.filepath=str(a.output)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    render(cli())
