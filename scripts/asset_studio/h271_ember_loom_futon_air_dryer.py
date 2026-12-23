"""H271 Ember Loom: original Japanese-style hose futon dryer appliance prop.
References only for category and controls:
https://www.irisohyama.co.jp/kararie/futon/colors/fk-rd1/
https://panasonic.jp/futon/products/FD-F06X2/spec.html
A compact mineral case, true hollow corrugated hose, and supported low air
diffuser. No electronics/thermal parts, airflow, efficiency, real mattress
care, or safe operational advice. Bedding is photo context only.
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

ASSET="H271";STEM="h271_ember_loom_futon_air_dryer";M=.001;TAU=math.tau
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
 "case":("Ember Loom / muted lichen mineral molded main shell",(.304,.311,.191),.655,.0,"stone"),
 "rose":("Ember Loom / dark burnt-orange mold join and small controls",(.319,.132,.076),.689,.11,"stone"),
 "dark":("Ember Loom / light charcoal rubber in warm shadow",(.080,.061,.047),.805,.0,"rubber"),
 "bellows":("Ember Loom / cocoa smoke corrugated hose",(.182,.139,.106),.718,.08,"rubber"),
 "oat":("Ember Loom / deep oatmeal low profile outlet nozzle",(.425,.328,.195),.674,.0,"stone"),
 "metal":("Ember Loom / soft shot tumbled brass accent",(.285,.202,.130),.474,.0,"bronze"),
 "screen":("Ember Loom / burnt bark control inset",(.075,.052,.038),.631,.0,"base"),
 "ink":("Ember Loom / molded ivory tactile icon",(.566,.447,.331),.692,.0,"base"),
}
CZ=134.2;PZ=213.1;PY=0.;EY=41.26;EZ=444.1;EX=816.2
def extra(v,f):
    v,f=data(v,f);return v,f,stack((v[:,0]+.36*v[:,1])/119.,(v[:,2]+.22*v[:,1])/86.)
def shell():
    P=((-111.41,87.8,119.13),(-107.35,92.9,123.54),(-96.7,97.5,126.73),(-79.66,99.9,127.46),
       (-40.7,100.69,127.7),(.0,100.67,127.8),(45.3,99.9,127.55),(83.9,99.01,127.2),
       (101.02,96.94,125.90),(109.42,92.18,121.04),(111.25,89.01,118.99),
       (110.85,85.61,115.58),(104.17,86.15,116.1),(89.98,93.48,121.2),
       (61.15,95.71,122.66),(0.,95.84,122.61),(-64.91,95.33,122.57),
       (-90.76,93.42,120.7),(-103.28,88.2,117.08),(-111.1,84.75,115.81))
    return disc(P,(0.,0.,CZ),132,0,True,.277)
def fascia():
    N=174;t=np.arange(N)*TAU/N
    # Sample uniformly around the eccentric circular bore. Sampling from
    # the rectangular perimeter would heavily undersample its near-top rays.
    C=np.asarray((PY,PZ));E=stack(np.cos(t),np.sin(t));lo=np.zeros(N);hi=np.full(N,320.)
    for _ in range(45):
        mid=.5*(lo+hi);P=C+mid[:,None]*E
        ok=(abs(P[:,0]/90.92)**(2./.290)+abs((P[:,1]-CZ)/119.9)**(2./.282))<=1.
        lo=np.where(ok,mid,lo);hi=np.where(ok,hi,mid)
    O=C+lo[:,None]*E;R=[]
    def lineR(r):return C+r*E
    def row(x,Y):R.append(stack(x+0.*Y[:,0],Y[:,0],Y[:,1]))
    for x,r in ((112.52,31.51),(114.87,32.38),(116.04,34.3),(116.1,35.95)):
        row(x,lineR(r))
    for f in np.unique(np.r_[np.linspace(.012,.929,43),.962,.987,1.]):
        row(116.08-4.01*S((f-.91)/.09),lineR(35.95)*(1.-f)+f*O)
    for x,sc in ((110.18,.999),(108.77,.994),(108.05,.989),(107.55,.985)):
        row(x,C+(O-C)*sc)
    for f in np.r_[np.linspace(.990,.0,39)]:
        row(106.64+.78*S((f-.91)/.09),lineR(31.34)*(1.-f)+f*(C+(O-C)*.985))
    for x,r in ((107.10,30.82),(109.2,30.21),(112.28,30.40)):
        row(x,lineR(r))
    F=[];V=np.vstack(R)
    for j in range(len(R)):F+=rows(j*N,((j+1)%len(R))*N,N)
    return extra(V,F)
def collar():
    P=((108.23,24.15),(111.77,24.07),(121.81,24.07),(134.49,24.23),(139.97,24.33),
       (142.21,24.38),(143.7,25.81),(143.34,29.88),(141.18,31.66),(136.3,32.66),
       (123.1,32.51),(117.74,34.8),(113.49,34.80),(110.02,33.05),(108.18,30.65))
    return disc(P,(0.,PY,PZ),136,0,True)
def outer_port():
    P=((116.11,32.41),(119.77,32.58),(123.25,32.7),(123.38,33.42),(121.82,34.75),(118.12,34.80),(116.11,34.20))
    return disc(P,(0.,PY,PZ),114,0,True)
def rear_frame():
    P=((-117.4,86.8,113.9),(-116.85,91.9,118.0),(-113.79,92.7,119.67),(-109.23,91.75,118.3),
       (-105.9,86.1,114.5),(-105.99,76.0,94.8),(-108.27,73.7,91.8),(-114.61,73.45,91.5),
       (-117.1,74.14,92.1),(-117.7,75.49,93.56))
    return disc(P,(0.,0.,CZ),126,0,True,.278)
def rear_louver(j):
    z=59.2+j*20.88
    u=np.arange(64)/64.*TAU;xx=4.61*np.cos(u)-.055*(np.sin(u)*2.85);zz=3.14*np.sin(u)
    V=[];F=[]
    for y,b,s in ((-77.2,4.68,.79),(-75.1,4.28,.93),(-73.2,4.03,.98),(-68.21,3.88,1.),
       (-45.9,3.73,1.),(0.,3.76,1.),(45.9,3.73,1.),(68.21,3.88,1.),
       (73.2,4.03,.98),(75.1,4.28,.93),(77.2,4.68,.79)):
        V.extend(stack(-112.55+s*xx+b*.2,y+xx*0.,z+zz*s+xx*.24))
    for k in range(len(V)//len(u)-1):F+=rows(k*len(u),(k+1)*len(u),len(u))
    F.extend((tuple(range(len(u))),tuple(range(len(V)-1,len(V)-len(u)-1,-1))))
    return extra(V,F)
def rear_rail(y):
    return oval((-107.,y,133.),(5.3,7.1,83.8),.29,n=82)
def base_casing():
    P=((3.48,95.5,81.3),(4.1,101.4,87.04),(5.27,107.8,91.23),(8.51,109.06,94.32),
      (12.62,108.13,93.08),(15.91,104.67,90.9),(16.7,101.24,87.43))
    return disc(P,n=133,e=.218)
def foot(x,y):
    P=((0.,12.55,10.73),(.11,13.86,11.67),(1.7,14.90,12.47),(5.64,14.57,12.05),(7.28,13.47,11.43))
    return disc(P,(x,y,0.),92,2,False,.604)
def grip():
    P=[]
    for j,(x,y,z) in enumerate(((-72.3,-34.7,253.9),(-72.4,-34.4,268.3),(-72.5,-31.1,281.2),
      (-72.5,-24.05,286.88),(-72.5,-11.0,289.14),(-72.5,0.,289.42),(-72.5,11.0,289.14),
      (-72.5,24.05,286.88),(-72.5,31.1,281.2),(-72.4,34.4,268.3),(-72.3,34.7,253.9))):
        P.append((x,y,z,4.6+min(2.9,.57*j,.57*(10-j)),9.1))
    return tube(P,main=(1.,0.,0.),path_n=114,n=63)
def deck():
    P=((258.8,62.,35.9),(261.21,66.9,40.35),(263.84,67.97,41.3),
      (266.52,67.4,40.91),(268.4,63.8,38.12),(268.82,57.59,35.07))
    return disc(P,(26.5,0.,0.),126,2,False,.447)
def keys(j):
    x=(-11.7,29.1,62.44)[j];Y=(-.7,.9,.9)[j];r=(15.9,10.27,10.27)[j];q=(12.85,7.63,7.63)[j]
    P=((266.6,.82*r,.81*q),(267.3,.95*r,.95*q),(269.2,r,q),
       (270.62,.987*r,.982*q),(271.92,.92*r,.87*q),(272.26,.80*r,.79*q))
    return disc(P,(x,Y,0.),82,2,False,.691)
def indicator(j):
    C=((-11.7,0.),(29.1,.9),(62.44,.9))[j];path=[]
    for i,t in enumerate(np.linspace(-1.,1.,27)):
        z=272.335+.03*np.cos(2.*t)
        path.append((C[0]+3.68*t,C[1]+.98*np.sin(2.57*t)+.42*j,z,.47,.27))
    return tube(path,main=(0.,0.,1.),path_n=None,n=18)
def route():
    C=np.asarray(((136.6,PY,PZ),(161.2,PY,PZ),(190.1,-.7,PZ+.59),(228.4,-2.28,230.44),
        (276.02,-9.12,240.31),(322.34,-15.53,262.41),(382.63,-14.03,299.82),
        (439.82,4.46,343.88),(489.82,22.61,379.03),(538.44,37.8,414.72),
        (578.71,40.1,429.81),(633.62,41.26,440.1),(690.47,EY,443.2),
        (723.92,EY,EZ),(767.88,EY,EZ),(798.2,EY,EZ),(EX,EY,EZ)))
    K=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]
    f=np.linspace(0.,K[-1],455);P=stack(*[cubic(f,K,C[:,i]) for i in range(3)])
    T=unit(np.gradient(P,axis=0));A=unit(np.cross(T,(0.,0.,1.)));B=unit(np.cross(T,A))
    length=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    return P,T,A,B,length
def hose():
    P,T,A,B,L=route();Q=len(L);N=92;a=np.arange(N)*TAU/N
    radial=np.cos(a)[None,:,None]*A[:,None,:]+np.sin(a)[None,:,None]*B[:,None,:]
    wave=(.5+.5*np.cos(TAU*L/12.517+.41+.19*np.sin(L/112.3)))**1.87
    fade=S((L-15.6)/9.5)*S(((L[-1]-L)-14.3)/13.5)
    Ro=28.7+4.9*wave*fade-.31*(1.-fade)
    Ri=23.28+.32*wave*fade+.126*np.sin(L/79.4)
    outer=(P[:,None,:]+Ro[:,None,None]*radial).reshape(-1,3);inside=(P[:,None,:]+Ri[:,None,None]*radial).reshape(-1,3)
    V=np.r_[outer,inside[::-1].reshape(Q,N,3)[:,::-1].reshape(-1,3)]
    F=[]
    for j in range(2*Q):F+=rows(j*N,((j+1)%(2*Q))*N,N)
    return extra(V,F)
def cuff(side):
    P=((-10.7,24.0),(-10.2,23.68),(-3.6,23.77),(9.8,24.02),(11.99,24.51),(12.88,28.5),
      (10.81,30.61),(6.15,31.13),(-.13,31.31),(-7.7,31.0),(-9.9,29.67))
    return disc(P,((150.12 if side==0 else 804.16),PY if side==0 else EY,PZ if side==0 else EZ),123,0,True)
def diffuser():
    P=((805.51,23.96,23.97),(810.79,23.99,24.02),(818.44,24.32,23.98),(826.43,26.2,21.16),
      (835.14,33.03,18.28),(843.41,40.01,16.31),(856.1,46.94,13.61),
      (879.32,52.68,10.33),(904.12,55.92,8.11),(931.12,57.46,6.98),(947.05,56.75,6.94),
      (947.60,57.31,7.83),(947.25,58.68,8.21),(943.13,60.31,9.65),(925.65,60.14,10.76),
      (901.43,58.79,12.44),(877.32,56.08,14.90),(853.32,50.92,18.2),(838.49,41.26,22.86),
      (826.47,32.19,26.33),(817.32,28.81,28.08),(810.25,28.46,28.03),(805.50,27.11,27.60))
    N=150;theta=np.arange(N)*TAU/N;V=[];F=[]
    for x,ry,rz in P:
        q=1.-.393*S((x-816.)/19.3)
        co,si=np.cos(theta),np.sin(theta)
        V.extend(stack(x+0.*co,EY+ry*np.sign(co)*abs(co)**q,EZ+rz*np.sign(si)*abs(si)**q))
    for j in range(len(P)):F+=rows(j*N,((j+1)%len(P))*N,N)
    return extra(V,F)
def fin(s):
    P=[]
    for i,x in enumerate(np.linspace(851.3,935.6,65)):
        t=(x-851.3)/84.3;p=math.sin(math.pi*t)
        P.append((x,EY+s*(24.0+8.6*t),EZ+18.7-8.32*t+4.96*p,.9+1.77*p,2.62+2.2*p))
    return tube(P,main=(0.,0.,1.),path_n=None,n=26)
def design():
    D=[]
    def A(n,k,g):D.append((n,k,g,None))
    A("Warm_mineral_molded_hollow_main_case","case",shell())
    A("Front_limestone_fascia_with_true_eccentric_port","case",fascia())
    A("Front_true_bore_seating_collared_port","dark",collar())
    A("Exposed_bronze_port_ferrule","metal",outer_port())
    A("Rear_true_open_intake_perimeter","rose",rear_frame())
    for j in range(8):A(f"Rear_louver_{j+1}","dark",rear_louver(j))
    for y,k in ((-67.2,"L"),(67.2,"R")):A(f"Rear_intake_rail_{k}","rose",rear_rail(y))
    A("Base_burnt_ochre_molding","rose",base_casing())
    for j,(x,y) in enumerate(((-83.9,-68.2),(83.9,-68.2),(-83.9,68.2),(83.9,68.2))):A(f"Floor_isolation_foot_{j+1}","dark",foot(x,y))
    A("Top_actual_raised_walnut_keeper_handle","rose",grip())
    A("Top_inset_dark_control_deck","screen",deck())
    for j in range(3):
        A(f"Top_tactile_key_{j+1}","oat" if j==0 else "rose",keys(j))
        A(f"Top_tactile_mark_{j+1}","ink" if j>0 else "rose",indicator(j))
    A("Real_hollow_flex_bellows_with_open_both_ends","bellows",hose())
    A("Separate_latched_cuff_at_case","rose",cuff(0))
    A("Separate_thermal_shell_cuff_at_diffuser","rose",cuff(1))
    A("Low_profile_hollow_futon_spreader_nozzle","oat",diffuser())
    for s,k in ((-1,"L"),(1,"R")):A(f"Soft_quilt_lifter_rib_{k}","oat",fin(s))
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
    u=a.uv_layers.new(name="Ember Loom / original wood, mineral and bellows UV")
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






def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").exists():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False)
    s=empty();s["asset_id"]=ASSET;s["pose"]="Bedding heater device visualization only, no electrical or heating design."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ix in design():
        o=obj(name,g,[mats[k]],ix)
        if name.startswith("Real_hollow"):o["integral_corrugated_wall_and_continuous_bore"]=True
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",export_apply=True,
                             export_yup=True,export_cameras=False,export_lights=False)
    print(ASSET,"BUILD COMPLETE",out,flush=True)
def sec(A,x,axis=0):
    return cut(A[1],float(x),axis)
def centered(Q,c,n0):
    out=[]
    for a in (np.arange(n0)+.341)*TAU/n0:
        d=np.asarray((math.cos(a),math.sin(a)))
        r=radial(Q,c,d);R=radial(Q,c,d,True)
        assert r is not None and R is not None,(c,float(a),len(Q))
        out.append((r,R))
    return np.asarray(out)
def path_proof(Q):
    H=Q["Real_hollow_flex_bellows_with_open_both_ends"]
    P,T,A,B,L=route();rows=[]
    # Small slabs of actual triangles in a transported frame, across the full
    # authored centerline including both straight, non-flattened cuff tails.
    for k in np.unique(np.r_[np.linspace(5,448,81,dtype=int),np.arange(28,64),np.arange(271,308)]):
        U=np.stack((A[k],B[k],T[k]),axis=-1);tri=H[1]
        z=(tri[:,:,0]-P[k,0]);tri=tri[(z.min(axis=1)<52.)&(z.max(axis=1)>-52.)]
        local=(tri-P[k])@U;A0=cut(local,0.,2);Rf=centered(A0,np.zeros(2),47)
        inner=Rf[:,0];outer=Rf[:,1];wall=outer-inner
        assert min(inner)>23.06 and max(inner)<23.85 and min(wall)>4.82 and max(wall)<10.67,(int(k),min(inner),max(inner),min(wall),max(wall))
        rows.append((float(L[k]),float(min(inner)),float(max(inner)),float(min(wall)),float(max(wall)),float(outer.mean())))
    M=np.asarray(rows);band=M[(M[:,0]>72.)&(M[:,0]<L[-1]-74.),-1]
    assert len(M)>127 and band.max()-band.min()>4.55
    return M,L[-1]
def outlet_proof(Q):
    H=Q["Real_hollow_flex_bellows_with_open_both_ends"];C=Q["Front_true_bore_seating_collared_port"]
    F=Q["Front_limestone_fascia_with_true_eccentric_port"];front=np.asarray((PY,PZ));far=np.asarray((EY,EZ))
    B=Q["Low_profile_hollow_futon_spreader_nozzle"];N0=Q["Separate_latched_cuff_at_case"];N1=Q["Separate_thermal_shell_cuff_at_diffuser"]
    apert=[];mouth=[]
    for K,c,lo,hi,low,rad in (
      (C,front,110.31,141.93,24.,24.6),(F,front,107.93,113.81,30.07,33.12),
      (N0,front,141.87,160.28,23.57,25.02),(N1,far,796.27,815.15,23.57,25.1),
      (B,far,806.93,816.09,23.79,27.45)):
        for x in np.linspace(lo,hi,14):
            Z=sec(K,x);R=centered(Z,c,53)
            assert np.min(R[:,0])>low and np.max(R[:,0])<rad,(x,low,rad,np.min(R[:,0]),np.max(R[:,0]))
            apert.extend(R[:,0].tolist())
    for x in np.linspace(851.77,947.11,28):
        A=sec(B,x)
        z0=line(A,EY+.037);y0=line(A[:,:,::-1],EZ+.063)
        assert len(z0)==len(y0)==4,(x,z0,y0)
        h=z0[2]-z0[1];w=y0[2]-y0[1]
        assert 13.77<h<30.0 and 88.1<w<115.2,(x,h,w)
        mouth.append((w,h))
    for x,c in ((138.04,front),(143.25,front),(809.97,far),(813.54,far)):
        z=sec(H,x);D=centered(z,c,72)
        assert min(D[:,0])>23.09 and max(D[:,0])<23.73,(x,min(D[:,0]),max(D[:,0]))
    return np.asarray(mouth),apert

def intake_proof(Q):
    frame=Q["Rear_true_open_intake_perimeter"]
    L=[Q[f"Rear_louver_{j+1}"] for j in range(8)]
    T0=[];T1=[]
    for x in np.linspace(-115.1,-109.17,11):
        f=sec(frame,x)
        l=np.concatenate([sec(h,x) for h in L])
        assert len(f)>100 and len(l)>253,(x,len(f),len(l))
        for y in np.linspace(-61.14,61.05,29):
            T=line(f,y);A=line(l,y)
            assert len(T)==4 and len(A)==16,(x,y,T,A)
            for j in range(7):
                band=(A[2*j+1],A[2*j+2])
                assert band[1]-band[0]>13.22 and band[0]>T[1] and band[1]<T[2],(x,y,j,A,T)
                T0.append(float(band[1]-band[0]))
            for k in range(8):
                thickness=A[2*k+1]-A[2*k]
                assert thickness>3.20,(x,y,k,thickness)
                T1.append(float(thickness))
    return T0,T1
def interface(Q):
    f=Q["Top_actual_raised_walnut_keeper_handle"]
    A=sec(f,-72.46);outer=[]
    for y in np.linspace(-20.4,20.4,23):
        r=line(A,y);assert len(r)==2 and r.min()>273.,(y,r)
        outer.extend(r)
    assert max(outer)>291.
    for r in range(1,5):
        z=Q[f"Floor_isolation_foot_{r}"][0][:,2]
        assert 0.<=z.min()<.001 and 7.1<z.max()<7.5
    ridges=[]
    for k in ("L","R"):
        v=Q[f"Soft_quilt_lifter_rib_{k}"][0]
        ridges.append(float(np.ptp(v[:,0])))
        assert ridges[-1]>84.1 and v[:,2].max()>463.
    return outer,ridges

def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,g,t in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==34,(len(mesh),len(D))
    Q={};A={}
    for o in mesh:
        n=o.name.split(".")[0];k=D[n];v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices],dtype=np.float64)*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        q=topology(v,f);r=normals(v,f);vol0=vol(v,f)
        assert q==r==0 and vol0>.08 and np.isfinite(v).all(),(n,q,r,vol0)
        assert o.data.uv_layers and len(o.data.materials)==1
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(p.vertices) for p in o.data.loop_triangles];P=v[np.asarray(t)]
        else:P=triangles(v,f)
        Q[n]=(v,P);A[n]=dict(vertices=len(v),faces=len(f),non_two_incident_edges=q,reversed_local_edges=r,
                                           volume_mm3=vol0,dimensions_mm=np.ptp(v,axis=0).tolist(),material=k)
    assert set(Q)==set(D)
    H,total=path_proof(Q);mouth,ends=outlet_proof(Q);vent,bars=intake_proof(Q);handle,ridge=interface(Q)
    W=np.concatenate([v for v,t in Q.values()])
    result=dict(asset=ASSET,format=mode,objects=A,hollow_futon_air_path_and_case_proof=dict(
        world_size_mm=np.ptp(W,axis=0).tolist(),real_bellows_centerline_length_mm=float(total),
        actual_transverse_hose_sections=len(H),hose_bore_angular_samples=47*len(H),
        minimum_to_maximum_hose_internal_diameter_mm=[float(2.*H[:,1].min()),float(2.*H[:,2].max())],
        wall_thickness_mm=[float(H[:,3].min()),float(H[:,4].max())],real_outer_corrugation_radial_relief_mm=float(H[:,5].max()-H[:,5].min()),
        genuine_join_and_open_aperture_radial_probe_count=len(ends),real_distal_through_cavity_sections=len(mouth),
        real_distal_opening_last_mm=mouth[-1].tolist(),rear_actual_side_intake_seven_slots_samples=len(vent),
        rear_true_wall_countercheck_count=len(bars),rear_open_slot_clear_mm=[min(vent),max(vent)],
        carried_handle_true_clear_seats=len(handle)//2,cloth_spacing_ridge_length_mm=ridge,
        scope="Digital geometry only. No electric, heating, cooling, operating or airflow performance claims."),blender=bpy.app.version_string)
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









def staging(props):
    wood=woven("Stage only / dark ash low bed",(.112,.068,.044),.608,.0,"wood")
    bed=woven("Stage only / storm-grey washed mattress",(.185,.193,.160),.882,.19,"linen")
    quilt=woven("Stage only / warm cedar washed linen quilt",(.277,.173,.121),.874,.30,"linen")
    p=woven("Stage only / folded oat top sheet",(.286,.230,.155),.824,.29,"shirt")
    def oval_box(n,k,C,S,e=.23):
        props.append(obj("Stage only / "+n,oval(C,S,e,n=143),[k]))
    oval_box("half bed base",wood,(1412.,35.2,232.),(618.,582.,112.))
    oval_box("cropped mattress",bed,(1435.,35.2,360.4),(594.,569.,69.2))
    oval_box("cropped tailored duvet curtain",quilt,(1520.,34.3,452.9),(570.,567.,23.0))
    oval_box("folded top with deliberately open entry to witness head",p,(1225.,121.,477.6),(278.,294.,21.3))
    for x in (864.,1941.):
        for y in (-457.1,514.2):
            oval_box("short bed support",wood,(x,y,76.88),(37.91,32.27,76.38),.54)

def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];props=[]
    by={o.name.split(".")[0]:o for o in parts}
    if view=="use":staging(props)
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=14.,location=(0.,0.,-.00015))
    stage_m=bpy.data.materials.new("Stage only / dark berry and chocolate grey")
    stage_m.diffuse_color=(.028,.019,.023,1.);stage_m.use_nodes=True
    n=stage_m.node_tree.nodes;l=stage_m.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.034,.023,.026,1.);p.inputs["Roughness"].default_value=.854
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=628.;b.inputs["Strength"].default_value=.153;b.inputs["Distance"].default_value=.00018
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage_m)
    lamps=(
        ("Soft side rake describes the bellows ribbing",(.32,-.86,.774),168.,.39,.75,(1.,.93,.836)),
        ("Quiet rim catches the warm appliance case",(.81,.65,.911),177.,.37,.69,(1.,.874,.726)),
        ("Neutral lower fill",(.636,-.46,.613),38.,.44,.46,(.914,.954,1.)),
        ("Rear air inlet shallow design bounce",(-.61,.15,.431),25.,.281,.281,(1.,.85,.801)),
    )
    target=(.349,-.018,.241)
    for name,(x,y,z),e,w,h,col in lamps:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,y,z);aim(o,target)
    w=bpy.data.worlds.new("Stage only / neutral warm evening fill");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.440,.368,.365,1.);p.inputs["Strength"].default_value=.10
    d=bpy.data.cameras.new("Ember Loom / genuine flex hose and full case");d.type="ORTHO";d.clip_start=.002;d.clip_end=15.
    o=bpy.data.objects.new("Ember Loom / genuine flex hose and full case",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(1.53,-1.59,.862);aim(o,(.392,0.,.209));framed(o,parts,aspect)
    elif view=="use":
        o.location=(1.66,-1.84,.83);aim(o,(.56,-.043,.294));d.ortho_scale=1.80
    elif view=="detail":
        o.location=(.445,-.532,.425);aim(o,(.035,-.009,.174));d.ortho_scale=.519
    elif view=="intake":
        o.location=(-.492,-.544,.342);aim(o,(-.094,.004,.139));d.ortho_scale=.406
    elif view=="nozzle":
        o.location=(1.202,-.419,.595);aim(o,(.883,.041,.443));d.ortho_scale=.291
    else:
        o.location=(.772,-.585,.646);aim(o,(.539,.031,.395));d.ortho_scale=.407
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.53
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print(ASSET,"RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","use","intake","nozzle","bellows"),nargs="?")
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
