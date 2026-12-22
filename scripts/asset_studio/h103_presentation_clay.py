"""H103 camera-locked alternate presentation. Does not change BLEND/GLB or prior renders.

Run from original project root with Blender and:
 -- r01 blend hero --size 1600 --samples 68
 -- r01 blend detail --size 1600 --samples 68
Saves only in assets/Studio/H103/r01/presentation-clay, refusing overwrite.
"""
import argparse
from pathlib import Path
import sys
import tempfile

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import h103_chopstick_rest as base


def orient(o, target):
    o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()


def change_witness_finish():
    # This material is allocated only by the temporary chopstick function.
    # Limit edits to the actual witness meshes, not the imported ceramic.
    for ob in bpy.context.scene.objects:
        if ob.type!="MESH" or not ob.name.startswith("Temporary maple reference 230 mm"):
            continue
        m=ob.data.materials[0]
        base.check(m.name.startswith("Temporary clean maple chopsticks"),"Unexpected witness material")
        nt=m.node_tree
        shader=nt.nodes["Principled BSDF"]
        ramp=next(n.color_ramp for n in nt.nodes if n.type=="VALTORGB")
        ramp.elements[0].color=(.052,.025,.012,1)
        ramp.elements[1].color=(.248,.131,.065,1)
        shader.inputs["Roughness"].default_value=.40
        shader.inputs["Coat Weight"].default_value=.065
        shader.inputs["Coat Roughness"].default_value=.43


def render(root, revision, mode, view, device, size, samples):
    out=base.path(root,revision)
    review=out/"presentation-clay"
    dst=review/f"{mode}-{view}-clay-{size}.png"
    base.check(not dst.exists(),f"Not overwriting {dst}")
    scene,data=base.audit(out,mode,record=False)
    if view=="detail":
        base.temp_sticks(data)
        change_witness_finish()
    # Muted chestnut clay stage with no compositing change to the asset.
    # Broad key at grazing incidence across X makes both saddle shoulders
    # give opposite gradations. A soft, small rear-right kicker draws the
    # top/back rim; restrained neutral fill keeps clay from color casting.
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.000065))
    stage=base.plain("Temporary muted chestnut clay",(.142,.079,.056),.87)
    bpy.context.object.data.materials.append(stage)
    world=bpy.data.worlds.new("Temporary neutral subdued ambient")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.36,.39,.43,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.19
    scene.world=world
    lighting=(
        ((-.145,-.087,.13),3.80,.177,.100,(1,.946,.873)),
        ((.047,.097,.079),1.39,.089,.038,(.883,.952,1)),
        ((.114,-.118,.078),.37,.154,.100,(1.,.977,.932)),
    )
    for loc,power,sx,sy,tint in lighting:
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx
        ob.data.size_y=sy
        ob.data.color=tint
        orient(ob,(0,0,.008))
    # Original H103 framing and poses stay fixed for a direct comparison.
    aim=Vector((0,0,.006) if view=="hero" else (0,-.021,.013))
    pos=Vector((.11,-.17,.135) if view=="hero" else (.105,-.14,.127))
    bpy.ops.object.camera_add(location=pos+aim)
    cam=bpy.context.object
    cam.data.type="ORTHO"
    cam.data.ortho_scale=.084 if view=="hero" else .115
    cam.data.clip_start=.001
    orient(cam,aim)
    scene.camera=cam
    scene.render.engine="CYCLES"
    if device=="OPTIX":
        prefs=bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type="OPTIX"
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use=d.type=="OPTIX" and "RTX" in d.name
        base.check(any(d.use for d in prefs.devices),"No OptiX RTX device")
        scene.cycles.device="GPU"
    else:
        scene.cycles.device="CPU"
    scene.cycles.samples=samples
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.010
    scene.cycles.max_bounces=7
    scene.render.resolution_x=size
    scene.render.resolution_y=round(size*.75)
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=-.25
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    review.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".h103-clay-",dir=review) as scratch:
        f=Path(scratch)/"render.png"
        scene.render.filepath=str(f)
        bpy.ops.render.render(write_still=True)
        with f.open("rb") as inp:
            inp.seek(-12,2)
            base.check(inp.read()==bytes.fromhex("0000000049454E44AE426082"),"Incomplete PNG")
        base.check(not dst.exists(),f"Not overwriting {dst}")
        if sys.platform=="win32":
            f.rename(dst)
        else:
            import os
            os.link(f,dst)
    print("H103 CLAY PNG SAVED",dst,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("revision")
    p.add_argument("format",choices=("blend","glb"))
    p.add_argument("view",choices=("hero","detail"))
    p.add_argument("--root",type=Path,default=Path.cwd())
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    p.add_argument("--size",type=int,default=1600)
    p.add_argument("--samples",type=int,default=68)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    base.check(320<=a.size<=4096 and 1<=a.samples<=512,"Render parameters")
    render(a.root.resolve(),a.revision,a.format,a.view,a.device,a.size,a.samples)


if __name__=="__main__":
    main()
