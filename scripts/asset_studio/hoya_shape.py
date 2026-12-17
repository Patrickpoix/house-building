"""Closed fleshy leaf and nested five-lobed waxflower corona; original morphology."""
from math import sin,cos,pi
import numpy as np
from ocellus import Batch,sweep
def unit(v):
    a=np.array(v,dtype=float);return a/np.linalg.norm(a)
def petalmesh(batch,origin,N,T,R,h,five,mi,ratio=1.):
    N=unit(N);T=unit(T-np.dot(T,N)*N);B=np.cross(N,T);V=[];F=[];U=[];mat=[]
    K=64;a=np.arange(K)*2*pi/K;ring=np.r_[np.linspace(.04,.94,13),.98,1.]
    # Lobes are actual outlines, each with a subtle wedge and fine raised midridge.
    profile=(.634+.366*(.5+.5*np.cos(five*a))**1.82) if five else np.ones(K)
    x=np.cos(a);y=np.sin(a)
    for sgn in [-1,1]:
        for u in ring:
            curve=(.29*(u-.49)**2+.24*np.cos(five*a)*u**2)*h if five else 0.
            z=h*(.43*np.exp(-u*u*4.2)+.20*u*u)+curve+sgn*h*(.2+.35*(1-u)**.66)
            V.extend(origin+(u*R*ratio*profile*x)[:,None]*T+(u*R*profile*y)[:,None]*B+np.broadcast_to(z,(K,))[:,None]*N)
    pairs=[];bottom=len(V);V.append(origin+N*.018*h);top=len(V);V.append(origin+N*.99*h);n=len(ring)*K
    for j in range(K):
        k=(j+1)%K;pairs.extend([([bottom,k,j],mi),([top,n+j,n+k],mi)])
    for i in range(len(ring)-1):
        for j in range(K):
            k=(j+1)%K;f=[i*K+j,i*K+k,(i+1)*K+k,(i+1)*K+j];pairs.extend([(f,mi),([n+n0 for n0 in f[::-1]],mi)])
    a=(len(ring)-1)*K
    for i in range(K):
        j=(i+1)%K;pairs.append(([a+i,a+j,a+j+n,a+i+n],mi))
    v=np.array(V);p=v-origin
    for face,group in pairs:F.append(face);mat.append(group);U.extend(np.c_[p[face]@T,p[face]@B]/(2.25*R)+.5)
    batch.record(v,F,mat,U)
def leaf(batch,origin,D,S,L,W,conv,ink):
    D=unit(D);S=unit(S-np.dot(S,D)*D);N=np.cross(D,S);V=[];K=30;F=[];U=[];MI=[]
    for t in np.linspace(.0,1.,38):
        w=(.09+.91*sin(pi*t)**.70)*(1.17-.32*t)*W/2.
        a=np.arange(K)*2*pi/K
        broad=1.+.052*sin(2*pi*(t+.21))
        ll=(sin(pi*t)*conv-.088*t*t*L)
        twist=.27*sin(2*pi*t)
        rY=S*cos(twist)+N*sin(twist);rZ=N*cos(twist)-S*sin(twist)
        h0=.31+.98*sin(pi*t)**.48;corr=.16*sin(9.*pi*t)
        V.extend(origin+L*t*D+ll*N+np.cos(a)[:,None]*w*broad*rY+(np.sin(a)*h0+corr*np.cos(3*a))[:,None]*rZ)
    Q=len(V)//K
    for i in range(Q-1):
        for j in range(K):
            k=(j+1)%K;F.append([i*K+j,i*K+k,(i+1)*K+k,(i+1)*K+j])
            val=0 if sin(2*pi*(j+.5)/K)>.0 else 1
            U.extend([(i/(Q-1),.5+.5*cos(2*pi*j/K)),(i/(Q-1),.5+.5*cos(2*pi*k/K)),
                      ((i+1)/(Q-1),.5+.5*cos(2*pi*k/K)),((i+1)/(Q-1),.5+.5*cos(2*pi*j/K))]);MI.append(ink+val)
    for i,rev in [(0,True),(Q-1,False)]:
        c=len(V);V.append(np.mean(np.array(V)[i*K:(i+1)*K],axis=0))
        for j in range(K):
            h=(j+1)%K;f=[c,i*K+j,i*K+h];F.append(f[::-1] if rev else f);MI.append(ink)
            U.extend([(.5,.5) if k==c else (.5+.46*cos(2*pi*(k%K)/K),.5+.46*sin(2*pi*(k%K)/K)) for k in F[-1]])
    return batch.record(V,F,MI,U)
