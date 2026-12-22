"""H244 Hemlock: original no-sew self-latching waist-dart clip.
Functional references, not copied commercial geometry:
https://www.isewneeditcrafts.com/collections/waist-adjusters-buttons
https://babcustomersupport.com/products/adjustable-jeans-button-clips-no-sew-waist-tightener-pair
The two padded tack-backed anchors gather a local waistband dart without
replacing its fly fastening. Three positions in a pierced receiver, an actual
returned spring tongue and three-finger backing clutches. The denim is a
scale/use witness only, never part of the exported asset.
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

ASSET="H244";STEM="h244-hemlock-waist-dart-clip";M=.001;TAU=math.tau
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

STATIONS=(-1.15,6.35,13.85);PITCH=7.50
PINX=(-21.84,23.88)
R_W=2.44;W_X=2.63
RECEIVER_Z=6.26;METAL_H=.615

def superxy(a,x,y,n):
    ca=np.cos(a);sa=np.sin(a)
    return stack(x*np.sign(ca)*abs(ca)**(2./n),y*np.sign(sa)*abs(sa)**(2./n))

def shape_plate(x0,x1,W,z,h,Holes,steps=331,n=29):
    knots=[]
    for cx,a,b,p in Holes:
        knots.extend([cx-a,cx-a+.074,cx-a+.20,cx-a+.44,cx-a+.76,cx-a+1.12,cx,
                      cx+a-1.12,cx+a-.76,cx+a-.44,cx+a-.20,cx+a-.074,cx+a])
    x=np.unique(np.r_[np.linspace(x0,x1,steps),knots])
    xx,xu=np.indices((len(x),n))
    q=(1.-np.cos(np.linspace(0.,np.pi,n)))*.5
    interior=np.zeros(x.shape)
    for cx,a,b,p in Holes:
        s=abs(x-cx)/a
        interior=np.maximum(interior,b*np.maximum(0.,1.-s**p)**(1./p))
        interior[abs(x-(cx-a))<1.e-10]=0.
        interior[abs(x-(cx+a))<1.e-10]=0.
    pos=[]
    f=[];coords=[]
    indices={}
    def put(key,P,u):
        if key not in indices:
            indices[key]=len(pos);pos.append(P);coords.append(u)
        return indices[key]
    I={}
    for side in (-1,1):
        grid=side*(interior[:,None]*(1.-q[None,:])+W(x)[:,None]*q[None,:])
        for j in (-1,1):
            p=stack(np.broadcast_to(x[:,None],grid.shape),grid,z(x[:,None],grid)+j*h(x[:,None],grid))
            a=np.zeros(grid.shape,dtype=np.int32)
            for u in range(len(x)):
                for t in range(n):
                    vv=p[u,t]
                    sid=0 if t==0 and interior[u]<1.e-8 else side
                    a[u,t]=put((j,sid,u,t),tuple(vv),(vv[0]/21.+.5,vv[1]/14.+.5))
            I[side,j]=a
            for u in range(len(x)-1):
                for t in range(n-1):
                    Q=(a[u,t],a[u+1,t],a[u+1,t+1],a[u,t+1])
                    f.append(Q if j*side>0 else Q[::-1])
    for side in (-1,1):
        F=I[side,1];B=I[side,-1]
        for i in range(len(x)-1):
            p=(int(F[i,-1]),int(B[i,-1]),int(B[i+1,-1]),int(F[i+1,-1]))
            f.append(p if side<0 else p[::-1])
    for j in (0,len(x)-1):
        front=list(I[-1,1][j,::-1])+list(I[1,1][j,1:]);back=list(I[-1,-1][j,::-1])+list(I[1,-1][j,1:])
        for i in range(len(front)-1):
            f0=(back[i],back[i+1],front[i+1],front[i])
            f.append(f0[::-1] if j==0 else f0)
    for cx,w,b,power in Holes:
        sl=np.flatnonzero((x>=cx-w-1.e-10)&(x<=cx+w+1.e-10))
        if len(sl)<4:raise ValueError("Not enough aperture stations")
        ids=[(1,i) for i in sl]+[(-1,i) for i in sl[-2:0:-1]]
        F=[int(I[s,1][i,0]) for s,i in ids]
        B=[int(I[s,-1][i,0]) for s,i in ids]
        FF=[np.array(pos[i]) for i in F];BB=[np.array(pos[i]) for i in B]
        loops=[F]
        # A controlled small deburr chamfer on both sides, away from the
        # middle of the hole. The bore itself is a true opening.
        for j,(u,t) in enumerate(((.966,.17),(.951,.36),(.951,.63),(.969,.84))):
            cur=[]
            for i,(top,bot) in enumerate(zip(FF,BB)):
                R=top*(1.-t)+bot*t
                # Keep the X endpoints persistent from face to wall so adjacent
                # dense samples on the aperture's major axis do not fold.
                R[0]=cx+u*(R[0]-cx);R[1]*=u
                cur.append(put(("bore",cx,j,i),tuple(R),(R[0]/21.+.5,R[1]/14.+.5)))
            loops.append(cur)
        loops.append(B)
        for U,V in zip(loops,loops[1:]):
            for i in range(len(U)):
                j=(i+1)%len(U)
                f.append((V[i],V[j],U[j],U[i]))
    v,f=data(np.asarray(pos),f)
    return v,f,np.asarray(coords)

def female_width(x):
    return cubic(x,[-5.33,-5.10,-4.58,-3.64,-1.5,4.0,10.,16.5,20.0,22.6,25.55,28,29.72,30.42,30.54],
                [2.13,3.04,4.17,5.20,6.11,6.23,6.27,6.17,6.01,6.58,6.63,5.68,3.62,1.99,1.48])
def female():
    def z(x,y):return RECEIVER_Z+.035*np.cos(x/5.9)+0.*y
    def h(x,y):return METAL_H-.258*S((abs(y/female_width(x))-.87)/.13)
    return shape_plate(-5.33,30.54,female_width,z,h,[(cx,W_X,R_W,3.6) for cx in STATIONS])

def lathe(cx,profile,N=96,dn=2.13,cy=0.):
    v=[];uv=[];f=[]
    a=np.arange(N)*TAU/N
    for xx,yy,z,n in profile:
        g=superxy(a,xx,yy,n)
        g=stack(g[:,0]+cx,g[:,1]+cy,z+0.*a)
        v.extend(g);uv.extend(stack(g[:,0]/19.,g[:,1]/13.))
    for i in range(len(profile)-1):f+=rows(i*N,(i+1)*N,N)
    f.extend((tuple(range(N)),tuple(range(len(v)-1,len(v)-N-1,-1))))
    return (*data(v,f),np.asarray(uv))
def anchor():
    cx=PINX[0]
    P=((.90,.8,5.83,2.18),(4.60,4.0,5.83,2.26),(6.2,4.97,5.86,2.52),
       (6.68,5.35,5.99,2.62),(6.99,5.61,6.23,2.66),(7.02,5.66,6.82,2.66),
       (6.84,5.55,7.10,2.66),(6.47,5.24,7.30,2.60),(5.79,4.79,7.43,2.60),
       (5.32,4.30,7.49,2.60),(4.90,4.12,7.42,2.59),(3.99,3.77,7.44,2.56),
       (3.25,3.08,7.56,2.51),(.72,.64,7.65,2.27))
    return lathe(cx,P)
HOOKCURVE=np.asarray((
  (-24.11,7.276),(-21.2,7.295),(-18.3,7.242),(-14.4,7.24),(-10.26,7.33),(-7.34,7.45),
  (-4.0,7.57),(-.55,7.59),(1.94,7.62),(3.05,7.61),(3.83,7.51),(4.32,7.34),
  (4.64,6.96),(4.79,6.55),(4.92,6.09),(5.04,5.73),(5.29,5.39),(5.59,5.16),
  (6.0,5.04),(6.51,5.00),(7.29,4.99),(8.13,5.01),(8.96,5.03),(9.52,5.07),(9.83,5.19)))
def hook():
    sv=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(HOOKCURVE,axis=0),axis=1))]
    s=np.linspace(0,sv[-1],257)
    y=np.interp(s,sv,HOOKCURVE[:,0]);z=np.interp(s,sv,HOOKCURVE[:,1])
    # Smooth the curved tongue tangent without moving the seating edge.
    for _ in range(4):
        y[1:-1]=.50*y[1:-1]+.25*(y[:-2]+y[2:])
        z[1:-1]=.50*z[1:-1]+.25*(z[:-2]+z[2:])
    z+=.153*S((y+18.7)/6.7)*(1.-S((y-1.91)/2.38))
    t=unit(stack(np.gradient(y,s),np.gradient(z,s)))
    N=stack(-t[:,1],0.*t[:,0],t[:,0])
    a=np.arange(32)*TAU/32.;ca=np.cos(a);sa=np.sin(a)
    xw=cubic(s,[0.,.33,.95,2.6,5.1,10.5,18.1,23.2,26.1,30.,sv[-1]-1.57,sv[-1]-.51,sv[-1]],
          [1.19,1.64,2.09,2.20,2.24,2.13,2.04,1.91,1.83,1.77,1.75,1.57,1.10])
    g=stack(y,0.*s,z)[:,None,:]+N[:,None,:]*(.348*np.sign(sa)*abs(sa)**.61)[None,:,None]
    g[:,:,1]+=xw[:,None]*np.sign(ca)*abs(ca)**.52
    g=g.reshape(-1,3);f=[]
    for i in range(len(s)-1):f+=rows(i*len(a),(i+1)*len(a),len(a))
    f.extend((tuple(range(len(a))),tuple(range(len(g)-1,len(g)-len(a)-1,-1))))
    return (*data(g,f),stack(g[:,0]/21.,g[:,1]/10.))
def tack(x):
    F=[
       (.23,.23,.823,2.0),(.39,.39,.865,2.0),(.64,.64,1.02,2.0),(.87,.87,1.19,2.0),
       (.919,.919,1.32,2.0),(.922,.922,1.43,2.0),(.728,.728,1.48,2.0),(.659,.659,1.54,2.0),
       (.654,.654,1.63,2.0),(.655,.655,1.76,2.0),(.699,.699,1.88,2.0),(.910,.910,1.96,2.0),
       (.946,.946,2.35,2.0),(.949,.949,3.49,2.0),(.946,.946,4.84,2.0),(.978,.978,5.51,2.0),
       (1.03,1.03,5.66,2.0),(1.44,1.44,5.72,2.0),(1.62,1.62,5.82,2.0),(1.53,1.53,5.98,2.0),
       (1.02,1.02,6.04,2.0)]
    return lathe(x,F)
def cup(x):
    F=[
      (.65,.61,.24,2.2),(2.72,2.55,.24,2.5),(3.72,3.52,.40,2.48),
      (4.23,3.94,.65,2.45),(4.41,4.16,.95,2.41),(4.45,4.19,1.62,2.35),
      (4.42,4.17,2.15,2.36),(4.23,4.04,2.42,2.36),(3.94,3.77,2.54,2.40),
      (3.58,3.43,2.58,2.36),(3.23,3.09,2.49,2.34),(3.03,2.92,2.32,2.29),
      (2.95,2.84,2.13,2.26),(2.96,2.85,1.07,2.21),(2.88,2.79,.82,2.19),
      (2.69,2.59,.68,2.17),(1.98,1.89,.59,2.15),(.65,.61,.59,2.1)]
    return lathe(x,F)
def jaws(x):
    pp=((2.64,.670),(2.86,.727),(2.89,.84),(2.76,1.039),(2.34,1.31),
        (1.78,1.54),(1.20,1.692),(.651,1.756),(.628,1.69),(.629,1.544),
        (.661,1.46),(.988,1.424),(1.52,1.33),(2.00,1.15),(2.31,.87),
        (2.45,.732))
    V=[];F=[];UV=[]
    for j in range(3):
        a=(.134+j*TAU/3.)+np.linspace(0.,TAU/3.-.269,63)
        off=len(V)
        for r,z in pp:
            J=stack(x+r*np.cos(a),r*np.sin(a),z+0.*a)
            V.extend(J);UV.extend(stack(J[:,0]/21.,J[:,1]/11.))
        for h in range(len(pp)):
            u=off+h*len(a);v=off+((h+1)%len(pp))*len(a)
            for i in range(len(a)-1):F.append((u+i,v+i,v+i+1,u+i+1))
        F.extend((tuple(off+i*len(a) for i in range(len(pp)-1,-1,-1)),
                  tuple(off+i*len(a)+len(a)-1 for i in range(len(pp)))))
    return (*data(np.asarray(V),F),np.asarray(UV))
MATS={
 "brass":("Hemlock / warm champagne antique bronze",(.453,.268,.137),.36,.0,"brass"),
 "spring":("Hemlock / dark polished copper spring",(.232,.119,.056),.36,.0,"steel"),
 "pin":("Hemlock / warm matt stainless mounting studs",(.288,.257,.225),.33,.0,"pin"),
 "base":("Hemlock / taupe soft-touch release cushions",(.111,.057,.046),.66,.06,"cup"),
}
def design():
    yield "Male_Sculpted_outer_anchor","brass",anchor(),None
    yield "Male_Returned_self_latching_tongue","spring",hook(),None
    yield "Female_Three_open_adjustment_windows","brass",female(),None
    for name,x in zip(("Male","Female"),PINX):
        yield name+"_Grooved_locking_tack","pin",tack(x),None
        yield name+"_Soft_blind_release_cup","base",cup(x),None
        yield name+"_Three_visible_spring_fingers","spring",jaws(x),None
def denim():
    def W(x):return cubic(x,[-40.9,-39.9,-36.8,-29.,0.,27.,42.,45.2,46.9],
          [9.5,13.24,15.8,17.59,18.98,18.03,16.14,13.61,10.62])
    def weight(x,y,key):return np.exp(-((x-key)/6.4)**2-(y/9.6)**4)
    def z(x,y):
        bend=.295*np.sin(x/16.+.06*y)+.112*np.cos(y/6.)-1.30*np.exp(-((x-1.5)/8.2)**2)
        flat=(1.-S((abs(y)-9.)/10.))
        r=4.25+bend*flat
        A,B=(weight(x,y,key) for key in PINX)
        return r*(1.-A-B)+A*4.182+B*4.134
    def dz(x,y):
        A,B=(weight(x,y,key) for key in PINX)
        return 1.08-.24*S((abs(y/W(x))-.83)/.17)+.483*A+.421*B
    return shape_plate(-40.9,46.9,W,z,dz,[(x,1.095,1.123,2.18) for x in PINX],steps=280,n=29)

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
    rng=np.random.default_rng(244+len(k))
    if k in ("brass","steel","pin"):
        p.inputs["Metallic"].default_value=.78 if k=="brass" else .83
        p.inputs["Coat Weight"].default_value=.12
        p.inputs["Coat Roughness"].default_value=.38
        ff=.034*np.cos(TAU*(U*181.+V*4.))+.022*np.cos(TAU*(U*141.+V*3.))
        ff+=.025*np.cos(TAU*(U*33.+V*7.))+.008*rng.standard_normal(U.shape)
    elif k=="denim":
        ff=.115*np.cos(TAU*(U*51.+V*57.))+.075*np.sin(TAU*(63.*V+12.*U))
        ff+=.039*rng.standard_normal(U.shape)
    else:
        ff=.047*np.cos(TAU*(U*77.+V*91.))+.038*rng.standard_normal(U.shape)
    c=np.asarray(c)
    I=img(n+" / original garment-hardware grain",c[None,None,:]*(1.+ff[:,:,None]))
    t=d.new("ShaderNodeTexImage");t.image=I;l.new(t.outputs["Color"],p.inputs["Base Color"])
    n0=d.new("ShaderNodeTexNoise");n0.inputs["Scale"].default_value=4662.;n0.inputs["Detail"].default_value=3.
    q=d.new("ShaderNodeTexCoord");l.new(q.outputs["Object"],n0.inputs["Vector"])
    bump=d.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.19 if k in ("denim","cup") else .075
    bump.inputs["Distance"].default_value=.000040
    l.new(n0.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,mids=None):
    v,f=g[:2]
    coordinates=g[2] if len(g)>2 else stack((v[:,0]+240.)/142.,(v[:,1]+404.)/191.)
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for q in materials:a.materials.append(q)
    if mids is not None:a.polygons.foreach_set("material_index",mids)
    u=a.uv_layers.new(name="Metric UV for machined ornaments and padded backs")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Assembled two-anchor no-sew three-step waistband dart cinch, locked at the central real slot. The cloth exists only in the studio view."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        m=[mats[k]]
        o=obj(name,g,m,ids)
        if "Three_open" in name:o["construction"]="Three real deburred bores for a self-latching returned spring tongue."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H244 BUILD COMPLETE",out,flush=True)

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

def fit_pins(Q,k):
    prefix="Male" if not k else "Female";x=PINX[k]
    v,P,_=Q[prefix+"_Grooved_locking_tack"]
    s,S,_=Q[prefix+"_Soft_blind_release_cup"]
    w,W,_=Q[prefix+"_Three_visible_spring_fingers"]
    a=np.arange(129)*TAU/129.
    press=[];free=[];sector=set()
    for z in (1.56,1.65,1.72):
        for t in a:
            d=np.asarray((np.cos(t),np.sin(t),0.));p=np.asarray((x,0.,z))
            g=ray(W,p,d,3.64)
            if g is None:continue
            D=ray(P,p+2.*d,-d,2.)
            J=ray(S,p,d,4.)
            assert D is not None and J is not None
            q=float((g-D)@d)
            press.append(q);free.append(float((J-g)@d))
            if q<.018:sector.add(int(t/(TAU/3.)))
    assert len(sector)>=3 and -.078<min(press)<.022 and max(press)<.21
    assert min(free)>1.75,(prefix,min(free))
    p=np.asarray((x,0.,1.28));d=np.asarray((1.,0.,0.))
    head=ray(P,p+2*d,-d,4.)
    assert head is not None and head[0]-x>.87
    assert v[:,2].min()-s[:,2].min()>.55 and v[:,2].max()>5.99
    return dict(secure_groove_minimum_radial_fit_mm=min(press),three_sectors_grouped_pressing=len(sector),
       unclipped_head_radial_projection_mm=float(head[0]-x),covered_tack_point_depth_mm=float(v[:,2].min()-s[:,2].min()))

def fit_adjust(Q):
    v,P,f=Q["Female_Three_open_adjustment_windows"]
    g,H,hf=Q["Male_Returned_self_latching_tongue"]
    dx=np.asarray((1.,0.,0.));dz=np.asarray((0.,0.,1.))
    out=[]
    for n,a in enumerate(STATIONS):
        L=[];R=[];radic=[]
        for y in np.linspace(-1.28,1.28,11):
            c=np.asarray((a,y,RECEIVER_Z))
            left=ray(P,c,-dx,6.);right=ray(P,c,dx,6.)
            assert left is not None and right is not None
            L.append(float(left[0]));R.append(float(right[0]))
        for x in np.linspace(a-1.33,a+1.33,7):
            for y in np.linspace(-1.35,1.35,9):
                assert ray(P,(x,y,9.),-dz,6.) is None,("real adjustment window",n,x,y)
        c=np.asarray((a,0.,RECEIVER_Z))
        for d in ((0.,1.,0.),(0.,-1.,0.)):
            i=ray(P,c,d,5.)
            assert i is not None
            radic.append(float(np.linalg.norm(i-c)))
        assert 4.8<min(np.asarray(R)-L)<5.17 and 4.56<sum(radic)<4.76
        shift=a-STATIONS[1]
        G=g+np.asarray((shift,0.,0.))
        hook_tip=float(G[(G[:,2]<5.56)&(abs(G[:,1])<1.36),0].max())
        lock_overlap=hook_tip-max(R)
        assert .60<lock_overlap<1.45,(n,hook_tip,max(R),lock_overlap)
        # Use the exact mesh on a native run to exclude edge/face clashes
        # between the spring return and receiver at each selectable station.
        if hasattr(P,"overlap"):
            BV=BVHTree.FromPolygons(G.tolist(),hf,all_triangles=False)
            assert not P.overlap(BV),("native spring/receiver triangle contact",n)
        candidate=G[(G[:,0]>-5.34)&(G[:,0]<23)&(G[:,2]<7.44)&(G[:,2]>4.83)][::9]
        usable=[]
        for x,y,z in candidate:
            top=ray(P,(x,y,11.),-dz,10.)
            if top is None:continue
            below=ray(P,(x,y,.6),dz,10.)
            assert below is not None
            d=max(z-top[2],below[2]-z)
            assert d>.065,(n,x,y,z,top,below,"spring/plate clearance")
            usable.append(float(d))
        assert len(usable)>30,(n,len(usable))
        out.append(dict(position=n+1,center_mm=.5*(L[5]+R[5]),true_slot_width_mm=[min(np.asarray(R)-L),max(np.asarray(R)-L)],
          true_slot_height_mm=sum(radic),return_undercapture_mm=lock_overlap,measured_clearance_mm=min(usable)))
    assert all(abs((out[i+1]["center_mm"]-out[i]["center_mm"])-PITCH)<.068 for i in (0,1))
    return out

def audit(out,mode):
    s=load(out,mode);r={"asset":ASSET,"mode":mode,"blender":bpy.app.version_string,"meshes":{}}
    D={n:k for n,k,_,_ in design()}
    Q={};mesh=[o for o in s.objects if o.type=="MESH"];assert len(mesh)==len(D)==9
    for o in mesh:
        name=o.name.split(".")[0];k=D[name]
        v=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        f=[tuple(z.vertices) for z in o.data.polygons]
        q=topology(v,f);w=normals(v,f);V=vol(v,f)
        assert q==0 and w==0 and V>2. and np.isfinite(v).all(),(name,q,w,V)
        assert o.data.uv_layers and len(o.data.materials)==1
        Q[name]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False),f)
        r["meshes"][name]={"verts":len(v),"faces":len(f),"bad_edges":q,"reversed_shared_edges":w,"volume_mm3":V,"span_mm":np.ptp(v,axis=0).tolist()}
    r["function"]={"adjustment_positions":fit_adjust(Q),"nominal_travel_mm":PITCH*2.,
      "male_back":fit_pins(Q,0),"female_back":fit_pins(Q,1)}
    raw=json.dumps(r,indent=2,allow_nan=False);F=out/f"audit-{mode}.json"
    if not F.exists():F.write_text(raw+"\n",encoding="utf8")
    print("H244 AUDIT PASS",mode,raw,flush=True)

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
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"]
    if view=="use":
        # Woven hem demonstration only; render this seated on the real pins.
        d=woven("Studio only / muted slate denim waist dart",(.048,.063,.102),.86,.26,"denim")
        parts=parts+[obj("Studio witness only gathered denim waistband",denim(),[d])]
    if view=="open":
        for o in parts:
            if o.name.startswith("Male_"):
                o.location.x-=.0137
                o.location.y+=.0072
                o.location.z+=.0036
    bpy.context.view_layer.update()
    z=min((o.matrix_world@v.co).z for o in parts for v in o.data.vertices)
    for o in parts:o.location.z+=.00023-z
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=.8,location=(0,0,-.00009))
    stage=bpy.data.materials.new("Studio only / charcoal cocoa gallery surface")
    stage.diffuse_color=(.021,.017,.020,1.);stage.use_nodes=True
    p=stage.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.027,.020,.024,1.);p.inputs["Roughness"].default_value=.96
    n=stage.node_tree.nodes;l=stage.node_tree.links
    x=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1000.;b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.000055
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("Low long edge for brushed woven elastic",(-.069,-.073,.084),1.21,.041,.066,(1.,.934,.866)),
        ("Fine rear rim",(.068,.044,.080),.95,.040,.072,(1.,.891,.819)),
        ("Quiet neutral fill across the woven surface",(.049,-.042,.044),.266,.025,.037,(.898,.947,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,.001,.012))
    w=bpy.data.worlds.new("Studio only / dim warm window return")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.446,.424,.437,1.);b.inputs["Strength"].default_value=.092
    d=bpy.data.cameras.new("Hemlock / garment clasp miniature")
    o=bpy.data.objects.new("Hemlock / garment clasp miniature",d);s.collection.objects.link(o);s.camera=o
    d.type="ORTHO";d.clip_start=.001;d.clip_end=2.
    def at(p):
        C=np.asarray(p,dtype=float)*M;C[2]+=.00023-z
        return C
    if view=="use":
        C=at((1.4,.8,5.4))
        o.location=Vector(tuple(C+(.058,-.070,.089)));aim(o,C);d.ortho_scale=.128
    elif view=="open":
        o.location=(.025,-.099,.146);aim(o,(-.003,.002,.006));framed(o,parts,size)
    elif view=="hero":
        o.location=(.076,-.103,.143);aim(o,(0.,.002,.005));framed(o,parts,size)
    elif view=="back":
        for part in parts:part.rotation_euler.x+=math.pi
        bpy.context.view_layer.update()
        floor=min((o.matrix_world@v.co).z for o in parts for v in o.data.vertices)
        for part in parts:part.location.z+=.00023-floor
        bpy.context.view_layer.update()
        o.location=(-.022,.076,.132);aim(o,(0.,.004,.010));framed(o,parts,size)
    else:
        C=at((5.93,.2,6.05))
        o.location=Vector(tuple(C+(-.010,-.042,.039)));aim(o,C);d.ortho_scale=.041
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.59
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H244 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","open","use"),nargs="?")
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
