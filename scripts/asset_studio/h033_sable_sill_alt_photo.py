"""H033 supplemental photos, preserving the existing native mesh, materials and images."""
import argparse
from pathlib import Path
import re
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,mat
from h003_mailbox import coat_rect
from h033_sable_sill_threshold_ramp import BASE,NOSE

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("revision");p.add_argument("--project-root",required=True,type=Path)
    p.add_argument("--view",choices=("profile","installed"),required=True)
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        p.error("revision rNN/rNNN; size 320–3000; samples 4–256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():p.error("actual project checkout required")
    asset=(root/"assets"/"Studio"/"H033").resolve(strict=True)
    a.out=(asset/a.revision).resolve(strict=True)
    if asset.parent!=root/"assets"/"Studio" or a.out.parent!=asset:p.error("expected original asset revision")
    a.src=a.out/"H033.blend";a.dest=a.out/f"alt-blend-{a.view}-{a.size}.png"
    if not a.src.is_file():p.error("existing H033.blend needed")
    if a.dest.exists():raise FileExistsError(a.dest)
    return a

def stage(sc,placed):
    c=collection("Supplemental photo only • cool dark slate and warmer timber",sc.collection)
    floor,b=mat("Photo only • deep teal charcoal slab",.907,(.037,.061,.060))
    n=floor.node_tree.nodes;l=floor.node_tree.links
    q=n.new("ShaderNodeTexNoise");q.inputs["Scale"].default_value=95.;q.inputs["Detail"].default_value=2.2
    r=n.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color=(.022,.041,.043,1.)
    r.color_ramp.elements[1].color=(.039,.067,.064,1.)
    l.new(q.outputs["Fac"],r.inputs[0]);l.new(r.outputs[0],b.inputs["Base Color"])
    coat_rect(c,"Photo matte slate at nominal grade",-1800.,1800.,-1475.,1220.,-49.,-.29,floor,r=12.5,ed=.71)
    if not placed:return
    timber,b=mat("Photo only • fumed wood landing",.802,(.091,.077,.057))
    n=timber.node_tree.nodes;l=timber.node_tree.links
    tc=n.new("ShaderNodeTexCoord");g=n.new("ShaderNodeVectorMath");g.operation="MULTIPLY"
    g.inputs[1].default_value=(4.1,100.,31.);l.new(tc.outputs["Generated"],g.inputs[0])
    q=n.new("ShaderNodeTexNoise");q.inputs["Scale"].default_value=3.2;q.inputs["Detail"].default_value=2.4
    l.new(g.outputs["Vector"],q.inputs["Vector"])
    r=n.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position=.12;r.color_ramp.elements[0].color=(.044,.036,.031,1.)
    r.color_ramp.elements[1].position=.87;r.color_ramp.elements[1].color=(.126,.091,.061,1.)
    l.new(q.outputs["Fac"],r.inputs[0]);l.new(r.outputs[0],b.inputs["Base Color"])
    coat_rect(c,"Photo warm threshold at actual high lip",-600.,600.,208.38,653.,-.09,34.68,timber,r=2.6,ed=.33)
    post,_=mat("Photo only • clay-black door jamb",.873,(.074,.057,.045))
    for sg in (-1,1):
        a,b=sorted((sg*447.,sg*603.))
        coat_rect(c,"Photo side of doorway",a,b,234.,407.,34.35,528.,post,r=7.4,ed=.58)
    shade,_=mat("Photo only • reduced door recess strip",.880,(.030,.032,.027))
    coat_rect(c,"Photo dark landing back edge",-604.,604.,608.,657.,32.8,41.7,shade,r=3.7,ed=.35)

def lights(sc):
    sc.world=bpy.data.worlds.new("Photo only • muted blue-grey envelope");sc.world.use_nodes=True
    q=sc.world.node_tree.nodes["Background"]
    q.inputs["Color"].default_value=(.443,.493,.518,1.);q.inputs["Strength"].default_value=.31
    for label,pos,power,w,h,color,look in (
        ("Grazing key keeps hinge lip and relief readable",(.423,-.443,.385),33.,.63,.27,(1.,.901,.789),(0.,.015,.021)),
        ("Long narrow seam reflection",(.0,.245,.444),17.3,.91,.085,(1.,.846,.691),(0.,.182,.033)),
        ("Soft ambient side lift",(-.493,.019,.535),14.,.56,.40,(.799,.864,1.),(.012,-.016,.023)),
        ("Toe separation foot light",(.261,-.543,.134),5.8,.38,.14,(.944,.971,1.),(.028,-.108,.019))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        o=bpy.context.object;o.name="Photo only • "+label;d=o.data;d.energy=power;d.shape="RECTANGLE"
        d.size=w;d.size_y=h;d.color=color;aim(o,look)

def render(a):
    bpy.ops.wm.open_mainfile(filepath=str(a.src),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    if BASE not in sc.objects or NOSE not in sc.objects:raise ValueError("not the original H033 asset")
    stage(sc,a.view=="installed");lights(sc)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for d in p.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(.68 if a.view=="profile" else .78))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.35
    if a.view=="profile":pos,look,zoom=(1.020,-.362,.142),(.133,.029,.019),.652
    else:pos,look,zoom=(.725,-1.015,.390),(0.,.077,.066),1.131
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.001
    aim(cam,look);sc.render.filepath=str(a.dest);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    render(cli())
