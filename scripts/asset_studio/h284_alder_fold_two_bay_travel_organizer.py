"""H284 Alder Fold, original non-compression travel garment organizer.
Product class references, not design copies:
https://www.thule.com/en-us/luggage/travel-organizers/thule-cleandirty-packing-cube-_-3205567
https://eaglecreek.com/products/pack-it-reveal-clean-dirty-cube-m
A tactile two-bay organizer with a true perforated lid, split U closure,
and broad loading aperture. Folded pieces are photography context only.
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

ASSET="H284";STEM="h284_alder_fold_two_bay_travel_organizer";M=.001;TAU=math.tau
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


PIV=np.asarray((0.,109.82,77.83));OPEN=math.radians(-112.0)
MATS={
 "oat":("Alder Fold / cinnamon-oatmeal ripstop exterior",(.318,.196,.122),.787,.253,"linen"),
 "lining":("Alder Fold / warm moss interior privacy cloth",(.191,.242,.152),.787,.316,"band"),
 "lid":("Alder Fold / toasted cinnamon soft plated top",(.365,.204,.109),.775,.21,"leather"),
 "mesh":("Alder Fold / uncoated spruce green real mesh yarn",(.123,.179,.102),.716,.320,"linen"),
 "pipe":("Alder Fold / cocoa-umber cord piping",(.104,.051,.046),.762,.161,"welt"),
 "brass":("Alder Fold / muted warm champagne zipper alloy",(.474,.266,.132),.46,.028,"brass"),
 "tooth":("Alder Fold / walnut zipper molded tooth",(.172,.092,.052),.660,.078,"welt"),
 "stitch":("Alder Fold / oats backing threads",(.449,.289,.157),.733,.21,"paper"),
}
def caploft(P,C=(0.,0.,0.),loop=False,phase=0.):
    R=24;N=4*R;V=[];F=[];d=np.asarray(C)
    for z,w,l,k in P:
        a=round_rect(w,l,k,R);x=a[:,0];y=a[:,1]
        if phase: # modest coherent pull from the loaded woven gusset
            x=x*(1.+.0052*np.sin(z*.047+phase))* (1.+.0059*np.sin(y*.071+z*.028))
            y+=.74*np.sin(x*.042+z*.067+phase)*np.sin(z*.041)
            z=z+.34*np.cos(x*.027-y*.047+phase)+.285*np.sin(y*.091+z*.062)
        V.extend(stack(x,y,z+x*0.)+d)
    for j in range(len(P)-1):F+=rows(j*N,(j+1)*N,N)
    if loop:F+=rows((len(P)-1)*N,0,N)
    else:F.extend((tuple(range(N)),tuple(range(len(V)-1,len(V)-N-1,-1))))
    return G(V,F)
def shell():
    return caploft(((.72,305.8,202.36,16.4),(1.64,317.2,212.63,17.8),(4.13,329.36,218.03,20.4),
      (9.27,334.8,221.77,21.9),(16.09,335.1,223.78,21.95),(37.59,336.,224.3,22.6),
      (59.77,335.2,223.87,22.3),(72.2,334.06,221.51,22.14),(76.22,330.97,217.92,20.96),
      (76.84,325.04,213.5,19.99),(76.13,322.06,211.10,18.43),(73.23,321.64,210.16,18.19),
      (64.18,323.05,211.34,18.88),(36.21,323.63,212.62,19.33),(14.78,322.48,211.29,18.36),
      (9.66,319.97,209.44,18.25),(6.58,313.54,204.59,17.22),(5.89,308.51,202.21,15.96)),phase=.343)
def inside():
    return caploft(((5.59,313.77,206.24,17.02),(7.19,319.46,210.39,18.43),(10.74,324.40,213.57,19.52),
      (23.8,326.01,214.63,20.02),(47.12,326.81,215.22,20.27),(68.33,325.54,213.08,18.95),
      (72.92,324.37,212.32,18.01),(73.23,317.95,206.51,16.87),(71.32,316.40,205.97,16.48),
      (46.51,318.71,208.24,18.59),(22.62,318.31,208.21,18.44),(11.08,316.76,207.04,18.08),
      (8.34,311.92,203.88,16.79)),phase=.277)
def lid():
    return caploft(((77.84,330.54,217.18,21.10),(79.17,333.43,219.42,22.01),(82.96,334.15,219.92,22.58),
      (86.75,333.42,218.90,22.05),(87.87,328.12,213.47,21.05),(88.03,265.93,150.39,15.26),
      (87.04,261.56,146.69,13.16),(83.78,261.82,146.46,13.04),(80.96,264.67,148.11,14.28),
      (80.77,267.67,151.5,15.24)),(0.,-1.07,0.),True,.18)
def mesh_frame():
    return caploft(((81.53,263.88,146.95,13.82),(82.02,265.80,149.13,15.25),(85.74,265.2,148.65,14.97),
       (86.84,263.48,145.4,13.61),(86.95,255.39,137.38,12.63),(86.18,253.07,134.62,11.89),
       (83.4,253.09,134.86,11.73),(82.19,256.34,137.77,12.73)),(0.,-1.07,0.),True)
def meshed(side):
    p=[];C=(0.,-1.07)
    XX=np.linspace(-126.94,127.31,37);YY=np.linspace(-67.36,65.21,21)
    for j,u in enumerate(XX if side else YY):
        q=[]
        if side:
            yy=65.45-5.9*abs(u/127.31)**12;xx=u;vv=np.linspace(-yy-1.07,yy-1.07,133)
            for y in vv:
                Z=84.46+.23*np.cos(TAU*(y-YY[0])/(YY[1]-YY[0])*.50+j*np.pi)+.3*np.sin(y*.039+xx*.08)
                q.append((xx+.108*np.cos(y*.073+u*.03),y,Z,.330+.045*np.sin(y*.10+xx*.14),.213))
        else:
            xx=127.37-4.48*abs(u/67.36)**12;yy=u;vv=np.linspace(-xx,xx,133)
            for x in vv:
                Z=84.49-.23*np.cos(TAU*(x-XX[0])/(XX[1]-XX[0])*.50+j*np.pi)+.3*np.sin(yy*.039+x*.08)
                q.append((x,yy+.105*np.sin(x*.069+u*.038),Z,.350+.047*np.cos(x*.119+yy*.07),.214))
        p.append(tube(q,main=(0.,0.,1.),n=12,path_n=None)[:2])
    return G(*concat(p))
def divider():
    V=[];F=[]
    ny=135;nz=15;y=np.linspace(-101.6,101.7,ny);u=np.linspace(0.,1.,nz)
    Y,W=np.meshgrid(y,u)
    z=6.92+W*(57.8+1.10*np.sin(Y*.050)-2.76*(abs(Y)/101.7)**6)
    x=51.08+.78*np.sin(Y*.054+W*2.27)+.49*np.sin(Y*.16+W*3.28)
    V=np.r_[stack(x-1.20,Y,z).reshape(-1,3),stack(x+1.20,Y,z).reshape(-1,3)]
    n=ny*nz
    for ir in range(nz-1):
        for j in range(ny-1):
            a=ir*ny+j;b=a+1;c=a+1+ny;d=a+ny
            F.extend(((a,d,c,b),(a+n,b+n,c+n,d+n)))
    R=list(range(ny))+[j*ny+ny-1 for j in range(1,nz)]+list(range(n-2,n-ny-1,-1))+[j*ny for j in range(nz-2,0,-1)]
    F.extend((a,b,b+n,a+n) for a,b in zip(R,R[1:]+R[:1]))
    return G(V,F)
def divider_top():
    P=[]
    for y in np.linspace(-101.19,101.17,166):
        u=y/101.7
        P.append((51.08+.78*np.sin(y*.054+2.27)+.49*np.sin(y*.16+3.28),y,
               64.72+1.10*np.sin(y*.050)-2.76*u**6,1.37,.91))
    return tube(P,main=(1.,0.,0.),path_n=None,n=37)
def small_partition():
    return caploft(((7.30,101.27,114.37,12.13),(7.80,103.51,115.87,12.62),(8.71,103.9,116.2,13.06),
       (10.21,102.4,114.89,12.42),(11.52,101.9,114.3,12.17)),(103.56,26.92,0.),False,.53)
def tidy_tape():
    return caploft(((8.19,211.53,168.29,16.17),(8.62,212.34,169.25,16.67),(10.07,212.2,169.18,16.59),
       (10.52,211.4,168.6,16.25)),(-53.11,-6.43,0.),False,.50)

def railpath():
    A=np.asarray(((-164.11,91.44),(-164.68,73.42),(-165.32,26.78),(-165.61,-23.15),(-165.57,-74.18),
        (-163.09,-89.79),(-155.13,-100.56),(-143.6,-108.05),(-128.11,-109.48),
        (-87.11,-110.17),(-37.7,-110.85),(0.,-111.19),(38.1,-110.82),(86.47,-110.13),(128.6,-109.35),
        (144.29,-108.11),(155.41,-101.16),(163.03,-89.95),(165.63,-73.89),(165.72,-23.19),
         (165.82,26.94),(165.51,73.90),(164.87,91.4)))
    s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(A,axis=0),axis=1))]
    return s,A
def pathloc(t):
    s,A=railpath()
    x=cubic(t,s,A[:,0]);y=cubic(t,s,A[:,1])
    X=cubic(np.minimum(s[-1],t+.214),s,A[:,0])-cubic(np.maximum(0.,t-.214),s,A[:,0])
    Y=cubic(np.minimum(s[-1],t+.214),s,A[:,1])-cubic(np.maximum(0.,t-.214),s,A[:,1])
    T=unit(stack(X,Y));N=stack(-T[...,1],T[...,0])
    return stack(x,y),T,N
def riptape(top):
    D=railpath()[0][-1];q=np.linspace(.36,D-.43,287)
    p,T,N=pathloc(q);coords=[]
    for o,a,t in zip(p,N,q):
        xy=o+a*3.64
        coords.append((xy[0],xy[1],(79.17 if top else 75.0)+.28*np.sin(t*.072),4.74,1.17))
    return tube(coords,main=(0.,0.,1.),path_n=None,n=32)
def teeth(top):
    D=railpath()[0][-1];q=np.arange(3.08 if top else 5.38,D-3.04,4.6)
    a,T,N=pathloc(q);W=[]
    for j,(p,t,n) in enumerate(zip(a,T,N)):
        p0=p+n*(.034 if top else -.106)
        z=(77.24 if top else 76.45)+.24*np.sin(q[j]*.072)
        v=slab(0.,0.,2.62,3.52,.71,z-.79,z+.89,.33)
        w=v[0].copy()
        w[:,:2]=p0+w[:,0,None]*t+w[:,1,None]*n
        W.append(data(w,v[1]))
    return G(*concat(W))
def cord_edge(top):
    P=((88.45,332.4,218.8,22.76),) if top else ((8.07,331.5,221.1,21.4),)
    z,w,l,r=P[0];Q=round_rect(w,l,r,51);V=[]
    for j,(x,y) in enumerate(Q):
        V.append((x,y-.29,z+.427*np.sin(x*.054+y*.082),1.06,1.13))
    return tube(V,main=(0.,0.,1.),path_n=None,n=24,loop=True)
def welt_stitches(top):
    z,W,L,r=((87.91,320.2,207.12,20.59) if top else (4.9,321.36,211.14,19.2))
    t=round_rect(W,L,r,55);t=np.vstack((t,t[:1]));d=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(t,axis=0),axis=1))]
    P=[]
    for s in np.arange(1.67,d[-1]-1.38,6.23):
        a=[]
        for h in (s-1.36,s,s+1.36):
            x=np.interp(h,d,t[:,0]);y=np.interp(h,d,t[:,1])
            z0=z+.224*np.sin(x*.029+y*.081)+.093*np.cos(x*.092-y*.050)
            a.append((x,y,z0,.263,.225))
        P.append(tube(a,main=(0.,0.,1.),n=10,path_n=None)[:2])
    return G(*concat(P))
def zip_head():
    # True longitudinal guide, not a decorative vertically bored buckle.
    return disc(((-8.51,6.11,2.71),(-8.02,6.92,3.05),(-6.65,7.33,3.33),
      (4.81,7.43,3.24),(7.29,7.02,2.91),(8.32,6.12,2.57),
      (8.37,3.77,1.90),(7.61,3.65,1.82),(-7.61,3.65,1.82),(-8.48,3.75,1.87)),
      (0.,0.,77.02),96,0,True,.349)
def zip_pull():
    p=((77.23,8.8,14.23,3.25),(77.58,10.79,16.82,4.07),(78.53,10.69,17.06,4.1),
       (80.01,9.46,15.40,3.58),(80.11,7.63,11.91,2.97),(79.42,6.63,10.42,2.7),
       (78.08,6.91,10.37,2.84),(77.26,7.73,11.37,2.97))
    return caploft(p,(3.11,-11.07,0.),True)
def handle():
    P=((-45.38,-109.23,41.91,5.7,2.1),(-41.49,-114.15,41.49,6.83,2.05),(-36.38,-121.98,41.05,7.44,2.38),
     (-27.56,-134.18,40.74,7.66,2.45),(-16.31,-140.02,40.87,7.71,2.53),(1.94,-142.86,40.89,7.73,2.64),
     (17.64,-139.15,40.61,7.32,2.45),(28.49,-132.96,40.44,7.29,2.32),
     (37.78,-121.37,41.17,7.05,2.3),(42.3,-114.17,41.42,6.33,2.08),(45.78,-109.07,41.68,5.55,1.89))
    return tube(P,main=(0.,0.,1.),path_n=122,n=34)
def handle_pad(s):
    Q=slab(s*45.05,41.17,20.28,23.17,4.52,-117.14,-107.51,.54)
    return G(Q[0][:,[0,2,1]],Q[1])
def flexible_hinge():
    # A low real flexible strip behind the U-zip, folded inside the textile sew-line.
    Q=slab(0.,103.72,260.6,10.59,4.04,73.23,79.54,.81,.29)
    return Q
def label_patch():
    return slab(-147.63,-58.68,34.69,13.89,3.20,87.14,89.27,.51,.87)
def design():
    A=lambda n,k,g:(n,k,g)
    return [A("True_continuous_soft_body_cup_gusset","oat",shell()),
     A("Open_moss_interior_liner_and_floor","lining",inside()),
     A("Independent_flat_large_folded_clothes_pad","lining",tidy_tape()),
     A("Independent_narrow_folded_small_items_pad","mesh",small_partition()),
     A("Physical_twobay_textile_divider","lining",divider()),
     A("Rounded_divider_raised_tactile_binding","pipe",divider_top()),
     A("Underside_round_turned_welt","pipe",cord_edge(False)),
     A("Lower_corner_real_raised_lockstitches","stitch",welt_stitches(False)),
     A("Hand_sewn_arched_front_lift_loop","lid",handle()),
     A("Left_independent_handle_anchor_pad","oat",handle_pad(-1)),
     A("Right_independent_handle_anchor_pad","oat",handle_pad(1)),
     A("Fixed_lower_U_zip_tape","pipe",riptape(False)),
     A("Fixed_lower_U_zip_staggered_actual_teeth","tooth",teeth(False)),
     A("Fixed_soft_foldable_back_fabric_hinge","oat",flexible_hinge()),
     A("Move_Tactile_canvas_zip_lid_window_surround","lid",lid()),
     A("Move_Deep_welt_inside_mesh_opening","pipe",mesh_frame()),
     A("Move_Visible_crossed_airy_mesh_warp","mesh",meshed(True)),
     A("Move_Visible_crossed_airy_mesh_weft","mesh",meshed(False)),
     A("Move_Rounded_world_lid_piping","pipe",cord_edge(True)),
     A("Move_Top_thin_real_stitches","stitch",welt_stitches(True)),
     A("Move_Top_hidden_unbranded_label","oat",label_patch()),
     A("Move_Upper_U_zip_independent_tape","pipe",riptape(True)),
     A("Move_Upper_U_zip_interleaved_actual_teeth","tooth",teeth(True)),
     A("Slide_Captive_press_flange_zip_slider","brass",zip_head()),
     A("Slide_Actual_through_pull_ring_with_soft_ends","brass",zip_pull())]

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
    u=a.uv_layers.new(name="Alder Fold / directionally mapped original leather, textile and brass")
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


def actor(s,n,C):
    o=bpy.data.objects.new(n,None);s.collection.objects.link(o)
    o.empty_display_type="PLAIN_AXES";o.empty_display_size=.018
    o.location=tuple(C*M);o.rotation_mode="XYZ";return o
def turn_lid(a,t):
    a.rotation_mode="XYZ";a.rotation_euler=(t,0.,0.)
def slider_at(a,q):
    D=railpath()[0][-1];u=min(max(q,4.4),D-6.0)
    p,t,n=pathloc(u)
    a.location=(p[0]*M,p[1]*M,0.)
    a.rotation_mode="XYZ";a.rotation_euler=(0.,0.,np.arctan2(t[1],t[0]))
def slide_home():return railpath()[0][-1]*.295
def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").exists():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False)
    s=empty();s["asset_id"]=ASSET
    s["pose"]="Closed two-bay organizer; lid pivots at real fabric seam. Slider positions are editable demos."
    a=actor(s,"Soft_back_seam_lid_X_pivot",PIV);turn_lid(a,0.)
    b=actor(s,"Editable_U_zip_slider",np.zeros(3));slider_at(b,slide_home())
    I={k:woven(*m) for k,m in MATS.items()}
    for n,k,g in design():
        o=obj(n,g,[I[k]])
        if n.startswith("Move_"):
            o.parent=a;o.location=tuple(-PIV*M)
        elif n.startswith("Slide_"):
            o.parent=b
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=False,export_yup=True,export_cameras=False,export_lights=False)
    print(ASSET,"BUILD COMPLETE",out,flush=True)

def sec(Q,h,axis):return cut(Q[1],float(h),axis)
def lidrot(v,t):
    a=np.cos(t);b=np.sin(t);R=np.array(((1.,0.,0.),(0.,a,-b),(0.,b,a)))
    return (v-PIV)@R.T+PIV
def pocket_valid(a,desc):
    q=a[np.r_[True,np.diff(a)>.003]] if len(a) else a
    assert len(q)==4,(desc,q)
    return q
def bin_checks(Q):
    body=Q["True_continuous_soft_body_cup_gusset"];liner=Q["Open_moss_interior_liner_and_floor"]
    div=Q["Physical_twobay_textile_divider"];welt=Q["Rounded_divider_raised_tactile_binding"]
    S=[];V=[];D=[]
    for z in np.linspace(15.34,56.717,23):
        S0=sec(body,z,2);L=sec(liner,z,2);T=sec(div,z,2)
        for y in np.linspace(-82.941,81.97,25):
            l=pocket_valid(line(S0[:,:,::-1],y),(z,y,"outer gusset"))
            q=pocket_valid(line(L[:,:,::-1],y),(z,y,"independent liner"))
            t=line(T[:,:,::-1],y)
            assert len(t)==2,(z,y,t)
            assert l[0]<q[0]<l[1] and l[2]<q[-1]<l[-1],(z,y,l,q)
            widths=(t[0]-q[1],q[2]-t[1])
            assert 207.1<widths[0]<215.0 and 101.5<widths[1]<112.1,(z,y,q,t,widths)
            S.append(widths[0]);V.append(widths[1]);D.append(t[1]-t[0])
    for y in np.linspace(-92.61,92.43,37):
        L=sec(div,y,1);W=sec(welt,y,1)
        x=np.mean(W[:,:,0])
        a=line(L,x);B=line(W,x)
        assert len(B)>=2 and len(a)>=2
        assert B[0]<a[-1]<B[-1]+.46,(y,x,B,a)
    assert len(S)==575 and min(D)>2.15 and max(D)<2.75
    return S,V,D
def woven_proof(Q):
    A=Q["Move_Visible_crossed_airy_mesh_warp"];B=Q["Move_Visible_crossed_airy_mesh_weft"]
    xx=np.linspace(-126.94,127.31,37)
    yy=np.linspace(-67.36,65.21,21)
    holes=0;strands=[]
    for i in range(2,35,2):
        x=.5*(xx[i]+xx[i-1]);T=sec(A,x,0);D=sec(B,x,0)
        assert len(T)==0,(i,x,len(T))
        for j in range(2,19,2):
            y=.5*(yy[j]+yy[j-1]);r=line(D,y)
            assert len(r)==0,(i,j,r)
            holes+=1
            E=line(D,yy[j])
            assert len(E)==2 and .24<E[-1]-E[0]<.56,(i,j,E)
            strands.append(E[-1]-E[0])
    assert holes==153,(holes,len(strands))
    return holes,strands
def lifting(Q):
    B=Q["True_continuous_soft_body_cup_gusset"];H=Q["Hand_sewn_arched_front_lift_loop"]
    z=40.822;q=sec(B,z,2);r=sec(H,z,2);C=[]
    for x in np.linspace(-18.13,18.02,39):
        t=pocket_valid(line(q,x),("front gusset and handle relief",x,z));s=line(r,x)
        assert len(s)>=2 and s[-1]<t[0],(x,s,t)
        o=t[0]-s[-1]
        assert 14.22<o<26.02,(x,o)
        C.append(o)
    limb=Q["Move_Tactile_canvas_zip_lid_window_surround"]
    positions=[];move=limb[0][limb[0][:,1]<PIV[1]-18.2]
    hull=B[0][:,2].max()
    for t in np.linspace(math.radians(-4.1),OPEN,41):
        W=lidrot(move,t);v=W[:,2].min()
        assert v>hull+.40,(t,v,hull)
        positions.append(v)
    X=lidrot(limb[0],OPEN)
    return C,positions,float(X[:,2].max())

def zipper_proof(Q):
    U=Q["Move_Upper_U_zip_interleaved_actual_teeth"];L=Q["Fixed_lower_U_zip_staggered_actual_teeth"]
    F=Q["Move_Upper_U_zip_independent_tape"];B=Q["Fixed_lower_U_zip_tape"]
    D=railpath()[0][-1]
    stations=np.linspace(15.494,D-14.621,111)
    z=[];compat=[]
    for s in stations:
        p,t,n=pathloc(s)
        def cut0(A):
            v=A[1];a=(v[:,:,:2]-p)@t;h=v[(a.min(axis=1)<0.)&(a.max(axis=1)>0.)]
            deck=np.zeros(h.shape);deck[:, :,0]=(h[:,:,:2]-p)@n
            deck[:,:,1]=h[:,:,2];deck[:,:,2]=(h[:,:,:2]-p)@t
            return cut(deck,.000631,2)
        a=cut0(F);b=cut0(B)
        la=line(a,3.36);lb=line(b,3.36)
        assert len(la)>=2 and len(lb)>=2 and la[0]>lb[-1]+1.13,(s,la,lb)
        z.append(la[0]-lb[-1])
    for s in np.arange(3.08,D-3.04,4.6):
        if not 11.<s<D-11.:continue
        p,t,n=pathloc(s)
        A=(U[0][:,:2]-p)@t;B=(L[0][:,:2]-p)@t
        C=(U[0][:,:2]-p)@n;A0=(L[0][:,:2]-p)@n
        m0=(abs(C)<2.61)&(abs(A)<.204)
        # Some tooth profiles alone have two cap rows; the nearest complete
        # indexed lower tooth edge still has a positive measured offset.
        if not m0.any():
            m=(abs(C)<2.45)&(abs(A)<1.42)
            assert m.sum()>10,(s,m.sum())
        lo=abs(B[abs(A0)<2.21]).min()
        assert .28<lo<1.42,(s,lo)
        compat.append(lo)
    assert len(compat)>147,(len(compat),D)
    return z,compat
def slider_throat(Q):
    source=Q["Slide_Captive_press_flange_zip_slider"]
    P,T,N=pathloc(slide_home())
    def local(v):
        a=v[...,:2]-P
        return stack(a@T,a@N,v[...,2])
    guide=local(source[0]),local(source[1])
    L=Q["Fixed_lower_U_zip_staggered_actual_teeth"];U=Q["Move_Upper_U_zip_interleaved_actual_teeth"]
    D=railpath()[0][-1];R=[]
    for s in np.linspace(13.77,D-12.31,39):
        p,t,n=pathloc(s);w=[]
        for g in (L,U):
            r=g[1];q=(r[:,:,:2]-p)@t
            positions=q.min(axis=1)<8.9;positions&=(q.max(axis=1)>-8.9)
            v=r[positions];q=q[positions]
            d=(v[:,:,:2]-p)@n;keep=(d.min(axis=1)<6.15)&(d.max(axis=1)>-6.15)
            w.append(np.stack((q[keep],d[keep],v[keep,:,2]),axis=-1))
        for x in np.linspace(-6.417,6.376,13):
            S=sec(guide,x,0);c=0
            for q in w:
                B=cut(q,x,0)
                if len(B)==0:continue
                c+=1
                assert not segment_cross(S,B),(s,x,"slider struck tooth")
                for y in np.unique(np.round(B[:,:,0],3))[::max(1,len(B)//16)]:
                    g=pocket_valid(line(S,y),(s,x,y,"axial slider housing lumen"))
                    z=line(B,y)
                    if not len(z):continue
                    dz=min(z.min()-g[1],g[2]-z.max())
                    assert .18<dz<2.25,(s,x,y,dz,g,z)
                    R.append(float(dz))
            assert c in (0,1,2)
    assert len(R)>2300,len(R)
    return R
def native_pose(a,b,Q):
    lid=next(o for o in Q if o.name.split(".")[0]=="Move_Rounded_world_lid_piping")
    head=next(o for o in Q if o.name.split(".")[0]=="Slide_Actual_through_pull_ring_with_soft_ends")
    def p(o):return np.array(tuple(o.matrix_world@o.data.vertices[0].co))*1000.
    h=p(head);x=p(lid);turn_lid(a,OPEN);ss=railpath()[0][-1]-9.82
    slider_at(b,ss);bpy.context.view_layer.update()
    w=p(lid);e=float(np.linalg.norm(w-lidrot(x,OPEN)));F=np.asarray(tuple(b.matrix_world.translation))*1000.
    xx,_,_=pathloc(ss)
    assert e<.019 and np.linalg.norm(F[:2]-xx)<.016 and np.linalg.norm(p(head)-h)>93.4,(e,F,xx)
    turn_lid(a,0.);slider_at(b,slide_home());bpy.context.view_layer.update()
    assert np.linalg.norm(p(head)-h)<.016 and np.linalg.norm(p(lid)-x)<.016
    return dict(actual_open_lid_error_mm=e,real_slider_path_travel_mm=ss-slide_home())

def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    E={n:k for n,k,g in design()};P=[o for o in s.objects if o.type=="MESH"]
    assert len(P)==len(E)==25,(len(P),len(E))
    a=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Soft_back_seam_lid_X_pivot")
    b=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Editable_U_zip_slider")
    assert np.linalg.norm(np.asarray(tuple(a.matrix_world.translation))*1000.-PIV)<.005
    A={};Q={}
    for o in P:
        n=o.name.split(".")[0];k=E[n]
        v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices],dtype=np.float64)*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        m=topology(v,f);d=normals(v,f);vv=vol(v,f)
        assert m==d==0 and vv>.08 and np.isfinite(v).all(),(n,m,d,vv)
        assert o.data.uv_layers and len(o.data.materials)==1,n
        if n.startswith("Move_"):assert o.parent==a,n
        if n.startswith("Slide_"):assert o.parent==b,n
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();T=v[np.asarray([tuple(p.vertices) for p in o.data.loop_triangles])]
        else:T=triangles(v,f)
        Q[n]=(v,T)
        A[n]=dict(material=k,dims_mm=np.ptp(v,axis=0).tolist(),vertices=len(v),faces=len(f),volume_mm3=vv,
                  non_two_incident_edges=m,reversed=d)
    assert set(Q)==set(E)
    l,r,d=bin_checks(Q);mesh,s0=woven_proof(Q);H,C,W=lifting(Q);t,o=zipper_proof(Q);z=slider_throat(Q)
    result=dict(asset=ASSET,format=mode,objects=A,soft_clamshell_travel_organizer=dict(
       world_dims_mm=np.ptp(np.concatenate([g[0] for g in Q.values()]),axis=0).tolist(),
       real_two_bay_clear_section_probes=len(l),min_actual_large_bay_clearance_mm=min(l),min_actual_narrow_bay_clearance_mm=min(r),
       divider_true_fabric_wall_mm=[min(d),max(d)],real_mesh_open_holes_probed=mesh,
       real_mesh_woven_strand_intervals=len(s0),true_arched_handle_dimensions_mm=[min(H),max(H)],
       physical_open_lid_tested_poses=len(C),opened_maximum_rim_z_mm=W,actual_zip_tapes_z_gap_mm=[min(t),max(t)],
       interleaving_centerline_witnesses=len(o),real_zip_slider_throat_cut_sections=len(z),
       real_zip_slider_minimum_tooth_room_mm=min(z),zipper_actual_lid_and_slide_roundtrip=native_pose(a,b,P),
       scope="Digital garmented storage and poses only. No compression, durability or transport claim."),
       blender=bpy.app.version_string)
    raw=json.dumps(result,indent=2,allow_nan=False);p=out/f"audit-{mode}.json"
    if not p.exists():p.write_text(raw+"\n",encoding="utf8")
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


def folded(actors):
    C=[
      woven("Photo only / warm apricot folded fine cotton",(.394,.225,.127),.824,.272,"linen"),
      woven("Photo only / deep woven olive folding witness",(.155,.239,.174),.815,.282,"band"),
      woven("Photo only / oat yarn rolled sock witness",(.428,.333,.216),.796,.377,"linen")]
    for x,y,w,l,z,h,j in ((-54.34,-10.59,177.03,145.32,10.43,14.12,0),
      (-46.86,-8.01,169.31,138.23,24.21,14.55,1),(-58.3,-10.93,158.36,127.96,38.38,13.97,0)):
        G0=slab(x,y,w,l,12.11,z,z+h,1.92,1.67)
        actors.append(obj("Photo only / stacked folded garment layer "+str(z),G0,[C[j]]))
        for k in (0,1):
            P=[]
            for s in np.linspace(-.91,.91,83):
                P.append((x+s*w*.49,y+(-1)**k*(l*.452)+1.87*np.cos(s*3.7),
                      z+h-.9+1.22*np.cos(s*3.1),.58,.63))
            actors.append(obj("Photo only / visible turned fabric fold "+str((z,k)),tube(P,main=(0.,1.,0.),path_n=None,n=23),[C[j]]))
    for i,(x,y) in enumerate(((84.31,28.48),(128.71,27.19),(91.63,68.68),(128.75,68.20))):
        p=((10.13,11.58,9.42),(11.25,15.06,12.49),(14.8,17.08,14.83),(24.0,17.45,15.19),
           (32.66,16.59,14.68),(39.22,14.54,13.06),(42.21,12.96,11.78),(43.38,11.29,10.31))
        actors.append(obj("Photo only / tidy folded hosiery witness "+str(i),disc(p,(x,y,0.),93,2,False,.546),[C[(i+1)%3]]))
def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);assets=[o for o in s.objects if o.type=="MESH"];props=[]
    a=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Soft_back_seam_lid_X_pivot")
    b=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Editable_U_zip_slider")
    if view in ("use","open"):
        turn_lid(a,OPEN)
        slider_at(b,railpath()[0][-1]-9.82)
    if view=="use":folded(props)
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=6.,location=(0.,0.,-.00009))
    m=bpy.data.materials.new("Photo only / dark cocoa oxblood felt");m.use_nodes=True
    n=m.node_tree.nodes;l=m.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.037,.023,.027,1.);p.inputs["Roughness"].default_value=.873
    t=n.new("ShaderNodeTexNoise");f=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    t.inputs["Scale"].default_value=871.;f.inputs["Strength"].default_value=.193;f.inputs["Distance"].default_value=.000164
    l.new(c.outputs["Object"],t.inputs["Vector"]);l.new(t.outputs["Fac"],f.inputs["Height"])
    l.new(f.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(m)
    for name,where,e,w,h,col in (
       ("Apricot linen diagonal key to catch open mesh",(-.381,-.448,.553),83.1,.237,.298,(1.,.911,.821)),
       ("Warm retaining edge light",(.351,.331,.542),74.5,.222,.422,(1.,.851,.735)),
       ("Neutral smoky base return",(.275,-.259,.381),22.8,.176,.229,(.884,.945,1.)),
       ("Faint cedar behind fabric field",(-.282,.261,.301),17.2,.159,.280,(1.,.911,.771))):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        v=bpy.data.objects.new(name,d);s.collection.objects.link(v);v.location=where;aim(v,(0.,-.016,.109))
    w=bpy.data.worlds.new("Photo only / walnut soft dusk");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.375,.315,.28,1.);p.inputs["Strength"].default_value=.100
    d=bpy.data.cameras.new("Alder Fold / genuine weave and compartment views");d.type="ORTHO";d.clip_start=.001;d.clip_end=7.4
    o=bpy.data.objects.new("Alder Fold / travel case camera",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(.282,-.486,.569);aim(o,(0.,-.024,.059));framed(o,assets,aspect)
    elif view=="use":
        o.location=(.285,-.557,.526);aim(o,(0.,.007,.112));framed(o,assets+props,aspect)
    elif view=="open":
        o.location=(-.241,-.497,.487);aim(o,(0.,.009,.120));framed(o,assets,aspect)
    elif view=="back":
        o.location=(-.232,.487,.291);aim(o,(0.,.001,.060));framed(o,assets,aspect)
    elif view=="mesh":
        o.location=(.172,-.075,.302);aim(o,(.046,-.001,.088));d.ortho_scale=.146
    else:
        p0,T,n0=pathloc(slide_home());q=np.r_[p0,76.82]*M
        o.location=tuple(q+np.array((-.157,-.124,.137)));aim(o,tuple(q+np.array((.014,-.011,-.004))));d.ortho_scale=.130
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
    p.add_argument("view",choices=("hero","detail","use","open","mesh","back"),nargs="?")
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
