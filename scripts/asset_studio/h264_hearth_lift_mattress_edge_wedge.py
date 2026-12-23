"""H264 Hearth Lift: original hand grip mattress-edge lifting wedge.
Product purpose references, not vendor replica or product performance advice:
https://www.ausbedmadeez.com/product-page/bed-made-ez
https://fvaulity.com/products/bed-sheet-and-mattress-organizer
Rounded insertion nose, broad continuous lift surface, two padded contact
rails, true through-grip and a decomposed local mattress proof slice. Only
the lifting wedge is delivered; the platform and mattress in use are stage
props. No load rating, safety, injury-prevention or real fit claim.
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

ASSET="H264";STEM="h264_hearth_lift_mattress_edge_wedge";M=.001;TAU=math.tau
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




MATS={
 "main":("Hearth Lift / golden biscuit speckled warm molded body",(.359,.215,.131),.613,.0,"stone"),
 "rail":("Hearth Lift / softened warm flint contact rail",(.151,.112,.077),.741,.0,"rubber"),
 "foot":("Hearth Lift / dark warm slate protective underside",(.079,.056,.048),.781,.0,"base"),
 "heel":("Hearth Lift / sage walnut low-key grip insert",(.183,.206,.138),.743,.0,"tpe"),
}
N=236;HY=110.9
KY=(-142.,-138.,-129.,-115.,-98.,-73.,-47.,-21.,4.,30.,55.,77.,94.,109.,126.,146.,153.)
KZ=(5.23,5.76,6.89,9.74,14.22,20.58,27.76,34.83,41.78,48.79,55.93,61.56,64.17,
    65.97,66.68,66.83,66.81)
def ztop(y,x):
    x,y=np.broadcast_arrays(x,y)
    c=.23*S((y+125.)/42.)*(1.-S((y-112.)/24.))
    return cubic(y,KY,KZ)+c*(1.-(x/78.3)**2)
def edge_bevel(y):return .70+.91*S((y+139.9)/24.3)
def outside(a):
    x=np.sign(np.cos(a))*abs(np.cos(a))**.615
    ys=np.sign(np.sin(a))*abs(np.sin(a))**.675
    y=4.81+146.74*ys
    w=72.77*(.906+.094*S((y+131.)/215.))
    x=x*w*(1.+.0084*np.cos(3.*a+.48)*S((y+143.)/46.))*(1.+.043*S((y-82.)/31.)*(1.-S((y-125.)/27.)))
    y+=.76*np.cos(2.*a+.12)*S((y+130.)/32.)
    return stack(x,y)
def ap(D,rx,ry,n=3.18):
    R=(abs(D[:,0]/rx)**n+abs(D[:,1]/ry)**n)**(-1./n)
    return np.array((0.,HY))+D*R[:,None]
def lifter():
    a=np.arange(N)*TAU/N;O=outside(a);D=unit(O-np.array((0.,HY)));C=np.array((0.,6.))
    A=ap(D,47.31,16.59)
    V=[];F=[]
    # Open inner wall and spread a continuous smoothly eased top deck outward.
    def layer(P,z):V.extend(stack(P[:,0],P[:,1],z+0.*P[:,0]))
    def spt(x,y,n=3.18,dz=0.):
        H=ap(D,x,y,n)
        layer(H,ztop(H[:,1],H[:,0])+dz)
    spt(43.41,13.00,dz=-4.93);spt(43.57,13.12,dz=-4.37)
    spt(44.04,13.55,dz=-3.52);spt(44.83,14.27,dz=-2.31);spt(46.04,15.43,dz=-1.09)
    spt(46.84,16.19,dz=-.42);spt(47.31,16.59,dz=-.112)
    for g in np.r_[np.linspace(.012,.939,84),.958,.977,.989,1.]:
        P=A*(1.-g)+O*g
        dz=edge_bevel(P[:,1])*S((g-.924)/.076)
        layer(P,ztop(P[:,1],P[:,0])-dz)
    # Sidewall to rounded bottom. The part of the tapered nose already
    # rounded on the top retains material above the base at all stations.
    for t in (.087,.196,.382,.556,.718,.838,.927,.971,.995):
        r=(O-C)*(1.-.0189*S((t-.76)/.24))+C
        z=(ztop(O[:,1],O[:,0])-edge_bevel(O[:,1]))*(1.-t)+(1.62+.92*np.sin(np.pi*t))*t
        layer(r,z)
    B=ap(D,46.14,15.60);O2=(O-C)*.9811+C
    for g in np.r_[1.,.991,.978,.953,np.linspace(.928,.025,38),.0]:
        P=(1.-g)*B+g*O2
        layer(P,1.47+.192*S((g-.957)/.043)+.13*S(g/.032))
    for z,x,y in ((1.61,45.59,15.10),(1.98,44.89,14.68),(2.57,44.22,14.09),
                   (3.34,43.69,13.64),(4.47,43.49,13.39),(6.11,43.41,13.27),
                   (9.,43.34,13.11),(13.,43.24,12.96),(18.,43.19,12.89),(25.,43.18,12.81),
                   (32.,43.21,12.79),(39.,43.16,12.76),(45.,43.12,12.73),
                   (51.,43.19,12.80),(56.,43.23,12.89),(59.5,43.33,12.96)):
        layer(ap(D,x,y),z)
    for i in range(len(V)//N):F+=rows(i*N,((i+1)%(len(V)//N))*N,N)
    v,f=data(V,F);uv=stack((v[:,0]+74.)/148.,(v[:,1]+143.)/296.)
    return v,f,uv
def smoothcurve(P,N1):
    q=np.asarray(P,float);y=q[:,0]
    Y=np.unique(np.r_[y,np.linspace(y[0],y[-1],N1)+0.])
    return np.stack([cubic(Y,y,q[:,i]) for i in range(q.shape[1])],axis=-1)
def loft(P,x0,center,N0=116,expo=(.75,.54),n=145,bexp=None):
    A=np.arange(N0)*TAU/N0
    p=np.sign(np.cos(A))*abs(np.cos(A))**expo[0];sn=np.sin(A)
    q=np.sign(sn)*abs(sn)**(expo[1] if bexp is None else np.where(sn<0.,bexp,expo[1]))
    V=[];F=[]
    for y,x,z in smoothcurve(P,n):
        X=x0+x*p
        Z=center(y,X)+z*q
        V.extend(stack(X,y+0.*X,Z))
    for i in range(len(V)//N0-1):F+=rows(i*N0,(i+1)*N0,N0)
    F.extend((tuple(range(N0)),tuple(range(len(V)-1,len(V)-1-N0,-1))))
    v,f=data(V,F)
    return v,f,stack(np.tile((p+1.)*.5,len(V)//N0),(v[:,1]+145.)/91.)
def upper_pad(s):
    P=((-112.3,2.40,.43),(-110.,4.31,.71),(-106.84,6.21,.88),(-101.22,7.79,.974),
     (-91.7,8.85,1.),(-68.12,9.18,1.),(-44.21,9.33,1.),(-16.4,9.36,1.),
     (15.52,9.39,1.),(40.65,9.34,1.),(53.12,9.26,1.),(72.67,9.01,1.),
     (78.72,8.07,.97),(80.24,6.75,.914),(82.48,4.52,.727),(83.17,2.41,.521))
    return loft(P,s*31.24,lambda y,x:ztop(y,x)+.68,N0=132)
def foot(s):
    P=((-110.43,2.05,.54),(-109.25,4.72,.76),(-106.52,6.42,.93),(-101.09,7.02,1.0),
       (-86.6,7.75,1.01),(-45.9,8.12,1.02),(-26.12,8.36,1.02),(27.49,8.36,1.02),
       (58.48,8.38,1.02),(81.42,8.14,1.017),(94.56,7.92,1.004),(106.67,7.37,.994),
       (111.02,6.41,.965),(114.12,4.97,.89),(116.59,3.11,.719),(117.79,1.3,.529))
    return loft(P,s*41.28,lambda y,x:1.02+np.zeros_like(x),N0=124,expo=(.70,.31))
def rear_grip():
    P=((128.23,10.72,.42),(128.86,16.14,.86),(130.19,21.54,1.19),(132.73,25.29,1.27),
       (135.68,26.18,1.25),(138.41,25.52,1.21),(141.23,23.06,1.19),
       (143.31,20.05,1.05),(144.29,16.1,.86),(144.84,11.94,.61),(145.02,7.23,.481))
    return loft(P,0.,lambda y,x:ztop(y,x)+.47,N0=136,n=110)
def sample():
    P=((-66.4,27.04,6.35),(-64.39,50.0,11.89),(-58.13,58.,15.09),(-43.6,59.99,16.),
       (-27.48,60.8,16.2),(-9.11,61.,16.3),(11.11,61.08,16.33),(27.83,60.82,16.24),
       (40.21,60.11,16.17),(49.63,58.8,15.7),(55.28,54.21,13.32),(57.92,34.1,7.21))
    def height(y,x):
        h=cubic(y,[d[0] for d in P],[d[2] for d in P])
        return ztop(y,x)+1.782+h
    return loft(P,0.,height,N0=156,expo=(.44,.48),n=154,bexp=.095)
def platform():
    P=((-160.,89.26,5.71),(-159.28,94.95,7.21),(-157.4,97.14,8.39),(-153.83,98.3,8.42),
       (-51.42,98.8,8.48),(2.41,98.95,8.48),(90.11,98.64,8.40),(148.7,98.22,8.42),
       (152.42,97.39,8.32),(154.11,93.03,7.09),(155.41,83.25,5.11))
    return loft(P,0.,lambda y,x:-cubic(y,[d[0] for d in P],[d[2] for d in P]),N0=144,expo=(.34,.25),n=92)
def design():
    yield "Main_continuous_biscuit_moulding_true_rear_grip","main",lifter(),None
    yield "Top_left_nonmarring_broad_lift_rail","rail",upper_pad(-1.),None
    yield "Top_right_nonmarring_broad_lift_rail","rail",upper_pad(1.),None
    yield "Base_left_soft_platform_contact_runner","foot",foot(-1.),None
    yield "Base_right_soft_platform_contact_runner","foot",foot(1.),None
    yield "Rear_stippled_grip_reveal_strip","heel",rear_grip(),None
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
    u=a.uv_layers.new(name="Hearth Lift / tapered lift ramp, molded grip and padded support UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="One mattress-edge lifting wedge at rest, no furnishings or presentation props in exports."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        o=obj(name,g,[mats[k]],ids)
        if name.startswith('Main_'):o['assembly']='A continuous tapered shell with an eased and genuinely open rear grip.'
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H264 BUILD COMPLETE",out,flush=True)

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



def check(Q):
    V=lambda n:Q[n][0];T=lambda n:Q[n][1]
    SHELL="Molded_rigid_U_trough_true_rounded_open_shell";P=T(SHELL);A=V(SHELL)
    size=np.ptp(A,axis=0)
    assert 111.0<size[0]<120.9 and 219.2<size[1]<222.2 and 56.4<size[2]<68.7,size
    th=[];spans=[]
    for y in (-102.14,-86.48,-75.59,-52.08,-38.31,-23.89,-5.49,11.64,26.07,
              40.11,57.68,69.83,83.16,98.23,106.20):
        q=cut(P,y,1)
        a=line(q,.0131)
        assert len(a)==2,(y,a,"one open channel at centre, not two sheets or solid plug")
        d=float(a[1]-a[0]);assert 2.912<d<3.42,(y,d,a)
        th.append(d)
        z=float(a[1]+(.56*conf(y)[1]))
        b=line(q[:,:,::-1],z)
        assert len(b)==4,(y,z,b)
        w=float(b[2]-b[1]);assert 48.1<w<101.5,(y,w,z,b)
        spans.append(w)
    allCord=[];allHandles=[];allCaps=[];scene=[]
    for si,n in ((-1,"Left"),(1,"Right")):
        R=T(n+"_Continuous_braided_rope");C=V(n+"_Continuous_braided_rope")
        U=T(n+"_Molded_true_rope_eyelet");H=T(n+"_Built_up_foam_handle_through_bore")
        S=T(n+"_Anchor_terminal_true_bored_stop");E=T(n+"_Cushion_grip_terminal_retainer")
        x=si*ANCHX;g=si*GRIPX
        b0=[];b1=[];caps=[]
        for y in (-93.811,-92.329,-91.173,-89.567,-88.319,-87.774,-87.239):
            q=cut(R,y,1);a=cut(U,y,1)
            b0+=gaps(a,q,np.asarray((x,ANCHZ)),47,1.72,2.46,"true pull-cord eyelet",(n,y))
            hoop=cut(P,y,1);assert not segment_cross(q,hoop),(n,y,"cord interferes with hard shell")
        for y in (-522.831,-516.547,-492.157,-471.31,-448.49,-441.231,-439.112):
            q=cut(R,y,1);s=cut(H,y,1)
            b1+=gaps(s,q,np.asarray((g,GRIPZ)),47,.358,.875,"cushion handle slip", (n,y))
        for y in (-86.133,-84.73,-83.733,-83.241):
            q=cut(R,y,1);a=cut(S,y,1)
            caps+=gaps(a,q,np.asarray((x,ANCHZ)),39,.146,.569,"anchored cord stopper pocket",(n,y))
        # Intentional rounded cord terminal is narrower than the loaded core.
        # Audit this dead-end relief separately from the working cylindrical fit.
        y0=-82.679
        soft_end=gaps(cut(S,y0,1),cut(R,y0,1),np.asarray((x,ANCHZ)),39,.491,.877,"rounded inner dead-end relief",(n,y0))
        for y in (-525.113,-526.829,-528.587,-530.389):
            q=cut(R,y,1);a=cut(E,y,1)
            caps+=gaps(a,q,np.asarray((g,GRIPZ)),39,.137,.64,"terminal plug true core passage",(n,y))
        r=V(n+"_Anchor_terminal_true_bored_stop");d=V(n+"_Molded_true_rope_eyelet")
        axial_gap=float(r[:,1].min()-d[:,1].max())
        assert .072<axial_gap<.128 and np.ptp(r[:,0])>11.5,(n,axial_gap,np.ptp(r[:,0]))
        R=rope_axis(si);length=float(np.linalg.norm(np.diff(R,axis=0),axis=1).sum())
        assert 520.<length<750.,(n,length)
        scene.append(dict(side=n,braid_path_length_mm=length,stop_seat_axial_relief_mm=axial_gap,
                          clear_eye_probe_count=len(b0),true_handle_bore_probe_count=len(b1),real_stop_pocket_probe_count=len(caps),
                          rounded_terminal_relief_mm=[min(soft_end),max(soft_end)]))
        allCord.extend(b0);allHandles.extend(b1);allCaps.extend(caps)
    padp=V("Inlaid_non_slip_underbody_sock_traction_pad")
    assert padp[:,2].min()<-.031 and np.ptp(padp[:,0])>34.5 and np.ptp(padp[:,1])>37.0,(padp[:,2].min(),np.ptp(padp,axis=0))
    v,f,u=gauge();G=triangles(v,f)
    drift=[];count=0
    for d in np.linspace(-61.,0.,17):
        lower=max(float(A[:,1].min()),float(v[:,1].min())+d)
        upper=min(float(A[:,1].max()),float(v[:,1].max())+d)
        lower+=.30;upper-=.30
        assert lower<upper
        c0=0
        for y in lower + (upper-lower)*(np.arange(24)+.417)/24.:
            B=cut(P,y,1);C0=cut(G,y-d,1)
            assert len(B) and len(C0) and not segment_cross(B,C0),(float(d),float(y),"the insertion gauge strikes the real U trough")
            c0+=1
        drift.append(dict(insertion_offset_mm=float(d),separate_mesh_sections=c0))
        count+=c0
    (sv,sf,u),si=soft_witness_sock();S=triangles(sv,sf);dw=[]
    for y in np.linspace(-35.4,108.83,49)+.0183:
        R=cut(P,y,1);B=cut(S,y,1)
        assert len(R)>48 and len(B)>45
        assert not segment_cross(R,B),("decorative sock witness penetrates forming plastic",float(y))
        if 11.<y<95.:dw.append(y)
    return dict(shell_world_mm=size.tolist(),shell_real_center_wall_range_mm=[min(th),max(th)],
       measured_channel_opening_width_range_mm=[min(spans),max(spans)],cord_eye_radial_gap_mm=[min(allCord),max(allCord)],
       foam_handle_radial_fit_mm=[min(allHandles),max(allHandles)],hardware_end_pocket_radial_gap_mm=[min(allCaps),max(allCaps)],
       tether_assembly=scene,abstract_insertion_gauge_positions=17,collision_free_real_insertion_sections=count,
       rigid_tapered_form_rigid_insertion_travel_mm=61.,nonintersection_sock_overlay_sections=49,
       armature_inside_witness_not_exported="Dressing gauge and layered sock are not part of shipped meshes.")


def local(Q,z,a):
    u,t=loc(a);w=Q.copy();w[...,2]-=z
    return np.stack((w@t,w[...,2],w@u),axis=-1)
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








def authored(g):
    v,f,uv=g;return triangles(np.asarray(v*M,dtype=np.float32).astype(float)*1000.,f)
def proof(Q):
    B,BT=Q["Main_continuous_biscuit_moulding_true_rear_grip"]
    c=Columns(BT,4.2)
    R=Q["Rear_stippled_grip_reveal_strip"];r=Columns(R[1],3.3)
    center=np.asarray((0.,HY));ranges=[];radial_samp=[];void_count=0;rim=[]
    for z in np.linspace(4.73,60.41,46):
        A=cut(BT,z,2);K=A[np.linalg.norm(A.mean(axis=1)-center,axis=1)<59.4]
        assert len(K)>40
        w=[]
        for v in ((1.,0.),(-1.,0.),(0.,1.),(0.,-1.)):
            d=radial(K,center,np.array(v))
            assert d is not None
            w.append(d)
        w=[w[0]+w[1],w[2]+w[3]]
        assert 85.6<w[0]<90.6 and 25.2<w[1]<29.5,(z,w)
        ranges.append(w)
        for a in (np.arange(144)+.241)*TAU/144.:
            d=np.array((math.cos(a),math.sin(a)));x=radial(K,center,d)
            assert 12.65<x<46.0,(z,a,x)
            radial_samp.append(x)
    for y in np.linspace(HY-10.53,HY+10.53,31):
        for x in np.linspace(-38.78,38.78,57):
            if abs(x/39.62)**3.18+abs((y-HY)/11.4)**3.18>.99:continue
            d=(x+.0031,y+.0090)
            z0=c.hits(d,-.17,69.3);q=r.hits(d,-.17,70.3)
            assert len(z0)+len(q)==0,(d,z0,q,"the handle must be open through both surfaces")
            void_count+=1
    for y in np.linspace(103.1,121.1,19):
        for x in np.linspace(49.5,57.1,14):
            for sg in (-1.,1.):
                s0=c.hits((sg*x,y+.057),.1,69.)
                assert len(s0)>=2 and s0[-1]-s0[0]>61.1,(x,y,s0)
                rim.append(float(s0[-1]-s0[0]))
    ramp=[];nose=[]
    for x in np.linspace(-48.45,47.43,11):
        h=[]
        for y in np.linspace(-117.31,72.21,119):
            K=c.hits((x+.013,y),.44,69.1)
            assert len(K)>=2,(x,y,K)
            h.append(float(K[-1]))
        d=np.diff(h)
        assert d.min()>.344 and max(d)<.61,(x,d.min(),max(d))
        ramp.append([h[0],h[-1],d.min(),max(d)])
    for y in np.linspace(-137.63,-129.42,21):
        for x in np.linspace(-12.62,12.49,17):
            rr=c.hits((x+.011,y),.2,12.)
            assert len(rr)>=2 and 3.13<rr[-1]-rr[0]<5.66,(x,y,rr)
            nose.append(float(rr[-1]-rr[0]))
    contacts=[];floors=[];fixture=Columns(authored(sample()),3.2);deck=Columns(authored(platform()),4.2)
    for s0,key in ((-1.,"left"),(1.,"right")):
        name=f"Top_{key}_nonmarring_broad_lift_rail";rv,rt=Q[name]
        g=Columns(rt,3.2)
        support=Q[f"Base_{key}_soft_platform_contact_runner"];F=Columns(support[1],3.2)
        q=[];lift=[];touch=[]
        for y in np.linspace(-50.71,42.98,41):
            for qx in np.linspace(-3.29,3.27,23):
                x=s0*31.24+qx
                K=g.hits((x+.0131,y),.4,69.3);W=fixture.hits((x+.0131,y),.44,95.)
                bb=c.hits((x+.0131,y),.4,68.8)
                assert len(K)>=2 and len(W)>=2 and len(bb)>=2
                assert K[0]<bb[-1]<K[-1] and .064<W[0]-K[-1]<.253,(key,x,y,K,bb,W)
                lift.append(float(W[0]));q.append(float(W[0]-K[-1]))
            f0=(s0*41.28+.031,y)
            P=F.hits(f0,-.3,3.04);D=deck.hits(f0,-19.,.23);V=c.hits(f0,.44,69.)
            assert len(P)>=2 and len(D)>=2 and len(V)>=2 and abs(P[0]-D[-1])<.009
            assert P[-1]-V[0]>.30,(key,f0,P,D,V)
            touch.append(float(P[0]-D[-1]))
        contacts.append(dict(side=key,real_slope_padded_support_probes=len(q),
           mattress_coupon_over_real_rail_clearance_mm=[min(q),max(q)],
           geo_raised_local_sample_over_flat_platform_mm=[min(lift),max(lift)],
           floor_pad_connection_columns=len(touch),floor_pad_staged_contact_float_mm=[min(touch),max(touch)]))
    H=Q["Rear_stippled_grip_reveal_strip"][0];gx=[];grip_columns=0
    for y in np.linspace(130.91,143.57,19):
        for x in np.linspace(-9.69,9.62,29):
            V=c.hits((x,y),.5,68.91);T=r.hits((x,y),57.,70.)
            assert len(V)>=2 and len(T)>=2 and T[0]<V[-1]<T[-1],(x,y,V,T)
            gx.append(float(T[-1]-V[-1]));grip_columns+=1
    P=np.vstack([v for v,T in Q.values()]);size=np.ptp(P,axis=0)
    assert np.all(abs(size-np.array((143.21,292.73,68.55)))<.21),(size,)
    return dict(world_size_mm=size.tolist(),true_through_grip_minimum_xy_mm=np.min(ranges,axis=0).tolist(),
       true_through_grip_maximum_xy_mm=np.max(ranges,axis=0).tolist(),
       independent_real_grip_radial_probes=len(radial_samp),fully_unobstructed_handle_probe_columns=void_count,
       full_thickness_solid_handle_surround_probes=len(rim),handle_rubber_to_body_contact_columns=grip_columns,
       closed_hand_nose_material_thickness_range_mm=[min(nose),max(nose)],
       measured_nominal_ramp_cross_heights_mm=ramp,grounded_lift_checks=contacts,
       note="Hand opening and mattress clearance are geometric only; no load, anthropometry, physical safety, mattress rating or fit promise. Stage parts are not delivered.")
def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,_,_ in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==6
    Q={};A={}
    for o in mesh:
        n=o.name.split(".")[0];k=D[n];v=np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices])*1000.
        f=[tuple(p.vertices) for p in o.data.polygons]
        q=topology(v,f);r=normals(v,f);vol0=vol(v,f)
        assert q==r==0 and vol0>.12 and np.isfinite(v).all(),(n,q,r,vol0)
        assert o.data.uv_layers and len(o.data.materials)==1
        if hasattr(o.data,"calc_loop_triangles"):
            o.data.calc_loop_triangles();t=[tuple(p.vertices) for p in o.data.loop_triangles];P=v[np.asarray(t)]
        else:P=triangles(v,f)
        Q[n]=(v,P);A[n]=dict(vertices=len(v),faces=len(f),non_two_incident_edges=q,reversed_local_edges=r,
           volume_mm3=vol0,dimensions_mm=np.ptp(v,axis=0).tolist(),material=k)
    result=dict(asset=ASSET,format=mode,objects=A,mattress_edge_wedge_grip_and_ramp_witnesses=proof(Q),blender=bpy.app.version_string)
    raw=json.dumps(result,indent=2,allow_nan=False);fp=out/f"audit-{mode}.json"
    if not fp.exists():fp.write_text(raw+"\n",encoding="utf8")
    print("H264 AUDIT PASS",mode,raw,flush=True)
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
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];extra=[]
    if view=="base":
        z=max(float((o.matrix_world@v.co).z) for o in parts for v in o.data.vertices)
        for o in parts:
            o.rotation_euler.x=math.pi;o.location.z=z+.00013
    if view=="use":
        frame=woven("Stage only / dark mocca shallow deck sample",(.110,.067,.043),.59,.0,"wood")
        fabric=woven("Stage only / medium oatmeal knitted mattress edge section",(.353,.278,.175),.859,.22,"linen")
        extra.append(obj("Stage only / grounded mattress platform section",platform(),[frame]))
        extra.append(obj("Stage only / padded mattress edge lifted over tested contact ramps",sample(),[fabric]))
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=4.6,location=(0.,0.,-.018 if view=="use" else -.00018))
    stage=bpy.data.materials.new("Stage only / dark tobacco-and-plum background fabric")
    stage.diffuse_color=(.028,.017,.021,1.);stage.use_nodes=True
    n=stage.node_tree.nodes;l=stage.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.024,.015,.020,1.);p.inputs["Roughness"].default_value=.897
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=1963.;b.inputs["Strength"].default_value=.153;b.inputs["Distance"].default_value=.000074
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    lights=(
       ("Raking warm upper shop window",(-.260,.261,.342),53.,.208,.262,(1.,.936,.855)),
       ("Caramel rim where the hand passage catches light",(.244,-.133,.295),42.,.161,.257,(1.,.882,.741)),
       ("Small neutral plane texture return",(.133,.224,.138),8.2,.126,.177,(.890,.948,1.)),
    )
    target=(0.,0.,.031)
    for name,(x,y,z),e,w,h,col in lights:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,y,z);aim(o,target)
    w=bpy.data.worlds.new("Stage only / soft warm dark interior return");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.452,.397,.418,1.);p.inputs["Strength"].default_value=.121
    d=bpy.data.cameras.new("Hearth Lift / broad slope and molded through handle");d.type="ORTHO";d.clip_start=.003;d.clip_end=12.
    o=bpy.data.objects.new("Hearth Lift / broad slope and molded through handle",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(.209,.257,.276);aim(o,(0.,.0,.031));framed(o,parts,aspect)
    elif view=="use":
        o.location=(.269,.282,.205);aim(o,(0.,.001,.050));framed(o,parts+extra,aspect)
    elif view=="base":
        o.location=(-.203,-.242,.285);aim(o,(0.,-.008,.039));framed(o,parts,aspect)
    elif view=="side":
        o.location=(.308,.066,.105);aim(o,(0.,.006,.027));framed(o,parts,aspect)
    elif view=="entry":
        C=np.asarray((0.,-.115,.015));o.location=Vector(tuple(C+(.137,-.149,.095)))
        aim(o,C);d.ortho_scale=.173
    else:
        C=np.asarray((0.,.111,.046));o.location=Vector(tuple(C+(.126,.166,.125)))
        aim(o,C);d.ortho_scale=.184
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
    print("H264 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","use","base","side","entry"),nargs="?")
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
