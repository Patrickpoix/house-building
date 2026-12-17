"""Original pen finishes. Engraving is a normal/roughness detail; slit and vent are modelled physically."""
import numpy as np
from camera_finish import material
from hide import lattice

def ebonite(out):
    rng=np.random.default_rng(33711);u=np.arange(2048,dtype=np.float32)/2048.
    a=u[None,:];b=u[:,None];haze=lattice(rng,17);speck=lattice(rng,620);fine=lattice(rng,237)
    flow=2*np.pi*(6.7*a+1.73*np.sin(2*np.pi*(a-b))+.44*np.sin(2*np.pi*(a+2*b))+.54*haze+.93*b)
    band=np.clip((np.cos(flow)+.08+.18*haze)*.88,0.,1.)**1.58
    dark=np.array([.061,.116,.127],np.float32);light=np.array([.175,.266,.274],np.float32)
    base=(dark+(light-dark)*band[...,None])*(1.+.062*haze+.025*speck)[...,None]
    return material(out,"Petrol rippled resin",base,.242+.041*fine+.035*band,.00083*speck+.00125*fine,38.)

def engraving(out):
    n=2048;rng=np.random.default_rng(3917);a=np.arange(n,dtype=np.float32)/n
    s=(a[None,:]-.02)*27.6/.96;y=(a[:,None]-.5)*12.
    ay=np.abs(y);haze=lattice(rng,34);frit=lattice(rng,744)
    def line(v,width):return np.exp(-(v/width)**2)
    # Two bowed contour ornaments and guilloche chevrons frame the real aperture.
    arch=2.91*np.sqrt(np.maximum(0.,1.-((s-12.2)/12.0)**2))
    trim=(line(ay-arch,.053)+.59*line(ay-arch+.20,.041))*((s>3.2)&(s<22.4))
    ring=line(np.hypot((s-13.20),y)-.93,.057)
    feather=np.zeros((n,n),np.float32)
    for k in range(5):
        centre=5.2+k*1.46+1.13*np.sin(ay/2.20)
        feather+=line(s-centre,.061)*np.clip((ay-.42)*3.,0.,1.)*np.clip((2.69-ay)*3.,0.,1.)
    mark=np.clip(trim+ring+feather,0.,1.)
    rgb=np.array([.871,.688,.391],np.float32)*(1.-.20*mark+.025*haze+.009*frit)[...,None]
    mat=material(out,"Chased pale gold",rgb,.233+.105*mark+.018*frit,-.012*mark+.0007*frit,23.)
    inp=mat.node_tree.nodes["Principled BSDF"].inputs;inp["Metallic"].default_value=1.;inp["Anisotropic"].default_value=.19
    return mat
