"""H258 Juniper Glide: original rigid-trough two-handle sock donning aid.
Functional references (no copied tooling, contours or marks):
https://royalmedsolutions.com/product/sock-aid/
https://www.performancehealth.com/sock-stocking-aid-built-up-foam-handles
The authored dressing shell, two eyelets, two reach cords and two built-up
grips are editable. Sock and abstract insertion gauge are only photographic
and geometric witnesses. Not a medical, force rating, or compatibility claim.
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

ASSET="H258";STEM="h258_juniper_glide_rigid_sock_aid";M=.001;TAU=math.tau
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
def roundx(P,N=112,loop=False):
    a=np.arange(N)*TAU/N;v=[];f=[]
    for x,r in P:
        y,z=(r,r) if np.isscalar(r) else r
        v.extend(stack(x+0.*a,y*np.cos(a),z*np.sin(a)))
    for j in range(len(P) if loop else len(P)-1):f+=rows(j*N,((j+1)%len(P))*N,N)
    if not loop:
        f.extend((tuple(range(N)),tuple(range(len(v)-1,len(v)-1-N,-1))))
    return data(v,f)

ANCHX=59.65;ANCHZ=49.52;GRIPX=120.7;GRIPZ=14.70
MATS={
 "shell":("Juniper Glide / soft roasted oat satin molded HDPE",(.364,.339,.232),.567,.0,"shell"),
 "eye":("Juniper Glide / subtle warm olive molded eyelet parts",(.219,.266,.194),.552,.0,"edge"),
 "cord":("Juniper Glide / quiet juniper-green braided reach cord",(.107,.193,.159),.784,.18,"linen"),
 "cap":("Juniper Glide / smoked bronze crimp ferrule",(.299,.196,.102),.429,.0,"brass"),
 "grip":("Juniper Glide / warm soot graphite cushion grips",(.108,.085,.072),.763,.0,"rubber"),
 "pad":("Juniper Glide / inset aromatic charcoal traction pad",(.146,.118,.097),.657,.0,"rubber"),
}
S0=np.asarray((
(-107.3,51.3,56.1,5.21,1.478),(-105.1,52.4,56.72,4.82,1.506),(-98.2,54.18,57.08,4.03,1.531),
 (-85.9,54.72,56.31,3.46,1.532),(-72.8,54.31,54.04,2.52,1.517),(-58.,53.71,50.68,1.64,1.501),
 (-43.,53.02,47.79,1.14,1.479),(-25.9,52.06,45.23,.74,1.466),(-5.2,51.16,43.12,.72,1.455),
 (16.7,50.22,39.49,1.04,1.444),(37.8,48.84,35.30,2.16,1.421),(56.8,47.22,31.69,4.70,1.397),
 (73.4,45.6,28.86,8.27,1.36),(87.4,43.13,23.61,12.86,1.292),(99.3,39.38,18.29,18.61,1.247),
 (107.5,35.31,14.43,23.13,1.209),(110.67,33.78,12.35,25.31,1.190)))
def conf(y):
    return [cubic(y,S0[:,0],S0[:,k]) for k in range(1,5)]
def scoops(y,u):
    y,u=np.broadcast_arrays(y,u);W,H,B,A=conf(y);p=A*u
    x=W*np.sin(p)
    x+=1.16*np.exp(-((y+62.)/13.)**2)*np.sin(p)*S((abs(u)-.67)/.33)
    z=B+H*(1.-np.cos(p))+.47*np.cos(p)*np.exp(-((y+83.)/14.8)**2)
    X=stack(x,y,z)
    dx=W*np.cos(p);dz=H*np.sin(p)
    N=unit(stack(-dz,0.*u,dx))
    t=2.94+.43*S((abs(u)-.71)/.29)+.43*S((abs(y+1.73)-94.)/17.)
    return X,N,t

def shell():
    y=np.unique(np.r_[np.linspace(S0[0,0],S0[-1,0],205),S0[:,0]])
    u=np.linspace(-1.,1.,113);Y,U=np.meshgrid(y,u,indexing="ij")
    P,N,t=scoops(Y,U);T=t[:,:,None];I=P.reshape((-1,3));O=(P-N*T).reshape((-1,3));m=len(u);n=len(y);k=len(I)
    F=[];V=np.vstack((I,O)).tolist();uv=stack((U.reshape(-1)+1.)*.5,(Y.reshape(-1)+107.3)/217.97)
    UV=np.vstack((uv,uv)).tolist()
    for a in range(n-1):
        for b in range(m-1):
            j=a*m+b;Q=(j,j+1,j+1+m,j+m)
            F.extend((Q,tuple(k+x for x in Q[::-1])))
    J=[i for i in range(m-1,-1,-1)]+[i*m for i in range(1,n)]+[(n-1)*m+i for i in range(1,m)]+[i*m+m-1 for i in range(n-2,0,-1)]
    W=[J];Z=[]
    # Outward tangent gives a real rounded bead on the entire shell perimeter.
    for j in J:
        a,b=divmod(j,m);d=np.zeros(3)
        if a==0:d+=unit(P[0,b]-P[1,b])
        if a==n-1:d+=unit(P[-1,b]-P[-2,b])
        if b==0:d+=unit(P[a,0]-P[a,1])
        if b==m-1:d+=unit(P[a,-1]-P[a,-2])
        d=unit(d);e=N[a,b];d=unit(d-e*float(e@d));Z.append(d)
    for a in np.arange(1,10)*np.pi/10.:
        w=[]
        for i,j in enumerate(J):
            l,s=divmod(j,m);r=.5*t[l,s]
            p=.5*(I[j]+O[j])+r*(N[l,s]*math.cos(a)+Z[i]*math.sin(a))
            w.append(len(V));V.append(p);UV.append(tuple(uv[j]))
        W.append(w)
    W.append([j+k for j in J])
    for a,b in zip(W,W[1:]):
        for i in range(len(J)):
            j=(i+1)%len(J);F.append((a[i],a[j],b[j],b[i]))
    v,f=data(V,F)
    return v,f,np.asarray(UV)

def local(G,Q,K=None):
    v,f=G[:2]
    if K is not None:v=v@np.asarray(K).T
    v,f=data(v+np.asarray(Q),f)
    return (v,f,G[2]) if len(G)>2 else (v,f,stack(v[:,0]/97.+.5,v[:,1]/152.+.5))
YAX=((0.,1.,0.),(1.,0.,0.),(0.,0.,1.))
def along_y(P,Q,closed=False):
    return local(roundx(P,112,closed),Q,YAX)
def anchor(x):
    q=((-94.3,4.65),(-94.3,(8.49,7.65)),(-94.02,(9.3,8.14)),(-93.56,(9.91,8.41)),
       (-92.85,(10.18,8.65)),(-88.35,(10.19,8.65)),(-87.45,(9.94,8.37)),(-87.02,(9.48,8.05)),
       (-86.87,(8.47,7.64)),(-86.87,4.62),(-87.21,4.31),(-87.65,4.13),(-88.44,4.092),
       (-92.94,4.092),(-93.58,4.14),(-94.02,4.31))
    return along_y(q,(x,0.,ANCHZ),True)
def stopper(x):
    p=((-86.77,2.58),(-86.77,5.17),(-86.60,5.60),(-86.21,5.86),(-85.79,5.92),(-82.96,5.86),
       (-82.21,5.52),(-81.54,4.98),(-81.32,3.32),(-81.32,2.25),(-82.43,2.42),(-85.91,2.55))
    return along_y(p,(x,0.,ANCHZ),True)
def handle(x):
    p=((-524.5,3.04),(-524.5,9.64),(-524.1,10.95),(-523.48,12.01),(-521.34,12.89),
        (-517.96,13.32),(-513.44,13.55),(-503.43,13.22),(-490.45,12.98),(-476.57,13.18),
        (-462.93,13.82),(-450.71,14.53),(-445.42,14.17),(-441.90,13.63),(-439.67,12.43),
        (-438.49,10.34),(-438.11,8.76),(-438.11,3.01),(-439.65,2.78),(-442.,2.70),
        (-520.5,2.70),(-523.37,2.85))
    return along_y(p,(x,0.,GRIPZ),True)
def end_cap(x):
    p=((-533.06,1.44),(-532.76,2.19),(-531.81,2.75),(-530.84,3.82),(-530.02,4.55),
       (-528.12,4.81),(-525.00,4.77),(-524.72,4.53),(-524.64,3.84),(-524.64,2.64),
       (-525.58,2.47),(-531.37,2.48))
    return along_y(p,(x,0.,GRIPZ),True)
def bez(P,n):
    s=np.arange(n)[:,None]/n;u=1.-s;P=np.asarray(P)
    return u**3*P[0]+3*u*u*s*P[1]+3*u*s*s*P[2]+s**3*P[3]
def rope_axis(si):
    C=np.asarray(((ANCHX,-82.6,ANCHZ),(ANCHX,-91.,ANCHZ),(ANCHX,-102.5,ANCHZ),(ANCHX,-111.93,ANCHZ),
      (ANCHX,-128.9,ANCHZ),(70.1,-152.7,32.96),(77.5,-174.6,15.8),
      (87.53,-196.76,5.19),(127.2,-209.83,4.68),(161.55,-218.23,4.72),
      (193.66,-226.08,4.68),(204.61,-260.26,4.70),(190.30,-283.39,4.80),
      (175.9,-306.39,4.79),(135.42,-298.06,5.28),(111.15,-315.32,6.15),
      (90.9,-329.72,7.00),(88.81,-357.06,9.28),(105.45,-385.89,10.74),
      (119.43,-410.31,12.13),(GRIPX,-423.06,GRIPZ),(GRIPX,-439.23,GRIPZ),
      (GRIPX,-462.43,GRIPZ),(GRIPX,-503.83,GRIPZ),(GRIPX,-531.22,GRIPZ)))
    C[:,0]*=si
    return np.vstack([bez(C[i:i+4],n) for i,n in zip(range(0,len(C)-1,3),(117,109,127,120,106,108,126,127))]+[C[-1:]])
def rope(si):
    P=rope_axis(si);A=unit(np.gradient(P,axis=0));N0=unit(np.cross(A,np.asarray((.749,.062,.745))));N1=unit(np.cross(A,N0))
    s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];angle=np.arange(56)*TAU/56.;n=len(angle)
    r=2.215*(1.+.034*np.cos(4.*angle[None,:]-s[:,None]*.88)+.016*np.sin(8.*angle[None,:]+s[:,None]*1.61))
    end=np.minimum(s,s[-1]-s);r-=.48*(1.-S(end/.81))[:,None]
    V=P[:,None,:]+r[:,:,None]*(np.cos(angle)[None,:,None]*N0[:,None,:]+np.sin(angle)[None,:,None]*N1[:,None,:])
    F=[]
    for i in range(len(P)-1):F+=rows(i*n,(i+1)*n,n)
    F.extend((tuple(range(n)),tuple(range(V.size//3-1,V.size//3-1-n,-1))))
    v,f=data(V.reshape((-1,3)),F)
    return v,f,stack(np.tile(angle/TAU,len(P)),np.repeat(s/89.,n))
def pad():
    # One shallow exterior elastomer field at the sock grip zone. The metal
    # free molded trough remains continuous and smooth on the foot side.
    u=np.linspace(-.401,.401,101);y=np.linspace(36.1,73.5,112);Y,U=np.meshgrid(y,u,indexing="ij")
    X,N,t=scoops(Y,U);m=len(u);n=len(y);j=m*n
    E=2.0+.6*S((1.-abs(U/.401))/.15)*S((1.-abs((Y-54.8)/18.7))/.15)
    P=X-N*t[:,:,None]
    A=np.vstack(((P+N*.26).reshape((-1,3)),(P-N*E[:,:,None]).reshape((-1,3))));F=[]
    for n0 in range(n-1):
        for k in range(m-1):
            p=n0*m+k;a=(p,p+1,p+1+m,p+m);F.extend((a,tuple(j+q for q in a[::-1])))
    e=list(range(m-1,-1,-1))+[i*m for i in range(1,n)]+[(n-1)*m+i for i in range(1,m)]+[i*m+m-1 for i in range(n-2,0,-1)]
    F.extend((p,q,q+j,p+j) for p,q in zip(e,e[1:]+e[:1]))
    v,f=data(A,F);return v,f,stack(v[:,0]/47.,v[:,1]/68.)
def design():
    yield "Molded_rigid_U_trough_true_rounded_open_shell","shell",shell(),None
    yield "Inlaid_non_slip_underbody_sock_traction_pad","pad",pad(),None
    for si,n in ((-1,"Left"),(1,"Right")):
        yield n+"_Molded_true_rope_eyelet","eye",anchor(si*ANCHX),None
        yield n+"_Anchor_terminal_true_bored_stop","cap",stopper(si*ANCHX),None
        yield n+"_Continuous_braided_rope","cord",rope(si),None
        yield n+"_Built_up_foam_handle_through_bore","grip",handle(si*GRIPX),None
        yield n+"_Cushion_grip_terminal_retainer","cap",end_cap(si*GRIPX),None

def gauge():
    # Rigid abstract test gauge, not a human foot or medical fitting
    # standard: represents a tapered inserted volume in this one illustration.
    Q=((-116.,33.5,36.51,14.7),(-111.2,34.96,35.91,16.36),(-103.8,35.82,33.98,17.06),
       (-92.3,36.48,32.90,16.85),(-74.9,37.3,31.0,15.68),(-55.82,38.19,29.72,14.89),
       (-34.0,38.60,29.03,14.57),(-11.6,37.81,29.51,14.23),(9.22,36.12,30.01,13.91),
       (28.0,34.86,31.11,13.26),(48.2,32.50,33.11,12.29),(67.2,29.93,34.82,10.78),
       (83.64,26.71,37.81,10.16),(95.48,22.68,40.11,9.29),(101.1,15.82,41.31,8.59),
       (104.6,9.4,42.01,6.46),(106.1,3.36,42.5,3.01))
    a=np.arange(144)*TAU/144.;n=len(a)
    ys=np.unique(np.r_[np.linspace(Q[0][0],Q[-1][0],154),np.asarray(Q)[:,0]])
    P=np.asarray(Q);W= cubic(ys,P[:,0],P[:,1]);Z=cubic(ys,P[:,0],P[:,2]);R=cubic(ys,P[:,0],P[:,3])
    V=[];F=[]
    for y,w,z,r in zip(ys,W,Z,R):V.extend(stack(w*np.cos(a),y+0.*a,z+r*np.sin(a)))
    for i in range(len(ys)-1):F+=rows(i*n,(i+1)*n,n)
    F.extend((tuple(range(n)),tuple(range(len(V)-1,len(V)-1-n,-1))))
    v,f=data(V,F);return v,f,stack(v[:,0]/96.,v[:,1]/213.)

def soft_witness_sock():
    Y=np.r_[np.linspace(-37.6,110.65,205),np.linspace(110.75,126.9,53)]
    n0=120;n1=93;U=np.linspace(-1.,1.,n0);V=np.linspace(0.,1.,n1+2)[1:-1]
    P0=[]
    for yy in Y:
        yy0=min(yy,110.669)
        P,N,t=scoops(yy0,U)
        rr=2.25 + .24*np.sin(U*9.3+yy*.031) + .18*np.sin(U*20.3-yy*.13)
        P=P-N*(t+rr)[:,None]
        # The emerging toe cuff has curved side relief, not a cloth chord
        # piercing the rolled polymer lip as the U becomes shallow.
        toe=float(S((yy0-76.0)/22.4))
        P[:,0]+=toe*5.1*np.sign(U)*S((abs(U)-.68)/.32)
        L=P[0];R=P[-1];top=R[None,:]*(1.-V[:,None])+L[None,:]*V[:,None]
        top[:,2]+=5.3+3.6*toe+12.28*np.sin(V*np.pi)**1.17
        # Seamless wrapped cylinder around the tool's shape. The sole and cuff
        # have 3D thickness, whereas most woven variation resides in the map.
        top[:,1]=yy0;A=np.vstack((P,top));A[:,1]=yy
        if yy>110.65:
            u=(yy-110.65)/(126.9-110.65)
            mid=np.array((.00,yy,27.81+5.36*S(u)))
            A=mid+(A-mid)*max(.11,1.-S(u))
        P0.append(A)
    K=np.asarray(P0);n=len(Y);m=K.shape[1];R=[]
    for P in K:
        c=.5*(P[:,[0,2]].min(axis=0)+P[:,[0,2]].max(axis=0));v=unit(P[:,[0,2]]-c)
        R.append(stack(v[:,0],0.*v[:,0],v[:,1]))
    D=np.asarray(R);t=.95
    V=np.vstack((K.reshape((-1,3)),(K-D*t).reshape((-1,3))))
    F=[];ww=[];j0=n*m
    for i in range(n-1):
        q=rows(i*m,(i+1)*m,m)
        F.extend(q);F.extend(tuple(j0+x for x in p[::-1]) for p in q)
        ww.extend([1 if Y[i]<-28.62 else 0]*(2*m))
    for i in range(m):
        j=(i+1)%m;F.append((i,j,j+j0,i+j0));ww.append(1)
    F.extend((tuple(range((n-1)*m,n*m)),tuple(range(2*n*m-1,(2*n-1)*m-1,-1))));ww.extend((0,0))
    v,f=data(V,F);U=stack(np.tile(np.arange(m)/m,2*n),np.tile(np.repeat((Y-Y[0])/170.,m),2))
    return (v,f,U),ww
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
    u=a.uv_layers.new(name="Juniper Glide / axial braid and rounded shell UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Rigid non-flexing trough, two modeled braid cords and ergonomic built-up handles. Sock and fit envelope are stage only."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        m=[mats[k]]
        o=obj(name,g,m,ids)
        if name.startswith("Molded_rigid"):o["construction"]="Single closed solid-wall thermoplastic trough with eased and rounded open sides."
        if name.endswith("_Continuous_braided_rope"):o["construction"]="Continuous shaped cord and true passage within the eye and handle."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H258 BUILD COMPLETE",out,flush=True)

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

def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,_,_ in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==12
    Q={};A={}
    for o in mesh:
        n=o.name.split(".")[0];k=D[n];v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        q=topology(v,f);r=normals(v,f);vol0=vol(v,f)
        assert q==r==0 and vol0>35. and np.isfinite(v).all(),(n,q,r,vol0)
        assert o.data.uv_layers and len(o.data.materials)==1
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(p.vertices) for p in o.data.loop_triangles];P=v[np.asarray(t)]
        else:P=triangles(v,f)
        Q[n]=(v,P);A[n]=dict(vertices=len(v),faces=len(f),non_two_incident_edges=q,reversed_local_edges=r,
           volume_mm3=vol0,dimensions_mm=np.ptp(v,axis=0).tolist(),material=k)
    result=dict(asset=ASSET,format=mode,objects=A,sock_opening_and_pull_fit=check(Q),blender=bpy.app.version_string)
    raw=json.dumps(result,indent=2,allow_nan=False);fp=out/f"audit-{mode}.json"
    if not fp.exists():fp.write_text(raw+"\n",encoding="utf8")
    print("H258 AUDIT PASS",mode,raw,flush=True)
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
    if view=="use":
        tan=woven("Stage only / warm brick rib-knit tube sock",(.326,.111,.075),.804,.22,"shirt")
        cuff=woven("Stage only / darker cinnamon elastic cuff",(.180,.066,.052),.832,.22,"shirt")
        g,I=soft_witness_sock();props.append(obj("Stage only / real sock opening supported by trough",g,[tan,cuff],I))
    if view=="fit":
        m=woven("Stage only / gray sage abstract fitting volume, not a person",(.152,.263,.239),.602,.05,"edge")
        props.append(obj("Stage only / dimensioned tapered insertion form",gauge(),[m]))
    if view=="underside":
        for o in parts:
            o.rotation_euler.x+=math.pi
            a=np.asarray(tuple(o.location));o.location=Vector(tuple(a*np.array((1.,-1.,-1.))))
    bpy.context.view_layer.update()
    z=min((o.matrix_world@v.co).z for o in parts+props for v in o.data.vertices)
    bpy.ops.mesh.primitive_plane_add(size=4.8,location=(0.,0.,z-.00021))
    st=bpy.data.materials.new("Stage only / soft charcoal umber storage floor")
    st.diffuse_color=(.025,.018,.021,1.);st.use_nodes=True
    N=st.node_tree.nodes;L=st.node_tree.links;p=N["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.033,.023,.027,1.);p.inputs["Roughness"].default_value=.93
    a=N.new("ShaderNodeTexNoise");b=N.new("ShaderNodeBump");c=N.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=1330.;b.inputs["Strength"].default_value=.122;b.inputs["Distance"].default_value=.00015
    L.new(c.outputs["Object"],a.inputs["Vector"]);L.new(a.outputs["Fac"],b.inputs["Height"])
    L.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(st)
    lights=(
        ("Low warm shell wall window",(-.296,-.223,.396),25.8,.177,.306,(1.,.931,.831)),
        ("Soft slender pulled cords rim",(.298,-.351,.427),25.3,.143,.367,(1.,.891,.769)),
        ("Natural contour fill",(.199,.141,.287),8.4,.122,.238,(.894,.949,1.)),
        ("Subtle pad-and-rim underside return",(-.162,.132,.234),6.82,.128,.247,(1.,.930,.827)),
    )
    q=(0.,.155,.018) if view=="underside" else ((0.,-.47,.014) if view=="handles" else (0.,-.093,.017))
    for name,(x,y,z0),e,w,h,col in lights:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,-y if view=="underside" else y,z0);aim(o,q)
    world=bpy.data.worlds.new("Stage only / soft warm floor return");world.use_nodes=True;s.world=world
    p=world.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.418,.389,.400,1.);p.inputs["Strength"].default_value=.102
    d=bpy.data.cameras.new("Juniper Glide / dressing aid portrait");d.type="ORTHO";d.clip_start=.002;d.clip_end=9.
    o=bpy.data.objects.new("Juniper Glide / dressing aid portrait",d);s.collection.objects.link(o);s.camera=o
    if view=="hero":
        o.location=(.342,-.731,.629);aim(o,(0.,-.197,.011));framed(o,parts,size)
    elif view=="use":
        o.location=(.356,-.588,.683);aim(o,(0.,-.194,.022));framed(o,parts+props,size)
    elif view=="fit":
        C=np.array((0.,-.012,.030));o.location=Vector(tuple(C+(.226,-.307,.263)));aim(o,C)
        d.ortho_scale=.364
    elif view=="underside":
        C=np.array((0.,.008,-.018));o.location=Vector(tuple(C+(-.257,-.103,.344)));aim(o,C)
        d.ortho_scale=.327
    elif view=="handles":
        C=np.array((0.,-.482,.024));o.location=Vector(tuple(C+(.168,-.241,.218)));aim(o,C)
        d.ortho_scale=.368
    else:
        C=np.array((0.,-.041,.028));o.location=Vector(tuple(C+(-.217,-.243,.217)));aim(o,C)
        d.ortho_scale=.306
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
    print("H258 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","underside","use","fit","handles"),nargs="?")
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
