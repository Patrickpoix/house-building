"""Original growth-coordinate surface design for a pair of Pecten maximus valves, not a scan."""
from math import pi
import bpy
import numpy as np
from camera_finish import material
from hide import lattice

def smooth(x):x=np.clip(x,0.,1.);return x*x*(3.-2*x)
def rim(a,right=False):
    # Smooth polar contour: fan, auricle recess, similar dorsal ears. The small anterior
    # byssal notch is restricted to the right valve, not mirrored on all four corners.
    deg=np.rad2deg(np.abs(a));xx=np.array([0.,12.,25.,38.,52.,62.,68.,73.,76.,79.2,82.,85.,87.6,90.])
    yy=np.array([100.8,99.6,95.3,86.9,75.0,64.2,55.3,44.4,34.8,24.6,21.7,24.2,26.5,26.9])
    step=np.diff(xx);dv=np.diff(yy)/step;g=np.zeros(len(xx));i=np.where(dv[:-1]*dv[1:]>0)[0]
    g[i+1]=(2*dv[i]*dv[i+1])/(dv[i]+dv[i+1])
    k=np.clip(np.searchsorted(xx,deg,side="right")-1,0,len(xx)-2)
    h=xx[k+1]-xx[k];u=np.clip((deg-xx[k])/h,0.,1.);q=u*u
    r=(2*q*u-3*q+1)*yy[k]+(q*u-2*q+u)*h*g[k]+(-2*q*u+3*q)*yy[k+1]+(q*u-q)*h*g[k+1]
    lat=smooth((74.-deg)/10.)
    r+=lat*(.60*np.sin(3*a+.38)+.33*np.sin(7*a-.4))
    if right:r+=.56*lat-2.64*np.exp(-((np.rad2deg(a)-82.16)/1.66)**2)
    return r
def waves(a,t):
    span=np.deg2rad(71.7);k=(a+span)/(2*span)
    phase=16*k+.243+.065*np.sin(3.7*a+.38)+.031*np.sin(3*t+4.3*a)
    return 2*pi*phase
def stria_phase(a,t):
    # Production is not constant through a season; let several fine growth lines drift or fade
    # together without breaking the gross radial ribs or synchronising the two valves.
    n=100.-9.6*np.sin(a)**2
    return 2*pi*(n*(3.68*t+.67*t*t)+1.42*np.sin(2.4*a+.27)+.16*np.sin(23*t+6*a)+.073*np.cos(141*t-7*a))
def fine_normals(mat,out,right):
    image_node=next(q for q in mat.node_tree.nodes if q.type=='TEX_IMAGE' and q.image and q.image.name.endswith('_Normal'))
    im=image_node.image;N=4096;im.scale(N,N);pixels=np.ones((N,N,4),np.float32);a=((np.arange(N,dtype=np.float32)+.5)[None,:]/N-.5)*pi
    for j in range(0,N,96):
        stop=min(j+96,N);t=((np.arange(j,stop,dtype=np.float32)+.5)/N)[:,None];phase=stria_phase(a,t);s=np.sin(phase)
        active=smooth((76.-abs(np.rad2deg(a)))/14.)*smooth((t-.045)/.14)
        fade=.72+.16*np.sin(19*t+6*a)+.12*np.cos(46*t-13*a)
        # Outward accumulation ledge is sharper than the retreating face; subtle, not saw teeth.
        dy=(.20*np.cos(phase)+.064*np.cos(2*phase-.82))*active*fade*(.87 if right else 1.)
        d2=.056*np.cos(2*pi*(138*t+.18*np.sin(8*a)))+.037*np.sin(17*waves(a,t)+.47*np.cos(13*t))
        dx=.039*np.cos(11*waves(a,t)+2.8*t)+.014*np.cos(91*a+54*t)
        v=np.stack((dx+np.zeros_like(s),-dy-d2,np.ones_like(s)),axis=-1)
        v/=np.linalg.norm(v,axis=-1,keepdims=True)
        pixels[j:stop,:,:3]=.5+.5*v
    im.pixels.foreach_set(pixels.ravel());file=out/'textures'/(im.name+'.png')
    im.filepath_raw=str(file);im.file_format="PNG";im.save();im.pack();im.filepath='//textures/'+file.name
    return mat
def pigment(out,right):
    n=2048;rng=np.random.default_rng(2714 if right else 9313);q=(np.arange(n,dtype=np.float32)+.5)/n
    a=(q[None,:]-.5)*pi;t=q[:,None];th=waves(a,t)
    cloud=lattice(rng,28);dust=lattice(rng,698);stone=lattice(rng,208)
    smudge=.3*cloud+.49*lattice(rng,57)+.24*lattice(rng,129);wet=np.clip(smudge-.12,0,1.)
    stain=.52*lattice(rng,12)+.30*lattice(rng,39)+.18*lattice(rng,146)
    lobes=.48+.52*np.tanh(2.3*(stain+.13*np.cos(4*th+.48*np.sin(15*t))+.30))
    fine=np.sin(2*pi*(143*t+.26*np.sin(4*a)+.15*np.sin(20*a)+.089*stone))
    lamella=np.clip((fine-.20)*1.25,0.,1.)**2
    rib=(.5+.5*np.cos(th))**1.31;hair=np.sin(7*th+.74*np.sin(3.2*t+2*a))
    # Blotches, unequal radial rays and growth interruptions vary independently.
    ray=(.5+.5*np.cos(1.29*th+.6*np.sin(4*t)+.67*cloud))**2.4
    broad=(.5+.5*np.sin(2*pi*(4.6*t+.19*np.sin(2*a+.2)+.052*cloud)))**1.28
    wear=np.clip((.20-t)*4.,0.,.73)
    if right:
        base=np.array([.814,.724,.558],np.float32);tint=np.array([.591,.417,.272],np.float32)
        shade=np.clip(.13*ray+.14*broad+.38*wet-.068*cloud,0,1)
    else:
        base=np.array([.490,.237,.193],np.float32);tint=np.array([.866,.658,.526],np.float32)
        shade=np.clip(.27*ray+(.15+.16*lobes)*broad+.17*wet+.11*cloud+.16*lobes+.26*wear,0.,.9)
    col=(base+(tint-base)*shade[...,None])*(1.+.051*stone+.028*dust+.037*lamella+.022*hair+.029*rib)[...,None]
    accretion=.5+.5*np.sin(stria_phase(a,t));take=smooth((74.-abs(np.rad2deg(a)))/16.)*smooth((t-.04)/.16)
    col*=(1.+.037*(accretion-.5)*take)[...,None]
    rough=.601+.041*(accretion-.5)*take+.071*stone+.043*lamella+.028*wet
    mat=material(out,"Ivory valve exterior" if right else "Russet valve exterior",
                  col,rough,.026*lamella+.0085*hair+.0045*dust+.009*stone,65.)
    return fine_normals(mat,out,right)
def lining(out):
    n=2048;rng=np.random.default_rng(832);s=(np.arange(n,dtype=np.float32)+.5)/n
    a=(s[None,:]-.5)*pi;t=s[:,None];r=t*rim(a)
    x=r*np.sin(a);y=r*np.cos(a);cloud=lattice(rng,28);f=lattice(rng,529)
    oval=((x-9.5+.072*(y-48.))/10.8)**2+((y-48.3)/7.0)**2
    scar=.5-.5*np.tanh((oval-1.)*10.);edge=np.exp(-((oval-1.)/.12)**2)
    body=np.array([.850,.799,.710],np.float32)*(1.+.034*cloud+.017*f-.049*scar+.021*edge)[...,None]
    return material(out,"Satin inner shell",body,.458+.039*cloud+.124*scar-.046*edge,.0027*f-.0095*scar+.0079*edge,74.)
