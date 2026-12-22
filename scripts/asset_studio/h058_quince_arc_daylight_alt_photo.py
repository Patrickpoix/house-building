"""H058 supplemental unlit daylight whole-strand plate; source assets stay unchanged."""
import argparse,re,sys
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,mat
from h003_mailbox import coat_rect
from h009_city_stroller import pipe
from h058_quince_arc_string_lights import A,EXPECTED,CABLE,SUPPORTY,lay

def inputs():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("revision");p.add_argument("--project-root",type=Path,required=True)
    p.add_argument("--size",type=int,default=2304);p.add_argument("--samples",type=int,default=40)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 500<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("valid revision/size/samples required")
    p=a.project_root.resolve(strict=True)
    if not (p/"DOT_TASK.md").is_file():raise ValueError("actual project required")
    a.out=(p/"assets"/"Studio"/"H058"/a.revision).resolve(strict=True)
    if a.out.parent!=(p/"assets"/"Studio"/"H058"):
        raise ValueError("local H058 Studio revision required")
    a.source=a.out/"H058.blend";a.target=a.out/f"alt-daylight-whole-blend-{a.size}.png"
    if not a.source.is_file():raise FileNotFoundError(a.source)
    if a.target.exists():raise FileExistsError(a.target)
    return a

def pose():
    # Orthographic frame: no foreground furniture, strong contrast on the strand.
    return (.125,3.326,.521),(-.024,.044,.310),3.201,.56

def gallery(sc):
    c=collection("Photo only • wide Quince Arc daylight against warm plaster",sc.collection)
    wall,_=mat("Photo only • neutral warm ecru limewash",.914,(.494,.417,.321))
    hook,_=mat("Photo only • oxidized saddle bronze hanger fixture",.475,(.166,.119,.077),.62)
    coat_rect(c,"Photo only • complete uninterrupted ecru plaster",-2206.,2206.,-24.3,15.2,-825.,1511.,
              wall,r=9.35,ed=0.)
    for i,(x,z) in enumerate(A):
        a=((x,13.9,z+5.86),(x,24.61,z+5.82),(x,36.2,z+5.88),(x,48.11,z+5.86),
          (x,56.25,z+7.14),(x,60.68,z+9.65),(x,62.72,z+13.81))
        pipe(c,"Photo only • revealed daylight hook "+str(i+1),a,2.29,hook,False)

def main(a):
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    parts={o.name:o for o in sc.objects if o.type=="MESH"}
    existing={o.name for o in sc.objects if o.type in {"CAMERA","LIGHT"}}
    if len(parts)!=EXPECTED or CABLE not in parts or existing:
        raise ValueError("requires an asset-only unaltered H058 blend scene")
    if sum(n.endswith("_hollow_ribbed_amber_shade") for n in parts)!=9 or sum(n.startswith("Hanger") for n in parts)!=3:
        raise ValueError("original nine lights and three hooks required")
    m=bpy.data.materials.get("H058 unlit frosted warm-white LED inner capsules")
    if m is not None:
        b=m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Emission Strength"].default_value=0.
    gallery(sc)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=13;sc.cycles.transmission_bounces=10
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for d in p.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    pos,target,zoom,ratio=pose()
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*ratio);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-.72
    sc.world=bpy.data.worlds.new("Photo only • warm open indirect daylight")
    sc.world.use_nodes=True;bg=sc.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value=(.791,.834,.869,1.);bg.inputs["Strength"].default_value=.46
    # Daylight is broad but a slightly offset key keeps nine unlit glass shades
    # and the actual 4.16 mm dark cable readable independently of wall shadows.
    for label,p,wat,w,h,color,target0 in (
        ("left soft broad daylight",(-.966,1.252,1.714),222.,1.31,1.12,(1.,.934,.825),(-.745,.031,.288)),
        ("center high diffused through room",(.076,1.515,1.242),129.,1.43,.95,(.916,.961,1.),(.14,.03,.266)),
        ("right shallow amber shell edge",(1.448,.709,1.289),108.,.69,.98,(1.,.908,.771),(1.077,.04,.332)),
        ("soft lower line lift",(.118,.849,-.318),31.,1.46,.72,(.968,.936,.872),(.0,.04,.204))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+label
        o.data.energy=wat;o.data.shape="RECTANGLE";o.data.size=w;o.data.size_y=h;o.data.color=color;aim(o,target0)
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0007
    aim(cam,target)
    if a.target.exists():raise FileExistsError(a.target)
    sc.render.filepath=str(a.target);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    main(inputs())
