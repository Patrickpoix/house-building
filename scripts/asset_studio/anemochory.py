"""Seed positions and arclength-based pappus hairs, millimetres."""
from math import pi
import numpy as np

CENTER=np.array([15.,-4.,188.])
AXIS=np.array([.113,-.034,.993])
AXIS=AXIS/np.linalg.norm(AXIS)
FRUIT_BASE=3.94


def unit(v):
    return v/np.linalg.norm(v,axis=-1,keepdims=True)


def frame(d):
    a=unit(np.cross(d,np.eye(3)[np.argmin(np.abs(d))]))
    return a,np.cross(d,a)


def seeds():
    # A thinning clock. Empty attachment seats remain in the receptacle.
    n=115
    j=np.arange(n)
    rng=np.random.default_rng(448)
    h=1.-1.791*(j+.49)/n+rng.uniform(-.004,.004,n)
    angle=j*pi*(3.-np.sqrt(5.))+rng.uniform(-.024,.024,n)
    a,b=frame(AXIS)
    rays=h[:,None]*AXIS+np.sqrt(1.-h*h)[:,None]*(a*np.cos(angle[:,None])+b*np.sin(angle[:,None]))
    wind=unit(np.array([.58,-.79,.18]))
    keep=(rays@wind+rng.uniform(-.065,.065,n)<.667)&(rng.random(n)>.056)
    return rays,keep


def pappus(d,others,r,hairs,rng):
    a,b=frame(d)
    theta=(np.arange(hairs)+rng.uniform(-.041,.041,hairs))*2.*pi/hairs
    u=a*np.cos(theta[:,None])+b*np.sin(theta[:,None])
    v=np.cross(d,u)
    length=np.clip(rng.normal(7.41,.415,hairs),6.19,8.55)
    # Pairs divide space with a radial plane through the centre of the head.
    # Toward a gap a filament can open up; against another seed it curls out.
    normal=unit(d-others)
    x=d@normal.T
    y=u@normal.T
    seat=.313
    height=np.arctan2(-y,x)+np.arcsin(np.clip((.144-r*x-seat*y)/
            (length[:,None]*np.hypot(x,y)),-1.,1.))
    base=rng.uniform(.338,.557)+.123*np.sin(2.*theta+rng.uniform(-pi,pi))
    wave=rng.uniform(-pi,pi)
    tilt=np.maximum(base,np.max(height,axis=1))+rng.uniform(.005,.227,hairs)
    bend=np.minimum(rng.uniform(.115,.39,hairs),1.474-tilt)
    ripple=rng.uniform(-.129,.129,hairs)
    steps=np.linspace(0.,1.,15)[:,None]
    mid=(steps[1:]+steps[:-1])*.5
    slopes=tilt+bend*(1.-2.*mid)+ripple*np.sin(2.*pi*mid)
    drift=rng.uniform(-.015,.015,hairs)*mid**1.5+.047*mid*np.cos(3.*theta+wave+1.6*mid)
    axis=unit(np.cos(slopes)[...,None]*u+np.sin(slopes)[...,None]*d+drift[...,None]*v)
    start=r*d+seat*u
    return CENTER+np.concatenate([start[None,:,:],start+np.cumsum(axis*length[None,:,None]/len(mid),axis=0)])


def hairs_mesh(name,curve,dye,rng):
    # One triangular-prism fan would shimmer at oblique angles. Six-sided
    # closed tubes keep an actual silhouette under magnification.
    from lune import surface
    m,n=curve.shape[:2]
    count=6
    h=np.linspace(0.,1.,m)
    angle=np.arange(count)*2.*pi/count
    delta=unit(np.gradient(curve,axis=0))
    e=unit(np.cross(delta,np.eye(3)[np.argmin(np.max(np.abs(delta),axis=0),axis=1)]))
    f=np.cross(delta,e)
    radial=e[:,:,None,:]*np.cos(angle[:,None])+f[:,:,None,:]*np.sin(angle[:,None])
    r=rng.uniform(.00788,.00843,n)
    # For a regular n-gon, P/pi gives the angular mean width. Compensate
    # for the polygonal section and the tip taper, not for viewing distance.
    taper=1.-.225*h**9-.114*(1.-h)**18
    radius=taper[:,None]*r/np.sinc(1./count)/(.5*(taper[:-1]+taper[1:])).mean()
    v=(curve[:,:,None,:]+radius[:,:,None,None]*radial).reshape(-1,3)
    wall=np.arange(n*m*count).reshape(m,n,count)
    a=wall[:-1]
    b=np.roll(a,-1,axis=2)
    sides=np.stack((a,b,b+n*count,a+n*count),axis=-1).reshape(-1,4)
    cap=np.vstack([wall[0,:,::-1],wall[-1]])
    # One packed mesh per fruit; disconnected bristles all start in the disk.
    xy=np.arange(count)*2.*pi/count
    rings=np.stack([.5+.25*np.cos(xy),.5+.25*np.sin(xy)],axis=-1)
    fan=np.array([[0,k,k+1] for k in range(1,count-1)])
    tips=cap[:,fan].reshape(-1,3)
    wall=np.zeros((m-1,n,count,4,2),np.float32)
    wall[...,0]=(np.arange(count)[:,None]+np.array([0.,1.,1.,0.]))/count
    wall[...,1]=h[np.arange(m-1)[:,None,None,None]+np.array([0,0,1,1])]
    uv=np.vstack((wall.reshape(-1,2),np.tile(rings[fan].reshape(-1,2),(2*n,1))))
    return surface(name,(.001*v).tolist(),sides.tolist()+tips.tolist(),uv,dye)
