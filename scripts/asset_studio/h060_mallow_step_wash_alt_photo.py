"""H060 supplementary matched-frame day/night proof using archived r01 geometry."""
import argparse,math,re,sys
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,mat
from h003_mailbox import coat_rect
from h060_mallow_step_plug_in_night_light import BEAM,EXPECTED,LENS,LOUVER,opt,outlet,rr

def args():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("revision");p.add_argument("--project-root",type=Path,required=True)
    p.add_argument("--view",choices=("day","night"),required=True)
    p.add_argument("--size",type=int,default=1760);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 500<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("valid revision, image size and sample count required")
    p=a.project_root.resolve(strict=True)
    if not (p/"DOT_TASK.md").is_file():raise ValueError("actual checkout required")
    a.out=(p/"assets"/"Studio"/"H060"/a.revision).resolve(strict=True)
    if a.out.parent!=p/"assets"/"Studio"/"H060":raise ValueError("local H060 Studio revision required")
    a.source=a.out/"H060.blend";a.target=a.out/f"alt-wash-{a.view}-blend-{a.size}.png"
    if not a.source.is_file():raise FileNotFoundError(a.source)
    if a.target.exists():raise FileExistsError(a.target)
    return a

def framing():
    return (.045,.151,-.115),(-.002,.015,-.058),.202,1.09

def environment(sc):
    c=collection("Photo only • matched nightlight skirting and floor witness",sc.collection)
    wall,_=mat("Photo only muted pale sage mineral wall",.86,(.179,.234,.197))
    skirting,_=mat("Photo only quiet olive plaster skirting",.80,(.229,.271,.206))
    f,_=mat("Photo only subtly warm ash floor receiving light",.745,(.273,.217,.153))
    coat_rect(c,"Photo only left wall",-418.,-30.2,-38.,-.22,-170.,392.,wall,r=4.2,ed=0.)
    coat_rect(c,"Photo only right wall",30.2,421.,-38.,-.22,-170.,392.,wall,r=4.2,ed=0.)
    coat_rect(c,"Photo only wall above",-37.,37.,-38.,-.22,76.05,398.,wall,r=4.2,ed=0.)
    coat_rect(c,"Photo only wall below",-36.4,37.,-38.,-.22,-170.,-28.52,wall,r=4.2,ed=0.)
    coat_rect(c,"Photo only warm skirting takes grazing light",-522.,533.,-.02,6.94,-167.0,-102.25,skirting,r=3.19,ed=0.)
    coat_rect(c,"Photo only real diffuse floor wash witness",-522.,533.,-16.42,561.,-184.,-166.80,
              f,r=6.12,ed=0.)
    outlet(c)
    return c

def area(name,pos,to,power,color,width,height,spread=156.):
    bpy.ops.object.light_add(type="AREA",location=pos)
    o=bpy.context.object;o.name="Photo only • "+name
    o.data.energy=power;o.data.shape="RECTANGLE";o.data.size=width;o.data.size_y=height
    o.data.spread=math.radians(spread);o.data.color=color;aim(o,to)
    return o

def night(c):
    # Photon source is at the measured exit of the physical cutoff. Its visible
    # warm luminous surface is recessed behind the existing shade.
    m=bpy.data.materials.new("Photo only luminous underside of the existing guide")
    m.use_nodes=True
    nt=m.node_tree;nt.nodes.clear()
    e=nt.nodes.new("ShaderNodeEmission");e.inputs["Color"].default_value=(1.,.634,.326,1.)
    e.inputs["Strength"].default_value=1.86
    out=nt.nodes.new("ShaderNodeOutputMaterial");nt.links.new(e.outputs[0],out.inputs["Surface"])
    rr(c,"Photo only emitting face just outside existing diffuser surface",0.,.349,17.9,3.32,1.26,
       4.291,4.344,m,opt)
    p=tuple(x*.001 for x in opt(0.,.34,8.56))
    target=tuple(p[i]+BEAM[i] for i in range(3))
    area("shallow wide optical exit for warm wash",p,target,1.29,(1.,.695,.390),.031,.0044,115.)

def main(a):
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    items={o.name for o in sc.objects if o.type=="MESH"}
    if len(items)!=EXPECTED or not {LENS,LOUVER}<=items:
        raise ValueError("H060 archived asset-only scene required")
    c=environment(sc)
    if a.view=="night":night(c)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=12;sc.cycles.diffuse_bounces=6;sc.cycles.transmission_bounces=9
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    # Identical camera, exposure, materials and ambient for both frames;
    # only the actual lamp graphic and room source are switched on.
    sc.world=bpy.data.worlds.new("Photo only • matched faint corridor daylight")
    sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.483,.573,.641,1.)
    bg.inputs["Strength"].default_value=.175
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-.91
    area("identical cool soft room fill",(-.104,.191,.111),(0.,.005,-.042),
         .75,(.868,.927,1.),.135,.155)
    area("subtle side bounce for shell legibility",(.087,.124,.047),(-.003,.004,-.058),
         .23,(1.,.958,.897),.072,.116)
    pos,look,zoom,ratio=framing()
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*ratio);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    bpy.ops.object.camera_add(location=pos)
    o=bpy.context.object;sc.camera=o;o.data.type="ORTHO";o.data.ortho_scale=zoom;o.data.clip_start=.0004;aim(o,look)
    if a.target.exists():raise FileExistsError(a.target)
    sc.render.filepath=str(a.target);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    main(args())
