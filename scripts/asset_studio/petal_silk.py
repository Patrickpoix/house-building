"""Rosy petal and foliage atlases based on local, parametric veins and ridges."""
from math import pi
import numpy as np
from texture_a019_study import RESOLUTION as N
from camera_finish import material
from hide import lattice
from lute_wood import strips


def blush(out):
    rng=np.random.default_rng(916)
    a=(np.arange(N,dtype=np.float32)+.5)/N
    u=a[None,:]
    v=a[:,None]
    band=(3*v).astype(int)
    y=(3*v-band-.5)/.46
    clouds=lattice(rng,16)
    fibre=strips(rng,31,416)
    spread=.88+.14*u
    flow=12.*y*spread+.227*lattice(rng,8)+.09*lattice(rng,22)+.05*clouds
    vein=np.maximum(0.,np.cos(flow*2.*pi))**7
    filigree=np.maximum(0.,np.cos(4.*pi*flow+.36*fibre))**8
    dark=np.exp(-((u-.113-.024*clouds)/.162)**2)
    fold=(.5+.5*np.sin(6.7*y+4.83*u+.211*clouds))
    rim=np.clip((u-.886)/.095,0.,1.)**2
    t=np.clip(.187+.68*u+.068*clouds-.126*dark+.054*fold-.056*vein,0.,1.)
    t+=np.where(band==2,.55,.192)*(1.-t)*(.32+.68*u)
    base=np.array((.739,.174,.246),np.float32)
    edge=np.asarray(((.99,.784,.762),(.987,.652,.674),(.996,.878,.849)),np.float32)
    col=base+(edge[band]-base)*t[...,None]
    col+=(.065*rim+.007*fibre-.011*filigree)[...,None]
    rough=.477+.056*clouds+.042*fibre+.021*vein
    height=.061*fold+.024*vein+.009*filigree+.006*fibre
    mat=material(out,"Rose lamina",col,rough,height,54.)
    shader=mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Specular IOR Level"].default_value=.228
    shader.inputs["Sheen Weight"].default_value=1.
    shader.inputs["Sheen Tint"].default_value=(.063,.027,.034,1.)
    return mat


def spring(out):
    rng=np.random.default_rng(716)
    a=(np.arange(N,dtype=np.float32)+.5)/N
    u=a[None,:]
    v=2.*a[:,None]-1.
    y=np.abs(v)
    fields=lattice(rng,18)
    silk=strips(rng,61,221)
    p=10.*u-2.14*y+.37*v+.087*fields+.64*u*y
    rib=np.exp(-(v/.034)**2)
    veins=np.maximum(0.,np.cos(p*2*pi))**12*(1.-y**2)
    c=np.array((.236,.364,.149),np.float32)*(1.+.088*fields+.033*silk-.14*y)[...,None]
    c+=(.41*veins+.79*rib)[...,None]*np.array((.177,.169,.071),np.float32)
    return material(out,"Calyx",c,.486+.041*fields+.041*silk,
                    .106*rib+.048*veins+.019*fields+.008*silk,67.)
