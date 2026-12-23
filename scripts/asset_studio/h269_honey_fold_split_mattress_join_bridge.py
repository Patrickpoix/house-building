"""H269 Honey Fold: original tapered bridge between two separate mattresses.
Function references, not model copies:
https://insiemehomeessentials.com/about-us/
https://help.tempurpedic.com/hc/en-us/articles/22674795859351-How-do-I-order-a-split-mattress-and-or-base
Woven low-crown top with true long integral below-surface fin, independent
stitched shoulders, and exposed soft-grip underwing strips. The mattress
props are photo context only, not included in either delivery format.
No comfort, foam/force simulation, fabrication, or real mattress fit claim.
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

ASSET="H269";STEM="h269_honey_fold_split_mattress_join_bridge";M=.001;TAU=math.tau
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
 "core":("Honey Fold / warm caramel foam edge and underside",(.307,.182,.103),.79,.10,"rubber"),
 "top":("Honey Fold / short-nap honey flax top sleeve",(.405,.289,.173),.843,.27,"linen"),
 "seam":("Honey Fold / softly waxed warm tawny piping",(.213,.114,.066),.752,.22,"shirt"),
 "stitch":("Honey Fold / non-branded pale sand stitch on the folded edge",(.521,.395,.234),.826,.3,"shirt"),
 "grip":("Honey Fold / low shadow-olive grippy underside band",(.120,.153,.105),.854,.09,"rubber"),
}
BLOW=((-112.5,2.175),(-111.5,1.48),(-108.,.96),(-88.,.54),(-57.,.41),(-36.,.47),
      (-20.,.65),(-15.5,.16),(-12.65,-3.16),(-10.47,-8.18),(-8.95,-16.42),
      (-7.34,-25.31),(-5.59,-34.62),(-3.95,-40.88),(-2.03,-43.26),(0.,-43.78),
      (2.03,-43.26),(3.95,-40.88),(5.59,-34.62),(7.34,-25.31),(8.95,-16.42),
      (10.47,-8.18),(12.65,-3.16),(15.5,.16),(20.,.65),(36.,.47),
      (57.,.41),(88.,.54),(108.,.96),(111.5,1.48),(112.5,2.175))
HIGH=((-112.50,2.175),(-111.97,3.133),(-109.3,3.91),(-105.6,4.53),(-97.7,5.09),
      (-82.97,6.04),(-62.61,7.15),(-45.5,8.85),(-27.9,10.01),(-13.71,10.69),
      (0.,10.97),(13.71,10.69),(27.9,10.01),(45.5,8.85),(62.61,7.15),
      (82.97,6.04),(97.7,5.09),(105.6,4.53),(109.3,3.91),(111.97,3.133),(112.50,2.175))
ENDS=np.array((-1004.1,-1002.6,-999.5,-994.,-985.8,-971.9,-952.8,-930.0,-856.,
    -715.,-512.,-359.,-220.,-73.,.0,126.,273.,396.,582.,747.,842.,902.,939.5,964.1,983.,995.,1000.7,1003.1,1004.1))
def cooked(v,f,uv=None):
    v,f=data(v,f)
    if uv is None:uv=stack((v[:,0]+114.)/166.,(v[:,1]+1003.)/173.)
    return v,f,uv
def profile():
    # Densify around the rounded molded tip and the fine rolled wings.
    A,B=np.asarray(BLOW),np.asarray(HIGH)
    X=np.unique(np.r_[np.linspace(-112.5,112.5,71),A[:,0],np.linspace(-18.5,18.5,53)])
    H0=cubic(X,A[:,0],A[:,1])
    W=np.unique(np.r_[np.linspace(-112.5,112.5,101),B[:,0]])
    H1=cubic(W,B[:,0],B[:,1])
    return np.concatenate((stack(X,H0),stack(W[-2:0:-1],H1[-2:0:-1])))
def cap_tri(A):
    # Directed true concave cap: triangulate in the original 2D section,
    # rather than fanning across the air next to the T stem.
    ids=list(range(len(A)));tri=[]
    turn=lambda p,q,r:(q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    area=np.sum(cross2(A,np.roll(A,-1,axis=0)))
    sg=1. if area>0 else -1.
    while len(ids)>3:
        start=len(ids)
        for h,b in enumerate(ids):
            a=ids[h-1];c=ids[(h+1)%len(ids)]
            if sg*turn(A[a],A[b],A[c])<=2.e-9:continue
            u=A[np.asarray([i for i in ids if i not in (a,b,c)])]
            take=(sg*cross2(A[b]-A[a],u-A[a])>=-1.e-8)
            take&=(sg*cross2(A[c]-A[b],u-A[b])>=-1.e-8)
            take&=(sg*cross2(A[a]-A[c],u-A[c])>=-1.e-8)
            if not take.any():
                tri.append((a,b,c));ids.pop(h);break
        assert len(ids)<start,"cap crossing or coincident section vertices"
    tri.append(tuple(ids));return tri

def swell(y):
    ae=abs(y)
    return 1.-.058*S((ae-901.)/113.)-.177*S((ae-984.)/26.)-.095*S((ae-998.)/9.)
def deep(y):return 1.-.120*S((abs(y)-954.)/49.)-.125*S((abs(y)-994.)/19.)
def move(x,z,y):
    wave=.029*np.cos(y*.0364+np.arctan(x*.037))+.085*np.cos(y*.0098+x*.0341)
    side=.53*np.sin(y*.0029)+.25*np.sin(y*.0098)
    return stack(x*swell(y)+side,y+0.*x,z*deep(y)+wave)
def sweep(A,YS,shape=move):
    A=np.asarray(A);N=len(A);V=np.vstack([shape(A[:,0],A[:,1],y) for y in YS]);F=[]
    w=np.r_[0.,np.cumsum(np.linalg.norm(A[1:]-A[:-1],axis=1))]
    for j in range(len(YS)-1):F+=rows(j*N,(j+1)*N,N)
    T=cap_tri(A);F += [tuple(p) for p in T]
    F += [tuple((len(YS)-1)*N+x for x in p[::-1]) for p in T]
    return cooked(V,F,stack(np.tile(w/183.,len(YS)),np.repeat((YS+1004.)/143.,N)))
def core():
    return sweep(profile(),np.unique(np.r_[ENDS,np.linspace(-981.,981.,147)]))
def cover():
    B=np.asarray(HIGH);q=np.unique(np.r_[np.linspace(-112.58,112.58,114),B[:,0]])
    k=cubic(q,B[:,0],B[:,1]);center=(1.-abs(q)/112.8)
    lower=k-(.738+.091*np.cos(q*.064)**2)
    top=k+1.29+.394*center**.68+.165*np.sin(q*.169)*center
    lower[0]=lower[-1]=2.227;top[0]=top[-1]=2.635
    A=np.concatenate((stack(q,lower),stack(q[::-1],top[::-1])))
    def yshape(x,z,y):
        v=move(x*1.0052,z,y*.99874);v[:,1]=y
        q=.124*np.sin(y*.051+x*.059)*np.cos(x*.102)+.079*np.cos(y*.067-2.*x*.087)
        p=.152*np.sin(1.07*np.pi*(y/1007.))*np.cos(x*.163)+.094*np.sin(y*.0099+x*.085)
        v[:,2]+=q+p;return v
    return sweep(A,np.unique(np.r_[ENDS*.9994,np.linspace(-989.,989.,135)]),shape=yshape)
def polyscale(y):return 1.-.22*S((abs(y)-919.)/43.)-.36*S((abs(y)-957.)/29.)
def tiny_hose(P,ra,rb,n=20,loop=False):
    V=np.asarray(P,float)
    T=unit((np.roll(V,-1,axis=0)-np.roll(V,1,axis=0)) if loop else np.gradient(V,axis=0))
    e=unit(np.cross(T,np.array((0.,0.,1.))));k=unit(np.cross(T,e))
    assert np.linalg.norm(e,axis=1).min()>.8
    a=np.arange(n)*TAU/n
    Z=(V[:,None,:]+ra*np.cos(a)[None,:,None]*e[:,None,:]+rb*np.sin(a)[None,:,None]*k[:,None,:]).reshape(-1,3)
    f=[]
    for j in range(len(V) if loop else len(V)-1):f+=rows(j*n,((j+1)%len(V))*n,n)
    if not loop:f.extend((tuple(range(n)),tuple(range(len(Z)-1,len(Z)-1-n,-1))))
    return cooked(Z,f)
def piping():
    n=294;a=TAU*np.arange(n)/n;X=107.91*np.sign(np.cos(a))*abs(np.cos(a))**.205
    Y=992.5*np.sign(np.sin(a))*abs(np.sin(a))**.198
    B=np.asarray(HIGH)
    law=cubic(X,B[:,0],B[:,1])+1.14
    P=np.stack([move(float(x),float(z),float(y)) for x,y,z in zip(X,Y,law)])
    return tiny_hose(P,.872,.606,26,True)
def upper_stitch(sg):
    B=np.asarray(HIGH);F=[]
    for j,y in enumerate(np.linspace(-943.,943.,149)):
        q=sg*(98.28+.794*np.cos(y*.0078))
        lx=2.88+.275*math.cos(y*.058)
        p=[];k=cubic(q,B[:,0],B[:,1])+1.52
        for t in np.linspace(-1.,1.,7):
            W=float(q+.83*(1.-t*t))
            p.append(move(W,float(k+.35*(1.-t*t)),float(y+t*lx)))
        F.append(tiny_hose(p,.45,.24,11,False)[:2])
    return cooked(*concat(F))
def grip(sg):
    u=np.arange(70)/70.*TAU
    A=stack(10.87*np.sign(np.cos(u))*abs(np.cos(u))**.587,
        .846*np.sign(np.sin(u))*abs(np.sin(u))**.65)
    def shape(x,z,y):
        nX=sg*(57.55+1.25*np.sin(y*.0045))+x*polyscale(y)
        nZ=.029+z*(.82+.18*polyscale(y))+.073*np.cos(y*.0209)
        return move(nX,nZ,y)
    Y=np.unique(np.r_[np.linspace(-965.,965.,103),-979.1,-973.7,973.7,979.1])
    return sweep(A,Y,shape=shape)
def grip_treads(sg):
    F=[]
    for j,y in enumerate(np.linspace(-891.,891.,69)):
        cx=sg*(57.55+1.25*np.sin(y*.0045))
        P=[]
        for t in np.linspace(-1.,1.,13):
            Q=cx+t*(7.24+.46*np.sin(y*.074));Y=y+t*.42+1.36*t*t;nz=-.761-.08*(1.-t*t)
            P.append(move(float(Q),float(nz),float(Y)))
        F.append(tiny_hose(P,.554,.282,12)[:2])
    return cooked(*concat(F))
def shape_box(P,C,n=112,e=.26):
    a=np.arange(n)*TAU/n;dx=np.sign(np.cos(a))*abs(np.cos(a))**e;dy=np.sign(np.sin(a))*abs(np.sin(a))**e
    V=np.concatenate([stack(dx*rx,dy*ry,z+dx*0.) for z,rx,ry in P])+np.asarray(C)
    F=[]
    for j in range(len(P)-1):F+=rows(j*n,(j+1)*n,n)
    F.extend((tuple(range(n)),tuple(range(len(V)-1,len(V)-1-n,-1))))
    return cooked(V,F)
def stage(x,L=1054.,cutaway=False):
    # This geometric witness is for visual context only. Top height 0.
    Y=(1000.-L)*.65 if cutaway else 0.
    P=((-241.,370.,L-10.),(-237.,385.,L-3.),(-229.,390.,L),
       (-215.,391.6,L+.5),(-171.41,391.7,L+.5),(-80.,391.7,L+.5),(-42.,391.7,L+.5),(-19.,391.7,L+.5),
       (-12.,390.7,L+.35),(-6.41,388.61,L-2.),(-2.13,383.41,L-5.),
       (-.21,378.4,L-10.),(0.,374.0,L-14.))
    return shape_box(P,(x,Y,0.),224,.101)
def stage_piping(x,L=1054.,yoff=0.):
    r=np.arange(280)/280.*TAU
    p=stack(x+391.7*np.sign(np.cos(r))*abs(np.cos(r))**.109,
        yoff+(L+.32)*np.sign(np.sin(r))*abs(np.sin(r))**.115,-18.46+0.*r)
    return tiny_hose(p,2.05,2.14,26,True)
def design():
    return [("Integral_foam_T_bridge_and_actual_long_tapered_fin","core",core(),None),
      ("Crowned_honey_flax_shaped_and_wrapped_top_sleeve","top",cover(),None),
      ("Continuous_warm_sleeve_fold_piping","seam",piping(),None),
      ("Left_top_stitched_fold_edge","stitch",upper_stitch(-1),None),
      ("Right_top_stitched_fold_edge","stitch",upper_stitch(1),None),
      ("Left_true_underwing_grip_track","grip",grip(-1),None),
      ("Right_true_underwing_grip_track","grip",grip(1),None),
      ("Left_underside_local_grip_ribbing","seam",grip_treads(-1),None),
      ("Right_underside_local_grip_ribbing","seam",grip_treads(1),None)]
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
    u=a.uv_layers.new(name="Honey Fold / directional longitudinal and cross weave UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="One soft T bridge in neutral state; neighboring mattresses never saved or exported."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        o=obj(name,g,[mats[k]],ids)
        if name.startswith("Integral"):o["real_drop_fin_beneath_two_shoulders"]=True
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print(ASSET,"BUILD COMPLETE",out,flush=True)
def at(Q,y):
    return cut(Q[1],float(y),1)
def Z(T,x):return line(T,float(x))
def X(T,z):return line(T[:,:,::-1],float(z))
def auth(g):
    V,F=g[:2];return V,triangles(V,F)
def proof(Q):
    core=Q["Integral_foam_T_bridge_and_actual_long_tapered_fin"];top=Q["Crowned_honey_flax_shaped_and_wrapped_top_sleeve"]
    seals=[Q[f"{side}_true_underwing_grip_track"] for side in ("Left","Right")]
    ribs=[Q[f"{side}_underside_local_grip_ribbing"] for side in ("Left","Right")]
    pipe=Q["Continuous_warm_sleeve_fold_piping"];steps=[]
    reach=[];rise=[];taper=[];contacts=[];bands=[];bows=[]
    witnessLeft=auth(stage(-408.2));witnessRight=auth(stage(408.2))
    Y=np.linspace(-941.7,946.2,53)
    for y in Y:
        A=at(core,y);T=at(top,y)
        assert len(A)>100 and len(T)>100 and len(at(pipe,y))>20
        # Thickest fin comprises genuinely enclosed material at all heights.
        R=[]
        for z in (-38.65,-28.55,-17.36,-8.38,-3.61):
            p=X(A,z)
            assert len(p)==2 and p[0]<0.<p[-1],(y,z,p)
            R.append(p[-1]-p[0])
        assert np.min(np.diff(R))>2.41,(y,R);taper.append(R)
        under=Z(A,.421);skin=Z(T,.421)
        assert len(under)==len(skin)==2 and under[0]<-39.65 and skin.max()<13.20 and under.max()>skin.min(),(y,under,skin)
        rise.append((under.min(),skin.max()))
        gap_left=at(witnessLeft,y);gap_right=at(witnessRight,y)
        for z in np.linspace(-36.72,-3.62,13):
            C=X(A,z);a=X(gap_left,z);b=X(gap_right,z)
            assert len(C)==len(a)==len(b)==2
            for nom in (28.,33.,40.):
                # Replace only staged mattress separation, not the product.
                shift=.5*(nom-33.)
                clear=(float(C.min()-(a.max()-shift)),float((b.min()+shift)-C.max()))
                assert min(clear)>1.72,(y,z,nom,clear)
                steps.append(clear)
        innerL=float(X(gap_left,-5.92).max());innerR=float(X(gap_right,-5.92).min())
        left,right=T[:,:,0].min(),T[:,:,0].max()
        assert innerL-left>87.4 and right-innerR>87.4,(y,left,right,innerL,innerR)
        reach.append((innerL-left,right-innerR))
        for j,sg in enumerate((-1,1)):
            G=at(seals[j],y)
            W=sg*(57.55+1.25*np.sin(y*.0045))+.53*np.sin(y*.0029)+.25*np.sin(y*.0098)
            for g in np.linspace(-7.21,7.31,19):
                rr=Z(G,W+g);cc=Z(A,W+g);u=Z(T,W+g)
                assert len(rr)==len(cc)==len(u)==2,(y,j,g,rr,cc,u)
                assert rr[0]<-.19 and rr[1]>cc[0]-.19 and u[0]<cc[1],(y,j,g,rr,cc,u)
                contacts.append((float(rr[0]),float(rr[1]-cc[0])))
            local=float(G[:,:,0].max()-G[:,:,0].min());bands.append(local)
            assert local>17.6,(y,j,local)
            for x in sg*np.linspace(85.4,109.15,13):
                a=Z(A,x);b=Z(T,x);assert len(a)==len(b)==2 and a[-1]>b[0] and b[-1]>a[-1]
                bows.append(float(b[-1]-a[-1]))
    steps=np.asarray(steps);reach=np.asarray(reach);tw=np.asarray(taper);rise=np.asarray(rise)
    V=np.concatenate([v for v,t in Q.values()])
    # Below-wing raised texture is true mesh, with verified join proximal to
    # the foam/web grip; representative ribs sit near the track's lower skin.
    gr=[]
    for j,sg in enumerate((-1,1)):
        for y in np.linspace(-891.,891.,69):
            yy=y+.122
            T=at(seals[j],yy);R=at(ribs[j],yy);assert len(R)>8 and len(T)>10
            W=sg*(57.55+1.25*np.sin(y*.0045))+.53*np.sin(y*.0029)+.25*np.sin(y*.0098)
            h=Z(T,W);a=Z(R,W)
            assert len(h)==len(a)==2 and h[0]>a[0] and a[-1]>h[0]-.20,(yy,j,h,a)
            gr.append(float(h[0]-a[0]))
    return dict(world_size_mm=np.ptp(V,axis=0).tolist(),real_join_fin_section_count=len(taper),
        actual_fin_width_mm_by_the_five_heights=tw.mean(axis=0).tolist(),
        below_wings_filling_depth_mm=[float(-rise[:,0].max()),float(-rise[:,0].min())],
        crown_height_on_virtual_mattress_plane_mm=[float(rise[:,1].min()),float(rise[:,1].max())],
        measured_shoulder_reach_on_each_virtual_top_mm=[float(reach.min()),float(reach.max())],
        virtual_two_mattress_separation_cases_mm=[28.,33.,40.],
        total_clearance_cross_sections=len(steps),smallest_virtual_clearance_per_side_mm=steps.min(axis=0).tolist(),
        underwing_real_grip_contact_sections=len(contacts),verified_grip_track_width_mm=[min(bands),max(bands)],
        fabric_overlap_checks=len(bows),real_underside_rib_section_count=len(gr),
        tread_protrusion_mm=[min(gr),max(gr)],scope="Digital scene geometry only; mattresses appear only in photographs.")

def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,_,_ in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==9,(len(mesh),len(D))
    Q={};A={}
    for o in mesh:
        n=o.name.split(".")[0];k=D[n];v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices],dtype=np.float64)*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        q=topology(v,f);r=normals(v,f);vol0=vol(v,f)
        assert q==r==0 and vol0>.08 and np.isfinite(v).all(),(n,q,r,vol0)
        assert o.data.uv_layers and len(o.data.materials)==1
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();tt=[tuple(p.vertices) for p in o.data.loop_triangles];P=v[np.asarray(tt)]
        else:P=triangles(v,f)
        Q[n]=(v,P);A[n]=dict(vertices=len(v),faces=len(f),non_two_incident_edges=q,reversed_local_edges=r,
            volume_mm3=vol0,dimensions_mm=np.ptp(v,axis=0).tolist(),material=k)
    assert set(Q)==set(D)
    result=dict(asset=ASSET,format=mode,objects=A,join_taper_bridge_fit_proof=proof(Q),blender=bpy.app.version_string)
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
    zero=-.045
    if view in ("underside","tread"):
        for o in parts:o.rotation_euler.x=math.pi
        zero=-.014
    if view in ("use","section"):
        z=(818.5 if view=="section" else 1054.)
        off=(1000.-z)*.65 if view=="section" else 0.
        p=woven("Stage only / truffle shadow mattress velour",(.151,.118,.094),.870,.25,"linen")
        q=woven("Stage only / stem grey mattress ticking",(.102,.134,.130),.87,.18,"linen")
        s0=woven("Stage only / natural shadow piping",(.143,.143,.099),.73,.14,"shirt")
        for j,x in enumerate((-408.2,408.2)):
            props.append(obj("Stage only / separated virtual mattress "+str(j+1),stage(x,z,view=="section"),[p if j==0 else q]))
            props.append(obj("Stage only / edge welt of mattress actor "+str(j+1),stage_piping(x,z,off),[s0]))
        zero=-.2395
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=15.,location=(0.,0.,zero))
    stage_m=bpy.data.materials.new("Stage only / walnut plum woven floor")
    stage_m.diffuse_color=(.027,.018,.022,1.);stage_m.use_nodes=True
    n=stage_m.node_tree.nodes;l=stage_m.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.030,.020,.025,1.);p.inputs["Roughness"].default_value=.889
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=806.;b.inputs["Strength"].default_value=.138;b.inputs["Distance"].default_value=.000109
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage_m)
    lamps=(
        ("Warm side rake runs along the flax seam",(.49,-.94,.51),106.,.32,.88,(1.,.945,.893)),
        ("Faint late sun rebound from back",(-.43,.65,.77),124.,.39,1.06,(1.,.863,.747)),
        ("Cool soft textile fill",(.63,.22,.47),22.,.46,.68,(.895,.935,1.)),
        ("Unobtrusive highlight grazing the end",(-.36,-1.39,.25),13.6,.30,.33,(1.,.899,.809)),
    )
    target=(0.,(-.711 if view in ("detail","section","tread") else -.060),.021)
    for name,(x,y,z),e,w,h,col in lamps:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,y,z);aim(o,target)
    w=bpy.data.worlds.new("Stage only / low warm saturated ambient rain");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.440,.357,.372,1.);p.inputs["Strength"].default_value=.10
    d=bpy.data.cameras.new("Honey Fold / cross section and low crown");d.type="ORTHO";d.clip_start=.002;d.clip_end=14.
    o=bpy.data.objects.new("Honey Fold / cross section and low crown",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(1.866,-1.461,1.057);aim(o,(0.,0.,.005));framed(o,parts,aspect)
    elif view=="use":
        o.location=(1.87,-1.66,1.13);aim(o,(0.,-.11,-.105));framed(o,parts+props,aspect)
    elif view=="detail":
        o.location=(.420,-1.421,.186);aim(o,(.003,-.973,-.003));d.ortho_scale=.453
    elif view=="underside":
        o.location=(1.591,-1.483,.981);aim(o,(0.,0.,.032));framed(o,parts,aspect)
    elif view=="section":
        o.location=(.469,-1.147,.217);aim(o,(0.,-.823,-.021));d.ortho_scale=.620
    else:
        o.location=(.417,-1.135,.186);aim(o,(.039,-.860,.012));d.ortho_scale=.311
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.62
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print(ASSET,"RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","use","underside","section","tread"),nargs="?")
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
