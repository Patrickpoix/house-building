"""H253 Hearth Rail: original pull-out folding-trouser rack.
Functional references only; geometry, dimensions, materials and branding are original:
https://www.ikea.com/us/en/p/komplement-pull-out-pants-hanger-white-00446534/
https://catalog.hettich.com/Further_Products/Cabinet_Interior_2023/en_DE/catalogs/Cabinet_Interior_2023_en_DE/pdf/complete.pdf#page=84
Twin three-stage rails, purpose-made soft transverse bars and a timber front
with a real finger passage. Cabinet and trousers exist only in photographs.
Kinematics and envelope are modeled, not a load or soft-close certification.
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

ASSET="H253";STEM="h253_hearth_rail_pull_out_trouser_rack";M=.001;TAU=math.tau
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
def outline(x0,x1,z,r,left,right):
    u=[];n=[]
    def line(a,b,norm,k,first=False,last=True):
        p=np.linspace(a,b,k);p=p[0 if first else 1:None if last else -1]
        u.extend(p);n.extend([norm]*len(p))
    def arc(x,y,a,b,k,last=True):
        t=np.linspace(a,b,k)[1:None if last else -1]
        p=stack(np.cos(t),np.sin(t));n.extend(p);u.extend(p*r+np.asarray((x,y)))
    a=x0+(r if left else 0.);b=x1-(r if right else 0.)
    line((a,-z),(b,-z),(0.,-1.),149,True)
    if right:
        arc(b,-z+r,-np.pi/2.,0.,37);line((x1,-z+r),(x1,z-r),(1.,0.),70)
        arc(b,z-r,0.,np.pi/2.,37)
    else:
        line((x1,-z),(x1,z),(0.,0.),89);n[-1]=(0.,1.)
    line((b,z),(a,z),(0.,1.),149)
    if left:
        arc(a,z-r,np.pi/2.,np.pi,37);line((x0,z-r),(x0,-z+r),(-1.,0.),70)
        arc(a,-z+r,np.pi,1.5*np.pi,37,False)
    else:
        line((x0,z),(x0,-z),(0.,0.),89,False,False)
    return np.asarray(u),np.asarray(n)

def ne_norm(x):return np.linalg.norm(x,axis=1,keepdims=True)

def perforated(bounds,centers,radii,h,r,face,edge,lip):
    # One welded closed skin. Cell borders are only temporary constructions;
    # no internal walls or coincident face strips are retained.
    v=[];f=[];db={}
    L=lambda ys:face*ys
    edges=[bounds[0]]+[float(.5*(a+b)) for a,b in zip(centers,centers[1:])]+[bounds[1]]
    for k,(cx,rp) in enumerate(zip(centers,radii)):
        x0=edges[k];x1=edges[k+1];left=k==0;right=k==len(centers)-1
        Q,N=outline(x0,x1,h,r,left,right)
        axis=unit(Q-np.asarray((cx,0.)))
        seam0=abs(Q[:,0]-x0)<1.e-7 if not left else np.zeros(len(Q),bool)
        seam1=abs(Q[:,0]-x1)<1.e-7 if not right else np.zeros(len(Q),bool)
        rr=np.broadcast_to(rp,(2,))
        S0=axis/ne_norm(axis/rr);J0=unit(S0/(rr*rr))
        inner=lambda d:np.array((cx,0.))+S0+J0*d
        outer=lambda d:Q-N*d
        P=[(-face,inner(lip)),(L(-.979),inner(.73*lip)),(L(-.937),inner(.511*lip)),
           (L(-.87),inner(.242*lip)),(L(-.777),inner(.082*lip)),(L(-.651),inner(0.)),
           (L(-.36),inner(0.)),(L(-.091),inner(0.)),(L(.224),inner(0.)),(L(.512),inner(0.)),
           (L(.651),inner(0.)),(L(.777),inner(.082*lip)),(L(.87),inner(.242*lip)),(L(.937),inner(.511*lip)),
           (L(.979),inner(.73*lip)),(face,inner(lip))]
        B=[(face,inner(lip)*(1.-u)+u*outer(edge)) for u in (.16,.38,.61,.82,.94)]
        E=[(face,outer(edge)),(L(.972),outer(edge*.67)),(L(.919),outer(edge*.37)),
           (L(.837),outer(edge*.15)),(L(.731),outer(0.)),(L(.313),outer(0.)),(L(-.313),outer(0.)),
           (L(-.731),outer(0.)),(L(-.837),outer(edge*.15)),(L(-.919),outer(edge*.37)),
           (L(-.972),outer(edge*.67)),(-face,outer(edge))]
        F=[(-face,inner(lip)*(1.-u)+u*outer(edge)) for u in (.94,.82,.61,.38,.16)]
        G=P+B+E+F;tab=[]
        for y,w in G:
            nn=[]
            for x,z in w:
                a=(round(float(x),8),round(float(y),8),round(float(z),8))
                if a not in db:db[a]=len(v);v.append((x,y,z))
                nn.append(db[a])
            tab.append(nn)
        m=len(Q);start=len(P)+len(B)
        for j in range(len(tab)):
            a=tab[j];b=tab[(j+1)%len(tab)]
            for i in range(m):
                t=(i+1)%m
                if start<=j<start+len(E)-1 and ((seam0[i] and seam0[t]) or (seam1[i] and seam1[t])):continue
                f.append((a[i],b[i],b[t],a[t]))
    V,F=data(v,f);return V,F,stack(V[:,2]/122.+.5,V[:,0]/311.+.5)


YB=np.linspace(-162.,150.,7);ZB=5.65;CHEEK=232.15;CAB=265.98
MID=200.;FIN=390.;B1=(-190.,222.);B2=(-193.,214.);B3=(-204.,212.)
MATS={
    "wood":("Hearth Rail / warm satin straight-grain oak",(.322,.181,.088),.55,.0,"wood"),
    "steel":("Hearth Rail / dark cocoa rolled housing",(.110,.082,.065),.495,.0,"metal"),
    "brass":("Hearth Rail / satin golden bronze slide and bar ends",(.337,.216,.132),.387,.0,"brass"),
    "inner":("Hearth Rail / aged bronze inner member",(.234,.137,.078),.43,.0,"brass"),
    "poly":("Hearth Rail / warm black dry glide",(.066,.053,.046),.74,.0,"edge"),
    "rubber":("Hearth Rail / warm umber non-slip sleeves",(.141,.107,.089),.69,.0,"rubber"),
    "pin":("Hearth Rail / steel trim and pins",(.243,.225,.203),.46,.0,"metal"),
}
def curve_poly(P,r=.43):
    C=np.asarray(P,float);V=[]
    for i,p in enumerate(C):
        u=C[i-1]-p;v=C[(i+1)%len(C)]-p
        a=p+u*min(.31,r/np.linalg.norm(u));b=p+v*min(.31,r/np.linalg.norm(v))
        t=np.linspace(0.,1.,11)[:,None]
        V.extend((1.-t)**2*a+2.*t*(1.-t)*p+t*t*b)
    return np.asarray(V)
def cross2(a,b):
    return a[...,0]*b[...,1]-a[...,1]*b[...,0]
def ears(P):
    d=.5*float(cross2(P,np.roll(P,-1,axis=0)).sum())
    I=list(range(len(P))) if d>0 else list(range(len(P)-1,-1,-1));F=[]
    m=0
    while len(I)>3:
        accept=False
        for i in range(len(I)):
            a,b,c=I[i-1],I[i],I[(i+1)%len(I)];A=P[a];B=P[b];C=P[c]
            if cross2(B-A,C-A)<1.e-10:continue
            K=np.asarray([k for k in I if k not in (a,b,c)])
            if len(K):
                Q=P[K]
                if np.any(((cross2(B-A,Q-A)>=-1.e-10)&(cross2(C-B,Q-B)>=-1.e-10)&(cross2(A-C,Q-C)>=-1.e-10))):continue
            F.append((a,b,c));del I[i];accept=True;break
        m+=1
        if not accept or m>len(P):raise ValueError("Can't triangulate section")
    F.append(tuple(I));return F
def sweep(P,a,b):
    C=np.asarray(P);v=np.vstack((stack(C[:,0],a+0.*C[:,0],C[:,1]),stack(C[:,0],b+0.*C[:,0],C[:,1])))
    n=len(C);f=rows(0,n,n);cap=ears(C)
    f.extend(cap);f.extend(tuple(n+i for i in u[::-1]) for u in cap)
    v,f=data(v,f);return v,f
def profiles(xa,xb,ix,top,t):
    return ((xa,-top),(xb,-top),(xb,top),(xa,top),(xa,top-t),(ix,top-t),(ix,t-top),(xa,t-top))
def rect(x0,x1,z0,z1,r=.55):
    return curve_poly(((x0,z0),(x1,z0),(x1,z1),(x0,z1)),r)
def box(xa,xb,ya,yb,za,zb,r=.75):
    return sweep(rect(xa,xb,za,zb,r),ya,yb)
def asset_mesh(G,K=None,C=None):
    v,f=G
    if K is not None:v=v@np.asarray(K).T
    if C is not None:v=v+np.asarray(C)
    v,f=data(v,f)
    return v,f,stack((v[:,2]+78.)/121.+v[:,1]/1000.,v[:,1]/231.+v[:,0]/147.)
def roundx(P,N=112,loop=False):
    a=np.arange(N)*TAU/N;v=[];f=[]
    for x,r in P:
        y,z=(r,r) if np.isscalar(r) else r
        v.extend(stack(x+0.*a,y*np.cos(a),z*np.sin(a)))
    for j in range(len(P) if loop else len(P)-1):f+=rows(j*N,((j+1)%len(P))*N,N)
    if not loop:
        f.extend((tuple(range(N)),tuple(range(len(v)-1,len(v)-1-N,-1))))
    return data(v,f)
def xyz_slot(bounds,c,r,h,edge,th,bevel,lip,K,Q):
    v,f,u=perforated(bounds,np.asarray(c),np.asarray(r),h,edge,th,bevel,lip)
    v,f=data(v@np.asarray(K).T+np.asarray(Q),f)
    return v,f,u
def design():
    I=((1,0,0),(0,1,0),(0,0,1));L=((0,1,0),(1,0,0),(0,0,1))
    for si,tag in ((-1,"Left"),(1,"Right")):
        K=np.diag((si,1,1))
        def g(G):return asset_mesh(G,K)
        yield tag+"_Fixed_outer_roll_formed_channel","steel",g(sweep(curve_poly(profiles(241.50,263.30,260.73,17.50,2.57),.54),*B1)),None
        yield tag+"_Mid_telescope_channel","brass",g(sweep(curve_poly(profiles(245.55,259.87,257.35,13.59,2.49),.53),*B2)),None
        yield tag+"_Rack_inner_rectangular_guide","inner",g(sweep(rect(241.34,255.76,-9.90,9.90,.78),*B3)),None
        # Separate dry-glide wear strips, placed clear of the stop envelopes.
        fixed=concat([box(x0,x1,-179.,210.,sgn*14.44-.45,sgn*14.44+.45,.135) for sgn in (-1,1)
                        for x0,x1 in ((245.95,248.50),(257.11,259.89))])
        yield tag+"_Fixed_outer_two_track_wear_liners","poly",g(fixed),None
        mid=concat([box(x0,x1,-181.,205.,sgn*10.64-.38,sgn*10.64+.38,.125) for sgn in (-1,1)
                        for x0,x1 in ((245.72,247.61),(252.68,255.76))])
        yield tag+"_Mid_inner_two_track_wear_liners","poly",g(mid),None
        yield tag+"_Fixed_first_hard_stop","pin",g(box(251.4,256.2,-152.,-144.,14.04,15.20,.26)),None
        yield tag+"_Mid_first_travel_dog","pin",g(box(251.6,256.0,57.,65.,13.43,14.52,.24)),None
        yield tag+"_Mid_second_hard_stop","pin",g(box(248.3,250.85,-153.,-144.,-11.20,-10.28,.26)),None
        yield tag+"_Rack_second_travel_dog","pin",g(box(248.38,250.78,47.,56.,-10.70,-9.72,.28)),None
        # Embedded bridges and tiny screws are modeled hardware, not disconnected floaters.
        bridge=concat([box(240.45,245.84,y-6.5,y+6.5,-5.02,5.05,.42) for y in (-177.,-62.2,62.7,177.)])
        yield tag+"_Rack_inboard_bridge_blocks","pin",g(bridge),None
        K0=K@np.asarray(L)
        yield tag+"_Rack_perforated_oak_side_cheek","wood",xyz_slot((-215.,216.),YB,np.full(len(YB),5.44),15.65,6.8,8.95,2.57,1.15,K0,
                                                                   (si*CHEEK,0.,ZB)),None
        for n,y in (("front",-117.5),("rear",145.0)):
            yield tag+"_Fixed_"+n+"_bored_mount_plate","steel",xyz_slot((-16.3,16.3),[0.],[3.24],8.10,5.10,2.06,.71,.87,K0,
                                                                         (si*263.35,y,22.91)),None
            P=((258.30,1.79),(258.38,3.54),(258.79,4.29),(259.57,4.42),(260.42,3.99),(261.28,3.13),
               (261.92,2.77),(266.95,2.77),(268.26,2.56),(268.69,2.28))
            v,f=roundx(P,84)
            yield tag+"_Fixed_"+n+"_shouldered_screw","pin",asset_mesh((v,f),K,(0.,y,22.91)),None
    r=xyz_slot((-242.5,242.5),[0.],[(55.6,10.2)],22.9,10.2,8.88,2.68,1.55,I,(0.,-222.1,-1.80))
    yield "Rack_thumb_eased_true_oak_front_pull","wood",r,None
    B=box(-224.23,224.23,175.6,202.1,-11.92,15.40,3.38)
    yield "Rack_warm_oak_rear_stretcher","wood",asset_mesh(B),None
    P=((-242.1,3.8),(-241.78,4.52),(-240.65,4.83),(-226.03,4.83),(-223.47,4.76),(-223.10,5.26),
       (-222.88,7.94),(-222.44,8.75),(-221.91,9.11),(-220.44,9.15),
       (-219.18,8.66),(-218.37,7.70),(-215.92,7.01),(-212.02,6.86),
       (212.02,6.86),(215.92,7.01),(218.37,7.70),(219.18,8.66),
       (220.44,9.15),(221.91,9.11),(222.44,8.75),(222.88,7.94),(223.10,5.26),
       (223.47,4.76),(226.03,4.83),(240.65,4.83),(241.78,4.52),(242.1,3.8))
    C=((-189.84,7.05),(-189.84,8.29),(-189.35,8.64),(-188.42,8.89),(-186.5,9.01),
       (-182.73,9.07),(182.73,9.07),(186.5,9.01),(188.42,8.89),(189.35,8.64),
       (189.84,8.29),(189.84,7.05),(189.33,7.08),(-189.33,7.08))
    C0=roundx(P,132);C1=roundx(C,144,True)
    for k,y in enumerate(YB):
        yield f"Rack_Transverse_bar_{k+1:02d}_turned_core","brass",asset_mesh(C0,None,(0.,y,ZB)),None
        yield f"Rack_Transverse_bar_{k+1:02d}_soft_sleeve","rubber",asset_mesh(C1,None,(0.,y,ZB)),None
def group(n):
    if "_Mid_" in n:return 1
    if "Rack_" in n:return 2
    return 0
def shift(n,t):
    return -(FIN if group(n)==2 else (MID if group(n)==1 else 0.))*t

def fabric_on_bar(k,style):
    y=float(YB[k]);x=0.;R=10.43
    def bez(P,n):
        t=np.arange(n)[:,None]/n;u=1.-t;P=np.asarray(P)
        return u**3*P[0]+3*u*u*t*P[1]+3*u*t*t*P[2]+t**3*P[3]
    right=np.asarray(((15.8,-199.+6.*style),(14.8,-133.),(11.2,-56.),(12.5,-21.),
                      (13.1,-10.4),(R,-5.8),(R,0.)))
    a=np.linspace(0.,np.pi,143,endpoint=False)
    left=np.asarray(((-R,0.),(-R,-7.0),(-11.1,-13.3),(-12.2,-22.),
                     (-14.9,-41.2),(-19.2,-109.),(-19.5,-163.+4.*style)))
    P=np.vstack((bez(right[:4],111),bez(right[3:],72),stack(R*np.cos(a),R*np.sin(a)),
                 bez(left[:4],84),bez(left[3:],104),left[-1:]))
    s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    N=len(P);t=s/s[-1]
    D=unit(np.gradient(P,axis=0));D=stack(-D[:,1],D[:,0]);wide=74.+(48.+3.*style)*S((P[:,1]+180.)/155.)
    side_gap=5.9*(1.-S((P[:,1]+152.)/121.))
    q=np.linspace(-1.,1.,45);M0=len(q)
    parts=[]
    for sign in (-1.,1.):
        a=.5*(q+1.);X=sign*(side_gap[:,None]+wide[:,None]*a[None,:])+2.2*np.sin(t[:,None]*11.17+style)
        rim=.39+.09*np.sin(t[:,None]*19.2+q[None,:]*7.7)
        f0=(.35+.90*(1.-S((P[:,1]+58.)/56.)))[:,None]
        fold=f0*(.63*np.cos(q[None,:]*9.+t[:,None]*4.7)+.34*np.sin(q[None,:]*15.-t[:,None]*11.3+style))
        fold+=.83*np.exp(-((q[None,:]+.77)/.085)**2)*f0
        Z=P[:,1,None]+D[:,1,None]*fold
        Y=P[:,0,None]+D[:,0,None]*fold+y
        Z+=(3.6*q+1.4*np.sin(q*4.1+style))[None,:]*((1.-S(t*20.))+S((t-.949)*20.))[:,None]
        V=stack(X-x,Y,Z+ZB);P0=stack(0.*Y,np.broadcast_to(D[:,0,None],Y.shape),np.broadcast_to(D[:,1,None],Y.shape))
        A=np.vstack(((V+P0*rim[:,:,None]).reshape((-1,3)),(V-P0*rim[:,:,None]).reshape((-1,3))))
        nf=N*M0;f=[]
        for i in range(N-1):
            for j in range(M0-1):
                h=i*M0+j;Q=(h,h+1,h+M0+1,h+M0)
                f.extend((Q,tuple(nf+k for k in Q[::-1])))
        L=list(range(M0-1,-1,-1))+[i*M0 for i in range(1,N)]+[(N-1)*M0+i for i in range(1,M0)]+[i*M0+M0-1 for i in range(N-2,0,-1)]
        f.extend((j,k,k+nf,j+nf) for j,k in zip(L,L[1:]+L[:1]))
        V,F=data(A,f)
        Q=stack(np.tile(a,2*N),np.tile(np.repeat(s/375.,M0),2))
        parts.append((V,F,Q))
    v,f=concat([(v,f) for v,f,u in parts])
    return v,f,np.vstack([u for v,f,u in parts])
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
    if k in ("metal","shadow"):
        p.inputs["Metallic"].default_value=.82
        return m
    U,V=np.meshgrid(np.arange(768)/768,np.arange(768)/768)
    rng=np.random.default_rng(252+len(k))
    micro=.016*rng.standard_normal(U.shape)
    if k=="brass":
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
    bump=d.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.148 if k in ("base","leaf","tpe","shirt") else .066
    bump.inputs["Distance"].default_value=.000105
    l.new(n0.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,mids=None):
    v,f=g[:2]
    coordinates=g[2] if len(g)>2 else stack((v[:,0]+240.)/142.,(v[:,1]+404.)/191.)
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for q in materials:a.materials.append(q)
    if mids is not None:a.polygons.foreach_set("material_index",mids)
    u=a.uv_layers.new(name="Hearth Rail / linear oak grain, traction band and satin UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Stowed three-member trouser rack with open rails and seven traction bars. Cabinet and folded trousers are stage only."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        m=[mats[k]]
        o=obj(name,g,m,ids)
        o["travel_group"]=group(name)
        if group(name):o["forward_travel_mm"]=(-shift(name,1.))
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H253 BUILD COMPLETE",out,flush=True)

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


def triangles(v,f):
    return np.asarray([v[[p[0],p[j],p[j+1]]] for p in f for j in range(1,len(p)-1)],dtype=float)


def triangles(v,f):
    return np.asarray([v[[p[0],p[j],p[j+1]]] for p in f for j in range(1,len(p)-1)],dtype=float)


def cross2(a,b):
    return a[...,0]*b[...,1]-a[...,1]*b[...,0]
def triangles(v,f):
    return v[np.asarray([(q[0],q[i],q[i+1]) for q in f for i in range(1,len(q)-1)])]
def cut(T,h,axis):
    # Exact line segments formed by the evaluated triangles, in the order of
    # the two remaining axes. Broad phase only culls triangles that cannot cut.
    T=T[(T[:,:,axis].min(axis=1)<h)&(T[:,:,axis].max(axis=1)>h)]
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

def distance_segments(A,B):
    if segment_cross(A,B):return 0.
    P=B[:,0];D=B[:,1]-P;DS=np.sum(D*D,axis=1);best=1.e9
    for r in A.reshape((-1,2)):
        u=np.clip(np.sum((r-P)*D,axis=1)/DS,0.,1.)
        best=min(best,float(np.linalg.norm(r-(P+D*u[:,None]),axis=1).min()))
    P=A[:,0];D=A[:,1]-P;DS=np.sum(D*D,axis=1)
    for r in B.reshape((-1,2)):
        u=np.clip(np.sum((r-P)*D,axis=1)/DS,0.,1.)
        best=min(best,float(np.linalg.norm(r-(P+D*u[:,None]),axis=1).min()))
    return best
def y_overlap(L,R,dL,dR):
    a=max(float(L[:,1].min())+dL,float(R[:,1].min())+dR)
    b=min(float(L[:,1].max())+dL,float(R[:,1].max())+dR)
    assert b>a,(a,b,dL,dR)
    return a,b
def audit_mechanics(Q):
    dimensional=[];stops=[];motion=[];trail=0;radii=[];mounts=[];rod=[];liners=[]
    V=lambda n:Q[n][0];T=lambda n:Q[n][1]
    allMove=np.vstack([V(n) for n in Q if group(n)==2])
    assert 511.25<np.ptp(allMove[:,0])<511.81 and 484.8<np.ptp(V("Rack_thumb_eased_true_oak_front_pull")[:,0])<485.2
    for side,tag in ((-1,"Left"),(1,"Right")):
        f=tag+"_Fixed_outer_roll_formed_channel";m=tag+"_Mid_telescope_channel";g=tag+"_Rack_inner_rectangular_guide"
        G0=tag+"_Fixed_outer_two_track_wear_liners";G1=tag+"_Mid_inner_two_track_wear_liners"
        L=V(f);M0=V(m);N0=V(g);F0=T(f);F1=T(m);F2=T(g)
        S0=cut(F0,-20.338,1);S1=cut(F1,-20.338,1);S2=cut(F2,-20.338,1)
        D0=cut(T(G0),-20.338,1);D1=cut(T(G1),-20.338,1)
        dd0=distance_segments(S0,S1);dd1=distance_segments(S1,S2)
        dl0=distance_segments(D0,S1);dl1=distance_segments(D1,S2)
        assert .79<dd0<.94 and 1.15<dd1<1.25 and .37<dl0<.44 and .32<dl1<.41,(tag,dd0,dd1,dl0,dl1)
        liners.append((dl0,dl1));dimensional.append((dd0,dd1))
        S=[(tag+"_Fixed_first_hard_stop",tag+"_Mid_first_travel_dog"),
           (tag+"_Mid_second_hard_stop",tag+"_Rack_second_travel_dog")]
        for n,w in S:
            a=V(n);b=V(w)
            u=np.maximum(a[:,[0,2]].min(axis=0),b[:,[0,2]].min(axis=0))
            v=np.minimum(a[:,[0,2]].max(axis=0),b[:,[0,2]].max(axis=0))
            assert (v-u>np.array((2.2,.35))).all(),(tag,n,w,u,v)
            gaps0=[float(b[:,1].min()+shift(w,t)-a[:,1].max()-shift(n,t)) for t in np.linspace(0.,1.,22)]
            assert np.all(np.diff(gaps0)<-8.) and .96<min(gaps0)<1.04,(n,w,gaps0)
            stops.append(dict(pair=[n,w],motion_probes=len(gaps0),closed_gap_mm=gaps0[0],
                gap_at_full_extension_mm=gaps0[-1],overtravel_at_contact_mm=gaps0[-1],engagement_overlap_mm=(v-u).tolist()))
        for te in np.linspace(0.,1.,21):
            a,b=y_overlap(L,M0,0.,-MID*te);c,d=y_overlap(M0,N0,-MID*te,-FIN*te)
            assert b-a>203.82 and d-c>214.72,(tag,te,b-a,d-c)
            for u in (.215,.503,.781):
                y=a+(b-a)*u
                E=cut(F0,y,1);W=cut(F1,y+MID*te,1)
                assert len(E) and len(W) and not segment_cross(E,W),(tag,te,y,"fixed-middle cross against actual triangulation")
                y=c+(d-c)*u
                E=cut(F1,y+MID*te,1);W=cut(F2,y+FIN*te,1)
                assert len(E) and len(W) and not segment_cross(E,W),(tag,te,y,"mid-inner cross against actual triangulation")
                trail+=2
            motion.append(dict(side=side,travel_mm=float(FIN*te),fixed_mid_overlap_mm=b-a,mid_inner_overlap_mm=d-c))
        for n,y in (("front",-117.5),("rear",145.0)):
            B=T(tag+"_Fixed_"+n+"_bored_mount_plate");P=T(tag+"_Fixed_"+n+"_shouldered_screw")
            for x in (262.31,263.07,264.81):
                mounts+=gaps(cut(B,side*x,0),cut(P,side*x,0),np.asarray((y,22.91)),31,.40,1.13,
                             "actual mounting plate hole to shaft",(tag,n,x))
        C=T(tag+"_Rack_perforated_oak_side_cheek")
        for k,y in enumerate(YB):
            X=T(f"Rack_Transverse_bar_{k+1:02d}_turned_core")
            r=[]
            for x0 in (225.78,233.18,239.51):
                r+=gaps(cut(C,side*x0,0),cut(X,side*x0,0),np.asarray((y,ZB)),33,.532,.944,
                        "real load-bar axle through timber cheek",(tag,k,x0))
            rod.extend(r)
    for k,y in enumerate(YB):
        F=T(f"Rack_Transverse_bar_{k+1:02d}_turned_core");M=T(f"Rack_Transverse_bar_{k+1:02d}_soft_sleeve")
        for x in (-186.1,-63.8,.611,84.23,186.8):
            radii+=gaps(cut(M,x,0),cut(F,x,0),np.asarray((y,ZB)),31,.200,.248,
                        "replaceable sleeve real bore",(k,x))
    FR=T("Rack_thumb_eased_true_oak_front_pull");W=[]
    for y in (-229.44,-226.71,-222.07,-218.81,-214.71):
        C=cut(FR,y,1);d=np.array((0.,-1.80))
        for a in (np.arange(107)+.393)*TAU/107.:
            u=np.array((np.cos(a),np.sin(a)));r=radial(C,d,u)
            want=1./math.sqrt((u[0]/55.6)**2+(u[1]/10.2)**2)
            assert r is not None and want-.13<r<want+1.62,(y,float(a),r,want)
            W.append(r-want)
    tr=[]
    for k,s in ((1,0.),(4,.7)):
        v,f,w=fabric_on_bar(k,s);C=triangles(v,f);A=T(f"Rack_Transverse_bar_{k+1:02d}_soft_sleeve")
        y=float(YB[k]);q=[]
        for x in (-116.4,-101.1,-75.2,-50.48,-21.5,21.73,52.17,75.8,100.62,116.18):
            B=cut(C,x,0)
            if not len(B):continue
            P=cut(A,x,0);assert len(P)
            assert not segment_cross(B,P),(k,x,"folded trousers intersect the selected true support bar")
            dd=distance_segments(B,P);assert .10<dd<2.8,(k,x,dd)
            q.append(dd)
        assert len(q)>7,(k,q)
        tr.append(dict(bar=k+1,exact_cloth_fit_planes=len(q),bar_wrap_min_clearance_mm=min(q),bar_wrap_max_clearance_mm=max(q)))
    return dict(full_forward_travel_mm=FIN,mid_forward_travel_mm=MID,paired_travel_poses=len(motion),
      overlap_range_mm=[min(t["fixed_mid_overlap_mm"] for t in motion),min(t["mid_inner_overlap_mm"] for t in motion)],
      actual_channel_motion_sections=trail,real_stop_pairs=stops,station_wire_table=motion,
      channel_clearances_mm=dimensional,wear_liner_clearance_mm=liners,
      genuine_fastener_bore_probes=len(mounts),fastener_fit_range_mm=[min(mounts),max(mounts)],
      transverse_bar_axle_positions=7,bar_axle_fit_probes=len(rod),bar_axle_radial_range_mm=[min(rod),max(rod)],
      removeable_sleeve_fit_probes=len(radii),sleeve_radial_clearance_mm=[min(radii),max(radii)],
      measured_front_finger_passage_probes=len(W),front_grip_height_nominal_mm=20.4,
      cloth_route_on_transverse_bars=tr)

def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,_,_ in design()};parts=[o for o in s.objects if o.type=="MESH"]
    assert len(parts)==len(D)==46,(len(parts),len(D))
    Q={};I={}
    for o in parts:
        n=o.name.split(".")[0];k=D[n];v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        f=[tuple(z.vertices) for z in o.data.polygons]
        a=topology(v,f);b=normals(v,f);vv=vol(v,f)
        assert a==b==0 and vv>19.0 and np.isfinite(v).all(),(n,a,b,vv)
        assert o.data.uv_layers and len(o.data.materials)==1
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(j.vertices) for j in o.data.loop_triangles];T=v[np.asarray(t)]
        else:T=triangles(v,f)
        Q[n]=(v,T);I[n]=dict(vertices=len(v),faces=len(f),non_two_incident_edges=a,reversed_edges=b,
                            volume_mm3=vv,extents_mm=np.ptp(v,axis=0).tolist(),material=k)
    M0=audit_mechanics(Q)
    r=dict(asset=ASSET,format=mode,parts=I,physical_telescope_and_cloth=M0,blender=bpy.app.version_string)
    raw=json.dumps(r,indent=2,allow_nan=False);F=out/f"audit-{mode}.json"
    if not F.exists():F.write_text(raw+"\n",encoding="utf8")
    print("H253 AUDIT PASS",mode,raw,flush=True)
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
    t={"hero":.89,"detail":.74,"closed":0.,"extended":1.,"use":.97,"handle":.80}[view]
    for o in parts:o.location.y+=shift(o.name,t)*M
    if view=="use":
        oak=woven("Presentation only / smoked oak cabinet fitted sidewalls",(.148,.088,.043),.71,0.,"wood")
        quiet=woven("Presentation only / dark interior cabinet liner",(.063,.044,.037),.88,0.,"wood")
        for si,tag in ((-1,"Left"),(1,"Right")):
            g=asset_mesh(box(CAB,CAB+21.2,-197.,246.,-282.,108.,4.1),np.diag((si,1,1)))
            props.append(obj("Stage only / cabinet inner side "+tag,g,[oak]))
        props.append(obj("Stage only / dark back of compartment",asset_mesh(box(-CAB,CAB,229.,252.,-282.,107.,3.6)),[quiet]))
        for k,n,c,style in ((1,"mushroom olive twill",(.243,.232,.150),0.),
                           (4,"burnished clay worsted",(.292,.111,.080),.7)):
            cloth=woven("Presentation only / folded "+n,c,.842,.22,"shirt")
            v,f,u=fabric_on_bar(k,style)
            props.append(obj("Stage only / pair of trousers folded over rack "+n,(v+np.asarray((0.,-FIN*t,0.)),f,u),[cloth]))
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=6.,location=(0.,0.,-.340 if view=="use" else -.137))
    stage=bpy.data.materials.new("Stage only / graphite cocoa concrete floor")
    stage.diffuse_color=(.027,.019,.022,1.);stage.use_nodes=True
    n=stage.node_tree.nodes;l=stage.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.027,.020,.023,1.);p.inputs["Roughness"].default_value=.956
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=700.;b.inputs["Strength"].default_value=.15;b.inputs["Distance"].default_value=.00016
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    lights=(
        ("Upper raking warm window",(-.649,-.690,.830),113.,.342,.701,(1.,.929,.828)),
        ("Metal-side rim above cabinet",(.539,.401,.651),91.,.310,.589,(1.,.899,.790)),
        ("Muted lower broad reflection",(.341,-.652,.281),27.,.246,.491,(.893,.950,1.)),
        ("Small warmer long rail return",(-.222,.163,.325),12.,.236,.422,(1.,.931,.866)),
    )
    for name,pos,e,w,h,col in lights:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,-.187,-.008))
    w=bpy.data.worlds.new("Stage only / dim graphite gallery room");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.396,.363,.391,1.)
    p.inputs["Strength"].default_value=.098
    d=bpy.data.cameras.new("Hearth Rail / open wardrobe portrait");d.type="ORTHO";d.clip_start=.004;d.clip_end=9.
    o=bpy.data.objects.new("Hearth Rail / open wardrobe portrait",d);s.collection.objects.link(o);s.camera=o
    if view=="hero":
        o.location=(.879,-1.14,.760);aim(o,(0.,-.176,.014));framed(o,parts,size)
    elif view=="closed":
        o.location=(-.692,-.824,.804);aim(o,(0.,-.009,.014));framed(o,parts,size)
    elif view=="extended":
        o.location=(-.892,-.972,.936);aim(o,(0.,-.184,.014));framed(o,parts,size)
    elif view=="use":
        o.location=(.814,-1.332,.712);aim(o,(0.,-.175,-.061));framed(o,parts+props,size)
    elif view=="handle":
        C=np.asarray((0.,(-222.1-FIN*t)*M,-.003));o.location=Vector(tuple(C+(.190,-.421,.118)))
        aim(o,C);d.ortho_scale=.267
    else:
        C=np.asarray((.251,-.251,.008));o.location=Vector(tuple(C+(.128,-.297,.207)))
        aim(o,C);d.ortho_scale=.326
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.56
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H253 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","closed","extended","use","handle"),nargs="?")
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
