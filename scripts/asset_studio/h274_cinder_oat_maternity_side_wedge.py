"""H274 Cinder Oat: original maternity side-support wedge visualization.
Functional product references, not copies:
https://www.boppy.com/collections/pregnancy-pillows/products/boppy-pregnancy-jersey-wedge
https://www.hiccapop.com/products/pregnancy-pillow-for-maternity
Low tapered foam, shallow central curved saddle, separate cut and sewn
cover, recessed functional closure details. No body, sleep-position,
pregnancy, medical, engineering, or safe fitting recommendations.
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

ASSET="H274";STEM="h274_cinder_oat_maternity_side_wedge";M=.001;TAU=math.tau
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
MATS={
 "core":("Cinder Oat / warmer formed oat foam",(.493,.355,.208),.809,.13,"rubber"),
 "cloth":("Cinder Oat / baked flax jersey cover",(.355,.238,.144),.849,.30,"linen"),
 "lower":("Cinder Oat / warm bark-brown canvas underside",(.183,.134,.093),.854,.22,"shirt"),
 "piping":("Cinder Oat / subtle tobacco piping and edge thread",(.230,.149,.101),.794,.27,"shirt"),
 "tape":("Cinder Oat / powdered deep mulberry zipper tape",(.173,.090,.072),.876,.21,"linen"),
 "tooth":("Cinder Oat / plum ceramic-dyed miniature teeth",(.223,.101,.076),.631,.06,"stone"),
 "bronze":("Cinder Oat / small warm matte metal closure pull",(.285,.183,.103),.462,.0,"bronze"),
}
def groom(V,F,tex=None):
    v,f=data(V,F)
    if tex is None:tex=stack((v[:,0]+.29*v[:,2])/76.,v[:,1]/109.)
    return v,f,tex
def slit(y):
    return S((np.asarray(y)-Z0)/11.)*S((Z1-np.asarray(y))/11.)
def profile(y,A,o=0.):
    W=np.asarray(W0);H=np.asarray(ZUP)
    u=np.clip((y-F)/(B-F),0.,1.)
    w=cubic(y,W[:,0],W[:,1]);h=cubic(y,H[:,0],H[:,1])
    z0=2.30+.139*np.cos(y*.0168)+.112*np.sin(y*.0293)
    shift=-3.33+7.38*np.sin(np.pi*u*.918)-2.64*np.sin(np.pi*u*2.01)
    ca=np.cos(A);sa=np.sin(A);xa=w*np.sign(ca)*abs(ca)**.363
    xx=shift+xa;zz=z0+.50*(h-z0)*(1.+np.sign(sa)*abs(sa)**.506)
    dip=(9.7+1.16*np.cos(y*.027))*(S((y+14.7)/119.)*S((171.2-y)/28.))
    dip*=np.exp(-((xa-6.0*np.sin(u*.976))/47.0)**2)*np.maximum(sa,0.)**2.44
    ripple=(.20*np.sin(y*.063+ca*2.42)+.126*np.sin(y*.131-ca*5.43))*abs(sa)**.57
    xp=xx+(o+.48*o*np.sin(u*np.pi))*ca
    zp=zz-dip+ripple+o*sa
    return stack(xp,y+0.*xx,zp)
def rows_y(extra=0.):
    P=np.asarray(W0)[:,0];return np.unique(np.r_[P,np.linspace(F+1.46,B-1.6,155),np.linspace(-111,136,75)])
def foam():
    Y=rows_y()
    U=np.arange(56)/56.
    A=np.concatenate([.5*np.pi*(k+(1.-(1.-U)**1.66 if k%2==0 else U**1.66)) for k in range(4)])
    N=len(A);V=[];r=[]
    for y in Y:
        V.extend(profile(float(y),A))
    for i in range(len(Y)-1):r+=rows(i*N,(i+1)*N,N)
    r.extend((tuple(range(N)),tuple(range(len(V)-1,len(V)-1-N,-1))))
    return groom(V,r)
def ang(y,U,upper):
    eps=.006;S0=.049*slit(y)+.002
    if upper:
        a=AZ+.5*S0;b=math.pi-AZ-eps
    else:
        a=math.pi-AZ+eps;b=TAU+AZ-.5*S0
    t=1.5*np.pi if not upper else .5*np.pi
    lo=a+(t-a)*(1.-np.maximum(0.,1.-2.*U)**1.66)
    hi=t+(b-t)*np.maximum(0.,2.*U-1.)**1.66
    return np.where(U<.5,lo,hi)
def case_skin(upper):
    Y=rows_y();U=np.arange(117)/116.;N=len(U);n=len(Y)
    loft=[]
    # The cotton case is a true thin solid with a separate inner fabric
    # surface. Outer stitches do not replace its real sectional wall.
    for layer in (.59,2.34):
        V=np.vstack([profile(float(y),ang(y,U,upper),layer+(.154*np.sin(y*.146+5.3*U) if layer>1. else 0.)) for y in Y])
        W=.23*S((abs(V[:,0])-43.)/85.)*np.cos(V[:,1]*.0389)
        if layer>1.:V[:,2]+=W
        V[:,1]+=.79*np.sin(TAU*V[:,1]/(B-F))*(.1 if layer<1. else 1.)
        loft.append(V)
    m=N*n;V=np.vstack(loft);f=[]
    for y in range(n-1):
        for i in range(N-1):
            a=y*N+i;t=(a,a+1,a+N+1,a+N)
            f.extend((t[::-1],tuple(j+m for j in t)))
    bro=list(range(N))+[q*N+N-1 for q in range(1,n)]+list(range(m-2,m-N-1,-1))+[q*N for q in range(n-2,0,-1)]
    for i,a in enumerate(bro):
        b=bro[(i+1)%len(bro)];f.append((a,b,b+m,a+m))
    tex=stack(np.tile(U,len(Y)*2),np.tile(np.repeat((Y-F)/82.,N),2))
    return groom(V,f,tex)
def cap(side):
    # Independent oval woven cap fully covers the curved ends of the fabric
    # envelope; material remains a thin closed separate mesh.
    y=F if side<0 else B;N=120
    a=TAU*np.arange(N)/N;R=profile(y,a,1.91);C=R.mean(axis=0)
    V=[];f=[]
    for q,dy in ((.266,-.21),(.634,.045),(.976,.33),(1.0,.69),(.950,1.19),(.782,1.53),(.31,1.74)):
        t=C+(R-C)*q;t[:,1]=y+side*dy;V.extend(t)
    for j in range(len(V)//N-1):f+=rows(j*N,(j+1)*N,N)
    f.extend((tuple(range(N)),tuple(range(len(V)-1,len(V)-N-1,-1))))
    return groom(V,f)
def bound_seam(l=-1):
    A=math.pi-AZ if l<0 else AZ
    if l<0:Y=np.linspace(F+.17,B-.21,163)
    else:Y=np.linspace(F+.17,Z0+3.81,90)
    P=profile(Y,A,2.11)
    return tube(np.c_[P,.64+.15*slit(Y),.79+.11*slit(Y)],path_n=None,main=(1.,0.,0.),n=24)
def short_bound():
    Y=np.linspace(Z1-3.7,B-.16,40);P=profile(Y,AZ,2.07)
    return tube(np.c_[P,.66+.15*slit(Y),.81+.12*slit(Y)],path_n=None,main=(1.,0.,0.),n=24)
def zipper_tape(s):
    Y=np.linspace(Z0+.95,Z1-.85,142);P=profile(Y,AZ,2.10)
    P[:,0]+=.33;P[:,2]+=s*2.67
    return tube(np.c_[P,np.full(len(P),.77),np.full(len(P),2.32)],path_n=None,main=(0.,0.,1.),n=32)
def teeth(s):
    bits=[]
    for x,y in enumerate(np.linspace(Z0+6.1,Z1-5.9,51)):
        y+=s*.94;Q=profile(y,AZ,2.16);Q[0]+=.72;Q[2]+=s*.77
        bits.append(oval(tuple(Q),(.832,1.04,1.34),.59,2,24)[:2])
    return groom(*concat(bits))
def slider():
    y=103.83;Q=profile(y,AZ,2.17);z=float(Q[2]);x=float(Q[0])
    P=((-5.95,1.52,2.7),(-5.31,1.58,2.66),(4.39,1.56,2.66),(5.73,1.56,2.75),
       (6.41,2.17,3.89),(5.96,2.98,4.43),(3.85,3.30,4.54),(-3.52,3.27,4.47),(-5.81,2.73,3.99))
    return disc(P,(x+.68,y,z),96,1,True,.51)
def pull():
    y=111.9;q=profile(y,AZ,2.33);P=((-.56,3.31,1.89),(-.25,2.94,1.62),(.46,2.88,1.57),
       (1.09,3.24,1.78),(1.68,5.1,2.89),(1.17,6.13,3.58),(.12,6.33,3.63),(-.62,5.95,3.43),(-.86,4.98,2.95))
    return disc(P,(float(q[0])+4.1,y,float(q[2])-.82),94,0,True,.67)
def twill_tab():
    a=np.arange(81)*TAU/81
    P=stack(-29.64+6.82*np.cos(a),B+1.39+4.43*np.sin(a),82.3+.7*np.cos(a)**2)
    return tube(np.c_[P,np.full(len(P),.97),np.full(len(P),.91)],path_n=None,main=(0.,0.,1.),n=24,loop=True)
def design():
    return [
      ("Foam_real_asymmetric_taper_with_shallow_relief","core",foam(),None),
      ("Cover_upper_soft_jersey_closed_inner_and_outer_skin","cloth",case_skin(True),None),
      ("Cover_lower_twill_closed_inner_and_outer_skin","lower",case_skin(False),None),
      ("Cover_front_rounded_toe_binding_cloth_end","cloth",cap(-1),None),
      ("Cover_rear_rounded_cloth_end","cloth",cap(1),None),
      ("Cover_left_continuous_real_piped_seam","piping",bound_seam(-1),None),
      ("Cover_near_side_start_edge_bound","piping",bound_seam(1),None),
      ("Cover_near_side_return_edge_bound","piping",short_bound(),None),
      ("Zipper_upper_true_buried_textile_tape","tape",zipper_tape(1),None),
      ("Zipper_lower_true_buried_textile_tape","tape",zipper_tape(-1),None),
      ("Zipper_upper_real_interdigitating_teeth","tooth",teeth(1),None),
      ("Zipper_lower_real_interdigitating_teeth","tooth",teeth(-1),None),
      ("Zipper_actual_open_through_groove_slider","bronze",slider(),None),
      ("Zipper_bronze_true_open_finger_pull","bronze",pull(),None),
      ("Cover_non_branded_cloth_grip_rear_loop","piping",twill_tab(),None)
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
    u=a.uv_layers.new(name="Cinder Oat / original directional knit and zipper UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Complete cotton case over separate shaped foam, with independent opening details."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,i in design():
        o=obj(name,g,[mats[k]],i)
        if name.startswith("Foam_"):o["separate_visible_core_in_layers_view"]=True
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print(ASSET,"BUILD COMPLETE",out,flush=True)
def sec(Q,y,axis=1):
    return cut(Q[1],float(y),axis)
def lower_span(Q):
    foam=Q["Foam_real_asymmetric_taper_with_shallow_relief"]
    upper=Q["Cover_upper_soft_jersey_closed_inner_and_outer_skin"]
    lower=Q["Cover_lower_twill_closed_inner_and_outer_skin"]
    loft=[];ground=[];rise=[];seats=[];Wall=[]
    for y in np.linspace(-133.9,145.6,61):
        A=sec(foam,y);B0=sec(upper,y);C=sec(lower,y)
        zF=line(A,.43);rise.append(float(zF[-1]))
        for x in np.linspace(-43.8,46.6,23):
            q=line(A,x);p=line(B0,x);b=line(C,x)
            assert len(q)==len(p)==len(b)==2,(y,x,q,p,b)
            assert p[0]-q[-1]>.112 and p[0]-q[-1]<.98,(y,x,q,p,b)
            assert p[-1]-p[0]>1.19 and b[1]-b[0]>1.16,(y,x,q,p,b)
            assert .155<q[0]-b[-1]<.84,(y,x,q,p,b)
            loft.append(float(p[0]-q[-1]));ground.append(float(q[0]-b[-1]))
            Wall.extend((float(p[-1]-p[0]),float(b[-1]-b[0])))
    assert rise[0]>12.9 and rise[0]<17.7 and rise[-1]>97.2 and rise[-1]<110.
    for y in np.linspace(49.63,125.23,39):
        P=sec(upper,y);A=sec(foam,y)
        c=float(line(P,4.3).max())
        cut0=float(line(A,4.3).max())
        z0=float(line(P,-45.7).max());z1=float(line(P,50.4).max())
        x0=float(line(A,-45.7).max());x1=float(line(A,50.4).max())
        assert min(z0-c,z1-c,x0-cut0,x1-cut0)>1.51,(y,c,z0,z1,cut0,x0,x1)
        seats.append((z0-c,z1-c,x0-cut0,x1-cut0))
    return loft,ground,rise,np.asarray(seats),Wall
def zip_proof(Q):
    S0=Q["Zipper_actual_open_through_groove_slider"];S1=Q["Zipper_bronze_true_open_finger_pull"]
    U=Q["Cover_upper_soft_jersey_closed_inner_and_outer_skin"]
    L=Q["Cover_lower_twill_closed_inner_and_outer_skin"]
    pull0=profile(111.9,AZ,2.33)
    Z=[]
    for x in np.linspace(pull0[0]+3.981,pull0[0]+4.94,12):
        C=sec(S1,x,0);c=np.asarray((111.9,pull0[2]-.82))
        for j in range(69):
            t=(j+.316)*TAU/69;d=np.asarray((math.cos(t),math.sin(t)))
            a=radial(C,c,d);b=radial(C,c,d,True)
            assert a and b and a>1.54 and b-a>.79,(x,j,a,b)
            Z.append((a,b-a))
    q=profile(103.83,AZ,2.17);D=[]
    for y in np.linspace(99.4,108.1,19):
        C=sec(S0,y);z=np.asarray((q[0]+.68,q[2]))
        for j in range(43):
            t=(j+.293)*TAU/43;d=np.asarray((math.cos(t),math.sin(t)))
            a=radial(C,z,d);b=radial(C,z,d,True)
            assert a and b and a>1.50 and b-a>.99,(y,j,a,b)
            D.append((a,b-a))
    cut_open=[]
    for y in np.linspace(32.973,116.71,53):
        a=sec(U,y);b=sec(L,y);rif=profile(y,AZ,1.42)
        C=float(rif[2]);x=float(rif[0])
        r0=line(a[:,:,::-1],C);r1=line(b[:,:,::-1],C)
        # A true cut line separates the right upper and lower case skin.
        # The left side remains a piped conventional overlap seam.
        assert not np.any(r0>x-4.0) and not np.any(r1>x-4.0),(y,C,x,r0,r1)
        p=line(a[:,:,::-1],C+3.42);q=line(b[:,:,::-1],C-3.39)
        assert np.any(p>x-4.0) and np.any(q>x-4.0),(y,C,x,p,q)
        cut_open.append((float(p.max()-x),float(q.max()-x)))
    tooth=[]
    for sg,n in ((1,"upper"),(-1,"lower")):
        Object=Q[f"Zipper_{n}_real_interdigitating_teeth"];tape=Q[f"Zipper_{n}_true_buried_textile_tape"]
        for k,y in enumerate(np.linspace(Z0+6.1,Z1-5.9,51)+sg*.94):
            R=sec(Object,y+.072);A=sec(tape,y+.072)
            assert len(R)>25 and len(A)>39,(sg,k,y,len(R),len(A))
            v0=R[:,:,0].min();v1=R[:,:,0].max();tMin=A[:,:,0].min();tMax=A[:,:,0].max()
            assert v0<tMax+.21 and v1>tMax+.22 and v0>tMin-.48,(sg,k,y,v0,v1,tMin,tMax)
            tooth.append(float(v1-v0))
    return Z,D,cut_open,tooth
def runtime_cover(Q):
    front=Q["Cover_front_rounded_toe_binding_cloth_end"];back=Q["Cover_rear_rounded_cloth_end"]
    foam=Q["Foam_real_asymmetric_taper_with_shallow_relief"]
    F0=float(front[0][:,1].min());B0=float(back[0][:,1].max())
    assert F0<float(foam[0][:,1].min())-1.4 and B0>float(foam[0][:,1].max())+1.4
    return dict(original_foam_length_mm=float(np.ptp(foam[0][:,1])),
                actual_case_end_envelope_overhang_mm=[F-F0,B0-B])
def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,g,t in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==15,(len(mesh),len(D))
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
    top,grown,rise,seat,wall=lower_span(Q);Z,D0,L,T=zip_proof(Q);V=np.concatenate([v for v,t in Q.values()])
    result=dict(asset=ASSET,format=mode,objects=A,real_pad_relief_and_sewn_shell_proof=dict(
       world_size_mm=np.ptp(V,axis=0).tolist(),real_upper_and_lower_case_probe_count=len(top)+len(grown),
       actual_foam_rise_between_inset_front_and_rear_sections_mm=[rise[0],rise[-1]],
       actual_cover_wall_thickness_mm=[min(wall),max(wall)],
       verified_contact_relief_section_count=len(seat),actual_side_saddle_relief_mm=[float(seat.min()),float(seat.max())],
       opening_key_away_from_paint=dict(recessed_groove_radial_checks=len(D0),pull_through_radial_checks=len(Z),
           actual_separate_sewn_slit_sections=len(L),physically_gathered_zipper_teeth_sections=len(T)),
       true_end_caps=runtime_cover(Q),scope="Digital original household textile, no pregnancy help or treatment claim."),blender=bpy.app.version_string)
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
    floor=-.00042
    if view=="layers":
        for o in parts:
            if o.name.startswith("Foam_"):o.location.x=.253
            else:
                o.location.x=-.172
                if any(t in o.name for t in ("upper_soft_jersey","rounded_cloth_end","rounded_toe_binding")):
                    o.location.z=.0582
    if view=="use":
        mat0=woven("Stage only / muted plum oatmeal mattress",(.180,.124,.108),.89,.24,"linen")
        mat1=woven("Stage only / dark sage folded linen field",(.127,.178,.146),.888,.28,"linen")
        mat2=woven("Stage only / cocoa warmer corner pillow",(.260,.189,.128),.892,.28,"shirt")
        props.append(obj("Stage only / cropped softly lined mattress corner",oval((-15.,.0,-35.2),(438.3,378.5,34.94),.21,n=129),[mat0]))
        props.append(obj("Stage only / back folded bed cloth",oval((-168.24,209.51,-4.5),(229.89,184.4,4.85),.24,n=126),[mat1]))
        props.append(obj("Stage only / loose accent pillow",oval((-218.77,208.95,19.28),(147.9,99.4,24.1),.32,n=102),[mat2]))
        floor=-.0791
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=10.,location=(0.,0.,floor))
    stage_m=bpy.data.materials.new("Stage only / deep cocoa mauve linen floor")
    stage_m.diffuse_color=(.029,.020,.024,1.);stage_m.use_nodes=True
    n=stage_m.node_tree.nodes;l=stage_m.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.032,.021,.025,1.);p.inputs["Roughness"].default_value=.879
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=792.;b.inputs["Strength"].default_value=.146;b.inputs["Distance"].default_value=.000101
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage_m)
    lamps=(
        ("Low warm raking knit highlight",(.48,-.649,.529),98.,.36,.60,(1.,.930,.851)),
        ("Late sunshine edge on padded top",(-.616,.447,.571),100.,.37,.54,(1.,.853,.735)),
        ("Silent linen room bounce",(.325,.392,.417),29.,.379,.36,(.901,.933,1.)),
        ("Shallow closure lift",(.42,-.277,.102),8.7,.251,.18,(1.,.881,.805)),
    )
    target=(0.,-.005,.051)
    for name,(x,y,z),e,w,h,col in lamps:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,y,z);aim(o,target)
    w=bpy.data.worlds.new("Stage only / low warm clay room background");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.449,.378,.371,1.);p.inputs["Strength"].default_value=.094
    d=bpy.data.cameras.new("Cinder Oat / slope, curving relief and real zipper");d.type="ORTHO";d.clip_start=.001;d.clip_end=12.
    o=bpy.data.objects.new("Cinder Oat / slope, curving relief and real zipper",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(.65,-.578,.497);aim(o,(0.,.0,.039));framed(o,parts,aspect)
    elif view=="use":
        o.location=(.626,-.671,.586);aim(o,(-.005,.005,.035));d.ortho_scale=.792
    elif view=="profile":
        o.location=(.668,-.190,.162);aim(o,(0.,.010,.049));framed(o,parts,aspect)
    elif view=="layers":
        o.location=(.411,-.708,.509);aim(o,(.003,.004,.059));framed(o,parts,aspect)
    elif view=="back":
        o.location=(-.368,.503,.352);aim(o,(0.,.035,.054));framed(o,parts,aspect)
    else:
        o.location=(.403,.123,.120);aim(o,(.098,.094,.027));d.ortho_scale=.190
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
    p.add_argument("view",choices=("hero","detail","use","profile","layers","back"),nargs="?")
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
