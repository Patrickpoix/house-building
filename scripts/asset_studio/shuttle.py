"""Filare: bed, feed plate, foot, crank wheel and guides in mm."""
from math import pi,cos,sin
import numpy as np
from meridian import turn
from carriage import block,plate,FACING,SIDE
from dovetail import veneer
from scribe import roundrect,finish
from lune import surface
from lute_wood import tonewood


def eyeplate(name,scale,centre,alloy):
    # Four ruled walls form a real aperture through a rounded tablet.
    w,h,r,rx,ry,depth=scale
    theta=np.arange(128)*2.*pi/128.
    rays=np.column_stack((np.cos(theta),np.sin(theta)))
    near,far=np.zeros(len(rays)),np.full(len(rays),w+h)
    for _ in range(28):
        d=(near+far)*.5
        corner=np.maximum(d[:,None]*np.abs(rays)-[w*.5-r,h*.5-r],0.)
        inside=np.linalg.norm(corner,axis=1)<r
        near=np.where(inside,d,near)
        far=np.where(inside,far,d)
    points=rays*near[:,None]
    hole=rays/np.linalg.norm(rays/[rx,ry],axis=1)[:,None]
    # Put a narrow bevel around the bore and a rolled outer break. Keeping
    # a supporting ring on either side also preserves a welded glTF silhouette.
    b=.143
    path=[(hole+b*rays,0.),(hole+1.18*b*rays,0.),
          (points-1.18*b*rays,0.),(points-b*rays,0.),
          (points-.27*b*rays,.27*b),(points,b),(points,depth-b),
          (points-.27*b*rays,depth-.27*b),(points-b*rays,depth),
          (points-1.18*b*rays,depth),(hole+1.18*b*rays,depth),(hole+b*rays,depth),
          (hole+.27*b*rays,depth-.27*b),(hole,depth-b),(hole,b),(hole+.27*b*rays,.27*b)]
    xy=np.vstack([p for p,z in path])
    n=len(points)
    z=np.repeat([z for p,z in path],n)
    vertices=np.column_stack((xy,z))
    i=np.arange(len(path)*n).reshape(len(path),n)
    j=np.roll(i,-1,axis=1)
    faces=np.stack((i,j,np.roll(j,-1,axis=0),np.roll(i,-1,axis=0)),axis=2).reshape(-1,4)
    uv=xy[faces].reshape(-1,2)
    ob=surface(name,((vertices+centre)*.001).tolist(),faces.tolist(),uv,alloy)
    return ob


def bead(name,w,h,radius,wire,z,alloy):
    # Flush decorative wire on the enamelled bed, with a closed return.
    axis=np.array(roundrect(w,h,radius))
    tangent=np.roll(axis,-1,axis=0)-np.roll(axis,1,axis=0)
    outer=tangent[:,::-1]*np.array([1.,-1.])
    outer/=np.linalg.norm(outer,axis=1,keepdims=True)
    theta=np.arange(12)[None,:]*pi/6.
    xy=axis[:,None,:]+wire*outer[:,None,:]*np.cos(theta)[...,None]
    high=np.broadcast_to(z+wire*np.sin(theta),xy.shape[:2])
    xyz=np.dstack((xy,high)).reshape(-1,3)
    i=np.arange(len(xyz)).reshape(-1,12)
    j=np.roll(i,-1,axis=0)
    faces=np.stack((i,j,np.roll(j,-1,axis=1),np.roll(i,-1,axis=1)),axis=2).reshape(-1,4)
    surface(name,(xyz*.001).tolist(),faces.tolist(),xyz[faces,:2].reshape(-1,2),alloy)


def bed(out,ink,brass,steel,rubber):
    wood,dark=tonewood(out)
    for x in (-166.,166.):
        for y in (-72.,72.):
            turn("Pad",[(10.,0.),(10.93,.78),(11.16,4.5)],rubber,origin=(x,y,0.))
    for name,w,d,r,z,h,mat,b in (
        ("Plinth",398.,201.,21.,4.18,6.9,dark,2.6),
        ("Foot line",393.,196.,20.,10.38,2.4,brass,.81),
        ("Walnut",389.,192.,18.,12.44,20.37,wood,3.61),
        ("Break",394.,197.,22.,32.21,2.4,dark,.88),
        ("Gallery",403.,206.,23.,34.39,7.45,wood,2.55),
        ("Deck trim",352.,158.,19.,41.29,2.74,brass,.91),
        ("Bed",350.,156.,18.,43.45,2.38,ink,.94),
        ("Column pad",104.,92.,42.,45.54,3.53,ink,1.6)):
        obj=plate(name,roundrect(w,d,r),h,(98. if name=="Column pad" else 0.,0.,z),mat,b)
        if mat==wood or mat==dark:
            veneer(obj,w,d,r)
        if mat==ink:
            finish(obj)
    bead("Edge wire",344.,149.,16.,.323,45.794,brass)
    bead("Fine rule",340.,145.,14.,.148,45.796,brass)
    plate("Bobbin cover",roundrect(38.,98.,3.1),1.22,(-153.,-5.,45.72),steel,.4)
    plate("Pull",roundrect(16.,4.,1.75),.64,(-154.,-43.,46.71),rubber,.24)
    turn("Hook recess",[(1.74,45.72),(1.74,45.91)],rubber,origin=(-120.,-5.,0.))
    eyeplate("Needle plate",(6.,12.,.68,1.44,1.44,1.25),(-120.,-5.,45.71),steel)
    for side in (-1.,1.):
        block("Feed channel",(-120.+side*5.13,-5.,45.69),4.47,12.1,.61,rubber,.172)
        for j in range(9):
            block("Tooth",(-120.+side*5.13,-10.3+1.33*j,46.17),3.33,.751,.872,steel,.16)
        block("Lands",(-120.+side*10.27,-5.,45.69),6.,12.11,1.27,steel,.084)
        block("Slide",(-120.,-5.+side*16.49,45.72),26.51,21.1,1.24,steel,.118)
        turn("Retainer",[(2.49,46.8),(2.32,47.12),(1.51,47.29)],brass,origin=(-120.,-5.+side*21.5,0.))
    return wood,dark


def flywheel(enamel,steel,brass,grip):
    def rim(name,prof,mat,centre=(0.,0.,183.),**kw):
        ob=turn(name,prof,mat,axis=(1.,0.,0.),origin=centre,count=192,**kw)
        if mat==enamel:
            finish(ob)
        return ob
    rim("Bearing",[(20.4,129.),(20.8,140.),(20.,141.),(16.,142.6),(14.5,145.)],steel)
    rim("Axle",[(8.,144.),(8.,158.)],brass)
    rim("Boss",[(12.,151.),(14.7,154.),(15.87,161.),(15.22,168.),
                (13.,170.1),(10.41,170.2)],enamel)
    rim("Knob",[(8.,169.85),(9.13,171.,.466),(9.13,175.,.466),(8.64,175.33),
                (7.43,175.7)],brass,knurl=32)
    rim("Arbor screw",[(3.64,175.62),(3.87,176.),(3.25,176.34)],steel)
    rim("Balance rim",[(59.4,154.),(61.1,152.1),(66.4,152.1),(68.,153.72),
                       (68.,157.3),(66.54,158.02),(65.3,158.91),(65.1,160.),
                       (65.3,161.09),(66.54,162.15),(68.,162.72),
                       (68.,166.55),(66.4,167.9),(61.1,167.9),(59.4,166.)],steel,hollow=True)
    rim("Inner race",[(56.,157.),(57.48,155.63),(60.4,155.63),(60.4,164.33),
                      (57.48,164.33),(56.,163.)],enamel,hollow=True)
    for k in range(6):
        a=2.*pi*k/6.+.206
        t=np.linspace(0.,1.,40)
        radius=13.8+43.41*t
        angle=a+.138*np.sin(pi*t)
        x,y=radius*np.cos(angle),radius*np.sin(angle)
        w=2.33+2.9*(1.-t)**4+2.17*t**4
        dx,dy=w*np.sin(angle),-w*np.cos(angle)
        pts=np.vstack([np.column_stack((x+dx,y+dy)),np.column_stack((x-dx,y-dy))[::-1]])
        spoke=plate("Swept spoke",pts,6.4,(156.8,0.,183.),enamel,.83,SIDE)
        finish(spoke)
    a=pi+.206
    center=(0.,63.5*cos(a),183.+63.5*sin(a))
    rim("Crank pin",[(3.67,166.5),(3.67,219.45)],brass,centre=center)
    rim("Crank washer",[(5.51,167.8),(5.1,170.93),(4.61,171.4)],steel,centre=center)
    handle=rim("Rosewood grip",[(5.,171.9),(6.51,173.),(7.,175.),(6.2,179.),
                                 (6.74,183.),(8.24,197.),(9.14,206.),(9.,211.),
                                 (8.2,214.),(6.8,216.),(4.83,217.)],grip,centre=center)
    # Map the grain along the axis, not one tile per profile row.
    uv=handle.data.uv_layers.active.data
    coords=np.empty((len(uv),2),np.float32)
    uv.foreach_get("uv",coords.ravel())
    coords[:,1]*=.031
    uv.foreach_set("uv",coords[:,::-1].ravel())
    rim("End button",[(4.1,217.35),(4.58,218.1),(4.,219.6),(1.8,220.34)],brass,centre=center)
