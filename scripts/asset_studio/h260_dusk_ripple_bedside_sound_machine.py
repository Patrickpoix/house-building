"""H260 Dusk Ripple: original self-contained bedside sound-texture machine.
Authentic function references (not copies, no acoustic claims/simulation):
https://www.soundofsleep.com/lectrofan/
https://yogasleep.com/products/dohm
No clock, streaming, lamp, cable or audio file. A separate capped rotary dial,
timer and sound/power controls, actual perforated metal deck, shadowed internal
diaphragm and recessed DC port make the intended product legible.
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

ASSET="H260";STEM="h260_dusk_ripple_bedside_sound_machine";M=.001;TAU=math.tau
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


MATS={
 "stone":("Dusk Ripple / warm oat warm-mineral eggshell moulding",(.376,.262,.174),.694,.0,"stone"),
 "olive":("Dusk Ripple / mature bronze olive acoustic cover",(.179,.124,.077),.423,.0,"bronze"),
 "brass":("Dusk Ripple / warm muted ginger machined trim",(.366,.203,.115),.397,.0,"brass"),
 "coal":("Dusk Ripple / mild graphite basin and lower plinth",(.075,.053,.047),.563,.0,"base"),
 "black":("Dusk Ripple / matte cocoa diaphragm and internal front seal",(.045,.034,.029),.741,.0,"rubber"),
 "ivory":("Dusk Ripple / comfortable shell clay upper volume crown",(.423,.296,.192),.531,.0,"alder"),
 "ink":("Dusk Ripple / molded textured silicone control key",(.097,.072,.056),.639,.0,"tpe"),
 "glyph":("Dusk Ripple / lightly warm permanent mineral inlay",(.593,.462,.302),.548,.0,"metal"),
 "light":("Dusk Ripple / dim warm status light lens",(.512,.184,.047),.405,.0,"indicator"),
}
RAD=(15.84,22.33,29.61,37.02,44.83,53.51)
NSECT=28
FRONT_X=(-15.92,0.,15.92);CENTER_Z=14.57
def ap(a,z,r0):
    q=np.cos(a+.38);weight=S((r0-55.)/10.)
    r=r0+weight*(-.029*r0*np.sin(a)**2+.56*np.cos(3.*a-.23))
    r+=weight*(-1.36*np.sin(a)**4+.43*np.cos(4.*a+.27))
    return stack(r*np.cos(a),r*np.sin(a)+weight*.31*q,z+0.*a)
def ring(P,N=116,loop=False,form=False,center=(0.,0.,0.),stretch=(1.,1.),angles=None):
    loop_ang=angles is None;A=np.arange(N)*TAU/N if loop_ang else np.linspace(*angles,N)
    V=[];F=[]
    for z,r in P:
        V.extend(ap(A,z,r) if form else stack(r*np.cos(A)*stretch[0],r*np.sin(A)*stretch[1],z+0.*A))
    m=len(P)
    for i in range(m if loop else m-1):
        j=(i+1)%m
        F += rows(i*N,j*N,N) if loop_ang else [(i*N+k,j*N+k,j*N+k+1,i*N+k+1) for k in range(N-1)]
    if not loop:
        assert loop_ang
        F.extend((tuple(range(N)),tuple(range(len(V)-1,len(V)-N-1,-1))))
    if not loop_ang:F.extend((tuple(i*N for i in reversed(range(m))),tuple(i*N+N-1 for i in range(m))))
    v,f=data(np.asarray(V)+np.asarray(center),F)
    return v,f,stack(np.tile(A/TAU,len(P)),(v[:,2]+.26*np.hypot(v[:,0],v[:,1]))/68.2)
def trapezoid(P,N=124,loop=False,z0=0.,num=96):
    # Smooth, three-to-one round-rectangle superellipse in a plane.
    a=np.arange(N)*TAU/N;dx=np.sign(np.cos(a))*abs(np.cos(a))**.92;dy=np.sign(np.sin(a))*abs(np.sin(a))**.92
    V=[];F=[]
    for ax,x,y in P:V.extend(stack(dx*x,dy*y,ax+0.*a))
    for i in range(len(P) if loop else len(P)-1):F+=rows(i*N,((i+1)%len(P))*N,N)
    if not loop:F.extend((tuple(range(N)),tuple(range(len(V)-1,len(V)-N-1,-1))))
    v,f=data(V,F)
    return v,f,stack(np.tile(a/TAU,len(P)),v[:,2]/24.)
def front(g,x=0.,z=CENTER_Z):
    v,f,uv=g;V=stack(v[:,0]+x,-v[:,2],v[:,1]+z);V,f=data(V,f);return V,f,uv
def rear(g,x=0.,z=15.42):
    v,f,uv=g;V=stack(v[:,0]+x,v[:,2],v[:,1]+z);V,f=data(V,f);return V,f,uv
def housing():
    # Lower shadow break, upper seam, recessed circular deck shoulder, and a
    # free central cavity under the stone-like one-piece mineral crust.
    P=((19.18,53.2),(19.02,58.87),(19.56,63.41),(20.00,67.17),(20.62,69.03),
       (22.17,70.71),(25.77,71.67),(30.1,72.11),(35.24,71.92),(41.67,70.92),
       (46.12,69.58),(49.65,67.87),(52.6,65.19),(54.71,62.37),(56.37,59.93),
       (57.22,58.16),(57.64,56.17),(57.64,55.29),(57.31,54.72),(56.20,54.52),
       (54.81,54.38),(53.48,54.19),(53.29,53.86),(53.27,52.59),(52.80,52.10),
       (50.54,56.32),(47.33,61.12),(44.74,63.57),(41.61,64.93),(37.12,66.22),
       (32.41,66.07),(27.87,64.64),(23.37,61.35),(21.54,58.43),(21.3,53.4))
    return ring(P,184,True,form=True)
def plinth():
    return ring(((1.81,7.42),(1.92,38.31),(2.24,50.15),(2.59,56.21),(3.15,60.19),(4.24,63.75),
       (5.53,65.79),(6.92,66.78),(8.28,66.92),(9.94,65.49),(10.55,64.13),
       (11.31,56.40),(11.93,34.21),(11.9,7.42)),148,form=True)
def sole():
    return ring(((0.,49.18),(0.,54.32),(.061,56.17),(.21,57.75),(.63,58.46),
      (1.22,58.68),(1.76,58.18),(2.23,56.97),(2.42,55.44),(2.44,50.16),
      (2.36,49.08),(1.61,48.62),(.72,48.64),(.17,48.81)),154,True,form=True)
def hem():
    P=((9.77,53.2),(9.78,58.97),(10.08,63.48),(10.26,64.19),(10.94,65.13),
       (11.75,65.41),(13.1,65.53),(15.64,65.20),(18.42,63.19),(19.90,61.35),
       (20.64,57.15),(20.71,53.56),(20.02,53.01))
    G=[ring(P,108,True,form=True,angles=np.radians(x)) for x in ((-61.,77.),(103.,241.))]
    v,f=concat([q[:2] for q in G]);return v,f,np.vstack([q[2] for q in G])
def core():
    return ring(((9.88,18.),(9.88,42.12),(10.42,46.34),(11.13,48.16),(15.43,46.72),(18.51,45.87),
      (28.98,44.52),(31.2,42.81),(32.1,40.13),(32.82,38.63),(32.89,18.)),128)
def zgrill(r):
    return 56.21-.76*((r-34.)/23.)**2-.23*S((r-49.)/7.)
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
def screen():
    # Each wedge's outer edge shares vertices. No alpha grid; forged openings
    # are true chamfered bores in the single connected metal deck.
    add,strip,close,mesh=plate_builder();K=10
    t=np.arange(K)/K;at=1.0/NSECT
    for j,(rl,rh) in enumerate(zip(RAD,RAD[1:])):
        for i in range(NSECT):
            al=(i+.25)*TAU/NSECT;ah=al+TAU*at;am=(al+ah)*.5
            a=np.r_[al+0.*t,al+(ah-al)*t,ah+0.*t,ah-(ah-al)*t]
            r=np.r_[rl+(rh-rl)*t,rh+0.*t,rh-(rh-rl)*t,rl+0.*t]
            pt=stack(r*np.cos(a),r*np.sin(a));B=stack(pt[:,0],pt[:,1],zgrill(r));C=B.copy();C[:,2]-=2.11
            c=(rl+rh)*.5*np.array((np.cos(am),np.sin(am)));d=unit(pt-c);u=(1.22,1.39,1.53,1.67,1.80)[j]
            def hole(R,dz):
                H=c+R*d;return add(stack(H[:,0],H[:,1],zgrill(np.linalg.norm(c))+dz+0.*d[:,0]))
            Q0=add(B);Q1=add(C);A0=hole(u+.43,-.061);A1=hole(u+.13,-.30);A2=hole(u,-.65)
            A3=hole(u,-1.88);A4=hole(u+.18,-2.108)
            for p,q in zip((Q0,A0,A1,A2,A3,A4),(A0,A1,A2,A3,A4,Q1)):strip(p,q)
            if j==0: close([Q0[k%(4*K)] for k in range(3*K,4*K+1)],[Q1[k%(4*K)] for k in range(3*K,4*K+1)])
            if j==len(RAD)-2:close(Q0[K:2*K+1],Q1[K:2*K+1])
    v,f=mesh();return v,f,stack((v[:,0]+55.)/110.,(v[:,1]+55.)/110.)
def driver():
    return ring(((32.2,12.),(32.27,18.68),(32.64,25.29),(33.86,33.21),(35.67,40.89),
         (37.34,46.32),(40.9,49.53),(42.54,50.43),(43.21,51.21),(43.07,53.2),
         (41.98,54.54),(39.68,54.92),(36.67,54.73),(34.19,52.39),(30.91,44.3),
         (29.6,31.21),(28.85,15.65),(29.68,13.19),(30.62,12.)),132,True)
def bushing():
    return ring(((33.56,4.966),(36.27,4.98),(39.52,5.045),(44.46,5.005),(52.3,5.015),
      (56.41,5.07),(57.08,5.41),(57.52,6.02),(57.56,12.94),(57.44,14.61),
      (57.10,15.21),(56.37,15.35),(52.67,15.34),(44.38,14.08),(40.12,12.93),
      (36.48,11.72),(34.91,9.07),(33.56,6.75)),128,True)
def rocker():
    return ring(((35.12,3.22),(35.16,3.99),(35.5,4.58),(36.31,4.75),(42.3,4.76),
       (51.27,4.746),(55.14,4.76),(58.21,4.78),(59.15,4.99),(59.29,6.26)),96)
def crown():
    a=np.arange(184)*TAU/184;P=((59.19,5.99,0.),(59.29,9.85,0.),(59.55,12.27,.13),
        (60.07,13.65,.31),(61.11,14.54,.5),(62.42,14.80,1.),(63.7,14.87,1.),
        (65.21,14.76,.87),(66.27,14.24,.61),(67.19,13.5,.22),(67.62,12.72,.055),
        (67.91,11.5,0.),(68.03,9.62,0.),(68.10,6.19,0.),(68.08,3.1,0.),(68.07,.5,0.))
    A=[];F=[]
    for z,r,w in P:
        v=r-.44*w*(.5+.5*np.cos(30.*a))**1.623
        A.extend(stack(v*np.cos(a),v*np.sin(a),z+0.*a))
    for i in range(len(P)-1):F+=rows(i*len(a),(i+1)*len(a),len(a))
    F.extend((tuple(range(len(a))),tuple(range(len(A)-1,len(A)-1-len(a),-1))))
    v,f=data(A,F);return v,f,stack(np.tile(a/TAU,len(P)),v[:,2]/24.)
def sat_dot():
    return ring(((67.89,.33),(67.89,.81),(67.96,1.07),(68.17,1.18),(68.32,1.07),
        (68.45,.86),(68.48,.43)),54,center=(6.51,-8.44,0.))

def deck_gasket():
    return ring(((53.18,52.51),(53.16,52.65),(53.16,52.96),(53.19,53.16),
      (53.28,53.23),(53.43,53.12),(53.53,52.98),(53.54,52.71),
      (53.42,52.55)),172,True)
def bearing_bridge():
    # Under-cover central boss sits on the rigid basin and shoulders the
    # bearing's bottom cup. The roller or spindle never touches this boss.
    return ring(((31.89,5.15),(32.7,5.11),(33.74,5.12),(34.51,5.35),
      (34.91,6.06),(34.93,6.82),(34.82,7.42),(34.36,7.86),(33.58,8.36),
      (33.11,8.99),(32.67,10.38),(32.28,10.43),(31.94,9.93)),116,True)

def fz(x):return 70.09-.0023*x*x
def keypad():
    add,strip,close,mesh=plate_builder();K=15;t=np.arange(K)/K
    L=(-24.71,-7.96,7.96,24.71)
    for j,(u,v) in enumerate(zip(L,L[1:])):
        x=np.r_[u+(v-u)*t,v+0.*t,v-(v-u)*t,u+0.*t]
        z=np.r_[-5.5+0.*t,-5.5+12.02*t,6.52+0.*t,6.52-12.02*t]
        if j==0 or j==2:z=(z*np.where(abs(x)>22.65,1.-.109*S((abs(x)-22.65)/2.05),1.))
        pt=stack(x,z);c=FRONT_X[j];q=np.arctan2(z/3.63,(x-c)/6.04);d=stack(np.cos(q),np.sin(q))
        a=add(stack(x,z,fz(x)));d1=add(stack(x,z,fz(x)-3.45))
        def H(rx,rz,dz):
            X=c+d[:,0]*rx;return add(stack(X,d[:,1]*rz,fz(X)+dz))
        b=H(6.54,4.03,-.022);bb=H(6.27,3.80,-.32);c1=H(6.09,3.62,-.74)
        c2=H(6.09,3.62,-2.93);c3=H(6.22,3.81,-3.46)
        for i,k in zip((a,b,bb,c1,c2,c3),(b,bb,c1,c2,c3,d1)):strip(i,k)
        close(a[0:K+1],d1[0:K+1]);close(a[2*K:3*K+1],d1[2*K:3*K+1])
        if j==0:close([a[k%(4*K)] for k in range(3*K,4*K+1)],[d1[k%(4*K)] for k in range(3*K,4*K+1)])
        if j==2:close(a[K:2*K+1],d1[K:2*K+1])
    v,f=mesh();return front((v,f,stack((v[:,0]+25.)/50.,(v[:,1]+6.0)/12.)))
def key(cx):
    D=fz(cx)
    P=((D-3.67,4.94,2.88),(D-3.4,5.36,3.03),(D-1.8,5.55,3.21),
       (D-.45,5.59,3.26),(D+.29,5.52,3.19),(D+.822,5.39,3.091),(D+1.28,5.07,2.91),
       (D+1.53,4.51,2.57),(D+1.63,3.65,2.07),(D+1.69,2.51,1.42),(D+1.71,.94,.53))
    return front(trapezoid(P),cx)
def arcstroke(P,r,ax,lenZ=.26):
    # Glyphs are permanent raised inlay, closed and lightly eased.
    P=np.asarray(P);B=unit(np.gradient(P,axis=0));D=stack(-B[:,1],B[:,0])
    a=np.arange(36)*TAU/36;v=[];f=[]
    for k,p in enumerate(P):
        g=p[None,:]+D[k][None,:]*(r*np.cos(a))[:,None]
        v.extend(stack(g[:,0],g[:,1],ax+lenZ*np.sin(a)))
    for j in range(len(P)-1):f+=rows(j*len(a),(j+1)*len(a),len(a))
    f.extend((tuple(range(len(a))),tuple(range(len(v)-1,len(v)-1-len(a),-1))))
    return data(v,f)
def kmark(i):
    x=FRONT_X[i];D=fz(x)+1.718;S=[]
    if i==0:
        a=np.linspace(np.radians(-53.),np.radians(233.),72)
        S.append(arcstroke(stack(1.27*np.sin(a),-1.13*np.cos(a)),.22,D))
        S.append(arcstroke(stack(np.zeros(22),np.linspace(.32,1.41,22)),.22,D))
    elif i==1:
        a=np.linspace(-2.04,2.04,75)
        S.append(arcstroke(stack(a,.63*np.sin(a*2.14)),.22,D))
    else:
        a=np.linspace(0.,TAU-0.18,76)
        S.append(arcstroke(stack(1.38*np.cos(a),1.34*np.sin(a)),.21,D))
        S.append(arcstroke(np.array(((0.,.63),(0.,-.03),(.51,-.29))),.19,D))
    v,f=concat(S);return front((v,f,stack((v[:,0]+3.)/6.,(v[:,1]+2.)/4.)),x)
def light_pattern(rot=0.):
    G=[]
    for a,z in zip((-103.3,-90.,-76.7),(57.23,57.27,57.23)):
        x=58.37*math.cos(math.radians(a));y=58.37*math.sin(math.radians(a))
        q=ring(((z-.37,.52),(z-.37,1.04),(z-.24,1.22),(z+.035,1.23),
            (z+.214,1.03),(z+.286,.49)),56,center=(x,y,0.))
        G.append(q)
    v,f=concat([i[:2] for i in G]);return v,f,np.vstack([i[2] for i in G])
def jack_mount():
    return rear(trapezoid(((57.52,6.25,4.62),(59.21,7.71,5.23),(61.53,8.55,5.66),
     (64.93,8.65,5.89),(66.11,8.49,5.76),(67.25,7.94,5.48),(67.73,7.01,4.99),
     (67.71,5.91,4.48),(67.29,5.67,4.12),(66.11,5.56,4.05),(62.2,5.53,4.02),
     (58.12,5.46,3.96),(57.48,5.17,3.83)),108,True))
def jack():
    return rear(ring(((58.0,2.1),(58.0,2.69),(58.26,2.86),(59.03,2.91),(63.79,2.96),
      (65.63,2.98),(66.52,3.27),(66.68,3.62),(66.66,3.77),(66.29,3.83),
      (62.11,3.83),(59.22,3.84),(58.35,3.57),(58.0,3.27)),96,True))
def pin():
    return rear(ring(((54.89,1.58),(54.93,2.48),(55.71,2.71),(57.33,2.79),(58.12,2.61),
      (58.24,1.22),(58.47,.966),(59.6,.883),(64.43,.875),(64.82,.802),(65.01,.642)),86))
def design():
    yield "Main_mineral_shell_true_internal_cavity","stone",housing(),None
    yield "Low_moulded_base_disc","coal",plinth(),None
    yield "Continuous_rubber_foot_annulus","black",sole(),None
    yield "Twin_interrupted_shadow_bands","coal",hem(),None
    yield "Inner_driver_seat_below_mesh","black",core(),None
    yield "Moulded_driver_surround_and_recessed_cone","black",driver(),None
    yield "Bored_bronze_center_bearing","brass",bushing(),None
    yield "Compression_seal_beneath_sound_deck","black",deck_gasket(),None
    yield "Integral_low_basin_bearing_bridge","coal",bearing_bridge(),None
    yield "Machined_140_bore_sound_deck","olive",screen(),None
    yield "Rotary_fixed_setting_vertical_spindle","brass",rocker(),None
    yield "Rotary_warm_stone_eased_fluted_crown","ivory",crown(),None
    yield "Rotary_singledot_orientation_inlay","glyph",sat_dot(),None
    yield "Front_nested_key_bezel_with_three_true_openings","brass",keypad(),None
    for i,x in enumerate(FRONT_X):
        yield f"Button_key{i+1}_{['Power','Noise_texture','Timer'][i]}","ink",key(x),None
        yield f"Button_icon{i+1}_{['Power','Noise_texture','Timer'][i]}","glyph",kmark(i),None
    yield "Three_amber_indicator_lenses","light",light_pattern(),None
    yield "Rear_recessed_dc_jack_seating_cassette","coal",jack_mount(),None
    yield "Rear_recessed_dc_jack_true_bore","brass",jack(),None
    yield "Rear_dc_center_tip_and_insulating_back","black",pin(),None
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
    u=a.uv_layers.new(name="Dusk Ripple / sculpted stone case and turned metal UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Standalone bedside noise-pattern appliance; scene geometry only. No sound playback or efficacy claims."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        o=obj(name,g,[mats[k]],ids)
        if name.startswith(('Rotary_', 'Button_key', 'Button_icon')):o['presentation_control_part']=True
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H260 BUILD COMPLETE",out,flush=True)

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


def proof(Q):
    scv,SCT=Q["Machined_140_bore_sound_deck"]
    shv,SHT=Q["Main_mineral_shell_true_internal_cavity"]
    drv,DRT=Q["Moulded_driver_surround_and_recessed_cone"]
    bv,BT=Q["Bored_bronze_center_bearing"];rv,RT=Q["Rotary_fixed_setting_vertical_spindle"]
    hood=Columns(SHT,4.);plate=Columns(SCT,3.);cone=Columns(DRT,4.);boretest=[]
    cols=0;punched=0;rings=[]
    for j,(lo,hi) in enumerate(zip(RAD,RAD[1:])):
        r=.5*(hi+lo);ar=(np.arange(NSECT)+.75)*TAU/NSECT
        c=stack(r*np.cos(ar),r*np.sin(ar));ref=zgrill(r)
        expected=[1.22,1.39,1.53,1.67,1.80][j]
        mm=[]
        for z in np.linspace(ref-1.69,ref-.82,4):
            A=cut(SCT,z,2)
            for C in c:
                ov=A[np.linalg.norm(A.mean(axis=1)-C,axis=1)<2.5]
                assert len(ov)>=46,(j,z,C,len(ov))
                for a in (np.arange(30)+.229)*TAU/30.:
                    q=radial(ov,C,np.array((math.cos(a),math.sin(a))))
                    assert q is not None and expected-.044<q<expected+.044,(j,C,q,z)
                    mm.append(q)
        for i,C in enumerate(c):
            for a,g in [(0.,0.)]+[(q*TAU/11.,expected*.72) for q in range(11)]:
                D=C+g*np.array((math.cos(a),math.sin(a)))
                assert len(plate.hits(D,49.,59.))==0,(j,i,D,"occluded bore")
                assert len(hood.hits(D,49.25,60.))==0,(j,i,D,"interfering shell")
                reflections=cone.hits(D,29.01,46.)
                assert len(reflections)>0 and reflections[-1]<48.,(j,i,D,"driver missing behind verified bore")
                cols+=1
            # Probe the bridge between neighboring apertures. The plate really
            # remains solid, rather than being an array of disconnected tubes.
            D=.5*(C+c[(i+1)%NSECT]);R=unit(D);T=np.array((-R[1],R[0]))
            # The exact midpoint lies on the neighboring cells' *shared* triangulation
            # edge, which may move a few microns in a native round trip. Verify real
            # intact solid thickness on both sides instead of a single edge tie.
            for d,dr in ((-.061,.024),(.066,-.027)):
                w=D+T*d+R*dr;h=plate.hits(w,49.25,59.)
                assert len(h)>=2 and 2.06<h[-1]-h[0]<2.17,(j,i,w,h)
            punched+=1
        rings.append(dict(number_of_true_openings=len(c),minimum_bore_diameter_mm=2.*min(mm),largest_bore_inside_diameter_mm=2.*max(mm),profile_samples=len(mm)))
    sfit=[];tfit=[]
    for z in np.linspace(54.15,55.28,7):
        A=cut(SHT,z,2);B=cut(SCT,z,2)
        sfit+=gaps(A,B,np.zeros(2),108,.55,1.11,"screen outside edge fits mineral seat",z,outer=True)
    ss=np.stack((52.91*np.cos(np.arange(64)*TAU/64.),52.91*np.sin(np.arange(64)*TAU/64.)),axis=-1)
    for C in ss:
        A=hood.hits(C,49.5,54.26);B=plate.hits(C,51.,59.)
        assert len(A)>=1 and len(B)>=2 and .04<B[0]-A[-1]<.50,(C,A,B)
        tfit.append(B[0]-A[-1])
    # Independent actual triangles of the compressed seat seal connect the
    # thin acoustic deck rim to the stone shell below, not merely the view.
    gasket=Columns(Q["Compression_seal_beneath_sound_deck"][1],2.)
    seal_clearances=[]
    for C in ss:
        A=hood.hits(C,49.5,54.26);B=plate.hits(C,51.,59.);G=gasket.hits(C,52.95,53.75)
        assert len(G)==2 and G[0]<A[-1]<B[0]<G[-1],(C,A,B,G)
        seal_clearances.append(G[-1]-G[0])
    D=Columns(Q["Inner_driver_seat_below_mesh"][1],2.)
    E=Columns(Q["Integral_low_basin_bearing_bridge"][1],2.)
    I=Columns(BT,2.0);boss=[]
    for a in (np.arange(48)+.199)*TAU/48:
        C=6.86*np.array((math.cos(a),math.sin(a)))
        P=D.hits(C,29.,35.7);q=E.hits(C,30.,36.7);j=I.hits(C,31.,35.)
        assert len(P)>=1 and len(q)==2 and len(j)>0 and q[0]<P[-1]<j[0]<q[-1],(a,P,q,j)
        boss.append(q[-1]-j[0])
    for z in np.linspace(54.01,55.27,6):
        A=cut(SCT,z,2);B=cut(BT,z,2)
        tfit+=gaps(A,B,np.zeros(2),84,.37,1.21,"grille central opening around bearing",z,outer=True)
    cb=[];dial_rot=11
    def rotate(T,a):
        m=math.cos(a);n=math.sin(a);R=np.array(((m,-n,0.),(n,m,0.),(0.,0.,1.)))
        return T@R.T
    heights=(37.07,39.74,41.52,45.92,49.16,53.66,56.1,56.68)
    for z in heights:
        C=cut(BT,z,2);D=cut(RT,z,2)
        for deg in np.linspace(-120.,120.,dial_rot):
            a=math.radians(deg);m=math.cos(a);n=math.sin(a);P=D@np.array(((m,-n),(n,m))).T
            cb+=gaps(C,P,np.zeros(2),56,.179,.56,"rotating volume spindle bearing",(deg,z))
    P=Columns(Q["Rotary_warm_stone_eased_fluted_crown"][1],2.)
    assert min(P.hits((9.37,1.67),58.,69.))>58.91
    assert P.hits((9.37,1.67),58.,69.).max()-max(plate.hits((17.81,1.67),51.,58.))>11.1
    # Toggle membrane keys 0..0.88mm. Check in sections of the authentic
    # edited annular face. Translation is visual travel, not switching logic.
    BT0=Q["Front_nested_key_bezel_with_three_true_openings"][1].copy()
    BT0=BT0[:,:,[0,2,1]]*np.array((1.,1.,-1.))
    fit=[];press=[]
    for i,K in enumerate(("Power","Noise_texture","Timer")):
        vv,T=Q[f"Button_key{i+1}_{K}"];cx=FRONT_X[i];D=fz(cx)
        T=T[:,:,[0,2,1]]*np.array((1.,1.,-1.))
        zz=np.linspace(D-2.148,D-.727,8)
        N0=0;g=[]
        for d in zz:
            B=cut(BT0,d,2)
            for step in np.linspace(0.,.88,8):
                A=cut(T,d+step,2)
                g+=gaps(B,A,np.array((cx,CENTER_Z)),74,.19,1.33,"membrane keys/true bezel",(K,d,step))
                assert not segment_cross(A,B),(K,d,step,"key silhouette crossed")
                N0+=1
        fit.extend(g);press.append(dict(control=K,radial_clearance_mm=[min(g),max(g)],sampled_actual_sections=N0,fit_probe_count=len(g)))
    PA=Q["Rear_recessed_dc_jack_seating_cassette"][1][:,:,[0,2,1]]
    PB=Q["Rear_recessed_dc_jack_true_bore"][1][:,:,[0,2,1]]
    PC=Q["Rear_dc_center_tip_and_insulating_back"][1][:,:,[0,2,1]]
    MG=[];PG=[];C0=np.array((0.,15.42))
    for y in np.linspace(59.18,66.51,17):
        A=cut(PA,y,2);B=cut(PB,y,2);C=cut(PC,y,2)
        MG+=gaps(A,B,C0,88,.047,3.01,"jack barrel around case inset",(y),outer=True)
        if y<64.65:PG+=gaps(B,C,C0,88,1.80,2.35,"inside jack real bore around center contact",y)
    rack=Q["Continuous_rubber_foot_annulus"][0];ta=rack[rack[:,2]<.016]
    assert len(ta)>=154 and abs(rack[:,2].min())<.002
    k=np.linalg.norm(ta[:,:2],axis=1)
    assert 49.1<=k.min()<=51. and k.max()>54.18
    P=np.vstack([v for v,T in Q.values()]);size=np.ptp(P,axis=0)
    assert np.all(abs(size-np.array((145.05,140.90,68.48)))<.17),("finished body bounding envelope",size)
    return dict(world_bounds_mm=size.tolist(),real_acoustic_bore_rows=rings,total_true_punch_through_openings=punched,
        visible_unobstructed_probe_columns=cols,outer_deck_mount_clearance_mm=[min(sfit),max(sfit)],
        deck_lip_and_center_rim_positive_fit_checks=len(tfit),compressed_deck_gasket_contact_columns=len(seal_clearances),
        central_bearing_actual_boss_contact_columns=len(boss),
        dial_angle_span_deg=240.,dial_motion_steps=dial_rot,spindle_radial_clearance_mm=[min(cb),max(cb)],spindle_checks=len(cb),
        control_key_nominal_actuation_travel_mm=.88,control_keys=press,
        recessed_dc_barrel_outer_fit_mm=[min(MG),max(MG)],dc_inner_pin_radial_air_clearance_mm=[min(PG),max(PG)],
        dc_probe_count=len(MG)+len(PG),footer_true_ground_annulus_radial_range_mm=[float(k.min()),float(k.max())],
        interpretation="Visual/mechanical geometry only: no sound playback, electrical behavior or health performance claims.")
def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,_,_ in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==24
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
    result=dict(asset=ASSET,format=mode,objects=A,sound_machine_openings_and_control_motion=proof(Q),blender=bpy.app.version_string)
    raw=json.dumps(result,indent=2,allow_nan=False);fp=out/f"audit-{mode}.json"
    if not fp.exists():fp.write_text(raw+"\n",encoding="utf8")
    print("H260 AUDIT PASS",mode,raw,flush=True)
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
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"]
    if view=="use":
        for o in parts:
            if o.name.startswith("Rotary_"):o.rotation_euler.z=math.radians(-56.)
            if o.name.startswith(("Button_key3","Button_icon3")):o.location.y+=.88*M
            if o.name.startswith("Three_amber"):
                mat=o.data.materials[0].node_tree.nodes["Principled BSDF"]
                mat.inputs["Emission Strength"].default_value=1.29
    if view=="exploded":
        for o in parts:
            n=o.name
            dz=(61. if n.startswith("Rotary_") else 45. if n.startswith("Machined_") else 40.
                if n.startswith("Bored_") else 19. if n.startswith("Moulded_driver_") else 32.
                if n.startswith(("Main_mineral","Three_amber")) else 0.)
            o.location.z+=dz*M
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=5.,location=(0.,0.,-.00015))
    stage=bpy.data.materials.new("Stage only / warm plum charcoal nightstand linen")
    stage.diffuse_color=(.026,.017,.020,1.);stage.use_nodes=True
    n=stage.node_tree.nodes;l=stage.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.031,.020,.025,1.);p.inputs["Roughness"].default_value=.885
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=1697.;b.inputs["Strength"].default_value=.172;b.inputs["Distance"].default_value=.000113
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    # Short units are 145mm wide, so small close emitters keep contrast and
    # gradients in the warm mineral skin while opening the real bore shadows.
    ax=-1. if view=="rear" else 1.
    lights=(
        ("Texture soft side window",(-.233,-.244,.267),30.,.173,.128,(1.,.917,.825)),
        ("Dim reflected warm lateral rim",(.149,.151,.221),23.,.106,.117,(1.,.889,.758)),
        ("Subtle independent neutral lens glint",(.113,-.204,.140),4.5,.095,.086,(.871,.939,1.)),
    )
    target=(0.,0.,.031)
    for name,(x,y,z),e,w,h,col in lights:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e*(.64 if view=="use" else 1.);d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,y*ax,z);aim(o,target)
    w=bpy.data.worlds.new("Stage only / warm dark room return");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.446,.386,.412,1.);p.inputs["Strength"].default_value=.105
    d=bpy.data.cameras.new("Dusk Ripple / bedside tonal controls camera");d.type="ORTHO";d.clip_start=.002;d.clip_end=8.
    o=bpy.data.objects.new("Dusk Ripple / bedside tonal controls camera",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(.162,-.258,.194);aim(o,(0.,0.,.033));framed(o,parts,aspect)
    elif view=="rear":
        o.location=(.142,.264,.161);aim(o,(0.,0.,.032));framed(o,parts,aspect)
    elif view=="use":
        o.location=(-.081,-.255,.165);aim(o,(0.,-.011,.029));framed(o,parts,aspect)
    elif view=="exploded":
        o.location=(.206,-.288,.224);aim(o,(0.,0.,.057));framed(o,parts,aspect)
    elif view=="controls":
        C=np.asarray((0.,-.0405,.0265));o.location=Vector(tuple(C+(.013,-.228,.071)))
        aim(o,C);d.ortho_scale=.119
    else:
        C=np.asarray((-.003,-.006,.055));o.location=Vector(tuple(C+(.113,-.119,.278)))
        aim(o,C);d.ortho_scale=.145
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
    print("H260 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","use","controls","rear","exploded"),nargs="?")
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
