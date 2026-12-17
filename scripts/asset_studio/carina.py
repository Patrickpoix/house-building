"""Jacana. Pigment migration and vein relief run from attachment to apex."""
from math import pi
import numpy as np
from camera_finish import material
from hide import lattice
from lute_wood import strips
from texture_a019_study import RESOLUTION as N


def axis():
    a=(np.arange(N,dtype=np.float32)+.5)/N
    return (a[None,:]-.017)/.965,a[:,None]


def mix(a,b,s):
    return np.asarray(a,np.float32)+(np.asarray(b,np.float32)-a)*s[...,None]


def pigment(out,name,color,rough,relief,length):
    mat=material(out,name,color,rough,relief,length)
    glaze=mat.node_tree.nodes["Principled BSDF"].inputs
    glaze["Specular IOR Level"].default_value=.332
    return mat


def spathe(out):
    rng=np.random.default_rng(5601)
    u,t=axis()
    v=(t-.5)/.46
    fleck=lattice(rng,350)
    fibre=strips(rng,57,642)
    cloud=lattice(rng,14)
    vein=27.*v+.46*lattice(rng,8)+.079*cloud
    rib=np.maximum(np.cos(vein*2.*pi),0.)**7
    rib+=.48*np.maximum(np.cos(vein*6.*pi+.27*fibre),0.)**9
    edge=np.abs(v)+.03*np.cos(10.*u)+.024*cloud+.006*fleck
    blush=np.clip((edge-.823+.057*np.sin(u*4.+.52))*4.5,0.,1.)
    chartreuse=np.exp(-((edge-.702)*7.13)**2)
    stripe=np.exp(-((edge-.989+.036*cloud)*24.)**2)
    throat=np.exp(-((u+.04)/.24)**2)
    base=mix((.386,.512,.287),(.126,.271,.244),np.clip(.87*u-.12*cloud+.18*v*v,0,1))
    base+=np.array((.186,.126,.028),np.float32)*(chartreuse+.47*throat)[...,None]
    base=mix(base,(.634,.158,.183),blush)
    base=mix(base,(.419,.095,.148),.63*stripe)
    short=np.clip((u-.101)/.158,0.,1.)
    short=short*short*(3.-2.*short)
    base=mix((.311,.461,.218),base,short)
    base+=(.016*fleck+.019*fibre-.045*rib+.015*cloud)[...,None]
    return pigment(out,"Rouged spathe",base,.445+.071*fibre+.049*cloud,
                   .067*rib+.012*fibre+.006*fleck+.056*cloud,200.)


def sepals(out):
    rng=np.random.default_rng(5602)
    u,t=axis()
    band=(t*3).astype(int)
    v=(t*3-band-.5)/.46
    cloud=lattice(rng,14)
    fibre=strips(rng,58,628)
    thread=11.72*v+.19*lattice(rng,6)+.044*cloud+.02*fibre
    flute=np.maximum(0.,np.sin(2.*pi*thread))**6
    vein=np.maximum(0.,np.sin(4.*pi*thread+.17*fibre))**9
    foot=np.exp(-((u-.01+.037*cloud)/.226)**2)
    hem=np.abs(v)**5
    banding=.108*cloud+.082*flute-.102*vein+.054*fibre
    heat=np.clip(.184+.48*u+.291*hem+banding+.14*(band==1),0.,1.)
    color=mix((.979,.578,.039),(.925,.247,.018),heat)
    color=mix(color,(.923,.855,.477),foot)
    ridge=np.exp(-((v+.03*cloud)/.099)**2)
    color+=np.array((-.007,.083,.024),np.float32)*(ridge+.18*fibre)[...,None]
    return pigment(out,"Tangerine blade",color,.511+.049*cloud+.034*fibre,
                   .043*flute+.018*vein+.11*ridge+.009*fibre,116.)


def keel(out):
    rng=np.random.default_rng(5603)
    u,t=axis()
    v=(t-.5)/.46
    cloud=lattice(rng,26)
    velvet=strips(rng,139,672)
    fold=8.*v+.41*lattice(rng,7)+.047*cloud
    vein=np.maximum(0.,np.cos(2.*pi*fold))**4
    color=mix((.127,.065,.362),(.255,.315,.866),np.clip(.21+.624*u+.152*cloud-.166*vein,0.,1.))
    lip=np.exp(-((v+.94)/.18)**2)
    color=mix(color,(.258,.132,.419),.81*lip)
    color+=(.018*velvet+.07*np.maximum(0.,u-.86))[...,None]
    return pigment(out,"Ultramarine keel",color,.478+.056*velvet+.032*cloud,
                   .047*vein+.016*velvet+.057*cloud,84.)



def epidermis(out):
    rng=np.random.default_rng(5604)
    u,v=axis()
    fibre=strips(rng,34,363)
    mottling=lattice(rng,21)
    wax=strips(rng,12,61)
    vein=np.maximum(np.cos((v*37+.047*mottling)*2.*pi),0.)**5
    spots=np.clip((lattice(rng,163)-1.96)*1.61,0.,1.)
    base=mix((.386,.533,.274),(.192,.382,.186),.398+.104*wax+.053*mottling+.21*np.sin(pi*v))
    base+=(.013*fibre+.026*vein-.069*spots)[...,None]
    return pigment(out,"Glaucous stem",base,.51+.023*mottling+.058*fibre-.106*spots,
                   .062*vein+.014*fibre+.019*wax-.031*spots,112.)
