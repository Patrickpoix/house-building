"""A single helical yarn, alternating knit/purl faces on a locally slumped, hollow rib cowl.
The yarn is a visual three-ply envelope. It does not simulate tension, warmth or fit."""
from math import pi
import numpy as np
W=96;COURSES=36;STEPS=40;SIDES=10

def unit(a):return a/np.maximum(1e-11,np.linalg.norm(a,axis=-1,keepdims=True))
def shade(a,v):
    # Entire underside and neck opening remain visible: no opaque support form in the asset.
    waist=np.sin(np.pi*v);drape=waist**2
    ex=111.+11.8*waist-7.5*v+3.3*np.cos(3*a+.74)+2.9*np.cos(2*a-3.0*v)
    ey=84.+16.0*waist-2.1*v+3.6*np.sin(3*a-.38+1.45*v)
    folds=drape*(7.2*np.cos(4*a-3.8*v)+4.8*np.sin(3*a+.54+3.9*v))
    # A local return at the front lip follows a circular meridian bend, not a flattened
    # height field. The upper courses keep their arc length as a short section turns out.
    beta=.0002+1.86*np.exp(-(1.-np.cos(a+1.79))/.47)
    q=np.clip((v-.65)/.35,0.,1.15);span=.35*(135.+12.*np.sin(2*a+.64)+7.8*np.cos(3*a+.74))
    roll=span*(1.-np.cos(beta*q))/beta
    x=(ex+folds+roll)*np.cos(a)+6.3*v*v
    y=(ey+.87*folds+roll)*np.sin(a)-4.1*v
    z=3.1+.91*(1.+np.sin(3*a-.60))+(135.+12.0*np.sin(2*a+.64)+7.8*np.cos(3*a+.74))*v
    z+=drape*(2.7*np.cos(2*a-6.*v)-4.1*np.sin(4*a+v))+span*(np.sin(beta*q)/beta-q)
    return np.stack((x,y,z),axis=-1)
def basis(a,v):
    da=shade(a+.00014,v)-shade(a-.00014,v)
    dz=shade(a,v+.00014)-shade(a,v-.00014)
    return unit(da),unit(dz),unit(np.cross(da,dz))
def strand():
    t=np.arange(W*COURSES*STEPS+1)/STEPS
    p=2*pi*t;u=t+.249*np.sin(2*p)+.023*np.sin(.32*t+.80*np.sin(t/W))+.009*np.sin(.092*t)
    # One course per full circuit; the last loop joins the finishing tail, not its own start.
    v=(t/W+.86*np.cos(p)+.031*np.sin(.19*t)+.016*np.cos(.085*t))/COURSES
    a=2*pi*u/W
    _,up,n=basis(a,v);base=shade(a,v)
    rib=np.tanh(2.6*np.cos(2*pi*(t-.25)/4.))
    protrude=1.35*np.cos(2*p)*rib+1.77*rib+.042*np.sin(p)*np.cos(2*pi*t/24.)
    softness=.07*np.sin(.79*a+1.94*v)+.05*np.sin(.21*t)
    path=base+(protrude+softness)[:,None]*n
    return path,n,v,t

def contacts(path,r0,dirs=None):
    N=len(path);sp=STEPS
    # An equal-stride textile topology bounds the candidate search to nearby courses/wales.
    # Within one yarn, exclude the immediately adjacent continuous arc (quarter stitch or less).
    offsets=np.unique(np.r_[np.arange(sp//3,2*sp+2),W*sp+np.arange(-2*sp,2*sp+1),2*W*sp+np.arange(-sp,sp+1)])
    dist=np.full(N,np.inf);near=np.zeros(N,np.int32)
    caps=np.broadcast_to(r0[:,None],(N,SIDES)).copy() if dirs is not None else None
    for k in offsets:
        d=path[k:]-path[:-k];q=(d*d).sum(axis=1)
        ii=np.where(q<dist[:-k])[0];dist[ii]=q[ii];near[ii]=ii+k
        ii=np.where(q<dist[k:])[0];dist[ii+k]=q[ii];near[ii+k]=ii
        if dirs is None:continue
        ii=np.where(q<((r0[:-k]+r0[k:]+.07)**2))[0]
        if not len(ii):continue
        for ids,delta in [(ii,d[ii]),(ii+k,-d[ii])]:
            facing=np.einsum('nsi,ni->ns',dirs[ids],delta)
            border=q[ii,None]*.5/np.maximum(.000001,facing)-.012
            caps[ids]=np.minimum(caps[ids],np.where(facing>0.,border,np.inf))
    return np.sqrt(dist),near,caps

def drawrings():
    path,n,v,t=strand();npts=len(t)
    tan=unit(np.gradient(path,axis=0));b=unit(np.cross(tan,n));nr=unit(np.cross(b,tan))
    alpha=2*pi*np.arange(SIDES)/SIDES
    dr=nr[:,None,:]*np.cos(alpha)[None,:,None]+b[:,None,:]*np.sin(alpha)[None,:,None]
    # dr x tangent is chosen to wind outward when the ring connects to the next sample.
    # A heathered spun envelope carries an actual slight three-ply silhouette.
    arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    rr=.86+.035*np.sin(t*.039)+.016*np.sin(.43*t)
    dist,near,cap=contacts(path,rr,dr)
    ply=1.-.114*(.5+.5*np.cos(3*alpha[None,:]-2*pi*arc[:,None]/3.44))**1.75
    radius=np.minimum(rr[:,None]*ply,cap)
    # Smooth inward only. Geometry cannot grow back into a neighbouring strand.
    for _ in range(2):
        sm=.22*np.roll(radius,1,axis=0)+.56*radius+.22*np.roll(radius,-1,axis=0)
        radius[1:-1]=np.minimum(radius[1:-1],sm[1:-1])
    if np.min(radius)<=.135:raise ValueError(("unresolved crossed centre lines",float(np.min(radius))))
    rings=path[:,None,:]+dr*radius[:,:,None]
    stats=dict(centerline_samples=len(path),stitches=W*COURSES,turns=COURSES,wales=W,
           length_m=round(float(arc[-1]/1000),4),min_nonlocal_sample_mm=float(dist.min()),
           low_centerline_percentiles=np.percentile(dist,[.1,1,10,50]).tolist(),
           flattened_rings=int(np.any(radius<rr[:,None]*ply-.015,axis=1).sum()),
           min_envelope_radius_mm=float(radius.min()))
    return rings,arc,path,n,v,t,stats

if __name__=="__main__":
 p,n,v,t=strand();d,idx,_=contacts(p,np.ones(len(p))*.86)
 for score in np.argsort(d)[:5]:print("NEAREST",round(float(d[score]),4),float(t[score]),float(t[idx[score]]))
 print("PERCENTILES",np.percentile(d,[0,.1,1,10,50,100]))
