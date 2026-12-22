"""H251 Amber Step: standalone cascading wardrobe hanger chain.
Function references (no copied geometry or marks):
https://www.closetcomplete.com/products/magic-cascading-hangers
https://daybirch.com/products/space-saving-hangers-cascading-slots
Six selectable lower positions plus the first anchor link, physically interlocked
closed oval links and a broad open upper crook. Rack rail, apparel and ordinary
hangers are photography witnesses, not included in the asset. No load rating.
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

ASSET="H251";STEM="h251-amber-step-cascading-hanger-chain";M=.001;TAU=math.tau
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

N=7;A=10.10;H=11.20;LR=2.220;HR=3.060;RADIUS=21.23;OD=18.0
CROWN=np.asarray((0.,-15.0,37.0));RAIL=CROWN+np.asarray((0.,0.,.105))
CRADLE=10.7;LOW=-13.;Z_CONTACT=LOW-CRADLE+(HR+LR+.048)
PITCH=2.*(A+H)-2.*LR-.052
Z0=Z_CONTACT-(A+H)
MATS={
  "bronze":("Amber Step / brushed medium honey bronze",(.389,.235,.112),.385,.0,"brass"),
  "warm":("Amber Step / satin dark copper upper crook",(.353,.173,.089),.425,.0,"brass"),
}
def bez(a,n):
    P=np.asarray(a);s=np.arange(n)/n;u=1.-s;s=s[:,None];u=u[:,None]
    return u**3*P[0]+3*u*u*s*P[1]+3*u*s*s*P[2]+s**3*P[3]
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
def frame(k):
    return (np.asarray((1.,0.,0.)),np.asarray((0.,1.,0.))) if k%2==0 else (
        np.asarray((0.,1.,0.)),np.asarray((-1.,0.,0.)))
def zcenter(k):return Z0-float(k)*PITCH
def chain_link(k):
    a=np.linspace(0.,np.pi,138,endpoint=False);b=np.linspace(H,-H,101,endpoint=False)
    x=np.r_[A*np.cos(a),-A+0.*b,-A*np.cos(a),A+0.*b]
    z=np.r_[H+A*np.sin(a),b,-H-A*np.sin(a),-b]+zcenter(k)
    D,B=frame(k);P=x[:,None]*D+stack(0.*x,0.*x,z)
    # A quiet dressed seam in the middle of one straight leg, no pinched
    # load-bearing crown surfaces. All seven are the same welded link type.
    w=np.arange(len(P));d=np.minimum(abs(w-189),len(P)-abs(w-189))
    rad=LR*(1.+.012*np.exp(-(d/6.)**2))
    return pipe(P,B,rad,48,True)
def crook():
    a=np.linspace(0.,math.radians(182.),210,endpoint=False);b=np.linspace(np.pi,math.radians(395.),209)
    q=np.asarray((0.,math.cos(math.radians(182.)),math.sin(math.radians(182.))))
    t=np.asarray((0.,-q[2],q[1]));p=CROWN+RADIUS*q
    f=np.asarray((0.,-CRADLE,LOW));V=np.asarray((0.,-37.6,0.))
    S0=np.vstack((CROWN+stack(0.*a,RADIUS*np.cos(a),RADIUS*np.sin(a)),
       bez((p,p+14.2*t,V+np.asarray((0.,-.12,10.0)),V),102),
       bez((V,V+np.asarray((0.,.06,-14.6)),f+np.asarray((0.,0.,6.9)),f),101),
       stack(0.*b,CRADLE*np.cos(b),LOW+CRADLE*np.sin(b))))
    d=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(S0,axis=0),axis=1))];ds=np.minimum(d,d[-1]-d)
    R=HR*(.345+.655*np.sin(np.minimum(ds/2.9,1.)*np.pi/2.)**.65)
    return pipe(S0,(1.,0.,0.),R,56)
def design():
    yield "Upper_open_double_sided_wardrobe_crook","warm",crook(),None
    for k in range(N):yield f"Linked_welded_oval_{k+1:02d}","bronze",chain_link(k),None

def round_bar(center,ext,r):
    x=np.asarray((-ext,-ext,-ext+.55,-ext+1.7,ext-1.7,ext-.55,ext,ext))
    R=(.38*r,.86*r,.968*r,r,r,.968*r,.86*r,.38*r)
    a=np.arange(160)*TAU/160.;v=[];f=[]
    for xx,rr in zip(x,R):v.extend(stack(xx+0.*a,rr*np.cos(a),rr*np.sin(a)))
    n=len(a)
    for i in range(len(x)-1):f+=rows(i*n,(i+1)*n,n)
    f.extend((tuple(range(n)),tuple(range(len(v)-1,len(v)-1-n,-1))))
    v,f=data(v,f);return v+center,f,stack(v[:,0]/100.,v[:,2]/44.)
def witness_hook(k,x):
    # Usual hanger hook wires seat in the left/right interior shoulder of a
    # true link without occupying the adjoining cross-oriented vertical wire.
    u=np.linspace(-1.735,1.735,541);limit=zcenter(k)-H-np.sqrt((A-LR)**2-(x+u)**2)
    Z=float(np.max(limit+np.sqrt(np.maximum(0.,1.735**2-u*u))))-12.1+.077
    a=np.linspace(0.,math.radians(181.),138,endpoint=False)
    p=np.array((x,-12.1*math.cos(math.radians(1.)),Z-12.1*math.sin(math.radians(1.))))
    q=np.array((x,-28.9,Z-47.7))
    P=np.vstack((stack(x+0.*a,12.1*np.cos(a),Z+12.1*np.sin(a)),
                 bez((p,p+(0.,-1.7,-12.3),q+(0.,5.3,10.6),q),93),q))
    return pipe(P,(1.,0.,0.),1.735-(.62*np.exp(-(np.arange(len(P))/3.)**2)),40),q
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
    rng=np.random.default_rng(251+len(k))
    micro=.016*rng.standard_normal(U.shape)
    if k=="brass":
        p.inputs["Metallic"].default_value=.78;p.inputs["Coat Weight"].default_value=.092
        micro+=.037*np.cos(TAU*(U*116+V*3.))
    elif k=="alder" or k=="wood":
        phase=TAU*(U*32.+.13*np.sin(TAU*(V*1.72+U*.15)))
        micro+=.152*np.cos(phase)+.064*np.cos(phase*2.81)+.039*np.cos(TAU*(U*97.+V*6.))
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
    bump=d.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.148 if k in ("base","leaf","tpe","shirt") else .066
    bump.inputs["Distance"].default_value=.000105
    l.new(n0.outputs["Fac"],bump.inputs["Height"]);l.new(bump.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,materials,mids=None):
    v,f=g[:2]
    coordinates=g[2] if len(g)>2 else stack((v[:,0]+240.)/142.,(v[:,1]+404.)/191.)
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    for q in materials:a.materials.append(q)
    if mids is not None:a.polygons.foreach_set("material_index",mids)
    u=a.uv_layers.new(name="Amber Step / axial brushed metal UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Installed gravity-hung closed chain with separately modeled upper crook. Rail, garment hangers and apparel are presentation only."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        m=[mats[k]]
        o=obj(name,g,m,ids)
        if "Linked_welded" in name:o["construction"]="Individual two-way real interlocked oval, nominal round stock 4.44 mm."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H251 BUILD COMPLETE",out,flush=True)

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
    T=T[(T[:,:,axis].min(axis=1)<h)&(T[:,:,axis].max(axis=1)>h)]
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

def check(Q):
    names=[f"Linked_welded_oval_{i+1:02d}" for i in range(N)]
    V=[Q[n][0] for n in names];T=[Q[n][1] for n in names]
    C,TC=Q["Upper_open_double_sided_wardrobe_crook"]
    links=[];fits=[];roots=[];collisions=0;fixtures=0
    for k,(v,t) in enumerate(zip(V,T)):
        U=np.ptp(v,axis=0);i=k%2;j=1-i
        assert 24.59<U[i]<24.70 and 4.42<U[j]<4.53 and 46.98<U[2]<47.10,(k,U)
        z=zcenter(k);opening=cut(t,z+.067,2)
        if i==0:opening=opening[:,:,::-1]
        w=line(opening,.033)
        assert len(w)==4,(k,w)
        clear=w[2]-w[1];assert 15.71<clear<15.80,(k,clear,w)
        c=line(cut(t,.021,1),.029);assert len(c)==4,(k,c)
        roots.append(c)
        l=float(c[2]-c[1]);assert 38.10<l<38.24,(k,l,c)
        links.append(dict(link=k+1,width_mm=float(clear),height_mm=l,stock_mm=float(U[j])))
    n=len(T)
    for j in range(n-1):
        A=roots[j];B=roots[j+1]
        # Both cavities are traversed exactly once: a near-perfect projected
        # silhouette is insufficient to pass the locked two-plane condition.
        m=.5*(B[2]+B[3]);k=.5*(A[0]+A[1])
        assert A[1]+1.5<m<A[2]-1.5 and B[1]+1.5<k<B[2]-1.5,(j,m,k,A,B)
        gap=float(B[2]-A[1]);assert .035<gap<.082,(j,gap)
        fits.append(gap)
        z0=max(V[j][:,2].min(),V[j+1][:,2].min())
        z1=min(V[j][:,2].max(),V[j+1][:,2].max())
        for z in z0+(z1-z0)*(np.arange(35)+.323)/35.:
            S=cut(T[j],z,2);R=cut(T[j+1],z,2)
            assert len(S) and len(R) and not segment_cross(S,R),("actual triangle outlines collide",j,float(z))
            collisions+=1
    C0=line(cut(TC,.018,1),.021)
    a=C0[abs(C0-(LOW-CRADLE))<4.]
    assert len(a)==2,(C0,a)
    top=roots[0];g=float(top[2]-a[1])
    assert .032<g<.084,(g,top,a)
    assert .5*(a[0]+a[1])<float(top[2]) and .5*(a[0]+a[1])>float(top[1])
    z0=max(C[:,2].min(),V[0][:,2].min());z1=min(C[:,2].max(),V[0][:,2].max())
    for z in z0+(z1-z0)*(np.arange(39)+.377)/39.:
        S=cut(TC,z,2);R=cut(T[0],z,2)
        assert not segment_cross(S,R),("crook and first eye collide",float(z))
        collisions+=1
    rail_gaps=[]
    for x in (-2.493,-1.592,-.783,.022,.811,1.601,2.476):
        S=cut(TC,x,0)
        assert len(S)>70
        R=RAIL[1:]
        for y in np.linspace(36.,R[0],39):
            c=np.array((y,15.0))
            q=point_dist(S,c)-OD;assert q>.021,(x,y,c,q,"rod approach under crook")
            fixtures+=1
        for z in np.linspace(15.0,R[1],37):
            c=np.array((R[0],z))
            q=point_dist(S,c)-OD;assert q>.017,(x,z,c,q,"rail into installed crook")
            rail_gaps.append(q);fixtures+=1
    assert .024<min(rail_gaps)<.13,min(rail_gaps)
    witness=[]
    for i,x in ((0,-5.69),(2,5.69),(4,-5.69)):
        (v,f,uv),q=witness_hook(i,x);K=triangles(v,f);p=point_dist(cut(T[i],x,0),(0.,float(v[:,2].max())))
        C0=0;counts=0
        for xx in x+np.linspace(-1.644,1.634,19):
            S=cut(K,xx,0)
            for k,t in enumerate(T):
                Y=cut(t,xx,0)
                assert not segment_cross(S,Y),(i,k,float(xx),"installed usual hanger intersects chain")
                counts+=1
        zmax=float(v[:,2].max())
        c=line(cut(T[i],x,0),.028);assert len(c)==4,(i,x,c)
        gap=zmax-2.*1.735-float(c[1]);assert .02<gap<1.9,(i,x,gap,c)
        witness.append(dict(link=i+1,probe_count=counts,hook_wire_diameter_mm=3.47,
          datum_height_mm=float(q[2]),mounted_section_clearance_mm=gap))
    span=float(np.ptp(np.vstack([C]+V)[:,2]))
    assert 351.<span<355.,span
    return dict(assembled_length_mm=span,interlocked_links=len(links),link_apertures=links,
        free_clothes_hanger_seats=6,link_pitch_mm=PITCH,adjacent_link_radial_contact_gap_mm=fits,
        crook_contact_gap_mm=g,exact_disjoint_link_cross_sections=collisions,
        real_wardrobe_bar_diameter_mm=2.*OD,bar_installation_trajectory_probe_count=fixtures,
        installed_bar_minimum_clearance_mm=min(rail_gaps),demonstrated_independent_hanger_positions=witness)

def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,_,_ in design()};parts=[o for o in s.objects if o.type=="MESH"]
    assert len(parts)==len(D)==N+1
    Q={};I={}
    for o in parts:
        n=o.name.split(".")[0];k=D[n];v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        f=[tuple(z.vertices) for z in o.data.polygons]
        a=topology(v,f);b=normals(v,f);vv=vol(v,f)
        assert a==b==0 and vv>700. and np.isfinite(v).all(),(n,a,b,vv)
        assert o.data.uv_layers and len(o.data.materials)==1
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(z.vertices) for z in o.data.loop_triangles]
            T=v[np.asarray(t)]
        else:T=triangles(v,f)
        Q[n]=(v,T)
        I[n]=dict(vertices=len(v),faces=len(f),non_two_incident_edges=a,reversed_edges=b,volume_mm3=vv,
                  extents_mm=np.ptp(v,axis=0).tolist(),material=k)
    r=dict(asset=ASSET,format=mode,parts=I,actual_cascade=check(Q),blender=bpy.app.version_string)
    raw=json.dumps(r,indent=2,allow_nan=False);F=out/f"audit-{mode}.json"
    if not F.exists():F.write_text(raw+"\n",encoding="utf8")
    print("H251 AUDIT PASS",mode,raw,flush=True)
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



def garment_strip(q,ang,k):
    # Only a folded handkerchief on the stage hanger's side; it leaves the
    # ordinary coat hooks and the three relative height steps visible.
    p=np.asarray(q);S=np.empty((120,25,3));u=np.linspace(-1.,1.,120)[:,None];v=np.linspace(-1.,1.,25)[None,:]
    sa=math.sin(ang);ca=math.cos(ang)
    z=p[2]-57.-(v+1.)*36.+2.5*np.cos(u*5.2)+1.5*np.sin(v*5.+u*1.7)
    X=p[0]+ca*((32.+3.*v)*u+68.)
    Y=p[1]+sa*((32.+3.*v)*u+68.)-7.6-2.9*np.sin(u*7.+v*6.)
    S[:]=stack(X,Y,z)
    V=np.vstack((S.reshape((-1,3))+np.asarray((0.,-.55,0.)),S.reshape((-1,3))+np.asarray((0.,.55,0.))))
    f=[];nu,nv=S.shape[:2];N=nu*nv
    for a in range(nu-1):
        for b in range(nv-1):
            j=a*nv+b;q=(j,j+1,j+1+nv,j+nv)
            f.extend((q,tuple(N+x for x in q[::-1])))
    p0=[i for i in range(nv-1,-1,-1)]+[i*nv for i in range(1,nu)]+[
        (nu-1)*nv+i for i in range(1,nv)]+[i*nv+nv-1 for i in range(nu-2,0,-1)]
    f.extend((j,k,k+N,j+N) for j,k in zip(p0,p0[1:]+p0[:1]))
    V,F=data(V,f)
    return V,F,stack(V[:,0]/49.,V[:,2]/55.)
def scene_witness(view):
    ash=woven("Not exported / dark oak rail and pale jacket shoulders",(.194,.114,.065),.64,0.,"wood")
    dark=woven("Not exported / neutral warm supporting tube",(.085,.075,.064),.5,.0,"metal")
    bronze=woven("Not exported / contrasting waxed pewter hanger wire",(.224,.184,.147),.455,.0,"metal")
    cotton=woven("Not exported / slate sage folded fabric sample",(.105,.184,.150),.89,.20,"shirt")
    p=[obj("Studio only / actual installed clothing rod",round_bar(RAIL,182. if view=="use" else 93.,OD),[dark])]
    if view=="attachment":return p
    t=np.linspace(-1.,1.,232)
    for i,x,ang in ((0,-5.69,-.28),(2,5.69,.40),(4,-5.69,-.10)):
        G,q=witness_hook(i,x);p.append(obj("Studio only / ordinary hanger hook %02d"%(i+1),G,[bronze]))
        z=q[2]-1.8-37.6*abs(t)**1.05-5.1*abs(t)**3
        df=math.sin(ang);cf=math.cos(ang);D=stack(q[0]+cf*t*137.,q[1]+df*t*137.,z)
        p.append(obj("Studio only / curved shoulder of hanger %02d"%(i+1),pipe(D,(-df,cf,0.),4.6,42),[ash]))
        Y=D.copy();Y[:,2]=q[2]-46.4-2.2*np.cos(t*1.5)
        p.append(obj("Studio only / hanger lower crossbar %02d"%(i+1),pipe(Y,(-df,cf,0.),2.9,40),[ash]))
        if i==4:p.append(obj("Studio only / folded sage scarf on lowest hanger",garment_strip(q,ang,i),[cotton]))
    return p

def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"]
    W=scene_witness(view) if view in ("use","attachment") else []
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=3.4,location=(0.,.289,-.094),rotation=(math.pi/2.,0.,0.))
    stage=bpy.data.materials.new("Stage only / warm graphite paint")
    stage.diffuse_color=(.022,.019,.021,1.);stage.use_nodes=True
    n=stage.node_tree.nodes;l=stage.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.033,.021,.024,1.);p.inputs["Roughness"].default_value=.93
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=2300.;b.inputs["Strength"].default_value=.16;b.inputs["Distance"].default_value=.00010
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("High long amber window",(-.362,-.591,.238),52.3,.213,.463,(1.,.941,.844)),
        ("Low warm edge reflection",(.367,.072,-.108),26.7,.151,.424,(1.,.890,.787)),
        ("Muted frontal fill",(.175,-.316,.204),13.1,.148,.331,(.883,.938,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,0.,-.121))
    w=bpy.data.worlds.new("Stage only / dim muted return");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.415,.388,.401,1.)
    p.inputs["Strength"].default_value=.097
    d=bpy.data.cameras.new("Amber Step / cascading chain portrait");d.type="ORTHO";d.clip_start=.002;d.clip_end=6.
    o=bpy.data.objects.new("Amber Step / cascading chain portrait",d);s.collection.objects.link(o);s.camera=o
    if view=="hero":
        o.location=(.426,-.705,.189);aim(o,(0.,-.009,-.108));framed(o,parts,size)
    elif view=="back":
        o.location=(-.444,-.684,.122);aim(o,(0.,-.006,-.107));framed(o,parts,size)
    elif view in ("detail","attachment"):
        C=np.asarray((0.,-.013,.002));o.location=Vector(tuple(C+(.209,-.247,.087)))
        aim(o,C);d.ortho_scale=.183 if view=="detail" else .225
    elif view=="links":
        C=np.asarray((0.,.0,-.157));o.location=Vector(tuple(C+(.223,-.289,.12)))
        aim(o,C);d.ortho_scale=.217
    else:
        o.location=(.48,-.81,.191);aim(o,(0.,-.003,-.124));framed(o,parts+W,size)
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
    print("H251 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","links","use","attachment"),nargs="?")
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
