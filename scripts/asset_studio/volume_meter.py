"""Measure constant-volume transmittance in scene-linear RGB with white-backed cells.
Run on a Studio revision. Detaches IOR and roughness in memory, not in the asset.
The top row uses the medium as delivered; the bottom row uses the requested
transmittance directly as Blender's absorption colour for a baseline.
"""
from pathlib import Path
import sys
import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import lookdev


def measure(asset,tag,mode,name,millimetres,*rgb):
    assert mode in ("blend","glb") and tag.startswith("r") and tag[1:].isdigit()
    assert asset.isascii() and asset.replace("-","").isalnum()
    target=np.array(rgb,dtype=float)
    assert target.shape==(3,) and np.all((target>0.)&(target<=1.))
    distance=float(millimetres)*.001
    assert 0.<distance<=.2
    paths=np.array([0.,1./3.,2./3.,1.,2.])*distance
    out=lookdev.ROOT/"assets"/"Studio"/asset/tag
    scene=lookdev.load(out,asset,mode)
    source=scene.objects[name].data.materials[0]
    cam=lookdev.studio(scene)
    for ob in scene.objects:
        if ob!=cam:
            ob.hide_render=True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=0.
    cam.location=(0,0,.49)
    cam.rotation_euler=(0,0,0)
    cam.data.type="ORTHO"
    cam.data.ortho_scale=.25
    scene.render.resolution_x=200
    scene.render.resolution_y=80
    scene.cycles.samples=6
    scene.cycles.use_denoising=False
    scene.cycles.use_adaptive_sampling=False
    scene.cycles.min_light_bounces=4
    scene.cycles.transmission_bounces=4
    scene.render.image_settings.file_format="OPEN_EXR"
    scene.render.image_settings.color_depth="32"
    scene.render.image_settings.color_mode="RGB"
    token="".join(ch for ch in name if ch.isalnum())
    file=out/f"meter-{token}-{mode}.exr"
    if file.exists():
        raise FileExistsError(str(file))
    scene.render.filepath=str(file)
    bpy.ops.mesh.primitive_plane_add(size=1.,location=(0,0,-.02))
    back=bpy.context.object
    white=bpy.data.materials.new("Emission")
    white.use_nodes=True
    em=white.node_tree.nodes.new("ShaderNodeEmission")
    white.node_tree.links.new(em.outputs[0],white.node_tree.nodes["Material Output"].inputs[0])
    back.data.materials.append(white)
    for row in range(2):
        mat=source.copy()
        nodes=mat.node_tree.nodes
        p=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
        p.inputs["IOR"].default_value=1.
        p.inputs["Roughness"].default_value=0.
        if row==0:
            v=next(n for n in nodes if n.type=="VOLUME_ABSORPTION")
            v.inputs["Color"].default_value=(*target,1.)
            v.inputs["Density"].default_value=1./distance
        for j,d in enumerate(paths):
            if d==0.:
                continue  # Open reference column for both rows.
            bpy.ops.mesh.primitive_cube_add(size=1.,location=((j-2)*.05,(row-.5)*.05,d*.5))
            ob=bpy.context.object
            ob.scale=(.048,.048,d)
            ob.data.materials.append(mat)
    bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(str(file),check_existing=False)
    pix=np.asarray(im.pixels[:]).reshape((80,200,4))[:,:,:3]
    for row,label in enumerate(("direct","delivered")):
        y=20+40*row
        readings=np.stack([pix[y-10:y+10,k-10:k+10].mean(axis=(0,1)) for k in [20,60,100,140,180]])
        readings/=readings[0].copy()
        error=np.max(abs(readings-target**(paths[:,None]/distance)))
        print("CHECK",mode,label,millimetres,"mm",np.round(readings[3],6),"max",error)


if __name__=="__main__":
    measure(*sys.argv[sys.argv.index("--")+1:])
