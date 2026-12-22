"""H135 - two lower-key photos of the verified existing kitchen thermometer.
Only creates uniquely named PNGs. Product BLEND/GLB, shaders and originals
remain untouched. The LCD is a visible physical model, not overlaid text.
Blender -- espresso r01 hero|readout|folded
"""
import argparse
from pathlib import Path
import sys
import tempfile

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import h135_folding_kitchen_thermometer as source

SPECS={
    "hero": ((-.038,-.022,.010),(.062,-.174,.163),.225,9.35),
    "readout": ((.0018,.0012,.012),(.011,-.036,.192),.064,6.1),
    "folded": ((.002,-.008,.009),(.043,-.139,.150),.145,8.8),
}
LIGHTS={
    "hero": (((-.137,-.177,.210),9.4,.212,.112,(1,.944,.858)),
             ((-.041,.148,.141),12.9,.208,.055,(.920,.955,1)),
             ((.094,-.196,.084),3.8,.112,.052,(1,.965,.896))),
    "readout": (((-.103,-.102,.097),4.45,.107,.065,(1,.944,.871)),
                ((.091,.091,.123),6.2,.121,.056,(.932,.963,1)),
                ((-.093,.108,.072),1.8,.086,.052,(1,.957,.901))),
    "folded": (((-.103,-.164,.148),7.9,.181,.083,(1,.939,.849)),
               ((.112,.144,.137),9.1,.162,.052,(.922,.958,1)),
               ((.065,-.112,.072),2.1,.111,.052,(1,.956,.887))),
}

def render(root,revision,view,dev,size,samples):
    out=source.path(root,revision)
    dst=out/f"blend-{view}-espresso-{size}.png"
    source.check(not dst.exists(),f"Refusing to overwrite: {dst}")
    scene,_=source.audit(out,"blend",record=False)
    if view=="folded":
        for role in ("Rotor","Probe"):
            source.part(scene,role).rotation_euler.z-=source.OPEN
    # The materials loaded from the original model are used without edits.
    bpy.ops.mesh.primitive_plane_add(size=10,location=(0,0,-.00010))
    stage=bpy.context.object
    stage.data.materials.append(source.plain("Temporary camera backdrop, dark warm slate",(.082,.072,.057),.915))
    world=bpy.data.worlds.new("Temporary foil-free reflection dome")
    world.use_nodes=True
    bg=world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value=(.52,.497,.456,1)
    bg.inputs["Strength"].default_value=.135
    scene.world=world
    focus,offset,scale,roll=SPECS[view]
    aim=Vector(focus)
    for loc,power,x,y,color in LIGHTS[view]:
        bpy.ops.object.light_add(type="AREA",location=loc)
        light=bpy.context.object
        light.data.shape="RECTANGLE"
        light.data.energy=power
        light.data.size=x
        light.data.size_y=y
        light.data.color=color
        light.rotation_euler=(aim-light.location).to_track_quat("-Z","Y").to_euler()
    bpy.ops.object.camera_add(location=aim+Vector(offset))
    cam=bpy.context.object
    cam.data.type="ORTHO"
    cam.data.ortho_scale=scale
    cam.data.clip_start=.0017
    facing=(aim-cam.location).to_track_quat("-Z","Y")
    cam.rotation_euler=(facing @ Quaternion((0.,0.,1.),roll*.0174532925199433)).to_euler()
    scene.camera=cam
    scene.render.engine="CYCLES"
    if dev=="OPTIX":
        prefs=bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type="OPTIX"
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use=d.type=="OPTIX" and "RTX" in d.name
        source.check(any(d.use for d in prefs.devices),"No OptiX RTX device")
        scene.cycles.device="GPU"
    else:
        scene.cycles.device="CPU"
    scene.cycles.samples=samples
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.009
    scene.cycles.max_bounces=7
    scene.render.resolution_x=size
    scene.render.resolution_y=round(.75*size)
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=-1.68 if view!="readout" else -1.43
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h135-espresso-",dir=out) as td:
        file=Path(td)/"photo.png"
        scene.render.filepath=str(file)
        bpy.ops.render.render(write_still=True)
        with file.open("rb") as inp:
            inp.seek(-12,2)
            source.check(inp.read()==bytes.fromhex("0000000049454E44AE426082"),"Incomplete PNG")
        source.check(not dst.exists(),f"Refusing to overwrite: {dst}")
        if sys.platform=="win32":
            file.rename(dst)
        else:
            import os
            os.link(file,dst)
    print("H135 alternate PNG",dst,flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("espresso",))
    p.add_argument("revision")
    p.add_argument("view",choices=tuple(SPECS))
    p.add_argument("--root",type=Path,default=Path.cwd())
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    p.add_argument("--size",type=int,default=1600)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    source.check(320<=a.size<=4096 and 1<=a.samples<=512,"Render arguments out of bounds")
    render(a.root.resolve(),a.revision,a.view,a.device,a.size,a.samples)

if __name__=="__main__":
    main()

# END H135 PRESENTATION
