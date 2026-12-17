"""Periodic stockinette face; yarn relief, variation and paired Vs share one atlas."""
from math import pi
import numpy as np
from hide import lattice
from lute_wood import strips
from texture_a019_study import RESOLUTION as N
from camera_finish import material


def cloth(out):
    rng=np.random.default_rng(410)
    q=(np.arange(N,dtype=np.float32)+.5)/N
    dust=lattice(rng,841)
    turn=strips(rng,35,67)
    u=16.*q[None,:]+.034*strips(rng,14,9)+.015*turn
    v=20.*q[:,None]+.056*strips(rng,7,22)+.014*turn
    # Compute the foremost yarn envelope, not a repeated zigzag printed on top.
    x=u-np.floor(u+.5)
    y=v-np.floor(v)
    h=np.full_like(u,-.22)
    tone=np.full_like(h,.778)
    for k in (-1,0,1):
        t=np.clip(y-k+.21,0.,1.38)/1.38
        distance=y-k+.21-t*1.38
        spread=.024+.396*t+.017*np.sin(pi*t*2.62)
        path=np.abs(x)-spread
        radial=np.hypot(path,.734*distance)
        crest=np.sqrt(np.maximum(0.,1.-(radial/.222)**2))
        angle=np.arcsin(np.clip(path/.223,-1.,1.))
        twist=2.*pi*(2.46*t+.014*dust)+angle
        ply=(.5-.5*np.cos(3.*twist))**2
        filament=np.sin(18.*twist+.143*dust)
        rise=.63*crest-.57*(2.*t-1.)**4-.076*ply+.0076*filament
        take=(crest>0.)&(rise>h)
        h=np.where(take,rise,h)
        tone=np.where(take,.79+.25*crest-.061*ply+.026*filament+.081*np.sin(t*4.21),tone)
    # The loop head recedes behind the next pair of limbs.
    r=np.hypot(x,.76*(y-.811))
    loop=np.sqrt(np.maximum(0.,1.-((r-.318)/.183)**2))
    h=np.maximum(h,.39*loop+.064)
    mix=.071*strips(rng,33,8)+.049*turn+.028*dust+.038*strips(rng,703,148)
    dye=np.array((.352,.519,.557),np.float32)*(tone+mix)[...,None]
    mat=material(out,"Fjord knit",dye,.69+.047*dust+.058*mix,1.025*h+.009*dust,76.)
    inputs=mat.node_tree.nodes["Principled BSDF"].inputs
    inputs["Sheen Weight"].default_value=1.
    inputs["Sheen Tint"].default_value=(.117,.172,.186,1.)
    inputs["Sheen Roughness"].default_value=.692
    inputs["Specular IOR Level"].default_value=.266
    return mat,h
