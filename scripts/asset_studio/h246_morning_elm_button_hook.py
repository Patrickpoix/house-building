"""H246 Morning Elm: original single-purpose wooden button-hook dressing aid.
Functional references only, with no copied retail geometry or marks:
https://www.performancehealth.ca/button-hooks-device
https://www.essentialaids.com/dressing/button-hooks/button-hook-aid.html
Lacquered elm grip, dark bronze socket and one continuous polished spring-wire
button loop. A test shank button and actual buttonhole can appear only in the
optional photographs; they never belong to the saved model.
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

ASSET="H246";STEM="h246-morning-elm-button-hook";M=.001;TAU=math.tau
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


WIRE_R=.618;FORK_X=2.020;HP=39.25

def ellipse(a,x,z,n):
    c=np.cos(a);s=np.sin(a)
    return stack(x*np.sign(c)*abs(c)**(2./n),z*np.sign(s)*abs(s)**(2./n))
def turn(profile,loop=False,N=144):
    a=np.arange(N)*TAU/N;v=[];f=[];uv=[]
    for y,x,z,n,h in profile:
        q=ellipse(a,x,z,n)
        v.extend(stack(q[:,0],y+0.*a,q[:,1]+h))
        uv.extend(stack(.5+q[:,0]/25.+.13*np.cos(a),y/71.+.5+q[:,1]/49.))
    for j in range(len(profile) if loop else len(profile)-1):
        f+=rows(j*N,((j+1)%len(profile))*N,N)
    if not loop:f.extend((tuple(range(N)),tuple(range(len(v)-1,len(v)-N-1,-1))))
    return (*data(v,f),np.asarray(uv))
WOOD=[
 (-104.8,.83,.70,2.15,.97),(-104.65,2.82,2.19,2.23,.98),(-104.22,4.86,3.62,2.25,.99),
 (-103.4,7.04,5.28,2.30,1.05),(-102.3,8.94,6.61,2.39,1.14),(-100.7,10.47,7.88,2.49,1.23),
 (-98.8,11.56,8.75,2.54,1.34),(-96.2,12.42,9.44,2.55,1.43),(-92.47,13.16,9.93,2.54,1.54),
 (-87.0,13.84,10.29,2.50,1.59),(-80.6,14.08,10.61,2.47,1.51),(-73.9,14.13,10.69,2.44,1.34),
 (-66.3,13.84,10.47,2.42,1.14),(-58.,13.48,10.15,2.40,.93),(-50.9,13.01,9.86,2.43,.73),
 (-42.7,12.31,9.16,2.48,.44),(-35.2,11.44,8.65,2.51,.25),(-29.3,10.71,8.07,2.50,.08),
 (-24.4,10.14,7.69,2.48,-.01),(-20.2,9.60,7.27,2.40,-.06),(-17.,9.03,6.98,2.32,-.07),
 (-13.38,8.27,6.63,2.25,-.05),(-9.2,7.65,6.26,2.19,-.034),(-5.25,7.18,6.08,2.14,-.018),
 (-2.77,6.88,5.95,2.10,-.004),(-1.42,6.63,5.78,2.08,0.),(-.68,6.37,5.53,2.04,0.),
 (-.36,5.98,5.22,2.04,0.),(-.26,5.63,4.83,2.05,0.),(-.26,4.28,4.16,2.04,0.),
 (-.45,4.01,3.99,2.01,0.),(-.75,3.88,3.88,2.0,0.),(-1.39,3.804,3.804,2.0,0.),
 (-2.40,3.802,3.802,2.,0.),(-10.24,3.804,3.804,2.,0.),(-11.42,3.795,3.795,2.,0.),
 (-11.84,3.49,3.49,2.,0.),(-12.06,3.06,3.06,2.,0.),(-12.14,2.39,2.39,2.,0.),
 (-12.14,.836,.836,2.0,0.)
]
FERRULE=[
 (-11.24,3.61,3.61,2.,0.),(-11.05,3.743,3.743,2.,0.),(-10.66,3.752,3.752,2.,0.),
 (-1.49,3.754,3.754,2.,0.),(-.64,3.772,3.772,2.,0.),(-.40,4.10,4.044,2.02,0.),
 (-.335,4.73,4.618,2.04,0.),(-.31,5.39,4.82,2.06,0.),(-.24,5.98,5.19,2.04,0.),
 (-.112,6.21,5.34,2.04,0.),(.143,6.29,5.38,2.05,0.),(.539,6.30,5.40,2.06,0.),
 (1.04,6.19,5.35,2.06,0.),(1.59,6.02,5.24,2.07,0.),(2.59,5.76,5.04,2.10,0.),
 (3.78,5.49,4.84,2.13,0.),(5.00,5.29,4.69,2.14,0.),(5.35,5.26,4.66,2.13,0.),
 (5.49,5.29,4.69,2.13,0.),(5.67,5.36,4.77,2.12,0.),(5.94,5.36,4.77,2.10,0.),
 (6.08,5.28,4.72,2.10,0.),(6.11,5.19,4.65,2.10,0.),(6.41,5.18,4.64,2.10,0.),
 (6.48,5.27,4.72,2.10,0.),(6.67,5.31,4.73,2.10,0.),(7.02,5.26,4.69,2.10,0.),
 (7.33,5.06,4.53,2.08,0.),(7.51,4.77,4.32,2.08,0.),(7.57,4.39,4.05,2.06,0.),
 (7.55,3.92,3.83,2.04,0.),(7.40,3.60,3.54,2.02,0.),(7.15,3.411,3.409,2.,0.),
 (6.84,3.350,3.350,2.,0.),(4.19,3.350,3.350,2.,0.),(.56,3.348,3.348,2.,0.),
 (-.38,3.327,3.327,2.,0.),(-.78,3.306,3.306,2.,0.),(-2.49,3.303,3.303,2.,0.),
 (-10.67,3.314,3.314,2.,0.),(-11.05,3.344,3.344,2.,0.),(-11.24,3.379,3.379,2.,0.)
]
def smooth_grip():
    # Interpolate the artisan form longitudinally to reflect light without facets.
    J=np.asarray(WOOD);k=np.argmax(J[:,0]) # the nose/axial bore is already radiused
    s=np.linspace(J[0,0],J[26,0],241)
    ext=np.column_stack([s]+[cubic(s,J[:27,0],J[:27,j]) for j in range(1,5)])
    return turn(np.vstack((ext,J[27:])))
def bridge():
    # Two equal polar half-shells share the true x=0 internal partition; do not
    # cap that partition. Equiangular hole loops eliminate sliver triangles at
    # the superellipse cusp of the previous plate-generated blind-fit witness.
    a=np.arange(192)*TAU/192.;c=np.cos(a);s=np.sin(a)
    hull=-FORK_X*c+np.sqrt(3.276**2-(FORK_X*s)**2)
    edge=np.full(a.shape,np.inf)
    m=c < -1.e-9;edge[m]=-FORK_X/c[m]
    m=c > 1.e-9;edge[m]=(3.223-FORK_X)/c[m]
    hull=np.minimum(hull,edge)
    xz=stack(c,s)
    stations=[(-6.224,.716),(-6.190,.707),(-6.135,.687),(-6.058,.678)]
    stations.extend((float(y),.678) for y in np.linspace(-5.894,6.669,26))
    stations.extend(((6.804,.680),(6.886,.687),(6.962,.701),(7.016,.715),(7.040,.722)))
    Y0,Y1=stations[0][0],stations[-1][0]
    v=[];f=[];d={};A=len(a)
    def ring(y,r,si):
        r=np.broadcast_to(r,(A,));P=xz*r[:,None];P[:,0]+=FORK_X
        ids=[]
        for (x,z) in P:
            x=float(x)*si;z=float(z)
            if abs(x)<1.e-9:x=0.
            key=(round(x,8),round(y,8),round(z,8))
            if key not in d:d[key]=len(v);v.append((x,y,z))
            ids.append(d[key])
        return ids
    def join(U,W,si,outer=False):
        for i in range(A):
            j=(i+1)%A
            p=(U[i],W[i],W[j],U[j])
            if outer and all(v[k][0]==0. for k in p):continue
            f.append(p if si>0 else p[::-1])
    for si in (-1,1):
        inner=[ring(y,r,si) for y,r in stations]
        outer=[ring(y,hull,si) for y,_ in stations]
        for U,W in zip(inner,inner[1:]):join(U,W,si)
        for U,W in zip(outer[1:],outer):join(U,W,si,True)
        for y,R,U,W in ((Y0,stations[0][1],inner[0],outer[0]),
                        (Y1,stations[-1][1],inner[-1],outer[-1])):
            cross=[U]+[ring(y,R+(hull-R)*t,si) for t in (.21,.51,.81)]+[W]
            if y==Y0:cross.reverse()
            for p,q in zip(cross,cross[1:]):join(p,q,si)
    V,F=data(v,f)
    return V,F,stack(V[:,0]/8.+.5,V[:,2]/7.+.5)
def bez(P,n):
    t=np.linspace(0.,1.,n,endpoint=False);u=1.-t;t=t[:,None];u=u[:,None]
    return u**3*P[0]+3*u*u*t*P[1]+3*u*t*t*P[2]+t**3*P[3]
CTRL=np.array((
 (-2.020,-10.41,0.),(-2.020,-4.33,0.),(-2.020,1.73,0.),(-2.020,7.80,0.),
 (-2.020,11.80,0.),(-2.783,14.02,0.),(-3.46,17.34,0.),
 (-4.90,24.4,0.),(-7.47,27.81,0.),(-8.90,35.29,0.),
 (-10.33,42.77,0.),(-7.15,47.611,0.),(-4.43,52.73,0.),
 (-2.72,55.948,0.),(-2.061,62.31,0.),(0.,62.31,0.)))
def wire_axis():
    C=np.vstack([bez(CTRL[i:i+4],n) for i,n in zip((0,3,6,9,12),(109,112,163,185,185))]+[CTRL[-1][None,:]])
    return np.vstack((C,C[-2::-1]*np.array((-1.,1.,1.))))
def captured_position():
    a,b=55.,62.23
    for _ in range(36):
        c=.5*(a+b)
        d=np.min(np.linalg.norm(wire_axis()[:,:2]-np.array((0.,c)),axis=1))
        if d>1.904:a=c
        else:b=c
    return .5*(a+b)
HA=captured_position()
def hoop():
    P=wire_axis()
    T=unit(np.gradient(P,axis=0));N0=stack(-T[:,1],T[:,0],0.*T[:,0])
    a=np.arange(24)*TAU/24.
    rr=WIRE_R*(1.-.036*S((-10.01-P[:,1])/.44))
    V=P[:,None,:]+N0[:,None,:]*(rr[:,None,None]*np.cos(a)[None,:,None])
    V[:,:,2]+=rr[:,None]*np.sin(a)[None,:]
    v=V.reshape((-1,3));f=[]
    for i in range(len(P)-1):f+=rows(i*len(a),(i+1)*len(a),len(a))
    f.extend((tuple(range(len(a))),tuple(range(len(v)-1,len(v)-len(a)-1,-1))))
    U=stack(np.tile(np.linspace(0.,1.,len(a),endpoint=False),len(P)),np.repeat(P[:,1]/39.,len(a)))
    return (*data(v,f),U)
MATS={
 "wood":("Morning Elm / warm honey elm open-grain satin",(.324,.156,.069),.544,.0,"wood"),
 "bronze":("Morning Elm / smoked bronze tapered ferrule",(.237,.125,.053),.395,.0,"brass"),
 "steel":("Morning Elm / bright tumbled spring steel",(.479,.477,.466),.343,.0,"steel"),
 "base":("Morning Elm / recessed dark keyed anchor",(.074,.055,.045),.59,.0,"insert"),
}
def design():
    yield "Elm_palm_grip_with_blind_anchor_socket","wood",smooth_grip(),None
    yield "Stepped_through_bore_ferrule","bronze",turn(FERRULE,loop=True),None
    yield "Paired_axial_bores_anchor_bridge","base",bridge(),None
    yield "Continuous_round_wire_button_loop","steel",hoop(),None

def cloth_slit():
    def w(x):return cubic(x,[-43.,-39.,-31.,-15.,0.,14.,30.,39.,43.],
        [12.2,16.1,18.4,20.04,21.6,21.1,18.2,16.1,12.2])
    def z(x,y):return .135*np.sin(x/17.)+.13*np.cos(y/12.)-.13
    def h(x,y):return .397-.104*S((abs(y/w(x))-.88)/.12)
    return shape_plate(-43.,43.,w,z,h,[(.0,11.06,1.171,4.1)],231,26)

def cloth_base(cy):
    # A clean shaped fragment of the shirt placket under the shank witness.
    def w(x):return cubic(x,[-23.1,-21.8,-16.,-8.,0.,8.,16.,21.8,23.1],
           [8.6,12.3,14.3,15.92,16.4,15.93,14.32,12.30,8.6])
    def z(x,y):return -1.28+.035*np.sin(x/4.+y/6.)
    def h(x,y):return .338-.077*S((abs(y/w(x))-.9)/.1)
    v,f,u=shape_plate(-23.1,23.1,w,z,h,[],104,25)
    return v+np.array((-1.0,cy+1.,0.)),f,u

def button(cy):
    a=np.arange(160)*TAU/160.;v=[];uv=[];f=[]
    PP=((.36,-1.06),(1.61,-1.06),(1.80,-.976),(1.75,-.858),(1.32,-.68),(1.225,-.38),
      (1.203,.06),(1.205,.55),(1.34,.82),(1.89,.987),(5.15,1.04),(6.23,1.13),(6.62,1.22),
      (6.82,1.46),(6.89,1.77),(6.85,2.22),(6.72,2.53),(6.48,2.72),(6.17,2.79),(5.91,2.69),
      (5.62,2.54),(4.85,2.37),(3.69,2.29),(2.47,2.24),(.68,2.23))
    for r,z in PP:
        q=ellipse(a,r,r,2.0)
        v.extend(stack(q[:,0],q[:,1]+cy,z+0.*a))
        uv.extend(stack(q[:,0]/12.+.5,q[:,1]/12.+.5))
    n=len(a)
    for i in range(len(PP)-1):f+=rows(i*n,(i+1)*n,n)
    f.extend((tuple(range(n)),tuple(range(len(v)-1,len(v)-n-1,-1))))
    return (*data(np.asarray(v),f),np.asarray(uv))

def fabric_stack(cy):
    fixed=-1.610;ground=float(smooth_grip()[0][:,2].min())
    def W(x):return cubic(x,[-24.0,-22.8,-20.0,-11.,1.,12.,21.0,23.3,24.0],
       [11.3,13.3,15.9,17.4,17.8,17.3,15.9,13.3,11.3])
    def z(x,y):return np.broadcast_arrays(x,y)[0]*0.+(fixed+ground)*.5
    def H(x,y):
        return (fixed-ground)*.5*(.88+.12*(1.-S((abs(y/W(x))-.862)/.138)))
    v,f,u=shape_plate(-24.,24.,W,z,H,[],90,22)
    v=v+np.array((-1.,cy+1.,0.))
    return v,f,u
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
    U,V=np.meshgrid(np.arange(1024)/1024,np.arange(1024)/1024)
    rng=np.random.default_rng(246+len(k))
    noise=.014*rng.standard_normal(U.shape)
    if k=="wood":
        drift=.104*np.sin(TAU*V)+.041*np.cos(TAU*(2.*V+.2*np.sin(TAU*U)))
        grain=.123*np.sin(TAU*(5.*U+drift))+.080*np.cos(TAU*(13.*U+drift*.844))
        early=.051*np.cos(TAU*(28.*U+.17*np.sin(TAU*V*2.)))+.042*np.cos(TAU*(39.*U+drift*.24))
        pore=.028*np.sin(TAU*(7.*V+97.*U))+.035*np.cos(TAU*(77.*U+.641*np.sin(TAU*V*3.)))
        ff=grain+early+pore+noise
    elif k in ("brass","steel"):
        p.inputs["Metallic"].default_value=.83 if k=="steel" else .76
        p.inputs["Coat Weight"].default_value=.09
        ff=.034*np.cos(TAU*(U*117.+V*3.))+.022*np.cos(TAU*(U*101.+V*5.))+noise
    elif k=="fabric":
        ff=.100*np.cos(TAU*(U*59.+V*62.))+.071*np.cos(TAU*U*47.)+.041*rng.standard_normal(U.shape)
    else:
        ff=.032*np.sin(TAU*(29.*U+44.*V))+noise
    c=np.asarray(c)
    I=img(n+" / original elm or machined surface",c[None,None,:]*(1.+ff[:,:,None]))
    t=d.new("ShaderNodeTexImage");t.image=I;l.new(t.outputs["Color"],p.inputs["Base Color"])
    n0=d.new("ShaderNodeTexNoise");n0.inputs["Scale"].default_value=2956.;n0.inputs["Detail"].default_value=3.
    q=d.new("ShaderNodeTexCoord");l.new(q.outputs["Object"],n0.inputs["Vector"])
    bump=d.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.228 if k in ("wood","fabric") else .068
    bump.inputs["Distance"].default_value=.000086
    l.new(n0.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,mids=None):
    v,f=g[:2]
    coordinates=g[2] if len(g)>2 else stack((v[:,0]+240.)/142.,(v[:,1]+404.)/191.)
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for q in materials:a.materials.append(q)
    if mids is not None:a.polygons.foreach_set("material_index",mids)
    u=a.uv_layers.new(name="Long-grain elm, brushed bronze and wire UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Elm palm grip, chambered ferrule and continuous tailored wire loop. Cloth and button are presentation only."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        m=[mats[k]]
        o=obj(name,g,m,ids)
        if "Continuous" in name:o["construction"]="One continuous round wire, with two separate embedded feet and an eased distal catch."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H246 BUILD COMPLETE",out,flush=True)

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


def triangles(v,f):
    return np.asarray([v[[p[0],p[j],p[j+1]]] for p in f for j in range(1,len(p)-1)],dtype=float)

def section_xz(T,y):
    # Exact all triangle/plane intersections in the evaluated mesh, not a
    # silhouette or guessed diameters; sample away from axial ring joins.
    T=T[(T[:,:,1].min(axis=1)<y)&(T[:,:,1].max(axis=1)>y)]
    out=[]
    for q in T:
        hits=[]
        for a,b in zip(q,q[[1,2,0]]):
            if (a[1]<y)!=(b[1]<y):
                u=a+(b-a)*((y-a[1])/(b[1]-a[1]))
                hits.append(u[[0,2]])
        if len(hits)==2 and np.linalg.norm(hits[1]-hits[0])>1.e-8:out.append(hits)
    assert out,("empty xz section",y)
    return np.asarray(out)

def cross2(a,b):
    return a[...,0]*b[...,1]-a[...,1]*b[...,0]

def section_hit(X,c,d):
    e=X[:,1]-X[:,0];n=cross2(d,e);q=abs(n)>1.e-12
    v=X[q,0]-c
    t=cross2(v,e[q])/n[q];a=cross2(v,d)/n[q]
    hits=t[(t>1.e-8)&(a>=-1.e-8)&(a<=1.+1.e-8)]
    return None if not len(hits) else float(hits.min())

def bridge_wire_gap(P,F,TB,TF):
    stem=[];offaxis=[];samples=[];term=[]
    slice_y=(-6.177,-5.753,-4.876,-3.313,-2.284,-1.537,-.645,.311,
             1.195,2.486,3.847,5.664,6.529,6.854,6.951,7.004)
    for y in slice_y:
        X=section_xz(TB,y);Z=section_xz(TF,y)
        for si in (-1,1):
            c=np.array((si*FORK_X,0.))
            local=[];rr=[];ar=[]
            for a in (np.arange(61)+.327)*TAU/61.:
                d=np.asarray((np.cos(a),np.sin(a)))
                t=section_hit(X,c,d);w=section_hit(Z,c,d)
                assert t is not None and w is not None,(y,si,float(a),t,w,"real section missing radial wall")
                assert .672<t<.727 and .610<w<.621,(y,si,float(a),t,w,"separate real bore and wire")
                gap=t-w
                assert .049<gap<.116,(y,si,float(a),t,w,gap)
                local.append(gap);rr.append((t,w));ar.append(float(a))
            k=int(np.argmin(local));stem.extend(local)
            samples.append(dict(y_mm=y,stem_sign=si,bore_radius_range_mm=[min(x[0] for x in rr),max(x[0] for x in rr)],
                                clearance_range_mm=[local[k],max(local)],closest_angle_rad=ar[k]))
            # Native BVH cross-check: choose points at staggered, non-edge
            # angles, measure actual hit positions and compare to the sections.
            for a in (np.arange(13)+.416)*TAU/13.:
                d=np.asarray((np.cos(a),np.sin(a)));D=np.asarray((d[0],0.,d[1]));C=np.asarray((c[0],y,0.))
                expected=(section_hit(X,c,d),section_hit(Z,c,d))
                p=ray(P,C,D,1.22);b=ray(F,C+1.039*D,-D,1.15)
                for label,h,r in (("bore",p,expected[0]),("wire",b,expected[1])):
                    if h is None:
                        # Check both adjacent probe tracks before classifying a
                        # native shared edge; never guess the missing clearance.
                        hits=[]
                        for da in (-.000831,.000927):
                            u=np.asarray((np.cos(a+da),np.sin(a+da)));V=np.asarray((u[0],0.,u[1]))
                            q=ray(P,C,V,1.22) if label=="bore" else ray(F,C+1.039*V,-V,1.15)
                            rr=section_hit(X if label=="bore" else Z,c,u)
                            if q is not None:
                                err=abs(float((q-C)@V)-rr)
                                assert err<.006,(y,si,float(a),label,err)
                                hits.append(err)
                        assert hits,(y,si,float(a),label,"both staggered native tracks missed",r)
                        term.append(dict(y_mm=y,stem_sign=si,angle_rad=float(a),part=label))
                        offaxis.extend(hits)
                    else:
                        e=abs(float((h-C)@D)-r)
                        assert e<.006,(y,si,float(a),label,float((h-C)@D),r,e)
                        offaxis.append(e)
    return stem,samples,offaxis,term

def support(Q):
    W,D,P,F=[Q[k][1] for k in ("Elm_palm_grip_with_blind_anchor_socket","Stepped_through_bore_ferrule",
                              "Paired_axial_bores_anchor_bridge","Continuous_round_wire_button_loop")]
    dz=np.asarray((0.,0.,1.));dx=np.asarray((1.,0.,0.));dy=np.asarray((0.,1.,0.))
    hit=ray(W,(0.,5.,0.),-dy,27.)
    assert hit is not None and -12.25<hit[1]<-12.05,hit
    wood=[];plug=[];stem,sample,bvh_checks,edge_retries=bridge_wire_gap(P,F,
        triangles(Q["Paired_axial_bores_anchor_bridge"][0],Q["Paired_axial_bores_anchor_bridge"][2]),
        triangles(Q["Continuous_round_wire_button_loop"][0],Q["Continuous_round_wire_button_loop"][2]))
    for y in (-10.15,-8.11,-5.7,-2.59):
        for a in np.arange(52)*TAU/52.:
            u=np.asarray((np.cos(a),0.,np.sin(a)))
            c=np.asarray((0.,y,0.))
            w=ray(W,c,u,13.);h=ray(D,c+5.2*u,-u,5.3)
            assert w is not None and h is not None
            wood.append(float((w-h)@u))
    assert .036<min(wood)<max(wood)<.086,(min(wood),max(wood))
    for y in (.75,2.48,5.66):
        c=np.asarray((0.,y,0.))
        for a in np.arange(56)*TAU/56.:
            u=np.asarray((np.cos(a),0.,np.sin(a)))
            R=ray(D,c,u,8.)
            p=ray(P,c+5.*u,-u,5.05)
            assert p is not None and R is not None,(y,a,p,R)
            dif=float((R-p)@u);plug.append(dif)
    assert min(plug)>.031 and max(plug)<.47,(min(plug),max(plug))
    assert .032<min(stem)<max(stem)<.122,(min(stem),max(stem))
    for s in (-1,1):
        for a in np.arange(59)*TAU/59.:
            c=(s*FORK_X+.634*np.cos(a),8.3,.634*np.sin(a))
            assert ray(P,c,-dy,15.3) is None,("through anchor bore",s,a)
    return dict(wooden_socket_depth_mm=float(-hit[1]),ferrule_wood_radial_fit_mm=[min(wood),max(wood)],
        plug_ferrule_clearance_mm=[min(plug),max(plug)],wire_stem_bores_radial_gap_mm=[min(stem),max(stem)],
        two_bore_full_length_probes=118,anchor_slice_clearances=sample,
        measured_anchor_slice_rays=len(stem),bvh_crosscheck_probe_count=len(bvh_checks),
        bvh_crosscheck_max_error_mm=max(bvh_checks),bvh_staggered_edge_retry_positions=edge_retries)

def xy_slice(T,z):
    """Exact cutoff including coincident triangulation edges in the world Z plane."""
    e=1.1e-8
    D=T[:,:,2]-z
    T=T[(D.min(axis=1)<=e)&(D.max(axis=1)>=-e)]
    answer=[]
    for p in T:
        w=p[:,2]-z
        if np.all(abs(w)<=e):
            answer.extend((a[:2],b[:2]) for a,b in zip(p,p[[1,2,0]]) if np.linalg.norm(a[:2]-b[:2])>e)
            continue
        P=[a[:2] for a,t in zip(p,w) if abs(t)<=e]
        for a,b,i,j in zip(p,p[[1,2,0]],w,w[[1,2,0]]):
            if (i>e and j< -e) or (i< -e and j>e):P.append((a+(b-a)*(-i/(j-i)))[:2])
        if len(P)>=2:
            d=np.asarray(P);Q=np.linalg.norm(d[:,None,:]-d[None,:,:],axis=2)
            i,j=np.unravel_index(Q.argmax(),Q.shape)
            if Q[i,j]>e:answer.append((d[i],d[j]))
    assert answer,("no actual XY section",z)
    return np.asarray(answer)

def radial_first(P,c,d):
    e=P[:,1]-P[:,0];w=P[:,0]-c;q=cross2(d,e);ok=abs(q)>1.e-11
    t=cross2(w[ok],e[ok])/q[ok];u=cross2(w[ok],d)/q[ok]
    pp=t[(t>1.e-8)&(u>=-1.e-7)&(u<=1.+1.e-7)]
    col=(~ok)&(abs(cross2(w,d))<1.e-8)
    if col.any():
        tt=(P[col]-c)@d
        pp=np.r_[pp,tt[(tt>1.e-8)]]
    return None if not len(pp) else float(pp.min())

def rotate_witness_to_world(v):
    # Match Blender's float32 storage in metres before the audit proceeds in
    # millimetres; don't round a millimetre vertex after the ray is selected.
    return np.asarray(v*M,dtype=np.float32).astype(float)/M

class Columns:
    """Exact vertical support query over real triangles, with a 2D bin index."""
    def __init__(self,T,S):
        S=np.asarray(S,dtype=float);self.S=S
        P=T[:,0];U=T[:,1]-P;V=T[:,2]-P
        d=cross2(U[:,:2],V[:,:2]);g=abs(d)>1.e-10
        self.P=P[g];self.U=U[g];self.V=V[g];self.d=d[g]
        Q=T[g,:,:2]
        L=np.floor((Q.min(axis=1)-1.e-7)/S).astype(int);H=np.floor((Q.max(axis=1)+1.e-7)/S).astype(int)
        self.bins={}
        for k,(a,b) in enumerate(zip(L,H)):
            for i in range(a[0],b[0]+1):
                for j in range(a[1],b[1]+1):self.bins.setdefault((i,j),[]).append(k)
        self.bins={k:np.asarray(v,dtype=int) for k,v in self.bins.items()}
    def hits(self,xy,lo,hi):
        p=np.asarray(xy);key=tuple(np.floor(p/self.S).astype(int));i=self.bins.get(key)
        if i is None:return np.empty(0)
        a=self.P[i];u=self.U[i];v=self.V[i];D=self.d[i];x=p-a[:,:2]
        U=cross2(x,v[:,:2])/D;V=cross2(u[:,:2],x)/D
        Z=a[:,2]+U*u[:,2]+V*v[:,2]
        m=(U>=-2.e-8)&(V>=-2.e-8)&(U+V<=1.+2.e-8)&(Z>=lo)&(Z<=hi)
        return np.unique(np.round(Z[m],8))

def fit_aid(Q):
    V,F,f=Q["Continuous_round_wire_button_loop"]
    dz=np.asarray((0.,0.,1.));top=float(V[:,2].max());bottom=float(V[:,2].min())
    assert 1.19<top-bottom<1.26
    measure=float(np.ptp(V[:,0]));span=float(np.ptp(V[:,1]))
    assert 18.05<measure<21.00 and 72.6<span<74.1,(measure,span)
    vc,fc,uv=cloth_slit();vc=rotate_witness_to_world(vc);TC=triangles(vc,fc)
    G=BVHTree.FromPolygons(vc.tolist(),fc,all_triangles=False)
    C=Columns(TC,(1.46,.52));X=V[:,[0,2,1]]*np.asarray((1.,-1.,1.))
    slit=0;inset=0
    for t in np.linspace(18.2,62.88,17):
        A=X-np.asarray((0.,0.,t))
        if hasattr(G,"overlap"):
            W=BVHTree.FromPolygons(A.tolist(),f,all_triangles=True)
            assert not G.overlap(W),("real buttonhole edge-wise clearance",float(t))
        sample=A[(abs(A[:,2])<.68)][::3]
        for j,(x,y,z) in enumerate(sample):
            H=C.hits((x,y),-3.,3.)
            assert not len(H),(float(t),x,y,H.tolist(),"actual cloth triangle projects into wire path")
            if j%11==0:
                for dx,dy in ((.011,0.),(-.011,0.),(0.,.011),(0.,-.011)):
                    H=C.hits((x+dx,y+dy),-3.,3.)
                    assert not len(H),(float(t),x,y,dx,dy,H.tolist(),"neighboring inset slit column")
                    inset+=1
            slit+=1
    assert slit>340 and inset>100,(slit,inset)
    Vb,fb,uv=button(HA);Vb=rotate_witness_to_world(Vb);TB=triangles(Vb,fb)
    TF=triangles(V,f);WB=Columns(TB,(.92,.93));c0=np.asarray((0.,HA))
    # Five height slices now test the actual shank and loaded wire, including
    # the former z=0 reverse ray and four real adjacent thickness cuts.
    zs=(-.54413,-.28273,0.,.23719,.53137)
    w_sections={z:xy_slice(TF,z) for z in zs}
    b_sections={z:xy_slice(TB,z) for z in zs}
    angles=np.arange(96)*TAU/96.
    directions=np.column_stack((np.cos(angles),np.sin(angles)))
    for z,W in w_sections.items():
        for a in np.arange(128)*TAU/128.:
            d=np.asarray((np.cos(a),np.sin(a)))
            r=radial_first(W,np.asarray((0.,HP)),d)
            assert r is None or r>7.05,(z,float(a),r,"real button cap loading passage")
    shank=[];widthsin=[]
    for z in zs:
        W=w_sections[z];B=b_sections[z]
        rb=[radial_first(B,c0,d) for d in directions]
        assert all(r is not None and 1.19<r<1.85 for r in rb),(z,rb)
        for y in np.linspace(HP,HA,21):
            c=np.asarray((0.,y));local=[]
            for a,d,q in zip(angles,directions,rb):
                w=radial_first(W,c,d)
                r=(w if w is not None else 24.)-q
                assert r>.038,(z,float(y),float(a),w,q,r,"real shank travel")
                local.append(r)
            i=int(np.argmin(local))
            widthsin.append(dict(wire_z_mm=z,loading_y_mm=float(y),closest_angle_rad=float(angles[i]),
                true_shank_radial_gap_mm=local[i],witness_shank_radius_mm=rb[i]))
            if abs(y-HA)<.011:shank.extend(local)
    over=[];W=w_sections[0.]
    for a in np.arange(69)*TAU/69.:
        d=np.asarray((np.cos(a),np.sin(a)));n=radial_first(W,c0,d)
        if n is None or n>=18.:continue
        p=c0+6.72*d;B=WB.hits(p,0.,5.)
        assert len(B) and 1.19<B[0]<2.80,(p,B.tolist(),"real button rim lower surface")
        # Recheck a small square inward from the nominal rim and either
        # side of a facet; no single triangle edge controls cap retention.
        for du,dv in ((-.009,-.008),(-.009,.008),(.009,-.008),(.009,.008)):
            Q0=WB.hits(p+np.array((du,dv)),0.,5.)
            assert len(Q0) and abs(Q0[0]-B[0])<.060,(p,du,dv,Q0.tolist(),B.tolist())
        if n<5.7:over.append(float(B[0]-top))
    assert .050<min(shank)<.143 and len(over)>28 and min(over)>.45,(HA,min(shank),len(over),min(over))
    # Diagnose the old witness without allowing a native miss to overrule a
    # proven triangulated cut. Any real native hit must confirm the section.
    Bvh=BVHTree.FromPolygons(Vb.tolist(),fb,all_triangles=False)
    old_miss=[];cross=[]
    z=0.;S=b_sections[z]
    for a,d in zip(angles,directions):
        u=np.asarray((d[0],d[1],0.));R=radial_first(S,c0,d);p=np.r_[c0,z]
        q=ray(Bvh,p+2.9*u,-u,3.)
        if q is None:
            old_miss.append(dict(angle_rad=float(a),button_center_y_mm=HA,wire_z_mm=z,
                ray_origin_mm=(p+2.9*u).tolist(),exact_triangle_contact_mm=(p+R*u).tolist()))
        else:
            e=abs(float((q-p)@u)-R);assert e<.006,(float(a),R,q,e)
            cross.append(e)
    # Cross-check at staggered height and angle as a numerical diagnostic.
    nb=[];w0=-.28273
    tfb=[(p[0],p[i],p[i+1]) for p in fb for i in range(1,len(p)-1)]
    Stable=BVHTree.FromPolygons(Vb.tolist(),tfb,all_triangles=True)
    for a in (np.arange(31)+.413)*TAU/31.:
        d=np.asarray((np.cos(a),np.sin(a)));u=np.r_[d,0.];p=np.r_[c0,w0]
        R=radial_first(b_sections[w0],c0,d);q=ray(Stable,p+2.81*u,-u,3.)
        if q is not None:
            e=abs(float((q-p)@u)-R);assert e<.006,(float(a),R,q,e)
            nb.append(e)
    assert len(nb)>20,("off-edge native calibration did not agree often enough",len(nb),len(old_miss))
    return dict(loop_plane_width_mm=measure,loop_round_wire_thickness_mm=top-bottom,
        real_edgewise_buttonhole_movements=17,real_slit_probes=slit,reinforced_inset_slit_probes=inset,
        shank_loading_positions=21,shank_passage_compass_probes=21*96*len(zs),catch_center_y_mm=HA,
        caught_shank_min_clearance_mm=min(shank),caught_button_edge_min_height_above_wire_mm=min(over),
        cap_entry_compass_probes=128*len(zs),attached_cap_rim_columns=len(over),measured_shank_sections=widthsin,
        exact_old_reverse_witnesses_recovered=old_miss,
        measured_old_bvh_successes=len(cross),calibration_off_edge_bvh_hits=len(nb),calibration_bvh_max_error_mm=max(nb+cross))

def audit(out,mode):
    s=load(out,mode);r={"asset":ASSET,"mode":mode,"blender":bpy.app.version_string,"meshes":{}}
    if hasattr(bpy,"context"):bpy.context.view_layer.update()
    D={n:k for n,k,_,_ in design()}
    Q={};mesh=[o for o in s.objects if o.type=="MESH"];assert len(mesh)==len(D)==4
    for o in mesh:
        name=o.name.split(".")[0];k=D[name]
        v=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        f=[tuple(z.vertices) for z in o.data.polygons]
        q=topology(v,f);w=normals(v,f);V=vol(v,f)
        assert q==0 and w==0 and V>20. and np.isfinite(v).all(),(name,q,w,V)
        assert o.data.uv_layers and len(o.data.materials)==1
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(z.vertices) for z in o.data.loop_triangles]
        else:t=[(p[0],p[i],p[i+1]) for p in f for i in range(1,len(p)-1)]
        Q[name]=(v,BVHTree.FromPolygons(v.tolist(),t,all_triangles=True),t)
        r["meshes"][name]={"verts":len(v),"faces":len(f),"bad_edges":q,"reversed_shared_edges":w,
           "volume_mm3":V,"span_mm":np.ptp(v,axis=0).tolist()}
    r["assembly"]=support(Q);r["mechanics"]=fit_aid(Q)
    r["total_length_mm"]=float(np.ptp(np.vstack([x[0] for x in Q.values()])[:,1]))
    assert 167.5<r["total_length_mm"]<168.,r["total_length_mm"]
    raw=json.dumps(r,indent=2,allow_nan=False);F=out/f"audit-{mode}.json"
    if not F.exists():F.write_text(raw+"\n",encoding="utf8")
    print("H246 AUDIT PASS",mode,raw,flush=True)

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
        # The seated shank and its garment patch only establish the task at
        # photographic scale; neither is written into a delivered model.
        d=woven("Studio only / washed sage shirt placket",(.124,.162,.161),.87,.19,"fabric")
        k=woven("Studio only / warm oyster shank button",(.512,.359,.208),.377,.0,"oyster")
        g=woven("Studio only / folded underlying fabric swatch",(.089,.112,.109),.874,.20,"fabric")
        parts=parts+[obj("Studio witness only folded cloth rest",fabric_stack(HA),[g]),
                     obj("Studio witness only shirt placket",cloth_base(HA),[d]),
                     obj("Studio witness only seated oyster button",button(HA),[k])]
    bpy.context.view_layer.update()
    z=min((o.matrix_world@v.co).z for o in parts for v in o.data.vertices)
    for o in parts:o.location.z+=.00023-z
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=.8,location=(0,0,-.00009))
    stage=bpy.data.materials.new("Studio only / soft smoked dark walnut textile")
    stage.diffuse_color=(.021,.017,.020,1.);stage.use_nodes=True
    p=stage.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.025,.021,.020,1.);p.inputs["Roughness"].default_value=.96
    n=stage.node_tree.nodes;l=stage.node_tree.links
    x=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1000.;b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.000055
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("Low long edge for brushed woven elastic",(-.115,-.117,.159),3.88,.068,.113,(1.,.934,.866)),
        ("Fine rear rim",(.131,.114,.141),3.72,.071,.135,(1.,.891,.819)),
        ("Quiet neutral fill across the woven surface",(.104,-.051,.094),.86,.058,.089,(.898,.947,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,.001,.012))
    w=bpy.data.worlds.new("Studio only / dim warm window return")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.446,.424,.437,1.);b.inputs["Strength"].default_value=.092
    d=bpy.data.cameras.new("Morning Elm / dressing-tool portrait")
    o=bpy.data.objects.new("Morning Elm / dressing-tool portrait",d);s.collection.objects.link(o);s.camera=o
    d.type="ORTHO";d.clip_start=.001;d.clip_end=2.
    def at(p):
        C=np.asarray(p,dtype=float)*M;C[2]+=.00023-z
        return C
    if view=="use":
        C=at((0.,51.5,.65))
        o.location=Vector(tuple(C+(.093,.062,.116)));aim(o,C);d.ortho_scale=.119
    elif view=="handle":
        C=at((0.,-46.,4.43))
        o.location=Vector(tuple(C+(-.092,-.034,.130)));aim(o,C);d.ortho_scale=.157
    elif view=="hero":
        o.location=(.092,-.164,.317);aim(o,(0.,-.022,.010));framed(o,parts,size)
    elif view=="back":
        for part in parts:part.rotation_euler.x+=math.pi
        bpy.context.view_layer.update()
        f=min((part.matrix_world@v.co).z for part in parts for v in part.data.vertices)
        for part in parts:part.location.z+=.00023-f
        bpy.context.view_layer.update()
        o.location=(-.075,.157,.263);aim(o,(0.,.021,.013));framed(o,parts,size)
    else:
        C=at((0.,40.56,.10))
        o.location=Vector(tuple(C+(-.047,.033,.091)));aim(o,C);d.ortho_scale=.098
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.59
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H246 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","handle","use"),nargs="?")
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
