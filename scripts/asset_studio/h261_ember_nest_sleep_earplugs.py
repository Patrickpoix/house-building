"""H261 Ember Nest: original reusable passive sleep earplug pair and carry pod.
Functional reference only; original profiles and dimensions, not vendor replicas:
https://www.loopearplugs.com/products/quiet/
https://www.alpinehearingprotection.com/products/sleep-deep
Soft curved, flared silhouette and low oval grips, each seated in its own true
formed well. The pod has an axle hinge and two nested magnetic latch seats.
Delivered pose open for identification. No attenuation, fitting, or health claims.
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

ASSET="H261";STEM="h261_ember_nest_sleep_earplugs";M=.001;TAU=math.tau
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



OPEN=math.radians(-103.)
J=np.array((0.,17.82,10.45))
CX=(-10.60,10.60);CY=-.28
MATS={
 "case":("Ember Nest / dusty copper terracotta shell",(.286,.126,.086),.583,.0,"stone"),
 "lip":("Ember Nest / muted copper warm satin lid lip",(.285,.150,.097),.411,.0,"bronze"),
 "tray":("Ember Nest / matte oatmeal molded interior",(.379,.278,.176),.765,.0,"tpe"),
 "plug":("Ember Nest / soft matte redbark silicone",(.302,.107,.072),.611,.0,"rubber"),
 "trim":("Ember Nest / softly brushed quiet brass pivot",(.318,.194,.119),.416,.0,"brass"),
 "dark":("Ember Nest / warm cocoa shade rubber covers",(.086,.051,.041),.725,.0,"base"),
 "magnet":("Ember Nest / satin buried iron catch disks",(.151,.123,.114),.422,.0,"metal"),
}
def Xrot(a):
    return np.asarray(((1.,0.,0.),(0.,math.cos(a),-math.sin(a)),(0.,math.sin(a),math.cos(a))))
def around(g,a):
    v,f,uv=g;return (v-J)@Xrot(a).T+J,f,uv
def oncase(P,loop=False,N=180,n=2.79):
    a=np.arange(N)*TAU/N;x=np.sign(np.cos(a))*abs(np.cos(a))**(2./n);y=np.sign(np.sin(a))*abs(np.sin(a))**(2./n)
    A=[];F=[]
    for z,w,d in P:
        u=(1.+.0113*np.cos(2.*a+.24)+.0043*np.cos(6.*a+.39))
        A.extend(stack(x*w*u,y*d*u,z+.0*a))
    for i in range(len(P) if loop else len(P)-1):F+=rows(i*N,((i+1)%len(P))*N,N)
    if not loop:F.extend((tuple(range(N)),tuple(range(len(A)-1,len(A)-1-N,-1))))
    v,f=data(A,F)
    return v,f,stack(np.tile(a/TAU,len(P)),(v[:,2]+.19*np.hypot(v[:,0],v[:,1]))/25.5)
def shell_base():
    P=((.70,18.41,9.61),(.70,22.21,12.21),(.84,23.65,13.48),(1.18,24.51,14.41),(1.66,25.22,15.04),
       (2.32,25.81,15.63),(3.25,26.38,16.14),(4.37,26.75,16.55),
       (5.82,26.95,16.71),(7.04,27.03,16.73),(8.82,27.00,16.70),(9.75,26.89,16.64),
       (10.11,26.69,16.52),(10.25,26.44,16.37),(10.24,25.95,16.07),(10.20,25.47,15.83),
       (10.04,25.24,15.64),(9.71,25.15,15.52),(8.94,25.16,15.50),
       (7.13,25.24,15.54),(5.88,25.11,15.45),(4.58,24.88,15.15),
       (3.64,24.44,14.61),(2.84,23.59,13.87),(2.25,22.74,13.01),(2.18,18.72,10.53))
    return oncase(P)
def lid_fixed():
    # Exterior-to-interior profile from independent original tuples.
    # Ordering starts at crown top and traverses the lip toward the inner ceiling.
    P=((19.87,3.51,1.97),(19.86,10.62,5.63),(19.78,17.48,9.0),(19.59,20.63,11.68),
       (19.22,22.81,13.34),(18.67,24.11,14.48),(17.79,25.18,15.38),(16.32,26.08,16.09),
       (14.71,26.65,16.57),(13.03,26.98,16.77),(11.84,27.01,16.80),(11.12,27.0,16.76),
       (10.7,26.84,16.63),(10.51,26.51,16.39),(10.49,26.02,16.04),(10.48,25.57,15.82),
       (10.67,25.21,15.66),(11.26,25.0,15.55),(12.15,24.87,15.45),(13.3,24.71,15.29),
       (14.4,24.52,15.05),(15.8,24.04,14.72),(16.7,23.51,14.31),(17.33,22.72,13.78),
       (17.72,21.6,12.70),(17.93,18.08,10.12),(17.98,12.4,6.55),(17.98,3.55,1.97))
    return oncase(P)
def sole():
    return oncase(((0.,20.71,11.08),(0.,22.39,12.27),(.09,23.10,12.89),(.18,23.48,13.22),
        (.45,23.58,13.36),(.77,23.42,13.23),(.93,23.11,12.96),(.93,21.11,11.30),
        (.86,20.77,11.10),(.53,20.62,10.97)),True)
def ring(P,N=98,loop=False,center=(0.,0.,0.),tilt=False,stretch=(1.,1.)):
    a=np.arange(N)*TAU/N;A=[];F=[]
    for ax,rx in P:
        r0=rx*np.cos(a)*stretch[0];r1=rx*np.sin(a)*stretch[1]
        A.extend(stack(ax+0.*a,r0,r1) if tilt else stack(r0,r1,ax+0.*a))
    for i in range(len(P) if loop else len(P)-1):F+=rows(i*N,((i+1)%len(P))*N,N)
    if not loop:F.extend((tuple(range(N)),tuple(range(len(A)-1,len(A)-1-N,-1))))
    v,f=data(np.asarray(A)+np.asarray(center),F)
    return v,f,stack(np.tile(a/TAU,len(P)),v[:,0 if tilt else 2]/7.8)
def pin():
    P=((-14.78,.52),(-14.76,.94),(-14.67,1.21),(-14.49,1.34),(-14.24,1.39),
       (-13.99,1.28),(-13.76,.98),(-13.62,.914),(-11.,.917),(0.,.916),(11.,.917),
       (13.62,.912),(13.76,.982),(13.99,1.28),(14.24,1.39),(14.49,1.34),(14.67,1.21),
       (14.76,.94),(14.78,.52))
    return ring(P,106,center=J,tilt=True)
def sleeve(L,R,move=False):
    p=((L,1.16),(L+.16,1.087),(L+.54,1.062),(R-.54,1.061),(R-.16,1.09),(R,1.16),
       (R+.024,1.63),(R-.07,2.15),(R-.31,2.39),(R-.84,2.53),
       (L+.84,2.52),(L+.31,2.39),(L+.07,2.16),(L-.024,1.63))
    return ring(p,102,True,J,True)
def pill(center,dims,n=94):
    center=np.asarray(center);a=np.arange(n)*TAU/n;V=[];F=[]
    for f in (-.99,-.96,-.89,-.72,-.40,0.,.40,.72,.89,.96,.99):
        r=(1.-abs(f)**3.0)**(1./3.)
        x=np.sign(np.cos(a))*abs(np.cos(a))**.72*r;y=np.sign(np.sin(a))*abs(np.sin(a))**.72*r
        V.extend(stack(center[0]+dims[0]*x,center[1]+dims[1]*y,center[2]+dims[2]*f+0.*a))
    for i in range(10):F+=rows(i*n,(i+1)*n,n)
    F.extend((tuple(range(n)),tuple(range(len(V)-1,len(V)-1-n,-1))))
    v,f=data(V,F);return v,f,stack((v[:,0]+30.)/62.,(v[:,1]+20.)/42.)
def bridge(x,z):
    return pill((x,15.83,z),(2.68 if z<10.7 else 6.6,1.85,1.30))
def thumb():
    return pill((0.,-16.35,11.43),(6.25,1.02,.80))
def catcher(x,up):
    y=-9.01
    if not up:
        P=((6.71,1.5),(6.71,2.1),(6.88,2.53),(7.17,2.63),(7.73,2.55),
           (9.30,2.48),(9.87,2.35),(10.02,2.20),(10.06,1.97),(9.99,1.82),
           (9.85,1.77),(8.54,1.76),(8.26,1.72),(8.19,1.56),(8.18,.96))
    else:
        P=((17.46,1.42),(17.41,2.07),(17.22,2.47),(15.71,2.52),(14.11,2.42),
           (12.05,2.41),(11.44,2.38),(10.86,2.28),(10.47,2.16),(10.43,1.97),
           (10.55,1.79),(10.80,1.75),(12.07,1.75),(12.34,1.65),(12.38,.96))
    return ring(P,96,center=(x,y,0.))
def disc(x,up):
    P=((10.57,1.2),(10.59,1.57),(10.72,1.70),(11.47,1.71),(11.63,1.59),(11.69,.98)) if up else (
       (8.31,1.03),(8.32,1.53),(8.49,1.69),(9.76,1.70),(9.90,1.60),(9.94,1.25))
    return ring(P,86,center=(x,-9.01,0.))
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
    def tri_cap(a,p,rev=False):
        f.extend((p,a[j],a[(j+1)%len(a)]) if rev else (p,a[(j+1)%len(a)],a[j]) for j in range(len(a)))
    def mesh():return data(v,f)
    return batch,strip,close,tri_cap,mesh

PLUG_PROFILE=(
    (-10.40,.45),(-10.33,.87),(-10.18,1.31),(-9.96,1.61),(-9.56,1.95),(-9.12,2.16),
    (-8.81,2.51),(-8.35,3.23),(-7.72,3.81),(-7.08,4.13),(-6.57,4.29),(-6.24,4.27),
    (-6.12,4.09),(-6.24,3.87),(-6.41,3.55),(-6.67,3.16),(-6.91,2.79),(-7.08,2.40),
    (-6.97,2.20),(-6.36,2.08),(-5.45,2.14),(-4.97,2.39),(-4.55,2.93),(-4.05,3.54),
    (-3.56,4.10),(-2.98,4.58),(-2.33,4.86),(-1.87,4.92),(-1.56,4.83),(-1.39,4.65),
    (-1.47,4.38),(-1.69,4.03),(-1.99,3.63),(-2.28,3.18),(-2.54,2.74),(-2.61,2.35),
    (-2.31,2.12),(-1.70,2.05),(-.924,2.19),(-.43,2.45),(.042,2.98),(.51,3.64),
    (1.14,4.32),(1.83,4.91),(2.61,5.35),(3.24,5.49),(3.74,5.46),(4.08,5.26),
    (4.23,5.02),(4.07,4.66),(3.76,4.21),(3.43,3.73),(3.02,3.24),(2.75,2.81),
    (2.64,2.40),(2.81,2.24),(3.38,2.19),(4.04,2.28),(4.97,2.48),(5.70,2.72),
    (6.34,3.03),(6.99,3.47),(7.51,3.92),(8.15,4.32),(8.78,4.43),(9.53,4.38),
    (10.01,4.09),(10.40,3.58),(10.67,2.95),(10.82,2.11),(10.88,1.23),(10.89,.69))
def profile_points(a,target):
    a=np.asarray(a,float);k=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))]
    t=np.unique(np.r_[k,np.linspace(0.,k[-1],target)])
    return stack(cubic(t,k,a[:,0]),cubic(t,k,a[:,1]))
def plug_mesh(sign=1):
    p=profile_points(PLUG_PROFILE,228);a=np.arange(158)*TAU/158.
    V=[];F=[];N=len(a)
    for y,r in p:
        g=S((y-3.8)/5.3);w=S((y+8.6)/12.)
        micro=1.-.019*np.cos(2.*a+.39)*w+.0066*w*np.sin(3.*a+y*.365)
        x=r*micro*np.cos(a)*(1.+.092*g)
        z=r*micro*np.sin(a)*(1.-.355*g);z+=.063*np.sin(a*2.+y*.38)*(1.-g)
        v=stack(x,y+.033*y*np.cos(a)**2*(1.-g)+0.*a,z-.245*g)
        V.extend(v)
    for i in range(len(p)-1):F+=rows(i*N,(i+1)*N,N)
    F.extend((tuple(range(N)),tuple(range(len(V)-1,len(V)-1-N,-1))))
    v,f=data(V,F)
    uv=stack(np.tile(a/TAU,len(p)),np.repeat(np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]/14.7,N))
    v[:,:2]*=sign
    x=CX[0] if sign>0 else CX[1]
    v+=np.asarray((x,CY,3.406-v[:,2].min()))
    return v,f,uv
def tray():
    # The one-piece moulded tray uses a shared seam. It contains two genuine
    # blind wells, not vertex-painted ovals or two disconnected cups.
    add,strip,close,tri_cap,mesh=plate_builder();K=26;t=np.arange(K)/K
    for j,(lo,hi) in enumerate(((-22.42,0.),(0.,22.42))):
        u=np.r_[lo+(hi-lo)*t,hi+0.*t,hi-(hi-lo)*t,lo+0.*t]
        ra=13.65
        w=np.r_[-ra+0.*t,-ra+2*ra*t,ra+0.*t,ra-2*ra*t]
        x=u*(1.-.252*(abs(w)/ra)**6);y=w*(1.-.277*(abs(u)/22.42)**6)
        C=np.array((CX[j],CY));A=np.arctan2((y-CY)/12.19,(x-CX[j])/6.99)
        U=np.sign(np.cos(A))*abs(np.cos(A))**.91;V=np.sign(np.sin(A))*abs(np.sin(A))**.82
        W=1.+.046*np.sin(A)*(1. if j==0 else -1.)
        def ring0(z,rx,ry):return add(stack(C[0]+rx*W*U,C[1]+ry*V,z+0.*U))
        YA=add(stack(x,y,8.15+0.*y));YB=ring0(8.15,7.03,12.19)
        rim=[YA,YB,ring0(7.93,6.78,12.02),ring0(7.44,6.59,11.84),ring0(6.70,6.39,11.63),
            ring0(5.77,6.12,11.31),ring0(4.89,5.73,10.78),ring0(4.15,5.10,10.06),
            ring0(3.63,4.55,9.38),ring0(3.37,4.01,8.57),ring0(3.30,3.72,8.03)]
        for a,b in zip(rim[:-1],rim[1:]):strip(a,b)
        # A floor cap has opposite orientation to the enclosing skin edge.
        A0=add(stack(x*.976,y*.980,2.31+0.*x))
        close(YA[0:K+1],A0[0:K+1]);close(YA[2*K:3*K+1],A0[2*K:3*K+1])
        if j==0:close([YA[k%(4*K)] for k in range(3*K,4*K+1)],[A0[k%(4*K)] for k in range(3*K,4*K+1)])
        if j==1:close(YA[K:2*K+1],A0[K:2*K+1])
        # Add explicitly reversed single-volume endcaps (no doubled central wall).
        Ctop=add([np.array((C[0],C[1],3.30))]);Cbot=add([np.array((C[0],C[1],2.31))])
        tri_cap(rim[-1],Ctop[0],False)
        tri_cap(A0,Cbot[0],True)
    v,f=mesh();return v,f,stack((v[:,0]+22.5)/45.,(v[:,1]+14.)/28.)
def design():
    yield "Base_formed_terracotta_pod","case",shell_base(),None
    yield "Base_anti_rattle_rubber_sole","dark",sole(),None
    yield "Base_one_piece_tray_two_true_blind_wells","tray",tray(),None
    yield "Lid_upper_formed_terracotta_shell","case",around(lid_fixed(),OPEN),None
    yield "Lid_satin_eased_thumb_lift","lip",around(thumb(),OPEN),None
    yield "Base_left_hinge_attach_tang","case",bridge(-10.8,9.72),None
    yield "Base_right_hinge_attach_tang","case",bridge(10.8,9.72),None
    yield "Base_left_bored_hinge_ear","trim",sleeve(-13.72,-8.06),None
    yield "Base_right_bored_hinge_ear","trim",sleeve(8.06,13.72),None
    yield "Lid_moving_bored_hinge_sleeve","trim",around(sleeve(-7.81,7.81,True),OPEN),None
    yield "Lid_hinge_attach_tang","case",around(bridge(0.,11.11),OPEN),None
    yield "Base_full_true_pin_through_hinge","trim",pin(),None
    for x,s in ((-18.71,"left"),(18.71,"right")):
        yield f"Base_{s}_catch_blind_seat","dark",catcher(x,False),None
        yield f"Base_{s}_latch_inset_disk","magnet",disc(x,False),None
        yield f"Lid_{s}_catch_blind_seat","dark",around(catcher(x,True),OPEN),None
        yield f"Lid_{s}_latch_inset_disk","magnet",around(disc(x,True),OPEN),None
    yield "Plug_Left_soft_triple_skirt","plug",plug_mesh(1),None
    yield "Plug_Right_soft_triple_skirt","plug",plug_mesh(-1),None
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
    u=a.uv_layers.new(name="Ember Nest / rounded molded cup, silicone skirts, and pin UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Loaded at display hinge angle, two passive earplugs in molded wells. No performance claims."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        o=obj(name,g,[mats[k]],ids)
        if name.startswith('Lid_'):o['hinge_display_angle_degrees']=math.degrees(-OPEN)
        if name.startswith('Plug_'):o['assembly']='Part of the identical passive pair; no acoustic performance is represented.'
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H261 BUILD COMPLETE",out,flush=True)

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




def adapt(T,angle):
    return (T-J)@Xrot(angle).T+J
def closed(Q,n):
    v,T=Q[n]
    return (adapt(v,-OPEN),adapt(T,-OPEN)) if n.startswith("Lid_") else (v,T)
def proof(Q):
    bas,BT=Q["Base_formed_terracotta_pod"]
    tr,TT=Q["Base_one_piece_tray_two_true_blind_wells"]
    ld,LT=closed(Q,"Lid_upper_formed_terracotta_shell")
    pi,PT=Q["Base_full_true_pin_through_hinge"];hParts=[
      ("Base_left_bored_hinge_ear",-13.72,-8.06),("Lid_moving_bored_hinge_sleeve",-7.81,7.81),
      ("Base_right_bored_hinge_ear",8.06,13.72)]
    axis=[];C=np.array((J[1],J[2]))
    for n,L,R in hParts:
        v,T=Q[n];raw=[]
        for x in np.linspace(L+.319,R-.319,23):
            A=cut(T,x,0);B=cut(PT,x,0)
            raw+=gaps(A,B,C,82,.131,.216,"re-opened axle and true bore",(n,x),outer=True)
        axis.append(dict(real_joint=n,shaft_radial_running_clearance_mm=[min(raw),max(raw)],probes=len(raw)))
    par=[Q[n][0] for n,_,_ in hParts]
    sideA=float(par[1][:,0].min()-par[0][:,0].max());sideB=float(par[2][:,0].min()-par[1][:,0].max())
    assert .19<sideA<.217 and .19<sideB<.217,(sideA,sideB)
    # The outer hinge knuckles engage the actual side molded tangs.
    for k,x,key in [(0,-10.74,"left"),(2,10.74,"right")]:
        LE=cut(Q[f"Base_{key}_hinge_attach_tang"][1],x,0)
        RE=cut(Q[hParts[k][0]][1],x,0)
        assert len(LE)>40 and len(RE)>40 and segment_cross(LE,RE),(key,"tang not joined to ear")
        assert segment_cross(cut(BT,x,0),LE),(key,"tang not rooted in case")
    m,c=closed(Q,"Lid_hinge_attach_tang")
    assert segment_cross(cut(c,.047,0),cut(LT,.047,0))
    assert segment_cross(cut(c,.047,0),cut(closed(Q,"Lid_moving_bored_hinge_sleeve")[1],.047,0))
    pads=[]
    seat=[Q["Base_left_catch_blind_seat"][1],Q["Base_right_catch_blind_seat"][1]]
    clas=[closed(Q,"Lid_left_catch_blind_seat")[1],closed(Q,"Lid_right_catch_blind_seat")[1]]
    for side,x,B,L in zip(("left","right"),(-18.71,18.71),seat,clas):
        mb,mB=Q[f"Base_{side}_latch_inset_disk"];ml,mL=closed(Q,f"Lid_{side}_latch_inset_disk")
        P=np.array((x,-9.01));samples=[]
        for Z,A,D in zip((8.74,9.12,9.58,10.91,11.16,11.43),(B,B,B,L,L,L),(mB,mB,mB,mL,mL,mL)):
            samples+=gaps(cut(A,Z,2),cut(D,Z,2),P,84,.038,.167,"catch disk within lifted real seat",(side,Z))
        h=float(ml[:,2].min()-mb[:,2].max())
        assert .59<h<.67,(side,mb[:,2].max(),ml[:,2].min())
        # UV and normal seams may duplicate native vertices at the same face
        # coordinates; deduplicate before averaging the sampled circle.
        bp=mb[np.abs(mb[:,2]-mb[:,2].max())<.00025,:2]
        tp=ml[np.abs(ml[:,2]-ml[:,2].min())<.00025,:2]
        bc=np.unique(np.round(bp.astype(float),6),axis=0).mean(axis=0)
        tc=np.unique(np.round(tp.astype(float),6),axis=0).mean(axis=0)
        alignment=float(np.linalg.norm(bc-tc));assert alignment<.004,(side,bc,tc)
        pads.append(dict(side=side,closed_face_center_alignment_error_mm=alignment,closed_disc_face_clearance_mm=h,
                      real_magnet_radial_fit_mm=[min(samples),max(samples)],disc_probes=len(samples)))
    xx=np.linspace(-25.183,25.187,25);sweeps=0
    ctr=[cut(BT,x,0) for x in xx]
    for a in np.linspace(0.,OPEN,19):
        L=adapt(LT,a)
        for Z,x in zip(ctr,xx):
            E=cut(L,x,0)
            assert len(Z)>=12 and len(E)>=10 and not segment_cross(Z,E),("case shell poses touch",a,x)
            sweeps+=1
    inner=Columns(TT,2.0);outer=Columns(LT,2.0);result=[]
    for i,(n,sign) in enumerate((("Plug_Left_soft_triple_skirt",1.),("Plug_Right_soft_triple_skirt",-1.))):
        v,T=Q[n];origin=np.array((CX[i],CY,0.))
        AA=(T-origin)*np.array((sign,sign,1.))
        # Recover the native center height by measuring the rounded longitudinal
        # center cap, not inferred from the geometry's overall bounds.
        yz=cut(AA,-10.244,1);L=line(yz,.031)
        assert len(L)==2,(n,"domed nose radius",L)
        mid=(L[0]+L[1])*.5
        crests=[];trough=[]
        for g,y in enumerate((-6.393,-1.822,3.481,-5.630,-.905,4.901)):
            A=cut(AA,y,1)
            H=[radial(A,np.asarray((0.,mid)),np.array((sg,0.)),True) for sg in (-1.,1.)]
            assert len(A)>32 and all(h is not None for h in H),(n,y,H)
            value=sum(H)
            if g<3:crests.append(value)
            else:trough.append(value)
        assert 8.13<crests[0]<8.89 and 9.40<crests[1]<10.21 and 10.46<crests[2]<11.26
        assert min(a-b for a,b in zip(crests,trough))>3.15,(crests,trough)
        mbot=[];mtop=[];slices=0
        vv=np.unique(v,axis=0);vv=vv[np.lexsort((vv[:,1],vv[:,0],vv[:,2]))]
        for q in vv[::11]:
            if q[2]<=8.152:
                H=inner.hits(q[:2],2.02,8.181)
                assert len(H)>=2 and H[-1]<q[2]-.044,(n,q,H)
                mbot.append(q[2]-H[-1])
            if q[2]>=10.57:
                H=outer.hits(q[:2],10.421,20.26)
                assert len(H)>=2 and H[0]>q[2]+1.92,(n,q,H)
                mtop.append(H[0]-q[2])
        for h in np.linspace(3.48,8.101,25):
            A=cut(TT,h,2);B=cut(T,h,2)
            assert len(A)>42 and len(B)>42 and not segment_cross(A,B),("plug seat sections intersect",n,h)
            slices+=1
        floor=inner.hits(v[v[:,2].argmin(),:2],2.02,8.19)
        low=float(v[:,2].min()-floor[-1])
        assert .091<low<.126 and len(mbot)>950 and len(mtop)>790,(n,low,len(mbot),len(mtop))
        result.append(dict(plug=n,individual_active_axis_length_mm=float(np.ptp(v[:,1])),
          measured_eased_skirt_cross_widths_mm=crests,narrow_relief_cross_widths_mm=trough,
          real_floor_relief_mm=low,stored_mouth_and_deep_pocket_minimum_clearance_mm=float(min(mbot)),
          plug_body_never_crosses_real_well_sections=slices,case_tray_vertical_insert_columns=len(mbot),
          cap_inside_minimum_clearance_mm=float(min(mtop)),cap_overhead_columns=len(mtop)))
    lowZ=Q["Base_anti_rattle_rubber_sole"][0][:,2].min()
    positive=float(ld[:,2].min()-bas[:,2].max())
    assert abs(float(lowZ))<.001 and .21<positive<.27
    VO=np.vstack([v for v,T in Q.values()]);VC=np.vstack([closed(Q,k)[0] for k in Q])
    so=np.ptp(VO,axis=0);sc=np.ptp(VC,axis=0)
    assert 54.4<sc[0]<55.2 and 36.2<sc[1]<38.1 and 19.7<sc[2]<20.1,(sc,so)
    assert 44.3<so[2]<45.2 and 102.99<abs(math.degrees(OPEN))<103.01
    return dict(closed_case_bounds_mm=sc.tolist(),open_loaded_showcase_bounds_mm=so.tolist(),case_hinge_sweep_degrees=abs(math.degrees(OPEN)),
       actual_case_shell_joint_motion_sections=sweeps,closed_shell_edge_min_vertical_gap_mm=positive,
       rotational_metal_assembly_sections=axis,moving_axle_ear_side_clearance_mm=[sideA,sideB],two_magnetic_closure_geometry_pairs=pads,
       matched_passive_pair_audits=result,witness_note="Closed shell and silhouette fit only. No sound attenuation, fit-to-person or health claims.")
def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,_,_ in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==22
    Q={};A={}
    for o in mesh:
        n=o.name.split(".")[0];k=D[n];v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        q=topology(v,f);r=normals(v,f);vol0=vol(v,f)
        assert q==r==0 and vol0>.15 and np.isfinite(v).all(),(n,q,r,vol0)
        assert o.data.uv_layers and len(o.data.materials)==1
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(p.vertices) for p in o.data.loop_triangles];P=v[np.asarray(t)]
        else:P=triangles(v,f)
        Q[n]=(v,P);A[n]=dict(vertices=len(v),faces=len(f),non_two_incident_edges=q,reversed_local_edges=r,
           volume_mm3=vol0,dimensions_mm=np.ptp(v,axis=0).tolist(),material=k)
    result=dict(asset=ASSET,format=mode,objects=A,hinged_case_and_passive_pair_fit=proof(Q),blender=bpy.app.version_string)
    raw=json.dumps(result,indent=2,allow_nan=False);fp=out/f"audit-{mode}.json"
    if not fp.exists():fp.write_text(raw+"\n",encoding="utf8")
    print("H261 AUDIT PASS",mode,raw,flush=True)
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






def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];active=list(parts)
    if view=="closed":
        offset=(J-Xrot(-OPEN)@J)*M
        for o in parts:
            if o.name.startswith("Lid_"):
                o.rotation_euler.x=-OPEN;o.location=Vector(tuple(offset))
    if view in ("out","pair"):
        for o in parts:
            if o.name.startswith("Plug_Left"):
                o.rotation_euler.z=math.radians(-15.)
                o.location=(-.006,-.035,-.00327) if view=="out" else (-.002,.0007,-.00327)
            elif o.name.startswith("Plug_Right"):
                o.rotation_euler.z=math.radians(19.)
                o.location=(.009,-.034,-.00327) if view=="out" else (.005,-.001,-.00327)
            elif view=="pair":
                o.hide_render=True
        if view=="pair":active=[o for o in parts if o.name.startswith("Plug_")]
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=3.5,location=(0.,0.,-.00007))
    stage=bpy.data.materials.new("Stage only / wine-walnut textured bedside surface")
    stage.diffuse_color=(.022,.015,.019,1.);stage.use_nodes=True
    n=stage.node_tree.nodes;l=stage.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.024,.016,.022,1.);p.inputs["Roughness"].default_value=.862
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=3853.;b.inputs["Strength"].default_value=.158;b.inputs["Distance"].default_value=.000079
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    lamps=(
       ("Fine warm raking near-window",(-.089,-.127,.128),7.4,.081,.113,(1.,.917,.842)),
       ("Soft bronze earplug outline",(.067,.056,.103),5.1,.049,.074,(1.,.862,.745)),
       ("Low restrained contrasting bounce",(.075,-.081,.052),1.0,.055,.039,(.899,.946,1.)),
    )
    Aim=(0.,0.,.016 if view not in ("pair","closed") else .008)
    for name,(x,y,z),e,w,h,col in lamps:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,-y if view=="hinge" else y,z);aim(o,Aim)
    w=bpy.data.worlds.new("Stage only / soft dim cinnamon shop return");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.439,.392,.424,1.);p.inputs["Strength"].default_value=.102
    d=bpy.data.cameras.new("Ember Nest / silicone and copper scale");d.type="ORTHO";d.clip_start=.001;d.clip_end=8.
    o=bpy.data.objects.new("Ember Nest / silicone and copper scale",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(.059,-.112,.091);aim(o,(0.,.006,.018));framed(o,active,aspect)
    elif view=="out":
        o.location=(-.066,-.111,.088);aim(o,(0.,-.009,.016));framed(o,active,aspect)
    elif view=="pair":
        o.location=(.027,-.038,.052);aim(o,(.002,0.,.0058));framed(o,active,aspect)
    elif view=="closed":
        o.location=(.067,-.094,.089);aim(o,(0.,.001,.0095));framed(o,active,aspect)
    elif view=="hinge":
        C=np.asarray((0.,.017,.012));o.location=Vector(tuple(C+(.015,.085,.049)));aim(o,C);d.ortho_scale=.046
    else:
        C=np.asarray((0.,-.002,.016));o.location=Vector(tuple(C+(.033,-.071,.064)));aim(o,C);d.ortho_scale=.061
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.55
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H261 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","out","closed","hinge","pair"),nargs="?")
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
