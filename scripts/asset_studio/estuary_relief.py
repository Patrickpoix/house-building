"""Mist over an estuary: original, continuous thickness field in millimetres."""
import numpy as np

def ease(x):
    f=np.clip(x,0.,1.)
    return f*f*(3.-2.*f)

def ridge(x,knots):
    pts=np.asarray(knots,float)
    i=np.clip(np.searchsorted(pts[:,0],x)-1,0,len(pts)-2)
    f=ease((x-pts[:,0][i])/(pts[:,0][i+1]-pts[:,0][i]))
    return pts[:,1][i]*(1-f)+pts[:,1][i+1]*f

def below(z,h,w=1.):
    return ease(.5+(h-z)/w)

def level(x,z):
    far=ridge(x,[(-72,79),(-62,84),(-47,91),(-34,86),(-27,89),(-10,80),
                 (5,83),(21,86),(33,81),(39,83),(53,74),(73,78)])
    mid=ridge(x,[(-72,73),(-56,79),(-38,67),(-22,71),(-13,76),(1,68),
                 (13,65),(24,70),(36,66),(49,72),(73,61)])
    front=ridge(x,[(-72,63),(-57,65),(-48,63),(-28,57),(-18,61),(-4,55),
                   (7,54),(19,63),(32,67),(41,62),(57,65),(73,58)])
    t=.965+.13*ease((z-68)/51)+.08*np.sin(x*.031+z*.026)
    # Thin round moon and its soft aureole. No image brightness enters the shader.
    rad=np.hypot(x+23,z-105)
    t-=.46*ease((12.3-rad)/.9)+.09*np.exp(-(rad/17.)**2)
    t+=.29*below(z,far,2.2)+.36*below(z,mid,1.5)+.51*below(z,front,1.)
    water=.88+.16*np.cos(x*.064+z*.138)
    for j in range(18):
        cz=43.-j*2.15
        dx=x-(-22+np.sin(j*2.2)*3.5)
        water-=.15*np.exp(-((z-cz-.28*np.sin(x*.35+j))/.39)**2-
                          (dx/(4.2+.48*j))**4)
        water+=.079*np.exp(-((z-cz+.78-.30*np.sin(x*.13+j))/.43)**2)
    shore=44.8+1.4*np.cos(x*.10)+.42*np.sin(x*.24)
    t=t*(1.-below(z,shore,1.35))+water*below(z,shore,1.35)
    # Islands folded from two asymmetrical banks. Reed beds are detailed
    # one plume at a time; none of the linework is a borrowed illustration.
    bank=29.-.42*(x+68)+1.6*np.sin(x*.13)
    t+=.62*below(z,bank,1.05)+.38*below(z,16.+.14*x+2.*np.sin(x*.09),1.2)
    for j in range(11):
        root=-65.+2.75*j
        ht=18.5+8.3*np.sin(j*1.87)+4.3*np.cos(j*3.41)
        v=(z-19.)/ht
        bend=4.+3.4*np.sin(j*1.51)
        stem=root+bend*v*v+1.1*v
        t+=.51*np.exp(-((x-stem)/.46)**2)*ease((1.-v)*18.)*ease(v*12.)
        a=(z-(19.+.86*ht))/(.18*ht)
        center=root+bend*(.86+.18*a)**2+.86+.18*a
        plume=np.exp(-((x-center)/(.54+.70*ease(1.-np.abs(a))))**2)
        t+=.62*plume*ease((1.-np.abs(a))*3.2)
    for cx,cz,size,tip in [(16,101,1.16,.35),(32,96,.78,-.4),(38,108,.55,.24)]:
        q=(x-cx)/size
        dz=(z-cz)/size
        l=np.abs(q)
        arc=2.6*np.sin(np.minimum(l/6.,1.)*2.65)+tip*q
        shape=.32+.71*(1.-np.minimum(l/6.,1.))+.14*np.sin(2*l)
        t+=.84*np.exp(-((dz-arc)/shape)**2)*ease((6.4-l)*3.)
        t+=.46*np.exp(-(q/.73)**2-((dz+.72)/1.32)**2)
    # Relief cuts read as gullies on sloping faces, not a screen-wide noise field.
    rock=np.zeros_like(t)
    for j in range(19):
        start=-70.+8.2*j
        cut=start+.42*(mid-z)+1.3*np.sin((z+j)*.19)
        rock+=np.exp(-((x-cut)/.50)**2)
    t-=.16*rock*below(z,mid,2.)*(1.-below(z,front+1.6,2.))
    grove=np.zeros_like(t)
    for j in range(31):
        cx=-55.+3.5*j
        root=ridge(np.array(cx),[(-75,43.9),(-45,47),(-16,45),(18,48),(48,45),(75,44)])
        h=1.7+1.9*(.5+.5*np.cos(j*2.33))
        v=(z-root)/h
        width=.17+1.06*np.clip(1.-v,0.,1.)
        grove=np.maximum(grove,ease((width-np.abs(x-cx))/.53)*ease((1.-v)*8.)*ease(v*6.))
    t+=.31*grove
    # Lone two-sail estuary lugger; curved sails, real mast gap, hull and its
    # broken reflection stay in the relief. This is an authored silhouette.
    xx=x-18.; ww=z-36.4
    hull=ease((1.15-np.abs(ww+.62-.017*xx**2))/.56)*ease((8.8-np.abs(xx))/.85)
    rising=ease((ww-1.18)/.48)*ease((13.35-ww)/.76)
    left=ease((-1.52-xx)/.48)*ease((xx+7.61-.480*ww-.18*np.sin(ww*.39))/.47)
    right=ease((xx-.18)/.42)*ease((6.69-.475*ww-xx+.38*np.sin(ww*.26))/.46)
    mast=np.exp(-((xx+.66)/.385)**2)*ease((ww+.1)/.43)*ease((14.-ww)/.57)
    t+=1.16*hull+.94*rising*left
    t-=.28*rising*right
    t+=.94*mast
    for j in range(4):
        t+=.23*np.exp(-((ww+2.45+j*1.2+.12*np.sin(xx))/.29)**2-(xx/(6.1-.99*j))**4)
    return np.clip(t,.47,2.90)
