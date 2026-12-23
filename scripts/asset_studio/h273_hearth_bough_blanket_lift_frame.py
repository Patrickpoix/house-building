"""H273 Hearth Bough: original double-bed blanket-lifter visualization.
Function references, not product copies or medical claims:
https://www.vivehealth.com/collections/bed-assist-safety-aids/products/blanket-lifter
https://www.essentialaids.com/bedroom-aids/blanket-cradles/adjustable-blanket-cradle.html
Two low visual foot-end anchors, coordinated indexed-free crown translation,
and a shallow wide pair of blanket support rails. The bed and duvet are
photo-only actors. No installation, body-fit, safety, or force validation.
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

ASSET="H273";STEM="h273_hearth_bough_blanket_lift_frame";M=.001;TAU=math.tau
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
MATS={
 "oak":("Hearth Bough / buff-smoked oak anchor and leg heel",(.332,.220,.134),.57,.0,"wood"),
 "paint":("Hearth Bough / lightly fluted ceramic-taupe coated tube",(.239,.213,.165),.578,.0,"stone"),
 "bronze":("Hearth Bough / satin warm bronze height receiver",(.313,.202,.114),.477,.0,"bronze"),
 "dark":("Hearth Bough / muted soft charcoal neoprene",(.087,.081,.063),.812,.0,"rubber"),
 "linen":("Hearth Bough / laid green-taupe cloth edging",(.164,.188,.139),.856,.28,"linen"),
 "clay":("Hearth Bough / deep terra-cotta selector",(.291,.149,.089),.640,.10,"stone"),
}
def placed(v,f):
    v,f=data(v,f);return v,f,stack((v[:,0]+.32*v[:,1])/184.,(v[:,2]+.27*v[:,1])/158.)
def plate(side):
    x=side*PX
    P=((.78,46.49,405.2),(.82,53.47,419.87),(1.55,58.20,430.12),(3.26,60.16,435.1),
       (5.92,60.33,435.92),(10.72,60.31,435.97),(12.9,58.89,433.88),
       (14.33,55.49,430.94),(14.45,50.25,422.13))
    return disc(P,(x,-111.4,0.),176,2,False,.264)
def felt(side,zone):
    x=side*PX;y=(-329.7 if zone<0 else 173.3)
    P=((0.,36.21,81.19),(.14,40.11,86.5),(.57,43.12,89.81),(1.63,42.12,88.59),(2.18,38.29,84.22))
    return disc(P,(x,y,0.),122,2,False,.316)
def mount(side):
    x=side*PX;P=((10.72,27.1,20.7),(11.03,35.04,24.7),(13.28,41.02,27.52),
      (16.03,42.19,28.81),(21.29,40.63,27.47),(23.08,35.2,23.83),(24.13,27.41,18.92))
    return disc(P,(x,PY,0.),126,2,False,.483)
def base_tie():
    P=((-655.,9.2,4.19),(-646.31,12.2,5.79),(-628.7,14.73,5.93),(-555.9,15.18,6.09),
       (-363.,15.16,6.07),(0.,15.12,6.04),(360.,15.1,6.06),(555.,15.11,6.1),
       (629.2,14.63,5.82),(645.7,12.2,5.71),(655.,9.2,4.17))
    return disc(P,(0.,-311.2,6.63),154,0,False,.446)
def receiver(side):
    P=((17.,15.44),(18.24,15.4),(24.8,15.36),(239.2,15.36),(250.3,15.39),(257.14,15.45),
       (258.8,15.67),(259.08,17.74),(258.29,20.43),(256.1,20.9),(248.07,20.7),
       (42.12,20.67),(24.29,21.15),(19.29,21.47),(17.5,20.42))
    return disc(P,(side*PX,PY,0.),136,2,True)
def sleeve_band(side):
    P=((240.02,20.19),(240.95,20.05),(249.11,20.16),(252.95,20.19),(253.71,21.14),(253.01,22.36),
       (249.24,23.12),(242.01,23.1),(240.32,21.57))
    return disc(P,(side*PX,PY,0.),120,2,True)
def sleeve_top(side):
    P=((252.9,15.79),(253.17,15.49),(257.4,15.47),(260.12,15.51),(261.51,15.64),
       (262.18,16.86),(262.15,20.32),(260.96,21.09),(257.38,21.1),(253.63,20.87))
    return disc(P,(side*PX,PY,0.),128,2,True)
def knob(side):
    P=((side*19.09,6.45),(side*22.28,7.11),(side*26.96,7.23),(side*30.51,8.81),
       (side*35.1,10.83),(side*42.2,11.61),(side*45.31,11.14),(side*47.91,8.81))
    return disc(P,(side*PX,PY,246.52),102,0,False,.682)
def mark(side):
    x=side*PX;y=PY + 14.6;V=[]
    for j,z in enumerate((267.2,287.2,307.2)):
        for xw in (0.,):
            V.append(oval((x+side*xw,y-.28,z),(1.31,.93,.58),.76,axis=1,n=70)[:2])
    return placed(*concat(V))
def inner(side):
    P=((113.51,12.47),(115.94,13.88),(118.65,14.46),(130.6,14.60),(163.6,14.72),
       (220.6,14.72),(277.3,14.72),(330.03,14.64),(353.95,14.60),(366.53,14.73),
       (371.94,14.61),(376.80,13.89))
    return disc(P,(side*PX,PY,0.),128,2,False)
def sweep_arm(side):
    P=((-1.23,292.9,364.02,13.55,15.47),(-.82,288.75,380.09,13.47,15.28),
       (-.19,280.2,391.93,13.25,14.36),(0.,268.30,397.4,13.13,13.86),
       (0.,245.13,400.13,12.99,13.45),(0.,222.6,400.19,12.96,13.07),
       (0.,199.05,400.59,12.78,12.91),(0.,182.2,401.51,12.62,12.81))
    return tube([(side*(PX+x),y,z,a,b) for x,y,z,a,b in P],main=(1.,0.,0.),path_n=97,n=57)
def main_crown():
    # Rounded rectangular contour, with a relaxed visual bow in the long front
    # and interior bars rather than a hardware-grade flat rectangle.
    P=((-650.,185.),(-647.,203.2),(-638.6,223.3),(-624.1,237.0),(-601.1,247.11),(-571.4,251.1),
        (-318.61,251.7),(0.,251.89),(318.61,251.7),(571.4,251.1),(601.1,247.11),(624.1,237.0),
        (638.6,223.3),(647.,203.2),(650.,185.),(650.,-120.),
        (647.8,-143.7),(639.04,-166.1),(620.31,-185.5),(592.91,-195.3),(554.96,-198.8),
        (289.2,-199.7),(0.,-200.1),(-289.2,-199.7),(-554.96,-198.8),(-592.91,-195.3),
        (-620.31,-185.5),(-639.04,-166.1),(-647.8,-143.7),(-650.,-120.))
    A=np.asarray(P);L=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(np.vstack((A,A[0])),axis=0),axis=1))]
    A=np.vstack((A[-2],A[-1],A,A[0],A[1]));K=np.r_[-L[-1]+L[-3:-1],L,L[-1]+L[1]]
    t=np.linspace(0.,L[-1],275,endpoint=False)
    r=stack(cubic(t,K,A[:,0]),cubic(t,K,A[:,1]))
    z=400.1+.96*np.cos(r[:,0]/495.)+.71*np.sin(r[:,1]/149.)
    out=np.c_[r,z,np.full(len(r),11.71),np.full(len(r),12.43)]
    return tube(out,main=(0.,0.,1.),path_n=None,n=56,loop=True)
def beam(y,z):
    P=((-652.45,8.2,8.21),(-648.73,9.49,9.70),(-641.19,10.80,11.13),
       (-628.8,11.36,11.87),(-523.27,11.54,11.87),(-277.3,11.63,11.87),
       (0.,11.61,11.88),(277.3,11.63,11.87),(523.27,11.54,11.87),
       (628.8,11.36,11.87),(641.19,10.80,11.13),(648.73,9.49,9.70),(652.45,8.2,8.21))
    return disc(P,(0.,y,z),126,0,False,.62)
def wrap(y,z,c):
    # A true closed annulus slipping over the digital crown member, not a line
    # material bark texture masquerading as a separate soft sleeve.
    P=((-86.41,11.19,11.34),(-83.27,11.21,11.35),(84.23,11.19,11.36),(86.76,11.27,11.49),
       (87.41,11.92,12.04),(86.95,12.28,12.65),(83.7,12.54,12.95),(80.01,12.7,13.05),
       (-80.17,12.7,13.04),(-84.15,12.53,12.92),(-86.67,12.32,12.71),(-87.17,11.78,12.01))
    return disc(P,(c,y,z),100,0,True,.623)
def design():
    D=[]
    def A(n,k,g):D.append((n,k,g,None))
    A("Fixed_under_platform_transverse_web","oak",base_tie())
    for i,k in ((-1,"L"),(1,"R")):
        A(f"Fixed_{k}_full_continuous_under_platform_tongue","oak",plate(i))
        A(f"Fixed_{k}_front_floor_felt","dark",felt(i,1))
        A(f"Fixed_{k}_rear_floor_felt","dark",felt(i,-1))
        A(f"Fixed_{k}_base_blade_moulded_heel","oak",mount(i))
        A(f"Fixed_{k}_true_bore_outer_receiver","paint",receiver(i))
        A(f"Fixed_{k}_rotary_clamp_band","bronze",sleeve_band(i))
        A(f"Fixed_{k}_true_open_neck_liner","dark",sleeve_top(i))
        A(f"Fixed_{k}_soft_height_release_control","clay",knob(i))
        A(f"Rise_{k}_independent_internal_sliding_member","bronze",inner(i))
        A(f"Rise_{k}_emblem_height_witness_stipples","clay",mark(i))
        A(f"Rise_{k}_gooseneck_rounded_transverse_support_arm","paint",sweep_arm(i))
    A("Rise_continuous_curved_duvet_frame_perimeter","paint",main_crown())
    for j,(y,z) in enumerate(((QYA,QZA),(QYB,QZB))):
        A(f"Rise_transverse_actual_bedding_saddle_{j+1}","paint",beam(y,z))
        for s,k in ((-1,"L"),(1,"R")):A(f"Rise_nap_sleeve_{j+1}_{k}","linen",wrap(y,z,s*305.))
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
    u=a.uv_layers.new(name="Hearth Bough / original coating and grain UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Zero translation for both linked sliding rails; two grounded anchors."
    mats={k:woven(*p) for k,p in MATS.items()}
    axis=bpy.data.objects.new("Crown_height_slide",None);axis.empty_display_type="PLAIN_AXES"
    axis.empty_display_size=.045;axis.location=(0.,0.,0.)
    axis["digital_vertical_travel_mm"]=LIFT
    s.collection.objects.link(axis)
    for name,k,g,i in design():
        o=obj(name,g,[mats[k]],i)
        if name.startswith("Rise_"):o.parent=axis
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=False,export_yup=True,export_cameras=False,export_lights=False)
    print(ASSET,"BUILD COMPLETE",out,flush=True)

def height_points(Q,z):
    return cut(Q[1],float(z),2)
def section(Q,x,axis=0):
    return cut(Q[1],float(x),axis)
def auth(g):
    a,b=g[:2];return a,triangles(a,b)
def quilt_sheet(full=False,lift=0.):
    yKey=np.asarray((-893.,-780.,-664.,-548.,-445.,-358.,-297.,-249.,-212.,-200.1,-171.4,QYA,-84.0,
                     -27.4,32.3,71.,QYB,158.6,206.9,230.27,251.6,266.9,283.35,314.5,342.4))
    zKey=np.asarray((250.9,251.6,253.1,272.,321.3,352.1,375.0,395.2,409.55,413.48,408.9,413.40,408.85,
                     402.8,404.5,410.4,412.57,406.9,405.3,409.5,413.62,407.1,387.33,343.35,309.99))
    Y=np.unique(np.r_[np.linspace(yKey[0],yKey[-1],153),yKey])
    if full:X=np.linspace(-746.,750.,113)
    else:X=np.linspace(-116.2,744.9,89)
    u,v=np.meshgrid(X,Y);S0=cubic(Y,yKey,zKey)
    YP=v+1.89*np.sin(u*.0089)*np.cos(v*.0049)
    XP=u+.363*np.sin(v*.0321)+1.35*np.sin(v*.0072+u*.0036)
    key_crest=(np.exp(-((v-QYA)/30.)**2)+np.exp(-((v-QYB)/30.)**2)+np.exp(-((v+200.)/22.)**2)+np.exp(-((v-251.6)/24.)**2))
    rough=(1.62*np.sin(u*.035+v*.014)+.81*np.sin(u*.058-v*.011)+.381*np.cos(u*.11+v*.090))*(1.-.88*np.minimum(1.,key_crest))
    fade=S((v+685.)/457.)
    Z=S0[:,None]+rough+lift*fade
    b=stack(XP,YP,Z).reshape(-1,3);a=stack(XP*.9999,YP,Z+(12.93+2.08*np.sin(u*.0183+v*.0145)**2)).reshape(-1,3)
    F=[];F1=[];w=len(X);h=len(Y);l=w*h
    for j in range(h-1):
        for i in range(w-1):
            k=j*w+i;K=(k,k+1,k+w+1,k+w);F.append(K[::-1]);F1.append(tuple(l+g for g in K))
    rim=list(range(w))+[j*w+w-1 for j in range(1,h)]+list(range(l-2,l-w-1,-1))+[j*w for j in range(h-2,0,-1)]
    for j,k in enumerate(rim):
        nx=rim[(j+1)%len(rim)]
        F.append((k,nx,nx+l,k+l))
    return placed(np.concatenate((b,a)),F+F1)
def mattress(z0=17.31,z1=249.14):
    P=((z0,719.,701.),(z0+.24,730.3,714.7),(z0+2.19,738.19,726.8),(z0+9.43,742.8,737.81),
       (z0+39.,744.1,739.77),(z1-38.,743.9,739.9),(z1-11.,742.8,738.37),(z1-3.,735.9,731.88),
       (z1-.21,728.22,724.21),(z1,712.1,713.67))
    return disc(P,(0.,-518.4,0.),169,2,False,.207)
def fit(Q):
    radial_checks=[];neck=[];overlap=[];collar_xy=[]
    for sign,k in ((-1,"L"),(1,"R")):
        center=np.asarray((sign*PX,PY))
        a=Q[f"Fixed_{k}_true_bore_outer_receiver"];n=Q[f"Fixed_{k}_true_open_neck_liner"]
        b=Q[f"Rise_{k}_independent_internal_sliding_member"]
        for t in np.linspace(0.,LIFT,19):
            lo=max(a[0][:,2].min(),b[0][:,2].min()+t);hi=min(a[0][:,2].max(),b[0][:,2].max()+t)
            overlap.append(float(hi-lo))
            heights=np.linspace(max(138.81,131.63+t),254.71,23)
            for z in heights:
                radial_checks.extend(gaps(height_points(a,z),height_points(b,z-t),center,53,.528,.768,
                  "true outside guide and independent slide inner", (k,float(t),float(z)),True))
            for z in np.linspace(254.17,260.65,9):
                neck.extend(gaps(height_points(n,z),height_points(b,z-t),center,29,.603,.966,
                  "genuine top receiver ring","side "+k,True))
        collar_xy.append(float(np.linalg.norm(a[0][:,:2].mean(axis=0)-center)))
    assert min(overlap)>69.5 and collar_xy[0]<.33 and collar_xy[1]<.33,(min(overlap),collar_xy)
    return radial_checks,neck,overlap
def solid_z(A,u,label):
    # Cap triangulation alters the number and positions of 2D section segments,
    # not the two material-boundary crossings of a single closed solid.
    z=line(A,float(u))
    z=z[np.r_[True,np.diff(z)>.003]] if len(z) else z
    assert len(z)==2 and z[1]>z[0],(label,float(u),z)
    return z

def structure(Q):
    bridge=Q["Fixed_under_platform_transverse_web"];p=Q["Rise_continuous_curved_duvet_frame_perimeter"]
    raised=[];measure=[]
    Y=np.linspace(-317.613,-305.211,17)
    X=np.linspace(-45.371,1.083,25)
    # Independently prove this is one uninterrupted transverse closed member,
    # even between those full-size terminal contacts.
    along=[]
    for x in np.linspace(-642.431,641.517,61):
        G=section(bridge,x,0)
        for y in (-317.291,-311.179,-305.375):
            a=solid_z(G,y,("transverse membrane",float(x)))
            d=float(a[1]-a[0]);assert 9.1<d<13.65,(x,y,a)
            along.append(d)
    for k,s in (("L",-1),("R",1)):
        tongue=Q[f"Fixed_{k}_full_continuous_under_platform_tongue"]
        mount=Q[f"Fixed_{k}_base_blade_moulded_heel"];C=Q[f"Fixed_{k}_true_bore_outer_receiver"]
        a=Q[f"Rise_{k}_gooseneck_rounded_transverse_support_arm"];b=Q[f"Rise_{k}_independent_internal_sliding_member"]
        assert float(tongue[0][:,1].min())<-545. and float(tongue[0][:,1].max())>319.
        assert mount[0][:,2].min()<tongue[0][:,2].max() and mount[0][:,2].max()>C[0][:,2].min()
        assert b[0][:,2].max()>a[0][:,2].min() and float(p[0][:,1].max())>float(a[0][:,1].min())
        for location in ("front","rear"):
            z=Q[f"Fixed_{k}_{location}_floor_felt"][0][:,2]
            assert 0.<=z.min()<.001 and 2.1<z.max()<2.3
        xx=s*(PX+X)
        fixed_y=[section(tongue,y,1) for y in Y]
        web_x=[section(bridge,x,0) for x in xx]
        actual=[];centers=[]
        for ix,x in enumerate(xx):
            G=web_x[ix]
            for iy,y in enumerate(Y):
                q=solid_z(fixed_y[iy],x,(k,"continuous tongue",float(y)))
                v=solid_z(G,y,(k,"continuous crossbar",float(x)))
                d=float(min(q[1],v[1])-max(q[0],v[0]))
                assert 7.65<d<12.41 and 13.41<q[1]-q[0]<14.1,(k,float(x),float(y),q,v,d)
                actual.append(d)
                if 0.<X[ix]<1.14:centers.append(d)
        # Negative controls exclude ghost intersections just outside this crossbar.
        g0=section(bridge,s*(PX-22.517),0)
        assert not len(line(g0,-327.711)) and not len(line(g0,-294.273)),k
        assert not len(section(bridge,s*(PX+3.117),0)),k
        assert len(actual)==425 and len(centers)==17,(k,len(actual),len(centers))
        raised.append(min(actual))
        measure.append(dict(side=k,measured_crosses=len(actual),axial_width_mm=float(np.ptp(xx)),
          crossbar_depth_mm=float(np.ptp(Y)),actual_overlap_range_mm=[min(actual),max(actual)],
          outermost_x_section_overlap_range_mm=[min(centers),max(centers)]))
    return raised,dict(each_side=measure,continuous_between_legs_sections=len(along),
      crossbar_interior_vertical_solid_mm=[min(along),max(along)])
def contact(Q):
    bed=auth(mattress());cover=auth(quilt_sheet())
    C=[];F=[];left=[];T=[];S=[]
    for x in np.linspace(244.53,366.24,39):
        M=section(bed,x,0);D=section(cover,x,0)
        assert len(M)>9 and len(D)>100
        for j,(y,z) in enumerate(((QYA,QZA),(QYB,QZB))):
            tube=Q[f"Rise_transverse_actual_bedding_saddle_{j+1}"]
            near=Q[f"Rise_nap_sleeve_{j+1}_R"]
            R=section(tube,x);N=section(near,x)
            for yy in y+np.linspace(-4.98,4.68,13):
                V=line(D,yy);p=line(R,yy);q=line(N,yy)
                assert len(V)==2 and len(p)==2 and len(q)==4,(x,j,yy,V,p,q)
                contact=float(V[0]-q[-1])
                assert -1.78<contact<3.53,(x,j,yy,contact)
                C.append(contact)
            for yy in (-171.7,-123.95,-68.1,8.35,54.65,101.91,172.59,196.61):
                z0=line(M,yy);d=line(D,yy)
                assert len(z0)==len(d)==2
                offset=d[0]-z0[-1]
                assert offset>148.7,(x,yy,offset)
                F.append(float(offset))
    # Evidence that the support is wider than the tested cloth sample and is
    # physically at the bed's foot on this scene; no fit guarantee.
    for x in np.linspace(-535.93,535.81,47):
        z=section(bed,x);a=section(Q["Rise_transverse_actual_bedding_saddle_1"],x)
        yline=line(a,QYA+.316)
        t1=line(z,QYA+.316)
        assert len(yline)==2 and len(t1)==2 and yline[0]-t1[-1]>137.3
        T.append(float(yline[0]-t1[-1]))
    return C,F,T

def runtime_slide(root,parts):
    if not hasattr(root.matrix_world,"to_3x3"):return None
    assert float(np.max(np.abs(np.asarray(root.matrix_world.to_3x3())-np.eye(3))))<.00019
    S=[]
    for o in parts:
        if not o.name.startswith("Rise_"):continue
        vs=list(o.data.vertices)[::max(1,len(o.data.vertices)//32)]
        S.append((o,vs,np.asarray([tuple(o.matrix_world@p.co) for p in vs])*1000.))
    q=[]
    try:
        for h in (21.5,LIFT):
            root.location.z=h*M;bpy.context.view_layer.update()
            for o,vs,before in S:
                v=np.asarray([tuple(o.matrix_world@p.co) for p in vs])*1000.
                q.extend(np.linalg.norm(v-before-(0.,0.,h),axis=1).tolist())
        assert len(q)>810 and max(q)<.075,(len(q),max(q))
    finally:
        root.location.z=0.;bpy.context.view_layer.update()
    return dict(moving_world_coordinate_samples=len(q),world_axis_maximum_error_mm=max(q))

def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,g,t in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==30,(len(mesh),len(D))
    root=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Crown_height_slide")
    assert np.linalg.norm(tuple(root.matrix_world.translation))<.00001
    Q={};A={}
    for o in mesh:
        n=o.name.split(".")[0];k=D[n];v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices],dtype=np.float64)*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        q=topology(v,f);r=normals(v,f);vol0=vol(v,f)
        assert q==r==0 and vol0>.08 and np.isfinite(v).all(),(n,q,r,vol0)
        assert o.data.uv_layers and len(o.data.materials)==1
        if n.startswith("Rise_"):assert o.parent==root,(n,o.parent)
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(p.vertices) for p in o.data.loop_triangles];P=v[np.asarray(t)]
        else:P=triangles(v,f)
        Q[n]=(v,P);A[n]=dict(vertices=len(v),faces=len(f),non_two_incident_edges=q,reversed_local_edges=r,
                               volume_mm3=vol0,dimensions_mm=np.ptp(v,axis=0).tolist(),material=k)
    assert set(Q)==set(D) and sum(n.startswith("Rise_") for n in Q)==13
    rod,neck,overlap=fit(Q);cross,overlap_check=structure(Q);C,F,T=contact(Q)
    V=np.concatenate([v for v,t in Q.values()])
    result=dict(asset=ASSET,format=mode,objects=A,bed_cover_lift_frame_proof=dict(world_size_mm=np.ptp(V,axis=0).tolist(),
       two_continuous_anchored_bases_section_intersections_mm=cross,height_lift_travel_mm=LIFT,
        actual_anchor_contact_area_witness=overlap_check,
       actual_slide_radial_probe_count=len(rod),two_true_upper_passes_radial_probe_count=len(neck),
       actual_radial_inner_clearance_mm=[min(rod),max(rod)],minimum_real_tube_overlap_at_tall_setting_mm=min(overlap),
       actual_photo_cloth_support_section_count=len(C),cloth_to_soft_saddle_section_mm=[min(C),max(C)],
       virtual_unoccupied_bedding_clearance_probes=len(F),pose_section_clearance_above_digital_mattress_mm=[min(F),max(F)],
       transverse_rail_lower_surface_probe_count=len(T),transverse_rail_clearance_above_digital_mattress_mm=min(T),
       native_mobile_parent_witness=runtime_slide(root,mesh),
       scope="Digital geometry with contextual props only, not an installation, safety or manufacturing design."),blender=bpy.app.version_string)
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
    anchor=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Crown_height_slide")
    stage_level=-.00015
    if view=="raised":anchor.location.z=LIFT*M
    if view in ("use","drape"):
        b=woven("Stage only / muted bronze-green dense mattress",(.148,.180,.142),.893,.28,"linen")
        w=woven("Stage only / low contrast staved headfoot platform",(.102,.078,.056),.736,.0,"wood")
        q=woven("Stage only / warm ochre wool blanket",(.341,.217,.133),.844,.31,"linen")
        q2=woven("Stage only / cool warm moss accent throw",(.125,.152,.109),.869,.28,"shirt")
        props.append(obj("Stage only / mattress under the raised cloth",mattress(),[b]))
        props.append(obj("Stage only / simple bed platform section",oval((0.,-518.4,-68.8),(762.71,748.07,68.6),.22,n=138),[w]))
        props.append(obj("Stage only / draped blanket shaped at the rails",quilt_sheet(view=="drape"),[q]))
        props.append(obj("Stage only / upholstered bed support below frame",oval((-.3,164.5,-112.25),(720.,39.9,27.1),.24,n=130),[q2]))
        stage_level=-.1434
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=15.,location=(0.,0.,stage_level))
    stage_m=bpy.data.materials.new("Stage only / muted chestnut aubergine texture")
    stage_m.diffuse_color=(.034,.024,.025,1.);stage_m.use_nodes=True
    n=stage_m.node_tree.nodes;l=stage_m.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.033,.022,.024,1.);p.inputs["Roughness"].default_value=.854
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=701.;b.inputs["Strength"].default_value=.165;b.inputs["Distance"].default_value=.000118
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage_m)
    lamps=(
        ("Window reveals low flat plinth and tube taper",(-.94,-1.71,1.93),258.,.72,1.04,(1.,.925,.846)),
        ("Warm side pick-up under shallow quilt",(.87,.97,1.24),146.,.48,1.17,(1.,.861,.744)),
        ("Lightly cooler plain fill",(.81,-.99,.754),38.,.63,.46,(.899,.943,1.)),
        ("Quiet textile bounce showing near edge",(-.81,.469,.518),35.,.41,.32,(1.,.877,.794)),
    )
    target=(0.,-.053,.198)
    for name,(x,y,z),e,w,h,col in lamps:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,y,z);aim(o,target)
    w=bpy.data.worlds.new("Stage only / restrained walnut morning backdrop");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.447,.367,.370,1.);p.inputs["Strength"].default_value=.09
    d=bpy.data.cameras.new("Hearth Bough / blanket support and separated telescopes");d.type="ORTHO";d.clip_start=.002;d.clip_end=18.
    o=bpy.data.objects.new("Hearth Bough / blanket support and separated telescopes",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(1.58,-1.642,1.07);aim(o,(0.,-.08,.172));framed(o,parts,aspect)
    elif view=="use":
        o.location=(-1.37,1.88,.923);aim(o,(0.,-.11,.179));d.ortho_scale=2.45
    elif view=="drape":
        o.location=(-.939,1.63,.681);aim(o,(0.,-.11,.191));d.ortho_scale=2.37
    elif view=="raised":
        o.location=(1.43,1.37,.762);aim(o,(0.,-.1,.206));framed(o,parts,aspect)
    elif view=="anchor":
        o.location=(-.954,-.809,.407);aim(o,(-.63,-.158,.117));d.ortho_scale=.773
    else:
        o.location=(1.226,.718,.466);aim(o,(.655,.287,.255));d.ortho_scale=.345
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
    p.add_argument("view",choices=("hero","detail","use","raised","anchor","drape"),nargs="?")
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
