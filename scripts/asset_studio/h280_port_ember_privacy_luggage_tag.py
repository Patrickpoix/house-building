"""H280 Port Ember: original privacy-cover luggage identity tag.
Primary category/structure references, not design copies:
https://braveleather.com/products/luggage-tag
https://ettingerlondon.com/products/capra-luggage-tag-with-security-flap
Digital prop with a woven returning strap, physically open adjustable buckle,
pivoting leather cover, and slide-out blank card. No personal record included.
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

ASSET="H280";STEM="h280_port_ember_privacy_luggage_tag";M=.001;TAU=math.tau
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

PIV=np.asarray((0.,25.78,7.28));OPEN=math.radians(-112.);SLIDE=53.0
MATS={
 "back":("Port Ember / plump chestnut pebble leather",(.273,.104,.054),.634,.187,"leather"),
 "flap":("Port Ember / paprika saddle privacy leather",(.341,.119,.083),.626,.167,"flap"),
 "welt":("Port Ember / aubergine bonded edge paint",(.112,.032,.029),.697,.080,"welt"),
 "band":("Port Ember / red umber herringbone tab",(.222,.075,.050),.781,.259,"band"),
 "sew":("Port Ember / oat flax stitches",(.425,.273,.176),.748,.27,"linen"),
 "metal":("Port Ember / aged amber brass",(.494,.258,.105),.415,.03,"brass"),
 "paper":("Port Ember / speckled dried pear blank contact card",(.732,.578,.366),.835,.067,"paper"),
 "ink":("Port Ember / cocoa sample letters no personal information",(.055,.029,.039),.802,.02,"ink"),
}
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

def ribbon(P,width,thick,nn=160):
    # Continuous solid orthogonal webbing, the transverse selvages and end caps are geometry.
    P=np.array(P,float);d=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    t=np.unique(np.r_[np.linspace(0,d[-1],nn),d])
    y,z=[cubic(t,d,P[:,i]) for i in range(2)]
    N=unit(stack(-np.gradient(z),np.gradient(y)))
    a=np.arange(32)*TAU/32.;x=np.sign(np.cos(a))*abs(np.cos(a))**.242
    q=np.sign(np.sin(a))*abs(np.sin(a))**.466
    W=width*.5*(1.-.035*np.cos((t/d[-1])**3*TAU))
    v=stack(W[:,None]*x,y[:,None]+thick*.5*N[:,0,None]*q,z[:,None]+thick*.5*N[:,1,None]*q)
    f=[]
    for i in range(len(t)-1):f+=rows(i*len(a),(i+1)*len(a),len(a))
    f.extend((tuple(range(len(a))),tuple(range(len(v)*len(a)-1,len(v)*len(a)-len(a)-1,-1))))
    uv=stack(np.broadcast_to(.5+.48*x,(len(t),len(a))),np.broadcast_to(t[:,None]/57.,(len(t),len(a))))
    return G(v.reshape((-1,3)),f,uv.reshape((-1,2)))

MAIN=((30.4,1.56),(42.,1.99),(95.,2.48),(101.,3.61),(105.1,7.44),(106.9,13.18),
      (105.3,19.97),(100.23,24.58),(94.96,25.82),(80.32,26.0),(75.23,26.4),(71.74,26.53),
      (69.,24.35),(65.73,21.29),(61.54,20.59),(57.98,21.74),(54.14,25.36),(51.34,27.89),(47.0,28.50))
ANCHOR=((31.4,.88),(37.65,3.39),(42.5,10.15),(46.1,17.11),(47.21,22.16),(47.55,24.04),
        (48.82,25.91),(50.6,26.18),(52.27,24.93),(52.41,23.0),(50.91,21.50),(49.7,21.40),
        (47.52,20.37),(46.31,17.55),(45.14,15.6))
def buckle():
    return annulus((0.,63.67),((23.18,20.,28.85,4.46),(23.55,21.15,29.66,4.63),
      (24.98,21.15,29.66,4.63),(25.43,20.59,29.09,4.32),(25.60,18.62,26.92,3.26),
      (25.19,17.50,25.50,2.91),(23.56,17.50,25.50,2.91),(23.01,18.71,26.61,3.52)))

def bar():
    return disc([(-9.23,1.02),(-8.75,1.39),(-7.9,1.56),(0.,1.52),(7.9,1.56),(8.75,1.39),(9.23,1.02)],
                (0.,63.56,23.99),72,0)

def pocket_frame():
    # Rear ring side of the channel is real open air, not a painted rectangle.
    return annulus((0.,-14.42),((3.82,54.3,93.52,8.23),(4.07,55.35,94.54,9.04),
      (5.02,55.20,94.38,8.92),(5.40,54.70,93.85,8.56),(5.52,42.20,73.92,4.65),
      (5.26,40.70,72.45,4.05),(4.17,40.55,72.33,3.94),(3.74,41.33,73.11,4.23)))

def flap():
    cx=0.;cy=-16.85;W=57.0;L=86.2;R=7.7;n=80
    v=[];f=[]
    for iz,(h,d) in enumerate(((0.,.56),(.18,.15),(.55,0.),(.85,.14),(1.,.46))):
        p=round_rect(W-2*d,L-2*d,R-d)+np.asarray((cx,cy))
        p[:,0]*=1.-.048*np.tanh((p[:,1]+4.)/22.)
        p[:,1]+=1.86*np.exp(-((p[:,0]+.35)/9.1)**2)*np.exp(-((p[:,1]+62.)/9.4)**2)
        z=6.43+1.86*h+.18*np.cos((p[:,0]+.6)*.067)+.12*np.cos((p[:,1]+17.)*.096)
        v.extend(np.c_[p,z])
        if iz:f+=rows((iz-1)*n,iz*n,n)
    f.extend((tuple(range(n)),tuple(range(len(v)-1,len(v)-n-1,-1))))
    return G(v,f)
def needle_loop(W,L,r,cy,z,n,stay=None,scale=1.):
    path=round_rect(W,L,r,60)+np.array((0.,cy))
    d=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(np.vstack((path,path[0])),axis=0),axis=1))]
    pp=np.vstack((path,path[0]));s=d[-1]/n
    batch=[]
    for t in (np.arange(n)+.37)*s:
        y=np.interp(t,d,pp[:,1])
        if stay and not stay(y):continue
        P=[]
        for j in np.linspace(-.32,.32,7):
            x1=np.interp(t+s*j,d,pp[:,0]);y1=np.interp(t+s*j,d,pp[:,1])
            A=z+.125*np.cos((y1+17.)*.073)+.115*np.cos((x1-.6)*.072)+.136*np.cos(j*math.pi)
            P.append((x1,y1,A,(.113+.037*np.cos(j*math.pi))*scale,(.105+.032*np.cos(j*math.pi))*scale))
        batch.append(tube(P,main=(0.,0.,1.),path_n=0,n=12)[:2])
    return G(*concat(batch))

def roller(x,w,outer,inner):
    h=w/2.;e=min(.21,h*.22);C=(x,PIV[1],PIV[2])
    p=((-h,outer-e),(-h+e,outer),(h-e,outer),(h,outer-e),(h,inner+e*.42),
       (h-e,inner),(-h+e,inner),(-h,inner+e*.42))
    return disc(p,C,72,0,True)
def piv_pin():
    p=((-21.75,.80),(-21.48,1.14),(-20.94,1.42),(-20.22,1.41),(-19.88,.867),
       (19.88,.867),(20.22,1.41),(20.94,1.42),(21.48,1.14),(21.75,.80))
    return disc(p,tuple(PIV),72,0)
def axle_leaf(s,moving):
    if moving:return slab(s*4.98,23.04,10.47,6.17,1.42,7.78,8.46,.16)
    return slab(s*16.09,31.02,9.31,7.18,1.95,1.66,7.64,.27)
def tab():
    return slab(0.,-55.12,13.3,10.19,2.55,8.16,9.25,.33)

FONT={
"N":("1001","1101","1011","1001","1001"),"A":("0110","1001","1111","1001","1001"),
"M":("10001","11011","10101","10001","10001"),"E":("1111","1000","1110","1000","1111"),
"R":("1110","1001","1110","1010","1001"),"T":("11111","00100","00100","00100","00100"),
"U":("1001","1001","1001","1001","0110"),"C":("0111","1000","1000","1000","0111"),
"O":("0110","1001","1001","1001","0110"),"K":("1001","1010","1100","1010","1001"),
}
def markings():
    # Real fictional dark print, included on an editable card, with no PII.
    batch=[]
    for word,y in (("CONTACT",10.18),("NAME",-5.04),("RETURN",-24.26)):
        x=-15.5;s=.54
        for w in word:
            L=FONT[w]
            for r,row in enumerate(L):
                for c,v in enumerate(row):
                    if v=="1":batch.append(slab(x+c*s,y-r*s,.47,.47,.15,3.065,3.127,.04)[:2])
            x+=(len(L[0])+1)*s
    for y,l in ((4.42,30.5),(-14.23,32.0),(-33.88,32.0),(-42.51,25.0)):
        batch.append(slab(-15.56+l/2.,y,l,.32,.15,3.066,3.132,.036)[:2])
    return G(*concat(batch))

def design():
    def A(n,k,g):return n,k,g,None
    d=[A("Chestnut_rounded_leather_back","back",slab(0.,-11.3,56.2,105.1,9.4,.18,1.94,.52,.13)),
       A("Bonded_dark_edge_welt","welt",slab(0.,-11.15,56.25,104.88,9.3,.70,1.62,.22,.09)),
       A("Cocoa_open_window_real_bezeled_frame","back",pocket_frame()),
       A("Left_raised_card_channel_wall","welt",slab(-24.42,-13.49,5.31,88.79,2.21,1.48,4.16,.28)),
       A("Right_raised_card_channel_wall","welt",slab(24.42,-13.49,5.31,88.79,2.21,1.48,4.16,.28)),
       A("Foot_closed_end_card_stop","welt",slab(0.,-58.2,47.5,6.9,2.34,1.34,4.05,.32)),
       A("Oat_sidewall_frame_doubled_lockstitches","sew",needle_loop(49.76,88.8,7.39,-14.42,5.51,137,lambda y:y<24.,.89)),
       A("Long_returning_woven_luggage_handle_loop","band",ribbon(MAIN,13.42,1.23,195)),
       A("Short_buckle_fixing_and_wrapping_webbing","band",ribbon(ANCHOR,12.31,1.10,140)),
       A("Brass_adjustable_buckle_through_frame","metal",buckle()),
       A("Brass_crossbar_between_routed_webbing_passes","metal",bar()),
       A("Polished_captive_privacy_hinge_pin","metal",piv_pin()),
       A("Move_Paprika_raised_privacy_cover","flap",flap()),
       A("Move_Oat_overturned_cover_lockstitches","sew",needle_loop(49.3,80.68,6.2,-16.45,8.40,125,None,.90)),
       A("Move_Small_tactile_cover_lift_tab","flap",tab()),
       A("Card_Tactile_slide_out_blank_id","paper",slab(0.,-9.69,41.62,83.70,3.12,2.51,3.102,.19)),
       A("Card_Placeholder_print_no_personal_information","ink",markings())]
    for s,k in ((1,"R"),(-1,"L")):
        d.extend((A(f"Fixed_{k}_brass_hinge_bearing","metal",roller(s*16.04,8.26,2.10,1.16)),
          A(f"Move_{k}_sleeved_hinge_bearing","metal",roller(s*4.97,9.75,2.06,1.13)),
          A(f"Fixed_{k}_hinge_onto_tag_shoulder","metal",axle_leaf(s,False)),
          A(f"Move_{k}_hinge_onto_underside_of_privacy_panel","metal",axle_leaf(s,True))))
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
    u=a.uv_layers.new(name="Port Ember / directionally mapped original leather, textile and brass")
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

def actor(s,n,p):
    o=bpy.data.objects.new(n,None);s.collection.objects.link(o)
    o.empty_display_type="PLAIN_AXES";o.empty_display_size=.011
    o.location=tuple(np.asarray(p)*M);return o

def hinge_angle(node,theta):
    node.rotation_mode="XYZ";node.rotation_euler=(theta,0.,0.)
def shifted(node,y):
    node.location=(0.,y*M,0.)

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").exists():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False)
    s=empty();s["asset_id"]=ASSET
    s["pose"]="Privacy hinge rotates about local X; blank card may slide toward +Y only when cover is open."
    a=actor(s,"Privacy_cover_real_pivot",PIV);hinge_angle(a,0.)
    c=actor(s,"Identification_card_real_slide",(0.,0.,0.));shifted(c,0.)
    mats={k:woven(*q) for k,q in MATS.items()}
    for n,k,g,mi in design():
        o=obj(n,g,[mats[k]],mi)
        if n.startswith("Move_"):
            o.parent=a;o.location=tuple(-PIV*M)
        if n.startswith("Card_"):o.parent=c
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=False,export_yup=True,export_cameras=False,export_lights=False)
    print(ASSET,"BUILD COMPLETE",out,flush=True)

def section(Q,h,ax):return cut(Q[1],float(h),ax)
def tight(Q):
    deck=Q["Chestnut_rounded_leather_back"];frame=Q["Cocoa_open_window_real_bezeled_frame"]
    card=Q["Card_Tactile_slide_out_blank_id"];end=Q["Foot_closed_end_card_stop"]
    L=Q["Left_raised_card_channel_wall"];R=Q["Right_raised_card_channel_wall"]
    panel=Q["Move_Paprika_raised_privacy_cover"]
    # Sections at every card edge after 25 present-to-extraction positions;
    # first positions include the real bottom stop; all positions use same solid.
    front=card[0][:,1].max();lower=card[0][:,1].min();stop=end[0][:,1].max()
    assert .55<lower-stop<4.20,(lower,stop)
    paper=[];side=[];concealed=0;visible=0;clear=[]
    for y in np.linspace(-43.713,18.871,30):
        T=section(card,y,1);K=section(panel,y,1);D=section(deck,y,1);F=section(frame,y,1)
        assert len(T)>10 and len(F)>10 and len(K)>5 and len(D)>5,("seat",y,len(T),len(F),len(K),len(D))
        for x in np.linspace(-19.473,19.473,31):
            H=line(T,x);G0=line(D,x);K0=line(K,x);F0=line(F,x)
            assert len(H)>=2 and len(G0)>=2 and len(K0)>=2
            dz=H.min()-G0.max();cap=K0.min()-H.max()
            assert .34<dz<.91 and 2.85<cap<4.32,(x,y,H,G0,K0,dz,cap)
            paper.append(dz);concealed+=1
            if len(F0)==0:visible+=1
    assert visible>=790,(visible,concealed)
    for lift in np.linspace(0.,SLIDE,25):
        for y in np.linspace(-43.51,28.17,30):
            if not (lower+.13<y-lift<front-.13):continue
            C=section(card,y-lift,1);W=[section(T,y,1) for T in (L,R)]
            zz=2.807
            lr=[line(A[:,:,::-1],zz) for A in W];cs=line(C[:,:,::-1],zz)
            if not len(cs):continue
            assert all(len(a)>=2 for a in lr)
            sl=cs.min()-lr[0].max();sr=lr[1].min()-cs.max()
            assert min(sl,sr)>.67 and max(sl,sr)<6.9,(y,lift,sl,sr)
            side.extend((sl,sr))
            if 23.25<y<31.93:
                D=section(deck,y,1);F=section(frame,y,1)
                for x in (-16.55,-6.71,0.31,8.04,15.63):
                    f=line(F,x);c=line(C,x);d=line(D,x)
                    if len(f) and len(c) and len(d):
                        q=f.min()-c.max();w=c.min()-d.max()
                        assert .49<q<1.35 and .32<w<.95,(y,lift,x,q,w)
                        clear.append(min(q,w))
    assert len(side)>800 and len(clear)>80,(len(side),len(clear))
    assert front+SLIDE>frame[0][:,1].max()+50.0
    return paper,side,clear,concealed,visible

def turned(v,theta):
    a=np.cos(theta);b=np.sin(theta)
    R=np.array(((1.,0.,0.),(0.,a,-b),(0.,b,a)))
    return (v-PIV)@R.T+PIV
def hinge(Q):
    pin=Q["Polished_captive_privacy_hinge_pin"]
    cp=[];ax=[]
    for key in ("Fixed","Move"):
        for side in ("L","R"):
            n=f"{key}_{side}_"+("brass_hinge_bearing" if key=="Fixed" else "sleeved_hinge_bearing")
            O=Q[n];xlo,xhi=O[0][:,0].min(),O[0][:,0].max()
            for x in np.linspace(xlo+.39,xhi-.39,14):
                cp+=gaps(section(O,x,0),section(pin,x,0),PIV[1:],39,.218,.37,"real hinge pin bore",(n,x))
            if side=="R":ax.append((xlo,xhi))
    assert 1.90<ax[0][0]-ax[1][1]<2.24,ax
    panel=Q["Move_Paprika_raised_privacy_cover"];deck=Q["Cocoa_open_window_real_bezeled_frame"]
    # Sample true lower and upper leather elevations on a fixed XY lattice.
    # A triangulator may add or remove diagonals but cannot add test witnesses.
    X=np.linspace(-22.713,22.297,29);Y=np.linspace(-55.871,20.142,31)
    samples=[];walls=[]
    for x in X:
        K=section(panel,x,0)
        assert not len(line(K,-61.421)) and not len(line(K,27.517)),(x,"outer negative control")
        for y in Y:
            W=line(K,y)
            W=W[np.r_[True,np.diff(W)>.002]] if len(W) else W
            assert len(W)==2 and 1.72<W[1]-W[0]<2.008,(x,y,W)
            samples.extend(((x,y,W[0]),(x,y,W[1])))
            walls.append(float(W[1]-W[0]))
    assert len(walls)==899
    samples=np.asarray(samples);gates=[]
    for a in np.linspace(0.,OPEN,45):
        W=turned(samples,a);z=W[:,2].min()
        # Whole grid moves over the highest actual portion of the front seat.
        assert z>deck[0][:,2].max()+.66,(a,z)
        gates.append(float(z-deck[0][:,2].max()))
    final=turned(panel[0],OPEN);exposed=final[:,2].max()
    assert exposed>83.89 and final[:,1].min()>21.0,(exposed,final[:,1].min())
    return cp,ax[0][0]-ax[1][1],gates,exposed,walls

def hardware(Q):
    long=Q["Long_returning_woven_luggage_handle_loop"]
    short=Q["Short_buckle_fixing_and_wrapping_webbing"]
    buckle0=Q["Brass_adjustable_buckle_through_frame"]
    bar0=Q["Brass_crossbar_between_routed_webbing_passes"]
    A=section(long,0.041,0);B=section(short,.453,0);C=section(buckle0,.171,0);D=section(bar0,.512,0)
    # Outside grips fit through a real loop. Test 21 positions for radius, not render prop scale.
    grip=[]
    for cy in np.linspace(78.43,88.61,21):
        d=point_dist(A,(cy,13.84))-7.15
        assert 3.01<d<5.55,(cy,d)
        w=line(A,cy)
        assert len(w)==4 and w[1]<13.84-7.15<13.84+7.15<w[2],(cy,w)
        grip.append(d)
    # Two real uninterrupted slots, not embossed decoration. At crossbar height
    # the webbing's solid actually traverses one slot each side of a solid bar.
    zs=23.98
    LT=line(A[:,:,::-1],zs);BR=line(D[:,:,::-1],zs);BW=line(C[:,:,::-1],zs);ST=line(B[:,:,::-1],zs)
    assert len(BR)==2 and len(BW)==4 and len(ST)>=2 and len(LT)>=5,(LT,BR,BW,ST)
    px=(BW[1]+.12,BR[0]-.13);qx=(BR[1]+.13,BW[2]-.14)
    p=[y for y in LT if px[0]<y<px[1]];q=[y for y in LT if qx[0]<y<qx[1]]
    assert len(p)>=2 and len(q)>=2,(LT,p,q,px,qx)
    assert len([y for y in ST if px[0]<y<px[1]])>=2,(ST,px)
    assert not segment_cross(C,A) and not segment_cross(D,A),("unintended brass/webbing crossing",BR,BW)
    c=[]
    for y in np.linspace(62.28,64.82,21):
        Z=line(A,y);H=line(D,y)
        assert len(Z)>=4 and len(H)>=2,(y,Z,H)
        dz=H.min()-Z[-1]
        assert .48<dz<3.14,(y,dz,Z,H)
        c.append(dz)
    return (grip,p,q,c,[float(px[1]-px[0]),float(qx[1]-qx[0])],ST.tolist())

def native_motion(pivot,card,mesh):
    tab0=next(o for o in mesh if o.name.split(".")[0]=="Move_Small_tactile_cover_lift_tab")
    c0=next(o for o in mesh if o.name.split(".")[0]=="Card_Tactile_slide_out_blank_id")
    def one(o):return np.asarray(tuple(o.matrix_world@o.data.vertices[0].co))*1000.
    a0=one(tab0);y0=one(c0)
    hinge_angle(pivot,OPEN);shifted(card,SLIDE);bpy.context.view_layer.update()
    a=one(tab0);y=one(c0)-y0
    assert np.linalg.norm(a-turned(a0,OPEN))<.007,(a,turned(a0,OPEN))
    assert np.linalg.norm(y-np.asarray((0.,SLIDE,0.)))<.009,y
    hinge_angle(pivot,0.);shifted(card,0.);bpy.context.view_layer.update()
    assert np.linalg.norm(one(tab0)-a0)<.008 and np.linalg.norm(one(c0)-y0)<.008
    return {"leaf_last_z_mm":float(a[2]),"actual_slide_mm":float(y[1])}

def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,_,_ in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==25,(len(mesh),len(D))
    a=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Privacy_cover_real_pivot")
    c=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Identification_card_real_slide")
    assert np.linalg.norm(np.asarray(tuple(a.matrix_world.translation))*1000.-PIV)<.003
    A={};T={};V=[]
    for o in mesh:
        n=o.name.split(".")[0];k=D[n]
        v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices],dtype=np.float64)*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        m=topology(v,f);r=normals(v,f);vv=vol(v,f)
        assert m==r==0 and vv>.054 and np.isfinite(v).all(),(n,m,r,vv)
        assert o.data.uv_layers and len(o.data.materials)==1,n
        if n.startswith("Move_"):assert o.parent==a,(n,o.parent)
        if n.startswith("Card_"):assert o.parent==c,(n,o.parent)
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles()
            parts=v[np.array([tuple(t.vertices) for t in o.data.loop_triangles])]
        else:parts=triangles(v,f)
        T[n]=(v,parts);V.append(v)
        A[n]=dict(vertices=len(v),faces=len(f),non_two_incident=m,reversed_local_edges=r,volume_mm3=vv,
                  dimensions_mm=np.ptp(v,axis=0).tolist(),surface=k)
    paper,side,mouth,cover,window=tight(T);bo,ax,draft,end,walls=hinge(T);g,p,q,b,slots,short=hardware(T)
    dims=np.ptp(np.concatenate(V),axis=0)
    result=dict(asset=ASSET,format=mode,actual_objects=A,function_checks=dict(bounds_mm=dims.tolist(),
      triangulated_hinge_bore_checks=len(bo),clear_hinge_radial_mm=[min(bo),max(bo)],clear_between_leaf_and_fixed_axial_mm=ax,
      measured_privacy_cover_pose_count=len(draft),opened_maximum_flap_elevation_mm=float(end),
      actual_privacy_wall_probe_count=len(walls),privacy_wall_thickness_mm=[min(walls),max(walls)],
      actual_privacy_sweep_clearance_probe_count=len(draft)*len(walls)*2,
      minimum_privacy_cover_to_original_bezel_mm=min(draft),
      privacy_cover_front_face_witnesses=cover,pocket_open_window_witnesses=window,actual_slot_pocket_underside_checks=len(paper),
      swept_card_sidewall_clearance_witnesses=len(side),swept_gate_actual_vertical_clearance_witnesses=len(mouth),
      min_side_sweep_mm=min(side),min_vertical_gate_sweep_mm=min(mouth),assessed_card_travel_mm=SLIDE,
      true_hardware_aperture_slot_depth_mm=slots,woven_return_thread_on_both_sides_of_bar_mm=(p,q),
      actual_lower_anchor_slot_crossings_mm=short,min_gap_from_return_to_brass_bar_mm=min(b),
      fitted_handle_positions=len(g),min_handle_fixture_clearance_mm=min(g),editable_pose=native_motion(a,c,mesh),
      scope="Digital geometry and authored sizes only. Unlettered outside; sample category labels, no personal details."),
      blender=bpy.app.version_string)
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

def photo_grip():
    # A neutral silhouette only, not the archived suitcase or a second asset.
    C=(0.,83.62,13.84)
    grip=disc([(-70.,5.5),(-64.,6.9),(-49.,7.11),(0.,7.15),(49.,7.11),(64.,6.9),(70.,5.5)],C,85,0)
    end=slab(0.,101.82,157.40,67.42,17.1,-4.01,.07,1.03)
    m=woven("Photo only / muted moss suitcase handle",(.068,.106,.093),.735,.149,"welt")
    q=woven("Photo only / deep eucalyptus grip anchors",(.061,.083,.074),.760,.084,"welt")
    return [obj("Photo_mock_handle_traverses_real_loop",grip,[m]),obj("Photo_only_eucalyptus_case_edge",end,[q])]

def render(out,mode,view,size,samples):
    path=out/f"{mode}-{view}-{size}.png"
    if path.exists():raise FileExistsError(path)
    s=load(out,mode);assets=[o for o in s.objects if o.type=="MESH"]
    pivot=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Privacy_cover_real_pivot")
    card=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Identification_card_real_slide")
    if view in ("use","card","window"):
        hinge_angle(pivot,OPEN if view!="card" else math.radians(-144.0))
        if view=="card":shifted(card,SLIDE)
    props=photo_grip() if view=="use" else []
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=2.5,location=(0.,0.,-.00435 if props else -.00012))
    m=bpy.data.materials.new("Photo only / cocoa suede tabletop");m.use_nodes=True
    n=m.node_tree.nodes;l=m.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.044,.032,.031,1.);p.inputs["Roughness"].default_value=.887
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=847.;b.inputs["Strength"].default_value=.205;b.inputs["Distance"].default_value=.000127
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(m)
    for name,p0,e,w,h,col in (
        ("Apricot linen key grazing grain",(-.185,-.132,.145),17.6,.136,.178,(1.,.899,.786)),
        ("Muted amber slot-defining rim",(.179,.153,.148),14.7,.103,.149,(1.,.876,.706)),
        ("Cool open shade hand bounce",(.092,-.176,.183),4.7,.107,.151,(.870,.944,1.)),
        ("Weak warm back card",(-.14,.135,.079),3.0,.092,.137,(1.,.834,.723))):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=p0;aim(o,(0.,.025,.017))
    w=bpy.data.worlds.new("Photo only / chestnut fill");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.390,.331,.312,1.)
    p.inputs["Strength"].default_value=.141
    d=bpy.data.cameras.new("Port Ember / real window and webbing photos");d.type="ORTHO";d.clip_start=.001;d.clip_end=3.
    o=bpy.data.objects.new(d.name if hasattr(d,"name") else "Port Ember / camera",d)
    s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(.153,-.207,.269);aim(o,(0.,.020,.015));framed(o,assets,aspect)
    elif view=="use":
        o.location=(.141,-.154,.235);aim(o,(0.,.022,.037));framed(o,assets+props,aspect)
    elif view=="card":
        o.location=(-.162,-.204,.297);aim(o,(0.,.027,.028));framed(o,assets,aspect)
    elif view=="back":
        o.location=(-.165,.164,.094);aim(o,(0.,.033,.016));framed(o,assets,aspect)
    elif view=="window":
        o.location=(.094,-.137,.154);aim(o,(-.000,-.011,.016));d.ortho_scale=.124
    else:
        o.location=(.097,.152,.083);aim(o,(.001,.066,.020));d.ortho_scale=.076
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.46
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(path);bpy.ops.render.render(write_still=True)
    print(ASSET,"RENDER COMPLETE",path,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","use","card","window","back"),nargs="?")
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
