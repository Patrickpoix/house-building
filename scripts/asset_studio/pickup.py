"""Playable-radius geometry for a manual arm, with its own gimbal and headshell."""
from math import pi,atan2,acos,cos,sin,sqrt
import numpy as np
import bpy
from mathutils import Vector
from meridian import turn
from carriage import plate,block
from saddler import edging
from worsted import plain

TOP=96.
LENGTH=230.
MOUNT=212.
HEIGHT=TOP+21.1
OFFSET=23.92*pi/180.
PIVOT=np.array([sqrt(MOUNT*MOUNT-118.*118.),118.])


def aim(radius):
    phi=atan2(PIVOT[1],PIVOT[0])-acos((radius**2+MOUNT**2-LENGTH**2)/(2.*MOUNT*radius))
    tip=radius*np.array([cos(phi),sin(phi)])
    return tip,atan2(*(tip-PIVOT)[::-1])


def pivot(name,position,rotation):
    obj=bpy.data.objects.new(name,None)
    obj.location=Vector(position)*.001
    obj.rotation_euler.z=rotation
    obj.empty_display_size=.005
    bpy.context.scene.collection.objects.link(obj)
    return obj


def attach(group,existing):
    for obj in set(bpy.context.scene.objects)-existing:
        if obj.parent is None and obj!=group:
            obj.parent=group


def mounting(mat):
    black,metallic,brass,coat,rubber=mat
    turn("Fixed collar",[(4.,63.54),(31.6,63.54),(32.,64.5),(32.,68.03),
         (31.3,68.71),(24.,68.71),(23.3,69.2),(23.3,76.),(22.9,76.7),
         (16.6,76.7),(16.6,92.4),(3.,92.4)],black,origin=(*PIVOT,0))
    for angle in np.arange(3)*2.*pi/3:
        turn("M4 head",[(1.,68.31),(3.54,68.31),(3.61,68.91),(3.27,69.46),(1.4,69.55)],
             metallic,origin=(*(PIVOT+27.*np.array([cos(angle),sin(angle)])),0.),count=52)
    turn("Lift adjustment",[(16.37,78.2),(17.82,78.2),(18.31,78.8,.4),(18.31,87.,.4),
               (17.61,87.7),(16.37,87.7)],metallic,origin=(*PIVOT,0),hollow=True,knurl=96)
    _,park=aim(193.)
    rest=PIVOT+155.*np.array([cos(park),sin(park)])
    turn("Rest",[(1.,63.8),(10.44,63.8),(10.47,66.),(9.94,66.7),
                 (5.,66.7),(5.,107.),(6.2,107.7),(6.2,111.),(2.,111.)],
         black,origin=(*rest,0.))
    for side in (-1,1):
        peg=rest+side*6.2*np.array([-sin(park),cos(park)])
        turn("Fork",[(1.,108.41),(1.59,108.41),(1.59,120.8),(1.31,121.21),(.68,121.31)],
             rubber,origin=(*peg,0.),count=36)


def suspension(mat):
    black,alloy,brass,coat,rubber=mat
    turn("Pan spindle",[(4.,-25.),(14.,-25.),(15.51,-24.4),(15.51,-17.3),(15.11,-16.8),
         (4.,-16.8)],brass)
    block("Bridge",(0.,0.,-17.17),17.,41.,5.3,black,1.44)
    for side in (-1.,1.):
        block("Fork cheek",(0.,side*18.,-14.),16.8,5.18,21.6,black,1.34)
        turn("Horizontal bearing",[(2.,8.3),(5.9,8.3),(6.34,14.4),(6.34,21.5),(5.83,22.04),
             (2.1,22.04)],alloy,axis=(0.,side,0.))
        turn("Pivot screw",[(1.3,21.67),(3.4,21.67),(3.53,22.51),(3.12,22.88),(1.25,22.88)],
             brass,axis=(0.,side,0.),count=54)
    turn("Gimbal",[(2.,-16.3),(8.4,-16.3),(10.,-14.9),(10.,13.5),
         (8.7,15.),(6.5,16.),(2.,16.)],black,axis=(1.,0.,0.))
    turn("Rear rod",[(1.,-68.),(5.,-68.),(5.8,-67.),(5.8,-12.),(1.,-12.)],alloy,axis=(1.,0.,0.))
    turn("Counterweight",[(5.6,-59.),(19.9,-59.),(21.76,-57.6),(21.76,-35.4),
         (21.22,-34.8),(5.6,-34.8)],alloy,axis=(1.,0.,0.),hollow=True)
    turn("Trim ring",[(5.63,-34.9),(21.,-34.9),(21.71,-34.,.42),(21.71,-29.,.42),
         (20.95,-28.5),(5.63,-28.5)],black,hollow=True,knurl=93,axis=(1.,0.,0.))
    turn("Arm",[(1.,9.),(5.3,9.),(5.3,16.6),(4.91,17.01),(4.08,204.),(1.,204.)],
         black,axis=(1.,0.,0.))
    turn("Joint sleeve",[(3.84,193.),(4.57,193.),(4.79,193.36),(4.79,205.4),
         (4.4,205.7),(3.84,205.7)],alloy,axis=(1.,0.,0.),hollow=True)


def trace(name,points,radius,mat,normal=(0,1,0),count=16):
    a,b,c,d=np.array(points)
    t=np.linspace(0.,1.,51)[:,None]
    spine=(1.-t)**3*a+3.*t*(1.-t)**2*b+3.*(1.-t)*t*t*c+t**3*d
    return edging(name,spine,np.array(normal),radius,mat,n=count)


def head(mat):
    black,alloy,bronze,coat,rubber=mat
    # Headshell built relative to the stylus and tangent, not to the arm axis.
    plate("Shell",[(-31.,-12.),(-22.,-12.),(-17.,-9.7),(2.,-9.7),(3.,-8.6),
          (3.,8.6),(2.,9.7),(-16.,9.7),(-29.,-4.)],2.9,(0.,0.,17.95),alloy,.39)
    block("Mounting pad",(-8.2,0.,16.7),15.4,17.1,1.4,black,.32)
    plate("Moving magnet",[(-18.,-6.1),(-15.8,-7.26),(-2.,-7.26),(2.1,-4.65),
          (2.1,4.65),(-2.,7.26),(-15.8,7.26),(-18.,6.1)],9.1,(0.,0.,7.84),black,.5)
    ceramic=plain("Tangerine insert",(.705,.129,.022),.32)
    plate("Stylus grip",[(-11.,-6.4),(-6.,-7.5),(3.,-4.01),(3.36,-3.1),
          (3.36,3.1),(3.,4.01),(-6.,7.5),(-11.,6.4)],3.93,(0.,0.,4.14),ceramic,.41)
    block("Nose",(.06,0.,7.73),6.35,7.68,3.66,ceramic,.43)
    turn("Fulcrum",[(.56,-1.41),(1.79,-1.34),(1.74,.6),(.62,.83)],
         rubber,origin=(-8.,0.,4.52),axis=(.7,0,-.714))
    start=np.array([-8.,0.,4.39])
    shaft=np.array([0.,0.,.548])-start
    turn("Cantilever",[(.15,0.),(.309,0.),(.168,np.linalg.norm(shaft)),(.089,np.linalg.norm(shaft)+.15)],
         alloy,origin=start,axis=shaft,count=48)
    turn("Diamond",[(.009,-.006),(.038,.041),(.095,.213),(.102,.53),(.068,.61)],
         plain("Smoked diamond",(.47,.35,.237),.125),count=48)
    for sign in (-1.,1.):
        turn("Head screw",[(.42,16.49),(1.16,16.49),(1.16,20.8),(2.24,20.83),
             (2.26,21.67),(1.74,21.93),(.5,21.93)],bronze,origin=(-8.2,sign*6.35,0.),count=48)
        slot=block("Screw slot",(-8.2,sign*6.35,21.886),3.15,.37,.087,black,.03)
        slot.rotation_euler.z=sign*.42-.13
    trace("Finger lift",[(-10.,8.4,19.57),(-7.,16.,20.4),(-7.,15.6,27.),(-1.,24.,28.)],
          1.326,alloy,(0.,0.,1.))
    pad=block("Lift pad",(-.86,23.87,26.47),6.,6.5,2.9,black,.89)
    pad.rotation_euler.z=-.348
    # Four independent return leads terminate inside the rear of the tube.
    for k,color in enumerate(((.76,.74,.66),(.03,.14,.38),(.47,.028,.01),(.044,.23,.095))):
        side,upper=2*(k//2)-1,k%2
        y=side*3.2
        z=10.29+upper*3.31
        turn("Terminal",[(.21,-.5),(.6,-.5),(.6,2.17),(.843,2.31),(.829,4.),(.24,4.)],
             bronze,origin=(-18.,y,z),axis=(-1.,0.,0.),count=28)
        trace("Signal lead",[(-21.8,y,z),(-28.+1.5*upper,y-.8,z-2.),
              (-30.+1.5*upper,-6.+y,z+1.+1.2*upper),
              (-26.4,-10.8+y*.54,18.95+upper*1.75)],.371,plain("Jacket",color,.49))


def arm(mat,radius=109.75):
    tip,angle=aim(radius)
    mounting(mat)
    group=pivot("Swing",(*PIVOT,HEIGHT),angle)
    before=set(bpy.context.scene.objects)
    suspension(mat)
    mount=pivot("Cartridge axis",(LENGTH,0.,TOP-HEIGHT),-OFFSET)
    attach(group,before)
    before=set(bpy.context.scene.objects)
    head(mat)
    attach(mount,before)
    bpy.context.view_layer.update()
    print("CHECK stylus",tip,"arm",angle*180./pi,flush=True)
    return tip
