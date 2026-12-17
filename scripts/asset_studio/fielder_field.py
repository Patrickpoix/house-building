"""Original fielder's glove soft-shell study. Signed fields in millimetres, no external runtime."""
import numpy as np
from math import pi
# thumb, index, long, ring, little. Control polygons from wrist shell outward.
DIGITS=[
 [(-46,59),(-81,84),(-110,139),(-118,200)],
 [(-34,111),(-43,151),(-48,210),(-50,250)],
 [(-8,119),(-6,178),(-9,236),(-12,265)],
 [(18,116),(29,166),(31,219),(27,252)],
 [(43,99),(62,141),(72,188),(69,230)]]
KW=[(22.,16.2),(19.1,15.5),(18.5,16.0),(16.8,15.0),(17.0,14.5)]
def guide(i,t):
    p=np.array(DIGITS[i],float);t=np.asarray(t);k=1.-t
    return k[...,None]**3*p[0]+3*(k*k*t)[...,None]*p[1]+3*(k*t*t)[...,None]*p[2]+t[...,None]**3*p[3]
def mid(x,y):
    return 27.5-13.7*np.exp(-((x+15.)/46.)**2-((y-110.)/49.)**2)+3.1*np.exp(-((y-42.+.23*x)/16.)**2)+.00255*(x+2.)**2+.00118*np.maximum(y-115.,0.)**2+.00155*np.maximum(49.-y,0.)**2+.032*x
def smooth(a,b,k):
    h=np.maximum(k-np.abs(a-b),0)/k
    return np.minimum(a,b)-h*h*k*.25
def comps(x,y,inside=False):
    # Cache XY closest points separately from Z. All five stalls share the open palm void.
    cx=.10*np.clip(y-25.,-50.,95.)-1.;t=np.clip((y+29.)/145.,0.,1.);cy=-29.+t*145.
    rr=(42.+29.*np.sin(.87*pi*t/2.)**1.7)-(8.8 if inside else 0.)
    zz=(18.8+4.3*np.sin(pi*t))-(6.0 if inside else 0.)
    d=[((x-cx)**2+(y-cy)**2,rr,zz,mid(x,y)+(0.9 if inside else 0.))]
    for i in range(5):
        tlist=np.linspace(0.,.906 if inside else 1.,25)
        pts=guide(i,tlist);low=np.full(x.shape,1.e12);when=np.zeros(x.shape)
        for n in range(len(pts)-1):
            p,q=pts[n:n+2];dx=q-p;xx=x-p[0];yy=y-p[1];t=np.clip((xx*dx[0]+yy*dx[1])/np.dot(dx,dx),0,1)
            sq=(xx-t*dx[0])**2+(yy-t*dx[1])**2;best=sq<low
            low=np.where(best,sq,low);when=np.where(best,tlist[n]+t*(tlist[n+1]-tlist[n]),when)
        root,tip=KW[i];rad=root+(tip-root)*when-(6.4 if inside else 0.)
        rz=13.2+2.6*np.sin(pi*when)+(i==0)*1.8-(5.75 if inside else 0.)
        d.append((low,rad,rz,mid(x,y)+(.87 if inside else 0.)+(i==0)*3.2))
    return d
def layer(com,z):
    d=None
    for xy,rx,rz,h in com:
        q=(np.sqrt(xy/rx**2+(z-h)**2/rz**2)-1.)*rz
        d=q if d is None else smooth(d,q,3.6)
    return d
def cuff_open(x,y):
    # A contemporary dorsal hand-back opening. Preserve an uninterrupted
    # wrist band across its proximal side, rather than punching through the palm.
    return (np.sqrt(((x-3.8+.12*(y-41.))/33.5)**2+((y-40.)/24.5)**2)-1.)*24.5
def sample_field(step):
    ax=[np.arange(lo,hi,step,dtype=np.float32) for lo,hi in [(-150.139,98.),(-4.217,292.),(-7.371,145.)]]
    # Curvature of the exposed hand-back rim needs about twice the sampling of
    # the broad leather field. Split cells only over that real physical region.
    for k,(lo,hi) in enumerate([(-35.,42.),(14.,66.),(1.,44.)]):
        a=ax[k];extra=(a[:-1]+a[1:])*.5;ax[k]=np.sort(np.r_[a,extra[(extra>lo)&(extra<hi)]])
    x,y=np.meshgrid(ax[0],ax[1],indexing='ij');a=comps(x,y);b=comps(x,y,True)
    vol=np.empty((len(ax[0]),len(ax[1]),len(ax[2])),np.float32)
    rim=cuff_open(x,y);threshold=mid(x,y)-4.30
    for k,z in enumerate(ax[2]):
        solid=np.maximum(np.maximum(layer(a,z),-layer(b,z)),-y)
        vol[:,:,k]=-smooth(-solid,np.maximum(rim,z-threshold),.66)
    return ax,vol
CORNERS=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]],np.int32)
TETS=[[0,5,1,6],[0,1,2,6],[0,2,3,6],[0,3,7,6],[0,7,4,6],[0,4,5,6]]
def extract(ax,field):
    dims=field.shape;stride=np.array([dims[1]*dims[2],dims[2],1],np.int64);flat=field.reshape(-1)
    sg=field<0;sl=lambda a:tuple(slice(d,d+n-1) for d,n in zip(a,dims))
    inside=sg[sl(CORNERS[0])].copy();outside=~inside.copy()
    for v in CORNERS[1:]:side=sg[sl(v)];inside|=side;outside|=~side
    starts=np.argwhere(inside&outside)@stride;corner=starts[:,None]+(CORNERS@stride)[None,:];chunk=[]
    for tet in TETS:
        ix=corner[:,tet];mask=(flat[ix]<0)@np.array([1,2,4,8]);L=len(flat)
        for flag in range(1,15):
            lo=[j for j in range(4) if flag&(1<<j)];hi=[j for j in range(4) if j not in lo];it=ix[mask==flag]
            if not len(it):continue
            if len(lo)==2:
                aa,bb=lo;cc,dd=hi;es=[(aa,cc),(aa,dd),(bb,dd),(bb,cc)];fs=[[0,1,2],[0,2,3]]
            else:
                point,rest=(lo[0],hi) if len(lo)==1 else (hi[0],lo);es=[(point,j) for j in rest];fs=[[0,1,2]]
            ids=np.stack([np.minimum(it[:,a],it[:,b])*L+np.maximum(it[:,a],it[:,b]) for a,b in es],axis=1)
            for f in fs:chunk.append(ids[:,f])
    keys,inv=np.unique(np.concatenate(chunk).ravel(),return_inverse=True);f=inv.reshape(-1,3)
    lo=keys//len(flat);hi=keys%len(flat);frac=flat[lo]/(flat[lo]-flat[hi])
    xx=np.stack(np.unravel_index(lo,dims),axis=1);yy=np.stack(np.unravel_index(hi,dims),axis=1)
    gi=xx+(yy-xx)*frac[:,None];pts=np.column_stack([a[xx[:,j]]+(a[yy[:,j]]-a[xx[:,j]])*frac for j,a in enumerate(ax)])
    gx,gy,gz=np.gradient(field,*ax);center=np.rint(gi[f].mean(axis=1)).astype(int);sel=tuple(center.T)
    nor=np.cross(pts[f[:,1]]-pts[f[:,0]],pts[f[:,2]]-pts[f[:,0]]);grad=np.column_stack([gx[sel],gy[sel],gz[sel]]);bad=np.einsum('ij,ij->i',nor,grad)<0
    f[bad]=f[bad][:,[0,2,1]]
    return pts,f
