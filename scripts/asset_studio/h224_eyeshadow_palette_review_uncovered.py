"""H224 r01 supplemental palette photographs, original powder and glazing unchanged.
Separates the transparent lid for a direct, low-key side-light view of the actual six colours.
Writes only an independent review subdirectory, never opens original files for write.
"""
import argparse
from pathlib import Path
import re
import sys
import bpy
from mathutils import Matrix,Vector

def aim(o,p):
    o.rotation_euler=(Vector(p)-o.location).to_track_quat("-Z","Y").to_euler()

def photo(a):
    out=a.project.resolve()/"assets"/"Studio"/"H224"/a.rev
    asset=out/"h224-terrace-six-pan-eyeshadow.blend"
    if not asset.is_file():raise FileNotFoundError(asset)
    dst=out/"review-uncovered";dst.mkdir(exist_ok=True)
    png=dst/f"blend-uncovered-{a.view}-{a.size}.png"
    if png.exists():raise FileExistsError(png)
    bpy.ops.wm.open_mainfile(filepath=str(asset),load_ui=False)
    s=bpy.context.scene
    tiers=[o for o in s.objects if o.name.startswith(("04 /","05 /"))]
    colors=[o for o in s.objects if o.name.startswith("07 /")]
    assert len(tiers)==2 and len(colors)==6
    # Both original glazing and frame move together off the photographed pan.
    # Their original parts, UVs and all six tested base colours remain untouched.
    for o in tiers:o.matrix_world=Matrix.Translation((.112,.015,-.01002))@o.matrix_world
    bpy.ops.mesh.primitive_plane_add(size=2.,location=(0.,0.,.00139))
    g=bpy.data.materials.new("STUDIO ONLY / smoked garnet-grey stone")
    g.use_nodes=True
    n=g.node_tree.nodes;l=g.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.019,.013,.015,1.)
    p.inputs["Roughness"].default_value=.955
    f=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    f.inputs["Scale"].default_value=1900.;b.inputs["Distance"].default_value=.000076;b.inputs["Strength"].default_value=.13
    l.new(c.outputs["Object"],f.inputs["Vector"])
    l.new(f.outputs["Fac"],b.inputs["Height"]);l.new(b.outputs["Normal"],p.inputs["Normal"])
    bpy.context.object.data.materials.append(g)
    for name,p,e,w,h,tint in (
        ("Neutral thin raking strip",(-.151,-.060,.122),9.75,.058,.151,(1.,.956,.909)),
        ("Low back for the two satin pigment disks",(.087,.160,.123),6.6,.107,.053,(1.,.932,.874)),
        ("Restrained fill for the cacao pan",(.073,-.139,.168),2.7,.115,.105,(.889,.952,1.)),
    ):
        z=bpy.data.lights.new(name,"AREA");z.shape="RECTANGLE";z.energy=e;z.size=w;z.size_y=h;z.color=tint
        o=bpy.data.objects.new(name,z);s.collection.objects.link(o);o.location=p;aim(o,(0.,0.,.008))
    w=bpy.data.worlds.new("STUDIO ONLY / subdued neutral loft")
    w.use_nodes=True;s.world=w;b=w.node_tree.nodes["Background"]
    b.inputs["Color"].default_value=(.450,.441,.456,1.);b.inputs["Strength"].default_value=.080
    d=bpy.data.cameras.new("Uncovered shade record");o=bpy.data.objects.new("Uncovered shade record",d)
    s.collection.objects.link(o);s.camera=o;d.type="ORTHO";d.clip_start=.0005;d.clip_end=4.
    if a.view=="overall":
        o.location=(.066,-.131,.225);aim(o,(-.0005,0.,.007));d.ortho_scale=.145
    else:
        o.location=(.049,-.120,.169);aim(o,(.0004,0.,.008));d.ortho_scale=.133
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for x in pref.devices:x.use=x.type=="OPTIX" and "RTX" in x.name
    assert any(x.use for x in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=a.samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.68
    s.render.resolution_x=a.size;s.render.resolution_y=3*a.size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(png);bpy.ops.render.render(write_still=True)
    print("H224 UNCOVERED REVIEW COMPLETE",png,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("view",choices=("overall","texture"))
    p.add_argument("--project",type=Path,default=Path.cwd())
    p.add_argument("--rev",default="r01");p.add_argument("--size",type=int,default=1920)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert re.fullmatch(r"r[0-9]{2,3}",a.rev) and int(a.rev[1:])>0
    assert (a.project/"DOT_TASK.md").is_file() and 480<=a.size<=4096 and 8<=a.samples<=256
    photo(a)
