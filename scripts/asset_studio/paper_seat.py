"""Initial parametric paper-cord saddle; all design units mm."""
from math import pi
import numpy as np
from ocellus import Batch
from isola import sweepyarn
X=202.;Y=153.;Z=408.5;NX=80;NY=62
def saddle(x,y):
    return Z+7.23*(x/X)**2+5.21*(y/Y)**2+.57*np.sin((x+y)*.021)*np.cos(y*.015)
def weave(mats):
    for warp in [True,False]:
        side,run,count,other=(X,Y,NX,NY) if warp else (Y,X,NY,NX)
        xx=np.linspace(-side+11,side-11,count);jj=np.linspace(-run+11,run-11,other);pitch=jj[1]-jj[0]
        for lo in range(0,count,10):
            batch=Batch()
            for j in range(lo,min(lo+10,count)):
                v=xx[j];t=np.linspace(-run-3.,run+3.,8*other);fade=np.clip((run+3.-abs(t))/11.,0,1)
                x,y=(np.full(len(t),v),t) if warp else (t,np.full(len(t),v))
                z=saddle(x,y)+1.92*np.tanh(3.2*np.cos(pi*(j+(t-jj[0])/pitch)))/np.tanh(3.2)*fade*(1 if warp else -1)
                tips=[]
                for s in [-1,1]:
                    u=np.linspace(0,pi*.85,19)
                    a=s*(run+3.+8.35*np.sin(u));q=saddle(v,s*(run+3.)) if warp else saddle(s*(run+3.),v)
                    h=q-10.1*(1.-np.cos(u))
                    tips.append(np.c_[np.full(len(u),v),a,h] if warp else np.c_[a,np.full(len(u),v),h])
                points=np.vstack([tips[0][:0:-1],np.c_[x,y,z],tips[1][1:]])
                i=min(j,count-1-j);color=1 if i in [3,4,9] else (2 if i%9==0 else 0)
                cut=len(batch.mi);sweepyarn(batch,points,np.full(len(points),1.25));batch.mi[cut:]=[color]*(len(batch.mi)-cut)
            batch.finish('Paper cord '+('warp' if warp else 'weft')+' bundle '+str(lo),mats)
