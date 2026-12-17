"""Sotto I03. A half-open pendulum metronome, set by the upper lip of its rider."""
from pathlib import Path
import sys
import numpy as np
import bpy

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from meridian import turn,metal
from carriage import plate,block,FACING
from worsted import plain
from scribe import roundrect
from lute_wood import tonewood,SPAN,WIDTH
from camera_finish import plane
from dovetail import veneer
from tempo import ticks,score,rosette,PIVOT,SHAFT,ALLOY,STEEL,SETTING

ASSET="Sotto-I03"
ROOT=PROJECT/"assets"/"Studio"/ASSET
F=(0.,-1.,0.)
X=(1.,0.,0.)


def movement(out,mat):
    brass,nickel,gun,black,blue,red=mat
    z=PIVOT
    y=SHAFT
    fixed=[]
    slide=[]
    def fixed_pin(name,section,material,level=0.,rho=ALLOY):
        pin=turn(name,section,material,axis=F,origin=(0.,y,z+level))
        fixed.append((pin,rho))
    fixed.append((block("Blade",(0.,y,z-22.),2.74,.51,192.,nickel,.079),STEEL))
    fixed_pin("Bob",[(10.32,-6.78),(11.37,-6.59),(12.12,-5.88),
             (12.41,-5.36),(12.41,4.47),(12.22,4.94),(11.48,5.81),
             (10.42,6.48),(9.9,6.68),(9.31,6.72),(9.17,6.24),(1.,6.24)],brass,-33.)
    fixed_pin("Dial insert",[(8.91,6.13),(8.91,6.32),(8.64,6.51),(1.,6.51)],rosette(out),-33.,STEEL)
    plane(fixed[-1][0],20.)
    fixed_pin("Bob stud",[(3.12,6.38),(3.12,6.56),(2.97,6.83),(2.41,7.09),(.62,7.28)],brass,-33.)
    fixed_pin("Staff",[(1.334,-11.579),(1.61,-11.25),(1.61,1.03),(1.47,1.58)],nickel,0.,STEEL)
    fixed_pin("Boss",[(4.77,-.62),(5.11,.29),(4.81,1.18),
                      (4.2,1.67),(3.77,1.71),(3.53,1.48),(1.44,1.48)],brass)
    fixed_pin("Agate",[(2.34,1.43),(2.34,1.68),(1.87,2.03),(.34,2.42)],red,0.,.00263)
    # Hollow bridge: the middle 2.9 x 0.70 slot receives the blade.
    for k,s in enumerate((-1.,1.)):
        cheek=plate("Slider cheek %d"%k,roundrect(16.,11.6,1.24),2.87,
                    (0.,y-.35 if s<0. else y+3.23,z),brass,.197,FACING)
        slide.append((cheek,ALLOY))
        wall=block("Slider key %d"%k,(4.67*s,y,z-5.6),6.44,.763,11.2,brass,.107)
        slide.append((wall,ALLOY))
    cap=plate("Rider enamel",roundrect(12.,7.31,1.01),.371,
              (0.,y-3.148,z-.62),blue,.137,FACING)
    slide.append((cap,.00248))
    spring=block("Rider spring",(0.,y+.309,z-4.28),1.714,.161,8.56,nickel,.034)
    slide.append((spring,STEEL))
    for k in (-1,1):
        pin=turn("Button "+str(k),[(.84,0.),(.84,.244),(.673,.365),(.34,.417)],
                 brass,origin=(4.03*k,y-3.447,z-.49),axis=F,count=48)
        slide.append((pin,ALLOY))
    slide.append((block("Rider pointer",(0.,y-3.158,z+5.43),15.26,.44,.37,red,.068),.00267))
    bpy.context.view_layer.update()
    values=ticks(fixed,slide)
    if values[40]>163.8 or values[208]<18.:
        raise ValueError("Outside the working length")
    for obj,_ in slide:
        obj.location.z+=.001*values[SETTING]
    return {bpm:d+5.8 for bpm,d in values.items()}



def register(out,marks,mat):
    brass,nickel,gun,black,blue,red=mat
    center=.5*(marks[40]+marks[208])
    z=center+PIVOT
    height=marks[40]-marks[208]+26.4
    graphic=score(out,{b:v-center for b,v in marks.items()},height)
    plate("Scale escutcheon",roundrect(37.9,height+3.1,2.41),1.13,
                   (0.,-25.94,z),brass,.262,FACING)
    plate("Enamel shadow",roundrect(35.71,height+1.08,1.82),.41,
          (0.,-26.97,z),black,.146,FACING)
    sheet=plate("Scale",roundrect(34.32,height,1.43),.291,
                (0.,-27.33,z),graphic,.066,FACING)
    plane(sheet,height)
    for sign in (-1.,1.):
        for s in (-1.,1.):
            turn("Scale tack",[(.63,0.),(.63,.23),(.51,.31),(.28,.38)],
                 brass,origin=(14.8*sign,-27.492,z+(height/2.-2.23)*s),axis=F,count=32)
    print("DIAL",round(z,4),round(height,4),flush=True)


def cabinet(out,mat):
    brass,nickel,gun,black,blue,red=mat
    wood,dark=tonewood(out)
    def plinth(name,w,d,z,h,m,b):
        body=plate(name,roundrect(w,d,8.7),h,(0.,-1.2,z),m,b)
        if m in (wood,dark):
            veneer(body,w,d,8.7)
    for x in (-43.,43.):
        for y in (-35.,32.):
            turn("Felt pad",[(7.29,0.),(7.81,.44),(7.81,3.4),(7.23,4.1)],black,origin=(x,y,0))
            turn("Shoe",[(8.,2.97),(8.41,3.47),(8.41,5.22),(8.,5.76)],brass,origin=(x,y,0))
    plinth("Foot",115.,97.,5.57,5.41,dark,.871)
    plinth("Band",111.,93.,10.84,1.61,brass,.49)
    plinth("Deck",109.,92.,12.3,4.93,wood,.92)
    # A recessed soundboard and gently tapering piano sides. All dressed
    # faces run with the timber, including the narrow reveal at the front.
    board=[(-48.,17.),(48.,17.),(20.,247.),(-20.,247.)]
    plate("Soundboard",board,53.,(0.,27.,0.),blue,1.32,FACING)
    for s in (-1,1):
        cut=[(s*x,z) for x,z in ((43.3,17.),(52.,17.),(25.1,247.),(17.84,247.))]
        side=plate("Stile",cut,57.1,(0.,29.1,0.),wood,.812,FACING)
        me=side.data
        uv=[]
        for face in me.polygons:
            for idx in face.vertices:
                x,h,d=1000.*np.asarray(me.vertices[idx].co)
                depth=d+.41*s*x if abs(face.normal.z)<.55 else s*x
                uv.append((h/SPAN,depth/WIDTH))
        me.uv_layers.active.data.foreach_set("uv",np.asarray(uv,np.float32).ravel())
        plate("Fillet",[(s*x,z) for x,z in ((46.,19.),(46.68,19.),
                     (20.21,245.),(19.53,245.))],.47,(0.,-27.83,0.),brass,.15,FACING)
    cap=plate("Cornice",roundrect(51.46,58.9,4.18),4.4,(0.,.32,246.7),dark,.76)
    veneer(cap,51.46,58.9,4.18)

    # Recessed spindle bearing modelled as a stepped annulus.
    turn("Endstone",[(1.774,0.),(1.774,.608),(1.632,.726)],nickel,axis=F,
         origin=(0.,-25.719,PIVOT))
    turn("Ferrule",[(1.78,0.),(10.89,0.),(11.38,.36),(11.38,.95),
                    (10.47,1.81),(7.41,1.81),(6.34,3.2),(5.82,6.94),
                    (5.,7.72),(1.78,7.72)],gun,axis=F,
         origin=(0.,-25.8,PIVOT),hollow=True)
    turn("Front bush",[(1.72,0.),(4.88,0.),(4.88,.59),(4.53,.878),(1.72,.878)],
         brass,axis=F,origin=(0.,-33.44,PIVOT),hollow=True)
    turn("Bezel bead",[(8.47,0.),(8.77,0.),(8.77,.187),(8.47,.187)],
         brass,axis=F,origin=(0.,-27.53,PIVOT),hollow=True)
    # A transverse winding arbor and key with two pierced finger grips.
    turn("Drum",[(7.,41.),(7.,47.87),(6.74,48.31),(5.34,48.31),
                 (4.56,48.98),(4.56,52.14),(4.1,52.81)],gun,
         axis=X,origin=(0.,-7.,76.))
    turn("Key winding stem",[(3.12,52.31),(3.37,53.),(3.37,61.1),
         (4.3,61.1),(4.3,64.),(3.98,64.48)],brass,axis=X,origin=(0.,-7.,76.))
    for s in (-1.,1.):
        turn("Pierced wing",[(4.,-1.45),(6.1,-1.45),(6.58,-1.27),
             (6.81,-.88),(6.81,.83),(6.57,1.18),(6.2,1.42),(4.,1.42),
             (3.69,.97),(3.69,-1.05)],brass,axis=X,
             origin=(63.,-7.+s*6.47,76.+s*6.83),hollow=True)
    turn("Arbor cap",[(2.7,64.41),(2.4,64.82),(2.,65.13),(.71,65.16)],nickel,
         axis=X,origin=(0.,-7.,76.))


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    mats=(metal("Satin brass",(.756,.446,.193),.323),
          metal("Nickel",(.589,.622,.663),.274),metal("Blued steel",(.103,.129,.141),.338),
          plain("Felt",(.016,.018,.021),.741),plain("Peacock",(.018,.062,.071),.336),
          plain("Carnelian",(.421,.033,.018),.218))
    cabinet(out,mats)
    register(out,movement(out,mats),mats)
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
