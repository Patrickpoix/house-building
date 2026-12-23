"""H286 Meridian Bark, original on-book passport protective jacket.
Category references: https://assets.durable.eu/dam/media/20/20102/214319_PDS_DURABLE_en_GB.pdf
https://www.aspinaloflondon.com/products/heritage-passport-cover-in-conker-pebble
Two cover leaves captured in true sleeves, foldable central leather spine,
and retained in-place page turning. No card slots, zip or security claim.
Ordinary completely fictional paper booklet for photographs only.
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

ASSET="H286";STEM="h286_meridian_bark_booklet_passport_jacket";M=.001;TAU=math.tau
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


PIV=np.asarray((0.,0.,5.20));MIDDLE=math.radians(92.0);CLOSE=math.radians(171.)
HINGE_M="Half fold";HINGE_C="Full fold"
MATS={
 "bark":("Meridian Bark / toasted natural pebbled calf",(.314,.139,.065),.646,.137,"leather"),
 "inner":("Meridian Bark / muted dusky sage suede inside",(.144,.177,.113),.864,.339,"band"),
 "top":("Meridian Bark / rich cinnamon fine grain leaf keeper",(.263,.106,.060),.680,.20,"flap"),
 "edge":("Meridian Bark / espresso semi gloss edge paint",(.133,.056,.043),.585,.052,"welt"),
 "sew":("Meridian Bark / antique wheat fine saddle thread",(.527,.321,.163),.664,.197,"linen"),
 "ribbon":("Meridian Bark / amber rose grosgrain page marker",(.388,.147,.122),.718,.332,"band"),
 "stiff":("Meridian Bark / deep cocoa bedding of spine",(.118,.054,.043),.785,.127,"rubber"),
}
def turn(v,t):
    a=np.cos(t);b=np.sin(t)
    return (v-PIV)@np.array(((a,0.,-b),(0.,1.,0.),(b,0.,a)))+PIV
def center_bend(v,t):
    d=float(abs(v[:,0]).max())-.39;s=S((d-v[:,0])/(2.*d));a=np.cos(t*s);b=np.sin(t*s);x=v[:,0];z=v[:,2]-PIV[2]
    w=v.copy();w[:,0]=x*a+z*b;w[:,2]=PIV[2]-x*b+z*a
    return w
def g0(v,f):
    v,f=data(v,f);UV=stack((v[:,0]+.311*v[:,2])/54.3,(v[:,1]+.594*v[:,2])/69.12)
    return v,f,UV
def skin(W,L,R,cx,z0,z1,amt=1.):
    P=((.0,.56),(.13,.22),(.40,.03),(.65,0.),(.86,.19),(1.,.49))
    n=96;v=[];f=[]
    for j,(mix,d) in enumerate(P):
        a=round_rect(W-2*d,L-2*d,R-d,24)
        x=a[:,0]+cx;y=a[:,1]
        z=z0+(z1-z0)*mix+.074*amt*np.sin(y*.118+x*.14)+.100*amt*np.cos(y*.051-x*.076)
        v.extend(stack(x,y,z))
        if j:f+=rows((j-1)*n,j*n,n)
    f.extend((tuple(range(n)),tuple(range(len(v)-1,len(v)-n-1,-1))))
    return g0(v,f)
def lining(s):
    return skin(93.41,135.3,6.97,s*52.04,1.46,2.22,.47)
def cover(s):
    return skin(97.92,140.27,8.16,s*52.46,.15,1.87,.98)
def edge(s):
    return skin(97.92,140.28,8.16,s*52.46,.60,1.31,.83)
def sleeve(s):
    # Open at the inside end. Three independently solid edge channels hold
    # the outer edge, not a pocket over a second removable loose card.
    N=112;V=[];F=[]
    for i,(z0,d) in enumerate(((4.28,.47),(4.57,.18),(4.88,.05),(5.21,.29),(5.39,.60))):
        a=round_rect(57.21-2*d,131.23-2*d,6.24-d,n=28);y=a[:,1];u=a[:,0]
        x=69.4+u+2.65*np.exp(-((u+28.9)/5.8)**2)*np.exp(-((y-3.5)/22.5)**2)
        z=z0+.208*np.sin(y*.068+x*.040)+.093*np.cos(y*.087-x*.17)
        V.extend(stack(s*x,y,z))
        if i:F+=rows((i-1)*N,i*N,N)
    F.extend((tuple(range(N)),tuple(range(len(V)-1,len(V)-N-1,-1))))
    return g0(V,F)
def supports(s):
    a=[]
    for d in (-1,1):
        a.append(skin(56.02,4.24,1.63,s*69.69,2.0,4.81,.35)[:2])
        # Offset to the end of the book channel, not a floor obstruction.
        a[-1][0][:,1]+=d*64.49
    a.append(skin(3.76,128.08,1.62,s*95.96,1.84,4.96,.47)[:2])
    return g0(*concat(a))
def sleeve_crown(s):
    P=[]
    for y in np.linspace(-62.71,62.59,144):
        v=40.67+2.65*np.exp(-((y-3.5)/22.5)**2)
        z=4.96+.218*np.sin(y*.068+v*.040)+.104*np.cos(y*.087-v*.17)
        P.append((s*v,y,z,.319,.363))
    return tube(P,main=(0.,0.,1.),path_n=None,n=26)
def needle_path(w,l,r,xc,z,s,n):
    Q=round_rect(w,l,r,54)+np.array((xc,0.))
    pp=np.vstack((Q,Q[0]));d=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(pp,axis=0),axis=1))]
    W=[]
    for j,u in enumerate(np.linspace(0.,d[-1],n,endpoint=False)):
        x0=np.interp(u,d,pp[:,0])
        if x0<45.25 and w<60.:continue
        P=[]
        for e in (-.61,-.34,0.,.35,.65):
            x=np.interp((u+e)%d[-1],d,pp[:,0]);y=np.interp((u+e)%d[-1],d,pp[:,1])
            a=z+.087*np.sin(y*.087+x*.039)+.074*np.cos(y*.094-x*.16)+.085*np.cos(e*1.84)
            P.append((s*x,y,a,.132+.031*np.cos(e*1.79),.138))
        W.append(tube(P,main=(0.,0.,1.),n=13,path_n=0)[:2])
    return g0(*concat(W))
def hinge_skin(z0,z1,xx):
    nx=81;ny=36;F=[]
    U,V=np.meshgrid(np.linspace(-xx,xx,nx),np.linspace(-69.34,69.42,ny))
    X=U
    Y=V*np.clip(1.-.025*(1.-(abs(U)/xx)**2),0.,1.0)
    warp=.15*np.cos(U*.54)+.072*np.sin(V*.115+U*.095)
    b=stack(X,Y,z0+warp).reshape(-1,3);a=stack(X,Y,z1+warp).reshape(-1,3)
    L=len(b)
    for j in range(ny-1):
        for i in range(nx-1):
            z=i+j*nx;q=(z,z+1,z+nx+1,z+nx)
            F.append(q[::-1]);F.append(tuple(j+L for j in q))
    rim=list(range(nx))+[j*nx+nx-1 for j in range(1,ny)]+list(range(L-2,L-nx-1,-1))+[j*nx for j in range(ny-2,0,-1)]
    F.extend((u,v,v+L,u+L) for u,v in zip(rim,rim[1:]+rim[:1]))
    g=g0(np.concatenate((b,a)),F)
    return g,center_bend(g[0],MIDDLE),center_bend(g[0],CLOSE)
def ribbon():
    # Sewn at the head of the cover soft spine, with a small tail below.
    P=((-1.43,64.04,2.21,2.66,.27),(-1.63,57.84,2.59,2.67,.27),(-1.09,44.7,2.38,2.72,.26),
       (.79,21.41,2.39,2.82,.27),(1.39,-5.0,2.28,2.84,.27),(2.41,-33.1,2.17,2.74,.28),
       (3.89,-52.93,2.00,2.76,.29),(5.7,-69.94,1.58,2.71,.28),(6.15,-72.04,1.47,2.68,.22))
    return tube(P,main=(0.,0.,1.),path_n=158,n=32)
def label():
    return skin(26.34,10.26,4.91,-70.25,.04,.22,.45)
def design():
    A=lambda n,k,g,p=None,q=None:(n,k,g,p,q)
    d=[]
    for s,key in ((1,"Right"),(-1,"Left")):
        pre="Turn_" if s<0 else ""
        d.extend((A(pre+key+"_saddle_leather_book_jacket_leaf","bark",cover(s)),
          A(pre+key+"_open_gently_recessed_suede_inside","inner",lining(s)),
          A(pre+key+"_painted_true_outer_leaf_edge","edge",edge(s)),
          A(pre+key+"_true_book_cover_capturing_sleeve","top",sleeve(s)),
          A(pre+key+"_three_fused_sleeve_support_sides","inner",supports(s)),
          A(pre+key+"_rolled_actual_inner_pocket_lip","edge",sleeve_crown(s)),
          A(pre+key+"_actual_outer_border_lockstitches","sew",needle_path(92.4,134.51,6.71,52.46,1.95,s,124)),
          A(pre+key+"_three_sides_sleeve_stitching","sew",needle_path(49.45,125.75,5.48,69.4,5.23,s,109))))
    for z0,z1,xx,k,n in ((.37,1.48,10.18,"bark","Continuous_outer_bound_leather_spine"),(1.33,2.01,8.87,"stiff","Continuous_inside_suede_bend_spine")):
        g,m,c=hinge_skin(z0,z1,xx);d.append(A(n,k,g,m,c))
    d.append(A("Attached_narrow_grosgrain_page_marker","ribbon",ribbon()))
    d.append(A("Turn_Exterior_small_unlettered_indent_patch","bark",label()))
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
    u=a.uv_layers.new(name="Meridian Bark / directionally mapped original leather, textile and brass")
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


def axis(s):
    a=bpy.data.objects.new("Soft_book_spine_flip_axis_Y",None);s.collection.objects.link(a)
    a.empty_display_type="PLAIN_AXES";a.empty_display_size=.012;a.location=tuple(PIV*M)
    a.rotation_mode="XYZ";return a
def bend(s,a,t,parts):
    a.rotation_mode="XYZ";a.rotation_euler=(0.,t,0.)
    if t<=MIDDLE:
        m=t/MIDDLE;c=0.
    else:
        c=(t-MIDDLE)/(CLOSE-MIDDLE);m=1.-c
    for o in parts:
        if not o.name.startswith("Continuous_"):continue
        k=o.data.shape_keys.key_blocks;k.get(HINGE_M).value=m;k.get(HINGE_C).value=c
    bpy.context.view_layer.update()

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").exists():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False)
    s=empty();s["asset_id"]=ASSET
    s["pose"]="Open flat with two true in-use booklet cover sleeves. Spine uses two matched folds."
    a=axis(s)
    I={k:woven(*q) for k,q in MATS.items()}
    for n,k,g,p,q in design():
        o=obj(n,g,[I[k]])
        if n.startswith("Turn_"):
            o.parent=a;o.location=tuple(-PIV*M)
        if p is not None:
            o.shape_key_add(name="Basis",from_mix=False)
            for label,v in ((HINGE_M,p),(HINGE_C,q)):
                z=o.shape_key_add(name=label,from_mix=False);z.value=0.
                z.points.foreach_set("co",np.ascontiguousarray(v*M,dtype=np.float32).ravel())
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",export_apply=False,
      export_morph=True,export_morph_normal=False,export_yup=True,export_cameras=False,export_lights=False)
    print(ASSET,"BUILD COMPLETE",out,flush=True)

def sec(A,x,k):return cut(A[1],float(x),k)
def pair(a,detail):
    r=a[np.r_[True,np.diff(a)>.002]] if len(a) else a
    assert len(r)==2,(detail,r)
    return r
def fit(Q):
    recorded=[];top=[];anchors=[];bounds=[]
    for k,s in (("Left",-1),("Right",1)):
        n="Turn_" if s<0 else ""
        base=Q[f"{n}{k}_saddle_leather_book_jacket_leaf"]
        lining=Q[f"{n}{k}_open_gently_recessed_suede_inside"]
        S0=Q[f"{n}{k}_true_book_cover_capturing_sleeve"]
        ret=Q[f"{n}{k}_three_fused_sleeve_support_sides"]
        # Unlettered 88-ish mm wide slip-cover board with a real half mm+
        # working margin. The user's passport is not read or reproduced.
        cover,face=book_board(s),book_board(s)
        V,F=cover[:2];P0=(V,triangles(V,F))
        for x in s*np.linspace(45.29,89.31,37):
            D=sec(S0,x,0);F=sec(lining,x,0);A=sec(P0,x,0)
            for y in np.linspace(-58.61,58.34,36):
                d=pair(line(D,y),(s,x,y,"book leaf capture"));f=pair(line(F,y),(s,x,y,"lining surface"))
                q=pair(line(A,y),(s,x,y,"photo-only inserted jacket board"))
                h=q.min()-f.max();w=d.min()-q.max()
                assert .19<h<.72 and .52<w<1.7,(s,x,y,h,w,d,f,q)
                recorded.append(h);top.append(w)
            # Outside the long active ends the paper cannot protrude into this
            # permanent folded land. Test actual three-layer overlap there.
            for y in (-64.62,64.63):
                B=pair(line(sec(ret,x,0),y),(s,x,y,"three seam edges"))
                U=pair(line(D,y),(s,x,y,"sewn top"))
                J=pair(line(F,y),(s,x,y,"sewn bottom"))
                assert B[1]>.13+U[0] and B[0]<J[-1]+.11,(s,x,y,B,U,J)
                anchors.append(min(B[1]-U[0],J[-1]-B[0]))
        for y in np.linspace(-54.07,53.81,25):
            K=sec(ret,y,1);V=sec(P0,y,1);z=2.85
            k0=line(K[:,:,::-1],z);q0=line(V[:,:,::-1],z)
            assert len(k0)==len(q0)==2
            d=(k0.min()-q0.max()) if s>0 else (q0.min()-k0.max())
            assert 1.61<d<4.91,(s,y,k0,q0,d)
            bounds.append(d)
    return recorded,top,anchors,bounds
def verify_spine(Q,K,L):
    dual=[];folds=0
    for nm in ("Continuous_outer_bound_leather_spine","Continuous_inside_suede_bend_spine"):
        A=Q[nm];V=A[0];B=K[nm][0];C=L[nm][0]
        for i,v in enumerate((B,C)):
            t=(MIDDLE,CLOSE)[i]
            p=center_bend(V,t);err=np.linalg.norm(p-v,axis=1)
            assert float(err.max())<.017,(nm,i,float(err.max()))
        for t in np.linspace(0.,CLOSE,25):
            m=t/MIDDLE if t<=MIDDLE else 1.-(t-MIDDLE)/(CLOSE-MIDDLE)
            c=0. if t<=MIDDLE else (t-MIDDLE)/(CLOSE-MIDDLE)
            H=A[1]+(K[nm][1]-A[1])*m+(L[nm][1]-A[1])*c
            for y in (-44.316,-.6737,43.912):
                S0=cut(H,y,1)
                assert len(S0)>275 and not segment_cross(S0,S0),(nm,t,y,len(S0))
                folds+=1
        assert len(B)>3500 and len(C)>3500
        min_x=float(V[:,0].min());max_x=float(V[:,0].max())
        ll=V[:,0]<min_x+.09;rr=V[:,0]>max_x-.09
        for t,Z in ((MIDDLE,B),(CLOSE,C)):
            ep=np.linalg.norm(turn(V[ll],t)-Z[ll],axis=1)
            eo=np.linalg.norm(V[rr]-Z[rr],axis=1)
            assert ep.max()<.34 and eo.max()<.30,(nm,t,float(ep.max()),float(eo.max()))
            dual.append(dict(name=nm,half_or_closed_deg=math.degrees(t),vertex_witnesses=len(Z),
                far_side_pin_error_mm=float(ep.max()),fixed_side_pin_error_mm=float(eo.max())))
    # Measured center-region separation between retained right and left walls.
    g=Q["Right_true_book_cover_capturing_sleeve"];p=Q["Turn_Left_true_book_cover_capturing_sleeve"]
    F=[]
    xright=g[0][:,0].min();Zright=g[0][:,2].max()
    lateral=0;over=0
    for t in np.linspace(0.,CLOSE,49):
        V=turn(p[0],t);xmax=V[:,0].max()
        if xmax<xright:
            G=xright-xmax
            assert G>0.;F.append(float(G));lateral+=1
        else:
            # Exact extremum of each transformed face clipped to the right
            # sleeve X plane. Includes triangle edges between known vertices.
            A=turn(p[1],t);q=A[A[:,:,0].max(axis=1)>xright]
            roots=V[V[:,0]>=xright,2].tolist()
            for i,j in ((0,1),(1,2),(2,0)):
                u=q[:,i];v=q[:,j];ok=(u[:,0]<xright)!=(v[:,0]<xright);u=u[ok];v=v[ok]
                roots.extend((u[:,2]+(v[:,2]-u[:,2])*(xright-u[:,0])/(v[:,0]-u[:,0])).tolist())
            G=min(roots)-Zright;assert G>.84,(t,G)
            F.append(float(G));over+=1
    assert len(F)==49 and lateral>23 and over>12,(lateral,over)
    return dual,F,folds
def retained_page_proof(Q):
    A=Q["Turn_Left_true_book_cover_capturing_sleeve"]
    g=book_board(-1);P=(g[0],triangles(*g[:2]));N=[];motion=[]
    # Drive the actual base board, capture sleeve, and a free paper flap
    # through distinct, relative poses. Audit the retained cross-current
    # in the moved frame, not counts of arbitrary triangle vertices.
    for t in np.linspace(0.,math.radians(157),39):
        Z=[]
        for G0 in (A,P):
            T=turn(G0[1],t)-PIV
            c=np.cos(t);s=np.sin(t)
            TF=stack(T[:,:,0]*c-T[:,:,2]*s,T[:,:,1],T[:,:,0]*s+T[:,:,2]*c+PIV[2])
            Z.append(TF)
        for x in np.linspace(-87.63,-52.19,9):
            U=cut(Z[0],x,0);F=cut(Z[1],x,0)
            for y in np.linspace(-57.66,57.49,13):
                u=pair(line(U,y),(t,x,y,"moved sleeve"));f=pair(line(F,y),(t,x,y,"moved captive board"))
                gap=u.min()-f.max()
                assert .52<gap<1.59,(t,x,y,u,f,gap)
                N.append(gap)
        motion.append(float(np.linalg.norm(turn(P[0],t)-P[0],axis=1).max()))
    assert len(N)==4563 and motion[-1]>155.,(len(N),motion[-1])
    # Independent noncredential paper can turn visibly above the retained
    # board while its fixed counterpart does not need to leave either sleeve.
    v=bent_paper()[0];strip=v[(v[:,0]<-47.0)&(abs(v[:,1])<60.5)]
    assert len(strip)>48,len(strip)
    paths=[]
    for t in np.linspace(math.radians(69.),math.radians(118.),29):
        W=turn(strip,t);Z=turn(strip,math.radians(53.))
        delta=W[:,2]-Z[:,2]
        assert delta.min()>3.5,(t,float(delta.min()))
        paths.append(float(delta.min()))
    return N,motion,paths
def native(s,a,m):
    f=next(o for o in m if o.name.split(".")[0]=="Turn_Left_rolled_actual_inner_pocket_lip")
    def xyz():return np.asarray([tuple(f.matrix_world@p.co) for p in list(f.data.vertices)[::max(1,len(f.data.vertices)//64)]])*1000.
    q=xyz();E=[]
    for t in (MIDDLE,CLOSE):
        bend(s,a,t,m);v=xyz()
        E.extend(np.linalg.norm(v-turn(q,t),axis=1).tolist())
        for o in m:
            if not o.name.startswith("Continuous_"):continue
            k=o.data.shape_keys.key_blocks
            assert (k.get(HINGE_C).value if t>CLOSE-.002 else k.get(HINGE_M).value)>.999
    bend(s,a,0.,m)
    assert len(E)>90 and max(E)<.012 and np.linalg.norm(xyz()-q,axis=1).max()<.010,(len(E),max(E))
    return dict(actual_poses_verified=2,real_managed_pose_sample_count=len(E),editable_accuracy_mm=max(E))
def raw_glb(out,mode):
    if mode!="glb":return None
    import struct
    with (out/(STEM+".glb")).open("rb") as f:
        m,v,_=struct.unpack("<4sII",f.read(12));n,k=struct.unpack("<I4s",f.read(8))
        assert m==b"glTF" and v==2 and k==b"JSON"
        J=json.loads(f.read(n))
    morph=[h for h in J["meshes"] if any("targets" in t for t in h["primitives"])]
    assert len(morph)==2 and all(len(h["primitives"][0].get("targets",[]))==2 for h in morph)
    return dict(static_neutral_mesh=True,shape_edit_spines=len(morph),shape_edits_per_spine=2)

def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    E={n:(k,m is not None,p is not None) for n,k,g,m,p in design()};P=[o for o in s.objects if o.type=="MESH"]
    assert len(P)==len(E)==20,(len(P),len(E))
    a=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Soft_book_spine_flip_axis_Y")
    assert np.linalg.norm(np.asarray(tuple(a.matrix_world.translation))*1000.-PIV)<.005
    Q={};K={};L={};A={}
    for o in P:
        n=o.name.split(".")[0];k,b,c=E[n]
        v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices],dtype=np.float64)*1000.
        f=[tuple(p.vertices) for p in o.data.polygons];t=topology(v,f);r=normals(v,f);vv=vol(v,f)
        assert t==r==0 and vv>.073 and np.isfinite(v).all(),(n,t,r,vv)
        assert o.data.uv_layers and len(o.data.materials)==1,n
        if n.startswith("Turn_"):assert o.parent==a,n
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();I=np.asarray([tuple(a.vertices) for a in o.data.loop_triangles])
        else:I=np.asarray([(q[0],q[i],q[i+1]) for q in f for i in range(1,len(q)-1)])
        Q[n]=(v,v[I]);A[n]=dict(material=k,verts=len(v),faces=len(f),non_two_incident_edges=t,reversed=r,
             volume_mm3=vv,world_dimensions_mm=np.ptp(v,axis=0).tolist())
        for label,active,S0 in ((HINGE_M,b,K),(HINGE_C,c,L)):
            if active:
                B=o.data.shape_keys.key_blocks.get(label);assert B is not None and abs(float(B.value))<.0005
                u=np.asarray([tuple(o.matrix_world@p.co) for p in B.points],dtype=np.float64)*1000.
                S0[n]=(u,u[I])
    assert set(Q)==set(E)
    q,z,g,r=fit(Q);m,c,folds=verify_spine(Q,K,L);turns,travel,free=retained_page_proof(Q);v=native(s,a,P)
    result=dict(asset=ASSET,format=mode,objects=A,attached_booklet_jacket_proof=dict(
     dimensions_mm=np.ptp(np.concatenate([g[0] for g in Q.values()]),axis=0).tolist(),
     actual_two_leaf_in_sleeve_probes=len(q),clear_under_bound_cover_mm=[min(q),max(q)],
     clear_under_real_collar_mm=[min(z),max(z)],actual_retaining_edge_seam_sections=len(g),
     actual_cover_ends_minimum_space_mm=min(r),real_folded_clamp_interior_sweeps=len(c),
     real_cover_to_cover_min_spacing_mm=min(c),fastened_cover_pose_count=len(travel),true_retained_board_collar_checks=len(turns),
     actual_independent_page_clearance_poses=len(free),minimum_visible_free_sheet_displacement_mm=min(free),
     bent_spine_open_fold_noncrossing_physical_probes=folds,bent_spine_endpoint_and_mesh_morph_measurements=m,
     actual_portable_shapes=raw_glb(out,mode),editable_jacket_pose=v,
     scope="Unbranded passport jacket scale visualization. The illustrative blank booklet is not a credential, and is not exported."),blender=bpy.app.version_string)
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


def book_board(s):
    # Unlettered personal booklet cover witness only. No country, logo,
    # text, photograph, machine-readable content or other credential content.
    return slab(s*46.29,0.,87.66,124.42,3.13,2.57,3.32,.235)
def pages(s,j):
    H=4.74+.254*j
    P=slab(s*46.58,(j-4)*.034,86.68-.204*j,123.09-.119*j,2.78,H,H+.215,.078,-.018)
    q=P[0].copy()
    q[:,2]+=.81*np.exp(-((q[:,0]-s*6.3)/8.93)**2)
    return G(q,P[1])
def bent_paper():
    P=slab(-46.33,-.26,86.81,123.1,3.48,6.98,7.20,.082,.028)
    v=P[0].copy()
    v[:,2]+=1.08*np.exp(-((v[:,0]+5.8)/9.7)**2)+1.24*np.sin(.0171*(v[:,0]+94.1))
    return G(v,P[1])
def page_edge(s):
    p=[]
    for k in (-1,1):
        d=[(s*x,k*(59.43+.34*np.cos(x*.039)),6.759,.112,.091) for x in np.linspace(9.69,54.84,127)]
        p.append(tube(d,main=(0.,0.,1.),path_n=None,n=10)[:2])
    return g0(*concat(p))
def books(actors,a,view):
    p=woven("Photo only / plum unprinted booklet card covers",(.172,.062,.087),.832,.090,"shirt")
    q=woven("Photo only / unprinted oat bamboo paper leaves",(.708,.589,.377),.809,.053,"paper")
    k=woven("Photo only / warm pale paper margin mark",(.517,.411,.261),.769,.078,"paper")
    for s in (-1,1):
        z=obj("Photo only / retained unlettered booklet leaf "+str(s),book_board(s),[p]);actors.append(z)
        if s<0:z.parent=a;z.location=tuple(-PIV*M)
        for i in range(7):
            o=obj("Photo only / free folded white page "+str((s,i)),pages(s,i),[q]);actors.append(o)
            if s<0:o.parent=a;o.location=tuple(-PIV*M)
        m=obj("Photo only / neutral page ruling trim "+str(s),page_edge(s),[k]);actors.append(m)
        if s<0:m.parent=a;m.location=tuple(-PIV*M)
    if view=="turn":
        o=obj("Photo only / separate lifted sheet on independent book pivot",bent_paper(),[q]);actors.append(o)
        b=bpy.data.objects.new("Photo only / real free book page turn",None);bpy.context.scene.collection.objects.link(b)
        b.location=(0.,0.,PIV[2]*M);b.rotation_mode="XYZ";b.rotation_euler=(0.,math.radians(73.14),0.)
        o.parent=b;o.location=tuple(-PIV*M)

def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];props=[]
    a=next(o for o in s.objects if o.type=="EMPTY" and o.name.split(".")[0]=="Soft_book_spine_flip_axis_Y")
    if view in ("hero","back"):bend(s,a,CLOSE,parts)
    elif view in ("use","turn"):
        bend(s,a,math.radians(29.) if view=="use" else math.radians(58.0),parts);books(props,a,view)
    else:bend(s,a,0.,parts)
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=3.,location=(0.,0.,-.00046))
    m=bpy.data.materials.new("Photo-only / warm cocoa aubergine canvas");m.use_nodes=True
    n=m.node_tree.nodes;l=m.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.036,.024,.029,1.);p.inputs["Roughness"].default_value=.899
    t=n.new("ShaderNodeTexNoise");f=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    t.inputs["Scale"].default_value=788.;f.inputs["Strength"].default_value=.164;f.inputs["Distance"].default_value=.000113
    l.new(c.outputs["Object"],t.inputs["Vector"]);l.new(t.outputs["Fac"],f.inputs["Height"])
    l.new(f.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(m)
    for name,where,e,w,h,col in (
        ("Wide warm oat window grazing leather grain",(-.208,-.184,.172),19.6,.121,.193,(1.,.912,.825)),
        ("Narrow warm chestnut rim light",(.201,.183,.181),20.9,.063,.159,(1.,.879,.735)),
        ("Small cooler folded linen edge",(.116,-.092,.190),5.9,.111,.107,(.894,.948,1.)),
        ("Faint desk warmth",(-.157,.121,.139),4.3,.123,.145,(1.,.879,.741))):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=where;aim(o,(.026,.001,.019))
    w=bpy.data.worlds.new("Photo only / dark earth reflected fill");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.362,.303,.281,1.);p.inputs["Strength"].default_value=.113
    d=bpy.data.cameras.new("Meridian Bark / clean jacket and book turning views");d.type="ORTHO";d.clip_start=.001;d.clip_end=4.
    o=bpy.data.objects.new("Meridian Bark / cover and opening",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(.185,-.203,.228);aim(o,(.046,.004,.007));framed(o,parts,aspect)
    elif view=="open":
        o.location=(-.139,-.227,.256);aim(o,(.004,.006,.009));framed(o,parts,aspect)
    elif view=="use":
        o.location=(.163,-.222,.219);aim(o,(.019,-.005,.028));framed(o,parts+props,aspect)
    elif view=="turn":
        o.location=(.159,-.174,.168);aim(o,(.014,.005,.037));framed(o,parts+props,aspect)
    elif view=="back":
        o.location=(-.106,.173,.179);aim(o,(.050,.0,.015));framed(o,parts,aspect)
    else:
        o.location=(.149,-.095,.121);aim(o,(.048,-.022,.016));d.ortho_scale=.092
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.56
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print(ASSET,"RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","open","use","turn","back"),nargs="?")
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
