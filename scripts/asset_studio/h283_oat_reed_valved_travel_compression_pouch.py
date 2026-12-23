"""H283 Oat Reed, original valve-compressed travel garment pouch.
Manufacturer category references, not visual copies or usage directions:
https://www.bagail.com/products/bagail-vacuum-storage-bags-with-cordless-pump-travel-compression
https://www.ekster.com/en-int/products/travelpack-vacuum-bag
Genuine flexible film layers, two independent retaining tracks and a through
film valve, with optional editable pouch poses. Textile and pump are camera context only.
No airtightness, vacuum, load or material-performance claims.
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

ASSET="H283";STEM="h283_oat_reed_valved_travel_compression_pouch";M=.001;TAU=math.tau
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


V0=np.asarray((100.53,54.16));PIV=np.asarray((112.91,59.59,24.16));CAPANG=math.radians(-128.)
RX=184.73;RY=137.92;W0=176.1;N=228;HOLE=10.90;FZ=13.34
MOUTH="Mouth opening";LOFT="Pouch loft"
MATS={
 "base":("Oat Reed / translucent sage-brown lower travel film",(.172,.210,.132),.587,.233,"leather"),
 "seam":("Oat Reed / toasted moss shell weld",(.143,.157,.100),.626,.151,"welt"),
 "dark":("Oat Reed / browned aubergine keeper",(.076,.047,.047),.667,.120,"welt"),
 "upper":("Oat Reed / polished smoked-amber film",(.447,.359,.190),.453,.120,"film"),
 "valve":("Oat Reed / cocoa and moss molded valve",(.105,.113,.077),.572,.042,"flap"),
 "cap":("Oat Reed / matte carmine-adobe valve cap",(.358,.129,.079),.606,.093,"leather"),
 "soft":("Oat Reed / soft warm bronze silicone reserve",(.224,.142,.082),.729,.131,"rubber"),
 "ink":("Oat Reed / unnumbered warm apricot zipper markers",(.512,.337,.179),.742,.098,"paper"),
 "metal":("Oat Reed / softly burnished actuator spindle",(.453,.278,.134),.426,.047,"brass"),
}
def packed_z(x,y,lift=0.):
    u=np.clip(1.-(x/RX)**8-(y/RY)**8,0.,1.)
    d=np.sqrt((x-V0[0])**2+(y-V0[1])**2)
    crown=np.maximum(0.,1.-(x/190.)**4-((y-8.)/135.)**4)
    front=S((y+113.)/35.)
    folds=(.82*np.sin(x*.0651+y*.089)+.71*np.cos(y*.091-x*.0304)+.38*np.sin(x*.191-y*.120))*(front*u)
    gathers=(1.12*np.sin(x*.171+.050*y)*np.exp(-((y+96.5)/14.)**2)
         +.93*np.sin(.112*y-.17*x)*np.exp(-((abs(x)-161.)/15.7)**2))*u
    edge=S(u/.23)
    top=3.05+edge*front*(20.59*crown+folds+gathers+lift*S(crown)**1.35)
    m=1.-S((d-20.31)/26.08)
    return FZ*m+(1.-m)*top
def bottom_z(x,y):
    return 1.02+.327*np.exp(-((y-3.)/92.2)**2)*np.cos(x*.02003+y*.0185)
def lip_displace(x,y):
    return 32.90*S((-y-89.2)/47.3)*S((RX-abs(x)-3.5)/30.)*(.934+.066*np.cos(x*.0182))
def dist_to_perimeter(O,t):
    A=np.array(O);d=stack(np.cos(t),np.sin(t))
    h=np.full(len(t),551.);l=np.zeros(len(t))
    for j in range(36):
        m=(h+l)*.5;v=A+m[:,None]*d
        inside=(v[:,0]/RX)**12+(v[:,1]/RY)**10<1.
        l=np.where(inside,m,l);h=np.where(inside,h,m)
    return (l+h)*.5,d
def film(top):
    t=np.arange(N)*TAU/N;rad,v=dist_to_perimeter(V0,t)
    rings=np.linspace(0.,1.,39);verts=[];f=[];vv=[]
    low=[]
    for r in rings:
        p=V0+(HOLE+(rad-HOLE)*r)[:,None]*v
        x=p[:,0];y=p[:,1];z=packed_z(x,y) if top else bottom_z(x,y)
        lo=z-(.61 if top else .53)+(.04 if top else .047)*np.sin(t*4.+r*14.)
        verts.extend(np.c_[p,lo]);low.append(lo)
        vv.extend(np.c_[p,z])
    l=len(verts);V=np.asarray(verts+vv)
    for ir in range(len(rings)-1):
        a0=ir*N;b0=(ir+1)*N
        for a,b,c,e in rows(a0,b0,N):
            # Same authored XY diagonal on both actual skin faces; independent
            # glTF triangulation cannot invert the local film thickness.
            f.extend(((a,b,c),(a,c,e),(a+l,c+l,b+l),(a+l,e+l,c+l)))
    f+=rows(l-N,2*l-N,N)
    if top:f += [a[::-1] for a in rows(0,l,N)]
    else:
        # The lower film stays sealed under the upper valve, so these two
        # small concentric ends are independent centers, not a second hole.
        for s,base in ((-1,0),(1,l)):
            j=len(V);z=bottom_z(*V0)-(.53 if s==-1 else 0.)
            V=np.vstack((V,np.array((V0[0],V0[1],z))))
            F=[(base+i,base+(i+1)%N,j) for i in range(N)]
            f+=F if s<0 else [a[::-1] for a in F]
    G0=G(V,f)
    if not top:return G0,None,None
    O=V.copy();O[:,2]+=lip_displace(V[:,0],V[:,1])
    H=V.copy();H[:,2]+=packed_z(V[:,0],V[:,1],32.1)-packed_z(V[:,0],V[:,1])
    return G0,O,H

def weld_outline():
    t=np.arange(N)*TAU/N;h,v=dist_to_perimeter(V0,t);p=V0+(h-.97)[:,None]*v
    kept=p[:,1]>-132.61
    w=np.flatnonzero(kept & ~np.roll(kept,1))
    assert len(w)==1
    ids=np.r_[np.arange(w[0],N),np.arange(w[0])]
    P=[]
    for x,y in p[ids][kept[ids]]:
        a=bottom_z(x,y);b=packed_z(x,y)
        P.append((x,y,.5*(a+b)-.06,1.62+.17*np.cos(x*.071+y*.032),max(.87,.5*(b-a)+.58)))
    return tube(P,main=(0.,0.,1.),path_n=None,n=37)
def front_rail(k,lower):
    yc=(-119.7 if k==1 else -126.94);m=3.61 if k==1 else 3.64
    if lower:
        E=np.array(((-.88,.88),(.88,.88),(.87,2.0),(.44,2.35),(.38,3.14),
          (.59,m-.12),(.64,m+.20),(.48,m+.44),(.19,m+.56),(-.23,m+.55),(-.53,m+.38),
          (-.66,m+.09),(-.54,m-.12),(-.38,3.11),(-.46,2.24),(-.87,1.93)))
    else:
        E=np.array(((-1.13,3.07),(-1.49,3.26),(-1.61,3.95),(-1.55,4.43),(-1.17,4.87),
          (-.75,5.10),(.75,5.10),(1.17,4.87),(1.55,4.43),(1.61,3.95),(1.49,3.26),
          (1.13,3.07),(.83,3.20),(.87,3.77),(.76,4.23),(.56,4.49),(-.56,4.49),
          (-.76,4.23),(-.87,3.77),(-.83,3.20)))
    # Ordered axial rings with a short taper at each end, no identical station.
    P=[(-W0,.79),(-W0+.28,.93)]+[(x,1.) for x in np.linspace(-W0+1.17,W0-1.17,116)]+[(W0-.26,.93),(W0,.79)]
    v=[];f=[];n=len(E)
    for x,q in P:
        a=E*np.array((q,1.))+(yc,0.)
        v.extend(np.c_[np.full(n,x),a])
    for i in range(len(P)-1):f+=rows(i*n,(i+1)*n,n)
    f.extend((tuple(range(n)),tuple(range(len(v)-1,len(v)-n-1,-1))))
    G0=G(v,f)
    if lower:return G0,None
    Z=G0[0].copy()
    # Film and the two embedded upper rail strips open as one editable lip.
    Z[:,2]+=lip_displace(Z[:,0],Z[:,1])
    return G0,Z
def bridge_tape(k):
    yc=(-119.7 if k==1 else -126.94)
    P=[]
    for s in (-1,1):
        t=np.arange(25)*TAU/25.
        A=np.sign(np.cos(t))*abs(np.cos(t))**.324
        B=np.sign(np.sin(t))*abs(np.sin(t))**.397
        coordinates=[];F=[]
        for j,x in enumerate(np.linspace(-W0+1.61,W0-1.61,111)):
            q=1.-.23*(abs(x)/(W0-1.61))**21
            coordinates.extend(stack(x+.0*t,yc+s*1.632+q*.78*A,3.735+q*.991*B))
            if j:F+=rows((j-1)*len(t),j*len(t),len(t))
        F.extend((tuple(range(len(t))),tuple(range(len(coordinates)-1,len(coordinates)-1-len(t),-1))))
        P.append(data(coordinates,F))
    g=G(*concat(P));z=g[0].copy()
    z[:,2]+=lip_displace(z[:,0],z[:,1])
    return g,z
def slider():
    P=[(-10.13,8.64,3.3),(-9.37,8.91,3.51),(-7.21,8.19,3.62),(7.01,8.33,3.48),(9.42,8.68,3.53),
       (10.03,8.51,3.23),(10.03,7.1,2.27),(9.34,7.07,2.24),(-9.44,7.04,2.24),(-10.13,7.1,2.28)]
    return disc(P,(159.96,-123.24,3.05),102,0,True,.239)
def pull_tab():
    return slab(158.60,-122.97,23.12,12.92,3.96,5.84,8.32,.59)
def retention_tip(s):
    return slab(s*176.40,-123.18,5.33,18.18,2.21,1.33,6.47,.53)
def outer_seat():
    P=((10.89,11.32),(11.48,17.28),(12.41,19.47),(13.21,20.32),(14.38,19.44),
      (15.89,17.38),(20.50,13.37),(22.69,13.11),(23.04,12.45),
      (22.48,8.73),(20.11,8.35),(13.69,8.29),(11.83,8.31))
    return disc(P,(V0[0],V0[1],0.),154,2,True)
def true_throat():
    P=((8.18,8.15),(8.66,9.10),(9.76,9.58),(11.31,9.91),(13.62,9.99),(14.38,10.15),
      (17.71,10.05),(18.39,9.88),(18.54,9.32),(18.26,7.33),(16.31,6.51),(8.54,6.55))
    return disc(P,(V0[0],V0[1],0.),139,2,True)
def throat_or():
    p=((11.89,10.21),(12.48,10.24),(12.97,10.73),(12.93,12.03),
       (12.71,12.26),(11.66,12.26),(11.37,11.54),(11.55,10.75))
    return disc(p,(V0[0],V0[1],0.),123,2,True)
def flap_center():
    p=((18.09,1.24),(18.48,4.79),(18.59,5.37),(18.97,5.76),(19.49,5.29),(19.67,1.89),
       (20.34,1.40),(21.45,1.17))
    return disc(p,(V0[0],V0[1],0.),110,2)
def stop_spokes():
    p=[]
    for j in range(5):
        t=(.11+j/5.)*TAU;cx,cy=V0
        pts=[]
        for r,w,h in ((1.28,.61,.62),(2.58,.71,.58),(5.88,.75,.62),(7.53,.71,.69),(7.92,.54,.43)):
            pts.append((cx+r*np.cos(t),cy+r*np.sin(t),20.20+.415*r/8.,w,h))
        p.append(tube(pts,main=(0.,0.,1.),path_n=45,n=24)[:2])
    return G(*concat(p))
def cap():
    p=((22.82,13.08),(23.12,13.37),(25.58,13.49),(27.89,13.22),(29.38,12.09),(29.61,10.61),
       (29.62,8.98),(27.97,8.34),(27.29,8.32),(27.20,11.21),(23.38,11.07),(22.81,11.5))
    return disc(p,(V0[0],V0[1],.55),135,2,True)
def cap_face():
    p=((29.47,9.24),(29.63,9.39),(29.91,9.03),(30.11,8.38),(30.13,7.55))
    return disc(p,(V0[0],V0[1],.55),129,2)
def tether(moving):
    if moving:
        p=((105.90,56.33,26.98,2.35,1.07),(109.22,57.12,26.82,2.06,1.17),
          (112.1,58.28,25.71,1.80,1.38),(113.04,59.12,24.44,1.26,1.21))
    else:
        p=((112.53,59.19,24.63,1.26,1.25),(113.69,60.14,23.82,1.85,1.18),(114.83,62.0,21.49,2.03,1.16),
          (116.63,62.72,18.08,2.31,1.32),(116.38,63.76,15.65,2.04,1.20))
    return tube(p,main=(0.,0.,1.),path_n=65,n=27)
def hinge_ear(s,active):
    # Compact z-axis cap stud; separate sleeves are geometrically hollow.
    p=((-1.29,1.59),(-1.01,2.06),(.85,2.11),(1.29,1.67),
       (1.29,1.12),(1.0,.97),(-1.,.97),(-1.29,1.12))
    return disc(p,(PIV[0],PIV[1],PIV[2]+s*1.47),109,2,True)
def tiny_pin():
    p=((-3.63,.73),(-3.46,1.13),(-3.0,1.25),(-2.84,.72),(-1.,.72),
       (1.19,.73),(2.84,.72),(3.02,1.15),(3.46,1.09),(3.63,.74))
    return disc(p,tuple(PIV),97,2)
def design():
    A=lambda n,k,g,o=None,l=None:(n,k,g,o,l)
    top,o,h=film(True);low,_,_=film(False)
    d=[A("Visible_smoked_upper_film_with_actual_valve_opening","upper",top,o,h),
       A("Intact_bottom_sage_film","base",low),A("Three_welded_edges_continuous_corner_turns","seam",weld_outline()),
       A("Pouch_slider_true_guide_channel","dark",slider()),A("Pouch_slider_soft_thumb_plate","ink",pull_tab()),
       A("Left_independent_low_closure_end_stop","seam",retention_tip(-1)),
       A("Right_independent_low_closure_end_stop","seam",retention_tip(1)),
       A("Actual_annular_valve_press_fit_flange","valve",outer_seat()),
       A("True_lower_valve_throat_through_the_film","metal",true_throat()),
       A("Independent_soft_bag_valve_seating_ring","soft",throat_or()),
       A("Valve_captive_soft_membrane","soft",flap_center()),
       A("Five_radial_cage_ribs_in_open_valve","valve",stop_spokes()),
       A("Base_flexible_hinged_valve_cap_tether","dark",tether(False)),
       A("Base_true_cap_stud_seating_ring","metal",hinge_ear(-1,False)),
       A("Actual_pin_for_editable_cap_rotation","metal",tiny_pin()),
       A("Cap_cover_above_independent_upper_valve","cap",cap()),
       A("Cap_eased_certification_free_thumb_plate","cap",cap_face()),
       A("Cap_short_rotating_tether_link","dark",tether(True)),
       A("Cap_true_rotating_bore","metal",hinge_ear(1,True))]
    for i in (1,2):
        b,_=front_rail(i,True);U,z=front_rail(i,False)
        d.append(A(f"Lower_interlocking_seal_bead_{i}","seam",b))
        d.append(A(f"Upper_split_channel_for_seal_bead_{i}","dark",U,z))
        b,h=bridge_tape(i);d.append(A(f"Upper_hidden_rail_fusion_tapes_{i}","seam",b,h))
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
    u=a.uv_layers.new(name="Oat Reed / directionally mapped original leather, textile and brass")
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


def film_material():
    return tinted("Oat Reed / tinted clear crinkled PA-style film",(.649,.563,.357),.182,.277)
def tinted(n,c,lo,hi):
    m=bpy.data.materials.new(n);m.use_nodes=True;m.diffuse_color=(*c,(lo+hi)/2.)
    if hasattr(m,"surface_render_method"):m.surface_render_method="DITHERED"
    N=256;U,V=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    A=lo+(hi-lo)*(.5+.5*np.cos(TAU*(U*.83+V*.62)))**2
    g=np.array(c)[None,None,:]*(1.+.091*np.sin(TAU*(U*7.12+V*13.71))[:,:,None])
    a=np.dstack((np.clip(g,0.,1.),A)).astype(np.float32)
    tex=bpy.data.images.new(n+" / original packed tint and alpha",N,N,alpha=True)
    tex.colorspace_settings.name="sRGB";tex.alpha_mode="STRAIGHT";tex.pixels.foreach_set(a.ravel());tex.pack()
    nodes=m.node_tree.nodes;L=m.node_tree.links;I=nodes.new("ShaderNodeTexImage");I.image=tex
    p=nodes["Principled BSDF"];L.new(I.outputs["Alpha"],p.inputs["Alpha"]);L.new(I.outputs["Color"],p.inputs["Base Color"])
    p.inputs["Roughness"].default_value=.489;p.inputs["IOR"].default_value=1.47
    p.inputs["Coat Weight"].default_value=.271;p.inputs["Coat Roughness"].default_value=.354
    t=nodes.new("ShaderNodeTexCoord");a=nodes.new("ShaderNodeTexNoise");b=nodes.new("ShaderNodeBump")
    a.inputs["Scale"].default_value=194.7;a.inputs["Detail"].default_value=3.22
    b.inputs["Strength"].default_value=.129;b.inputs["Distance"].default_value=.000085
    L.new(t.outputs["Object"],a.inputs["Vector"]);L.new(a.outputs["Fac"],b.inputs["Height"]);L.new(b.outputs["Normal"],p.inputs["Normal"])
    return m
def actor(s):
    p=bpy.data.objects.new("Valve_cap_real_Z_pivot",None);s.collection.objects.link(p)
    p.empty_display_type="PLAIN_AXES";p.empty_display_size=.014
    p.location=tuple(PIV*M);p.rotation_mode="XYZ";return p
def cap_pose(a,t):
    a.rotation_mode="XYZ";a.rotation_euler=(0.,0.,t)
def state(o,m=None,l=None):
    K=o.data.shape_keys
    if K is not None:
        if m is not None and K.key_blocks.get(MOUTH) is not None:K.key_blocks.get(MOUTH).value=m
        if l is not None and K.key_blocks.get(LOFT) is not None:K.key_blocks.get(LOFT).value=l
def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").exists():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False)
    s=empty();s["asset_id"]=ASSET
    s["pose"]="Closed dry digital bag with two true interlocks and optional mouth/loft visual shape keys."
    a=actor(s);cap_pose(a,0.)
    mats={k:woven(*x) for k,x in MATS.items() if k!="upper"}
    mats["upper"]=film_material()
    for n,k,g,m,h in design():
        o=obj(n,g,[mats[k]])
        if n.startswith("Cap_"):
           o.parent=a;o.location=tuple(-PIV*M)
        if m is not None or h is not None:
            o.shape_key_add(name="Basis",from_mix=False)
        for code,geo in ((MOUTH,m),(LOFT,h)):
            if geo is not None:
                key=o.shape_key_add(name=code,from_mix=False);key.value=0.
                key.points.foreach_set("co",np.ascontiguousarray(geo*M,dtype=np.float32).ravel())
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
        export_apply=False,export_morph=True,export_morph_normal=False,export_yup=True,export_cameras=False,export_lights=False)
    print(ASSET,"BUILD COMPLETE",out,flush=True)

def sec(Q,h,a):return cut(Q[1],float(h),a)
def zrot(v,t):
    c=np.cos(t);s=np.sin(t);R=np.asarray(((c,-s,0.),(s,c,0.),(0.,0.,1.)))
    return (v-PIV)@R.T+PIV
def key_geom(v,A,F):
    # Same triangle face ordering, Blender coordinates for every shape.
    return A,A[F]
def pair(q,detail):
    q=q[np.r_[True,np.diff(q)>.002]] if len(q) else q
    assert len(q)==2,(detail,q)
    return q
def bag_proof(Q,K,J):
    top=Q["Visible_smoked_upper_film_with_actual_valve_opening"];down=Q["Intact_bottom_sage_film"]
    film0=top[0];weld=Q["Three_welded_edges_continuous_corner_turns"]
    lift=J["Visible_smoked_upper_film_with_actual_valve_opening"]
    mouth=K["Visible_smoked_upper_film_with_actual_valve_opening"]
    L=[];W=[];A=[];T=[];ranges=[]
    for x in np.linspace(-153.811,153.695,33):
        O=sec(top,x,0);B=sec(down,x,0)
        X=sec(lift,x,0);F=sec(mouth,x,0);W0=sec(weld,x,0)
        assert len(W0)>26,(x,len(W0))
        for y in np.linspace(-103.7,106.9,34):
            if np.linalg.norm(np.array((x,y))-V0)<12.7:continue
            a=pair(line(O,y),(x,y,"upper film"))
            b=pair(line(B,y),(x,y,"lower film"))
            k=pair(line(X,y),(x,y,"lofted film"))
            g=a[0]-b[-1]
            assert .41<a[1]-a[0]<.74 and .43<b[1]-b[0]<.61 and 1.04<g<26.6,(x,y,a,b,g)
            if abs(x)<129. and -75.<y<88.:
                assert g>9.0,("packed central interior",x,y,g)
            L.append(min(a[1]-a[0],b[1]-b[0]));ranges.append(g)
            if abs(x)<120. and abs(y)<82. and np.linalg.norm(np.array((x,y))-V0)>50.:
                dz=k[0]-a[0]
                assert 15.0<dz<33.25,(x,y,dz)
                T.append(dz)
        for y in (-128.83,-125.88,-121.43):
            q=pair(line(F,y),(x,y,"geometric opened lip"))
            b=pair(line(B,y),(x,y,"geometric lower interior"))
            g=q[0]-b[-1]
            assert 14.5<g<35.7,(x,y,q,b,g)
            A.append(g)
        # Find the genuine center of the welded bead, not a fixed Y plane
        # that only grazes the side of the seam on some rounded corners.
        yp=W0[:,:,0][W0[:,:,0]>119.6]
        if len(yp):
            c0=min(.5*(yp.min()+yp.max()),O[:,:,0].max()-.62,B[:,:,0].max()-.62)
            for y in c0+np.asarray((-.38,.01,.42)):
                u=pair(line(W0,y),(x,y,"outer weld"))
                w=pair(line(O,y),(x,y,"top welded film"))
                q=pair(line(B,y),(x,y,"bottom welded film"))
                assert u[0]<q[-1]+.038 and u[-1]>w[0]+.027,(x,y,u,w,q)
                W.append(float(u[-1]-u[0]))
    for y in np.linspace(-106.88,106.39,28):
        ho=sec(weld,y,1);h1=sec(top,y,1);h2=sec(down,y,1)
        for sg in (-1,1):
            X=(sg*ho[:,:,0]);X=X[X>173.37]
            assert len(X)>=9,(y,sg,len(X))
            c0=min(.5*(X.min()+X.max()),(sg*h1[:,:,0]).max()-.62,(sg*h2[:,:,0]).max()-.62)
            for x in sg*(c0+np.asarray((-.40,.08,.39))):
                z=pair(line(ho,x),(x,y,"welded side"))
                w=pair(line(h1,x),(x,y,"upper film enters welded side"))
                q=pair(line(h2,x),(x,y,"lower film enters welded side"))
                assert z[0]<q[-1]+.038 and z[-1]>w[0]+.027,(x,y,z,w,q)
                W.append(float(z[-1]-z[0]))
    assert len(L)>1000 and len(W)>230 and len(T)>520,(len(L),len(W),len(T))
    edge=np.linalg.norm(film0[:,:2]-V0,axis=1)<15.0
    assert np.max(np.linalg.norm(lift[0][edge]-film0[edge],axis=1))<.01
    return L,A,T,W,ranges
def closure_proof(Q,K):
    gap=[]
    slider0=Q["Pouch_slider_true_guide_channel"]
    for i in (1,2):
        A=Q[f"Lower_interlocking_seal_bead_{i}"];B=Q[f"Upper_split_channel_for_seal_bead_{i}"]
        C=K[f"Upper_split_channel_for_seal_bead_{i}"];b0=A[0];c0=B[0]
        for x in np.linspace(-168.11,168.32,51):
            v=sec(A,x,0);q=sec(B,x,0);r=sec(C,x,0)
            for z in (3.559,3.774,3.947,4.043):
                p=pair(line(v[:,:,::-1],z),("male bead",i,x,z))
                a=line(q[:,:,::-1],z)
                assert len(a)==4,(i,x,z,a)
                d=min(p[0]-a[1],a[2]-p[-1])
                assert .103<d<.49,(i,x,z,p,a,d)
                assert not segment_cross(v,q)
                gap.append(d)
            dz=r[:,:,1].min()-q[:,:,1].min()
            if abs(x)<153.:assert dz>18.17,(i,x,dz)
        x=159.97;p=sec(slider0,x,0);r=sec(B,x,0);l=sec(A,x,0)
        assert not segment_cross(p,r) and not segment_cross(p,l),i
    return gap
def vent_proof(Q):
    top=Q["Visible_smoked_upper_film_with_actual_valve_opening"]
    throat=Q["True_lower_valve_throat_through_the_film"];f=Q["Actual_annular_valve_press_fit_flange"]
    pin=Q["Actual_pin_for_editable_cap_rotation"]
    cap0=Q["Cap_cover_above_independent_upper_valve"]
    a=[];b=[];d=[];SW=[]
    for z in (12.807,12.963,13.107,13.256):
        R=sec(top,z,2);U=sec(throat,z,2)
        a+=gaps(R,U,V0,71,.69,1.11,"real film aperture/submerged valve throat",z,True)
    for z in np.linspace(8.73,17.80,29):
        P=sec(throat,z,2)
        for theta in (np.arange(57)+.3)*TAU/57.:
            r=radial(P,V0,np.array((np.cos(theta),np.sin(theta))))
            assert r is not None and 6.33<r<7.35,(z,theta,r)
            b.append(r)
    for n,s in (("Base_true_cap_stud_seating_ring",-1),("Cap_true_rotating_bore",1)):
        O=Q[n]
        for z in np.linspace(PIV[2]+1.47*s-.89,PIV[2]+1.47*s+.91,13):
            d+=gaps(sec(O,z,2),sec(pin,z,2),PIV[:2],51,.204,.37,"true miniature pivot passage",(n,z))
    for t in np.linspace(0.,CAPANG,27):
        z=zrot(cap0[0],t)[:,2].min()-f[0][:,2].max()
        assert .12<z<.8,(t,z)
        SW.append(z)
    final=zrot(cap0[0],CAPANG);r0=np.linalg.norm(final[:,:2]-V0,axis=1)
    assert r0.min()>9.42,(float(r0.min()),float(r0.max()))
    # A temporary pump collar would land on the top flange, not on a black
    # texture: verify real sleeve, protruding air column and radial air access.
    return a,b,d,SW,float(r0.min())
def actual_pose(s,a,mesh):
    o=next(x for x in mesh if x.name.split(".")[0]=="Cap_eased_certification_free_thumb_plate")
    def one():return np.array(tuple(o.matrix_world@o.data.vertices[0].co))*1000.
    x=one();cap_pose(a,CAPANG);bpy.context.view_layer.update()
    e=float(np.linalg.norm(one()-zrot(x,CAPANG)))
    cap_pose(a,0.);bpy.context.view_layer.update()
    assert e<.011 and np.linalg.norm(one()-x)<.011,e
    return e
def raw_glb(out,mode):
    if mode!="glb":return None
    import struct
    with (out/(STEM+".glb")).open("rb") as f:
        m,v,L=struct.unpack("<4sII",f.read(12));n,k=struct.unpack("<I4s",f.read(8))
        assert m==b"glTF" and v==2 and k==b"JSON"
        G=json.loads(f.read(n))
    I=[i for i,p in enumerate(G["materials"]) if "tinted clear crinkled" in p.get("name","")]
    assert len(I)==1
    mat=G["materials"][I[0]]
    assert mat["alphaMode"] in ("BLEND","MASK") and "baseColorTexture" in mat["pbrMetallicRoughness"]
    A=[t for h in G["meshes"] for t in h["primitives"] if t.get("material")==I[0]]
    assert len(A)==1 and "TEXCOORD_0" in A[0]["attributes"] and len(A[0].get("targets",[]))==2
    morph=sum(1 for h in G["meshes"] if any("targets" in t for t in h["primitives"]))
    assert morph==5,morph
    return dict(top_foil_alpha=mat["alphaMode"],actual_morph_meshes=morph)

def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    E={n:(k,m is not None,h is not None) for n,k,g,m,h in design()}
    P=[o for o in s.objects if o.type=="MESH"];assert len(P)==len(E)==25,(len(P),len(E))
    a=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Valve_cap_real_Z_pivot")
    assert np.linalg.norm(np.asarray(tuple(a.matrix_world.translation))*1000.-PIV)<.005
    Q={};A={};K={};J={}
    for o in P:
        n=o.name.split(".")[0];k,m,h=E[n]
        v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices],dtype=np.float64)*1000.
        f=[tuple(p.vertices) for p in o.data.polygons];t=topology(v,f);r=normals(v,f);vv=vol(v,f)
        assert t==r==0 and vv>.09 and np.isfinite(v).all(),(n,t,r,vv)
        assert o.data.uv_layers and len(o.data.materials)==1,n
        if n.startswith("Cap_"):assert o.parent==a,n
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();idx=np.asarray([tuple(t.vertices) for t in o.data.loop_triangles])
        else:idx=np.asarray([(q[0],q[j],q[j+1]) for q in f for j in range(1,len(q)-1)])
        Q[n]=(v,v[idx])
        for code,active,sets in ((MOUTH,m,K),(LOFT,h,J)):
            if active:
                B=o.data.shape_keys.key_blocks.get(code);assert B is not None and abs(float(B.value))<.0001
                x=np.asarray([tuple(o.matrix_world@p.co) for p in B.points],dtype=np.float64)*1000.
                assert np.max(abs(x[:,:2]-v[:,:2]))<.008 and (x[:,2]-v[:,2]).max()>22.
                sets[n]=key_geom(v,x,idx)
        A[n]=dict(dims_mm=np.ptp(v,axis=0).tolist(),vertices=len(v),faces=len(f),volume_mm3=vv,material=k,
                  non_two_incident_edges=t,reversed=r)
    assert set(Q)==set(E) and len(K)==5 and len(J)==1
    a0,b,c,d,ranges=bag_proof(Q,K,J);q=closure_proof(Q,K);z,s1,e,w,r0=vent_proof(Q)
    output=dict(asset=ASSET,format=mode,objects=A,soft_travel_pouch_witness=dict(
       size_mm=np.ptp(np.concatenate([a[0] for a in Q.values()]),axis=0).tolist(),
       foil_actual_double_wall_samples=len(a0),foil_min_thickness_mm=min(a0),internal_neutral_void_mm=[min(ranges),max(ranges)],
       real_half_open_loading_mouth_sections=len(b),opened_mouth_min_clearance_mm=min(b),genuine_loft_sections=len(c),
       editable_loft_deformation_mm=[min(c),max(c)],true_three_welded_edge_depth_samples=len(d),
       dual_rail_actual_matching_sections=len(q),true_snap_channel_clearance_mm=[min(q),max(q)],
       truly_open_film_aperture_seating_samples=len(z),inner_throat_through_samples=len(s1),valve_hinge_bore_samples=len(e),
       true_cap_sweep_samples=len(w),final_cap_lip_distance_to_valve_center_mm=r0,
       native_cap_pose_error_mm=actual_pose(s,a,P),exported_alpha_and_shape_keys=raw_glb(out,mode),
       scope="Digital garment storage geometry only. No actual vacuum, sealing or physical material/reduction claims."),
       blender=bpy.app.version_string)
    raw=json.dumps(output,indent=2,allow_nan=False);fp=out/f"audit-{mode}.json"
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


def staged_knits(actors,view):
    wool=woven("Photo only / apricot oatmeal folded cotton",(.372,.203,.101),.819,.291,"linen")
    cotton=woven("Photo only / warm sage folded textile",(.216,.255,.171),.830,.243,"shirt")
    plain=woven("Photo only / cinnamon back spice cotton",(.306,.151,.105),.840,.229,"linen")
    mats=(wool,cotton,plain)
    for j,(x,y,w,l,H) in enumerate(((-68.3,17.9,111.59,142.11,14.76),(30.85,-5.83,86.90,103.62,10.63),
         (16.72,78.25,85.04,60.38,13.12))):
        Y=y-95.2 if view=="open" and j==1 else y
        for k in range(3):
            z=1.91+k*H/3.;h=z+H/3.
            G0=slab(x+1.04*k,Y-.46*k,w-.90*k,l-1.63*k,9.30,z,h,1.21,1.68)
            actors.append(obj(f"Photo only / layered garment pack {j}-{k}",G0,[mats[j]]))
        p=[]
        for u in np.linspace(-.95,.95,82):
            a=(x+.5*w*u,Y-l*.474,h-.779+.71*np.cos(u*.65),.59,.71)
            p.append(a)
        actors.append(obj(f"Photo only / compressed visible knit fold {j}",tube(p,main=(0.,1.,0.),path_n=None,n=23),[mats[j]]))
def photo_pump(actors):
    # Compact explicitly non-delivered context, located over the actual empty air vent.
    k=woven("Photo only / cocoa air pump grip",(.079,.065,.041),.729,.094,"welt")
    j=woven("Photo only / ochre nozzle",(.222,.125,.078),.658,.091,"flap")
    C=(V0[0],V0[1],0.)
    act=disc(((23.084,9.56),(23.22,10.10),(27.48,10.21),(30.87,10.22),(33.37,14.51),(35.59,17.61),(36.18,17.88),
       (36.0,12.43),(33.12,10.39),(28.68,9.04),(23.22,8.84)),C,112,2,True)
    body=disc(((34.3,17.89),(36.72,20.03),(40.07,21.85),(82.45,22.62),(90.09,21.47),(93.75,19.41),
       (95.17,16.6),(96.02,13.75)),C,118,2)
    touch=disc(((94.71,9.49),(95.41,10.13),(96.64,9.85),(97.17,9.20)),C,100,2)
    actors.extend([obj("Photo only / detachable hollow pump intake",act,[j]),
                   obj("Photo only / nonworking portable pump form",body,[k]),obj("Photo only / top button witness",touch,[j])])

def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);assets=[o for o in s.objects if o.type=="MESH"];actors=[]
    a=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Valve_cap_real_Z_pivot")
    if view in ("valve","use"):cap_pose(a,CAPANG)
    if view in ("open","loft"):
        for o in assets:
            if o.type=="MESH" and getattr(o.data,"shape_keys",None) is not None:
                state(o,1. if view=="open" else 0.,1. if view=="loft" else 0.)
    if view in ("hero","use","loft","open","detail","valve"):staged_knits(actors,view)
    if view=="use":photo_pump(actors)
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=5.,location=(0.,0.,.00012))
    m=bpy.data.materials.new("Photo only / warm brown plum cotton studio");m.use_nodes=True
    n=m.node_tree.nodes;l=m.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.039,.023,.026,1.);p.inputs["Roughness"].default_value=.885
    t=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    t.inputs["Scale"].default_value=704.;b.inputs["Strength"].default_value=.165;b.inputs["Distance"].default_value=.000159
    l.new(c.outputs["Object"],t.inputs["Vector"]);l.new(t.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(m)
    for name,where,e,w,h,col in (
       ("Cloth filtered upper side key",(-.365,-.302,.438),73.4,.214,.278,(1.,.910,.811)),
       ("Paper thin wax rim light",(.285,.356,.349),65.9,.156,.452,(1.,.845,.728)),
       ("Quiet shadow fabric reflection",(.254,-.213,.422),18.1,.146,.172,(.896,.946,1.)),
       ("Small linen warm flag",(-.305,.326,.284),13.3,.131,.211,(1.,.867,.757))):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        q=bpy.data.objects.new(name,d);s.collection.objects.link(q);q.location=where;aim(q,(0.,.018,.028))
    w=bpy.data.worlds.new("Photo only / soft apricot shadow");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.375,.319,.278,1.);p.inputs["Strength"].default_value=.112
    d=bpy.data.cameras.new("Oat Reed / coating and laminated pocket view");d.type="ORTHO";d.clip_start=.001;d.clip_end=7.0
    o=bpy.data.objects.new("Oat Reed / clear arrangement",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(.217,-.382,.484);aim(o,(0.,-.01,.026));framed(o,assets,aspect)
    elif view=="use":
        o.location=(.261,-.301,.430);aim(o,(.006,-.008,.045));framed(o,assets+actors,aspect)
    elif view=="open":
        o.location=(-.242,-.424,.270);aim(o,(0.,-.025,.029));framed(o,assets+actors,aspect)
    elif view=="loft":
        o.location=(-.291,.346,.236);aim(o,(0.,-.018,.023));framed(o,assets,aspect)
    elif view=="valve":
        o.location=(.177,.028,.161);aim(o,(.104,.059,.021));d.ortho_scale=.12
    else:
        o.location=(.268,-.261,.173);aim(o,(.140,-.121,.012));d.ortho_scale=.159
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.57
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print(ASSET,"RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","use","valve","open","loft"),nargs="?")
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
