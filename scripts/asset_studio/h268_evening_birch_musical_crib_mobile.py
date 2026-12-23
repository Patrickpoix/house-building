"""H268 Evening Birch: original nursery musical crib mobile visualization.
Function references only:
https://donebydeer.com/en-fi/blogs/news/mirror-mirror-up-above
https://shop.mattel.com/en-ca/products/fisher-price-butterfly-dreams-3-in-1-projection-mobile-cdn41-en-ca
Original overhead housing, independent rotor, soft sky shapes and clamp.
This is a digital scene prop, not an installation, fabrication, safety, or
sound simulation. The stage's section of crib is never saved or exported.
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

ASSET="H268";STEM="h268_evening_birch_musical_crib_mobile";M=.001;TAU=math.tau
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

MATS={
 "oak":("Evening Birch / honey-baked birch veneer",(.290,.160,.080),.54,.0,"wood"),
 "oat":("Evening Birch / sand-speckle molded case",(.377,.286,.183),.582,.0,"stone"),
 "clay":("Evening Birch / handmade toasted rose",(.325,.115,.085),.801,.30,"linen"),
 "cream":("Evening Birch / buttery oat woven moon",(.510,.375,.210),.833,.32,"linen"),
 "green":("Evening Birch / light juniper woven hill",(.141,.230,.170),.844,.35,"linen"),
 "slate":("Evening Birch / afternoon slate blue felt",(.116,.170,.234),.829,.31,"linen"),
 "cord":("Evening Birch / concentrated cocoa braided yarn",(.223,.148,.093),.838,.26,"shirt"),
 "bronze":("Evening Birch / quietly oxidised warm control bronze",(.337,.209,.108),.451,.0,"bronze"),
 "liner":("Evening Birch / low-sheen earthen rubber",(.095,.059,.037),.809,.0,"rubber"),
 "stitch":("Evening Birch / warm cotton raised stitches",(.420,.284,.165),.797,.31,"shirt"),
}
# Where the product follows the photo rail, the rail is visibly separate.
DISPLAY_RAIL=(-307.,-256.,65.,116.)
PHI=math.radians(34.)
PENDS=(
 ("Moon","cream",(-140.,0.,368.7),-.241,((0.,-10.,-8.),(.055,-21.,-4.),(.198,-33.,-6.),
   (.388,-42.,-8.),(.535,-43.,-12.),(.685,-37.,-11.),(.815,-27.,-5.),(.931,-13.,6.),(1.,7.,7.)),83.),
 ("Cloud","slate",(0.,140.,362.7),.138,((0.,8.,9.),(.061,-19.,30.),(.130,-41.,41.),(.239,-48.,49.),
   (.428,-45.,51.),(.575,-40.,46.),(.660,-30.,36.),(.716,-25.,23.),(.855,-17.,18.),
   (.940,-8.,12.),(1.,1.,1.)),59.),
 ("Hill","green",(142.,0.,367.),.07,((0.,-4.,-3.),(.073,-29.,27.),(.160,-45.,42.),(.283,-45.,46.),
   (.440,-37.,40.),(.543,-31.,29.),(.721,-20.,16.),(.827,-15.,14.),(.931,-10.,10.),(1.,-3.,-3.)),68.),
 ("Star","clay",(0.,-141.,371.1),-.17,None,70.),
)
def uv(v,k=85.):
    return stack((v[:,0]+.32*v[:,1]+309.)/k,(v[:,2]+.54*v[:,1])/k)
def attached(v,f,k=85.):
    v,f=data(v,f);return v,f,uv(v,k)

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
def upper():
    P=((-233.3,0.,95.6,11.8,18.2),(-232.9,0.,128.,12.3,17.1),(-232.7,0.,255.,12.46,16.5),
      (-231.8,0.,385.,12.32,16.1),(-230.0,0.,444.,12.2,15.5),(-221.3,0.,480.,12.06,15.1),
      (-203.0,0.,520.,11.8,14.7),(-176.3,0.,551.0,11.6,14.4),(-141.1,0.,573.2,11.3,14.1),
      (-100.3,0.,586.,10.9,13.7),(-59.2,0.,590.,10.4,13.2),(-25.7,0.,589.5,9.8,12.6),
      (1.6,0.,589.55,9.22,11.85))
    return tube(P,path_n=124,n=72)
def bow(with_axis):
    r=140.3 if with_axis else 142.75
    u=(-r,-.91*r,-.78*r,-.55*r,-.32*r,0.,.32*r,.55*r,.78*r,.91*r,r)
    z=(455.8,457.4,461.3,468.0,474.4,478.1,474.4,468.,461.3,457.4,455.8)
    if not with_axis:z=tuple(x-6.5 for x in z)
    return tube([(a if with_axis else 0.,0. if with_axis else a,b,.85+4.34*(1.-.26*(abs(a)/r)**3),3.9+.84*(1.-abs(a)/r)) for a,b in zip(u,z)],main=(0.,1.,0.) if with_axis else (1.,0.,0.),path_n=91,n=50)
def bridge():
    P=((-324.,0.,82.,8.,28.),(-324.,0.,103.,8.2,29.0),(-321.7,0.,118.,8.36,30.1),
      (-311.4,0.,129.1,8.53,30.3),(-298.,0.,132.8,8.3,29.8),(-276.1,0.,132.8,8.3,29.8),
      (-258.6,0.,132.1,8.3,29.7),(-246.6,0.,127.3,8.2,29.2),(-236.8,0.,114.9,8.17,29.02),
      (-233.,0.,95.12,8.3,28.63),(-233.,0.,63.8,7.3,26.45))
    return tube(P,path_n=116,n=80)
def case():
    # A true continuous housing skin and inner cavity, not painted shadow.
    Q=((507.20,34.9),(508.60,39.2),(510.3,40.8),(518.2,43.32),(535.4,45.5),(546.,43.08),
       (550.6,39.1),(552.3,31.41),(552.55,14.04),(551.79,10.7),(547.1,9.99),
       (546.9,26.12),(544.2,35.1),(539.4,39.58),(523.1,39.3),(516.8,36.1),
       (512.8,34.8),(511.2,33.75),(508.4,33.61))
    return disc(Q,loop=True,n=132)
def rotor():
    Q=((457.40,4.51),(459.6,9.83),(465.54,13.62),(469.22,16.1),(477.64,17.1),
       (484.2,15.73),(487.6,12.36),(490.47,7.10),(497.29,6.01),(505.53,5.06),
       (539.73,5.06),(541.22,4.87),(541.6,4.29))
    return disc(Q,n=116)
def axle_b():
    Q=((509.4,5.442),(510.5,5.388),(514.,5.353),(540.1,5.353),(542.26,5.433),
       (543.09,5.52),(543.8,8.7),(543.61,9.02),(541.95,10.6),(537.5,10.4),
       (518.6,9.34),(513.6,9.41),(509.7,8.71))
    return disc(Q,loop=True,n=120)
def backvent(j):
    a=(np.arange(61)/60.)*(TAU/8-.099)+j*TAU/8+.05
    rings=np.asarray(((504.2,30.55),(505.,31.1),(508.4,32.40),(510.8,34.1),
        (512.65,34.3),(512.54,32.2),(509.78,31.2),(504.4,29.59)))
    v=np.concatenate([stack(r*np.cos(a),r*np.sin(a),z+0.*a) for z,r in rings])
    N=len(a);f=[]
    for i in range(len(rings)):
        k=(i+1)%len(rings)
        f += [(i*N+t,k*N+t,k*N+t+1,i*N+t+1) for t in range(N-1)]
    f += [tuple(np.arange(len(rings)-1,-1,-1)*N),tuple(np.arange(len(rings))*N+(N-1))]
    return attached(v,f,k=41.)
def center_mount():
    Q=((545.17,10.2),(547.4,17.0),(553.2,18.9),(559.41,15.57),(568.18,12.72),
       (584.5,10.7),(587.66,9.91),(591.1,8.7))
    return disc(Q,n=98)
def mark(q):
    # An icon sculpted into the curved side of the housing, with muted bronze finish.
    paths=([(0.,-44.2,528.),(0.,-44.5,533.0),(0.,-44.5,536.2),(0.,-44.1,542.)],
           [(0.,-44.1,541.9),(3.45,-44.1,541.3),(6.84,-43.74,542.4),(10.07,-42.64,544.1)],
           [(9.89,-42.71,543.93),(9.99,-43.8,538.5),(10.079,-43.9,534.15),(10.14,-43.6,530.1)])
    if q<3:return tube([(*p,.86,.70) for p in paths[q]],main=(0.,1.,0.),path_n=23,n=32)
    return oval(((-2.45 if q==3 else 7.65),(-44.4 if q==3 else -43.43),(528.25 if q==3 else 530.15)),(3.55,2.39,.84),.9,axis=1)
def section_shape(P,H,kind):
    P=np.asarray(P,float);z=np.r_[0.,np.linspace(.005,.995,103),1.]
    return z*H,cubic(z,P[:,0],P[:,1]),cubic(z,P[:,0],P[:,2])
def cloth(name,C,ang,P,H):
    def move(V):
        x,y,z=np.asarray(V).T;c=np.cos(ang);s=np.sin(ang)
        return stack(x*c+z*s,y,-x*s+z*c)+np.asarray(C)
    if name=="Star":
        n=155;a=TAU*np.arange(n)/n
        # Inverse-smoothed five pointed lap edge plus a low-amplitude felt irregularity.
        rr=23.0+(38.89-23.0)*(0.5+0.5*np.cos(5*(a-math.pi/2.)))**3.0
        RR=stack(rr*np.cos(a),rr*np.sin(a))
        V=[(0.,-12.24,0.)];F=[]
        for q in np.arange(1,36)/36.:
            Y=-12.24*(1.-q*q)**.64
            V.extend(stack(RR[:,0]*q,Y+.40*np.sin(3*a)*q,RR[:,1]*q))
        V.extend(stack(RR[:,0],.66*np.sin(a*2.1),RR[:,1]))
        for q in np.arange(35,0,-1)/36.:
            Y=11.38*(1.-q*q)**.64
            V.extend(stack(RR[:,0]*q,Y+.31*np.cos(3*a)*q,RR[:,1]*q))
        V.append((0.,11.38,0.))
        for j in range(n):F.append((0,1+j,1+(j+1)%n))
        for j in range((len(V)-2)//n-1):F+=rows(1+j*n,1+(j+1)*n,n)
        last=len(V)-1-n
        for j in range(n):F.append((len(V)-1,last+(j+1)%n,last+j))
        G=move(V);edge=move(stack(RR[:,0],.66*np.sin(a*2.1),RR[:,1]))
        # Use an actual highest point to define a nearly vertical cord route.
        i0=G[:,2].argmax()
    else:
        n=88;a=TAU*np.arange(n)/n;z,x0,x1=section_shape(P,H,name);X=.5*(x0+x1);W=.5*(x1-x0)
        assert min(W[1:-1])>.02
        V=[(X[0],0.,z[0]-.5*H)];F=[]
        for j in range(1,len(z)-1):
            t=z[j]/H
            Y=(min(.092*W[j]+5.1,14.)*(np.sin(math.pi*t)**.41))
            DX=np.cos(a)*W[j];DY=Y*np.sin(a)*(1.+.018*np.sin(4*a+17.3*t)+.027*np.sin(2*a+7*t))
            V.extend(stack(X[j]+DX,DY+.48*np.sin(t*TAU),z[j]-.5*H+0*a))
        V.append((X[-1],0.,z[-1]-.5*H))
        for j in range(n):F.append((0,1+j,1+(j+1)%n))
        for j in range(len(z)-3):F+=rows(1+j*n,1+(j+1)*n,n)
        last=len(V)-1-n
        for j in range(n):F.append((len(V)-1,last+(j+1)%n,last+j))
        G=move(V)
        A=stack(x0,.48*np.sin(z/H*TAU),z-.5*H)
        B=stack(x1,.48*np.sin(z/H*TAU),z-.5*H)
        edge=move(np.concatenate((A,B[-2:0:-1])))
        i0=G[:,2].argmax()
    return attached(G,F,k=56.),edge,G[i0]
def loop_cord(edge):
    n=len(edge)
    # Never place a zero-width ring at the two ends of a tapered silhouette.
    wide=.85+.092*np.sin(TAU*np.arange(n)/n*5.1)
    return tube(np.c_[edge,wide,.76+.07*wide],main=(0.,1.,0.),n=20,loop=True)
def wire(A,B):
    A=np.asarray(A);B=np.asarray(B);G=[]
    for t in np.linspace(0.,1.,9):
        p=A*(1.-t)+B*t;p[1]+=.68*np.sin(t*np.pi)
        G.append((*p,1.13,1.16))
    return tube(G,main=(1.,0.,0.) if abs(A[0]-B[0])<15. else (0.,1.,0.),path_n=51,n=26)
def cushion(s):
    C=(-252.43,0.,79.6) if s>0 else (-310.1,0.,76.4)
    return oval(C,(20.4,17.2,3.82),.42,axis=0)
def clamp_stem():
    Q=((-361.,7.2),(-360.8,11.5),(-358.1,12.1),(-350.9,12.12),(-347.8,6.05),
       (-344.7,5.72),(-311.1,5.72),(-309.45,5.55),(-308.4,4.51))
    return disc(Q,(0.,0.,76.4),n=112,axis=0)
def socket():
    Q=((-339.4,6.2),(-336.1,6.12),(-322.1,6.11),(-316.6,6.23),(-314.7,7.7),
       (-314.08,15.1),(-315.6,17.48),(-318.38,18.1),(-328.1,18.38),(-336.4,16.51),(-338.85,12.3))
    return disc(Q,(0.,0.,76.4),axis=0,n=110,loop=True)
def knob():
    Q=((-368.1,5.43,7.72),(-367.72,13.64,21.1),(-366.93,17.35,24.3),
       (-363.7,17.91,25.128),(-354.1,16.83,24.26),(-351.84,14.3,21.55),(-351.22,8.38,13.43))
    return disc(Q,(0.,0.,76.4),axis=0,n=96,e=.76)
def keepout_pad():
    return oval((-282.5,0.,120.45),(24.81,26.13,4.57),.34)
def stage_parts():
    z0,z1=DISPLAY_RAIL[2:];midX=.5*(DISPLAY_RAIL[0]+DISPLAY_RAIL[1])
    def rail(y0=0.):
        return oval((midX,y0,(z0+z1)*.5),((DISPLAY_RAIL[1]-DISPLAY_RAIL[0])*.5,355.,(z1-z0)*.5),.22,n=182)
    yield "Stage only / rail section",rail()
    for i,y in enumerate((-303.6,-222.1,-141.2,-59.15,59.15,141.2,222.1,303.6)):
        yield "Stage only / cropped pale oak picket "+str(i+1),oval((midX,y,25.0),(20.7,10.8,74.3),.25)
def design():
    D=[]
    def A(n,k,g):D.append((n,k,g,None))
    A("Fixed_Laminated_birch_overhead_arm","oak",upper())
    A("Fixed_Sculpted_saddle_bridge","oak",bridge())
    A("Fixed_Inner_soft_saddle","liner",cushion(1))
    A("Fixed_Winding_clamp_pressure_disc","liner",cushion(-1))
    A("Fixed_Knob_and_axis","bronze",clamp_stem())
    A("Fixed_True_bore_clamp_receiver","oat",socket())
    A("Fixed_Two_lobe_oak_grip","oak",knob())
    A("Fixed_Underbridge_soft_contact","liner",keepout_pad())
    A("Fixed_Oat_music_housing_with_open_interior","oat",case())
    A("Fixed_Axial_base_link","oak",center_mount())
    A("Fixed_Through_bearing_bushing","bronze",axle_b())
    A("Fixed_Low_quiet_visible_sound_membrane","liner",disc(((514.55,26.8),(515.,31.11),(516.3,31.8),(517.12,31.1),(517.4,13.2),(517.34,10.9),(514.94,10.87),(514.53,13.3)),n=100,loop=True))
    A("Fixed_Tactile_sound_selector","bronze",oval((24.,-35.44,532.6),(5.91,5.14,2.05),.54,axis=1))
    for j in range(8):A(f"Fixed_Outlet_arc_{j+1}","oat",backvent(j))
    for j in range(5):A(f"Fixed_Molded_musical_pictogram_{j+1}","bronze",mark(j))
    A("Spin_Solid_shoulder_and_axle","bronze",rotor())
    A("Spin_Soft_Birch_East_West_roving_arm","oak",bow(True))
    A("Spin_Soft_Birch_North_South_roving_arm","oak",bow(False))
    for j,(name,col,C,theta,P,H) in enumerate(PENDS):
        g,edge,top=cloth(name,C,theta,P,H);A(f"Spin_{name}_woven_cushion",col,g)
        A(f"Spin_{name}_continuous_bound_edge","stitch",loop_cord(edge))
        xc,yc,_=C;zc=455.8-(6.5 if j%2 else 0.)
        stroke_top=(xc-.633*np.sign(xc),yc-1.18*np.sign(yc),zc-.4)
        attach=top.copy();attach[2]-=1.63
        A(f"Spin_{name}_braided_suspension", "cord",wire(attach,stroke_top))
        A(f"Spin_{name}_end_grain_knot", "bronze",oval(stroke_top,(3.71,3.33,3.55),.81))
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
    u=a.uv_layers.new(name="Evening Birch / directional material UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Four-thread rotating musical mobile; this is a scene prop, no audio or physical installation."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        o=obj(name,g,[mats[k]],ids)
        if name.startswith("Spin_"):o["rotates_about_global_z_in_scene"]=True
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",export_apply=True,
                             export_yup=True,export_cameras=False,export_lights=False)
    print(ASSET,"BUILD COMPLETE",out,flush=True)

def section(Q,z,axis=2):
    return cut(Q[1],float(z),axis)
def near(P,Q):
    # Exact minimum between two modest vertex sets, reused only on close local interfaces.
    mm=float("inf")
    for i in range(0,len(P),64):
        u=P[i:i+64]
        d=np.einsum("ijk,ijk->ij",u[:,None,:]-Q[None,:,:],u[:,None,:]-Q[None,:,:])
        mm=min(mm,float(d.min()))
    return float(np.sqrt(mm))
def gapT(Q):
    spindle=Q["Spin_Solid_shoulder_and_axle"]
    bushing=Q["Fixed_Through_bearing_bushing"]
    rotor_fit=[]
    for h in np.linspace(510.409,539.539,34):
        R=section(bushing,h);P=section(spindle,h)
        rotor_fit.extend(gaps(R,P,np.zeros(2),113,.266,.364,"music housing bushing and independent spindle",float(h),True))
    shell=Q["Fixed_Oat_music_housing_with_open_interior"]
    depth=[]
    for h in np.linspace(519.275,541.226,27):
        C=section(shell,h);B=section(bushing,h)
        assert len(C)>100 and len(B)>100
        qs=[]
        for j in range(47):
            t=(j+.191)*TAU/47.;d=np.array((math.cos(t),math.sin(t)))
            q=radial(C,np.zeros(2),d);b=radial(B,np.zeros(2),d,True)
            assert q is not None and b is not None and q-b>24.3,(h,t,q,b)
            qs.append(q-b)
        depth.extend(qs)
    return rotor_fit,depth
def actual_air_chutes(Q):
    G=[Q[f"Fixed_Outlet_arc_{i+1}"] for i in range(8)]
    checks=[];blocked=[];wslots=[]
    for z in np.linspace(504.51,506.93,18):
        T=np.concatenate([section(g,z) for g in G])
        assert len(T)>900
        for j in range(8):
            t0=j*TAU/8
            before=np.asarray((math.cos(t0-.061),math.sin(t0-.061)))
            after=np.asarray((math.cos(t0+.061),math.sin(t0+.061)))
            assert radial(T,np.zeros(2),after) and radial(T,np.zeros(2),before)
            for a in np.linspace(-.0394,.0394,13):
                d=np.asarray((math.cos(t0+a),math.sin(t0+a)));q=radial(T,np.zeros(2),d)
                assert q is None,(float(z),j,float(a),q)
                checks.append((z,t0+a))
            for a in np.linspace(.186,.61,7):
                d=np.asarray((math.cos(t0+a),math.sin(t0+a)))
                a1=radial(T,np.zeros(2),d);a2=radial(T,np.zeros(2),d,True)
                assert a1 and a2 and a2-a1>.768,(z,j,a1,a2);blocked.append(a2-a1)
            wslots.append(2.*30.*math.sin(.0394))
    return len(checks),len(blocked),min(wslots)
def clamp_proof(Q):
    stem=Q["Fixed_Knob_and_axis"];boss=Q["Fixed_True_bore_clamp_receiver"];P=[]
    for x in np.linspace(-337.63,-316.66,24):
        A=section(boss,x,0);B=section(stem,x,0)
        P.extend(gaps(A,B,np.array((0.,76.4)),71,.360,.545,"stationary clip support and fixed scene spindle",float(x),True))
    inside=Q["Fixed_Inner_soft_saddle"];outside=Q["Fixed_Winding_clamp_pressure_disc"]
    U=Q["Fixed_Sculpted_saddle_bridge"];top=Q["Fixed_Underbridge_soft_contact"]
    centers=[]
    for z in np.linspace(71.11,81.51,15):
        for y in np.linspace(-11.35,11.27,19):
            A=line(section(inside,z)[:,:,::-1],y); B=line(section(outside,z)[:,:,::-1],y)
            assert len(A)==len(B)==2,(z,y,A,B)
            centers.append((A.min()-B.max(),B.max(),A.min()))
    # Central section measures true as-authored virtual contact; curved shoulders can float.
    a=line(section(inside,79.54)[:,:,::-1],.634).min()
    b=line(section(outside,76.42)[:,:,::-1],.634).max()
    T=section(top,-281.88,0)
    y00=float(line(T,.627).min())
    RL,RR,RB,RT=DISPLAY_RAIL
    assert RR-.45<a<RR+.018 and RL-.055<b<RL+.90,(a,b)
    assert RT-.28<y00<RT+.10,y00
    assert np.min(np.asarray(centers)[:,0])>49.8 and np.max(np.asarray(centers)[:,0])<52.3
    assert U[0][:,2].max()>138. and U[0][:,0].max()>-230.
    return dict(actual_clamp_radial_probe_count=len(P),radial_gap_mm=[min(P),max(P)],
                actual_inner_and_outer_pad_section_count=len(centers),
                clear_pad_span_mm=float(a-b),top_pad_fit_of_staged_rail_mm=float(y00-RT))

def proof(Q):
    fit,cavity=gapT(Q);op,closed,chut=actual_air_chutes(Q);saddle=clamp_proof(Q)
    cloths=[]
    for name,_,C,_,_,_ in PENDS:
        v,t=Q[f"Spin_{name}_woven_cushion"];stroke,_=Q[f"Spin_{name}_braided_suspension"]
        seam,_=Q[f"Spin_{name}_continuous_bound_edge"];knot,_=Q[f"Spin_{name}_end_grain_knot"]
        top=v[v[:,2]>v[:,2].max()-4.56]
        low=stroke[stroke[:,2]<stroke[:,2].min()+3.5]
        hi=stroke[stroke[:,2]>stroke[:,2].max()-3.7]
        cloth_gap=near(top,low);join_gap=near(hi,knot)
        # The loop follows the axis between the near-surface fabric and bar knots.
        along=np.ptp(stroke[:,2]); width,thickness,height=np.ptp(v,axis=0)
        assert cloth_gap<1.14 and join_gap<1.04 and along>37. and height>56. and thickness>11.5,(name,cloth_gap,join_gap,along,width,thickness,height)
        assert seam[:,2].min()<v[:,2].min()+1.6 and seam[:,2].max()>v[:,2].max()-1.6
        cloths.append(dict(fabric_shape=name,body_span_mm=[float(width),float(thickness),float(height)],
          clear_separate_cord_height_mm=float(along),cloth_bottom_connector_local_mm=cloth_gap,top_knot_local_mm=join_gap))
    rotating=[Q[n] for n in Q if n.startswith("Spin_")]
    fixed=Q["Fixed_Laminated_birch_overhead_arm"]
    rotor_v=np.concatenate([v for v,t in rotating])
    upper=rotor_v[rotor_v[:,2]<498.99]
    rotor_r=float(np.linalg.norm(upper[:,:2],axis=1).max())
    # A global envelope mixes unrelated heights: the wide soft ornaments
    # end before the fixed birch comes inward above the narrower wood arms.
    # Use consecutive overlapping slabs and every vertex of each clipped
    # triangle. Convex radial norm has its slab maximum at these vertices;
    # on the fixed arm's negative-X half space, min abs(x) is linear.
    def mesh_slab(g,L,H):
        v,t=g
        if v[:,2].min()>H or v[:,2].max()<L:return np.empty((0,2))
        w=v[(v[:,2]>=L)&(v[:,2]<=H),:2]
        return np.concatenate((w,cut(t,L,2).reshape(-1,2),cut(t,H,2).reshape(-1,2)))
    clearance=[]
    heights=np.linspace(upper[:,2].min()-.103,499.013,69)
    for l,h in zip(heights[:-1],heights[1:]):
        A=mesh_slab(fixed,l-.00723,h+.00729)
        R=np.concatenate([mesh_slab(g,l-.00723,h+.00729) for g in rotating])
        assert len(A)>25 and np.all(A[:,0]<0.),(l,h,len(A))
        if len(R):clearance.append(float(-A[:,0].max()-np.linalg.norm(R,axis=1).max()))
    assert len(clearance)>=64 and min(clearance)>25.0 and max(clearance)>34.,(rotor_r,min(clearance),max(clearance),len(clearance))
    # Conservative angular-invariant mesh envelope, plus actual sample cloud
    # through 24 equal phase increments. The only overlapping Z range above
    # the open visual shade is the checked coaxial bearing/spindle.
    walk=[]
    for a in TAU*np.arange(25)/24.:
        R=np.asarray(((math.cos(a),-math.sin(a)),(math.sin(a),math.cos(a))))
        V=upper[:,:2]@R.T
        walk.append(float(np.linalg.norm(V,axis=1).max()))
    assert abs(max(walk)-rotor_r)<1.e-8 and upper[:,2].max()<499.
    max_bar=float(np.max([Q[n][0][:,2].max() for n in Q if n.startswith("Spin_") and "axle" not in n]))
    low_port=min(Q[n][0][:,2].min() for n in Q if n.startswith("Fixed_Outlet_arc"))
    assert low_port-max_bar>10.,(low_port,max_bar)
    V=np.concatenate([v for n,(v,t) in Q.items()])
    return dict(world_size_mm=np.ptp(V,axis=0).tolist(),rotating_mesh_part_count=len(rotating),
        bushing_axle_radial_probe_count=len(fit),actual_rotor_radial_gap_mm=[min(fit),max(fit)],
        acoustic_housing_empty_cavity_probe_count=len(cavity),cavity_radius_minus_bushing_mm=[min(cavity),max(cavity)],
        eight_true_vent_gap_probes=op,closed_vent_wall_counterproof_probes=closed,min_open_sample_width_mm=chut,
        digital_saddle=saddle,supported_pendants=cloths,independent_rotation_clearance_sections=len(clearance),
        turns_checked_degrees=360.,sample_angles=len(walk),radial_clearance_to_fixed_wood_mm=min(clearance),
        turning_subassembly_vertical_spacing_to_outlets_mm=low_port-max_bar,
        scope="Digital visual model. No physical fit, safety, installation, audio, manufacturing or force validation.")

def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,_,_ in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==45,(len(mesh),len(D))
    Q={};A={}
    for o in mesh:
        n=o.name.split(".")[0];k=D[n];v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices],dtype=np.float64)*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        q=topology(v,f);r=normals(v,f);vol0=vol(v,f)
        assert q==r==0 and vol0>.085 and np.isfinite(v).all(),(n,q,r,vol0)
        assert o.data.uv_layers and len(o.data.materials)==1
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(p.vertices) for p in o.data.loop_triangles];P=v[np.asarray(t)]
        else:P=triangles(v,f)
        Q[n]=(v,P);A[n]=dict(vertices=len(v),faces=len(f),non_two_incident_edges=q,reversed_local_edges=r,
            volume_mm3=vol0,dimensions_mm=np.ptp(v,axis=0).tolist(),material=k)
    assert set(Q)==set(D)
    result=dict(asset=ASSET,format=mode,objects=A,crib_mobile_orbit_and_aperture_proof=proof(Q),blender=bpy.app.version_string)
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
    by={o.name.split(".")[0]:o for o in parts}
    if view in ("use","mount"):
        pale=woven("Stage only / grade-toned birch rail",(.210,.134,.087),.62,0.,"wood")
        for name,g in stage_parts():props.append(obj(name,g,[pale]))
    if view=="orbit":
        for o in parts:
            if o.name.startswith("Spin_"):o.rotation_euler.z=PHI
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=14.,location=(0.,0.,-.0871))
    stage=bpy.data.materials.new("Stage only / deep mulberry cocoa review floor")
    stage.diffuse_color=(.035,.022,.030,1.);stage.use_nodes=True
    n=stage.node_tree.nodes;l=stage.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.035,.023,.031,1.);p.inputs["Roughness"].default_value=.855
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=714.;b.inputs["Strength"].default_value=.15;b.inputs["Distance"].default_value=.000112
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    lamps=(
        ("Raking window showing textile seams",(-.12,-.69,.85),102.,.33,.68,(1.,.936,.881)),
        ("Cream and walnut grazing edge",(.55,.43,.86),112.,.26,.62,(1.,.873,.737)),
        ("Low strength sky hue fill",(.73,-.54,.31),17.,.304,.364,(.894,.945,1.)),
        ("Very soft underside reflection",(-.39,.50,.264),11.,.313,.251,(1.,.89,.817)),
    )
    target=(-.03,-.014,.392) if view!="mount" else (-.278,0.,.09)
    for name,(x,y,z),e,w,h,col in lamps:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,y,z);aim(o,target)
    w=bpy.data.worlds.new("Stage only / soft earthy curtain surround");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.384,.305,.303,1.);p.inputs["Strength"].default_value=.088
    d=bpy.data.cameras.new("Evening Birch / branch, hanging toys and real spinner");d.type="ORTHO";d.clip_start=.001;d.clip_end=12.
    o=bpy.data.objects.new("Evening Birch / branch, hanging toys and real spinner",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(.62,-.943,.72);aim(o,(-.09,0.,.324));framed(o,parts,aspect)
    elif view=="use":
        o.location=(.50,-1.113,.63);aim(o,(-.086,-.015,.296));framed(o,parts+[props[0]],aspect)
    elif view=="detail":
        o.location=(.196,-.525,.587);aim(o,(0.,-.003,.527))
        focus=[p for n,p in by.items() if any(a in n for a in ("_music_housing_", "_axle","_Outlet_arc_","_Molded_musical_","_base_link","_sound_selector"))]
        framed(o,focus,aspect)
    elif view=="orbit":
        o.location=(.61,-.688,.223);aim(o,(0.,0.,.421))
        framed(o,[p for n,p in by.items() if n.startswith("Spin_") or "_music_housing_" in n],aspect)
    elif view=="stitch":
        o.location=(-.069,-.556,.414);aim(o,(-.142,0.,.369))
        framed(o,[by["Spin_Moon_woven_cushion"],by["Spin_Moon_continuous_bound_edge"]],aspect)
    else:
        o.location=(-.590,-.479,.239);aim(o,(-.288,-.018,.090))
        subset=[n for n in by if n.startswith("Fixed_") and any(t in n for t in ("_saddle","_clamp_","_Knob_","_grip","_contact"))]
        framed(o,[by[n] for n in subset],aspect)
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.58
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print(ASSET,"RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","use","orbit","stitch","mount"),nargs="?")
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
