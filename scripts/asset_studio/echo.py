"""Echo V01. Hollow scent vessel with a matched plug and facet-cut stopper."""
from math import pi,sin,cos
from pathlib import Path
import sys
import bpy
import numpy as np

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from meridian import metal,turn
from orbifolia import sweep
from worsted import plain
from camera_finish import material
from lute_wood import strips
from texture_a019_study import RESOLUTION as N

ASSET="Echo-V01"
ROOT=PROJECT/"assets"/"Studio"/ASSET


def crown(name,tint,distance,thickness,rough):
    mat=plain(name,(1.,1.,1.),rough)
    tree=mat.node_tree
    shader=tree.nodes['Principled BSDF']
    shader.inputs["Transmission Weight"].default_value=1.
    shader.inputs["IOR"].default_value=1.522
    medium=tree.nodes.new('ShaderNodeVolumeAbsorption')
    medium.inputs['Color'].default_value=(*tint,1.)
    medium.inputs['Density'].default_value=1./distance
    medium.location=(-295,-536)
    tree.links.new(medium.outputs[0],tree.nodes["Material Output"].inputs["Volume"])
    key="glTF Material Output"
    if key not in bpy.data.node_groups:
        group=bpy.data.node_groups.new(key,"ShaderNodeTree")
        # Blender 5.2 recognises the exporter settings group via its Occlusion input.
        # Leave that socket unlinked; Thickness is the only auxiliary value used.
        group.interface.new_socket(name="Occlusion",in_out='INPUT',socket_type="NodeSocketFloat")
        group.interface.new_socket(name="Thickness",in_out='INPUT',socket_type="NodeSocketFloat")
    output=tree.nodes.new('ShaderNodeGroup')
    output.node_tree=bpy.data.node_groups[key]
    output.inputs["Thickness"].default_value=thickness
    output.location=(-268,-799)
    return mat


def body(glass):
    # x, y, height and depth of relief. Continuous wet side, foot and mouth.
    profile=[
        (6.,3.,1.9,0),(18.,10.,1.34,0),(22.,12.,.26,0),(23.,12.6,0.,0),
        (27.,14.7,0.,0),(28.,15.2,.22,0),(29.,15.9,.89,0),(30.,16.4,2.,0),
        (30.8,17.,4.6,0),(31.4,17.6,6.8,0),(31.9,18.,7.6,.26),
        (32.8,18.7,9.6,.87),(35.1,20.1,14.,1.41),(37.2,21.1,19.,1.58),
        (39.5,22.1,26.,1.63),(40.4,22.4,33.,1.65),(40.2,22.1,40.,1.63),
        (38.85,21.5,47.,1.54),(36.1,20.1,53.,1.32),(32.8,18.7,58.,1.17),
        (28.9,17.7,62.,1.03),(24.,16.23,65.,.89),(18.8,14.44,67.6,.62),
        (14.4,12.14,69.36,.21),(12.3,11.25,70.5,0),(11.14,10.83,71.7,0),
        (10.72,10.72,73.,0),(10.56,10.56,74.45,0),(10.54,10.54,80.,0),
        (10.47,10.47,81.4,0),(10.13,10.13,82.05,0),(9.78,9.78,82.25,0),
        (7.7,7.7,82.25,0),(7.41,7.41,82.11,0),(7.26,7.26,81.67,0),
        (6.64,6.64,70.,0),(6.68,6.68,68.8,0),(7.55,7.55,67.05,0),
        (9.8,9.4,65.65,0),(15.44,12.,63.53,0),(20.6,13.5,61.29,0),
        (24.9,14.5,58.8,0),(28.66,15.22,55.53,0),(31.9,16.2,51.,0),
        (34.69,17.5,45.,0),(36.,18.1,39.,0),(36.26,18.5,33.,0),
        (35.5,18.24,26.,0),(33.5,17.34,20.,0),(30.1,15.,15.6,0),
        (27.1,13.87,13.6,0),(22.,11.81,12.,0),(17.,9.4,11.6,0),
        (11.,6.,11.4,0),(4.,2.,11.4,0)]
    a=np.arange(432)*2.*pi/432
    rings=[]
    for w,d,z,cut in profile:
        flute=.5+.5*np.cos(24.*(a+.0043*z))
        lift=cut*(flute**.61-.5)
        rings.append(np.stack(((w+lift)*np.cos(a),(d+lift)*np.sin(a),np.full_like(a,z)),axis=1))
    return sweep("Hollow fluted body",.001*np.array(rings),glass)


def mounting(out):
    rng=np.random.default_rng(457)
    # Circumferential lathe marks on the collar; shallow, irregular tool tracks.
    p=np.arange(N,dtype=np.float32)/N
    lathe=.61*strips(rng,4,856)+.32*strips(rng,8,451)
    lines=np.cos(2.*pi*(438.*p[:,None]+.075*strips(rng,6,42)))
    patina=.47*strips(rng,42,183)+.28*strips(rng,1346,1064)
    base=np.array((.937,.762,.462),np.float32)*(1.+.018*patina+.021*lathe)[...,None]
    mat=material(out,"Turned gilt",base,.234+.055*lathe+.026*patina,
                 .0011*lathe+.0008*lines+.0009*patina,72.)
    mat.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=1.
    return mat


def collar(name,profile,mat):
    obj=turn(name,profile,mat,hollow=True,count=192)
    rings=np.array(profile)
    z=rings[:,1]
    u=np.arange(193,dtype=np.float32)/192
    v=np.r_[z,z[0]]/72.
    uv=np.stack(np.broadcast_arrays(u[None,:],v[:,None]),axis=-1)
    coords=np.stack((uv[:-1,:-1],uv[:-1,1:],uv[1:,1:],uv[1:,:-1]),axis=2)
    obj.data.uv_layers.active.data.foreach_set("uv",coords.ravel().astype(np.float32))


def finial(mat):
    # The broad faces and narrow sides are cut from the same solid.
    profile=[(7.,6.,87.93),(7.82,6.91,90.14),(9.6,7.46,92.56),
             (19.3,10.56,102.4),(22.73,10.44,109.39),(21.22,9.91,113.76),
             (14.5,7.45,119.45),(9.44,5.65,120.97)]
    a=2.*pi*(np.arange(16)+.5)/16
    rings=[np.stack((w*np.cos(a),d*np.sin(a),np.full_like(a,z)),axis=1) for w,d,z in profile]
    obj=sweep("Cut stopper",.001*np.array(rings),mat)
    bpy.context.view_layer.objects.active=obj
    bevel=obj.modifiers.new("Ease arrises","BEVEL")
    bevel.width=.000173
    bevel.segments=3
    bevel.limit_method="ANGLE"
    bevel.angle_limit=.055
    bpy.ops.object.modifier_apply(modifier=bevel.name)
    mesh=obj.data
    # One area-weighted normal per vertex. Never split the refractive boundary.
    normals=np.zeros((len(mesh.vertices),3))
    for f in mesh.polygons:
        normals[list(f.vertices)]+=np.array(f.normal)*f.area
    normals/=np.linalg.norm(normals,axis=1,keepdims=True)
    mesh.normals_split_custom_set_from_vertices(normals.tolist())


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    glass=crown("Mist / fluted glass",(.594,.896,.857),.053,.004,.019)
    stopper=crown("Sea / cut glass",(.152,.625,.557),.017,.017,.012)
    plug=crown("Mist / plug",(.594,.896,.857),.053,.013,.143)
    gold=mounting(out)
    seal=plain("Soft seal",(.061,.042,.023),.685)
    inlay=metal("Midnight stripe",(.013,.038,.041),.284)
    body(glass)
    collar("Shoulder collar",[(10.78,73.14),(11.58,73.14),(11.97,73.44),
           (12.05,73.82),(12.05,74.23),(11.82,74.45),(11.73,74.61),
           (11.73,78.84),(11.89,78.98),(12.03,79.12),(12.03,79.58),
           (11.93,79.81),(11.46,80.07),(10.78,80.07)],gold)
    turn("Cushion liner",[(10.57,73.51),(10.85,73.6),(10.85,79.66),
         (10.51,79.66),(10.51,74.4)],seal,hollow=True)
    turn("Black enamel",[(11.7,75.87),(11.77,75.92),(11.77,77.63),(11.7,77.67)],
         inlay,hollow=True)
    turn("Plug",[(5.21,69.61),(6.19,69.81),(6.48,70.13),(7.07,81.62),
         (7.09,82.27),(7.16,82.65),(7.28,83.15),(7.28,84.84)],plug,count=192)
    turn("Lip gasket",[(7.25,82.27),(7.61,82.19),(9.65,82.19),
                         (10.14,82.39),(10.14,82.9),(7.53,82.9)],seal,hollow=True)
    turn("Stopper foot",[(7.36,84.94),(7.34,82.84),(9.72,82.84),(10.75,82.94),
         (11.06,83.31),(11.06,84.53),(10.47,85.14),(9.86,85.38),
         (9.37,85.73),(9.24,86.91),(9.58,87.31),(9.68,87.67),
         (9.68,88.07),(9.46,88.55),(8.91,88.7),(8.35,88.7),(8.12,88.42),
         (8.12,87.88),(7.36,87.73)],metal("Crown collet",(.823,.539,.178),.228))
    turn("Grip",[(9.14,85.78),(9.68,85.86,.16),(9.68,86.98,.16),(9.18,87.02)],
         inlay,knurl=74,hollow=True)
    turn("Stem seat",[(7.18,83.65),(7.38,83.65),(7.38,84.88),(7.15,84.88)],
         seal,hollow=True)
    turn("Finial bed",[(7.47,87.62),(7.95,87.83),(7.95,87.91),(7.36,88.02)],
         seal)
    finial(stopper)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_texcoords=True,export_normals=True,export_tangents=True,
                              export_materials="EXPORT",export_image_format="AUTO")
    print("BUILT",ASSET,flush=True)


if __name__=="__main__":
    tag=sys.argv[sys.argv.index("--")+1]
    assert tag.startswith("r") and tag[1:].isdigit()
    assert (PROJECT/"scripts"/"texture_a019_study.py").is_file()
    ROOT.mkdir(exist_ok=True,parents=True)
    marker=ROOT/".gitignore"
    if not marker.exists():
        with marker.open("x",encoding="ascii") as guard:
            guard.write("*\n")
    if marker.read_text(encoding="ascii").strip()!="*":
        raise ValueError("Expected local-only asset namespace")
    output=ROOT/tag
    output.mkdir(parents=True,exist_ok=False)
    build(output)
