"""An alternating interlock on an arc-length catenary with fanned end clews."""
import numpy as np
from math import pi

DEPTH=1820.
HALF=1014.
HEIGHT=335.
LANES=30
STEP=38.
BRIDLE=11.88
RAD=3.75
SPIRAL=3.838
LAY=43.


def lane(i):
    return i-.5*(LANES-1)


def ease(t):
    return t*t*(3.-2.*t)


def around(x,length,ramp):
    # Integral of a raised-cosine acceleration/deceleration window.
    d=np.minimum(x,length-x)
    arc=np.where(d<ramp,.5*(d-ramp/pi*np.sin(pi*d/ramp)),d-.5*ramp)
    return np.where(x>.5*length,1.-arc/(length-ramp),arc/(length-ramp))


def arc(s,y,q):
    h=np.hypot(s,DEPTH)
    scoop=9.*(y/570.)**2*(1.-(s/HALF)**2)**2
    return np.stack((DEPTH*np.arcsinh(s/DEPTH)-s*(q+scoop)/h,
                     y,HEIGHT+h-DEPTH+DEPTH*(q+scoop)/h),axis=-1)


def frame(end):
    along=np.array([end*DEPTH,0.,HALF])/np.hypot(HALF,DEPTH)
    across=np.array([0.,1.,0.])
    return np.stack([along,across,end*np.cross(along,across)])


def local(end,points):
    return np.asarray(points)@frame(end)+arc(end*HALF,0.,0.)


def bed(i):
    # Neighboring strands take one common turn, split and meet
    # their other neighbor. The outside lanes become scalloped edges.
    y=STEP*lane(i)
    start=-HALF+23.
    last=y
    pieces=[[-HALF+7.,y,0.]]
    for k in range(28):
        side=1-2*((i+k)%2)
        paired=0<=i+side<LANES and k<27
        delta=side*(STEP/2.-SPIRAL) if paired else 0.
        base=y+delta
        stop=(k-13)*72.-21. if k<27 else HALF-23.
        t=np.linspace(0.,1.,17,endpoint=False)
        pieces.extend(np.stack([start+(stop-start)*t,last+(base-last)*ease(t),t*0.],axis=-1))
        if k==27:
            pieces.extend([[stop,y,0.],[HALF-7.,y,0.]])
            break
        x=np.linspace(0.,42.,40 if paired else 5,endpoint=False)
        a=2.*pi*around(x,42.,7.)
        r=side*SPIRAL if paired else 0.
        pieces.extend(np.stack([stop+x,base+r*(1.-np.cos(a)),r*np.sin(a)],axis=-1))
        start=stop+42.
        last=base
    return arc(*np.array(pieces).T)


def clew(i,end):
    # A smooth change of direction on leaving the flared bores.
    y=STEP*lane(i)
    gather=BRIDLE*lane(i)
    x=np.r_[np.linspace(0.,21.,16,endpoint=False),np.linspace(21.,369.,48,endpoint=False),
            np.linspace(369.,390.,15)]
    shift=around(x,390.,21.)
    tail=np.stack([x+7.,y+(gather-y)*shift,x*0.],axis=-1)
    u=np.linspace(0.,1.,19)
    angle=np.linspace(-pi/2.,pi/2.,27)
    outer=10.48
    loop=np.r_[np.stack([397.+39.*u,gather+u*0.,u*0.],axis=-1)[1:],
               np.stack([436.+47.*u,gather+u*0.,-outer*ease(u)],axis=-1)[1:],
               np.stack([483.+outer*np.cos(angle),gather+angle*0.,outer*np.sin(angle)],axis=-1)[1:],
               np.stack([483.-47.*u,gather+u*0.,outer-(outer-7.57)*ease(u)],axis=-1)[1:],
               [[428.,gather,7.57],[420.,gather,7.57],[416.,gather,7.57]]]
    return local(end,np.r_[tail,loop])


def route(i):
    return np.r_[clew(i,-1)[::-1],bed(i),clew(i,1)]
