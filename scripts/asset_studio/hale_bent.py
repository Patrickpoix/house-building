"""Original oval bent-strip tray: arclength seam with real feathered lap, not a museum copy."""
from math import pi,cos,sin
import numpy as np
from lune import surface
from camera_finish import material
from hide import lattice
from lute_wood import strips
A=184.5;B=110.5;LAZY=71.0
def parameter():
    phase=np.linspace(-pi/2,3*pi/2,4201);ellipse=np.c_[A*np.cos(phase),B*np.sin(phase)]
    arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(ellipse,axis=0),axis=1))]
    return ellipse,phase,arc
ELL,PHASE,ARC=parameter();L=float(ARC[-1])
def frame(s):
    t=np.interp(np.asarray(s)%L,ARC,PHASE)
    n=np.stack([B*np.cos(t),A*np.sin(t)],axis=-1);n/=np.linalg.norm(n,axis=-1)[...,None]
    xy=np.stack([A*np.cos(t),B*np.sin(t)],axis=-1)
    return xy,n
def bend_wall(mat):
    # The one continuous strip is thicker in the untouched region. Complementary
    # radial surfaces share a designed clearance through the lap, feathering the
    # outer finger edge rather than floating a decal above a complete wall.
    n=64;z=np.linspace(1.88,43.55,n);q=(z-z[0])/(z[-1]-z[0]);base=np.r_[np.linspace(0.,L-2.9,656,endpoint=False),np.linspace(L-2.9,L,14,endpoint=False)];frac=np.linspace(0.,1.,88)
    tip=39.+25.8*np.exp(-((q-.24)/.16)**4)+19.8*np.exp(-((q-.73)/.16)**4)
    S=np.vstack((np.broadcast_to(base[:,None],(len(base),len(q))),L+frac[:,None]*tip[None,:]));x,norm=frame(S)
    height=np.broadcast_to(z,S.shape).copy();phase=2*pi*S/L
    bow=.23*np.sin(2*phase+.15)*np.sin(pi*q)+.15*np.sin(3*phase-.72)*np.sin(pi*q)**2
    outer=.5+1.62*q+.11*np.sin(phase)*q*q+bow
    inner=-2.54+1.59*q-.06*np.sin(phase)*q*q+bow
    # Underlap present in s=[0,tip]; over-lap s=[L,L+tip]. They occupy opposite
    # portions of the original section, with no coincidence at the join.
    start=np.clip(1.-S/tip[None,:],0.,1.);first=1.-start
    tail=np.clip((S-L)/tip[None,:],0.,1.)
    low=inner.copy();high=outer.copy()
    high-=2.38*start+.43*np.clip(S/tip[None,:],0.,1.)*np.clip((tip[None,:]+5.-S)/5.,0.,1.)
    overl=S>=L;low[overl]=(outer-2.38*(1-tail)-.43*tail+.22)[overl]
    taper=np.maximum(0.,(S-(L+tip[None,:]-13.))/13.)
    high-=.06*taper
    verts=[];faces=[];uv=[];idx=np.arange(S.size).reshape(S.shape)
    jstep=float(L+tip.max())
    for Y in (high,low):
        P=np.concatenate([x+Y[:,:,None]*norm,height[:,:,None]],axis=2)
        verts.extend((P*.001).reshape(-1,3).tolist())
    offset=S.size;rim={}
    def f(poly):
        faces.extend([poly,[v+offset for v in reversed(poly)]])
        for ids in [poly,poly[::-1]]:
            for j in ids:
                k,i=divmod(j,n);uv.append((S[k,i]/jstep,q[i]))
        for a,b in zip(poly,poly[1:]+poly[:1]):
            k=(min(a,b),max(a,b))
            if k in rim:del rim[k]
            else:rim[k]=(a,b)
    for i in range(len(S)-1):
        for j in range(n-1):f([idx[i,j],idx[i+1,j],idx[i+1,j+1],idx[i,j+1]])
    for aa,bb in rim.values():
        faces.append([bb,aa,aa+offset,bb+offset])
        ka,ja=divmod(aa,n);kb,jb=divmod(bb,n);d=float(np.linalg.norm(np.array(verts[aa])-verts[bb]))*1000./39.
        uv.extend([(d,1.),(0.,1.),(0.,0.),(d,0.)])
    return surface('Continuous bent maple strip with two swallowtabs',verts,faces,uv,mat)
def sugar_maple(out):
    # Maple has fine, diffuse pores, not the coarse earlywood rows of the ash on
    # the companion lamp. Three tones follow the grain; curl is deliberately subdued.
    rng=np.random.default_rng(128);w=(np.arange(2048,dtype=np.float32)+.5)/2048;u=w[None,:];v=w[:,None]
    fine=lattice(rng,625);grain=strips(rng,384,529);cloud=lattice(rng,26)
    fuzz=np.cos(2*pi*(61*v+.49*np.cos(3.9*u)+.16*cloud))
    rgb=(1.+.14*grain+.048*fine+.061*cloud+.016*fuzz)[...,None]*np.array([.651,.461,.278],np.float32)
    return material(out,'Oiled flame maple flowing grain',rgb,.493+.042*cloud+.013*fine,.0124*grain+.0068*fuzz+.0033*fine,113.)

def floor_maple(out):
    rng=np.random.default_rng(9013);n=2048;t=(np.arange(n,dtype=np.float32)+.5)/n;u=t[None,:];v=t[:,None]
    air=lattice(rng,564);cloud=lattice(rng,27)
    # Plank fibres follow the major axis of the tray rather than the wrapped rim's
    # curved UV chart. Keep relief on the floor far subtler than on a cut edge.
    y=v+.016*np.sin(5.3*u+.4)+.006*np.sin(12.2*u)+.0063*cloud
    a=.51*np.sin(2*pi*(36*y+.27*np.sin(9*u+.4)))
    b=.28*np.sin(2*pi*(68*y+.14*np.cos(16*u)))+.19*np.cos(2*pi*(289*y+.22*air))
    g=(a+b)*(.69+.25*np.cos(2*pi*(2*u-.098*np.sin(8*v))))
    cloud=.71*cloud+.30*np.sin(2*pi*(.43*u+v+.16))
    pores=np.maximum(0.,np.sin(2*pi*(310*y+.7*air)))**10
    tint=(1.+.076*g+.043*cloud-.033*pores)
    return material(out,'Quiet long-grained maple bottom',tint[...,None]*np.array([.638,.433,.254]),
        .531+.027*g+.014*air,.0023*g-.0026*pores+.0016*air+.0012*cloud,199.)
