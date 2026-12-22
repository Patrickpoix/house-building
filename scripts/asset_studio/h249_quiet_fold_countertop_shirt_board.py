"""H249 Quiet Fold: original articulated countertop shirt-folding guide.
Functional references only, not their retail design or protected hinge:
https://flipfold.com/pages/how-to-use-flipfold
https://boxlegend.net/blogs/shirtfolder/the-best-way-to-fold-your-clothes
Four ventilated plates, true pinned hinge sleeves and softly cushioned feet.
The shirt is an optional studio witness and is not in either saved asset.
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

ASSET="H249";STEM="h249-quiet-fold-countertop-shirt-board";M=.001;TAU=math.tau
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


AXZ=8.94;AXX=129.48;AXH=-69.04;ZC=4.13;TOP=5.90
TAG={-1:"Left",1:"Right",0:"Hem"}
# Independent pin bearings are deliberately interleaved along each fold.
SIDE_FIXED=[(-38.8,-11.6),(27.8,57.3),(97.4,126.9),(166.9,193.2),(229.5,255.4)]
SIDE_MOV=[(-9.19,25.24),(59.77,94.98),(129.23,164.55),(195.59,227.09)]
HEM_FIXED=[(-108.9,-86.2),(-55.05,-29.48),(4.1,30.82),(64.30,91.21)]
HEM_MOV=[(-83.62,-57.57),(-26.93,1.56),(33.38,61.72),(93.72,109.89)]
def hloc(k,v):
    a=np.asarray(v)
    if k==0:return stack(a[:,1],AXH-a[:,0],AXZ+a[:,2])
    return stack(k*(AXX+a[:,0]),a[:,1],AXZ+a[:,2])
def move(k,v,a):
    c,s=np.cos(a),np.sin(a);x,y,z=np.asarray(v).T
    if k==0:
        j=y-AXH;t=z-AXZ
        return stack(x,c*j-s*t+AXH,s*j+c*t+AXZ)
    q=x-k*AXX;t=z-AXZ
    return stack(c*q+s*t+k*AXX,y,-s*q+c*t+AXZ)
def e(a,x,y,n=2.):
    c=np.cos(a);s=np.sin(a)
    return stack(x*np.sign(c)*abs(c)**(2./n),y*np.sign(s)*abs(s)**(2./n))
def finish(G):
    v,f=concat(G)
    return v,f,stack(v[:,0]/155.,v[:,1]/194.)
def fast(V,n,closed=False):
    V=np.asarray(V).reshape(-1,3);N=len(V)//n;F=[]
    for j in range(N if closed else N-1):F+=rows(j*n,((j+1)%N)*n,n)
    if not closed:F.extend((tuple(range(n)),tuple(range(len(V)-1,len(V)-n-1,-1))))
    return data(V,F)
def panel(k):
    if k is None:
        yd=[-63.85,-63.68,-62.89,-60.32,-57.16,-52.91,-45.03,255.2,279.4,291.2,296.4,298.76,299.11]
        wd=[104.6,106.97,113.82,119.2,123.94,125.12,125.14,125.28,124.88,122.65,117.42,112.40,109.50]
        H=[(45.0,35.0,19.9,3.27),(162.0,30.2,22.7,3.27)]
        cx=0.;roll=0.
    elif k==0:
        yd=[-329.42,-329.24,-328.60,-327.14,-325.25,-322.4,-316.8,-86.1,-79.4,-75.6,-74.4,-74.23]
        wd=[95.3,99.83,105.53,113.81,118.3,122.6,123.8,123.46,123.08,119.58,114.46,110.02]
        H=[(-275.4,12.52,32.08,3.26),(-172.83,36.1,19.45,3.48)]
        cx=0.;roll=0.
    else:
        yd=[-329.42,-329.2,-328.19,-324.93,-319.13,-313.83,-307.55,254.2,276.1,288.5,293.02,294.68,294.9]
        wd=[61.60,63.57,68.14,75.73,81.89,82.80,83.2,83.51,81.54,78.26,73.11,66.06,63.10]
        H=[(-233.,27.8,20.08,3.22),(-61.,43.25,20.05,3.50),(126.0,38.1,22.70,3.48),(232.7,16.32,23.79,3.04)]
        cx=k*216.96;roll=0.
    W=lambda y:cubic(y,yd,wd)
    def Z(y,x):
        return ZC+.031*np.cos(x/13.)+.034*np.sin(y/36.8)+.031*np.cos(y/26.)
    def h(y,x):
        q=S((abs(x/W(y))-.962)/.038)
        return 1.704-.577*q
    v,f,uv=shape_plate(yd[0],yd[-1],W,Z,h,H,321,38)
    v,f=data(v[:,[1,0,2]]+np.array((cx,0.,0.)),f)
    return v,f,uv
def annular(k,u,w):
    a=np.arange(84)*TAU/84.
    rings=[(u,1.57),(u+.23,1.458),(u+.59,1.423),(w-.60,1.423),
           (w-.23,1.46),(w,1.58),(w,3.05),(w-.20,3.26),(w-.47,3.37),
           (u+.46,3.37),(u+.20,3.28),(u,3.03)]
    P=[stack(r*np.cos(a),s+0.*a,r*np.sin(a)) for s,r in rings]
    v,f=fast(P,len(a),True)
    return data(hloc(k,v),f)
def tab_mount(k,u,w,rotating):
    s=np.linspace(u+1.18,w-1.18,27)
    a=np.arange(26)*TAU/26.
    q=e(a,1.,1.,2.8)
    # A tapered root enters its own folding plate at surface level and rises
    # toward the sleeve without taking any room in the adjoining knuckle bays.
    X=np.array((1.83,2.10,2.87,3.22,4.42,5.33,6.26,8.08,10.37,13.36,14.45,14.92))
    Z=np.array((-.51,-.97,-1.82,-2.41,-3.02,-3.64,-4.01,-4.27,-4.52,-4.47,-4.42,-4.43))
    W=np.array((1.11,1.86,1.99,1.73,1.67,1.33,1.16,1.04,.89,.75,.56,.27))
    points=[]
    a=np.arange(28)*TAU/28.;q=e(a,1.,1.,2.64)
    # swept constant bay depth signed to the folding leaf or the centre bed
    Y0=.5*(u+w)
    for x,z,h in zip(X,Z,W):
        points.append(stack(x*(1. if rotating else -1.)+0.*a,
            Y0+(.5*(w-u)-.91)*q[:,0],z+h*q[:,1]))
    v,f=fast(points,len(a));return data(hloc(k,v),f)
def bearings(k,moving):
    L=(HEM_MOV if moving else HEM_FIXED) if not k else (SIDE_MOV if moving else SIDE_FIXED)
    A=[]
    for lo,hi in L:A.extend((annular(k,lo,hi),tab_mount(k,lo,hi,moving)))
    return finish(A)
def pin(k):
    a=np.arange(88)*TAU/88.
    u,w=((-109.55,110.48) if not k else (-39.56,256.12))
    pp=[(u,1.03),(u+.110,1.44),(u+.243,1.65),(u+.60,1.683),(u+.73,1.59),
       (u+.84,1.276),(u+1.34,1.253),(w-1.38,1.253),(w-.87,1.266),(w-.72,1.546),
       (w-.54,1.672),(w-.30,1.672),(w-.127,1.468),(w,1.030)]
    v,f=fast([stack(r*np.cos(a),q+0.*a,r*np.sin(a)) for q,r in pp],len(a))
    return finish([data(hloc(k,v),f)])
def foot_single(x,y):
    a=np.arange(64)*TAU/64.
    profile=((2.2,1.8,.08),(11.74,7.65,.08),(13.17,8.74,.161),(13.63,9.12,.38),
         (13.72,9.16,1.01),(13.56,9.01,1.52),(12.86,8.59,1.97),(11.67,7.79,2.39),
         (10.9,7.33,2.57),(7.20,4.88,2.57),(2.16,1.55,2.57))
    v,f=fast([stack(x+e(a,r,q,2.66)[:,0],y+e(a,r,q,2.66)[:,1],z+0.*a) for r,q,z in profile],len(a))
    return v,f
FEET={
  None:((-94.9,-37.),(94.9,-37.0),(-93.6,272.6),(93.6,272.6)),
  -1:((-273.,-302.3),(-273.,262.2)), 1:((273.,-302.3),(273.,262.2)),
  0:((-88.9,-301.3),(88.9,-301.3)),
}
def feet(k):return finish([foot_single(x,y) for x,y in FEET[k]])
MATS={
 "base":("Quiet Fold / warm pale seed-speckle polypropylene bed",(.339,.233,.142),.678,.095,"base"),
 "leaf":("Quiet Fold / desaturated almond-sage folding polymer",(.204,.219,.165),.661,.091,"leaf"),
 "trim":("Quiet Fold / dark bay hinge carriers",(.112,.126,.087),.656,.03,"trim"),
 "pin":("Quiet Fold / matte bronze bearing rivets",(.372,.222,.111),.380,.0,"brass"),
 "tpe":("Quiet Fold / cinnamon-smoke cushioning pads",(.131,.062,.039),.820,.13,"tpe"),
}
def design():
    yield "Base_fixed_working_deck","base",panel(None),None
    yield "Base_soft_table_bumpers","tpe",feet(None),None
    for k in (-1,1,0):
        d=TAG[k]
        yield d+"_Moving_vented_board","leaf",panel(k),None
        yield d+"_Moving_pin_bearings","trim",bearings(k,True),None
        yield d+"_Moving_grip_pad","tpe",feet(k),None
        yield "Fixed_"+d+"_Axle_sleeves","trim",bearings(k,False),None
        yield "Fixed_"+d+"_Solid_pin","pin",pin(k),None

def shirt_demo():
    # Geometry in this optional picture is the teaching swatch, not another
    # apparel asset. It has real cap sleeves and the two walls of a U-neck.
    Y=np.array((-296.,-279.2,-217.,-88.,19.,65.,99.3,118.1,151.,184.,211.,236.,246.))
    W=np.array((138.,143.5,146.4,147.9,144.6,146.1,155.,245.4,263.2,256.0,220.,172.,143.))
    s=np.unique(np.r_[np.linspace(Y[0],Y[-1],196),207.5,212.41,216.75])
    xx=np.linspace(0.,1.,55)
    recess=61.4*np.sqrt(np.maximum(0.,1.-((s-247.05)/40.4)**2))
    w=cubic(s,Y,W)
    G=[]
    for k in (-1,1):
        X=k*(recess[:,None]+(w-recess)[:,None]*xx+.24)
        y=s[:,None]+0.*X
        z=6.46+.410*np.cos(X/26.6+y/45.)+.417*np.sin(y/19.7+X/15.4)*S((abs(X)-76.)/116.)
        U=stack(X,y,z).reshape(-1,3);V=np.r_[U,U+np.asarray((0.,0.,1.42))]
        q=len(U);g=[]
        for i in range(len(s)-1):
            for j in range(len(xx)-1):
                p=i*len(xx)+j;g.append((p,p+1,p+1+len(xx),p+len(xx)))
        ed=list(range(len(xx)))+[i*len(xx)+len(xx)-1 for i in range(1,len(s))]+[(len(s)-1)*len(xx)+j for j in range(len(xx)-2,-1,-1)]+[i*len(xx) for i in range(len(s)-2,0,-1)]
        F=g+[tuple(q+t for t in a[::-1]) for a in g]+[(b,a,a+q,b+q) for a,b in zip(ed,ed[1:]+ed[:1])]
        G.append(data(V,F))
    return finish(G)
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
    rng=np.random.default_rng(249+len(k))
    micro=.016*rng.standard_normal(U.shape)
    if k=="brass":
        p.inputs["Metallic"].default_value=.78;p.inputs["Coat Weight"].default_value=.092
        micro+=.037*np.cos(TAU*(U*116+V*3.))
    elif k=="shirt":
        micro+=.100*np.cos(TAU*(U*77.+V*19.))*np.cos(TAU*V*59.)+.052*np.cos(TAU*U*64.)
    else:
        freckles=rng.standard_normal(U.shape)
        micro+=.043*np.cos(TAU*U*51.)*np.cos(TAU*V*47.)+.030*np.sin(TAU*(U*19.+V*37.))
        micro-=.080*np.maximum(0.,freckles-1.46)
    c=np.asarray(c)
    I=img(n+" / original molded material grain",c[None,None,:]*(1.+micro[:,:,None]))
    t=d.new("ShaderNodeTexImage");t.image=I;l.new(t.outputs["Color"],p.inputs["Base Color"])
    n0=d.new("ShaderNodeTexNoise");n0.inputs["Scale"].default_value=4662.;n0.inputs["Detail"].default_value=3.
    q=d.new("ShaderNodeTexCoord");l.new(q.outputs["Object"],n0.inputs["Vector"])
    bump=d.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.148 if k in ("base","leaf","tpe","shirt") else .066
    bump.inputs["Distance"].default_value=.000105
    l.new(n0.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,mids=None):
    v,f=g[:2]
    coordinates=g[2] if len(g)>2 else stack((v[:,0]+240.)/142.,(v[:,1]+404.)/191.)
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for q in materials:a.materials.append(q)
    if mids is not None:a.polygons.foreach_set("material_index",mids)
    u=a.uv_layers.new(name="Metric ventilated board and micro-textured polymer UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Unfolded working pose with padded bed and separate left, right and hem leaves. Shirt in presentation only."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        m=[mats[k]]
        o=obj(name,g,m,ids)
        if "Moving" in name:o["construction"]="Separate articulated component at its real pin, with a usable ventilated work surface."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H249 BUILD COMPLETE",out,flush=True)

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



def vents(Q):
    actual=0;D=(0.,0.,1.)
    choice={None:(45.,162.),-1:(-233.,-61.,126.,232.7),1:(-233.,-61.,126.,232.7),0:(-275.4,-172.83)}
    for k,p in choice.items():
        name="Base_fixed_working_deck" if k is None else TAG[k]+"_Moving_vented_board"
        v,T,_=Q[name];x0=0. if k in (None,0) else k*216.96
        for y in p:
            for dx in np.linspace(-9.7,9.7,8):
                for dy in np.linspace(-4.,4.,3):
                    h=ray(T,(x0+dx,y+dy,14.),(0.,0.,-1.),13.)
                    assert h is None,(name,x0+dx,y+dy,h)
                    actual+=1
            x=x0+38.
            a=ray(T,(x,y,15.),(0.,0.,-1.),13.);b=ray(T,(x,y,-2.),D,13.)
            assert a is not None and b is not None and 3.25<a[2]-b[2]<3.50
    return actual
def fit(Q,k):
    tag=TAG[k]
    CV,C,_=Q["Base_fixed_working_deck"];V,P,F=Q[tag+"_Moving_vented_board"]
    S,H,FH=Q[tag+"_Moving_pin_bearings"]
    X,T,_=Q["Fixed_"+tag+"_Axle_sleeves"]
    R,L,_=Q["Fixed_"+tag+"_Solid_pin"]
    other=[Q[TAG[j]+"_Moving_vented_board"][1] for j in (-1,1,0) if j!=k]
    A=(HEM_FIXED if not k else SIDE_FIXED);B=(HEM_MOV if not k else SIDE_MOV)
    probes=[];g0=[]
    for T1,T2 in ((A,T),(B,H)):
        for lo,hi in T1:
            u=.5*(lo+hi)
            for z in np.arange(68)*TAU/68.:
                origin=hloc(k,np.asarray(((0.,u,0.),)))[0]
                d=hloc(k,np.asarray(((np.cos(z),u,np.sin(z)),)))[0]-origin
                b=ray(T2,origin,d,4.0)
                h=ray(L,origin+d*2.96,-d,3.)
                assert b is not None and h is not None,(k,u,z,b,h)
                probes.append(float((b-h)@d))
    assert .162<min(probes)<max(probes)<.184,(k,min(probes),max(probes))
    absN=177.3*np.pi/180.;sign=1. if k<0 else -1.
    final=0.;measurements=0
    for a in np.linspace(0.,sign*absN,19):
        w=move(k,V,a);b=move(k,S,a)
        if hasattr(C,"overlap"):
            now=BVHTree.FromPolygons(w.tolist(),F,all_triangles=False)
            hm=BVHTree.FromPolygons(b.tolist(),FH,all_triangles=False)
            assert not C.overlap(now) and not T.overlap(hm),(k,a,"motion collision")
            for p in other:assert not p.overlap(now),(k,a,"adjacent leaf conflict")
        if abs(a)>1.e-8:
            mask=(abs(w[:,0])<105.)&(w[:,1]>-51.4)&(w[:,1]<285.)
            r=w[mask]
            if len(r):
                # Conservative maximum top across the entire center bed.
                z=float(r[:,2].min()-CV[:,2].max());assert z>4.1,(k,a,z)
                g0.append(z);measurements+=len(r)
                final=z
    assert final>5.38 and final<8.7 and len(g0)>5,(k,final,len(g0))
    ip=sorted(A+B)
    ax=min(b[0]-a[1] for a,b in zip(ip[:-1],ip[1:]))
    assert 2.1<ax<2.8
    return dict(independent_sweep_positions=19,axial_bay_clearance_mm=ax,straight_pin_radial_clearance_mm=[min(probes),max(probes)],
         real_round_bore_probes=len(probes),folded_leaf_to_central_deck_final_gap_mm=final,
         sample_points_above_central_deck=measurements,min_checked_fold_clearance_mm=min(g0))

def audit(out,mode):
    s=load(out,mode);r={"asset":ASSET,"mode":mode,"blender":bpy.app.version_string,"meshes":{}}
    D={n:k for n,k,_,_ in design()}
    Q={};mesh=[o for o in s.objects if o.type=="MESH"];assert len(mesh)==len(D)==17
    for o in mesh:
        name=o.name.split(".")[0];k=D[name]
        v=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        f=[tuple(z.vertices) for z in o.data.polygons]
        q=topology(v,f);w=normals(v,f);V=vol(v,f)
        assert q==0 and w==0 and V>20. and np.isfinite(v).all(),(name,q,w,V)
        assert o.data.uv_layers and len(o.data.materials)==1
        Q[name]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False),f)
        r["meshes"][name]={"verts":len(v),"faces":len(f),"bad_edges":q,"reversed_shared_edges":w,
                           "volume_mm3":V,"span_mm":np.ptp(v,axis=0).tolist()}
    r["mechanics"]={TAG[k]:fit(Q,k) for k in (-1,1,0)}
    r["real_vent_and_grip_aperture_probes"]=vents(Q)
    r["opened_product_mm"]=np.ptp(np.vstack([o[0] for o in Q.values()]),axis=0).tolist()
    raw=json.dumps(r,indent=2,allow_nan=False);F=out/f"audit-{mode}.json"
    if not F.exists():F.write_text(raw+"\n",encoding="utf8")
    print("H249 AUDIT PASS",mode,raw,flush=True)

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
        cotton=woven("Studio only / muted peach jersey folding sample",(.232,.081,.059),.834,.26,"shirt")
        parts=parts+[obj("Studio witness only unpacked cloth t-shirt",shirt_demo(),[cotton])]
    if view in ("motion","hem"):
        k=-1 if view=="motion" else 0
        angle=1.51 if k else -1.20
        trans=move(k,np.zeros((1,3)),angle)[0]*M
        for part in parts:
            if part.name.startswith(TAG[k]+"_Moving_"):
                part.rotation_euler.y=angle if k else 0.
                part.rotation_euler.x=0. if k else angle
                part.location=Vector(tuple(trans))
    bpy.context.view_layer.update()
    z=min((o.matrix_world@v.co).z for o in parts for v in o.data.vertices)
    for o in parts:o.location.z+=.00023-z
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=.8,location=(0,0,-.00009))
    stage=bpy.data.materials.new("Studio only / dark cocoa washroom counter")
    stage.diffuse_color=(.021,.017,.020,1.);stage.use_nodes=True
    p=stage.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.025,.017,.024,1.);p.inputs["Roughness"].default_value=.96
    n=stage.node_tree.nodes;l=stage.node_tree.links
    x=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1000.;b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.000055
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("Low long edge for brushed woven elastic",(-.456,-.472,.669),44.9,.312,.479,(1.,.934,.866)),
        ("Fine rear rim",(.366,.461,.583),40.7,.297,.441,(1.,.891,.819)),
        ("Quiet neutral fill across the woven surface",(.270,-.233,.354),11.9,.177,.275,(.898,.947,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,.001,.012))
    w=bpy.data.worlds.new("Studio only / dim warm window return")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.446,.424,.437,1.);b.inputs["Strength"].default_value=.092
    d=bpy.data.cameras.new("Quiet Fold / countertop product portrait")
    o=bpy.data.objects.new("Quiet Fold / countertop product portrait",d);s.collection.objects.link(o);s.camera=o
    d.type="ORTHO";d.clip_start=.001;d.clip_end=2.
    def at(p):
        C=np.asarray(p,dtype=float)*M;C[2]+=.00023-z
        return C
    if view=="use":
        o.location=(.243,-.392,1.181);aim(o,(0.,-.018,.005));framed(o,parts,size)
    elif view=="motion":
        o.location=(.228,-.485,.872);aim(o,(0.,-.011,.088));framed(o,parts,size)
    elif view=="hem":
        o.location=(.252,-.468,.862);aim(o,(0.,-.011,.085));framed(o,parts,size)
    elif view=="hero":
        o.location=(.261,-.475,1.064);aim(o,(0.,-.008,.005));framed(o,parts,size)
    elif view=="back":
        for part in parts:part.rotation_euler.x+=math.pi
        bpy.context.view_layer.update()
        f=min((part.matrix_world@v.co).z for part in parts for v in part.data.vertices)
        for part in parts:part.location.z+=.00023-f
        bpy.context.view_layer.update()
        o.location=(-.206,.367,.977);aim(o,(0.,.008,.005));framed(o,parts,size)
    else:
        C=at((-129.48,62.2,8.94))
        o.location=Vector(tuple(C+(-.148,-.062,.147)));aim(o,C);d.ortho_scale=.294
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.57
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H249 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","motion","hem","use"),nargs="?")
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
