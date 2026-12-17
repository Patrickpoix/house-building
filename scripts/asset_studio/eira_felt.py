"""Nonwoven felt color, fine loft and original compressed rim packing; units mm."""
from math import pi
import numpy as np
from hide import lattice
from lute_wood import strips
from camera_finish import material
from worsted import plain
def woolfelt(out,tone='oat'):
    n=2048;seed=4601 if tone=='oat' else 4551;rng=np.random.default_rng(seed);s=(np.arange(n,dtype=np.float32)+.5)/n;u=s[None,:];v=s[:,None]
    cloud=lattice(rng,87);fiber=lattice(rng,681);large=lattice(rng,23)
    fil=np.zeros((n,n),np.float32)
    for j,ang in enumerate(np.linspace(-pi*.49,pi*.49,9)):
        phi=2*pi*(np.cos(ang)*u+np.sin(ang)*v)*(201.+15*j)+.52*cloud+.21*large+2.5*j
        curl=.75*np.cos(2*pi*(8.1*u+13.8*v+j*.48))+.28*np.sin(2*pi*(5*v-9.6*u))
        strip=np.maximum(0.,np.cos(phi+curl))**13
        gate=np.clip((np.cos(2*pi*((41+j*.73)*u+(59.-j*3.)*v+.27*cloud))+ .24*large-.53)*1.8,0,1)
        fil=np.maximum(fil,strip*gate)
    c=1.+.060*large+.070*cloud+.095*fiber+.131*fil;d=.018*cloud+.012*fiber+.012*fil
    name='Oat felt, compacted wool' if tone=='oat' else 'Clay felt binding'
    rgb=np.array([.621,.534,.415] if tone=='oat' else [.371,.172,.102])
    m=material(out,name,c[...,None]*rgb,.779+.045*cloud-.072*fil,d,73.)
    b=m.node_tree.nodes['Principled BSDF'];b.inputs['Sheen Weight'].default_value=.18
    b.inputs['Sheen Tint'].default_value=(.682,.574,.425,1.);b.inputs['Sheen Roughness'].default_value=.64
    return m
def geodesic(theta,h,offset=0.):
    # Low creased superelliptical organizer with gently pulled-in corners.
    v=np.asarray(h)/152.;n=2.8+.35*(1.-v)
    r=1.+.028*np.sin(3*theta+.61)*v+.018*np.cos(5*theta+.4)*v**1.6-.087*v**5*np.cos(2*theta)**12
    T=lambda v,k:np.sign(v)*np.abs(v)**k
    x=T(np.cos(theta),2./n)*(100.+23.*v+offset)*r
    y=T(np.sin(theta),2./n)*(75.+20.*v+offset)*r
    z=h+.65*v*v*(np.cos(4*theta-.91)+.60*np.sin(3*theta+.6))
    return np.stack([x,y,z],axis=-1)
