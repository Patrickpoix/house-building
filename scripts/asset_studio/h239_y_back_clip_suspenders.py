"""H239 Alder: original three-clip Y-back elastic trouser suspenders.
Functional references only, no vendor pattern, marks or geometry:
https://www.suspenderstore.com/pinstripe-elastic-drop-clip-suspenders-y-back/
https://www.trafalgarstore.com/blogs/news/how-to-use-convertible-braces
Moss/caramel webbing, a sewn saddle-leather Y, two real threaded slides and
three padded articulated clips. One front jaw is shown open; no wearer.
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

ASSET="H239";STEM="h239-alder-y-back-clip-suspenders";M=.001;TAU=math.tau
CLIPS={-1:(np.array((-200.6,-369.7,6.2)),-.218,.359),
       1:(np.array((216.8,-387.6,5.85)),.154,0.),
       0:(np.array((9.78,403.6,5.96)),math.pi-.078,0.)}
PIV=np.array((0.,.38,4.62));CAP_PIN=1.062;BORE=1.259
SLT=.322;ANCH=np.array((0.,26.37,2.28))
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

def thick(v,f,wall):
    v=np.asarray(v,float)
    ids=sorted(set(j for q in f for j in q));lookup={j:i for i,j in enumerate(ids)}
    v=v[ids];f=[tuple(lookup[j] for j in q) for q in f]
    n=len(v);d=np.zeros_like(v);seen={}
    # Angle/area weighted normals are continuous through the saddle; keep only
    # the three physical apertures as uncapped fabric boundaries.
    for length in (3,4):
        a=np.asarray([p for p in f if len(p)==length])
        if not len(a):continue
        q=v[a];N=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
        if length==4:N+=np.cross(q[:,2]-q[:,0],q[:,3]-q[:,0])
        np.add.at(d,a.ravel(),np.repeat(unit(N),length,axis=0))
    for q in f:
        for a,b in zip(q,q[1:]+q[:1]):
            k=tuple(sorted((a,b)))
            if k in seen:
                assert seen[k]==(b,a),(a,b,"surface winding")
                del seen[k]
            else:seen[k]=(a,b)
    W=wall if np.isscalar(wall) else np.asarray(wall)[ids,None]
    push=v-W*unit(d)
    q=f+[tuple(n+i for i in p[::-1]) for p in f]
    q.extend((b,a,a+n,b+n) for a,b in seen.values())
    return data(np.concatenate((v,push)),q)

def cord(path,r,closed=False,N=9):
    p=np.asarray(path);n=len(p)
    d=unit(np.roll(p,-1,axis=0)-np.roll(p,1,axis=0))
    if not closed:d[0]=unit(p[1]-p[0]);d[-1]=unit(p[-1]-p[-2])
    cross=unit(np.cross(d,(0.,1.,0.)))
    fallback=np.linalg.norm(cross,axis=-1)<.20
    cross[fallback]=unit(np.cross(d[fallback],(0.,0.,1.)))
    C=unit(np.cross(d,cross))
    a=np.arange(N)*TAU/N
    Q=p[:,None,:]+r*(cross[:,None,:]*np.cos(a)[None,:,None]+C[:,None,:]*np.sin(a)[None,:,None])
    v=Q.reshape(-1,3);f=[]
    for j in range(n if closed else n-1):f.extend(rows(j*N,((j+1)%n)*N,N))
    if not closed:f.extend((tuple(range(N)),tuple(range(n*N-1,(n-1)*N-1,-1))))
    return data(v,f)



def rows(a,b,n):return [(a+i,b+i,b+(i+1)%n,a+(i+1)%n) for i in range(n)]

def transform(p,k):
    c,a,_=CLIPS[k];u=math.cos(a);v=math.sin(a)
    R=np.array(((u,-v,0.),(v,u,0.),(0.,0.,1.)))
    return np.asarray(p)@R.T+c

def raised(p,k):
    q=np.asarray(p)
    a=CLIPS[k][2];c=math.cos(a);s=math.sin(a)
    R=np.array(((1.,0.,0.),(0.,c,s),(0.,-s,c)))
    return (q-PIV)@R.T+PIV

def placed(g,k,move=False):
    v,f=g
    if move:v=raised(v,k)
    return transform(v,k),f

def rrect(a,w,h,e=.51):
    co=np.cos(a);si=np.sin(a)
    return stack(w*np.sign(co)*abs(co)**e,h*np.sign(si)*abs(si)**e)

def jaw(isupper):
    a=(np.arange(116)+.339)*TAU/116
    if isupper:
        Q=rrect(a,14.17,13.58,.58);Q[:,1]-=9.02
        shape=3.71+1.05*np.cos(a+.51)**2+.72*np.exp(-((Q[:,1]+8.67)/9.81)**2)
        W=[(-.68,.946),(-.43,.986),(.02,1.),(.58,.987),(.88,.928)]
    else:
        Q=rrect(a,15.12,19.48,.522);Q[:,1]-=5.11
        shape=.26+.503*np.exp(-((Q[:,1]+.13)/10.33)**2)+.46*np.exp(-((Q[:,1]+20.19)/4.83)**2)
        W=[(-.82,.938),(-.57,.991),(-.21,1.0),(.31,1.0),(.70,.967)]
    V=[]
    for dz,r in W:
        V.append(stack(r*Q[:,0],r*Q[:,1]+(.8 if isupper else 0.0)*(1.-r),shape+dz))
    n=len(a);m=len(V)
    f=[q for i in range(m-1)for q in rows(i*n,(i+1)*n,n)]
    # The top and bottom faces have a real shallow crown, face fan avoids
    # a large non-planar n-gon triangulating unpredictably on import.
    P=np.concatenate(V).tolist()
    a=len(P);P.append(np.mean(V[0],axis=0).tolist())
    b=len(P);P.append(np.mean(V[-1],axis=0).tolist())
    f.extend((a,i,(i+1)%n)for i in range(n))
    f.extend((b,(m-1)*n+(i+1)%n,(m-1)*n+i)for i in range(n))
    return data(P,f)

def coax_bar(x0,x1,outer,in0,solid=False):
    a=(np.arange(80)+.282)*TAU/80
    if solid:
        W=[(x0,.823*outer),(x0+.26,outer),(x1-.26,outer),(x1,.823*outer)]
    else:
        W=[(x0+.16,outer-.40),(x0+.48,outer),(x1-.48,outer),(x1-.16,outer-.40),(x1,in0+.269),
           (x1-.43,in0),(x0+.43,in0),(x0,in0+.269)]
    V=[stack(np.full_like(a,x),PIV[1]+r*np.cos(a),PIV[2]+r*np.sin(a))for x,r in W]
    n=len(a);m=len(V)
    f=[p for k in range(m-1 if solid else m)for p in rows(k*n,((k+1)%m)*n,n)]
    if solid:f.extend((tuple(range(n)),tuple(range(m*n-1,(m-1)*n-1,-1))))
    return data(np.concatenate(V),f)

def anchor_ring():
    a=(np.arange(120)+.38)*TAU/120
    L=[]
    for w,h,z in ((17.98,9.96,.83),(18.24,10.41,1.20),(18.24,10.41,2.75),(17.91,10.02,3.51),
                  (16.57,8.09,3.51),(16.28,7.83,2.75),(16.28,7.83,1.39),(16.57,8.08,.83)):
        q=rrect(a,w,h,.462 if w>17. else .257)
        L.append(stack(q[:,0],q[:,1]+17.98,np.full_like(a,z)))
    n=len(a);m=len(L)
    F=[r for j in range(m)for r in rows(j*n,((j+1)%m)*n,n)]
    return data(np.concatenate(L),F)

def anchor_bar():
    # A true smooth axle attached across the rear eye and draped by webbing.
    p=np.linspace(-17.3,17.3,7)
    return cord(stack(p,np.full_like(p,ANCH[1]),np.full_like(p,ANCH[2])),1.371,N=20)

def pads(upper):
    a=(np.arange(80)+.298)*TAU/80
    n=len(a)
    X=rrect(a,12.16,4.21,.59)
    Vs=[];F=[]
    if upper: z0,z1,z2,z3=(2.94,3.17,3.80,4.11)
    else: z0,z1,z2,z3=(.95,1.27,1.94,2.19)
    L=[stack(X[:,0]*r,X[:,1]*r-17.52,np.full_like(a,z))
       for r,z in ((.938,z0),(1.,z1),(1.,z2),(.965,z3))]
    f=[q for j in range(len(L)-1)for q in rows(j*n,(j+1)*n,n)]
    f.extend((tuple(range(n)),tuple(range(len(L)*n-1,(len(L)-1)*n-1,-1))))
    Vs.append(data(np.concatenate(L),f))
    # Rounded, low, non-piercing grip ranks with a continuous pad underneath.
    for y in (-20.09,-17.52,-14.96):
        xx=np.linspace(-10.89,10.89,24)
        zz=2.888 if upper else 2.219
        P=stack(xx,np.full_like(xx,y),np.full_like(xx,zz))
        Vs.append(cord(P,.164 if upper else .166,N=9))
    return concat(Vs)

def bez(P,t):
    a,b,c,d=P;t=np.asarray(t)[...,None]
    return (1.-t)**3*a+3.*(1.-t)**2*t*b+3.*(1.-t)*t*t*c+t**3*d

def main_controls(k):
    start=transform(np.array((0.,ANCH[1],ANCH[2]+2.97)),k)
    if k==0:return (start,transform((0.,84.37,ANCH[2]+2.97),k),np.array((8.20,265.1,7.38)),np.array((.66,218.21,7.18)))
    if k<0:return (start,transform((0.,149.37,ANCH[2]+2.97),k),np.array((-81.6,111.7,6.49)),np.array((-22.79,184.1,7.08)))
    return (start,transform((0.,151.37,ANCH[2]+2.97),k),np.array((83.17,109.6,7.88)),np.array((22.21,185.35,7.16)))

def adjuster_frame(k):
    P=main_controls(k);C=bez(P,SLT)
    d=(bez(P,SLT+.00026)-bez(P,SLT-.00026))/.00052
    T=unit(d);E=unit(np.cross(T,(0.,0.,1.)))
    N=unit(np.cross(E,T))
    return C,E,T,N,np.linalg.norm(d)

def main_curve(k,t):
    P=main_controls(k)
    Q=bez(P,t)
    if k==0:return Q
    C,E,T,N,V=adjuster_frame(k);s=(np.asarray(t)-SLT)*V
    a=1.-S((abs(s)-17.2)/14.3)
    Q+=a[...,None]*(C+s[...,None]*T-Q)
    w=-3.14+6.32*(1.-S((abs(s)-2.72)/5.22))
    Q+=a[...,None]*w[...,None]*N
    return Q

def anchor_bend(k):
    a=np.linspace(-math.pi/2,-1.5*math.pi,93)
    P=stack(np.zeros_like(a),ANCH[1]+2.97*np.cos(a),ANCH[2]+2.97*np.sin(a))
    if k==0:
        y=np.linspace(56.2,ANCH[1],65)
        slip=stack(np.zeros_like(y),y,np.full_like(y,ANCH[2]-2.97))
        return transform(np.concatenate((slip[:-1],P)),k)
    t=np.linspace(SLT+.093,0.,177)
    Q=bez(main_controls(k),t)
    Q[:,2]-=5.94+.78*S(t/.21)
    return np.concatenate((Q[:-1],transform(P,k)))

def strap(k):
    bend=anchor_bend(k);start=len(bend)-93
    P=np.concatenate((bend[:-1],main_curve(k,np.linspace(0.,1.,394))))
    M=len(P);s0=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    T=unit(np.roll(P,-1,axis=0)-np.roll(P,1,axis=0));T[0]=unit(P[1]-P[0]);T[-1]=unit(P[-1]-P[-2])
    axis=unit(transform((1.,0.,0.),k)-transform((0.,0.,0.),k))
    E=unit(axis-np.sum(axis*T,axis=1)[:,None]*T)
    if k!=0:
        C,e,t,n,V=adjuster_frame(k)
        # Capture the same transverse axis through the rigid adjuster: no
        # twist-induced contact between the folded weave and outer rails.
        a=(1.-S((np.abs((P-C)@t)-15.6)/17.3))*S((T@t+.08)/.32)
        w=(1.-a[...,None])*E+a[...,None]*e
        E=unit(w-T*np.sum(w*T,axis=1)[:,None])
    N=unit(np.cross(E,T))
    r=np.linspace(-math.pi/2,-1.5*math.pi,93)
    N[start:start+93]=transform(stack(np.zeros_like(r),np.cos(r),np.sin(r)),k)-CLIPS[k][0]
    E[start:start+93]=axis
    a=(np.arange(56)+.339)*TAU/56
    co=np.cos(a);si=np.sin(a)
    W=15.78*np.sign(co)*abs(co)**.53;D=.788*np.sign(si)*abs(si)**.58
    X=P[:,None,:]+W[None,:,None]*E[:,None,:]+D[None,:,None]*N[:,None,:]
    n=len(a);m=len(P)
    f=[q for k0 in range(m-1)for q in rows(k0*n,(k0+1)*n,n)]
    f.extend((tuple(range(n)),tuple(range(m*n-1,(m-1)*n-1,-1))))
    uvs=np.stack(np.broadcast_arrays((s0/217.)[:,None],(W/35.+.5)[None,:]),axis=-1).reshape(-1,2)
    weft=.5*(W+np.roll(W,-1))
    ids=np.zeros(n,dtype=np.int32)
    ids[(abs(weft)>10.62)&(abs(weft)<13.09)]=1
    ids[abs(weft)<2.04]=2
    mids=np.r_[np.tile(ids,m-1),0,0]
    v,f=data(X.reshape((-1,3)),f)
    return (v,f,uvs),mids

def adjuster_blank():
    # Closed rounded brass frame with two full cut-outs and a smooth centre rail.
    a=np.arange(92)*TAU/92.+math.pi/4
    co=np.cos(a);si=np.sin(a);den=np.maximum(abs(co),abs(si));pieces=[]
    for s in (-1,1):
        x=19.048*co/den;y=s*5.633+si/den*5.633
        q=(abs(x)/19.048)**9*(abs(y)/11.266)**10
        x-=np.sign(x)*1.68*q;y-=np.sign(y)*1.39*q
        u=np.sign(co)*abs(co)**.42
        t=s*5.605
        v=np.sign(si)*abs(si)**.444
        L=[stack(.967*x,.967*y,np.full_like(a,-1.077)),stack(16.65*u,t+3.40*v,np.full_like(a,-1.077)),
           stack(16.24*u,t+3.19*v,np.full_like(a,-.661)),stack(16.24*u,t+3.19*v,np.full_like(a,.661)),
           stack(16.65*u,t+3.40*v,np.full_like(a,1.077)),stack(.967*x,.967*y,np.full_like(a,1.077))]
        n=len(a);pieces.append((np.concatenate(L),[p for k in range(len(L)-1) for p in rows(k*n,(k+1)*n,n)]))
        for i in range(n):
            j=(i+1)%n
            if abs(y[i])<1.e-9 and abs(y[j])<1.e-9:continue
            V=[stack(k*x[[i,j]],k*y[[i,j]],np.full(2,z))for k,z in ((.967,-1.077),(.997,-.764),(1.,-.399),
                (1.,.399),(.997,.764),(.967,1.077))]
            pieces.append((np.concatenate(V),[(2*h+3,2*h+2,2*h,2*h+1)for h in range(len(V)-1)]))
    v=[];f=[];look={}
    for m,n in pieces:
        ids=[]
        for p in m:
            q=tuple(np.round(p,7))
            if q not in look:look[q]=len(v);v.append(p)
            ids.append(look[q])
        f.extend(tuple(ids[k]for k in p)for p in n)
    return data(v,f)

def patch():
    a=(np.arange(126)+.183)*TAU/126
    f=rrect(a,53.8,42.4,.690)
    y=f[:,1]+194.81
    x=f[:,0]*(.48+.52*(1.-S((y-181.)/54.)))
    y-=3.32*np.sin(a)**2*np.exp(-((a-4.71)/.64)**2)
    x+=1.05*np.sin(a+.27)
    P=stack(x,y,9.44+.17*np.sin(4.*a))
    K=[stack(r*x,194.2+r*(y-194.2),np.full_like(x,z))
       for z,r in ((5.92,.908),(6.33,.972),(6.92,1.),(8.14,1.),(8.95,.987),(9.54,.932))]
    n=len(a);m=len(K)
    ff=[p for j in range(m-1)for p in rows(j*n,(j+1)*n,n)]
    ff.extend((tuple(range(n)),tuple(range(m*n-1,(m-1)*n-1,-1))))
    return data(np.concatenate(K),ff),P

def design():
    x,xi=strap(-1);y,yi=strap(1);z,zi=strap(0)
    Lo,Up,H0,Hm,Hp,An,Pa=[],[],[],[],[],[],[]
    for k in (-1,1,0):
        Lo.append(placed(jaw(False),k))
        Up.append(placed(jaw(True),k,True))
        H0.extend((placed(coax_bar(-15.68,-9.18,3.92,BORE),k),
                   placed(coax_bar(9.18,15.68,3.92,BORE),k)))
        Hm.append(placed(coax_bar(-8.64,8.64,3.41,BORE),k,True))
        Hp.append(placed(coax_bar(-17.2,17.2,CAP_PIN,0,True),k))
        An.extend((placed(anchor_ring(),k),placed(anchor_bar(),k)))
        Pa.extend((placed(pads(False),k),placed(pads(True),k,True)))
    V,F=adjuster_blank()
    A=[]
    for k in (-1,1):
        C,E,T,N,_=adjuster_frame(k)
        A.append((V@np.stack((E,T,N))+C,F))
    patch0,edge=patch()
    p=edge.copy();p[:,:2]=.892*p[:,:2]+.108*np.array((0.,194.2))
    p[:,2]=9.49+.062*np.sin(np.arange(len(p))*1.7)
    seams=[];m=len(p)
    for i in range(m):
        X=.77*p[i]+.23*p[(i+1)%m];Y=.26*p[i]+.74*p[(i+1)%m]
        W=.5*(X+Y);W[2]+=.196
        seams.append(cord(np.stack((X,W,Y)),.274,N=7))
    # Bar tacks over the leather joint, not decorative logo marks.
    for k in (-1,0,1):
        p0=main_curve(k,.971);p0[2]=9.49
        R=main_controls(k)[-1]-main_controls(k)[-2];R[2]=0.
        E=unit(np.cross(R,(0.,0.,1.)))
        for j in (-2.7,2.1):
            p=p0+unit(R)*j
            d=np.linspace(-7.35,7.35,25)
            seams.append(cord(p+d[:,None]*E,.246,N=7))
    return [
     ("01 / Left adjustable woven shoulder webbing and routed return tail","weave",x,xi),
     ("02 / Right adjustable woven shoulder webbing and routed return tail","weave",y,yi),
     ("03 / Shorter elastic rear webbing around the anchor eye","weave",z,zi),
     ("04 / Shaped saddle leather Y bridge","leather",patch0,None),
     ("05 / Three stamped lower clip jaws","metal",concat(Lo),None),
     ("06 / Three hinged upper jaw caps; left shown open","metal",concat(Up),None),
     ("07 / Six fixed side trunnions; all physically pierced","shadow",concat(H0),None),
     ("08 / Three true rotating-centre sleeve bores","metal",concat(Hm),None),
     ("09 / Three pin axles entering all nine trunnions","shadow",concat(Hp),None),
     ("10 / Three physical anchor eyes and rolled axles","metal",concat(An),None),
     ("11 / Two double-slot cast adjusters threaded by elastic","metal",concat(A),None),
     ("12 / Soft non-piercing paired garment grip pads","liner",concat(Pa),None),
     ("13 / Saddle stitches on the Y bridge","thread",concat(seams),None)]

MATS={
 "weave":("01 Warm moss woven elastic",(.166,.178,.093),.86,.22),
 "band":("02 Muted golden tan woven edge pinstripe",(.353,.201,.097),.88,.17),
 "core":("03 Warm walnut centre pinstripe",(.172,.105,.065),.86,.17),
 "leather":("04 Toasted caramel saddle leather crosspiece",(.299,.135,.061),.76,.12),
 "metal":("05 Brushed warm champagne clip and adjuster casting",(.373,.235,.128),.41,.0),
 "shadow":("06 Aged brass axle and sleeve treatment",(.191,.112,.050),.41,.0),
 "liner":("07 Chestnut non-piercing synthetic grip inserts",(.121,.061,.039),.80,.08),
 "thread":("08 Linen-colored saddle stitch",(.341,.178,.093),.88,.11),
}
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
    rng=np.random.default_rng(239+len(k))
    u=(U*(41 if k=="weave" else 56))%1.
    v=(V*(42 if k=="weave" else 58))%1.
    tint=.065*np.cos(TAU*U*9)+.032*np.sin(TAU*(6*V+9*U))
    yarn=.070*np.cos(TAU*u)*np.cos(TAU*v)+.043*np.sin(TAU*(u+v)/2.)
    short=.016*np.cos(TAU*(141*U-231*V))
    ff=tint+yarn+short+.022*rng.standard_normal(U.shape)
    if k=="leather":ff=.49*ff+.045*np.sin(TAU*(203*U+207*V))*np.cos(TAU*(141*U+211*V))
    c=np.asarray(c);I=img(n+" / original elastic warp, pick, and saddle grain",c[None,None,:]*(1.+ff[:,:,None]))
    t=d.new("ShaderNodeTexImage");t.image=I;l.new(t.outputs["Color"],p.inputs["Base Color"])
    n0=d.new("ShaderNodeTexNoise");n0.inputs["Scale"].default_value=2560.;n0.inputs["Detail"].default_value=3.
    q=d.new("ShaderNodeTexCoord");l.new(q.outputs["Object"],n0.inputs["Vector"])
    bump=d.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.29 if k in ("weave","band","core") else .19
    bump.inputs["Distance"].default_value=.000168
    l.new(n0.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,mids=None):
    v,f=g[:2]
    coordinates=g[2] if len(g)>2 else stack((v[:,0]+240.)/142.,(v[:,1]+404.)/191.)
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for q in materials:a.materials.append(q)
    if mids is not None:a.polygons.foreach_set("material_index",mids)
    u=a.uv_layers.new(name="Portable elastic longitudinal grain and saddle layout")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Flatlay Y-back trouser suspenders, one front clip parked open, no figure or trousers."
    mats={k:woven(*p,k) for k,p in MATS.items()}
    for name,k,g,ids in design():
        m=[mats[k],mats["band"],mats["core"]] if k=="weave" else [mats[k]]
        o=obj(name,g,m,ids)
        if k=="weave":o["construction"]="Woven stay-stretch elastic with genuine folded anchor loop; length adjuster geometry where fitted."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H239 BUILD COMPLETE",out,flush=True)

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


def component_count(v,F):
    V={};ids=[]
    for a in v:
        k=tuple(np.round(a,4))
        if k not in V:V[k]=len(V)
        ids.append(V[k])
    P=list(range(len(V)))
    def root(x):
        while P[x]!=x:
            P[x]=P[P[x]];x=P[x]
        return x
    for f in F:
        i=root(ids[f[0]])
        for x in f[1:]:
            j=root(ids[x])
            if i!=j:P[j]=i
    return len({root(i) for i in range(len(P))})


def audit(out,mode):
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"]
    assert len(parts)==len(s.objects)==13
    Q={}
    for o in parts:
        v=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])/M
        f=[tuple(p.vertices) for p in o.data.polygons]
        assert np.isfinite(v).all() and o.data.uv_layers
        k=o.name[:2]
        assert len(o.data.materials)==(3 if k in ("01","02","03") else 1),(k,len(o.data.materials))
        e=topology(v,f);V=vol(v,f)
        assert e==0 and V>0.,(k,e,V)
        if k in ("07","08","09","11"):
            c=component_count(v,f)
            assert c=={"07":6,"08":3,"09":3,"11":2}[k],(k,c)
        Q[k]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
    assert len(Q)==13
    def hit(k,p,d,m):
        p=np.asarray(p);d=np.asarray(d);r=[];t=0.
        while t<m and len(r)<12:
            G,_,_,L=Q[k][1].ray_cast(tuple(p+t*d),tuple(d),m-t)
            if G is None:break
            r.append(t+L);t+=L+.011
        return np.asarray(r)
    hinges=[];jawgap=[];ank=[]
    for idx,k in enumerate((-1,1,0),1):
        tr=lambda p:transform(p,k)
        v=lambda d:tr(d)-tr((0.,0.,0.))
        p=tr((-20.75,PIV[1],PIV[2]));d=v((1.,0.,0.))
        X=hit("09",p,d,46.)
        assert len(X)==2 and 33.9<X[1]-X[0]<34.9,(k,X)
        for key in ("07","08"):assert not len(hit(key,p,d,46.)),(k,key,"axial through all three bores")
        for x in (-12.63,2.33,12.45):
            for a in (.38,2.81,5.27):
                p=tr((x,PIV[1],PIV[2]));d=v((0.,math.cos(a),math.sin(a)))
                A=hit("09",p,d,8.);B=hit("08" if abs(x)<8. else "07",p,d,8.)
                assert len(A)==1 and len(B)==2 and .184<B[0]-A[0]<.210,(k,x,a,A,B)
                hinges.append(float(B[0]-A[0]))
        J=[]
        for x in (-7.21,.31,8.64):
            for y in (-19.82,-18.38,-16.52,-15.56):
                p=tr((x,y,30.));d=v((0.,0.,-1.))
                h=hit("12",p,d,39.);A=hit("05",p,d,38.);B=hit("06",p,d,36.0)
                assert len(A)==len(B)==2 and len(h)>=4,(k,x,y,h,A,B)
                a=h[h<27.455];b=h[h>27.52]
                assert len(a)>=2 and len(b)>=2,(k,x,y,h)
                gap=b[0]-a[-1]
                assert ((5.70<gap<8.77) if k<0 else (.289<gap<.803)),(k,x,y,gap)
                J.append(float(gap))
        jawgap.append([min(J),max(J)])
        for x in (-8.40,.312,8.82):
            h=hit("10",tr((x,17.92,18.9)),v((0.,0.,-1.)),32.)
            assert not len(h),(k,x,h,"actual web anchor eye")
        for a in (2.389,3.073,3.790):
            p=tr(ANCH);d=v((0.,math.cos(a),math.sin(a)))
            A=hit("10",p,d,7.);Z=hit(f"0{idx}",p,d,7.)
            pole=A[(A>1.30)&(A<1.42)]
            assert len(pole)==1 and len(Z)==2 and .64<Z[0]-pole[0]<1.15,(k,a,A,Z)
            ank.append(float(Z[0]-pole[0]))
        h=main_curve(k,.992);p=(h[0],h[1],23.7)
        E=hit("04",p,(0.,0.,-1.),22.);J0=hit(f"0{idx}",p,(0.,0.,-1.),22.)
        assert len(E)==len(J0)==2 and E[0]<J0[0]<E[1] and E[0]<J0[1]<E[1],(k,E,J0,"wrapped by saddle joint")
    slide_slots=[];slide_clear=[]
    for i,k in enumerate((-1,1),1):
        C,E,T,N,_=adjuster_frame(k);s=f"0{i}"
        for t in (-5.63,5.63):
            for x in (-12.14,.218,12.091):
                p=C+t*T+x*E+14.*N
                assert not len(hit("11",p,-N,26.)),(k,t,x,"real unobstructed slide cutout")
            for w in (-1,1):
                h=hit("11",C+t*T+.103*N,w*E,21.)
                assert len(h)==2 and 16.05<h[0]<16.43,(k,t,w,h)
                slide_slots.append(float(2*h[0]))
        for t in (-10.01,-.402,.389,10.08):
            for x in (-12.54,.242,12.11):
                p=C+T*t+E*x+14*N
                a=hit("11",p,-N,28.);b=hit(s,p,-N,28.)
                assert len(a)==2 and len(b)==4,(k,t,x,a,b)
                g=(b[0]-a[1]) if abs(t)>8. else (a[0]-b[1])
                assert 1.10<g<2.53,(k,t,x,g)
                slide_clear.append(float(g))
        for t in (-5.43,5.615):
            a=hit(s,C+t*T+14.*N,-N,28.)
            assert len(a)==4 and a[0]<14.<a[1]<a[2]<a[3],(k,t,a,"through-hole folded web route")
    dim=np.ptp(np.concatenate([o[0] for o in Q.values()]),axis=0)
    assert 449.<dim[0]<456. and 838.<dim[1]<845. and 15.8<dim[2]<18.7,dim
    r=dict(asset=ASSET,mode=mode,app=bpy.app.version_string,editable_parts=13,
           laid_out_dims_mm=dim.tolist(),clips=3,aligned_hinge_radial_samples=len(hinges),
           actual_hinge_radial_clearance_mm=[min(hinges),max(hinges)],
           measured_primary_open_and_other_closed_jaw_gaps_mm=jawgap,
           anchor_web_radial_clearance_mm=[min(ank),max(ank)],actual_slide_aperture_w_mm=[min(slide_slots),max(slide_slots)],
           actual_threaded_web_slide_clearance_mm=[min(slide_clear),max(slide_clear)],
           note="One complete adult Y-back suspender set. One genuine open jaw shown; parts are modeled in a fixed unrigged pose.")
    raw=json.dumps(r,indent=2,allow_nan=False);f=out/f"audit-{mode}.json"
    if not f.exists():
        with f.open("x",encoding="utf8") as h:h.write(raw+"\n")
    print("H239 AUDIT PASS",raw,flush=True)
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
    z=min((o.matrix_world@v.co).z for o in parts for v in o.data.vertices)
    for o in parts:o.location.z+=.00056-z
    bpy.ops.mesh.primitive_plane_add(size=8.,location=(0,0,-.00009))
    stage=bpy.data.materials.new("Studio only / soft smoked blackberry dressing surface")
    stage.diffuse_color=(.021,.017,.020,1.);stage.use_nodes=True
    p=stage.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.026,.016,.019,1.);p.inputs["Roughness"].default_value=.96
    n=stage.node_tree.nodes;l=stage.node_tree.links
    x=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1000.;b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.00012
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("Low long edge for brushed woven elastic",(-.540,-.604,.843),65.,.331,.701,(1.,.934,.866)),
        ("Fine rear rim",(.493,.503,.746),51.3,.331,.539,(1.,.891,.819)),
        ("Quiet neutral fill across the woven surface",(.519,-.241,.362),12.2,.274,.301,(.898,.947,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,.017,.011))
    w=bpy.data.worlds.new("Studio only / dim warm window return")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.446,.424,.437,1.);b.inputs["Strength"].default_value=.092
    d=bpy.data.cameras.new("Washed coated ripstop studio record")
    o=bpy.data.objects.new("Washed coated ripstop studio record",d);s.collection.objects.link(o);s.camera=o
    d.type="ORTHO";d.clip_start=.007;d.clip_end=13.
    if view=="slide":
        C=adjuster_frame(1)[0]*M;C[2]+=.00056-z
        o.location=Vector(tuple(C+(.144,-.094,.173)));aim(o,C);d.ortho_scale=.142
    elif view=="joint":
        C=Vector((.001,.195,.0095+.00056-z))
        o.location=Vector(tuple(C+Vector((.108,.084,.235))));aim(o,C);d.ortho_scale=.211
    elif view=="hero":
        o.location=(.342,-.249,1.361);aim(o,(0.,.006,.018));framed(o,parts,size)
    elif view=="back":
        o.location=(-.336,.421,1.473);aim(o,(0.,.009,.016));framed(o,parts,size)
    else:
        c=CLIPS[-1][0]*M;C=c+(-.002,-.017,.004+.00056-z)
        o.location=Vector(tuple(C+(-.077,-.104,.089)));aim(o,C);d.ortho_scale=.111
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.52
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H239 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","joint","slide"),nargs="?")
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
