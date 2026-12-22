"""H257 Loomform: original floor-standing fabric-covered display torso.
Functional references only; proportions, seam lines, foot curves and trim
are original and represent a neutral opaque garment-display product:
https://theshopcompany.com/products/female-display-dress-form-on-wood-tripod-base
https://www.displays2go.com/P-32480/Dress-Form-Mannequin-Linen-Fabric-Covering?fulldetails=1
Telescoping post, real blind mount at the base of the form, removable finial
and three-point hardwood base. No person, arms or head. The drape is only a
presentation witness. Geometry is not a strength or clothing-size standard.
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

ASSET="H257";STEM="h257_loomform_floor_standing_display_torso";M=.001;TAU=math.tau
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
def pipe(P,normal,rad,N0=44,closed=False,cap=True):
    P=np.asarray(P);v=[];f=[]
    T=unit(np.roll(P,-1,axis=0)-np.roll(P,1,axis=0) if closed else np.gradient(P,axis=0))
    a=np.arange(N0)*TAU/N0;T0=np.broadcast_to(np.asarray(normal),(len(P),3))
    B=unit(np.cross(T,T0))
    R=np.broadcast_to(rad,(len(P),))[:,None,None]
    V=P[:,None,:]+R*(np.cos(a)[None,:,None]*B[:,None,:]+np.sin(a)[None,:,None]*T0[:,None,:])
    for i in range(len(P) if closed else len(P)-1):f+=rows(i*N0,((i+1)%len(P))*N0,N0)
    if not closed and cap:f.extend((tuple(range(N0)),tuple(range(V.size//3-1,V.size//3-1-N0,-1))))
    Q,F=data(V.reshape((-1,3)),f)
    uv=stack(np.tile(a/TAU,len(P)),np.repeat(np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]/37.,N0))
    return Q,F,uv

FORM=1055.;RISE=120.;NECKY=6.42;BLA=(-np.pi/2.,np.pi/6.,5*np.pi/6.)
MATS={
 "linen":("Loomform / medium oat upholstery woven linen",(.335,.262,.180),.798,.24,"linen"),
 "seam":("Loomform / subtle honey flax cutaway seam",(.245,.177,.113),.785,.15,"seam"),
 "wood":("Loomform / satin dark honey solid oak",(.311,.168,.084),.53,.0,"wood"),
 "brass":("Loomform / dark burnished champagne brass",(.343,.218,.109),.387,.0,"brass"),
 "metal":("Loomform / muted bronze tube and bearing",(.244,.176,.111),.49,.0,"metal"),
 "dark":("Loomform / subtle cocoa polymer floor and collar cushion",(.088,.062,.050),.734,.0,"edge"),
}
PT=np.array((
    (0.,157.,89.,78.,2.26,-3.0),(1.18,162.,93.,81.,2.27,-3.0),(3.2,166.,95.,83.,2.30,-2.9),
    (6.7,170.,99.,86.,2.34,-2.8),(11.6,172.6,101.5,88.7,2.38,-2.64),
    (25.,175.3,107.3,91.5,2.43,-2.39),(44.,177.,110.,95.7,2.49,-2.14),
    (61.,176.0,108.35,95.91,2.53,-1.95),(84.,170.0,101.3,93.83,2.57,-1.08),
    (111.,159.4,91.22,89.88,2.53,.67),(138.,147.0,82.21,85.36,2.47,2.01),
    (164.,136.4,76.42,80.84,2.40,2.91),(186.,129.7,73.24,76.75,2.30,2.52),
    (208.,128.3,72.12,74.24,2.245,1.38),(226.,129.7,74.9,75.51,2.225,.55),
    (244.,134.1,79.68,78.20,2.21,.10),(264.,141.1,86.21,82.6,2.22,.00),
    (286.,149.2,95.08,87.43,2.25,.41),(305.,158.9,104.91,91.31,2.285,1.04),
    (325.,167.1,111.85,95.67,2.30,2.31),(343.,171.6,113.91,97.13,2.28,3.48),
    (362.,173.9,109.32,98.0,2.26,4.30),(379.,173.81,101.68,96.42,2.28,5.07),
    (394.,177.44,93.79,94.20,2.34,5.89),(409.,188.12,87.47,89.6,2.49,6.14),
    (423.,195.54,79.63,83.72,2.68,6.49),(433.,194.62,74.36,78.12,2.69,7.04),
    (443.,185.26,69.70,73.0,2.57,7.44),(453.,167.46,61.87,66.13,2.44,7.31),
    (462.,142.80,53.55,58.43,2.30,7.04),(471.,108.5,49.69,51.52,2.22,6.89),
    (480.,77.80,47.12,46.84,2.17,6.72),(490.,59.84,44.73,43.75,2.13,6.52),
    (501.,53.96,43.42,42.84,2.11,6.43),(516.,53.47,42.94,42.37,2.135,6.42),
    (526.,53.87,42.32,42.22,2.16,6.42),(530.8,52.62,41.01,41.21,2.14,6.42),
    (533.4,49.9,39.34,39.46,2.13,6.42)))
def yz(a,z):
    a,z=np.broadcast_arrays(a,z);P=np.stack([cubic(z,PT[:,0],PT[:,k]) for k in range(1,6)],axis=-1)
    W,F,B,n,c=[P[...,k] for k in range(5)]
    p=np.cos(a);q=np.sin(a)
    X=np.sign(p)*abs(p)**(2./n)*W
    Y=np.sign(q)*abs(q)**(2./n)*np.where(q<0.,F,B)
    # Smooth tailoring reference volume, not specific body anatomy.
    chest=np.exp(-((z-333.)/38.5)**2)
    Y-=8.8*chest*np.exp(-((abs(p)-.415)/.229)**2)*S((-q-.01)/.54)
    shoulder=np.exp(-((z-428.)/25.39)**2)
    Y+=3.4*shoulder*np.sin(2.*a+.519)*abs(p)**2.1
    X+=.70*np.sin(z*.0107)*S(z/36.)*(1.-S((z-469.)/60.))
    return stack(X,Y+c)

def zlat(P,n=154,loop=False,center=(0.,0.,0.)):
    a=np.arange(n)*TAU/n;v=[];f=[]
    for z,r in P:
        x,y=(r,r) if np.isscalar(r) else r
        v.extend(stack(x*np.cos(a),y*np.sin(a),z+0.*a))
    for j in range(len(P) if loop else len(P)-1):f+=rows(j*n,((j+1)%len(P))*n,n)
    if not loop:f.extend((tuple(range(n)),tuple(range(len(v)-1,len(v)-1-n,-1))))
    V,F=data(np.asarray(v)+np.asarray(center),f)
    return V,F,stack(np.tile(a/TAU,len(P)),V[:,2]/103.)
def surface():
    a=np.arange(244)*TAU/244.;n=len(a);A=[];F=[]
    D=stack(np.cos(a),np.sin(a))
    def ring(P,z):A.append(stack(P[:,0],P[:,1],z+0.*a))
    # Deep molded lower mounting bore, closing with an actual internal plug
    # below the torso cavity, and independently bored top finial seat.
    B=[(114.4,10.7),(114.4,11.42),(113.2,12.23),(110.23,12.56),
       (106.37,12.62),(96.33,12.62),(85.3,12.59),(70.4,12.61),(54.63,12.62),
       (37.16,12.60),(21.42,12.59),(9.24,12.61),(5.38,12.65),(2.91,12.96),
       (1.18,13.58),(0.,14.37)]
    for z,r in B:ring(D*r,z)
    P0=D*B[-1][1];P1=yz(a,0.)
    for t in (.07,.16,.31,.47,.63,.78,.90,.969):
        ring(P0*(1.-t)+P1*t,.62*math.sin(np.pi*t))
    zz=np.unique(np.r_[PT[:,0],np.linspace(0.,533.4,381)])
    for z in zz:ring(yz(a,z),z)
    P0=yz(a,533.4);P1=D*14.77+np.asarray((0.,NECKY))
    for t in (.039,.107,.197,.32,.52,.69,.81,.926,1.):
        ring(P0*(1.-t)+P1*t,533.4+.74*math.sin(np.pi*t))
    for z,r in ((532.26,14.25),(531.07,13.98),(529.11,13.63),(525.21,13.55),(518.64,13.55),
                (510.64,13.56),(509.18,13.41),(507.25,12.05),(506.80,9.12)):
        ring(D*r+np.asarray((0.,NECKY)),z)
    V=np.vstack(A)+np.asarray((0.,0.,FORM))
    for i in range(len(A)-1):F+=rows(i*n,(i+1)*n,n)
    F.extend((tuple(range(n)),tuple(range(len(V)-1,len(V)-1-n,-1))))
    v,f=data(V,F);return v,f,stack(np.tile(a/TAU,len(A)),(v[:,2]-FORM)/493.)
def seams(choice):
    parts=[]
    def get(t,z,l,r):
        a=l(t,z);P=yz(a,z);d=unit(yz(a+.00035,z)-P);d=unit(stack(d[:,1],-d[:,0],0.*t))
        q=stack(P[:,0],P[:,1],z+FORM)+r*d
        return q
    def make(t,z,l,r,ref,closed=False):
        P=get(t,z,l,r);parts.append(pipe(P,ref,1.17 if choice==0 else .81,22,closed))
    if choice==0:
        t=np.linspace(0.,1.,235);z=15.+t*510.
        for sign in (-1.,1.):
            make(t,z,lambda t,z:sign*np.pi/2+.016*np.sin(t*4.02),.33,(1.,0.,.13))
        t=np.arange(351)/351.;z=208.0+1.31*np.sin(t*TAU+.24)
        make(t,z,lambda t,z:t*TAU+.103,.48,(0.,0.,1.),True)
    else:
        t=np.linspace(0.,1.,238);z=13.4+t*457.47
        for sign in (-1.,1.):
            make(t,z,lambda t,z:-np.pi/2.+sign*(.634+.147*np.sin(t*np.pi)-.041*np.sin(t*7.3)),.20,(.875,.387,.3))
            make(t,z,lambda t,z:np.pi/2.+sign*(.79+.08*np.cos(t*7.3)),.20,(.875,.387,.3))
    V,F=concat([q[:2] for q in parts])
    return V,F,np.vstack([q[2] for q in parts])
def oak_leg(t):
    d=np.asarray((math.cos(t),math.sin(t),0.));u=np.array((-math.sin(t),math.cos(t),0.))
    N=209;s=np.linspace(0.,1.,N)
    r=cubic(s,[0.,.18,.37,.58,.76,.92,1.],[34.,74.,125.,180.,229.,272.,298.])
    z=cubic(s,[0.,.18,.37,.54,.72,.88,1.],[116.,109.,91.,62.,37.,22.,18.2])
    P=r[:,None]*d+stack(0.*s,0.*s,z)
    v=unit(np.cross(unit(np.gradient(P,axis=0)),u));phi=np.arange(84)*TAU/84.;k=len(phi)
    q=cubic(s,[0.,.18,.39,.64,.85,1.],[29.,29.4,27.5,23.4,19.6,15.6])
    w=cubic(s,[0.,.15,.38,.56,.75,.91,1.],[23.,24.2,21.1,17.8,14.65,12.64,11.20])
    P=P[:,None,:]+q[:,None,None]*np.cos(phi)[None,:,None]*u+w[:,None,None]*np.sin(phi)[None,:,None]*v[:,None,:]
    F=[]
    for i in range(N-1):F+=rows(i*k,(i+1)*k,k)
    F.extend((tuple(range(k)),tuple(range(N*k-1,N*k-1-k,-1))))
    V,F=data(P.reshape((-1,3)),F)
    U=stack(np.tile(phi/TAU,N),np.repeat(s*1.78,k))
    return V,F,U
def ylat(P,Q):
    v,f,u=zlat(P,100);v,f=data(v[:,[0,2,1]]+np.asarray(Q),f)
    return v,f,u
def design():
    yield "Rise_One_opaque_canvas_torso_through_mounts","linen",surface(),None
    yield "Rise_Main_linear_center_and_waist_tailor_tape","seam",seams(0),None
    yield "Rise_Contoured_princess_panel_stitchwork","seam",seams(1),None
    top=((508.0,8.1),(509.02,11.50),(510.83,12.75),(528.61,12.98),(533.75,12.98),
         (534.95,14.41),(535.47,(45.2,35.7)),(536.11,(51.1,40.08)),(537.41,(53.75,42.39)),
         (540.81,(55.18,43.48)),(544.4,(54.11,42.77)),(548.56,(51.08,40.14)),(552.29,(46.71,37.02)),
         (554.74,(40.41,32.27)),(555.92,(30.14,25.76)),(555.98,(21.46,17.25)))
    yield "Rise_Turned_oak_finial_with_true_insert_stem","wood",zlat(top,168,False,(0.,NECKY,FORM)),None
    yield "Rise_Copper_torso_lower_mount_bezel","brass",zlat(((-4.36,13.58),(-4.36,25.7),(-4.04,28.23),
       (-3.21,30.99),(-1.61,31.08),(.61,29.43),(.72,14.20),(.21,13.59),(-1.22,13.51),(-3.77,13.55)),
       130,True,(0.,0.,FORM)),None
    inn=((641.2,6.2),(641.6,9.19),(642.8,11.48),(644.14,11.70),(1158.,11.72),(1161.14,11.56),
       (1165.14,11.12),(1167.03,10.11),(1167.12,8.99))
    yield "Rise_Editable_inner_height_post","brass",zlat(inn,144),None
    stem=((104.,13.27),(104.,15.02),(107.,15.76),(112.38,15.93),(846.65,15.92),(864.21,15.87),(865.01,15.67),
       (865.85,15.02),(865.85,12.86),(865.35,12.53),(864.2,12.32),(861.68,12.25),(832.45,12.25),
       (152.44,12.25),(116.0,12.29),(106.88,12.6),(104.,12.99))
    yield "Fixed_Outer_height_guide_true_hollow_tube","metal",zlat(stem,144,True),None
    ring=((852.81,16.19),(852.81,17.31),(853.81,19.87),(855.84,20.88),
          (860.01,21.17),(869.66,21.24),(874.49,20.0),(878.51,18.41),
          (880.16,16.38),(880.16,12.56),(879.53,12.26),(875.8,12.24),
          (868.56,12.22),(866.38,12.31),(866.10,16.27),(854.3,16.27))
    yield "Fixed_Height_clamp_stepped_collar","brass",zlat(ring,144,True),None
    knob=((13.85,2.65),(15.11,4.09),(19.73,4.63),(25.83,4.63),(27.01,5.55),
          (27.16,10.47),(28.97,12.93),(32.21,13.3),(35.11,12.73),(37.54,11.01),
          (38.39,9.03),(38.44,6.16))
    yield "Fixed_Height_clamp_turned_thumbwheel","wood",ylat(knob,(0.,0.,872.9)),None
    hub=((85.,27.6),(86.21,34.67),(90.68,41.2),(98.31,46.2),(107.16,49.51),(115.49,49.84),
         (121.74,47.31),(129.38,43.18),(136.69,34.44),(140.03,27.81),(140.68,23.03),
         (140.68,16.37),(139.77,16.09),(134.81,16.09),(123.52,16.15),(108.06,16.25),
         (92.31,16.10),(85.,16.38))
    yield "Fixed_Solid_oak_tripod_fork_hub","wood",zlat(hub,168,True),None
    yield "Fixed_Base_joined_burnished_collar","brass",zlat(((139.44,16.15),(139.44,23.44),(139.86,24.9),
         (140.72,25.4),(142.42,24.81),(144.22,22.43),(144.79,19.51),(144.79,16.15)),140,True),None
    for i,t in enumerate(BLA):
        x=285.*math.cos(t);y=285.*math.sin(t)
        yield f"Fixed_Oak_ground_splayed_tripod_leg_{i+1:02d}","wood",oak_leg(t),None
        D=((0.,(20.63,15.06)),(.05,(22.19,16.85)),(.67,(23.35,17.01)),
           (2.10,(24.14,17.84)),(5.31,(24.12,17.48)),(7.96,(23.40,17.16)),(8.37,(22.55,16.50)))
        v,f,u=zlat(D,108);K=np.asarray(((math.cos(t),-math.sin(t),0.),(math.sin(t),math.cos(t),0.),(0.,0.,1.)))
        v,f=data(v@K.T+np.asarray((x,y,0.)),f);yield f"Fixed_Three_point_cocoa_floor_pad_{i+1:02d}","dark",(v,f,u),None

def fabric():
    t=np.linspace(0.,1.,236)[:,None];u=np.linspace(-1.,1.,65)[None,:]
    z=367.0-521.*t + 6.3*u*u*S(t*3.1) + 13.2*u*t*t
    f=.576+.726*S((t-.015)/.325)-.176*S((t-.603)/.39)
    a=-np.pi/2. + u*f
    xy=yz(a,np.maximum(z,11.0))
    y=xy[:,:,1]-9.4-18.7*S((t-.62)/.38)
    x=xy[:,:,0]+2.1*np.sin(u*5.+t*3.8)*S((t-.35)/.65)+16.4*u*S((t-.66)/.34)
    y-=2.3*np.sin(u*8.3+t*3.7)+2.7*np.cos(u*11.0-t*5.2)*S(t*1.4)+2.2*np.exp(-((u-.71)/.17)**2)
    P=stack(x,y,z+FORM);n,k=P.shape[:2];M0=n*k
    Q=np.vstack(((P+np.array((0.,.69,0.))).reshape((-1,3)),(P-np.array((0.,.69,0.))).reshape((-1,3))))
    f=[]
    for i in range(n-1):
        for j in range(k-1):
            a=i*k+j;p=(a,a+1,a+k+1,a+k);f.extend((p,tuple(M0+b for b in p[::-1])))
    v0=list(range(k-1,-1,-1))+[i*k for i in range(1,n)]+[(n-1)*k+j for j in range(1,k)]+[i*k+k-1 for i in range(n-2,0,-1)]
    f.extend((a,b,b+M0,a+M0) for a,b in zip(v0,v0[1:]+v0[:1]))
    V,F=data(Q,f);uv=stack(np.tile(u.flatten()*.5+.5,2*n),np.tile(np.repeat(t.flatten(),k),2))
    return V,F,uv
def apron_ties():
    v=[];f=[];A=[]
    u=np.linspace(0.,1.,259)
    t=-np.pi/2.+np.sign(u-.5)*(1.04+1.60*(1.-abs(2.*u-1.)))
    # Two front bib suspension rails curve onto the neck against cloth, not
    # a person. Thicker belt-line binding visually anchors the drape.
    for s in (-1.,1.):
        z=365.+u*141.
        a=-np.pi/2.+s*(.548-.15*u+.465*u**4)
        X=yz(a,z)
        P=stack(X[:,0]+s*1.9,X[:,1]-10.7+5.6*u,z+FORM)
        G=pipe(P,(.05,1.,.08),3.25,36)
        A.append(G)
    p=np.linspace(-np.pi/2.-1.247,-np.pi/2.+1.247,186);z=np.full(p.shape,225.01)
    P=yz(p,z);G=pipe(stack(P[:,0]+11.3*np.cos(p),P[:,1]+13.3*np.sin(p),z+FORM),(0.,0.,1.),3.8,37);A.append(G)
    v,f=concat([i[:2] for i in A]);return v,f,np.vstack([i[2] for i in A])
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
    if k in ("metal","shadow"):
        p.inputs["Metallic"].default_value=.82
        return m
    U,V=np.meshgrid(np.arange(768)/768,np.arange(768)/768)
    rng=np.random.default_rng(252+len(k))
    micro=.016*rng.standard_normal(U.shape)
    if k=="cedar":
        dx=U-.573;dy=V-.294;R=np.sqrt((dx*1.43)**2+(dy*.51)**2)
        W=U+.027*np.sin(TAU*(.86*V+U*.87))+.014*np.sin(TAU*(2.2*V+U*1.3))
        W+=.027*np.exp(-R*15.)*np.sin(TAU*(U*24.+V*.72))
        ph=TAU*(W*37.+.34*np.sin(TAU*V*1.06))
        ring=np.cos(ph);early=np.maximum(0.,np.cos(ph+.36))**5.
        micro+=.148*ring-.142*early+.077*np.cos(ph*2.14)+.044*np.cos(TAU*(U*91.+V*5.1))
        micro+=.211*np.cos(R*96.+.35*np.sin(U*59.))*np.exp(-R*14.5)-.327*np.exp(-R*22.)
        micro+=.101*np.sin(TAU*(1.35*U+.14*V))
    elif k=="linen":
        micro+=.131*np.cos(TAU*(U*4.-V*12.85))+.078*np.cos(TAU*(U*36.+V*106.))
    elif k=="brass":
        p.inputs["Metallic"].default_value=.78;p.inputs["Coat Weight"].default_value=.092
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
    bump=d.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.148 if k in ("base","leaf","tpe","shirt","cedar","linen") else .066
    bump.inputs["Distance"].default_value=.000105
    l.new(n0.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,mids=None):
    v,f=g[:2]
    coordinates=g[2] if len(g)>2 else stack((v[:,0]+240.)/142.,(v[:,1]+404.)/191.)
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for q in materials:a.materials.append(q)
    if mids is not None:a.polygons.foreach_set("material_index",mids)
    u=a.uv_layers.new(name="Loomform / woven taper, turned brass and oak UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="One opaque garment display torso on adjustable wooden floor tripod, retracted presentation. Garment is stage only."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        m=[mats[k]]
        o=obj(name,g,m,ids)
        if name.startswith("Rise_"):o["height_adjustment_travel_mm"]=RISE
        if name.startswith("Rise_One"):o["construction"]="Actual sculpted opaque tailored torso with deep lower and upper blind mounting seats."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H257 BUILD COMPLETE",out,flush=True)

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


def fit(Q):
    V=lambda n:Q[n][0];T=lambda n:Q[n][1]
    torso="Rise_One_opaque_canvas_torso_through_mounts";outer="Fixed_Outer_height_guide_true_hollow_tube"
    inner="Rise_Editable_inner_height_post";cap="Rise_Turned_oak_finial_with_true_insert_stem"
    Z=V(torso);S=T(torso);F=T(outer);P=T(inner);K=T(cap);D=V(outer);E=V(inner)
    top=float(V(cap)[:,2].max());XX=float(np.ptp(Z[:,0]));YY=float(np.ptp(Z[:,1]))
    assert 1609.8<top<1611.3 and 389.0<XX<394.0 and 199.0<YY<216.,(top,XX,YY)
    c=np.zeros(2);shell=[];engagement=[];pose=[]
    for ti in np.linspace(0.,RISE,13):
        l=max(D[:,2].min(),E[:,2].min()+ti);h=min(D[:,2].max(),E[:,2].max()+ti)
        assert h-l>104.4,(ti,l,h)
        g=[]
        for t in (.112,.367,.652,.884,.952):
            z=l+t*(h-l);g+=gaps(cut(F,z,2),cut(P,z-ti,2),c,53,.43,.68,"vertical pole telescope",(ti,z))
        pose.append(dict(raise_mm=float(ti),active_true_tube_overlap_mm=float(h-l),minimum_radial_gap_mm=min(g)))
        shell.extend(g);engagement.append(float(h-l))
    for z in (871.11,874.23,877.45):
        C=T("Fixed_Height_clamp_stepped_collar")
        shell+=gaps(cut(C,z,2),cut(P,z-19.4,2),c,41,.43,.64,"upper guide collar",z)
    B=T("Rise_Copper_torso_lower_mount_bezel")
    bottom=[];neck=[]
    for z in FORM+np.asarray((2.228,6.622,15.731,31.59,46.72,60.88,79.88,97.42,106.51,110.06)):
        bottom+=gaps(cut(S,z,2),cut(P,z,2),c,61,.80,1.51,"true torso blind lower receiving bore",z)
    for z in FORM+np.asarray((-3.12,-1.87,-.62,-.183)):
        bottom+=gaps(cut(B,z,2),cut(P,z,2),c,43,1.61,1.99,"brass mounting bezel ring",z)
    c=np.asarray((0.,NECKY))
    for z in FORM+np.asarray((512.71,516.84,521.73,527.22,530.38,531.97)):
        neck+=gaps(cut(S,z,2),cut(K,z,2),c,51,.51,1.53,"upper neck cap true insertion",z)
    datum=float(V(inner)[:,2].max()-Z[:,2].min())
    st=float(V(cap)[:,2].max()-V(cap)[:,2].min())
    assert 111.90<datum<112.33 and 47.91<st<48.15,(datum,st)
    # Recover circumference from local sections of the shipped opaque mesh.
    # The body's ornamental seams don't alter this datum.
    circ=[];C0=[]
    for name,z in (("hip",45.31),("waist",208.13),("chest",343.67),("shoulder",430.87)):
        Q0=cut(S,FORM+z,2);R=np.asarray([radial(Q0,np.asarray((0.,.24)),np.asarray((math.cos(a),math.sin(a))),outer=True)
                  for a in (np.arange(371)+.381)*TAU/371.])
        assert np.isfinite(R).all()
        x=(np.arange(371)+.381)*TAU/371.;L=np.asarray((0.,.24))+stack(R*np.cos(x),R*np.sin(x))
        pp=float(np.linalg.norm(np.roll(L,-1,axis=0)-L,axis=1).sum())
        circ.append(dict(section=name,height_from_form_base_mm=z,circumference_mm=pp,
                        width_mm=float(np.ptp(L[:,0])),depth_mm=float(np.ptp(L[:,1]))))
        C0.append(pp)
    assert 868.<C0[0]<984. and 615.<C0[1]<702. and 842.<C0[2]<986. and C0[1]<.81*C0[2],C0
    pts=[];n0=[];area=[]
    for i in (1,2,3):
        n=f"Fixed_Three_point_cocoa_floor_pad_{i:02d}";q=f"Fixed_Oak_ground_splayed_tripod_leg_{i:02d}"
        A=V(n);Z=V(q);c=.5*(A[:,:2].min(axis=0)+A[:,:2].max(axis=0))
        assert abs(A[:,2].min())<.018 and 284.6<np.linalg.norm(c)<285.4,(n,c,A[:,2].min())
        close=(Z[:,2]<8.55)&(np.linalg.norm(Z[:,:2]-c,axis=1)<24.16)
        assert np.count_nonzero(close)>16,(i,np.count_nonzero(close),Z[:,2].min())
        Q0=cut(T(n),.19,2);part=np.asarray([radial(Q0,c,np.array((math.cos(a),math.sin(a))))
                    for a in (np.arange(99)+.39)*TAU/99.])
        area.append(float(.5*np.sum(part*np.roll(part,-1))*math.sin(TAU/99.)))
        pts.append(c);n0.append(int(close.sum()))
    pts=np.asarray(pts);A=np.roll(pts,-1,axis=0)-pts
    support=np.abs(cross2(A,-pts))/np.linalg.norm(A,axis=1)
    assert np.all(support>141.) and np.all(support<145.) and min(area)>1120.,(support,area)
    body=T(torso);tv,tf,u=fabric();D=triangles(tv,tf);P0=0;G=[]
    for z in FORM+np.linspace(15.31,350.82,28):
        A=cut(body,z,2);B=cut(D,z,2)
        assert len(B)>37 and not segment_cross(A,B),(z,"show garment punctures closed form")
        assert B[:,:,1].mean()<-.05
        P0+=1
    return dict(always_opaque_torso=True,actual_total_height_mm=top,display_form_max_width_mm=XX,
        display_form_max_depth_mm=YY,neutral_adjustment_top_mm=top+RISE,height_adjustment_travel_mm=RISE,
        actual_three_point_support_triangle_to_axis_min_mm=float(min(support)),
        floor_pad_projected_contact_areas_mm2=area,leg_foot_contact_geometry_samples=n0,
        real_torso_cross_sections=circ,telescoping_clearance_samples=pose,
        true_pole_height_fit_probes=len(shell),minimum_telescope_overlap_at_maximum_height_mm=min(engagement),
        centered_bearing_clearance_mm=[min(shell),max(shell)],real_post_insert_depth_mm=datum,
        bottom_blind_socket_and_bezel_probes=len(bottom),neck_finial_true_seat_probes=len(neck),
        neck_radial_fit_range_mm=[min(neck),max(neck)],photo_apron_separation_sections=P0)

def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,_,_ in design()};parts=[o for o in s.objects if o.type=="MESH"]
    assert len(parts)==len(D)==17,(len(parts),len(D))
    Q={};A={}
    for o in parts:
        n=o.name.split(".")[0];k=D[n];v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        e=topology(v,f);rr=normals(v,f);V=vol(v,f)
        assert e==rr==0 and V>300. and np.isfinite(v).all(),(n,e,rr,V)
        assert o.data.uv_layers and len(o.data.materials)==1
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(p.vertices) for p in o.data.loop_triangles];T0=v[np.asarray(t)]
        else:T0=triangles(v,f)
        Q[n]=(v,T0);A[n]=dict(vertices=len(v),faces=len(f),open_edges=e,reversed_face_edges=rr,volume_mm3=V,
                             editable_material=k,extent_mm=np.ptp(v,axis=0).tolist())
    r=dict(asset=ASSET,format=mode,objects=A,torso_fit_and_stand=fit(Q),blender=bpy.app.version_string)
    raw=json.dumps(r,indent=2,allow_nan=False);fp=out/f"audit-{mode}.json"
    if not fp.exists():fp.write_text(raw+"\n",encoding="utf8")
    print("H257 AUDIT PASS",mode,raw,flush=True)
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
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];props=[]
    if view in ("raised","adjust"):
        for o in parts:
            if o.name.startswith("Rise_"):o.location.z+=RISE*M
    if view=="use":
        mid=woven("Stage only / soft moss umber apron cloth",(.106,.189,.135),.845,.27,"shirt")
        tape=woven("Stage only / dark moss apron flat ribbon and bow",(.069,.117,.085),.912,.19,"linen")
        props.append(obj("Stage only / fitted sample apron on the opaque canvas",fabric(),[mid]))
        props.append(obj("Stage only / demonstration apron tape and apron neck straps",apron_ties(),[tape]))
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=14.,location=(0.,0.,-.00018))
    stage=bpy.data.materials.new("Stage only / dark walnut showroom floor")
    stage.diffuse_color=(.022,.016,.019,1.);stage.use_nodes=True
    n=stage.node_tree.nodes;l=stage.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.031,.019,.023,1.);p.inputs["Roughness"].default_value=.927
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=800.;b.inputs["Strength"].default_value=.127;b.inputs["Distance"].default_value=.000185
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    # Vertical charcoal cyc wall is absent from the deliverable.
    cy=-2.43 if view=="back" else 2.43
    bpy.ops.mesh.primitive_plane_add(size=14.,location=(0.,cy,1.31),rotation=((-.5 if view=="back" else .5)*math.pi,0.,0.))
    bpy.context.object.data.materials.append(stage)
    lights=(
        ("Raking warm shopfront window",(-1.40,-1.53,2.60),374.,.604,1.050,(1.,.934,.846)),
        ("Pale copper vertical rim",(.94,.64,2.28),240.,.53,.995,(1.,.881,.775)),
        ("Neutral restrained near-axis fill",(.97,-1.42,1.22),79.,.387,.804,(.891,.946,1.)),
        ("Low warm oak foot fill",(-.57,-.51,.43),29.,.426,.520,(1.,.953,.889)),
    )
    Cx=(0.,0.,.325 if view=="base" else .913)
    for name,(x,y,z),e,w,h,col in lights:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,-y if view=="back" else y,z);aim(o,Cx)
    w=bpy.data.worlds.new("Stage only / dim textile showroom return");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.409,.378,.393,1.)
    p.inputs["Strength"].default_value=.112
    d=bpy.data.cameras.new("Loomform / canvas and oak floor portrait");d.type="ORTHO";d.clip_start=.005;d.clip_end=17.
    o=bpy.data.objects.new("Loomform / canvas and oak floor portrait",d);s.collection.objects.link(o);s.camera=o
    if view=="hero":
        o.location=(1.04,-3.33,1.98);aim(o,(0.,0.,.814));framed(o,parts,size)
    elif view=="back":
        o.location=(-1.32,3.14,2.12);aim(o,(0.,.012,.837));framed(o,parts,size)
    elif view=="use":
        o.location=(.91,-3.26,1.70);aim(o,(0.,0.,.836));framed(o,parts+props,size)
    elif view=="raised":
        o.location=(-1.20,-3.46,1.98);aim(o,(0.,0.,.879));framed(o,parts,size)
    elif view=="base":
        C=np.asarray((.010,.0,.093));o.location=Vector(tuple(C+(.68,-.997,.729)));aim(o,C);d.ortho_scale=.728
    elif view=="adjust":
        C=np.asarray((0.,0.,.933));o.location=Vector(tuple(C+(.252,.468,.166)));aim(o,C);d.ortho_scale=.355
    else:
        C=np.asarray((-.04,-.002,1.466));o.location=Vector(tuple(C+(.451,-.740,.227)));aim(o,C);d.ortho_scale=.479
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
    print("H257 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","use","raised","base","adjust"),nargs="?")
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
