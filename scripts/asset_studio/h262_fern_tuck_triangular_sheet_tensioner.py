"""H262 Fern Tuck: original three-way fitted-sheet corner tensioner.
Function reference only, not a duplicate of any marketed design or claims:
https://gorillagrip.com/products/bed-sheet-straps
One assembled three-ended corner unit: woven elastic with reverse returns,
three open double-slot length keepers, and hinged padded clamp geometry.
Sheet coupons in use imagery are temporary presentation witnesses only.
Validated as edited geometry, not for strength or fit to a specified mattress.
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
import numpy as np

ASSET="H262";STEM="h262_fern_tuck_triangular_sheet_tensioner";M=.001;TAU=math.tau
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



def plate_builder():
    v=[];i={};f=[]
    def point(x):
        k=tuple(np.round(x,8))
        if k not in i:i[k]=len(v);v.append(k)
        return i[k]
    def batch(points):return [point(q) for q in points]
    def strip(a,b):
        f.extend((a[j],b[j],b[(j+1)%len(a)],a[(j+1)%len(a)]) for j in range(len(a)))
    def close(a,b):
        f.extend((a[j],a[j+1],b[j+1],b[j]) for j in range(len(a)-1))
    def mesh():return data(v,f)
    return batch,strip,close,mesh

HUB=np.array((0.,34.,0.))
BR=(("Left",-147.,191.2,97.1),("Corner",-90.,207.4,102.2),("Right",-33.,191.2,97.1))
JY=7.41;JZ=8.17;OPEN=math.radians(23.)
MATS={
 "band":("Fern Tuck / muted warm fern herringbone textile elastic",(.136,.206,.144),.71,.23,"linen"),
 "hub":("Fern Tuck / amber soot thermoplastic center and slides",(.119,.082,.059),.681,.0,"base"),
 "copper":("Fern Tuck / hand-satin muted copper-plate appliance hardware",(.355,.205,.118),.418,.0,"brass"),
 "rim":("Fern Tuck / cocoa-fleck molded keeper side rims",(.208,.136,.092),.627,.0,"stone"),
 "dark":("Fern Tuck / low-pressure cocoa composite clamp inserts",(.103,.073,.051),.746,.0,"rubber"),
 "st":("Fern Tuck / matching pale fern bar-tack thread",(.248,.287,.211),.822,.26,"shirt"),
}
def basis(a):
    a=math.radians(a);return np.array((math.cos(a),math.sin(a),0.)),np.array((-math.sin(a),math.cos(a),0.))
def raw(V,a):
    u,t=basis(a);return V[...,0,None]*t+V[...,1,None]*u+V[...,2,None]*np.array((0.,0.,1.))+HUB
def loc(V,a):
    u,t=basis(a);v=V-HUB
    return np.stack((v@t,v@u,v[...,2]),axis=-1)
def stage(g,a):
    v,f,uv=g;v,f=data(raw(v,a),f);return v,f,uv
def angleclip(V,L,a):
    P=np.array((0.,L+JY,JZ));c=math.cos(a);s=math.sin(a)
    return (V-P)@np.array(((1.,0.,0.),(0.,c,-s),(0.,s,c))).T+P
def lathe(P,N=100,loop=False,style=(1.,1.,.82),c=(0.,0.,0.),axis=2):
    a=np.arange(N)*TAU/N;dx=np.sign(np.cos(a))*abs(np.cos(a))**style[2]
    dy=np.sign(np.sin(a))*abs(np.sin(a))**style[2]
    v=[];f=[]
    for z,r in P:
        nx,ny=(r,r) if np.isscalar(r) else r
        x=dx*nx*style[0];y=dy*ny*style[1]
        v.extend(stack(z+0.*a,x,y) if axis==0 else stack(x,y,z+0.*a))
    for i in range(len(P) if loop else len(P)-1):f+=rows(i*N,((i+1)%len(P))*N,N)
    if not loop:f.extend((tuple(range(N)),tuple(range(len(v)-1,len(v)-1-N,-1))))
    v,f=data(np.asarray(v)+np.asarray(c),f)
    return v,f,stack(np.tile(a/TAU,len(P)),(v[:,2]+.31*v[:,1])/18.)
def hub():
    P=((1.54,11.69),(1.54,15.22),(1.65,16.64),(2.01,17.19),(2.63,17.39),(3.72,17.29),
      (4.74,16.91),(5.42,16.17),(5.68,15.06),(5.75,12.4),(5.8,9.1),(5.79,4.4),(5.78,1.82))
    v,f,uv=lathe(P,114,style=(1.188,1.093,.84))
    v[:,1]+=HUB[1];return v,f,uv
def slot(s,outer="hub"):
    a=1.06 if outer=="hub" else 1.00
    P=((2.94,(8.22,2.61)),(2.24,(8.32,2.76)),(2.06,(8.53,2.95)),
       (2.06,(10.14,3.96*a)),(2.21,(10.66,4.36*a)),(2.63,(10.94,4.59*a)),
       (4.63,(10.89,4.55*a)),(5.24,(10.47,4.22*a)),(5.39,(9.87,3.87*a)),
       (5.31,(8.56,3.00)),(5.10,(8.32,2.79)),(4.63,(8.23,2.69)),(3.47,(8.21,2.63)))
    return lathe(P,116,True,c=(0.,s,0.))
def slide(s):
    add,strip,close,mesh=plate_builder();N=15;t=np.arange(N)/N
    for k,(lo,hi) in enumerate(((-9.,0.),(0.,9.))):
        x=np.r_[-11.81+23.62*t,11.81+0.*t,11.81-23.62*t,-11.81+0.*t]
        y=np.r_[lo+0.*t,lo+(hi-lo)*t,hi+0.*t,hi-(hi-lo)*t];x*=1.-.085*(abs(y)/9.)**5.
        cc=.5*(lo+hi);a=np.arctan2((y-cc)/3.39,x/8.00)
        U=np.sign(np.cos(a))*abs(np.cos(a))**.67;V=np.sign(np.sin(a))*abs(np.sin(a))**.67
        A=add(stack(x,y+s,5.48+0.*x));B=add(stack(x*.988,y*.993+s,1.89+0.*x))
        J=[A]
        for z,wx,wy in ((5.46,8.60,3.50),(5.14,8.38,3.25),(4.55,8.29,3.02),
                         (2.57,8.30,3.02),(2.01,8.49,3.16),(1.89,8.62,3.35)):
            J.append(add(stack(wx*U,s+cc+wy*V,z+0.*x)))
        J.append(B)
        for q,r in zip(J[:-1],J[1:]):strip(q,r)
        close(A[N:2*N+1],B[N:2*N+1])
        close([A[j%(4*N)] for j in range(3*N,4*N+1)],[B[j%(4*N)] for j in range(3*N,4*N+1)])
        if k==0:close(A[0:N+1],B[0:N+1])
        if k==1:close(A[2*N:3*N+1],B[2*N:3*N+1])
    v,f=mesh();return v,f,stack((v[:,0]+12.)/24.,(v[:,1]-s+9.1)/18.2)
def profpath(P,N):
    P=np.asarray(P,float);arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    t=np.linspace(0.,arc[-1],N)
    return stack(cubic(t,arc,P[:,0]),cubic(t,arc,P[:,1]),cubic(t,arc,P[:,2]))
def ribbon(P,wide=7.52,th=.54,N=684):
    P=profpath(P,N);T=unit(np.gradient(P,axis=0));C=np.array((1.,0.,0.))
    B=unit(np.cross(T,C));V=unit(np.cross(B,T))
    a=np.arange(56)*TAU/56;dx=np.sign(np.cos(a))*abs(np.cos(a))**.47
    dy=np.sign(np.sin(a))*abs(np.sin(a))**.79
    ratio=np.arange(len(P))/(len(P)-1)
    f0=.926+.074*S(ratio/.03)*S((1.-ratio)/.03)
    ww=np.broadcast_to(wide(P) if callable(wide) else wide,(len(P),))
    X=P[:,None,:]+(ww*f0)[:,None,None]*dx[None,:,None]*V[:,None,:]+th*dy[None,:,None]*B[:,None,:]
    f=[]
    for i in range(len(P)-1):f+=rows(i*len(a),(i+1)*len(a),len(a))
    f.extend((tuple(range(len(a))),tuple(range(X.size//3-1,X.size//3-1-len(a),-1))))
    v,f=data(X.reshape((-1,3)),f)
    uv=stack(np.tile(.5+.5*dx,len(P)),np.repeat(np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]/25.,len(a)))
    return v,f,uv
def web(L,M0):
    P=((0.,33.20,6.32),(0.,29.34,6.35),(0.,26.18,6.42),(0.,23.07,6.38),
       (0.,22.47,5.94),(0.,22.05,5.12),(0.,21.88,4.14),(0.,21.92,3.77),
       (0.,22.03,2.84),(0.,22.18,1.69),(0.,23.34,1.08),(0.,26.60,.88),
       (0.,32.58,.872),(0.,45.51,1.21),(0.,M0-17.8,1.12),(0.,M0-8.87,.917),
       (0.,M0-5.78,1.23),(0.,M0-4.78,1.79),(0.,M0-4.48,2.81),
       (0.,M0-4.43,4.50),(0.,M0-4.26,5.77),(0.,M0-3.36,6.39),(0.,M0-.15,6.64),
       (0.,M0+3.25,6.58),(0.,M0+4.05,5.91),(0.,M0+4.46,4.90),
       (0.,M0+4.49,3.01),(0.,M0+4.72,1.69),(0.,M0+5.81,1.09),
       (0.,M0+9.99,.92),(0.,M0+21.8,1.01),(0.,L-28.,1.09),(0.,L-15.03,.866),
       (0.,L-12.48,1.14),(0.,L-11.82,1.73),(0.,L-11.59,2.74),
       (0.,L-11.57,3.74),(0.,L-11.62,4.43),(0.,L-11.69,5.32),
       (0.,L-12.17,6.09),(0.,L-13.24,6.47),(0.,L-16.73,6.42),
       (0.,L-21.45,6.21),(0.,L-24.18,6.18))
    return ribbon(P)
def stitchline(s,z):
    p=[]
    for d in (-.87,.89):
        for x in np.linspace(-6.26,6.26,15):
            m=lathe(((z-.114,.081),(z-.108,.191),(z,.253),(z+.108,.179),(z+.124,.068)),36,style=(1.1,.84,1.),c=(x,s+d,0.))
            p.append(m)
    v,f=concat([q[:2] for q in p]);return v,f,np.vstack([q[2] for q in p])
def loft(P,N=116):
    a=np.arange(N)*TAU/N;X=np.sign(np.cos(a))*abs(np.cos(a))**.75;Z=np.sign(np.sin(a))*abs(np.sin(a))**.54
    V=[];F=[]
    for u,z,rx,rz in P:V.extend(stack(rx*X,u+0.*X,z+rz*Z))
    for i in range(len(P)-1):F+=rows(i*N,(i+1)*N,N)
    F.extend((tuple(range(N)),tuple(range(len(V)-1,len(V)-1-N,-1))))
    v,f=data(V,F);return v,f,stack(np.tile(a/TAU,len(P)),v[:,1]/41.)
def jaw(L,up):
    if up:
        P=((-2.8,11.02,1.2,1.13),(-2.1,11.19,4.29,1.60),(-.9,11.17,6.27,1.89),
         (1.68,11.02,6.64,2.04),(5.01,10.61,6.76,2.16),(7.52,10.49,6.83,2.13),
         (9.74,10.38,6.95,1.87),(12.12,10.01,7.17,1.69),(14.91,9.63,7.49,1.40),
         (18.43,9.65,7.73,1.29),(21.33,9.69,7.75,1.31),(23.06,9.47,7.26,1.29),
         (24.12,9.29,6.35,1.11),(25.13,9.12,5.31,.90),(25.52,9.02,3.56,.63))
    else:
        P=((-8.23,3.6,2.45,.61),(-7.5,3.65,4.88,.92),(-6.1,3.64,6.76,1.16),
         (-4.,3.65,8.12,1.45),(-1.27,3.64,8.59,1.81),(3.11,3.48,8.91,2.01),
         (6.38,3.44,9.04,2.02),(9.78,3.32,9.0,2.17),(13.03,3.18,8.86,2.20),
         (16.32,3.20,8.71,2.25),(20.45,3.23,8.49,2.19),(23.38,3.24,8.19,2.10),
         (25.01,3.21,7.40,1.93),(26.48,3.14,6.26,1.64),(27.28,3.08,4.89,1.18))
    return loft([(L+u,z,w,h) for u,z,w,h in P])
def pad(L,up):
    P=((13.82,.80,.56),(14.17,4.09,.86),(14.64,6.28,.992),(15.48,6.88,1.077),
      (18.17,7.07,1.111),(20.70,7.04,1.081),(22.52,6.92,1.012),(24.02,6.64,.916),
      (24.65,5.80,.757),(25.02,4.63,.611),(25.21,2.82,.434))
    cen=8.147 if up else 5.32
    return loft([(L+u,cen,wx,rz*.83) for u,wx,rz in P])
def eye(L,a,b):
    P=((a,1.292),(a+.18,1.235),(a+.47,1.19),(b-.47,1.19),(b-.18,1.235),
      (b,1.292),(b+.022,1.70),(b-.16,2.12),(b-.47,2.36),(b-.74,2.44),
      (a+.74,2.44),(a+.47,2.35),(a+.16,2.12),(a-.022,1.69))
    return lathe(P,112,True,style=(1.,1.,1.),c=(0.,L+JY,JZ),axis=0)
def shaft(L):
    P=((-10.31,.73),(-10.29,1.01),(-10.18,1.29),(-10.01,1.45),(-9.71,1.45),
      (-9.51,1.08),(-9.31,1.002),(-6.8,1.019),(.0,1.014),(6.8,1.019),
      (9.31,1.002),(9.51,1.08),(9.71,1.45),(10.01,1.45),(10.18,1.29),(10.29,1.01),(10.31,.73))
    return lathe(P,110,False,style=(1.,1.,1.),c=(0.,L+JY,JZ),axis=0)
def cheek(L,side):
    # Overmolded hinge ear anchors, deliberately grounded in the lower jaw.
    x=side*7.57
    P=((-1.3,.41),(-1.16,.82),(-.92,1.24),(-.60,1.61),(-.24,1.79),(0.,1.85),
       (.24,1.79),(.6,1.61),(.92,1.24),(1.16,.82),(1.30,.41))
    return lathe(P,86,c=(x,L+JY,5.64),style=(1.16,1.22,.70))
def coupon(L):
    P=((0.,L+16.51,6.72),(0.,L+19.17,6.73),(0.,L+22.46,6.76),(0.,L+25.44,6.73),
       (0.,L+29.01,6.61),(0.,L+34.28,6.14),(.18,L+40.,5.44),
       (1.6,L+47.,4.10),(2.42,L+51.9,3.52))
    return ribbon(P,lambda V:5.99+17.1*S((V[:,1]-L-30.3)/19.1),.37,140)
def design():
    yield "Three_branch_central_overmould_with_matte_rounded_crown","hub",hub(),None
    for n,a,L,S0 in BR:
        def part(id,k,g):return f"{n}_{id}",k,stage(g,a),None
        yield part("central_true_threading_eye","rim",slot(21.96))
        yield part("length_slide_two_true_slots","hub",slide(S0))
        yield part("continuous_three_return_woven_elastic","band",web(L,S0))
        yield part("two_reverse_seam_rows_near_hub","st",stitchline(29.33,6.85))
        yield part("two_reverse_seam_rows_near_hook","st",stitchline(L-20.95,6.70))
        yield part("clip_rear_true_threading_eye","copper",slot(L-11.83,"end"))
        yield part("moulded_low_fixed_jaw","copper",jaw(L,False))
        yield part("upper_jaw","copper",jaw(L,True))
        yield part("lower_pad_with_soft_contact","dark",pad(L,False))
        yield part("upper_pad","dark",pad(L,True))
        yield part("fixed_left_bored_hinge_ear","copper",eye(L,-9.43,-6.93))
        yield part("fixed_right_bored_hinge_ear","copper",eye(L,6.93,9.43))
        yield part("moving_hinge_bore","rim",eye(L,-6.73,6.73))
        yield part("actual_hinge_axle_with_eased_ends","copper",shaft(L))
        yield part("jaws_new_left_tang","copper",cheek(L,-1.))
        yield part("jaws_new_right_tang","copper",cheek(L,1.))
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
    if k in ("smoke","water"):
        p.inputs["Transmission Weight"].default_value=.76 if k=="smoke" else .62
        p.inputs["IOR"].default_value=1.451 if k=="smoke" else 1.333
        p.inputs["Coat Weight"].default_value=.092 if k=="smoke" else .01
        return m
    if k=="indicator":
        p.inputs["Emission Color"].default_value=(*c,1.);p.inputs["Emission Strength"].default_value=.38
        return m
    if k in ("metal","shadow"):
        p.inputs["Metallic"].default_value=.82
        return m
    U,V=np.meshgrid(np.arange(768)/768,np.arange(768)/768)
    rng=np.random.default_rng(252+len(k))
    micro=.016*rng.standard_normal(U.shape)
    if k=="stone":
        grid=rng.standard_normal((768,768)); micro+=.061*np.sin(TAU*(U*9+V*4))+.058*np.cos(TAU*(U*11.-V*13.))
        micro+=.047*grid-.26*np.maximum(0.,grid-2.11)
    elif k in ("cedar","wood"):
        dx=U-.573;dy=V-.294;R=np.sqrt((dx*1.43)**2+(dy*.51)**2)
        W=U+.027*np.sin(TAU*(.86*V+U*.87))+.014*np.sin(TAU*(2.2*V+U*1.3))
        W+=.027*np.exp(-R*15.)*np.sin(TAU*(U*24.+V*.72))
        ph=TAU*(W*37.+.34*np.sin(TAU*V*1.06))
        ring=np.cos(ph);early=np.maximum(0.,np.cos(ph+.36))**5.
        micro+=.148*ring-.142*early+.077*np.cos(ph*2.14)+.044*np.cos(TAU*(U*91.+V*5.1))
        micro+=.211*np.cos(R*96.+.35*np.sin(U*59.))*np.exp(-R*14.5)-.327*np.exp(-R*22.)
        micro+=.101*np.sin(TAU*(1.35*U+.14*V))
    elif k=="linen":
        micro+=.113*np.cos(TAU*(U*34.+V*108.))*np.cos(TAU*V*115.)+.059*np.cos(TAU*U*55.)
        micro+=.16*np.exp(-((U-.122)/.036)**2)+.16*np.exp(-((U-.885)/.036)**2)
    elif k in ("brass","bronze"):
        p.inputs["Metallic"].default_value=.78 if k=="brass" else .73;p.inputs["Coat Weight"].default_value=.092
        micro+=.037*np.cos(TAU*(U*116+V*3.))
    elif k=="alder" or k=="wood":
        phase=TAU*(U*32.+.13*np.sin(TAU*(V*1.72+U*.15)))
        micro+=.152*np.cos(phase)+.064*np.cos(phase*2.81)+.039*np.cos(TAU*(U*97.+V*6.))
    elif k=="rubber":
        micro+=.077*np.cos(TAU*(U*112.+V*14.))+.055*np.cos(TAU*V*157.)
    elif k=="silk":
        p.inputs["Sheen Weight"].default_value=.38
        micro+=.067*np.cos(TAU*(U*90.+V*86.))+.048*np.cos(TAU*(U*108.-V*54.))
        micro+=.165*np.exp(-((U-.077)/.025)**2)+.165*np.exp(-((U-.923)/.025)**2)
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
    bump=d.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.173 if k in ("base","leaf","tpe","shirt","cedar","linen","wood") else .096
    bump.inputs["Distance"].default_value=.000105
    l.new(n0.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,mids=None):
    v,f=g[:2]
    coordinates=g[2] if len(g)>2 else stack((v[:,0]+240.)/142.,(v[:,1]+404.)/191.)
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for q in materials:a.materials.append(q)
    if mids is not None:a.polygons.foreach_set("material_index",mids)
    u=a.uv_layers.new(name="Fern Tuck / woven elastic and eased fastener UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Three arms adjustable tensioner, jaw neutral assembly. Sheet coupons are not part of this asset."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        o=obj(name,g,[mats[k]],ids)
        if name.endswith('upper_jaw') or name.endswith('upper_pad') or name.endswith('moving_hinge_bore'):o['independent_jaw_edit_part']=True
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H262 BUILD COMPLETE",out,flush=True)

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


def cross2(a,b):
    return a[...,0]*b[...,1]-a[...,1]*b[...,0]
def triangles(v,f):
    return v[np.asarray([(q[0],q[i],q[i+1]) for q in f for i in range(1,len(q)-1)])]
def cut(T,h,axis):
    # Exact line segments formed by the evaluated triangles, in the order of
    # the two remaining axes. Broad phase only culls triangles that cannot cut.
    # Keep each requested plane inside the same cross-section neighborhood,
    # but never ask a non-coplanar segment routine to resolve a vertex ring.
    # 0.004137 mm is smaller than the modeled clearances by over 15 times.
    c=T[:,:,axis]
    if np.any(abs(c-h)<2.e-6):h+=.004137
    T=T[(c.min(axis=1)<h)&(c.max(axis=1)>h)]
    if not len(T):return np.empty((0,2,2))
    oth=[i for i in range(3) if i!=axis]
    out=[];rows0=[[] for _ in range(len(T))]
    for i,j in ((0,1),(1,2),(2,0)):
        l=T[:,i];r=T[:,j];good=(l[:,axis]<h)!=(r[:,axis]<h);l=l[good];r=r[good]
        p=l+(r-l)*((h-l[:,axis])/(r[:,axis]-l[:,axis]))[:,None]
        for j,q in zip(np.flatnonzero(good),p[:,oth]):rows0[j].append(q)
    for R in rows0:
        if len(R)==2 and np.linalg.norm(R[0]-R[1])>1.e-7:out.append(R)
    return np.asarray(out).reshape((-1,2,2))
def line(Q,a):
    q=Q[(Q[:,0,0]<a)!=(Q[:,1,0]<a)]
    if not len(q):return np.array([])
    T=q[:,0,1]+(q[:,1,1]-q[:,0,1])*(a-q[:,0,0])/(q[:,1,0]-q[:,0,0])
    return np.unique(np.round(T,7))
def point_dist(A,p):
    d=A[:,1]-A[:,0];q=np.asarray(p)-A[:,0]
    t=np.clip(np.sum(q*d,axis=1)/np.sum(d*d,axis=1),0.,1.)
    return float(np.linalg.norm(q-t[:,None]*d,axis=1).min())
def segment_cross(A,B):
    if not len(A) or not len(B):return False
    ao=A.min(axis=1);ah=A.max(axis=1);bo=B.min(axis=1);bh=B.max(axis=1)
    if np.any(np.maximum(ao.min(axis=0),bo.min(axis=0))>np.minimum(ah.max(axis=0),bh.max(axis=0))+1.e-7):
        return False
    for jj,(b,c) in enumerate(B):
        q=np.logical_and(ao<=bh[jj]+1.e-7,ah>=bo[jj]-1.e-7).all(axis=1)
        if not q.any():continue
        a=A[q,0];a1=A[q,1];j=a1-a;k=c-b
        x1=cross2(j,b-a);x2=cross2(j,c-a)
        y1=cross2(k,a-b);y2=cross2(k,a1-b)
        if np.any((x1*x2< -1.e-9)&(y1*y2< -1.e-9)):return True
    return False
def radial(Q,c,d,outer=False):
    e=Q[:,1]-Q[:,0];S=cross2(d,e);good=abs(S)>1.e-9
    D=Q[good,0]-c
    t=cross2(D,e[good])/S[good];u=cross2(D,d)/S[good]
    hit=t[(t>1.e-7)&(u>=-1.e-7)&(u<=1.+1.e-7)]
    return None if not len(hit) else float(hit.max() if outer else hit.min())
def gaps(A,B,c,n,lo,hi,label,details,outer=False):
    assert len(A)>8 and len(B)>8,("empty fit section",label,details)
    rs=[]
    for a in (np.arange(n)+.371)*TAU/n:
        d=np.asarray((np.cos(a),np.sin(a)))
        h=radial(A,c,d);b=radial(B,c,d,outer)
        assert h is not None and b is not None,(label,details,float(a),h,b)
        q=h-b
        assert lo<q<hi,(label,details,float(a),q,h,b)
        rs.append(q)
    return rs



def check(Q):
    V=lambda n:Q[n][0];T=lambda n:Q[n][1]
    SHELL="Molded_rigid_U_trough_true_rounded_open_shell";P=T(SHELL);A=V(SHELL)
    size=np.ptp(A,axis=0)
    assert 111.0<size[0]<120.9 and 219.2<size[1]<222.2 and 56.4<size[2]<68.7,size
    th=[];spans=[]
    for y in (-102.14,-86.48,-75.59,-52.08,-38.31,-23.89,-5.49,11.64,26.07,
              40.11,57.68,69.83,83.16,98.23,106.20):
        q=cut(P,y,1)
        a=line(q,.0131)
        assert len(a)==2,(y,a,"one open channel at centre, not two sheets or solid plug")
        d=float(a[1]-a[0]);assert 2.912<d<3.42,(y,d,a)
        th.append(d)
        z=float(a[1]+(.56*conf(y)[1]))
        b=line(q[:,:,::-1],z)
        assert len(b)==4,(y,z,b)
        w=float(b[2]-b[1]);assert 48.1<w<101.5,(y,w,z,b)
        spans.append(w)
    allCord=[];allHandles=[];allCaps=[];scene=[]
    for si,n in ((-1,"Left"),(1,"Right")):
        R=T(n+"_Continuous_braided_rope");C=V(n+"_Continuous_braided_rope")
        U=T(n+"_Molded_true_rope_eyelet");H=T(n+"_Built_up_foam_handle_through_bore")
        S=T(n+"_Anchor_terminal_true_bored_stop");E=T(n+"_Cushion_grip_terminal_retainer")
        x=si*ANCHX;g=si*GRIPX
        b0=[];b1=[];caps=[]
        for y in (-93.811,-92.329,-91.173,-89.567,-88.319,-87.774,-87.239):
            q=cut(R,y,1);a=cut(U,y,1)
            b0+=gaps(a,q,np.asarray((x,ANCHZ)),47,1.72,2.46,"true pull-cord eyelet",(n,y))
            hoop=cut(P,y,1);assert not segment_cross(q,hoop),(n,y,"cord interferes with hard shell")
        for y in (-522.831,-516.547,-492.157,-471.31,-448.49,-441.231,-439.112):
            q=cut(R,y,1);s=cut(H,y,1)
            b1+=gaps(s,q,np.asarray((g,GRIPZ)),47,.358,.875,"cushion handle slip", (n,y))
        for y in (-86.133,-84.73,-83.733,-83.241):
            q=cut(R,y,1);a=cut(S,y,1)
            caps+=gaps(a,q,np.asarray((x,ANCHZ)),39,.146,.569,"anchored cord stopper pocket",(n,y))
        # Intentional rounded cord terminal is narrower than the loaded core.
        # Audit this dead-end relief separately from the working cylindrical fit.
        y0=-82.679
        soft_end=gaps(cut(S,y0,1),cut(R,y0,1),np.asarray((x,ANCHZ)),39,.491,.877,"rounded inner dead-end relief",(n,y0))
        for y in (-525.113,-526.829,-528.587,-530.389):
            q=cut(R,y,1);a=cut(E,y,1)
            caps+=gaps(a,q,np.asarray((g,GRIPZ)),39,.137,.64,"terminal plug true core passage",(n,y))
        r=V(n+"_Anchor_terminal_true_bored_stop");d=V(n+"_Molded_true_rope_eyelet")
        axial_gap=float(r[:,1].min()-d[:,1].max())
        assert .072<axial_gap<.128 and np.ptp(r[:,0])>11.5,(n,axial_gap,np.ptp(r[:,0]))
        R=rope_axis(si);length=float(np.linalg.norm(np.diff(R,axis=0),axis=1).sum())
        assert 520.<length<750.,(n,length)
        scene.append(dict(side=n,braid_path_length_mm=length,stop_seat_axial_relief_mm=axial_gap,
                          clear_eye_probe_count=len(b0),true_handle_bore_probe_count=len(b1),real_stop_pocket_probe_count=len(caps),
                          rounded_terminal_relief_mm=[min(soft_end),max(soft_end)]))
        allCord.extend(b0);allHandles.extend(b1);allCaps.extend(caps)
    padp=V("Inlaid_non_slip_underbody_sock_traction_pad")
    assert padp[:,2].min()<-.031 and np.ptp(padp[:,0])>34.5 and np.ptp(padp[:,1])>37.0,(padp[:,2].min(),np.ptp(padp,axis=0))
    v,f,u=gauge();G=triangles(v,f)
    drift=[];count=0
    for d in np.linspace(-61.,0.,17):
        lower=max(float(A[:,1].min()),float(v[:,1].min())+d)
        upper=min(float(A[:,1].max()),float(v[:,1].max())+d)
        lower+=.30;upper-=.30
        assert lower<upper
        c0=0
        for y in lower + (upper-lower)*(np.arange(24)+.417)/24.:
            B=cut(P,y,1);C0=cut(G,y-d,1)
            assert len(B) and len(C0) and not segment_cross(B,C0),(float(d),float(y),"the insertion gauge strikes the real U trough")
            c0+=1
        drift.append(dict(insertion_offset_mm=float(d),separate_mesh_sections=c0))
        count+=c0
    (sv,sf,u),si=soft_witness_sock();S=triangles(sv,sf);dw=[]
    for y in np.linspace(-35.4,108.83,49)+.0183:
        R=cut(P,y,1);B=cut(S,y,1)
        assert len(R)>48 and len(B)>45
        assert not segment_cross(R,B),("decorative sock witness penetrates forming plastic",float(y))
        if 11.<y<95.:dw.append(y)
    return dict(shell_world_mm=size.tolist(),shell_real_center_wall_range_mm=[min(th),max(th)],
       measured_channel_opening_width_range_mm=[min(spans),max(spans)],cord_eye_radial_gap_mm=[min(allCord),max(allCord)],
       foam_handle_radial_fit_mm=[min(allHandles),max(allHandles)],hardware_end_pocket_radial_gap_mm=[min(allCaps),max(allCaps)],
       tether_assembly=scene,abstract_insertion_gauge_positions=17,collision_free_real_insertion_sections=count,
       rigid_tapered_form_rigid_insertion_travel_mm=61.,nonintersection_sock_overlay_sections=49,
       armature_inside_witness_not_exported="Dressing gauge and layered sock are not part of shipped meshes.")


def local(Q,z,a):
    u,t=loc(a);w=Q.copy();w[...,2]-=z
    return np.stack((w@t,w[...,2],w@u),axis=-1)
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




def byrole(Q,n,a):
    v,T=Q[n];return loc(v,a),loc(T,a)
def proof(Q):
    results=[]
    for n,a,L,S0 in BR:
        W,WT=byrole(Q,n+"_continuous_three_return_woven_elastic",a)
        hc,HC=byrole(Q,"Three_branch_central_overmould_with_matte_rounded_crown",a)
        XV,XC=byrole(Q,n+"_central_true_threading_eye",a)
        SV,SC=byrole(Q,n+"_length_slide_two_true_slots",a)
        RV,RC=byrole(Q,n+"_clip_rear_true_threading_eye",a)
        routes=[]
        for label,A,Y in (("central return",XC,21.96),("first keeper pocket",SC,S0-4.5),
                            ("second keeper pocket",SC,S0+4.5),("clip return",RC,L-11.83)):
            d=[];count=0
            for z in np.linspace(2.46,5.015,13):
                E=cut(A,z,2);B=cut(WT,z,2);mid=B.mean(axis=1)[:,1]
                O=B[abs(mid-Y)<3.71]
                assert len(O)>=20 and len(E)>=30,(n,label,z,len(O),len(E))
                assert not segment_cross(E,O),(n,label,z,"band crosses true slot wall")
                for x in np.linspace(-7.08,7.04,23):
                    p=line(E,x);g=line(O,x)
                    assert len(g)==2 and len(p) in (4,6),(n,label,z,x,p,g)
                    inside=[i for i in range(1,len(p)-1,2) if p[i]<g[0] and g[1]<p[i+1]]
                    assert len(inside)==1 and inside[0]<len(p)-1,(n,label,z,x,p,g)
                    j=inside[0];d.extend((g[0]-p[j],p[j+1]-g[1]));count+=1
            assert .73<min(d)<2.72,(n,label,min(d))
            routes.append(dict(passage=label,transverse_web_fit_sections=count,minimum_wall_relief_mm=min(d)))
        # The center carrier and a rear slot are actually mounted, not floating
        # decorations positioned next to the woven strip.
        VK,ST=byrole(Q,n+"_moulded_low_fixed_jaw",a)
        assert segment_cross(cut(HC,3.76,2),cut(XC,3.76,2)),(n,"central eye unattached")
        assert segment_cross(cut(ST,3.72,2),cut(RC,3.72,2)),(n,"rear eye unattached")
        UW,UP=byrole(Q,n+"_upper_jaw",a)
        LPV,LP=byrole(Q,n+"_lower_pad_with_soft_contact",a)
        UPV,TP=byrole(Q,n+"_upper_pad",a)
        assert segment_cross(cut(ST,.072,0),cut(LP,.072,0)),(n,"no lower pad seat engagement")
        assert segment_cross(cut(UP,.072,0),cut(TP,.072,0)),(n,"no upper pad seat engagement")
        A0,A=byrole(Q,n+"_actual_hinge_axle_with_eased_ends",a)
        az=np.array((L+JY,JZ));pins=[]
        for flag,x0,x1 in (("fixed_left_bored_hinge_ear",-9.122,-7.19),
                           ("moving_hinge_bore",-6.412,6.412),
                           ("fixed_right_bored_hinge_ear",7.19,9.122)):
            H,HT=byrole(Q,n+"_"+flag,a);p=[]
            for x in np.linspace(x0,x1,17):
                p+=gaps(cut(HT,x,0),cut(A,x,0),az,78,.152,.244,"clip hinge bore runs on axle",(n,flag,x))
            pins.append(dict(part=flag,radial_joint_clearance_mm=[min(p),max(p)],true_axle_probes=len(p)))
        sx=np.linspace(-6.293,6.327,19);tests=0
        fixed=[(cut(ST,x,0),cut(LP,x,0)) for x in sx]
        R,RT=byrole(Q,n+"_moving_hinge_bore",a)
        for th in np.linspace(0.,OPEN,17):
            O=angleclip(UP,L,th);P=angleclip(TP,L,th);T0=angleclip(RT,L,th)
            for x,(B,F) in zip(sx,fixed):
                U=cut(O,x,0);V=cut(P,x,0);C=cut(T0,x,0)
                assert len(U)>15 and len(B)>15 and len(V)>14 and len(F)>14 and len(C)>11
                conflicts=[name for name,i,j in (("body-body",B,U),("fixed-body-upper-pad",B,V),("fixed-pad-upper-body",F,U),("pads",F,V),("fixed-body-bearing",B,C),("fixed-pad-bearing",F,C)) if segment_cross(i,j)]
                assert not conflicts,(n,th,x,conflicts)
                tests+=1
        # Optical witness is a small compressed linen section, not shipped.
        BL=Columns(LP,2.);BU=Columns(TP,2.)
        S0P,F0P,_=coupon(L);zz=np.asarray(S0P*M,dtype=np.float32).astype(float)*1000.
        WT0=triangles(zz,F0P);T0=Columns(WT0,2.)
        close=[];contact=[]
        for y in np.linspace(L+16.78,L+24.15,27):
            for x in np.linspace(-4.45,4.45,21):
                c=np.array((x,y));z=BL.hits(c,4.1,6.64);h=BU.hits(c,6.76,9.63);u=T0.hits(c,5.51,7.53)
                assert len(z)>=2 and len(h)>=2 and len(u)>=2,(n,c,z,h,u)
                assert z[-1]+.041<u[0]<u[-1]<h[0]-.044,(n,c,z,h,u)
                close.append(float(h[0]-z[-1]))
                contact.append(min(float(u[0]-z[-1]),float(h[0]-u[-1])))
        assert .97<min(close)<1.23 and max(close)<1.69,(n,min(close),max(close))
        d=np.linalg.norm(W.max(axis=0)-W.min(axis=0))
        results.append(dict(branch=n,threading_witnesses=routes,bored_axle_fits=pins,
           maximum_verified_presentational_mouth_open_deg=math.degrees(OPEN),motion_closed_section_pairs=tests,
           actual_sheet_coupon_inside_neutral_mouth_checks=len(contact),fixed_jaw_working_gap_range_mm=[min(close),max(close)],
           minimum_coupon_boundary_relief_mm=min(contact),woven_elastic_bounds_diagonal_mm=float(d)))
    V=np.vstack([v for v,T in Q.values()]);dims=np.ptp(V,axis=0)
    assert dims[0]>340. and dims[1]>241. and 11.<dims[2]<14.3,(dims,)
    return dict(bundle_count=1,independent_clamps=3,three_way_harness_world_mm=dims.tolist(),three_loaded_harness_arms=results,
       witness="Shade linen coupons in the renderer verify clearance only, not supplied geometry, retention force, or mattress compatibility.")
def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,_,_ in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==49
    Q={};A={}
    for o in mesh:
        n=o.name.split(".")[0];k=D[n];v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        q=topology(v,f);r=normals(v,f);vol0=vol(v,f)
        assert q==r==0 and vol0>.12 and np.isfinite(v).all(),(n,q,r,vol0)
        assert o.data.uv_layers and len(o.data.materials)==1
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(p.vertices) for p in o.data.loop_triangles];P=v[np.asarray(t)]
        else:P=triangles(v,f)
        Q[n]=(v,P);A[n]=dict(vertices=len(v),faces=len(f),non_two_incident_edges=q,reversed_local_edges=r,
           volume_mm3=vol0,dimensions_mm=np.ptp(v,axis=0).tolist(),material=k)
    result=dict(asset=ASSET,format=mode,objects=A,adjustable_sheet_tensioner_proofs=proof(Q),blender=bpy.app.version_string)
    raw=json.dumps(result,indent=2,allow_nan=False);fp=out/f"audit-{mode}.json"
    if not fp.exists():fp.write_text(raw+"\n",encoding="utf8")
    print("H262 AUDIT PASS",mode,raw,flush=True)
def aim(o,p):
    o.rotation_euler=(Vector(p)-o.location).to_track_quat("-Z","Y").to_euler()

def framed(c,parts,aspect):
    x=np.concatenate([np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices]) for o in parts])
    quat=c.rotation_euler.to_quaternion()
    R=np.array(tuple(quat@Vector((1.,0.,0.))));U=np.array(tuple(quat@Vector((0.,1.,0.))))
    P=x@np.column_stack((R,U));lo=P.min(axis=0);hi=P.max(axis=0);mid=.5*(lo+hi)
    p=np.array(tuple(c.location));p+=R*(mid[0]-p@R)+U*(mid[1]-p@U)
    c.location=Vector(tuple(p));W=hi-lo
    c.data.ortho_scale=max(float(W[0])/((.802)*min(1.,1./aspect)),float(W[1])/((.802)*min(1.,aspect)))






def rotate_at_clip(o,L,a,v):
    U,T=basis(a);axis=-T;P=HUB+U*(L+JY)+np.array((0.,0.,JZ))
    R=(math.cos(v)*P+math.sin(v)*np.cross(axis,P)+(1.-math.cos(v))*axis*(axis@P))
    o.rotation_mode="AXIS_ANGLE";o.rotation_axis_angle=(v,*axis)
    o.location=Vector(tuple((P-R)*M))
def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];props=[]
    center=BR[1]
    if view=="open":
        for o in parts:
            if o.name.startswith("Corner_") and o.name.endswith(("upper_jaw","upper_pad","moving_hinge_bore")):
                rotate_at_clip(o,center[2],center[1],OPEN)
    if view=="use":
        cloth=woven("Stage only / warm flax and pale rumpled cotton sheet",(.484,.389,.271),.864,.19,"shirt")
        for name,a,L,b in BR:
            props.append(obj(f"Stage only / folded {name} sheet held in jaw",stage(coupon(L),a),[cloth]))
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=5.,location=(0.,0.,-.00015))
    stage0=bpy.data.materials.new("Stage only / chocolate charcoal low sheen platform")
    stage0.diffuse_color=(.029,.019,.023,1.);stage0.use_nodes=True
    n=stage0.node_tree.nodes;l=stage0.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.026,.017,.019,1.);p.inputs["Roughness"].default_value=.905
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=1776.;b.inputs["Strength"].default_value=.151;b.inputs["Distance"].default_value=.00013
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage0)
    lights=(
       ("Large tannin window for stretch weave",(-.292,-.326,.296),51.,.213,.267,(1.,.940,.854)),
       ("Warm asymmetrical side rim",(.274,.155,.237),32.,.139,.188,(1.,.861,.733)),
       ("Cool restrained rake fill",(.221,-.247,.131),8.,.103,.091,(.932,.955,1.)),
    )
    target=(0.,-.056,.009)
    for name,(x,y,z),e,w,h,col in lights:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,y,z);aim(o,target)
    w=bpy.data.worlds.new("Stage only / dim softened walnut surround");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.467,.406,.404,1.);p.inputs["Strength"].default_value=.115
    d=bpy.data.cameras.new("Fern Tuck / continuous web and sheet clamping camera");d.type="ORTHO";d.clip_start=.002;d.clip_end=9.
    o=bpy.data.objects.new("Fern Tuck / continuous web and sheet clamping camera",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(.238,-.446,.581);aim(o,(0.,-.079,.008));framed(o,parts,aspect)
    elif view=="use":
        o.location=(-.234,-.398,.581);aim(o,(0.,-.083,.008));framed(o,parts+props,aspect)
    elif view=="joint":
        C=np.asarray((0.,.028,.005));o.location=Vector(tuple(C+(.049,-.081,.167)));aim(o,C);d.ortho_scale=.100
    elif view=="weave":
        C=np.asarray((0.,.034-center[3]*M,.0041));o.location=Vector(tuple(C+(.043,-.044,.124)))
        aim(o,C);d.ortho_scale=.071
    elif view=="open":
        C=np.asarray((0.,.034-(center[2]+10.)*M,.012));o.location=Vector(tuple(C+(.084,-.040,.038)))
        aim(o,C);d.ortho_scale=.089
    else:
        C=np.asarray((0.,.034-(center[2]+8.)*M,.009));o.location=Vector(tuple(C+(.074,-.035,.060)))
        aim(o,C);d.ortho_scale=.080
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.61
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H262 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","use","open","weave","joint"),nargs="?")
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
