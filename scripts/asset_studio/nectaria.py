"""Two-sided Dionaea lobe charts, tactile hairs and paired vascular rays."""
import numpy as np
from math import pi
from hide import lattice
from lute_wood import strips
from carina import axis,mix,pigment
from camera_finish import material
from texture_a019_study import RESOLUTION as N


def disks(rng,u,v):
    # Jitter gland centres independently. The edge of the panel around the
    # hinge and the gland-poor outer lip are controlled by separate masks.
    x=107.*u+.21*lattice(rng,41)
    y=56.*v+.21*lattice(rng,27)
    i=np.floor(x).astype(np.int32)
    j=np.floor(y).astype(np.int32)
    points=rng.uniform(.18,.82,size=(61,109,2)).astype(np.float32)
    size=rng.uniform(.141,.337,size=(61,109)).astype(np.float32)
    d=np.full((N,N),8.,np.float32)
    for a in (-1,0,1):
        for b in (-1,0,1):
            ids=((j+b)%61,(i+a)%109)
            p,q=np.moveaxis(points[ids],2,0)
            r=np.hypot(x-i-a-p,1.18*(y-j-b))/size[ids]
            d=np.minimum(d,r)
    return np.clip((1.28-d)*2.18,0.,1.),np.exp(-((d-1.06)/.276)**2)


def valve(out,wine):
    rng=np.random.default_rng(3027+wine)
    u,t=axis()
    # Upper chart: inner gland field. Lower chart: outer ribbed blade.
    v=(np.mod(t*2.,1.)-.04)/.92
    fleck=lattice(rng,721)
    cloud=lattice(rng,23)
    age=lattice(rng,9)
    fuzz=lattice(rng,186)
    rays=13.6*u+.87*(u-.5)*v+.143*age+.033*cloud
    vein=np.maximum(0.,np.cos(2.*pi*rays))**8
    fine=np.maximum(0.,np.cos(2.*pi*(3.*rays+.21*v+.11*cloud)))**9
    zone=v+.062*(2.*u-1.)**2+.008*cloud+.004*fuzz
    flushed=np.clip((.904-zone+.034*age)*9.,0.,1.)*np.clip((zone-.016)*9.,0.,1.)
    wet,edge=disks(rng,u,v)
    shade=np.clip(.44+.191*age+.072*cloud+.085*fuzz-.092*vein+.17*v,0.,1.)
    margin=mix((.38,.54,.055),(.637,.704,.188),shade)
    reverse=mix((.114,.309,.033),(.421,.633,.086),shade)
    red=mix((.356,.032,.031),(.754,.223,.147),shade)
    if not wine:
        red=mix((.463,.137,.031),(.782,.441,.142),shade)
    face=mix(margin,red,flushed)
    face*=1.-(.362*wet*flushed)[...,None]
    face+=((.079*edge-.041*vein)*flushed+.016*fine)[...,None]
    outline=np.exp(-((zone-.985)/.024)**2)
    reverse+=((.063*vein+.025*fine+.024*age)-.112*outline)[...,None]
    color=np.where((t<.5)[...,None],reverse,face)+(.016*fuzz+.012*fleck)[...,None]
    rough=np.where(t<.5,.53-.046*vein,.478-.129*wet*flushed-.06*outline)+.026*fuzz+.021*fleck
    bump=np.where(t<.5,.067*vein+.014*fine,.021*wet*flushed-.016*vein+.007*edge)
    title="Pomegranate" if wine else "Apricot"
    return pigment(out,title,color,rough,bump+.0026*fleck+.0032*fuzz,31.)


def phyllode(out):
    rng=np.random.default_rng(4307)
    u,t=axis()
    v=abs(t-.5)/.46
    wash=lattice(rng,10)
    fleck=lattice(rng,862)
    fibre=strips(rng,35,392)
    edge=np.sqrt(np.maximum(0.,u*(1.-u)))
    vein=np.maximum(0.,np.cos(pi*(8.*v+.46*wash+4.*u*v)))**8
    rib=np.exp(-(v/.075)**2)
    base=mix((.112,.324,.027),(.383,.563,.071),np.clip(.36+.18*wash+.31*v+.146*vein,0.,1.))
    base+=np.array((.177,.119,.065))*(rib+.392*v**8)[...,None]
    base+=(.012*fleck+.009*fibre-.12*(.53-edge))[...,None]
    return pigment(out,"Winged petiole",base,.476+.04*fibre+.031*fleck,
                   .071*vein+.084*rib+.005*fleck+.008*fibre,49.)


def glaze(out):
    # Tile once per quarter-turn and by true length along the turned profile.
    rng=np.random.default_rng(1320)
    _,t=axis()
    speckle=lattice(rng,387)
    pool=lattice(rng,8)
    orange=lattice(rng,151)
    tide=np.cos(pi*(34.*t+.051*pool))
    spots=np.clip(1.41*(speckle-2.18),0.,1.)
    value=np.clip(.43+.138*pool+.044*tide+.023*orange,0.,1.)
    tint=mix((.023,.057,.064),(.074,.158,.169),value)
    tint=mix(tint,(.129,.081,.045),spots*.738)
    return material(out,"Petrol glaze",tint,.32+.036*orange+.12*spots,
                    .0087*orange+.023*pool+.013*tide-.019*spots,68.)


def potting(out):
    rng=np.random.default_rng(348)
    mix0=lattice(rng,39)
    dust=lattice(rng,436)
    peat=lattice(rng,127)
    bark=np.clip(.41+.24*peat+.147*dust+.191*mix0,0.,1.)
    perlite=np.clip(1.5*peat+mix0-3.24,0.,1.)
    shade=mix((.018,.009,.008),(.146,.076,.047),bark)
    value=mix(shade,(.483,.401,.326),perlite)
    return material(out,"Peat fragments",value,.826+.09*dust,.354*peat+.086*dust+.45*perlite,86.)
