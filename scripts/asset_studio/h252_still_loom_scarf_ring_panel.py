"""H252 Still Loom: wall-offset solid walnut scarf pass-through panel.
Functional references only, without copied industrial designs or marks:
https://idesignhome.com/collections/closet-organization/products/24970-axis-scarf-holder-chrome
https://www.lynkinc.com/product/144122/
A solid rounded panel has five continuously eased through-rings and space
behind for threading without crushing silk against the wall. Two saddles
and visible mounting details belong to the asset; dark wall and draped
textiles are photographic witnesses only.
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

ASSET="H252";STEM="h252_still_loom_scarf_ring_panel";M=.001;TAU=math.tau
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

XS=np.array((-184.,-92.,0.,92.,184.));RS=np.array((25.8,29.4,33.2,30.2,25.8))
FACE=8.80;WALL=69.80;CM=np.array((-167.,167.));ZC=49.0
MATS={
    "wood":("Still Loom / hand-oiled warm figured walnut",(.260,.128,.063),.548,.0,"wood"),
    "brass":("Still Loom / honey-aged solid brass saddle stock",(.347,.224,.114),.423,.0,"brass"),
    "metal":("Still Loom / umber-brushed screw and escutcheon",(.214,.152,.110),.446,.0,"metal"),
    "edge":("Still Loom / quiet dark graphite cushion",(.082,.058,.044),.712,.0,"edge"),
}

def outline(x0,x1,z,r,left,right):
    u=[];n=[]
    def line(a,b,norm,k,first=False,last=True):
        p=np.linspace(a,b,k);p=p[0 if first else 1:None if last else -1]
        u.extend(p);n.extend([norm]*len(p))
    def arc(x,y,a,b,k,last=True):
        t=np.linspace(a,b,k)[1:None if last else -1]
        p=stack(np.cos(t),np.sin(t));n.extend(p);u.extend(p*r+np.asarray((x,y)))
    a=x0+(r if left else 0.);b=x1-(r if right else 0.)
    line((a,-z),(b,-z),(0.,-1.),65,True)
    if right:
        arc(b,-z+r,-np.pi/2.,0.,37);line((x1,-z+r),(x1,z-r),(1.,0.),70)
        arc(b,z-r,0.,np.pi/2.,37)
    else:
        line((x1,-z),(x1,z),(0.,0.),89);n[-1]=(0.,1.)
    line((b,z),(a,z),(0.,1.),65)
    if left:
        arc(a,z-r,np.pi/2.,np.pi,37);line((x0,z-r),(x0,-z+r),(-1.,0.),70)
        arc(a,-z+r,np.pi,1.5*np.pi,37,False)
    else:
        line((x0,z),(x0,-z),(0.,0.),89,False,False)
    return np.asarray(u),np.asarray(n)

def perforated(bounds,centers,radii,h,r,face,edge,lip):
    # One welded closed skin. Cell borders are only temporary constructions;
    # no internal walls or coincident face strips are retained.
    v=[];f=[];db={}
    L=lambda ys:face*ys
    edges=[bounds[0]]+[float(.5*(a+b)) for a,b in zip(centers,centers[1:])]+[bounds[1]]
    for k,(cx,rp) in enumerate(zip(centers,radii)):
        x0=edges[k];x1=edges[k+1];left=k==0;right=k==len(centers)-1
        Q,N=outline(x0,x1,h,r,left,right)
        axis=unit(Q-np.asarray((cx,0.)))
        seam0=abs(Q[:,0]-x0)<1.e-7 if not left else np.zeros(len(Q),bool)
        seam1=abs(Q[:,0]-x1)<1.e-7 if not right else np.zeros(len(Q),bool)
        inner=lambda d:np.array((cx,0.))+axis*(rp+d)
        outer=lambda d:Q-N*d
        P=[(-face,inner(lip)),(L(-.979),inner(.73*lip)),(L(-.937),inner(.511*lip)),
           (L(-.87),inner(.242*lip)),(L(-.777),inner(.082*lip)),(L(-.651),inner(0.)),
           (L(-.36),inner(0.)),(L(-.091),inner(0.)),(L(.224),inner(0.)),(L(.512),inner(0.)),
           (L(.651),inner(0.)),(L(.777),inner(.082*lip)),(L(.87),inner(.242*lip)),(L(.937),inner(.511*lip)),
           (L(.979),inner(.73*lip)),(face,inner(lip))]
        B=[(face,inner(lip)*(1.-u)+u*outer(edge)) for u in (.16,.38,.61,.82,.94)]
        E=[(face,outer(edge)),(L(.972),outer(edge*.67)),(L(.919),outer(edge*.37)),
           (L(.837),outer(edge*.15)),(L(.731),outer(0.)),(L(.313),outer(0.)),(L(-.313),outer(0.)),
           (L(-.731),outer(0.)),(L(-.837),outer(edge*.15)),(L(-.919),outer(edge*.37)),
           (L(-.972),outer(edge*.67)),(-face,outer(edge))]
        F=[(-face,inner(lip)*(1.-u)+u*outer(edge)) for u in (.94,.82,.61,.38,.16)]
        G=P+B+E+F;tab=[]
        for y,w in G:
            nn=[]
            for x,z in w:
                a=(round(float(x),8),round(float(y),8),round(float(z),8))
                if a not in db:db[a]=len(v);v.append((x,y,z))
                nn.append(db[a])
            tab.append(nn)
        m=len(Q);start=len(P)+len(B)
        for j in range(len(tab)):
            a=tab[j];b=tab[(j+1)%len(tab)]
            for i in range(m):
                t=(i+1)%m
                if start<=j<start+len(E)-1 and ((seam0[i] and seam0[t]) or (seam1[i] and seam1[t])):continue
                f.append((a[i],b[i],b[t],a[t]))
    V,F=data(v,f);return V,F,stack(V[:,2]/122.+.5,V[:,0]/311.+.5)

def ay(prof,x,z,N=132,loop=False):
    a=np.arange(N)*TAU/N;v=[];f=[]
    for y,rx,rz,t in prof:v.extend(stack(x+rx*np.cos(a),y+0.*a,z+t+rz*np.sin(a)))
    n=len(a)
    for j in range(len(prof) if loop else len(prof)-1):f+=rows(j*n,((j+1)%len(prof))*n,n)
    if not loop:f.extend((tuple(range(n)),tuple(range(len(v)-1,len(v)-1-n,-1))))
    v,f=data(v,f);return v,f,stack(np.tile(a/TAU,len(prof)),np.repeat(v[::n,1]/29.,n))
def screw(x,z):
    D=((60.12,1.90),(60.12,3.72),(60.37,4.28),(60.94,4.42),(61.48,4.30),(62.05,3.94),
       (62.66,3.53),(63.48,3.03),(64.18,2.76),(68.59,2.76),(70.90,2.68),(71.82,2.35),
       (72.40,2.13))
    return ay([(y,r,r,0.) for y,r in D],x,z,96)
def design():
    yield "Solid_walnut_panel_five_true_eased_rings","wood",perforated((-232.,232.),XS,RS,69.6,24.6,FACE,3.62,3.27),None
    PP=((8.75,12.5,7.6,0.),(9.13,13.2,8.1,0.),(10.10,14.30,8.46,0.),(11.47,14.9,8.68,0.),
        (13.62,14.91,8.68,0.),(17.2,13.35,8.08,.23),(29.1,10.72,7.54,.72),
        (41.68,9.85,7.58,1.52),(52.09,10.85,8.1,2.82),(60.29,12.50,8.92,3.22),
        (62.9,13.31,9.8,3.22),(63.55,12.74,9.13,3.2))
    for j,tag in ((-1,"Left"),(1,"Right")):
        x=j*167.
        yield tag+"_Machined_offset_support_saddle","brass",ay(PP,x,ZC,144),None
        v,f,u=perforated((-26.5,26.5),np.asarray((-15.10,15.10)),np.asarray((3.24,3.24)),
                           13.7,8.20,3.45,.98,1.29)
        v,f=data(v[:,[2,1,0]]+np.asarray((x,66.14,ZC+3.0)),f)
        yield tag+"_Bored_wall_escutcheon","brass",(v,f,u),None
        for sig,label in ((-1,"lower"),(1,"upper")):
            yield tag+"_Fastener_"+label,"metal",screw(x,ZC+3.0+15.10*sig),None
        # Small low edge gasket meets the wall without occupying any cloth port.
        PP0=((8.7,5.52,4.94,0.),(9.2,6.89,6.81,0.),(11.9,7.52,7.03,0.),(15.3,8.4,7.03,0.),
         (32.3,7.73,6.45,0.),(51.0,7.50,6.27,0.),(64.2,8.3,7.24,0.),(67.95,8.9,7.52,0.),
         (69.53,8.3,6.82,0.))
        yield tag+"_Lower_soft_wall_bumper","edge",ay(PP0,x,-47.82,108),None

def textile(k,phase=0.):
    # A single continuous folded scarf doubled through one physical throat.
    R=float(RS[k]);x=float(XS[k]);delta=9.0*phase
    C=np.asarray(((-18.,-56.,-238.+delta),(-15.,-46.,-155.),(-10.,-33.,-88.),(-4.,-28.,-R-17.),
        (-4.,-24.,-R-2.),(-4.,-13.,-R+6.),(-4.,-5.,-R+7.),
        (-4.,7.,-R+6.),(-4.,21.,-R+7.),(-1.,29.,-R+10.),
        (4.,34.,-R+13.),(5.,30.,-R+19.),(6.,21.,-R+23.),
        (7.,10.,-R+22.),(7.,-1.,-R+20.),(8.,-14.,-R+18.),
        (12.,-25.,-R+12.),(22.,-46.,-R-4.),(16.,-51.,-R-51.),
        (13.,-55.,-R-99.),(19.,-55.,-R-136.),(24.,-49.,-R-190.+.5*delta)))
    def B(P,n):
        a=np.arange(n)[:,None]/n;u=1.-a
        return u**3*P[0]+3*u*u*a*P[1]+3*u*a*a*P[2]+a**3*P[3]
    P=np.vstack([B(C[i:i+4],81) for i in range(0,len(C)-1,3)]+[C[-1:]])+np.asarray((x,0.,0.))
    s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];u=s/s[-1]
    T=unit(np.gradient(P,axis=0));d=np.asarray((1.,0.,0.))
    X=unit(d-T*T[:,0,None]);Z=unit(np.cross(T,X));N=41
    q=np.linspace(-1.,1.,N)
    pocket=(abs(P[:,1])<20.)&(P[:,2]>-R-15.)
    w=np.where(pocket,9.20,9.20+(20.0+1.8*phase)*S((abs(P[:,1])-20.)/20.))
    w*=.94+.06*np.cos(u*TAU*2.4+phase)
    gather=.76*np.cos(q[None,:]*TAU*1.72+u[:,None]*TAU*.74+phase)+.68*np.sin(q[None,:]*TAU*2.79-u[:,None]*TAU*.89)
    gather*=np.where(pocket,.90,2.96)[:,None]*(.68+.32*np.abs(q)[None,:]**.65)
    V=P[:,None,:]+X[:,None,:]*q[None,:,None]*w[:,None,None]+Z[:,None,:]*gather[:,:,None]
    V[:,:,2]+=(1.2*np.sin(q*3.2+phase)+1.6*q[None,:])*((1.-S(u*24.))+S((u-.962)*27.))[:,None]
    n=len(P)*N;th=.36
    A=np.vstack(((V+th*Z[:,None,:]).reshape((-1,3)),(V-th*Z[:,None,:]).reshape((-1,3))))
    f=[]
    for i in range(len(P)-1):
        for j in range(N-1):
            a=i*N+j;b=(a,a+1,a+N+1,a+N)
            f.extend((b,tuple(n+k for k in b[::-1])))
    J=list(range(N-1,-1,-1))+[i*N for i in range(1,len(P))]+[(len(P)-1)*N+j for j in range(1,N)]+[i*N+N-1 for i in range(len(P)-2,0,-1)]
    f.extend((a,b,b+n,a+n) for a,b in zip(J,J[1:]+J[:1]))
    V,F=data(A,f)
    uv=stack(np.tile(q*.5+.5,len(P)*2),np.tile(np.repeat(s/252.,N),2))
    return V,F,uv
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
    rng=np.random.default_rng(252+len(k))
    micro=.016*rng.standard_normal(U.shape)
    if k=="brass":
        p.inputs["Metallic"].default_value=.78;p.inputs["Coat Weight"].default_value=.092
        micro+=.037*np.cos(TAU*(U*116+V*3.))
    elif k=="alder" or k=="wood":
        phase=TAU*(U*32.+.13*np.sin(TAU*(V*1.72+U*.15)))
        micro+=.152*np.cos(phase)+.064*np.cos(phase*2.81)+.039*np.cos(TAU*(U*97.+V*6.))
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
    u=a.uv_layers.new(name="Still Loom / linear walnut grain and satin UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Polished five-port walnut scarf panel with offset hardware. Wall and threaded fabrics are stage only."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        m=[mats[k]]
        o=obj(name,g,m,ids)
        if "walnut_panel" in name:o["construction"]="One closed timber mesh with five continuous finished through-bores."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H252 BUILD COMPLETE",out,flush=True)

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

def audit_fit(Q):
    N=Q["Solid_walnut_panel_five_true_eased_rings"];v,T=N
    wide=np.ptp(v,axis=0);assert 463.97<wide[0]<464.03 and 17.59<wide[1]<17.61 and 139.17<wide[2]<139.23,wide
    Y=(-8.733,-8.416,-7.552,-6.750,-4.77,-2.44,.011,2.92,5.49,6.67,7.52,8.44,8.728)
    secs={y:cut(T,y,1) for y in Y}
    ports=[];measure=0
    for k,(x,r) in enumerate(zip(XS,RS)):
        Q2=np.array((x,0.));record=[]
        for y,q in secs.items():
            s=[]
            for t in (np.arange(83)+.364)*TAU/83.:
                b=np.asarray((np.cos(t),np.sin(t)));p=radial(q,Q2,b)
                assert p is not None and r-.055<p<r+3.34,(k,y,float(t),p,r)
                if abs(y)<5.56:assert abs(p-r)<.058,(k,y,float(t),p,r,"circular through-wall must retain full size")
                s.append(float(p));measure+=1
            record.append((y,min(s),max(s)))
        h=.5*(record[0][1]+record[-1][1])-record[6][1]
        assert 2.64<h<3.10,(k,h,record[0],record[-1])
        ports.append(dict(port=k+1,center_mm=float(x),minimum_throat_diameter_mm=2.*min(q[1] for q in record),
          front_wood_radius_relief_mm=record[0][1]-record[6][1],rear_wood_radius_relief_mm=record[-1][1]-record[6][1]))
    gates=[];offset=[];cloth_checks=[];nears=[]
    for tag,j in (("Left",-1),("Right",1)):
        P=Q[tag+"_Bored_wall_escutcheon"];S=Q[tag+"_Machined_offset_support_saddle"];B=Q[tag+"_Lower_soft_wall_bumper"]
        g=float(WALL-P[0][:,1].max());b=float(WALL-B[0][:,1].max())
        assert .18<g<.24 and .24<b<.30,(tag,g,b)
        assert abs(S[0][:,1].min()-FACE)<.095 and .72<S[0][:,1].max()-P[0][:,1].min()<.99
        assert S[0][:,2].min()>40.2 and B[0][:,2].max()<-40.1
        offset.append(dict(wall_face_relief_mm=g,soft_foot_preload_relief_mm=b))
        for sig,label in ((-1,"lower"),(1,"upper")):
            F=Q[tag+"_Fastener_"+label]
            C=np.array((j*167.,ZC+3.+15.10*sig))
            for y in (63.97,64.62,66.05,67.83,68.88):
                gates+=gaps(cut(P[1],y,1),cut(F[1],y,1),C,41,.30,1.31,"functional mounting plate screw bore",(tag,label,y))
    for k,p in ((0,-.8),(2,.0),(4,1.)):
        A,F,uv=textile(k,p);X=triangles(A,F);c=np.array((XS[k],0.))
        zcut=0;clear=[]
        for y in np.linspace(-8.75,8.75,27)+.0091:
            V=cut(T,y,1);W=cut(X,y,1)
            assert len(W)>23,(k,float(y),len(W),"scarf must pass through in both directions")
            # With both runs clear, the genuine projected outline cannot cross
            # the timber at any sampled through-depth.
            assert not segment_cross(V,W),(k,float(y),"woven witness punctures panel")
            m=np.max(np.linalg.norm(W.reshape((-1,2))-c,axis=1))
            assert m<RS[k]-1.35,(k,float(y),m,RS[k])
            h=RS[k]-m
            clear.append(float(h));zcut+=1
        wall_clear=float(WALL-A[:,1].max())
        assert min(clear)>1.35 and 25.<wall_clear<WALL,(k,min(clear),wall_clear)
        cloth_checks.append(dict(port=k+1,plane_collision_tests=zcut,minimum_throat_clearance_mm=min(clear),
            cloth_depth_behind_front_face_mm=float(A[:,1].max()+FACE),remaining_wall_clearance_mm=wall_clear))
        # Brush neither the offset brace nor the rear wall. Those lie behind
        # and above/below the true path, not inside the throat.
        for n in (name for name in Q if "_Machined_" in name or "_Lower_" in name):
            U,B=Q[n]
            for y in (10.01,15.01,19.3,24.42,28.54,31.11,33.72):
                assert not segment_cross(cut(X,y,1),cut(B,y,1)),(k,n,float(y),"silk behind panel brushed support")
                nears.append(y)
    behind=WALL-FACE
    assert 60.97<behind<61.03
    return dict(panel_mm=wide.tolist(),five_through_ring_apertures=ports,exact_bore_radius_probes=measure,
        separated_mounts=offset,wall_offset_clearance_mm=behind,real_mount_fastener_probes=len(gates),
        fastener_radial_clearance_mm=[min(gates),max(gates)],cloth_route_audit=cloth_checks,
        independent_rear_support_clearance_planes=len(nears))

def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,_,_ in design()}
    Q={};parts=[o for o in s.objects if o.type=="MESH"]
    assert len(parts)==len(D)==11
    info={}
    for o in parts:
        n=o.name.split(".")[0];k=D[n];v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        a=topology(v,f);b=normals(v,f);vv=vol(v,f)
        assert a==b==0 and vv>80.0 and np.isfinite(v).all(),(n,a,b,vv)
        assert o.data.uv_layers and len(o.data.materials)==1
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(z.vertices) for z in o.data.loop_triangles];T=v[np.asarray(t)]
        else:T=triangles(v,f)
        Q[n]=(v,T);info[n]=dict(vertices=len(v),faces=len(f),non_two_incident_edges=a,reversed_edges=b,
                volume_mm3=vv,extents_mm=np.ptp(v,axis=0).tolist(),material=k)
    r=dict(asset=ASSET,format=mode,parts=info,through_rings_and_cloth=audit_fit(Q),blender=bpy.app.version_string)
    raw=json.dumps(r,indent=2,allow_nan=False);F=out/f"audit-{mode}.json"
    if not F.exists():F.write_text(raw+"\n",encoding="utf8")
    print("H252 AUDIT PASS",mode,raw,flush=True)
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
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];props=[]
    if view=="use":
        picks=((0,-.8,"muted copper",(.334,.111,.081)),(2,.0,"deep petrol sage",(.099,.211,.176)),
               (4,1.,"warm cloudy flax",(.422,.306,.193)))
        for k,g,n,c in picks:
            w=woven("Stage only / silky "+n,c,.51,.38,"silk")
            props.append(obj("Stage only / double-fed folded textile "+n,textile(k,g),[w]))
    bpy.context.view_layer.update()
    yy=(-.409 if view=="back" else (WALL*.001 if view=="use" else .417))
    bpy.ops.mesh.primitive_plane_add(size=4.,location=(0.,yy,-.112),
         rotation=((-.5 if view=="back" else .5)*math.pi,0.,0.))
    stage=bpy.data.materials.new("Stage only / charcoal cocoa plaster")
    stage.diffuse_color=(.022,.017,.021,1.);stage.use_nodes=True
    n=stage.node_tree.nodes;l=stage.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.032,.021,.026,1.);p.inputs["Roughness"].default_value=.915
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=800.;b.inputs["Strength"].default_value=.17;b.inputs["Distance"].default_value=.00023
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    lights=(
        ("Large raking warm window",(-.438,-.368,.270),45.5,.205,.448,(1.,.921,.821)),
        ("Cognac round aperture return",(.353,-.128,.137),19.3,.130,.311,(1.,.885,.783)),
        ("Cool modest silk fill",(.040,-.265,-.285),8.6,.144,.277,(.891,.952,1.)),
        ("Narrow edge behind apron",(.277,.193,.178),12.8,.102,.306,(1.,.921,.809)),
    )
    for name,(x,y,z),e,w,h,col in lights:
        if view=="back":y=-y
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,y,z);aim(o,(0.,.010,-.022))
    w=bpy.data.worlds.new("Stage only / dim gallery room");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.412,.369,.398,1.)
    p.inputs["Strength"].default_value=.105
    d=bpy.data.cameras.new("Still Loom / warm walnut wall portrait");d.type="ORTHO";d.clip_start=.004;d.clip_end=8.
    o=bpy.data.objects.new("Still Loom / warm walnut wall portrait",d);s.collection.objects.link(o);s.camera=o
    if view=="hero":
        o.location=(.355,-.647,.177);aim(o,(0.,.013,.007));framed(o,parts,size)
    elif view=="back":
        o.location=(-.445,.560,.192);aim(o,(0.,.031,.014));framed(o,parts,size)
    elif view=="use":
        o.location=(.227,-.681,.176);aim(o,(0.,-.013,-.087));framed(o,parts+props,size)
    elif view=="depth":
        C=np.array((.178,.024,.025));o.location=Vector(tuple(C+(.228,.116,.100)))
        aim(o,C);d.ortho_scale=.236
    else:
        C=np.array((-.091,-.009,.002));o.location=Vector(tuple(C+(-.135,-.253,.087)))
        aim(o,C);d.ortho_scale=.192
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.51
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H252 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","use","depth"),nargs="?")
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
