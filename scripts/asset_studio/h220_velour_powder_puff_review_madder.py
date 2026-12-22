"""Independent H220 moody textile photography, r02 by default.
Reads the retained native asset and never saves it. Only non-overwriting photos
are written in review-madder. The photographed geometry is not modified.
"""
import argparse
import math
from pathlib import Path
import re
import sys
import bpy
from mathutils import Matrix,Vector

PALETTE={
  "01":((.354,.197,.153),.89,.18,"velour"),
  "02":((.125,.039,.034),.74,.19,"ribbon"),
  "03":((.170,.055,.044),.78,.14,"velour"),
  "04":((.529,.322,.224),.76,.11,"thread"),
  "05":((.449,.257,.195),.78,.11,"thread"),
}

def review_material(m,color,r,s,style):
    m.use_nodes=True;m.diffuse_color=(*color,1.)
    n=m.node_tree.nodes;l=m.node_tree.links
    p=next(x for x in n if x.type=="BSDF_PRINCIPLED")
    for tag in ("Base Color","Roughness","Normal"):
        for w in list(p.inputs[tag].links):l.remove(w)
    p.inputs["Base Color"].default_value=(*color,1.)
    p.inputs["Roughness"].default_value=r
    p.inputs["Sheen Weight"].default_value=s
    p.inputs["Specular IOR Level"].default_value=.26
    coord=n.new("ShaderNodeTexCoord");uv=n.new("ShaderNodeVectorMath");uv.operation="MULTIPLY"
    uv.inputs[1].default_value=(1.28,.94,1.1) if style=="velour" else (1.85,.72,1.2)
    l.new(coord.outputs["Object"],uv.inputs[0])
    f=n.new("ShaderNodeTexNoise")
    f.inputs["Scale"].default_value={"velour":5130.,"ribbon":4180.,"thread":3460.,"stone":1820.}[style]
    f.inputs["Detail"].default_value=2.3
    f.inputs["Roughness"].default_value=.68
    l.new(uv.outputs["Vector"],f.inputs["Vector"])
    bump=n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value={"velour":.38,"ribbon":.24,"thread":.12,"stone":.13}[style]
    bump.inputs["Distance"].default_value=.00010
    l.new(f.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    # Tilt the raking microfibres toward the edge without lightening the backing.
    if style in ("velour","ribbon"):
        ramp=n.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position=.13;ramp.color_ramp.elements[1].position=.91
        ramp.color_ramp.elements[0].color=tuple(.82*t for t in color)+(1.,)
        ramp.color_ramp.elements[1].color=tuple(1.15*t for t in color)+(1.,)
        l.new(f.outputs["Fac"],ramp.inputs["Fac"]);l.new(ramp.outputs["Color"],p.inputs["Base Color"])
    return m

def aim(o,p):
    o.rotation_euler=(Vector(p)-o.location).to_track_quat("-Z","Y").to_euler()

def render(a):
    out=a.project.resolve()/"assets"/"Studio"/"H220"/a.rev
    src=out/"h220-nacre-velour-powder-puff.blend"
    if not src.is_file():raise FileNotFoundError(src)
    dst=out/"review-madder";dst.mkdir(exist_ok=True)
    png=dst/f"blend-madder-{a.view}-{a.size}.png"
    if png.exists():raise FileExistsError(png)
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
    s=bpy.context.scene;ms=[o for o in s.objects if o.type=="MESH"]
    done=set()
    for o in ms:
        for m in o.data.materials:
            k=m.name[:2]
            if k in PALETTE and m.name not in done:
                review_material(m,*PALETTE[k]);done.add(m.name)
    assert len(done)==5,len(done)
    if a.view=="nap":
        rot=Matrix.Rotation(math.radians(144.),4,"Y")@Matrix.Rotation(math.radians(9.),4,"X")
        z=min((rot@o.matrix_world@v.co).z for o in ms for v in o.data.vertices)
        for o in ms:o.matrix_world=Matrix.Translation((0.,0.,-z+.00011))@rot@o.matrix_world
    bpy.ops.mesh.primitive_plane_add(size=2.,location=(0.,0.,-.00006))
    bg=review_material(bpy.data.materials.new("STUDIO ONLY / warm dusky brick slate"),(.020,.010,.012),.96,0.,"stone")
    bpy.context.object.data.materials.append(bg)
    for name,pos,e,w,h,col in (
        ("Thin raking strip on ribbon and nap",(-.113,-.035,.090),11.2,.042,.123,(1.,.924,.859)),
        ("Warm rear velvet edge",(.059,.116,.094),10.2,.054,.130,(1.,.897,.827)),
        ("Soft cool bounce to lift the handle",(.051,-.107,.059),4.1,.081,.082,(.883,.952,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0,.003,.014))
    world=bpy.data.worlds.new("STUDIO ONLY / low warm ambience")
    world.use_nodes=True;s.world=world
    b=world.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.427,.405,.443,1)
    b.inputs["Strength"].default_value=.121
    d=bpy.data.cameras.new("Madder velvet review");o=bpy.data.objects.new("Madder velvet review",d);s.collection.objects.link(o)
    s.camera=o;d.type="ORTHO";d.clip_start=.00045;d.clip_end=3
    if a.view=="ribbon":
        o.location=(.047,-.148,.063);aim(o,(0,.005,.012));d.ortho_scale=.098
    else:
        o.location=(-.116,-.084,.125);aim(o,(0,.006,.025));d.ortho_scale=.095
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for x in pref.devices:x.use=x.type=="OPTIX" and "RTX" in x.name
    assert any(x.use for x in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=a.samples;s.cycles.use_denoising=True
    s.cycles.denoiser="OPENIMAGEDENOISE";s.cycles.adaptive_threshold=.009
    s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.6
    s.render.resolution_x=a.size;s.render.resolution_y=3*a.size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(png);bpy.ops.render.render(write_still=True)
    print("H220 MADDER REVIEW COMPLETE",png,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("view",choices=("ribbon","nap"))
    p.add_argument("--project",type=Path,default=Path.cwd())
    p.add_argument("--rev",default="r02");p.add_argument("--size",type=int,default=1920)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert re.fullmatch(r"r[0-9]{2,3}",a.rev) and int(a.rev[1:])>0
    assert (a.project/"DOT_TASK.md").is_file() and 480<=a.size<=4096 and 8<=a.samples<=256
    render(a)
