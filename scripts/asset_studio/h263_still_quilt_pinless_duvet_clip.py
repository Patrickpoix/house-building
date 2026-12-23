"""H263 Still Quilt: original pinless duvet-insert / duvet-cover coupling clip.
Purpose reference only; original body and sliding sleeve, not a copied model:
https://www.allergybegone.com/comforterclips.html?viewfullsite=1
A compliant wide U with two broad soft pads, a captured moving sleeve on
the outside, and no wire, needle, teeth or strap. The two removable fabric
stack actors in a presentation frame are not included in the delivered asset.
No claims about force, suitability for a fabric, or fracture/fatigue.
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

ASSET="H263";STEM="h263_still_quilt_pinless_duvet_clip";M=.001;TAU=math.tau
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



def plate_builder():
    v=[];i={};f=[]
    def point(x):
        k=tuple(np.round(x,8))
        if k not in i:i[k]=len(v);v.append(k)
        return i[k]
    def batch(points):return [point(q) for q in points]
    def strip(a,b):
        f.extend((a[j],b[j],b[(j+1)%len(a)],a[(j+1)%len(a)]) for j in range(len(a)))
    def close(a,b):
        f.extend((a[j],a[j+1],b[j+1],b[j]) for j in range(len(a)-1))
    def mesh():return data(v,f)
    return batch,strip,close,mesh


FLOOR=9.04;LOCK=8.2;TRAVEL=-18.4
MATS={
 "shell":("Still Quilt / warm greige smooth flexural polymer",(.377,.281,.207),.596,.0,"stone"),
 "collar":("Still Quilt / dusty rose clay low-gloss sleeve",(.319,.145,.104),.469,.0,"stone"),
 "rubber":("Still Quilt / muted walnut brown soft rounded inner pads",(.112,.072,.054),.746,.0,"rubber"),
 "rail":("Still Quilt / coherent umber-rose integral latch surfaces",(.220,.111,.078),.638,.0,"base"),
 "accent":("Still Quilt / warm rose satin grip ridge coating",(.299,.144,.097),.475,.0,"brass"),
}
def deform(v,q):
    v=np.asarray(v,dtype=float).copy();z=v[...,2]-FLOOR;y=v[...,1]
    u=S((y+10.5)/33.)
    v[...,2]+=q*3.65*u*np.sign(z)
    return v
def from_profile(P,subset,N=114):
    q=np.asarray(P,float);l=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(q[:,subset],axis=0),axis=1))]
    s=np.linspace(0.,l[-1],N)
    return np.stack([cubic(s,l,q[:,i]) for i in range(q.shape[1])],axis=-1)
def rings(P,center=(0.,0.,0.),style=.37,N=136,loop=False,axis=1):
    a=np.arange(N)*TAU/N;X=np.sign(np.cos(a))*abs(np.cos(a))**style;D=np.sign(np.sin(a))*abs(np.sin(a))**style
    v=[];f=[]
    for y,rx,rz in P:
        if axis==1:v.extend(stack(X*rx,y+0.*X,D*rz))
        elif axis==2:v.extend(stack(X*rx,D*rz,y+0.*X))
        else:v.extend(stack(y+0.*X,X*rx,D*rz))
    for i in range(len(P) if loop else len(P)-1):f+=rows(i*N,((i+1)%len(P))*N,N)
    if not loop:f.extend((tuple(range(N)),tuple(range(len(v)-1,len(v)-1-N,-1))))
    v,f=data(np.asarray(v)+np.asarray(center),f)
    uv=stack(np.tile(a/TAU,len(P)),v[:,axis]/27.)
    return v,f,uv
def flex():
    pp=((23.22,-5.77,11.51,.61),(22.93,-5.56,13.52,.85),(22.24,-5.31,14.89,1.08),
        (21.11,-5.15,15.55,1.34),(19.47,-5.14,15.70,1.43),(16.65,-5.124,15.73,1.44),
        (12.56,-5.11,15.72,1.46),(7.35,-5.14,15.67,1.47),(2.15,-5.135,15.57,1.48),
        (-3.87,-5.15,15.41,1.52),(-9.32,-5.22,15.38,1.59),
        (-13.96,-5.32,15.48,1.63),(-16.61,-5.36,15.53,1.71),(-18.78,-5.19,15.65,1.73),
        (-20.17,-4.69,15.77,1.73),(-21.49,-3.78,15.85,1.74),
        (-22.79,-2.45,15.92,1.75),(-23.43,-1.18,16.00,1.75),(-23.59,.0,16.02,1.76),
        (-23.43,1.18,16.00,1.75),(-22.79,2.45,15.92,1.75),(-21.49,3.78,15.85,1.74),
        (-20.17,4.69,15.77,1.73),(-18.78,5.19,15.65,1.73),(-16.61,5.36,15.53,1.71),
        (-13.96,5.32,15.48,1.63),(-9.32,5.22,15.38,1.59),(-3.87,5.15,15.41,1.52),
        (2.15,5.135,15.57,1.48),(7.35,5.14,15.67,1.47),(12.56,5.11,15.72,1.46),
        (16.65,5.124,15.73,1.44),(19.47,5.14,15.70,1.43),(21.11,5.15,15.55,1.34),
        (22.24,5.31,14.89,1.08),(22.93,5.56,13.52,.85),(23.22,5.77,11.51,.61))
    P=from_profile(pp,[0,1],242);R=unit(np.gradient(P[:,:2],axis=0));a=np.arange(168)*TAU/168.;X=np.sign(np.cos(a))*abs(np.cos(a))**.53
    Z=np.sign(np.sin(a))*abs(np.sin(a))**.65;V=[];F=[]
    for i,(y,z,w,t) in enumerate(P):
        ny,nz=-R[i,1],R[i,0]
        V.extend(stack(w*X,y+t*Z*ny,FLOOR+z+t*Z*nz))
    for i in range(len(P)-1):F+=rows(i*len(a),(i+1)*len(a),len(a))
    F.extend((tuple(range(len(a))),tuple(range(len(V)-1,len(V)-1-len(a),-1))))
    v,f=data(V,F)
    uv=stack(np.tile((X+1.)*.5,len(P)),np.repeat(np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P[:,:2],axis=0),axis=1))]/32.,len(a)))
    return v,f,uv
def pad(sign):
    P=((7.1,.75,.39),(7.43,4.48,.56),(8.08,8.42,.65),(9.03,10.02,.83),(10.41,11.44,.93),
       (11.52,12.34,1.07),(12.61,12.52,1.03),(13.37,12.63,1.11),(14.51,12.57,1.02),
       (15.72,12.75,1.116),(16.94,12.79,1.069),(18.06,12.51,1.104),
       (19.18,12.14,1.041),(20.46,11.77,1.024),(21.43,10.61,.918),
       (22.03,8.24,.736),(22.35,5.50,.638),(22.53,2.60,.481))
    G=rings(from_profile(P,[0],132),style=.70,center=(0.,0.,FLOOR+sign*3.24))
    return G
def sleeve():
    P=((-5.31,16.98,7.41),(-5.17,16.71,7.23),(-4.73,16.52,7.12),(-3.82,16.46,7.11),
       (-2.15,16.41,7.13),(0.,16.42,7.14),(2.15,16.41,7.13),(3.82,16.46,7.11),
       (4.73,16.52,7.12),(5.17,16.71,7.23),(5.31,16.98,7.41),
       (5.37,17.41,7.71),(5.31,17.94,8.01),(5.00,18.57,8.31),(4.41,18.96,8.47),
       (3.49,19.10,8.59),(2.01,19.17,8.68),(.0,19.26,8.68),
       (-2.01,19.17,8.68),(-3.49,19.10,8.59),(-4.41,18.96,8.47),
       (-5.,18.57,8.31),(-5.31,17.94,8.01),(-5.37,17.41,7.71))
    P=tuple((y,x,z+.427 if i<11 else z) for i,(y,x,z) in enumerate(P))
    return rings(P,center=(0.,LOCK,FLOOR),N=164,loop=True,style=.27)
def stop(sign,back=False):
    # Captive travel stops are on the outer crown of the two legs,
    # behind the retracted and ahead of the working sleeve; they have
    # broad radiused pads and do not enter the fabric mouth.
    c=(sign*15.04,-18.14 if back else 16.57,FLOOR+5.155)
    P=((-1.11,.36,.54),(-1.05,.85,1.11),(-.81,1.33,1.59),(-.45,1.61,1.93),
       (.0,1.73,2.00),(.52,1.63,1.94),(.89,1.32,1.61),(1.09,.89,1.19),
       (1.23,.36,.65))
    return rings(P,c,style=.61,axis=2,N=92)
def trim():
    groups=[]
    for i,c in enumerate((-2.91,-1.457,.0,1.457,2.91)):
        P=((-9.48,.28,.21),(-9.24,.36,.265),(-8.64,.419,.279),(-7.31,.435,.287),
           (-4.14,.411,.285),(.0,.403,.297),(4.14,.412,.281),(7.31,.436,.286),
           (8.64,.423,.264),(9.24,.36,.265),(9.48,.28,.21))
        groups.append(rings(P,(0.,LOCK+c,FLOOR+8.65-(.040*abs(c))),style=.69,axis=0,N=80))
    v,f=concat([g[:2] for g in groups]);return v,f,np.vstack([i[2] for i in groups])
def coupon(up):
    # One independent outer duvet cover and one slightly pillowed insert edge;
    # they touch but are not fused or exported. Wider away from the jaws.
    z=1.106 if up else -.774
    thick=(.844 if up else 1.043)
    P=((14.43,5.8,thick*.68),(14.88,8.1,thick*.92),(15.59,9.27,thick),
       (18.18,10.79,thick),(21.17,11.0,thick),
       (23.71,11.5,thick),(26.23,15.14,thick*.97),(29.32,19.13,thick*1.05),
       (33.65,22.64,thick*.993),(40.63,25.87,thick*1.03),(44.47,26.72,thick*.93))
    v,f,uv=rings(from_profile(P,[0],152),center=(0.,0.,FLOOR+z),style=.53,N=138)
    # These are compressed adjacent folded faces. Only the free farther
    # edge returns to the unflattened cotton curvature and loose crimp.
    dz=v[:,2]-(FLOOR+z);p=S((25.8-v[:,1])/5.1)
    inside=dz<0. if up else dz>0.
    turn=np.sign(dz)*thick*np.minimum(1.04,abs(dz)/thick)**.275
    v[:,2]+=np.where(inside,p*(turn-dz),0.)
    w=S((v[:,1]-23.7)/20.8)
    v[:,2]+=w*(1.34*np.sin(v[:,0]*.289)+.63*np.sin(v[:,0]*.44+.67)+(.77 if up else -.58))
    v[:,1]+=w*1.14*np.sin(v[:,0]*.104)
    v,f=data(v,f)
    uv=stack((v[:,0]+28.)/56.,(v[:,1]-14.)/31.5)
    return v,f,uv
def design():
    yield "Flex_monolithic_pinless_soft_U","shell",flex(),None
    yield "Flex_upper_soft_moulded_non_marring_liner","rubber",pad(1.),None
    yield "Flex_lower_soft_moulded_non_marring_liner","rubber",pad(-1.),None
    yield "Collar_real_through_aperture_slide","collar",sleeve(),None
    yield "Collar_five_rounded_low_thumb_ridges","accent",trim(),None
    for sign,side in ((-1.,"Left"),(1.,"Right")):
        yield f"Flex_{side}_rear_integral_travel_stop","rail",stop(sign,True),None
        yield f"Flex_{side}_front_integral_travel_stop","rail",stop(sign),None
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
        micro+=.113*np.cos(TAU*(U*34.+V*108.))*np.cos(TAU*V*115.)+.059*np.cos(TAU*U*55.)
        micro+=.16*np.exp(-((U-.122)/.036)**2)+.16*np.exp(-((U-.885)/.036)**2)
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
    u=a.uv_layers.new(name="Still Quilt / smooth duvet bridge and stepped collar UV")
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
    s=empty();s["asset_id"]=ASSET;s["pose"]="Closed coupled slider and moulded pinless clip. Fabric actor geometry is not part of shipped meshes."
    mats={k:woven(*p) for k,p in MATS.items()}
    for name,k,g,ids in design():
        o=obj(name,g,[mats[k]],ids)
        if name.startswith('Collar_'):o['presentation_travel_mm']=abs(TRAVEL)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H263 BUILD COMPLETE",out,flush=True)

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






def collar_move(v,t):
    q=v.copy();q[...,1]+=t;return q
def authored(g):
    v,f,uv=g
    return triangles(np.asarray(v*M,dtype=np.float32).astype(float)*1000.,f)
def proof(Q):
    v,T=Q["Flex_monolithic_pinless_soft_U"];sv,B=Q["Collar_real_through_aperture_slide"]
    rv,R=Q["Collar_five_rounded_low_thumb_ridges"]
    U,UT=Q["Flex_upper_soft_moulded_non_marring_liner"]
    L,LT=Q["Flex_lower_soft_moulded_non_marring_liner"]
    STOP=[(n,v,T) for n,(v,T) in Q.items() if n.endswith("travel_stop")]
    assert len(STOP)==4
    # Trim reaches the modeled collar skin. Each stop and pad is embedded in
    # the original closed body rather than hovering nearby.
    assert segment_cross(cut(B,LOCK+.171,1),cut(R,LOCK+.171,1))
    for n,vb,tt in STOP:
        yy=float(vb[:,1].mean())
        assert segment_cross(cut(T,yy+.042,1),cut(tt,yy+.042,1)),(n,"no rooted shoulder")
    for cp,x in ((UT,.171),(LT,-.141)):
        assert segment_cross(cut(T,x,0),cut(cp,x,0)),("No co-moulded pad attachment",x)
    c0=0;slot=[]
    for q in np.linspace(0.,1.,23):
        M0=deform(T,q);D=collar_move(B,TRAVEL*q)
        for yy in np.linspace(LOCK-4.761,LOCK+4.732,27)+q*TRAVEL:
            A=cut(D,yy,1);P=cut(M0,yy,1)
            assert len(A)>55 and len(P)>55,(q,yy,len(A),len(P))
            assert not segment_cross(A,P),(q,yy,"jaw infringes moving true sleeve")
            for x in np.linspace(-14.46,14.42,43):
                a=line(A,x);b=line(P,x)
                assert len(a)==4 and len(b)>=4,(q,yy,x,a,b)
                assert a[1]<b[0] and b[-1]<a[-2],(q,yy,x,a,b)
                slot.extend((b[0]-a[1],a[-2]-b[-1]));c0+=1
        # Stop pads remain out of the accessible sleeve throughout its
        # range; deliberate attempted over-travel is checked separately.
        yA=LOCK+q*TRAVEL
        for n,vb,tt in STOP:
            qT=deform(tt,q)
            vmin,vmax=qT[:,:,1].min(),qT[:,:,1].max()
            breadth=sv[:,1].max()-LOCK
            assert vmax<yA-breadth or vmin>yA+breadth,(n,q,vmin,vmax,yA,breadth)
    shoulder=[]
    for mode,q,s in (("forward",0.,3.25),("rear",1.,-3.39)):
        shift=TRAVEL*q+s;D=collar_move(B,shift)
        r=0
        for n,vb,T0 in STOP:
            if mode not in n.lower() and not (mode=="forward" and "front" in n.lower()):continue
            E=deform(T0,q)
            m=E[:,:,1].min();M1=E[:,:,1].max()
            p=np.linspace(m+.063,M1-.063,20)
            for y in p:
                A=cut(E,y,1);C=cut(D,y,1)
                r+=bool(segment_cross(A,C))
        assert r>=8,(mode,r,"detent proves captive lease at an attempted over-travel")
        shoulder.append(dict(directed_stop=mode,witness_contours_at_attempted_overtravel=r))
    A=Columns(LT,2.1);E=Columns(UT,2.1);O=Columns(deform(UT,1.),2.1);P=Columns(deform(LT,1.),2.1)
    slots=[];little=[];uu=[];dd=[];opened=[];stack_joins=[]
    K=Columns(authored(coupon(False)),2.1);J=Columns(authored(coupon(True)),2.1)
    for y in np.linspace(15.72,21.57,29):
        for x in np.linspace(-8.18,8.17,45):
            z=np.asarray((x,y))
            lo=A.hits(z,3.7,8.0);hi=E.hits(z,10.1,14.8);u=K.hits(z,6.9,9.6);d=J.hits(z,9.,11.7)
            l2=P.hits(z,.1,8.);h2=O.hits(z,10.1,17.4)
            assert all(len(k)>=2 for k in (lo,hi,u,d,l2,h2)),(x,y,lo,hi,u,d,l2,h2)
            assert lo[-1]+.097<u[0]<u[-1] and d[0]<d[-1]<hi[0]-.071,(x,y,lo,hi,u,d)
            assert -.035<d[0]-u[-1]<.27,(x,y,d,u,"comforter seam stack not adjacent")
            slots.append(float(hi[0]-lo[-1]));opened.append(float(h2[0]-l2[-1]))
            uu.append(float(u[-1]-u[0]));dd.append(float(d[-1]-d[0]));stack_joins.append(float(d[0]-u[-1]))
            little.append(min(float(u[0]-lo[-1]),float(hi[0]-d[-1])))
    assert 4.21<min(slots)<4.45 and 12.1<max(opened)<12.72 and 10.55<min(opened)<11.10,(min(slots),max(slots),min(opened),max(opened))
    V=np.vstack([v for v,T in Q.values()]);size=np.ptp(V,axis=0);foot=min(V[:,2])
    assert 37.8<size[0]<39.1 and 47.2<size[1]<49.85 and 17.<size[2]<18.2 and .11<foot<.61,(size,foot)
    return dict(one_pinless_duvet_not_mattress_clip=True,loaded_world_dimensions_mm=size.tolist(),
       axial_collar_following_travel_mm=abs(TRAVEL),motion_states=23,actual_closed_crosssections=23*27,
       independent_bore_conformance_columns=c0,minimum_actual_bore_wall_clearance_mm=float(min(slot)),
       max_actual_clearance_mm=float(max(slot)),travel_stop_engagement=shoulder,
       measured_closed_lining_gap_range_mm=[min(slots),max(slots)],measured_unlocked_gap_range_mm=[min(opened),max(opened)],
       two_cloth_actual_clearance_columns=len(little),minimum_thick_stack_inner_clearance_mm=min(little),
       dual_cover_insert_boundary_mm=[min(stack_joins),max(stack_joins)],
       cover_visual_coupon_thickness_mm=[min(dd),max(dd)],insert_visual_coupon_thickness_mm=[min(uu),max(uu)],
       qualification="A virtual pose and clearances only; no holding-force, safety or fabric-performance claim. Neither posed textile witness is exported.")
def audit(out,mode):
    s=load(out,mode);bpy.context.view_layer.update()
    D={n:k for n,k,_,_ in design()};mesh=[o for o in s.objects if o.type=="MESH"]
    assert len(mesh)==len(D)==9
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
    result=dict(asset=ASSET,format=mode,objects=A,duvet_clip_slide_and_layer_witnesses=proof(Q),blender=bpy.app.version_string)
    raw=json.dumps(result,indent=2,allow_nan=False);fp=out/f"audit-{mode}.json"
    if not fp.exists():fp.write_text(raw+"\n",encoding="utf8")
    print("H263 AUDIT PASS",mode,raw,flush=True)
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






def raise_pose(parts,q,exploded=False):
    # Pose the loaded reopened meshes (not rebuild analytic substitute meshes).
    # Presentations do not save changes back to the BLEND or GLB.
    pmin=999.
    for o in parts:
        W=o.matrix_world;WI=W.inverted()
        src=np.asarray([tuple(W@v.co) for v in o.data.vertices],dtype=float)*1000.
        if o.name.startswith("Flex_"):V=deform(src,q)
        else:
            V=collar_move(src,q*TRAVEL)
            if exploded:V+=np.array((27.,5.6,17.))
        xyz=np.asarray([tuple(WI@Vector(tuple(q))) for q in V*M],dtype=np.float32)
        o.data.vertices.foreach_set("co",xyz.ravel())
        o.data.update()
        pmin=min(pmin,float(V[:,2].min())*M)
    if pmin<.00022:
        for o in parts:o.location.z+=.00022-pmin
def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"];extras=[]
    if view in ("open","parts"):raise_pose(parts,1. if view=="open" else .33,view=="parts")
    if view=="use":
        cover=woven("Stage only / flax grey-green duvet cover textile",(.211,.303,.248),.834,.26,"linen")
        filler=woven("Stage only / warm oat quilted duvet filling edge",(.597,.427,.271),.87,.28,"shirt")
        extras.append(obj("Stage only / pinched upper separate cover edge",coupon(True),[cover]))
        extras.append(obj("Stage only / pinched pale padded insert edge",coupon(False),[filler]))
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=3.7,location=(0.,0.,-.000045))
    stage=bpy.data.materials.new("Stage only / dark plum and aged walnut sample felt")
    stage.diffuse_color=(.031,.019,.022,1.);stage.use_nodes=True
    n=stage.node_tree.nodes;l=stage.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.030,.018,.023,1.);p.inputs["Roughness"].default_value=.88
    a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump");c=n.new("ShaderNodeTexCoord")
    a.inputs["Scale"].default_value=3617.;b.inputs["Strength"].default_value=.17;b.inputs["Distance"].default_value=.00009
    l.new(c.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    lights=(
       ("Soft low copper-window rake",(-.105,-.089,.106),6.28,.083,.113,(1.,.94,.857)),
       ("Warm satin secondary strip",(.071,.071,.101),5.81,.047,.095,(1.,.888,.776)),
       ("Restrained near-axis cotton fill",(.056,-.073,.049),1.15,.052,.041,(.892,.935,1.)),
    )
    target=(0.,0.,.0094)
    for name,(x,y,z),e,w,h,col in lights:
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=(x,y if view=="rear" else -y,z);aim(o,target)
    w=bpy.data.worlds.new("Stage only / dim chocolate showroom return");w.use_nodes=True;s.world=w
    p=w.node_tree.nodes["Background"];p.inputs["Color"].default_value=(.457,.408,.430,1.);p.inputs["Strength"].default_value=.111
    d=bpy.data.cameras.new("Still Quilt / all-polymer sliding clasp camera");d.type="ORTHO";d.clip_start=.001;d.clip_end=8.
    o=bpy.data.objects.new("Still Quilt / all-polymer sliding clasp camera",d);s.collection.objects.link(o);s.camera=o
    aspect=(3*size//4)/size
    if view=="hero":
        o.location=(.062,.080,.060);aim(o,(0.,0.,.008));framed(o,parts,aspect)
    elif view=="rear":
        o.location=(-.055,-.087,.064);aim(o,(0.,0.,.008));framed(o,parts,aspect)
    elif view=="use":
        o.location=(.078,.065,.054);aim(o,(0.,.009,.006));framed(o,parts+extras,aspect)
    elif view=="open":
        o.location=(-.058,.074,.053);aim(o,(0.,.004,.011));framed(o,parts,aspect)
    elif view=="parts":
        o.location=(.051,.093,.102);aim(o,(.011,.001,.012));framed(o,parts,aspect)
    else:
        C=np.asarray((0.,.015,.0105));o.location=Vector(tuple(C+(.048,.065,.030)))
        aim(o,C);d.ortho_scale=.057
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.58
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H263 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","use","open","rear","parts"),nargs="?")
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
