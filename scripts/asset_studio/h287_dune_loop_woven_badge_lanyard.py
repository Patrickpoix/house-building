"""H287 Dune Loop, original flat woven neck lanyard for visible badge display.
Functional references only:
https://identicard.com/products/flat-5-8-lanyard-breakaway
https://assets.durable.eu/dam/media/33/338849/FactSheet_TEXTILBAND_rPET_02_09_2024_A_UK.pdf
True fitted textile loop, connectors and captive digital swivel. No security,
identity, protective function or release-force claim. Photography uses a blank
abstract card only, never exported, no credential or barcode.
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

ASSET="H287";STEM="h287_dune_loop_woven_badge_lanyard";M=.001;TAU=math.tau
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


PIV=np.asarray((.06,-194.26,4.02))
MATS={
 "textile":("Dune Loop / woven red clay flax with saffron ends",(.283,.099,.068),.807,.298,"band"),
 "stitch":("Dune Loop / scored oat backstitch reinforcement",(.446,.326,.164),.705,.238,"linen"),
 "leather":("Dune Loop / chestnut matte folded yoke",(.242,.109,.064),.681,.184,"flap"),
 "soft":("Dune Loop / smoky plum closure polymer",(.114,.059,.061),.696,.101,"welt"),
 "bronze":("Dune Loop / warm matte nickel swivel",(.403,.274,.156),.453,.070,"brass"),
 "dark":("Dune Loop / deep spruce sleeve trim",(.076,.112,.082),.769,.122,"welt"),
 "leaf":("Dune Loop / restrained honey trigger",(.279,.169,.083),.454,.063,"brass"),
}
def plan(s):
    P=((9.16,157.41,2.62),(35.41,158.92,3.02),(58.09,154.31,4.95),(81.58,144.12,7.68),
      (101.21,125.7,11.14),(111.72,97.26,12.03),(116.57,65.19,9.56),(116.92,28.91,5.79),
      (112.91,-5.73,3.4),(101.82,-44.21,2.87),(87.29,-78.9,3.13),(66.95,-108.73,3.96),
      (43.67,-134.11,4.27),(25.17,-151.28,4.37),(13.12,-165.18,4.95),(1.26,-177.92,5.31))
    return np.asarray([(s*x,y+.93*(s>0)*np.sin(i*.45),z+.29*(s<0)*np.sin(i*.7)) for i,(x,y,z) in enumerate(P)])
def flat_band(s):
    P=plan(s);d=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    q=np.linspace(0.,d[-1],433)
    c=stack(*(cubic(q,d,P[:,j]) for j in range(3)))
    T=unit(np.gradient(c,axis=0))
    A=unit(np.cross(T,np.array((0.,0.,1.))))
    B=unit(np.cross(T,A));psi=.139*np.sin(q*.0251)+.070*np.cos(q*.043)
    U=np.cos(psi)[:,None]*A+np.sin(psi)[:,None]*B
    V=np.cross(T,U)
    a=np.arange(44)*TAU/44.;x=np.sign(np.cos(a))*abs(np.cos(a))**.261
    z=np.sign(np.sin(a))*abs(np.sin(a))**.433
    gain=1.+.032*np.sin(q*.0213)+.017*np.cos(q*.0386)
    R=c[:,None,:]+U[:,None,:]*x[None,:,None]*9.11*gain[:,None,None]+V[:,None,:]*z[None,:,None]*.91
    f=[]
    for j in range(len(q)-1):f+=rows(j*len(a),(j+1)*len(a),len(a))
    f.extend((tuple(range(len(a))),tuple(range(R.size//3-1,R.size//3-1-len(a),-1))))
    UV=stack(np.broadcast_to(.5+x*.47,(len(q),len(x))),np.broadcast_to(q[:,None]/56.23,(len(q),len(x))))
    return G(R.reshape(-1,3),f,UV.reshape(-1,2))
def front_yoke(top):
    Z=7.05 if top else 1.74
    return slab(0.,-167.79,29.17,34.85,6.09,Z,Z+2.25,.89,.081)
def yoke_return(s):
    P=((-13.81,2.66,2.48),(-13.15,4.02,3.2),(-9.37,4.89,3.76),(-4.91,5.28,3.98),
       (4.86,5.21,3.98),(9.82,4.81,3.65),(13.41,4.31,3.14),(14.09,2.88,2.42))
    return disc(P,(0.,-181.13,4.40),91,0,False,.453)
def primary_eye():
    p=((2.31,22.84,17.20,4.67),(2.68,24.76,18.95,5.48),(3.79,25.16,19.46,5.63),
        (5.33,25.06,19.46,5.58),(6.08,24.15,18.44,5.12),(6.20,20.14,13.81,3.28),
        (5.64,19.18,12.67,3.06),(3.15,19.11,12.61,3.02),(2.56,19.98,13.67,3.21))
    v=[];f=[];n=80
    for z,w,l,r in p:
        a=round_rect(w,l,r)
        v.extend(np.c_[a[:,0],a[:,1]-183.71,np.full(n,z)])
    for j in range(len(p)):f+=rows(j*n,((j+1)%len(p))*n,n)
    return G(v,f)
def loop_roll():
    p=((1.86,3.76,7.11),(2.18,5.03,8.01),(3.2,5.51,8.47),(5.91,5.81,8.74),
       (7.22,5.1,7.96),(7.51,3.83,6.47))
    return disc(p,(0.,-185.22,0.),113,2,False,.524)
def stem():
    p=((-203.69,2.21),(-202.75,3.91),(-201.68,4.34),(-199.91,4.39),(-199.25,2.21),
       (-186.21,2.18),(-185.6,3.21),(-184.88,3.54),(-183.91,3.51),(-183.31,2.12))
    return disc(p,(PIV[0],0.,PIV[2]),98,1)
def sleeve():
    p=((-198.97,3.4),(-198.64,4.73),(-197.77,5.42),(-193.1,5.61),(-190.18,4.98),(-189.54,3.45),
       (-189.47,2.71),(-190.05,2.53),(-198.52,2.53),(-198.93,2.72))
    return disc(p,(PIV[0],0.,PIV[2]),115,1,True)
def j_body():
    p=((.06,-197.14,4.02,3.23,3.52),(-2.58,-202.88,4.02,3.19,3.18),(-8.38,-208.55,4.02,3.02,3.00),
       (-10.61,-214.71,4.02,2.71,2.72),(-9.83,-224.03,4.02,2.60,2.61),(-6.48,-229.11,4.02,2.45,2.48),
       (.22,-232.15,4.02,2.38,2.47),(7.14,-230.01,4.02,2.39,2.47),(10.89,-225.32,4.02,2.38,2.39),
       (10.88,-219.31,4.02,2.28,2.30),(8.84,-215.12,4.02,1.72,1.81))
    return tube(p,main=(0.,0.,1.),path_n=154,n=44)
def fixed_ear():
    q=((2.06,2.29),(2.29,3.17),(3.12,3.47),(4.73,3.42),(5.45,3.08),
       (5.81,2.05),(5.77,1.25),(5.48,1.08),(2.5,1.08),(2.09,1.27))
    return disc(q,(2.62,-203.03,0.),94,2,True)
def gate():
    q=((2.31,-202.11,4.02,1.68,1.36),(3.91,-204.63,4.02,1.51,1.31),(5.22,-207.76,4.02,1.33,1.23),
       (7.19,-211.46,4.02,1.00,1.12),(8.09,-213.46,4.02,.80,.96),(8.66,-215.01,4.02,.63,.77))
    return tube(q,main=(0.,0.,1.),path_n=79,n=32)
def gate_pin():
    p=((1.31,.73),(1.46,1.32),(2.05,1.39),(2.48,.81),(5.36,.81),(5.81,1.32),(6.49,1.3),(6.67,.67))
    return disc(p,(2.62,-203.03,0.),101,2)
def trigger_pad():
    return slab(3.72,-207.07,4.73,7.91,1.64,4.10,5.57,.35)
def collar_case():
    # Wide self-aligning rear connector. No claim that it releases under load.
    p=((-19.39,9.51,3.08),(-18.78,10.15,3.78),(-17.01,11.55,4.44),(-5.28,11.68,4.51),
       (-2.41,11.19,4.25),(-1.42,10.45,3.95),(-1.19,9.88,3.31),(-1.24,8.56,2.71),
       (-2.46,8.41,2.57),(-15.87,8.38,2.44),(-18.51,8.58,2.47),(-19.36,8.79,2.88))
    return disc(p,(0.,157.75,3.41),130,0,True,.269)
def guide_plug():
    p=((-11.81,7.56,1.82),(-11.31,7.99,2.02),(-9.88,7.75,2.17),(-1.01,7.83,2.24),
       (-.98,7.92,2.25),(-.81,10.15,3.45),(.13,11.06,4.12),(3.28,11.33,4.43),
       (16.09,11.39,4.44),(18.31,10.81,3.94),(19.42,9.86,3.35))
    return disc(p,(0.,157.75,3.41),128,0,False,.299)
def collar_ends(s):
    p=((-22.1,10.92,2.61),(-20.88,11.03,3.02),(-18.95,11.31,3.19),(-16.26,11.08,2.88),
       (-15.99,9.41,2.25),(-16.3,8.73,1.90),(-21.22,8.72,1.87),(-22.09,9.14,2.07))
    v,f,uv=disc(p,(0.,157.75,2.95),108,0,True,.281)
    v[:,0]*=s
    return G(v,f,uv)
def bartack(s):
    a=[]
    for j,x in enumerate(s*np.linspace(.61,8.48,6)):
        for y in (-161.22,-168.15,-173.4):
            a.append(tube([(x-.62,y-.13,9.39,.218,.164),(x,y,9.59,.249,.217),(x+.62,y+.12,9.4,.218,.165)],
                 main=(0.,0.,1.),path_n=10,n=15)[:2])
    for j,z in enumerate(np.linspace(-7.56,7.41,13)):
        for x in (22.31,25.14):
            a.append(tube([(s*x,157.6+z-.49,4.37,.20,.15),(s*x,157.6+z,4.57,.25,.22),
                (s*x,157.6+z+.54,4.42,.22,.17)],main=(0.,0.,1.),path_n=8,n=12)[:2])
    return G(*concat(a))
def design():
    A=lambda n,k,g:(n,k,g)
    return [A("Left_continuous_woven_neck_fall","textile",flat_band(-1)),
      A("Right_continuous_woven_neck_fall","textile",flat_band(1)),
      A("Wheat_closed_box_neck_join_lockstitches","stitch",bartack(-1)),
      A("Wheat_front_yoke_and_right_rear_lockstitches","stitch",bartack(1)),
      A("Rear_plum_true_open_fitted_connector_socket","soft",collar_case()),
      A("Rear_plum_independent_rounded_connector_insert","soft",guide_plug()),
      A("Left_back_closed_sliding_cuff","dark",collar_ends(1)),
      A("Right_back_closed_sliding_cuff","dark",collar_ends(-1)),
      A("Chest_yoke_upper_cinnamon_flex_layer","leather",front_yoke(True)),
      A("Chest_yoke_separate_bottom_turned_flex_layer","leather",front_yoke(False)),
      A("Rounded_folded_join_display_carrier_lead","leather",yoke_return(0)),
      A("Front_true_through_badge_support_primary_eye","bronze",primary_eye()),
      A("Front_nickel_joiner_spindle_support","bronze",loop_roll()),
      A("Fixed_true_swivel_captive_axle","bronze",stem()),
      A("Turn_Actual_swivel_cylindrical_bore","bronze",sleeve()),
      A("Turn_Rounded_noncredential_display_J_hook","bronze",j_body()),
      A("Turn_True_rolled_gate_bored_ear","bronze",fixed_ear()),
      A("Turn_Independent_small_badge_swivel_gate","leaf",gate()),
      A("Turn_True_fixed_gate_spindle","bronze",gate_pin()),
      A("Turn_Matte_widened_trigger_plate","leaf",trigger_pad())]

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
        base=c=np.asarray(c)
        z1=.92*np.exp(-((U-.125)/.042)**4)+.92*np.exp(-((U-.875)/.042)**4)
        z2=.92*np.exp(-((U-.193)/.017)**4)+.92*np.exp(-((U-.807)/.017)**4)
        c=base+z1[:,:,None]*np.array((.198,.117,.030))+z2[:,:,None]*np.array((.037,.111,.063))
    elif k=="brass":
        p.inputs["Metallic"].default_value=.81
        t+=.046*np.cos(TAU*(U*112.+V*4.))+.029*np.cos(TAU*(V*11.+U*7.))
    elif k=="paper":
        t-=.038*np.maximum(0.,f-1.18);t+=.051*np.cos(TAU*(U*73.+V*78.))*.35
    elif k=="linen":
        t+=.13*np.cos(TAU*(U*142.+V*117.))
    c=np.asarray(c);im=img(n+" / original packed color map",c*(1.+t[:,:,None]))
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
    u=a.uv_layers.new(name="Dune Loop / directionally mapped original leather, textile and brass")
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


def actor(s):
    a=bpy.data.objects.new("Actual_badge_swivel_Y_axis",None);s.collection.objects.link(a)
    a.empty_display_type="PLAIN_AXES";a.empty_display_size=.012
    a.location=tuple(PIV*M);a.rotation_mode="XYZ";return a
def pose(a,t):
    a.rotation_mode="XYZ";a.rotation_euler=(0.,t,0.)
def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").exists():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False)
    s=empty();s["asset_id"]=ASSET;s["pose"]="Flat desk-laid neck loop, editable captive distal swivel. No load or credential."
    a=actor(s);I={k:woven(*m) for k,m in MATS.items()}
    for n,k,g in design():
        o=obj(n,g,[I[k]])
        if n.startswith("Turn_"):
            o.parent=a;o.location=tuple(-PIV*M)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=False,export_yup=True,export_cameras=False,export_lights=False)
    print(ASSET,"BUILD COMPLETE",out,flush=True)

def sec(Q,x,axis):return cut(Q[1],float(x),axis)
def dist(Q,p):return point_dist(Q,np.array(p))
def pair(a,d):
    a=a[np.r_[True,np.diff(a)>.003]] if len(a) else a
    assert len(a)==2 and a[1]>a[0],(d,a)
    return a
def rotated(V,t):
    a=np.cos(t);b=np.sin(t)
    return (V-PIV)@np.asarray(((a,0.,-b),(0.,1.,0.),(b,0.,a)))+PIV
def neck(Q):
    L=Q["Left_continuous_woven_neck_fall"];R=Q["Right_continuous_woven_neck_fall"]
    z=[];g=[];w=[];P=[]
    for y in np.linspace(-118.93,139.89,61):
        l=sec(L,y,1);r=sec(R,y,1)
        lx0,lx1=l[:,:,0].min(),l[:,:,0].max()
        rx0,rx1=r[:,:,0].min(),r[:,:,0].max()
        assert lx1<rx0 and 0.<rx0-lx1<226.,(y,lx0,lx1,rx0,rx1)
        g.append(float(rx0-lx1))
        for x,A in ((.5*(lx0+lx1),l),(.5*(rx0+rx1),r)):
            a=pair(line(A,x),(y,x))
            assert 1.57<a[1]-a[0]<2.25,(y,x,a)
            z.append(a[1]-a[0])
        # The projection is wider at the diagonal neck shoulders; geometry,
        # not a visual stroke, constrains its cradle.
        w.extend((lx1-lx0,rx1-rx0))
    for y in np.linspace(19.83,98.1,38):
        l=sec(L,y,1);r=sec(R,y,1)
        assert not len(line(l,0.071)) and not len(line(r,0.071)),y
        P.append(float(r[:,:,0].min()-l[:,:,0].max()))
    assert len(P)==38 and min(P)>193.,min(P)
    return z,g,w,P

def rear(Q):
    C=Q["Rear_plum_true_open_fitted_connector_socket"];P=Q["Rear_plum_independent_rounded_connector_insert"]
    L=Q["Left_continuous_woven_neck_fall"];R=Q["Right_continuous_woven_neck_fall"]
    O=np.array((157.75,3.41));V=[];W=[]
    for x in np.linspace(-10.999,-3.31,27):
        V+=gaps(sec(C,x,0),sec(P,x,0),O,57,.313,1.22,"rear tongue in genuine socket",x,True)
    for n,s,T in (("Left",1,L),("Right",-1,R)):
        F=Q[f"{n}_back_closed_sliding_cuff"]
        for x in s*np.linspace(-21.49,-16.77,17):
            a=sec(F,x,0);w=sec(T,x,0)
            assert len(a)>90 and len(w)>15,(n,x,len(a),len(w))
            for y in (155.31,157.69,158.81,160.0):
                k=line(a,y);u=line(w,y)
                assert len(k)==4 and len(u)==2,(n,x,y,k,u)
                z=min(u[0]-k[1],k[2]-u[1])
                assert .24<z<1.52,(n,x,y,k,u,z)
                W.append(z)
    return V,W

def lower(Q):
    P=Q["Fixed_true_swivel_captive_axle"];A=Q["Turn_Actual_swivel_cylindrical_bore"]
    J=Q["Turn_Rounded_noncredential_display_J_hook"]
    ear=Q["Turn_True_rolled_gate_bored_ear"];pin=Q["Turn_True_fixed_gate_spindle"]
    ring=Q["Front_true_through_badge_support_primary_eye"]
    results=[];gates=[];rim=[]
    for y in np.linspace(-198.41,-190.12,34):
        results+=gaps(sec(A,y,1),sec(P,y,1),PIV[[0,2]],61,.318,.60,"captive swivel bearing",y)
    for z in np.linspace(2.65,5.22,11):
        rim+=gaps(sec(ear,z,2),sec(pin,z,2),np.array((2.62,-203.03)),51,.23,.47,"actual light gate pin",z)
    T=sec(J,4.023,2)
    fit=[]
    for n,x in enumerate(np.linspace(-2.83,2.42,21)):
        z=dist(T,(x,-219.98))-3.08
        assert z>1.82,(x,z)
        fit.append(z)
    # The top textile-holder eye stays physically present above the pivot,
    # independently of the loaded detachable lower display clip.
    for z in np.linspace(3.19,5.49,19):
        q=line(sec(ring,z,2),.247)
        assert len(q)==4 and 12.61<q[2]-q[1]<14.02,(z,q)
        gates.append(q[2]-q[1])
    return results,rim,fit,gates

def witness_badge_interlace(Q):
    h=Q["Turn_Rounded_noncredential_display_J_hook"];v,f,u=blank_card_hanging_eye()
    P=(v,triangles(v,f));q=[]
    for y in np.linspace(-234.354,-233.784,15):
        H=sec(h,y,1);S=sec(P,y,1)
        assert len(H)>30 and len(S)>145 and not segment_cross(H,S),(y,len(H),len(S))
        xx=H[:,:,0].max()-H[:,:,0].min()
        z=line(S,H[:,:,0].mean())
        assert len(z)==4 and H[:,:,1].min()>z[1]+.23 and H[:,:,1].max()<z[2]-.22,(y,z)
        q.append(float(xx))
    return q
def native(a,Q):
    h=next(o for o in Q if o.name.split(".")[0]=="Turn_Rounded_noncredential_display_J_hook")
    def p():return np.asarray([tuple(h.matrix_world@x.co) for x in list(h.data.vertices)[::max(1,len(h.data.vertices)//61)]])*1000.
    Z=p();E=[]
    for t in (math.radians(36.),math.radians(88.)):
        pose(a,t);bpy.context.view_layer.update()
        E.extend(np.linalg.norm(p()-rotated(Z,t),axis=1).tolist())
    pose(a,0.);bpy.context.view_layer.update()
    assert len(E)>97 and max(E)<.012 and np.linalg.norm(p()-Z,axis=1).max()<.013,(len(E),max(E))
    return dict(verified_swivel_pose_degrees=(36.,88.),measured_vertices=len(E),digital_world_motion_error_mm=max(E))

def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,g in design()};P=[o for o in s.objects if o.type=="MESH"]
    assert len(P)==len(D)==20,(len(P),len(D))
    a=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Actual_badge_swivel_Y_axis")
    assert np.linalg.norm(np.asarray(tuple(a.matrix_world.translation))*1000.-PIV)<.005
    Q={};A={}
    for o in P:
        n=o.name.split(".")[0];k=D[n]
        v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices],dtype=np.float64)*1000.
        f=[tuple(p.vertices) for p in o.data.polygons];t=topology(v,f);r=normals(v,f);vv=vol(v,f)
        assert t==r==0 and vv>.07 and np.isfinite(v).all(),(n,t,r,vv)
        assert o.data.uv_layers and len(o.data.materials)==1,n
        if n.startswith("Turn_"):assert o.parent==a,n
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();I=np.asarray([tuple(t.vertices) for t in o.data.loop_triangles])
        else:I=np.asarray([(q[0],q[j],q[j+1]) for q in f for j in range(1,len(q)-1)])
        Q[n]=(v,v[I])
        A[n]=dict(material=k,mesh_parts=1,vertices=len(v),faces=len(f),volume_mm3=vv,dims_mm=np.ptp(v,axis=0).tolist(),
                  non_two_incident_edges=t,reversed=r)
    assert set(Q)==set(D)
    thick,g,w,p=neck(Q);rs,cuff=rear(Q);fit,ear,c,g2=lower(Q);nv=native(a,P);neutral_interlace=witness_badge_interlace(Q)
    out0=dict(asset=ASSET,format=mode,mesh=A,body_worn_badge_lanyard_checks=dict(
        world_size_mm=np.ptp(np.concatenate([v[0] for v in Q.values()]),axis=0).tolist(),paired_actual_textile_positions=len(g),
        measured_neck_void_crosses=len(p),actual_neck_void_min_mm=min(p),measured_textile_ply_mm=[min(thick),max(thick)],
        rear_real_coaxially_fitted_connector_sections=len(rs),rear_minimum_radial_fit_mm=min(rs),
        rear_textile_in_bored_cuff_sections=len(cuff),rear_minimum_fit_mm=min(cuff),
        actual_badge_attachment_ring_sections=len(g2),real_swivel_axis_witnesses=len(fit),real_gate_axle_through_sections=len(ear),
        fictional_passive_badge_fit_geometric_sites=len(c),blank_photo_eye_interlace_sections=len(neutral_interlace),real_user_edit_swivel_transform=nv,
        scope="Digital visual display neck strap. No credential, strength, break-away safety or use performance."),blender=bpy.app.version_string)
    raw=json.dumps(out0,indent=2,allow_nan=False);f=out/f"audit-{mode}.json"
    if not f.exists():f.write_text(raw+"\n",encoding="utf8")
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


def witness_card(A):
    matte=woven("Photo only / light apricot badge witness",(.494,.343,.197),.776,.153,"paper")
    edging=woven("Photo only / smoked coffee badge cartridge",(.106,.070,.058),.769,.167,"welt")
    paper=woven("Photo only / blank oat apron neutral card",(.722,.589,.390),.827,.085,"paper")
    # Vertical small eye physically crosses the horizontal J in the parked view.
    r=blank_card_hanging_eye()
    A.append(obj("Photo only / vertical physical empty holder eye",r,[edging]))
    A.append(obj("Photo only / warm empty card holder woven back",slab(.06,-270.65,69.1,55.27,6.32,1.11,3.07,.49),[edging]))
    A.append(obj("Photo only / completely blank paper test piece",slab(.06,-270.93,65.7,50.69,4.91,2.84,4.13,.43),[paper]))
    for y in (-269.06,-276.16):
        A.append(obj("Photo only / geometric not readable neutral bars",slab(-3.01,y,35.8,1.13,.51,4.04,4.18,.091),[matte]))
    A.append(obj("Photo only / folded card holder attachment fall",slab(.06,-241.17,15.81,20.9,3.07,1.64,3.72,.514),[edging]))
def blank_card_hanging_eye():
    W=[]
    for y,w,l,r in ((-229.84,13.75,10.71,2.33),(-229.33,14.84,11.52,2.78),(-228.41,14.67,11.44,2.70),
                    (-228.30,11.07,7.99,1.73),(-228.67,10.89,7.76,1.62),(-229.48,10.98,7.83,1.65),
                    (-229.84,11.21,8.10,1.76)):
        N=round_rect(w,l,r)
        W.extend(np.c_[N[:,0]+PIV[0],np.full(len(N),-234.24+(y+229.08)*.68),N[:,1]+PIV[2]])
    f=[];n=80
    for s in range(len(W)//n):f+=rows(s*n,((s+1)%(len(W)//n))*n,n)
    return G(W,f)

def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];A=[]
    a=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Actual_badge_swivel_Y_axis")
    if view=="swivel":pose(a,math.radians(64.))
    if view=="use":witness_card(A)
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=4.,location=(0.,0.,-.00270))
    m=bpy.data.materials.new("Photo-only / muted hearth fabric");m.use_nodes=True
    n=m.node_tree.nodes;l=m.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.039,.026,.031,1.);p.inputs["Roughness"].default_value=.876
    f=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    f.inputs["Scale"].default_value=701.;b.inputs["Strength"].default_value=.174;b.inputs["Distance"].default_value=.00013
    l.new(c.outputs["Object"],f.inputs["Vector"]);l.new(f.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(m)
    for name,where,e,w,h,col in (
       ("Wide warming apricot textile key",(-.255,-.290,.377),51.1,.203,.385,(1.,.908,.802)),
       ("Muted bronze side edge",(.244,.242,.339),40.7,.124,.297,(1.,.857,.723)),
       ("Soft dark linen fill",(.197,-.163,.261),13.2,.101,.184,(.885,.938,1.)),
       ("Faint back cuff warm light",(-.189,.225,.212),9.8,.097,.157,(1.,.853,.762))):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=where;aim(o,(0.,-.020,.022))
    w=bpy.data.worlds.new("Photo only / very mellow dark textile shade");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.376,.309,.294,1.);p.inputs["Strength"].default_value=.111
    d=bpy.data.cameras.new("Dune Loop / woven neckline and clip detail");d.type="ORTHO";d.clip_start=.001;d.clip_end=5.0
    o=bpy.data.objects.new("Dune Loop / true loop camera",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(.193,-.346,.503);aim(o,(0.,-.039,.007));framed(o,parts,aspect)
    elif view=="use":
        o.location=(.165,-.317,.533);aim(o,(0.,-.066,.012));framed(o,parts+A,aspect)
    elif view=="back":
        o.location=(-.181,.347,.388);aim(o,(0.,-.037,.007));framed(o,parts,aspect)
    elif view=="join":
        o.location=(-.091,.194,.138);aim(o,(-.004,.157,.006));d.ortho_scale=.103
    elif view=="swivel":
        o.location=(.077,-.225,.095);aim(o,(.003,-.204,.008));d.ortho_scale=.102
    else:
        o.location=(.074,-.273,.113);aim(o,(-.003,-.205,.008));d.ortho_scale=.113
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.54
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print(ASSET,"RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","use","join","swivel","back"),nargs="?")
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
