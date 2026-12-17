"""Sewn fingerback welts, small actual stitches and rolled hand openings; all dimensions mm."""
from math import pi,cos,sin
import numpy as np
from mathutils import Vector
from ocellus import Batch
from isola import sweepyarn
from fielder_field import guide,mid,KW
from glove_web import source_bvh
from worsted import plain
from lune import surface
def bound_loop(name,pts,radius,axis,mat):
    p=np.asarray(pts);v=[];f=[];uv=[];K=14
    ss=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(np.vstack([p,p[:1]]),axis=0),axis=1))]
    for i,x in enumerate(p):
        d=p[(i+1)%len(p)]-p[i-1];d/=np.linalg.norm(d);up=axis-d*np.dot(axis,d);up/=np.linalg.norm(up);side=np.cross(up,d)
        for a in np.arange(K)*2*pi/K:v.append(x+radius*(cos(a)*side+sin(a)*up))
        h=(i+1)%len(p)
        for j in range(K):
            z=(j+1)%K;f.append([i*K+j,i*K+z,h*K+z,h*K+j]);uv.extend([(ss[i]/78.,j/K),(ss[i]/78.,(j+1)/K),(ss[i+1]/78.,(j+1)/K),(ss[i+1]/78.,j/K)])
    return surface(name,(np.asarray(v)*.001).tolist(),f,uv,mat)
def seams(shell):
    skin=source_bvh(shell);wmat=plain('Burnished leather piping',(.151,.067,.029),.43);thread=plain('Pale waxed saddle thread',(.512,.377,.199),.52)
    def back(p):
        h,n,_,_=skin.ray_cast(Vector((float(p[0])*.001,float(p[1])*.001,-.025)),Vector((0,0,1)),.250)
        if h is None:return None
        no=np.asarray(n[:]);no/=np.linalg.norm(no);return np.asarray(h[:])*1000,no
    def stream(i,t,side,fac):
        p=guide(i,t);dv=guide(i,np.minimum(1.01,t+.001))-guide(i,np.maximum(-.01,t-.001));dv/=np.linalg.norm(dv)
        n=np.array([-dv[1],dv[0]]);a,b=KW[i];r=a+(b-a)*t
        return p+side*n*r*fac,dv,n,r
    for i in range(5):
        root=.13 if i==0 else .20;w=Batch();th=Batch()
        for fac,kind in [(.66,'welt'),(.53,'stitch')]:
            xy=[]
            for t in np.linspace(root,1.,76):xy.append(stream(i,t,1.,fac)[0])
            p,dv,n,r=stream(i,1.,0,fac)
            for a in np.linspace(0,pi,27)[1:-1]:xy.append(p+r*fac*(n*cos(a)+dv*sin(a)))
            for t in np.linspace(1.,root,76):xy.append(stream(i,t,-1.,fac)[0])
            aa=[back(z) for z in xy]
            # A stitched pad should follow real leather, not bridge an open hand-back cutout.
            valid=[j for j,item in enumerate(aa) if item is not None]
            if len(valid)!=len(xy):raise ValueError(('fingerback path outside hide',i,len(xy)-len(valid)))
            a=np.array([x[0] for x in aa]);no=np.array([x[1] for x in aa])
            if kind=='welt':
                pp=a+no*.19;rads=.59+.18*np.sin(np.linspace(0,pi,len(a)))**.4;sweepyarn(w,pp,rads)
            else:
                seg=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))]
                for s in np.arange(.9,seg[-1]-3.1,4.22):
                    phi=np.linspace(0,1.,9);station=s+2.72*phi;pts=np.array([np.interp(station,seg,a[:,j]) for j in range(3)]).T
                    normals=np.array([np.interp(station,seg,no[:,j]) for j in range(3)]).T;normals/=np.linalg.norm(normals,axis=1)[:,None]
                    pp=pts+normals*(-.20+.45*np.sin(pi*phi))[:,None]
                    sweepyarn(th,pp,np.full(len(pp),.157))
        w.finish('Rolled pad welt '+str(i+1),[wmat]);th.finish('Saddle stitches '+str(i+1),[thread])
    # Back aperture is cut into the actual hull. Follow its exterior edge, not a flat decal.
    pts=[]
    for a in np.linspace(0,2*pi,221)[:-1]:
        def around(t):
            y=40.+24.5*t*sin(a);x=3.8-.12*(y-41)+33.5*t*cos(a);return (x,y)
        lo=.88;hi=1.15
        for _ in range(13):
            t=(lo+hi)*.5;x,y=around(t);h=back((x,y))
            if h is not None and h[0][2]<mid(x,y)-7.0:hi=t
            else:lo=t
        x,y=around(hi+.018);h=back((x,y))
        if h is None or h[0][2]>mid(x,y)-6.0:raise ValueError('unseated cuff binding')
        pts.append(h[0]+np.array([0.,0.,-.16]))
    p=np.array(pts);p=(np.roll(p,1,axis=0)+p*2.+np.roll(p,-1,axis=0))*.25
    bound_loop('Hand-back rolled binding',p,1.14,np.array([0.,0.,1.]),wmat)
    p=[];cx=-3.;z0=mid(cx,1.1)+.87
    for a in np.linspace(0,2*pi,201)[:-1]:
        origin=Vector((cx*.001,.0011,z0*.001));d=Vector((cos(a),0,sin(a)))
        h=skin.ray_cast(origin,d,.095)[0]
        if h is None:raise ValueError(('wrist lining',a))
        out=skin.ray_cast(h+d*.000015,d,.038)[0]
        if out is None:raise ValueError(('wrist outer surface',a))
        v=(np.asarray(out[:])+np.asarray(h[:]))*500.;v[1]=-.46;p.append(v)
    bound_loop('Bound wrist lip',p,1.16,np.array([0.,1.,0.]),wmat)
