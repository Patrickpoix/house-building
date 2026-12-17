"""Scribe. All dimensions millimetres. Static carriage, opposed inking reels and basket."""
from math import pi,sin,cos,atan2,asin
import bpy
import numpy as np
from mathutils import Matrix,Vector
from meridian import turn,profile
from keyfield import scale,LEGENDS,dies,type_uv
from worsted import plain


def plate(name,points,width,pose,material,edge=.185,rotation=None):
    obj=profile(name,points,width,0,material,edge)
    if rotation is not None:
        obj.rotation_euler=rotation
    obj.location=.001*Vector(pose)
    return obj


def rect(w,d):
    return [(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)]


def block(name,pose,w,d,h,material,edge=.185):
    return plate(name,rect(w,d),h,pose,material,edge)


SIDE=Matrix(((0,0,1),(1,0,0),(0,1,0))).to_euler()
FACING=(pi/2,0,0)


def carriage(out,bronze,steel,gum,slate):
    # The rail, pica strip, rollers, end plates and lever travel as a unit.
    for y in (102.,123.):
        turn("Guide rod",[(3.84,-136),(3.84,136)],steel,origin=(0,y,51.06),axis=(1,0,0))
    before=set(bpy.data.objects)
    block("Platen bed",(0,112,54.63),262,30,8.4,slate,2.55)
    turn("Feed axle",[(4.5,-144),(4.5,144)],steel,axis=(1,0,0),origin=(0,110,98))
    turn("Paper platen",[(14.9,-112),(15.88,-111.4),(16,-110.7),(16,110.7),(15.88,111.4),
                         (14.9,112)],gum,axis=(1,0,0),origin=(0,110,98),count=160)
    guide=[(-121,61),(121,61),(121,117),(116,124),(80,124),(64,116),(-64,116),(-80,124),
           (-116,124),(-121,117)]
    plate("Paper throat",guide,2,(0,128.7,0),slate,.72,FACING)
    plate("Bail carrier",rect(230,10.5),1.6,(0,96.29,119),bronze,.41,FACING)
    scale(out)
    turn("Bail rod",[(1.32,-119),(1.32,119)],steel,origin=(0,101,116),axis=(1,0,0),count=40)
    for side in (-1,1):
        p=(0,110,98)
        axis=(side,0,0)
        turn("Platen ferrule",[(14.45,111.85),(14.5,112.8),(14.15,113.2),(7.,113.2),
                               (7.,121.3)],bronze,origin=p,axis=axis)
        turn("Finger wheel",[(7.8,123.5),(9.6,124.3),(9.7,129.),(15.6,130.),(16.45,131.2,.56),
                              (16.45,144.5,.56),(16.,145.1),(14.9,145.5),(10.7,145.5),
                              (10.2,144.8),(1.,144.8)],gum,origin=p,axis=axis,knurl=72)
        turn("Boss",[(5.7,144.7),(6.05,145.3),(6.05,146.),(5.4,146.65)],bronze,origin=p,axis=axis)
        bracket=[(96.,60),(128.,60),(128.,88),(117,104),(111,106),(105,104),
                 (99,99),(95,90)]
        plate("Cheek",bracket,6.,(118.5*side-3,0,0),slate,1.55,SIDE)
        bracket=[(96.,94),(104.,92),(107.,99),(103.,108),(104.,121),
                 (100.,124),(96.,124),(96.,116),(98.,114)]
        plate("Paper bail",bracket,3.,(114.35*side-1.5,0,0),bronze,.49,SIDE)
        turn("Pivot cap",[(3.2,121.3),(3.2,122.6),(2.69,123.1)],steel,origin=(0,100,96),axis=axis)
        for d in (36,92):
            origin=(d*side,101,116)
            turn("Feed roller",[(3.9,-3.6),(4.16,-3.3),(4.16,3.3),(3.9,3.6)],gum,origin=origin,axis=axis)
            for i in (-1,1):
                turn("Roller flange",[(2.97,3.46),(2.97,4.15),(2.6,4.33)],bronze,origin=origin,
                     axis=(i,0,0),count=64)
    arm=[(102,95),(101,103),(89,113),(51,120),(34,125),(15,124),(14,120),(33,119),
         (52,114),(86,108)]
    plate("Return crank",arm,3.39,(-123.32,0.,0.),steel,.85,SIDE)
    block("Return paddle",(-133.,20.,121.),32,14.,9.,gum,3.99)
    for obj in set(bpy.data.objects)-before:
        obj.name="Car "+obj.name


def ribbon(bronze,steel,slate):
    black=plain("Soot",(.013,.011,.017),.718)
    red=plain("Ruby lake",(.298,.012,.017),.694)
    bands=((red,78.6),(black,84.95))
    for side in (-1,1):
        p=106.*side,51.,0.
        r=18.5 if side==1 else 12.8
        turn("Spool seat",[(22.6,70.),(23.,71.),(23.,74.),(22.,75.45)],slate,origin=p)
        turn("Axletree",[(2.68,74.),(2.68,95.2)],steel,origin=p)
        turn("Reel foot",[(21.3,75.3),(21.9,75.7),(21.9,78.2),(21.5,78.72)],slate,origin=p)
        turn("Hub",[(5.,78.3),(5.,92.45),(4.7,92.9)],slate,origin=p)
        turn("Locknut",[(3.44,92.7),(3.96,93.04,.15),(3.96,95.4,.15),(3.59,95.79)],
             bronze,origin=p,knurl=32)
        turn("Spool flange",[(19.35,91.45),(21.6,91.45),(22.,91.9),(22.,92.67),
                             (21.49,93.16),(19.68,93.16),(19.34,92.79)],slate,origin=p,hollow=True)
        for a in np.arange(6)*pi/3+side*.22:
            spoke=[(4.6,-1.26),(10.6,-1.),(19.77,-2.71),(19.77,2.71),(10.6,1.),(4.6,1.26)]
            plate("Spoke",spoke,1.53,(p[0],p[1],91.46),slate,.247,(0,0,a))
        # Exact tangent from the upper wrap to the printing guide.
        d=np.hypot(48.,40.4)
        a=atan2(40.4,48.)-asin(r/d)
        x,y=106+r*sin(a),51+r*cos(a)
        turn("Ribbon guide",[(1.83,23.),(1.83,77.85),(1.03,78.44),(1.03,92.12),
                            (1.55,92.26),(1.55,93.22),(1.22,93.58)],bronze,
             origin=(side*57.8,90.295,0.),count=52)
        for dye,z in bands:
            turn("Reel ink",[(4.86,z),(r,z),(r,z+6.35),(4.86,z+6.35)],dye,hollow=True,origin=p)
            xy=[(side*13.,91.4),(side*58.,91.4),(side*x,y),(side*x,y-.124),
                (side*58.,91.276),(side*13.,91.276)]
            plate("Bias ribbon",xy,6.35,(0.,0.,z),dye,.024)
        bracket=[(10.,71.),(15.,71.),(15.,92.62),(10.,92.62),(10.,91.65),
                 (13.5,91.65),(13.5,78.3),(10.,78.3)]
        plate("Vibrator",[(side*x,z) for x,z in bracket],1.36,(0.,92.98,0.),steel,.2,FACING)
        block("Ribbon tabs",(side*11.72,90.828,77.4),1.24,.584,15.,bronze,.19)
        block("Lip",(side*11.72,91.61,77.4),1.24,2.29,.98,bronze,.216)
        turn("Lift pin",[(1.68,90.55),(1.68,94.2)],steel,origin=(side*12.,0,73.),axis=(0,1,0),count=48)
    for dye,z in bands:
        block("Print strip",(0.,91.338,z),26.12,.124,6.35,dye,.023)


def basket_angles():
    space=np.linspace(-1.,1.,len(LEGENDS))
    return np.arcsin((51.1/55.)*(space+.032*(space**3-space)))


def basket(out,steel,dark,bronze):
    face=dies(out)

    def arc(name,r,R,y,width,mat):
        pts=[(r*sin(u),98-r*cos(u)) for u in np.linspace(-1.23,1.23,87)]
        pts.extend((R*sin(u),98-R*cos(u)) for u in np.linspace(1.23,-1.23,87))
        plate(name,pts,width,(0,y,0),mat,.215,FACING)

    arc("Felt bed",57.53,60.88,39.,7.,dark)
    arc("Support arch",60.72,65.4,39.8,8.6,bronze)
    arc("Fulcrum segment",52.,68.,89.7,6.,dark)
    arc("Pivot arc",54.3,55.7,84.03,1.62,bronze)
    block("Basket stand",(0.,35.5,22.),34.,9.,13.,dark,1.8)
    block("Pivot stand",(0.,86.35,22.),35.,6.,10.,dark,1.5)
    block("Ribbon carriage",(0.,93.8,66.5),32.,2.53,10.,steel,.57)
    for side in (-1,1):
        block("Lift rail",(side*13,93.75,46.),3.,2.8,23.,dark,.74)
    # Open the pitch slightly at either end. Counter-rotate each die so every
    # lower-case impression meets the same baseline, including the outermost slugs.
    angles=basket_angles()
    profile=[(34.,-2.67),(40.,-2.67),(49.,-1.16),(89.,-1.16),(89.,1.16),
             (49.,1.16),(41.,-.97),(34.64,-.97),(34.46,-.406),(34.,-.406)]
    for number,(u,k) in enumerate(zip(angles,LEGENDS)):
        x,z=55*sin(u),98.-55*cos(u)
        base=Matrix.Rotation(-u,3,"Y")
        head=Vector((x,0.,z))-base@Vector((.48,0.,0.))
        plate("Typebar %02d"%number,profile,.96,head,steel,.092,
              (base@SIDE.to_matrix()).to_euler())
        normal=Vector((-sin(u),0.,cos(u)))
        pose=Vector((x,34.,z))-.55*normal
        die=base@Matrix.Rotation(u,3,"Z")
        pose+=die@Vector((0.,-1.55,0.))
        obj=plate("Slug %02d"%number,rect(1.90,6.48),5.35,pose,face,.089,die.to_euler())
        type_uv(obj,k)
