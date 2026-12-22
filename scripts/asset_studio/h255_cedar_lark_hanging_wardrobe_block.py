"""H255 Cedar Lark: wardrobe aromatic cedar block with threaded linen loop.
Functional references only; no retail shapes, physical performance, or marks copied:
https://redeckerbrushes.com/collections/laundry-clothing-care/products/premium-cedar-moth-repellent-collection-wood-blocks
https://doc.formadore.ee/kataloog/bosign/Bosign_product_catalogue_EU2022.pdf#page=37
One sculpted piece of red cedar, a real eased lacing eye, and a double-bored
rear cord keeper. The cotton braid and small terminal flares are editable.
The closet peg and fabric in the use view are photo-only. No efficacy claim.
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

ASSET="H255";STEM="h255_cedar_lark_hanging_wardrobe_block";M=.001;TAU=math.tau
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


EYE=40.34;R0=4.52;STRAND=1.77;CORD=1.114
MATS={
 "cedar":("Cedar Lark / raw warm violet red cedar grain",(.386,.174,.105),.592,.0,"cedar"),
 "linen":("Cedar Lark / warm slate woven linen suspension",(.151,.125,.099),.79,.20,"linen"),
 "keeper":("Cedar Lark / satin aged honey bronze lacing keeper",(.301,.186,.097),.419,.0,"brass"),
}
def grooves(x,z):
    span=S((25.4-abs(x))/12.6);G=np.zeros(np.broadcast(x,z).shape)
    for k,z0 in enumerate((-19.4,-32.6,-45.6)):
        warp=z0+.0124*x*x+.061*x+.43*np.sin(x/10.+k)
        G+=(1.18-.097*k)*np.exp(-((z-warp)/(2.52-.08*k))**2)*span
    return G
def cedar():
    a=np.arange(416)*TAU/416.
    x=(28.7+1.17*np.cos(a-.29)-2.14*np.sin(a)-.75*np.sin(a)**2)*np.cos(a)+.82*np.sin(a)**2-.34
    z=-.60+(61.7-.713*np.cos(a))*np.sin(a)
    Q=stack(x,z);c=np.asarray((0.,EYE));D=unit(Q-c)
    r=np.linalg.norm(Q-c,axis=1);Dout=unit(stack((x-.31)/(28.7**2),(z+.6)/(61.7**2)))
    n=len(Q);P=[];f=[]
    def put(X,y):P.append(stack(X[:,0],y+0.*x,X[:,1]))
    K=lambda r0:c+D*r0
    A=lambda d:Q-Dout*d
    def facey(X,sign,v):
        x,z=X[:,0],X[:,1]
        G=grooves(x,z)*(1. if sign<0 else .545)
        y=7.80-.325*S((abs(z)-45.)/17.)-.11*np.cos(z/24.1)+.155*np.sin(x/17.4+z/23.2)
        return sign*(y-G)
    front=[(-7.57,5.44),(-7.34,5.17),(-6.94,4.83),(-6.40,4.62),(-5.70,R0+.021),
           (-4.92,R0),(-3.30,R0),(-1.22,R0),(.92,R0),(2.89,R0),(4.88,R0),(5.76,R0+.032),
           (6.41,4.61),(6.97,4.89),(7.34,5.18),(7.54,5.44)]
    for y,w in front:put(K(w),y)
    U=K(5.44);W=A(2.64)
    p=np.r_[np.linspace(.024,.18,15),np.linspace(.191,.94,105),.962,.978,.993,1.]
    for u in p:
        X=U*(1.-u)+W*u
        desired=facey(X,1.,u);put(X,(1.-S(u/.074))*7.54+S(u/.074)*desired)
    for d,y in ((1.72,7.40),(.99,7.02),(.43,6.48),(.15,5.66),(0.,4.83),(0.,2.75),
                (0.,-.3),(0.,-2.83),(0.,-4.78),(.144,-5.59),(.44,-6.36),(.99,-6.99),(1.71,-7.47)):
        put(A(d),y)
    for u in p[::-1]:
        X=U*(1.-u)+W*u
        desired=facey(X,-1.,u);put(X,(1.-S(u/.074))*(-7.57)+S(u/.074)*desired)
    for i in range(len(P)):
        f+=rows(i*n,((i+1)%len(P))*n,n)
    V,F=data(np.vstack(P),f)
    return V,F,stack(V[:,0]/64.+.5,V[:,2]/126.+.5)

def keeper():
    v,f,u=perforated((-6.34,6.34),np.asarray((-STRAND,STRAND)),np.asarray((1.416,1.416)),3.73,2.29,3.26,1.02,.255)
    v=v+np.asarray((0.,11.93,EYE));return v,f,u

def rope_axis():
    b=np.array(((-STRAND,20.2,EYE),(-STRAND,11.0,EYE),(-STRAND,-5.,EYE),(-STRAND,-12.25,EYE),
          (-STRAND,-16.8,EYE),(-6.50,-15.0,54.0),(-7.82,-14.00,66.0),
          (-10.03,-12.10,82.0),(-18.30,-8.61,95.0),(-17.90,-8.08,108.5),
          (-17.68,-7.31,123.8),(-11.40,-7.21,143.0),(-.18,-7.16,143.70),
          (12.20,-7.48,144.48),(16.50,-8.08,128.0),(18.22,-8.84,110.0),
          (18.12,-9.00,93.7),(10.7,-11.3,82.0),(7.80,-12.80,67.0),
          (4.52,-15.40,50.0),(STRAND,-16.81,EYE),(STRAND,-12.39,EYE),
          (STRAND,-4.33,EYE),(STRAND,11.38,EYE),(STRAND,19.2,EYE)))
    def B(P,n):
        t=np.arange(n)[:,None]/n;u=1.-t
        return u**3*P[0]+3*u*u*t*P[1]+3*u*t*t*P[2]+t**3*P[3]
    return np.vstack([B(b[k:k+4],n) for k,n in zip(range(0,len(b)-1,3),(86,74,72,87,94,72,74,88))]+[b[-1:]])
def cord():
    P=rope_axis();s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    T=unit(np.gradient(P,axis=0));X=unit(np.cross(T,np.array((.875,.422,.229))));Z=unit(np.cross(T,X))
    a=np.arange(48)*TAU/48.;N=len(a)
    ds=np.minimum(s,s[-1]-s);tail=S((P[:,1]-15.86)/1.07)
    R=CORD*(1.+.036*np.sin(4.*a[None,:]-s[:,None]*2.38)+.014*np.cos(8.*a[None,:]+s[:,None]*6.2))
    R=R+.384*tail[:,None]*(.698+.302*S(ds/.69))[:,None]-.22*(1.-S(ds/.67))[:,None]
    V=P[:,None,:]+np.cos(a)[None,:,None]*X[:,None,:]*R[:,:,None]+np.sin(a)[None,:,None]*Z[:,None,:]*R[:,:,None]
    F=[]
    for i in range(len(P)-1):F+=rows(i*N,(i+1)*N,N)
    F.extend((tuple(range(N)),tuple(range(V.size//3-1,V.size//3-1-N,-1))))
    V,F=data(V.reshape((-1,3)),F)
    return V,F,stack(np.tile(a/TAU,len(P)),np.repeat(s/55.,N))
def design():
    yield "Cedar_carved_solid_with_true_lacing_eye","cedar",cedar(),None
    yield "Woven_cord_two_actual_passes_and_terminal_flares","linen",cord(),None
    yield "Rear_bronze_keeper_two_through_bores","keeper",keeper(),None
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
    u=a.uv_layers.new(name="Cedar Lark / growth rings, cord weave and burnished bronze UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Closed housing-free wardrobe cedar block with a true lacing passage and rear two-bore retainer."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        m=[mats[k]]
        o=obj(name,g,m,ids)
        if name.startswith("Cedar_"):o["construction"]="One cedar piece with mechanically relieved grooves and an eased lacing eye."
        if name.startswith("Woven_"):o["construction"]="One continuous cord with both bored wood and copper keeper fits."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H255 BUILD COMPLETE",out,flush=True)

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
class Columns:
    """Exact vertical support query over real triangles, with a 2D bin index."""
    def __init__(self,T,S):
        S=np.asarray(S,dtype=float);self.S=S
        P=T[:,0];U=T[:,1]-P;V=T[:,2]-P
        d=cross2(U[:,:2],V[:,:2]);g=abs(d)>1.e-10
        self.P=P[g];self.U=U[g];self.V=V[g];self.d=d[g]
        Q=T[g,:,:2]
        L=np.floor((Q.min(axis=1)-1.e-7)/S).astype(int);H=np.floor((Q.max(axis=1)+1.e-7)/S).astype(int)
        self.bins={}
        for k,(a,b) in enumerate(zip(L,H)):
            for i in range(a[0],b[0]+1):
                for j in range(a[1],b[1]+1):self.bins.setdefault((i,j),[]).append(k)
        self.bins={k:np.asarray(v,dtype=int) for k,v in self.bins.items()}
    def hits(self,xy,lo,hi):
        p=np.asarray(xy);key=tuple(np.floor(p/self.S).astype(int));i=self.bins.get(key)
        if i is None:return np.empty(0)
        a=self.P[i];u=self.U[i];v=self.V[i];D=self.d[i];x=p-a[:,:2]
        U=cross2(x,v[:,:2])/D;V=cross2(u[:,:2],x)/D
        Z=a[:,2]+U*u[:,2]+V*v[:,2]
        m=(U>=-2.e-8)&(V>=-2.e-8)&(U+V<=1.+2.e-8)&(Z>=lo)&(Z<=hi)
        return np.unique(np.round(Z[m],8))

def distance_segments(A,B):
    if segment_cross(A,B):return 0.
    P=B[:,0];D=B[:,1]-P;DS=np.sum(D*D,axis=1);best=1.e9
    for r in A.reshape((-1,2)):
        u=np.clip(np.sum((r-P)*D,axis=1)/DS,0.,1.)
        best=min(best,float(np.linalg.norm(r-(P+D*u[:,None]),axis=1).min()))
    P=A[:,0];D=A[:,1]-P;DS=np.sum(D*D,axis=1)
    for r in B.reshape((-1,2)):
        u=np.clip(np.sum((r-P)*D,axis=1)/DS,0.,1.)
        best=min(best,float(np.linalg.norm(r-(P+D*u[:,None]),axis=1).min()))
    return best

def peg():
    A=rope_axis();z=float(A[:,2].max())-CORD-3.48-.126
    v=[];f=[];a=np.arange(128)*TAU/128.
    for y,r in ((-23.1,2.79),(-22.85,3.38),(-22.34,3.49),(-21.9,3.52),(-19.9,3.52),
                (-14.3,3.48),(2.21,3.48),(16.75,3.59),(19.87,4.48),(22.3,4.7),(28.7,4.70)):
        v.extend(stack(r*np.cos(a),y+0.*a,z+r*np.sin(a)))
    n=len(a)
    for j in range(10):f+=rows(j*n,(j+1)*n,n)
    f.extend((tuple(range(n)),tuple(range(len(v)-1,len(v)-1-n,-1))))
    V,F=data(v,f);return V,F,stack(V[:,0]/12.+.5,V[:,1]/40.+.5)

def mechanics(Q):
    N=Q["Cedar_carved_solid_with_true_lacing_eye"];C=Q["Woven_cord_two_actual_passes_and_terminal_flares"]
    K=Q["Rear_bronze_keeper_two_through_bores"];VV=np.vstack((N[0],C[0],K[0]));dims=np.ptp(VV,axis=0)
    assert 56.9<dims[0]<59.0 and 36.2<dims[1]<41.2 and 206.3<dims[2]<208.9,dims
    T=N[1];S=C[1];B=K[1]
    bore=[];cord=[];n0=0;n1=0;stop_t=[]
    for y in np.linspace(-7.46,7.46,23)+.01711:
        P=cut(T,y,1);A=cut(S,y,1);c=np.asarray((0.,EYE))
        for a in (np.arange(73)+.417)*TAU/73.:
            d=np.array((np.cos(a),np.sin(a)));r=radial(P,c,d)
            assert r is not None and 4.495<r<5.444,(y,a,r)
            bore.append(float(r))
        assert not segment_cross(P,A),(y,"woven passes or rising loop intersect timber")
        for side in (-1,1):
            n=0
            for a in (np.arange(41)+.373)*TAU/41.:
                d=np.array((np.cos(a),np.sin(a)));p=np.asarray((side*STRAND,EYE));r=radial(A,p,d)
                assert r is not None and 1.03<r<1.18,(y,side,a,r)
                n+=1;u=float(np.linalg.norm(p-c+r*d));assert min(bore)-u>1.50,(y,side,a,u)
                cord.append(u)
            n0+=n
    keeper=[]
    for y in (8.813,9.97,10.71,11.33,12.76,13.92,14.92,15.107):
        P=cut(B,y,1);A=cut(S,y,1)
        assert len(P)>26 and len(A)>26
        for side in (-1,1):
            for a in (np.arange(37)+.357)*TAU/37.:
                d=np.array((np.cos(a),np.sin(a)));p=np.array((side*STRAND,EYE))
                h=radial(P,p,d);r=radial(A,p,d)
                assert h is not None and r is not None,(side,y,a,h,r)
                g=h-r
                assert .194<g<.579,(side,y,a,h,r,g)
                keeper.append(g);n1+=1
    # The rear terminal ends become wider than the keeper throats after
    # both cords exit the hardware. They cannot slip through in that pose.
    for y in (17.39,17.76,18.24):
        P=cut(S,y,1)
        for side in (-1,1):
            for a in (np.arange(29)+.421)*TAU/29.:
                d=np.array((np.cos(a),np.sin(a)));p=np.asarray((side*STRAND,EYE))
                rr=radial(P,p,d);assert rr is not None and 1.423<rr<1.576,(side,y,a,rr)
                stop_t.append(rr)
    kspan=float(np.ptp(K[0][:,0]));assert 12.67<kspan<12.69 and kspan>2.*min(bore)+3.58
    # Direct triangles measure the true sculpted front grooves, not color
    # bands. Reference samples straddle each groove away from neighbor flutes.
    CA=Columns(T[:,:,[0,2,1]],(3.3,2.65));flutes=[]
    for i,base in enumerate((-19.4,-32.6,-45.6)):
        z=[]
        for x in (-11.9,-7.2,-3.3,.31,4.25,8.12,12.1):
            c=base+.0124*x*x+.061*x+.43*np.sin(x/10.+i)
            h=CA.hits((x,c),-9.,9.);D=CA.hits((x,c-5.17),-9.,9.);U=CA.hits((x,c+5.18),-9.,9.)
            assert len(h)==len(D)==len(U)==2,(x,c,h,D,U)
            delta=float(h[0]-.5*(D[0]+U[0]))
            assert .53<delta<1.35,(i,x,c,delta,h,D,U)
            z.append(delta)
        flutes.append([min(z),max(z)])
    v,f,u=peg();P=triangles(v,f);g=[]
    for y in (-7.88,-7.62,-7.46,-7.22,-6.98,-6.74,-6.57):
        A=cut(S,y,1);W=cut(P,y,1)
        assert len(A)>15 and len(W)>15
        assert not segment_cross(A,W),(y,"normally seated cord versus stage peg")
        q=distance_segments(A,W);g.append(q)
    assert .035<min(g)<.34,(g,"peg under actual cord crest")
    # Hoop passage around the cabinet fixture plus clear rear keeper.
    return dict(model_overall_mm=dims.tolist(),actual_wood_eye_minimum_diameter_mm=2.*min(bore),
      eye_section_radius_probes=len(bore),two_real_cord_thread_probes=n0,
      equivalent_min_wood_eye_radial_slack_mm=min(bore)-max(cord),bronze_two_bore_probes=n1,
      keeper_radial_slack_mm=[min(keeper),max(keeper)],keeper_cannot_pass_axially_width_mm=kspan-2.*min(bore),
      real_terminal_flare_diameters_mm=[2.*min(stop_t),2.*max(stop_t)],
      front_sculpted_flute_depth_mm=flutes,photo_peg_wrapped_by_true_cord_min_clearance_mm=min(g))

def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    G={n:k for n,k,_,_ in design()};parts=[o for o in s.objects if o.type=="MESH"]
    assert len(parts)==len(G)==3;Q={};I={}
    for o in parts:
        n=o.name.split(".")[0];k=G[n]
        v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        a=topology(v,f);b=normals(v,f);vv=vol(v,f)
        assert a==b==0 and vv>25.0 and np.isfinite(v).all(),(n,a,b,vv)
        assert o.data.uv_layers and len(o.data.materials)==1
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(p.vertices) for p in o.data.loop_triangles];T0=v[np.asarray(t)]
        else:T0=triangles(v,f)
        Q[n]=(v,T0);I[n]=dict(vertices=len(v),faces=len(f),bad_edges=a,reversed_faces=b,volume_mm3=vv,
           extent_mm=np.ptp(v,axis=0).tolist(),finish=k)
    A=dict(asset=ASSET,format=mode,parts=I,actual_lacing_and_wood=mechanics(Q),blender=bpy.app.version_string)
    raw=json.dumps(A,indent=2,allow_nan=False);H=out/f"audit-{mode}.json"
    if not H.exists():H.write_text(raw+"\n",encoding="utf8")
    print("H255 AUDIT PASS",mode,raw,flush=True)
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




def side_cloth():
    # Unrelated garment edge in the closet demonstration. It never contacts
    # the cedar face and is excluded from both deliverable formats.
    u=np.linspace(-1.,1.,94)[:,None];v=np.linspace(-1.,1.,77)[None,:]
    X=72.+25.*u+2.7*np.sin(v*5.3)*u;Z=53.+89.*v+4.3*u
    Y=12.+2.51*np.cos(u*8.7+v*4.1)+4.30*np.sin(u*5.4-v*3.0)
    W=stack(X,Y,Z);m=W.shape[0]*W.shape[1];q=W.shape[1];n=W.shape[0]
    V=np.vstack(((W+np.asarray((0.,-.87,0.))).reshape((-1,3)),
                 (W+np.asarray((0.,.87,0.))).reshape((-1,3))))
    F=[]
    for i in range(n-1):
        for j in range(q-1):
            a=i*q+j;t=(a,a+1,a+q+1,a+q)
            F.extend((t,tuple(m+h for h in t[::-1])))
    P=list(range(q-1,-1,-1))+[i*q for i in range(1,n)]+[(n-1)*q+j for j in range(1,q)]+[i*q+q-1 for i in range(n-2,0,-1)]
    F.extend((a,b,b+m,a+m) for a,b in zip(P,P[1:]+P[:1]))
    v,f=data(V,F);return v,f,stack(v[:,0]/62.,v[:,2]/160.)
def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];witness=[]
    if view=="use":
        brass=woven("Stage only / warm satin wardrobe peg",(.264,.188,.114),.428,0.,"brass")
        linen=woven("Stage only / slate moss wool jacket kept beside cedar",(.091,.155,.134),.862,.21,"shirt")
        witness.append(obj("Stage only / actual cabinet peg",peg(),[brass]))
        witness.append(obj("Stage only / closet garment edge outboard of cedar",side_cloth(),[linen]))
    bpy.context.view_layer.update()
    yy=-.285 if view in ("back","thread") else (.0288 if view=="use" else .335)
    bpy.ops.mesh.primitive_plane_add(size=3.5,location=(0.,yy,.05),
          rotation=((-.5 if view in ("back","thread") else .5)*math.pi,0.,0.))
    stage=bpy.data.materials.new("Stage only / smoked brown wardrobe timber")
    stage.diffuse_color=(.022,.015,.018,1.);stage.use_nodes=True
    n=stage.node_tree.nodes;l=stage.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.031,.022,.020,1.);p.inputs["Roughness"].default_value=.923
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=1280.;b.inputs["Strength"].default_value=.121;b.inputs["Distance"].default_value=.000142
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    lights=(
        ("Grazing copper window",(-.156,-.142,.138),6.45,.079,.159,(1.,.916,.809)),
        ("Low pale heel light",(.135,-.099,-.022),3.33,.067,.130,(1.,.896,.795)),
        ("Soft plum fill",(.132,-.165,.176),1.69,.083,.147,(.883,.948,1.)),
        ("Small clear rim",(.097,.085,.158),2.42,.055,.108,(1.,.952,.859)),
    )
    R=-1. if view in ("back","thread") else 1.
    for name,(x,y,z),e,w,h,col in lights:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,R*y,z);aim(o,(0.,0.,.018))
    w=bpy.data.worlds.new("Stage only / quiet cedar closet environment");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.393,.369,.364,1.)
    p.inputs["Strength"].default_value=.082
    d=bpy.data.cameras.new("Cedar Lark / hanging closet portrait");d.type="ORTHO";d.clip_start=.001;d.clip_end=5.
    o=bpy.data.objects.new("Cedar Lark / hanging closet portrait",d);s.collection.objects.link(o);s.camera=o
    if view=="hero":
        o.location=(.129,-.349,.141);aim(o,(0.,-.008,.044));framed(o,parts,size)
    elif view=="back":
        o.location=(-.122,.329,.142);aim(o,(0.,.005,.039));framed(o,parts,size)
    elif view=="use":
        # Frame the real peg and the entire cedar piece; the soft fabric at
        # the far edge is context and may crop rather than shrink the product.
        o.location=(-.124,-.363,.146);aim(o,(.025,0.,.049));framed(o,parts+witness[:1],size)
    elif view=="thread":
        C=np.asarray((0.,.009,.042));o.location=Vector(tuple(C+(.063,.134,.033)));aim(o,C);d.ortho_scale=.080
    else:
        C=np.asarray((.002,-.006,-.025));o.location=Vector(tuple(C+(-.063,-.194,.047)));aim(o,C);d.ortho_scale=.114
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.60
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H255 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","use","thread"),nargs="?")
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
