"""Low-stretch pattern UVs for rectangular and annular panels, no solver dependency."""
from math import pi
import numpy as np


def unroll(xyz,uv,steps=8,loop=False):
    # Alternate locally rigid flattening and a free-edge least-squares integration.
    # Mirror at boundaries to use a cosine Poisson solve with just NumPy.
    h,w=uv.shape[:2]
    count=h if loop else 2*h
    lam=4.-2.*np.cos(2*pi*np.arange(count)[:,None]/count)-2.*np.cos(pi*np.arange(w+1)[None,:]/w)
    lam[0,0]=1.
    step=np.diff(xyz,axis=1)
    run=np.diff(xyz,axis=0)
    gx=np.concatenate((step,step[:,-1:]),axis=1)
    gy=np.concatenate((run,xyz[:1]-xyz[-1:] if loop else run[-1:]),axis=0)
    a=np.linalg.norm(gx,axis=-1)
    b=np.sum(gx*gy,axis=-1)/a
    c=np.linalg.norm(np.cross(gx,gy),axis=-1)/a
    q=uv[...,0]+1j*uv[...,1]
    d=b-1j*c
    for _ in range(steps):
        direction=a*np.diff(q,axis=1,append=q[:,-1:])+d*np.diff(q,axis=0,append=q[:1] if loop else q[-1:])
        if not loop:
            direction[-1,-1]=1.
        direction/=np.maximum(1e-12,np.abs(direction))
        g=(a*direction)[:,:-1]
        k=(direction*d.conj())[:-1]
        rhs=np.zeros_like(q)
        if loop:
            end=direction[-1]*d[-1].conj()
            rhs[0]+=end
            rhs[-1]-=end
        rhs[:,1:]+=g
        rhs[:,:-1]-=g
        rhs[1:]+=k
        rhs[:-1]-=k
        for out,source in ((q.real,rhs.real),(q.imag,rhs.imag)):
            pair=np.concatenate((source,source[:,::-1]),axis=1)
            waves=np.fft.rfft2(pair if loop else np.concatenate((pair,pair[::-1]),axis=0))
            out[:]=np.fft.irfft2(waves/lam)[:h,:w]
    return np.stack((q.real,q.imag),axis=-1)
