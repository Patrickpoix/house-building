"""H256 Loden Signet: a single S/M/L kit of wardrobe rail size dividers.
Functional references only; shape, clasp, glyphs and finish are original:
https://www.nahanco.com/clothing-rack-size-dividers-for-home-or-clothing-store-round-black-white-print-xs-xl-kit-5-sizes-5-pcs-each.html
https://tomplast.pl/storage/files/katalog-tomplast.pdf#page=13
All three rings have the same physical size and construction. The kit is one
product category. The removable stock rail, hangers and clothes are photo-only.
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

ASSET="H256";STEM="h256_loden_signet_wardrobe_size_divider_kit";M=.001;TAU=math.tau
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
    C=np.asarray(P)
    if float(cross2(C,np.roll(C,-1,axis=0)).sum())<0.:C=C[::-1].copy()
    v=np.vstack((stack(C[:,0],a+0.*C[:,0],C[:,1]),stack(C[:,0],b+0.*C[:,0],C[:,1])))
    n=len(C);f=rows(0,n,n);cap=ears(C)
    f.extend(cap);f.extend(tuple(n+i for i in u[::-1]) for u in cap)
    v,f=data(v,f);return v,f
def rect(x0,x1,z0,z1,r=.55):
    return curve_poly(((x0,z0),(x1,z0),(x1,z1),(x0,z1)),r)
def box(xa,xb,ya,yb,za,zb,r=.75):
    return sweep(rect(xa,xb,za,zb,r),ya,yb)
def roundx(P,N=112,loop=False):
    a=np.arange(N)*TAU/N;v=[];f=[]
    for x,r in P:
        y,z=(r,r) if np.isscalar(r) else r
        v.extend(stack(x+0.*a,y*np.cos(a),z*np.sin(a)))
    for j in range(len(P) if loop else len(P)-1):f+=rows(j*N,((j+1)%len(P))*N,N)
    if not loop:
        f.extend((tuple(range(N)),tuple(range(len(v)-1,len(v)-1-N,-1))))
    return data(v,f)
def pipe(P,normal,rad,N0=44,closed=False,cap=True):
    P=np.asarray(P);v=[];f=[]
    T=unit(np.roll(P,-1,axis=0)-np.roll(P,1,axis=0) if closed else np.gradient(P,axis=0))
    a=np.arange(N0)*TAU/N0;T0=np.broadcast_to(np.asarray(normal),(len(P),3))
    B=unit(np.cross(T,T0))
    R=np.broadcast_to(rad,(len(P),))[:,None,None]
    V=P[:,None,:]+R*(np.cos(a)[None,:,None]*B[:,None,:]+np.sin(a)[None,:,None]*T0[:,None,:])
    for i in range(len(P) if closed else len(P)-1):f+=rows(i*N0,((i+1)%len(P))*N0,N0)
    if not closed and cap:f.extend((tuple(range(N0)),tuple(range(V.size//3-1,V.size//3-1-N0,-1))))
    Q,F=data(V.reshape((-1,3)),f)
    uv=stack(np.tile(a/TAU,len(P)),np.repeat(np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]/37.,N0))
    return Q,F,uv

XS={"S":-109.,"M":0.,"L":109.};PIV=np.asarray((0.,0.,-40.0));MAX=math.radians(104.)
UNLATCH=9.42;BAR_R=17.5;BOUND_U=36.90;BOUND_L=20.16
MATS={
 "sage":("Loden Signet / warm soft sage molded ring shell",(.255,.322,.235),.533,.0,"sage"),
 "front":("Loden Signet / deep moss contrast flag",(.074,.139,.097),.599,.0,"front"),
 "oat":("Loden Signet / soft warm ivory raised glyph",(.531,.423,.275),.572,.0,"oat"),
 "copper":("Loden Signet / dark satin bronze pins and latch",(.331,.218,.110),.396,.0,"brass"),
 "dark":("Loden Signet / cocoa elastomer rod cushions",(.097,.075,.061),.719,.0,"edge"),
}
def piece(G,offset=(0.,0.,0.),K=None):
    v,f=G[:2]
    if K is not None:v=v@np.asarray(K).T
    v,f=data(v+np.asarray(offset),f)
    if len(G)>2:return v,f,G[2]
    return v,f,stack(v[:,1]/91.+.5,v[:,2]/96.+.5)
def Zspin(te):
    c,s=math.cos(te),math.sin(te)
    return np.asarray(((1.,0.,0.),(0.,c,-s),(0.,s,c)))
def swung(v,te):
    return (v-PIV)@Zspin(te).T+PIV
def ring_segment(a,b,P):
    a=np.linspace(a,b,207);n=len(P);V=[];F=[]
    for t in a:
        for x,r in P:V.append((x,r*math.cos(t),r*math.sin(t)))
    for i in range(len(a)-1):F+=rows(i*n,(i+1)*n,n)
    F.extend((tuple(range(n)),tuple(range(len(V)-1,len(V)-1-n,-1))))
    v,f=data(V,F);return v,f,stack(v[:,1]/73.+.5,v[:,2]/79.+.5)
def jaw(moving):
    a,b=((np.pi/2.+.012,1.5*np.pi-.198) if moving else (-np.pi/2.+.198,np.pi/2.-.012))
    P=((-3.26,21.13),(-3.02,20.63),(-2.61,20.32),(-2.10,20.18),(0.,BOUND_L),
           (2.1,20.18),(2.61,20.32),(3.02,20.63),(3.26,21.13),(3.26,35.9),
           (3.14,36.39),(2.72,36.77),(2.13,36.88),(0.,BOUND_U),(-2.13,36.88),
           (-2.72,36.77),(-3.14,36.39),(-3.26,35.9))
    return ring_segment(a,b,P)
def cushion(moving):
    a,b=((np.radians(106.),np.radians(132.)) if moving else (np.radians(48.),np.radians(74.)))
    P=((-2.19,20.9),(-2.31,19.21),(-1.99,18.03),(-1.51,17.72),(0.,17.605),
       (1.51,17.72),(1.99,18.03),(2.31,19.21),(2.19,20.9),(.7,21.17),(-.7,21.17))
    return ring_segment(a,b,P)
def latch_parts():
    def ann(l,r,ID,OD):
        return roundx(((l,ID+.16),(l,OD-.28),(l+.31,OD-.029),(l+.68,OD),(r-.60,OD),(r-.31,OD-.035),
          (r,OD-.29),(r,ID+.21),(r-.31,ID+.042),(r-.63,ID),(l+.64,ID),(l+.22,ID+.048)),100,True)
    def yaxis(g):
        return piece(g,(0.,0.,41.51),np.asarray(((0.,1.,0.),(1.,0.,0.),(0.,0.,1.))))
    F=yaxis(ann(.57,12.42,1.783,3.16))
    M=yaxis(ann(-9.61,-.716,1.774,3.02))
    D=yaxis(roundx(((-8.71,1.06),(-8.45,1.42),(-8.06,1.57),(12.71,1.57),(13.08,1.78),
      (13.20,2.76),(13.48,3.35),(13.88,3.70),(14.51,3.83),(15.31,3.75),(15.64,3.27),(15.92,2.31),(16.04,1.13)),116))
    return F,M,D
def pin_unit():
    p=roundx(((-6.04,.88),(-5.88,1.94),(-5.67,2.49),(-5.36,2.58),(-5.24,2.46),
      (-5.17,1.71),(-5.05,1.549),(5.05,1.549),(5.17,1.69),(5.24,2.46),
      (5.36,2.58),(5.67,2.49),(5.88,1.94),(6.04,.88)),116)
    return piece(p,PIV)
def eye(x0,x1,r0,r1):
    p=roundx(((x0,r0+.15),(x0,r1-.36),(x0+.17,r1-.16),(x0+.39,r1),
       (x1-.39,r1),(x1-.17,r1-.16),(x1,r1-.36),(x1,r0+.15),
       (x1-.19,r0+.018),(x1-.37,r0),(x0+.37,r0),(x0+.19,r0+.018)),108,True)
    return piece(p,PIV)
def label(g):
    glyph={
      "S":[(5.2,5.31),(3.3,6.76),(.9,7.13),(-2.42,6.94),(-5.14,5.34),(-6.01,3.29),
            (-5.72,1.45),(-4.38,.13),(-1.8,-.94),(1.87,-1.90),(3.52,-2.82),(3.61,-4.06),
            (2.48,-4.96),(-.42,-5.22),(-3.29,-4.89),(-4.94,-3.87),(-6.03,-5.54),
            (-3.55,-6.91),(-.44,-7.24),(2.94,-6.92),(4.91,-5.85),(5.91,-3.89),(5.51,-1.81),
            (3.92,-.15),(1.28,.76),(-2.16,1.72),(-3.66,2.65),(-3.93,3.88),(-2.91,4.77),
            (-.14,5.14),(2.33,4.96),(4.19,3.86)],
      "M":[(-6.72,-7.),(-6.72,7.),(-4.83,7.),(0.,.89),(4.83,7.),(6.72,7.),(6.72,-7.),
            (4.60,-7.),(4.60,3.01),(0.,-3.44),(-4.60,3.01),(-4.60,-7.)],
      "L":[(-5.24,-7.),(-5.24,7.),(-3.19,7.),(-3.19,-5.01),(5.19,-5.01),(5.19,-7.)],
    }[g]
    p=np.asarray(glyph)+np.asarray((0.,29.3))
    return piece(sweep(curve_poly(p,.355),-45.17,-44.02))
def design():
    A=jaw(False);B=jaw(True);Q=cushion(False);W=cushion(True);p=pin_unit();e0=eye(-5.08,-2.83,1.771,5.74)
    e1=eye(2.83,5.08,1.771,5.74);e2=eye(-2.35,2.35,1.731,5.62)
    F,M,D=latch_parts()
    rear=piece(concat((box(-5.05,-2.87,3.52,10.76,-42.57,-31.21,.72),
                      box(2.87,5.05,3.52,10.76,-42.57,-31.21,.72))))
    move=piece(box(-2.16,2.16,-10.9,-3.46,-42.59,-30.94,.74))
    FC=piece(box(-2.14,2.14,1.23,8.24,33.72,38.92,.67))
    MC=piece(box(-2.15,2.15,-8.69,-1.73,33.72,38.92,.65))
    T0=piece(box(-6.56,6.56,-40.74,-29.72,15.60,24.99,1.68))
    T1=piece(box(-15.56,15.56,-44.14,-39.5,16.25,41.38,3.48))
    for g,x in XS.items():
        for name,k,s in (
             ("Fixed_rear_half_through_ring","sage",A),("Moving_front_half_through_ring","sage",B),
             ("Fixed_rear_rod_cushion","dark",Q),("Moving_front_rod_cushion","dark",W),
             ("Fixed_left_bored_eye","copper",e0),("Fixed_right_bored_eye","copper",e1),
             ("Moving_center_hinge_bore","copper",e2),("Fixed_hinge_axis","copper",p),
             ("Fixed_two_hinge_bridge_arms","sage",rear),("Moving_central_hinge_bridge","sage",move),
             ("Fixed_upper_latch_socket","copper",F),("Moving_upper_latch_socket","copper",M),("Slider_through_pin_and_thumb_cap","copper",D),
             ("Fixed_upper_latch_socket_base","sage",FC),("Moving_upper_latch_socket_base","sage",MC),
             ("Moving_front_size_flag_support","sage",T0),("Moving_size_flag_plaque","front",T1),
             ("Moving_raised_size_glyph_"+g,"oat",label(g))):
            yield g+"_"+name,k,piece(s,(x,0.,0.)),None
def state(n):
    if "_Moving_" in n:return 1
    if "_Slider_" in n:return 2
    return 0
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
    u=a.uv_layers.new(name="Loden Signet / orientable molded surfaces and embossed glyph UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="One S/M/L wardrobe marker kit in latched presentation. All rings have identical size and mechanic. Rail and clothes are stage only."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        m=[mats[k]]
        o=obj(name,g,m,ids)
        o["service_role"]=state(name)
        if state(name)==1:o["hinge_center_world_m"]=[XS[name[0]]*M,0.,PIV[2]*M]
        if state(name)==2:o["latch_withdrawal_mm"]=UNLATCH
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H256 BUILD COMPLETE",out,flush=True)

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

def audit_set(Q):
    catalog0=[];total=0;fitcount=0;motion_cuts=0;passes=0;label_marks=[]
    ts=tuple(np.linspace(0.,MAX,23));samples=(-4.773,-3.231,-2.141,-.713,.467,1.951,3.191,4.672)
    for g,x in XS.items():
        P=lambda n:Q[g+"_"+n][0]
        T=lambda n:Q[g+"_"+n][1]
        S=[n[len(g)+1:] for n in Q if n.startswith(g+"_")]
        static=[n for n in S if n.startswith("Fixed_")]
        swing=[n for n in S if n.startswith("Moving_")]
        slide="Slider_through_pin_and_thumb_cap"
        J=np.vstack([P(n) for n in S]);bb=np.ptp(J,axis=0)
        assert 31.0<bb[0]<31.2 and 80.9<bb[1]<83.0 and 90.83<bb[2]<91.38,(g,bb)
        H0=T("Fixed_hinge_axis");H1=T("Fixed_left_bored_eye");H2=T("Fixed_right_bored_eye")
        H3=T("Moving_center_hinge_bore");edge=[]
        for V,xs,lab in ((H1,(-4.9043,-4.1637,-3.6117,-3.0471),"two-fixed-ear"),
                         (H2,(3.0917,3.6641,4.0319,4.9043),"two-fixed-ear"),
                         (H3,(-2.02,-1.15,-.45,.49,1.08,1.91),"moving-eye")):
            for j in xs:
                edge+=gaps(cut(V,x+j,0),cut(H0,x+j,0),PIV[1:],43,.161,.283,lab,(g,j))
        fixedear=float(P("Fixed_right_bored_eye")[:,0].min()-P("Moving_center_hinge_bore")[:,0].max())
        assert .46<fixedear<.50,(g,fixedear)
        B=T(slide);F=T("Fixed_upper_latch_socket");C=T("Moving_upper_latch_socket")
        cap0=P(slide);U0=P("Moving_upper_latch_socket");U1=P("Fixed_upper_latch_socket")
        axial0=float(U0[:,1].max()-cap0[:,1].min());axial1=float(cap0[:,1].min()+UNLATCH-U0[:,1].max())
        retained=float(U1[:,1].max()-max(U1[:,1].min(),cap0[:,1].min()+UNLATCH))
        assert 7.96<axial0<8.03 and 1.41<axial1<1.45 and 11.68<retained<11.74,(g,axial0,axial1,retained)
        bolt=[]
        for j in (0.,2.36,4.70,7.02,UNLATCH):
            for y in (1.42,4.67,7.18,10.62):
                bolt+=gaps(cut(F,y,1),cut(B,y-j,1),np.asarray((x,41.51)),35,.185,.388,
                           "retained fixed upper pin socket",(g,j,y))
        for y in (-8.23,-6.46,-4.98,-2.88,-1.75):
            bolt+=gaps(cut(C,y,1),cut(B,y,1),np.asarray((x,41.51)),35,.177,.392,"latched moving upper bore",(g,y))
        sleeve=[]
        for dx in samples:
            z=x+dx
            fixed=[cut(T(n),z,0) for n in static]
            parts=[cut(T(n),z,0) for n in swing]
            ret=cut(B,z,0)
            R=np.concatenate([h for h in fixed if len(h)])
            M=np.concatenate([h for h in parts if len(h)])
            Rt=ret+np.asarray((UNLATCH,0.))
            for t in ts:
                p=np.c_[np.zeros(M.reshape((-1,2)).shape[0]),M.reshape((-1,2))]
                A=swung(p,t)[:,1:].reshape(M.shape)
                assert not segment_cross(A,R) and not segment_cross(A,Rt),(g,dx,float(np.degrees(t)),"open ring strikes spine or withdrawn latch")
                motion_cuts+=1
            p=np.c_[np.zeros(M.reshape((-1,2)).shape[0]),M.reshape((-1,2))]
            A=swung(p,MAX)[:,1:].reshape(M.shape)
            W=np.vstack((R,A,Rt))
            for y in np.linspace(-106.,0.0,71):
                D=point_dist(W,(y,0.))-BAR_R
                assert D>.060,(g,dx,float(y),D,"intact closet rail cannot enter open divider")
                sleeve.append(D);passes+=1
        letter=P("Moving_raised_size_glyph_"+g)
        plate=P("Moving_size_flag_plaque")
        lift=float(plate[:,1].min()-letter[:,1].min())
        assert 1.00<lift<1.06 and np.ptp(letter[:,2])>13.67 and np.ptp(letter[:,2])<14.47,(g,lift,np.ptp(letter[:,2]))
        label_marks.append(g)
        # Closed rail must have a true passage at every axis slice, including
        # the narrow elastomer's contact pads, not an uncut colored disk.
        closed=[]
        for dx in (-3.021,-2.131,-.617,.009,1.435,2.212,3.012):
            z=x+dx
            W=np.vstack([cut(T(n),z,0) for n in static+swing])
            c=point_dist(W,(0.,0.))-BAR_R
            assert c>.065,(g,dx,c,"closed rail or rod cushion intersects primary cylinder")
            closed.append(c)
            total+=1
        fitcount+=len(edge)+len(bolt)
        catalog0.append(dict(label=g,hinge_radial_fit_mm=[min(edge),max(edge)],axial_clearance_into_ear_mm=fixedear,
             locked_bolt_actual_engagement_mm=axial0,withdrawn_bolt_clearance_from_front_jaw_mm=axial1,
             retracted_bolt_in_fixed_socket_mm=retained,bolt_radial_gap_mm=[min(bolt),max(bolt)],
             closed_actual_closet_rod_clearance_mm=min(closed),minimum_rod_installation_trajectory_clearance_mm=min(sleeve),
             physical_glyph_height_mm=float(np.ptp(letter[:,2])),raised_glyph_depth_mm=lift))
    return dict(one_product_set_marks=label_marks,individual_rings_identical_dimensions_mm=bb.tolist(),
        real_rod_diameter_mm=BAR_R*2,main_pivot_opening_degrees=math.degrees(MAX),
        jaw_and_retracted_bolt_actual_sweep_sections=motion_cuts,hinge_and_latch_radial_fit_probes=fitcount,
        open_installation_continuous_rod_columns=passes,closed_rod_through_width_sections=total,
        actual_ring_mechanics=catalog0)

def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,_,_ in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==54
    Q={};A={}
    for o in mesh:
        n=o.name.split(".")[0];k=D[n];v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        f=[tuple(j.vertices) for j in o.data.polygons]
        a=topology(v,f);b=normals(v,f);vv=vol(v,f)
        assert a==b==0 and vv>12. and np.isfinite(v).all(),(n,a,b,vv)
        assert o.data.uv_layers and len(o.data.materials)==1
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(j.vertices) for j in o.data.loop_triangles];T0=v[np.asarray(t)]
        else:T0=triangles(v,f)
        Q[n]=(v,T0);A[n]=dict(vertices=len(v),faces=len(f),open_edges=a,reversed_edges=b,volume_mm3=vv,
                             model_span_mm=np.ptp(v,axis=0).tolist(),finish=k)
    r=dict(asset=ASSET,format=mode,parts=A,rail_divider_installation=audit_set(Q),blender=bpy.app.version_string)
    raw=json.dumps(r,indent=2,allow_nan=False);Fp=out/f"audit-{mode}.json"
    if not Fp.exists():Fp.write_text(raw+"\n",encoding="utf8")
    print("H256 AUDIT PASS",mode,raw,flush=True)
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




def rail_witness():
    P=((-174.,15.62),(-173.81,16.43),(-173.29,17.17),(-172.42,BAR_R),(-165.11,BAR_R),
       (165.11,BAR_R),(172.42,BAR_R),(173.29,17.17),(173.81,16.43),(174.,15.62))
    return piece(roundx(P,160))
def hanger_group(x,n,m,v):
    a=np.linspace(-.053,np.pi+0.002,117)
    # The tiny inside apex rises to the outside of the 35 mm wardrobe rod.
    P=stack(0.*a+float(x),19.86*np.cos(a),19.86*np.sin(a)-.612)
    y=np.linspace(P[-1,1],5.8,109)[1:];z=np.linspace(P[-1,2],-55.2,109)[1:]
    P=np.vstack((P,stack(0.*y+x,y,z)))
    H=obj("Stage only / closed-in ordinary hanger hook "+n,pipe(P,(1.,0.,0.),1.85,37),[m])
    k=np.linspace(-1.,1.,111);Q=stack(x+k*44.5,5.8+1.75*k,-54.-19.3*abs(k)**1.34)
    K=obj("Stage only / hanger shoulder between size groups "+n,pipe(Q,(.0,1.,.0),3.70,39),[v])
    return [H,K]
def drape(x,d):
    a=np.linspace(-1.,1.,83)[:,None];b=np.linspace(-1.,1.,105)[None,:]
    X=x+a*(31.4+7.8*np.maximum(-b,0.))+3.4*b*a
    Y=6.25+2.91*np.cos(a*6.56+b*4.1+d) + 1.23*np.cos(a*11.47-b*7.8)
    Z=-115.+58.*b-16.1*abs(a)**1.4+1.94*np.sin(a*5.77+b*3.1+d)
    S=stack(X,Y,Z);V=np.vstack(((S+np.asarray((0.,.48,0.))).reshape((-1,3)),
         (S-np.asarray((0.,.48,0.))).reshape((-1,3))))
    n,k=S.shape[:2];f=[];N=n*k
    for i in range(n-1):
        for j in range(k-1):
            p=i*k+j;q=(p,p+1,p+1+k,p+k)
            f.extend((q,tuple(N+t for t in q[::-1])))
    L=list(range(k-1,-1,-1))+[i*k for i in range(1,n)]+[(n-1)*k+i for i in range(1,k)]+[i*k+k-1 for i in range(n-2,0,-1)]
    f.extend((i,j,j+N,i+N) for i,j in zip(L,L[1:]+L[:1]))
    v,f=data(V,f);return v,f,stack(v[:,0]/109.+.5,v[:,2]/112.+.5)
def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];witness=[]
    if view=="open":
        for o in parts:
            if not o.name.startswith("M_"):continue
            if state(o.name)==1:
                a=MAX;o.rotation_euler.x+=a
                o.location=Vector(tuple(Zspin(a)@np.asarray(tuple(o.location))+(PIV-Zspin(a)@PIV)*M))
            elif state(o.name)==2:o.location.y+=UNLATCH*M
    if view=="use":
        k=woven("Stage only / smoke bronze 35mm clothes rail",(.150,.105,.072),.445,.0,"brass")
        m=woven("Stage only / softly polished hanger wire",(.232,.177,.122),.42,.0,"metal")
        o=woven("Stage only / honey ash hanger shoulder",(.257,.162,.089),.565,.0,"wood")
        witness.append(obj("Stage only / physical 35mm wardrobe rail",rail_witness(),[k]))
        for x,n,c in ((-55.7,"left group",(.094,.184,.145)),(54.8,"right group",(.301,.123,.081))):
            witness.extend(hanger_group(x,n,m,o))
            w=woven("Stage only / folded closet garment "+n,c,.861,.26,"shirt")
            witness.append(obj("Stage only / draped fabric "+n,drape(x,x*.016),[w]))
    bpy.context.view_layer.update()
    if view in ("open","detail"):photo=[o for o in parts if o.name.startswith("M_")]
    else:photo=parts
    z=min((o.matrix_world@p.co).z for o in parts+witness for p in o.data.vertices)
    bpy.ops.mesh.primitive_plane_add(size=3.3,location=(0.,0.,z-.00022))
    stage=bpy.data.materials.new("Stage only / smoky aubergine closet stage")
    stage.diffuse_color=(.020,.015,.019,1.);stage.use_nodes=True
    n=stage.node_tree.nodes;l=stage.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.028,.018,.024,1.);p.inputs["Roughness"].default_value=.935
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=1330.;b.inputs["Strength"].default_value=.145;b.inputs["Distance"].default_value=.00015
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    lights=(
        ("Grazing large warm wardrobe window",(-.236,-.244,.296),16.8,.112,.230,(1.,.923,.817)),
        ("Return on clean bronze lip",(.207,.183,.233),11.4,.097,.211,(1.,.892,.790)),
        ("Soft neutral plaque fill",(.157,-.172,.158),5.4,.086,.161,(.898,.946,1.)),
        ("Low warm hinge return",(-.140,-.066,.071),2.4,.069,.158,(1.,.926,.854)),
    )
    for name,pos,e,w,h,col in lights:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,-.012,.012))
    w=bpy.data.worlds.new("Stage only / soft quiet wardrobe environment");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.390,.365,.400,1.)
    p.inputs["Strength"].default_value=.095
    d=bpy.data.cameras.new("Loden Signet / wardrobe marker portrait");d.type="ORTHO";d.clip_start=.003;d.clip_end=7.
    o=bpy.data.objects.new("Loden Signet / wardrobe marker portrait",d);s.collection.objects.link(o);s.camera=o
    if view=="hero":
        o.location=(.216,-.450,.267);aim(o,(0.,-.009,.013));framed(o,parts,size)
    elif view=="back":
        o.location=(-.221,.398,.218);aim(o,(0.,0.,.012));framed(o,parts,size)
    elif view=="use":
        o.location=(.181,-.515,.242);aim(o,(0.,-.009,-.034));framed(o,parts+witness,size)
    elif view=="open":
        o.location=(.146,-.246,.193);aim(o,(0.,-.030,-.032));framed(o,photo,size)
    elif view=="labels":
        o.location=(.014,-.410,.142);aim(o,(0.,-.022,.039));framed(o,parts,size)
    else:
        C=np.asarray((0.,-.012,.023));o.location=Vector(tuple(C+(.109,-.170,.133)));aim(o,C)
        d.ortho_scale=.157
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
    print("H256 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","use","open","labels"),nargs="?")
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
