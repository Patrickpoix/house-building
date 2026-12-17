"""Six-direction cane. Build a repeat in flat coordinates before rolling the sling."""
from math import sin,cos,pi,sqrt
import numpy as np
from orbifolia import sweep
from lute_wood import strips
from texture_a019_study import RESOLUTION as N
from camera_finish import material

PITCH=18.2
HALF_X=9.5*PITCH
HALF_S=14.5*PITCH+4.
RADIUS=73.
BEND=1.44
BOTTOM=37.


def straw(out):
    rng=np.random.default_rng(8302)
    # Continuous tile, long fibres running in U. A separate offset per strand.
    threads=strips(rng,24,374)
    open_pores=np.clip((strips(rng,184,560)-.97)*.91,0,1)
    shade=.094*strips(rng,3,21)+.031*strips(rng,8,112)+.033*threads
    base=np.array((.788,.609,.385),np.float32)*(1.+shade-.163*open_pores)[...,None]
    rough=.44+.058*threads+.087*open_pores
    mat=material(out,"Cane gold",base,rough,.003*threads-.009*open_pores,68.)
    return mat


def heartwood(out):
    rng=np.random.default_rng(578)
    x=np.arange(N,dtype=np.float32)/N
    warp=strips(rng,3,13)
    ribbon=.5+.5*np.cos(2.*pi*(91.*x[:,None]+.63*warp+.21*strips(rng,7,32)))
    flake=strips(rng,24,1206)
    pore=np.maximum(0.,strips(rng,178,1863)-1.03)
    value=1.+.067*warp+.058*flake-.194*ribbon**6-.138*pore+.055*strips(rng,5,77)
    base=value[...,None]*np.array((.466,.244,.128),np.float32)
    return material(out,"Oiled rail",base,.365+.044*flake+.109*pore,
                    .007*flake-.041*pore-.015*ribbon**6,311.)


def roll(x,s,h):
    a=np.clip(s/RADIUS,-BEND,BEND)
    drift=s-RADIUS*a
    y=(RADIUS-h)*np.sin(a)+drift*np.cos(a)
    z=BOTTOM+RADIUS-(RADIUS-h)*np.cos(a)+drift*np.sin(a)
    return np.stack(np.broadcast_arrays(x,y,z),axis=-1)


def ribbon(name,rings,mat,tile,phase=0.):
    obj=sweep(name,.001*rings,mat)
    m,n=rings.shape[:2]
    # Preserve physical length; sections unfold by distance around the strip.
    step=np.linalg.norm(np.diff(rings.mean(axis=1),axis=0),axis=1)
    along=np.r_[0.,np.cumsum(step)]/tile+phase*.753
    ds=np.linalg.norm(rings-np.roll(rings,1,axis=1),axis=2).mean(axis=0)
    across=np.r_[0.,np.cumsum(np.roll(ds,-1))]/tile+phase*.327
    vertex=np.stack(np.broadcast_arrays(along[:,None],across[None,:]),axis=-1)
    q=np.stack((vertex[:-1,:-1],vertex[:-1,1:],vertex[1:,1:],vertex[1:,:-1]),axis=2)
    layer=obj.data.uv_layers.active
    coords=np.empty(2*len(obj.data.loops),np.float32)
    layer.data.foreach_get("uv",coords)
    coords[:q.size]=q.ravel()
    layer.data.foreach_set("uv",coords)
    return obj


def samples(a,b,diagonal=False):
    phase=np.array([0.,.39,.78,2.93,5.15,7.08,9.1,11.12,13.05,15.27,17.42,17.81])
    if diagonal:
        phase=(phase+PITCH*.25)%PITCH
    x=(PITCH*np.arange(-23,24)[:,None]+phase).ravel()
    return np.r_[a,np.sort(x[(x>a+.025)&(x<b-.025)]),b][:,None]


def weave(mat):
    # Slightly domed polished face, flatter underside. A few hundredths of
    # compression where one strand bears on another are deliberate.
    w=np.array([1.,.935,.77,0.,-.77,-.935,-1.,-.866,0.,.866])[None,:]
    h=.211*np.array([0.,.78,.95,1.,.95,.78,0.,-.91,-1.,-.91])[None,:]
    d=2.*pi/PITCH
    key=0
    for i in range(-9,10):
        for v in (-1,1):
            s=samples(-HALF_S,HALF_S)
            z=-v*.202*np.clip(np.sin(d*s)/.258,-1.,1.)
            rings=roll(i*PITCH+v*1.86-1.04*w,s,z+h)
            ribbon("Warp %03d"%key,rings,mat,68.,key)
            key+=1
    for j in range(-14,15):
        for v in (-1,1):
            x=samples(-HALF_X,HALF_X)
            z=v*.202*np.clip(np.sin(d*x)/.258,-1.,1.)
            rings=roll(x,j*PITCH+v*1.86+1.04*w,z+h)
            ribbon("Weft %03d"%key,rings,mat,68.,key)
            key+=1
    for v in (-1,1):
        for k in range(-25,25):
            c=(k+.5)*PITCH
            lo=max(-HALF_X,-HALF_S-v*c)
            hi=min(HALF_X,HALF_S-v*c)
            if hi-lo<8.:
                continue
            t=samples(lo,hi,True)
            z=v*.606*np.clip(np.cos(d*t)/.258,-1.,1.)
            b=1.026*w/sqrt(2)
            rings=roll(t-v*b,v*t+c+b,z+h)
            ribbon("Bias %03d"%key,rings,mat,68.,key)
            key+=1
    print("WOVEN",key,flush=True)
