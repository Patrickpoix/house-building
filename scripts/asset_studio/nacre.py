"""Nacre C01. Product study of a waist-level twin-lens camera. Millimetres to metres."""
from pathlib import Path
from math import sin,cos,sqrt,pi
from mathutils import Matrix,Vector
import sys
import bpy
import numpy as np

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from meridian import metal,profile,turn
from orin import block
from worsted import plain
from camera_finish import engrave,plane,pebble

ASSET="Nacre-C01"
ROOT=PROJECT/"assets"/"Studio"/ASSET
FRONT=(0.,-1.,0.)
RIGHT=(1.,0.,0.)


def panel(name,w,h,r,depth,at,face,m,bevel=.12,uv=False):
    outline=[]
    for j,(i,k) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for a in np.linspace(0.,pi*.5,12)+j*pi*.5:
            outline.append((i*(w/2-r)+r*cos(a),k*(h/2-r)+r*sin(a)))
    obj=profile(name,outline,depth,0.,m,bevel)
    obj.location=Vector(at)*.001
    if face==FRONT:
        obj.rotation_euler.x=pi*.5
    elif face==RIGHT:
        obj.rotation_euler=Matrix(((0,0,1),(1,0,0),(0,1,0))).to_euler()
    elif face==(-1,0,0):
        obj.rotation_euler=Matrix(((0,0,-1),(-1,0,0),(0,1,0))).to_euler()
    elif face==(0,1,0):
        obj.rotation_euler.x=-pi*.5
    if uv:
        plane(obj,118.)
    return obj


def stud(at,face,m):
    turn("Latch screw",[(1.42,-.19),(1.62,.03),(1.62,.68),(1.48,.8),(.98,.82),
         (.93,.8),(.89,.62),(.71,.57)],m["silver"],origin=at,axis=face,count=48)
    turn("Socket",[(.77,.52),(.83,.55),(.83,.585)],m["iron"],origin=at,axis=face,count=6)


def chassis(m):
    body=m["iron"];skin=m["skin"];trim=m["silver"];black=m["black"]
    up=(0,0,1)
    panel("Chassis",88.,73.,9.,120.,(0,0,4.),up,body,1.6)
    for a,b in ((1.8,5.8),(122.,129.)):
        panel("Bright edge",89.,74.,9.5,b-a,(0,0,a),up,trim,.76)
    for x in (-31.,31.):
        for y in (-25.,25.):
            turn("Foot",[(4.,0),(4.55,.21),(4.63,1.94)],black,origin=(x,y,0),count=48)
    for side in (-1,1):
        axis=(side,0,0)
        panel("Side leather",53.,111.4,4.6,.96,(43.9*side,0,64.),axis,skin,.25,True)
        turn("Strap anchor",[(6.1,-.3),(6.8,0),(6.8,1.4),(6.45,1.7),(4.4,1.9),
             (3.7,2.3),(3.7,5.),(4.8,5.3),(5.,5.6),(5.,6.55),(4.7,6.86)],
             trim,origin=(44.7*side,-14,110.),axis=axis)
        stud((51.53*side,-14,110.),axis,m)
    panel("Film door",72.,113.,5.4,2.38,(0,36.2,64.),(0,1,0),black,.36)
    panel("Rear leather",67.,108.,4.8,.89,(0,38.48,64.),(0,1,0),skin,.22,True)
    for i in range(6):
        turn("Piano hinge",[(1.62,0),(1.86,.2),(1.86,16.9),(1.62,17.12)],
             trim,origin=(-36.2,37.05,12.+17.28*i),count=48)
    turn("Hinge spindle",[(.73,0),(.83,104.)],body,origin=(-36.2,37.05,11.8),count=32)
    panel("Back latch",7.,18.,2.,2.42,(34.,38.08,64.),(0,1,0),trim,.3)
    stud((34.,40.5,64.),(0,1,0),m)
    panel("Bellows seal",69.,114.,9.,4.86,(0,-36.23,64.),FRONT,black,.56)
    panel("Focusing carrier",72.,115.,10.,5.51,(0,-40.9,64.),FRONT,trim,.86)
    panel("Lens board",68.,111.,8.,1.31,(0,-46.33,64.),FRONT,body,.27)
    for x in (-28.,28.):
        for z in (15.,113.):
            stud((x,-47.64,z),FRONT,m)


def barrel(z,exposure,m):
    # Front surface at -Y. The aperture on the lower barrel is fixed at f/8.
    base=(0,-47.58,z)
    def lathe(name,section,finish,hollow=True,knurl=0):
        return turn(name,section,m[finish],origin=base,axis=FRONT,hollow=hollow,knurl=knurl)
    lathe("Flange",[(25.4,-.1),(26.43,.21),(26.54,.58),(26.54,2.52),(26.19,2.87),
                      (23.39,3.02),(22.68,2.75),(22.68,0.)],"silver")
    lathe("Chamber",[(23.82,.0),(24.13,.3),(24.13,7.9),(23.76,8.61),
           (21.96,8.81),(21.96,19.34),(21.76,19.78),(15.5,19.78),(13.24,19.11),
           (13.19,4.34),(12.98,4.),(12.63,3.8)],"black",False)
    lathe("Scalloped collar",[(23.66,3.22),(24.82,3.22),(25.19,3.57,.41),(25.19,7.5,.41),
         (24.82,7.85),(23.66,7.85)],"iron",knurl=98)
    lathe("Chrome piping",[(21.59,8.58),(22.62,8.58),(22.86,8.76),(22.86,9.82),
         (22.64,10.08),(21.59,10.08)],"silver")
    lathe("Metering ring",[(21.76,12.),(22.49,12.),(22.81,12.33,.33),(22.81,16.48,.33),
         (22.49,16.81),(21.76,16.81)],"iron",knurl=116)
    lathe("Filter seat",[(20.45,17.88),(22.33,17.88),(22.58,18.07),(22.58,22.65),
         (22.31,22.95),(21.02,22.95),(20.69,22.73),(20.69,20.44),(20.45,20.27)],"silver")
    face=lathe("Focal data" if exposure else "Finder bezel",[(14.66,19.6),(20.55,19.6),
           (20.79,19.89),(20.79,21.33),(20.49,21.56),(15.15,21.56),(14.66,21.24)],
           "iris" if exposure else "iron")
    if exposure:
        plane(face)
        panel("F-stop index",.47,1.39,.16,.08,(0,-70.486,z-21.63),FRONT,m["paint"],.023)
    else:
        lathe("Finder halo",[(17.93,21.44),(18.3,21.44),(18.3,21.62),(17.93,21.62)],"brass")
    lathe("Retainer",[(13.17,14.84),(14.81,14.84),(14.81,20.23),(14.54,20.48),
          (14.02,20.48),(12.82,19.22),(12.82,18.08),(13.17,17.93)],"black")
    for j in range(4):
        h=7.51+1.36*j
        lathe("Baffle",[(11.4,h),(13.41,h),(13.41,h+1.04),(11.4,h+.16)],"iron")
    if exposure:
        for i in range(8):
            a=i*pi/4
            xy=[]
            for r,d in ((5./cos(pi/8-.001),.0),(14.,.273)):
                xy.extend([(r*cos(a+d+t),r*sin(a+d+t)) for t in (-pi/8+.001,pi/8-.001)])
            blade=profile("Iris leaf",xy[:2]+xy[2:][::-1],.24,0.,m["blade"+str(i%2)],.029)
            blade.location=Vector((0,-53.14,z))*.001
            blade.rotation_euler.x=pi/2
    r=np.linspace(.096,13.21,48)
    section=[(t,14.45+sqrt(64.**2-t*t)-64.) for t in r]
    section+=[(t,20.23+sqrt(39.**2-t*t)-39.) for t in r[::-1]]
    lathe("Front meniscus",section,"glass",False)


def controls(m):
    # Bright outer rim is stationary; the distance plate is indexed to 2 m.
    x=(44.67,0,64.)
    turn("Distance index",[(19.72,-.13),(20.2,.07),(20.2,2.48),(19.9,2.8),(17.91,2.8),
         (17.91,12.46),(17.67,12.76),(16.45,12.76),(16.26,12.53),(16.26,2.6),(15.86,2.41)],
         m["silver"],origin=x,axis=RIGHT)
    turn("Focus grip",[(17.85,3.1),(19.7,3.1),(20.1,3.53,.49),(20.1,10.42,.49),
         (19.7,10.85),(17.85,10.85)],m["iron"],knurl=96,origin=x,axis=RIGHT,hollow=True)
    data=turn("Distance scale",[(16.03,2.36),(16.04,12.09),(15.81,12.29),(15.57,12.31)],
              m["focus"],origin=x,axis=RIGHT)
    data.rotation_euler=Matrix(((0,0,1),(1,0,0),(0,1,0))).to_euler()
    plane(data)
    panel("Distance datum",.56,1.13,.22,.14,(57.38,0.,81.08),RIGHT,m["paint"],.03)
    turn("Focus hub",[(4.6,12.17),(5.28,12.54),(5.28,13.05),(4.97,13.32),(3.8,13.45)],
         m["silver"],origin=x,axis=RIGHT)
    stud((58.11,0.,64.),RIGHT,m)
    left=(-1,0,0)
    turn("Film advance",[(14.64,-.09),(15.1,.13),(15.1,3.),(14.8,3.41),(12.52,3.47),
         (12.48,6.),(11.88,6.42),(6.22,6.55)],m["silver"],origin=(-44.72,0,64.),axis=left)
    panel("Crank lever",8.6,41.,4.15,2.88,(-51.15,0,48.7),left,m["iron"],.59)
    stud((-54.,0,64.),left,m)
    turn("Crank stem",[(3.5,-.2),(3.7,0.),(3.7,2.32),(2.34,2.61),(2.34,14.4),(2.,14.72)],
         m["silver"],origin=(-54.,0,32.7),axis=left)
    turn("Crank grip",[(4.1,3.),(4.34,3.29,.19),(4.34,13.56,.19),(4.,13.88),
         (2.29,13.88),(2.29,3.)],m["black"],origin=(-54.,0,32.7),axis=left,hollow=True,knurl=49)
    speed=(-23.,-47.61,64.)
    turn("Shutter bezel",[(9.62,-.12),(10.06,.07),(10.15,1.57),(9.96,1.78),
         (9.02,1.78),(8.69,2.06),(8.69,3.39),(8.53,3.48)],
         m["silver"],origin=speed,axis=FRONT)
    turn("Shutter grip",[(8.45,2.23),(9.19,2.23),(9.46,2.49,.27),(9.46,5.32,.27),
         (9.19,5.58),(8.45,5.58)],m["iron"],origin=speed,axis=FRONT,hollow=True,knurl=59)
    dial=turn("Shutter speeds",[(8.63,3.34),(8.72,3.56),(8.72,5.34),(8.48,5.49),(8.31,5.54)],
              m["iris"],origin=speed,axis=FRONT)
    plane(dial)
    stud((-23.,-53.1,64.),FRONT,m)
    panel("Timing index",.52,.69,.19,.14,(-23.,-49.34,73.57),FRONT,m["paint"],.021)
    turn("Cable release socket",[(5.,0),(5.28,.29),(5.28,2.88),(4.91,3.19),(2.7,3.19),
         (2.7,5.66),(3.87,6.2),(3.91,7.91),(3.66,8.21),(1.48,8.22),(1.32,8.),(1.32,3.1)],
         m["silver"],origin=(26.82,-47.58,64.),axis=FRONT)
    turn("Thread shadow",[(1.38,3.),(1.38,4.)],m["black"],origin=(26.82,-47.58,64.),axis=FRONT)


def finder(m):
    # Open hood and a neutral matte screen, not a simulated mirror image.
    iron=m["iron"];black=m["black"];trim=m["silver"]
    panel("Finder base",71.,69.,3.4,2.86,(0,0,128.82),(0,0,1),iron,.51)
    panel("Ground screen",56.,56.,1.,.86,(0,0,131.63),(0,0,1),m["matte"],.17)
    for side in (-1,1):
        block("Screen rule X",0,side*9.33,132.466,55.6,.159,.079,iron,.014)
        block("Screen rule Y",side*9.33,0,132.467,.159,55.6,.083,iron,.016)
        block("Screen retaining strip",side*29.95,0,131.58,4.,63.2,1.27,black,.21)
        block("Screen retaining strip",0,side*29.95,131.58,56.,4.,1.27,black,.21)
        panel("Side baffle",63.22,38.,2.25,1.19,(31.86*side,0.,150.4),(side,0,0),iron,.31)
        panel("Return lip",62.,1.77,.56,1.53,(32.92*side,0.,168.25),(side,0,0),black,.32)
        for z in (134.35,166.4):
            stud((33.05*side,-26.,z),(side,0,0),m)
        panel("Folding hood",66.2,40.,2.6,1.54,(0,31.54*side,151.51),(0,side,0),black,.3)
        turn("Hood hinge",[(1.31,0.),(1.49,.18),(1.49,65.92),(1.31,66.1)],
             trim,origin=(-33.05,33.26*side,132.89),axis=RIGHT,count=48)
    panel("Hood leather",59.,30.,1.98,.85,(0,-32.98,151.88),FRONT,m["skin"],.22,True)
    for j,r in enumerate((9.,6.2,3.4)):
        # Concentric inlays, original fan motif without a wordmark.
        alpha=np.linspace(-1.22,1.22,49)
        path=[(rad*sin(a),rad*cos(a)) for rad,q in ((r,alpha),(r-1.05,alpha[::-1])) for a in q]
        mark=profile("Fan inlay",path,.56,0.,trim if j!=2 else m["brass"],.094)
        mark.rotation_euler.x=pi/2
        mark.location=Vector((0,-33.73,146.44))*.001
    panel("Fan plinth",19.,.81,.35,.54,(0,-33.73,146.47),FRONT,trim,.081)
    panel("Finder catch",17.,4.,1.03,1.94,(0,33.,168.47),(0,1,0),trim,.34)
    for x in (-5.,0.,5.):
        panel("Catch rib",.61,2.69,.25,.39,(x,34.87,168.47),(0,1,0),iron,.11)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    m={
        "skin":pebble(out),"focus":engrave(out,"Focus"),"iris":engrave(out,"Iris"),
        "silver":metal("Nickel / fine satin",(.671,.667,.61),.244),
        "brass":metal("Brass",(.741,.465,.198),.249),
        "iron":metal("Black oxide",(.054,.057,.061),.351),
        "blade0":metal("Blued leaf",(.12,.142,.151),.413),
        "blade1":metal("Blued leaf / reverse",(.082,.096,.105),.374),
        "black":plain("Light trap",(.0072,.0075,.0078),.533),
        "paint":plain("Vermilion",(.866,.117,.024),.423),
        "matte":plain("Frosted finder",(.572,.611,.527),.752),
        "glass":plain("Optical crown",(.887,.954,.987),.016)
    }
    inputs=m["glass"].node_tree.nodes["Principled BSDF"].inputs
    inputs["Transmission Weight"].default_value=1.
    inputs["IOR"].default_value=1.518
    chassis(m)
    controls(m)
    finder(m)
    barrel(93.,False,m)
    barrel(35.,True,m)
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
