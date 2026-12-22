"""H066 photo-only darker reshoot from the archived native r01 Low Tide cassette.
Loads existing BLEND read-only. Never writes a BLEND, GLB, or existing PNG.
Only camera, lights, tabletop and render-only opened/exploded poses change.
"""
import argparse,re,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,mat
from h003_mailbox import coat_rect
from h066_low_tide_compact_audio_cassette import UPPER,LABEL_A,STRIP,NOSE

MODES={
 "hero":((.045,-.103,.168),(0.,0.,.006),.137,.88),
 "label":((.009,-.041,.194),(0.,.004,.009),.116,.84),
 "opened":((.060,-.135,.157),(0.,.017,.022),.160,.96),
 "path":((.018,-.158,.105),(0.,-.021,.009),.119,.70)}
OPEN_SET={UPPER,LABEL_A,"A_own_original_printed_cassette_title_card","A_independent_original_small_warm_masking_band",
          "A_narrow_independent_clear_window_between_the_two_reels","A_beveled_front_nose_plate_real_drive_guide_holes"}
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("revision");p.add_argument("--project-root",required=True,type=Path)
    p.add_argument("--view",choices=tuple(MODES),required=True)
    p.add_argument("--size",type=int,default=1760);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("invalid revision, size or samples")
    r=a.project_root.resolve(strict=True)
    if not (r/"DOT_TASK.md").is_file():raise ValueError("expected actual project checkout")
    base=r/"assets"/"Studio"/"H066"; d=base/a.revision
    if base.resolve().parent!=r/"assets"/"Studio" or d.resolve().parent!=base.resolve():
        raise ValueError("stay inside the archived local H066 folder")
    a.src=d/"H066.blend";a.dest=d/f"alt-warm-{a.view}-blend-{a.size}.png"
    if not a.src.is_file():raise FileNotFoundError(a.src)
    if a.dest.exists():raise FileExistsError(a.dest)
    return a

def pose(sc,v):
    if v not in ("opened","path"):return
    for o in sc.objects:
        if o.name in OPEN_SET or o.name.endswith("upper_shell_retaining_top_head"):
            if v=="opened":
                o.matrix_world=Matrix.Translation(Vector((.002,.037,.033)))@o.matrix_world
            else:o.hide_render=True
        if v=="path" and o.name==NOSE:
            # In the close mechanical cutaway only, remove the face flange ahead of actual tape.
            o.hide_render=True
    bpy.context.view_layer.update()

def picture(a):
    bpy.ops.wm.open_mainfile(filepath=str(a.src),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    if any(sc.objects.get(n) is None for n in (UPPER,LABEL_A,STRIP,NOSE)):
        raise ValueError("archived A shell, lettering, tape or nose missing")
    pose(sc,a.view)
    c=collection("Photo only • single seamless fumed tea bench",sc.collection)
    table,_=mat("Photo only dark warm mushroom clay with a long soft shoulder",.84,(.112,.077,.062))
    # One deep seamless surface: no wall/bench fold can enter a low or wide crop.
    coat_rect(c,"Photo only seamless matte tabletop oversized for all camera rays",
              -963.,963.,-927.,933.,-26.,-.11,table,r=12.8,ed=0.)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=13;sc.cycles.transmission_bounces=10
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    pos,look,scale,ratio=MODES[a.view]
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*ratio)
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.76 if a.view in ("hero","label") else -1.63
    sc.world=bpy.data.worlds.new("Photo only low neutral recording-room bounce");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.46,.416,.381,1.)
    bg.inputs["Strength"].default_value=.21
    # The wide soft key is skewed well away from the lens reflection direction.
    # A thin cooler edge separates clear shell from warm bench; low side fill
    # makes the original oxide tape visibly lighter than its shadow/felt.
    lights=[
       ("Warm off-angle lateral soft key",(-.112,-.077,.122),2.73,.103,.067,(1.,.846,.688),(-.008,.005,.008)),
       ("Thin cool rim beyond tape guides",(.099,.034,.082),1.35,.031,.081,(.758,.868,1.),(0.,.002,.009)),
       ("Quiet broad diffuse book-side fill",(.056,-.074,.127),.71,.124,.097,(.948,.929,.861),(0.,-.007,.009)),
       ("Warm edge for brown oxide tape surface",(-.018,-.102,.031),1.30 if a.view in ("path","opened") else .53,
        .097,.028,(1.,.885,.769),(0.,-.024,.008))]
    for n,p,power,w,h,col,target in lights:
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+n
        o.data.energy=power;o.data.shape="RECTANGLE";o.data.size=w;o.data.size_y=h;o.data.color=col;aim(o,target)
    bpy.ops.object.camera_add(location=pos);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=scale;cam.data.clip_start=.0005;aim(cam,look)
    sc.render.filepath=str(a.dest);bpy.ops.render.render(write_still=True)
if __name__=="__main__":
    picture(cli())
