"""H276 Night Fern: original under-mattress sensor mat visualization.
Category references, not product copies or setup instructions:
https://support.withings.com/hc/en-us/articles/360006502278-Sleep-Analyzer-EU-ROW-Bed-and-Mattress-Compatibility
https://emfit.com/faq/
A low layered textile mat, captive external lead and separate lozenge
housing with a genuine opening around its mechanical connector insert.
No sensing, health claim, embedded electronics, or operating instructions.
Mattress/platform are non-delivered photography context only.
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

ASSET="H276";STEM="h276_night_fern_under_mattress_sensor_mat";M=.001;TAU=math.tau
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
MATS={
 "top":("Night Fern / warm basalt Fern woven flat wrap",(.155,.177,.139),.875,.31,"linen"),
 "bottom":("Night Fern / warm carbon low suede underside",(.092,.074,.054),.851,.21,"shirt"),
 "bound":("Night Fern / smoked tobacco sealed perimeter binding",(.197,.135,.089),.785,.19,"shirt"),
 "sand":("Night Fern / pale tan indicator and cloth stitch",(.434,.328,.207),.837,.24,"linen"),
 "film":("Night Fern / warm ochre inset cellular laminate appearance",(.318,.218,.128),.812,.07,"rubber"),
 "case":("Night Fern / muted toasted mineral control capsule",(.338,.244,.151),.649,.0,"stone"),
 "reveal":("Night Fern / deep plum-tobacco cap reveal",(.193,.097,.085),.686,.08,"stone"),
 "wire":("Night Fern / soft patinated gray flexible lead",(.101,.090,.074),.783,.0,"rubber"),
 "bronze":("Night Fern / warm satin non-branded connector rim",(.291,.193,.112),.458,.0,"bronze"),
}
def formed(v,f):
    v,f=data(v,f);return v,f,stack((v[:,0]+.29*v[:,2])/151.,(v[:,1]+.41*v[:,2])/86.)
def foilshape(P,n=184,e=.231,cloth=0.,upper_contact=False):
    # Physically sampled textile cap: no nonplanar n-gon for Blender/glTF
    # ear-clipping to reinterpret. Polar sampling keeps the squircle outline
    # shape but avoids the very sparse arcs near the Cartesian axes.
    n=4*((n+3)//4);theta=np.arange(n)*TAU/n
    a=np.cos(theta);b=np.sin(theta);power=2./e
    r=(abs(a)**power+abs(b)**power)**(-1./power)
    dx=a*r;dy=b*r;V=[];F=[]
    def wave(x,y):return .115*np.sin(x*.0256+y*.11)+.088*np.cos(x*.01673-y*.093)
    for z,rx,ry in P:
        x=dx*rx;y=dy*ry
        V.extend(stack(x,y,z+cloth*wave(x,y)))
    for j in range(len(P)-1):F+=rows(j*n,(j+1)*n,n)
    for k,side in ((0,-1),(len(P)-1,1)):
        base=k*n;z,rx,ry=P[k]
        for r in np.linspace(1.,0.,39)[1:-1]:
            x=r*dx*rx;y=r*dy*ry
            m=(1.-S((r-.949)/.051)) if upper_contact and side>0 else 0.
            w=cloth+(.756-cloth)*m
            # Top laminate is pulled .019 mm toward the upper fabric interior,
            # not moved as a separate layer or thickened across the bevel.
            n0=len(V);V.extend(stack(x,y,z+.019*m+w*wave(x,y)))
            q=rows(base,n0,n)
            F+=q if side>0 else [a[::-1] for a in q]
            base=n0
        m=1. if upper_contact and side>0 else 0.
        w=cloth+(.756-cloth)*m;hub=len(V)
        V.append(np.array((0.,0.,z+.019*m+w*wave(0.,0.))))
        q=[(base+i,hub,base+(i+1)%n) for i in range(n)]
        F+=q if side>0 else [a[::-1] for a in q]
    return formed(V,F)
def lower():
    P=((.49,327.23,77.42),(.54,339.9,83.94),(.65,346.95,87.16),(1.0,351.74,88.61),
       (1.32,353.03,89.21),(2.27,353.04,89.37),(2.84,351.34,88.74),(3.04,347.04,86.88),
       (3.11,340.47,83.03),(3.14,327.23,77.7))
    return foilshape(P,n=182,e=.209,cloth=.35)
def upper():
    P=((4.82,327.20,76.11),(4.86,339.3,81.83),(4.91,346.25,84.69),(5.17,351.64,87.29),
       (5.43,352.83,88.03),(6.08,352.56,87.89),(6.42,350.47,86.95),(6.78,344.55,84.29),
       (7.10,334.02,79.55),(7.18,318.01,74.37))
    return foilshape(P,n=182,e=.205,cloth=1.)
def liner():
    P=((2.75,326.74,76.0),(2.83,337.72,79.24),(2.98,342.54,81.2),(3.59,343.19,82.31),
       (4.57,343.09,82.33),(4.884,341.17,81.83),(5.004,336.76,79.45),(5.054,326.9,75.93))
    return foilshape(P,n=178,e=.204,cloth=.19,upper_contact=True)
def laminate(side):
    Q=((4.25,284.7,24.05),(4.31,295.32,25.49),(4.53,300.15,26.13),
       (4.8,301.2,26.67),(5.2,300.5,26.32),(5.51,296.1,25.17),
       (5.62,289.64,24.89))
    P=disc(Q,(-6.6,side*37.78,0.),131,2,False,.25)
    return P
def stitched_border():
    a=np.arange(271)*TAU/271;X=351.92*np.sign(np.cos(a))*abs(np.cos(a))**.215
    Y=88.29*np.sign(np.sin(a))*abs(np.sin(a))**.222
    Z=3.66+.17*np.sin(3.02*a)+.10*np.cos(7.1*a)
    return tube(np.c_[X,Y,Z,np.full(len(a),.84),np.full(len(a),2.20)],main=(0.,0.,1.),path_n=None,n=27,loop=True)
def stitch_rows(side):
    Q=[]
    for j,x in enumerate(np.linspace(-306.9,310.32,124)):
        S=side*(76.42+.37*np.sin(x*.033))
        z=7.02+.115*np.sin(x*.0256+S*.11)+.088*np.cos(x*.01673-S*.093)
        P=[]
        for t in np.linspace(-1.,1.,9):
            P.append((x+1.36*t,S+.19*t+.13*t*t,z+.13*(1.-t*t),.26,.225))
        Q.append(tube(P,main=(0.,0.,1.),path_n=None,n=10)[:2])
    return formed(*concat(Q))
def slip_logo():
    a=np.linspace(math.radians(53),math.radians(302),82);Q=[]
    for q in a:
        x=292.91+11.64*np.cos(q);y=23.84+7.30*np.sin(q)
        z=7.23+.115*np.sin(x*.0256+y*.11)+.088*np.cos(x*.01673-y*.093)
        Q.append((x,y,z,.67,.29))
    return tube(Q,main=(0.,0.,1.),path_n=None,n=20)
def mat_exit():
    P=((301.67,12.17,1.34),(305.33,16.15,1.78),(314.02,21.08,2.05),(330.61,20.48,2.22),
       (346.52,18.31,2.15),(355.88,14.46,2.04),(360.06,8.83,1.88),(362.98,4.69,1.77))
    return disc(P,(0.,-17.8,4.32),124,0,False,.461)
def soft_set():
    P=((353.,1.62),(359.11,1.59),(366.81,1.52),(373.92,1.49),(375.1,1.62),
       (373.8,2.48),(370.32,2.83),(362.41,3.25),(355.89,3.48),(353.11,3.09))
    return disc(P,(0.,-17.8,4.32),95,0,True,.747)
def cable_path():
    return ((354.0,-17.8,4.32),(375.41,-17.8,4.32),(387.67,-17.27,4.59),
      (398.41,-13.69,5.41),(405.59,-5.98,7.11),(409.94,5.83,9.67),
      (411.61,19.14,11.71),(414.68,33.72,13.94),(420.09,47.2,14.88),
      (428.82,56.83,15.13),(439.49,64.11,14.86),(450.41,67.1,PZ),
      (459.85,PY,PZ),(470.1,PY,PZ))
def cable():
    P=[(*q,1.306+.061*np.sin(i*.731),1.35) for i,q in enumerate(cable_path())]
    return tube(P,main=(0.,0.,1.),path_n=167,n=40)
def tail_lip():
    P=((447.86,1.69),(453.71,1.71),(459.8,1.69),(461.23,1.74),
       (460.9,4.68),(458.58,4.15),(455.1,3.61),(450.75,2.59),(447.91,2.26))
    return disc(P,(0.,PY,PZ),104,0,True)
def plug():
    P=((460.4,5.63,2.46),(461.52,7.71,3.65),(464.01,8.64,4.24),(465.98,8.27,3.94),(467.25,7.44,3.37),
       (468.46,7.31,3.28),(471.97,7.22,3.176),(477.44,7.22,3.18),(480.45,7.31,3.28),
       (481.41,6.64,2.69))
    return disc(P,(0.,PY,PZ),127,0,False,.409)
def socket():
    P=((466.89,7.97,3.71),(468.55,7.69,3.62),(472.2,7.65,3.59),(478.99,7.65,3.59),(481.71,7.82,3.74),
       (482.2,8.58,4.34),(481.8,13.41,7.88),(477.6,13.27,7.55),(469.6,13.41,7.62),
       (467.34,12.97,7.35),(466.21,12.58,6.8))
    return disc(P,(0.,PY,PZ),139,0,True,.41)
def portface():
    P=((465.36,12.78,7.04),(466.55,13.29,7.28),(470.2,13.22,7.31),(474.3,13.39,7.33),
       (475.1,13.71,7.89),(474.99,22.53,10.02),(473.98,25.06,10.95),(471.11,26.41,11.51),
       (467.51,24.99,10.9),(466.31,22.89,10.23),(465.9,18.72,8.93))
    return disc(P,(0.,PY,PZ),151,0,True,.351)
def pod():
    P=((471.89,24.31,10.78),(474.71,27.33,11.48),(479.31,29.54,11.82),(487.34,30.12,11.97),
       (508.82,30.81,12.4),(534.41,30.95,12.79),(564.78,30.73,12.56),(576.61,29.88,11.89),
       (582.17,27.76,11.14),(585.28,24.69,10.56),(586.13,20.19,9.3),
       (585.3,17.9,7.24),(581.05,20.98,8.94),(573.79,26.85,9.85),(550.14,27.24,10.38),
       (529.61,27.63,10.32),(506.59,27.0,10.06),(486.52,26.75,9.64),(476.72,23.09,8.21),(471.79,22.35,7.98))
    return disc(P,(0.,PY,PZ),142,0,True,.281)
def pod_back():
    P=((581.49,18.31,8.07),(583.33,21.41,8.91),(586.25,21.91,9.71),
       (587.84,18.94,8.17),(588.50,13.17,6.39),(588.88,6.19,3.64))
    return disc(P,(0.,PY,PZ),122,0,False,.307)
def pod_land():
    P=((22.41,24.86,10.9),(24.59,31.76,14.04),(25.86,33.23,14.48),
       (26.48,32.4,14.26),(27.14,29.92,13.61),(27.45,26.51,11.91))
    return disc(P,(531.64,PY,0.),124,2,False,.655)
def state_window(k):
    x=519.1+12.3*k
    P=((26.76,2.41,1.55),(27.08,3.81,2.21),(27.60,4.52,2.84),(27.91,4.82,3.01),
       (28.42,4.61,2.92),(28.57,4.13,2.49))
    return disc(P,(x,PY,0.),92,2,False,.658)
def pad(k):
    x=487.1+81.92*k
    P=((0.,5.61,8.3),(.27,6.89,10.27),(.97,7.7,11.09),(2.35,7.56,11.03),(3.58,6.61,10.13))
    return disc(P,(x,PY,0.),103,2,False,.455)
def design():
    return [
        ("Mat_lower_real_woven_encapsulation","bottom",lower(),None),
        ("Mat_upper_low_profile_fine_fabric_encapsulation","top",upper(),None),
        ("Mat_internal_low_soft_inert_visual_layer","film",liner(),None),
        ("Mat_internal_rounded_layer_annotation_A","film",laminate(-1),None),
        ("Mat_internal_rounded_layer_annotation_B","film",laminate(1),None),
        ("Mat_continuous_nonmarking_outer_sealed_edge","bound",stitched_border(),None),
        ("Mat_true_woven_binding_stitch_L","sand",stitch_rows(-1),None),
        ("Mat_true_woven_binding_stitch_R","sand",stitch_rows(1),None),
        ("Mat_original_nonbranded_crescent_patch","sand",slip_logo(),None),
        ("Lead_flat_low_mat_exit_warm_sleeve","reveal",mat_exit(),None),
        ("Lead_rounded_strain_relief_near_mat","wire",soft_set(),None),
        ("Lead_continuous_laid_flexible_warm_cable","wire",cable(),None),
        ("Lead_pod_preserved_strain_receiving_lip","wire",tail_lip(),None),
        ("Lead_solid_visual_connector_with_insert_tip","reveal",plug(),None),
        ("Pod_real_through_connector_bore","bronze",socket(),None),
        ("Pod_molded_face_with_truly_open_center","reveal",portface(),None),
        ("Pod_rounded_mineral_thin_real_shell","case",pod(),None),
        ("Pod_independent_rounded_rear_closing_cap","case",pod_back(),None),
        ("Pod_top_shallow_warm_shadow_bezel","reveal",pod_land(),None),
        ("Pod_small_inert_index_window_A","sand",state_window(0),None),
        ("Pod_small_inert_index_window_B","bound",state_window(1),None),
        ("Pod_removable_felt_pad_front","bottom",pad(0),None),
        ("Pod_removable_felt_pad_rear","bottom",pad(1),None)
    ]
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
    u=a.uv_layers.new(name="Night Fern / original woven mat and molded seam UV")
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







def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").exists():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False)
    s=empty();s["asset_id"]=ASSET;s["pose"]="Neutral low textile layer plus its separate visual lead and housing."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,i in design():
        o=obj(name,g,[mats[k]],i)
        if name.startswith("Mat_internal"):o["inert_exposed_layer_geometry"]=True
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print(ASSET,"BUILD COMPLETE",out,flush=True)
def sec(T,a,ax=0):
    return cut(T[1],float(a),ax)
def layer_proof(Q):
    A=Q["Mat_lower_real_woven_encapsulation"];B=Q["Mat_upper_low_profile_fine_fabric_encapsulation"]
    C=Q["Mat_internal_low_soft_inert_visual_layer"];D=Q["Mat_continuous_nonmarking_outer_sealed_edge"]
    layers=[];weld=[]
    for x in np.unique(np.r_[np.linspace(-297.1,298.79,77),235.5895454545456]):
        U=sec(A,x);T=sec(B,x);M=sec(C,x);L=sec(D,x)
        for y in np.linspace(-61.34,61.71,43):
            u=line(U,y);t=line(T,y);a=line(M,y)
            assert len(u)==len(t)==len(a)==2,(x,y,u,t,a)
            assert u[0]<a[0]<u[-1] and t[0]<a[-1]<t[-1],(x,y,u,t,a)
            gap=t[-1]-u[0]
            assert 6.33<gap<7.03 and .21<u[-1]-a[0]<.50 and .153<a[-1]-t[0]<.389,(x,y,u,t,a)
            layers.append((float(gap),float(u[-1]-a[0]),float(a[-1]-t[0])))
        zL,zH=U[:,:,1].max(),T[:,:,1].min()
        assert L[:,:,1].min()<zL and L[:,:,1].max()>zH and len(L)>33,(x,L[:,:,1].min(),L[:,:,1].max(),zL,zH)
        yR=float(L[:,:,0].max());yL=float(L[:,:,0].min())
        assert yR>85.5 and yL<-85.5
        weld.append((float(L[:,:,1].min()),float(L[:,:,1].max())))
    return np.asarray(layers),np.asarray(weld)
def docking(Q):
    C=Q["Pod_real_through_connector_bore"];P=Q["Lead_solid_visual_connector_with_insert_tip"]
    A=Q["Pod_molded_face_with_truly_open_center"];K=Q["Pod_rounded_mineral_thin_real_shell"]
    c=np.asarray((PY,PZ));f=[];opening=[]
    for x in np.linspace(467.55,480.22,35):
        R=sec(C,x);T=sec(P,x)
        f.extend(gaps(R,T,c,73,.245,.752,"showcase nested physical socket and solid plug",float(x),True))
    for x in np.linspace(466.74,474.11,17):
        R=sec(A,x)
        for a in (np.arange(59)+.372)*TAU/59.:
            d=np.asarray((math.cos(a),math.sin(a)));r=radial(R,c,d)
            assert r is not None and r>7.12,(x,a,r)
            opening.append(r)
    vol_center=[]
    for x in np.linspace(490.64,567.28,27):
        G=sec(K,x);p=line(G,PY+.019);q=line(G[:,:,::-1],PZ+.091)
        assert len(p)==len(q)==4,(x,p,q)
        h=float(p[2]-p[1]);w=float(q[2]-q[1])
        assert h>18.8 and w>53.21,(x,h,w)
        vol_center.append((h,w))
    return f,opening,vol_center
def tracing(Q):
    lead=Q["Lead_continuous_laid_flexible_warm_cable"]
    pd=np.asarray(cable_path());P=np.c_[pd,np.ones(len(pd)),np.ones(len(pd))]
    k=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P[:,:3],axis=0),axis=1))]
    t=np.linspace(0,k[-1],167);C=stack(*(cubic(t,k,P[:,j]) for j in range(3)))
    T=unit(np.gradient(C,axis=0));U=unit(np.cross(T,(0.,0.,1.)));V=unit(np.cross(T,U))
    diam=[]
    for j in np.unique(np.r_[np.linspace(4,162,82,dtype=int),32,56,64,113]):
        frame=np.stack((U[j],V[j],T[j]),axis=-1);P0=lead[1];x=P0[:,:,0]-C[j,0]
        P0=P0[(x.min(axis=1)<40)&(x.max(axis=1)>-40)]
        H=cut((P0-C[j])@frame,0.,2)
        R=[]
        for p in (np.arange(33)+.311)*TAU/33.:
            d=np.array((math.cos(p),math.sin(p)));x=radial(H,np.zeros(2),d,True)
            assert x is not None and 1.216<x<1.447,(j,p,x)
            R.append(2*x)
        diam.extend(R)
    radius=1./np.maximum(1.e-6,np.linalg.norm(np.gradient(T,axis=0),axis=1)
                         /np.linalg.norm(np.gradient(C,axis=0),axis=1))
    assert radius.min()>10.1,(radius.min())
    for name,x,y,z in (("Lead_rounded_strain_relief_near_mat",365.17,-17.8,4.32),
                        ("Lead_pod_preserved_strain_receiving_lip",454.66,PY,PZ)):
        P=sec(Q[name],x);A=sec(lead,x)
        q=np.asarray((y,z));r0=radial(P,q,np.asarray((.0,1.)),True)
        r1=radial(A,q,np.asarray((.0,1.)),True)
        assert r0 and r1 and r0>r1+.28,(name,r0,r1)
    return diam,float(radius.min())
def real_labeled_stitches(Q):
    N=[]
    for k,a in (("L",-1),("R",1)):
        g=Q[f"Mat_true_woven_binding_stitch_{k}"]
        for x in np.linspace(-306.9,310.32,124):
            S=sec(g,x)
            assert len(S)>14
            span=S[:,:,1].max()-S[:,:,1].min()
            assert .36<span<.53,(x,span)
            N.append(float(span))
    return N

def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,g,t in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==23,(len(mesh),len(D))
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
    flat,weld=layer_proof(Q);f,o,p=docking(Q);lead,r=tracing(Q);stit=real_labeled_stitches(Q)
    W=np.concatenate([v for v,t in Q.values()])
    result=dict(asset=ASSET,format=mode,objects=A,mat_and_open_connector_proof=
       dict(world_size_mm=np.ptp(W,axis=0).tolist(),actual_flat_matte_layer_columns=len(flat),
        actual_flat_zone_thickness_mm=[float(flat[:,0].min()),float(flat[:,0].max())],actual_seam_weld_sections=len(weld),
        continuous_cloth_lower_core_contact_mm=[float(flat[:,1].min()),float(flat[:,1].max())],
        continuous_cloth_upper_core_contact_mm=[float(flat[:,2].min()),float(flat[:,2].max())],
        actual_separate_top_cloth_stitch_sections=len(stit),actual_cable_radial_probe_count=len(lead),
        actual_cable_diameter_mm=[min(lead),max(lead)],authored_flex_path_minimum_centerline_radius_mm=r,
        actual_connector_radial_seating_probes=len(f),true_connector_radial_clearance_mm=[min(f),max(f)],
        genuine_control_case_aperture_samples=len(o),true_pod_interior_shell_sections=len(p),
        scope="Digital geometry only: no sleep tracking, measurements, installation or electronics claim."),blender=bpy.app.version_string)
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













def stage_use(props):
    P=woven("Stage only / browned oak continuous bed platform margin",(.141,.092,.061),.663,.0,"wood")
    B=woven("Stage only / crumbly oat and plum mattress edge",(.278,.218,.181),.879,.32,"linen")
    Q=woven("Stage only / warm carbon green mattress ticking",(.173,.190,.154),.879,.21,"linen")
    # Cutaway mattress is half in depth so the product remains legible.
    y=-197.25
    props.append(obj("Stage only / static bed platform detail",oval((-16.23,-88.29,-22.42),(419.92,224.21,22.4),.217,n=172),[P]))
    props.append(obj("Stage only / clean-cut mattress segment",oval((-14.74,y,46.17),(389.6,174.6,37.91),.207,n=183),[B]))
    props.append(obj("Stage only / softly contrasting partial sheet",oval((-18.84,y-8.27,87.11),(387.3,165.7,4.43),.216,n=157),[Q]))
    props.append(obj("Stage only / raised cloth seam at cutaway mattress margin",oval((-12.9,-34.8,33.33),(359.4,6.8,2.71),.25,n=121),[Q]))
def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];props=[]
    floor=-.00019
    if view=="use":stage_use(props);floor=-.054
    if view=="layers":
        for o in parts:
            pre=o.name.split(".")[0]
            if pre.startswith(("Mat_upper","Mat_true_woven","Mat_original_")):o.location.z=.0355
            elif pre.startswith("Mat_internal_"):o.location.z=.0154
    if view=="port":
        # Temporarily hide the mating components without modifying delivery.
        for o in parts:
            if o.name.startswith(("Lead_solid_visual_connector","Lead_pod_preserved_","Lead_continuous_laid_")):o.hide_render=True
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=12.,location=(0.,0.,floor))
    stage_m=bpy.data.materials.new("Stage only / dry chocolate plum backdrop")
    stage_m.diffuse_color=(.034,.022,.026,1.);stage_m.use_nodes=True
    n=stage_m.node_tree.nodes;l=stage_m.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.034,.023,.026,1.);p.inputs["Roughness"].default_value=.856
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=698.;b.inputs["Strength"].default_value=.132;b.inputs["Distance"].default_value=.000118
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage_m)
    lamps=(
        ("Broad near raking window for cloth details",(-.023,-.705,.579),113.,.31,.723,(1.,.938,.852)),
        ("Warm connector edge backlight",(.683,.49,.634),115.,.33,.61,(1.,.842,.731)),
        ("Faint cooler oak shadow bounce",(.469,-.512,.460),29.,.382,.44,(.901,.939,1.)),
        ("Low side indirection for the woven edge",(-.466,.37,.159),17.,.319,.265,(1.,.874,.813)),
    )
    target=(.075,.012,.019)
    for name,(x,y,z),e,w,h,col in lamps:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,y,z);aim(o,target)
    w=bpy.data.worlds.new("Stage only / quiet aubergine home ambience");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.445,.367,.377,1.);p.inputs["Strength"].default_value=.099
    d=bpy.data.cameras.new("Night Fern / actual thin mat and opened capsule");d.type="ORTHO";d.clip_start=.001;d.clip_end=13.
    o=bpy.data.objects.new("Night Fern / actual thin mat and opened capsule",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(.726,-1.04,.727);aim(o,(.057,.017,.026));framed(o,parts,aspect)
    elif view=="use":
        o.location=(.779,-1.01,.561);aim(o,(.033,-.057,.034));framed(o,parts+props,aspect)
    elif view=="layers":
        o.location=(.735,-.885,.642);aim(o,(.065,.062,.022));framed(o,parts,aspect)
    elif view=="detail":
        o.location=(.366,-.573,.163);aim(o,(.324,-.015,.014));d.ortho_scale=.282
    elif view=="side":
        o.location=(.721,-.758,.264);aim(o,(.076,.052,.010));framed(o,parts,aspect)
    else:
        o.location=(.241,-.246,.159);aim(o,(.486,.065,.016));d.ortho_scale=.175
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
    p.add_argument("view",choices=("hero","detail","use","layers","side","port"),nargs="?")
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
