"""H282 Cedar Gauge, original hand-held analogue luggage spring-scale visualization.
Category and mechanism references (not design copies):
https://www.travelonbags.com/shop/travel-electronics/luggage-scales/stop-and-lock-luggage-scale-with-tape-measure/19325-500.html
https://www.powerbygogreen.com/tr1300bk
https://www.saintbond.com/pt/produto/analog-luggage-scale-portable-hanging-scale-measuring-tape/
The hand aperture, suspended handle witness, rod travel, spring extension and
dial motion are genuine digital geometry. Not calibrated; no weight/force or capacity claim.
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

ASSET="H282";STEM="h282_cedar_gauge_suspended_luggage_scale";M=.001;TAU=math.tau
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

def G(v,f,uv=None):
    v,f=data(v,f)
    if uv is None:uv=stack((v[:,0]+.31*v[:,2])/53.,(v[:,1]+.39*v[:,2])/84.)
    return v,f,uv

def round_rect(w,l,r,n=20):
    w,l=w/2.,l/2.
    assert r<min(w,l)
    a=np.concatenate([q*TAU/4.+np.linspace(0.,TAU/4.,n) for q in range(4)])
    d=np.repeat(((w-r,l-r),(-w+r,l-r),(-w+r,-l+r),(w-r,-l+r)),n,axis=0)
    return d+r*stack(np.cos(a),np.sin(a))

def slab(cx,cy,W,L,R,z0,z1,rim=.42,waves=0.):
    n=80;f=[];v=[]
    for iz,(m,d) in enumerate(((0.,rim),(.21,rim*.25),(.57,0.),(.84,rim*.16),(1.,rim*.75))):
        p=round_rect(W-2*d,L-2*d,R-d)+np.asarray((cx,cy))
        zz=z0+(z1-z0)*m+waves*np.sin((p[:,1]-cy)*.043)*np.cos((p[:,0]-cx)*.053)
        v.extend(np.c_[p,zz+0.*p[:,0]])
        if iz:f+=rows((iz-1)*n,iz*n,n)
    f.extend((tuple(range(n)),tuple(range(len(v)-1,len(v)-n-1,-1))))
    return G(v,f)

def annulus(C,P):
    n=80;f=[];v=[]
    for z,w,l,r in P:
        X=round_rect(w,l,r)
        v.extend(np.c_[C[0]+X[:,0],C[1]+X[:,1],z+0.*X[:,0]])
    for i in range(len(P)):f+=rows(i*n,((i+1)%len(P))*n,n)
    return G(v,f)


DZ=100.85
PIV=np.asarray((0.,0.,DZ));WIRE=(0.,3.14);TRAVEL=10.4
RATIO=7.31;TICK0=math.radians(-130.);ARC=math.radians(260.)
PITCH=TAU*RATIO/16;KEY="Suspension extension"
MATS={
 "shell":("Cedar Gauge / softly grained warm oatmeal enamel",(.422,.321,.208),.616,.078,"flap"),
 "trim":("Cedar Gauge / cedar-umber inner shell gasket",(.179,.091,.056),.638,.089,"welt"),
 "grip":("Cedar Gauge / charcoal spruce-sage soft grip",(.080,.136,.102),.750,.309,"band"),
 "dial":("Cedar Gauge / deep spruce printed dial",(.043,.121,.096),.633,.036,"leather"),
 "mark":("Cedar Gauge / almond dial paint numeral and marks",(.708,.546,.340),.698,.105,"paper"),
 "flag":("Cedar Gauge / persimmon red moving indicator",(.625,.155,.058),.487,.083,"flap"),
 "metal":("Cedar Gauge / warm nickel sprung hinge metal",(.455,.381,.281),.368,.031,"brass"),
 "spring":("Cedar Gauge / smoky bronze visible coil",(.281,.165,.083),.427,.045,"brass"),
 "mat":("Cedar Gauge / burnt cork rear grip and shadow",(.089,.052,.047),.744,.081,"welt"),
}
def case_main():
    # The authored lower cutout is a real omitted circumferential sector.
    n=165;t=np.linspace(-TAU/4.+.272,TAU*3/4.-.272,n);p=[]
    for y,rx,rz in ((-11.12,39.09,38.13),(-9.16,40.87,40.1),(-5.94,42.01,41.36),
       (1.63,42.36,41.79),(8.24,42.12,41.35),(12.40,41.07,39.75),(13.54,38.91,37.84),
       (11.92,35.66,34.93),(-7.86,35.49,34.78),(-10.87,36.13,35.27)):
        x=rx*np.cos(t)*(1.+.018*np.sin(t));z=DZ+rz*np.sin(t)+.20*np.cos(3*t)
        p.extend(np.c_[x,np.full(n,y)+.36*np.sin(t),z])
    P=10;f=[];a=np.asarray(p)
    for i in range(P-1):
        for j in range(n-1):
            q=i*n+j;r=(i+1)*n+j;f.append((q,r,r+1,q+1))
    for j in range(n-1):
        q=(P-1)*n+j;f.append((q,j,j+1,q+1))
    f.extend((tuple(i*n for i in range(P-1,-1,-1)),tuple(i*n+n-1 for i in range(P))))
    return G(a,f)
def rep(p,C=(0.,0.,DZ),n=128):
    return disc(p,C,n,1)
def rear_shell():
    return rep(((11.82,36.26,34.16),(12.79,39.06,37.06),(13.86,39.61,37.85),
       (15.05,39.45,37.79),(16.05,37.91,36.42),(16.55,34.83,34.78),(16.76,30.14,30.14)))
def rubber_inlay():
    return rep(((16.10,27.71,21.45),(16.44,28.61,22.78),(17.47,28.65,22.92),(17.93,28.06,22.34),
       (18.08,27.36,21.38)),(0.,0.,96.0),112)
def rim():
    return disc(((-17.74,34.62),(-17.41,35.86),(-16.49,37.51),(-14.40,38.34),(-12.84,38.45),(-11.6,37.95),
       (-11.36,34.20),(-11.93,33.39),(-15.77,33.24),(-17.54,33.76)),
       (0.,0.,DZ),145,1,True)
def gasket():
    return disc(((-13.01,36.47),(-12.79,38.39),(-11.99,38.51),(-11.47,36.23),
       (-11.69,35.54),(-12.67,35.74)),(0.,0.,DZ),122,1,True)
def glass():
    return rep(((-17.085,31.78),(-16.98,32.59),(-16.725,33.26),(-16.18,33.31),
       (-15.63,32.92),(-15.38,32.02)))
def actual_dial():
    return disc(((-13.002,32.68),(-12.91,33.62),(-12.15,34.37),(-11.55,34.39),
       (-11.31,33.72),(-11.31,2.45),(-11.51,2.24),(-12.79,2.24),(-13.002,2.44)),
       (0.,0.,DZ),139,1,True)
def ring_inside():
    return disc(((-14.51,33.07),(-13.79,33.06),(-13.36,32.83),(-13.42,32.41),
         (-14.25,32.42),(-14.68,32.73)),(0.,0.,DZ),132,1,True)
def carrier_bore():
    return rep(((4.11,3.15),(4.38,5.62),(5.7,7.66),(7.41,7.69),(10.61,6.85),
        (12.01,4.96)),(0.,0.,DZ),96)
def pinion():
    # Two recessed chamfer slopes and a true 16-lobe tooth envelope.
    N=16*32;t=TAU*np.arange(N)/N; q=abs(((t/TAU*16+.5)%1.)-.5)
    w=1.-S((q-.139)/.167);v=[];f=[]
    for h,dr,dw in ((-4.64,-.41,.18),(-4.27,-.25,.57),(-3.54,0.,.97),
       (3.35,0.,.97),(4.20,-.25,.57),(4.52,-.42,.20)):
        r=6.91+dw*w+dr
        v.extend(np.c_[r*np.cos(t),np.full(N,h),DZ+r*np.sin(t)])
    for s in range(5):f+=rows(s*N,(s+1)*N,N)
    f.extend((tuple(range(N)),tuple(range(len(v)-1,len(v)-1-N,-1))))
    return G(v,f)
def shaft_pin():
    return rep(((-14.42,1.19),(-14.24,2.03),(-13.85,2.54),(-13.44,2.64),(-12.98,1.94),
        (-10.52,1.81),(5.03,1.80),(7.31,1.99)),(0.,0.,DZ),96)

def flatten(g):return g[0][:,[0,2,1]],g[1],g[2]
def plaque(cx,cz,W,L,r,y0,y1,rim=.4):
    v,f,u=slab(cx,cz,W,L,r,y0,y1,rim)
    return G(v[:,[0,2,1]],f)
def arm(s):
    vals=((-27.10,0.,128.45,5.10,5.52),(-31.42,0.,134.51,5.04,5.42),(-35.66,0.,144.06,4.43,5.07),
       (-37.13,0.,154.71,4.32,4.91),(-35.12,0.,163.84,4.36,4.95),(-28.06,0.,170.91,4.41,4.98),
       (-17.25,0.,175.38,4.41,4.98),(0.,0.,176.42,4.40,4.99),(17.20,0.,175.61,4.39,4.94),
       (28.21,0.,171.0,4.40,4.98),(35.34,0.,163.63,4.35,4.94),(37.18,0.,154.48,4.34,4.91),
       (35.60,0.,143.67,4.51,5.02),(31.43,0.,134.48,4.96,5.39),(27.12,0.,128.43,5.03,5.50))
    return tube(vals,main=(0.,1.,0.),path_n=139,n=46)
def palm_grip():
    P=[]
    for x in np.linspace(-27.6,27.7,111):
        z=176.82-5.15*(abs(x)/27.5)**2.
        t=(x+30.3)/60.6
        crown=5.62-.38*np.cos(TAU*t*4.)-.41*(abs(x)/27.8)**5
        P.append((x,0.,z,crown,7.21-.84*(abs(x)/27.8)**3.))
    return tube(P,main=(0.,1.,0.),path_n=None,n=44)
def handle_seat(x):
    return plaque(x,130.98,14.10,17.22,5.14,-5.93,6.20,.76)
def handle_crown():
    Q=[]
    for x in np.linspace(-19.31,19.21,11):
        z=176.82-5.15*(abs(x)/27.5)**2.+5.07
        Q.append(tube([(x-.12,-5.05,z-.1,.268,.41),(x,0.,z+.53,.39,.39),
                           (x+.12,5.05,z-.1,.29,.40)],main=(1.,0.,0.),path_n=14,n=13)[:2])
    return G(*concat(Q))
def ring_guide():
    return disc(((56.82,4.19),(57.37,7.15),(59.22,7.78),(67.58,7.79),(73.91,6.82),(75.88,6.15),
       (76.42,4.18),(75.92,3.61),(57.58,3.61)),(0.,WIRE[1],0.),103,2,True)
def lower_shoe(x):
    return plaque(x,60.32,15.5,10.82,3.11,-6.7,11.4,.66)
def moving_rod():
    return disc(((56.42,3.03),(57.52,3.14),(63.45,3.18),(78.32,3.18),(87.22,3.11),
       (93.2,2.88),(94.1,2.32)),(0.,WIRE[1],0.),104,2)
def hook():
    V=((0.,3.14,64.46,3.15,3.10),(0.,3.14,48.28,3.18,3.21),(-2.26,3.14,42.72,3.32,3.32),
       (-8.73,3.14,38.04,3.64,3.55),(-13.58,3.14,31.17,3.70,3.65),
       (-15.62,3.14,19.23,3.80,3.70),(-12.99,3.14,9.78,3.77,3.65),
       (-6.32,3.14,4.84,3.74,3.63),(2.18,3.14,5.39,3.75,3.65),
       (9.28,3.14,11.82,3.69,3.57),(11.97,3.14,20.10,3.39,3.50),
       (10.04,3.14,28.29,2.99,3.27),(9.73,3.14,29.58,2.12,2.31))
    return tube(V,main=(0.,1.,0.),path_n=186,n=58)
def stay_crossbar():
    return plaque(-2.88,85.48,29.29,7.81,2.29,-.42,6.20,.58)
def coil():
    E=8.60
    a=np.linspace(0.,E*TAU,516);p=a/(E*TAU)
    r=4.20-.37*np.cos(TAU*p*2.)*(1.-p)*.34
    c=stack(-13.71+r*np.cos(a),3.14+r*np.sin(a),91.22+31.44*p)
    Tv=unit(np.gradient(c,axis=0));U=unit(np.cross(Tv,stack(np.cos(a),np.sin(a),a*0.)))
    V=unit(np.cross(Tv,U));d=np.arange(24)*TAU/24.
    verts=(c[:,None,:]+.52*(U[:,None,:]*np.cos(d)[None,:,None]+V[:,None,:]*np.sin(d)[None,:,None])).reshape(-1,3)
    f=[]
    for j in range(len(a)-1):f+=rows(j*24,(j+1)*24,24)
    f.extend((tuple(range(24)),tuple(range(len(verts)-1,len(verts)-25,-1))))
    g=G(verts,f);z=g[0].copy()
    z[:,2]-=TRAVEL*np.clip((122.75-z[:,2])/31.44,0.,1.)
    return g,(z,g[1],g[2])
def seating_spools(top):
    h=122.5 if top else 91.5
    P=((h-4.16,2.2),(h-3.85,4.29),(h-2.31,4.86),(h-.41,4.52),(h+1.42,3.38),(h+3.38,2.59))
    return disc(P,(-13.71,3.14,0.),88,2)
def rack_body():
    return plaque(11.12,94.0,5.42,43.91,1.38,-3.02,5.13,.39)
def rack():
    f0=[];phase=PITCH*.5
    for j in range(-8,5):
        h=DZ+j*PITCH+phase
        X=np.array(((7.29,h-.41),(7.29,h+.41),(8.10,h+1.16),(8.69,h+1.16),(8.69,h-1.16),(8.10,h-1.16)))
        V=[];F=[]
        for y,d in ((-2.95,.86),(-2.59,1.),(4.50,1.),(4.92,.86)):
            p=np.array((8.69,h))+(X-np.array((8.69,h)))*d
            V.extend(np.c_[p[:,0],np.full(6,y),p[:,1]])
        for i in range(3):F+=rows(i*6,(i+1)*6,6)
        F.extend((tuple(range(6)),tuple(range(23,17,-1))));f0.append(data(V,F))
    return G(*concat(f0))
def block_to_anchor():
    return plaque(-13.71,126.08,16.72,8.31,3.04,-.21,11.70,.54)
def pointer():
    # Counterweight continues below the real central spindle and out to a slender tip.
    X=np.array(((-2.85,-9.42),(-1.48,-11.13),(1.48,-11.13),(2.85,-9.42),(2.4,-4.18),
       (1.41,7.32),(.86,20.72),(.27,27.71),(-.27,28.14),(-.84,21.75),(-1.38,7.32),(-2.4,-4.20)))
    V=[];F=[]
    for y,s in ((-14.51,.967),(-14.36,1.0),(-13.64,1.0),(-13.49,.98)):
        X0=s*X;a=TICK0
        u=X0[:,0]*np.cos(a)+X0[:,1]*np.sin(a);w=-X0[:,0]*np.sin(a)+X0[:,1]*np.cos(a)
        V.extend(np.c_[u,np.full(len(X),y),DZ+w])
    for k in range(3):F+=rows(k*len(X),(k+1)*len(X),len(X))
    F.extend((tuple(range(len(X))),tuple(range(len(V)-1,len(V)-1-len(X),-1))))
    return G(V,F)

FONT={"0":("01110","10001","10001","10001","10001","10001","01110"),
 "1":("00100","01100","00100","00100","00100","00100","01110"),
 "2":("01110","10001","00001","00010","00100","01000","11111"),
 "5":("11111","10000","11110","00001","00001","10001","01110"),
 "K":("10001","10010","10100","11000","10100","10010","10001"),
 "G":("01110","10001","10000","10111","10001","10001","01110")}
def marks(numeral=False):
    parts=[]
    if not numeral:
        for j in range(26):
            theta=TICK0+ARC*j/25.
            w=.74 if j%5 else 1.10;r0=25.7 if j%5 else 24.4;r1=29.86
            dx=np.sin(theta);dz=np.cos(theta)
            P=((dx*r0,-13.14,DZ+dz*r0,w*.53,.10),(dx*(r0+.32),-13.16,DZ+dz*(r0+.32),w*.53,.11),
               (dx*(r1-.31),-13.16,DZ+dz*(r1-.31),w*.54,.11),(dx*r1,-13.14,DZ+dz*r1,w*.51,.10))
            parts.append(tube(P,main=(0.,1.,0.),path_n=0,n=14)[:2])
    else:
        A=[]
        for j in range(0,26,5):
            z=TICK0+ARC*j/25.
            A.append((str(j),np.sin(z)*20.8,DZ+np.cos(z)*20.3,.65))
        A.append(("KG",0.,DZ-16.05,.52))
        for w,x,z,s in A:
            xx=x-(len(w)*6-1)*s/2.0
            for t in w:
                for y,row in enumerate(FONT[t]):
                    for q,val in enumerate(row):
                        if val=="1":
                            parts.append(plaque(xx+q*s,z+(3-y)*s,s*.86,s*.86,s*.18,-13.19,-13.026,s*.095)[:2])
                xx+=6*s
    return G(*concat(parts))
def rear_fittings(s,k):
    x=s*25.73;z=DZ+k*21.60
    P=((15.96,1.9),(16.1,2.66),(16.62,2.73),(17.17,2.52),(17.39,2.09))
    return rep(P,(x,0.,z),83)

def design():
    def A(n,k,g,t=None):return n,k,g,t
    g,h=coil()
    d=[A("Split_main_oatmeal_enamel_housing","shell",case_main()),
      A("Back_round_enamel_service_cover","shell",rear_shell()),
      A("Back_smoky_cork_control_inlay","mat",rubber_inlay()),
      A("Front_real_seated_dial_bezel","shell",rim()),A("Front_umber_closed_dial_gasket","trim",gasket()),
      A("Front_shallow_domed_clear_dial_lens","lens",glass()),
      A("Front_separate_spruce_dial_disk","dial",actual_dial()),
      A("Front_small_inner_dial_raised_hairline","metal",ring_inside()),
      A("Front_real_dial_unit_kg_and_numbers","mark",marks(True)),
      A("Front_twenty_six_dial_radial_ticks","mark",marks(False)),
      A("Hand_continuous_structural_carry_arch","metal",arm(0)),
      A("Hand_palm_spruce_seamless_sleeve","grip",palm_grip()),
      A("Hand_eleven_real_grip_crown_ribs","grip",handle_crown()),
      A("Rod_fixed_through_bore_and_rounded_funnel","metal",ring_guide()),
      A("Internal_true_upper_spring_mount","trim",block_to_anchor()),
      A("Internal_true_upper_spool","spring",seating_spools(True)),
      A("Internal_8_turn_stretch_coil","spring",g,h),
      A("Internal_fixed_back_pinion_carrier","trim",carrier_bore()),
      A("Dial_real_center_axle_pin","metal",shaft_pin()),
      A("Drop_lower_guided_rod","metal",moving_rod()),
      A("Drop_continuous_hanging_luggage_hook","metal",hook()),
      A("Drop_internal_rack_support_body","trim",rack_body()),
      A("Drop_real_tooth_rack","metal",rack()),
      A("Drop_link_crossbar_between_coil_and_hook","metal",stay_crossbar()),
      A("Drop_internal_lower_spool","spring",seating_spools(False)),
      A("Turn_visible_eased_needle","flag",pointer()),
      A("Turn_real_sixteen_lobe_pinion","metal",pinion())]
    for i,k in ((1,"R"),(-1,"L")):
        d.extend((A(f"Hand_{k}_enamel_bolted_saddle","shell",handle_seat(i*27.19)),
                  A(f"Low_{k}_true_guide_support_shoe","shell",lower_shoe(i*12.87))))
        for j,l in ((1,"Upper"),(-1,"Lower")):
            d.append(A(f"Back_{k}_{l}_screw_head","metal",rear_fittings(i,j)))
    return d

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
    p.inputs["Base Color"].default_value=(*c,1.)
    p.inputs["Roughness"].default_value=r;p.inputs["Sheen Weight"].default_value=s
    N=512;U,V=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    rng=np.random.default_rng(280+sum(map(ord,k)));f=rng.standard_normal(U.shape)
    t=.022*f
    if k in ("leather","flap","welt"):
        y=V+.004*np.cos(TAU*(12*U+5*V));x=U+.004*np.sin(TAU*(U*12.-V*3.))
        P=np.sin(TAU*(86*x+.55*np.cos(TAU*y*94)))*np.sin(TAU*(92*y+.65*np.cos(TAU*x*64.)))
        t+=.080*np.maximum(-.35,P)+.087*np.cos(TAU*(U*2+V*4.))-.057*np.maximum(0.,f-1.2)
    elif k=="band":
        H=np.abs((U*7)%1.-.5);t+=.137*np.cos(TAU*(H*4.42+V*37.))+.095*np.cos(TAU*(U*93.+.5*V))
        t+=.22*np.exp(-((U-.106)/.031)**2)+.22*np.exp(-((U-.894)/.031)**2)
    elif k=="brass":
        p.inputs["Metallic"].default_value=.81
        t+=.046*np.cos(TAU*(U*112.+V*4.))+.029*np.cos(TAU*(V*11.+U*7.))
    elif k=="paper":
        t-=.038*np.maximum(0.,f-1.18);t+=.051*np.cos(TAU*(U*73.+V*78.))*.35
    elif k=="linen":
        t+=.13*np.cos(TAU*(U*142.+V*117.))
    c=np.asarray(c);im=img(n+" / original packed color map",c[None,None,:]*(1.+t[:,:,None]))
    x=d.new("ShaderNodeTexImage");x.image=im;l.new(x.outputs["Color"],p.inputs["Base Color"])
    if k in ("leather","flap","band","paper"):
        tx=d.new("ShaderNodeTexCoord");g=d.new("ShaderNodeTexNoise");bu=d.new("ShaderNodeBump")
        g.inputs["Scale"].default_value=4701. if k!="band" else 5453.
        g.inputs["Detail"].default_value=2.8;bu.inputs["Strength"].default_value=.177
        bu.inputs["Distance"].default_value=.000074 if k!="paper" else .000016
        l.new(tx.outputs["Object"],g.inputs["Vector"]);l.new(g.outputs["Fac"],bu.inputs["Height"])
        l.new(bu.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,mids=None):
    v,f=g[:2]
    coordinates=g[2] if len(g)>2 else stack((v[:,0]+240.)/142.,(v[:,1]+404.)/191.)
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for q in materials:a.materials.append(q)
    if mids is not None:a.polygons.foreach_set("material_index",mids)
    u=a.uv_layers.new(name="Cedar Gauge / directionally mapped original leather, textile and brass")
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


def glass_material():
    m=bpy.data.materials.new("Cedar Gauge / clear removable dial lens");m.use_nodes=True
    m.diffuse_color=(.418,.492,.463,.113)
    if hasattr(m,"surface_render_method"):m.surface_render_method="DITHERED"
    N=144;U,V=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    alpha=.103+.105*(.5+.5*np.cos(TAU*(U*.72-V*.94)))**3
    col=np.zeros((N,N,3))+np.array((.677,.729,.708))
    I=bpy.data.images.new("Cedar Gauge / original low-alpha shallow lens",N,N,alpha=True)
    I.colorspace_settings.name="sRGB";I.alpha_mode="STRAIGHT"
    I.pixels.foreach_set(np.concatenate((col,alpha[...,None]),axis=2).astype(np.float32).ravel());I.pack()
    d=m.node_tree.nodes;l=m.node_tree.links;p=d["Principled BSDF"];n=d.new("ShaderNodeTexImage");n.image=I
    l.new(n.outputs["Alpha"],p.inputs["Alpha"]);l.new(n.outputs["Color"],p.inputs["Base Color"])
    p.inputs["Roughness"].default_value=.108;p.inputs["IOR"].default_value=1.458
    p.inputs["Coat Weight"].default_value=.68;p.inputs["Coat Roughness"].default_value=.105
    return m

def actor(s,n,p):
    o=bpy.data.objects.new(n,None);s.collection.objects.link(o)
    o.empty_display_type="PLAIN_AXES";o.empty_display_size=.014;o.location=tuple(np.asarray(p)*M)
    o.rotation_mode="XYZ";return o
def pose(a,b,coil0,t):
    a.location=(0.,0.,-TRAVEL*t*M);b.rotation_mode="XYZ"
    b.rotation_euler=(0.,TRAVEL*t/RATIO,0.)
    k=coil0.data.shape_keys.key_blocks.get(KEY)
    assert k is not None
    k.value=t

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").exists():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False)
    s=empty();s["asset_id"]=ASSET
    s["pose"]="Mechanical visualization only. Hook group translates along Z; indicator rotates on the transverse Y axis."
    a=actor(s,"Suspended_lower_rod_real_vertical_slide",(0.,0.,0.))
    b=actor(s,"Dial_pin_and_spur_gear_real_Y_pivot",PIV)
    mats={k:woven(*q) for k,q in MATS.items()};mats["lens"]=glass_material()
    for n,k,g,h in design():
        o=obj(n,g,[mats[k]])
        if n.startswith("Drop_"):o.parent=a
        if n.startswith("Turn_"):
            o.parent=b;o.location=tuple(-PIV*M)
        if h is not None:
            o.shape_key_add(name="Basis",from_mix=False)
            key=o.shape_key_add(name=KEY,from_mix=False)
            key.slider_min=0.;key.slider_max=1.;key.value=0.
            key.points.foreach_set("co",np.ascontiguousarray(h[0]*M,dtype=np.float32).ravel())
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=False,export_morph=True,export_morph_normal=False,
                             export_yup=True,export_cameras=False,export_lights=False)
    print(ASSET,"BUILD COMPLETE",out,flush=True)

def section(A,h,k=1):return cut(A[1],float(h),k)
def turn(v,t):
    c=np.cos(t);s=np.sin(t);R=np.asarray(((c,0.,s),(0.,1.,0.),(-s,0.,c)))
    return (v-PIV)@R.T+PIV
def turn_geom(A,t):return turn(A[0],t),turn(A[1],t)
def slide_geom(A,t):
    delta=np.array((0.,0.,-t))
    return A[0]+delta,A[1]+delta
def two(a,lab):
    a=a[np.r_[True,np.diff(a)>.002]] if len(a) else a
    assert len(a)==2 and a[1]-a[0]>.035,(lab,a)
    return a
def actuators(Q,morph):
    g=Q["Rod_fixed_through_bore_and_rounded_funnel"]
    r=Q["Drop_lower_guided_rod"]
    coil0=Q["Internal_8_turn_stretch_coil"];c=coil0[0];zz=c[:,2]
    w=np.asarray((0.,0.,1.));motion=(morph-c)@w
    assert max(abs((morph-c)[:,:2]).ravel())<.006 and motion.min()<-10.28 and motion.max()>-.21
    assert np.max(abs(motion+TRAVEL*np.clip((122.75-zz)/31.44,0.,1.)))<.012
    low=zz<91.13;high=zz>122.03
    assert low.sum()>15 and high.sum()>23 and abs(motion[low].max()+TRAVEL)<.018 and abs(motion[high].min())<.258
    # Persistent guides are audited with every actual moving rod transform.
    A=[]
    for t in np.linspace(0.,TRAVEL,19):
        for z in np.linspace(58.22,74.88,20):
            A+=gaps(section(g,z,2),section(r,z+t,2),WIRE,43,.377,.81,"true coaxial spring-scale guide",(z,t))
    # Tangible needle/dial/lens spacing through the manual reading arc.
    dial=Q["Front_separate_spruce_dial_disk"];glass0=Q["Front_shallow_domed_clear_dial_lens"]
    n=Q["Turn_visible_eased_needle"];DIAL=[]
    for t in np.linspace(0.,TRAVEL/RATIO,25):
        cloud=np.vstack((n[0],n[1].mean(axis=1),(.25*n[1][:,0]+.25*n[1][:,1]+.5*n[1][:,2])))
        v=turn(cloud,t)
        top=v[(v[:,0]**2+(v[:,2]-DZ)**2)>21.91**2]
        assert len(top)>20,len(top)
        for x,y,z in top[::2]:
            l=two(line(section(glass0,z,2),x),"clear dial lens far wall")
            p=two(line(section(dial,z,2),x),"spruce disk near wall")
            q=y-l[-1];b=p[0]-y
            assert 0.66<q<2.1 and .42<b<1.75,(t,x,z,l,p,q,b)
            DIAL.append(min(q,b))
    p=Q["Dial_real_center_axle_pin"];B0=[]
    for y in np.linspace(-12.69,-11.75,9):
        B0+=gaps(section(dial,y),section(p,y),PIV[[0,2]],53,.22,.53,"dial pin actual hole",y)
    return A,DIAL,B0,(int(low.sum()),int(high.sum())),lerp_span(Q)

def lerp_span(Q):
    # A genuine opening for a full-width grip and two independently clear
    # ways to the hooked bag handle; no structural/load claim.
    ar=Q["Hand_continuous_structural_carry_arch"];case=Q["Split_main_oatmeal_enamel_housing"]
    shoe=Q["Hand_palm_spruce_seamless_sleeve"];W=[]
    for y in np.linspace(-3.43,3.58,13):
        A=section(ar,y);B=section(case,y);S0=section(shoe,y)
        for x in np.linspace(-23.41,23.58,31):
            lower=line(A,x);assert not np.any((lower>141.0)&(lower<153.0)),(x,y,lower)
            a=two(lower[lower>153.0],("structural hand aperture top",x,y))
            b=line(B,x);q=line(S0,x)
            assert len(b)>=2 and len(q)>=2
            h=min(q[0],a[0])-max(b)
            assert 24.7<h<44.0,(x,y,h)
            W.append(h)
    hook0=Q["Drop_continuous_hanging_luggage_hook"];K=section(hook0,3.141)
    C=[]
    for x in np.linspace(-6.08,-1.82,15):
        general=np.array((x,14.49));d=point_dist(K,general)-4.10
        assert .19<d<5.1,(x,d)
        C.append(d)
    seated=point_dist(K,(-3.93,12.682))-4.10
    assert .037<seated<.121,seated
    for s in ("L","R"):
        S0=section(Q[f"Low_{s}_true_guide_support_shoe"],3.141)
        assert not len(line(S0,-3.51)) and not len(line(S0,3.51)),s
    return (W,C,float(seated))
def mesh_engagement(Q):
    # Swept proof is based on true indexed authored teeth. Body cannot hit the
    # spur in any pose; both tips pass inside the opposite root envelope.
    a=Q["Turn_real_sixteen_lobe_pinion"];r=Q["Drop_real_tooth_rack"];body=Q["Drop_internal_rack_support_body"]
    c=PIV[[0,2]];G=section(a,2.251)
    rv=[]
    for q in np.arange(16)*TAU/16.:
        A=[radial(G,c,np.asarray((np.cos(q+d),np.sin(q+d)))) for d in (0.,TAU/32.)]
        assert A[0]-A[1]>.88 and 7.86<A[0]<7.94 and 6.87<A[1]<6.96,A
        rv.append(A)
    test=[];gaps0=[];sweeps=0
    assert segment_cross(G,section(slide_geom(r,PITCH*.5),2.251)),"half-pitch interference negative control"
    for t in np.linspace(0.,TRAVEL,29):
        A=section(turn_geom(a,t/RATIO),2.251);R=section(slide_geom(r,t),2.251);B=section(slide_geom(body,t),2.251)
        b=B[:,:,0].min();x=A[:,:,0].max();front=R[:,:,0].min()
        assert .18<b-x<1.11 and .28<x-front<.75,(t,x,b,front)
        # The locked centers and closed footprints remain independent; tooth
        # tips intentionally enter the mating root envelope as the rack moves.
        gaps0.append(float(b-x));test.append(float(x-front))
        for y in (-1.832,.437,2.251,3.181):
            z0=section(turn_geom(a,t/RATIO),y);q0=section(slide_geom(r,t),y)
            assert not segment_cross(z0,q0),("actual mating lobe and rack interference",t,y)
            sweeps+=1
    return rv,test,gaps0,sweeps
def semantic_pose(a,b,coil0,parts):
    hook0=next(o for o in parts if o.name.split(".")[0]=="Drop_continuous_hanging_luggage_hook")
    needle=next(o for o in parts if o.name.split(".")[0]=="Turn_visible_eased_needle")
    def n(o):
        return np.asarray([tuple(o.matrix_world@p.co) for p in list(o.data.vertices)[::max(1,len(o.data.vertices)//52)]])*1000.
    hn=n(hook0);nn=n(needle);w=[]
    for f in (.47,1.):
        pose(a,b,coil0,f);bpy.context.view_layer.update()
        w.extend(np.linalg.norm(n(hook0)-hn-(0.,0.,-TRAVEL*f),axis=1).tolist())
        w.extend(np.linalg.norm(n(needle)-turn(nn,TRAVEL*f/RATIO),axis=1).tolist())
        assert abs(float(coil0.data.shape_keys.key_blocks.get(KEY).value)-f)<.005
    pose(a,b,coil0,0.);bpy.context.view_layer.update()
    assert len(w)>170 and max(w)<.018 and np.linalg.norm(n(needle)-nn,axis=1).max()<.011,(len(w),max(w))
    return dict(actual_editable_object_probes=len(w),evaluated_error_mm=max(w))
def exported_glb_features(out,mode):
    if mode!="glb":return None
    import struct
    with (out/(STEM+".glb")).open("rb") as f:
        magic,v,_=struct.unpack("<4sII",f.read(12));n,t=struct.unpack("<I4s",f.read(8))
        assert magic==b"glTF" and v==2 and t==b"JSON"
        J=json.loads(f.read(n))
    I=[i for i,p in enumerate(J["materials"]) if "clear removable dial lens" in p.get("name","")]
    assert len(I)==1,I
    m=J["materials"][I[0]]
    assert m["alphaMode"] in ("BLEND","MASK") and "baseColorTexture" in m["pbrMetallicRoughness"]
    C=[p for h in J["meshes"] for p in h["primitives"] if p.get("material")==I[0] and "TEXCOORD_0" in p["attributes"]]
    Nc=[h for h in J["nodes"] if h.get("name","").startswith("Internal_8_turn_stretch_coil") and "mesh" in h]
    assert len(C)==len(Nc)==1,(len(C),len(Nc))
    G=J["meshes"][Nc[0]["mesh"]]
    targets=[o["POSITION"] for p in G["primitives"] for o in p.get("targets",[]) if "POSITION" in o]
    assert len(targets)==1 and J["accessors"][targets[0]]["count"]>8000
    return dict(lens_alpha=m["alphaMode"],uv_glb_lens_primitive=len(C),spring_editable_position_targets=len(targets))

def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    E={n:k for n,k,g,t in design()};parts=[o for o in s.objects if o.type=="MESH"]
    assert len(parts)==len(E)==35,(len(parts),len(E))
    a=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Suspended_lower_rod_real_vertical_slide")
    b=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Dial_pin_and_spur_gear_real_Y_pivot")
    coil0=next(o for o in parts if o.name.split(".")[0]=="Internal_8_turn_stretch_coil")
    assert np.linalg.norm(np.asarray(tuple(b.matrix_world.translation))*1000.-PIV)<.005
    k=coil0.data.shape_keys.key_blocks.get(KEY);assert abs(float(k.value))<.0005
    H=np.asarray([tuple(coil0.matrix_world@p.co) for p in k.points],dtype=np.float64)*1000.
    Q={};A={}
    for o in parts:
        n=o.name.split(".")[0];m=E[n]
        v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices],dtype=np.float64)*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        t=topology(v,f);r=normals(v,f);vv=vol(v,f)
        assert t==r==0 and vv>.057 and np.isfinite(v).all(),(n,t,r,vv)
        assert o.data.uv_layers and len(o.data.materials)==1,n
        if n.startswith("Turn_"):assert o.parent==b,(n,o.parent)
        if n.startswith("Drop_"):assert o.parent==a,(n,o.parent)
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles()
            P=v[np.asarray([tuple(t.vertices) for t in o.data.loop_triangles])]
        else:P=triangles(v,f)
        Q[n]=(v,P)
        A[n]=dict(material=m,vertices=len(v),faces=len(f),dims_mm=np.ptp(v,axis=0).tolist(),volume_mm3=vv,
                  non_two_incident_edges=t,reversed=r)
    assert set(Q)==set(E)
    rod,dial,bore,coil_num,ha=actuators(Q,H);rv,p,c,sweeps=mesh_engagement(Q);spin=semantic_pose(a,b,coil0,parts)
    raw=json.dumps(dict(asset=ASSET,format=mode,objects=A,mechanical_luggage_hand_scale=dict(
       dimensions_mm=np.ptp(np.concatenate([q[0] for q in Q.values()]),axis=0).tolist(),
       lower_real_hook_free_digital_travel_mm=TRAVEL,actual_upper_finger_opening_cross_sections=len(ha[0]),
       min_grip_opening_mm=min(ha[0]),true_lower_suitcase_handle_fit_sites=len(ha[1]),
       model_hanging_handle_clearance_min_mm=min(ha[1]),actual_photo_seated_hook_clearance_mm=ha[2],actual_rod_through_channel_witnesses=len(rod),
       actual_rod_radial_fit_mm=[min(rod),max(rod)],analog_needle_edit_sweep_degrees=math.degrees(TRAVEL/RATIO),
       actual_deck_and_clear_window_sweep_probes=len(dial),minimum_dial_visual_clearance_mm=min(dial),
       real_needle_through_dial_pin_witnesses=len(bore),real_shape_key_bottom_top_vertices=coil_num,
       actual_16_lobe_pinion_measurements=len(rv),collar_lobe_rack_pitch_states_checked=len(p),real_tooth_noninterference_crossing_checks=sweeps,
       rack_wall_to_spur_tip_clearances_mm=[min(c),max(c)],native_object_transforms=spin,exported_texture_and_motion=exported_glb_features(out,mode),
       scope="Digital object and contextual props only. No calibration, load or verified weighing performance."),
       blender=bpy.app.version_string),indent=2,allow_nan=False)
    fp=out/f"audit-{mode}.json"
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


def framing(s,actors,use):
    A=woven("Photo only / tobacco bark hook rest",(.104,.071,.053),.779,.120,"welt")
    B=woven("Photo only / eucalyptus case shoulder",(.081,.128,.108),.700,.122,"flap")
    C=woven("Photo only / muted dark case surround",(.043,.071,.051),.785,.115,"welt")
    def put(name,g,m):actors.append(obj("Photo only / "+name,g,[m]))
    if use:
        z=12.682-TRAVEL;x=-3.93
        vals=((x,-31.86,-19.84,5.24,5.44),(x,-26.62,-8.30,4.77,5.04),
          (x,-18.85,z-1.62,4.39,4.23),(x,0.,z,4.10,4.10),(x,19.62,z-1.38,4.37,4.16),
          (x,27.89,-8.53,4.63,4.87),(x,32.12,-18.16,5.39,5.33))
        put("suitcase handle actually seated inside the J hook",tube(vals,main=(1.,0.,0.),path_n=95,n=50),C)
        P=((-54.,88.20,46.04),(-52.1,94.7,49.61),(-41.04,99.75,52.12),
          (-29.75,99.66,51.92),(-23.21,95.73,48.18),(-19.17,90.19,44.60),(-17.45,87.18,40.63))
        put("partial blank suitcase shoulder",disc(P,(-4.11,0.,0.),137,axis=2,e=.272),B)
        put("context suitcase seam",disc(((-45.66,98.75,51.19),(-44.95,100.26,52.23),
             (-42.61,100.23,52.17),(-41.81,98.71,51.14)),(-4.11,0.,0.),137,axis=2,e=.272),C)
        for y in (-30.14,30.11):
            put("elastic luggage handle shoe",slab(-4.1,y,20.31,15.04,4.94,-20.49,-16.89,.51),C)
    else:
        P=[(-12.79,3.25),(-12.42,4.38),(-11.8,4.98),(17.6,4.9),(25.94,4.81)]
        put("small studio oak peg touching the top handle",
          disc(P,(.83,0.,166.53),76,axis=1),A)
        S0=[(.0,8.8),(7.7,11.5),(92.6,11.5),(129.7,11.2),(165.3,10.24),(174.3,8.8)]
        put("out of focus support behind handle",disc(S0,(0.,35.46,-.48),81,axis=2),A)
    return actors

def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];actors=[]
    a=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Suspended_lower_rod_real_vertical_slide")
    b=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Dial_pin_and_spur_gear_real_Y_pivot")
    coil0=next(o for o in parts if o.name.split(".")[0]=="Internal_8_turn_stretch_coil")
    if view in ("use","works","mechanism"):
        pose(a,b,coil0,1. if view=="use" else .76)
    if view in ("hero","use"):framing(s,actors,view=="use")
    if view in ("works","mechanism"):
        for o in parts:
            if o.name.startswith("Front_") or o.name.startswith("Turn_visible"):
                o.hide_render=True
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=3.,location=(0.,0.,-.05460 if view=="use" else -.01713))
    m=bpy.data.materials.new("Photo only / dark chestnut loom studio");m.use_nodes=True
    n=m.node_tree.nodes;l=m.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.033,.022,.026,1.);p.inputs["Roughness"].default_value=.886
    aa=n.new("ShaderNodeTexNoise");bb=n.new("ShaderNodeBump");cc=n.new("ShaderNodeTexCoord")
    aa.inputs["Scale"].default_value=729.;bb.inputs["Strength"].default_value=.147;bb.inputs["Distance"].default_value=.000111
    l.new(cc.outputs["Object"],aa.inputs["Vector"]);l.new(aa.outputs["Fac"],bb.inputs["Height"])
    l.new(bb.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(m)
    for name,where,e,w,h,col in (
       ("Wide oatmeal grained key",(-.223,-.238,.302),26.8,.162,.201,(1.,.910,.817)),
       ("Narrow amber behind dial rim",(.208,.128,.319),32.5,.085,.227,(1.,.868,.730)),
       ("Quiet closed window shade",(.164,-.213,.242),7.1,.130,.161,(.861,.927,1.)),
       ("Faint leather dark top bounce",(-.128,.115,.229),5.0,.134,.167,(1.,.874,.78))):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=where;aim(o,(0.,0.,.105))
    w=bpy.data.worlds.new("Photo only / warm plum shadow");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.374,.308,.28,1.)
    p.inputs["Strength"].default_value=.116
    d=bpy.data.cameras.new("Cedar Gauge / analogue instrument views");d.type="ORTHO";d.clip_start=.001;d.clip_end=7.0
    o=bpy.data.objects.new("Cedar Gauge / chamber and suspension camera",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(.117,-.289,.229);aim(o,(0.,-.006,.096));framed(o,parts,aspect)
    elif view=="use":
        o.location=(.137,-.289,.207);aim(o,(0.,-.002,.065));framed(o,parts+actors,aspect)
    elif view=="back":
        o.location=(-.135,.271,.185);aim(o,(0.,.003,.088));framed(o,parts,aspect)
    elif view=="dial":
        o.location=(.038,-.201,.141);aim(o,(0.,-.013,.102));d.ortho_scale=.099
    elif view=="works":
        o.location=(.061,-.247,.141);aim(o,(-.004,.006,.097));d.ortho_scale=.110
    elif view=="mechanism":
        o.location=(-.067,-.176,.133);aim(o,(-.009,.002,.104));d.ortho_scale=.082
    else:
        o.location=(.121,-.180,.234);aim(o,(0.,0.,.159));d.ortho_scale=.125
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
    print(ASSET,"RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","dial","use","works","mechanism","grip","back"),nargs="?")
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
