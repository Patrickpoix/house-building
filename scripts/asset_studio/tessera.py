"""Pigment follows the growing width and veins of a Fritillaria tepal."""
from math import pi
import numpy as np
from hide import lattice
from camera_finish import material


def width(t,outer):
    return ((1.35+10.55*(1.-np.exp(-(t/.217)**1.26)))
            *(1.-.148*t)*(1.-.948*np.clip((t-.75)/.25,0.,1.)**2.58)
            *(.943 if outer else 1.))


def gutter(x,y):
    # Each nectary is a short green inner channel recessed into the tepal.
    return np.exp(-((x-8.33)/5.06)**8-(y/.784)**4)


def chequers(out,k):
    rng=np.random.default_rng(2881+k)
    n=2048
    w=np.arange(n,dtype=np.float32)/n
    t=np.clip((w[None,:]-.017)/.965,.0,1.)
    v=np.clip(((2.*w[:,None])%1.-.5)/.46,-1.,1.)
    inside=w[:,None]>=.5
    x=48.8*t
    y=width(t,k%2==0)*v
    broad=lattice(rng,6)
    broad[n//2:]=broad[:n//2]
    fibre=lattice(rng,116)
    fibre[n//2:]=fibre[:n//2]
    grain=lattice(rng,528)
    # The pigmentation straddles the primary veins. Warp rows on both
    # axes, disturb their edges locally and let neighbouring patches merge.
    xo=.42*k+(.462*x+.61*np.sin(3.*v+2.*t)+.29*broad+.068*fibre)
    yo=.33*k+(.486*y+.52*np.sin(t*7.-.66*k)+.082*fibre+.147*broad)
    window=np.cos(pi*xo)*np.cos(pi*yo)
    density=.5+.5*np.tanh(2.83*(window+.226*broad-.161+.084*grain))
    vein=np.exp(-((np.sin(pi*(5.4*v+.139*np.sin(x*.32)+.025*fibre)))/.17)**2)
    rib=np.exp(-(y/.65)**2)
    glands=gutter(x,y)
    tone=np.clip(.525*lattice(rng,26)+.26*grain,-1.,1.)
    blush=np.array((.712,.339,.53),np.float32)*(1.+.06*np.cos(k))
    wine=np.array((.219,.052,.12),np.float32)
    tint=np.clip(.76*density+.19*tone+.023*grain+.082+.099*inside+.08*t,0.,1.)
    base=wine+(blush-wine)*tint[...,None]
    base*=(1.-.146*vein-.185*rib_and_lip(v,rib)+.051*fibre)[...,None]
    inner=np.clip(glands*(.4+.57*inside)+.62*np.exp(-(x/3.5)**2),0.,1.)
    base+=inner[...,None]*(np.array([.258,.318,.07],np.float32)-base)
    rough=.497+.037*grain-.046*vein-.146*inner
    height=.00123*grain+.0031*fibre+.013*vein+.027*rib_and_lip(v,rib)
    mat=material(out,"Mosaic %d"%k,base,rough,height,50.)
    sockets=mat.node_tree.nodes["Principled BSDF"].inputs
    sockets["IOR"].default_value=1.381
    sockets["Transmission Weight"].default_value=.159
    return mat


def rib_and_lip(v,rib):
    return rib+.64*np.clip((np.abs(v)-.93)/.07,0.,1.)


def pollen(out):
    # Two strips cut from the same square: dusty amber anthers at 12 mm
    # pitch, papillose ivory filaments at 18 mm. Separate the trims enough
    # that filtering cannot smear orange into the pale filament ends.
    rng=np.random.default_rng(82711)
    n=2048
    u=np.arange(n,dtype=np.float32)[None,:]/n
    grit=lattice(rng,396)
    fuzz=lattice(rng,757)
    mottling=lattice(rng,28)
    grains=np.clip(grit-.17,0.,1.)**1.65
    pom=np.clip(lattice(rng,182)-.27,0.,1.)**1.55
    filament=np.array((.829,.787,.531),np.float32)
    anther=np.array((.948,.598,.084),np.float32)
    tint=np.where(u[...,None]<.5,anther,filament)[0]
    tone=np.where(u<.5,.168*grit+.039*mottling+.116*fuzz,.141*pom+.046*grit)
    color=tint*(1.+tone[...,None])
    rough=.606+.062*grit-.106*pom
    h=np.where(u<.5,.010*grains+.003*fuzz,.021*pom)
    return material(out,"Tetrad",color,rough,h,13.)


def wrap(obj,n,strip):
    # Unroll each taper from circumferential seam to seam. Use a physical
    # pitch along the length; omit the hidden end fan from the periodic chart.
    mesh=obj.data
    uv=mesh.uv_layers.active.data
    xy=np.empty((len(uv),2),np.float32)
    uv.foreach_get("uv",xy.ravel())
    pts=1000.*np.array([tuple(v.co) for v in list(mesh.vertices)[:-2]]).reshape(-1,n,3)
    centre=pts.mean(axis=1)
    distance=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(centre,axis=0),axis=1))]
    length=np.linalg.norm(pts-np.roll(pts,-1,axis=1),axis=2).sum(axis=1)
    scale=13. if strip==0 else 18.
    side=xy[:-6*n]
    h=side[:,1].astype(int)
    offset=.25+.5*strip
    side[:,0]=offset+(side[:,0]-.5)*length[h]/scale
    side[:,1]=.041+distance[h]/scale
    xy[-6*n:]=offset+xy[-6*n:]*.011
    uv.foreach_set("uv",xy.ravel())


def greens(out):
    rng=np.random.default_rng(189)
    t=np.linspace(0.,1.,2048,dtype=np.float32)[None,:]
    v=np.linspace(-1.,1.,2048,dtype=np.float32)[:,None]
    # The leaf occupies the middle 8 mm of a 96 mm square chart.
    y=v*48.
    veins=np.exp(-(np.sin(pi*(y/.99+.061*np.sin(9.*t)))/.155)**2)
    edge=np.clip((np.abs(y)-3.3)/.64,0.,1.)
    tint=lattice(rng,12)
    mist=lattice(rng,367)
    base=np.array([.249,.389,.198],np.float32)
    color=base*(1.+.06*mist+.1*tint+.09*veins+.52*edge)[...,None]
    return material(out,"Prairie",color,.581+.039*mist,.0042*mist+.021*veins,96.)
