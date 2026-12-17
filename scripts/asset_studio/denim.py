"""Right-hand 3/1 denim; dimensions in millimetres. Dye lives on the warp."""
from math import pi
import numpy as np
from hide import lattice
from lute_wood import strips
from camera_finish import material
from texture_a019_study import RESOLUTION as N

TILE=89.6
ENDS,PICKS=216,164


def gap(t):
    # A short underpass within each four-pick repeat.
    s=np.clip((np.abs((t+2.)%4.-2.)-.154)/.581,0.,1.)
    return s*s*(3.-2.*s)


def denim(out):
    rng=np.random.default_rng(417)
    p=(np.arange(N,dtype=np.float32)+.5)/N
    x=p[None,:]*ENDS+.048*strips(rng,15,7)
    y=p[:,None]*PICKS+.045*strips(rng,6,23)
    i,j=np.rint(x),np.rint(y)
    feed=gap(x-j)
    lift=gap(y-i)
    fleck=lattice(rng,1149)
    slubs=strips(rng,323,34)
    warp_width=.48+.027*slubs
    cords=np.sqrt(np.clip(1.-((x-i)/warp_width)**2,0.,1.))
    woof=np.sqrt(np.clip(1.-((y-j)/.51)**2,0.,1.))
    twine=np.sin(2.*pi*(3.*x+2.*y+.132*slubs))
    warp=cords*(.092+.137*lift+.008*twine+.007*slubs)
    weft=woof*(.069+.095*(1.-feed)+.009*np.cos(2.*pi*(2.*x+4.*y)))
    face=np.clip(.5+8.7*(warp-weft),0.,1.)
    height=np.maximum(warp,weft)+.0062*fleck
    fades=.51*strips(rng,65,5)+.35*lattice(rng,12)+.15*slubs
    strand=rng.normal(1.,.089,ENDS).astype(np.float32)[i.astype(int)%ENDS]
    worn=np.clip(.126+.127*fades+.086*fleck+.061*twine,0.,1.)
    dye=np.array((.078,.165,.233),np.float32)*strand[...,None]
    dye+=worn[...,None]*np.array((.307,.377,.419),np.float32)
    light=np.array((.48,.522,.537),np.float32)
    color=(dye*face[...,None]+(1.-face[...,None])*light)
    color*=(.494+2.19*height+.037*fleck)[...,None]
    rough=.874-.467*height+.035*fleck
    mat=material(out,"Harbour twill",color,rough,.593*height,TILE)
    inputs=mat.node_tree.nodes["Principled BSDF"].inputs
    inputs["Sheen Weight"].default_value=1.
    inputs["Sheen Tint"].default_value=(.045,.084,.128,1.)
    inputs["Sheen Roughness"].default_value=.658
    return mat
