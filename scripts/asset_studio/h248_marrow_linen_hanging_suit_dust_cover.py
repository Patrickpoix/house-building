"""H248 Marrow Linen: original in-closet hanging suit dust cover.
Functional references, not copied commercial patterns:
https://www.ikea.com/jp/en/p/paerkla-clothes-cover-30601104/
https://www.thelaundress.com/blogs/tips/tips-tricks-for-seasonal-storage
A breathable gusseted canvas dust cover with a small hanger port, sewn hem,
true central zipper and an open upper section. No travel handles or case.
Closet rail, wooden hanger context and suiting appear only in studio pictures.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re
import sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

ASSET="H248";STEM="h248-marrow-linen-hanging-suit-dust-cover";M=.001;TAU=math.tau
def stack(*a):return np.stack(np.broadcast_arrays(*a),axis=-1)
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1.e-10)
def S(t):t=np.clip(t,0.,1.);return t*t*(3.-2.*t)

def cubic(x,k,p):
    k=np.asarray(k);p=np.asarray(p);d=np.diff(p)/np.diff(k)
    slopes=np.r_[d[0],np.where(d[:-1]*d[1:]<=0,0.,.5*(d[:-1]+d[1:])),d[-1]]
    i=np.clip(np.searchsorted(k,x)-1,0,len(k)-2);h=k[i+1]-k[i];t=np.clip((x-k[i])/h,0.,1.)
    return ((2*t**3-3*t*t+1)*p[i]+(t**3-2*t*t+t)*h*slopes[i]+
            (-2*t**3+3*t*t)*p[i+1]+(t**3-t*t)*h*slopes[i+1])

def vol(v,f):
    s=0.
    for n in set(map(len,f)):
        a=np.asarray([x for x in f if len(x)==n])
        for j in range(1,n-1):s+=np.einsum("ij,ij->",v[a[:,0]],np.cross(v[a[:,j]],v[a[:,j+1]]))
    return float(s/6.)

def data(v,f):
    v=np.asarray(v,float);f=list(map(tuple,f))
    return v,f if vol(v,f)>0. else [p[::-1] for p in f]

def concat(parts):
    v=[];f=[]
    for a,b in parts:
        n=len(v);v.extend(a.tolist());f.extend(tuple(n+j for j in q) for q in b)
    return data(v,f)

def rows(a,b,n):return [(a+i,b+i,b+(i+1)%n,a+(i+1)%n) for i in range(n)]
def shape_plate(x0,x1,W,z,h,Holes,steps=331,n=29):
    knots=[]
    for cx,a,b,p in Holes:
        knots.extend([cx-a,cx-a+.074,cx-a+.20,cx-a+.44,cx-a+.76,cx-a+1.12,cx,
                      cx+a-1.12,cx+a-.76,cx+a-.44,cx+a-.20,cx+a-.074,cx+a])
    x=np.unique(np.r_[np.linspace(x0,x1,steps),knots])
    xx,xu=np.indices((len(x),n))
    q=(1.-np.cos(np.linspace(0.,np.pi,n)))*.5
    interior=np.zeros(x.shape)
    for cx,a,b,p in Holes:
        s=abs(x-cx)/a
        interior=np.maximum(interior,b*np.maximum(0.,1.-s**p)**(1./p))
        interior[abs(x-(cx-a))<1.e-10]=0.
        interior[abs(x-(cx+a))<1.e-10]=0.
    pos=[]
    f=[];coords=[]
    indices={}
    def put(key,P,u):
        if key not in indices:
            indices[key]=len(pos);pos.append(P);coords.append(u)
        return indices[key]
    I={}
    for side in (-1,1):
        grid=side*(interior[:,None]*(1.-q[None,:])+W(x)[:,None]*q[None,:])
        for j in (-1,1):
            p=stack(np.broadcast_to(x[:,None],grid.shape),grid,z(x[:,None],grid)+j*h(x[:,None],grid))
            a=np.zeros(grid.shape,dtype=np.int32)
            for u in range(len(x)):
                for t in range(n):
                    vv=p[u,t]
                    sid=0 if t==0 and interior[u]<1.e-8 else side
                    a[u,t]=put((j,sid,u,t),tuple(vv),(vv[0]/21.+.5,vv[1]/14.+.5))
            I[side,j]=a
            for u in range(len(x)-1):
                for t in range(n-1):
                    Q=(a[u,t],a[u+1,t],a[u+1,t+1],a[u,t+1])
                    f.append(Q if j*side>0 else Q[::-1])
    for side in (-1,1):
        F=I[side,1];B=I[side,-1]
        for i in range(len(x)-1):
            p=(int(F[i,-1]),int(B[i,-1]),int(B[i+1,-1]),int(F[i+1,-1]))
            f.append(p if side<0 else p[::-1])
    for j in (0,len(x)-1):
        front=list(I[-1,1][j,::-1])+list(I[1,1][j,1:]);back=list(I[-1,-1][j,::-1])+list(I[1,-1][j,1:])
        for i in range(len(front)-1):
            f0=(back[i],back[i+1],front[i+1],front[i])
            f.append(f0[::-1] if j==0 else f0)
    for cx,w,b,power in Holes:
        sl=np.flatnonzero((x>=cx-w-1.e-10)&(x<=cx+w+1.e-10))
        if len(sl)<4:raise ValueError("Not enough aperture stations")
        ids=[(1,i) for i in sl]+[(-1,i) for i in sl[-2:0:-1]]
        F=[int(I[s,1][i,0]) for s,i in ids]
        B=[int(I[s,-1][i,0]) for s,i in ids]
        FF=[np.array(pos[i]) for i in F];BB=[np.array(pos[i]) for i in B]
        loops=[F]
        # A controlled small deburr chamfer on both sides, away from the
        # middle of the hole. The bore itself is a true opening.
        for j,(u,t) in enumerate(((.966,.17),(.951,.36),(.951,.63),(.969,.84))):
            cur=[]
            for i,(top,bot) in enumerate(zip(FF,BB)):
                R=top*(1.-t)+bot*t
                # Keep the X endpoints persistent from face to wall so adjacent
                # dense samples on the aperture's major axis do not fold.
                R[0]=cx+u*(R[0]-cx);R[1]*=u
                cur.append(put(("bore",cx,j,i),tuple(R),(R[0]/21.+.5,R[1]/14.+.5)))
            loops.append(cur)
        loops.append(B)
        for U,V in zip(loops,loops[1:]):
            for i in range(len(U)):
                j=(i+1)%len(U)
                f.append((V[i],V[j],U[j],U[i]))
    v,f=data(np.asarray(pos),f)
    return v,f,np.asarray(coords)

def shape_plate(x0,x1,W,z,h,Holes,steps=331,n=29):
    knots=[]
    for cx,a,b,p in Holes:
        knots.extend([cx-a,cx-a+.074,cx-a+.20,cx-a+.44,cx-a+.76,cx-a+1.12,cx,
                      cx+a-1.12,cx+a-.76,cx+a-.44,cx+a-.20,cx+a-.074,cx+a])
    x=np.unique(np.r_[np.linspace(x0,x1,steps),knots])
    xx,xu=np.indices((len(x),n))
    q=(1.-np.cos(np.linspace(0.,np.pi,n)))*.5
    interior=np.zeros(x.shape)
    for cx,a,b,p in Holes:
        s=abs(x-cx)/a
        interior=np.maximum(interior,b*np.maximum(0.,1.-s**p)**(1./p))
        interior[abs(x-(cx-a))<1.e-10]=0.
        interior[abs(x-(cx+a))<1.e-10]=0.
    pos=[]
    f=[];coords=[]
    indices={}
    def put(key,P,u):
        if key not in indices:
            indices[key]=len(pos);pos.append(P);coords.append(u)
        return indices[key]
    I={}
    for side in (-1,1):
        grid=side*(interior[:,None]*(1.-q[None,:])+W(x)[:,None]*q[None,:])
        for j in (-1,1):
            p=stack(np.broadcast_to(x[:,None],grid.shape),grid,z(x[:,None],grid)+j*h(x[:,None],grid))
            a=np.zeros(grid.shape,dtype=np.int32)
            for u in range(len(x)):
                for t in range(n):
                    vv=p[u,t]
                    sid=0 if t==0 and interior[u]<1.e-8 else side
                    a[u,t]=put((j,sid,u,t),tuple(vv),(vv[0]/21.+.5,vv[1]/14.+.5))
            I[side,j]=a
            for u in range(len(x)-1):
                for t in range(n-1):
                    Q=(a[u,t],a[u+1,t],a[u+1,t+1],a[u,t+1])
                    f.append(Q if j*side>0 else Q[::-1])
    for side in (-1,1):
        F=I[side,1];B=I[side,-1]
        for i in range(len(x)-1):
            p=(int(F[i,-1]),int(B[i,-1]),int(B[i+1,-1]),int(F[i+1,-1]))
            f.append(p if side<0 else p[::-1])
    for j in (0,len(x)-1):
        front=list(I[-1,1][j,::-1])+list(I[1,1][j,1:]);back=list(I[-1,-1][j,::-1])+list(I[1,-1][j,1:])
        for i in range(len(front)-1):
            f0=(back[i],back[i+1],front[i+1],front[i])
            f.append(f0[::-1] if j==0 else f0)
    for cx,w,b,power in Holes:
        sl=np.flatnonzero((x>=cx-w-1.e-10)&(x<=cx+w+1.e-10))
        if len(sl)<4:raise ValueError("Not enough aperture stations")
        ids=[(1,i) for i in sl]+[(-1,i) for i in sl[-2:0:-1]]
        F=[int(I[s,1][i,0]) for s,i in ids]
        B=[int(I[s,-1][i,0]) for s,i in ids]
        FF=[np.array(pos[i]) for i in F];BB=[np.array(pos[i]) for i in B]
        loops=[F]
        # A controlled small deburr chamfer on both sides, away from the
        # middle of the hole. The bore itself is a true opening.
        for j,(u,t) in enumerate(((.966,.17),(.951,.36),(.951,.63),(.969,.84))):
            cur=[]
            for i,(top,bot) in enumerate(zip(FF,BB)):
                R=top*(1.-t)+bot*t
                # Keep the X endpoints persistent from face to wall so adjacent
                # dense samples on the aperture's major axis do not fold.
                R[0]=cx+u*(R[0]-cx);R[1]*=u
                cur.append(put(("bore",cx,j,i),tuple(R),(R[0]/21.+.5,R[1]/14.+.5)))
            loops.append(cur)
        loops.append(B)
        for U,V in zip(loops,loops[1:]):
            for i in range(len(U)):
                j=(i+1)%len(U)
                f.append((V[i],V[j],U[j],U[i]))
    v,f=data(np.asarray(pos),f)
    return v,f,np.asarray(coords)


Z0=8.4;Z1=1052.0;ZOPEN=717.7;PITCH=4.38
ZS=[Z0,12.3,25.,57.,180.,420.,760.,829.,875.,910.,940.,976.,1004.,1029.,1045.,Z1]
def W(z):return cubic(z,ZS,[265.,279.,293.,298.,294.,291.,299.,302.,298.,281.,237.,183.,134.,77.,29.6,20.2])
def D(z):return cubic(z,ZS,[36.3,41.,46.,49.7,49.,47.,49.,51.,52.5,50.8,47.8,42.7,36.5,25.2,13.4,11.7])
def Xc(z):return 1.95*np.sin((z-50.)/107.)+1.41*np.sin(z/201.)
def fade(z):return S((z-13.6)/60.)*S((Z1-z)/115.)
def front(z,u):
    p=abs(u);w=1.5*np.sin(z/57.+4.9*u)+1.8*np.sin(z/113.-6.1*u)+.91*np.cos(z/39.+3.4*u)
    fold=1.31*np.sin(z/23.5+8.8*u)*(S((368.-z)/141.)+.43*S((z-767.)/95.))
    bias=np.exp(-((z-895.)/168.)**2)*(5.32*np.sin(.57+2.73*u)+2.09*np.cos(z/83.+11.1*u))
    return D(z)-(3.58+1.17*np.cos(z/160.))*S((p-.738)/.262)+fade(z)*(w+fold+bias)
def rear(z,u):
    p=abs(u);w=1.53*np.sin(z/73.-9.*u)+1.21*np.cos(z/36.+7.4*u)+1.0*np.sin(z/129.+4.99*u)
    return -D(z)+(4.12+1.24*np.cos(z/170.+.1))*S((p-.74)/.26)+fade(z)*w
def gap(z):
    return cubic(z,[Z0,22.,650.,702.4,ZOPEN,737.5,782.,829.8,887.2,926.7,960.1,997.9,1030.,1048.,Z1],
        [2.59,2.59,2.59,2.71,3.09,11.75,45.4,89.1,121.3,125.9,109.3,80.4,33.77,7.45,5.78])
def FF(z,x):return front(z,(x-Xc(z))/W(z))
def RR(z,x):return rear(z,(x-Xc(z))/W(z))
def zline():return np.unique(np.r_[np.linspace(Z0,Z1,236),ZS,ZOPEN,717.8,738.])
def skin(P,off,style):
    O=np.asarray(P);nx,ny=O.shape[:2];V=O.reshape(-1,3);F=[]
    for i in range(nx-1):
        for j in range(ny-1):
            k=i*ny+j;F.append((k,k+1,k+1+ny,k+ny))
    ux=list(range(ny))+[i*ny+ny-1 for i in range(1,nx)]+[(nx-1)*ny+j for j in range(ny-2,-1,-1)]+[i*ny for i in range(nx-2,0,-1)]
    n=len(V);f=F+[tuple(z+n for z in q[::-1]) for q in F]
    for a,b in zip(ux,ux[1:]+ux[:1]):f.append((b,a,a+n,b+n))
    U=np.vstack((V,(O+off).reshape(-1,3)))
    uv=stack(U[:,0]/122.+(U[:,1]/221. if style=="gus" else 0.),U[:,2]/239.+U[:,1]/234.)
    return (*data(U,f),uv)
def front_piece(s):
    z=zline();u=np.linspace(0.,1.,53);g=gap(z);w=W(z)
    x=Xc(z[:,None])+s*(g[:,None]+(w-g)[:,None]*u)
    return skin(stack(x,FF(z[:,None],x),z[:,None]+x*0.),np.asarray((0.,-1.05,0.)),"front")
def back_piece():
    z=zline();x=Xc(z[:,None])+W(z[:,None])*np.linspace(-1.,1.,105)
    return skin(stack(x,RR(z[:,None],x),z[:,None]+x*0.),np.asarray((0.,1.02,0.)),"rear")
def side_piece(s):
    z=zline();u=np.linspace(0.,1.,34)
    x=Xc(z)+s*W(z);f=FF(z,x);b=RR(z,x)
    y=b[:,None]*(1.-u)+f[:,None]*u
    w=((2.62+2.45*np.sin(z*.017+s*.51)*fade(z))*S((z-Z0)/21.)*S((Z1-z)/24.))[:,None]*np.sin(np.pi*u)[None,:]**.81
    X=x[:,None]+s*w
    return skin(stack(X,y,z[:,None]+X*0.),np.asarray((-1.20*s,0.,0.)),"gus")
def hem_piece():
    s=np.linspace(-1.,1.,87);t=np.linspace(0.,1.,35);z=Z0
    x=Xc(z)+W(z)*s;F=FF(z,x);B=RR(z,x)
    Y=F[:,None]*t+B[:,None]*(1.-t)
    Z=z-.48*np.sin(t*math.pi)[None,:]*np.cos(s*math.pi*.5)[:,None]+0.*Y
    return skin(stack(x[:,None]+0.*Y,Y,Z),np.asarray((0.,0.,.98)),"base")
def neck():
    w=lambda x:cubic(x,[-20.5,-20.1,-19.2,-17.8,-8.,0.,8.,17.8,19.2,20.1,20.5],
         [5.5,7.2,8.95,10.78,12.16,12.31,12.16,10.78,8.95,7.2,5.5])
    Z=lambda x,y:Z1+.32*np.cos(x/9.)+.148*np.cos(y/5.)
    H=lambda x,y:1.285-.418*S((abs(y/w(x))-.78)/.22)
    v,f,uv=shape_plate(-20.5,20.5,w,Z,H,[(0.,9.42,5.61,2.4)],116,20)
    return v+np.asarray((Xc(Z1),.87,0.)),f,uv
def tube(P,n,closed=False):
    V=np.asarray(P).reshape(-1,3);F=[];m=len(V)//n
    for j in range(m if closed else m-1):F+=rows(j*n,((j+1)%m)*n,n)
    if not closed:F.extend((tuple(range(n)),tuple(range(len(V)-1,len(V)-n-1,-1))))
    return data(V,F)
def cord(P,r,N=10,closed=False):
    P=np.asarray(P)
    T=unit(np.roll(P,-1,axis=0)-np.roll(P,1,axis=0))
    if not closed:T[0]=unit(P[1]-P[0]);T[-1]=unit(P[-1]-P[-2])
    V=unit(np.cross(T,(0.,1.,0.)));idx=np.linalg.norm(V,axis=1)<.18
    V[idx]=unit(np.cross(T[idx],(0.,0.,1.)))
    U=np.cross(T,V);a=np.arange(N)*TAU/N
    return tube(P[:,None,:]+r*(U[:,None,:]*np.cos(a)[None,:,None]+V[:,None,:]*np.sin(a)[None,:,None]),N,closed)
def finish(G):
    v,f=concat(G);return v,f,stack((v[:,0]+v[:,1]*.29)/133.,v[:,2]/155.)
def piping():
    z=zline();g=[]
    for s in (-1,1):
        x=Xc(z)+s*W(z)
        g+=[cord(stack(x,FF(z,x)+.14,z),1.734,11),cord(stack(x,RR(z,x)-.19,z),1.62,11)]
    x=Xc(Z0)+W(Z0)*np.linspace(-1.,1.,169)
    return finish(g+[cord(stack(x,FF(Z0,x),0.*x+Z0),1.63,11),cord(stack(x,RR(Z0,x),0.*x+Z0),1.55,11)])
def stitches():
    A=[]
    for n in (-1,1):
        for d in np.arange(25.3,1033.1,5.92):
            z=d+np.linspace(-1.13,1.13,7);x=Xc(z)+n*(W(z)-5.31)
            y=FF(z,x)+.438+.267*np.sin(np.linspace(0.,np.pi,7))
            A.append(cord(stack(x,y,z),.215,8))
        for d in np.arange(22.8,1033.7,5.44):
            z=d+np.linspace(-.954,.963,7);x=Xc(z)+n*(gap(z)+7.72)
            y=FF(z,x)+.876+.203*np.sin(np.linspace(0.,np.pi,7))
            A.append(cord(stack(x,y,z),.179,8))
    return finish(A)
def tape():
    z=zline();u=np.linspace(.13,12.83,19);v=[]
    for i in (-1,1):
        X=Xc(z[:,None])+i*(gap(z[:,None])+u)
        Y=FF(z[:,None],X)+.73
        V,F,U=skin(stack(X,Y,z[:,None]+0.*X),np.array((0.,-.54,0.)),"front")
        v.append((V,F))
    return finish(v)
def e(a,x,z,n=2.):
    c=np.cos(a);s=np.sin(a)
    return stack(x*np.sign(c)*abs(c)**(2./n),z*np.sign(s)*abs(s)**(2./n))
def tooth():
    A=[];a=np.arange(14)*TAU/14.;r=np.linspace(-1.,1.,9)
    zz=cubic(r,[-1.,-.82,-.52,.24,.79,1.],[.85,1.24,1.56,1.58,1.18,.72])
    for side in (-1,1):
        for z in np.arange(21.6+(side+1)*PITCH/4.,1043.2,PITCH):
            x0=Xc(z)+side*(gap(z)+.85);y0=FF(z,x0)+1.98
            v=[]
            for j,s in enumerate(r):
                X=x0+side*s*3.49
                p=e(a,.93,zz[j],2.6)
                v.append(stack(0.*a+X,y0+p[:,0],z+p[:,1]))
            A.append(tube(v,len(a)))
    return finish(A)
def slider_plate(z0,z1,side):
    w=lambda d:cubic(d,[z0,z0+1.4,z0+3.0,z0+7.,z1-5.7,z1-2.5,z1],[2.,3.53,4.72,5.89,7.46,7.43,6.14])
    Z=lambda d,x:side*2.98+.66*np.cos((d-718.)/23.)+0.*x
    H=lambda d,x:.716-.12*S((abs(x/w(d))-.79)/.21)
    v,f,uv=shape_plate(z0,z1,w,Z,H,[],73,15)
    z=v[:,0];x=v[:,1]+Xc(z);y=v[:,2]+FF(z,x)+1.83
    return data(stack(x,y,z),f)
def slider():
    A=[slider_plate(706.9,728.5,s) for s in (-1,1)]
    a=np.arange(64)*TAU/64.;C=Xc(725.03);Y=FF(724.,C)+1.86
    r=e(a,1.38,1.94,2.81)
    T=[stack(C+r[:,0],Y+y+0.*a,725.03+r[:,1]) for y in (-3.30,-2.86,-1.48,.36,2.50,3.06,3.35)]
    A.append(tube(T,len(a)))
    d=FF(725.,Xc(725.))
    h=stack(Xc(722.)+0.*a,d+7.00+3.48*np.cos(a),731.12+3.48*np.sin(a))
    A.append(cord(h,1.04,16,True))
    return finish(A)
def puller():
    a=np.arange(168)*TAU/168.
    z=712.74+18.88*np.cos(a);x=Xc(722.)+6.92*np.sin(a)
    y=FF(725.,Xc(725.))+6.86+.41*np.cos(a)+.258*(731.62-z)
    return finish([cord(stack(x,y,z),1.55,16,True)])
MATS={
 "linen":("Marrow Linen / warm oat canvas shell",(.286,.200,.136),.808,.245,"cloth"),
 "inner":("Marrow Linen / dark thyme gusset canvas",(.141,.121,.080),.867,.23,"gus"),
 "binding":("Marrow Linen / smoked olive bound seam",(.103,.083,.053),.873,.215,"binding"),
 "thread":("Marrow Linen / flax-husk topstitch",(.289,.184,.110),.835,.19,"thread"),
 "metal":("Marrow Linen / old honey bronze zipper",(.357,.210,.103),.38,.038,"brass"),
}
def design():
    yield "Left_opening_front_canvas_panel","linen",front_piece(-1),None
    yield "Right_opening_front_canvas_panel","linen",front_piece(1),None
    yield "Back_suit_protection_canvas_panel","linen",back_piece(),None
    yield "Left_deep_curved_gusset","inner",side_piece(-1),None
    yield "Right_deep_curved_gusset","inner",side_piece(1),None
    yield "Closed_hem_gusset_membrane","inner",hem_piece(),None
    yield "Hanger_slot_reinforced_collar","binding",neck(),None
    yield "Rounded_bound_shoulder_and_base_seams","binding",piping(),None
    yield "Visible_doubled_seam_stitching","thread",stitches(),None
    yield "Two_separate_zipper_textile_tapes","binding",tape(),None
    yield "Staggered_zipper_teeth_and_split_rails","metal",tooth(),None
    yield "Two_flange_slider_and_true_hinge","metal",slider(),None
    yield "Hinged_oval_pull_eye","metal",puller(),None
def hanger_rod():
    z=np.linspace(991.1,1107.,120);centerx=Xc(Z1)-.54
    p=stack(0.*z+centerx,0.*z+1.21,z)
    a=np.linspace(0.,1.43*np.pi,139)
    q=stack(0.*a+centerx,22.6*(np.cos(a)-1)+1.21,1107.+22.6*np.sin(a))
    return finish([cord(np.vstack((p,q[1:])),2.71,18)])
def rail():
    a=np.arange(100)*TAU/100.;s=np.linspace(-446.,446.,34)
    y=-21.37+18.35*np.cos(a);z=1108.60+18.35*np.sin(a)
    return finish([tube(stack(s[:,None]+0.*a,0.*s[:,None]+y,0.*s[:,None]+z),len(a))])
def lapel(i):
    z=np.linspace(738.1,996.3,122);u=np.linspace(0.,1.,54)
    l=cubic(z,[738.1,772.,832.,871.,909.1,935.,966.,985.,996.3],[3.2,4.0,19.,41.2,71.6,101.,102.,72.,26.])
    r=cubic(z,[738.1,779.,835.,872.,907.,933.,963.,979.,996.3],[116.,132.,154.,174.,170.,156.,140.,124.,68.])
    X=Xc(z[:,None])+i*(l[:,None]+(r-l)[:,None]*u)
    Y=10.4+13.4*np.sin(np.pi*u)[None,:]+3.94*np.cos(z[:,None]/38.+2.*u)+.056*abs(X)
    return skin(stack(X,Y,z[:,None]+0.*X),np.asarray((0.,-.91,0.)),"front")

def img(n,p):
    H,W,_=p.shape;q=np.clip(p,0.,1.)
    q=np.where(q<.0031308,12.92*q,1.055*q**(1./2.4)-.055)
    x=bpy.data.images.new(n,W,H,alpha=True);x.colorspace_settings.name="sRGB"
    v=np.c_[q.reshape(-1,3),np.ones(W*H)].astype(np.float32)
    assert v.shape==(W*H,4) and np.isfinite(v).all()
    x.pixels.foreach_set(v.ravel());x.pack();return x

def woven(n,c,r,s,k):
    m=bpy.data.materials.new(n);m.diffuse_color=(*c,1.);m.use_nodes=True
    d=m.node_tree.nodes;l=m.node_tree.links;p=d["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*c,1.);p.inputs["Roughness"].default_value=r
    p.inputs["Sheen Weight"].default_value=s
    if k in ("metal","shadow"):
        p.inputs["Metallic"].default_value=.82
        return m
    U,V=np.meshgrid(np.arange(768)/768,np.arange(768)/768)
    rng=np.random.default_rng(248+len(k))
    if k in ("brass","steel","pin"):
        p.inputs["Metallic"].default_value=.78 if k=="brass" else .83
        p.inputs["Coat Weight"].default_value=.12
        p.inputs["Coat Roughness"].default_value=.38
        ff=.034*np.cos(TAU*(U*181.+V*4.))+.022*np.cos(TAU*(U*141.+V*3.))
        ff+=.025*np.cos(TAU*(U*33.+V*7.))+.008*rng.standard_normal(U.shape)
    elif k in ("cloth","gus","binding","thread","denim","wool"):
        ff=.115*np.cos(TAU*(U*51.+V*57.))+.075*np.sin(TAU*(63.*V+12.*U))
        ff+=.039*rng.standard_normal(U.shape)
    else:
        ff=.047*np.cos(TAU*(U*77.+V*91.))+.038*rng.standard_normal(U.shape)
    c=np.asarray(c)
    I=img(n+" / original garment-hardware grain",c[None,None,:]*(1.+ff[:,:,None]))
    t=d.new("ShaderNodeTexImage");t.image=I;l.new(t.outputs["Color"],p.inputs["Base Color"])
    n0=d.new("ShaderNodeTexNoise");n0.inputs["Scale"].default_value=4662.;n0.inputs["Detail"].default_value=3.
    q=d.new("ShaderNodeTexCoord");l.new(q.outputs["Object"],n0.inputs["Vector"])
    bump=d.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.19 if k in ("cloth","gus","binding","thread","denim","wool") else .075
    bump.inputs["Distance"].default_value=.00011
    l.new(n0.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,mids=None):
    v,f=g[:2]
    coordinates=g[2] if len(g)>2 else stack((v[:,0]+240.)/142.,(v[:,1]+404.)/191.)
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for q in materials:a.materials.append(q)
    if mids is not None:a.polygons.foreach_set("material_index",mids)
    u=a.uv_layers.new(name="Longitudinal outer canvas, gusset, binding and zipper UV")
    ids=np.empty(len(a.loops),dtype=np.int32);a.loops.foreach_get("vertex_index",ids)
    u.data.foreach_set("uv",np.ascontiguousarray(coordinates[ids],dtype=np.float32).ravel())
    a.polygons.foreach_set("use_smooth",np.ones(len(a.polygons),dtype=np.bool_))
    o=bpy.data.objects.new(n,a);bpy.context.scene.collection.objects.link(o)
    return o
def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    s.unit_settings.system="METRIC";return s

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").exists():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False)
    s=empty();s["asset_id"]=ASSET;s["pose"]="Hung in-closet suit dust cover, closed hem, actual small hanger port and partially open upper split zipper."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        m=[mats[k]]
        o=obj(name,g,m,ids)
        if k=="linen":o["construction"]="Bound cotton canvas shell panel, thin realistic self-supporting storage cover."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H248 BUILD COMPLETE",out,flush=True)

def load(out,mode):
    if mode=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(STEM+".blend")),load_ui=False)
    else:
        empty();bpy.ops.import_scene.gltf(filepath=str(out/(STEM+".glb")))
    return bpy.context.scene

def topology(v,f):
    keys={};iv=[]
    for p in v:
        a=tuple(np.round(p,4))
        if a not in keys:keys[a]=len(keys)
        iv.append(keys[a])
    e=Counter()
    for a in f:
        q=[iv[i] for i in a]
        for i,j in zip(q,q[1:]+q[:1]):e[tuple(sorted((i,j)))]+=1
    return sum(c!=2 for c in e.values())


def ray(Q,p,d,L):
    r,_,_,_=Q.ray_cast(Vector(tuple(p)),Vector(tuple(d)),L)
    return None if r is None else np.array(tuple(r),dtype=float)
def normals(v,f):
    # Verify directed manifold use in the exact geometry and reindexed glTF.
    ids={};idx=[]
    for x in v:
        h=tuple(np.round(x,4))
        if h not in ids:ids[h]=len(ids)
        idx.append(ids[h])
    S=Counter()
    for F in f:
        p=[idx[i] for i in F]
        for i,j in zip(p,p[1:]+p[:1]):S[(i,j)]+=1
    return sum(v!=1 or S.get((j,i),0)!=1 for (i,j),v in S.items())



def fit(Q):
    X=np.array((1.,0.,0.));Y=np.array((0.,1.,0.));Z=np.array((0.,0.,1.))
    K={n:v[1] for n,v in Q.items()}
    R=K["Back_suit_protection_canvas_panel"];FL=K["Left_opening_front_canvas_panel"];FR=K["Right_opening_front_canvas_panel"]
    L=K["Left_deep_curved_gusset"];M0=K["Right_deep_curved_gusset"]
    G=K["Hanger_slot_reinforced_collar"];H=K["Closed_hem_gusset_membrane"]
    d=[];w=[];pocket=[]
    for z in (127.3,241.7,338.3,457.0,569.0,650.7):
        for x in (-228.,-114.,37.,118.,224.):
            q=(x,0.,z);a=ray(R,q,-Y,75.);b=ray(FL if x<0 else FR,q,Y,75.)
            assert a is not None and b is not None
            dim=float(b[1]-a[1]);d.append(dim)
            assert b[1]>35. and a[1]<-36. and dim>86.,(z,x,dim)
        for s in (-26.5,0.,26.5):
            a=ray(L,(0.,s,z),-X,335.);b=ray(M0,(0.,s,z),X,335.)
            assert a is not None and b is not None
            w.append(float(b[0]-a[0]))
    assert min(w)>577. and max(w)<612.,(min(w),max(w))
    # A typical tailored shoulder block is a non-exported clearance gauge.
    for z in (775.8,822.8,866.2,907.1):
        for x in (-214.,-163.,-124.,124.,163.,214.):
            t=(x,0.,z);a=ray(R,t,-Y,75.)
            assert a is not None and a[1]<-39.
            b=ray(FL if x<0 else FR,t,Y,72.)
            if b is not None:assert b[1]>39.,(x,z,b)
            pocket.append(float(-a[1]))
    # A deep front opening and a permanently closed supporting bottom.
    for s in (-1.,1.):
        panel=FL if s<0 else FR
        for z in (895.,925.,951.):
            for x in (0.,33.,64.,95.):
                h=ray(panel,(Xc(z)+s*x,-8.,z),Y,68.)
                assert h is None,(z,s,x,h)
            h=ray(panel,(Xc(z)+s*149.,-.11,z),Y,68.)
            assert h is not None,(z,s,h)
    bottom=[]
    for x in np.linspace(-212.,212.,11):
        for y in (-21.3,-12.5,0.,13.6,21.9):
            h=ray(H,(x,y,19.0),-Z,15.)
            assert h is not None
            bottom.append(float(h[2]))
    assert 7.92<min(bottom)<max(bottom)<9.41,(min(bottom),max(bottom))
    neck=[];cap=np.array((Xc(Z1),.87,Z1+.43))
    for a in np.arange(99)*TAU/99.:
        d0=np.array((np.cos(a),np.sin(a),0.))
        v=cap+3.42*d0
        assert ray(G,v+17.*Z,-Z,31.) is None,("hanger wire passage",a)
        p=ray(G,cap,d0,29.)
        assert p is not None
        neck.append(float(np.linalg.norm(p-cap)))
    assert 5.20<min(neck)<max(neck)<9.66,(min(neck),max(neck))
    ZP=K["Staggered_zipper_teeth_and_split_rails"]
    width=[]
    for side in (-1,1):
        for z in np.arange(21.6+(side+1)*PITCH/4.,686.,PITCH)[10::13]:
            c=Xc(z);p=ray(ZP,(c,76.,z),-Y,35.)
            assert p is not None,(side,z,p,"interlaced real zipper teeth")
        for z in np.arange(21.6+(side+1)*PITCH/4.,1032.0,PITCH):
            if not 809.<z<1005.:continue
            c=Xc(z);t=ray(ZP,(c,76.,z),-Y,59.)
            assert t is None
            x=c+side*(gap(z)+.85);p=ray(ZP,(x,81.,z),-Y,48.)
            assert p is not None
            width.append(float(abs(x-c)))
    assert 55.<min(width) and max(width)>120.
    pull=K["Hinged_oval_pull_eye"]
    v=Q["Hinged_oval_pull_eye"][0];s=K["Two_flange_slider_and_true_hinge"]
    if hasattr(s,"overlap"):
        assert not s.overlap(pull), "actual separate hinged pull geometry contacts the metal slider"
    return dict(body_inside_width_mm=[min(w),max(w)],body_inside_gusset_mm=[min(d),max(d)],
       lower_hem_supporting_grid_probes=55,actual_neck_aperture_radius_mm=[min(neck),max(neck)],
       coat_envelope_back_clearance_probes=len(pocket),buttonhole_wire_like_port_full_depth_probes=99,
       real_raised_open_zipper_teeth_probes=len(width),round_independent_hinge_pull_extent_mm=np.ptp(v,axis=0).tolist())
def audit(out,mode):
    s=load(out,mode);r={"asset":ASSET,"mode":mode,"blender":bpy.app.version_string,"meshes":{}}
    D0={n:k for n,k,_,_ in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D0)==13,(len(mesh),len(D0))
    Q={}
    for o in mesh:
        name=o.name.split(".")[0];k=D0[name];v=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        f=[tuple(z.vertices) for z in o.data.polygons]
        q=topology(v,f);w=normals(v,f);V=vol(v,f)
        assert q==0 and w==0 and V>25. and np.isfinite(v).all(),(name,q,w,V)
        assert o.data.uv_layers and len(o.data.materials)==1
        Q[name]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False),f)
        r["meshes"][name]={"verts":len(v),"faces":len(f),"bad_edges":q,"reversed_shared_edges":w,
                          "volume_mm3":V,"span_mm":np.ptp(v,axis=0).tolist()}
    r["function"]=fit(Q)
    raw=json.dumps(r,indent=2,allow_nan=False);F=out/f"audit-{mode}.json"
    if not F.exists():F.write_text(raw+"\n",encoding="utf8")
    print("H248 AUDIT PASS",mode,raw,flush=True)

def aim(o,p):
    o.rotation_euler=(Vector(p)-o.location).to_track_quat("-Z","Y").to_euler()

def framed(c,parts,size):
    x=np.concatenate([np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices]) for o in parts])
    quat=c.rotation_euler.to_quaternion()
    R=np.array(tuple(quat@Vector((1.,0.,0.))));U=np.array(tuple(quat@Vector((0.,1.,0.))))
    P=x@np.column_stack((R,U));lo=P.min(axis=0);hi=P.max(axis=0);mid=.5*(lo+hi)
    p=np.array(tuple(c.location));p+=R*(mid[0]-p@R)+U*(mid[1]-p@U)
    c.location=Vector(tuple(p));W=hi-lo
    c.data.ortho_scale=max(float(W[0])/.805,float(W[1])/(.805*(3*size//4)/size))

def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"]
    # Scenic rail and wire cross the actual port; neither is part of the asset.
    steel=woven("Studio only / satin steel hanger wire",(.279,.254,.237),.422,.0,"steel")
    oak=woven("Studio only / cocoa closet rail",(.132,.075,.037),.731,.09,"denim")
    scenery=[obj("Studio only hanger from closet rail",hanger_rod(),[steel]),
             obj("Studio only hanging closet rail",rail(),[oak])]
    if view=="use":
        coat=woven("Studio only / cocoa-grey blazer wool",(.121,.087,.076),.82,.24,"wool")
        piping=woven("Studio only / cinnamon soft folded lapel",(.171,.106,.083),.837,.23,"wool")
        scenery += [obj("Studio only partial wool suiting",lapel(-1),[coat]),
                    obj("Studio only partial pressed lapel",lapel(1),[piping])]
    bpy.context.view_layer.update()
    z=min((o.matrix_world@v.co).z for o in parts for v in o.data.vertices)
    for o in parts+scenery:o.location.z+=.00051-z
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=.8,location=(0,0,-.00009))
    stage=bpy.data.materials.new("Studio only / warm smoky gallery fabric stage")
    stage.diffuse_color=(.021,.017,.020,1.);stage.use_nodes=True
    p=stage.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.025,.021,.020,1.);p.inputs["Roughness"].default_value=.96
    n=stage.node_tree.nodes;l=stage.node_tree.links
    x=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1000.;b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.000055
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("Low long edge for brushed woven elastic",(-.725,.669,1.358),79.1,.584,.822,(1.,.934,.866)),
        ("Fine rear rim",(.540,-.624,1.167),67.3,.463,.757,(1.,.891,.819)),
        ("Quiet neutral fill across the woven surface",(.705,.371,.745),24.6,.251,.467,(.898,.947,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,.017,.598))
    w=bpy.data.worlds.new("Studio only / dim warm window return")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.446,.424,.437,1.);b.inputs["Strength"].default_value=.092
    d=bpy.data.cameras.new("Marrow Linen / closet textile portrait")
    o=bpy.data.objects.new("Marrow Linen / closet textile portrait",d);s.collection.objects.link(o);s.camera=o
    d.type="ORTHO";d.clip_start=.007;d.clip_end=12.
    def at(p):
        C=np.asarray(p,dtype=float)*M;C[2]+=.00051-z
        return C
    if view=="use":
        C=at((0.,38.,866.))
        o.location=Vector(tuple(C+(-.194,.555,.192)));aim(o,C);d.ortho_scale=.632
    elif view=="neck":
        C=at((0.,3.1,1031.))
        o.location=Vector(tuple(C+(.238,.242,.173)));aim(o,C);d.ortho_scale=.347
    elif view=="hero":
        o.location=(.517,1.223,.923);aim(o,(0.,.0,.549));framed(o,parts,size)
    elif view=="back":
        o.location=(-.489,-1.265,.891);aim(o,(0.,.0,.548));framed(o,parts,size)
    else:
        C=at((0.,49.5,737.))
        o.location=Vector(tuple(C+(.122,.343,.137)));aim(o,C);d.ortho_scale=.425
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.58
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H248 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","neck","use"),nargs="?")
    p.add_argument("--project",type=Path,default=Path.cwd())
    p.add_argument("--rev",default="r01");p.add_argument("--size",type=int,default=1920)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert re.fullmatch(r"r[0-9]{2,3}",a.rev) and int(a.rev[1:])>0
    assert (a.project/"DOT_TASK.md").is_file()
    out=a.project.resolve()/"assets"/"Studio"/ASSET/a.rev
    if a.task=="build":
        assert not a.mode and not a.view;build(out)
    elif a.task=="audit":
        assert a.mode and not a.view;audit(out,a.mode)
    else:
        assert a.mode and a.view and 480<=a.size<=4096 and 8<=a.samples<=256
        render(out,a.mode,a.view,a.size,a.samples)
