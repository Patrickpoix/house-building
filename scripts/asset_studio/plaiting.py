"""Baked crossing-splint atlas and a narrow ribbed grosgrain."""
from math import pi
import numpy as np
from hide import lattice
from lute_wood import strips
from camera_finish import material
from carina import mix
from texture_a019_study import RESOLUTION as N

REPEAT=57.6
RIBBON=36.


def strand(u,v,rng,parity):
    # At a crossing, adjacent picks swap which surface is exposed.
    lane=np.floor(u+.5).astype(np.int32)
    gap=u-lane
    rim=np.abs(gap)
    high=parity*np.cos(pi*(v+lane))
    key=lane%24
    stain=rng.uniform(-.148,.136,24).astype(np.float32)[key]
    ridges=rng.normal(0.,1.,(24,34)).astype(np.float32)
    unit=33.*(gap+.5)
    a=np.minimum(unit.astype(np.int32),32)
    grain=ridges[key,a]*(1.-(unit-a))+ridges[key,a+1]*(unit-a)
    edge=np.clip((rim-.366)/.13,0.,1.)**2
    h=.133*high-.237*edge-.147*gap*gap+.0074*grain
    tone=.099*high+stain+.051*grain-.45*edge
    return h.astype(np.float32),tone.astype(np.float32)


def straw(out):
    rng=np.random.default_rng(9482)
    c=(np.arange(N,dtype=np.float32)+.5)/N
    x,y=c[None,:],c[:,None]
    a=24.*(x+y)+.039*lattice(rng,21)+.014*lattice(rng,72)
    b=24.*(x-y)+.033*lattice(rng,16)+.011*lattice(rng,84)
    h1,f1=strand(a,b,rng,1)
    h2,f2=strand(b,a,rng,-1)
    w=np.clip(.5+17.*(h1-h2),0.,1.)
    h=np.maximum(h1,h2)
    fuzz=lattice(rng,823)
    curl=lattice(rng,113)
    valleys=np.clip(-h*6.,0.,1.)
    intensity=w*f1+(1.-w)*f2+.017*fuzz+.031*curl-.347*valleys
    color=np.array((.733,.554,.321),np.float32)*(1.+intensity[...,None])
    color[:,:,2]+=.036*lattice(rng,9)
    rough=.436+.12*valleys+.027*fuzz+.041*curl
    return material(out,"Split rye",color,rough,h+.0026*fuzz+.0057*curl,REPEAT)


def ribbon(out):
    rng=np.random.default_rng(9483)
    u=(np.arange(N,dtype=np.float32)[None,:]+.5)/N
    v=(np.arange(N,dtype=np.float32)[:,None]+.5)/N
    yarn=strips(rng,19,552)
    grain=strips(rng,457,25)
    ribs=np.cos(2.*pi*(65.*u+.013*lattice(rng,17)))
    warp=np.cos(2.*pi*(286.*v+.032*lattice(rng,27)))
    face=.47+.227*ribs+.054*warp+.084*yarn+.084*grain
    color=mix((.081,.104,.139),(.187,.218,.246),np.clip(face,0.,1.))
    # Fine copper-toned woven selvedges along the ribbon.
    margin=np.abs(v-.5)
    pin=np.exp(-((margin-.394)/.0047)**2)
    border=np.exp(-((margin-.376)/.0028)**2)
    trim=mix((.283,.167,.083),(.716,.533,.328),np.clip(face,0.,1.))
    color=mix(color,trim,.88*pin+.55*border)
    shine=.572-.048*ribs+.034*grain+.037*yarn
    h=.029*ribs+.013*pin+.006*warp+.004*yarn+.003*grain
    return material(out,"Ink grosgrain",color,shine,h,RIBBON)
