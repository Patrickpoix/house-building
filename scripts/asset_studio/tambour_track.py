"""Racetrack cabinet geometry in mm; upper and lower guide slots are actual negative space."""
from math import pi,sin,cos
import numpy as np,bpy
from lune import surface
from camera_finish import material
from lute_wood import strips
from hide import lattice
L,C,R=-115.,82.,53.
STRAIGHT=C-L;ARC=pi*R;PITCH=7.25;COUNT=28;START=2.4
def track(s):
    if s<=STRAIGHT:return np.array([L+s,-R]),np.array([1.,0.]),np.array([0.,-1.])
    if s<=STRAIGHT+ARC:
        a=(s-STRAIGHT)/R-pi/2
        return np.array([C+R*cos(a),R*sin(a)]),np.array([-sin(a),cos(a)]),np.array([cos(a),sin(a)])
    return np.array([C-(s-STRAIGHT-ARC),R]),np.array([-1.,0.]),np.array([0.,1.])
def envelope(radius,left):
    # Single flat-backed D plan with rounded left corners, semicircular right return.
    k=8.;p=[(left,-radius+k)]
    for a in np.linspace(pi,1.5*pi,13)[1:]:p.append((left+k+k*cos(a),-radius+k+k*sin(a)))
    p.append((C,-radius))
    for a in np.linspace(-pi/2,pi/2,97)[1:]:p.append((C+radius*cos(a),radius*sin(a)))
    p.append((left+k,radius))
    for a in np.linspace(pi/2,pi,13)[1:]:p.append((left+k+k*cos(a),radius-k+k*sin(a)))
    return np.asarray(p)
def shell(name,xy,z0,z1,mat,uvtype='case'):
    xy=np.asarray(xy);d0=xy-np.roll(xy,1,axis=0);d1=np.roll(xy,-1,axis=0)-xy
    cross=d0[:,0]*d1[:,1]-d0[:,1]*d1[:,0]
    xy=xy[np.abs(cross)>1e-8];n=len(xy);v=np.vstack([np.c_[xy,np.full(n,z0)],np.c_[xy,np.full(n,z1)]])
    area=.5*np.sum(xy[:,0]*np.roll(xy[:,1],-1)-xy[:,1]*np.roll(xy[:,0],-1))
    if area<0:return shell(name,xy[::-1],z0,z1,mat,uvtype)
    f=[];uv=[]
    def add(ids,tex):f.append(tuple(ids));uv.extend(tex)
    for k,z in enumerate([z0,z1]):
        ids=np.arange(n)+(n if k else 0)
        if not k:ids=ids[::-1]
        add(ids,np.c_[v[ids,0]/281+.412,v[ids,1]/124+.55])
    d=0.
    for i in range(n):
        j=(i+1)%n;w=np.linalg.norm(xy[i]-xy[j])
        add([i,j,n+j,n+i],[(d/281,z0/124),((d+w)/281,z0/124),((d+w)/281,z1/124),(d/281,z1/124)])
        d+=w
    ob=surface(name,(v*.001).tolist(),f,uv,mat)
    ob.data.polygons.foreach_set('use_smooth',np.zeros(len(f),bool));return ob
def path_poly(s0,s1,inner,outer,steps=128):
    # Include true tangencies in the polygon; clipping near a curved transition otherwise
    # produces a hidden flat on the lip of its guide track.
    ss=np.unique(np.r_[np.linspace(s0,s1,steps),[s for s in [STRAIGHT,STRAIGHT+ARC] if s0<s<s1]])
    pp=[track(s) for s in ss];return np.vstack([[p+n*outer for p,t,n in pp],[p+n*inner for p,t,n in reversed(pp)]])
def timber(out):
    rng=np.random.default_rng(956);n=2048;s=(np.arange(n,dtype=np.float32)+.5)/n
    u=s[None,:];v=s[:,None];f=lattice(rng,10)
    ring=2*pi*(45*v+1.47*strips(rng,4,33)+.69*f+.29*np.sin(2*pi*u))
    pores=np.clip((strips(rng,197,970)-.72)*1.1,0,1)
    stripe=(.5+.5*np.cos(ring))**6;ray=strips(rng,319,917);mar=.55*strips(rng,4,43)+.45*strips(rng,10,129)
    c=np.array([.458,.248,.135],np.float32)*(1.+.15*mar-.165*stripe-.233*pores+.05*ray+.085*f)[...,None]
    wood=material(out,'Burnished cherry',c,.366+.037*mar+.04*pores,.0042*ray-.019*pores-.0047*stripe,142.)
    return wood
def linen(out):
    s=(np.arange(2048,dtype=np.float32)+.5)/2048;u=s[None,:];v=s[:,None]
    a=np.cos(2*pi*210*u);b=np.cos(2*pi*191*v);cross=np.sin(2*pi*105*u)*np.sin(2*pi*95.5*v)
    weave=np.where(cross>0,a+.37*b,b+.37*a);f=lattice(np.random.default_rng(182),490)
    c=np.array([.204,.278,.275],np.float32)*(1.+.05*weave+.08*f)[...,None]
    return material(out,'Blue grey shutter linen',c,.77+.031*f,.0141*weave+.002*f,89.)

def endgrain(out):
    rng=np.random.default_rng(3021);s=(np.arange(2048,dtype=np.float32)+.5)/2048
    x=s[None,:]*105.-155.;y=s[:,None]*105.-28.;f=lattice(rng,13);noise=lattice(rng,699)
    radius=np.hypot(x,y*1.18)+.91*f
    late=(.5+.5*np.cos(2*pi*(radius/2.86+.30*f)))**5
    holes=np.clip((lattice(rng,832)-.46)*2.35,0,1)*(0.4+.6*late)
    ray=(.5+.5*np.sin(np.arctan2(y,x)*1840.+.42*f))**14
    color=np.array([.418,.233,.146],np.float32)*(1.-.141*late-.236*holes+.046*noise+.028*ray+.051*f)[...,None]
    return material(out,'Transverse cherry pores',color,.418+.056*holes+.019*f,-.0149*holes+.0021*ray,105.)
