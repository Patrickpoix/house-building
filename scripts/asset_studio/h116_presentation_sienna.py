"""New H116 sienna studio photos; never alter the original mesh or PNGs.

Blender -b -P this_script.py -- r01 hero|detail [--size 1600] [--samples 64].
The serving pose and its quarter-wheel photo witness are temporary.
"""
import argparse
import math
from pathlib import Path
import sys
import tempfile

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import h116_raclette_melter as main

def curd_finish(name,colors,scale,roughness,bump_strength):
    m=main.plain(name,colors[1],roughness)
    tree=m.node_tree
    shader=tree.nodes["Principled BSDF"]
    coord=tree.nodes.new("ShaderNodeTexCoord")
    haze=tree.nodes.new("ShaderNodeTexNoise")
    haze.inputs["Scale"].default_value=scale
    haze.inputs["Detail"].default_value=3.5
    haze.inputs["Roughness"].default_value=.66
    tree.links.new(coord.outputs["Generated"],haze.inputs["Vector"])
    ramp=tree.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=.17
    ramp.color_ramp.elements[0].color=(*colors[0],1)
    ramp.color_ramp.elements[1].position=.82
    ramp.color_ramp.elements[1].color=(*colors[2],1)
    ramp.color_ramp.elements.new(.56).color=(*colors[1],1)
    tree.links.new(haze.outputs["Fac"],ramp.inputs["Fac"])
    tree.links.new(ramp.outputs["Color"],shader.inputs["Base Color"])
    fine=tree.nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value=94
    fine.inputs["Detail"].default_value=2.4
    tree.links.new(coord.outputs["Generated"],fine.inputs["Vector"])
    relief=tree.nodes.new("ShaderNodeBump")
    relief.inputs["Strength"].default_value=bump_strength
    relief.inputs["Distance"].default_value=.00055
    tree.links.new(fine.outputs["Fac"],relief.inputs["Height"])
    tree.links.new(relief.outputs["Normal"],shader.inputs["Normal"])
    return m

def cheese_photo_witness(yaw):
    # Quarter slice, visible cut faces and a thin separately glazed rind
    # wrapping just the curved edge rather than the whole wedge.
    x0,y0=main.CX-41,main.CY-28
    angles=[i*math.pi/2/49 for i in range(50)]
    def arc(a,b,z):
        return [(x0+a*math.cos(t),y0+b*math.sin(t),z) for t in angles]
    def pose(points):
        return [(*main.rotate_xy(x,y,yaw),z) for x,y,z in points]
    flesh=main.Mesh()
    flesh.add([pose([(x0,y0,z)]+arc(a,b,z)) for a,b,z in [
        (80.4,60.5,96.24),(83.0,62.6,97.0),(83.57,63.46,99.5),(84.13,63.99,110.8),
        (83.92,63.7,130.3),(83.06,63.1,158.9),(82.33,62.17,165.31),
        (80.56,60.78,168.25),(79.47,59.81,168.78)]])
    m=curd_finish("Temporary supple golden raclette cut surface",
                  ((.431,.206,.058),(.676,.403,.108),(.847,.621,.252)),10.4,.54,.18)
    bs=m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Subsurface Weight"].default_value=.045
    bs.inputs["Subsurface Radius"].default_value=(1,.47,.19)
    bs.inputs["Subsurface Scale"].default_value=.0017
    flesh.put("H116 temporary photo wedge",m)
    edge=main.Mesh()
    edge.add([pose(arc(a,b,z) + arc(a-w,b-w,z)[::-1]) for a,b,z,w in [
        (82.70,62.35,96.8,1.50),(84.29,64.11,102.3,1.45),(84.96,64.65,112.5,1.30),
        (84.62,64.42,132.,1.34),(83.86,63.76,158.4,1.25),
        (82.84,62.66,165.10,1.24),(81.39,61.23,167.69,1.18)]])
    edge.put("H116 temporary orange washed rind",
             curd_finish("Temporary paprika washed rind",
                         ((.177,.056,.016),(.328,.119,.030),(.516,.253,.075)),13.8,.59,.32))

def rendering(out,view,device,size,ns):
    dest=out/f"blend-{view}-sienna-{size}.png"
    main.check(not dest.exists(),f"Refusing to replace {dest}")
    scene,_=main.audit(out,"blend",record=False)
    if view=="detail":
        yaw=math.radians(80)
        main.part(scene,"Arm").rotation_euler.z+=yaw
        bpy.context.view_layer.update()
        cheese_photo_witness(yaw)
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.000075))
    bpy.context.object.data.materials.append(main.plain("Temporary smoke-sienna plaster",(.099,.058,.040),.88))
    world=bpy.data.worlds.new("Temporary neutral dusk bounce")
    world.use_nodes=True
    b=world.node_tree.nodes["Background"]
    b.inputs["Color"].default_value=(.51,.449,.397,1)
    b.inputs["Strength"].default_value=.15
    scene.world=world
    aim=Vector((-.004,-.031,.115 if view=="hero" else .10))
    for loc,power,sx,sy,tint in (
        ((-.43,-.34,.41),94.,.49,.28,(1.,.924,.820)),
        ((.39,.24,.36),47.,.36,.21,(.867,.930,1.)),
        ((.15,-.47,.16),24.,.27,.15,(1.,.954,.904))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        light=bpy.context.object
        light.data.shape="RECTANGLE"
        light.data.energy=power
        light.data.size=sx
        light.data.size_y=sy
        light.data.color=tint
        light.rotation_euler=(aim-light.location).to_track_quat("-Z","Y").to_euler()
    shot={
        "hero": ((-.011,-.003,.126),(-.398,-.542,.234),.469),
        "detail": ((.019,-.071,.110),(.233,-.527,.283),.489),
    }
    a,loc,scale=shot[view]
    target=Vector(a)
    bpy.ops.object.camera_add(location=target+Vector(loc))
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.002
    camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
    scene.camera=camera
    scene.render.engine="CYCLES"
    if device=="OPTIX":
        prefs=bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type="OPTIX"
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use=d.type=="OPTIX" and "RTX" in d.name
        main.check(any(d.use for d in prefs.devices),"No OptiX RTX device")
        scene.cycles.device="GPU"
    else:
        scene.cycles.device="CPU"
    scene.cycles.samples=ns
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.011
    scene.cycles.max_bounces=8
    scene.render.resolution_x=size
    scene.render.resolution_y=round(size*.75)
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium Low Contrast"
    scene.view_settings.exposure=-1.48
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h116-sienna-",dir=out) as folder:
        tmp=Path(folder)/"render.png"
        scene.render.filepath=str(tmp)
        bpy.ops.render.render(write_still=True)
        with tmp.open("rb") as f:
            f.seek(-12,2)
            main.check(f.read()==bytes.fromhex("0000000049454E44AE426082"),"Incomplete PNG")
        main.check(not dest.exists(),f"Refusing overwrite: {dest}")
        if sys.platform=="win32":
            tmp.rename(dest)
        else:
            import os
            os.link(tmp,dest)
    print("H116 SIENNA PNG SAVED",dest,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("revision")
    p.add_argument("view",choices=("hero","detail"))
    p.add_argument("--root",type=Path,default=Path.cwd())
    p.add_argument("--size",type=int,default=1600)
    p.add_argument("--samples",type=int,default=64)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    main.check(320<=a.size<=4096 and 1<=a.samples<=512,"Render arguments out of bounds")
    rendering(main.path(a.root.resolve(),a.revision),a.view,a.device,a.size,a.samples)
