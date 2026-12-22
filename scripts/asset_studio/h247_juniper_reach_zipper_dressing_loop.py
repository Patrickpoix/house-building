"""H247 Juniper Reach: original detachable back-zip dressing loop.
Functional references only:
https://myele.co/products/ele
https://vexclothing.com/products/zipper-pull-extension
The existing slider and pull tab stay on the garment. A slender spring gate,
stitched terracotta web tail and large soft hand loop give extra reach.
An illustrative metal pull tab and textile zip swatch appear only in the
optional use photograph and are not included in either saved asset.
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

ASSET="H247";STEM="h247-juniper-reach-zipper-dressing-loop";M=.001;TAU=math.tau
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


C0=np.array((27.7,194.0,4.14));PIV=np.array((4.51,8.85,0.))
MAXG=-.725;HR=np.array((-36.0,-198.5,3.37))
def rot2(a):
    c=np.cos(a);s=np.sin(a);return np.array(((c,-s,0.),(s,c,0.),(0.,0.,1.)))
def move(v):return np.asarray(v)+C0
def angular(a,v):return (np.asarray(v)-PIV)@rot2(a).T+PIV
def e(a,x,y,n=2.):
    c=np.cos(a);s=np.sin(a)
    return stack(x*np.sign(c)*abs(c)**(2./n),y*np.sign(s)*abs(s)**(2./n))
def connect(P,n,closed=False):
    p=np.asarray(P).reshape((-1,3));f=[]
    for j in range(len(p)//n if closed else len(p)//n-1):
        f+=rows(j*n,((j+1)%(len(p)//n))*n,n)
    if not closed:f.extend((tuple(range(n)),tuple(range(len(p)-1,len(p)-n-1,-1))))
    return data(p,f)
def bez(P,n):
    s=np.arange(n)[:,None]/n;t=1.-s
    return t**3*P[0]+3*t*t*s*P[1]+3*t*s*s*P[2]+s**3*P[3]

def eye():
    W0=lambda x:cubic(x,[-8.31,-8.14,-7.48,-6.2,-4.1,0.,4.1,6.2,7.48,8.14,8.31],
             [2.4,3.26,5.28,6.20,6.72,7.02,6.72,6.20,5.28,3.26,2.4])
    W=lambda x:W0(x)
    Z=lambda x,y:.06*np.cos(x/2.98)+0.*y
    H=lambda x,y:1.023-.223*S((abs(y/W(x))-.875)/.125)
    v,f,uv=shape_plate(-8.31,8.31,W,Z,H,[(0.,6.74,2.81,4.4)],171,27)
    # Actual broad passage: elliptical longitudinal offset within the outer
    # swivel eye leaves a transverse bar for the folded web.
    v[:,1]+=-5.28
    top_stem=S((v[:,1]+5.28)/3.5)
    v[:,1]+=top_stem*.98
    return v,f,uv

C_HOOK=np.array(((4.65,.53,.0),(1.77,.59,.0),(-2.63,.84,.0),(-4.65,3.,.0),
  (-6.67,5.16,.0),(-6.29,8.99,.0),(-6.48,13.64,.0),
  (-6.67,18.29,.0),(-6.61,20.65,.0),(-4.08,22.61,.0),
  (-1.55,24.57,.0),(1.68,24.683,.0),(3.61,22.70,.0),
  (4.651,21.66,.0),(5.05,20.63,.0),(5.13,20.10,.0)))
def shell_hook():
    P=np.vstack([bez(C_HOOK[j:j+4],n) for j,n in zip(range(0,15,3),(82,77,80,82,64))]+[C_HOOK[-1][None,:]])
    a=np.arange(40)*TAU/40.
    s=np.arange(len(P))/(len(P)-1.);t=unit(np.gradient(P,axis=0))
    u=stack(-t[:,1],t[:,0],0.*s);v=np.cross(t,u)
    axy=(1.177+.164*np.cos(np.pi*s))*(1.-.269*S((s-.957)/.043))
    az=(.962+.089*np.cos(np.pi*s))*(1.-.245*S((s-.94)/.06))
    q=e(a,1.,1.,2.44)
    V=P[:,None,:]+u[:,None,:]*(axy[:,None,None]*q[None,:,0,None])+v[:,None,:]*(az[:,None,None]*q[None,:,1,None])
    v,f=connect(V,len(a));return v,f,stack(v[:,0]/15.,v[:,1]/28.)
def pierced_jaw(y0,y1,W,z,h,r,cxoff,N=176):
    # Even polar samples in the true bore and several axial lead-in rings.
    # The original wedge-width spline is used only for the exterior contour.
    aa=(np.arange(N)+.111)*TAU/N
    q=np.column_stack((np.cos(aa),np.sin(aa)))
    lo=np.zeros(N);hi=15.+lo
    for _ in range(42):
        mid=.5*(lo+hi);x=mid*q[:,0];y=PIV[1]+mid*q[:,1]
        ok=(y>=y0)&(y<=y1)&(abs(x-cxoff(y))<=W(y))
        lo=np.where(ok,mid,lo);hi=np.where(ok,hi,mid)
    R=.5*(lo+hi);assert np.min(R)>r+.36,("true bore wall too thin",np.min(R),r)
    EB=.155 if h>.48 else .088
    rim=.078 if h>.48 else .051
    b=[(-h,r+rim),(-h+.034,r+.040),(-h+.087,r+.012),
       (-h+.117,r),(-h*.57,r),(-h*.27,r),(0.,r),(h*.27,r),(h*.57,r),
       (h-.117,r),(h-.087,r+.012),(h-.034,r+.040),(h,r+rim)]
    ext=[(h,R-EB),(h-.032,R-EB*.49),(h-.071,R-EB*.15),(h-.114,R),
         (h*.46,R),(0.,R),(-h*.46,R),(-h+.114,R),(-h+.071,R-EB*.15),
         (-h+.032,R-EB*.49),(-h,R-EB)]
    bridge0=[(h,r+rim+(R-EB-r-rim)*s) for s in (.19,.43,.69,.88)]
    bridge1=[(-h,r+rim+(R-EB-r-rim)*s) for s in (.88,.69,.43,.19)]
    V=[]
    for zz,R0 in b+bridge0+ext+bridge1:
        S0=q*R0 if np.isscalar(R0) else q*R0[:,None]
        V.append(stack(S0[:,0]+PIV[0],S0[:,1]+PIV[1],z+zz+0.*aa))
    v,f=connect(V,N,True)
    return v,f,stack(v[:,0]/10.,v[:,1]/17.)
def gate():
    W=lambda y:cubic(y,[6.65,6.88,7.21,7.76,8.78,10.1,13.7,16.6,18.44,19.10,19.25],
                           [.45,.71,1.19,1.46,1.57,1.49,1.31,1.17,1.13,.79,.31])
    return pierced_jaw(6.65,19.25,W,0.,.577,.879,lambda y:.529*S((y-8.85)/(20.10-8.85)))
def ear(z):
    W=lambda y:cubic(y,[1.14,1.40,2.42,4.85,7.04,8.38,9.44,10.2,10.56],
       [.58,.89,1.44,1.67,1.73,1.71,1.40,.81,.37])
    return pierced_jaw(1.14,10.56,W,z,.357,.888,lambda y:0.*y)
def pair_ears():
    A=[ear(-1.113),ear(1.113)]
    v,f=concat([(v,f) for v,f,uv in A])
    return v,f,np.vstack([u for v,f,u in A])
def pivot():
    prof=((.49,-1.88),(.98,-1.85),(1.36,-1.80),(1.48,-1.73),(1.46,-1.651),
          (1.27,-1.571),(1.12,-1.545),(.917,-1.514),(.835,-1.477),(.834,-1.405),
          (.833,1.410),(.835,1.477),(.914,1.521),(1.14,1.559),(1.33,1.610),
          (1.445,1.69),(1.45,1.759),(1.33,1.823),(.91,1.866),(.43,1.89))
    a=np.arange(96)*TAU/96.
    v=[]
    for r,z in prof:v.append(stack(PIV[0]+r*np.cos(a),PIV[1]+r*np.sin(a),z+0.*a))
    v,f=connect(v,len(a))
    return v,f,stack(v[:,0]/13.,v[:,1]/18.)

def grip_loop():
    u=np.arange(408)*TAU/408.;a=np.arange(32)*TAU/32.
    C=stack(22.8*np.cos(u),34.2*np.sin(u),.89*np.cos(u+.28)+.40*np.sin(2.*u-.7))+HR
    N=unit(stack(np.cos(u)/22.8,np.sin(u)/34.2,0.))
    B=e(a,6.60,.749,2.69)
    V=C[:,None,:]+N[:,None,:]*B[None,:,0,None]
    V[:,:,2]+=B[None,:,1]
    v,f=connect(V,len(a),True)
    m=[int(abs(q)>5.39) for q in B[:,0]]*len(C)
    uv=stack(np.broadcast_to(u[:,None],(len(C),len(a)))/1.22,np.broadcast_to(B[None,:,0],(len(C),len(a)))/14.).reshape(-1,2)
    return (v,f,uv),m

MAIN=np.array(((-36.1,-169.5,4.02),(-35.9,-142.43,4.62),(-58.2,-120.0,4.22),(-62.9,-87.86,4.02),
  (-67.6,-55.72,3.82),(-37.46,-31.24,3.76),(-18.31,-4.58,4.26),
  (.84,22.08,4.76),(4.59,47.37,4.35),(1.91,73.0,3.98),
  (-.768,98.63,3.61),(5.53,115.56,4.21),(15.97,139.88,4.63),
  (26.41,164.20,5.05),(27.69,174.04,6.20),(27.70,181.11,6.42),
  (27.71,188.18,6.64),(27.70,189.66,5.57),(27.70,189.66,4.01),
  (27.70,189.66,2.44),(27.69,187.23,1.96),(27.70,180.99,1.99),
  (27.71,174.75,2.02),(27.75,171.60,2.27),(27.72,164.30,3.39)))
def tape():
    C=np.vstack([bez(MAIN[i:i+4],n) for i,n in zip(range(0,len(MAIN)-1,3),(79,88,84,83,74,65,53,46))]+[MAIN[-1][None,:]])
    D=unit(np.gradient(C,axis=0));s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]
    U=unit(np.asarray((1.,0.,0.))-D*D[:,0,None])
    Z=np.cross(U,D);a=np.arange(32)*TAU/32.
    T=e(a,1.,1.,2.8)
    W=5.78-.47*S((C[:,1]-164.)/18.)
    H=.739+.041*np.sin(s*.165)+.054*np.cos(s*.076)
    P=C[:,None,:]+U[:,None,:]*(W[:,None,None]*T[None,:,0,None])+Z[:,None,:]*(H[:,None,None]*T[None,:,1,None])
    v,f=connect(P,len(a));mi=[int(abs(u)>.845) for u in T[:,0]]*(len(C)-1)+[1,1]
    uv=stack(np.broadcast_to(s[:,None],(len(C),len(a)))/62.,
             np.broadcast_to(T[None,:,0],(len(C),len(a)))/1.85+.5).reshape((-1,2))
    return (v,f,uv),mi
def stitch():
    V=[];F=[];a=np.arange(9)*TAU/9.
    for cx,y,z,slope in ((-36.1,-165.9,4.89,.101),(27.70,176.21,6.66,.01),(27.70,169.4,5.73,.01)):
        for j in np.linspace(-4.43,4.43,14):
            q=np.linspace(-.318,.318,7);h=.14*np.sin(np.linspace(0.,np.pi,7))
            x=cx+j+q;Y=y+slope*j+0.*q
            v0=stack(x,Y+np.cos(a)[None,:].mean()*0.,z+h-.052*np.cos((j/4.5)**2))
            p=v0[:,None,:]+stack(0.*a,.113*np.cos(a),.113*np.sin(a))[None,:,:]
            v,f=connect(p,len(a));k=len(V);V.extend(v);F.extend(tuple(k+j for j in u) for u in f)
    v,f=data(np.asarray(V),F)
    return v,f,stack(v[:,0]/29.,v[:,1]/41.)
MATS={
   "web":("Juniper Reach / terracotta-tobacco cotton webbing",(.268,.086,.058),.731,.25,"cloth"),
   "edge":("Juniper Reach / darker warm-reddish knitted selvedge",(.112,.033,.032),.77,.22,"edge"),
   "thread":("Juniper Reach / honey flax lockstitch",(.298,.140,.098),.78,.22,"thread"),
   "bronze":("Juniper Reach / smoked satin bronze latch",(.333,.194,.097),.335,.0,"brass"),
   "steel":("Juniper Reach / warmed polishing of the sprung gate",(.418,.362,.296),.360,.0,"steel"),
}
def design():
    g,i=grip_loop();yield "Large_soft_finger_loop","web",g,i
    g,i=tape();yield "Long_reach_webbing_and_folded_heel","web",g,i
    yield "Box_and_bar_stitched_reinforcement","thread",stitch(),None
    for n,k,(v,f,uv) in (
       ("Clasp_genuine_web_anchor_eye","bronze",eye()),
       ("Clasp_fixed_rounded_zipper_hook","bronze",shell_hook()),
       ("Clasp_two_bored_pivot_ears","bronze",pair_ears()),
       ("Clasp_sprung_pivoting_gate","steel",gate()),
       ("Clasp_rounded_rivet_axis","steel",pivot())):
        yield n,k,(move(v),f,uv),None

def witness_tab():
    # Removable original slider/pull reference tab, not a second asset.
    w=lambda x:cubic(x,[-11.8,-11.,-8.,-5.7,-2.9,.6,2.9,4.6,5.0],
          [2.65,3.20,3.43,3.63,4.14,4.21,3.80,3.13,2.32])
    Z=lambda x,y:0.*x+0.*y
    T=lambda x,y:.544-.081*S((abs(y/w(x))-.89)/.11)
    v,f,uv=shape_plate(-11.8,5.0,w,Z,T,[(.0,3.33,2.57,3.1)],137,22)
    # X runs along the local tab's length and away from the hook.  It meets
    # the zip slider in front of the clasp and loops freely around the fixed
    # curved branch without bearing on the gate.
    a=np.radians(38.)
    X=v[:,1]-6.05;Y=17.63-v[:,0]*np.cos(a)+v[:,2]*np.sin(a)
    Z0=v[:,0]*np.sin(a)+v[:,2]*np.cos(a)+.27
    p,f=data(stack(X,Y,Z0),f)
    return move(p),f,uv
def witness_teeth():
    AA=[]
    for j in range(28):
        y=28.8+2.05*j
        for i,side in enumerate((-1,1)):
            h=.45 if j%2 else 0.
            z=-5.71
            p=[]
            for Y,X,Z in ((-1.,-1.,-1.),(-1.,1.,-1.),(1.,1.,-1.),(1.,-1.,-1.),
                          (-1.,-1.,1.),(-1.,1.,1.),(1.,1.,1.),(1.,-1.,1.)):
                p.append((side*2.04-6.05+X*1.32,y+h+Y*.82,z+Z*.59))
            f=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
            AA.append(data(p,f))
    v,f=concat(AA);return move(v),f,stack(v[:,0]/20.,v[:,1]/42.)
def witness_cloth():
    def W(x):return cubic(x,[23.1,25.,29.3,39.,55.,77.,86.2,88.1], [19.3,23.4,24.8,26.7,27.1,24.89,22.4,19.3])
    Z=lambda x,y:-6.56+.32*np.sin(x/18.)*np.cos(y/12.)
    T=lambda x,y:.586-.19*S((abs(y/W(x))-.92)/.08)
    v,f,uv=shape_plate(23.1,88.1,W,Z,T,[],118,25)
    v,f=data(v[:,[1,0,2]]+np.array((-6.05,0.,0.)),f)
    return move(v),f,uv

def witness_slider():
    def W(x):return cubic(x,[24.1,24.4,25.0,26.4,29.9,33.1,35.5,36.7,37.2],
          [1.8,3.31,4.14,4.94,5.11,4.35,3.80,3.26,2.03])
    Z=lambda x,y:-5.27+.19*np.cos(x/7.3)+0.*y
    H=lambda x,y:.871-.21*S((abs(y/W(x))-.85)/.15)
    v,f,uv=shape_plate(24.1,37.2,W,Z,H,[],98,24)
    v,f=data(v[:,[1,0,2]]+np.array((-6.05,0.,0.)),f)
    return move(v),f,uv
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
    rng=np.random.default_rng(247+len(k))
    if k in ("brass","steel","pin"):
        p.inputs["Metallic"].default_value=.78 if k=="brass" else .83
        p.inputs["Coat Weight"].default_value=.12
        p.inputs["Coat Roughness"].default_value=.38
        ff=.034*np.cos(TAU*(U*181.+V*4.))+.022*np.cos(TAU*(U*141.+V*3.))
        ff+=.025*np.cos(TAU*(U*33.+V*7.))+.008*rng.standard_normal(U.shape)
    elif k in ("cloth","edge","thread","denim"):
        ff=.115*np.cos(TAU*(U*51.+V*57.))+.075*np.sin(TAU*(63.*V+12.*U))
        ff+=.039*rng.standard_normal(U.shape)
    else:
        ff=.047*np.cos(TAU*(U*77.+V*91.))+.038*rng.standard_normal(U.shape)
    c=np.asarray(c)
    I=img(n+" / original garment-hardware grain",c[None,None,:]*(1.+ff[:,:,None]))
    t=d.new("ShaderNodeTexImage");t.image=I;l.new(t.outputs["Color"],p.inputs["Base Color"])
    n0=d.new("ShaderNodeTexNoise");n0.inputs["Scale"].default_value=4662.;n0.inputs["Detail"].default_value=3.
    q=d.new("ShaderNodeTexCoord");l.new(q.outputs["Object"],n0.inputs["Vector"])
    bump=d.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.19 if k in ("cloth","edge","thread","denim") else .075
    bump.inputs["Distance"].default_value=.00011
    l.new(n0.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,mids=None):
    v,f=g[:2]
    coordinates=g[2] if len(g)>2 else stack((v[:,0]+240.)/142.,(v[:,1]+404.)/191.)
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for q in materials:a.materials.append(q)
    if mids is not None:a.polygons.foreach_set("material_index",mids)
    u=a.uv_layers.new(name="Metric olive-blend webbing and machined latch UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Landed long reach strap with reinforced loop, through-eye fold and sprung gate closed; demonstration zipper is stage only."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        m=[mats[k],mats["edge"]] if k=="web" else [mats[k]]
        o=obj(name,g,m,ids)
        if "Long_reach" in name:o["construction"]="One continuous sewn reach web wraps through the real clasp eye."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H247 BUILD COMPLETE",out,flush=True)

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


def gap(A,B):
    return float(np.linalg.norm(A[:,None,:]-B[None,:,:],axis=-1).min())
def triangles(v,f):
    return np.asarray([v[[p[0],p[j],p[j+1]]] for p in f for j in range(1,len(p)-1)],dtype=float)

def section_xy(T,y):
    # Exact all triangle/plane intersections in the evaluated mesh, not a
    # silhouette or guessed diameters; sample away from axial ring joins.
    T=T[(T[:,:,2].min(axis=1)<y)&(T[:,:,1].max(axis=1)>y)]
    out=[]
    for q in T:
        hits=[]
        for a,b in zip(q,q[[1,2,0]]):
            if (a[2]<y)!=(b[2]<y):
                u=a+(b-a)*((y-a[2])/(b[2]-a[2]))
                hits.append(u[[0,1]])
        if len(hits)==2 and np.linalg.norm(hits[1]-hits[0])>1.e-8:out.append(hits)
    assert out,("empty xy section",y)
    return np.asarray(out)

def cross2(a,b):
    return a[...,0]*b[...,1]-a[...,1]*b[...,0]

def section_hit(X,c,d):
    e=X[:,1]-X[:,0];n=cross2(d,e);q=abs(n)>1.e-12
    v=X[q,0]-c
    t=cross2(v,e[q])/n[q];a=cross2(v,d)/n[q]
    hits=t[(t>1.e-8)&(a>=-1.e-8)&(a<=1.+1.e-8)]
    return None if not len(hits) else float(hits.min())

def measured_latch_bearing(D,P,A):
    c=move(PIV);x=c[:2];data=[]
    TD=triangles(D[0],D[2]);TP=triangles(P[0],P[2]);TA=triangles(A[0],A[2])
    radii=[];native=[];retry=[]
    levels=((-.549,TD,D[1]),(-.419,TD,D[1]),(-.185,TD,D[1]),(.111,TD,D[1]),(.438,TD,D[1]),(.553,TD,D[1]),
            (-1.451,TA,A[1]),(-1.341,TA,A[1]),(-1.196,TA,A[1]),(-1.086,TA,A[1]),(-.978,TA,A[1]),(-.778,TA,A[1]),
            (.778,TA,A[1]),(.978,TA,A[1]),(1.086,TA,A[1]),(1.196,TA,A[1]),(1.341,TA,A[1]),(1.451,TA,A[1]))
    for h,T,B in levels:
        O=c+np.array((0.,0.,h));Y=section_xy(T,O[2]);V=section_xy(TP,O[2]);br=[]
        for theta in (np.arange(67)+.251)*TAU/67.:
            d=np.array((np.cos(theta),np.sin(theta)))
            a=section_hit(Y,x,d);b=section_hit(V,x,d)
            assert a is not None and b is not None,(h,theta,a,b,"separate actual bore/shaft contours")
            gap=a-b
            assert .040<gap<.142,(h,theta,a,b,gap)
            br.append(gap)
        for theta in (np.arange(9)+.341)*TAU/9.:
            for ext,W,K in ((False,Y,B),(True,V,P[1])):
                found=False
                for da in (0.,-.00117,.00131):
                    a=theta+da;d=np.array((np.cos(a),np.sin(a),0.));t=section_hit(W,x,d[:2])
                    hit=ray(K,O+2.20*d,-d,2.3) if ext else ray(K,O,d,2.35)
                    if hit is None:continue
                    err=abs(float((hit-O)@d)-t);assert err<.008,(h,a,ext,err)
                    found=True;native.append(err)
                    if da:retry.append(dict(height_mm=h,angle_rad=float(theta),shaft=ext))
                    break
                assert found,(h,float(theta),ext,"exact contour present but all three staggered BVH tracks missed")
        at=int(np.argmin(br));data.append(dict(pivot_local_height_mm=h,min_gap_mm=br[at],max_gap_mm=max(br),
          min_gap_angle_rad=float((at+.251)*TAU/67.)))
        radii.extend(br)
    # Head shoulders are measured from the surfaces relative to the plates,
    # not credited simply because the midplane bore happens to clear the pin.
    S=P[0]-c;R=np.linalg.norm(S[:,:2],axis=1);Z=S[R>1.09,2]
    g=A[0][:,2]-c[2];face=[float(g.min()),float(g.max())]
    head=[face[0]-float(Z[Z<0.].max()),float(Z[Z>0.].min())-face[1]]
    assert .022<min(head)<max(head)<.130,(head,face,Z.min(),Z.max())
    for a in (np.arange(41)+.413)*TAU/41.:
        r=np.array((.812*np.cos(a),.812*np.sin(a),-2.02))
        for B in (D[1],A[1]):
            assert ray(B,c+r,(0.,0.,1.),4.1) is None,("real bore clear through entire axial thickness",float(a))
    return dict(actual_pivot_and_ear_radial_fit_mm=[min(radii),max(radii)],paired_ear_head_axial_clearance_mm=head,
      measured_pivot_cross_section_rays=len(radii),pivot_through_axis_rays=82,
      native_bvh_crosscheck_probes=len(native),native_bvh_crosscheck_max_error_mm=max(native),
      native_bvh_staggered_positions=retry,pivot_local_station_measurements=data)

def latch(Q):
    E=Q["Clasp_genuine_web_anchor_eye"];D=Q["Clasp_sprung_pivoting_gate"]
    H=Q["Clasp_fixed_rounded_zipper_hook"];P=Q["Clasp_rounded_rivet_axis"];A=Q["Clasp_two_bored_pivot_ears"]
    T=Q["Long_reach_webbing_and_folded_heel"]
    dz=np.array((0.,0.,1.));dx=np.array((1.,0.,0.));dy=np.array((0.,1.,0.))
    e=E[1];z=H[1];rf=P[1];d=D[1];al=A[1]
    v=H[0]-C0;g=D[0]-C0
    tip=v[(v[:,0]>3.35)&(v[:,1]>19.67)&(v[:,1]<22.19)]
    nose=tip[::2];end=g[g[:,1]>18.5][::2]
    assert len(nose)>18 and len(end)>18
    clean=[];test=[]
    for a in np.linspace(0.,MAXG,17):
        C=angular(a,g);S=angular(a,end)
        clean.append(gap(nose,S))
        if hasattr(z,"overlap"):
            t=BVHTree.FromPolygons(move(C).tolist(),D[2],all_triangles=False)
            assert not z.overlap(t) and not al.overlap(t) and not rf.overlap(t),("actual gate bearing or fixed-hook strike",a)
        candidate=move(C[(C[:,1]>16.97)&(C[:,0]>2.3)][::11])
        for x,y,h in candidate:
            hit=ray(z,(x,y,C0[2]+3.),-dz,6.)
            if hit is None:continue
            b=ray(z,(x,y,C0[2]-3.),dz,6.)
            assert b is not None and max(h-hit[2],b[2]-h)>.087,(a,x,y,h,hit,b)
            test.append(float(max(h-hit[2],b[2]-h)))
    assert .29<clean[0]<1.30 and clean[-1]>5.25,(clean[0],clean[-1])
    assert max(np.diff(clean))>.22
    hinge=measured_latch_bearing(D,P,A)
    for x in np.linspace(-5.8,5.8,17):
        for y in (-6.33,-5.35,-4.70,-4.17):
            p=move((x,y,4.))
            assert ray(e,p,-dz,7.) is None,("true textile slot",x,y)
    tol=[]
    for y in (-5.89,-5.18,-4.83,-4.53):
        for x in (-4.56,0.,4.56):
            uni=move((x,y,0.))
            from_up=ray(T[1],uni+4.*dz,-dz,8.)
            from_down=ray(T[1],uni-4.*dz,dz,8.)
            if from_up is not None and from_down is not None:
                tol.append(float(from_up[2]-from_down[2]))
    assert len(tol)>=6
    if hasattr(e,"overlap"):assert not e.overlap(T[1]),"woven return collision with eye metal"
    tabv,tabf,uv=witness_tab()
    Qtab=BVHTree.FromPolygons(tabv.tolist(),tabf,all_triangles=False)
    p=move((-11.6,17.63,.27));q=move((-3.11,17.63,.27))
    left=ray(z,p,dx,10.);right=ray(z,q,-dx,8.)
    assert left is not None and right is not None
    a=ray(Qtab,move((-6.05,17.63,.27)),dx,8.);b=ray(Qtab,move((-6.05,17.63,.27)),-dx,8.)
    assert a is not None and b is not None
    tl=float(left[0]-b[0]);tr=float(a[0]-right[0])
    assert tl>.36 and tr>.36,(tl,tr)
    if hasattr(Qtab,"overlap"):
        assert not Qtab.overlap(z) and not Qtab.overlap(d), "tab witness at actual clasp assembly"
    return dict(gate_fit_motion_positions=17,closed_gap_mm=clean[0],open_nose_clearance_mm=clean[-1],
        real_eye_foot_clearance_ray_probes=68,
        real_fold_overlapping_y_probes=len(tol),witness_tab_body_slack_mm=[tl,tr],**hinge)

def grip(Q):
    v,L,_=Q["Large_soft_finger_loop"]
    dz=np.array((0.,0.,1.));dx=np.array((1.,0.,0.));dy=np.array((0.,1.,0.))
    probes=0
    for x in np.linspace(-12.,12.,17):
        for y in np.linspace(-16.8,16.8,19):
            if (x/13.4)**2+(y/24.7)**2>.96:continue
            assert ray(L,HR+np.array((x,y,7.)), -dz,13.) is None
            probes+=1
    def cross_section(a):
        p=HR+np.array((0.,0.,.89*np.cos(a+.28)+.40*np.sin(2.*a-.7)))
        d=np.array((np.cos(a),np.sin(a),0.))
        return ray(L,p,d,44.)
    l,r,d,u=[cross_section(a) for a in (np.pi,0.,-np.pi/2.,np.pi/2.)]
    assert all(t is not None for t in (l,r,d,u)),(l,r,d,u)
    W=float(r[0]-l[0]);H=float(u[1]-d[1])
    assert 31.5<W<35.4 and 53.8<H<57.3,(W,H)
    return dict(real_finger_opening_mm=[W,H],free_aperture_probes=probes)

def audit(out,mode):
    s=load(out,mode);r={"asset":ASSET,"mode":mode,"blender":bpy.app.version_string,"meshes":{}}
    if hasattr(bpy,"context"):bpy.context.view_layer.update()
    D={n:k for n,k,_,_ in design()}
    Q={};mesh=[o for o in s.objects if o.type=="MESH"];assert len(mesh)==len(D)==8
    for o in mesh:
        name=o.name.split(".")[0];k=D[name]
        v=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        f=[tuple(z.vertices) for z in o.data.polygons]
        q=topology(v,f);w=normals(v,f);V=vol(v,f)
        assert q==0 and w==0 and V>(.45 if k=='thread' else 6.) and np.isfinite(v).all(),(name,q,w,V)
        assert o.data.uv_layers and len(o.data.materials)==(2 if k=="web" else 1)
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(z.vertices) for z in o.data.loop_triangles]
        else:t=[(p[0],p[i],p[i+1]) for p in f for i in range(1,len(p)-1)]
        Q[name]=(v,BVHTree.FromPolygons(v.tolist(),t,all_triangles=True),t)
        r["meshes"][name]={"verts":len(v),"faces":len(f),"bad_edges":q,"reversed_shared_edges":w,
          "volume_mm3":V,"span_mm":np.ptp(v,axis=0).tolist()}
    r["latch"]=latch(Q);r["finger_loop"]=grip(Q)
    r["projected_length_mm"]=float(np.ptp(np.vstack([x[0] for x in Q.values()])[:,1]))
    assert 447.0<r["projected_length_mm"]<467.0,r["projected_length_mm"]
    raw=json.dumps(r,indent=2,allow_nan=False);F=out/f"audit-{mode}.json"
    if not F.exists():F.write_text(raw+"\n",encoding="utf8")
    print("H247 AUDIT PASS",mode,raw,flush=True)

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
    if view=="use":
        wool=woven("Studio only / weathered slate zip test garment",(.088,.122,.147),.88,.25,"denim")
        silver=woven("Studio only / smoked silver zipper pull",(.303,.289,.257),.40,.0,"steel")
        bronze=woven("Studio only / zipper teeth and low-profile slider",(.211,.139,.097),.51,.0,"brass")
        parts=parts+[obj("Studio witness only working zipper tab eye",witness_tab(),[silver]),
          obj("Studio witness only slider",witness_slider(),[bronze]),
          obj("Studio witness only zip teeth on garment",witness_teeth(),[bronze]),
          obj("Studio witness only folded sewn garment",witness_cloth(),[wool])]
    if view=="gate":
        for part in parts:
            if part.name=="Clasp_sprung_pivoting_gate":
                # Photo-only pivot rotation around its real rivet, not the origin.
                centre=move(PIV)*M
                part.rotation_euler.z=MAXG
                shift=centre-rot2(MAXG)@centre
                part.location=Vector(tuple(shift))
    bpy.context.view_layer.update()
    z=min((o.matrix_world@v.co).z for o in parts for v in o.data.vertices)
    for o in parts:o.location.z+=.00023-z
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=.8,location=(0,0,-.00009))
    stage=bpy.data.materials.new("Studio only / warm aubergine gallery wool")
    stage.diffuse_color=(.021,.017,.020,1.);stage.use_nodes=True
    p=stage.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.025,.017,.024,1.);p.inputs["Roughness"].default_value=.96
    n=stage.node_tree.nodes;l=stage.node_tree.links
    x=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1000.;b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.000055
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("Low long edge for brushed woven elastic",(-.273,-.305,.422),24.1,.171,.278,(1.,.934,.866)),
        ("Fine rear rim",(.265,.341,.343),22.5,.152,.332,(1.,.891,.819)),
        ("Quiet neutral fill across the woven surface",(.195,-.143,.171),6.7,.104,.184,(.898,.947,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,.001,.012))
    w=bpy.data.worlds.new("Studio only / dim warm window return")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.446,.424,.437,1.);b.inputs["Strength"].default_value=.092
    d=bpy.data.cameras.new("Juniper Reach / tailoring strap portrait")
    o=bpy.data.objects.new("Juniper Reach / tailoring strap portrait",d);s.collection.objects.link(o);s.camera=o
    d.type="ORTHO";d.clip_start=.001;d.clip_end=2.
    def at(p):
        C=np.asarray(p,dtype=float)*M;C[2]+=.00023-z
        return C
    if view=="use":
        C=at(move((-2.8,26.3,-.95)))
        o.location=Vector(tuple(C+(.119,-.084,.135)));aim(o,C);d.ortho_scale=.141
    elif view=="gate":
        C=at(move((2.25,11.99,.11)))
        o.location=Vector(tuple(C+(.049,.043,.076)));aim(o,C);d.ortho_scale=.078
    elif view=="hero":
        o.location=(.139,-.253,.622);aim(o,(0.,.009,.012));framed(o,parts,size)
    elif view=="back":
        for part in parts:part.rotation_euler.x+=math.pi
        bpy.context.view_layer.update()
        floor=min((part.matrix_world@v.co).z for part in parts for v in part.data.vertices)
        for part in parts:part.location.z+=.00023-floor
        bpy.context.view_layer.update()
        o.location=(-.116,.309,.534);aim(o,(0.,.011,.012));framed(o,parts,size)
    else:
        C=at(move((-.38,5.87,.10)))
        o.location=Vector(tuple(C+(-.054,.035,.099)));aim(o,C);d.ortho_scale=.111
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
    print("H247 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","gate","use"),nargs="?")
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
