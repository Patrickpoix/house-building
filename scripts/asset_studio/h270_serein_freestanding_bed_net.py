"""H270 Serein: original freestanding bed net with shift-open entry.
Structural context only, no design copying:
https://www.evening-breeze.com/?jet_download=518#page=4
Warm ash and pressed round-corner hardware, washed soil-bound loose mesh,
genuine four-post support, full fabric roof and overlapping openable entry.
The bed is a staged prop only; this does not verify insect blocking,
sleep safety, engineering loads, or installation. No ceiling hardware.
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

ASSET="H270";STEM="h270_serein_freestanding_bed_net";M=.001;TAU=math.tau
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






def sh(P,C=(0.,0.,0.),n=132,e=.32,axis=2,loop=False,UV="side"):
    a=np.arange(n)*TAU/n;dx=np.sign(np.cos(a))*abs(np.cos(a))**e;dy=np.sign(np.sin(a))*abs(np.sin(a))**e
    v=[];f=[]
    for z,rx,ry in P:
        x=dx*rx;y=dy*ry;a0=z+0.*x
        v.extend(stack(x,y,a0) if axis==2 else stack(x,a0,y) if axis==1 else stack(a0,x,y))
    for j in range(len(P) if loop else len(P)-1):f+=rows(j*n,((j+1)%len(P))*n,n)
    if not loop:f.extend((tuple(range(n)),tuple(range(len(v)-1,len(v)-1-n,-1))))
    V,F=data(np.asarray(v)+np.asarray(C),f)
    J=stack((V[:,0]+347.)/77.,(V[:,2]+V[:,1]*.73)/79.)
    return V,F,J
def steps(P,N=184):
    P=np.asarray(P,float);D=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P[:,:2],axis=0),axis=1))]
    t=np.linspace(0.,D[-1],N)
    return np.stack([cubic(t,D,P[:,i]) for i in range(P.shape[1])],axis=-1)


def sh(P,C=(0.,0.,0.),n=132,e=.32,axis=2,loop=False,UV="side"):
    a=np.arange(n)*TAU/n;dx=np.sign(np.cos(a))*abs(np.cos(a))**e;dy=np.sign(np.sin(a))*abs(np.sin(a))**e
    v=[];f=[]
    for z,rx,ry in P:
        x=dx*rx;y=dy*ry;a0=z+0.*x
        v.extend(stack(x,y,a0) if axis==2 else stack(x,a0,y) if axis==1 else stack(a0,x,y))
    for j in range(len(P) if loop else len(P)-1):f+=rows(j*n,((j+1)%len(P))*n,n)
    if not loop:f.extend((tuple(range(n)),tuple(range(len(v)-1,len(v)-1-n,-1))))
    V,F=data(np.asarray(v)+np.asarray(C),f)
    J=stack((V[:,0]+347.)/77.,(V[:,2]+V[:,1]*.73)/79.)
    return V,F,J
def tube(P,main=(0.,1.,0.),path_n=105,n=30,loop=False):
    P=np.asarray(P,float)
    if not loop and path_n:
        t=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P[:,:3],axis=0),axis=1))]
        X=np.linspace(0,t[-1],path_n)
        P=stack(*(cubic(X,t,P[:,i]) for i in range(5)))
    T=unit((np.roll(P[:,:3],-1,axis=0)-np.roll(P[:,:3],1,axis=0)) if loop else np.gradient(P[:,:3],axis=0))
    A=unit(np.cross(T,np.asarray(main,float)));B=unit(np.cross(T,A))
    assert np.linalg.norm(A,axis=1).min()>.9
    a=np.arange(n)*TAU/n
    v=(P[:,None,:3]+P[:,None,3,None]*np.cos(a)[None,:,None]*A[:,None,:]+P[:,None,4,None]*np.sin(a)[None,:,None]*B[:,None,:]).reshape(-1,3)
    f=[]
    for i in range(len(P) if loop else len(P)-1):f+=rows(i*n,((i+1)%len(P))*n,n)
    if not loop:f.extend((tuple(range(n)),tuple(range(len(v)-1,len(v)-1-n,-1))))
    v,f=data(v,f)
    length=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P[:,:3],axis=0),axis=1))]
    return v,f,stack(np.tile(np.arange(n)/n,len(P)),np.repeat(length/91.,n))
def disc(p,C=(0.,0.,0.),n=96,axis=2,loop=False,e=1.):
    return sh([(h,x,x if len(q)==2 else q[2]) for q in p for h,x in [q[:2]]],C,n,e,axis,loop)
def oval(C,R,e=.54,axis=2,n=78):
    h=np.linspace(-1.53,1.53,25)
    return disc(np.c_[R[2]*np.sin(h),R[0]*np.cos(h),R[1]*np.cos(h)],C,n,axis,False,e)

RX=1047.0;RY=1186.0;FX=1061.4;FY=1203.8;RAILZ=2301.2;NETZ=2273.5
KEY="Open Entry"
MATS={
 "wood":("Serein / smoked honey ash sectional support",(.277,.144,.073),.559,.0,"wood"),
 "bronze":("Serein / lightly rubbed dark warm bronze collars",(.263,.159,.092),.507,.0,"bronze"),
 "liner":("Serein / soil-dark floor pad",(.090,.059,.041),.827,.0,"rubber"),
 "bound":("Serein / roasted flax opaque binding",(.288,.189,.124),.823,.19,"linen"),
 "linen":("Serein / cocoa sage silhouette hem",(.156,.186,.134),.876,.23,"shirt"),
 "yarn":("Serein / irregular warm taupe woven pull tab thread",(.337,.238,.155),.865,.24,"shirt"),
}
def grid(fn,nu=67,nv=89,period=(45.32,45.32),extents=(2094.,2274.)):
    U,V=np.meshgrid(np.linspace(0.,1.,nu),np.linspace(0.,1.,nv))
    P=fn(U,V);f=[]
    for v in range(nv-1):
        for u in range(nu-1):
            i=v*nu+u;f.append((i,i+1,i+nu+1,i+nu))
    return P.reshape(-1,3),f,stack(U*extents[0]/period[0],V*extents[1]/period[1]).reshape(-1,2)

def fn_side(n,U,V):
    q=np.asarray(U);h=np.asarray(V)
    boost=np.sin(np.pi*h)**.89
    phase=TAU*(5.2*q+.10*np.sin(8.4*q)+.061*np.sin(12.*h+5.*q))
    pleat=(17.92*np.sin(phase)+6.15*np.sin(1.89*phase+.57)+2.52*np.sin(TAU*(12.13*q-.17*h)))*boost*np.sin(np.pi*q)**.57
    floor=3.15+.93*np.sin(TAU*(2.80*q+.138))+.42*np.cos(TAU*q*5.33)
    z=floor+(NETZ-floor)*h
    if n=="Back":
        x=RX*(2.*q-1.);y=RY-pleat
    else:
        sg=-1. if n=="Left" else 1.
        y=RY*(2.*q-1.);x=sg*(RX-pleat)
    return stack(x,y,z)
def fn_front(s,U,V,opened=False):
    q=np.asarray(U);h=np.asarray(V);active=1. if opened else 0.
    fac=S((.986-h)/.29)
    f0=3.74+.91*np.cos(TAU*(2.13*q+.11*s))+.56*np.sin(TAU*(4.2*q+1.21))
    z=(NETZ-f0)*h+f0
    tip=626.09*fac*(.915+.085*np.sin(2.1+4.2*h))
    # Gather only along the emerging entry. Outside edge, corner and top stay fixed.
    x=s*(RX*(1.-q)-12.42*q+active*tip*q**1.38)
    amp=(22.1+active*20.1*fac)
    wind=np.sin(TAU*(4.9*q+.184*np.sin(1.7*np.pi*h)+.063*np.sin(12.5*q+h*8.)))
    y=-RY+(np.sin(np.pi*h)**.89)*np.sin(np.pi*q)**.65*(amp*wind+4.1*np.sin(TAU*(9.6*q-.18*h)))
    y+=q**5*(4.1*s+active*15.4*fac*(.48+.52*np.sin(2.12*h)))
    return stack(x,y,z)
def roof(U,V):
    q=np.asarray(U);p=np.asarray(V)
    x=(2.*q-1.)*RX;y=(2.*p-1.)*RY
    l=(np.sin(np.pi*p)*np.sin(np.pi*q))**.79
    z=NETZ+l*(-24.3+8.1*np.cos(TAU*(.88*q+.21*p))+.99*np.sin(TAU*(5.8*q+.86*p)))
    return stack(x,y,z)
def volume(v,f,scale=173.):
    v,f=data(v,f);return v,f,stack((v[:,0]+.38*v[:,1])/scale,v[:,2]/scale)
def foot(x,y):
    P=((1.01,31.5,27.2),(1.04,36.3,31.6),(1.77,41.75,34.1),(3.56,42.2,35.7),
       (6.36,41.8,35.1),(7.17,39.9,33.6),(8.17,34.18,29.6),(8.43,30.75,27.6))
    return disc(P,(x,y,0.),90,2,False,.358)
def foot_wood(x,y):
    P=((6.77,33.88,30.16),(8.2,39.4,34.2),(11.5,40.8,35.8),(20.2,40.2,34.78),
       (30.22,36.45,28.56),(38.75,26.25,21.17),(44.88,20.27,17.08),
       (48.3,18.37,16.18),(50.9,17.37,15.43))
    return disc(P,(x,y,0.),96,2,False,.349)
def upright(x,y):
    P=((40.3,15.82,13.93),(45.4,18.02,16.35),(59.7,18.61,16.72),(108.01,18.45,16.67),
      (448.5,18.55,16.51),(882.5,18.29,16.67),(1420.7,18.12,16.4),(1939.55,18.07,16.24),
      (2168.34,17.97,15.89),(2264.0,17.69,15.84),(2307.7,17.71,15.75),(2317.56,16.91,15.04))
    return disc(P,(x,y,0.),92,2,False,.354)
def neck(x,y):
    P=((2266.2,17.57,16.12),(2271.15,19.41,17.63),(2281.3,20.12,18.24),(2303.8,19.61,17.71),
       (2318.25,18.8,17.04),(2322.15,15.97,14.39),(2323.41,13.01,12.56))
    return disc(P,(x,y,0.),87,2,False,.344)
def rail(axis,sg):
    R=FX if axis==0 else FY; V=sg*(FY if axis==0 else FX)
    P=((-R-1.,9.74,10.25),(-R+4.,10.46,12.52),(-R+13.5,11.39,14.83),(-R+29.8,12.29,14.91),
      (-R+82.,12.3,14.92),(0.,12.3,14.92),(R-82.,12.3,14.92),(R-29.8,12.29,14.91),
      (R-13.5,11.39,14.83),(R-4.,10.46,12.52),(R+1.,9.74,10.25))
    return disc(P,(0.,V,RAILZ) if axis==0 else (V,0.,RAILZ),104,axis,False,.52)
def collar(axis,sg,w):
    k=sg*(FY if axis==0 else FX)
    c=(w,k,RAILZ) if axis==0 else (k,w,RAILZ)
    P=((-4.08,12.74,15.41),(-3.9,12.64,15.33),(3.9,12.64,15.33),(4.08,12.74,15.41),
       (4.65,14.01,16.9),(3.38,15.09,17.88),(-3.38,15.09,17.88),(-4.65,14.01,16.9))
    return disc(P,c,87,axis,True,.52)
def hanger(axis,sg,w):
    y0=sg*(FY if axis==0 else FX);y1=sg*(RY if axis==0 else RX)
    P=[]
    for j,h in enumerate(np.linspace(0.,1.,7)):
        q=(y0*(1.-h)+y1*h,.0,RAILZ-15.6-16.46*h)
        x0=w-(.6*math.sin(math.pi*h))
        P.append((x0,q[0],q[2],1.83,3.75) if axis==0 else (q[0],x0,q[2],1.83,3.75))
    return tube(P,main=(1.,0.,0.) if axis==0 else (0.,1.,0.),path_n=22,n=19)
def band(fn,L,H,nu,w=19.):
    U=np.linspace(0.,1.,nu)
    def A(v,delta):
        V=fn(U,U*0.+v);V[:,2]+=delta;return V
    # a flat rear-faced closed transverse ribbon over the floor edges
    V0=A(L,-w*.12);V1=A(H,w*.10)
    drift=np.asarray((0.,1.,0.))
    dx=V0[-1]-V0[0]
    if abs(dx[0])<abs(dx[1]):drift=np.asarray((1.,0.,0.))
    AA=[V0-.56*drift,V0+.56*drift,V1+.56*drift,V1-.56*drift]
    v=np.stack(AA,axis=1).reshape(-1,3);f=[]
    for j in range(nu-1):f+=rows(4*j,4*(j+1),4)
    f.extend((tuple(range(4)),tuple(range(len(v)-1,len(v)-5,-1))))
    return volume(v,f)
def zip_braid(s,on=False):
    V=np.linspace(.003,.996,119);P=fn_front(s,np.ones_like(V)*.9969,V,on)
    P[:,1]-=1.5
    return tube(np.c_[P,.9*np.ones(len(P)),4.46+1.29*np.sin(V*np.pi)],main=(1.,0.,0.),n=19,path_n=None)
def entry_hold(s,mount,on=False):
    U=.977 if s>0 else .969
    q=fn_front(s,U,mount,on)
    q[1]-=3.34
    return oval(tuple(q),(10.04,6.25,2.19),.62,axis=1,n=54)
def local_patch(s,warp,on=False):
    F=[];w=(.353,.402);h=(.451,.477)
    N=26 if warp else 25
    for j in range(N):
        t=j/(N-1.);p=np.linspace(0.,1.,35)
        if warp:
            U=p*0.+w[0]+t*(w[1]-w[0]);V=h[0]+p*(h[1]-h[0]);amp=.29*np.cos(math.pi*(24.*p+j))
        else:
            U=w[0]+p*(w[1]-w[0]);V=p*0.+h[0]+t*(h[1]-h[0]);amp=-.29*np.cos(math.pi*(25.*p+j))
        P=fn_front(s,U,V,on);P[:,1]+=-1.89+amp
        F.append(tube(np.c_[P,.28+.013*np.sin(5.*p),.25+.017*np.cos(8.*p)],path_n=None,
                      main=(1.,0.,0.) if warp else (0.,0.,1.),n=10)[:2])
    return volume(*concat(F))
def patch_frame(s,on=False):
    W=(.353,.402);H=(.451,.477);P=[]
    for a,b in (((W[0],H[0]),(W[1],H[0])),((W[1],H[0]),(W[1],H[1])),
                ((W[1],H[1]),(W[0],H[1])),((W[0],H[1]),(W[0],H[0]))):
        for p in np.linspace(0.,1.,31,endpoint=False):
            q=fn_front(s,*tuple(np.asarray(a)*(1.-p)+np.asarray(b)*p),on);q[1]-=1.91;P.append((*q,.96,.96))
    return tube(P,main=(0.,1.,0.),path_n=None,n=16,loop=True)
def design():
    D=[]
    def put(n,k,g,h=None):
        D.append((n,k,g,h))
    for j,(s,t) in enumerate(((-1,-1),(1,-1),(-1,1),(1,1))):
        y=FY*t;x=FX*s
        put(f"Fixed_Four_point_pad_{j+1}","liner",foot(x,y))
        put(f"Fixed_Independent_shaped_floor_foot_{j+1}","wood",foot_wood(x,y))
        put(f"Fixed_Waxed_depth_ash_post_{j+1}","wood",upright(x,y))
        put(f"Fixed_Soft_bronze_corner_joint_{j+1}","bronze",neck(x,y))
    for ax in (0,1):
        R=FX if ax==0 else FY
        for sg in (-1,1):
            put(f"Fixed_Overhead_perimeter_rail_{ax}_{sg}","wood",rail(ax,sg))
            for j,w in enumerate(np.linspace(-R+163.,R-163.,4)):
                put(f"Fixed_Open_bore_suspension_collar_{ax}_{sg}_{j+1}","bronze",collar(ax,sg,w))
                put(f"Fixed_Independent_mesh_bridge_tab_{ax}_{sg}_{j+1}","bound",hanger(ax,sg,w))
    G=lambda q,h:grid(lambda u,v:fn_side(q,u,v),78,111,extents=(h,2274.))
    put("Fixed_Sheer_net_roof_with_sag","net",grid(roof,71,71,extents=(2*RX,2*RY)))
    for q,h in (("Back",2*RX),("Left",2*RY),("Right",2*RY)):
        F=lambda u,v:fn_side(q,u,v)
        put(f"Fixed_Sheer_net_{q}_drops_to_floor","net",G(q,h))
        put(f"Fixed_Lower_trailing_twill_sweep_{q}","linen",band(F,.002,.043,97,7.))
        put(f"Fixed_Upper_edge_fixed_sewn_binding_{q}","bound",band(F,.987,1.,97,4.9))
    for s,k in ((-1,"L"),(1,"R")):
        Z=lambda v: f"Door_{k}_{v}"
        X=lambda on: lambda u,v:fn_front(s,u,v,on)
        put(Z("Sheer_net_with_real_entry_overlap"),"net",grid(X(False),83,117,extents=(RX+12.,2274.)),grid(X(True),83,117,extents=(RX+12.,2274.)))
        put(Z("Woven_floor_valance"),"linen",band(X(False),.001,.045,97,7.),band(X(True),.001,.045,97,7.))
        put(Z("Fixed_upper_bound_draw_strip"),"bound",band(X(False),.987,1.,97,4.9))
        put(Z("Soft_vertical_overlap_closure"),"bound",zip_braid(s),zip_braid(s,True))
        for j,w in enumerate((.262,.433,.617,.765)):
            put(Z(f"Soft_bronze_entry_tab_{j+1}"),"bronze",entry_hold(s,w),entry_hold(s,w,True))
    put("Door_R_Label_free_braided_pull_edge","bound",patch_frame(1),patch_frame(1,True))
    for warp,k in ((True,"Actual_warp_yarns"),(False,"Actual_weft_yarns")):
        put(f"Door_R_Pull_tab_{k}","yarn",local_patch(1,warp),local_patch(1,warp,True))
    return D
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
        micro+=.131*np.cos(TAU*(U*4.-V*12.85))+.078*np.cos(TAU*(U*36.+V*106.))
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
    u=a.uv_layers.new(name="Serein / weave and member UV")
    ids=np.empty(len(a.loops),dtype=np.int32);a.loops.foreach_get("vertex_index",ids)
    u.data.foreach_set("uv",np.ascontiguousarray(coordinates[ids],dtype=np.float32).ravel())
    a.polygons.foreach_set("use_smooth",np.ones(len(a.polygons),dtype=np.bool_))
    o=bpy.data.objects.new(n,a);bpy.context.scene.collection.objects.link(o)
    return o
def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    s.unit_settings.system="METRIC";return s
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






def alpha_net():
    n=768
    q=(np.arange(n,dtype=float)+.5)/n
    U,V=np.meshgrid(q,q);W=TAU
    dy=abs(((V*22.+.025*np.sin(W*U*22.)+.032*np.cos(W*U*4.)+.5)%1.)-.5)
    dx=abs(((U*22.+.026*np.cos(W*V*22.)+.028*np.sin(W*V*7.)+.5)%1.)-.5)
    ax=1.-S((dx-.065)/.054);ay=1.-S((dy-.064)/.059)
    alpha=(ax+ay-ax*ay)*(.88+.113*np.sin(W*(U*2.15+V*3.1))**2)
    assert np.count_nonzero(alpha<.03)>.54*n*n and np.count_nonzero(alpha>.83)>.20*n*n
    C=np.asarray((.392,.300,.212));p=(.90+.09*np.cos(W*(U*22+V*22))+.035*np.cos(W*(U*2.-V*5.)))[...,None]*C
    m=bpy.data.materials.new("Serein / Woven linen net with true alpha apertures");m.use_nodes=True
    m.diffuse_color=(*C,.41)
    if hasattr(m,"surface_render_method"):m.surface_render_method="DITHERED"
    t=bpy.data.images.new("Serein / original periodic transparent warp-weft",n,n,alpha=True)
    t.colorspace_settings.name="sRGB";t.alpha_mode="STRAIGHT"
    arr=np.concatenate((np.where(p<.0031308,p*12.92,1.055*p**(1./2.4)-.055),alpha[...,None]),axis=-1)
    t.pixels.foreach_set(arr.astype(np.float32).ravel());t.pack()
    d=m.node_tree.nodes;links=m.node_tree.links;P=d["Principled BSDF"];I=d.new("ShaderNodeTexImage");I.image=t
    I.extension="REPEAT";I.interpolation="Linear"
    P.inputs["Roughness"].default_value=.877;P.inputs["Sheen Weight"].default_value=.273
    links.new(I.outputs["Color"],P.inputs["Base Color"]);links.new(I.outputs["Alpha"],P.inputs["Alpha"])
    return m

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").exists():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False)
    s=empty();s["asset_id"]=ASSET;s["pose"]="Neutral shut overlap. Front parts have corresponding Open Entry edit keys."
    mats={k:woven(*p) for k,p in MATS.items()};mats["net"]=alpha_net()
    for name,k,g,h in design():
        o=obj(name,g,[mats[k]])
        if h is not None:
            assert len(h[0])==len(g[0]),name
            o.shape_key_add(name="Basis",from_mix=False)
            key=o.shape_key_add(name=KEY,from_mix=False)
            key.slider_min=0.;key.slider_max=1.;key.value=0.
            key.points.foreach_set("co",np.ascontiguousarray(h[0]*M,dtype=np.float32).ravel())
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",export_apply=False,export_morph=True,
                             export_morph_normal=False,export_yup=True,export_cameras=False,export_lights=False)
    print(ASSET,"BUILD COMPLETE",out,flush=True)

def border(v,f,open_sheet=False):
    ids={};idx=[]
    for x in v:
        h=tuple(np.round(x,4))
        if h not in ids:ids[h]=len(ids)
        idx.append(ids[h])
    E=Counter();R=Counter();graph=[set() for _ in ids]
    for F in f:
        p=[idx[i] for i in F]
        for i,j in zip(p,p[1:]+p[:1]):
            assert i!=j
            E[tuple(sorted((i,j)))]+=1;R[i,j]+=1;graph[i].add(j);graph[j].add(i)
    single=sum(q==1 for q in E.values())
    doubled=sum(q==2 for q in E.values())
    bad=sum(q>2 or (q==2 and R[i,j]!=R[j,i]) for (i,j),q in E.items())
    assert bad==0 and ((single>20 if open_sheet else single==0) and doubled>40),(single,doubled,bad)
    rim=Counter(z for (i,j),k in E.items() if k==1 for z in (i,j))
    assert all(d==2 for d in rim.values())
    # This catches unexpectedly linked paths and duplicate unconnected islands.
    left=set(range(len(graph)));parts=[]
    while left:
        A={left.pop()};zc=0
        while A:
            n=A.pop();zc+=1
            for j in graph[n]:
                if j in left:left.remove(j);A.add(j)
        parts.append(zc)
    return dict(actual_boundary_edges=single,closed_internal_edges=doubled,components=len(parts),islands_min_vertices=min(parts))

def bpy_coords(o,morph=False):
    if not morph:
        a=[tuple(o.matrix_world@q.co) for q in o.data.vertices]
    else:
        z=o.data.shape_keys.key_blocks.get(KEY)
        assert z is not None and abs(float(z.value))<1.e-6,(o.name,list(o.data.shape_keys.key_blocks))
        a=[tuple(o.matrix_world@q.co) for q in z.points]
    return np.asarray(a,dtype=np.float64)*1000.

def cutoff(g,h,axis=2):return cut(g[1],h,axis)
def floor_checks(Q):
    pads=[];roof=[]
    for j in range(1,5):
        o=Q[f"Fixed_Four_point_pad_{j}"];w=Q[f"Fixed_Independent_shaped_floor_foot_{j}"]
        s=Q[f"Fixed_Waxed_depth_ash_post_{j}"];n=Q[f"Fixed_Soft_bronze_corner_joint_{j}"]
        cx=(1 if j%2==0 else -1)*FX;cy=(1 if j>2 else -1)*FY
        assert abs(o[0][:,2].min()-1.01)<.002 and min(np.ptp(o[0],axis=0)[:2])>69.2,(j,np.ptp(o[0],axis=0))
        assert w[0][:,2].min()<o[0][:,2].max() and s[0][:,2].min()<w[0][:,2].max() and s[0][:,2].max()>n[0][:,2].min()
        S0=cutoff(s,1207.84);assert len(S0)>90 and point_dist(S0,(cx,cy))>16.0
        for e in ((0,cy,1 if cy>0 else -1),(1,cx,1 if cx>0 else -1)):
            ax,side,sg=e
            r=Q[f"Fixed_Overhead_perimeter_rail_{ax}_{sg}"]
            v=r[0];limit=max(v[:,ax]) if ((cx if ax==0 else cy)>0) else min(v[:,ax])
            assert abs(limit-(cx if ax==0 else cy))<1.051 and n[0][:,2].max()-RAILZ>22.0
            roof.append(abs(limit-(cx if ax==0 else cy)))
        pads.append(float(np.prod(np.ptp(o[0],axis=0)[:2])))
    return pads,roof
def hang_checks(Q):
    radial_gap=[];paired=[]
    for ax in range(2):
        R=FX if ax==0 else FY
        for sg in (-1,1):
            V=sg*(FY if ax==0 else FX)
            fc=Q[f"Fixed_Overhead_perimeter_rail_{ax}_{sg}"]
            for j,w in enumerate(np.linspace(-R+163.,R-163.,4)):
                c=Q[f"Fixed_Open_bore_suspension_collar_{ax}_{sg}_{j+1}"]
                t=Q[f"Fixed_Independent_mesh_bridge_tab_{ax}_{sg}_{j+1}"]
                for a in np.linspace(w-2.883,w+2.576,5):
                    radial_gap.extend(gaps(cutoff(c,a,ax),cutoff(fc,a,ax),np.asarray((V,RAILZ)),43,
                                           .251,.604,"true rail and collar section",(ax,sg,j,float(a)),True))
                gap=(float(t[0][:,2].max()-c[0][:,2].min()),float(NETZ-t[0][:,2].min()))
                assert gap[0]>2.0 and gap[1]>3.0,(ax,sg,j,gap)
                paired.append(gap)
    return radial_gap,paired
def entry_checks(Q,M):
    S=Q["Fixed_Sheer_net_roof_with_sag"];A=Q["Door_L_Sheer_net_with_real_entry_overlap"];B=Q["Door_R_Sheer_net_with_real_entry_overlap"]
    openA=M["Door_L_Sheer_net_with_real_entry_overlap"];openB=M["Door_R_Sheer_net_with_real_entry_overlap"]
    V=S[0]
    assert float(V[:,2].min())<2255.0 and V[:,2].max()>2273.45
    assert -VX(S,0)>1046.9 and VX(S,0,True)>1046.9 and -VX(S,1)>1185.9 and VX(S,1,True)>1185.9
    overlaps=[];clear=[];turn=[]
    for h in np.linspace(183.77,1644.19,53):
        a=cutoff(A,h);b=cutoff(B,h);aa=cutoff(openA,h);bb=cutoff(openB,h)
        assert min(len(a),len(b),len(aa),len(bb))>143
        lo=b[:,:,0].min();hi=a[:,:,0].max()
        clo=bb[:,:,0].min();chi=aa[:,:,0].max()
        assert hi-lo>23.8 and hi-lo<25.7,(h,hi,lo)
        assert clo-chi>836.3,(h,clo,chi)
        overlaps.append(hi-lo);clear.append(clo-chi)
        for X in (a,b):
            turn.append(float(np.ptp(X[:,:,1])))
    assert min(turn)>10.,(min(turn),max(turn))
    for q in ("Back","Left","Right"):
        g=Q[f"Fixed_Sheer_net_{q}_drops_to_floor"][0]
        assert g[:,2].min()<3.0 and g[:,2].max()>2273.48
    edge=[]
    for n in ("Door_L_Sheer_net_with_real_entry_overlap","Door_R_Sheer_net_with_real_entry_overlap"):
        v,t=Q[n];o,ot=M[n];top=v[:,2]>2273.39;edge.append(float(np.abs(v[top]-o[top]).max()))
    assert max(edge)<.003
    return overlaps,clear,turn,edge
def VX(g,ax,hi=False):return float(g[0][:,ax].max() if hi else g[0][:,ax].min())

def raw_glb(out,mode):
    if mode!="glb":return None
    # Read only the authored GLB JSON chunk, never independent assets.
    file=out/(STEM+".glb")
    with file.open("rb") as f:
        import struct
        magic,vers,ln=struct.unpack("<4sII",f.read(12));n,typ=struct.unpack("<I4s",f.read(8))
        assert magic==b"glTF" and vers==2 and typ==b"JSON"
        j=json.loads(f.read(n))
    materials=j["materials"]
    alpha=[i for i,m in enumerate(materials) if "true alpha apertures" in m["name"]]
    assert len(alpha)==1 and materials[alpha[0]]["alphaMode"] in ("BLEND","MASK"),materials
    assert "baseColorTexture" in materials[alpha[0]]["pbrMetallicRoughness"]
    N=sum(1 for m in j["meshes"] if any(p.get("material")==alpha[0] and "TEXCOORD_0" in p["attributes"] for p in m["primitives"]))
    M0=sum(1 for m in j["meshes"] if any("targets" in p for p in m["primitives"]))
    assert N==6 and M0==17,(N,M0)
    return dict(net_uv_primitives=N,exported_shape_key_meshes=M0,alpha_mode=materials[alpha[0]]["alphaMode"])
def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:(k,h is not None) for n,k,_,h in design()}
    objs=[o for o in s.objects if o.type=="MESH"]
    assert len(objs)==len(D)==81,(len(objs),len(D))
    Q={};B={};A={}
    for o in objs:
        n=o.name.split(".")[0]; k,active=D[n]; v=bpy_coords(o)
        assert np.isfinite(v).all() and o.data.uv_layers and len(o.data.materials)==1
        f=[tuple(p.vertices) for p in o.data.polygons];q=border(v,f,k=="net")
        assert (k=="net" or vol(v,f)>.01) and (q["components"]==1 or "yarns" in n),(n,q)
        if k=="net":assert q["components"]==1 and q["actual_boundary_edges"]>=275
        elif "yarns" in n:
            target=26 if "warp" in n else 25
            assert q["components"]==target and q["islands_min_vertices"]>=280,(n,q)
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();ix=np.asarray([tuple(p.vertices) for p in o.data.loop_triangles]); t=v[ix]
            def tris(u):return u[ix]
        else:
            t=triangles(v,f)
            def tris(u):return triangles(u,f)
        Q[n]=(v,t);q.update(vertices=len(v),faces=len(f),material=k,dimensions_mm=np.ptp(v,axis=0).tolist())
        if active:
            openV=bpy_coords(o,True);assert np.isfinite(openV).all() and np.abs(v-openV).max()>9.0
            B[n]=(openV,tris(openV))
        A[n]=q
    assert set(Q)==set(D) and len(B)==17 and len([z for z in D.values() if z[0]=="net"])==6
    P,railend=floor_checks(Q);r,g=hang_checks(Q);close,opening,fold,lock=entry_checks(Q,B)
    V=np.concatenate([v for v,t in Q.values()])
    result=dict(asset=ASSET,format=mode,objects=A,openable_net_and_frame_proof=dict(world_size_mm=np.ptp(V,axis=0).tolist(),
       four_independent_floor_pad_box_areas_mm2=P,eight_supported_rail_end_reference_errors_mm=railend,
       actual_rail_collar_radial_probe_count=len(r),rail_to_collar_radial_clearance_mm=[min(r),max(r)],
       actual_suspension_tabs=len(g),front_open_shape_key_parts=len(B),closed_overlap_section_count=len(close),
       measured_closed_entry_overlap_mm=[min(close),max(close)],measured_open_doorway_mm=[min(opening),max(opening)],
       open_key_fixed_top_drift_mm=max(lock),real_front_mesh_pleat_range_mm=[min(fold),max(fold)],
       scope="Digital model geometry only; bed prop is for photography."),export_data=raw_glb(out,mode),blender=bpy.app.version_string)
    raw=json.dumps(result,indent=2,allow_nan=False);fp=out/f"audit-{mode}.json"
    if not fp.exists():fp.write_text(raw+"\n",encoding="utf8")
    print(ASSET,"AUDIT PASS",mode,raw,flush=True)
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









def scene_stage(view,props):
    tau=woven("Stage only / bed walnut tone",(.113,.068,.044),.625,.0,"wood")
    straw=woven("Stage only / dense oat ticking",(.271,.205,.140),.879,.23,"linen")
    green=woven("Stage only / moss washed canopy setting quilt",(.132,.195,.147),.864,.28,"linen")
    ros=woven("Stage only / tan cocoa pillow",(.345,.228,.163),.821,.24,"shirt")
    def plank(name,mat,x,y,z,w,d,p):
        q=obj("Stage only / "+name,oval((x,y,z),(w,d,p),.214,n=121),[mat]);props.append(q)
    plank("bed perimeter",tau,0.,0.,267.,854.,1075.,133.)
    plank("bed mattress stripe",straw,0.,0.,429.,822.,1050.,161.)
    plank("washed cover",green,0.,-168.,584.,819.,883.,27.1)
    plank("first tailored pillow",ros,-396.,669.,632.6,341.,198.,103.1)
    plank("second tailored pillow",ros,384.,690.,636.6,328.,191.,101.8)
    # The bed is demarcated without a ceiling or product constraint.
    P=oval((0.,992.,494.),(850.,429.,35.),.235,axis=1,n=126)
    props.append(obj("Stage only / quiet headboard",P,[tau]))
    for i,x in enumerate((-735.,735.)):
        for j,y in enumerate((-840.,840.)):
            plank("foot %d %d"%(i+1,j+1),tau,x,y,88.4,56.4,51.7,87.3)

def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];props=[]
    by={o.name.split(".")[0]:o for o in parts}
    if view in ("hero","use","entry"):
        n=0
        for o in parts:
            if o.data.shape_keys:
                k=o.data.shape_keys.key_blocks.get(KEY)
                if k:k.value=1.;n+=1
        assert n==17
    if view in ("use","closed"):scene_stage(view,props)
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=19.,location=(0.,0.,.00091))
    stage_m=bpy.data.materials.new("Stage only / muted aubergine toffee floor")
    stage_m.diffuse_color=(.035,.023,.025,1.);stage_m.use_nodes=True
    n=stage_m.node_tree.nodes;l=stage_m.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.038,.024,.030,1.);p.inputs["Roughness"].default_value=.844
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=406.;b.inputs["Strength"].default_value=.16;b.inputs["Distance"].default_value=.00019
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage_m)
    lamps=(
        ("Grazes the net from one side through linen",(-2.10,-2.87,3.24),665.,1.2,2.17,(1.,.926,.857)),
        ("Warm rim reading behind each screen", (1.91,2.36,2.91),530.,1.26,2.07,(1.,.855,.729)),
        ("Cool subdued fill beneath the cloth",(2.53,-2.72,1.67),146.,1.05,1.54,(.865,.938,1.)),
        ("Low large candle-like side return",(-2.23,1.57,.718),93.,.81,1.05,(1.,.855,.748)),
    )
    target=(0.,0.,1.26) if view not in ("entry","detail") else (.48,-1.18,1.1)
    for name,(x,y,z),e,w,h,col in lamps:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,y,z);aim(o,target)
    w=bpy.data.worlds.new("Stage only / low warm cocoa haze");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.447,.362,.374,1.);p.inputs["Strength"].default_value=.097
    d=bpy.data.cameras.new("Serein / four post freestanding net");d.type="ORTHO";d.clip_start=.002;d.clip_end=22.
    o=bpy.data.objects.new("Serein / four post freestanding net",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(4.17,-6.52,3.82);aim(o,(0.,0.,1.19));framed(o,parts,aspect)
    elif view=="use":
        o.location=(3.29,-6.13,3.17);aim(o,(0.,0.,1.15));framed(o,parts+props,aspect)
    elif view=="closed":
        o.location=(-3.23,-6.56,3.19);aim(o,(0.,0.,1.13));framed(o,parts+props,aspect)
    elif view=="entry":
        # Front view deliberately shows the geometric opening, not a clear alpha illusion.
        o.location=(.11,-5.218,2.559);aim(o,(0.,-1.185,1.26));framed(o,parts,aspect)
    elif view=="post":
        o.location=(2.304,-2.49,2.853);aim(o,(1.0,-1.128,2.264));d.ortho_scale=.85
    else:
        o.location=(.83,-1.947,1.194);aim(o,(.658,-1.18,1.055));d.ortho_scale=.221
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.transparent_max_bounces=24
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.38
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print(ASSET,"RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","use","closed","entry","post"),nargs="?")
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
