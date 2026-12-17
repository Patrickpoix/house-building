"""Involute gears and a 64-position, 18-lane original pin layout."""
from math import pi,sin,cos,tan,acos
import numpy as np
from mathutils import Matrix,Vector
from lune import surface
from meridian import profile,turn

AXIS=(1.,0.,0.)
SIDE=Matrix(((0.,0.,1.),(1.,0.,0.),(0.,1.,0.)))
Z=32.5
DRUM=9.
CRANK=-15.08
MODULE=.8
LANES=tuple(3.*(i-8.5) for i in range(18))
PITCHES=(0,2,4,5,7,9,11,12,14,16,17,19,21,23,24,26,28,29)
# Index into the comb, not MIDI output. Empty steps leave time for a tine to return.
PHRASE=(
    (0,7),(),(9,),(11,),(4,12),(),(11,),(),
    (2,8),(9,),(10,),(),(5,12),(13,),(15,),(),
    (6,14),(),(12,),(9,),(3,10),(),(8,),(),
    (1,11),(12,),(13,),(),(4,16),(),(),(),
    (5,17),(),(16,),(15,),(2,12),(),(14,),(13,),
    (3,10),(),(9,),(7,),(0,11),(),(9,),(),
    (1,8),(10,),(12,),(),(6,15),(14,),(13,),(),
    (4,11),(),(8,),(6,),(0,7),(),(),()
)


def blank(count,angle):
    r=MODULE*count*.5
    alpha=pi/9.
    base=r*cos(alpha)
    tip=r+MODULE
    root=r-1.25*MODULE
    def width(radius):
        b=acos(min(1.,base/radius))
        return pi/(2.*count)+tan(alpha)-alpha-tan(b)+b
    xy=[]
    def point(a,d):
        xy.append((d*cos(a),d*sin(a)))
    step=2.*pi/count
    for j in range(count):
        a=step*j+angle
        inner=max(root+.084,base)
        arc=np.linspace(inner,tip,9)
        point(a-step*.5,root)
        point(a-width(inner)-.078/r,root)
        for d in arc:
            point(a-width(d),d)
        point(a,tip)
        for d in reversed(arc):
            point(a+width(d),d)
        point(a+width(inner)+.078/r,root)
    return np.asarray(xy)


def wheel(name,count,angle,y,hole,mat):
    rim=blank(count,angle)
    n=len(rim)
    axis=rim/np.linalg.norm(rim,axis=1)[:,None]
    rings=[]
    # Profile edges turn into a small bevel on each face; the bore is open.
    for pts,x in ((axis*(hole+.06),40.),(axis*(hole+.145),40.),(rim-.144*axis,40.),
                  (rim-.056*axis,40.),(rim,40.06),(rim,40.15),
                  (rim,42.7),(rim,42.79),(rim-.056*axis,42.85),(rim-.144*axis,42.85),
                  (axis*(hole+.145),42.85),(axis*(hole+.06),42.85),
                  (axis*hole,42.79),(axis*hole,40.06)):
        rings.append(np.column_stack((np.full(n,x),y+pts[:,0],Z+pts[:,1])))
    faces=[];uv=[]
    for row in range(len(rings)):
        k=(row+1)%len(rings)
        for i in range(n):
            j=(i+1)%n
            # The first section runs radially outward on the -X end.
            faces.append((row*n+i,row*n+j,k*n+j,k*n+i))
            uv.extend(((i/n,row),((i+1)/n,row),((i+1)/n,row+1),(i/n,row+1)))
    obj=surface(name,(.001*np.vstack(rings)).tolist(),faces,uv,mat)
    return obj


def gearset(brass,iron):
    wheel("Barrel gear",40,pi/40,DRUM,12.72,brass)
    for j in range(5):
        a=2*pi*j/5+.16
        shape=[(2.1,-1.31),(12.87,-.81),(12.87,.81),(2.1,1.31)]
        uv=[(x*cos(a)-y*sin(a),x*sin(a)+y*cos(a)) for x,y in shape]
        ob=profile("Spoke",uv,2.1,0.,brass,.21)
        ob.rotation_euler=SIDE.to_euler()
        ob.location=Vector((40.34,DRUM,Z))*.001
    turn("Spoke hub",[(3.87,39.29),(4.23,39.63),(4.23,43.25),(3.89,43.56),
         (2.17,43.56),(2.17,39.29)],brass,axis=AXIS,origin=(0.,DRUM,Z),hollow=True)
    wheel("Crank pinion",20,0.,CRANK,2.17,iron)


def studs(mat):
    assert len(PHRASE)==64 and set(sum(PHRASE,()))==set(range(len(LANES)))
    # Park over the rest immediately before the downbeat.
    for beat,notes in enumerate(PHRASE):
        a=pi-2*pi*(beat+1)/len(PHRASE)
        for lane in notes:
            turn("Note %02d-%02d"%(beat,lane),[(.254,13.22),(.254,14.09),(.181,14.25),
                 (.105,14.31)],mat,origin=(LANES[lane],DRUM,Z),
                 axis=(0.,cos(a),sin(a)),count=20)
