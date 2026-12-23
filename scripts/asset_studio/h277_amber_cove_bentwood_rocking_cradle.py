"""H277 Amber Cove: original bentwood rocking cradle scene prop.
Structural references only, not replicas, recommendations or instructions:
https://www.dreamonme.com/wp-content/uploads/manuals/cradles/Rocking-Cradle-Manual.pdf
https://www.babybjorn.com/products/baby-cradle-and-travel-crib/baby-cradle/
The empty oval cradle has a shallow enclosed soft lining and two genuinely
curved wooden floor contacts. No baby or accessories; no safety, standards,
sleep, loads, assembly, carrying, manufacture or infant fit validation.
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

ASSET="H277";STEM="h277_amber_cove_bentwood_rocking_cradle";M=.001;TAU=math.tau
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

RX=1047.0;RY=1186.0;FX=1061.4;FY=1203.8;RAILZ=2301.2;NETZ=2273.5
KEY="Open Entry"


PX=235.4;PZ=208.2;HY=117.2;FOLD=math.radians(92.)

PX=653.3;PY=292.9;LIFT=76.0
QYA=-135.0;QYB=109.0;QZA=400.2;QZB=399.4

F=-153.22;B=159.42;AZ=-.374;Z0=-109.6;Z1=134.9
W0=((F,26.7),(-151.23,47.2),(-146.82,69.4),(-138.0,83.4),(-122.3,94.42),(-94.71,106.9),(-66.9,116.3),
     (-39.4,122.49),(-8.2,125.87),(28.3,125.9),(61.4,124.44),(92.3,119.03),(117.8,112.68),
     (134.1,104.63),(147.3,91.43),(155.1,72.78),(158.15,59.21),(B,44.71))
ZUP=((F,9.91),(-151.23,11.76),(-146.82,13.63),(-138.0,15.44),(-122.3,20.32),(-94.71,26.93),
     (-66.9,34.62),(-39.4,43.41),(-8.2,53.28),(28.3,66.36),(61.4,79.5),(92.3,91.38),(117.8,101.7),
     (134.1,107.89),(147.3,110.54),(155.1,108.34),(158.15,105.36),(B,102.13))

BASEANGLE=math.radians(49.0);C0=math.cos(BASEANGLE);S0=math.sin(BASEANGLE)
FRAME=np.asarray(((1.,0.,0.),(0.,C0,-S0),(0.,S0,C0)))
ORIGIN=np.asarray((0.,-7.91,143.39))
NV=14.84;PV=113.65;TURN=math.radians(-98.0);FINISH=math.radians(-168.)
PVEC=ORIGIN+FRAME@np.asarray((0.,PV,NV))

PY=67.1;PZ=14.34

RX=255.7;CURV=628.0
MATS={
 "ash":("Amber Cove / smoked honey waxed ash bent frame",(.346,.216,.119),.56,.0,"wood"),
 "layer":("Amber Cove / visible tawny bent ply lamination",(.245,.144,.077),.615,.0,"alder"),
 "dark":("Amber Cove / cupro cocoa rubber rail edge",(.087,.067,.046),.797,.0,"rubber"),
 "rib":("Amber Cove / stitched chestnut soft outer basket weave",(.286,.168,.107),.845,.278,"linen"),
 "pad":("Amber Cove / tightly woven tawny flat scene insert",(.434,.313,.197),.857,.22,"shirt"),
 "brass":("Amber Cove / brushed deep ash bronze joint plug",(.303,.195,.115),.477,.0,"bronze"),
 "taffy":("Amber Cove / oat-soft upper seam and ring",(.307,.215,.134),.816,.26,"linen"),
}
def vis(v,f,J=None):
    v,f=data(v,f)
    if J is None:J=stack((v[:,0]+.34*v[:,1])/138.,(v[:,2]+.21*v[:,1])/142.)
    return v,f,J
def arc(y):return CURV-np.sqrt(CURV**2-np.asarray(y)**2)
def rocker(s):
    yk=np.asarray((-304.,-301.8,-296.5,-286.8,-270.3,-245.11,-201.,-149.5,-102.33,-49.12,0.,
      49.12,102.33,149.5,201.,245.11,270.3,286.8,296.5,301.8,304.))
    w=np.asarray((9.67,13.87,17.28,18.94,19.23,19.39,19.49,19.53,19.44,19.39,19.51,
       19.39,19.44,19.53,19.49,19.39,19.23,18.94,17.28,13.87,9.67))
    d=np.asarray((14.91,20.81,29.21,33.34,35.52,35.93,36.12,36.25,36.39,36.40,36.48,
      36.40,36.39,36.25,36.12,35.93,35.52,33.34,29.21,20.81,14.91))
    N=128;T=TAU*np.arange(N)/N;c=np.sign(np.cos(T))*abs(np.cos(T))**.335
    k=.50*(1.+np.sign(np.sin(T))*abs(np.sin(T))**.474);V=[];F=[]
    Y=np.unique(np.r_[yk,np.linspace(-301.,301.,147)])
    for y in Y:
        xx=s*RX+c*cubic(y,yk,w)
        z=arc(y)+1.51+cubic(y,yk,d)*k
        V.extend(stack(xx,y+0.*xx,z))
    for j in range(len(Y)-1):F+=rows(j*N,(j+1)*N,N)
    F.extend((tuple(range(N)),tuple(range(len(V)-1,len(V)-1-N,-1))))
    return vis(V,F,stack((np.asarray(V)[:,2]+s*.02*np.asarray(V)[:,0])/70.,np.asarray(V)[:,1]/132.))
def tread(s):
    N=96;a=TAU*np.arange(N)/N
    dx=np.sign(np.cos(a))*abs(np.cos(a))**.49;dz=(1.+np.sign(np.sin(a))*abs(np.sin(a))**.55)*.50
    Y=np.unique(np.r_[np.linspace(-246.3,246.3,121),0.]);V=[];F=[]
    for y in Y:
        w=13.27-2.42*S((abs(y)-215.7)/31.)
        x=s*RX+dx*w;z=arc(y)+(1.98+.37*math.cos(y*.019))*dz
        V.extend(stack(x,y+0.*x,z))
    for j in range(len(Y)-1):F+=rows(j*N,(j+1)*N,N)
    F.extend((tuple(range(N)),tuple(range(len(V)-1,len(V)-1-N,-1))))
    return vis(V,F)
def lamella(s,i):
    Y=np.linspace(-287.4,287.4,170);V=[]
    for y in Y:
        x=s*(RX+18.03+.17*np.cos(y*.0176))
        z=arc(y)+10.09+7.41*i+.58*np.cos(y*.017)
        V.append((x,y,z,.62+.08*math.cos(y*.1),.67+.064*math.sin(y*.122)))
    return tube(V,main=(0.,0.,1.),path_n=None,n=18)
def upright(s,t):
    P=((256.,132.36,48.71,11.79,13.63),(259.7,135.71,60.12,14.87,15.91),
       (265.88,139.13,81.23,15.59,17.47),(271.98,142.63,118.36,15.43,17.43),
       (279.09,149.72,180.43,15.01,16.89),(285.88,158.3,233.66,14.55,16.4),
       (294.06,171.08,283.13,14.27,16.04),(300.92,187.93,321.71,13.33,15.69),
       (303.61,208.07,349.84,12.74,14.89),(306.12,213.89,363.46,12.12,14.21))
    return tube([(s*x,t*y,z,a,b) for x,y,z,a,b in P],main=(1.,0.,0.),path_n=111,n=62)
def low_tie(t):
    P=((-272.1,8.6,8.18),(-263.82,10.8,11.67),(-250.03,12.0,13.31),(-213.71,12.18,13.53),
       (-103.43,12.38,13.71),(0.,12.39,13.80),(104.7,12.39,13.8),(213.71,12.18,13.61),
       (250.03,12.0,13.37),(264.9,10.78,11.84),(272.1,8.6,8.18))
    return disc(P,(0.,t*138.2,57.64),104,0,False,.429)
def seat_cross(s):
    P=((-211.91,10.14,9.71),(-208.12,12.37,12.21),(-186.84,13.0,12.97),
       (-111.61,13.54,13.4),(0.,13.64,13.67),(111.61,13.57,13.41),
       (188.13,13.02,12.99),(208.91,12.24,12.0),(212.47,10.22,9.49))
    return disc(P,(s*300.65,0.,347.60),125,1,False,.385)
def pin(s,t):
    P=((-.17,6.11),(.14,7.28),(1.33,7.87),(2.06,7.88),(2.97,7.31),(3.13,5.92))
    return disc([(s*x,r) for x,r in P],(s*269.3,t*145.33,85.94),84,0,False)
def role(a,rx,ry,z):
    x=rx*np.sign(np.cos(a))*abs(np.cos(a))**.652
    y=ry*np.sign(np.sin(a))*abs(np.sin(a))**.682
    h=z+8.6*abs(np.cos(a))**2.21+.7*np.sin(a*3.)**2
    return stack(x,y,h)
def rim(upper):
    a=TAU*np.arange(256)/256.
    p=role(a,(426.17 if upper else 406.01),(235.6 if upper else 218.92),604.9 if upper else 445.35)
    return tube(np.c_[p,np.full(len(p),12.1 if upper else 7.62),np.full(len(p),12.76 if upper else 8.88)],
                main=(0.,0.,1.),path_n=None,n=58,loop=True)
def skirt():
    a=np.arange(177)*TAU/177;P=(
      (343.54,374.3,192.5),(344.37,386.24,201.7),(347.12,393.6,207.97),(356.49,398.54,211.49),
      (373.40,400.02,213.06),(398.80,401.68,213.89),(426.19,402.73,215.02),
      (444.1,404.74,217.34),(449.60,405.12,217.63),(453.67,403.68,216.27),
      (454.82,400.14,213.53),(452.81,397.33,211.72),(447.56,396.73,211.6),
      (426.21,394.97,209.52),(398.8,393.25,208.),(374.19,392.57,207.56),
      (358.33,391.6,206.1),(351.54,388.02,201.29),(348.72,379.57,198.24))
    V=[];F=[]
    for z,rx,ry in P:
        v=role(a,rx,ry,z)
        v[:,0]+=.99*np.cos(5.0*a+.021*z)*np.sin(a)**2
        v[:,1]+=1.05*np.sin(4.0*a+.0158*z)*np.cos(a)**2
        V.extend(v)
    for j in range(len(P)):F+=rows(j*len(a),((j+1)%len(P))*len(a),len(a))
    return vis(V,F)
def floor_inside():
    P=((344.73,364.1,186.9),(346.44,379.5,197.3),(349.87,389.41,204.82),
       (354.33,393.01,208.18),(360.41,391.86,207.43),(362.1,389.62,205.49))
    return disc(P,n=154,e=.65)
def flat_insert():
    P=((357.91,367.18,190.1),(359.56,381.79,199.38),(362.14,385.45,201.93),
       (365.63,386.28,202.91),(375.09,385.94,202.71),(381.93,381.18,198.6),
       (385.57,373.8,195.73),(386.39,363.7,188.99))
    return disc(P,n=150,e=.666)
def net(side):
    N=151;H=53;K=[]
    A=TAU*(np.arange(N)/(N-1)*.5+(.0 if side==0 else .5))
    for y in np.linspace(0.,1.,H):
        P=role(A,404.45+21.51*y,218.56+17.28*y,447.30+157.77*y)
        Wave=.89*np.sin(8.98*A+y*1.76)*np.sin(np.pi*y)**.98
        P[:,0]+=Wave*np.cos(A);P[:,1]+=Wave*np.sin(A)
        K.extend(P)
    F=[]
    for j in range(H-1):
        for i in range(N-1):
            f=j*N+i;F.append((f,f+1,f+N+1,f+N))
    return np.asarray(K),F,stack(np.tile(np.linspace(0.,1011./45.3,N),H),np.repeat(np.linspace(0.,157.77/45.3,H),N))
def seam(n):
    A=np.full(83,n*math.pi);u=np.linspace(0.,1.,83)
    # Real reinforcement at the two textile panel joints.
    p=stack((404.45+21.51*u)*np.cos(A),u*0.,455.90+157.80*u)
    return tube(np.c_[p,np.full(len(u),1.83),np.full(len(u),2.13)],main=(0.,1.,0.),path_n=None,n=30)
def deck_piping():
    a=TAU*np.arange(240)/240
    p=role(a,394.74,207.06,375.49)
    p[:,2]-=8.6*abs(np.cos(a))**2.21
    return tube(np.c_[p,np.full(len(a),1.78),np.full(len(a),1.39)],main=(0.,0.,1.),path_n=None,n=31,loop=True)
def design():
    D=[]
    def A(n,k,g):D.append((n,k,g,None))
    for s,k in ((-1,"L"),(1,"R")):
        A(f"Twin_actual_continuous_bentwood_rocker_{k}","ash",rocker(s))
        A(f"Twin_actual_closed_rocker_contact_tread_{k}","dark",tread(s))
        for j in (0,1,2):A(f"Visible_outer_lamination_reveal_{k}_{j+1}","layer",lamella(s,j))
        A(f"Lower_outside_leg_cross_seat_{k}","ash",seat_cross(s))
        for t,b in ((-1,"F"),(1,"B")):
            A(f"Rounded_outward_frame_upright_{k}_{b}","ash",upright(s,t))
            A(f"Warm_wood_join_closed_cap_{k}_{b}","brass",pin(s,t))
    A("Wooden_open_cross_support_front","ash",low_tie(-1))
    A("Wooden_open_cross_support_rear","ash",low_tie(1))
    A("Woven_lower_soft_basin_closed_wall_with_open_mouth","rib",skirt())
    A("Lower_horizontal_independent_cradle_floor","ash",floor_inside())
    A("Flat_empty_scene_insert_with_soft_welt","pad",flat_insert())
    A("Warm_lower_rim_and_seam","taffy",rim(False))
    A("Warm_top_oval_grain_continuous_cradle_rim","ash",rim(True))
    A("Warm_lower_gathered_true_piping","taffy",deck_piping())
    A("Sheer_actual_side_mesh_panel_A","net",net(0))
    A("Sheer_actual_side_mesh_panel_B","net",net(1))
    A("Soft_joint_centreline_binding_1","taffy",seam(0))
    A("Soft_joint_centreline_binding_2","taffy",seam(1))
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
    u=a.uv_layers.new(name="Amber Cove / original woodgrain and textile UV")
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
    m=bpy.data.materials.new("Amber Cove / Woven linen net with true alpha apertures");m.use_nodes=True
    m.diffuse_color=(*C,.41)
    if hasattr(m,"surface_render_method"):m.surface_render_method="DITHERED"
    t=bpy.data.images.new("Amber Cove / original periodic transparent warp-weft",n,n,alpha=True)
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Empty digital cradle prop with actual left and right arched ground runners."
    mats={k:woven(*p) for k,p in MATS.items()};mats["net"]=alpha_net()
    for name,k,g,i in design():
        o=obj(name,g,[mats[k]],i)
        if name.startswith("Twin_actual_continuous"):o["true_bent_rocker_surface"]=True
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",export_apply=True,
                             export_yup=True,export_cameras=False,export_lights=False)
    print(ASSET,"BUILD COMPLETE",out,flush=True)
def border(v,f):
    P={};ix=[]
    for q in v:
        a=tuple(np.round(q,4))
        if a not in P:P[a]=len(P)
        ix.append(P[a])
    E=Counter();B=Counter()
    for q in f:
        r=[ix[i] for i in q]
        for i,j in zip(r,r[1:]+r[:1]):
            E[tuple(sorted((i,j)))]+=1;B[i,j]+=1
    assert all((k==1 or k==2 and B[i,j]==B[j,i]==1) for (i,j),k in E.items())
    R=Counter(x for p,k in E.items() if k==1 for x in p)
    assert len(R)==404 and all(n==2 for n in R.values()),len(R)
    return dict(fabric_boundary_vertices=len(R),fabric_true_surface_edges=len(E))
def raw_glb(out,mode):
    if mode!="glb":return None
    import struct
    with (out/(STEM+".glb")).open("rb") as f:
        magic,vers,_=struct.unpack("<4sII",f.read(12));n,t=struct.unpack("<I4s",f.read(8))
        assert magic==b"glTF" and vers==2 and t==b"JSON"
        j=json.loads(f.read(n))
    find=[i for i,m in enumerate(j["materials"]) if "true alpha apertures" in m["name"]]
    assert len(find)==1
    S=j["materials"][find[0]]
    assert S["alphaMode"] in ("BLEND","MASK") and "baseColorTexture" in S["pbrMetallicRoughness"]
    count=sum(1 for m in j["meshes"] if any(p.get("material")==find[0] and "TEXCOORD_0" in p["attributes"] for p in m["primitives"]))
    assert count==2
    return dict(net_mesh_primitives_with_uv=count,net_alpha=S["alphaMode"])
def sec(Q,x,ax=0):return cut(Q[1],float(x),ax)
def motor_section(Q):
    R=[];D=[];C=[]
    for s,k in ((-1,"L"),(1,"R")):
        A=Q[f"Twin_actual_continuous_bentwood_rocker_{k}"];B=Q[f"Twin_actual_closed_rocker_contact_tread_{k}"]
        for y in np.linspace(-219.16,218.12,68):
            r=sec(A,y,1);t=sec(B,y,1)
            for d in np.linspace(-8.12,8.13,17):
                z=line(r,s*RX+d);a=line(t,s*RX+d)
                assert len(z)==len(a)==2,(s,y,z,a)
                low=z[0];A0=a[0];A1=a[-1]
                assert .91<low-A0<1.80 and A1-low>.035,(k,y,d,z,a)
                assert abs(float(A0)-float(arc(y)))<.443
                R.append((float(low-A0),float(A1-low)))
        for t,g in ((-1,"F"),(1,"B")):
            o=Q[f"Rounded_outward_frame_upright_{k}_{g}"];seat=Q[f"Lower_outside_leg_cross_seat_{k}"]
            y0=t*137.4;px=s*(RX+.42)
            bz=line(sec(A,y0,1),px)
            V=o[0][np.abs(o[0][:,1]-y0)<18.7]
            assert len(bz)==2 and V[:,2].min()<bz[-1]-1.6 and o[0][:,2].max()>seat[0][:,2].max()-.7,(k,g,V[:,2].min(),bz)
            D.append(float(bz[-1]-V[:,2].min()));C.append(float(o[0][:,2].max()-seat[0][:,2].min()))
    return np.asarray(R),D,C
def bed_zone(Q):
    skirt=Q["Woven_lower_soft_basin_closed_wall_with_open_mouth"];floor=Q["Lower_horizontal_independent_cradle_floor"]
    netA=Q["Sheer_actual_side_mesh_panel_A"];netB=Q["Sheer_actual_side_mesh_panel_B"];pad=Q["Flat_empty_scene_insert_with_soft_welt"]
    wood=Q["Warm_top_oval_grain_continuous_cradle_rim"];lower=Q["Warm_lower_rim_and_seam"]
    results=[];surface=[];clamp=[]
    for x in np.linspace(-318.71,319.26,63):
        A=sec(skirt,x);B=sec(floor,x);C=sec(pad,x);Q1=sec(netA,x);Q2=sec(netB,x)
        T=sec(wood,x);U=sec(lower,x)
        assert min(len(A),len(B),len(C),len(T),len(U))>14 and len(Q1)>35 and len(Q2)>35
        for y in np.linspace(-123.9,124.71,22):
            c=line(C,y);b=line(B,y)
            assert len(c)==len(b)==2,(x,y,c,b)
            assert 381.76<c[-1]<386.77 and 1.03<b[-1]-c[0]<4.96,(x,y,c,b)
            surface.append(float(c[-1]))
        for P in (Q1,Q2):
            za=P[:,:,1].min();zb=P[:,:,1].max()
            assert zb>T[:,:,1].min()+3.85 and za<U[:,:,1].max()-3.85,(x,za,zb,T,U)
            assert zb-za>151.,(x,zb,za)
            clamp.append((float(zb-T[:,:,1].min()),float(U[:,:,1].max()-za)))
        # Clear inner width comes from the actually open mesh perimeter,
        # not from a painted black band or from a placeholder bounding box.
        for z in np.linspace(481.19,573.82,15):
            y1=line(Q1[:,:,::-1],z);y2=line(Q2[:,:,::-1],z)
            assert len(y1)==len(y2)==1,(x,z,y1,y2)
            clear=y1[0]-y2[0];assert clear>269.3,(x,z,clear)
            results.append(float(clear))
    return surface,results,clamp
def rotate(v,a):
    x,y,z=np.asarray(v).T;c=math.cos(a);s=math.sin(a)
    return stack(x,y*c-z*s,y*s+z*c)
def stance(Q):
    g=[Q[f"Twin_actual_closed_rocker_contact_tread_{k}"][0] for k in ("L","R")]
    allV=np.concatenate([v for name,(v,t) in Q.items() if "rocker_contact_tread" not in name])
    Y=[];H=[];wid=[]
    for a in np.linspace(-.1493,.1519,37):
        z=[];y=[]
        for q in g:
            P=rotate(q,a);low=float(P[:,2].min())
            z.append(low);contacts=P[P[:,2]<low+.144]
            y.append(float(contacts[:,1].mean()))
            wid.append(float(np.ptp(contacts[:,0])))
            assert len(contacts)>70 and wid[-1]>12.7,(a,len(contacts),wid[-1])
        z0=min(z);S=rotate(allV,a)
        assert abs(z[1]-z[0])<.003 and abs(y[0]-y[1])<.006 and S[:,2].min()-z0>.92
        Y.append(float(np.mean(y)));H.append(float(S[:,2].min()-z0))
    assert min(Y)<-91.2 and max(Y)>89.8 and max(abs(x) for x in Y)<121.5
    assert np.max(np.diff(Y))<-.1
    return Y,H,wid

def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,g,t in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==32,(len(mesh),len(D))
    Q={};A={}
    for o in mesh:
        n=o.name.split(".")[0];k=D[n];v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices],dtype=np.float64)*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        assert np.isfinite(v).all() and o.data.uv_layers and len(o.data.materials)==1
        if k=="net":
            proof0=border(v,f)
        else:
            q=topology(v,f);r=normals(v,f);vol0=vol(v,f)
            assert q==r==0 and vol0>.08,(n,q,r,vol0)
            proof0=dict(non_two_incident_edges=q,reversed_local_edges=r,volume_mm3=vol0)
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(p.vertices) for p in o.data.loop_triangles];P=v[np.asarray(t)]
        else:P=triangles(v,f)
        Q[n]=(v,P);A[n]=dict(vertices=len(v),faces=len(f),dimensions_mm=np.ptp(v,axis=0).tolist(),material=k,topology=proof0)
    assert set(Q)==set(D)
    joint,legs,seat=motor_section(Q);surface,cavity,hold=bed_zone(Q);Y,H,width=stance(Q)
    V=np.concatenate([v for v,t in Q.values()])
    result=dict(asset=ASSET,format=mode,objects=A,digital_rocker_and_cradle_cavity_proof=dict(
        world_size_mm=np.ptp(V,axis=0).tolist(),actual_bentwood_to_tread_contact_sections=len(joint),
        true_nonslip_liner_material_overlap_mm=[float(joint[:,1].min()),float(joint[:,1].max())],
        independent_stand_leg_mate_clear_distances_mm=legs,upper_seat_crossbar_overlap_mm=seat,
        true_floor_tangency_pose_count=len(Y),real_rocker_touch_travel_mm=[min(Y),max(Y)],
        digital_lower_pad_floor_tangent_width_mm=[min(width),max(width)],
        neutral_pad_contact_geometry_sampled_above_wood_mm=min(H),actual_flat_empty_insert_surface_sample_count=len(surface),
        actual_full_width_open_cavity_sections=len(cavity),minimum_section_of_open_cavity_in_view_mm=min(cavity),
        actual_shaped_screen_binding_attachments=len(hold),
        scope="Empty digital visualization: no safety, engineering, infant or load evaluation."),
        export_net_metadata=raw_glb(out,mode),blender=bpy.app.version_string)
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














def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];props=[]
    if view=="rocked":
        a=.1273
        for o in parts:o.rotation_euler.x=a
        bpy.context.view_layer.update()
        z=min(float((o.matrix_world@v.co)[2]) for o in parts for v in o.data.vertices)
        for o in parts:o.location.z=-z
    if view=="context":
        cocoa=woven("Stage only / low woven ginger cocoa nursery floor patch",(.178,.118,.078),.89,.23,"linen")
        wood=woven("Stage only / solid dark walnut occasional furniture",(.117,.077,.052),.645,.0,"wood")
        p=disc(((.11,707.,545.),(.14,720.,567.),(.73,723.3,572.1),(1.95,722.0,571.3),
                (2.63,715.65,563.81)),(.0,.0,-.14),151,2,False,.271)
        props.append(obj("Stage only / neutral floor textile patch",p,[cocoa]))
        props.append(obj("Stage only / considerably separated low walnut side block",
                    oval((-.625,.512,.164),(.14*1000.,.164*1000.,.155*1000.),.237,n=130),[wood]))
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=13.,location=(0.,0.,-.00014))
    stage_m=bpy.data.materials.new("Stage only / dark walnut mulberry fill")
    stage_m.diffuse_color=(.034,.022,.026,1.);stage_m.use_nodes=True
    n=stage_m.node_tree.nodes;l=stage_m.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.033,.021,.025,1.);p.inputs["Roughness"].default_value=.867
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=652.;b.inputs["Strength"].default_value=.141;b.inputs["Distance"].default_value=.000112
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage_m)
    lamps=(
        ("Warm side rake makes fine mesh and wood visible",(.65,-1.191,1.351),217.,.55,.762,(1.,.930,.849)),
        ("Natural dawn edge in warmer tone",(-.64,.73,1.168),156.,.55,.709,(1.,.856,.737)),
        ("Cool softened return under top rim",(.83,.376,.734),34.,.423,.565,(.896,.935,1.)),
        ("Weak shadow detail reflected up from lower right",(.439,-.813,.213),19.,.269,.298,(1.,.883,.808)),
    )
    target=(0.,0.,.333)
    for name,(x,y,z),e,w,h,col in lamps:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,y,z);aim(o,target)
    w=bpy.data.worlds.new("Stage only / low amber chestnut fill");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.445,.368,.365,1.);p.inputs["Strength"].default_value=.099
    d=bpy.data.cameras.new("Amber Cove / warm empty bentwood cradle");d.type="ORTHO";d.clip_start=.001;d.clip_end=12.
    o=bpy.data.objects.new("Amber Cove / warm empty bentwood cradle",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(1.044,-1.129,.925);aim(o,(0.,0.,.327));framed(o,parts,aspect)
    elif view=="inside":
        o.location=(.65,-.617,1.367);aim(o,(0.,0.,.361));framed(o,parts,aspect)
    elif view=="rocked":
        o.location=(.873,-1.06,.581);aim(o,(0.,0.,.31));framed(o,parts,aspect)
    elif view=="context":
        o.location=(1.013,-1.503,.842);aim(o,(-.043,.055,.31));d.ortho_scale=1.61
    elif view=="rocker":
        o.location=(.644,-.527,.272);aim(o,(.249,-.092,.084));d.ortho_scale=.570
    else:
        o.location=(.477,-.568,.774);aim(o,(.108,-.212,.514));d.ortho_scale=.364
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.transparent_max_bounces=21
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.57
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print(ASSET,"RENDER COMPLETE",dst,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","inside","rocked","rocker","context"),nargs="?")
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
